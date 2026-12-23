"""Print proposal.html to PDF with Microsoft Edge (headless) and check the competition limits.
Run: python proposal/build_pdf.py   -> proposal/GridPulse_AI_Proposal.pdf and proposal/pdf_check.txt"""
import re, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).parent
HTML, PDF, LOG = HERE / 'proposal.html', HERE / 'GridPulse_AI_Proposal.pdf', HERE / 'pdf_check.txt'
BROWSERS = [r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe', r'C:\Program Files\Google\Chrome\Application\chrome.exe']
exe = next(b for b in BROWSERS if Path(b).exists())
if PDF.exists(): PDF.unlink()
cmd = [exe, '--headless=new', '--disable-gpu', '--no-pdf-header-footer', '--no-first-run',
       f'--user-data-dir={HERE / "_browser_profile"}', f'--print-to-pdf={PDF}', HTML.resolve().as_uri()]
subprocess.run(cmd, timeout=180, capture_output=True)
for _ in range(30):
    if PDF.exists() and PDF.stat().st_size > 0: break
    time.sleep(1)
lines = [f'browser: {exe}']
if not PDF.exists():
    lines.append('ERROR: PDF not created')
else:
    data = PDF.read_bytes()
    pages = len(re.findall(rb'/Type\s*/Page(?!s)', data))
    lines += [f'pdf: {PDF}', f'pages: {pages} (limit 11: title page + 10)', f'size MB: {len(data)/1e6:.2f} (limit 30)',
              'RESULT: ' + ('OK' if pages <= 11 and len(data) < 30e6 else 'OVER LIMIT')]
LOG.write_text('\n'.join(lines), encoding='utf-8'); print('\n'.join(lines))
