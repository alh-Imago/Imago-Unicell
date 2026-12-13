// tb_work1_v1.v - a wf_work_v1 in the middle of five neighbours (ledger #1959): F takes a on face 3 and b on face 4 and sends its result out of face 0
// (three faces for the compute); a SECOND path src3 -> sink3 can only go through the same cell, using faces 1 and 5 (two of the three left over).
// ORDER 0 = the through path is set up first, ORDER 1 = the compute headers first. Everything streams together; both sinks are checked.
`timescale 1ns/1ps
`include "wf_ports_v2.vh"
module tb;
  parameter LAYERS = 1, ORDER = 0, N = 24;
  reg clk = 0, rst = 1; always #5 clk = ~clk;
  reg halt = 0, clr_all = 0, start = 0, ab = 0, go_f = 0, go1 = 0, go2 = 0, go3 = 0, arm_a = 0, arm_b = 0, arm_k1 = 0, arm_k2 = 0, cfg_we = 0;
  reg [7:0] cfg_tto = 8'h3C, cfg_ttn = 8'h00;
  reg [N-1:0] w1 = 24'h5A3C69, w2 = 24'h0F71C2, w3 = 24'hC3A5E1;
  wire [5:0] c_wv_o, c_bt_o, c_dv_o, c_dd_o, c_dt_o, c_rdy_o;
  wire [5:0] n1_wv, n1_bt, n1_dv, n1_dd, n1_dt, n1_rdy, n2_wv, n2_bt, n2_dv, n2_dd, n2_dt, n2_rdy, n3_wv, n3_bt, n3_dv, n3_dd, n3_dt, n3_rdy;
  wire [5:0] k1_wv, k1_bt, k1_dv, k1_dd, k1_dt, k1_rdy, k2_wv, k2_bt, k2_dv, k2_dd, k2_dt, k2_rdy;
  wire got_a, got_b, lk_f, fl_f, leak, l1, l2, l3, f1, f2, f3, d1, d2, d3, h_k1, h_k2, dn1, dn2; wire [N-1:0] r1, r2;
  // centre input bit per face: 0 = sinkF (its face 3), 1 = src3 (its face 4), 2 = none, 3 = src1 (its face 0), 4 = src2 (its face 1), 5 = sink3 (its face 2)
  `define CIN(x) {k2_``x[2], n2_``x[1], n1_``x[0], 1'b0, n3_``x[4], k1_``x[3]}
  wf_work_v1 #(.LAYERS(LAYERS)) C (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all),
     .wv_i(`CIN(wv)), .bt_i(`CIN(bt)), .dv_i(`CIN(dv)), .dd_i(`CIN(dd)), .dt_i(`CIN(dt)), .rdy_i(`CIN(rdy)),
     .wv_o(c_wv_o), .bt_o(c_bt_o), .dv_o(c_dv_o), .dd_o(c_dd_o), .dt_o(c_dt_o), .rdy_o(c_rdy_o),
     .go(go_f), .abort(ab), .arm_a(arm_a), .arm_b(arm_b), .cfg_we(cfg_we), .cfg_tto(cfg_tto), .cfg_ttn(cfg_ttn), .got_a(got_a), .got_b(got_b), .locked(lk_f), .failed(fl_f), .leak(leak));
  `define NIN(x, f) {5'b0, c_``x``_o[f]}
  wf_src_v2 #(.N(N)) S1 (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i({5'b0, c_wv_o[3]}), .bt_i({5'b0, c_bt_o[3]}), .dv_i({5'b0, c_dv_o[3]}), .dd_i({5'b0, c_dd_o[3]}), .dt_i({5'b0, c_dt_o[3]}), .rdy_i({5'b0, c_rdy_o[3]}),
     .wv_o(n1_wv), .bt_o(n1_bt), .dv_o(n1_dv), .dd_o(n1_dd), .dt_o(n1_dt), .rdy_o(n1_rdy), .go(go1), .start(start), .abort(ab), .word(w1), .locked(l1), .failed(f1), .done(d1));
  wf_src_v2 #(.N(N)) S2 (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i({4'b0, c_wv_o[4], 1'b0}), .bt_i({4'b0, c_bt_o[4], 1'b0}), .dv_i({4'b0, c_dv_o[4], 1'b0}), .dd_i({4'b0, c_dd_o[4], 1'b0}), .dt_i({4'b0, c_dt_o[4], 1'b0}), .rdy_i({4'b0, c_rdy_o[4], 1'b0}),
     .wv_o(n2_wv), .bt_o(n2_bt), .dv_o(n2_dv), .dd_o(n2_dd), .dt_o(n2_dt), .rdy_o(n2_rdy), .go(go2), .start(start), .abort(ab), .word(w2), .locked(l2), .failed(f2), .done(d2));
  wf_src_v2 #(.N(N)) S3 (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i({1'b0, c_wv_o[1], 4'b0}), .bt_i({1'b0, c_bt_o[1], 4'b0}), .dv_i({1'b0, c_dv_o[1], 4'b0}), .dd_i({1'b0, c_dd_o[1], 4'b0}), .dt_i({1'b0, c_dt_o[1], 4'b0}), .rdy_i({1'b0, c_rdy_o[1], 4'b0}),
     .wv_o(n3_wv), .bt_o(n3_bt), .dv_o(n3_dv), .dd_o(n3_dd), .dt_o(n3_dt), .rdy_o(n3_rdy), .go(go3), .start(start), .abort(ab), .word(w3), .locked(l3), .failed(f3), .done(d3));
  wf_sink_v2 #(.PF(3), .N(N)) K1 (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i({2'b0, c_wv_o[0], 3'b0}), .bt_i({2'b0, c_bt_o[0], 3'b0}), .dv_i({2'b0, c_dv_o[0], 3'b0}), .dd_i({2'b0, c_dd_o[0], 3'b0}), .dt_i({2'b0, c_dt_o[0], 3'b0}), .rdy_i({2'b0, c_rdy_o[0], 3'b0}),
     .wv_o(k1_wv), .bt_o(k1_bt), .dv_o(k1_dv), .dd_o(k1_dd), .dt_o(k1_dt), .rdy_o(k1_rdy), .arm(arm_k1), .hdr(h_k1), .word(r1), .done(dn1));
  wf_sink_v2 #(.PF(2), .N(N)) K2 (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i({3'b0, c_wv_o[5], 2'b0}), .bt_i({3'b0, c_bt_o[5], 2'b0}), .dv_i({3'b0, c_dv_o[5], 2'b0}), .dd_i({3'b0, c_dd_o[5], 2'b0}), .dt_i({3'b0, c_dt_o[5], 2'b0}), .rdy_i({3'b0, c_rdy_o[5], 2'b0}),
     .wv_o(k2_wv), .bt_o(k2_bt), .dv_o(k2_dv), .dd_o(k2_dd), .dt_o(k2_dt), .rdy_o(k2_rdy), .arm(arm_k2), .hdr(h_k2), .word(r2), .done(dn2));
  integer n, errs = 0, h_ok;
  // sel: 0 src1 -> F.a, 1 src2 -> F.b, 2 F -> sink1, 3 src3 -> sink2 (through the cell)
  task header(input integer sel);
    reg got, lkd; begin
      h_ok = 0;
      case (sel) 0: arm_a = 1; 1: arm_b = 1; 2: arm_k1 = 1; default: arm_k2 = 1; endcase
      @(posedge clk); #1; case (sel) 0: go1 = 1; 1: go2 = 1; 2: go_f = 1; default: go3 = 1; endcase
      @(posedge clk); #1 go1 = 0; go2 = 0; go_f = 0; go3 = 0;
      n = 0; got = 0; while (!got && n < 200) begin @(posedge clk); #1 n = n + 1; got = (sel == 0) ? got_a : (sel == 1) ? got_b : (sel == 2) ? h_k1 : h_k2; end
      halt = 1; n = 0; lkd = 0; while (!lkd && n < 200) begin @(posedge clk); #1 n = n + 1; lkd = (sel == 0) ? l1 : (sel == 1) ? l2 : (sel == 2) ? lk_f : l3; end
      h_ok = lkd; @(posedge clk); #1 clr_all = 1; @(posedge clk); #1 clr_all = 0; halt = 0; arm_a = 0; arm_b = 0; arm_k1 = 0; arm_k2 = 0; repeat (2) @(posedge clk);
    end endtask
  integer i, seq0, seq1, seq2, seq3;
  initial begin
    repeat (4) @(posedge clk); #1 rst = 0; #1 cfg_we = 1; @(posedge clk); #1 cfg_we = 0;
    if (ORDER == 0) begin header(3); if (!h_ok) errs = errs + 1; header(0); if (!h_ok) errs = errs + 1; header(1); if (!h_ok) errs = errs + 1; header(2); if (!h_ok) errs = errs + 1; end
    else            begin header(0); if (!h_ok) errs = errs + 1; header(1); if (!h_ok) errs = errs + 1; header(2); if (!h_ok) errs = errs + 1; header(3); if (!h_ok) errs = errs + 1; end
    if (errs) begin $display("RESULT work1 layers=%0d order=%0d : SETUP FAILED (%0d headers did not lock)", LAYERS, ORDER, errs); $finish; end
    #1 start = 1; @(posedge clk); #1 start = 0;
    n = 0; while (!(dn1 && dn2) && n < 2000) begin @(posedge clk); n = n + 1; end
    repeat (60) @(posedge clk);
    $display("RESULT work1 layers=%0d order=%0d : %s  sinkF=%h expect=%h  sink3=%h expect=%h  leak=%b", LAYERS, ORDER,
             (dn1 && dn2 && r1 === (w1 ^ w2) && r2 === w3 && !leak) ? "PASS" : "FAIL", r1, w1 ^ w2, r2, w3, leak);
    $finish;
  end
  initial begin #3000000; $display("RESULT work1 layers=%0d order=%0d TIMEOUT", LAYERS, ORDER); $finish; end
endmodule
