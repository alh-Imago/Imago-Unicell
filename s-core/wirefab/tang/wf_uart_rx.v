// wf_uart_rx - 8N1 receiver (CLKDIV clock cycles per bit). valid pulses for one clock with data.
module wf_uart_rx #(parameter CLKDIV = 234)
  (input clk, input rx, output reg valid, output reg [7:0] data);
  reg r1 = 1'b1, r2 = 1'b1; reg busy = 1'b0; reg [15:0] cnt = 16'd0; reg [3:0] nb = 4'd0;
  initial begin valid = 1'b0; data = 8'd0; end
  always @(posedge clk) begin
    r1 <= rx; r2 <= r1; valid <= 1'b0;
    if (!busy) begin
      if (!r2) begin busy <= 1'b1; cnt <= CLKDIV / 2; nb <= 4'd0; end
    end else if (cnt == 16'd0) begin
      cnt <= CLKDIV - 1;
      if (nb == 4'd0) begin if (r2) busy <= 1'b0; else nb <= 4'd1; end        // start bit still low?
      else if (nb <= 4'd8) begin data <= {r2, data[7:1]}; nb <= nb + 1'b1; end   // data bits, LSB first
      else begin busy <= 1'b0; if (r2) valid <= 1'b1; end                          // stop bit
    end else cnt <= cnt - 1'b1;
  end
endmodule
