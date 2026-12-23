"""Rebuild the PDF, count pages per section, rebuild the source ZIP; write proposal/final_check.txt with a timestamp."""
import subprocess, sys
from datetime import datetime
from pathlib import Path
HERE = Path(__file__).parent; ROOT = HERE.parent; PY = sys.executable
for f in ('pdf_check.txt', 'section_pages.txt'): (HERE / f).unlink(missing_ok=True)
subprocess.run([PY, str(HERE / 'section_pages.py')], cwd=ROOT, capture_output=True)
subprocess.run([PY, str(HERE / 'build_pdf.py')], cwd=ROOT, capture_output=True)
z = subprocess.run([PY, 'make_submission_zip.py'], cwd=ROOT, capture_output=True, text=True)
text = [f'checked {datetime.now():%Y-%m-%d %H:%M:%S}', (HERE / 'pdf_check.txt').read_text(encoding='utf-8'),
        (HERE / 'section_pages.txt').read_text(encoding='utf-8'), z.stdout.strip()]
(HERE / 'final_check.txt').write_text('\n'.join(text), encoding='utf-8'); print('\n'.join(text))
