// tb_wfk7_bridge_v2.v (ledger #2122): the bridge alone, with an ECHO standing in for the grid (a serial byte comes back as the same byte + 1), CPB = 8.
// Bytes come from the "link" every 100 clocks (> 10 * CPB = 80), 40 bytes, then the replies are checked.  PASS when 40 bytes come back in order and `lost` stays 0.
`timescale 1ns/1ps
module tb_wfk7_bridge_v2;
    reg clk = 0; always #10 clk = ~clk; reg rst = 1; initial begin #200 rst = 0; end
    reg [7:0] rb_data = 0; reg rb_valid = 0; wire [7:0] tb_data; wire tb_send; wire lost; wire s2g, g2s;
    wfk7_bridge_v2 #(.CPB(8)) br (.clk(clk), .rst(rst), .rb_data(rb_data), .rb_valid(rb_valid), .tb_data(tb_data), .tb_send(tb_send), .tb_busy(1'b0), .ser_to_grid(s2g), .ser_from_grid(g2s), .lost(lost));
    // the echo "grid"
    wire ev; wire [7:0] ed; board_uart_rx #(.CPB(8)) erx (.clk(clk), .rx(s2g), .valid(ev), .data(ed));
    reg es = 0; reg [7:0] eb = 0; wire ebusy; board_uart_tx #(.CPB(8)) etx (.clk(clk), .start(es), .data(eb), .tx(g2s), .busy(ebusy));
    reg [7:0] q [0:63]; reg [5:0] qh = 0, qt = 0;
    always @(posedge clk) begin es <= 0; if (ev) begin q[qh] <= ed + 8'd1; qh <= qh + 1; end if (qt != qh && !ebusy && !es) begin eb <= q[qt]; es <= 1; qt <= qt + 1; end end
    integer i, n = 0, errs = 0; reg [7:0] got [0:63];
    always @(posedge clk) if (tb_send) begin got[n] <= tb_data; n <= n + 1; end
    initial begin
        wait (!rst); #1000;
        for (i = 0; i < 40; i = i + 1) begin @(posedge clk); rb_data <= (i * 37 + 5) & 8'hFF; rb_valid <= 1; @(posedge clk); rb_valid <= 0; repeat (98) @(posedge clk); end
        repeat (2000) @(posedge clk);
        for (i = 0; i < 40; i = i + 1) if (got[i] !== (((i * 37 + 5) + 1) & 8'hFF)) begin errs = errs + 1; if (errs < 4) $display("byte %0d: got %h want %h", i, got[i], ((i * 37 + 5) + 1) & 8'hFF); end
        $display("BRIDGE bytes back %0d of 40, errors %0d, lost %0d: %s", n, errs, lost, (n == 40 && errs == 0 && !lost) ? "PASS" : "FAIL"); $finish;
    end
endmodule
