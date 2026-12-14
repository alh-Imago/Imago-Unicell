// wf_ram_v1.v (ledger #1991): the RAM side of the wirefab loader. 256 words x 32 bits, ONE access per clock (read or write), two requesters: the HOST (serial commands) and the
// ENGINE (the on-card header engine and the source/sink side), selected by own_eng. The host owns the RAM while the engine is idle, the engine owns it while it runs.
// Interface (identical for both implementations):
//   address a, write enable we, write data wd, read enable re, all taken from the owner's set (h_* or e_*).
//   WRITE: the word is stored at the clock edge after the request.   READ: the word appears on rdata ONE clock after the request clock edge, with rv_h / rv_e high in that clock
//   (rv_e for an engine read, rv_h for a host read). Do not assert re and we together (the write wins; the read data is then not defined).  A read in the clock after a write to the
//   same address returns the NEW word.  A read in the same clock as a write to the same address is not supported.
//   Power-up contents: LUT RAM and the block RAM shape used here are both zero on the card when loaded; the host should not rely on it (write what you read).
// IMPL = 0: LUT RAM (distributed, one 256 x 32 array). Proven on the Tang in the S-Core pool builds (tests A and C of the v5 board run, s-core/latest.md).
// IMPL = 1: block RAM, 8 blocks of 32 words x 32 bits, single port. That is the ONE block-RAM shape that the board probe (s-core/latest.md "Block-RAM probe, board result 3") found to
//           read correctly on this chip and toolchain; every narrower single-port shape failed. The coding below is the one of s-core/fpga/bram_char_top.v (reg [31:0] m [0:31]; one
//           address for read and write; q <= m[a]). Uses 8 of the 46 BSRAM blocks and almost no LUT RAM.
`default_nettype none
module wf_ram_v1 #(parameter IMPL = 0)
  (input wire clk, input wire own_eng,
   input wire [7:0] h_addr, input wire h_we, input wire [31:0] h_wd, input wire h_re,
   input wire [7:0] e_addr, input wire e_we, input wire [31:0] e_wd, input wire e_re,
   output wire [31:0] rdata, output reg rv_h, output reg rv_e);
  wire [7:0] a = own_eng ? e_addr : h_addr;
  wire we = own_eng ? e_we : h_we;
  wire [31:0] wd = own_eng ? e_wd : h_wd;
  wire re = own_eng ? e_re : h_re;
  initial begin rv_h = 1'b0; rv_e = 1'b0; end
  always @(posedge clk) begin rv_e <= own_eng & e_re & ~e_we; rv_h <= ~own_eng & h_re & ~h_we; end
  generate if (IMPL == 0) begin : g_lut
    (* ram_style = "distributed" *) reg [31:0] m [0:255];
    reg [31:0] q;
`ifndef SYNTHESIS
    integer zi; initial for (zi = 0; zi < 256; zi = zi + 1) m[zi] = 32'd0;
`endif
    always @(posedge clk) begin if (we) m[a] <= wd; q <= m[a]; end
    assign rdata = q;
  end else begin : g_blk
    wire [2:0] bsel = a[7:5]; reg [2:0] bsel_q; always @(posedge clk) bsel_q <= bsel;
    wire [255:0] qbus;
    genvar g;
    for (g = 0; g < 8; g = g + 1) begin : bk
      (* ram_style = "block" *) reg [31:0] m [0:31];
      reg [31:0] q;
      wire en = we & (bsel == g);
`ifndef SYNTHESIS
      integer zi; initial for (zi = 0; zi < 32; zi = zi + 1) m[zi] = 32'd0;
`endif
      always @(posedge clk) begin if (en) m[a[4:0]] <= wd; q <= m[a[4:0]]; end
      assign qbus[32 * g +: 32] = q;
    end
    assign rdata = qbus[32 * bsel_q +: 32];
  end endgenerate
endmodule
`default_nettype wire
