"""Crossing tests for wirefab_v8 (layers=2): two paths may share a cell on disjoint faces and both carry correct bits."""
import random
from wirefab_v8 import Fabric, SourceNode, SinkNode, random_requests

def two_crossing(layers):
    # a horizontal path a->b and a vertical-ish path c->d in a narrow strip so they have to cross
    fab = Fabric(7, 7, seed=1, detect='quiet', max_attempts=1, rollback_after=10**9, layers=layers)
    g = fab.g
    bits1 = [1, 0, 1, 1, 0, 0, 1, 0]; bits2 = [0, 1, 1, 0, 1, 0, 0, 1]
    nodes = []
    for (q, r), b in (((0, 3), bits1), ((6, 3), None), ((3, 0), bits2), ((3, 6), None)):
        nodes.append(fab.add_node(SourceNode(g.cell(q, r), b, 's') if b else SinkNode(g.cell(q, r), 'k')))
    # wall: lock every cell of row 3 except where the paths run is not possible directly; instead block both sides with other nodes
    for q in range(7):
        for r in range(7):
            pass
    fab.add_edge(nodes[0], nodes[1], 'a', start=0, group='g'); fab.add_edge(nodes[2], nodes[3], 'a', start=60, group='g')
    fab.run(max_ticks=4000)
    return fab, nodes

def test_crossing_carries_both():
    fab, nodes = two_crossing(2)
    assert all(r.state == 'done' for r in fab.reqs), [r.state for r in fab.reqs]
    assert nodes[1].recv == [1, 0, 1, 1, 0, 0, 1, 0] and nodes[3].recv == [0, 1, 1, 0, 1, 0, 0, 1]
    fab.check_clean()

def test_forced_crossing_needs_two_layers():
    # a closed ring of nodes around the middle forces any second path to cross the first
    res = {}
    for layers in (1, 2):
        fab = Fabric(9, 9, seed=3, detect='quiet', max_attempts=1, rollback_after=10**9, layers=layers); g = fab.g
        # full-height wall of nodes at q=4 except one gap at r=4: both paths must pass through the gap cell
        for r in range(9):
            if r != 4: fab.add_node(SinkNode(g.cell(4, r), 'wall%d' % r))
        a = fab.add_node(SourceNode(g.cell(1, 2), [1, 0, 1, 1], 'a')); b = fab.add_node(SinkNode(g.cell(7, 2), 'b'))
        c = fab.add_node(SourceNode(g.cell(1, 6), [0, 1, 1, 0], 'c')); d = fab.add_node(SinkNode(g.cell(7, 6), 'd'))
        fab.add_edge(a, b, 'a', start=0, group='g'); fab.add_edge(c, d, 'a', start=80, group='g')
        fab.run(max_ticks=6000); res[layers] = (fab, b, d)
    f1, b1, d1 = res[1]; f2, b2, d2 = res[2]
    assert any(r.state == 'gaveup' for r in f1.reqs), 'one layer should be unable to put both through one gap cell'
    assert all(r.state == 'done' for r in f2.reqs) and b2.recv == [1, 0, 1, 1] and d2.recv == [0, 1, 1, 0]
    f2.check_clean()

def test_random_traffic_bits_intact_and_clean():
    for seed in range(6):
        fab = Fabric(12, 12, seed=seed, layers=2, detect='quiet', max_attempts=60)
        random_requests(fab, 14, 12, radius=5)
        fab.run(max_ticks=40000)
        done = [r for r in fab.reqs if r.state == 'done']
        assert done, 'nothing finished'
        for r in done:
            assert r.sink.recv == r.bits, 'bit corruption seed %d request %d' % (seed, r.id)
        assert all(r.state in ('done', 'gaveup') for r in fab.reqs)
        fab.check_clean()

def test_through_paths_use_compute_cells_and_bits_stay_intact():
    """Compute cells in the middle of random traffic: paths may pass through their cells on faces the compute cell does not use.
    Every finished path keeps its bits, the grid ends clean, and at least one path really went through a compute cell."""
    from wirefab_v8 import FuncNode
    def xor_f(a, b, s): return a ^ b, 0
    went = 0
    for seed in range(8):
        fab = Fabric(12, 12, seed=seed, detect='quiet', max_attempts=80, layers=1, through=True); g = fab.g
        rnd = random.Random(seed); cs = rnd.sample(range(g.n), 10)
        for c in cs: fab.add_node(FuncNode(c, xor_f, 'F'))
        free = [c for c in range(g.n) if c not in cs]; rnd.shuffle(free)
        for i in range(16):
            fab.add_request(free[2 * i], free[2 * i + 1], 10, start=i * 15)
        fab.run(max_ticks=60000)
        done = [r for r in fab.reqs if r.state == 'done']
        assert done, 'nothing finished'
        for r in done:
            assert r.sink.recv == r.bits, 'bit corruption seed %d request %d' % (seed, r.id)
            went += any((c % fab.N) in fab.through for c in r.path)
        assert all(r.state in ('done', 'gaveup') for r in fab.reqs)
        fab.check_clean()
    assert went > 0, 'no path ever went through a compute cell'

def test_without_through_compute_cells_block():
    from wirefab_v8 import FuncNode
    def xor_f(a, b, s): return a ^ b, 0
    fab = Fabric(7, 3, seed=1, detect='quiet', max_attempts=1, rollback_after=10**9, layers=1, through=False); g = fab.g
    for q in range(7):                       # a corridor one cell wide along row 1
        for r in (0, 2):
            fab.add_node(SinkNode(g.cell(q, r), 'w'))
    fab.add_node(FuncNode(g.cell(3, 1), xor_f, 'F'))
    a = fab.add_node(SourceNode(g.cell(0, 1), [1], 'a')); b = fab.add_node(SinkNode(g.cell(6, 1), 'b'))
    fab.add_edge(a, b, 'a', start=0)
    fab.run(max_ticks=500)
    assert fab.reqs[0].state == 'gaveup'

def test_drop_two_layer_compute_cells_bits_intact_and_some_path_through():
    """v8: compute cells with two layers, result dropped onto layer 2. Random traffic around ten compute cells: bits intact, grid clean,
    and at least one path goes through a compute cell."""
    from wirefab_v8 import FuncNode
    def xor_f(a, b, s): return a ^ b, 0
    went = 0
    for seed in range(8):
        fab = Fabric(12, 12, seed=seed, detect='quiet', max_attempts=80, layers=2, through=True, drop=True); g = fab.g
        rnd = random.Random(seed); cs = rnd.sample(range(g.n), 10)
        for c in cs: fab.add_node(FuncNode(c, xor_f, 'F'))
        free = [c for c in range(g.n) if c not in cs]; rnd.shuffle(free)
        for i in range(16):
            fab.add_request(free[2 * i], free[2 * i + 1], 10, start=i * 15)
        fab.run(max_ticks=60000)
        done = [r for r in fab.reqs if r.state == 'done']
        assert done, 'nothing finished'
        for r in done:
            assert r.sink.recv == r.bits, 'bit corruption seed %d request %d' % (seed, r.id)
            went += any((c % fab.N) in fab.through for c in r.path)
        assert all(r.state in ('done', 'gaveup') for r in fab.reqs)
        fab.check_clean()
    assert went > 0
