#!/usr/bin/env python3
# v6 (ledger #1835): crc_files_v5 is left as it is; this one fixes how a round that FAILS is shown.  In v4/v5 a round that stopped part-way (the link answered with a wrong marker during the load, #1834) put all the time after the last phase marker into the "readback" row and printed no reason; v6 gives that time to the phase that was running, leaves the later phases at zero, and prints the full failure text and the phase it happened in.  Nothing else changes (options, CRC lines, timing report of the rounds that finished).
"""crc_files_v6.py (ledger #1835): crc_files_v5 with an honest report for a failed round.
Usage as crc_files_v5 (options of v3, --shell, default score_shell_v43):
  nix shell nixpkgs#openocd --command python3 crc_files_v6.py ../docs/manual.html --build ht4s8u32n2i1024d8192
After the report of the rounds, one line for each round that failed:  round N FAILED in the <phase> phase after S s and K scans: <the full text of the error>.
Exit codes as crc_files_v3."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import crc_files_v3 as C3, crc_files_v4 as V4, crc_files_v5 as V5

ZERO = dict(s=0.0, scans=0, out=0, inn=0, cmd=0.0, exch=0.0, sleep=0.0)
NAMES = ('add+checks', 'load', 'wait', 'readback')

class Probe6(V4.Probe):
    """v4's probe with the phases of an unfinished round cut where the round stopped"""
    running = None
    def phases(self, i0):
        seq = {}
        for m in self.marks[i0:]: seq[m[0]] = m               # the last mark with each label
        B = []
        for lab in self.LABELS[:4]:                           # round_start, load_start, load_end, wait_end: stop at the first that did not fire
            if lab not in seq: break
            B.append(seq[lab])
        if not B: self.running = None; return [(n, None) for n in NAMES]
        end = seq.get('round_end') or B[-1]
        B.append(end)                                         # the last phase that started runs to the end of the round (to its last mark if the round never ended)
        out = []
        for i, n in enumerate(NAMES):
            if i + 1 < len(B):
                a, b = B[i], B[i + 1]
                out.append((n, dict(s=b[1] - a[1], scans=b[2] - a[2], out=b[3] - a[3], inn=b[4] - a[4], cmd=b[5] - a[5], exch=b[6] - a[6], sleep=b[7] - a[7])))
            else: out.append((n, dict(ZERO)))
        self.running = NAMES[len(B) - 2]
        return out

class TimedRunner6(V5.TimedRunner5):
    def __init__(self, build, blocks, lw, say=print, probe=None, shell='score_shell_v43'):
        V5.TimedRunner5.__init__(self, build, blocks, lw, say=say, probe=probe or Probe6().install(), shell=shell); self.failed = []
    def run(self, chunks):
        n = len(self.rounds)
        try: return V5.TimedRunner5.run(self, chunks)
        except BaseException as e:
            ph = dict(self.rounds[n][1]) if len(self.rounds) > n else {}
            tot_s = sum(d['s'] for d in ph.values() if d); tot_n = sum(d['scans'] for d in ph.values() if d)
            self.failed.append((n + 1, getattr(self.probe, 'running', None), tot_s, tot_n, '%s: %s' % (type(e).__name__, e))); raise

def report_failures(runner, out=print):
    for n, phase, s, k, msg in getattr(runner, 'failed', []):
        out('round %d FAILED in the %s phase after %.2f s and %d scans: %s' % (n, phase or 'start', s, k, msg))

def main(argv=None, runner_factory=None, out=print):
    argv, shell = V5.split_shell(argv); argv = V4.plan_name(argv); made = []
    def factory(a):
        r = runner_factory(a) if runner_factory else TimedRunner6(a.build, a.blocks, a.lw, say=out, shell=shell)
        made.append(r); return r
    rc = C3.main(argv, runner_factory=factory, out=out)
    for r in made:
        if hasattr(r, 'rounds'): V4.report(r, out)
        report_failures(r, out)
    return rc

if __name__ == '__main__': sys.exit(main())
