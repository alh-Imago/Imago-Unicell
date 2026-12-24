# wirefab - wire-by-data cell fabric (offshoot of S-Core)

Applications built on the wirefab and the S-Core (the GPS cleaning chain first) are kept in their own repository, [alh-Imago/Imago-FPGA-Explorations](https://github.com/alh-Imago/Imago-FPGA-Explorations), one folder per design. The ledger of record stays in this repository. The GPS chain files themselves are archived in `s-core/archive/gps-chain/`.

Working name. An idea from Alan (12 Dec 2026): a field of identical **1-bit cells** (S-Core style) in which the wiring is itself found by the fabric, with no central router and no addresses. A request sends a **scout wave** outward; the first arrival claims each cell; a **backtrace** locks the winning path; data then streams bit by bit; the **last bit (tail) releases the path** as it passes. Compute cells hold a tiny **truth table**, so a few cells plus the wires the fabric finds between them make a working circuit.

Status: a **Python model** (cycle-level; ledger #1928) and a first **Verilog version in `rtl/`** (ledger #1929) simulated with iverilog and synthesized with yosys. Nothing has been placed and routed, timed or run on a card, so whether it fits and runs on the Tang Nano 20K or the Kintex is not known. Everything below is **measured** (in the model or in the simulation and synthesis logs named) unless marked *plan*. Branch: `S-Core_go`.

The second half of the original idea, a phase-locked / timing-based cell (information in timing, not words on buses), is **not modelled yet** (*plan*).

## Files
| file | what |
|---|---|
| `wirefab_v1.py` | first model: wires only (kept unchanged) |
| `wirefab_v2.py` | v1 plus compute cells, node ports, group setup barrier and rollback |
| `run_experiments_v1.py`, `results_v1.txt`, `render_v1.py`, `snapshot_v1.png` | the v1 experiments, as first run |
| `run_experiments_v2.py`, `results_v2.txt` | the same experiments on v2 (endpoints are now nodes, paths are wire cells only) |
| `slice_demo_v2.py`, `demo_results_v2.txt`, `slice_demo_v2.png` | what a small slice of compute can do (below) |
| `test_wirefab_v2.py` | quick checks: `python3 -m pytest s-core/wirefab/test_wirefab_v2.py -q` |
| `rtl/` | the Verilog: `wf_cell.v` (wire cell), `wf_nodes.v` (compute cell, source, sink), `tb_wirefab.v` (hex grid plus loader), `run_sim.sh`, `run_synth.py`, `rtl_results_v1.txt`, `rtl_synth_v1.txt` |

## The cell (modelled)
*(The Python model's flip-flop estimate below was a plan figure; the Verilog is bigger, see "Verilog" below.)*

Wire cell: lock owner, in-face, out-face, back-pointer, 1 data bit and valid, one wave-mark slot (about 22 flip-flops). Compute cell: an 8-bit output table and an 8-bit next-state table over (a, b, state), one state bit (reset when the tail goes through), input ports on fixed faces. Example: the serial adder is sum table `01101001` and carry table `00010111`, 16 bits of configuration; XOR is `00111100`.

## A slice of compute (20 x 12 cells, 240 cells)
Every answer is checked against Python integer arithmetic.
- **One XOR cell** on 32-bit words: 21 wire cells found and locked.
- **One serial-adder cell adds any width**: 8, 32, 128, 256 and 1024-bit sums all correct with the same 21 wires and one compute cell; the stream runs at 1.00 tick per bit. Width is not a build parameter. (Setup was 56 ticks including the two 20-tick gaps between requests; first bit out at tick 73.)
- **Is A + B == C?** Three compute cells chained (adder, xor, running-OR) and six paths: 23 wire cells, six placement attempts for six paths, correct flag both when equal and when one bit differs.

![slice demo](slice_demo_v2.png)

## What the path mechanism measured (24 x 24 cells, `results_v2.txt`)
- Setup is about 2 x distance ticks; the stream then runs at one bit per tick (hop count = latency).
- No leaked locks, marks or data, and bits exact, in every run, including with the sink accepting only half the ticks (20/20).
- **Contention is in setup, not wire capacity.** Peak locked cells stayed at 5 to 11 % of the grid, but a flooding scout marks a disc and blocks other scouts. First-try success with all requests starting together: global pairs 22 % at 8 requests, 12 % at 16, 6 % at 32; local pairs (6 hops or less) 86 %, 65 %, 42 %. With a wave-timeout, all finished; with an idealised dead-wave signal 93.8 % of the 32 global requests finished (the rest gave up after 40 tries).
- Spacing requests out helps: 16 requests, start times spread over 800 ticks, 68 % first-try (12 % together). In the slice demos, spacing the requests 20 ticks apart gave short, direct paths; started together they took long detours (59 wire cells instead of 21 for the XOR case).

## Problems found while building it (kept, not hidden)
1. **A bug in my first model** moved other requests' bits after a tail had passed; fixed by making cells act only while locked to their own path.
2. **Hold-and-wait deadlock.** When circuit paths are built one after another, early paths can lock the cells a later path needs while still waiting for it. Seen at 10-tick spacing. The model now has a group barrier (nothing streams until all paths of a circuit are locked) and a rollback (after 6 failed attempts by one member, the group's locked-but-not-streaming paths are released and retried). A test covers it. This is a rule I added; whether it is the right rule for hardware is open.

## Assumptions and limits
- Each hop is an ideal elastic buffer; the ready chain is not modelled gate by gate.
- Endpoints (compute cells and pins) are fixed cells that wires may not pass through; I/O is on the same grid.
- Failure detection is a fixed timeout or an idealised signal; real hardware needs a cheap way to know a scout died.
- One mark slot per cell, single synchronous clock.
- Not compared with any CPU, GPU or FPGA routing flow.

## Ideas to test next (*plan*)
Expanding-ring or destination-biased scouts, two mark slots per cell, cancel a scout once another path completes through it; a timing-based (phase) cell as a second cell type; Verilog for one wire cell and one compute cell to get a real LUT count.

## Verilog (`rtl/`, ledger #1929)
**What was built.** `wf_cell` is the wire cell: no configuration pins, everything is set by the tokens that pass through it. A scout wave marks it with a request id and the face it came from (lowest face wins a tie) and is passed on with its hop budget (TTL) reduced by one; the backtrace pulse locks it (in-face, out-face) and goes on to its parent; data then moves through one skid-buffered stage per cell, one bit per clock with no combinational ready chain; the tail bit unlocks it; a clear pulse with the matching id removes the mark. `wf_func` is the compute cell: two input ports on fixed faces that each answer the wave carrying their id, two 8-bit truth tables written by `cfg_we` (output and next-state over {a, b, state}), one state bit that resets after the tail, and an output header launched on `go`. `wf_src` and `wf_sink` are the test pins.

**The loader as partial scheduler (Alan, 12 Dec).** The loader in `tb_wirefab.v` launches one request header at a time, waits until it is locked and the clear flood has removed its marks, and only then launches the next. It sets each wave's hop budget, owns the header time-out (one shared timer; a node floods a clear and reports `failed` when the loader pulses `abort`), and starts the data only once every path of the circuit is locked. This is why the budget and the time-out are not in the cells.

**Simulated (iverilog, 12 x 8 cells, 33-bit words, `rtl_results_v1.txt`).**
- XOR and the serial adder: PASS with 5 different data sets each, answers bit-exact, no cell left locked or marked. Setup 77 clocks for three headers, then 63 clocks for 33 bits.
- Sink accepting only every other clock: PASS (data phase 96 clocks), still bit-exact.
- **Without the loader's scheduling** (all three headers launched in the same clock): setup failed in all 3 runs, with the two input headers timing out. Only this one arrangement was tried, and no retry was implemented.

**Synthesized (yosys 0.33, synthesis only, `rtl_synth_v1.txt`).**

| cell | Gowin 4-input LUTs (Tang Nano 20K family) | Xilinx 6-input LUTs (Kintex-7) | flip-flops |
|---|---|---|---|
| wire cell `wf_cell` (4-bit id, 5-bit budget) | 135, plus 9 carry-chain (ALU) cells | 116 | 29 |
| compute cell `wf_func` | 52 | 42 | 39 |

The wire cell is much bigger than the Python model's estimate (about 22 flip-flops and "a few" LUTs). Measured by shrinking the id and budget widths: with a 1-bit id and 1-bit budget it is 86 LUTs and 21 flip-flops, so the id and budget logic cost about 50 LUTs; the other 86 or so I did not break down further (the six-face selection of data, ready, wave and backtrace signals is the obvious place, but that is a guess, not measured). One run-to-run difference of 1 LUT was seen for the same settings. Pads, clock buffers and the timeout timer are not counted; the cell count is not a fit or timing result.

**Not done / open.** No place and route, no timing, nothing on a card. No comparison with an S-Core slice. Only one circuit layout and one grid size were simulated. Wave-collision handling beyond "the loader goes one at a time" (retry, several loaders, the cell choosing by request age) is not designed. The timing/phase cell is still not modelled.


## Leaner cell, loader-owned arbitration, Tang self-test (`rtl/*_v2*`, `tang/`, ledger #1930)

**Change (Alan, 12 Dec).** Arbitration between headers is the loader's job: one loader launches one header at a time, so cells need no request id, no hop budget and no clear-flood. The loader drives two global wires instead: `halt` (stop the scout wave) and `clr_all` (remove every mark in one clock) and "arms" the destination port. Files: `wf_ports_v2.vh`, `wf_cell_v2.v`, `wf_nodes_v2.v`, `tb_wirefab_v2.v`, `run_sim_v2.sh`, `run_synth_v2.py`, results in `rtl_results_v2.txt` and `rtl_synth_v2.txt`.

**Measured.** Simulation (iverilog, 12 x 8): all 12 runs pass bit-exact (XOR and 33-bit adder, 5 data sets each, plus a half-stalled sink), no cell left locked or marked; setup 47 clocks (v1: 77), data 45 (v1: 63). Synthesis only (yosys 0.33): v2 wire cell 62 Gowin LUT4 + 19 flip-flops (v1: 135 LUT4 + 9 ALU + 29 FF), 64 Xilinx LUT6; compute cell 48 LUT4 + 38 FF. The global `halt`/`clr_all` wires are plain fan-out here; for thousands of cells they would need a registered distribution tree (not built).

**Tang Nano 20K self-test (`tang/`).** `wf_top_tang.v` = the 12 x 8 v2 fabric (2 sources, 1 compute cell, 1 sink) + `wf_loader_v2.v` (hardware loader FSM, one header at a time, timeouts counted in the loader) + `wf_uart_tx.v`. It runs forever: new pseudo-random 32-bit words each run, alternating XOR and serial adder, checks the sink word against the answer computed in the top, and prints e.g. `WF A OK s0033 d002C n01` at 115200 on the BL616 UART (s = setup clocks, d = data clocks, n = run number, hex; `OK`/`FL` data right/wrong, `SF` setup failed). LEDs (active low): 0 busy, 1 last OK, 2 last failed, 3 last was adder, 4 a cell left locked or marked, 5 heartbeat. Simulation of the whole top (`tb_top_tang.v`, fast UART): 6 of 6 runs OK, setup 51 clocks, data 44 (`tang/tang_results_v2.txt`). Place and route with the repo's open flow (`tang/build_tang.sh`): 6668 of 20736 LUT4, 502 ALU, 2171 flip-flops, Fmax 149.6 MHz against the 27 MHz target, bitstream produced. One seed, one run; **not yet loaded on a card.**

**Loader over JTAG (design proposal, not built).** Only the control path (headers) has to be serialised by the single loader; data streams do not pass through it, sources and sinks read and write block RAM themselves. So over JTAG the host writes a script table into BRAM (one entry per header: source, armed destination port, sequence value) plus the source words, starts the run, the on-chip loader walks the table, launches headers one at a time, starts the data after all are locked, and the host reads results back from BRAM. This is the same load, run, read pattern the S-Core card already uses. The test top above hard-codes the three-entry table in the loader FSM; the BRAM table is the next step.

## Chain test: S = (A op1 B) op2 C (`tang/wf_top_chain.v`, ledger #1933)

Three sources, two compute cells (F1 = A op1 B, F2 = F1 op2 C), one sink, five headers launched one at a time by `wf_loader_v3.v` (sequence: A to F1.a, B to F1.b, F1 to F2.a, C to F2.b, F2 to S) in `wf_fabric_v3.v`. The four XOR/adder pairs cycle run by run on new random 32-bit words; the sum is kept to 33 bits (carry out of the second adder is dropped, the expected value in the top does the same). UART line `WF XA OK s0043 d002D n02` (op1 op2, then OK, FL or SF, setup clocks, data clocks, run number, hex). Build: `./build_tang.sh --design chain` (output in `build_chain/`). Simulation (iverilog, `tb_top_chain.v`): 8 of 8 runs OK, setup 67 clocks, data 45; with one branch of the expected value deliberately corrupted the matching runs report FL, so the check can fail. Place and route: 6884/20736 LUT4, 2249 flip-flops, Fmax 107 MHz (one seed). Not yet run on a card.

## BRAM script table over UART (`tang/wf_top_bram.v`, `tang/wf_host.py`, ledger #1935)

The header order, the compute-cell truth tables and the three input words now live in a 256-byte block RAM that the host fills over the serial port; the loader (`wf_loader_v4.v`, v3 unchanged) walks a 16-entry script of header indices (7 = end) instead of a fixed 0 to 4. Protocol (115200 8N1, binary): `P` pong, `W addr n bytes` then `.`, `R addr n`, `G` runs once and answers `G` + status (bit0 setup ok, bit1 data ok, bit2 a cell left locked or marked); RAM map in the header of `wf_top_bram.v`. Results (sink word, status, setup and data clocks) are written back into the RAM and read with `R`. Host tool (standard library only): `python3 wf_host.py ping | run --a .. --b .. --c .. --op1 add --op2 xor --order 3,1,0,2,4 | selftest -n 50 --shuffle | read 0x40 5`. Build: `./build_tang.sh --design bram` (output in `build_bram/`).

Measured: simulation (`tb_top_bram.v`, drives the UART like the host tool) 9 of 9 runs correct over four header orders including fully reversed, all with setup 67 and data 45 clocks; an invalid script entry (5) is reported as setup failed; with the expected value corrupted every run fails. Place and route: 7056/20736 LUT4, 2375 flip-flops, 1 of 46 BSRAM, Fmax 127.8 MHz (one seed). Without `(* ram_style = "block" *)` yosys mapped the RAM to 32 LUT-RAM cells. The host tool was tested against a Python mock of the protocol (framing only), not against the card. The RAM is accessed by the host over UART; a PCIe front end would use the same map (plan, not built). Not yet run on a card.

### First card test of the BRAM design failed (ledger #1936)

On the card (`./build_tang.sh --design bram`, first version): `ping` and the first write of `run` answered with the wrong byte, and all 50 `selftest` runs reported status 101 (setup ok, data not ok, a cell left locked) with the sink word 0. The setup/data counts read back were `9696`/`B9B9` or `9191`/`B9B9`; the true data count after a data-phase timeout is 3001 = `0x0BB9`, so the low byte was right and the high byte repeated it: the second byte of each pair read from the RAM came back equal to the first. The same RTL passes in simulation (RAM readback included), so the cause is not found; hypotheses only: (a) the first two failures are leftover bytes in the serial buffer from the previously loaded design (the tool now drains them and retries the ping); (b) the block-RAM primitive answers later or addresses differently than the RTL model, so the ingest or read-back sees stale data (extra read wait states added; a LUT-RAM build `--design bram_lut` is provided to compare); not tested on a card. Use `python3 wf_host.py ramtest` first: it checks the RAM alone (no fabric), reports how many bytes are wrong and whether they repeat the byte before. Place and route: block-RAM build 7095/20736 LUT4, 1 BSRAM, Fmax 124.5 MHz; LUT-RAM build 7347/20736 LUT4, 32 RAM16SDP4, Fmax 123.8 MHz (one seed each).

### Cause found in the repo's own block-RAM results (ledger #1937)

Alan remembered that the repo had already used block RAM on the Tang. It had, and measured it: `s-core/latest.md` ("Block-RAM probe, board result 3", `fpga/bram_char_top.v`) found that on this chip and toolchain **only the 32-bit-wide single-port shape (SPX9, BIT_WIDTH 36, 32 words) is correct; every narrower single-port shape (1, 4, 9, 16, 18 bit) reads wrong even in a plain write-all/read-all test with no logic around it**, with the pattern of address bits not reaching the memory (cause there also not found). The wirefab RAM is 256 x 8 and yosys mapped it to SPX9 with BIT_WIDTH 9, which is in the failing class, and the card showed the same kind of failure (every second byte read back as the byte before it). That is the likely cause; it has not been confirmed on the card with this design. LUT RAM passed on the board in the same repo (test A).
So `./build_tang.sh --design bram` now builds the **LUT-RAM** version (7347/20736 LUT4, 32 RAM16SDP4, Fmax 123.8 MHz); the block-RAM version is `--design bram_blk` and should be treated as failing on the Tang. Block RAM in the 32-bit shape could be used for a bigger table (byte writes would need read-modify-write); not done. The Vivado/Kintex block RAMs in the repo are a different toolchain and are not affected by this finding.

## Wires versus compute (Python model, ledger #1939)

`ratio_exp_v2.py` / `ratio_results_v2.txt`: the layout that ran on the Tang (3 sources, 2 compute cells, 1 sink; A(1,2) B(1,5) C(5,6) ADD(4,3) XOR(7,3) OUT(10,3)) is copied k times onto a bigger grid at several spacings, paths requested one after another (20 ticks apart), 10 seeds each. **Measured: every copy needs 11 wire cells (5.5 per compute cell), is correct on the first attempt, at every spacing tried down to 10 x 4 between copies (up to 8 circuits; compute cells 2 to 4 % of the grid, locked wires plus nodes up to about 22 %). Setup time grows linearly with the number of circuits (86, 186, 386, 786 ticks for 1, 2, 4, 8): the one-at-a-time loader is what limits, not path conflicts.** No interference between circuits was found at these spacings, so this does not yet show where it starts; denser templates (shared sources, packed compute cells) are needed for that.
`ratio_exp_v1.py` (random roles inside a window, kept as run): mostly fails, and not because of wire count. A compute cell takes operand a on face 3 and b on face 4 (two stacked cells on its west side); a path arriving from the wrong side runs through the other port's cell and the circuit blocks itself, even with one circuit on the grid (checked on one case: the request for b gave up after 403 attempts while the path for a held the cell it needed). Requiring a-sources north-west and b-sources south-west of the compute cell mostly just made my placement generator give up, so the v1 numbers (`ratio_results_v1.txt`) measure placement failures and should not be quoted as fabric results. Take-away: with fixed port faces, placement has to be port-aware; this is a cost of the current compute cell.

### Operands from any face, and the density sweep (`wirefab_v3.py`, `ratio_exp_v3.py`, ledger #1940)

`wirefab_v3.py` = `wirefab_v2.py` with one change: a compute cell's operand ports accept a path from any face (v2: a on face 3, b on face 4). v2 is unchanged; `test_wirefab_v3.py` (the v2 tests on v3): 5 passed. With any face, the single-circuit self-blocking of the random-placement sweep is gone (5 of 6 single circuits correct, against 2 of 12 before).
`ratio_results_v3b.txt` (random placement, one setup group per circuit, 12 seeds per row, 30,000-tick budget): on 24 x 16, k = 1, 2, 4, 8 circuits placed within radius 4: 12, 11, 8 and 4 of 12 correct; on 12 x 8, k = 1, 2, 3, 4: 9, 4, 0, 0 (radius 4). Circuits that finish use 24 to 35 wire cells each with local placement (12 to 17 per compute cell; 50 to 60 when placed anywhere), against 11 for the hand-placed layout; at the point where success falls off, locked wire cells are 45 to 70 % of the grid while compute cells are only 2 to 4 %. So in this model **routing space, not compute count, sets the limit: compute cells can only be a few percent of the grid with random placement**; placement quality matters about as much as the grid size (11 against 25 to 60 wires per circuit). Success rates are over runs that were placed; wires per circuit are averaged over successful runs only.
Two corrections on the way: the first sweep used one setup group for all circuits, so any blocked path rolled every circuit back, and it showed success collapsing at 2 circuits (`ratio_results_v3_globalgroup`, not kept); with one group per circuit success is as above (checked on three cases: 2, 0, 1 of 12 against 10, 9, 8 of 12). Not shown: why the remaining runs fail (not examined; plausible causes are paths walling off a node and the retry limits, neither tested), whether crossing paths would help (no cell holds two paths), a hardware result.

### Any-face operands in the RTL (`rtl/wf_func_v3.v`, `tang/wf_fabric_v4.v`, `tang/wf_top_bram_v2.v`, ledger #1941)

`wf_func_v3` = `wf_func_v2` with the two operand ports bound to the face the header's wave arrives on (3 flip-flops per port, a 6:1 pick on the data inputs) instead of fixed faces 3 and 4; the clone chain is `wf_fabric_v4` and `wf_top_bram_v2` (v2/v3 files unchanged), with a `LAYOUT` parameter: 0 = the layout that ran on the card (A(1,2) B(1,5) C(5,6) F1(4,3) F2(7,3) S(10,3)), 1 = a layout that fixed faces could not do (A(7,6) B(5,0) C(10,6) F1(5,3) F2(8,3) S(1,3): sources south and north of the compute cells, the sink in the far west). Simulation (`tb_top_bram_v2.v`, UART driven, 4 header orders, both layouts): 10 of 10 correct in each; layout 0 still setup 67 / data 45 clocks, layout 1 setup 101 to 127 / data 60 to 71 (longer paths). Place and route (LUT RAM, one seed each): layout 0: 7500/20736 LUT4, 2397 flip-flops, Fmax 136.7 MHz; layout 1: 7482/20736 LUT4, 2395 flip-flops, Fmax 128.6 MHz. Against the fixed-face build (7347 LUT4) that is about +150 LUT4 for the two compute cells (roughly 75 each). Build: `./build_tang.sh --design bram2 --layout 0|1` (output `build_bram2_l0/`, `build_bram2_l1/`). Not run on a card.

## Pre-loader, step 1: which header orders work (ledger #1944)

Header paths cannot cross, so for a given layout some launch orders wall a target off (layout 1: 46 of 120, #1943). `tang/find_orders_v1.py --layout 0|1` runs all 120 orders through the RTL simulation and writes the passing ones to `tang/orders/good_layout<L>.txt`. Result: layout 0 passes 120, layout 1 passes 74; all 44 distinct results from the card agree. On the card: `python3 wf_host.py selftest -n 50 --shuffle --layout 1` draws only good orders (expected 50 of 50; not yet run). Not done: model comparison, loader retry, placement search.

## Pre-loader, step 2: the model predicts the RTL, saved solutions (ledger #1946)

`wirefab_v4.py` (v3 plus the RTL's lowest-face tie-break) and the sink's fixed face (face 3) make the model agree with the RTL simulation on all 120 header orders in both layouts (`compare_model_v2.py`; `model_vs_rtl_v4_layout<L>.txt`). `preload_v1.py --layout 0|1` saves `solutions/chain3_layout<L>.json` (good orders, RTL clocks, fastest good order: layout 0 `01234`, layout 1 `12034`); `--pos A=7,6 B=5,0 C=10,6 F1=5,3 F2=8,3 S=1,3 --name X` does it for another layout using the model only (not RTL-checked). Not done: more layouts against the RTL, placement search, loader retry.

## Pre-loader, step 3: placement search, RTL check on any placement, contextual lookup (ledger #1947)

`place_search_v2.py` scores placements by how many of the 120 header orders the model routes (touching nodes need no wires); best found `A=3,5 B=5,4 C=6,3 F1=4,4 F2=5,3 S=6,2` uses 1 wire cell and passes all 120 orders in the RTL simulation (`tang/find_orders_v2.py --pos ...` runs the sweep for any placement through `wf_top_bram_v3.v`, LAYOUT 2). `solution_library_v1.py build|query|near|eval` is an Aether-style contextual lookup over stored solved placements (`web_score` from alh-Imago/Aether): it finds the closest stored solution, a coverage figure, and the features that differ. Measured: a moved stored solution is found 100% and its order works 91% (random 49%); on unrelated placements it gives no gain (55% vs 57%). Model-made library; not run on a card.

## Placement by joins, no coordinates (ledger #1948)

`join_place_v1.py` places the five-header chain with no coordinates: each part goes on the first free cell its join's wave reaches, at least k steps from its partner. Model only. A random order routes 82/78/68% of the time for k=1/2/3 (random coordinates: 45%); some order works for 100% of random starts (coordinates: 86%); 5 to 13 wire cells per circuit. One circuit on an empty 12 x 8 grid; failures not examined; no loadable-role cell exists in the RTL.

## Crossing in the model (ledger #1949)

`wirefab_v5.py` (`Fabric(..., layers=2)`): a cell can hold two paths on disjoint faces. One fixed circuit at random coordinates: a random order routes 96% instead of 47%; layout 1 works for all 120 orders instead of 74. Several circuits on one grid improve less, and a single layer on twice the cells did better than two layers in the runs (`cross_results_v1.txt`, section D) provided a layer costs about a cell (not measured). Model only, nothing in the RTL.

## The Hex-N lattice in the model (ledger #1950)

`wirefab_v6.py` (`cell_layers`): compute cells only on the work cells (one cell in three, the Hex-N 3-colouring), two-layer routing cells between them. Compared with one layer and two layers everywhere on 200 random placements x 120 orders (`cross_results_v2.txt`): lattice 88% of orders route, one layer 45%, two layers everywhere 90%; with sources and sink only on the outer ring: 88% against 24% for one layer. Model only, no RTL, cell costs not measured.

## Through-path in a compute cell, cell sizes, lattice against plain cells (ledger #1951)

`wirefab_v7.py` (`through=True`): a compute cell can carry one path through its cell. Works, but adds nothing for one circuit in the lattice and helps only crowded grids. `cell_sizes_v1.sh`: wire cell 62 LUT4, any-face compute cell 98; lower bounds 124 (two-layer routing cell), 160 (work cell), 222 (3-in-1); 12 x 8 lattice about 13,056 LUT4 for cells. `ratio_exp_v5.py`: the same area of plain cells (17 x 12) beats the lattice when circuits are packed tightly; the lattice is better when sparse. Model only; new cell kinds not synthesised.

## Result dropped onto the second layer (ledger #1952)

`wirefab_v8.py` (`drop=True`), `cross_exp_v4.py`, `ratio_exp_v6.py`: no measurable change against v7 through-paths; model only.

## Real two-layer cell, work cell, sizes and Kintex projection (ledger #1953)

`rtl/wf_cell2_v1.v`, `rtl/wf_work_v1.v` (with `wf_cell_v4.v`, `wf_func_v4.v`); `rtl/tb_cross2_v1.v` (two paths through one cell) and `rtl/tb_grid2_v1.v` (grid of the new cells), results `rtl/rtl_results_v3.txt`; sizes `rtl/cell_sizes_v2.sh`, `rtl/xilinx_sizes_v1.sh`, results `rtl/cell_sizes_v2_results.txt`; equal-area model run `ratio_exp_v7.py`. Two-layer routing cell 193 LUT4 (62 for one layer), work cell 237 / 353. Projection for the XC7K480T is a best guess; see the ledger entry.

## Pre-loader flow on a large grid (ledger #1954)

`flow_exp_v1.py` loads many circuits one after another on a 40 to 63 wide grid with pinned I/O, comparing hand, random, search and library choice of the compute cells and header order; results `flow_results_v1_*.txt`. Model only.

## Program size sweep (ledger #1955)

`sweep_exp_v1.py`, results `sweep_results_v1_*.txt`. Future point noted by Alan: a two-layer mutable cell (see ledger #1955). Model only.

## Chunker with back-tracking (ledger #1956)

`sweep_exp_v2.py`, results `sweep_results_v2_*.txt`. Model only.

## Library grown from its own successes (ledger #1957)

`lib_exp_v1.py`, results `lib_results_v1_*.txt`. Model only.

## Many 16-node programs on one grid (ledger #1958)

`many_exp_v1.py`, results `many_results_v1_*.txt`. Model only.

## Work cell run with a through path (ledger #1959)

`rtl/tb_work1_v1.v`, `rtl/rtl_results_v4.txt`. Passes; 237 LUT4.

## Any-face sink and the single-layer mutable cell (ledger #1960)

`rtl/wf_nodes_v3.v`, `rtl/wf_mut_v1.v`, tests `rtl/tb_sinkface_v1.v`, `rtl/tb_mut_grid_v1.v`, results `rtl/rtl_results_v5.txt`. 446 LUT4 per cell.

## Port-form I/O, two-bank cell, two cores (ledger #1961)

`rtl/wf_nodes_v4.v`, `rtl/wf_mut_v2.v`, `rtl/wf_ports12_v1.vh`, `rtl/wf_mut2_v1.v`, `rtl/wf_mut2_v2.v`; tests `tb_mut_grid_v2.v`, `tb_mut2_grid_v1.v`, `tb_mut2_flower_v1.v`, `tb_mut2_two_v1.v`, `tb_mut2_two_v2.v`; results `rtl/rtl_results_v6.txt`. Cell sizes 310 / 527 / 772 LUT4.

## Separate banks and two cores in the model; designs at equal LUT (ledger #1962)

`wirefab_v9.py`, `test_wirefab_v9.py`, `many_exp_v2.py`, results `many_results_v2_*.txt` (use `s10p1` / `io_s10p1` for the one-plane rows).

## Split layout: compute cells and I/O wire cells (ledger #1963)

`rtl/wf_mut2_v3.v`, `rtl/tb_mut2_split_v1.v`, `rtl/rtl_results_v7.txt`, `many_exp_v3.py`, `many_results_v3_*.txt`.

## Vertical link between the layers; the tie-fighter layout (ledger #1964)

`rtl/wf_cell_v5.v`, `rtl/wf_mut2_v4.v`, `rtl/tb_mut2_via_v1.v`, `rtl/rtl_results_v8.txt`, model `via` in `wirefab_v9.py`, `many_exp_v4.py`, `many_results_v4_*.txt`.

## I/O on the perimeter ring (ledger #1965)

`many_exp_v5.py`, `many_results_v5*.txt` (model).

## Varying the I/O per program (ledger #1966)

`many_exp_v6.py`, `many_results_v6_*.txt` (model).

## Universal cell on varied-I/O programs (ledger #1967)

`many_results_v6_n*_B1.txt`, `many_results_v6_n*_B12.txt` (model).

## Why the universal cell failed (ledger #1968)

`many_exp_v7.py`, `diag_adjacent_v1.py`, `many_results_v6_sep_*.txt` (model). Corrects #1967.

## Better placer (ledger #1969)

`many_exp_v8.py`, `many_results_v6_pl2_*.txt` (model).

## Break-even cost and simple optimiser (ledger #1970)

`breakeven_v1.py`, `many_exp_v9.py`, `many_results_v6_opt_*.txt` (model).

## Touching cells hand over directly (ledger #1971)

`rtl/tb_mut_touch_v1.v`, `rtl/run_touch_v1.sh`, `rtl/rtl_results_v9.txt` (24 of 24 PASS); model `wirefab_v10.py`, `test_wirefab_v10.py`, `many_exp_v10.py`, `many_results_v6_touch_*.txt`.

## 4 x 4 multiplier from touching cells (ledger #1972)

`rtl/gen_mult4_v1.py`, `rtl/tb_mult4_v1.v`, `rtl/tb_mult4_v2.v`, `rtl/run_mult4_v1.sh`, `rtl/rtl_results_v10.txt`, `rtl/mult_sizes_v1.sh`, `rtl/rtl_sizes_mult_v1.txt`.

## 8 x 8 multiplier on five cell models (ledger #1973)

`rtl/gen_mult_v2.py`, `rtl/tb_mult8_*.v`, `rtl/run_mult8_v1.sh`, `rtl/rtl_results_v11.txt`, `rtl/mult_sizes_v2.sh`, `rtl/rtl_sizes_mult_v2.txt`.

## Placement tolerance, B1 against B1/3 (ledger #1975)

`placement_tol_v1.py`, `placement_tol_results_v1_n8d0.txt`, `placement_tol_results_v1_n4d8.txt` (model).

## Cheaper combined cell, every site against 1-in-3 (ledger #1976)

`cost_sweep_v1.py`, `cost_sweep_results_v1_*.txt` (model).

## Smallest combined cell, nodes on one layer; fault in wf_mut2_v4 (ledger #1977)

`rtl/wf_mut2_v5.v`, `rtl/run_nb_v1.sh`, `rtl/run_nb_grid_v1.py`, `rtl/nb_sizes_v1.sh`, `rtl/rtl_results_v12.txt`, `rtl/rtl_sizes_nb_v1.txt`; model `wirefab_v11.py`, `test_wirefab_v11.py`, `many_exp_v11.py`, `cost_sweep_v2.py`, `placement_tol_v2.py`, `cost_sweep_results_v2_*.txt`.

## Cause of the two-layer cell fault, fixed (ledger #1978)

`rtl/wf_mut2_v6.v`, `rtl/run_v6_v1.sh`, `rtl/run_grid_v2.py`, `rtl/nb_sizes_v2.sh`, `rtl/rtl_results_v13.txt`, `rtl/rtl_sizes_nb_v2.txt`; model `layers_same_cells_v1.py`, `layers_same_cells_results_v1.txt`.

## Crowded multi-program loading in the real cell (ledger #1979)

`rtl/gen_multi_v1.py`, `rtl/run_multi_v2.py`, `rtl/rtl_results_v14.txt`, `multi_model_v1.py`. 14x10 grid of identical cells, 12 programs asked, loaded in order, all run at once. Mean programs loaded: v6 NB=0 4.6, v6 NB=1 2.8, one-plane 1.75; 0 wrong answers, 0 leaked locks; failures confirmed as genuine blockages. The model counts do not match the RTL seed for seed (different loading policy).

## 8 x 8 multipliers per layout (ledger #1980)

`many_exp_v12.py` (SHAPE=mult), `mult_sweep_v1.py`, `mult_sweep_results_v1_*.txt`. Big card 238,880 LUT: 1-in-3 10.2, every site 5.2, one plane 4.0 multipliers per run (NB=1 354 cell: 9.0 / 5.0). Tang Nano budget 20,736 LUT4: no generic placement of an 8 x 8 from one-role cells; 4 x 4 1-2 per run.

## Cell shrink tries (ledger #1981)

`rtl/wf_cell_v5_half_v1.v` (one data stage, half rate; drop-in, 174 -> 158 plain wire cell, 40/40 chain runs pass, data phase 77 vs 45 clocks), `rtl/wf_cell_v6_onehot_v1.v` (one-hot state, size only, no gain), `rtl/rtl_sizes_shrink_v1.txt`. Not adopted.

## The multiplier on the Tang Nano 20K (ledger #1982)

`tang/README_wfmult.md`, `tang/gen_tang_v1.py`, `tang/wfmult4/`, `tang/wfmult8/`, `tang/wfmult_results_v1.txt`. Generated, simulated over the serial pins and routed; not yet on a card. 8 x 8: 4,322 LUT4 (20.8 %), Fmax about 120 MHz static. NB=1 fails this layout.


## 8 x 8 on the card, stalling failure and ready fix (ledger #1985)

On the Tang Nano 20K all 65,536 8 x 8 products were correct (0.449 s, 185 clocks a product); the sink-stalling mode failed on the card but not in simulation. `rtl/wf_func_v5.v` / `rtl/wf_mut2_v7.v` register the core ready (removes the combinational ready chain yosys reported); 200 clocks a product. New bitstream not yet run on the card.

## 16 x 16 and the card result of the ready fix (ledger #1986)

The registered-ready 8 x 8 passes on the Tang Nano 20K (all 65,536 products, stalling and not). `python3 tang/gen_tang_v1.py 16` makes the 16 x 16 (18 cells, 8,991 LUT4 = 43 %, simulated 0 errors, not yet on a card); its test on the card is a spread of 65,536 products, not every pair. `sh tang/build_wfmult_v1.sh wfmult16` now prints the resource use.

The 16 x 16 passes on the Tang Nano 20K (ledger #1987): 65,536 spread products, 0 errors, 0.913 s, 8,991 LUT4 (43 %). Alan's rule: builds under 80 % of the device.

## wfab, the build command line (ledger #1988)

`python3 wfab_cli_v1.py` (help inside; manual `WFAB_MANUAL_v1.md`, help text `wfab_help_v1.txt`): target, plan, build (pure multiplier), builds, design, load, test, id. The build name and date are stored in the design (serial command `I`) and in a record per build with the layout, for the preloader and loader. `build general` is not available yet (plan only). Files: `tang/gen_tang_v2.py`, `tang/build_wfmult_v2.sh`, `tang/wfmult_host_v2.py`, `tang/run_wfmult_v2.sh`.

## Preloader and loader CLI: scope (ledger #1990)

`LOADER_SCOPE_v1.md`: a scope, not a design. What exists, what the card lacks (a general grid top, a header engine, script RAM), a command set, an order of work and seven decisions for Alan.

## Loader decisions and the RAM side (ledger #1991)

`LOADER_SCOPE_v2.md` (order: RAM, header engine, general grid top, then the CLI). `rtl/wf_ram_v1.v` 256 x 32, LUT RAM or block RAM; card test in `tang/wfram/` (`build_wfram_v1.sh IMPL`, `run_wfram_v1.sh IMPL`, `wfram_host_v1.py`). Simulated for both, not yet on a card.

## Header engine (ledger #1993)

`rtl/wf_hdr_eng_v1.v` (entry format in its header), test `tang/wfeng/tb_hdr_eng_v1.v`: equal to the old loader's header sequence clock for clock in simulation. Next: the general grid top.

## General grid top (ledger #1994)

`tang/gen_grid_v1.py --out DIR --w 5 --h 3`, build `sh tang/build_wfgrid_v1.sh DIR`, run `sh tang/run_wfgrid_v1.sh DIR` (host `wfgrid_host_v1.py`, program format `wfgrid_prog_v1.py`). Simulated with the 8 bit multiplier as a program; 5 x 3 = 8,690 LUT4 (41 %). Card run pending.

## Preloader loop and data watch (#1999, simulation only)
`tang/gen_grid_v3.py --watch N` (data watch: a run whose sink is ready but gets no bit for N clocks is cut short and flagged, status bit 4), `tang/wfgrid_sim_v2.py` (simulation driver), `tang/wfgrid_preload_v1.py` (run, run again, then move the program to the next placement; learns suspect cells by elimination). Results: `tang/wfgrid_preload_results_v1.txt`. Run the kill matrix: `python3 tang/wfgrid_preload_v1.py --watch 40 --times 170 245`. Card runs and a hardware loop are not done.
Card build of the preloader (#2000): `python3 tang/gen_grid_v3.py --out tang/wfgrid_5x4_watch ...` (see ledger #2000), `sh tang/build_wfgrid_v1.sh wfgrid_5x4_watch 2`, then `sh tang/run_wfgrid_v3.sh wfgrid_5x4_watch` (products) and `sh tang/run_wfgrid_v3.sh wfgrid_5x4_watch --preload` (kill matrix with the preloader). Host: `tang/wfgrid_host_v3.py`.

Plugboard model experiment (#2002, model only): `python3 plugboard_exp_v1.py --grid 8 12 16 --layers 1 2 --seeds 40 [--space 2]`, results `plugboard_results_v1.txt`.

Plugboard with a usage monitor (#2003, model only): `python3 plugboard_exp_v2.py --n 8 --h 10 --seeds 40 --ticks 300 --reserve 1`, results `plugboard_results_v2.txt`.

Two paths per cell, checked in RTL (#2004): `python3 tang/wfgrid_plug_v1.py --n 4 --h 6 --seeds 20`, results `tang/wfgrid_plug_results_v1.txt`.

Lock slots per bank (#2005): `python3 tang/wfgrid_plug_v2.py --what check star data tight --cellv 9`, sizes `sh rtl/cell_sizes_v3.sh`, results `tang/wfgrid_locks_results_v1.txt`.

2+1 lock slots on the card (#2007): `sh tang/build_wfgrid_v2.sh wfgrid_5x4_watch_L21 2` (design committed in tang/wfgrid_5x4_watch_L21), then `sh tang/run_wfgrid_v3.sh wfgrid_5x4_watch_L21`.

Pins in plain wire cells (#2010): kinds S (source) and K (sink) in `tang/gen_grid_v5.py`; test `python3 tang/wfgrid_plug_v3.py --pins F IW SK`, results `tang/wfgrid_pins_results_v1.txt`.

Plugboard grid for the card (#2012): `sh tang/build_wfgrid_v3.sh wfplug_16x4 2` then `sh tang/run_wfplug_v1.sh wfplug_16x4`; the builder with every kind and lock slots is `tang/gen_grid_v6.py --kinds ... --locks A,B` (kinds F W I C S K).

Mixed plugboard (#2014): `sh tang/build_wfgrid_v4.sh wfplug_16x4_M24 1`, `sh tang/run_wfplug_v1.sh wfplug_16x4_M24`; per-cell lock slots with `tang/gen_grid_v7.py --lockmap STR`.

- #2016: `wfab_cli_v2.py` (+ `wfab_help_v2.txt`, `WFAB_MANUAL_v2.md`): word map, lock map, presets and `build general`; `python3 wfab_cli_v2.py selftest`.
- #2020: wfab v2 gained `build general ... sim` (tang/wfgrid_smoke_v1.py), `build ram`, and the id label for general grids.
- #2021: wfab v2 `plans` (save, list, show, check): programs placed on a build's grid, kept in the store next to the build.
- #2024: program loader step 1: `wfload_cli_v1.py` (program, preload, run), `tang/wfprog_v3.py`, `tang/wfplace_v1.py`, `programs/*.wfp`, `tang/wfplace_selftest_v1.py`.
- #2025: boot builds: `tang/gen_grid_v8.py --boot`, `tang/wfboot_sim_v1.py`, `tang/wfboot_selftest_v1.py`, `tang/tb_wfgrid_boot_v1.v`; `build general ... boot=PLAN`.
- #2027: retry after a refused header: `preload keep=N`, `run` tries the next placement and marks suspect cells; `run sim dead=..`.
- #2028: `run kill=CELL` (card dead-cell hardware in the retry); built-in feature sizes: `tang/feature_sizes_v1.sh`, `tang/feature_sizes_results_v1.txt`, `help features`.
- #2029: any-sink route (header bit 21): `tang/gen_grid_v9.py --anysink`, `rtl/wf_mut2_v12.v`, `rtl/wf_sinkp_v2.v`, `tang/wfgrid_sim_v7.py`, `tang/wfid_anysink_*_v1.py`, `tang/anysink_size_v1.sh`, `tang/wfid_anysink_results_v1.txt`.
- #2030: sink named by ID (header port 5): `tang/gen_grid_v10.py --sinkids`, `tang/wfgrid_sim_v8.py`, `tang/wfres_v1.py`, `tang/wfid_byid_v1.py`, `tang/wfid_byid_results_v1.txt`.
- #2031: correction of #2030 (double driver of ksel in gen_grid_v10; fixed in `tang/gen_grid_v11.py`).
- #2032: sink ID table in the RAM: `tang/gen_grid_v11.py --idtab`, `tang/wfgrid_sim_v9.py`, `tang/wfres_v2.py`, `tang/wfid_idtab_v1.py`, `tang/idtab_size_v1.sh`, results `tang/wfid_idtab_results_v1.txt`, `tang/idtab_size_results_v1.txt`.
- #2033: ID plugboard on the card path: `wfid_cli_v1.py` (`build id`, `test`), `tang/build_wfgrid_v5.sh`, `tang/wfid_card_v1.py`.
- #2034: card run of the ID plugboard: PASS.
- #2035: scout-carried ID: `rtl/wf_mut2_v13.v`, `tang/gen_grid_v12.py --idcell`, `tang/wfgrid_sim_v10.py`, `tang/wfid_scout_v1.py`, `tang/build_wfgrid_v6.sh`, `tang/wfid_card_v2.py`, `wfid_cli_v2.py`, `tang/idcell_size_v1.sh`.
- #2036: card run of the scout-ID plugboard: PASS.
- #2037: card runs of CLI paths: scout-ID seed 2, sim step, run kill=, boot build via CLI, plans list: PASS.
- #2038: the fork (second output of a core, second sink) in simulation: `rtl/wf_func_v6.v`, `rtl/wf_mut2_v14.v`, `tang/gen_grid_v13.py --fork`, `tang/wfgrid_sim_v11.py`, `tang/tb_wfgrid_cmd_v2.v`, `tang/wfprog_v4.py`, `tang/wffork_v1.py`, `tang/fork_size_v2.sh`.
- #2039: card run of the multiplier grid 2+1 with the preloader (kill matrix): PASS.
- #2040: the fork build and card suite: `wffork_cli_v1.py`, `tang/build_wfgrid_v7.sh`, `tang/wffork_card_v1.py`; simulation PASS, workspace build 12,725 LUT4.
- #2041: fork placer and loader in simulation: `tang/wfplace_v2.py`, `wfload_cli_v2.py`, `programs/add3_fork.wfp`.
- #2042: card run of the fork build wffork5x4: PASS.
- #2043: card run of preload and run with a second sink (add3_fork): PASS.
- #2044: lossy monitor variant (wf_func_v7, wf_mut2_v15, gen_grid_v14, wfmon_v1) built in simulation and shelved: the spec is an exact copy.
- #2045: the second sink taps ANY core, not only the result (wfprog_v5, wfplace_v3, wfload_cli_v3, wftap_v1, programs/add3_tap.wfp): simulation PASS.
- #2046: BRANCH in simulation (wfprog_v6, wf_func_v8, wf_mut2_v16, gen_grid_v15, wfgrid_sim_v13, wfbranch_v1) and the same-cell measurement (wfshare_v1); the tap (#2045) passed on the card.
- #2047: branch programs: placer wfplace_v4, loader wfload_cli_v4, build command wffork_cli_v2 (`build branch`), build_wfgrid_v8.sh, programs/add3_branch.wfp; simulation PASS.
- #2048: branch stalling tests (tang/wfbranch_v2.py) PASS in simulation; branch build failed routing on workspace seeds 1 and 2.
- #2049: the branch (add3_branch, build wfbranch5x4_20261216) PASSED on the card: 12,799 LUT4, 74.2 MHz, both sinks right.
- #2050: optional slice stages (gen_grid_v16 --slicein/--sliceout, wfgrid_sim_v14, wfprog_v7, wfslice_v1): compute on the way in/out; simulation PASS; wfprog_v7 corrects v6.
- #2051: the slice operation in the header word (wf_hdr_eng_v2, gen_grid_v17, wfprog_v8, wfgrid_sim_v15, wfslice_v2): simulation PASS.
- #2052: in-band slice command (gen_grid_v18 --inband, wfgrid_sim_v16, wfinband_v1): first three bits of the source word, stripped; simulation PASS.
- #2053: framed streams: 3-bit command through cores (wf_func_v9, wf_mut2_v17, gen_grid_v19, wfgrid_sim_v17, wfprog_v9, wfframed_v1): simulation PASS.
- #2054: placer/loader/build command for slice and framed programs (wfplace_v5, wfload_cli_v5, wffork_cli_v3, build_wfgrid_v9.sh, programs/add3_slice.wfp, add3_framed.wfp): simulation PASS.
- #2055: size of the slice + framed build: 13,136 LUT4 (63 %) before routing; routing failed on workspace seed 1.
- #2056: slice + framed build PASS on the card (seed 4); the four routing failures all stopped on eng_src/eng_dst (header-engine address nets); cure not built.
- #2057: header flag (marker step 1): a flag bit beside every data bit, framed streams by the flag (wf_cell_v8, wf_func_v10, wf_sinkp_v3, wf_mut2_v18, gen_grid_v20, wfgrid_sim_v18, wfframed_v2, flag_sizes_v1): simulation PASS; size +727 LUT, +84 DFF (yosys).
- #2058: marker steps 2 and 3: several command groups per frame, sources strip their own group, steer to the fork output (wf_func_v11, wf_mut2_v19, gen_grid_v21, wfgrid_sim_v19, wfstrip_v1, flag_sizes_v2): simulation PASS (29 groups); no card build yet.
- #2059: build for the flag design (wffork_cli_v4 `build flag`, build_wfgrid_v10.sh, wfprog_v10 `flagged`, wfplace_v6, wfload_cli_v6, programs add3_flagged, add3_flagged_one): simulation PASS through the loader; workspace build routes, 14,377 LUT4 (69 %); card run not done yet.
- #2060: flag build on the card: add3_flagged (0x78c / 0x7f1) and add3_flagged_one (0x3f8d) PASS, clocks equal the simulation; 14,377 LUT4 (69 %).
- #2061: stalled preload seeds explained (cores need 3 faces, fork cores 4; cells 0, 19, fork cell 4 unusable): wfplace_v7, wfload_cli_v7, wfstall_diag_v1, wfstall_scan_v1, wfstall_scan_results_v1.txt.
- #2062: wffork_cli_v5 corner-aware flag build; three seeds failed routing on eng_dst.
- #2063: --ebuf group copies of engine address wires (gen_grid_v22, wf_ebuf_v1, wffork_cli_v6, build_wfgrid_v11, wfgrid_sim_v20); build routed seed 1, 14,570 LUT4.
- #2064: --ebuf corner-aware build on the card: add3_flagged and add3_flagged_one PASS, clocks equal the simulation.
- #2065: second sink by ID (gen_grid_v23 --ids2, wfprog_v11, wfplace_v8, wfload_cli_v8, wffork_cli_v7, wfgrid_sim_v21, wfid2_v1): simulation PASS, build routed seed 1; no card run yet.
- #2066: second sink by ID on the card PASS (workspace bitstream); BUILD_NOTES_v1.md: routing differs between machines.
- #2067: tool versions equal on both machines (not the routing cause); checks left: Apycula, generated Verilog hash.
- #2068: build date is inside the design (ID_REC), so same seed on different days is a different design; tool versions all equal.
- #2069: routing repeatable across machines; build date acts as an extra seed.
- #2070: registered group copies of the address wires (--ebufreg): routes the failed build; card test to do.
- #2071: registered copies on the card: PASS.
- #2072: fan-out by copies (wfprog_v12, wfload_cli_v10); simulation PASS; card test to do.
- #2073: fan-out by copies on the card: PASS.
- #2074: two programs at once (sink + second sink): simulation PASS; card test to do.
- #2075: two programs at once on the card: PASS.
- #2076: multi-plan boot (gen_grid_v25, wffork_cli_v9, wfbootcheck_v1): simulation PASS; card test to do.
- #2077: multi-plan boot on the card: PASS; item 7 complete.
- #2078: in-band addressing (gen_grid_v26 --srcid, wfsrcid_cli_v1, wfsrcid_card_v1): simulation PASS; card test to do.
- #2079: in-band ID card run: A, B, D, E pass, C fails at 7 and 8 sources; twin run added (wfsrcid_card_v2).
- #2080: in-band ID twin run on the card: C refusals equal by port 6 (routing); wfsrcid_card_v3, wfsrcid_cli_v2.
- #2081: header order test on the card (wforder_card_v1): the order decides for 3 of 5 refused runs.
- #2082: retry after a refusal on the card (wfretry_card_v1): 43/45 and 41/45 within 12 tries.
- #2083: scope of items 18 and 13 rest (ITEM18_SCOPE_v1.md), design only.
- #2084: held routes (wf_cell_v9, wf_srcp_v2, wf_sinkp_v4, wf_mut2_v20, tang/gen_grid_v27.py --hold, wfhold_v1.py, wfhold_card_v1.py, wfhold_cli_v1.py): simulation 17/17, card build wfhold_16x4 12,797 LUT4; card run pending.
- #2085: held routes PASS on the card (51/51); wfhold_cli_v2.py fixes the result string; tang/wfhold_card_results_v1.txt.
- #2086: route table (tang/gen_grid_v28.py --routes, wfgrid_sim_v26.py, tb_wfgrid_cmd_v3.v, wfroutes_v1.py, wfhold_v2.py, wfroutes_card_v1.py, wfroutes_cli_v1.py): simulation 8/8, card build wfroutes_16x4 13,349 LUT4; card run pending.
- #2087: route table PASS on the card (24/24); tang/wfroutes_card_results_v1.txt.
- #2088: TOL cost measured (rtl/wf_cell_v10.v counter per cell: too big; wf_cell_v11.v shared tick, two flags: +300 sites).
- #2089: time-out of held routes (rtl/wf_cell_v12.v, wf_srcp_v3.v, wf_sinkp_v5.v, wf_mut2_v21.v, tang/gen_grid_v29.py --tol, wftol_v1.py, wftol_card_v1.py, wftol_cli_v1.py): simulation 8/8, card build wftol_16x4 14,373 LUT4; card run pending.
- #2090: time-out PASS on the card (24/24); tang/wftol_card_results_v1.txt.
- #2091: serial buffer (tang/gen_grid_v30.py --stream, rtl/wf_bram_v1.v, wfgrid_sim_v28.py, tb_wfgrid_cmd_v5.v, wfstream_v1.py, wfroutes_v3.py, wfstream_card_v1.py, wfstream_cli_v1.py, build_wfgrid_v15.sh): simulation 11/11, card build wfstream_16x4 15,896 LUT4; card run pending.
- #2092: serial buffer PASS on the card (36/36); tang/wfstream_card_results_v1.txt.
- #2093: item 19 measurement (where the LUT4 go; kill hardware already off); tang/wfspace_results_v1.txt.
- #2094: byte-indexed serial reply (tang/gen_grid_v31.py --bytereply, wfgrid_sim_v29.py, wfbyter_v1.py): simulation passes, but 89 LUT4 larger in yosys; not built; tang/wfbyter_results_v1.txt.
- #2095: wffeat_cli_v1.py (route table / time-out / serial buffer switchable per build); build tol=off 14,737 LUT4; card test pending.
- #2096: wffeat build (no time-out) PASS on the card, 51/51 + 24/24 + 36/36; tang/wffeat_card_results_v1.txt.
- #2097: one shared serial-buffer RAM (tang/gen_grid_v32.py --sharedbuf, wfgrid_sim_v30.py, wfshared_v1.py, wffeat_cli_v2.py buffer=shared); full build 15,552 LUT4, 24 BSRAM; card test pending.
- #2098: one-RAM full build PASS on the card, four suites (51/51, 24/24, 36/36, 24/24); tang/wfshared_card_results_v1.txt.
- #2099: tol=off buffer=shared build 14,415 LUT4 (69 %); CLI manual WFFEAT_CLI_v1.md.
- #2100: tol=off buffer=shared build PASS on the card (51/51, 24/24, 36/36); tang/wffeat_min_card_results_v1.txt.
- #2101: route cell lists (tang/gen_grid_v33.py --cells, rtl/wf_mut2_v22/v23.v, wfcells_v1.py, wfcells_card_v1.py, wffeat_cli_v3.py cells=on): simulation 9/9, build 15,020 LUT4; card test pending.
- #2102: cell lists card test PASS (tang/wfcells_card_results_v1.txt).
- #2103: route records as offsets (tang/gen_grid_v34.py --celloffs, rtl/wf_mut2_v24/v25.v, wfcellso_v1.py, wffeat_cli_v4.py): simulation 9/9, build 16,181 LUT4 = larger than the bitmap; not run on the card.
- #2104: fail-over by rebuild (tang/wffail_v1.py, wffail_results_v1.txt): simulation 3/3; card needs a runtime dead mask.
- #2105: fail-over with K + G rebuild (tang/wffail_v2.py, wffail_card_v1.py, wfgrid_sim_v33.py, wffeat_cli_v5.py kill=on): simulation 3/3, build 15,807 LUT4; card test pending.
- #2106: fail-over card test PASS (tang/wffail_card_results_v1.txt).
- #2107: failure decisions; what the card reports for a dead source or sink (tang/wfdeadss_v1.py): same outward result, no reason given.
- #2108: decisions: host-side map history log; dead vs resting cell states (proposal).
- #2109: failure map (tang/gen_grid_v35.py --failmap, rtl/wf_mut2_v26/v27.v, wffailmap_v1.py, wffailmap_card_v1.py, wffeat_cli_v6.py failmap=on): simulation 6/6, build 16,042 LUT4; card test pending.
- #2110: failure map card test PASS (tang/wffailmap_card_results_v1.txt).
- #2111: cell states, epoch and M/L commands (tang/gen_grid_v36.py, wfcellstate_v1.py, wfcellstate_sim_v1.py, wfcellstate_card_v1.py, wffeat_cli_v7.py); sim 11/11.
- #2112: cell states card test PASS (tang/wfcellstate_card_results_v1.txt).
- #2113: return-path probe, not separated yet (tang/wfreturnpath_probe_v1.py).
- #2114: return path decision: one retry, no new hardware (tang/wfreturnpath_probe_v2.py).
- #2115: rebuild from the route table alone, sim 3/3 (tang/wfreseq_v1.py).
- #2116: rebuild-from-table card test written, not yet run (tang/wfreseq_card_v1.py, wffeat_cli_v8.py).
- #2117: rebuild-from-table card test PASS (tang/wfreseq_card_results_v1.txt).
- #2118: one-retry rule (tang/wfcellstate_v2.py, wfcellstate_retry_sim_v1.py, wfretry_card_v1.py), trimmed rebuild test (tang/wfreseq_card_v2.py), wffeat_cli_v9.py; card tests not yet run (PASS on the card in #2120).
- #2119: STATUS_v1.md (baseline before the Kintex build), wffeat_cli_v10.py card commands (tang/wfcardcmd_v1.py), WFFEAT_CLI_v1.md and CLI_TODO_v1.md corrected.
- #2120: one-retry rule and trimmed rebuild PASS on the card, ten suites (tang/wfretry_card_results_v1.txt, wfreseq_card_v2_results_v1.txt).
- #2121: ten suites PASS again after a fresh load, wffeat_cli_v10.py (20 Dec).
- #2122: Kintex port, first files in `k7/` (bridge, top, xdc, Vivado script); bridge PASS in simulation, no build yet (20 Dec).
- #2123: first Vivado run failed on default_nettype; `k7/run_vivado_wfk7_v2.tcl` (20 Dec).
- #2124: Kintex 16x4 built (timing met), loaded, alive; `k7/wfk7_ptyproxy_v1.py` (20 Dec).
- #2125: Kintex card: held routes and route table PASS over JTAG; serial buffer failed (bridge drop), `k7/wfk7_bridge_v2.v` (20 Dec).
- #2126: correction: bridge v2 had two drivers on `lost` (Vivado DRC), fixed (20 Dec).
- #2127: Kintex 16x4: all ten suites PASS on the card over JTAG (20 Dec).
- #2128: above 64 cells: `tang/gen_grid_v37.py`, a 16 x 8 plugboard generated, not built or tested (20 Dec).
- #2129: Kintex 16 x 8 (128 cells) built, held routes 51/51 PASS on the card (20 Dec).
- #2130: Kintex 16 x 8: route table 24/24 and serial buffer 36/36 PASS too (20 Dec).
- #2131: banked masks above 64 cells, `tang/gen_grid_v38.py`, bank command 0x4E; simulation PASS on 72 cells (20 Dec).
- #2132: host side of the banks, `tang/wfbank_host_v1.py`, `tang/wfbank_card_v1.py`; full-feature 16 x 8 build folder made (20 Dec).
- #2133: Kintex 16 x 8 with kill, failure map, cell lists, cell states: bank suite PASS on the card (20 Dec).
- #2134: the six remaining kill suites mapped to 16 x 8 (`tang/*_16x8_v1.py`, `tang/run_kill_16x8_v1.sh`); not yet run on the card (20 Dec).
- #2135: Kintex 16 x 8: all six kill suites PASS on the card (20 Dec).
- #2136: time-out suite for 16 x 8; 256-cell 32 x 8 design (`tang/gen_grid_v39.py --ram10`, `rtl/wf_ram_v2.v`, `tang/wf256_card_v1.py`); simulated, not yet built (20 Dec).
- #2137: Kintex 16 x 8 with time-out: PASS 24/24 (TOL limit 0.335 s at 50 MHz found) (20 Dec).
- #2138: Kintex 32 x 8 (256 cells): built, 9/9 PASS on the card (20 Dec).
- #2139: scope of the fused wirefab + S-Core test (`FUSED_WIREFAB_SCORE_SCOPE_v1.md`); a plan, nothing built (20 Dec).
- #2140: the return route and its release in the fused test (options A/B/C); plan only (20 Dec).
- #2141: fused test: A first; fixed S-Core attach point and a volatile destination table (idea); plan only (20 Dec).
- #2148: fused card test 20 of 20 rounds pass; link flush fix wffused_card_v2.py (20 Dec).
- #2147: FIRST FUSED RUN ON THE CARD PASSES (wirefab + S-Core + adapter, one chip) (20 Dec).
- #2146: the first fused build prepared for the card (wfk7_fused_top_v1, run_vivado_wfk7_fused_v1.tcl, wffused_card_v1.py); not built (20 Dec).
- #2145: fused test F2: wirefab 16x8 + adapter + real S-Core in one simulation, word in / answer out correct (20 Dec).
- #2144: fused test F1b: adapter + real S-Core block in simulation, sums of 1/4/8 words correct (20 Dec).
- #2143: fused test F1: adapter wf_sc_adapter_v1 (data in, data out) simulated, errs=0 (20 Dec).
- #2142: fused test: three flagged adapter ports and the order of events; plan only (20 Dec).
- #2149: stream job (N words in, N out) simulated N=1,3,8,32 PASS with the real S-Core; wf_sc_adapter_v2, gen_grid_v41, sc_top_k7_fused_v3; card build and wffused_card_v3.py prepared, not run on the card (20 Dec).
- #2150: stream job on the card PASS: 1, 4, 32 words (x3 rounds); build wfstreamf 46,337 LUT, WNS +2.175, WHS +0.013 (20 Dec).
- #2151: autonomous return (gen_grid_v42 --auto) simulated N=1,3,8,32 PASS with the real S-Core; card build and wffused_card_v4.py prepared, not run on the card (20 Dec).
- #2152: autonomous return on the card PASS: 1, 4, 32 words (x3 rounds); build wfautof 47,368 LUT, WNS +2.442, WHS +0.016 (20 Dec).
- #2154: autonomous return by ID (port 6) simulated N=3 PASS; wffused_card_v5.py --id prepared, same bitstream wfautof, not run on the card (21 Dec).
- #2155: autonomous return by ID on the card PASS: 4 and 32 words (x3 rounds), same bitstream wfautof (21 Dec).
- #2156: job sequencing step 1: two-job chain through the fabric simulated N=3 PASS; wf_sc_adapter_v3, gen_grid_v43, sc_top_k7_fused_v4; host still arms the second return; no card build (21 Dec).
- #2157: job sequencing by a return table (b n k): K jobs after one arm, simulated K=2, K=3 PASS; card build and wffused_card_v6.py prepared, not run on the card (21 Dec).
- #2158: job sequencing on the card PASS: K=1,2,3,8 jobs after one arm, up to 32 words; build wfseqf 46,568 LUT, WNS +2.690, WHS +0.042 (21 Dec).
- #2159: compute cores in the fused grid simulated: add/sub (cell 18) and xor/and (cell 19) alone and in front of the S-Core PASS; card script v7 and grid wfcoref ready (21 Dec).
- #2160: compute cores on the card PASS (add, xor, sub, and; core -> S-Core -> answer), 3 rounds, bad 0 (21 Dec).
- #2161: data-chosen path simulated (gen_grid_v45 --sel, command d): a key word's low byte picks the sink by ID, 6/6 PASS; card script v8 and grid wfselc ready (21 Dec).
- #2162: data-chosen path on the card PASS, 3 rounds x 6 selects, bad 0 (21 Dec).
- #2163: correction to #2162: wfselc 47,105 LUT, WNS +2.833, WHS +0.033 (21 Dec).
- #2164: data-chosen path edge cases simulated (unknown ID rejected, multi-word payloads, gen_grid_v46 command e); card script v9 and grid wfselh ready (21 Dec).
- #2165: data-chosen path edge cases on the card PASS (unknown ID rejected, 1 to 32 words), wfselh 47,817 LUT, WNS +1.894, WHS +0.011 (21 Dec).
- #2166: data chooses between cores, a sink and the S-Core (gen_grid_v47 command f, four stored routes), simulated PASS; card script v10 and grid wfroute ready (21 Dec).
- #2167: data chooses between cores, a sink and the S-Core on the card PASS (18/18); wfroute 47,732 LUT, WNS +1.465, WHS +0.015 (21 Dec).
- #2168: docs tidy: FUSED_WIREFAB_SCORE_SCOPE_v2.md (state of the fused build) and open items in S_CORE_TODO.md (21 Dec).
- #2169: scope of the Hex-N detector in front of the wirefab (WIREFAB_DETECTOR_FRONT_SCOPE_v1.md); a plan, nothing built (21 Dec).
- #2170: detector in front of the wirefab, fabric-only simulation PASS (gen_grid_v48 --ports2 and command g, wf_det_adapter_v1.v, wfdet_teach_v1.py, wfdet_sim_v1.py); 14/14 windows to the right sink; no build or card yet (21 Dec).
- #2171: detector in front, card build written (wfk7_fused_top_v5.v, run_vivado_wfk7_fused_v5.tcl, wffused_card_v11.py); not built, not run (21 Dec).
- #2172: detector in front on the card PASS, 42/42 windows, bad 0 (wfdet: 47,133 LUT, WNS +2.205, WHS +0.036) (21 Dec).
- #2173: run-time bank for the detector in front (wf_det_adapter_v2.v, wfdet_teach_v2.py, wfk7_fused_top_v6.v, wffused_card_v12.py); adapter and grid sims PASS; card build written, not run (21 Dec).
- #2174: run-time bank on the card PASS, 45/45 windows, bad 0 (wfdetrt: 47,812 LUT, WNS +2.514, WHS +0.017); plan WIREFAB_DETECTOR_FRONT_PLAN_v1.md (21 Dec).
- #2175: step 2 first form, stream of data words sorted by the detector (wffused_card_v13.py); written, not run on the card (21 Dec).
- #2176: stream sort on the card PASS, 200 words, bad 0; noisy words land mostly in the right stream; correction: time per word is mostly a fixed 0.3 s wait in the script (21 Dec).
- #2177: card script v14, stream sort with the record polled at once (baseline for the grid-side loop); written, not run (21 Dec).
- #2178: stream sort on the card with the record polled at once PASS, 17.6 ms per word with the host in the loop (21 Dec).
- #2179: design of the grid-side stream loop, option B (WIREFAB_STREAM_LOOP_DESIGN_v1.md); design only (21 Dec).
- #2180: detector adapter v3 (key frame then word frame), unit test PASS (21 Dec).
- #2181: grid-side stream loop in gen_grid_v49 (command `h n`), fabric sim 8 words PASS (21 Dec).
- #2182: card build for the loop (top v7, tcl v7, grid wfloop, card script v15) written, selftest PASS; not built yet (21 Dec).
- #2183: wfloop built (timing met); card run v15: no answer to first A poll; diagnostic script wffused_loopdiag_v1.py (21 Dec).
- #2184: loop works on the card for 1-8 words; card script v16 (tolerant poll) (21 Dec).
- #2185: grid-side stream loop on the card PASS, 200 words, bad 0, under about 1.1 ms per word (upper bound) (21 Dec).
- #2186: route memory step 1: gen_grid_v50 --loopclk (clocks per loop word), sim PASS, 1870 clocks per word (21 Dec).
- #2187: design of route memory (WIREFAB_ROUTE_MEMORY_DESIGN_v1.md), design only (21 Dec).
- #2188: route memory in gen_grid_v51 (--rmem), fabric sim PASS; replay 3 clocks slower than the search (21 Dec).
- #2189: route memory failure-fallback sim (wfdet_sim_v6.py) FAILED; suspected adapter v3 blocking (21-22 Dec).
- #2190: adapter v4 (in_ready = 1), route memory fallback sim PASS (22 Dec).
- #2191: card build for route memory (top v8, tcl v8, grid wfmem, card script v17) written, not built (22 Dec).
- #2192: route memory on the card PASS, 200 words, 4 searched / 196 replayed, 1867 vs 1870 clocks (22 Dec).
- #2193: route memory failure fallback on the card PASS (--fail), 200 words, bad 0 (22 Dec).
- #2194: route to the S-Core inside the loop (gen_grid_v52 --scret), sim with the real S-Core PASS (22 Dec).
- #2195: card build for the S-Core route (grid wfsc, card script v18) written, not built (22 Dec).
- #2196: route to the S-Core inside the loop on the card PASS, 200 words, 56 through the S-Core (22 Dec).
- #2233: pointer to wfsens2-2 (built, timing met, card test PASS 120 of 120) in Imago-FPGA-Explorations (23 Dec).
- #2232: pointer to wfsens2-1 (32 stored routes, sink groups per id, simulation PASS, card build prepared) in Imago-FPGA-Explorations (23 Dec).
- #2231: pointer to wfsens1-3 (built, timing met, card test PASS 120 of 120) in Imago-FPGA-Explorations (23 Dec).
- #2230: pointer to wfsens1-2 (scope notes: sink groups by a wider route memory, id table with a job per id; scope only) in Imago-FPGA-Explorations (23 Dec).
- #2229: the new repository is linked from the S-Core page, the documentation index and the session start page (docs only, 23 Dec).
- #2228: pointer to wfsens1-1 (id-keyed front end, simulation PASS, card build prepared) in Imago-FPGA-Explorations (23 Dec).
- #2227: pointer to wfgps6-3 (built, timing met, card test PASS 120 of 120) in Imago-FPGA-Explorations (23 Dec).
- #2226: pointer to sensorpack-1 (host-side sensor and protocol source, tests PASS) in Imago-FPGA-Explorations (23 Dec).
- #2225: pointer to wfgps6-2 (card build of steps 6 and 7 prepared, simulation PASS) in Imago-FPGA-Explorations (22 Dec).
- #2224: pointer to wfgrp7-4 (step 7, group of sinks by key rotation, simulation PASS) in Imago-FPGA-Explorations (22 Dec).
- #2223: pointer to wfgrp7-3 (step 7 second experiment, same-ID pairs) in Imago-FPGA-Explorations (22 Dec).
- #2222: pointer to wfgrp7-2 (scope of the per-word sink choice) in Imago-FPGA-Explorations (22 Dec).
- #2221: pointer to wfgrp7-1 (step 7, same ID on several sinks, simulation) in Imago-FPGA-Explorations (22 Dec).
- #2220: pointer to wfgps6-1 (step 6, sink-defined rules, simulation PASS) in Imago-FPGA-Explorations (22 Dec).
- #2219: GPS chain files archived (s-core/archive/gps-chain/), pointer to Imago-FPGA-Explorations (22 Dec).
- #2218: time-code GPS chain built and run on the card, PASS 120/120 (22 Dec).
- #2217: Imago-FPGA-Explorations reorganised per build, licences added; archiving here deferred (22 Dec).
- #2216: GPS chain copied to the new repository Imago-FPGA-Explorations; links added (22 Dec).
- #2215: time codes in the chip: bench, interpreter and full-chip sim PASS; build pending (22 Dec).
- #2214: GPS chain built and run on the card, PASS 120/120 (22 Dec).
- #2213: time codes + probation after a gap, model v9 on real runs (22 Dec).
- #2212: chain model on real recorded bicycle GPS data; gaps and range weaknesses (22 Dec).
- #2211: GPS chain through the whole simulated chip PASS (4 fixes); card package prepared (22 Dec).
- #2210: GPS filter as an S-Core job (programs/gps_filter_v1.s), equals model v8 on 1,800 jobs (22 Dec).
- #2209: GPS front end in front of the Hex-N bank, bench PASS (22 Dec).
- #2208: correction of the GPS plan, front-end speed wires modelled (22 Dec).
- #2207: S-Core capabilities for the GPS chain read, 32-bit metres model (22 Dec).
- #2206: GPS chain in integer arithmetic only, matches floating point (22 Dec).
- #2205: GPS chain model v3, S-Core filter plus rejection-type rates (22 Dec).
- #2204: GPS chain model v2, tuned wire edges, long outages (22 Dec).
- #2203: Python model of the GPS cleaning chain (gps_chain_model_v1.py), no hardware (22 Dec).
- #2202: Hex-N detector layer on the card (wfhex), 200 words PASS, 16.10 % LUT (22 Dec).
- #2201: wfhex card build for the Hex-N detector (top v9, tcl v9, card v19), sim PASS (22 Dec).
- #2200: Hex-N detector layer through the wirefab in simulation, PASS (adapter v2, top v9, 22 Dec).
- #2199: gen_grid_v53 --rsel (16 stored routes, --ram10), sim PASS (22 Dec).
- #2198: real Hex-N detector (bank v19 + hold) behind wf_hexn_adapter_v1, bench PASS (22 Dec).
- #2197: scope of the real Hex-N detector layer in front of the wirefab (WIREFAB_HEXN_DETECTOR_SCOPE_v1.md), scoping only (22 Dec).
- #2234 (23 Dec): pointer to build wfsens3 in Imago-FPGA-Explorations: a job per id (adapter id table, two sensor jobs), whole-chip simulation PASS, not built.
- #2235 (23 Dec): pointer to wfsens3-2: built, timing met, 51,310 LUT; card test pending.
- #2236 (23 Dec): pointer to wfsens3-3: card test PASS 120 of 120, a job per id.
- #2237 (23 Dec): pointer to wfsens4-1: host-loaded id table, step 1 (table, byte protocol, chain 3 test build), simulation PASS, not built.
- #2238 (23 Dec): pointer to wfsens4-2: id table step 1 on the card, PASS (JTAG user register 3).
- #2239 (23 Dec): pointer to wfsens4-3: id table step 2 simulated: front end and adapter read the host-loaded table, two tables in the whole-chip sim, not built.
- #2240 (24 Dec): pointer to wfsens4-4: id table step 2 on the card, PASS with two tables.
- #2241 (24 Dec): pointer to wfsens5-1: UART side step 1: Modbus RTU parser, simulated.
- #2242 (24 Dec): pointer to wfsens5-2: Modbus RTU parser on the Kintex card, PASS.
- #2243 (24 Dec): pointer to wfsens5-3: ESP32 fake Modbus sensor and serial bridge, simulated.
