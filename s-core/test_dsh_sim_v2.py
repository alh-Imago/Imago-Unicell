"""test_dsh_sim_v2.py (ledger #1814; test_dsh_sim_v1 on the v24 chain, DSH up to 8192; ledger #1794): jobs with BIG windows (more than 256 shared words) on the simulated level-6 block (sc_top_k7_v23, sc_sys_v30) with the shared RAM DSH set larger.
The same path as the card: scblocks plans the jobs (dsh=DSH), the byte sequences it sends to a card (cmds_setup / cmds_start / cmds_poll / cmd_read) drive iverilog, and every job's answer is read back from the far RAM and compared with the Python answer.
Usage: python3 test_dsh_sim_v1.py [DSH=4096] [vsum words=3000] [vscale words=1000]   Needs iverilog.  Slow (minutes)."""
import os, sys, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'fpga'))
import host_sc as hs, sdt_host as H, jobcomp_v5 as C, scblocks_v7 as SB
import test_dsh_harness_v2 as M
from scbatch_v3 import dec_A
ALEN = 24

def main(dsh=4096, n_sum=3000, n_scale=1000, S=4, ulw=2, imem=128):
    bad = 0
    def check(name, cond, extra=''):
        nonlocal bad
        print('%-100s %s %s' % (name, 'ok' if cond else 'FAIL', extra)); bad += (not cond)
    rng = random.Random(dsh)
    tasks = [C.Task('vsum', [rng.getrandbits(32) for _ in range(n_sum)]), C.Task('vscale', [rng.getrandbits(32) for _ in range(n_scale)], arg=0)]
    plans = SB.plan_blocks(tasks, 1, imem=imem, dsh=dsh, far_words=1 << 16, slices=S, unit_lw=ulw)
    print(SB.report(tasks, plans))
    check('both big jobs are planned on one block at dsh %d' % dsh, len(plans) == 1 and sorted(plans[0].task_ids) == [0, 1])
    exe = M.build('dshsim', NB=1, S=S, DSH=dsh, IMW=imem, ULW=ulw)
    s = M.Script(); s.wait(0x3000)
    for c in SB.cmds_setup(plans):
        if c[:1] == b'w': s.send(c, extra=0x40)
        elif c == hs.cmd_R(): s.send(c); s.wait(200)
        else: s.send(c)
    for c in SB.cmds_start(plans): s.send(c)
    s.wait(6_000_000)
    for bp in plans:
        c = SB.cmds_poll(bp); s.send(c[0]); s.send(c[1], ALEN, 'A%d' % bp.block)
    addrs = []
    for bp in plans:
        for li in range(len(bp.task_ids)):
            sa, ra, n = bp.plan.results[li]; addrs += [sa, sa + 1] + [ra + k for k in range(n)]
    for a in addrs:
        c = SB.cmd_read(None, a); s.send(c[0]); s.send(c[1], 4, 'r')
    rx, errs = M.run(exe, s, tag='dshsim%d' % dsh, maxcyc=2_000_000_000)
    pos = 0; got = []
    for kind, m in s.reps: got.append((kind, rx[pos:pos + m])); pos += m
    it = iter(got)
    def nxt(k):
        kk, b = next(it); assert kk == k, (kk, k); return b
    for bp in plans:
        a = dec_A(nxt('A%d' % bp.block))
        check('block %d: chain finished by itself, error 0, end tag' % bp.block, a['done'] and not a['busy'] and a['err'] == 0 and a['tag'] == bp.plan.tag, str(a))
    mem = {addr: H.dec_r(nxt('r')) for addr in addrs}
    bad_jobs = SB.verify_all(tasks, plans, lambda x: mem[x])
    check('the vsum of %d words and the vscale of %d words give the Python answer (shared RAM %d words)' % (n_sum, n_scale, dsh), not bad_jobs, str(bad_jobs))
    print('RESULT:', 'PASS' if not bad and not errs else 'FAIL (%d)' % (bad + len(errs)))
    return 1 if bad or errs else 0
if __name__ == '__main__':
    a = [int(x, 0) for x in sys.argv[1:]]; sys.exit(main(*a))
