// wf_work_v1.v - work cell: a compute cell (wf_func_v4) with LAYERS path layers beside it (1: wf_cell_v4, 2: wf_cell2_v1), so paths of
// other headers can pass through the cell on faces the compute cell does not use. Face rules: the wave is kept off the compute cell's
// bound faces for the path layers and off the through paths' faces for the compute cell; while this cell is the destination of a
// header (arm_a / arm_b) or is launching one (srcbusy) the path layers take no wave. Logic only; ledger #1953.
`include "wf_ports_v2.vh"
module wf_work_v1 #(parameter LAYERS = 2, parameter UNARY = 0)
  (`WF2_PORTS, input go, input abort, input arm_a, input arm_b,
   input cfg_we, input [7:0] cfg_tto, input [7:0] cfg_ttn,
   output got_a, output got_b, output locked, output failed, output leak);
  wire [5:0] usedf, usedp; wire srcbusy;
  wire gate = arm_a | arm_b | srcbusy;
  wire [5:0] pw = gate ? 6'd0 : (wv_i & ~usedf);
  wire [5:0] fw = wv_i & ~usedp;
  wire [5:0] wvf, btf, dvf, ddf, dtf, rdyf, wvp, btp, dvp, ddp, dtp, rdyp; wire leakp;
  wf_func_v4 #(.UNARY(UNARY)) F (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i(fw), .bt_i(bt_i), .dv_i(dv_i), .dd_i(dd_i), .dt_i(dt_i), .rdy_i(rdy_i),
      .wv_o(wvf), .bt_o(btf), .dv_o(dvf), .dd_o(ddf), .dt_o(dtf), .rdy_o(rdyf),
      .go(go), .abort(abort), .arm_a(arm_a), .arm_b(arm_b), .cfg_we(cfg_we), .cfg_tto(cfg_tto), .cfg_ttn(cfg_ttn),
      .got_a(got_a), .got_b(got_b), .locked(locked), .failed(failed), .usedf(usedf), .srcbusy(srcbusy));
  generate if (LAYERS == 2) begin: p2
    wf_cell2_v1 P (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i(pw), .bt_i(bt_i), .dv_i(dv_i), .dd_i(dd_i), .dt_i(dt_i), .rdy_i(rdy_i),
      .wv_o(wvp), .bt_o(btp), .dv_o(dvp), .dd_o(ddp), .dt_o(dtp), .rdy_o(rdyp), .leak(leakp), .usedp(usedp));
  end else begin: p1
    wire mk, lk; wire [2:0] i0, o0;
    wf_cell_v4 P (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i(pw), .bt_i(bt_i), .dv_i(dv_i), .dd_i(dd_i), .dt_i(dt_i), .rdy_i(rdy_i),
      .wv_o(wvp), .bt_o(btp), .dv_o(dvp), .dd_o(ddp), .dt_o(dtp), .rdy_o(rdyp), .leak(leakp), .mk(mk), .lkd(lk), .infq(i0), .outfq(o0));
    assign usedp = lk ? ((6'b000001 << i0) | (6'b000001 << o0)) : 6'd0;
  end endgenerate
  assign wv_o = (wvf & ~usedp) | (wvp & ~usedf);
  assign bt_o = btf | btp;
  assign dv_o = dvf | dvp;
  assign dd_o = (ddf & dvf) | (ddp & dvp);
  assign dt_o = (dtf & dvf) | (dtp & dvp);
  assign rdy_o = rdyf | rdyp;
  assign leak = leakp;
endmodule
