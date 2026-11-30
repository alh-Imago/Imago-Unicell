# The build picker: scoping (ledger #1624, 29 Nov 2026)

**Status: a scope, not a design.** Nothing here has been built. Facts are read from the files named; anything that is my reading or guess says so.
Alan's wish (29 Nov): the user chooses a **target card** (at least two: the Kintex-7 card and the Tang Nano 20K), then the **number of slices and blocks** (limited by what the card can hold), the tool uses the **MAN file** of that card for the pins and identity, and the user starts one command that makes **their own bitstream** without hunting for parts. It belongs in the S-Core shell (`score_shell`) and its CLI. Decided so far: wait until the design is stable; the Tang Nano 20K is the first test of the smaller sizes.

## 1. What exists today (the parts a picker would join)

| Piece | Where | What it does now | Card-specific? |
|---|---|---|---|
| Card list | `targets_v1.json` | LUT count, LUT kind, clock, 80 % working target, max blocks/slices; `s_core_builds_measured` true only for the Kintex | yes (2 cards) |
| Card identity | `docs/man/kintex7-ypcb00338.man.json` + `.xdc`, `docs/man/tang-nano-20k.man.json` + `.cst` | device, pins, capabilities (DSP, BRAM, UART, JTAG ...), `cell_costs`; made by `tools/man_generate_v1.py` / `man_gen` | yes |
| Size model | `make_manifest_v6.py` (`predict`) | Kintex only: LUT = 1,042 + 3,151 x blocks + 674 x slices, + units (16 lanes 2,550, 32 lanes 5,000 to 5,300); other widths unknown | Kintex LUT6 only |
| Recipe for a build | `k7/make_mb_v17.py` (writes `Makefile.<name>`, `<name>.v`, the manifest) + `k7/stage_mb_v16.sh` (copies the RTL, chained back through v15, v14 ... to the base) + `k7/Makefile.v2` | one version-cloned chain; the LEVEL (0 hk to 5 hs) picks dispatcher (`sc_sys_v22` to `v29`), block (`sc_block_v8` to `v10`), top (`sc_top_k7_v18` to `v22`), units | Kintex only |
| Tool run | `k7/run_builds_v1.sh`, `k7/vivado/run_vivado_v5.tcl` | Vivado batch, part `xc7k480tffg1156-1`, reads `sc_k7_v1.xdc` + `clock50_v1.xdc`; Vivado path `/media/alan/InternalHDD/Xilinx/2026.2/...` hard-coded as a default; one 8x32 build 1.5 to 2 h | Kintex only |
| Store, loader | `score_store_v3.py` | finds builds from `sc_k7_*.manifest.json` and `builds_measured_v1.json`, name pattern `h<level><NB>s<S>u<W>n<NU>i<IMEM>`, timing verdict, `openFPGALoader -c ft232` (SRAM only) | Kintex only |
| Host link | `jtagport.py`, `host_sc.py`, `scblocks.py` | `port jtag` = USB (FT232H) through openocd; any other value = a serial device; clock 50 MHz for jtag, 27 MHz otherwise | both in principle |
| Shell | `score_shell_v14.py` | `target`, `fit`, `builds`, `use`, `load`, `card`, `run`, `trap` ... | text and logic lean on the Kintex |
| Tang flow | `fpga/build_tang.sh` + `fpga/sc_top_tang.v`, `sc_top_pool*.v`, `sc_top_tang.cst` | open tools (yosys `synth_gowin -nowidelut`, nextpnr-himbaechel-gowin, gowin_pack); pools 1 to 11; `sccli.py` is its own shell | Tang only |
| Tang area | `tang_synth_estimates_v1.json` | dispatcher `sc_sys_v29` only, synthesis only (#1614) | Tang only |

## 2. What the Tang can and cannot host today (this decides the size of the work)

Read from `fpga/build_tang.sh` and the estimate file:
- The newest Tang pool (11) uses the **`sc_sys_v12` dispatcher** with host bridge v9, the batch sequencer v2 and an **SDRAM** far-RAM path (`sdram_ctl.v`), **one block**, UART at 27 MHz. The script's own comments say 4 slices place and 5 do not for pool 10 (pool 11 also says use 4).
- The current Kintex line is **`sc_sys_v29`**: fusion units, multiply LEVEL 0 to 5, byte and halfword loads, traps 6 and 7, **several blocks**, far RAM in block RAM, host bridge v13 with block select (`O k`), JTAG.
- So **nothing in the Tang flow builds the current design.** What exists for it: the dispatcher alone synthesises (no top, no bridge, no far RAM, no place and route, no timing). Measured area (synthesis only, LUT4 + carry cells that also use LUT sites): 2 slices 6,485 + 1,267; 4 slices 8,885 + 1,642; 8 slices 13,375 + 2,381 (level 3); 4 slices at level 0: 7,981 + 1,567. The card has 20,736 LUT4. My extrapolation, not measured: about 8 slices is near the ceiling for one block before the top, bridge and far RAM are added.
- The Tang's block RAM is 46 blocks (828 kbit): the code store, shared RAM and per-slice data all compete for it. Not modelled anywhere yet.
- The older note in `K7_BUILDS_AND_LOADING_v1.md` that the open tools needed `sc_sys_v17` has not been re-checked (it says so itself).

## 3. What a picker has to do, and what each step touches

**A. Card catalogue.** Merge `targets_v1.json` and the MAN files into one record per card: tool chain, loader command, link type, clock, LUT kind, size-model id, limits (blocks, slices, code words, shared words), far-RAM kind. Touches: `targets_v1.json` (or a new version), the two MAN files (read-only: capabilities already there), `make_manifest`, `score_store`, `score_shell` (`do_target`). Decision: one file or keep MAN as the source of truth and read it.

**B. Size model and chooser.** Today `fit` goes size -> predicted LUTs. The picker needs the inverse: card -> largest design that fits the working target (80 %), or: user gives blocks and slices, the tool says whether it fits and offers the nearest that does. Kintex: the existing model (error 1.53 % over nine early builds; the 32-lane unit and later levels were measured by difference) is usable. Tang: **no multi-block data and no place and route**, so any figure is a synthesis estimate until a real build exists. Touches: `make_manifest_vN` (new version), `score_store.fit_for`, new tests.

**C. Build recipe.** The Kintex chain is a stack of version clones (`make_mb_v17` reads `Makefile.v2`; `stage_mb_v16` calls v15 which calls v14 ...). A picker needs ONE table: (card, level) -> source files, top, parameters. Options: write the table by hand from the existing scripts, or generate it from them. Touches: `k7/make_mb_*`, `k7/stage_mb_*` (kept as proven; the picker would read them or replace them with a new flat recipe), `fpga/build_tang.sh`. Rule from CLAUDE.md: proven files are cloned, never edited.

**D. Running the tool.** Kintex: Vivado (licensed install, path not known to the shell, 1.5 to 2 h per big build) must run in the background with status, and the result (timing summary, utilization) must come back into `builds_measured_v1.json` or the manifest. Tang: open tools (installed here; minutes, not measured for this design). Touches: new runner script, `score_store` (timing parse already exists), the shell (`build`, `builds` status). Needs a "tool found?" check and a plain refusal if not.

**E. Naming, store, loader.** `NAME_RE` and the `sc_k7_` file prefix are Kintex-shaped; Tang builds need their own prefix or a card letter in the name. `load_bitstream` is `openFPGALoader -c ft232`; the Tang needs its own board/cable arguments (and the Tang loads to SRAM or flash, to be chosen: the Kintex rule is SRAM only). Touches: `score_store_v3` (new version), manifests (add `card` field), `FILE_MAP`.

**F. Host link and protocol.** The shell and `scblocks.py` already take a `port` (jtag or serial). What differs: Tang bridge v9 (pool 11) has no block select, 1 block, SDRAM far RAM; `card_label_v1.py` writes its label in far RAM through block 0 and counts blocks with `O k`; `trap` needs the `E` command (present from bridge v6 on); `run` needs the sequencer `A` reply (version 12). Until a Tang build carries the current dispatcher and bridge, the multiply LEVEL, narrow loads, traps and fusion cannot be used on it, and the manifest must say so (capability gating, as the MAN README intends). Touches: `card_label_v1.py`, `scblocks.py` (clock constants), `jobio_ext_v2` (levels), `score_shell` (`use`, `card`, `run` refusals).

**G. The shell and its CLI.** New commands (names are a suggestion): `pick` (card, size, level -> shows the plan and the fit), `build` (starts the tool run), `builds` (adds status: planned, running, done, failed, with timing), and changes to `target`, `fit`, `use`, `load`, `card`. Help text is generated from the command table (`SHELL_vNN.md`), so that stays in step. A new shell version is needed (v15) with its test file. A non-interactive form for the CLI (`-c "pick ...; build"`) already works through the existing `-c` / `-f` options.

**H. Packaging and docs.** `tools/make_package_v1.py --onion` builds the download kit: it would have to include the recipe, the MAN files, the RTL list and the shell, and say what tools the user must install (Vivado or the open tools). `docs/build_manual.py` and `docs/manual.html` regenerate after doc edits; `s-core/FILE_MAP_v1.md`, `K7_BUILDS_AND_LOADING_v1.md`, `S_CORE_TODO.md` need entries. Old builds and scripts are already archived (`archeology/onion/s_core_old_scripts_tests_2026-11-28.onion`); the picker should read the current set only.

**I. Tests.** Possible here with no card and no Vivado: all logic (catalogue, size search, recipe, names, manifests, shell commands with a fake runner), the generated Makefile and top text, yosys synthesis and nextpnr place and route for the Tang (installed in this workspace: `yowasp-yosys`, `yowasp-nextpnr-himbaechel-gowin`, `apycula`), simulation with iverilog. Needs Alan's machine: Vivado builds, the Kintex card, the Tang board.

## 3b. Several cards on one machine (added at Alan's request, 29 Nov: others, like him, may have several different targets on one PC)

Wish: a way to find which port each card is on, a way to set the targets, `card` returns the targets as a LIST, and `card ID` makes that one the **current target** (switching).

**What the code does today (read from the files; NOT tested with two adapters):**
- The shell holds exactly ONE card: one `port` setting (`jtag`, `jtag:HOST:PORT`, or a serial device) and one set of card state (`card_build`, `card_info`, `card_src`, `label_written`: 22 references in `score_shell_v14.py`).
- `jtagport.py` starts one OpenOCD with ONE config, `k7/openocd_ft232h.cfg` (`ftdi vid_pid 0x0403 0x6014`, no adapter serial, so OpenOCD takes the first one it finds) on the fixed TCL port 6666; a second OpenOCD on the same port would clash.
- `link_check_v2.adapter()` looks for the first USB device 0403:6014 in `/sys`; `score_store.load_bitstream` runs `openFPGALoader -c ft232 FILE` with no device selector. So two identical Kintex cables cannot be told apart anywhere.
- The label in far RAM names the BUILD, not the board: nothing on the card says which physical card it is.
- Good news (in the file): `jtagport` already accepts `jtag:HOST:PORT` and then connects to an OpenOCD that is already running; the tools (`scblocks`, `card_label_v1`, `card_trap_v1`, `link_check_v2`) take a port string, though `card_label_v1` and `card_trap_v1` hard-code `'jtag'` today.

**What a multi-target design needs:**
1. **Target registry**: per target an id the user chooses (for example `k7a`, `tang1`), the card type (links to the catalogue in section 3A), the link (adapter serial number or USB location, or a serial device path), saved in `~/.score_shell.json` like `loader` and `openocd`.
2. **Discovery** (`card scan`): list USB devices that look like known adapters (FT232H 0403:6014 for the Kintex; the Tang's USB id is not recorded in the files I read) and serial devices (`/dev/serial/by-id`), with serial numbers where the system gives them, and say which are already in the registry. Unknown: whether the user's adapters have unique serial numbers (cheap FT232H boards sometimes share one); the fallback is the USB port position, which changes if the cable moves.
3. **State per target**: what is loaded, the label, the host settings (blocks, slices, units, imem), the chosen build. Today these are single variables; they become one record per target, and `card ID` swaps which record is current. Touches most of `score_shell` (`use`, `load`, `run`, `check_card`, `learn_card`, `trap`, `batch`).
4. **Link per target**: an OpenOCD config generated for that adapter (`adapter serial ...` or location), its own TCL port, started on demand and closed on switch (suggested: one open at a time); the loader gets the matching device selector (openFPGALoader has options for this; names and behaviour to be checked against the installed version, not verified here); every tool gets the target's port string.
5. **Shell commands** (names are a suggestion that follows Alan's wording): `card` lists the targets (id, type, link, what is on it, current marked, found or missing); `card ID` makes it current; `card scan` finds links; `card add ID TYPE [LINK]` and `card remove ID` edit the registry; `card stamp BUILD` and the card read stay as they are, for the current target. `target` stays the catalogue of card TYPES (section 3A). The prompt shows the current target (`score[k7a]>`).
6. **Safety**: `run` and `load` act on the current target only and say its id in their first line; `use BUILD` checks the build against the current target's type (a Tang build cannot be loaded on a Kintex target); a batch file that does not name a target runs on the current one, so a one-card user sees no change, and batches can start with `card ID` to be explicit.
7. **Two shells at once** (two windows, two cards) need different TCL ports; the registry would assign a port per target so the two never clash.

**Why this goes in first (my view):** it is useful on its own (it removes the single-card assumption from the shell), it is testable here with a fake runner and fake `/sys`, and the picker's `build` and `load` need to know which target they are for. So it is stage 1 below, ahead of the catalogue work.

## 4. The Tang work in order (the big unknown)

1. Make a Tang top for the **current** dispatcher: bridge v13 (or a one-block variant), `blk_rd_v2`, the sequencer, UART instead of JTAG, far RAM (SDRAM controller exists, `sdram_ctl.v`; or smaller block-RAM far RAM). Check in simulation with the same testbenches as the Kintex line.
2. Synthesise, place and route in the open flow for 2, 4, 8 slices; read the timing at 27 MHz; find where it stops fitting.
3. Load on the board and run the existing batches that apply (aligned jobs, then the traps).
4. Only then write a size model for the Tang from real numbers.
This is a build project of its own, before any picker code; it can start independently and is what the picker needs as its second target.

## 5. Decisions for Alan (my suggestion in brackets)

1. What does the user choose: card and level, or card only with a default level? [card + size; the level defaults to the newest proven (hs), with a way to pick older ones.]
2. Does the shell start the tool itself, or print the exact command to run? [Print the command first (safe, works everywhere); starting it comes later.]
3. Vivado path: ask once and remember in `~/.score_shell.json`, like `loader` and `openocd`? [yes]
4. Tang loading: SRAM only, as on the Kintex? [yes at first]
5. Names: add a card letter so Kintex and Tang builds can never be confused? [yes]
6. Which sizes are offered: any that fits, or a short list of tried ones? [short list of measured and proven sizes first, "any that fits" marked as untried.]
7. Where does the picker live: inside `score_shell` as commands (as you said), plus a thin `score_pick.py` for the logic so tests do not need the shell? [yes]

## 6. Suggested stages, each with a check it can pass

0. **Targets** (section 3b): registry, `card` list and `card ID`, per-target state and link, in a new shell version, with fake runner and fake `/sys` tests. Check: a one-target setup behaves exactly as v14 (the v14 tests pass on it); two fake targets switch and keep separate state. Real check on Alan's machine with two adapters, if he has them.
1. **Catalogue + chooser logic** (no card, no tools): one card record, the inverse size search, fits printed for both cards. Check: tests; Kintex figures equal `fit` for the known builds.
2. **Recipe table for the Kintex** and `pick` printing the exact commands for a size. Check: output equals what `make_mb_v17` / `stage_mb_v16` produce for hs8s32u32n1i1024 (file by file).
3. **`build` for the Kintex** (runs on Alan's machine; one small build first). Check: the small build's timing and LUTs come back into the store and `builds` lists it.
4. **Tang top for the current dispatcher** (section 4), in parallel from stage 1 onward.
5. **Tang in the catalogue** with real numbers; `pick` for the Tang.
6. **Kit and manual.**

## 7. Risks and unknowns (stated, not hidden)

- The Tang may not hold a useful size of the current design at all (extrapolated about 8 slices for the dispatcher alone). Measure before promising it.
- Block RAM on the Tang is shared by code, shared data and per-slice data: untested at the new sizes.
- Vivado results are deterministic for one file set, but sizes the model has not seen (other S, other unit widths) have no measured LUT count; the model error outside the measured range is unknown.
- The version-clone chains mean the picker's recipe must be checked against what really built (stage 2 check), not against my reading.
- Build time: the Kintex big builds take hours, so a failed build costs a lot; the picker should run the cheap checks (synthesis only, area) first.

## 8. Added decisions (from section 3b)

8. How are cards told apart: by adapter serial number, with the USB port position as a fallback? [yes, and show both in `card scan`.]
9. Command names as in 3b (`card`, `card ID`, `card scan`, `card add`, `card remove`; `target` stays the card-type catalogue)? [yes]
10. One OpenOCD open at a time (closed on switch), or one per target kept open? [one at a time; simpler and the cable is never held by two programs.]
11. Does a user with one card have to register it? [no: with no registry the shell behaves as v14 (one implicit target `default` on `jtag`).]

## 9. Principle added by Alan (29 Nov): the picker is a front door to each maker's own build tool, not a replacement (ledger #1647)

The Kintex `build` targets Vivado; the same idea applies to the Gowin side (the open flow or Gowin's own tool), Quartus and any other maker's builder. Users keep and use their own build engines; the picker is a simpler path to them, and the manual must say so (done: `docs/shared/TOOLCHAIN_SETUP.md`, last section). Consequences for the design, none built yet:
- A build tool is a small record, like the recipe: how to find it, the commands it runs, the report files it leaves, the rule for "safe to load". Vivado is the first (today inside `score_build_v1.py`); `fpga/build_tang_v2.sh` is the Gowin open-flow one.
- `pick` always prints the exact commands, so the user can run them by hand with their own tool. `build` only starts what `pick` prints.
- The tool's own reports are the source of truth; the picker reads them and does not keep a second opinion.
- A card can have several tools (the Kintex card: Vivado and openXC7); the MAN file names them.

## 10. Status on 29 Nov 2026 (ledger #1671): stages 1 to 3 done and used on the real card

- Stage 1 (chooser and size logic): `score_pick_v1.py`; since #1665 `score_pick_v2.py` adds a fitted estimate for shapes inside the measured range of one unit width, and since #1673 `score_pick_v3.py` a unit-width term (worst error leaving a shape out: 1.7 % over the eight shapes it covers; the 32-lane term rests on two builds).
- Stage 2 (recipe as data): `pick_recipe_v1.json`, checked against the real generator (`make_mb_v17.py`) in a copy, not against a reading of it.
- Stage 3 (the `build` runner for Vivado): `score_build_v1.py`; in the shell as `pick`, `build`, `build status`, `build collect`, `build label`, `build names` (shell v23). Real runs: hp4s16 reproduced exactly (#1651); new shapes hs4s8, hs2s16, hs2s8, hs2s32, hs3s16, hs2s16u32 (the first 32-lane small build) built, loaded and tested on the card, aligned and traps (#1653 to #1672).
- Added on the way, not in the first scope: the user's own name for a build as a table row beside the file (`score_names_v1.py`, #1659); test batches made from the build, written by `collect` (`score_testgen_v1.py`, #1654, #1662); archive of a rebuilt shape.
- Still open: the Tang side (section 4), a v5 of the store file so builds without a manifest get the right features, `build tests NAME` for old builds, the trap cause code, a blind test of the 32-lane term (next 32-lane build).

