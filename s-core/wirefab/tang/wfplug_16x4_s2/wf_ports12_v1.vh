// wirefab 12-port bundle (ledger #1961): every face has TWO ports, bank A = bits [5:0] and bank B = bits [11:6]; bit f+6*bank. The two banks are separate wires.
`define WF12_PORTS \
  input clk, input rst, input halt, input clr_all, \
  input [11:0] wv_i, input [11:0] bt_i, \
  input [11:0] dv_i, input [11:0] dd_i, input [11:0] dt_i, input [11:0] rdy_i, \
  output [11:0] wv_o, output [11:0] bt_o, \
  output [11:0] dv_o, output [11:0] dd_o, output [11:0] dt_o, output [11:0] rdy_o
