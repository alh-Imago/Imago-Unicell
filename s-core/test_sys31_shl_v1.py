"""test_sys31_shl_v1.py (ledger #1811): gate for sc_sys_v31, the shared-window checks rewritten as 'word index below the select bit < window length' so that the shared RAM can be 2^(SHL-1) words.
Pool-level simulation (tb_sys31.v, iverilog).  For each configuration (DSH, SHL, window length RLEN) a batch of tiny programs addresses the shared window (byte address (4 << SHL) + 4 * k) and the result is compared with a Python model:
  k < min(RLEN, DSH): a store then a load of that word gives the stored value, no trap;   k >= window length (up to 2^SHL - 1): trap, cause 3 (the one-word-past-the-end case is always included, and so is the last index below the select bit).
Also: an ALIAS program that writes a different value to words 0, 1, 2, 4 ... and the last one and reads them all back (an address wrap would corrupt the xor), byte/half stores (sb, sh) in and just past the window,
and the multiply device window at 4 << (SHL+1) (it has to stay where the address map puts it).
Usage: python3 test_sys31_shl_v1.py          (all configurations)         python3 test_sys31_shl_v1.py DSH SHL [RLEN]   (one)"""
import os, sys, subprocess, random, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import runtests as R
M32 = 0xFFFFFFFF
sx = lambda v: v - (1 << 32) if v >> 31 else v
CONFIGS = [  # DSH, SHL, RLEN
    (256, 14, 256), (4096, 14, 4096), (4096, 14, 1000), (1024, 12, 1024), (1024, 11, 1024),        # v30 settings (SHL >= DWS+2) and the new SHL = DWS+1 at a small size
    (8192, 14, 8192), (8192, 14, 100), (8192, 14, 4096), (16384, 15, 16384), (16384, 15, 3000), (32768, 16, 32768)]
def build(dsh, shl, rlen, mulu=3):
    if not shutil.which('iverilog'): print('SKIP: iverilog not installed'); sys.exit(1)
    wd = '/tmp/sys31_d%d_s%d_r%d' % (dsh, shl, rlen); os.makedirs(wd, exist_ok=True)
    srcs = ['tb_sys31.v', 'sc_sys_v31.v', 'fit_search_tree_v2.v', 'uc_core_v2w.v', 'uc_unity4.v', 'uc_unitm4.v']
    r = subprocess.run(['iverilog', '-g2012', '-P', 'tb_sys31.S=8', '-P', 'tb_sys31.ULW=2', '-P', 'tb_sys31.NU=2', '-P', 'tb_sys31.MULU=%d' % mulu, '-P', 'tb_sys31.DSH=%d' % dsh,
                        '-P', 'tb_sys31.SHL=%d' % shl, '-P', 'tb_sys31.RLEN=%d' % rlen, '-o', wd + '/sim'] + [os.path.join(HERE, f) for f in srcs], capture_output=True, text=True)
    if r.returncode: print(r.stderr[-2000:]); sys.exit(1)
    if 'must be at least' in r.stdout + r.stderr: print(r.stdout + r.stderr)
    return wd
def run(wd, progs):
    """progs: list of (name, asm, kind) -> list of (a0, trap, cause); at most 64 per call"""
    img = []; base = {}
    for nm, tx, _ in progs: base[nm] = len(img); img += R.assemble(tx)
    open(wd + '/prog.hex', 'w').write('\n'.join('%08x' % w for w in img) + '\n')
    open(wd + '/tasks.hex', 'w').write('\n'.join('%08x\n%08x\n%08x' % (0, base[n], 0) for n, _, _ in progs) + '\n')
    p = subprocess.run(['vvp', wd + '/sim', '+prog=' + wd + '/prog.hex', '+tasks=' + wd + '/tasks.hex', '+ntasks=%d' % len(progs), '+out=' + wd + '/out.txt'], capture_output=True, text=True)
    if p.stdout.count('must be at least'): print(p.stdout[:300])
    L = open(wd + '/out.txt').read().splitlines()
    t = [l.split() for l in L if l.startswith('t ')]
    assert len(t) == len(progs), (len(t), len(progs))
    return [(int(x[2]), int(x[3]), int(x[4])) for x in t], L
def st_prog(addr, val): return '    li t0, %d\n    li t1, %d\n    sw t1, 0(t0)\n    lw a0, 0(t0)\n    ebreak\n' % (addr, sx(val))
def ld_prog(addr): return '    li t0, %d\n    lw a0, 0(t0)\n    ebreak\n' % addr
def alias_prog(sbase, ks, vals):
    t = '    li t0, %d\n' % sbase
    for k, v in zip(ks, vals): t += '    li t1, %d\n    li t2, %d\n    add t3, t0, t2\n    sw t1, 0(t3)\n' % (sx(v), 4 * k)
    t += '    li a0, 0\n'
    for k in ks: t += '    li t2, %d\n    add t3, t0, t2\n    lw t4, 0(t3)\n    slli a0, a0, 1\n    xor a0, a0, t4\n' % (4 * k)
    return t + '    ebreak\n'
def alias_exp(vals):
    a = 0
    for v in vals: a = ((a << 1) & M32) ^ v
    return a
def sb_prog(sbase, devbase, k, off, word, val, op):
    a = sbase + 4 * k + off
    return ('    li t0, %d\n    li t1, %d\n    sw t1, 0(t0)\n    li t2, %d\n    li t3, %d\n    sw t3, 16(t2)\n    li t4, %d\n    sw t4, %d(t2)\n    lw zero, 16(t2)\n    lw a0, 0(t0)\n    ebreak\n'
            % (sbase + 4 * k, sx(word), devbase, a, sx(val), 20 if op == 'sb' else 24))
def sb_exp(op, word, off, val):
    if op == 'sb': m = 0xFF << (8 * (off & 3)); return ((word & ~m) | ((val << (8 * (off & 3))) & m)) & M32
    m = 0xFFFF << (16 * ((off >> 1) & 1)); return ((word & ~m) | ((val << (16 * ((off >> 1) & 1))) & m)) & M32
def one(dsh, shl, rlen):
    dws = dsh.bit_length() - 1; L = min(rlen, dsh); top = (1 << shl) - 1
    sbase = 4 << shl; devbase = 4 << (shl + 1)
    rng = random.Random(dsh * 131 + shl * 7 + rlen)
    bad = 0; n = 0
    def report(name, ok, extra=''):
        nonlocal bad, n
        n += 1
        if not ok: bad += 1; print('  FAIL %s %s' % (name, extra))
    wd = build(dsh, shl, rlen)
    okk = {0, 1, 2, L - 1, L // 2, rng.randrange(L), rng.randrange(L), rng.randrange(L)}
    okk = sorted(k for k in okk if 0 <= k < L)
    badk = {L, L + 1, L + 2, top, top - 1, dsh - 1, dsh, dsh + 1, 2 * dsh - 1, 2 * dsh, rng.randrange(L, top + 1), rng.randrange(L, top + 1)}
    badk = sorted(k for k in badk if L <= k <= top)
    progs = []; exp = []
    for k in okk:
        v = rng.getrandbits(32); progs.append(('st%d' % k, st_prog(sbase + 4 * k, v), 'st')); exp.append(('ok', v))
    for k in okk[:4]:
        progs.append(('ld%d' % k, ld_prog(sbase + 4 * k), 'ld')); exp.append(('ok', None))
    for k in badk:
        v = rng.getrandbits(32); progs.append(('bst%d' % k, st_prog(sbase + 4 * k, v), 'st')); exp.append(('trap', None))
        progs.append(('bld%d' % k, ld_prog(sbase + 4 * k), 'ld')); exp.append(('trap', None))
    # the alias program: words 0, 1, 2, 4, 8 ... and the last one of the window
    ks = sorted({0} | {1 << j for j in range(dws + 1) if (1 << j) < L} | {L - 1})
    vals = [rng.getrandbits(32) for _ in ks]
    progs.append(('alias', alias_prog(sbase, ks, vals), 'alias')); exp.append(('ok', alias_exp(vals)))
    # byte and half stores, in the window and just past it
    sbn = 0
    for op, off in (('sb', 3), ('sb', 1), ('sh', 2)):
        for k in (L - 1 - sbn, 1 + sbn):
            w = rng.getrandbits(32); v = rng.getrandbits(32); sbn += 1
            progs.append(('%s%d_%d' % (op, off, k), sb_prog(sbase, devbase, k, off, w, v, op), 'sb')); exp.append(('ok', sb_exp(op, w, off, v)))
    for op, off in (('sb', 0), ('sh', 2)):
        for k in sorted({L, top}):
            progs.append(('b%s%d_%d' % (op, off, k), sb_prog(sbase, devbase, k, off, 1, 2, op), 'sb')); exp.append(('trap', None))
    # the multiply window must still be where the map puts it
    for a, b in ((3, 5), (0xFFFFFFFF, 0xFFFFFFFF), (123456789, 987654321)):
        progs.append(('mul%d' % a, '    li t0, %d\n    li t2, %d\n    li t3, %d\n    sw t2, 0(t0)\n    sw t3, 4(t0)\n    lw a0, 8(t0)\n    ebreak\n' % (devbase, sx(a), sx(b)), 'mul')); exp.append(('ok', (a * b) & M32))
    # programs that touch the same word must not run at the same time: the alias program runs alone, the byte stores use a word of their own each
    groups = [[i for i, p in enumerate(progs) if p[2] in ('st', 'ld')], [i for i, p in enumerate(progs) if p[2] == 'alias'], [i for i, p in enumerate(progs) if p[2] in ('sb', 'mul')]]
    for grp in groups:
      for j in range(0, len(grp), 60):
        idx = grp[j:j + 60]; res, _ = run(wd, [progs[i] for i in idx])
        for (nm, _, kind), (a0, trap, cause), (what, ev) in zip([progs[i] for i in idx], res, [exp[i] for i in idx]):
            if what == 'ok': report(nm, trap == 0 and (ev is None or a0 == ev), 'a0=%08x trap=%d cause=%d want %s' % (a0, trap, cause, 'no trap' if ev is None else '%08x' % ev))
            else: report(nm, trap == 1 and cause in ((3, 7, 2) if kind == 'sb' else (3,)), 'trap=%d cause=%d a0=%08x (want trap, cause 3)' % (trap, cause, a0))
    print('DSH %5d SHL %2d window %5d (DWS %2d, SHL-DWS %d): %3d checks, %d failed  %s' % (dsh, shl, L, dws, shl - dws, n, bad, 'ok' if not bad else 'FAIL'))
    return bad
def main():
    a = [int(x, 0) for x in sys.argv[1:]]
    cfgs = CONFIGS if not a else [(a[0], a[1], a[2] if len(a) > 2 else a[0])]
    tot = sum(one(*c) for c in cfgs)
    print('RESULT:', 'PASS' if not tot else 'FAIL (%d)' % tot)
    return 1 if tot else 0
if __name__ == '__main__': sys.exit(main())
