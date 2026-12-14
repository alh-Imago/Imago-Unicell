// wf_cell_v5_half_v1.v (ledger #1981): DROP-IN for wf_cell_v5 (same module name and pins) with ONE data stage instead of main + skid: a cell takes a bit only when empty, so a stream moves at 1 bit per 2 clocks. Smaller (plain two-bank wire cell 174 -> 158 Xilinx LUT) and passes the 40 + 40 random-placement chain runs, but the data phase is longer (45 -> 77 clocks for the 33-bit chain). NOT adopted as the default. Clone of wf_cell_v5.v, which is unchanged.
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
module wf_cell_v5 (`WF7_PORTS, output leak, output mk, output lkd, output [2:0] infq, output [2:0] outfq);
  assign mk = mk_v; assign lkd = lk; assign infq = inf; assign outfq = outf;   // v4 = v3 plus these pins, for the two-layer and work cells (ledger #1953)
  assign leak = mk_v | lk | m_v | s_v;   // v3 = v2 plus this pin (hierarchical reads are undriven in yosys)
  reg       mk_v; reg [2:0] mk_f;
  reg       wpend, bpend; reg [2:0] bt_f;
  reg       lk;  reg [2:0] inf, outf;
  reg       m_v, m_d, m_t, s_v, s_d, s_t;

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
  wire take = up_v & ~m_v;
  wire give = m_v & rdy_i[outf];

  always @(posedge clk) begin
    if (rst) begin
      mk_v <= 1'b0; mk_f <= 3'd0; wpend <= 1'b0; bpend <= 1'b0; bt_f <= 3'd0;
      lk <= 1'b0; inf <= 3'd0; outf <= 3'd0;
      m_v <= 1'b0; m_d <= 1'b0; m_t <= 1'b0; s_v <= 1'b0; s_d <= 1'b0; s_t <= 1'b0;
    end else begin
      wpend <= 1'b0; bpend <= 1'b0;
      if (clr_all) mk_v <= 1'b0;
      else if (do_wave) begin mk_v <= 1'b1; mk_f <= wf; wpend <= ~halt; end
      if (do_bt) begin lk <= 1'b1; inf <= mk_f; outf <= btf; bpend <= 1'b1; bt_f <= mk_f; end
      if (give) begin
        m_v <= 1'b0;
        if (m_t) lk <= 1'b0;
      end else if (take) begin
        m_v <= 1'b1; m_d <= up_d; m_t <= up_t;
      end
    end
  end

  assign wv_o  = {7{wpend}};
  assign bt_o  = bpend ? (7'b0000001 << bt_f) : 7'b0000000;
  assign dv_o  = m_v ? (7'b0000001 << outf) : 7'b0000000;
  assign dd_o  = {7{m_d}};
  assign dt_o  = {7{m_t}};
  assign rdy_o = (lk & ~m_v) ? (7'b0000001 << inf) : 7'b0000000;
endmodule
