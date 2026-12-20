// tb_sc_adapter_v2.v (ledger #2149; from tb_sc_adapter_v1.v): the adapter wf_sc_adapter_v1 with the REAL far_arb and farram_bram_v2 and a behavioural stand-in for the S-Core batch sequencer (on start: busy, read the
// input words from the far RAM, write their SUM to OUT_BASE, done). The wirefab side is driven like the port-form cells do: bits LSB first, vld only while in_ready, the tail on the last bit;
// the result is read out bit by bit with out_rewind / out_adv as a wf_srcp does. Prints `adapter-test ... ok/FAIL` lines and `DONE errs=N`.
`timescale 1ns/1ps
module tb_sc_adapter_v2;
  reg clk = 0, rst = 1; always #10 clk = ~clk;
  reg in_vld = 0, in_bit = 0, in_tail = 0; wire in_ready;
  reg out_rewind = 0, out_adv = 0; wire out_bit, out_tail;
  wire f_v, f_we; wire [20:0] f_a; wire [31:0] f_wd; wire f_rdy, f_ack; wire [31:0] f_ack_d;
  wire bs_start; wire [20:0] bs_a; reg bs_busy = 0, bs_done = 0; reg [3:0] bs_err = 0;
  wire busy, res_ready; wire [3:0] err_code; wire [15:0] in_words;
  wf_sc_adapter_v2 #(.IN_BASE(21'h40), .LEN_A(21'h31), .OUT_BASE(21'h80), .SCRIPT_A(21'h0), .OUTMAX(8)) ad (.clk(clk), .rst(rst), .in_vld(in_vld), .in_bit(in_bit), .in_tail(in_tail), .in_ready(in_ready),
    .out_rewind(out_rewind), .out_adv(out_adv), .out_bit(out_bit), .out_tail(out_tail), .f_v(f_v), .f_we(f_we), .f_a(f_a), .f_wd(f_wd), .f_rdy(f_rdy), .f_ack(f_ack), .f_ack_d(f_ack_d),
    .bs_start(bs_start), .bs_a(bs_a), .bs_busy(bs_busy), .bs_done(bs_done), .bs_err(bs_err), .busy(busy), .res_ready(res_ready), .err_code(err_code), .in_words(in_words));
  // far RAM, arbiter: port 0 = the sequencer stand-in, port 1 = the adapter
  reg m0_v = 0, m0_we = 0; reg [20:0] m0_a = 0; reg [31:0] m0_wd = 0; wire m0_rdy, m0_ack;
  wire [1:0] a_v = {f_v, m0_v}, a_we = {f_we, m0_we}; wire [41:0] a_a = {f_a, m0_a}; wire [63:0] a_wd = {f_wd, m0_wd};
  wire [1:0] a_rdy, a_ack; wire [31:0] a_d; assign m0_rdy = a_rdy[0]; assign m0_ack = a_ack[0]; assign f_rdy = a_rdy[1]; assign f_ack = a_ack[1]; assign f_ack_d = a_d;
  wire r_v, r_we, r_rdy, r_ack; wire [20:0] r_a; wire [31:0] r_wd, r_d; wire init_done;
  far_arb #(.NB(2)) arb (.clk(clk), .rst(rst), .req_v(a_v), .req_we(a_we), .req_a(a_a), .req_wd(a_wd), .req_rdy(a_rdy), .ack_v(a_ack), .ack_d(a_d),
    .f_req_v(r_v), .f_req_we(r_we), .f_req_a(r_a), .f_req_wd(r_wd), .f_req_rdy(r_rdy), .f_ack_v(r_ack), .f_ack_d(r_d));
  farram_bram_v2 #(.AW(10)) fr (.clk(clk), .rst(rst), .cfg_cl(2'd0), .cfg_dly(2'd0), .cfg_inv(1'b0), .reinit(1'b0), .req_v(r_v), .req_we(r_we), .req_a(r_a), .req_wd(r_wd),
    .req_rdy(r_rdy), .ack_v(r_ack), .ack_d(r_d), .init_done(init_done), .busy());
  integer errs = 0;
  // the sequencer stand-in
  task m0_rd(input [20:0] a, output [31:0] d); begin
    m0_v = 1; m0_we = 0; m0_a = a; @(posedge clk); while (!m0_rdy) @(posedge clk); m0_v = 0; @(posedge clk); while (!m0_ack) @(posedge clk); d = a_d; end endtask
  task m0_wr(input [20:0] a, input [31:0] d); begin
    m0_v = 1; m0_we = 1; m0_a = a; m0_wd = d; @(posedge clk); while (!m0_rdy) @(posedge clk); m0_v = 0; @(posedge clk); while (!m0_ack) @(posedge clk); end endtask
  integer starts = 0; integer nw; reg [31:0] acc, d0; integer j;
  always @(posedge clk) if (bs_start) begin
    starts = starts + 1; bs_done <= 0; bs_busy <= 1;
    repeat (50) @(posedge clk);
    nw = ad.in_words; acc = 0;
    for (j = 0; j < nw; j = j + 1) begin m0_rd(21'h40 + j, d0); acc = acc + d0; end   // (the stand-in sums what arrived)
    m0_rd(21'h33, d0); for (j = 0; j < d0; j = j + 1) m0_wr(21'h80 + j, acc + j);
    bs_busy <= 0; bs_done <= 1;
  end
  // the wirefab side
  task send(input integer nbits, input [127:0] data); integer i; begin
    for (i = 0; i < nbits; i = i + 1) begin
      @(negedge clk); while (!in_ready) @(negedge clk);   // ready is looked at in the middle of the clock, as the cell does (vld only in a cycle with ready)
      in_vld = 1; in_bit = data[i]; in_tail = (i == nbits - 1); @(negedge clk); in_vld = 0; in_tail = 0;
      if (i % 7 == 3) repeat (2) @(negedge clk);   // the stream is not always back to back
    end end endtask
  reg [31:0] got; integer b, tl_ok, k;
  // one frame = 32 bits with the tail on the last
  task frame(input [31:0] w); begin send(32, {96'd0, w}); end endtask
  task readout(input integer nw, output [255:0] w); integer wi; begin
    w = 0; tl_ok = 1; @(negedge clk); out_rewind = 1; @(negedge clk); out_rewind = 0;
    for (wi = 0; wi < nw; wi = wi + 1) for (b = 0; b < 32; b = b + 1) begin
      w[wi*32 + b] = out_bit; if ((b == 31) != out_tail) tl_ok = 0;
      if (wi < nw - 1 && !res_ready) tl_ok = 0;
      out_adv = 1; @(negedge clk); out_adv = 0; end
    repeat (3) @(negedge clk); if (res_ready) begin tl_ok = 0; $display("res_ready still high after the last bit"); end end endtask
  reg [255:0] gw; integer n_in, n_out; reg [31:0] sum;
  task header(input integer nin, input integer nout); begin m0_wr(21'h31, nin); m0_wr(21'h33, nout); end endtask
  task jobn(input integer nin, input integer nout, input [255:0] name); integer i; begin
    header(nin, nout); sum = 0;
    for (i = 0; i < nin; i = i + 1) begin frame(32'h1000 * (i + 1) + i); sum = sum + 32'h1000 * (i + 1) + i;
      repeat (4) @(posedge clk); if (i < nin - 1 && (res_ready || starts != starts_before)) begin errs = errs + 1; $display("adapter-test %0s FAIL started early at word %0d", name, i); end end
    repeat (5) @(posedge clk); while (!res_ready) @(posedge clk);
    readout(nout, gw); k = 0;
    for (i = 0; i < nout; i = i + 1) if (gw[i*32 +: 32] !== sum + i) k = k + 1;
    if (k != 0 || !tl_ok || err_code != 0 || in_words != 0) begin errs = errs + 1; $display("adapter-test %0s FAIL bad words %0d tail %0d err %0d in_words %0d", name, k, tl_ok, err_code, in_words); end
    else $display("adapter-test %0s ok (%0d in, %0d out)", name, nin, nout);
    repeat (5) @(posedge clk); starts_before = starts; end endtask
  integer starts_before = 0;
  initial begin
    repeat (4) @(posedge clk); rst = 0; while (!init_done) @(posedge clk); repeat (3) @(posedge clk);
    jobn(1, 1, "1 in 1 out");
    jobn(4, 1, "4 in 1 out");
    jobn(4, 4, "4 in 4 out");
    jobn(8, 8, "8 in 8 out");
    jobn(3, 2, "3 in 2 out");
    // a frame of 40 bits (a word and a partial one): err 1, nothing else
    header(2, 1); send(40, {88'd0, 8'h55, 32'h1234}); repeat (400) @(posedge clk);
    if (err_code != 1) begin errs = errs + 1; $display("adapter-test partial FAIL err %0d", err_code); end else $display("adapter-test partial frame: err 1 ok");
    $display("starts %0d", starts);
    $display("DONE errs=%0d", errs); $finish;
  end
  initial begin #60000000; $display("TIMEOUT errs=%0d", errs + 1); $finish; end
endmodule
