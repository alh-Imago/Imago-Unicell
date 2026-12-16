#!/usr/bin/env python3
"""wfprog_v9.py (ledger #2053): wfprog_v8.py (left as is) plus FRAMED programs (gen_grid_v19 --framed, wf_func_v9): the statement `framed` makes the first three bits of every stream a command; `source a cmd OP` gives that source's command (not, delay, negate, xor, or, inc; default none). A core forwards the command of its FIRST input (a) and drops that of its second; the sink takes the command that arrives and uses it as the operation of its out-slice. The data is then width - 3 bits: sources are written as value << 3 | command, the cores compute on the bits after the command, the sink word holds width - 3 data bits. Framed programs use no `slice` (the header operation is not used) and every core must sit on a fork cell.
wfprog_v8.py (ledger #2051): wfprog_v7.py (left as is) with the slice operation carried by the HEADER (bits [24:22] of the header word, wf_hdr_eng_v2 / gen_grid_v17): the header of the route that starts at a source holds that source's in-slice, the header of the route to the first sink holds the out-slice of the sink, the fork header that of the second sink. The slice words in the cells' table words are gone (no slice_cells=, nothing stale in the RAM). A source can feed one place only (it has one output).
wfprog_v7.py (ledger #2050): wfprog_v6.py (left as is) with (1) the CORRECTION of v6: a program whose `sink` and `sink2` name the same core (the add3_fork program) was refused ("feeds 3 places") because the consumer list counted the sink twice; (2) the SLICE stages: `source a slice OP`, `sink y slice OP`, `sink2 z slice OP` with OP one of not, delay, negate, xor, or, inc (hardware: gen_grid_v16 --slicein / --sliceout): a one-bit compute stage in the source cell (on the way in) or in the sink path (on the way out), switched on by the operation written into the cell's table word; evaluate() applies them; PlacedProgram writes them and clears the slice words of the build's other slice cells (slice_cells=).
wfprog_v6.py (ledger #2046): wfprog_v5.py (left as is) with a BRANCH: a core may feed two places (its normal output and its second, fork output): `core y = add x c` and `core z = not x` together make x feed y by the normal output and z by the fork output; `sink2 z` then takes z's result out through z's own fork output. Rules: at most two consumers per node (the sink takes the normal output, the second sink the fork output, of core consumers the first listed takes the normal output and the second the fork output); a node feeding the sink AND the second sink uses both outputs, so it cannot feed a core too; a node cannot feed the SAME core twice. Both sinks and all nodes must be reached.
wfprog_v5.py (ledger #2045): wfprog_v4.py (left as is) with the second sink on ANY core: `sink2 X` taps the output of the core X (after compute 1, after compute 2, or the result), and the second sink receives exactly the stream that core sends on, so the copy differs depending on where it is taken. The core X must sit on a fork cell. A source cannot be tapped (not built). evaluate(words, node=None) gives the word of a node (default the sink); PlacedProgram.expect2 is the word of the tapped node.
wfprog_v4.py (ledger #2038): wfprog_v3.py (left as is) plus the statement `sink2 X`: a SECOND sink for the result (the fork). X must be the node that feeds `sink`; its output is then copied to a second sink cell (multicast: the slower sink sets the pace). headers() gets one more entry (X, None, 2, fork) after the sink header; PlacedProgram(..., sink2_cell=N) turns it into a header with source role 3 (the core scouts its second path). Needs a build with --fork (gen_grid_v13). Without sink2 everything is as in wfprog_v3.
wfprog_v3.py (ledger #2024): GENERAL programs for the grid. A small text file describes sources, cores and one sink; Program turns it into a header order and, for a placement of its nodes on cells, the RAM words of the grid top (wfgrid_prog_v1.py map: SCRIPT 0x00+, TABLES 0x40+cell, SOURCES 0x80+cell, CONFIG 0xC0).
Text format (one statement per line, # starts a comment):
  program NAME
  width N                       stream length in bits, 1 to 32 (default 8); every source word is N bits, bit 0 is sent first
  source A [word=0x5a]          a stream source (the word may be given per run instead)
  core X = OP A [B]             a core with one or two inputs (port a, port b); OP below. A one-input core gets a hidden constant-0 source on port b (the card's core waits for both ports: found in the simulation, #2024)
  core X = table TTO TTN A [B]  a core with its own tables: index i = a*4 + b*2 + s (s = the one state bit, 0 at the start), TTO = output bits, TTN = next state bits (8-bit numbers)
  sink X                        the one sink (the grid top reads the sink of the LAST header only)
OPs (the same stream clock for both inputs, no delay): and or xor nand nor xnor not(a) pass(a) add (serial adder, carry as state) sub (A - B, borrow as state) delay(a: output is a one clock late, bit 0 is 0)
Every node output feeds exactly one place (a core input or the sink): the program is a tree. The multiplier of wfgrid_prog_v1.py is such a program (its tables come from y); the self-test runs it through the evaluator."""
import os, sys, re
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
A_SCRIPT, A_TAB, A_SRC, A_CFG = 0x00, 0x40, 0x80, 0xC0
OPS = {}
def _tab(f):
    to = tn = 0
    for i in range(8):
        a, b, s = (i >> 2) & 1, (i >> 1) & 1, i & 1; o, n = f(a, b, s); to |= o << i; tn |= n << i
    return to, tn
OPS['and'] = (_tab(lambda a, b, s: (a & b, 0)), 2); OPS['or'] = (_tab(lambda a, b, s: (a | b, 0)), 2); OPS['xor'] = (_tab(lambda a, b, s: (a ^ b, 0)), 2)
OPS['nand'] = (_tab(lambda a, b, s: (1 - (a & b), 0)), 2); OPS['nor'] = (_tab(lambda a, b, s: (1 - (a | b), 0)), 2); OPS['xnor'] = (_tab(lambda a, b, s: (1 - (a ^ b), 0)), 2)
OPS['not'] = (_tab(lambda a, b, s: (1 - a, 0)), 1); OPS['pass'] = (_tab(lambda a, b, s: (a, 0)), 1); OPS['delay'] = (_tab(lambda a, b, s: (s, a)), 1)
OPS['add'] = (_tab(lambda a, b, s: (a ^ b ^ s, (a & b) | (a & s) | (b & s))), 2); OPS['sub'] = (_tab(lambda a, b, s: (a ^ b ^ s, ((1 - a) & b) | ((1 - (a ^ b)) & s))), 2)

class ProgramError(Exception): pass
SLICE_OPS = {'not': 1, 'delay': 2, 'negate': 3, 'xor': 4, 'or': 5, 'inc': 6}
def slice_word(op, v, N):
    """the slice operation over the N bits of v, least significant bit first (the same tables as gen_grid_v16)"""
    if not op or op == 7: return v
    out = 0; st = 0
    for t in range(N):
        a = (v >> t) & 1
        if op == 1: o, ns = 1 - a, 0
        elif op == 2: o, ns = st, a
        elif op == 3: o, ns = a ^ st, st | a
        elif op == 4: o, ns = a ^ st, a ^ st
        elif op == 5: o, ns = a | st, a | st
        else: o, ns = 1 - (a ^ st), (1 - a) | st
        out |= o << t; st = ns
    return out

class Program:
    def __init__(self, text):
        self.name, self.width = 'program', 8; self.nodes = {}; self.sink = None; self.sink2 = None; self.sink_slice = None; self.sink2_slice = None; self.framed = False; self.order = []        # nodes: name -> dict(kind, ins, tto, ttn, word)
        for ln, raw in enumerate(text.splitlines(), 1):
            t = raw.split('#', 1)[0].strip()
            if not t: continue
            w = t.replace('=', ' = ').split(); k = w[0]; sl = None; cm = 0
            if k == 'source' and 'cmd' in w:
                j = w.index('cmd')
                if j + 2 != len(w) or w[j + 1] not in SLICE_OPS: raise ProgramError('line %d: cmd OP at the end of the line, OP one of %s' % (ln, ' '.join(SLICE_OPS)))
                cm = SLICE_OPS[w[j + 1]]; w = w[:j]
            if k in ('source', 'sink', 'sink2') and 'slice' in w:
                j = w.index('slice')
                if j + 2 != len(w) or w[j + 1] not in SLICE_OPS: raise ProgramError('line %d: slice OP at the end of the line, OP one of %s' % (ln, ' '.join(SLICE_OPS)))
                sl = SLICE_OPS[w[j + 1]]; w = w[:j]
            def err(m): raise ProgramError('line %d: %s' % (ln, m))
            if k == 'program' and len(w) == 2: self.name = w[1]
            elif k == 'width' and len(w) == 2:
                if not w[1].isdigit() or not 1 <= int(w[1]) <= 32: err('width is 1 to 32')
                self.width = int(w[1])
            elif k == 'source' and len(w) in (2, 3, 4):
                nm = w[1]
                if nm in self.nodes: err('name %s used twice' % nm)
                word = None
                if len(w) > 2:
                    m = re.match(r'^word\s*=?\s*(\S+)$', ' '.join(w[2:]).replace(' = ', '=')) or None
                    if not m: err('source NAME [word=0x..]')
                    word = int(m.group(1), 0)
                self.nodes[nm] = dict(kind='source', ins=[], word=word, slice=sl, cmd=cm)
            elif k == 'core' and len(w) >= 5 and w[2] == '=':
                nm = w[1]
                if nm in self.nodes: err('name %s used twice' % nm)
                if w[3] == 'table':
                    if len(w) not in (7, 8): err('core X = table TTO TTN A [B]')
                    to, tn, ins = int(w[4], 0), int(w[5], 0), w[6:]
                    if not (0 <= to < 256 and 0 <= tn < 256): err('tables are 8-bit numbers')
                else:
                    if w[3] not in OPS: err('unknown op %r (%s)' % (w[3], ' '.join(sorted(OPS))))
                    (to, tn), nin = OPS[w[3]]; ins = w[4:]
                    if len(ins) != nin: err('%s takes %d input(s)' % (w[3], nin))
                self.nodes[nm] = dict(kind='core', ins=ins, tto=to, ttn=tn, op=w[3])
            elif k == 'framed' and len(w) == 1: self.framed = True
            elif k == 'sink2' and len(w) == 2:
                if self.sink2: err('one second sink only')
                self.sink2 = w[1]; self.sink2_slice = sl
            elif k == 'sink' and len(w) == 2:
                if self.sink: err('one sink only')
                self.sink = w[1]; self.sink_slice = sl
            else: err('cannot read %r' % t)
        for nm in list(self.nodes):      # a core with one input still waits for its port b: tie it to a hidden constant-0 source
            n = self.nodes[nm]
            if n['kind'] == 'core' and len(n['ins']) == 1:
                z = '_z_' + nm; self.nodes[z] = dict(kind='source', ins=[], word=0, const=True); n['ins'].append(z)
        self.check()
    def check(self):
        if not self.sink: raise ProgramError('no sink')
        if self.sink2 is not None and (self.sink2 not in self.nodes or self.nodes[self.sink2]['kind'] != 'core'): raise ProgramError('sink2 must name a core (its output is copied to the second sink); a source cannot be tapped')
        if self.sink not in self.nodes: raise ProgramError('sink %s is not a node' % self.sink)
        used = {}
        for nm, n in self.nodes.items():
            for i in n['ins']:
                if i not in self.nodes: raise ProgramError('%s reads %s, which is not defined' % (nm, i))
                if nm in used.get(i, []): raise ProgramError('%s feeds %s twice: every output feeds one place' % (i, nm))
                used.setdefault(i, []).append(nm)
        cons = dict((i, list(v)) for i, v in used.items())
        cons.setdefault(self.sink, []).append('<sink>')
        if self.sink2 is not None: cons.setdefault(self.sink2, []).append('<sink2>')
        self.cons = cons
        for i, v in cons.items():
            if len(v) > 2: raise ProgramError('%s feeds %d places (%s): a core has two outputs only' % (i, len(v), ', '.join(v)))
        for nm in self.nodes:
            if nm not in cons: raise ProgramError('%s feeds nothing' % nm)
            if self.nodes[nm]['kind'] == 'source' and len(cons[nm]) > 1: raise ProgramError('the source %s feeds %d places: a source has one output' % (nm, len(cons[nm])))
        if self.nodes[self.sink]['kind'] == 'source': raise ProgramError('the sink reads a source directly: a program needs a core')
        seen, stack = set(), []
        def post(nm):
            if nm in stack: raise ProgramError('a loop through %s' % nm)
            if nm in seen: return
            stack.append(nm)
            for i in self.nodes[nm]['ins']: post(i)
            stack.pop(); seen.add(nm)
        post(self.sink)
        if self.sink2 is not None: post(self.sink2)
        if len(seen) != len(self.nodes): raise ProgramError('nodes not reached from the sink: %s' % ', '.join(sorted(set(self.nodes) - seen)))
        self.sources = [n for n, v in self.nodes.items() if v['kind'] == 'source']; self.free_sources = [n for n in self.sources if not self.nodes[n].get('const')]; self.cores = [n for n, v in self.nodes.items() if v['kind'] == 'core']
    def headers(self):
        """header order, post-order from the sink: [(src_node, dst_node_or_None, port)] ; port 3 = a, 4 = b, 2 = sink"""
        out = []; seen = set(); normal_used = set(); self.fork_dst = {}
        if self.sink is not None: normal_used.add(self.sink)      # the sink header takes the sink node's normal output
        def visit(nm):
            if nm in seen: return
            seen.add(nm)
            for p, i in zip((3, 4), self.nodes[nm]['ins']):
                visit(i)
                if i in normal_used and not (i == self.sink and False): out.append((i, nm, p, 'fork')); self.fork_dst[(i, nm)] = True
                else: normal_used.add(i); out.append((i, nm, p))
        visit(self.sink); out.append((self.sink, None, 2))
        if self.sink2 is not None:
            visit(self.sink2); out.append((self.sink2, None, 2, 'fork'))
        return out
    def evaluate(self, words, node=None, slice_op=None):
        """expected sink word for source words {name: int}; same clock, state bit per core"""
        N = self.width - 3 if self.framed else self.width; bits = {}
        def stream(nm):
            if nm in bits: return bits[nm]
            n = self.nodes[nm]
            if n['kind'] == 'source': r = [(slice_word(n.get('slice'), words.get(nm, 0) & ((1 << N) - 1), N) >> t) & 1 for t in range(N)]
            else:
                ins = [stream(i) for i in n['ins']]; r = []; s = 0
                for t in range(N):
                    a = ins[0][t]; b = ins[1][t] if len(ins) > 1 else 0; i = a * 4 + b * 2 + s; r.append((n['tto'] >> i) & 1); s = (n['ttn'] >> i) & 1
            bits[nm] = r; return r
        v = sum(b << t for t, b in enumerate(stream(node or self.sink)))
        if self.framed: return slice_word(self.cmd_of(node or self.sink), v, N)
        return slice_word(self.sink_slice if node is None else slice_op, v, N)
    def cmd_of(self, nm):
        while self.nodes[nm]['kind'] != 'source': nm = self.nodes[nm]['ins'][0]
        return self.nodes[nm].get('cmd', 0)

class PlacedProgram:
    """a Program on cells: place = {node: cell} (a source or sink node also needs a cell; the sink node's cell is where its output goes: the sink of the grid is a cell of its own, `sink_cell`)"""
    def __init__(self, prog, place, sink_cell, W, H, inputs, sink2_cell=None, slice_cells=None):
        self.p, self.place, self.sink_cell, self.W, self.H = prog, dict(place), sink_cell, W, H; self.inputs = inputs      # inputs: list of {source: word}
        self.script = []; H_ = prog.headers(); self.sink2_cell = sink2_cell
        if prog.sink2 is not None and sink2_cell is None: raise ProgramError('the program has a second sink: give sink2_cell')
        for h, (src, dst, port, *fk) in enumerate(H_):
            role = 3 if fk else 0 if prog.nodes[src]['kind'] == 'source' else 2; dcell = (sink2_cell if fk else sink_cell) if dst is None else self.place[dst]
            op = (prog.sink2_slice if fk else prog.sink_slice) if dst is None else (prog.nodes[src].get('slice') if prog.nodes[src]['kind'] == 'source' else 0)
            self.script.append(dcell | (self.place[src] << 8) | (role << 16) | (port << 18) | ((op or 0) << 22) | ((1 << 31) if h == len(H_) - 1 else 0))
    def fixed(self):
        tw = {}
        for c in self.p.cores: tw[self.place[c]] = tw.get(self.place[c], 0) | self.p.nodes[c]['tto'] | (self.p.nodes[c]['ttn'] << 8)
        tabs = [(A_TAB + c, v) for c, v in sorted(tw.items())]
        cfg = (self.p.width - 1) | (0x100 if self.p.framed else 0)
        return [(A_SCRIPT + i, w) for i, w in enumerate(self.script)] + tabs + [(A_CFG, cfg)]
    def per_run(self, i, _):
        if self.p.framed: return [(A_SRC + self.place[s], (((self.inputs[i].get(s, 0) & ((1 << (self.p.width - 3)) - 1)) << 3) | self.p.nodes[s].get('cmd', 0)) if not self.p.nodes[s].get('const') else 0) for s in self.p.sources]
        return [(A_SRC + self.place[s], self.inputs[i].get(s, 0) & ((1 << self.p.width) - 1)) for s in self.p.sources]
    def expect(self, i, _): return self.p.evaluate(self.inputs[i])
    def expect2(self, i, _): return self.p.evaluate(self.inputs[i], node=self.p.sink2, slice_op=self.p.sink2_slice)      # the second sink gets the stream of the tapped core

if __name__ == '__main__':
    import random
    ok = True
    def chk(c, m):
        global ok; ok &= bool(c); print(('ok   ' if c else 'FAIL ') + m)
    for op, f in (('and', lambda a, b: a & b), ('or', lambda a, b: a | b), ('xor', lambda a, b: a ^ b), ('nand', lambda a, b: ~(a & b)), ('nor', lambda a, b: ~(a | b)), ('xnor', lambda a, b: ~(a ^ b)), ('add', lambda a, b: a + b), ('sub', lambda a, b: a - b)):
        P = Program('source a\nsource b\ncore x = %s a b\nsink x' % op); r = random.Random(1); good = all(P.evaluate({'a': a, 'b': b}) == f(a, b) & 255 for a, b in ((r.randrange(256), r.randrange(256)) for _ in range(50)))
        chk(good, 'op %s over 8 bits equals the Python operator' % op)
    P = Program('source a\ncore x = not a\ncore y = delay x\nsink y'); chk(P.sources == ['a', '_z_x', '_z_y'] and P.evaluate({'a': 0b00001111}) == ((~0b00001111 & 255) << 1) & 255, 'not then delay: the stream is one clock late')
    P = Program('width 16\nsource a\nsource b\nsource c\ncore x = add a b\ncore y = add x c\nsink y'); chk(P.evaluate({'a': 1000, 'b': 2000, 'c': 3000}) == 6000, 'a tree of two adders: 1000 + 2000 + 3000 = 6000')
    chk([ (s, d, p) for s, d, p in P.headers()] == [('a', 'x', 3), ('b', 'x', 4), ('x', 'y', 3), ('c', 'y', 4), ('y', None, 2)], 'header order is post-order from the sink, a before b (the order of the multiplier)')
    for bad, m in (('source a\nsink a', 'sink reads a source'), ('source a\nsource b\ncore x = and a b\nsink x\nsource c', 'node feeds nothing'), ('source a\ncore x = and a a\nsink x', 'one output twice'), ('source a\ncore x = nosuch a\nsink x', 'unknown op'), ('width 40\nsource a', 'width too big')):
        try: Program(bad); chk(False, 'refused: ' + m)
        except ProgramError: chk(True, 'refused: ' + m)
    # the multiplier of wfgrid_prog_v1 through the same evaluator
    import wfgrid_prog_v1 as v1
    n = 4; mp = v1.MultProgram(n, 5, 4); r = random.Random(2); good = True
    for _ in range(30):
        x, y = r.randrange(16), r.randrange(16); tabs = dict((a - A_TAB, d) for a, d in mp.tables(y)); srcs = dict((a - A_SRC, d) for a, d in mp.sources(x))
        names = {}; T = ['program m', 'width %d' % (2 * n)]
        for j in range(n): T.append('source s%d' % j)
        # headers of the multiplier: core c takes a from the previous core (or source 0) and b from source c + 1
        for c in range(n - 1): T.append('core c%d = table %d %d %s s%d' % (c, tabs[mp.core_cell[c]] & 255, tabs[mp.core_cell[c]] >> 8, 's0' if c == 0 else 'c%d' % (c - 1), c + 1))
        T.append('sink c%d' % (n - 2)); P = Program('\n'.join(T)); words = {'s%d' % j: srcs[mp.src_cell[j]] for j in range(n)}
        good &= (P.evaluate(words) == (x * y) & ((1 << 2 * n) - 1)) and P.headers()[0][:2] == ('s0', 'c0')
    chk(good, '4 x 4 multiplier from its own tables and sources through the evaluator: 30 products right, same first header')
    print('RESULT: ' + ('all passed' if ok else 'FAILED')); sys.exit(0 if ok else 1)
