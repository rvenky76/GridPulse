"""Repair-time history used for the app's repair windows.

For incident types that appear in St. Louis 311, the app uses real minutes-to-closure from the
training year in data/repair_history_311.json (made by data/build_repair_history.py). Types the city
does not handle (electricity) and any type missing from that file fall back to the synthetic history
in services.train(). Each estimate records which source it came from.
"""
import json
from functools import lru_cache
from pathlib import Path
from services import SERVICES, train

FILE = Path(__file__).with_name('data') / 'repair_history_311.json'

@lru_cache(maxsize=1)
def real():
    if not FILE.exists(): return {}, None
    d = json.loads(FILE.read_text(encoding='utf-8'))
    # For live app estimates, prefer the most recent full year in the 311 archive;
    # evaluate_predict.py reads train vs test directly so holdout evaluation remains strictly separate.
    if d.get('test') and d.get('test_year'):
        return d.get('test', {}), d.get('test_year')
    return d.get('train', {}), d.get('train_year')

@lru_cache(maxsize=None)
def history(service):
    """Return ({kind: sorted minutes}, {kind: source label}) for one service."""
    hist, year = real(); synth = train(service); out, source = {}, {}
    for kind in SERVICES[service]:
        if len(hist.get(kind, [])) >= 20: out[kind] = sorted(hist[kind]); source[kind] = f'St. Louis 311 closures, {year}'
        else: out[kind] = synth[kind]; source[kind] = 'synthetic demo history'
    return out, source
