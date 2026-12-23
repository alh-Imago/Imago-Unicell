# S-Core

A prototype of a **modular, interrupt-free RISC core whose datapath width is a dial.** One RV32I program runs unchanged at 1, 2, 4, 8, 16 or 32 bits per cycle: fusing slices changes the speed, never the answer. It is separate from the UniCell cell grid. Branch: `S-Core_go`.

*Last brought up to date: 8 Dec 2026, ledger #1919 (the 'What to read' table, the quick start, the file and test lines; the older rows of 'The current files' and the paragraphs above them date from 1 Dec and were not re-checked).* Live state is in [`../current/latest.md`](../current/latest.md) (newest entries first) and the to-do list in [`S_CORE_TODO.md`](S_CORE_TODO.md). This file says where things are; the ledger (`../points/`) says what was measured. Labels used here: **measured** = seen on the card or in a tool log (ledger number given); **read** = read from the code; anything else is a plan.

## The idea

- **One ISA at every width.** A 1-bit core takes 32 cycles on a 32-bit add; a 32-bit core takes 1. The compiler sees RV32I either way.
- **A pool of 1-bit slices.** Blocks of slices share one code store and one data RAM; a hardware dispatcher (no compute core runs scheduling code) places each job. A job that asks for width `lw` gets an aligned group of 2**lw slices, run by a **fusion unit** (up to 32 lanes) that takes over the group leader's memory ports for the length of the job.
- **No interrupts.** A core runs its own instruction stream until it finishes. Width is chosen when a job starts, not during it.
- **You talk to the host, not the cores.** You give the host jobs (a program plus data). The host plans them into batches, loads the card, starts it, reads the answers back and checks each against the answer it computed itself.

## What it demonstrates: adaptability by design (Alan, 1 Dec 2026, #1746)

S-Core is a small lab coprocessor card, not a competitor to a CPU or a GPU, and nothing here is compared with either. What it shows is **adaptability by design**: it is not one fixed processor but a pool of slices that the work shapes, in two ways.
- **At build time** the shape of the hardware is a parameter (blocks, slices per block, fusion units); the build picker sizes it to the job and the card. Changing it means a new build (20 to 30 minutes for a small one).
- **At run time, with no rebuild,** the host and the dispatcher adapt the work to the hardware that is there. The host plans jobs into batches that fit a block's shared RAM and code store, orders them (critical first), splits a design too big for far RAM into waves and holds a job until the answer it reads is ready; the dispatcher places each job on the widest aligned group of slices that fits and binds a fusion unit when one is free. This is rule-based adaptation between host and dispatcher: it does not change the hardware, and it does not learn while it runs. It can use measurements taken beforehand: a **card profile** (`sc_calibrate_v1.py`, a width sweep run once on the card) lets the host choose widths for `lw auto` jobs, and `estimate on` also uses each job's instruction count (run through the reference interpreter) and a model of the dispatcher to pick a width per job; both are off by default, and the profile was fitted on crc32 only (#1747). It is not perfect (the fusion-unit cut rule costs about 1.4 % where there are fewer groups than units, #1729). It is part of the definition of the design.
- The full UniCell cell is also adapted by programming, not by changing hardware, but it does not adapt itself in this way.

*Measured (ht4s8u32n2i1024, #1743 and #1745; eight small one-slice jobs, so for these jobs only):* eight **different** programs ran together on eight slices of one block in 397,975 clocks, 1.013 x the longest of them alone (392,768); the same eight one after another took 2,960,880 clocks, 7.44 x. Eight copies of **one** program on a block took 0.868 x (the ratio of its shorter job length), and 0.66 % longer than the same eight spread two to a block over four blocks. Every one of the eight programs ran at 134.5 clocks per simulator step (to 0.3 %). New functions are made from the basic steps with no assembly (`make`, or the job editor page `editor/job_editor_v1.html`).

## The current line (Kintex-7 card over JTAG)

Target: a Kintex-7 XC7K480T card (YPCB-00338-1P1), open openXC7 / Vivado flows, reached over JTAG (no PCIe). Far RAM is block RAM (two banks, 65,536 words). The older Tang Nano 20K line (UART, 8 slices, v5 to v17 designs) still works but is no longer developed: see [`archive/README_s-core_2026-11-16.md`](archive/README_s-core_2026-11-16.md).

**Where this stage stands, and what comes next (Alan, 1 Dec 2026, #1721).** This README describes the line as it is now: the Kintex-7 card over JTAG, with the `ht` builds as the front of the work. That is the stage we are at, not the end. The older models (the Tang Nano line and the earlier builds) and this JTAG line will be revisited when, and if, Alan gets a working full tower PC. With that, all the builds can move to PCIe and be tested properly, not only through the JTAG link. Until then nothing here is planned for PCIe; it is a plan that depends on the hardware, not a measured or designed path.

**Reading a build name:** `ht2s8u32n2i1024` = line **ht**, **2** blocks, **8** slices per block, fusion unit of **32** lanes, **2** units per block, **1024** code words per block.

| line | what it adds | design (read) |
|---|---|---|
| `hk` | the base line: no multiplier, no byte stores; lw 0 to 5 correct on the card (#1533) | `sc_sys_v22`, `sc_top_k7_v18` |
| `hm`, `hq` | multiply unit (low half); with the high half | |
| `hp` | plus the byte-store unit and byte/halfword loads (measured #1598 to #1602) | |
| `hr` | plus byte/halfword loads on fused jobs (all correct, #1610) | |
| `hs` | plus misalignment traps (cause 6, cause 7; #1608, #1616) | `sc_sys_v29`, `sc_block_v10`, `sc_top_k7_v22` |
| **`ht`** | **plus fusion wider than the block; several fusion units per block (`n`)** | `sc_sys_v30`, `sc_block_v11`, `sc_top_k7_v23`; generator `k7/make_mb_v18.py NB S ULW NU IMEM LEVEL`, stage `k7/stage_mb_v17.sh` |

**`ht` on the card (measured, #1693 to #1718), builds `ht2s8u32n1`, `ht2s24u32n1`, `ht2s24u32n2`, `ht2s8u32n2` (all i1024):**
- A job wider than the slices of a block takes the largest aligned group the block holds (8 of 8 slices; 16 of 24 slices); the unit still works at its full lane count, so the speed follows the unit's lanes, not the slices held. `lw 0 to 5` run correctly on 8 and 24 slice blocks.
- Fusion units per block (`n`) decide how many fused jobs run at once: **blocks x units per block** groups at a time. Fusion never crosses blocks (each block has its own code store, data RAM and dispatcher; blocks share only far RAM and its arbiter). Cross-block fusion ("fused blocks") is on the to-do list (section H), not designed.
- A second unit costs 3,422 LUTs per block on 24 slices (59,678 against 52,833 LUTs for two blocks) and 1,905 on 8 slices (28,514 against 24,704).
- The host cuts a batch so it never holds more fused jobs than the build has units per block (`set fused-split`, on by default, #1701 to #1706); measured to pay for fused-only batches (2.82x) and, with a rule, for mixed ones.
- Programs of more than 128 code words work when `imem` says so (shell v29, #1715): `wb_heavy7` ran 500 of 500 correct on `ht2s8u32n2i1024`, two blocks in parallel, 109 M clocks (2.19 s) per block and 2.27 s for the run (#1716, #1718).

Sizes, slack and what is on the card for every build: `builds_measured_v1.json`, `K7_BUILDS_AND_LOADING_v1.md`, and the `builds` / `pick` commands of the shell. LUT estimates exist for levels 0, 3, 4, 5 and 6 (fitted on measured builds; the picker `score_pick_v6.py` added level 6 in #1723: its level term rests on two builds, its second-unit term is an exact line through two pairs and nothing tests it yet, so the first new `ht` builds are the test; see #1723 for the written predictions); levels 1 and 2 have no estimate.

## Quick start (from `s-core/`)

```
git pull
nix shell nixpkgs#openocd --command python3 score_shell_v49.py      # the shell (no card needed to plan); for a build whose name ends in j128 put SCORE_JTAG_K=128 in front, or type `use BUILD` first
```
Inside the shell (`help` lists everything; the generated list is `SHELL_v49.md`):

| you want | type |
|---|---|
| see the card and its label | `card` |
| choose a build for the host settings (blocks, slices, lanes, units, code words) | `use ht2s8u32n2i1024` |
| put that build on the card | `load ht2s8u32n2i1024` |
| make a new build (Vivado, in the background) | `pick ...` to size it, then `build NAME force`, `build status NAME`, `build collect NAME` |
| add jobs | `add vsum seq 1 16 1 lw=3`, `many ...`, `addbig ...` (see `LADDER.md`) |
| plan / run / check | `plan`, `run`, `usage`, `show` |
| run a file of commands | `batch batches/ht24n2_units.score` |
| a long test run | `batch window_run_medium_v3.score` (100 jobs) or `window_run_big_v3.score` (500 jobs) |
| your own program | `register NAME FILE.s expect=... out=...`, or `make NAME STEP... then sum` (see `PROGRAMS.md`) |
| the browser window | `nix shell nixpkgs#openocd --command python3 scwin_v38.py` and it opens http://localhost:8766 |

## What to read

*Rows below that name an older version (for example `scwin_v31.py`, `score_shell_v35.py`, `S_CORE_MANUAL_v3.md`, `scale_t1_t2_v2.py`) name files that moved to `archive/` on 8 Dec (ledger #1921); `archive/README.md` lists them, and `FILE_MAP_v2.md` shows the newest of each family.*

| file | what it is | state |
|---|---|---|
| `../current/latest.md` | live state, newest first | current |
| `S_CORE_TODO.md` | what is done and what is open, by section A to H | current (ledger #1719) |
| `SHELL_v49.md` | every shell command, generated from the shell itself | current |
| `K7_BUILDS_AND_LOADING_v1.md` | building and loading a Kintex build | current |
| `S_CORE_MANUAL_v4.md` | the user manual (draft v4, 8 Dec): v3 plus the import (6.7), shell v49 and window v38, the build `ht4s8u32n2i1024d8192j128` and its scale tests, the `j128` window, and the USB adapter drops (13) | current draft, **not yet read through by Alan** (chapter 15 says what is unchecked) |
| `IMPORT_GUIDE_v1.md` | the import: recipes, the shell command `import`, the Import editor, the checking tools, what is and is not joined up (8 Dec) | current, not yet read through by Alan |
| `S_CORE_MANUAL_v3.md` | the user manual (draft v3, 7 Dec): v2 plus 6.6 (the unmixing flow), the `d` and `j` build suffixes and two new limits | kept; replaced by v4 |
| `UNMIX_FLOW_GUIDE_v1.md` | the unmixing flow: what it shows, every command and flag of `unmix_flow_v1.py` to `v7.py` and `unmix_ref_v1.py`, how it works, what was measured, the tests, failure messages, and how to reuse it for another big job (7 Dec, #1886) | current |
| `S_CORE_MANUAL_v2.md` | the user manual (draft v2, 1 Dec; builds hk to ht, shell v31, window v27) | kept; replaced by v3; `S_CORE_MANUAL_v1.md` (27 Nov, `hk` line and shell v10) is kept as it was |
| `INTERPRETER_SCOPE_v1.md` | scope of an interpreter / higher-level language system and what PCIe changes (1 Dec, #1725) | kept; replaced by v2 |
| `INTERPRETER_SCOPE_v2.md` | v1 plus section 8, the loop ("the next job depends on the last answer"), three worked examples (1 Dec, #1736) | a scope, not a design; four loop questions waiting for Alan |
| `editor/job_editor_v1.html` | the job editor page: make functions from the basic steps, lay out differing jobs, get the batch for the shell (1 Dec, #1739) | one self-contained page; checked against the shell's code, not run on the card |
| `editor/job_editor_v2.html` | the job editor v2: v1 plus a Run column (several runs in one batch, a `pause` between them), a box for the pause, a warning when a run's job windows add up to more than the blocks hold, and a "Send to the shell window" button (1 Dec, #1751); v1 kept | one self-contained page; the batch builder is tested in node (`test_job_editor_v2.js`) and a two-run batch was fed to the shell (plan only); the Send button was not tried in a real browser |
| `scwin_v31.py` | the browser window with a "Job editor" button that opens the editor (served at `/editor`) in a second window, so both are open at once (#1751) | tested without a card; the two-window link needs a look in a real browser |
| `looprun_v1.py`, `score_shell_v35.py`, `scwin_v32.py` | the loop (scope section 8): `loop KIND DATA [arg=] [lw=] (rounds=N \| until=same) max=N [keep=] [dry]` runs one job again and again, each round's whole answer the next round's data; `dry` = Python only. The three worked examples agree with the scope's numbers (2 Dec, #1755) | tested with no card and with a fake card; **not yet run on the real card** |
| `looprun_v2.py`, `score_shell_v36.py`, `scwin_v33.py` | the loop as above plus the seconds each card round took, a total, and "1 round" wording (2 Dec, #1757); the v1 / v35 / v32 files are kept | tested with a fake card; the time figures come from the first real run of v36 |
| `score_shell_v38.py`, `scwin_v35.py` | `load` closes the OpenOCD links that earlier runs left open (no `pkill openocd` before a load); new command `release` (3 Dec, #1785) | tested with stand-in links and a stand-in loader; Alan to try `run` then `load` in one session on the card |
| `score_shell_v39.py`, `scwin_v36.py`, `score_pick_v8.py`, `score_build_v6.py`, `score_store_v5.py`, `k7/make_mb_v19.py` | the shared RAM size per block (`dsh=WORDS` in `pick` and `build`, names ending in `d4096`); `build collect` records block RAM tiles (4 Dec, #1795) | tested with stand-ins and in simulation at 1,024 and 4,096 words (#1794); not yet built or run on the card |
| `score_shell_v37.py`, `scwin_v34.py` | `loop` also says where its time went (link check, card check, scblocks, answer check) and has `quick` (link check and card check in round 1 only) (2 Dec, #1759) | tested with stand-ins that sleep; the real split comes from Alan's runs |
| `scale_t1_t2_v2.py` + test (T1 repeat and T2 reload through the shell; v1 kept), `scale_t5_t6_v1.py` + test (T5 big results, T6 full batches), `scale_t3_v3.py`, `scale_t4_v3.py`, `scale_link_v1.py`, `test_scale_t3_t4_v3.py`, `scale_t3_whole_v1.py` + test (whole-range pass with originals in a file; v1 and v2 files kept) | scale tests T3 (far RAM, every address, label put back, whole-range pass for shared cells) and T4 (shared RAM, every block, isolation check) (2 Dec, #1762) | tested against stand-in cards with faults put in; T3 chunk phase passed on all of the far RAM (#1764, #1765); T3 and T4 passed (#1770) |
| `PICKER_SCOPE_v1.md`, `FUSION_PLAN.md`, `MUL_UNIT_DESIGN_v2.md`, `DSP_FACTS_v1.md` | picker, fusion plan, multiply unit, DSP facts | design notes |
| `BATCH_FORMAT.md`, `LADDER.md`, `PROGRAMS.md` | job and batch files; a ladder of commands; writing your own program | guides |
| `FILE_MAP_v2.md` | every numbered family, newest version, in `s-core/` and `s-core/archive/` (made by `make_file_map_v1.py`) | current |
| `archive/README.md` | what was retired, when, and how to bring it back | current |

**Applications built on the S-Core and the wirefab** (the GPS cleaning chain, the sensor and protocol source, sink-defined routing) live in their own repository, [alh-Imago/Imago-FPGA-Explorations](https://github.com/alh-Imago/Imago-FPGA-Explorations), one folder per build with its own ledger. This repository is pinned there as a submodule (branch `S-Core_go`). The archive pointer is in [`archive/README.md`](archive/README.md); the one-line pointers to each build entry are in the ledger and in [`wirefab/README.md`](wirefab/README.md).

## The current files

Files are cloned and numbered, never edited once proven; the newest version of each family is the one to use.

| files | what |
|---|---|
| `score_shell_v49.py`, `SHELL_v49.md`, `test_score_shell_v49_2.py` | the shell (v49 adds the `import` command, the wrong-window hint and keeps a `SCORE_JTAG_K` you set; the older rows of this table, from `score_pick_v6.py` down, were written for shell v33 and have not been re-checked): build picker and builder, loader, jobs, planner, runs, `usage` (per-slice busy clocks read from the card) |
| `scwin_v38.py`, `test_scwin_v38.py` | the browser window on the shell (with an Import editor button): builds panel, live cores, jobs with MATCH, batch plan, settings menu |
| `score_pick_v6.py`, `score_build_v4.py`, `score_store_v4.py`, `score_names_v1.py`, `score_targets_v1.py`, `score_testgen_v2.py` (tested by `test_score_testgen_v5.py`) | picker (legal sizes, LUT estimate with trust labels), `build` / `build collect`, the build store, names, board limits, test batches written from a build |
| `scblocks_v7.py`, `jobcomp_v5.py`, `scbatch_v3.py`, `scwaves_v1.py` | the host planner: jobs to blocks by cost, batches, the cut rule (`fused-split`), code store size from `imem`, waves for designs larger than the card |
| `jobmaker_v3.py`, `jobio.py`, `jobiss.py`, `progs.py`, `programs/` | made kinds, the job convention, the reference interpreter (traps like the board), the program registry |
| `bigrun_v3.py`, `window_run_*_v3.score`, `batches/` | long test runs and the experiment batch files |
| `sc_sys_v30.v`, `fpga/sc_block_v11.v`, `fpga/sc_top_k7_v23.v`, `uc_unity32.v`, `uc_unitm32.v`, `k7/` | the `ht` hardware: dispatcher, block, top, fusion unit and core, generators and stage scripts |
| `profiles/`, `sc_calibrate_v1.py`, `lengthest_v1.py` | width calibration and the length estimate (older; see the manual) |

## Tests

From `s-core/`: `python3 test_score_shell_v49_2.py`, `test_scwin_v38.py`, `test_import_engine_v1.py`, `test_import_editor_v1.py`, `test_score_waves_v4.py`, `test_jobmaker_v5.py`, `test_bigrun_v3.py`. From the repository root: `python3 tools/quick_check_v2.py --changed` runs the tests that name a file you changed. Simulations need `iverilog` and `yosys`; without `iverilog` the suites print SKIP and exit 0, which is not a pass (#965). Check with `which iverilog yosys`.

## Limits (read from the RTL, checked by running; see manual 8.5 and ledger #1587)

No interrupts, no CSRs; `ebreak` / `ecall` halt and anything else illegal traps. Byte and halfword loads and stores exist from level 3 (`hp`) up; misaligned `lh`, `lhu`, `sh` trap (cause 6) from level 5, but `lw` / `sw` are not checked. Multiply exists from level 1; there is no divide (open, to-do F). A job sees only its window of the block's shared RAM (about 247 words of job data); the code store is a build setting (128 or 1,024 words so far). The shell checks a program against the `imem` setting, which `use BUILD` fills in.

## Run the old simulations

The original single-core and array experiments (`runtests.py`, `sched_tests.py`, the iCE40 area script) and the Tang Nano pool builds are described in the archived README: [`archive/README_s-core_2026-11-16.md`](archive/README_s-core_2026-11-16.md).
