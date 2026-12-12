// tb_top_tang.v - simulate wf_top_chain with a fast UART and a short pause; print each UART line.
`timescale 1ns/1ps
module tb;
  parameter CLKDIV = 8, PAUSE = 400, RUNS = 8;
  reg clk = 0; always #5 clk = ~clk;
  wire tx, l0, l1, l2, l3, l4, l5;
  wf_top_chain #(.CLKDIV(CLKDIV), .PAUSE(PAUSE)) dut (.BOARD_CLK(clk), .UART_TX(tx),
     .LED0_N(l0), .LED1_N(l1), .LED2_N(l2), .LED3_N(l3), .LED4_N(l4), .LED5_N(l5));
  // UART receiver
  integer i, lines = 0, okc = 0, bad = 0; reg [7:0] b;
  reg [255:0] line; integer li = 0;
  initial begin
    forever begin
      @(negedge tx);
      repeat (CLKDIV + CLKDIV/2) @(posedge clk);       // middle of data bit 0
      for (i = 0; i < 8; i = i + 1) begin b[i] = tx; repeat (CLKDIV) @(posedge clk); end
      if (b == 8'h0A) begin
        $display("UART: %0s", line); lines = lines + 1;
        if (line[8*18 +: 16] == "OK" || 1) ; li = 0; line = 0;
      end else if (b != 8'h0D) begin line = {line[247:0], b}; li = li + 1; end
    end
  end
  initial begin
    wait (lines >= RUNS);
    $display("TB done: %0d lines", lines); $finish;
  end
  initial begin #200000000; $display("TB TIMEOUT lines=%0d", lines); $finish; end
endmodule
