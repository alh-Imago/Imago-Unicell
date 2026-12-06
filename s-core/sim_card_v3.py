"""sim_card_v3.py (ledger #1869): sim_card_v2.py (left as it is) with the WAIT TIMEOUT of the sequencer (batch_seq.v: a 16-bit count of 1,024-clock ticks, so 65,535 x 1,024 = 67.1 million clocks = 1.34 s at 50 MHz).
Each job's clocks are estimated as its interpreter steps x `clk_per_step` (default 135: from #1868, a 7 x 7 tile job of 155,494 interpreter steps took about 0.415 s on the card, 133.5 clocks a step, words below 2^8: ONE calibration, not a model of the
core); the jobs of a WAIT are placed on `slices` slices in submit order (a job goes to the slice that frees first) and, if the last one ends after timeout_k x 1,024 clocks, the script stops with error 6 (the card's 'a WAIT timed out')."""
import batch as B, jobiss
from sim_card_v2 import JobSeqModel as _Base, make_board, FakeBoard, Model

class JobTimeModel(_Base):
    def __init__(self, *a, clk_per_step=135, slices=8, **k):
        super().__init__(*a, **k); self.cps, self.slices = clk_per_step, slices; self.block_clocks = [0] * self.nb; self.timeouts = []
    def _run_job(self, blk, f):
        n0 = len(self.jobs_run); super()._run_job(blk, f)
        return self.jobs_run[-1][2] * self.cps if len(self.jobs_run) > n0 else 0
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
                free = [0] * self.slices
                for fj in self.pending[blk]:
                    if self.skip_jobs: continue
                    c = self._run_job(blk, fj); i = free.index(min(free)); free[i] += c
                span = max(free); self.pending[blk] = []; self.block_clocks[blk] += span
                if span > (f['timeout_k'] & 0xFFFF) * 1024:
                    self.timeouts.append((blk, span)); s.update(busy=0, done=1, err=6, steps=steps, tag=0); return
