import random
from datetime import timedelta
from data_generator import generate
from correlation import distance


def simulate(seed=42, scenario='mixed'):
    homes,reports=generate(seed,scenario); rng=random.Random(seed+10000)
    as_of=max(r['time'] for r in reports)
    truth={}; used=set()
    for r in reports:
        if r['truth'] is not None:
            truth.setdefault(r['truth'],set()).add(r['household_id']); used.add(r['household_id'])
    by_id={h['household_id']:h for h in homes}
    for key, ids in sorted(truth.items()):
        center={k:sum(by_id[i][k] for i in ids)/len(ids) for k in ('lat','lon')}
        candidates=sorted((h for h in homes if h['household_id'] not in used),key=lambda h:distance(h,center))
        extra=round(len(ids)*rng.uniform(.35,1.8))
        added={h['household_id'] for h in candidates[:extra]}; ids.update(added); used.update(added)
    crews=[dict(crew=f'Crew {i+1}',lat=38.63+rng.uniform(-.02,.02),lon=-90.45+rng.uniform(-.02,.02),available_at=as_of+timedelta(minutes=rng.choice([0,0,10,20]))) for i in range(3)]
    # Hidden simulated travel conditions, not passed to predictor.
    conditions={c['crew']:(rng.uniform(22,45),rng.uniform(1.1,1.6),rng.uniform(3,10)) for c in crews}
    return homes,reports,crews,as_of,truth,conditions


def validate(predictions,groups,truth,crews,conditions,as_of):
    # Only evaluate unambiguous one-to-one cluster matches; expose coverage.
    links={p['incident']:{r['truth'] for r in groups if r['incident']==p['incident'] and r['truth'] is not None} for p in predictions}
    rows=[]; crew_map={c['crew']:c for c in crews}
    for p in predictions:
        ids=links[p['incident']]
        if len(ids)!=1: continue
        key=next(iter(ids))
        if sum(key in v for v in links.values())!=1: continue
        actual=len(truth[key]); actual_eta=None
        if p['crew']:
            c=crew_map[p['crew']]; speed,factor,delay=conditions[p['crew']]
            actual_eta=max(0,(c['available_at']-as_of).total_seconds()/60)+delay+distance(c,p)/1000*factor/speed*60
        rows.append(dict(incident=p['incident'],true_incident=key,actual_households=actual,estimated_households=p['estimated_households'],household_error=abs(actual-p['estimated_households']),actual_eta=actual_eta,estimated_eta=p['eta_minutes'],eta_error=abs(actual_eta-p['eta_minutes']) if actual_eta is not None else None))
    def mean(values): return sum(values)/len(values) if values else None
    return rows,dict(matched=len(rows),true_incidents=len(truth),predicted_incidents=len(predictions),coverage=len(rows)/len(truth) if truth else 0,household_mae=mean([r['household_error'] for r in rows]),eta_mae=mean([r['eta_error'] for r in rows if r['eta_error'] is not None]))
