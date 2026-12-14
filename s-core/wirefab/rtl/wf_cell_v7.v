// wf_cell_v7.v (ledger #2005, second cell of the day): wf_cell_v6 (left as is) with each slot's two ports stored ONE-HOT (7 bits each) instead of as 3-bit numbers: no shifters/decoders, the port masks are plain ORs and ANDs. More flip-flops, fewer LUT4. Same behaviour.
// wf_cell_v6.v (ledger #2005) - wf_cell_v5 (left unchanged) with NL LOCK SLOTS: the same seven ports (six faces + the vertical link), the same single mark,
// but up to NL through paths can be held at once, as long as they use different ports (every port carries one path).
//   - the wave marks the unit once per header (mk_v/mk_f), exactly as before; it is only taken on ports no slot uses, and only while a slot is free;
//   - the backtrace takes the lowest free slot: slot s holds (inf = port the wave came in on, outf = port the backtrace came in on);
//   - each slot has its own one-bit data stage and skid register, and frees itself when its tail bit leaves;
//   - the unit's waves go out only on ports no slot uses.
// NL = 1 is the same unit as wf_cell_v5 (checked by the plug tests, ledger #2005). `used` is the mask of ports held by slots (bit 6 = vertical link).
`default_nettype none
module wf_cell_v7 #(parameter NL = 1)
  (input clk, input rst, input halt, input clr_all,
   input [6:0] wv_i, input [6:0] bt_i, input [6:0] dv_i, input [6:0] dd_i, input [6:0] dt_i, input [6:0] rdy_i,
   output [6:0] wv_o, output [6:0] bt_o, output [6:0] dv_o, output [6:0] dd_o, output [6:0] dt_o, output [6:0] rdy_o,
   output leak, output mk, output [6:0] used);
  reg       mk_v;
  reg       wpend, bpend;
  reg [NL-1:0] lk, m_v, m_d, m_t, s_v, s_d, s_t;
  reg [7*NL-1:0] inf, outf;   // one-hot
  assign mk = mk_v;

  // ports held by slots
  reg [6:0] busy; integer a;
  always @* begin
    busy = 7'd0;
    for (a = 0; a < NL; a = a + 1) if (lk[a]) busy = busy | inf[7*a +: 7] | outf[7*a +: 7];
  end
  assign used = busy;
  // first free slot
  reg fany; reg [7:0] fs; integer b;
  always @* begin
    fany = 1'b0; fs = 8'd0;
    for (b = NL - 1; b >= 0; b = b - 1) if (!lk[b]) begin fany = 1'b1; fs = b; end
  end
  wire [6:0] wv_m = wv_i & ~busy;
  wire [6:0] wv_oh = wv_m & ~(wv_m - 7'd1);   // lowest set wave port, one-hot
  wire [6:0] bt_oh = bt_i & ~(bt_i - 7'd1);   // lowest set backtrace port, one-hot
  wire w_any = |wv_m, b_any = |bt_i;
  wire do_wave = w_any & ~mk_v & fany;
  wire do_bt   = b_any & mk_v & fany;
  reg [6:0] mk_oh, btq_oh;
  assign leak = mk_v | (|lk) | (|m_v) | (|s_v);

  always @(posedge clk) begin
    if (rst) begin
      mk_v <= 1'b0; mk_oh <= 7'd0; wpend <= 1'b0; bpend <= 1'b0; btq_oh <= 7'd0;
    end else begin
      wpend <= 1'b0; bpend <= 1'b0;
      if (clr_all) mk_v <= 1'b0;
      else if (do_wave) begin mk_v <= 1'b1; mk_oh <= wv_oh; wpend <= ~halt; end
      if (do_bt) begin bpend <= 1'b1; btq_oh <= mk_oh; end
    end
  end

  genvar g;
  generate for (g = 0; g < NL; g = g + 1) begin : sl
    wire [6:0] fi = inf[7*g +: 7], fo = outf[7*g +: 7];
    wire up_v = lk[g] & (|(dv_i & fi));
    wire up_d = |(dd_i & fi);
    wire up_t = |(dt_i & fi);
    wire take = up_v & ~s_v[g];
    wire give = m_v[g] & (|(rdy_i & fo));
    always @(posedge clk) begin
      if (rst) begin
        lk[g] <= 1'b0; inf[7*g +: 7] <= 7'd0; outf[7*g +: 7] <= 7'd0;
        m_v[g] <= 1'b0; m_d[g] <= 1'b0; m_t[g] <= 1'b0; s_v[g] <= 1'b0; s_d[g] <= 1'b0; s_t[g] <= 1'b0;
      end else begin
        if (do_bt && fs == g) begin lk[g] <= 1'b1; inf[7*g +: 7] <= mk_oh; outf[7*g +: 7] <= bt_oh; end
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
        o_dv = o_dv | outf[7*c +: 7];
        if (m_d[c]) o_dd = o_dd | outf[7*c +: 7];
        if (m_t[c]) o_dt = o_dt | outf[7*c +: 7];
      end
      if (lk[c] & ~s_v[c]) o_rdy = o_rdy | inf[7*c +: 7];
    end
  end
  assign wv_o  = {7{wpend}} & ~busy;
  assign bt_o  = {7{bpend}} & btq_oh;
  assign dv_o  = o_dv;
  assign dd_o  = o_dd;
  assign dt_o  = o_dt;
  assign rdy_o = o_rdy;
endmodule
`default_nettype wire
