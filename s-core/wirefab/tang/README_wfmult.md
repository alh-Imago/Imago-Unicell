# wfmult: the wirefab multiplier on the Tang Nano 20K (ledger #1982)

A bit-serial n x n multiplier (n = 4 or 8) built from real wirefab cells (`rtl/wf_mut2_v6.v`, NB=0, NOSELF=1), a loader that sets up the paths by itself, and an exhaustive self-test that runs on the card. Not yet on a card: simulated and routed only.

| File | What it is |
|---|---|
| `gen_tang_v1.py N [NB]` | Makes `wfmultN/` (or `wfmultN_nb1/`): `board_top_wfmultN.v`, `wfmultN.cst`, `tb_wfmultN.v`, the two UART modules. Placement and pin mapping are those of `rtl/gen_mult_v2.py`, cell model "two". |
| `build_wfmult_v1.sh DIR [SEED]` | yosys `synth_gowin -nowidelut`, nextpnr at 27 MHz, `gowin_pack`; writes `DIR/wfmultN.fs` only when timing is met. The `.fs` is git-ignored. |
| `run_wfmult_v1.sh DIR [PORT]` | Linux: `openFPGALoader -b tangnano20k`, wait, then `wfmult_host.py`. |
| `wfmult_host.py [PORT] [--quick]` | The PC side; `--selftest` needs no board. Writes `wfmult_results.txt` and `.json` (keep a copy). |
| `wfmult_results_v1.txt` | What was measured so far (simulation and routing). |

**To run (Alan):** `python3 gen_tang_v1.py 8` (already generated in the repo), `sh build_wfmult_v1.sh wfmult8`, `sh run_wfmult_v1.sh wfmult8` (`sudo` if the port needs it). Build `wfmult4` first if you want the small one.

**What is on the card:** only the cells of the layout (6 for 4 x 4, 10 for 8 x 8; every connection is between touching cells, so no wire cells), a loader FSM that does the header sequence of the testbench clock for clock (arm, go, wait for the answer, halt, wait for the lock, clear), four or eight source words, the sink, a checker (x * y computed on the card), and an 8N1 serial frame engine at 115200.

**Serial protocol:** `V` -> `V n ncells NB`; `M x y mode` -> `P status product setup_clocks data_clocks` (status bit0 all headers locked, bit1 sink done, bit2 leftover state in a cell, bit3 product wrong; mode bit0 = sink stalls every other clock); `T mode xmax` -> `E ntest errors bad_x bad_y bad_got clocks` (every x in 0..xmax with every y, in hardware).

**LEDs:** 0 heartbeat, 1 a product is running, 2 lit once any product was wrong (sticky), 3 lit when a `T` run finished with no errors.

**What a pass shows:** the whole 8 x 8 multiplier (65,536 products) correct on silicon, with the sink always ready and stalling, no state left in any cell after a product, and the clocks per product (setup + data) counted on the card.
