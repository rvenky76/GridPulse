"""Offline calibration: truth is used only for evaluation and training."""
import math
from statistics import mean
from simulation import simulate, validate
from correlation import correlate
from prediction import predict
from evaluation import evaluate

SCENARIOS = ('mixed','nearby','widespread','delayed','missing')
TRAIN = tuple(range(100,110))
HOLDOUT = tuple(range(200,210))

def collect(seeds, rate=.5, speed=35, delay=5):
    rows=[]; runs=[]
    for seed in seeds:
        for scenario in SCENARIOS:
            h,r,c,t,truth,conditions=simulate(seed,scenario)
            g=correlate(r)
            clean=[{k:v for k,v in x.items() if k!='truth'} for x in g]
            p=predict(h,clean,c,t,rate,speed,delay)
            matched,m=validate(p,g,truth,c,conditions,t)
            # Reject clusters containing false-positive reports as well.
            bad={x['incident'] for x in g if x['truth'] is None}
            matched=[x for x in matched if x['incident'] not in bad]
            by_id={x['incident']:x for x in p}
            for x in matched:
                x.update(seed=seed,scenario=scenario,reported=by_id[x['incident']]['reported_households'])
            rows.extend(matched)
            runs.append(dict(seed=seed,scenario=scenario,matched=len(matched),true_incidents=len(truth),predicted=len(p),**evaluate(r,g)['grouping']))
    return rows,runs

def errors(rows, actual, estimated):
    e=[r[estimated]-r[actual] for r in rows if r[actual] is not None and r[estimated] is not None]
    return dict(n=len(e),mae=mean(map(abs,e)) if e else None,rmse=math.sqrt(mean(x*x for x in e)) if e else None,bias=mean(e) if e else None)

def fit(rows):
    if not rows: raise ValueError('No eligible training outcomes')
    rate=max(.1,min(1.,sum(r['reported'] for r in rows)/sum(r['actual_households'] for r in rows)))
    eta=errors(rows,'actual_eta','estimated_eta')['bias']
    return dict(reporting_rate=rate,eta_offset=-(eta or 0))

def apply(rows, params):
    return [dict(r,estimated_households=min(800,math.ceil(r['reported']/params['reporting_rate'])),estimated_eta=max(0,r['estimated_eta']+params['eta_offset']) if r['estimated_eta'] is not None else None) for r in rows]

def summary(rows):
    return dict(households=errors(rows,'actual_households','estimated_households'),eta=errors(rows,'actual_eta','estimated_eta'))

def experiment(train=TRAIN,holdout=HOLDOUT):
    if set(train)&set(holdout): raise ValueError('Training and holdout seeds overlap')
    training,tr=collect(train); testing,te=collect(holdout)
    params=fit(training); calibrated=apply(testing,params)
    before,after=summary(testing),summary(calibrated)
    return dict(parameters=params,training_runs=len(tr),holdout_runs=len(te),training_matches=len(training),holdout_matches=len(testing),holdout_true=sum(r['true_incidents'] for r in te),holdout_predicted=sum(r['predicted'] for r in te),baseline=before,calibrated=after,improved={k:after[k]['mae']<before[k]['mae'] if before[k]['mae'] is not None else False for k in before},scenarios={s:dict(baseline=summary([r for r in testing if r['scenario']==s]),calibrated=summary([r for r in calibrated if r['scenario']==s])) for s in SCENARIOS},grouping_runs=te)

if __name__=='__main__':
    import json
    print(json.dumps(experiment(),indent=2))
