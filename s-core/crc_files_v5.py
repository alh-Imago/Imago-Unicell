#!/usr/bin/env python3
# v5 (ledger #1834): crc_files_v4 is left as it is; this one runs it with a CHOICE of shell (--shell, default score_shell_v43: `add` checks an independent job alone, so adding the jobs of a round no longer costs about n squared, #1833).  Everything else (options, the CRC lines, the timing report) is v4 and v3 unchanged.
"""crc_files_v5.py (ledger #1834): crc_files_v4 (CRC-32 of local files on the card, checked against zlib, with the timing report) driving score_shell_v43 by default.
Usage: the same as crc_files_v4, plus  --shell MODULE  (default score_shell_v43; score_shell_v42 gives the old behaviour for a comparison):
  nix shell nixpkgs#openocd --command python3 crc_files_v5.py ../docs/manual.html --build ht4s8u32n2i1024d8192j128
Exit codes as crc_files_v3."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import crc_files_v4 as V4

class TimedRunner5(V4.TimedRunner):
    """crc_files_v4's TimedRunner with the shell module a parameter (v3's CardRunner names score_shell_v42 in its code)"""
    def __init__(self, build, blocks, lw, say=print, probe=None, shell='score_shell_v43'):
        import importlib, scale_t1_t2_v5 as T
        self.say = say; self.build = build; self.blocks = blocks; self.lw = lw; self.shell = shell
        self.rig = T.Rig(shell_module=importlib.import_module(shell), build=build, blocks=blocks, say=say)
        self.probe = probe or V4.Probe().install(); self.rounds = []

def split_shell(argv):
    """-> (argv without --shell, the shell module name)"""
    argv = list(argv if argv is not None else sys.argv[1:]); shell = 'score_shell_v43'; out = []; i = 0
    while i < len(argv):
        if argv[i] == '--shell' and i + 1 < len(argv): shell = argv[i + 1]; i += 2; continue
        if argv[i].startswith('--shell='): shell = argv[i][8:]; i += 1; continue
        out.append(argv[i]); i += 1
    return out, shell

def main(argv=None, runner_factory=None, out=print):
    argv, shell = split_shell(argv)
    factory = runner_factory or (lambda a: TimedRunner5(a.build, a.blocks, a.lw, say=out, shell=shell))
    return V4.main(argv, runner_factory=factory, out=out)

if __name__ == '__main__': sys.exit(main())
