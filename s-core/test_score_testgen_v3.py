"""test_score_testgen_v3.py (ledger #1798): the big-window jobs that score_testgen_v3 writes for a build with a shared RAM above 256 words must each FIT that RAM (window = 8 header words + data + output; an element-wise kind writes as many words as it reads), a bug of the first version (vxor of DSH-24 words needed 8,152 of 4,096)."""
import os, sys, re
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import score_testgen_v3 as T, jobcomp as C
bad = 0
def check(name, cond):
    global bad; print('%-112s %s' % (name, 'ok' if cond else 'FAIL')); bad += (not cond)
import io, score_shell_v39 as S
for name, dsh in (('ht4s8u32n2i1024d4096', 4096), ('ht4s8u32n2i1024d1024', 1024), ('ht2s8u32n1i1024d512', 512)):
    txt = T.test_text(name); i = txt.index('# ---- big windows'); sec = txt[i:].split('# ---- partial')[0]
    lines = [l for l in sec.split('\n') if l.startswith('add ') or l == 'clear']
    buf = io.StringIO(); sh = S.Shell(out=buf); sh.set['linkcheck'] = False; sh.set['dsh'] = dsh; sh.set['imem'] = 1024; sh.set['blocks'] = 4; sh.set['slices'] = 8; sh.set['unit-lw'] = 5
    sh.run_lines('; '.join(lines + ['plan'])); o = buf.getvalue()
    check('%s: the %d big-window jobs plan on %d shared words (no refusal, no warning)' % (name, len([l for l in lines if l.startswith('add ')]), dsh), 'error' not in o and 'warning' not in o and 'cannot fit' not in o and len([l for l in lines if l.startswith('add ')]) == 4)
check('a 256-word build has no big-window section', 'big windows' not in T.test_text('ht4s8u32n2i1024'))
print('FAILED %d' % bad if bad else 'ALL PASSED'); sys.exit(1 if bad else 0)
