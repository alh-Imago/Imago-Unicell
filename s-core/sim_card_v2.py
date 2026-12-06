"""sim_card_v2.py (ledger #1867): sim_card_v1.py (left as it is) with JobSeqModel: a stand-in bridge whose block sequencer runs the WHOLE script, jobs included.  It needs no knowledge of the plan: from the steps it executes it
builds what the interpreter needs (LIBRARY, REGION and WINDOW give the library and every class's code region and window, LOAD_CODE the code image copied out of far RAM, SUBMIT the entry), SUBMIT queues a job and WAIT runs the
queued jobs on the reference interpreter (jobiss.run_class) over the block's own shared RAM.  So a script that loads the wrong data, or nothing, gives a wrong answer here as it would on the card.  (Keying the code image alone
does not do: the same code image serves batches of different numbers of jobs.)  What it does NOT model: clocks, the copy engine's time, the dispatcher's order or any hardware rule."""
import batch as B, jobiss
from sim_card_v1 import SeqModel, FakeBoard, make_board, Model

class _Link:
    def __init__(self): self.classes = {}; self.words = []; self.lib = (0, 0)

class JobSeqModel(SeqModel):
    NEED = dict(SeqModel.NEED); NEED.update({ord('G'): 1})        # G = release the hold: nothing to do here
    def __init__(self, *a, skip_jobs=False, **k):
        super().__init__(*a, **k); self.skip_jobs = skip_jobs; self.lk = [_Link() for _ in range(self.nb)]; self.pending = [[] for _ in range(self.nb)]; self.jobs_run = []; self.traps = []
    def _cls(self, blk, cid): return self.lk[blk].classes.setdefault(cid, dict(win=None, dlen=0, cbase=0, clen=0, entry=0))
    def _run_job(self, blk, f):
        lk = self.lk[blk]; cid = f['prog']; k = self._cls(blk, cid); k['entry'] = f['code']
        if not k['win']: self.traps.append((blk, cid, 'no window')); return
        wb, wl = k['win']; sh = self.sh[blk]
        try: win, steps = jobiss.run_class(lk, cid, {wb + i: sh[wb + i] for i in range(wl)})
        except jobiss.ProgramError as e: self.traps.append((blk, cid, str(e))); return
        sh[wb:wb + wl] = win; self.jobs_run.append((blk, cid, steps))
    def run_script(self, blk, pc):
        fa = self.far[blk if self.per_block else 0]; s = self.st[blk]; steps = 0; win = self.wins[blk]
        while True:
            w = fa[pc:pc + 4]; name, f = B.decode(w); pc += 4; steps += 1
            if name == 'END': s.update(busy=0, done=1, err=0, steps=steps, tag=f['tag']); self.finished.append(blk); return
            if name == 'JUMP': pc = f['far']; continue
            if name in ('LOAD_DATA', 'SAVE', 'LOAD_CODE'):
                near, far, cnt = f['near'], f['far'], f['count']
                if far < win[0] or far + cnt > win[0] + win[1]: s.update(busy=0, done=1, err=1, steps=steps, tag=0); return
                if name == 'SAVE': fa[far:far + cnt] = self.sh[blk][near:near + cnt]
                elif name == 'LOAD_DATA':
                    if not self.load_noop: self.sh[blk][near:near + cnt] = fa[far:far + cnt]
                else: self.lk[blk].words = list(fa[far:far + cnt])
            elif name == 'LIBRARY': self.lk[blk].lib = (f['base'], f['length'])
            elif name == 'REGION': k = self._cls(blk, f['prog']); k.update(cbase=f['cbase'], clen=f['clen'], dlen=f['dlen'])
            elif name == 'WINDOW': self._cls(blk, f['prog'])['win'] = (f['base'], f['length'])
            elif name == 'SUBMIT': self.pending[blk].append(f)
            elif name == 'WAIT':
                for f in self.pending[blk]:
                    if not self.skip_jobs: self._run_job(blk, f)
                self.pending[blk] = []
