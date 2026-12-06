"""test_blockflow_v1.py (ledger #1853): blockflow_v1 offline against sim_card_v1 (a sequencer per block that finishes a script only after it has been polled a few times, so a block started too early reads data that is not there)."""
import os, sys, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import blockflow_v1 as F, sim_card_v1 as S, ram_kept_v3 as R
bad = 0
def check(name, cond, extra=''):
    global bad; print('%-118s %s %s' % (name, 'ok' if cond else 'FAIL', extra)); bad += (not cond)
def card(m): return R.Card(S.make_board(m), sleep=lambda s: None)
def pat(n, seed): return R.pattern(n, seed)
class Clock:
    def __init__(s): s.t = 0.0
    def __call__(s): return s.t
    def sleep(s, d): s.t += d
W = 100
def diamond():
    f = F.Flow(); a, b, c, d = (f.node(n, k) for k, n in enumerate('abcd'))
    f.handoff(a, b, W); f.handoff(a, c, W, dst_near=50)
    f.handoff(b, d, W, dst_near=0); f.handoff(c, d, W, src_near=50, dst_near=W)
    d.saves.append((0, 0x7000, 2 * W)); return f
def seed(m, p): m.sh[0][:W] = p; m.sh[2][:0] = []
# 1 diamond, ideal
m = S.SeqModel(nb=4, far=0x10000, dsh=256); p = pat(W, 1); m.sh[0][:W] = p
f = diamond(); c = card(m); f.write(c); ck = Clock(); lines = []
r = f.run(c, c.b.version(), sleep=ck.sleep, clock=ck, say=lines.append)
check('diamond: ok, all four nodes finished, no error', r['ok'] and sorted(r['order']) == ['a', 'b', 'c', 'd'] and r['error'] is None, str(r['order']))
check('diamond: a first, d last, b and c between', r['order'][0] == 'a' and r['order'][-1] == 'd')
check('diamond: block 1 got a copy of a\'s data at word 0, block 2 at word 50', m.sh[1][:W] == p and m.sh[2][50:50 + W] == p)
check('diamond: block 3 holds b\'s data then c\'s, and its save landed in far RAM at 0x7000', m.sh[3][:2 * W] == p + p and m.far[0][0x7000:0x7000 + 2 * W] == p + p)
check('diamond: b and c were started before either had finished (side by side)', [l for l in lines if 'start' in l].index(next(l for l in lines if 'start c' in l)) < [l for l in lines].index(next(l for l in lines if 'done  b' in l)))
check('diamond: one SAVE of a serves both b and c (one far area, two LOADs)', len(f.byname['a'].saves) == 1 and len(f.areas) == 3)
check('diamond: block clocks are in the result', all('ms' in v for v in r['nodes'].values()))
check('diamond: only J A V and copy-window / far RAM commands were sent', m.sent <= set('OVZDwrFNJA'), ''.join(sorted(m.sent)))
# 2 a node started too early would read nothing: model with a LOAD that does nothing shows the flow check is real
m = S.SeqModel(nb=4, far=0x10000, dsh=256, load_noop=True); m.sh[0][:W] = p; f = diamond(); c = card(m); f.write(c); ck = Clock()
r = f.run(c, c.b.version(), sleep=ck.sleep, clock=ck)
check('LOAD does nothing: the flow still "finishes" (it only sequences) but block 3 holds no data', r['ok'] and m.sh[3][:2 * W] != p + p)
# 3 lazy busy: old status visible until the script ends; tags keep nodes apart
m = S.SeqModel(nb=4, far=0x10000, dsh=256, lazy_busy=True); m.sh[0][:W] = p; f = diamond(); c = card(m); f.write(c); ck = Clock()
r = f.run(c, c.b.version(), sleep=ck.sleep, clock=ck)
check('lazy busy flag: still ok and the data arrives', r['ok'] and m.sh[3][:2 * W] == p + p)
# 4 chain and one block used twice in a row
f = F.Flow(); x = f.node('x', 0); y = f.node('y', 1); z = f.node('z', 0); f.handoff(x, y, W); f.handoff(y, z, W)
m = S.SeqModel(nb=2, far=0x10000, dsh=256); m.sh[0][:W] = p; c = card(m); f.write(c); ck = Clock(); r = f.run(c, c.b.version(), sleep=ck.sleep, clock=ck)
check('chain 0 -> 1 -> 0 (block 0 used twice): ok and the data is back in block 0 at word 0', r['ok'] and r['order'] == ['x', 'y', 'z'] and m.sh[0][:W] == p)
# 5 error in a node stops the flow
f = F.Flow(); x = f.node('x', 0); y = f.node('y', 1); f.handoff(x, y, W); m = S.SeqModel(nb=2, far=0x10000, dsh=256); c = card(m); f.write(c)
m.wins[0] = (0, 0x10)                                                  # block 0's copy window now excludes the data area: its SAVE fails with error 1
ck = Clock(); r = f.run(c, c.b.version(), sleep=ck.sleep, clock=ck)
check('a node with error 1 stops the flow and names it; y was never started', not r['ok'] and 'node x' in r['error'] and 'error 1' in r['error'] and m.started == [(0, f.byname['x'].at)], str(r['error']))
# 6 time limit
m = S.SeqModel(nb=2, far=0x10000, dsh=256, polls=10 ** 9); f = F.Flow(); x = f.node('x', 0); f.node('y', 1).steps(lambda s: s); f.after(x, 'y'); c = card(m); f.write(c); ck = Clock()
r = f.run(c, c.b.version(), limit=1.0, sleep=ck.sleep, clock=ck)
check('a node that never finishes: the time limit stops the flow and says who was waiting', not r['ok'] and 'time limit' in r['error'] and 'x' in r['error'] and 'y' in r['error'], str(r['error']))
# 7 graph errors
f = F.Flow(); a = f.node('a', 0); b = f.node('b', 1); f.after(a, b); f.after(b, a)
try: f.place(); ok = False
except F.FlowError as e: ok = 'circle' in str(e)
check('a circle of waits is refused', ok)
f = F.Flow(); f.node('a', 0)
try: f.node('a', 1); ok = False
except F.FlowError: ok = True
check('two nodes with one name are refused', ok)
f = F.Flow(far_words=0x4010); a = f.node('a', 0); b = f.node('b', 1)
try: f.handoff(a, b, 100); ok = False
except F.FlowError as e: ok = 'far RAM is full' in str(e)
check('hand-offs that do not fit the far RAM are refused', ok)
f = F.Flow(); a = f.node('a', 0); b = f.node('b', 1)
try: f.handoff(a, b, 0); ok = False
except F.FlowError: ok = True
check('a hand-off of 0 words is refused', ok)
# 8 independent nodes on different blocks run side by side; two on one block run one after the other
f = F.Flow(); [f.node('n%d' % k, k) for k in range(3)]; f.node('m0', 0); m = S.SeqModel(nb=4, far=0x10000, dsh=256); c = card(m); f.write(c); ck = Clock(); lines = []
r = f.run(c, c.b.version(), sleep=ck.sleep, clock=ck, say=lines.append)
st = [l for l in lines if 'start' in l]; first_done = next(i for i, l in enumerate(lines) if 'done' in l)
check('four nodes with no waits: three blocks start at once, the second node of block 0 only after block 0\'s first is done', r['ok'] and len([l for l in lines[:first_done] if 'start' in l]) == 3 and lines.index(next(l for l in lines if 'start m0' in l)) > first_done)
print('FAILED %d' % bad if bad else 'all ok'); sys.exit(1 if bad else 0)
