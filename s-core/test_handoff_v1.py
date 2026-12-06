"""test_handoff_v1.py (ledger #1852): handoff_v1 offline, against a stand-in bridge that has one far RAM, a shared RAM and a copy window per block, and a batch sequencer per block
(`J` runs the script at that far address with the block's own copy engine, `A` reports it).  Also a model where a block's sequencer cannot reach another block's data
(far RAM per block) and one where LOAD_DATA does nothing, to show the test fails when the hand-off does not happen."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import handoff_v1 as HO, jtagport_v3 as J3, test_jtagport_v2 as T2
src = open(os.path.join(HERE, 'test_ram_kept_v3.py')).read()
i = src.index('class Model'); j = src.index('def go(')
class TK: pass
_ns = dict(struct=struct, J3=J3, T2=T2); exec(src[i:j], _ns); TK.Model = _ns['Model']; _FB = _ns['FakeBoard']
class _FB2(_FB):
    def version(self):
        import host_sc as hs
        self.s.write(hs.cmd_V()); self.s.flush(); return hs.dec_V(self._rd(8))
TK.FakeBoard = _FB2
import batch as B
bad = 0
def check(name, cond, extra=''):
    global bad; print('%-118s %s %s' % (name, 'ok' if cond else 'FAIL', extra)); bad += (not cond)

class SeqModel(TK.Model):
    NEED = dict(TK.Model.NEED); NEED.update({ord('V'): 1, ord('J'): 4, ord('A'): 1})
    def __init__(self, *a, load_noop=False, **k):
        super().__init__(*a, **k); self.load_noop = load_noop; self.st = [dict(busy=0, done=0, err=0, steps=0, tag=0) for _ in range(self.nb)]
    def feed(self, byte):
        c0 = self.buf[0] if self.buf else byte
        if c0 == ord('V') : self.buf.clear(); return list(b'SC' + bytes([12, 5]) + struct.pack('<HH', 1024, 8192))
        if c0 == ord('A'):
            self.buf.clear(); s = self.st[self.sel]
            return [s['busy'] | s['done'] << 1, s['err'], s['steps'] & 255, s['steps'] >> 8] + list(struct.pack('<I', s['tag'])) + list(struct.pack('<IIII', 1000 + s['steps'], 400, 100, 0))[:12] + [0, 0, 0, 0]
        if c0 == ord('J'):
            self.buf.append(byte)
            if len(self.buf) < 4: return []
            a = bytes(self.buf); self.buf.clear(); self.run_script(self.sel, a[1] | a[2] << 8 | a[3] << 16); return []
        return super().feed(byte)
    def run_script(self, blk, pc):
        fa = self.far[blk if self.per_block else 0]; s = self.st[blk]; steps = 0
        while True:
            w = fa[pc:pc + 4]; op = w[0]; pc += 4; steps += 1
            if op == B.END: s.update(done=1, err=0, steps=steps, tag=w[1]); return
            near, far, cnt = w[1], w[2], w[3]; win = self.wins[blk]
            if far < win[0] or far + cnt > win[0] + win[1]: s.update(done=1, err=1, steps=steps, tag=0); return
            if op == B.SAVE: fa[far:far + cnt] = self.sh[blk][near:near + cnt]
            elif op == B.LOAD_DATA and not self.load_noop: self.sh[blk][near:near + cnt] = fa[far:far + cnt]

def go(m, argv=()):
    lines = []
    def ob(): return TK.FakeBoard(m)
    rc = HO.main(['--build', 'ht2s8u32n2i1024d256', '--words', '200'] + list(argv), open_board=ob, out=lines.append, sleep=lambda s: None)
    return rc, '\n'.join(lines)
m = SeqModel(nb=2, far=0x10000, dsh=256); rc, t = go(m)
check('ideal card: exit 0 and PASS', rc == 0 and 'RESULT: PASS' in t, t.split('\n')[-1][:80])
check('ideal card: three runs reported with error 0 and the tags', t.count('error 0 (none)') == 3 and 'tag 0x11' in t and 'tag 0x22' in t and 'tag 0x33' in t)
check('ideal card: board clocks are printed (board version 12)', 'board 1003 clocks' in t or 'clocks = ' in t)
check('far RAM, copy and window commands only (J, A, V are handled by the model itself)', m.sent <= set('OVZDwrFNJA'), ''.join(sorted(m.sent)))
check('block 1 really holds the pattern in the model afterwards', m.sh[1][:200] == m.far[0][0x4000:0x4000 + 200])
m = SeqModel(nb=2, far=0x10000, dsh=256); rc, t = go(m, ['--rounds', '3'])
check('three rounds: exit 0, nine run lines', rc == 0 and t.count('round ') >= 9 and 'RESULT: PASS' in t)
m = SeqModel(nb=2, far=0x10000, dsh=256, load_noop=True); rc, t = go(m)
check('a LOAD_DATA that does nothing: exit 1 and FAIL on far C', rc == 1 and 'FAIL' in t)
m = SeqModel(nb=2, far=0x10000, dsh=256, per_block=True); rc, t = go(m)
check('a far RAM for each block (no hand-off possible): exit 1', rc == 1)
m = SeqModel(nb=2, far=0x10000, dsh=256); rc, t = go(m, ['--words', '300'])
check('--words above the shared RAM: exit 2 with a message', rc == 2 and 'more than the shared RAM' in t)
print('FAILED %d' % bad if bad else 'all ok'); sys.exit(1 if bad else 0)
