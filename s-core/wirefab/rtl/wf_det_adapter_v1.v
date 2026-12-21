// wf_det_adapter_v1.v (ledger #2170): the Hex-N style DETECTOR as a port-form adapter on the wirefab (second port pair, gen_grid_v48 --ports2), same handshake as wf_sc_adapter_v3.
//   IN : the DATA IN sink (port form) hands out bits, 32-bit frames, LSB first, tail on the last bit of a frame (in_vld, in_bit, in_tail, in_ready). The low NB bits of the frame are the WIRES of the detector bank; the other bits are ignored. A frame that ends early is padded with zeros.
//   BANK: K detectors (counted detector as in hexn_det_v4, window of ONE clock: net = sum of rx&w_pos - sum of rx&w_neg, margin = net - thr, signed, as the hexn_det_v4 arithmetic with PL = 1); the answer is the detector with the largest margin, ties to the lowest index (as hexn_argmax_v1), and only if that margin is >= 0, otherwise NONE (class value K).
//   OUT: res_ready goes high when the answer is ready; the DATA OUT source takes its bits from out_bit (32-bit word, LSB first, out_tail on bit 31): {16'd0, conf[7:0], cls[7:0]} with cls = class or K for NONE and conf = the best margin clamped to 0..255 (0 for NONE). out_rewind (the grid's run start) restarts at bit 0, out_adv says a bit was taken, res_ready drops after bit 31 has gone. in_ready is low while a result is waiting.
// Weights and thresholds are PARAMETERS here (taught by tang/wfdet_teach_v1.py, which prints them); loading them at run time is a later step.
`default_nettype none
module wf_det_adapter_v1 #(parameter NB = 12, parameter K = 3,
    parameter [K*NB-1:0] WP = 0, parameter [K*NB-1:0] WN = 0, parameter [K*9-1:0] THR = 0)   // THR: K signed 9-bit thresholds, detector k at [9k +: 9]
  (input wire clk, input wire rst,
   input wire in_vld, input wire in_bit, input wire in_tail, output wire in_ready,
   input wire out_rewind, input wire out_adv, output wire out_bit, output wire out_tail,
   output reg res_ready, output reg [15:0] n_win);
  reg [31:0] sh; reg [4:0] bc; reg [31:0] key;
  assign in_ready = ~res_ready;
  wire [31:0] full = {in_bit, sh[31:1]};
  wire [31:0] wordnow = (bc == 5'd31) ? full : (full >> (5'd31 - bc));
  // classifier on a given word
  function [15:0] classify(input [31:0] wv);
    integer k, j; integer net, mg, best; integer win; reg [NB-1:0] rx;
    begin
      rx = wv[NB-1:0]; best = -1000000; win = 0;
      for (k = 0; k < K; k = k + 1) begin
        net = 0;
        for (j = 0; j < NB; j = j + 1) net = net + ((rx[j] & WP[k*NB+j]) ? 1 : 0) - ((rx[j] & WN[k*NB+j]) ? 1 : 0);
        mg = net - $signed(THR[k*9 +: 9]);
        if (mg > best) begin best = mg; win = k; end
      end
      if (best < 0) classify = {8'd0, K[7:0]};
      else classify = {(best > 255) ? 8'd255 : best[7:0], win[7:0]};
    end
  endfunction
  reg [15:0] oidx;
  assign out_bit = key[oidx[4:0]];
  assign out_tail = (oidx[4:0] == 5'd31);
  initial begin sh = 0; bc = 0; key = 0; res_ready = 0; oidx = 0; n_win = 0; end
  always @(posedge clk) begin
    if (rst) begin res_ready <= 0; bc <= 0; oidx <= 0; n_win <= 0; end
    else begin
      if (out_rewind) oidx <= 16'd0; else if (out_adv) oidx <= oidx + 16'd1;
      if (res_ready && out_adv && out_tail) res_ready <= 1'b0;
      if (in_vld && in_ready) begin
        sh <= full; bc <= bc + 5'd1;
        if (bc == 5'd31 || in_tail) begin
          key <= {16'd0, classify(wordnow)}; res_ready <= 1'b1; bc <= 5'd0; n_win <= n_win + 16'd1;
        end
      end
    end
  end
endmodule
`default_nettype wire
