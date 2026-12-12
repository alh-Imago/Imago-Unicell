#!/usr/bin/env python3
"""solution_library_v1.py - a contextual lookup over stored placement solutions, using Aether's matcher idea.

Each stored solution is a "context": a small web of pair features describing the placement (for every pair of the six
nodes: the hex direction from one to the other and a coarse distance), plus what is known to work there (the good
header orders, the fewest-wire order). A new placement is an observed stream of the same pairs; the stored contexts are
ranked by log-likelihood of that stream (web_score, copied from alh-Imago/Aether vm/scoring.py, so a context with
more features gets no free points), with a coverage figure and the gap to the runner-up. For the best context the
features that did NOT match are listed: that is the "very close, tweak here" part.
Usage: python3 solution_library_v1.py build [--n 400 --seed 5]     (stores solved random placements; model-scored)
       python3 solution_library_v1.py query A=4,4 B=5,5 C=7,3 F1=6,3 F2=8,1 S=9,0
       python3 solution_library_v1.py eval [--n 400 --q 300]       (does the nearest stored solution's order work on a new placement?)
Honest scope: the library is filled from the model (adjacency rule included), which matched the RTL simulation on 7 of 7 placements."""
import argparse, json, math, os, random, sys
from math import log
from place_search_v2 import score, valid, W, H, ORDERS
here = os.path.dirname(os.path.abspath(__file__)); LIB = os.path.join(here, "solutions", "library_v1.json")
NODES = ['A', 'B', 'C', 'F1', 'F2', 'S']; DIRS = [(1, 0), (1, -1), (0, -1), (-1, 0), (-1, 1), (0, 1)]
SMOOTH = 0.1
def web_total(web): return sum(2 ** (s - 1) for s, _ in web.values())
def web_score(web, pairs, vocab, total=None):          # from Aether vm/scoring.py
    total = web_total(web) if total is None else total; room = total + SMOOTH * vocab * vocab
    return sum(log(((2 ** (web[p][0] - 1)) if p in web else 0) / room + SMOOTH / room) for p in pairs)

def hexdist(a, b):
    dq, dr = b[0] - a[0], b[1] - a[1]; return max(abs(dq), abs(dr), abs(dq + dr))
def face_of(a, b):
    dq, dr = b[0] - a[0], b[1] - a[1]; x, y = dq + dr / 2, dr * math.sqrt(3) / 2
    return max(range(6), key=lambda f: x * (DIRS[f][0] + DIRS[f][1] / 2) + y * (DIRS[f][1] * math.sqrt(3) / 2))
def features(pos):
    """All 15 node pairs as (pair name, direction sector, distance bucket); the bucket is coarse so near matches count."""
    out = []
    for i in range(6):
        for j in range(i + 1, 6):
            a, b = NODES[i], NODES[j]; d = hexdist(pos[a], pos[b])
            out.append((a + ">" + b, face_of(pos[a], pos[b]), 0 if d <= 1 else 1 if d <= 3 else 2 if d <= 6 else 3))
    return out
def key(f): return "%s|%d|%d" % f

def load(): return json.load(open(LIB)) if os.path.exists(LIB) else {"entries": []}
def entry_for(pos):
    n, w, g = score(pos)
    if n == 0: return None
    best = min(g, key=lambda t: t[1])
    return dict(pos={k: list(v) for k, v in pos.items()}, n_good=n, good=sorted(o for o, _ in g), best_order=best[0], wires=best[1], feats=[key(f) for f in features(pos)])
def rank(entries, pos):
    q = [key(f) for f in features(pos)]; res = []
    for i, e in enumerate(entries):
        web = {k: [1, 0] for k in e["feats"]}; hit = sum(k in web for k in q)
        res.append(dict(i=i, score=web_score(web, q, 24), coverage=hit / len(q), missing=[k for k in q if k not in web], entry=e))
    res.sort(key=lambda r: -r["score"]); return res
def tweak_hints(q_feats, e):
    byname = {k.split("|")[0]: k for k in e["feats"]}; hints = []
    for k in q_feats:
        nm, dr, db = k.split("|")
        if k not in e["feats"]:
            o = byname[nm].split("|"); hints.append("%s: direction %s distance-bucket %s here, stored solution has %s / %s" % (nm, dr, db, o[1], o[2]))
    return hints

def cmd_build(x):
    rnd = random.Random(x.seed); lib = load(); seen = {json.dumps(e["pos"], sort_keys=True) for e in lib["entries"]}; added = 0
    while added < x.n:
        cells = rnd.sample([(q, r) for q in range(W) for r in range(H)], 6); pos = dict(zip(NODES, cells))
        if not valid(pos) or json.dumps({k: list(v) for k, v in pos.items()}, sort_keys=True) in seen: continue
        e = entry_for(pos)
        if e: lib["entries"].append(e); added += 1
    json.dump(lib, open(LIB, "w")); print("library now holds %d solved placements -> solutions/library_v1.json" % len(lib["entries"]))

def cmd_query(x):
    pos = {s.split("=")[0]: tuple(int(v) for v in s.split("=")[1].split(",")) for s in x.pos}
    if not valid(pos): sys.exit("not a valid placement (six distinct cells on the grid; the cell west of S free)")
    lib = load(); r = rank(lib["entries"], pos)
    n, w, g = score(pos); print("this placement, by the model: %d of 120 orders route%s" % (n, "" if not n else "; fewest wires %d with order %s" % min((w_, o) for o, w_ in g)))
    for k, m in enumerate(r[:3]):
        e = m["entry"]; print("#%d score %.1f coverage %.0f%% (%d of 15 features) stored placement %s: %d good orders, best %s" % (k + 1, m["score"], 100 * m["coverage"], round(15 * m["coverage"]), " ".join("%s=%d,%d" % (a, *b) for a, b in e["pos"].items()), e["n_good"], e["best_order"]))
    b = r[0]
    if len(r) > 1: print("gap to runner-up: %.1f" % (b["score"] - r[1]["score"]))
    for h in tweak_hints([key(f) for f in features(pos)], b["entry"])[:8]: print("  tweak:", h)

def cmd_eval(x):
    lib = load()["entries"][:x.n]; rnd = random.Random(x.seed + 1000); stats = dict(top1=[], rand=[], fixed=[], jac_top=[], jac_rand=[], cov=[]); ok_by_cov = {}
    done = 0
    while done < x.q:
        cells = rnd.sample([(q, r) for q in range(W) for r in range(H)], 6); pos = dict(zip(NODES, cells))
        if not valid(pos): continue
        n, w, g = score(pos)
        if n == 0: continue
        good = set(o for o, _ in g); done += 1
        r = rank(lib, pos); t = r[0]; ro = rnd.choice(lib)
        top_ok = t["entry"]["best_order"] in good; stats["top1"].append(top_ok); stats["rand"].append(ro["best_order"] in good); stats["fixed"].append("01234" in good)
        stats["jac_top"].append(len(good & set(t["entry"]["good"])) / len(good | set(t["entry"]["good"]))); stats["jac_rand"].append(len(good & set(ro["good"])) / len(good | set(ro["good"])))
        c = int(round(15 * t["coverage"])); ok_by_cov.setdefault(c, []).append(top_ok)
    m = lambda v: 100.0 * sum(v) / len(v)
    out = ["library %d stored solutions, %d new placements (random, each routable in at least one order)" % (len(lib), done),
           "stored best order works on the new placement: nearest stored solution %.1f%%; random stored solution %.1f%%; always order 01234 %.1f%%" % (m(stats["top1"]), m(stats["rand"]), m(stats["fixed"])),
           "overlap of good-order sets (Jaccard): nearest %.2f, random %.2f" % (sum(stats["jac_top"]) / done, sum(stats["jac_rand"]) / done), "by matched features of 15 (n, % where the nearest solution's order works):"]
    for c in sorted(ok_by_cov): out.append("  %2d matched: n=%3d  %5.1f%%" % (c, len(ok_by_cov[c]), m(ok_by_cov[c])))
    txt = "\n".join(out); print(txt); open(os.path.join(here, "solution_library_eval_v1.txt"), "w").write(txt + "\n")

def cmd_near(x):
    """The 'close but needs tweaking' case: move one node of a stored solution by `--steps` hex steps and look it up again."""
    lib = load()["entries"][:x.n]; rnd = random.Random(x.seed + 2000); res = dict(found=0, top_ok=0, rand_ok=0, jt=0.0, jr=0.0, cov=0.0, tot=0, fixed=0)
    while res["tot"] < x.q:
        i = rnd.randrange(len(lib)); e = lib[i]; pos = {k: tuple(v) for k, v in e["pos"].items()}; k = rnd.choice(NODES)
        for _ in range(x.steps): d = rnd.choice(DIRS); pos[k] = (pos[k][0] + d[0], pos[k][1] + d[1])
        if not valid(pos): continue
        n, w, g = score(pos)
        if n == 0: continue
        good = set(o for o, _ in g); res["tot"] += 1; r = rank(lib, pos); t = r[0]; ro = rnd.choice(lib)
        res["found"] += (t["i"] == i); res["top_ok"] += t["entry"]["best_order"] in good; res["rand_ok"] += ro["best_order"] in good; res["fixed"] += "01234" in good
        res["jt"] += len(good & set(t["entry"]["good"])) / len(good | set(t["entry"]["good"])); res["jr"] += len(good & set(ro["good"])) / len(good | set(ro["good"])); res["cov"] += t["coverage"]
    T = res["tot"]; out = ["near-match test: one node of a stored solution moved %d hex step(s), %d trials, library of %d" % (x.steps, T, len(lib)),
        "nearest stored solution is the original: %.1f%%; its best order works on the moved placement: %.1f%% (random stored solution %.1f%%, always 01234 %.1f%%)" % (100 * res["found"] / T, 100 * res["top_ok"] / T, 100 * res["rand_ok"] / T, 100 * res["fixed"] / T),
        "good-order overlap (Jaccard): nearest %.2f, random %.2f; mean features matched %.1f of 15" % (res["jt"] / T, res["jr"] / T, 15 * res["cov"] / T)]
    txt = "\n".join(out); print(txt); open(os.path.join(here, "solution_library_eval_v1.txt"), "a").write(txt + "\n")

ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
b = sub.add_parser("build"); b.add_argument("--n", type=int, default=400); b.add_argument("--seed", type=int, default=5)
q = sub.add_parser("query"); q.add_argument("pos", nargs="+")
nr = sub.add_parser("near"); nr.add_argument("--n", type=int, default=400); nr.add_argument("--q", type=int, default=150); nr.add_argument("--steps", type=int, default=1); nr.add_argument("--seed", type=int, default=5)
e = sub.add_parser("eval"); e.add_argument("--n", type=int, default=400); e.add_argument("--q", type=int, default=300); e.add_argument("--seed", type=int, default=5)
if __name__ == "__main__":
    x = ap.parse_args(); {"build": cmd_build, "query": cmd_query, "eval": cmd_eval, "near": cmd_near}[x.cmd](x)
