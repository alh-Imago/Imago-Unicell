// tb_wf_hexn_adapter_v1.v (ledger #2198): unit test of wf_hexn_adapter_v1 (the real Hex-N bank v19 + hold v2 behind the frame interface) against a REFERENCE bank and hold of the same modules driven directly by this bench with the same settings and the same windows. Plusargs: +HN=n (hold length, default 1), +THR=t (threshold of every detector, default 3), +NWIN=n (default 60). Per window: key class and conf of the adapter must equal the reference (held class, best/runner-up burst counts), the data frame must equal the word sent.
`timescale 1ns/1ps
module tb;
  localparam K = 3, NB = 18, AW = 7;
  reg clk = 0; always #5 clk = ~clk; reg rst = 1;
  reg vld = 0, bit_ = 0, tail = 0; wire ready; reg rew = 0, adv = 0; wire obit, otail; wire rr; wire [15:0] nw, nc, nb;
  wf_hexn_adapter_v1 #(.K(K), .NB(NB), .AW(AW)) dut (.clk(clk), .rst(rst), .in_vld(vld), .in_bit(bit_), .in_tail(tail), .in_ready(ready), .out_rewind(rew), .out_adv(adv), .out_bit(obit), .out_tail(otail), .res_ready(rr), .n_win(nw), .n_cfg(nc), .n_bad(nb));
  // reference bank and hold
  reg r_ld = 0; reg [NB-1:0] r_wp = 0, r_wn = 0; reg [AW-1:0] r_thr = 0; wire r_busy; reg [NB-1:0] r_s = 0; reg r_run = 0; wire r_done, r_av; wire [1:0] r_ac; wire [4*K-1:0] r_cnt; wire [K*NB-1:0] d_wp, d_wn; wire [K*AW-1:0] d_thr;
  hexn_bank_v19 #(.K(K), .NB(NB), .AW(AW), .W(2), .PL(10), .NC(1)) rb (.clk(clk), .rst(rst), .tr_start(1'b0), .tr_cmd(3'd0), .tr_busy(), .s_bits(r_s), .rx_flat({K{r_s}}), .s_label(2'd0), .t_in(6'd0), .run_start(r_run), .run_busy(), .run_done(r_done),
     .cell_mode(1'b0), .leak_sh(3'd0), .lane_cfg(6'd0), .cell_thr({AW{1'b0}}), .cell_cnt(), .cell_fwd(), .cap_flat(), .ans_valid(r_av), .ans_class(r_ac), .cnt_flat(r_cnt), .dbg_wpos(d_wp), .dbg_wneg(d_wn), .dbg_thr(d_thr), .dbg_sump(), .dbg_sumn(), .dbg_net(), .dbg_fwd(),
     .cap_ad(7'd0), .cap_data(), .cap_n(), .peek_ad(7'd0), .peek_data(), .ld_start(r_ld), .ld_wp(r_wp), .ld_wn(r_wn), .ld_thr(r_thr), .ld_busy(r_busy));
  reg r_hen = 0; reg [3:0] r_hd = 0; reg [7:0] r_hn = 1; wire [3:0] r_hout; wire r_hv, r_hc;
  hexn_hold_v2 #(.W(4), .CW(8)) rh (.clk(clk), .rst(rst), .en(r_hen), .din(r_hd), .n(r_hn), .skip_none(1'b0), .dout(r_hout), .valid(r_hv), .chg(r_hc));
  function [7:0] confof(input [4*K-1:0] c);
    integer a; reg [3:0] b1, b2, v;
    begin b1 = 0; b2 = 0; for (a = 0; a < K; a = a + 1) begin v = c[4*a +: 4]; if (v > b1) begin b2 = b1; b1 = v; end else if (v > b2) b2 = v; end confof = {b2, b1}; end
  endfunction
  integer i, errs, n, nwin, hn, thr, k, cls0, cls1, cls2, cnone; reg [31:0] w, got; reg [7:0] rconf; reg [3:0] rcls; reg [17:0] bits; integer seed;
  task send(input [31:0] x); begin
    wait (ready); @(posedge clk);
    for (i = 0; i < 32; i = i + 1) begin vld <= 1; bit_ <= x[i]; tail <= (i == 31); @(posedge clk); while (!ready) @(posedge clk); end
    vld <= 0; tail <= 0; @(posedge clk);
  end endtask
  task refload(input [NB-1:0] wp, input [NB-1:0] wn, input [AW-1:0] t); begin
    wait (!r_busy); @(posedge clk); r_wp <= wp; r_wn <= wn; r_thr <= t; r_ld <= 1; @(posedge clk); r_ld <= 0; @(posedge clk); wait (!r_busy); @(posedge clk);
  end endtask
  task rdframe; begin
    rew <= 1; @(posedge clk); rew <= 0; @(posedge clk);
    got = 0; for (i = 0; i < 32; i = i + 1) begin got[i] = obit; if (i == 31 && !otail) errs = errs + 1; adv <= 1; @(posedge clk); adv <= 0; @(posedge clk); end
  end endtask
  task window(input [17:0] b); begin
    w = {4'd0, 10'd0, b} | (($urandom(seed) & 32'h0FFC0000));  // bits 27:18 random, type 0
    send(w);
    // reference: run the bank directly
    r_s <= w[NB-1:0]; @(posedge clk); r_run <= 1; @(posedge clk); r_run <= 0; wait (r_done); @(posedge clk);
    r_hd <= r_av ? {2'b00, r_ac} : 4'hF; r_hen <= 1; @(posedge clk); r_hen <= 0; @(posedge clk); @(posedge clk); rconf = confof(r_cnt); rcls = r_hout;
    wait (rr); @(posedge clk);
    rdframe; if (got[7:0] != {4'd0, rcls} || got[15:8] != rconf || got[31:16] != 0) begin errs = errs + 1; $display("BAD key for window %05h: want class %0d conf %02h, got %08h", b, rcls, rconf, got); end
    if (!rr) begin errs = errs + 1; $display("res_ready dropped after the key frame"); end
    rdframe; if (got != w) begin errs = errs + 1; $display("BAD data frame %08h want %08h", got, w); end
    if (rr) begin errs = errs + 1; $display("res_ready did not drop after the data frame"); end
    $display("WIN %05h %0d %02h", b, rcls, rconf); n = n + 1; if (rcls == 0) cls0 = cls0 + 1; else if (rcls == 1) cls1 = cls1 + 1; else if (rcls == 2) cls2 = cls2 + 1; else cnone = cnone + 1;
  end endtask
  initial begin
    errs = 0; n = 0; cls0 = 0; cls1 = 0; cls2 = 0; cnone = 0; seed = 7;
    if (!$value$plusargs("HN=%d", hn)) hn = 1; if (!$value$plusargs("THR=%d", thr)) thr = 3; if (!$value$plusargs("NWIN=%d", nwin)) nwin = 60;
    #50 rst = 0; #50;
    // load three detectors, ascending order: detector k looks at wires 4k..4k+3 (positive weights), no negative weights
    for (k = 0; k < K; k = k + 1) begin
      send(32'h10000000 | (18'hF << (4 * k)));                 // type 1, field 0: WP
      send(32'h11000000 | 18'h0);                              // field 1: WN
      send(32'h12000000 | thr);                                // field 2: THR + commit
      refload(18'hF << (4 * k), 18'h0, thr);
      repeat (40) @(posedge clk);
    end
    $display("ref settings wp=%h wn=%h thr=%h", d_wp, d_wn, d_thr); send(32'h13000000 | hn | 32'h200); r_hn = hn; repeat (3) @(posedge clk);   // field 3: hold length, clear hold
    window(18'h0000F); window(18'h000F0); window(18'h00F00); window(18'h0000F); window(18'h0000F); window(18'h000F0); window(18'h00007); window(18'h00000); window(18'h3FFFF); window(18'h00F00);
    while (n < nwin) begin bits = $urandom(seed); if ($urandom(seed) & 1) bits = bits & $urandom(seed); window(bits); end
    $display("HEXN ADAPTER v1: %0d windows (hold %0d, thr %0d), classes held 0:%0d 1:%0d 2:%0d NONE:%0d, errs=%0d, n_win=%0d n_cfg=%0d", n, hn, thr, cls0, cls1, cls2, cnone, errs, nw, nc);
    $finish;
  end
  initial begin #200000000; $display("TIMEOUT"); $finish; end
endmodule
