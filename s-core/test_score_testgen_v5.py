"""test_score_testgen_v5.py (ledger #1717): test_score_testgen_v4.py on the current shell score_shell_v30 (it ran score_shell_v29). test_score_testgen_v4.py (ledger #1715): test_score_testgen_v3.py on the current shell score_shell_v30 (it ran score_shell_v28). test_score_testgen_v2.py (ledger #1654): the test batches written from the build.  Nothing runs on a card."""
import os, sys, tempfile, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import score_testgen_v2 as T, score_shell_v30 as S
bad = 0
def check(name, cond):
    global bad
    print('%-112s %s' % (name, 'ok' if cond else 'FAIL')); bad += (not cond)
def cmds(t): return [l.strip() for l in t.split('\n') if l.strip() and not l.startswith('#')]
check('hs4s8: the generated test batch equals the hand-written batches/hs4s8_test.score (56 commands)', cmds(T.test_text('hs4s8u16n1i1024')) == cmds(open(os.path.join(HERE, 'batches/hs4s8_test.score')).read()))
check('hs4s8: the generated traps batch equals batches/hs4s8_traps.score (38 commands)', cmds(T.traps_text('hs4s8u16n1i1024')) == cmds(open(os.path.join(HERE, 'batches/hs4s8_traps.score')).read()))
f = T.features('hs4s8u16n1i1024'); check('hs4s8: widest fusion lw 3 (8 slices) although the unit has 16 lanes; level 5 has every feature', f['maxlw'] == 3 and f['narrow'] and f['stores'] and f['fused_narrow'] and f['traps'] and f['high_mul'])
check('hs8s32u32n1i1024: widest fusion lw 5', T.features('hs8s32u32n1i1024')['maxlw'] == 5)
check('level comes from the name letter: r = 4 and s = 5 (the letters the store fallback did not know)', T.features('hr8s32u32n1i1024')['level'] == 4 and T.features('hs8s32u32n1i1024')['level'] == 5)
for n, has_vbyte, has_vmulhu, has_vbswap, has_traps in (('hk4s16u16n1i1024', 0, 0, 0, 0), ('hm4s16u16n1i1024', 0, 0, 0, 0), ('hq4s16u16n1i1024', 1, 1, 0, 0), ('hp4s16u16n1i1024', 1, 1, 1, 0), ('hr8s32u32n1i1024', 1, 1, 1, 0), ('hs8s32u32n1i1024', 1, 1, 1, 1)):
    t = T.test_text(n)
    check('%s: only the tests that apply (byte loads %d, high multiply %d, byte stores %d, traps file %d)' % (n, has_vbyte, has_vmulhu, has_vbswap, has_traps),
          ('register vbyte' in t) == bool(has_vbyte) and ('register vmulhu' in t) == bool(has_vmulhu) and ('register vbswap' in t) == bool(has_vbswap) and (T.traps_text(n) is not None) == bool(has_traps))
check('level 3 (hp): the fused byte loads that are NOT in that level are last and marked EXPECTED TO TRAP', 'EXPECTED TO TRAP' in T.test_text('hp4s16u16n1i1024') and T.test_text('hp4s16u16n1i1024').rstrip().split('\n')[-1] == 'run')
check('level 4 and 5: no expected-trap section in the aligned batch (fused byte loads exist)', 'EXPECTED TO TRAP' not in T.test_text('hs8s32u32n1i1024') and 'EXPECTED TO TRAP' not in T.test_text('hr8s32u32n1i1024'))
check('level 0 (hk): library jobs only (vsum, vmax, vxor), nothing needing a multiply or byte load', all(k in T.test_text('hk4s16u16n1i1024') for k in ('add vsum', 'add vmax', 'add vxor')) and 'vmulhu' not in T.test_text('hk4s16u16n1i1024'))
bad_cmds = set()
for n in ('hk4s16u16n1i1024', 'hp4s16u16n1i1024', 'hs4s8u16n1i1024', 'hs8s32u32n1i1024'):
    for t in (T.test_text(n), T.traps_text(n) or ''):
        for c in cmds(t): bad_cmds |= {c.split()[0]} - set(S.COMMANDS)
check('every command in every generated batch is a shell command (%s)' % (sorted(bad_cmds) or 'none unknown'), not bad_cmds)
st = tempfile.mkdtemp(); before = subprocess.run(['git', '-C', HERE, 'status', '--porcelain'], capture_output=True, text=True).stdout
w = T.write('hs4s8u16n1i1024', st); check('write puts the two files in <store>/tests/ and nothing in the repo', [os.path.basename(x) for x in w] == ['hs4s8u16n1i1024_test.score', 'hs4s8u16n1i1024_traps.score'] and all(x.startswith(os.path.join(st, 'tests')) for x in w) and subprocess.run(['git', '-C', HERE, 'status', '--porcelain'], capture_output=True, text=True).stdout == before)
try: T.features('nosuch'); r = 'no error'
except ValueError as e: r = str(e)
check('a name that is not a build is an error', 'not a build name' in r)
import score_testgen_v2 as _T2
_f = _T2.features('ht2s8u32n1i1024'); _tx = _T2.test_text('ht2s8u32n1i1024'); _f5 = _T2.features('hs2s8u32n1i1024')
check('level 6, 8 slices, 32-lane unit: the widest fusion is lw 5 (not capped at 3); level 5 stays at lw 3', _f['maxlw'] == 5 and _f5['maxlw'] == 3)
check('the ht test batch uses the build, sets lw 5 and the partial widths 1 to 4, and registers vmulhu', 'use ht2s8u32n1i1024' in _tx and 'set lw 5' in _tx and all(('set lw %d' % i) in _tx for i in (1, 2, 3, 4)) and 'register vmulhu' in _tx)
check('the ht traps batch exists and uses lw 5', 'set lw 5' in _T2.traps_text('ht2s8u32n1i1024'))
print('FAILED %d' % bad if bad else 'ALL PASSED'); sys.exit(1 if bad else 0)
