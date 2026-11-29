// sc_top_tang_v2.v - the Tang Nano 20K top for the CURRENT dispatcher (sc_block_v10 = sc_sys_v29, host_bridge_v13, blk_cmd_v1, blk_rd_v2; ledger #1629).
//   Made from sc_top_k7_v22.v (left as proven) by replacing exactly three things: the JTAG byte link by the board's UART (uart.v, 115200 baud at 27 MHz, BAUD_DIV 234),
//   the block-RAM far RAM by the SDRAM controller (sdram_ctl.v, 2M words), and the pins (clk, uart, six LEDs, SDRAM).  Blocks, far-RAM arbiter, bridge, status side are the Kintex ones.
//   The old Tang top sc_top_pool15 (sc_sys_v12, host_bridge_v9) is left as proven.  NB defaults to 1: one block, the host does not need the 'O' command.
//   LEDs (active low): 0 heartbeat, 1 a task finished, 2 UART rx, 3 UART tx, 4 launch error or trap, 5 SDRAM initialised.
module sc_top_tang_v2 #(
    parameter NB = 1, parameter S = 1, parameter QD = 16, parameter IMEM_WORDS = 128, parameter DMW = 16, parameter DSH = 256, parameter SHL = 14,
    parameter PROF = 64, parameter LONGEST = 1, parameter FINE = 0, parameter FZ = 1, parameter ULW = 2, parameter NU = 2, parameter MULU = 0, parameter BAUD_DIV = 234
) (
    input  wire       clk,
    input  wire       uart_rx,
    output wire       uart_tx,
    output wire [5:0] led_n,
    output wire       O_sdram_clk, O_sdram_cke, O_sdram_cs_n, O_sdram_ras_n, O_sdram_cas_n, O_sdram_wen_n,
    output wire [3:0] O_sdram_dqm,
    output wire [10:0] O_sdram_addr,
    output wire [1:0] O_sdram_ba,
    inout  wire [31:0] IO_sdram_dq
);
    reg [7:0] por = 8'd0;
    wire por_done = (por == 8'hFF);
    always @(posedge clk) if (!por_done) por <= por + 1'b1;
    wire soft_rst; wire [NB-1:0] hold_o; wire [3:0] blk;
    wire [NB-1:0] sel; genvar gi;
    generate for (gi = 0; gi < NB; gi = gi + 1) begin : selg assign sel[gi] = (blk == gi); end endgenerate

    // ---- host bridge signals
    wire c_v; wire [7:0] c_cmd; wire [63:0] c_a;
    wire [32-1:0] m_dh_q;
    wire [1-1:0] m_dh_qv;
    wire [1-1:0] m_dh_busy;
    wire [1-1:0] m_f_busy;
    wire [1-1:0] m_fh_acc;
    wire [1-1:0] m_fh_ackv;
    wire [32-1:0] m_fh_ackd;
    wire [1:0] f_cl, f_dly; wire f_inv, f_reinit, init_done, link_act, act_rx, act_tx;
    wire [7:0] rb_data, tb_data; wire rb_valid, tb_send, tb_busy;
    wire [NB*8-1:0] a_rd_byte; wire [7:0] m_rd_byte = a_rd_byte[blk*8 +: 8]; wire [7:0] rd_cmd; wire [9:0] rd_idx; wire rd_snap, rd_lat;
    wire [NB-1:0] a_led_done, a_led_err, a_led_trap;

    host_bridge_v13 #(.NB(NB), .S(S), .IMEM_WORDS(IMEM_WORDS), .DMW(DMW), .DSH(DSH), .SHL(SHL)) br (
        .clk(clk), .rb_data(rb_data), .rb_valid(rb_valid), .tb_data(tb_data), .tb_send(tb_send), .tb_busy(tb_busy),
        .soft_rst(soft_rst), .hold_o(hold_o), .blk(blk), .dh_q(m_dh_q), .dh_qv(m_dh_qv), .dh_busy(m_dh_busy),
        .f_busy(m_f_busy), .f_init(init_done), .f_cl(f_cl), .f_dly(f_dly), .f_inv(f_inv), .f_reinit(f_reinit),
        .fh_acc(m_fh_acc), .fh_ackv(m_fh_ackv), .fh_ackd(m_fh_ackd),
        .act_rx(act_rx), .act_tx(act_tx),
        .rd_byte(m_rd_byte), .rd_cmd(rd_cmd), .rd_idx(rd_idx), .rd_snap(rd_snap), .rd_lat(rd_lat),
        .c_v(c_v), .c_cmd(c_cmd), .c_a(c_a));

    // ---- UART byte link (replaces the JTAG link of the Kintex top)
    uart_rx #(.DIV(BAUD_DIV)) urx (.clk(clk), .rx(uart_rx), .data(rb_data), .valid(rb_valid));
    uart_tx #(.DIV(BAUD_DIV)) utx (.clk(clk), .data(tb_data), .send(tb_send), .tx(uart_tx), .busy(tb_busy));
    assign link_act = act_rx | act_tx;

    wire [31:0] arb_ack_d; wire f_req_v, f_req_we, f_req_rdy, f_ack_v; wire [20:0] f_req_a; wire [31:0] f_req_wd, f_ack_d; wire ctl_busy;
    // ---- the blocks and the muxes that route the selected block's status to the bridge
    wire [NB*(32)-1:0] a_dh_q;
    wire [NB*(1)-1:0] a_dh_qv;
    wire [NB*(1)-1:0] a_dh_busy;
    wire [NB*(32)-1:0] a_q_start;
    wire [NB*(32)-1:0] a_q_end;
    wire [NB*(32)-1:0] a_q_a0;
    wire [NB*(32)-1:0] a_q_arr;
    wire [NB*(1)-1:0] a_q_trap;
    wire [NB*(2)-1:0] a_q_state;
    wire [NB*(6)-1:0] a_q_slot;
    wire [NB*(25)-1:0] a_q_pred;
    wire [NB*(32)-1:0] a_o_cyc;
    wire [NB*(32)-1:0] a_o_done;
    wire [NB*(32)-1:0] a_o_lerr;
    wire [NB*(32)-1:0] a_o_disp;
    wire [NB*(64)-1:0] a_o_busy;
    wire [NB*(64)-1:0] a_o_blocked;
    wire [NB*(64)-1:0] a_o_tail;
    wire [NB*(64)-1:0] a_o_search;
    wire [NB*(S)-1:0] a_o_busy_l;
    wire [NB*(32*S)-1:0] a_st_sl;
    wire [NB*(16)-1:0] a_st_qc;
    wire [NB*(16)-1:0] a_st_qb;
    wire [NB*(40*S)-1:0] a_st_bs;
    wire [NB*(3)-1:0] a_q_cause;
    wire [NB*(16)-1:0] a_q_taddr;
    wire [NB*(1)-1:0] a_f_busy;
    wire [NB*(1)-1:0] a_f_done;
    wire [NB*(1)-1:0] a_f_ign;
    wire [NB*(3)-1:0] a_f_err;
    wire [NB*(32)-1:0] a_f_moved;
    wire [NB*(32)-1:0] a_f_clocks;
    wire [NB*(1)-1:0] a_s_busy;
    wire [NB*(1)-1:0] a_s_done;
    wire [NB*(4)-1:0] a_s_err;
    wire [NB*(16)-1:0] a_s_steps;
    wire [NB*(32)-1:0] a_s_tag;
    wire [NB*(32)-1:0] a_s_clk;
    wire [NB*(32)-1:0] a_s_cclk;
    wire [NB*(32)-1:0] a_s_wclk;
    wire [NB*(21)-1:0] a_s_pcc;
    wire [NB*(4)-1:0] a_s_opc;
    wire [NB*(1)-1:0] a_fh_acc;
    wire [NB*(1)-1:0] a_fh_ackv;
    wire [NB*(32)-1:0] a_fh_ackd;
    wire [NB-1:0]    a_req_v, a_req_we, a_req_rdy, a_ack_v;
    wire [NB*21-1:0] a_req_a; wire [NB*32-1:0] a_req_wd;
    generate for (gi = 0; gi < NB; gi = gi + 1) begin : blocks
        wire rst_i = !por_done | (soft_rst & sel[gi]);
                wire l_h_push;
        wire [15:0] l_h_tid;
        wire [15:0] l_h_code;
        wire [2:0] l_h_lw;
        wire l_h_crit;
        wire [5:0] l_h_prog;
        wire l_imem_we;
        wire [15:0] l_imem_wa;
        wire [31:0] l_imem_wd;
        wire [15:0] l_q_tid;
        wire l_d_we;
        wire l_rg_we;
        wire [5:0] l_rg_prog;
        wire [15:0] l_rg_cbase;
        wire [15:0] l_rg_clen;
        wire [15:0] l_rg_dlen;
        wire l_rs_we;
        wire [5:0] l_rs_prog;
        wire [15:0] l_rs_base;
        wire [15:0] l_rs_len;
        wire l_lb_we;
        wire [15:0] l_lb_base;
        wire [15:0] l_lb_len;
        wire l_dh_we;
        wire l_dh_rd;
        wire [15:0] l_dh_a;
        wire [31:0] l_dh_wd;
        wire l_f_start;
        wire [1:0] l_f_dir;
        wire [15:0] l_f_near;
        wire [20:0] l_f_far;
        wire [15:0] l_f_cnt;
        wire [20:0] l_f_lbase;
        wire [21:0] l_f_llen;
        wire l_s_start;
        wire [20:0] l_s_addr;
        wire l_fh_v;
        wire l_fh_we;
        wire [20:0] l_fh_a;
        wire [31:0] l_fh_wd;
        blk_cmd_v1 cm (.clk(clk), .sel(sel[gi]), .c_v(c_v), .c_cmd(c_cmd), .c_a(c_a), .fh_acc(a_fh_acc[gi*(1) +: (1)]),
            .h_push(l_h_push), .h_tid(l_h_tid), .h_code(l_h_code), .h_lw(l_h_lw), .h_crit(l_h_crit), .h_prog(l_h_prog), .imem_we(l_imem_we), .imem_wa(l_imem_wa), .imem_wd(l_imem_wd), .q_tid(l_q_tid), .d_we(l_d_we), .rg_we(l_rg_we), .rg_prog(l_rg_prog), .rg_cbase(l_rg_cbase), .rg_clen(l_rg_clen), .rg_dlen(l_rg_dlen), .rs_we(l_rs_we), .rs_prog(l_rs_prog), .rs_base(l_rs_base), .rs_len(l_rs_len), .lb_we(l_lb_we), .lb_base(l_lb_base), .lb_len(l_lb_len), .dh_we(l_dh_we), .dh_rd(l_dh_rd), .dh_a(l_dh_a), .dh_wd(l_dh_wd), .f_start(l_f_start), .f_dir(l_f_dir), .f_near(l_f_near), .f_far(l_f_far), .f_cnt(l_f_cnt), .f_lbase(l_f_lbase), .f_llen(l_f_llen), .s_start(l_s_start), .s_addr(l_s_addr), .fh_v(l_fh_v), .fh_we(l_fh_we), .fh_a(l_fh_a), .fh_wd(l_fh_wd));
sc_block_v10 #(.MULU(MULU), .S(S), .QD(QD), .IMEM_WORDS(IMEM_WORDS), .DMW(DMW), .DSH(DSH), .SHL(SHL), .PROF(PROF), .LONGEST(LONGEST), .FINE(FINE), .FZ(FZ), .ULW(ULW), .NU(NU)) b (
            .clk(clk), .rst(rst_i), .hold(hold_o[gi]),
            .b_h_push(l_h_push),
            .b_imem_we(l_imem_we),
            .b_rg_we(l_rg_we),
            .b_rs_we(l_rs_we),
            .b_lb_we(l_lb_we),
            .b_dh_we(l_dh_we),
            .b_dh_rd(l_dh_rd),
            .b_f_start(l_f_start),
            .d_we(l_d_we),
            .fh_v(l_fh_v),
            .hs_start(l_s_start),
            .b_h_tid(l_h_tid),
            .b_h_code(l_h_code),
            .b_h_lw(l_h_lw),
            .b_h_crit(l_h_crit),
            .b_h_prog(l_h_prog),
            .b_imem_wa(l_imem_wa),
            .b_imem_wd(l_imem_wd),
            .q_tid(l_q_tid),
            .b_rg_prog(l_rg_prog),
            .b_rg_cbase(l_rg_cbase),
            .b_rg_clen(l_rg_clen),
            .b_rg_dlen(l_rg_dlen),
            .b_lb_base(l_lb_base),
            .b_lb_len(l_lb_len),
            .b_rs_prog(l_rs_prog),
            .b_rs_base(l_rs_base),
            .b_rs_len(l_rs_len),
            .b_dh_a(l_dh_a),
            .b_dh_wd(l_dh_wd),
            .b_f_dir(l_f_dir),
            .b_f_near(l_f_near),
            .b_f_far(l_f_far),
            .b_f_cnt(l_f_cnt),
            .d_lbase(l_f_lbase),
            .d_llen(l_f_llen),
            .fh_we(l_fh_we),
            .fh_a(l_fh_a),
            .fh_wd(l_fh_wd),
            .hs_addr(l_s_addr),
            .init_done(init_done),
            .dh_q(a_dh_q[gi*(32) +: (32)]),
            .dh_qv(a_dh_qv[gi*(1) +: (1)]),
            .dh_busy(a_dh_busy[gi*(1) +: (1)]),
            .q_start(a_q_start[gi*(32) +: (32)]),
            .q_end(a_q_end[gi*(32) +: (32)]),
            .q_a0(a_q_a0[gi*(32) +: (32)]),
            .q_arr(a_q_arr[gi*(32) +: (32)]),
            .q_trap(a_q_trap[gi*(1) +: (1)]),
            .q_state(a_q_state[gi*(2) +: (2)]),
            .q_slot(a_q_slot[gi*(6) +: (6)]),
            .q_pred(a_q_pred[gi*(25) +: (25)]),
            .o_cyc(a_o_cyc[gi*(32) +: (32)]),
            .o_done(a_o_done[gi*(32) +: (32)]),
            .o_lerr(a_o_lerr[gi*(32) +: (32)]),
            .o_disp(a_o_disp[gi*(32) +: (32)]),
            .o_busy(a_o_busy[gi*(64) +: (64)]),
            .o_blocked(a_o_blocked[gi*(64) +: (64)]),
            .o_tail(a_o_tail[gi*(64) +: (64)]),
            .o_search(a_o_search[gi*(64) +: (64)]),
            .o_busy_l(a_o_busy_l[gi*(S) +: (S)]),
            .st_sl(a_st_sl[gi*(32*S) +: (32*S)]),
            .st_qc(a_st_qc[gi*(16) +: (16)]),
            .st_qb(a_st_qb[gi*(16) +: (16)]),
            .st_bs(a_st_bs[gi*(40*S) +: (40*S)]),
            .q_cause(a_q_cause[gi*(3) +: (3)]),
            .q_taddr(a_q_taddr[gi*(16) +: (16)]),
            .f_busy(a_f_busy[gi*(1) +: (1)]),
            .f_done(a_f_done[gi*(1) +: (1)]),
            .f_ign(a_f_ign[gi*(1) +: (1)]),
            .f_err(a_f_err[gi*(3) +: (3)]),
            .f_moved(a_f_moved[gi*(32) +: (32)]),
            .f_clocks(a_f_clocks[gi*(32) +: (32)]),
            .s_busy(a_s_busy[gi*(1) +: (1)]),
            .s_done(a_s_done[gi*(1) +: (1)]),
            .s_err(a_s_err[gi*(4) +: (4)]),
            .s_steps(a_s_steps[gi*(16) +: (16)]),
            .s_tag(a_s_tag[gi*(32) +: (32)]),
            .s_clk(a_s_clk[gi*(32) +: (32)]),
            .s_cclk(a_s_cclk[gi*(32) +: (32)]),
            .s_wclk(a_s_wclk[gi*(32) +: (32)]),
            .s_pcc(a_s_pcc[gi*(21) +: (21)]),
            .s_opc(a_s_opc[gi*(4) +: (4)]),
            .fh_acc(a_fh_acc[gi*(1) +: (1)]),
            .fh_ackv(a_fh_ackv[gi*(1) +: (1)]),
            .fh_ackd(a_fh_ackd[gi*(32) +: (32)]),
            .req_v(a_req_v[gi]), .req_we(a_req_we[gi]), .req_a(a_req_a[gi*21 +: 21]), .req_wd(a_req_wd[gi*32 +: 32]),
            .req_rdy(a_req_rdy[gi]), .ack_v(a_ack_v[gi]), .ack_d(arb_ack_d));
        blk_rd_v2 #(.S(S)) rd (.clk(clk), .cmd(rd_cmd), .idx(rd_idx), .snap(rd_snap & sel[gi]), .lat(rd_lat & sel[gi]), .hold(hold_o[gi]), .f_init(init_done),
            .q_start(a_q_start[gi*(32) +: (32)]),
            .q_end(a_q_end[gi*(32) +: (32)]),
            .q_a0(a_q_a0[gi*(32) +: (32)]),
            .q_arr(a_q_arr[gi*(32) +: (32)]),
            .q_trap(a_q_trap[gi*(1) +: (1)]),
            .q_state(a_q_state[gi*(2) +: (2)]),
            .q_slot(a_q_slot[gi*(6) +: (6)]),
            .q_pred(a_q_pred[gi*(25) +: (25)]),
            .o_cyc(a_o_cyc[gi*(32) +: (32)]),
            .o_done(a_o_done[gi*(32) +: (32)]),
            .o_lerr(a_o_lerr[gi*(32) +: (32)]),
            .o_disp(a_o_disp[gi*(32) +: (32)]),
            .o_busy(a_o_busy[gi*(64) +: (64)]),
            .o_blocked(a_o_blocked[gi*(64) +: (64)]),
            .o_tail(a_o_tail[gi*(64) +: (64)]),
            .o_search(a_o_search[gi*(64) +: (64)]),
            .o_busy_l(a_o_busy_l[gi*(S) +: (S)]),
            .st_sl(a_st_sl[gi*(32*S) +: (32*S)]),
            .st_qc(a_st_qc[gi*(16) +: (16)]),
            .st_qb(a_st_qb[gi*(16) +: (16)]),
            .st_bs(a_st_bs[gi*(40*S) +: (40*S)]),
            .q_cause(a_q_cause[gi*(3) +: (3)]),
            .q_taddr(a_q_taddr[gi*(16) +: (16)]),
            .f_busy(a_f_busy[gi*(1) +: (1)]),
            .f_done(a_f_done[gi*(1) +: (1)]),
            .f_ign(a_f_ign[gi*(1) +: (1)]),
            .f_err(a_f_err[gi*(3) +: (3)]),
            .f_moved(a_f_moved[gi*(32) +: (32)]),
            .f_clocks(a_f_clocks[gi*(32) +: (32)]),
            .s_busy(a_s_busy[gi*(1) +: (1)]),
            .s_done(a_s_done[gi*(1) +: (1)]),
            .s_err(a_s_err[gi*(4) +: (4)]),
            .s_steps(a_s_steps[gi*(16) +: (16)]),
            .s_tag(a_s_tag[gi*(32) +: (32)]),
            .s_clk(a_s_clk[gi*(32) +: (32)]),
            .s_cclk(a_s_cclk[gi*(32) +: (32)]),
            .s_wclk(a_s_wclk[gi*(32) +: (32)]),
            .s_pc(a_s_pcc[gi*(21) +: (21)]),
            .s_op(a_s_opc[gi*(4) +: (4)]),
            .rbyte(a_rd_byte[gi*8 +: 8]));
        assign a_led_done[gi] = |a_o_done[gi*(32) +: (32)];
        assign a_led_err[gi]  = |a_o_lerr[gi*(32) +: (32)];
        assign a_led_trap[gi] = a_q_trap[gi*(1) +: (1)];
    end endgenerate
    assign m_dh_q = a_dh_q[blk*(32) +: (32)];
    assign m_dh_qv = a_dh_qv[blk*(1) +: (1)];
    assign m_dh_busy = a_dh_busy[blk*(1) +: (1)];
    assign m_f_busy = a_f_busy[blk*(1) +: (1)];
    assign m_fh_acc = a_fh_acc[blk*(1) +: (1)];
    assign m_fh_ackv = a_fh_ackv[blk*(1) +: (1)];
    assign m_fh_ackd = a_fh_ackd[blk*(32) +: (32)];

    // ---- far RAM: one RAM, one arbiter
    far_arb #(.NB(NB)) arb (.clk(clk), .rst(!por_done), .req_v(a_req_v), .req_we(a_req_we), .req_a(a_req_a), .req_wd(a_req_wd),
        .req_rdy(a_req_rdy), .ack_v(a_ack_v), .ack_d(arb_ack_d), .f_req_v(f_req_v), .f_req_we(f_req_we), .f_req_a(f_req_a), .f_req_wd(f_req_wd),
        .f_req_rdy(f_req_rdy), .f_ack_v(f_ack_v), .f_ack_d(f_ack_d));
    sdram_ctl ctl (
        .clk(clk), .rst(!por_done), .cfg_cl(f_cl), .cfg_dly(f_dly), .cfg_inv(f_inv), .reinit(f_reinit),
        .req_v(f_req_v), .req_we(f_req_we), .req_a(f_req_a), .req_wd(f_req_wd), .req_rdy(f_req_rdy), .ack_v(f_ack_v), .ack_d(f_ack_d),
        .init_done(init_done), .busy(ctl_busy),
        .O_sdram_clk(O_sdram_clk), .O_sdram_cke(O_sdram_cke), .O_sdram_cs_n(O_sdram_cs_n), .O_sdram_ras_n(O_sdram_ras_n), .O_sdram_cas_n(O_sdram_cas_n), .O_sdram_wen_n(O_sdram_wen_n),
        .O_sdram_dqm(O_sdram_dqm), .O_sdram_addr(O_sdram_addr), .O_sdram_ba(O_sdram_ba), .IO_sdram_dq(IO_sdram_dq));

    reg [25:0] hb = 0;
    always @(posedge clk) hb <= hb + 1'b1;
    assign led_n = ~{init_done, a_led_err[blk] | a_led_trap[blk], act_tx, act_rx, a_led_done[blk], hb[25]};
endmodule
