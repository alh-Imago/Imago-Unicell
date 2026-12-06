#!/usr/bin/env python3
"""crc_files_v9.py (ledger #1846): crc_files_v8 (left as it is) with the whole text of a failed `run` in the NO ANSWER error.  v3's CardRunner.run keeps only the last 400 characters of the shell's output when the answer is missing, so a link error (wrong marker, no answer) lost its first words (#1840: "...d is its scan window 128 bytes?" was all that was left).  v9 keeps the last 1,500 characters (the failed run's own output, not the earlier ones), in the error and in the failure report.  Nothing else changed; a run that works prints exactly what v8 prints.
Usage as crc_files_v8:
  nix shell nixpkgs#openocd --command python3 crc_files_v9.py ../docs/manual.html --build ht4s8u32n2i1024d8192j128
Exit codes as crc_files_v3."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import crc_files_v3 as C3, crc_files_v4 as V4, crc_files_v5 as V5, crc_files_v6 as V6, crc_files_v7 as V7, crc_files_v8 as V8

KEEP = 1500

class TimedRunner9(V8.TimedRunner8):
    def __init__(self, *a, **kw):
        V8.TimedRunner8.__init__(self, *a, **kw)
        self.last_run_text = None; orig = self.rig.do
        def do(cmd, *x, **k):
            r = orig(cmd, *x, **k)
            if cmd == 'run': self.last_run_text = r[0]
            return r
        self.rig.do = do
    def run(self, chunks):
        self.last_run_text = None
        try: return V8.TimedRunner8.run(self, chunks)
        except C3.RunnerError as e:
            if str(e).startswith('NOANSWER: ') and self.last_run_text is not None and self.last_run_text.strip() and 'NOANSWER: no results file' != str(e) and not str(e).startswith('NOANSWER: answers for'):
                full = 'NOANSWER: ' + self.last_run_text.strip()[-KEEP:]
                if self.failed: self.failed[-1] = self.failed[-1][:-1] + ('%s: %s' % (type(e).__name__, full),)
                raise C3.RunnerError(full) from None
            raise

def main(argv=None, runner_factory=None, out=print):
    asked = any(x == '--shell' or x.startswith('--shell=') for x in (argv if argv is not None else sys.argv[1:]))
    argv, shell = V5.split_shell(argv); shell = shell if asked else 'score_shell_v45'; argv = V4.plan_name(argv); made = []
    out(V7.describe())
    def factory(a):
        r = runner_factory(a) if runner_factory else TimedRunner9(a.build, a.blocks, a.lw, say=out, shell=shell)
        made.append(r); return r
    rc = C3.main(argv, runner_factory=factory, out=out)
    for r in made:
        if hasattr(r, 'rounds'): V4.report(r, out)
        V6.report_failures(r, out)
    return rc

if __name__ == '__main__': sys.exit(main())
