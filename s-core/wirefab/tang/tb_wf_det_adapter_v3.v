// tb_wf_det_adapter_v3.v (ledger #2173): unit test of wf_det_adapter_v3 (key frame, then the word) against /tmp/det_vectors2.txt (made by wfdet_teach_v2.py --vectors2): `C hex32` = send a setup frame (no answer), `W hex32 class conf` = send a window frame and compare the answer. The bank starts as bank A (the build's parameters); the file first loads bank B, tests it, then loads bank A again and tests it.
`timescale 1ns/1ps
module tb;
  reg clk = 0; always #5 clk = ~clk; reg rst = 1;
  reg vld = 0, bit_ = 0, tail = 0; wire ready; reg rew = 0, adv = 0; wire obit, otail; wire rr; wire [15:0] nw, nc, nb;
  wf_det_adapter_v3 #(.NB(12), .K(3), .WP(36'hf000f000f), .WN(36'hfff0fff0), .THR({9'sd0, 9'sd0, 9'sd0})) dut (.clk(clk), .rst(rst), .in_vld(vld), .in_bit(bit_), .in_tail(tail), .in_ready(ready), .out_rewind(rew), .out_adv(adv), .out_bit(obit), .out_tail(otail), .res_ready(rr), .n_win(nw), .n_cfg(nc), .n_bad(nb));
  integer fd, errs, i, r, ec, ef, cnt, ccnt; reg [31:0] w, got; reg [7:0] kind;
  task send(input [31:0] x); begin
    wait (ready); @(posedge clk);
    for (i = 0; i < 32; i = i + 1) begin vld <= 1; bit_ <= x[i]; tail <= (i == 31); @(posedge clk); while (!ready) @(posedge clk); end
    vld <= 0; tail <= 0; @(posedge clk);
  end endtask
  initial begin
    errs = 0; cnt = 0; ccnt = 0; fd = $fopen("/tmp/det_vectors2.txt", "r"); #50 rst = 0; #20;
    while (!$feof(fd)) begin
      r = $fscanf(fd, "%s %h", kind, w);
      if (r == 2 && kind == "C") begin send(w); ccnt = ccnt + 1; if (rr) begin errs = errs + 1; $display("setup frame made an answer"); end end
      else if (r == 2 && kind == "W") begin
        r = $fscanf(fd, "%d %d\n", ec, ef);
        send(w); wait (rr); @(posedge clk); rew <= 1; @(posedge clk); rew <= 0; @(posedge clk);
        got = 0; for (i = 0; i < 32; i = i + 1) begin got[i] = obit; if (i == 31 && !otail) errs = errs + 1; adv <= 1; @(posedge clk); adv <= 0; @(posedge clk); end
        if (got[7:0] != ec || got[15:8] != ef || got[31:16] != 0) begin errs = errs + 1; $display("BAD win %08h: want class %0d conf %0d got %08h", w, ec, ef, got); end
        if (!rr) begin errs = errs + 1; $display("res_ready dropped after the key frame"); end
        rew <= 1; @(posedge clk); rew <= 0; @(posedge clk);
        got = 0; for (i = 0; i < 32; i = i + 1) begin got[i] = obit; if (i == 31 && !otail) errs = errs + 1; adv <= 1; @(posedge clk); adv <= 0; @(posedge clk); end
        if (got != w) begin errs = errs + 1; $display("BAD data frame %08h: want %08h", got, w); end
        if (rr) begin errs = errs + 1; $display("res_ready did not drop after the data frame"); end
        cnt = cnt + 1;
      end
    end
    $display("DET ADAPTER v3: %0d windows, %0d setup frames, errs=%0d, n_win=%0d n_cfg=%0d n_bad=%0d", cnt, ccnt, errs, nw, nc, nb); $finish;
  end
  initial begin #50000000; $display("TIMEOUT"); $finish; end
endmodule
