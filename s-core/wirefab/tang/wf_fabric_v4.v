// wf_fabric_v4 - clone of wf_fabric_v3 (unchanged) using wf_func_v3: operands may arrive on any face. Was: chain fabric: sources A, B, C; compute cells F1 (A op1 B) and F2 (F1 op2 C); sink S.
// Header k (indexed by the loader) goes: 0 A -> F1.a   1 B -> F1.b   2 F1 -> F2.a   3 C -> F2.b   4 F2 -> S
// go[k]/ab[k] start/abort the source of header k, arm[k] arms its destination, got[k] = destination
// answered, lk[k] = source locked. Same layout rules as wf_fabric_v2.v; wf_cell_v3 cells.
`include "wf_ports_v2.vh"
module wf_fabric_v4 #(parameter W = 12, H = 8, N = 33, STALL = 0,
                      AQ = 1, AR = 2, BQ = 1, BR = 5, CQ = 5, CR = 6,
                      F1Q = 4, F1R = 3, F2Q = 7, F2R = 3, SQ = 10, SR = 3)
  (input clk, input rst, input halt, input clr_all, input start,
   input [4:0] go, input [4:0] ab, input [4:0] arm, input cfg_we,
   input [N-1:0] word_a, input [N-1:0] word_b, input [N-1:0] word_c,
   input [7:0] cfg1_tto, input [7:0] cfg1_ttn, input [7:0] cfg2_tto, input [7:0] cfg2_ttn,
   output [4:0] got, output [4:0] lk, output dn_s, output [N-1:0] word_s, output leak_any);
  localparam NC = W * H;
  wire [NC-1:0] leak;
  assign leak_any = |leak;
  wire [4:0] fl; wire dn_a, dn_b, dn_c;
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
`define CONN3 \
        .clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), \
        .wv_i(i_wv), .bt_i(i_bt), .dv_i(i_dv), .dd_i(i_dd), .dt_i(i_dt), .rdy_i(i_rdy), \
        .wv_o(o_wv), .bt_o(o_bt), .dv_o(o_dv), .dd_o(o_dd), .dt_o(o_dt), .rdy_o(o_rdy)
      if (q == AQ && r == AR) begin: na
        wf_src_v2 #(.N(N)) u (`CONN3, .go(go[0]), .start(start), .abort(ab[0]), .word(word_a),
                 .locked(lk[0]), .failed(fl[0]), .done(dn_a));
        assign leak[C] = 1'b0;
      end else if (q == BQ && r == BR) begin: nbn
        wf_src_v2 #(.N(N)) u (`CONN3, .go(go[1]), .start(start), .abort(ab[1]), .word(word_b),
                 .locked(lk[1]), .failed(fl[1]), .done(dn_b));
        assign leak[C] = 1'b0;
      end else if (q == CQ && r == CR) begin: nc
        wf_src_v2 #(.N(N)) u (`CONN3, .go(go[3]), .start(start), .abort(ab[3]), .word(word_c),
                 .locked(lk[3]), .failed(fl[3]), .done(dn_c));
        assign leak[C] = 1'b0;
      end else if (q == F1Q && r == F1R) begin: nf1
        wf_func_v3 u (`CONN3, .go(go[2]), .abort(ab[2]), .arm_a(arm[0]), .arm_b(arm[1]),
                 .cfg_we(cfg_we), .cfg_tto(cfg1_tto), .cfg_ttn(cfg1_ttn),
                 .got_a(got[0]), .got_b(got[1]), .locked(lk[2]), .failed(fl[2]));
        assign leak[C] = 1'b0;
      end else if (q == F2Q && r == F2R) begin: nf2
        wf_func_v3 u (`CONN3, .go(go[4]), .abort(ab[4]), .arm_a(arm[2]), .arm_b(arm[3]),
                 .cfg_we(cfg_we), .cfg_tto(cfg2_tto), .cfg_ttn(cfg2_ttn),
                 .got_a(got[2]), .got_b(got[3]), .locked(lk[4]), .failed(fl[4]));
        assign leak[C] = 1'b0;
      end else if (q == SQ && r == SR) begin: ns
        wf_sink_v2 #(.PF(3), .N(N), .STALL(STALL)) u (`CONN3, .arm(arm[4]), .hdr(got[4]), .word(word_s), .done(dn_s));
        assign leak[C] = 1'b0;
      end else begin: wc
        wf_cell_v3 u (`CONN3, .leak(leak[C]));
      end
    end
  end
  endgenerate
endmodule
