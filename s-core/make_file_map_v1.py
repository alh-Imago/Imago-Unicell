#!/usr/bin/env python3
"""make_file_map_v1.py (ledger #1719): writes FILE_MAP_v2.md, the map of s-core/ (the folder and, as a separate 'archive' folder column, s-core/archive/): for every file family that has numbered versions (name_v<N>[letter].ext) the versions present, the newest, and the first line of the newest.  FILE_MAP_v1.md (ledger #1608) was made the same way and is left as it was.
    python3 make_file_map_v1.py"""
import os, re, collections
HERE = os.path.dirname(os.path.abspath(__file__))
PAT = re.compile(r'^(.*?)_v(\d+)([a-z]?)(\.[A-Za-z0-9]+)$')
def first_line(path):
    try:
        for ln in open(path, errors='ignore'):
            ln = ln.strip().lstrip('#').strip().strip('"').strip("'").strip()
            if ln and not ln.startswith('!/usr/bin') and ln != '"""': return ln[:140].replace('|', '/')
    except OSError: pass
    return ''
rows = []
for folder in ('.', 'archive'):
    fam = collections.defaultdict(list)
    d = os.path.join(HERE, folder)
    for f in sorted(os.listdir(d)):
        m = PAT.match(f)
        if m and os.path.isfile(os.path.join(d, f)): fam[(m.group(1), m.group(4))].append((int(m.group(2)), m.group(3), f))
    for (name, ext), v in sorted(fam.items()):
        v.sort(); nums = [x[0] for x in v]
        vs = ('%d..%d (%d files)' % (nums[0], nums[-1], len(v))) if len(v) > 3 else ','.join(str(x[0]) + x[1] for x in v)
        rows.append((folder, name + ext, vs, 'v%d%s' % (v[-1][0], v[-1][1]), first_line(os.path.join(d, v[-1][2]))))
out = ['# S-Core file map (ledger #1719, made by make_file_map_v1.py)', '',
       'For every file family with numbered versions (`name_v<N>.ext`) in `s-core/` (folder `.`) and `s-core/archive/` (folder `archive`): the versions present, the newest, and the first line of the newest. The current line is the shell `score_shell_v30.py` and the window `scwin_v26.py`. FILE_MAP_v1.md (ledger #1608) is the older map.', '',
       '| folder | family | versions | newest | what the newest says it is |', '|---|---|---|---|---|']
out += ['| %s | %s | %s | %s | %s |' % r for r in rows]
open(os.path.join(HERE, 'FILE_MAP_v2.md'), 'w').write('\n'.join(out) + '\n')
print('FILE_MAP_v2.md written: %d families' % len(rows))
