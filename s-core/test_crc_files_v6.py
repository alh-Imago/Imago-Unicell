"""test_crc_files_v6.py (ledger #1835): the report of a round that failed, without a card.  Probe6.phases cuts a round at the last phase marker that fired: a round that never reached `load_end` charges the time after `load_start` to the LOAD phase (v4 charged it to readback), later phases are zero, and the time and scans add up to the whole round; a round with all markers is cut exactly as in v4; report_failures prints the phase, the seconds, the scans and the whole error text; the runner records an exception and re-raises it; main() prints the line; and the v3, v4 and v5 test files still pass."""
import os, sys, io, time, subprocess, struct, zlib, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import crc_files_v4 as V4, crc_files_v6 as V
bad = 0
def check(name, cond):
    global bad; print('%-120s %s' % (name, 'ok' if cond else 'FAIL')); bad += (not cond)
class Dummy: pass
def probe(marks):
    P = V.Probe6.__new__(V.Probe6); P.marks = marks; return P
def M(label, t, scans, out=0, inn=0, cmd=0.0, exch=0.0, sleep=0.0): return (label, t, scans, out, inn, cmd, exch, sleep)
full = [M('round_start', 0, 0), M('load_start', 3, 9), M('load_end', 8, 109, 1000), M('wait_end', 12, 150, 1000, 40), M('round_end', 14, 190, 1000, 100)]
a = dict(probe(full).phases(0)); b = dict(V4.Probe.phases(probe(full), 0))
check('all markers present: Probe6 cuts the round exactly as v4 does (same four phases, same numbers)', a == b and abs(a['load']['s'] - 5) < 1e-9 and a['load']['scans'] == 100 and a['readback']['scans'] == 40)
f1 = [M('round_start', 0, 0), M('load_start', 3, 9), M('round_end', 4.5, 2158, 54000, 0)]
P = probe(f1); a = dict(P.phases(0))
check('a round that stopped in the load (no load_end): the load gets the 1.5 s and the 2,149 scans, wait and readback are zero (v4 put them in readback)', abs(a['load']['s'] - 1.5) < 1e-9 and a['load']['scans'] == 2149 and a['wait']['scans'] == 0 and a['readback']['s'] == 0 and P.running == 'load')
check('and add+checks keeps its 3 s and 9 scans; the four phases add up to the whole round (4.5 s, 2,158 scans)', abs(a['add+checks']['s'] - 3) < 1e-9 and a['add+checks']['scans'] == 9 and abs(sum(d['s'] for d in a.values()) - 4.5) < 1e-9 and sum(d['scans'] for d in a.values()) == 2158)
f2 = [M('round_start', 0, 0), M('load_start', 3, 9), M('load_end', 8, 109), M('round_end', 11, 200)]
P = probe(f2); a = dict(P.phases(0))
check('a round that stopped while waiting (no wait_end): the wait gets the time after load_end, the readback is zero', abs(a['wait']['s'] - 3) < 1e-9 and a['wait']['scans'] == 91 and a['readback']['scans'] == 0 and P.running == 'wait')
f3 = [M('round_start', 0, 0), M('round_end', 2, 4)]
P = probe(f3); a = dict(P.phases(0))
check('a round that stopped before the load (only start and end): add+checks gets all of it', abs(a['add+checks']['s'] - 2) < 1e-9 and a['add+checks']['scans'] == 4 and a['load']['s'] == 0 and P.running == 'add+checks')
check('an unfinished round with no round_end mark ends at its last mark; no marks at all gives no phases (None) without raising', dict(probe(f1[:2]).phases(0))['load']['s'] == 0 and all(d is None for _, d in probe([]).phases(0)))
check('the earlier rounds in the list are not touched: phases(i0) starts at the round given', dict(probe(full + f1).phases(len(full)))['load']['scans'] == 2149)
class FR: failed = [(1, 'load', 1.5, 2149, 'RunnerError: the JTAG link answered with a wrong marker (0x4): is the Kintex S-Core bitstream loaded, and is its scan window 32 bytes? (a build named ...j128 has a window of 128; no j in the name means 32)')]
buf = io.StringIO(); V.report_failures(FR, out=lambda s='': buf.write(str(s) + '\n')); o = buf.getvalue()
check('report_failures prints round, phase, seconds, scans and the whole error text (nothing cut)', o.startswith('round 1 FAILED in the load phase after 1.50 s and 2149 scans: RunnerError: ') and o.rstrip().endswith('no j in the name means 32)'))
# the runner records an exception and re-raises it (the runner base is replaced by a stand-in, no card)
import crc_files_v5 as V5
class Boom(V5.TimedRunner5):
    def __init__(self): self.rounds = []; self.probe = probe(f1); self.probe.running = 'load'
    def run(self, chunks): self.rounds.append((len(chunks), V.Probe6.phases(self.probe, 0))); raise RuntimeError('link down')
class R6(V.TimedRunner6):
    def __init__(self): self.rounds = []; self.failed = []; self.probe = probe(f1)
R6.run = lambda self, chunks: V.TimedRunner6.run(self, chunks)
r = R6(); V5.TimedRunner5.run = Boom.run
try: r.run([[1, 2]]); raised = False
except RuntimeError as e: raised = str(e) == 'link down'
check('TimedRunner6.run records the failure (round, phase, seconds, scans, text) and re-raises the same error', raised and len(r.failed) == 1 and r.failed[0][0] == 1 and r.failed[0][1] == 'load' and r.failed[0][3] == 2158 and r.failed[0][4] == 'RuntimeError: link down')
class FakeOK:
    rounds = []; failed = []
    def run(self, chunks): return [zlib.crc32(struct.pack('<%dI' % len(c), *c)) & 0xFFFFFFFF for c in chunks], dict(card_ms=1.0)
tmp = tempfile.mkdtemp(); p = os.path.join(tmp, 'f.bin'); open(p, 'wb').write(bytes(range(100)))
buf = io.StringIO(); rc = V.main([p, '--shell', 'score_shell_v43'], runner_factory=lambda a: FakeOK(), out=lambda s='': buf.write(str(s) + '\n'))
check('main(): a good run still gives exit 0 and the MATCH line, with no FAILED line', rc == 0 and 'MATCH' in buf.getvalue() and 'FAILED' not in buf.getvalue())
for t in ('test_crc_files_v5.py', 'test_crc_files_v4.py', 'test_crc_files_v3.py'):
    q = subprocess.run([sys.executable, os.path.join(HERE, t)], capture_output=True, text=True)
    check('%s still passes (ALL PASSED)' % t, q.returncode == 0 and 'ALL PASSED' in q.stdout)
print('FAILED %d' % bad if bad else 'ALL PASSED'); sys.exit(1 if bad else 0)
