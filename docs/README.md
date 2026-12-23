# docs/

This is the NEW documentation folder — distinct from `archeology/`,
which holds everything moved but not yet re-examined (2026-08-04 sweep).

Where `archeology/full-cell/`, `archeology/stripped-cell/`, and
`archeology/shared/` are the "pull each bit out, re-examine it" holding
areas, this folder is where a piece lands once it's actually been
re-examined, verified against current reality, and rewritten or
confirmed accurate — the cleaner, more structured version Alan asked
for. Started with `SYSTEM_MECHANICS.md`, per Alan: "the overview of the
system mechanics and the logic that is in both, that's the first place
to start."

## Start here (2026-10)

Current work is on the **Tang Nano 20K** with the **sub (v4s) and flex
(v4sa) cell families**. The repo root `README.md` ("Where things
stand") explains how this line relates to the earlier Arria 10 line.
The documents that describe the current line:

- **`../sub/README.md`** — the sub/flex families: every cell, what was
  stripped and why, measured costs, the design rules (two roles = two
  ports), the merge core, the FlexGrid fixes and the second ports.
- **`unit_bringup_guide.md`** and **`playout_capture_v1.md`** — the small unit (Tang Nano 20K + SD card + ESP32): bring-up on the real board, WiFi control, the register map, wiring sheet and measured results. `../quickstart.py` is the first command after a clone.
- **`WIRING_REFERENCE_v1.md`** (ledger #1173) -- every ESP32 and Tang wiring arrangement used or planned (SPI link, SD slot, analog and digital sensors, direct mode with no ESP32, the HW-262 shield, the ESP32 SD card, the JTAG idea), with diagrams, pin tables and what was actually run on the board.
- **`ESP32_BITSTREAM_LOADER_v1.md`** (ledger #1177) -- loading a precompiled design into an FPGA from an ESP32: a separate, general method, kept apart from the UniCell architecture. A proposed route, NOT built.
- **`PRIOR_ART_AND_CONTRIBUTION_v3.md`** (v1, v2 kept; v2 is ledger #1181, v3 #1183) and **`NO_INTERRUPT_PARALLEL_TEST_PLAN_v3.md`** (v1, v2 kept; ledger #1177, v2 #1181, v3 #1183) -- what the project builds on and what it claims; and the planned tests for the no-interrupt and parallelism claims (a plan, no results yet).
- **`../nano/examples/card_tested/`** (ledger #1177) -- eleven designs tested on the card as plain ICM files (the ten group tests and the native cross/corner tiles), with `python3 tools/replay_card_icm_vm_v2.py` to replay them in the VM (#1179).
- **`WORKBENCH_USER_GUIDE.md`** (ledger #1302) -- a plain guide to the Workbench page (`nano/workbench_v7.py`): its tabs, the sequence with the real card, how to read the grid. `media/` holds the 34-second clip of it (`workbench_v7_demo.mp4`, `.webm`), made by `tools/workbench_clip_v1.py`.
- **`man/README.md`** and **`man/tang-nano-20k-getting-started.md`** —
  the card files (Arria 10 and Tang Nano 20K). They cover what the
  assembler reads (`native_width`, DSP primitives, `synthesis.nowidelut`,
  `cell_costs`) and how to flash the first deliverable, which is
  confirmed on the board.
- **`stripped-cell/ICM_V3_FORMAT.md`** and **`stripped-cell/ICM_VIX_FORMAT.md`**
  — the program formats with every current field. That includes the
  target-agnostic flags `second_output`, `second_downstream_mask` and
  `min_bit_width`, the one-number shift, and the per-target capability
  table.
- **`measurements/`** — raw data behind recorded figures:
  `nowidelut_sweeps_950/` (the synthesis-flow decision) and
  `flex_width_sweep_975/` (every flex cell's cost against width, the
  source of the Tang MAN's `cell_costs`).
- **`stripped-cell/design-notes/fp32_stage_map_second_ports.md`** — the
  fp32 add/multiply pipeline mapped onto cells (16 stages), with which
  stages are proven in RTL and FlexGrid.
- **`../tools/README.md`** — the Flex-Sub assembler and the Gowin
  measurement tools.
- **`../tests/README.md`** — how to run the suites, and the
  missing-`iverilog` trap.

## Contents (the Arria 10 / stripped-cell era references, 2026-08/09)

These remain correct for what they describe. They were written before
the Tang Nano line; `shared/DOCS_AND_STATIC_PAGES_AUDIT.md` says which
ones have fallen behind.


- **`shared/SYSTEM_MECHANICS.md`** — what's genuinely shared between both
  cell lines' RTL (gate computation, `cmd_latch` field alignment, firing/
  freeze principles), verified directly against both `.v` files.
- **`shared/ICM_FORMAT.md`** / **`shared/MIF_FORMAT.md`** — the portable
  program and arithmetic formats, target-agnostic by design, spot-checked
  against the actual generator/tile code.
- **`stripped-cell/CELL_INTERNALS.md`** — the stripped/nano cell's first
  ever standalone documentation. Built by reading `unicell_stripped_v1.v`
  directly, start to finish: full `cmd_latch` field usage, every
  mechanism (hold/memory, branch, programming, armed, ready/ack,
  relay/consume), port list, known bugs, real silicon numbers.
- **`stripped-cell/SUPER_CELL_INTERNALS.md`** — the super carrier
  shell's first standalone documentation (`unicell_super_v1.v`, built
  2026-08-15/16, `points.md` #320-#356). A genuinely different cell
  from the nano cell above: one physical shell, all 6 real cores
  (nano/RAM/adder/accumulator/comparator/latch) simultaneously,
  runtime-selected via `SUPER_LATCH`'s own `core_select` field, not
  synthesis-time fixed. Every field position verified two independent
  ways: bit-for-bit against real RTL test vectors, and mechanically
  re-derived straight from the RTL's own comments.
- **`stripped-cell/CORES_AND_WRAPPERS_REFERENCE.md`** — living
  cross-reference of every core/wrapper/addon built so far and what's
  actually been proven where, kept current as new pieces land.
- **`stripped-cell/ICM_V3_FORMAT.md`** — the ICM v3 program format for
  the super carrier shell (`SUPER_LATCH` encode/decode, the record/file
  format), `points.md` #336.
- **`stripped-cell/UNICELL_S_DSL_MANUAL.md`** — the Unicell-S DSL
  language reference (`place`/`define`/`expose`, the built-in tile
  catalog, user models via `--model`). Every code example in it was
  independently compiled and confirmed working before inclusion,
  `points.md` #349.
- **`full-cell/CELL_INTERNALS.md`** — the FULL cell's own field map and
  structure, built by reading `unicell64_v3.v` directly. Flags a real
  trap: the RTL's own header comment is known stale (wrong `auth_mask`
  position) — built from the file's own later "verified current" block
  instead.

- **`shared/TOOLCHAIN_SETUP.md`** — current Quartus/JTAG/Arria10 setup,
  replacing the stale `HARDWARE_SETUP.md` (which claimed "Linux is the
  primary platform," no longer true — Windows is currently
  authoritative). Genuinely shared regardless of which cell is being
  built.
- **`shared/design-notes/`** — a DIFFERENT category from everything
  above: concept-stage proposals, not yet built, nothing to verify
  against. Currently two entries: modular/composable cell builds +
  capability-aware `.icm` (the natural next step after #170's
  comparator gate) and the root Python dependency map (what depends on
  what, across the ~77 files still needing a real restructuring
  decision) — both captured deliberately unimplemented, matching
  Alan's own "needs careful planning" framing.
- **`stripped-cell/design-notes/`** — the same concept-stage-proposal
  category, for the super carrier shell / Unicell-S line and now the
  sub/flex line too. **Updated 2026-10-06:** about 40 design notes (command core, the VIX Carrier, the
  LLVM IR compiler, DSP timing, the tile designer, Composer's full
  editor, AI training buckets, and more), each dated and scoped at its
  own top; see the directory listing directly rather than an
  enumeration here, which would only go stale again.

See `../archeology/TRIAGE.md` for the full pass over everything else in
`archeology/` — most of it turned out to be genuinely cell-specific or
a different axis entirely (compiler/VM/application layer, not cell
mechanics), with reasons recorded rather than silently skipped.

## Keeping this current — real, standing self-audits, not assumed clean

- **`shared/POINTS_STATUS_AUDIT.md`** / **`_2.md`** / **`_3.md`**
  (#1-#330 / #331-#592 / #593-#999; part 3's quick reference is the
  current open list) — a curated map on top of `points/`'s own chronological
  ledger: what's done, what's genuinely still pending, what's an open
  thought-direction with no build started.
- **`shared/DOCS_AND_STATIC_PAGES_AUDIT.md`** (2026-09-07) — the same
  discipline applied to documentation and static HTML output itself:
  which "living" reference docs have fallen behind the real
  architecture, which static pages need real completion work, and
  which are genuinely finished as-is (a fixed historical snapshot
  isn't "stale" just because time has passed). Read this before
  assuming any doc here is current — it names the real gaps directly
  rather than leaving them to be rediscovered.

## Structure

```
docs/
  shared/          — genuinely shared between both cell lines
  stripped-cell/   — the nano / super-cell / VIX line, the formats, and design notes (incl. sub/flex)
  full-cell/       — the FULL cell's own documentation (CELL_INTERNALS.md)
  man/             — MAN files: one per physical card (Arria 10, Tang Nano 20K)
  shapes/          — SHAPE files: one per compiled design
  measurements/    — raw measurement data behind recorded figures
sub/README.md      — (repo root) the sub/flex cell families for the Tang Nano 20K
```

**Note (Alan, 2026-08-04):** the FULL cell is expected to be revisited
and made functional again, carrying back some of what's been discovered
on the stripped cell (the routing self-consistency approach from #155,
the armed/COMPLETE-LSB convention from #156 — both already noted as
candidates in `current/latest.md`'s NEXT list). `docs/stripped-cell/`
was written first specifically because it had zero prior documentation
and because its discoveries are expected to feed back into that FULL-cell
work — worth having the nano cell's own mechanics written down clearly
before adapting them elsewhere.

## Convention going forward

Each file here should be verified against the actual current RTL/code,
not carried over from an `archeology/` doc's prose as-is — several
`archeology/full-cell/docs/` files describe intentions or states that
were never fully implemented, or have since diverged from the real
Verilog (this is exactly why the sweep happened). A doc landing here
should say how it was verified, the same way `SYSTEM_MECHANICS.md` cites
exact file/line references rather than asserting from memory.

**Exception: `shared/design-notes/`.** That subfolder is deliberately
NOT held to the verified-against-code bar above — it's for concept-stage
proposals with nothing yet built to verify against. Each entry there
says so plainly at its own top, so the distinction from the rest of
`docs/` stays honest rather than diluting what "verified" means
everywhere else.

## Related repositories

- [alh-Imago/Imago-FPGA-Explorations](https://github.com/alh-Imago/Imago-FPGA-Explorations): applications built on the wirefab and the S-Core (GPS cleaning chain, sensor and protocol source, id routing), one folder per build with its own ledger.
- [alh-Imago/Onion](https://github.com/alh-Imago/Onion): the archive and compression tool (prior art is checked there before a new construction; the `.onion` kit format).
- [alh-Imago/Aether](https://github.com/alh-Imago/Aether): event-driven cells influenced by the path history of data.
