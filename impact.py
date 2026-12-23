"""Incident analysis after a report is submitted: group nearby complaints, set priority from impact,
and predict crew response time from crew availability.

Run on every read, so priorities and arrival estimates always reflect the current set of open reports.

1. Group (incidents)
   Open reports are joined into one incident when they are the same service, a related incident type
   (for example no water, low pressure and a water main break), reported within the type's time window,
   and close together: GPS within the type's radius, or matching place names when GPS is missing.
   Area outages (power, water, signals) use a wide radius because one fault affects many homes;
   point problems (a pothole, one streetlight) use a narrow one.

2. Impact and priority (0 to 100)
   base for the incident type + 30 if any report has emergency wording + 5 per additional report (max 25)
   + affected-household estimate for outage types (max 20) + 1 per 6 hours open (max 10).
   Households = reports / REPORTING_RATE (the same 50% reporting assumption as prediction.py).
   Levels: Critical >= 75, High >= 55, Medium >= 35, otherwise Low.

3. Crew response (simulated crews)
   Incidents are served highest priority first. Each one gets the on-shift crew of the responsible team
   that can arrive soonest: wait until the crew is free + dispatch time + travel (straight-line distance
   x 1.3 at 30 km/h, or a fixed 20 minutes without GPS). The crew is then busy for the on-site work time
   of that incident type before its next job.

All weights, radii, reporting rate, travel speed and work times are illustrative assumptions, not fitted
to data. There is no real crew feed: crew rosters and positions are simulated and editable in the dashboard.
"""
import math, re
from datetime import datetime, timedelta, timezone
from duplicates import distance_m, has_gps, text_place_score

REPORTING_RATE = 0.5
DISPATCH_MIN, SPEED_KMH, NO_GPS_TRAVEL_MIN, MAX_TRAVEL_KM = 10, 30, 20, 50
AREA_TYPES = {'Power outage', 'Transformer failure', 'Water outage', 'Low pressure', 'Water main break', 'Signal outage'}
HOUSEHOLD_TYPES = {'Power outage', 'Transformer failure', 'Water outage', 'Low pressure'}
RELATED = [{'Power outage', 'Transformer failure'}, {'Water outage', 'Low pressure', 'Water main break'},
           {'Signal outage', 'Signal malfunction'}]
BASE = {'Transformer failure': 50, 'Water main break': 50, 'Signal outage': 45, 'Power outage': 40, 'Water outage': 40,
        'Road obstruction': 40, 'Signal malfunction': 30, 'Low pressure': 20, 'Water leak': 20, 'Pothole': 20,
        'Damaged pavement': 15, 'Streetlight failure': 15}
WORK_MIN = {'Power outage': 120, 'Transformer failure': 240, 'Water main break': 360, 'Water outage': 180, 'Low pressure': 90,
            'Water leak': 120, 'Pothole': 60, 'Damaged pavement': 240, 'Road obstruction': 90, 'Signal outage': 90,
            'Signal malfunction': 60, 'Streetlight failure': 60}
WINDOW_H = {k: 12 for k in AREA_TYPES}           # sudden outages: reports within 12 hours belong together
DEFAULT_WINDOW_H = 24 * 30                       # lasting problems: 30 days
RADIUS_AREA_M, RADIUS_POINT_M = 600, 150
OPEN = {'Received', 'Assessed', 'Repair scheduled', 'In progress', 'Follow-up'}
QUEUED = {'Received', 'Assessed', 'Repair scheduled', 'Follow-up'}

DEFAULT_CREWS = [  # (id, team, base lat, base lon) - regional St. Louis City + West County depots
    ('E1', 'Electric utility', 38.6631, -90.5771), ('E2', 'Electric utility', 38.6412, -90.4637), ('E3', 'Electric utility', 38.6270, -90.1994),
    ('P1', 'Public works', 38.5950, -90.5462), ('P2', 'Public works', 38.7131, -90.4298), ('P3', 'Public works', 38.6348, -90.2336),
    ('T1', 'Traffic operations', 38.6365, -90.4432), ('T2', 'Traffic operations', 38.6401, -90.2295),
    ('W1', 'Water utility', 38.6712, -90.4426), ('W2', 'Water utility', 38.5892, -90.2411)]
CREW_NAMES = {
    'E1': 'Chesterfield Substation', 'E2': 'Town & Country Depot', 'E3': 'Downtown St. Louis Grid',
    'P1': 'Ballwin Yard', 'P2': 'Maryland Heights Base', 'P3': 'Midtown Operations',
    'T1': 'I-64 / I-270 Hub', 'T2': 'Grand Center Hub',
    'W1': 'Creve Coeur Plant', 'W2': 'South City Plant'}
CRITICAL_FACILITIES = [  # (name, lat, lon, radius_m) - hospitals, dialysis, schools and cooling centers
    ("St. Luke's Hospital", 38.6548, -90.4485, 500),
    ('Mercy Medical Center', 38.6472, -90.4425, 500),
    ('Parkway West School', 38.6155, -90.5330, 450),
    ('Chesterfield Cooling Ctr', 38.6615, -90.5620, 450),
    ('Barnes-Jewish Hospital', 38.6355, -90.2645, 500)]
FACILITY_WORDS = re.compile(
    r'\b(hospital|dialysis|nursing home|senior center|cooling center|medical center|school drop-?off|school entrance|elementary school)\b', re.I)

def related(a, b):
    if not a or not b: return True                 # untyped report in the same service: place and time decide
    return a == b or any(a in g and b in g for g in RELATED)

def t(r): return datetime.fromisoformat(r['created'])

def near(a, b):
    kinds = {a.get('kind'), b.get('kind')}
    radius = RADIUS_AREA_M if kinds & AREA_TYPES else RADIUS_POINT_M
    if has_gps(a) and has_gps(b):
        d = distance_m(a, b); return d <= radius, f'{round(d)} m apart'
    s = text_place_score(a.get('location'), b.get('location'))
    return s >= 0.6, 'same place name' if s >= 0.99 else 'similar place name'

def link(a, b):
    if a['service'] != b['service'] or a['service'] == 'Review required': return False
    if not related(a.get('kind'), b.get('kind')): return False
    hours = max(WINDOW_H.get(a.get('kind'), DEFAULT_WINDOW_H), WINDOW_H.get(b.get('kind'), DEFAULT_WINDOW_H))
    if abs((t(a) - t(b)).total_seconds()) > hours * 3600: return False
    return near(a, b)[0]

def group(reports):
    """Union-find over open reports. Returns {incident_id: [reports, oldest first]}."""
    rows = sorted([r for r in reports if r.get('status') in OPEN], key=t); parent = list(range(len(rows)))
    def root(i):
        while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for i in range(len(rows)):
        for j in range(i):
            if link(rows[i], rows[j]): parent[root(i)] = root(j)
    out = {}
    for i, r in enumerate(rows): out.setdefault(rows[root(i)]['id'], []).append(r)
    return out

def main_kind(rows):
    kinds = [r['kind'] for r in rows if r.get('kind')]
    return max(kinds, key=lambda k: (BASE.get(k, 20), kinds.count(k))) if kinds else None

def center(rows):
    g = [r for r in rows if has_gps(r)]
    return dict(lat=sum(r['lat'] for r in g) / len(g), lon=sum(r['lon'] for r in g) / len(g)) if g else None

def critical_facility(rows, place=None):
    """Return nearby critical infrastructure name if within radius or explicitly mentioned."""
    if place:
        for name, lat, lon, rad in CRITICAL_FACILITIES:
            if distance_m(place, {'lat': lat, 'lon': lon}) <= rad:
                return name
    for r in rows:
        m = FACILITY_WORDS.search(f"{r.get('description', '')} {r.get('location', '')}")
        if m:
            return m.group(0).lower()
    return None

def priority(rows, now):
    kind = main_kind(rows); n = len(rows); reasons = []; place = center(rows)
    score = BASE.get(kind, 20); reasons.append(f'{kind or "Unclassified"}: base {score}')
    if any((r.get('safety') or {}).get('emergency') for r in rows): score += 30; reasons.append('emergency wording: +30')
    fac = critical_facility(rows, place)
    if fac: score += 15; reasons.append(f'critical facility proximity ({fac}): +15')
    extra = min(25, 5 * (n - 1))
    if extra: score += extra; reasons.append(f'{n} reports nearby: +{extra}')
    households = math.ceil(n / REPORTING_RATE) if kind in HOUSEHOLD_TYPES else None
    if households:
        h = min(20, round(households / 5))
        if h: score += h; reasons.append(f'about {households} households affected (assumes half report): +{h}')
    age_h = max(0, (now - t(rows[0])).total_seconds() / 3600); a = min(10, int(age_h // 6))
    if a: score += a; reasons.append(f'open {age_h:.0f} h: +{a}')
    score = min(100, score)
    level = 'Critical' if score >= 75 else 'High' if score >= 55 else 'Medium' if score >= 35 else 'Low'
    return dict(kind=kind, reports=n, households=households, facility=fac, score=score, level=level, reasons=reasons)

def travel(crew, place):
    if not place: return NO_GPS_TRAVEL_MIN, 'no GPS: fixed 20 min travel assumed'
    km = distance_m(crew, place) / 1000
    if km > MAX_TRAVEL_KM: return NO_GPS_TRAVEL_MIN, 'location outside the simulated service area'
    return km * 1.3 / SPEED_KMH * 60, f'{km:.1f} km away'

def analyze(reports, crews=None, now=None, depts=None):
    """Return {report_id: analysis} for every open report. `crews` is a list of dicts
    (id, team, lat, lon, on_shift); `depts` maps service to team."""
    now = now or datetime.now(timezone.utc)
    crews = [dict(c, free=now) for c in (crews if crews is not None else default_crews()) if c.get('on_shift', True)]
    incidents = group(reports); info = {}
    for iid, rows in incidents.items():
        p = priority(rows, now); info[iid] = dict(p, incident=iid, ids=[r['id'] for r in rows], place=center(rows),
                                                  team=(depts or {}).get(rows[0]['service']), status=rows[-1]['status'])
    queue = sorted(info.values(), key=lambda x: (-x['score'], x['incident']))
    position = {}
    for inc in queue:
        team = inc['team']; mine = [c for c in crews if c['team'] == team]
        if inc['status'] == 'In progress':
            inc.update(crew='on site', arrival_min=0, finish_min=None, note='Crew is working on it'); continue
        if inc['status'] not in QUEUED or not team or not inc['kind']:
            inc.update(crew=None, arrival_min=None, finish_min=None, note='Waiting for a person to review and route it'); continue
        if not mine:
            inc.update(crew=None, arrival_min=None, finish_min=None, note=f'No {team} crew on shift'); continue
        def eta(c):
            mins, why = travel(c, inc['place'])
            return max(0, (c['free'] - now).total_seconds() / 60) + DISPATCH_MIN + mins, why
        crew = min(mine, key=lambda c: eta(c)[0]); arrive, why = eta(crew)
        work = WORK_MIN.get(inc['kind'], 120)
        crew['free'] = now + timedelta(minutes=arrive + work)
        if inc['place']: crew['lat'], crew['lon'] = inc['place']['lat'], inc['place']['lon']
        position[team] = position.get(team, 0) + 1
        base_label = CREW_NAMES.get(crew['id'])
        inc.update(crew=crew['id'], crew_name=base_label, arrival_min=round(arrive), finish_min=round(arrive + work), queue_position=position[team],
                   note=f'{why}' + (f' ({base_label})' if base_label and position[team] == 1 else '') + f'; {position[team] - 1} higher-priority job(s) ahead for {team}')
    return {rid: inc for inc in info.values() for rid in inc['ids']}

def default_crews():
    return [dict(id=i, team=team, lat=lat, lon=lon, on_shift=True) for i, team, lat, lon in DEFAULT_CREWS]
