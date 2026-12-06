"""test_score_execute_fast_v1.py (ledger #1851): score_shell_v47's PLAIN_LINE fast path gives the same words as shlex.split(line, comments=True) for every line it accepts (random lines over the allowed characters and over a wider set), refuses lines with quotes, backslashes, '#', tabs or other characters, and execute() hands a command the same words either way."""
import os, sys, random, shlex, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import score_shell_v47 as S
bad = 0
def check(name, cond, extra=''):
    global bad; print('%-112s %s %s' % (name, 'ok' if cond else 'FAIL', extra)); bad += (not cond)
r = random.Random(5); ok_chars = 'abcXYZ0189 _.,:=+/-'; wide = ok_chars + '"\'\\#\t$~*?;&|<>()[]{}!%^@`\n\x0b\xa0é'
diff = 0; accepted = 0
for _ in range(40000):
    line = ''.join(r.choice(ok_chars) for _ in range(r.randrange(1, 40))).strip()
    if not line or line.startswith('#'): continue
    if S.PLAIN_LINE.match(line):
        accepted += 1
        if line.split() != shlex.split(line, comments=True): diff += 1
check('every accepted line (%d random lines over the allowed characters) has the same words under split() and shlex' % accepted, accepted > 30000 and diff == 0)
acc_w = diff_w = refused = 0
for _ in range(60000):
    line = ''.join(r.choice(wide) for _ in range(r.randrange(1, 30))).strip()
    if not line or line.startswith('#'): continue
    if S.PLAIN_LINE.match(line):
        acc_w += 1
        if line.split() != shlex.split(line, comments=True): diff_w += 1
    else: refused += 1
check('over a wider set (quotes, backslash, #, tab, newline, unicode space, shell symbols): same words wherever it accepts (%d accepted, %d sent to shlex)' % (acc_w, refused), diff_w == 0 and refused > 0)
for bad_line in ('add x "a b"', "add x 'a'", 'add x a\\ b', 'add x 1 # note', 'add\tx 1', 'use a~b', 'add x 1;2', 'add é'):
    check('a line with a special character goes to shlex: %r' % bad_line, S.PLAIN_LINE.match(bad_line) is None)
for good in ('add crc32 1 2 3', 'set blocks 4', 'use ht4s8u32n2i1024d8192j128', 'set lw 0', 'add vsum -5 +6 0x1f 3.5 a=b,c:d/e'):
    check('a plain line is taken by the fast path: %r' % good, S.PLAIN_LINE.match(good) is not None and good.split() == shlex.split(good, comments=True))
# execute() passes the same words
sh = S.Shell.__new__(S.Shell); got = []
sh.cmds = {'probe': (lambda args: got.append(list(args)), 'probe')}; sh.before_command = lambda c: None; sh.err = lambda m: got.append(('err', m))
for line in ('probe 1 2 3', 'probe "a b" c', 'probe a # comment', "probe 'x y' 2", 'PROBE 7 8', 'probe  1   2'):
    sh.execute(line)
check('execute() gives a command the same words as before (quotes and comments still handled)', got == [['1', '2', '3'], ['a b', 'c'], ['a'], ['x y', '2'], ['7', '8'], ['1', '2']], str(got))
line = 'add crc32 ' + ' '.join(str(r.getrandbits(32)) for _ in range(1000))
t0 = time.perf_counter(); [shlex.split(line, comments=True) for _ in range(200)]; ts = time.perf_counter() - t0
t0 = time.perf_counter(); [line.split() for _ in range(200)]; tf = time.perf_counter() - t0
check('a 1,000-number add line: split() is at least 10 times faster than shlex here', ts / tf >= 10, '%.2f ms against %.3f ms a line (%.0f times)' % (ts / 200 * 1000, tf / 200 * 1000, ts / tf))
print('\n%s' % ('ALL OK' if not bad else '%d FAILED' % bad)); sys.exit(1 if bad else 0)
