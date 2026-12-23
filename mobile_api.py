"""Local demonstration API; no external submissions or authentication.

Citizen reports are stored in the shared GridPulse database (table `incidents`),
which the Streamlit operations dashboard also reads and updates.
"""
import sqlite3, uuid, os, json, math
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from services import SERVICES, train
from experience import estimate, estimate_iqr
from classifier import predict as ml_predict
from safety import check as safety_check
from duplicates import find as find_duplicates, distance_m
from repair_history import history as repair_history
from feedback_themes import themes as feedback_themes
import impact
from functools import lru_cache
DB=os.getenv('GRIDPULSE_MOBILE_DB') or os.getenv('GridPulse_MOBILE_DB') or str(Path(__file__).with_name('GridPulse.sqlite3'))
STAGES=['Received','Assessed','Repair scheduled','In progress','Verified']
app=FastAPI(title='GridPulse AI — CivicSync Citizen API')
app.add_middleware(
    CORSMiddleware,
    allow_origins=['https://localhost'],
    allow_methods=['GET','POST'],
    allow_headers=['Content-Type'],
)
class Report(BaseModel):
    description:str=Field(min_length=3,max_length=1000)
    location:str=Field(min_length=2,max_length=200)
    category:str='Not sure'
    lat:float|None=Field(default=None,ge=-90,le=90)
    lon:float|None=Field(default=None,ge=-180,le=180)
    photo:str|None=Field(default=None,max_length=300000)
    photo_label:str|None=Field(default=None,max_length=120)
class Feedback(BaseModel):
    resolved:bool
    rating:int=Field(ge=1,le=5)
    comment:str=Field(default='',max_length=1000)
class Update(BaseModel):
    status:str
    kind:str|None=None
    verified:bool=False
class SmsIn(BaseModel):
    body:str=Field(min_length=3,max_length=500)
    from_number:str='demo-sms'

LANDMARKS=[
    (38.6266,-90.5202,'Baxter Rd & Clayton Rd, Chesterfield'),
    (38.6368,-90.4651,'Clayton Rd & Woods Mill Rd, Town & Country'),
    (38.6548,-90.4485,"Woods Mill Rd & Conway Rd (St. Luke's Corridor)"),
    (38.6258,-90.5632,'Clarkson Rd & Clayton Rd, Ellisville'),
    (38.6631,-90.5771,'Chesterfield Pkwy W & Wild Horse Creek Rd'),
    (38.6155,-90.5330,'Birch St & 9th (Parkway School Zone)'),
    (38.5924,-90.4958,'Manchester Rd & Weidman Rd, Ballwin'),
    (38.6742,-90.4430,'Olive Blvd & Craig Rd, Creve Coeur'),
    (38.7131,-90.4298,'Dorsett Rd & McKelvey Rd, Maryland Heights'),
    (38.6355,-90.2645,'Kingshighway Blvd & Forest Park Ave'),
    (38.6348,-90.2336,'Grand Blvd & Lindell Blvd, Midtown'),
    (38.6270,-90.1994,'Market St & Tucker Blvd, Downtown St. Louis'),
    (38.5980,-90.2430,'Tower Grove Ave & Arsenal St, South City'),
]
DEMO_GPS_FALLBACK=(38.6266,-90.5202,'Baxter Rd & Clayton Rd, Chesterfield')
GENERIC_LOCATIONS={'','my current location','current location','here','gps'}

def reverse_geocode(lat:float,lon:float)->str:
    pt={'lat':lat,'lon':lon}
    best=min(LANDMARKS,key=lambda x:distance_m(pt,{'lat':x[0],'lon':x[1]}))
    d=distance_m(pt,{'lat':best[0],'lon':best[1]})
    if d<=800: return best[2]
    if d<=3000: return f'Near {best[2]}'
    return f'St. Louis Metro ({lat:.4f}, {lon:.4f})'

def normalize_location(location:str,lat:float|None,lon:float|None):
    loc=(location or '').strip()
    if loc.lower() in GENERIC_LOCATIONS:
        if lat is not None and lon is not None:
            return reverse_geocode(lat,lon),lat,lon
        flat,flon,flabel=DEMO_GPS_FALLBACK
        return flabel,flat,flon
    return loc,lat,lon

@contextmanager
def connect():
    """Open the shared database; commit on success, roll back on error, always close."""
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
    try:
        c.execute('CREATE TABLE IF NOT EXISTS incidents (id TEXT PRIMARY KEY, created TEXT NOT NULL, service TEXT, status TEXT, data TEXT NOT NULL)')
        c.execute('CREATE TABLE IF NOT EXISTS crews (id TEXT PRIMARY KEY, team TEXT NOT NULL, lat REAL, lon REAL, on_shift INTEGER NOT NULL DEFAULT 1)')
        if not c.execute('SELECT 1 FROM crews LIMIT 1').fetchone():
            c.executemany('INSERT INTO crews VALUES (?,?,?,?,1)',impact.DEFAULT_CREWS)
        yield c
        c.commit()
    except BaseException:
        c.rollback(); raise
    finally:
        c.close()

def save(c,r): c.execute('INSERT OR REPLACE INTO incidents VALUES (?,?,?,?,?)',(r['id'],r['created'],r['service'],r['status'],json.dumps(r)))
def get(c,id):
    row=c.execute('SELECT data FROM incidents WHERE id=?',(id,)).fetchone()
    if not row: raise HTTPException(404,'Report not found')
    return json.loads(row[0])
def all_reports(c): return [json.loads(x[0]) for x in c.execute('SELECT data FROM incidents ORDER BY created')]
RULES=[('Traffic infrastructure','Signal outage',['traffic light','traffic signal','stoplight']),('Road maintenance','Pothole',['pothole','hole in the road','crater']),('Road maintenance','Road obstruction',['blocked road','fallen tree']),('Water services','Water main break',['main break','burst pipe']),('Water services','Low pressure',['low pressure']),('Water services','Water leak',['water leak','leaking water']),('Water services','Water outage',['no water','dry taps','water outage','nothing coming out']),('Electricity','Power outage',['power outage','no power','power went','street went dark','electricity out'])]
DEPTS={'Electricity':'Electric utility','Road maintenance':'Public works','Traffic infrastructure':'Traffic operations','Water services':'Water utility'}
def classify_rules(text,category):
    """Original keyword classifier, kept as the baseline for evaluate_ai.py."""
    matches=[(s,k) for s,k,words in RULES if any(w in text.lower() for w in words)]
    if len(set(matches))==1 and (category=='Not sure' or category==matches[0][0]): return matches[0]
    return (category if category in SERVICES else 'Review required',None)
def classify(text,category):
    """Trained classifier. Uncertain reports keep the model's suggestion in `ai` but are not auto-routed."""
    ai=ml_predict(text,category)
    if ai['review']: return (category if category in SERVICES else 'Review required',None,ai)
    return (ai['service'],ai['kind'],ai)
def history(service): return repair_history(service)[0]

def crews(c): return [dict(id=x['id'],team=x['team'],name=impact.CREW_NAMES.get(x['id'],x['id']),lat=x['lat'],lon=x['lon'],on_shift=bool(x['on_shift'])) for x in c.execute('SELECT * FROM crews ORDER BY id')]
def set_shift(c,crew_id,on_shift):
    if not c.execute('UPDATE crews SET on_shift=? WHERE id=?',(int(bool(on_shift)),crew_id)).rowcount: raise ValueError('Unknown crew')
def analysis(c,now=None):
    """Group nearby open reports, score priority from impact and queue simulated crews (see impact.py)."""
    return impact.analyze(all_reports(c),crews(c),now=now,depts=DEPTS)
def with_impact(c,r):
    r=dict(r); r['impact']=analysis(c).get(r['id']); return r

def apply_update(c,id,status,kind=None,verified=False,actor='Simulated operator update'):
    """Shared status transition used by the mobile API and the operations dashboard.
    Raises ValueError for an invalid change; HTTPException(404) if the report is missing."""
    r=get(c,id)
    if status not in STAGES: raise ValueError('Invalid transition')
    if r['status']=='Verified' and r.get('feedback') and r['feedback'].get('resolved'):
        raise ValueError('Report is already verified and confirmed closed')
    # A report in Follow-up may be reopened at any stage after Received; otherwise no moving backward.
    was_followup=(r['status']=='Follow-up' or bool(r.get('feedback') and not r['feedback'].get('resolved')))
    floor=1 if r['status']=='Follow-up' else STAGES.index(r['status'])
    if STAGES.index(status)<floor: raise ValueError('Invalid transition')
    if status=='Verified' and not verified: raise ValueError('Explicit verification required')
    same_stage=(r['status']==status and (not kind or kind==r.get('kind')))
    if was_followup and r.get('feedback') and not r['feedback'].get('resolved'):
        r.setdefault('feedback_history',[]).append(r['feedback'])
        r['feedback']=None
    if kind:
        if r['service'] not in SERVICES:
            # Report was sent to review without a service; the operator's type choice sets it.
            service=next((s for s,kinds in SERVICES.items() if kind in kinds),None)
            if not service: raise ValueError('Invalid incident type')
            r['service']=service; r['department']=DEPTS[service]
        elif kind not in SERVICES[r['service']]: raise ValueError('Invalid incident type')
        r['kind']=kind
    r['status']=status; r['verified']=status=='Verified'
    if status!='Assessed':
        r['estimate']=r.get('estimate'); r['typical_estimate']=r.get('typical_estimate'); r['estimate_source']=r.get('estimate_source')
    if status=='Assessed' and r['kind']:
        hist,source=repair_history(r['service'])
        r['estimate']=estimate(r['kind'],hist,15); r['typical_estimate']=estimate_iqr(r['kind'],hist,15)
        r['estimate_source']=source.get(r['kind']) if r['estimate'] else None
    msg=actor+': '+status+('. Water safety is not confirmed by service restoration.' if r['service']=='Water services' else '')
    if not same_stage and (not r['updates'] or r['updates'][-1]!=msg):
        r['updates'].append(msg)
    save(c,r); return r

def _create_report(description:str,location:str,category:str='Not sure',lat:float|None=None,lon:float|None=None,channel:str='web',photo:str|None=None,photo_label:str|None=None):
    loc,lat,lon=normalize_location(location,lat,lon)
    s,k,ai=classify(description,category)
    notes=['Report received locally; no provider contacted.']
    if photo_label: notes.append(f'Photo attached ({photo_label}).')
    r=dict(description=description.strip(),location=loc,category=category,lat=lat,lon=lon,channel=channel,
           photo=photo if (photo and photo.startswith('data:image/')) else None,photo_label=photo_label,
           id=uuid.uuid4().hex,created=datetime.now(timezone.utc).isoformat(),service=s,kind=k,ai=ai,
           department=DEPTS.get(s,'Manual review'),status='Received',estimate=None,typical_estimate=None,
           verified=False,feedback=None,updates=notes,candidate_ids=[])
    r['safety']=safety_check(description)
    with connect() as c:
        r['duplicates']=find_duplicates(r,all_reports(c))
        r['candidate_ids']=[d['id'] for d in r['duplicates']]
        if r['safety']['emergency']: r['updates'].append('Emergency wording detected. If anyone is in danger, call 911.')
        save(c,r)
        return with_impact(c,r)

@app.middleware('http')
async def _no_stale_static(request,call_next):
    resp=await call_next(request)
    if request.url.path in ('/','/index.html','/style.css','/app.js','/sw.js','/capacitor-config.js'):
        resp.headers['Cache-Control']='no-cache, must-revalidate'
    return resp

@app.get('/api/landmarks')
def list_landmarks():
    """Known regional St. Louis City & West County intersections for fast typeahead."""
    return [dict(location=label,lat=lat,lon=lon) for lat,lon,label in LANDMARKS]

@app.get('/api/geocode')
def geocode(lat:float|None=None,lon:float|None=None):
    """Offline regional reverse-geocoder so 'Use my current location' resolves to a real street intersection."""
    if lat is None or lon is None:
        flat,flon,flabel=DEMO_GPS_FALLBACK
        return dict(location=flabel,lat=flat,lon=flon,fallback=True)
    return dict(location=reverse_geocode(lat,lon),lat=lat,lon=lon,fallback=False)

@app.get('/api/reports')
def list_reports(limit:int=20):
    """Recent reports with live impact and crew dispatch status for demo views."""
    with connect() as c:
        rows=all_reports(c); an=analysis(c)
        out=[dict(r,impact=an.get(r['id'])) for r in reversed(rows)]
        return out[:max(1,min(limit,100))]

@app.post('/api/reports')
def submit(body:Report):
    return _create_report(body.description,body.location,body.category,body.lat,body.lon,'web',body.photo,body.photo_label)

@app.post('/api/reports/{id}/confirm')
def confirm_same_issue(id:str):
    """One-tap 'I'm affected too (+1 household)' confirmation for neighbors near an active incident."""
    with connect() as c:
        orig=get(c,id)
        if orig['status']=='Verified': raise HTTPException(400,'Incident is already resolved')
    cat=orig['service'] if orig['service'] in SERVICES else 'Not sure'
    desc=f"Also affected at {orig['location']}: {orig['kind'] or orig['description'][:80]}"
    r=_create_report(desc,orig['location'],cat,orig.get('lat'),orig.get('lon'),'confirm')
    with connect() as c:
        if orig.get('kind') and not r.get('kind'):
            stored=get(c,r['id']); stored['service']=orig['service']; stored['kind']=orig['kind']; stored['department']=orig['department']
            save(c,stored)
        o=get(c,id)
        note='Neighbor confirmed same active issue (+1 affected household).'
        if not o['updates'] or o['updates'][-1]!=note: o['updates'].append(note); save(c,o)
        return with_impact(c,get(c,r['id']))

@app.post('/api/demo/reset')
def reset_demo():
    """One-click guided demo preset: loads the connected St. Louis & West County storm surge scenario."""
    import seed_demo
    seed_demo.seed()
    with connect() as c:
        rows=all_reports(c); seen={a['incident']:a for a in analysis(c).values()}
    return dict(ok=True,reports=len(rows),active_incidents=len(seen))

@app.post('/api/sms')
def submit_sms(body:SmsIn):
    """Low-bandwidth 2G/SMS text ingestion fallback ('<problem> @ <location>') for storm outages."""
    raw=body.body.strip()
    if '@' in raw:
        desc,loc=[p.strip() for p in raw.split('@',1)]
    elif ' at ' in raw.lower():
        idx=raw.lower().rfind(' at ')
        desc,loc=raw[:idx].strip(),raw[idx+4:].strip()
    else:
        desc,loc=raw,''
    if len(desc)<3: desc=raw
    loc,lat,lon=normalize_location(loc,None,None)
    r=_create_report(desc,loc,'Not sure',lat,lon,'sms')
    imp=r.get('impact') or {}
    eta=f" Crew {imp['crew']} ETA ~{imp['arrival_min']}m." if imp.get('crew') and imp.get('arrival_min') is not None else ''
    warn='CALL 911 IF IN DANGER! ' if r['safety']['emergency'] else ''
    routed=f"{r['kind']} ({r['department']})" if r['kind'] else 'Queued for human review'
    reply=f"GridPulse DEMO: {warn}Logged at {r['location']}: {routed}.{eta} Ref #{r['id'][:6]}"
    return dict(id=r['id'],sms_reply=reply[:160],report=r)
class Text(BaseModel):
    text:str=Field(default='',max_length=1000)
@app.post('/api/safety')
def safety(body:Text):
    """Check wording while the citizen is still typing, so the warning appears before they submit."""
    return safety_check(body.text)
@app.get('/api/reports/{id}')
def read(id:str):
    with connect() as c:return with_impact(c,get(c,id))
@app.post('/api/reports/{id}/update')
def update(id:str,body:Update):
    with connect() as c:
        try: return with_impact(c,apply_update(c,id,body.status,body.kind,body.verified))
        except ValueError as e: raise HTTPException(400,str(e))
@app.get('/api/queue')
def queue():
    """Open incidents in priority order with simulated crew arrival estimates."""
    with connect() as c:
        seen={}
        for a in analysis(c).values(): seen[a['incident']]=a
        return sorted(seen.values(),key=lambda a:(-a['score'],a['incident']))
class Shift(BaseModel):
    on_shift:bool
@app.get('/api/crews')
def list_crews():
    with connect() as c:return crews(c)
@app.post('/api/crews/{crew_id}')
def crew_shift(crew_id:str,body:Shift):
    """Demo operator control: put a simulated crew on or off shift."""
    with connect() as c:
        try: set_shift(c,crew_id,body.on_shift); return crews(c)
        except ValueError as e: raise HTTPException(404,str(e))
@app.post('/api/reports/{id}/feedback')
def feedback(id:str,body:Feedback):
    with connect() as c:
        r=get(c,id)
        if not r['verified']: raise HTTPException(400,'Await verified repair')
        r['feedback']=dict(body.model_dump(),themes=feedback_themes(body.comment,body.resolved,body.rating))
        if not body.resolved:r['status']='Follow-up';r['verified']=False;r['updates'].append('Citizen reports issue remains unresolved.')
        save(c,r);return with_impact(c,r)
app.mount('/',StaticFiles(directory=Path(__file__).with_name('mobile'),html=True),name='mobile')
