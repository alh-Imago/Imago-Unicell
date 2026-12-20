// wfk7_top_v2.v (ledger #2125): wfk7_top_v1.v (left as it is) with wfk7_bridge_v2 (FIFO on the grid -> PC side)
// wfk7_top_v1.v (ledger #2122): the wirefab plugboard grid on the Kintex-7 card (YPCB-00338-1P1, XC7K480T).  The grid (board_top_wfgrid, made by tang/gen_grid_v36.py) is UNCHANGED:
// its serial port is fed through wfk7_bridge_v1 from the JTAG byte link jtag_link_v2 (BSCANE2, user register 1), because the card has no serial port.  50 MHz clock, three LEDs.
// CPB = 434 gives the grid the same 115,200 baud it has on the Tang; RXGAP must exceed one serial byte (10 * CPB = 4,340 clocks).
// LEDs (active high, as the S-Core builds showed): led0 heartbeat of the grid, led1 JTAG link in use, led2 a fault: the grid's error flag, or a byte lost in the bridge.
`default_nettype none
module wfk7_top_v2 #(parameter integer CPB = 434, parameter integer RXGAP = 4400, parameter integer JK = 32) (
    input  wire       SYS_CLK,
    output wire [2:0] led
);
    wire clk = SYS_CLK;
    reg [7:0] por = 8'd0; wire por_done = (por == 8'hFF); always @(posedge clk) if (!por_done) por <= por + 1'b1;
    wire j_drck, j_capture, j_shift, j_sel, j_tdi, j_tdo;
    BSCANE2 #(.JTAG_CHAIN(1)) bscan (.CAPTURE(j_capture), .DRCK(j_drck), .RESET(), .RUNTEST(), .SEL(j_sel), .SHIFT(j_shift), .TCK(), .TDI(j_tdi), .TMS(), .UPDATE(), .TDO(j_tdo));
    wire [7:0] rb_data, tb_data; wire rb_valid, tb_send, tb_busy, link_act;
    jtag_link_v2 #(.K(JK), .RXGAP(RXGAP)) jl (.clk(clk), .rst(!por_done), .j_drck(j_drck), .j_capture(j_capture), .j_shift(j_shift), .j_sel(j_sel), .j_tdi(j_tdi), .j_tdo(j_tdo),
        .rb_data(rb_data), .rb_valid(rb_valid), .tb_data(tb_data), .tb_send(tb_send), .tb_busy(tb_busy), .act(link_act));
    wire to_grid, from_grid, lost;
    wfk7_bridge_v2 #(.CPB(CPB)) br (.clk(clk), .rst(!por_done), .rb_data(rb_data), .rb_valid(rb_valid), .tb_data(tb_data), .tb_send(tb_send), .tb_busy(tb_busy),
        .ser_to_grid(to_grid), .ser_from_grid(from_grid), .lost(lost));
    wire l0n, l1n, l2n, l3n;
    board_top_wfgrid #(.CPB(CPB)) grid (.BOARD_CLK(clk), .UART_RX(to_grid), .UART_TX(from_grid), .LED0_N(l0n), .LED1_N(l1n), .LED2_N(l2n), .LED3_N(l3n));
    reg [24:0] hbk = 0; always @(posedge clk) hbk <= hbk + 1'b1;
    assign led[0] = ~l0n; assign led[1] = link_act; assign led[2] = ~l2n | lost;
endmodule
