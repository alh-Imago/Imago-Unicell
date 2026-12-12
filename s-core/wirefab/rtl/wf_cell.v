// wf_cell - the wirefab WIRE cell (1-bit datapath, 6 faces, no configuration inputs).
//
// Its whole behaviour is set by the tokens that pass through it:
//   wave   : first wave to arrive (lowest face wins a tie) marks the cell with the request
//            id and the face it came from, then forwards the wave to all faces (hop budget -1)
//   bt     : a backtrace pulse from a child face locks the cell: in-face = the marked face,
//            out-face = the face the pulse came from; the pulse is passed on to the parent
//   data   : once locked, one skid-buffered stage moves bits from the in-face to the out-face
//            (1 bit per clock, no combinational ready chain along the path)
//   tail   : the bit flagged tail unlocks the cell as it leaves
//   clear  : a clear pulse with a matching id removes the mark and is forwarded
`include "wf_ports.vh"
module wf_cell #(parameter IDW = 4, parameter TW = 5) (`WF_PORTS);
  reg           mk_v;            // marked by a wave
  reg [IDW-1:0] mk_id;
  reg [2:0]     mk_f;            // face the wave arrived on (towards the source)
  reg [TW-1:0]  mk_ttl;          // hop budget to pass on
  reg           wpend, cpend, bpend;
  reg [2:0]     bt_f;
  reg           lk;              // locked into a path
  reg [2:0]     inf, outf;
  reg           m_v, m_d, m_t;   // main data register
  reg           s_v, s_d, s_t;   // skid register

  // ---- incoming wave (lowest face wins) ----
  reg w_any; reg [2:0] wf; reg [IDW-1:0] wsel; reg [TW-1:0] wtl;
  integer i;
  always @* begin
    w_any = 1'b0; wf = 3'd0; wsel = {IDW{1'b0}}; wtl = {TW{1'b0}};
    for (i = 5; i >= 0; i = i - 1)
      if (wv_i[i] && !mk_v && !lk) begin
        w_any = 1'b1; wf = i[2:0];
        wsel = wid_i[i*IDW +: IDW]; wtl = wttl_i[i*TW +: TW];
      end
  end
  // ---- incoming clear ----
  reg c_any; integer j;
  always @* begin
    c_any = 1'b0;
    for (j = 0; j < 6; j = j + 1)
      if (cv_i[j] && cid_i[j*IDW +: IDW] == mk_id) c_any = 1'b1;
  end
  // ---- incoming backtrace ----
  reg b_any; reg [2:0] btf; integer k;
  always @* begin
    b_any = 1'b0; btf = 3'd0;
    for (k = 5; k >= 0; k = k - 1) if (bt_i[k]) begin b_any = 1'b1; btf = k[2:0]; end
  end
  wire do_bt  = b_any & mk_v & ~lk;
  wire do_clr = mk_v & c_any;

  // ---- data path ----
  wire up_v   = lk & dv_i[inf];
  wire up_d   = dd_i[inf];
  wire up_t   = dt_i[inf];
  wire take   = up_v & ~s_v;
  wire give   = m_v & rdy_i[outf];

  always @(posedge clk) begin
    if (rst) begin
      mk_v <= 1'b0; mk_id <= {IDW{1'b0}}; mk_f <= 3'd0; mk_ttl <= {TW{1'b0}};
      wpend <= 1'b0; cpend <= 1'b0; bpend <= 1'b0; bt_f <= 3'd0;
      lk <= 1'b0; inf <= 3'd0; outf <= 3'd0;
      m_v <= 1'b0; m_d <= 1'b0; m_t <= 1'b0; s_v <= 1'b0; s_d <= 1'b0; s_t <= 1'b0;
    end else begin
      wpend <= 1'b0; cpend <= 1'b0; bpend <= 1'b0;
      if (w_any) begin
        mk_v <= 1'b1; mk_id <= wsel; mk_f <= wf; mk_ttl <= wtl - 1'b1;
        wpend <= (wtl > 1);
      end else if (do_clr) begin
        mk_v <= 1'b0; cpend <= 1'b1;
      end
      if (do_bt) begin
        lk <= 1'b1; inf <= mk_f; outf <= btf; bpend <= 1'b1; bt_f <= mk_f;
      end
      if (give) begin
        if (s_v) begin m_d <= s_d; m_t <= s_t; s_v <= 1'b0; end
        else if (take) begin m_d <= up_d; m_t <= up_t; end
        else m_v <= 1'b0;
        if (m_t) lk <= 1'b0;                   // the tail bit leaves: release
      end else if (take) begin
        if (m_v) begin s_v <= 1'b1; s_d <= up_d; s_t <= up_t; end
        else begin m_v <= 1'b1; m_d <= up_d; m_t <= up_t; end
      end
    end
  end

  assign wv_o   = {6{wpend}};
  assign wid_o  = {6{mk_id}};
  assign wttl_o = {6{mk_ttl}};
  assign cv_o   = {6{cpend}};
  assign cid_o  = {6{mk_id}};
  assign bt_o   = bpend ? (6'b000001 << bt_f) : 6'b000000;
  assign dv_o   = m_v ? (6'b000001 << outf) : 6'b000000;
  assign dd_o   = {6{m_d}};
  assign dt_o   = {6{m_t}};
  assign rdy_o  = (lk & ~s_v) ? (6'b000001 << inf) : 6'b000000;
endmodule
