#!/usr/bin/env python3
"""wfboot_sim_v2.py (ledger #2076): simulate a MULTI-PLAN boot design (gen_grid_v25 --boot with plans, the registered flag design of #2070) with nothing sent to it: LEDs after `wait` clocks, then the serial replies of B and C. boot_run(plans, ...) -> dict(led3_lit, led2_lit, nplans, flags, words, words2). `plans` = [{'name', 'words', 'expect', 'expect2'}]."""
import os, sys, subprocess, tempfile, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); RTL = os.path.join(HERE, '..', 'rtl')
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import wfgrid_sim_v22 as S
KINDS = 'IFFFFFFFFFFFFFFFFFFI'; FC = [7, 12, 6, 13, 8]
def boot_run(plans, wait=400000, kinds=KINDS, fc=FC, gen='gen_grid_v25.py'):
    base = os.path.join(tempfile.gettempdir(), 'wfboot2_%s' % hashlib.md5((kinds + json.dumps(plans) + gen).encode()).hexdigest()[:10]); os.makedirs(base, exist_ok=True)
    bj = os.path.join(base, 'boot.json'); json.dump({'plans': plans}, open(bj, 'w'))
    subprocess.run([sys.executable, os.path.join(HERE, gen), '--out', base, '--w', '5', '--h', '4', '--kinds', kinds, '--watch', '40', '--anysink', '--idcell', '--fork', ','.join(map(str, fc)), '--slicein', ','.join(map(str, range(20))), '--sliceout', '--framed', '--flag2', '--cmdw', '3', '--ebufreg', '--ids2', '--boot', bj] + (['--idgroup'] if os.environ.get('WF_IDGROUP') else []), check=True, stdout=subprocess.DEVNULL)
    for f in ('wf_ports_v2.vh', 'wf_ports12_v1.vh'): subprocess.run(['cp', os.path.join(RTL, f), base], check=True)
    for f in ('board_uart_rx.v', 'board_uart_tx.v'): subprocess.run(['cp', os.path.join(HERE, 'wfram', f), base], check=True)
    vvp = os.path.join(base, 'boot.vvp'); n = len(plans)
    subprocess.run(['iverilog', '-g2012', '-DSIM', '-o', vvp, '-I' + base, '-I' + RTL, os.path.join(HERE, 'tb_wfgrid_boot_v2.v'), os.path.join(base, 'board_top_wfgrid.v'), os.path.join(base, 'board_uart_rx.v'), os.path.join(base, 'board_uart_tx.v')] + [os.path.join(RTL, f) for f in S.FILES], check=True, capture_output=True)
    out = subprocess.run(['vvp', vvp, '+wait=%d' % wait, '+nb=%d' % (3 + 4 * n), '+nc=%d' % (1 + 4 * n)], capture_output=True, text=True, timeout=3000).stdout
    L = out.splitlines(); led = [int(x) for x in next(l for l in L if l.startswith('LED')).split()[1:]]
    B = [int(x, 16) for x in next(l for l in L if l.startswith('B ')).split()[1:]]; C = [int(x, 16) for x in next(l for l in L if l.startswith('C ')).split()[1:]]
    w32 = lambda bs: [int.from_bytes(bytes(bs[i:i + 4]), 'big') for i in range(0, len(bs), 4)]
    return dict(led2_lit=led[2] == 0, led3_lit=led[3] == 0, cmd=B[0], nplans=B[1], flags=B[2], words=w32(B[3:]), cmd2=C[0], words2=w32(C[1:]), out=out)
if __name__ == '__main__': print(__doc__)
