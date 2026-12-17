// wf_func_v11.v (ledger #2058): wf_func_v10 (left as is) with (1) the two inputs handled on their own while a frame is in its command part: a command bit of input a is forwarded as soon as it arrives, a command bit of input b is dropped as soon as it arrives, and only data bits are paired, so the command parts of the two inputs may have different lengths; (2) the input steer: with both outputs in use the first CMDW command bits go to the FORK output only and the command bits after them to the normal output only (data bits to both), so the two paths can carry different commands. steer = 0 sends every command bit to both outputs, as v10.
// wf_func_v10.v (ledger #2056): wf_func_v9 (left as is) with the HEADER FLAG instead of the counter: a bit is a command bit when the flag dh_i of input a is set (while fr = 1); the core forwards input a's command bit with its flag set, drops input b's, keeps its state, and computes on the bits whose flag is 0. Output flag dh_o. With the flag set on exactly the first three bits of a frame it is v9.
// wf_func_v9.v (ledger #2053): wf_func_v8 (left as is) with the FRAMED mode (input fr): while fr = 1 the first three bits of every frame are a command: the core sends input a's command bit on, drops input b's, and does not change its state; the bits after them are computed as before. fr = 0 is exactly v8.
// wf_func_v8.v (ledger #2046): wf_func_v6 (left as is) with o_give also true when the normal output was never routed (os == OI) and the fork output is locked: a core can then work through its FORK output alone (a branch core). Otherwise as v6.
// wf_func_v8.v (ledger #2038): wf_func_v5 (left as is) plus a SECOND OUTPUT (the fork): after the core has locked its first output path, a second header (source role 3 of the header script) sends a second wave from the same core (go2) and the backtrace of that path (abort2 = time-out) locks a second output face (outf2). Every result bit is then offered to BOTH outputs and the next bit is taken only when BOTH have accepted the last one (multicast: the slower output sets the pace). Each output has its own pending flag, so the two sinks need not be ready in the same clock. With go2 never pulsed the core is the same as wf_func_v5 (o_v is the first output's flag, p2 never set).
// wf_func_v5.v (ledger #1985): wf_func_v4 with rdy_a/rdy_b from registers only, so a core ready no longer depends on the downstream ready (breaks the combinational ready chain/loop). Rest as v4: clone of wf_func_v3 plus usedf (faces its operand ports and result are bound to) and srcbusy (it is launching a header), for the work cell (ledger #1953). Logic unchanged.
// (was wf_func_v3.v - clone of wf_func_v2 (wf_nodes_v2.v, unchanged): the two operand ports are not tied to faces 3 and 4 any more;
// each binds to the face the header's wave arrives on (arm_a / arm_b), so a source can sit on any side of the compute cell.
`include "wf_ports_v2.vh"
module wf_func_v11 #(parameter UNARY = 0, parameter CMDW = 3)
  (`WF2_PORTS, input go, input abort, input arm_a, input arm_b,
   input cfg_we, input [7:0] cfg_tto, input [7:0] cfg_ttn, input go2, input abort2, input fr, input steer, input [5:0] dh_i, output [5:0] dh_o,
   output got_a, output got_b, output reg locked, output reg failed, output [5:0] usedf, output srcbusy, output reg locked2, output reg failed2);
  reg [7:0] tto, ttn; reg [3:0] pc;               // pc: command bits forwarded so far in this frame (saturating)                    // v9: framed streams: while fr is set the first three bits of every frame are a COMMAND: the core forwards the bit of input a (input b's command bit is dropped), keeps its state, and computes on the bits after them
  wire cmd = fr & a_h, bcmd = fr & b_h;            // a bit is a command bit when its input's header flag says so; the two inputs are handled on their own
  wire has1 = (os == OL), first = (pc < CMDW);
  wire to1 = has1 & ~(steer & locked2 & first);    // steer: with both outputs in use the FIRST command group goes to the fork output only ...
  wire to2 = locked2 & ~(steer & has1 & ~first);   // ... the command bits after it to the normal output only; data bits go to both
  reg [2:0] pa, pb;                                   // v3: the face each operand arrived on (bound when its header locks)
  reg wany; reg [2:0] wfc; integer j;
  always @* begin wany = 1'b0; wfc = 3'd0;
    for (j = 5; j >= 0; j = j - 1) if (wv_i[j]) begin wany = 1'b1; wfc = j[2:0]; end end
  reg ha, hb, bpa, bpb;
  reg a_v, a_d, a_t, a_h, b_v, b_d, b_t, b_h, o_v, o_d, o_t, o_h, s;
  reg [1:0] os; localparam OI = 0, OW = 1, OL = 2;
  reg wl; reg [2:0] outf;
  reg wl2, p2; reg [1:0] os2; reg [2:0] outf2;       // second output: wave, pending flag, state (OI/OW/OL), face
  reg bany; reg [2:0] bf; integer k;
  always @* begin bany = 1'b0; bf = 3'd0;
    for (k = 5; k >= 0; k = k - 1) if (bt_i[k]) begin bany = 1'b1; bf = k[2:0]; end end
  assign got_a = ha; assign got_b = hb;
  assign usedf = (ha ? (6'b000001 << pa) : 6'd0) | (hb & ~UNARY ? (6'b000001 << pb) : 6'd0) | (locked ? (6'b000001 << outf) : 6'd0) | (locked2 ? (6'b000001 << outf2) : 6'd0);
  assign srcbusy = go | wl | (os == OW) | go2 | wl2 | (os2 == OW);

  wire o_give = o_v & (((os == OL) & rdy_i[outf]) | ((os == OI) & locked2));   // v8: a core whose normal output has no route but whose fork output is locked (a fork-only core) drops its normal-output bit instead of waiting for it forever
  wire p2_give = p2 & locked2 & rdy_i[outf2];
  wire oready = (~o_v | o_give) & (~p2 | p2_give);
  wire fire_c = a_v & cmd & oready;                                         // a command bit of input a is forwarded without waiting for input b
  wire fire_d = a_v & ~cmd & (UNARY | (b_v & ~bcmd)) & oready;             // data bits are paired as before
  wire fire   = fire_c | fire_d;
  wire b_drop = ~UNARY & b_v & bcmd;                                        // a command bit of input b is dropped at once
  wire rdy_a  = ha & ~a_v;   // v5: depends on registers only (v4: ha & (~a_v | fire)); breaks the combinational ready chain between touching cores
  wire rdy_b  = hb & ~b_v;
  wire take_a = dv_i[pa] & rdy_a;
  wire take_b = dv_i[pb] & rdy_b;
  wire [2:0] ix = {a_d, (UNARY ? 1'b0 : b_d), s};

  assign wv_o = {6{wl | wl2}};
  assign bt_o = (bpa ? (6'b000001 << pa) : 6'd0) | (bpb ? (6'b000001 << pb) : 6'd0);
  assign dv_o = ((o_v & (os == OL)) ? (6'b000001 << outf) : 6'd0) | ((p2 & locked2) ? (6'b000001 << outf2) : 6'd0);
  assign dd_o = {6{o_d}}; assign dt_o = {6{o_t}}; assign dh_o = {6{o_h}};
  assign rdy_o = (rdy_a ? (6'b000001 << pa) : 6'd0) | (rdy_b ? (6'b000001 << pb) : 6'd0);

  always @(posedge clk) begin
    wl <= 1'b0; wl2 <= 1'b0; bpa <= 1'b0; bpb <= 1'b0;
    if (rst) begin
      pa <= 3'd0; pb <= 3'd0; ha <= 1'b0; hb <= 1'b0; a_v <= 1'b0; b_v <= 1'b0; o_v <= 1'b0; s <= 1'b0; os <= OI;
      locked <= 1'b0; failed <= 1'b0; locked2 <= 1'b0; failed2 <= 1'b0; p2 <= 1'b0; os2 <= OI; outf2 <= 3'd0; tto <= 8'd0; ttn <= 8'd0; outf <= 3'd0;
      a_d <= 1'b0; a_t <= 1'b0; a_h <= 1'b0; b_h <= 1'b0; pc <= 4'd0; b_d <= 1'b0; b_t <= 1'b0; o_d <= 1'b0; o_t <= 1'b0; o_h <= 1'b0;
    end else begin
      if (cfg_we) begin tto <= cfg_tto; ttn <= cfg_ttn; end
      if (!ha && arm_a && wany) begin ha <= 1'b1; pa <= wfc; bpa <= 1'b1; end
      if (!UNARY && !hb && arm_b && wany) begin hb <= 1'b1; pb <= wfc; bpb <= 1'b1; end
      if (fire) begin
        o_v <= cmd ? to1 : 1'b1; p2 <= cmd ? to2 : locked2; o_d <= cmd ? a_d : tto[ix]; o_t <= a_t; o_h <= cmd; s <= a_t ? 1'b0 : cmd ? s : ttn[ix]; a_v <= 1'b0; if (fire_d) b_v <= 1'b0;
        pc <= a_t ? 4'd0 : cmd ? ((pc == 4'd15) ? pc : pc + 4'd1) : pc;
      end else begin if (o_give) o_v <= 1'b0; if (p2_give) p2 <= 1'b0; end
      if (b_drop) b_v <= 1'b0;
      if (take_a) begin a_v <= 1'b1; a_d <= dd_i[pa]; a_t <= dt_i[pa]; a_h <= dh_i[pa]; end
      if (take_b) begin b_v <= 1'b1; b_d <= dd_i[pb]; b_t <= dt_i[pb]; b_h <= dh_i[pb]; end
      case (os)
        OI: if (go) begin wl <= 1'b1; os <= OW; failed <= 1'b0; end
        OW: begin
          if (bany) begin outf <= bf; locked <= 1'b1; os <= OL; end
          else if (abort) begin failed <= 1'b1; os <= OI; end
        end
        default: ;
      endcase
      case (os2)
        OI: if (go2) begin wl2 <= 1'b1; os2 <= OW; failed2 <= 1'b0; end
        OW: begin
          if (bany) begin outf2 <= bf; locked2 <= 1'b1; os2 <= OL; end
          else if (abort2) begin failed2 <= 1'b1; os2 <= OI; end
        end
        default: ;
      endcase
    end
  end
endmodule
