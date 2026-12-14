// board_uart_rx.v -- 8N1 receiver, CPB clocks per bit (ledger #1086). valid is one clock wide.
`default_nettype none
module board_uart_rx #(parameter integer CPB = 234) (input wire clk, input wire rx, output reg valid, output reg [7:0] data);
    reg r0 = 1'b1, r1 = 1'b1; always @(posedge clk) begin r0 <= rx; r1 <= r0; end
    reg busy = 1'b0; reg [3:0] nb = 4'd0; reg [15:0] cnt = 16'd0; reg [7:0] sh = 8'h00;
    initial begin valid = 1'b0; data = 8'h00; end
    always @(posedge clk) begin
        valid <= 1'b0;
        if (!busy) begin
            if (!r1) begin busy <= 1'b1; cnt <= CPB + (CPB / 2) - 1; nb <= 4'd0; end      // start edge: first sample 1.5 bit times on
        end else if (cnt != 16'd0) cnt <= cnt - 16'd1;
        else begin
            cnt <= CPB - 1;
            if (nb < 4'd8) begin sh <= {r1, sh[7:1]}; nb <= nb + 4'd1; end
            else begin busy <= 1'b0; if (r1) begin valid <= 1'b1; data <= sh; end end   // stop bit must be 1
        end
    end
endmodule
