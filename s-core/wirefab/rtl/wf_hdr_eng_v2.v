// wf_hdr_eng_v2.v (ledger #2051): wf_hdr_eng_v1 (left as is) with one more output, slop = header bits [24:22]: the SLICE operation of this route (0 = none; 1 not, 2 delay, 3 negate, 4 running xor, 5 running or, 6 increment, 7 none). On a route that starts at a source it names the in-slice of that source, on a route that ends at a sink the out-slice of that sink channel. Otherwise as v1 (bits [30:25] stay reserved).
// wf_hdr_eng_v1.v (ledger #1993): the HEADER ENGINE of the wirefab loader. It reads a script of header entries from the RAM (rtl/wf_ram_v1.v) and runs the header handshake for each one
// with exactly the clock-for-clock sequence of the generated multiplier loader (tang/gen_tang_v2.py) and of tb_mult8_two.v: arm the destination, go on the source, wait for the destination to answer
// (got), wait for the source to lock (lk), clear all (halt and clr_all in the same clock the destination answers / the source locks), two spare clocks, next header. Timeouts TMO clocks as there.
// The engine only SEQUENCES. The top decodes the selected cells: dst_cell / dst_port say which cell and port to arm, src_cell / src_role which cell and role gets go / abort, and the top muxes
// `got` (from the selected destination) and `lk` (from the selected source) back in. Per-header sequence strobes: arm (high H_ARM..H_CLR), go (one clock), ab (abort, one clock), halt, clr_all.
// SCRIPT ENTRY (one 32-bit word per header, word address base + n):
//   [7:0] dst_cell   [15:8] src_cell   [17:16] src_role: 0 = source (go_s), 1 = core 1 (go_c), 2 = core 2 (go_c2), 3 = reserved
//   [20:18] dst_port: 0 = arm_a, 1 = arm_b, 2 = sink (arm_k), 3 = arm_a2, 4 = arm_b2, 5-7 reserved
//   [21] id_mode: reserved for the destination-ID match (the destination is then named by an ID, not a cell number); must be 0 until the grid top implements it, passed out as id_mode
//   [30:22] reserved (0)   [31] last: this is the final header
// A script has at least one entry. Next entry is prefetched in the first spare clock (H_P1), so a fetch costs no extra clock between headers; entry 0 is fetched in the two clocks after start.
// RAM ownership: own_eng is high while busy; the host must not use the RAM then. The engine never writes the RAM. After `done` (one clock, the clock the old loader called R_START):
// hok = every header locked, fail_idx = index of the first header that failed (valid when hok = 0), hdr_idx = number of headers run.
`default_nettype none
module wf_hdr_eng_v2 #(parameter TMO = 199)
  (input wire clk, input wire rst, input wire start, input wire [7:0] base,
   output wire own_eng, output wire [7:0] e_addr, output wire e_re, input wire [31:0] rdata, input wire rv_e,
   input wire got, input wire lk,
   output wire [7:0] dst_cell, output wire [2:0] dst_port, output wire [7:0] src_cell, output wire [1:0] src_role, output wire id_mode, output wire [2:0] slop,
   output wire arm, output wire go, output wire ab, output wire halt, output wire clr_all,
   output wire busy, output reg done, output reg hok, output reg [7:0] hdr_idx, output reg [7:0] fail_idx);
  localparam [4:0] S_IDLE = 5'd0, S_F1 = 5'd1, S_F2 = 5'd2, H_ARM = 5'd6, H_GO = 5'd7, H_G0 = 5'd8, H_WAIT = 5'd9, H_LK = 5'd10, H_AB = 5'd11, H_CLR = 5'd12, H_P1 = 5'd13, H_P2 = 5'd14;
  reg [4:0] st = S_IDLE; reg [7:0] cnt = 8'd0; reg [31:0] cur = 32'd0;
  initial begin done = 1'b0; hok = 1'b1; hdr_idx = 8'd0; fail_idx = 8'd0; end
  assign busy = (st != S_IDLE); assign own_eng = busy;
  assign e_re = (st == S_F1) || (st == H_P1 && !cur[31]);
  assign e_addr = (st == S_F1) ? base : (base + hdr_idx + 8'd1);
  assign dst_cell = cur[7:0]; assign src_cell = cur[15:8]; assign src_role = cur[17:16]; assign dst_port = cur[20:18]; assign id_mode = cur[21]; assign slop = cur[24:22];
  wire in_arm = (st >= H_ARM) && (st <= H_CLR);
  wire wait_exit = (st == H_WAIT) && (got || cnt == TMO);
  assign arm = in_arm; assign go = (st == H_GO);
  assign ab = (st == H_LK) && (cnt == TMO) && !lk;
  assign halt = wait_exit || (st == H_LK) || (st == H_AB) || (st == H_CLR);
  assign clr_all = (st == H_CLR);
  always @(posedge clk) begin
    done <= 1'b0;
    if (rst) st <= S_IDLE; else case (st)
      S_IDLE: if (start) begin hdr_idx <= 8'd0; fail_idx <= 8'd0; hok <= 1'b1; st <= S_F1; end
      S_F1:   st <= S_F2;
      S_F2:   begin cur <= rdata; st <= H_ARM; end
      H_ARM:  st <= H_GO;
      H_GO:   begin st <= H_G0; cnt <= 8'd0; end
      H_G0:   begin st <= H_WAIT; cnt <= 8'd0; end
      H_WAIT: begin if (got || cnt == TMO) begin cnt <= 8'd0; st <= H_LK; end else cnt <= cnt + 8'd1; end
      H_LK:   begin if (lk) st <= H_CLR; else if (cnt == TMO) begin if (hok) fail_idx <= hdr_idx; hok <= 1'b0; st <= H_AB; end else cnt <= cnt + 8'd1; end
      H_AB:   st <= H_CLR;
      H_CLR:  st <= H_P1;
      H_P1:   st <= H_P2;
      H_P2:   begin hdr_idx <= hdr_idx + 8'd1; if (cur[31]) begin done <= 1'b1; st <= S_IDLE; end else begin cur <= rdata; st <= H_ARM; end end
      default: st <= S_IDLE;
    endcase
  end
endmodule
`default_nettype wire
