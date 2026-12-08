# MAN files

A MAN file describes a **target card's real identity and capabilities** —
device facts (part, resources, real Chip Planner coordinates) plus board
facts (what the PCB actually wired to which pin). It is one of the four
architectural artifacts decided back at `points.md` #19/#23:

| Artifact | Describes | Card-specific? |
|---|---|---|
| **MAN** | the target card (this directory) | yes — one per physical card model |
| **ICM** | the user's model/program | no — shape- and card-neutral |
| **SHAPE** | a specific compiled design's own cell layout/adjacency | yes — one per build |
| **BITSTREAM** | `SHAPE + MAN → bitstream`, one generation run | yes |

**Don't confuse MAN with SHAPE.** MAN is authored once per card model, from
manufacturer specs and real Quartus/Chip Planner data — it changes rarely,
only when new real hardware facts are confirmed. SHAPE is extracted fresh
per compiled design (`points.md` #449) — it changes every time the RTL's own
cell layout changes. A single MAN file gets reused across many different
SHAPEs targeting the same physical card.

## The real payoff: capability gating

The `capabilities` block is what lets the loader/RTL generator refuse to
offer features a target card can't support. A card that lacks DSP hardware
entirely — an iCEBreaker (Lattice iCE40) is the concrete example that came
up — would simply have `dsp: false` in its own MAN file, and any loader
reading it would never present DSP-backed cell types as an option for that
target, rather than failing at synthesis time. Same idea for BRAM, PCIe, or
any other fixed feature a given device may or may not physically have.

## Files

- `mustang-f100-a10.man.json` — the first real MAN file, for the current
  primary hardware target (IEI Mustang-F100-A10, Arria 10 GX
  `10AX066H2F34E2SG`). Hand-assembled from real data already confirmed
  elsewhere in `points.md` (see its own `provenance` field) — **not yet**
  produced by the canonical `.pin`-file generator method (`#28`/`#29`).

## Real, honest gaps in the current file

- **A real `.pin` file now exists and has been partially processed
  (`points.md` #454, `mustang-f100-a10-v3.pin.txt`).** `CLK_100M`
  (explicitly constrained, stable), `LED0_N`/`LED1_N` (auto-placed, NOT
  guaranteed stable across recompiles, NOT independently confirmed
  against the board's own schematic), JTAG device pins, and
  configuration-mode pins are now real, cross-checked data rather than
  hand-assembled placeholders. `#28`/`#29`'s own canonical DEVICE-FACTS
  generator method still hasn't been run in full, though — the current
  extraction pulled out the real signals of interest by hand rather
  than mechanically parsing the entire pin table, so this is real
  progress, not the complete, exhaustive dataset that method describes.
- **PCIe pin facts are real and confirmed, but belong to the archived
  architecture.** See the file's own `board.pcie.status_note` — the refclk
  and lane assignments genuinely trained a link on real hardware, but the
  RTL that did it is legacy code, not the active Unicell-S/nano substrate.
  Now independently re-confirmed a second way (2026-08-23): every pin in
  all 4 transceiver banks in the real v3 `.pin` file reads unused.
- **No physical placement coordinates for the current substrate's own
  cells.** This MAN file covers fixed device/board facts only. Per-design
  cell placement (which specific CELL_ID landed at which X/Y) is real,
  separate, per-build data that would come from a real post-fit Quartus
  export — not something a MAN file (a per-card-model artifact) should
  hold at all; that belongs with a SHAPE file instead.

## Making a MAN file: the front end or the command line

The tabbed front end (`python3 nano/frontend_v2.py`, MAN tab) has a card-maker dropdown: **Intel** (Quartus, `tools/man_generate_v1.py`), **Xilinx**
(`tools/man_generate_v2.py`: chip facts from the openXC7 chip database `.bba` or the facts file `docs/man/data/xc7k480tffg1156.chipdb_facts.json`, board facts typed in,
blanks stay null) and **Gowin** (not on that page yet; the Tang Nano file below comes from its own generator). The older `frontend_v1.py` only knows Intel.
The Kintex card's file is `ypcb-00338-1p1.man.json` (`tools/man_gen/gen_ypcb_00338_1p1_man.py`).

## `tang-nano-20k.man.json` -- the first non-Intel MAN (points.md #887)

The Sipeed Tang Nano 20K (Gowin `GW2AR-LV18QN88C8/I7`), the project's current hardware target (a testbed and proof of concept,
`#891`), to be paired with an ESP32 host that owns the web front end, WiFi, and feeding/collecting data. The host is the kit's
**ESP32-D (an ESP32-WROOM-32E)**, not a C-series part (`#888`; an earlier version of this paragraph said C-series). **Generated, not hand-written:**

    python3 tools/man_gen/gen_tang_nano_20k_man.py            # rewrites the .man.json and the .cst
    python3 tools/man_gen/gen_tang_nano_20k_man.py --check    # exit 1 if either committed file is stale
    (needs: pip install apycula msgpack)

Two kinds of fact, kept apart:

- **CHIP facts are read from the Apicula chip database** -- the same one the open place-and-route flow uses: 648 logic
  tiles (x32 = 20,736 LUT4, x24 = 15,552 FF), 46 block-RAM tiles, 12 DSP tiles (48 18x18 multipliers), 8 I/O banks, the
  QFN88 pin table, and the **embedded-SDRAM port list** (55 ports: 11 address, 2 bank, 32 data, 4 mask, 6 control, all
  LVCMOS33; 64 Mbit, 32-bit, inside the package so it has no board pins).
- **BOARD facts** (clock pin 4 at 27 MHz; LEDs 15-20 active low; buttons 88/87; UART 69/70; flash 59-62; SD 80-85) come
  from two working third-party designs and the Sipeed wiki. Each pin is checked to *exist* in the chip database; that
  proves it is real, not that the board is wired that way.

**Not verified, and the file says so:** the schematic has not been checked, the ESP32 link pins (edge connector 73-77) are
a *proposal* taken from a third-party SPI-slave design, and the ESP32-side pins are deliberately not chosen yet (`#888`: the
extension board's pin tables are images that could not be read, and FPGA-driven lines must stay off the strapping pins
IO0/2/5/12/15). The board itself has since run a UniCell core (`#896`, below). HDMI, the RGB-LCD connector, the WS2812 and the audio amplifier are listed as unmapped.

**Schema 1.1 (additive; the Arria MAN is unchanged):** `vendor`; `device.logic` counted in LUT4 with `alm_total: null`;
block RAM under `bram` (Intel's is `m20k`); discrete block-RAM/DSP rows as one-row `y_segments`. `card_fit_v1.
target_from_man` takes its budget in LUT4 from `LUT4_PER_POSITION` (measured: `tools/gowin_sizing/`), and refuses an
ALM-measured shell on a LUT4 device. `project_assemble_v1.load_man` (the Quartus generator) now refuses a non-Intel MAN
with a clear message; `load_man_identity` is the vendor-neutral loader the VM mirror uses.

**What it says about fit (measured, synthesis only, pre place-and-route):** one VIX carrier position is 17,339 LUT4
(v1d) or 16,574 (v1) -- 83.6% / 79.9% of the chip, so it does **not** fit at the default 80% ceiling. Standalone cells
fit only a handful at a time (about 4-8 `nano`, 6-41 `ram`, depending on full or lean).

## Getting started on real hardware (points.md #892)

The first real, flashable deliverable for this board: `docs/man/tang-nano-20k-getting-started.md` -- a
one-cell (`sequencer`) proof-of-concept, built through the real toolchain (`yosys` -> real
`yowasp-nextpnr-himbaechel-gowin` place-and-route -> real `gowin_pack` bitstream), with a committed,
ready-to-flash `.fs` file (`fpga/build/`). Confirmed in simulation before synthesis, per real Fmax
(198.3 MHz at a 27 MHz target). **Confirmed working on the physical board (`#896`)** -- use `v2`
(`unicell_tang_nano_20k_smoke_v2.fs`): `v1`'s reset button (`BTN_RST_N`) held the design in reset on the real board, and
`v2` uses a pure power-on reset instead. Why `BTN_RST_N` failed is still not known.

## DSP primitives and abilities (read by the assembler)

A card's DSP *types*, how many it can host, and any card-specific abilities are **data about the card**, so they live here and the
assembler only reads them -- it assumes nothing about a vendor. (Alan, 2026-10-04: "the dsp type and availability and other resources
have to be held in the man file ... but used by the assembler.") Under `device.dsp`:

| field | meaning |
|---|---|
| `total_blocks` | how many DSP blocks the card has |
| `primitives` | the primitives the card offers that an assembler cell can instantiate: `{name, operands:[a,b], product_bits, blocks_per_instance}`. `name` is exactly the vendor primitive (it is what the cell instantiates). `blocks_per_instance` says how much of a block one instance uses (a 36x36 on the Tang = 1, an 18x18 = 0.25), so the instances a card can host = `total_blocks / blocks_per_instance`. Different primitives draw on the SAME blocks when `primitives_share_blocks` is true |
| `abilities` | an OPEN list of card-specific abilities, `{name, note}`, that a cell may ask for **by name**. Carried into the assembler's record; nothing consumes one until a cell needs it |
| `chain` | (Arria 10) cascade limits, a placement constraint |

How the assembler uses it (`--icm`, `--man`): a realisation declares which primitive it NEEDS (the DSP multiplier needs `MULT36X36`); the MAN says what the
card HAS. If the card lists the primitive and has blocks left, the DSP cell is used; otherwise the exact logic multiplier. **A card that lists no
primitives (the Arria 10 today) simply falls back -- because its MAN says so, not because of its vendor.** The logic multiplier's cost is a measured
property of that cell per logic unit (LUT4 on Gowin); a card whose unit has no measured cost cannot be budget-checked, and the assembler's record says so.

Provenance rules (same spirit as the rest of this file): the Tang's primitive operand and product widths are **read live from yosys's own declaration**
(`gowin/cells_xtra.v`); `blocks_per_instance` is arithmetic and is marked **DERIVED**; nothing is hand-typed from memory. `y_segments` in `columns` are
ROW coordinates of the DSP tiles, **not operand sizes** -- an earlier assembler mistook them for a "has 36x36" flag (it was only true for the Tang by
coincidence of the row number).

**Open:** the Arria 10's `primitives` and `abilities` are empty. An earlier version of this README and of the Arria 10 MAN said Alan had described a DSP
"shift" option for that card. That came from a voice-to-text message that may have been garbled; Alan does not recall it and the ledger has no record of one
(the only shift near the DSP work is the soft floating-point IP's alignment shifter, `points.md` #472, which is ordinary logic). It is NOT recorded -- add an
ability only from a real source.

`soft_units` (open list, informational): DSP-like blocks built from fabric logic that are KNOWN to work on the card. The Arria 10 has one: the Floating Point
Hardware 2 IP behind the DSP wrapper -- it uses 0 of the 1,687 DSP blocks (`points.md` #472, verified on actual hardware). It is a floating-point unit, not an integer
multiplier, so the assembler's `mul` core does not use it.

## Synthesis options (read by the assembler): `synthesis.nowidelut`

The card's open-toolchain synthesis facts live here too, and the assembler only reads them. Under the top-level `synthesis` block:

| field | meaning |
|---|---|
| `tool` | the synthesis flow this card's generated scripts target |
| `nowidelut.supported` | whether the toolchain offers `synth_gowin -nowidelut` (stop building wide-LUT / MUX2_LUT5..8 mux trees). The Tang's value is **read live** from `yosys -h synth_gowin` by the MAN generator, not hand-typed |
| `nowidelut.default` | whether the assembler turns it on when the user says nothing. A **decision**, not a derived fact: Alan's ruling after the sweeps in `docs/measurements/nowidelut_sweeps_950/` (LUT4 smaller in every cell; the LUT multiplier ~3x smaller and ~3x faster; the nano / comparator / sequencer slower but ~225 MHz against a 27 MHz clock) |

How the assembler resolves it (`flexsub_assemble_v1.resolve_nowidelut`): `--nowidelut` forces it on (**refused** if the MAN says `supported: false`, because it would be silently ignored), `--wide-lut` opts out and writes the historical `synth_gowin` line, and with neither the MAN's `default` decides (with no MAN, or an older MAN with no `synthesis` block, the Gowin generators default to on, since `synth_gowin` has the option). **The Arria 10 says `supported: false, default: false`**: `synth_intel_alm` has no equivalent. The choice and its reason are recorded in each `ASSEMBLY.json` (`synth_flags`, `synth_flags_reason`). The LUT multiplier's budget cost is flow-aware (4,277 LUT4 default flow, <= 1,398 under `-nowidelut`).

## Fields the Flex-Sub assembler and the VM read (Tang MAN)

These fields were added after the first generation of the file (`#887`). Each is produced by
`tools/man_gen/gen_tang_nano_20k_man.py`, not typed by hand, and `--check` reports staleness.

| field | meaning | source |
|---|---|---|
| `device.logic.native_width` | **18**: the width the flex (v4sa) cells are built at on this card. The assembler's `-s flex` uses it as `WIDTH` unless `-w` overrides it; a MAN without it falls back to 32 (`#914`/`#921`) | Gowin's BRAM widths (1/2/4/9/18/36) and `MULT18X18` share 18 (`#903`/`#904`) |
| `device.logic.native_ff_variants` | the 20 Gowin DFF primitives and the one native control input each offers beyond clock/data (CE, or an init pin, or CE + one init pin) -- never two (`#907`) | read live from yosys's cell library |
| `cell_costs` | per flex cell, LUT4 / ALU / DFF at W = 4, 8, 16, 18, 24, 32: the single cell in the `-nowidelut` flow (the card's default) and in the historical wide-LUT flow, a 3x3 array, and for adder / mul / mul_dsp the cell with its second port built (`second_port`) (`#975`/`#976`) | `docs/measurements/flex_width_sweep_975/costs.json`, from `tools/flex_width_sweep_v1.py` |

**MAN 1.2 (ledger #1165, 13 Oct 2026): `cell_costs` re-measured.** `man_version` 1.2; generator `tools/man_gen/gen_tang_nano_20k_man_v2.py` (the v1 generator is kept and reproduces the archived 1.1 file `docs/man/archive/tang-nano-20k.man.v1_1.json`, apart from machine paths). The figures come from `docs/measurements/flex_width_sweep_1165/costs.json` and say what measured them: `cell_costs.measured_with` = the yosys version, the card (Sipeed Tang Nano 20K, GW2AR-LV18QN88C8/I7) and the scope (synthesis only). What changed: the plain multiplier `mul` is mapped onto a DSP block by default (5 LUT4 + 1 MULT; the old LUT-array figure is the new `single_nowidelut_nodsp` row), `div`, `cross` and `corner` rows are new, and accumulator, compare, nano, branch and priority moved. Two extra flows are recorded for every cell: `single_nowidelut_nodsp` and `single_nowidelut_gw2a` (the card's own chip family; it changes no count).

How to read `cell_costs` (`#975`/`#976`): use the **single-cell `-nowidelut`** figure for fit checks. It is smooth in W:
adder W + 5, nano 7W + 33, mask W + 5, ram W + 6, the LUT multiplier roughly 1.41W^2 - 3.94W + 10.2. Latch, router, shift
stage and the DSP multiplier do not grow with W. Do not project from the wide-LUT flow, which is not smooth in W. The 3x3 array
is not 9x one cell, because the harness pins the configuration and constant logic folds away: it is the cost of a hard-wired
cluster, not of runtime-configurable cells. A built second port adds +4 LUT4 to the adder; the LUT multiplier roughly doubles
(it needs the full 2W product); `mul_dsp` goes from 5 to 8.

The merge cell is in the sweep since `#976` (about W + 17). **Not covered yet:** there are no place-and-route or timing figures in
`cell_costs` (those are in `docs/measurements/nowidelut_sweeps_950/`); multi-cell routed clusters are not measured.


## `kintex7-ypcb00338.man.json` -- the Kintex-7 card (ledger #1235)

The XC7K480T card (board YZCA-00338-104, PCB 00338-P1), the third MAN and the first for Xilinx. **Hand-assembled, not read from a chip
database** (there is none in the cloud workspace): written by `python3 tools/man_gen/gen_kintex7_ypcb00338_man_v1.py` (`--check` for drift),
with every fact marked measured, quoted or assumed, and null where unknown. Measured on the card: JTAG IDCODE `0x23751093`; clock and
three LEDs seen working (demo and our own blink, #1194, #1197). Quoted: 74,650 slices and 1,920 DSP (datasheet note). Assumed: LED polarity,
50 MHz value. Not checked: schematic. The `.xdc` beside it holds the four proven pins. Readers: identity, Flex-Sub loader and VM mirror accept
it; the Quartus loader refuses it clearly. **Update (#1254-#1260):** the assembler now writes the openXC7 files for this card (see the build section below). Still missing: `card_fit_v1` has no LUT6 mode (it falls into the Intel ALM path and refuses with a misleading message). Test: `tests/vm/test_man_kintex7_ypcb00338_v1.py`.


## `synthesis.build` -- how to build for this card (ledger #1253-#1260)
The MAN file also says how a card is built. `synthesis.build.flow` is one of:
| flow | for | what the assembler makes |
|---|---|---|
| `openxc7` | Kintex-7 (open tools, Nix) | `.sv` cells, top with LEDs and power-on reset, `.xdc`, a Makefile (FAMILY, PART, BOARD, TOP_MODULE, CHIPDB), `kit.json` |
| `gowin-apicula` | Tang Nano 20K (open tools) | the Gowin project as before |
| `export-only` | closed tools (Arria 10 / Quartus) | plain Verilog folder + README + `ASSEMBLY.json`; you synthesise it yourself |
If `flow` is missing the vendor decides (gowin -> gowin-apicula, intel -> export-only); a Xilinx MAN without a `flow`, or an unknown `flow`, is refused. A new open-source target is a new MAN file with its own flow. Other fields: `build_command`, `load_command` (SRAM only, never flash), `timing_check`, and `startup` (a command the user may need typed first; `ask_user` makes the front end prompt for it and keep the answer only on the user's PC). The Tang and Arria 10 MAN files were left untouched (proven) and use the defaults.
The front end that reads all this is `tools/frontend/` (UniCell Bench, `tools/frontend/README.md`).
