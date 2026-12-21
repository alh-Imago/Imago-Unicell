#!/usr/bin/env python3
"""make_fused_top_v3.py (ledger #2156): make_fused_top_v2.py (left as is) with the adapter v3. Was make_fused_top_v2.py (ledger #2149): make_fused_top_v1.py (left as is) with the STREAM adapter wf_sc_adapter_v3 (LEN_A, OUTMAX instead of OUTW). Was make_fused_top_v1.py (ledger #2146): makes sc_top_k7_fused_v4.v from the PROVEN top sc_top_k7_v23.v (the one the ht2s8u32n2i1024 build uses; the base is left as proven): the wirefab adapter wf_sc_adapter_v3 is added as
one more far-RAM requester (index NB, lowest priority) and its start is ORed into block 0's hs_start / hs_addr; the wirefab data in / data out bit ports are top-level ports. (sc_top_k7_fused_v1.v is the same change on v25.)
usage: python3 make_fused_top_v1.py [base=sc_top_k7_v23] [out=sc_top_k7_fused_v4]"""
import sys
base = sys.argv[1] if len(sys.argv) > 1 else 'sc_top_k7_v23'; out = sys.argv[2] if len(sys.argv) > 2 else 'sc_top_k7_fused_v4'
s = open(base + '.v').read()
def rep(a, b):
    global s
    assert s.count(a) == 1, (a, s.count(a)); s = s.replace(a, b)
rep("module %s #(" % base, "// %s.v (ledger #2146), made by make_fused_top_v1.py from %s (left as proven): %s plus the wirefab ADAPTER (wf_sc_adapter_v3): one more far-RAM requester (lowest priority, index NB) that can start block 0's batch sequencer\n// (ORed with the host's start); the wirefab DATA IN / DATA OUT bit ports are top-level ports.\nmodule %s #(" % (out, base, base, out))
rep("    parameter NB = 2,", "    parameter [20:0] IN_BASE = 21'h000100, parameter [20:0] OUT_BASE = 21'h000200, parameter [20:0] SCRIPT_A = 21'h000000, parameter [20:0] LEN_A = 21'h000000, parameter OUTMAX = 32,\n    parameter NB = 2,")
rep("    output wire [2:0] led\n);", "    output wire [2:0] led,\n    input wire in_vld, input wire in_bit, input wire in_tail, output wire in_ready,\n    input wire out_rewind, input wire out_adv, output wire out_bit, output wire out_tail,\n    output wire ad_busy, output wire ad_res_ready, output wire [3:0] ad_err, output wire [15:0] ad_in_words\n);")
rep("    wire [NB*21-1:0] a_req_a; wire [NB*32-1:0] a_req_wd;", "    wire [NB*21-1:0] a_req_a; wire [NB*32-1:0] a_req_wd;\n    wire ad_start; wire [20:0] ad_a; wire ad_f_v, ad_f_we; wire [20:0] ad_f_a; wire [31:0] ad_f_wd; wire ad_rdy, ad_ack;\n    wire [NB:0] r_req_v = {ad_f_v, a_req_v};\n    wire [NB:0] r_req_we = {ad_f_we, a_req_we};\n    wire [NB:0] r_req_rdy, r_ack_v;\n    wire [(NB+1)*21-1:0] r_req_a = {ad_f_a, a_req_a}; wire [(NB+1)*32-1:0] r_req_wd = {ad_f_wd, a_req_wd};\n    assign a_req_rdy = r_req_rdy[NB-1:0]; assign a_ack_v = r_ack_v[NB-1:0]; assign ad_rdy = r_req_rdy[NB]; assign ad_ack = r_ack_v[NB];")
rep(".hs_start(l_s_start),", ".hs_start(l_s_start | (gi == 0 && ad_start)),")
rep(".hs_addr(l_s_addr),", ".hs_addr((gi == 0 && ad_start) ? ad_a : l_s_addr),")
rep("far_arb #(.NB(NB)) arb (.clk(clk), .rst(!por_done), .req_v(a_req_v), .req_we(a_req_we), .req_a(a_req_a), .req_wd(a_req_wd),\n        .req_rdy(a_req_rdy), .ack_v(a_ack_v),", "far_arb #(.NB(NB+1)) arb (.clk(clk), .rst(!por_done), .req_v(r_req_v), .req_we(r_req_we), .req_a(r_req_a), .req_wd(r_req_wd),\n        .req_rdy(r_req_rdy), .ack_v(r_ack_v),")
rep("    reg [25:0] hb = 0;", """    wf_sc_adapter_v3 #(.IN_BASE(IN_BASE), .LEN_A(LEN_A), .OUT_BASE(OUT_BASE), .SCRIPT_A(SCRIPT_A), .OUTMAX(OUTMAX)) adp (.clk(clk), .rst(!por_done),
        .in_vld(in_vld), .in_bit(in_bit), .in_tail(in_tail), .in_ready(in_ready), .out_rewind(out_rewind), .out_adv(out_adv), .out_bit(out_bit), .out_tail(out_tail),
        .f_v(ad_f_v), .f_we(ad_f_we), .f_a(ad_f_a), .f_wd(ad_f_wd), .f_rdy(ad_rdy), .f_ack(ad_ack), .f_ack_d(arb_ack_d),
        .bs_start(ad_start), .bs_a(ad_a), .bs_busy(a_s_busy[0]), .bs_done(a_s_done[0]), .bs_err(a_s_err[3:0]),
        .busy(ad_busy), .res_ready(ad_res_ready), .err_code(ad_err), .in_words(ad_in_words));
    reg [25:0] hb = 0;""")
open(out + '.v', 'w').write(s)
print('wrote', out + '.v')
