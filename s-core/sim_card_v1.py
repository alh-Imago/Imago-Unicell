"""sim_card_v1.py (ledger #1853): stand-in bridge for offline tests of the host control side (blockflow_v1 and later).  Model (far RAM shared by all blocks, a shared RAM, copy window and copy engine
per block; text taken from test_ram_kept_v3.py, where it is the same class) and SeqModel, which adds `V` (board version 12), `J` and `A`: a batch sequencer per block.  `J` starts a script;
the script runs when the block has been polled `polls` times with `A` (default 3), so a consumer started too early would read data that is not there yet.  `lazy_busy` leaves the old status
(old tag, done) visible until then, as a card that raises busy a moment late would."""
import struct
import jtagport_v3 as J3, test_jtagport_v2 as T2
import batch as B

class Model:
    """the bridge: far RAM (shared by all blocks, or one a block, or aliased to a smaller size), shared RAM a block, copy engine with window D"""
    def __init__(self, nb=2, far=4096, dsh=256, alias=None, per_block=False, r_clears_shared=False):
        self.nb, self.far_n, self.dsh, self.alias, self.per_block, self.rcs = nb, far, dsh, alias, per_block, r_clears_shared
        self.far = [[0] * (alias or far) for _ in range(nb if per_block else 1)]; self.sh = [[0] * dsh for _ in range(nb)]
        self.sel = 0; self.buf = bytearray(); self.wins = [(0, 0)] * nb; self.err = 0; self.moved = 0; self.done = 0; self.sent = set()
    def fa(self): return self.far[self.sel if self.per_block else 0]
    def idx(self, a): return a % len(self.fa())
    NEED = {ord('O'): 2, ord('w'): 8, ord('r'): 4, ord('F'): 9, ord('D'): 7, ord('R'): 1, ord('N'): 1, ord('Z'): 1}
    def feed(self, byte):
        self.buf.append(byte); c = self.buf[0]
        if c not in self.NEED: raise AssertionError('unexpected command byte %r' % bytes([c]))
        if len(self.buf) < self.NEED[c]: return []
        a = bytes(self.buf); self.buf.clear(); self.sent.add(chr(c)); out = []
        if c == ord('O'): self.sel = a[1] if a[1] < self.nb else self.sel
        elif c == ord('R'):
            if self.rcs: self.sh[self.sel] = [0] * self.dsh
        elif c == ord('w'): self.fa()[self.idx(a[1] | a[2] << 8 | a[3] << 16)] = struct.unpack('<I', a[4:8])[0]
        elif c == ord('r'): out = list(struct.pack('<I', self.fa()[self.idx(a[1] | a[2] << 8 | a[3] << 16)]))
        elif c == ord('D'): self.wins[self.sel] = (a[1] | a[2] << 8 | a[3] << 16, a[4] | a[5] << 8 | a[6] << 16)
        elif c == ord('Z'): out = list(struct.pack('<HBB', self.dsh, 8, 13))
        elif c == ord('F'):
            d, near, far, cnt = a[1], a[2] | a[3] << 8, a[4] | a[5] << 8 | a[6] << 16, a[7] | a[8] << 8
            win = self.wins[self.sel]
            if far < win[0] or far + cnt > win[0] + win[1]: self.err = 1; self.moved = 0
            elif near + cnt > self.dsh: self.err = 2; self.moved = 0
            else:
                self.err = 0; self.moved = cnt
                for i in range(cnt):
                    if d == 0: self.fa()[self.idx(far + i)] = self.sh[self.sel][near + i]
                    else: self.sh[self.sel][near + i] = self.fa()[self.idx(far + i)]
            self.done = 1
        elif c == ord('N'): out = list(struct.pack('<BBBBII', self.done << 1, self.err, 1, 0, self.moved, 10))
        return out

class FakeBoard:
    def __init__(self, model):
        self.m = T2.LinkModel(model.feed, rx_fifo=1024, k=128); self.s = J3.JtagSerial(scanner=self.m, timeout=2, k=128)
    def _rd(self, n):
        b = self.s.read(n)
        if len(b) != n: raise IOError('board did not answer (%d of %d bytes)' % (len(b), n))
        return b


class SeqModel(Model):
    NEED = dict(Model.NEED); NEED.update({ord('V'): 1, ord('J'): 4, ord('A'): 1})
    def __init__(self, *a, polls=3, lazy_busy=False, load_noop=False, **k):
        super().__init__(*a, **k); self.polls, self.lazy, self.load_noop = polls, lazy_busy, load_noop
        self.st = [dict(busy=0, done=0, err=0, steps=0, tag=0) for _ in range(self.nb)]; self.pend = {}; self.started = []; self.finished = []
    def feed(self, byte):
        c0 = self.buf[0] if self.buf else byte
        if c0 == ord('V'): self.buf.clear(); return list(b'SC' + bytes([12, 5]) + struct.pack('<HH', 1024, 8192))
        if c0 == ord('A'):
            self.buf.clear(); blk = self.sel
            if blk in self.pend:
                self.pend[blk][1] -= 1
                if self.pend[blk][1] <= 0: self.run_script(blk, self.pend.pop(blk)[0])
            s = self.st[blk]
            return [s['busy'] | s['done'] << 1, s['err'], s['steps'] & 255, s['steps'] >> 8] + list(struct.pack('<I', s['tag'])) + list(struct.pack('<IIII', 1000 + s['steps'], 400, 100, 0))[:12] + [0, 0, 0, 0]
        if c0 == ord('J'):
            self.buf.append(byte)
            if len(self.buf) < 4: return []
            a = bytes(self.buf); self.buf.clear(); at = a[1] | a[2] << 8 | a[3] << 16
            self.started.append((self.sel, at))
            if not self.lazy: self.st[self.sel].update(busy=1, done=0)
            self.pend[self.sel] = [at, self.polls]; return []
        return super().feed(byte)
    def run_script(self, blk, pc):
        fa = self.far[blk if self.per_block else 0]; s = self.st[blk]; steps = 0
        while True:
            w = fa[pc:pc + 4]; op = w[0]; pc += 4; steps += 1
            if op == B.END: s.update(busy=0, done=1, err=0, steps=steps, tag=w[1]); self.finished.append(blk); return
            near, far, cnt = w[1], w[2], w[3]; win = self.wins[blk]
            if far < win[0] or far + cnt > win[0] + win[1]: s.update(busy=0, done=1, err=1, steps=steps, tag=0); return
            if op == B.SAVE: fa[far:far + cnt] = self.sh[blk][near:near + cnt]
            elif op == B.LOAD_DATA and not self.load_noop: self.sh[blk][near:near + cnt] = fa[far:far + cnt]

def make_board(model):
    fb = FakeBoard(model)
    def version():
        import host_sc as hs
        fb.s.write(hs.cmd_V()); fb.s.flush(); return hs.dec_V(fb._rd(8))
    fb.version = version; return fb
