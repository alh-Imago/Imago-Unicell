// wf_ebufr_v1.v (ledger #2070): a REGISTERED copy of the header engine's address wires, one per group of cells. Unlike wf_ebuf_v1 (a LUT, no clock) this is a flip-flop per bit: the group sees the engine's wires one clock late, and the long wire from the engine to the group is cut in two short ones (a flip-flop in the middle), which is what the router needs on a bigger grid.
module wf_ebufr_v1 #(parameter N = 1) (input clk, input [N-1:0] i, output [N-1:0] o);
  reg [N-1:0] r = {N{1'b0}};
  always @(posedge clk) r <= i;
  assign o = r;
endmodule
