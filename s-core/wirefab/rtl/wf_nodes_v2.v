// wf_nodes_v2.v - end-of-path cells for the one-header-at-a-time scheme (v1 kept unchanged).
// The loader ARMS the destination port it wants answered (arm*), launches the source (go),
// sees `got*` when the wave arrives, raises halt, waits for `locked`, pulses clr_all.
// The header time-out is the loader's (abort pin). No request ids anywhere.
`include "wf_ports_v2.vh"

module wf_src_v2 #(parameter N = 32)
  (`WF2_PORTS, input go, input start, input abort, input [N-1:0] word,
   output reg locked, output reg failed, output reg done);
  localparam S_IDLE = 0, S_WAIT = 1, S_LOCK = 2, S_STR = 3, S_DONE = 4;
  reg [2:0] st; reg [15:0] idx; reg wl; reg [2:0] outf;
  reg bany; reg [2:0] bf; integer k;
  always @* begin bany = 1'b0; bf = 3'd0;
    for (k = 5; k >= 0; k = k - 1) if (bt_i[k]) begin bany = 1'b1; bf = k[2:0]; end end
  assign wv_o = {6{wl}}; assign bt_o = 6'd0;
  assign dv_o = (st == S_STR) ? (6'b000001 << outf) : 6'd0;
  assign dd_o = {6{word[idx]}}; assign dt_o = {6{idx == N - 1}}; assign rdy_o = 6'd0;
  always @(posedge clk) begin
    wl <= 1'b0;
    if (rst) begin st <= S_IDLE; locked <= 1'b0; failed <= 1'b0; done <= 1'b0; idx <= 16'd0; outf <= 3'd0; end
    else case (st)
      S_IDLE: if (go) begin wl <= 1'b1; st <= S_WAIT; failed <= 1'b0; end
      S_WAIT: begin
        if (bany) begin outf <= bf; locked <= 1'b1; st <= S_LOCK; end
        else if (abort) begin failed <= 1'b1; st <= S_IDLE; end
      end
      S_LOCK: if (start) st <= S_STR;
      S_STR: if (rdy_i[outf]) begin
        if (idx == N - 1) begin st <= S_DONE; done <= 1'b1; end
        idx <= idx + 1'b1;
      end
      default: ;
    endcase
  end
endmodule

module wf_sink_v2 #(parameter PF = 3, parameter N = 32, parameter STALL = 0)
  (`WF2_PORTS, input arm, output hdr, output reg [N-1:0] word, output reg done);
  reg h, bp, tog; reg [15:0] cnt;
  assign hdr = h;
  assign wv_o = 6'd0; assign dv_o = 6'd0; assign dd_o = 6'd0; assign dt_o = 6'd0;
  assign bt_o = bp ? (6'b000001 << PF) : 6'd0;
  wire acc = h & ~done & (STALL ? tog : 1'b1);
  assign rdy_o = acc ? (6'b000001 << PF) : 6'd0;
  always @(posedge clk) begin
    bp <= 1'b0;
    if (rst) begin h <= 1'b0; done <= 1'b0; cnt <= 16'd0; word <= {N{1'b0}}; tog <= 1'b0; end
    else begin
      tog <= ~tog;
      if (!h && arm && wv_i[PF]) begin h <= 1'b1; bp <= 1'b1; end
      if (acc && dv_i[PF]) begin
        word[cnt] <= dd_i[PF]; cnt <= cnt + 1'b1;
        if (dt_i[PF]) done <= 1'b1;
      end
    end
  end
endmodule

module wf_func_v2 #(parameter PA = 3, parameter PB = 4, parameter UNARY = 0)
  (`WF2_PORTS, input go, input abort, input arm_a, input arm_b,
   input cfg_we, input [7:0] cfg_tto, input [7:0] cfg_ttn,
   output got_a, output got_b, output reg locked, output reg failed);
  reg [7:0] tto, ttn;
  reg ha, hb, bpa, bpb;
  reg a_v, a_d, a_t, b_v, b_d, b_t, o_v, o_d, o_t, s;
  reg [1:0] os; localparam OI = 0, OW = 1, OL = 2;
  reg wl; reg [2:0] outf;
  reg bany; reg [2:0] bf; integer k;
  always @* begin bany = 1'b0; bf = 3'd0;
    for (k = 5; k >= 0; k = k - 1) if (bt_i[k]) begin bany = 1'b1; bf = k[2:0]; end end
  assign got_a = ha; assign got_b = hb;

  wire o_give = o_v & (os == OL) & rdy_i[outf];
  wire fire   = a_v & (UNARY | b_v) & (~o_v | o_give);
  wire rdy_a  = ha & (~a_v | fire);
  wire rdy_b  = hb & (~b_v | fire);
  wire take_a = dv_i[PA] & rdy_a;
  wire take_b = dv_i[PB] & rdy_b;
  wire [2:0] ix = {a_d, (UNARY ? 1'b0 : b_d), s};

  assign wv_o = {6{wl}};
  assign bt_o = (bpa ? (6'b000001 << PA) : 6'd0) | (bpb ? (6'b000001 << PB) : 6'd0);
  assign dv_o = (o_v & (os == OL)) ? (6'b000001 << outf) : 6'd0;
  assign dd_o = {6{o_d}}; assign dt_o = {6{o_t}};
  assign rdy_o = (rdy_a ? (6'b000001 << PA) : 6'd0) | (rdy_b ? (6'b000001 << PB) : 6'd0);

  always @(posedge clk) begin
    wl <= 1'b0; bpa <= 1'b0; bpb <= 1'b0;
    if (rst) begin
      ha <= 1'b0; hb <= 1'b0; a_v <= 1'b0; b_v <= 1'b0; o_v <= 1'b0; s <= 1'b0; os <= OI;
      locked <= 1'b0; failed <= 1'b0; tto <= 8'd0; ttn <= 8'd0; outf <= 3'd0;
      a_d <= 1'b0; a_t <= 1'b0; b_d <= 1'b0; b_t <= 1'b0; o_d <= 1'b0; o_t <= 1'b0;
    end else begin
      if (cfg_we) begin tto <= cfg_tto; ttn <= cfg_ttn; end
      if (!ha && arm_a && wv_i[PA]) begin ha <= 1'b1; bpa <= 1'b1; end
      if (!UNARY && !hb && arm_b && wv_i[PB]) begin hb <= 1'b1; bpb <= 1'b1; end
      if (fire) begin
        o_v <= 1'b1; o_d <= tto[ix]; o_t <= a_t; s <= a_t ? 1'b0 : ttn[ix]; a_v <= 1'b0; b_v <= 1'b0;
      end else if (o_give) o_v <= 1'b0;
      if (take_a) begin a_v <= 1'b1; a_d <= dd_i[PA]; a_t <= dt_i[PA]; end
      if (take_b) begin b_v <= 1'b1; b_d <= dd_i[PB]; b_t <= dt_i[PB]; end
      case (os)
        OI: if (go) begin wl <= 1'b1; os <= OW; failed <= 1'b0; end
        OW: begin
          if (bany) begin outf <= bf; locked <= 1'b1; os <= OL; end
          else if (abort) begin failed <= 1'b1; os <= OI; end
        end
        default: ;
      endcase
    end
  end
endmodule
