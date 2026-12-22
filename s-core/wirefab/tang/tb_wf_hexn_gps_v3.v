// tb_wf_hexn_gps_v3.v (ledger #2215): tb_wf_hexn_gps_v2.v (left as is) for wf_hexn_gps_v3 (time codes in the type nibble, probation after a gap): vectors from gps_vectors_v2.py in /tmp/gps_vec3.txt, expected data-frame nibble {gap, 0, class[1:0]} (the number in the vector line) and the fix bits 27:0.
// tb_wf_hexn_gps_v3.v (ledger #2211): tb_wf_hexn_gps_v1.v with wf_hexn_gps_v2 KEYALL=1: the key frame must carry class 0 for every fix, the data frame the real class and the fix (vectors from gps_vectors_v1.py).
// tb_wf_hexn_gps_v3.v (ledger #2209): unit test of wf_hexn_gps_v1 against /tmp/gps_vec3.txt (gps_vectors_v1.py): per fix the key class must be the given class, the data frame must be {class, fix bits 27:0}, res_ready must drop after the data frame.
`timescale 1ns/1ps
module tb;
  reg clk = 0; always #5 clk = ~clk; reg rst = 1;
  reg vld = 0, bit_ = 0, tail = 0; wire ready; reg rew = 0, adv = 0; wire obit, otail; wire rr; wire [15:0] nw, nc, nb;
  wf_hexn_gps_v3 #(.K(3), .NB(18), .AW(7), .PRE(1), .KEYALL(1), .PWP({18'h00F00, 18'h000F0, 18'h0000F}), .PWN(54'd0), .PTHR({7'd25, 7'd25, 7'd25})) dut (.clk(clk), .rst(rst), .in_vld(vld), .in_bit(bit_), .in_tail(tail), .in_ready(ready), .out_rewind(rew), .out_adv(adv), .out_bit(obit), .out_tail(otail), .res_ready(rr), .n_win(nw), .n_cfg(nc), .n_bad(nb));
  integer fd, errs, n, i, r, ec; reg [31:0] w, got; reg [7:0] kind; integer hist [0:15];
  task send(input [31:0] x); begin
    wait (ready); @(posedge clk);
    for (i = 0; i < 32; i = i + 1) begin vld <= 1; bit_ <= x[i]; tail <= (i == 31); @(posedge clk); while (!ready) @(posedge clk); end
    vld <= 0; tail <= 0; @(posedge clk);
  end endtask
  task rdframe; begin
    rew <= 1; @(posedge clk); rew <= 0; @(posedge clk);
    got = 0; for (i = 0; i < 32; i = i + 1) begin got[i] = obit; if (i == 31 && !otail) errs = errs + 1; adv <= 1; @(posedge clk); adv <= 0; @(posedge clk); end
  end endtask
  initial begin
    errs = 0; n = 0; for (r = 0; r < 16; r = r + 1) hist[r] = 0;
    fd = $fopen("/tmp/gps_vec3.txt", "r"); #300 rst = 0; #50;
    while (!$feof(fd)) begin
      r = $fscanf(fd, "%s %h %d\n", kind, w, ec);
      if (r == 3) begin
        send(w); wait (rr); @(posedge clk);
        rdframe; if (got[3:0] != 4'd0 || got[7:4] != 0 || got[31:16] != 0) begin errs = errs + 1; if (errs < 12) $display("BAD key for fix %08h (#%0d): want class %0d, got %08h", w, n, ec, got); end
        rdframe; if (got != {ec[3:0], w[27:0]}) begin errs = errs + 1; if (errs < 12) $display("BAD data for fix %08h: want %08h got %08h", w, {ec[3:0], w[27:0]}, got); end
        if (rr) begin errs = errs + 1; $display("res_ready did not drop"); end
        hist[ec] = hist[ec] + 1; n = n + 1;
      end
    end
    $display("GPS FRONT END v3 (time codes): %0d fixes, classes 0:%0d 1:%0d 2:%0d NONE:%0d, errs=%0d, n_win=%0d", n, hist[0], hist[1], hist[2], hist[15], errs, nw); $finish;
  end
  initial begin #300000000; $display("TIMEOUT"); $finish; end
endmodule
