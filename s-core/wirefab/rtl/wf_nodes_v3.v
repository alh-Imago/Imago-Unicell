// wf_nodes_v3.v - source and sink for the mutable cell (ledger #1960). Clones of wf_nodes_v2 (kept unchanged) with:
//   wf_sink_v3 : ANY FACE - it answers the first armed wave on whichever face it arrives (lowest face if several), binds to that face and takes the
//                data there; no fixed port face. Also reports the face it uses (used) so a wire cell beside it can keep off it.
//   wf_src_v3  : same behaviour as wf_src_v2, plus used (the face it sends on) and busy (it is launching or sending).
`include "wf_ports_v2.vh"

module wf_src_v3 #(parameter N = 32)
  (`WF2_PORTS, input go, input start, input abort, input [N-1:0] word,
   output reg locked, output reg failed, output reg done, output [5:0] used, output busy);
  localparam S_IDLE = 0, S_WAIT = 1, S_LOCK = 2, S_STR = 3, S_DONE = 4;
  reg [2:0] st; reg [15:0] idx; reg wl; reg [2:0] outf;
  reg bany; reg [2:0] bf; integer k;
  always @* begin bany = 1'b0; bf = 3'd0;
    for (k = 5; k >= 0; k = k - 1) if (bt_i[k]) begin bany = 1'b1; bf = k[2:0]; end end
  assign wv_o = {6{wl}}; assign bt_o = 6'd0;
  assign dv_o = (st == S_STR) ? (6'b000001 << outf) : 6'd0;
  assign dd_o = {6{word[idx]}}; assign dt_o = {6{idx == N - 1}}; assign rdy_o = 6'd0;
  assign used = locked ? (6'b000001 << outf) : 6'd0;
  assign busy = go | wl | (st == S_WAIT);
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

module wf_sink_v3 #(parameter N = 32, parameter STALL = 0)
  (`WF2_PORTS, input arm, output hdr, output reg [N-1:0] word, output reg done, output [5:0] used, output busy);
  reg h, bp, tog; reg [15:0] cnt; reg [2:0] pf;
  reg wany; reg [2:0] wfc; integer k;
  always @* begin wany = 1'b0; wfc = 3'd0;
    for (k = 5; k >= 0; k = k - 1) if (wv_i[k]) begin wany = 1'b1; wfc = k[2:0]; end end
  assign hdr = h;
  assign wv_o = 6'd0; assign dv_o = 6'd0; assign dd_o = 6'd0; assign dt_o = 6'd0;
  assign bt_o = bp ? (6'b000001 << pf) : 6'd0;
  wire acc = h & ~done & (STALL ? tog : 1'b1);
  assign rdy_o = acc ? (6'b000001 << pf) : 6'd0;
  assign used = h ? (6'b000001 << pf) : 6'd0;
  assign busy = arm | h;
  always @(posedge clk) begin
    bp <= 1'b0;
    if (rst) begin h <= 1'b0; done <= 1'b0; cnt <= 16'd0; word <= {N{1'b0}}; tog <= 1'b0; pf <= 3'd0; end
    else begin
      tog <= ~tog;
      if (!h && arm && wany) begin h <= 1'b1; bp <= 1'b1; pf <= wfc; end
      if (acc && dv_i[pf]) begin
        word[cnt] <= dd_i[pf]; cnt <= cnt + 1'b1;
        if (dt_i[pf]) done <= 1'b1;
      end
    end
  end
endmodule
