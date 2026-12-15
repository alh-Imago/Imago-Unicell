# points.md — ACTIVE part (currently entries #1974 onward)

**This is the real, currently-open tail of the single, canonical
points.md ledger — the file new entries get appended to.** Split
across multiple files purely because GitHub won't render a file over
~512KB in the browser; no entry content was changed, reworded, or
reordered. See `points/INDEX.md` for the full real map of which part holds
which entries, and `points.md` (repo root) for the short, canonical pointer
every session should still start from.

**Naming convention, for future-me:** this file keeps the stable name
`points_active.md` (no entry range in the filename) for as long as
it's still being appended to, so appending never requires a rename.
Once it approaches ~350KB, seal it — rename to `points_NN_XXX-YYY.md`
with its real final range, start a fresh, empty `points_active.md`
for continued work, and add the sealed file's own row to `points/INDEX.md`.

---

## #1974 -- 13 Dec 2026 -- THE LEDGER IS SEALED THROUGH #1973 (part 17), AND THIS FILE STARTS FRESH

The open file had reached 464 KB (`tests/test_status_files_v1.py` fails above 450 KB), so it was sealed as `points/points_17_1797-1973.md` (entries #1797-#1973, none edited; only the file's own header line and size note were changed to the sealed-part form, as for part 16). Done after the commit of #1973, which had been pushed with the status test failing on exactly this size limit (my command chain ignored the test result; noted). Also changed: the rows in `points/INDEX.md` (part 17 and the open file), the reading list in `CLAUDE.md` and `current/START.md` (the newest sealed part is now part 17). Nothing else.

Next entry: #1975.


---

## #1975 -- 13 Dec 2026 -- PLACEMENT TOLERANCE: COMBINED CELL ON EVERY SITE (B1) AGAINST ON A 1-IN-3 LATTICE (B1/3), EQUAL LUT

Alan's question (after #1974): does the combined two-bank cell, though dearer, buy flexibility in where a design can be placed? Measured in the model only (`placement_tol_v1.py`, built on `many_exp_v10`: touching allowed, vertical link, measured costs, budget 238,880 Xilinx LUT; B1 = 21x21 = 441 cells all combined, B1/3 = 29x29 = 841 cells of which 281 combined). Results `placement_tol_results_v1_n8d0.txt`, `placement_tol_results_v1_n4d8.txt`. 200 fabrics per table cell. Programs: 8 sources + 7 compute (n8d0) and 4 sources + 11 compute (n4d8).

**T1, pins squeezed into a small window (empty fabric, success % of one program):**

| program | layout | R=3 | R=4 | R=8 | R=12 | R=20 |
|---|---|---|---|---|---|---|
| n8d0 | B1 | 85.0 | 94.5 | 99.5 | 100 | 100 |
| n8d0 | B1/3 | 99.0 | 99.5 | 100 | 100 | 100 |
| n4d8 | B1 | 97.5 | 99.5 | 100 | 100 | 100 |
| n4d8 | B1/3 | 100 | 100 | 100 | 100 | 100 |

**T2, one more program after the fabric is loaded to a share of that layout's own capacity (R=12, success %, programs preloaded in brackets):**

| program | layout | 0 % | 25 % | 50 % | 75 % | 100 % | 125 % |
|---|---|---|---|---|---|---|---|
| n8d0 | B1 | 100 (0) | 98.5 (2) | 94.5 (3) | 41.5 (5) | 1.0 (7) | 0 (8) |
| n8d0 | B1/3 | 100 (0) | 99.5 (3) | 94.5 (6) | 71.0 (9) | 13.5 (12) | 0 (15) |
| n4d8 | B1 | 100 (0) | 99.5 (3) | 93.0 (6) | 62.0 (8) | 4.0 (11) | 1.0 (14) |
| n4d8 | B1/3 | 100 (0) | 100 (4) | 99.5 (8) | 99.0 (11) | 32.5 (15) | 0 (19) |

**Reading.** In this model the combined cell on every site did NOT give more placement tolerance than the 1-in-3 mix; it gave less, in both tests. Same absolute load, n8d0 with 5-6 programs already on: B1 41.5 % (5 loaded) against B1/3 94.5 % (6 loaded). The reason is the equal LUT budget: B1/3 has 841 cells against 441, so more room for paths, and its compute-capable cells are still 281, more than the 7-11 a program needs. Restricting pins to lattice cells (B1/3: 281 I/O cells) did not hurt at any window tested. The vertical-link rescue (#1964) and core + I/O sharing a cell are real (RTL), but at the measured cell cost they are outweighed by cell count and routing space.

**Scope and flaws.**
- Model only; no RTL, no board. Cell costs are the measured B1 500 / wire 174 Xilinx LUT; a cheaper universal cell (break-even 250-330, #1970) would change this.
- Preload counts for the T2 shares are taken from the earlier capacity runs (#1971: 6.7 / 11.7 programs per run for n8d0, 11.3 / 15.0 for n4d8, B1 / B1/3), rounded; a preload that could not reach its count simply loaded fewer (not recorded per trial).
- The harness in `many_exp_v10.pins_free` wanted 3x as many free I/O cells as pins in a window, which a 1-in-3 lattice cannot meet in a small window; `placement_tol_v1.py` overrides it with 1x for both layouts. Without it B1/3 R=4 showed 0 % (smoke run), an artefact, not a routing limit.
- The two result files print "%%" literally (cosmetic, generator not %-formatted).
- Only two programs (XOR tree and relay chain) and one placer; the multiplier (needs no crossings, #1973) was not run through the model.
- The "flexibility" tested is pin and load tolerance. Not tested: designs that need both layers to cross, or RAM-like I/O at fixed card pins.

Next entry: #1976.


---

## #1976 -- 13 Dec 2026 -- CHEAPER COMBINED CELL: EVERY SITE (B1) AGAINST 1-IN-3 (B1/3), EQUAL LUT

Alan: run the cheaper combined cell against the 1-in-3 layout. Both layouts use the same cell at each price; wire-only two-bank cell 174 Xilinx LUT; budget 238,880. The cheaper cells (400, 330, 250) are NOT designed, they are assumed prices (the break-even range of #1970 is 250-330; measured cell is 500). Model only: `cost_sweep_v1.py` on `many_exp_v10` (touching, vertical link, same placer), results `cost_sweep_results_v1_cap_500.txt`, `_cap_400.txt`, `_tol_250.txt`, `_tol_330.txt`. Capacity: 80 asked per run, 4 runs. Tolerance: 100 fabrics per figure.

**Capacity, programs loaded per run (every site B1 / 1-in-3 B1/3):**

| combined cell cost | grid B1 / B1/3 | 8 src + 7 compute | 4 src + 11 compute |
|---|---|---|---|
| 500 (measured) | 21x21 / 29x29 | 6.5 / 12.5 | 11.8 / 15.8 |
| 400 | 24x24 / 30x30 | 9.0 / 13.8 | 14.5 / 16.5 |
| 330 | 26x26 / 32x32 | 9.8 / 15.2 | 19.2 / 19.0 |
| 250 | 30x30 / 34x34 | 13.8 / 16.5 | 23.5 / 21.5 |

**Tolerance (success % of one more program, R=12; load share of own capacity, programs in brackets):**

| cost | program | layout | R=3 pins | 50 % | 75 % |
|---|---|---|---|---|---|
| 330 | 8 src | B1 | 89 | 88 (5) | 62 (7) |
| 330 | 8 src | B1/3 | 100 | 96 (8) | 63 (11) |
| 330 | 4 src + relay | B1 | 99 | 88 (10) | 40 (14) |
| 330 | 4 src + relay | B1/3 | 100 | 98 (10) | 96 (14) |
| 250 | 8 src | B1 | 93 | 88 (7) | 49 (10) |
| 250 | 8 src | B1/3 | 100 | 98 (8) | 76 (12) |
| 250 | 4 src + relay | B1 | 99 | 90 (12) | 40 (18) |
| 250 | 4 src + relay | B1/3 | 100 | 100 (11) | 96 (16) |

**Reading.** The 1-in-3 layout still wins or ties on capacity at every price except the cheapest on the deep program: at 330 the two tie (19.2 / 19.0) and at 250 every site is ahead (23.5 / 21.5, 4 src + relay), while on the 8-source program 1-in-3 stays ahead even at 250 (16.5 / 13.8). The gap closes steadily as the cell gets cheaper. On tolerance 1-in-3 is as good or better at every price tested, including 250. Honest limits: every-site wins only where the program is deep and the cell is about 250 or less; no cheaper cell exists yet; 4 runs per capacity figure so differences of one program are inside the noise; at 100 % load most figures are near 0 for both; tolerance at 250/330 was not run at 400 or 500 (500 is in #1975).

Next entry: #1977.


---

## #1977 -- 13 Dec 2026 -- HOW SMALL CAN THE COMBINED CELL BE MADE: NODES ON ONE LAYER (354 LUT), AND A FAULT FOUND IN THE TWO-LAYER CELL (wf_mut2_v4) ON RANDOM PLACEMENTS

Alan: see how small the combined cell can be made. Four results, one of them a correction.

**1. Where the 500 goes (yosys, flattened, Xilinx LUT).** The cell the model prices at 500 is C1=1, C2=0, IO=1, VIA=1 of `wf_mut2_v4` (core 1, source and sink in one cluster, ONE role at a time; matches the model, which holds one node per cell). The 562 I quoted earlier in this session is a different cell (core 2 + I/O working AT THE SAME TIME), used for the 10-cell multiplier; the model does not use it. Parts of the 500: two path layers 174, compute core 97, source 29, sink 36, glue 164 (bank latch, steering of the node's signals to either layer, valid masks, face masks). Taking out single pieces of glue saves 20-30 each (data/tail valid masks 28, face masks 19, input steering 28); there is no single big item.

**2. Smallest change found: attach the nodes to ONE layer (bank A) only.** `rtl/wf_mut2_v5.v` = wf_mut2_v4 plus parameter NB; NB=0 is v4 (regression: tb_mut2_two_v3/_v4, tb_mut2_split_v2, tb_mut2_via_v1, tb_mult4_v2 all PASS as v4). NB=1: no bank latch, nodes see only bank A waves and backtraces, a node's wave goes out on bank A only; bank B is a through layer and a path reaches a node on bank B by changing layer (vertical link) in an earlier cell. Sizes (Xilinx LUT / Gowin LUT4, `rtl_sizes_nb_v1.txt`): one-role cell 354 / 416 (v4: 501 / 538), compute-only 280 / 340, I/O-only 252 / 288, core + I/O at once 377 / 435 (v4: 562 / 636), plain wire 174 / 177 (unchanged). 354 is within about 18 LUT of the sum of its parts (174 + 97 + 29 + 36 = 336), so the glue is nearly gone; going lower needs the parts themselves smaller. Not tried.

**3. RTL fault found in wf_mut2_v4 (the proven two-layer cell).** New sweep `rtl/run_nb_grid_v1.py`: chain A,B -> F -> S on the 12x8 grid of two-layer cells, 40 random pin placements per layout (split lattice, and every cell core + I/O), seeded. wf_mut2_v4 (NB=0): split 24 PASS / 16 not (9 locked all paths but delivered no data, leaked cells; 7 failed to lock), every-cell 22 PASS / 18 not (8 no-data, 10 no-lock). The one-plane cell on the same 40 every-cell placements: 40 of 40 PASS. The failures are always in header 1 (the second path) or in the data after all locked. They are the same with the vertical link off (VIA=0), so not the link; cause NOT found. The earlier RTL checks of the two-layer cell (#1961-#1964, #1973) used a handful of placements, which is why this was not seen. The 8x8 and 4x4 multipliers are unaffected (all connections touch). Final NB=1 (wave on bank B suppressed): 40 of 40 and 40 of 40, also with stall 1 (80 of 80 and 80 of 80); an earlier NB=1 version that still sent a node's wave out on bank B failed 3 and 1 of 40 (dead-end marks), fixed. `tb_mult4_v2`, `tb_mult4_two`, `tb_mult8_two` PASS on NB=1 (8x8: 444 products, setup 125 clocks against 119). `tb_mut2_two_v4` fails on NB=1 by design (it puts core 2 on bank B). Two-layer results in earlier entries that depended on random placement should be read with this in mind; the model has always assumed the cell routes.

**4. Model with nodes on bank A only** (`wirefab_v11.py`, `test_wirefab_v11.py` 3/3 PASS, including all 40 RTL placements routed; `many_exp_v11.py`, `cost_sweep_v2.py`, `placement_tol_v2.py`; results `cost_sweep_results_v2_nb1_*.txt`). Equal LUT budget, cost 354 / wire 174, 4 runs of 80 asked:

| layout | 8 src + 7 compute | 4 src + 11 compute |
|---|---|---|
| every site (25x25) | 7.8 | 12.8 |
| 1-in-3 (31x31) | 11.8 | 16.2 |

For comparison the v4 cell at 500 in the same layout gave 12.5 and 15.8 (#1975/#1976): the same programs fit, with a 29 % smaller combined cell. Cheaper still, at assumed 300 and 280: 1-in-3 holds 13.0 / 18.8 against every-site 8.8 / 16.2 (300) and 10.5 / 17.0 (280); every-site does not catch up. Tolerance (100 fabrics, 1-in-3 at 354): pins within 3 cells 99 / 100 %; with the fabric loaded to 50 % of its capacity another program routes 66 % (8 src) and 89 % (4 src + relay) of the time, against 94.5 / 99.5 for v4 at 500 in #1975/#1976: the bank restriction costs placement tolerance in the model. The model gives v4 credit for a cell that fails about 40 % of the RTL placements, so the two are not a like-for-like comparison.

**Scope and flaws.** Synthesis counts are before place and route. The cause of the v4 failures is not found; whether a small fix repairs v4 (and keeps its model tolerance) is open. The RTL sweep is one program shape (chain of 3), 3 headers, MODE 1; stall 0/1 for NB=1 only. The model comparison uses assumed prices 300 and 280 (no such cell exists). The 8x8 test ran for NB=1 only; the 4x4 for both. `cost_sweep_results_v2_nb0_cap_500.txt` is a smoke run (K=40, 2 seeds), kept as the regression of many_exp_v11 against many_exp_v10 (7.0 / 13.0 / 11.5 / 16.0 programs against 6.5 / 12.5 / 11.8 / 15.8).

Next entry: #1978.


---

## #1978 -- 13 Dec 2026 -- CAUSE OF THE TWO-LAYER CELL FAULT FOUND AND FIXED (wf_mut2_v6); A SECOND LAYER DOES CARRY MORE PROGRAMS

Alan asked why the two-layer cell would route worse than the single layer, and whether the search itself could be biased. Corrects the open point of #1977 ("cause not found").

**Cause.** The rule "one node uses each face NUMBER once" (in the model since #1961: `_dst_ok`, the held-face test at the source) was not enforced for the node of `wf_mut2_v4`, only for the path planes. Two ways it broke, both traced on a failing placement:
1. WAVE OUT. A compute cell's result header sent its search wave out on all six faces on both layers, including a face it already held as an operand. The wave left on the other layer of that face, the answer came back there, but the cell's layer latch for that face was already fixed to the operand's layer, so it steered the result onto the operand's layer: the path locked, the sink received nothing (leaked cells). Traced: F had operand a on face 2 and result on face 2.
2. WAVE IN. A wave reaching the other layer of a face the node already holds was offered to the node as its second operand, which then bound the same face number (traced: operand b on face 0, the face of operand a); the header then failed to lock.
So: not a bias of the search toward a layer (ties still go to layer A, as before), but the node answering on, and sending on, a face it should have excluded; an exclusion the model always applied and the RTL did not. NB=1 (nodes on bank A only) had hidden most of it because the held face's other layer was never offered to the node.

**Fix.** `rtl/wf_mut2_v6.v` = wf_mut2_v5 plus parameter NOSELF (default 1): a node's wave does not leave through a face it holds, and waves on a held face are not offered to the node (each cluster separately: cluster 1 and core 2). NOSELF=0 is v5/v4. Cost: one-role cell unchanged at 500 Xilinx LUT (538 -> 550 Gowin LUT4); core 2 + I/O 558 -> 596; with NB=1 348 / 420 (`rtl_sizes_nb_v2.txt`).

**Tests** (`rtl/rtl_results_v13.txt`, `run_grid_v2.py`, `run_v6_v1.sh`). Chain A,B -> F -> S on the 12x8 grid, 40 random placements for each of two layouts, three seeds (1977, 2024 with XOR and back-pressure, 31337): v6 NB=0 240 of 240 PASS (v4: 46 of 80 on seed 1977); v6 NB=1 240 of 240. The existing tests on v6 NB=0 all PASS with the same clock counts as v4 (tb_mut2_two_v3 and _v4, split_v2, via_v1, mult4, 8x8: 444 products, setup 119, data 30). One sweep result I had to discard: two sweeps run at the same time shared a build directory (NO RESULT lines); re-run alone. The first half of the fix (wave out only) left 7 and 10 of 40 failing to lock, which is how the second mechanism was found.

**Does a second layer carry more?** Yes, in the model (`layers_same_cells_v1.py`, 21x21 = 441 cells, 60 programs asked, 4 runs, same placer, touching allowed): programs loaded, 8 src + 7 compute / 4 src + 11 compute: one plane 2.5 / 4.2; two layers with the vertical link 6.5 / 11.8 (2.6 and 2.8 times); two layers, nodes on bank A only 5.2 / 8.5. So the second layer is worth about 2.6-2.8 times the programs on the same cells, and putting the nodes on one layer gives back about 20-28 % of that. The earlier RTL fault was the cell, not the idea.

**What stands, what changes.** The model has always assumed a cell that routes; v6 is that cell, so the model comparisons of #1962-#1976 stand (1-in-3 ahead of every site at equal LUT down to a combined cell of about 250). #1977's statement that the model "gives credit to a cell that fails 40 %" is now repaired in the RTL. The RTL sweep covers one program shape (a chain of three headers) in one grid; crowded multi-program loading in RTL is not tested. Per-cell cost: v6 NB=0 500 (as before), v6 NB=1 348. The choice between them is now a pure trade-off: 30 % fewer LUT per combined cell against 20-28 % fewer programs on the same cells, and lower placement tolerance (#1977).

---

## #1979 -- 13 Dec 2026 -- CROWDED MULTI-PROGRAM LOADING IN THE REAL CELL (RTL): WORKS, NO LEAKS, NO WRONG ANSWERS; THE SECOND LAYER LOADS 2.6x MORE

Alan approved the test left open in #1978: many programs loaded one after another into one grid of real cells, then all run at once.

**Test** (`rtl/gen_multi_v1.py`, `rtl/run_multi_v2.py`, `rtl/rtl_results_v14.txt`). 14x10 grid (140 cells), every cell the same combined cell. 12 programs asked per seed (A,B -> F -> S, random non-overlapping nodes), headers loaded one at a time in order until the first that does not lock; then every loaded program streams 33 bits at the same time and the sink words are checked; then a clean re-run with exactly the loaded programs checks that every lock releases. Seeds 1-12, add mode.

**Results (programs loaded of 12 asked, per seed).** v6 NB=0 (nodes on either layer): 7,6,5,5,4,4,3,5,8,3,0,5 = mean 4.6. v6 NB=1 (nodes on layer A only): 4,3,5,3,2,2,2,2,5,2,0,3 = mean 2.8. One-plane cell (wf_mut_v2): 2,3,2,3,1,2,1,2,2,1,0,2 = mean 1.75. Two layers with the vertical link load 2.6x (NB=0) and 1.6x (NB=1) the programs of the one-plane cell on the same 140 cells, in line with the model of #1978 (2.6-2.8x).
- Wrong answers: 0 in every run (bad_streams=0, all loaded programs, all three cells).
- Leaks: 0 in every clean re-run (leaked_cells=0): the locks of loaded programs all release. (The first run of a seed shows leftover locks of the program that failed to load; that is expected and is not the leak test.)
- A 6-seed run with XOR and back-pressure on NB=0 gave the same loaded counts and 0 wrong answers.
- Every failure to load was checked for blockage: in the lock state at the failure, a search over both layers with node faces ignored (generous) finds no route in 10 of 12 NB=0 cases and 10 of 12 NB=1 cases; the other 2+2 are "no route when every face held by a node is closed" (NB=0 seeds 2, 7) or, for NB=1 seeds 5 and 7, a sink touching its source whose layer-A cell was held by another program's path. My first check wrongly called those two UNEXPLAINED (its touching shortcut did not look at the sink cell's lock); corrected, both are genuine. Checked by hand: seed 7, F(9,0), S(8,1) touching, S layer A locked; same placement with NB=0 loads all 3 programs.

**What this says.** The real cell loads many programs in a crowd and runs them correctly; failures are routing failures that a search of the actual lock state confirms, not cell faults. NB=1 (the 348 cell) pays in crowded loading: a node cell can be walled in on layer A by someone else's path (the second layer cannot rescue it because nodes only live on A), which is the 40 % fewer programs against 30 % fewer LUT of #1977/#1978, now seen in RTL.

**Scope and flaws.** One grid size (14x10), one program shape (4-node chain), loading order fixed, no retry or re-placement after a failure (the model retries; `multi_model_v1.py` does, and its loaded counts do not match the RTL seed for seed, because loading policy and tie-breaks differ: do NOT read the two as the same measurement). 12 seeds, so the means carry roughly +-1 program. Synthesis sizes are unchanged from #1978 (pre place-and-route). The one-plane run has no blockage check.

---

## #1980 -- 14 Dec 2026 -- 8 x 8 MULTIPLIERS PER LAYOUT (MODEL); TWO CARD SIZES, TWO LAYOUTS

Alan: try the 8 x 8 multiplier first, then look into shrinking the cell; if the cell cannot shrink and both versions work, that gives a smaller option for small cards and a larger one for large cards, a question of physical target.

**Method** (`many_exp_v12.py`, `mult_sweep_v1.py`, results `mult_sweep_results_v1_*.txt`). many_exp_v12 = v11 plus the switch SHAPE: "mult" places the real multiplier topology of #1973 (n sources, n-1 cores in a chain, core 0 takes sources 0 and 1, core k takes core k-1 and source k+1, sink = last core) instead of the XOR tree used in #1962-#1978 (same node counts, different wiring). Same placer, router, touching hand-over, 100 dry runs per program, pins in the radius-12 window, 4 runs per figure, 40 asked per run (8 on the Tang budget). Streamed values are the model's abstract function (XOR), not the multiplier arithmetic: this counts how many multiplier-shaped programs route, not product correctness (that is the RTL of #1972/#1973). The 4 x 4 uses the same program with 4 sources, 3 cores.

**Big card, 238,880 Xilinx LUT (80 % of the XC7K480T, as before; assumed target, not confirmed by the repo).** 8 x 8 multipliers loaded per run:

| layout | grid | combined cells | multipliers (runs) |
|---|---|---|---|
| one plane, 265 LUT a cell | 30x30 | 900 | 4.0 (4,4,3,5) |
| every site, v6 NB=0 cell 500 | 21x21 | 441 | 5.2 (5,6,5,5) |
| 1-in-3, v6 NB=0 cell 500 | 29x29 | 281 | 10.2 (10,10,11,10) |
| every site, v6 NB=1 cell 354 | 25x25 | 625 | 5.0 (5,4,6,5) |
| 1-in-3, v6 NB=1 cell 354 | 31x31 | 321 | 9.0 (10,9,9,8) |

The 4 x 4 at 500: one plane 8.5, every site 13.0, 1-in-3 22.2. So the 1-in-3 two-layer layout fits about 2.5 times the 8 x 8 multipliers of the one-plane cell and about twice those of every-site, the same ordering as for the tree programs (#1976). The 354 cell (nodes on layer A only) gives 9.0 against 10.2: 12 percent fewer multipliers for 29 percent fewer LUT a cell, but because the cheaper cell packs a larger grid the 1-in-3 total is nearly the same. Not measured here: which of the two is better per LUT once place and route is known.

**Small card (Tang Nano 20K, 20,736 LUT4; Gowin sizes measured by yosys: 538 one role, 416 NB=1, wire 177, one-plane 310).** The generic placer gets 0 to 0.5 8 x 8 multipliers per run in 36 to 64 cells (every site 538: 0.2; every site 416: 0.5; 1-in-3: 0; one plane 310: 0). So by the model an 8 x 8 multiplier built from SEPARATE one-role cells does not fit the Tang. The hand-placed 8 x 8 of #1973 does: 10 cells at 5,545 Gowin LUT4 (26.7 %), because its cells hold a core and a source or sink AT ONCE (the 562/636 cell), which the model's one-role cell cannot do. The 4 x 4 fits on the Tang in the model: every site 538: 2.0, 416: 1.8, 1-in-3: 1.0, one plane: 1.0 per run (4 runs).

**Reading for the two-option question.** (a) Small card: the combined cell on every site is the better of the two layouts at 36 to 64 cells (the 1-in-3 lattice needs room: 22 combined cells in the 8x8 grid is too few), and an 8 x 8 multiplier needs the hand-placed core+I/O cells; (b) large card: the 1-in-3 layout at 2.0-2.5 times the multipliers. Both are working designs in RTL (#1977 to #1979), so the choice is by target size, as Alan says. The cell shrink (NB=1, 348 against 500) is already available as the second step of the same choice.

**Scope and flaws.** Model only for the counts; synthesis sizes before place and route; Tang counts rest on 4 runs of a tiny grid, so +-1 multiplier and a placer tuned for large grids (radius-12 pin window, 5/9/14 search radii) are in play; no Tang build; Xilinx and Gowin sizes are not the same unit, so the two cards are not directly comparable by number. Chain topology only; no crossings, no signed numbers.

---

## #1981 -- 14 Dec 2026 -- SHRINKING THE CELL: LITTLE TO GAIN; THE CELL IS NEAR ITS FLOOR (RTL sizes, one functional test)

Alan: see if the cell can be shrunk further. Two ways tried on the wire layer (87 of the 174-LUT plain cell is one layer: standalone `wf_cell_v5` is 75 Xilinx LUT / 76 Gowin LUT4, 19 FF; the rest of the 174 is the two-bank wiring). Sizes: yosys, before place and route (`rtl/rtl_sizes_shrink_v1.txt`).

1. **One-hot face state** (`rtl/wf_cell_v6_onehot_v1.v`, size only, NOT simulated): face numbers held as 7-bit one-hot instead of 3 bits, no binary decode of the outputs. Result 75 -> 76 LUT (84 with the binary face outputs the combined cell uses), FF 19 -> 31. No gain: each of the seven output pins still needs one LUT whatever the encoding. Dropped.
2. **One data stage instead of main + skid** (`rtl/wf_cell_v5_half_v1.v`, drop-in for wf_cell_v5): a cell takes a bit only when empty, so a stream moves at 1 bit per 2 clocks. Sizes (Xilinx / Gowin): standalone layer 58 / 71; plain two-bank wire cell 174 -> 158 / 177 -> 165; one-role combined cell NB=0 500 -> 468 / 550 -> 532; NB=1 348 -> 335 / 416 -> 405. Function: 40 of 40 random-placement chain runs PASS (`run_grid_v2.py 20 0 0 1 1` on a copy of rtl/ with the half-rate cell; two layouts), setup 49 clocks unchanged, but the data phase 77 clocks against 45 for the same placement. So 4 to 9 percent fewer LUT (Xilinx) for a stream about 1.7 times as long. Not adopted as the default; it is a real option for a small card if speed does not matter. Not run with it: stall 1, NB=1, the crowded multi-program run, the multiplier with wire paths.
3. **Where the floor is.** NB=1 one-role cell 348 = two wire layers (2 x 75 = 150, plus about 24 of two-bank wiring) + core 97 + source 29 + sink 36 + about 12 of steering. Reaching 250 would need about 100 LUT out of that, i.e. roughly a whole wire layer or all of the node roles; neither rewrite of the wire cell tried here comes close. In the 1-in-3 layout the plain two-layer wire cell is two sites in three: 174 of an average of about 283 a site (NB=0), so a wire-cell shrink counts about 40 percent of the area but the half-rate saving (16 of 174) is about 4 percent of the average site.
4. **Reading for the two-option question.** Both versions work in RTL: the 500 cell (nodes on either layer, 1-in-3 loads 10.2 8 x 8 multipliers on the big budget) and the 348 cell (nodes on layer A, 9.0). A smaller one only by trading speed (half rate, about 5 percent smaller) or by dropping the second layer, which is the one-plane cell (265, 2.5 times fewer programs in #1978). A third kind of saving, a one-layer wire cell for the 2 sites in 3 that carry only through paths, is not measured; it would lose the paths the second layer gives.

**Scope and flaws.** Sizes before place and route, LUT metric excludes MUXF; the half-rate test is one run of one chain program; the one-hot file was not simulated. This is a search of two ideas, not a proof that no smaller cell exists.

---

## #1982 -- 14 Dec 2026 -- THE WIREFAB MULTIPLIER FOR THE TANG NANO 20K: GENERATED, SIMULATED, ROUTED (NOT YET ON A CARD)

Alan: move on to building the Tang. Built here: everything up to the bitstream; the card run is Alan's.

**What was made** (`s-core/wirefab/tang/`, see `README_wfmult.md`). `gen_tang_v1.py N` writes a Tang top for the n x n bit-serial multiplier of #1973 from real cells (`rtl/wf_mut2_v6.v`, NB=0, NOSELF=1; layout and pin mapping taken from `rtl/gen_mult_v2.py`, cell model "two": only the layout's cells, 6 for 4 x 4, 10 for 8 x 8, all connections touching), plus: a loader FSM that runs the testbench's header sequence clock for clock, source words, the sink, an on-card check of x * y, an 8N1 frame engine (`V`, `M x y mode`, `T mode xmax`: every x with every y in hardware), LEDs, a serial-level testbench, the `.cst` of the other Tang tests, `build_wfmult_v1.sh` (open flow), `wfmult_host.py` (PC side, `--selftest` passes) and `run_wfmult_v1.sh`.

**Results** (`wfmult_results_v1.txt`). Simulation over the serial pins: 4 x 4 all 256 products correct (105 clocks a product), 8 x 8 first 1,024 products correct (185 clocks a product), sink always ready and stalling, 47 single products each; the card-side check catches a deliberately broken table bit (34 of 256 wrong). yosys + nextpnr, one seed, 27 MHz target: 4 x 4 2,401 LUT4 + 438 ALU, Fmax 122.9 MHz; 8 x 8 4,322 LUT4 (20.8 %) + 502 ALU, Fmax 119.2 MHz; both bitstreams written. The full 65,536-product 8 x 8 test is expected to take about 12.1 million clocks (0.45 s at 27 MHz) on the card: extrapolated from the simulation, not measured.

**Faults found on the way (mine, all fixed before the runs above):** reply frames were 144 bits shifted into a 160-bit queue, so two zero bytes led every reply; the first product after power-up read X in simulation because the truth tables were an `always @*` that did not run at time 0 (now explicit assigns); the uninitialised source registers are now initialised.

**Finding: NB=1 (nodes on layer A only, the 348 cell) fails this layout.** Header 5 (source 3 into core 2) never answers and every product fails. The hand layout puts a core and a source in one cell (`core + source/sink at once`); the NB=1 cell had only ever been run with one role per cell (#1977-#1979). Not investigated further; so for the Tang the multiplier is built on the NB=0 cell, which at 4 x 4 / 8 x 8 comes out smaller than the #1973 estimate (8 x 8: 4,322 LUT4 against 5,545 estimated), since yosys drops the unused pins.

**Scope and flaws.** Nothing has run on silicon: simulation and static timing only, one P&R seed. The loader's one-clock timing against the testbench is argued from the waveform, not proved by comparison with the testbench trace beyond the results above. Earlier Tang wirefab tests in the same folder (`wf_top_*`, older cells) are not touched. The wirefab cells run at 27 MHz here; no higher clock was tried.

**To run (Alan):** `cd s-core/wirefab/tang && sh build_wfmult_v1.sh wfmult8 && sh run_wfmult_v1.sh wfmult8` (4 x 4 first if you like: `wfmult4`). Keep `wfmult_results.txt` and `.json`.

---

## #1983 -- 14 Dec 2026 -- CORRECTION TO #1982: THE CARD BUILD FAILED ON ALAN'S MACHINE ("Unconstrained IO urx.rx_IBUF_O"); RECEIVE PIN FIXED

Alan ran `sh build_wfmult_v1.sh wfmult8` and nextpnr stopped in "Pack IOBs" with `ERROR: Unconstrained IO:urx.rx_IBUF_O`; no bitstream (gowin_pack then found no `wfmult8_r.json`). My build here (yosys 0.33, one yowasp nextpnr) had passed, so #1982's "bitstreams written" held only for my tool versions. I do not know his yosys / nextpnr / apycula versions.

**Probable cause (not proved on his machine).** The receive pin fed the receiver module's input directly, so after flattening the pin's net could be named after the module's port (`urx.rx`) and the buffer's name did not match the `UART_RX` line of the .cst on his tools. **Fix** (`gen_tang_v1.py`): the pin now goes first into a flip-flop of the top module (`rx_pin_q`), and the receiver reads that. In my netlist the buffer is now named `UART_RX_IBUF_I` (before: `urx.rx_IBUF_O`). Simulation unchanged: 4 x 4 and 8 x 8 PASS again (one clock more latency on the receive path); routed again: 4 x 4 123.5 MHz, 8 x 8 122.3 MHz, both bitstreams written. The clock buffer is still named `u_c0.F.clk_IBUF_O` and matched on his machine, so it was left alone.

**Not verified:** that the fix clears the error on Alan's tools. If it does not, `yosys -V`, `yowasp-nextpnr-himbaechel-gowin --version` and `pip show apycula` on his machine are the next facts to get.

---

## #1984 -- 14 Dec 2026 -- CORRECTION TO #1983 AND #1982: THE REAL CAUSE OF "Unconstrained IO" WAS THE PIN FILE, WHICH MY BUILD HAD OVERWRITTEN AND I HAD COMMITTED

Alan's second build (after the #1983 fix) stopped at the CLOCK buffer (`Unconstrained IO:u_c0.F.clk_IBUF_O`) with yosys 0.33, the same as mine. So the failure was not a tool-version difference and the #1983 explanation (the receive pin's net name) was wrong; its flip-flop on the pin is harmless and stays. The same error then appeared on my own machine when I re-ran the script.

**Cause (found by looking at the file).** `wfmult4.cst` had been rewritten: `IO_LOC "\u_c0.F.clk_IBUF_O " IOL7A; IO_LOC "UART_TX_OBUF_O" IOT50A; ...`. `gowin_pack -s FILE` writes the physical constraints it used into FILE, and my script passed it the same `.cst` that nextpnr reads. My first build overwrote the pin file with names taken from that build's netlist (`urx.rx_IBUF_O`, `u_c0.F.clk_IBUF_O`), and I committed the overwritten file in #1982. On any later build the buffer names no longer matched (first the receive pin, after #1983 the clock): "Unconstrained IO". My earlier successful runs in #1982 and #1983 passed only because each run used the pin file as left by the previous build; I did not run the script twice from a clean checkout, which would have shown it.

**Fix.** The pristine pin file is `tang/pins_wfmult_v1.cst` (the one of the other Tang tests); `build_wfmult_v1.sh` copies it over `wfmultN.cst` at the start of every build and gives `gowin_pack -s` a separate output file (`wfmultN.phys.cst`, git-ignored); the generator writes the pristine file too; the committed `wfmult4.cst` and `wfmult8.cst` are the pristine ones. The script also now tries `nextpnr-himbaechel`, `nextpnr-himbaechel-gowin`, `yowasp-nextpnr-himbaechel-gowin` in turn, as `build_tang.sh` does (not the cause, but the same choice as the proven script). **Checked:** both designs built from the pristine file, then `wfmult4` built a second time in a row, all three with a bitstream and timing met (4 x 4 123.5 MHz, 8 x 8 122.3 MHz); pin file unchanged after the builds.

**Not verified:** a build on Alan's machine. Lesson for this folder: the same trap exists for any script that passes the same `.cst` to `gowin_pack -s`; `build_tang.sh` copies the `.cst` into its output directory first, which is why it did not hit it.

### #1985 (14 Dec 2026): the 8 x 8 multiplier ran on the Tang Nano 20K; stalling-sink mode failed on the card; yosys's "logic loop" was a real ready chain; core ready now registered (wf_func_v5, wf_mut2_v7). Fix NOT yet confirmed on the card.

**Card result (Alan, `sh run_wfmult_v1.sh wfmult8`, board_top built from #1984):** sink always ready: all 65,536 products, 0 errors, 12,124,159 clocks = 0.449 s (185.0 clocks a product, 145,946 products a second), exactly the simulated figure. Single product: setup 174 clocks, data 31 clocks (1.15 us once paths are set). Sink stalling (mode 1): 36,819 of 65,536 wrong, many products timed out on the data phase; in the 40 single products 15 were flagged, all in the stalling mode (some correct product with the sink-done bit not seen, some wrong). Host printed RESULT: FAIL. So the multiplier works on silicon; the stalling handshake does not.

**Simulation did not show it.** The zero-delay testbenches (4 x 4 all 256 products, 8 x 8 first 1,024) passed with the sink stalling, so the card failure was not reproduced here. The cause below is therefore an explanation that fits the evidence, not a reproduced failure.

**What I found.** Yosys had printed "found logic loop in module board_top_wfmult8" (cells u_c7, u_c8) through wf_func_v4.v lines 25-27 and 37 and wf_mut2_v6.v lines 66 and 101. In wf_func_v4 the ready a core gives upstream is `rdy_a = ha & (~a_v | fire)`, and `fire` includes `o_give`, which uses the DOWNSTREAM ready `rdy_i[outf]`. So a core's ready depends combinationally on the next core's ready. A chain of touching cores is one long combinational path; two cores that pass data both ways form a real loop. With a sink that is always ready the loop sits at one value; with a sink whose ready toggles, a combinational loop can take a different value in hardware than the event order gives in zero-delay simulation. I did not prove this by measurement.

**Change (clone, v4 untouched).** `rtl/wf_func_v5.v`: `rdy_a = ha & ~a_v`, `rdy_b = hb & ~b_v` (registers only, no dependence on the downstream ready). `rtl/wf_mut2_v7.v` is wf_mut2_v6 using wf_func_v5. The generator and `build_wfmult_v1.sh` now use v7/v5. Cost: a core takes a new operand only after it fired, so throughput per core is lower: 8 x 8 now 200.0 clocks a product (was 185.0), 4 x 4 108.0 (was 105.0 at 26,879/256); all 65,536 8 x 8 products would take about 13.1 million clocks = 0.485 s.

**Checked here:** 4 x 4 all 256 products and 8 x 8 first 1,024 products, 0 errors, with and without the stalling sink (iverilog, serial level); both designs build, the yosys logic-loop warning is gone, timing met (8 x 8 137.6 MHz, 4 x 4 132.4 MHz static, seed 1). Also added: stall RATES in the test (mode bits 2:1: every clock / 2 / 4 / 16 clocks) and a few diagnostic runs after the exhaustive tests in `wfmult_host.py`, so the card run will say which rate fails if any does.

**Not verified:** any run of the new bitstream on the card; whether the old failure really was this loop (the card run is the test).

### #1986 (14 Dec 2026): the registered-ready fix PASSES on the Tang Nano 20K; 16 x 16 multiplier generated, simulated and built (fits, 43 % of the LUT4); build reports resource use.

**Card result for #1985 (Alan, 14 Dec, 10:21), 8 x 8, wf_func_v5 / wf_mut2_v7:** `RESULT: PASS`. 40 single products 0 wrong (setup 189 clocks, data 46 clocks = 1.70 us). Exhaustive on the card, all 65,536 products: sink always ready 0 errors; sink stalling every other clock 0 errors (the mode that failed 36,819 times with wf_func_v4); both 13,107,199 clocks = 0.485 s (200.0 clocks a product, 135,000 products a second). Diagnostic runs (x 0..31, every y), stall every 2 / 4 / 16 clocks: 0 errors, 200.0 / 212.0 / 224.0 clocks a product. So the combinational ready chain was the cause of the stalling failure (the failing run and the passing run differ only in that change, plus the stall-rate test code; this is an A/B on one card, one build each, not a repeat over several seeds).

**16 x 16 (generator widened, `gen_tang_v1.py 16`).** Operands and product are now 2 bytes and 4 bytes on the serial link (frames sized from n: M x y mode = 1 + 2 nb + 1 bytes in, 6 + 2 nb out; T arguments mode + xmax in nb bytes; E reply 13 + 4 nb bytes), source/sink word counters 6 bits (streams of 32 bits). For n <= 8 everything is as before (4 x 4 and 8 x 8 re-simulated: same counts, 28,671 and 204,799 clocks, 0 errors). For n = 16 the T test cannot be exhaustive (4.29 billion pairs): it runs x = i*4099 for i = 0..xmax and y = j*31 for j = 0..1023 (low 16 bits), a spread of 1024 y values per x, plus corner values and 30 random pairs in the single-product test. The host (`wfmult_host.py`) reads n from the V reply and sizes its frames to match; `--selftest` passes for 4, 8 and 16.
* Layout: 18 cells (n + 2), 31 headers, 15 cores, same placement code as the 8 x 8 (`gen_mult_v2.py place_two`), NB=0.
* Simulation (iverilog, serial level): V ok; 54 single products (corners 0, 1, 65535, 32768 x 32768 and others, 40 random) 0 errors; T x i = 0..1 with 1024 y each = 2,048 products 0 errors, 770,047 clocks = 376.0 clocks a product; with the sink stalling the same count, 0 errors.
* yosys + nextpnr (seed 1): LUT4 8,991 / 20,736 (43 %), ALU 722, DFF 2,164; Fmax 103.9 MHz static after routing (27 MHz target met). For comparison the same build gives 8 x 8 4,611 LUT4 (22 %), 4 x 4 not rebuilt in this entry. (8 x 8 was 4,560 before this entry's change: the wider serial/counter logic costs about 50 LUT4.)
* Expected on the card for the host's default spread (64 x values x 1024 y = 65,536 products): about 24.6 million clocks = 0.91 s. Measured only in simulation at 2,048 products, not on a card.

**Build script.** `build_wfmult_v1.sh` now prints and saves (`DIR/wfmultN.usage.txt`, git-ignored) the placed-and-routed resource use (LUT4, ALU, DFF, IOB with percent of the device), the timing lines and the number of cells in the layout.

**Not verified:** a 16 x 16 on a card; timing is nextpnr's static figure at one seed; the spread test checks 65,536 of 4.29 billion products on the card, so it is a sample, not a proof, of the 16 x 16.

### #1987 (14 Dec 2026): the 16 x 16 multiplier PASSES on the Tang Nano 20K.

**Card result (Alan, 14 Dec, 10:55; build on his machine, nextpnr 0.11.1 yowasp, seed 1):** resource use identical to the build here: LUT4 8,991 / 20,736 (43 %), ALU 722, DFF 2,164, IOB 7; Fmax 103.92 MHz static after routing (27 MHz met). `RESULT: PASS`. 40 single products 0 wrong (corners, 32768 x 32768, random); one product: setup 365 clocks, data 94 clocks (3.48 us). Spread test on the card, 64 x values x 1024 y values = 65,536 products (x = i*4099, y = j*31 on the low 16 bits): sink always ready 0 errors, sink stalling every other clock 0 errors, both 24,641,535 clocks = 0.913 s (376.0 clocks a product, 71,809 products a second), exactly the simulated 376.0. Diagnostics (x 0..7, 1024 y): stall every 2 / 4 / 16 clocks 0 errors, 376.0 / 400.0 / 421.3 clocks a product.

**Scope.** The card checked 65,536 of the 4.29 billion 16 x 16 products plus 40 single ones: a sample, not an exhaustive proof (the 8 x 8 of #1985 is exhaustive). Each product is checked on the card against x*y.

**Sizes (Tang Nano 20K, LUT4 as placed and routed, seed 1):** 8 x 8 (10 cells) 4,611; 16 x 16 (18 cells) 8,991. Straight-line extrapolation (about 550 LUT4 per extra cell, cells = n + 2; NOT built): 24 x 24 about 13,400 (65 %), 28 x 28 about 15,600 (75 %), 32 x 32 about 17,800 (86 %). Alan's rule: keep builds under 80 % of the device because routing gets harder above it, so about 28 x 28 is the upper end on this card by this estimate. The generator is limited to n <= 16 (192-bit transmit queue is too narrow for the E frame above 20 bits per operand; operand and counter widths would need checking), so none of this is built.

### #1988 (14 Dec 2026): `wfab`, a command line for wirefab builds (target, type, ratio, cells), with the build name and date stored INSIDE the design and a full record per build for the preloader and loader; help file and manual.

**Why (Alan, 14 Dec):** a CLI that holds target, type (pure multiplier or general), for the general type the ratio of the mix, the number of cells, and from them a build name and date that go into the design and are stored on the card (as the S-Core front end does for its builds); then, because the preloader and the loader will need the details of the loaded design, a CLI for those too, with the name string as the key; and a help file and comprehensive documentation.

**What S-Core already has and wfab follows (read, not changed):** `targets_v1.json` (cards, 80 % target), the shell commands `target`, `pick`, `build`, `builds`, `fit`, `card`, build names from the shape, a row `<name>.build.json` beside the bitstream with date, commit and tool versions (`score_names_v3.py`). One difference: S-Core's label is written by the HOST into far RAM after loading (its own file says it is the host's record, not the hardware's); wfab puts the id in the bitstream, so the card itself reports it.

**Files (all new; v1 files untouched):** `s-core/wirefab/wfab_cli_v1.py` (commands target, plan [pick, fit], build, builds, design, load, test, id, selftest, help), `wfab_help_v1.txt` (help and per-topic help), `WFAB_MANUAL_v1.md` (13 sections: ideas, commands, id layout, store and record, use by the preloader and loader, sizes, worked session, trouble, limits); `tang/gen_tang_v2.py` (v1 plus the id, `--out`, `--name`, `--date`, `--type`; writes `build_id.json` with layout and headers), `tang/build_wfmult_v2.sh` (v1 allowing an absolute directory), `tang/wfmult_host_v2.py` (v1 plus `I` and `--id`; selftest passes for 4, 8, 16 bits), `tang/run_wfmult_v2.sh`.

**The id in the design.** Serial command `I` (0x49) answers 25 bytes: `I`, design name (16, zero padded), date (4, YYYYMMDD as a number), type (1 = pure multiplier), bits, cells, NB. The transmit queue grew from 192 to 200 bits for it. The name is the key: `id` reads it from a card and finds the build in the store; `design NAME --json` gives the record: layout (every cell's position and roles), the header sequence in loader order, cell module, serial commands, sizes, commit, tool version, card tests.

**What was run here:** `selftest` all passed (sizes, 80 % budget 16,588 LUT4, general sums, id bytes in the generator output, the Verilog answering I with them, record has layout and headers). Plan commands for mult, general, largest, Kintex. `build general` refuses with the reason. A REAL build through the CLI: `build mult bits=4 sim name=Alan-test4`: serial-level simulation PASS including `I reply name=Alan-test4 date=20261214 type=1 n=4 cells=6 NB=0` and 54 products 0 errors, 256 products on the T test, stalling too; yosys + nextpnr + gowin_pack in 1 min 17 s total: 2,758 LUT4 (13 %), Fmax 142.1 MHz static, bitstream written; `builds` and `design` read it back. The id lookup of `id` against the store was tested with a fake host reply. The 4 x 4 prediction by the old straight line was 2,421 LUT4, the build 2,758 (14 % more: the serial link and loader are a fixed part); the 4 x 4 is now a third measured point, and estimates use the two nearest points.

**Not run:** `load`, `test` and `id` against a real card (no card here); only their parts are tested (host id reading by its selftest, the id in simulation, the store lookup with a fake host). No 16 bit build was made through the CLI (the 16 bit design is the one of #1986 before the id was added); the cost of the id in LUTs was not measured against an otherwise identical build. The date in the design is the clock of the building machine.

**Scope.** `plan general` is a sum of cell sizes (compute 550, wire 177 LUT4 on the Tang; 500 and 174 LUT6 for the Kintex), not measured, without loader or I/O. `build general` does not exist: no general grid top, loader or preloader yet. Kintex: plan only. The multiplier generator builds 2 to 16 bits. The preloader and loader CLI is the next piece and is not started; the record's `format` field is 1 and will be raised if a field changes.

### #1989 (14 Dec 2026): first real run of the wfab CLI on a card: `build mult bits=8 sim` then `test wfm8` on Alan's Tang Nano 20K: PASS, and the card reports its own build name and date.

**Build on Alan's machine (OptiPlex, 11:22):** `build mult bits=8 sim`: size predicted 4,611 LUT4 (measured earlier), serial-level simulation PASS with `I reply name=wfm8 date=20261214 type=1 n=8 cells=10 NB=0`, nextpnr: 4,626 LUT4 of 20,736 (22 %), Fmax 128.1 MHz static (PASS at 27 MHz). The 15 LUT4 over the earlier 8 x 8 (4,611) are the id and the generator change (one build, not isolated).

**Card test (`test wfm8`, same session):** `load` and `test` of the CLI ran for the first time on a card. Output: `build on the card: wfm8, built 2026-12-14, pure multiplier, 8 bits, 10 cells` (the id, read from the bitstream on the card, matches the build in the store); 40 single products 0 wrong (setup 189 clocks, data 46 clocks); exhaustive, all 65,536 products, sink always ready 0 errors, sink stalling every other clock 0 errors, 13,107,199 and 13,107,200 clocks = 0.485 s (200.0 clocks a product); diagnostics stall every 2 / 4 / 16 clocks 0 errors, 200.0 / 212.0 / 224.0 clocks a product. RESULT PASS, recorded in the build's record (`card_tests`). Same figures as the #1985 8 x 8 (one clock different in the stalling total).

**Not run on a card yet:** the `id` command on its own (the id line inside `test` came from the same host code), the lookup of the card's id in the store by `id`, a 16 bit build through the CLI.

### #1990 (14 Dec 2026): `id` and `builds` run on the card; scope of the preloader and loader command line written.

**Card, Alan's machine, 11:23:** `id`: `card on /dev/ttyUSB1: wfm8  built 2026-12-14  pure multiplier  8 bits  10 cells`, then `matches build wfm8_20261214 in the store`. `builds`: `wfm8_20261214  wfm8  20261214  10 cells  4626 (22%) LUT4  128 MHz  sim PASS  bitstream yes  card tests 20261214 PASS`. So the whole wfab chain (build with simulation, load, card test, read the id from the card, find the record) has run on real hardware for the 8 x 8. Not run through the CLI on a card: a 16 bit build.

**Scope written:** `s-core/wirefab/LOADER_SCOPE_v1.md` (a scope, not a design; nothing built). Contents: what the preloader and loader are; what exists, read from the files (model-only pre-loader work of #1944 to #1958 on the old one-plane cell, the script-driven RTL loader `wf_loader_v4` with its BRAM failure of #1936/#1937, the hand-fixed loader inside the generated multiplier tops, the real cell `wf_mut2_v7` whose crowded loading was run in simulation in #1979); the gap that matters (the model was checked against the RTL for the OLD cell; for the real cell the load counts do not match seed for seed); what the card needs and does not have (a general grid top, per-cell control, a header engine on the card because halt and clear must come in the same clock the destination answers, script and table storage in LUT RAM, serial commands, the id with type 2); a command set for the CLI (`card`/`id`, `program`, `preload`, `plans`, `load`, `run`, `release`, `status`, `library`); what can be tested here and what only on a card; an order of work in five steps; seven decisions for Alan with my suggestions. Open: none of the decisions has been made.

### #1991 (14 Dec 2026): loader decisions recorded; RAM side built and simulated (`wf_ram_v1`), card run pending.

**Decision (Alan, 11:27):** work in the order RAM, then header engine, then general grid top; the engine reads the script from the RAM. Recorded in `s-core/wirefab/LOADER_SCOPE_v2.md` (v1 untouched); the other six decisions of v1 are written there as my suggestions, flagged as not confirmed.

**Built:** `rtl/wf_ram_v1.v`, 256 x 32 bit, one port with an owner mux (host / engine), read data one clock after the request. IMPL 0 = LUT RAM; IMPL 1 = eight 32-word x 32-bit block-RAM banks (the one shape that read right in the #1936/#1937 probe). Card test top `tang/wfram/board_top_wfram.v` (serial `V`, `W`, `R`, `T` six patterns written one a clock and read back with a read issued EVERY clock, `X` random read/write mix with back-to-back same-address operations checked against a shadow copy), testbench `tang/wfram/tb_wfram.v`, `tang/build_wfram_v1.sh IMPL`, `tang/run_wfram_v1.sh IMPL`, `tang/wfram_host_v1.py` (selftest passes).

**Measured here:** simulation PASS for both implementations (host words at the bank edges, the six patterns, 20,000-clock random mix with 17,528 operations, 0 errors; `tang/wfram/sim_wfram.txt`). The test does detect faults: with a RAM that drops writes to address 100, patterns 4 and 5 and the random mix report errors and the bench fails. Both build and route on the Tang (seed 1, whole test design including its own 256-word LUT-RAM shadow copy, so these are NOT the RAM's own cost): IMPL 0 4,825 LUT4 (23 %), 2,507 DFF, 256 RAM16SDP4, Fmax 75.9 MHz (reported lines 75.92 and 84.95 for the two clock nets); IMPL 1 3,564 LUT4 (17 %), 1,710 DFF, 128 RAM16SDP4, 8 BSRAM of 46, 74.6 MHz (88.3 for the second line). The difference between the two builds, about 1,260 LUT4 and 128 RAM16SDP4, is the cost of keeping 1 KB in LUT RAM instead of block RAM.

**Not verified:** neither bitstream has run on a card. The block-RAM version is the risk (narrower shapes failed on silicon before); the pipelined read every clock and the same-address write then read are the cases the header engine will use and the earlier probe did not test in this form. Alan to run `sh tang/build_wfram_v1.sh 0`, `sh tang/build_wfram_v1.sh 1`, then `sh tang/run_wfram_v1.sh 0` and `... 1`.

### #1992 (14 Dec 2026): RAM side passes on the card, both implementations.

**Card, Alan's machine, 14:06:** `wfram_i0` (LUT RAM) and `wfram_i1` (block RAM, eight 32 x 32 banks) each: `V` correct, host words at the bank edges PASS, the six patterns (written one a clock, read back with a read issued every clock) 0 errors, 515 clocks each, random mix of 1,749,272 operations (2,000,004 clocks, 0.08 s) 0 errors. RESULT PASS for both. Builds as in #1991 (4,825 / 3,564 LUT4 for the whole test design). Figures in `tang/wfram_results_v1.txt`.

**Scope of the result:** the block-RAM shape coded in `wf_ram_v1.v` reads correctly on this chip with one read per clock and with back-to-back same-address write then read. Not tested: more than one owner change while operations are in flight (the test hands the RAM over only when idle), and any RAM wider or deeper than 256 x 32.

**Decision for the engine step:** use IMPL 1 (block RAM) by default, since it costs about 1,260 LUT4 less and now has a card pass; IMPL 0 stays as the fallback.

### #1993 (14 Dec 2026): header engine `wf_hdr_eng_v1`, equal to the old loader's header sequence clock for clock (simulation).

**Built:** `rtl/wf_hdr_eng_v1.v`. Reads a script of 32-bit entries from the RAM (`wf_ram_v1`): destination cell, source cell, source role (source / core 1 / core 2), destination port (arm a / b / sink / a2 / b2), a reserved `id_mode` bit for the destination-ID match (must be 0; the match itself belongs to the grid top), and a `last` bit. It runs, per header, the sequence of the generated multiplier loader and `tb_mult8_two.v`: arm, go, wait for the destination (`got`), wait for the lock (`lk`), halt and clear in the same clock as before, two spare clocks, timeouts 199. It only sequences; the top decodes the selected cell and mux `got` / `lk` back. The next entry is fetched in the first spare clock, so the RAM read costs no extra clock between headers. Outputs after `done`: `hok`, `fail_idx`, `hdr_idx`. Entry format in the file header.

**Verified (simulation only):** `tang/wfeng/tb_hdr_eng_v1.v` runs 300 random scripts (1 to 64 headers, answer and lock delays from 0 to 300 clocks so timeouts and aborts occur, 236 runs with a failed header) from the real RAM, both IMPLs, and compares every output against a copy of the old loader's header machine every clock: 731,576 clocks compared, 0 errors. Three deliberate faults (halt not held in the abort clock, a timeout one clock short, go one clock late) are all caught. Results in `tang/wfeng/sim_hdr_eng_v1.txt`.

**Size:** engine alone, yosys pre place and route: 22 LUT4, 34 ALU, 53 flip-flops. The cell decode and the got / lk muxes are in the top and not counted.

**Not done:** not run against real cells or on a card; the clock-for-clock claim is against the old loader's FSM, not yet against the cells. That is the job of the grid top, where the 8 x 8 multiplier is the first program and must give the same products and clock counts as `wfmult8`. The ID match is not built.

### #1994 (14 Dec 2026): the general grid top; an 8-bit multiplier runs as a PROGRAM from the RAM in simulation, same clock counts as `wfmult8`; builds and routes (5 x 3, 15 cells, 41 %). Card run pending.

**Built:** `tang/gen_grid_v1.py` (generator, `--w --h --name --date --ram --n`), `tang/wfgrid_prog_v1.py` (program builder), `tang/wfgrid_host_v1.py` (PC side, `--selftest` passes), `tang/build_wfgrid_v1.sh`, `tang/run_wfgrid_v1.sh`, generated `tang/wfgrid_5x3/` (top and testbench). A W x H hex grid of identical cells `wf_mut2_v7` with C1=0, C2=1, IO=1 (every cell can be a core, a source or a sink, one role at a time; 665 LUT4 each before place and route, measured by yosys for this entry; 814 with the second core, 424 as I/O only, 177 as plain wire). The RAM (`wf_ram_v1`, block RAM) holds everything the program needs: script (0x00..), core tables (0x40 + cell), source stream words (0x80 + cell), config word (0xC0, stream length). A sweep loads tables (cfg strobes) and source words from the RAM, then the header engine (`wf_hdr_eng_v1`) runs the script; the top decodes the engine outputs into per-cell go / abort / arm and muxes got / lock back. The cell that is the destination of a header with port 2 is the collecting sink. Serial: `V`, `I` (id type 2), `W` / `R` RAM words, `G mode` run (reply: status, product word, setup and data clocks, header count, first failed header, sink cell, total clocks). The multiplier is placed by the same function as the old tops (`gen_mult_v2.place_two`) into the corner of the grid; unused cells sit idle. Which multipliers fit: box 3 x 3 for n = 2..5, 4 x 3 for n = 6, 4 x 4 for n = 7, 5 x 3 for n = 8 (read from `place_two`).

**Verified in simulation (iverilog, over the serial pins):** 5 x 3 with the 8 bit multiplier: 20 products (corner cases, random, every third with a stalling sink at the four rates) all correct. **Header phase 123 clocks, data phase 46 clocks: 123 + 46 + 20 = 189 = the setup figure `wfmult8` reported (the old counter ran through the 20 closing clocks), and 46 = its data figure.** So with the engine and the RAM in the loop the cells behave clock for clock as in the hand-fixed multiplier top; the general top adds a sweep (about 100 clocks per run, not in those figures; 261 clocks total per product). Also 3 x 3 with a 4 bit multiplier and 4 x 4 with a 7 bit multiplier: 20 products each, all correct. Records: `tang/wfgrid_5x3/sim_wfgrid.txt`.

**Measured (yosys, nextpnr seed 1, Tang Nano 20K, 5 x 3, block-RAM version):** 8,690 LUT4 of 20,736 (41 %; under Alan's 80 % rule, and under the 15 x 665 = 9,975 sum because cell parts that cannot be reached are removed), 538 ALU, 2,707 flip-flops, 8 of 46 block RAMs, Fmax 67.6 MHz (two clock-domain lines: 67.61 and 93.52), routes and packs.

**Not verified:** nothing has run on a card. Not built: the destination-ID match (header bit reserved), more than one sink collector, per-cell status written back to the RAM, a placement search (the multiplier placement is the old fixed one, touching cells; paths through free cells are not exercised here), `wfab build general`.

### #1995 (14 Dec 2026): the general grid passes on the card; an 8-bit multiplier runs as a program from the RAM.

**Card, Alan's machine, 14:45:** `wfgrid5x3` (5 x 3 = 15 cells, block-RAM version, built here and on Alan's machine with the same figures: 8,690 LUT4 = 41 %, 67.6 MHz). `V` and `I` correct (general grid, 5 x 3, 15 cells; the build was made without `--date`, so "built none"). The host loaded the 8 bit multiplier into the RAM, then 307 products (7 corner cases, 300 random, every third with a stalling sink at varied rates): all correct. Header phase 123 clocks on every product, data phase 46 clocks on every product with the sink always ready: **the same figures as simulation and as `wfmult8`.** The same operands run 50 times in a row without reloading: all correct. RESULT PASS. Record in `tang/wfgrid_results_v1.txt`.

**What this shows:** the RAM, the header engine, the sweep and the per-cell decode drive the real cells on silicon as the hand-fixed multiplier top did, for the old placement (touching cells). It also shows a multiplier can be a program in memory with no multiplier-specific hardware in the card.

**Not shown:** paths through free cells (the placement is the old fixed one), a second program on the same card, programs other than the multiplier, more than one sink.

**Small fix recorded:** `run_wfgrid_v1.sh` stopped silently after "serial port:" (a `shift` with no argument ends a POSIX shell); fixed in the same session, no effect on results. Running list of CLI changes: `CLI_TODO_v1.md` (data watch and fail-over added at Alan's request).

### #1996 (14 Dec 2026): placement on the grid, a grid of plain wire cells, and the fail-over test in simulation.

**Built (all new files, v1 files untouched):** `tang/gen_grid_v2.py` (clone of v1 plus `--kinds`, a per-cell kind string: F full cell = core + source/sink, W plain wire cell, I source/sink only, C core only; and a simulation-only dead-cell mask, `-DSIM` and `+dead=HEX`, absent from card builds), `tang/wfgrid_prog_v2.py` (the multiplier placed on the grid by one of the 12 hex symmetries, a shift, and a spread factor), `tang/tb_wfgrid_cmd_v1.v` (generic serial testbench driven from a command file, with `g` = run and kill cells N clocks after the start), `tang/wfgrid_sim_v1.py` (compile once, run many programs), experiments `wfgrid_place_exp_v1.py`, `wfgrid_spread_exp_v1.py`, `wfgrid_failover_exp_v1.py`. All output in `tang/wfgrid_exp_results_v1.txt`.

**A, placements (6 x 4 grid, full cells):** all 16 allowed placements of the 8 bit multiplier (4 shifts x 4 orientations that fit) pass, with identical clocks (setup 123, data 46) on every one: the program does not depend on where it sits or how it is turned, on the real RTL. **B, dead cells:** with the touching placement, a dead cell with no role changes nothing (the paths never use it); a dead cell that hosts a role fails the run, as it must (status 8, timeout).

**C, spread placement on wire cells:** the same multiplier with its roles two cells apart, on a 9 x 5 grid whose 35 other cells are plain wire cells (kind W): 6 products at three sink-stall settings, all correct. The header waves find their way through the wire cells; setup 153 clocks, data 54 (touching: 123 and 46). This is a grid of wiring cells with full cells only where the program has roles.

**F, fail-over (Alan's test: route, stream part of the data, kill one cell in the path, set the route up again around it):** every one of the 35 wire cells killed at clock 200 (during the header phase) and 262 (during the data phase), then the program run again with the cell still dead. 10 of the 70 kills damaged the first run (6 different cells: 10, 19, 27, 28, 29, 37; status 12 or 13 = no done, data timeout, leftover state). **The second run came out right for 4 of the 10 (cells 10, 19, 29: ones with a detour; setup 155 to 161 clocks, data 55 to 58): the waves route round a dead cell by themselves, nobody has to name it. The other 6 (cells 27, 28, 37) fail at header 4, and the reason is geometry, not routing:** cell 36 is in the grid corner and hosts a core that needs three connections (two inputs, one output) and has exactly three neighbours (27, 28, 37); lose any one and the core cannot be connected. So a role that needs three connections must not sit where a dead neighbour leaves it fewer than three: the placement has to move it. 60 of the 70 kills left the first run correct (the cell was not in use).

**What this means for the fail-over design:** (1) detection and a re-run of the header phase is enough to get round a dead path cell when the role cells keep their connections; (2) otherwise the preloader must re-place; (3) a fail-over today is a whole re-run (reset, headers, data from bit 0), not a resume; (4) a dead cell is modelled as one that never answers; a cell that answers wrongly is not covered. The card has no way to kill a cell yet.

**Measured (yosys, nextpnr seed 1, Tang Nano 20K):** the 9 x 5 wire-cell grid (10 full + 35 wire cells, block-RAM version): 11,728 LUT4 (56 %), 458 ALU, 3,346 flip-flops, 8 block RAMs, Fmax 64.7 MHz, routes and packs. Built here only; not on a card.

**Not verified:** nothing from this entry has run on a card. Planned next: a build with a serial `K` command that kills a chosen cell at a chosen clock (test builds only), so the fail-over test can be run on the card, and a host that places the multiplier spread out.

### #1997 (14 Dec 2026): a card build that can kill a cell, for the fail-over test on silicon.

**Built:** `tang/gen_grid_v2.py --killable` (an option added to the #1996 generator; without it the output has no kill logic, checked by comparing against v1's output). Test builds only. Two serial commands: `K` + 8 byte cell mask + 2 byte delay arms a kill (the listed cells stop answering for good `delay` clocks after the next run starts; the cell outputs are masked, the same model as the simulation), `Z` revives every cell and disarms. Host `tang/wfgrid_host_v2.py` (v1 left as proven): `--scale 2 --sym S --shift DQ DR` places the multiplier through `wfgrid_prog_v2.PlacedMult`; `--failover [--times 200 262] [--cells ...]` runs the test of #1996 on the card (arm kill, run, run again with the cell dead, revive); `--selftest` passes (model without kills). Run script `tang/run_wfgrid_v2.sh`. Generated designs `tang/wfgrid_spread_9x5/` (plain, no kill) and `tang/wfgrid_spread_9x5_kill/` (killable), both with `kinds.txt`.

**Simulation, card's own serial commands:** through `K` / `G` / `G` / `Z` / `G` the same results as the testbench-side kill of #1996: cell 19 killed at clock 262: first run damaged (status 13), second run correct (setup 159, data 55), after `Z` correct (153, 54); cell 29: second run setup 161, data 58; cell 0 (not in use): all runs correct.

**Measured (yosys, nextpnr seed 1, Tang Nano 20K):** killable 9 x 5 (10 full + 35 wire cells, block-RAM version): 12,228 LUT4 (58 %), 464 ALU, 3,510 flip-flops, 8 block RAMs, Fmax 70.3 MHz, routes and packs. The kill hardware costs about 500 LUT4 over the plain build (11,728). Both under the 80 % rule.

**Not verified:** nothing from #1996 or #1997 has run on a card. The kill is a model (the cell stops answering); a real fault could do other things. The first card run of the spread grid is the products test, then the fail-over test.

### #1998 (14 Dec 2026): the fail-over test on the card: identical to the simulation, line for line.

**Card, Alan's machine, 19:17** (`wfgrid9x5kill`, the 9 x 5 grid of 10 full cells and 35 wire cells, killable build, built there with the same figures as here: 12,228 LUT4 = 58 %, 70.29 MHz; full output in `tang/wfgrid_card_results_v1.txt`). **Products:** the 8 bit multiplier spread two cells apart (`--scale 2`): 307 products (corner, random, stalling sink) all correct, setup 153 clocks, data 54: the same as simulation. **Fail-over:** each of the 35 wire cells killed at clock 200 (header phase) and 262 (data phase) after a run starts, then the same program run again with the cell dead, then every cell revived. 10 of the 70 kills damaged the first run (cells 10, 19, 27, 28, 29, 37); the second run was correct for 4 of those (10, 19, 29) and failed at header 4 for the other 6 (27, 28, 37, the neighbours of the corner core, as explained in #1996); all cells revived and the program ran again. **A line-by-line comparison of all 70 kill lines against the simulation of #1996 (including every setup and data clock count) found 0 differences.** So the dead-cell model, the route set up again round the cell and the corner-core limit are the same on silicon as in the RTL simulation.

**What it shows:** (1) a grid of mostly plain wire cells (177 LUT4 each) carries the multiplier, 45 cells at 58 %; (2) when a cell on a live path stops answering, running the header phase again finds a way round it by itself, nobody has to name the dead cell, as long as the role cells keep the connections they need; (3) detours cost a few clocks (setup up to 161, data up to 58, once 175 and 61).

**Open observation, not explained:** for several cells whose kill left the first run correct (31, 41, 39, 32, 30, 23, 25) the second run is longer than the reference (cell 31: setup 175, data 61 against 153, 54), so a dead cell that is not on the original path still changes the route found. It is the same in simulation, so it can be looked at there; likely the first-arriving wave changes, not yet checked. Not a failure; the results are correct.

**Not shown:** automatic detection and re-routing on the card (the host re-runs it today), a resume part way through the data, a cell that answers wrongly, other programs than the multiplier.

### #1999 (14 Dec 2026): the preloader's placement loop and the data watch, in simulation: 48 of 48 kills recovered on a 6 x 4 grid.

**Built (all new files, nothing proven edited):** (1) `tang/gen_grid_v3.py` = v2 plus `--watch N`, the **data watch**: in the data phase a counter counts the clocks in which the sink is ready and no bit arrived, any bit clears it, at N the run ends with status bit 4 (stalled) instead of waiting for the 4000 clock timeout; a sink that holds back on purpose (mode bit0) is not counted. Without `--watch` the output equals v2 (checked by diff apart from the header line). (2) `tang/wfgrid_sim_v2.py` (simulation driver for v3, results carry `stalled`). (3) `tang/wfgrid_preload_v1.py`: the **preloader loop**: candidate placements (`all_placements`, cheapest first by hex distance), run, on failure run the same placement again (the wave finds its way round a dead non-role cell by itself), then mark the role cells suspect (the pair of the header that failed to lock counts three times) and move to the next candidate; a cell that was in a run that worked is cleared. It does not know which cell died; it learns by elimination.

**Measured (simulation, 6 x 4 grid of general cells, 8 bit multiplier, results in `tang/wfgrid_preload_results_v1.txt`):** a good run needs about 15 ready clocks before its first bit reaches the sink (limit 14 trips, 16 does not); limit 40 gave no false trips on 7 products in each of the five sink modes (data clocks 46 to 75). A dead cell is flagged after 41 data clocks, not 4000. **Kill matrix:** every cell killed at two moments (header phase, data phase): 48 cases, 28 unharmed (cell not used), 20 recovered by moving the program (3 runs each), 0 lost, 0 wrong products. No case needed only the plain re-run, because on this grid every used cell is a role cell; the re-run-round-a-dead-cell case is the card result of #1998. Header failures are classified before stalls (a failed header lets the engine go on and the watch trips as well): cells 13 to 15 went from 5 runs to 3.

**Not explained / not shown:** the sink cell killed in the data phase ended by the 4000 clock timeout, not the watch (the kill model silences only a cell's outputs, so the dead sink may keep receiving bits; not checked). The watch sees progress only at the sink. Not built: watch and fail-over on the card, a per-cell activity flag to name the dead cell, a hardware loop (the loop is host side), the time of life for held paths (Alan 19:42: TOL = time of life or time out limit; shares the count rule with the watch; CLI_TODO items 10, 17, 18). Only simulation; nothing run on the card.

### #2000 (14 Dec 2026): card build of the preloader prepared (5 x 4 grid, data watch 40, kill command); the 6 x 4 grid did not route; host `wfgrid_host_v3.py --preload` written. Not yet run on the card.

**Sizes (Tang, nextpnr, here):** 6 x 4 all full cells with watch and kill hardware: 15,133 LUT4 = 72 %, **routing failed** (seed 1); too big to trust. 5 x 4 with cells 0 and 19 as plain wire cells (no placement uses them; kinds `WFFFFFFFFFFFFFFFFFFW`): 12,125 LUT4 = 58 %, 604 ALU, 3,342 DFF, 8 block RAM; seed 1 routing failed on one control net (`eng_dst[7]`, a placement-luck failure, not size), **seed 2 routes: 72.1 MHz** (seed 3 also routes, 73.7 MHz). Build: `sh build_wfgrid_v1.sh wfgrid_5x4_watch 2` (regenerate with `gen_grid_v3.py --out wfgrid_5x4_watch --w 5 --h 4 --watch 40 --killable --kinds WFFFFFFFFFFFFFFFFFFW --name wfgrid5x4kw --date 20261214`; the generated top is in the tree). A routing failure on one seed is not a design fault; try another seed.

**Simulation of the same design (5 x 4, 8 placements):** the kill matrix of #1999 again, every cell at clock 170 and 245: 40 cases, 21 unharmed, 19 moved, 0 lost, 0 wrong; the sink killed in the data phase again ends by the 4000 timeout, not the watch (so it is the dead sink, not the grid size). Results appended to `tang/wfgrid_preload_results_v1.txt`.

**Host:** `tang/wfgrid_host_v3.py` (v2 left as proven; the Q status byte now also gives `stalled`, bit 4) and `tang/run_wfgrid_v3.sh DIR [PORT] [options]`: without options the products test (every third product with a stalling sink: the watch must not flag it); `--preload [--times 170 245] [--cells ...]` runs the same preloader loop as the simulation, with K arming the kill and Z reviving. `--selftest` passes (software model; no kill, so only the framing and the first placement are checked). The card path of `--preload` has not been run against any hardware or serial model.

**Alan, 20:20 (design note, in CLI_TODO 13a):** if the ID travels with the data header it does not matter which sink the data reaches, any sink can take it by ID, so finding a route should be easier; in plugboard mode the ID names one sink and that is what constrains the route. A reading of mine, not tested; needs the destination-ID match (script bit 21), not built.

### #2001 (14 Dec 2026): the preloader and the data watch on the card: products pass, and all 40 kills recover, as in the simulation.

**Card, Alan's machine, 21:48** (`wfgrid5x4kw`, built there at seed 2: 12,125 LUT4 = 58 %, 604 ALU, 3,342 DFF, 8 block RAM, 72.13 MHz; full output in `tang/wfgrid_card_results_v2.txt`). **Products** (`run_wfgrid_v3.sh wfgrid_5x4_watch`): 307 products (corner cases, random, every third with a stalling sink) all correct, setup 123, data 46: no false alarm from the data watch in any stall mode. **Preloader** (`--preload`, every cell killed at clock 170 and 245, then run, run again, move): 40 cases, 21 unharmed (cell not in use), 19 recovered by moving the program, 0 lost; the grid revived and the first placement ran again. Flagged stalls end after 41 data clocks (not 4000) when the kill falls in the header phase; one case, the sink cell killed in the data phase, still ends by the 4000 clock timeout (the same as in simulation).

**Comparison with the simulation (5 x 4, #2000) line by line:** all 40 lines give the same outcome, the same runs, the same class per run and the same setup clocks; **8 lines differ by 2 clocks in the data clock of a stalled run** (kill at 245 on cells 5, 6, 7, 8, 10, 11, 12, 13: card 84, 82, 76, 74, 84, 80, 76, 78 against simulation 82, 80, 74, 72, 82, 78, 74, 76). The kill moment is counted from a different point (card: clocks since the run started inside the card; simulation: clocks after the mode byte was sent); I think that offset is the cause but have not checked it. Nothing else differs.

**What it shows:** the data watch, the stall flag, the kill command and the preloader loop run on silicon as designed; a failed route is found within a few runs by moving the program, with no host knowledge of which cell died. **Not shown:** recovery inside the card itself (the loop is on the host, a hardware loop is open), a cell that answers wrongly, a resume part way through the data, other programs than the multiplier.

### #2002 (14 Dec 2026): the plugboard switch idea in the Python model: how many random pin-to-pin routes hold at once.

**Experiment (MODEL ONLY, nothing in RTL, nothing on the card):** `s-core/wirefab/plugboard_exp_v1.py` on the fabric model `wirefab_v8` (loader pattern of `flow_exp_v1.py`: one header at a time, one try, paths held): the edge cells of a W x W grid are pins; random pairs of pins become a source and a sink, set up one after another, every route held (a standing patch lead). Measured: how many connections are set up before the first refusal, the setup clocks and the path length. 40 seeds per line; results in `plugboard_results_v1.txt`. A sink accepts a wave on any face (the model's default; the RTL cell has not been checked for this). `layers 2` (a cell holds two paths on disjoint faces) stands for the two banks of the card cell; that equivalence is an assumption, not checked.

| grid | pins | layers 1 | layers 2 |
|---|---|---|---|
| 8 x 8 | every edge cell (14 possible connections) | 2.8 | 7.8 |
| 12 x 12 | every edge cell (22 possible) | 2.7 | 11.7 |
| 16 x 16 | every edge cell (30 possible) | 2.9 | 13.1 |
| 8 x 8 | every second edge cell (7 possible) | 2.6 | 5.7 |
| 12 x 12 | every second edge cell (11 possible) | 2.4 | 8.3 |
| 16 x 16 | every second edge cell (15 possible) | 3.0 | 10.5 |

(mean connections set up before the first refusal.) Setup is 15 to 37 clocks per connection, path 4 to 11 cells; both grow with the grid, not with the number of held routes. **Reading:** with one path layer a plugboard of random connections jams after about three whatever the grid size (the first refusal ends the count; a retry or a different order was not tried); with two layers it holds 8 to 13, which is 40 to 70 % of the possible connections, and more of them when pins are on every second edge cell. A held path can run through a cell that is later wanted as a pin: that pin is lost (the experiment skips it and counts it).

**Not done:** retry or re-order after a refusal (the preloader loop of #1999 would do this), a multi-sink collector and several held paths in the real grid top (the RTL has one sink collector), in-band addressing (CLI_TODO 13, 13a), time of life for held paths (18), checking the model's two layers against the RTL cell. A drawing of one run (12 x 12, two layers, seed 1003, pins on every second edge cell, 8 of 11 connections held, then no free pins left) was shown to Alan.

### #2003 (14 Dec 2026): the plugboard as Alan specified it, with a usage monitor, in the Python model: with reserved pins and two path layers every full 8-in 8-out permutation holds.

**Alan's spec (21:55):** the same number of inputs and outputs, on opposite sides; first test input 1 to each output on its own, then every input; then several at once; then addressing (input 1 now needs output 3), with a usage monitor so a request for an occupied output is refused and retried when it is free. **Built (MODEL ONLY, `s-core/wirefab/plugboard_exp_v2.py`, results `plugboard_results_v2.txt`):** 8 inputs on the top row and 8 outputs on the bottom row of a 16 x 10 grid (wirefab_v8; two path layers assumed = the card cell's two banks; a sink accepts any face; one try per request).
- **Test A (each in to each out, empty grid):** all 64 routes exist; setup 27 to 71 clocks (mean 37), path 8 to 23 cells; the straight-across routes are the shortest.
- **Test B (m connections at once, random, held, 40 seeds each):** with the pins as ordinary cells a held path often runs through a pin cell that a later connection needs, and that connection is refused (a full permutation of 8 holds 5.3 on average; every refusal was a pin cell in use, none a blocked path). With every pin reserved as a standing source or sink cell (so no path can run through it) **all of m = 2 to 8, including the full 8 to 8 permutation, were held in all 40 seeds.** With one path layer and reserved pins only 2.9 of 8 hold (205 refusals by blocked paths): the second layer decides this result.
- **Test C (addressing with the usage monitor, 10 seeds x 300 ticks):** requests of the form "input i now needs output j"; an input that is already connected is re-addressed (old route released first). The monitor holds one busy flag per output and refuses a request whose output is occupied without trying the fabric; refused requests wait in a queue and are retried in order at every release. Reserved pins: of 2,099 requests 1,196 served at once, 571 after waiting (mean wait 1.75 ticks, max 22), 7 still waiting at the end; fabric refusals 0; at most 6 connections held at once. Pins not reserved: 977 at once, 684 after waiting (mean 2.5, max 30), 21 waiting, and 1,258 refusals because a pin cell was in use. One layer, reserved: 392 at once, mean wait 10 ticks, 8,487 fabric refusals.

**Reading:** the usage monitor is simple (a busy flag per output and per input, a queue) and does what Alan described; in this model the thing that decides whether a plugboard works is that pins are reserved and that the cell holds two paths. **Not checked:** that the real cell's two banks behave as the model's two layers (the whole result depends on it); the RTL has one sink collector, so none of this exists in hardware; a source node reused for many requests is a model convenience; ticks are model time, not clocks (setup clocks are as measured: 27 to 71). The header ID in test C is only the output number given in the request; destination-ID match in the header (CLI_TODO 13, 13a) is not built.

### #2004 (14 Dec 2026): the two-paths-per-cell assumption checked on the real cell (RTL simulation): it holds; a wire cell carries two paths, and the grid routes crossing paths through it.

**Why:** the plugboard model (#2002, #2003) assumed a cell can hold two through paths (model "layers 2"); every plugboard result depended on it. **The cell, by reading `rtl/wf_mut2_v7.v`:** a wire cell has two pass units (`PA` on bank A, `PB` on bank B) that each lock one through path (`usedp_a`, `usedp_b`), joined by a vertical link (VIA); a node (core, source, sink) sits beside them and uses faces its through paths do not.
**Test (new `tang/wfgrid_plug_v1.py`, `tb`-option added to `wfgrid_sim_v2.py`; a probe testbench is generated; header phase of the real grid top, 8 x 6 grid; results `tang/wfgrid_plug_results_v1.txt`):**
- **Star:** three headers whose shortest routes all pass through one plain wire cell (centre 28; neighbours 29 to 27, 21 to 35, 20 to 36). One path: locks. Two: both lock, and the probe shows cell 28 holding a path on **both banks**. Three, in either order: all three lock (the third goes round); only cell 28 held two paths. So the grid's wave routing does use the second bank to cross.
- **Each input to each output alone (4 in on the top row, 4 out on the bottom row):** 16 of 16 lock, header phase 19 to 33 clocks.
- **Several at once (random, one try each, 20 seeds per m):** m = 2: 2.00 of 2; m = 3: 3.00 of 3; **m = 4 (a full permutation): 4.00 of 4, all 20 seeds**; in 8, 6 and 13 of the 20 runs a cell held paths on both banks. The model with reserved pins gives 4.00 of 4 as well; the model with pins as ordinary cells (3.00 of 4) is more pessimistic than the real cell: a pin cell in the RTL can carry a through path and still act as a source or sink on its free faces, so pins need no reserving.

**Not shown:** only n = 4 (the generator allows 64 cells; the model's 8 to 8 case needs 160); one try per header, order not varied beyond random; header phase only (data through crossing paths was proven earlier by the multiplier runs, not by this test); a pin cell whose faces are all taken by through paths could still refuse a node (did not occur in these runs); several sinks collected in the data phase (one collector); no card run.

### #2005 (14 Dec 2026): a wire cell with several lock slots (the "3 lock cell"): built and checked in RTL simulation, with sizes.

**Why (Alan, 14 Dec):** a cell holds two through paths today (one per bank); a six-face unit could hold more, e.g. in on 1 out on 2, in on 3 out on 4. Try a 3-lock cell and get sizes, keeping the wire cells as small as possible.
**What was built (new files; v7 cell and everything proven left unchanged):**
- `rtl/wf_cell_v6.v` (3-bit port numbers) and `rtl/wf_cell_v7.v` (one-hot, fewer LUT4, more FF): the pass unit with NL lock slots on the SAME seven ports. One mark per header as before; the backtrace takes the lowest free slot (in = the port the wave came in on, out = the port the backtrace came in on); a slot has its own one-bit stage and skid register and frees itself when its tail leaves; waves are taken and sent only on ports no slot holds, and only while a slot is free. Every port still carries one path, so a unit holds at most 3 paths on its six faces (six with the vertical link), and no new links are needed between cells.
- `rtl/wf_mut2_v8.v` (uses cell v6) and `rtl/wf_mut2_v9.v` (cell v7): wf_mut2_v7 with parameters NLA, NLB = slots in the bank A and bank B unit (VIA=0 not supported). `tang/gen_grid_v4.py` (`--locks A,B --cellv 8|9`), `tang/wfgrid_sim_v3.py`, `tang/wfgrid_plug_v2.py` (probe counts paths per cell, per-sink data collectors), `tang/wfgrid_mult_v3check.py`, `rtl/cell_sizes_v3.sh`; results `tang/wfgrid_locks_results_v1.txt`, `rtl/rtl_sizes_locks_v1.txt`.
**Results (simulation of the grid top; details in the results file):**
- **1+1 locks = the card cell** in 46 of 46 scenarios (locked, header clocks, failed header, status), for v8 and v9.
- **Star, three headers through one plain wire cell:** 1+1 holds 2 (third goes round, 35 clocks); **2+1 holds 3 (33 clocks)**; 2+2 and 3+3 the same. With data (each source its own 8-bit word, three header orders) all three sinks got the right 8 bits in every layout.
- **Tight 8 to 8 on 16 x 2 (32 cells), locked of 8:** 1+1 6.70, **2+1 7.30**, 2+2 7.70, 3+3 7.70 (m = 6 and 7 in the file). On 4 to 4 even 8 x 2 gives full permutations at 1+1, so no difference there. The 8-bit multiplier is correct in all layouts (15 of 15) but never shares a cell, so it shows nothing here.
- **Sizes (yosys LUT4 / FF before place and route), wire-only cell:** card cell 177 / 38; v9 1+1 202 / 62; **2+1 271 / 90**; 2+2 332 / 118; 3+3 486 / 160; 4+4 615 / 202 (v8 first version: 228, 305, 388, 539, 727). The full cell: 665 at the card, 664 (1+1), 738 (2+1), 806 (2+2), 930 (3+3). Each extra slot costs about 61 to 69 LUT4 in a wire cell, about the same as a whole extra pass unit (62 LUT4 measured for wf_cell_v3 in #1953, a bank not built), and 1+1 in v9 is 25 LUT4 more than the card cell.
**Reading:** a second lock slot in one bank (2+1) is the useful step (three paths through a cell, the model's tight-grid gain) and costs 69 LUT4 per wire cell; beyond 2+2 nothing more was gained in these tests. Whether the gain is worth the size is Alan's call. **Not shown:** place and route and clock speed, a card build, kill/watch with several slots, several sinks read by the grid's own collector, grids over 64 cells.

### #2006 (14 Dec 2026): correction to #2005 (a wrong sentence, and what the 4+4 size means).

In #2005 the cell description says a unit "holds at most 3 paths on its six faces (six with the vertical link)". The parenthesis is wrong: a unit has SEVEN ports (six faces plus the vertical link), every path uses two ports, so **a unit can use at most 3 slots**; more slots could never all be filled. So 3+3 (six paths in a cell) is the most a cell can use, and the **4+4 size row (615 LUT4 wire cell, 727 in v8) is for slots that could never all hold a path**, kept only as a cost trend. The generator accepts up to 6 slots per bank; values above 3 serve no purpose. Nothing else in #2005 changes.

### #2007 (14 Dec 2026): the 5 x 4 grid with 2+1 lock slots built for the Tang Nano 20K: it routes, 66 % of the LUT4s.

**Why (Alan, 14 Dec, 23:11, out):** "try that and see where it gets to" - after #2005/#2006, build the 2+1 cell for the card. **Done here (not on the card yet):** `tang/build_wfgrid_v2.sh` (clone of v1 with wf_mut2_v9 + wf_cell_v7), design `tang/wfgrid_5x4_watch_L21` (generated by `gen_grid_v4.py --w 5 --h 4 --watch 40 --killable --kinds WFFFFFFFFFFFFFFFFFFW --locks 2,1 --cellv 9`, committed; same kinds, watch and kill hardware as the card design of #2001), built in the workspace with the yowasp nextpnr from pip (installed here for this; Alan's own nextpnr may differ), seeds 2 and 3.
**Result (`tang/wfgrid_locks_build_results_v1.txt`):** both seeds routed. **13,797 LUT4 of 20,736 = 66 %**, 1,212 ALU, 4,076 DFF, 8 BSRAM; **79.45 MHz (seed 2) and 80.13 MHz (seed 3)** against the 27 MHz clock. The card design with the old cell (1+1) was 12,125 LUT4 = 58 %, 3,342 DFF, 72.13 MHz (Alan's nextpnr), so 2+1 costs **+1,672 LUT4 (+14 %) and +734 DFF** for the 20-cell grid; 66 % is under the 80 % limit and near the level where routing got hard (about 70 %), but it routed at the first two seeds tried. **Not done:** loading on the card (the bitstream was built here; Alan's build or the file sent to him), the card runs of #2001 with this cell (selftest 307 products, `--preload`), a 6 x 4 grid (would be well over 70 %).

### #2008 (15 Dec 2026): the dead-cell matrix on the 2+1 cell in simulation: same as the 1+1 cell on the card.

**Why:** Alan asked (15 Dec 08:55) for the kill matrix with the 2+1 cell to compare with the card run of the 2+1 build (#2007). New `tang/wfgrid_preload_v2.py` (v1 left as is: `--locks A,B --cellv 9`, wfgrid_sim_v3). **Result (`tang/wfgrid_locks_kill_results_v1.txt`):** 5 x 4, 20 cells x kill at 170 and 245, watch 40: **21 unharmed, 19 moved, 0 lost, 0 wrong**, and line by line against the card output of the 1+1 cell (#2001) every outcome, run count and setup time is identical; the only differences are the 8 lines of the known 2-clock offset (stalled-run data clock, simulation lower). So with this matrix the second lock slot changes nothing; the matrix has no cell sharing paths in the recovered runs, which is expected (one program). **Not shown:** the card run of the 2+1 build (waiting for Alan), kills with several programs sharing cells.

### #2009 (15 Dec 2026): card run of the 2+1 build: selftest passes.

**Card, Alan's machine, 15 Dec 09:30** (`wfgrid5x4kwL21`, built there at seed 2; `tang/wfgrid_locks_card_results_v1.txt`): the build gives exactly the numbers of the workspace build (#2007): **13,797 LUT4 = 66 %, 1,212 ALU, 4,076 DFF, 8 BSRAM, 79.45 MHz**; the selftest: **307 products PASS, setup 123 clocks, data 46 clocks**, as with the 1+1 cell (#2001). **Not yet run on the card:** `--preload` (the dead-cell matrix; its simulation with the 2+1 cell is #2008 and matches the 1+1 card run line by line apart from the known 2-clock offset on 8 lines).

### #2010 (15 Dec 2026): pins in plain wire cells (source-only / sink-only cells): sizes and routing.

**Why (Alan, 15 Dec 09:10):** the builds use full cells (a compute core, source and sink) at the edges for the pins; the core is unused there. Move the sink into the path cell, on the 1+1 cell, and see whether it is worth it.
**Built (new, nothing proven changed):** `rtl/wf_mut2_v10.v` (the card cell wf_mut2_v7 with parameter IO split into SRC and SNK; SRC = SNK = 1 is v7), `tang/gen_grid_v5.py` (kinds S = wire + source, K = wire + sink, besides F W I C; cells wf_mut2_v10), `tang/wfgrid_sim_v4.py`, `tang/wfgrid_plug_v3.py`, `rtl/cell_sizes_v4.sh`; results `tang/wfgrid_pins_results_v1.txt`, `rtl/rtl_sizes_kinds_v1.txt`.
**Sizes (yosys LUT4 / FF before place and route, 1+1):** plain wire 177 / 38; **wire + sink (K) 333 / 50; wire + source (S) 346 / 55; wire + source + sink (I) 424 / 61;** core only 451 / 88; full cell 665 / 111. So a sink pin cell is half of a full cell; the sink and the source together cost less than the two alone (the shared node wiring), and the plain wire cell without any role stays 177.
**Routing and data (RTL simulation, 8 x 6 grid, 4 inputs top row and 4 outputs bottom row, rest plain wire):** with S / K pins and with I pins: 16 of 16 single routes lock (header phase 19 to 33 clocks), m = 2, 3, 4 at once 2.00, 3.00, 4.00 of m (10 seeds), and 3 connections at once with each source streaming its own 8-bit word delivered all three words correctly in 10 of 10 runs (both pin kinds). **16 x 2, 8 inputs and 8 outputs, S / K pins: m = 6, 7, 8: 5.70, 6.20, 6.70** - the same numbers as all-full-cell pins (#2005 file). So moving the pins to source-only / sink-only cells changes nothing in routing, only the size.
**What it means (sizes only, not built):** a 16 x 4 plugboard (64 cells, 8 sources, 8 sinks) would be about 8 x 346 + 8 x 333 + 48 x 177 = 13,900 LUT4 before place and route (67 % of the card), against about 19,100 (92 %) with full cells for the pins, which does not fit. **Not shown:** a build and place and route of such a grid, a card run, pins that are core inputs (these S / K cells have no core), 2+1 with pin kinds (v10 is 1+1 only).

### #2011 (15 Dec 2026): loopback routes on a pure routing grid (I and W cells only), and the vertical link between the two banks.

**Why (Alan, 15 Dec 09:44):** on a grid of only wire cells and source+sink wire cells (no cores) a route can leave a cell, travel on layer 1, pass to layer 2 and come back to the sink in the same cell. **Tested (RTL simulation, the card cell wf_mut2_v10, new `tang/wfgrid_loop_v1.py`, results `tang/wfgrid_loop_results_v1.txt`):**
- **Loopback works:** on a 5 x 4 grid with I cells at 0, 2, 4, 15, 17, 19 and plain wire cells elsewhere, a header from a cell to itself locks in 13 clocks and an 8-bit word streamed by the cell's source comes back to the same cell's sink correctly, at all six cells. Random connections among the six pins (loops included) lock in 20 of 20 runs for 2 and for 3 at once.
- **The vertical link is used when a bank is busy, not by choice:** the crossing is read from the lock registers (a pass unit locked with port 6). In the quiet runs (5 x 4, and 8 connections on an 8 x 3 grid of 24 I cells) there was no crossing, loops stay on one bank. In the crowded run (12 connections at once on 8 x 3, 24 I cells) a path passed through a vertical link in 5 of 20 runs, so a route does change from layer 1 to layer 2 inside a wire cell when layer 1 is held there; that run also shows how crowding refuses routes (all 12 lock in 6 of 20 runs).
**Not shown:** a loop whose return is forced onto the other bank on purpose (the header carries no layer choice; the wave takes the first arrival, bank A on a tie); the card.

### #2012 (15 Dec 2026): the 16 x 4 plugboard grid built for the card (source-only top row, sink-only bottom row, plain wire between); S and K kinds with lock slots added to the builder.

**Why (Alan, 15 Dec 10:08):** start with the plugboard grid built from the new kinds, then add the S and K kinds as options on the builder side for maximum flexibility; "the full with sink and source (I) may be a bit over the top".
**Plugboard grid (new files; proven files unchanged):** `tang/wfplug_16x4` (generated by `gen_grid_v5.py`: 64 cells, kinds S at cells 0, 2 .. 14, K at 49, 51 .. 63, W elsewhere, cell wf_mut2_v10 = the card cell, watch 40, not killable), `tang/build_wfgrid_v3.sh` (build script for v5 designs), `tang/wfgrid_plug_host_v1.py` (the card test and the same test on the RTL simulation), `tang/run_wfplug_v1.sh` (load and run). **Built here (not on the card yet; `tang/wfplug_16x4_build_results_v1.txt`): both seeds routed, 12,031 LUT4 of 20,736 = 58 %, 438 ALU, 3,529 DFF, 8 BSRAM, 100.50 MHz (seed 1) and 111.87 MHz (seed 2).** That is under the sum of the module sizes I gave in #2010 (13,900); the measured figure is the one to use.
**Test (host and simulation; each input k streams the word (k*37+11) & 255, 8 bits; the grid top reads only the LAST header's sink):** A, every input to every output alone (64 runs); B, m = 2 .. 8 random connections at once (distinct inputs to distinct outputs, one try each, 10 seeds each). **RTL simulation of this grid (the numbers to compare the card with, `tang/wfgrid_plug_results.txt`):** A: **64 of 64 lock and deliver the right word**, header phase 15 to 45 clocks, data phase 11 to 26 clocks; B: m = 2, 3, 4, 5, 6 all lock in 10 of 10 runs; m = 7: 9 of 10 (the others fail at header 6); **m = 8: 6 of 10** (the others fail at header 6); the last sink's word right in every run that locks. (One try per header, no retry, 1 lock slot per bank: the same refusals as the model's 1+1 numbers in #2005.)
**Builder (new files):** `rtl/wf_mut2_v11.v` (the multi-lock cell wf_mut2_v9 with the source and sink roles separate, SRC / SNK), `tang/gen_grid_v6.py` (every kind F W I C S K with `--locks A,B`, A and B from 1 to 3 since a unit has seven ports and a path uses two; `--locks 1,1` gives the card cell wf_mut2_v10 and the generated file is identical to gen_grid_v5's, checked by diff; anything else wf_mut2_v11), `tang/wfgrid_sim_v5.py` (simulation of v6 designs, `locks=(A,B)`), `--locks A,B` in the plug host. **Sizes of the multi-lock S / K / I pin cells (yosys LUT4 / FF before place and route, `rtl/rtl_sizes_kinds_v1.txt`):** 2+1: W 271 / 90, S 400 / 107, K 389 / 102, I 468 / 113; 2+2: W 332, S 457, K 455, I 544. A 16 x 4 plugboard at 2+1 would be about 19,300 by the module sums, about 16,700 if the measured-to-sum ratio of the 1+1 build (0.86) holds: at the 80 % limit, not built. **Check of the builder in simulation (8 x 3, 4 + 4 pins, S / K, 6 seeds per m):** 1+1 and 2+1 both give 16 of 16 single routes with the right word and m = 2, 3, 4 all lock with the right word (no difference at this size).
**Not shown:** the card run of the plugboard; a 2+1 plugboard build; retry after a refused header; reading every sink of a multi-connection run on the card (the top reads one).

### #2013 (15 Dec 2026): the plugboard grid on the card: identical to the simulation.

**Card, Alan's machine, 15 Dec 10:38** (`wfplug16x4`, the seed 2 bitstream built in the workspace and loaded on the card as `wfgrid.fs`; `tang/wfplug_card_results_v1.txt`): the grid with source-only cells on the top row, sink-only cells on the bottom row and plain wire cells between, on the card cell (1 lock per bank). **A: every input to every output alone: 64 of 64 lock and deliver the right word, header phase 15 to 45 clocks, data phase 11 to 26 clocks. B (10 seeds each): 2, 3, 4, 5, 6 at once all lock in 10 of 10 runs; 7: 9 of 10 (the other fails at header 6); 8: 6 of 10 (the other four fail at header 6); the last sink's word right in every run that locks.** All eight result lines are **identical to the RTL simulation of the same grid (#2012)** (checked with diff), including the header number at which the refused runs fail. So the new cell kinds work on the card, and the 8 to 8 refusals at 1 lock per bank are real hardware behaviour, as the model said. Only the last header's sink is read by the grid top. **Not shown:** the 2+1 plugboard (not built), retry after a refused header.

### #2014 (15 Dec 2026): the 2+1 plugboard: the full one does not fit; a mixed one (2+1 only in the 24 busiest cells) does, and closes most of the 7 and 8 at once gap.

**Why (Alan, 15 Dec 10:39):** build the 2+1 plugboard. **Full 2+1 (`gen_grid_v6.py --locks 2,1`, `build_wfgrid_v4.sh`): 18,740 LUT4 = 90 %, 2,454 ALU, 6,155 DFF; nextpnr could not place it (seeds 1 and 2).** My estimate of about 16,700 in #2012 was wrong (the 0.86 ratio of the 1+1 build did not hold); the measured cost is about +105 LUT4 per cell, not the +94 of the module sizes.
**Mixed grid (new `tang/gen_grid_v7.py --lockmap STR`: one character per cell, 1 = the card cell, 2 = 2+1, 3 = 2+2; without --lockmap its output is v6's, checked by diff; `tang/wfgrid_sim_v6.py`):** where to put the lock slots: `tang/wfplug_heat_v1.py` counts, for m = 6, 7, 8 at once (60 runs, 1 lock per bank), the runs in which each cell holds two paths when the data starts. The load is on the top row around the sources (cells 3 to 13, 20 to 42 runs of 60) and the odd cells of the next row (21 to 27), much less at the bottom; map in `tang/wfplug_mixed_results_v1.txt`. 2+1 at the 24 busiest cells (3-13, 21, 23, 25, 27, 29, 42, 52-56, 58, 59): grid `tang/wfplug_16x4_M24` (committed). **Built here (not on the card): both seeds routed, 14,502 LUT4 = 69 %, 1,206 ALU, 4,453 DFF, 8 BSRAM, 101.18 MHz (seed 1) and 97.63 MHz (seed 2).**
**RTL simulation, the host test of #2012 on the three grids:** 64 of 64 single routes right on all three; m = 2 to 6 at once all lock in 10 of 10 everywhere; **m = 7: 1+1 everywhere 9 of 10, mixed 10 of 10, full 2+1 10 of 10; m = 8: 1+1 6 of 10, mixed 8 of 10 (the other two fail at header 6 and 7), full 2+1 10 of 10.** So 24 cells with a second slot (+2,470 LUT4, 11 % of the card) close two of the four refused cases at m = 8 and the one at m = 7; the full 2+1 would close all but does not fit. **Not shown:** the card run of the mixed grid, other placements of the 24 cells (these come from one set of seeds and the same seeds are in the test, so the choice is tuned to the test: new seeds would be a fairer check), retry after a refused header.

### #2015 (15 Dec 2026): the mixed plugboard (2+1 in 24 cells) on the card: identical to the simulation.

**Card, Alan's machine, 15 Dec 14:10** (`wfplug16x4M24`, seed 1 built in the workspace, 14,502 LUT4 = 69 %; `tang/wfplug_mixed_card_results_v1.txt`): **A: 64 of 64 single routes right; B (10 seeds each): 2 to 6 at once all lock 10 of 10; 7 at once 10 of 10 (1+1 card: 9 of 10); 8 at once 8 of 10, the others fail at headers 6 and 7 (1+1 card: 6 of 10).** All eight result lines are identical to the RTL simulation of the same grid (#2014, diff). So the second lock slot, given only to the 24 busiest cells, does on the card what the simulation said. **Caveats stand:** the 24 cells were chosen on the same random seeds the test uses (not yet checked on fresh seeds), one try per header (no retry), the grid top reads only the last sink. Also: a plain git clash on `wfgrid_plug_results.txt` (Alan's card run appended to the file I had committed) was fixed by giving the host separate card and simulation files (`wfgrid_plug_results_card.txt`, `_sim.txt`; the old name stays as the committed simulation record).

### #2016 (15 Dec 2026): wfab v2: the word map, the cell kinds, the lock map and premade designs in the command line; `build general` works.

Alan: the builder knows the cell kinds, so add them to the command line with the "word map" (a string of letters, one per cell) and some premade options. **Built: `s-core/wirefab/wfab_cli_v2.py`** (v1 left as it is and imported for everything it already did), `wfab_help_v2.txt`, `WFAB_MANUAL_v2.md` (section 14). New commands: `presets`; `map NAME | map kinds=LETTERS w= h= [lockmap= | locks=A,B]` (draws the word map as a hex grid, counts the kinds, sizes it against the card); `plan general NAME | kinds=...`; **`build general NAME | kinds=... w= h= [lockmap=] [watch=] [killable] [seed=] [name=]`** (calls `tang/gen_grid_v7.py` and `tang/build_wfgrid_v4.sh`, writes the build record with kinds, lock map, usage and software commit; refuses over 80 % of the card without `force`); `design` and `test` know general builds; **`test NAME sim`** runs the plugboard test on the RTL simulation without a card. Kinds W S K I C F (sizes as measured in #2010), lock map digits 1/2/3, at most 64 cells. Presets: `mult5x4`, `mult5x4-2+1`, `plug16x4`, `plug16x4-mixed`, and `plugboard pins=N h=H`.
**Checked:** `selftest` passes (the v1 checks plus: plugboard word, sizes by the sum 12,324 / 13,928 / 19,320, four refusals for bad input, and **the presets `plug16x4` and `plug16x4-mixed` generate board_top files byte-identical to the committed `wfplug_16x4` and `wfplug_16x4_M24`**). A real build through the command line (`build general plugboard pins=2 h=3`, 12 cells, 77 s): 3,028 LUT4 against 2,774 by the sum (9 % over), 131.5 MHz; `test ... sim` 4 of 4 routes, 2 at once 10 of 10. **Not done / not checked:** `test` on the card for a general build has not been run (the plugboard test is the one measured in #2013 and #2015; the multiplier test passes `--preload` through but was not run from the command line); `id` for a general build was not tried (its reply type differs, CLI_TODO 3); no generated-testbench simulation step (CLI_TODO 4); the sizes are sums of cell sizes (off by up to about 15 %, not a fixed ratio). CLI_TODO items 1, 2, 5 done, 3 and 4 open.

### #2017 (15 Dec 2026): first general build made on Alan's machine through wfab v2: `build general plug16x4 seed=2`.

**Alan's machine, 15 Dec 15:20 (not the workspace):** 16 x 4 plugboard, 64 cells, design name `wfplug16x4`: **12,007 LUT4 of 20,736 = 57 %, Fmax 109.9 MHz (nextpnr static, PASS), the sum of cell sizes said 13,928 (16 % over).** The workspace build of the same design and seed (#2012) was 12,031 LUT4, 111.9 MHz; the 24-LUT4 difference is the toolchain version or the folder, not looked into. So the command line builds on the OptiPlex as it did here. **Not yet run:** `test plug16x4_20261215` on the card from the command line (the plugboard test itself was run by hand in #2013).

### #2018 (15 Dec 2026): the 16 x 4 plugboard built and tested on the card entirely through wfab v2: identical to #2013.

**Card, Alan's machine, 15 Dec 15:22** (`python3 wfab_cli_v2.py test plug16x4_20261215`, the build of #2017: 12,007 LUT4 = 57 %, 109.9 MHz, seed 2). The card answered the id as "wfplug16x4, built 2026-12-15, general grid, 16 x 4 = 64 cells". **A: 64 of 64 single routes right (header 15 to 45 clocks, data 11 to 26); B (10 seeds): 2 to 6 at once all lock 10 of 10; 7 at once 9 of 10 (failure at header 6); 8 at once 6 of 10 (four failures at header 6)** - the same lines as the card run of #2013 and the simulation of #2012. The tool recorded PASS (PASS means the 64 single routes; the several-at-once lines are results, not pass conditions). **Earlier the same session** the first `test` printed "the card does not answer 'I'" and the tool recorded FAIL: the serial port was not ready after the load (the heartbeat LED was flashing, the design was running). Fixed in `wfab_cli_v2.py` (wait 6 s, retry once after 8 s, a no-answer is an error and is not recorded); the first FAIL stays in that build's record. So `build general`, `load`, `test` and the id on the card are now shown for a general build from the command line; `id` as a separate command and a generated-testbench simulation step are still untried.

### #2019 (15 Dec 2026): `id` on a general build works from the command line.

**Card, Alan's machine, 15 Dec 15:24:** `python3 wfab_cli_v2.py id` answered "wfplug16x4  built 2026-12-15  type 2  16 bits  64 cells" and matched build `plug16x4_20261215` in the store (name and date lookup). **Wording flaw, not fixed:** for a general grid (type 2) the id's "bits" field holds the grid width (16), so "16 bits" is misleading; it is not a multiplier width. This closes the `id` part left open in #2018; the generated-testbench simulation step (CLI_TODO 4) is still not done.

### #2020 (15 Dec 2026): wfab v2: the id label, the simulation step in `build general`, and the RAM test builds (CLI_TODO 3, 4, 6 closed).

Alan: clear the small parts. **(1) `id`:** for a general grid the command line now prints "general grid 16 wide x 4 high = 64 cells" instead of "16 bits" (the id's second field is the width for type 2); checked in `selftest` with a faked card line, not on the card. **(2) `build general ... sim`:** new `tang/wfgrid_smoke_v1.py`, an RTL simulation of the same grid (wfgrid_sim_v6, generator gen_grid_v7) for ANY word map: single routes from every source cell (S, I, F; at most 8, spread) to its nearest and its farthest sink cell (K, I, F), each must lock and deliver the source word (the check of #2012); a failure stops the build before place and route; the output is `sim_smoke.txt` in the build folder and the record's `simulated` field. Measured here: 12-cell plugboard 4 routes in 4 s; 5 x 4 all-F grid 16 routes in 15 s; 16 x 4 mixed plugboard 16 routes in 116 s, all right. It is a smoke test of single routes, not the several-at-once test, and it needs iverilog (the generated-testbench idea of item 4 was not used: gen_grid_v7 writes no testbench; the Python simulation is the one that matched the card in #2013 and #2015). **(3) RAM test builds:** `build ram impl=0|1` runs `tang/build_wfram_v1.sh` and stores the bitstream, usage and a record (type `ram`); `test NAME` loads it and runs `wfram_host_v1.py`; `test NAME selftest` runs the host's own software model. Built here: block RAM, 3,564 LUT4 = 17 %, 88.3 MHz, in 90 s; host selftest PASS. **Not run:** the RAM test on the card from the command line (the card runs of #1991 were by hand; impl 0 and 1 are in `tang/wfram_results_v1.txt`); the `sim` step on Alan's machine. Same-session fix kept from #2018: a card no-answer is an error and is not recorded.
CLI_TODO items 3, 4 (as a smoke test) and 6 are done; open are 7 to 18 (the loader and the experiments).

### #2021 (15 Dec 2026): wfab v2: plans stored in the store next to the builds (CLI_TODO 9, decision 6 of LOADER_SCOPE_v2).

Software only, no card change. A **plan** = a program placed on one general-grid build: `plans save BUILD NAME mult bits=N [s= dq= dr= scale=]` (multiplier at a placement of `wfgrid_prog_v2.PlacedMult`) or `plans save BUILD NAME routes=SRC>SINK,...` (plugboard routes, words of `PlugProg`). It is checked against the build's word map before it is kept (core on F or C, source on S I F, sink on K I F, inside the grid; a wrong plan is refused with the reason) and written to `<store>/<build>/plans/NAME.plan.json`: build, design name, build date, grid, kinds, program kind and parameters, the fixed RAM words (script, config, sources), software commit, list of card runs. `plans`, `plans show NAME [--json]`, `plans check NAME [BUILD]` (does the plan fit another build). Tried on two fake builds (5 x 4 all-F, 16 x 4 plugboard): the 8-bit multiplier saves on the first; the same plan does not fit the plugboard (cell 16 kind W cannot host a core); three routes save on the plugboard, and are refused on the 5 x 4 grid and for a route from a W cell or into an S cell; a second save of a name needs `force`. `selftest` covers a save and a refusal. **Not done:** running a plan on the card (that is the loader, item 7); a multiplier plan holds only the fixed words, the per-run words for x and y come from the loader; the plan format is a JSON record, not the small text file that decision 5 of the loader scope proposed (that stays open).

### #2022 (15 Dec 2026): wfab v2 on Alan's machine: `id` of a general grid and the RAM test build.

**Alan's machine, 15 Dec 15:48:** `id` printed "wfplug16x4  built 2026-12-15  general grid 16 wide x 4 high = 64 cells" and matched build `plug16x4_20261215` (the new label works on the card). `build ram impl=1` built `wfram_i1_20261215`: **3,564 LUT4 = 17 %, 88.3 MHz, the same numbers as the workspace build (#2020)**. `test wfram_i1_20261215 selftest` (software model of the card's protocol, no card): all lines errors 0, PASS. (The model's V line says "impl 0": that is the model, not the build.) **Not yet run:** the RAM test on the card (`test wfram_i1_20261215`); Alan's first try typed `<date>` literally, which the shell rejected. The `sim` step has not been run on Alan's machine.

### #2023 (15 Dec 2026): the RAM card test (block RAM) run on the card from the command line: PASS.

**Card, Alan's machine, 15 Dec 15:49** (`python3 wfab_cli_v2.py test wfram_i1_20261215`, build of #2022: 3,564 LUT4 = 17 %, 88.3 MHz): the card answered V as impl 1 (block RAM), 256 words x 32 bits; host words at the bank edges PASS; the six on-card patterns (hash, inverted hash, walking one, all zero, all one, walking zero) errors 0, 515 clocks each; **random mix 1,749,272 operations, errors 0, 2,000,004 clocks (0.08 s at 27 MHz); RESULT PASS, recorded in the build record.** The wfab command line now has a card-checked path for the RAM test too. The `sim` step of `build general` has still not been run on Alan's machine.

Next entry: #2024.
