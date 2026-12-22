// tb_wfgps_v2.v (ledger #2215): tb_wfgps_v1.v (left as is) with the time-code front end wf_hexn_gps_v3 and the addresses of the v3 job image (IN_BASE 813, LEN_A 806).
// tb_wfgps_v1.v (ledger #2211): tb_wfdet_v5.v (left as is) with the GPS front end wf_hexn_gps_v3 (KEYALL 1: every fix is keyed class 0 = routed to the S-Core) and the S-Core addresses of the GPS job image (IN_BASE 806, LEN_A 799, set by -P in the sim script).
// tb_wfdet_v5.v (ledger #2200): tb_wfdet_v4.v (left as is) with wf_hexn_adapter_v2 (real Hex-N detector layer, power-up settings).
// tb_wfdet_v4.v (ledger #2190): tb_wfdet_v3.v (left as is) with wf_det_adapter_v4.
// tb_wfdet_v1.v (ledger #2170): tb_wfused_v8.v (left as is) with the DETECTOR adapter on the second port pair (gen_grid_v48 --ports2) and the command `j` (0x67). Was tb_wfused_v8.v (ledger #2166): tb_wfused_v7.v (left as is) plus the command `f`. Was tb_wfused_v7.v (ledger #2164): tb_wfused_v6.v (left as is) plus the command `e`. Was tb_wfused_v6.v (ledger #2161): tb_wfused_v5.v (left as is) plus the command `d` (arm the data-chosen path). Was tb_wfused_v5.v (ledger #2157): tb_wfused_v4.v (left as is) plus the command `b n k` (arm k autonomous returns of n words). Was tb_wfused_v4.v (ledger #2156): tb_wfused_v3.v (left as is) with the adapter v3 top (sc_top_k7_fused_v4). Was tb_wfused_v3.v (ledger #2151): tb_wfused_v2.v (left as is) for gen_grid_v42 --auto: input ad_res_i, commands `a n` (arm) and `q` (read the record). Was tb_wfused_v2.v (ledger #2149): tb_wfused_v1.v (left as is) with the STREAM adapter (sc_top_k7_fused_v4, always the real S-Core; parameters LEN_A, OUTMAX instead of OUTW; the grid is gen_grid_v41 --stream). Was tb_wfused_v1.v (ledger #2145): tb_wfgrid_cmd_v12.v (left as is) with the S-Core side added: the wirefab grid (gen_grid_v40 --ports IN,OUT) and sc_top_k7_fused_v1 (the real S-Core block + wf_sc_adapter_v1) in ONE simulation. The grid's DATA IN sink bits go to the adapter, the adapter's result goes out of the grid's DATA OUT source. The S-Core far RAM is loaded through the back door from +img=FILE (fused_image_v1.py) and the copy window is opened (the host's D command). New command  A : wait until the adapter has the result (res_ready) or an error, print `A clocks err`.
// tb_wfgrid_cmd_v12.v (ledger #2136): tb_wfgrid_cmd_v11.v (left as is) plus the command  H p  (0x4F, page byte of the 1024-word RAM of gen_grid_v39 --ram10; prints `H 79 p`). The W and R commands then address {page, byte}.
// tb_wfgrid_cmd_v11.v (ledger #2131): tb_wfgrid_cmd_v9.v (left as is) plus the bank command  N b  (0x4E, bank byte; the K, L, M, X and C commands then talk about cells 64*b .. 64*b+63) for grids above 64 cells.
// tb_wfgrid_cmd_v9.v (ledger #2111): tb_wfgrid_cmd_v8.v (left as is) plus the commands M (read the dead cell mask and its epoch, byte 0x4D: prints `M maskhex epoch`) and R maskhex (revive those cells, byte 0x4C + 8 mask bytes + 2 zero bytes).
// tb_wfgrid_cmd_v8.v (ledger #2109): tb_wfgrid_cmd_v6.v (left as is) with a 64-bit getv and the command X (the failure map, byte 0x58, 21 bytes: prints `X valid answered hdr src dst marks locks`).
// tb_wfgrid_cmd_v6.v (ledger #2101): tb_wfgrid_cmd_v5.v (left as is) plus the command C n (the cell list of route n). Was tb_wfgrid_cmd_v5.v (ledger #2091): tb_wfgrid_cmd_v4.v (left as is) plus the commands U n w1..wn (upload frames), P route n (play), Y n (read back); the byte buffer rb is 4224 long. Was tb_wfgrid_cmd_v4.v (ledger #2089): tb_wfgrid_cmd_v3.v (left as is) plus the command "D N" (wait N clocks). Was tb_wfgrid_cmd_v3.v (ledger #2086): tb_wfgrid_cmd_v2.v (left as is) plus the command "T" (the route table of gen_grid_v28 --routes: "T" then 24 bytes, 8 records of flags, source, sink). Was tb_wfgrid_cmd_v2.v (ledger #2038): tb_wfgrid_cmd_v1.v plus the command "S" (reads the second sink word of a fork build: "S word2 sink2_cell flags"). Was: tb_wfgrid_cmd_v1.v (ledger #1996): generic serial-level testbench for any gen_grid design (any W x H, any kinds): plays the PC over the serial pins from a command file.
//   vvp t.vvp +cmds=FILE [+dead=HEXMASK]      (compile with -DSIM; +dead = cells that never answer, bit k = cell k)
// File lines: "g mm N maskhex" (like G, and N clocks after the run starts the cells in the mask die for good; simulation only), "W aa dddddddd" (RAM word write, hex), "G mm" (run with mode mm, hex), "V", "I". Output lines: "Q status word setup data headers fail sink total" (decimal), "V W H cells ram", "I name type W cells H".
`timescale 1ns / 1ps
`ifdef REALSC
 `define FARHI 15
`else
 `define FARHI 13
`endif
module tb;
  parameter CPB = 6;
  reg clk = 0; always #5 clk = ~clk; reg rx = 1; wire tx, l0, l1, l2, l3;
  parameter [20:0] IN_BASE = 813, LEN_A = 806, OUT_BASE = 4096, SCRIPT_A = 256; parameter OUTMAX = 32;
  wire k_vld, k_bit, k_tail, in_ready, o_bit, o_tail, o_adv, run_start; wire [2:0] sled; wire ad_busy, ad_res_ready; wire [3:0] ad_err; wire [15:0] ad_in_words;
  board_top_wfgrid #(.CPB(CPB)) dut (.BOARD_CLK(clk), .UART_RX(rx), .UART_TX(tx), .LED0_N(l0), .LED1_N(l1), .LED2_N(l2), .LED3_N(l3),
     .ad_k_vld(k_vld), .ad_k_bit(k_bit), .ad_k_tail(k_tail), .ad_in_ready(in_ready), .ad_out_bit(o_bit), .ad_out_tail(o_tail), .ad_out_adv(o_adv), .ad_run_start(run_start), .ad_res_i(ad_res_ready),
     .ad2_k_vld(d_vld), .ad2_k_bit(d_bit), .ad2_k_tail(d_tail), .ad2_in_ready(d_inr), .ad2_out_bit(d_obit), .ad2_out_tail(d_otail), .ad2_out_adv(d_oadv), .ad2_res_i(d_rr));
  wire d_vld, d_bit, d_tail, d_inr, d_obit, d_otail, d_oadv, d_rr; wire [15:0] d_nw;
  reg rst_h = 1'b1; initial begin #300 rst_h = 1'b0; end
  wf_hexn_gps_v3 #(.K(3), .KEYALL(1), .NB(18), .AW(7), .PRE(1), .PWP({18'h00F00, 18'h000F0, 18'h0000F}), .PWN(54'd0), .PTHR({7'd25, 7'd25, 7'd25})) det (.clk(clk), .rst(rst_h), .in_vld(d_vld), .in_bit(d_bit), .in_tail(d_tail), .in_ready(d_inr), .out_rewind(run_start), .out_adv(d_oadv), .out_bit(d_obit), .out_tail(d_otail), .res_ready(d_rr), .n_win(d_nw), .n_cfg(), .n_bad());
  sc_top_k7_fused_v4 #(.IN_BASE(IN_BASE), .LEN_A(LEN_A), .OUT_BASE(OUT_BASE), .SCRIPT_A(SCRIPT_A), .OUTMAX(OUTMAX), .NB(2), .S(8), .QD(16), .IMEM_WORDS(1024), .DMW(16), .DSH(256), .SHL(14), .FZ(1), .ULW(5), .NU(2), .MULU(6), .FAR_AW(16), .JK(32), .RXGAP(512))
     sc (.SYS_CLK(clk), .led(sled), .in_vld(k_vld), .in_bit(k_bit), .in_tail(k_tail), .in_ready(in_ready), .out_rewind(run_start), .out_adv(o_adv), .out_bit(o_bit), .out_tail(o_tail),
         .ad_busy(ad_busy), .ad_res_ready(ad_res_ready), .ad_err(ad_err), .ad_in_words(ad_in_words));
  reg rr_d = 0; reg [15:0] iw_d = 0; reg [3:0] er_d = 0;
  always @(posedge clk) begin rr_d <= ad_res_ready; iw_d <= ad_in_words; er_d <= ad_err;
    if (sc.adp.bs_start) $display("EV %0d bs_start", cyc);
    if (ad_res_ready != rr_d) $display("EV %0d res_ready %0d", cyc, ad_res_ready);
    if (ad_in_words != iw_d) $display("EV %0d in_words %0d", cyc, ad_in_words);
    if (k_vld && k_tail && in_ready) $display("EV %0d IN tail accepted", cyc);
    if (o_adv && o_tail) $display("EV %0d OUT tail bit taken", cyc);
    if (dut.sx_start) $display("EV %0d sx_start (frame %0d, state)", cyc, dut.sx_cnt);
    if (dut.run_done) $display("EV %0d run_done fs %0d", cyc, dut.fs);
    if (ad_err != er_d) $display("EV %0d err %0d", cyc, ad_err);
  end
  reg [1023:0] imgname; reg [31:0] ia, iv; integer fi, ii, cyc = 0;
  always @(posedge clk) cyc <= cyc + 1;
  initial begin
    if (!$value$plusargs("img=%s", imgname)) begin $display("need +img"); $finish; end
    for (ii = 0; ii < 16384; ii = ii + 1) begin sc.ctl.mem_lo[ii] = 0; sc.ctl.mem_hi[ii] = 0; end
    fi = $fopen(imgname, "r");
    while (!$feof(fi)) begin rc = $fscanf(fi, "%h %h\n", ia, iv); if (rc == 2) begin if (ia[`FARHI]) sc.ctl.mem_hi[ia[`FARHI-1:0]] = iv; else sc.ctl.mem_lo[ia[`FARHI-1:0]] = iv; end end
    $fclose(fi);
    wait (sc.por_done && sc.init_done); repeat (20) @(posedge clk);
    sc.blocks[0].b.lim_b = 21'h200; sc.blocks[0].b.lim_l = 22'h1000;
  end
  reg [7:0] rb [0:4223]; integer nrb = 0; integer fd, rc, errs = 0; reg [8*256-1:0] fname; reg [7:0] cmd; reg [31:0] a, d; integer i, kn; reg [63:0] km;
  task sendb(input [7:0] v); integer j; begin rx = 0; repeat (CPB) @(posedge clk); for (j = 0; j < 8; j = j + 1) begin rx = v[j]; repeat (CPB) @(posedge clk); end rx = 1; repeat (CPB) @(posedge clk); end endtask
  task recv(input integer nbytes); integer j, m; reg [7:0] v; begin nrb = 0; for (m = 0; m < nbytes; m = m + 1) begin wait (tx == 0); repeat (CPB + CPB / 2) @(posedge clk); for (j = 0; j < 8; j = j + 1) begin v[j] = tx; repeat (CPB) @(posedge clk); end rb[nrb] = v; nrb = nrb + 1; end end endtask
  function [63:0] getv(input integer off, input integer len); integer j; begin getv = 0; for (j = 0; j < len; j = j + 1) getv = (getv << 8) | rb[off + j]; end endfunction
  initial begin
    if (!$value$plusargs("cmds=%s", fname)) begin $display("no +cmds"); $finish; end
    fd = $fopen(fname, "r"); if (fd == 0) begin $display("cannot open command file"); $finish; end
    repeat (400) @(posedge clk);
    while (!$feof(fd)) begin
      rc = $fscanf(fd, " %c", cmd);
      if (rc == 1) begin
        if (cmd == "W") begin rc = $fscanf(fd, " %h %h", a, d); sendb(8'h57); sendb(a[7:0]); sendb(d[31:24]); sendb(d[23:16]); sendb(d[15:8]); sendb(d[7:0]); recv(1); if (rb[0] != 8'h57) errs = errs + 1; end
        else if (cmd == "G") begin rc = $fscanf(fd, " %h", a); sendb(8'h47); sendb(a[7:0]); recv(15);
          $display("Q %0d %0d %0d %0d %0d %0d %0d %0d", rb[1], getv(2, 4), getv(6, 2), getv(8, 2), rb[10], rb[11], rb[12], getv(13, 2)); end
        else if (cmd == "T") begin sendb(8'h54); recv(25); $display("T %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d", rb[1], rb[2], rb[3], rb[4], rb[5], rb[6], rb[7], rb[8], rb[9], rb[10], rb[11], rb[12], rb[13], rb[14], rb[15], rb[16], rb[17], rb[18], rb[19], rb[20], rb[21], rb[22], rb[23], rb[24]); end   // v3: the route table (ledger #2086)
        else if (cmd == "C") begin rc = $fscanf(fd, " %d", kn); sendb(8'h80 + kn[7:0]); recv(19); $display("C %0d %0d %016x %016x", rb[1], rb[2], getv(3, 8), getv(11, 8)); end   // v6: the cell list of route kn (byte 0x80 + n)
        else if (cmd == "X") begin sendb(8'h58); recv(21); $display("X %0d %0d %0d %0d %0d %016x %016x", rb[1][7], rb[1][6], rb[2], rb[3], rb[4], getv(5, 8), getv(13, 8)); end   // v8: the failure map
        else if (cmd == "M") begin sendb(8'h4D); recv(11); $display("M %016x %0d", getv(1, 8), getv(9, 2)); end   // v9: the dead cell mask and its epoch
        else if (cmd == "R") begin rc = $fscanf(fd, " %h", km); sendb(8'h4C); for (i = 7; i >= 0; i = i - 1) sendb(km[8*i +: 8]); sendb(8'h00); sendb(8'h00); recv(1); if (rb[0] != 8'h4C) errs = errs + 1; end   // v9: revive the cells in the mask
        else if (cmd == "D") begin rc = $fscanf(fd, " %d", a); repeat (a) @(posedge clk); end   // v4: wait N clocks (the time-out test)
        else if (cmd == "U") begin rc = $fscanf(fd, " %d", kn); sendb(8'h55); sendb(kn[15:8]); sendb(kn[7:0]); for (i = 0; i < kn; i = i + 1) begin rc = $fscanf(fd, " %h", d); sendb(d[31:24]); sendb(d[23:16]); sendb(d[15:8]); sendb(d[7:0]); end recv(3); $display("U %0d", getv(1, 2)); end   // v5: upload n frames (the serial buffer)
        else if (cmd == "P") begin rc = $fscanf(fd, " %d %d", a, kn); sendb(8'h50); sendb(a[7:0]); sendb(kn[15:8]); sendb(kn[7:0]); recv(6); $display("P %0d %0d %0d", rb[1], getv(2, 2), getv(4, 2)); end   // play n frames over route a
        else if (cmd == "Y") begin rc = $fscanf(fd, " %d", kn); sendb(8'h59); sendb(kn[15:8]); sendb(kn[7:0]); recv(1 + 4 * kn); for (i = 0; i < kn; i = i + 1) $display("Y %08x", getv(1 + 4 * i, 4)); end   // read back n received frames
        else if (cmd == "S") begin sendb(8'h53); recv(7); $display("S %0d %0d %0d", getv(1, 4), rb[5], rb[6]); end   // v2: the second sink word of a fork (ledger #2038)
        else if (cmd == "g") begin   // "g mm N maskhex": run like G, and N clocks after the mode byte the cells in maskhex die (stop answering) for good: a failure in the middle of a run
          rc = $fscanf(fd, " %h %d %h", a, kn, km); sendb(8'h47); sendb(a[7:0]);
          fork begin repeat (kn) @(posedge clk); dut.deadmask = dut.deadmask | km; end join_none
          recv(15); $display("Q %0d %0d %0d %0d %0d %0d %0d %0d", rb[1], getv(2, 4), getv(6, 2), getv(8, 2), rb[10], rb[11], rb[12], getv(13, 2)); end
        else if (cmd == "K") begin   // "K maskhex delay": the card's own kill command (a --killable build): arm a kill for the next run
          rc = $fscanf(fd, " %h %d", km, kn); sendb(8'h4B); for (i = 7; i >= 0; i = i - 1) sendb(km[8*i +: 8]); sendb(kn[15:8]); sendb(kn[7:0]); recv(1); if (rb[0] != 8'h4B) errs = errs + 1; end
        else if (cmd == "H") begin rc = $fscanf(fd, " %d", kn); sendb(8'h4F); sendb(kn[7:0]); recv(2); $display("H %0d %0d", rb[0], rb[1]); end   // v12: the RAM page (0x4F, page byte)
        else if (cmd == "N") begin rc = $fscanf(fd, " %d", kn); sendb(8'h4E); sendb(kn[7:0]); recv(2); $display("N %0d %0d", rb[0], rb[1]); end
        else if (cmd == "A") begin kn = cyc; while (!ad_res_ready && ad_err == 0 && cyc - kn < 400000) @(posedge clk); $display("A %0d %0d %0d", cyc - kn, ad_err, ad_in_words); end
        else if (cmd == "a") begin rc = $fscanf(fd, " %d", kn); sendb(8'h61); sendb(kn[7:0]); recv(2); $display("a %0d", rb[1]); end   // v3: arm the autonomous return for n result words
        else if (cmd == "e") begin sendb(8'h65); recv(2); $display("e %0d", rb[1]); end   // v7: arm a data-chosen path with a HELD payload route
        else if (cmd == "h") begin rc = $fscanf(fd, " %d", kn); sendb(8'h68); sendb(kn[15:8]); sendb(kn[7:0]); recv(2); $display("h %0d", rb[1]); end   // v10: the grid-side stream loop (gen_grid_v49 command h, 0x68, n = 2 bytes)
        else if (cmd == "j") begin sendb(8'h67); recv(2); $display("j %0d", rb[1]); end   // v9: arm a DETECTOR-triggered select (gen_grid_v48 command g, 0x67; "g" is the kill test of this bench)
        else if (cmd == "f") begin sendb(8'h66); recv(2); $display("f %0d", rb[1]); end   // v8: arm a data-chosen ROUTE (4 stored routes)
        else if (cmd == "d") begin sendb(8'h64); recv(2); $display("d %0d", rb[1]); end   // v6: arm one DATA-CHOSEN path (gen_grid_v45 --sel)
        else if (cmd == "b") begin rc = $fscanf(fd, " %d %d", kn, a); sendb(8'h62); sendb(kn[7:0]); sendb(a[7:0]); recv(3); $display("b %0d %0d", rb[1], rb[2]); end   // v5: arm k returns (b n k)
        else if (cmd == "q") begin sendb(8'h41); recv(10); $display("AR %0d %0d %0d %0d %0d %0d", rb[1][7], rb[1][6], rb[1][5], rb[2][3:0], getv(3, 4), getv(7, 2)); $display("ARS %0d", rb[9][2:0]); $display("ARJ %0d", rb[1][2:0]); end   // v3: the autonomous return record: armed done bad runstatus word0 count, play status
        else if (cmd == "Z") begin sendb(8'h5A); recv(1); if (rb[0] != 8'h5A) errs = errs + 1; end
        else if (cmd == "V") begin sendb(8'h56); recv(5); $display("V %0d %0d %0d %0d", rb[1], rb[2], rb[3], rb[4]); end
        else if (cmd == "I") begin sendb(8'h49); recv(25); $display("I %0d %0d %0d %0d", rb[21], rb[22], rb[23], rb[24]); end
      end
    end
    $display("DONE errs=%0d", errs); $finish;
  end
  initial begin #(64'd8000000000); $display("TIMEOUT"); $finish; end
endmodule
