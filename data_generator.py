import random
from datetime import datetime, timedelta

def generate(seed=42, scenario='mixed'):
    r=random.Random(seed)
    homes=[dict(household_id=f'H{i:04}',lat=38.63+r.uniform(-.025,.025),lon=-90.45+r.uniform(-.025,.025)) for i in range(800)]
    centers=[(38.62,-90.46),(38.64,-90.44),(38.63,-90.45)]
    if scenario=='nearby': centers=[(38.63,-90.45),(38.631,-90.45)]
    if scenario=='widespread': centers=[(38.63,-90.45)]
    if scenario=='high_noise_sparse': centers=[(38.63,-90.45),(38.6315,-90.451)]
    reports=[]; used=set(); start=datetime(2026,1,1,12)
    def add(h,text,t,truth):
        reports.append(dict(**h,report_id=f'R{len(reports):04}',text=text,time=t,truth=truth))
    count = 45 if scenario=='widespread' else 10 if scenario=='high_noise_sparse' else 25
    for j,(lat,lon) in enumerate(centers):
        candidates=sorted((h for h in homes if h['household_id'] not in used),key=lambda h:(h['lat']-lat)**2+(h['lon']-lon)**2)
        for i,h in enumerate(candidates[:count]):
            used.add(h['household_id']); t=start+timedelta(minutes=r.randrange(20)+(45 if scenario=='delayed' and i%3==0 else 0))
            add(h,r.choice(['Power is out','No electricity at home','Lights went out','Entire house has no power','Everything went dark']),t,f'I{j}')
            if i%7==0: add(h,'Still no power',t+timedelta(minutes=2),f'I{j}')
    for h in r.sample(homes, 45 if scenario=='high_noise_sparse' else 25):
        add(h,r.choice(['Electricity bill question','Power is back','No outage here','How to report a power outage?','Streetlight flickering','Power outlet broken']),start,None)
    if scenario=='missing': reports[0]['lat']=None
    if scenario=='high_noise_sparse':
        for k in range(min(3, len(reports))): reports[k]['lat']=None
    r.shuffle(reports)
    return homes,reports
