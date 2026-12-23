"""Rebuild every result and check the project in one command. Writes check_summary.txt.

Run:  python run_checks.py            (add --pdf to rebuild the proposal PDF, --zip to build the source ZIP)
Steps: real 311 repair history (only if csb.zip is present), all tests, classifier, duplicate and
repair-window evaluations, journey simulator, and a headless load of the Streamlit dashboard.
"""
import subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PY = sys.executable
steps = []
if (ROOT / 'csb.zip').exists(): steps.append(('311 repair history', [PY, 'data/build_repair_history.py', 'csb.zip']))
steps += [('unit tests', [PY, '-m', 'unittest']),
          ('classifier evaluation', [PY, 'evaluate_ai.py']),
          ('duplicate evaluation', [PY, 'evaluate_duplicates.py']),
          ('repair-window evaluation', [PY, 'evaluate_predict.py']),
          ('journey simulator', [PY, 'simulate_journeys.py']),
          ('dashboard load', [PY, '-c', "from streamlit.testing.v1 import AppTest; at=AppTest.from_file('app.py',default_timeout=300).run(); print('DASHBOARD_EXCEPTIONS', len(at.exception)); [print(e.value) for e in at.exception]"])]
if '--pdf' in sys.argv: steps.append(('proposal PDF', [PY, 'proposal/build_pdf.py']))
if '--zip' in sys.argv: steps.append(('source ZIP', [PY, 'make_submission_zip.py']))

out = []
for name, cmd in steps:
    t = time.time(); r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace')
    text = (r.stdout + '\n' + r.stderr).strip()
    (ROOT / f'_out_{name.replace(" ", "_")}.txt').write_text(text, encoding='utf-8')
    tail = [l for l in text.splitlines() if l.strip()][-12:]
    out.append(f'== {name}: exit {r.returncode} ({time.time() - t:.0f}s)\n' + '\n'.join(tail))
(ROOT / 'check_summary.txt').write_text('\n\n'.join(out), encoding='utf-8')
print('\n\n'.join(out))
