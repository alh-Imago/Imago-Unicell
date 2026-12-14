#!/usr/bin/env python3
"""wfgrid_plug_v1.py (ledger #2004): the two-path-per-cell assumption of the plugboard model, checked on the REAL cell (RTL simulation of the grid top, gen_grid_v3 design). Header phase only: a script of source -> sink headers (no data worth reading); after the header phase a probe reads, per cell, the two pass units of wf_mut2_v7 (usedp_a, usedp_b: bank A and bank B each hold a through path) and how many sources locked (lk_s).
  T1  a forced crossing: the endpoints alternate around the edge of the grid (A source, B source, A sink, B sink), so two planar paths cannot avoid each other
  T2  every input to every output on its own (N inputs on the top row, N outputs on the bottom row, as plugboard_exp_v2.py)
  T3  m connections at once (random distinct inputs to distinct outputs, random order), one try each, 20 seeds per m
Pins are ordinary full cells here (nothing reserved). Usage: python3 wfgrid_plug_v1.py [--n 4] [--h 6] [--seeds 20]"""
import os, sys, re, random, argparse, statistics
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfgrid_sim_v2 as sim

def probe_tb(path, ncell):
    s = open(os.path.join(HERE, 'tb_wfgrid_cmd_v1.v')).read()
    code = ["  reg pdone = 1'b0; integer pk, pc;",
            "  always @(posedge clk) begin",
            "    if (dut.rs == 4'd0) pdone <= 1'b0;",
            "    else if (dut.rs == 4'd7 && !pdone) begin pdone <= 1'b1; pc = 0;",
            "      for (pk = 0; pk < %d; pk = pk + 1) if (dut.lk_s[pk]) pc = pc + 1;" % ncell,
            '      $write("P %0d", pc);']
    for k in range(ncell): code.append('      $write(" %%0d,%%0d", dut.u_c%d.usedp_a, dut.u_c%d.usedp_b);' % (k, k))
    code += ['      $write("\\n"); end', "  end"]
    i = s.index("  initial begin"); open(path, 'w').write(s[:i] + "\n".join(code) + "\n" + s[i:])

class Script:
    """RAM words of a header script; scenario sid = list of (source cell, sink cell)"""
    def __init__(self, ncell, scen): self.n, self.scen = ncell, scen
    def fixed(self): return [(0x40 + k, 0) for k in range(self.n)] + [(0x80 + k, 0x0A) for k in range(self.n)] + [(0xC0, 3)]
    def per_run(self, sid, _):
        L = self.scen[sid]; return [(h, d | (s << 8) | (2 << 18) | ((1 << 31) if h == len(L) - 1 else 0)) for h, (s, d) in enumerate(L)]
    def expect(self, sid, _): return 0

def run_all(d, scen):
    prog = Script(d.W * d.H, scen); lines = ['W %02x %08x' % (a, v) for a, v in prog.fixed()]
    for sid in range(len(scen)):
        lines += ['W %02x %08x' % (a, v) for a, v in prog.per_run(sid, 0)]; lines.append('G 00')
    out = d._exec(lines, 0, timeout=3000); P = []; Q = []
    for ln in out.splitlines():
        if ln.startswith('P '):
            f = ln.split(); locked = int(f[1]); both = [k for k, x in enumerate(f[2:]) if int(x.split(',')[0]) and int(x.split(',')[1])]; P.append((locked, both))
        elif ln.startswith('Q '): Q.append([int(v) for v in ln.split()[1:]])
    assert len(P) == len(scen) == len(Q), (len(P), len(Q), len(scen), out[-300:])
    return [dict(locked=P[i][0], both=P[i][1], status=Q[i][0] & 15, setup=Q[i][2], fail=Q[i][5], n=len(scen[i])) for i in range(len(scen))]

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument('--n', type=int, default=4); ap.add_argument('--h', type=int, default=6); ap.add_argument('--seeds', type=int, default=20); a = ap.parse_args()
    n, H = a.n, a.h; W = 2 * n; NC = W * H; tbp = os.path.join('/tmp', 'tb_probe_%dx%d.v' % (W, H)); probe_tb(tbp, NC)
    d = sim.Design(W, H, watch=40, tb=tbp)
    ins = [2 * i for i in range(n)]; outs = [(H - 1) * W + 2 * j + 1 for j in range(n)]
    # T1: the STAR: three headers whose shortest routes all pass through one centre cell X (a plain wire cell): neighbours 0->3, 1->4, 2->5 of X. A wire cell holds two through paths (bank A and bank B); the third has to go round.
    cq, cr = W // 2, H // 2; X = cr * W + cq; DQR = [(1, 0), (1, -1), (0, -1), (-1, 0), (-1, 1), (0, 1)]; nb = [(cr + dr) * W + cq + dq for dq, dr in DQR]
    A, B, C = (nb[0], nb[3]), (nb[1], nb[4]), (nb[2], nb[5]); kinds = ''.join('W' if c == X else 'F' for c in range(NC))
    dstar = sim.Design(W, H, kinds=kinds, watch=40, tb=tbp); r = run_all(dstar, [[A], [A, B], [A, B, C], [C, B, A]])
    print("T1 star round centre cell %d (plain wire cell): A = %d to %d, B = %d to %d, C = %d to %d (each shortest route is 2 steps through the centre):" % (X, A[0], A[1], B[0], B[1], C[0], C[1]))
    for name, x in zip(("A", "A, B", "A, B, C", "C, B, A"), r): print("  %-8s locked %d of %d, header phase %d clocks, cells holding a path on both banks: %s" % (name, x['locked'], x['n'], x['setup'], x['both'] or "none"))
    # T2
    scen = [[(ins[i], outs[j])] for i in range(n) for j in range(n)]; r = run_all(d, scen)
    print("T2 each input to each output alone: %d of %d lock; header phase %d to %d clocks" % (sum(x['locked'] == 1 for x in r), len(r), min(x['setup'] for x in r), max(x['setup'] for x in r)))
    # T3
    print("T3 m connections at once (random, one try each, pins are ordinary cells), %d seeds:" % a.seeds)
    for m in range(2, n + 1):
        scen = []
        for s in range(a.seeds):
            rnd = random.Random(500 + s); I = rnd.sample(range(n), m); O = rnd.sample(range(n), m); scen.append([(ins[i], outs[j]) for i, j in zip(I, O)])
        r = run_all(d, scen); got = [x['locked'] for x in r]; crossing = sum(1 for x in r if x['both'])
        print("  m = %d: %.2f of %d locked (min %d); runs with a cell holding paths on both banks: %d of %d" % (m, statistics.mean(got), m, min(got), crossing, len(r)))
