#!/usr/bin/env python3
"""Experiments for wirefab v2 (endpoints are now nodes; paths are wire cells only). Run: python3 run_experiments_v2.py"""
import statistics as st
from wirefab_v2 import Fabric, random_requests

W = H = 24

def single_path():
    print("A. Single path on an empty 24x24 hex grid, 16 bits, along one row")
    print(f"{'dist':>5} {'setup':>6} {'1st bit':>8} {'total':>6}   (ticks from wave start)")
    rows = []
    for d in (1, 2, 4, 8, 12, 16, 23):
        f = Fabric(W, H, seed=1)
        f.add_request(0, d, 16)
        f.run(); f.check_clean()
        r = f.reqs[0]
        rows.append((d, r.t_locked - r.t_begin, r.t_first_recv - r.t_begin, r.t_done - r.t_begin))
        print(f"{d:>5} {rows[-1][1]:>6} {rows[-1][2]:>8} {rows[-1][3]:>6}")
    return rows

def sweep(label, radius, detect, ks, seeds=10, nbits=32):
    print(f"\nB. {label}, detect={detect}, {W}x{H}, {nbits} bits, {seeds} seeds")
    print(f"{'k':>3} {'done%':>6} {'1st-try%':>9} {'attempts':>9} {'makespan':>9} {'peak lock%':>11} {'stretch':>8}")
    out = []
    for k in ks:
        done = first = att = mk = pk = nreq = 0
        stretch = []
        spans = []
        for s in range(seeds):
            f = Fabric(W, H, seed=100 + s, detect=detect)
            random_requests(f, k, nbits, radius=radius)
            f.run(); f.check_clean()
            for r in f.reqs:
                nreq += 1
                att += r.attempt
                if r.state == 'done':
                    done += 1
                    if r.attempt == 1: first += 1
                    stretch.append((len(r.path) + 1) / f.g.dist(r.src, r.dst))
            spans.append(f.t); pk += f.peak_lock / f.g.n
        row = (k, 100 * done / nreq, 100 * first / nreq, att / nreq,
               st.mean(spans), 100 * pk / seeds, st.mean(stretch))
        out.append(row)
        print(f"{k:>3} {row[1]:>6.1f} {row[2]:>9.1f} {row[3]:>9.2f} {row[4]:>9.0f} {row[5]:>11.1f} {row[6]:>8.2f}")
    return out

def backpressure():
    print("\nC. Backpressure: sink accepts 50% of ticks, 8 concurrent local paths, 64 bits")
    ok = 0
    for s in range(20):
        f = Fabric(W, H, seed=500 + s, detect='quiet')
        random_requests(f, 8, 64, radius=10)
        for nd in f.nodes:
            if nd.__class__.__name__ == 'SinkNode': nd.accept_p = 0.5
        f.run(); f.check_clean()
        ok += all(r.state == 'done' for r in f.reqs)
    print(f"   20 runs, all requests done and bit-exact, no leaked state: {ok}/20")

def stagger():
    print("\nD. Start-time stagger, global random pairs, detect=quiet, 24x24, 32 bits, 10 seeds")
    print(f"{'k':>3} {'spread':>7} {'done%':>6} {'1st-try%':>9} {'attempts':>9} {'makespan':>9}")
    for k in (16, 32):
        for spread in (0, 50, 200, 800):
            done = first = att = nreq = 0
            spans = []
            for s in range(10):
                f = Fabric(W, H, seed=100 + s, detect='quiet')
                random_requests(f, k, 32, start_spread=spread)
                f.run(); f.check_clean()
                for r in f.reqs:
                    nreq += 1; att += r.attempt
                    if r.state == 'done':
                        done += 1; first += (r.attempt == 1)
                spans.append(f.t)
            print(f"{k:>3} {spread:>7} {100*done/nreq:>6.1f} {100*first/nreq:>9.1f} {att/nreq:>9.2f} {st.mean(spans):>9.0f}")

if __name__ == '__main__':
    single_path()
    ks = (1, 2, 4, 8, 16, 24, 32)
    for label, radius in (("global random pairs", None), ("local pairs (<=6 hops)", 6)):
        for det in ('timeout', 'quiet'):
            sweep(label, radius, det, ks)
    backpressure()
    stagger()
