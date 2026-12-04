#!/usr/bin/env python3
"""test_bridge_rate_v1.py (ledger #1824): jtag_link_v2 feeding the real host_bridge_v13 with a stream of 'M' word writes (fpga/tb_bridge_rate_v1.v), the shared RAM a stub that holds dh_busy high DHB clocks after each write.
A configuration passes when all 300 writes reach the block with the right address and data.  The expected-to-fail rows show where a byte is lost: the bridge ignores bytes while it waits in EXEC for dh_busy to fall
(host_bridge_v13: the EXEC state does not look at rb_valid), so a busy time longer than about 7 byte gaps (7 x RXGAP) makes the next byte arrive during the wait, and one lost byte shifts every later command."""
import subprocess, sys, os, re, tempfile
from concurrent.futures import ThreadPoolExecutor
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fpga')
CASES = [(512, 0, True), (512, 600, True), (64, 100, True), (32, 0, True), (32, 40, True), (8, 0, True), (8, 20, True), (2, 0, True), (8, 100, False), (32, 300, False), (2, 100, False)]
def run(rxgap, dhb, ncmd=300, k=32):
    exe = os.path.join(tempfile.mkdtemp(), 'sim')
    c = subprocess.run(['iverilog', '-g2012', '-o', exe, '-P', 'tb.K=%d' % k, '-P', 'tb.RXGAP=%d' % rxgap, '-P', 'tb.DHB=%d' % dhb, '-P', 'tb.NCMD=%d' % ncmd,
                        os.path.join(F, 'tb_bridge_rate_v1.v'), os.path.join(F, 'jtag_link_v2.v'), os.path.join(F, 'host_bridge_v13.v')], capture_output=True, text=True)
    if c.returncode: return None
    r = subprocess.run(['vvp', exe], capture_output=True, text=True)
    m = re.search(r'passed_on_ok=(\d+) wrong_or_misplaced=(\d+) missing=(-?\d+)', r.stdout)
    return tuple(int(x) for x in m.groups()) if m else None
if __name__ == '__main__':
    bad = 0
    with ThreadPoolExecutor(max_workers=os.cpu_count() or 2) as ex: res = list(ex.map(lambda c: run(c[0], c[1]), CASES))
    for (rg, dhb, must), r in zip(CASES, res):
        ok = r is not None and r[0] == 300 and r[1] == 0 and r[2] == 0
        print('RXGAP=%-3d busy=%-4d clocks (7 gaps = %-4d): %s  %s' % (rg, dhb, 7 * rg, 'all 300 writes arrived' if ok else 'writes ok/wrong/missing = %s' % (r,), 'ok' if ok == must else 'FAIL'))
        bad += (ok != must)
    print('FAILED %d' % bad if bad else 'ALL PASSED'); sys.exit(1 if bad else 0)
