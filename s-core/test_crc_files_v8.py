"""test_crc_files_v8.py (ledger #1844): crc_files_v8 probes scblocks_v8 and defaults to score_shell_v44 (an explicit --shell is kept).  No card."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import crc_files_v8 as V, scblocks_v8 as S8, scblocks_v7 as S7
bad = 0
def check(name, cond):
    global bad; print('%-110s %s' % (name, 'ok' if cond else 'FAIL')); bad += (not cond)
P = V.Probe8(serial_class=object, scanner_class=object)
check('Probe8 wraps scblocks_v8 by default', P.blk is S8)
P = V.Probe8(serial_class=object, scanner_class=object, blocks_module=S7); check('a blocks module given by the caller is kept', P.blk is S7)
seen = []
class R:
    pass
def run(argv):
    seen.clear()
    def fake_main(a, runner_factory=None, out=print): seen.append(runner_factory); return 0
    old = V.C3.main; V.C3.main = fake_main
    try: V.main(argv, runner_factory=lambda a: ('F', a), out=lambda s='': None)
    finally: V.C3.main = old
    return seen
import types
orig = V.TimedRunner8.__init__; got = {}
def spy(self, build, blocks, lw, say=print, probe=None, shell='score_shell_v44'): got['shell'] = shell
V.TimedRunner8.__init__ = spy
try:
    for argv, want in ((['x.html', '--build', 'b'], 'score_shell_v44'), (['x.html', '--shell', 'score_shell_v43'], 'score_shell_v43'), (['x.html', '--shell=score_shell_v44'], 'score_shell_v44')):
        def fake_main(a, runner_factory=None, out=print):
            ns = types.SimpleNamespace(build='b', blocks=1, lw=0); runner_factory(ns); return 0
        old = V.C3.main; V.C3.main = fake_main
        try: V.main(argv, out=lambda s='': None)
        except Exception as e: got['err'] = repr(e)
        finally: V.C3.main = old
        check('shell for %r is %s' % (argv[1:], want), got.get('shell') == want)
finally: V.TimedRunner8.__init__ = orig
print('\n%s' % ('ALL OK' if not bad else '%d FAILED' % bad)); sys.exit(1 if bad else 0)
