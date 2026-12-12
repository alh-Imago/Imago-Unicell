// wirefab v2 link bundle. One header (path request) is in flight at a time, so a wave
// carries no request id and no hop budget. The LOADER owns two global wires:
//   halt    : stop forwarding the wave (set when the destination has answered)
//   clr_all : remove every wave mark in one clock (locked paths keep their lock)
// Per face f: a cell's *_o[f] drives the neighbour on face f, which sees it on *_i[opp(f)].
//   wv : scout wave pulse   bt : backtrace pulse   dv/dd/dt : data valid / bit / tail   rdy : ready
`define WF2_PORTS \
  input clk, input rst, input halt, input clr_all, \
  input [5:0] wv_i, input [5:0] bt_i, \
  input [5:0] dv_i, input [5:0] dd_i, input [5:0] dt_i, input [5:0] rdy_i, \
  output [5:0] wv_o, output [5:0] bt_o, \
  output [5:0] dv_o, output [5:0] dd_o, output [5:0] dt_o, output [5:0] rdy_o
