#!/usr/bin/env python3
"""multi_model_v1.py (ledger #1979): the model's answer for the placements of rtl/gen_multi_v1.py. Usage: python3 multi_model_v1.py W H P SEED nodebank0 [rtl/gen_multi_v1.py is run to get the placements]. Prints 'MODEL loaded=L' = programs loaded in order before the first program whose three headers do not all lock (same stop rule as the RTL testbench)."""
import sys, subprocess, os
from wirefab_v11 import Fabric, SourceNode, SinkNode, FuncNode
from ratio_exp_v3 import xor_f
W, H, P, SEED, NB0 = [int(x) for x in sys.argv[1:6]]
here = os.path.dirname(os.path.abspath(__file__))
err = subprocess.run([sys.executable, os.path.join(here, 'rtl', 'gen_multi_v1.py'), str(W), str(H), str(P), str(SEED), '1', '0'], capture_output=True, text=True, cwd=os.path.join(here, 'rtl')).stderr
progs = [tuple(int(x) for x in l.split()[2:6]) for l in err.splitlines() if l.startswith('PROG')]
f = Fabric(W, H, seed=SEED, detect='quiet', max_attempts=2, banks=True, via=True, direct=True, nodebank0=bool(NB0)); c = f.g.cell
def cell(C): return c(C % W, C // W)
rs = []
for i, (a, b, fc, s) in enumerate(progs):
    F = f.add_node(FuncNode(cell(fc), xor_f, 'F%d' % i)); A = f.add_node(SourceNode(cell(a), [1, 0, 1, 1, 0, 0, 1, 0], 'A%d' % i)); B = f.add_node(SourceNode(cell(b), [0, 1, 1, 0, 1, 0, 0, 1], 'B%d' % i)); S = f.add_node(SinkNode(cell(s), 'S%d' % i))
    rs.append([f.add_edge(A, F, 'a', start=i * 400), f.add_edge(B, F, 'b', start=i * 400 + 120), f.add_edge(F, S, 'a', start=i * 400 + 240)])
f.run(max_ticks=40000)
loaded = 0
for g in rs:
    if all(r.state == 'done' for r in g): loaded += 1
    else: break
print("MODEL W=%d H=%d P=%d seed=%d nodebank0=%d : loaded=%d (of %d placed)  states of the first failing program: %s" % (W, H, P, SEED, NB0, loaded, len(progs), [r.state for r in rs[loaded]] if loaded < len(rs) else '-'))
