"""St. Louis 311 (Citizens' Service Bureau) data: mapping from city problem codes to GridPulse incident types.

Source: https://www.stlouis-mo.gov/data/upload/data-files/csb.zip (updated weekly; one CSV per year).
The city's DESCRIPTION / PROBLEMCODE fields are category labels chosen by the caller or the call-taker,
not the citizen's own words. Electricity is not in this data (the electric utility runs its own
outage reporting), so Power outage and Transformer failure have no city equivalent.

The mapping below is a judgment call made by reading each code's plain-English name. Codes not
listed (trash, trees in general, signs, snow, and so on) are outside GridPulse's 12 incident types.
"""
import csv
from pathlib import Path

CODE_TO_KIND = {
    'Potholes - Residnl': 'Pothole', 'Potholes - Major St': 'Pothole', 'Potholes - Alley': 'Pothole',
    'Other Street Repair': 'Damaged pavement', 'Cave-Ins': 'Damaged pavement',
    'City Tree Down': 'Road obstruction', 'City Tree Limb Down': 'Road obstruction',
    'Signal Dark': 'Signal outage',
    'Signals Flashing': 'Signal malfunction', 'Signal Stuck': 'Signal malfunction', 'Signals out of sync': 'Signal malfunction',
    'Signal Bulb Out': 'Signal malfunction', 'Other Signal Damaged': 'Signal malfunction',
    'Single Light Out': 'Streetlight failure', 'Whole Blk Lights Out': 'Streetlight failure', 'Light Damaged': 'Streetlight failure',
    'Lights ON Daytime': 'Streetlight failure',
    'NOWATER': 'Water outage', 'PRESSURE': 'Low pressure', 'WTR-COMING-UP': 'Water main break',
    'FH-RUNNING': 'Water leak', 'LEAKING-METER': 'Water leak',
}
CATEGORIES = Path(__file__).with_name('data') / 'categories_311.csv'

def category_texts(path=CATEGORIES):
    """City-written wording for each mapped category: the plain-English name and, when present, the
    longer explanation shown to residents. Returns [(text, kind, source)]. Needs data/categories_311.csv
    (made by data/list_categories.py)."""
    if not Path(path).exists(): return []
    out = []
    with open(path, encoding='utf-8') as f:
        for row in csv.DictReader(f):
            kind = CODE_TO_KIND.get(row['problemcode'].strip())
            if not kind: continue
            for field in ('plain_english', 'explanation'):
                text = (row[field] or '').strip()
                if text and (text, kind) not in [(t, k) for t, k, _ in out]: out.append((text, kind, row['problemcode'].strip() + ':' + field))
    return out
