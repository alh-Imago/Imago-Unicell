#!/usr/bin/env python3
"""test_build_score_manual_v1.py (ledger #1920): the S-Core manual generator.  Checks: it builds into a temporary file, every document in SECTIONS has a tab and a section, the page makes no network calls, the page script parses (node), the tables and code blocks were rendered (the `markdown` package), and every document it names exists.  Prints ALL PASSED or FAILED n."""
import os, re, sys, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import build_score_manual_v1 as B
bad = [0]
def check(name, ok):
    print('%-110s %s' % (name, 'ok' if ok else 'FAIL')); bad[0] += (not ok)
tmp = os.path.join(tempfile.mkdtemp(), 'm.html'); B.build(tmp); page = open(tmp, encoding='utf-8').read()
check('every document named in SECTIONS exists', all(os.path.exists(os.path.join(HERE, fn)) for _, _, fn, _ in B.SECTIONS))
check('one tab and one section per document', page.count('data-id=') == len(B.SECTIONS) and page.count('<section id="s-') == len(B.SECTIONS))
frame = page.split('<main>')[0] + page.split('</main>')[1]   # the page's own head, header and script; the documents' text may talk about fetch
check('no network calls in the page itself (no fetch, XMLHttpRequest, WebSocket, http script or link outside the documents)', not re.search(r'fetch\(|XMLHttpRequest|WebSocket|<script[^>]+src=|<link[^>]+href=|https?://', frame))
check('the manual v4 is in it (a heading from its own text)', 'JTAG now, PCIe later' in page and 'The import guide' in page)
check('tables and code blocks were rendered (markdown package)', '<table>' in page and '<pre><code' in page)
js = re.search(r'<script>(.*)</script>', page, re.S).group(1); jf = os.path.join(os.path.dirname(tmp), 'p.js'); open(jf, 'w').write(js)
try: r = subprocess.run(['node', '--check', jf], capture_output=True, text=True); ok = r.returncode == 0
except FileNotFoundError: ok = False
check('the page script parses with node --check (FAILS if node is not installed, so it cannot be skipped by accident)', ok)
print('ALL PASSED' if not bad[0] else 'FAILED %d' % bad[0]); sys.exit(1 if bad[0] else 0)
