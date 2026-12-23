"""Test the repair-window estimator on real St. Louis 311 outcomes.

Run:  python evaluate_predict.py     (needs data/repair_history_311.json; writes predict_results.json)

For each incident type, the window is the app's rule: the 10th to 90th percentile of past durations
longer than the 15-minute assessment point (experience.estimate). Two histories are compared on the
same real test-year requests:
  synthetic   the made-up history the prototype used before (services.train)
  real 311    minutes to closure from the training year
Coverage is the share of test requests that closed inside the window; an honest 10-90 window should
cover about 80%. Closure is not always completion of the repair.
"""
import json, statistics
from pathlib import Path
from experience import estimate, estimate_iqr
from services import SERVICES, train
from classifier_data import SERVICE_OF

FILE = Path(__file__).with_name('data') / 'repair_history_311.json'
ASSESS = 15

def days(m): return round(m / 1440, 2)

def score(window, actual):
    if not window: return None
    lo, hi = window; mid = (lo + hi) / 2
    return dict(window_days=[days(lo), days(hi)], coverage=round(sum(lo <= a <= hi for a in actual) / len(actual), 3),
                median_abs_error_days=days(statistics.median(abs(a - mid) for a in actual)))

def run():
    d = json.loads(FILE.read_text(encoding='utf-8')); rows = {}; tot = dict(synthetic=[0, 0], real=[0, 0], typical=[0, 0])
    for kind, test in d['test'].items():
        actual = sorted(m for m in test if m > ASSESS)
        if len(actual) < 20: continue
        synth = train(SERVICE_OF[kind])[kind]; real = sorted(d['train'].get(kind, []))
        s = score(estimate(kind, {kind: synth}, ASSESS), actual)
        r = score(estimate(kind, {kind: real}, ASSESS), actual)
        typ = score(estimate_iqr(kind, {kind: real}, ASSESS), actual)
        act_iqr = estimate_iqr(kind, {kind: actual}, ASSESS)
        tr_rem = [m for m in real if m > ASSESS]
        rows[kind] = dict(
            test_requests=len(actual),
            train_median_days=days(statistics.median(tr_rem)) if tr_rem else None,
            median_actual_days=days(statistics.median(actual)),
            actual_iqr_days=[days(act_iqr[0]), days(act_iqr[1])] if act_iqr else None,
            synthetic=s,
            real_311_typical=typ,
            real_311=r,
        )
        for key, x in (('synthetic', s), ('real', r), ('typical', typ)):
            if x: tot[key][0] += x['coverage'] * len(actual); tot[key][1] += len(actual)
    return dict(note='Windows built from one year of St. Louis 311 closures and tested on the next year. Typical = 25th-75th percentile IQR; 80% bound = 10th-90th percentile. Closure is not always repair completion. Electricity is not in city data.',
                train_year=d['train_year'], test_year=d['test_year'], assessment_minutes=ASSESS, target_coverage=0.8,
                overall_coverage=dict(synthetic=round(tot['synthetic'][0] / tot['synthetic'][1], 3) if tot['synthetic'][1] else None,
                                      real_311_typical=round(tot['typical'][0] / tot['typical'][1], 3) if tot['typical'][1] else None,
                                      real_311=round(tot['real'][0] / tot['real'][1], 3) if tot['real'][1] else None),
                by_type=rows)

if __name__ == '__main__':
    r = run(); Path('predict_results.json').write_text(json.dumps(r, indent=2), encoding='utf-8')
    print(r['note']); print(f"train {r['train_year']} -> test {r['test_year']}; overall coverage (target ~80%):", r['overall_coverage'])
    print('%-22s %7s %8s | %-24s | %-24s | %-24s' % ('type', 'tests', 'median d', 'synthetic 10-90 / cov', '311 typical IQR / cov', '311 80% bound / cov'))
    for k, x in r['by_type'].items():
        f = lambda s: f"{s['window_days'][0]}-{s['window_days'][1]} d / {s['coverage']:.0%}" if s else 'none'
        print('%-22s %7d %8.1f | %-24s | %-24s | %-24s' % (k, x['test_requests'], x['median_actual_days'], f(x['synthetic']), f(x.get('real_311_typical')), f(x['real_311'])))
