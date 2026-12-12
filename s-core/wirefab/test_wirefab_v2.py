"""Quick checks for wirefab_v2 (run: python3 -m pytest s-core/wirefab/test_wirefab_v2.py -q)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from wirefab_v2 import Fabric, random_requests
import slice_demo_v2 as D


def test_random_paths_clean_and_exact():
    for seed in range(5):
        f = Fabric(24, 24, seed=seed, detect='quiet')
        random_requests(f, 12, 32, radius=8)
        f.run(); f.check_clean()
        assert all(r.state == 'done' for r in f.reqs)


def test_backpressure_is_exact():
    f = Fabric(24, 24, seed=9, detect='quiet')
    random_requests(f, 8, 64, radius=10)
    for nd in f.nodes:
        if nd.__class__.__name__ == 'SinkNode':
            nd.accept_p = 0.5
    f.run(); f.check_clean()
    assert all(r.state == 'done' for r in f.reqs)


def test_gate_and_adder_widths():
    D.demo_xor()
    for n in (1, 8, 64, 256):
        D.demo_add(n)


def test_equality_chain_both_ways():
    D.demo_equal(32, True)
    D.demo_equal(32, False)


def test_group_rollback_breaks_hold_and_wait():
    old = D.STAGGER
    D.STAGGER = 10          # this spacing deadlocked before the rollback rule
    try:
        D.demo_equal(32, True)
    finally:
        D.STAGGER = old
