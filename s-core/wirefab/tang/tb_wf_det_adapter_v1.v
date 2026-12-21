// tb_wf_det_adapter_v1.v (ledger #2170): unit test of wf_det_adapter_v1 against the vectors of wfdet_teach_v1.py (/tmp/det_vectors.txt: window_hex class conf). Frames are sent bit by bit (LSB first, tail on bit 31, upper bits random noise), the answer is read bit by bit from out_bit.
`timescale 1ns/1ps
module tb;
  reg clk = 0; always #5 clk = ~clk; reg rst = 1;
  reg vld = 0, bit_ = 0, tail = 0; wire ready; reg rew = 0, adv = 0; wire obit, otail; wire rr; wire [15:0] nw;
  wf_det_adapter_v1 #(.NB(12), .K(3), .WP(36'hf000f000f), .WN(36'hfff0fff0), .THR({9'sd0, 9'sd0, 9'sd0})) dut (.clk(clk), .rst(rst), .in_vld(vld), .in_bit(bit_), .in_tail(tail), .in_ready(ready), .out_rewind(rew), .out_adv(adv), .out_bit(obit), .out_tail(otail), .res_ready(rr), .n_win(nw));
  integer fd, n, errs, i, r; reg [31:0] w, got; reg [11:0] win; integer ec, ef; integer cnt;
  initial begin
    errs = 0; cnt = 0; fd = $fopen("/tmp/det_vectors.txt", "r"); #50 rst = 0; #20;
    while (!$feof(fd)) begin
      r = $fscanf(fd, "%h %d %d\n", win, ec, ef);
      if (r == 3) begin
        w = {$random, 1'b0} ; w[11:0] = win; w[31:12] = $random;
        wait (ready); @(posedge clk);
        for (i = 0; i < 32; i = i + 1) begin vld <= 1; bit_ <= w[i]; tail <= (i == 31); @(posedge clk); while (!ready) @(posedge clk); end
        vld <= 0; tail <= 0; @(posedge clk);
        wait (rr); @(posedge clk); rew <= 1; @(posedge clk); rew <= 0; @(posedge clk);
        got = 0; for (i = 0; i < 32; i = i + 1) begin got[i] = obit; if (i == 31 && !otail) errs = errs + 1; adv <= 1; @(posedge clk); adv <= 0; @(posedge clk); end
        if (got[7:0] != ec || got[15:8] != ef || got[31:16] != 0) begin errs = errs + 1; $display("BAD win %03h: want class %0d conf %0d got %08h", win, ec, ef, got); end
        if (rr) begin errs = errs + 1; $display("res_ready did not drop"); end
        cnt = cnt + 1;
      end
    end
    $display("DET ADAPTER: %0d windows, errs=%0d, n_win=%0d", cnt, errs, nw); $finish;
  end
  initial begin #50000000; $display("TIMEOUT"); $finish; end
endmodule
