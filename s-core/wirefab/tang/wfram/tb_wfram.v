// tb_wfram.v (ledger #1991): serial-level testbench of board_top_wfram (CPB = 6): V, host writes and reads (bank edges 31/32, 0, 255), the on-card patterns 0 to 5, the random mix.
`timescale 1ns / 1ps
module tb;
  parameter CPB = 6, IMPL = 0, NX = 20000;
  reg clk = 0; always #5 clk = ~clk;
  reg rx = 1; wire tx; wire l0, l1, l2, l3;
  board_top_wfram #(.IMPL(IMPL), .CPB(CPB)) dut (.BOARD_CLK(clk), .UART_RX(rx), .UART_TX(tx), .LED0_N(l0), .LED1_N(l1), .LED2_N(l2), .LED3_N(l3));
  reg [7:0] rb [0:31]; integer nrb = 0; integer errs = 0, i, k;
  task sendb(input [7:0] v); integer j; begin rx = 0; repeat (CPB) @(posedge clk); for (j = 0; j < 8; j = j + 1) begin rx = v[j]; repeat (CPB) @(posedge clk); end rx = 1; repeat (CPB) @(posedge clk); end endtask
  task recv(input integer nbytes); integer j, m; reg [7:0] v; begin nrb = 0;
    for (m = 0; m < nbytes; m = m + 1) begin wait (tx == 0); repeat (CPB + CPB / 2) @(posedge clk); for (j = 0; j < 8; j = j + 1) begin v[j] = tx; repeat (CPB) @(posedge clk); end rb[nrb] = v; nrb = nrb + 1; end end endtask
  function [31:0] getv(input integer off, input integer len); integer j; begin getv = 0; for (j = 0; j < len; j = j + 1) getv = (getv << 8) | rb[off + j]; end endfunction
  task wr(input [7:0] a, input [31:0] d); begin sendb(8'h57); sendb(a); sendb(d[31:24]); sendb(d[23:16]); sendb(d[15:8]); sendb(d[7:0]); recv(1); if (rb[0] != 8'h57) errs = errs + 1; end endtask
  task rd(input [7:0] a, input [31:0] exp); begin sendb(8'h52); sendb(a); recv(5); if (rb[0] != 8'h52 || getv(1, 4) != exp) begin errs = errs + 1; $display("  read %0d: got %h expected %h", a, getv(1, 4), exp); end end endtask
  initial begin
    repeat (400) @(posedge clk);
    sendb(8'h56); recv(5); $display("V reply %c impl=%0d words=%0d width=%0d", rb[0], rb[1], getv(2, 2), rb[4]); if (rb[0] != 8'h56 || rb[1] != IMPL || getv(2, 2) != 256 || rb[4] != 32) errs = errs + 1;
    wr(8'd0, 32'hDEADBEEF); wr(8'd31, 32'h01234567); wr(8'd32, 32'h89ABCDEF); wr(8'd255, 32'hCAFEF00D); wr(8'd128, 32'h0F0F0F0F);
    rd(8'd0, 32'hDEADBEEF); rd(8'd31, 32'h01234567); rd(8'd32, 32'h89ABCDEF); rd(8'd255, 32'hCAFEF00D); rd(8'd128, 32'h0F0F0F0F); rd(8'd0, 32'hDEADBEEF);
    $display("host words: %0d errors", errs);
    for (k = 0; k < 6; k = k + 1) begin sendb(8'h54); sendb(k); recv(13); $display("T %0d: reply %c errors=%0d bad_addr=%0d got=%h clocks=%0d", rb[1], rb[0], getv(2, 2), rb[4], getv(5, 4), getv(9, 4)); if (rb[0] != 8'h54 || getv(2, 2) != 0) errs = errs + 1; end
    sendb(8'h58); sendb(NX >> 16); sendb(NX >> 8); sendb(NX); sendb(8'h11); recv(22);
    $display("X: reply %c errors=%0d ops=%0d clocks=%0d", rb[0], getv(1, 4), getv(5, 4), getv(18, 4)); if (rb[0] != 8'h58 || getv(1, 4) != 0 || getv(5, 4) < NX / 2) errs = errs + 1;
       // host side still works after the engine side ran (the random test rewrote the words, so only the format is checked): a fresh write and read
    wr(8'd7, 32'h13579BDF); rd(8'd7, 32'h13579BDF);
    $display("RESULT tb_wfram impl %0d : %s  errors=%0d", IMPL, errs == 0 ? "PASS" : "FAIL", errs); $finish;
  end
  initial begin #(64'd4000000000); $display("RESULT tb_wfram TIMEOUT errors=%0d", errs); $finish; end
endmodule
