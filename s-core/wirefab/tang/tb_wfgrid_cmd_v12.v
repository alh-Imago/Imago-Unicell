// tb_wfgrid_cmd_v12.v (ledger #2136): tb_wfgrid_cmd_v11.v (left as is) plus the command  H p  (0x4F, page byte of the 1024-word RAM of gen_grid_v39 --ram10; prints `H 79 p`). The W and R commands then address {page, byte}.
// tb_wfgrid_cmd_v11.v (ledger #2131): tb_wfgrid_cmd_v9.v (left as is) plus the bank command  N b  (0x4E, bank byte; the K, L, M, X and C commands then talk about cells 64*b .. 64*b+63) for grids above 64 cells.
// tb_wfgrid_cmd_v9.v (ledger #2111): tb_wfgrid_cmd_v8.v (left as is) plus the commands M (read the dead cell mask and its epoch, byte 0x4D: prints `M maskhex epoch`) and R maskhex (revive those cells, byte 0x4C + 8 mask bytes + 2 zero bytes).
// tb_wfgrid_cmd_v8.v (ledger #2109): tb_wfgrid_cmd_v6.v (left as is) with a 64-bit getv and the command X (the failure map, byte 0x58, 21 bytes: prints `X valid answered hdr src dst marks locks`).
// tb_wfgrid_cmd_v6.v (ledger #2101): tb_wfgrid_cmd_v5.v (left as is) plus the command C n (the cell list of route n). Was tb_wfgrid_cmd_v5.v (ledger #2091): tb_wfgrid_cmd_v4.v (left as is) plus the commands U n w1..wn (upload frames), P route n (play), Y n (read back); the byte buffer rb is 4224 long. Was tb_wfgrid_cmd_v4.v (ledger #2089): tb_wfgrid_cmd_v3.v (left as is) plus the command "D N" (wait N clocks). Was tb_wfgrid_cmd_v3.v (ledger #2086): tb_wfgrid_cmd_v2.v (left as is) plus the command "T" (the route table of gen_grid_v28 --routes: "T" then 24 bytes, 8 records of flags, source, sink). Was tb_wfgrid_cmd_v2.v (ledger #2038): tb_wfgrid_cmd_v1.v plus the command "S" (reads the second sink word of a fork build: "S word2 sink2_cell flags"). Was: tb_wfgrid_cmd_v1.v (ledger #1996): generic serial-level testbench for any gen_grid design (any W x H, any kinds): plays the PC over the serial pins from a command file.
//   vvp t.vvp +cmds=FILE [+dead=HEXMASK]      (compile with -DSIM; +dead = cells that never answer, bit k = cell k)
// File lines: "g mm N maskhex" (like G, and N clocks after the run starts the cells in the mask die for good; simulation only), "W aa dddddddd" (RAM word write, hex), "G mm" (run with mode mm, hex), "V", "I". Output lines: "Q status word setup data headers fail sink total" (decimal), "V W H cells ram", "I name type W cells H".
`timescale 1ns / 1ps
module tb;
  parameter CPB = 6;
  reg clk = 0; always #5 clk = ~clk; reg rx = 1; wire tx, l0, l1, l2, l3;
  board_top_wfgrid #(.CPB(CPB)) dut (.BOARD_CLK(clk), .UART_RX(rx), .UART_TX(tx), .LED0_N(l0), .LED1_N(l1), .LED2_N(l2), .LED3_N(l3));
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
        else if (cmd == "L") begin $display("L %032x", dut.lkv); end   // v6 (simulation only): the lock flags of every cell, read straight from the grid (the ground truth the C command is checked against)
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
        else if (cmd == "Z") begin sendb(8'h5A); recv(1); if (rb[0] != 8'h5A) errs = errs + 1; end
        else if (cmd == "V") begin sendb(8'h56); recv(5); $display("V %0d %0d %0d %0d", rb[1], rb[2], rb[3], rb[4]); end
        else if (cmd == "I") begin sendb(8'h49); recv(25); $display("I %0d %0d %0d %0d", rb[21], rb[22], rb[23], rb[24]); end
      end
    end
    $display("DONE errs=%0d", errs); $finish;
  end
  initial begin #(64'd8000000000); $display("TIMEOUT"); $finish; end
endmodule
