// wf_hexn_adapter_v2.v (ledger #2200): wf_hexn_adapter_v1.v (left as is, #2198) plus POWER-UP SETTINGS: parameter PRE = 1 loads the K detectors from PWP / PWN / PTHR (detector k = bits [k*NB +: NB] / [k*AW +: AW]) after reset, before any frame is taken (in_ready is low meanwhile), so a build works without setup frames; PRE = 0 behaves as v1. Was wf_hexn_adapter_v1.v (ledger #2198): the REAL Hex-N layer 1 (hexn_bank_v19 + hexn_hold_v2, clones in rtl/hexn_l1/ from branch Hex-N, not modified) behind the same frame interface as wf_det_adapter_v4 (the toy bank). Scope: WIREFAB_HEXN_DETECTOR_SCOPE_v1.md.
//   IN : 32-bit frames, LSB first, tail on bit 31 (as the toy adapter). Bits [31:28] = type.
//        type 0 = a WINDOW: the low NB bits are the wires; the bank is run (run_start, wait run_done, about 45 clocks), the answer goes through the HOLD counter, key + data frames are offered.
//        type 1 = a SETUP frame (no answer), bits [25:24] = field: 0 = WP of the NEXT detector load (NB bits), 1 = WN (NB bits), 2 = THR (AW bits) and COMMIT: the three values are loaded as ONE detector into the bank's shift-chain loader (ld_start); detectors must be loaded in ascending order 0..K-1, K loads replace the whole chain (hexn_loader_v1 / cfgbank_v2);
//                 3 = HOLD: bits [7:0] = hold length n (0 or 1 passes every change), bit 8 = skip_none, bit 9 = clear the hold (the next answer is taken at once).
//        other types: key = NONE, the word is just carried (as the toy adapter).
//   OUT: two 32-bit frames per window, as wf_det_adapter_v4: first the KEY {16'd0, conf[7:0], class[7:0]}, then the original input word. class = the HELD class (hexn_hold_v2 output), NONE = 15. conf = {runner-up burst count[3:0], best burst count[3:0]} of THIS window's bank answer (cnt_flat, 4 bits per detector; this is my choice, not a Hex-N rule [open]).
//        out_rewind restarts the current frame; res_ready drops after bit 31 of the DATA frame. in_ready is low only while a window is being run (about 45 clocks): a frame can not complete in that time.
`default_nettype none
module wf_hexn_adapter_v2 #(parameter K = 3, parameter NB = 18, parameter AW = 7, parameter PL = 10, parameter W = 2, parameter NC = 1, parameter PRE = 0, parameter [K*NB-1:0] PWP = 0, parameter [K*NB-1:0] PWN = 0, parameter [K*AW-1:0] PTHR = 0) (
   input wire clk, input wire rst,
   input wire in_vld, input wire in_bit, input wire in_tail, output wire in_ready,
   input wire out_rewind, input wire out_adv, output wire out_bit, output wire out_tail,
   output reg res_ready, output reg [15:0] n_win, output reg [15:0] n_cfg, output reg [15:0] n_bad);
  reg [31:0] sh; reg [4:0] bc; reg [31:0] key, dat; reg phase; reg [15:0] oidx;
  reg [NB-1:0] ld_wp, ld_wn, wp_hold, wn_hold; reg [AW-1:0] ld_thr; reg ld_start;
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
  localparam [2:0] S_IDLE = 0, S_RUN = 1, S_H1 = 2, S_H2 = 3, S_I0 = 4, S_I1 = 5, S_I2 = 6, S_I3 = 7;
  reg [2:0] st; reg [7:0] ik; reg [7:0] conf_r;
  assign in_ready = (st == S_IDLE);
  wire [31:0] full = {in_bit, sh[31:1]};
  wire [31:0] wordnow = (bc == 5'd31) ? full : (full >> (5'd31 - bc));
  assign out_bit = phase ? dat[oidx[4:0]] : key[oidx[4:0]];
  assign out_tail = (oidx[4:0] == 5'd31);
  wire [3:0] ftype = wordnow[31:28]; wire [1:0] ffield = wordnow[25:24];
  // confidence: best and runner-up burst counts of this window
  function [7:0] confof(input [4*K-1:0] c);
    integer a; reg [3:0] b1, b2, v;
    begin b1 = 0; b2 = 0;
      for (a = 0; a < K; a = a + 1) begin v = c[4*a +: 4]; if (v > b1) begin b2 = b1; b1 = v; end else if (v > b2) b2 = v; end
      confof = {b2, b1};
    end
  endfunction
  initial begin sh = 0; bc = 0; key = 0; dat = 0; phase = 0; res_ready = 0; oidx = 0; n_win = 0; n_cfg = 0; n_bad = 0; st = PRE ? S_I0 : S_IDLE; ik = 0; run_start = 0; ld_start = 0; hen = 0; hold_n = 8'd1; hold_skip = 0; hold_clr = 0; ld_wp = 0; ld_wn = 0; ld_thr = 0; s_bits = 0; hdin = 0; conf_r = 0; end
  always @(posedge clk) begin
    run_start <= 1'b0; ld_start <= 1'b0; hen <= 1'b0; hold_clr <= 1'b0;
    if (rst) begin phase <= 0; res_ready <= 0; bc <= 0; oidx <= 0; n_win <= 0; n_cfg <= 0; n_bad <= 0; st <= PRE ? S_I0 : S_IDLE; ik <= 0; hold_n <= 8'd1; hold_skip <= 0; end
    else begin
      if (out_rewind) oidx <= 16'd0; else if (out_adv) oidx <= oidx + 16'd1;
      if (res_ready && out_adv && out_tail) begin if (phase) begin res_ready <= 1'b0; phase <= 1'b0; end else phase <= 1'b1; end
      case (st)
        S_IDLE: if (in_vld) begin
          sh <= full; bc <= bc + 5'd1;
          if (bc == 5'd31 || in_tail) begin
            bc <= 5'd0;
            if (ftype == 4'd0) begin s_bits <= wordnow[NB-1:0]; dat <= wordnow; run_start <= 1'b1; st <= S_RUN; n_win <= n_win + 16'd1; end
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
        S_RUN: if (run_done) begin hdin <= ans_valid ? {{(4-$clog2(K)){1'b0}}, ans_class} : 4'hF; hen <= 1'b1; conf_r <= confof(cnt_flat); st <= S_H1; end
        S_I0: if (ik == K) st <= S_IDLE; else begin ld_wp <= PWP[ik*NB +: NB]; ld_wn <= PWN[ik*NB +: NB]; ld_thr <= PTHR[ik*AW +: AW]; st <= S_I1; end
        S_I1: begin ld_start <= 1'b1; st <= S_I2; end
        S_I2: st <= S_I3;
        S_I3: if (!ld_busy) begin ik <= ik + 8'd1; st <= S_I0; end
        S_H1: st <= S_H2;
        S_H2: begin key <= {16'd0, conf_r, 4'd0, hdout}; phase <= 1'b0; res_ready <= 1'b1; st <= S_IDLE; end
        default: st <= S_IDLE;
      endcase
    end
  end
endmodule
`default_nettype wire
