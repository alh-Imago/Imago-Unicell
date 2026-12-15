#!/usr/bin/env python3
"""wfgrid_loop_v1.py (ledger #2011): a pure ROUTING grid (kinds I = wire + source + sink, and W = plain wire; no cores), 1 lock slot per bank (the card cell, wf_mut2_v10): can a route leave a cell, travel, and come back to the SAME cell (source and sink in one I cell), and does it use the vertical link between the two banks?
  loop   every I cell alone: header (X to X), then the data phase with an 8-bit word: the sink must get the word back
  mix    m random connections at once among the I cells (loops included): how many lock, and in how many runs does some cell pass a path through its vertical link (a path that changes bank = layer 1 to layer 2 inside a wire cell)
The crossing is read from the lock registers of the two pass units of each cell (a unit locked with port 6, the vertical link, as its in or out port).
Usage: python3 wfgrid_loop_v1.py [--w 5 --h 4] [--pins 0 2 4 15 17 19] [--seeds 20]"""
import os, sys, random, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfgrid_sim_v4 as sim, wfgrid_plug_v1 as p1, wfgrid_plug_v2 as p2

def probe(path, nc):
    p2.probe_tb(path, nc, data=True); s = open(path).read()
    code = ["  reg xdone = 1'b0;", "  always @(posedge clk) begin", "    if (dut.rs == 4'd0) xdone <= 1'b0;", "    else if (dut.rs == 4'd7 && !xdone) begin xdone <= 1'b1; $write(\"X\");"]
    for k in range(nc):
        code.append("      if ((dut.u_c%d.gv.PA.lk && (dut.u_c%d.gv.PA.inf == 3'd6 || dut.u_c%d.gv.PA.outf == 3'd6)) || (dut.u_c%d.gv.PB.lk && (dut.u_c%d.gv.PB.inf == 3'd6 || dut.u_c%d.gv.PB.outf == 3'd6))) $write(\" %d\");" % ((k,) * 6 + (k,)))
    code += ['      $write("\\n"); end', "  end"]
    i = s.index("  initial begin"); open(path, 'w').write(s[:i] + "\n".join(code) + "\n" + s[i:])

def run(d, scen, words=None):
    prog = p2.DataScript(d.W * d.H, scen, words or {}); lines = ['W %02x %08x' % (a, v) for a, v in prog.fixed()]
    for sid in range(len(scen)): lines += ['W %02x %08x' % (a, v) for a, v in prog.per_run(sid, 0)] + ['G 00']
    R = []; pend = []
    for ln in d._exec(lines, 0, timeout=3000).splitlines():
        if ln.startswith('P '): R.append(dict(locked=int(ln.split()[1]), sinks={}, cross=pend)); pend = []
        elif ln.startswith('X'): pend = [int(v) for v in ln.split()[1:]]
        elif ln.startswith('D '): _, k, cnt, w = ln.split(); R[-1]['sinks'][int(k)] = (int(cnt), int(w))
        elif ln.startswith('Q '): f = [int(v) for v in ln.split()[1:]]; R[-1].update(status=f[0] & 15, setup=f[2], data=f[3])
    return R

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument('--w', type=int, default=5); ap.add_argument('--h', type=int, default=4); ap.add_argument('--pins', type=int, nargs='+', default=[0, 2, 4, 15, 17, 19]); ap.add_argument('--seeds', type=int, default=20); ap.add_argument('--ms', type=int, nargs='+', default=[2, 3]); a = ap.parse_args()
    W, H = a.w, a.h; NC = W * H; tb = os.path.join('/tmp', 'tb_loop_%dx%d.v' % (W, H)); probe(tb, NC)
    kinds = ''.join('I' if c in a.pins else 'W' for c in range(NC)); d = sim.Design(W, H, kinds=kinds, watch=40, tb=tb)
    print("grid %d x %d, kinds %s (I = wire + source + sink at cells %s, every other cell a plain wire cell), 1 lock per bank" % (W, H, kinds, a.pins), flush=True)
    r = run(d, [[(x, x)] for x in a.pins], {x: 0xB5 for x in a.pins})
    for x, q in zip(a.pins, r): print("  loop at cell %2d: locked %d of 1, header %d clocks, word back %s, cells passing the vertical link: %s" % (x, q['locked'], q['setup'], "yes" if q['sinks'].get(x) == (8, 0xB5) else "NO (%s)" % (q['sinks'].get(x),), q['cross'] or "none"), flush=True)
    for m in a.ms:
        res = []; cr = 0; ok = 0
        for s in range(a.seeds):
            rnd = random.Random(300 + s); S = rnd.sample(a.pins, m); K = rnd.sample(a.pins, m); res.append(list(zip(S, K)))
        words = {}
        R = run(d, res, {x: 0x40 + x for x in a.pins})
        for conns, q in zip(res, R):
            ok += q['locked'] == m; cr += bool(q['cross'])
        loops = sum(1 for conns in res for (x, y) in conns if x == y)
        print("  %d random connections at once among the %d pins (%d runs, %d loops among them): all lock in %d of %d runs; some cell passes a path through its vertical link in %d of %d runs" % (m, len(a.pins), len(res), loops, ok, len(res), cr, len(res)), flush=True)
