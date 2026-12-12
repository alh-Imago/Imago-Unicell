#!/usr/bin/env python3
"""find_orders_v1.py - the pre-loader's first step: which header orders (of the 120) set up and run correctly for a layout?

Runs every order through the RTL simulation of wf_top_bram_v2 (iverilog, driven over the UART like the host tool)
and writes the passing orders to orders/good_layout<L>.txt, one per line (digits = header indices in launch order).
Usage: python3 find_orders_v1.py [--layout 0|1] [--tb tb_top_bram_v2.v]     (needs iverilog; about a minute per layout)
Why: header paths cannot cross, so a bad order can wall a target off (ledger #1943). The result is exact for the RTL
as simulated, and agreed with every order seen on the card (ledger #1944)."""
import argparse, itertools, os, re, subprocess, sys, tempfile
here = os.path.dirname(os.path.abspath(__file__)); rtl = os.path.join(here, "..", "rtl")
ap = argparse.ArgumentParser(); ap.add_argument("--layout", type=int, default=1); ap.add_argument("--tb", default=os.path.join(here, "tb_top_bram_v2.v"))
x = ap.parse_args()
perms = ["".join(p) for p in itertools.permutations("01234")]
s = open(x.tb).read()
tbl = "    case (oi)\n" + "".join("      %d: begin %s end\n" % (i, "".join("ord[%d]=%s; " % (k, c) for k, c in enumerate(o))) for i, o in enumerate(perms)) + "      default: begin ord[0]=0; ord[1]=1; ord[2]=2; ord[3]=3; ord[4]=4; end\n    endcase"
a = s.index("    case (oi)"); b = s.index("endcase", a) + len("endcase"); s = s[:a] + tbl + s[b:]
s = s.replace("for (run = 0; run < 8; run = run + 1) one(run % 4);", "for (run = 0; run < 120; run = run + 1) one(run);")
a = s.index("    // invalid script entry"); b = s.index('    $display("errors'); s = s[:a] + s[b:]
s = s.replace("#900000000", "#9000000000")
with tempfile.TemporaryDirectory() as d:
    open(os.path.join(d, "tb.v"), "w").write(s)
    srcs = [os.path.join(here, f) for f in ("wf_top_bram_v2.v", "wf_fabric_v4.v", "wf_loader_v4.v", "wf_uart_rx.v", "wf_uart_tx.v")] + [os.path.join(rtl, f) for f in ("wf_cell_v3.v", "wf_func_v3.v", "wf_nodes_v2.v")]
    subprocess.check_call(["iverilog", "-g2012", "-I", rtl, "-I", here, "-o", os.path.join(d, "sim"), "-P", "tb.LAYOUT=%d" % x.layout, os.path.join(d, "tb.v")] + srcs)
    out = subprocess.run(["vvp", os.path.join(d, "sim")], capture_output=True, text=True).stdout
ok = []; n = 0
for l in out.splitlines():
    m = re.match(r"(PASS|FAIL) order (\d+) ", l)
    if m:
        n += 1
        if m[1] == "PASS": ok.append(perms[int(m[2])])
if n != 120: sys.exit("expected 120 results, got %d" % n)
os.makedirs(os.path.join(here, "orders"), exist_ok=True)
open(os.path.join(here, "orders", "good_layout%d.txt" % x.layout), "w").write("\n".join(sorted(ok)) + "\n")
print("layout %d: %d of 120 orders pass -> orders/good_layout%d.txt" % (x.layout, len(ok), x.layout))
