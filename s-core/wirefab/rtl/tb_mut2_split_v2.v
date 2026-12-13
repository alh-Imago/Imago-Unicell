// tb_mut2_split_v2.v (VIA=1 cells, ledger #1964) - SPLIT LAYOUT (ledger #1963): compute cells (C1=1, no I/O) where (q-r)%3==0, every other cell a wire cell with the source/sink role (IO=1, no core); chain test. Was tb_mut2_grid_v1.v - TWO-BANK cells, 12 ports (ledger #1961); PORT-FORM I/O: the RAM side (word, bit counters, sink store) is in this testbench; cells are wf_mut2_v1. Was tb_mut_grid_v1.v - the chain test (A xor/add B -> F -> S) on a grid in which EVERY cell is a wf_mut_v1 (ledger #1960); the roles are chosen by the loader's pins. Was: tb_grid2_v1.v (ledger #1953). Was: tb_wirefab_v2.v - v2 testbench: hex grid of wf_cell_v2, sources A,B, compute cell F, sink S.
// The LOADER (bottom) is the only thing that starts a header, so two headers can never
// collide. Per header it: arms the destination port, launches the source, waits for the
// destination to answer, raises halt (wave stops), waits for the lock, pulses clr_all.
//   MODE 0: S = A xor B     MODE 1: S = A + B (serial adder)     STALL 1: sink takes every other clock
`timescale 1ns/1ps
`include "wf_ports_v2.vh"
`include "wf_ports12_v1.vh"
module tb;
  parameter LAYERS = 1, W = 12, H = 8, N = 33, MODE = 0, STALL = 0, SEED = 1;
  localparam NC = W * H;
  parameter AQ = 1, AR = 2, BQ = 1, BR = 5, FQ = 6, FR = 3, SQ = 10, SR = 3;

  reg clk = 0, rst = 1;
  always #5 clk = ~clk;

  reg go_a = 0, go_b = 0, go_f = 0, start = 0, cfg_we = 0, ab_a = 0, ab_b = 0, ab_f = 0;
  reg arm_fa = 0, arm_fb = 0, arm_s = 0, halt = 0, clr_all = 0;
  reg [N-1:0] word_a, word_b;
  reg [7:0] cfg_tto, cfg_ttn;
  wire lk_a, fl_a, dn_a, lk_b, fl_b, dn_b, lk_f, fl_f, got_fa, got_fb, hdr_s, dn_s;
  reg [N-1:0] word_s;
  wire [NC-1:0] leak;

  // ---- the RAM side: one bit at a time through the cell ports ----
  reg [15:0] ia = 0, ib = 0, cs = 0; reg tog = 0; wire sadv_a, sadv_b, k_vld_s, k_bit_s, k_tail_s;
  wire kready = STALL ? tog : 1'b1;
  always @(posedge clk) begin
    tog <= ~tog;
    if (go_a) ia <= 0; else if (sadv_a) ia <= ia + 1;
    if (go_b) ib <= 0; else if (sadv_b) ib <= ib + 1;
    if (rst) begin cs <= 0; word_s <= 0; end
    else if (k_vld_s) begin word_s[cs] <= k_bit_s; cs <= cs + 1; end
  end
  genvar q, r, f;
  generate
  for (r = 0; r < H; r = r + 1) begin: gr
    for (q = 0; q < W; q = q + 1) begin: gq
      localparam C = r * W + q;
      wire [11:0] o_wv, o_bt, o_dv, o_dd, o_dt, o_rdy;
      wire [11:0] i_wv, i_bt, i_dv, i_dd, i_dt, i_rdy;
      for (f = 0; f < 12; f = f + 1) begin: gf
        localparam integer ff = f % 6, bb = f / 6;
        localparam integer DQ = (ff==0) ? 1 : (ff==1) ? 1 : (ff==2) ? 0 : (ff==3) ? -1 : (ff==4) ? -1 : 0;
        localparam integer DR = (ff==0) ? 0 : (ff==1) ? -1 : (ff==2) ? -1 : (ff==3) ? 0 : (ff==4) ? 1 : 1;
        localparam integer NQ = q + DQ, NR = r + DR, OF = (ff + 3) % 6 + 6 * bb;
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
      localparam isA = (q == AQ && r == AR), isB = (q == BQ && r == BR), isF = (q == FQ && r == FR), isS = (q == SQ && r == SR);
      wire ga, gb, ckl, cfl, kh, kd, sd, lk_x, fl_x, sadv, kv, kb, kt;
      localparam isC = (((q - r) % 3) + 3) % 3 == 0;
      wf_mut2_v4 #(.C1(isC), .C2(0), .IO(!isC)) u (`CONN2, .go_c2(1'b0), .abort_c2(1'b0), .arm_a2(1'b0), .arm_b2(1'b0), .cfg_we2(1'b0), .cfg_tto2(8'h00), .cfg_ttn2(8'h00), .got_a2(), .got_b2(), .c2_locked(), .c2_failed(),
         .go_c(isF ? go_f : 1'b0), .abort_c(isF ? ab_f : 1'b0), .arm_a(isF ? arm_fa : 1'b0), .arm_b(isF ? arm_fb : 1'b0), .cfg_we(cfg_we), .cfg_tto(cfg_tto), .cfg_ttn(cfg_ttn),
         .got_a(ga), .got_b(gb), .c_locked(ckl), .c_failed(cfl),
         .go_s(isA ? go_a : isB ? go_b : 1'b0), .start(start), .abort_s(isA ? ab_a : isB ? ab_b : 1'b0),
         .s_bit(isA ? (ia < N ? word_a[ia] : 1'b0) : (ib < N ? word_b[ib] : 1'b0)), .s_tail(isA ? (ia == N-1) : (ib == N-1)), .s_adv(sadv),
         .s_locked(lk_x), .s_failed(fl_x), .s_done(sd), .arm_k(isS ? arm_s : 1'b0), .k_hdr(kh), .k_ready(kready), .k_vld(kv), .k_bit(kb), .k_tail(kt), .k_done(kd), .leak(leak[C]));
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

  // One header: sel 0 = A -> F.a, 1 = B -> F.b, 2 = F -> S
  task header(input integer sel);
    reg got, lkd;
    begin
      h_ok = 0;
      if (sel == 0) arm_fa = 1; else if (sel == 1) arm_fb = 1; else arm_s = 1;
      @(posedge clk); #1;
      if (sel == 0) go_a = 1; else if (sel == 1) go_b = 1; else go_f = 1;
      @(posedge clk); #1; go_a = 0; go_b = 0; go_f = 0;
      n = 0; got = 0;
      while (!got && n < LIM) begin
        @(posedge clk); #1 n = n + 1;
        got = (sel == 0) ? got_fa : (sel == 1) ? got_fb : hdr_s;
      end
      halt = 1;                               // the wave stops where it is
      n = 0; lkd = 0;
      while (!lkd && n < LIM) begin
        @(posedge clk); #1 n = n + 1;
        lkd = (sel == 0) ? lk_a : (sel == 1) ? lk_b : lk_f;
      end
      if (!lkd) begin
        if (sel == 0) ab_a = 1; else if (sel == 1) ab_b = 1; else ab_f = 1;
        @(posedge clk); #1 ab_a = 0; ab_b = 0; ab_f = 0;
      end
      h_ok = lkd;
      @(posedge clk); #1 clr_all = 1;        // every wave mark removed in one clock
      @(posedge clk); #1 clr_all = 0; halt = 0;
      arm_fa = 0; arm_fb = 0; arm_s = 0;
      repeat (2) @(posedge clk);
    end
  endtask

  initial begin
    seed_a = SEED * 7919 + 13; seed_b = SEED * 104729 + 71;
    word_a = {$random(seed_a), $random(seed_a)}; word_b = {$random(seed_b), $random(seed_b)};
    word_a[N-1] = 1'b0; word_b[N-1] = 1'b0;
    expect_w = (MODE == 0) ? (word_a ^ word_b) : (word_a + word_b);
    cfg_tto = (MODE == 0) ? 8'h3C : 8'h96;
    cfg_ttn = (MODE == 0) ? 8'h00 : 8'hE8;
    repeat (4) @(posedge clk);
    #1 rst = 0;
    #1 cfg_we = 1; @(posedge clk); #1 cfg_we = 0;
    t_first = cyc;
    header(0); if (!h_ok) errs = errs + 1;
    header(1); if (!h_ok) errs = errs + 1;
    header(2); if (!h_ok) errs = errs + 1;
    t_locked = cyc;
    if (errs) begin
      $display("RESULT mut2split2 mode=%0d stall=%0d : SETUP FAILED", MODE, STALL); $finish;
    end
    #1 start = 1; @(posedge clk); #1 start = 0;
    n = 0; while (!dn_s && n < 2000) begin @(posedge clk); n = n + 1; end
    t_done = cyc;
    repeat (60) @(posedge clk);
    if (!dn_s)               errs = errs + 1;
    if (word_s !== expect_w) errs = errs + 1;
    if (|leak)               errs = errs + 1;
    $display("RESULT mut2split2 mode=%0d stall=%0d : %s  setup=%0d cyc  data=%0d cyc  sink=%h expect=%h leaked_cells=%0d",
             MODE, STALL, errs == 0 ? "PASS" : "FAIL", t_locked - t_first, t_done - t_locked,
             word_s, expect_w, $countones(leak));
    $finish;
  end
  initial begin #2000000; $display("RESULT mut2split2 TIMEOUT"); $finish; end
endmodule
