// tb_cross2_v1.v - forced crossing in one wf_cell2_v1 (ledger #1953): centre cell with four neighbours on faces 3, 0 (path 1: west to east)
// and faces 4, 1 (path 2). Nothing else exists, so both paths must go through the centre cell, the second one on the other layer.
`timescale 1ns/1ps
`include "wf_ports_v2.vh"
module tb;
  parameter N = 24;
  reg clk = 0, rst = 1; always #5 clk = ~clk;
  reg halt = 0, clr_all = 0, go1 = 0, go2 = 0, st1 = 0, st2 = 0, arm1 = 0, arm2 = 0, ab = 0;
  reg [N-1:0] w1 = 24'hA5C3F1, w2 = 24'h0F1E2D;
  wire [5:0] c_wv_o, c_bt_o, c_dv_o, c_dd_o, c_dt_o, c_rdy_o, c_wv_i, c_bt_i, c_dv_i, c_dd_i, c_dt_i, c_rdy_i;
  wire leak; wire [5:0] up;
  // node buses (bit g used only)
  wire [5:0] s1_wv, s1_bt, s1_dv, s1_dd, s1_dt, s1_rdy, s2_wv, s2_bt, s2_dv, s2_dd, s2_dt, s2_rdy;
  wire [5:0] k1_wv, k1_bt, k1_dv, k1_dd, k1_dt, k1_rdy, k2_wv, k2_bt, k2_dv, k2_dd, k2_dt, k2_rdy;
  wire l1, f1, d1, l2, f2, d2, h1, h2, dd1, dd2; wire [N-1:0] r1, r2;
  // centre faces: 3 -> src1 (its face 0), 0 -> sink1 (its face 3), 4 -> src2 (its face 1), 1 -> sink2 (its face 4)
  assign c_wv_i = (s1_wv[0] ? 6'b001000 : 6'd0) | (s2_wv[1] ? 6'b010000 : 6'd0);
  assign c_bt_i = (s1_bt[0] ? 6'b001000 : 6'd0) | (s2_bt[1] ? 6'b010000 : 6'd0) | (k1_bt[3] ? 6'b000001 : 6'd0) | (k2_bt[4] ? 6'b000010 : 6'd0);
  assign c_dv_i = (s1_dv[0] ? 6'b001000 : 6'd0) | (s2_dv[1] ? 6'b010000 : 6'd0);
  assign c_dd_i = (s1_dd[0] ? 6'b001000 : 6'd0) | (s2_dd[1] ? 6'b010000 : 6'd0);
  assign c_dt_i = (s1_dt[0] ? 6'b001000 : 6'd0) | (s2_dt[1] ? 6'b010000 : 6'd0);
  assign c_rdy_i = (k1_rdy[3] ? 6'b000001 : 6'd0) | (k2_rdy[4] ? 6'b000010 : 6'd0);
  wf_cell2_v1 C (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i(c_wv_i), .bt_i(c_bt_i), .dv_i(c_dv_i), .dd_i(c_dd_i), .dt_i(c_dt_i), .rdy_i(c_rdy_i),
     .wv_o(c_wv_o), .bt_o(c_bt_o), .dv_o(c_dv_o), .dd_o(c_dd_o), .dt_o(c_dt_o), .rdy_o(c_rdy_o), .leak(leak), .usedp(up));
  // sources: src1 sees the centre on its face 0, src2 on its face 1
  wf_src_v2 #(.N(N)) S1 (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i(6'd0), .bt_i({5'b0, c_bt_o[3]}), .dv_i(6'd0), .dd_i(6'd0), .dt_i(6'd0), .rdy_i({5'b0, c_rdy_o[3]}),
     .wv_o(s1_wv), .bt_o(s1_bt), .dv_o(s1_dv), .dd_o(s1_dd), .dt_o(s1_dt), .rdy_o(s1_rdy), .go(go1), .start(st1), .abort(ab), .word(w1), .locked(l1), .failed(f1), .done(d1));
  wf_src_v2 #(.N(N)) S2 (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i(6'd0), .bt_i({4'b0, c_bt_o[4], 1'b0}), .dv_i(6'd0), .dd_i(6'd0), .dt_i(6'd0), .rdy_i({4'b0, c_rdy_o[4], 1'b0}),
     .wv_o(s2_wv), .bt_o(s2_bt), .dv_o(s2_dv), .dd_o(s2_dd), .dt_o(s2_dt), .rdy_o(s2_rdy), .go(go2), .start(st2), .abort(ab), .word(w2), .locked(l2), .failed(f2), .done(d2));
  // sinks: sink1 sees the centre on its face 3, sink2 on its face 4
  wf_sink_v2 #(.PF(3), .N(N)) K1 (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i({2'b0, c_wv_o[0], 3'b0}), .bt_i(6'd0), .dv_i({2'b0, c_dv_o[0], 3'b0}), .dd_i({2'b0, c_dd_o[0], 3'b0}), .dt_i({2'b0, c_dt_o[0], 3'b0}), .rdy_i(6'd0),
     .wv_o(k1_wv), .bt_o(k1_bt), .dv_o(k1_dv), .dd_o(k1_dd), .dt_o(k1_dt), .rdy_o(k1_rdy), .arm(arm1), .hdr(h1), .word(r1), .done(dd1));
  wf_sink_v2 #(.PF(4), .N(N)) K2 (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i({1'b0, c_wv_o[1], 4'b0}), .bt_i(6'd0), .dv_i({1'b0, c_dv_o[1], 4'b0}), .dd_i({1'b0, c_dd_o[1], 4'b0}), .dt_i({1'b0, c_dt_o[1], 4'b0}), .rdy_i(6'd0),
     .wv_o(k2_wv), .bt_o(k2_bt), .dv_o(k2_dv), .dd_o(k2_dd), .dt_o(k2_dt), .rdy_o(k2_rdy), .arm(arm2), .hdr(h2), .word(r2), .done(dd2));
  // data/valid/ready between centre and sinks/sources: the sources' data enter the centre on faces 3 and 4; the sinks read faces 0 and 1
  integer n; reg ok1, ok2, both;
  task header(input integer sel);
    reg got, lkd; begin
      if (sel == 1) arm1 = 1; else arm2 = 1;
      @(posedge clk); #1; if (sel == 1) go1 = 1; else go2 = 1; @(posedge clk); #1 go1 = 0; go2 = 0;
      n = 0; got = 0; while (!got && n < 100) begin @(posedge clk); #1 n = n + 1; got = (sel == 1) ? h1 : h2; end
      halt = 1; n = 0; lkd = 0; while (!lkd && n < 100) begin @(posedge clk); #1 n = n + 1; lkd = (sel == 1) ? l1 : l2; end
      if (sel == 1) ok1 = lkd; else ok2 = lkd;
      @(posedge clk); #1 clr_all = 1; @(posedge clk); #1 clr_all = 0; halt = 0; arm1 = 0; arm2 = 0; repeat (2) @(posedge clk);
    end endtask
  initial begin
    repeat (4) @(posedge clk); #1 rst = 0; repeat (2) @(posedge clk);
    header(1); header(2);
    #1 st1 = 1; st2 = 1; @(posedge clk); #1 st1 = 0; st2 = 0;
    repeat (8) @(posedge clk); both = C.lk0 && C.lk1;   // both layers of the one cell locked at the same time
    n = 0; while (!(dd1 && dd2) && n < 400) begin @(posedge clk); n = n + 1; end
    repeat (20) @(posedge clk);
    $display("RESULT cross2 : %s  locked1=%0d locked2=%0d  sink1=%h(%h) sink2=%h(%h) both_layers_locked=%0d", (ok1 && ok2 && both && r1 === w1 && r2 === w2 && !leak) ? "PASS" : "FAIL", ok1, ok2, r1, w1, r2, w2, both);
    $finish;
  end
  initial begin #200000; $display("RESULT cross2 TIMEOUT"); $finish; end
endmodule
