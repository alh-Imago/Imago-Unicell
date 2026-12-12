// wf_uart_tx - 8N1 transmitter. CLKDIV = clock cycles per bcnt (27 MHz / 115200 = 234).
module wf_uart_tx #(parameter CLKDIV = 234)
  (input clk, input [7:0] data, input send, output reg busy, output reg tx);
  reg [15:0] cnt; reg [3:0] bcnt; reg [9:0] sh;
  initial begin tx = 1'b1; busy = 1'b0; cnt = 0; bcnt = 0; sh = 10'h3FF; end
  always @(posedge clk) begin
    if (!busy) begin
      if (send) begin sh <= {1'b1, data, 1'b0}; busy <= 1'b1; bcnt <= 4'd0; cnt <= 16'd0; tx <= 1'b0; end
    end else begin
      if (cnt == CLKDIV - 1) begin
        cnt <= 16'd0;
        if (bcnt == 4'd9) begin busy <= 1'b0; tx <= 1'b1; end
        else begin bcnt <= bcnt + 1'b1; sh <= {1'b1, sh[9:1]}; tx <= sh[1]; end
      end else cnt <= cnt + 1'b1;
    end
  end
endmodule
