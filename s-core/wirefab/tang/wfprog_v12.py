#!/usr/bin/env python3
"""wfprog_v12.py (ledger #2072): wfprog_v11.py (left as is) plus FAN-OUT BY COPIES. Until now a source could feed one place and a core two (its normal and its fork output); a program that used a value more often was refused. Now the program text is expanded before it is read: a node used more often than it has outputs is COPIED (same operation, same inputs, a new name `NAME__2`, `NAME__3`, ...) and the uses are shared out among the original and the copies. A source copy carries the same word as its original (the run gives `a=5` once; every copy of a gets it), a core copy needs its own inputs, which in turn may be copied (the copying goes on until every node has enough outputs). No new hardware and no new build: the copies are ordinary cells of the grid, so the price is cells (and their paths) instead of logic.
Outputs per node: a source 1, a core 2 (normal and fork output; `sink X` and `sink2 X` use one each, so a core that is the `sink` node or the `sink2` node has one or none left for other cores).
`expand(text)` returns (new text, {copy: original}); Program.copyof is that dict, Program.free_sources leaves the copies out (so `a=5` and the sample inputs name only the originals), PlacedProgram fills the copies' words from their originals."""
import os, sys, re
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfprog_v11 as v11
from wfprog_v3 import ProgramError
def expand(text):
    lines = text.splitlines(); items = []                     # items: ('src'|'core'|'other', name, line index)
    nodes = {}; sink = sink2 = None
    for k, raw in enumerate(lines):
        t = raw.split('#', 1)[0]; w = t.replace('=', ' = ').split()
        if not w: continue
        if w[0] == 'source' and len(w) >= 2: nodes[w[1]] = dict(kind='source', line=raw, ins=[])
        elif w[0] == 'core' and len(w) >= 5 and w[2] == '=':
            if w[3] == 'table': head, ins = w[:6], w[6:]
            else: head, ins = w[:4], w[4:]
            nodes[w[1]] = dict(kind='core', head=head, ins=list(ins), raw=raw)
        elif w[0] == 'sink' and len(w) >= 2 and sink is None: sink = w[1]
        elif w[0] == 'sink2' and len(w) >= 2 and sink2 is None: sink2 = w[1]
    if not nodes: return text, {}
    copyof = {}; added = []                                   # added: names of copies in the order made
    def uses(n):
        c = sum(1 for m in nodes.values() if m['kind'] == 'core' for i in m['ins'] if i == n)
        return c, c + (n == sink) + (n == sink2)
    def cap(n): return 1 if nodes[n]['kind'] == 'source' else 2
    for _ in range(200):                                      # until no node is over its outputs
        over = [n for n in list(nodes) if uses(n)[1] > cap(n)]
        if not over: break
        n = over[0]; extra = (n == sink) + (n == sink2); room = max(cap(n) - extra, 1 if extra == 0 else 0)
        users = [(c, j) for c, m in nodes.items() if m['kind'] == 'core' for j, i in enumerate(m['ins']) if i == n]
        keep = users[:room]; rest = users[room:]
        if not rest: raise ProgramError('%s is the sink and the second sink and also feeds a core: its two outputs are taken' % n)
        base = copyof.get(n, n); k = 2
        while '%s__%d' % (base, k) in nodes: k += 1
        nn = '%s__%d' % (base, k); copyof[nn] = base
        take = rest[:cap(n)]; 
        if nodes[n]['kind'] == 'source': nodes[nn] = dict(kind='source', line=re.sub(r'^(\s*source\s+)%s\b' % re.escape(n), r'\g<1>' + nn, nodes[n]['line']), ins=[])
        else: nodes[nn] = dict(kind='core', head=[*nodes[n]['head'][:1], nn, *nodes[n]['head'][2:]], ins=list(nodes[n]['ins']), raw=None)
        for c, j in take: nodes[c]['ins'][j] = nn
        added.append(nn)
    else: raise ProgramError('fan-out: the copying did not finish (a loop in the program?)')
    if not added: return text, {}
    out = []; seen = set()
    for raw in lines:
        t = raw.split('#', 1)[0]; w = t.replace('=', ' = ').split()
        if w and w[0] == 'core' and len(w) >= 5 and w[2] == '=' and w[1] in nodes:
            m = nodes[w[1]]; out.append(' '.join(m['head'] + m['ins']) + ('  # ' + raw.split('#', 1)[1].strip() if '#' in raw else ''))
        else: out.append(raw)
    # copies go before their first user: sources first, cores in the order they were made reversed so inputs come before users
    pre = [nodes[n]['line'] for n in added if nodes[n]['kind'] == 'source']
    cc = [' '.join(nodes[n]['head'] + nodes[n]['ins']) for n in reversed(added) if nodes[n]['kind'] == 'core']
    first = next(i for i, raw in enumerate(out) if raw.split('#', 1)[0].split()[:1] in (['core'], ['sink'], ['sink2']))
    out = out[:first] + pre + out[first:]
    first = next(i for i, raw in enumerate(out) if raw.split('#', 1)[0].split()[:1] in (['sink'], ['sink2']))
    out = out[:first] + cc + out[first:]
    return '\n'.join(out) + '\n', copyof
class Program(v11.Program):
    def __init__(self, text):
        text2, self.copyof = expand(text)
        super().__init__(text2)
        self.free_sources = [n for n in self.free_sources if n not in self.copyof]
class PlacedProgram(v11.PlacedProgram):
    def __init__(self, prog, place, sink_cell, W, H, inputs, sink2_cell=None, slice_cells=None):
        co = getattr(prog, 'copyof', {})
        if co: inputs = [dict(d, **{c: d.get(o, 0) for c, o in co.items() if prog.nodes[c]['kind'] == 'source'}) for d in inputs]
        super().__init__(prog, place, sink_cell, W, H, inputs, sink2_cell=sink2_cell, slice_cells=slice_cells)
if __name__ == '__main__':
    t = open(sys.argv[1]).read() if len(sys.argv) > 1 else 'program t\nsource a\nsource b\ncore x = add a b\ncore y = add a x\nsink y\n'
    nt, co = expand(t); print(nt); print(co)
