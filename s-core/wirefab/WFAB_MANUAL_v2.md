# wfab: the wirefab build command line, manual (v2, ledger #2016, 15 Dec 2026; v1 text below plus the general grids)

`wfab_cli_v2.py` makes, names, sizes, loads and tests wirefab builds for the Tang Nano 20K, and keeps a full record of each build that the preloader and the loader (the next programs) will read.
The in-program help is `help` (text in `wfab_help_v2.txt`); this is the long version.

**Contents:** 1 What it is · 2 What works today and what does not · 3 Install and start · 4 The ideas (target, type, cells, ratio, 80 %, names) · 5 The commands · 6 The id inside the design · 7 The store and the record · 8 For the preloader and the loader · 9 Sizes · 10 A worked session · 11 Trouble · 12 Files and versions · 13 Honest limits

---

## 1 What it is

The wirefab is the self-assembling fabric of 1-bit hex cells (S-Core offshoot, ledger #1966 onward). Until now each Tang build was made by running `tang/gen_tang_v1.py N`, then `tang/build_wfmult_v1.sh`, then `tang/run_wfmult_v1.sh`, by hand, and a bitstream did not say what it was. `wfab` puts one front on that, in the shape of the S-Core shell (`target`, `plan` like `pick`, `build`, `builds`, `card`):

* you give a **target** card, a **type** (`mult` or `general`), for general a **ratio** of compute cells to wire cells, and a number of **cells**;
* it **sizes** the design against the card and the 80 % working target, and says so before it builds;
* it makes a **build name** and a **date** and puts both **into the design**: the card, asked with the serial command `I`, answers with its design name, build date, type, size;
* it keeps the whole build in a folder (the store): sources, simulation, place and route report, the bitstream, and one JSON **record** with the layout, so a loader that reads the id from a card can look up everything about the loaded design.

## 2 What works today and what does not

| | pure multiplier (`mult`) | general grid (`general`) |
|---|---|---|
| plan (size against the card) | yes, Tang; measured at 4, 8, 16 bits | yes: `map` / `plan general NAME` per cell kind (Tang); the old `cells= ratio=` estimate also remains |
| build (generate, simulate, place and route, bitstream) | **yes**, Tang, 2 to 16 bits | **yes (v2, #2016)**: from a word map or a preset (section 14): generate, place and route, bitstream, record. No simulation step inside `build` yet |
| load, card test, read the id | yes (Tang) | load yes; `test` for the presets (plugboard test, multiplier test) and `test NAME sim` for plugboards; `id` not tried |

The Kintex card is plan-only: there is no wirefab build flow for it.

## 3 Install and start

Needs on the machine that builds: Python 3, `yosys`, `nextpnr-himbaechel-gowin` (the native one or `yowasp-nextpnr-himbaechel-gowin`), `gowin_pack` (apycula; `pip install apycula yowasp-nextpnr-himbaechel-gowin`), `openFPGALoader` (to load), `iverilog` (only for `sim`). Nothing else; no Vivado. The card test needs the Tang plugged in (its second serial port, usually `/dev/ttyUSB1`).

```
cd ~/Imago-Unicell-score/s-core/wirefab
python3 wfab_cli_v2.py                    # interactive: wfab> then a command; help lists them; quit leaves
python3 wfab_cli_v2.py plan mult bits=16  # one command and exit (exit code 1 after an error)
python3 wfab_cli_v2.py selftest           # no card, no tools: checks the numbers and the id
```

The store (where builds go) is `~/wfab_builds`, or the environment variable `WFAB_STORE`, or `store=DIR` on any command.

## 4 The ideas

**Target.** The card. The list is `s-core/targets_v1.json` (the file the S-Core shell reads): the Kintex-7 XC7K480T card and the Tang Nano 20K, each with its LUT count, kind, clock and `target_fraction` 0.8. `target=tang` (default), `target=kintex`.

**Type.** `mult` is the bit-serial n x n multiplier of ledger #1973 (the one that ran on your card at 4, 8 and 16 bits): n-1 compute cells holding the adders, n sources that feed the shifted copies of x, one sink, placed on n + 2 cells, each cell the two-bank mutable cell `wf_mut2_v7` with the registered ready. `general` is a grid made of compute cells and wire cells.

**Cells and ratio.** For `mult` the cell count is fixed by the size: cells = bits + 2 (`bits=16` or `cells=18`). For `general` you give `cells=C` and `ratio=COMPUTE:WIRE`: `ratio=1:2` is the 1-in-3 layout (one compute cell, two wire cells); C is split by rounding, so 54 cells at 1:2 = 18 compute + 36 wire. The compute cell is the combined cell (core and I/O role, chosen at load); the wire cell is the plain two-bank wire cell.

**The 80 % rule.** Your rule: keep builds under 80 % of the card because above that the router struggles. `plan` and `build` say *fits within the 80 % working target*, *OVER the 80 % working target* (then `build` needs `force`) or *does NOT fit*.

**Names.** Two, on purpose.
* The **build name** is shape + date: `wfm16_20261214` (a 16 x 16 multiplier built on 14 Dec 2026); the same shape on the same day again gets `_2`, `_3`. It is the folder name in the store. The shape for a multiplier is `wfm<bits>`.
* The **design name** is what is stored inside the bitstream: `name=` at build time (1 to 16 printable ASCII characters), default the shape. It is the key a loader gets from the card.
The date is built into the bitstream too, as the clock of the machine that built it (`date=YYYYMMDD` overrides, for repeat builds).

## 5 The commands

Everything accepts `store=DIR`; the card commands accept `port=/dev/ttyUSBn` (default: the last `/dev/ttyUSB*`).

### `target`
Lists the cards, their LUT count and kind, clock, 80 % budget, the cell sizes used for planning, and what the CLI can do on each.
```
tang_nano_20k  Tang Nano 20K (Gowin GW2AR-18)
    20736 LUT4, 27 MHz clock, working target 80 % = 16588 LUT4; cell sizes used here: compute 550, wire 177 ...
    this CLI can plan and BUILD the pure multiplier (2 to 16 bits); general: plan only
```

### `plan` (also `pick`, `fit`)
```
plan mult bits=16                       plan mult cells=18
plan general cells=54 ratio=1:2         plan general cells=54 ratio=1:2 target=kintex
plan largest mult                       plan largest general ratio=1:2
```
Real outputs:
```
pure multiplier 16 x 16: 18 cells (15 compute cells ...), about 8991 LUT4 = 43.4 % of the Tang ... [measured]
  fits within the 80 % working target
general grid, ratio 1:2, 54 cells = 18 compute + 36 wire: about 16272 LUT4 = 78.5 % ... [sum of cell sizes, NOT built; loader, serial link and I/O logic not counted]
```
`plan largest mult` also says what the generator can build today (16 bits). A multiplier size that was built is marked *measured*; others are *estimate*, a straight line through the nearest two measured builds. General sizes are always sums of cell sizes and are not measured.

### `build`
```
build mult bits=16 [name=NAME] [note=TEXT] [sim] [force] [seed=N] [date=YYYYMMDD] [store=DIR]
```
Steps, in order, each printed: size and verdict (stops when over 80 % unless `force`); tools check (names what is missing); folder `<store>/<shape>_<date>`; generate (`tang/gen_tang_v2.py`, with the name and date in the Verilog); with `sim` the serial-level testbench in iverilog (about 15 s for 4 bits, 2 min for 8, about 10 min for 16; it must print PASS and the id line or nothing is built); place and route (`tang/build_wfmult_v2.sh`: yosys `synth_gowin -nowidelut`, nextpnr at 27 MHz, gowin_pack); then the record and the bitstream. A real run (4 bits, this machine, 1 min 17 s):
```
build wfm4_20261214: pure multiplier 4 x 4, 6 cells, design name 'Alan-test4', date 20261214, target Tang Nano 20K ...
  size before the build: about 2421 LUT4 = 11.7 % [estimate ...]; fits within the 80 % working target
  simulation: PASS, I reply I name=Alan-test4 date=20261214 type=1 n=4 cells=6 NB=0
  done: 2758 LUT4 of 20736 = 13 % (predicted 2421), Fmax 142.1 MHz (PASS at 27 MHz)
```
Not simulating is the default (it is slow for the big sizes); the line "not simulated in this run" is printed so it is on the screen, and the record says `simulated: null`. `build general ...` stops with the reason (section 2).

### `builds`
One line per build in the store: build name, design name, date, cells, LUT4 used (and percent), Fmax (nextpnr's static figure at the chosen seed, **not** a measurement), simulation result, bitstream yes/no, the last two card tests.

### `design NAME [--json]`
NAME is a build name, the start of one, or a design name. Prints the record in words: design name, date, type, bits, cells, cell module, every cell with position and roles, the header sequence in loader order, the placed and routed size, software commit, serial commands. `--json` prints the whole record, for a program (section 8).
```
  cell  1 at (q=3, r=4): core0, src3
  7 headers ...:  0:s0>c0a  1:s1>c0b  2:c0>c1a  3:s2>c1b  4:c1>c2a  5:s3>c2b  6:c2>k0
```
(`s0>c0a` = source 0 to core 0, port a; `c0>c1a` = core 0 to core 1 port a; `c2>k0` = core 2 to the sink.)

### `load NAME`
`openFPGALoader -b tangnano20k <bitstream>`: **SRAM only**, lost at power-off, never flash.

### `test NAME [quick]`
Loads, waits 4 s for the serial port, runs `tang/wfmult_host_v2.py` and prints its output: the id, 40 single products, the big test (every x with every y up to 8 bits; for 16 bits a spread of 65,536 products: x = i*4099, y = j*31, 64 x values by 1024 y values), then the same with a stalling sink at several rates. It records PASS or FAIL, date and time in the build's record, and keeps the output as `card_test_<date>_<n>.txt`. PASS means every check on the card passed; for 16 bits it is a sample of the 4.29 billion pairs, not a proof.

### `id`
Asks the card on the port for its id and looks it up:
```
card on /dev/ttyUSB1: Alan-test4  built 2026-12-14  pure multiplier  4 bits  6 cells
  matches build wfm4_20261214 in the store (`design wfm4_20261214` prints its layout and headers)
```
A bitstream built before `gen_tang_v2` (the 4, 8 and 16 bit builds of ledger #1982 to #1987) does not answer: "no id". The lookup is by design name and date; a build made on another machine is "not in the store".

### `selftest`
No card, no build tools: measured sizes, the 80 % budget, the general sums, the id bytes the generator writes, that the Verilog answers `I` with them, and that the record carries the layout and headers. Prints `RESULT: all passed`.

## 6 The id inside the design

The id is a constant of the generated Verilog (`board_top_wfmultN.v`, the line answering byte `0x49` = `I`), so it is in the bitstream and costs a few LUTs. The reply is 25 bytes, 8N1 at 115200:

| byte | meaning |
|---|---|
| 0 | `I` (0x49) |
| 1 to 16 | design name, ASCII, padded with zero bytes |
| 17 to 20 | build date as a 32-bit number YYYYMMDD, big endian (20261214 = 0x0135295E); 0 = none |
| 21 | type: 1 = pure multiplier (2 = general is reserved) |
| 22 | bits (n) |
| 23 | number of cells |
| 24 | NB (0: nodes on either layer) |

Example: `73656c6674657374 0000000000000000 0135295e 01 04 06 00` = name `selftest`, 14 Dec 2026, multiplier, 4 bits, 6 cells, NB 0. The other serial commands are unchanged from the earlier builds: `V` (version: n, cells, NB), `M x y mode` (one product), `T mode xmax` (the test on the card; operands are 1 byte up to 8 bits, 2 bytes for 9 to 16).

The id is what the build *claims*: it is a constant, not a measurement of the design. A bitstream rebuilt from edited sources with the same name and date would claim the same id; the record's software commit and `software_modified` flag are there to catch that.

## 7 The store and the record

```
~/wfab_builds/
  wfm16_20261214/
    wfm16_20261214.build.json     the record (below)
    wfm16_20261214.fs             the bitstream (SRAM load)
    board_top_wfmult16.v tb_wfmult16.v board_uart_*.v    generated sources and testbench
    build_id.json                 what the generator wrote (id bytes, layout, headers)
    wfmult16.usage.txt wfmult16.pnr.log wfmult16.stat build_log.txt     size, nextpnr report, yosys cell counts, the whole build output
    sim_wfmult16.txt              the simulation output (when `sim` was used)
    card_test_20261214_1.txt      every `test` output
```
wfab never deletes anything.

The record `<build>.build.json` (`format` 1): `build`, `design_name`, `note`, `date`, `type`, `bits`, `cells`, `NB`, `target`, `seed`, `generator`, `cell_module`, `software_commit`, `software_modified`, `yosys` (version line), `predicted_luts` and `prediction` (measured or estimate), `simulated` (`{result, errors}` or null), `usage` (`LUT4`, `ALU`, `DFF`, `IOB` as used / of / percent, `fmax_mhz`, `timing_met`, `clock_mhz`), `bitstream` (file name or null), `layout` (a list of `{cell, q, r, roles}`; `roles` such as `["core", 0]`, `["src", 3]`, `["sink"]`), `headers` (a list of `[from_kind, from_index, to_kind, to_index, port]` in the order the loader sends them), `serial` (the commands), and `card_tests` (`{date, time, result, port}`).

## 8 For the preloader and the loader

These are the next two programs and they do not exist yet; the record is shaped for them:
1. **Which design is on the card?** Send `I` (or `python3 tang/wfmult_host_v2.py --id PORT`, or the `id` command). You get the design name and date.
2. **What is in it?** Look up the record: `<store>/*/*.build.json` where `design_name` and `date` match, or run `python3 wfab_cli_v2.py design NAME --json`. The layout says where every cell is and which roles it carries; `headers` is the sequence a loader sends (arm, go, wait for the answer, lock, clear) and the order that works.
3. **Two builds, one name:** the date and the software commit tell them apart.
For the `general` type (v2) the record carries `w`, `h`, `kinds` (the word map), `lockmap`, `locks`, `watch`, `killable`, `preset`, `test` and the usage; `layout` and `headers` are empty (the preloader makes them per program). `format` will be raised if a field changes meaning.

## 9 Sizes (Tang Nano 20K, LUT4, nextpnr place and route, seed 1)

| design | cells | LUT4 | % of card | source |
|---|---|---|---|---|
| 4 x 4 multiplier | 6 | 2,758 | 13 | built by this CLI (#1988) |
| 8 x 8 | 10 | 4,611 | 22 | #1985 |
| 16 x 16 | 18 | 8,991 | 43 | #1986, passes on the card |
| 12 x 12 | 14 | about 6,800 | 33 | estimate (not built) |
| 24 x 24 | 26 | about 13,400 | 65 | estimate; the generator stops at 16 bits |

80 % of the card = 16,588 LUT4. General grids by the sum of cell sizes (compute 550 + wire 177): 54 cells at 1:2 = 16,272 LUT4 (78.5 %, not built, loader not counted); the largest at 1:2 under the 80 % line is 55 cells.

## 10 A worked session

```
$ python3 wfab_cli_v2.py
wfab> target
wfab> plan mult bits=16                  fits, 43 %, measured
wfab> plan general cells=54 ratio=1:2    78.5 %, old rough estimate
wfab> presets                            the premade grids
wfab> map plug16x4-mixed                 draw it, count the kinds, size it
wfab> build general plug16x4 seed=2      about ten minutes
wfab> test plug16x4 sim                  plugboard test on the simulation, no card
wfab> build mult bits=8 sim name=Alan-m8 note=first one from the CLI
wfab> builds
wfab> design Alan-m8
wfab> test Alan-m8                        loads it on the Tang, runs the card test, records PASS or FAIL
wfab> id                                  asks the card: Alan-m8, built 2026-12-14, 8 bits, 10 cells; matches the build in the store
```

## 11 Trouble

* **`missing tools: ...`**: install what it names (section 3). `sim` needs `iverilog`.
* **`over the working target; add force`**: the size is above 80 %; `force` builds it anyway; expect long place and route or a failure to route.
* **`the build did not produce a bitstream`**: read `<store>/<build>/build_log.txt`. If it says *Unconstrained IO*, the pin file was altered: `build_wfmult_v2.sh` copies the pristine `tang/pins_wfmult_v1.cst` before every build, so this should not occur; if it does, check that file with `git status`.
* **timing FAIL**: nextpnr's static figure at 27 MHz; the Tang designs so far have passed with a wide margin (100 to 140 MHz). Try `seed=2`.
* **`no serial port found`**: give `port=/dev/ttyUSBn`; the Tang shows two, the second is the UART.
* **`no id`**: the bitstream on the card is not a `gen_tang_v2` build (or was loaded before the first answer; wait a few seconds after loading).
* **simulation takes minutes**: normal at 16 bits (about 10 minutes); leave `sim` off for repeats of a size already simulated.

## 12 Files and versions

New in #2016: `wfab_cli_v2.py` (imports v1, adds the general grid), `wfab_help_v2.txt`, this manual; v1 files are left as they were. New in #1988 (older files are untouched, as the proven versions): `s-core/wirefab/wfab_cli_v2.py`, `wfab_help_v1.txt`, `WFAB_MANUAL_v1.md`; in `tang/`: `gen_tang_v2.py` (v1 plus the id, `--out`, `--name`, `--date`), `build_wfmult_v2.sh` (v1 with an absolute directory allowed), `wfmult_host_v2.py` (v1 plus `I` and `--id`), `run_wfmult_v2.sh`. Unchanged and still used: `rtl/wf_mut2_v7.v`, `rtl/wf_func_v5.v`, `rtl/gen_mult_v2.py` (placement and headers), `tang/pins_wfmult_v1.cst`, `../targets_v1.json`.

## 13 Honest limits

* General builds (section 14): the sizes shown are sums of cell sizes (yosys, before place and route), within about 15 % of the builds so far but not a fixed ratio; the size of a core-only cell at 2+2 is not measured. A card test exists only for the presets and plugboards; `id` and a generated-testbench simulation step are not done for general builds.
* Multiplier sizes are measured at 4, 8 and 16 bits at one seed; in between and beyond they are straight lines (the 4 x 4 came out 14 % above the first line, so expect that kind of error).
* Fmax is nextpnr's static figure, not a measurement.
* The card test of the 16-bit multiplier is a sample of the pairs. The 8-bit test (all 65,536) is exhaustive.
* The id is a constant: it says what the build claims, not what was proven.
* Not run in this session on a card: `load`, `test` and `id` of the CLI (the sandbox has no card). Their pieces are tested: the host id reading by its self-test, the id in simulation, the lookup by a fake host. Their first real run is yours.


## 14 General grids: the word map (new in v2, ledger #2016)

`build general` now builds a grid from a **word map**: a string of letters, one per cell, row by row (row 0 at the top, each row half a cell right of the one above, the hex layout). It calls `tang/gen_grid_v7.py` and `tang/build_wfgrid_v4.sh`, keeps the record in the store like any build, and the grid carries its name and date in the id.

| letter | cell | LUT4 (1+1, before place and route) |
|---|---|---|
| W | plain wire cell | 177 |
| S | wire + source only | 346 |
| K | wire + sink only | 333 |
| I | wire + source + sink, no core | 424 |
| C | core only | 451 |
| F | full cell (core + source + sink) | 665 |

An optional **lock map** (one digit per cell, `lockmap=...`) chooses the path slots: 1 = the card cell, 2 = 2+1 (three paths in a cell), 3 = 2+2. `locks=2,1` sets every cell alike.

Commands: `presets`, `map NAME | map kinds=.. w=.. h=..`, `plan general NAME | kinds=..`, `build general NAME | kinds=.. w=.. h=.. [lockmap=..] [watch=40] [killable] [seed=N] [name=..]`, `design NAME`, `test NAME [sim]`.

Premade: `mult5x4`, `mult5x4-2+1` (multiplier grids with the data watch and kill hardware), `plug16x4`, `plug16x4-mixed` (the plugboards of #2013 and #2015), and `plugboard pins=N h=H` for any size up to 64 cells. The self-test generates `plug16x4` and `plug16x4-mixed` and compares them with the committed designs.

Honest limits: the size shown is a sum of cell sizes (within about 15 % of the builds so far, not a fixed ratio); the card test exists for the presets and plugboards only; 64 cells at most; the old `plan general cells= ratio=` is still the rough v1 estimate.

### 14.1 Added the same day (ledger #2020)

* **`build general ... sim`** runs an RTL simulation before the build (`tang/wfgrid_smoke_v1.py`): every source cell (S, I, F) to its nearest and its farthest sink cell (K, I, F), at most 8 sources, each run must lock and deliver the source's word. 4 seconds for 12 cells, about 2 minutes for the 64-cell mixed plugboard. A failure stops the build; the output is kept as `sim_smoke.txt` in the build folder. It is a single-route smoke test, not the several-at-once test.
* **`id`** of a general grid now prints the grid as width x height (the id's "bits" field holds the width for type 2).
* **`build ram impl=0|1`** builds the RAM card test of #1991 (LUT RAM or block RAM) into the store; `test NAME` loads it and runs `wfram_host_v1.py` (2,000,000 random operations); `test NAME selftest` checks the host program with no card. A RAM build carries no design name inside it (the card answers `V` with the implementation). A no-answer from the card is an error and is not recorded.

### 14.2 Plans next to the builds (ledger #2021, CLI_TODO 9)

A **plan** is a program placed on one build's grid: a multiplier at a chosen placement (symmetry `s`, shift `dq`, `dr`, `scale`), or a list of routes source cell > sink cell. `plans save BUILD NAME mult bits=8 [s= dq= dr= scale=]` or `plans save BUILD NAME routes=0>49,2>51` writes `<store>/<build>/plans/NAME.plan.json` after checking it against the build's kinds (a core needs an F or C cell, a source S, I or F, a sink K, I or F; nothing may leave the grid). The record holds the build name, design name and date, the grid, the program (kind and parameters), the RAM words the loader writes once (script, config, source words), the software commit, and a list for card runs. `plans` lists them, `plans show NAME` prints one, `plans check NAME BUILD` says whether a plan fits another build's grid. A multiplier plan keeps only the fixed words; the per-run words for x and y are made by the loader. Plans are not yet run from the command line: that is the loader (CLI_TODO 7).

### 14.3 Programs: the loader, step 1 (ledger #2024, CLI_TODO 7)

`wfload_cli_v1.py` is `wfab_cli_v2.py` with three more commands (same store, same plans):

* `program FILE [a=.. b=..]` reads a program file, shows its cores, the header order and the expected sink word.
* `preload FILE BUILD [name=PLAN] [tries=12] [inputs=6]` places the program on the cells of a general-grid build, trying seeds in the RTL simulation of that build (same cells, kinds and lock slots), and keeps the first placement that is right in every run as a **plan** (kind `program`) next to the build.
* `run PLAN [a=.. b=..] [sim]` writes the plan's words to the card, starts it, reads the sink word and compares it with the expected one; the card's id must be the plan's build (otherwise `load` it first). With `sim` it runs in the RTL simulation instead. A card run is written into the plan record.

**Program file** (`tang/wfprog_v3.py`; examples in `programs/`): `program NAME`, `width N` (1 to 32 stream bits), `source A [word=0x..]`, `core X = OP A [B]` with OP one of and, or, xor, nand, nor, xnor, not, pass, delay, add (serial adder, carry as the state bit), sub (A - B), or `core X = table TTO TTN A [B]` (your own 8-bit tables, index a*4 + b*2 + s), and `sink X`. Every output feeds one place, so a program is a tree. A one-input core gets a hidden constant-0 source on port b, because the card's core waits for both ports (found in the simulation: it locked but did not finish). Headers go in post-order from the sink, input a before input b, the order the multiplier uses.

**What it can place:** each source on a cell with a source (S, I, F), each core on a core cell (C, F), the sink on a sink cell (K, I, F); a core and a source may share an F cell. **Checked in simulation:** serial add, xor-after-add and sub programs on an all-F 5 x 4 grid and on a mixed S / C / K / W 6 x 4 grid, 6 of 6 input sets right each (`python3 tang/wfplace_selftest_v1.py`, about 30 s); the evaluator reproduces the multiplier's own tables. **Not yet:** a card run of a program plan; programs that feed one output to two places; retry with another header order after a refused header; several programs at once (CLI_TODO 7 continues).

### 14.4 Boot builds: the card runs a stored plan by itself (ledger #2025, CLI_TODO 17 first step)

`build general kinds=... w= h= boot=PLAN` (the plan must be a `program` plan made by `preload` on a build with the same word map, lock slots and lock map) generates the grid with `tang/gen_grid_v8.py --boot`: the plan's RAM words are held as a ROM in logic; at power-up a small state machine writes them into the RAM, then the run starts by itself. **LED3 lights if the run locked, finished and the sink word equals the expected word** (LED2 = an error was seen, LED0 = alive, LED1 = a run is going). The serial commands work as before (a later `G` run updates LED3). **Ephemeral:** the bitstream is loaded into the FPGA's volatile memory exactly as every build is (`load` / `openFPGALoader -b tangnano20k FILE.fs`); nothing is written to the card's flash, so the card forgets it at power-off and the shipped image is untouched. `test NAME` on a boot build loads it, reads every boot word back over serial and compares it with the plan; the LED3 reading is for the person at the card. Cost measured here for add3 on 4 x 3 all-F: 7,022 LUT4 without boot, 7,124 with (+102), 76 MHz. Checked in simulation by `python3 tang/wfboot_selftest_v1.py`. **Not yet:** run on a card; the host-free start is only the run, the inputs are the plan's first input set; a boot design cannot choose between plans.

### 14.5 Retry after a refused header (ledger #2027)

`preload FILE BUILD [keep=3]` now keeps up to `keep` verified placements per program (each right in every simulated run), choosing later ones away from the role cells of the earlier ones so that one dead cell cannot take them all; they are stored in the plan (`params.alts`; the first is the plan's own words, so `boot=` and the plan record are unchanged). `run PLAN` tries the placements in order: if the header engine refuses a header (status bit 0 clear) or the word is wrong it writes the next placement and runs again; the two cells of the refused header are marked **suspect** in the plan record and later placements that use them are skipped (`run PLAN clear=1` forgets the suspects). `run PLAN sim dead=4,7` makes those cells never answer in the simulation, to test the retry without a card (a simulation run does not change the record). **Why a new placement and not a new header order:** on three random placements that were refused, none of 64 sampled orders of the other headers locked (sink header kept last), so the order is not what fails; the cells are.

### 14.6 Built-in features and what they cost (ledger #2028)

Some things in the builds are there for testing or convenience and are in the measured sizes. `tang/feature_sizes_v1.sh` measures them on the same 5 x 4 all-F grid (card cell 1+1, yosys, before place and route): plain 11,154 LUT4 / 3,429 FF; with the data watch 11,152 / 3,440 (**no LUT4 cost**); with the dead-cell kill hardware 11,923 / 3,518 (**+769 LUT4, 6.9 %, about 38 per cell**); with watch and kill 11,922 / 3,529; with watch, kill and a 3-word boot 11,989 / 3,539 (**boot about +70 LUT4 and a few per RAM word**, +102 measured placed for the 11 words of add3 on 4 x 3). **If the kill hardware is removed at a later date the grids get smaller by about that much** (the 5 x 4 multiplier grid from 12,125 LUT4 placed to roughly 11,350); `map`, `plan` and `build` print a BUILT IN line for each feature present, and `help features` shows the table. The kill hardware is what `run ... kill=CELL[@CLOCKS]` and the `--preload` dead-cell matrix use; the watch is what flags a stalled stream; boot is only in builds made with `boot=`.

`run PLAN kill=CELL[@CLOCKS]` (card, a build with the kill hardware): arms the kill (the cell stops answering CLOCKS clocks after the first run starts, default 170, and stays dead), runs the placements in turn as in 14.5, then revives the card (Z) whatever happened. Tested with a fake card here (kill armed, first placement refused, second right, revive called); **not yet run on a real card.**
