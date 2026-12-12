// wf_cell2_v1.v - two-layer routing cell: two wf_cell_v4 layers in one cell that may hold two paths on DISJOINT faces (a crossing).
// A wave marks only one layer (layer 0 if it can take it, else layer 1) and only once per header; each layer's wave, ready and data
// signals are kept off the faces the other layer's locked path uses, so a face always belongs to one path and no layer tag travels
// on the wires. The backtrace pulse is answered by whichever layer holds the mark. Logic only; ledger #1953.
`include "wf_ports_v2.vh"
module wf_cell2_v1 (`WF2_PORTS, output leak, output [5:0] usedp);
  wire mk0, lk0, mk1, lk1; wire [2:0] in0, out0, in1, out1; wire leak0, leak1;
  wire [5:0] u0 = lk0 ? ((6'b000001 << in0) | (6'b000001 << out0)) : 6'd0;
  wire [5:0] u1 = lk1 ? ((6'b000001 << in1) | (6'b000001 << out1)) : 6'd0;
  assign usedp = u0 | u1;
  wire [5:0] el0 = (~lk0 & ~mk1) ? ~u1 : 6'd0;
  wire [5:0] el1 = (~lk1 & ~mk0) ? ~u0 : 6'd0;
  wire [5:0] w0 = wv_i & el0;
  wire [5:0] w1 = wv_i & el1 & ~el0;
  wire [5:0] wv0, bt0, dv0, dd0, dt0, rdy0, wv1, bt1, dv1, dd1, dt1, rdy1;
  wf_cell_v4 L0 (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i(w0), .bt_i(bt_i), .dv_i(dv_i), .dd_i(dd_i), .dt_i(dt_i), .rdy_i(rdy_i),
                 .wv_o(wv0), .bt_o(bt0), .dv_o(dv0), .dd_o(dd0), .dt_o(dt0), .rdy_o(rdy0), .leak(leak0), .mk(mk0), .lkd(lk0), .infq(in0), .outfq(out0));
  wf_cell_v4 L1 (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i(w1), .bt_i(bt_i), .dv_i(dv_i), .dd_i(dd_i), .dt_i(dt_i), .rdy_i(rdy_i),
                 .wv_o(wv1), .bt_o(bt1), .dv_o(dv1), .dd_o(dd1), .dt_o(dt1), .rdy_o(rdy1), .leak(leak1), .mk(mk1), .lkd(lk1), .infq(in1), .outfq(out1));
  assign wv_o = (wv0 & ~u1) | (wv1 & ~u0);
  assign bt_o = bt0 | bt1;
  assign dv_o = dv0 | dv1;
  assign dd_o = (dd0 & dv0) | (dd1 & dv1);
  assign dt_o = (dt0 & dv0) | (dt1 & dv1);
  assign rdy_o = rdy0 | rdy1;
  assign leak = leak0 | leak1;
endmodule
