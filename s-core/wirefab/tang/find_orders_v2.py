#!/usr/bin/env python3
"""find_orders_v2.py - find_orders_v1 for any placement: runs the 120 header orders through the RTL simulation of wf_top_bram_v3.
Usage: python3 find_orders_v2.py --layout 0|1            (the two built-in layouts)
       python3 find_orders_v2.py --pos A=4,4 B=5,5 C=7,3 F1=6,3 F2=8,1 S=9,0 --name best1     (any placement, LAYOUT 2)
Writes orders/good_<name>.txt (or good_layout<L>.txt) and prints the count; needs iverilog."""
import argparse, itertools, os, re, subprocess, sys, tempfile
here = os.path.dirname(os.path.abspath(__file__)); rtl = os.path.join(here, "..", "rtl")
ap = argparse.ArgumentParser(); ap.add_argument("--layout", type=int); ap.add_argument("--pos", nargs="*"); ap.add_argument("--name"); x = ap.parse_args()
P = ""; ps = []
if x.pos:
    d = {s.split("=")[0]: s.split("=")[1] for s in x.pos}; lay = 2; name = x.name or "custom"
    ps = ["-P", "tb.LAYOUT=2"] + sum((["-P", "tb.P%s%s=%s" % (k, ax, v.split(",")[i])] for k in ("A", "B", "C", "F1", "F2", "S") for i, ax in enumerate("QR") for v in [d[k]]), [])
else: lay = x.layout; name = "layout%d" % lay; ps = ["-P", "tb.LAYOUT=%d" % lay]
perms = ["".join(p) for p in itertools.permutations("01234")]
s = open(os.path.join(here, "tb_top_bram_v2.v")).read()
s = s.replace("parameter CLKDIV = 8, LAYOUT = 0;", "parameter CLKDIV = 8, LAYOUT = 0, PAQ = 1, PAR = 2, PBQ = 1, PBR = 5, PCQ = 5, PCR = 6, PF1Q = 4, PF1R = 3, PF2Q = 7, PF2R = 3, PSQ = 10, PSR = 3;")
s = s.replace("wf_top_bram_v2 #(.CLKDIV(CLKDIV), .LAYOUT(LAYOUT))", "wf_top_bram_v3 #(.CLKDIV(CLKDIV), .LAYOUT(LAYOUT), .PAQ(PAQ), .PAR(PAR), .PBQ(PBQ), .PBR(PBR), .PCQ(PCQ), .PCR(PCR), .PF1Q(PF1Q), .PF1R(PF1R), .PF2Q(PF2Q), .PF2R(PF2R), .PSQ(PSQ), .PSR(PSR))")
assert "wf_top_bram_v3" in s and "PSQ" in s
tbl = "    case (oi)\n" + "".join("      %d: begin %s end\n" % (i, "".join("ord[%d]=%s; " % (k, c) for k, c in enumerate(o))) for i, o in enumerate(perms)) + "      default: begin ord[0]=0; ord[1]=1; ord[2]=2; ord[3]=3; ord[4]=4; end\n    endcase"
a = s.index("    case (oi)"); b = s.index("endcase", a) + len("endcase"); s = s[:a] + tbl + s[b:]
s = s.replace("for (run = 0; run < 8; run = run + 1) one(run % 4);", "for (run = 0; run < 120; run = run + 1) one(run);")
a = s.index("    // invalid script entry"); b = s.index('    $display("errors'); s = s[:a] + s[b:]
s = s.replace("#900000000", "#9000000000")
with tempfile.TemporaryDirectory() as dd:
    open(os.path.join(dd, "tb.v"), "w").write(s)
    srcs = [os.path.join(here, f) for f in ("wf_top_bram_v3.v", "wf_fabric_v4.v", "wf_loader_v4.v", "wf_uart_rx.v", "wf_uart_tx.v")] + [os.path.join(rtl, f) for f in ("wf_cell_v3.v", "wf_func_v3.v", "wf_nodes_v2.v")]
    subprocess.check_call(["iverilog", "-g2012", "-I", rtl, "-I", here, "-o", os.path.join(dd, "sim")] + ps + [os.path.join(dd, "tb.v")] + srcs)
    out = subprocess.run(["vvp", os.path.join(dd, "sim")], capture_output=True, text=True).stdout
ok = []; n = 0
for l in out.splitlines():
    m = re.match(r"(PASS|FAIL) order (\d+) ", l)
    if m:
        n += 1
        if m[1] == "PASS": ok.append(perms[int(m[2])])
if n != 120: sys.exit("expected 120 results, got %d:\n%s" % (n, out[-600:]))
os.makedirs(os.path.join(here, "orders"), exist_ok=True)
open(os.path.join(here, "orders", "good_%s.txt" % name), "w").write("\n".join(sorted(ok)) + "\n")
print("%s: %d of 120 orders pass in the RTL simulation -> orders/good_%s.txt" % (name, len(ok), name))
