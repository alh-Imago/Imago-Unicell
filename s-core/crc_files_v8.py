#!/usr/bin/env python3
"""crc_files_v8.py (ledger #1844): crc_files_v7 (left as it is) with the timing probe wrapping scblocks_v8 (batched readback) and the default shell score_shell_v44, which imports it.  v7's probe wraps scblocks_v7 and would miss the phase markers under shell v44.
Usage as crc_files_v7 (the link layer is jtagport_v3 unless SCORE_JTAGPORT=v2):
  nix shell nixpkgs#openocd --command python3 crc_files_v8.py ../docs/manual.html --build ht4s8u32n2i1024d8192j128
Exit codes as crc_files_v3."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import crc_files_v3 as C3, crc_files_v4 as V4, crc_files_v5 as V5, crc_files_v6 as V6, crc_files_v7 as V7

class Probe8(V7.Probe7):
    def __init__(self, blocks_module=None, **kw):
        if blocks_module is None:
            import scblocks_v8; blocks_module = scblocks_v8
        V7.Probe7.__init__(self, blocks_module=blocks_module, **kw)

class TimedRunner8(V6.TimedRunner6):
    def __init__(self, build, blocks, lw, say=print, probe=None, shell='score_shell_v44'):
        V6.TimedRunner6.__init__(self, build, blocks, lw, say=say, probe=probe or Probe8().install(), shell=shell)

def main(argv=None, runner_factory=None, out=print):
    asked = any(x == '--shell' or x.startswith('--shell=') for x in (argv if argv is not None else sys.argv[1:]))
    argv, shell = V5.split_shell(argv); shell = shell if asked else 'score_shell_v44'; argv = V4.plan_name(argv); made = []
    out(V7.describe())
    def factory(a):
        r = runner_factory(a) if runner_factory else TimedRunner8(a.build, a.blocks, a.lw, say=out, shell=shell)
        made.append(r); return r
    rc = C3.main(argv, runner_factory=factory, out=out)
    for r in made:
        if hasattr(r, 'rounds'): V4.report(r, out)
        V6.report_failures(r, out)
    return rc

if __name__ == '__main__': sys.exit(main())
