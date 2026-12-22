# Hex-N layer 1 (the detector) in front of the wirefab: scope v1 (22 Dec 2026, ledger #2197). Scoping only; nothing built.

Alan (22 Dec, 09:50 and 09:52): the part of Hex-N to take is the detector layer; the upper layers (inference, prediction, the neural design) stay out. Start by looking at core v9 and see what it needs. Tags: [file] read in a file of branch Hex-N (only headers, ports and a few bodies were read, not every line), [arith] my arithmetic, [open] undecided or unchecked.

## What core v9 is made of [file]
- `rtl/hexn_core_v9.v`: a byte-command shell (`rx_d/rx_v` in, `tx_d/tx_s` out; COUNT, SETW, FINISH, DUMP, RUN, SETHOLD, RUNHOLD, STORE* ...). The shell is NOT wanted on the wirefab.
- Layer 1 inside it: a bank of K detectors (`LATMOD`, in the card builds `hexn_lattice_hexNN_w18_v18` around `hexn_bank_v19`), settings 18 wires (`NBW 18`), threshold width `AWB 7`, K = `NCLS` (7 by default, 19 built on the Kintex card), the hold counter `hexn_hold_v2`.
- Layer 2 (not wanted): `hexn_store_v5` and the STORE*, REWARD, STOREGOAL commands. Also not wanted: the cells of cell mode (`NCELL`, parameter NC) [open: whether the "offshoots" Alan mentioned are these cells; NC = 0 or 1 in the detector-only use].

## What the detector bank needs [file, bank_v19 ports]
- Inputs: `s_bits` (NB = 18 wires), `run_start`, and for loading `ld_start`, `ld_wp` (NB bits), `ld_wn` (NB bits), `ld_thr` (AW bits), output `ld_busy`: ONE detector's stored settings per load, in detector order 0..K-1 (a shift chain; the loader of `hexn_cfgbank_v2` shifts, so the order matters).
- Run: pulse `run_start`, wait `run_done`; the window is W windows x 2 phases x PL clocks (defaults W = 2, PL = 10: about 40 clocks [arith]); then `ans_valid` and `ans_class` (the class whose detector sent strictly the most output clocks; a tie or silence gives ans_valid = 0), `cnt_flat` (4 bits of output clocks per detector).
- The bank also holds the on-chip TRAINER (`hexn_trainbank_v8`, `hexn_sdiv_v1`, the largest file): Alan's rule is that training is hosted, so the trainer is not used; it stays in the bank module unless a variant without it is made [open: size of the trainer inside the bank].
- Files to bring in (clones, left as they are): `hexn_bank_v19.v` and what it instantiates (`hexn_trainbank_v8`, `hexn_sdiv_v1`, `hexn_cfgbank_v2`, `hexn_det_v2`, `hexn_loader_v1`, the cell modules if NC > 0), and `hexn_hold_v2.v` (26 lines). Exact list to be resolved when building [open].

## What the new adapter has to do (wf_hexn_adapter_v1, not written)
1. Window frame (type 0): the low 18 bits are the wires (they fit the 32-bit frame; no change to the wirefab data path for banks up to about 24 wires). `run_start`, wait `run_done`, then `ans_valid`/`ans_class`; no valid answer = NONE = class 15 [file: LAYER_INTERFACES].
2. Setup frames: the loader needs 18 + 18 + 7 bits per detector, so three frames per detector (wp, wn, thr+commit that pulses `ld_start`), detectors in ascending order; and a frame for the hold length N.
3. The HOLD counter after the answer (`hexn_hold_v2`: the output keeps its last stable answer and changes only after N equal answers in a row; N = 0 or 1 passes everything), state kept between windows.
4. Key frame `{16'd0, conf, class}` then the data frame, as adapter v4; the confidence from `cnt_flat` is [open: best burst against the second best?].
5. The same rules as adapter v4 (a new frame is always taken).

## What changes in the wirefab (generator) [file/arith]
- The stored-route select uses 2 bits of the key (4 slots at RAM 0x20 + 4*sel, three words each). Hex-N classes go to 5 bits (12 used so far, NONE = 15). The route memory needs only ONE word per slot (the loop writes ent(OUT2,2,cell,1,0)), so 16 slots = 16 words, but RAM 0x34 to 0x3F already holds the headers and the return table, so the slots must move [open: to which free words; the RAM is 128 words unless --ram10, and the loop currently refuses --ram10].
- The sink IDs: 0x10 + class works up to the ID width (8 bits).
- The sinks themselves: one sink cell per class (kinds K); a 16 x 8 grid has room.

## Size and timing [arith, not measured]
About 10,100 LUT for hex19 with one cell and about 450 LUT per extra detector (Hex-N October figures) [file: HEXN_DETECTOR_ON_BASE_SCOPING_v1]. For 7 classes the detector is a few thousand LUT; the card build is 49,535 LUT now (16.59 % of 298,600). The build must stay under 80 %.

## Proposed order
1. Bring the needed Hex-N files in as clones; unit bench of the adapter against the bank (a window, a setup load, a hold run), then the same against the Python model of the Hex-N bank [open: `tools/` has Python models of the bank and hold].
2. Widen the route select and move the slots (generator v53), simulate with 4 and with 7 classes.
3. Card build, test with the host-trained settings; compare the answers with the Hex-N model on the same windows.

## Open questions
- Which classes and wires: Alan's own Hex-N bank settings (trained on his data), or the toy patterns first with the real bank?
- NC (cells): 0 for the detector-only use?
- Hold N: set by the host per bank; one hold for the whole stream or one per source?
