import math
from datetime import timedelta
from correlation import distance


def predict(homes, groups, crews, as_of, reporting_rate=.5, speed_kmh=35, dispatch_minutes=5):
    if not 0 < reporting_rate <= 1 or speed_kmh <= 0 or dispatch_minutes < 0:
        raise ValueError('Invalid prediction settings')
    incidents={}
    for row in groups:
        if row['incident'] != 'Review' and row['time'] <= as_of:
            incidents.setdefault(row['incident'], []).append(row)
    results=[]
    for key, rows in incidents.items():
        unique={r['household_id']:r for r in rows}; n=len(unique)
        center={k:sum(r[k] for r in unique.values())/n for k in ('lat','lon')}
        estimate=min(len(homes), math.ceil(n/reporting_rate))
        severity='Critical' if estimate>=100 else 'High' if estimate>=50 else 'Moderate' if estimate>=20 else 'Low'
        age=max(0,(as_of-min(r['time'] for r in rows)).total_seconds()/60)
        results.append(dict(incident=key,reported_households=n,estimated_households=estimate,severity=severity,priority=estimate+age*.5,**center))
    available=[dict(c) for c in crews]
    for item in sorted(results,key=lambda x:(-x['priority'],x['incident'])):
        if not available:
            item.update(crew=None,eta_minutes=None,arrival=None); continue
        def eta(c):
            return max(0,(c['available_at']-as_of).total_seconds()/60)+dispatch_minutes+distance(c,item)/1000*1.3/speed_kmh*60
        crew=min(available,key=eta); available.remove(crew)
        minutes=round(eta(crew),1)
        item.update(crew=crew['crew'],eta_minutes=minutes,arrival=as_of+timedelta(minutes=minutes))
    return sorted(results,key=lambda x:-x['priority'])
