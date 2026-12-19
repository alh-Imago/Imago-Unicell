// wf_bram_v1.v (ledger #2091): a block-RAM buffer of NB x 32 words x 32 bits, ONE address for read and write (the shape of wf_ram_v1 IMPL = 1, the only block-RAM shape that read correctly on the Tang Nano 20K in the board probe: reg [31:0] m [0:31] per block, one address, q <= m[a]). NB blocks of 32 words, so NB x 32 words in all (NB = 16: 512 words, 16 of the 46 BSRAM).
// Read: the word appears on q ONE clock after the address; write: stored at the clock edge when we is high. A read in the clock of a write to the same address is not defined; the owner must not do it.
`default_nettype none
module wf_bram_v1 #(parameter NB = 16, parameter AW = 9)
  (input wire clk, input wire [AW-1:0] a, input wire we, input wire [31:0] wd, output wire [31:0] q);
  localparam SB = AW - 5;
  wire [SB-1:0] bsel = a[AW-1:5]; reg [SB-1:0] bsel_q; always @(posedge clk) bsel_q <= bsel;
  wire [32*NB-1:0] qbus;
  genvar g;
  generate for (g = 0; g < NB; g = g + 1) begin : bk
    (* ram_style = "block" *) reg [31:0] m [0:31];
    reg [31:0] qq;
    wire en = we & (bsel == g);
`ifndef SYNTHESIS
    integer zi; initial for (zi = 0; zi < 32; zi = zi + 1) m[zi] = 32'd0;
`endif
    always @(posedge clk) begin if (en) m[a[4:0]] <= wd; qq <= m[a[4:0]]; end
    assign qbus[32 * g +: 32] = qq;
  end endgenerate
  assign q = qbus[32 * bsel_q +: 32];
endmodule
`default_nettype wire
