// tb_mut2_flower_v1.v - one wf_mut2_v1 with its twelve ports reached individually (ledger #1961): the compute takes a on face 3, b on face 4 and sends the result
// out of face 0, all on bank A, while a SECOND path src3 -> sink3 goes in on face 3 and out on face 0 of bank B: the SAME face numbers, the other bank.
// ORDER 0 = through path first, ORDER 1 = compute headers first. Both sinks are checked.
`timescale 1ns/1ps
`include "wf_ports_v2.vh"
`include "wf_ports12_v1.vh"
module tb;
  parameter ORDER = 0, N = 24;
  reg clk = 0, rst = 1; always #5 clk = ~clk;
  reg halt = 0, clr_all = 0, start = 0, ab = 0, go_f = 0, go1 = 0, go2 = 0, go3 = 0, arm_a = 0, arm_b = 0, arm_kf = 0, arm_k3 = 0, cfg_we = 0;
  reg [7:0] cfg_tto = 8'h3C, cfg_ttn = 8'h00;
  reg [N-1:0] w1 = 24'h5A3C69, w2 = 24'h0F71C2, w3 = 24'hC3A5E1;
  wire [11:0] c_wv_o, c_bt_o, c_dv_o, c_dd_o, c_dt_o, c_rdy_o;

  wire [5:0] s1_wv, s1_bt, s1_dv, s1_dd, s1_dt, s1_rdy;
  wire [5:0] s2_wv, s2_bt, s2_dv, s2_dd, s2_dt, s2_rdy;
  wire [5:0] kf_wv, kf_bt, kf_dv, kf_dd, kf_dt, kf_rdy;
  wire [5:0] s3_wv, s3_bt, s3_dv, s3_dd, s3_dt, s3_rdy;
  wire [5:0] k3_wv, k3_bt, k3_dv, k3_dd, k3_dt, k3_rdy;
  wire got_a, got_b, lk_f, fl_f, leak, l1, l2, l3, f1, f2, f3, d1, d2, d3, h_kf, h_k3, dnf, dn3; wire [N-1:0] rf, r3;
  wire s_adv_c, s_lk_c, s_fl_c, s_dn_c, k_h_c, k_dn_c, k_vld_c, k_bit_c, k_tail_c;
  wf_mut2_v1 C (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all),
     .wv_i({1'b0, 1'b0, s3_wv[0], 1'b0, 1'b0, k3_wv[0], 1'b0, s2_wv[0], s1_wv[0], 1'b0, 1'b0, kf_wv[0]}), .bt_i({1'b0, 1'b0, s3_bt[0], 1'b0, 1'b0, k3_bt[0], 1'b0, s2_bt[0], s1_bt[0], 1'b0, 1'b0, kf_bt[0]}), .dv_i({1'b0, 1'b0, s3_dv[0], 1'b0, 1'b0, k3_dv[0], 1'b0, s2_dv[0], s1_dv[0], 1'b0, 1'b0, kf_dv[0]}), .dd_i({1'b0, 1'b0, s3_dd[0], 1'b0, 1'b0, k3_dd[0], 1'b0, s2_dd[0], s1_dd[0], 1'b0, 1'b0, kf_dd[0]}), .dt_i({1'b0, 1'b0, s3_dt[0], 1'b0, 1'b0, k3_dt[0], 1'b0, s2_dt[0], s1_dt[0], 1'b0, 1'b0, kf_dt[0]}), .rdy_i({1'b0, 1'b0, s3_rdy[0], 1'b0, 1'b0, k3_rdy[0], 1'b0, s2_rdy[0], s1_rdy[0], 1'b0, 1'b0, kf_rdy[0]}),
     .wv_o(c_wv_o), .bt_o(c_bt_o), .dv_o(c_dv_o), .dd_o(c_dd_o), .dt_o(c_dt_o), .rdy_o(c_rdy_o),
     .go_c(go_f), .abort_c(ab), .arm_a(arm_a), .arm_b(arm_b), .cfg_we(cfg_we), .cfg_tto(cfg_tto), .cfg_ttn(cfg_ttn), .got_a(got_a), .got_b(got_b), .c_locked(lk_f), .c_failed(fl_f),
     .go_s(1'b0), .start(1'b0), .abort_s(1'b0), .s_bit(1'b0), .s_tail(1'b0), .s_adv(s_adv_c), .s_locked(s_lk_c), .s_failed(s_fl_c), .s_done(s_dn_c),
     .arm_k(1'b0), .k_hdr(k_h_c), .k_ready(1'b1), .k_vld(k_vld_c), .k_bit(k_bit_c), .k_tail(k_tail_c), .k_done(k_dn_c), .leak(leak));
  wf_src_v3 #(.N(N)) S1 (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i({5'b0, c_wv_o[3]}), .bt_i({5'b0, c_bt_o[3]}), .dv_i({5'b0, c_dv_o[3]}), .dd_i({5'b0, c_dd_o[3]}), .dt_i({5'b0, c_dt_o[3]}), .rdy_i({5'b0, c_rdy_o[3]}), .wv_o(s1_wv), .bt_o(s1_bt), .dv_o(s1_dv), .dd_o(s1_dd), .dt_o(s1_dt), .rdy_o(s1_rdy), .go(go1), .start(start), .abort(ab), .word(w1), .locked(l1), .failed(f1), .done(d1), .used(), .busy());
  wf_src_v3 #(.N(N)) S2 (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i({5'b0, c_wv_o[4]}), .bt_i({5'b0, c_bt_o[4]}), .dv_i({5'b0, c_dv_o[4]}), .dd_i({5'b0, c_dd_o[4]}), .dt_i({5'b0, c_dt_o[4]}), .rdy_i({5'b0, c_rdy_o[4]}), .wv_o(s2_wv), .bt_o(s2_bt), .dv_o(s2_dv), .dd_o(s2_dd), .dt_o(s2_dt), .rdy_o(s2_rdy), .go(go2), .start(start), .abort(ab), .word(w2), .locked(l2), .failed(f2), .done(d2), .used(), .busy());
  wf_sink_v3 #(.N(N)) KF (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i({5'b0, c_wv_o[0]}), .bt_i({5'b0, c_bt_o[0]}), .dv_i({5'b0, c_dv_o[0]}), .dd_i({5'b0, c_dd_o[0]}), .dt_i({5'b0, c_dt_o[0]}), .rdy_i({5'b0, c_rdy_o[0]}), .wv_o(kf_wv), .bt_o(kf_bt), .dv_o(kf_dv), .dd_o(kf_dd), .dt_o(kf_dt), .rdy_o(kf_rdy), .arm(arm_kf), .hdr(h_kf), .word(rf), .done(dnf), .used(), .busy());
  wf_src_v3 #(.N(N)) S3 (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i({5'b0, c_wv_o[9]}), .bt_i({5'b0, c_bt_o[9]}), .dv_i({5'b0, c_dv_o[9]}), .dd_i({5'b0, c_dd_o[9]}), .dt_i({5'b0, c_dt_o[9]}), .rdy_i({5'b0, c_rdy_o[9]}), .wv_o(s3_wv), .bt_o(s3_bt), .dv_o(s3_dv), .dd_o(s3_dd), .dt_o(s3_dt), .rdy_o(s3_rdy), .go(go3), .start(start), .abort(ab), .word(w3), .locked(l3), .failed(f3), .done(d3), .used(), .busy());
  wf_sink_v3 #(.N(N)) K3 (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i({5'b0, c_wv_o[6]}), .bt_i({5'b0, c_bt_o[6]}), .dv_i({5'b0, c_dv_o[6]}), .dd_i({5'b0, c_dd_o[6]}), .dt_i({5'b0, c_dt_o[6]}), .rdy_i({5'b0, c_rdy_o[6]}), .wv_o(k3_wv), .bt_o(k3_bt), .dv_o(k3_dv), .dd_o(k3_dd), .dt_o(k3_dt), .rdy_o(k3_rdy), .arm(arm_k3), .hdr(h_k3), .word(r3), .done(dn3), .used(), .busy());
  integer n, errs = 0, h_ok;
  // sel: 0 s1 -> F.a, 1 s2 -> F.b, 2 F -> kf, 3 s3 -> k3 (through the cell, bank B)
  task header(input integer sel);
    reg got, lkd; begin
      h_ok = 0;
      case (sel) 0: arm_a = 1; 1: arm_b = 1; 2: arm_kf = 1; default: arm_k3 = 1; endcase
      @(posedge clk); #1; case (sel) 0: go1 = 1; 1: go2 = 1; 2: go_f = 1; default: go3 = 1; endcase
      @(posedge clk); #1 go1 = 0; go2 = 0; go_f = 0; go3 = 0;
      n = 0; got = 0; while (!got && n < 200) begin @(posedge clk); #1 n = n + 1; got = (sel == 0) ? got_a : (sel == 1) ? got_b : (sel == 2) ? h_kf : h_k3; end
      halt = 1; n = 0; lkd = 0; while (!lkd && n < 200) begin @(posedge clk); #1 n = n + 1; lkd = (sel == 0) ? l1 : (sel == 1) ? l2 : (sel == 2) ? lk_f : l3; end
      h_ok = lkd; @(posedge clk); #1 clr_all = 1; @(posedge clk); #1 clr_all = 0; halt = 0; arm_a = 0; arm_b = 0; arm_kf = 0; arm_k3 = 0; repeat (2) @(posedge clk);
    end endtask
  initial begin
    repeat (4) @(posedge clk); #1 rst = 0; #1 cfg_we = 1; @(posedge clk); #1 cfg_we = 0;
    if (ORDER == 0) begin header(3); if (!h_ok) errs = errs + 1; header(0); if (!h_ok) errs = errs + 1; header(1); if (!h_ok) errs = errs + 1; header(2); if (!h_ok) errs = errs + 1; end
    else            begin header(0); if (!h_ok) errs = errs + 1; header(1); if (!h_ok) errs = errs + 1; header(2); if (!h_ok) errs = errs + 1; header(3); if (!h_ok) errs = errs + 1; end
    if (errs) begin $display("RESULT flower order=%0d : SETUP FAILED (%0d headers did not lock)", ORDER, errs); $finish; end
    #1 start = 1; @(posedge clk); #1 start = 0;
    n = 0; while (!(dnf && dn3) && n < 2000) begin @(posedge clk); n = n + 1; end
    repeat (60) @(posedge clk);
    $display("RESULT flower order=%0d : %s  sinkF=%h expect=%h  sink3=%h expect=%h  leak=%b", ORDER,
             (dnf && dn3 && rf === (w1 ^ w2) && r3 === w3 && !leak) ? "PASS" : "FAIL", rf, w1 ^ w2, r3, w3, leak);
    $finish;
  end
  initial begin #3000000; $display("RESULT flower order=%0d TIMEOUT", ORDER); $finish; end
endmodule
