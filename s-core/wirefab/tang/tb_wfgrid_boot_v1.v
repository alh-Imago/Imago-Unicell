// tb_wfgrid_boot_v1.v (ledger #2025): testbench for a gen_grid_v8 --boot design: sends NOTHING, waits +wait=CLOCKS (default 200000), prints the LEDs, then reads RAM word +raddr (default 0) over the serial link.
//   vvp t.vvp +wait=N +raddr=HEX      (compile with -DSIM)       output: "LED l0 l1 l2 l3" (the pins, 0 = lit) and "R word"
`timescale 1ns / 1ps
module tb;
  parameter CPB = 6;
  reg clk = 0; always #5 clk = ~clk; reg rx = 1; wire tx, l0, l1, l2, l3;
  board_top_wfgrid #(.CPB(CPB)) dut (.BOARD_CLK(clk), .UART_RX(rx), .UART_TX(tx), .LED0_N(l0), .LED1_N(l1), .LED2_N(l2), .LED3_N(l3));
  integer nw, i, j; reg [31:0] ra; reg [7:0] v; reg [31:0] word;
  task sendb(input [7:0] b); integer k; begin rx = 0; repeat (CPB) @(posedge clk); for (k = 0; k < 8; k = k + 1) begin rx = b[k]; repeat (CPB) @(posedge clk); end rx = 1; repeat (CPB) @(posedge clk); end endtask
  initial begin
    if (!$value$plusargs("wait=%d", nw)) nw = 200000; if (!$value$plusargs("raddr=%h", ra)) ra = 0;
    repeat (nw) @(posedge clk);
    $display("LED %0d %0d %0d %0d", l0, l1, l2, l3);
    sendb(8'h52); sendb(ra[7:0]); word = 0;
    for (i = 0; i < 5; i = i + 1) begin wait (tx == 0); repeat (CPB + CPB / 2) @(posedge clk); for (j = 0; j < 8; j = j + 1) begin v[j] = tx; repeat (CPB) @(posedge clk); end if (i > 0) word = (word << 8) | v; end
    $display("R %08x", word); $finish;
  end
  initial begin #(64'd8000000000); $display("TIMEOUT"); $finish; end
endmodule
