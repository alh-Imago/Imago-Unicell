// tb_sinkface_v1.v - a source and a sink on two faces of ONE wire cell (ledger #1960): SRCF = the cell's face the source sits on, SINKF = the face the sink sits on,
// ANY = 1 uses wf_sink_v3 (any face), 0 uses wf_sink_v2 whose port face is fixed to the face the sink sees the cell on (PF = (SINKF+3)%6) for the control run
// and to a wrong face (PF = 3 unless that is the right one) when WRONG = 1. The word must arrive intact.
`timescale 1ns/1ps
`include "wf_ports_v2.vh"
module tb;
  parameter SRCF = 3, SINKF = 0, ANY = 1, FIXPF = 3, N = 24;
  localparam G1 = (SRCF + 3) % 6, G2 = (SINKF + 3) % 6;
  reg clk = 0, rst = 1; always #5 clk = ~clk;
  reg halt = 0, clr_all = 0, go = 0, start = 0, ab = 0, arm = 0; reg [N-1:0] w = 24'hA5C3F1;
  wire [5:0] c_wv_o, c_bt_o, c_dv_o, c_dd_o, c_dt_o, c_rdy_o, s_wv, s_bt, s_dv, s_dd, s_dt, s_rdy, k_wv, k_bt, k_dv, k_dd, k_dt, k_rdy;
  wire [5:0] cwv = (s_wv[G1] << SRCF), cbt = (s_bt[G1] << SRCF) | (k_bt[G2] << SINKF), cdv = (s_dv[G1] << SRCF), cdd = (s_dd[G1] << SRCF), cdt = (s_dt[G1] << SRCF), crdy = (k_rdy[G2] << SINKF);
  wire [5:0] a_wv = {5'b0, c_wv_o[SRCF]} << G1, b_wv = {5'b0, c_wv_o[SINKF]} << G2, a_bt = {5'b0, c_bt_o[SRCF]} << G1, b_bt = {5'b0, c_bt_o[SINKF]} << G2, a_dv = {5'b0, c_dv_o[SRCF]} << G1, b_dv = {5'b0, c_dv_o[SINKF]} << G2, a_dd = {5'b0, c_dd_o[SRCF]} << G1, b_dd = {5'b0, c_dd_o[SINKF]} << G2, a_dt = {5'b0, c_dt_o[SRCF]} << G1, b_dt = {5'b0, c_dt_o[SINKF]} << G2, a_rdy = {5'b0, c_rdy_o[SRCF]} << G1, b_rdy = {5'b0, c_rdy_o[SINKF]} << G2;
  wire lk, fl, dn, hk, dk, leak; wire [N-1:0] r; wire [5:0] up1, up2; wire b1, b2;
  wf_cell_v4 C (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i(cwv), .bt_i(cbt), .dv_i(cdv), .dd_i(cdd), .dt_i(cdt), .rdy_i(crdy),
     .wv_o(c_wv_o), .bt_o(c_bt_o), .dv_o(c_dv_o), .dd_o(c_dd_o), .dt_o(c_dt_o), .rdy_o(c_rdy_o), .leak(leak), .mk(), .lkd(), .infq(), .outfq());
  wf_src_v3 #(.N(N)) S (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i(a_wv), .bt_i(a_bt), .dv_i(a_dv), .dd_i(a_dd), .dt_i(a_dt), .rdy_i(a_rdy),
     .wv_o(s_wv), .bt_o(s_bt), .dv_o(s_dv), .dd_o(s_dd), .dt_o(s_dt), .rdy_o(s_rdy), .go(go), .start(start), .abort(ab), .word(w), .locked(lk), .failed(fl), .done(dn), .used(up1), .busy(b1));
  generate if (ANY) begin: any
    wf_sink_v3 #(.N(N)) K (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i(b_wv), .bt_i(b_bt), .dv_i(b_dv), .dd_i(b_dd), .dt_i(b_dt), .rdy_i(b_rdy),
       .wv_o(k_wv), .bt_o(k_bt), .dv_o(k_dv), .dd_o(k_dd), .dt_o(k_dt), .rdy_o(k_rdy), .arm(arm), .hdr(hk), .word(r), .done(dk), .used(up2), .busy(b2));
  end else begin: fix
    wf_sink_v2 #(.PF(FIXPF), .N(N)) K (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i(b_wv), .bt_i(b_bt), .dv_i(b_dv), .dd_i(b_dd), .dt_i(b_dt), .rdy_i(b_rdy),
       .wv_o(k_wv), .bt_o(k_bt), .dv_o(k_dv), .dd_o(k_dd), .dt_o(k_dt), .rdy_o(k_rdy), .arm(arm), .hdr(hk), .word(r), .done(dk));
  end endgenerate
  integer n; reg got, lkd;
  initial begin
    repeat (4) @(posedge clk); #1 rst = 0; arm = 1; @(posedge clk); #1 go = 1; @(posedge clk); #1 go = 0;
    n = 0; got = 0; while (!got && n < 200) begin @(posedge clk); #1 n = n + 1; got = hk; end
    halt = 1; n = 0; lkd = 0; while (!lkd && n < 200) begin @(posedge clk); #1 n = n + 1; lkd = lk; end
    @(posedge clk); #1 clr_all = 1; @(posedge clk); #1 clr_all = 0; halt = 0; arm = 0; repeat (2) @(posedge clk);
    if (got && lkd) begin #1 start = 1; @(posedge clk); #1 start = 0; n = 0; while (!dk && n < 500) begin @(posedge clk); n = n + 1; end repeat (20) @(posedge clk); end
    $display("RESULT sinkface src=%0d sink=%0d %s : %s", SRCF, SINKF, ANY ? "any-face(v3)" : "fixed(v2)", (got && lkd && dk && r === w && !leak) ? "PASS" : "FAIL");
    $finish;
  end
  initial begin #200000; $display("RESULT sinkface src=%0d sink=%0d TIMEOUT", SRCF, SINKF); $finish; end
endmodule
