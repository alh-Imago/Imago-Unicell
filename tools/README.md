# Tools

> Nine one-off, demo and measurement scripts now live in [`experimental/`](experimental/README.md) (moved 9 Oct 2026). Mentions of them below use the old paths.

Standalone utilities and offshoots built alongside the Imago UniCell project.

## Closed rings on flex (ledger #1109)

`project_assemble_v1.py -s flex --allow-rings --ring-steps N --icm FILE`: (ledger #1110: `--ring-steps N` is mandatory; the generated ring stops after exactly N results and holds the Nth; the host gets `ring_stopped` and a `ring_release` pulse; without it the ring is refused) accept a design with genuine feedback. The edge that closes the ring (found by a walk from the host entries) is left out of the timing and operand-order analysis and kept in the wiring; a ring-entry ram that carries an io_name (the VM's inject point) gets a host port plus a merge in front of it; the cell named `result` is the observation point and becomes a fork (the ring AND the host port). The host must ack each result or the ring waits. Sub too (ledger #1111): `-s sub --allow-rings --ring-steps N` runs ONE lap, halts at the measure point and refires (no ring timing needed; tb `sub/verilog/tb_looped_cordic_closed_sub_v1.v`, tests `tests/vm/test_sub_ring_v1.py`). Without the flag a cycle is refused as before. Example: `nano/examples/looped_cordic_v1_closed_flex.icm-hier.json`; bench `sub/verilog/tb_looped_cordic_closed_flex_v1.v`; tests `tests/vm/test_flex_ring_v1.py`.

## VIXeN tools (ledger #1105/#1106)

- `project_assemble_v1.py --shell vixen` builds an array of the VIXeN carrier (dependencies derived from `unicell_vixen_v1.v`); `--shell vix` is the older carrier array, unchanged.
- `carrier_grid_v2.py --icm FILE --out DIR --top NAME [--carrier vixen|v1d]` turns an ICM design into a GRID of carriers in Verilog (ram / adder / branch), each configured by its 160-bit VIX_LATCH word, for simulation; `records_from_latch()` decodes those words back into ICM records (card -> VM). `make_carrier_subset_v3.py [--vixen]` cuts a carrier to the cores a design uses.
- `carrier_grid_v3.py` (ledger #1116): carrier_grid_v2 with the accumulator added (`keep=("ram","adder","branch","accum")`); used by the std-line ring-control proof (`tests/vm/test_std_ring_v1.py`).
- `standalone_grid_v1.py` / `standalone_pnr_v1.py` (ledger #1117): the same grid from standalone v4 shells, and its yosys (-nowidelut) + nextpnr report for the Tang Nano 20K.
- `board_loops_v1.py` (ledger #1118): builds the self-checking board bitstreams for the ring-controlled loops into `fpga/board_tests_loops/` (flex_ring, sub_ring, std_ring, mixed_pipe).
- `board_parallel_v1.py` (ledger #1180): builds the stall-free no-interrupt / parallel test bitstreams (T1 isolation, T4 independent copies, T5 shared port) into `fpga/board_tests_parallel/` (groups P, Q, R); `--groups`, `--only`, `--no-pnr`.
- `board_parallel_v2.py` (ledger #1182): clone of v1 with the storm lanes kept through synthesis (v1 let synthesis delete them); writes `fpga/board_tests_parallel_v2/`.
- `board_esp32_c1_v2.py` (ledger #1217): C1 stopwatch v2 (no artifact after an unanswered edge; tor/tof/inv counts); writes `fpga/board_tests_c1_v2/`. Built, not yet run.
| `board_direct_pulse_t4_v1.py` | T4 pulse width at the input pin (ledger #1224): Tang drives 12 pulse widths into the design's sensor input, counts how many are caught; builds `fpga/board_tests_pulse`. |
| `board_esp32_pulse_v1.py` | P1 pulse width into the ESP32 (ledger #1227), the mirror of T4: Tang sends 12 pulse widths (100 us to 37 ns); the ESP32 interrupt handler toggles an answer pin; builds `fpga/board_tests_esp32_pulse`. |
| `make_comparison_sheet_v1.py` | Builds the UniCell-against-ESP32 comparison workbook from the saved card results (ledger #1233): `fpga/board_results_comparison/unicell_vs_esp32_comparison_v1.xlsx`. |
| `kintex_tree4_pack_v1.py` | Builds the first Kintex-7 self-check kit (ledger #1234): the Tang std_tree4 design unchanged, a byte-for-byte compare of its report line inside the chip, LED result; writes `fpga/kintex7_tests/k7_tree4`. |
| `kintex_tree4_pack_v2.py` | Clone of the v1 kit output plus a BSCANE2 JTAG user register and OpenOCD read scripts (ledger #1239); writes `fpga/kintex7_tests/k7_tree4_jtag`. |
| `kintex_freeze_pack_v1.py` | Builds the freeze-and-read kit: the Tang std_tree4 grid with one freeze line and a snapshot port, a driver that freezes it at a programmed clock count, and a 1024-bit BSCANE2 register with OpenOCD scripts (ledger #1243); writes `fpga/kintex7_tests/k7_freeze`. |
| `cell_debug_clone_v1.py` | Clones the proven adder and RAM cell + shell files into debug versions (adder_cell_v4f, adder_shell_v1f, ram_cell_v4d, ram_shell_v1d) with one extra output port for the hidden registers (ledger #1247); writes into `fpga/verilog/`. |
| `kintex_freeze_pack_v2.py` | Clone of the freeze kit builder that uses the debug cells and an 84-word scan with the hidden state (ledger #1247); writes `fpga/kintex7_tests/k7_freeze_dbg`. |
| `kintex_freeze_pack_v3.py` | Freeze, save and load kit builder: load-capable cells, cycle-exact freeze, 86-word scan (ledger #1250); writes `fpga/kintex7_tests/k7_freeze_load`. |
| `cell_debug_clone_v2.py` | Clones the debug cells into load-capable v4g/v1g (adds `dbg_load_en`, `dbg_load_state`; ledger #1250). |
| `frontend/unicell_frontend_v1.py` | UniCell Bench: a local browser page with a design picker, two real shells (Build, Card), whitelisted buttons and a results window (ledger #1255, ICM panel #1260); see `tools/frontend/README.md`. |
| `replay_card_icm_vm_v3.py` | The card replay (every card-tested ICM on the VM against the real card's lines) on FlexGrid v2; v2 of the tool is kept (ledger #1272). |
| `vm_baseline_v1.py` | (`--grid flex2` for FlexGrid v2) Records, and later compares, the words the VM (FlexGrid or SuperGrid) delivers for every example ICM design; for checking that a new VM version changes nothing it should not (ledger #1269). |
| `vm_baseline_v2.py` | Clone of v1 (ledger #1276): a design added after the record was taken is listed as NEW and not counted as a difference. |
| `flexsub_icm_generate_v2.py`, `flexsub_icm_flex_v2.py` | Clones of the v1 generator and flex emitter (ledger #1277): a preloaded, unfed, non-fixed ram is a one-shot, not a constant (the standard reading, #1275). Callers not yet moved from v1. |
| `project_assemble_v2.py`, `kintex_icm_runner_v2.py`, `frontend/unicell_frontend_v2.py` | Clones (ledger #1278): the `--icm` path and the Bench use generator v2 and check against the original VM grid. Use these for new Kintex folders. |
| `project_assemble_v3.py`, `kintex_icm_runner_v3.py`, `frontend/unicell_frontend_v3.py` | Clones (ledger #1283): equal words in a row are counted by the hardware, not the VM. Use these for new Kintex folders. |
| `prog_table_vs_rtl_v1.py` | Compares the VM's per-core programming tables with the PROG_ID_* the standard RTL declares (ledger #1284); lists gaps. |
| `prog_table_vs_rtl_v2.py`, `prog_word_rtl_check_v1.py` | New (ledger #1305). v2 clones the table-vs-RTL list and adds mul, div, priority, merge and command (all 12 cores: every RTL PROG_ID is in the VM table). `prog_word_rtl_check_v1.py` simulates the real cells in iverilog, writes every id with random words through the cell's own programming channel and compares each programmed register with the VM's after the same words (adder, mul v5, div, priority, merge; needs iverilog). |
| `design_map_v1.py` (+ `flexsub_icm_generate_v3.py`, `flexsub_icm_flex_v3.py`) | Writes the neighbour map of a generated flex design (cells, CELL_ID, connections, faces, fingerprint) for the Walker (ledger #1285). The v3 generator/emitter write the same Verilog as v2. |
| `project_assemble_v4.py`, `kintex_icm_runner_v4.py`, `frontend/unicell_frontend_v4.py`, `walker_card_v1.py` | Clones/new (ledger #1286): the card reports a design fingerprint over JTAG, the folder carries design_map.json, the Walker compares them. Use these for new Kintex folders. |
| `project_assemble_v5.py`, `kintex_icm_runner_v5.py`, `flexsub_icm_generate_v4.py`, `flexsub_icm_flex_v4.py`, `design_map_v2.py`, `frontend/unicell_frontend_v5.py`, `walker_card_v2.py` | Clones/new (ledger #1289): WIRE WITNESSES. The generated design gets a read-only `witness` port (one sticky bit per connection, one per cell); the card read-back carries it; the Walker marks which neighbour connections the card itself saw a word cross and can write the card's SHAPE (`--shape OUT`, same format as the simulated Walker's, readable with `walker_card_v2.read_card_shape`). Use these for new Kintex folders. |
| `project_assemble_v6.py`, `kintex_icm_runner_v6.py`, `frontend/unicell_frontend_v6.py` | Clones (ledger #1291): a wide vector set (`vectors_wide.txt`, 16 words per entry, plus and minus) so every data-dependent path is used; `walk_card.sh` runs both sets and then `walker_card_v2.py`, writing `walk_report.txt` and `card.shape.json`; the Bench has a **Walk the card** button for it. Use these for new Kintex folders. |
| `project_assemble_v7.py`, `std_icm_generate_v2.py`, `frontend/unicell_frontend_v7.py` (page `frontend/page_v2.html`) | Clones (ledger #1336): the carrier build's **Mode A**. `project_assemble_v7.py -s carrier --icm F --tap-io NAME --keep mul,comparator` keeps the named cores in the trimmed VIXeN carrier IN ADDITION to the cores the design uses (those are always kept; the design file's header `cores_used` lists them). Names: the ICM names (accumulator, comparator, sequencer, multiplier, divider) or the carrier's (accum, compare, seq, mul, div), plus nano, adder, ram, latch, branch, priority, corner, cross, merge, command; an unknown name is refused with the list, and `--keep` with any family but `-s carrier` is refused. `GRID.json` records `keep` (the final set) and `keep_extra` (the ones added). A kept core the design does not use only makes the carrier bigger: the grid generator still configures only ram, adder, branch and accumulator, and refuses a design that needs any other core. The Bench v7 has the same choice as a tick-list under **Build as: Trimmed carrier grid**; it writes Verilog for simulation to `<demo>/carrier_builds/<name>`, not a card project. Tests: `tests/vm/test_carrier_keep_v1.py`, `tests/vm/test_frontend_v7.py`. |
| `core_id_consistency_v1.py` | New (ledger #1337): checks that every place that names a core by NUMBER agrees with the RTL it belongs to, and that all ICM files agree with both. Two numberings exist and both are fixed: the original SUPER shell (ICM v3, the composer's `core_select` bar: ram 1, adder 2, ...) and the VIX carrier (the grid generator, the VM's carrier model: adder 1, ram 2, ...). ICM files name the core, so the difference does not reach a build. `python3 tools/core_id_consistency_v1.py` prints both numberings and exits 1 on any disagreement within a lineage. Test: `tests/vm/test_core_id_consistency_v1.py`. |
| `workbench_clip_v1.py` | New (ledger #1302): records a clean clip (`.webm` and `.mp4`) of the Workbench grid only, CORDIC under a simulated-card SHAPE: `python3 tools/workbench_clip_v1.py OUTNAME`. Needs iverilog, playwright with Chromium, ffmpeg. |
| `kintex_sizing/size_carrier_k7_v1.sh` | New (ledger #1304): sizes the VIX carrier position for the Kintex XC7K480T by yosys `synth_xilinx` (synthesis only, no place and route). Needs a native yosys (`/usr/bin/yosys`, apt); the YoWASP yosys here cannot run ABC. |
| `kintex_icm_runner_v1.py` | Wraps a generated flex ICM design for the Kintex card: pins, reset, JTAG feed / read of entries and exits, the VM's expected answers, a self-check simulation (ledger #1259; front-end ICM panel #1260); called by `project_assemble_v1.py --icm` when the card's flow is openxc7. |\n| `man_gen/gen_kintex7_ypcb00338_man_v1.py` | Writes the MAN file and xdc for the Kintex-7 card (ledger #1235): `docs/man/kintex7-ypcb00338.man.json`; `--check` for drift. |
- `board_esp32_c1_v1.py` (ledger #1211): test C1, the Tang as stopwatch and signal generator for an ESP32 interrupt handler; writes `fpga/board_tests_c1/` (c1_quiet, c1_storm). Built, not yet run.
- `board_direct_latency_t3_v1.py` (ledger #1209): test T3, two input pins (jumpers 86 -> 72 and 53 -> 71); writes `fpga/board_tests_latency3/`. Card run passed (#1210).
- `board_direct_latency_v2.py` (ledger #1207): clone of v1 with a loop-back pre-check (`pre=`, `res=L`) and LED4/LED5 showing pins 86/72; card run passed (#1208).
- `board_direct_latency_v1.py` (ledger #1206; first card run failed, #1207): test T2, edge on a real input pin to the design result, counted on the chip; writes `fpga/board_tests_latency/` (lat_idle, lat_busy). Needs one jumper Tang pin 86 to pin 72.
- `board_sub_tiles_v1.py` and `board_sub_carrier_v1.py` (ledger #1184): board bitstreams for the sub-family cross/corner tiles (own six-stream shim, `--bite` control) and for flex -> sub -> flex -> trimmed carrier -> flex; write `fpga/board_tests_sub_tiles/` and `fpga/board_tests_sub_carrier/`.
- `board_sub_carrier_div_v1.py` (ledger #1186): clone of board_sub_carrier_v1.py with the carrier DIVISION core in the middle (`fpga/board_tests_sub_carrier_div/`).
- `nano/join_pass_v1.py` (used by the `vixen` compile target) sets `join_mode` where a fixed constant feeds a two-face adder/mul/div.

## `project_assemble_v1.py` — real N-cell Quartus project generator

Given a MAN file (a card's own real capabilities, see `docs/man/`)
and a cell count, generates one complete, self-contained folder ready
to import directly into Quartus: every real Verilog source file
needed, a newly-generated top-level RTL file instantiating N
`unicell_super_v3` cells in a real, cardinally-wired row-major grid,
and matching `.qsf`/`.sdc` files (built on this project's own proven
flat-file-path template — see `points.md` #538).

```bash
python3 tools/project_assemble_v1.py --man docs/man/mustang-f100-a10.man.json --cells 500
```

**Two real extensions, `points.md` #567:**
- `-S`/`--single-core <name>` — generate an array of ONE real core
  type instead of the full 8-core shell (a card of pure RAM cells, or
  pure nano cells, no shell overhead at all). Real options: `ram_cell`,
  `adder_cell`, `accumulator_cell`, `compare_cell`, `latch_cell`,
  `sequencer_cell`, `branch_cell`, `unicell_stripped`.
- `-x`/`--core-path <dir>` — real, configurable source directory for
  core files (default: `fpga/verilog`). Files are matched by base
  name only, ignoring version suffixes (`_v1`/`_v2`/etc.) — the
  highest real version found at that path wins automatically.
- `-P`/`--probe [NAME]` — include a real ISSP debug probe, optionally
  naming the instance (default `DEBUG_PROBE` if `-P` given with no
  value). **Omitted by default** — the LED-based anti-pruning check
  works completely independently of the probe (confirmed: a no-probe
  build compiles with genuinely zero errors, no `issp` reference
  anywhere), so for a pure resource/timing measurement the probe is a
  real, optional extra, not a requirement. When included, prints a
  real reminder to generate the `issp` IP in Quartus before compiling
  (same real `probe_width=2`/`source_width=1`/no-clock configuration
  used throughout this project) -- without that step, Analysis &
  Synthesis fails with `undefined entity "issp"`.

This is deliberately NOT the Composer (a separate, visual tool that
arranges an already-compiled design; RTL generation is explicitly out of
scope for it; built for flex layouts at #1003-#1004 as the front panel's
`/composer` over `tools/flex_layout_view_v1.py`, see `docs/stripped-cell/
design-notes/composer_layout_viewer_scope.md`) and NOT the Walker (a live, hardware-discovery
tool for mapping a *programmed* chip's own real topology cell by
cell — see `points.md` #501). This tool's own job stops at "produce a
real, buildable Quartus project" — it does no placement/routing
optimization (Quartus's own fitter does that regardless) and wires no
live host connectivity.

A real, already-confirmed risk (Quartus pruning logic it can prove
unreachable, `points.md` #528/#550) is guarded against directly: one
real, unconstrained top-level input feeds the array's own entry cell,
and every cell's own outputs are XOR-reduced into one real, observable
output — so nothing in the array can be silently optimized away. See
`points.md` #552 for the full real build/verification history.

**Two more modes (2026-10):** `--target yosys` writes a `.ys` script
instead of `.qsf`/`.sdc` (`points.md` #663), and `-s/--family
flex|sub|nano` builds from the stripped Tang Nano families instead of
the shell lineage. That path is handled by the Flex-Sub tools below.
The help text (`-h`) lists every flag with its ledger reference.

## The Flex-Sub assembler (Tang Nano 20K; ledger #921-#986)

These tools are reached through `project_assemble_v1.py`'s `-s` flag.
With `-s` absent (or `-s nano`), every existing mode is byte-identical
to before (#921). The cells are in `sub/verilog/`; see `sub/README.md`.

| file | job |
|---|---|
| `flexsub_assemble_v1.py` | **Step 1.** An N-cell chain of one cell type (`-s flex -S adder --cells 100`), with the generated top, `.ys`, `build.sh` and `ASSEMBLY.json`. Every instantiation is checked against the cell's real parsed port list. It also owns the `-nowidelut` resolver (`resolve_nowidelut`) and the multiplier ladder. |
| `flexsub_mixed_v1.py` | (ledger #1114) Mixed-family designs: blocks tagged `"family": "flex"`/`"sub"` in an ICM-VIX file are cut into regions, each built by its own generator, and the sub bridge is inserted on every crossing automatically. `project_assemble_v1.py --icm FILE` calls it by itself when a tag is present. Example `nano/examples/mixed_flex_sub_flex_v1.icm-hier.json`; bench `sub/verilog/tb_mixed_flex_sub_flex_v1.v`; tests `tests/vm/test_mixed_blocks_v1.py`. |
| `flexsub_mixed_v2.py` | (ledger #1162) v2 of the above = v1 plus `"family": "std"` / `"carrier"` regions (standard line on the standalone shells / the trimmed VIXeN carrier). A std-line region is built by its own grid generator and joined to its flex neighbour by the stateless adapters of `sub/verilog/flex_std_adapter_v1.v` (#1160) at its outside faces, with `ext_ready` exported by `grid_ext_ready_v1.py`. `project_assemble_v1.py --icm` now calls v2. Example `nano/examples/mixed_flex_std_flex_v1.icm-hier.json`; tests `tests/vm/test_mixed_std_regions_v1.py`. |
| `flexsub_mixed_v3.py` | (ledger #1171) v3 = v2 plus the DIVISION core in std / carrier regions (with `carrier_grid_v4.py` and `standalone_grid_v2.py`); `board_mixed_div_v1.py` builds the card bitstreams, `board_tiles_v1.py` (#1169) and `board_mixed_std_v1.py` (#1168) the others. |
| `export_card_icm_v1.py` | (ledger #1177) writes the ten group-test designs that ran on the card as plain ICM v3 files (`nano/examples/card_tested/`) with an index of inputs, VM words and the card's result line. |
| `replay_card_icm_vm_v1.py` | (ledger #1177) loads each of those ICM files into the VM's flex grid, feeds the streams and checks the words against the index and the card's count and first words. |
| `export_card_icm_v2.py`, `replay_card_icm_vm_v2.py` | (ledger #1179) v2 adds the native cross/corner tiles design (several entries and exits, read round-robin like the card's shim) in a separate `multi_stream_designs` list; the v1 pair is unchanged and still passes. |
| `flexsub_icm_netlist_v1.py` | Read-only (`splice_crosses` gives each used direction of a `cross` or `corner` tile a one-tick slice node tagged `wire_tile`, #999/#1035; the flex and sub emitters group a tile's slices into one native `cross_cell_v4sa` / `corner_cell_v4sa` / `_v4s` instance, #1165; a corner pairs its faces by `turn`). It derives the real netlist from an ICM-VIX or v3 file (cell masks plus grid position; the `connections` list is advisory) and says what each family can and cannot express (#923). |
| `flexsub_icm_generate_v1.py` | **Step 2, `sub`.** `-s sub --icm FILE` generates the design as fixed-latency hardware: one cycle per cell, early operands padded with relay cells, add-ons as wiring, merges as gated ORs, branches lowered onto `branch_cell_v4s`, a tick-driven sequencer, and the level-source rule (#925-#940). Its `plan()` is also the single source of truth `FlexGrid` reads. |
| `flexsub_icm_flex_v1.py` | **Step 2, `flex`.** `-s flex --icm FILE` generates handshake hardware: eager forks for fan-out, joins for two-operand cells, constants as fixed-mode rams, merge cores per merge, second ports where flagged (#944-#981). No padding is needed. |
| `flex_layout_v1.py` | A layout engine for hand-designed flex structures: cells and links on a grid, `route()`, the generator's hop model, and `balance()`, which removes the operand-arrival ties the generator refuses and enforces "minuend first" (#989); `route_nets(..., use_cross=True)` lets a route cross another at right angles through a `cross` tile (#999) |
| `flex_layout_view_v1.py` | The Composer's layout side (#1003, #1004): imports an ICM file (v3, v4 or VIX) or starts a blank board (`Layout.new`); `add_cell`, `set_config` (checked by encoding the SUPER_LATCH), `join(a, b, out, role)` with output ports (out, second, low/equal/high) and input roles (in, set/clear/toggle, inc/dec) from which every direction field is derived, `unjoin`, `delete_cell`, `set_minuend`, `balance`; `move` re-routes and re-balances or refuses with nothing changed; `place_block` puts a saved design in as one unit whose io-named cells are its ports (`move_block`, `unpack_block`, `delete_block`); `undo`; `save` writes ICM v3, or ICM-VIX when the design holds blocks (`to_vix`, read back by `read_design`, so blocks survive). Priority/command cells, and a nano using the reserved up/down face bits, are pinned. `--builder fp_add/fp16` loads a layout built by Python. The front panel's `/composer` page is its UI; blocks are editable in place and report `block_status` (standard / non-standard; function standard / intact / broken / unchecked against the model's reference vectors, #1032); `save_model` / `make_vectors` write a library model with its vectors |
| `flex_layout_sim_v1.py` | The Composer's step-through (#1005): `StepSim(layout)` runs a design in FlexGrid; inputs are the io-named cells nothing joins into, outputs the io-named cells that join nowhere; `inject`, `step(n)`, `run` (until it settles), `run_items` (item after item, carrying on from the next one not yet injected); constants are offered again with every item, as in `run_vm`; `state()` gives every cell's value and valid flag with its square |
| `composer_stdlib_v1.py` | Builds the Composer's standard library `nano/library_std/` (#1032): add, sub, mul, `lif4`, `fp16_add`, each an ICM model with io-named ports and `<model>.test.json` reference vectors recorded in FlexGrid. Re-run it to rebuild after a builder changes |
| `ot_w2_v1.py` | The 1D Wasserstein-2 distance engine (#1034, after Mirauta et al., arXiv:2610.04091): two sorted signatures of n Diracs (integer positions, weights summing to T) in, exact `T·W2²` out. The north-west corner walk becomes a Batcher odd-even merge of cumulative-weight breakpoints, each carrying a signed position step; then running sums, squares, weights and an adder tree. `w2_nwca` / `w2_ref` references, `w2_engine`, `w2_grid`. Order-free (a − b as a + (−1)·b). n = 4: 5,584 cells, 675 hops, exact in FlexGrid; the RTL check waits on the generator accepting ties on add/mul |
| `fp_add_v1.py` | The whole fp adder from flex cells: `fp_add(g, fmt, ...)`, parametric in `FpFormat` (#990). Normals and zero (#990), inf / nan / overflow (`specials=True`, #1001), subnormals (#1006), the five IEEE rounding modes (`rounding=`, #1007); fp64 on a 64-bit word (#1027) |
| `fp_add_tight_v1.py` | The same adder tightly placed as a U: fp16 1,702 -> 1,531 cells, bit-exact in all five modes (#1026, #1027 for fp64) |
| `fp_mul_v1.py` | The fp multiplier from flex cells: fp16 in all five modes with subnormals, zeros, inf, nan, overflow (#1008); fp32 on a 64-bit word (#1011) |
| `fp_mul_tight_v1.py` | The multiplier tightly placed: front block (#1013), the whole multiplier (#1014), folded into a U (`fp_mul_tight_u`, #1016): fp16 5,805 -> 1,103 cells |
| `fp_compare_v1.py` | The fp comparator from flex cells: -1 / 0 / +1, 2 for unordered (nan); fp16, bfloat16 (#1009), fp32 on a 64-bit word (#1011) |
| `fp_compare_tight_v1.py` | The comparator tightly placed: 641 -> 74 cells (#1012) |
| `netplace_v1.py` | Places a small netlist of flex cells on a `Grid` by Alan's rule: each path its own line, joined one at a time, a crossing tile wherever two lines meet (#1008; from the adder's special-value block, #1001) |
| `tightplace_v1.py` | Tight placement from a hand-drawn text map: neighbours on the map are linked directly, only the other connections are routed, lane stubs keep nothing walled in (#1013) |
| `board_tests_v1.py` | The on-board test package: a self-checking bitstream per test (fixed input stream, captured output, expected words from FlexGrid, a verdict line on the serial port), with its batch file and results collector (#1023, #1024) |
| `board_groups_v1.py` | The board tests grouped into two bitstreams of five, one load per power-up, with a rotating selector (#1025) |
| `fp_assembler_v1.py` | The open fp assembler: `FpFormat` (FP32, FP16, BF16, or custom) and parametric normalise / align-with-sticky / round blocks whose counts and constants are computed from the format (#989; design note `docs/stripped-cell/design-notes/fp_assembler_open_design.md`) |
| `flexsub_compile_v1.py` | Compiles LLVM IR for sub/flex. It uses the stock compiler and rewrites VM-only mode-2 priorities to strict mode 0 with ranks, and marks the result cell. `--min-bit-width N` (#929/#930/#940/#958). |

```bash
python3 tools/project_assemble_v1.py -s flex -S adder --cells 100 --man docs/man/tang-nano-20k.man.json --output build/chain
python3 tools/project_assemble_v1.py -s flex --icm nano/examples/cordic_z_convergence.icm-hier.json --man docs/man/tang-nano-20k.man.json --output build/cordic
python3 tools/project_assemble_v1.py -s sub  --icm nano/examples/parallel_reduction_tree.icm-hier.json --man docs/man/tang-nano-20k.man.json --output build/tree
```

Flags that matter here:

- `-w N` sets the width (flex only). Without it the MAN's `native_width`
  is used (18 on the Tang). A MAN without that field gives 32. With no
  MAN and no `-w`, `-s flex` is an error (#914/#934).
- `--nowidelut` / `--wide-lut`: `-nowidelut` is the default whenever the
  MAN says the toolchain supports it. It is refused on the Arria 10
  path (#952).
- `--mul auto|lut|dsp` (`--icm`): auto uses the DSP cell while the MAN
  lists a usable primitive with blocks left, then the LUT multiplier,
  then refuses (#941/#942).
- `--merge-mode SPEC` (`-s flex --icm`): `arbitrate` (default) or
  `join-or`, set per merge consumer (#955/#957).
- `--no-align` (`-s sub --icm`): a negative control that skips operand
  padding.

**Limits:** the `--icm` generators build 32-bit designs (the step-1
chains honour `-w`). Cycles with a data-dependent exit are refused.
Some cell combinations are refused with a reason rather than guessed:
for example, a constant into an accumulator's inc/dec, a sequencer
into a two-operand cell on sub, or a second-port cell as a design exit.
Every result above is simulation plus synthesis or place-and-route,
not silicon.

## Measurement tools (Gowin, open toolchain)

All of these need `yosys`. The place-and-route ones also need
`yowasp-nextpnr-himbaechel-gowin` (pip; the apt `nextpnr-gowin` only
covers GW1N, #889). They write only to temporary folders unless noted.

| file | measures |
|---|---|
| `flex_width_sweep_v1.py` | every flex cell at W = 4…32: single cell (`-nowidelut` and wide-LUT), 3x3 array, and second port built. Writes `docs/measurements/flex_width_sweep_975/costs.json`, which feeds the Tang MAN's `cell_costs` (#975/#976) |
| `measure_cell_width_v1.py` | one flex cell at 32 vs 18 bits, in both synthesis flows, counting MUX2_LUT cells too (#948/#949) |
| `measure_synth_flow_v1.py` | real place-and-route of a cell, default flow vs `-nowidelut`, LFSR-wrapped so Fmax is credible (#949) |
| `measure_flag_across_families_v1.py` | the `-nowidelut` effect on sub, flex and the original nano family (#950) |
| `measure_flag_pnr_v1.py` | real place-and-route of every sub and flex cell, both flows (#950); raw logs in `docs/measurements/nowidelut_sweeps_950/` |
| `gowin_sizing/size_cells.sh`, `size_carrier.sh` | the ORIGINAL cells and VIX carrier on the GW2A, full and lean (#886/#887; synthesis only) |
| `gowin_sizing/gen_mesh_top.py`, `run_mesh_sweep.py` | pin-bound wrappers and the N=1 / 3x3 place-and-route sweep of the original standalone cells (#889) |
| `gowin_sizing/build_adder_v4sa_scaling.sh` | the 1-cell and 100-cell flex adder chain place-and-route (#908/#910) |
| `gowin_sizing/build_unit_bitstream.sh` | a generated small unit (sd_unit_top_v1 output) -> flashable Tang Nano 20K bitstream (yowasp-yosys for block RAM; #1036) |
| `gowin_sizing/build_smoke_bitstream.sh` | the flashable Tang smoke-test bitstream, end to end, with a pinned seed (#892/#896) |

**Measurement pitfalls the ledger records:** observe every output bit
(XOR-reduce them), or the synthesiser legally deletes the logic you
are measuring (#889/#902/#908). A flattened shared-stimulus chain
understates live-config cells, so use the bare-cell convention for
per-cell cost (#922). Do not project costs from the wide-LUT flow
(#975).

## `man_gen/gen_tang_nano_20k_man.py` — the generated Tang MAN

This regenerates `docs/man/tang-nano-20k.man.json` and `.cst` from the
Apicula chip database, yosys's own cell declarations and the sweep
data. `--check` exits 1 if either committed file is stale. It needs
`pip install apycula msgpack`; pin apycula to 0.32 to reproduce the
committed file (#975). See `docs/man/README.md`.

## The local browser tools share one look (`nano/ui_theme_v1.py`, ledger #998)

The front panel (`python3 nano/frontend_v2.py`, port 7421; running `frontend_v1.py` now starts v2 too, its pages are kept for the tests: Start, MAN file, Create cells, Walker, Other tools, Composer, Hex-N, Manual; the Hex-N tab holds the unit-file check, serial VM, demo export, programmer plan and the assembler status) and the
workbench (`python3 nano/workbench_v7.py` now, v1 is the original; port 7420) use one stylesheet and one header/nav from `nano/ui_theme_v1.py`.
That module is presentation only. A new page should call `ui.page(title, body, active=...)` rather than carry its own CSS.

## `shape_extract_v1.py` — real cell-to-cell adjacency extraction

Given a top-level Verilog file, extracts the real cell-to-cell
adjacency graph — which instances exist, their role (programmable
substrate / host-interface / fixed connection point, per the SHELL/
CORE/ADDON/HOST-INTERFACE taxonomy), and every direct, real
point-to-point wire connection between them. Pure RTL-source analysis
— no Quartus, no `.sof`, no hardware needed at all.

```bash
python3 tools/shape_extract_v1.py <verilog_file> --card-id <id> -o <output.shape.json>
```

**Real, honest limitation, not a minor edge case:** this does NOT
trace through registered or conditional logic — only bare wire-to-wire
connections. A relationship mediated through an `always` block (a
common pattern in this project's own RTL) is invisible to it. See
`docs/shapes/README.md` for the full real schema and the specific,
real example this limitation was found against.

**Real, important distinction from the Walker:** this is a static,
source-level tool — it tells you what the RTL's own wiring *says*
should be connected, not what a real, programmed chip's fitter
actually placed or whether `CELL_ID` values stayed consistent across
builds. See `points.md` #551 for the real correction made once this
distinction became load-bearing.

## `placement_extract_v1.py` — real physical bounding boxes from Quartus

Given a SHAPE file (above) and Quartus's own real Control Signals
report, produces real per-instance physical bounding boxes — where
each cell's own logic actually landed on the die. See
`docs/shapes/placement/README.md` for the generation instructions,
schema, and the real history of why Quartus's "Back-Annotate
Assignments" feature was tried first and found insufficient
(`points.md` #456/#457).

## `chaos_topology_v1.py` — genuine random-topology exploration

Random core assignment, random valid wiring, real data fed in, watched
through the real VM — not a generated narrative about what a random
topology might do. Every cell's own required config fields are always
populated with SOME valid random value (guaranteeing it loads into a
real `SuperGrid`), but nothing about whether its wiring "makes sense"
is guaranteed — that's the point. Some cells offer into empty space,
some never fire, some form real chains by pure chance, all genuinely
observed, not designed.

## onion/ (git submodule → github.com/alh-Imago/Onion)

**Onion 🧅 — Adaptive Layered Compression Engine**

A self-contained file compression engine with a layered pipeline architecture:
RLE → LZ77 → Huffman → AES-256-GCM. The Strategist analyses input entropy before
compressing; the Gain Monitor prunes layers that don't help. Archives are
fully self-describing with a signed metadata block.

This directory is a git submodule pointing at its own repository
(`github.com/alh-Imago/Onion`), not a plain copy — the tool is developed
there independently and updates pull straight through here. After cloning
this repo fresh, run `git submodule update --init --recursive` to populate
it (it will appear empty otherwise). See `onion/README.md` for full
documentation once populated.

Each tool that isn't a single script lives in its own subdirectory with
its own README, setup, and dependencies. None require the UniCell VM or
hardware to run, except where noted above (Quartus, for `placement_extract_v1.py`
specifically).
- `esp32/unicell_unit_bridge/` -- Arduino sketch: ESP32 as SPI master to the small unit (docs/unit_bringup_guide.md).
- `esp32/unicell_unit_web/` -- Arduino sketch: WiFi web control of the small unit (run, SD load/save, status; docs/unit_bringup_guide.md, WiFi section).
- `sd_unit_top_v1.py` -- ledger #1036: wrap any flex design (an ICM) in the SD-card + ESP32-SPI small unit; writes a Tang Nano `unit_top.v`, pin file, lane map and README (docs/playout_capture_v1.md).

## `alu_ladder_v1.py` -- the measured tables of `docs/measurements/ALU_LADDER.md`
`python3 tools/alu_ladder_v1.py [--write|--check]` builds the cell-cost and board-unit tables from `docs/measurements/flex_width_sweep_975/costs.json` and the committed `fpga/build/unit_*_v1/unit_top_report.json`; `--write` puts them in the page, `--check` fails if the page is out of date (run it after rebuilding a bitstream).

## `make_package_v1.py` -- the one-stop download (zip and .onion)
`python3 tools/make_package_v1.py [--onion]` builds `dist/unicell-kit-<date>-<commit>.zip` (every tracked file + the Onion tool + START_HERE.txt) and, with `--onion` and the `onion` command available, the same tree as a `.onion` packed by the tool inside it, round-trip checked. Unzip, then `python3 quickstart.py --install`. The `.onion` is packed with `--no-audit` because Onion's audit block overflows its 16-bit length field on a tree this large (about 1,650 files); a bug in Onion, not in the package.

## `verilog_versions_v1.py` -- index of older core versions
Writes `fpga/verilog/VERSIONS.md`: for every versioned core family, what still names each older version (so it is clear which can be archived safely).

## `nor_adder_v1.py` -- a 32-bit adder from NOR-built gates only
`python3 tools/nor_adder_v1.py --measure` rebuilds the hand-drawn Kogge-Stone tile (17 `nano` gates + relay/shift cells), assembles it and the dedicated adder cell against the Tang Nano 20K MAN, runs yosys and FlexGrid, and writes `docs/measurements/nor_adder_v1.json`; `--check` fails if that file is out of date. `build_folded()` is the near-square layout used for the carrier-line cost (Table D). Proof of correctness: `tests/vm/test_nor_adder_v1.py`.

## `nor_adder_3d_v1.py` -- the NOR-built adder in a six-neighbour grid (VM only)
`python3 tools/nor_adder_3d_v1.py --measure` searches layouts of the same adder in `nano/experimental_3d_nor_v2.py` (gate and shift cells on a six-face grid), checks the best against real addition and writes `docs/measurements/nor_adder_3d_v1.json`; `--check` fails if the file is out of date. Tests: `tests/vm/test_nor_adder_3d_v1.py`. Thought experiment: no RTL.

- `std_icm_generate_v1.py` (ledger #1123): ICM -> standard line. `project_assemble_v1.py -s std --icm F [--allow-rings --ring-steps N]` (standalone v4 shells) or `-s carrier` (VIXeN trimmed to the cores used). Ring control comes from `nano/std_ring_control_v1.py`; `GRID.json` carries the io map.

- `board_designs_v1.py` (ledger #1124): self-checking card bitstreams of designs built by `-s std` (4-input sum tree; looped CORDIC with generated ring control) -> `fpga/board_tests_designs/`.

- `board_designs_v1.py --family carrier` (ledger #1127): the same two designs on the trimmed VIXeN carrier -> `fpga/board_tests_designs_carrier/`. `std_icm_generate_v1.py` also normalises DSL output (`normalise`) and makes the observed cell a hold ram (`observe`).

- `board_serial_probe_v1.py` (ledger #1130): cell-free bitstreams that stream CRC-32-framed lines, plus `check_probe.py`; measures the serial line to the PC by itself -> `fpga/board_serial_probe/`.

- `board_serial_probe_v2.py` (ledger #1131): the probe with LED1 = card is transmitting, and a read of every other ttyUSB when silent -> `fpga/board_serial_probe_v2/`.
- `serial_capture_v1.py` + `board_runner_v2.py` (ledger #1138): the Python raw serial reader (opened before the load) and a tool that gives a board-test folder a `run_all_v2.sh` using it, replacing the `stty`+`cat` reader that stalls on the Tang Nano 20K (#1137); see `hardware/tang_nano_20k/`.

- `flex_scan_net_v1.py` -- clones flex cells with a scan chain and joins them (ledger #1145); `flex_scan_check_v1.py` -- A/B simulation of capture and restore through it, with deliberate breaks.
- `board_scan_v1.py` -- card top (scan controller, image memory, CRC, UART) and `SimCard`; `scan_host_v1.py` -- PC side of the CRC-framed capture/restore protocol (+ `FaultLink`); `scan_flow_check_v1.py` -- the whole flow with damage on the wire (ledger #1146).
- `scan_pty_bridge_v1.py` -- the simulated scan card behind a pseudo serial port (to run `fpga/board_tests_scan/scan_card_host.py` without the board); `fpga/baselines/looped_pure_v1/` -- the usual-FPGA looped CORDIC wrapper (ledger #1147).
- #1151: tools/scan_swap_v1.py, board_scan_v2.py, flex_scan_net_v2.py, scan_host_v2.py, scan_flow_check_v2.py -- LaTeX-design scan kit (fpga/board_tests_scan_latex/).
- #1156: tools/scan_image_v1.py -- pack/unpack/show the single self-describing state file (tests/vm/test_scan_image_v1.py).
- #1159: tools/vm_state_bridge_v1.py -- card/simulator state file <-> VM (FlexGrid) for the LaTeX design (tests/vm/test_vm_state_bridge_v1.py).
- #1160: sub/verilog/flex_std_adapter_v1.v (+ tb, tests/vm/test_flex_std_adapter_v1.py) -- flex <-> std/carrier handshake adapters.
- #1162: tools/grid_ext_ready_v1.py -- adds the `ext_ready` output (each cell's ready_out at its outside face) to a generated std / carrier grid; used by flexsub_mixed_v2.
- tools/yosys_stat_v1.py (ledger #1164): cell_counts() reads yosys stat in both layouts; run_text() runs yosys with -l and returns the full log (this yosys cuts stdout short).
