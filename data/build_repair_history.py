"""Build real repair-time history from the St. Louis 311 export.
Writes data/repair_history_311.json with minutes from report to closure, by CivicSync incident type,
for a training year (used by the app) and a test year (used only by evaluate_predict.py).

Usage: python data/build_repair_history.py [zip] [train_year] [test_year]   (defaults: ../csb.zip 2024 2025)

Rules: STATUS CLOSED; close timestamps shared by more than 25 requests in a year are treated as bulk
administrative closures and dropped; durations must be over 0 and at most 365 days. Closing a request
is not always the same as completing the repair.
"""
import csv, io, json, sys, zipfile
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from stl311 import CODE_TO_KIND

HERE = Path(__file__).parent
ZIP = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / 'csb.zip'
TRAIN, TEST = (sys.argv[2], sys.argv[3]) if len(sys.argv) > 3 else ('2024', '2025')
BULK, MAX_DAYS = 25, 365

def ts(s):
    s = (s or '').strip()
    try: return datetime.strptime(s[:19], '%Y-%m-%d %H:%M:%S') if s else None
    except ValueError: return None

def year(z, y):
    rows = []
    with z.open(f'{y}.csv') as raw:
        for r in csv.DictReader(io.TextIOWrapper(raw, encoding='utf-8-sig', errors='replace', newline='')):
            kind = CODE_TO_KIND.get(r['PROBLEMCODE'].strip())
            if kind and r['STATUS'].upper() == 'CLOSED': rows.append((kind, r['DATETIMEINIT'], r['DATETIMECLOSED']))
    bulk = {k for k, n in Counter(c for _, _, c in rows if c).items() if n > BULK}
    out, dropped = defaultdict(list), Counter()
    for kind, a, b in rows:
        if b in bulk: dropped['bulk_close'] += 1; continue
        ta, tb = ts(a), ts(b)
        if not ta or not tb: dropped['bad_time'] += 1; continue
        m = (tb - ta).total_seconds() / 60
        if not 0 < m <= MAX_DAYS * 1440: dropped['out_of_range'] += 1; continue
        out[kind].append(round(m))
    return {k: sorted(v) for k, v in out.items()}, dict(dropped)

with zipfile.ZipFile(ZIP) as z:
    train, d1 = year(z, TRAIN); test, d2 = year(z, TEST)
result = dict(source=f'St. Louis CSB (311) export {ZIP.name}', train_year=TRAIN, test_year=TEST,
              rules=f'STATUS CLOSED; bulk closures (>{BULK} requests with one close time) dropped; 0 < duration <= {MAX_DAYS} days; minutes from report to closure',
              dropped=dict(train=d1, test=d2), counts=dict(train={k: len(v) for k, v in train.items()}, test={k: len(v) for k, v in test.items()}),
              train=train, test=test)
(HERE / 'repair_history_311.json').write_text(json.dumps(result), encoding='utf-8')
print('WROTE', HERE / 'repair_history_311.json', result['counts'])
