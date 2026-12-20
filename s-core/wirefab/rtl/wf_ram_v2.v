// wf_ram_v2.v (ledger #2136): wf_ram_v1.v (left as is) with a 10-bit address: 1024 words x 32 bits, ONE access per clock, the same host/engine interface and the same timing as v1
// (a write is stored at the clock edge after the request; a read appears on rdata ONE clock after the request, rv_h / rv_e high in that clock; a read in the clock after a write of the
// same address returns the NEW word). Made for the grids above 128 cells (gen_grid_v39 --ram10): page 0 (0x000-0x0FF) = script, config word 0xC0, TOL 0xC1; page 1 (0x100 + cell) = the
// sink table; page 2 (0x200 + cell) = the source words. One array, block RAM (Vivado/Kintex: 32 x 36 Kbit tiles at most; the Tang shape of v1 is not used here).
`default_nettype none
module wf_ram_v2
  (input wire clk, input wire own_eng,
   input wire [9:0] h_addr, input wire h_we, input wire [31:0] h_wd, input wire h_re,
   input wire [9:0] e_addr, input wire e_we, input wire [31:0] e_wd, input wire e_re,
   output wire [31:0] rdata, output reg rv_h, output reg rv_e);
  wire [9:0] a = own_eng ? e_addr : h_addr;
  wire we = own_eng ? e_we : h_we;
  wire [31:0] wd = own_eng ? e_wd : h_wd;
  wire re = own_eng ? e_re : h_re;
  initial begin rv_h = 1'b0; rv_e = 1'b0; end
  always @(posedge clk) begin rv_e <= own_eng & e_re & ~e_we; rv_h <= ~own_eng & h_re & ~h_we; end
  (* ram_style = "block" *) reg [31:0] m [0:1023];
  reg [31:0] q;
`ifndef SYNTHESIS
  integer zi; initial for (zi = 0; zi < 1024; zi = zi + 1) m[zi] = 32'd0;
`endif
  always @(posedge clk) begin if (we) m[a] <= wd; q <= m[a]; end
  assign rdata = q;
endmodule
`default_nettype wire
