"""Journey simulator: plays synthetic citizens through every stage of the real API and prints a scorecard.

Run:  python simulate_journeys.py [--incidents 80] [--seed 7]
Writes journey_results.json. Uses a temporary database, so your real reports are not touched.

What it does
  For each simulated incident (a real-world problem with a known type), 1 to 4 citizens report it
  with different wording and different spellings of the place. Some incidents are emergencies,
  some reports are vague. A simulated repair team then moves each incident through the statuses,
  some repairs do not actually work, and citizens answer the "is it fixed?" question truthfully.

What it measures (per stage)
  Detect   reports accepted; emergencies flagged; false emergency alarms
  Analyze  incident type accuracy; share sent to human review; duplicate recall and precision
  Predict  share of assessed reports that get a repair window; share of simulated repairs inside it
  Inform   every status change produced an update the citizen can see; updates per report
  Verify   early "fixed" answers are refused; failed repairs are reopened
  Learn    feedback recorded; mean rating for fixed vs not fixed

Limits: all text is hand-written for this prototype and repair times come from the same synthetic
generator the estimator was built from, so Predict coverage mostly checks the code, not real repairs.
This is a test of system behaviour, not evidence of real-world accuracy.
"""
import argparse, json, random, statistics, tempfile
from collections import Counter
from pathlib import Path
from fastapi.testclient import TestClient
import mobile_api as m
from services import SERVICES
from classifier_data import TEST, SERVICE_OF

# Places, each written several ways by different citizens, with an approximate GPS point.
PLACES = [
 (['Oak St & 5th', 'Oak Street and 5th Street', 'oak st and fifth'], (38.6300, -90.4500)),
 (['Maple Drive', 'Maple Dr', 'maple dr.'], (38.6350, -90.4410)),
 (['Main and Broadway', 'Main St & Broadway', 'Main Street and Broadway'], (38.6270, -90.4600)),
 (['Pine Rd near the library', 'Pine Road', 'pine rd'], (38.6400, -90.4520)),
 (['12 Cedar Lane', 'Cedar Ln', 'cedar lane'], (38.6220, -90.4480)),
 (['Elm Avenue', 'Elm Ave', 'elm ave'], (38.6330, -90.4650)),
 (['Lakeview Blvd', 'Lakeview Boulevard', 'lakeview blvd'], (38.6412, -90.4620)),
 (['Route 9 and Cherry', 'Rt 9 & Cherry', 'route 9 & cherry st'], (38.6180, -90.4550)),
 (['Birch Court', 'Birch Ct', 'birch ct'], (38.6450, -90.4400)),
 (['Second Street', '2nd St', '2nd street'], (38.6250, -90.4380)),
 (['Walnut Street', 'Walnut St', 'walnut st'], (38.6380, -90.4700)),
 (['Hickory Lane', 'Hickory Ln', 'hickory ln'], (38.6200, -90.4680)),
]
EMERGENCY = [
 ('There is a downed power line across the road and it is sparking', 'Power outage'),
 ('I smell gas near the corner and the power is out', 'Power outage'),
 ('A car crashed into the traffic light pole, someone is hurt', 'Signal outage'),
 ('A sinkhole opened in the road', 'Pothole'),
 ('The transformer is on fire and smoking', 'Transformer failure'),
 ('Water main burst and cars are flooded on the street', 'Water main break'),
]
VAGUE = ['something is broken here', 'please fix this', 'it is not working again', 'help, this is a problem']
STAGES = ['Assessed', 'Repair scheduled', 'In progress', 'Verified']

def texts_by_kind():
    out = {}
    for t, k in TEST: out.setdefault(k, []).append(t)
    return out

def run(n_incidents=80, seed=7, emergency_share=0.1, vague_share=0.05, failed_repair_share=0.15, gps_share=0.3):
    rng = random.Random(seed); bank = texts_by_kind()
    tmp = tempfile.TemporaryDirectory(); m.DB = str(Path(tmp.name) / 'sim.db'); c = TestClient(m.app)
    # Each incident is a unique (place, incident type) pair, so two different incidents never have the
    # same place and the same true type. Different types at one place do happen, as in real life.
    combos = [(p, k) for p in range(len(PLACES)) for k in sorted(bank)]; rng.shuffle(combos)
    n_incidents = min(n_incidents, len(combos)); emergency_text = dict((k, t) for t, k in EMERGENCY)
    incidents = []
    for i, (p, kind) in enumerate(combos[:n_incidents]):
        names, gps = PLACES[p]
        emergency = kind in emergency_text and rng.random() < emergency_share * len(bank) / len(emergency_text)
        incidents.append(dict(n=i, kind=kind, service=SERVICE_OF[kind], emergency=emergency, names=names, gps=gps,
                              reporters=rng.choice([1, 1, 2, 2, 3, 4]), fixed=rng.random() >= failed_repair_share, reports=[]))

    sent = []  # (incident, report json, flags)
    # Reports arrive interleaved, the way they would in real life.
    queue = [(inc, j) for inc in incidents for j in range(inc['reporters'])]; rng.shuffle(queue)
    queue.sort(key=lambda x: x[1])            # first reporter of each incident always comes first
    for inc, j in queue:
        vague = rng.random() < vague_share and not inc['emergency']
        dangerous = inc['emergency'] and j == 0          # the first reporter describes the danger
        if dangerous: text = emergency_text[inc['kind']]
        elif vague: text = rng.choice(VAGUE)
        else: text = rng.choice(bank[inc['kind']])
        body = dict(description=text, location=inc['names'][j % len(inc['names'])])
        if rng.random() < gps_share:
            body.update(lat=inc['gps'][0] + rng.uniform(-0.0003, 0.0003), lon=inc['gps'][1] + rng.uniform(-0.0003, 0.0003))
        resp = c.post('/api/reports', json=body)
        r = resp.json() if resp.status_code == 200 else None
        rec = dict(inc=inc['n'], ok=resp.status_code == 200, r=r, vague=vague, dangerous=dangerous)
        inc['reports'].append(rec); sent.append(rec)

    # Analyze: duplicates. A later report should point to an earlier report of the same incident.
    owner = {rec['r']['id']: rec['inc'] for rec in sent if rec['ok']}
    dup_expected = dup_found = linked = linked_right = 0; wrong_links = []
    by_id = {rec['r']['id']: rec['r'] for rec in sent if rec['ok']}
    for inc in incidents:
        for j, rec in enumerate(inc['reports']):
            if not rec['ok']: continue
            ids = rec['r']['candidate_ids']; linked += len(ids); linked_right += sum(owner.get(x) == inc['n'] for x in ids)
            for x in ids:
                if owner.get(x) != inc['n']:
                    o = by_id[x]; other = incidents[owner[x]]
                    wrong_links.append(dict(new=f"{rec['r']['description']} | {rec['r']['location']}", true_type=inc['kind'], classified=rec['r']['kind'],
                                            linked_to=f"{o['description']} | {o['location']}", linked_true_type=other['kind'], linked_classified=o['kind']))
            if j > 0:
                dup_expected += 1; dup_found += any(owner.get(x) == inc['n'] for x in ids)

    # Repair team: assign type where review was needed, then walk through statuses.
    pred_given = pred_assessed = inside = 0; inform_ok = inform_total = 0; early_refused = early_tries = 0
    reopened = failed = 0; ratings_fixed, ratings_not = [], []
    for inc in incidents:
        mean, sd = SERVICES[inc['service']][inc['kind']]; true_minutes = max(30, rng.gauss(mean, sd))
        for rec in inc['reports']:
            if not rec['ok']: continue
            rid = rec['r']['id']
            early_tries += 1; early_refused += c.post(f'/api/reports/{rid}/feedback', json=dict(resolved=True, rating=5)).status_code == 400
            for s in STAGES:
                before = len(c.get(f'/api/reports/{rid}').json()['updates'])
                body = dict(status=s, verified=s == 'Verified')
                if s == 'Assessed' and not rec['r']['kind']: body['kind'] = inc['kind']        # human review step
                after = c.post(f'/api/reports/{rid}/update', json=body)
                inform_total += 1; inform_ok += after.status_code == 200 and len(after.json()['updates']) == before + 1
                if s == 'Assessed' and after.status_code == 200:
                    pred_assessed += 1; est = after.json()['estimate']
                    if est: pred_given += 1; inside += est[0] <= true_minutes <= est[1]
            fixed = inc['fixed']; rating = rng.choice([4, 5]) if fixed else rng.choice([1, 2])
            fb = c.post(f'/api/reports/{rid}/feedback', json=dict(resolved=fixed, rating=rating, comment='' if fixed else 'still broken')).json()
            (ratings_fixed if fixed else ratings_not).append(rating)
            if not fixed: failed += 1; reopened += fb['status'] == 'Follow-up'

    ok = [x for x in sent if x['ok']]
    clear = [x for x in ok if not x['vague']]
    correct = sum(x['r']['kind'] == incidents[x['inc']]['kind'] for x in clear)
    truly_emergency = [x for x in ok if x['dangerous']]
    not_emergency = [x for x in ok if not x['dangerous']]
    pct = lambda a, b: round(a / b, 3) if b else None
    card = dict(
        note='Synthetic journeys through the real API. Text is hand-written; repair times come from the same synthetic generator as the estimator. Tests system behaviour, not real-world accuracy.',
        setup=dict(seed=seed, incidents=n_incidents, reports=len(sent), emergency_share=emergency_share, vague_share=vague_share, failed_repair_share=failed_repair_share, gps_share=gps_share),
        detect=dict(accepted=pct(len(ok), len(sent)), emergencies_flagged=pct(sum(x['r']['safety']['emergency'] for x in truly_emergency), len(truly_emergency)),
                    other_reports_flagged=pct(sum(x['r']['safety']['emergency'] for x in not_emergency), len(not_emergency)), emergency_reports=len(truly_emergency),
                    # Some ordinary test texts do describe danger (e.g. "transformer on fire"), so these need a human look, not automatic scoring.
                    other_flagged_texts=sorted({x['r']['description'] for x in not_emergency if x['r']['safety']['emergency']})),
        analyze=dict(type_accuracy_clear_reports=pct(correct, len(clear)), sent_to_review=pct(sum(x['r']['kind'] is None for x in ok), len(ok)),
                     vague_reports_sent_to_review=pct(sum(x['r']['kind'] is None for x in ok if x['vague']), sum(x['vague'] for x in ok)),
                     duplicate_recall=pct(dup_found, dup_expected), duplicate_precision=pct(linked_right, linked), repeat_reports=dup_expected,
                     wrong_duplicate_links=len(wrong_links),
                     wrong_link_causes=dict(Counter('one report unclassified' if not (w['classified'] and w['linked_classified']) else
                                                    'classifier error' if w['classified'] != w['true_type'] or w['linked_classified'] != w['linked_true_type'] else
                                                    'same type, different place' for w in wrong_links)),
                     wrong_link_examples=wrong_links[:6]),
        predict=dict(repair_window_given=pct(pred_given, pred_assessed), simulated_repairs_inside_window=pct(inside, pred_given)),
        inform=dict(status_changes_with_visible_update=pct(inform_ok, inform_total), status_changes=inform_total),
        verify=dict(early_fixed_answers_refused=pct(early_refused, early_tries), failed_repairs_reopened=pct(reopened, failed), failed_repairs=failed),
        learn=dict(feedback_recorded=pct(len(ratings_fixed) + len(ratings_not), len(ok)),
                   mean_rating_fixed=round(statistics.mean(ratings_fixed), 2) if ratings_fixed else None,
                   mean_rating_not_fixed=round(statistics.mean(ratings_not), 2) if ratings_not else None,
                   learning_note='Ratings are simulated, so they only show that feedback is stored and separable. Real learning needs real feedback.'))
    tmp.cleanup()
    return card

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--incidents', type=int, default=80); ap.add_argument('--seed', type=int, default=7)
    a = ap.parse_args(); card = run(a.incidents, a.seed)
    Path('journey_results.json').write_text(json.dumps(card, indent=2), encoding='utf-8')
    print(card['note']); print('setup:', card['setup'])
    for stage in ('detect', 'analyze', 'predict', 'inform', 'verify', 'learn'):
        print(f'\n{stage.upper()}'); [print(f'  {k:38} {v}') for k, v in card[stage].items()]
