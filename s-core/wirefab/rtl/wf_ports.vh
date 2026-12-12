// wirefab link bundle: one set of signals per face (6 faces), shared by every module.
// Per face f:  a cell's  *_o[f]  drives the neighbour on face f, which sees it on *_i[opp(f)].
//   wv/wid/wttl : scout wave pulse, request id, remaining hop budget (TTL)
//   bt          : backtrace pulse (travels from the destination back to the source)
//   cv/cid      : clear pulse + request id (flood that removes wave marks)
//   dv/dd/dt    : data valid / data bit / tail flag (to the neighbour on face f)
//   rdy         : ready for data arriving on face f (travels the opposite way)
`define WF_PORTS \
  input clk, input rst, \
  input [5:0] wv_i, input [6*IDW-1:0] wid_i, input [6*TW-1:0] wttl_i, input [5:0] bt_i, \
  input [5:0] cv_i, input [6*IDW-1:0] cid_i, \
  input [5:0] dv_i, input [5:0] dd_i, input [5:0] dt_i, input [5:0] rdy_i, \
  output [5:0] wv_o, output [6*IDW-1:0] wid_o, output [6*TW-1:0] wttl_o, output [5:0] bt_o, \
  output [5:0] cv_o, output [6*IDW-1:0] cid_o, \
  output [5:0] dv_o, output [5:0] dd_o, output [5:0] dt_o, output [5:0] rdy_o
