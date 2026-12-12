#!/usr/bin/env python3
"""preload_v1.py - pre-loader step 2: find (and save) good header orders for a layout using the model (wirefab_v4).

Usage:
  python3 preload_v1.py --layout 0|1                 known hardware layouts: model result, cross-checked with the RTL list
  python3 preload_v1.py --pos A=7,6 B=5,0 C=10,6 F1=5,3 F2=8,3 S=1,3 --name mine    any layout (model only, NOT RTL checked)
Writes solutions/<name>.json: node positions, for each of the 120 header orders whether the model routes it, the RTL
setup/data clocks where an RTL sweep exists, and the fastest good order. The model's rules are those of the RTL:
lowest-face tie-break, sink port on face 3, one try per header, no rollback (compare_model_v2.py, ledger #1946)."""
import argparse, itertools, json, os, re, sys
from compare_model_v2 import LAYOUT, model_ok
here = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument("--layout", type=int); ap.add_argument("--pos", nargs="*"); ap.add_argument("--name"); ap.add_argument("--seeds", type=int, default=3)
x = ap.parse_args()
if x.layout is not None: pos = LAYOUT[x.layout]; name = x.name or "chain3_layout%d" % x.layout
else:
    pos = {k: tuple(int(v) for v in s.split("=")[1].split(",")) for s in x.pos for k in [s.split("=")[0]]}; name = x.name or "custom"
    LAYOUT[99] = pos
lay = x.layout if x.layout is not None else 99
rtl = None
gf = os.path.join(here, "tang", "orders", "good_layout%d.txt" % lay)
if os.path.exists(gf): rtl = set(open(gf).read().split())
orders = {}
for o in ("".join(q) for q in itertools.permutations("01234")):
    res = [model_ok(lay, o, s) for s in range(x.seeds)]; orders[o] = dict(model_ok=sum(res) * 2 > len(res))
    if rtl is not None: orders[o]["rtl_ok"] = o in rtl
good = [o for o, v in orders.items() if v["model_ok"]]
clk = os.path.join(here, "solutions", "rtl_clocks_layout%d.txt" % lay)       # lines: order setup data (from the RTL sweep), if present
if os.path.exists(clk):
    for l in open(clk).read().split("\n"):
        if l.strip(): o, s_, d_ = l.split(); orders[o].update(setup=int(s_), data=int(d_))
best = min((o for o in good if "setup" in orders[o]), key=lambda o: (orders[o]["setup"], orders[o]["data"]), default=None)
out = dict(name=name, grid="12x8", positions=pos, headers="0 A>F1.a 1 B>F1.b 2 F1>F2.a 3 C>F2.b 4 F2>S", good_orders=sorted(good), n_good=len(good),
           rtl_checked=rtl is not None, fastest_good_order=best, orders=orders)
json.dump(out, open(os.path.join(here, "solutions", name + ".json"), "w"), indent=1)
print("%s: %d of 120 orders route (model)%s; fastest good order by RTL clocks: %s" % (name, len(good), "" if rtl is None else "; RTL list agrees on %d of 120" % sum(v["model_ok"] == v["rtl_ok"] for v in orders.values()), best))
