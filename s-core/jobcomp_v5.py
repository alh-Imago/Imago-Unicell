"""jobcomp_v5.py (ledger #1705): jobcomp_v4.compile with the cut rule extended to MIXED batches (jobcomp_v4.py and earlier are left as they are).

Same idea as v4: a block has NU fusion units; a fused job (lw > 0) that starts while every unit is busy gets none and runs as an ordinary core holding its group
(#1698, #1700).  The jobs of a batch start together, so with max_fused = NU a batch is cut so that no batch holds more fused jobs than units.
  * a batch of only fused jobs: cut, as in v4;
  * a batch that ALSO holds unfused jobs (lw 0): v4 never cut it; the card showed that was right when the unfused job is long (M1, #1704: uncut 43,517 clocks,
    cut 50,572) and wrong when it is short (M2: uncut 43,403, cut 19,209).  v5 cuts it when every unfused job in the batch costs LESS than every overflow fused
    job, cost = cost(task) (default: the window words; scblocks_v6 passes window words x the kind weight).  Equal cost is not cut.
    The fused jobs of the batch are ordered by cost, the most costly keep the units in the first batch with the unfused jobs, the overflow runs in later batches.
This is a rule of thumb from two measurements of one kind (#1704): the break-even is where the longest unfused job takes about as long as a unit-less fused job
minus a fused job with the unit, which for vmulhu is about 13 words; the rule cuts from 15 words down, so between 13 and 15 words it can lose a little (predicted, #1705).
max_fused None = jobcomp_v2.compile as before.  The plan gets split_note (text, '' when nothing was cut)."""
import jobcomp_v2 as V2
from jobcomp_v2 import *            # JobCompError, Task, PJob, pack, TAG ...
from jobcomp_v3 import Task          # the lw 5 aware Task of jobcomp_v3

def _words(t): return t.window_words

def fused_split(batches, tasks, max_fused, cost=None):
    """-> new list of batches (lists of task indices): see the module text"""
    cost = cost or _words; out = []
    for b in batches:
        fl = [i for i in b if tasks[i].lw]
        ul = [i for i in b if not tasks[i].lw]
        if len(fl) <= max_fused: out.append(b); continue
        fl = sorted(fl, key=lambda i: (-cost(tasks[i]), i)); keep, over = fl[:max_fused], fl[max_fused:]
        if ul and not max(cost(tasks[i]) for i in ul) < min(cost(tasks[i]) for i in over): out.append(b); continue
        first = sorted(ul + keep, key=lambda i: (tasks[i].kind, i))
        out.append(first)
        for k in range(0, len(over), max_fused): out.append(sorted(over[k:k + max_fused], key=lambda i: (tasks[i].kind, i)))
    return [x for x in out if x]

def compile(tasks, imem=128, dsh=256, max_jobs=16, far_base=0x2000, wait_k=0xFFFF, order='kind', max_fused=None, cost=None):
    if max_fused is None:
        p = V2.compile(tasks, imem=imem, dsh=dsh, max_jobs=max_jobs, far_base=far_base, wait_k=wait_k, order=order); p.split_note = ''; return p
    if max_fused < 1: raise JobCompError('max_fused must be 1 or more, got %r' % (max_fused,))
    orig = V2.pack; cut = []
    def pk(tasks_, imem_, dsh_, max_jobs_):
        b = orig(tasks_, imem_, dsh_, max_jobs_); n = fused_split(b, tasks_, max_fused, cost)
        if len(n) != len(b): cut.append((len(b), len(n)))
        return n
    V2.pack = pk
    try: p = V2.compile(tasks, imem=imem, dsh=dsh, max_jobs=max_jobs, far_base=far_base, wait_k=wait_k, order=order)
    finally: V2.pack = orig
    p.split_note = ('fused jobs share %d unit(s) per block: batches cut %d -> %d so that no batch holds more fused jobs than units, unless an unfused job there is as costly as the extra fused job (the cut batches run one after the other)' % (max_fused, cut[0][0], cut[0][1])) if cut else ''
    return p
