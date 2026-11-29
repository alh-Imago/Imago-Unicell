# S-Core to-do list (living file; edit it, tick items off as they are done)

Kept for Alan, who may not come back to a thread for a week or more. The ledger (points/) says what happened and is append-only; this file says what is still to do. Last updated: ledger #1658, 29 Nov 2026. Each tick names the ledger entry that shows it.

## A. Builds on the card (Alan runs these)
- [x] Three hj builds run; all met timing (#1526).
- [x] Sizes and slack recorded, manifests filled (#1526).
- [x] hj4s16u16n1i128 on the card, all correct (#1527)
- [x] hj4s16u16n1i1024 on the card, all correct (#1528)
- [x] hj8s32u32n1i1024 basics, one job and eight jobs on 8 blocks correct (#1529)
- [x] hj8s32u32n1i1024 lw 0 to 4 with --unit-lw 5 correct (#1530)
- [x] Cause of the lw 5 failure found and fixed in simulation: sc_sys_v22 (#1531)
- [x] hk4s16u16n1i1024 and hk8s32u32n1i1024 built, timing met (#1532)
- [x] hk8s32u32n1i1024 on the card: lw 0 to 5 correct, 8 jobs at once at lw 5 (#1533)
- [ ] hk4s16u16n1i1024 on the card (optional; same dispatcher as the 8 x 32 one, #1533)
- [x] Whether v16 to v21 fail the shared-store test (#1588): v20 and v21 do at S 32 from 8 lanes, v16 to v19 pass but have the same hazard in the code. [ ] Optional: a store-spacing sweep on v16 to v19
- [x] (partly) A compute-heavy job on the card: vstress, 5 to 16 million clocks, 8 of 8 correct at lw 0 and lw 5 on hk8s32u32n1i1024 (#1554); [ ] crc32 or a longer compute job (the original wish, to show the fetch fix); the vector ladders are too small (#1527)
- [ ] A program above 128 code words on hj4s16u16n1i1024 (run with `--imem 1024`; the planner defaults to 128, #1528)
- [ ] Make scblocks.py ask the board for the code-store size, as it does for the shared RAM size (new file version; #1528) (first-read test first after load; single job; 16-job set; shared RAM; far RAM; fusion at lw 0..5 for the 32-lane build).
- [ ] Decide whether to card-test a `hi` (grouped arbiter) bitstream (#1491; parked, whole top unsimulated).
- [x] 16 x 16 and 8 x 32 plain builds on the card (#1496 to #1510); fusion build hh4s16u16n1 on the card (#1512).

## B. Design changes
- [x] 32-lane fusion unit, generators make_unit v6 to v9, stand-alone gate passes (#1514).
- [x] Dispatcher sc_sys_v19 (32-lane branch) passes the pool test (#1515).
- [x] Bottleneck found: a unit got one instruction per S clocks (#1516).
- [x] Fix 1, unit steals free code-store clocks: sc_sys_v20 (#1517).
- [x] Code store in block RAM, bigger store possible: sc_sys_v21 (#1518).
- [ ] Whole-top simulation of the hj top (v17) (unsimulated; builds and card are the test so far).
- [ ] Check the host and tools at code-store sizes above 128 words (--imem, plan and compile).
- [ ] Explain why the card's fusion speedups (hh4s16u16n1) kept rising to lw 4 while the v19 pool simulation flattened (#1516 note; may be job mix).
- [ ] Further fetch ideas if needed after the hj results: fetch buffer, second code-store read port (#1516).
- [ ] Expand the RAM side: data RAM per block, far RAM addressing (64K words now, 16-bit far addresses), possibly 512K or DDR3 (Alan: "may need to expand the addressing").
- [ ] Reload cases (program larger than the card, results passed back for another stage): scale tests T9, T10.
- [ ] Open questions: why Vivado puts 4 to 6 thousand LUTs in the host bridge (`br`); why slack falls with size; critical-path reports.
- [ ] Optional: serial status readout to cut `br` LUTs; narrower far-RAM link.

## C. Front end and the user's own builds

- [x] First full manual written, s-core/S_CORE_MANUAL_v1.md (#1550); [ ] Alan reads it through and marks what is wrong or missing; [ ] re-run the chapter 4.4 build commands once to confirm them; [ ] S-Core manual generator of its own (html) if wanted; [ ] interpreter / higher-level language side (later, Alan)

- [x] Large designs in waves: many jobs, huge data set, staged pipeline (#1547, scwaves_v1.py, score_shell_v4.py, scwin_v9.py); [x] `batch batches/waves_demo.score` on the card (#1548, 300 jobs in 7 waves, 3-stage pipeline, all correct); [x] v11 shows no duplicate line (Alan, #1552); [x] used squares after a run, and cores caught running, seen in the browser (Alan, #1555); [ ] live view at PCIe speed (later, new PC and card); [x] `batch batches/compute_heavy.score` run on the card (#1554); [x] the card guard (shell v5) caught a wrong design on the card (#1554); [x] shell v5 / window v13 superseded and seen working (v14 to v20 seen, #1559 to #1571); [ ] cores: which slices ran (needs a long job or a slice-used latch on the card); [ ] a design that really exceeds the card (auto-halving on the card); [ ] stage that reads several jobs / feeds a long job; [ ] per-wave timing summary; [ ] Plan panel during waves; [ ] keep earlier waves' answers on disk if a wave fails

- [x] Batch scripts in shell and window; cores panel as squares (#1541, score_shell_v3.py, scwin_v5.py); [x] batch selector and commands run well in the window (Alan, #1542); [x] v6 flicker fixed (screenshot, #1543); [x] v8 cores panel confirmed in the browser (#1546); [x] `batch batches/ladder6_compare.score` on the card (4 runs, 8 of 8 each, #1543)

- [x] Browser window carries the build store: scwin_v3.py, BUILDS panel with use/load (#1538); [x] seen in a real browser by Alan (#1540, screenshot; layout fixed in scwin_v4.py); [x] load from the window on the card works (window loads seen, #1560 to #1567); [x] layout fixed through v20
- [x] Manifest writer and board profiles (Kintex, Tang Nano 20K), make_manifest_v1.py, targets_v1.json, make_mb_v12.py (#1522).
- [x] Front end: store folder setting (#1534, score_shell_v2.py)
- [x] Front end lists builds, shows what fits on which board, sets blocks/unit-lw/imem from the build (#1534)
- [x] Front end checks the loaded board (slices, code words) against the build and refuses a failed-timing build (#1534); [x] `load` tried on the real card (#1536); [x] `run` through the shell on the card (#1537, two small jobs); [x] eight-job ladder through the shell on the card (#1540, 13.4 times at lw 5); [x] a longer job where the status polls catch cores running (#1554, 110 and 329 ms at lw 0; Alan to say whether the squares showed)
- [x] Label in far RAM and block probe, shell v6 and window v14, fake-card tests (#1556); [x] measured on the card (#1557): low far RAM stores data, probe counts 8, shell load and card ok; [x] reload clears the label, measured (#1558); [x] scwin_v14 seen in the browser (#1559-60: status lines correct, scrolled out of view); [x] scwin_v15 seen in the browser (#1561); [x] `card stamp` and the wrong-build refusal measured (#1562); [x] blocks guard and stamp refusing a different-size build measured on the card; hj link failure traced to a loose header board (#1563); [x] label found empty once (Alan: he had power-cycled the board, which clears the design and label, #1568); [ ] first-ever `card` read failed once after the reseat (unexplained); [x] link check built (#1564: shell v7, window v16, link_check_v1.py); [x] `link_check_v1.py usb` and `ping` tried on the machine (#1565); [x] shell v7 `card` with the header board pulled and reseated (#1566); [x] `run` refused with the header pulled and passing with the link good, measured (#1567); [x] better advice texts and the stale-label wording built (#1568: link_check_v2, shell v9); [x] `card` shows the openocd line on the card (Alan, #1569); [ ] `set openocd PATH` itself (the default was used, only fake-tested); [x] `set loader` tried (session-only, not saved, #1569); [x] settings popout, scwin_v20, found easier by Alan (#1570, #1571); [x] shell idea "close the shell's openocd after each command" dropped (Alan's problem was the PATH choosing another version, #1568); [ ] note: stamp cannot tell hj from hk (same geometry).
- [ ] (awaiting Alan) Decide: extra fields (blocks, unit lanes, units) in the host's 'V' reply (needs a new build) (#1520). The label (#1556) covers existing builds; this is for a hardware-asserted name (also JTAG user code).
- [ ] Add slack, bitstream checksum and git commit to the manifest after a build (#1522).
- [ ] "Design size to Verilog" function for users: size check against board limits, neutral output (Verilog plus file list) for their own toolchain, then load their bitstream (#1519, #1520).
- [ ] Measured sizes still missing for units of 2, 4, 8 lanes (16 and 32 are in); code store cost is in (about 374 LUTs per block at 1,024 words, #1526).
- [x] (withdrawn, #1532) why slack fell with v21: single-build slack at 4 x 16 varies by 3 ns between builds (+0.358 to +3.699), so no cost is shown
- [ ] Get block-RAM counts from the Vivado reports to see whether the code store is in block RAM.
- [ ] Tang Nano 20K: no S-Core pool built for it, so its fit verdict stays "unknown" until one is.

## D. Scale tests and manual (S-Core only)
- [ ] Scale tests T1 to T10, start with T4 and T3 (USAGE_MANUAL_AND_SCALE_TESTS_PLAN_v1.md).
- [ ] Write a NEW manual generator for S-Core_go; do not reuse or edit docs/build_manual.py (UniCell's) (#1524).
- [ ] Manual chapters: programming (job format, limits per build, fusion widths, running examples), setup for a user's own build, front end use. Tables generated from manifests and build reports.
- [ ] Short lineage note: which ideas came from UniCell and Hex-N and which are new (offered, not yet asked for).
- [ ] Keep the S-Core package self-contained (works without the UniCell or Hex-N files).

## F. Language and instruction set (from the manual, #1551; ideas to decide, nothing designed)
- [ ] **Multiply and divide**: the core has none (programs shift and add, as `vgain.s` does; `jobiss.py` refuses them). Decide how to add: a software multiply/divide routine in the code library (host side only, no new build), or hardware in the fusion unit (new build). Measure what a shift-add multiply costs per call first.
- [ ] **Byte and halfword loads and stores** (`lb lh sb sh`): not available, the shared RAM is word-wide; programs for text or packed data must do the shifting themselves. Decide: library helpers, or hardware byte lanes.
- [x] Which RV32I / RV32M / RV32C parts the core runs: the exact list from the RTL, checked by running (#1587, manual 8.5). Still to decide: which parts are WANTED (byte access, divide, high multiply).
- [ ] **Interpreter / higher-level language** (Alan, later): grow the `make` recipe language (more steps, conditions, loops over a window), let it write `from=` pipelines; or a small compiler to the job programs. Decide the scope first; check the Onion archive for prior art.
- [ ] Keep the manual (`S_CORE_MANUAL_v1.md`) in step: when any item here is done, change chapter 8 (rules) and chapter 11 and log it.

## G. Math side and the card's DSP blocks (Alan, 27 Nov 2026; ideas to decide, nothing designed)
Alan: with new builds coming, look at the maths side, perhaps using the FPGA card's own DSP blocks, noting that different cards have different numbers and kinds of them, so the design must read what the board has.
- [x] (partly, #1573; facts in DSP_FACTS_v1.md) DSP blocks per card from vendor pages: Tang Nano 20K 48 x 18x18, Arria 10 GX 660 1,687 blocks; [ ] the XC7K480T's own count (family maximum 1,920 seen); [ ] check the figures against Vivado/vendor reports for our parts; [ ] where the one DSP48E1 in every Kintex build comes from (the cores use none).
- [ ] Prior art to read first (CLAUDE.md rule): UniCell's `mul_dsp` DSP-wrapper cell (docs/gowin_sizing_1036.md decision of 2026-10-08, DSP preferred on FPGA, logic mul is the fallback), `nano/card_fit_v1.py` (reads DSP facts per card from its manifest, never silently degrades to logic), `nano/dsp_latency_v1.py`; search the Onion archive too.
- [x] Alan chose (#1580): memory-mapped first; 1 unit per block to start (later perhaps 1 per fusion core type, minimum 1 per block); software fall back always; design note MUL_UNIT_DESIGN_v1.md; [x] Onion archive checked (nothing prior; a per-card profile with dsp_blocks exists); [x] access cost measured (#1581): 207 clocks (lw 0), 32 (lw 5); multiply through memory 622 and 95 clocks; [ ] Alan to approve the refinement of MUL_UNIT_DESIGN_v2.md (operand stores answered inside the slice); [x] host side, part 1 (#1582): lib_mul32 (software path), jobio_ext_v1.py, header word 7 = unit count, shell v11 reads manifest field mul_units (0 everywhere today); [x] host side, part 2 (#1584): unit version of lib_mul32 chosen at link time from mul_units (not by reading word 7), interpreter model jobiss_v2, score_store_v2; [x] vmul32l on the card with the unit, hm4s16u16n1i1024, 12 of 12 correct (#1585); [x] software vmul32 on the same hm card (#1586): unit 14.1 times (lw 0) and 12.3 times (lw 4) faster per word; [ ] inline multiply access (3 instructions instead of 7) if the per-multiply cost matters; [ ] hm8s32u32n1i1024 build result and card run; [x] RTL sc_sys_v23 (MULU) with the device window, per-slice operand registers and a DSP unit per block, simulated (#1584); [ ] Vivado build of hm4s16u16n1i1024 and hm8s32u32n1i1024 (MUL_UNIT_BUILD_v1.md), timing, card tests; [ ] Alan to approve or reverse the in-slice refinement (built in); [ ] open: mulh in the first unit, divide, which cards first; [x] the one DSP48E1 in every build is the constant multiply in blk_rd_v2.v (#1589); XC7K480T has 1,920 DSP48E1 (web); [ ] can nextpnr-xilinx (open flow) place the pipelined DSP48E1 multiplier: Vivado built it fine, the open flow was not tried
- [ ] Decide the shape (original wording): (a) software shift-add multiply in the code library (no new build; measure its cost per call first, item in F); (b) one shared DSP-backed multiply unit per block or per pool, reached through the fusion unit, multi-cycle result with a ready flag so the latency can differ per card; (c) per-card parameter: number of multiplier units generated from the board profile (`targets_v1.json` gets a `dsp` entry), zero units means the software routine is used.
- [ ] Decide what the host does when a card has no DSP or too few: refuse, or fall back to the software multiply and say so (no silent change, as in nano).
- [ ] Decide the instruction side: RV32M mul/mulh/mulhu and divide (DSP does not divide), plus fixed-point and multiply-accumulate for the maths jobs (dot product, filters, vgain at scale).
- [x] (partly, #1573) Measured on the host reference core: 8-bit shift-add multiply 57 instructions, about 135 to 150 clocks per instruction at lw 0 (older build); [x] measured on the hk card (#1575): 139 clocks per instruction at lw 0, 9 at lw 5; 8-bit multiply 0.16 ms (lw 0), 0.011 ms (lw 5); [x] 32-bit multiply worked out on the reference core: 224 instructions (#1576); [x] 32-bit shift-add multiply measured on the card (#1577): 30,900 clocks at lw 0, 2,010 at lw 5; [ ] lw 1 to 4 if wanted; [ ] how many multiplies the present jobs make (only vgain and one made kind use them).
- Alan's rule for this work (15:14): always keep a fall back (the software multiply stays whatever hardware is added).

## E. Standing rules
- Never write the card's flash; SRAM load only. Never load a bitstream whose timing failed.
- Ledger is append-only; new versions are new files; no secrets in files.
- Later, once the design is stable (Alan, #1612): build picker in the shell (choose card, then blocks and slices from its capacity, write build files and manifest, user starts the build); needs at least two cards in targets_v1.json with a measured S-Core build.
- Alan (#1613): the Tang Nano 20K is the target to test the SMALLER builds with the build picker. Known: fpga/build_tang.sh (open flow: yosys synth_gowin, nextpnr-himbaechel-gowin, gowin_pack) already builds older single-set pools (pool 1 to 9, v5 to v12) for it; the newer dispatchers (sc_sys_v22 to v29), multiply unit and fused units have never been tried for it, and nothing in its fit verdict is measured.
- Tang estimates exist (#1614, tang_synth_estimates_v1.json): synthesis only. Next for the Tang: a top for the current dispatcher (build_tang.sh knows pools up to v12), then place and route and a timing figure.
- Trap cause on the Kintex card (#1616): no shell command reads it (host_sc.py cmd_E is the UART-board path); needed to SEE causes 6 and 7 on hardware. Control for #1616: run hs8_traps.score on hr8s32 (vmis must finish there).
- Cause 7 on the card (#1621): option and program are written (register ... traps, programs/vdevnar.s); hs8_cause7 and the hr control DONE on the card (#1622, #1623).
- host_sc.py CAUSES stops at 5; card_trap_v1.py has 6 and 7 (host_sc.py not changed).
- Build picker: scope written (PICKER_SCOPE_v1.md, #1624); seven decisions for Alan open; Tang top for the current dispatcher is the long pole.
- Several cards on one machine (#1625): target registry, `card` list, `card ID`; stage 0 of the picker scope.
- Several cards (#1626): v15 written; to check on Alan's machine: `card scan` with the real cable, OpenOCD `adapter serial`, openFPGALoader `--ftdi-serial`, two adapters at once; the Tang adapter's USB id (`card scan all`).
- Separate project, not started (Alan, #1626): the MAN FILE DATABASE, all card specs in one file for S-Core, UniCell, Hex-N and later projects (Arria 10 cards owned, no PC yet).
- #1628: which Tang port (if00 / if01) is JTAG and which UART; two adapters at once; `card (id)` switching between two real targets.
- #1630: Tang card answers V (done); run aligned jobs and traps on it; hold violations (44, -0.12 ns) unresolved; a UART host link for Tang targets in the shell; MULU levels and 3 slices on the Tang; code store back into block RAM if a single-port form is found.
- #1631: try `card add tang tang_nano_20k port=<by-id if01>`, `card`, `trap`, a first batch on the Tang; `load` of a Tang .fs through the shell (catalogue entry).
- #1633: run batches/tang_s2_test.score on the Tang; build the Tang at MULU 3 (byte stores, misalignment traps) and see if it fits; one unidentified FAILED 1 in a full test_score_shell_v15 run (not reproduced).
- #1636: Tang multiply from hand-instantiated MULT18X18 (4 x 18x18 + adds), same three register stages as sc_sys_v29; then MULU 3 on the Tang (byte stores, traps).
- #1637: run batches/tang_s2_fusion.score on the Tang (fusion at lw 1).
- #1642-#1646: Kintex picker stages 1 to 3 written (recipe + size estimate + `pick`, shell v18; `build` runner, shell v19, tested with a FAKE Vivado only): first real run done (#1651: reproduces the earlier build exactly); next a larger build and the Gowin side; Tang multiplier from MULT18X18 (#1636); try `load` of a Kintex build through a registered k7 target in v17.
- A 2-lane fusion unit cannot be built (no uc_unit*2 files; #1642); the size estimate has no figure for 4 and 8 lanes (never measured).
- #1654: score_store_v4 fallback letters r and s (builds with no manifest in the store are taken to have no byte loads): needs a score_store_v5 clone; `build tests NAME` in the shell (score_testgen_v1.py is run from a terminal until then); run the hs4s8 batches on the card.
- #1659 to #1670: names table (own name beside the file), fitted estimate (score_pick_v2, shell v20), five small shapes built and tested on the card; open: a fit for 32-lane units (hs2s16u32n1i1024 predicted 43,673 in #1670, build started 20:58, result not yet known), a small build at another level (the level term is still v1's), `build tests NAME` in the shell, the trap cause code, score_store_v5 (fallback letters r and s), the picker report's '2.5 %' bound wrongly shown for 32-lane shapes (#1670), Gowin-side `build`, the MAN-file database project.
- #1672 to #1673: first small 32-lane build measured (39,181 vs 43,673 predicted); score_pick_v3 / shell v21 add the unit-width term; next: build `3 8 32 1 1024 5` (predicted 36,904, written before) as the blind test of the width term; still open: small build at another level, `build tests NAME`, trap cause code, score_store_v5, Gowin-side build, MAN-file database.
- #1675 to #1678: 3 x 8 x 32 measured 37,622 (predicted 36,904, -1.9 %); 5 x 8 x 32 predicted 61,547 (#1677), build started 22:04, result not yet known; then 2 x 24 x 32 (about 53,296 by the picker today; no prediction logged yet) to vary the slice count.
- IDEA (Alan, 29 Nov, #1678; not decided, not checked against the RTL): fuse BLOCKS together. Today fusion is inside one block, so its widest width is the smaller of the block's slices and the unit's lanes, and a 32-lane unit in an 8-slice block cannot be used past 8 wide. If blocks could be fused, a 2 x 24 or 8 x 32 build could act as one very wide processing system, each part held by a block that can already fuse; it could change many of the picker's parameters (what a build can do would depend on the total slices, not the slices per block). First step if taken up: read the block and dispatcher code and report what would have to change (separate code stores, dispatch, each block's own fusion unit are the likely obstacles; a guess from the tests only).
- Smaller version of the same point: `pick` could say when a unit is wider than a block can use ("32 lanes, 8 slices per block: the widest fusion is 8; the other 24 lanes cannot be used"). A picker version change plus a test; no size figure changes. Planned after the 5 x 8 x 32 result is back.
- #1679: 5 x 8 x 32 measured 62,936 (predicted 61,547, -2.2 %). Next: 2 x 24 x 32 (picker 53,304; log the prediction before the build); fix the stale '7 to 11 %' sentence in `pick_report` and add the unit-wider-than-block warning in a new picker version; look into the first `load` after collect failing with 'unable to claim usb device' (twice now, not diagnosed).
- #1681: for the fuse-blocks idea above: FUSION_PLAN.md step F5 already plans it (slice-to-slice link across blocks), but the built design (sc_sys_v29) keeps the carry inside a per-block fusion UNIT; first question to settle: is the dispatcher's reservation of 2^lw slices needed for correctness, or only bookkeeping (then a wide unit in a small block could run wider than its slice count)? Read next: uc_unity32.v, the host width check, far_arb, the block scheduler.
- FIRST EXPERIMENT for the fuse-wider-than-the-block idea (agreed with Alan 29 Nov 22:59, to start next morning; simulation only, no Vivado): clone the dispatcher (sc_sys_v30) so a task that asks for lw wider than the block's slices reserves the whole block and binds the fusion unit at its full width min(lw, ULW); run the existing fused tests at 8 slices per block with a 32-lane unit. Pass: the 'widest fusion = slices per block' limit was bookkeeping. Fail: the failure shows what the reservation protects (RAM, shared store, far_arb). Read first: uc_unity32.v, the host's width check, far_arb, the block scheduler. Caveat: the earlier 32-lane faults (#1530, #1531) showed only on the card, so a simulation pass is not enough alone.
- Also pending: the 2 x 24 x 32 build (predicted 53,304, #1680) was running at 22:48; when done: collect, load, the two batches, commit builds_measured_v1.json.
