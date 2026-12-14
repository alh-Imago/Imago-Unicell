#!/usr/bin/env python3
"""wfgrid_plug_v2.py (ledger #2005): wfgrid_plug_v1.py (left as is) for cells with several LOCK SLOTS per bank (wf_mut2_v8 via gen_grid_v4 / wfgrid_sim_v3). Header phase only, as v1.
The probe now reports, per cell, how many through paths it holds when the data phase starts (ports used by the bank A and bank B pass units, divided by 2).
  check  (locks 1,1)  the v8 cell gives the same result as the v7 cell on the same scenarios (locked, header clocks, failed header, status), cell for cell with wfgrid_plug_v1
  star   three headers whose shortest routes all cross one plain wire cell (its neighbours 0-3, 1-4, 2-5), for each lock layout
  tight  m random connections at once on a SHORT grid (4 inputs top row, 4 outputs bottom row, H rows), one try each, for each lock layout
Usage: python3 wfgrid_plug_v2.py [--what check star tight] [--h 3 2] [--seeds 20]"""
import os, sys, random, argparse, statistics
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfgrid_sim_v3 as sim
import wfgrid_plug_v1 as p1

def probe_tb(path, ncell, data=False):
    s = open(os.path.join(HERE, 'tb_wfgrid_cmd_v1.v')).read()
    code = ["  reg pdone = 1'b0; integer pk, pc;", "  always @(posedge clk) begin", "    if (dut.rs == 4'd0) pdone <= 1'b0;",
            "    else if (dut.rs == 4'd7 && !pdone) begin pdone <= 1'b1; pc = 0;",
            "      for (pk = 0; pk < %d; pk = pk + 1) if (dut.lk_s[pk]) pc = pc + 1;" % ncell, '      $write("P %0d", pc);']
    for k in range(ncell): code.append('      $write(" %%0d", ($countones(dut.u_c%d.usedp_a) + $countones(dut.u_c%d.usedp_b)) / 2);' % (k, k))
    code += ['      $write("\\n"); end', "  end"]
    if data:   # per-sink collectors: every cell's sink bits, printed once when the run is checked (R_CHK = 9)
        code += ["  reg [31:0] kw [0:%d]; reg [7:0] kcn [0:%d]; integer ki; reg ddone = 1'b0;" % (ncell - 1, ncell - 1),
                 "  always @(posedge clk) begin",
                 "    if (dut.rs == 4'd1) begin ddone = 1'b0; for (ki = 0; ki < %d; ki = ki + 1) begin kw[ki] = 32'd0; kcn[ki] = 8'd0; end end" % ncell,
                 "    for (ki = 0; ki < %d; ki = ki + 1) if (dut.k_vld[ki]) begin kw[ki][kcn[ki][4:0]] = dut.k_bit[ki]; kcn[ki] = kcn[ki] + 8'd1; end" % ncell,
                 "    if (dut.rs == 4'd9 && !ddone) begin ddone = 1'b1;",
                 "      for (ki = 0; ki < %d; ki = ki + 1) if (kcn[ki] != 8'd0) $write(\"D %%0d %%0d %%0d\\n\", ki, kcn[ki], kw[ki]);" % ncell,
                 "    end", "  end"]
    i = s.index("  initial begin"); open(path, 'w').write(s[:i] + "\n".join(code) + "\n" + s[i:])

def run_all(d, scen):
    prog = p1.Script(d.W * d.H, scen); lines = ['W %02x %08x' % (a, v) for a, v in prog.fixed()]
    for sid in range(len(scen)):
        lines += ['W %02x %08x' % (a, v) for a, v in prog.per_run(sid, 0)]; lines.append('G 00')
    out = d._exec(lines, 0, timeout=3000); P = []; Q = []
    for ln in out.splitlines():
        if ln.startswith('P '): f = ln.split(); P.append((int(f[1]), [int(x) for x in f[2:]]))
        elif ln.startswith('Q '): Q.append([int(v) for v in ln.split()[1:]])
    assert len(P) == len(scen) == len(Q), (len(P), len(Q), len(scen), out[-300:])
    return [dict(locked=P[i][0], paths=P[i][1], status=Q[i][0] & 15, setup=Q[i][2], fail=Q[i][5], n=len(scen[i])) for i in range(len(scen))]

class DataScript(p1.Script):
    """as the header-phase script, but every source cell streams its own 8-bit word (CONFIG: last index 7)"""
    def __init__(self, ncell, scen, words): super().__init__(ncell, scen); self.words = words
    def fixed(self): return [(0x40 + k, 0) for k in range(self.n)] + [(0x80 + k, self.words.get(k, 0)) for k in range(self.n)] + [(0xC0, 7)]

def run_data(d, scen, words):
    prog = DataScript(d.W * d.H, scen, words); lines = ['W %02x %08x' % (a, v) for a, v in prog.fixed()]
    for sid in range(len(scen)): lines += ['W %02x %08x' % (a, v) for a, v in prog.per_run(sid, 0)] + ['G 00']
    out = d._exec(lines, 0, timeout=3000); R = []
    for ln in out.splitlines():
        if ln.startswith('P '): R.append(dict(paths=[int(x) for x in ln.split()[2:]], sinks={}))
        elif ln.startswith('D '): _, k, cnt, w = ln.split(); R[-1]['sinks'][int(k)] = (int(cnt), int(w))
        elif ln.startswith('Q '): R[-1]['status'] = int(ln.split()[1]) & 15; R[-1]['t_dat'] = int(ln.split()[4])
    return R

LAYOUTS = [(1, 1), (2, 1), (2, 2), (3, 3)]
def star(W, H, tb):
    cq, cr = W // 2, H // 2; X = cr * W + cq; DQR = [(1, 0), (1, -1), (0, -1), (-1, 0), (-1, 1), (0, 1)]; nb = [(cr + dr) * W + cq + dq for dq, dr in DQR]
    A, B, C = (nb[0], nb[3]), (nb[1], nb[4]), (nb[2], nb[5]); kinds = ''.join('W' if c == X else 'F' for c in range(W * H)); return X, (A, B, C), kinds

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument('--what', nargs='+', default=['check', 'star', 'tight']); ap.add_argument('--n', type=int, default=4)
    ap.add_argument('--h', type=int, nargs='+', default=[3, 2]); ap.add_argument('--seeds', type=int, default=20); ap.add_argument('--mmin', type=int, default=2); ap.add_argument('--cellv', type=int, default=8); a = ap.parse_args()
    n = a.n; W = 2 * n
    if 'check' in a.what:
        H = 6; NC = W * H; t1 = os.path.join('/tmp', 'tb_probe_%dx%d.v' % (W, H)); p1.probe_tb(t1, NC); t2 = os.path.join('/tmp', 'tb_probe2_%dx%d.v' % (W, H)); probe_tb(t2, NC)
        import wfgrid_sim_v2 as sim2
        ins = [2 * i for i in range(n)]; outs = [(H - 1) * W + 2 * j + 1 for j in range(n)]; scen = [[(ins[i], outs[j])] for i in range(n) for j in range(n)]
        for m in range(2, n + 1):
            for s in range(a.seeds):
                rnd = random.Random(500 + s); I = rnd.sample(range(n), m); O = rnd.sample(range(n), m); scen.append([(ins[i], outs[j]) for i, j in zip(I, O)])
        r1 = p1.run_all(sim2.Design(W, H, watch=40, tb=t1), scen); r2 = run_all(sim.Design(W, H, watch=40, tb=t2, locks=(1, 1), cellv=a.cellv), scen)
        key = lambda r: (r['locked'], r['setup'], r['fail'], r['status'], r['n'])
        same = sum(key(x) == key(y) for x, y in zip(r1, r2))
        print("check: multi-lock cell (wf_mut2_v%d) with 1+1 locks against the v7 cell on %d scenarios (16 single routes, then m = 2..%d, %d seeds each): identical (locked, header clocks, failed header, status) in %d of %d" % (a.cellv, len(scen), n, a.seeds, same, len(scen)))
        for i, (x, y) in enumerate(zip(r1, r2)):
            if key(x) != key(y): print("  DIFFERENT scenario %d: v7 %s  v8 %s" % (i, key(x), key(y)))
    if 'star' in a.what:
        H = 6; NC = W * H; t2 = os.path.join('/tmp', 'tb_probe2_%dx%d.v' % (W, H)); probe_tb(t2, NC); X, (A, B, C), kinds = star(W, H, t2)
        print("star: centre cell %d (plain wire cell), three headers: A %d to %d, B %d to %d, C %d to %d, each shortest route two steps through the centre" % (X, A[0], A[1], B[0], B[1], C[0], C[1]))
        for lay in LAYOUTS:
            d = sim.Design(W, H, kinds=kinds, watch=40, tb=t2, locks=lay, cellv=a.cellv); r = run_all(d, [[A], [A, B], [A, B, C], [C, B, A]])
            print("  locks %d+%d: " % lay + "; ".join("%s: %d of %d locked, centre holds %d, most paths in any cell %d, header %d clocks" % (nm, x['locked'], x['n'], x['paths'][X], max(x['paths']), x['setup']) for nm, x in zip(("A", "A,B", "A,B,C", "C,B,A"), r)))
    if 'data' in a.what:
        H = 6; NC = W * H; t3 = os.path.join('/tmp', 'tb_probe3_%dx%d.v' % (W, H)); probe_tb(t3, NC, data=True); X, (A, B, C), kinds = star(W, H, t3)
        words = {A[0]: 0xB5, B[0]: 0x6C, C[0]: 0x9A}; exp = {A[1]: 0xB5, B[1]: 0x6C, C[1]: 0x9A}
        print("data: the star with every source streaming its own 8-bit word (cell %d: 0xB5, cell %d: 0x6C, cell %d: 0x9A); each sink must receive its source's word, 8 bits; centre cell %d" % (A[0], B[0], C[0], X))
        for lay in LAYOUTS:
            d = sim.Design(W, H, kinds=kinds, watch=40, tb=t3, locks=lay, cellv=a.cellv); orders = [[A, B, C], [C, B, A], [B, A, C]]; r = run_data(d, orders, words); res = []
            for o, x in zip(orders, r):
                good = sum(1 for (_, dst) in o if x['sinks'].get(dst) == (8, exp[dst])); res.append("%s: %d of 3 sinks got the right 8 bits, centre carried %d paths, status %d" % ("".join("ABC"[[A, B, C].index(p)] for p in o), good, x['paths'][X], x['status']))
            print("  locks %d+%d: " % lay + "; ".join(res))
    if 'tight' in a.what:
        for H in a.h:
            NC = W * H; t2 = os.path.join('/tmp', 'tb_probe2_%dx%d.v' % (W, H)); probe_tb(t2, NC); ins = [2 * i for i in range(n)]; outs = [(H - 1) * W + 2 * j + 1 for j in range(n)]
            print("tight: %d inputs on the top row, %d outputs on the bottom row, grid %d x %d, random distinct connections at once, one try each, %d seeds per m:" % (n, n, W, H, a.seeds))
            for lay in LAYOUTS:
                d = sim.Design(W, H, watch=40, tb=t2, locks=lay, cellv=a.cellv); row = []
                for m in range(a.mmin, n + 1):
                    scen = []
                    for s in range(a.seeds):
                        rnd = random.Random(500 + s); I = rnd.sample(range(n), m); O = rnd.sample(range(n), m); scen.append([(ins[i], outs[j]) for i, j in zip(I, O)])
                    r = run_all(d, scen); got = [x['locked'] for x in r]; row.append("m=%d: %.2f of %d (min %d, most paths in a cell %d)" % (m, statistics.mean(got), m, min(got), max(max(x['paths']) for x in r)))
                print("  locks %d+%d: " % lay + "; ".join(row))
