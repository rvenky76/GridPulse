"""Build a clean source ZIP of the project for sharing or submission.

Run:  python make_submission_zip.py     -> ../GridPulse_AI_source.zip (next to this folder)

Left out: the raw 311 downloads (csb.zip files, about 130 MB), local databases with demo reports,
Python caches, browser profiles and temporary build folders or logs. Kept: all code, tests,
results files, the proposal source and PDF, and the small derived data files (category list,
311 evidence and repair history) so every result can be checked without the raw download.
"""
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT.parent / 'GridPulse_AI_source.zip'
SKIP_DIRS = {'.git', '__pycache__', '.venv', '_browser_profile', '_sections', '_preview', 'csb', '.pytest_cache'}
SKIP_SUFFIX = {'.zip', '.sqlite3', '.db', '.pyc', '.log'}
SKIP_NAMES = {'pip_install.log'}

def keep(p):
    rel = p.relative_to(ROOT)
    if any(part in SKIP_DIRS or part.startswith('_') for part in rel.parts[:-1]): return False
    if p.suffix.lower() in SKIP_SUFFIX or p.name in SKIP_NAMES: return False
    if p.name.startswith('_') and p.suffix == '.txt': return False
    return True

files = sorted(p for p in ROOT.rglob('*') if p.is_file() and keep(p))
with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as z:
    for p in files: z.write(p, Path('GridPulse_3') / p.relative_to(ROOT))
print(f'WROTE {OUT}  files={len(files)}  MB={OUT.stat().st_size / 1e6:.2f}')
