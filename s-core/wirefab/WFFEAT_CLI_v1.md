# wffeat: building and testing the wirefab with the optional features switched on or off (v1, ledger #2099, 19 Dec 2026; updated to #2119)

`wffeat_cli_v10.py` builds the 16 x 4 plugboard for the Tang Nano 20K with held routes, and lets you leave out the three features that cost the most space. It then tests the build on the card with only the suites of the features that build has. It sits next to the older `wfab_cli_v2.py` (see `WFAB_MANUAL_v2.md`, which is not changed) and uses its store, loader and record format. Older CLIs (`wffeat_cli_v2.py` without `cells=`, `wfhold_cli_v2.py`, `wfroutes_cli_v1.py`, `wftol_cli_v1.py`, `wfstream_cli_v1.py`, `wffeat_cli_v1.py`) are left as they were; each hard-codes one combination.

## 1 The commands

```
python3 wffeat_cli_v10.py build hold [routes=off] [tol=off] [stream=off] [buffer=shared] [cells=on|offsets] [kill=on] [failmap=on] [cellstate=on] [seed=N] [name=NAME] [note=TEXT]
python3 wffeat_cli_v10.py test BUILD [sim] [port=/dev/ttyUSBn]
python3 wffeat_cli_v10.py status | lists | failmap | rebuild | kill CELLS | revive CELLS|all    (section 3b)
python3 wffeat_cli_v10.py help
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
| `cells=on` | the CELL LIST of each route (section 4b): off unless asked | byte `0x80 + n` | cell lists | routes |
| `cells=offsets` | the route record as OFFSETS instead of the bitmap (ledger #2103): same byte 0x80+n; LARGER at 64 cells (16,181 LUT4), not recommended | byte `0x80 + n` | route records | routes |
| `kill=on` | the card KILL command (section 4c) for the fail-over test: off unless asked | `K`, `Z` | fail-over | cells=on |
| `failmap=on` | the FAILURE MAP (section 4d): off unless asked; its suite also needs `kill=on` | byte `0x58` | failure map | routes |
| `cellstate=on` | the version number (epoch) of the retired-cell mask and the commands `M`, `L` (section 4e); the states ok / suspect / dead are kept by the host | `M`, `L` | cell states | cells=on kill=on failmap=on |

The first four defaults are the full build (everything on, two RAMs); `cells` is off unless you ask for it. `routes=off` turns the time-out and the serial buffer off too; asking for `tol=on` or `stream=on` together with `routes=off` is refused, and so is `buffer=shared` with `stream=off`. The features are chosen when the design is made, so a switched-off feature is not in the bitstream at all.

## 3 The suites `test` runs

In this order, and the result is PASS only if every suite passes (a failing suite does not stop the later ones):

1. **held routes** (always): 3 rounds of 17 runs, 51 checks (`HOLD CARD RESULT PASS`).
2. **route table** (if routes): 3 rounds of 8 runs, 24 checks (`ROUTES CARD RESULT PASS`).
3. **serial buffer** (if stream): 36 checks, 512 frames each way over route 0, 300 over route 1, refusals, replay (`STREAM CARD RESULT PASS`).
4. **cell lists** (if cells): 3 rounds of 9 runs; each run's table and lists are read, every list must be one connected chain of hex neighbours touching its source and sink cell, held routes share no cell, and a held route's list does not change while it stays held (`CELLS CARD RESULT PASS`).
5. **time-out** (if tol): 3 rounds of 8 runs, 24 checks, TOL = 13,500,000 clocks = 0.5 s (`TOL CARD RESULT PASS`). It is last because it switches the time-out on.

## 3b Card commands (a build is loaded; `wffeat_cli_v10.py`)
Small commands that talk to the card that is loaded now (volatile load, `test BUILD` loads one). The port is found by itself or given as `port=/dev/ttyUSBn`. The plugboard is 16 x 4. CELLS is a list such as `39,40,54-56`.

| command | what it does | the build needs |
|---|---|---|
| `status` | the retired cells, the version number (epoch), the route table | `cellstate=on` |
| `lists` | the route table and the cells of each held route | `cells=on` |
| `kill CELLS` | retire the cells; they die at the first clock of the next run | `kill=on` |
| `revive CELLS` or `revive all` | bring the cells back (`L`) or all (`Z`) | `cellstate=on` for chosen cells |
| `failmap` | read the failure map of the last failed header and say what it means; tells you to retry once when the destination answered | `failmap=on` |
| `rebuild` | rebuild every held route from the table: writes the config word and one header per route (port 2, the sink cell) and runs a `HOLD` run; the source words stay as they are | `kill=on` (route table) |

These commands are written and parse; they have not been run on the card (ledger #2119). The one-retry rule itself is in `wfcellstate_v2.py` (a host library); `failmap` only prints the advice, it does not run the retry.

## 4 The shared buffer RAM

The serial buffer is 512 frames of 32 bits, built from 16 block RAMs of 32 words (the only block-RAM shape that was found correct on this chip, see `README.md`). By default there are two of them, one for the frames sent and one for the frames received. With `buffer=shared` there is one:

* `U` writes the frames into it;
* `P` reads frame i, plays it over the held route, and writes the word that arrives over frame i;
* `Y` reads it back.

So the uploaded frames are **overwritten** by what was received. When the route only carries the word through, the two are equal and nothing is lost. A second `P` replays the received words, not the uploaded ones; a route that changes the word (through a compute cell) leaves its results where the frames were. Every test route so far carries the word unchanged, so the card tests cannot tell the two layouts apart.

## 4b The cell list of each route (`cells=on`)

When a source's header has locked its path, the cells that became locked since the previous header are that route's cells. The card keeps them next to the route table (two lock bits per cell, because a cell has two lock slots). Read them with the single serial byte `0x80 + n` (n = route 0 to 7); the reply is `C` n flags(1 byte: bit 7 valid, bit 6 held) cells_a(8 bytes) cells_b(8 bytes), where bit k of the 64-bit big-endian number is cell k (slot a, then slot b). The source and sink cells do not lock themselves, so a list holds only the cells in between (a route from cell 0 to cell 19 in the 6 x 4 simulation locks 3 cells). A list stays while its route is held, and goes with the route (released, time-out, or a plain run). This is what fail-over needs: which routes use a cell that has died. They are used by fail-over (4c), the cell states (4e) and `lists` (section 3b).

## 4c Fail-over (`kill=on`, needs `cells=on`)
A dead cell breaks every held route that passes through it, and a broken route cannot release itself (its tail bit stops at the dead cell), so the card rebuilds. The host (1) reads the table and the cell lists and finds the affected routes: the lists that hold the cell; (2) sends `K` + the mask of the dying cells (8 bytes, bit k = cell k) + a delay of 0 (2 bytes): the cells die at the first clock of the NEXT run; the card answers `K`; (3) sends `G` + the same mode as the first run (held, not KEEP): the cells are reset and the source words and the header script, still in the card's RAM, set every route up again, round the dead cell. Nothing else is written, so the rebuild is 13 bytes from the host. `Z` revives every cell. Suite `wffail_card_v1.py`: three routes, three dead cells (first, middle, last of route 0's list). Simulation: `wffail_v2.py` (3 of 3). The routes are rebuilt from the program in the RAM (all routes of the program in one run); rebuilding from the route table alone, for routes set up in separate runs, needs no sequencer on the card: the host does it (4f, ledger #2117).

## 4d The failure map (`failmap=on`)
When a header fails (nobody answers, or the way back cannot be locked) the card keeps a snapshot of where the scout wave got to, for the LAST failed header of the run; it is cleared when the next run starts. Serial `X` (byte 0x58) returns 21 bytes: `X`, flags (bit 7 valid, bit 6 the destination ANSWERED), header number, source cell, destination (cell or ID), 8 bytes of wave marks (bit k of the big-endian 64-bit number = cell k was marked by the wave), 8 bytes of locks (cells busy with a route). How to read it: a dead cell still RECEIVES the wave, so it is marked but passes nothing on; the cells behind it stay unmarked. POCKET = unmarked, unlocked cells other than the source; RING = marked cells next to the pocket (the candidates for the break).
* valid 0: no header failed in the last run.
* valid 1, nothing marked: the SOURCE is dead (it never sent the wave).
* valid 1, not answered, pocket empty: the wave flooded every cell and nobody answered: the ID does not exist.
* valid 1, not answered, pocket not empty: part of the grid is cut off; the ring is where to look (in the simulation, a sink with its four neighbours dead gave pocket = the sink, ring = exactly the four dead cells).
* valid 1, ANSWERED: the destination was found but the way back could not be locked: a dead SINK or a dead cell on the way back (the map alone does not say which; the wave was stopped at the destination, so the pocket is not a wall).
Suite `wffailmap_card_v1.py` (builds with `kill=on failmap=on`): six scenarios. Simulation: `wffailmap_v1.py`.

## 4e Cell states (`cellstate=on`)
A cell is ok, SUSPECT or DEAD. The card holds only the retired mask (the cells it treats as dead, set by `K`) and its version number, the EPOCH (16 bits), which counts up every time the mask changes: `K` taking effect, `L`, `Z`, or a cell dying in the middle of a run (simulation). `M` returns `M`, 8 bytes mask (bit k = cell k), 2 bytes epoch. `L` + 8 bytes mask + 2 spare bytes revives only those cells (`Z` revives all); the answer is `L`. The states and the strikes are kept by the HOST (`wfcellstate_v1.py`), which also appends every run to a log (JSON lines): time, epoch, retired mask, event, who was blamed, states, table, cell lists. Rules:
* A failed header's failure map names the cells to blame: nothing marked = the source; destination answered = nobody is blamed yet (the way back or the sink is broken, to be separated later); nobody answered and nothing unreached = the ID does not exist (nobody is blamed); a pocket = the RING is blamed.
* A blamed cell gets a strike and is SUSPECT; with two strikes (one retry after a pause) it is DEAD and the host retires it with `K`.
* A successful run of the same header clears that header's suspects (they were resting); cells in a held route's list are alive.
* Every logged map carries the epoch it was built under; a map from an older epoch is to be re-checked, and its cell lists say at once which maps use a cell that has just died.
Suite `wfcellstate_card_v1.py`; simulation `wfcellstate_sim_v1.py` (11 of 11).

**The one-retry rule** (`wfcellstate_v2.py`, ledger #2118): when the destination answered but the route failed, nobody is blamed at first and the host retries the same header once. If the retry fails the same way, the SINK is dead and is retired; if it succeeds, the sink is alive and the fault was transient or a cell on the way back (a cell dead from the start is never on the way back, the wave goes round it); that cell is not named. A different failure in between resets the pending retry. Suite `wfretry_card_v1.py` (dead sink, resting sink, interrupted), simulation `wfcellstate_retry_sim_v1.py` (5 of 5).

## 4f Rebuild from the route table alone (no new hardware; runs with `kill=on`)
Routes set up in separate runs can be rebuilt without a sequencer on the card: the host reads the table (`T`: source, sink cell, held flag of each route), sends `K` for the dead cell, writes ONE new script made only from the table (per held route a header with port 2, the sink named by its CELL number, destination = the table's sink) and runs it as a `HOLD` run, which resets the cells. About 5 bytes a route plus `K` and `G`. The table does not hold the source operation, role or port, so only plain source routes are rebuilt this way; the sink IDs stay the host's list. Suite `wfreseq_card_v1.py` (three routes in three runs, three dead cells); simulation `wfreseq_v1.py` (3 of 3, ledger #2115).

The trimmed rebuild (`wfreseq_card_v2.py`) writes only the source words, the config word and the header entries (7 words); the sink ID table stays in the RAM from the setup runs. The first card result of the full-image rewrite was 0.43 s (ledger #2117).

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
| the same with cell lists (`tol=off buffer=shared cells=on`) | 15,020 | 72 | 24 | 108.9 | #2101 |
| the same with route records as offsets (`cells=offsets`) | 16,181 | 78 | 24 | 116.4 | #2103 |
| the same with cell lists and the kill command (`cells=on kill=on`) | 15,807 | 76 | 24 | 121.0 | #2105 |
| the same with the failure map as well (`failmap=on`) | 16,042 | 77 | 24 | 111.3 | #2109 |
| the same with the cell state version (`cellstate=on`) | 16,306 | 78 | 24 | 116.0 | #2111 |

The working target is 80 % of the card (16,588 LUT4); routing gets hard above about 70 %. The Fmax is the placer's figure and moves with every routing; the card clock is 27 MHz. Other combinations are not measured; the build prints its own result when it finishes.

## 6 Where it was run on the card

* `tol=off`, two RAMs: held routes 51/51, route table 24/24, serial buffer 36/36 (ledger #2096).
* all on, one RAM: held routes 51/51, route table 24/24, serial buffer 36/36, time-out 24/24 (ledger #2098).
* `tol=off buffer=shared`: held routes 51/51, route table 24/24, serial buffer 36/36 (ledger #2100).
* `tol=off buffer=shared cells=on`: all four suites PASS on the card (#2102).
* `cells=on kill=on failmap=on cellstate=on` (build `wffeat_16x4_20261219_8`, 16,306 LUT4): held routes 51/51, route table 24/24, serial buffer 36/36, cell lists 27/27, cell states 11/11, failure map 6/6, fail-over 3/3, rebuild from the table 3/3 (#2112, #2117; before it: fail-over #2106, failure map #2110).
* Written but not yet run on the card: the one-retry rule suite and the trimmed rebuild (#2118), and the card commands of section 3b (#2119).
* Not run on the card with this CLI: `routes=off`, `stream=off`, `cells=offsets`.

## 7 Honest limits

* The size of a combination is known only for the rows of the table above; the others are estimates until built.
* The serial buffer was tested with 32-bit frames only, one frame length per route setup, one route at a time, and a play shorter than the time-out.
* The time-out was tested for "kept alive" and "given up" at 0.1 s and 2.5 s with TOL 0.5 s; the window edges were not measured.
* The 80 % target is for the whole card; this build family is now at 71 to 78 % (the full build with the cell state version is 78 %; the time-out does not fit next to the kill hardware).

## 8 Files

`wffeat_cli_v10.py` (this CLI), `tang/wfcardcmd_v1.py` (its card commands), `wffeat_cli_v9.py` (without the card commands), `wffeat_cli_v8.py` (without the retry and trimmed suites), `wffeat_cli_v7.py` (without the rebuild suite), `wffeat_cli_v6.py` (without `cellstate=`), `wffeat_cli_v5.py` (without `failmap=`), `wffeat_cli_v4.py` (without `kill=`), `wffeat_cli_v3.py` (without `cells=offsets`), `wffeat_cli_v2.py` (without `cells=`), `wffeat_cli_v1.py` (without `buffer=`), `tang/gen_grid_v33.py` (the generator: `--hold --routes --tol --stream --sharedbuf --cells`), `rtl/wf_mut2_v22.v` and `v23.v` (the cell pair with the lock output), `tang/build_wfgrid_v16.sh` (yosys, nextpnr, gowin_pack), `tang/wfhold_card_v1.py`, `wfroutes_card_v1.py`, `wfstream_card_v1.py`, `wftol_card_v1.py`, `wfcells_card_v1.py` (the card suites), `tang/wfshared_v1.py`, `wfcells_v1.py`, `wfcellsreg_v1.py` and `tang/wfgrid_sim_v30.py`, `wfgrid_sim_v31.py` (the simulation suites on the shared-RAM and cell-list designs), `tang/wf*_results_v1.txt` (the card results).
