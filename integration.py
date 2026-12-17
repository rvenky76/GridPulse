"""Reproducible synthetic workflow and persistent audit trail."""
import hashlib,json,sqlite3,math
from contextlib import closing
from simulation import simulate,validate
from correlation import correlate
from prediction import predict
from evaluation import evaluate
from communication import message,recipients,STATUSES
from learning import experiment

def encode(x): return json.dumps(x,sort_keys=True,default=str)
def key(x): return hashlib.sha256(encode(x).encode()).hexdigest()[:24]

def run(seed=42,scenario='mixed',radius=500,window=30,calibration=None):
    config=dict(seed=seed,scenario=scenario,radius=radius,window=window,calibration=calibration)
    homes,reports,crews,t,truth,conditions=simulate(seed,scenario)
    groups=correlate(reports,radius,window)
    clean=[{k:v for k,v in r.items() if k!='truth'} for r in groups]
    p=predict(homes,clean,crews,t)
    if calibration:
        from datetime import timedelta
        for x in p:
            if calibration.get('use_households'):
                x['estimated_households']=min(len(homes),math.ceil(x['reported_households']/calibration['reporting_rate']))
                n=x['estimated_households']; x['severity']='Critical' if n>=100 else 'High' if n>=50 else 'Moderate' if n>=20 else 'Low'
            if calibration.get('use_eta') and x['eta_minutes'] is not None:
                x['eta_minutes']=round(max(0,x['eta_minutes']+calibration['eta_offset']),1); x['arrival']=t+timedelta(minutes=x['eta_minutes'])
    q=evaluate(reports,groups)
    passed=q['detection']['precision']>=.95 and q['detection']['recall']>=.95 and q['grouping']['f1']>=.90 and q['merge_rate']<=.05 and q['split_rate']<=.05
    rows,metrics=validate(p,groups,truth,crews,conditions,t)
    return dict(run_id=key(config),config=config,homes=homes,groups=clean,crews=crews,as_of=t,predictions=p,quality=q,passed=passed,outcomes=rows,metrics=metrics)

class Store:
    def __init__(self,path='civicsync.sqlite3'):
        self.path=path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS records (kind TEXT, id TEXT, payload TEXT, PRIMARY KEY(kind,id))')
    def save(self,kind,id,payload):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('INSERT OR IGNORE INTO records VALUES (?,?,?)',(kind,id,encode(payload)))
    def records(self,kind):
        with closing(sqlite3.connect(self.path)) as db:
            return [json.loads(x[0]) for x in db.execute('SELECT payload FROM records WHERE kind=? ORDER BY rowid',(kind,))]
    def persist(self,r):
        self.save('run',r['run_id'],r)
    def notify(self,r,incident,status,channel,household=None,confirmed=False):
        p=next(x for x in r['predictions'] if x['incident']==incident)
        if household is not None and (not r['passed'] or household not in recipients(r['groups'],incident)): raise ValueError('Recipient not eligible')
        if status=='Restored' and not r['passed']: raise ValueError('Restoration blocked by quality gate')
        if status in ('Crew dispatched','Crew on site') and not p['crew']: raise ValueError('No crew assigned')
        previous=[x for x in self.records('notification') if x['run_id']==r['run_id'] and x['incident']==incident]
        if previous and STATUSES.index(status)<max(STATUSES.index(x['status']) for x in previous): raise ValueError('Cannot reverse incident lifecycle')
        record=message(p,status,channel,r['as_of'],household,confirmed,r['passed']); record['run_id']=r['run_id']
        self.persist(r); self.save('notification',key(record),record); return record
    def learn(self):
        result=experiment(); self.save('calibration',key(result),result); return result

def approved_parameters(result):
    # ETA only: household calibration did not demonstrate improvement; preserve priority and assignment.
    if not result['improved']['eta']: raise ValueError('ETA calibration did not improve holdout MAE')
    return dict(**result['parameters'],use_eta=True,use_households=False)

if __name__=='__main__':
    for s in ('mixed','nearby','widespread','delayed','missing'):
        r=run(scenario=s); print(s,len(r['predictions']),r['passed'],r['metrics'])
