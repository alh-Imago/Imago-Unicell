// tb_top_bram.v - drives wf_top_bram over its UART like the host tool does, with several header orders.
`timescale 1ns/1ps
module tb;
  parameter CLKDIV = 8, LAYOUT = 0;
  reg clk = 0; always #5 clk = ~clk;
  reg rx = 1; wire tx, l0, l1, l2, l3, l4, l5;
  wf_top_bram_v2 #(.CLKDIV(CLKDIV), .LAYOUT(LAYOUT)) dut (.BOARD_CLK(clk), .UART_RX(rx), .UART_TX(tx),
     .LED0_N(l0), .LED1_N(l1), .LED2_N(l2), .LED3_N(l3), .LED4_N(l4), .LED5_N(l5));
  // reply collector
  reg [7:0] rxb [0:255]; integer rxn = 0, i, b;
  initial forever begin
    @(negedge tx); repeat (CLKDIV + CLKDIV/2) @(posedge clk);
    for (i = 0; i < 8; i = i + 1) begin b[i] = tx; repeat (CLKDIV) @(posedge clk); end
    rxb[rxn] = b[7:0]; rxn = rxn + 1;
  end
  task sendb(input [7:0] d); integer k; begin
    rx = 0; repeat (CLKDIV) @(posedge clk);
    for (k = 0; k < 8; k = k + 1) begin rx = d[k]; repeat (CLKDIV) @(posedge clk); end
    rx = 1; repeat (CLKDIV) @(posedge clk);
  end endtask
  task waitn(input integer n); integer t; begin
    t = 0; while (rxn < n && t < 400000) begin @(posedge clk); t = t + 1; end
    if (rxn < n) begin $display("TIMEOUT waiting for %0d reply bytes (have %0d)", n, rxn); $finish; end
  end endtask
  reg [7:0] dbuf [0:15];
  task wr(input [7:0] a, input integer n); integer k; begin   // write n bytes of dbuf at a
    rxn = 0; sendb("W"); sendb(a); sendb(n[7:0]);
    for (k = 0; k < n; k = k + 1) sendb(dbuf[k]);
    waitn(1); if (rxb[0] != ".") begin $display("BAD ack %h", rxb[0]); $finish; end
  end endtask
  task rd(input [7:0] a, input integer n); begin rxn = 0; sendb("R"); sendb(a); sendb(n[7:0]); waitn(n); end endtask
  task putw(input [7:0] a, input [32:0] w); begin
    dbuf[0] = w[7:0]; dbuf[1] = w[15:8]; dbuf[2] = w[23:16]; dbuf[3] = w[31:24]; dbuf[4] = {7'd0, w[32]}; wr(a, 5); end endtask

  task dumpmap; begin
    $display("ABORT ptr=%0d hi=%0d", dut.loader.ptr, dut.loader.hi);
      $write("r0 %s%s%s%s%s%s%s%s%s%s%s%s\n", (dut.fabric.gr[0].gq[0].wc.u.lk ? "#" : "."), (dut.fabric.gr[0].gq[1].wc.u.lk ? "#" : "."), (dut.fabric.gr[0].gq[2].wc.u.lk ? "#" : "."), (dut.fabric.gr[0].gq[3].wc.u.lk ? "#" : "."), (dut.fabric.gr[0].gq[4].wc.u.lk ? "#" : "."), "B", (dut.fabric.gr[0].gq[6].wc.u.lk ? "#" : "."), (dut.fabric.gr[0].gq[7].wc.u.lk ? "#" : "."), (dut.fabric.gr[0].gq[8].wc.u.lk ? "#" : "."), (dut.fabric.gr[0].gq[9].wc.u.lk ? "#" : "."), (dut.fabric.gr[0].gq[10].wc.u.lk ? "#" : "."), (dut.fabric.gr[0].gq[11].wc.u.lk ? "#" : "."));
      $write("r1 %s%s%s%s%s%s%s%s%s%s%s%s\n", (dut.fabric.gr[1].gq[0].wc.u.lk ? "#" : "."), (dut.fabric.gr[1].gq[1].wc.u.lk ? "#" : "."), (dut.fabric.gr[1].gq[2].wc.u.lk ? "#" : "."), (dut.fabric.gr[1].gq[3].wc.u.lk ? "#" : "."), (dut.fabric.gr[1].gq[4].wc.u.lk ? "#" : "."), (dut.fabric.gr[1].gq[5].wc.u.lk ? "#" : "."), (dut.fabric.gr[1].gq[6].wc.u.lk ? "#" : "."), (dut.fabric.gr[1].gq[7].wc.u.lk ? "#" : "."), (dut.fabric.gr[1].gq[8].wc.u.lk ? "#" : "."), (dut.fabric.gr[1].gq[9].wc.u.lk ? "#" : "."), (dut.fabric.gr[1].gq[10].wc.u.lk ? "#" : "."), (dut.fabric.gr[1].gq[11].wc.u.lk ? "#" : "."));
      $write("r2 %s%s%s%s%s%s%s%s%s%s%s%s\n", (dut.fabric.gr[2].gq[0].wc.u.lk ? "#" : "."), (dut.fabric.gr[2].gq[1].wc.u.lk ? "#" : "."), (dut.fabric.gr[2].gq[2].wc.u.lk ? "#" : "."), (dut.fabric.gr[2].gq[3].wc.u.lk ? "#" : "."), (dut.fabric.gr[2].gq[4].wc.u.lk ? "#" : "."), (dut.fabric.gr[2].gq[5].wc.u.lk ? "#" : "."), (dut.fabric.gr[2].gq[6].wc.u.lk ? "#" : "."), (dut.fabric.gr[2].gq[7].wc.u.lk ? "#" : "."), (dut.fabric.gr[2].gq[8].wc.u.lk ? "#" : "."), (dut.fabric.gr[2].gq[9].wc.u.lk ? "#" : "."), (dut.fabric.gr[2].gq[10].wc.u.lk ? "#" : "."), (dut.fabric.gr[2].gq[11].wc.u.lk ? "#" : "."));
      $write("r3 %s%s%s%s%s%s%s%s%s%s%s%s\n", (dut.fabric.gr[3].gq[0].wc.u.lk ? "#" : "."), "S", (dut.fabric.gr[3].gq[2].wc.u.lk ? "#" : "."), (dut.fabric.gr[3].gq[3].wc.u.lk ? "#" : "."), (dut.fabric.gr[3].gq[4].wc.u.lk ? "#" : "."), "1", (dut.fabric.gr[3].gq[6].wc.u.lk ? "#" : "."), (dut.fabric.gr[3].gq[7].wc.u.lk ? "#" : "."), "2", (dut.fabric.gr[3].gq[9].wc.u.lk ? "#" : "."), (dut.fabric.gr[3].gq[10].wc.u.lk ? "#" : "."), (dut.fabric.gr[3].gq[11].wc.u.lk ? "#" : "."));
      $write("r4 %s%s%s%s%s%s%s%s%s%s%s%s\n", (dut.fabric.gr[4].gq[0].wc.u.lk ? "#" : "."), (dut.fabric.gr[4].gq[1].wc.u.lk ? "#" : "."), (dut.fabric.gr[4].gq[2].wc.u.lk ? "#" : "."), (dut.fabric.gr[4].gq[3].wc.u.lk ? "#" : "."), (dut.fabric.gr[4].gq[4].wc.u.lk ? "#" : "."), (dut.fabric.gr[4].gq[5].wc.u.lk ? "#" : "."), (dut.fabric.gr[4].gq[6].wc.u.lk ? "#" : "."), (dut.fabric.gr[4].gq[7].wc.u.lk ? "#" : "."), (dut.fabric.gr[4].gq[8].wc.u.lk ? "#" : "."), (dut.fabric.gr[4].gq[9].wc.u.lk ? "#" : "."), (dut.fabric.gr[4].gq[10].wc.u.lk ? "#" : "."), (dut.fabric.gr[4].gq[11].wc.u.lk ? "#" : "."));
      $write("r5 %s%s%s%s%s%s%s%s%s%s%s%s\n", (dut.fabric.gr[5].gq[0].wc.u.lk ? "#" : "."), (dut.fabric.gr[5].gq[1].wc.u.lk ? "#" : "."), (dut.fabric.gr[5].gq[2].wc.u.lk ? "#" : "."), (dut.fabric.gr[5].gq[3].wc.u.lk ? "#" : "."), (dut.fabric.gr[5].gq[4].wc.u.lk ? "#" : "."), (dut.fabric.gr[5].gq[5].wc.u.lk ? "#" : "."), (dut.fabric.gr[5].gq[6].wc.u.lk ? "#" : "."), (dut.fabric.gr[5].gq[7].wc.u.lk ? "#" : "."), (dut.fabric.gr[5].gq[8].wc.u.lk ? "#" : "."), (dut.fabric.gr[5].gq[9].wc.u.lk ? "#" : "."), (dut.fabric.gr[5].gq[10].wc.u.lk ? "#" : "."), (dut.fabric.gr[5].gq[11].wc.u.lk ? "#" : "."));
      $write("r6 %s%s%s%s%s%s%s%s%s%s%s%s\n", (dut.fabric.gr[6].gq[0].wc.u.lk ? "#" : "."), (dut.fabric.gr[6].gq[1].wc.u.lk ? "#" : "."), (dut.fabric.gr[6].gq[2].wc.u.lk ? "#" : "."), (dut.fabric.gr[6].gq[3].wc.u.lk ? "#" : "."), (dut.fabric.gr[6].gq[4].wc.u.lk ? "#" : "."), (dut.fabric.gr[6].gq[5].wc.u.lk ? "#" : "."), (dut.fabric.gr[6].gq[6].wc.u.lk ? "#" : "."), "A", (dut.fabric.gr[6].gq[8].wc.u.lk ? "#" : "."), (dut.fabric.gr[6].gq[9].wc.u.lk ? "#" : "."), "C", (dut.fabric.gr[6].gq[11].wc.u.lk ? "#" : "."));
      $write("r7 %s%s%s%s%s%s%s%s%s%s%s%s\n", (dut.fabric.gr[7].gq[0].wc.u.lk ? "#" : "."), (dut.fabric.gr[7].gq[1].wc.u.lk ? "#" : "."), (dut.fabric.gr[7].gq[2].wc.u.lk ? "#" : "."), (dut.fabric.gr[7].gq[3].wc.u.lk ? "#" : "."), (dut.fabric.gr[7].gq[4].wc.u.lk ? "#" : "."), (dut.fabric.gr[7].gq[5].wc.u.lk ? "#" : "."), (dut.fabric.gr[7].gq[6].wc.u.lk ? "#" : "."), (dut.fabric.gr[7].gq[7].wc.u.lk ? "#" : "."), (dut.fabric.gr[7].gq[8].wc.u.lk ? "#" : "."), (dut.fabric.gr[7].gq[9].wc.u.lk ? "#" : "."), (dut.fabric.gr[7].gq[10].wc.u.lk ? "#" : "."), (dut.fabric.gr[7].gq[11].wc.u.lk ? "#" : "."));
  end endtask
  reg seen = 0;
  always @(posedge clk) if (dut.loader.st == 8 && !seen) begin seen = 1; dumpmap; end
  integer run, errs = 0, seed = 11, nrun = 0, j;
  reg [32:0] a, bb, c, r1, ex, got; reg [1:0] mode; reg [2:0] ord [0:4]; reg [7:0] st; reg [15:0] ts, td;
  task one(input integer oi); begin
    a = {1'b0, $random(seed)}; bb = {1'b0, $random(seed)}; c = {1'b0, $random(seed)}; mode = run[1:0];
    case (oi)
      0: begin ord[0]=0; ord[1]=4; ord[2]=1; ord[3]=2; ord[4]=3;  end
      1: begin ord[0]=3; ord[1]=0; ord[2]=4; ord[3]=2; ord[4]=1;  end
      2: begin ord[0]=3; ord[1]=0; ord[2]=4; ord[3]=1; ord[4]=2;  end
      3: begin ord[0]=1; ord[1]=4; ord[2]=2; ord[3]=0; ord[4]=3;  end
      4: begin ord[0]=4; ord[1]=0; ord[2]=2; ord[3]=1; ord[4]=3;  end
      5: begin ord[0]=3; ord[1]=4; ord[2]=0; ord[3]=2; ord[4]=1;  end
      6: begin ord[0]=0; ord[1]=4; ord[2]=2; ord[3]=1; ord[4]=3;  end
      7: begin ord[0]=4; ord[1]=3; ord[2]=0; ord[3]=2; ord[4]=1;  end
      8: begin ord[0]=3; ord[1]=4; ord[2]=0; ord[3]=1; ord[4]=2;  end
      9: begin ord[0]=3; ord[1]=1; ord[2]=4; ord[3]=0; ord[4]=2;  end
      10: begin ord[0]=1; ord[1]=4; ord[2]=0; ord[3]=3; ord[4]=2;  end
      11: begin ord[0]=2; ord[1]=4; ord[2]=1; ord[3]=0; ord[4]=3;  end
      12: begin ord[0]=0; ord[1]=4; ord[2]=2; ord[3]=3; ord[4]=1;  end
      13: begin ord[0]=2; ord[1]=1; ord[2]=4; ord[3]=0; ord[4]=3;  end
      14: begin ord[0]=4; ord[1]=0; ord[2]=1; ord[3]=3; ord[4]=2;  end
      15: begin ord[0]=0; ord[1]=3; ord[2]=4; ord[3]=1; ord[4]=2;  end
      16: begin ord[0]=1; ord[1]=4; ord[2]=0; ord[3]=2; ord[4]=3;  end
      17: begin ord[0]=4; ord[1]=2; ord[2]=1; ord[3]=0; ord[4]=3;  end
      18: begin ord[0]=2; ord[1]=0; ord[2]=3; ord[3]=4; ord[4]=1;  end
      19: begin ord[0]=4; ord[1]=3; ord[2]=2; ord[3]=0; ord[4]=1;  end
      20: begin ord[0]=2; ord[1]=0; ord[2]=3; ord[3]=1; ord[4]=4;  end
      21: begin ord[0]=3; ord[1]=1; ord[2]=2; ord[3]=0; ord[4]=4;  end
      22: begin ord[0]=3; ord[1]=4; ord[2]=2; ord[3]=0; ord[4]=1;  end
      23: begin ord[0]=1; ord[1]=3; ord[2]=4; ord[3]=2; ord[4]=0;  end
      24: begin ord[0]=3; ord[1]=2; ord[2]=4; ord[3]=0; ord[4]=1;  end
      25: begin ord[0]=3; ord[1]=1; ord[2]=0; ord[3]=4; ord[4]=2;  end
      default: begin ord[0]=0; ord[1]=1; ord[2]=2; ord[3]=3; ord[4]=4; end
    endcase
    dbuf[0]=ord[0]; dbuf[1]=ord[1]; dbuf[2]=ord[2]; dbuf[3]=ord[3]; dbuf[4]=ord[4]; dbuf[5]=7; wr(8'h00, 6);
    dbuf[0] = mode[0] ? 8'h96 : 8'h3C; dbuf[1] = mode[0] ? 8'hE8 : 8'h00;
    dbuf[2] = mode[1] ? 8'h96 : 8'h3C; dbuf[3] = mode[1] ? 8'hE8 : 8'h00; wr(8'h10, 4);
    putw(8'h20, a); putw(8'h28, bb); putw(8'h30, c);
    rxn = 0; sendb("G"); waitn(2); st = rxb[1];
    if (rxb[0] != "G") begin $display("BAD G reply %h", rxb[0]); errs = errs + 1; end
    rd(8'h40, 5); got = {rxb[4][0], rxb[3], rxb[2], rxb[1], rxb[0]};
    rd(8'h4A, 4); ts = {rxb[1], rxb[0]}; td = {rxb[3], rxb[2]};
    r1 = mode[0] ? (a + bb) : (a ^ bb); ex = mode[1] ? (r1 + c) : (r1 ^ c);
    if (st[1:0] == 2'b11 && got == ex && !st[2]) $display("PASS order %0d ops %b status %b s%0d d%0d", oi, mode, st, ts, td);
    else begin $display("FAIL order %0d ops %b status %b got %h exp %h s%0d d%0d", oi, mode, st, got, ex, ts, td); errs = errs + 1; end
  end endtask
  initial begin
    repeat (400) @(posedge clk);
    rxn = 0; sendb("P"); waitn(1); $display("ping -> %c", rxb[0]);
    for (run = 0; run < 3; run = run + 1) begin seen = 0; one(run); end
    // invalid script entry (5): setup must fail and report it
    dbuf[0] = 0; dbuf[1] = 5; dbuf[2] = 7; wr(8'h00, 3); rxn = 0; sendb("G"); waitn(2);
    if (rxb[1][0] == 1'b0) $display("PASS invalid entry reported, status %b", rxb[1][2:0]);
    else begin $display("FAIL invalid entry accepted, status %b", rxb[1][2:0]); errs = errs + 1; end
    // a good run again afterwards
    run = 3; one(0);
    // RAM readback over the UART: 16 bytes in one command, then byte by byte
    for (j = 0; j < 16; j = j + 1) dbuf[j] = 8'hA0 + j * 7; wr(8'h60, 16); rd(8'h60, 16);
    for (j = 0; j < 16; j = j + 1) if (rxb[j] !== ((8'hA0 + j * 7) & 8'hFF)) begin $display("FAIL ram stream byte %0d: %h", j, rxb[j]); errs = errs + 1; end
    for (j = 0; j < 16; j = j + 1) begin rd(8'h60 + j, 1); if (rxb[0] !== ((8'hA0 + j * 7) & 8'hFF)) begin $display("FAIL ram single byte %0d: %h", j, rxb[0]); errs = errs + 1; end end
    $display("ram readback checked");
    $display("errors: %0d", errs); $finish;
  end
  initial begin #900000000; $display("TB TIMEOUT"); $finish; end
endmodule
