// tb_fused_v1.v (ledger #2144): sc_top_k7_fused_v1 = the real S-Core block(s) + batch sequencer + far RAM + the wirefab adapter. The far RAM is loaded through the back door with the image
// from fused_image_v1.py (script, code, job window with ZERO input words). The wirefab side sends N words (bits LSB first, tail on the last bit); the adapter writes them to far RAM,
// the tail starts the batch sequencer, the S-Core runs the job, the adapter reads the answer and the test reads it back bit by bit like a wf_srcp would.
// +img=<file> +n=<words> +in_base=<dec> +out_base=<dec> +script=<dec>.  Prints `fused-test ... ok/FAIL` and `DONE errs=N`.
`timescale 1ns/1ps
module BSCANE2 #(parameter JTAG_CHAIN = 1) (output CAPTURE, DRCK, RESET, RUNTEST, SEL, SHIFT, TCK, TDI, TMS, UPDATE, input TDO);
    assign CAPTURE = 0; assign DRCK = 0; assign SEL = 0; assign SHIFT = 0; assign TDI = 0; assign UPDATE = 0; assign RESET = 0; assign RUNTEST = 0; assign TCK = 0; assign TMS = 0;
endmodule
module tb_fused_v1;
    parameter NB = 1, S = 2, FZ = 1, ULW = 2, NU = 2, QD = 16, IMW = 256, DMW = 16, DSH = 256, SHL = 14, JK = 32, RXGAP = 64;
    parameter [20:0] IN_BASE = 566, OUT_BASE = 4096, SCRIPT_A = 256;
    reg clk = 0; always #10 clk = ~clk;
    wire [2:0] led;
    reg in_vld = 0, in_bit = 0, in_tail = 0; wire in_ready; reg out_rewind = 0, out_adv = 0; wire out_bit, out_tail;
    wire ad_busy, ad_res_ready; wire [3:0] ad_err; wire [15:0] ad_in_words;
    sc_top_k7_fused_v1 #(.IN_BASE(IN_BASE), .OUT_BASE(OUT_BASE), .SCRIPT_A(SCRIPT_A), .OUTW(1), .NB(NB), .S(S), .QD(QD), .IMEM_WORDS(IMW), .DMW(DMW), .DSH(DSH), .SHL(SHL), .JK(JK), .RXGAP(RXGAP), .FZ(FZ), .ULW(ULW), .NU(NU), .FAR_AW(14))
        dut (.SYS_CLK(clk), .led(led), .in_vld(in_vld), .in_bit(in_bit), .in_tail(in_tail), .in_ready(in_ready), .out_rewind(out_rewind), .out_adv(out_adv), .out_bit(out_bit), .out_tail(out_tail),
             .ad_busy(ad_busy), .ad_res_ready(ad_res_ready), .ad_err(ad_err), .ad_in_words(ad_in_words));
    integer errs = 0, fi, r, i, nwords; reg [1023:0] imgname; reg [31:0] ia, iv; integer cyc0;
    task backdoor(input [31:0] a, input [31:0] v); begin if (a[13]) dut.ctl.mem_hi[a[12:0]] = v; else dut.ctl.mem_lo[a[12:0]] = v; end endtask
    initial begin
        if (!$value$plusargs("img=%s", imgname)) begin $display("need +img"); $finish; end
        if (!$value$plusargs("n=%d", nwords)) nwords = 4;
        for (i = 0; i < 8192; i = i + 1) begin dut.ctl.mem_lo[i] = 0; dut.ctl.mem_hi[i] = 0; end
        fi = $fopen(imgname, "r");
        while (!$feof(fi)) begin r = $fscanf(fi, "%h %h\n", ia, iv); if (r == 2) backdoor(ia, iv); end
        $fclose(fi);
    end
    reg [31:0] words [0:15]; reg [31:0] want, got; integer b, k, tl_ok;
    initial begin
        words[0] = 32'd1000; words[1] = 32'd2000; words[2] = 32'h00000FFF; words[3] = 32'd7; words[4] = 5; words[5] = 6; words[6] = 7; words[7] = 8;
        wait (dut.por_done && dut.init_done); repeat (20) @(negedge clk);
        // the host's `D` command (copy window) done through the back door: far words 0x200 .. 0x11FF may be copied
        dut.blocks[0].b.lim_b = 21'h200; dut.blocks[0].b.lim_l = 22'h1000;
        want = 0; for (k = 0; k < nwords; k = k + 1) want = want + words[k];
        cyc0 = $time / 20;
        for (k = 0; k < nwords; k = k + 1) for (b = 0; b < 32; b = b + 1) begin
            @(negedge clk); while (!in_ready) @(negedge clk);
            in_vld = 1; in_bit = words[k][b]; in_tail = (k == nwords - 1 && b == 31); @(negedge clk); in_vld = 0; in_tail = 0;
        end
        $display("fused-test: %0d words sent at clock %0d", nwords, $time / 20 - cyc0);
        while (!ad_res_ready && ad_err == 0) @(negedge clk);
        $display("fused-test: result ready at clock %0d, adapter err_code %0d", $time / 20 - cyc0, ad_err);
        got = 0; tl_ok = 1; @(negedge clk); out_rewind = 1; @(negedge clk); out_rewind = 0;
        for (b = 0; b < 32; b = b + 1) begin got[b] = out_bit; if ((b == 31) != out_tail) tl_ok = 0; out_adv = 1; @(negedge clk); out_adv = 0; end
        $display("far RAM %0d..%0d: %0d %0d %0d %0d  out(4096)=%0d  hdr(558..565): %0d %0d %0d %0d %0d %0d %0d %0d", IN_BASE, IN_BASE+3, dut.ctl.mem_lo[IN_BASE], dut.ctl.mem_lo[IN_BASE+1], dut.ctl.mem_lo[IN_BASE+2], dut.ctl.mem_lo[IN_BASE+3], dut.ctl.mem_lo[4096], dut.ctl.mem_lo[558], dut.ctl.mem_lo[559], dut.ctl.mem_lo[560], dut.ctl.mem_lo[561], dut.ctl.mem_lo[562], dut.ctl.mem_lo[563], dut.ctl.mem_lo[564], dut.ctl.mem_lo[565]);
        $display("trap cause %0d addr %h", dut.a_q_cause[2:0], dut.a_q_taddr[15:0]); $display("seq steps %0d tag %h  q_state %0d trap %0d  copy err %0d moved %0d", dut.a_s_steps[15:0], dut.a_s_tag[31:0], dut.a_q_state[1:0], dut.a_q_trap[0], dut.a_f_err[2:0], dut.a_f_moved[31:0]);
        if (got !== want || !tl_ok || ad_err != 0) begin errs = errs + 1; $display("fused-test sum of %0d words FAIL got %h want %h tail_ok %0d", nwords, got, want, tl_ok); end
        else $display("fused-test sum of %0d words ok  result %0d (%h)", nwords, got, got);
        repeat (5) @(negedge clk);
        $display("DONE errs=%0d", errs); $finish;
    end
    initial begin #40000000; $display("TIMEOUT at clock %0d: adapter busy %b res_ready %b err %0d in_words %0d seq busy %b done %b err %0d", $time/20, ad_busy, ad_res_ready, ad_err, ad_in_words, dut.a_s_busy[0], dut.a_s_done[0], dut.a_s_err[3:0]); $display("DONE errs=%0d", errs + 1); $finish; end
endmodule
