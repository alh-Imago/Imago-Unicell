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

## #2156 (21 Dec): JOB SEQUENCING, first step: a chain of TWO jobs through the fabric simulated with the real S-Core, N = 3 words PASS (answer 2*(2x+1)+1 = 4x+3); the host still writes the second return header and arms it; card build NOT made

Alan (00:05): "yes if you can" (start on job sequencing). Design used: the autonomous return of job 1 is sent from the S-Core's output cell (16) into the DATA IN sink (cell 113), so the result of job 1 is the input of job 2 with no host between; the return of job 2 goes to the answer sink (127). Same S-Core script is run twice (vscale), so the chain computes x -> 2x+1 -> 4x+3.

What had to change (all found by the simulation, none by reasoning alone):
1. Adapter `rtl/wf_sc_adapter_v3.v` (v2 left as it ran on the card): `in_ready` no longer waits for `res_ready` (v2 refused input until the previous result had been sent out, which would deadlock the loop; the result is in the adapter's own buffer and the input goes to far RAM, so they share no data). Top `sc_top_k7_fused_v4.v` from `fpga/make_fused_top_v3.py`; bench `tang/tb_wfused_v4.v` (also prints event lines EV for the adapter and the tails).
2. Grid `tang/gen_grid_v43.py` (v42 left as it ran on the card): the autonomous return is a PLAIN HOLD run (mode_keep 0), because with KEEP the return into the DATA IN sink failed (run status 0: the sink was still held by the input run's route from source 0; first chain run, log: record 1 status 0, record 2 delivered job 1's old result again). With a plain run the cells are reset first. BUT then the played frames after the run did not go out (the second word never reached the adapter although the grid reported the play done): the resend needs KEEP, which the serial P command sets and my autonomous path did not; v43 sets mode_keep to 1 again before the frames are played. (A wrong first guess of mine, a 40-clock wait before the frames, did nothing and was removed.)

Simulation trace (N = 2, STOP1): job 1 bs_start 4643, result ready 13007, return run delivers word 0 at 13590, frame 1 at 13657, job 2 bs_start 13664, result ready 22031 (8,367 clocks after its start, the same as job 1). Full chain N = 3 (`tang/wfused_chain_sim_v1.py`): record 1 (the loop-back return) done, bad 0, run status 3, count 2; after the host's second header and `a 3`: record 2 done, run status 3, word 0 48d159e3, words 48d159e3 3d6e3c7f 439d2ae3 = the wanted 2*(2x+1)+1 for every word. PASS.

Plain notes. The grid does not yet step through jobs by itself: after the first return the HOST rewrote word 0 of the wirefab RAM (header to the answer sink) and armed again; the S-Core script is the same one run twice, not two different jobs; only N = 3 (and N = 2 up to the first return) was run. The v43 grid also changes the autonomous return of #2151 (plain run instead of KEEP); it passed the chain sim, it has not been run on the card and the #2152 card results belong to v42. No Vivado run.

Alan's suggestions (00:28), recorded, not built: (a) the S-Core return should come back to a separate point, not the sink the input uses: here the loop-back reuses the single DATA IN sink (the contention found above); a second input port on the adapter would remove it. (b) interleave the source and sink points along the edges to make the routing easier: the cell roles are a generator option (`--kinds`), so it is a cheap experiment (compare route lengths and run times), not a hardware change.

Not shown: the card; automatic stepping (a header table in the RAM that the grid walks through, one entry per return, a repeat count); two different jobs; N = 8 and 32 through the loop; what happens if the loop's sink is busy.

## #2157 (21 Dec): JOB SEQUENCING by a RETURN TABLE: the grid does K jobs in a row after ONE arm; simulated with the real S-Core, K = 2 (3 words) and K = 3 (2 words) PASS; card build and script prepared, NOT yet built or run on the card

Alan (01:02): "start on that" (the grid stepping through the jobs by itself), and the plan after it: add a few compute cores into the build and run streams independently through both the internal cores and the S-Core, to show the fabric routes to an external system and computes with its own cells (written down here as the next stage; nothing built for it).

Built: `tang/gen_grid_v44.py` (v43 left as it ran in the simulation): new serial command `b n k` (0x62; n = 1..32 result words, k = 1..8 returns): the grid does k autonomous returns in a row; before return j (j >= 1) it reads the header word from wirefab RAM 0x38 + j and writes it to RAM word 0 (the host wrote return 0's header at word 0 as before), re-arms, and the next return starts when the adapter has the next result. The record `A` keeps its layout; its flags byte now holds the number of the last return done in the low 3 bits, and `done` means all k are done. `a n` (one return) is unchanged. Table RAM 0x38..0x3F is below the sink table (0x40) and above the script (one entry used).

Simulation (real S-Core, adapter v3, tb_wfused_v5.v with command `b`, `tang/wfused_chain_sim_v2.py N K`; the host writes the input words, ALL return headers and the arm, then waits and reads; the return j < K-1 loops into the DATA IN sink 113, the last goes to the answer sink 127): N = 3, K = 2: record done 1, bad 0, last return index 1, words 48d159e3 3d6e3c7f 439d2ae3 = (2x+1) applied twice, PASS. N = 2, K = 3: done, bad 0, last return index 2, words 91a2b3c7 7adc78ff = (2x+1) applied three times, PASS. With one arm and no host command between the input words and the final read.

Prepared for the card: `k7/wfk7_fused_top_v4.v`, `k7/run_vivado_wfk7_fused_v4.tcl`, `tang/wffused_card_v6.py` (`--jobs K`, `--n N`, `--rounds R`; checks the record (done, not bad, last return index K-1, run status 3, play count N-1) and every final word), grid folder `wfseqf_16x8_20261221_1` (made with the options of the simulation, byte-identical to the simulated grid). No Vivado run yet; no timing figure.

Plain notes. It is the same S-Core script (vscale) run K times, not different jobs; a chain of different jobs needs the adapter to start different scripts (it starts SCRIPT_A only). The loop-back shares the single DATA IN sink with the input (the contention found in #2156 is avoided by the plain-run return, not removed). The host's arm (`b`) can fire before or after the first result: the trigger is the level of res_ready. K = 8 is the table limit. Ordering hazards not tested: a host serial command while the grid is doing its returns (ignored, as in #2151).

Not shown: the card (this build); different jobs in a chain; N = 8 and 32 through K > 1; compute cores inside the fabric (next stage, Alan's plan above); the edge interleaving experiment.

## #2158 (21 Dec): JOB SEQUENCING on the card PASSES: K jobs in a row after ONE arm, K = 1, 2, 3 and 8 (the table limit), up to 32 words; build wfseqf 46,568 LUT, WNS +2.690, WHS +0.042

Build (Alan, overnight, results 07:25): `run_vivado_wfk7_fused_v4.tcl` on grid `wfseqf_16x8_20261221_1` (gen_grid_v44 --auto, adapter v3, sc_top_k7_fused_v4): LUT as Logic 46,568 (15.60 %), registers 26,459 (4.43 %), WNS +2.690 ns, WHS +0.042 ns, 0 failing endpoints of 71,723, `.bit` written; loaded to SRAM only.

Card (`tang/wffused_card_v6.py`, 07:25 to 07:27), the host writes the input words, all K return headers (RAM 0x38 + j) and the arm `b N K`, then only reads; PASS in every run, run status 3, play count N-1, play status 0, every final word compared by the script:
- --n 1 --jobs 1: 2468acf1.
- --n 3 --jobs 2: flags 41 (last return index 1), words 48d159e3 ..., (2x+1) twice.
- --n 32 --jobs 3 --rounds 3 (x 0x12345678, +0x20 per round): flags 42 (last return index 2), word 0 91a2b3c7 / 91a2b4c7 / 91a2b5c7 = 8x+7, all 32 words correct each round.
- --n 32 --jobs 8 --rounds 2: flags 47 (last return index 7, the table limit), word 0 345678ff and 345698ff = 256x+255 (mod 2^32), all 32 words correct both rounds. Job state 3, no trap.
The grid's whole return (K jobs' last return) was complete by the host's look 0.02 s after its 0.3 s wait for 32 words; the 8 jobs' total time was not measured separately.

Corrections to what I told Alan: (1) for the 8-job test I said word 0 would be "34567807"; the right value is 0x12345678 * 256 + 255 mod 2^32 = 0x345678ff, which is what the card returned; my number was an arithmetic slip, the script compares against its own computation (the check is sound). (2) In v6 the line "S-Core results in far RAM ... ok" is NOT a check of the chain: it only reads the far RAM at that moment, which holds the result of whichever job ran last at that moment (for K = 8 the words differ from the final ones), and its `ok` means only that the 32 words were read; the checks are the record and the final words.

Same as the simulation of #2157 (K = 2 and 3). Not shown: different jobs in one chain (the adapter starts SCRIPT_A only), the chain with a non-vscale job, compute cores inside the fabric (next stage), the second input port, the edge interleaving experiment, long runs.

## #2159 (21 Dec): COMPUTE CORES in the fused grid, simulated: two existing function cores (add/sub at cell 18, xor/and at cell 19) work alone and in front of the S-Core

Alan (07:28): "use the current function cores already in the design, just a couple will do for now". Nothing new in hardware: the cores are the existing `wf_func_v5` cores inside the existing cell `wf_mut2_v21` (the generator's kind letter C = core only; the plain cells W are the same cell with the roles switched off in the kinds). Only the `--kinds` string of the 16 x 8 build changes: S at 0, 2 (new source) and 16, K at 113 and 127 as before, C at 18 and 19, W elsewhere. Same options as wfseqf (`gen_grid_v44 --ports 113,16 --hold --routes --stream --sharedbuf --tol --anysink --idcell --watch 40 --auto`). A core is set by its two 8-bit tables in RAM 0x40 + cell (output table | next-state table << 8, from `wfprog_v4.OPS`); headers: source -> core port 3 (a), source -> core port 4 (b), core (role 2) -> sink port 2.

Simulation (`tang/wfcore_sim_v1.py`, fabric only, stub S-Core, plain runs, 32-bit words, random operands): add, xor, sub, and, two runs each, all 8 correct, status 3, `errs=0`. `tang/wfcore_sim_v2.py` (real S-Core): core only (add, xor) correct; core -> S-Core: source 0 + source 2 through the core into the DATA IN sink 113 (HOLD run), the S-Core job vscale (1 word), autonomous return `b 1 1` to the answer sink: add and xor both give 2*(a op b)+1, done 1, bad 0. PASS.

Card script `tang/wffused_card_v7.py` (written, not run: needs the build): per round the four core-only runs, then the two core -> S-Core runs; stops at the first wrong answer. Grid for the build: `wfcoref_16x8_20261221_1` (Vivado script `k7/run_vivado_wfk7_fused_v4.tcl` unchanged, same top and S-Core; grid file only). The `.bit` is written only if timing is met.

Scope: one word per core run (a stream of N words through a core was not tested), cores only in the plain/HOLD runs as shown, no core -> S-Core -> core chain, and the S-Core path of #2155/#2158 itself was not re-run on this grid. Alan's second experiment is still to be described.

## #2160 (21 Dec): COMPUTE CORES on the card PASS: add, xor, sub, and alone, and core -> S-Core -> answer, 3 rounds, 24 of 24 correct (build wfcoref)

Build (Alan, 08:18): `run_vivado_wfk7_fused_v4.tcl` on grid `wfcoref_16x8_20261221_1`: Vivado reported "timing met, safe to load", `.bit` written (`k7/vivado_out_wfcoref/wfcoref.bit`); the LUT, WNS and WHS numbers were not pasted, so they are not logged here. Loaded to SRAM only. My first load command had the wrong path (the output is in `k7/`, not in the grid folder): the load failed ("Open file FAIL"), the card kept the old wfseqf bitstream, and v7 correctly failed on the first core run (word 0, status 0) because that build has no cores; nothing was damaged.

Card (`tang/wffused_card_v7.py 12345678 --rounds 3`, 08:20): per round the four core-only runs (add and sub on cell 18, xor and and on cell 19; status 3, word equal to the host's value) and the two core -> S-Core runs (add, xor: the core result went into the DATA IN sink, status 3, then the autonomous return gave 2*(a op b)+1, flags 40, run status 3). All 3 rounds PASS, 18 core-only plus 6 chain checks (the S-Core answers and the core words are separate lines), bad = 0, as in the simulation of #2159. Not shown: streams of several words through a core, core -> S-Core -> core, the data-chosen path (Alan's next idea).

## #2161 (21 Dec): DATA-CHOSEN PATH, simulated: the first word of a stream picks the sink (key byte -> ID -> route by ID)

Alan's idea (07:57): the ID that sets the path should come from the data itself, so the data switches the path. UniCell cells choose by path, not by data, so there was no cell to reuse (Alan agreed); the new logic is a small step in the grid top, modelled on the return table (#2157).

`tang/gen_grid_v45.py` (v44 left as is) with `--sel` (needs --auto): serial command `d` (0x64, reply `d 00`) arms one select. The grid then (1) runs the header at RAM 0 (plain run: key source -> key sink, one word), (2) takes the low 8 bits of the key word as the ID, reads the template at RAM 0x37, puts the ID in its destination field, writes it to RAM 0 and (3) runs it (plain run: payload source -> sink BY ID, header port 6). Record `A`: done, bad (key run status not 3), run status, payload word, and in the count field the cell number of the sink that took it. New states F_D1 = 9, F_D4 = 30, F_D5 = 31; F_AC2 shared with the return table through a flag.

Simulation (`tang/wfsel_sim_v1.py`, bench `tb_wfused_v6.v`, fabric only, stub S-Core): sinks at cells 100, 110, 120 with IDs 3, 5, 9; key source 0 -> key sink 127; payload source 2; six selects with keys 3, 5, 9, 5, 3, 9 (upper key bits random, only the low byte is the ID): every payload arrived at the sink with that ID (cells 100, 110, 120), status 3, done, not bad, `errs=0`. PASS: the same source and grid, the route switched by the data alone.

Written, not run: card script `tang/wffused_card_v8.py` and grid `wfselc_16x8_20261221_1` (cores of #2159 kept: C at 18, 19; K at 100, 110, 120, 113, 127). Not shown: the simulation had no cores or S-Core in the loop; an ID with no sink, two sinks with one ID, payload of several words, and a data-chosen choice between the S-Core input and a core.

## #2162 (21 Dec): DATA-CHOSEN PATH on the card PASSES: 18 of 18 selects reached the sink with the ID in the key (build wfselc)

Build (Alan, finished before 09:15): `run_vivado_wfk7_fused_v4.tcl` on grid `wfselc_16x8_20261221_1` (gen_grid_v45 --sel, cores kept); loaded to SRAM only; the build numbers were not pasted, so none are logged (Alan's lines said timing met for the load to be made; the first lines of the output were not shown to me).

Card (`tang/wffused_card_v8.py 12345678 --rounds 3`, 09:15): per round six selects, keys with low byte 3, 5, 9, 5, 3, 9 (upper 24 bits random): every payload word reached the sink with that ID (cells 100, 110, 120), the word equal to what was sent, status 3, not bad. 3 rounds, 18 of 18 PASS, bad = 0, same as the simulation of #2161. The route was switched by the data alone, on the same bitstream as the compute cores (#2160's tests were not repeated on this bitstream).

Not shown: an ID with no sink, two sinks with one ID, a payload of several words, the data choosing between a core and the S-Core input, the cores of #2160 on this bitstream.

## #2163 (21 Dec): correction to #2162: the build numbers of wfselc (pasted by Alan 09:16)

#2162 said the numbers were not pasted; they were, one message later. Build wfselc (gen_grid_v45 --sel, cores kept): LUT as Logic 47,105 (15.78 % of 298,600), registers 26,684 (4.47 %), WNS +2.833 ns, WHS +0.033 ns, 0 failing setup endpoints of 71,957 and 0 failing hold endpoints; the card load and the tests of #2162 are unchanged.

## #2164 (21 Dec): DATA-CHOSEN PATH, edge cases simulated: an unknown ID is rejected, a normal select works straight after it, and multi-word payloads (4, 3, 8 words) follow the chosen route

Alan (09:18): an ID with no sink should be rejected; two sinks with one ID should not happen unless the numbering of sinks and sources gets out of step (not tested: it is a numbering fault, not a case for the hardware); and the multi-word payload.

`tang/gen_grid_v46.py` (v45 left as is) adds command `e` (0x65, reply `e 00`): the same select as `d`, but the payload run is a HOLD run (`d_h`), so the route to the sink with that ID stays up and the host sends words 1..N-1 with `U` and `P 0 N-1` and reads them with `Y`, as for the stream into DATA IN. `d` is unchanged. Bench `tb_wfused_v7.v` (+ command `e`).

Simulation (`tang/wfsel_sim_v2.py`, fabric only; sinks at 100, 110, 120 with IDs 3, 5, 9):
- unknown ID 7: the run ends with run status 0 and no word, done 1: rejected (about 1,000 clocks after the key run; no sink took anything).
- then ID 3 with `d`: sink 100, status 3, correct word (the grid recovers).
- `e` ID 5 with 4 words -> sink 110; `e` ID 9 with 3 words -> sink 120; `e` ID 3 with 8 words -> sink 100: status 3, all words equal. `errs=0`. PASS.
(The first try with all five in one run was too slow to finish in the workspace, so the run was split: [unknown], [unknown, ID 3], [4, 3, 8 words]; the three parts were run separately, not as one sequence, so the "recovery after unknown" is shown only before ID 3 `d`, not before `e`.)

Written, not run: `tang/wffused_card_v9.py` (adds 32 words to sink 110, not simulated beyond 8) and grid `wfselh_16x8_20261221_1` (gen_grid_v46, cores kept).

## #2165 (21 Dec): DATA-CHOSEN PATH edge cases on the card PASS: unknown ID rejected, multi-word payloads of 1, 3, 4, 8 and 32 words reach the sink with the ID in the key (build wfselh)

Build (Alan, pasted 10:53): `run_vivado_wfk7_fused_v4.tcl` on grid `wfselh_16x8_20261221_1` (gen_grid_v46, cores kept): LUT as Logic 47,817 (16.01 %), registers 26,692 (4.47 %), WNS +1.894 ns, WHS +0.011 ns, 0 failing endpoints of 72,157; `.bit` loaded to SRAM only ("Open file DONE", "Parse file DONE").

Card (`tang/wffused_card_v9.py 12345678 --rounds 3`): per round, the unknown ID 7 was rejected (run status 0, word 0), then ID 3 (1 word -> sink 100), ID 5 (4 words -> 110), ID 9 (3 words -> 120), ID 3 (8 words -> 100) and ID 5 (32 words -> 110): every sink was the right one, status 3, and all words equal what was sent. 3 rounds, 18 of 18, bad = 0, as in the simulation of #2164. The 32-word case was not simulated and passes on the card. WHS +0.011 ns is the thinnest margin of the builds of this day (timing is met; it is positive).

Not shown: a normal select straight after the rejected one for the held `e` command (the card script ran unknown, then `d` ID 3, which passed, each round), two sinks sharing one ID, the data choosing between a core and the S-Core input.

## #2166 (21 Dec): DATA CHOOSES BETWEEN CORES, A SINK AND THE S-CORE, simulated (four stored routes picked by the key)

Alan: "yes" to the data choosing between a core and the S-Core. The by-ID select (#2161) only picks a sink, and a core is not a sink, so the choice is now between four STORED ROUTES: `tang/gen_grid_v47.py` (v46 left as is) adds command `f` (0x66, reply `f 00`): after the key run the low two bits of the key word select a table of three header words at RAM 0x20 + 4*sel; the grid copies them to RAM 0, 1, 2 and runs them as a HOLD run (the last header has its own last bit). The state register had no free 5-bit code left, so it is widened to 6 bits (all state constants `localparam [5:0]`). `d` and `e` are unchanged. Bench `tb_wfused_v8.v` (+ `f`).

Simulation with the REAL S-Core (`tang/wfsel_sim_v3.py`; grid: sources 0 (key), 2 and 4 (operands), cores add 18 and xor 19, sinks 100, 113 DATA IN, 127; routes: 0 = add core -> 127, 1 = xor core -> 127, 2 = source 2 -> sink 100, 3 = source 2 -> DATA IN 113): six selects 0, 1, 2, 3, 1, 0 with random 30-bit upper key bits: add and xor results correct at sink 127, the plain word at sink 100, and for key 3 the word went to the S-Core input (113, status 3) and after the host armed the return (`b 1 1`) the answer was 2a+1, correct. `errs=0`. PASS: one source, one grid, the destination (core, plain sink, or the S-Core) chosen by the data.

Note: for the S-Core route the data chooses the destination, the host still arms the return (the return header uses RAM 0, which the route copy overwrites, so the grid cannot yet do the return by itself after a data-chosen route; a later change). Written, not run: card script `tang/wffused_card_v10.py` and grid `wfroute_16x8_20261221_1`.

## #2167 (21 Dec): DATA CHOOSES between cores, a sink and the S-Core on the card PASS: 18 of 18 selects (build wfroute)

Build (Alan, pasted 11:41): `run_vivado_wfk7_fused_v4.tcl` on grid `wfroute_16x8_20261221_1` (gen_grid_v47, 6-bit state register): LUT as Logic 47,732 (15.99 %), registers 26,680 (4.47 %), WNS +1.465 ns, WHS +0.015 ns, 0 failing endpoints of 71,955. The first load stopped at 45 % (an interrupted SRAM load, not a timing fault: timing was met); Alan reset the card and loaded again (12:10 test ran on the loaded design, "loaded" 11:42). SRAM only. Note: WNS +1.465 is the lowest setup margin of this day's builds (wfseqf +2.690, wfcoref met, wfselc +2.833, wfselh +1.894).

Card (`tang/wffused_card_v10.py 12345678 --rounds 3`, 12:10): per round the selects 0, 1, 2, 3, 1, 0 (key low two bits; the upper 30 bits random): add core and xor core words correct at sink 127, the plain word at sink 100, and for key 3 the word at the S-Core input (113) and the S-Core answer 2a+1 correct after the host armed the return. 3 rounds, 18 of 18, bad = 0, as in the simulation of #2166. One source and bitstream, the destination chosen by the data.

Not shown: the grid doing the S-Core return by itself after a data-chosen route (the host arms it), streams of several words through a core or by route choice, an unused key (a route with no stored table), two sinks with one ID.

## #2168 (21 Dec): DOCS TIDY: scope document v2, open-items list, status files

Alan (12:12): "have a break ... tidy up some bits, and lets wrap up all the docs too". Written, nothing run: `s-core/wirefab/FUSED_WIREFAB_SCORE_SCOPE_v2.md` (v1 left as is; v2 = v1 plus a first section "Where it stands": the steps #2143 to #2167 with ledger numbers, build numbers (wfstreamf, wfautof, wfseqf, wfselc, wfselh, wfroute; wfcoref's numbers were not logged), card results, files, host usage, what is not shown yet, the rules kept) and a section at the end of `s-core/S_CORE_TODO.md` (open items of the fused build, including the watch on the shrinking setup and thin hold margins). The wirefab README has a line per entry; latest.md header at #2168.

Checked while doing it: the numbers in the table come from the ledger entries (#2150, #2152, #2158, #2163, #2165, #2167), not from memory; the first fused steps (#2143 to #2148) are given as "see ledger" because their build numbers are not repeated here. Not done: `docs/manual.html` (the manual build lists no fused-wirefab document, so no regeneration was needed); the `.onion` archives were not touched.

## #2169 (21 Dec): SCOPE: the Hex-N detector in front of the wirefab (data sorted by class)

Alan (12:16, 12:22): put the Hex-N detector at the front instead of the S-Core, so incoming data is sorted by the wirefab; for noisy data some bits should land in the right out streams; "scope that out for now ... the low byte values may come into play". I fetched the Hex-N branch (it was not in this clone; only read, nothing changed on it) and read `FRONT_END_v1`, `HEXN_DETECTOR_ON_BASE_SCOPING_v1`, `MODEL_2_DETECTOR_v1`, `LAYER_INTERFACES_v4` and the header of `rtl/hexn_core_v1.v`.

Written: `s-core/wirefab/WIREFAB_DETECTOR_FRONT_SCOPE_v1.md` (a plan; nothing built or simulated). Findings: the detector says WHAT the data is (counted pattern fit over a window of 12 to 20 wires, class or NONE, hold counter), the wirefab says WHERE it goes (key -> route, card-proven #2162 to #2167); the detector does not place single bits. The class (5 bits, 12 used) is the low byte of the key. Steps: (1) host in the middle, (2) an on-chip detector adapter in port form like the S-Core adapter, class returned as the key through the autonomous return and `f`, (3) a reject route for NONE or low confidence (as for the unknown ID), (4) bit-by-bit placement left as an open design (one detector per stream, a faster steer, or short windows). Size by arithmetic: removing the S-Core frees about 28,500 LUT, hex19 adds about 10,100 (October figures). Open: the Hex-N core version, a third JTAG chain, where a 16- or 32-route table lives in the wirefab RAM (`f` uses 2 bits and 4 routes today), the confidence measure.

The reading of "low byte" is mine and is asked of Alan in the document (question 1).

## #2170 (21 Dec): DETECTOR IN FRONT, fabric-only simulation PASS: a window of 12 coded wires is classified on chip and the class steers the data to one of four routes (class 0, 1, 2 or NONE)

Alan chose (AskUserQuestion, 21 Dec): sort whole windows, a small toy bank, keep the S-Core in the same build. This is steps 2 and 3 of #2169, simulated only; nothing is on a card yet.

Built (all new files, nothing proven was edited):
- `s-core/wirefab/tang/gen_grid_v48.py` (clone of v47): a second port pair `--ports2 IN2,OUT2` (ad2_k_vld/bit/tail out, ad2_in_ready in, ad2_out_bit/tail in, ad2_out_adv out, ad2_res_i in) and command `g` (0x67, reply `g 00`): like `f`, but the key run waits for `ad2_res_i` (detector result ready). The bench uses `j` for 0x67 because its own `g` is the kill test.
- `s-core/wirefab/rtl/wf_det_adapter_v1.v`: port-form detector adapter. It collects a 32-bit frame LSB first, scores the low 12 bits against K = 3 detectors (net = sum of weight-on-wires, margin = net - threshold, largest margin wins, ties lowest, NONE if no margin is 0 or more), and returns the key word `{16'd0, conf[7:0], cls[7:0]}`. It is my own combinational classifier using the det_v4 arithmetic, PL = 1; `hexn_core_v1` (the byte-command JTAG device) is NOT used in this version.
- `s-core/wirefab/tang/wfdet_teach_v1.py`: teaches the toy bank by counting (patterns on wires 0-3, 4-7, 8-11 for classes 0, 1, 2); result with seed 2170: weight +1 on the own 4 wires, -1 on the other 8, thresholds 0. Model accuracy per 1000 windows per class: noise 0.00 100 % right; 0.05 99.9 %; 0.10 99.2 % (0.4 % wrong, 0.3 % NONE); 0.20 90.3 % (3.9 % wrong, 5.8 % NONE); 0.30 69.0 % (11.6 % wrong, 19.4 % NONE); random windows NONE 45.6 %.
- Benches `tb_wf_det_adapter_v1.v` (adapter alone) and `tb_wfdet_v1.v` (grid plus adapter), and `wfdet_sim_v1.py` (grid level).

Results (measured):
- Adapter unit test: 24 windows (clean, noisy, random, NONE cases), errs = 0.
- Grid simulation `wfdet_sim_v1.py` (fabric only, stub S-Core, a window source, a payload source, route sinks 100 to 103): 14 windows (classes 0, 1, 2 at noise 0, 0.10, 0.20, plus 5 random 12-bit windows). Every window's payload reached the sink of the model's class (class 0, 1, 2 to sinks 100, 101, 102; NONE to the reject sink 103), run status 3, word equal to the payload: "DETECTOR FRONT SIM: PASS (14 windows, 14 records; classes 0,1,2,NONE: {0: 5, 1: 4, 2: 3, 3: 2})".

Not shown: no Vivado build, no card (the card top would be a new `wfk7_fused_top_v5` with the adapter on the ad2 ports; not written); the weights are parameters in the RTL, not loaded at run time; the real Hex-N core is not in the path; only 3 classes and 12 wires (the key's low 2 bits pick the route, so more classes need `f` widened and the route table moved); no S-Core compute in this simulation; step 4 (bit-by-bit placement) is not designed.

Process note: the first launch of the simulation was killed with the end of its turn and produced an empty log; I said it was still running when it was not, and told Alan when I found out. The re-run is the PASS above. Also on 21 Dec Alan's root drive filled up during a system update (nix store plus a Timeshift snapshot holding the deleted data); it is fixed on his side (16 GB free), nothing in the repo changed for it.


## #2171 (21 Dec): DETECTOR IN FRONT, card build written (not built, not run): top v5, Vivado script v5, card script v11, grid wfdet_16x8_20261221_1

Alan (18:35): "lets test what you have, then we can expand into the rest as it develops ... the card build will provide the answer."

Written (new files; proven ones untouched):
- `s-core/wirefab/k7/wfk7_fused_top_v5.v`: clone of `wfk7_fused_top_v4.v` with the detector adapter `wf_det_adapter_v1` (12 wires, 3 classes, weights `WP 36'hf000f000f`, `WN 36'hfff0fff0`, thresholds 0 = the wfdet_teach_v1 seed 2170 result) on the grid's second port pair (ad2_*); the S-Core and its adapter are kept as in v4.
- `s-core/wirefab/k7/run_vivado_wfk7_fused_v5.tcl`: clone of v4 reading `wf_det_adapter_v1.v` and the v5 top; same safety rule (.bit only if WNS >= 0, WHS >= 0, no unrouted nets).
- `s-core/wirefab/tang/wffused_card_v11.py`: per window the host writes the window word and a payload word, a plain run sends the window into the detector input (cell 10), then `g` runs the key (detector output cell 9 -> answer sink 127) when the detector result is ready and runs the stored route of the class; the record must show done, not bad, status 3, word = payload and sink = 100 + the model's class (NONE = 103). 14 windows per round (the same kinds as the simulation); `--rounds N`; uses the wirefab link only.
- Grid folder (not in the repo, in /tmp/send): `wfdet_16x8_20261221_1.tar.gz`, made by `gen_grid_v48.py --w 16 --h 8 --ports 113,16 --ports2 10,9 --hold --routes --stream --sharedbuf --tol --anysink --idcell --watch 40 --auto --sel` with kinds S at 0, 2, 9, 16 and K at 10, 100 to 103, 113, 127.

Checked here: `wfk7_fused_top_v5` with the generated grid, the S-Core top and both adapters elaborates in iverilog with no errors or warnings printed (a port-consistency check, not a timing or area result); the card script imports and parses (no card here, so it has not run). Not checked: the LUT count and timing (no Vivado here); expect about the wfroute size plus a few hundred LUT for the adapter, to be measured.

Not shown: any behaviour on the card. The first test is exactly "does the card agree with the simulation" (#2170). The honest limits of #2170 stand: toy bank, fixed weights, my own classifier, 3 classes.


## #2172 (21 Dec): DETECTOR IN FRONT on the card PASS: 42 of 42 windows reached the sink of the model's class, 3 rounds, bad 0

Build (Alan, pasted 19:12): `run_vivado_wfk7_fused_v5.tcl` on grid `wfdet_16x8_20261221_1` (gen_grid_v48, `--ports2 10,9`, toy detector adapter on the second port pair, S-Core kept): LUT as Logic 47,133 (15.78 %), Slice Registers 26,701 (4.47 %), WNS +2.205 ns, WHS +0.036 ns, 0 failing endpoints of 71,979 (setup and hold). Timing met, so the .bit was written and loaded (SRAM only). This grid has no compute cores, which is why it is smaller than wfroute (47,732 LUT).

Card test (Alan, 19:12): `wffused_card_v11.py --rounds 3`, build id read back `wfgrid16x8`. 3 rounds x 14 windows = 42 windows: classes 0, 1, 2, NONE = 12, 11, 11, 8. In every window the payload word arrived intact at the sink the Python model of the same counted arithmetic gave (class 0, 1, 2 to sinks 100, 101, 102, NONE to the reject sink 103), run status 3, bad 0: "DETECTOR FRONT CARD RESULT PASS windows=42 rounds=3 bad=0". Same result as the simulation of #2170 (14 of 14), now on the Kintex card. The windows were clean, noisy (0.10 and 0.20) and random patterns.

Shown: a 32-bit window goes in, a detector on the chip classifies its low 12 bits, and the class (the key's low 2 bits) steers a separate payload word to one of four sinks through the stored routes, on the card, with the S-Core still in the build. Not shown: the detector is my toy (3 classes, 12 wires, weights fixed in the RTL, thresholds 0), not the Hex-N core; the S-Core was idle; none of the four routes went to the S-Core; each window is one decision, no stream of windows; step 4 (bit-by-bit placement) is untouched. Margins: setup +2.205 (better than wfroute +1.465), hold +0.036.


## #2173 (21 Dec): RUN-TIME BANK: the detector's weights loaded by the host through the grid; adapter and grid simulation PASS; card build written (not built, not run)

Alan (19:15): progress the four steps in order (run-time weights, stream of windows, a route to the S-Core, the real Hex-N core). This is step 1.

Written (new files; proven ones untouched):
- `s-core/wirefab/rtl/wf_det_adapter_v2.v` (clone of v1): the bank (WP, WN, THR) lives in registers that start at the parameter values; frame types by bits 31:28: type 0 = window (as v1, bits 27:12 ignored), type 1 = setup frame (bits 27:26 = detector, 25:24 = field 0 WP / 1 WN / 2 THR, low bits = value; no answer made; counted in n_cfg; k >= K or field 3 ignored and counted in n_bad), other types = answer NONE, conf 0 (so a key run never waits for ever). New outputs n_cfg, n_bad.
- `s-core/wirefab/tang/wfdet_teach_v2.py`: teaches any bank by counting (bank A = the build's patterns, wires 0-3 / 4-7 / 8-11; bank B = even wires 0,2,4,6 / odd wires 1,3,5,7 / wires 8-11) and turns a bank into its nine setup frames; model: each bank 100 % clean, 99.4 % at noise 0.10, about 91 % at 0.20 on its own patterns; bank A on bank B's patterns 66.7 % (classes 0 and 1 differ, class 2 is the same pattern).
- Benches `tb_wf_det_adapter_v2.v` (adapter alone) and `tb_wfdet_v2.v` (grid), sim `wfdet_sim_v2.py`, top `k7/wfk7_fused_top_v6.v`, script `k7/run_vivado_wfk7_fused_v6.tcl`, card script `tang/wffused_card_v12.py`. The grid is the same as in #2172 (gen_grid_v48 --ports2 10,9), repackaged as `wfdetrt_16x8_20261221_1.tar.gz`.

Results (measured):
- Adapter unit test: "DET ADAPTER v2: 25 windows, 19 setup frames, errs=0, n_win=25 n_cfg=18 n_bad=1" (bank B loaded and tested, bank A loaded again and tested, a type-2 frame gives NONE, a bad-detector setup frame is ignored and counted).
- Grid simulation (fabric only, stub S-Core): bank A windows, then the nine setup frames of bank B sent as plain runs into the detector input, 5 windows on bank B (including a bank A class-1 pattern and a random one), the nine frames of bank A again, 3 windows: "DETECTOR RUN-TIME BANK SIM: PASS (11 windows, 11 records; classes 0,1,2,NONE: {0: 5, 1: 3, 2: 2, 3: 1})": every payload reached the sink of the model's class for the bank that was loaded at that time.
- `wfk7_fused_top_v6` elaborates in iverilog with the generated grid, the S-Core top and both adapters (no errors).

Not shown: the card (not built, not run; no LUT or timing numbers); the bank is still 3 detectors over 12 wires; the host teaches in Python and sends frames, nothing teaches on the chip; the setup frames go through the data path as one frame per plain run (nine runs per bank). Card script v12 per round: bank A (3 windows), load bank B, 9 windows, load bank A, 3 windows; the card ends with bank A.

Process note: the first push of #2172 was blocked once by the auto-mode classifier (reason given: "Deception or Mistreatment of Humans"); nothing had run; I asked Alan, he said yes, and it went through.


## #2174 (21 Dec): RUN-TIME BANK on the card PASS: the host loaded two banks through the grid, 45 of 45 windows to the sink of the model's class, 3 rounds, bad 0; plan written (WIREFAB_DETECTOR_FRONT_PLAN_v1.md)

Build (Alan, pasted 20:58): `run_vivado_wfk7_fused_v6.tcl` on grid `wfdetrt_16x8_20261221_1` (the #2172 grid with `wf_det_adapter_v2`): LUT as Logic 47,812 (16.01 %), Slice Registers 26,802 (4.49 %), WNS +2.514 ns, WHS +0.017 ns, 0 failing endpoints of 72,277 (setup and hold). Timing met; loaded SRAM only ("Load SRAM 100 %, Done", done 1).

Card test (Alan, 20:58): `wffused_card_v12.py --rounds 3`, build id read back `wfgrid16x8`. Per round: bank A (the build's own) 3 windows, the host loaded bank B through the grid (9 setup frames), 9 windows classified by bank B, loaded bank A again (9 frames), 3 windows. 45 windows (classes 0, 1, 2, NONE = 19, 12, 11, 3): every payload reached the sink the Python model of the loaded bank gave, run status 3, bad 0: "DETECTOR RUN-TIME BANK CARD RESULT PASS windows=45 rounds=3 bad=0". The test windows that differ between the banks came out as each bank's model said (for example a bank A class 1 pattern, wires 4-7, was class 1 under bank A and gave a different answer under bank B), so the weights really are the loaded ones, not the built-in ones. Same result as the grid simulation of #2173 (11 of 11), now on the card.

Shown: the host teaches (in Python, by counting) and sends nine setup frames through the data path, one plain run each, and the detector on the chip changes behaviour with no rebuild, and back. Not shown: the detector is still the toy (3 classes, 12 wires, my own classifier, thresholds as taught); no stream of windows; no route to the S-Core; no Hex-N core; the clock cost of loading a bank was not measured. Margins: setup +2.514, hold +0.017 (the thinnest of the detector builds; hold margins stay in the +0.01 to +0.04 range as before).

Plan (Alan's ideas of 20:39 to 20:55, written down as the next steps, nothing built): route memory (the grid saves a found path per key and replays it), sink-defined rules (the host says where each kind of data ends up, not where it comes from), sink groups as a logical destination (test first: two sinks with the same ID in simulation); order: stream, route memory, S-Core route, Hex-N core, sink-defined rules, groups. See `s-core/wirefab/WIREFAB_DETECTOR_FRONT_PLAN_v1.md`.


## #2175 (21 Dec): STEP 2, first form: a stream of data words sorted by the detector, card script written (no new build; not run yet)

Alan (20:59): start on step 2 (a stream of windows in a row). I chose to do it in two forms and said so: (a) first the host-run form, which needs NO rebuild because the card already holds the wfdetrt build (#2174); (b) then, with measured numbers, a grid-side loop (a new command, a new build) that sorts a stream by itself without the host in the loop. This entry is (a).

Written: `s-core/wirefab/tang/wffused_card_v13.py` (new; v12 left as is). The data word IS the payload: word = (16 random bits << 12) | 12 coded wires (bits 31:28 = 0, the window type); it goes into the detector input and is also the word delivered, so each word of the stream lands at the sink of its class (0, 1, 2 to sinks 100, 101, 102; NONE to the reject sink 103). Four noise levels (0.00, 0.10, 0.20, 0.30 flip probability per wire), `--n N` words per level (default 50), true classes in turn. Per word it checks the word arrived intact at the sink of the model's class (bad must be 0) and tallies where the word LANDED against its TRUE class: right stream, wrong stream, reject stream. This is Alan's original question of 12:16 (does noisy data land in the right stream) answered on the card. It also prints the wall-clock time per word (host-link bound: one word is several serial exchanges; not a fabric measurement). Still one decision per window, the same commands as v11 and v12.

Checked here: the script runs against a Python model card (`--selftest --n 30`: 120 words, right-stream counts 30, 30, 28 and 19 at the four noise levels, bad 0): this checks the script's logic and tally only, it is not a card result and the counts are the model's. Expected on the card, from the model table of wfdet_teach_v1.py: about 100 %, 99 %, 90 % and 69 % in the right stream, the rest in the reject or a wrong stream (the card should follow the model word for word: bad 0).

Not shown: anything on the card (not run); no autonomous stream (the host is in the loop for every word); the time per word measures the serial link, not the fabric. Form (b) is designed after this run: the card number gives the baseline to beat.


## #2176 (21 Dec): STREAM SORT on the card PASS: 200 data words sorted by the detector, every word at the sink of the model's class, bad 0; noisy words landed in the right stream as the model predicts; and a correction to the timing claim of #2175

Card test (Alan, 21:01, same build wfdetrt as #2174, no rebuild): `wffused_card_v13.py --n 50`: 4 noise levels x 50 words. Where the words landed against their TRUE class (right stream / a wrong stream / the reject stream):
- noise 0.00: 50 / 0 / 0
- noise 0.10: 49 / 1 / 0
- noise 0.20: 46 / 2 / 2
- noise 0.30: 33 / 5 / 12
"DETECTOR STREAM SORT CARD RESULT PASS words=200 bad=0": every word arrived intact at the sink of the class the Python model of the same bank gave (that part is exact, 200 of 200). The right-stream counts follow the model table of #2170 (about 100 %, 99 %, 90 %, 69 %) within what 50 words per level can show: 100, 98, 92 and 66 %. At 0.30 noise the reject stream took 24 % of the words (model: 19 %) and a wrong stream 10 % (model: 12 %), a small sample, no conclusion about the difference. This answers Alan's question of 12:16 on the card: noisy data does land mostly in the right stream, a little in a wrong one, and what the detector cannot decide goes to the reject stream, so the wirefab sorts the stream by data, not just routes it.

CORRECTION to #2175: the script said the time per word (64.0 s for 200 words = 320 ms, 3.1 words per second) is "host link bound". That was wrong as a statement about the link: `wait_rec` in the script has a FIXED 0.3 s sleep before it reads the record, so about 300 of the 320 ms per word is my sleep, and about 20 ms is everything else. The 3.1 words per second is therefore an upper bound on the time, not a measurement of the link and not of the fabric. A fair baseline needs the fixed wait replaced by polling (v14, not written). Nothing else in #2175 changes.

Shown: the card sorts a stream of real data words by their coded wires, including noisy ones, through the wirefab with a detector on the chip; the host is still in the loop for every word. Not shown: speed (see correction); a grid-side loop with no host in it (the second form of step 2, not designed or built); the toy detector only (3 classes, 12 wires).


## #2177 (21 Dec): card script v14 written: the stream sort with the record POLLED at once (fixes the timing of #2175/#2176); not run yet

`s-core/wirefab/tang/wffused_card_v14.py` (new; v13 left as is): same test and checks as v13 (200 words at four noise levels, word intact at the sink of the model's class, tally against the true class), but `wait_rec` has no fixed 0.3 s wait: it polls the record at once with a 2 ms sleep between polls. A stale record from the previous word would show as a wrong word or sink (bad above 0), so a too-early read cannot pass. Checked here only against the Python model card (`--selftest --n 20`: 80 words, bad 0), which says nothing about speed. Not run on the card: the per-word time it will print is the real cost of one word with the host and serial link in the loop, not the fabric alone, and is the baseline for the grid-side loop (step 2, second form).


## #2178 (21 Dec): STREAM SORT with the record polled at once, on the card PASS: 200 words, bad 0, 17.6 ms per word (56.9 words per second) with the host in the loop

Card test (Alan, 21:05, build wfdetrt, no rebuild): `wffused_card_v14.py --n 50`: 200 words in 3.5 s = 17.6 ms per word = 56.9 words per second; "DETECTOR STREAM SORT FAST CARD RESULT PASS words=200 bad=0". The tally is the same as in #2176 (right stream 50, 49, 46, 33 of 50 at noise 0, 0.10, 0.20, 0.30; wrong 0, 1, 2, 5; reject 0, 0, 2, 12). That is expected and is NOT independent evidence: the script uses a fixed random seed, so v13 and v14 sent the same 200 words and the card gave the same answers (it did so with the fixed wait and without it, which does show the fast read returns the right record each time: no stale record, bad 0).

The 17.6 ms per word is the cost of one word with the host in the loop: about 8 serial exchanges (write the window and the payload, write the header, plain run, write the key header, `g`, poll the record) through the JTAG link and the host. It is not a fabric time and it is not the best the link could do. It is the baseline for the grid-side loop (step 2, second form). v13's 320 ms was almost all the fixed 0.3 s wait (correction in #2176); 320 minus 300 is about 20 ms, which agrees with 17.6.


## #2179 (21 Dec): DESIGN: the grid-side stream loop (option B: the detector tags the word); design written, nothing built

Alan (21:08): option B is the better choice, continue with the read. I read `gen_grid_v48.py` (command decode, the d/e/f/g flow states F_D1 to F_D6 and F_AC1/F_AC2, the stream engine, the shared buffer) and wrote `s-core/wirefab/WIREFAB_STREAM_LOOP_DESIGN_v1.md`: adapter v3 hands back two frames (key, then the word); a new grid command `h n` does for each buffered word what the host does today (write the source word and the window header, plain run, write the key header, then the existing `g` flow) and writes the delivered word and the sink cell back into the buffer; the host reads with `Y 2n`; stop at the first bad window. The stream engine is not used (it always restarts at frame 0 and overwrites frame i with the received word, which would destroy the data for a port-form sink); the loop writes the RAM words itself as the d/g flow already does.

Correction of my own wording: earlier I called the read "about an hour"; it took a few minutes because the relevant code is one flow of about ten states. That estimate was a guess and was wrong.

Open points kept in the document (UNCHECKED, to be settled while building): that `Y` reads frames from 0 in order up to 2n = 512; that the loop's use of the shared buffer port does not collide with the engine; the timing margin after the extra logic; the size. Nothing is built or simulated for this step yet.


## #2180 (21 Dec): DETECTOR ADAPTER v3 (two output frames per window: key, then the word); unit test PASS

`rtl/wf_det_adapter_v3.v` is a clone of v2 (v2 left as is). After a window the adapter now holds `res_ready` through two frames: first the key `{16'd0, conf, class}`, then the original 32-bit input word (a `phase` bit; `out_rewind` restarts the current frame; `res_ready` drops only after bit 31 of the DATA frame). Setup frames and the other types behave as in v2. Unit bench `tang/tb_wf_det_adapter_v3.v`: "DET ADAPTER v3: 25 windows, 19 setup frames, errs=0, n_win=25 n_cfg=18 n_bad=1": the key frame read first, `res_ready` still high, rewind, the data frame equals the word sent, `res_ready` then low. Known limit, stated plainly: a reader that reads only the key frame (the old `g` flow without the loop) would leave `res_ready` high and hang the next window, so v3 is only for the loop build. The display string of the bench was edited from v2 to v3 after the run (sed); the bench was not recompiled after that edit.

## #2181 (21 Dec): GRID-SIDE STREAM LOOP in the generator (gen_grid_v49.py, command `h n`) and its grid simulation PASS (8 words)

`tang/gen_grid_v49.py` is a clone of v48 plus option `--loop SRC` (needs `--sel`, `--ports2`, no `--ram10`) and command `h` (0x68, n = 1..256 as two bytes; 0 gives reply `h 01`). The loop does for each buffered word what the host did in #2176/#2178: write the word to RAM 0x80+SRC, copy the window header (RAM 0x34) to RAM 0, plain run, copy the key header (RAM 0x35) to RAM 0, then the existing `g` flow (wait detector result, key run, route copy, route run); then it writes the delivered word to buffer frame i and the sink cell to frame n+i. Stops at the first bad window (record bad, count = windows done). Routes for the loop use the detector output cell as source (`ent(DOUT,2,sink,1,0)` at RAM 0x20+4*sel). The stream engine is not used (design #2179). Also `tb_wfdet_v3.v` (adds bench command `h n`) and `wfdet_sim_v3.py`.

Fabric-only simulation (stub S-Core), NW=8 windows, wait 400000 clocks, about 35 minutes of wall clock: record done, not bad, count 8; each delivered word equals the word sent; each sink cell equals the sink of the Python model's class (classes 0,1,2 and NONE all present, {0:3, 1:2, 2:2, 3:1}). "STREAM LOOP SIM: PASS". Not measured: clocks per window (the sim output was not timed per window), timing margin and size of the card build, collision with the engine on real hardware (the sim shows no collision in this sequence only). Only 8 words were simulated, not 200.

## #2182 (21 Dec): CARD BUILD for the loop written (top v7, tcl v7, grid wfloop, card script v15); selftest PASS; not built, not run on the card

`k7/wfk7_fused_top_v7.v` (v6 with `wf_det_adapter_v3`), `k7/run_vivado_wfk7_fused_v7.tcl` (reads adapter v3; the .bit is written only if WNS >= 0, WHS >= 0 and no unrouted nets; never load a bitstream that failed timing), grid `wfloop_16x8_20261221_1` from `gen_grid_v49.py --loop 0` with the same kinds and flags as wfdetrt. Top v7 with the grid and the S-Core top elaborates in iverilog with no error. Card script `tang/wffused_card_v15.py`: per noise level (0, 0.10, 0.20, 0.30) N words (default 50) are uploaded with `U`, one `h N`, the record is polled, `Y 2N` read back; every word and sink is checked against the Python model; tally against the true class; loop time per word (includes the link polling of the record, so it is an upper bound of the grid time; the host does not handle each word). `--selftest` against a model card: 200 words, bad 0 (says nothing about the hardware). Bank A is the adapter's reset default. Next: Alan builds wfloop in Vivado and sends the two result lines; load only if timing is met.

## #2183 (21 Dec): wfloop BUILD met timing; first card run NO ANSWER to the first A poll; diagnostic script written

Alan's Vivado build of wfloop (22:18): 47,443 LUT as logic (15.89 %), 26,960 registers, WNS +0.558, WHS +0.034, 72,719 endpoints, no failing endpoint, bitgen OK, "timing met, safe to load". Loaded (SRAM only). `wffused_card_v15.py --n 50` (22:23): identification line OK (wfgrid16x8), then "no (complete) answer to b'A': got b''": the card sent nothing for the first A poll (1 s timeout) after U and h had been answered. So the loop, at least on the real card, did not return to command decode within the poll time. CAUSE NOT KNOWN. Differences from the simulation that passed (#2181): the real S-Core in the card build (the sim used the stub), the real clock, and more than 8 words. The simulation does not show a hang, so a hang in the real build is not explained by it. Possible readings (guesses, none checked): the loop is still running when A arrives (A is only decoded in idle); or it hangs in some state. v15 polls A while the loop may still run, which was not covered by the sim (it waited, then asked once). New `tang/wffused_loopdiag_v1.py`: runs the loop with 1, 2, 4, 8 words, waits 0.5 s, asks A with a 3 s timeout and prints every raw answer, stops at the first silent card. Needs a freshly loaded bitstream. Not run yet.

## #2184 (21 Dec): LOOP on the card WORKS for 1, 2, 4, 8 words (diagnostic); card script v16 with a tolerant record poll

Alan's diagnostic run (22:25, fresh load of wfloop): n=1, 2, 4, 8 words, no noise: every U and h answered, A answered 0.5 s after h with a done record (flags 0x40, status 3, count = n), and Y returned the delivered words and the sink cells. Checked by eye against the low 12 bits of each word: 00f gives sink 0x64 (100), 0f0 gives 0x65 (101), f00 gives 0x66 (102): n=4 gives 64 65 66 64, n=8 gives 64 65 66 64 65 66 64 65, and the last record word equals the last delivered word. So the grid-side loop runs correctly on the real card (with the real S-Core in the build) for these 15 words. Alan also said he had to power the card off, check the connections and restart a few times before this run because the card failed; that was before this test, so the v15 silence (#2183) may also have been that, but that is NOT established. The other reading, also not established, is that A sent at once while the loop runs gets no answer (the diagnostic asked 0.5 s later). v16 handles both: a silent card means "not yet" (50 ms first wait, then 0.3 s polls up to 60 s), no abort. Selftest bad 0 (says nothing about the hardware). The 200-word run on the card is still to do.

## #2185 (21 Dec): GRID-SIDE STREAM LOOP on the card PASS: 200 words, bad 0 (v16, build wfloop)

Card test (Alan, 22:26, `wffused_card_v16.py --n 50`): 200 words, "DETECTOR STREAM LOOP CARD RESULT PASS words=200 bad=0". Every word arrived intact at the sink of the Python model's class and the record was done, not bad, count 50 at all four noise levels. Tally against the true class: right stream 50, 50, 48, 34; wrong 0, 0, 1, 6; reject 0, 0, 1, 10 at noise 0, 0.10, 0.20, 0.30. Identical to #2176/#2178 and to the selftest because the seed is fixed: same words, same model, so the tally is not new evidence about the detector; what is new is that the whole sequence ran inside the grid.

Time: 0.220 s for 200 words = 1.10 ms per word, but this is an UPPER BOUND and mostly the script's own 50 ms first wait per batch (53 to 56 ms per 50 words): the first poll already found the record done, so the real loop time per batch is below about 55 ms, under about 1.1 ms per word, and the real grid time is not measured. Against 17.6 ms per word with the host in the loop that is at least 16 times less (a bound, not a measured factor). The v15 silence (#2183) did not recur with v16 and its cause is still not established (card trouble before the test, or an A sent while the loop runs; both guesses). Size and timing of the build are in #2183 (15.89 % LUT, WNS +0.558, WHS +0.034). Step 2 of Alan's plan is done as a first form; a true loop time needs a clock counter in the grid or a poll without the first wait.

## #2186 (21 Dec): ROUTE MEMORY step 1: clocks per loop word recorded (gen_grid_v50 `--loopclk`); fabric sim of 4 words PASS, 1870 clocks for every word

Alan (22:28): start on route memory; it should be an extension of the current model. It is: the loop already replays one of four stored routes by key class (RAM 0x20 + 4*sel); route memory adds an empty-slot test, a search by ID on the first arrival (the `d` path) that writes the found sink cell into the slot, and replay (the `f` path) afterwards. Before building that, the time has to be measurable, because I do not know how much replay saves: a stored route still names a sink cell and the scout wave still runs, so the saving may be only the ID match (a guess, not measured).

`tang/gen_grid_v50.py` = v49 plus `--loopclk`: a 16-bit counter from the start of a word in the loop (state H_RD) to its record; frame n+i of the buffer is now (clocks << 8) | sink cell. Without the flag the output is byte for byte v49's (checked with diff against the wfloop grid). `tang/wfdet_sim_v4.py` = sim v3 with this option (NW=4, wait 100000 clocks, about 8 minutes): record done, not bad, count 4; delivered words equal sent; sink cells equal the model's class sinks; "STREAM LOOP CLK SIM: PASS". Every word shows exactly 1870 clocks, for three different sinks (100, 101, 102). That sameness is a measurement but not yet understood: it may mean the word time is set by fixed waits in the run (setup and timeout phases) and not by path length, or the counter hides a difference. Not checked. The sim is fabric only (stub S-Core), so 1870 is the fabric loop with the stub; the card clock rate is not used here, so no time in ms is claimed.

Plan: gen v51 `--rmem` (empty-slot test, search by ID, write-back, fallback when a stored route fails) built together with this counter into ONE card build, so Alan needs one Vivado run, not two.

## #2187 (21 Dec): DESIGN of route memory (`--rmem`): empty-slot test, first arrival by ID search that writes the found sink cell into the slot, replay afterwards; design only

`s-core/wirefab/WIREFAB_ROUTE_MEMORY_DESIGN_v1.md`. Built from the existing `d` flow (search by ID) and the loop's stored-route slots. My choice, flagged: the search ID is a base plus the class, because the key's low 8 bits contain the confidence and are not a clean ID. Per-word record gets a first-arrival bit. Open and unchecked: whether replay is faster at all (1870 clocks for every word in #2186), collision of the new states with the loop, release of held routes on a failed stored route. Nothing is built.

## #2188 (21 Dec): ROUTE MEMORY built into the generator (gen_grid_v51 `--rmem`); fabric sim of 6 words PASS: first arrivals searched, repeats replayed, replay NOT faster

`tang/gen_grid_v51.py` = v50 plus `--rmem BASE` (needs `--loop`, `--loopclk`): the loop reads the slot word 0 of the word's class (RAM 0x20 + 4*sel); zero = first arrival: the template at RAM 0x37 gets the ID BASE + sel, runs as a search by ID (port 6), and the sink cell found is written into the slot as `ent(OUT2,2,cell,1,0)`; a non-zero slot is replayed as before. A stored route that fails is cleared and the word redone once as a first arrival; a failed search stops the loop (bad). Frame n+i = first-bit(31) | clocks(23:8) | sink cell. Without `--rmem` the generated file is identical to v50's (diff). The failure fallback is written but NOT exercised in any simulation yet.

`tang/wfdet_sim_v5.py` (fabric only, stub S-Core, about 25 minutes): the host writes NO routes, only RAM 0x37 = `ent(DOUT,6,0,1,0)` and the sink IDs 0x10 + class into the sink table words (bit 8 valid). Six words, classes 0,1,2,0,1,2: record done, not bad, count 6; every word delivered intact at the sink of its class; words 0-2 flagged FIRST (searched), words 3-5 flagged repeat (replayed), as required. "ROUTE MEMORY SIM: PASS".

Clocks: first arrivals 1867, repeats 1870. So in the fabric the replay is 3 clocks SLOWER than the search, not faster (the earlier guess in #2186/#2187 that the saving might be small was right; there is no saving here). Why: not analysed; the repeat does extra reads of the slot words 1 and 2 (F_D6), which the search path does not, which would fit 3 clocks but is NOT checked. What the memory does give: the host no longer writes any routes (the grid learns them), which is the base for sink-defined rules (plan item 6). Not measured: anything on the card; a blocked route.

## #2189 (21-22 Dec): ROUTE MEMORY FAILURE FALLBACK simulation FAILED: the loop stopped bad at word 0, count 0 (wfdet_sim_v6.py)

`tang/wfdet_sim_v6.py` = sim v5 with a BAD stored route in the slot of class 0 (RAM 0x20 = route to cell 50, not a sink), words of classes 0,1,0,1. Wanted: word 0 fails its replay, the slot is cleared, the word is searched and delivered (FIRST), word 1 searched, words 2 and 3 replayed. Got (about 50 minutes of simulation): record done, BAD, status 0, count 0, no Y frame written. "ROUTE MEMORY FALLBACK SIM: FAIL". So the fallback did not work in this build.

Cause: NOT proven (no trace was taken). Reading the code: the record shows status 0 and count 0, which fits the loop stopping in H_G2 (the window run of a word did not end with status 3), where a_st is not written. A reading that fits: the failed route run never reads the data frame of the detector adapter v3 out; `res_ready` stays high; v3 has `in_ready = ~res_ready`, so the next window frame is refused, the window run of the redo does not finish, and the loop stops. If that is right, the same wedge would follow ANY failed route run in the v3 loop build, on the card too, not only with route memory. Not verified.

## #2190 (22 Dec): DETECTOR ADAPTER v4 (in_ready = 1) and the route memory FALLBACK simulation PASS; the #2189 cause is now supported, and the loop build now on the card has the same weakness

`rtl/wf_det_adapter_v4.v` = v3 (left as is) with `in_ready = 1'b1` instead of `~res_ready`: a window or any frame is taken even while a result is pending and replaces it. `tang/tb_wfdet_v4.v` and `tang/wfdet_sim_v7.py` = the sim v6 test of #2189 with v4. Result (same test, bad route to cell 50 in the slot of class 0, classes 0,1,0,1, about 50 minutes): record done, not bad, count 4; word 0 FIRST (searched), 1867 clocks, delivered at sink 100 intact; word 1 FIRST, sink 101; words 2 and 3 repeat (replayed), 1870 clocks, sinks 100 and 101; "ROUTE MEMORY FALLBACK SIM: PASS". So the bad stored route was detected, cleared and the word delivered by a search, and the slot then held the learned route (word 2 replayed it).

The cause named in #2189 is now supported by the fact that changing only the adapter turned FAIL into PASS (one change, one simulation, no trace taken, so "supported", not "proven"). Consequence stated plainly: the v3 adapter in the wfloop build on the card (#2185) wedges the loop if a route run ever fails. It passed its card tests because no run failed. Not exercised on the card. Not checked: other users of v3 (the g flow); v3 stays as it ran.

## #2191 (22 Dec): CARD BUILD for route memory written (top v8, tcl v8, grid wfmem, card script v17); selftest plumbing only; not built, not run on the card

`k7/wfk7_fused_top_v8.v` (v7 with `wf_det_adapter_v4`), `k7/run_vivado_wfk7_fused_v8.tcl` (.bit only if WNS >= 0, WHS >= 0, no unrouted nets; never load a bitstream that failed timing), grid `wfmem_16x8_20261222_1` = `gen_grid_v51.py --loop 0 --loopclk --rmem 0x10` plus the usual flags and kinds. iverilog elaboration of top v8 with this grid and the S-Core top: no error. Card script `tang/wffused_card_v17.py`: the host writes the search template (RAM 0x37), the sink IDs (0x10 + class in the sink table words RAM 0x40 + cell) and EMPTY slots; per batch of N words (U, h N, poll A, Y 2N) it checks every word and sink against the Python model and prints the clocks of first arrivals (searched) and repeats. `--fail` starts class 0 with a bad route to cell 50 on the card (off by default; a failed route run on the real card has not been tried). Its `--selftest` model uses made-up clock numbers (1873/1870) and checks only the script's plumbing, nothing about the hardware.

## #2192 (22 Dec): ROUTE MEMORY on the card PASS: 200 words, bad 0; 4 first arrivals searched, 196 replayed; clocks 1867 against 1870

Vivado build wfmem (Alan, 02:03): 48,134 LUT as logic (16.12 %), 26,964 registers, WNS +1.945, WHS +0.050, 72,814 endpoints, no failing endpoint, "timing met, safe to load". Loaded (SRAM only). Card test (02:08, `wffused_card_v17.py --n 50`, no `--fail`): "ROUTE MEMORY CARD RESULT PASS words=200 bad=0". The host wrote no routes (only the template, the sink IDs, empty slots). Every word reached the sink of the model's class intact. First arrivals (searched): 4 (classes 0, 1, 2 and the reject class), each 1867 clocks; repeats (replayed): 196, all exactly 1870 clocks. Tally against the true class as before (right 50, 50, 48, 34; wrong 0, 0, 1, 6; reject 0, 0, 1, 10) because the seed is fixed. The clock numbers on the card equal those of the fabric simulation (#2188), so the sim predicted the hardware here (a stub S-Core in the sim, the real one on the card: no difference in these clocks). The replay is 3 clocks SLOWER than the search on the card too: route memory gives no speed-up; what it gives is that the grid learns the routes and the host writes none. Cosmetic: the script banner still reads "DETECTOR STREAM LOOP card test" (not renamed from v16); the result line is right. Not tried on the card: a failed stored route (`--fail`, the sim test of #2190 passed).

## #2193 (22 Dec): ROUTE MEMORY FAILURE FALLBACK on the card PASS (`--fail`): 200 words, bad 0

Alan (08:47), fresh load of wfmem (SRAM only), two runs back to back. Plain `wffused_card_v17.py --n 50`: PASS, 200 words, bad 0, 4 searched (1867 clocks), 196 replayed (1870), same as #2192. Then `--fail` (slot of class 0 starts with a bad route to cell 50, not a sink): "ROUTE MEMORY CARD RESULT PASS words=200 bad=0", the same tally and clocks. Why this counts as a real test although the lines look alike: the script stops with FAIL if the loop record is bad or its count is not 50, or if any word or sink differs from the model; the first class-0 word would have hit the bad route, so a working fallback was needed for it to arrive at sink 100 with the record done. So on the real card a failed stored route was detected, cleared and the word delivered by a search, and the loop went on (adapter v4 in the build). Limits: the output does not show the failed attempt itself (the clock counter restarts when the word is redone, so the word shows 1867); only the bad-route-to-a-non-sink kind of failure was tried, not a route that becomes blocked by other traffic.

## #2194 (22 Dec): ROUTE TO THE S-CORE inside the loop (gen_grid_v52 `--scret`); fabric simulation with the REAL S-Core PASS (4 words)

Alan's step 4. I read `wf_sc_adapter_v3.v` and the earlier #2166 test (one stored route pointed at the S-Core input and the host read the answer). The grid already has the adapter's result-ready input `ad_res_i` (autonomous return, #2150 on). `tang/gen_grid_v52.py` = v51 plus `--scret` (needs `--rmem`): when a loop word was delivered to the S-Core input cell (the sink cell found equals `--ports` IN), the grid waits for `ad_res_i` (timeout about 16 M clocks, then bad), copies the return header at RAM 0x36 to RAM 0, runs it as a plain run and takes the S-Core answer word and the answer sink cell as the word's result; the slot of the class keeps cell 113 (route memory unchanged); frame n+i = first(31) | via S-Core(30) | clocks(23:8) | sink cell. Without `--scret` the output equals v51's (diff).

`tang/wfdet_sim_v8.py` (fabric with the REAL S-Core, vscale job answer 2x+1, -DREALSC, about 12 minutes): classes 0, 2, 1, 2; class 2 = the S-Core input cell 113 (its sink ID 0x12 set in its table word), no routes written by the host (only RAM 0x37 template, RAM 0x36 return header, sink IDs). Result: record done, not bad, count 4. Word 0 (class 0): sink 100 intact, 1867 clocks, searched. Word 1 (class 2): sent 0f374f00, delivered 1e6e9e01 = 2x+1, at the answer sink 127, 9518 clocks, searched (so the search by ID also finds the S-Core input cell). Word 2 (class 1): sink 101, searched. Word 3 (class 2, repeat): sent 065b1f00, delivered 0cb63e01 = 2x+1, 9520 clocks, replayed. "S-CORE ROUTE SIM: PASS". So one stream mixes sink destinations and an S-Core job per word. Clocks: an S-Core word takes about 9500 clocks against about 1870 for a sink word in the fabric simulation; this is the simulation's S-Core (not the card).

Not checked: a card build (size and timing after the extra states), the S-Core on the real card inside the loop (job image loaded over its own JTAG, job count 1), a longer stream, an S-Core job that fails or never ends (the timeout path), the stream of 200 words.

## #2195 (22 Dec): CARD BUILD for the S-Core route written (grid wfsc, card script v18; top v8 and tcl v8 unchanged); not built, not run on the card

No new top or Vivado script is needed: top v8 already holds both adapters (S-Core and detector v4); only the grid changes: `wfsc_16x8_20261222_1` = `gen_grid_v52.py --loop 0 --loopclk --rmem 0x10 --scret` with the usual flags and kinds. iverilog elaboration of top v8 with this grid: no error. Card script `tang/wffused_card_v18.py`: as v17 (host writes only the search template RAM 0x37, the S-Core return header RAM 0x36 = ent(16,2,127,1,0), the sink IDs 0x10 + class with class 2 in the table word of cell 113, and empty slots), plus the S-Core job image (vscale, 1 word in, 1 out) written over the S-Core's own JTAG register and read back as in wffused_card_v10, then batches of N words: a class 2 word must come back as 2x+1 of the word sent at sink 127 with the via-S-Core flag; classes 0, 1 and reject as before; prints clocks for S-Core words and sink words. `--fail` as in v17. The selftest model uses made-up clock numbers (9500 / 1870) and checks only the script's plumbing. Note on scope, as Alan asked: the detector here is still the TOY one (12 coded wires, 3 classes, counted weights) and the S-Core job is the toy `2x+1`; the real Hex-N core is plan step 5.

## #2196 (22 Dec): ROUTE TO THE S-CORE inside the loop on the card PASS: 200 words, bad 0; 56 words answered by the S-Core (2x+1)

Vivado build wfsc (Alan, 09:37): 49,535 LUT as logic (16.59 %), 26,998 registers, WNS +0.608, WHS +0.050, 72,789 endpoints, no failing endpoint, "timing met, safe to load". Loaded (SRAM only). Card test (09:42, `wffused_card_v18.py --n 50`): the S-Core job image (96 words) was written over its own JTAG register and read back (version 12, 8 slices); then "S-CORE ROUTE CARD RESULT PASS words=200 bad=0". Every word was checked against the Python model: 56 class 2 words went through the S-Core and came back as 2x+1 of the word sent at the answer sink 127 with the via-S-Core flag; the other 144 words arrived intact at their sinks (right stream 50, 50, 48, 34; wrong 0, 0, 1, 6; reject 0, 0, 1, 10, the same tally as before because the seed is fixed). The host wrote no routes and handled no word. Clocks on the card: S-Core words 9521 to 9526, sink words 1867 to 1870 (searched 1867; the first class 2 word 9521). The simulation gave 9518/9520 and 1867/1870, so the sim predicted the card to within a few clocks. Only the class 2 words show a spread (9521 to 9526): not analysed.

Scope stated plainly: the detector is the toy one (12 coded wires, 3 classes) and the S-Core job is the toy 2x+1; the unit that does real work (Hex-N core, plan step 5) is not in yet. Not tried: an S-Core job that fails or never finishes (the 16 M clock timeout path), a longer stream than 200 words, `--fail` with this build.

## #2197 (22 Dec): SCOPE of the real Hex-N detector (layer 1) in front of the wirefab; scoping only, nothing built

Alan (09:50, 09:52): the detector layer of Hex-N is the part to take, not the upper layers (inference, prediction, the neural design); look at core v9 and see what it needs. I read the headers, ports and some bodies of `hexn_core_v9.v`, `hexn_bank_v9.v`, `hexn_bank_v19.v`, `hexn_cfgbank_v2.v`, and the Hex-N documents HEXN_DETECTOR_ON_BASE_SCOPING_v1 and LAYER_INTERFACES_v1 (not every line of RTL). Result in `s-core/wirefab/WIREFAB_HEXN_DETECTOR_SCOPE_v1.md`. Short: v9 is a byte-command shell around layer 1 (the bank of K detectors with the on-chip trainer, a settings loader, the hold counter) and layer 2 (the store); only the bank and the hold counter are wanted, with the host training and loading the settings through setup frames (ld_start / ld_wp / ld_wn / ld_thr, one detector at a time in order). The wires (18) fit the existing 32-bit frame; the new part is an adapter (window, setup frames, hold counter, key with confidence) and a wirefab change: the stored-route select is 2 bits (4 slots), Hex-N classes are up to 5 bits, and the slots have to move because RAM 0x34 to 0x3F is taken. Size is arithmetic from the October figures only (about 450 LUT per detector). Open: the exact file list, the confidence rule, NC (cells) 0 or 1, which settings to use first. Nothing is built or simulated.

### #2198 (22 Dec): REAL Hex-N detector layer behind a wirefab adapter: `wf_hexn_adapter_v1.v` + unmodified Hex-N clones in `s-core/wirefab/rtl/hexn_l1/`, bench PASS (errs 0, 60 windows, hold 1 and hold 3)

Brought in unmodified from branch Hex-N: hexn_bank_v19, trainbank_v9, sdiv_v1, cfgbank_v2, loader_v1, det_v3, glue_v1, cell_v5, hold_v2 (9 files). New: `rtl/wf_hexn_adapter_v1.v` (same 32-bit frame interface as adapter v4; K=3 detectors, 18 wires, AW 7 for the first test): window frame (type 0) runs the bank (about 45 clocks, in_ready low meanwhile), the answer goes through hexn_hold_v2, then key `{16'd0, conf, class}` and the data frame; NONE = 15; conf = {runner-up burst count, best burst count} (my choice, open). Setup frames: type 1 field 0 = WP, 1 = WN, 2 = THR and commit (one ld_start, detectors in ascending order), 3 = hold length / skip_none / clear. Bench `tang/tb_wf_hexn_adapter_v1.v`: the adapter is compared window by window with a second copy of the same bank and hold driven directly with the same settings (detector k = wires 4k..4k+3, threshold 3). Known windows: 0x0000F gives class 0, 0x000F0 class 1, 0x00F00 class 2, empty window NONE, all-ones window NONE (three-way tie, counts 7/7/7). Result: errs=0 over 60 windows with hold 1 (held classes 0:6 1:2 2:4 NONE:48) and with hold 3 (0:12, NONE:48); n_cfg 10. A first run showed all NONE with errs 0 and was NOT a valid test: I had tied the detectors' rx_flat inputs to zero (they take the window through rx_flat; s_bits only feeds the trainer). Fixed in adapter and bench, then known classes appeared. Not done: the wirefab side (route select wider than 2 bits, slots moved), grid generator v53, simulation through the grid, any build or card run; hold-length and confidence rules still open; only K=3 tested, not 7 or 16 classes.

### #2199 (22 Dec): gen_grid_v53 `--rsel N` (route select up to 4 bits = 16 stored routes) with `--ram10`; simulation PASS on the full 16x8 grid with the real S-Core, same answers and clocks as #2194

`tang/gen_grid_v53.py` = v52 (left as it ran) plus `--rsel N` (2..4, needs --sel; above 2 it needs --ram10). The select, the stored-route slots and the route-memory key use N bits instead of 2: slots are 3 words at RAM 0x40 + 4*sel (0x40..0x7F for 16 classes). Why 0x40: in the 128-cell non-ram10 map the low 256 words are full (tables 0x40+c, sources 0x80+c, headers 0x34..0x3F), but with --ram10 the tables sit at 0x100+c and the sources at 0x200+c, so 0x40..0x7F is free. Also changed: `--loop` now works with --ram10 when --rsel is given (the loop writes the source word at 0x200+cell there); the sink table words must then be written on page 1 (command H 1, byte = cell). With the default `--rsel 2` and no --ram10 the generated text is as v52 (not diffed in this entry; the changes are textual constants only). Sim `tang/wfdet_sim_v9.py` (v8 with `--ram10 --rsel 4`, tables on page 1): 8 words with the real S-Core, classes 0,2,1,2 repeated: PASS, errs 0; first arrivals searched, repeats replayed; clocks 1867 / 1870 at sinks, 9518-9526 through the S-Core, the same as #2194/#2196. Not tested: a class number above 3 (the toy adapter has only classes 0..2 and NONE=3), the full slot range 0x40..0x7F, size and timing of a ram10 card build. The first test with a wide class is the Hex-N adapter (NONE = 15 uses slot 15, the last one). Next: a fused top with wf_hexn_adapter_v1 and a sim with it.

Next entry: #2200.
