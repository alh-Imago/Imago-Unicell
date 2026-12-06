#!/usr/bin/env python3
"""sleep_sweep_v1.py (ledger #1847): how short can the fixed waits of a run be?  Runs crc_files_v10 on the card for a list of wait settings, from the proven one downwards, REPS times each, and prints one line per run: the settings, the total seconds, the seconds of the add+checks and load phases, and MATCH or what went wrong.  It STOPS at the first run that is not an ALL MATCH, so the card is not hammered after a failure.  Run it once, after `load`, inside nix shell:
  nix shell nixpkgs#openocd --command python3 sleep_sweep_v1.py ../docs/manual.html --build ht4s8u32n2i1024d8192j128
Settings (reset wait, setup wait, flush wait; seconds): 0.2/0.3/0.2 (as now), 0.1/0.15/0.1, 0.05/0.05/0.05, 0.02/0.02/0.02, 0/0/0.  Options: --reps N (default 2), --steps a,b,c;d,e,f;... to give your own list.  The wait that is safe is the smallest one with ALL MATCH in every repeat; keep a margin above it (a wait that matches twice can still fail one run in a hundred: a lost byte shows as a wrong CRC or a missing answer, not as a crash).  If a run fails the card may need power-off and `load` before anything else.  Needs crc_files_v10.py (shell v46, scblocks_v9)."""
import sys, os, re, subprocess, time
HERE = os.path.dirname(os.path.abspath(__file__))
STEPS = [(0.2, 0.3, 0.2), (0.1, 0.15, 0.1), (0.05, 0.05, 0.05), (0.02, 0.02, 0.02), (0.0, 0.0, 0.0)]

def parse_steps(text):
    out = []
    for part in text.split(';'):
        v = [float(x) for x in part.split(',')]
        if len(v) != 3 or any(x < 0 or x > 5 for x in v): raise ValueError('a step is three waits from 0 to 5 seconds: %r' % part)
        out.append(tuple(v))
    return out

def summarize(text):
    """-> dict(ok, total, add, load, why) from the output of crc_files_v10"""
    d = dict(ok=False, total=None, add=None, load=None, why='')
    m = re.search(r'([\d.]+) s total .*?ALL MATCH', text)
    if m: d['ok'] = True; d['total'] = float(m.group(1))
    tail = text.split('all 4 round(s)')[-1] if 'all 4 round(s)' in text else ''
    for key, name in (('add', 'add+checks'), ('load', 'load')):
        mm = re.search(r'^\s*%s\s+([\d.]+)' % re.escape(name), tail, re.M)
        if mm: d[key] = float(mm.group(1))
    if not d['ok']:
        mm = re.search(r'round \d+ FAILED.*', text)
        d['why'] = (mm.group(0) if mm else (text.strip().split('\n')[-1] if text.strip() else 'no output'))[:300]
    return d

def run_one(args, steps_env, python=sys.executable):
    env = dict(os.environ, SCORE_RESET_WAIT=str(steps_env[0]), SCORE_SETUP_WAIT=str(steps_env[1]), SCORE_FLUSH_WAIT=str(steps_env[2]))
    r = subprocess.run([python, os.path.join(HERE, 'crc_files_v10.py')] + args, capture_output=True, text=True, env=env)
    return r.stdout + r.stderr

def main(argv=None, runner=run_one, out=print):
    argv = list(argv if argv is not None else sys.argv[1:]); reps = 2; steps = STEPS; rest = []; i = 0
    while i < len(argv):
        if argv[i] == '--reps' and i + 1 < len(argv): reps = int(argv[i + 1]); i += 2; continue
        if argv[i] == '--steps' and i + 1 < len(argv): steps = parse_steps(argv[i + 1]); i += 2; continue
        rest.append(argv[i]); i += 1
    if not rest: out('usage: sleep_sweep_v1.py FILE --build NAME [--reps N] [--steps r,s,f;r,s,f]'); return 2
    out('%-22s %-4s %8s %8s %8s  %s' % ('reset/setup/flush s', 'run', 'total s', 'add s', 'load s', 'result'))
    for st in steps:
        for k in range(reps):
            d = summarize(runner(rest, st))
            out('%-22s %-4d %8s %8s %8s  %s' % ('%g/%g/%g' % st, k + 1, d['total'] if d['ok'] else '-', d['add'] if d['add'] is not None else '-', d['load'] if d['load'] is not None else '-', 'ALL MATCH' if d['ok'] else 'FAILED: ' + d['why']))
            if not d['ok']:
                out('stopped at the first failure; the settings above this line are the ones that matched. Power the card off and on and `load` before using it again.'); return 1
    out('every setting matched in every run (that is not proof of safety: keep a margin above the smallest one)'); return 0

if __name__ == '__main__': sys.exit(main())
