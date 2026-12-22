// wf_hexn_gps_v3.v (ledger #2215): wf_hexn_gps_v2.v (left as it ran on the card, #2214) with TIME CODES and PROBATION (model gps_chain_model_v9.py, ledger #2213). Type nibble of the fix word: 0 = fix 1 s after the previous one, 2..14 = fix with a gap of 2,3,4,6,8,12,16,24,32,48,64,96,128 s; 1 = setup frame as before; 15 = other (answered as before). 'steps' = seconds since the reference fix (cap 127). A gap (code 5..14, 6 s or more) on a fix after the first starts PROBATION: the front end reports UNVERIFIED (class 3) until three fixes in a row are plausible against the previous fix (the reference follows every fix during probation); a fix that is not plausible restarts the count of 3. Data frame {gap flag, 0, class[1:0] (0 plausible, 1 suspect, 2 garbage, 3 none/unverified), fix[27:0]}; key frame as v2 (KEYALL).
// wf_hexn_gps_v3.v (ledger #2211): wf_hexn_gps_v1.v (left as it ran in the bench, #2209) with ONE parameter KEYALL: 1 = the key frame always carries class 0 (the route memory then sends every fix to the same place, the S-Core); the data frame still carries the real class in bits 31:28. KEYALL 0 = v1 exactly.
// wf_hexn_gps_v3.v (ledger #2209): GPS FRONT END in front of the real Hex-N bank (wf_hexn_adapter_v2 left as is). Same frame interface as the other detector adapters.
//   IN : 32-bit frames, LSB first, tail on bit 31. Bits [31:28] = type. Type 0 = a FIX: bits [27:14] = north offset, bits [13:0] = east offset, both signed 14 bits, in units of 1e-5 degree from a base point the host chose (about +-9 km north, +-5.5 km east). Type 1 = a setup frame as in wf_hexn_adapter_v2 (field 0 WP, 1 WN, 2 THR + commit, 3 hold). Other types: carried, key NONE.
//   The front end keeps a REFERENCE fix (the last fix whose class was PLAUSIBLE = 0, or the first fix) and the number of fixes since. For a new fix it takes the north and east differences to the reference, converts them to metres with integer constants (north x 1139 >> 10, east x 686 >> 10, clamped to +-32767), forms the squared distance d2 (32 bits) and compares it with (T x steps)^2 for 12 limits T (steps = fixes since the reference, 1 to 127):
//     wires 0-3 (class 0, plausible):  d2 <= (20, 25, 30, 35 x steps)^2
//     wires 4-7 (class 1, suspect):    d2 >= (30, 36, 44, 55 x steps)^2 and d2 <= (150 x steps)^2
//     wires 8-11 (class 2, garbage):   d2 >  (150, 170, 200, 250 x steps)^2
//   The 12 wires go to the Hex-N bank (power-up settings PRE/PWP/PWN/PTHR as in v2, detector k = wires 4k..4k+3), the answer goes through the hold counter (hold length 1 = every change passes), class 15 = NONE.
//   OUT: key {16'd0, conf[7:0], 4'd0, class[3:0]} then the data frame {class[3:0], fix bits [27:0]}. After the answer: class 0 sets the reference to this fix and steps to 0, any other class adds 1 to steps (saturating at 127).
`default_nettype none
module wf_hexn_gps_v3 #(parameter K = 3, parameter NB = 18, parameter AW = 7, parameter PL = 10, parameter W = 2, parameter NC = 1, parameter PRE = 0, parameter KEYALL = 0, parameter [K*NB-1:0] PWP = 0, parameter [K*NB-1:0] PWN = 0, parameter [K*AW-1:0] PTHR = 0) (
   input wire clk, input wire rst,
   input wire in_vld, input wire in_bit, input wire in_tail, output wire in_ready,
   input wire out_rewind, input wire out_adv, output wire out_bit, output wire out_tail,
   output reg res_ready, output reg [15:0] n_win, output reg [15:0] n_cfg, output reg [15:0] n_bad);
  reg [31:0] sh; reg [4:0] bc; reg [31:0] key, dat; reg phase; reg [15:0] oidx;
  reg [NB-1:0] ld_wp, ld_wn; reg [AW-1:0] ld_thr; reg ld_start;
  reg [NB-1:0] s_bits; reg run_start;
  wire run_done, ans_valid, ld_busy; wire [$clog2(K)-1:0] ans_class; wire [4*K-1:0] cnt_flat;
  hexn_bank_v19 #(.K(K), .NB(NB), .AW(AW), .W(W), .PL(PL), .NC(NC)) bank (
    .clk(clk), .rst(rst), .tr_start(1'b0), .tr_cmd(3'd0), .tr_busy(), .s_bits(s_bits), .rx_flat({K{s_bits}}), .s_label({$clog2(K){1'b0}}), .t_in(6'd0),
    .run_start(run_start), .run_busy(), .run_done(run_done), .cell_mode(1'b0), .leak_sh(3'd0), .lane_cfg({NC*2*K{1'b0}}), .cell_thr({NC*AW{1'b0}}), .cell_cnt(), .cell_fwd(), .cap_flat(),
    .ans_valid(ans_valid), .ans_class(ans_class), .cnt_flat(cnt_flat), .dbg_wpos(), .dbg_wneg(), .dbg_thr(), .dbg_sump(), .dbg_sumn(), .dbg_net(), .dbg_fwd(),
    .cap_ad({$clog2(K*NB+1){1'b0}}), .cap_data(), .cap_n(), .peek_ad({$clog2(K*NB+1){1'b0}}), .peek_data(),
    .ld_start(ld_start), .ld_wp(ld_wp), .ld_wn(ld_wn), .ld_thr(ld_thr), .ld_busy(ld_busy));
  reg hen; reg [3:0] hdin; reg [7:0] hold_n; reg hold_skip, hold_clr; wire [3:0] hdout; wire hvalid, hchg;
  hexn_hold_v2 #(.W(4), .CW(8)) hold (.clk(clk), .rst(rst | hold_clr), .en(hen), .din(hdin), .n(hold_n), .skip_none(hold_skip), .dout(hdout), .valid(hvalid), .chg(hchg));
  localparam [3:0] S_IDLE = 0, S_RUN = 1, S_H1 = 2, S_H2 = 3, S_I0 = 4, S_I1 = 5, S_I2 = 6, S_I3 = 7, S_F0 = 8, S_F1 = 9, S_F2 = 10, S_F3 = 11, S_F4 = 12;
  reg [3:0] st; reg [7:0] ik; reg [7:0] conf_r;
  assign in_ready = (st == S_IDLE);
  wire [31:0] full = {in_bit, sh[31:1]};
  wire [31:0] wordnow = (bc == 5'd31) ? full : (full >> (5'd31 - bc));
  assign out_bit = phase ? dat[oidx[4:0]] : key[oidx[4:0]];
  assign out_tail = (oidx[4:0] == 5'd31);
  wire [3:0] ftype = wordnow[31:28]; wire [1:0] ffield = wordnow[25:24];
  function [7:0] confof(input [4*K-1:0] c);
    integer a; reg [3:0] b1, b2, v;
    begin b1 = 0; b2 = 0;
      for (a = 0; a < K; a = a + 1) begin v = c[4*a +: 4]; if (v > b1) begin b2 = b1; b1 = v; end else if (v > b2) b2 = v; end
      confof = {b2, b1};
    end
  endfunction
  // ---- the GPS front end
  reg signed [13:0] cur_n, cur_e, ref_n, ref_e; reg have_ref; reg [6:0] rsteps; reg [27:0] cur_fix; reg [7:0] cur_dt; reg cur_gap; reg [1:0] prob;
  function [7:0] dtof(input [3:0] t); case (t) 2: dtof = 2; 3: dtof = 3; 4: dtof = 4; 5: dtof = 6; 6: dtof = 8; 7: dtof = 12; 8: dtof = 16; 9: dtof = 24; 10: dtof = 32; 11: dtof = 48; 12: dtof = 64; 13: dtof = 96; 14: dtof = 128; default: dtof = 1; endcase endfunction
  wire [8:0] stsum = {2'b00, rsteps} + {1'b0, cur_dt}; wire gapw = cur_gap && have_ref;
  wire [3:0] ocw = gapw ? 4'd3 : (prob != 2'd0) ? ((hdout == 4'd0 && prob == 2'd1) ? 4'd0 : 4'd3) : hdout;
  wire [3:0] nib = {gapw, 1'b0, (ocw == 4'd0 || ocw == 4'd1 || ocw == 4'd2) ? ocw[1:0] : 2'd3};
  reg signed [15:0] dn, de; reg signed [16:0] nm, em; reg [31:0] d2; reg [7:0] steps; reg [3:0] wk; reg [11:0] wires; reg le150;
  wire signed [14:0] rn_eff = have_ref ? ref_n : cur_n; wire signed [14:0] re_eff = have_ref ? ref_e : cur_e;
  wire signed [31:0] pn = dn * 32'sd1139; wire signed [31:0] pe = de * 32'sd686;
  wire signed [31:0] sn = pn >>> 10; wire signed [31:0] se = pe >>> 10;
  function [7:0] limt(input [3:0] k);   // k = 0: 150 (band top), 1..4 E0, 5..8 E1, 9..12 E2
    case (k) 0: limt = 150; 1: limt = 20; 2: limt = 25; 3: limt = 30; 4: limt = 35; 5: limt = 30; 6: limt = 36; 7: limt = 44; 8: limt = 55; 9: limt = 150; 10: limt = 170; 11: limt = 200; 12: limt = 250; default: limt = 0; endcase
  endfunction
  wire [14:0] lim = limt(wk) * steps[6:0]; wire [29:0] sq = lim * lim;      // (T x steps)^2, at most 250 x 127 = 31750, squared < 2^30
  initial begin prob = 0; cur_dt = 1; cur_gap = 0; sh = 0; bc = 0; key = 0; dat = 0; phase = 0; res_ready = 0; oidx = 0; n_win = 0; n_cfg = 0; n_bad = 0; st = PRE ? S_I0 : S_IDLE; ik = 0; run_start = 0; ld_start = 0; hen = 0; hold_n = 8'd1; hold_skip = 0; hold_clr = 0; ld_wp = 0; ld_wn = 0; ld_thr = 0; s_bits = 0; hdin = 0; conf_r = 0; have_ref = 0; rsteps = 0; ref_n = 0; ref_e = 0; wires = 0; wk = 0; le150 = 0; end
  always @(posedge clk) begin
    run_start <= 1'b0; ld_start <= 1'b0; hen <= 1'b0; hold_clr <= 1'b0;
    if (rst) begin phase <= 0; res_ready <= 0; bc <= 0; oidx <= 0; n_win <= 0; n_cfg <= 0; n_bad <= 0; st <= PRE ? S_I0 : S_IDLE; ik <= 0; hold_n <= 8'd1; hold_skip <= 0; have_ref <= 0; rsteps <= 0; prob <= 0; end
    else begin
      if (out_rewind) oidx <= 16'd0; else if (out_adv) oidx <= oidx + 16'd1;
      if (res_ready && out_adv && out_tail) begin if (phase) begin res_ready <= 1'b0; phase <= 1'b0; end else phase <= 1'b1; end
      case (st)
        S_IDLE: if (in_vld) begin
          sh <= full; bc <= bc + 5'd1;
          if (bc == 5'd31 || in_tail) begin
            bc <= 5'd0;
            if (ftype == 4'd0 || (ftype >= 4'd2 && ftype <= 4'd14)) begin cur_n <= wordnow[27:14]; cur_e <= wordnow[13:0]; cur_fix <= wordnow[27:0]; cur_dt <= dtof(ftype); cur_gap <= (ftype >= 4'd5); n_win <= n_win + 16'd1; st <= S_F0; end
            else if (ftype == 4'd1) begin
              n_cfg <= n_cfg + 16'd1;
              if (ffield == 2'd0) ld_wp <= wordnow[NB-1:0];
              else if (ffield == 2'd1) ld_wn <= wordnow[NB-1:0];
              else if (ffield == 2'd2) begin ld_thr <= wordnow[AW-1:0]; ld_start <= 1'b1; end
              else begin hold_n <= wordnow[7:0]; hold_skip <= wordnow[8]; if (wordnow[9]) hold_clr <= 1'b1; end
            end
            else begin key <= {16'd0, 8'd0, 8'd15}; dat <= wordnow; phase <= 1'b0; res_ready <= 1'b1; n_win <= n_win + 16'd1; end
          end
        end
        S_F0: begin dn <= $signed({cur_n[13], cur_n}) - rn_eff; de <= $signed({cur_e[13], cur_e}) - re_eff; steps <= (stsum > 9'd127) ? 8'd127 : stsum[7:0]; st <= S_F1; end
        S_F1: begin nm <= (sn > 32'sd32767) ? 17'sd32767 : (sn < -32'sd32767) ? -17'sd32767 : sn[16:0]; em <= (se > 32'sd32767) ? 17'sd32767 : (se < -32'sd32767) ? -17'sd32767 : se[16:0]; st <= S_F2; end
        S_F2: begin d2 <= nm * nm + em * em; wk <= 4'd0; st <= S_F3; end
        S_F3: begin
          if (wk == 4'd0) le150 <= (d2 <= {2'b00, sq});
          else if (wk <= 4'd4) wires[wk - 1] <= (d2 <= {2'b00, sq});
          else if (wk <= 4'd8) wires[wk - 1] <= (d2 >= {2'b00, sq}) && le150;
          else wires[wk - 1] <= (d2 > {2'b00, sq});
          if (wk == 4'd12) st <= S_F4; else wk <= wk + 4'd1;
        end
        S_F4: begin s_bits <= {{(NB-12){1'b0}}, wires}; run_start <= 1'b1; st <= S_RUN; end
        S_RUN: if (run_done) begin hdin <= ans_valid ? {{(4-$clog2(K)){1'b0}}, ans_class} : 4'hF; hen <= 1'b1; conf_r <= confof(cnt_flat); st <= S_H1; end
        S_H1: st <= S_H2;
        S_H2: begin key <= {16'd0, conf_r, 4'd0, KEYALL ? 4'd0 : hdout}; dat <= {nib, cur_fix}; phase <= 1'b0; res_ready <= 1'b1;
          if (gapw) begin prob <= 2'd3; ref_n <= cur_n; ref_e <= cur_e; rsteps <= 7'd0; end
          else if (prob != 2'd0) begin prob <= (hdout == 4'd0) ? prob - 2'd1 : 2'd3; ref_n <= cur_n; ref_e <= cur_e; rsteps <= 7'd0; end
          else if (hdout == 4'd0) begin ref_n <= cur_n; ref_e <= cur_e; have_ref <= 1'b1; rsteps <= 7'd0; end
          else rsteps <= (stsum > 9'd127) ? 7'd127 : stsum[6:0];
          if (!have_ref) have_ref <= 1'b1;
          st <= S_IDLE; end
        S_I0: if (ik == K) st <= S_IDLE; else begin ld_wp <= PWP[ik*NB +: NB]; ld_wn <= PWN[ik*NB +: NB]; ld_thr <= PTHR[ik*AW +: AW]; st <= S_I1; end
        S_I1: begin ld_start <= 1'b1; st <= S_I2; end
        S_I2: st <= S_I3;
        S_I3: if (!ld_busy) begin ik <= ik + 8'd1; st <= S_I0; end
        default: st <= S_IDLE;
      endcase
    end
  end
endmodule
`default_nettype wire
