"""Print each <section> of proposal.html separately and report how many pages each takes."""
import re, subprocess
from pathlib import Path

HERE = Path(__file__).parent
html = (HERE / 'proposal.html').read_text(encoding='utf-8')
head, body = html.split('<body>', 1)
sections = re.findall(r'<section.*?</section>', body, flags=re.S)
exe = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
tmp = HERE / '_sections'; tmp.mkdir(exist_ok=True)
out = []
for i, s in enumerate(sections, 1):
    h = tmp / f's{i}.html'; p = tmp / f's{i}.pdf'
    h.write_text(head + '<body>' + s + '</body></html>', encoding='utf-8')
    if p.exists(): p.unlink()
    subprocess.run([exe, '--headless=new', '--disable-gpu', '--no-pdf-header-footer', f'--user-data-dir={HERE / "_browser_profile"}',
                    f'--print-to-pdf={p}', h.resolve().as_uri()], timeout=120, capture_output=True)
    n = len(re.findall(rb'/Type\s*/Page(?!s)', p.read_bytes())) if p.exists() else -1
    title = re.search(r'<h1>(.*?)</h1>', s).group(1)
    out.append(f'{i:2} pages={n}  {title}')
(HERE / 'section_pages.txt').write_text('\n'.join(out), encoding='utf-8'); print('\n'.join(out))
