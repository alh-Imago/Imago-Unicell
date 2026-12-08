#!/usr/bin/env python3
"""retire_old_versions_v1.py (ledger #1921): finds the superseded numbered files in s-core/ that can be moved to s-core/archive/ without breaking anything, and (with --do) moves them with `git mv`.

Usage (from anywhere):   python3 s-core/retire_old_versions_v1.py            -> a list, moves nothing
                         python3 s-core/retire_old_versions_v1.py --do       -> `git mv` of the list
What it looks at: the files directly in s-core/ whose name is NAME_vN[letter].EXT with EXT one of py, md, score, json, sh, html (a "family" is NAME + EXT).  In each family the highest version stays.  Every other version is a CANDIDATE.
A candidate is HELD BACK (stays) when any CODE file that stays mentions its name (the name without the extension, as a whole word; the extension-less form catches `import score_shell_v37`, `--shell score_shell_v48` and a name inside a text).  Code files = .py (without the module docstring and full-line comments, where clone lineage is told), .sh, .json, .html, .score; prose in .md and the like never holds a file back.  Files that stay = everything tracked in the repository except the candidates, the ledger and status history (points/, current/latest_history.md, current/PLAN.md, archeology/) and s-core/archive/.  The check is repeated until nothing changes (a candidate that is only mentioned by another candidate moves with it).
Not touched, on purpose: Verilog and anything outside s-core/ top level, files with no `_vN` number, every family's newest version.  Nothing is deleted; `git mv` keeps the history.  Files in archive/ import their neighbours by plain name, so they do not run from there (archive/README.md).
"""
import os, re, ast, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
EXTS = ('py', 'md', 'score', 'json', 'sh', 'html')
NAME = re.compile(r'^(?P<stem>.+)_v(?P<n>\d+)(?P<l>[a-z]?)\.(?P<ext>%s)$' % '|'.join(EXTS))
IGNORED_PREFIX = ('points/', 'archeology/', 's-core/archive/')
IGNORED_FILES = ('current/latest_history.md', 'current/PLAN.md', 'current/latest.md', 'points.md', 's-core/score_manual_v1.html', 'docs/manual.html', 'docs/teaching_manual.html')   # the last three are generated copies of the documents


def git(*a): return subprocess.run(['git', '-C', REPO] + list(a), capture_output=True, text=True, check=True).stdout


def tracked():
    return [p for p in git('ls-files').split('\n') if p]


def families():
    fam = {}
    for fn in sorted(os.listdir(HERE)):
        m = NAME.match(fn)
        if m and os.path.isfile(os.path.join(HERE, fn)): fam.setdefault((m['stem'], m['ext']), []).append((int(m['n']), m['l'], fn))
    return fam


def candidates():
    cand = []
    for (stem, ext), vs in families().items():
        vs.sort()
        cand += [fn for _, _, fn in vs[:-1]]
    return sorted(cand)


def read(p):
    try: return open(os.path.join(REPO, p), encoding='utf-8', errors='replace').read()
    except OSError: return ''


CODE_EXTS = ('.py', '.sh', '.json', '.html', '.score')


def code_text(p):
    t = read(p)
    if p.endswith('.py'):
        try:
            tree = ast.parse(t); lines = t.split('\n')
            if tree.body and isinstance(tree.body[0], ast.Expr) and isinstance(getattr(tree.body[0], 'value', None), ast.Constant) and isinstance(tree.body[0].value.value, str):
                for i in range(tree.body[0].lineno - 1, tree.body[0].end_lineno): lines[i] = ''
            t = '\n'.join(l for l in lines if not l.lstrip().startswith('#'))
        except SyntaxError: pass
    return t


def plan():
    cand = set(candidates()); files = [p for p in tracked() if not p.startswith(IGNORED_PREFIX) and p not in IGNORED_FILES and not p.endswith(('.onion', '.npz', '.png', '.jpg', '.zip'))]
    text = {p: code_text(p) for p in files if p.endswith(CODE_EXTS)}
    held = {}
    moving = set(cand)
    while True:
        changed = False
        for fn in sorted(moving):
            word = re.compile(r'(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])' % re.escape(os.path.splitext(fn)[0]))
            who = [p for p, t in text.items() if os.path.basename(p) != fn and ('s-core/' + fn) != p and (p.startswith('s-core/') and os.path.basename(p) in moving and os.path.dirname(p) == 's-core') is False and word.search(t)]
            if who:
                held[fn] = who[:3]; moving.discard(fn); changed = True
        if not changed: break
    return sorted(moving), held


def main():
    do = '--do' in sys.argv
    move, held = plan()
    print('candidates (older versions): %d;  can move: %d;  held back (still mentioned by a file that stays): %d' % (len(move) + len(held), len(move), len(held)))
    fams = {}
    for fn in move:
        m = NAME.match(fn); fams.setdefault(m['stem'], []).append(fn)
    for st in sorted(fams): print('  move %-34s %d file(s): %s' % (st, len(fams[st]), ', '.join(f.split('_v', 1)[-1] if False else re.sub(r'^.*_(v\d+[a-z]?\.\w+)$', r'\1', f) for f in fams[st])[:140]))
    for fn in sorted(held): print('  HELD %-40s by %s' % (fn, ', '.join(held[fn])))
    if not do: return 0
    os.makedirs(os.path.join(HERE, 'archive'), exist_ok=True)
    for fn in move:
        dst = os.path.join(HERE, 'archive', fn)
        if os.path.exists(dst): print('ALREADY IN archive/, skipped: %s' % fn); continue
        subprocess.run(['git', '-C', REPO, 'mv', 's-core/' + fn, 's-core/archive/' + fn], check=True)
    print('moved %d files with git mv' % len(move)); return 0


if __name__ == '__main__': sys.exit(main())
