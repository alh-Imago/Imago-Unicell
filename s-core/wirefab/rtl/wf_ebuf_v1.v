// wf_ebuf_v1.v (ledger #2063): a LUT buffer for the header engine's address wires. One copy of the wires per GROUP of cells (a line of cells along the shorter side of the grid), so every copy feeds only that group's decoders instead of all 20 cells. No clock, no delay: in the simulation (-DSIM) it is a plain assign, in the build each bit is a real LUT4 (INIT AAAA: output = input 0), which synthesis and place-and-route keep as a separate net.
module wf_ebuf_v1 #(parameter N = 1) (input [N-1:0] i, output [N-1:0] o);
`ifdef SIM
  assign o = i;
`else
  genvar g;
  generate for (g = 0; g < N; g = g + 1) begin : b
    LUT4 #(.INIT(16'hAAAA)) l (.I0(i[g]), .I1(1'b0), .I2(1'b0), .I3(1'b0), .F(o[g]));
  end endgenerate
`endif
endmodule
