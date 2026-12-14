// tb_hdr_eng_v1.v (ledger #1993): the header engine against a copy of the generated loader's header sequence (tang/wfmult8/board_top_wfmult8.v, states H_ARM..H_P2, copied as it is), clock for clock.
// The script sits in the real RAM (wf_ram_v1, both IMPLs), written through the host port. The "cells" are two delay models: `got` rises DG[k] clocks after the go clock of header k, `lk` rises DL[k]
// clocks after the lock wait starts; values past 199 time out. All outputs (arm, go, ab, halt, clr_all, the cell selects, done, hok, fail index, header count) are compared every clock. Many scripts, random.
`timescale 1ns / 1ps
module tb;
  parameter IMPL = 0, NRUN = 300;
  reg clk = 0; always #5 clk = ~clk; reg rst = 1;
  // ---- RAM and engine
  reg [7:0] h_addr = 0; reg h_we = 0; reg [31:0] h_wd = 0;
  wire own_eng; wire [7:0] e_addr; wire e_re; wire [31:0] rdata; wire rv_h, rv_e;
  wf_ram_v1 #(.IMPL(IMPL)) ram (.clk(clk), .own_eng(own_eng), .h_addr(h_addr), .h_we(h_we), .h_wd(h_wd), .h_re(1'b0), .e_addr(e_addr), .e_we(1'b0), .e_wd(32'd0), .e_re(e_re), .rdata(rdata), .rv_h(rv_h), .rv_e(rv_e));
  reg start = 0; reg [7:0] base = 0; reg got, lk;
  wire [7:0] dst_cell, src_cell; wire [2:0] dst_port; wire [1:0] src_role; wire id_mode, arm, go, ab, halt, clr_all, busy, done, hok; wire [7:0] hdr_idx, fail_idx;
  wf_hdr_eng_v1 #(.TMO(199)) eng (.clk(clk), .rst(rst), .start(start), .base(base), .own_eng(own_eng), .e_addr(e_addr), .e_re(e_re), .rdata(rdata), .rv_e(rv_e), .got(got), .lk(lk),
    .dst_cell(dst_cell), .dst_port(dst_port), .src_cell(src_cell), .src_role(src_role), .id_mode(id_mode), .arm(arm), .go(go), .ab(ab), .halt(halt), .clr_all(clr_all), .busy(busy), .done(done), .hok(hok), .hdr_idx(hdr_idx), .fail_idx(fail_idx));
  // ---- reference: the old loader's header machine, copied (names kept; hs is the header number)
  localparam [4:0] R_IDLE = 5'd0, H_ARM = 5'd6, H_GO = 5'd7, H_G0 = 5'd8, H_WAIT = 5'd9, H_LK = 5'd10, H_AB = 5'd11, H_CLR = 5'd12, H_P1 = 5'd13, H_P2 = 5'd14, R_START = 5'd15;
  reg [4:0] rs = R_IDLE; reg [7:0] hs = 0, cnt = 0; reg hok_all = 1; reg [7:0] NH = 1; reg run_ref = 0;
  reg [7:0] first_fail; reg any_fail;
  reg [15:0] DG [0:63]; reg [15:0] DL [0:63];
  reg [15:0] tg = 0, tl = 0;
  wire got_sel = (tg >= DG[hs]) && (rs >= H_GO); wire lk_sel = (tl >= DL[hs]) && (rs == H_LK);
  wire in_arm = (rs >= H_ARM) && (rs <= H_CLR);
  wire wait_exit = (rs == H_WAIT) && (got_sel || cnt == 8'd199);
  wire ab_now = (rs == H_LK) && (cnt == 8'd199) && !lk_sel;
  wire r_halt = wait_exit || (rs == H_LK) || (rs == H_AB) || (rs == H_CLR);
  wire r_clr = (rs == H_CLR);
  always @(posedge clk) begin
    if (rs == H_ARM) tg <= 0; else tg <= tg + 1;
    if (rs != H_LK) tl <= 0; else tl <= tl + 1;
    case (rs)
      R_IDLE: if (run_ref) begin rs <= H_ARM; hok_all <= 1; hs <= 0; any_fail <= 0; first_fail <= 0; end
      H_ARM: rs <= H_GO;
      H_GO: begin rs <= H_G0; cnt <= 0; end
      H_G0: begin rs <= H_WAIT; cnt <= 0; end
      H_WAIT: begin if (got_sel || cnt == 8'd199) begin cnt <= 0; rs <= H_LK; end else cnt <= cnt + 1; end
      H_LK: begin if (lk_sel) rs <= H_CLR; else if (cnt == 8'd199) begin if (!any_fail) first_fail <= hs; any_fail <= 1; hok_all <= 1'b0; rs <= H_AB; end else cnt <= cnt + 1; end
      H_AB: rs <= H_CLR;
      H_CLR: rs <= H_P1;
      H_P1: rs <= H_P2;
      H_P2: begin if (hs == NH - 1) rs <= R_START; else begin hs <= hs + 1; rs <= H_ARM; end end
      R_START: rs <= R_IDLE;
    endcase
  end
  // engine inputs come from the reference's state (same function of time as the delay models above)
  always @* begin got = got_sel; lk = lk_sel; end
  // ---- compare
  integer errs = 0, cmp = 0, run, k, i, nh, dl, tot_hdr = 0, tot_fail = 0, tot_clk = 0; reg [31:0] e [0:63]; reg [31:0] rnd = 32'h1234567;
  function [31:0] nx(input [31:0] v); reg [31:0] x; begin x = v; x = x ^ (x << 13); x = x ^ (x >> 17); x = x ^ (x << 5); nx = x; end endfunction
  reg started = 0;
  wire e_is_done = done; wire r_is_start = (rs == R_START);
  always @(negedge clk) if (!rst && (started || busy || rs != R_IDLE)) begin
    cmp = cmp + 1;
    if (arm !== in_arm || go !== (rs == H_GO) || ab !== ab_now || halt !== r_halt || clr_all !== r_clr) begin errs = errs + 1; if (errs < 10) $display("MISMATCH t=%0t run %0d hs %0d rs %0d eng st %0d: arm %b/%b go %b/%b ab %b/%b halt %b/%b clr %b/%b", $time, run, hs, rs, eng.st, arm, in_arm, go, rs == H_GO, ab, ab_now, halt, r_halt, clr_all, r_clr); end
    if (in_arm && (dst_cell !== hs || src_cell !== (8'd255 - hs) || src_role !== (hs % 3) || dst_port !== (hs % 5) || id_mode !== 1'b0)) begin errs = errs + 1; if (errs < 10) $display("MISMATCH selects run %0d hs %0d: dst %0d src %0d role %0d port %0d", run, hs, dst_cell, src_cell, src_role, dst_port); end
    if (done !== r_is_start) begin errs = errs + 1; if (errs < 10) $display("MISMATCH done %b vs R_START %b (run %0d)", done, r_is_start, run); end
    if (r_is_start && (hok !== hok_all || (!hok_all && fail_idx !== first_fail) || hdr_idx !== NH)) begin errs = errs + 1; if (errs < 10) $display("MISMATCH result run %0d: hok %b/%b fail %0d/%0d n %0d/%0d", run, hok, hok_all, fail_idx, first_fail, hdr_idx, NH); end
  end
  task wr(input [7:0] a, input [31:0] d); begin @(posedge clk); h_addr <= a; h_wd <= d; h_we <= 1; @(posedge clk); h_we <= 0; end endtask
  initial begin
    repeat (4) @(posedge clk); rst <= 0; repeat (3) @(posedge clk);
    for (run = 0; run < NRUN; run = run + 1) begin
      rnd = nx(rnd); nh = 1 + (rnd[7:0] % 40); if (run < 3) nh = (run == 0) ? 1 : (run == 1) ? 2 : 64;
      rnd = nx(rnd); base = (run % 3 == 0) ? 8'd0 : rnd[7:0] % (8'd192 - 0);
      NH = nh;
      for (k = 0; k < nh; k = k + 1) begin
        rnd = nx(rnd);
        case (rnd[3:0]) 0: DG[k] = 0; 1: DG[k] = 1; 2: DG[k] = 2; 3: DG[k] = 3; 4: DG[k] = 5; 5: DG[k] = 40; 6: DG[k] = 198; 7: DG[k] = 199; 8: DG[k] = 200; 9: DG[k] = 260; default: DG[k] = rnd[15:8] % 30; endcase
        rnd = nx(rnd);
        case (rnd[3:0]) 0: DL[k] = 0; 1: DL[k] = 1; 2: DL[k] = 2; 3: DL[k] = 60; 4: DL[k] = 198; 5: DL[k] = 199; 6: DL[k] = 200; 7: DL[k] = 300; default: DL[k] = rnd[15:8] % 20; endcase
        e[k] = 32'd0; e[k][7:0] = k; e[k][15:8] = 255 - k;
        e[k][20:18] = k % 5; e[k][17:16] = k % 3; e[k][31] = (k == nh - 1);
        wr(base + k, e[k]);
      end
      @(posedge clk); started <= 1; start <= 1; run_ref <= 0; @(posedge clk); start <= 0; @(posedge clk); run_ref <= 1; @(posedge clk); run_ref <= 0;   // engine two clocks ahead: its fetch takes 2
      dl = 0; while (!done && dl < 200000) begin @(posedge clk); dl = dl + 1; end
      tot_clk = tot_clk + dl; tot_hdr = tot_hdr + nh; if (!hok) tot_fail = tot_fail + 1;
      repeat (4) @(posedge clk); started <= 0;
      if (dl >= 200000) begin errs = errs + 1; $display("TIMEOUT run %0d", run); end
    end
    $display("RESULT tb_hdr_eng impl %0d : %s  runs %0d headers %0d (runs with a failed header %0d) clocks compared %0d errors %0d", IMPL, errs == 0 ? "PASS" : "FAIL", NRUN, tot_hdr, tot_fail, cmp, errs); $finish;
  end
  initial begin #(64'd900000000); $display("RESULT tb_hdr_eng TIMEOUT"); $finish; end
endmodule
