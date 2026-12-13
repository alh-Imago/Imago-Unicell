#!/usr/bin/env python3
"""gen_mult4_v1.py - writes tb_mult4_v1.v (ONE plane, wf_mut_v2 cells, one role per cell) and tb_mult4_v2.v (TWO banks, wf_mut2_v4 cells with the vertical link; a cell may hold a compute core in slot 2
AND a source/sink role at once) - ledger #1972. A 4 x 4 bit serial-parallel multiplier, S = X * Y, X streamed LSB first, Y fixed in the compute tables:
  X0 = X, X1 = X<<1, X2 = X<<2, X3 = X<<3 (8-bit words from four source ports);  core C1: a = X0, b = X1;  C2: a = C1, b = X2;  C3: a = C2, b = X3;  S = C3.
  Per core the 8-bit tables are a full adder over (a gated by y, b gated by y', carry state): C1 gates a with y0 and b with y1; C2 gates b with y2; C3 gates b with y3.
Every connection is between TOUCHING cells (direct hand-over). The test loops over all X, Y (16 x 16) with a reset, tables, seven headers (one at a time) and the data run for each product."""
import sys

# placements: cells (q, r): roles  ('core', k) | ('src', j) | ('sink',) ; a cell may hold a core and a source/sink only in the two-bank version (core in slot 2)
ONE = {(5, 3): [('core', 0)], (6, 3): [('core', 1)], (7, 3): [('core', 2)], (4, 3): [('src', 0)], (5, 2): [('src', 1)], (6, 4): [('src', 2)], (7, 2): [('src', 3)], (8, 3): [('sink',)]}
TWO = {(5, 3): [('core', 0), ('src', 3)], (6, 3): [('core', 1)], (6, 2): [('core', 2), ('src', 0)], (5, 4): [('src', 1)], (6, 4): [('src', 2)], (7, 2): [('sink',)]}
HDR = [('s', 0, 'c', 0, 'a'), ('s', 1, 'c', 0, 'b'), ('c', 0, 'c', 1, 'a'), ('s', 2, 'c', 1, 'b'), ('c', 1, 'c', 2, 'a'), ('s', 3, 'c', 2, 'b'), ('c', 2, 'k', 0, '')]

def header_task():
    L = ['  task header(input integer h);', '    reg got, lkd;', '    begin', '      h_ok = 0;', '      case (h)']
    def arm(h):
        s, j, d, k, p = HDR[h]
        return ('arm_k = 1;' if d == 'k' else 'arm_%s[%d] = 1;' % (p, k))
    def go(h):
        s, j, d, k, p = HDR[h]
        return ('go_s[%d] = 1;' % j) if s == 's' else ('go_c[%d] = 1;' % j)
    def got(h):
        s, j, d, k, p = HDR[h]
        return 'hdr_k' if d == 'k' else 'got_%s[%d]' % (p, k)
    def lk(h):
        s, j, d, k, p = HDR[h]
        return ('lk_s[%d]' % j) if s == 's' else ('lk_c[%d]' % j)
    def ab(h):
        s, j, d, k, p = HDR[h]
        return ('ab_s[%d] = 1;' % j) if s == 's' else ('ab_c[%d] = 1;' % j)
    for nm, f in (('ARM', arm), ('GO', go)):
        pass
    L.append('      ' + '\n      '.join(''))
    out = []
    out.append('      case (h)')
    for h in range(7): out.append('        %d: %s' % (h, arm(h)))
    out.append('      endcase')
    out.append('      @(posedge clk); #1;')
    out.append('      case (h)')
    for h in range(7): out.append('        %d: %s' % (h, go(h)))
    out.append('      endcase')
    out.append('      @(posedge clk); #1 go_s = 0; go_c = 0;')
    out.append('      n = 0; got = 0;')
    out.append('      while (!got && n < 200) begin @(posedge clk); #1 n = n + 1;')
    out.append('        case (h)')
    for h in range(7): out.append('          %d: got = %s;' % (h, got(h)))
    out.append('        endcase end')
    out.append('      halt = 1; n = 0; lkd = 0;')
    out.append('      while (!lkd && n < 200) begin @(posedge clk); #1 n = n + 1;')
    out.append('        case (h)')
    for h in range(7): out.append('          %d: lkd = %s;' % (h, lk(h)))
    out.append('        endcase end')
    out.append('      if (!lkd) begin')
    out.append('        case (h)')
    for h in range(7): out.append('          %d: %s' % (h, ab(h)))
    out.append('        endcase')
    out.append('        @(posedge clk); #1 ab_s = 0; ab_c = 0; end')
    out.append('      h_ok = lkd; @(posedge clk); #1 clr_all = 1; @(posedge clk); #1 clr_all = 0; halt = 0;')
    out.append('      arm_a = 0; arm_b = 0; arm_k = 0; repeat (2) @(posedge clk);')
    out.append('    end')
    out.append('  endtask')
    return '\n'.join(['  task header(input integer h);', '    reg got, lkd;', '    begin', '      h_ok = 0;'] + out)

def cell_inst(two, pos, roles):
    core = [r for r in roles if r[0] == 'core']; src = [r for r in roles if r[0] == 'src']; snk = [r for r in roles if r[0] == 'sink']
    k = core[0][1] if core else None
    j = src[0][1] if src else None
    cc = ('.go_c(go_c[%d]), .abort_c(ab_c[%d]), .arm_a(arm_a[%d]), .arm_b(arm_b[%d]), .cfg_we(cfg_c[%d]), .cfg_tto(tto%d), .cfg_ttn(ttn%d), .got_a(got_a[%d]), .got_b(got_b[%d]), .c_locked(lk_c[%d]), .c_failed(fl_c[%d])' % ((k,) * 11)) if core else \
         '.go_c(1\'b0), .abort_c(1\'b0), .arm_a(1\'b0), .arm_b(1\'b0), .cfg_we(1\'b0), .cfg_tto(8\'h00), .cfg_ttn(8\'h00), .got_a(), .got_b(), .c_locked(), .c_failed()'
    ss = ('.go_s(go_s[%d]), .start(start), .abort_s(ab_s[%d]), .s_bit(sbit[%d]), .s_tail(stail[%d]), .s_adv(sadv_s[%d]), .s_locked(lk_s[%d]), .s_failed(fl_s[%d]), .s_done()' % ((j,) * 7)) if src else \
         '.go_s(1\'b0), .start(1\'b0), .abort_s(1\'b0), .s_bit(1\'b0), .s_tail(1\'b0), .s_adv(), .s_locked(), .s_failed(), .s_done()'
    kk = '.arm_k(arm_k), .k_hdr(hdr_k), .k_ready(kready), .k_vld(k_vld), .k_bit(k_bit), .k_tail(k_tail), .k_done(dn_k)' if snk else \
         '.arm_k(1\'b0), .k_hdr(), .k_ready(1\'b1), .k_vld(), .k_bit(), .k_tail(), .k_done()'
    if not two:
        return 'wf_mut_v2 u (`CONN2, %s, %s, %s, .leak(leak[C]));' % (cc, ss, kk)
    c2 = cc.replace('.go_c(', '.go_c2(').replace('.abort_c(', '.abort_c2(').replace('.arm_a(', '.arm_a2(').replace('.arm_b(', '.arm_b2(').replace('.cfg_we(', '.cfg_we2(').replace('.cfg_tto(', '.cfg_tto2(').replace('.cfg_ttn(', '.cfg_ttn2(').replace('.got_a(', '.got_a2(').replace('.got_b(', '.got_b2(').replace('.c_locked(', '.c2_locked(').replace('.c_failed(', '.c2_failed(')
    c1 = '.go_c(1\'b0), .abort_c(1\'b0), .arm_a(1\'b0), .arm_b(1\'b0), .cfg_we(1\'b0), .cfg_tto(8\'h00), .cfg_ttn(8\'h00), .got_a(), .got_b(), .c_locked(), .c_failed()'
    io = 1 if (src or snk) else 0
    return 'wf_mut2_v4 #(.C1(0), .C2(%d), .IO(%d)) u (`CONN2, %s, %s, %s, %s, .leak(leak[C]));' % (1 if core else 0, io, c2, c1, ss, kk)

def build(two, placement):
    N = 8
    cells = []
    for (q, r), roles in placement.items():
        cells.append('      if (q == %d && r == %d) begin: role\n        %s\n      end else' % (q, r, cell_inst(two, (q, r), roles)))
    default = 'begin: idle\n        %s\n      end' % ('wf_mut2_v4 #(.C1(0), .C2(0), .IO(0)) u (`CONN2, .go_c2(1\'b0), .abort_c2(1\'b0), .arm_a2(1\'b0), .arm_b2(1\'b0), .cfg_we2(1\'b0), .cfg_tto2(8\'h00), .cfg_ttn2(8\'h00), .got_a2(), .got_b2(), .c2_locked(), .c2_failed(), .go_c(1\'b0), .abort_c(1\'b0), .arm_a(1\'b0), .arm_b(1\'b0), .cfg_we(1\'b0), .cfg_tto(8\'h00), .cfg_ttn(8\'h00), .got_a(), .got_b(), .c_locked(), .c_failed(), .go_s(1\'b0), .start(1\'b0), .abort_s(1\'b0), .s_bit(1\'b0), .s_tail(1\'b0), .s_adv(), .s_locked(), .s_failed(), .s_done(), .arm_k(1\'b0), .k_hdr(), .k_ready(1\'b1), .k_vld(), .k_bit(), .k_tail(), .k_done(), .leak(leak[C]));' if two else
        'wf_mut_v2 u (`CONN2, .go_c(1\'b0), .abort_c(1\'b0), .arm_a(1\'b0), .arm_b(1\'b0), .cfg_we(1\'b0), .cfg_tto(8\'h00), .cfg_ttn(8\'h00), .got_a(), .got_b(), .c_locked(), .c_failed(), .go_s(1\'b0), .start(1\'b0), .abort_s(1\'b0), .s_bit(1\'b0), .s_tail(1\'b0), .s_adv(), .s_locked(), .s_failed(), .s_done(), .arm_k(1\'b0), .k_hdr(), .k_ready(1\'b1), .k_vld(), .k_bit(), .k_tail(), .k_done(), .leak(leak[C]));')
    P = 12 if two else 6
    name = 'tb_mult4_v2.v' if two else 'tb_mult4_v1.v'
    head = '// %s - generated by gen_mult4_v1.py (ledger #1972). 4 x 4 bit serial-parallel multiplier, %s; every connection between touching cells (direct hand-over). See gen_mult4_v1.py for the design.\n' % (name, 'TWO banks, wf_mut2_v4 cells (VIA=1), a cell may hold a core (slot 2) and a source/sink at once' if two else 'ONE plane, wf_mut_v2 cells, one role per cell')
    t = head + '`timescale 1ns/1ps\n`include "wf_ports_v2.vh"\n' + ('`include "wf_ports12_v1.vh"\n' if two else '') + '''module tb;
  parameter W = 12, H = 8, N = 8, STALL = 0, XS = 0, XE = 15, YS = 0, YE = 15;
  localparam NC = W * H;
  reg clk = 0, rst = 1; always #5 clk = ~clk;
  reg halt = 0, clr_all = 0, start = 0, arm_k = 0, h_ok = 0;
  reg [2:0] go_c = 0, ab_c = 0, arm_a = 0, arm_b = 0, cfg_c = 0; wire [2:0] got_a, got_b, lk_c, fl_c;
  reg [3:0] go_s = 0, ab_s = 0; wire [3:0] lk_s, fl_s, sadv_s;
  wire hdr_k, dn_k, k_vld, k_bit, k_tail;
  reg [7:0] tto0, ttn0, tto1, ttn1, tto2, ttn2;
  reg [N-1:0] wsrc0, wsrc1, wsrc2, wsrc3, word_s; reg [15:0] idx0 = 0, idx1 = 0, idx2 = 0, idx3 = 0, cs = 0; reg tog = 0;
  wire [NC-1:0] leak;
  wire kready = STALL ? tog : 1'b1;
  wire [3:0] sbit = {idx3 < N ? wsrc3[idx3] : 1'b0, idx2 < N ? wsrc2[idx2] : 1'b0, idx1 < N ? wsrc1[idx1] : 1'b0, idx0 < N ? wsrc0[idx0] : 1'b0};
  wire [3:0] stail = {idx3 == N-1, idx2 == N-1, idx1 == N-1, idx0 == N-1};
  always @(posedge clk) begin
    tog <= ~tog;
    if (go_s[0]) idx0 <= 0; else if (sadv_s[0]) idx0 <= idx0 + 1;
    if (go_s[1]) idx1 <= 0; else if (sadv_s[1]) idx1 <= idx1 + 1;
    if (go_s[2]) idx2 <= 0; else if (sadv_s[2]) idx2 <= idx2 + 1;
    if (go_s[3]) idx3 <= 0; else if (sadv_s[3]) idx3 <= idx3 + 1;
    if (rst || start) begin cs <= 0; word_s <= 0; end
    else if (k_vld) begin word_s[cs] <= k_bit; cs <= cs + 1; end
  end
  genvar q, r, f;
  generate
  for (r = 0; r < H; r = r + 1) begin: gr
    for (q = 0; q < W; q = q + 1) begin: gq
      localparam C = r * W + q;
      wire [%(P1)d:0] o_wv, o_bt, o_dv, o_dd, o_dt, o_rdy;
      wire [%(P1)d:0] i_wv, i_bt, i_dv, i_dd, i_dt, i_rdy;
      for (f = 0; f < %(P)d; f = f + 1) begin: gf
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
''' % {'P': P, 'P1': P - 1}
    t += '\n'.join(cells) + '\n      ' + default + '\n    end\n  end\n  endgenerate\n\n'
    t += '''  integer n, errs = 0, ntest = 0, x, y, i, c, nfail_setup = 0, cyc = 0, t_set = 0, t_dat = 0, c0; reg [7:0] to, tn; reg pa, pb, s_, a_, b_, yb, yb2;
  always @(posedge clk) cyc <= cyc + 1;
''' + header_task() + '''
  task one(input integer xx, input integer yy);
    begin
      rst = 1; repeat (3) @(posedge clk); #1 rst = 0; repeat (2) @(posedge clk); #1;
      wsrc0 = xx; wsrc1 = xx << 1; wsrc2 = xx << 2; wsrc3 = xx << 3;
      for (c = 0; c < 3; c = c + 1) begin
        for (i = 0; i < 8; i = i + 1) begin
          a_ = i[2]; b_ = i[1]; s_ = i[0];
          if (c == 0) begin pa = a_ & yy[0]; pb = b_ & yy[1]; end else begin pa = a_; pb = b_ & yy[c + 1]; end
          to[i] = pa ^ pb ^ s_; tn[i] = (pa & pb) | (pa & s_) | (pb & s_);
        end
        if (c == 0) begin tto0 = to; ttn0 = tn; end else if (c == 1) begin tto1 = to; ttn1 = tn; end else begin tto2 = to; ttn2 = tn; end
      end
      #1 cfg_c = 3'b111; @(posedge clk); #1 cfg_c = 0;
      c0 = cyc; nfail_setup = 0;
      for (i = 0; i < 7; i = i + 1) begin header(i); if (!h_ok) nfail_setup = nfail_setup + 1; end
      t_set = cyc - c0;
      if (nfail_setup) begin errs = errs + 1; $display("  x=%0d y=%0d: %0d headers did not lock", xx, yy, nfail_setup); end
      else begin
        #1 start = 1; @(posedge clk); #1 start = 0; c0 = cyc;
        n = 0; while (!dn_k && n < 2000) begin @(posedge clk); n = n + 1; end
        t_dat = cyc - c0; repeat (20) @(posedge clk);
        if (!dn_k || word_s !== xx * yy || |leak) begin errs = errs + 1; $display("  x=%0d y=%0d: got %0d expect %0d leak=%0d done=%b", xx, yy, word_s, xx * yy, $countones(leak), dn_k); end
      end
      ntest = ntest + 1;
    end
  endtask
  initial begin
    repeat (4) @(posedge clk);
    for (y = YS; y <= YE; y = y + 1) for (x = XS; x <= XE; x = x + 1) one(x, y);
    $display("RESULT @NAME@ stall=%0d : %s  products=%0d errors=%0d  setup=%0d cyc  data=%0d cyc (last)", STALL, errs == 0 ? "PASS" : "FAIL", ntest, errs, t_set, t_dat);
    $finish;
  end
  initial begin #400000000; $display("RESULT @NAME@ TIMEOUT products=%0d errors=%0d", ntest, errs); $finish; end
endmodule
'''.replace('@NAME@', name.replace('.v', ''))
    open(name, 'w').write(t)

build(False, ONE); build(True, TWO)
