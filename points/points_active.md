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
