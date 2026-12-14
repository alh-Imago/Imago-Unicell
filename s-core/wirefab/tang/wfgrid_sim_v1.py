#!/usr/bin/env python3
"""wfgrid_sim_v1.py (ledger #1996): run programs on a gen_grid_v2 design in simulation (iverilog) and read the results; used by the placement experiments and later by the preloader.
  d = Design(W, H, kinds)            generates and compiles the design once (folder under /tmp or --dir)
  d.run(prog, [(x, y), ...], dead=0)  loads the program (script, config; per product tables and sources), runs every product, returns [dict(status, word, setup, data, headers, fail, sink, total, ok)]
dead = bit mask of cells that never answer (a failed cell). The design is the card's own top (board_top_wfgrid.v), only compiled with -DSIM."""
import os, sys, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
RTL = os.path.join(HERE, '..', 'rtl')
FILES = ['wf_ram_v1.v', 'wf_hdr_eng_v1.v', 'wf_mut2_v7.v', 'wf_func_v5.v', 'wf_cell_v5.v', 'wf_cell_v4.v', 'wf_func_v4.v', 'wf_nodes_v4.v']

class Design:
    def __init__(self, W, H, kinds=None, base=None, killable=False):
        self.W, self.H, self.kinds, self.killable = W, H, kinds or 'F' * (W * H), killable
        self.dir = base or os.path.join(tempfile.gettempdir(), 'wfgrid_sim_%dx%d_%s' % (W, H, (self.kinds if len(self.kinds) < 40 else str(abs(hash(self.kinds)))) + ('_k' if killable else '')))
        os.makedirs(self.dir, exist_ok=True)
        subprocess.run([sys.executable, os.path.join(HERE, 'gen_grid_v2.py'), '--out', self.dir, '--w', str(W), '--h', str(H), '--kinds', self.kinds] + (['--killable'] if killable else []), check=True, stdout=subprocess.DEVNULL)
        for f in ('wf_ports_v2.vh', 'wf_ports12_v1.vh'): subprocess.run(['cp', os.path.join(RTL, f), self.dir], check=True)
        for f in ('board_uart_rx.v', 'board_uart_tx.v'): subprocess.run(['cp', os.path.join(HERE, 'wfram', f), self.dir], check=True)
        self.vvp = os.path.join(self.dir, 'sim.vvp')
        subprocess.run(['iverilog', '-g2012', '-DSIM', '-o', self.vvp, '-I' + self.dir, '-I' + RTL, os.path.join(HERE, 'tb_wfgrid_cmd_v1.v'), os.path.join(self.dir, 'board_top_wfgrid.v'), os.path.join(self.dir, 'board_uart_rx.v'), os.path.join(self.dir, 'board_uart_tx.v')] + [os.path.join(RTL, f) for f in FILES], check=True)
    def run(self, prog, products, dead=0, mode=0, timeout=900):
        lines = ['W %02x %08x' % (a, d) for a, d in prog.fixed()]
        for x, y in products:
            lines += ['W %02x %08x' % (a, d) for a, d in prog.per_run(x, y)]; lines.append('G %02x' % mode)
        cf = os.path.join(self.dir, 'cmds_%d.txt' % os.getpid()); open(cf, 'w').write('\n'.join(lines) + '\n')
        r = subprocess.run(['vvp', self.vvp, '+cmds=' + cf, '+dead=%x' % dead], capture_output=True, text=True, timeout=timeout)
        out = []
        for ln in r.stdout.splitlines():
            if ln.startswith('Q '):
                st, word, setup, data, nh, fail, sink, total = (int(v) for v in ln.split()[1:])
                out.append(dict(status=st, word=word, setup=setup, data=data, headers=nh, fail=fail, sink=sink, total=total))
        if len(out) != len(products): raise RuntimeError("simulation gave %d results for %d products:\n%s" % (len(out), len(products), r.stdout[-600:]))
        for q, (x, y) in zip(out, products): q['ok'] = (q['status'] == 3 and q['word'] == prog.expect(x, y))
        try: os.remove(cf)
        except OSError: pass
        return out

def run_failover(design, prog, x, y, kill_cell, at, mode=0, timeout=900):
    """Alan's fail-over test: run the product, kill one cell `at` clocks after the run starts (it stops answering for good), then run the same program again with the cell still dead.
    Returns (first, second): the two Q results. The second run is the re-established route: the waves cannot enter the dead cell, so they find a way round (if there is one)."""
    lines = ['W %02x %08x' % (a, d) for a, d in prog.fixed()] + ['W %02x %08x' % (a, d) for a, d in prog.per_run(x, y)]
    lines += ['g %02x %d %x' % (mode, at, 1 << kill_cell), 'G %02x' % mode]
    cf = os.path.join(design.dir, 'cmds_fo_%d.txt' % os.getpid()); open(cf, 'w').write('\n'.join(lines) + '\n')
    r = subprocess.run(['vvp', design.vvp, '+cmds=' + cf, '+dead=0'], capture_output=True, text=True, timeout=timeout); out = []
    for ln in r.stdout.splitlines():
        if ln.startswith('Q '):
            st, word, setup, data, nh, fail, sink, total = (int(v) for v in ln.split()[1:])
            out.append(dict(status=st, word=word, setup=setup, data=data, headers=nh, fail=fail, sink=sink, total=total, ok=(st == 3 and word == prog.expect(x, y))))
    try: os.remove(cf)
    except OSError: pass
    if len(out) != 2: raise RuntimeError("fail-over run gave %d results:\n%s" % (len(out), r.stdout[-500:]))
    return out[0], out[1]

def run_failover_serial(design, prog, x, y, kill_cell, at, mode=0, timeout=900):
    """Same test as run_failover, but through the card's own serial K / Z commands (design built with killable=True): K arms the kill, G runs (first), G runs again with the cell dead (second), Z revives."""
    assert design.killable
    lines = ['W %02x %08x' % (a, d) for a, d in prog.fixed()] + ['W %02x %08x' % (a, d) for a, d in prog.per_run(x, y)]
    lines += ['K %x %d' % (1 << kill_cell, at), 'G %02x' % mode, 'G %02x' % mode, 'Z', 'G %02x' % mode]
    cf = os.path.join(design.dir, 'cmds_fs_%d.txt' % os.getpid()); open(cf, 'w').write('\n'.join(lines) + '\n')
    r = subprocess.run(['vvp', design.vvp, '+cmds=' + cf], capture_output=True, text=True, timeout=timeout); out = []
    for ln in r.stdout.splitlines():
        if ln.startswith('Q '):
            st, word, setup, data, nh, fail, sink, total = (int(v) for v in ln.split()[1:])
            out.append(dict(status=st, word=word, setup=setup, data=data, headers=nh, fail=fail, sink=sink, total=total, ok=(st == 3 and word == prog.expect(x, y))))
    try: os.remove(cf)
    except OSError: pass
    if len(out) != 3: raise RuntimeError("serial fail-over run gave %d results:\n%s" % (len(out), r.stdout[-500:]))
    return out   # first (kill happens), second (re-established round the dead cell), third (after Z, every cell alive again)
