"""Duplicate-report detection that combines place, wording, incident type and time.

For a new report, every open report is scored from 0 to 1:
    score = 0.45 * place + 0.35 * wording + 0.20 * type
place    GPS distance when both reports have coordinates, otherwise how well the typed
         locations match after normalizing spelling ("St" = "Street", "Second" = "2nd").
wording  cosine similarity of character n-grams in the two descriptions.
type     1 if the classified incident type is the same, 0.5 if one is unknown.
A candidate must also pass hard checks: same service, same type when both are known,
still open, reported within WINDOW_DAYS, and place >= MIN_PLACE (some evidence that it is
the same location). If either report has no incident type, wording similarity must also be at
least UNTYPED_MIN_WORDING. Reports at or above THRESHOLD are suggested as possible duplicates.
Nothing is merged automatically. The weights and thresholds are design choices, not
fitted to data; see evaluate_duplicates.py for how they perform on a small test set.
"""
import math, re
from datetime import datetime, timedelta
from sklearn.feature_extraction.text import TfidfVectorizer

W_PLACE, W_TEXT, W_KIND = 0.45, 0.35, 0.20
THRESHOLD, MIN_PLACE = 0.60, 0.60
UNTYPED_MIN_WORDING = 0.50   # added after the journey simulator showed untyped reports linking to unrelated ones
WINDOW_DAYS = 30
GPS_FULL_M, GPS_ZERO_M = 60, 300       # full credit within 60 m, none beyond 300 m

ABBR = {'st': 'street', 'str': 'street', 'ave': 'avenue', 'av': 'avenue', 'rd': 'road', 'dr': 'drive', 'ln': 'lane',
        'blvd': 'boulevard', 'ct': 'court', 'cir': 'circle', 'pl': 'place', 'hwy': 'highway', 'rt': 'route', 'rte': 'route',
        'pkwy': 'parkway', 'n': 'north', 's': 'south', 'e': 'east', 'w': 'west'}
ORDINALS = {'first': '1st', 'second': '2nd', 'third': '3rd', 'fourth': '4th', 'fifth': '5th',
            'sixth': '6th', 'seventh': '7th', 'eighth': '8th', 'ninth': '9th', 'tenth': '10th'}
STREET_TYPES = {'street', 'avenue', 'road', 'drive', 'lane', 'boulevard', 'court', 'circle', 'place', 'highway', 'route', 'parkway', 'way'}
STOP = {'near', 'by', 'the', 'at', 'of', 'in', 'on', 'corner', 'next', 'to', 'across', 'from', 'and', 'an', 'a', 'front', 'behind', 'outside', 'intersection', 'block'}
GENERIC = {'my', 'current', 'location', 'here', 'home', 'gps', 'unknown'}

def parse_place(label):
    """Return (name_tokens, number_tokens, street_types) or None if the label is empty or generic."""
    words = re.findall(r"[a-z0-9]+", (label or '').lower())
    words = [ORDINALS.get(ABBR.get(w, w), ABBR.get(w, w)) for w in words]
    words = [w for w in words if w not in STOP]
    if not words or set(words) <= GENERIC: return None
    types = {w for w in words if w in STREET_TYPES}
    numbers = {w for w in words if any(c.isdigit() for c in w)}
    names = {w for w in words if w not in STREET_TYPES}
    return names, numbers, types

def text_place_score(a, b):
    pa, pb = parse_place(a), parse_place(b)
    if not pa or not pb: return 0.0
    (na, nua, ta), (nb, nub, tb) = pa, pb
    score = len(na & nb) / min(len(na), len(nb)) if na and nb else 0.0
    if nua and nub and nua != nub: score *= 0.5        # different house or cross-street numbers
    if ta and tb and ta != tb: score *= 0.5            # "Elm Avenue" is not "Elm Court"
    return score

def distance_m(a, b):
    p, q = math.radians(a['lat']), math.radians(b['lat']); dl = math.radians(b['lon'] - a['lon'])
    x = math.sin((q - p) / 2) ** 2 + math.cos(p) * math.cos(q) * math.sin(dl / 2) ** 2
    return 12742000 * math.asin(min(1, math.sqrt(x)))

def has_gps(r): return r.get('lat') is not None and r.get('lon') is not None

def place_score(new, old):
    """Return (score, description of the evidence)."""
    if has_gps(new) and has_gps(old):
        d = distance_m(new, old)
        s = 1.0 if d <= GPS_FULL_M else 0.0 if d >= GPS_ZERO_M else (GPS_ZERO_M - d) / (GPS_ZERO_M - GPS_FULL_M)
        return s, f'{round(d)} m apart (GPS)'
    s = text_place_score(new.get('location'), old.get('location'))
    return s, 'same place name' if s >= 0.99 else 'similar place name'

def wording_scores(text, others):
    if not others: return []
    try:
        x = TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5), use_idf=False, sublinear_tf=True).fit_transform([text] + list(others))
        return list((x[0] @ x[1:].T).toarray()[0])
    except ValueError:                                   # text too short to produce any n-grams
        return [0.0] * len(others)

def known(v): return v and v != 'Review required'

def find(new, existing, threshold=THRESHOLD):
    """Possible duplicates of `new` among `existing` reports, best first.
    Each result: dict(id, score, reasons). `new` needs description, location, created."""
    now = datetime.fromisoformat(new['created'])
    pool = []
    for old in existing:
        if old.get('id') == new.get('id') or old.get('status') == 'Verified' or not old.get('created'): continue
        if known(new.get('service')) and known(old.get('service')) and new['service'] != old['service']: continue
        if new.get('kind') and old.get('kind') and new['kind'] != old['kind']: continue
        if now - datetime.fromisoformat(old['created']) > timedelta(days=WINDOW_DAYS): continue
        pool.append(old)
    results = []
    for old, wording in zip(pool, wording_scores(new['description'], [o['description'] for o in pool])):
        place, place_note = place_score(new, old)
        if place < MIN_PLACE: continue
        same_kind = bool(new.get('kind') and old.get('kind'))
        # Without a type for both reports, place alone is weak evidence (a fallen ladder and a burst
        # water main can be on the same street), so similar wording is also required.
        if not same_kind and wording < UNTYPED_MIN_WORDING: continue
        kind = 1.0 if same_kind else 0.5
        score = W_PLACE * place + W_TEXT * float(wording) + W_KIND * kind
        if score < threshold: continue
        reasons = [place_note] + (['similar wording'] if wording >= 0.5 else []) + (['same incident type'] if same_kind else [])
        results.append(dict(id=old['id'], score=round(score, 3), reasons=reasons))
    return sorted(results, key=lambda r: -r['score'])
