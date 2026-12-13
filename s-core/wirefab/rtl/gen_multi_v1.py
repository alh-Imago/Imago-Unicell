#!/usr/bin/env python3
"""gen_multi_v1.py (ledger #1979): CROWDED test of the two-layer cell in RTL. Generates tb_multi.v: a W x H grid of wf_mut2_v6 cells (every cell core 1 | source | sink, one role at a time), P programs each A,B -> F -> S (3 headers: A->F.a, B->F.b, F->S, one header at a time, as tb_mut2_split_v2), random non-overlapping node cells (seeded), loaded in order until the first program that does not lock; then every loaded program streams AT THE SAME TIME (33-bit words, add or xor, optional back-pressure) and every sink word and the leak flags are checked. Prints 'RESULT multi ... loaded=L'. The same placements go to the model (multi_model_v1.py). Usage: gen_multi_v1.py W H P SEED MODE STALL > tb_multi.v ; placements printed to stderr as 'P a b f s' lines."""
import sys, random
W, H, P, SEED, MODE, STALL = [int(x) for x in sys.argv[1:7]]
KIND = sys.argv[7] if len(sys.argv) > 7 else 'two'          # 'two' = wf_mut2_v6 (two layers), 'one' = wf_mut_v2 (one plane, same pins)
rnd = random.Random(SEED); NC = W * H; N = 33
free = list(range(NC)); rnd.shuffle(free); progs = []
for p in range(P):
    if len(free) < 4: break
    progs.append([free.pop() for _ in range(4)])           # A, B, F, S cell numbers
P = len(progs)
for p, (a, b, f, s) in enumerate(progs): sys.stderr.write("PROG %d %d %d %d %d\n" % (p, a, b, f, s))
V = []
V.append('`include "wf_ports12_v1.vh"')
V.append("""module tb;
  parameter W = %d, H = %d, N = %d, P = %d, MODE = %d, STALL = %d, DBG = 0;
  localparam NC = W * H;
  reg clk = 0, rst = 1; always #5 clk = ~clk;
  reg [NC-1:0] go_s = 0, ab_s = 0, arm_a = 0, arm_b = 0, arm_k = 0, go_c = 0, ab_c = 0, start_en = 0;
  reg start = 0, cfg_we = 0, halt = 0, clr_all = 0; reg [7:0] cfg_tto, cfg_ttn;
  wire [6*NC-1:0] usedw;
  wire [NC-1:0] lkA, lkB, ga, gb, ckl, cfl, kh, kd, sd, lks, fls, sadv, kv, kb, kt, leak;
  reg tog = 0; always @(posedge clk) tog <= ~tog; wire kready = STALL ? tog : 1'b1;
  reg [N-1:0] wd [0:NC-1]; reg [15:0] ix [0:NC-1]; reg [N-1:0] ws [0:NC-1]; reg [15:0] cs [0:NC-1];
  genvar q, r, f;""" % (W, H, N, P, MODE, STALL))
V.append("""  generate
  for (r = 0; r < H; r = r + 1) begin: gr
    for (q = 0; q < W; q = q + 1) begin: gq
      localparam C = r * W + q;
      wire [11:0] o_wv, o_bt, o_dv, o_dd, o_dt, o_rdy;
      wire [11:0] i_wv, i_bt, i_dv, i_dd, i_dt, i_rdy;
      for (f = 0; f < 12; f = f + 1) begin: gf
        localparam integer ff = f % 6, bb = f / 6;
        localparam integer DQ = (ff==0) ? 1 : (ff==1) ? 1 : (ff==2) ? 0 : (ff==3) ? -1 : (ff==4) ? -1 : 0;
        localparam integer DR = (ff==0) ? 0 : (ff==1) ? -1 : (ff==2) ? -1 : (ff==3) ? 0 : (ff==4) ? 1 : 1;
        localparam integer NQ = q + DQ, NR = r + DR, OF = (ff + 3) % 6 + 6 * bb;
        if (NQ >= 0 && NQ < W && NR >= 0 && NR < H) begin: nb
          assign i_wv[f]  = gr[NR].gq[NQ].o_wv[OF];   assign i_bt[f]  = gr[NR].gq[NQ].o_bt[OF];
          assign i_dv[f]  = gr[NR].gq[NQ].o_dv[OF];   assign i_dd[f]  = gr[NR].gq[NQ].o_dd[OF];
          assign i_dt[f]  = gr[NR].gq[NQ].o_dt[OF];   assign i_rdy[f] = gr[NR].gq[NQ].o_rdy[OF];
        end else begin: nn
          assign i_wv[f] = 1'b0; assign i_bt[f] = 1'b0; assign i_dv[f] = 1'b0;
          assign i_dd[f] = 1'b0; assign i_dt[f] = 1'b0; assign i_rdy[f] = 1'b0;
        end
      end
      wf_mut2_v6 #(.C1(1), .C2(0), .IO(1)) u (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all),
         .wv_i(i_wv), .bt_i(i_bt), .dv_i(i_dv), .dd_i(i_dd), .dt_i(i_dt), .rdy_i(i_rdy),
         .wv_o(o_wv), .bt_o(o_bt), .dv_o(o_dv), .dd_o(o_dd), .dt_o(o_dt), .rdy_o(o_rdy),
         .go_c2(1'b0), .abort_c2(1'b0), .arm_a2(1'b0), .arm_b2(1'b0), .cfg_we2(1'b0), .cfg_tto2(8'h00), .cfg_ttn2(8'h00), .got_a2(), .got_b2(), .c2_locked(), .c2_failed(),
         .go_c(go_c[C]), .abort_c(ab_c[C]), .arm_a(arm_a[C]), .arm_b(arm_b[C]), .cfg_we(cfg_we), .cfg_tto(cfg_tto), .cfg_ttn(cfg_ttn),
         .got_a(ga[C]), .got_b(gb[C]), .c_locked(ckl[C]), .c_failed(cfl[C]),
         .go_s(go_s[C]), .start(start & start_en[C]), .abort_s(ab_s[C]),
         .s_bit(ix[C] < N ? wd[C][ix[C]] : 1'b0), .s_tail(ix[C] == N-1), .s_adv(sadv[C]),
         .s_locked(lks[C]), .s_failed(fls[C]), .s_done(sd[C]), .arm_k(arm_k[C]), .k_hdr(kh[C]), .k_ready(kready), .k_vld(kv[C]), .k_bit(kb[C]), .k_tail(kt[C]), .k_done(kd[C]), .leak(leak[C]));
      assign lkA[C] = u.gv.PA.lk; assign lkB[C] = u.gv.PB.lk; assign usedw[6*C +: 6] = u.usedn1;
      always @(posedge clk) begin
        if (go_s[C]) ix[C] <= 0; else if (sadv[C]) ix[C] <= ix[C] + 1;
        if (rst) cs[C] <= 0; else if (kv[C]) begin ws[C][cs[C]] <= kb[C]; cs[C] <= cs[C] + 1; end
      end
    end
  end
  endgenerate
""")
tab = "".join("  initial begin pa[%d] = %d; pb[%d] = %d; pf[%d] = %d; ps[%d] = %d; end\n" % (p, a, p, b, p, f, p, s) for p, (a, b, f, s) in enumerate(progs))
V.append("""  integer pa [0:P-1], pb [0:P-1], pf [0:P-1], ps [0:P-1];
""" + tab + """  integer dq, dr, dc;
  task dump;
    begin
      for (dr = 0; dr < H; dr = dr + 1) begin
        $write("  r%0d ", dr);
        for (dq = 0; dq < W; dq = dq + 1) begin dc = dr * W + dq;
          $write("%s%s ", lkA[dc] ? "A" : ".", lkB[dc] ? "B" : "."); end
        $write("\\n");
      end
    end
  endtask
  localparam LIM = 200;
  integer cyc = 0, n, h_ok, p, errs, loaded, i, nbad, seed_a;
  always @(posedge clk) cyc <= cyc + 1;
  reg [N-1:0] expect_w;
  task header(input integer pn, input integer sel);
    reg got, lkd; integer ac, bc, fc, sc;
    begin
      ac = pa[pn]; bc = pb[pn]; fc = pf[pn]; sc = ps[pn]; h_ok = 0;
      if (sel == 0) arm_a[fc] = 1; else if (sel == 1) arm_b[fc] = 1; else arm_k[sc] = 1;
      @(posedge clk); #1;
      if (sel == 0) go_s[ac] = 1; else if (sel == 1) go_s[bc] = 1; else go_c[fc] = 1;
      @(posedge clk); #1; go_s = 0; go_c = 0;
      n = 0; got = 0;
      while (!got && n < LIM) begin @(posedge clk); #1 n = n + 1; got = (sel == 0) ? ga[fc] : (sel == 1) ? gb[fc] : kh[sc]; end
      halt = 1;
      n = 0; lkd = 0;
      while (!lkd && n < LIM) begin @(posedge clk); #1 n = n + 1; lkd = (sel == 0) ? lks[ac] : (sel == 1) ? lks[bc] : ckl[fc]; end
      if (!lkd) begin
        if (sel == 0) ab_s[ac] = 1; else if (sel == 1) ab_s[bc] = 1; else ab_c[fc] = 1;
        @(posedge clk); #1 ab_s = 0; ab_c = 0;
      end
      h_ok = lkd; if (DBG) begin $display("prog %0d hdr %0d: answered=%0d locked=%0d", pn, sel, got, lkd); if (!lkd) begin dump; $display("USEDALL %b", usedw); $display("USED src=%b dst=%b", usedw[6*((sel==2) ? fc : (sel==0) ? ac : bc) +: 6], usedw[6*((sel==2) ? sc : fc) +: 6]); end end
      @(posedge clk); #1 clr_all = 1;
      @(posedge clk); #1 clr_all = 0; halt = 0;
      arm_a[fc] = 0; arm_b[fc] = 0; arm_k[sc] = 0;
      repeat (2) @(posedge clk);
    end
  endtask
  initial begin
    for (i = 0; i < NC; i = i + 1) begin ix[i] = 0; cs[i] = 0; ws[i] = 0; wd[i] = 0; end
    seed_a = 12345;
    for (i = 0; i < P; i = i + 1) begin
      wd[pa[i]] = {$random(seed_a), $random(seed_a)}; wd[pb[i]] = {$random(seed_a), $random(seed_a)};
      wd[pa[i]][N-1] = 1'b0; wd[pb[i]][N-1] = 1'b0;
    end
    cfg_tto = (MODE == 0) ? 8'h3C : 8'h96; cfg_ttn = (MODE == 0) ? 8'h00 : 8'hE8;
    repeat (4) @(posedge clk); #1 rst = 0;
    #1 cfg_we = 1; @(posedge clk); #1 cfg_we = 0;
    loaded = 0; errs = 0;
    for (p = 0; p < P && errs == 0; p = p + 1) begin
      header(p, 0); if (!h_ok) errs = 1;
      if (!errs) begin header(p, 1); if (!h_ok) errs = 2; end
      if (!errs) begin header(p, 2); if (!h_ok) errs = 3; end
      if (!errs) begin loaded = loaded + 1; start_en[pa[p]] = 1; start_en[pb[p]] = 1; end
    end
    #1 start = 1; @(posedge clk); #1 start = 0;
    n = 0; while (n < 3000) begin @(posedge clk); n = n + 1; end
    nbad = 0;
    for (p = 0; p < loaded; p = p + 1) begin
      expect_w = (MODE == 0) ? (wd[pa[p]] ^ wd[pb[p]]) : (wd[pa[p]] + wd[pb[p]]);
      if (!kd[ps[p]] || ws[ps[p]] !== expect_w) nbad = nbad + 1;
    end
    $display("RESULT multi W=%0d H=%0d P=%0d mode=%0d stall=%0d : loaded=%0d first_fail_header=%0d bad_streams=%0d leaked_cells=%0d", W, H, P, MODE, STALL, loaded, errs, nbad, $countones(leak));
    $finish;
  end
  initial begin #20000000; $display("RESULT multi TIMEOUT"); $finish; end
endmodule
""")
t = "\n".join(V)
if KIND == 'one':
    t = t.replace("wire [11:0]", "wire [5:0]").replace("f < 12", "f < 6")
    t = t.replace("wf_mut2_v6 #(.C1(1), .C2(0), .IO(1)) u", "wf_mut_v2 u")
    t = t.replace(".go_c2(1'b0), .abort_c2(1'b0), .arm_a2(1'b0), .arm_b2(1'b0), .cfg_we2(1'b0), .cfg_tto2(8'h00), .cfg_ttn2(8'h00), .got_a2(), .got_b2(), .c2_locked(), .c2_failed(),", "")
    t = t.replace("assign lkA[C] = u.gv.PA.lk; assign lkB[C] = u.gv.PB.lk; assign usedw[6*C +: 6] = u.usedn1;", "assign lkA[C] = 1'b0; assign lkB[C] = 1'b0; assign usedw[6*C +: 6] = 6'd0;")
print(t)
