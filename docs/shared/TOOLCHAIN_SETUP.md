# Toolchain Setup — Arria 10 / Quartus (2026-08-04) and Tang Nano 20K / open Gowin flow (2026-10)

*The Tang Nano 20K section is at the end and covers the current line.*

**Status: written by pulling verified-current facts out of `points.md`
and cross-checking against `archeology/full-cell/docs/hardware/
PCIE_ARRIA10_NOTES.md`, replacing `archeology/shared/docs/hardware/
HARDWARE_SETUP.md` as the living reference. That file is now stale in a
way that matters, not just old-hardware stale — it states outright
"As of July 2026, Linux (not Windows) is the primary development
platform," which was true when written but is NOT true now (see below).
Genuinely shared regardless of which cell architecture is being
built/tested — this is about the board and toolchain, not cell logic.**

## Hardware

- **IEI Mustang-F100-A10**, Arria 10 GX660, part `10AX066H2F34E2SG`
- JTAG IDCODE: `0x02E250DD`
- Config is **volatile SRAM** (PCIe-powered) — any host restart, sleep,
  or PCIe re-enumeration **wipes it**. JTAG IDCODE still enumerates even
  when the fabric config is gone — misleading, don't trust IDCODE alone
  as proof the design is actually loaded.
- Two cards available; the second is a clean unit.
- Programmer: Waveshare USB-Blaster clone (fixed ~6 MHz).

## Toolchain

**Quartus Prime 25.1 Standard Edition.** Node-locked license, tied to
the machine's NIC/MAC address — a dual-boot machine with the same
physical NIC validates the same license on either OS.

## Windows is currently the authoritative path — solid every time

This is the current, session-verified state, and it's worth being
direct about since it reverses what `HARDWARE_SETUP.md` said when
written: **program and test on Windows.** Linux JTAG/Tcl execution on
this same physical machine remains unreliable — `quartus_pgm` sometimes
reports success when programming actually failed; Tcl scripts fail
roughly 9 times out of 10. This is despite the `usbfs_memory_mb` and
USB-autosuspend fixes below being correctly applied and confirmed
resolved for what they specifically target — something else, still
unidentified, is wrong on Linux on this particular machine. Possibly
board-specific, possibly USB-Blaster-clone/driver-timing related,
distinct from the two resolved issues below. **Plan in progress:** move
the second card to a dedicated, separate Linux machine (not this dual-
boot one, and not Manjaro) to isolate whether the instability is
machine-specific or a genuine platform issue — not yet done.

**Practical consequence:** if you're picking up this project fresh,
default to Windows for programming and Tcl-based testing unless/until
that isolation test says otherwise. Don't assume the Linux fixes below
mean Linux is currently reliable on this hardware — they fixed two real,
confirmed problems, and Linux use here is still paused regardless.

## Critical procedural rule: reboot after every reprogram, before any PCIe test

**Rule** (established the hard way, see `PCIE_ARRIA10_NOTES.md` ~line
740): program via JTAG, then **reboot the host**, then run any PCIe
test. JTAG reprogramming wipes config space including BAR0 — Windows
caches the old PCI config space until it re-walks it, which only
happens on a real reboot, not just a reprogram. Skipping the reboot
produces a symptom indistinguishable from a dead/unresponsive card. A
reboot is **not** needed for anything that doesn't touch config space
(e.g. some JTAG-only ISSP captures) — but when in doubt, reboot; it's
cheap insurance against a long, misleading debugging session.

## Known-good baseline

Run `fpga/icm64_readstate.tcl` as the reference test when in doubt about
whether the fabric/card is genuinely alive — it authenticates correctly,
lands config, reads a real latch, and has a built-in cycle-tick
snapshot-health check. If this doesn't pass cleanly, don't trust any
other result until it does.

## Linux JTAG instability — two real, confirmed fixes (still not sufficient on this machine, see above)

Kept because they're genuinely correct fixes for two real Linux-USB-
stack defaults, worth applying on ANY fresh Linux Quartus/JTAG setup
regardless of this machine's own unresolved third issue — and because
the planned dedicated second Linux machine will need them too.

### `usbfs_memory_mb`
Linux defaults this kernel parameter to 16 MB — far too small for
`quartus_stp`/`jtagd`'s libusb-based ISSP transfer buffers. Windows
imposes no equivalent cap. Symptom: `quartus_stp` scripts using
`start_insystem_source_probe`/`read_probe_data` crash with an internal
Tcl interpreter error, often before the first read completes, even
though `jtagconfig` sees the device fine and `quartus_pgm` may succeed.

```bash
# Immediate (until next reboot):
echo 1000 | sudo tee /sys/module/usbcore/parameters/usbfs_memory_mb

# Persistent:
echo 'options usbcore usbfs_memory_mb=1000' | sudo tee /etc/modprobe.d/usbfs_memory.conf
```

### USB hub-level autosuspend
Even with the fix above, transfers can still drop out **mid-sequence**
(not on the first call, partway through a loop of reads/writes).
Setting the Blaster's own device node to `power/control=on` is not
enough — its **parent hub** (often the root hub) can autosuspend
independently and drop the whole bus mid-transaction. Check every node
in the chain:

```bash
lsusb -t
for f in /sys/bus/usb/devices/*/power/control; do echo "$f: $(cat $f)"; done
```

Fix the specific parent, or disable autosuspend globally (blunt but
reliable):
```bash
echo 'options usbcore autosuspend=-1' | sudo tee -a /etc/modprobe.d/usbfs_memory.conf
```

Both are Linux-USB-stack defaults Windows doesn't impose — worth ruling
out first on any fresh Linux setup before chasing design-level
explanations for intermittent JTAG behavior. Neither is sufficient by
itself to make Linux reliable on the current dual-boot machine (see
above) — a real, separate, unresolved third issue remains there.

## Finding real resource locations (DSP, M20K, etc.) via Chip Planner

**A general METHOD, not just data for this one card** — Alan's own
framing: other Quartus-supported devices, and quite possibly other
vendors' place-and-route GUIs entirely, are likely to expose a similar
diagram/mapping capability. Worth knowing this workflow on its own
merits, independent of which specific card is in front of you.

1. Open a project in Quartus (compiled or not — base floorplan
   resource layout doesn't need a finished fit). **Tools → Chip
   Planner.**
2. **Bulk, type-filtered view:** run `find_resources_of_type
   "<Resource Type Name>"` in the Tcl console (e.g. `"MP DSP"` for DSP
   blocks on Arria 10). Highlights every instance of that type directly
   on the floorplan and lists them in the Report panel tree. The exact
   type-name string is device/family-specific — the Chip Planner's own
   "Report Resource" dialog has a dropdown listing every valid type
   name for the loaded device; check there rather than guessing.
3. **Exact per-block coordinates — the reliable path:** click directly
   on a highlighted block in the floorplan. The "Resource Properties"
   panel shows `Full Name` (e.g. `M20K_X52_Y75_N0`), exact `Coordinate`
   `(X, Y)`, `Resource Type`, `Block Utilization`, `Location
   Assignment`. **This GUI path is more reliable than scripting it** —
   `get_node_info`/`get_info_parameters` (the `::quartus::chip_planner`
   Tcl package) were tried first and left genuinely inconclusive after
   several real, confirmed-syntax attempts (full trace in `points.md
   #274`, kept so nobody re-walks the same dead end). Real per-block
   naming convention observed: `<RESOURCE_TYPE>_X<col>_Y<row>_N<index>`.
4. **Color legend** (Chip Planner's own "Color Legend" tab is
   authoritative — don't assume the mapping below carries to a
   different device/version): on this card, blue = ALM (normal fabric
   logic), salmon/pink = MSDSP, lime/yellow = M20K.

**Real data for THIS card (`10AX066H2F34E2SG`):** 8 DSP columns and 11
M20K columns, confirmed completely disjoint (zero shared X-coordinate)
— full coordinate tables in `points.md #275` (DSP) and `#276` (M20K).



The debug/readback path (ISSP bridge, `DEBUG_SELECT`, the selector-3
latch view used for diagnostics) is a genuine security door — strip it
and lock JTAG in any production build. Fine to leave in for bring-up and
active development; don't ship it.

## What this doc does not cover

Board-specific bring-up notes tied to a specific RTL line (PCIe HIP
config, BAR0 history, pin assignments) stay in
`archeology/full-cell/docs/hardware/PCIE_ARRIA10_NOTES.md` — that's
FULL-cell/PCIe-specific history, not generic toolchain setup. The old
iCEBreaker/Kintex-7/UART-bridge workflow in the superseded
`HARDWARE_SETUP.md` is not carried forward here — that hardware line is
not part of current active work.

---

## Tang Nano 20K — the open Gowin toolchain (added 2026-10-06; current line since `#886`)

Everything above is the Arria 10 / Quartus line. The Tang Nano 20K
(Gowin `GW2AR-LV18QN88C8/I7`, family GW2A-18C) uses a fully open flow
that runs on Linux. That includes this project's cloud sandboxes, where
synthesis and place-and-route are run. Flashing happens on Alan's
machine.

| step | tool | install |
|---|---|---|
| simulate | `iverilog` (12.0 used) | `apt-get install iverilog` |
| synthesise | `yosys` `synth_gowin` (0.33 used); `-nowidelut` is the default for generated designs (`#952`) | `apt-get install yosys` |
| place and route | `nextpnr-himbaechel-gowin` | `pip install yowasp-nextpnr-himbaechel-gowin`. **Not** apt's `nextpnr-gowin`, which only has the GW1N family (`#889`) |
| bitstream | `gowin_pack` from apycula (0.32 used) | `pip install apycula`. Give it the FULL device string; `-d GW2AR-18C` alone has no chip database (`#892`) |
| flash | `openFPGALoader -b tangnano20k FILE.fs` | writes to SRAM by default; see `docs/man/tang-nano-20k-getting-started.md` before writing flash |

End-to-end reference build with a pinned seed:
`tools/gowin_sizing/build_smoke_bitstream.sh`. The committed
`fpga/build/unicell_tang_nano_20k_smoke_v2.fs` is its byte-identical
output.

**Board notes.** The clock is pin 4 at 27 MHz. Do not use the reset
button (`BTN_RST_N`) in a design yet: it held the v1 smoke test in
reset on the real board, for an unknown reason (`#896`). The board's
constraints and facts are in `docs/man/tang-nano-20k.man.json` /
`.cst`, generated by `tools/man_gen/gen_tang_nano_20k_man.py`.

**Version caveat.** The recorded synthesis numbers come from yosys
0.33. A different yosys version may give different counts, so re-measure
before comparing (`#965`).


## The build picker is a front door to your own tools, not a replacement (added 29 Nov 2026, ledger #1647)

Every FPGA maker has its own build tool: Vivado for Xilinx and Kintex cards, the Gowin tools (or the open yosys / nextpnr flow) for the Tang Nano, Quartus for Intel and Arria 10, and open flows such as openXC7 for some Xilinx parts. **The S-Core build picker does not replace any of them and does not hide them.** It is a simpler path *to* them for someone who does not want to learn each tool's file lists and options first.

What the picker does, for any maker's tool:

- It works out the design from known parts: the same blocks, slices and fusion units already proven on the cards, chosen by number (`pick`, `build` in the shell).
- It checks that design against the card's size before anything is started, and says whether the figure is measured, scaled from a measured build, or unknown.
- It prints the **exact commands** that make the files and run the maker's tool. Nothing is hidden: you can copy those commands and run them yourself in a terminal, with your own tool, version and settings, and get the same result. `build` runs those same commands for you; it adds nothing the commands do not do.
- The build runs in the maker's own tool, under the user's own installation and licence. The picker never bundles, replaces or reimplements the tool; it only starts it.
- Afterwards it reads the tool's **own reports** (for Vivado: the timing summary and the utilization report) and says whether the result is safe to load. The reports stay on disk, unchanged, for anyone to read.
- It never loads a bitstream without being asked, and never writes a card's flash.

What is wired up today (stated plainly):

| Card | Maker's tool | Picker `pick` (what it would take, commands) | Picker `build` (starts the tool) |
|---|---|---|---|
| Kintex-7 XC7K480T | Vivado 2026.2 | yes (shell v22: `pick`) | yes (shell v22: `build`, `build status`, `build collect`); real Vivado runs done through the picker and loaded on the card for nine shapes (below; the 8 x 32 build in the table was made earlier by hand), and one earlier build reproduced exactly |
| Kintex-7 XC7K480T | open openXC7 flow | no (it did not finish bigger designs, `#1473`) | no |
| Tang Nano 20K | open Gowin flow (yosys, nextpnr, gowin_pack) | not yet; the build is `fpga/build_tang_v2.sh`, run by hand | not yet |
| Tang Nano 20K | Gowin's own tool | not tried | not tried |
| Arria 10 | Quartus | not yet | not yet |

Each card's MAN file (`docs/man/`) already names the tool it is built with (its `tool` field); a card can have more than one. The plan is for each tool to be one small, readable record (how it is found, the commands it runs, which report files it leaves, what counts as "safe to load"), so adding a maker's tool means adding a record, and a user with their own preferred engine can point the picker at it. That record format is a plan, not built yet: today the Vivado steps are in `s-core/score_build_v1.py` and the recipe is data in `s-core/pick_recipe_v1.json`.

### What the picker has actually built (updated 29 Nov 2026, ledger #1671)

The Kintex route is no longer only written; it has been used on the real machine and the real card. From the shell (`python3 score_shell_v22.py`):

1. `pick BLOCKS SLICES LANES` says whether a design is legal for the recipe, how many LUTs it is expected to take (and whether that number is measured, fitted, scaled or only modelled), whether it fits the card's 80 % working target, and prints the exact commands.
2. `build BLOCKS SLICES LANES UNITS IMEM LEVEL go` makes the files, checks them, and starts Vivado in the background (it keeps running if the shell is closed). `build status NAME` says how far it is.
3. `build collect NAME` reads Vivado's own reports, copies the bitstream and reports into the build store (`~/score_builds`), says plainly whether it is safe to load, adds the measured figures to `builds_measured_v1.json`, and **writes the test batches for that build** and prints where they are and the commands to run them.
4. `load NAME` puts the bitstream on the card (SRAM only, never the flash). Then `batch <the aligned test file>` and `batch <the traps file> continue`. In the traps batch the misaligned accesses are supposed to stop the run, so "NOT ALL GOOD" there is the expected result; the last run in it is aligned and must match.

**Your own name for a build.** The build keeps its shape name (for example `hs4s8u16n1i1024`: level s, 4 blocks, 8 slices, 16 lanes, 1 unit, 1024 code words). Your own name, a date or a note goes in a small table row (`NAME.build.json`) beside the bitstream, never in the file name: `build ... name="my card, Nov 2026" go`, or `build label NAME "your name"` afterwards, `build names` to list them. The row also records the date, the software version, the Vivado version and the card part, so a rebuild for a different card or newer software can be told apart. A rebuild of the same shape moves the old build to `archive/` first; nothing is overwritten or deleted. `load`, `use`, `build status` and `build collect` accept your name as well as the shape name (put a name with spaces in quotes; names with hyphens complete better with Tab).

**Measured so far (Vivado 2026.2, 50 MHz, all with timing met and loaded on the card; figures are from `builds_measured_v1.json`).** All at level s (multiply, byte loads and stores, misalignment traps) with 1024 code words and 16-lane fusion units unless stated:

| Build | Blocks x slices | LUTs | Run time |
|---|---|---|---|
| hs2s8u16n1i1024 | 2 x 8 | 24,551 | 10 min |
| hs2s16u16n1i1024 | 2 x 16 | 38,116 | 15 min |
| hs4s8u16n1i1024 | 4 x 8 | 48,111 | 21 min |
| hs3s16u16n1i1024 | 3 x 16 | 56,927 | 28 min |
| hs2s32u16n1i1024 | 2 x 32 | 67,122 | 36 min |
| hs2s16u32n1i1024 (32-lane units) | 2 x 16 | 39,181 | 15 min |
| hs3s8u32n1i1024 (32-lane units) | 3 x 8 | 37,622 | 21 min |
| hs5s8u32n1i1024 (32-lane units) | 5 x 8 | 62,936 | 23 min |
| hs2s24u32n1i1024 (32-lane units, 24 slices) | 2 x 24 | 53,505 | 21 min |
| hs8s32u32n1i1024 (32-lane units) | 8 x 32 | 266,375 | 105 min |

**How good the size figure is (stated plainly).** The estimate is a straight-line fit through the measured shapes: a constant, a cost per block, a cost per block and slice, and one extra cost per block for each fusion-unit width other than the smallest (the unit width is a separate dimension; a 32-lane unit costs only about 230 to 530 LUTs more per block than a 16-lane one, far less than the old model assumed). Written down before the build, it was within 1.3 % for two new 16-lane shapes (2 x 32 and 3 x 16: predicted 66,279 and 57,457, measured 67,122 and 56,927). The first small 32-lane build (2 x 16) was predicted at 43,673 by the older method and measured 39,181 (11.5 % lower); that miss is what led to the unit-width term. Leaving each measured shape out in turn and re-fitting gives errors of at most 1.7 % for the shapes the fit covers, but the 32-lane term rests on two builds, so the next 32-lane build is the real test. Two such tests were made, both written down before the build: 3 blocks of 8 slices at 32 lanes was predicted at 36,904 and measured 37,622, and 5 blocks of 8 slices at 32 lanes was predicted at 61,547 and measured 62,936, so both estimates were about 2 % low. With each new 32-lane build the width term refits upward (234, 353, 465 LUTs per block), so it is not settled and more 32-lane shapes are wanted, in particular one with a different slice count. The third test, 2 blocks of 24 slices, was predicted at 53,304 and measured 53,505 (0.4 % low). The host program first refused to run jobs on a block of 24 slices (it required a power of two); with that check removed (shell v22) the build ran on the card: the aligned batch passed, 13 runs with no errors, up to 16-wide fusion (lw 4). For a shape outside the measured range, or one the fit does not cover, the picker says the error is not known; `build collect` always reports what Vivado really produced.

**What is not wired yet:** the Tang Nano 20K (Gowin open flow: `fpga/build_tang_v2.sh`, run by hand) and Arria 10 (Quartus) have no `pick` / `build`, and the picker does not yet read why a misaligned access trapped (the cause code). The idea of one small readable record per maker's tool is unchanged.
