# points.md — ACTIVE part (currently entries #1797 onward)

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

## #1797 (4 Dec 2026) -- THE LEDGER IS SEALED THROUGH #1796 (part 16), AND THIS FILE STARTS FRESH

*Why:* the status test failed on size after #1796: `points_active.md` was 450.4 KB (461,184 bytes), over the 450 KB limit of `tests/test_status_files_v1.py` (its own note had said "time to seal" since #1792). I had committed and pushed #1796 before reading the test result, as I did with #1415 (#1416 says so): my mistake, noted. Alan had not yet been asked; he is mid-session and the procedure is fixed in `current/START.md` (seal at the limit), so I sealed.
*The seal.* `points_active.md` (#1583-#1796) is now `points/points_16_1583-1796.md`; this file starts fresh at #1797. Proof it is lossless: everything after the part's header is byte-for-byte the body of the old active file (the body, from the `## #1583` heading to the end, is 460238 bytes, sha256 `c5aad045137a8b04a0f3aadef40d07d03a107dc0be6280d9e21de52c5de1ef9c`; the old whole file was 461184 bytes, sha256 `ddecec3631f4938139cc0ba149668d5d4c0bfe2560d6f9ff375869993f4aff4c`; the sealed file is that body under a header in the same words as part 15 with the range in it). Nothing was renumbered or corrected. Note: some entries in the sealed part are written `### #NNNN` (three hashes) and not `##`, as they stand.
*Pointers updated:* `points/INDEX.md` (a row for part 16, the open file's row, the "of N" note), root `points.md`, `current/START.md`, `CLAUDE.md`, `current/latest.md`.

Next entry: #1798.
