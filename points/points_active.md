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
