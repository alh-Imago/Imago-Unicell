#!/usr/bin/env python3
# v4 (ledger #1832): crc_files_v3 is left as it is; this file runs it unchanged and adds a TIMING REPORT: where the seconds of a run went, per phase and per round, with the number of JTAG scans, the bytes each scan carried, and how the time splits between OpenOCD, the host's own work inside a scan, sleeps and everything else.  Nothing on the card or in the link code is changed: the probe wraps four calls while the script runs (JtagSerial.exchange, OpenOcdScanner.cmd, time.sleep and three list-building functions of scblocks_v7) and puts them back at the end.
"""crc_files_v4.py (ledger #1832): crc_files_v3 plus the timing report.

Why: the first run at a scan window of 128 bytes (#1831) loaded the manual in 33.7 s against 42.4 s at 32 bytes, 1.26 times faster where the link itself should allow about 2.4 times; the run prints only a total, so where the rest of the time sits was not known.

Usage: the same as crc_files_v3 (all its options), from s-core, with openocd on the path:
  nix shell nixpkgs#openocd --command python3 crc_files_v4.py FILE [FILE ...] --build ht4s8u32n2i1024d8192j128
After the usual lines it prints, for each round and for all rounds together, four phases:
  add+checks  the shell's `clear`/`add`, the link check, the card check, the board's version and the plan (everything before the first byte of data is sent)
  load        reset of each block, the window setup and every word of the jobs' data (scblocks's "loaded N words ... in X s")
  wait        start of the blocks and polling until every block says done
  readback    the check of every answer and the second read of the results for the results file
and for each phase: seconds, scans, bytes sent and received per scan, milliseconds per scan, and where its seconds went:
  OpenOCD     time spent waiting on OpenOCD's reply to a scan (its own work and the cable)
  host scan   time inside a scan that is not OpenOCD (the host building the 1,040-bit value and the 32-bit fields, parsing the reply)
  sleeps      time.sleep calls (scblocks sleeps 0.2 s after each block's reset, 0.3 s after the setup, 0.05 s between polls)
  other       the rest (the host's own work between scans)
Exit codes as crc_files_v3."""
import sys, os, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import crc_files_v3 as C3

class Probe:
    """counts scans and times where a run's seconds go.  install() wraps, uninstall() restores; marks name the phase boundaries.  The modules can be given (tests pass stand-ins)."""
    LABELS = ('round_start', 'load_start', 'load_end', 'wait_end', 'round_end')
    def __init__(self, serial_class=None, scanner_class=None, blocks_module=None, time_module=None):
        if serial_class is None: import jtagport_v2; serial_class = jtagport_v2.JtagSerial
        if scanner_class is None: import jtagport; scanner_class = jtagport.OpenOcdScanner
        if blocks_module is None: import scblocks_v7; blocks_module = scblocks_v7
        self.ser, self.scn, self.blk, self.tm = serial_class, scanner_class, blocks_module, time_module or time
        self.scans = self.out = self.inn = 0; self.cmd_s = self.exch_s = self.sleep_s = 0.0
        self.marks = []; self.saved = []
    def snap(self): return (time.perf_counter(), self.scans, self.out, self.inn, self.cmd_s, self.exch_s, self.sleep_s)
    def mark(self, label): self.marks.append((label,) + self.snap())
    def _wrap(self, obj, name, make):
        orig = getattr(obj, name); self.saved.append((obj, name, orig)); setattr(obj, name, make(orig))
    def install(self):
        P = self
        def mk_exchange(orig):
            def exchange(s):
                n0, r0, t0 = len(s.txq), len(s.rxq), time.perf_counter()
                try: return orig(s)
                finally:
                    P.exch_s += time.perf_counter() - t0; P.scans += 1; P.out += n0 - len(s.txq); P.inn += len(s.rxq) - r0
            return exchange
        def mk_cmd(orig):
            def cmd(s, c):
                t0 = time.perf_counter()
                try: return orig(s, c)
                finally: P.cmd_s += time.perf_counter() - t0
            return cmd
        def mk_sleep(orig):
            def sleep(x):
                t0 = time.perf_counter()
                try: return orig(x)
                finally: P.sleep_s += time.perf_counter() - t0
            return sleep
        def mk_marker(label):
            def mk(orig):
                def f(*a, **k): P.mark(label); return orig(*a, **k)
                return f
            return mk
        self._wrap(self.ser, 'exchange', mk_exchange); self._wrap(self.scn, 'cmd', mk_cmd); self._wrap(self.tm, 'sleep', mk_sleep)
        self._wrap(self.blk, 'cmds_setup', mk_marker('load_start')); self._wrap(self.blk, 'cmds_start', mk_marker('load_end')); self._wrap(self.blk, 'verify_all', mk_marker('wait_end'))
        return self
    def uninstall(self):
        for obj, name, orig in reversed(self.saved): setattr(obj, name, orig)
        self.saved = []
    def phases(self, i0):
        """the four phases of the round whose marks start at index i0 of self.marks -> list of (name, dict); a phase whose marker did not fire has zero length"""
        seq = {}
        for m in self.marks[i0:]: seq[m[0]] = m          # the last mark with each label
        pts, last = [], None
        for lab in self.LABELS:
            m = seq.get(lab) or last
            pts.append(m); last = m
        names = ('add+checks', 'load', 'wait', 'readback'); out = []
        for n, a, b in zip(names, pts, pts[1:]):
            if a is None or b is None: out.append((n, None)); continue
            d = dict(s=b[1] - a[1], scans=b[2] - a[2], out=b[3] - a[3], inn=b[4] - a[4], cmd=b[5] - a[5], exch=b[6] - a[6], sleep=b[7] - a[7]); out.append((n, d))
        return out

def add_up(rounds):
    tot = {}
    for ph in rounds:
        for n, d in ph:
            if d is None: continue
            t = tot.setdefault(n, dict(s=0.0, scans=0, out=0, inn=0, cmd=0.0, exch=0.0, sleep=0.0))
            for k in t: t[k] += d[k]
    return [(n, tot[n]) for n in ('add+checks', 'load', 'wait', 'readback') if n in tot]

def table(phases, title, out):
    out(title)
    out('  %-11s %7s %7s %9s %9s %8s | %8s %9s %8s %8s' % ('phase', 'seconds', 'scans', 'B out/scan', 'B in/scan', 'ms/scan', 'OpenOCD', 'host scan', 'sleeps', 'other'))
    ts = tc = 0.0; tot = dict(s=0.0, scans=0, out=0, inn=0, cmd=0.0, exch=0.0, sleep=0.0)
    for n, d in phases:
        sc = d['scans']; host = d['exch'] - d['cmd']; other = d['s'] - d['exch'] - d['sleep']
        out('  %-11s %7.2f %7d %9.1f %9.1f %8.3f | %8.2f %9.2f %8.2f %8.2f' % (n, d['s'], sc, d['out'] / sc if sc else 0, d['inn'] / sc if sc else 0, 1000 * d['exch'] / sc if sc else 0, d['cmd'], host, d['sleep'], other))
        for k in tot: tot[k] += d[k]
    d = tot; sc = d['scans']
    out('  %-11s %7.2f %7d %9.1f %9.1f %8.3f | %8.2f %9.2f %8.2f %8.2f' % ('all', d['s'], sc, d['out'] / sc if sc else 0, d['inn'] / sc if sc else 0, 1000 * d['exch'] / sc if sc else 0, d['cmd'], d['exch'] - d['cmd'], d['sleep'], d['s'] - d['exch'] - d['sleep']))

class TimedRunner(C3.CardRunner):
    """crc_files_v3's CardRunner with the probe marks around each round"""
    def __init__(self, build, blocks, lw, say=print, probe=None):
        C3.CardRunner.__init__(self, build, blocks, lw, say=say); self.probe = probe or Probe().install(); self.rounds = []
    def run(self, chunks):
        i0 = len(self.probe.marks); self.probe.mark('round_start')
        try: return C3.CardRunner.run(self, chunks)
        finally:
            self.probe.mark('round_end'); self.rounds.append((len(chunks), self.probe.phases(i0)))
    def release(self):
        C3.CardRunner.release(self); self.probe.uninstall()

def report(runner, out=print):
    if not runner.rounds: return
    out('')
    out('TIMING REPORT (ledger #1832): %d round(s); phases as in the docstring of crc_files_v4.py' % len(runner.rounds))
    for i, (jobs, ph) in enumerate(runner.rounds, 1):
        if len(runner.rounds) <= 6 or i <= 2 or i == len(runner.rounds): table(ph, 'round %d (%d jobs)' % (i, jobs), out)
    table(add_up([ph for _, ph in runner.rounds]), 'all %d round(s)' % len(runner.rounds), out)

def plan_name(argv):
    """crc_files_v3's --plan reads the shared RAM size from a build name that ENDS in d<N>; a name ending in j<K> (the scan window) gave it no match and so a plan on 256 words.  For --plan only, v4 drops the window suffix from the --build value (the window changes nothing in the plan)."""
    import re
    argv = list(argv if argv is not None else sys.argv[1:])
    if '--plan' not in argv: return argv
    for i, x in enumerate(argv):
        if x == '--build' and i + 1 < len(argv): argv[i + 1] = re.sub(r'j\d+$', '', argv[i + 1])
        elif x.startswith('--build='): argv[i] = re.sub(r'j\d+$', '', x)
    return argv

def main(argv=None, runner_factory=None, out=print):
    made = []
    argv = plan_name(argv)
    def factory(a):
        r = runner_factory(a) if runner_factory else TimedRunner(a.build, a.blocks, a.lw, say=out)
        made.append(r); return r
    rc = C3.main(argv, runner_factory=factory, out=out)
    for r in made:
        if hasattr(r, 'rounds'): report(r, out)
    return rc

if __name__ == '__main__': sys.exit(main())
