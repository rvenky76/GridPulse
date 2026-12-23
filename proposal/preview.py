"""Screenshot selected sections at US Letter size (96 dpi) for a visual check. Writes proposal/_preview/pN.png."""
import re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).parent
html = (HERE / 'proposal.html').read_text(encoding='utf-8')
head, body = html.split('<body>', 1)
sections = re.findall(r'<section.*?</section>', body, flags=re.S)
screen = '<style>@media screen { body { width: 8.5in; padding: 0.7in 0.8in; margin: 0; } section { break-after: auto; } }</style>'
exe = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
out = HERE / '_preview'; out.mkdir(exist_ok=True)
for n in [int(x) for x in sys.argv[1:]] or range(1, len(sections) + 1):
    h = out / f'p{n}.html'; png = out / f'p{n}.png'
    h.write_text(head.replace('</head>', screen + '</head>') + '<body>' + sections[n - 1] + '</body></html>', encoding='utf-8')
    subprocess.run([exe, '--headless=new', '--disable-gpu', '--hide-scrollbars', f'--user-data-dir={HERE / "_browser_profile"}',
                    '--window-size=816,1056', f'--screenshot={png}', h.resolve().as_uri()], timeout=120, capture_output=True)
print('done')
