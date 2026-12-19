// wf_cell_v12.v (ledger #2089): wf_cell_v9 (left as is) plus the TIME-OUT of a held lock (tick_i: one pulse every TOL clocks, from one counter in the top; one flag act per cell: set by data or by the lock, cleared at each tick; a held lock that finds act clear at a tick, i.e. saw no data for a whole tick period, is released, so the time-out lies between 1 and 2 ticks; tick_i = 0 never fires). The cost was measured with wf_cell_v11.v (ledger #2088).
// wf_cell_v9.v (ledger #2084): wf_cell_v5 (left as is) plus HELD ROUTES: input perm_i (latched into pm when the cell locks: the route is held) and rel_i (the tail releases a held lock). With perm_i = 0 and rel_i = 0 the cell behaves as wf_cell_v5 except that leak does not count a held lock. Was:
// wf_cell_v5.v - wf_cell_v4 with SEVEN ports (six faces + a vertical link to the other layer); otherwise the same logic (ledger #1964). Was wf_cell_v4.v - clone of wf_cell_v3 with the lock state brought out (mk, lkd, infq, outfq); logic unchanged.
// wf_cell_v3 (clone of wf_cell_v2 plus a leak pin) - was wf_cell_v2 - leaner wirefab WIRE cell (clone of wf_cell.v; v1 is kept unchanged).
// Because the loader launches one header at a time, the cell needs no request id, no hop
// budget and no clear flood: a wave marks it (and the face it came from), the loader's halt
// wire stops the wave, the backtrace pulse locks it, and the loader's clr_all wire removes
// every mark in one clock. Data path unchanged: one skid-buffered stage, 1 bit per clock,
// the tail bit unlocks the cell.
// SEVEN-PORT version for the via cell (ledger #1964): ports 0..5 are the six faces, port 6 is the VERTICAL link to the same cell on the other layer.
`define WF7_PORTS \
  input clk, input rst, input halt, input clr_all, \
  input [6:0] wv_i, input [6:0] bt_i, input [6:0] dv_i, input [6:0] dd_i, input [6:0] dt_i, input [6:0] rdy_i, \
  output [6:0] wv_o, output [6:0] bt_o, output [6:0] dv_o, output [6:0] dd_o, output [6:0] dt_o, output [6:0] rdy_o
module wf_cell_v12 (`WF7_PORTS, input perm_i, input rel_i, input tick_i, output leak, output mk, output lkd, output [2:0] infq, output [2:0] outfq);
  assign mk = mk_v; assign lkd = lk; assign infq = inf; assign outfq = outf;   // v4 = v3 plus these pins, for the two-layer and work cells (ledger #1953)
  assign leak = mk_v | (lk & ~pm) | m_v | s_v;   // v9: a HELD lock is not leftover state   // v3 = v2 plus this pin (hierarchical reads are undriven in yosys)
  reg       mk_v; reg [2:0] mk_f;
  reg       wpend, bpend; reg [2:0] bt_f;
  reg       lk;  reg [2:0] inf, outf; reg pm;
  reg       m_v, m_d, m_t, s_v, s_d, s_t;
  reg act;   // v12: TIME-OUT of a held lock: a shared tick and one activity flag per cell

  reg w_any; reg [2:0] wf; integer i;
  always @* begin
    w_any = 1'b0; wf = 3'd0;
    for (i = 6; i >= 0; i = i - 1) if (wv_i[i]) begin w_any = 1'b1; wf = i[2:0]; end
  end
  reg b_any; reg [2:0] btf; integer k;
  always @* begin
    b_any = 1'b0; btf = 3'd0;
    for (k = 6; k >= 0; k = k - 1) if (bt_i[k]) begin b_any = 1'b1; btf = k[2:0]; end
  end
  wire do_wave = w_any & ~mk_v & ~lk;
  wire do_bt   = b_any & mk_v & ~lk;

  wire up_v = lk & dv_i[inf];
  wire up_d = dd_i[inf];
  wire up_t = dt_i[inf];
  wire take = up_v & ~s_v;
  wire give = m_v & rdy_i[outf];

  always @(posedge clk) begin
    if (rst) begin
      mk_v <= 1'b0; mk_f <= 3'd0; wpend <= 1'b0; bpend <= 1'b0; bt_f <= 3'd0;
      lk <= 1'b0; inf <= 3'd0; outf <= 3'd0; pm <= 1'b0; act <= 1'b0;
      m_v <= 1'b0; m_d <= 1'b0; m_t <= 1'b0; s_v <= 1'b0; s_d <= 1'b0; s_t <= 1'b0;
    end else begin
      wpend <= 1'b0; bpend <= 1'b0;
      if (give || do_bt) act <= 1'b1;
      if (tick_i) begin
        act <= give | do_bt;
        if (lk && pm && !act && !give) begin lk <= 1'b0; pm <= 1'b0; m_v <= 1'b0; s_v <= 1'b0; end   // a whole tick period without data: the held lock is released
      end
      if (clr_all) mk_v <= 1'b0;
      else if (do_wave) begin mk_v <= 1'b1; mk_f <= wf; wpend <= ~halt; end
      if (do_bt) begin lk <= 1'b1; pm <= perm_i; inf <= mk_f; outf <= btf; bpend <= 1'b1; bt_f <= mk_f; end   // v9: pm = held (perm_i = the HOLD bit of the run that sets the route up)
      if (give) begin
        if (s_v) begin m_d <= s_d; m_t <= s_t; s_v <= 1'b0; end
        else if (take) begin m_d <= up_d; m_t <= up_t; end
        else m_v <= 1'b0;
        if (m_t && (!pm || rel_i)) begin lk <= 1'b0; pm <= 1'b0; end   // v9: the tail releases the lock unless the route is held; a run with rel_i set releases held routes the tail passes
      end else if (take) begin
        if (m_v) begin s_v <= 1'b1; s_d <= up_d; s_t <= up_t; end
        else begin m_v <= 1'b1; m_d <= up_d; m_t <= up_t; end
      end
    end
  end

  assign wv_o  = {7{wpend}};
  assign bt_o  = bpend ? (7'b0000001 << bt_f) : 7'b0000000;
  assign dv_o  = m_v ? (7'b0000001 << outf) : 7'b0000000;
  assign dd_o  = {7{m_d}};
  assign dt_o  = {7{m_t}};
  assign rdy_o = (lk & ~s_v) ? (7'b0000001 << inf) : 7'b0000000;
endmodule
