"""jobcomp_v3.py (ledger #1696): jobcomp_v2.py (left as it is) with a Task that accepts a per-job width of 5 (a 32-lane unit).  jobcomp.py's own check allows only lw 0..4 (a group of 16 slices); the global `set lw 5` of the shell had bypassed it, so `add ... lw=5` on a single job was refused on level 6 builds (found on the card, #1696).  Whether a build can run lw 5 is decided later (scblocks WIDE_OK), not here.  Everything else is jobcomp_v2's."""
from jobcomp_v2 import *
from jobcomp_v2 import Task as _Task2, PJob as _PJob2, compile as _compile2, submit_sequence

class Task(_Task2):
    def __init__(self, kind, inputs, out_len=None, arg=0, lw=0, crit=0):
        wide = isinstance(lw, int) and not isinstance(lw, bool) and lw == 5
        super().__init__(kind, inputs, out_len, arg, lw=0 if wide else lw, crit=crit)
        if wide: self.lw = lw
