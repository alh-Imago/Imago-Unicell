// wf_srcp_v3.v (ledger #2089): wf_srcp_v2 (left as is) plus the TIME-OUT of a held route (tick_i, hold_i): a source that holds its route (set up in a HOLD run) and is done, with no send for a whole tick period, gives up its lock.
// wf_srcp_v2.v (ledger #2084): wf_srcp_v1 (in wf_nodes_v4.v, left as is) plus `resend` (a source that has sent its tail and still holds its route sends again) and `rel_i` (after the tail the source gives up its lock and goes idle). With resend = 0 and rel_i = 0 it is wf_srcp_v1 (done is cleared by a new go).
`default_nettype none
`include "wf_ports_v2.vh"
module wf_srcp_v3
  (`WF2_PORTS, input go, input start, input abort, input s_bit, input s_tail, output s_adv, input resend, input rel_i, input tick_i, input hold_i,
   output reg locked, output reg failed, output reg done, output [5:0] used, output busy);
  localparam S_IDLE = 0, S_WAIT = 1, S_LOCK = 2, S_STR = 3, S_DONE = 4;
  reg [2:0] st; reg wl; reg [2:0] outf; reg pmx, act;   // v3: time-out of a held route (tick_i, hold_i = the run sets a held route)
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
    if (rst) begin st <= S_IDLE; locked <= 1'b0; failed <= 1'b0; done <= 1'b0; outf <= 3'd0; pmx <= 1'b0; act <= 1'b0; end
    else begin
    if (st == S_STR || st == S_LOCK) act <= 1'b1;
    if (tick_i) begin
      act <= (st == S_STR) | (st == S_LOCK);
      if (locked && pmx && !act && st == S_DONE) begin locked <= 1'b0; pmx <= 1'b0; st <= S_IDLE; end   // a whole tick period without a send: the held route is given up
    end
    case (st)
      S_IDLE: if (go) begin wl <= 1'b1; st <= S_WAIT; failed <= 1'b0; done <= 1'b0; end
      S_WAIT: begin
        if (bany) begin outf <= bf; locked <= 1'b1; pmx <= hold_i; st <= S_LOCK; end
        else if (abort) begin failed <= 1'b1; st <= S_IDLE; end
      end
      S_LOCK: if (start) st <= S_STR;
      S_STR: if (rdy_i[outf] && s_tail) begin st <= S_DONE; done <= 1'b1; if (rel_i) begin locked <= 1'b0; st <= S_IDLE; end end   // v2: rel_i frees the source
      S_DONE: if (resend) begin st <= S_STR; done <= 1'b0; end   // v2: a held route sends again
      default: ;
    endcase
    end
  end
endmodule
`default_nettype wire
