"""jobmaker_v3.py (ledger #1715): jobmaker_v2.py (left as it is) with the interpreter check of `make` run against a code store of IMEM words (default 128; the shell sets it from its `imem` setting), so a made kind of more than 128 words can be made on a build that has the room.  Everything else is jobmaker_v2's; the Python answers of made kinds still come from jobmaker_v2.reference."""
from jobmaker_v2 import *
from jobmaker_v2 import M32, reference
IMEM = 128

def verify(name, steps, red, trials=14, seed=1428):
    """run the made kind on the reference interpreter with varied sizes (0, 1, 2, 5, 6, 17 words), random words and random arg values, and compare with reference()."""
    import random, jobio as J, jobiss, progs
    rng = random.Random(seed); sizes = [0, 1, 2, 5, 6, 17, 8]; n = 0
    for t in range(trials):
        size = sizes[t % len(sizes)]
        inputs = [rng.choice([0, 1, 2, M32, 0x80000000, 0x7FFFFFFF, rng.getrandbits(32), rng.getrandbits(32)]) for _ in range(size)]
        arg = rng.choice([0, 1, 5, 31, 32, 33, M32, rng.getrandbits(32), rng.getrandbits(8)])
        job = J.Job(0, name, inputs, progs.default_out_len(name, size) if red is None else 1, arg=arg)
        lk = J.build_link([job], code_words=IMEM)
        status, nout, out, steps_run = jobiss.reference(lk, job)
        want = reference(steps, red, inputs, arg)
        if status != 1 or out != want:
            raise RecipeError('checked on the interpreter with %d inputs and arg=%#x: the program gave %s (status %d), the recipe says %s' % (size, arg, out, status, want))
        n += 1
    return n

