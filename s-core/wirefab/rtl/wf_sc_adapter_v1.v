// wf_sc_adapter_v1.v (ledger #2143): the ADAPTER between a wirefab and the S-Core far RAM (FUSED_WIREFAB_SCORE_SCOPE_v1.md). It is the "RAM side" of two port-form cells:
//   DATA IN  = a wf_sinkp cell: each received bit arrives on in_vld / in_bit / in_tail (LSB first, 32 bits a word; the TAIL bit ends the stream);
//   DATA OUT = a wf_srcp cell: the adapter presents the current result bit on out_bit / out_tail and out_adv says "the far end took it" (the cell then waits for the run's `start`).
// IN: the words are written to the S-Core far RAM at IN_BASE, IN_BASE + 1, ...  (one request in flight, as far_arb wants: request until f_rdy, then wait for f_ack).
// The tail starts the S-Core's batch sequencer (batch_seq_v2) at SCRIPT_A with one start pulse, then waits for the sequencer to be busy and done (err code 3 if it never goes busy, 4 + the
// sequencer's code if it ends with an error). The script itself is prepared in advance by the host (it copies the input region into the job's window, submits the job, waits, copies the
// answer to OUT_BASE).  Then the OUTW result words are read from OUT_BASE into a small buffer and res_ready goes high: that is the signal for the NEXT wirefab run (header to the
// DATA OUT cell), which streams the buffer (out_rewind at the start of that run restarts at bit 0). When the last bit has gone the adapter is ready for the next job.
// err_code: 0 ok; 1 the stream was not a whole number of 32-bit words (the last word is padded with zeros); 3 the sequencer never went busy (65,536 clocks); 4 + code: the sequencer's own error.
// The wirefab and S-Core know nothing of each other: this block is the only link.  No configuration port yet (F3).
`default_nettype none
module wf_sc_adapter_v1 #(parameter [20:0] IN_BASE = 21'h000100, OUT_BASE = 21'h000200, SCRIPT_A = 21'h000000, parameter OUTW = 1)
  (input wire clk, input wire rst,
   input wire in_vld, input wire in_bit, input wire in_tail, output wire in_ready,
   input wire out_rewind, input wire out_adv, output wire out_bit, output wire out_tail,
   output reg f_v, output reg f_we, output reg [20:0] f_a, output reg [31:0] f_wd, input wire f_rdy, input wire f_ack, input wire [31:0] f_ack_d,
   output reg bs_start, output wire [20:0] bs_a, input wire bs_busy, input wire bs_done, input wire [3:0] bs_err,
   output reg busy, output reg res_ready, output reg [3:0] err_code, output reg [15:0] in_words);
  localparam [3:0] S_COL = 0, S_WQ = 1, S_WA = 2, S_ST = 3, S_RUN = 4, S_RQ = 5, S_RA = 6, S_RES = 7;
  reg [3:0] st; reg [31:0] sh, wbuf; reg [4:0] bc; reg tail_seen, saw_busy; reg [15:0] to; reg [7:0] ridx;
  reg [31:0] res [0:OUTW-1];
  reg [15:0] oidx;
  assign bs_a = SCRIPT_A;
  assign in_ready = (st == S_COL);
  wire [31:0] full = {in_bit, sh[31:1]};
  assign out_bit = res[oidx[15:5]][oidx[4:0]];
  assign out_tail = (oidx == OUTW * 32 - 1);
  initial begin st = S_COL; f_v = 0; f_we = 0; bs_start = 0; busy = 0; res_ready = 0; err_code = 0; in_words = 0; oidx = 0; end
  always @(posedge clk) begin
    bs_start <= 1'b0;
    if (rst) begin st <= S_COL; f_v <= 0; busy <= 0; res_ready <= 0; err_code <= 0; in_words <= 0; bc <= 0; tail_seen <= 0; oidx <= 0; end
    else begin
      if (out_rewind) oidx <= 16'd0; else if (out_adv) oidx <= oidx + 16'd1;
      case (st)
        S_COL: begin
          if (in_vld) begin
            sh <= full; bc <= bc + 5'd1;
            if (bc == 5'd31) begin wbuf <= full; tail_seen <= in_tail; st <= S_WQ; f_v <= 1; f_we <= 1; f_a <= IN_BASE + in_words; f_wd <= full; bc <= 5'd0; busy <= 1; end
            else if (in_tail) begin wbuf <= full >> (5'd31 - bc); tail_seen <= 1; err_code <= 4'd1; st <= S_WQ; f_v <= 1; f_we <= 1; f_a <= IN_BASE + in_words; f_wd <= full >> (5'd31 - bc); bc <= 5'd0; busy <= 1; end
          end
          if (res_ready && out_adv && out_tail) res_ready <= 1'b0;   // the last result bit has gone: ready for the next job
        end
        S_WQ: if (f_rdy) begin f_v <= 0; st <= S_WA; end
        S_WA: if (f_ack) begin in_words <= in_words + 16'd1; if (tail_seen) st <= S_ST; else begin st <= S_COL; busy <= 0; end end
        S_ST: begin bs_start <= 1'b1; saw_busy <= 0; to <= 0; st <= S_RUN; end
        S_RUN: begin
          to <= to + 16'd1;
          if (bs_busy) saw_busy <= 1'b1;
          if (saw_busy && bs_done && !bs_busy) begin
            if (bs_err != 4'd0) begin err_code <= 4'd4 + bs_err; busy <= 0; st <= S_COL; in_words <= 0; tail_seen <= 0; end
            else begin ridx <= 0; st <= S_RQ; f_v <= 1; f_we <= 0; f_a <= OUT_BASE; end
          end else if (!saw_busy && to == 16'hFFFF) begin err_code <= 4'd3; busy <= 0; st <= S_COL; in_words <= 0; tail_seen <= 0; end
        end
        S_RQ: if (f_rdy) begin f_v <= 0; st <= S_RA; end
        S_RA: if (f_ack) begin
          res[ridx] <= f_ack_d;
          if (ridx == OUTW - 1) begin st <= S_COL; res_ready <= 1'b1; busy <= 0; in_words <= 0; tail_seen <= 0; end
          else begin ridx <= ridx + 8'd1; st <= S_RQ; f_v <= 1; f_we <= 0; f_a <= OUT_BASE + ridx + 21'd1; end
        end
        default: st <= S_COL;
      endcase
    end
  end
endmodule
`default_nettype wire
