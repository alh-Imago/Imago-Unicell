#!/usr/bin/env python3
"""gen_mult_v2.py - ledger #1973. Generalises gen_mult4_v1.py (unchanged) to an n x n bit serial-parallel multiplier (n-1 cores, n sources, one sink, 2n-1 headers, 2n-bit streams) and to several CELL MODELS:
  one     one plane, wf_mut_v2, one role per cell (cores in a row, sources below, X0 west, X1 above core 0, sink east)
  two     two banks (wf_mut2_v4, VIA=1), cell = core (slot 2) + source/sink role; cores in a zigzag strip, sources hosted by cells two cores away (found by a small search), extras only if needed
  twonov  as two, VIA=0 (no vertical link)
  split   two banks, VIA=1, compute-only cells (C1=1) and I/O-only cells (IO=1): the one-plane placement, i.e. Alan's compute cell wrapped in I/O wire cells
  split0  as split, VIA=0
Design as gen_mult4_v1.py: S = X * Y, X, X<<1, .. X<<(n-1) from n sources, core 0: a = X (y0), b = X<<1 (y1); core k: a = core k-1, b = X<<(k+1) (y(k+1)); sink = last core.
usage: python3 gen_mult_v2.py N KIND   -> tb_mult<N>_<KIND>.v  (testbench: special values and random products, N_RAND parameter)"""
import sys, itertools

DIRS = [(1, 0), (1, -1), (0, -1), (-1, 0), (-1, 1), (0, 1)]
def touch(a, b): return (b[0] - a[0], b[1] - a[1]) in DIRS
def nbrs(a): return [(a[0] + d[0], a[1] + d[1]) for d in DIRS]

def place_one(n):
    nc = n - 1; P = {}
    cores = [(3 + k, 4) for k in range(nc)]
    for k, c in enumerate(cores): P.setdefault(c, []).append(('core', k))
    P.setdefault((2, 4), []).append(('src', 0)); P.setdefault((3, 3), []).append(('src', 1))
    for k in range(1, nc): P.setdefault((3 + k, 5), []).append(('src', k + 1))
    P.setdefault((3 + nc, 4), []).append(('sink',))
    return P, max(q for q, r in P) + 3, 9

def place_two(n):
    nc = n - 1
    cores = [(3 + k // 2, 4 + (k % 2)) for k in range(nc)]                       # zigzag strip: consecutive cores touch
    for i in range(nc - 1): assert touch(cores[i], cores[i + 1])
    cs = set(cores)
    # sink cell: touches the last core, is not the previous core
    sink = None
    for c in nbrs(cores[-1]):
        if c not in cs and (nc < 2 or c != cores[-2]): sink = c; break
    srcs = [(0, 0), (1, 0)] + [(k + 1, k) for k in range(1, nc)]                   # (source index, target core)
    def cands(t):
        bad = {cores[t]}
        if t > 0: bad.add(cores[t - 1])
        bad.add(cores[t + 1] if t + 1 < nc else sink)
        return [c for c in nbrs(cores[t]) if c not in bad]
    best = [None]
    def dfs(i, used, extras, assign):
        if best[0] is not None and extras >= best[0][0]: return
        if i == len(srcs):
            best[0] = (extras, dict(assign)); return
        j, t = srcs[i]
        taken_by_target = {assign[x] for x in assign if srcs[x][1] == t}
        for h in cands(t):
            if h in used or h == sink or h in taken_by_target: continue
            dfs(i + 1, used | {h}, extras + (0 if h in cs else 1), {**assign, i: h})
    dfs(0, frozenset(), 0, {})
    assert best[0] is not None, 'no host assignment'
    P = {}
    for k, c in enumerate(cores): P.setdefault(c, []).append(('core', k))
    for i, h in best[0][1].items(): P.setdefault(h, []).append(('src', srcs[i][0]))
    P.setdefault(sink, []).append(('sink',))
    return P, max(q for q, r in P) + 3, 9, best[0][0]

def header_list(n):
    nc = n - 1; H = [('s', 0, 'c', 0, 'a'), ('s', 1, 'c', 0, 'b')]
    for k in range(1, nc): H += [('c', k - 1, 'c', k, 'a'), ('s', k + 1, 'c', k, 'b')]
    H.append(('c', nc - 1, 'k', 0, ''))
    return H

def header_task(HDR):
    out = ['  task header(input integer h);', '    reg got, lkd;', '    begin', '      h_ok = 0;', '      case (h)']
    for h, (s, j, d, k, p) in enumerate(HDR): out.append('        %d: %s' % (h, 'arm_k = 1;' if d == 'k' else 'arm_%s[%d] = 1;' % (p, k)))
    out += ['      endcase', '      @(posedge clk); #1;', '      case (h)']
    for h, (s, j, d, k, p) in enumerate(HDR): out.append('        %d: %s' % (h, ('go_s[%d] = 1;' % j) if s == 's' else ('go_c[%d] = 1;' % j)))
    out += ['      endcase', '      @(posedge clk); #1 go_s = 0; go_c = 0;', '      n = 0; got = 0;', '      while (!got && n < 200) begin @(posedge clk); #1 n = n + 1;', '        case (h)']
    for h, (s, j, d, k, p) in enumerate(HDR): out.append('          %d: got = %s;' % (h, 'hdr_k' if d == 'k' else 'got_%s[%d]' % (p, k)))
    out += ['        endcase end', '      halt = 1; n = 0; lkd = 0;', '      while (!lkd && n < 200) begin @(posedge clk); #1 n = n + 1;', '        case (h)']
    for h, (s, j, d, k, p) in enumerate(HDR): out.append('          %d: lkd = %s;' % (h, ('lk_s[%d]' % j) if s == 's' else ('lk_c[%d]' % j)))
    out += ['        endcase end', '      if (!lkd) begin', '        case (h)']
    for h, (s, j, d, k, p) in enumerate(HDR): out.append('          %d: %s' % (h, ('ab_s[%d] = 1;' % j) if s == 's' else ('ab_c[%d] = 1;' % j)))
    out += ['        endcase', '        @(posedge clk); #1 ab_s = 0; ab_c = 0; end',
            '      h_ok = lkd; @(posedge clk); #1 clr_all = 1; @(posedge clk); #1 clr_all = 0; halt = 0;',
            '      arm_a = 0; arm_b = 0; arm_k = 0; repeat (2) @(posedge clk);', '    end', '  endtask']
    return '\n'.join(out)

Z = {'cc': ".go_c(1'b0), .abort_c(1'b0), .arm_a(1'b0), .arm_b(1'b0), .cfg_we(1'b0), .cfg_tto(8'h00), .cfg_ttn(8'h00), .got_a(), .got_b(), .c_locked(), .c_failed()",
     'ss': ".go_s(1'b0), .start(1'b0), .abort_s(1'b0), .s_bit(1'b0), .s_tail(1'b0), .s_adv(), .s_locked(), .s_failed(), .s_done()",
     'kk': ".arm_k(1'b0), .k_hdr(), .k_ready(1'b1), .k_vld(), .k_bit(), .k_tail(), .k_done()"}

def cell_inst(kind, roles):
    core = [r for r in roles if r[0] == 'core']; src = [r for r in roles if r[0] == 'src']; snk = [r for r in roles if r[0] == 'sink']
    k = core[0][1] if core else None; j = src[0][1] if src else None
    cc = (".go_c(go_c[%d]), .abort_c(ab_c[%d]), .arm_a(arm_a[%d]), .arm_b(arm_b[%d]), .cfg_we(cfg_c[%d]), .cfg_tto(tto[%d]), .cfg_ttn(ttn[%d]), .got_a(got_a[%d]), .got_b(got_b[%d]), .c_locked(lk_c[%d]), .c_failed(fl_c[%d])" % ((k,) * 11)) if core else Z['cc']
    ss = (".go_s(go_s[%d]), .start(start), .abort_s(ab_s[%d]), .s_bit(sbit[%d]), .s_tail(stail[%d]), .s_adv(sadv_s[%d]), .s_locked(lk_s[%d]), .s_failed(fl_s[%d]), .s_done()" % ((j,) * 7)) if src else Z['ss']
    kk = ".arm_k(arm_k), .k_hdr(hdr_k), .k_ready(kready), .k_vld(k_vld), .k_bit(k_bit), .k_tail(k_tail), .k_done(dn_k)" if snk else Z['kk']
    if kind == 'one': return 'wf_mut_v2 u (`CONN2, %s, %s, %s, .leak(leak[C]));' % (cc, ss, kk)
    via = 0 if kind in ('twonov', 'split0') else 1
    io = 1 if (src or snk) else 0
    if kind in ('two', 'twonov'):
        c2 = cc.replace('.go_c(', '.go_c2(').replace('.abort_c(', '.abort_c2(').replace('.arm_a(', '.arm_a2(').replace('.arm_b(', '.arm_b2(').replace('.cfg_we(', '.cfg_we2(').replace('.cfg_tto(', '.cfg_tto2(').replace('.cfg_ttn(', '.cfg_ttn2(').replace('.got_a(', '.got_a2(').replace('.got_b(', '.got_b2(').replace('.c_locked(', '.c2_locked(').replace('.c_failed(', '.c2_failed(')
        return 'wf_mut2_v4 #(.C1(0), .C2(%d), .IO(%d), .VIA(%d)) u (`CONN2, %s, %s, %s, %s, .leak(leak[C]));' % (1 if core else 0, io, via, c2, cc.replace('.go_c(go_c[%d])' % k, '.go_c(1\'b0)') if False else Z['cc'], ss, kk)
    # split: core in slot 1 (compute-only cell), roles in separate cells
    c2z = Z['cc'].replace('.go_c(', '.go_c2(').replace('.abort_c(', '.abort_c2(').replace('.arm_a(', '.arm_a2(').replace('.arm_b(', '.arm_b2(').replace('.cfg_we(', '.cfg_we2(').replace('.cfg_tto(', '.cfg_tto2(').replace('.cfg_ttn(', '.cfg_ttn2(').replace('.got_a(', '.got_a2(').replace('.got_b(', '.got_b2(').replace('.c_locked(', '.c2_locked(').replace('.c_failed(', '.c2_failed(')
    return 'wf_mut2_v4 #(.C1(%d), .C2(0), .IO(%d), .VIA(%d)) u (`CONN2, %s, %s, %s, %s, .leak(leak[C]));' % (1 if core else 0, io, via, c2z, cc, ss, kk)

def build(n, kind):
    two = kind != 'one'; nc = n - 1; NB = 2 * n; extras = 0
    if kind in ('one', 'split', 'split0'): P, W, H = place_one(n)
    else: P, W, H, extras = place_two(n)
    HDR = header_list(n); assert len(HDR) == 2 * n - 1
    PW = 12 if two else 6
    name = 'tb_mult%d_%s.v' % (n, kind)
    cells = ['      if (q == %d && r == %d) begin: role\n        %s\n      end else' % (q, r, cell_inst(kind, roles)) for (q, r), roles in P.items()]
    idle = ("wf_mut2_v4 #(.C1(0), .C2(0), .IO(0), .VIA(%d)) u (`CONN2, %s, %s, %s, %s, .leak(leak[C]));" % (0 if kind in ('twonov', 'split0') else 1, Z['cc'].replace('.go_c(', '.go_c2(').replace('.abort_c(', '.abort_c2(').replace('.arm_a(', '.arm_a2(').replace('.arm_b(', '.arm_b2(').replace('.cfg_we(', '.cfg_we2(').replace('.cfg_tto(', '.cfg_tto2(').replace('.cfg_ttn(', '.cfg_ttn2(').replace('.got_a(', '.got_a2(').replace('.got_b(', '.got_b2(').replace('.c_locked(', '.c2_locked(').replace('.c_failed(', '.c2_failed('), Z['cc'], Z['ss'], Z['kk'])) if two else \
           ("wf_mut_v2 u (`CONN2, %s, %s, %s, .leak(leak[C]));" % (Z['cc'], Z['ss'], Z['kk']))
    lay = ['// layout (q,r): ' + '; '.join('(%d,%d) %s' % (q, r, '+'.join(('core%d' % x[1]) if x[0] == 'core' else ('src%d' % x[1]) if x[0] == 'src' else 'sink' for x in roles)) for (q, r), roles in sorted(P.items(), key=lambda kv: (kv[0][1], kv[0][0])))]
    t = ('// %s - generated by gen_mult_v2.py (ledger #1973): %d x %d bit serial-parallel multiplier, cell model "%s", %d cells (%d extra), every connection between touching cells.\n' % (name, n, n, kind, len(P), extras)) + '\n'.join(lay) + '\n`timescale 1ns/1ps\n`include "wf_ports_v2.vh"\n' + ('`include "wf_ports12_v1.vh"\n' if two else '')
    t += '''module tb;
  parameter W = %(W)d, H = %(H)d, N = %(NB)d, STALL = 0, NRAND = 300, SEED = 1;
  localparam NC = W * H, NS = %(n)d, NK = %(nc)d;
  reg clk = 0, rst = 1; always #5 clk = ~clk;
  reg halt = 0, clr_all = 0, start = 0, arm_k = 0, h_ok = 0;
  reg [NK-1:0] go_c = 0, ab_c = 0, arm_a = 0, arm_b = 0, cfg_c = 0; wire [NK-1:0] got_a, got_b, lk_c, fl_c;
  reg [NS-1:0] go_s = 0, ab_s = 0; wire [NS-1:0] lk_s, fl_s, sadv_s;
  wire hdr_k, dn_k, k_vld, k_bit, k_tail;
  reg [7:0] tto [0:NK-1]; reg [7:0] ttn [0:NK-1];
  reg [N-1:0] wsrc [0:NS-1]; reg [N-1:0] word_s; reg [15:0] idx [0:NS-1]; reg [15:0] cs = 0; reg tog = 0;
  wire [NC-1:0] leak;
  wire kready = STALL ? tog : 1'b1;
  wire [NS-1:0] sbit, stail;
  genvar q, r, f, g;
  generate for (g = 0; g < NS; g = g + 1) begin: sg
    assign sbit[g] = (idx[g] < N) ? wsrc[g][idx[g]] : 1'b0;
    assign stail[g] = (idx[g] == N-1);
    always @(posedge clk) if (go_s[g]) idx[g] <= 0; else if (sadv_s[g]) idx[g] <= idx[g] + 1;
  end endgenerate
  always @(posedge clk) begin
    tog <= ~tog;
    if (rst || start) begin cs <= 0; word_s <= 0; end
    else if (k_vld) begin word_s[cs] <= k_bit; cs <= cs + 1; end
  end
  generate
  for (r = 0; r < H; r = r + 1) begin: gr
    for (q = 0; q < W; q = q + 1) begin: gq
      localparam C = r * W + q;
      wire [%(P1)d:0] o_wv, o_bt, o_dv, o_dd, o_dt, o_rdy;
      wire [%(P1)d:0] i_wv, i_bt, i_dv, i_dd, i_dt, i_rdy;
      for (f = 0; f < %(PW)d; f = f + 1) begin: gf
        localparam integer ff = f %% 6, bb = f / 6;
        localparam integer DQ = (ff==0) ? 1 : (ff==1) ? 1 : (ff==2) ? 0 : (ff==3) ? -1 : (ff==4) ? -1 : 0;
        localparam integer DR = (ff==0) ? 0 : (ff==1) ? -1 : (ff==2) ? -1 : (ff==3) ? 0 : (ff==4) ? 1 : 1;
        localparam integer NQ = q + DQ, NR = r + DR, OF = (ff + 3) %% 6 + 6 * bb;
        if (NQ >= 0 && NQ < W && NR >= 0 && NR < H) begin: nb
          assign i_wv[f]  = gr[NR].gq[NQ].o_wv[OF];   assign i_bt[f]  = gr[NR].gq[NQ].o_bt[OF];
          assign i_dv[f]  = gr[NR].gq[NQ].o_dv[OF];   assign i_dd[f]  = gr[NR].gq[NQ].o_dd[OF];
          assign i_dt[f]  = gr[NR].gq[NQ].o_dt[OF];   assign i_rdy[f] = gr[NR].gq[NQ].o_rdy[OF];
        end else begin: nn
          assign i_wv[f] = 1'b0; assign i_bt[f] = 1'b0; assign i_dv[f] = 1'b0;
          assign i_dd[f] = 1'b0; assign i_dt[f] = 1'b0; assign i_rdy[f] = 1'b0;
        end
      end
`define CONN2 \\
        .clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), \\
        .wv_i(i_wv), .bt_i(i_bt), .dv_i(i_dv), .dd_i(i_dd), .dt_i(i_dt), .rdy_i(i_rdy), \\
        .wv_o(o_wv), .bt_o(o_bt), .dv_o(o_dv), .dd_o(o_dd), .dt_o(o_dt), .rdy_o(o_rdy)
''' % {'W': W, 'H': H, 'NB': NB, 'n': n, 'nc': nc, 'P1': PW - 1, 'PW': PW}
    t += '\n'.join(cells) + '\n      begin: idle\n        ' + idle + '\n      end\n    end\n  end\n  endgenerate\n\n'
    t += '''  integer n, errs = 0, ntest = 0, x, y, i, ri, c, nfail_setup = 0, cyc = 0, t_set = 0, t_dat = 0, c0, sd, nlock_fail = 0; reg [7:0] to, tn; reg pa, pb, s_, a_, b_;
  integer spec [0:11]; reg [N-1:0] expect_w;
  always @(posedge clk) cyc <= cyc + 1;
''' + header_task(HDR) + '''
  task one(input integer xx, input integer yy);
    begin
      rst = 1; repeat (3) @(posedge clk); #1 rst = 0; repeat (2) @(posedge clk); #1;
      for (c = 0; c < NS; c = c + 1) wsrc[c] = xx << c;
      for (c = 0; c < NK; c = c + 1) begin
        for (i = 0; i < 8; i = i + 1) begin
          a_ = i[2]; b_ = i[1]; s_ = i[0];
          if (c == 0) begin pa = a_ & yy[0]; pb = b_ & yy[1]; end else begin pa = a_; pb = b_ & yy[c + 1]; end
          to[i] = pa ^ pb ^ s_; tn[i] = (pa & pb) | (pa & s_) | (pb & s_);
        end
        tto[c] = to; ttn[c] = tn;
      end
      #1 cfg_c = {NK{1'b1}}; @(posedge clk); #1 cfg_c = 0;
      c0 = cyc; nfail_setup = 0;
      for (i = 0; i < 2 * NS - 1; i = i + 1) begin header(i); if (!h_ok) nfail_setup = nfail_setup + 1; end
      t_set = cyc - c0; expect_w = xx * yy;
      if (nfail_setup) begin errs = errs + 1; nlock_fail = nlock_fail + 1; if (nlock_fail < 4) $display("  x=%0d y=%0d: %0d headers did not lock", xx, yy, nfail_setup); end
      else begin
        #1 start = 1; @(posedge clk); #1 start = 0; c0 = cyc;
        n = 0; while (!dn_k && n < 4000) begin @(posedge clk); n = n + 1; end
        t_dat = cyc - c0; repeat (20) @(posedge clk);
        if (!dn_k || word_s !== expect_w || |leak) begin errs = errs + 1; if (errs < 6) $display("  x=%0d y=%0d: got %0d expect %0d leak=%0d done=%b", xx, yy, word_s, expect_w, $countones(leak), dn_k); end
      end
      ntest = ntest + 1;
    end
  endtask
  initial begin
    spec[0] = 0; spec[1] = 1; spec[2] = 2; spec[3] = 3; spec[4] = (1 << NS) - 1; spec[5] = (1 << NS) - 2; spec[6] = 1 << (NS-1); spec[7] = (1 << (NS-1)) - 1; spec[8] = 85 & ((1 << NS) - 1); spec[9] = 170 & ((1 << NS) - 1); spec[10] = 15; spec[11] = 240 & ((1 << NS) - 1);
    sd = SEED;
    repeat (4) @(posedge clk);
    for (y = 0; y < 12; y = y + 1) for (x = 0; x < 12; x = x + 1) one(spec[x], spec[y]);
    for (ri = 0; ri < NRAND; ri = ri + 1) begin x = $random(sd) & ((1 << NS) - 1); y = $random(sd) & ((1 << NS) - 1); one(x, y); end
    $display("RESULT @NAME@ stall=%0d : %s  products=%0d errors=%0d  setup=%0d cyc  data=%0d cyc (last)", STALL, errs == 0 ? "PASS" : "FAIL", ntest, errs, t_set, t_dat);
    $finish;
  end
  initial begin #2000000000; $display("RESULT @NAME@ TIMEOUT products=%0d errors=%0d", ntest, errs); $finish; end
endmodule
'''.replace('@NAME@', name.replace('.v', ''))
    open(name, 'w').write(t)
    return name, len(P), extras

if __name__ == '__main__':
    n = int(sys.argv[1])
    for kind in sys.argv[2:]: print(build(n, kind))
