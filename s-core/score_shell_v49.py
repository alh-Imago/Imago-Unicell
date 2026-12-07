#!/usr/bin/env python3
"""score_shell_v49.py (ledger #1908): score_shell_v48.py (left as proven) with four plain-words fixes found on 7 Dec (#1905 to #1907) and nothing else changed: (1) a read that fails with the shape of a wrong scan window (not an S-Core build, window of N bytes more than 32, wrong marker) now adds: if the build name ends in j<N>, `use BUILD` first or start with SCORE_JTAG_K=<N>; (2) with no build chosen yet the shell no longer removes a SCORE_JTAG_K that the user set in the environment (v48 did, so `card` ignored SCORE_JTAG_K=128); (3) a design that needs waves and has lw=auto jobs now says so and what to do, instead of "does not fit on the loaded build even on its own"; (4) `import` (import_shell_v2.py) names a data file or folder that is not there.
(Old header of v48:) score_shell_v48.py (ledger #1902): score_shell_v47.py (left as proven) plus the command `import` (import_shell_v1.py over import_engine_v1.py): a data file or folder through an import recipe (a commands listing, mixtures, tables), or a batch file applied to one column / row / the bytes of a data file ({data} in the batch).  Nothing else changed.
(Old header of v47:) score_shell_v47.py (ledger #1851): score_shell_v47.py (left as proven) splitting a command line into words with str.split() when the line holds only letters, digits, spaces and . , : = + / - _ (no quote, backslash, # or other character shlex treats specially), and with shlex as before otherwise.  The tokens are the same (tested); a 1,000-number `add` line is tokenised about 20 times faster (profile #1850: shlex.split was 0.55 s of the 0.60 s the 50 `add` commands of a round cost).  Nothing else changed.
(Old header of v46:) score_shell_v47.py (ledger #1847): score_shell_v47.py (left as proven) importing scblocks_v9 (the waits after a block reset and after the setup can be set by SCORE_RESET_WAIT / SCORE_SETUP_WAIT; unset = as v45).  Nothing else changed.
(Old header of v45:) score_shell_v47.py (ledger #1846): score_shell_v47.py (left as proven) importing score_build_v9: `build collect` writes the test batches with score_testgen_v4 (a j<K> build gets its scan window noted in the files and parses; v3 could not name it).  Nothing else changed.
(Old header of v44:) score_shell_v47.py (ledger #1844): score_shell_v47.py (left as proven) importing scblocks_v8 (at the two places v43 imported scblocks_v7): on the JTAG card a run reads its results back in a few big batches instead of one word at a time (the manual CRC readback was 3,260 scans and about 3 s).  Nothing else changed; a board on a serial port is read as before.  Text of v43 follows.
(Old header of v43:) score_shell_v47.py (ledger #1834): score_shell_v42.py (left as proven) with ONE change: `add` of a job that does not read another job's answers (no from= / argfrom=) checks only that job (self.validate([job], ...)) instead of re-checking and re-writing EVERY job added so far; the check of each job at `add` time is unchanged, a job with from= / argfrom= is still checked together with all the earlier jobs.  Found by the timing report of #1833 (the manual CRC spent 7.75 s of host time in `add`; profile: add -> validate -> tasks -> tmpfile -> json.dump of the whole job list each time, so n adds cost about n squared).  Text of v42 follows.
(Old header of v42:) score_shell_v42.py (ledger #1828): score_shell_v41.py (left as proven) with the JTAG scan WINDOW as a build setting: `pick` and `build` take `jk=BYTES` (1 to 255, level 6; default 32), build names may end in j<JK>, and whenever the shell holds a build (use, load, a stamped card) it sets the environment variable SCORE_JTAG_K to that build's window (read by jtagport_v2, which host_sc.py now uses) so every run talks to the card with the right scan width; a build without a window of its own leaves it unset (32).  Imports score_pick_v10, score_build_v8, score_store_v6, score_names_v3.
(Old header of v41:) score_shell_v41.py (ledger #1814): score_shell_v40.py (left as proven) importing score_pick_v9 and score_build_v7: the shared RAM can be 8192 words (level 6 builds, sc_sys_v31).  Text of v40 follows.
score_shell_v40.py (ledger #1813): score_shell_v39.py (left as proven) with ONE change: `usage` reads card_usage_v2.py and warns, per block, when the dispatcher's launch_err counter is not 0 (a launch whose fit check failed is still carried out; nothing showed it before).
score_shell_v39.py (ledger #1795): score_shell_v39.py (left as it is) with the SHARED RAM size in `pick` and `build`: the option `dsh=N` (a power of two from 32 to 8192; default 256 as every build so far), build names ending in d<N> (ht4s8u32n2i1024d4096) accepted by `build`, `use` and `load` (score_pick_v8, score_store_v5, score_build_v6, score_names_v2, score_testgen_v3: the report adds a block RAM line, `build collect` records the block RAM tiles, `use` sets the shell's dsh from the build, the test batch of a bigger build adds big-window jobs).  Nothing else changed.
score_shell_v39.py (ledger #1785): score_shell_v37.py (left as it is) with ONE change: `load` first closes the OpenOCD links that earlier `run`s of this shell left open.  scblocks opens a link for every run and never closes it, jtagport closes them only when the program ends, so a later `load` (a separate openFPGALoader process) could not open the adapter ('unable to open ftdi device: -5') and Alan had to `pkill openocd` first (#1775, #1776, seen again 3 Dec).  v38 records every OpenOCD link opened in this process (the same method as the Rig of scale_t1_t2_v4.py, which gave ten clean reloads in #1775) and closes them just before `load`, not after every run (that would add time to each run).  `release` does the same by hand.  Nothing else changed.  score_shell_v37.py (ledger #1759): score_shell_v36.py (left as it is) with two additions to `loop`, both about the 1.35 s a round of #1758: (1) after the loop it prints WHERE the time went, in seconds per phase over all rounds (the link check, the card check, the program build and load and run by scblocks, the answer check, everything else), measured by timing the shell's own steps as `run` calls them; (2) `quick`: the link check and the card check are done in round 1 only and not repeated (the answer of every round is still compared with the expected one, and a round that fails still stops the loop).  Nothing else is changed.  score_shell_v36.py (ledger #1757): score_shell_v35.py (left as it is) with `loop` printing the seconds each card round took and the total (the round includes the link check and the card check of `run`), "1 round" instead of "1 rounds", and looprun_v2; nothing else is changed.  score_shell_v35.py (ledger #1755): score_shell_v34.py (left as it is) plus `loop` (looprun_v1.py: the loop of INTERPRETER_SCOPE_v2.md section 8): `loop KIND DATA [arg=N] [lw=N] (rounds=N | until=same) max=N [keep=all|last] [dry]` runs ONE job again and again on the card, each round's whole answer becoming the next round's data, checked against the shell's own expected answer every round; `dry` runs the same loop in Python only (no card, nothing loaded).  Nothing else is changed.  score_shell_v34.py (ledger #1749): score_shell_v33.py (left as it is) with score_pick_v7 / score_build_v5 (the second-unit size term of `pick` and `build` fitted on three measured pairs, so 4-block shapes are no longer 14 % low per block for the second unit) and three stale help texts corrected: `set` says lw is 0..5 (5 has worked since #1696), `pick` says LEVEL 0 to 6 (6 = ht), and `make` lists all its steps (it left out sra rol ror min max gt lt eq ne mul diff prefix and the `pair` start).  Nothing else is changed.  score_shell_v33.py (ledger #1744): score_shell_v32.py (left as it is) with (1) the per-job comparison after a run read through ladder_show_v3 with the code store set from the build (v32 always checked programs against 128 words, so after a run on a 1,024-word build a program of 129 words or more gave "JobCompError ... the store has 128" and no MATCH lines), (2) the link check before `run` waits and tries again when the ping fails (LINK_TRIES = 4 tries, LINK_WAIT = 2 s apart), because the USB link was seen to fail for a few commands in a row and then recover (#1743), and (3) a `pause SECONDS` command for batch files.  Nothing else is changed.  score_shell_v32.py (ledger #1740): score_shell_v31.py (left as it is) with a `version` command (and `--version`; the version is also in the start-up line and at the top of `help`), and the `help` list laid out so the explanation no longer sits far to the right of a short command (a long usage line gets its own line with the explanation under it).  Nothing else is changed.  score_shell_v31.py (ledger #1723): score_shell_v30.py (left as it is) with score_pick_v6 / score_build_v4: `pick` and `build` now give a fitted size estimate for level 6 (ht) shapes (and a second-unit term for 32-lane units), and the level 6 note of `pick` names the right lw limit (the unit width, not the slices).  Nothing else is changed.  score_shell_v30.py (ledger #1717): score_shell_v29.py with score_pick_v5 / score_build_v3: the level 6 note of `pick` is corrected (it said "simulation only so far" and "the whole block").  Nothing else is changed.
score_shell_v29.py (ledger #1715): score_shell_v28.py with scbatch_v3 / scblocks_v7: a program (`register`, `make`, a library kind) is checked against the code store the shell is set to (`set imem`, or the build from `use`), not always 128 words, so a program of 129 to 1,024 words can be used on a build that has the room.  Nothing else is changed.
score_shell_v28.py (ledger #1710): score_shell_v27.py with the notice that `use` prints for a level 6 build corrected (it called level 6 untested on the card and said the block was taken whole; both were wrong: level 6 has run on the card since #1693, and a group takes the widest aligned group the block holds, 16 of 24 slices) and it now also names the units per block.  Nothing else changed.  v27 is left as it is.
score_shell_v27.py (ledger #1705): score_shell_v26.py with scblocks_v6 / jobcomp_v5: the setting `fused-split` also cuts a MIXED batch (one with unfused jobs) when every unfused job in it is smaller than the fused job that would run without a unit (#1704).  v26 is left as it is.
score_shell_v26.py (ledger #1701): score_shell_v25.py with scblocks_v5 / jobcomp_v4 and the setting `fused-split` (default on): a batch of only fused jobs never holds more of them than the build has fusion units per block (the n of the build name); the extra ones run in later batches instead of running unfused while holding their slices (#1698, #1700).  `set fused-split off` gives the plans of v25.  v25 is left as it is.
score_shell_v25.py (ledger #1696): score_shell_v24.py with scbatch_v2 / jobcomp_v3 / scblocks_v4 / ladder_show_v2 (the per-job comparison after a run also needed the width 5): `add KIND ... lw=5` on a single job is accepted (v24 refused it: "lw must be 0..4"); whether the build can run it is still decided at plan/run (level 6 only).  v24 is left as it is.
score_shell_v24.py (ledger #1691): score_shell_v23.py with level 6 (ht, sc_sys_v30): score_pick_v4.py, score_build_v2.py, scblocks_v3.py; `use` of a level 6 build lets a job ask for a width wider than the slices of a block, any other build keeps the old rule.  v23 is left as it is.
score_shell_v26.py (ledger #1686): score_shell_v22.py plus `usage [BLOCKS]`, which reads from the card which slices the last run held (card_usage_v1.py: the per-slice busy clocks and the status snapshot), so the size of a fused group and the single slices left can be seen.  Nothing else is changed.  Cloned from score_shell_v22.py (left as proven).
score_shell_v22.py (ledger #1684): score_shell_v21.py using scblocks_v2.py, which no longer refuses a slice count that is not a power of two (so the 24-slice build hs2s24u32n1i1024 can be run).  Nothing else is changed.  Cloned from score_shell_v21.py (left as proven).
score_shell_v26.py (ledger #1673): score_shell_v20.py with score_pick_v3.py (the fit has a unit-width term, so 32-lane shapes are fitted too, and the pick report gives an honest error bound); v20 is unchanged.
score_shell_v20.py (ledger #1665): score_shell_v19.py with the fitted size estimate (score_pick_v2.py) in `pick` and `build`; v19 is unchanged.
score_shell_v19.py (ledger #1646): score_shell_v18.py plus `build`, the Kintex build runner (score_build_v1.py): `build BLOCKS SLICES LANES [UNITS [IMEM [LEVEL]]]` (or `build NAME`) makes the build files in a work folder and checks them, starting nothing; with `go` it starts Vivado in the background (it keeps running if the shell is closed); `build status NAME` says how far it is; `build collect NAME` reads the results back into the store.  Never loads anything onto a card.  Cloned from score_shell_v18.py (left as proven).
score_shell_v18.py (ledger #1643): score_shell_v17.py plus `pick`, the Kintex build picker (score_pick_v1.py, pick_recipe_v1.json): `pick BLOCKS SLICES LANES [UNITS [IMEM [LEVEL]]]` says what a design would take, whether it fits the 80 % target, and prints the exact commands that make it; `pick largest SLICES LANES [UNITS [IMEM [LEVEL]]]` gives the most blocks that fit.  It builds nothing and touches no card.  Cloned from score_shell_v17.py (left as proven).
score_shell_v17.py (ledger #1640): score_shell_v16.py with `builds` listing only the builds for the CURRENT TARGET's card (the fit and `recommended` are then for that card; `builds all` lists every card's, each against its own board).  Cloned from score_shell_v16.py (left as proven).
score_shell_v16.py (ledger #1638): score_shell_v17.py plus the TANG IN THE BUILD CATALOGUE: score_store_v4 (Tang builds from tang_builds_v1.json, board-aware load), `builds` shows every build with its own board, `use` / `load` refuse a build made for the other kind of card, and `load` works for a Tang target (openFPGALoader -b tangnano20k, then the first-read test and the label through its serial port).  Cloned from score_shell_v17.py (left as proven).
score_shell_v15.py (ledger #1626): score_shell_v14.py plus SEVERAL CARDS ON ONE MACHINE (PICKER_SCOPE_v1.md section 3b, stage 0): `card scan` (what is plugged in), `card add ID TYPE ...` / `card remove ID` (the list of targets, kept in ~/.score_shell.json), `card` (lists the targets, then reads the current one), `card ID` (makes ID the current target: its own link, adapter and card state); the prompt shows the current target; with no targets registered the shell behaves exactly as v14.  v14 is left as proven. Text of v14 follows:
score_shell_v15.py (ledger #1620): score_shell_v13.py plus `register NAME FILE.s ... traps`: a program that is MEANT to trap (a trap test: it is not run on the interpreter, its expected answer is zeros), so cause 7 can be tested on the card.  v13 is left as proven. Text of v13 follows:
score_shell_v15.py (ledger #1619): score_shell_v12.py plus the command `trap`, which reads the TRAP CAUSE and address of the jobs from the card (card_trap_v1.py), so the misalignment traps (cause 6 and 7, sc_sys_v29) can be seen on the card.  v12 is left as proven. Text of v12 follows:
score_shell_v17.py (ledger #1598, cloned from score_shell_v17.py which stays as it is): jobio_ext_v2 (multiply LEVEL 0 to 3: high multiply lib_mulhu32, byte-store unit sb/sh through the assembler, byte/half loads; the build's manifest says which) and score_store_v3.  Original text of v11:
score_shell_v17.py - score_shell_v10.py plus the MULTIPLY LIBRARY (ledger #1582: lib_mul32 and the multiply-unit count in job header word 7, through jobio_ext_v1.py; 0 units on every build today, so every program behaves as before), and before that score_shell_v10.py: score_shell_v9.py plus a clear BATCH START and BATCH END banner line around every batch (ledger #1578), and before that score_shell_v9.py: score_shell_v8.py plus ONE NAMED OPENOCD and better link advice (ledger #1568): `set openocd PATH` (saved in ~/.score_shell.json) puts that openocd first on PATH for the shell and everything it starts, so a second openocd on the machine is never picked by mistake (default: the nix build proven on this card, see openocd_path_v1.py); `card` and the run pre-flight say which openocd and version; link_check_v2.py gives specific advice for the all-ones read (header board), "unable to claim usb device" and "no device found"; after a failed read the remembered label is shown as last known and not confirmed.  Before that, v8: score_shell_v7.py with two message fixes found by Alan unplugging the header board in the middle (ledger #1566): when `card` cannot read the card it now says WHY (the helper's own error and what to check, not always "start inside nix shell"), and what the shell remembers says where it learned it (the label read earlier, or loaded in this session).  Before that, v7: score_shell_v6.py plus a LINK CHECK (ledger #1564): before `run` the shell checks that the USB adapter is on the bus and has not dropped since the last check, and pings the card; before `load` and `card` it checks the adapter; a failure stops with a plain sentence (link_check_v2.py), and a LinkError in the middle of a command is followed by what to look at; `set linkcheck off` skips it.  Before that: score_shell_v5.py plus a LABEL IN THE CARD (ledger #1556): after a successful `load` the shell writes the build name, blocks, slices, lanes, units and code words into far RAM (card_label_v1.py) and counts the card's blocks; `card` reads them back, so a new shell or window learns what is on the card without having loaded it; `card stamp BUILD` records a build loaded by hand after checking the board; `run` is refused when the label names another build than the chosen one or the settings ask for more blocks than the card has. score_shell_v5.py was score_shell_v4.py plus the SHELL KNOWS WHAT IT PUT ON THE CARD (ledger #1552): `use` only sets the host's settings and says so; `load` puts a bitstream on the card and the shell remembers which one (`card` command shows it); `run` refuses when the chosen build is not the one loaded in this session, instead of running a design with the wrong block count. score_shell_v4.py was score_shell_v3.py plus WAVES for designs too big for one run (ledger #1547; v1 to v3 are left as proven): `run` splits a design that does not fit the card at once into waves (many jobs, or a huge data set cut by addbig), runs them one after the other and puts the answers together; a job can read the answers of earlier jobs (`add KIND from=J argfrom=J`), which makes a pipeline run stage by stage; `waves` shows the plan without a card. score_shell_v3.py was score_shell_v2.py plus batch scripts (ledger #1541; v1 and v2 are left as proven): command `batch FILE [continue]`, and `-f FILE` / `-c CMDS` now stop at the first error and exit with code 1 (`-k` goes on). A batch is a file of the same commands you type (make, add, open, set, use, load, run ...), one per line or separated by ;, # starts a comment: design the jobs and run them in one go. score_shell_v2.py was score_shell_v1.py plus the build store (ledger #1534): commands store, builds, target, fit, use, load; settings imem. An interactive shell for S-Core jobs (the Kintex card, JTAG, job files): type jobs in, save them, plan, run, compare.

    python3 score_shell_v28.py                         interactive (plan and check work with no card)
    nix shell nixpkgs#openocd --command python3 score_shell_v28.py        interactive with the card (run needs openocd)
    python3 score_shell_v28.py -f session.score -q     run a file of commands, then leave
    python3 score_shell_v28.py -c "add vsum 1 2 3; show"

Type `help` for the commands (the same list is in SHELL_v17.md).  The jobs you type are kept in the same JSON format the other tools read (scblocks.py, ledger #1419):
`save mine.json` writes a job file, `open mine.json` reads one.  Colours: errors red, results green, names cyan, numbers yellow; set NO_COLOR=1 or start with --plain
for none.  While you type: Tab completes commands, kinds, settings and file names; with the optional package prompt_toolkit installed the line is also coloured as you type
(a known command green, an unknown one red).  Without it everything works, only the live colouring is missing (SCORE_SHELL_NO_PT=1 switches it off).
score_shell_v17.py was new in ledger #1420; sccli.py (the Tang Nano scheduler shell) is unchanged."""
import scwaves_v1 as WV
import card_label_v1 as CL
import link_check_v2 as LC
import jobio_ext_v2 as JX
import openocd_path_v1 as OP
import time
import re, os, sys, io, json, glob, shlex, tempfile, argparse, contextlib, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import score_store_v6 as ST, make_manifest_v2 as M
import score_pick_v10 as PK, score_build_v9 as BD, score_names_v3 as NM
import score_targets_v1 as TG

# ---------------------------------------------------------------- OpenOCD links left open by `run` (ledger #1785)
RELEASE_WAIT = 1.0   # seconds to let the adapter settle after links were closed (tests set 0)
OPEN_LINKS = []      # every OpenOCD link (jtagport.OpenOcdScanner) opened in this process; jtagport itself closes them only at exit
def watch_links():
    """record each OpenOCD link this process opens (once; safe to call again)"""
    try: import jtagport as JP
    except Exception: return False
    if getattr(JP.OpenOcdScanner, '_shell_watch', None) is not None: JP.OpenOcdScanner._shell_watch = OPEN_LINKS; return True
    orig = JP.OpenOcdScanner.__init__
    def init(s, *a, **k):
        orig(s, *a, **k); JP.OpenOcdScanner._shell_watch.append(s)
    JP.OpenOcdScanner.__init__ = init; JP.OpenOcdScanner._shell_watch = OPEN_LINKS; return True
def release_links(wait=None):
    """close the OpenOCD links this process left open, so the adapter is free for another program; -> how many were open"""
    n = len(OPEN_LINKS)
    for sc in list(OPEN_LINKS):
        try: sc.close()
        except Exception: pass
    del OPEN_LINKS[:]
    wait = RELEASE_WAIT if wait is None else wait
    if n and wait: time.sleep(wait)
    return n
watch_links()

# ---------------------------------------------------------------- colours
C_ON = False
def paint(code, s): return '\033[%sm%s\033[0m' % (code, s) if C_ON else s
def red(s): return paint('31', s)
def green(s): return paint('32', s)
def cyan(s): return paint('36', s)
def yellow(s): return paint('33', s)
def dim(s): return paint('2', s)
def bold(s): return paint('1', s)

# ---------------------------------------------------------------- the library of ready programs (needs no writing)
LIBRARY = {   # kind: (source, expect, out)
    'crc32':   ('programs/crc32.s',   'programs.examples:crc32_ref',   1),
    'vgain':   ('programs/vgain.s',   'programs.examples:vgain_ref',   'same'),
    'vmax':    ('programs/vmax.s',    'programs.examples:vmax_ref',    1),
    'vprefix': ('programs/vprefix.s', 'programs.examples:vprefix_ref', 'same'),
    'vmin':    ('programs/vmin.s',    'programs.examples_v2:vmin_ref', 1),
    'vxor':    ('programs/vxor.s',    'programs.examples_v2:vxor_ref', 'same'),
    'vcount':  ('programs/vcount.s',  'programs.examples_v3:vcount_ref', 1),
}
BUILTIN_KINDS = ('vsum', 'vscale', 'vstress')
MADE = os.path.join(HERE, 'programs', 'made')
def made_names():
    """kinds made earlier with `make` (kept in programs/made/, they survive the shell)"""
    return sorted(os.path.basename(f)[:-5] for f in glob.glob(os.path.join(MADE, '*.json')))
SETTINGS = {  # name: (default, help)
    'blocks':   (1,      'how many blocks of the card to use'),
    'lw':       (None,   'width for every job: 0..5 (2**lw slices fused), auto, or none (each job keeps its own)'),
    'order':    ('auto', 'submit order inside a batch: auto, kind or width'),
    'profile':  (None,   'card profile (sc_calibrate_v1) for auto width, or none'),
    'estimate': (False,  'on: choose a width per job from its length (needs profile and lw auto)'),
    'margin':   (0.10,   'the estimate keeps a mix of widths only if it beats the best single width by this much'),
    'dsh':      (None,   'shared RAM words per block of the build: none = ask the card on run (256 for plan); set it to plan for a bigger build'),
    'far-words': (None,  'far RAM words (65536 on the block-RAM card build): set it to plan for a DDR3 build'),
    'slices':   (None,   'slices per block (only for plan with auto width; a real run asks the board)'),
    'loader':   (None,   'path of the openFPGALoader program; none = the nix one proven on this card, else the one on PATH'),
    'imem':     (None,   'code words per block of the build (the build store sets it with `use`; none = the planner assumes 128)'),
    'fused-split': (True, 'on: a batch never holds more fused jobs than the build has fusion units per block (the n of its name), unless an unfused job in it is as costly as the extra fused job; the rest run in later batches. off: all start together as before (v25)'),
    'unit-lw':  (None,   'log2 of the lanes of a fusion unit on the loaded build (3 on the 2x8)'),
    'narrow-loads': (False, 'on: the card has byte and halfword loads (lb lh lbu lhu); for a card with no build record, e.g. the Tang (ledger #1633). `use` / `load` of a build sets it from the build'),
    'mul-units': (0,     'multiply units per block of the card (0 = none, jobs use the library); for a card with no build record. `use` / `load` sets it from the build'),
    'linkcheck': (True,  'on: before run (and load, card) check the USB adapter and ping the card, and explain link failures in plain words; off: skip the checks'),
    'openocd':  (None,   'path of the openocd program to use (saved for next time); none = your saved path, SCORE_OPENOCD, the nix build proven on this card, then PATH'),
    'port':     ('jtag', 'the link to the card: jtag, or a serial device'),
    'out':      ('shell_results.json', 'where run writes the results'),
}

def _window_env(b):
    """the JTAG scan window of the build the shell now holds -> SCORE_JTAG_K (jtagport_v2 reads it); none or 32 leaves it unset"""
    jk = 32
    if b:
        jk = int(b.get('jk') or 0) or int((PK.parse_name(b.get('name', '')) or {}).get('jk', 32))
    if jk != 32: os.environ['SCORE_JTAG_K'] = str(jk); _JK_OWN[0] = True
    elif b is None and not _JK_OWN[0]: pass                         # v49: no build chosen yet and the shell has set nothing: a value the user put in the environment stays (v48 removed it, so `card` ignored SCORE_JTAG_K=128, #1905)
    else: os.environ.pop('SCORE_JTAG_K', None); _JK_OWN[0] = False

_JK_OWN = [False]
def wave_text(msg):
    """v49: a design that needs waves cannot have `lw auto` jobs (the width is chosen per batch by `plan`, and waves are planned before that); v48 said the job 'does not fit even on its own', which is not what is wrong"""
    if 'lw "auto"' in msg or "lw 'auto'" in msg:
        return 'this design needs waves (too much for one run), and waves cannot choose a width for a job with lw=auto: give those jobs an explicit width (add ... lw=3) or `set lw N`. (`plan` resolves auto only for a design that fits one run.)'
    return msg
WINDOW_HINT = ' If the build name ends in j<N> (a wider scan window, e.g. j128), the shell must know it: `use BUILD` first, or start with SCORE_JTAG_K=<N> in front of the command.'
def window_hint(text):
    """v49: a read that answers with the wrong shape (not an S-Core build, a window wider than 32 bytes, a wrong marker) is most often a build with a wider scan window the shell was not told about (#1905: three rounds lost to it)"""
    return WINDOW_HINT if re.search(r'not an S-Core build|window of \d+ bytes \(more than|wrong marker', text or '') else ''


class ShellError(Exception): pass

def num(s):
    try: return int(str(s), 0)
    except ValueError: raise ShellError('not a number: %r' % s)

class Shell:
    def __init__(self, out=None):
        self.out = out or sys.stdout
        self.programs = {}        # name -> {"name","source","expect","out"}  (what the job file's "programs" part will hold)
        self.jobs = []            # list of job dicts in job-file format
        self.set = {k: v[0] for k, v in SETTINGS.items()}
        JX.install(0); self.cfg = ST.load_config(); self.build = None; self.card_build = None; self.card_src = None; self.card_info = None; self._learned = False; self.watch = LC.Watch(); self.set['openocd'] = self.cfg.get('openocd'); self.pick_openocd(self.set['openocd']); self.label_written = False; self.label_check = True; self.runner = subprocess.run
        self.name = None; self.dirty = False; self.quit = False
        self.errors = 0; self.runlog = []; self.depth = 0       # batch bookkeeping (ledger #1541)
        self.cmds = {}
        for name, (fn, usage, text) in COMMANDS.items(): self.cmds[name] = (getattr(self, 'do_' + fn), usage, text)
        self.tstate = {}; self.target = None; self._enter_target(TG.current_id(self.cfg), first=True)       # several cards (ledger #1626)
    # -------- output
    def say(self, s=''): print(s, file=self.out)
    def err(self, s): self.errors += 1; print(red('error: ' + s), file=self.out)
    def before_command(self, cmd): pass       # the browser window hooks in here to clear its panels at the start of each command, also inside a batch
    # -------- the job set as a job file
    def _tasks_of(self, joblist):
        import scbatch_v3 as scbatch; scbatch.IMEM = int(self.set["imem"] or 128)
        fd, path = tempfile.mkstemp(prefix='score_shell_', suffix='.json', dir=HERE); os.close(fd)
        d = {'jobs': joblist}
        if self.programs: d['programs'] = list(self.programs.values())
        json.dump(d, open(path, 'w'))
        try: return scbatch.load_jobs(path)
        finally: os.remove(path)
    def resolve_all(self, jobs):
        """the jobs with every `from` / `argfrom` filled in from the REFERENCE answers (the Python answers of the earlier jobs): used to plan, to check and to show; the card is fed its own answers (run_waves)"""
        if not WV.has_refs(jobs): return jobs
        try: lv = WV.levels(jobs)
        except WV.WaveError as e: raise ShellError(wave_text(str(e)))
        got = {}; out = [None] * len(jobs)
        for ids in lv:
            res = [WV.resolve(jobs[i], got) for i in ids]
            for i, r, tk in zip(ids, res, self._tasks_of(res)): out[i] = r; got[i] = tk.expected()
        return out
    def doc(self, resolved=False):
        d = {'jobs': self.resolve_all(self.jobs) if resolved else self.jobs}
        if self.programs: d['programs'] = list(self.programs.values())
        return d
    def tmpfile(self):
        fd, path = tempfile.mkstemp(prefix='score_shell_', suffix='.json', dir=HERE); os.close(fd)
        json.dump(self.doc(True), open(path, 'w')); return path
    def tasks(self):
        import scbatch_v3 as scbatch; scbatch.IMEM = int(self.set["imem"] or 128)
        p = self.tmpfile()
        try: return scbatch.load_jobs(p)
        finally: os.remove(p)
    # -------- dispatch
    def execute(self, line):
        line = line.strip()
        if not line or line.startswith('#'): return
        try: parts = line.split() if PLAIN_LINE.match(line) else shlex.split(line, comments=True)
        except ValueError as e: return self.err(str(e))
        if not parts: return
        cmd = parts[0].lower()
        if cmd not in self.cmds:
            near = [c for c in self.cmds if c.startswith(cmd[:2])][:4]
            return self.err('unknown command %r%s (type help)' % (cmd, ('; did you mean: ' + ', '.join(near)) if near else ''))
        self.before_command(cmd)
        try: self.cmds[cmd][0](parts[1:])
        except ShellError as e:
            self.err(str(e))
            if 'nothing was sent' not in str(e) and 'not on the USB bus' not in str(e): self.explain_link(str(e))      # a failed load names the loader's own words; the pre-flight messages already explain themselves
        except Exception as e:
            self.err('%s: %s' % (type(e).__name__, e)); self.explain_link('%s: %s' % (type(e).__name__, e))
    def run_lines(self, text):
        for ln in text.split('\n'):
            for piece in ln.split(';'):
                self.execute(piece)
                if self.quit: return
    def run_script(self, text, stop=True, label='batch'):
        """run a batch (ledger #1541): the lines of `text` as commands. Stops at the first command that reports an error unless stop is False.
        Prints each command as it starts, and at the end how many commands ran and what each run gave. Returns True when no command reported an error."""
        e0, r0, n, stopped = self.errors, len(self.runlog), 0, None
        ncmd = sum(len([p for p in ln.split(';') if p.strip()]) for ln in text.split('\n') if ln.strip() and not ln.strip().startswith('#'))
        self.say(bold(cyan('=' * 8 + ' BATCH START: %s (%d commands) ' % (label, ncmd) + '=' * 8)))
        for lineno, ln in enumerate(text.split('\n'), 1):
            if not ln.strip() or ln.strip().startswith('#'): continue
            for piece in ln.split(';'):
                if not piece.strip(): continue
                self.say(dim('%s %d> %s' % (label, lineno, piece.strip())))
                e1 = self.errors; self.execute(piece); n += 1
                if self.quit: stopped = 'quit'; break
                if stop and self.errors > e1: stopped = 'line %d' % lineno; break
            if stopped: break
        runs = self.runlog[r0:]
        for i, r in enumerate(runs, 1):
            ok = r['finished'] and r['correct'] == r['total']
            self.say('  run %d: %s of %s jobs correct%s%s%s' % (i, r['correct'] if r['correct'] is not None else '?', r['total'], (', slowest block %d clocks' % r['slowest']) if r['slowest'] else '',
                     (', lw %s' % r['lw']) if r['lw'] is not None else '', ((', %d waves' % r['waves']) if r.get('waves', 1) > 1 else '') + ('' if ok else '  <-- not all correct')))
        bad = self.errors - e0
        line = '%s: %d commands, %d runs, %d errors%s' % (label, n, len(runs), bad, ('; stopped at %s' % stopped) if stopped else '')
        good = bad == 0 and all(r['finished'] and r['correct'] == r['total'] for r in runs)
        self.say(green(line) if good else red(line))
        self.say(bold(green('=' * 8 + ' BATCH END: %s, all good ' % label + '=' * 8) if good else red('=' * 8 + ' BATCH END: %s, NOT ALL GOOD (%d errors%s) ' % (label, bad, ', stopped at %s' % stopped if stopped else '') + '=' * 8)))
        return bad == 0
    def do_batch(self, a):
        if not a: raise ShellError('usage: batch FILE [continue]   (a file of shell commands, one per line or separated by ;; # starts a comment; stops at the first error unless you add continue)')
        if self.depth >= 4: raise ShellError('batch files nested too deep (4)')
        try: text = open(os.path.expanduser(a[0])).read()
        except OSError as e: raise ShellError('cannot read %s: %s' % (a[0], e.strerror))
        self.depth += 1
        try: self.run_script(text, stop=('continue' not in a[1:]), label=os.path.basename(a[0]))
        finally: self.depth -= 1
    # -------- library programs and registering
    def ensure_kind(self, kind):
        import progs
        if kind in BUILTIN_KINDS or kind in self.programs: return
        if kind in LIBRARY:
            src, exp, out = LIBRARY[kind]; self.programs[kind] = {'name': kind, 'source': src, 'expect': exp, 'out': out}; return
        if kind in made_names():
            rec = json.load(open(os.path.join(MADE, kind + '.json')))
            self.programs[kind] = {'name': kind, 'source': 'programs/made/%s.s' % kind, 'expect': 'programs.made.%s:ref' % kind, 'out': rec['out']}; return
        raise ShellError('unknown kind %r (built in: %s; library: %s; made: %s; or `make` / `register` your own)' % (kind, ', '.join(BUILTIN_KINDS), ', '.join(LIBRARY), ', '.join(made_names()) or 'none'))
    def validate(self, jobs, programs=None):
        """build real tasks from a job list (the registry and the compiler check everything): returns the tasks"""
        import scbatch_v3 as scbatch; scbatch.IMEM = int(self.set["imem"] or 128)
        saved = (self.jobs, self.programs)
        self.jobs = jobs
        if programs is not None: self.programs = programs
        try: return self.tasks()
        except Exception as e: raise ShellError(str(e))
        finally: self.jobs, self.programs = saved
    # -------- commands
    def do_add(self, a):
        if not a: raise ShellError('usage: add KIND [numbers... | seq START COUNT STEP] [arg=N] [lw=N|auto] [crit] [out=N]')
        kind, rest = a[0], a[1:]
        self.ensure_kind(kind)
        job = {'kind': kind}; nums = []; i = 0
        while i < len(rest):
            w = rest[i]
            if w == 'seq':
                if i + 3 >= len(rest) and len(rest) - i < 4: raise ShellError('seq needs START COUNT STEP')
                job['inputs'] = {'seq': [num(rest[i + 1]), num(rest[i + 2]), num(rest[i + 3])]}; i += 4; continue
            if w == 'crit': job['crit'] = 1
            elif '=' in w:
                k, v = w.split('=', 1)
                if k == 'arg': job['arg'] = num(v)
                elif k == 'lw': job['lw'] = 'auto' if v == 'auto' else num(v)
                elif k == 'out': job['out_len'] = num(v)
                elif k in ('from', 'argfrom'): job[k] = num(v)
                else: raise ShellError('unknown option %r (arg= lw= out= from= argfrom= crit)' % k)
            else: nums.append(num(w))
            i += 1
        if 'inputs' in job and nums: raise ShellError('give either numbers or seq, not both')
        if 'from' in job and ('inputs' in job or nums): raise ShellError('a job with from=J takes its inputs from the answers of job J: no numbers or seq')
        for k in ('from', 'argfrom'):
            if k in job and not (0 <= job[k] < len(self.jobs)): raise ShellError('%s=%d: no such earlier job (there are %d jobs; a job can only read from a job already added)' % (k, job[k], len(self.jobs)))
        if 'inputs' not in job and 'from' not in job: job['inputs'] = nums
        if 'from' in job or 'argfrom' in job: t = self.validate(self.jobs + [job], dict(self.programs))[-1]      # reads earlier answers: checked with the jobs it reads from
        else: t = self.validate([job], dict(self.programs))[0]                                                    # v43 (#1834): independent job, checked alone (the earlier jobs were checked when they were added)
        self.jobs.append(job); self.dirty = True
        self.say('%s job %d: %s %s%s  ->  %s' % (green('added'), len(self.jobs) - 1, cyan(kind), self._short(t.inputs), (' arg=%d' % t.arg) if t.arg else '', yellow(self._short(t.expected()))))
        try:
            import jobcomp
            dsh = self.set['dsh'] or 256; c, d = jobcomp.need([t], 128, dsh)
            if d > dsh: self.say(yellow('warning: this job needs %d shared words in the card\'s shared RAM and a build has %d (setting dsh): `plan` will refuse it on this size. A job is 8 header words + its data + its output (at most %d data words with a one-word answer).' % (d, dsh, dsh - 9)))
        except Exception: pass
    def do_many(self, a):
        if len(a) < 6 or a[2] != 'seq': raise ShellError('usage: many N KIND seq START COUNT STEP [stride=K] [arg=N] [lw=N|auto] [crit]   (N jobs of the same kind, job i starts at START + i*K; K defaults to COUNT, so the data does not repeat)')
        n = num(a[0]); kind = a[1]; st, cnt, step = num(a[3]), num(a[4]), num(a[5])
        if n < 1 or n > 100000: raise ShellError('N must be 1 to 100000')
        stride = cnt; opts = {}
        for w in a[6:]:
            if w == 'crit': opts['crit'] = 1
            elif w.startswith('stride='): stride = num(w[7:])
            elif w.startswith('arg='): opts['arg'] = num(w[4:])
            elif w.startswith('lw='): opts['lw'] = 'auto' if w[3:] == 'auto' else num(w[3:])
            else: raise ShellError('unknown option %r (stride= arg= lw= crit)' % w)
        self.ensure_kind(kind)
        new = [dict(kind=kind, inputs={'seq': [(st + i * stride) & 0xFFFFFFFF, cnt, step]}, **opts) for i in range(n)]
        self.validate(self.jobs + new, dict(self.programs))                  # checked once for all of them (adding one at a time re-checks every job each time)
        self.jobs += new; self.dirty = True
        self.say('%s %d jobs of %s (jobs %d to %d), %d words each' % (green('added'), n, cyan(kind), len(self.jobs) - n, len(self.jobs) - 1, cnt))
    def _newbig_id(self): return 1 + max([(j.get('big') or {}).get('id', -1) for j in self.jobs] + [-1])
    def do_addbig(self, a):
        import bigjobs_v1 as BG, jobcomp
        if len(a) < 2: raise ShellError('usage: addbig KIND DATA [arg=N] [chunk=N] [lw=N] [crit] [combine=RULE]   (data longer than one job can hold)')
        kind, rest = a[0], a[1:]; self.ensure_kind(kind)
        opts = {}; nums = []; inputs = None; i = 0
        while i < len(rest):
            w = rest[i]
            if w == 'seq':
                if len(rest) - i < 4: raise ShellError('seq needs START COUNT STEP')
                st, cnt, step = num(rest[i + 1]), num(rest[i + 2]), num(rest[i + 3]); inputs = [(st + k * step) & 0xFFFFFFFF for k in range(cnt)]; i += 4; continue
            if w == 'crit': opts['crit'] = 1
            elif '=' in w:
                k, v = w.split('=', 1)
                if k in ('arg', 'chunk'): opts[k] = num(v)
                elif k == 'lw': opts['lw'] = 'auto' if v == 'auto' else num(v)
                elif k == 'combine': opts['combine'] = v
                else: raise ShellError('unknown option %r (arg= chunk= lw= combine= crit)' % k)
            else: nums.append(num(w))
            i += 1
        if inputs is not None and nums: raise ShellError('give either numbers or seq, not both')
        data = [x & 0xFFFFFFFF for x in (inputs if inputs is not None else nums)]
        if not data: raise ShellError('no data')
        try: rule, pair = BG.rule_for(kind, opts.get('combine'))
        except BG.BigError as e: raise ShellError(str(e))
        if opts.get('combine') and kind in self.programs and kind in made_names():
            try: pair = BG.rule_for(kind)[1]
            except BG.BigError: pair = False
        dsh = self.set['dsh'] or 256
        if 'chunk' in opts and opts['chunk'] < 1: raise ShellError('chunk must be at least 1')
        chunk = opts.get('chunk') or BG.default_chunk(None, dsh)
        try: parts = BG.split(data, chunk, pair)
        except BG.BigError as e: raise ShellError(str(e))
        gid = self._newbig_id(); new = []
        for k, p in enumerate(parts):
            j = {'kind': kind, 'inputs': p, 'big': {'id': gid, 'part': k, 'of': len(parts), 'rule': rule, 'pair': pair, 'words': len(data)}}
            for key in ('arg', 'lw', 'crit'):
                if key in opts: j[key] = opts[key]
            new.append(j)
        tasks = self.validate(self.jobs + new, dict(self.programs))
        mine = tasks[len(self.jobs):]
        too_big = [j for j in mine if jobcomp.need([j], 128, dsh)[1] > dsh]
        if too_big: raise ShellError('a piece of %d words is still too big for %d shared words: use a smaller chunk=' % (max(len(j.inputs) for j in too_big), dsh))
        want = self.big_expected(kind, data, pair, opts.get('arg', 0), rule, mine, parts)
        self.jobs += new; self.dirty = True
        self.say('%s long job %d: %s, %d words in %d pieces of at most %d (jobs %d to %d); the whole answer is %s' % (green('added'), gid, cyan(kind), len(data), len(parts), chunk, len(self.jobs) - len(new), len(self.jobs) - 1, yellow(self._short(want))))
    def big_expected(self, kind, data, pair, arg, rule, mine, parts):
        """the answer for the whole data: asked of the kind's own Python answer on all the data; if that cannot be done, combined from the pieces' answers"""
        import jobcomp
        try: return jobcomp.Task(kind, data, None, arg).expected()
        except Exception: return __import__('bigjobs_v1').combine(rule, [t.expected() for t in mine], parts)
    def big_groups(self):
        g = {}
        for i, j in enumerate(self.jobs):
            b = j.get('big')
            if b: g.setdefault(b['id'], []).append(i)
        return g
    def check_big(self, path):
        """after a run: combine the pieces' answers from the result file and compare with the answer for the whole data"""
        import bigjobs_v1 as BG
        groups = self.big_groups()
        if not groups: return
        got = {r['job']: r['result'] for r in json.load(open(path))}
        tasks = self.tasks()
        for gid, idx in sorted(groups.items()):
            b = self.jobs[idx[0]]['big']; kind = self.jobs[idx[0]]['kind']
            parts = [self.jobs[i]['inputs'] for i in idx]; arg = self.jobs[idx[0]].get('arg', 0)
            data = BG.whole(parts, b['pair'])
            want = self.big_expected(kind, data, b['pair'], arg, b['rule'], [tasks[i] for i in idx], parts)
            if any(i not in got for i in idx): self.say('long job %d: %s  results missing' % (gid, red('DIFFERENT'))); continue
            have = BG.combine(b['rule'], [got[i] for i in idx], parts)
            ok = have == want
            self.say('long job %d (%s, %d words in %d pieces) -> combined %s   should be %s   %s' % (gid, kind, len(data), len(idx), self._short(have), self._short(want), green('MATCH') if ok else red('DIFFERENT')))
    def _short(self, v):
        v = list(v); return str(v) if len(v) <= 8 else '[%s ... %s] (%d words)' % (', '.join(map(str, v[:4])), ', '.join(map(str, v[-2:])), len(v))
    def do_list(self, a):
        if not self.jobs: return self.say(dim('no jobs yet (add KIND numbers, or open FILE)'))
        seen = set()
        for i, j in enumerate(self.jobs):
            if j.get('big'):                                           # one line for a long job (its pieces are jobs too: `show` and the result file list them)
                if j['big']['id'] in seen: continue
                seen.add(j['big']['id']); idx = [k for k, x in enumerate(self.jobs) if (x.get('big') or {}).get('id') == j['big']['id']]
                self.say('%3d-%-3d %-8s long job %d: %d words in %d pieces, answers combine by %s%s' % (idx[0], idx[-1], cyan(j['kind']), j['big']['id'], j['big']['words'], len(idx), j['big']['rule'], dim(''.join(' %s=%s' % (k, j[k]) for k in ('arg', 'lw') if k in j))))
                continue
            ins = j.get('inputs'); shown = ('answer of job %d' % j['from']) if 'from' in j else (('seq %s' % ins['seq']) if isinstance(ins, dict) else self._short(ins))
            extra = ''.join(' %s=%s' % (k, j[k]) for k in ('arg', 'argfrom', 'lw', 'out_len') if k in j) + (' crit' if j.get('crit') else '')
            if j.get('big'): extra += ' (piece %d of %d of long job %d, answers combine by %s)' % (j['big']['part'] + 1, j['big']['of'], j['big']['id'], j['big']['rule'])
            self.say('%3d  %-8s %s%s' % (i, cyan(j['kind']), shown, dim(extra)))
        self.say(dim('%d job(s)%s%s' % (len(self.jobs), ', file ' + self.name if self.name else '', ' (not saved)' if self.dirty else '')))
    def do_show(self, a):
        tasks = self.tasks()
        if not tasks: return self.say(dim('no jobs yet'))
        for i, t in enumerate(tasks): self.say('%3d  %-8s %s%s  ->  %s' % (i, cyan(t.kind), self._short(t.inputs), (' arg=%d' % t.arg) if t.arg else '', yellow(self._short(t.expected()))))
    def do_remove(self, a):
        if len(a) != 1: raise ShellError('usage: remove N')
        n = num(a[0])
        if not 0 <= n < len(self.jobs): raise ShellError('no job %d (0..%d)' % (n, len(self.jobs) - 1))
        big = self.jobs[n].get('big')
        if big:                                                  # one piece of a long job: the whole group goes (a missing piece would give a wrong answer)
            gone = [i for i, j in enumerate(self.jobs) if (j.get('big') or {}).get('id') == big['id']]
            self.jobs = [j for i, j in enumerate(self.jobs) if i not in gone]; self.dirty = True
            return self.say('%s long job %d: its %d pieces (jobs %s)' % (green('removed'), big['id'], len(gone), ' '.join(map(str, gone))))
        self.jobs.pop(n); self.dirty = True; self.say('%s job %d' % (green('removed'), n))
    def do_dup(self, a):
        if not a: raise ShellError('usage: dup N [TIMES]')
        n = num(a[0]); k = num(a[1]) if len(a) > 1 else 1
        if not 0 <= n < len(self.jobs): raise ShellError('no job %d' % n)
        if self.jobs[n].get('big'): raise ShellError('job %d is a piece of a long job: use addbig again instead of dup' % n)
        for _ in range(k): self.jobs.append(json.loads(json.dumps(self.jobs[n])))
        self.dirty = True; self.say('%s job %d %d time(s); now %d jobs' % (green('copied'), n, k, len(self.jobs)))
    def do_loop(self, a):
        import looprun_v2 as LR
        usage = 'usage: loop KIND DATA [arg=N] [lw=N|auto] (rounds=N | until=same) max=N [keep=all|last] [quick] [dry]   (DATA: numbers or `seq START COUNT STEP`; the whole answer of a round is the data of the next)'
        if not a: raise ShellError(usage)
        kind, rest = a[0], a[1:]
        stop, mx, keep, dry, quick, body = None, None, 'all', False, False, []
        for w in rest:
            if w == 'dry': dry = True
            elif w == 'quick': quick = True
            elif w.startswith('rounds='): stop = ('rounds', num(w[7:]))
            elif w == 'until=same': stop = ('same',)
            elif w.startswith('max='): mx = num(w[4:])
            elif w.startswith('keep='):
                keep = w[5:]
                if keep not in ('all', 'last'): raise ShellError('keep= is all or last')
            else: body.append(w)
        if stop is None: raise ShellError('say when to stop: rounds=N or until=same')
        if mx is None: raise ShellError('max=N is required: a loop that never settles must still end (max=%d at most)' % LR.HARD_MAX_ROUNDS)
        self.ensure_kind(kind)
        # the body job is checked once like an `add` (kind, numbers, arg, width); its expected answer is the shell's own reference
        saved_jobs, saved_dirty = self.jobs, self.dirty
        self.jobs = []
        try:
            buf0 = io.StringIO(); so = self.out; self.out = buf0
            try: self.do_add([kind] + body)
            finally: self.out = so
            job = dict(self.jobs[0])
        finally: self.jobs, self.dirty = saved_jobs, saved_dirty
        if 'from' in job or 'argfrom' in job: raise ShellError('a loop body takes numbers or seq, not from= / argfrom=')
        t0 = self.validate([job], dict(self.programs))[0]
        data = list(t0.inputs); arg = job.get('arg', 0) or 0
        lp = LR.Loop(kind, data, arg=arg, lw=job.get('lw'), stop=stop, max_rounds=mx, keep=keep)
        pr = lp.problems(feedable=None if kind in LR.FEEDABLE else (len(t0.expected()) == len(data)))
        if pr: raise ShellError('the loop is refused before the first round: ' + '; '.join(pr))
        state = {'bad': False}
        def step(inputs):
            j = dict(job); j['inputs'] = list(inputs)
            t = self.validate([j], dict(self.programs))[0]
            want = [int(v) for v in t.expected()]
            if dry: return want
            got = self._loop_card_round(j)
            if got != want:
                state['bad'] = True
                raise LR.LoopError('the card\'s answer differs from the expected one: card %s, expected %s' % (self._short(got), self._short(want)))
            return got
        import time as _t
        tm = {'t0': _t.time(), 'last': _t.time(), 'rounds': []}
        def show(k, inputs, ans):
            now = _t.time(); dt = now - tm['last']; tm['last'] = now; tm['rounds'].append(dt)
            self.say('  round %d: %s  ->  %s' % (k, self._short(inputs), yellow(self._short(ans))) + ('' if dry else dim('   card MATCH   %.2f s' % dt)))
        rw = lambda n: '%d round%s' % (n, '' if n == 1 else 's')
        self.say('%s: %s x %d word(s), %s, at most %s%s' % (green('loop'), cyan(kind), len(data), 'until the answer repeats' if stop[0] == 'same' else rw(stop[1]), rw(mx), ' (dry: Python only, no card)' if dry else ''))
        tm['t0'] = tm['last'] = _t.time()
        ph = {}; real = {}; had = {}
        def timed(name, label):
            had[name] = name in self.__dict__; real[name] = getattr(self, name); f = real[name]
            def w(*a, **k):
                t = _t.time()
                try: return f(*a, **k)
                finally: ph[label] = ph.get(label, 0.0) + (_t.time() - t); ph[label + '#'] = ph.get(label + '#', 0) + 1
            setattr(self, name, w)
        if not dry:
            for name, label in (('link_preflight', 'link check'), ('check_card', 'card check'), ('_call_scblocks', 'build, load, run and read (scblocks)'), ('do_check', 'answer check'), ('check_big', 'long-job check')): timed(name, label)
        if quick and not dry:
            first = {}
            for name in ('link_preflight', 'check_card'):
                inner = getattr(self, name)
                def once(*a, _inner=inner, _name=name, **k):
                    if first.get(_name): return None
                    first[_name] = True
                    return _inner(*a, **k)
                setattr(self, name, once)
        try:
            try: r = LR.run_loop(lp, step, on_round=show)
            except LR.LoopError as e: return self.err('loop stopped: %s' % e)
        finally:
            for name, f in real.items():
                if had.get(name): setattr(self, name, f)
                else: self.__dict__.pop(name, None)
        self.say('%s after %s: %s' % (green('loop done') if r['settled'] else red('loop did NOT settle'), rw(r['rounds']), r['stopped']))
        if not dry: self.say(dim('time: %.1f s in all for %s, %.2f s a round on average (each round includes the link check and the card check); %.2f s the slowest' % (_t.time() - tm['t0'], rw(r['rounds']), (_t.time() - tm['t0']) / r['rounds'], max(tm['rounds']))))
        self.loop_seconds = list(tm['rounds'])
        if not dry:
            tot = _t.time() - tm['t0']; parts = [(k, v) for k, v in ph.items() if not k.endswith('#')]
            known = sum(v for k, v in parts)
            self.say(dim('where the time went (all %s, %.1f s): %s; everything else %.1f s%s' % (rw(r['rounds']), tot, '; '.join('%s %.1f s (%dx)' % (k, v, ph[k + '#']) for k, v in parts), max(0.0, tot - known), '   [quick: link check and card check in round 1 only]' if quick else '')))
        self.loop_phases = {k: v for k, v in ph.items() if not k.endswith('#')}
        self.say('last answer: %s%s' % (yellow(self._short(r['last'])), '' if keep == 'last' else dim('   (all %s kept in this session as loop_answers)' % rw(r['rounds']))))
        self.loop_answers = r['answers']
    def _loop_card_round(self, job):
        """one round on the card: the shell's own `run` on a one-job list, the answer read from the results file"""
        saved = (self.jobs, self.dirty); self.jobs = [job]
        so = self.out; self.out = io.StringIO()
        try:
            n_err = self.errors
            self.do_run([])
            text = self.out.getvalue()
        finally: self.out = so; self.jobs, self.dirty = saved
        if self.errors > n_err: raise ShellError('a round did not finish on the card: ' + ' | '.join(l for l in text.split('\n') if 'error' in l.lower())[:300])
        try: rec = json.load(open(self.set['out']))
        except (OSError, ValueError): raise ShellError('the round ran but %s could not be read' % self.set['out'])
        res = [r for r in rec if r.get('job') == 0]
        if not res or 'result' not in res[0]: raise ShellError('the results file has no answer for the loop job')
        return [int(v) for v in res[0]['result']]
    def do_clear(self, a):
        self.jobs = []; self.dirty = True; self.say(green('job list cleared') + dim(' (registered programs kept)'))
    def do_new(self, a):
        self.jobs = []; self.programs = {}; self.name = None; self.dirty = False; self.say(green('new empty job set'))
    def do_save(self, a):
        path = a[0] if a else self.name
        if not path: raise ShellError('usage: save FILE.json')
        if not path.endswith('.json'): path += '.json'
        self.validate(self.jobs, dict(self.programs))
        d = self.doc(); dest = os.path.dirname(os.path.abspath(path))
        if 'programs' in d:                                   # sources are relative to the job file: rewrite them for where it is saved
            d['programs'] = [dict(p, source=p['source'] if os.path.isabs(p['source']) else os.path.relpath(os.path.join(HERE, p['source']), dest)) for p in d['programs']]
        json.dump(d, open(path, 'w'), indent=1); self.name = path; self.dirty = False
        self.say('%s %d job(s) to %s' % (green('saved'), len(self.jobs), cyan(path)))
    def do_open(self, a):
        if len(a) != 1: raise ShellError('usage: open FILE.json')
        d = json.load(open(a[0])); progs_ = {p['name']: p for p in d.get('programs', [])}
        base = os.path.dirname(os.path.abspath(a[0]))
        for p in progs_.values():                       # keep sources relative to the file they were written next to
            if not os.path.isabs(p['source']) and os.path.abspath(base) != HERE: p['source'] = os.path.relpath(os.path.join(base, p['source']), HERE)
        self.validate(d['jobs'], progs_)
        self.jobs, self.programs, self.name, self.dirty = d['jobs'], progs_, a[0], False
        self.say('%s %d job(s) from %s' % (green('opened'), len(self.jobs), cyan(a[0])))
    def do_programs(self, a):
        self.say(bold('built in:  ') + ', '.join(cyan(k) for k in BUILTIN_KINDS))
        self.say(bold('library:   ') + ', '.join(cyan(k) + (green('*') if k in self.programs else '') for k in LIBRARY) + dim('   (* = in this job set; `add` brings one in by itself)'))
        made = made_names()
        self.say(bold('made:      ') + (', '.join(cyan(k) + (green('*') if k in self.programs else '') for k in made) if made else dim('none (see `make`)')))
        mine = [k for k in self.programs if k not in LIBRARY and k not in made]
        self.say(bold('yours:     ') + (', '.join(cyan(k) for k in mine) if mine else dim('none (see `register`)')))
    def do_register(self, a):
        if len(a) < 2: raise ShellError('usage: register NAME FILE.s [expect=module:function|iss] [out=N|same] [traps]')
        name, src = a[0], a[1]; expect, out, traps = 'iss', 1, False
        for w in a[2:]:
            if w == 'traps': traps = True
            elif w.startswith('expect='): expect = w[7:]
            elif w.startswith('out='): v = w[4:]; out = 'same' if v == 'same' else num(v)
            else: raise ShellError('unknown option %r (expect= out= traps)' % w)
        if name in BUILTIN_KINDS: raise ShellError('%r is a built-in kind' % name)
        if not os.path.exists(src) and not os.path.exists(os.path.join(HERE, src)): raise ShellError('no such file: %s' % src)
        src = os.path.relpath(os.path.abspath(src if os.path.exists(src) else os.path.join(HERE, src)), HERE)       # kept relative to this folder (save rewrites it for the file's own folder)
        p = {'name': name, 'source': src, 'expect': expect, 'out': out}
        if traps: p['traps'] = True
        self.validate(self.jobs, {**self.programs, name: p})
        self.programs[name] = p; self.dirty = True
        self.say('%s %s from %s (%s)' % (green('registered'), cyan(name), src, 'checked: assembles and fits; MEANT TO TRAP, so it is not run on the interpreter and its expected answer is zeros' if traps else 'checked: assembles, fits, runs on the interpreter' + ('' if expect == 'iss' else ', agrees with its Python answer')))
    def do_make(self, a):
        import jobmaker_v3 as J, importlib; J.IMEM = int(self.set["imem"] or 128)
        if not a:
            self.say(bold('make NAME STEP... [then ENDING]') + '  builds a new job kind from a recipe; nothing to write.')
            self.say('  steps    ' + ', '.join(cyan(x) + ' N' for x in J.STEP1) + ', ' + cyan('not') + dim('      (N is a number, or arg = the job\'s own arg)'))
            self.say('  endings  ' + ', '.join(cyan('then ' + x) for x in J.REDUCE) + dim('   (one word out; without an ending: one word out per word in)'))
            self.say('  example  ' + yellow('make bump add 5 xor arg shl 1 then sum') + dim('   then   add bump 1 2 3 arg=255'))
            return
        name, words = a[0], a[1:]
        if name in BUILTIN_KINDS or name in LIBRARY: raise ShellError('%r is already a kind (built in or library); pick another name' % name)
        try: src, ref, out = J.build(name, words)
        except J.RecipeError as e: raise ShellError(str(e))
        files = {n: os.path.join(MADE, name + ext) for n, ext in (('s', '.s'), ('py', '.py'), ('json', '.json'))}
        if os.path.exists(files['s']):
            if [w.lower() for w in json.load(open(files['json']))['words']] == [w.lower() for w in words]:         # same recipe (made by v1 or v2): reuse
                self.programs.pop(name, None); self.ensure_kind(name); self.say('%s %s already made with this recipe; ready to use' % (green('ok'), cyan(name))); return
            raise ShellError('%r was made earlier with a different recipe (%s). Made kinds are never changed: use another name, e.g. %s2' % (name, ' '.join(json.load(open(files['json']))['words']), name))
        os.makedirs(MADE, exist_ok=True)
        for k, text in (('s', src), ('py', ref), ('json', json.dumps({'name': name, 'words': words, 'out': out}, indent=1) + '\n')): open(files[k], 'w').write(text)
        importlib.invalidate_caches()
        try:
            self.do_register([name, 'programs/made/%s.s' % name, 'expect=programs.made.%s:ref' % name, 'out=%s' % out])
        except Exception:
            for f in files.values():
                if os.path.exists(f): os.remove(f)
            self.programs.pop(name, None); raise
        steps, red = J.parse(words)
        try: nruns = J.verify(name, steps, red)
        except Exception as e:
            for f in files.values():
                if os.path.exists(f): os.remove(f)
            self.programs.pop(name, None); raise ShellError(str(e))
        self.say('%s %s: %s' % (green('made'), cyan(name), J.describe(steps, red)))
        self.say(dim('  checked on the interpreter: %d runs (0..17 words, random data and arg) agree with the recipe' % nruns))
        self.say(dim('  code: programs/made/%s.s (`code %s` shows it). Use it:  add %s 1 2 3%s' % (name, name, name, ' arg=N' if any(v == 'arg' for _, v in steps) else '')))
    def do_code(self, a):
        if len(a) != 1: raise ShellError('usage: code KIND   (shows the program of a made or library kind)')
        k = a[0]
        if k in LIBRARY: path = os.path.join(HERE, LIBRARY[k][0])
        elif k in made_names(): path = os.path.join(MADE, k + '.s')
        elif k in self.programs: path = os.path.join(HERE, self.programs[k]['source'])
        else: raise ShellError('no program source for %r (library: %s; made: %s)' % (k, ', '.join(LIBRARY), ', '.join(made_names()) or 'none'))
        for ln in open(path).read().rstrip('\n').split('\n'): self.say(dim(ln) if ln.lstrip().startswith('#') else ln)
    def do_set(self, a):
        if not a: return self.do_settings([])
        if len(a) != 2: raise ShellError('usage: set NAME VALUE   (settings lists the names)')
        k, v = a[0], a[1]
        if k not in SETTINGS: raise ShellError('unknown setting %r (%s)' % (k, ', '.join(SETTINGS)))
        if k in ('blocks', 'slices', 'unit-lw', 'imem', 'dsh', 'far-words'): val = None if v == 'none' else num(v)
        elif k == 'lw': val = None if v == 'none' else ('auto' if v == 'auto' else num(v))
        elif k == 'order':
            if v not in ('auto', 'kind', 'width'): raise ShellError('order: auto, kind or width')
            val = v
        elif k == 'openocd':
            if v == 'none': val = None; self.cfg.pop('openocd', None)
            else:
                pth = os.path.expanduser(v)
                if not (os.path.isfile(pth) and os.access(pth, os.X_OK)): raise ShellError('no executable openocd at %s' % v)
                val = pth; self.cfg['openocd'] = pth
            ST.save_config(self.cfg); self.pick_openocd(val); self.say(green('saved in the config; ' + (self.openocd_line or 'no openocd found'))); self.set[k] = val; return
        elif k == 'linkcheck':
            if v not in ('on', 'off'): raise ShellError('linkcheck: on or off')
            val = (v == 'on')
        elif k == 'fused-split':
            if v not in ('on', 'off'): raise ShellError('fused-split: on or off')
            val = (v == 'on')
        elif k == 'estimate':
            if v not in ('on', 'off'): raise ShellError('estimate: on or off')
            val = (v == 'on')
        elif k == 'narrow-loads':
            if v not in ('on', 'off'): raise ShellError('narrow-loads: on or off')
            val = (v == 'on')
        elif k == 'mul-units': val = num(v)
        elif k == 'margin': val = float(v)
        elif k == 'profile': val = None if v == 'none' else v
        else: val = v
        self.set[k] = val; self.say('%s %s = %s' % (green('set'), cyan(k), yellow(str(val))))
        if k in ('narrow-loads', 'mul-units') and not self.build: JX.install(int(self.set['mul-units'] or 0), narrow=bool(self.set['narrow-loads']))      # no build chosen: the card's abilities are what was set
    def do_settings(self, a):
        for k, (d, h) in SETTINGS.items(): self.say('%-9s %-22s %s' % (cyan(k), yellow(str(self.set[k])), dim(h)))
    def scargs(self, tmp, plan):
        s = self.set; args = ['--plan', tmp] if plan else [s['port'], tmp]
        args += ['--blocks', str(s['blocks']), '--submit-order', s['order']]
        if s['lw'] is not None: args += ['--lw', str(s['lw'])]
        if s['profile']: args += ['--profile', s['profile']]
        if s['estimate']: args += ['--estimate', '--estimate-margin', str(s['margin'])]
        if s['slices'] is not None: args += ['--slices', str(s['slices'])]
        if s['unit-lw'] is not None: args += ['--unit-lw', str(s['unit-lw'])]
        if s['imem'] is not None: args += ['--imem', str(s['imem'])]
        if s['dsh'] is not None: args += ['--dsh', str(s['dsh'])]
        if s['far-words'] is not None: args += ['--far-words', str(s['far-words'])]
        if not plan: args += ['--out', s['out']]
        return args
    def _wide_ok(self):
        """v24 (#1691): True while the build in use is level 6 (ht): its dispatcher reserves min(lw, floor(log2 slices)) slices, so a job may ask for a width wider than the block"""
        pn = PK.parse_name(self.build['name']) if getattr(self, 'build', None) else None
        return bool(pn and pn['level'] >= 6)
    def _max_fused(self):
        """v26 (#1701): fusion units per block of the build in use (from its name), or None (setting off, or no build record: the rule of v25)"""
        pn = PK.parse_name(self.build['name']) if getattr(self, 'build', None) else None
        return int(pn['nu']) if (pn and self.set.get('fused-split')) else None
    def _call_scblocks(self, args):
        import scbatch_v3 as _sb; _sb.IMEM = int(self.set["imem"] or 128); import scblocks_v9 as scblocks
        scblocks.WIDE_OK = self._wide_ok(); scblocks.MAX_FUSED = self._max_fused()
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf): rc = scblocks.main(args)
        return rc, buf.getvalue()
    def do_plan(self, a):
        if not self.jobs: raise ShellError('no jobs yet')
        self.validate(self.jobs, dict(self.programs)); tmp = self.tmpfile()
        try: rc, text = self._call_scblocks(self.scargs(tmp, True))
        finally: os.remove(tmp)
        for ln in text.rstrip().split('\n'): self.say(ln)
        if rc: self.err('plan stopped (code %d)' % rc)
    def _fits_fn(self):
        """-> fits(ids): can these jobs be planned as ONE run on the build the settings describe? (host-side planner; the card is not touched)"""
        import scbatch_v3 as _sb; _sb.IMEM = int(self.set["imem"] or 128); import scblocks_v9 as scblocks, jobcomp_v2 as C
        scblocks.WIDE_OK = self._wide_ok(); scblocks.MAX_FUSED = self._max_fused()
        s = self.set; tasks = self._tasks_of(self.resolve_all(self.jobs))
        if isinstance(s['lw'], int):
            for tk in tasks: tk.lw = s['lw']
        far = s['far-words'] or (1 << 16)
        def fits(ids):
            try:
                scblocks.plan_blocks([tasks[i] for i in ids], s['blocks'], imem=s['imem'] or 128, dsh=s['dsh'] or 256, far_words=far, slices=s['slices'], unit_lw=s['unit-lw'], say=lambda *x, **k: None, order=s['order'])
                return True
            except C.JobCompError as e: fits.last = str(e); return False
        fits.last = ''
        return fits
    @staticmethod
    def _ranges(ids):
        out, i = [], 0
        while i < len(ids):
            j = i
            while j + 1 < len(ids) and ids[j + 1] == ids[j] + 1: j += 1
            out.append(str(ids[i]) if i == j else '%d-%d' % (ids[i], ids[j])); i = j + 1
        return ','.join(out)
    def _plan_waves(self):
        self.validate(self.jobs, dict(self.programs)); fits = self._fits_fn()
        try: return WV.plan_waves(self.jobs, fits)
        except WV.WaveError as e: raise ShellError(wave_text('%s%s' % (e, (' (' + fits.last + ')') if fits.last else '')))
    def do_waves(self, a):
        if not self.jobs: raise ShellError('no jobs yet')
        waves = self._plan_waves(); lv = len({l for l, _ in waves})
        self.say('%s %d jobs in %d wave%s%s (planned for blocks %d, %s code words, %s shared words, far RAM %s words; the card is not touched)' % (bold('wave plan:'), len(self.jobs), len(waves), '' if len(waves) == 1 else 's',
                 (', %d stages (a job reads the answers of earlier jobs)' % lv) if WV.has_refs(self.jobs) else '', self.set['blocks'], self.set['imem'] or 128, self.set['dsh'] or 256, self.set['far-words'] or 65536))
        for n, (l, ids) in enumerate(waves, 1): self.say('  wave %d%s: jobs %s (%d)' % (n, (' (stage %d)' % (l + 1)) if lv > 1 else '', self._ranges(ids), len(ids)))
    def run_waves(self, why=None):
        """run the design in waves: each wave is an ordinary run of the jobs that fit; the answers are read back between waves and a later wave is fed from them"""
        import collections
        waves = collections.deque(self._plan_waves()); total = len(waves); got, done_w = {}, 0
        self.say('%s %d jobs in %d wave%s%s' % (yellow('waves:'), len(self.jobs), total, '' if total == 1 else 's', (' (' + why + ')') if why else ''))
        correct = clocks = 0; slowest_sum = 0; n_jobs = 0
        while waves:
            lvl, ids = waves.popleft(); done_w += 1
            try: wjobs = [WV.resolve(self.jobs[i], got) for i in ids]
            except WV.WaveError as e: raise ShellError(wave_text(str(e)))
            fd, tmp = tempfile.mkstemp(prefix='score_shell_', suffix='.json', dir=HERE); os.close(fd)
            fd, outp = tempfile.mkstemp(prefix='score_shell_', suffix='.out.json', dir=HERE); os.close(fd)
            d = {'jobs': wjobs}
            if self.programs: d['programs'] = list(self.programs.values())
            json.dump(d, open(tmp, 'w'))
            args = self.scargs(tmp, False); args[args.index('--out') + 1] = outp
            try:
                rc, text = self._call_scblocks(args)
                res = json.load(open(outp)) if os.path.getsize(outp) else []
            finally:
                os.remove(tmp); os.remove(outp)
            if rc and 'far-RAM area ends' in text and len(ids) > 1:        # the host plan was too hopeful: halve this wave and go on
                h = len(ids) // 2; waves.appendleft((lvl, ids[h:])); waves.appendleft((lvl, ids[:h])); total += 1; done_w -= 1
                self.say(yellow('  wave of %d jobs did not fit far RAM on the card; split into %d and %d' % (len(ids), h, len(ids) - h))); continue
            m = re.search(r'(\d+) of (\d+) jobs correct', text); ck = [int(x) for x in re.findall(r'(\d+) clocks = ', text)]
            self.say('  wave %d%s: jobs %s (%d): %s%s' % (done_w, (' (stage %d)' % (lvl + 1)) if WV.has_refs(self.jobs) else '', self._ranges(ids), len(ids),
                     (m.group(0) if m else 'no result line'), (', slowest block %d clocks' % max(ck)) if ck else ''))
            if rc or not m or len(res) != len(ids):
                for ln in text.rstrip().split('\n')[-12:]: self.say(ln)
                self.runlog.append(dict(correct=correct, total=len(self.jobs), slowest=slowest_sum or None, clocks=clocks or None, lw=self.set['lw'], blocks=self.set['blocks'], build=(self.build or {}).get('name'), finished=False, waves=done_w))
                raise ShellError('wave %d did not finish cleanly (code %d); the earlier waves\' answers are kept in memory only, nothing was compared' % (done_w, rc))
            for r in res: got[ids[r['job']]] = r['result']
            correct += int(m.group(1)); n_jobs += int(m.group(2)); clocks += sum(ck); slowest_sum += max(ck) if ck else 0
        out = [{'job': i, 'kind': self.jobs[i]['kind'], 'result': got[i]} for i in range(len(self.jobs))]
        json.dump(out, open(self.set['out'], 'w')); self.say('results of all %d jobs written to %s' % (len(out), self.set['out']))
        self.say('%d of %d jobs correct (all waves; each wave checked against the answers of the data it was fed)' % (correct, n_jobs))
        self.runlog.append(dict(correct=correct, total=n_jobs, slowest=slowest_sum or None, clocks=clocks or None, lw=self.set['lw'], blocks=self.set['blocks'], build=(self.build or {}).get('name'), finished=True, waves=total))
        self.do_check([self.set['out']]); self.check_big(self.set['out'])
    def do_run(self, a):
        if not self.jobs: raise ShellError('no jobs yet')
        self.link_preflight(ping=True)
        self.check_card()
        self.validate(self.jobs, dict(self.programs))
        if WV.has_refs(self.jobs): return self.run_waves('a job reads the answers of earlier jobs')
        tmp = self.tmpfile()
        try: rc, text = self._call_scblocks(self.scargs(tmp, False))
        finally: os.remove(tmp)
        if rc and 'far-RAM area ends' in text: return self.run_waves('the design does not fit the far RAM in one run')
        m = re.search(r'(\d+) of (\d+) jobs correct', text); ck = [int(x) for x in re.findall(r'(\d+) clocks = ', text)]
        self.runlog.append(dict(correct=int(m.group(1)) if m else None, total=int(m.group(2)) if m else len(self.jobs), slowest=max(ck) if ck else None, clocks=sum(ck) if ck else None,
                                lw=self.set['lw'], blocks=self.set['blocks'], build=(self.build or {}).get('name'), finished=(rc == 0 and m is not None)))
        for ln in text.rstrip().split('\n'):
            self.say(green(ln) if 'jobs correct' in ln and ln.split()[0] == ln.split()[2] else ln)
        if rc: return self.err('the run did not finish cleanly (code %d); nothing to compare' % rc)
        self.do_check([self.set['out']])
        self.check_big(self.set['out'])
    def do_check(self, a):
        if len(a) != 1: raise ShellError('usage: check RESULT.json   (the file run wrote)')
        import ladder_show_v3 as ladder_show, scbatch_v3 as _sb; _sb.IMEM = int(self.set['imem'] or 128)
        tmp = self.tmpfile()
        try:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf): rc = ladder_show.main([tmp, a[0]])
        finally: os.remove(tmp)
        for ln in buf.getvalue().rstrip().split('\n'): self.say(ln.replace('MATCH', green('MATCH')).replace('DIFFERENT', red('DIFFERENT')))
    def do_profile(self, a):
        import sc_calibrate_v1 as K
        if not a:
            names = sorted(os.path.basename(f)[:-5] for f in glob.glob(os.path.join(K.PROFILE_DIR, '*.json')))
            return self.say(bold('profiles: ') + (', '.join(cyan(n) for n in names) or dim('none')))
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf): K.show(K.load_profile(a[0]))
        self.say(buf.getvalue().rstrip())
        try:
            import lengthest_v1 as E
            m = E.fit_model(K.load_profile(a[0]))
            self.say('%s %.1f clocks per instruction (crc32), kinds measured: %s' % (bold('length model:'), m.cpi, m.kind_cpi or 'none'))
        except Exception as e: self.say(dim('(no length model: %s)' % e))
    # -------- the build store (ledger #1534)
    def store_dir(self):
        return self.cfg.get('store')
    def do_store(self, a):
        if a:
            p = os.path.abspath(os.path.expanduser(a[0]))
            if not os.path.isdir(p): raise ShellError('no such folder: %s' % p)
            self.cfg['store'] = p; ST.save_config(self.cfg); self.say('%s %s' % (green('store'), cyan(p)))
        else:
            self.say('store: %s' % (cyan(self.cfg['store']) if self.cfg.get('store') else dim('not set (set one with: store FOLDER)')))
        self.say(dim('searched: ' + ', '.join(ST.search_dirs(self.cfg.get('store')))))
    def do_builds(self, a):
        if a and a != ['all']: raise ShellError('usage: builds   |   builds all')
        every = a == ['all']; here = self._board()
        bl = [b for b in ST.find_builds(self.cfg.get('store')) if every or (b.get('board') or 'kintex_xc7k480t') == here]
        names = {'kintex_xc7k480t': 'Kintex card', 'tang_nano_20k': 'Tang Nano 20K'}
        if not bl: return self.say(dim('no builds found for the %s%s' % (names.get(here, here), ('' if every else ' (`builds all` lists the other cards\' builds)'))))
        if not every: self.say(dim('builds for the %s%s; the fit column is for that card (`builds all` lists every card\'s)' % (names.get(here, here), (' (target %s)' % self.target) if self.target else '')))
        self.say(bold('%-20s %-9s %-9s %-7s %-5s %-9s %-8s %-9s %-8s %s' % ('build', 'card', 'blocks x S', 'lanes', 'imem', 'LUTs', 'setup ns', 'fit', 'bitfile', 'note')))
        ulab = {b['name']: (r.get('user_name') or '') for b, r in NM.rows(self.cfg.get('store'))}
        for b in bl:
            bd = b.get('board') or 'kintex_xc7k480t'; f = b['fits'][bd]; ok, _ = ST.timing_verdict(b)
            fit = f['fit']; fc = green if fit == 'recommended' else (yellow if fit in ('tight', 'possible') else red)
            tm = ('%+.3f' % b['timing']['setup']) if b['timing'] else '?'
            self.say('%-20s %-9s %-9s %-7s %-5d %-9s %-8s %s %-8s %s' % (cyan(b['name']), 'Tang' if bd == 'tang_nano_20k' else 'Kintex', '%d x %d' % (b['blocks'], b['slices']), str(b['lanes'] or '-'), b['imem'],
                     ('%d' % b['luts']) if b['luts'] else (('~%d' % b['predicted']) if b['predicted'] else '?'), (red(tm) if ok is False else tm).ljust(8),
                     fc(fit.ljust(9)), green('yes') if b['bit'] else dim('no'), (cyan('[%s] ' % ulab[b['name']]) if ulab.get(b['name']) else '') + dim((b['card'] or '')[:46])))
    def do_pick(self, a):
        if self._board() != 'kintex_xc7k480t': raise ShellError('pick makes Kintex builds; the current target is a %s (`card ID` switches to a Kintex card; the Tang build is made by fpga/build_tang_v2.sh)' % self._board())
        usage = 'usage: pick BLOCKS SLICES LANES [UNITS [IMEM [LEVEL]]] [dsh=WORDS] [jk=BYTES]   |   pick largest SLICES LANES [UNITS [IMEM [LEVEL]]] [dsh=WORDS]   (jk = JTAG scan window in bytes, 1 to 255, level 6, default 32; dsh = shared RAM words per block, a power of two from 32 to 4096, default 256; LANES: 1 = no fusion unit, else 4, 8, 16 or 32; defaults UNITS 1, IMEM 1024, LEVEL 5, levels 0 to 6; example: pick 8 32 32)'
        a = list(a); dsh = 256; jk = 32
        for tk in list(a):
            if tk.startswith('dsh='): dsh = num(tk[4:]); a.remove(tk)
            elif tk.startswith('jk='): jk = num(tk[3:]); a.remove(tk)
        largest = bool(a) and a[0] == 'largest'
        if largest: a = a[1:]
        need = 2 if largest else 3
        if len(a) < need or len(a) > need + 3: raise ShellError(usage)
        v = [num(x) for x in a]; head, rest = v[:need], v[need:]
        nu, imem, level = (rest + [1, 1024, 5][len(rest):])[:3]
        if largest:
            s, w = head
            why = PK.legal(1, s, w, nu, imem, level, dsh, jk)
            if why: return self.say(red('cannot be built: ' + '; '.join(why)))
            r = PK.largest(s, w, nu, imem, level)
            if r is None: return self.say(red('no estimate for these numbers, or not even 1 block fits'))
            self.say('the most blocks of %d slices (%d-lane units, %d per block, %d code words, level %d) that fit the 80 %% working target: %s (about %d LUTs, %.1f %% of the card)' % (s, w, nu, imem, level, bold(str(r[0])), r[1], 100.0 * r[1] / PK.KINTEX_LUTS))
            self.say(dim('`pick %d %d %d` prints the commands for it' % (r[0], s, w) + ('' if (nu, imem, level) == (1, 1024, 5) else ' %d %d %d' % (nu, imem, level)) + ('' if dsh == 256 else ' dsh=%d' % dsh)))
            return
        nb, s, w = head
        self.say(PK.pick_report(nb, s, w, nu, imem, level, dsh, jk))
    def do_build(self, a):
        if self._board() != 'kintex_xc7k480t': raise ShellError('build makes Kintex builds; the current target is a %s (`card ID` switches to a Kintex card; the Tang build is made by fpga/build_tang_v2.sh)' % self._board())
        usage = 'usage: build BLOCKS SLICES LANES [UNITS [IMEM [LEVEL]]] [dsh=WORDS] [jk=BYTES] [name=YOURS] [note=TEXT] [go|force]   |   build NAME [go|force]   |   build status NAME   |   build collect NAME   |   build label BUILD YOURS   |   build names   (without `go` nothing is started; example: build 4 16 16 1 1024 3)'
        a = list(a)
        if a and a[0] == 'names':
            if len(a) != 1: raise ShellError('usage: build names')
            return self.say(NM.table_text(self.cfg.get('store')))
        if a and a[0] == 'label':
            if len(a) < 3: raise ShellError('usage: build label BUILD YOUR-NAME   (your own name for a build that exists; it can then be used in `use` and `load`)')
            try: r = NM.set_label(a[1], user_name=' '.join(a[2:]), store=self.cfg.get('store'))
            except KeyError as e: raise ShellError(str(e.args[0]))
            except ValueError as e: raise ShellError(str(e))
            return self.say('%s is now also called %s (the row is beside its bitstream)' % (cyan(r['name']), bold(r['user_name'])))
        user_name = note = None; dsh = 256; jk = 32
        for t in list(a):
            if t.startswith('dsh='): dsh = num(t[4:]); a.remove(t)
            elif t.startswith('jk='): jk = num(t[3:]); a.remove(t)
            elif t.startswith('name='): user_name = t[5:]; a.remove(t)
            elif t.startswith('note='): note = t[5:]; a.remove(t)
        if user_name is not None:
            why = NM.label_problem(user_name)
            if why: raise ShellError(why)
            other = NM.resolve(user_name, self.cfg.get('store'))
            if other: raise ShellError('the name %r is already used for %s' % (user_name, other))
        if len(a) == 2 and a[0] in ('status', 'collect'):
            name = a[1] if PK.parse_name(a[1]) else (NM.resolve(a[1], self.cfg.get('store')) or BD.job_name(a[1], self.cfg.get('store')) or a[1])      # your own name works here too (#1666)
            if not PK.parse_name(name): raise ShellError('%s is not a build name (like hp4s16u16n1i1024) or a name given with name= at launch' % a[1])
            if a[0] == 'status': return self.say(BD.status(name, self.cfg.get('store'))['text'])
            if BD.status(name, self.cfg.get('store'))['state'] == 'running': raise ShellError('%s is still running; `build status %s` says how far it is' % (name, name))
            try: r, txt = BD.collect(name, self.cfg.get('store'))
            except (OSError, ValueError) as e: raise ShellError('nothing to collect for %s: %s' % (name, e))
            return self.say((green if r['safe_to_load'] else red)(txt.split('\n')[0]) + '\n' + txt.split('\n', 1)[1])
        flag = a.pop() if a and a[-1] in ('go', 'force') else None
        if len(a) == 1 and PK.parse_name(a[0]):
            p = PK.parse_name(a[0]); nb, s, w, nu, imem, level, dsh = p['nb'], p['s'], p['w'], p['nu'], p['imem'], p['level'], p['dsh']; jk = p['jk']
        else:
            if len(a) < 3 or len(a) > 6: raise ShellError(usage)
            v = [num(x) for x in a]; nb, s, w = v[:3]; nu, imem, level = (v[3:] + [1, 1024, 5][len(v) - 3:])[:3]
        name = PK.short_name(level, nb, s, w, nu, imem, dsh, jk)
        try: info = BD.prepare(level, nb, s, w, nu, imem, store=self.cfg.get('store'), dsh=dsh, jk=jk)
        except ValueError as e: raise ShellError(str(e))
        self.say(bold(name) + dim('  (files made in %s)' % info['work']))
        for t, ok in info['steps']: self.say('  %s %s' % (green('ok ') if ok else red('BAD'), t))
        if not info['ok']: raise ShellError('the build files are not right; nothing started')
        f = PK.fit(nb, s, w, nu, imem, level); vok, how = BD.vivado_found()
        self.say('  %s %s' % (green('ok ') if vok else red('BAD'), how))
        self.say('  size: %s' % (('%d LUTs = %.1f %% of the card (%s), %s' % (f['luts'], 100.0 * f['frac'], f['trust'], f['verdict'])) if f['luts'] else f['how']))
        if dsh != 256:
            for l in PK.shared_lines(nb, imem, dsh, name)[:2]: self.say('  ' + l)
        if user_name: self.say('  your name for it: %s%s (kept in a row beside the bitstream; the build keeps its shape name)' % (user_name, ('; note: ' + note) if note else ''))
        if flag is None:
            return self.say(dim('nothing started. `build %s go` starts Vivado in the background (%s; the machine stays usable); `build status %s` and `build collect %s` follow it.' % (name, PK.build_time_text(f['luts']), name, name)))
        if not vok: raise ShellError(how)
        if f['verdict'] != 'fits' and flag != 'force': raise ShellError('%s: %s; add `force` to build it anyway' % (name, 'no size estimate' if f['luts'] is None else f['verdict']))
        if BD.status(name, self.cfg.get('store'))['state'] == 'running': raise ShellError('%s is already running (`build status %s`)' % (name, name))
        if not self.cfg.get('store'): self.cfg['store'] = BD.DEFAULT_BASE; os.makedirs(BD.DEFAULT_BASE, exist_ok=True); ST.save_config(self.cfg); self.say(dim('store set to %s (builds and results go there)' % BD.DEFAULT_BASE))
        job = BD.launch(info, user_name=user_name, note=note)
        self.say(green('started %s at %s (pid %d).' % (name, job['started_text'], job['pid'])) + ' It is detached: closing the shell does not stop it. `build status %s` shows progress; when it ends, `build collect %s`. Nothing is loaded onto the card.' % (name, name))
    def do_target(self, a):
        tg = json.load(open(os.path.join(HERE, 'targets_v1.json')))
        for k, t in tg.items():
            if k.startswith('_'): continue
            self.say('%s  %s' % (cyan(k), t['name']))
            self.say('    %d %s, %s MHz, working target %d %% = %d LUTs%s' % (t['luts'], t['lut_kind'], t['clock_mhz'], int(100 * t['target_fraction']), int(t['target_fraction'] * t['luts']),
                     '' if t.get('s_core_builds_measured') else ('; %d S-Core build%s measured (see `builds`)' % (len(ST.load_tang_records()), '' if len(ST.load_tang_records()) == 1 else 's') if (k == 'tang_nano_20k' and ST.load_tang_records()) else '; ' + yellow('no S-Core pool has been built for this board, so fit is unknown'))))
        self.say(dim('`fit NB S ULW NU IMEM` says what a design size would need; `builds` shows the fit of each known build'))
    def do_fit(self, a):
        if len(a) < 4: raise ShellError('usage: fit BLOCKS SLICES ULW UNITS [IMEM]   (ULW: log2 of the lanes of a fusion unit, 0 = none; example: fit 8 32 5 1 1024)')
        nb, s, ulw, nu = [num(x) for x in a[:4]]; imem = num(a[4]) if len(a) > 4 else 128
        m = M.manifest(nb, s, ulw, nu, imem)
        p = m['predicted_luts']
        self.say('%s %d blocks of %d slices = %d slices, %s, %d code words' % (bold('design:'), nb, s, nb * s, ('fusion units of %d lanes, %d per block' % (1 << ulw, nu)) if ulw else 'no fusion units', imem))
        self.say('predicted LUTs: %s (%s)' % (('%d' % p['low'] if p['low'] == p['high'] else '%d to %d' % (p['low'], p['high'])) if p['low'] else 'not known', p['basis']))
        for k, r in m['targets'].items():
            fc = green if r['fit'] == 'recommended' else (yellow if r['fit'] in ('tight', 'possible') else red if r['fit'] == 'no' else dim)
            self.say('  %-18s %s  %s%s' % (k, fc(r['fit'].ljust(11)), ('%.0f %%  ' % (100 * r['lut_fraction'][1])) if 'lut_fraction' in r else '', dim(r['why'])))
    def _get_build(self, text):
        """a build by its own name, a short form of it, or the user's own name for it (the table row beside the build's file, #1659)"""
        real = NM.resolve(text, self.cfg.get('store'))
        return ST.get_build(self.cfg.get('store'), real or text)
    def do_use(self, a):
        if len(a) != 1: raise ShellError('usage: use BUILD   (builds lists them)')
        try: b = self._get_build(a[0])
        except KeyError as e: raise ShellError(str(e.args[0]))
        self._check_board(b)
        for k, v in ST.host_settings(b).items(): self.set[k] = v
        self.build = b; JX.install(int(b.get('mul_units') or 0), narrow=bool(b.get('narrow_loads')))
        self.say('%s %s: blocks %d, slices %d, unit-lw %s, imem %d%s' % (green('using'), cyan(b['name']), b['blocks'], b['slices'], self.set['unit-lw'], b['imem'], (', shared RAM %d words (dsh)' % b['dsh']) if b.get('dsh', 256) != 256 else ''))
        if self._wide_ok():
            pn = PK.parse_name(b['name'])
            self.say(yellow('level 6 (ht): a job may ask for lw up to the unit width (%d lanes), also wider than the slices of a block; the group then takes the widest aligned group the block holds (all of an 8-slice block, 16 of 24 slices), the unit still works at its full width. %d fusion unit(s) per block: at most that many fused jobs run with a unit at once (set fused-split on cuts a batch at that number). Run on the card: 8 and 24 slice blocks, lw 0 to 5 (#1693 to #1709).' % (1 << (self.set['unit-lw'] or 0), pn['nu'])))
        ok, text = ST.timing_verdict(b)
        self.say('timing: %s' % (green(text) if ok else red(text) if ok is False else yellow(text)))
        if not b['bit']: self.say(yellow('no bitstream for it in the store; plan works, load and run need one'))
        self.card_note(b)
    def card_note(self, b):
        """say whether the build just chosen is the one on the card (use only changes the host's settings)"""
        if self.card_build == b['name']: self.say(green('this build is on the card (%s)' % ('loaded in this session' if self.card_src == 'loaded' else 'its label is on the card')))
        elif self.card_build: self.say(yellow('host settings only: the card still holds %s. `load %s` puts this one on the card.' % (self.card_build, b['name'])))
        else: self.say(yellow('host settings only: the shell does not know what is on the card (nothing loaded in this session, no label read yet: `card` reads it). `load %s` puts this one there.' % b['name']))
    def _card_run(self, args):
        """run card_label_v1.py through the shell's runner (needs the card link) -> (return code, parsed report, text)"""
        r = self.runner([sys.executable, os.path.join(HERE, 'card_label_v1.py')] + list(args), capture_output=True, text=True, cwd=HERE)
        text = (r.stdout or '') + (r.stderr or '')
        return r.returncode, CL.parse_report(r.stdout or ''), text
    @staticmethod
    def _label_ok(d):
        """is the label on the card believable: it must agree with what the board reports -> (ok, why not)"""
        lab, bd = d.get('label'), d.get('board')
        if not lab: return False, d.get('why') or 'no label'
        if bd and (lab['slices'] != bd['S'] or lab['imem'] != bd['imem']): return False, 'the label says %d slices and %d code words, the board reports %d and %d' % (lab['slices'], lab['imem'], bd['S'], bd['imem'])
        if d.get('blocks') is not None and lab['blocks'] != d['blocks']: return False, 'the label says %d blocks, the probe counted %d' % (lab['blocks'], d['blocks'])
        return True, ''
    def _take(self, d):
        """remember what a report said; trust the label only when it agrees with the board"""
        self.card_info = dict(board=d.get('board'), blocks=d.get('blocks'), label=d.get('label'), why=d.get('why'), t=time.time())
        ok, why = self._label_ok(d)
        self.card_info['label_ok'] = ok; self.card_info['label_why'] = why
        return ok, why
    def label_step(self, b):
        """after a successful load or a stamp: write the label, count the blocks, compare with the build.  False = the card does not match the build"""
        args = ['write', b['name'], str(b['blocks']), str(b['slices']), str(b['lanes'] or 0), str(b['units'] if b['lanes'] else 0), str(b['imem']), '0']
        try: rc, d, text = self._card_run(args)
        except Exception as e: rc, d, text = 1, CL.parse_report(''), str(e)
        self._learned = True
        if d.get('blocks') is not None: self.card_info = dict(board=d.get('board'), blocks=d['blocks'], label=d.get('label'), why=None, t=time.time(), label_ok=bool(d.get('label')), label_why='')
        if d.get('blocks') is not None and d['blocks'] != b['blocks']:
            self.err('the card reports %d blocks but the build %s has %d' % (d['blocks'], b['name'], b['blocks']))
            self.card_build = None; self.card_src = None; return False
        if rc == 0 and d.get('written'): self.label_written = True; self.say(green('label written on the card (far RAM 0x0100): %s, the card has %s blocks' % (b['name'], d['blocks'])))
        else:
            last = [l for l in text.strip().split('\n') if l.strip()][-1:] or ['no answer']
            self.say(yellow('could not write the label on the card (%s); the load itself is fine, and the shell remembers it for this session' % last[0][:120]))
        return True
    def learn_card(self):
        """read the card's report and label; take the label as what is on the card when it agrees with the board"""
        self._card_err = ''
        try: rc, d, text = self._card_run(['read'])
        except Exception as e: self._card_err = str(e); return None
        if rc != 0 or not d.get('board'): self._card_err = text; return None       # a failed read is not 'learned': the next run or card tries again
        self._learned = True
        ok, why = self._take(d)
        if ok and self.card_build != d['label']['name']: self.card_build = d['label']['name']; self.card_src = 'label'
        return d
    def pick_openocd(self, user=None):
        """choose, apply and remember which openocd this shell uses (openocd_path_v1.py)"""
        self.openocd_path, self.openocd_line = OP.choose(user)
    def _unread_reason(self):
        """why a card read failed, in the helper's own words plus what to check"""
        text = getattr(self, '_card_err', '') or ''
        last = [l for l in text.strip().split('\n') if l.strip()][-1:]
        d = LC.diagnose(text)
        return ((last[0][:140] + '. ') if last else 'no answer. ') + (d if d else 'check that the header board and the USB lead are seated, that the card is powered and that a build is loaded') + window_hint(text)
    def link_preflight(self, ping=False):
        """ledger #1564: before sending to the card, check the USB adapter (and with ping=True the card's answer).  Stops with a plain sentence when the link is not sound."""
        if not self.set.get('linkcheck'): return
        tt = self._cur_target()
        if tt and (tt.get('link') or {}).get('port'):                      # a card on a serial port (the Tang): the check is that the device is there; there is no USB-adapter watch or JTAG ping for it
            if not os.path.exists(tt['link']['port']): raise ShellError('the serial device %s of this target is not there: plug the card in, and check `card scan` for the device names (they change between boots; the /dev/serial/by-id names do not)' % tt['link']['port'])
            return
        st, msg = self.watch.check()
        if st == 'missing': raise ShellError(msg)
        if st == 'dropped': self.say(yellow(msg))
        if not ping: return
        for attempt in range(1, LINK_TRIES + 1):
            try: r = self.runner([sys.executable, os.path.join(HERE, 'link_check_v2.py'), 'ping'], capture_output=True, text=True, cwd=HERE)
            except Exception as e: raise ShellError('the link check could not run: %s' % e)
            if r.returncode == 0 or attempt == LINK_TRIES: break
            self.say(yellow('the link check failed (try %d of %d); waiting %g s and trying again' % (attempt, LINK_TRIES, LINK_WAIT))); time.sleep(LINK_WAIT)
        text = (r.stdout or '') + (r.stderr or '')
        if r.returncode != 0:
            bad = [l for l in text.strip().split('\n') if l.startswith('PING FAILED')] or [l for l in text.strip().split('\n') if l.strip()][-1:] or ['no answer']
            raise ShellError('the link to the card failed its check, nothing was sent: %s%s' % (bad[0][:160], ('. ' + LC.diagnose(text)) if LC.diagnose(text) else '. Reseat the header board and the USB lead, then try again') + window_hint(text))
        self.say(dim('link checked: the board answers' + ('' if st != 'dropped' else ' (but see the adapter warning above)') + ((' [' + self.openocd_line + ']') if getattr(self, 'openocd_line', None) else '')))
    def explain_link(self, text):
        """after an error: if it looks like a link problem say what to look at, and whether the adapter dropped off USB"""
        d = LC.diagnose(text)
        if not d: return
        self.say(yellow('what to check: ' + d + window_hint(text)))
        if self.set.get('linkcheck'):
            st, msg = self.watch.check()
            if st in ('dropped', 'missing'): self.say(yellow(msg))
    # -------- several cards on one machine (ledger #1626, PICKER_SCOPE_v1.md section 3b)
    T_KEYS = ('build', 'card_build', 'card_src', 'card_info', '_learned', 'label_written')
    S_KEYS = ('blocks', 'slices', 'unit-lw', 'imem', 'narrow-loads', 'mul-units')
    @property
    def build(self): return self.__dict__.get('_build')
    @build.setter
    def build(self, b):
        self.__dict__['_build'] = b; _window_env(b)
    def _board(self):
        tt = self._cur_target(); return tt['type'] if tt else 'kintex_xc7k480t'
    def _check_board(self, b):
        """a build is made for one kind of card: stop when the current target is the other kind"""
        bb = b.get('board') or 'kintex_xc7k480t'
        if bb != self._board(): raise ShellError('build %s is made for the %s, the current target %s is a %s: `card ID` switches to a card of the right kind' % (b['name'], bb, self.target or '(none)', self._board()))
    def _cur_target(self): return (self.cfg.get('targets') or {}).get(self.target) if self.target else None
    def prompt_text(self): return 'score[%s]> ' % self.target if self.target else 'score> '
    def _enter_target(self, tid, first=False):
        """make tid the current target (None = no targets: the single implicit card of v14): save the state of the one we leave, restore this one's, point the link at its adapter"""
        if not first and self.target: self.tstate[self.target] = dict({k: getattr(self, k) for k in self.T_KEYS}, **{'set:' + k: self.set[k] for k in self.S_KEYS})
        self.target = tid
        if first or tid is None: pass
        if tid and tid in self.tstate:
            st = self.tstate[tid]
            for k in self.T_KEYS: setattr(self, k, st[k])
            for k in self.S_KEYS: self.set[k] = st['set:' + k]
        elif not first:
            self.build = self.card_build = self.card_src = self.card_info = None; self._learned = False; self.label_written = False
        t = self._cur_target()
        if t:
            link = t.get('link') or {}
            folder = os.path.join(os.path.dirname(ST.config_path()), '.score_shell_targets')
            os.environ['SCORE_OPENOCD_CFG'] = TG.write_openocd_cfg(tid, t, os.path.join(HERE, 'k7', 'openocd_ft232h.cfg'), folder)
            os.environ['SCORE_OPENOCD_TCL'] = str(t['tcl_port'])
            self.set['port'] = link['port'] if link.get('port') else 'jtag'
            if link.get('port'): os.environ['SCORE_LINK_PORT'] = link['port']        # the card tools (card_label_v1, card_trap_v1) read this: a serial device instead of the JTAG link
            else: os.environ.pop('SCORE_LINK_PORT', None)
            self.watch = TG.Watch(t)
        else:
            os.environ.pop('SCORE_OPENOCD_CFG', None); os.environ.pop('SCORE_OPENOCD_TCL', None)
            os.environ.pop('SCORE_LINK_PORT', None)
            if not first: self.set['port'] = 'jtag'
            self.watch = LC.Watch()
        if self.build: JX.install(int(self.build.get('mul_units') or 0), narrow=bool(self.build.get('narrow_loads')))
        else: JX.install(int(self.set['mul-units'] or 0), narrow=bool(self.set['narrow-loads']))
    def card_scan(self, a):
        everything = a[:1] == ['all']
        if a and not everything: raise ShellError('usage: card scan [all]')
        sc = TG.scan(cfg=self.cfg, all_devices=everything)
        for ln in TG.lines(sc): self.say(ln)
        reg = sc['registry_matches']; tg = (self.cfg.get('targets') or {})
        new = [u for u in sc['usb'] if u['known'] and u['path'] not in reg]
        if not sc['usb'] and not sc['serial']: self.say(yellow('nothing found: no known adapter on USB and no serial device. Check the USB lead and the power of the card; `card scan all` lists every USB device (to read off the id of one this project does not know yet).'))
        for n, u in enumerate(new):
            ty = u['known'].get('card_type') or '(card type)'
            who = ('serial=' + u['serial']) if u['serial'] else ('usb=' + u['path'])
            same = sum(1 for x in sc['usb'] if x['serial'] and x['serial'] == u['serial'])
            ports = [s for s in sc['serial'] if u['serial'] and u['serial'] in s['name']] if ty != 'kintex_xc7k480t' else []
            if any('-if01' in s['name'] for s in ports): ports = [s for s in ports if '-if01' in s['name']]     # two-interface adapter (the Tang's): interface 1 is the UART, interface 0 its JTAG side (ledger #1630)
            if ports:                                                          # a card with a serial link (the Tang): the adapter's serial devices are its ports
                for s in ports: self.say(green('new: card add NAME %s port=%s' % (ty, s['device'])) + dim('   (%s)' % s['name']))
                continue
            self.say(green('new: card add %s %s %s' % ('NAME', ty, who)) + (yellow('   (another device has the same serial number: use usb=%s instead)' % u['path']) if same > 1 and u['serial'] else ''))
        if not tg and sc['usb']: self.say(dim('no targets are registered: the shell uses the one adapter it finds, as before. `card add` registers them by name.'))
    def card_add(self, a):
        if len(a) < 2: raise ShellError('usage: card add ID TYPE [serial=S | usb=POSITION | port=DEVICE]   (TYPE: %s; `card scan` prints a ready line for each adapter it finds)' % ', '.join(k for k in json.load(open(os.path.join(HERE, 'targets_v1.json'))) if not k.startswith('_')))
        tid, ty = a[0], a[1]; link = {}
        for w in a[2:]:
            if w.startswith('serial='): link['serial'] = w[7:]
            elif w.startswith('usb='): link['usbpath'] = w[4:]
            elif w.startswith('port='): link['port'] = w[5:]
            else: raise ShellError('unknown option %r (serial= usb= port=)' % w)
        if not link:
            cand = [u for u in TG.scan_usb(all_devices=False, known=TG.known_ids(self.cfg)) if u['known'].get('card_type') == ty and not any(TG.link_from_usb(u).items() <= (tt.get('link') or {}).items() for tt in (self.cfg.get('targets') or {}).values())]
            if len(cand) != 1: raise ShellError('%d unregistered adapters of type %s found: say which one (serial=... or usb=...); `card scan` lists them' % (len(cand), ty))
            link = TG.link_from_usb(cand[0])
        try: t = TG.add(self.cfg, tid, ty, link)
        except TG.TargetError as e: raise ShellError(str(e))
        ST.save_config(self.cfg)
        if self.target is None or self.cfg.get('current_target') == tid: self._enter_target(tid)
        self.say('%s %s (%s, %s, OpenOCD port %d)%s' % (green('target'), cyan(tid), ty, ', '.join('%s %s' % kv for kv in sorted(link.items() )), t['tcl_port'], ' - now the current target' if self.target == tid else ''))
    def card_remove(self, a):
        if len(a) != 1: raise ShellError('usage: card remove ID')
        try: TG.remove(self.cfg, a[0])
        except TG.TargetError as e: raise ShellError(str(e))
        self.tstate.pop(a[0], None); ST.save_config(self.cfg)
        if self.target == a[0]: self._enter_target(TG.current_id(self.cfg))
        self.say('removed target %s%s' % (a[0], ('; the current target is now %s' % self.target) if self.target else ''))
    def card_switch(self, tid):
        try: TG.select(self.cfg, tid)
        except TG.TargetError as e: raise ShellError(str(e))
        ST.save_config(self.cfg)
        if tid != self.target: self._enter_target(tid)
        t = self._cur_target(); self.say('%s %s (%s): its own adapter and card state; `card` reads it' % (green('current target'), cyan(tid), t['type']))
    def card_list(self):
        tg = self.cfg.get('targets') or {}
        self.say(bold('targets:'))
        for tid in sorted(tg):
            t = tg[tid]; l = t.get('link') or {}; u = TG.find_adapter(t) if not l.get('port') else None
            where = ('port ' + l['port']) if l.get('port') else (('serial ' + l['serial']) if l.get('serial') else ('usb ' + l.get('usbpath', '?')))
            state = (green('found') if u else red('MISSING')) if not l.get('port') else dim('serial device (not checked)')
            held = self.card_build if tid == self.target else (self.tstate.get(tid) or {}).get('card_build')
            self.say('  %s %-8s %-18s %-22s %s  %s' % ('*' if tid == self.target else ' ', cyan(tid), t['type'], where, state, ('on it: ' + held) if held else dim('(not read in this session)')))
    def do_card(self, a):
        if a and a[0] == 'stamp': return self.card_stamp(a[1:])
        if a and a[0] == 'scan': return self.card_scan(a[1:])
        if a and a[0] == 'add': return self.card_add(a[1:])
        if a and a[0] == 'remove': return self.card_remove(a[1:])
        if len(a) == 1: return self.card_switch(a[0])
        if a: raise ShellError('usage: card   |   card ID   |   card scan [all]   |   card add ID TYPE [serial=S | usb=POS | port=DEV]   |   card remove ID   |   card stamp BUILD')
        if self.cfg.get('targets'): self.card_list()
        return self.card_read()
    def card_read(self):
        cur = (self.build or {}).get('name')
        self.link_preflight(ping=False)
        if getattr(self, 'openocd_line', None): self.say(dim(self.openocd_line))
        d = self.learn_card()
        if d is None:
            self.say(yellow('could not read the card: %s; last known, NOT confirmed now:' % self._unread_reason()))
            if self.card_build: self.say('  %s: %s' % ('on the card by the label read earlier' if self.card_src == 'label' else 'loaded in this session', green(self.card_build)))
            else: self.say(yellow('  nothing was loaded in this session'))
        else:
            b = d['board']; self.say('the card reports: version %d, %s blocks, %d slices per block, %d code words, shared RAM %d words' % (b['version'], d['blocks'], b['S'], b['imem'], b['shared']))
            ci = self.card_info
            if d.get('label'):
                lab = d['label']; when = time.strftime('%H:%M:%S %d %b', time.localtime(lab['time']))
                if ci['label_ok']: self.say('label on the card: %s (written %s; %s blocks, %d slices, %d lanes, %d code words)' % (green(lab['name']), when, lab['blocks'], lab['slices'], lab['lanes'], lab['imem']))
                else: self.say(yellow('label on the card names %s but it is not trusted: %s' % (lab['name'], ci['label_why'])))
            else:
                self.say(yellow('no label on the card (%s): it was loaded by hand or never by this shell since power-up. `card stamp BUILD` records one after checking the board.' % (d.get('why') or 'none')))
                if self.card_build and self.label_written: self.say(yellow('this session loaded %s, so the card was probably reloaded by hand since: the shell no longer says what is on it' % self.card_build)); self.card_build = None; self.card_src = None; self.label_written = False
            if not (d.get('label') and ci['label_ok']) and self.card_src == 'label': self.card_build = None; self.card_src = None
        self.say('chosen for the host settings: %s' % (cyan(cur) if cur else 'none'))
        if self.card_build and cur and cur != self.card_build: self.say(red('they differ: run will refuse. `load %s` or `use %s`' % (cur, self.card_build)))
        elif not self.card_build: self.say(yellow('what is on the card is not known to the shell: run does not check the build, only the block count'))
    def card_stamp(self, a):
        if len(a) != 1: raise ShellError('usage: card stamp BUILD   (after loading a build by hand: checks the board against the build, then writes the label)')
        try: b = self._get_build(a[0])
        except KeyError as e: raise ShellError(str(e.args[0]))
        rc, d, text = self._card_run(['read'])
        if rc != 0 or not d.get('board'): self._card_err = text; raise ShellError('could not read the card: %s' % self._unread_reason())
        bad = []
        if d['board']['S'] != b['slices']: bad.append('the board has %d slices per block, %s has %d' % (d['board']['S'], b['name'], b['slices']))
        if d['board']['imem'] != b['imem']: bad.append('the board has %d code words, %s has %d' % (d['board']['imem'], b['name'], b['imem']))
        if d['blocks'] != b['blocks']: bad.append('the card has %s blocks, %s has %d' % (d['blocks'], b['name'], b['blocks']))
        if bad:
            for m in bad: self.err(m)
            self.say(dim('nothing was written; the card does not match that build')); return
        self.card_build = b['name']; self.card_src = 'loaded'
        if self.label_step(b):
            self.set.update(ST.host_settings(b)); self.build = b; JX.install(int(b.get('mul_units') or 0), narrow=bool(b.get('narrow_loads')))
            self.say(green('now on the card: %s (stamped; the board matches the build)' % b['name']))
    def check_card(self):
        if self.card_build is None and self.label_check and not self._learned: self.learn_card()
        cur = (self.build or {}).get('name')
        if self.card_build and cur and cur != self.card_build:
            raise ShellError('the card holds %s but the settings are for %s: `load %s` first, or `use %s` to plan for what is on the card' % (self.card_build, cur, cur, self.card_build))
        ci = self.card_info
        if ci and ci.get('blocks') and self.set['blocks'] and int(self.set['blocks']) > ci['blocks']:
            raise ShellError('the settings ask for %s blocks but the card has %d: `set blocks %d`, or `use` a build with that many' % (self.set['blocks'], ci['blocks'], ci['blocks']))
    def do_load(self, a):
        if not a: raise ShellError('usage: load BUILD [confirm]   (loads the bitstream into the card SRAM, then runs the first-read test and checks the board against the build)')
        confirm = 'confirm' in a[1:]
        n = release_links()
        if n: self.say(dim('closed %d OpenOCD link(s) left open by earlier runs, so the loader can use the adapter' % n))
        self.link_preflight(ping=False)
        try: b = self._get_build(a[0])
        except KeyError as e: raise ShellError(str(e.args[0]))
        self._check_board(b)
        loader = ST.find_loader_for(self._board(), {'loader': self.set['loader']} if self.set['loader'] else self.cfg)
        t = self._cur_target(); runner = self.runner
        if t and t['type'] == 'kintex_xc7k480t' and (t.get('link') or {}).get('serial'):                      # several cards: pick the adapter by its serial number (openFPGALoader --ftdi-serial: the option name is NOT yet checked against the installed loader)
            ser = t['link']['serial']
            def runner(cmd, **kw):
                if '-c' in cmd and 'ft232' in cmd: i = cmd.index('ft232') + 1; cmd = list(cmd[:i]) + ['--ftdi-serial', ser] + list(cmd[i:])
                return self.runner(cmd, **kw)
        ok, msg = ST.load_bitstream(b, confirm=confirm, loader=loader, runner=runner)
        if not ok: raise ShellError(msg)
        self.say(green(msg))
        self.card_build = b['name']; self.card_src = 'loaded'; self.label_written = False; self._learned = False      # the bitstream is in the card's SRAM now (the checks below may still fault it)
        for k, v in ST.host_settings(b).items(): self.set[k] = v
        self.build = b; JX.install(int(b.get('mul_units') or 0), narrow=bool(b.get('narrow_loads')))
        if self._board() == 'tang_nano_20k': time.sleep(0.5)                  # the design starts by itself after the load; give its power-on reset and the UART a moment
        info, text = ST.first_read(runner=self.runner, port=(self.set['port'] if self._board() == 'tang_nano_20k' else 'jtag'))
        bad = ST.compare_board(b, info)
        if bad:
            for m in bad: self.err(m)
            self.card_build = None; self.card_src = None; self.say(yellow('the card does not match the build: the shell no longer says what is on it'))
            self.say(dim(text.strip()[-400:])); return
        self.say(green('first-read test healthy; the board reports %s slices per block and %s code words, as the build says' % (info.get('S'), info.get('imem_words'))))
        if not self.label_step(b): return
        self.say(green('now on the card: %s (loaded in this session)' % b['name']))
        self.say('settings now: blocks %d, unit-lw %s, imem %d' % (self.set['blocks'], self.set['unit-lw'], self.set['imem']))
    def do_trap(self, a):
        if len(a) > 2: raise ShellError('usage: trap [BLOCKS [JOBS]]   (defaults: the blocks of the settings, and at least 16 job numbers per block)')
        nb = num(a[0]) if a else self.set['blocks']; nt = num(a[1]) if len(a) > 1 else max(16, len(self.jobs))
        self.link_preflight(ping=False)
        r = self.runner([sys.executable, os.path.join(HERE, 'card_trap_v1.py'), str(nb), str(nt)], capture_output=True, text=True, cwd=HERE)
        text = (r.stdout or '') + (r.stderr or '')
        m = re.search(r'TRAPS found=(\d+) scanned=(\d+)x(\d+)', text)
        if r.returncode or not m:
            last = [l for l in text.strip().split('\n') if l.strip()][-1:] or ['no answer']
            raise ShellError('could not read the trap causes: %s' % last[0][:200])
        for b, t, c, why, ad in re.findall(r'^TRAP block=(\d+) tid=(\d+) cause=(\d+) why=(\S+) addr=(0x[0-9a-f]+)', text, re.M):
            self.say('%s block %s job %s: cause %s, %s, address %s' % (red('TRAP'), b, t, bold(c), __import__('card_trap_v1').CAUSES.get(int(c), '?'), ad))
        n = int(m.group(1))
        self.say(green('no trap recorded') if n == 0 else bold('%d job%s trapped' % (n, '' if n == 1 else 's')) + dim(' (asked %s blocks x %s job numbers)' % (m.group(2), m.group(3))))
    def do_usage(self, a):
        if len(a) > 1: raise ShellError('usage: usage [BLOCKS]   (default: the blocks of the settings)')
        nb = num(a[0]) if a else self.set['blocks']
        self.link_preflight(ping=False)
        r = self.runner([sys.executable, os.path.join(HERE, 'card_usage_v2.py'), str(nb)], capture_output=True, text=True, cwd=HERE)
        text = (r.stdout or '') + (r.stderr or '')
        rows = re.findall(r'^USAGE block=(\d+) slices=(\d+) cycles=(\d+) allocated=(\d+) running=(\d+) waiting=(\d+) busy=([0-9,]+)', text, re.M)
        if r.returncode or not rows:
            last = [l for l in text.strip().split('\n') if l.strip()][-1:] or ['no answer']
            raise ShellError('could not read the slice usage: %s' % last[0][:200])
        for b, n in re.findall(r'^LAUNCHERR block=(\d+) launch_err=(\d+)', text, re.M):
            if int(n): self.say(red('block %s: the dispatcher counted %s launch(es) whose fit check failed (launch_err); sc_sys carries such a launch out anyway, so the result of that run is not to be trusted' % (b, n)))
        for b, s, cyc, al, run_, wt, busy in rows:
            v = [int(x) for x in busy.split(',')]; used = sum(1 for x in v if x)
            self.say(bold('block %s' % b) + ': %s slices; %s busy at some time since the block was reset, %s never; now allocated %s, running %s, waiting %s' % (s, bold(str(used)), bold(str(len(v) - used)), al, run_, wt))
            i = 0
            while i < len(v):
                j = i
                while j + 1 < len(v) and v[j + 1] == v[i]: j += 1
                rng = 'slice %d' % i if i == j else 'slices %d-%d' % (i, j)
                self.say('  %s: %s' % (rng, ('busy %s clocks' % format(v[i], ',')) if v[i] else dim('never busy')))
                i = j + 1
        self.say(dim('busy = clocks the dispatcher had the slice marked busy since the block was reset (a run resets it). A slice held for a fused group counts as busy whether or not it works on its own; the numbers are only from the last run, so read them right after it.'))
    def do_help(self, a):
        if a:
            c = a[0].lower()
            if c not in self.cmds: raise ShellError('no command %r' % c)
            _, usage, text = self.cmds[c]; self.say(bold(usage)); self.say(text); return
        self.say(bold('S-Core shell %s' % VERSION))
        W = 24                                                        # a usage longer than this gets a line of its own, the explanation under it
        for group, names in GROUPS:
            self.say(bold(group))
            for n in names:
                _, usage, text = self.cmds[n]; first = text.split('\n')[0]
                if len(usage) <= W: self.say('  %s  %s' % (cyan(usage.ljust(W)), first))
                else: self.say('  ' + cyan(usage)); self.say('  %s  %s' % (' ' * W, first))
        self.say(dim('`help COMMAND` for more; Tab completes; `quit` leaves.'))
    def do_import(self, a):
        import import_shell_v2 as IS
        IS.do_import(self, a, ShellError)
    def do_pause(self, a):
        try: s = float(a[0]) if len(a) == 1 else None
        except ValueError: s = None
        if s is None or not 0 <= s <= 60: raise ShellError('usage: pause SECONDS   (0 to 60)')
        time.sleep(s)
    def do_release(self, a):
        if a: raise ShellError('usage: release   (closes the OpenOCD links that earlier runs left open; `load` does this by itself)')
        n = release_links(); self.say('closed %d OpenOCD link(s); the next run opens a new one' % n if n else 'no OpenOCD link of this shell was open')
    def do_version(self, a):
        self.say('S-Core shell %s  (score_shell_%s.py)' % (VERSION, VERSION))
    def do_quit(self, a):
        if self.dirty and self.jobs and not getattr(self, 'quit_warned', False):
            self.quit_warned = True; return self.say(yellow('the job list is not saved (save FILE.json); type quit again to leave anyway'))
        self.quit = True

VERSION = 'v49'
PLAIN_LINE = re.compile(r'[A-Za-z0-9 _.,:=+/-]+\Z')          # a line of only these characters has the same words under str.split() as under shlex.split (#1851)
LINK_TRIES = 4                                                     # the link check before a run tries this many times ...
LINK_WAIT = 2.0                                                    # ... this many seconds apart (the USB link was seen to fail for a few commands and recover, #1743)

# (command name -> (method suffix, usage line, help text)); the order here is the order of SHELL_v49.md
COMMANDS = {
    'add':      ('add', 'add KIND DATA [arg=N] [lw=N|auto] [crit] [from=J] [argfrom=J]', 'add a job. DATA is numbers (hex ok) or `seq START COUNT STEP`. The expected answer is shown at once.\nExamples:  add vsum 1 2 3 4     add vmax seq 5 80 3     add vxor 1 2 3 arg=255\nKinds: built in vsum vscale vstress; library crc32 vgain vmax vprefix vmin vxor vcount (brought in by themselves); or your own (register).'),
    'addbig':   ('addbig', 'addbig KIND DATA [arg=N] [chunk=N] [lw=N] [crit] [combine=RULE]', 'add a job whose data is longer than one job can hold (about 247 words at 256 shared words): the data is cut into pieces, each piece is an ordinary job, and run puts the answers back together and compares them with the answer for the whole data.\nExamples:  addbig vsum seq 1 1000 1     addbig vgain seq 1 500 1 arg=128 chunk=60     addbig mymax seq 5 800 7 combine=max\nFor per-word kinds the answers are joined; for totals (sum min max xor or and) the totals of the pieces are totalled again; vprefix carries the running sum across. crc32 and recipes with diff / prefix cannot be split.'),
    'list':     ('list', 'list', 'the jobs typed so far, numbered.'),
    'show':     ('show', 'show', 'the jobs with the answers they should give (computed on this computer).'),
    'remove':   ('remove', 'remove N', 'delete job number N.'),
    'dup':      ('dup', 'dup N [TIMES]', 'copy job N (once or TIMES times) at the end of the list.'),
    'loop':     ('loop', 'loop KIND DATA [arg=N] [lw=N] (rounds=N | until=same) max=N [keep=all|last] [quick] [dry]', 'run one job again and again: the whole answer of a round becomes the data of the next. Stops after N rounds, or when a round gives the same answer as the one before; max=N is always needed so it ends. Each round runs on the card and is checked against the expected answer; `quick` does the link check and the card check in round 1 only. After the loop it says where the time went. `dry` works the loop out in Python with no card.\nExamples:  loop vgain 1000 77 5 1 arg=128 until=same max=50 dry     loop vgain 4096 1000 256 arg=192 rounds=4 max=10'),
    'clear':    ('clear', 'clear', 'delete all jobs (registered programs stay).'),
    'new':      ('new', 'new', 'start again: no jobs, no registered programs.'),
    'save':     ('save', 'save FILE.json', 'write the jobs as a job file (the same format scblocks.py reads). Checks everything first.'),
    'open':     ('open', 'open FILE.json', 'read a job file (checks it) and replace the current jobs.'),
    'many':     ('many', 'many N KIND seq START COUNT STEP [stride=K] [arg=N] [lw=N|auto] [crit]', 'add N jobs of one kind at once (a big design in one line): job i has COUNT words starting at START + i*K (K defaults to COUNT, so the data does not repeat). Checked once for all N.\nExample: many 500 vsum seq 1 40 1'),
    'waves':    ('waves', 'waves', 'show how the whole design would be run in waves on the build the settings describe (blocks, imem, dsh, far-words, slices, lw), without touching the card. A design that fits in one run is one wave. `run` does this by itself when the design does not fit far RAM in one run, or when a job reads the answers of earlier jobs.'),
    'batch':    ('batch', 'batch FILE [continue]', 'run a file of shell commands in one go: design the jobs (make, add, open), choose the build (use, load), set options and run, as many times as you like. One command per line or separated by ;, # starts a comment. Stops at the first error unless you add continue; at the end it lists every run (jobs correct, slowest block, lw). A batch file may call another batch (up to 4 deep).'),
    'programs': ('programs', 'programs', 'the kinds you can use: built in, library, yours.'),
    'register': ('register', 'register NAME FILE.s [expect=module:function|iss] [out=N|same] [traps]', 'make your own program a kind (see PROGRAMS.md). It is checked at once: assembles, fits, runs on the interpreter, agrees with your Python answer.\nWith the word traps the program is MEANT to trap (a test of the card\'s traps, for example programs/vdevnar.s): it is only checked to assemble and fit, and its expected answer is zeros, so a run that traps shows `status 0 n_out 0`.'),
    'make':     ('make', 'make NAME STEP... [then ENDING]', 'build a NEW job kind from a recipe, no program to write. Steps: add sub xor and or shl shr sra rol ror min max gt lt eq ne mul (each with a number or arg) and not diff prefix. Start (optional): pair OP, so the data is two halves a and b and each step starts from a[i] OP b[i]. Ending (optional): then sum|xor|or|and|min|max.\nExamples:  make bump add 5 xor arg shl 1 then sum     make flip not     make top16 shr 16 then max\nIt writes the program and the right answer, checks both on the interpreter, and keeps the kind (programs/made/) for later sessions. A made kind is never changed: use a new name.'),
    'code':     ('code', 'code KIND', 'show the program (assembly) of a made, library or registered kind.'),
    'settings': ('settings', 'settings', 'the settings and their values.'),
    'set':      ('set', 'set NAME VALUE', 'change a setting: blocks, lw (0..5 | auto | none), order, profile, estimate on|off, fused-split on|off, margin, slices, unit-lw, port, out.\nExample: set lw auto   set profile example_2x8_nu3_v2   set estimate on'),
    'plan':     ('plan', 'plan', 'what the host would do with these jobs and settings: batches, widths, submit order. No card needed.'),
    'import':   ('import', 'import RECIPE SOURCE [preview] [save FILE] [run]', 'read a data file or a folder through an import RECIPE (a saved recipe, or its name in recipes/; import_engine_v1.py).\nA recipe whose output is commands gives a listing: `save FILE.score` writes it as a batch file and `run` runs it as one. Mixtures and tables are summarised; `save FILE.npz` keeps them.\nTHE OTHER FORM applies a BATCH FILE to one series of numbers:  import BATCH.score DATAFILE (column C | row R | bytes) [headings yes|no] [dry]\nEvery {data} in the batch is replaced by the numbers of the series ({n}: how many, {name}: its name); `bytes` takes the file\'s bytes as 32-bit words; `dry` shows the lines and runs nothing.\nExamples:  import pxrd_4_21_v1 pxrd preview     import sums.score readings.csv column 2     import sums.score notes.txt bytes dry'),
    'run':      ('run', 'run', 'run the jobs on the card; a design too big for one run, or a pipeline (a job with from=J / argfrom=J reads the answers of job J), runs in waves by itself (needs the link; start the shell with `nix shell nixpkgs#openocd --command python3 score_shell_v49.py`), then compare with the right answers.'),
    'usage':    ('usage', 'usage [BLOCKS]', 'read from the card which slices the last run held: for each block, the clocks every slice was marked busy since the block was reset (a run resets it) and the dispatcher\'s own status. A fused task holds 2**lw aligned slices, so after a fused run the size of the group shows as that many slices with a count and the rest at 0. Run it right after the run you want to look at; it only reads.'),
    'trap':     ('trap', 'trap [BLOCKS [JOBS]]', 'read the trap cause of the jobs from the card (run it right after the run): one line per job that trapped (jobs are numbered inside each block, from 0), with the cause number, what it means and the address. Causes: 1 code region, 2 private data limit or bad device access, 3 shared window, 4 shared access with no window, 5 other core trap, 6 misaligned halfword (lh, lhu, sh), 7 byte or halfword load of the device window. The cause is kept until the job number is used again or the block is reset. Needs the link.'),
    'check':    ('check', 'check RESULT.json', 'compare a result file from the card with the right answers (run does this by itself).'),
    'profile':  ('profile', 'profile [NAME]', 'list the card profiles, or show one with its length model.'),
    'store':    ('store', 'store [FOLDER]', 'the folder where your generated Verilog, manifests, bitstreams and timing reports live (kept between sessions). Without a folder: show it. The k7 folder of this checkout is always searched too.'),
    'builds':   ('builds', 'builds [all]', 'the builds known for the card of the CURRENT TARGET (the Kintex card when no target is registered): size, lanes, code words, LUTs (measured, or ~predicted), setup slack, whether it fits that card (recommended = within the 80 % working target, tight = over it, no = does not fit), whether the bitstream is in the store, and what the card showed.  `builds all` lists the builds of every kind of card, each against its own card.'),
    'pick':     ('pick', 'pick BLOCKS SLICES LANES [UNITS [IMEM [LEVEL]]] [dsh=WORDS] [jk=BYTES] | pick largest SLICES LANES [...] [dsh=WORDS]', 'the Kintex build picker: what a design of that size would take (LUTs, marked measured / scaled / unknown), whether it fits the 80 % working target, which files it uses, and the exact commands that make and build it (nothing is built or loaded).  `pick largest` gives the most blocks that fit.  `dsh=WORDS` is the shared RAM per block (a power of two from 32 to 8192; default 256): it sets how big the window of one job can be, adds a block RAM line, and the build is named with a d<WORDS> suffix (ht4s8u32n2i1024d4096).  LEVEL 0 to 6 says which extras the build has (multiply unit, byte loads and stores, misalignment traps, fusion wider than the block; 6 = ht; default 5).'),
    'build':    ('build', 'build BLOCKS SLICES LANES [UNITS [IMEM [LEVEL]]] [dsh=WORDS] [jk=BYTES] [name=YOURS] [note=TEXT] [go] | build NAME [go] | build status NAME | build collect NAME | build label BUILD YOURS | build names', 'make a Kintex build with Vivado: without `go` it makes the build files in a work folder under the store and checks them (nothing started, nothing in the repo); with `go` it starts Vivado in the background (about 20 to 30 minutes for a small build, one to two hours for a large one, measured; it keeps running if the shell is closed; refused if the design does not fit the 80 % target unless `force`); `name=YOURS` / `note=TEXT` (quote them if they hold spaces) are YOUR words for the build, kept in a row beside its bitstream with the date, the software and Vivado versions and the card part: the build keeps its shape name, and your name works in `use` and `load` too; `build label BUILD YOURS` gives an existing build your name; `build names` lists the rows; a rebuild of the same shape moves the old build to an archive folder, nothing is overwritten.  `status` says how far it is; `collect` also writes the test batches for the build into <store>/tests and prints the `batch` lines to run; `collect` copies the bitstream and reports into the store, adds the measured figures to builds_measured_v1.json and says whether it is safe to load.  It never loads a card.  Vivado is found on the path, or by VIVADO_SETTINGS.'),
    'target':   ('target', 'target', 'the boards known (Kintex card, Tang Nano 20K) with their size and working target; says which have S-Core builds measured.'),
    'fit':      ('fit', 'fit BLOCKS SLICES ULW UNITS [IMEM]', 'what a design size would cost and which boards it fits (no build needed). ULW = log2 of the lanes of a fusion unit (0 = none, 4 = 16 lanes, 5 = 32 lanes).\nExample: fit 8 32 5 1 1024'),
    'card':     ('card', 'card [ID | scan [all] | add ID TYPE [serial=S|usb=POS|port=DEV] | remove ID | stamp BUILD]', 'read the card: what it reports (blocks counted, slices, code words) and the label the shell wrote there after a load; says whether it is the chosen build. With several cards on the machine: `card` first lists the registered targets (* = current, found or MISSING on USB), `card scan` shows what is plugged in and prints a ready `card add` line for each new adapter (`card scan all` lists every USB device, to read off an id this project does not know), `card add ID TYPE serial=S` registers a card (kept in ~/.score_shell.json; with no options it takes the one unregistered adapter of that type), `card ID` makes it the current target (its own adapter, OpenOCD port and card state; the prompt shows it), `card remove ID` forgets it. `card stamp BUILD` writes the label for a build loaded by hand, after checking that the board matches it. With no targets registered everything works as before.'),
    'use':      ('use', 'use BUILD', 'choose a build: sets blocks, slices, unit-lw and imem to the build\'s own, and shows its timing.'),
    'load':     ('load', 'load BUILD [confirm]', 'load the build\'s bitstream into the card SRAM (never the flash), then run the first-read test and check the board against the build. Refuses a build whose timing failed; a build whose timing is unknown needs the word confirm. Needs the shell started inside `nix shell nixpkgs#openocd`.'),
    'help':     ('help', 'help [COMMAND]', 'this list, or the help for one command.'),
    'pause':    ('pause', 'pause SECONDS', 'wait (0 to 60 seconds): for a batch file, between runs, when the USB link needs a moment.'),
    'version':  ('version', 'version', 'show which version of the shell this is.'),
    'release':  ('release', 'release', 'close the OpenOCD links that earlier runs of this shell left open (`load` does it by itself first, so no `pkill openocd` is needed before a load).'),
    'quit':     ('quit', 'quit', 'leave (warns once if the jobs are not saved).'),
}
GROUPS = [('Jobs', ['add', 'many', 'addbig', 'list', 'show', 'remove', 'dup', 'clear', 'new', 'save', 'open', 'loop']),
          ('Programs', ['programs', 'make', 'code', 'register']),
          ('Settings', ['settings', 'set']),
          ('Builds and card', ['store', 'builds', 'target', 'fit', 'pick', 'build', 'use', 'load', 'release', 'card']),
          ('Run', ['plan', 'waves', 'run', 'trap', 'usage', 'batch', 'check', 'profile', 'pause']),
          ('Import', ['import']),
          ('Other', ['help', 'version', 'quit'])]

# ---------------------------------------------------------------- completion and live colouring
def build_words(sh):
    """what Tab offers for a build: the shape names and the user's own names (#1660; a name with spaces is offered in quotes, so hyphens complete more easily)"""
    try: own = [r.get('user_name') for b, r in NM.rows(sh.cfg.get('store')) if r.get('user_name')]
    except Exception: own = []
    return [b['name'] for b in ST.find_builds(sh.cfg.get('store'))] + [shlex.quote(n) for n in own]

def completions(sh, line):
    """the words that could come next after `line` (used by Tab and by the live prompt)"""
    try: parts = shlex.split(line)
    except ValueError: return []
    ended = line.endswith(' ') or not line
    if not parts or (len(parts) == 1 and not ended): return sorted(sh.cmds)
    cmd = parts[0].lower(); cur = '' if ended else parts[-1]; nparts = len(parts) - (0 if ended else 1)
    if cmd in ('add', 'addbig') and nparts == 1: return sorted(set(BUILTIN_KINDS + tuple(LIBRARY) + tuple(made_names()) + tuple(k for k in sh.programs if k not in LIBRARY)))
    if cmd == 'many' and nparts == 2: return list(BUILTIN_KINDS) + list(LIBRARY)
    if cmd == 'many' and nparts == 3: return ['seq']
    if cmd == 'loop': return ['seq', 'arg=', 'lw=', 'rounds=', 'until=same', 'max=', 'keep=all', 'keep=last', 'quick', 'dry']
    if cmd == 'add': return ['seq', 'arg=', 'lw=', 'lw=auto', 'crit', 'out=', 'from=', 'argfrom=']
    if cmd == 'addbig': return ['seq', 'arg=', 'chunk=', 'lw=', 'lw=auto', 'crit', 'combine=']
    if cmd == 'make' and nparts >= 2:
        import jobmaker_v3 as J
        return list(J.STEP1) + list(J.STEP0) + ['pair', 'then', 'arg'] if parts[-1 if ended else -2] != 'then' else list(J.REDUCE)
    if cmd == 'code' and nparts == 1: return sorted(set(tuple(LIBRARY) + tuple(made_names()) + tuple(sh.programs)))
    if cmd == 'set' and nparts == 1: return sorted(SETTINGS)
    if cmd == 'set' and nparts == 2:
        k = parts[1]
        return {'lw': ['auto', 'none', '0', '1', '2', '3', '4', '5'], 'order': ['auto', 'kind', 'width'], 'estimate': ['on', 'off'], 'fused-split': ['on', 'off'], 'profile': ['none'] + profile_names()}.get(k, [])
    if cmd == 'profile' and nparts == 1: return profile_names()
    if cmd in ('use', 'load') and nparts == 1: return build_words(sh)
    if cmd == 'load' and nparts == 2: return ['confirm']
    if cmd == 'card' and nparts == 1: return ['stamp', 'scan', 'add', 'remove'] + sorted(sh.cfg.get('targets') or {})
    if cmd == 'card' and nparts == 2 and parts[0] == 'scan': return ['all']
    if cmd == 'card' and nparts == 2 and parts[0] == 'remove': return sorted(sh.cfg.get('targets') or {})
    if cmd == 'card' and nparts == 2 and parts[0] == 'stamp': return build_words(sh)
    if cmd == 'build' and nparts == 2 and parts[1] in ('status', 'collect', 'label'): return [b['name'] for b in ST.find_builds(sh.cfg.get('store'))]
    if cmd == 'build' and nparts == 1: return ['status', 'collect', 'label', 'names']
    if cmd == 'store' and nparts == 1: return sorted(glob.glob(cur + '*'))
    if cmd == 'help' and nparts == 1: return sorted(sh.cmds)
    if cmd == 'batch' and nparts == 2: return ['continue']
    if cmd == 'import' and nparts == 1: return sorted(glob.glob(cur + '*'))
    if cmd == 'import' and nparts == 2: return sorted(glob.glob(cur + '*'))
    if cmd == 'import' and nparts >= 3: return ['preview', 'save', 'run', 'column', 'row', 'bytes', 'headings', 'dry']
    if cmd in ('save', 'open', 'check', 'register', 'batch') and (nparts == 1 or (cmd == 'register' and nparts == 2)):
        return sorted(glob.glob(cur + '*'))
    if cmd == 'register' and nparts > 2: return ['expect=', 'expect=iss', 'out=', 'out=same']
    return []

def profile_names():
    try:
        import sc_calibrate_v1 as K
        return sorted(os.path.basename(f)[:-5] for f in glob.glob(os.path.join(K.PROFILE_DIR, '*.json')))
    except Exception: return []

def tokenize(sh, line):
    """[(style, text)] for colouring a line as it is typed: styles command, badcommand, kind, number, option, text, ws"""
    out = []; first = True; i = 0; kindpos = False
    import re
    for m in re.finditer(r'(\s+)|(\S+)', line):
        ws, w = m.group(1), m.group(2)
        if ws: out.append(('ws', ws)); continue
        if first:
            out.append(('command' if w.lower() in sh.cmds else 'badcommand', w)); first = False; kindpos = (w.lower() in ('add', 'addbig')); continue
        if kindpos:
            known = w in BUILTIN_KINDS or w in LIBRARY or w in sh.programs or w in made_names()
            out.append(('kind' if known else 'badcommand', w)); kindpos = False; continue
        if re.fullmatch(r'-?(0x[0-9a-fA-F]+|\d+)', w): out.append(('number', w))
        elif '=' in w or w in ('seq', 'crit'): out.append(('option', w))
        else: out.append(('text', w))
    return out

ANSI = {'command': '32', 'badcommand': '31', 'kind': '36', 'number': '33', 'option': '35', 'text': '0', 'ws': '0'}
def render(sh, line):
    """the line as typed, coloured with ANSI codes (what live colouring shows)"""
    return ''.join(('\033[%sm%s\033[0m' % (ANSI[s], t)) if s != 'ws' else t for s, t in tokenize(sh, line))

def read_loop(sh):
    hist = os.path.expanduser('~/.score_shell_history')
    try:
        if os.environ.get('SCORE_SHELL_NO_PT'): raise ImportError('prompt_toolkit switched off')
        from prompt_toolkit import PromptSession
        from prompt_toolkit.completion import Completer, Completion
        from prompt_toolkit.lexers import Lexer
        from prompt_toolkit.history import FileHistory
        from prompt_toolkit.formatted_text import ANSI as PTANSI, FormattedText
        class L(Lexer):
            def lex_document(self, document):
                def get(n):
                    line = document.lines[n]
                    return [({'command': 'ansigreen', 'badcommand': 'ansired', 'kind': 'ansicyan', 'number': 'ansiyellow', 'option': 'ansimagenta'}.get(s, ''), t) for s, t in tokenize(sh, line)]
                return get
        class Cp(Completer):
            def get_completions(self, document, complete_event):
                text = document.text_before_cursor; word = '' if text.endswith(' ') or not text else text.split()[-1]
                for c in completions(sh, text):
                    if c.startswith(word): yield Completion(c, start_position=-len(word))
        ses = PromptSession(lexer=L(), completer=Cp(), history=FileHistory(hist), complete_while_typing=True)
        def ask(): return ses.prompt(FormattedText([('ansigreen bold', sh.prompt_text())]))
        mode = 'live colours (prompt_toolkit)'
    except Exception:
        try:
            import readline
            def comp(text, state):
                opts = [c for c in completions(sh, readline.get_line_buffer()[:readline.get_endidx()]) if c.startswith(text)]
                return opts[state] if state < len(opts) else None
            readline.set_completer(comp); readline.set_completer_delims(' \t\n;'); readline.parse_and_bind('bind ^I rl_complete' if 'libedit' in (readline.__doc__ or '') else 'tab: complete')
            try: readline.read_history_file(hist)
            except OSError: pass
            import atexit; atexit.register(lambda: readline.write_history_file(hist))
        except Exception: pass
        def ask(): return input((('\001\033[1;32m\002' + sh.prompt_text() + '\001\033[0m\002') if C_ON else sh.prompt_text()))
        mode = 'Tab completion (install prompt_toolkit for live colours)'
    sh.say(dim('S-Core shell %s, %s. Type help.' % (VERSION, mode)))
    while not sh.quit:
        try: line = ask()
        except EOFError: break
        except KeyboardInterrupt: sh.say(); continue
        sh.execute_line = line
        sh.run_lines(line)

def help_markdown():
    """SHELL_v49.md, generated from the command table so the help file and the shell cannot disagree"""
    sh = Shell(out=io.StringIO()); L = ['# The S-Core shell (`score_shell_v49.py`): commands', '',
        'Start: `python3 score_shell_v49.py` (plan and check need no card), or with the card: `nix shell nixpkgs#openocd --command python3 score_shell_v49.py`.',
        'Type `help` inside for this list, `help COMMAND` for one command. Tab completes commands, kinds, settings and file names. With the optional package',
        '`prompt_toolkit` the line is coloured as you type (known command green, unknown red, kinds cyan, numbers yellow, options magenta). `NO_COLOR=1` or `--plain` turns colour off.',
        'Several commands on one line are separated by `;`. A line starting with `#` is a comment. Files of commands: `python3 score_shell_v39.py -f FILE.score`.', '',
        '*This file is generated: `python3 score_shell_v39.py --write-help`. A test checks it matches the shell.*', '']
    for group, names in GROUPS:
        L += ['## ' + group, '']
        for n in names:
            _, usage, text = sh.cmds[n]; L += ['### `%s`' % usage, '', text, '']
    L += ['## Settings', '', '| name | default | meaning |', '|---|---|---|'] + ['| `%s` | %s | %s |' % (k, '`%s`' % (d,) if d is not None else '`none`', h) for k, (d, h) in SETTINGS.items()] + ['']
    L += ['## A first session', '', '```', 'add vsum 1 2 3 4', 'add vmax seq 5 80 3', 'show', 'save first.json', 'set blocks 1', 'plan', 'run          # with the card', '```', '']
    return '\n'.join(L)

def main(argv=None):
    global C_ON
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('-f', metavar='FILE', help='run a batch file of commands (stops at the first error, exit code 1)'); ap.add_argument('-c', metavar='CMDS', help='run these commands (separated by ;)')
    ap.add_argument('-k', '--keep-going', action='store_true', help='with -f / -c / piped input: go on after an error')
    ap.add_argument('--version', action='version', version='S-Core shell ' + VERSION)
    ap.add_argument('-q', action='store_true', help='leave after -f / -c'); ap.add_argument('--plain', action='store_true', help='no colours')
    ap.add_argument('--write-help', action='store_true', help='write SHELL_v49.md from the command table')
    a = ap.parse_args(argv)
    if a.write_help: open(os.path.join(HERE, 'SHELL_v49.md'), 'w').write(help_markdown()); print('SHELL_v49.md written'); return 0
    C_ON = sys.stdout.isatty() and not a.plain and not os.environ.get('NO_COLOR')
    sh = Shell()
    ok = True
    if a.f: ok = sh.run_script(open(a.f).read(), stop=not a.keep_going, label=os.path.basename(a.f)) and ok
    if a.c and (ok or a.keep_going): ok = sh.run_script(a.c, stop=not a.keep_going, label='-c') and ok
    if (a.f or a.c) and a.q: return 0 if ok else 1
    if not sys.stdin.isatty() and not (a.f or a.c): return 0 if sh.run_script(sys.stdin.read(), stop=not a.keep_going, label='input') else 1
    read_loop(sh); return 0

if __name__ == '__main__':
    sys.exit(main())
