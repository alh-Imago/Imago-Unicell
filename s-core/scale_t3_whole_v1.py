#!/usr/bin/env python3
"""scale_t3_whole_v1.py (ledger #1768): the T3 whole-range pass (no two far RAM addresses share a cell), rebuilt so that a dropped link costs one block and not the run.
scale_t3_v3.py's whole pass read all 65,536 words into the program's memory, wrote pattern A everywhere, read it back, wrote C, read it back, put everything back; it failed three times
(#1766, #1767) in the middle, and a failure lost the originals.  This one keeps the originals in a FILE and works in blocks (1,024 words) through seven phases:
  save (read the originals, write them to t3_whole_originals.bin) -> writeA -> readA -> writeC -> readC -> restore (write the originals back from the file) -> verify (read them again).
Every block step can be done twice with the same result, so when the link fails the program closes it, waits 2 s, opens it again (scale_link_v1.open_board: stale bytes drained) and does that block again,
up to 4 times; each phase's result is printed as soon as the phase ends.  The program's place is kept in t3_whole_state.json after every block.  If it still stops:
  --resume        goes on from the saved place;      --restore-only   puts the originals back from the file and stops (use this if the far RAM must be left as it was);
  --discard       throws the saved place and file away (a new run then starts from nothing; only do this once the far RAM has been put back or `load`ed).
A new run refuses to start while a saved place exists.  Needs the build loaded; writes through block 0 like the label does.
Usage (from s-core):  nix shell nixpkgs#openocd --command python3 scale_t3_whole_v1.py [--chunk 1024] [--pipe 64] [--tries 4] [--gap 0] [--resume | --restore-only | --discard] [--dir .] [--dry]
One RESULT line at the end (exit 0 all fine, 1 a fault found, 2 refused, 3 stopped)."""
import sys, os, json, time, struct, argparse
import scale_t3_v3 as T3

PHASES = ('save', 'writeA', 'readA', 'writeC', 'readC', 'restore', 'verify')
PATF = {'A': T3.PATS[0][1], 'C': T3.PATS[2][1]}
STATE, ORIG = 't3_whole_state.json', 't3_whole_originals.bin'


class StepFailed(Exception):
    def __init__(self, what, last): Exception.__init__(self, '%s: %s: %s' % (what, type(last).__name__, str(last)[:160])); self.what, self.last = what, last


class Steady:
    """holds the link; do(fn) runs fn(acc) and, if it raises, closes the link, waits, opens it again and runs fn again (fn must give the same result when done twice)"""
    def __init__(self, make, tries=4, wait=2.0, say=print, sleep=time.sleep):
        self.make, self.tries, self.wait, self.say, self.sleep, self.acc, self.reconnects = make, tries, wait, say, sleep, None, 0
    def close(self):
        try: self.acc.b.s.close()
        except Exception: pass
        self.acc = None
    def do(self, fn, what):
        last = None
        for t in range(1, self.tries + 1):
            try:
                if self.acc is None: self.acc = self.make()
                return fn(self.acc)
            except Exception as e:
                last = e; self.reconnects += 1; self.close()
                self.say('# %s: %s: %s%s' % (what, type(e).__name__, str(e)[:140], ' -- link closed, waiting %.0f s, then trying this block again (try %d of %d)' % (self.wait, t + 1, self.tries) if t < self.tries else ' -- giving up on this block'))
                if t < self.tries: self.sleep(self.wait)
        raise StepFailed(what, last)


def load_state(p):
    try: return json.load(open(p))
    except FileNotFoundError: return None


def save_state(p, st):
    json.dump(st, open(p + '.tmp', 'w')); os.replace(p + '.tmp', p)


def get_orig(op, off, n):
    with open(op, 'rb') as f: f.seek(off * 4); b = f.read(n * 4)
    if len(b) != n * 4: raise IOError('the saved originals file %s is shorter than its place says' % op)
    return list(struct.unpack('<%dI' % n, b))


def put_orig(op, off, vals):
    with open(op, 'r+b' if os.path.exists(op) else 'w+b') as f: f.seek(off * 4); f.write(struct.pack('<%dI' % len(vals), *vals)); f.flush(); os.fsync(f.fileno())


def _write_block(acc, f0, n, vals):
    for i in range(n): acc.write(f0 + i, vals[i])
    acc.flush()


def run_whole(make, d='.', start=0, end=0x10000, chunk=1024, pipe=64, resume=False, restore_only=False, discard=False, tries=4, wait=2.0, gap=0.0, say=print, sleep=time.sleep, now=time.time):
    sp, op = os.path.join(d, STATE), os.path.join(d, ORIG)
    if discard:
        for p in (sp, op):
            if os.path.exists(p): os.remove(p)
        say('saved place and originals file discarded'); 
    st = load_state(sp)
    if st is not None and not (resume or restore_only): return dict(status='refused', why='a saved place exists (phase %s, block %d): use --resume to go on, --restore-only to put the originals back, or --discard to throw it away' % (st['phase'], st['block']))
    if restore_only and st is None: return dict(status='refused', why='there is no saved place, so there is nothing to put back')
    sweep = T3.sweep_chunks(start, end, chunk)
    if st is None:
        st = dict(start=start, end=end, chunk=chunk, phase='save', block=0, wrongA=0, wrongC=0, restore_bad=0, first=[], reconnects=0, seconds=0.0, partial=False)
        if os.path.exists(op): os.remove(op)
        save_state(sp, st)
    elif (st['start'], st['end'], st['chunk']) != (start, end, chunk): return dict(status='refused', why='the saved place was made for 0x%x to 0x%x in blocks of %d, not this range' % (st['start'], st['end'], st['chunk']))
    elif resume: say('going on from phase %s, block %d of %d' % (st['phase'], st['block'] + 1, len(sweep)))
    if restore_only:
        if st['phase'] == 'save':
            for p in (sp, op):
                if os.path.exists(p): os.remove(p)
            say('nothing had been written yet (the run stopped while reading the originals): the far RAM is as it was'); return dict(status='nothing')
        st['phase'], st['block'], st['partial'] = 'restore', 0, True; save_state(sp, st)
    steady = Steady(make, tries, wait, say, sleep); r0 = st['reconnects']; t0 = now(); s0 = st['seconds']
    def stamp(): st['reconnects'] = r0 + steady.reconnects; st['seconds'] = s0 + now() - t0
    try:
        while st['phase'] != 'done':
            ph = st['phase']; tp = now()
            while st['block'] < len(sweep):
                i = st['block']; f0, n = sweep[i]; st['at'] = f0; off = f0 - start; what = 'phase %s, block %d of %d (0x%04x)' % (ph, i + 1, len(sweep), f0)
                if gap: sleep(gap)
                if ph == 'save': put_orig(op, off, steady.do(lambda acc: acc.read_many(f0, n, pipe), what))
                elif ph in ('writeA', 'writeC'): f = PATF[ph[-1]]; vals = [f(f0 + k, k) for k in range(n)]; steady.do(lambda acc: _write_block(acc, f0, n, vals), what)
                elif ph in ('readA', 'readC'):
                    f = PATF[ph[-1]]; exp = [f(f0 + k, k) for k in range(n)]; got = steady.do(lambda acc: acc.read_many(f0, n, pipe), what)
                    for k in range(n):
                        if got[k] != exp[k]:
                            st['wrong' + ph[-1]] += 1
                            if len(st['first']) < 12: st['first'].append('0x%04x whole-range pattern %s wrote 0x%08x read 0x%08x xor 0x%08x' % (f0 + k, ph[-1], exp[k], got[k], exp[k] ^ got[k]))
                elif ph == 'restore': vals = get_orig(op, off, n); steady.do(lambda acc: _write_block(acc, f0, n, vals), what)
                elif ph == 'verify':
                    vals = get_orig(op, off, n); got = steady.do(lambda acc: acc.read_many(f0, n, pipe), what); st['restore_bad'] += sum(1 for k in range(n) if got[k] != vals[k])
                st['block'] = i + 1; stamp(); save_state(sp, st)
            tail = {'save': 'originals of 0x%04x..0x%04x read and saved to %s' % (start, end - 1, op), 'readA': 'pattern A written everywhere first, then read back: %d wrong' % st['wrongA'],
                    'readC': 'pattern C written everywhere first, then read back: %d wrong' % st['wrongC'], 'verify': 'originals put back and read again: %s' % ('all ok' if st['restore_bad'] == 0 else '%d NOT put back' % st['restore_bad'])}.get(ph)
            say('phase %-7s done  %5.1f s%s' % (ph, now() - tp, '   ' + tail if tail else ''))
            st['phase'] = PHASES[PHASES.index(ph) + 1] if ph != 'verify' else 'done'; st['block'] = 0; stamp(); save_state(sp, st)
    except StepFailed as e:
        stamp(); save_state(sp, st); return dict(status='interrupted', phase=st['phase'], at=st.get('at', start), error=str(e), st=st, written=st['phase'] not in ('save',))
    stamp()
    for p in (sp, op):
        if os.path.exists(p): os.remove(p)
    ok = st['wrongA'] == 0 and st['wrongC'] == 0 and st['restore_bad'] == 0 and not st['partial']
    return dict(status='done', ok=ok, st=st)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--port', default='jtag'); ap.add_argument('--chunk', type=int, default=1024); ap.add_argument('--pipe', type=int, default=64); ap.add_argument('--tries', type=int, default=4)
    ap.add_argument('--gap', type=float, default=0.0); ap.add_argument('--dir', default='.'); ap.add_argument('--resume', action='store_true'); ap.add_argument('--restore-only', action='store_true')
    ap.add_argument('--discard', action='store_true'); ap.add_argument('--dry', action='store_true'); a = ap.parse_args(argv)
    if a.chunk < 1 or a.tries < 1: print('RESULT: refused: chunk and tries must be 1 or more'); return 2
    if a.dry:
        n = len(T3.sweep_chunks(0, 0x10000, a.chunk)); print('%d blocks of %d words, phases: %s' % (n, a.chunk, ' -> '.join(PHASES))); print('RESULT: dry run, nothing written'); return 0
    r = run_whole(lambda: T3.BoardAccess(a.port), a.dir, 0, 0x10000, a.chunk, a.pipe, a.resume, a.restore_only, a.discard, a.tries, 2.0, a.gap)
    if r['status'] == 'refused': print('RESULT: refused: ' + r['why']); return 2
    if r['status'] == 'nothing': print('RESULT: stopped before anything was written; far RAM as it was'); return 0
    if r['status'] == 'interrupted':
        print('RESULT: STOPPED in phase %s at 0x%04x after the link failed %d times in a row: %s' % (r['phase'], r['at'], a.tries, r['error']))
        print('the place is saved: `--resume` goes on from there (wait a few seconds first).' + (' Part of the far RAM now holds test patterns; `--restore-only` puts the originals back from the saved file and stops.' if r['written'] else ' Nothing had been written yet: the far RAM is as it was.'))
        return 3
    st = r['st']
    for l in st['first']: print('  ' + l)
    print('link reconnects during the run: %d' % st['reconnects'])
    if st['partial']: print('RESULT: the originals were put back (%s); the whole-range check itself was NOT completed' % ('all ok' if st['restore_bad'] == 0 else '%d words NOT put back' % st['restore_bad'])); return 1
    print('RESULT: %s  (%d wrong with pattern A written everywhere first, %d with C, %d words not put back; %.0f s, %d link reconnects)' % ('no two far RAM addresses share a cell and everything was put back' if r['ok'] else 'FAULT FOUND', st['wrongA'], st['wrongC'], st['restore_bad'], st['seconds'], st['reconnects']))
    if st['restore_bad']: print('the card label or other far RAM content may be damaged: `load` the build again')
    return 0 if r['ok'] else 1


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
