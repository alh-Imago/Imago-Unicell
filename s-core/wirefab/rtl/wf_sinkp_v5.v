// wf_sinkp_v5.v (ledger #2089): wf_sinkp_v4 (left as is) plus the TIME-OUT of a held route (tick_i, hold_i): a sink that holds a route set up in a HOLD run and received no data for a whole tick period gives it up.
// wf_sinkp_v4.v (ledger #2084): wf_sinkp_v2 (left as is) plus HELD ROUTES: `start` with `keep` clears done (a kept route takes a new word), `rel_i` frees the sink when the tail arrives. With keep = 0 and rel_i = 0 it is wf_sinkp_v2.
// wf_sinkp_v2.v (ledger #2029): wf_sinkp_v1 (in wf_nodes_v4.v, left as is) plus the input `grant` for the ANY-SINK route. The backtrace pulse after the wave arrived is only sent when grant = 1; a sink that answered but was not granted (a tie: two sinks reached in the same clock, the top grants one) withdraws its answer as soon as its arm drops. With grant tied to 1 this module behaves exactly as wf_sinkp_v1.
`default_nettype none
`include "wf_ports_v2.vh"
module wf_sinkp_v5
  (`WF2_PORTS, input arm, input grant, input start, input keep, input rel_i, input tick_i, input hold_i, output hdr, input k_ready, output k_vld, output k_bit, output k_tail,
   output reg done, output [5:0] used, output busy);
  reg h, bp, g; reg [2:0] pf; reg pmx, act;   // v5: time-out of a held route
  reg wany; reg [2:0] wfc; integer k;
  always @* begin wany = 1'b0; wfc = 3'd0;
    for (k = 5; k >= 0; k = k - 1) if (wv_i[k]) begin wany = 1'b1; wfc = k[2:0]; end end
  assign hdr = h;
  assign wv_o = 6'd0; assign dv_o = 6'd0; assign dd_o = 6'd0; assign dt_o = 6'd0;
  assign bt_o = (bp & grant) ? (6'b000001 << pf) : 6'd0;
  wire acc = h & ~done & k_ready;
  assign rdy_o = acc ? (6'b000001 << pf) : 6'd0;
  assign k_vld = acc & dv_i[pf]; assign k_bit = dd_i[pf]; assign k_tail = dt_i[pf];
  assign used = h ? (6'b000001 << pf) : 6'd0;
  assign busy = arm | h;
  always @(posedge clk) begin
    bp <= 1'b0;
    if (rst) begin h <= 1'b0; g <= 1'b0; done <= 1'b0; pf <= 3'd0; pmx <= 1'b0; act <= 1'b0; end
    else begin
      if (bp && grant) begin pmx <= hold_i; act <= 1'b1; end
      if (k_vld) act <= 1'b1;
      if (tick_i) begin
        act <= k_vld;
        if (h && g && pmx && !act && !k_vld) begin h <= 1'b0; g <= 1'b0; done <= 1'b0; pmx <= 1'b0; end   // a whole tick period without a word: the held route is given up
      end
      if (!h && arm && wany) begin h <= 1'b1; bp <= 1'b1; pf <= wfc; end
      if (bp && grant) g <= 1'b1;
      if (h && !g && !arm && !(bp && grant)) h <= 1'b0;
      if (start && keep) done <= 1'b0;   // v4: a kept (held) route takes a new word
      if (k_vld && k_tail) begin done <= 1'b1; if (rel_i) begin h <= 1'b0; g <= 1'b0; end end   // v4: rel_i frees the sink
    end
  end
endmodule
`default_nettype wire
