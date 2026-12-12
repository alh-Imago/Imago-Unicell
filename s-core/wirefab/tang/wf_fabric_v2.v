// wf_fabric_v2 - the wirefab v2 hex fabric: W x H wf_cell_v2 plus two sources A and B, one
// compute cell F (ports on faces 3 and 4) and one sink S, at fixed positions. Used by the Tang
// top. Same layout and wiring as rtl/tb_wirefab_v2.v. Cells are indexed (q, r), face f of
// (q, r) meets face (f+3)%6 of its neighbour; faces 0..5 = (+1,0) (+1,-1) (0,-1) (-1,0) (-1,+1) (0,+1).
`include "wf_ports_v2.vh"
module wf_fabric_v2 #(parameter W = 12, H = 8, N = 33, STALL = 0,
                      AQ = 1, AR = 2, BQ = 1, BR = 5, FQ = 6, FR = 3, SQ = 10, SR = 3)
  (input clk, input rst, input halt, input clr_all,
   input go_a, input go_b, input go_f, input start, input ab_a, input ab_b, input ab_f,
   input arm_fa, input arm_fb, input arm_s, input cfg_we,
   input [N-1:0] word_a, input [N-1:0] word_b, input [7:0] cfg_tto, input [7:0] cfg_ttn,
   output lk_a, output lk_b, output lk_f, output got_fa, output got_fb, output hdr_s, output dn_s,
   output [N-1:0] word_s, output leak_any);
  localparam NC = W * H;
  wire [NC-1:0] leak;
  assign leak_any = |leak;
  wire fl_a, dn_a, fl_b, dn_b, fl_f;
  genvar q, r, f;
  generate
  for (r = 0; r < H; r = r + 1) begin: gr
    for (q = 0; q < W; q = q + 1) begin: gq
      localparam C = r * W + q;
      wire [5:0] o_wv, o_bt, o_dv, o_dd, o_dt, o_rdy;
      wire [5:0] i_wv, i_bt, i_dv, i_dd, i_dt, i_rdy;
      for (f = 0; f < 6; f = f + 1) begin: gf
        localparam integer DQ = (f==0) ? 1 : (f==1) ? 1 : (f==2) ? 0 : (f==3) ? -1 : (f==4) ? -1 : 0;
        localparam integer DR = (f==0) ? 0 : (f==1) ? -1 : (f==2) ? -1 : (f==3) ? 0 : (f==4) ? 1 : 1;
        localparam integer NQ = q + DQ, NR = r + DR, OF = (f + 3) % 6;
        if (NQ >= 0 && NQ < W && NR >= 0 && NR < H) begin: nb
          assign i_wv[f]  = gr[NR].gq[NQ].o_wv[OF];   assign i_bt[f]  = gr[NR].gq[NQ].o_bt[OF];
          assign i_dv[f]  = gr[NR].gq[NQ].o_dv[OF];   assign i_dd[f]  = gr[NR].gq[NQ].o_dd[OF];
          assign i_dt[f]  = gr[NR].gq[NQ].o_dt[OF];   assign i_rdy[f] = gr[NR].gq[NQ].o_rdy[OF];
        end else begin: nn
          assign i_wv[f] = 1'b0; assign i_bt[f] = 1'b0; assign i_dv[f] = 1'b0;
          assign i_dd[f] = 1'b0; assign i_dt[f] = 1'b0; assign i_rdy[f] = 1'b0;
        end
      end
`define CONN2 \
        .clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), \
        .wv_i(i_wv), .bt_i(i_bt), .dv_i(i_dv), .dd_i(i_dd), .dt_i(i_dt), .rdy_i(i_rdy), \
        .wv_o(o_wv), .bt_o(o_bt), .dv_o(o_dv), .dd_o(o_dd), .dt_o(o_dt), .rdy_o(o_rdy)
      if (q == AQ && r == AR) begin: na
        wf_src_v2 #(.N(N)) u (`CONN2, .go(go_a), .start(start), .abort(ab_a), .word(word_a),
                 .locked(lk_a), .failed(fl_a), .done(dn_a));
        assign leak[C] = 1'b0;
      end else if (q == BQ && r == BR) begin: nbn
        wf_src_v2 #(.N(N)) u (`CONN2, .go(go_b), .start(start), .abort(ab_b), .word(word_b),
                 .locked(lk_b), .failed(fl_b), .done(dn_b));
        assign leak[C] = 1'b0;
      end else if (q == FQ && r == FR) begin: nf
        wf_func_v2 #(.PA(3), .PB(4)) u (`CONN2, .go(go_f), .abort(ab_f), .arm_a(arm_fa), .arm_b(arm_fb),
                 .cfg_we(cfg_we), .cfg_tto(cfg_tto), .cfg_ttn(cfg_ttn),
                 .got_a(got_fa), .got_b(got_fb), .locked(lk_f), .failed(fl_f));
        assign leak[C] = 1'b0;
      end else if (q == SQ && r == SR) begin: ns
        wf_sink_v2 #(.PF(3), .N(N), .STALL(STALL)) u (`CONN2, .arm(arm_s), .hdr(hdr_s), .word(word_s), .done(dn_s));
        assign leak[C] = 1'b0;
      end else begin: wc
        wf_cell_v2 u (`CONN2);
        assign leak[C] = u.mk_v | u.lk | u.m_v | u.s_v;
      end
    end
  end
  endgenerate
endmodule
