#!/usr/bin/env python3
"""crc_files_v10.py (ledger #1847): crc_files_v9 (left as it is) with the timing probe wrapping scblocks_v9 and the default shell score_shell_v46, whose runs take their waits from SCORE_RESET_WAIT (after each block reset, default 0.2 s), SCORE_SETUP_WAIT (after the setup, default 0.3 s) and, through host_sc, SCORE_FLUSH_WAIT (when a run opens the board, default 0.2 s).  With none of them set it does what v9 does.  v9's probe wraps scblocks_v8 and would miss the phase markers under shell v46.
Usage as crc_files_v9, for example
  SCORE_RESET_WAIT=0.05 SCORE_SETUP_WAIT=0.05 SCORE_FLUSH_WAIT=0.05 nix shell nixpkgs#openocd --command python3 crc_files_v10.py ../docs/manual.html --build ht4s8u32n2i1024d8192j128
Exit codes as crc_files_v3."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import crc_files_v3 as C3, crc_files_v4 as V4, crc_files_v5 as V5, crc_files_v6 as V6, crc_files_v7 as V7, crc_files_v8 as V8, crc_files_v9 as V9

class Probe10(V8.Probe8):
    def __init__(self, blocks_module=None, **kw):
        if blocks_module is None:
            import scblocks_v9; blocks_module = scblocks_v9
        V8.Probe8.__init__(self, blocks_module=blocks_module, **kw)

class TimedRunner10(V9.TimedRunner9):
    def __init__(self, build, blocks, lw, say=print, probe=None, shell='score_shell_v46'):
        V9.TimedRunner9.__init__(self, build, blocks, lw, say=say, probe=probe or Probe10().install(), shell=shell)

def waits():
    return ', '.join('%s=%s' % (k, os.environ.get(k) or 'default') for k in ('SCORE_RESET_WAIT', 'SCORE_SETUP_WAIT', 'SCORE_FLUSH_WAIT'))

def main(argv=None, runner_factory=None, out=print):
    asked = any(x == '--shell' or x.startswith('--shell=') for x in (argv if argv is not None else sys.argv[1:]))
    argv, shell = V5.split_shell(argv); shell = shell if asked else 'score_shell_v46'; argv = V4.plan_name(argv); made = []
    out(V7.describe()); out('waits: ' + waits())
    def factory(a):
        r = runner_factory(a) if runner_factory else TimedRunner10(a.build, a.blocks, a.lw, say=out, shell=shell)
        made.append(r); return r
    rc = C3.main(argv, runner_factory=factory, out=out)
    for r in made:
        if hasattr(r, 'rounds'): V4.report(r, out)
        V6.report_failures(r, out)
    return rc

if __name__ == '__main__': sys.exit(main())
