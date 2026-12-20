// wfk7_bridge_v2.v (ledger #2125): wfk7_bridge_v1.v (left as it is) with a 4,096-byte FIFO on the grid -> PC side. v1 dropped bytes when the link FIFO (512 bytes) was full; the card showed it on the Y read-out of 512 frames (about 2,060 bytes) in the serial buffer suite.
// wfk7_bridge_v1.v (ledger #2122): the glue between the JTAG byte link of the Kintex card (s-core/fpga/jtag_link_v2.v) and the UNCHANGED wirefab grid, which still speaks serial.
// PC -> grid: one holding byte (the link hands a byte every RXGAP clocks; RXGAP must be longer than one serial byte, 10 * CPB clocks, so one holding register is enough) and board_uart_tx.
// grid -> PC: board_uart_rx, the byte goes to the link's transmit side when the link is not busy.
// `lost` is set and stays set if a byte had to be dropped (RXGAP too short, or the link busy): the top shows it on a LED.
`default_nettype none
module wfk7_bridge_v2 #(parameter integer CPB = 434) (
    input  wire       clk, input wire rst,
    input  wire [7:0] rb_data, input wire rb_valid,
    output reg  [7:0] tb_data, output reg tb_send, input wire tb_busy,
    output wire       ser_to_grid, input wire ser_from_grid,
    output wire       lost
);
    reg lost_rx = 1'b0, lost_tx = 1'b0; assign lost = lost_rx | lost_tx; reg have = 1'b0; reg [7:0] hold = 8'h00; reg st = 1'b0; wire txb;
    board_uart_tx #(.CPB(CPB)) utx (.clk(clk), .start(st), .data(hold), .tx(ser_to_grid), .busy(txb));
    always @(posedge clk) begin
        st <= 1'b0;
        if (rst) begin have <= 1'b0; lost_rx <= 1'b0; end
        else begin
            if (rb_valid) begin if (have) lost_rx <= 1'b1; else begin hold <= rb_data; have <= 1'b1; end end
            if (have && !txb && !st && !rb_valid) begin st <= 1'b1; have <= 1'b0; end
        end
    end
    reg rq = 1'b1; always @(posedge clk) rq <= ser_from_grid;
    wire rv; wire [7:0] rd;
    board_uart_rx #(.CPB(CPB)) urx (.clk(clk), .rx(rq), .valid(rv), .data(rd));
    reg [7:0] f [0:4095]; reg [12:0] fw = 13'd0, fr = 13'd0; wire fe = (fw == fr); wire ff = ((fw - fr) >= 13'd4095);
    reg [7:0] fq = 8'h00; reg pend = 1'b0;
    always @(posedge clk) begin
        tb_send <= 1'b0;
        if (rst) begin lost_tx <= 1'b0; fw <= 13'd0; fr <= 13'd0; pend <= 1'b0; end
        else begin
            if (rv) begin if (ff) lost_tx <= 1'b1; else begin f[fw[11:0]] <= rd; fw <= fw + 13'd1; end end
            // read one byte out (registered RAM read), then hand it to the link when it is not busy
            if (!pend && !fe && !tb_send) begin fq <= f[fr[11:0]]; pend <= 1'b1; end
            else if (pend && !tb_busy) begin tb_data <= fq; tb_send <= 1'b1; fr <= fr + 13'd1; pend <= 1'b0; end
        end
    end
endmodule
