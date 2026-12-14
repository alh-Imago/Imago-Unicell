// wf_cell_v6.v (ledger #2005) - wf_cell_v5 (left unchanged) with NL LOCK SLOTS: the same seven ports (six faces + the vertical link), the same single mark,
// but up to NL through paths can be held at once, as long as they use different ports (every port carries one path).
//   - the wave marks the unit once per header (mk_v/mk_f), exactly as before; it is only taken on ports no slot uses, and only while a slot is free;
//   - the backtrace takes the lowest free slot: slot s holds (inf = port the wave came in on, outf = port the backtrace came in on);
//   - each slot has its own one-bit data stage and skid register, and frees itself when its tail bit leaves;
//   - the unit's waves go out only on ports no slot uses.
// NL = 1 is the same unit as wf_cell_v5 (checked by the plug tests, ledger #2005). `used` is the mask of ports held by slots (bit 6 = vertical link).
`default_nettype none
module wf_cell_v6 #(parameter NL = 1)
  (input clk, input rst, input halt, input clr_all,
   input [6:0] wv_i, input [6:0] bt_i, input [6:0] dv_i, input [6:0] dd_i, input [6:0] dt_i, input [6:0] rdy_i,
   output [6:0] wv_o, output [6:0] bt_o, output [6:0] dv_o, output [6:0] dd_o, output [6:0] dt_o, output [6:0] rdy_o,
   output leak, output mk, output [6:0] used);
  reg       mk_v; reg [2:0] mk_f;
  reg       wpend, bpend; reg [2:0] bt_f;
  reg [NL-1:0] lk, m_v, m_d, m_t, s_v, s_d, s_t;
  reg [3*NL-1:0] inf, outf;
  assign mk = mk_v;

  // ports held by slots
  reg [6:0] busy; integer a;
  always @* begin
    busy = 7'd0;
    for (a = 0; a < NL; a = a + 1) if (lk[a]) busy = busy | (7'd1 << inf[3*a +: 3]) | (7'd1 << outf[3*a +: 3]);
  end
  assign used = busy;
  // first free slot
  reg fany; reg [7:0] fs; integer b;
  always @* begin
    fany = 1'b0; fs = 8'd0;
    for (b = NL - 1; b >= 0; b = b - 1) if (!lk[b]) begin fany = 1'b1; fs = b; end
  end
  wire [6:0] wv_m = wv_i & ~busy;
  reg w_any; reg [2:0] wf; integer i;
  always @* begin
    w_any = 1'b0; wf = 3'd0;
    for (i = 6; i >= 0; i = i - 1) if (wv_m[i]) begin w_any = 1'b1; wf = i[2:0]; end
  end
  reg b_any; reg [2:0] btf; integer k;
  always @* begin
    b_any = 1'b0; btf = 3'd0;
    for (k = 6; k >= 0; k = k - 1) if (bt_i[k]) begin b_any = 1'b1; btf = k[2:0]; end
  end
  wire do_wave = w_any & ~mk_v & fany;
  wire do_bt   = b_any & mk_v & fany;
  assign leak = mk_v | (|lk) | (|m_v) | (|s_v);

  always @(posedge clk) begin
    if (rst) begin
      mk_v <= 1'b0; mk_f <= 3'd0; wpend <= 1'b0; bpend <= 1'b0; bt_f <= 3'd0;
    end else begin
      wpend <= 1'b0; bpend <= 1'b0;
      if (clr_all) mk_v <= 1'b0;
      else if (do_wave) begin mk_v <= 1'b1; mk_f <= wf; wpend <= ~halt; end
      if (do_bt) begin bpend <= 1'b1; bt_f <= mk_f; end
    end
  end

  genvar g;
  generate for (g = 0; g < NL; g = g + 1) begin : sl
    wire [2:0] fi = inf[3*g +: 3], fo = outf[3*g +: 3];
    wire up_v = lk[g] & dv_i[fi];
    wire up_d = dd_i[fi];
    wire up_t = dt_i[fi];
    wire take = up_v & ~s_v[g];
    wire give = m_v[g] & rdy_i[fo];
    always @(posedge clk) begin
      if (rst) begin
        lk[g] <= 1'b0; inf[3*g +: 3] <= 3'd0; outf[3*g +: 3] <= 3'd0;
        m_v[g] <= 1'b0; m_d[g] <= 1'b0; m_t[g] <= 1'b0; s_v[g] <= 1'b0; s_d[g] <= 1'b0; s_t[g] <= 1'b0;
      end else begin
        if (do_bt && fs == g) begin lk[g] <= 1'b1; inf[3*g +: 3] <= mk_f; outf[3*g +: 3] <= btf; end
        if (give) begin
          if (s_v[g]) begin m_d[g] <= s_d[g]; m_t[g] <= s_t[g]; s_v[g] <= 1'b0; end
          else if (take) begin m_d[g] <= up_d; m_t[g] <= up_t; end
          else m_v[g] <= 1'b0;
          if (m_t[g]) lk[g] <= 1'b0;
        end else if (take) begin
          if (m_v[g]) begin s_v[g] <= 1'b1; s_d[g] <= up_d; s_t[g] <= up_t; end
          else begin m_v[g] <= 1'b1; m_d[g] <= up_d; m_t[g] <= up_t; end
        end
      end
    end
  end endgenerate

  // outputs: every slot drives only its own two ports
  reg [6:0] o_dv, o_dd, o_dt, o_rdy; integer c;
  always @* begin
    o_dv = 7'd0; o_dd = 7'd0; o_dt = 7'd0; o_rdy = 7'd0;
    for (c = 0; c < NL; c = c + 1) begin
      if (m_v[c]) begin
        o_dv = o_dv | (7'd1 << outf[3*c +: 3]);
        if (m_d[c]) o_dd = o_dd | (7'd1 << outf[3*c +: 3]);
        if (m_t[c]) o_dt = o_dt | (7'd1 << outf[3*c +: 3]);
      end
      if (lk[c] & ~s_v[c]) o_rdy = o_rdy | (7'd1 << inf[3*c +: 3]);
    end
  end
  assign wv_o  = {7{wpend}} & ~busy;
  assign bt_o  = bpend ? (7'b0000001 << bt_f) : 7'b0000000;
  assign dv_o  = o_dv;
  assign dd_o  = o_dd;
  assign dt_o  = o_dt;
  assign rdy_o = o_rdy;
endmodule
`default_nettype wire
