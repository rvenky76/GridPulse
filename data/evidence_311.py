"""Summary statistics from the St. Louis 311 export, used as evidence in the proposal.
Writes data/evidence_311.json. Usage: python data/evidence_311.py [zip]

Time to close = DATETIMECLOSED minus DATETIMEINIT for requests with STATUS CLOSED. Excluded:
negative or zero times, times over 365 days, and close timestamps shared by more than 25
requests (bulk administrative closures, not repairs). Closing a request is not the same as
fixing the problem, so these are upper-level indicators of how long residents wait for an
answer, not measured repair times.
"""
import csv, io, json, statistics, sys, zipfile
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from stl311 import CODE_TO_KIND

HERE = Path(__file__).parent
ZIP = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / 'csb.zip'
YEAR = '2025.csv'

def ts(s):
    s = (s or '').strip()
    if not s: return None
    try: return datetime.strptime(s[:19], '%Y-%m-%d %H:%M:%S')
    except ValueError: return None

def pct(vals, q):
    vals = sorted(vals); return vals[min(len(vals) - 1, int(q * (len(vals) - 1)))]

rows = []
with zipfile.ZipFile(ZIP) as z:
    with z.open(YEAR) as raw:
        for r in csv.DictReader(io.TextIOWrapper(raw, encoding='utf-8-sig', errors='replace', newline='')):
            rows.append({k: r[k] for k in ('PROBLEMCODE', 'STATUS', 'DATETIMEINIT', 'DATETIMECLOSED', 'CALLERTYPE', 'GROUP')})

closed_counts = Counter(r['DATETIMECLOSED'] for r in rows if r['DATETIMECLOSED'])
bulk = {k for k, n in closed_counts.items() if n > 25}
by_kind = defaultdict(list); req_kind = Counter(); cancel_kind = Counter()
for r in rows:
    kind = CODE_TO_KIND.get(r['PROBLEMCODE'].strip())
    if not kind: continue
    req_kind[kind] += 1; cancel_kind[kind] += r['STATUS'].upper() == 'CANCEL'
    if r['STATUS'].upper() != 'CLOSED' or r['DATETIMECLOSED'] in bulk: continue
    a, b = ts(r['DATETIMEINIT']), ts(r['DATETIMECLOSED'])
    if not a or not b: continue
    days = (b - a).total_seconds() / 86400
    if 0 < days <= 365: by_kind[kind].append(days)

out = dict(
    source='St. Louis CSB (311) export csb.zip, file ' + YEAR,
    requests=len(rows),
    problem_codes=len({r['PROBLEMCODE'].strip() for r in rows}),
    groups=len({r['GROUP'] for r in rows}),
    status=dict(Counter(r['STATUS'].upper() for r in rows).most_common(6)),
    caller_types=dict(Counter(r['CALLERTYPE'] or 'blank' for r in rows).most_common(6)),
    bulk_close_timestamps_excluded=len(bulk),
    mapped_requests=sum(req_kind.values()),
    by_type={k: dict(requests=req_kind[k], cancelled=cancel_kind[k], closed_with_time=len(v),
                     median_days=round(statistics.median(v), 1), p90_days=round(pct(v, .9), 1), share_over_7_days=round(sum(x > 7 for x in v) / len(v), 3))
             for k, v in sorted(by_kind.items(), key=lambda x: -req_kind[x[0]])},
)
(HERE / 'evidence_311.json').write_text(json.dumps(out, indent=2), encoding='utf-8')
print('WROTE', HERE / 'evidence_311.json')
