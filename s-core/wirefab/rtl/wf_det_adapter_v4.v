// wf_det_adapter_v4.v (ledger #2190): wf_det_adapter_v3.v (left as it ran on the card, #2185) with in_ready = 1: a window or any frame is taken even while a result is still pending, and replaces it. Found by the route-memory failure simulation (#2189): after a stored route failed, the data frame was never read out, res_ready stayed high, v3 refused the next window (in_ready = ~res_ready) and the loop stopped bad. Was:
// wf_det_adapter_v4.v (ledger #2180): wf_det_adapter_v2.v (left as it ran on the card, #2174) with OPTION B of WIREFAB_STREAM_LOOP_DESIGN_v1.md: the detector TAGS the word. After a window (or any frame that makes an answer) it offers TWO 32-bit output frames: first the KEY {16'd0, conf, class} as in v2, then the ORIGINAL INPUT WORD (all 32 bits as received). A run start (out_rewind) restarts the frame that is current at bit 0; when bit 31 of the key frame has been taken the phase moves to the data frame; res_ready stays high until bit 31 of the DATA frame has been taken. So the first run after a window (the key run) reads the key and the next run (the class route) reads the word from the same output source. Setup frames (type 1) are as in v2 and make no output. A build with this adapter must read BOTH frames of every window (a key-only reader, such as wffused_card_v11 to v14, would leave the adapter waiting for the data frame).
// wf_det_adapter_v4.v (ledger #2173): wf_det_adapter_v1.v (left as it ran on the card, #2172) with the weights LOADED AT RUN TIME.
// The Hex-N style DETECTOR as a port-form adapter on the wirefab (second port pair, gen_grid_v48 --ports2), same handshake as wf_sc_adapter_v3.
//   IN : the DATA IN sink (port form) hands out bits, 32-bit frames, LSB first, tail on the last bit of a frame (in_vld, in_bit, in_tail, in_ready). Bits [31:28] say what the frame is:
//        type 0 = a WINDOW: the low NB bits are the wires of the detector bank, bits [27:NB] are ignored; the answer is made (res_ready goes high).
//        type 1 = a SETUP frame: bits [27:26] = detector k (0..K-1), bits [25:24] = field (0 = positive weights WP of detector k, 1 = negative weights WN, 2 = threshold THR, 9 bits signed), bits [NB-1:0] = the value (for THR the low 9 bits). No answer is made (res_ready stays low); n_cfg counts setup frames. A setup frame with k >= K or field 3 is ignored (counted in n_bad).
//        other types (2..15): the answer is NONE with confidence 0, so a key run never waits for ever.
//        A frame that ends early is padded with zeros.
//   BANK: K detectors (counted detector as in hexn_det_v4, window of ONE clock: net = sum of rx&w_pos - sum of rx&w_neg, margin = net - thr, signed, as the hexn_det_v4 arithmetic with PL = 1); the answer is the detector with the largest margin, ties to the lowest index (as hexn_argmax_v1), and only if that margin is >= 0, otherwise NONE (class value K).
//   OUT: res_ready goes high when the answer is ready; the DATA OUT source takes its bits from out_bit (32-bit word, LSB first, out_tail on bit 31): {16'd0, conf[7:0], cls[7:0]} with cls = class or K for NONE and conf = the best margin clamped to 0..255 (0 for NONE). out_rewind (the grid's run start) restarts at bit 0, out_adv says a bit was taken, res_ready drops after bit 31 has gone. in_ready is low while a result is waiting.
// After reset the bank holds the parameter values (WP, WN, THR as in v1, taught by tang/wfdet_teach_v1.py), so a build without any setup frame behaves as in #2172.
`default_nettype none
module wf_det_adapter_v4 #(parameter NB = 12, parameter K = 3,
    parameter [K*NB-1:0] WP = 0, parameter [K*NB-1:0] WN = 0, parameter [K*9-1:0] THR = 0)   // THR: K signed 9-bit thresholds, detector k at [9k +: 9]
  (input wire clk, input wire rst,
   input wire in_vld, input wire in_bit, input wire in_tail, output wire in_ready,
   input wire out_rewind, input wire out_adv, output wire out_bit, output wire out_tail,
   output reg res_ready, output reg [15:0] n_win, output reg [15:0] n_cfg, output reg [15:0] n_bad);
  reg [31:0] sh; reg [4:0] bc; reg [31:0] key; reg [31:0] dat; reg phase;
  reg [K*NB-1:0] wp_r, wn_r; reg [K*9-1:0] thr_r;
  assign in_ready = 1'b1;   // v4: a new frame is always taken; a result that was never read out (a failed route run) is replaced by the new window (v3 blocked: in_ready = ~res_ready)
  wire [31:0] full = {in_bit, sh[31:1]};
  wire [31:0] wordnow = (bc == 5'd31) ? full : (full >> (5'd31 - bc));
  // classifier on a given word, using the run-time bank
  function [15:0] classify(input [31:0] wv);
    integer k, j; integer net, mg, best; integer win; reg [NB-1:0] rx;
    begin
      rx = wv[NB-1:0]; best = -1000000; win = 0;
      for (k = 0; k < K; k = k + 1) begin
        net = 0;
        for (j = 0; j < NB; j = j + 1) net = net + ((rx[j] & wp_r[k*NB+j]) ? 1 : 0) - ((rx[j] & wn_r[k*NB+j]) ? 1 : 0);
        mg = net - $signed(thr_r[k*9 +: 9]);
        if (mg > best) begin best = mg; win = k; end
      end
      if (best < 0) classify = {8'd0, K[7:0]};
      else classify = {(best > 255) ? 8'd255 : best[7:0], win[7:0]};
    end
  endfunction
  reg [15:0] oidx;
  assign out_bit = phase ? dat[oidx[4:0]] : key[oidx[4:0]];
  assign out_tail = (oidx[4:0] == 5'd31);
  wire [3:0] ftype = wordnow[31:28];
  wire [1:0] fk = wordnow[27:26];
  wire [1:0] ffield = wordnow[25:24];
  initial begin sh = 0; bc = 0; key = 0; dat = 0; phase = 0; res_ready = 0; oidx = 0; n_win = 0; n_cfg = 0; n_bad = 0; wp_r = WP; wn_r = WN; thr_r = THR; end
  always @(posedge clk) begin
    if (rst) begin phase <= 0; res_ready <= 0; bc <= 0; oidx <= 0; n_win <= 0; n_cfg <= 0; n_bad <= 0; wp_r <= WP; wn_r <= WN; thr_r <= THR; end
    else begin
      if (out_rewind) oidx <= 16'd0; else if (out_adv) oidx <= oidx + 16'd1;
      if (res_ready && out_adv && out_tail) begin if (phase) begin res_ready <= 1'b0; phase <= 1'b0; end else phase <= 1'b1; end
      if (in_vld && in_ready) begin
        sh <= full; bc <= bc + 5'd1;
        if (bc == 5'd31 || in_tail) begin
          bc <= 5'd0;
          if (ftype == 4'd0) begin key <= {16'd0, classify(wordnow)}; dat <= wordnow; phase <= 1'b0; res_ready <= 1'b1; n_win <= n_win + 16'd1; end
          else if (ftype == 4'd1) begin
            if (fk < K && ffield != 2'd3) begin
              if (ffield == 2'd0) wp_r[fk*NB +: NB] <= wordnow[NB-1:0];
              else if (ffield == 2'd1) wn_r[fk*NB +: NB] <= wordnow[NB-1:0];
              else thr_r[fk*9 +: 9] <= wordnow[8:0];
              n_cfg <= n_cfg + 16'd1;
            end else n_bad <= n_bad + 16'd1;
          end
          else begin key <= {16'd0, 8'd0, K[7:0]}; dat <= wordnow; phase <= 1'b0; res_ready <= 1'b1; n_win <= n_win + 16'd1; end
        end
      end
    end
  end
endmodule
`default_nettype wire
