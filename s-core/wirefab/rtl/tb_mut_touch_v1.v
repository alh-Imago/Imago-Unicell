// tb_mut_touch_v1.v - COMPUTE CELLS IN TOUCHING CELLS (ledger #1971): S = (A op B) op C with F1 and F2 in adjacent cells (F1 output goes straight into F2); every node also touches its partner. Was tb_mut_grid_v2.v - PORT-FORM I/O (ledger #1961): the RAM side (word, bit counters, sink store) is in this testbench; cells are wf_mut_v2. Was tb_mut_grid_v1.v - the chain test (A xor/add B -> F -> S) on a grid in which EVERY cell is a wf_mut_v1 (ledger #1960); the roles are chosen by the loader's pins. Was: tb_grid2_v1.v (ledger #1953). Was: tb_wirefab_v2.v - v2 testbench: hex grid of wf_cell_v2, sources A,B, compute cell F, sink S.
// The LOADER (bottom) is the only thing that starts a header, so two headers can never
// collide. Per header it: arms the destination port, launches the source, waits for the
// destination to answer, raises halt (wave stops), waits for the lock, pulses clr_all.
//   MODE 0: S = A xor B     MODE 1: S = A + B (serial adder)     STALL 1: sink takes every other clock
`timescale 1ns/1ps
`include "wf_ports_v2.vh"
module tb;
  parameter LAYERS = 1, W = 12, H = 8, N = 33, MODE = 0, STALL = 0, SEED = 1;
  localparam NC = W * H;
  parameter AQ = 5, AR = 3, BQ = 6, BR = 4, FQ = 6, FR = 3, GQ = 7, GR = 3, CQ = 7, CR = 2, SQ = 8, SR = 3;

  reg clk = 0, rst = 1;
  always #5 clk = ~clk;

  reg go_c = 0, ab_c = 0, go_g = 0, ab_g = 0, arm_ga = 0, arm_gb = 0;
  reg go_a = 0, go_b = 0, go_f = 0, start = 0, cfg_we = 0, ab_a = 0, ab_b = 0, ab_f = 0;
  reg arm_fa = 0, arm_fb = 0, arm_s = 0, halt = 0, clr_all = 0;
  reg [N-1:0] word_a, word_b, word_c;
  reg [7:0] cfg_tto, cfg_ttn;
  wire lk_c, fl_c, dn_c, lk_g, fl_g, got_ga, got_gb; wire sadv_c;
  wire lk_a, fl_a, dn_a, lk_b, fl_b, dn_b, lk_f, fl_f, got_fa, got_fb, hdr_s, dn_s;
  reg [N-1:0] word_s;
  wire [NC-1:0] leak;

  // ---- the RAM side: one bit at a time through the cell ports ----
  reg [15:0] ia = 0, ib = 0, ic = 0, cs = 0; reg tog = 0; wire sadv_a, sadv_b, k_vld_s, k_bit_s, k_tail_s;
  wire kready = STALL ? tog : 1'b1;
  always @(posedge clk) begin
    tog <= ~tog;
    if (go_a) ia <= 0; else if (sadv_a) ia <= ia + 1;
    if (go_b) ib <= 0; else if (sadv_b) ib <= ib + 1;
    if (go_c) ic <= 0; else if (sadv_c) ic <= ic + 1;
    if (rst) begin cs <= 0; word_s <= 0; end
    else if (k_vld_s) begin word_s[cs] <= k_bit_s; cs <= cs + 1; end
  end
  genvar q, r, f;
  generate
  for (r = 0; r < H; r = r + 1) begin: gr
    for (q = 0; q < W; q = q + 1) begin: gq
      localparam C = r * W + q;
      wire [5:0] o_wv, o_bt, o_dv, o_dd, o_dt, o_rdy;
      wire [5:0] i_wv, i_bt, i_dv, i_dd, i_dt, i_rdy;
      for (f = 0; f < 6; f = f + 1) begin: gf
        localparam integer DQ = (f==0) ? 1 : (f==1) ? 1 : (f==2) ? 0 : (f==3) ? -1 : (f==4) ? -1 : 0;
        localparam integer DR = (f==0) ? 0 : (f==1) ? -1 : (f==2) ? -1 : (f==3) ? 0 : (f==4) ? 1 : 1;
        localparam integer NQ = q + DQ, NR = r + DR, OF = (f + 3) % 6;
        if (NQ >= 0 && NQ < W && NR >= 0 && NR < H) begin: nb
          assign i_wv[f]  = gr[NR].gq[NQ].o_wv[OF];   assign i_bt[f]  = gr[NR].gq[NQ].o_bt[OF];
          assign i_dv[f]  = gr[NR].gq[NQ].o_dv[OF];   assign i_dd[f]  = gr[NR].gq[NQ].o_dd[OF];
          assign i_dt[f]  = gr[NR].gq[NQ].o_dt[OF];   assign i_rdy[f] = gr[NR].gq[NQ].o_rdy[OF];
        end else begin: nn
          assign i_wv[f] = 1'b0; assign i_bt[f] = 1'b0; assign i_dv[f] = 1'b0;
          assign i_dd[f] = 1'b0; assign i_dt[f] = 1'b0; assign i_rdy[f] = 1'b0;
        end
      end
`define CONN2 \
        .clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), \
        .wv_i(i_wv), .bt_i(i_bt), .dv_i(i_dv), .dd_i(i_dd), .dt_i(i_dt), .rdy_i(i_rdy), \
        .wv_o(o_wv), .bt_o(o_bt), .dv_o(o_dv), .dd_o(o_dd), .dt_o(o_dt), .rdy_o(o_rdy)
      // EVERY cell is the same module; the role pins of the cells at the six positions are driven by the loader, all others are tied off.
      localparam isA = (q == AQ && r == AR), isB = (q == BQ && r == BR), isF = (q == FQ && r == FR), isS = (q == SQ && r == SR), isG = (q == GQ && r == GR), isC = (q == CQ && r == CR);
      wire ga, gb, ckl, cfl, kh, kd, sd, lk_x, fl_x, sadv, kv, kb, kt;
      wf_mut_v2 u (`CONN2,
         .go_c(isF ? go_f : isG ? go_g : 1'b0), .abort_c(isF ? ab_f : isG ? ab_g : 1'b0), .arm_a(isF ? arm_fa : isG ? arm_ga : 1'b0), .arm_b(isF ? arm_fb : isG ? arm_gb : 1'b0), .cfg_we(cfg_we), .cfg_tto(cfg_tto), .cfg_ttn(cfg_ttn),
         .got_a(ga), .got_b(gb), .c_locked(ckl), .c_failed(cfl),
         .go_s(isA ? go_a : isB ? go_b : isC ? go_c : 1'b0), .start(start), .abort_s(isA ? ab_a : isB ? ab_b : isC ? ab_c : 1'b0),
         .s_bit(isA ? (ia < N ? word_a[ia] : 1'b0) : isB ? (ib < N ? word_b[ib] : 1'b0) : (ic < N ? word_c[ic] : 1'b0)), .s_tail(isA ? (ia == N-1) : isB ? (ib == N-1) : (ic == N-1)), .s_adv(sadv),
         .s_locked(lk_x), .s_failed(fl_x), .s_done(sd), .arm_k(isS ? arm_s : 1'b0), .k_hdr(kh), .k_ready(kready), .k_vld(kv), .k_bit(kb), .k_tail(kt), .k_done(kd), .leak(leak[C]));
      if (isC) begin: rc assign lk_c = lk_x; assign fl_c = fl_x; assign dn_c = sd; assign sadv_c = sadv; end
      if (isG) begin: rg assign lk_g = ckl; assign fl_g = cfl; assign got_ga = ga; assign got_gb = gb; end
      if (isA) begin: ra assign lk_a = lk_x; assign fl_a = fl_x; assign dn_a = sd; assign sadv_a = sadv; end
      if (isB) begin: rb assign lk_b = lk_x; assign fl_b = fl_x; assign dn_b = sd; assign sadv_b = sadv; end
      if (isF) begin: rf assign lk_f = ckl; assign fl_f = cfl; assign got_fa = ga; assign got_fb = gb; end
      if (isS) begin: rs assign hdr_s = kh; assign dn_s = kd; assign k_vld_s = kv; assign k_bit_s = kb; assign k_tail_s = kt; end
    end
  end
  endgenerate

  // ---------------- the loader ----------------
  localparam LIM = 200;                       // loader's header time-out (clocks)
  integer cyc = 0, t_first = 0, t_locked = 0, t_done = 0, errs = 0, n, hdr_cyc0, h_ok;
  integer seed_a, seed_b;
  always @(posedge clk) cyc <= cyc + 1;
  reg [N-1:0] expect_w;

  // One header: sel 0 = A -> F.a, 1 = B -> F.b, 2 = F -> G.a, 3 = C -> G.b, 4 = G -> S
  task header(input integer sel);
    reg got, lkd;
    begin
      h_ok = 0;
      if (sel == 0) arm_fa = 1; else if (sel == 1) arm_fb = 1; else if (sel == 2) arm_ga = 1; else if (sel == 3) arm_gb = 1; else arm_s = 1;
      @(posedge clk); #1;
      if (sel == 0) go_a = 1; else if (sel == 1) go_b = 1; else if (sel == 2) go_f = 1; else if (sel == 3) go_c = 1; else go_g = 1;
      @(posedge clk); #1 go_a = 0; go_b = 0; go_f = 0; go_c = 0; go_g = 0;
      n = 0; got = 0;
      while (!got && n < LIM) begin
        @(posedge clk); #1 n = n + 1;
        got = (sel == 0) ? got_fa : (sel == 1) ? got_fb : (sel == 2) ? got_ga : (sel == 3) ? got_gb : hdr_s;
      end
      halt = 1;
      n = 0; lkd = 0;
      while (!lkd && n < LIM) begin
        @(posedge clk); #1 n = n + 1;
        lkd = (sel == 0) ? lk_a : (sel == 1) ? lk_b : (sel == 2) ? lk_f : (sel == 3) ? lk_c : lk_g;
      end
      if (!lkd) begin
        if (sel == 0) ab_a = 1; else if (sel == 1) ab_b = 1; else if (sel == 2) ab_f = 1; else if (sel == 3) ab_c = 1; else ab_g = 1;
        @(posedge clk); #1 ab_a = 0; ab_b = 0; ab_f = 0; ab_c = 0; ab_g = 0;
      end
      h_ok = lkd;
      @(posedge clk); #1 clr_all = 1;
      @(posedge clk); #1 clr_all = 0; halt = 0;
      arm_fa = 0; arm_fb = 0; arm_ga = 0; arm_gb = 0; arm_s = 0;
      repeat (2) @(posedge clk);
    end
  endtask

  initial begin
    seed_a = SEED * 7919 + 13; seed_b = SEED * 104729 + 71;
    word_a = {$random(seed_a), $random(seed_a)}; word_b = {$random(seed_b), $random(seed_b)};
    word_c = {$random(seed_b), $random(seed_a)};
    word_a[N-1] = 1'b0; word_b[N-1] = 1'b0; word_c[N-1] = 1'b0;
    expect_w = (MODE == 0) ? (word_a ^ word_b ^ word_c) : (word_a + word_b + word_c);
    cfg_tto = (MODE == 0) ? 8'h3C : 8'h96;
    cfg_ttn = (MODE == 0) ? 8'h00 : 8'hE8;
    repeat (4) @(posedge clk);
    #1 rst = 0;
    #1 cfg_we = 1; @(posedge clk); #1 cfg_we = 0;
    t_first = cyc;
    header(0); if (!h_ok) errs = errs + 1;
    header(1); if (!h_ok) errs = errs + 1;
    header(2); if (!h_ok) errs = errs + 1;
    header(3); if (!h_ok) errs = errs + 1;
    header(4); if (!h_ok) errs = errs + 1;
    t_locked = cyc;
    if (errs) begin
      $display("RESULT muttouch mode=%0d stall=%0d : SETUP FAILED", MODE, STALL); $finish;
    end
    #1 start = 1; @(posedge clk); #1 start = 0;
    n = 0; while (!dn_s && n < 2000) begin @(posedge clk); n = n + 1; end
    t_done = cyc;
    repeat (60) @(posedge clk);
    if (!dn_s)               errs = errs + 1;
    if (word_s !== expect_w) errs = errs + 1;
    if (|leak)               errs = errs + 1;
    $display("RESULT muttouch mode=%0d stall=%0d : %s  setup=%0d cyc  data=%0d cyc  sink=%h expect=%h leaked_cells=%0d",
             MODE, STALL, errs == 0 ? "PASS" : "FAIL", t_locked - t_first, t_done - t_locked,
             word_s, expect_w, $countones(leak));
    $finish;
  end
  initial begin #2000000; $display("RESULT muttouch TIMEOUT"); $finish; end
endmodule
