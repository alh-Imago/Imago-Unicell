// wfk7_bridge_v1.v (ledger #2122): the glue between the JTAG byte link of the Kintex card (s-core/fpga/jtag_link_v2.v) and the UNCHANGED wirefab grid, which still speaks serial.
// PC -> grid: one holding byte (the link hands a byte every RXGAP clocks; RXGAP must be longer than one serial byte, 10 * CPB clocks, so one holding register is enough) and board_uart_tx.
// grid -> PC: board_uart_rx, the byte goes to the link's transmit side when the link is not busy.
// `lost` is set and stays set if a byte had to be dropped (RXGAP too short, or the link busy): the top shows it on a LED.
`default_nettype none
module wfk7_bridge_v1 #(parameter integer CPB = 434) (
    input  wire       clk, input wire rst,
    input  wire [7:0] rb_data, input wire rb_valid,
    output reg  [7:0] tb_data, output reg tb_send, input wire tb_busy,
    output wire       ser_to_grid, input wire ser_from_grid,
    output reg        lost
);
    reg have = 1'b0; reg [7:0] hold = 8'h00; reg st = 1'b0; wire txb;
    board_uart_tx #(.CPB(CPB)) utx (.clk(clk), .start(st), .data(hold), .tx(ser_to_grid), .busy(txb));
    always @(posedge clk) begin
        st <= 1'b0;
        if (rst) begin have <= 1'b0; lost <= 1'b0; end
        else begin
            if (rb_valid) begin if (have) lost <= 1'b1; else begin hold <= rb_data; have <= 1'b1; end end
            if (have && !txb && !st && !rb_valid) begin st <= 1'b1; have <= 1'b0; end
        end
    end
    reg rq = 1'b1; always @(posedge clk) rq <= ser_from_grid;
    wire rv; wire [7:0] rd;
    board_uart_rx #(.CPB(CPB)) urx (.clk(clk), .rx(rq), .valid(rv), .data(rd));
    always @(posedge clk) begin
        tb_send <= 1'b0;
        if (rv) begin if (tb_busy) lost <= 1'b1; else begin tb_data <= rd; tb_send <= 1'b1; end end
    end
endmodule
