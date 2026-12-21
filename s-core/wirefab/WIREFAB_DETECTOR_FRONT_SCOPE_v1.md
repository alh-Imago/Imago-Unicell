# Hex-N detector in front of the wirefab: scope (v1, ledger #2169, 21 Dec 2026)

Status: a PLAN. Nothing in it is built or simulated. Tags: [file] read in a file (the Hex-N branch, fetched 21 Dec; files under `docs/hex-n/` and `rtl/` of that branch), [card] seen on a card, [sim] seen in a simulation, [arith] arithmetic from file figures, [open] undecided or unchecked.

## What Alan asked (21 Dec, 12:16 and 12:22)
From the other direction: take the S-Core away, put the Hex-N detector at the front, so incoming data is sorted by the wirefab; for noisy data it should place some of the bits into the correct out streams, "or is the detector doing a similar job?" Then: "scope that out for now, and this I think is where the low byte values may come into play". Reading of the last sentence [open, to confirm with Alan]: the detector's class number is a small value (0 to 11 for the speech and Connect Four work, 5 bits at most) and becomes the LOW BYTE of the key word that the wirefab already uses to pick a route.

## The two jobs are different
- The detector says WHAT the data is: it counts how well the wires that are on fit each class's taught pattern (weights +1, -1, 0; only additions) and names the best class above its threshold, else NONE [file: MODEL_2_DETECTOR_v1]. It works on a whole window of parallel wires (12 to 20 per bank) and is steadied by a hold counter and carry-forward over short gaps. It does not place single bits.
- The wirefab says WHERE the data goes, given a key (card-proven today, #2162, #2165, #2167: the low byte as a sink ID, the low two bits as a stored route).
Together: detector class -> key -> route -> output stream. Noise is handled by the detector's window and hold, not by the wirefab.

## What exists on the Hex-N side [file]
- Layer 1 built on the Tang and the Kintex card; hex19 (19 detectors, 18 wires) passed its self-test over JTAG on the Kintex; about 10,100 LUT placed for hex19 with one cell, about 450 LUT for each extra detector (HEXN_DETECTOR_ON_BASE_SCOPING_v1, figures from October builds).
- The core `rtl/hexn_core_v1.v` (v2 to v9 exist) is a byte-command device: CLEAR 0x01, COUNT 0x02 (train one sample), SETW 0x03, ACCUM 0x04, FINISH 0x05 (thresholds), DUMP 0x07, RUN 0x06 with the wires in two bytes, answer: status (bit 7 answer valid, bits 4..0 the class) then c0..c(K-1), the output clocks each detector gave in the last window. Inside it the bank has `s_bits` (the wires), `run_start`, `ans_valid`, `ans_class` and `cnt_flat` (per detector counts). Teaching is counting, one pass over labelled samples.
- Its JTAG byte bridge `rtl/hexn_jtag_bridge_v1.v` has the chain as a parameter (USER1 by default; the card tests used HEXN_CHAIN = 2). In this design the S-Core is on user register 1 and the wirefab on 2, so a third chain is needed (USER3 or USER4) [open: not tried].
- Which core version is the current layer 1 [open]: the card runs were `hexn_core_v1`; `core_v9` with store v5 ran on the Tang.

## The join, in steps (each is simulated before a card, as for the S-Core)
**Step 1, host in the middle (no new RTL on the grid).** The detector runs on its own JTAG chain. The host trains it (COUNT, SETW, FINISH), sends a window with RUN, reads the class, writes the class into the key word at the wirefab source and arms `f`; the wirefab routes the payload. Proves the sorting idea quickly; the class goes over JTAG both ways, which is the slow part (about 5,500 JTAG scans a second measured on the Kintex for the detector [file]). Needs only the build with a detector core added on its chain [open].

**Step 2, on chip: a detector adapter, port form.** The same pattern as the S-Core adapter (#2149): a sink cell hands each received bit out on a 1-bit port (`wf_sinkp`); the adapter shifts NB bits into the window register, pulses `run_start`, waits for `ans_valid`, and gives the class back through a source cell (`wf_srcp`) as a 32-bit word: low byte = class (NONE gives a value that selects the reject route), the second byte the confidence (see below). That word is the KEY: the autonomous return (`a`) brings it to the key sink and the data-chosen select (`f`, #2166) runs the stored route for that class. The window of data stays in the source RAM of the wirefab (a source word per run) while it is classified, so the stream is not lost.

**Step 3, the reject and the low-confidence route.** No class (NONE) or a confidence below a threshold selects a stored reject route (a plain sink), as the unknown ID did (#2164, #2165: status 0, no word delivered). Confidence from the burst length c of the winning detector, or the difference to the second best [open: which, and the figures for a window of bits].

**Step 4, bits placed in the right out streams.** If the aim is to split a noisy stream bit by bit among streams, one decision per window is too coarse. Options [open, not designed]: (a) one detector per output stream, each gating a bit onto its own route (the wirefab then only carries the held routes); (b) a faster per-bit steer from the detector output to the held routes; (c) windows short enough that "one decision per window" is fine. The cost of a decision today is a route set-up of a few hundred clocks per select (the run that sets up a route), then a held route carries any number of words (#2165: 32 words).

## What changes in the wirefab
- Key and route table: the class is up to 5 bits (32 values; 12 used so far), but the stored-route select (`f`) uses 2 bits (4 routes, RAM 0x20 + 4*sel, three words each). 16 or 32 routes need 48 or 96 words; where they live depends on the RAM map [open: the RAM is 1024 words with a page register; the cell tables (0x40 + cell) and source words (0x80 + cell) already use much of the first page, and the return table is at 0x38; the route table probably goes to another page: to be read from the generator before choosing].
- A detector port pair (sink for the window bits, source for the class word) as two more `--ports` cells, and the adapter, a new RTL file with a bench; no change in the cells.
- The key source would be the adapter's source cell instead of the host-written RAM word.

## Size and timing [arith, not measured]
Today's grid + S-Core build (wfroute): 47,732 LUT (15.99 %), setup +1.465 ns, hold +0.015 ns (#2167). Removing the S-Core frees about 28,500 LUT [file: scope v1, measured separately]; adding hex19 costs about 10,100 LUT. So a wirefab + detector build is about 30,000 to 40,000 LUT, far under 80 % of the 298,600 of the Kintex. Timing of the joined design is not known (the margins above are the S-Core build's). The S-Core could stay in the same build if wanted (about 58,000 LUT, 19 %).

## Tests to design (not run)
1. Host-in-the-middle with a toy detector (two or three classes, taught from samples, noisy windows): classes 0, 1, 2, NONE route to four different sinks; a reject count for the noisy windows.
2. The same with the adapter on chip, in the iverilog bench with the real hexn core, then on the Kintex.
3. Noise sweep: the fraction of windows sorted correctly against the fraction of flipped bits, with the Hex-N model's own accuracy as the reference (82 to 86 % of the template-rule ceiling on the Tang's held-out data [file]); the wirefab must not lower it.

## Open questions for Alan
1. Is "low byte" the class number as the key (as read above), or something else?
2. Noisy data: whole windows sorted (steps 1 to 3), or single bits placed in streams (step 4)?
3. Which detector version and size to start with (the toy bank of a few classes, or hex19 / the speech chain)?
4. Keep the S-Core in the same build, or a wirefab + detector build only?
