#!/usr/bin/env python3
"""blockflow_v1.py (ledger #1853): host control of several blocks at once -- the SOFTWARE side of block-to-block work.
Each block has its own batch sequencer (`J` starts a script, `A` reports busy / done / error / tag) and the blocks cannot wait for each other, so something outside them has to
start a block when what it needs is ready.  Today that is this host code.  If the card later gets a "start when block X is done" step in hardware, the same Flow description
(nodes, hand-offs, far addresses) can feed it, and this code stays as the fall-back.

A FLOW is a set of NODES.  A node is one script on one block:  [loads] + [your own steps] + [saves] + END(tag).
  f = Flow(); a = f.node('a', 0); b = f.node('b', 1); c = f.node('c', 2)
  f.handoff(a, b, 1024)                    # a's shared words 0.. are saved to a far area, b loads them into its shared words 0..; b now waits for a
  f.handoff(a, c, 1024, dst_near=512)      # the same far area serves c as well (one SAVE, two LOADs); c loads them at its shared word 512
  f.handoff(b, d, 100, src_near=0, dst_near=0)   # ... and so on: fan-out, fan-in, chains
  f.after(x, y)                            # y waits for x without data (order only)
  node.steps(lambda s: s.submit(...).wait())     # your own script steps (a job: SUBMIT, WAIT) go between the loads and the saves
  f.place(); f.write(card); res = f.run(card, version)
Where the data goes: each hand-off gets a far RAM area from a simple allocator (default from far word 0x4000; scripts from 0x0100), the same SAVE address in the producer's
script and the same LOAD address in the consumer's.  Both blocks read and write the one far RAM.
How the host decides: a node starts when every node it waits for has reported DONE with error 0 and its own tag, and its block's sequencer is free (one node at a time per block).
Nodes of different blocks that wait for nothing run side by side.  The tag of a node is unique (0xF100 + its number), so a status left over from an earlier script on that block
is never mistaken for the new one; the host also leaves 0.02 s between starting a block and first asking it.  A node that ends with an error, or does not finish within the
time limit, stops the flow: nothing new is started and the result says which node and what error.  Result: per node host start / end time, board clocks (board version 12),
and the order the nodes finished.  The host only sends `J` and `A` (and, in write(), the scripts and copy windows); the data itself never goes over the link.
Not checked on the card: that `J` and `A` follow the `O` selection for every block (handoff_v1 showed it for blocks 0 and 1)."""
import sys, os, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'fpga'))
import batch as B
from scbatch_v3 import c_J, dec_A, a_len, SEQ_ERR

CLK_HZ = 50_000_000
SCRIPT_BASE, DATA_BASE, TAG_BASE = 0x0100, 0x4000, 0xF100
START_GAP = 0.02

class FlowError(Exception): pass

class Node:
    def __init__(s, name, blk, num):
        s.name, s.blk, s.num = name, blk, num; s.tag = TAG_BASE + num
        s.deps = []; s.loads = []; s.saves = []; s.mid = []; s.at = None
    def steps(s, fn): s.mid.append(fn); return s
    def script(s):
        sc = B.Script()
        for near, far, n in s.loads: sc.load_data(near, far, n)
        for fn in s.mid: fn(sc)
        for near, far, n in s.saves: sc.save(near, far, n)
        return sc.end(s.tag)

class Flow:
    def __init__(s, script_base=SCRIPT_BASE, data_base=DATA_BASE, far_words=1 << 16):
        s.nodes = []; s.byname = {}; s.sb, s.db, s.far_words = script_base, data_base, far_words; s.areas = {}; s.next_data = data_base; s.placed = False
    def node(s, name, blk):
        if name in s.byname: raise FlowError('two nodes called %r' % name)
        n = Node(name, blk, len(s.nodes) + 1); s.nodes.append(n); s.byname[name] = n; return n
    def _n(s, x): return x if isinstance(x, Node) else s.byname[x]
    def after(s, x, y):
        x, y = s._n(x), s._n(y)
        if x is y: raise FlowError('a node cannot wait for itself')
        if x not in y.deps: y.deps.append(x)
        return s
    def handoff(s, src, dst, count, src_near=0, dst_near=0):
        src, dst = s._n(src), s._n(dst)
        if count <= 0 or count > 0xFFFF: raise FlowError('count %d out of range (1 to 65535 words)' % count)
        key = (src.name, src_near, count)
        if key not in s.areas:
            s.areas[key] = s.next_data; s.next_data += count; src.saves.append((src_near, s.areas[key], count))
            if s.next_data > s.far_words: raise FlowError('far RAM is full: the hand-offs need %d words from %#x' % (s.next_data - s.db, s.db))
        dst.loads.append((dst_near, s.areas[key], count)); return s.after(src, dst)
    def order(s):
        """a start order that respects every wait (Kahn); a cycle is an error"""
        left = {n.name: len([d for d in n.deps]) for n in s.nodes}; out = []; ready = [n for n in s.nodes if not n.deps]
        while ready:
            n = ready.pop(0); out.append(n)
            for m in s.nodes:
                if n in m.deps:
                    left[m.name] -= 1
                    if left[m.name] == 0: ready.append(m)
        if len(out) != len(s.nodes): raise FlowError('the nodes wait for each other in a circle: ' + ', '.join(n.name for n in s.nodes if n not in out))
        return out
    def place(s):
        s.order(); at = s.sb
        for n in s.nodes:
            n.at = at; at += len(n.script().words())
            if at > s.db: raise FlowError('the scripts reach far word %#x, into the data area from %#x' % (at, s.db))
        s.placed = True; return s
    def write(s, card):
        """copy window of every block used (the whole far RAM) and the scripts into far RAM"""
        if not s.placed: s.place()
        for k in sorted({n.blk for n in s.nodes}): card.window(0, s.far_words, blk=k)
        for n in s.nodes: card.far_write(n.script().words(), base=n.at)
    def run(s, card, version, limit=60.0, sleep=time.sleep, clock=time.time, say=None):
        if isinstance(version, dict): version = version['version']      # the reply of Board.version() or just its number
        if not s.placed: s.place()
        todo = s.order(); running = {}; done = {}; res = dict(ok=False, nodes={}, order=[], error=None); t0 = clock(); busy_blk = set()
        def fail(msg): res['error'] = msg; return res
        while todo or running:
            now = clock() - t0
            if now > limit: return fail('time limit %g s passed; waiting: %s' % (limit, ', '.join(n.name for n in list(running.values()) + todo)))
            for n in list(todo):                                      # start what is ready
                if n.blk in busy_blk or any(d.name not in done for d in n.deps): continue
                card.select(n.blk); card.put(c_J(n.at)); running[n.name] = n; busy_blk.add(n.blk); todo.remove(n)
                res['nodes'][n.name] = dict(blk=n.blk, start=clock() - t0, started=clock());
                if say: say('%.3f s  start %s on block %d' % (clock() - t0, n.name, n.blk))
            sleep(START_GAP)
            for n in list(running.values()):                          # poll what runs
                card.select(n.blk); card.put(b'A'); a = dec_A(card.b._rd(a_len(version)))
                if not (a['done'] and not a['busy'] and (a['tag'] == n.tag or a['err'])): continue      # an error ends the script before END, so its tag may not be ours
                r = res['nodes'][n.name]; r.update(end=clock() - t0, err=a['err'], steps=a['steps'])
                if 'clk' in a: r.update(clocks=a['clk'], ms=1000.0 * a['clk'] / CLK_HZ)
                del running[n.name]; busy_blk.discard(n.blk); res['order'].append(n.name)
                if say: say('%.3f s  done  %s: error %d, %d steps' % (clock() - t0, n.name, a['err'], a['steps']))
                if a['err']: return fail('node %s (block %d) ended with error %d: %s' % (n.name, n.blk, a['err'], SEQ_ERR.get(a['err'], '?')))
                done[n.name] = n
        res['ok'] = True; res['total'] = clock() - t0; return res
