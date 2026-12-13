// tb_mut2_via_v1.v - ONE wf_mut2_v4 (ledger #1964): a source reached only on face 3 of BANK A and a sink reached only on face 0 of BANK B. The only way to connect them
// is through the cell's VERTICAL link (VIA=1): in on bank A, across to bank B, out on bank B. With VIA=0 the header cannot lock (expected FAIL, shows the test is real).
`timescale 1ns/1ps
`include "wf_ports_v2.vh"
`include "wf_ports12_v1.vh"
module tb;
  parameter VIA = 1, N = 24;
  reg clk = 0, rst = 1; always #5 clk = ~clk;
  reg halt = 0, clr_all = 0, start = 0, ab = 0, go3 = 0, arm_k3 = 0;
  reg [N-1:0] w3 = 24'hC3A5E1;
  wire [11:0] c_wv_o, c_bt_o, c_dv_o, c_dd_o, c_dt_o, c_rdy_o;
  wire [5:0] s3_wv, s3_bt, s3_dv, s3_dd, s3_dt, s3_rdy;
  wire [5:0] k3_wv, k3_bt, k3_dv, k3_dd, k3_dt, k3_rdy;
  wire leak, l3, f3, d3, h_k3, dn3; wire [N-1:0] r3;
  wire s_adv_c, s_lk_c, s_fl_c, s_dn_c, k_h_c, k_dn_c, k_vld_c, k_bit_c, k_tail_c, g1, g2, g3, g4, g5, g6;
  wf_mut2_v4 #(.VIA(VIA)) C (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all),
     .wv_i({1'b0, 1'b0, 1'b0, 1'b0, 1'b0, k3_wv[0], 1'b0, 1'b0, s3_wv[0], 1'b0, 1'b0, 1'b0}), .bt_i({1'b0, 1'b0, 1'b0, 1'b0, 1'b0, k3_bt[0], 1'b0, 1'b0, s3_bt[0], 1'b0, 1'b0, 1'b0}), .dv_i({1'b0, 1'b0, 1'b0, 1'b0, 1'b0, k3_dv[0], 1'b0, 1'b0, s3_dv[0], 1'b0, 1'b0, 1'b0}), .dd_i({1'b0, 1'b0, 1'b0, 1'b0, 1'b0, k3_dd[0], 1'b0, 1'b0, s3_dd[0], 1'b0, 1'b0, 1'b0}), .dt_i({1'b0, 1'b0, 1'b0, 1'b0, 1'b0, k3_dt[0], 1'b0, 1'b0, s3_dt[0], 1'b0, 1'b0, 1'b0}), .rdy_i({1'b0, 1'b0, 1'b0, 1'b0, 1'b0, k3_rdy[0], 1'b0, 1'b0, s3_rdy[0], 1'b0, 1'b0, 1'b0}),
     .wv_o(c_wv_o), .bt_o(c_bt_o), .dv_o(c_dv_o), .dd_o(c_dd_o), .dt_o(c_dt_o), .rdy_o(c_rdy_o),
     .go_c(1'b0), .abort_c(1'b0), .arm_a(1'b0), .arm_b(1'b0), .cfg_we(1'b0), .cfg_tto(8'h00), .cfg_ttn(8'h00), .got_a(g1), .got_b(g2), .c_locked(g3), .c_failed(g4),
     .go_c2(1'b0), .abort_c2(1'b0), .arm_a2(1'b0), .arm_b2(1'b0), .cfg_we2(1'b0), .cfg_tto2(8'h00), .cfg_ttn2(8'h00), .got_a2(g5), .got_b2(g6), .c2_locked(), .c2_failed(),
     .go_s(1'b0), .start(1'b0), .abort_s(1'b0), .s_bit(1'b0), .s_tail(1'b0), .s_adv(s_adv_c), .s_locked(s_lk_c), .s_failed(s_fl_c), .s_done(s_dn_c),
     .arm_k(1'b0), .k_hdr(k_h_c), .k_ready(1'b1), .k_vld(k_vld_c), .k_bit(k_bit_c), .k_tail(k_tail_c), .k_done(k_dn_c), .leak(leak));
  wf_src_v3 #(.N(N)) S3 (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i({5'b0, c_wv_o[3]}), .bt_i({5'b0, c_bt_o[3]}), .dv_i({5'b0, c_dv_o[3]}), .dd_i({5'b0, c_dd_o[3]}), .dt_i({5'b0, c_dt_o[3]}), .rdy_i({5'b0, c_rdy_o[3]}), .wv_o(s3_wv), .bt_o(s3_bt), .dv_o(s3_dv), .dd_o(s3_dd), .dt_o(s3_dt), .rdy_o(s3_rdy), .go(go3), .start(start), .abort(ab), .word(w3), .locked(l3), .failed(f3), .done(d3), .used(), .busy());
  wf_sink_v3 #(.N(N)) K3 (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i({5'b0, c_wv_o[6]}), .bt_i({5'b0, c_bt_o[6]}), .dv_i({5'b0, c_dv_o[6]}), .dd_i({5'b0, c_dd_o[6]}), .dt_i({5'b0, c_dt_o[6]}), .rdy_i({5'b0, c_rdy_o[6]}), .wv_o(k3_wv), .bt_o(k3_bt), .dv_o(k3_dv), .dd_o(k3_dd), .dt_o(k3_dt), .rdy_o(k3_rdy), .arm(arm_k3), .hdr(h_k3), .word(r3), .done(dn3), .used(), .busy());
  integer n, got, lkd;
  initial begin
    repeat (4) @(posedge clk); #1 rst = 0;
    arm_k3 = 1; @(posedge clk); #1 go3 = 1; @(posedge clk); #1 go3 = 0;
    n = 0; got = 0; while (!got && n < 200) begin @(posedge clk); #1 n = n + 1; got = h_k3; end
    halt = 1; n = 0; lkd = 0; while (!lkd && n < 200) begin @(posedge clk); #1 n = n + 1; lkd = l3; end
    @(posedge clk); #1 clr_all = 1; @(posedge clk); #1 clr_all = 0; halt = 0; arm_k3 = 0; repeat (2) @(posedge clk);
    if (!lkd) begin $display("RESULT via via=%0d : NO LOCK (sink answered=%0d)", VIA, got); $finish; end
    #1 start = 1; @(posedge clk); #1 start = 0;
    n = 0; while (!dn3 && n < 2000) begin @(posedge clk); n = n + 1; end
    repeat (40) @(posedge clk);
    $display("RESULT via via=%0d : %s  sink=%h expect=%h leak=%b", VIA, (dn3 && r3 === w3 && !leak) ? "PASS" : "FAIL", r3, w3, leak);
    $finish;
  end
  initial begin #1000000; $display("RESULT via via=%0d TIMEOUT", VIA); $finish; end
endmodule
