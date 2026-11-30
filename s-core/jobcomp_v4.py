"""jobcomp_v4.py (ledger #1701): jobcomp_v2.compile with one added option, max_fused (jobcomp_v2.py and jobcomp_v3.py are left as they are).

A block has NU fusion units (the n of the build name).  A fused job (lw > 0) that starts while every unit is busy gets none: it runs as an ordinary core
and still holds its whole group of slices (measured, #1698 and #1700: two such jobs in one block took 42,969 clocks where one after the other, each with the
unit, they would take about 15,200).  The jobs of one batch are all submitted together, so they start together.  With max_fused = NU, a batch made only of
fused jobs and holding more than NU of them is cut into batches of at most NU, which run one after the other.  A batch that also holds an unfused job (lw 0)
is NOT changed: that job is usually the slow one, and the extra fused job costs nothing beside it (not measured).  max_fused None = jobcomp_v2.compile as before.
The plan gets an attribute split_note (text, '' when nothing was cut)."""
import jobcomp_v2 as V2
from jobcomp_v2 import *            # JobCompError, Task, PJob, pack, TAG ...  (compile and Task are replaced / re-exported below)
from jobcomp_v3 import Task          # the lw 5 aware Task of jobcomp_v3

def fused_split(batches, tasks, max_fused):
    """-> new list of batches (lists of task indices): see the module text"""
    out = []
    for b in batches:
        fl = [i for i in b if tasks[i].lw]
        if len(fl) == len(b) and len(fl) > max_fused:
            for k in range(0, len(fl), max_fused): out.append(fl[k:k + max_fused])
        else: out.append(b)
    return out

def compile(tasks, imem=128, dsh=256, max_jobs=16, far_base=0x2000, wait_k=0xFFFF, order='kind', max_fused=None):
    if max_fused is None:
        p = V2.compile(tasks, imem=imem, dsh=dsh, max_jobs=max_jobs, far_base=far_base, wait_k=wait_k, order=order); p.split_note = ''; return p
    if max_fused < 1: raise JobCompError('max_fused must be 1 or more, got %r' % (max_fused,))
    orig = V2.pack; cut = []
    def pk(tasks_, imem_, dsh_, max_jobs_):
        b = orig(tasks_, imem_, dsh_, max_jobs_); n = fused_split(b, tasks_, max_fused)
        if len(n) != len(b): cut.append((len(b), len(n)))
        return n
    V2.pack = pk
    try: p = V2.compile(tasks, imem=imem, dsh=dsh, max_jobs=max_jobs, far_base=far_base, wait_k=wait_k, order=order)
    finally: V2.pack = orig
    p.split_note = ('fused jobs share %d unit(s) per block: batches cut %d -> %d so that no batch holds more fused jobs than units (they run one after the other)' % (max_fused, cut[0][0], cut[0][1])) if cut else ''
    return p
