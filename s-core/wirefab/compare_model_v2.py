#!/usr/bin/env python3
"""compare_model_v2.py - does the Python model (wirefab_v3) predict which header orders work in the RTL?

For each of the 120 header orders it builds the hardware chain circuit (A op B) op C on the 12 x 8 grid at the
layout's node positions, launches the five headers one after another in that order (one try each, no rollback, the
loader's rule), and counts the order as good if every header found its route. The result is compared with the RTL
simulation's list (tang/orders/good_layout<L>.txt, from find_orders_v1.py).
Usage: python3 compare_model_v2.py [--layout 0|1] [--seeds 5]; writes model_vs_rtl_layout<L>.txt"""
import argparse, itertools, os
import importlib, sys
_m = importlib.import_module('wirefab_' + (sys.argv[sys.argv.index('--model') + 1] if '--model' in sys.argv else 'v4'))
Fabric, SourceNode, SinkNode, FuncNode = _m.Fabric, _m.SourceNode, _m.SinkNode, _m.FuncNode
LAYOUT = {0: dict(A=(1,2), B=(1,5), C=(5,6), F1=(4,3), F2=(7,3), S=(10,3)),
          1: dict(A=(7,6), B=(5,0), C=(10,6), F1=(5,3), F2=(8,3), S=(1,3))}
EDGES = [('A','F1','a'), ('B','F1','b'), ('F1','F2','a'), ('C','F2','b'), ('F2','S','a')]   # header index 0..4
def add_f(a, b, s): return a ^ b ^ s, (a & b) | (a & s) | (b & s)
def xor_f(a, b, s): return a ^ b, 0

def model_ok(layout, order, seed, gap=300):
    p = LAYOUT[layout]; fab = Fabric(12, 8, seed=seed, detect='quiet', max_attempts=1, rollback_after=10**9)
    c = lambda k: fab.g.cell(*p[k])
    nodes = {}
    for k in 'ABC': nodes[k] = fab.add_node(SourceNode(c(k), [(seed >> i) & 1 for i in range(9)], k))
    nodes['F1'] = fab.add_node(FuncNode(c('F1'), add_f, 'F1')); nodes['F2'] = fab.add_node(FuncNode(c('F2'), xor_f, 'F2'))
    nodes['S'] = fab.add_node(SinkNode(c('S'), 'S')); nodes['S'].port_face = {'a': 3}   # the RTL sink (wf_sink_v2 PF=3) accepts only on face 3; sources and compute cells take any face
    for i, h in enumerate(order):
        s, d, port = EDGES[int(h)]; fab.add_edge(nodes[s], nodes[d], port, start=i * gap, group='g')
    fab.run(max_ticks=5 * gap + 3000)
    return not any(r.state == 'gaveup' for r in fab.reqs) and all(r.t_locked is not None for r in fab.reqs)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--layout", type=int, default=1); ap.add_argument("--seeds", type=int, default=5); ap.add_argument("--model", default="v4", choices=("v3", "v4", "v5"))
    x = ap.parse_args(); here = os.path.dirname(os.path.abspath(__file__))
    good = set(open(os.path.join(here, "tang", "orders", "good_layout%d.txt" % x.layout)).read().split())
    agree = 0; rows = []; unstable = 0
    for o in ("".join(q) for q in itertools.permutations("01234")):
        res = [model_ok(x.layout, o, s) for s in range(x.seeds)]
        m = sum(res) * 2 > len(res); unstable += len(set(res)) > 1
        agree += (m == (o in good)); rows.append("%s rtl=%s model=%s (%d/%d seeds ok)%s" % (o, "good" if o in good else "bad ", "good" if m else "bad ", sum(res), len(res), "" if m == (o in good) else "  DISAGREE"))
    txt = "layout %d: model agrees with the RTL simulation on %d of 120 orders; %d orders gave different results on different seeds\n" % (x.layout, agree, unstable) + "\n".join(rows)
    open(os.path.join(here, "model_vs_rtl_%s_layout%d.txt" % (x.model, x.layout)), "w").write(txt + "\n"); print(txt.split("\n")[0])
    print("\n".join(r for r in rows if "DISAGREE" in r)[:1500])

if __name__ == '__main__': main()
