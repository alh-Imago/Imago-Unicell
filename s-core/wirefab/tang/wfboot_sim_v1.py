#!/usr/bin/env python3
"""wfboot_sim_v1.py (ledger #2025): simulate a boot design (gen_grid_v8 --boot) with nothing sent to it: returns the LEDs after `wait` clocks and one RAM word.  boot_run(W, H, kinds, boot_dict, ...) -> dict(led3_lit, led2_lit, led1_lit, ram)"""
import os, sys, subprocess, tempfile, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); RTL = os.path.join(HERE, '..', 'rtl')
def boot_run(W, H, kinds, boot, locks=(1, 1), lockmap=None, watch=40, wait=200000, raddr=0):
    base = os.path.join(tempfile.gettempdir(), 'wfboot_%s' % hashlib.md5((kinds + json.dumps(boot) + str(locks) + str(lockmap)).encode()).hexdigest()[:10]); os.makedirs(base, exist_ok=True)
    bj = os.path.join(base, 'boot.json'); json.dump(boot, open(bj, 'w'))
    subprocess.run([sys.executable, os.path.join(HERE, 'gen_grid_v8.py'), '--out', base, '--w', str(W), '--h', str(H), '--kinds', kinds, '--watch', str(watch), '--locks', '%d,%d' % tuple(locks), '--boot', bj] + (['--lockmap', lockmap] if lockmap else []), check=True, capture_output=True)
    for f in ('wf_ports_v2.vh', 'wf_ports12_v1.vh'): subprocess.run(['cp', os.path.join(RTL, f), base], check=True)
    for f in ('board_uart_rx.v', 'board_uart_tx.v'): subprocess.run(['cp', os.path.join(HERE, 'wfram', f), base], check=True)
    files = ['wf_ram_v1.v', 'wf_hdr_eng_v1.v', 'wf_mut2_v10.v', 'wf_mut2_v11.v', 'wf_mut2_v8.v', 'wf_mut2_v9.v', 'wf_func_v5.v', 'wf_cell_v6.v', 'wf_cell_v7.v', 'wf_cell_v5.v', 'wf_cell_v4.v', 'wf_func_v4.v', 'wf_nodes_v4.v']
    vvp = os.path.join(base, 'boot.vvp')
    subprocess.run(['iverilog', '-g2012', '-DSIM', '-o', vvp, '-I' + base, '-I' + RTL, os.path.join(HERE, 'tb_wfgrid_boot_v1.v'), os.path.join(base, 'board_top_wfgrid.v'), os.path.join(base, 'board_uart_rx.v'), os.path.join(base, 'board_uart_tx.v')] + [os.path.join(RTL, f) for f in files], check=True, capture_output=True)
    out = subprocess.run(['vvp', vvp, '+wait=%d' % wait, '+raddr=%x' % raddr], capture_output=True, text=True, timeout=1800).stdout
    led = [int(x) for x in next(l for l in out.splitlines() if l.startswith('LED')).split()[1:]]; ram = next((int(l.split()[1], 16) for l in out.splitlines() if l.startswith('R ')), None)
    return dict(led1_lit=led[1] == 0, led2_lit=led[2] == 0, led3_lit=led[3] == 0, ram=ram, out=out)
if __name__ == '__main__': print(__doc__)
