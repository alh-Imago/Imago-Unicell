// wf_mut2_v19.v (ledger #2058): wf_mut2_v18 (left as is) with the core wf_func_v11 (inputs handled on their own in the command part; steer: first command group to the fork output only) and the parameter CMDW (bits per command group) and the input steer.
// wf_mut2_v18.v (ledger #2056): wf_mut2_v17 (left as is) with the HEADER FLAG: every data bit carries one more bit dh (command part = 1, data part = 0) through the wire cells (wf_cell_v8), the core (wf_func_v10) and to the sink (wf_sinkp_v3, output k_h). New ports dh_i / dh_o (12 bits like dd), s_h (the flag of the source bit) and k_h. Parameter FORK = 1: the second core is wf_func_v10 (fork and framed commands, as in v17); FORK = 0: it is the plain core wf_func_v5 (no fork, no commands; the fork pins are tied off), so one cell module serves every cell of a flagged grid.
// wf_mut2_v17.v (ledger #2053): wf_mut2_v16 (left as is) with core wf_func_v9 (framed streams, input fr).
// wf_mut2_v16.v (ledger #2046): wf_mut2_v14 (left as is) with core wf_func_v8 (fork-only cores).
// wf_mut2_v16.v (ledger #2038): wf_mut2_v13 (left as is) with the FORK: core 2 is wf_func_v8 (a second output). New ports: go_c2f / abort_c2f (the header engine's source role 3: the core scouts a second path), c2f_locked / c2f_failed. Everything else is v13 (any-sink grant, scout-carried sink ID).
// wf_mut2_v13.v (ledger #2035): wf_mut2_v12 (left as is) plus the SCOUT-CARRIED ID. The sink role holds its own ID (cfg_kid: bit 8 valid, [7:0] the ID, written by the sweep from the cell's table word, bits 24:16) and arms ITSELF when the ID on the scout-ID line k_idbus equals it while k_idarm is high: arm_eff = arm_k | (k_idarm & valid & k_idbus == own ID). One header is in flight at a time in this fabric (wf_ports_v2), so the ID the scout carries is one global line (driven by the loader or by the source that is scouting) instead of a bus on every face. The grant (v12) is unchanged. With k_idarm = 0 and cfg_kid_we = 0 the cell behaves as wf_mut2_v12.
// wf_mut2_v13.v (ledger #2029): wf_mut2_v10 (the card cell, left unchanged) with the sink role wf_sinkp_v2 and the input k_grant (the any-sink route: only a granted sink sends its backtrace). k_grant = 1 gives the behaviour of wf_mut2_v10.
// wf_mut2_v13.v (ledger #2009): wf_mut2_v7 (the card cell, left unchanged) with the IO role split in two parameters, SRC (the source role) and SNK (the sink role), so a wire cell can carry only a sink or only a source. SRC=SNK=1 is IO=1 of v7.
// wf_mut2_v7.v (ledger #1985): wf_mut2_v6 using wf_func_v5 (registered ready, no combinational ready chain).
// wf_mut2_v7.v - wf_mut2_v5 plus parameter NOSELF (ledger #1978): when 1 a node never uses a face NUMBER twice: its wave does not leave through a face it already holds, and a wave arriving on the other bank of a held face is not offered to it (operand b bound to the face of operand a). In v4/v5 the wave left on all faces, so the other bank of a held face carried the wave, the answer came back there, and the node (one bank latch per face, already fixed) steered its result onto the held bank: the path locked but no data arrived, or the header failed to lock. NOSELF=0 is wf_mut2_v5 exactly. Was wf_mut2_v5.v - wf_mut2_v4 plus parameter NB (ledger #1977): NB=0 is wf_mut2_v4 exactly; NB=1 attaches the node clusters (core 1, core 2, source, sink) to BANK A ONLY: no bank latch, no steering of node signals to bank B, waves and backtrace on bank B are not offered to a node. Bank B is then a plain through plane; a path that reaches a node on bank B changes to bank A in an earlier cell by the vertical link (VIA=1 needed, else only paths arriving on bank A can end here). Was wf_mut2_v4.v - wf_mut2_v3 plus parameter VIA: when 1 the two planes of the cell are joined by a VERTICAL link (port 6 of each plane cell, ledger #1964), so a path can change bank in any cell, compute, wire or I/O. Was wf_mut2_v3.v - the same cell with the ROLES SWITCHABLE AT BUILD TIME (ledger #1963): parameters C1 / C2 (compute core 1 / 2) and IO (source + sink port role); a role that is off is cut away by synthesis. C1=1,C2=0,IO=0 is a compute cell, C1=0,C2=0,IO=1 a wire cell with I/O, all zero a plain two-plane wire cell. Was wf_mut2_v2.v - TWO-BANK, TWO-CORE mutable cell (ledger #1961): wf_mut2_v1 plus a second compute core with its own bank latch and its own role pins (go_c2 ...). Was wf_mut2_v1.v - TWO-BANK mutable cell: 12 ports (6 faces x 2 separate wires, bank A and bank B), two independent path planes (one wf_cell_v4 per bank),
// and ONE node cluster (compute core, port-form source, port-form any-face sink; one role at a time) that can take any of the 12 ports.
// The node sees 6 "virtual faces": a bank latch per face remembers which bank the wave / backtrace arrived on and steers that face's data, ready and backtrace
// signals to that bank only. A node therefore uses distinct face NUMBERS (each on either bank); the other bank of a face it holds stays free for a through path.
// A wave goes out on both banks and the destination answers the first arrival (bank A on a tie). A path never changes bank between its two ends.
`default_nettype none
`include "wf_ports_v2.vh"
`include "wf_ports12_v1.vh"
module wf_mut2_v19 #(parameter CMDW = 3, parameter FORK = 1, parameter UNARY = 0, parameter C1 = 1, parameter C2 = 1, parameter SRC = 1, parameter SNK = 1, parameter VIA = 1, parameter NB = 0, parameter NOSELF = 1)
  (`WF12_PORTS, input [11:0] dh_i, output [11:0] dh_o, input s_h, output k_h,
   input fr, input steer, input go_c2, input abort_c2, input go_c2f, input abort_c2f, output c2f_locked, output c2f_failed, input arm_a2, input arm_b2, input cfg_we2, input [7:0] cfg_tto2, input [7:0] cfg_ttn2, output got_a2, output got_b2, output c2_locked, output c2_failed,
   input go_c, input abort_c, input arm_a, input arm_b, input cfg_we, input [7:0] cfg_tto, input [7:0] cfg_ttn,
   output got_a, output got_b, output c_locked, output c_failed,
   input go_s, input start, input abort_s, input s_bit, input s_tail, output s_adv, output s_locked, output s_failed, output s_done,
   input arm_k, input k_grant, input k_idarm, input [7:0] k_idbus, input cfg_kid_we, input [8:0] cfg_kid, output k_hdr, input k_ready, output k_vld, output k_bit, output k_tail, output k_done, output leak);
  wire [5:0] usedf, useds, usedk, usedp_a, usedp_b; wire fbusy, sbusy, kbusy;
  wire [5:0] usedf2; wire fbusy2;
  wire [5:0] usedn1 = usedf | useds | usedk;
  reg [5:0] bk_r, bk2_r;                          // bank latch per virtual face (cluster 1 / core 2): 1 = bank B (NB=1: constant 0, bank A only)
  wire [5:0] bk = NB ? 6'd0 : bk_r, bk2 = NB ? 6'd0 : bk2_r;
  wire [5:0] mB2 = bk2, mA2 = ~bk2;
  wire [5:0] un2A = usedf2 & mA2, un2B = usedf2 & mB2;
  wire [5:0] un1A0 = usedn1 & ~bk, un1B0 = usedn1 & bk;
  wire [5:0] wa0 = wv_i[5:0] & ~usedp_a, wb0 = wv_i[11:6] & ~usedp_b;
  wire [5:0] self1 = NOSELF ? usedn1 : 6'd0, self2 = NOSELF ? usedf2 : 6'd0;     // NOSELF: faces this node already holds, on either bank
  wire [5:0] wa = wa0 & ~un2A & ~self1, wb = NB ? 6'd0 : (wb0 & ~un2B & ~self1);          // what cluster 1 may see
  wire [5:0] wa2 = wa0 & ~un1A0 & ~self2, wb2 = NB ? 6'd0 : (wb0 & ~un1B0 & ~self2);      // what core 2 may see
  wire [5:0] usedn = usedn1;
  wire [5:0] ta = bt_i[5:0], tb2 = NB ? 6'd0 : bt_i[11:6];
  always @(posedge clk) begin : lat
    integer f;
    for (f = 0; f < 6; f = f + 1) if (!usedn[f] && (wa[f] | wb[f] | ta[f] | tb2[f])) bk_r[f] <= (wb[f] | tb2[f]) & ~(wa[f] | ta[f]);
  end
  always @(posedge clk) begin : lat2
    integer f;
    for (f = 0; f < 6; f = f + 1) if (!usedf2[f] && (wa2[f] | wb2[f] | ta[f] | tb2[f])) bk2_r[f] <= (wb2[f] | tb2[f]) & ~(wa2[f] | ta[f]);
  end
  wire [5:0] mB = bk, mA = ~bk;
  wire [5:0] unA = (usedn & mA) | un2A, unB = (usedn & mB) | un2B;
  reg [8:0] kidr = 9'd0; always @(posedge clk) if (cfg_kid_we) kidr <= cfg_kid;
  wire arm_k_eff = arm_k | (SNK & k_idarm & kidr[8] & (k_idbus == kidr[7:0]));
  wire gate = (C1 & (arm_a | arm_b)) | (SNK & arm_k_eff) | fbusy | sbusy | (C2 & (arm_a2 | arm_b2)) | fbusy2;
  wire [5:0] pwa = gate ? 6'd0 : (wv_i[5:0] & ~unA), pwb = gate ? 6'd0 : (wv_i[11:6] & ~unB);
  // virtual inputs of the node cluster
  wire [5:0] nw = wa | wb;
  wire [5:0] nbt = ta | tb2;
  wire [5:0] ndv = (dv_i[5:0] & mA) | (dv_i[11:6] & mB), ndd = (dd_i[5:0] & mA) | (dd_i[11:6] & mB);
  wire [5:0] ndh = (dh_i[5:0] & mA) | (dh_i[11:6] & mB);
  wire [5:0] ndt = (dt_i[5:0] & mA) | (dt_i[11:6] & mB), nrdy = (rdy_i[5:0] & mA) | (rdy_i[11:6] & mB);
  wire [5:0] dhf, dhs, dh2, dhk_unused; wire [5:0] wvf, btf, dvf, ddf, dtf, rdyf, wvs, bts, dvs, dds, dts, rdys, wvk, btk, dvk, ddk, dtk, rdyk;
  localparam [5:0] M1 = C1 ? 6'h3F : 6'h00, M2 = C2 ? 6'h3F : 6'h00, MS = SRC ? 6'h3F : 6'h00, MK = SNK ? 6'h3F : 6'h00;
  // raw outputs of the role modules and their build-time masks
  wire [5:0] wv2, bt2, dv2, dd2, dt2, rdy2; wire c2f_locked0, c2f_failed0;
  wire [5:0] dh20; wire k_h0; wire [5:0] wvf0, btf0, dvf0, ddf0, dtf0, rdyf0, usedf0, wv20, bt20, dv20, dd20, dt20, rdy20, usedf20, wvs0, bts0, dvs0, dds0, dts0, rdys0, useds0, wvk0, btk0, dvk0, ddk0, dtk0, rdyk0, usedk0;
  wire got_a0, got_b0, c_locked0, c_failed0, fbusy0, got_a20, got_b20, c2_locked0, c2_failed0, fbusy20, s_adv0, s_locked0, s_failed0, s_done0, sbusy0, k_hdr0, k_vld0, k_bit0, k_tail0, k_done0, kbusy0;
  assign wvf = wvf0 & M1; assign btf = btf0 & M1; assign dvf = dvf0 & M1; assign ddf = ddf0 & M1; assign dtf = dtf0 & M1; assign rdyf = rdyf0 & M1;
  assign usedf = usedf0 & M1; assign fbusy = fbusy0 & C1; assign got_a = got_a0 & C1; assign got_b = got_b0 & C1; assign c_locked = c_locked0 & C1; assign c_failed = c_failed0 & C1;
  assign dh2 = dh20 & M2; assign wv2 = wv20 & M2; assign bt2 = bt20 & M2; assign dv2 = dv20 & M2; assign dd2 = dd20 & M2; assign dt2 = dt20 & M2; assign rdy2 = rdy20 & M2;
  assign usedf2 = usedf20 & M2; assign fbusy2 = fbusy20 & C2; assign got_a2 = got_a20 & C2; assign got_b2 = got_b20 & C2; assign c2_locked = c2_locked0 & C2; assign c2_failed = c2_failed0 & C2; assign c2f_locked = c2f_locked0 & C2; assign c2f_failed = c2f_failed0 & C2;
  assign dhs = {6{s_h}} & MS; assign dhf = 6'd0; assign k_h = k_h0 & SNK; assign wvs = wvs0 & MS; assign bts = bts0 & MS; assign dvs = dvs0 & MS; assign dds = dds0 & MS; assign dts = dts0 & MS; assign rdys = rdys0 & MS;
  assign useds = useds0 & MS; assign sbusy = sbusy0 & SRC; assign s_adv = s_adv0 & SRC; assign s_locked = s_locked0 & SRC; assign s_failed = s_failed0 & SRC; assign s_done = s_done0 & SRC;
  assign wvk = wvk0 & MK; assign btk = btk0 & MK; assign dvk = dvk0 & MK; assign ddk = ddk0 & MK; assign dtk = dtk0 & MK; assign rdyk = rdyk0 & MK;
  assign usedk = usedk0 & MK; assign kbusy = kbusy0 & SNK; assign k_hdr = k_hdr0 & SNK; assign k_vld = k_vld0 & SNK; assign k_bit = k_bit0 & SNK; assign k_tail = k_tail0 & SNK; assign k_done = k_done0 & SNK;
  wf_func_v5 #(.UNARY(UNARY)) F (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i(nw), .bt_i(nbt), .dv_i(ndv), .dd_i(ndd), .dt_i(ndt), .rdy_i(nrdy),
      .wv_o(wvf0), .bt_o(btf0), .dv_o(dvf0), .dd_o(ddf0), .dt_o(dtf0), .rdy_o(rdyf0), .go(go_c), .abort(abort_c), .arm_a(arm_a), .arm_b(arm_b),
      .cfg_we(cfg_we), .cfg_tto(cfg_tto), .cfg_ttn(cfg_ttn), .got_a(got_a0), .got_b(got_b0), .locked(c_locked0), .failed(c_failed0), .usedf(usedf0), .srcbusy(fbusy0));
  wire [5:0] nw2 = wa2 | wb2;
  wire [5:0] ndv2 = (dv_i[5:0] & mA2) | (dv_i[11:6] & mB2), ndd2 = (dd_i[5:0] & mA2) | (dd_i[11:6] & mB2);
  wire [5:0] ndh2 = (dh_i[5:0] & mA2) | (dh_i[11:6] & mB2);
  wire [5:0] ndt2 = (dt_i[5:0] & mA2) | (dt_i[11:6] & mB2), nrdy2 = (rdy_i[5:0] & mA2) | (rdy_i[11:6] & mB2);
  generate if (FORK) begin: gf2
  wf_func_v11 #(.UNARY(UNARY), .CMDW(CMDW)) F2 (.fr(fr), .steer(steer), .dh_i(ndh2), .dh_o(dh20), .clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i(nw2), .bt_i(nbt), .dv_i(ndv2), .dd_i(ndd2), .dt_i(ndt2), .rdy_i(nrdy2),
      .wv_o(wv20), .bt_o(bt20), .dv_o(dv20), .dd_o(dd20), .dt_o(dt20), .rdy_o(rdy20), .go(go_c2), .abort(abort_c2), .arm_a(arm_a2), .arm_b(arm_b2),
      .cfg_we(cfg_we2), .cfg_tto(cfg_tto2), .cfg_ttn(cfg_ttn2), .go2(go_c2f), .abort2(abort_c2f), .got_a(got_a20), .got_b(got_b20), .locked(c2_locked0), .failed(c2_failed0), .usedf(usedf20), .srcbusy(fbusy20), .locked2(c2f_locked0), .failed2(c2f_failed0));
  end else begin: gp2
  wf_func_v5 #(.UNARY(UNARY)) F2 (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i(nw2), .bt_i(nbt), .dv_i(ndv2), .dd_i(ndd2), .dt_i(ndt2), .rdy_i(nrdy2),
      .wv_o(wv20), .bt_o(bt20), .dv_o(dv20), .dd_o(dd20), .dt_o(dt20), .rdy_o(rdy20), .go(go_c2), .abort(abort_c2), .arm_a(arm_a2), .arm_b(arm_b2),
      .cfg_we(cfg_we2), .cfg_tto(cfg_tto2), .cfg_ttn(cfg_ttn2), .got_a(got_a20), .got_b(got_b20), .locked(c2_locked0), .failed(c2_failed0), .usedf(usedf20), .srcbusy(fbusy20));
  assign dh20 = 6'd0; assign c2f_locked0 = 1'b0; assign c2f_failed0 = 1'b0;
  end endgenerate
  wf_srcp_v1 S (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i(nw), .bt_i(nbt), .dv_i(ndv), .dd_i(ndd), .dt_i(ndt), .rdy_i(nrdy),
      .wv_o(wvs0), .bt_o(bts0), .dv_o(dvs0), .dd_o(dds0), .dt_o(dts0), .rdy_o(rdys0), .go(go_s), .start(start), .abort(abort_s), .s_bit(s_bit), .s_tail(s_tail), .s_adv(s_adv0),
      .locked(s_locked0), .failed(s_failed0), .done(s_done0), .used(useds0), .busy(sbusy0));
  wf_sinkp_v3 K (.dh_i(ndh), .k_h(k_h0), .clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i(nw), .bt_i(nbt), .dv_i(ndv), .dd_i(ndd), .dt_i(ndt), .rdy_i(nrdy),
      .wv_o(wvk0), .bt_o(btk0), .dv_o(dvk0), .dd_o(ddk0), .dt_o(dtk0), .rdy_o(rdyk0), .arm(arm_k_eff), .grant(k_grant), .hdr(k_hdr0), .k_ready(k_ready), .k_vld(k_vld0), .k_bit(k_bit0), .k_tail(k_tail0),
      .done(k_done0), .used(usedk0), .busy(kbusy0));
  wire [5:0] dha, dhb; wire [5:0] wva, bta, dva, dda, dta, rdya, wvb, btb, dvb, ddb, dtb, rdyb; wire lka, lkb, leaka, leakb; wire [2:0] ia, oa, ib, ob;
  generate if (VIA) begin: gv
    wire [6:0] aw, ab, adv, add, adt, adh, ar, bw, bb, bdv, bdd, bdt, bdh, br;
    wf_cell_v8 PA (.dh_i({bdh[6], dh_i[5:0]}), .dh_o(adh), .clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i({bw[6], pwa}), .bt_i({bb[6], bt_i[5:0]}), .dv_i({bdv[6], dv_i[5:0]}), .dd_i({bdd[6], dd_i[5:0]}), .dt_i({bdt[6], dt_i[5:0]}), .rdy_i({br[6], rdy_i[5:0]}),
        .wv_o(aw), .bt_o(ab), .dv_o(adv), .dd_o(add), .dt_o(adt), .rdy_o(ar), .leak(leaka), .mk(), .lkd(lka), .infq(ia), .outfq(oa));
    wf_cell_v8 PB (.dh_i({adh[6], dh_i[11:6]}), .dh_o(bdh), .clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), .wv_i({aw[6], pwb}), .bt_i({ab[6], bt_i[11:6]}), .dv_i({adv[6], dv_i[11:6]}), .dd_i({add[6], dd_i[11:6]}), .dt_i({adt[6], dt_i[11:6]}), .rdy_i({ar[6], rdy_i[11:6]}),
        .wv_o(bw), .bt_o(bb), .dv_o(bdv), .dd_o(bdd), .dt_o(bdt), .rdy_o(br), .leak(leakb), .mk(), .lkd(lkb), .infq(ib), .outfq(ob));
    assign dha = adh[5:0]; assign dhb = bdh[5:0]; assign wva = aw[5:0]; assign bta = ab[5:0]; assign dva = adv[5:0]; assign dda = add[5:0]; assign dta = adt[5:0]; assign rdya = ar[5:0];
    assign wvb = bw[5:0]; assign btb = bb[5:0]; assign dvb = bdv[5:0]; assign ddb = bdd[5:0]; assign dtb = bdt[5:0]; assign rdyb = br[5:0];
  end else begin: gn
    initial $error("wf_mut2_v19 needs VIA=1");
  end endgenerate
  assign usedp_a = lka ? ((6'b000001 << ia) | (6'b000001 << oa)) : 6'd0;
  assign usedp_b = lkb ? ((6'b000001 << ib) | (6'b000001 << ob)) : 6'd0;
  wire [5:0] wvn = wvf | wvs, btn = btf | btk, dvn = dvf | dvs, ddn = (ddf & dvf) | (dds & dvs), dhn = (dhf & dvf) | (dhs & dvs), dtn = (dtf & dvf) | (dts & dvs), rdn = rdyf | rdyk;
  wire [5:0] wvt = NOSELF ? ((wvn & ~usedn1) | (wv2 & ~usedf2)) : (wvn | wv2);
  assign wv_o[5:0]  = (wvt & ~usedp_a) | (wva & ~unA);
  assign wv_o[11:6] = ((NB ? 6'd0 : wvt) & ~usedp_b) | (wvb & ~unB);   // NB=1: a node's wave goes out on bank A only (a wave on bank B could never be answered by a node on bank A)
  assign bt_o[5:0]  = bta | (btn & mA) | (bt2 & mA2);   assign bt_o[11:6]  = btb | (btn & mB) | (bt2 & mB2);
  assign dv_o[5:0]  = dva | (dvn & mA) | (dv2 & mA2);   assign dv_o[11:6]  = dvb | (dvn & mB) | (dv2 & mB2);
  assign dd_o[5:0]  = (dda & dva) | (ddn & mA & dvn) | (dd2 & mA2 & dv2);   assign dd_o[11:6]  = (ddb & dvb) | (ddn & mB & dvn) | (dd2 & mB2 & dv2);
  assign dh_o[5:0]  = (dha & dva) | (dhn & mA & dvn) | (dh2 & mA2 & dv2);   assign dh_o[11:6]  = (dhb & dvb) | (dhn & mB & dvn) | (dh2 & mB2 & dv2);
  assign dt_o[5:0]  = (dta & dva) | (dtn & mA & dvn) | (dt2 & mA2 & dv2);   assign dt_o[11:6]  = (dtb & dvb) | (dtn & mB & dvn) | (dt2 & mB2 & dv2);
  assign rdy_o[5:0] = rdya | (rdn & mA) | (rdy2 & mA2);  assign rdy_o[11:6] = rdyb | (rdn & mB) | (rdy2 & mB2);
  assign leak = leaka | leakb;
endmodule
`default_nettype wire
