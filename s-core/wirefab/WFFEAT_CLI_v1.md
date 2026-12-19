# wffeat: building and testing the wirefab with the optional features switched on or off (v1, ledger #2099, 19 Dec 2026)

`wffeat_cli_v2.py` builds the 16 x 4 plugboard for the Tang Nano 20K with held routes, and lets you leave out the three features that cost the most space. It then tests the build on the card with only the suites of the features that build has. It sits next to the older `wfab_cli_v2.py` (see `WFAB_MANUAL_v2.md`, which is not changed) and uses its store, loader and record format. Older CLIs (`wfhold_cli_v2.py`, `wfroutes_cli_v1.py`, `wftol_cli_v1.py`, `wfstream_cli_v1.py`, `wffeat_cli_v1.py`) are left as they were; each hard-codes one combination.

## 1 The commands

```
python3 wffeat_cli_v2.py build hold [routes=off] [tol=off] [stream=off] [buffer=shared] [seed=N] [name=NAME] [note=TEXT]
python3 wffeat_cli_v2.py test BUILD [sim] [port=/dev/ttyUSBn]
python3 wffeat_cli_v2.py help
```

Every other `wfab` command (`builds`, `design`, `load`, `id`, ...) works as in the manual. A build takes ten to twenty minutes (yosys, nextpnr, gowin_pack). `store=DIR` or the environment variable `WFAB_STORE` picks the build store (default `~/wfab_builds`).

`test` loads the bitstream into the card's **volatile memory only** (nothing is written to the card's flash), waits for the serial port, runs the suites and records PASS or FAIL in the build's record. `test BUILD sim` runs the same suites on the RTL simulation instead (several minutes each).

## 2 The switches

Held routes are always in (a route can be kept for several words and released on request). Three things can be left out:

| switch | what it is | serial commands | tests | needs |
|---|---|---|---|---|
| `routes=off` | the ROUTE TABLE: 8 records (source cell, sink cell, held or not) that the card keeps for the routes it has set up | `T` | route table | nothing |
| `tol=off` | the TIME-OUT: a held route nobody has used for 1 to 2 ticks is released by itself (the tick is RAM word 0xC1, in clocks; 0 = off) | none (a RAM word) | time-out | routes |
| `stream=off` | the SERIAL BUFFER: frames loaded over the serial line, played over a held route, read back | `U`, `P`, `Y` | serial buffer | routes |
| `buffer=shared` | ONE buffer RAM instead of two (see section 4) | same | same | stream |

All four defaults are the full build (everything on, two RAMs). `routes=off` turns the time-out and the serial buffer off too; asking for `tol=on` or `stream=on` together with `routes=off` is refused, and so is `buffer=shared` with `stream=off`. The features are chosen when the design is made, so a switched-off feature is not in the bitstream at all.

## 3 The suites `test` runs

In this order, and the result is PASS only if every suite passes (a failing suite does not stop the later ones):

1. **held routes** (always): 3 rounds of 17 runs, 51 checks (`HOLD CARD RESULT PASS`).
2. **route table** (if routes): 3 rounds of 8 runs, 24 checks (`ROUTES CARD RESULT PASS`).
3. **serial buffer** (if stream): 36 checks, 512 frames each way over route 0, 300 over route 1, refusals, replay (`STREAM CARD RESULT PASS`).
4. **time-out** (if tol): 3 rounds of 8 runs, 24 checks, TOL = 13,500,000 clocks = 0.5 s (`TOL CARD RESULT PASS`). It is last because it switches the time-out on.

## 4 The shared buffer RAM

The serial buffer is 512 frames of 32 bits, built from 16 block RAMs of 32 words (the only block-RAM shape that was found correct on this chip, see `README.md`). By default there are two of them, one for the frames sent and one for the frames received. With `buffer=shared` there is one:

* `U` writes the frames into it;
* `P` reads frame i, plays it over the held route, and writes the word that arrives over frame i;
* `Y` reads it back.

So the uploaded frames are **overwritten** by what was received. When the route only carries the word through, the two are equal and nothing is lost. A second `P` replays the received words, not the uploaded ones; a route that changes the word (through a compute cell) leaves its results where the frames were. Every test route so far carries the word unchanged, so the card tests cannot tell the two layouts apart.

## 5 Sizes (16 x 4, Tang Nano 20K, nextpnr, seed 1, LUT4 placed)

| build | LUT4 | % | block RAMs | Fmax | ledger |
|---|---|---|---|---|---|
| held routes only (`routes=off`) | 12,797 | 61 | | 119.5 | #2085 |
| + route table | 13,349 | 64 | | 104.4 | #2087 |
| + route table and time-out (`stream=off`) | 14,373 | 69 | | 120.4 | #2090 |
| + route table and serial buffer (`tol=off`) | 14,737 | 71 | 40 | 125.1 | #2095 |
| all three, two RAMs (default) | 15,896 | 76 | 40 | 117.5 | #2092 |
| all three, one RAM (`buffer=shared`) | 15,552 | 75 | 24 | 110.4 | #2097 |
| route table and serial buffer, one RAM (`tol=off buffer=shared`) | 14,415 | 69 | 24 | 113.5 | #2099 |

The working target is 80 % of the card (16,588 LUT4); routing gets hard above about 70 %. The Fmax is the placer's figure and moves with every routing; the card clock is 27 MHz. Other combinations are not measured; the build prints its own result when it finishes.

## 6 Where it was run on the card

* `tol=off`, two RAMs: held routes 51/51, route table 24/24, serial buffer 36/36 (ledger #2096).
* all on, one RAM: held routes 51/51, route table 24/24, serial buffer 36/36, time-out 24/24 (ledger #2098).
* Not run on the card with this CLI: `routes=off`, `stream=off`, `tol=off buffer=shared` (built in #2099, card result pending).

## 7 Honest limits

* The size of a combination is known only for the rows of the table above; the others are estimates until built.
* The serial buffer was tested with 32-bit frames only, one frame length per route setup, one route at a time, and a play shorter than the time-out.
* The time-out was tested for "kept alive" and "given up" at 0.1 s and 2.5 s with TOL 0.5 s; the window edges were not measured.
* The 80 % target is for the whole card; this build family is already at 71 to 76 %.

## 8 Files

`wffeat_cli_v2.py` (this CLI), `wffeat_cli_v1.py` (the same without `buffer=`), `tang/gen_grid_v32.py` (the generator: `--hold --routes --tol --stream --sharedbuf`), `tang/build_wfgrid_v15.sh` (yosys, nextpnr, gowin_pack), `tang/wfhold_card_v1.py`, `wfroutes_card_v1.py`, `wfstream_card_v1.py`, `wftol_card_v1.py` (the card suites), `tang/wfshared_v1.py` and `tang/wfgrid_sim_v30.py` (the simulation suites on the shared-RAM design), `tang/wf*_results_v1.txt` (the card results).
