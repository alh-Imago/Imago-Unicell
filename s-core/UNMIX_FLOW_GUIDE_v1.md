# The unmixing flow: how it was built, every command and flag, and how to reuse it (v1, 7 Dec 2026)

Written for Alan and for anyone who gets an S-Core card and wants to run a big job on it, or build their own. It follows what was built and run in ledger #1871 to #1885. It is a guide, not a design: where a number is measured it says so and gives the ledger entry; where it is an estimate it says that.

**Labels.** *Measured* = seen on the card or in a tool log (ledger number given). *Read* = read from the code or a file. *Estimate* = worked out, not run. If this guide and the code disagree, the code is right: fix the guide and log it.

---

## 1. What this is, and what it shows

A test of the idea in D. Mirauta's PhD thesis (Liverpool, Feb 2025, "Variation Robust Unmixing"): split a mixed signal into known pure signals by finding the mixing proportions that make a transport distance smallest. Here only the **known-basis separation** step is done: given 3 known patterns and M mixtures, find each mixture's three proportions. There is no averaging step and no blind inference (the thesis's other half).

What the card run **shows**: a real, non-trivial job (800 mixtures of 64 points, the size the thesis used) runs correctly on the S-Core from the JTAG link, with the answers equal to a plain-Python reference, by cutting the work into small units whose state is kept in far RAM and carried on by the card itself.

What it does **not** show: a speed advantage. One separation pass of 800 mixtures takes 41 s on the card (54.9 s wall); his GPU does the same pass in about 0.1 to 0.15 s and his CPU in about 5 to 6 s (read off his Fig 6.4 by eye, #1885). His "hours" are his whole blind experiment, not one pass; "seconds against hours" is not a like-for-like comparison.

## 2. What you need

- The Kintex-7 card, powered, JTAG cable; a **build of the `hm` to `ht` line** loaded. The newest flow (v7) needs the multiply unit, so the build name must start with `hm`, `hq`, `hp`, `hr`, `hs` or `ht`. The runs here used `ht4s8u32n2i1024d8192j128`. Flows v1 to v6 do not need the unit (they multiply by shift-and-add).
- Board version 11 or higher (the batch-sequencer design); the program reads it and refuses an older one.
- Python 3 with `numpy` and `scipy` (the reference uses scipy), and `nix` for the card link (`nix shell nixpkgs#openocd --command ...`).
- To run the tests: `iverilog` and `yosys` on the PATH, and `pytest` and `llvmlite` for the repository suite. Check before trusting a test run: `which iverilog yosys && python3 -c "import pytest, llvmlite"` (without `iverilog` some suites print SKIP and exit 0, which looks like a pass, #965).
- Run everything from the `s-core` folder of your checkout (for example `~/Imago-Unicell-score/s-core`).

### Reading the build name used here: `ht4s8u32n2i1024d8192j128`
`ht` line/level 6 (includes the multiply unit and fusion wider than the block) | `4` blocks | `s8` 8 slices a block | `u32` fusion unit of 32 lanes | `n2` 2 units a block | `i1024` code words a block | `d8192` shared RAM words a block (the default is 256; the suffix appears when it is not) | `j128` JTAG scan window payload bytes (default 32; the suffix appears when it is not). Read from `k7/make_mb_v21.py`; the manual's 4.1 explains the first five fields.

## 3. Quick start

Always start small, then grow. From `s-core`:

```
nix shell nixpkgs#openocd --command python3 unmix_flow_v7.py --build ht4s8u32n2i1024d8192j128 --M 32 --blocks 4
nix shell nixpkgs#openocd --command python3 unmix_flow_v7.py --build ht4s8u32n2i1024d8192j128 --M 256 --blocks 4 --data-base auto
nix shell nixpkgs#openocd --command python3 unmix_flow_v7.py --build ht4s8u32n2i1024d8192j128 --M 800 --blocks 4 --data-base auto
```

The last line of a good run is `RESULT: PASS: every mixture finished and equal to the Python answer`. The exit code is 0 on PASS, 1 if a mixture is wrong, unfinished or not reported, 2 if the run could not be planned or started (the reason is printed).

**Offline first (no card).** Everything has a stand-in board; the same driver can be pointed at it by the tests. To check a change without the card: `python3 test_unmix_flow_v7.py` (about 2 minutes) and `python3 test_unmix_pat_v4.py` (a few seconds).

### 3.1 Reading the output

```
unmixing test, build ..., board version 12: 800 mixtures, 3 patterns of 64 points, variation medium, units of 32 sweeps, 3 rounds a script, at most 6 passes
the host's own Python answer for the check: 4.19 s (not part of any run)
blocks 4: far RAM: scripts from 0x0100 to 0x42f4, data from 0x4300 to 0xdc5a (of 0x10000);  3 groups of 267 mixtures (...), the same scripts for every group
  group 1 of 3: load 4.83 + run 13.58 (card 13.26 s) + readback 0.36, 1 pass, 56142 words out (439 KB)
blocks 4: wall 54.92 s = load 12.44 + run 41.49 (card 40.51 s, 50 MHz assumed, 3 passes) + readback 0.99;  link: 133038 words out (1039 KB), 12816 words in (50 KB);  abundance error 1.84 points;  every mixture finished and equal to the Python answer
```

| field | meaning |
|---|---|
| `host's own Python answer` | the check's reference, computed outside the timing; not part of any run |
| `far RAM: scripts from .. to .., data from .. to ..` | where the planner put the scripts and the data in the card's 65,536-word far RAM |
| `N groups of G` | the set was too big for one run, so it was cut into equal groups; the last group is filled with copies of the last mixture |
| `load` | everything the host writes to the card (reset, scripts, mixtures, start states, sentinels) |
| `run` | the card working, as the host sees it (polling included) |
| `card` | the card's own clock count of the slowest block, divided by 50 MHz (so it assumes 50 MHz) |
| `readback` | reading the saved states and statuses back |
| `wall` | load + run + readback (true: the host's check is not inside it, since v5) |
| `words out / in` | 32-bit words sent to / read from the card (8 bytes a word out, 4 in) |
| `abundance error` | the mean absolute error of the three proportions against the truth, in percentage points, over the mixtures of this one dataset (it measures the method, not the card) |

## 4. Every flag

All seven flows take the same options; the defaults differ and are listed. `--build` is the only required one.

| flag | meaning | default (v1 to v5 / v6 / v7) |
|---|---|---|
| `--build NAME` | the build that is loaded; read for the number of blocks, the shared RAM and the link window; v7 refuses a name that does not start `hm hq hp hr hs ht` | required |
| `--M N` | mixtures to unmix | 32 |
| `--blocks LIST` | blocks to use, as a list; one run per entry (`1,2,4` runs 1 block, then 2, then 4); each must not exceed the build's blocks | `1,2,4` |
| `--preset low|medium|high` | how much each mixture's basis is varied from the known one (the thesis's table 7.1: shift 0.015, 0.025, 0.035 and width factor 0.15, 0.3, 0.5) | `medium` |
| `--cap N` | sweeps (cost evaluations) a unit may run, 1 to 255; the planner refuses a unit that would take over 80% of the longest WAIT | 24 / 16 / 32 |
| `--rounds N` | units a script runs one after another before the host has to run it again | 3 / 6 / 3 |
| `--passes N` | most times the host runs the same scripts again to finish unfinished mixtures (the states stay in far RAM) | 6 |
| `--seed N` | seed of the random dataset; the same seed gives the same data and the same answers | 20261207 |
| `--data-base ADDR|auto` | where the data area starts in far RAM; `0x4000` leaves the scripts room from `0x0100`; `auto` puts it just above the scripts, which lets the most mixtures into one run. (v3 and later) | `0x4000` |
| `--group-size N` | mixtures per run; `0` = as many as one run holds (found by the planner). The set is cut into equal groups of this size or smaller. (v4 and later) | `0` |
| `--rewrite-scripts` | write the scripts in every pass and the fixed part for every group, as v3 did; use it if scripts turn out not to survive a block reset (they do, #1880). (v4 and later) | off |
| `--text FILE` | write the table of results (blocks, wall, load, run, card, readback, passes) to a file | none |

Two figures to know when choosing `--cap`: the sequencer's WAIT is a 16-bit count of 1,024-clock ticks, at most 1.34 s at 50 MHz (error 6 if it runs out, found in #1869); the planner allows 0.8 of that, using 135 clocks an interpreter step (about 155 measured for the multiply-unit program, #1883) and the program's steps a sweep.

## 5. The seven flows, and which to use

Proven files are never edited; each version is a clone with a higher number.

| flow | program | added | use it |
|---|---|---|---|
| `unmix_flow_v1.py` (#1873) | `programs/unmix_pat_v2.s`, 16 points | the first card flow: one script a batch, units with state in far RAM | no; kept |
| `unmix_flow_v2.py` (#1874) | same | the load time now includes the reset and script write of every pass | no; kept |
| `unmix_flow_v3.py` (#1877) | same | `--data-base ADDR|auto`; the real limit of one run (about 589 mixtures at 16 points) | no; kept |
| `unmix_flow_v4.py` (#1879) | same | later passes do not rewrite the scripts; `--group-size`, `--rewrite-scripts`, groups for sets bigger than one run | no; kept |
| `unmix_flow_v5.py` (#1880) | same | the host's own check is no longer inside the timed wall | the 16-point flow of record |
| `unmix_flow_v6.py` (#1881) | `programs/unmix_pat_v3.s`, 64 points, shift-and-add | 64-point signatures; positions 0..127, weight total 2,048; 8 jobs a batch; units of 16 sweeps | 64 points on a build without the multiply unit |
| `unmix_flow_v7.py` (#1882) | `programs/unmix_pat_v4.s`, 64 points, multiply unit | every product by the hardware multiply unit; units of 32 sweeps, 3 rounds | **the current flow, on an `hm`..`ht` build** |

The reference and the data recipe are in `unmix_ref_v1.py` (section 8). The Python answers of the programs are `programs/examples_v12.py` (16 points) and `programs/examples_v13.py` (64 points; v3 and v4 programs share it).

## 6. How it works

### 6.1 The method, in plain words
Each spectrum is cut into points (position, weight). The cost of a guess of the three proportions (counts that add up to 128) is the squared transport distance between the proportion-weighted pile of the three known patterns and the mixture, worked out by one merge sweep over the sorted points. The search starts at one third each and tries moving a step of counts from one pattern to another (six moves); a better move is kept at once; when no move helps, the step is halved (32, 16, 8, 4, 2, 1); at step 0 the mixture is finished. About 54 cost evaluations a mixture on average (up to about 66 seen; sweeps are counted per evaluation).

### 6.2 The integers (the card has no floating point)
| quantity | v1 to v5 (16 points) | v6, v7 (64 points) |
|---|---|---|
| position | 0..255 | 0..127 |
| weight total of each pattern | 512 | 2,048 |
| count total (`ASTEP`) | 128 | 128 |
| cost bound (must stay below 2^32 = 4.29e9) | 128 x 512 x 255^2 = 4.26e9 | 128 x 2,048 x 127^2 = 4.23e9 |

Why 2,048 at 64 points: with a total of 512 a 64-point weight averages 8 and rounding it ruins the answer (4.5 points of error against 2.5, offline, #1881). Float would be at most 0.1 to 0.45 points better at 64 points (offline comparison, #1882): the remaining error is the basis variation, not the number format.

### 6.3 The unit and its 14-word state
One job is one **unit**: at most `cap` cost evaluations, then it writes its whole state into its output and ends. The state is 14 words: 3 counts, best cost (0xFFFFFFFF = not evaluated yet), sweeps so far, step (0 = finished), 3 trial counts, improved flag, i, j (next move), the unit's sweep limit, the move to skip (the exact undo of the last accepted move, cleared when the step halves). The first unit is the same as the later ones; the host writes a fresh start state. A finished state costs about 114 steps (116 measured), so rounds after a mixture finishes are almost free.

### 6.4 The script, the rounds, the passes, the groups
- A **script** (one per batch of up to 8 jobs at 64 points, 16 at 16 points) loads the header, the pattern image and each mixture by copy from far RAM, then **ROUNDS** times: load every state from far RAM, SUBMIT every job, WAIT, SAVE every state back; last it saves the statuses.
- A **pass** is one run of all the scripts. If some mixtures are not finished, the host runs the same scripts again (`--passes`); the card carries on from the saved states. The scripts survive a block reset and are not rewritten (#1880).
- A **group** is one run's worth of mixtures when the set is too big for far RAM (`--group-size`, or by the planner). One plan and one set of scripts serve every group; a later group writes only its mixtures, start states and sentinels (#1880).
- **Far RAM layout** (words): scripts from `0x0100`; from `data_base`: header (8), pattern image (144 at 16 points, 576 at 64), mixtures (32, or 128 each), states (14 each), statuses (2 each), then the code images. One run holds at most about 589 mixtures at 16 points (3 rounds) and 310 at 64 points (v7, 3 rounds, 4 blocks).
- **Window per job**: header 8 + pattern + mixture + state 14 + output at least 270 words (the table of squares is built in the output). 468 words at 16 points, 996 at 64 (so 16 and 8 jobs fit in the 8,192-word shared RAM).

### 6.5 The safeguards (why a PASS can be trusted)
- **Sentinels:** each job's status words are set to `0xDEAD0000` before a pass; a job that did not report leaves them, and the driver refuses it. Statuses are saved last, so a fresh status means the states before it were saved too.
- **Kept-memory test:** far RAM and shared RAM keep their contents between runs, so a stand-in test runs a second dataset with the copies disabled and requires the driver to reject it.
- **Control test:** the stand-in must be able to fail: units run on a model 5 times slower must time out.
- **Equality:** every finished mixture is compared word for word (counts, best cost, sweeps) with the Python one-go answer, not only with the truth.

### 6.6 The multiply unit (v4 program, v7 flow)
The `ht` builds contain the memory-mapped multiply unit (read from `make_mb_v21.py` and `make_manifest_v7.py`: the levels are cumulative). To multiply, store operand A at byte `0x20000`, operand B at `0x20004`, then load the product from `0x20008` (the low 32 bits; the high half is at `0x2000C` on level 2 and above). The program's `mul` helper is exactly that. On a build without the unit the access traps (cause 2). The Kintex DSP48E1 is a 25 x 18 multiplier with a 48-bit output; the unit builds a 32 x 32 low-word product from 3 of them per block (4 with the high half). Every product here fits in 32 bits (`m` up to 2^18 times `d^2` up to 2^14). Measured on the card (#1883): 2.3 times faster than shift-and-add where the interpreter count fell 2.73 times.

## 7. What was measured (card, `ht4s8u32n2i1024d8192j128`, medium variation, seed 20261207)

| flow | M | blocks | groups | wall | card | note |
|---|---|---|---|---|---|---|
| v2 (16 pts) | 32 | 1 / 2 / 4 | 1 | 4.14 / 2.68 / 2.37 s | 3.28 / 1.62 / 0.92 s | #1875 |
| v2 | 128 | 4 | 1 | 5.57 s | 3.32 s | #1876 |
| v2 | 256 | 4 | 1 | 9.68 s | 6.65 s | #1876, #1878 |
| v4 (16 pts) | 512 | 4 | 1 | 21.17 s | 13.14 s | 2 passes, #1880 |
| v4 | 1,000 | 4 | 2 | 40.01 s | 26.13 s | #1880 |
| v6 (64 pts) | 32 | 4 | 1 | 5.55 s | 3.86 s | #1882 |
| v7 (64 pts, unit) | 32 | 4 | 1 | 3.28 s | 1.68 s | #1883 |
| v7 | 256 | 4 | 1 | 17.02 s | 12.20 s | #1884 |
| v7 | 800 | 4 | 3 | 54.92 s | 40.51 s | #1884; abundance error 1.84 points |

Every mixture of every run finished and equalled the Python answer. Where time goes at 800 mixtures: card 74%, load 23%, readback 2%. Link rates seen: about 83 to 111 KB/s out, about 43 KB/s in.

## 8. The reference and the data

`unmix_ref_v1.py` is offline Python (no card): the thesis's data recipe (random Gaussian-mixture patterns, varied mixtures), the cost, a Nelder-Mead and a grid and an integer search, and a least-squares baseline.

```
python3 unmix_ref_v1.py --M 32 --nd 64 --preset medium --sets 10
```

| flag | meaning | default |
|---|---|---|
| `--K N` | number of known patterns | 3 |
| `--M N` | mixtures a dataset | 32 |
| `--nd N` | points a signature | 16 |
| `--ngrid N` | cells of the grid the densities live on | 256 |
| `--peaks N` | Gaussian peaks a pattern | 4 |
| `--preset low|medium|high` | variation of the basis | `medium` |
| `--sets N` | random datasets to average | 10 |
| `--seed N` | first seed | 1 |

It prints the mean absolute error of the proportions (percentage points) for each method. Its integer settings (`ProblemInt.POS_MAX`, `ProblemInt.WTOT`) are set by the flows to 255/512 (16 points) or 127/2,048 (64 points); the plain `main` leaves the class defaults (4,095 and 4,096).

## 9. The tests, and what each one covers

| file | what | run |
|---|---|---|
| `test_unmix_pat_v2.py` | 16-point program on the interpreter: units of 24 sweeps equal the Python unit and the one-go answer; finished state about 114 steps; limits; refusals | `python3 test_unmix_pat_v2.py` |
| `test_unmix_pat_v3.py` | 64-point shift-and-add program, same checks, units of 12 sweeps | `python3 test_unmix_pat_v3.py` |
| `test_unmix_pat_v4.py` | the multiply-unit program: same answers as v3, 2.73 times fewer steps, traps without the unit | `python3 test_unmix_pat_v4.py` |
| `test_unmix_flow_v1.py` to `_v7.py` | each flow on the stand-in board `sim_card_v3.JobTimeModel` (scripts and jobs on the interpreter, the WAIT limit modelled at 135 clocks a step): plan sizes and refusals, runs on 1, 2 and 4 blocks, continuation passes, the kept-memory and control failure cases, the data area, groups, the drivers' exit codes | `python3 test_unmix_flow_v7.py` (about 2 minutes) |
| `tests/test_status_files_v1.py` | `current/latest.md` must mention the newest ledger entry | `python3 tests/test_status_files_v1.py` |

The repository suite (`tests/vm`, over 2,000 tests, hours for a full run):
- `python3 tools/quick_check_v2.py --changed` runs only the tests that name a file you changed;
- `python3 tools/quick_check_v2.py` runs everything except the slow ones; add `--full` for everything (run it in the background);
- both refuse to run without `iverilog` and `yosys` and fail any suite that prints SKIP;
- refresh the slow-test list after a long run: `python3 -m pytest tests/vm -q -n 2 --log-durations=d.log`, then `python3 tools/update_slow_tests_v1.py d.log`.

## 10. Reusing this for another big job

The pattern: a job too big for one WAIT or for the shared RAM becomes many units whose small state lives in far RAM.

1. **Make the work resumable.** Decide what one unit does (at most `cap` steps of the real work) and what the whole state is. Keep the state small (here 14 words) and put it in the first words of the output; read it from the end of the input. The first unit must be the same as the later ones (a fresh start state, "not started" encoded in it).
2. **Write the program** (`programs/NAME.s`, the rules are in the manual, chapter 8). Two behaviours the registry needs: with fewer input words than a full job and `arg 0` return status 1 and 0 words (the registry's trial run); refuse a too-small output area with status 2. For products use the multiply unit's window (`lui t5,0x20; sw a5,0(t5); sw a6,4(t5); lw a0,8(t5)`) if the build has it.
3. **Write its Python answer** (`programs/examples_vNN.py`, a function `(inputs, arg, out_len) -> words`) written from the program's description, not by copying its logic from the assembly; register with `progs.register(KIND, path, expect='module:function', out=16, base_dir=..., imem=..., dsh=..., replace=True)`.
4. **Test on the interpreter** (`jobiss.reference`): a run cut into units must end where the run in one go ends; a finished state must cost almost nothing; refusals; limits. For the multiply unit, set `jobiss_v3.UNITS[0] = 3` and `jobiss.run_class = jobiss_v3.run_class` first.
5. **Copy the newest flow** (`unmix_flow_v7.py` to your own name and version) and change: `KIND`, the sizes (`NPAT`, `NMIX`, `NSTATE`), `make_problem`, `expected`, `check_result`, and the two timing constants `STEPS_PER_SWEEP` and `UNIT_FIXED` (measure them on the interpreter: steps of one unit).
6. **Size it.** The planner refuses a unit over 0.8 of the WAIT limit; the window must fit the shared RAM; far RAM holds scripts plus data (`capacity()` finds the most items one run takes).
7. **Stand-in test** with `sim_card_v3.JobTimeModel`, including the kept-memory and the slow-clock control cases, then the card: smallest size first, then grow.

### Mistakes made on the way (so they are not repeated)
- Estimates stated as results: "about 1,000 mixtures in one run" was wrong (the limit was about 589; corrected #1877).
- Timing faults: the load figure left out the per-pass reset and script write (#1874); the wall included the host's own check (#1880). Print the parts and check they add up to the wall.
- A first search with no limit reached 179 sweeps; a search that undoes its last move needs the skip rule cleared when the step halves, or the answers change (#1872).
- A worst case over the sequencer's WAIT (about 1.4 s) was only found by counting steps; add a cap and a table of squares first (#1872).
- A 64-point weight total of 512 was too coarse (#1881).

## 11. If something goes wrong

| you see | meaning | do |
|---|---|---|
| `this program needs a build with the multiply unit ... use unmix_flow_v6.py` | the build name does not start `hm hq hp hr hs ht` (v7 only) | load an `ht` build, or run v6 |
| `not the batch-sequencer design (board version N)` | board version below 11 | load an `hk` or later build |
| `this build has N blocks; --blocks asks for ...` | the list asks for more blocks than the build has | lower `--blocks` |
| `cannot plan: a unit of .. sweeps ... use --cap N or less` | the unit would take over 0.8 of the WAIT limit by the estimate | use the cap it names or fewer |
| `cannot plan: far RAM is full ...` | too many mixtures for one run | `--data-base auto` or `--group-size` |
| `cannot plan: ... use --data-base auto` | the scripts reach into the data area | `--data-base auto` or fewer mixtures, rounds or blocks |
| `ended with error 6: a WAIT timed out` | a unit was longer than the sequencer's WAIT | lower `--cap`; if the planner allowed it the clock model is too optimistic: log it |
| `N of M mixtures are not finished` | the passes ran out | raise `--passes` or `--rounds` |
| `N of M jobs did not report status 1 and 14 words` | the job did not finish, or its statuses were not saved | rerun; a trap may be the cause (shell: `trap`) |
| `finished mixtures differ from the Python answer` | an answer is wrong: treat it as a bug | keep the output; do not average it away |
| exit code 2 | could not plan or start | read the printed reason |

## 12. Not done

The thesis's averaging step and blind unmixing; a per-dataset comparison with his GPU beyond the by-eye reading of Fig 6.4; the low and high presets at 800 mixtures; several datasets; inlining the multiply and dropping the table of squares (fewer steps); why the load runs at about 83 KB/s on the longer runs; chapter 3 of the thesis (read only in part); the v5 re-run on the card (v7 carries its timing fix).

Files: `unmix_ref_v1.py`, `unmix_flow_v1.py` to `v7.py`, `programs/unmix_pat.s`, `programs/unmix_pat_v2.s` to `_v4.s`, `programs/examples_v11.py` to `_v13.py`, `test_unmix_pat_v1.py` to `_v4.py`, `test_unmix_flow_v1.py` to `_v7.py`; the thesis summary is `../docs/references/mirauta_2026_robust_blind_unmixing.md`. Ledger #1871 to #1885.
