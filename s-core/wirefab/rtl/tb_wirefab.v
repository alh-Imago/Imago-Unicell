// tb_wirefab.v - a hex grid of wf_cell with two sources A,B, a compute cell F and a sink S.
// The LOADER (the initial block at the bottom) is the partial scheduler: it launches one
// request header at a time, waits for the lock and for the wave marks to clear, then
// starts the data once every path of the circuit is locked.
//   MODE 0: S = A xor B        MODE 1: S = A + B (serial adder, carry in the cell state)
//   SERIAL 1: headers launched one at a time   SERIAL 0: all launched together
//   STALL 1: the sink accepts only every other clock (backpressure)
`timescale 1ns/1ps
`include "wf_ports.vh"
module tb;
  parameter W = 12, H = 8, IDW = 4, TW = 5, N = 33, MODE = 0, SERIAL = 1, STALL = 0, TTL = 12, SEED = 1;
  localparam NC = W * H;
  localparam AQ = 1, AR = 2, BQ = 1, BR = 5, FQ = 6, FR = 3, SQ = 10, SR = 3;

  reg clk = 0, rst = 1;
  always #5 clk = ~clk;

  wire [NC-1:0]       leak;

  reg go_a = 0, go_b = 0, go_f = 0, start = 0, cfg_we = 0, ab_a = 0, ab_b = 0, ab_f = 0;
  reg [N-1:0] word_a, word_b;
  reg [7:0] cfg_tto, cfg_ttn;
  wire lk_a, fl_a, dn_a, lk_b, fl_b, dn_b, lk_f, fl_f, hdr_s, dn_s;
  wire [N-1:0] word_s;

  genvar q, r, f;
  generate
  for (r = 0; r < H; r = r + 1) begin: gr
    for (q = 0; q < W; q = q + 1) begin: gq
      localparam C = r * W + q;
      wire [5:0] o_wv, o_bt, o_cv, o_dv, o_dd, o_dt, o_rdy;
      wire [5:0] i_wv, i_bt, i_cv, i_dv, i_dd, i_dt, i_rdy;
      wire [6*IDW-1:0] o_wid, o_cid, i_wid, i_cid;
      wire [6*TW-1:0]  o_wttl, i_wttl;
      for (f = 0; f < 6; f = f + 1) begin: gf
        localparam integer DQ = (f==0) ? 1 : (f==1) ? 1 : (f==2) ? 0 : (f==3) ? -1 : (f==4) ? -1 : 0;
        localparam integer DR = (f==0) ? 0 : (f==1) ? -1 : (f==2) ? -1 : (f==3) ? 0 : (f==4) ? 1 : 1;
        localparam integer NQ = q + DQ, NR = r + DR, OF = (f + 3) % 6;
        if (NQ >= 0 && NQ < W && NR >= 0 && NR < H) begin: nb
          assign i_wv[f]  = gr[NR].gq[NQ].o_wv[OF];   assign i_bt[f]  = gr[NR].gq[NQ].o_bt[OF];
          assign i_cv[f]  = gr[NR].gq[NQ].o_cv[OF];   assign i_dv[f]  = gr[NR].gq[NQ].o_dv[OF];
          assign i_dd[f]  = gr[NR].gq[NQ].o_dd[OF];   assign i_dt[f]  = gr[NR].gq[NQ].o_dt[OF];
          assign i_rdy[f] = gr[NR].gq[NQ].o_rdy[OF];
          assign i_wid[f*IDW +: IDW]  = gr[NR].gq[NQ].o_wid[OF*IDW +: IDW];
          assign i_cid[f*IDW +: IDW]  = gr[NR].gq[NQ].o_cid[OF*IDW +: IDW];
          assign i_wttl[f*TW +: TW]   = gr[NR].gq[NQ].o_wttl[OF*TW +: TW];
        end else begin: nn
          assign i_wv[f] = 1'b0; assign i_bt[f] = 1'b0; assign i_cv[f] = 1'b0;
          assign i_dv[f] = 1'b0; assign i_dd[f] = 1'b0; assign i_dt[f] = 1'b0; assign i_rdy[f] = 1'b0;
          assign i_wid[f*IDW +: IDW] = {IDW{1'b0}};
          assign i_cid[f*IDW +: IDW] = {IDW{1'b0}};
          assign i_wttl[f*TW +: TW]  = {TW{1'b0}};
        end
      end
`define CONN \
        .clk(clk), .rst(rst), \
        .wv_i(i_wv), .wid_i(i_wid), .wttl_i(i_wttl), .bt_i(i_bt), \
        .cv_i(i_cv), .cid_i(i_cid), \
        .dv_i(i_dv), .dd_i(i_dd), .dt_i(i_dt), .rdy_i(i_rdy), \
        .wv_o(o_wv), .wid_o(o_wid), .wttl_o(o_wttl), .bt_o(o_bt), \
        .cv_o(o_cv), .cid_o(o_cid), \
        .dv_o(o_dv), .dd_o(o_dd), .dt_o(o_dt), .rdy_o(o_rdy)
      if (q == AQ && r == AR) begin: na
        wf_src #(.IDW(IDW), .TW(TW), .ID(1), .N(N)) u (`CONN, .go(go_a), .start(start), .abort(ab_a), .ttl(TTL[TW-1:0]),
                 .word(word_a), .locked(lk_a), .failed(fl_a), .done(dn_a));
        assign leak[C] = 1'b0;
      end else if (q == BQ && r == BR) begin: nbn
        wf_src #(.IDW(IDW), .TW(TW), .ID(2), .N(N)) u (`CONN, .go(go_b), .start(start), .abort(ab_b), .ttl(TTL[TW-1:0]),
                 .word(word_b), .locked(lk_b), .failed(fl_b), .done(dn_b));
        assign leak[C] = 1'b0;
      end else if (q == FQ && r == FR) begin: nf
        wf_func #(.IDW(IDW), .TW(TW), .IA(1), .IB(2), .IO(3), .PA(3), .PB(4)) u (`CONN, .go(go_f), .abort(ab_f),
                 .ttl(TTL[TW-1:0]), .cfg_we(cfg_we), .cfg_tto(cfg_tto), .cfg_ttn(cfg_ttn), .locked(lk_f), .failed(fl_f));
        assign leak[C] = 1'b0;
      end else if (q == SQ && r == SR) begin: ns
        wf_sink #(.IDW(IDW), .TW(TW), .ID(3), .PF(3), .N(N), .STALL(STALL)) u (`CONN,
                 .word(word_s), .hdr(hdr_s), .done(dn_s));
        assign leak[C] = 1'b0;
      end else begin: wc
        wf_cell #(.IDW(IDW), .TW(TW)) u (`CONN);
        assign leak[C] = u.mk_v | u.lk | u.m_v | u.s_v;
      end
    end
  end
  endgenerate

  // ---------------- the loader ----------------
  integer cyc = 0, t_first = 0, t_locked = 0, t_done = 0, errs = 0, wait_n;
  always @(posedge clk) cyc <= cyc + 1;
  reg [N-1:0] expect_w;
  integer seed_a, seed_b;
  task pulse_go_a; begin go_a = 1; @(posedge clk); #1 go_a = 0; end endtask
  task pulse_go_b; begin go_b = 1; @(posedge clk); #1 go_b = 0; end endtask
  task pulse_go_f; begin go_f = 1; @(posedge clk); #1 go_f = 0; end endtask
  localparam LIM = 2 * TTL + 16;        // the loader's header time-out (one shared timer)
  task wait_locks(input wa, input wb, input wf);   // wait until the requested headers lock or time out
    begin
      wait_n = 0;
      while (((wa && !lk_a && !fl_a) || (wb && !lk_b && !fl_b) || (wf && !lk_f && !fl_f)) && wait_n < LIM) begin
        @(posedge clk); wait_n = wait_n + 1;
      end
      if (wa && !lk_a && !fl_a) begin ab_a = 1; @(posedge clk); #1 ab_a = 0; end
      if (wb && !lk_b && !fl_b) begin ab_b = 1; @(posedge clk); #1 ab_b = 0; end
      if (wf && !lk_f && !fl_f) begin ab_f = 1; @(posedge clk); #1 ab_f = 0; end
      repeat (2) @(posedge clk);
    end
  endtask

  initial begin
    seed_a = SEED * 7919 + 13; seed_b = SEED * 104729 + 71;
    word_a = {$random(seed_a), $random(seed_a)}; word_b = {$random(seed_b), $random(seed_b)};
    word_a[N-1] = 1'b0; word_b[N-1] = 1'b0;          // pad bit so the sum keeps its carry
    expect_w = (MODE == 0) ? (word_a ^ word_b) : (word_a + word_b);
    cfg_tto = (MODE == 0) ? 8'h3C : 8'h96;           // xor : sum
    cfg_ttn = (MODE == 0) ? 8'h00 : 8'hE8;           // -   : carry (majority)
    repeat (4) @(posedge clk);
    #1 rst = 0;
    #1 cfg_we = 1; @(posedge clk); #1 cfg_we = 0;
    t_first = cyc;
    if (SERIAL) begin
      pulse_go_a; wait_locks(1, 0, 0);
      repeat (TTL + 6) @(posedge clk);               // let the clear flood remove A's marks
      pulse_go_b; wait_locks(0, 1, 0);
      repeat (TTL + 6) @(posedge clk);
      pulse_go_f; wait_locks(0, 0, 1);
    end else begin
      go_a = 1; go_b = 1; go_f = 1; @(posedge clk); #1 go_a = 0; go_b = 0; go_f = 0;
      wait_locks(1, 1, 1);
    end
    t_locked = cyc;
    if (!(lk_a && lk_b && lk_f)) begin
      $display("RESULT mode=%0d serial=%0d stall=%0d : SETUP FAILED (locked a=%b b=%b f=%b, failed a=%b b=%b f=%b)",
               MODE, SERIAL, STALL, lk_a, lk_b, lk_f, fl_a, fl_b, fl_f);
      $finish;
    end
    repeat (TTL + 6) @(posedge clk);                  // marks cleared before data
    #1 start = 1; @(posedge clk); #1 start = 0;
    wait_n = 0; while (!dn_s && wait_n < 2000) begin @(posedge clk); wait_n = wait_n + 1; end
    t_done = cyc;
    repeat (60) @(posedge clk);                       // let tails and clears settle
    if (!dn_s)                errs = errs + 1;
    if (word_s !== expect_w)  errs = errs + 1;
    if (|leak)                errs = errs + 1;
    $display("RESULT mode=%0d serial=%0d stall=%0d : %s  setup=%0d cyc  data=%0d cyc  sink=%h expect=%h leaked_cells=%0d",
             MODE, SERIAL, STALL, errs == 0 ? "PASS" : "FAIL", t_locked - t_first, t_done - t_locked,
             word_s, expect_w, $countones(leak));
    $finish;
  end
  initial begin #2000000; $display("RESULT TIMEOUT"); $finish; end
endmodule
