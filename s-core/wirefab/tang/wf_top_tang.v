// wf_top_tang - self-running wirefab test for the Tang Nano 20K (27 MHz clock, UART to the
// BL616 at 115200, six active-low LEDs). It repeatedly builds the circuit S = A op B in the
// fabric, streams two 33-bit words through it, checks the sink against the answer computed here,
// and prints one line per run on the UART:
//     WF X OK s002F d002D n01      (X = xor run, A = serial-adder run; OK or FL = data right or wrong;
//                                   s = setup clocks, d = data clocks, n = run number; all hex)
//     WF X SF ...                  setup failed (a header timed out)
// Runs alternate xor / adder with new pseudo-random words each time; a pause of about 0.5 s
// between runs. LEDs: 0 busy, 1 last run OK, 2 last run failed, 3 last run was the adder,
// 4 a cell was left locked or marked after the run (should stay off), 5 heartbeat.
module wf_top_tang #(parameter W = 12, H = 8, N = 33, CLKDIV = 234, PAUSE = 13500000)
  (input BOARD_CLK, output UART_TX,
   output LED0_N, output LED1_N, output LED2_N, output LED3_N, output LED4_N, output LED5_N);
  wire clk = BOARD_CLK;

  // power-on reset of the run controller
  reg [7:0] por = 8'd0; wire por_done = &por;
  always @(posedge clk) if (!por_done) por <= por + 1'b1;

  // run control
  reg [7:0] runno = 8'd0; reg mode = 1'b0;
  reg [31:0] xa = 32'h1234ABCD, xb = 32'h9E3779B9;
  reg [31:0] pause_cnt = 32'd0; reg run_go = 1'b0;
  wire fin, busy, setup_ok, data_ok; wire [15:0] t_setup, t_data;
  reg [N-1:0] word_a, word_b;

  wire cell_rst, halt, clr_all, cfg_we, start, go_a, go_b, go_f, ab_a, ab_b, ab_f, arm_fa, arm_fb, arm_s;
  wire got_fa, got_fb, hdr_s, lk_a, lk_b, lk_f, dn_s, leak_any; wire [N-1:0] word_s;

  wf_loader_v2 loader (.clk(clk), .run_go(run_go), .cell_rst(cell_rst), .halt(halt), .clr_all(clr_all),
     .cfg_we(cfg_we), .start(start), .go_a(go_a), .go_b(go_b), .go_f(go_f), .ab_a(ab_a), .ab_b(ab_b), .ab_f(ab_f),
     .arm_fa(arm_fa), .arm_fb(arm_fb), .arm_s(arm_s), .got_fa(got_fa), .got_fb(got_fb), .hdr_s(hdr_s),
     .lk_a(lk_a), .lk_b(lk_b), .lk_f(lk_f), .dn_s(dn_s), .busy(busy), .fin(fin),
     .setup_ok(setup_ok), .data_ok(data_ok), .t_setup(t_setup), .t_data(t_data));

  wire [7:0] cfg_tto = mode ? 8'h96 : 8'h3C;          // adder sum / xor
  wire [7:0] cfg_ttn = mode ? 8'hE8 : 8'h00;          // adder carry / none
  wf_fabric_v2 #(.W(W), .H(H), .N(N)) fabric (.clk(clk), .rst(cell_rst | ~por_done), .halt(halt), .clr_all(clr_all),
     .go_a(go_a), .go_b(go_b), .go_f(go_f), .start(start), .ab_a(ab_a), .ab_b(ab_b), .ab_f(ab_f),
     .arm_fa(arm_fa), .arm_fb(arm_fb), .arm_s(arm_s), .cfg_we(cfg_we), .word_a(word_a), .word_b(word_b),
     .cfg_tto(cfg_tto), .cfg_ttn(cfg_ttn), .lk_a(lk_a), .lk_b(lk_b), .lk_f(lk_f), .got_fa(got_fa), .got_fb(got_fb),
     .hdr_s(hdr_s), .dn_s(dn_s), .word_s(word_s), .leak_any(leak_any));

  wire [N-1:0] exp_w = mode ? ({1'b0, word_a[31:0]} + {1'b0, word_b[31:0]}) : ({1'b0, word_a[31:0]} ^ {1'b0, word_b[31:0]});

  // next run: new words, alternate mode, after a pause
  localparam P_PAUSE = 0, P_GO = 1, P_WAIT = 2, P_MSG = 3;
  reg [1:0] ps = P_PAUSE; reg ok_last = 1'b0, bad_last = 1'b0, leak_last = 1'b0, setup_fail = 1'b0;
  reg [15:0] r_setup, r_data; reg r_mode; reg [7:0] r_run;
  reg [4:0] mi; reg send; reg [7:0] mdata; wire tx_busy;
  wire [4:0] mlen = 5'd25;

  function [7:0] hexc(input [3:0] n); hexc = (n < 10) ? (8'h30 + n) : (8'h41 + n - 10); endfunction
  always @* begin
    case (mi)
      0: mdata = "W";  1: mdata = "F";  2: mdata = " ";  3: mdata = r_mode ? "A" : "X";  4: mdata = " ";
      5: mdata = setup_fail ? "S" : (ok_last ? "O" : "F");
      6: mdata = setup_fail ? "F" : (ok_last ? "K" : "L");
      7: mdata = " ";  8: mdata = "s";
      9: mdata = hexc(r_setup[15:12]); 10: mdata = hexc(r_setup[11:8]); 11: mdata = hexc(r_setup[7:4]); 12: mdata = hexc(r_setup[3:0]);
      13: mdata = " "; 14: mdata = "d";
      15: mdata = hexc(r_data[15:12]); 16: mdata = hexc(r_data[11:8]); 17: mdata = hexc(r_data[7:4]); 18: mdata = hexc(r_data[3:0]);
      19: mdata = " "; 20: mdata = "n"; 21: mdata = hexc(r_run[7:4]); 22: mdata = hexc(r_run[3:0]);
      23: mdata = 8'h0D; default: mdata = 8'h0A;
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
          xa <= xa ^ (xa << 13); xb <= xb ^ (xb << 13);        // xorshift step 1 here, 2 and 3 below
          ps <= P_GO;
        end
      end
      P_GO: begin
        xa <= xa ^ (xa >> 17); xb <= xb ^ (xb >> 17);
        word_a <= {1'b0, xa}; word_b <= {1'b0, xb};
        ps <= P_WAIT; started <= 1'b0;
      end
      P_WAIT: begin
        if (!started) begin
          xa <= xa ^ (xa << 5); xb <= xb ^ (xb << 5); run_go <= 1'b1; started <= 1'b1;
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
        if (send) mi <= mi + 1'b1;                  // the byte for mi is latched by the UART now
        else if (!tx_busy) begin
          if (mi == mlen) begin mode <= ~mode; runno <= runno + 1'b1; ps <= P_PAUSE; end
          else send <= 1'b1;
        end
      end
    endcase
  end

  reg [24:0] hb = 25'd0; always @(posedge clk) hb <= hb + 1'b1;
  assign LED0_N = ~(busy | (ps != P_PAUSE));
  assign LED1_N = ~ok_last;
  assign LED2_N = ~bad_last;
  assign LED3_N = ~r_mode;
  assign LED4_N = ~leak_last;
  assign LED5_N = ~hb[24];
endmodule
