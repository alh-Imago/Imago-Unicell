// wf_cell_v6_onehot_v1.v (ledger #1981): wf_cell_v5 with one-hot face state (size experiment ONLY, not simulated, infq/outfq TIED TO 0 in this file (the 84-LUT figure had them re-encoded; with them tied the cell is 76 LUT)). 75 -> 84 Xilinx LUT, 19 -> 31 FF: no gain, kept as a record. Module name wf_cell_v6.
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
module wf_cell_v6 (`WF7_PORTS, output leak, output mk, output lkd, output [2:0] infq, output [2:0] outfq);
  reg       mk_v; reg [6:0] mk_h;
  reg       wpend, bpend;
  reg       lk;  reg [6:0] inf_h, outf_h;
  reg       m_v, m_d, m_t, s_v, s_d, s_t;
  assign mk = mk_v; assign lkd = lk;
  assign infq = 3'd0;
  assign outfq = 3'd0;
  assign leak = mk_v | lk | m_v | s_v;
  wire [6:0] wfh, bfh;
  genvar g;
  generate for (g = 0; g < 7; g = g + 1) begin : pr
    if (g == 0) begin assign wfh[0] = wv_i[0]; assign bfh[0] = bt_i[0]; end
    else begin assign wfh[g] = wv_i[g] & ~|wv_i[g-1:0]; assign bfh[g] = bt_i[g] & ~|bt_i[g-1:0]; end
  end endgenerate
  wire w_any = |wv_i; wire b_any = |bt_i;
  wire do_wave = w_any & ~mk_v & ~lk;
  wire do_bt   = b_any & mk_v & ~lk;
  wire up_v = lk & |(dv_i & inf_h);
  wire up_d = |(dd_i & inf_h);
  wire up_t = |(dt_i & inf_h);
  wire take = up_v & ~s_v;
  wire give = m_v & |(rdy_i & outf_h);
  always @(posedge clk) begin
    if (rst) begin
      mk_v <= 1'b0; mk_h <= 7'd0; wpend <= 1'b0; bpend <= 1'b0;
      lk <= 1'b0; inf_h <= 7'd0; outf_h <= 7'd0;
      m_v <= 1'b0; m_d <= 1'b0; m_t <= 1'b0; s_v <= 1'b0; s_d <= 1'b0; s_t <= 1'b0;
    end else begin
      wpend <= 1'b0; bpend <= 1'b0;
      if (clr_all) mk_v <= 1'b0;
      else if (do_wave) begin mk_v <= 1'b1; mk_h <= wfh; wpend <= ~halt; end
      if (do_bt) begin lk <= 1'b1; inf_h <= mk_h; outf_h <= bfh; bpend <= 1'b1; end
      if (give) begin
        if (s_v) begin m_d <= s_d; m_t <= s_t; s_v <= 1'b0; end
        else if (take) begin m_d <= up_d; m_t <= up_t; end
        else m_v <= 1'b0;
        if (m_t) lk <= 1'b0;
      end else if (take) begin
        if (m_v) begin s_v <= 1'b1; s_d <= up_d; s_t <= up_t; end
        else begin m_v <= 1'b1; m_d <= up_d; m_t <= up_t; end
      end
    end
  end
  assign wv_o  = {7{wpend}};
  assign bt_o  = inf_h & {7{bpend}};
  assign dv_o  = outf_h & {7{m_v}};
  assign dd_o  = {7{m_d}};
  assign dt_o  = {7{m_t}};
  assign rdy_o = inf_h & {7{lk & ~s_v}};
endmodule

