// wf_mut_v2.v - the single-layer MUTABLE cell with PORT-FORM I/O (ledger #1961): wf_mut_v1 with the source and sink word registers moved out to 1-bit ports (wf_nodes_v4). Was wf_mut_v1.v (ledger #1960): one cell that can be a wire, a compute cell, a source or a sink, chosen by the loader through
// the role pins (go_s / go_c / arm_a / arm_b / arm_k), with a path of another header passing through on the faces the role leaves free.
// Built from the proven pieces: wf_cell_v4 (path layer), wf_func_v4 (compute), wf_src_v3 (source), wf_sink_v3 (any-face sink). One role at a time per cell
// is the loader's rule (as it was in every test before); the face-sharing rules are those of wf_work_v1: the path layer takes no wave while the cell is
// the destination of a header (arm_*) or is launching one, the node parts take no wave on a face a through path holds, and no wave leaves on a face
// another part holds.
`include "wf_ports_v2.vh"
module wf_mut_v2 #(parameter UNARY = 0)
  (`WF2_PORTS,
   input go_c, input abort_c, input arm_a, input arm_b, input cfg_we, input [7:0] cfg_tto, input [7:0] cfg_ttn,
   output got_a, output got_b, output c_locked, output c_failed,
   input go_s, input start, input abort_s, input s_bit, input s_tail, output s_adv, output s_locked, output s_failed, output s_done,
   input arm_k, output k_hdr, input k_ready, output k_vld, output k_bit, output k_tail, output k_done, output leak);
  wire [5:0] usedf, useds, usedk, usedp; wire fbusy, sbusy, kbusy;
  wire [5:0] usedn = usedf | useds | usedk;
  wire gate = arm_a | arm_b | arm_k | fbusy | sbusy;
  wire [5:0] pw = gate ? 6'd0 : (wv_i & ~usedn);
  wire [5:0] nw = wv_i & ~usedp;
  wire [5:0] wvf, btf, dvf, ddf, dtf, rdyf, wvp, btp, dvp, ddp, dtp, rdyp, wvs, bts, dvs, dds, dts, rdys, wvk, btk, dvk, ddk, dtk, rdyk; wire leakp, mk, lk; wire [2:0] i0, o0;
  wf_func_v4 #(.UNARY(UNARY)) F (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i(nw), .bt_i(bt_i), .dv_i(dv_i), .dd_i(dd_i), .dt_i(dt_i), .rdy_i(rdy_i),
      .wv_o(wvf), .bt_o(btf), .dv_o(dvf), .dd_o(ddf), .dt_o(dtf), .rdy_o(rdyf), .go(go_c), .abort(abort_c), .arm_a(arm_a), .arm_b(arm_b),
      .cfg_we(cfg_we), .cfg_tto(cfg_tto), .cfg_ttn(cfg_ttn), .got_a(got_a), .got_b(got_b), .locked(c_locked), .failed(c_failed), .usedf(usedf), .srcbusy(fbusy));
  wf_srcp_v1 S (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i(nw), .bt_i(bt_i), .dv_i(dv_i), .dd_i(dd_i), .dt_i(dt_i), .rdy_i(rdy_i),
      .wv_o(wvs), .bt_o(bts), .dv_o(dvs), .dd_o(dds), .dt_o(dts), .rdy_o(rdys), .go(go_s), .start(start), .abort(abort_s), .s_bit(s_bit), .s_tail(s_tail), .s_adv(s_adv),
      .locked(s_locked), .failed(s_failed), .done(s_done), .used(useds), .busy(sbusy));
  wf_sinkp_v1 K (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i(nw), .bt_i(bt_i), .dv_i(dv_i), .dd_i(dd_i), .dt_i(dt_i), .rdy_i(rdy_i),
      .wv_o(wvk), .bt_o(btk), .dv_o(dvk), .dd_o(ddk), .dt_o(dtk), .rdy_o(rdyk), .arm(arm_k), .hdr(k_hdr), .k_ready(k_ready), .k_vld(k_vld), .k_bit(k_bit), .k_tail(k_tail),
      .done(k_done), .used(usedk), .busy(kbusy));
  wf_cell_v4 P (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i(pw), .bt_i(bt_i), .dv_i(dv_i), .dd_i(dd_i), .dt_i(dt_i), .rdy_i(rdy_i),
      .wv_o(wvp), .bt_o(btp), .dv_o(dvp), .dd_o(ddp), .dt_o(dtp), .rdy_o(rdyp), .leak(leakp), .mk(mk), .lkd(lk), .infq(i0), .outfq(o0));
  assign usedp = lk ? ((6'b000001 << i0) | (6'b000001 << o0)) : 6'd0;
  assign wv_o = ((wvf | wvs) & ~usedp) | (wvp & ~usedn);
  assign bt_o = btf | btp | btk;
  assign dv_o = dvf | dvp | dvs;
  assign dd_o = (ddf & dvf) | (ddp & dvp) | (dds & dvs);
  assign dt_o = (dtf & dvf) | (dtp & dvp) | (dts & dvs);
  assign rdy_o = rdyf | rdyp | rdyk;
  assign leak = leakp;
endmodule
