// wf_top_chain - self-running chain test for the Tang Nano 20K: S = (A op1 B) op2 C, op = XOR or ADD.
// Two compute cells (F1, F2) in the fabric, five headers launched one at a time by the loader.
// The four op pairs cycle run by run, with new pseudo-random 32-bit words each time. UART line:
//     WF XA OK s0053 d002D n07     (op1 op2: X = xor, A = serial adder; OK/FL data right/wrong; SF setup failed;
//                                   s setup clocks, d data clocks, n run number; all hex)
// LEDs (active low): 0 busy, 1 last OK, 2 last failed, 3 last op1 was the adder, 4 a cell left locked or
// marked after the run (should stay off), 5 heartbeat.
module wf_top_chain #(parameter W = 12, H = 8, N = 33, CLKDIV = 234, PAUSE = 13500000)
  (input BOARD_CLK, output UART_TX,
   output LED0_N, output LED1_N, output LED2_N, output LED3_N, output LED4_N, output LED5_N);
  wire clk = BOARD_CLK;
  reg [7:0] por = 8'd0; wire por_done = &por;
  always @(posedge clk) if (!por_done) por <= por + 1'b1;

  reg [7:0] runno = 8'd0; reg [1:0] mode = 2'd0;       // mode[0] = op1 adder, mode[1] = op2 adder
  reg [31:0] xa = 32'h1234ABCD, xb = 32'h9E3779B9, xc = 32'h7F4A7C15;
  reg [31:0] pause_cnt = 32'd0; reg run_go = 1'b0;
  wire fin, busy, setup_ok, data_ok; wire [15:0] t_setup, t_data;
  reg [N-1:0] word_a, word_b, word_c;

  wire cell_rst, halt, clr_all, cfg_we, start, dn_s, leak_any;
  wire [4:0] go, ab, arm, got, lk; wire [N-1:0] word_s;

  wf_loader_v3 #(.NH(5)) loader (.clk(clk), .run_go(run_go), .cell_rst(cell_rst), .halt(halt), .clr_all(clr_all),
     .cfg_we(cfg_we), .start(start), .go(go), .ab(ab), .arm(arm), .got(got), .lk(lk), .dn_s(dn_s),
     .busy(busy), .fin(fin), .setup_ok(setup_ok), .data_ok(data_ok), .t_setup(t_setup), .t_data(t_data));

  wire [7:0] c1_tto = mode[0] ? 8'h96 : 8'h3C, c1_ttn = mode[0] ? 8'hE8 : 8'h00;
  wire [7:0] c2_tto = mode[1] ? 8'h96 : 8'h3C, c2_ttn = mode[1] ? 8'hE8 : 8'h00;
  wf_fabric_v3 #(.W(W), .H(H), .N(N)) fabric (.clk(clk), .rst(cell_rst | ~por_done), .halt(halt), .clr_all(clr_all),
     .start(start), .go(go), .ab(ab), .arm(arm), .cfg_we(cfg_we),
     .word_a(word_a), .word_b(word_b), .word_c(word_c),
     .cfg1_tto(c1_tto), .cfg1_ttn(c1_ttn), .cfg2_tto(c2_tto), .cfg2_ttn(c2_ttn),
     .got(got), .lk(lk), .dn_s(dn_s), .word_s(word_s), .leak_any(leak_any));

  wire [N-1:0] r1 = mode[0] ? (word_a + word_b) : (word_a ^ word_b);
  wire [N-1:0] exp_w = mode[1] ? (r1 + word_c) : (r1 ^ word_c);

  localparam P_PAUSE = 0, P_GO = 1, P_WAIT = 2, P_MSG = 3;
  reg [1:0] ps = P_PAUSE; reg ok_last = 1'b0, bad_last = 1'b0, leak_last = 1'b0, setup_fail = 1'b0;
  reg [15:0] r_setup, r_data; reg [1:0] r_mode; reg [7:0] r_run;
  reg [4:0] mi; reg send; reg [7:0] mdata; wire tx_busy;
  wire [4:0] mlen = 5'd26;
  function [7:0] hexc(input [3:0] n); hexc = (n < 10) ? (8'h30 + n) : (8'h41 + n - 10); endfunction
  always @* begin
    case (mi)
      0: mdata = "W";  1: mdata = "F";  2: mdata = " ";  3: mdata = r_mode[0] ? "A" : "X";  4: mdata = r_mode[1] ? "A" : "X";
      5: mdata = " ";
      6: mdata = setup_fail ? "S" : (ok_last ? "O" : "F");
      7: mdata = setup_fail ? "F" : (ok_last ? "K" : "L");
      8: mdata = " ";  9: mdata = "s";
      10: mdata = hexc(r_setup[15:12]); 11: mdata = hexc(r_setup[11:8]); 12: mdata = hexc(r_setup[7:4]); 13: mdata = hexc(r_setup[3:0]);
      14: mdata = " "; 15: mdata = "d";
      16: mdata = hexc(r_data[15:12]); 17: mdata = hexc(r_data[11:8]); 18: mdata = hexc(r_data[7:4]); 19: mdata = hexc(r_data[3:0]);
      20: mdata = " "; 21: mdata = "n"; 22: mdata = hexc(r_run[7:4]); 23: mdata = hexc(r_run[3:0]);
      24: mdata = 8'h0D; default: mdata = 8'h0A;
    endcase
  end
  wf_uart_tx #(.CLKDIV(CLKDIV)) utx (.clk(clk), .data(mdata), .send(send), .busy(tx_busy), .tx(UART_TX));

  reg started = 1'b0;
  always @(posedge clk) begin
    run_go <= 1'b0; send <= 1'b0;
    if (!por_done) ps <= P_PAUSE;
    else case (ps)
      P_PAUSE: begin
        pause_cnt <= pause_cnt + 1'b1;
        if (pause_cnt >= PAUSE) begin
          pause_cnt <= 32'd0;
          xa <= xa ^ (xa << 13); xb <= xb ^ (xb << 13); xc <= xc ^ (xc << 13);
          ps <= P_GO;
        end
      end
      P_GO: begin
        xa <= xa ^ (xa >> 17); xb <= xb ^ (xb >> 17); xc <= xc ^ (xc >> 17);
        word_a <= {1'b0, xa}; word_b <= {1'b0, xb}; word_c <= {1'b0, xc};
        ps <= P_WAIT; started <= 1'b0;
      end
      P_WAIT: begin
        if (!started) begin
          xa <= xa ^ (xa << 5); xb <= xb ^ (xb << 5); xc <= xc ^ (xc << 5); run_go <= 1'b1; started <= 1'b1;
        end else if (fin) begin
          r_setup <= t_setup; r_data <= t_data; r_mode <= mode; r_run <= runno;
          setup_fail <= ~setup_ok;
          ok_last <= setup_ok & data_ok & (word_s == exp_w);
          bad_last <= ~(setup_ok & data_ok & (word_s == exp_w));
          leak_last <= leak_any;
          mi <= 5'd0; ps <= P_MSG;
        end
      end
      P_MSG: begin
        if (send) mi <= mi + 1'b1;
        else if (!tx_busy) begin
          if (mi == mlen) begin mode <= mode + 1'b1; runno <= runno + 1'b1; ps <= P_PAUSE; end
          else send <= 1'b1;
        end
      end
    endcase
  end
  reg [24:0] hb = 25'd0; always @(posedge clk) hb <= hb + 1'b1;
  assign LED0_N = ~(busy | (ps != P_PAUSE));
  assign LED1_N = ~ok_last;
  assign LED2_N = ~bad_last;
  assign LED3_N = ~r_mode[0];
  assign LED4_N = ~leak_last;
  assign LED5_N = ~hb[24];
endmodule
