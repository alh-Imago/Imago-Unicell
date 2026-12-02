#!/usr/bin/env python3
"""looprun_v2.py (ledger #1757): looprun_v1.py (left as it is) with the wording of the stop reasons fixed ("1 round", not "1 rounds"); nothing else changed.  looprun_v1.py (ledger #1755): the LOOP of INTERPRETER_SCOPE_v2.md section 8, host side.  No card and no tools are needed to use or test it.

A loop = body + feed + stop + keep (scope 8.1):
  body  one job (a kind, its data, an arg, a width) run every round; the same job each time
  feed  ALL of the round's answer words become the next round's data (same length; Alan's answer to question 3, ledger #1737)
  stop  `rounds N` (a fixed number of rounds) or `same` (the answer equals the last round's answer, so it can first stop at round 2), ALWAYS with a maximum round count
  keep  every round's answer (the default) or only the last
The host does the control (this file); the card does each round's work (a `step` function: the shell passes one that runs the job on the card).
`reference_step` gives the Python answer of one round for a few kinds, so a whole loop can be worked out with no card (the three worked examples of scope 8.3) and the card can be compared round by round.

What this is not: not a language, not a way to run several different jobs per round (one body job), and each round on the card costs about 0.6 s over JTAG on one block (scope 8.2, measured in #1731 and #1733).
"""
import sys
M32 = 0xFFFFFFFF
MAXWORDS = 247                       # most words one job's window holds (the shell's own limit for one job)
HARD_MAX_ROUNDS = 1000               # a loop that asks for more is refused: at 0.6 s a round that is ten minutes on one block


class LoopError(Exception): pass


# one round in Python: kind -> f(inputs, arg) -> answer words.  The same rules as programs/examples.py and the shell's own answers
# (the tests check every entry against what the shell itself predicts for the same inputs).
def _vgain(x, arg): return [((v * (arg & 255)) & M32) >> 8 for v in x]
def _vmax(x, arg): return [max(x) if x else 0]
def _vsum(x, arg): return [sum(x) & M32]
def _vprefix(x, arg):
    s, o = 0, []
    for v in x: s = (s + v) & M32; o.append(s)
    return o
def _vcount(x, arg): return [sum(1 for v in x if v > arg)]
REFERENCE = {'vgain': _vgain, 'vmax': _vmax, 'vsum': _vsum, 'vprefix': _vprefix, 'vcount': _vcount}
# kinds whose answer has the same length as the data (so the answer can be fed back); the others return one word
FEEDABLE = {'vgain': True, 'vprefix': True, 'vmax': False, 'vsum': False, 'vcount': False}


def reference_step(kind, arg=0):
    """-> a function inputs -> answer for one round of this kind (Python only)"""
    if kind not in REFERENCE: raise LoopError('no Python answer for the kind %r here (known: %s); a loop on the card takes its reference from the shell instead' % (kind, ' '.join(sorted(REFERENCE))))
    f = REFERENCE[kind]
    return lambda inputs: f(list(inputs), arg)


class Loop:
    """kind, data (list of words), arg, lw: the body job; stop = ('rounds', N) or ('same',); max_rounds; keep = 'all' | 'last'"""
    def __init__(self, kind, data, arg=0, lw=None, stop=('same',), max_rounds=None, keep='all'):
        self.kind, self.data, self.arg, self.lw, self.stop, self.max_rounds, self.keep = kind, list(data), arg, lw, tuple(stop), max_rounds, keep

    def problems(self, feedable=None):
        """plain-words checks BEFORE the first round (scope A4); -> list of sentences, empty when all is well"""
        p = []
        if not self.data: p.append('the loop has no data words')
        if len(self.data) > MAXWORDS: p.append('%d data words is more than one job holds (%d)' % (len(self.data), MAXWORDS))
        if any((not isinstance(v, int)) or v < 0 or v > M32 for v in self.data): p.append('every data word must be a whole number from 0 to 4294967295')
        if self.stop[0] not in ('rounds', 'same'): p.append('the stop must be `rounds N` or `same`')
        if self.stop[0] == 'rounds' and not (len(self.stop) == 2 and isinstance(self.stop[1], int) and self.stop[1] >= 1): p.append('`rounds N` needs a whole number of 1 or more')
        if self.max_rounds is None: p.append('a maximum number of rounds is required (a loop that never settles must still end)')
        elif not (isinstance(self.max_rounds, int) and 1 <= self.max_rounds <= HARD_MAX_ROUNDS): p.append('the maximum rounds must be a whole number from 1 to %d' % HARD_MAX_ROUNDS)
        if self.stop[0] == 'rounds' and self.max_rounds and len(self.stop) == 2 and isinstance(self.stop[1], int) and self.stop[1] > self.max_rounds: p.append('`rounds %d` is more than the maximum of %d' % (self.stop[1], self.max_rounds))
        if self.keep not in ('all', 'last'): p.append('keep must be `all` or `last`')
        rounds_more_than_one = not (self.stop[0] == 'rounds' and len(self.stop) == 2 and self.stop[1] == 1)
        if rounds_more_than_one:
            f = FEEDABLE.get(self.kind) if feedable is None else feedable
            if f is False: p.append('%s returns one word, so its answer cannot become the data of the next round (all answer words are fed back, same length); only a loop of one round works with it' % self.kind)
        return p


def run_loop(loop, step, on_round=None):
    """Run the loop with `step(inputs) -> answer words` (Python, or the card).  -> dict(answers=[...], rounds=N, last=[...], stopped='...').
    Raises LoopError for a loop that fails the checks, or when a round's answer cannot be fed back (length differs from the data)."""
    pr = loop.problems()
    if pr: raise LoopError('; '.join(pr))
    inputs, prev, answers, why = list(loop.data), None, [], None
    for k in range(1, loop.max_rounds + 1):
        ans = [int(v) & M32 for v in step(inputs)]
        if on_round: on_round(k, inputs, ans)
        answers.append(ans)                      # the list is cut to the last answer at the end when keep is 'last'
        if loop.stop[0] == 'rounds' and k >= loop.stop[1]: why = ('the %d round asked for is done' if loop.stop[1] == 1 else 'the %d rounds asked for are done') % loop.stop[1]; break
        if loop.stop[0] == 'same' and prev is not None and ans == prev: why = 'round %d gave the same answer as round %d' % (k, k - 1); break
        if len(ans) != len(inputs): raise LoopError('round %d: the answer has %d words but the data has %d, so it cannot be fed back' % (k, len(ans), len(inputs)))
        prev, inputs = ans, ans
    else:
        why = ('the maximum of %d round was reached without settling' if loop.max_rounds == 1 else 'the maximum of %d rounds was reached without settling') % loop.max_rounds
    n = len(answers)
    last = answers[-1]
    return dict(answers=answers if loop.keep == 'all' else [last], rounds=n, last=last, settled=not why.startswith('the maximum'), stopped=why)


def main(argv):
    """python3 looprun_v2.py : the three worked examples of scope 8.3, in Python only"""
    ex = [('settles', Loop('vgain', [1000, 77, 5, 1], arg=128, stop=('same',), max_rounds=50)),
          ('fixed count', Loop('vgain', [4096, 1000, 256], arg=192, stop=('rounds', 4), max_rounds=10)),
          ('one pass', Loop('vmax', [17, 4, 99, 42, 8], stop=('rounds', 1), max_rounds=1))]
    for name, lp in ex:
        r = run_loop(lp, reference_step(lp.kind, lp.arg))
        print('%s: %d round%s, %s; last answer %s' % (name, r['rounds'], '' if r['rounds'] == 1 else 's', r['stopped'], r['last']))
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
