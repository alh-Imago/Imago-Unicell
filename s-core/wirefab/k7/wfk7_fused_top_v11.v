// wfk7_fused_top_v11.v (ledger #2215): wfk7_fused_top_v10.v (left as it ran on the card, #2214) with the TIME-CODE front end wf_hexn_gps_v3 and the S-Core job gps_filter_v3.s (image fused_image_v4.py: IN_BASE 813, LEN_A 806, OUT_BASE 4096, SCRIPT_A 256). The grid is the same as wfgps (gen_grid_v53, same options).
// wfk7_fused_top_v10.v (ledger #2211): wfk7_fused_top_v9.v (left as it ran on the card, #2202) for the GPS CHAIN build: the Hex-N layer sits behind the GPS front end wf_hexn_gps_v2 (KEYALL 1: every fix is keyed class 0 and routed to the S-Core), the S-Core runs programs/gps_filter_v2.s from the image of fused_image_v3.py (IN_BASE 806, LEN_A 799, OUT_BASE 4096, SCRIPT_A 256, one answer word). Grid from tang/gen_grid_v53.py with the options of tang/wfgps_sim_v1.py.
// wfk7_fused_top_v9.v (ledger #2200): wfk7_fused_top_v8.v (left as it ran) with the REAL Hex-N detector layer (wf_hexn_adapter_v2: 3 detectors over 18 wires, power-up settings: class 0 = wires 0-3, class 1 = wires 4-7, class 2 = wires 8-11, threshold 25 (a detector reaches with 3 of its 4 wires set; 4 of 4 gives the longer burst), no negative weights; NONE = 15). Grid from tang/gen_grid_v53.py ... --ram10 --rsel 4 --rmem 0x10 --scret --loop 0 --ports 113,16 --ports2 10,9. Hex-N files: rtl/hexn_l1/*.v.
// wfk7_fused_top_v8.v (ledger #2191): wfk7_fused_top_v7.v (left as it ran on the card, #2185) with wf_det_adapter_v4 (a new window is always taken) for the ROUTE MEMORY build: grid from tang/gen_grid_v51.py ... --ports2 10,9 --loop 0 --loopclk --rmem 0x10.
// wfk7_fused_top_v8.v (ledger #2182): wfk7_fused_top_v6.v (left as it ran on the card, #2174) for the GRID-SIDE STREAM LOOP build: grid from tang/gen_grid_v49.py ... --ports2 10,9 --loop 0 (command h) and the detector adapter wf_det_adapter_v4 (key frame, then the word frame).
// wfk7_fused_top_v8.v (ledger #2173): wfk7_fused_top_v5.v (left as it ran on the card, #2172) with the detector adapter wf_det_adapter_v4: the bank can be loaded at run time by setup frames through the grid (same grid as v5: gen_grid_v48 --ports2 10,9).
// wfk7_fused_top_v8.v (ledger #2171): wfk7_fused_top_v4.v (left as is) for the DETECTOR-IN-FRONT build: grid from tang/gen_grid_v48.py ... --ports 113,16 --ports2 10,9 (second port pair, command g) with the toy detector adapter rtl/wf_det_adapter_v4.v (12 coded wires, 3 classes, weights from tang/wfdet_teach_v1.py seed 2170) on the ad2 ports; the S-Core and its adapter are kept as in v4.
// wfk7_fused_top_v8.v (ledger #2157): wfk7_fused_top_v3.v (left as it ran on the card, #2152) for the JOB SEQUENCING build: grid from tang/gen_grid_v44.py ... --auto (return table, command b), S-Core top sc_top_k7_fused_v4 (adapter v3: input accepted while the previous result is still going out).
// wfk7_fused_top_v8.v (ledger #2151): wfk7_fused_top_v2.v (left as it ran on the card, #2150) for the AUTONOMOUS RETURN build: grid made by tang/gen_grid_v42.py ... --auto (input ad_res_i = the adapter's res_ready).
// wfk7_fused_top_v8.v (ledger #2149): wfk7_fused_top_v1.v (left as it ran on the card, #2147) for the STREAM build: grid made by tang/gen_grid_v41.py --ports 113,16 --stream --sharedbuf, S-Core top sc_top_k7_fused_v4 (made by fpga/make_fused_top_v2.py) with the stream adapter wf_sc_adapter_v2 (N words in, N words out, up to 32). Was: the FIRST FUSED BUILD (#2146): the wirefab (16 x 8 plugboard grid made by tang/gen_grid_v40.py --ports 113,16) and the S-Core (2 blocks x 8 slices, fusion units of 32 lanes, 2 per block,
// 1024 code words = the proven ht2s8u32n2i1024 recipe, top made by fpga/make_fused_top_v1.py from the proven sc_top_k7_v23) in ONE chip, joined by the adapter wf_sc_adapter_v1 (the grid's DATA IN sink bits go into the S-Core far RAM,
// the tail starts the batch, the answer comes out of the grid's DATA OUT source). Two JTAG byte links, because there is one cable: the S-Core stays on USER1 (IR 0x02, its tools unchanged), the wirefab is on USER2 (IR 0x03).
// 50 MHz clock, three LEDs: led0 = heartbeat, led1 = a link in use or an S-Core block done, led2 = a fault (the grid's error flag, a byte lost in the bridge, an S-Core error or trap, or an adapter error code).
`default_nettype none
module wfk7_fused_top_v11 #(parameter integer CPB = 434, parameter integer RXGAP = 4400, parameter integer JK = 32,
    parameter [20:0] IN_BASE = 21'd813, parameter [20:0] LEN_A = 21'd806, parameter [20:0] OUT_BASE = 21'd4096, parameter [20:0] SCRIPT_A = 21'd256, parameter integer OUTMAX = 32) (
    input  wire       SYS_CLK,
    output wire [2:0] led
);
    wire clk = SYS_CLK;
    reg [7:0] por = 8'd0; wire por_done = (por == 8'hFF); always @(posedge clk) if (!por_done) por <= por + 1'b1;
    // ---- the wirefab: JTAG user register 2 -> byte link -> serial bridge -> grid
    wire j_drck, j_capture, j_shift, j_sel, j_tdi, j_tdo;
    BSCANE2 #(.JTAG_CHAIN(2)) bscan2 (.CAPTURE(j_capture), .DRCK(j_drck), .RESET(), .RUNTEST(), .SEL(j_sel), .SHIFT(j_shift), .TCK(), .TDI(j_tdi), .TMS(), .UPDATE(), .TDO(j_tdo));
    wire [7:0] rb_data, tb_data; wire rb_valid, tb_send, tb_busy, link_act;
    jtag_link_v2 #(.K(JK), .RXGAP(RXGAP)) jl2 (.clk(clk), .rst(!por_done), .j_drck(j_drck), .j_capture(j_capture), .j_shift(j_shift), .j_sel(j_sel), .j_tdi(j_tdi), .j_tdo(j_tdo),
        .rb_data(rb_data), .rb_valid(rb_valid), .tb_data(tb_data), .tb_send(tb_send), .tb_busy(tb_busy), .act(link_act));
    wire to_grid, from_grid, lost;
    wfk7_bridge_v2 #(.CPB(CPB)) br (.clk(clk), .rst(!por_done), .rb_data(rb_data), .rb_valid(rb_valid), .tb_data(tb_data), .tb_send(tb_send), .tb_busy(tb_busy),
        .ser_to_grid(to_grid), .ser_from_grid(from_grid), .lost(lost));
    wire k_vld, k_bit, k_tail, in_ready, o_bit, o_tail, o_adv, run_start;
    wire l0n, l1n, l2n, l3n;
    // ---- the detector (toy bank, 3 classes over 12 wires), on the second port pair
    wire d_vld, d_bit, d_tail, d_in_ready, d_o_bit, d_o_tail, d_o_adv, d_res; wire [15:0] d_nwin, d_ncfg, d_nbad;
    wf_hexn_gps_v3 #(.K(3), .KEYALL(1), .NB(18), .AW(7), .PRE(1), .PWP({18'h00F00, 18'h000F0, 18'h0000F}), .PWN(54'd0), .PTHR({7'd25, 7'd25, 7'd25}))
        det (.clk(clk), .rst(!por_done), .in_vld(d_vld), .in_bit(d_bit), .in_tail(d_tail), .in_ready(d_in_ready), .out_rewind(run_start), .out_adv(d_o_adv), .out_bit(d_o_bit), .out_tail(d_o_tail), .res_ready(d_res), .n_win(d_nwin), .n_cfg(d_ncfg), .n_bad(d_nbad));
    board_top_wfgrid #(.CPB(CPB)) grid (.BOARD_CLK(clk), .UART_RX(to_grid), .UART_TX(from_grid), .LED0_N(l0n), .LED1_N(l1n), .LED2_N(l2n), .LED3_N(l3n),
        .ad_k_vld(k_vld), .ad_k_bit(k_bit), .ad_k_tail(k_tail), .ad_in_ready(in_ready), .ad_out_bit(o_bit), .ad_out_tail(o_tail), .ad_out_adv(o_adv), .ad_run_start(run_start), .ad_res_i(ad_res_ready),
        .ad2_k_vld(d_vld), .ad2_k_bit(d_bit), .ad2_k_tail(d_tail), .ad2_in_ready(d_in_ready), .ad2_out_bit(d_o_bit), .ad2_out_tail(d_o_tail), .ad2_out_adv(d_o_adv), .ad2_res_i(d_res));
    // ---- the S-Core (its own JTAG link on USER1 is inside) with the adapter
    wire [2:0] sled; wire ad_busy, ad_res_ready; wire [3:0] ad_err; wire [15:0] ad_in_words;
    sc_top_k7_fused_v4 #(.IN_BASE(IN_BASE), .LEN_A(LEN_A), .OUT_BASE(OUT_BASE), .SCRIPT_A(SCRIPT_A), .OUTMAX(OUTMAX), .NB(2), .S(8), .QD(16), .IMEM_WORDS(1024), .DMW(16), .DSH(256), .SHL(14), .FZ(1), .ULW(5), .NU(2), .MULU(6), .FAR_AW(16), .JK(32), .RXGAP(512))
        sc (.SYS_CLK(clk), .led(sled), .in_vld(k_vld), .in_bit(k_bit), .in_tail(k_tail), .in_ready(in_ready), .out_rewind(run_start), .out_adv(o_adv), .out_bit(o_bit), .out_tail(o_tail),
            .ad_busy(ad_busy), .ad_res_ready(ad_res_ready), .ad_err(ad_err), .ad_in_words(ad_in_words));
    assign led[0] = sled[1];                       // heartbeat of the S-Core
    assign led[1] = link_act | sled[2];            // either link in use, or an S-Core block done
    assign led[2] = ~l2n | lost | sled[0] | (ad_err != 4'd0);
endmodule
