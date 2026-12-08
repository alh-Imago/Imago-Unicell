"""test_crc_files_v5.py (ledger #1834): crc_files_v5 without a card: --shell is taken out of the arguments (both forms) and defaults to score_shell_v43; the runner is built on the shell module that was asked for (the rig holds
score_shell_v43 or score_shell_v42, no card is needed to build it); the probe it installs is removed again by release(); main() passes every other option on to v4 (a fake runner, a MATCH line, the timing report); and the v4 and v3 test files still pass."""
import os, sys, io, struct, zlib, tempfile, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import crc_files_v5 as V
bad = 0
def check(name, cond):
    global bad; print('%-120s %s' % (name, 'ok' if cond else 'FAIL')); bad += (not cond)
check('--shell is removed from the arguments and the default is score_shell_v43', V.split_shell(['f', '--build', 'x']) == (['f', '--build', 'x'], 'score_shell_v43'))
check('--shell MODULE and --shell=MODULE both work and leave the other arguments in order', V.split_shell(['--shell', 'score_shell_v42', 'f']) == (['f'], 'score_shell_v42') and V.split_shell(['f', '--shell=score_shell_v42', '--lw', '5']) == (['f', '--lw', '5'], 'score_shell_v42'))
import jtagport_v2 as J
ex = J.JtagSerial.exchange
r = V.TimedRunner5('ht4s8u32n2i1024d8192j128', 4, 0)
check('the runner holds score_shell_v43 by default (no card needed to build it)', r.rig.S.VERSION == 'v43' and r.shell == 'score_shell_v43')
check('the probe is installed while the runner exists', J.JtagSerial.exchange is not ex)
r.release()
check('release() takes the probe off again (exchange is the original)', J.JtagSerial.exchange is ex)
r = V.TimedRunner5('ht4s8u32n2i1024d8192', 4, 0, shell='score_shell_v42'); check('--shell score_shell_v42 builds the runner on v42', r.rig.S.VERSION == 'v42'); r.release()
class Fake:
    def __init__(self): self.rounds = [(1, [('add+checks', dict(s=1.0, scans=2, out=2, inn=2, cmd=0.1, exch=0.2, sleep=0.1)), ('load', dict(s=1.0, scans=2, out=2, inn=2, cmd=0.1, exch=0.2, sleep=0.1)), ('wait', dict(s=1.0, scans=2, out=2, inn=2, cmd=0.1, exch=0.2, sleep=0.1)), ('readback', dict(s=1.0, scans=2, out=2, inn=2, cmd=0.1, exch=0.2, sleep=0.1))])]
    def run(self, chunks): return [zlib.crc32(struct.pack('<%dI' % len(c), *c)) & 0xFFFFFFFF for c in chunks], dict(card_ms=1.0)
tmp = tempfile.mkdtemp(); p = os.path.join(tmp, 'f.bin'); open(p, 'wb').write(bytes(range(250)))
buf = io.StringIO(); rc = V.main([p, '--shell', 'score_shell_v43', '--chunk', '10'], runner_factory=lambda a: Fake(), out=lambda s='': buf.write(str(s) + '\n')); o = buf.getvalue()
check('main(): --shell and --chunk 10 accepted, exit 0, MATCH, then the TIMING REPORT', rc == 0 and 'MATCH' in o and 'TIMING REPORT' in o and o.index('MATCH') < o.index('TIMING REPORT'))
for t in ('test_crc_files_v4.py', 'test_crc_files_v3.py'):
    q = subprocess.run([sys.executable, os.path.join(HERE, t)], capture_output=True, text=True)
    check('%s still passes (ALL PASSED)' % t, q.returncode == 0 and 'ALL PASSED' in q.stdout)
print('FAILED %d' % bad if bad else 'ALL PASSED'); sys.exit(1 if bad else 0)
