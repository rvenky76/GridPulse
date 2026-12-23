"""List every 311 category in recent years with counts and the city's plain-English wording.
Writes data/categories_311.csv. Usage: python data/list_categories.py [zip]"""
import csv, io, sys, zipfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
ZIP = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / 'csb.zip'
YEARS = ('2024.csv', '2025.csv', '2026.csv')
count, plain, expl, closed = Counter(), {}, {}, Counter()
with zipfile.ZipFile(ZIP) as z:
    for name in YEARS:
        with z.open(name) as raw:
            for row in csv.DictReader(io.TextIOWrapper(raw, encoding='utf-8-sig', errors='replace', newline='')):
                key = (row['GROUP'], row['PROBLEMCODE'])
                count[key] += 1; closed[key] += row['STATUS'].upper() == 'CLOSED'
                plain.setdefault(key, row['PLAIN_ENGLISH_NAME_FOR_PROBLEMCODE']); expl.setdefault(key, row['EXPLANATION'])
with open(HERE / 'categories_311.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow(['group', 'problemcode', 'count_2024_2026', 'closed', 'plain_english', 'explanation'])
    for (g, p), n in sorted(count.items(), key=lambda x: (x[0][0], -x[1])):
        w.writerow([g, p, n, closed[(g, p)], plain[(g, p)], expl[(g, p)][:200]])
print('WROTE', HERE / 'categories_311.csv', len(count))
