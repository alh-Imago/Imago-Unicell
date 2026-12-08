# The S-Core manual (v4, DRAFT, 8 Dec 2026)

For Alan and for anyone who gets an S-Core card from him. It takes you from "I have the card" to "my own jobs run, and I know what the limits are".

**How to read the labels.** *Measured* = seen on the card or in a tool log (the ledger number is given). *Read* = read from the code or a file, not measured. Anything else is stated as a plan. If this manual and the code disagree, the code is right: fix the manual and log it.

**What this version covers:** the Kintex-7 card over JTAG, the build lines `hk` to `ht` (`ht` is the newest and the one in use), the shell (`score_shell_v49.py`) and the browser window (`scwin_v38.py`). It does not cover the Tang Nano 20K line (older commands, see `archive/README_s-core_2026-11-16.md`), PCIe (not built; everything here goes over JTAG, chapter 13), or an interpreter for a higher-level language (chapter 11 says what exists and what does not).

**What changed since v3 (7 to 8 Dec).** (1) The shell is v49 and the window v38. (2) A new command, `import`, and a new page, the Import editor, turn data files (CSV, `.xy` scans, text, raw bytes) into numbers for jobs and flows: chapter 6.7, with its own guide `IMPORT_GUIDE_v1.md`. (3) The build `ht4s8u32n2i1024d8192j128` (4 blocks, 8 slices, 32 lanes, 1024 code words, 8192 shared words, JTAG scan window 128) is the one the scale tests ran on: T1 to T6 and T8 to T10 pass and a 10-minute soak passed (4.3, 12). (4) Builds whose name ends in `j128` need the host to know the wider scan window: `use BUILD` first, or start with `SCORE_JTAG_K=128` in front of the command; shell v49 says so when a read fails with that shape and no longer removes a value you set yourself (3, 5). (5) A one-hour soak on that build gave no wrong answer in 32,544 jobs but lost 5 of 889 runs to the USB adapter dropping off the PC; the same drop was logged all night with nothing running, so it is the adapter or its connection, not the design (13). v3 is left as it is.

**What changed since v2 (1 Dec).** A first big job now runs on the card: the unmixing flow (6.6, with its own guide `UNMIX_FLOW_GUIDE_v1.md`), which cuts one large job into units whose state is kept in far RAM, with its commands and flags. The build names in use now carry `d` and `j` suffixes (4.1); the shared RAM per block can be 8,192 words (12); the longest wait of one script is limited (12); the multiply unit is used by a program of ours on the card (6.6). v2 is left as it is.

**What changed since v1 (27 Nov).** Builds now have a *level* (multiply unit, byte loads and stores, misalignment traps, fusion wider than the block) and several fusion units per block (chapter 4); the shell picks and builds for you (`pick`, `build`); programs of more than 128 code words run (6.4, 12); the shell reads which slices a run held (`usage`) and why a job trapped (`trap`); the link check, the card label and the batch banners have now been seen on the real card (5); the instruction list is per level (8.2, 8.5); chapters 9, 10, 12, 13 and 14 are rewritten. v1 is left as it is.

---

## 1. What S-Core is

S-Core is a pool of very small RISC-V cores ("slices", each one bit wide) that you can **fuse**: 2, 4, 8, 16 or 32 slices join to make one wider, faster core for one job. The same program runs at every width and gives the same answer; only the speed changes. There are **no interrupts**: a core runs its own instruction stream until it finishes.

You do not talk to cores directly. You give the host (your PC) a set of **jobs**. A job is one small program plus one list of data words. The host works out where each job goes, loads everything into the card, starts it, reads the answers back and checks them against the answers it computed itself.

Words used throughout:

| word | meaning |
|---|---|
| slice | one 1-bit core |
| block | a group of slices with its own code store, shared data RAM and dispatcher. The card builds have several blocks (8 in the biggest, 2 in the `ht` builds in use) |
| fusion unit | the piece in a block that joins slices into one wide core. `unit-lw` = log2 of its lanes (5 = 32 lanes). A block has one unit, or on level 6 builds several (the `n` of the name); a unit serves one group at a time |
| group | the slices a fused job holds: 2**lw aligned slices. On a level 6 (`ht`) build a job may ask for more lanes than the block has slices; it then holds the largest aligned power of two of slices that fits (8 of 8, 16 of 24; measured, #1693 to #1696) and the unit still works at its full lanes |
| level | which extras a build has: multiply unit, byte loads and stores, misalignment traps, fusion wider than the block (4.2) |
| `lw` | the width asked for a job: 2**lw slices fused. `lw 0` = one slice, `lw 5` = 32 |
| job | a program (its *kind*) plus data. Result = a list of 32-bit words |
| window | the part of a block's shared RAM that one job can see: header, inputs, room for outputs |
| far RAM | the big memory (65,536 words on the card builds) that holds the scripts, code and data for all jobs of a run; the blocks share it |
| batch | a group of jobs that fit in a block's code store and shared RAM at once |
| wave | one whole run of a design that was too big to run at once; the front end cuts a big design into waves |
| build | one bitstream (one shape of the card: level, blocks, slices, unit lanes and count, code words) |
| manifest | the small file next to a build that says its size, timing and what fits where |

## 2. What you need

- The **Kintex-7 XC7K480T card**, powered, with the JTAG cable (ft232 type). *Read from the notes:* the card is blank after a power-off; load a build each time.
- A PC with **Python 3** and **nix** (the commands use `nix shell nixpkgs#openocd`, which gives the card link its tools).
- The **openFPGALoader 1.1.1** from the nix store (path below). *Measured (#1535, #1536):* the system `openFPGALoader` on Alan's machine does not know this chip (IDCODE 0x23751093) and fails; the nix 1.1.1 one works. The shell tries its `loader` setting first, then the nix path, then PATH.
- This checkout (branch `S-Core_go` of alh-Imago/Imago-Unicell), folder `s-core/`.
- **Only to make a new build:** Vivado 2026.2 (free Basic licence). You do not need it to run the builds that already exist.
- Optional: the Python package `prompt_toolkit` (coloured prompt in the shell).
- The USB lead and the JTAG header board must sit firmly. *Measured (#1722):* the USB adapter dropped off and came back once on 1 Dec, and the card then answered neither `card` nor `run`; the shell itself said "the adapter dropped off USB and came back since the last check (device 41 -> 42)"; moving the lead to a different USB port cleared it, and the card still held its design.

You need **no card** for: `add`, `show`, `plan`, `waves`, `make`, `save`, `open`, `fit`, `builds`, `target`. Only `load` and `run` touch the card.

**Safety rules that never change:**
- Loading is **SRAM only**. The flash is never written.
- A build whose timing failed is **never loaded**. A build with unknown timing needs the word `confirm`.
- No secrets (tokens, passwords) go in files, commit messages or notes.

## 3. The first start

```
cd ~/Imago-Unicell-score
git pull
cd s-core
```

**The shell** (a command line):
```
nix shell nixpkgs#openocd --command python3 score_shell_v49.py
```
**The window** (the same shell inside a browser page, with panels):
```
nix shell nixpkgs#openocd --command python3 scwin_v38.py
```
then open http://localhost:8766 (the program tries to open it for you). The window only talks to your own PC (127.0.0.1); pages from other sites are refused.

**A build whose name ends in `j128` (for example `ht4s8u32n2i1024d8192j128`) needs the wider scan window.** The host assumes a 32-byte window unless it is told otherwise. Two ways: type `use BUILD` first (it sets the window from the name), or start the program with the variable in front: `SCORE_JTAG_K=128 nix shell nixpkgs#openocd --command python3 score_shell_v49.py`. Without it `card` reads garbage ("not an S-Core build: ...") or says "window of 128 bytes (more than 32)". Shell v49 adds the hint to those messages and keeps a variable you set when no build is chosen (shell v48 removed it; *measured on the card, #1910*: with the variable and no `use`, `card` reads the label; without it `card` fails with the hint, and after `use` it reads the label).

Without `nix shell ...` the programs still start; `plan`, `add`, `make` and the rest work, and `run` tells you the card link is missing.

Type `help` for the command list, `help COMMAND` for one command. **Tab** completes commands, job kinds, settings and file names. Several commands on one line are separated by `;`. A line starting with `#` is a comment.

**A first try with no card:**
```
add vsum 1 2 3 4
add vmax seq 5 80 3
show            # the jobs, with the answers they should give
plan            # what the host would do with them
save first.json
```

**Then with the card** (chapters 4 and 5 first): `card`, `use ht2s8u32n2i1024`, `load ht2s8u32n2i1024`, `run`. A batch file only plans and sets things up; `run` is its own command, typed after the batch (*measured, #1722*: `batch window_run_medium_v3.score` printed "104 commands, 0 runs", then `run` ran the 100 jobs).

## 4. Builds

### 4.1 Reading a build name

`ht2s8u32n2i1024` = line **ht**, **2** blocks, **8** slices per block, fusion unit of **32** lanes, **2** units per block, **1024** code words per block. (Total 16 slices.) The second letter is the **level** (4.2). A name in the older form (`hh4s16u16n1`) has no code-store number: its code store is 128 words. Two optional suffixes after the code-store number: `d<N>` = shared RAM words per block (default 256 when absent; up to 8,192, level 6 only above 4,096) and `j<N>` = payload bytes of one JTAG scan (default 32 when absent). So `ht4s8u32n2i1024d8192j128` = 4 blocks, 8 slices, 32-lane units, 2 a block, 1,024 code words, 8,192 shared words, 128-byte scans (read from `k7/make_mb_v21.py`, #1814, #1825).

### 4.2 The lines (levels)

| level | line | what it adds | design files (read) | on the card |
|---|---|---|---|---|
| 0 | `hk` | the base: no multiplier, no byte stores | `sc_sys_v22`, `sc_top_k7_v18` | lw 0 to 5 correct (#1533) |
| 1 | `hm` | multiply unit (low half of the product) | `sc_sys_v23` | `hm4s16u16n1i1024`: every product correct (#1585), 12 to 14 times faster per word than the library multiply (#1586). `hm8s32u32n1i1024` failed timing at 50 MHz, -0.142 ns against +0.493 ns for the same build without the unit (#1591, #1593) |
| 2 | `hq` | plus the high half of the product (`lib_mulhu32`) | `sc_sys_v27`, core `uc_core_v2w` | no `hq` build measured |
| 3 | `hp` | plus the byte-store unit (`sb`, `sh`) and the loads `lb lh lbu lhu` (unfused jobs only) | `sc_sys_v27` | `hp4s16` (#1601, #1602), `hp8s32` (#1604): correct at lw 0; narrow loads at lw 5 trap as designed |
| 4 | `hr` | plus byte and halfword loads on fused jobs | | all correct at every width and on 8 blocks (#1610) |
| 5 | `hs` | plus misalignment traps: cause 6 (odd `lh`, `lhu`, `sh`) and cause 7 (byte or halfword load of the device window) | `sc_sys_v29`, `sc_block_v10`, `sc_top_k7_v22` | cause 6 read on the card for every odd `lh`, `lhu`, `sh`, 1 and 8 blocks (#1620). Cause 7: the test is written (#1621); I did not check whether it has been run |
| 6 | **`ht`** | plus fusion wider than the block, and several fusion units per block (`n`) | `sc_sys_v30`, `sc_block_v11`, `sc_top_k7_v23` | four builds, lw 0 to 5 (#1693 to #1722) |

Older lines, for reading old logs: `hd` (`sc_sys_v17`, open tools; do not build with Vivado: every shared-RAM read returned 0, #1476 to #1478), `hh` (`sc_sys_v18`, two 32K-word far-RAM banks, mostly no unit), `hj` (`sc_sys_v21`, adds the `i` code-store size; its 32-lane unit failed at lw 5, #1530; cause found, #1531).

**What the `ht` line does (measured unless marked):**
- A job wider than the slices of a block takes the largest aligned group the block holds; the unit still works at its full lanes, so the speed follows the unit's lanes, not the slices held (the same `vmulhu` at lw 4 takes 4,886 clocks on 8 slices and 4,889 on 24, #1693, #1685). `usage` shows the group: 16 slices held and 8 never busy on a 24-slice block (#1687, #1696).
- **blocks x units per block** fused jobs run at once. Fusion never crosses blocks: each block has its own code store, data RAM and dispatcher; the blocks share only far RAM and its arbiter (read, #1713). Joining blocks into one wider core ("fused blocks") is on the to-do list, not designed.
- A second unit costs 3,422 LUTs per block on 24 slices (59,678 against 52,833 LUTs for two blocks) and 1,905 on 8 slices (28,514 against 24,704) (#1709, #1712).
- `fused-split` (setting, on): a batch never holds more fused jobs than units per block (#1701 to #1706, measured on the one-unit `ht2s24u32n1i1024`).

### 4.3 What exists (Vivado, 50 MHz; slack = Vivado's, not Fmax; LUTs of 298,600)

| build | LUTs | setup / hold slack | on the card |
|---|---|---|---|
| `hk4s16u16n1i1024` | 70,077 (23.5 %) | +3.699 / +0.039 ns | not tested |
| `hk8s32u32n1i1024` | 246,006 (82.4 %) | +0.493 / +0.026 ns | **first-read test; lw 0 to 5 correct; 8 jobs at once at lw 5 on 8 blocks (#1533)**; shell and window runs (#1537 to #1548) |
| `hm4s16u16n1i1024` | 71,115 (23.8 %) | +0.885 / +0.035 ns | multiply unit: every product correct (#1585, #1586); numbers from the ledger, the build is not in `builds_measured_v1.json` |
| `hp8s32u32n1i1024` | 262,228 (87.8 %) | +0.441 / +0.036 ns | high multiply and byte stores correct at lw 0 and lw 5 (#1604) |
| `hr8s32u32n1i1024` | 265,289 (88.8 %) | +0.671 / +0.018 ns | byte and halfword loads at every width and on 8 blocks (#1610) |
| `hs8s32u32n1i1024` | 266,375 (89.2 %) | +0.656 / +0.029 ns | aligned tests correct (#1616); odd `lh lhu sh` trap with cause 6 (#1620) |
| `hs2s24u32n1i1024` | 53,505 (17.9 %) | +1.625 / +0.038 ns | run on the card; `usage` read (#1687, #1688) |
| `ht2s8u32n1i1024` | 24,704 (8.3 %) | +3.016 / +0.040 ns | lw 0 to 5 (#1693) |
| `ht2s24u32n1i1024` | 52,833 (17.7 %) | +1.469 / +0.049 ns | lw 0 to 5, `usage` (#1696) |
| `ht2s24u32n2i1024` | 59,678 (20.0 %) | +0.662 / +0.059 ns | two units per block, fused jobs (#1708, #1709) |
| `ht2s8u32n2i1024` | 28,514 (9.5 %) | +3.049 / +0.056 ns | **100, 200 and 500 jobs of `wb_heavy7` correct (#1716, #1718, #1722)**; label and link check seen on it (#1722) |
| `ht4s8u32n2i1024d8192j128` | not in this table | +1.441 / +0.048 ns (shell's `timing:` line, 0 failing endpoints) | **4 blocks, window 128, 8192 shared words: scale tests T1, T2, T4, T5, T6 (#1830), T3 (#1905), T8, T9, T10 (#1906) pass; soak 10 min clean (#1907); 1 hour no wrong answer, 5 runs lost to the USB adapter dropping (#1912 to #1915)** |
| `hh16s16u1n1` | 226,031 (75.7 %) | +0.259 / +0.012 ns | 16 of 16 jobs on 16 blocks (#1503) |

More rows are in `builds_measured_v1.json` and `K7_BUILDS_AND_LOADING_v1.md`. The front end shows them with `builds`. "Fit" means: recommended = within the 80 % working target, tight = over it but built, no = does not fit. **The "card" notes in `builds_measured_v1.json` lag the ledger** (on 1 Dec the four `ht` builds and `hs2s24u32n1i1024` still read "not yet loaded on a card" there, although they have run); this table follows the ledger, and the file is to be brought up to date as its own ledger step.

### 4.4 Make a new build

The shell can do the work for you. `pick BLOCKS SLICES LANES [UNITS [IMEM [LEVEL]]] [dsh=WORDS]` says what a size would take and prints the exact commands (`dsh` is the shared RAM per block, a power of two from 32 to 4096, default 256; it sets how big one job's window can be, and the build is then named with a `d<WORDS>` suffix; the block RAM it adds is arithmetic until a build is measured, and `build collect` now records the block RAM tiles); `build ... go` starts Vivado in the background (about 20 to 30 minutes for a small build, one to two hours for a large one, measured; it keeps running if the shell is closed); `build status NAME` and `build collect NAME` follow it and read the result back into the store. It is refused when the design does not fit the 80 % target unless you add `force`. Vivado 2026.2 is needed on that machine.

By hand, in a plain terminal (not the nix shell), once per terminal, for `ht2s8u32n2i1024` (the picker prints these lines for any size):

```
source /media/alan/InternalHDD/Xilinx/2026.2/Vivado/settings64.sh
cd ~/Imago-Unicell-score && git pull
cd ~/Imago-Unicell-score/s-core/k7
python3 make_mb_v19.py 2 8 5 2 1024 6                    # NB S ULW NU IMEM LEVEL -> Makefile, top, manifest
S_CORE=~/Imago-Unicell-score/s-core sh stage_mb_v17.sh   # copies the RTL into rtl/
vivado -mode batch -source vivado/run_vivado_v5.tcl -tclargs ht2s8u32n2i1024 2>&1 | tee vivado_ht2s8u32n2i1024_v5.log
```
(`ULW` = log2 of the lanes: 5 = 32 lanes. `LEVEL` 0 to 6 as in 4.2.)

**Check before loading.** Vivado exit 0; `grep -c "Synth 8-9873" LOG` gives 0; both slacks in `vivado_out_NAME/timing_summary.txt` positive with 0 failing endpoints; the `.bit` exists. Do not lower the far-RAM DRC `REQP-1962` (it warned of board damage when lowered).

**Where builds go.** Bitstreams live in `vivado_out_<name>/` (with `timing_summary.txt`). The front end finds a build through its manifest `sc_k7_<name>.manifest.json`, either in your **store folder** or in `s-core/k7`. Set the store folder once with `store FOLDER`; it is remembered in `~/.score_shell.json` (or the file named by `SCORE_SHELL_CONFIG`).

**Size guide without building.** `pick` and `fit BLOCKS SLICES ULW UNITS [IMEM]` give a LUT figure and say whether it fits. `pick` marks every figure: **measured** (that very build), **fitted** (a least-squares fit over the measured shapes; leaving each measured build out in turn, the fit was off by at most 2.2 to 2.3 %, #1723), **scaled** (from the nearest measured build; no error bound is known) or no estimate. *Read, #1723:* level 6 got its estimate only on 1 Dec: its level term rests on two builds and its second-unit term is an exact line through two points that nothing tests; written predictions for `ht4s8u32n1i1024` (48,948 LUTs) and `ht4s8u32n2i1024` (56,568) wait for the builds. The Tang Nano 20K has no S-Core pool built on this line, so it says "unknown".

---

## 5. Loading a build and checking the card

In the shell or the window:

```
builds                       # what is in the store, what fits, timing, bitstream found
use ht2s8u32n2i1024          # sets blocks, slices, unit-lw, code words and the multiply / narrow-load abilities to the build's own; shows its timing
load ht2s8u32n2i1024         # puts the bitstream in the card (SRAM), then runs the checks below
```
A unique piece of a name is enough: `use ht2s8u32n2` works if only one build matches.

**What is on the card.** `use` only changes the host's settings and never touches the card. Only `load` puts a build on the card. The card itself reports version, slices per block, code words and shared RAM size, but not its block count, lanes or name. So after a successful `load` the shell writes a **label** into far RAM (words 0x0100 to 0x0112: the build name, blocks, slices, lanes, units, code words, time and a checksum) and counts the card's blocks with a probe (`card_label_v1.py`). `card` reads them back, so a new shell or the window learns what is on the card without having loaded it. `card stamp BUILD` writes the label for a build you loaded by hand, after checking that the board matches it. `run` is refused when the label names a different build than the one chosen, or when the settings ask for more blocks than the card has (fewer is fine). *Status:* measured on the card since #1716: after `load ht2s8u32n2i1024` the shell printed "label written on the card (far RAM 0x0100): ht2s8u32n2i1024, the card has 2 blocks", and `card` read back "label on the card: ht2s8u32n2i1024 (written 10:04:50 01 Dec; 2 blocks, 8 slices, 32 lanes, 1024 code words)" (#1722), also after the USB lead had been moved to another port. *Not tested on its own:* whether a `load` clears an older label (each load writes a new one).

**Link check.** Before `run` the shell checks that the USB adapter (FT232H, 0403:6014) is on the bus and that it has not dropped off and come back since the last check (a loose header board or lead does this), then pings the card (reads the board's version reply). Before `load` and `card` it checks the adapter only. If anything fails the command stops, says nothing was sent, and says what to look at; a link error in the middle of a command is followed by the same advice. `set linkcheck off` skips all of it. `link_check_v2.py usb` and `link_check_v2.py ping` do the checks on their own. It cannot tell a loose connection from a bad cable or a card power fault: it reports what it saw and what to check first. *Status:* seen on the real card (#1722): "the adapter dropped off USB and came back since the last check (device 41 -> 42): look for a loose header board or lead", then, with the card not answering, "the JTAG link answered with a wrong marker (0xf): is the Kintex S-Core bitstream loaded?" and "PING FAILED: OSError: board did not answer (0 of 8 bytes)", each with advice on what to check. The 0xf marker is what a pulled header board reads as; here the cause was the USB port or lead (not proven which).

**Batch banners.** Every batch (the `batch` command or the window's Batch box) prints a bold `======== BATCH START: NAME (N commands) ========` line first and a `======== BATCH END: NAME, all good ========` line last (red, `NOT ALL GOOD (E errors, stopped at line L)` when something failed), so in a pasted session it is easy to see where a batch begins and ends. *Status:* seen in the shell on the card (#1716 to #1722, "BATCH START ... BATCH END ... all good"); the window uses the same code; I have not looked at it in the browser.

**Settings menu (window).** In the Settings box, the `Settings...` button opens a popout over the window (Esc, the close button or a click outside closes it) with one row per shell setting: a drop-down for the on/off and choice settings (`linkcheck`, `estimate`, `order`, `lw`), a box for the rest (paths, numbers), and a `set` button (Enter in a box does the same). It sends exactly `set NAME VALUE`, so it behaves like the prompt; the boxes show the current values and a box you are typing in is not overwritten. Hover a row for its full help. Settings last for the session except the ones marked *kept* (only `openocd` in v9). *Status (#1571, not re-checked in v2):* tested against the fake card; I have not looked at it in the browser.

**Which openocd.** More than one openocd can exist on a machine, and the JTAG code starts whichever comes first on PATH. `set openocd PATH` names the one to use and saves it in `~/.score_shell.json`; the shell then puts it first on PATH for itself and everything it starts, and `card` and the run pre-flight print which openocd and version were used. Without a setting it takes the environment variable `SCORE_OPENOCD`, then the nix build seen on this card (openocd 0.12.0, a store path of this machine's nixpkgs: if nix replaces it, the next choice is used and the shell says so), then PATH. *Status (#1569):* seen working on the card: `set openocd` was not needed, the default took the nix build and `card` printed `openocd: /nix/store/zi88f99wi0fbaa9992jzwb8jykvnpaa5-openocd-0.12.0/bin/openocd - Open On-Chip Debugger 0.12.0 (the nix build proven on this card)`.

**Which loader.** `set loader PATH` names the openFPGALoader for `load`; this machine's is `/nix/store/77r1cv86zjls4xix4kijr1sv9vn9a5yq-openfpgaloader-1.1.1/bin/openFPGALoader` (also the built-in default, so it is only needed if another one comes first). *Not saved:* in shell v9 the loader setting lasts for the session only (unlike `set openocd`); `card` does not print which loader it used.

`load` does three things: it runs `openFPGALoader -c ft232 FILE`; it runs the **first-read test** (`shared_ram_first_v1.py jtag 0`, healthy = the card's shared RAM answers `B C A B A`, which needs a fresh load); and it compares what the board reports (slices per block, code words) against the build. *Measured (#1536, and again on `ht2s8u32n2i1024`, #1722):* "first-read test healthy; the board reports 8 slices per block and 1024 code words, as the build says." The line before it, `loaded ht2s8u32n2i1024 (setup +3.049 ns, hold +0.056 ns, failing endpoints 0 (timing_summary.txt))`, is the timing the shell found for the build. If any step fails, nothing runs; the message says which.

Before it loads, `load` closes the OpenOCD links that earlier `run`s of this shell left open (a run opens a link and never closes it; the loader is a separate program and cannot open the adapter while one is still open). So `pkill openocd` is not needed before a `load`. `release` does the same by hand (shell v38, 3 Dec).

**By hand** (without the shell), from `K7_BUILDS_AND_LOADING_v1.md`:
```
/nix/store/77r1cv86zjls4xix4kijr1sv9vn9a5yq-openfpgaloader-1.1.1/bin/openFPGALoader -c ft232 PATH/TO/NAME.bit     # expect: done 1
```
After a power-off the card is blank. A USB write error part-way once cleared on a second try (*measured*, 71 %).

Other checks of the card (older scripts, still valid): `shared_ram_check_v1.py` (shared RAM of a block), `far_ram_check_v1.py` (the two far-RAM banks at 0x2000 and 0x8000), and the ladder in `LADDER.md`.

## 6. Running jobs

### 6.1 Add jobs

```
add vsum 1 2 3 4               # kind, then data (numbers; hex is ok)
add vmax seq 5 80 3            # seq START COUNT STEP: 5, 8, 11 ... 80 numbers
add vxor 1 2 3 arg=255         # arg = one extra 32-bit number the program may read
add vsum 1 2 3 lw=5            # width for this job; lw=auto lets the host choose
add vsum 1 2 3 crit            # put it in the critical queue
show                           # the jobs and the answers they should give (computed on your PC)
```
The expected answer is shown the moment you add a job; it is computed by Python (or by the instruction-set simulator, chapter 8), independent of the card.

Other job commands: `list`, `remove N`, `dup N [TIMES]`, `clear`, `new` (also forgets registered programs), `save FILE.json`, `open FILE.json`.

### 6.2 Job kinds that exist

| group | kinds |
|---|---|
| built in | `vsum` (total), `vscale`, `vstress` |
| library (come in by themselves) | `crc32`, `vgain`, `vmax`, `vprefix` (running total), `vmin`, `vxor`, `vcount` |
| yours | made with `make` (no program to write) or `register` (your own assembly). Chapter 7 and 8 |

The unmixing program (`unmix_pat_v2.s` to `unmix_pat_v4.s`, 16 and 64 points) is a job kind of a different sort: it is not run with `add` and `run`; its own driver `unmix_flow_v7.py` plans, loads and runs it (6.6).

`programs` lists what is available. More kinds exist in `programs/` for the newer builds (for example `vmulhu`, `vbyte`, `vbswap`, `vmis`, `vdivc`); which of them can run depends on the build (the shell takes the multiply unit and narrow loads from `use` / `load`).

### 6.3 Plan and run

```
set blocks 8       # (use already sets it from the build)
set lw 5           # width for every job: 0..5, auto, or none (each job keeps its own); the shell's own help line still says 0..4, lw 5 has been accepted since #1696
plan               # what the host will do, no card needed
run                # runs on the card, then checks every answer
```
`run` prints the batches and submit order, the far-RAM load ("loaded 10160 words into far RAM in 2.1 s"), "all 2 blocks finished in 0.55 s", per block the steps and clocks, then `N of N jobs correct`, then the comparison job by job (`MATCH` or `DIFFERENT`). The answers are written to `shell_results.json` (setting `out`). `check RESULT.json` compares a result file again later. Right after a run, `trap` reads why a job stopped (cause number, meaning, address) and `usage` reads which slices the run held and for how many clocks.

**Reading the numbers.** The card runs at 50 MHz, so 50,000 clocks = 1 ms. "Slowest block" is the clock count of the block that took longest, which decides the run time. *Measured (#1540, on `hk8s32u32n1i1024`):* eight jobs (the ladder-6 set) went from 87.6k to 6.5k clocks on the slowest block from `lw 0` to `lw 5`, about 13.4 times, repeating within 0.03 % at lw 0 and 0.4 % at lw 5. The first run after a load can be slower; compare repeats with repeats.

### 6.4 Many jobs, big data, and designs larger than the card

| need | command | what happens |
|---|---|---|
| many similar jobs | `many N KIND seq START COUNT STEP [stride=K] [arg=] [lw=] [crit]` | adds N jobs at once, validated once (1000 jobs in seconds) |
| one data set longer than one job can hold (about 247 words) | `addbig KIND DATA [chunk=N] [combine=RULE]` | cut into piece-jobs; `run` puts the answers back together and checks the whole. Totals (sum, min, max, xor, or, and) are totalled again; `vprefix` carries the running sum; `crc32` and recipes with diff or prefix cannot be split |
| more than the far RAM holds in one run | nothing extra: `run` does it | the front end cuts the design into **waves**, runs them one after another and merges the answers. `waves` shows the plan without the card |
| a job that needs an earlier job's answer | `add KIND from=J argfrom=J` | a **pipeline**: J must be an earlier job; its card answer feeds this job's data (`from`) or `arg` (`argfrom`); each stage is its own wave |

**Programs larger than 128 code words** need `set imem` (or `use` of a build with more): the shell checks every program against the code store and refuses one that does not fit, with the sizes ("code needs 132 words, the store has 128", #1715). *Measured:* the 127-word `wb_heavy7` (made with `make wb_heavy7 mul arg mul arg mul arg mul arg mul arg mul arg mul arg then sum`; 132 words with the library multiply, 127 after `use` of a build with a multiply unit, #1717) ran 200 of 200 (#1716), 500 of 500 (#1718) and 100 of 100 (#1722) correct on `ht2s8u32n2i1024`.

| run on `ht2s8u32n2i1024` | jobs | clocks per block | run | far-RAM load |
|---|---|---|---|---|
| `window_run_medium_v3.score` | 100 | 21.88 M / 21.70 M (437.6 / 434.0 ms) | 0.55 s | 10,160 words, 2.1 s |
| `window_run_medium_v2.score` (one list doubled) | 200 | 43.76 M / 43.40 M | 0.94 s | 20,320 words, 3.6 s |
| `window_run_big_v3.score` | 500 | 109.40 M / 108.49 M | 2.27 s | 50,800 words, 5.2 s |

Time per job per block is constant (about 434,000 to 438,000 clocks) from 50 to 250 jobs per block, and block 0 is about 0.8 % slower than block 1. The far-RAM load time is **not** proportional to the words (4,840, 5,640 and 9,770 words a second in the three runs; no law found, #1722).

*Measured (#1548):* 300 jobs of `vsum` over 40 words, with far RAM held to 12,288 words on purpose, ran as 7 waves (43 x 6 + 42 jobs): 300 of 300 correct. A three-stage pipeline (sum of 1 to 100 = 5050, scaled by 3 = 10101, summed again = 10101): 3 of 3 correct, each stage fed the card's own answer. Today a stage can read **one** earlier job, and at most about 247 words.

*Not yet measured:* a design that really exceeds the card's far RAM (the automatic halving path), and a stage that reads several jobs.

### 6.5 Batch files

A batch is a text file of the same commands you type. One per line, or separated by `;`; `#` starts a comment. It stops at the first error unless you add `continue`; at the end it lists every run (jobs correct, slowest block, `lw`, waves).

```
use hk8s32u32n1i1024
open ladder_6_eight_jobs.json
set lw 0
run
set lw 5
run
```
Run it with `batch FILE [continue]` in the shell or the window's prompt; in the window also the **Batch box**. From the command line: `python3 score_shell_v10.py -f FILE.score` (exit code 1 on an error; `-k` goes on after errors; `-c "cmd; cmd"` runs commands given on the line). A batch may call another batch (4 deep). Examples: `batches/ladder6_compare.score`, `batches/waves_demo.score`.

### 6.6 A big job cut into units: the unmixing flow

*Measured (#1871 to #1885).* The first large, real job on the card: unmixing 800 mixtures of 64 points against 3 known patterns (D. Mirauta's thesis, the known-basis step only). It ran correctly, every answer equal to a plain-Python reference, in 54.9 s wall (40.5 s on the card) on `ht4s8u32n2i1024d8192j128`. It shows that a job far bigger than one wait or one window can run, not that the card is fast: his GPU does one such pass in about 0.1 to 0.15 s (#1885, read by eye from his figure).

How it is done, in short: each mixture is one job per round; a job is a **unit** of at most `cap` cost evaluations that leaves its whole 14-word **state** in its output; the card's own script saves the state to far RAM and loads it for the next round; if mixtures are left, the host runs the same scripts again (a **pass**); a set too big for far RAM goes in **groups**. Products use the build's multiply unit (guide, 6.6).

```
nix shell nixpkgs#openocd --command python3 unmix_flow_v7.py --build ht4s8u32n2i1024d8192j128 --M 800 --blocks 4 --data-base auto
```
Needs an `hm`..`ht` build; `unmix_flow_v6.py` is the same without the unit. The flags (`--M --blocks --preset --cap --rounds --passes --seed --data-base --group-size --rewrite-scripts --text`), the output fields, the seven flow versions, the integer limits, the measured table, the tests, the failure messages and the recipe for making your own big job are all in `UNMIX_FLOW_GUIDE_v1.md`. Exit code 0 = every mixture finished and equal to the Python answer, 1 = wrong or unfinished, 2 = could not run.

### 6.7 Import: data files into numbers

The command `import` (shell v48 and later) reads a data file or a folder through a saved **recipe**, or applies a batch of job commands to one column or row of a file. Short form: `import RECIPE SOURCE [preview] [save FILE]` and `import BATCH.score DATAFILE (column C | row R | bytes) [dry]`. The Import editor (the **Import editor** button of the window, or `editor/import_editor_v1.html`) builds and tests a recipe by clicking. The full explanation, with the recipe format, the action library and the checking tools, is `IMPORT_GUIDE_v1.md`.

*Measured:* on Alan's 31 usable PXRD scans the recipe `pxrd_4_21_v1` gives patterns identical to the code the blind-unmixing runs used (difference 0, #1917). *Not joined yet:* the unmixing flow (6.6) still loads its `.xy` files itself and does not read the recipe's saved output; `run` after `import` works only for a recipe whose output is commands, and that has not been tried on the card.

---

## 7. Making a new kind with no program: `make`

```
make bump add 5 xor arg shl 1 then sum
make flip not
make top16 shr 16 then max
```
Steps: `add sub xor and or shl shr not`, each with a number or `arg`; `mul` also works as a step (`wb_heavy7` is made with it, #1716), although the shell's help line does not list it; an optional ending `then sum|xor|or|and|min|max`. `make` writes the assembly program and its Python answer, checks both on the instruction-set simulator, and keeps the kind in `programs/made/` for later sessions. **A made kind is never changed: use a new name.** `code KIND` shows the assembly of any made, library or registered kind.

## 8. Your own program (the language)

The language is **RV32I assembly**, the plain 32-bit RISC-V integer instructions. There is no compiler on the card side: you write assembly (or copy a library program and change a few lines). *Read* from `PROGRAMS.md`; the full guide with a line-by-line example is there.

### 8.1 The shape of every program

| part | what | you change it? |
|---|---|---|
| 1. `push ra` | saves the way back | no |
| 2. `call lib_io_in` | gives `a0` = byte address of your inputs, `a1` = how many | no |
| 3. `call lib_io_out` | gives `a0` = where answers go, `a1` = how many fit | no |
| 4. the loop | takes inputs one at a time | **yes: your idea** |
| 5. `call lib_io_done` (or `lib_io_fail`), `pop ra`, `ret` | reports finished OK (or refused) | no |

`programs/template.s` is the empty version; `programs/vmax.s` is a real one; `vmin.s` was made from `vmax.s` by changing three lines.

### 8.2 The rules

- RV32I only: add, sub, and, or, xor, shifts, compare, branches, `lw`, `sw`, plus what the build's level adds (table below). **No multiply or divide instruction** (the core traps on them). To multiply, `call lib_mul32` (`a0 = a0 * a1`, low 32 bits; changes only `a0 a1 t0 t1`): by shift and add on a build without a multiply unit, and by the hardware unit on a build that has one (level 1 and up; about 14 times faster per word in a loop on `hm4s16u16n1i1024`, #1586). The shell picks the right one from `use` / `load` (setting `mul-units`). `lib_mulhu32` gives the high 32 bits (level 2 and up uses the unit, below that shift and add). Divide is still done by hand; dividing by a constant with one multiply was tested on the host (#1590). The full instruction list is in 8.5.
- **Word loads and stores on every build.** The level adds more: byte and halfword loads (`lb lh lbu lhu`) from level 3 (on fused jobs from level 4); byte and halfword stores (`sb`, `sh`, through the byte-store unit; the assembler expands them and they clobber `t0` and `t1`) from level 3. An odd `lh`, `lhu` or `sh` traps with cause 6 on level 5 and 6 builds. Setting `narrow-loads` tells the host the card has them (`use` sets it).
- Touch only your window (inputs and outputs) and your own small stack (16 words by default). Anything else is a trap on the card.
- Keep your values in `t2..t6` and `a2..a7`: the four library calls change only `t0 t1 a0 a1`.
- All programs of one batch together fit in the code store (128 words by default including the library; **1024 on the `i1024` builds**, set by `use`; the shell checks programs against `set imem`, #1715).
- `main` ends with `ret`, returning 1 in `a0` for ok. Error codes are 2 and above (2 = output area too small).
- The job's extra number `arg` is read with `li t0,0x10000` then `lw t5,24(t0)`.
- `lib_io_done` takes the number of output words you produced in `a0`.

### 8.3 Register a program

```
register vmin programs/vmin.s expect=programs.examples_v2:vmin_ref out=1
```
`expect=` names a Python function that computes the right answer (`expect=iss` means: check only that the card did what the instructions say, which proves the card is right but not that your idea is). `out=` = how many answer words to reserve (a number, or `same`). It is checked at once: it assembles, fits the code store, runs on the instruction-set simulator, finishes with status 1 and agrees with your Python answer. A program that breaks a rule is refused with a message before it reaches the card.

In a job file:
```json
{"programs": [{"name": "vmin", "source": "programs/vmin.s",
               "expect": "programs.examples_v2:vmin_ref", "out": 1}],
 "jobs": [{"kind": "vmin", "inputs": [900, 42, 17000, 42, 5]}]}
```

### 8.4 The instruction-set simulator (`jobiss.py`)

The host has a Python simulator that runs one job instruction by instruction against its window, the way the card does. It is the independent reference for programs without a Python answer, and an early bug catcher: a load or store outside the window, a fetch outside the code region, a runaway loop (over 2,000,000 steps) are traps. It models the multiply unit, the high half, the byte-store unit and the narrow loads when the chosen build has them (`jobiss_v3`, installed from `use` / `load`: read from the code, #1598), and does **not** model divide. It checks that a program does what *the instructions say*, not what you *meant*: a wrong program that the simulator and the card run the same way still passes.

---

### 8.5 The instruction list (from the RTL, checked by running it)

> **Newer builds.** The list below is for the core of `hk` and `hm`. The lines from `hq` on (dispatcher `sc_sys_v27` and later, core `uc_core_v2w`) also run the byte and halfword LOADS `lb lh lbu lhu`, have `lib_mulhu32`, and from `hp` `sb` / `sh` through the byte-store unit; they have run on the card (`hp` #1601 to #1604, `hr` #1610, `hs` #1616, `ht` #1693 on). `HP_BUILD_v1.md` still says "nothing has been built or run on a card yet": that file is out of date. I did not re-run the 439-case instruction test on the newer cores for this manual.


Read from the core (`uc_core_v2v.v`) and checked with `test_isa_v1.py` (ledger #1587): 439 cases run on the pool simulation, every legal instruction with edge operands against an answer computed from the RISC-V definition, at no fusion (lw 0) and in the fusion unit's lanes (lw 2), all correct. The refused instructions listed below were run too (not every encoding of every refused class) and each one stops the task with the trap flag set.

| Group | Runs on the core | Notes |
|---|---|---|
| Upper immediate | `lui`, `auipc` | |
| Jumps | `jal`, `jalr` | `jalr` only with funct3 = 0; the lowest bit of the target is cleared |
| Branches | `beq bne blt bge bltu bgeu` | |
| Memory | `lw`, `sw` | word access only (private data and the shared window) |
| Immediate arithmetic | `addi slti sltiu xori ori andi slli srli srai` | |
| Register arithmetic | `add sub sll slt sltu xor srl sra or and` | shift amounts use the low 5 bits |
| Stop | any `SYSTEM` instruction (`ebreak`, `ecall`, the CSR instructions) | all simply stop the task, with no trap; the core does not tell them apart |

**Traps (not available):** `lb lh lbu lhu sb sh` (byte and halfword access); `mul mulh mulhsu mulhu div divu rem remu` (RV32M: all eight share the funct7 = 1 encoding the core refuses; `mul mulh div rem` were run); `fence`; the atomic, floating-point and custom opcodes; any shift or R-type encoding with a wrong funct7. Versus RV32I the core therefore lacks the six byte/halfword memory instructions and `fence`, and it treats `ecall`, `ebreak` and the CSR instructions as the same stop. There is no RV32M and no RV32C. Multiply is a library call or the hardware unit (8.2); divide has no help yet.

## 9. The window (browser)

`scwin_v38.py` is the shell (v49) with panels (default port 8766, read from the file). The prompt takes the same commands; the line is coloured as you type, **Tab** completes, **Up/Down** is the history. Pasting several commands at once sends them one line at a time. The page has these panels:

| panel | shows |
|---|---|
| **Prompt** | the shell |
| **Builds** | the store's builds with fit and timing; buttons `use` and `load` type the same commands as the prompt, so every check applies; the chosen build first (v26 and later skip builds of other boards) |
| **Cores** | one row per block asked for, one square per slice, always the same size. Dark = idle, yellow = taken and waiting, green = running, dim green = was in use during the run, red = sequencer error. Fused cores touch. The bar at the left of a row is green when that block ran steps in the last run |
| **Jobs** | the jobs with their expected answers and verdicts |
| **Plan and last run** | the batches of the plan and the last run |
| **Settings** | the settings, and a `Settings...` popout with one row per setting |

The header has two buttons: **Job editor** (opens `/editor`) and **Import editor** (opens `/editor/import`, section 6.7), each in a second window. Plus the **Batch box** ("Batch: design and run in one go": a collapsible text area, "run batch", a keep-going tick, a file chooser).

**What the Cores panel can and cannot show over JTAG.** A square turns green only if a status check catches that core busy. A status read takes 3 to 9 ms over JTAG and the first one lands about 22 to 24 ms after the start, but short runs finish in 0.14 to 0.43 ms, so nothing is caught (*measured*, #1548: "polls that found it busy: 0"). The panel therefore shows every square of a block that ran steps as "used" after the run. That is block-level knowledge: it does not say which cores did the work. **For the slice-level picture use `usage` (shell) right after the run:** it reads from the card for how many clocks each slice was marked busy, so a fused run shows its group (*measured*, #1687, #1688, #1696; "busy" means marked busy by the dispatcher, not that every slice computes, since only the leader slice fetches and holds registers, read #1689, #1713). *Not seen by me in a browser:* the panels, the "used" squares and the settings popout (state and page-text tests only).

---

## 10. Settings

`settings` lists them; `set NAME VALUE` changes one. `use BUILD` sets the build's own values (blocks, slices, unit-lw, imem, narrow-loads, mul-units). This table is generated from the shell's own table (`S.SETTINGS` of `score_shell_v49.py`; checked on 8 Dec: the 19 setting names in the table are exactly the 19 of the shell, the wording and defaults were not re-checked), so the defaults and wording are the shell's; note that the help text of `lw` still says 0..4 although 0..5 is accepted (#1696).

| name | default | meaning |
|---|---|---|
| `blocks` | `1` | how many blocks of the card to use |
| `lw` | `None` | width for every job: 0..5 (2**lw slices fused), auto, or none (each job keeps its own) |
| `order` | `auto` | submit order inside a batch: auto, kind or width |
| `profile` | `None` | card profile (sc_calibrate_v1) for auto width, or none |
| `estimate` | `False` | on: choose a width per job from its length (needs profile and lw auto) |
| `margin` | `0.1` | the estimate keeps a mix of widths only if it beats the best single width by this much |
| `dsh` | `None` | shared RAM words per block of the build: none = ask the card on run (256 for plan); set it to plan for a bigger build |
| `far-words` | `None` | far RAM words (65536 on the block-RAM card build): set it to plan for a DDR3 build |
| `slices` | `None` | slices per block (only for plan with auto width; a real run asks the board) |
| `loader` | `None` | path of the openFPGALoader program; none = the nix one proven on this card, else the one on PATH |
| `imem` | `None` | code words per block of the build (the build store sets it with `use`; none = the planner assumes 128) |
| `fused-split` | `True` | on: a batch never holds more fused jobs than the build has fusion units per block (the n of its name), unless an unfused job in it is as costly as the extra fused job; the rest run in later batches. off: all start together as before (v25) |
| `unit-lw` | `None` | log2 of the lanes of a fusion unit on the loaded build (3 on the 2x8) |
| `narrow-loads` | `False` | on: the card has byte and halfword loads (lb lh lbu lhu); for a card with no build record, e.g. the Tang (ledger #1633). `use` / `load` of a build sets it from the build |
| `mul-units` | `0` | multiply units per block of the card (0 = none, jobs use the library); for a card with no build record. `use` / `load` sets it from the build |
| `linkcheck` | `True` | on: before run (and load, card) check the USB adapter and ping the card, and explain link failures in plain words; off: skip the checks |
| `openocd` | `None` | path of the openocd program to use (saved for next time); none = your saved path, SCORE_OPENOCD, the nix build proven on this card, then PATH |
| `port` | `jtag` | the link to the card: jtag, or a serial device |
| `out` | `shell_results.json` | where run writes the results |

---

## 11. Where the "interpreter" stands

Today there are three things that could be called an interpreter; none runs a high-level language.

1. **The instruction-set simulator** (`jobiss.py`, chapter 8.4): runs RV32I job programs on the host as the independent check. Built and used on every `register` and `make`.
2. **The host's expected-answer layer** (`Task.expected()`, per-kind Python functions): the reference for built-in and library kinds.
3. **`make` recipes** (chapter 7): a tiny step language (`add 5 xor arg shl 1 then sum`) that is turned into assembly. This is the nearest thing to a higher-level language that exists.

Not built (a plan only): an interpreter or compiler that takes a higher-level description and produces job programs, windows and stages itself. If you pursue it, the natural first step is to grow the recipe language of `make` (more steps, conditions, loops over windows) and let it emit `from=` pipelines, because the shell already runs those on the card (#1548). That is a suggestion, not a design.

---

## 12. Limits and what a failure looks like

| limit | value | what you see |
|---|---|---|
| code store per block | 128 words default; up to 1024 on `i1024` builds (with `use` or `set imem`) | a program that does not fit is refused at `register` / `make` / `plan`, with its size. Measured: 127 words in a 256-word store (#1716) |
| shared RAM per block | 256 words (`dsh`) by default; 8,192 on the `d8192` builds | a job's window = header + inputs + outputs; about 247 data words at 256; the plan shows "shared 245/256 words" per batch. The unmixing job at 64 points has a 996-word window, so 8 jobs fit in 8,192 (6.6) |
| longest wait of one script | a 16-bit count of 1,024-clock ticks: at most 1.34 s at 50 MHz | `error 6: a WAIT timed out`. Cut the work into units shorter than that (6.6; found #1869) |
| far RAM | 65,536 words (16-bit far addresses); the blocks share it | "far-RAM area ends" from the planner: the front end then runs waves |
| jobs per batch | up to 16; fewer when the code store or shared RAM fills | the host packs automatically (5 jobs of `wb_heavy7` per batch in #1722) |
| widths | `lw` 0..5 (unit 32 lanes); `lw 5` needs a build with a 32-lane unit; on level 6 a job may ask for more lanes than the block has slices | the host refuses a width the build cannot give (checked against the board); a level 5 or lower build refuses a plan that needs more slices than a block has |
| fused jobs at once | blocks x units per block (level 6) | `fused-split` cuts a batch; extra fused jobs run in later batches |
| blocks | 8 on the biggest builds (`hk`, `hp`, `hr`, `hs` 8 x 32); 2 on most `ht` builds measured; 4 on `ht4s8u32n2i1024d8192j128` | `blocks` must not exceed what the card has (the label says) |
| LUTs | 298,600 on the card; 80 % is the working target | `pick` / `build` say whether a size fits |

Failure signs: `DIFFERENT` on a job (answer wrong); a program status code 2 or above (refused or output too small); `status 0 n_out 0` on a job that trapped (read `trap`); a wave refused with the far-RAM message (halved and retried); `load` refusing because timing failed or the board does not match the build; the link messages of chapter 5 (adapter dropped, wrong marker 0xf, board did not answer): reseat the header board and the USB lead, try another USB port, `card`, and `load` again if the card was powered off. The old failures of this project were silent wrong answers from the wrong build line (`hd` built in Vivado: every shared-RAM read returned 0) and a unit that got one instruction per S clocks. If a result is wrong: reload the build, run `first-read`, run the one-job ladder, then bisect.

Known open items (see `S_CORE_TODO.md`): a design that really exceeds the card; a stage that reads several jobs; per-wave timing; the Plan panel during waves; keeping earlier waves' answers on disk if a wave fails; the cut rule and slice groups (to-do B); a test of the level 6 size estimate (builds `ht4s8u32n1` and `n2`); why the far-RAM load time is not proportional to the words; fused blocks (to-do H); scale tests T1 to T10 (`USAGE_MANUAL_AND_SCALE_TESTS_PLAN_v1.md`).

---

## 13. JTAG now, PCIe later

**The USB adapter drops (measured 7 to 8 Dec, #1912 to #1915).** A one-hour soak (`scale_t7_v3.py --minutes 60`) on `ht4s8u32n2i1024d8192j128` gave 889 runs, **32,544 of 32,544 jobs correct, no wrong answer**, probe clocks steady (393,536 to 393,542 slowest-block clocks, spread 0.002 %). Five runs gave no answer (runs 495, 534, 599, 636, 674, never two together), all with `LinkError: unexpected drscan answer ... jtag execute failed`. The PC's kernel log shows the Kintex adapter (Digilent, FT232H) itself disconnecting from USB and re-appearing: 9 times between 00:18 and 00:33 during the soak, and **81 times from 00:33 to 08:13 with nothing running**, still going at 08:45. Other USB devices on the PC stayed up, no power or over-current line was logged, USB power saving was off, and the adapter sits straight on the PC's root hub. So it is the adapter, its lead, the PC's port or the card's supply, not the S-Core design and not JTAG speed. **The cause is not known** and nothing has been swapped yet (planned: another lead, another port, another computer; one change at a time, 30 to 60 minutes each). Alan's idea is that the box overheats under sustained use (it is made for bursts of programming; the real data path is meant to be PCIe) and that the PC, old and in poor condition when he got it, may be a cause too; neither is tested, and the drops continuing for hours with nothing running do not fit simple overheating. The shell and the soak recover from a drop (the link check retries, the soak closes the links and goes on), so ordinary use is not blocked; long soaks are what suffer. The earlier 4-block soaks that lost 12 % of their runs (#1780, #1781) may have been the same fault; that is not shown.

**JTAG and PCIe.**
Everything above goes over JTAG. *Measured over JTAG:* the card computes a 43-job wave in 0.43 ms (#1548); a status read takes 3 to 9 ms; loading far RAM took 2.1 s for 10,160 words and 5.2 s for 50,800 (#1722, #1718), against 0.55 s and 2.27 s of computing for the same runs. So the host time of a big design is dominated by the cable, not the card. A PCIe link (a new PC and card) would change that: far-RAM loads and status reads would be much faster, so waves would cost almost nothing and polls could catch cores running. The plan, wave splitting, stage feeding and checking all happen on the PC side; whether a PCIe access can sit behind the same calls is **not yet checked**, and nothing in the S-Core code talks to the card by PCIe today.

**Alan's position (1 Dec 2026, #1721):** this JTAG line, with the `ht` builds at the front, is the stage we are at. The older models and this line are to be revisited when, and if, he has a working full tower PC; then all the builds can move to PCIe and be tested properly. Until then nothing is planned or designed for PCIe: it depends on hardware that does not exist yet.

---

## 14. File map

The full numbered list, both folders, is `FILE_MAP_v2.md` (regenerated 8 Dec by `make_file_map_v1.py`). On 8 Dec (#1921) 154 older versions moved to `archive/`; a file named in this table that is not in `s-core/` any more (for example `score_build_v4.py`) is there, and the newest of each family is in the map. The files this manual relies on (current line, 1 Dec 2026):

| file | what |
|---|---|
| `score_shell_v49.py`, `SHELL_v49.md`, `test_score_shell_v49_2.py` | the shell and its generated command list (`--write-help`); the test file `test_score_shell_v49.py` fails on a PC where `/dev/ttyUSB1` exists, v49_2 does not (#1909) |
| `import_engine_v1.py`, `import_shell_v2.py`, `recipes/`, `batches/import_sum_v1.score`, `editor/import_editor_v1.html`, `compare_import_v1.py`, `scan_distance_v1.py`, `IMPORT_GUIDE_v1.md` | the import (6.7) |
| `scale_t1_t2_v5.py`, `scale_t3_whole_v1.py`, `scale_t5_t6_v7.py`, `scale_t7_v3.py`, `scale_t8_v2.py`, `scale_t9_v2.py`, `scale_t10_v2.py` | the scale tests T1 to T10 (run with `SCORE_JTAG_K=128` and `--blocks 4 --build ht4s8u32n2i1024d8192j128`) |
| `scwin_v38.py`, `test_scwin_v38.py` | the browser window (v38 runs shell v49 and has the Import editor button) |
| `score_pick_v6.py`, `score_build_v4.py` | the picker (legal sizes, size estimate with trust labels) and the `build` runner |
| `score_store_v4.py`, `score_names_v1.py`, `score_targets_v1.py` | the build store, your own names for builds, board limits |
| `openocd_path_v1.py`, `link_check_v2.py`, `card_label_v1.py` | the openocd choice, the link check, the label in the card's far RAM and the block-count probe |
| `scwaves_v1.py` (and later), `scblocks_v7.py`, `scbatch_v3.py`, `jobcomp_v5.py`, `jobmaker_v3.py` | the host chain: waves, jobs, batches, scripts, the cut rule, job lists |
| `jobiss_v3.py`, `jobio_ext_v2.py` | the instruction-set simulator and its build-dependent extension |
| `programs/` (`*.s`, `made/`) | job programs: template, library, made kinds |
| `k7/` | builds: `make_mb_v19.py`, `stage_mb_v17.sh`, `run_builds_v1.sh`, `vivado/run_vivado_v5.tcl`, manifests |
| `make_manifest_v7.py`, `targets_v1.json`, `builds_measured_v1.json` | size model, board profiles, measured numbers |
| `bigrun_v3.py`, `window_run_medium_v3.score`, `window_run_big_v3.score` | the 100- and 500-job runs |
| `unmix_flow_v7.py` (v1 to v6 kept), `programs/unmix_pat_v4.s`, `programs/examples_v13.py`, `unmix_ref_v1.py`, `test_unmix_flow_v7.py`, `test_unmix_pat_v4.py`, `UNMIX_FLOW_GUIDE_v1.md` | the unmixing flow (6.6) |
| `LADDER.md`, `PROGRAMS.md`, `BATCH_FORMAT.md`, `K7_BUILDS_AND_LOADING_v1.md`, `README.md` | the older guides (read them for detail; `HP_BUILD_v1.md` is out of date, see 8.5) |
| `S_CORE_TODO.md`, `../current/latest.md`, `../points/` | to-do, live state, the append-only ledger |
| `archive/` | superseded files (restore with `git mv`; they import their siblings by plain name, so they do not run from there) |

**Standing conventions of the project.** Proven files are never edited: a new version is a clone with the number incremented. The ledger (`points/`) is numbered and append-only. Measurements beat claims: a result is logged with where it came from. Predictions are written before a build or a run.

---

## 15. What this draft has not been checked against

**Added in v4 (8 Dec):** the shell v49 and window v38 changes were tried on the card by Alan only as far as `card` and the window opening (#1910); the line "ht4s8u32n2i1024d8192j128" in 4.3 has no LUT figure because it is not in `builds_measured_v1.json`; chapters 6.7 and 13 were written from the ledger (#1901 to #1919) and have not been read through by Alan; chapters 1 to 12 other than the lines above are v3's text and were not re-checked against the current files in this version (the older shell numbers in them, for example v39 or v36 in running text, may remain).

**Added in v3 (7 Dec):** chapter 6.6, the `d` and `j` suffixes in 4.1 and the two rows of chapter 12 were written from the unmixing runs, the ledger (#1871 to #1885) and `k7/make_mb_v21.py`; they have not been read through by Alan. The wait limit of 1.34 s and the 135 to 155 clocks a step are the figures of those runs (an estimate for other programs).

It was written on 1 Dec 2026 from the files, the shell's own tables, the ledger and the card runs pasted that day. It has not been read through by Alan. Specifically: the build commands in 4.4 are the ones the picker prints for `ht2s8u32n2i1024`; I did not re-run this exact text; the window (chapter 9) was not looked at in a browser by me; cause 7 (5, 4.2) was not checked on the card; the 439-case instruction test of 8.5 was run on the `hk` core only; the level 6 size estimate (4.4) has no independent test yet; `hq` has no build. Chapter 13 is a position and a view of what would change, not a measurement.
