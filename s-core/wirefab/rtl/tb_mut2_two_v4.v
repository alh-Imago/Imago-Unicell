// tb_mut2_two_v4.v (VIA=1) - ONE wf_mut2_v4 with BOTH cores computing at once (ledger #1961). Core 1: a face 3, b face 4, result face 0; core 2: a face 1, b face 2, result face 5;
// VARIANT: core 2 sits on bank B with the SAME face numbers (3, 4, 0) as core 1 on bank A; the third path src3 -> sink3 uses faces 1 and 5 of bank B.
// ORDER 0: through path, core 1, core 2   1: core 2, core 1, through path   2: interleaved.   All three sinks are checked.
`timescale 1ns/1ps
`include "wf_ports_v2.vh"
`include "wf_ports12_v1.vh"
module tb;
  parameter ORDER = 0, N = 24;
  reg clk = 0, rst = 1; always #5 clk = ~clk;
  reg halt = 0, clr_all = 0, start = 0, ab = 0, cfg_we = 0, cfg_we2 = 0; reg [6:0] go = 0; reg [6:0] armv = 0; // go[0..6] sources/F, arm for a,b,sinks
  reg [7:0] cfg_tto = 8'h3C, cfg_ttn = 8'h00;
  reg [23:0] w1 = 24'h5A3C69, w2 = 24'h0F71C2, w3 = 24'hC3A5E1, w4 = 24'h2B94D7, w5 = 24'h71E03A;
  wire [11:0] c_wv_o, c_bt_o, c_dv_o, c_dd_o, c_dt_o, c_rdy_o;
  wire [5:0] s1_wv, s1_bt, s1_dv, s1_dd, s1_dt, s1_rdy;
  wire [5:0] s2_wv, s2_bt, s2_dv, s2_dd, s2_dt, s2_rdy;
  wire [5:0] kf_wv, kf_bt, kf_dv, kf_dd, kf_dt, kf_rdy;
  wire [5:0] s3_wv, s3_bt, s3_dv, s3_dd, s3_dt, s3_rdy;
  wire [5:0] k3_wv, k3_bt, k3_dv, k3_dd, k3_dt, k3_rdy;
  wire [5:0] s4_wv, s4_bt, s4_dv, s4_dd, s4_dt, s4_rdy;
  wire [5:0] s5_wv, s5_bt, s5_dv, s5_dd, s5_dt, s5_rdy;
  wire [5:0] k2_wv, k2_bt, k2_dv, k2_dd, k2_dt, k2_rdy;
  wire got_a, got_b, got_a2, got_b2, lk_f, fl_f, lk_2, fl_2, leak, l1, l2, l3, l4, l5, h_kf, h_k3, h_k2, dnf, dn3, dn2; wire [23:0] rf, r3, r2;
  wire s_adv_c, s_lk_c, s_fl_c, s_dn_c, k_h_c, k_dn_c, k_vld_c, k_bit_c, k_tail_c;
  reg go_f = 0, go_f2 = 0, arm_a = 0, arm_b = 0, arm_a2 = 0, arm_b2 = 0; reg go1=0, go2=0, go3=0, go4=0, go5=0, arm_kf=0, arm_k3=0, arm_k2=0;
  wf_mut2_v4 C (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all),
     .wv_i({k3_wv[0], s5_wv[0], s4_wv[0], 1'b0, s3_wv[0], k2_wv[0], 1'b0, s2_wv[0], s1_wv[0], 1'b0, 1'b0, kf_wv[0]}), .bt_i({k3_bt[0], s5_bt[0], s4_bt[0], 1'b0, s3_bt[0], k2_bt[0], 1'b0, s2_bt[0], s1_bt[0], 1'b0, 1'b0, kf_bt[0]}), .dv_i({k3_dv[0], s5_dv[0], s4_dv[0], 1'b0, s3_dv[0], k2_dv[0], 1'b0, s2_dv[0], s1_dv[0], 1'b0, 1'b0, kf_dv[0]}), .dd_i({k3_dd[0], s5_dd[0], s4_dd[0], 1'b0, s3_dd[0], k2_dd[0], 1'b0, s2_dd[0], s1_dd[0], 1'b0, 1'b0, kf_dd[0]}), .dt_i({k3_dt[0], s5_dt[0], s4_dt[0], 1'b0, s3_dt[0], k2_dt[0], 1'b0, s2_dt[0], s1_dt[0], 1'b0, 1'b0, kf_dt[0]}), .rdy_i({k3_rdy[0], s5_rdy[0], s4_rdy[0], 1'b0, s3_rdy[0], k2_rdy[0], 1'b0, s2_rdy[0], s1_rdy[0], 1'b0, 1'b0, kf_rdy[0]}),
     .wv_o(c_wv_o), .bt_o(c_bt_o), .dv_o(c_dv_o), .dd_o(c_dd_o), .dt_o(c_dt_o), .rdy_o(c_rdy_o),
     .go_c(go_f), .abort_c(ab), .arm_a(arm_a), .arm_b(arm_b), .cfg_we(cfg_we), .cfg_tto(cfg_tto), .cfg_ttn(cfg_ttn), .got_a(got_a), .got_b(got_b), .c_locked(lk_f), .c_failed(fl_f),
     .go_c2(go_f2), .abort_c2(ab), .arm_a2(arm_a2), .arm_b2(arm_b2), .cfg_we2(cfg_we2), .cfg_tto2(cfg_tto), .cfg_ttn2(cfg_ttn), .got_a2(got_a2), .got_b2(got_b2), .c2_locked(lk_2), .c2_failed(fl_2),
     .go_s(1'b0), .start(1'b0), .abort_s(1'b0), .s_bit(1'b0), .s_tail(1'b0), .s_adv(s_adv_c), .s_locked(s_lk_c), .s_failed(s_fl_c), .s_done(s_dn_c),
     .arm_k(1'b0), .k_hdr(k_h_c), .k_ready(1'b1), .k_vld(k_vld_c), .k_bit(k_bit_c), .k_tail(k_tail_c), .k_done(k_dn_c), .leak(leak));
  wf_src_v3 #(.N(N)) S1 (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i({5'b0, c_wv_o[3]}), .bt_i({5'b0, c_bt_o[3]}), .dv_i({5'b0, c_dv_o[3]}), .dd_i({5'b0, c_dd_o[3]}), .dt_i({5'b0, c_dt_o[3]}), .rdy_i({5'b0, c_rdy_o[3]}), .wv_o(s1_wv), .bt_o(s1_bt), .dv_o(s1_dv), .dd_o(s1_dd), .dt_o(s1_dt), .rdy_o(s1_rdy), .go(go1), .start(start), .abort(ab), .word(w1), .locked(l1), .failed(), .done(), .used(), .busy());
  wf_src_v3 #(.N(N)) S2 (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i({5'b0, c_wv_o[4]}), .bt_i({5'b0, c_bt_o[4]}), .dv_i({5'b0, c_dv_o[4]}), .dd_i({5'b0, c_dd_o[4]}), .dt_i({5'b0, c_dt_o[4]}), .rdy_i({5'b0, c_rdy_o[4]}), .wv_o(s2_wv), .bt_o(s2_bt), .dv_o(s2_dv), .dd_o(s2_dd), .dt_o(s2_dt), .rdy_o(s2_rdy), .go(go2), .start(start), .abort(ab), .word(w2), .locked(l2), .failed(), .done(), .used(), .busy());
  wf_sink_v3 #(.N(N)) KF (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i({5'b0, c_wv_o[0]}), .bt_i({5'b0, c_bt_o[0]}), .dv_i({5'b0, c_dv_o[0]}), .dd_i({5'b0, c_dd_o[0]}), .dt_i({5'b0, c_dt_o[0]}), .rdy_i({5'b0, c_rdy_o[0]}), .wv_o(kf_wv), .bt_o(kf_bt), .dv_o(kf_dv), .dd_o(kf_dd), .dt_o(kf_dt), .rdy_o(kf_rdy), .arm(arm_kf), .hdr(h_kf), .word(rf), .done(dnf), .used(), .busy());
  wf_src_v3 #(.N(N)) S3 (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i({5'b0, c_wv_o[7]}), .bt_i({5'b0, c_bt_o[7]}), .dv_i({5'b0, c_dv_o[7]}), .dd_i({5'b0, c_dd_o[7]}), .dt_i({5'b0, c_dt_o[7]}), .rdy_i({5'b0, c_rdy_o[7]}), .wv_o(s3_wv), .bt_o(s3_bt), .dv_o(s3_dv), .dd_o(s3_dd), .dt_o(s3_dt), .rdy_o(s3_rdy), .go(go3), .start(start), .abort(ab), .word(w3), .locked(l3), .failed(), .done(), .used(), .busy());
  wf_sink_v3 #(.N(N)) K3 (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i({5'b0, c_wv_o[11]}), .bt_i({5'b0, c_bt_o[11]}), .dv_i({5'b0, c_dv_o[11]}), .dd_i({5'b0, c_dd_o[11]}), .dt_i({5'b0, c_dt_o[11]}), .rdy_i({5'b0, c_rdy_o[11]}), .wv_o(k3_wv), .bt_o(k3_bt), .dv_o(k3_dv), .dd_o(k3_dd), .dt_o(k3_dt), .rdy_o(k3_rdy), .arm(arm_k3), .hdr(h_k3), .word(r3), .done(dn3), .used(), .busy());
  wf_src_v3 #(.N(N)) S4 (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i({5'b0, c_wv_o[9]}), .bt_i({5'b0, c_bt_o[9]}), .dv_i({5'b0, c_dv_o[9]}), .dd_i({5'b0, c_dd_o[9]}), .dt_i({5'b0, c_dt_o[9]}), .rdy_i({5'b0, c_rdy_o[9]}), .wv_o(s4_wv), .bt_o(s4_bt), .dv_o(s4_dv), .dd_o(s4_dd), .dt_o(s4_dt), .rdy_o(s4_rdy), .go(go4), .start(start), .abort(ab), .word(w4), .locked(l4), .failed(), .done(), .used(), .busy());
  wf_src_v3 #(.N(N)) S5 (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i({5'b0, c_wv_o[10]}), .bt_i({5'b0, c_bt_o[10]}), .dv_i({5'b0, c_dv_o[10]}), .dd_i({5'b0, c_dd_o[10]}), .dt_i({5'b0, c_dt_o[10]}), .rdy_i({5'b0, c_rdy_o[10]}), .wv_o(s5_wv), .bt_o(s5_bt), .dv_o(s5_dv), .dd_o(s5_dd), .dt_o(s5_dt), .rdy_o(s5_rdy), .go(go5), .start(start), .abort(ab), .word(w5), .locked(l5), .failed(), .done(), .used(), .busy());
  wf_sink_v3 #(.N(N)) K2 (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i({5'b0, c_wv_o[6]}), .bt_i({5'b0, c_bt_o[6]}), .dv_i({5'b0, c_dv_o[6]}), .dd_i({5'b0, c_dd_o[6]}), .dt_i({5'b0, c_dt_o[6]}), .rdy_i({5'b0, c_rdy_o[6]}), .wv_o(k2_wv), .bt_o(k2_bt), .dv_o(k2_dv), .dd_o(k2_dd), .dt_o(k2_dt), .rdy_o(k2_rdy), .arm(arm_k2), .hdr(h_k2), .word(r2), .done(dn2), .used(), .busy());
  integer n, errs = 0, h_ok, i; integer seq [0:6];
  // sel: 0 s1->F1.a  1 s2->F1.b  2 F1->kf  3 s3->k3 (bank B)  4 s4->F2.a  5 s5->F2.b  6 F2->k2
  task header(input integer sel);
    reg got, lkd; begin
      h_ok = 0;
      case (sel) 0: arm_a = 1; 1: arm_b = 1; 2: arm_kf = 1; 3: arm_k3 = 1; 4: arm_a2 = 1; 5: arm_b2 = 1; default: arm_k2 = 1; endcase
      @(posedge clk); #1; case (sel) 0: go1 = 1; 1: go2 = 1; 2: go_f = 1; 3: go3 = 1; 4: go4 = 1; 5: go5 = 1; default: go_f2 = 1; endcase
      @(posedge clk); #1 go1 = 0; go2 = 0; go_f = 0; go3 = 0; go4 = 0; go5 = 0; go_f2 = 0;
      n = 0; got = 0; while (!got && n < 200) begin @(posedge clk); #1 n = n + 1;
        got = (sel == 0) ? got_a : (sel == 1) ? got_b : (sel == 2) ? h_kf : (sel == 3) ? h_k3 : (sel == 4) ? got_a2 : (sel == 5) ? got_b2 : h_k2; end
      halt = 1; n = 0; lkd = 0; while (!lkd && n < 200) begin @(posedge clk); #1 n = n + 1;
        lkd = (sel == 0) ? l1 : (sel == 1) ? l2 : (sel == 2) ? lk_f : (sel == 3) ? l3 : (sel == 4) ? l4 : (sel == 5) ? l5 : lk_2; end
      h_ok = lkd; @(posedge clk); #1 clr_all = 1; @(posedge clk); #1 clr_all = 0; halt = 0;
      arm_a = 0; arm_b = 0; arm_kf = 0; arm_k3 = 0; arm_a2 = 0; arm_b2 = 0; arm_k2 = 0; repeat (2) @(posedge clk);
    end endtask
  initial begin
    if (ORDER == 0) begin seq[0]=3; seq[1]=0; seq[2]=1; seq[3]=2; seq[4]=4; seq[5]=5; seq[6]=6; end
    else if (ORDER == 1) begin seq[0]=4; seq[1]=5; seq[2]=6; seq[3]=0; seq[4]=1; seq[5]=2; seq[6]=3; end
    else begin seq[0]=0; seq[1]=4; seq[2]=1; seq[3]=5; seq[4]=2; seq[5]=6; seq[6]=3; end
    repeat (4) @(posedge clk); #1 rst = 0; #1 cfg_we = 1; cfg_we2 = 1; @(posedge clk); #1 cfg_we = 0; cfg_we2 = 0;
    for (i = 0; i < 7; i = i + 1) begin header(seq[i]); if (!h_ok) errs = errs + 1; end
    if (errs) begin $display("RESULT twoB order=%0d : SETUP FAILED (%0d headers did not lock)", ORDER, errs); $finish; end
    #1 start = 1; @(posedge clk); #1 start = 0;
    n = 0; while (!(dnf && dn3 && dn2) && n < 2000) begin @(posedge clk); n = n + 1; end
    repeat (60) @(posedge clk);
    $display("RESULT twoB order=%0d : %s  sinkF=%h/%h  sink3=%h/%h  sink2=%h/%h  leak=%b", ORDER,
             (dnf && dn3 && dn2 && rf === (w1 ^ w2) && r3 === w3 && r2 === (w4 ^ w5) && !leak) ? "PASS" : "FAIL", rf, w1 ^ w2, r3, w3, r2, w4 ^ w5, leak);
    $finish;
  end
  initial begin #3000000; $display("RESULT twoB order=%0d TIMEOUT", ORDER); $finish; end
endmodule
