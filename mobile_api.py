"""Local demonstration API; no external submissions or authentication.

Citizen reports are stored in the shared CivicSync database (table `incidents`),
which the Streamlit operations dashboard also reads and updates.
"""
import sqlite3, uuid, os, json, math
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from services import SERVICES, train
from experience import estimate
from classifier import predict as ml_predict
from safety import check as safety_check
from duplicates import find as find_duplicates
from repair_history import history as repair_history
from feedback_themes import themes as feedback_themes
import impact
from functools import lru_cache
DB=os.getenv('CIVICSYNC_MOBILE_DB',str(Path(__file__).with_name('civicsync.sqlite3')))
STAGES=['Received','Assessed','Repair scheduled','In progress','Verified']
app=FastAPI(title='CivicSync citizen demo')
class Report(BaseModel):
    description:str=Field(min_length=3,max_length=1000)
    location:str=Field(min_length=2,max_length=200)
    category:str='Not sure'
    lat:float|None=Field(default=None,ge=-90,le=90)
    lon:float|None=Field(default=None,ge=-180,le=180)
class Feedback(BaseModel):
    resolved:bool
    rating:int=Field(ge=1,le=5)
    comment:str=Field(default='',max_length=1000)
class Update(BaseModel):
    status:str
    kind:str|None=None
    verified:bool=False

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

def crews(c): return [dict(id=x['id'],team=x['team'],lat=x['lat'],lon=x['lon'],on_shift=bool(x['on_shift'])) for x in c.execute('SELECT * FROM crews ORDER BY id')]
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
    # A report in Follow-up may be reopened at any stage after Received; otherwise no moving backward.
    floor=1 if r['status']=='Follow-up' else STAGES.index(r['status'])
    if STAGES.index(status)<floor: raise ValueError('Invalid transition')
    if status=='Verified' and not verified: raise ValueError('Explicit verification required')
    if kind:
        if r['service'] not in SERVICES:
            # Report was sent to review without a service; the operator's type choice sets it.
            service=next((s for s,kinds in SERVICES.items() if kind in kinds),None)
            if not service: raise ValueError('Invalid incident type')
            r['service']=service; r['department']=DEPTS[service]
        elif kind not in SERVICES[r['service']]: raise ValueError('Invalid incident type')
        r['kind']=kind
    r['status']=status; r['verified']=status=='Verified'; r['estimate']=None; r['estimate_source']=None
    if status=='Assessed' and r['kind']:
        hist,source=repair_history(r['service'])
        r['estimate']=estimate(r['kind'],hist,15); r['estimate_source']=source.get(r['kind']) if r['estimate'] else None
    r['updates'].append(actor+': '+status+('. Water safety is not confirmed by service restoration.' if r['service']=='Water services' else ''))
    save(c,r); return r

@app.post('/api/reports')
def submit(body:Report):
    s,k,ai=classify(body.description,body.category)
    r=dict(body.model_dump(),id=uuid.uuid4().hex,created=datetime.now(timezone.utc).isoformat(),service=s,kind=k,ai=ai,department=DEPTS.get(s,'Manual review'),status='Received',estimate=None,verified=False,feedback=None,updates=['Report received locally; no provider contacted.'],candidate_ids=[])
    r['safety']=safety_check(body.description)
    with connect() as c:
        r['duplicates']=find_duplicates(r,all_reports(c))
        r['candidate_ids']=[d['id'] for d in r['duplicates']]
        if r['safety']['emergency']: r['updates'].append('Emergency wording detected. If anyone is in danger, call 911.')
        save(c,r)
        return with_impact(c,r)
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
