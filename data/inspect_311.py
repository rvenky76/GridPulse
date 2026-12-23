"""Describe the St. Louis 311 (CSB) archive without downloading. Writes data/inspect_report.txt.
Usage: python data/inspect_311.py [path-to-zip]   (default: ../csb.zip next to the project files)
"""
import csv, io, sys, zipfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
ZIP = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / 'csb.zip'
OUT = HERE / 'inspect_report.txt'
KEEP = 60
lines = []
def say(*a): lines.append(' '.join(str(x) for x in a))

try:
    say('zip', ZIP, 'bytes', ZIP.stat().st_size, 'valid zip', zipfile.is_zipfile(ZIP))
    with zipfile.ZipFile(ZIP) as z:
        for info in z.infolist(): say('member', info.filename, info.file_size)
        for info in z.infolist():
            if info.is_dir(): continue
            say('\n=====', info.filename)
            with z.open(info) as raw: say('first bytes:', raw.read(300))
            if not info.filename.lower().endswith(('.csv', '.txt')): continue
            with z.open(info) as raw:
                reader = csv.DictReader(io.TextIOWrapper(raw, encoding='utf-8-sig', errors='replace', newline=''))
                cols = reader.fieldnames or []
                say('columns:', cols)
                counts = {c: Counter() for c in cols}; filled = Counter(); n = 0
                for i, row in enumerate(reader):
                    n += 1
                    if i < 4: say('row', i, dict(row))
                    for c in cols:
                        v = (row.get(c) or '').strip()
                        if v: filled[c] += 1
                        if len(counts[c]) < 5000 or v in counts[c]: counts[c][v[:KEEP]] += 1
                say('row count', n)
                for c in cols:
                    cn = counts[c]
                    say(f'-- {c}: filled {filled[c]}/{n}, distinct {len(cn)}{"+" if len(cn) >= 5000 else ""}; top:',
                        '; '.join(f'{v!r} x{k}' for v, k in cn.most_common(12)))
except Exception as e:
    say('ERROR', type(e).__name__, e)
OUT.write_text('\n'.join(lines), encoding='utf-8')
print('WROTE', OUT)
