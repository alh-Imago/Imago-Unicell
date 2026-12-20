// tb_wfk7_burst_v1.v (ledger #2125): the grid sends a burst of 2,100 bytes back to back (CPB 8) while the link takes one byte only every 40 clocks (tb_busy models a full link FIFO).
// PASS when all 2,100 come out in order and `lost` stays 0 (v1 of the bridge loses bytes here, v2 has the 4,096-byte FIFO).  Run with either bridge: iverilog -DBR=wfk7_bridge_v2
`timescale 1ns/1ps
`ifndef BR
`define BR wfk7_bridge_v2
`endif
module tb_wfk7_burst_v1;
    reg clk = 0; always #10 clk = ~clk; reg rst = 1; initial begin #200 rst = 0; end
    wire [7:0] tb_data; wire tb_send; wire lost; wire s2g, g2s; reg [5:0] bz = 0; always @(posedge clk) bz <= (bz == 6'd39) ? 6'd0 : bz + 6'd1; wire busy = (bz != 6'd0);
    `BR #(.CPB(8)) br (.clk(clk), .rst(rst), .rb_data(8'd0), .rb_valid(1'b0), .tb_data(tb_data), .tb_send(tb_send), .tb_busy(busy), .ser_to_grid(s2g), .ser_from_grid(g2s), .lost(lost));
    reg gs = 0; reg [7:0] gb = 0; wire gbusy; board_uart_tx #(.CPB(8)) gtx (.clk(clk), .start(gs), .data(gb), .tx(g2s), .busy(gbusy));
    integer sent = 0, n = 0, errs = 0;
    always @(posedge clk) begin gs <= 0; if (!rst && sent < 2100 && !gbusy && !gs) begin gb <= (sent * 7 + 3) & 8'hFF; gs <= 1; sent <= sent + 1; end end
    always @(posedge clk) if (tb_send) begin if (tb_data !== (((n * 7) + 3) & 8'hFF)) errs <= errs + 1; n <= n + 1; end
    initial begin #20000000; $display("BURST bytes out %0d of 2100, errors %0d, lost %0d: %s", n, errs, lost, (n == 2100 && errs == 0 && !lost) ? "PASS" : "FAIL"); $finish; end
endmodule
