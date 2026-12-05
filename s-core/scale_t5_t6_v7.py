#!/usr/bin/env python3
"""scale_t5_t6_v7.py (ledger #1827): scale_t5_t6_v6.py (left as it is) with the window limit raised from 4096 to 8192 words (the d8192 build, sc_sys_v31) and the default shell score_shell_v41; v6 refused --dsh 8192.  Nothing else changed.
(Old header of v6:) scale_t5_t6_v6.py (ledger #1806): scale_t5_t6_v5.py (left as it is) with the SHELL named: the rig of scale_t1_t2_v4.py starts `score_shell_v37` when it is given no shell, and v37 uses score_store_v4, which does not carry a build's shared RAM size into the shell settings, so its `plan` always plans with 256 words (its `run` asks the card, 4,096, which is why T5 and the answers were right).  That showed in T6 as batches never above 256 shared words (#1805).  v6 starts `score_shell_v39` (option `--shell`, default score_shell_v39) so `plan` and `run` use the build's own 4,096.  Nothing else changed.  scale_t5_t6_v5.py (ledger #1805): scale_t5_t6_v4.py (left as it is) with one correction: v4 printed the shared RAM size of its own setting ("of 4096") after each batch in the packing line of T6, not the size the shell's plan names, so it could not show what the planner really packed against; v5 reads the size from the plan text ("shared N/M words") and prints that M.  Nothing else changed.  scale_t5_t6_v4.py (ledger #1804): scale_t5_t6_v3.py (left as it is) with the window taken from the build: v3 had the 256-word shared RAM written into it (sizes up to 124 words, "125 must be refused", "of 256"), which is wrong for a build with a bigger shared RAM (the 125-word job would NOT be refused and T5b would report a fault that is not one).  v4 reads the shared RAM words from the build name (the d suffix, default 256) or `--dsh WORDS`; the largest element-wise job is (dsh-8)//2 words (8 header words + data + as much output); the sizes are 1, 2, 31, 64, 100, 123, 124 for 256 as before, and for a bigger window also 4 sizes up to that largest one; T5b asks for one word more.  Everything else as v3.  scale_t5_t6_v3.py (ledger #1781): scale_t5_t6_v2.py (left as it is) with one addition: `--blocks N` (default 4 as before) for an 8-block build; it imports scale_t1_t2_v4.  scale_t5_t6_v2.py (ledger #1778): scale_t5_t6_v1.py (left as it is) with two corrections.  (1) A run with a wrong or refused job ends with a failure code and the shell counts an error; v1 called every such run NO ANSWER, so the refusal of T5c (which the card did correctly: status 2, n_out 0, the other 3 jobs right) was reported as FAULT FOUND.  v2 reads "N of M jobs correct" from the run's text: wrong is WRONG, and NO ANSWER only when that line is missing.  (2) v1 said scblocks does not read the status word; it does, and prints it in "job N (kind): status S n_out K (want ...)".  scale_t5_t6_v1.py (ledger #1777): scale tests T5 (big results) and T6 (full batches) of USAGE_MANUAL_AND_SCALE_TESTS_PLAN_v1.md, through the shell's own `run` (score_shell_v37), the same way as scale_t1_t2_v2.py.
T5 big results   (a) jobs whose answer is as long as their data (vgain, vprefix, vscale, vxor) at 1, 2, 31, 64, 100, 123 and 124 words, one job of each kind per run on the 4 blocks, random 32-bit data: every answer must be the right length and correct.
                 124 words is the largest that fits: the window is 8 + data + answer = 256 words, all of one block's shared RAM (measured by the planner: "shared 256/256 words").  (b) one word more (125 words, a window of 258) must be refused by the host planner
                 ("cannot fit"), nothing run.  (c) a job given too little room for its answer (`out=5` on a 10-word vprefix): the card's program must refuse it (status 2, nothing written) and the other jobs in the same run must still be correct.  After (b) and (c)
                 a good run must still give every answer correct (nothing was damaged).  The refused job shows as "job 0 (vprefix): status 2 n_out 0 (want ...)" in the list of wrong jobs; v2 also requires status 2 and n_out 0 for it.
T6 full batches  R rounds (default 5), each a different random mix of N jobs (default 40) of the kinds vsum vscale vgain vprefix vmax vmin vxor vcount crc32, 3 to 60 data words each, random data and arguments, on the 4 blocks: the shell plans them (the packing report is
                 printed and logged: batches, shared words used) and runs them (in waves if they do not fit one run); every answer is compared with the Python answer by the shell.
A run that gives no answer (the link failed) is NO ANSWER, not wrong.  Needs the build loaded (`load ht4s8u32n2i1024`).
  nix shell nixpkgs#openocd --command python3 scale_t5_t6_v3.py t5 [--seed 5] [--log t5.log] [--dry]
  nix shell nixpkgs#openocd --command python3 scale_t5_t6_v3.py t6 [--rounds 5] [--jobs 40] [--seed 6] [--log t6.log] [--dry]
One RESULT line; exit 0 all good, 1 a wrong answer or a refusal that did not behave, 2 refused to start, 3 some runs gave no answer (and nothing wrong)."""
import sys, os, re, json, time, random, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import scale_t1_t2_v5 as T
import score_pick_v9 as P

LONG = [('vgain', 200), ('vprefix', 0), ('vscale', 3), ('vxor', 255)]        # (kind, arg): answer as long as the data
SIZES = [1, 2, 31, 64, 100, 123, 124]
MAXFIT = 124                                                                   # 8 + 124 + 124 = 256 words
DSH = 256
PLANNED_DSH = set()                                                            # the sizes the shell's plan named (v5)


def set_window(dsh):
    """the sizes of T5 for a shared RAM of dsh words per block: the largest element-wise job is (dsh-8)//2 words (8 header words + data + an answer as long)"""
    global SIZES, MAXFIT, DSH
    DSH = dsh; MAXFIT = (dsh - 8) // 2
    SIZES = [1, 2, 31, 64, 100, 123, 124] if dsh == 256 else sorted({1, 2, 31, 64, 100, MAXFIT // 8, MAXFIT // 4, MAXFIT // 2, MAXFIT - 1, MAXFIT})
    return SIZES, MAXFIT
MIX = [('vsum', 0), ('vscale', 3), ('vgain', 200), ('vprefix', 0), ('vmax', 0), ('vmin', 0), ('vxor', 255), ('vcount', 1000), ('crc32', 0)]
SAME = {'vgain', 'vprefix', 'vscale', 'vxor'}


def nums(rng, n): return ' '.join(str(rng.getrandbits(32)) for _ in range(n))


def run_lines(rig, lines):
    """-> dict(status ok|wrong|noanswer, correct, total, bad=[(job, text)], answers=[tuples], text, seconds)"""
    for l in lines:
        o, e, _ = rig.do(l)
        if e: return dict(status='setup', text=o, correct=None, total=None, bad=[], answers=[], seconds=0.0, slowest=None)
    t0 = time.time(); text, errs, runs = rig.do('run'); dt = time.time() - t0
    r = dict(text=text, seconds=dt, correct=None, total=None, bad=[], answers=[], slowest=None)
    m = re.search(r'(\d+) of (\d+) jobs correct', text)
    if not m: r['status'] = 'noanswer'; return r
    ck = [int(x) for x in re.findall(r'(\d+) clocks = ', text)]; rl = dict(correct=int(m.group(1)), total=int(m.group(2)))
    r.update(correct=rl['correct'], total=rl['total'], slowest=max(ck) if ck else None)
    r['bad'] = [(int(m.group(1)), m.group(2) + ': ' + m.group(3)) for m in re.finditer(r'^\s+job (\d+) \((\w+)\): (.*)$', text, re.M)]
    try: res = json.load(open(rig.sh.set['out'])); r['answers'] = [(x['job'], tuple(x['result'])) for x in sorted(res, key=lambda x: x['job'])]
    except (OSError, ValueError, KeyError): r['status'] = 'noanswer'; return r
    r['status'] = 'ok' if rl['correct'] == rl['total'] else 'wrong'; return r


def long_lines(rng, n, kinds=LONG):
    return ['clear'] + ['add %s %s%s' % (k, nums(rng, n), (' arg=%d' % a) if a else '') for k, a in kinds]


def t5(rig, seed, put=print):
    rng = random.Random(seed); out = dict(a=[], b=None, c=None, follow=[], wrong=0, noanswer=0, setup=0)
    for n in SIZES:
        r = run_lines(rig, long_lines(rng, n)); note = ''
        if r['status'] == 'noanswer': out['noanswer'] += 1; note = 'NO ANSWER: ' + ' | '.join(l for l in r['text'].split('\n') if 'error' in l.lower())[:160]
        elif r['status'] == 'setup': out['setup'] += 1; note = 'SETUP FAILED: ' + r['text'].strip()[-160:]
        else:
            lens = [len(a) for _, a in r['answers']]; right = all(L == n for L in lens) and len(lens) == len(LONG)
            if r['status'] == 'wrong' or not right: out['wrong'] += 1; note = 'WRONG: %s of %s correct, answer lengths %s (expected %d each)' % (r['correct'], r['total'], lens, n)
        put('T5a %3d words x %d kinds: %s%s  %.1f s' % (n, len(LONG), ('%s of %s correct, slowest block %s clocks' % (r['correct'], r['total'], r['slowest'])) if r['correct'] is not None else '', ('  ' + note) if note else '', r['seconds']))
        out['a'].append((n, r['status'], note))
    # (b) one word over the window: the host planner must refuse
    r = run_lines(rig, ['clear', 'add vprefix %s' % nums(rng, MAXFIT + 1)])
    refused = r['status'] == 'noanswer' and 'cannot fit' in r['text']; out['b'] = refused
    put('T5b %d words (window %d): %s  %.1f s' % (MAXFIT + 1, 8 + 2 * (MAXFIT + 1), 'refused by the planner: ' + ' '.join(re.findall(r'task 0[^\n]*', r['text'])[:1])[:150] if refused else 'NOT REFUSED as expected: status %s, text %r' % (r['status'], r['text'].strip()[-160:]), r['seconds']))
    g = run_lines(rig, long_lines(rng, 31)); okb = g['status'] == 'ok'; out['follow'].append(okb); put('  good run after (b): %s' % ('4 of 4 correct' if okb else 'NOT OK: %s %s' % (g['status'], g['text'].strip()[-120:])))
    # (c) too little room for the answer: the card refuses that job, the others must be right
    cl = ['clear', 'add vprefix %s out=5' % nums(rng, 10), 'add vsum %s' % nums(rng, 6), 'add vgain %s arg=200' % nums(rng, 20), 'add vxor %s arg=255' % nums(rng, 12)]
    r = run_lines(rig, cl); badjobs = [j for j, _ in r['bad']]
    okc = r['status'] == 'wrong' and badjobs == [0] and r['correct'] == r['total'] - 1 and bool(re.search(r'job 0 \(vprefix\): status 2 n_out 0', r['text'])); out['c'] = okc
    put('T5c job 0 given 5 words of room for a 10-word answer: %s  %.1f s' % ('refused as expected: only job 0 is reported wrong (%s), the other %s are correct' % (r['bad'][0][1][:90], r['correct']) if okc else
        'NOT AS EXPECTED: status %s, %s of %s correct, wrong jobs %s, text %r' % (r['status'], r['correct'], r['total'], badjobs, r['text'].strip()[-200:]), r['seconds']))
    g = run_lines(rig, long_lines(rng, 31)); okc2 = g['status'] == 'ok'; out['follow'].append(okc2); put('  good run after (c): %s' % ('4 of 4 correct' if okc2 else 'NOT OK: %s %s' % (g['status'], g['text'].strip()[-120:])))
    return out


def packing(plan_text):
    """the shell's `plan` text -> [(block, jobs, [shared words of each batch])]"""
    out = []
    for l in plan_text.split('\n'):
        m = re.match(r'^block (\d+): (\d+) jobs', l)
        if m: out.append((int(m.group(1)), int(m.group(2)), []))
        m = re.match(r'^\s+batch \d+: +\d+ jobs.*shared (\d+)/(\d+) words', l)
        if m and out: out[-1][2].append(int(m.group(1))); PLANNED_DSH.add(int(m.group(2)))
    return out


def mix_lines(rng, njobs):
    lines = ['clear']
    for _ in range(njobs):
        k, a = rng.choice(MIX); n = rng.randint(3, 60) if k != 'crc32' else rng.randint(4, 40)
        arg = a if k in ('vsum', 'vmax', 'vmin', 'crc32') else rng.randint(1, 255) if k in ('vgain', 'vxor') else rng.randint(1, 9) if k == 'vscale' else rng.getrandbits(31)
        lines.append('add %s %s%s' % (k, nums(rng, n), (' arg=%d' % arg) if a or k in ('vgain', 'vscale', 'vxor', 'vcount') else ''))
    return lines


def t6(rig, rounds, njobs, seed, put=print):
    out = dict(rows=[], wrong=0, noanswer=0, setup=0, jobs=0, correct=0)
    for rd in range(1, rounds + 1):
        rng = random.Random(seed * 1000 + rd); lines = mix_lines(rng, njobs)
        for l in lines:
            o, e, _ = rig.do(l)
            if e: out['setup'] += 1; put('round %d: SETUP FAILED at %r: %s' % (rd, l[:40], o.strip()[-120:])); break
        else:
            po, pe, _ = rig.do('plan'); blocks = packing(po); batches = [b for blk in blocks for b in blk[2]]
            rpt = '; '.join('block %d: %d jobs in %d batches (shared words %s of %s)' % (b, j, len(sh), ' '.join(str(x) for x in sh), '/'.join(str(x) for x in sorted(PLANNED_DSH)) or '?') for b, j, sh in blocks)
            r = run_lines(rig, []); waves = re.search(r'(\d+) waves?', r['text']); note = ''
            if r['status'] == 'noanswer': out['noanswer'] += 1; note = 'NO ANSWER: ' + ' | '.join(l for l in r['text'].split('\n') if 'error' in l.lower())[:160]
            else:
                out['jobs'] += r['total'] or 0; out['correct'] += r['correct'] or 0
                if r['status'] == 'wrong': out['wrong'] += 1; note = 'WRONG: ' + '; '.join('job %d %s' % b for b in r['bad'][:4])
            put('round %d of %d: %d jobs, %d batches%s: %s%s  %.1f s' % (rd, rounds, njobs, len(batches), (', ' + waves.group(0)) if waves else '', ('%s of %s correct, slowest block %s clocks' % (r['correct'], r['total'], r['slowest'])) if r['correct'] is not None else '', ('  ' + note) if note else '', r['seconds']))
            put('   packing: ' + (rpt or 'no batch lines in the plan: ' + po.strip()[-100:])); out['rows'].append((rd, r['status'], len(batches)))
    return out


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0]); ap.add_argument('test', choices=['t5', 't6']); ap.add_argument('--seed', type=int); ap.add_argument('--rounds', type=int, default=5); ap.add_argument('--jobs', type=int, default=40)
    ap.add_argument('--build', default='ht4s8u32n2i1024'); ap.add_argument('--blocks', type=int, default=4); ap.add_argument('--dsh', type=int); ap.add_argument('--shell', default='score_shell_v41', help='the shell module the rig drives (default score_shell_v41)'); ap.add_argument('--log'); ap.add_argument('--dry', action='store_true'); a = ap.parse_args(argv)
    m = P.parse_name(a.build); dsh = a.dsh or (m['dsh'] if m and m.get('dsh') else 256)
    if dsh < 32 or dsh > 8192 or dsh & (dsh - 1): print('RESULT: refused: --dsh must be a power of two from 32 to 8192'); return 2
    set_window(dsh)
    seed = a.seed if a.seed is not None else (5 if a.test == 't5' else 6)
    if a.rounds < 1 or a.rounds > 100 or a.jobs < 1 or a.jobs > 200: print('RESULT: refused: rounds must be 1 to 100 and jobs 1 to 200'); return 2
    print('JTAG clock: ' + T.jtag_clock()); print('shared RAM %d words per block: the largest element-wise job is %d words' % (DSH, MAXFIT))
    def put(s):
        print(s)
        if a.log: open(a.log, 'a').write(s + '\n')
    if a.dry:
        if a.test == 't5': print('T5: sizes %s words x kinds %s; then %d words (must be refused), then a job with too little output room; seed %d' % (SIZES, [k for k, _ in LONG], MAXFIT + 1, seed))
        else: print('T6: %d rounds of %d random jobs (kinds %s), 3 to 60 words each, seed %d; the plan (packing) is printed each round' % (a.rounds, a.jobs, [k for k, _ in MIX], seed)); print('first round, first lines:'); [print('  ' + l[:100]) for l in mix_lines(random.Random(seed * 1000 + 1), min(a.jobs, 4))]
        print('RESULT: dry run, nothing sent to the card'); return 0
    try: import importlib; rig = T.Rig(shell_module=importlib.import_module(a.shell), build=a.build, blocks=a.blocks); rig.prepare_basic = None
    except Exception as e: print('RESULT: refused: the shell could not start: %s: %s' % (type(e).__name__, e)); return 2
    for l in ['use ' + a.build, 'set blocks %d' % a.blocks, 'set lw 0']:
        o, e, _ = rig.do(l)
        if e: print('RESULT: stopped: setting up %r failed: %s' % (l, o.strip()[-200:])); return 2
    t0 = time.time()
    if a.test == 't5':
        o = t5(rig, seed, put); bad = o['wrong'] or not o['b'] or not o['c'] or not all(o['follow']) or o['setup']; part = o['noanswer']
        msg = 'long answers correct at every size up to %d words, one word more refused, a job without room refused, nothing damaged afterwards' % MAXFIT
    else:
        o = t6(rig, a.rounds, a.jobs, seed, put); bad = o['wrong'] or o['setup']; part = o['noanswer']
        msg = 'every answer correct in %d rounds (%d jobs)' % (a.rounds, o['jobs'])
    print('RESULT: %s  (%.0f s; JTAG clock %s)' % (msg if not bad and not part else ('FAULT FOUND' if bad else 'no wrong answer, but %d run(s) gave no answer' % part), time.time() - t0, T.jtag_clock()))
    return 1 if bad else (3 if part else 0)


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
