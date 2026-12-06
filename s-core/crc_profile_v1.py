#!/usr/bin/env python3
"""crc_profile_v1.py (ledger #1848): where does the Python time of the add+checks phase go, and why is round 1 about 2 s slower than rounds 2 and 3 (3.4 s against 1.3 s in #1845)?
Runs crc_files_v10 exactly as it is (same shell, same card, same report) and, in addition, runs Python's cProfile from the start of each round to the start of its load (the add+checks phase), then prints, after the normal report:
  - for round 1 and round 2: the slowest functions of that phase by cumulative time (the rows are the project's own files and the standard library; CALLS, own seconds, cumulative seconds),
  - ROUND 1 MINUS ROUND 2: the functions whose cumulative time in round 1 is the most above round 2's (this is where the extra seconds are).
cProfile makes Python code slower (about 2 to 3 times), so use the seconds to rank, not to add up: the phase's wall time is in the normal report.  The profile covers the phase's own Python and also its sleeps (shown as time.sleep or {built-in method time.sleep}) and the link scans inside it.
Usage as crc_files_v10 (run it after `load`, it needs the card):
  nix shell nixpkgs#openocd --command python3 crc_profile_v1.py ../docs/manual.html --build ht4s8u32n2i1024d8192j128
Extra options: --top N (rows per table, default 14).  Exit codes as crc_files_v3."""
import sys, os, cProfile, pstats
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import crc_files_v3 as C3, crc_files_v4 as V4, crc_files_v5 as V5, crc_files_v6 as V6, crc_files_v7 as V7, crc_files_v10 as V10

class ProfProbe(V10.Probe10):
    """Probe10 that also profiles the add+checks phase of every round (from the round_start mark to the load_start mark)"""
    def __init__(self, *a, **kw):
        V10.Probe10.__init__(self, *a, **kw); self.profiles = []; self._cur = None
    def mark(self, label):
        V10.Probe10.mark(self, label)
        if label == 'round_start':
            if self._cur is not None: self._cur.disable()
            self._cur = cProfile.Profile(); self._cur.enable()
        elif label == 'load_start' and self._cur is not None:
            self._cur.disable(); self.profiles.append(self._cur); self._cur = None
    def uninstall(self):
        if self._cur is not None: self._cur.disable(); self._cur = None
        V10.Probe10.uninstall(self)

def table(profile):
    """-> {(file, line, name): (calls, own seconds, cumulative seconds)} for a cProfile.Profile"""
    st = pstats.Stats(profile).stats; out = {}
    for (f, l, n), (cc, nc, tt, ct, _c) in st.items(): out[(f, l, n)] = (nc, tt, ct)
    return out

def short(key):
    f, l, n = key
    f = os.path.basename(f) if f not in ('~', '') else '~'
    return '%s:%s %s' % (f, l, n) if f != '~' else n

def top_table(tab, top):
    rows = sorted(tab.items(), key=lambda kv: -kv[1][2])
    return ['%7s %9s %9s  %s' % ('calls', 'own s', 'cum s', 'function')] + ['%7d %9.3f %9.3f  %s' % (c, own, cum, short(k)) for k, (c, own, cum) in rows[:top]]

def diff_table(t1, t2, top):
    keys = set(t1) | set(t2); rows = []
    for k in keys:
        a = t1.get(k, (0, 0.0, 0.0)); b = t2.get(k, (0, 0.0, 0.0)); rows.append((a[2] - b[2], k, a, b))
    rows.sort(key=lambda r: -r[0])
    return ['%9s %9s %9s %7s %7s  %s' % ('extra s', 'round 1', 'round 2', 'calls 1', 'calls 2', 'function')] + ['%9.3f %9.3f %9.3f %7d %7d  %s' % (d, a[2], b[2], a[0], b[0], short(k)) for d, k, a, b in rows[:top]]

def profile_report(profiles, out, top=14):
    if not profiles: out('PROFILE: no round was profiled'); return
    tabs = [table(p) for p in profiles]
    for i in (0, 1):
        if i < len(tabs):
            out('PROFILE of the add+checks phase, round %d (cProfile, about 2 to 3 times slower than real; rank, do not add):' % (i + 1))
            for l in top_table(tabs[i], top): out('  ' + l)
    if len(tabs) > 1:
        out('ROUND 1 MINUS ROUND 2 (cumulative seconds; the largest are where round 1 spends its extra time):')
        for l in diff_table(tabs[0], tabs[1], top): out('  ' + l)

def main(argv=None, runner_factory=None, out=print):
    argv = list(argv if argv is not None else sys.argv[1:]); top = 14
    if '--top' in argv:
        i = argv.index('--top'); top = int(argv[i + 1]); del argv[i:i + 2]
    asked = any(x == '--shell' or x.startswith('--shell=') for x in argv)
    argv, shell = V5.split_shell(argv); shell = shell if asked else 'score_shell_v46'; argv = V4.plan_name(argv); made = []
    out(V7.describe()); out('waits: ' + V10.waits())
    def factory(a):
        r = runner_factory(a) if runner_factory else V10.TimedRunner10(a.build, a.blocks, a.lw, say=out, shell=shell, probe=ProfProbe().install())
        made.append(r); return r
    rc = C3.main(argv, runner_factory=factory, out=out)
    for r in made:
        if hasattr(r, 'rounds'): V4.report(r, out)
        V6.report_failures(r, out)
        if hasattr(r, 'probe') and hasattr(r.probe, 'profiles'): profile_report(r.probe.profiles, out, top)
    return rc

if __name__ == '__main__': sys.exit(main())
