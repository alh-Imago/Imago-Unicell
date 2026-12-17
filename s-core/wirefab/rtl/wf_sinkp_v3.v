// wf_sinkp_v3.v (ledger #2056): wf_sinkp_v2 (left as is) plus the header flag: input dh_i (the flag of every face) and output k_h = the flag of the bit offered on k_bit (the sink uses it to tell command bits from data bits).
// wf_sinkp_v2.v (ledger #2029): wf_sinkp_v1 (in wf_nodes_v4.v, left as is) plus the input `grant` for the ANY-SINK route. The backtrace pulse after the wave arrived is only sent when grant = 1; a sink that answered but was not granted (a tie: two sinks reached in the same clock, the top grants one) withdraws its answer as soon as its arm drops. With grant tied to 1 this module behaves exactly as wf_sinkp_v1.
`default_nettype none
`include "wf_ports_v2.vh"
module wf_sinkp_v3
  (`WF2_PORTS, input [5:0] dh_i, output k_h, input arm, input grant, output hdr, input k_ready, output k_vld, output k_bit, output k_tail,
   output reg done, output [5:0] used, output busy);
  reg h, bp, g; reg [2:0] pf;
  reg wany; reg [2:0] wfc; integer k;
  always @* begin wany = 1'b0; wfc = 3'd0;
    for (k = 5; k >= 0; k = k - 1) if (wv_i[k]) begin wany = 1'b1; wfc = k[2:0]; end end
  assign hdr = h;
  assign wv_o = 6'd0; assign dv_o = 6'd0; assign dd_o = 6'd0; assign dt_o = 6'd0;
  assign bt_o = (bp & grant) ? (6'b000001 << pf) : 6'd0;
  wire acc = h & ~done & k_ready;
  assign rdy_o = acc ? (6'b000001 << pf) : 6'd0;
  assign k_vld = acc & dv_i[pf]; assign k_bit = dd_i[pf]; assign k_tail = dt_i[pf]; assign k_h = dh_i[pf];
  assign used = h ? (6'b000001 << pf) : 6'd0;
  assign busy = arm | h;
  always @(posedge clk) begin
    bp <= 1'b0;
    if (rst) begin h <= 1'b0; g <= 1'b0; done <= 1'b0; pf <= 3'd0; end
    else begin
      if (!h && arm && wany) begin h <= 1'b1; bp <= 1'b1; pf <= wfc; end
      if (bp && grant) g <= 1'b1;
      if (h && !g && !arm && !(bp && grant)) h <= 1'b0;
      if (k_vld && k_tail) done <= 1'b1;
    end
  end
endmodule
`default_nettype wire
