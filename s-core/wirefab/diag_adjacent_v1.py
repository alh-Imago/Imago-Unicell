"""diag_adjacent_v1.py - counts why placement attempts fail (placement / touching edge / routing); usage: python3 diag_adjacent_v1.py DESIGN DEPTH (ledger #1968; many_exp_v7 import, v6 for the touching-edge result)"""
import sys, collections
sys.path.insert(0,'.')
import many_exp_v7 as M
M.set_via(True, True)
import sys
depth=int(sys.argv[2]); design=sys.argv[1]
M.S_=4; M.DEPTH=depth
C=collections.Counter()
op, oa = M.place9, M.attempt9
def p9(*a, **k):
    r = op(*a, **k); C['place_ok' if r else 'place_fail'] += 1; return r
def a9(fab, nodes, newc, edges, order, tag):
    cells = dict(newc)
    for nm, c in [(n, nodes[n].cell) for n in nodes]: cells.setdefault(nm, c)
    adj = any(cells[d] in fab.g.nb[cells[s]] for s, d, p in edges)
    r = oa(fab, nodes, newc, edges, order, tag)
    if r[0]: C['routed']+=1
    elif adj: C['adjacent_edge']+=1
    else: C['route_or_other_fail']+=1
    return r
M.place9, M.attempt9 = p9, a9
r = M.run(design, 1, 6)
print(design, 'depth', depth, r['loaded'], 'of', r['asked'], dict(C))
