# Stream sort without the host in the loop: design (ledger #2179)

Step 2, second form, of `WIREFAB_DETECTOR_FRONT_PLAN_v1.md`. Alan chose option B (the detector tags the word) on 21 Dec, 21:08. DESIGN ONLY: nothing below is built. I read the generator `tang/gen_grid_v48.py` (command decode, the d/e/f/g flow F_D1 to F_D6, the stream engine, the shared buffer) before writing it; items marked UNCHECKED I have not verified.

## What the host does per word today (17.6 ms, #2178)
1. write the data word to source cell 0 (RAM 0x80), 2. write RAM 0 = header "source 0 to detector input (cell 10)", 3. plain run, 4. write RAM 0 = header "detector output (cell 9) to the answer sink 127", 5. `g`: the grid waits for the detector (`ad2_res_i`), runs the key, copies the stored route of the class (key low 2 bits) into RAM 0..2, runs it, 6. the host polls `A` for the record. About eight serial exchanges.

## Option B: the detector hands back two frames
`wf_det_adapter_v3` (new, clone of v2): after a window it offers TWO 32-bit output frames: first the key (as now), then the original input word. A phase bit: a run start (`out_rewind`) restarts the frame that is current; the phase moves to the second frame when the first one's bit 31 has been taken; `res_ready` drops after the second frame's bit 31. So the first run after a window (the key run) reads the key and the next run (the class route) can read the word from the same output source cell 9. The stored routes then have source = cell 9 (`ent(DOUT,2,sink,1,0)`) instead of the payload source cell 2: only table values change, not the grid. Setup frames (type 1) are unchanged and make no output. Frames of type 2..15 give key NONE and then their word.

## The loop in the grid: new command `h n` (0x68, then n as two bytes, 1..256, reply `h 00`)
The host uploads the n data words with `U n` first (the existing shared buffer, frames 0..n-1), writes the config word and the four stored routes, then sends `h n` and polls `A`. For each word i the grid itself does the host's steps:
- H1 read buffer frame i; H2 write it to RAM 0x80 + 0 (the source word); H3 write RAM 0 = the window header; H4 plain run; H5 write RAM 0 = the key header (detector output to the answer sink);
- then the EXISTING flow (waits for `ad2_res_i` as `g` does, F_D1 key run, route copy F_AC1/F_AC2/F_D6, route run F_D4, F_D5): no change in those states except that F_D5, and the failure branch of F_D1, hand control back to the loop when it is on (a flag `h_on`) instead of going to F_IDLE;
- H6 record: write the DELIVERED word (`word_r`) over buffer frame i and the sink cell (`ksel_r`) into frame n + i, count the class, i = i + 1; after the last word set `a_done`, `a_cnt` = words done; STOP at the first window whose key run or route run has status other than 3 (`a_bad`, index kept) as the card tests do.
- The host reads the result with the existing `Y 2n` (frames 0..2n-1 = delivered words, then sink cells): UNCHECKED that `Y` starts at frame 0 and reads n frames in order for n up to 512.
Needs: about eight new states (codes 33 to 40 fit the 6-bit state register), registers `h_on`, `h_i`, `h_n`, a timeout counter for the detector wait, a mux on the buffer port (today `bf_a = uw ? uwa : (sx_busy ? sx_i : ya)`, to be extended with the loop's address, write enable and data; UNCHECKED that the loop's read latency and the BRAM write do not collide with the engine) and the command byte. The stream engine itself (sxs) is NOT used, so its restart-at-frame-0 behaviour does not matter. The host must not send other commands while `h` runs.

## Test plan
1. Unit test of adapter v3 (key then word, phase, back-to-back windows, setup frames, a window while a result is pending is refused as now).
2. Grid simulation (fabric only, stub S-Core, ~25 min): `gen_grid_v49.py` with `h`; a few windows with the real adapter; every word at the sink of its class, delivered word equal to the input word.
3. Card: `wffused_card_v15.py`: upload up to 200 words (four noise levels as v13/v14), `h 200`, poll, `Y 400`, check every word and sink against the model (bad 0) and the tally against the true class; time for the whole `h` to finish divided by n compared with the 17.6 ms of #2178. Predicted time: unknown; the fabric's cost per window (the plain run, the key run, the route run) has not been measured in clocks.

## Risks and what is not known
- The thin margins: setup +2.514 ns and hold +0.017 ns on #2174; a new loop adds logic and the margin may shrink; a build that fails timing is not loaded.
- A frame that never completes (the detector never sees bit 31) would hang the key run: hence the timeout.
- Only the toy detector (3 classes, 12 wires); one word per decision; the S-Core idle.
- The size: expected small (tens to a few hundred LUTs) but NOT measured.
