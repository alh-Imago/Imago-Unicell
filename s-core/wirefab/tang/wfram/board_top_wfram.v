// board_top_wfram.v (ledger #1991): card test of the wirefab loader's RAM side (rtl/wf_ram_v1.v) on the Tang Nano 20K, both implementations (IMPL 0 = LUT RAM, 1 = block RAM).
// Serial 115200 8N1:
//   'V'                         -> 'V' IMPL 0x01 0x00 32            (implementation, words (2 bytes), width)
//   'W' a d3 d2 d1 d0           -> 'W'                              host write of one 32-bit word at word address a (0..255)
//   'R' a                       -> 'R' d3 d2 d1 d0                  host read
//   'T' k                       -> 'T' k errors(2) bad_addr got(4) clocks(4)      on-card test, ENGINE side of the RAM: write all 256 words with pattern k (one per clock), then read all
//                                                                    256 back with one read issued EVERY clock (pipelined, as the header engine will) and compare.
//                                                                    k: 0 hash(addr), 1 inverted hash, 2 one walking 1 (bit = addr mod 32), 3 all 0, 4 all 1, 5 one walking 0
//   'X' n2 n1 n0 seed           -> 'X' errors(4) ops(4) bad_addr got(4) exp(4) clocks(4)   n random operations, one per clock or idle, 50 % writes, 50 % reads, a quarter of them to the SAME address
//                                                                    as the one before (write then read, read then write back to back), read data compared with a shadow copy in LUT RAM
// LEDs: 0 heartbeat, 1 busy, 2 sticky error, 3 last test passed.
`default_nettype none
`timescale 1ns / 1ps
module board_top_wfram #(parameter integer IMPL = 0, parameter integer CPB = 234) (
    input wire BOARD_CLK, input wire UART_RX, output wire UART_TX, output wire LED0_N, output wire LED1_N, output wire LED2_N, output wire LED3_N);
  wire clk = BOARD_CLK; localparam [7:0] IMPLB = IMPL;
  reg [7:0] por_cnt = 8'h00; wire por = (por_cnt != 8'hFF); always @(posedge clk) if (por) por_cnt <= por_cnt + 8'd1;
  reg rx_pin_q = 1'b1; always @(posedge clk) rx_pin_q <= UART_RX;
  wire rx_v; wire [7:0] rx_d; board_uart_rx #(.CPB(CPB)) urx (.clk(clk), .rx(rx_pin_q), .valid(rx_v), .data(rx_d));
  wire tx_busy; reg tx_start = 1'b0; reg [7:0] tx_data = 8'h00;
  board_uart_tx #(.CPB(CPB)) utx (.clk(clk), .start(tx_start), .data(tx_data), .tx(UART_TX), .busy(tx_busy));
  // ---------------- the RAM under test
  reg own_eng = 1'b0; reg [7:0] h_addr = 8'd0; reg h_we = 1'b0, h_re = 1'b0; reg [31:0] h_wd = 32'd0;
  reg [7:0] e_addr = 8'd0; reg e_we = 1'b0, e_re = 1'b0; reg [31:0] e_wd = 32'd0;
  wire [31:0] rdata; wire rv_h, rv_e;
  wf_ram_v1 #(.IMPL(IMPL)) ram (.clk(clk), .own_eng(own_eng), .h_addr(h_addr), .h_we(h_we), .h_wd(h_wd), .h_re(h_re), .e_addr(e_addr), .e_we(e_we), .e_wd(e_wd), .e_re(e_re), .rdata(rdata), .rv_h(rv_h), .rv_e(rv_e));
  // ---------------- patterns and shadow copy
  function [31:0] hsh(input [7:0] a); reg [31:0] x; begin x = {a, a, a, a} ^ 32'h9E3779B9; x = x ^ (x << 13); x = x ^ (x >> 17); x = x ^ (x << 5); hsh = x ^ {a, ~a, a, ~a}; end endfunction
  function [31:0] xs(input [31:0] v); reg [31:0] x; begin x = v; x = x ^ (x << 13); x = x ^ (x >> 17); x = x ^ (x << 5); xs = x; end endfunction
  function [31:0] pdat(input [2:0] k, input [7:0] a); begin
    case (k) 3'd0: pdat = hsh(a); 3'd1: pdat = ~hsh(a); 3'd2: pdat = 32'd1 << a[4:0]; 3'd3: pdat = 32'd0; 3'd4: pdat = 32'hFFFFFFFF; default: pdat = ~(32'd1 << a[4:0]); endcase end endfunction
  (* ram_style = "distributed" *) reg [31:0] sh [0:255]; reg [255:0] shv = 256'd0;
  integer zi; initial for (zi = 0; zi < 256; zi = zi + 1) sh[zi] = 32'd0;
  // ---------------- control
  localparam [4:0] S_IDLE = 5'd0, S_WRX = 5'd1, S_WGO = 5'd2, S_RRX = 5'd3, S_RGO = 5'd4, S_RWAIT = 5'd5, S_TRX = 5'd6, S_TW = 5'd7, S_TR = 5'd8, S_TEND = 5'd9, S_XRX = 5'd10, S_XRUN = 5'd11, S_XEND = 5'd12, S_REPLY = 5'd13;
  reg [4:0] fs = S_IDLE; reg [2:0] bc = 3'd0; reg [39:0] acc = 40'd0; reg [2:0] kk = 3'd0; reg xmode = 1'b0;
  reg [175:0] txq = 176'd0; reg [4:0] txn = 5'd0;
  reg [8:0] cn = 9'd0; reg [31:0] errs = 32'd0, ops = 32'd0, tclk = 32'd0, nleft = 32'd0, lf = 32'd1; reg [7:0] bad_a = 8'd0; reg [31:0] bad_got = 32'd0, bad_exp = 32'd0; reg tcnt = 1'b0;
  reg [7:0] a_q = 8'd0; reg sticky = 1'b0, lastok = 1'b0; reg [7:0] prev_a = 8'd0;
  // read check (the data of the read issued one clock before)
  wire [31:0] expd = xmode ? sh[a_q] : pdat(kk, a_q);
  wire chk = rv_e & (xmode ? shv[a_q] : 1'b1);
  wire bad = chk & (rdata !== expd);
  wire [31:0] xnext = xs(lf);
  always @(posedge clk) begin
    tx_start <= 1'b0; a_q <= e_addr;
    if (own_eng & xmode & e_we) begin sh[e_addr] <= e_wd; shv[e_addr] <= 1'b1; end   
    if (tcnt) tclk <= tclk + 32'd1;   // the shadow copy above changes at the same edge as the RAM
    if (bad) begin errs <= errs + 32'd1; sticky <= 1'b1; if (errs == 32'd0) begin bad_a <= a_q; bad_got <= rdata; bad_exp <= expd; end end
    if (por) begin fs <= S_IDLE; txn <= 5'd0; own_eng <= 1'b0; end else case (fs)
      S_IDLE: begin h_we <= 1'b0; h_re <= 1'b0; if (rx_v) begin bc <= 3'd0; acc <= 40'd0;
          if (rx_d == 8'h56) begin txq <= {8'h56, IMPLB, 8'h01, 8'h00, 8'd32, 136'd0}; txn <= 5'd5; fs <= S_REPLY; end
          else if (rx_d == 8'h57) fs <= S_WRX; else if (rx_d == 8'h52) fs <= S_RRX; else if (rx_d == 8'h54) fs <= S_TRX; else if (rx_d == 8'h58) fs <= S_XRX; end end
      S_WRX: if (rx_v) begin acc <= {acc[31:0], rx_d}; bc <= bc + 3'd1;
          if (bc == 3'd4) begin own_eng <= 1'b0; h_addr <= acc[31:24]; h_wd <= {acc[23:0], rx_d}; h_we <= 1'b1; fs <= S_WGO; end end
      S_WGO: begin h_we <= 1'b0; txq <= {8'h57, 168'd0}; txn <= 5'd1; fs <= S_REPLY; end
      S_RRX: if (rx_v) begin own_eng <= 1'b0; h_addr <= rx_d; h_re <= 1'b1; fs <= S_RGO; end
      S_RGO: begin h_re <= 1'b0; fs <= S_RWAIT; end
      S_RWAIT: if (rv_h) begin txq <= {8'h52, rdata, 136'd0}; txn <= 5'd5; fs <= S_REPLY; end
      S_TRX: if (rx_v) begin kk <= rx_d[2:0]; xmode <= 1'b0; own_eng <= 1'b1; cn <= 9'd0; errs <= 32'd0; tclk <= 32'd0; tcnt <= 1'b1; bad_a <= 8'd0; bad_got <= 32'd0; bad_exp <= 32'd0; fs <= S_TW; end
      S_TW: begin e_we <= 1'b1; e_re <= 1'b0; e_addr <= cn[7:0]; e_wd <= pdat(kk, cn[7:0]); cn <= cn + 9'd1; if (cn == 9'd255) begin cn <= 9'd0; fs <= S_TR; end end
      S_TR: begin e_we <= 1'b0; e_re <= (cn < 9'd256); e_addr <= cn[7:0]; cn <= cn + 9'd1; if (cn == 9'd258) fs <= S_TEND; end   // 256 reads, one a clock, then the pipeline drains
      S_TEND: begin e_re <= 1'b0; tcnt <= 1'b0; own_eng <= 1'b0; lastok <= (errs == 32'd0); txq <= {8'h54, 5'd0, kk, errs[15:0], bad_a, bad_got, tclk, 72'd0}; txn <= 5'd13; fs <= S_REPLY; end
      S_XRX: if (rx_v) begin acc <= {acc[31:0], rx_d}; bc <= bc + 3'd1;
          if (bc == 3'd3) begin xmode <= 1'b1; own_eng <= 1'b1; nleft <= {8'd0, acc[23:0]}; lf <= {rx_d, 24'h5EED01}; ops <= 32'd0; errs <= 32'd0; tclk <= 32'd0; tcnt <= 1'b1; shv <= 256'd0; bad_a <= 8'd0; bad_got <= 32'd0; bad_exp <= 32'd0; prev_a <= 8'd0; fs <= S_XRUN; end end
      S_XRUN: begin
          lf <= xnext; e_we <= 1'b0; e_re <= 1'b0;
          if (nleft == 32'd0) begin cn <= 9'd0; fs <= S_XEND; end
          else begin nleft <= nleft - 32'd1;
            if (xnext[7:5] != 3'd0) begin   // an operation this clock (idle one in eight)
              e_addr <= (xnext[11:10] == 2'd0) ? prev_a : xnext[23:16]; prev_a <= (xnext[11:10] == 2'd0) ? prev_a : xnext[23:16]; ops <= ops + 32'd1;
              if (xnext[1]) begin e_we <= 1'b1; e_wd <= xnext ^ 32'hA5A5C3C3; end
              else e_re <= 1'b1;
            end
          end end
      S_XEND: begin cn <= cn + 9'd1; if (cn == 9'd3) begin tcnt <= 1'b0; own_eng <= 1'b0; lastok <= (errs == 32'd0); txq <= {8'h58, errs, ops, bad_a, bad_got, bad_exp, tclk}; txn <= 5'd22; fs <= S_REPLY; end end
      S_REPLY: begin if (txn == 5'd0) fs <= S_IDLE; else if (!tx_busy && !tx_start) begin tx_data <= txq[175:168]; tx_start <= 1'b1; txq <= {txq[167:0], 8'h00}; txn <= txn - 5'd1; end end
      default: fs <= S_IDLE;
    endcase
  end
  reg [23:0] hb = 24'd0; always @(posedge clk) hb <= hb + 24'd1;
  assign LED0_N = ~hb[23]; assign LED1_N = ~(fs != S_IDLE); assign LED2_N = ~sticky; assign LED3_N = ~lastok;
endmodule
`default_nettype wire
