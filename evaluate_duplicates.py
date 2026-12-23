"""Compare the old duplicate rule with the new multi-signal detector on pair test sets.

Run:  python evaluate_duplicates.py     (writes duplicate_results.json)

Each report is classified by the trained classifier first, as in the app, so a wrong
classification can cause a missed duplicate. Old rule: same service, same incident type and
exactly the same location text (ignoring case and outer spaces).
"""
import json
from datetime import datetime, timedelta, timezone
from classifier import predict
from duplicates import find, THRESHOLD, MIN_PLACE, W_PLACE, W_TEXT, W_KIND
from duplicates_data import DEV, TEST

NOW = datetime(2026, 12, 22, 12, 0, tzinfo=timezone.utc)

def make(desc, loc, gps, created, id):
    ai = predict(desc)
    service, kind = (ai['service'], ai['kind']) if not ai['review'] else ('Review required', None)
    r = dict(id=id, description=desc, location=loc, service=service, kind=kind, created=created.isoformat(), status='Received')
    if gps: r['lat'], r['lon'] = gps
    return r

def old_rule(new, old):
    return bool(new['kind'] and old['kind'] == new['kind'] and old['service'] == new['service']
                and old['location'].strip().casefold() == new['location'].strip().casefold())

def run(pairs):
    rows = []
    for i, p in enumerate(pairs):
        old = make(*p['a'][:2], p['a'][2], NOW - timedelta(hours=p['age_hours']), f'a{i}')
        new = make(*p['b'][:2], p['b'][2], NOW, f'b{i}')
        found = find(new, [old])
        rows.append(dict(a=p['a'][0] + ' | ' + p['a'][1], b=p['b'][0] + ' | ' + p['b'][1], truth=p['dup'], new=bool(found),
                         score=found[0]['score'] if found else None, old=old_rule(new, old), kinds=[old['kind'], new['kind']]))
    return rows

def metrics(rows, key):
    tp = sum(r['truth'] and r[key] for r in rows); fp = sum(not r['truth'] and r[key] for r in rows)
    fn = sum(r['truth'] and not r[key] for r in rows); tn = sum(not r['truth'] and not r[key] for r in rows)
    precision = tp / (tp + fp) if tp + fp else None; recall = tp / (tp + fn) if tp + fn else None
    f1 = 2 * precision * recall / (precision + recall) if precision and recall else 0.0
    r3 = lambda x: None if x is None else round(x, 3)
    return dict(tp=tp, fp=fp, fn=fn, tn=tn, precision=r3(precision), recall=r3(recall), f1=r3(f1))

def evaluate():
    out = dict(note='Synthetic, hand-written pairs. Not real reports; small sample, so treat percentages as rough.',
               settings=dict(threshold=THRESHOLD, min_place=MIN_PLACE, weights=dict(place=W_PLACE, wording=W_TEXT, type=W_KIND)))
    for name, pairs in (('dev', DEV), ('test', TEST)):
        rows = run(pairs)
        out[name] = dict(pairs=len(rows), duplicates=sum(r['truth'] for r in rows), old_rule=metrics(rows, 'old'), new_detector=metrics(rows, 'new'),
                         errors=[dict(a=r['a'], b=r['b'], truth=r['truth'], score=r['score'], kinds=r['kinds']) for r in rows if r['truth'] != r['new']])
    return out

if __name__ == '__main__':
    r = evaluate()
    with open('duplicate_results.json', 'w', encoding='utf-8') as f: json.dump(r, f, indent=2)
    print(r['note']); print('settings:', r['settings'])
    for name in ('dev', 'test'):
        s = r[name]; print(f"\n{name.upper()}: {s['pairs']} pairs ({s['duplicates']} true duplicates)")
        for label in ('old_rule', 'new_detector'): print(f'  {label:13}', s[label])
        for e in s['errors']: print('  ERROR', 'MISSED' if e['truth'] else 'FALSE ALARM', e['score'], e['kinds'], '|', e['a'], '||', e['b'])
