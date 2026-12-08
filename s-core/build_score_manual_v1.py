#!/usr/bin/env python3
"""build_score_manual_v1.py (ledger #1920): bakes the S-Core documents into ONE self-contained web page, s-core/score_manual_v1.html (the S-Core generator that S_CORE_TODO.md D asks for, #1524; it does not use or change docs/build_manual.py, which is the UniCell manual).

Run from anywhere:   python3 s-core/build_score_manual_v1.py
The page has no network calls: each document is turned into HTML here, at build time, and embedded, so it opens by double-click, offline.  A row of tabs at the top switches documents.
Uses the `markdown` package when it is installed (tables and code blocks); without it each document is shown as plain preformatted text (the page says so).
Re-run it after editing any document in SECTIONS.  The documents are the source of truth; the page is a copy.
"""
import os, sys, html

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'score_manual_v1.html')

# (tab label, title, file in s-core/, what it is)
SECTIONS = [
    ('Overview', 'S-Core: the overview', 'README.md', 'What S-Core is, the quick start, what to read, the current files and the tests.'),
    ('Manual', 'The user manual (draft v4)', 'S_CORE_MANUAL_v4.md', 'From "I have the card" to "my own jobs run, and I know the limits".'),
    ('Import', 'The import guide', 'IMPORT_GUIDE_v1.md', 'Data files into numbers: recipes, the shell command import, the Import editor, the checking tools.'),
    ('Unmixing', 'The unmixing flow guide', 'UNMIX_FLOW_GUIDE_v1.md', 'The big job cut into units: every command and flag, what was measured, how to reuse it.'),
    ('Commands', 'Every shell command (generated)', 'SHELL_v49.md', 'The shell\'s own command list, written by `score_shell_v49.py --write-help`.'),
    ('To do', 'What is done and what is open', 'S_CORE_TODO.md', 'The living to-do list, by section.'),
]

CSS = """
body{font-family:system-ui,Segoe UI,Arial,sans-serif;margin:0;color:#1d2530;background:#fafbfc}
header{position:sticky;top:0;background:#14202e;color:#fff;padding:8px 14px;z-index:5}
header b{margin-right:14px}
nav a{color:#cfe3ff;text-decoration:none;margin-right:6px;padding:4px 10px;border-radius:4px;display:inline-block}
nav a:hover{background:#2a4666}
nav a.on{background:#cfe3ff;color:#14202e}
main{max-width:980px;margin:0 auto;padding:10px 22px 60px}
section{display:none}
section.on{display:block}
.what{color:#566; font-style:italic}
table{border-collapse:collapse;margin:10px 0;font-size:.92em}
td,th{border:1px solid #c9d1da;padding:4px 8px;vertical-align:top}
th{background:#eaf0f6}
code{background:#eef1f4;padding:1px 4px;border-radius:3px;font-size:.92em}
pre{background:#14202e;color:#e8eef5;padding:10px 12px;border-radius:5px;overflow:auto}
pre code{background:none;color:inherit}
h1{font-size:1.5em} h2{margin-top:1.6em;border-bottom:1px solid #dde3ea;padding-bottom:3px}
.note{background:#fff7dd;border:1px solid #e6d58a;padding:6px 10px;border-radius:4px}
"""

JS = """
function show(id){document.querySelectorAll('section').forEach(function(s){s.classList.toggle('on',s.id==='s-'+id)});
 document.querySelectorAll('nav a').forEach(function(a){a.classList.toggle('on',a.dataset.id===id)});
 try{history.replaceState(null,'','#'+id)}catch(e){} window.scrollTo(0,0)}
document.querySelectorAll('nav a').forEach(function(a){a.addEventListener('click',function(e){e.preventDefault();show(a.dataset.id)})});
show((location.hash||'#overview').slice(1).toLowerCase() || 'overview');
"""


def render(text):
    try:
        import markdown
    except ImportError:
        return '<p class="note">The `markdown` package is not installed here, so this document is shown as plain text.</p><pre>%s</pre>' % html.escape(text), False
    return markdown.markdown(text, extensions=['tables', 'fenced_code', 'sane_lists']), True


def build(out=OUT):
    tabs, secs, plain = [], [], []
    for tab, title, fn, what in SECTIONS:
        path = os.path.join(HERE, fn)
        if not os.path.exists(path): raise SystemExit('missing document: %s' % path)
        body, ok = render(open(path, encoding='utf-8').read())
        if not ok: plain.append(fn)
        tid = tab.lower().replace(' ', '')
        tabs.append('<a href="#%s" data-id="%s">%s</a>' % (tid, tid, html.escape(tab)))
        secs.append('<section id="s-%s"><p class="what">%s &mdash; <code>s-core/%s</code></p>%s</section>' % (tid, html.escape(what), html.escape(fn), body))
    page = ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>S-Core manual</title>'
            '<meta name="viewport" content="width=device-width,initial-scale=1"><style>%s</style></head><body>'
            '<header><b>S-Core</b><nav style="display:inline">%s</nav></header><main>%s</main><script>%s</script></body></html>') % (CSS, ''.join(tabs), ''.join(secs), JS)
    open(out, 'w', encoding='utf-8').write(page)
    print('wrote %s (%d documents%s)' % (out, len(SECTIONS), '; plain text for: ' + ', '.join(plain) if plain else ''))
    return out


if __name__ == '__main__':
    build()
