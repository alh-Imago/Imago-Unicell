#!/usr/bin/env python3
"""crc_files_v7.py (ledger #1839): crc_files_v6 (left as it is) with the timing probe following the link layer that is in use.
host_sc.Board uses jtagport_v2 unless the environment has SCORE_JTAGPORT=v3 (then jtagport_v3: same bytes on the wire, cheaper Python work per scan).  v6's probe wraps jtagport_v2's exchange, so under v3 it would count no scans; v7 wraps the class that is really used and prints one line saying which link layer and drscan field size it is.
Usage as crc_files_v6, for example
  SCORE_JTAGPORT=v3 nix shell nixpkgs#openocd --command python3 crc_files_v7.py ../docs/manual.html --build ht4s8u32n2i1024d8192j128
Optional experiment (only with v3): SCORE_JTAG_FIELD=64 sends 64-bit drscan fields (default 32).  Exit codes as crc_files_v3."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import crc_files_v3 as C3, crc_files_v4 as V4, crc_files_v5 as V5, crc_files_v6 as V6

def link_module(env=None):
    env = os.environ if env is None else env
    if env.get('SCORE_JTAGPORT') == 'v3':
        import jtagport_v3; return jtagport_v3
    import jtagport_v2; return jtagport_v2

class Probe7(V6.Probe6):
    def __init__(self, serial_class=None, **kw):
        if serial_class is None: serial_class = link_module().JtagSerial
        V6.Probe6.__init__(self, serial_class=serial_class, **kw)

class TimedRunner7(V6.TimedRunner6):
    def __init__(self, build, blocks, lw, say=print, probe=None, shell='score_shell_v43'):
        V6.TimedRunner6.__init__(self, build, blocks, lw, say=say, probe=probe or Probe7().install(), shell=shell)

def describe(mod=None):
    mod = mod or link_module()
    return 'link layer: %s%s' % (mod.__name__, (', drscan field %d bits' % mod.FIELD) if hasattr(mod, 'FIELD') else '')

def main(argv=None, runner_factory=None, out=print):
    argv, shell = V5.split_shell(argv); argv = V4.plan_name(argv); made = []
    out(describe())
    def factory(a):
        r = runner_factory(a) if runner_factory else TimedRunner7(a.build, a.blocks, a.lw, say=out, shell=shell)
        made.append(r); return r
    rc = C3.main(argv, runner_factory=factory, out=out)
    for r in made:
        if hasattr(r, 'rounds'): V4.report(r, out)
        V6.report_failures(r, out)
    return rc

if __name__ == '__main__': sys.exit(main())
