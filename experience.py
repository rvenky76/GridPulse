"""Offline customer experience simulation; no external messaging or utility access."""
import random, statistics
from integration import key

def cases(seed, n=40):
    rng=random.Random(seed)
    for i in range(n):
        kind=rng.choice(['equipment','vegetation','unknown'])
        duration=max(20,round(rng.gauss({'equipment':120,'vegetation':75,'unknown':100}[kind],25)))
        yield dict(id=f'{seed}-{i}',kind=kind,duration=duration,assessment=15,household=f'H{rng.randrange(800):04}',residual=rng.random()<.1,call_draw=rng.random(),delivery_delay=rng.randint(0,2))

def train(seeds=range(10)):
    rows=[r for s in seeds for r in cases(s)]
    return {k: sorted(r['duration'] for r in rows if r['kind']==k) for k in ('equipment','vegetation')}

def estimate(kind, history, elapsed):
    vals=history.get(kind,[])
    if len(vals)<20 or elapsed>=vals[-1]: return None
    remaining=[v for v in vals if v>elapsed]
    if len(remaining)<20: return None
    return (remaining[int(.1*(len(remaining)-1))],remaining[int(.9*(len(remaining)-1))])

def estimate_iqr(kind, history, elapsed):
    """Typical repair window: 25th to 75th percentile (interquartile range) of remaining durations."""
    vals=history.get(kind,[])
    if len(vals)<20 or elapsed>=vals[-1]: return None
    remaining=[v for v in vals if v>elapsed]
    if len(remaining)<20: return None
    return (remaining[int(.25*(len(remaining)-1))],remaining[int(.75*(len(remaining)-1))])

def timeline(case,history,proactive=True):
    end=case['duration']; events=[]
    def add(t,status,body): events.append(dict(minute=t,status=status,message=body))
    add(2 if proactive else 15,'Detected','Possible outage registered; restoration time not confirmed.')
    if proactive:
        for t in range(15,end,30):
            interval=estimate(case['kind'],history,t)
            msg=(f'Estimated restoration at minute {interval[0]}–{interval[1]} from outage start; subject to change.' if interval else 'Reliable restoration estimate unavailable.')
            add(t,'Investigating',msg+f' Next update within 30 minutes or on verified restoration.')
    else: add(15,'Investigating','Restoration time not confirmed.')
    verified=end+(20 if case['residual'] else 0)
    if case['residual']: add(end,'Follow-up','Main repair complete; household still without power. Follow-up opened.')
    add(verified+(case['delivery_delay'] if proactive else 30),'Restored','Simulated household restoration verified. Please confirm service and rate communication.')
    return sorted(events,key=lambda e:e['minute'])

def benchmark():
    history=train(); rows=[r for s in range(100,110) for r in cases(s)]
    out={}
    for mode in (False,True):
        delays=[]; gaps=[]; calls=[]; covered=[]; errors=[]
        for r in rows:
            ev=timeline(r,history,mode); verified=r['duration']+(20 if r['residual'] else 0)
            delays.append(ev[-1]['minute']-verified)
            gaps.append(max(b-a for a,b in zip([0]+[e['minute'] for e in ev],[e['minute'] for e in ev])))
            # Explicit behavioral assumption, not measured customer behavior.
            calls.append(int(r['call_draw'] < (.25 if mode else .60)))
            if mode:
                interval=estimate(r['kind'],history,15)
                if interval:
                    covered.append(interval[0]<=r['duration']<=interval[1]); errors.append(abs(sum(interval)/2-r['duration']))
        out['proactive' if mode else 'reactive']=dict(cases=len(rows),mean_notification_delay=statistics.mean(delays),mean_max_update_gap=statistics.mean(gaps),assumed_calls=sum(calls),range_coverage=statistics.mean(covered) if covered else None,range_count=len(covered),midpoint_mae=statistics.mean(errors) if errors else None)
    return out

def feedback(store,case,restored,rating,comment=''):
    if restored not in (True,False) or rating not in range(1,6): raise ValueError('Invalid feedback')
    record=dict(case=case['id'],household=case['household'],restored=restored,rating=rating,comment=comment,follow_up=not restored)
    store.save('customer_feedback',key(record),record); return record

if __name__=='__main__':
    import json
    print(json.dumps(benchmark(),indent=2))
