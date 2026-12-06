"""test_flow_card_v1.py (ledger #1853): flow_card_v1 offline against sim_card_v1."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import flow_card_v1 as FC, sim_card_v1 as S
bad = 0
def check(name, cond, extra=''):
    global bad; print('%-110s %s %s' % (name, 'ok' if cond else 'FAIL', extra)); bad += (not cond)
def go(m, argv=(), build='ht4s8u32n2i1024d8192j128'):
    lines = []; rc = FC.main(['--build', build, '--words', '200'] + list(argv), open_board=lambda: S.make_board(m), out=lines.append, sleep=lambda s: None); return rc, '\n'.join(lines)
m = S.SeqModel(nb=4, far=0x10000, dsh=1024); rc, t = go(m)
check('ideal card: exit 0, PASS, block 3 got both copies', rc == 0 and 'RESULT: PASS' in t and 'received block 1' in t, t.split('\n')[-1][:70])
check('ideal card: the four node lines and the flow time are printed', all(('node %s' % n) in t for n in 'abcd') and 'whole flow' in t)
m = S.SeqModel(nb=4, far=0x10000, dsh=1024, load_noop=True); rc, t = go(m)
check('LOAD_DATA that does nothing: exit 1 (block 3 does not hold the pattern)', rc == 1 and 'FAIL' in t)
m = S.SeqModel(nb=2, far=0x10000, dsh=1024); rc, t = go(m, build='ht2s8u32n2i1024d8192j128')
check('a 2-block build: exit 2 with a message', rc == 2 and 'needs 4' in t)
m = S.SeqModel(nb=4, far=0x10000, dsh=1024); rc, t = go(m, ['--words', '800'])
check('--words too big for two copies: exit 2', rc == 2 and 'room for two' in t)
print('FAILED %d' % bad if bad else 'all ok'); sys.exit(1 if bad else 0)
