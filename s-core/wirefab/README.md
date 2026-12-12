# wirefab - wire-by-data cell fabric (offshoot of S-Core)

Working name. An idea from Alan (12 Dec 2026): a field of identical **1-bit cells** (S-Core style) in which the wiring is itself found by the fabric, with no central router and no addresses. A request sends a **scout wave** outward; the first arrival claims each cell; a **backtrace** locks the winning path; data then streams bit by bit; the **last bit (tail) releases the path** as it passes. Compute cells hold a tiny **truth table**, so a few cells plus the wires the fabric finds between them make a working circuit.

Status: **a Python model only** (cycle-level, no Verilog, no hardware). Everything below is **measured in the model** (`results_v2.txt`, `demo_results_v2.txt`) unless marked *plan*. Whether it would fit and run on the Tang Nano 20K or the Kintex is not known. Branch: `S-Core_go`. Ledger: #1928.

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

## The cell (modelled)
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
