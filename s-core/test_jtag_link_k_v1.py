#!/usr/bin/env python3
"""test_jtag_link_k_v1.py (ledger #1824): jtag_link_v2 with a bigger window K, a smaller RXGAP and a bigger FIFO (FAW), hammered by the stress bench (host rules of jtagport.py, consumer one byte per RXGAP clocks).
Prints one line per configuration: bytes sent, received, in-order breaks. A configuration passes when received == sent and breaks == 0.  `--show` prints every line without judging the ones marked as expected to lose."""
import subprocess, sys, os, re, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); F = os.path.join(HERE, 'fpga')
# (K, RXGAP, FAW, GAP clocks between scans, must_pass)
CASES = [(32, 512, 9, 0, True), (32, 512, 9, 3000, True), (128, 512, 10, 0, True), (128, 32, 10, 0, True), (128, 8, 10, 0, True), (128, 2, 10, 0, True), (128, 8, 10, 5000, True),
         (255, 8, 11, 0, True), (255, 512, 11, 0, True), (64, 8, 9, 0, True), (128, 512, 8, 0, False)]
# K = 256 is not a case: the count field of the scan word is bits [7:0] (0..255) and bit 8 is the ack bit, so a window of 256 cannot be written (the bench hangs); K = 255 is the largest.
# (128, 512, 8) is expected to lose bytes: a 256-byte FIFO cannot hold the 3K + 2 = 386 bytes the receive side keeps free.
def run(k, gap_rx, faw, gap, total=4096):
    d = tempfile.mkdtemp(); exe = os.path.join(d, 'sim')
    c = subprocess.run(['iverilog', '-g2012', '-o', exe, '-P', 'tb.K=%d' % k, '-P', 'tb.RXGAP=%d' % gap_rx, '-P', 'tb.FAW=%d' % faw, os.path.join(F, 'tb_jtag_link_stress_v2.v'), os.path.join(F, 'jtag_link_v2.v')], capture_output=True, text=True)
    if c.returncode: return None, c.stderr[-400:]
    r = subprocess.run(['vvp', exe, '+GAP=%d' % gap, '+TOTAL=%d' % total], capture_output=True, text=True)
    m = re.search(r'scans=(\d+) sent=(\d+) received=(\d+) in-order-breaks=(\d+)', r.stdout)
    return (tuple(int(x) for x in m.groups()) if m else None), r.stdout[-300:]
if __name__ == '__main__':
    bad = 0
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=os.cpu_count() or 2) as ex: results = list(ex.map(lambda c: run(*c[:4], total=(2048 if c[1] >= 256 else 8192)), CASES))
    for (k, rg, faw, gap, must), (res, txt) in zip(CASES, results):
        if res is None: print('K=%d RXGAP=%d FAW=%d: no result: %s' % (k, rg, faw, txt.strip())); bad += must; continue
        scans, sent, got, brk = res; ok = (got == sent and brk == 0)
        print('K=%-3d RXGAP=%-3d FAW=%-2d GAP=%-5d scans=%-4d sent=%d received=%d breaks=%d  %s' % (k, rg, faw, gap, scans, sent, got, brk, 'ok' if ok else ('LOSS (expected)' if not must else 'FAIL')))
        bad += (must and not ok)
    print('FAILED %d' % bad if bad else 'ALL PASSED'); sys.exit(1 if bad else 0)
