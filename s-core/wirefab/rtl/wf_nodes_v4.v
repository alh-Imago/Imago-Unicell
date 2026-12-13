// wf_nodes_v4.v - PORT-FORM source and any-face sink (ledger #1961). Clones of wf_nodes_v3 (kept unchanged) with the word registers taken OUT of the cell:
//   wf_srcp_v1  : streams ONE bit at a time from a 1-bit port: s_bit/s_tail are inputs (the RAM side holds the word and its bit counter); s_adv pulses when
//                 the far end took a bit, so the RAM side steps to the next one.
//   wf_sinkp_v1 : any-face sink that hands each received bit out on a 1-bit port: k_vld/k_bit/k_tail (RAM side stores it), k_ready is an input
//                 (the RAM side can stall the stream). No word register, no counter.
`include "wf_ports_v2.vh"

module wf_srcp_v1
  (`WF2_PORTS, input go, input start, input abort, input s_bit, input s_tail, output s_adv,
   output reg locked, output reg failed, output reg done, output [5:0] used, output busy);
  localparam S_IDLE = 0, S_WAIT = 1, S_LOCK = 2, S_STR = 3, S_DONE = 4;
  reg [2:0] st; reg wl; reg [2:0] outf;
  reg bany; reg [2:0] bf; integer k;
  always @* begin bany = 1'b0; bf = 3'd0;
    for (k = 5; k >= 0; k = k - 1) if (bt_i[k]) begin bany = 1'b1; bf = k[2:0]; end end
  assign wv_o = {6{wl}}; assign bt_o = 6'd0;
  assign dv_o = (st == S_STR) ? (6'b000001 << outf) : 6'd0;
  assign dd_o = {6{s_bit}}; assign dt_o = {6{s_tail}}; assign rdy_o = 6'd0;
  assign s_adv = (st == S_STR) & rdy_i[outf];
  assign used = locked ? (6'b000001 << outf) : 6'd0;
  assign busy = go | wl | (st == S_WAIT);
  always @(posedge clk) begin
    wl <= 1'b0;
    if (rst) begin st <= S_IDLE; locked <= 1'b0; failed <= 1'b0; done <= 1'b0; outf <= 3'd0; end
    else case (st)
      S_IDLE: if (go) begin wl <= 1'b1; st <= S_WAIT; failed <= 1'b0; end
      S_WAIT: begin
        if (bany) begin outf <= bf; locked <= 1'b1; st <= S_LOCK; end
        else if (abort) begin failed <= 1'b1; st <= S_IDLE; end
      end
      S_LOCK: if (start) st <= S_STR;
      S_STR: if (rdy_i[outf] && s_tail) begin st <= S_DONE; done <= 1'b1; end
      default: ;
    endcase
  end
endmodule

module wf_sinkp_v1
  (`WF2_PORTS, input arm, output hdr, input k_ready, output k_vld, output k_bit, output k_tail,
   output reg done, output [5:0] used, output busy);
  reg h, bp; reg [2:0] pf;
  reg wany; reg [2:0] wfc; integer k;
  always @* begin wany = 1'b0; wfc = 3'd0;
    for (k = 5; k >= 0; k = k - 1) if (wv_i[k]) begin wany = 1'b1; wfc = k[2:0]; end end
  assign hdr = h;
  assign wv_o = 6'd0; assign dv_o = 6'd0; assign dd_o = 6'd0; assign dt_o = 6'd0;
  assign bt_o = bp ? (6'b000001 << pf) : 6'd0;
  wire acc = h & ~done & k_ready;
  assign rdy_o = acc ? (6'b000001 << pf) : 6'd0;
  assign k_vld = acc & dv_i[pf]; assign k_bit = dd_i[pf]; assign k_tail = dt_i[pf];
  assign used = h ? (6'b000001 << pf) : 6'd0;
  assign busy = arm | h;
  always @(posedge clk) begin
    bp <= 1'b0;
    if (rst) begin h <= 1'b0; done <= 1'b0; pf <= 3'd0; end
    else begin
      if (!h && arm && wany) begin h <= 1'b1; bp <= 1'b1; pf <= wfc; end
      if (k_vld && k_tail) done <= 1'b1;
    end
  end
endmodule
