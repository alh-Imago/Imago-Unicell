// tb_wfgrid_boot_v2.v (ledger #2076): testbench for a gen_grid_v25 --boot design (several plans): sends NOTHING, waits +wait=CLOCKS, prints the LEDs, then sends the serial command B (0x42) and reads +nb=N reply bytes, then C (0x43) and reads +nc=N bytes.
//   vvp t.vvp +wait=N +nb=N +nc=N      (compile with -DSIM)       output: "LED l0 l1 l2 l3" (pins, 0 = lit), "B hex bytes", "C hex bytes"
`timescale 1ns / 1ps
module tb;
  parameter CPB = 6;
  reg clk = 0; always #5 clk = ~clk; reg rx = 1; wire tx, l0, l1, l2, l3;
  board_top_wfgrid #(.CPB(CPB)) dut (.BOARD_CLK(clk), .UART_RX(rx), .UART_TX(tx), .LED0_N(l0), .LED1_N(l1), .LED2_N(l2), .LED3_N(l3));
  integer nw, nb, nc, i, j; reg [7:0] v; reg [8*40-1:0] hexs;
  task sendb(input [7:0] b); integer k; begin rx = 0; repeat (CPB) @(posedge clk); for (k = 0; k < 8; k = k + 1) begin rx = b[k]; repeat (CPB) @(posedge clk); end rx = 1; repeat (CPB) @(posedge clk); end endtask
  task getb(output [7:0] o); integer q; begin wait (tx == 0); repeat (CPB + CPB / 2) @(posedge clk); for (q = 0; q < 8; q = q + 1) begin o[q] = tx; repeat (CPB) @(posedge clk); end end endtask
  initial begin
    if (!$value$plusargs("wait=%d", nw)) nw = 400000; if (!$value$plusargs("nb=%d", nb)) nb = 15; if (!$value$plusargs("nc=%d", nc)) nc = 13;
    repeat (nw) @(posedge clk);
    $display("LED %0d %0d %0d %0d", l0, l1, l2, l3);
    sendb(8'h42); $write("B"); for (i = 0; i < nb; i = i + 1) begin getb(v); $write(" %02x", v); end $write("\n");
    sendb(8'h43); $write("C"); for (i = 0; i < nc; i = i + 1) begin getb(v); $write(" %02x", v); end $write("\n");
    $finish;
  end
  initial begin #(64'd9000000000); $display("TIMEOUT"); $finish; end
endmodule
