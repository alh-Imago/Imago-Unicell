"""test_crc_files_v4.py (ledger #1832): the timing probe of crc_files_v4.py without a card.
The probe is put on the real JtagSerial class with the link model of test_jtagport_v2 (so every scan the model sees must be counted, and the bytes each scan carried must add up to what was written
and read), on stand-ins for OpenOcdScanner, scblocks_v7 and time; the four phases are cut at the marks the three scblocks calls make; uninstall puts every wrapped call back; the report is printed
from a fake runner; and crc_files_v3's own test file still passes on the unchanged v3 (v4 only wraps it)."""
import os, sys, io, time, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import crc_files_v4 as V, jtagport_v2 as J
from test_jtagport_v2 import make
bad = 0
def check(name, cond):
    global bad; print('%-120s %s' % (name, 'ok' if cond else 'FAIL')); bad += (not cond)
class FakeScanner:
    def cmd(self, c): time.sleep(0.001); return 'x'
class FakeBlocks:
    @staticmethod
    def cmds_setup(plans, reset=True): return ['setup']
    @staticmethod
    def cmds_start(plans): return ['start']
    @staticmethod
    def verify_all(tasks, plans, far_r): return []
class FakeTime:
    sleep = staticmethod(lambda x: time.sleep(x))
orig = dict(ex=J.JtagSerial.exchange, cmd=FakeScanner.cmd, setup=FakeBlocks.cmds_setup, start=FakeBlocks.cmds_start, ver=FakeBlocks.verify_all, sleep=FakeTime.sleep)
P = V.Probe(serial_class=J.JtagSerial, scanner_class=FakeScanner, blocks_module=FakeBlocks, time_module=FakeTime).install()
check('install wraps the five calls (exchange, cmd, sleep and the three scblocks list functions)', J.JtagSerial.exchange is not orig['ex'] and FakeScanner.cmd is not orig['cmd'] and FakeBlocks.verify_all is not orig['ver'] and FakeTime.sleep is not orig['sleep'])
for k in (32, 128):
    P.scans = P.out = P.inn = 0; P.marks = []
    s, m = make(lambda b: [b ^ 0xFF], k=k)                      # JtagSerial.__init__ makes two priming scans: they are counted too
    P.mark('round_start'); FakeBlocks.cmds_setup([]); data = bytes(range(256)) * 4        # 1,024 bytes out, 1,024 echoed back
    s.write(data); s.flush(); FakeBlocks.cmds_start([])
    got = s.read(1024); FakeBlocks.verify_all([], [], None); FakeTime.sleep(0.01); P.mark('round_end')
    check('window %3d: the probe counts every scan the model saw (%d) and the bytes: %d sent, %d received' % (k, m.scans, P.out, P.inn), P.scans == m.scans and P.out == 1024 and P.inn == 1024 and got == bytes(b ^ 0xFF for b in data))
    ph = dict(P.phases(0)); tot = sum(d['scans'] for d in ph.values() if d)
    check('window %3d: the four phases cover the marked scans exactly (the %d priming scans came before round_start)' % (k, 2), tot == m.scans - 2 and set(ph) == {'add+checks', 'load', 'wait', 'readback'})
    check('window %3d: bytes sent are all in the load phase (%d), the echoed bytes arrive in load or wait, none in readback' % (k, ph['load']['out']), ph['load']['out'] + ph['wait']['out'] == 1024 and ph['readback']['out'] == 0)
check('the sleep of 0.01 s is counted as sleep time (0.009 to 0.1 s)', 0.009 < P.sleep_s < 0.1)
FakeScanner().cmd('x'); check('OpenOCD time is counted around cmd (at least 1 ms for one call)', P.cmd_s >= 0.001)
# a round with a missing marker (no verify_all call): the phase after the missing mark has zero length, nothing raises
P.marks = []; P.mark('round_start'); FakeBlocks.cmds_setup([]); FakeBlocks.cmds_start([]); P.mark('round_end'); ph = dict(P.phases(0))
check('a round without the wait_end marker still gives four phases: the wait has zero seconds and zero scans, and the four add up to the whole round', ph['wait']['scans'] == 0 and abs(ph['wait']['s']) < 1e-9 and abs(sum(d['s'] for d in ph.values()) - (P.marks[-1][1] - P.marks[0][1])) < 1e-9)
P.uninstall()
check('uninstall puts all five calls back', J.JtagSerial.exchange is orig['ex'] and FakeScanner.cmd is orig['cmd'] and FakeBlocks.cmds_setup is orig['setup'] and FakeBlocks.cmds_start is orig['start'] and FakeBlocks.verify_all is orig['ver'] and FakeTime.sleep is orig['sleep'])
# the real classes: installing and uninstalling leaves jtagport / jtagport_v2 / scblocks_v7 / time as they were
import jtagport, scblocks_v7
real = (J.JtagSerial.exchange, jtagport.OpenOcdScanner.cmd, scblocks_v7.cmds_setup, scblocks_v7.cmds_start, scblocks_v7.verify_all, time.sleep)
Q = V.Probe().install(); Q.uninstall()
check('Probe() on the real classes: installed and removed, every call is the original again', real == (J.JtagSerial.exchange, jtagport.OpenOcdScanner.cmd, scblocks_v7.cmds_setup, scblocks_v7.cmds_start, scblocks_v7.verify_all, time.sleep))
# the report from a fake runner
def D(s, scans, out, inn, cmd, exch, sleep): return dict(s=s, scans=scans, out=out, inn=inn, cmd=cmd, exch=exch, sleep=sleep)
r1 = [('add+checks', D(1.0, 10, 20, 20, 0.1, 0.2, 0.0)), ('load', D(5.0, 100, 12800, 0, 3.0, 4.0, 1.1)), ('wait', D(1.0, 30, 100, 60, 0.4, 0.5, 0.3)), ('readback', D(0.5, 40, 80, 80, 0.3, 0.4, 0.0))]
class FR:
    rounds = [(50, r1), (13, r1)]
buf = io.StringIO(); V.report(FR, out=lambda s='': buf.write(str(s) + '\n')); o = buf.getvalue()
check('the report has a table per round and one for all rounds, with the four phase names and the total line', 'round 1 (50 jobs)' in o and 'round 2 (13 jobs)' in o and 'all 2 round(s)' in o and all(n in o for n in ('add+checks', 'load', 'wait', 'readback')) and ' all ' in o)
tot = V.add_up([r1, r1]); lo = dict(tot)['load']
check('add_up: two equal rounds double seconds and scans (load 10.00 s, 200 scans, 25,600 bytes out)', abs(lo['s'] - 10.0) < 1e-9 and lo['scans'] == 200 and lo['out'] == 25600)
check('the load row shows 128.0 bytes out per scan (12,800 bytes / 100 scans)', ' 128.0 ' in o)
check('the load row shows ms per scan = exchange seconds / scans = 4.0 s / 100 = 40.000', '  40.000 |' in o)
# main(): runs crc_files_v3 unchanged through a runner factory and prints the report after the CRC lines
import struct, zlib, tempfile
class Fake:
    rounds = []
    def __init__(self): self.rounds = [(1, r1)]
    def run(self, chunks): return [zlib.crc32(struct.pack('<%dI' % len(c), *c)) & 0xFFFFFFFF for c in chunks], dict(card_ms=1.0)
tmp = tempfile.mkdtemp(); p = os.path.join(tmp, 'f.bin'); open(p, 'wb').write(bytes(range(200)))
buf = io.StringIO(); rc = V.main([p], runner_factory=lambda a: Fake(), out=lambda s='': buf.write(str(s) + '\n')); o = buf.getvalue()
check('main(): exit 0, the MATCH line of v3 is there, then the TIMING REPORT', rc == 0 and 'MATCH' in o and o.index('MATCH') < o.index('TIMING REPORT'))
# --plan on a build name that ends in j<K>: v3 alone read no shared RAM size from it (a plan on 256 words); v4 plans it on 8,192
bigf = os.path.join(tmp, 'plan.bin'); open(bigf, 'wb').write(bytes(range(256)) * 60)
b3 = io.StringIO(); import crc_files_v3 as C3; C3.main(['--plan', '--build', 'ht4s8u32n2i1024d8192j128', bigf], out=lambda s='': b3.write(str(s) + '\n'))
b4 = io.StringIO(); rc4 = V.main(['--plan', '--build', 'ht4s8u32n2i1024d8192j128', bigf], out=lambda s='': b4.write(str(s) + '\n'))
check('--plan with a j name: v3 plans on 256 shared words (its limit, found here), v4 plans on 8192, exit 0', 'shared RAM 256' in b3.getvalue() and 'shared RAM 8192' in b4.getvalue() and rc4 == 0)
# crc_files_v3's own test file still passes (nothing in v3 was changed)
r = subprocess.run([sys.executable, os.path.join(HERE, 'test_crc_files_v3.py')], capture_output=True, text=True)
check('test_crc_files_v3.py still passes (ALL PASSED)', r.returncode == 0 and 'ALL PASSED' in r.stdout)
print('FAILED %d' % bad if bad else 'ALL PASSED'); sys.exit(1 if bad else 0)
