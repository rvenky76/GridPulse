"""Synthetic multi-service incident and customer experience demonstration."""
import random, statistics
from experience import estimate
from integration import key
SERVICES = {
 'Electricity': {'Power outage':(120,30),'Transformer failure':(180,45)},
 'Road maintenance': {'Pothole':(1440,360),'Damaged pavement':(2880,720),'Road obstruction':(120,40)},
 'Traffic infrastructure': {'Signal outage':(90,25),'Signal malfunction':(150,40),'Streetlight failure':(1440,360)},
 'Water services': {'Water outage':(180,45),'Water main break':(360,90),'Low pressure':(120,35),'Water leak':(240,60)}}

def cases(service,seed,n=40):
    rng=random.Random(seed)
    for i in range(n):
        kind=rng.choice(list(SERVICES[service])); mean,sd=SERVICES[service][kind]
        yield dict(id=f'{service}-{seed}-{i}',service=service,kind=kind,asset=f'{service}-A{i%12}',duration=max(30,round(rng.gauss(mean,sd))),assessment=15,lat=38.63+rng.uniform(-.04,.04),lon=-90.45+rng.uniform(-.04,.04),residual=rng.random()<.1,delay=rng.randint(0,2))

def train(service):
    rows=[r for s in range(10) for r in cases(service,s)]
    return {k:sorted(r['duration'] for r in rows if r['kind']==k) for k in SERVICES[service]}

def priority(case):
    return 'Urgent assessment' if case['kind'] in ('Signal outage','Signal malfunction','Road obstruction','Water main break','Power outage') else 'Routine assessment'

def timeline(case,history,proactive=True):
    end=case['duration']; verify=end+(30 if case['residual'] else 0); cadence=240 if case['service']=='Road maintenance' and case['kind']!='Road obstruction' else 30
    events=[]
    def add(t,status,message): events.append(dict(minute=t,status=status,message=message))
    add(2 if proactive else 15,'Reported',f"{case['kind']} report registered; resolution time not confirmed.")
    if proactive:
        for t in range(15,verify,cadence):
            bounds=estimate(case['kind'],history,t) if t<end else None
            msg=f'Estimated repair completion: minute {bounds[0]}-{bounds[1]} from report; subject to change.' if bounds else 'Reliable completion estimate unavailable.'
            add(t,'In progress',msg+f' Next update within {cadence} minutes or on verification.')
    if case['residual']: add(end,'Follow-up','Main work complete; individual issue remains unresolved.')
    add(verify+(case['delay'] if proactive else 30),'Verified','Simulated service or asset repair verified. Please confirm whether your issue is resolved.')
    return sorted(events,key=lambda e:e['minute'])

def feedback(store,case,resolved,rating,comment=''):
    if not isinstance(resolved,bool) or rating not in range(1,6): raise ValueError('Invalid feedback')
    record=dict(case=case['id'],service=case['service'],asset=case['asset'],resolved=resolved,rating=rating,comment=comment,follow_up=not resolved)
    store.save('multi_service_feedback',key(record),record); return record

def benchmark():
    out=[]
    for service in SERVICES:
        history=train(service); rows=[r for s in range(100,110) for r in cases(service,s)]
        for proactive in (False,True):
            delays=[]; gaps=[]; errors=[]; covered=[]
            for r in rows:
                ev=timeline(r,history,proactive); delays.append(ev[-1]['minute']-r['duration']-(30 if r['residual'] else 0)); gaps.append(max(b-a for a,b in zip([0]+[e['minute'] for e in ev],[e['minute'] for e in ev])))
                bounds=estimate(r['kind'],history,15)
                if bounds: errors.append(abs(sum(bounds)/2-r['duration'])); covered.append(bounds[0]<=r['duration']<=bounds[1])
            out.append(dict(service=service,strategy='Proactive' if proactive else 'Reactive',cases=len(rows),notification_delay=statistics.mean(delays),max_gap=statistics.mean(gaps),repair_mae=statistics.mean(errors) if errors else None,range_coverage=statistics.mean(covered) if covered else None,eligible=len(errors)))
    return out
if __name__=='__main__':
    import json
    print(json.dumps(benchmark(),indent=2))
