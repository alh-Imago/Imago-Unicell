# S-Core file map (ledger #1719, made by make_file_map_v1.py)

For every file family with numbered versions (`name_v<N>.ext`) in `s-core/` (folder `.`) and `s-core/archive/` (folder `archive`): the versions present, the newest, and the first line of the newest. The current line is the shell `score_shell_v30.py` and the window `scwin_v26.py`. FILE_MAP_v1.md (ledger #1608) is the older map.

| folder | family | versions | newest | what the newest says it is |
|---|---|---|---|---|
| . | DSP_FACTS.md | 1 | v1 | DSP blocks and the cost of multiply: facts so far (ledger #1573, 27 Nov 2026) |
| . | FILE_MAP.md | 1,2 | v2 | S-Core file map (ledger #1719, made by make_file_map_v1.py) |
| . | HP_BUILD.md | 1 | v1 | The hp / hq builds: high half, byte and halfword loads, byte stores, timing fix (ledger #1598) |
| . | INTERPRETER_SCOPE.md | 1,2 | v2 | The interpreter system: scoping, version 2 (ledger #1725 and #1736, 1 Dec 2026) |
| . | K7_BUILDS_AND_LOADING.md | 1 | v1 | S-Core on the Kintex-7 card: which build to load, how to build it, how to check it (DRAFT v1, 26 Nov 2026) |
| . | MUL_UNIT_BUILD.md | 1 | v1 | The multiply unit: what was built, and how to build and test it (ledger #1584) |
| . | MUL_UNIT_DESIGN.md | 1,2 | v2 | Memory-mapped multiply unit: design note v2 (ledger #1581, 27 Nov 2026; v1 was ledger #1580 and stays) - a plan for Alan to approve, nothing |
| . | PICKER_SCOPE.md | 1 | v1 | The build picker: scoping (ledger #1624, 29 Nov 2026) |
| . | SHELL.md | 30..33 (4 files) | v33 | The S-Core shell (`score_shell_v33.py`): commands |
| . | S_CORE_MANUAL.md | 1,2 | v2 | The S-Core manual (v2, DRAFT, 1 Dec 2026) |
| . | USAGE_MANUAL_AND_SCALE_TESTS_PLAN.md | 1 | v1 | S-Core: usage manual gap list and scale-test plan (DRAFT v1, 26 Nov 2026) |
| . | WRITEUP.md | 1 | v1 | S-Core: write-up before the larger build (19 Nov 2026, ledger #1424) |
| . | asm_ext.py | 1 | v1 | asm_ext_v1.py - the assembler extension for the byte and halfword instructions (ledger #1598), installed by jobio_ext_v2.install WITHOUT edi |
| . | bigjobs.py | 1 | v1 | bigjobs_v1.py - jobs longer than a build's shared RAM allows: split the data on the host, run the pieces as separate jobs, combine the answe |
| . | bigrun.py | 3 | v3 | bigrun_v3 (ledger #1717): bigrun_v2 (left as it is) on score_shell_v30, and the .score file starts with `clear` after `set imem 256`, so the |
| . | builds_measured.json | 1 | v1 | { |
| . | card_label.py | 1 | v1 | card_label_v1.py - a LABEL in the card's far RAM that says which build the shell loaded, and a PROBE that counts the card's blocks (ledger # |
| . | card_trap.py | 1 | v1 | card_trap_v1.py - read the TRAP CAUSE of the jobs on the card (ledger #1619). |
| . | card_usage.py | 1 | v1 | card_usage_v1.py - read WHICH SLICES A RUN HELD, from the card (ledger #1686). |
| . | cold_test.sh | 1 | v1 | !/bin/sh |
| . | cpi_run.sh | 1 | v1 | !/bin/sh |
| . | curve_run.sh | 1,2 | v2 | !/bin/sh |
| . | divconst.py | 1 | v1 | divconst_v1.py - divide by a constant with ONE multiply and a shift (ledger #1590), for the cores that have no divide. |
| . | estimate_test.sh | 1 | v1 | !/bin/sh |
| . | far_dump.py | 1 | v1 | far_dump_v1.py - READ-ONLY dump of the card's far RAM (no writes of any kind), to compare what two different bitstreams left there after the |
| . | far_ram_check.py | 1 | v1 | far_ram_check_v1.py - write a known pattern into the card's far RAM through the host commands (the same ones scblocks.py uses), read every w |
| . | fit_search_tree.v | 2 | v2 | // fit_search_tree_v2.v - fit_search_tree.v (proven, left as is) with the three values that depend only on the job's width given as inputs:  |
| . | jobcomp.py | 2..5 (4 files) | v5 | jobcomp_v5.py (ledger #1705): jobcomp_v4.compile with the cut rule extended to MIXED batches (jobcomp_v4.py and earlier are left as they are |
| . | jobio_ext.py | 1,2 | v2 | jobio_ext_v2.py (ledger #1598, cloned from jobio_ext_v1.py which stays as it is): install(level, narrow=False): level = the multiply LEVEL ( |
| . | jobiss.py | 2,3 | v3 | jobiss_v3.py (ledger #1598, cloned from jobiss_v2.py which stays as it is) - the same, plus (a) the HIGH half of the product at +12 (multipl |
| . | jobmaker.py | 1,2,3 | v3 | jobmaker_v3.py (ledger #1715): jobmaker_v2.py (left as it is) with the interpreter check of `make` run against a code store of IMEM words (d |
| . | ladder_show.py | 2,3 | v3 | ladder_show_v3.py (ledger #1744): ladder_show_v2.py (left as it is) reading the job file through scbatch_v3, so a program longer than 128 wo |
| . | lengthest.py | 1 | v1 | lengthest_v1: HOST-ONLY estimate of how long a job runs, and a width chooser that uses it (ledger #1411).  No board needed. |
| . | link_check.py | 1,2 | v2 | link_check_v2.py - is the JTAG link to the card sound? (ledger #1564; v2, ledger #1568: advice for the all-ones read, "unable to claim usb d |
| . | made_demo.score | 1 | v1 | Card demo for `make` (ledger #1422).  Start the shell with the card link and read this file: |
| . | made_demo2.score | 1 | v1 | Second card test for `make` (ledger #1424).  Covers what made_demo_v1.score did not: constants too big for a 12-bit immediate (they live in  |
| . | made_demo3.score | 1 | v1 | Third card test (ledger #1429): the new `make` steps and long data in pieces.  Everything is checked against the right answers computed here |
| . | make_curve_jobs.py | 1,2 | v2 | make_curve_jobs_v2.py - job files for the width-curve test (ledger #1397). |
| . | make_file_map.py | 1 | v1 | make_file_map_v1.py (ledger #1719): writes FILE_MAP_v2.md, the map of s-core/ (the folder and, as a separate 'archive' folder column, s-core |
| . | make_manifest.py | 1..7 (7 files) | v7 | make_manifest_v7.py (ledger #1690, cloned from make_manifest_v6.py which stays as it is): level 6 = ht = hs plus fusion wider than the block |
| . | make_sys.py | 16,17 | v17 | make_sys_v17.py - writes sc_sys_v17.v from sc_sys_v16.v (v16 stays as proven)  (ledger #1386, step I3a of FUSION_PLAN.md): NU fusion units p |
| . | make_unit.py | 1..11 (11 files) | v11 | make_unit_v11.py L - writes uc_unity<W>.v (ledger #1608): uc_unitx<W> (left as proven) plus the output dmem_mis = a MISALIGNED HALFWORD load |
| . | matrix.txt | 3 | v3 | workload    cfg(prio,bf)  makespan  critLat  bulkLat  worstWait |
| . | mmio_cost_calc.py | 1,2 | v2 | mmio_cost_calc_v2.py - clone of mmio_cost_calc_v1.py (ledger #1581): the comparison with the software multiply uses ONLY the same width (v1  |
| . | mul32_cost_calc.py | 1 | v1 | mul32_cost_calc_v1.py - turns the four clock counts of batches/mul32_cost.score into the cost of a 32-bit shift-and-add multiply (ledger #15 |
| . | mul_cost_calc.py | 1 | v1 | mul_cost_calc_v1.py - turns the three clock counts of batches/mul_cost.score into the cost of a shift-and-add multiply (ledger #1574). |
| . | mul_unit_cost_calc.py | 1 | v1 | mul_unit_cost_calc_v1.py - turns the clock counts of batches/mul_unit_cost.score into the cost of one multiply WITH the unit (ledger #1584). |
| . | openocd_path.py | 1 | v1 | openocd_path_v1.py - make the shell use ONE named openocd (ledger #1568). |
| . | order_repeat.sh | 1 | v1 | !/bin/sh |
| . | order_test.sh | 1,2 | v2 | !/bin/sh |
| . | pick_recipe.json | 1,2 | v2 | { |
| . | profile_compare.sh | 1 | v1 | !/bin/sh |
| . | profile_matrix.py | 3b,3c | v3c | Whole-octave (coarse) vs half-octave (FINE) duration buckets, v3 simulator, same workloads as profile_matrix_v3b.py. |
| . | sc_calibrate.py | 1 | v1 | sc_calibrate_v1.py - card setup program: measure how this card (this build, this user's setup) speeds up jobs at each width, fit a small |
| . | sc_lane_sel.v | 1 | v1 | // sc_lane_sel: a lane whose controls and data come from EITHER its own slice's control (own_*) OR a block-level controller unit (unit_*), c |
| . | sc_sys.v | 2..30 (29 files) | v30 | // sc_sys_v30.v - sc_sys_v29 (left as proven) with the width a task RESERVES limited to what the block holds (ledger #1689, the first step o |
| . | scbatch.py | 2,3 | v3 | scbatch_v3.py (ledger #1715): scbatch_v2.py (left as it is) with a module setting IMEM (default 128) that is the code store size a program i |
| . | scblocks.py | 2..7 (5 files) | v7 | scblocks_v7.py (ledger #1715): scblocks_v6.py (left as it is) reading jobs through scbatch_v3 (the code store size used when a program is re |
| . | sched_tests.py | 2,3 | v3 | Tests and experiments for sc_sys_v3 (request table + watcher, task table, priority dispatcher). |
| . | score_build.py | 1..4 (4 files) | v4 | score_build_v4.py (ledger #1723): score_build_v3.py (left as it is) importing score_pick_v6.  score_build_v3.py (ledger #1717): score_build_ |
| . | score_names.py | 1 | v1 | score_names_v1.py (ledger #1659): the user's OWN name for a build, and what is known about how it was made, as a table row kept NEXT TO THE  |
| . | score_pick.py | 1..6 (4 files) | v6 | score_pick_v6.py (ledger #1723): score_pick_v5.py (left as it is) with (a) a LEVEL TERM for level 6 (ht), fitted on the two measured one-uni |
| . | score_shell.py | 1..33 (5 files) | v33 | score_shell_v33.py (ledger #1744): score_shell_v32.py (left as it is) with (1) the per-job comparison after a run read through ladder_show_v |
| . | score_store.py | 4 | v4 | score_store_v4.py (ledger #1638, cloned from score_store_v3.py which stays as it is): builds for the Tang Nano 20K (records in tang_builds_v |
| . | score_targets.py | 1 | v1 | score_targets_v1.py - find the cards on this machine and keep a list of TARGETS (ledger #1626, stage 0 of PICKER_SCOPE_v1.md). |
| . | score_testgen.py | 1,2 | v2 | score_testgen_v2.py (ledger #1692): score_testgen_v1.py (left as it is) with level 6 (ht): names parse through score_pick_v4, the manifest i |
| . | scwaves.py | 1 | v1 | scwaves_v1.py - a design too big for one run, split into WAVES (ledger #1547).  Pure host-side functions: no card, no printing. |
| . | scwin.py | 26..29 (4 files) | v29 | scwin_v29.py (ledger #1744): scwin_v28.py (left as it is) on the current shell score_shell_v33 (it ran score_shell_v32): the window gets the |
| . | shared_ram_check.py | 1 | v1 | shared_ram_check_v1.py - look at one block's SHARED data RAM through the host commands M (write) and L (read), the same ones scblocks.py use |
| . | shared_ram_first.py | 1 | v1 | shared_ram_first_v1.py - tells apart "the shared RAM's READ ADDRESS is stuck at word 0" from "the read data only updates ONCE after loading" |
| . | shared_ram_spaced.py | 1 | v1 | shared_ram_spaced_v1.py - the shared-RAM test with every host request sent ON ITS OWN, with a pause after it (ledger #1477).  Writes ONLY th |
| . | shared_ram_walk.py | 1 | v1 | shared_ram_walk_v1.py - find out HOW one block's shared RAM goes wrong (ledger #1477), through the host commands M (write) and L (read).  Wr |
| . | state_test.sh | 1 | v1 | !/bin/sh |
| . | tang_builds.json | 1 | v1 | { |
| . | tang_ping.py | 1 | v1 | tang_ping_v1.py - ask a Tang Nano 20K running sc_top_tang_v2 for its V reply over each serial port (115200 8N1). |
| . | tang_synth_estimates.json | 1 | v1 | { |
| . | targets.json | 1 | v1 | { |
| . | tb_sys.v | 2 | v2 | `timescale 1ns/1ps |
| . | test_bigjobs.py | 1 | v1 | bigjobs_v1 + the shell's `addbig`: long data cut into pieces, the pieces' answers combined.  The combining is checked against the reference  |
| . | test_bigrun.py | 3 | v3 | test_bigrun_v3.py (ledger #1717; test_bigrun_v2.py on bigrun_v3 and score_shell_v30, the `clear` line; test_bigrun_v1.py on bigrun_v2 and sc |
| . | test_calibrate.py | 1 | v1 | sc_calibrate_v1: fit, best width, wrong-answer guard, save/load, and the sweep with a fake card (ledger #1398).  No board.  python3 test_cal |
| . | test_card_label.py | 1 | v1 | test_card_label_v1.py (ledger #1556): the label record and the block probe, on a FAKE card that obeys the rule read from host_bridge_v13.v ( |
| . | test_card_trap.py | 1 | v1 | test_card_trap_v1.py (ledger #1619): the trap scan on a FAKE card (a per-block table of tid -> (cause, address)).  It proves the program log |
| . | test_card_usage.py | 1 | v1 | test_card_usage_v1.py (ledger #1686): the usage read-out on a FAKE card (per-block status and busy counters).  It proves the program logic a |
| . | test_divc.py | 1 | v1 | test_divc_v1.py - divide by a constant with one multiply (ledger #1590): divconst_v1.py and programs/vdivc.s on the host interpreter, with t |
| . | test_fit_equiv.py | 2 | v2 | test_fit_equiv_v2.py (ledger #1594, clone of test_fit_equiv.py) - proves fit_search_tree_v2 (sc_sys_v25, width values given as inputs) and,  |
| . | test_hostext.py | 2 | v2 | test_hostext_v2.py - host side of the high multiply, the byte/half loads and the byte-store unit (ledger #1598): asm_ext_v1.py, jobio_ext_v2 |
| . | test_hubnarrow.py | 3 | v3 | test_hubnarrow_v2.py plus NEWTOP=13 (far RAM as two banks, ledger #1475); v2 left as proven.  test_hubnarrow_v1.py plus NEWTOP=12 (the comma |
| . | test_isa.py | 1 | v1 | test_isa_v1.py - what the S-Core core runs, checked on the RTL (ledger #1587).  Every legal instruction of the core (read from uc_core_v2v.v |
| . | test_jobio_ext.py | 1 | v1 | test_jobio_ext_v1.py - the multiply library and unit count of jobio_ext_v1 (ledger #1582, #1584): software path, unit path (modelled in jobi |
| . | test_jobmaker.py | 1,5 | v5 | test_jobmaker_v5.py (ledger #1717): test_jobmaker_v4.py on the current shell score_shell_v30 (it ran score_shell_v29). test_jobmaker_v4.py ( |
| . | test_ladder.py | 1 | v1 | The ladder of LADDER.md on the host: the job files load, give the answers the guide promises, compile; ladder_show compares a result file; t |
| . | test_lengthest.py | 1 | v1 | lengthest_v1: the host-only length estimate, the dispatcher model and the width chooser (ledger #1411).  No board.  python3 test_lengthest_v |
| . | test_order_crit.py | 1 | v1 | jobcomp_v2: submit order and the critical flag; scblocks --submit-order / --crit (ledger #1406).  No board.  python3 test_order_crit_v1.py |
| . | test_own_examples.py | 1 | v1 | The own-program examples of ledger #1418 (vmin, vxor) on the host: registry checks, the reference interpreter against the Python answers, th |
| . | test_profile_plan.py | 1 | v1 | Per-batch automatic width from a card profile (scblocks --lw auto --profile, ledger #1401).  No board.  python3 test_profile_plan_v1.py |
| . | test_score_build.py | 1,2 | v2 | test_score_build_v2.py (ledger #1645): the Kintex `build` module with a FAKE vivado (a shell script that writes the files a real run leaves, |
| . | test_score_names.py | 1 | v1 | tests for score_names_v1 (ledger #1659): the user's own name is a table row beside the bitstream; the shape name is never changed |
| . | test_score_shell.py | 1..33 (5 files) | v33 | test_score_shell_v33.py (ledger #1744; clone of test_score_shell_v32.py with the shell name and the version changed, the link-check wait set |
| . | test_score_targets.py | 1 | v1 | test_score_targets_v1.py (ledger #1626): the scan on a FAKE /sys and /dev/serial tree, and the target registry.  No card, no USB.  python3 t |
| . | test_score_testgen.py | 1d,5 | v5 | test_score_testgen_v5.py (ledger #1717): test_score_testgen_v4.py on the current shell score_shell_v30 (it ran score_shell_v29). test_score_ |
| . | test_score_waves.py | 4 | v4 | test_score_waves_v4.py (ledger #1717): test_score_waves_v3.py on the current shell score_shell_v30 (it ran score_shell_v29). test_score_wave |
| . | test_scwin.py | 26..29 (4 files) | v29 | test_scwin_v29.py (ledger #1744; clone of test_scwin_v28.py for scwin_v29 on score_shell_v33).  test_scwin_v28.py (ledger #1740; clone of te |
| . | test_sstore_versions.py | 1 | v1 | test_sstore_versions_v1.py - does each dispatcher version lose a shared store when a fused unit stores twice in quick succession?  (ledger # |
| . | uc_core.v | 2..2 (6 files) | v2w | // uc_core_v2w.v - uc_core_v2v plus byte and halfword LOADS (lb lh lbu lhu; ledger #1595): the decode accepts them and two outputs (ld_nar,  |
| . | window_run_big.score | 3 | v3 | Long test run for the window (ledger #1439): 500 heavy jobs in 100 batches |
| . | window_run_medium.score | 3 | v3 | Long test run for the window (ledger #1439): 100 heavy jobs in 20 batches |
| archive | SHELL.md | 2..29 (28 files) | v29 | The S-Core shell (`score_shell_v29.py`): commands |
| archive | bigrun.py | 1,2 | v2 | bigrun_v2 (ledger #1715; clone of bigrun_v1, left as it is): runs on score_shell_v29 and sets the code store to IMEM = 256 words (the made p |
| archive | scblocks.py | 4 | v4 | scblocks_v4.py (ledger #1696): scblocks_v3.py (left as it is) reading jobs through scbatch_v2 (per-job lw 5 allowed).  Nothing else changed. |
| archive | score_pick.py | 2,3 | v3 | score_pick_v3.py (ledger #1673): score_pick_v2.py with a WIDTH TERM in the fit (a 32-lane unit costs about 230 LUTs per block more than a 16 |
| archive | score_shell.py | 2..29 (28 files) | v29 | score_shell_v29.py (ledger #1715): score_shell_v28.py with scbatch_v3 / scblocks_v7: a program (`register`, `make`, a library kind) is check |
| archive | score_store.py | 1,2,3 | v3 | score_store_v3.py (ledger #1598, cloned from score_store_v2.py which stays as it is): the multiply LEVEL from the build name letter when the |
| archive | scwin.py | 2..25 (22 files) | v25 | scwin_v25.py (ledger #1715): scwin_v24.py (left as it is) on the current shell score_shell_v29 (it ran score_shell_v28). scwin_v24.py (ledge |
| archive | test_bigrun.py | 1,2 | v2 | test_bigrun_v2.py (ledger #1715; test_bigrun_v1.py on bigrun_v2 and score_shell_v29, set imem 256 in the file).  bigrun_v1: the long test ru |
| archive | test_hubnarrow.py | 1,2 | v2 | test_hubnarrow_v1.py plus NEWTOP=12 (the command-bus top sc_top_k7_v12 with host_bridge_v13, blk_rd_v2, blk_cmd_v1; ledger #1459) and SHOWE= |
| archive | test_jobmaker.py | 2,3,4 | v4 | test_jobmaker_v4.py (ledger #1715): test_jobmaker_v3.py on the current shell score_shell_v29 (it ran score_shell_v28). jobmaker_v2 (more ope |
| archive | test_score_shell.py | 2..29 (24 files) | v29 | test_score_shell_v29.py (ledger #1715; clone of test_score_shell_v28.py, with the code store check added at the end): score_shell_v29 (clone |
| archive | test_score_testgen.py | 1..4 (6 files) | v4 | test_score_testgen_v4.py (ledger #1715): test_score_testgen_v3.py on the current shell score_shell_v29 (it ran score_shell_v28). test_score_ |
| archive | test_score_waves.py | 1,2,3 | v3 | test_score_waves_v3.py (ledger #1715): test_score_waves_v2.py on the current shell score_shell_v29 (it ran score_shell_v28). score_shell_v29 |
| archive | test_scwin.py | 2..25 (11 files) | v25 | test_scwin_v25.py (ledger #1715): test_scwin_v24.py on the current shell score_shell_v29 (it ran score_shell_v28). scwin_v25.py (clone of te |
| archive | window_run_big.score | 1,2 | v2 | Long test run for the window (ledger #1439): 500 heavy jobs in 100 batches |
| archive | window_run_medium.score | 1,2 | v2 | Long test run for the window (ledger #1439): 100 heavy jobs in 20 batches |
