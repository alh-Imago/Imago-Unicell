// wf_mut2_v2.v - TWO-BANK, TWO-CORE mutable cell (ledger #1961): wf_mut2_v1 plus a second compute core with its own bank latch and its own role pins (go_c2 ...). Was wf_mut2_v1.v - TWO-BANK mutable cell: 12 ports (6 faces x 2 separate wires, bank A and bank B), two independent path planes (one wf_cell_v4 per bank),
// and ONE node cluster (compute core, port-form source, port-form any-face sink; one role at a time) that can take any of the 12 ports.
// The node sees 6 "virtual faces": a bank latch per face remembers which bank the wave / backtrace arrived on and steers that face's data, ready and backtrace
// signals to that bank only. A node therefore uses distinct face NUMBERS (each on either bank); the other bank of a face it holds stays free for a through path.
// A wave goes out on both banks and the destination answers the first arrival (bank A on a tie). A path never changes bank between its two ends.
`include "wf_ports_v2.vh"
`include "wf_ports12_v1.vh"
module wf_mut2_v2 #(parameter UNARY = 0)
  (`WF12_PORTS,
   input go_c2, input abort_c2, input arm_a2, input arm_b2, input cfg_we2, input [7:0] cfg_tto2, input [7:0] cfg_ttn2, output got_a2, output got_b2, output c2_locked, output c2_failed,
   input go_c, input abort_c, input arm_a, input arm_b, input cfg_we, input [7:0] cfg_tto, input [7:0] cfg_ttn,
   output got_a, output got_b, output c_locked, output c_failed,
   input go_s, input start, input abort_s, input s_bit, input s_tail, output s_adv, output s_locked, output s_failed, output s_done,
   input arm_k, output k_hdr, input k_ready, output k_vld, output k_bit, output k_tail, output k_done, output leak);
  wire [5:0] usedf, useds, usedk, usedp_a, usedp_b; wire fbusy, sbusy, kbusy;
  wire [5:0] usedf2; wire fbusy2;
  wire [5:0] usedn1 = usedf | useds | usedk;
  reg [5:0] bk, bk2;                              // bank latch per virtual face (cluster 1 / core 2): 1 = bank B
  wire [5:0] mB2 = bk2, mA2 = ~bk2;
  wire [5:0] un2A = usedf2 & mA2, un2B = usedf2 & mB2;
  wire [5:0] un1A0 = usedn1 & ~bk, un1B0 = usedn1 & bk;
  wire [5:0] wa0 = wv_i[5:0] & ~usedp_a, wb0 = wv_i[11:6] & ~usedp_b;
  wire [5:0] wa = wa0 & ~un2A, wb = wb0 & ~un2B;          // what cluster 1 may see
  wire [5:0] wa2 = wa0 & ~un1A0, wb2 = wb0 & ~un1B0;      // what core 2 may see
  wire [5:0] usedn = usedn1;
  wire [5:0] ta = bt_i[5:0], tb2 = bt_i[11:6];
  always @(posedge clk) begin : lat
    integer f;
    for (f = 0; f < 6; f = f + 1) if (!usedn[f] && (wa[f] | wb[f] | ta[f] | tb2[f])) bk[f] <= (wb[f] | tb2[f]) & ~(wa[f] | ta[f]);
  end
  always @(posedge clk) begin : lat2
    integer f;
    for (f = 0; f < 6; f = f + 1) if (!usedf2[f] && (wa2[f] | wb2[f] | ta[f] | tb2[f])) bk2[f] <= (wb2[f] | tb2[f]) & ~(wa2[f] | ta[f]);
  end
  wire [5:0] mB = bk, mA = ~bk;
  wire [5:0] unA = (usedn & mA) | un2A, unB = (usedn & mB) | un2B;
  wire gate = arm_a | arm_b | arm_k | fbusy | sbusy | arm_a2 | arm_b2 | fbusy2;
  wire [5:0] pwa = gate ? 6'd0 : (wv_i[5:0] & ~unA), pwb = gate ? 6'd0 : (wv_i[11:6] & ~unB);
  // virtual inputs of the node cluster
  wire [5:0] nw = wa | wb;
  wire [5:0] nbt = ta | tb2;
  wire [5:0] ndv = (dv_i[5:0] & mA) | (dv_i[11:6] & mB), ndd = (dd_i[5:0] & mA) | (dd_i[11:6] & mB);
  wire [5:0] ndt = (dt_i[5:0] & mA) | (dt_i[11:6] & mB), nrdy = (rdy_i[5:0] & mA) | (rdy_i[11:6] & mB);
  wire [5:0] wvf, btf, dvf, ddf, dtf, rdyf, wvs, bts, dvs, dds, dts, rdys, wvk, btk, dvk, ddk, dtk, rdyk;
  wf_func_v4 #(.UNARY(UNARY)) F (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i(nw), .bt_i(nbt), .dv_i(ndv), .dd_i(ndd), .dt_i(ndt), .rdy_i(nrdy),
      .wv_o(wvf), .bt_o(btf), .dv_o(dvf), .dd_o(ddf), .dt_o(dtf), .rdy_o(rdyf), .go(go_c), .abort(abort_c), .arm_a(arm_a), .arm_b(arm_b),
      .cfg_we(cfg_we), .cfg_tto(cfg_tto), .cfg_ttn(cfg_ttn), .got_a(got_a), .got_b(got_b), .locked(c_locked), .failed(c_failed), .usedf(usedf), .srcbusy(fbusy));
  wire [5:0] nw2 = wa2 | wb2;
  wire [5:0] ndv2 = (dv_i[5:0] & mA2) | (dv_i[11:6] & mB2), ndd2 = (dd_i[5:0] & mA2) | (dd_i[11:6] & mB2);
  wire [5:0] ndt2 = (dt_i[5:0] & mA2) | (dt_i[11:6] & mB2), nrdy2 = (rdy_i[5:0] & mA2) | (rdy_i[11:6] & mB2);
  wire [5:0] wv2, bt2, dv2, dd2, dt2, rdy2;
  wf_func_v4 #(.UNARY(UNARY)) F2 (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i(nw2), .bt_i(nbt), .dv_i(ndv2), .dd_i(ndd2), .dt_i(ndt2), .rdy_i(nrdy2),
      .wv_o(wv2), .bt_o(bt2), .dv_o(dv2), .dd_o(dd2), .dt_o(dt2), .rdy_o(rdy2), .go(go_c2), .abort(abort_c2), .arm_a(arm_a2), .arm_b(arm_b2),
      .cfg_we(cfg_we2), .cfg_tto(cfg_tto2), .cfg_ttn(cfg_ttn2), .got_a(got_a2), .got_b(got_b2), .locked(c2_locked), .failed(c2_failed), .usedf(usedf2), .srcbusy(fbusy2));
  wf_srcp_v1 S (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i(nw), .bt_i(nbt), .dv_i(ndv), .dd_i(ndd), .dt_i(ndt), .rdy_i(nrdy),
      .wv_o(wvs), .bt_o(bts), .dv_o(dvs), .dd_o(dds), .dt_o(dts), .rdy_o(rdys), .go(go_s), .start(start), .abort(abort_s), .s_bit(s_bit), .s_tail(s_tail), .s_adv(s_adv),
      .locked(s_locked), .failed(s_failed), .done(s_done), .used(useds), .busy(sbusy));
  wf_sinkp_v1 K (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i(nw), .bt_i(nbt), .dv_i(ndv), .dd_i(ndd), .dt_i(ndt), .rdy_i(nrdy),
      .wv_o(wvk), .bt_o(btk), .dv_o(dvk), .dd_o(ddk), .dt_o(dtk), .rdy_o(rdyk), .arm(arm_k), .hdr(k_hdr), .k_ready(k_ready), .k_vld(k_vld), .k_bit(k_bit), .k_tail(k_tail),
      .done(k_done), .used(usedk), .busy(kbusy));
  wire [5:0] wva, bta, dva, dda, dta, rdya, wvb, btb, dvb, ddb, dtb, rdyb; wire lka, lkb, leaka, leakb; wire [2:0] ia, oa, ib, ob;
  wf_cell_v4 PA (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i(pwa), .bt_i(bt_i[5:0]), .dv_i(dv_i[5:0]), .dd_i(dd_i[5:0]), .dt_i(dt_i[5:0]), .rdy_i(rdy_i[5:0]),
      .wv_o(wva), .bt_o(bta), .dv_o(dva), .dd_o(dda), .dt_o(dta), .rdy_o(rdya), .leak(leaka), .mk(), .lkd(lka), .infq(ia), .outfq(oa));
  wf_cell_v4 PB (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i(pwb), .bt_i(bt_i[11:6]), .dv_i(dv_i[11:6]), .dd_i(dd_i[11:6]), .dt_i(dt_i[11:6]), .rdy_i(rdy_i[11:6]),
      .wv_o(wvb), .bt_o(btb), .dv_o(dvb), .dd_o(ddb), .dt_o(dtb), .rdy_o(rdyb), .leak(leakb), .mk(), .lkd(lkb), .infq(ib), .outfq(ob));
  assign usedp_a = lka ? ((6'b000001 << ia) | (6'b000001 << oa)) : 6'd0;
  assign usedp_b = lkb ? ((6'b000001 << ib) | (6'b000001 << ob)) : 6'd0;
  wire [5:0] wvn = wvf | wvs, btn = btf | btk, dvn = dvf | dvs, ddn = (ddf & dvf) | (dds & dvs), dtn = (dtf & dvf) | (dts & dvs), rdn = rdyf | rdyk;
  wire [5:0] wvt = wvn | wv2;
  assign wv_o[5:0]  = (wvt & ~usedp_a) | (wva & ~unA);
  assign wv_o[11:6] = (wvt & ~usedp_b) | (wvb & ~unB);
  assign bt_o[5:0]  = bta | (btn & mA) | (bt2 & mA2);   assign bt_o[11:6]  = btb | (btn & mB) | (bt2 & mB2);
  assign dv_o[5:0]  = dva | (dvn & mA) | (dv2 & mA2);   assign dv_o[11:6]  = dvb | (dvn & mB) | (dv2 & mB2);
  assign dd_o[5:0]  = (dda & dva) | (ddn & mA & dvn) | (dd2 & mA2 & dv2);   assign dd_o[11:6]  = (ddb & dvb) | (ddn & mB & dvn) | (dd2 & mB2 & dv2);
  assign dt_o[5:0]  = (dta & dva) | (dtn & mA & dvn) | (dt2 & mA2 & dv2);   assign dt_o[11:6]  = (dtb & dvb) | (dtn & mB & dvn) | (dt2 & mB2 & dv2);
  assign rdy_o[5:0] = rdya | (rdn & mA) | (rdy2 & mA2);  assign rdy_o[11:6] = rdyb | (rdn & mB) | (rdy2 & mB2);
  assign leak = leaka | leakb;
endmodule
