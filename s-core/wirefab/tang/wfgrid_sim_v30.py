#!/usr/bin/env python3
"""wfgrid_sim_v30.py (ledger #2097): wfgrid_sim_v28.py (left as is) for gen_grid_v32: Design(..., sharedbuf=True) adds --sharedbuf (one buffer RAM); the environment variable WF_SHAREDBUF=1 turns it on for every Design with the serial buffer, so the older test scripts run on it unchanged (see wfshared_v1.py). Was wfgrid_sim_v28.py (ledger #2091): wfgrid_sim_v27.py (left as is) for gen_grid_v30: Design(..., stream=True) adds --stream (the serial buffer; testbench tb_wfgrid_cmd_v5.v, commands U, P, Y). Was wfgrid_sim_v27.py (ledger #2089): wfgrid_sim_v26.py (left as is) for gen_grid_v29: Design(..., tol=True) adds --tol (the time-out; testbench tb_wfgrid_cmd_v5.v, command D N). Was wfgrid_sim_v26.py (ledger #2086): wfgrid_sim_v25.py (left as is) for gen_grid_v28: Design(..., routes=True) adds --routes (the route table; testbench tb_wfgrid_cmd_v5.v, command "T"), parse_q also gives rsbad (status bit 5). Was wfgrid_sim_v25.py (ledger #2084): wfgrid_sim_v24.py (left as is) for gen_grid_v27: Design(..., hold=True) adds --hold (held routes: cell wf_mut2_v20; the mode byte of G: bit 3 KEEP, bit 4 HOLD, bit 5 REL). Was wfgrid_sim_v24.py (ledger #2078): wfgrid_sim_v23.py (left as is) for gen_grid_v26: Design(..., srcid=True) adds --srcid (the destination ID in the first 8 bits of the source word, header port 7). Was wfgrid_sim_v23.py (ledger #2076): wfgrid_sim_v22.py (left as is) for gen_grid_v25: Design(..., idgroup=True) (or the environment variable WF_IDGROUP=1) adds --idgroup: the scout-ID line from the registered group copies. Was wfgrid_sim_v22.py (ledger #2070): wfgrid_sim_v21.py (left as is) for gen_grid_v24 designs: Design(..., ebufreg=True) = registered group copies of the engine address wires. Was wfgrid_sim_v21.py (ledger #2065): wfgrid_sim_v20.py (left as is) for gen_grid_v23 designs: Design(..., ids2=True) = the second sink by ID. Was wfgrid_sim_v20.py (ledger #2063): wfgrid_sim_v19.py (left as is) for gen_grid_v22 designs: Design(..., ebuf=True) = the group copies of the engine address wires. Was wfgrid_sim_v19.py (ledger #2058): wfgrid_sim_v18.py (left as is) for gen_grid_v21: Design(..., flag2=True) adds --flag2 (cells wf_mut2_v19, core wf_func_v11: several command groups, source strip, steer; implies flag).
wfgrid_sim_v18.py (ledger #2056): wfgrid_sim_v17.py (left as is) for gen_grid_v20: Design(..., flag=True, cmdw=3) adds --flag --cmdw (the header flag: wf_mut2_v18 cells, core wf_func_v10, sink wf_sinkp_v3; needs fork, sliceout, framed).
wfgrid_sim_v17.py (ledger #2053): wfgrid_sim_v16.py (left as is) for gen_grid_v19: Design(..., framed=True) adds --framed (cores on the fork cells forward the 3-bit command of each frame; the sinks use it as their out-slice operation).
wfgrid_sim_v16.py (ledger #2052): wfgrid_sim_v15.py (left as is) for gen_grid_v18: Design(..., inband=True) adds --inband (a source whose header slice operation is 7 takes its operation from the first three bits of its own word).
wfgrid_sim_v15.py (ledger #2051): wfgrid_sim_v14.py (left as is) for gen_grid_v17 (slice operation in the header, wf_hdr_eng_v2): Design(..., slicein=[cells], sliceout=True).
wfgrid_sim_v14.py (ledger #2050): wfgrid_sim_v13.py (left as is) for gen_grid_v16 designs: Design(..., slicein=[cells], sliceout=[cells]).
wfgrid_sim_v13.py (ledger #2046): wfgrid_sim_v11.py (left as is) for gen_grid_v15 (fork cell wf_mut2_v16, core wf_func_v8).
wfgrid_sim_v11.py (ledger #2038): wfgrid_sim_v10.py (left as is) for gen_grid_v13 designs: Design(..., fork=True) = the fork on every cell (fork=[14, 9] = only on those cells) (cell wf_mut2_v14, core wf_func_v6; needs anysink and idcell). run() then also reads the second sink word with the serial command S: every result has word2, sink2, fork (the flag).
wfgrid_sim_v10.py (ledger #2035): wfgrid_sim_v9.py (left as is) for gen_grid_v12 designs: Design(..., idcell=True) = the scout-carried ID (cell wf_mut2_v13, header port 6). Was wfgrid_sim_v9.py (ledger #2031): wfgrid_sim_v8.py (left as is) for gen_grid_v11 designs: Design(..., idtab=N) holds the sink ID table in the RAM (words 0xC8 + ID = 0x100 | cell). Was wfgrid_sim_v8.py (ledger #2030): wfgrid_sim_v7.py (left as is) for gen_grid_v10 designs: Design(..., sinkids=LIST) names the sinks by ID (header port 5). Was wfgrid_sim_v7.py (ledger #2029): wfgrid_sim_v6.py (left as is) for gen_grid_v9 designs: Design(..., anysink=True) builds the grid with the ANY-SINK route (header bit 21; cell wf_mut2_v12). Was wfgrid_sim_v6.py (ledger #2014): wfgrid_sim_v5.py (left as is) for gen_grid_v7 designs: Design(..., lockmap=STR) = lock slots per cell (1 / 2 / 3 per character). Was wfgrid_sim_v5.py (ledger #2012): wfgrid_sim_v4.py (left as is) for gen_grid_v6 designs: Design(..., locks=(A,B)) = lock slots per bank for every cell kind. Was wfgrid_sim_v4.py (ledger #2009): wfgrid_sim_v3.py (left as is) for gen_grid_v5 designs (kinds F W I C S K, wf_mut2_v10; no lock options). Was wfgrid_sim_v3.py (ledger #2005): wfgrid_sim_v2.py (left as is) for gen_grid_v4 designs: Design(..., locks=(A,B)) = lock slots per bank (wf_mut2_v8). Was wfgrid_sim_v2.py (ledger #1999; #2004: optional tb= another testbench file): wfgrid_sim_v1.py (left as is) for gen_grid_v3 designs: Design(W, H, kinds, watch=N) builds the grid with the data watch (watch=0: none). Results carry 'stalled' (status bit 4, the watch tripped).
  d.run(prog, products, dead=0, mode=0)               every product in one simulation, cells in `dead` never answer
  d.run_kill(prog, x, y, kill_cell, at, dead=0, mode=0) one run in which `kill_cell` dies `at` clocks after the run starts (on top of the cells already dead); returns that run's result (the cell stays dead only inside this simulation, so give it as `dead` in the next call)"""
import os, sys, subprocess, tempfile, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
RTL = os.path.join(HERE, '..', 'rtl')
FILES = ['wf_bram_v1.v', 'wf_mut2_v21.v', 'wf_cell_v12.v', 'wf_srcp_v3.v', 'wf_sinkp_v5.v', 'wf_mut2_v20.v', 'wf_cell_v9.v', 'wf_srcp_v2.v', 'wf_sinkp_v4.v', 'wf_ram_v1.v', 'wf_hdr_eng_v1.v', 'wf_hdr_eng_v2.v', 'wf_mut2_v10.v', 'wf_mut2_v12.v', 'wf_mut2_v13.v', 'wf_mut2_v16.v', 'wf_func_v8.v', 'wf_mut2_v17.v', 'wf_func_v9.v', 'wf_mut2_v18.v', 'wf_mut2_v19.v', 'wf_func_v11.v', 'wf_func_v10.v', 'wf_sinkp_v3.v', 'wf_cell_v8.v', 'wf_sinkp_v2.v', 'wf_mut2_v11.v', 'wf_mut2_v8.v', 'wf_mut2_v9.v', 'wf_func_v5.v', 'wf_cell_v6.v', 'wf_cell_v7.v', 'wf_cell_v5.v', 'wf_cell_v4.v', 'wf_func_v4.v', 'wf_nodes_v4.v', 'wf_ebuf_v1.v', 'wf_ebufr_v1.v']

def parse_q(out, prog, products):
    res = []
    for ln in out.splitlines():
        if ln.startswith('Q '):
            st, word, setup, data, nh, fail, sink, total = (int(v) for v in ln.split()[1:])
            res.append(dict(status=st & 15, stalled=bool(st & 16), rsbad=bool(st & 32), word=word, setup=setup, data=data, headers=nh, fail=fail, sink=sink, total=total, word2=None, sink2=None, fork=False))
        elif ln.startswith('S ') and res:
            w2, c2, fl = (int(v) for v in ln.split()[1:]); res[-1].update(word2=w2, sink2=c2, fork=bool(fl & 1))
    return res

class Design:
    def __init__(self, W, H, kinds=None, watch=0, base=None, tb=None, locks=(1, 1), lockmap=None, anysink=False, sinkids=None, idtab=0, idcell=False, fork=False, slicein=(), sliceout=(), inband=False, framed=False, flag=False, cmdw=3, flag2=False, ebuf=False, ids2=False, ebufreg=False, idgroup=False, srcid=False, hold=False, routes=False, tol=False, stream=False, sharedbuf=False):
        sharedbuf = (sharedbuf or bool(os.environ.get('WF_SHAREDBUF'))) and stream
        idgroup = (idgroup or bool(os.environ.get('WF_IDGROUP'))) and (ebuf or ebufreg)
        self.slicein, self.sliceout = list(slicein), bool(sliceout)
        self.fork = fork
        self.W, self.H, self.kinds, self.watch = W, H, kinds or 'F' * (W * H), watch
        tag = hashlib.md5(('v32' + ('SH' if sharedbuf else '') + ('STR' if stream else '') + ('TOL' if tol else '') + ('RT' if routes else '') + ('eb' if ebuf else '') + ('R' if ebufreg else '') + ('G' if idgroup else '') + ('SID' if srcid else '') + ('HLD' if hold else '') + ('i2' if ids2 else '') + ('flag%d' % cmdw if flag else '') + ('f2' if flag2 else '') + ('ib' if inband else '') + ('fr' if framed else '') + ('si' + ','.join(map(str, slicein)) if slicein else '') + ('so' if sliceout else '') + ('F' if fork else '') + ('C' if idcell else '') + ('T%d' % idtab) + ('A' if anysink else '') + ('I' + ','.join(map(str, sinkids)) if sinkids else '') + self.kinds + (tb or '') + '%d,%d' % locks + (lockmap or '')).encode()).hexdigest()[:8]
        self.dir = base or os.path.join(tempfile.gettempdir(), 'wfgrid21_%dx%d_%s_w%d' % (W, H, tag, watch)); os.makedirs(self.dir, exist_ok=True)
        subprocess.run([sys.executable, os.path.join(HERE, 'gen_grid_v32.py'), '--out', self.dir, '--w', str(W), '--h', str(H), '--kinds', self.kinds, '--watch', str(watch), '--locks', '%d,%d' % locks] + (['--lockmap', lockmap] if lockmap else []) + (['--anysink'] if anysink else []) + (['--sinkids', ','.join(map(str, sinkids))] if sinkids else []) + (['--idtab', str(idtab)] if idtab else []) + (['--idcell'] if idcell else []) + (['--fork'] + ([] if fork is True else [','.join(map(str, fork))]) if fork else []) + (['--slicein', ','.join(map(str, slicein))] if slicein else []) + (['--sliceout'] if sliceout else []) + (['--inband'] if inband else []) + (['--framed'] if framed else []) + (['--flag2' if flag2 else '--flag', '--cmdw', str(cmdw)] if (flag or flag2) else []) + (['--ebufreg'] if ebufreg else (['--ebuf'] if ebuf else [])) + (['--idgroup'] if idgroup else []) + (['--ids2'] if ids2 else []) + (['--srcid'] if srcid else []) + (['--hold'] if hold else []) + (['--routes'] if routes else []) + (['--tol'] if tol else []) + (['--stream'] if stream else []) + (['--sharedbuf'] if sharedbuf else []), check=True, stdout=subprocess.DEVNULL)
        for f in ('wf_ports_v2.vh', 'wf_ports12_v1.vh'): subprocess.run(['cp', os.path.join(RTL, f), self.dir], check=True)
        for f in ('board_uart_rx.v', 'board_uart_tx.v'): subprocess.run(['cp', os.path.join(HERE, 'wfram', f), self.dir], check=True)
        self.vvp = os.path.join(self.dir, 'sim.vvp')
        subprocess.run(['iverilog', '-g2012', '-DSIM', '-o', self.vvp, '-I' + self.dir, '-I' + RTL, tb or os.path.join(HERE, 'tb_wfgrid_cmd_v5.v'), os.path.join(self.dir, 'board_top_wfgrid.v'), os.path.join(self.dir, 'board_uart_rx.v'), os.path.join(self.dir, 'board_uart_tx.v')] + [os.path.join(RTL, f) for f in FILES], check=True)
    def _exec(self, lines, dead, timeout=900):
        cf = os.path.join(self.dir, 'cmds_%d.txt' % os.getpid()); open(cf, 'w').write('\n'.join(lines) + '\n')
        try: return subprocess.run(['vvp', self.vvp, '+cmds=' + cf, '+dead=%x' % dead], capture_output=True, text=True, timeout=timeout).stdout
        finally:
            try: os.remove(cf)
            except OSError: pass
    def run(self, prog, products, dead=0, mode=0):
        lines = ['W %02x %08x' % (a, d) for a, d in prog.fixed()]
        for x, y in products:
            lines += ['W %02x %08x' % (a, d) for a, d in prog.per_run(x, y)]; lines.append('G %02x' % mode)
            if self.fork: lines.append('S')
        out = self._exec(lines, dead); res = parse_q(out, prog, products)
        if len(res) != len(products): raise RuntimeError("simulation gave %d results for %d products:\n%s" % (len(res), len(products), out[-600:]))
        for q, (x, y) in zip(res, products): q['ok'] = (q['status'] == 3 and not q['stalled'] and q['word'] == prog.expect(x, y))
        return res
    def run_kill(self, prog, x, y, kill_cell, at, dead=0, mode=0):
        lines = ['W %02x %08x' % (a, d) for a, d in prog.fixed()] + ['W %02x %08x' % (a, d) for a, d in prog.per_run(x, y)] + ['g %02x %d %x' % (mode, at, 1 << kill_cell)]
        out = self._exec(lines, dead); res = parse_q(out, prog, [(x, y)])
        if len(res) != 1: raise RuntimeError("kill run gave %d results:\n%s" % (len(res), out[-500:]))
        q = res[0]; q['ok'] = (q['status'] == 3 and not q['stalled'] and q['word'] == prog.expect(x, y)); return q
