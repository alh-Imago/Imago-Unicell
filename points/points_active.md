# points.md — ACTIVE part (currently entries #2153 onward)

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

## #2153 (20 Dec 2026) -- THE LEDGER IS SEALED THROUGH #2152 (part 18), AND THIS FILE STARTS FRESH

Alan (23:56): "seal the log and start fresh". `points_active.md` was 365 KB (the status test notes "time to seal" above 350 KB; its limit is 450 KB). It is now `points/points_18_1974-2152.md` (entries #1974-#2152, none edited; only the file's own header block was changed to the sealed-part form, as for part 17); the open file restarts at #2153. Also changed: the rows in `points/INDEX.md` (part 18 and the open file), the reading list in `CLAUDE.md` and `current/START.md` (the newest sealed part is now part 18), and the header line of `current/latest.md`. The status test passes after the change (run before the commit). Next work, Alan's choice: the autonomous return by ID (the scout wave finds the sink; header port 6) instead of a fixed sink cell.

## #2154 (21 Dec): the autonomous return BY ID (scout wave, header port 6) simulated with the real S-Core: N = 3 PASS; card script prepared, same bitstream, NOT yet run on the card

Alan (23:56): move on to the ID scout. Nothing new in the hardware was needed: the autonomous return of #2151 runs whatever header is stored in the wirefab RAM, and the sink ID table (`--idcell`, RAM 0x40 + cell) and port 6 already exist in the grid. Only the host's writes differ: the answer sink 127 gets ID 9 (RAM 0xBF = (0x100 | 9) << 16) and the return header is `ent(16, 6, 9, 1)` (port 6: the scout wave looks for the sink with that ID) instead of `ent(16, 2, 127, 1)` (port 2: the sink cell by number).

Simulation (`tang/wfused_auto_sim_v2.py`, same grid gen_grid_v42 --auto, same test bench, real S-Core, 3 words): record armed 0, done 1, bad 0, run status 3, play count 2, word 0 2468acf1, and the other two words (1eb71e3f, a1ce9571) equal 2x+1: PASS. So the destination of the autonomous return is now a table entry (the ID) that the host can rewrite at any time; no cell number is tied to the hardware.

Prepared: `tang/wffused_card_v5.py` (v4 left as it ran, #2152) with `--id`. It uses the bitstream already built (wfautof); no Vivado run needed.

Not shown: the card with the ID return; more than one sink answering to the same ID or an ID that no sink has (the scout finds nothing: what the record then says is not tested); the ID return for N = 8 and 32 in simulation (the path after the first word is the same stream play as in #2151, but I have not run it); jobs in sequence.

## #2155 (21 Dec): the autonomous return BY ID on the card PASSES: 4 words and 32 words (3 rounds), same bitstream (wfautof), sink ID 9

Alan (00:04), `wffused_card_v5.py --id` on the already loaded wfautof bitstream (no reload, no new build): the answer sink 127 given ID 9 (RAM 0xBF), the return header `ent(16, 6, 9, 1)` (port 6, the scout wave finds the sink by its ID). --n 4: PASS, 4 words equal 2x+1 (2468acf1 266aaef3 286cb0f5 2a6eb2f7), play count 3, status 0. --n 32 --rounds 3 (x 0x12345678 then +0x20): PASS, every round done, run status 3, play count 31, play status 0, all 32 words equal 2x+1; job state 3, no trap in every round. Same as the return by cell number of #2152 in every figure the script prints (the grid's return was complete by the host's look 0.01 to 0.02 s after its 0.3 s wait; not measured finer).

So the return destination is now a table entry (a sink ID) that the host writes into the wirefab RAM; the S-Core output is tied to one fixed source cell (16) and no destination cell number is built into the hardware or the host script for this path.

Not shown: an ID that no sink answers to (what the record says then), two sinks with the same ID, the ID chosen differently per job in one session, jobs in sequence, long runs.

Next entry: #2156.
