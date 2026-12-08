# S-Core file map (ledger #1719, made by make_file_map_v1.py)

For every file family with numbered versions (`name_v<N>.ext`) in `s-core/` (folder `.`) and `s-core/archive/` (folder `archive`): the versions present, the newest, and the first line of the newest. The current line is the shell `score_shell_v30.py` and the window `scwin_v26.py`. FILE_MAP_v1.md (ledger #1608) is the older map.

| folder | family | versions | newest | what the newest says it is |
|---|---|---|---|---|
| . | DSP_FACTS.md | 1 | v1 | DSP blocks and the cost of multiply: facts so far (ledger #1573, 27 Nov 2026) |
| . | FILE_MAP.md | 1,2 | v2 | S-Core file map (ledger #1719, made by make_file_map_v1.py) |
| . | HP_BUILD.md | 1 | v1 | The hp / hq builds: high half, byte and halfword loads, byte stores, timing fix (ledger #1598) |
| . | IMPORT_GUIDE.md | 1 | v1 | The import guide (v1, 8 Dec 2026) |
| . | INTERPRETER_SCOPE.md | 2 | v2 | The interpreter system: scoping, version 2 (ledger #1725 and #1736, 1 Dec 2026) |
| . | K7_BUILDS_AND_LOADING.md | 1 | v1 | S-Core on the Kintex-7 card: which build to load, how to build it, how to check it (DRAFT v1, 26 Nov 2026) |
| . | MUL_UNIT_BUILD.md | 1 | v1 | The multiply unit: what was built, and how to build and test it (ledger #1584) |
| . | MUL_UNIT_DESIGN.md | 2 | v2 | Memory-mapped multiply unit: design note v2 (ledger #1581, 27 Nov 2026; v1 was ledger #1580 and stays) - a plan for Alan to approve, nothing |
| . | PICKER_SCOPE.md | 1 | v1 | The build picker: scoping (ledger #1624, 29 Nov 2026) |
| . | SHELL.md | 30..49 (13 files) | v49 | The S-Core shell (`score_shell_v49.py`): commands |
| . | S_CORE_MANUAL.md | 4 | v4 | The S-Core manual (v4, DRAFT, 8 Dec 2026) |
| . | UNMIX_FLOW_GUIDE.md | 1 | v1 | The unmixing flow: how it was built, every command and flag, and how to reuse it (v1, 7 Dec 2026) |
| . | USAGE_MANUAL_AND_SCALE_TESTS_PLAN.md | 1 | v1 | S-Core: usage manual gap list and scale-test plan (DRAFT v1, 26 Nov 2026) |
| . | WRITEUP.md | 1 | v1 | S-Core: write-up before the larger build (19 Nov 2026, ledger #1424) |
| . | asm_ext.py | 1 | v1 | asm_ext_v1.py - the assembler extension for the byte and halfword instructions (ledger #1598), installed by jobio_ext_v2.install WITHOUT edi |
| . | bigjobs.py | 1 | v1 | bigjobs_v1.py - jobs longer than a build's shared RAM allows: split the data on the host, run the pieces as separate jobs, combine the answe |
| . | bigrun.py | 3 | v3 | bigrun_v3 (ledger #1717): bigrun_v2 (left as it is) on score_shell_v30, and the .score file starts with `clear` after `set imem 256`, so the |
| . | blockflow.py | 1 | v1 | blockflow_v1.py (ledger #1853): host control of several blocks at once -- the SOFTWARE side of block-to-block work. |
| . | build_score_manual.py | 1 | v1 | build_score_manual_v1.py (ledger #1920): bakes the S-Core documents into ONE self-contained web page, s-core/score_manual_v1.html (the S-Cor |
| . | builds_measured.json | 1 | v1 | { |
| . | card_label.py | 1 | v1 | card_label_v1.py - a LABEL in the card's far RAM that says which build the shell loaded, and a PROBE that counts the card's blocks (ledger # |
| . | card_trap.py | 1 | v1 | card_trap_v1.py - read the TRAP CAUSE of the jobs on the card (ledger #1619). |
| . | card_usage.py | 1,2 | v2 | card_usage_v2.py (ledger #1813) - card_usage_v1.py (left as proven) plus the dispatcher's launch_err counter, block by block.  A launch whos |
| . | cold_test.sh | 1 | v1 | !/bin/sh |
| . | compare_import.py | 1 | v1 | compare_import_v1.py (ledger #1916): does the shell's `import pxrd_4_21_v1 FOLDER save FILE.npz` give the same 64-point patterns as unmix_im |
| . | cpi_run.sh | 1 | v1 | !/bin/sh |
| . | crc_files.py | 3..10 (8 files) | v10 | crc_files_v10.py (ledger #1847): crc_files_v9 (left as it is) with the timing probe wrapping scblocks_v9 and the default shell score_shell_v |
| . | crc_profile.py | 1 | v1 | crc_profile_v1.py (ledger #1848): where does the Python time of the add+checks phase go, and why is round 1 about 2 s slower than rounds 2 a |
| . | curve_run.sh | 1,2 | v2 | !/bin/sh |
| . | divconst.py | 1 | v1 | divconst_v1.py - divide by a constant with ONE multiply and a shift (ledger #1590), for the cores that have no divide. |
| . | estimate_test.sh | 1 | v1 | !/bin/sh |
| . | far_dump.py | 1 | v1 | far_dump_v1.py - READ-ONLY dump of the card's far RAM (no writes of any kind), to compare what two different bitstreams left there after the |
| . | far_ram_check.py | 1 | v1 | far_ram_check_v1.py - write a known pattern into the card's far RAM through the host commands (the same ones scblocks.py uses), read every w |
| . | fit_search_tree.v | 2 | v2 | // fit_search_tree_v2.v - fit_search_tree.v (proven, left as is) with the three values that depend only on the job's width given as inputs:  |
| . | flow_card.py | 1 | v1 | flow_card_v1.py (ledger #1853): blockflow_v1 on the card: a DIAMOND of four blocks with data only, no jobs. |
| . | handoff.py | 1 | v1 | handoff_v1.py (ledger #1852): can one block hand data to ANOTHER block with the host carrying only commands, not the data? |
| . | import_engine.py | 1 | v1 | import_engine_v1.py (ledger #1901): the import recipe engine.  A RECIPE turns a table in a file (csv, .xy, text, or the raw bytes of a file) |
| . | import_shell.py | 1,2 | v2 | import_shell_v2.py (ledger #1908; v1 left as it is, with one change: a data file or folder that is not there is named: "cannot read X: no su |
| . | jobcomp.py | 2..5 (4 files) | v5 | jobcomp_v5.py (ledger #1705): jobcomp_v4.compile with the cut rule extended to MIXED batches (jobcomp_v4.py and earlier are left as they are |
| . | jobio_ext.py | 1,2 | v2 | jobio_ext_v2.py (ledger #1598, cloned from jobio_ext_v1.py which stays as it is): install(level, narrow=False): level = the multiply LEVEL ( |
| . | jobiss.py | 2,3 | v3 | jobiss_v3.py (ledger #1598, cloned from jobiss_v2.py which stays as it is) - the same, plus (a) the HIGH half of the product at +12 (multipl |
| . | jobmaker.py | 1,2,3 | v3 | jobmaker_v3.py (ledger #1715): jobmaker_v2.py (left as it is) with the interpreter check of `make` run against a code store of IMEM words (d |
| . | jtag_rate.py | 2 | v2 | jtag_rate_v2.py (ledger #1828): jtag_rate_v1.py (left as it is) with the scan window of the build on the card: --k BYTES (default: SCORE_JTA |
| . | jtagport.py | 2,3 | v3 | jtagport_v3.py (ledger #1839): jtagport_v2.py (left as it is) with the host's own work per scan made cheaper, the bytes on the wire and the  |
| . | ladder_show.py | 2,3 | v3 | ladder_show_v3.py (ledger #1744): ladder_show_v2.py (left as it is) reading the job file through scbatch_v3, so a program longer than 128 wo |
| . | lengthest.py | 1 | v1 | lengthest_v1: HOST-ONLY estimate of how long a job runs, and a width chooser that uses it (ledger #1411).  No board needed. |
| . | link_check.py | 2 | v2 | link_check_v2.py - is the JTAG link to the card sound? (ledger #1564; v2, ledger #1568: advice for the all-ones read, "unable to claim usb d |
| . | looprun.py | 2 | v2 | looprun_v2.py (ledger #1757): looprun_v1.py (left as it is) with the wording of the stop reasons fixed ("1 round", not "1 rounds"); nothing  |
| . | made_demo.score | 1 | v1 | Card demo for `make` (ledger #1422).  Start the shell with the card link and read this file: |
| . | made_demo2.score | 1 | v1 | Second card test for `make` (ledger #1424).  Covers what made_demo_v1.score did not: constants too big for a 12-bit immediate (they live in  |
| . | made_demo3.score | 1 | v1 | Third card test (ledger #1429): the new `make` steps and long data in pieces.  Everything is checked against the right answers computed here |
| . | make_curve_jobs.py | 1,2 | v2 | make_curve_jobs_v2.py - job files for the width-curve test (ledger #1397). |
| . | make_file_map.py | 1 | v1 | make_file_map_v1.py (ledger #1719): writes FILE_MAP_v2.md, the map of s-core/ (the folder and, as a separate 'archive' folder column, s-core |
| . | make_manifest.py | 1..7 (7 files) | v7 | make_manifest_v7.py (ledger #1690, cloned from make_manifest_v6.py which stays as it is): level 6 = ht = hs plus fusion wider than the block |
| . | make_sys.py | 17 | v17 | make_sys_v17.py - writes sc_sys_v17.v from sc_sys_v16.v (v16 stays as proven)  (ledger #1386, step I3a of FUSION_PLAN.md): NU fusion units p |
| . | make_unit.py | 11 | v11 | make_unit_v11.py L - writes uc_unity<W>.v (ledger #1608): uc_unitx<W> (left as proven) plus the output dmem_mis = a MISALIGNED HALFWORD load |
| . | matrix.txt | 3 | v3 | workload    cfg(prio,bf)  makespan  critLat  bulkLat  worstWait |
| . | matrix_big.py | 2 | v2 | matrix_big_v2.py (ledger #1863): matrix_big_v1 (left as it was) that also times the PHASES of every run, with the probe of crc_files_v10 (wr |
| . | matrix_test.py | 3 | v3 | matrix_test_v3.py (ledger #1858): matrix_test_v2 (left as it was) that also reads a run the shell split into WAVES.  Why: with 15x15 tiles ( |
| . | mmio_cost_calc.py | 1,2 | v2 | mmio_cost_calc_v2.py - clone of mmio_cost_calc_v1.py (ledger #1581): the comparison with the software multiply uses ONLY the same width (v1  |
| . | mul32_cost_calc.py | 1 | v1 | mul32_cost_calc_v1.py - turns the four clock counts of batches/mul32_cost.score into the cost of a 32-bit shift-and-add multiply (ledger #15 |
| . | mul_cost_calc.py | 1 | v1 | mul_cost_calc_v1.py - turns the three clock counts of batches/mul_cost.score into the cost of a shift-and-add multiply (ledger #1574). |
| . | mul_unit_cost_calc.py | 1 | v1 | mul_unit_cost_calc_v1.py - turns the clock counts of batches/mul_unit_cost.score into the cost of one multiply WITH the unit (ledger #1584). |
| . | openocd_path.py | 1 | v1 | openocd_path_v1.py - make the shell use ONE named openocd (ledger #1568). |
| . | order_repeat.sh | 1 | v1 | !/bin/sh |
| . | order_test.sh | 2 | v2 | !/bin/sh |
| . | panel_matrix.py | 1,2 | v2 | panel_matrix_v2.py (ledger #1869): panel_matrix_v1.py (left as it is, proven on the card in #1868) that knows the WAIT LIMIT of the sequence |
| . | pick_recipe.json | 1,2 | v2 | { |
| . | profile_compare.sh | 1 | v1 | !/bin/sh |
| . | profile_matrix.py | 3c | v3c | Whole-octave (coarse) vs half-octave (FINE) duration buckets, v3 simulator, same workloads as profile_matrix_v3b.py. |
| . | ram_kept.py | 1,2,3 | v3 | ram_kept_v3.py (ledger #1852): ram_kept_v2.py (left as it was) with the copy window `D` set again for every block before each shared-RAM sna |
| . | retire_old_versions.py | 1 | v1 | retire_old_versions_v1.py (ledger #1921): finds the superseded numbered files in s-core/ that can be moved to s-core/archive/ without breaki |
| . | sc_calibrate.py | 1 | v1 | sc_calibrate_v1.py - card setup program: measure how this card (this build, this user's setup) speeds up jobs at each width, fit a small |
| . | sc_lane_sel.v | 1 | v1 | // sc_lane_sel: a lane whose controls and data come from EITHER its own slice's control (own_*) OR a block-level controller unit (unit_*), c |
| . | sc_sys.v | 2..31 (30 files) | v31 | // sc_sys_v31.v - sc_sys_v30 (left as proven) with the SHARED-WINDOW CHECKS rewritten so that the shared RAM may be as large as 2^(SHL-1) wo |
| . | scale_link.py | 1 | v1 | scale_link_v1.py (ledger #1765): how the scale tests (scale_t3_v3.py, scale_t4_v3.py) open the card.  Two things the first card runs of #176 |
| . | scale_t10.py | 1,2 | v2 | scale_t10_v2 (ledger #1905): scale_t10_v1.py (left as it is) with the SHELL NAMED: --shell (default score_shell_v48). v1 drove score_shell_v |
| . | scale_t1_t2.py | 3,4,5 | v5 | scale_t1_t2_v5.py (ledger #1827): scale_t1_t2_v4.py (left as it is) with a `--shell` option (default score_shell_v41): v4's rig starts score |
| . | scale_t3.py | 3 | v3 | scale_t3_v3.py (ledger #1765): scale_t3_v2.py (left as it is) after Alan's second card session (#1764 and #1765): v3 opens the card through  |
| . | scale_t3_whole.py | 1 | v1 | scale_t3_whole_v1.py (ledger #1768): the T3 whole-range pass (no two far RAM addresses share a cell), rebuilt so that a dropped link costs o |
| . | scale_t4.py | 3 | v3 | scale_t4_v3.py (ledger #1765): scale_t4_v2.py (left as it is) after Alan's second card run, which also gave no result: the card still held r |
| . | scale_t5_t6.py | 2..7 (4 files) | v7 | scale_t5_t6_v7.py (ledger #1827): scale_t5_t6_v6.py (left as it is) with the window limit raised from 4096 to 8192 words (the d8192 build, s |
| . | scale_t7.py | 2,3 | v3 | scale_t7_v3.py (ledger #1906): scale_t7_v2.py (left as it is) with the SHELL NAMED (--shell, default score_shell_v48), the rig scale_t1_t2_v |
| . | scale_t8.py | 1,2 | v2 | scale_t8_v2 (ledger #1905): scale_t8_v1.py (left as it is) with the SHELL NAMED: --shell (default score_shell_v48). v1 drove score_shell_v37 |
| . | scale_t9.py | 1,2 | v2 | scale_t9_v2 (ledger #1905): scale_t9_v1.py (left as it is) with the SHELL NAMED: --shell (default score_shell_v48). v1 drove score_shell_v37 |
| . | scan_distance.py | 1 | v1 | scan_distance_v1.py (ledger #1917): how alike are scans?  Usage:  python3 scan_distance_v1.py FILE.npz FRAGMENT [FRAGMENT ...] |
| . | scbatch.py | 2,3 | v3 | scbatch_v3.py (ledger #1715): scbatch_v2.py (left as it is) with a module setting IMEM (default 128) that is the code store size a program i |
| . | scblocks.py | 2..9 (7 files) | v9 | scblocks_v9.py (ledger #1847): scblocks_v8.py (left as it is) with the two fixed waits of a run set by the environment: SCORE_RESET_WAIT (se |
| . | sched_tests.py | 2,3 | v3 | Tests and experiments for sc_sys_v3 (request table + watcher, task table, priority dispatcher). |
| . | score_build.py | 1..9 (8 files) | v9 | score_build_v9.py (ledger #1846): score_build_v8.py (left as proven) generating the test batches of a collected build with score_testgen_v4  |
| . | score_manual.html | 1 | v1 | <!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>S-Core manual</title><meta name="viewport" content="width=device-width,ini |
| . | score_names.py | 1,2,3 | v3 | score_names_v3.py (ledger #1828): score_names_v2.py (left as proven) importing score_pick_v10 and score_store_v6 (build names with a j<JK> p |
| . | score_pick.py | 1..10 (8 files) | v10 | score_pick_v9.py (ledger #1814): score_pick_v8.py (left as proven) with the shared RAM limit raised from 4096 to 8192 words (level 6 only ab |
| . | score_shell.py | 1..49 (14 files) | v49 | score_shell_v49.py (ledger #1908): score_shell_v48.py (left as proven) with four plain-words fixes found on 7 Dec (#1905 to #1907) and nothi |
| . | score_store.py | 4,5,6 | v6 | score_store_v6.py (ledger #1828): score_store_v5.py (left as it is) with the JTAG scan window: the build name may end in j<JK> after any d<D |
| . | score_targets.py | 1 | v1 | score_targets_v1.py - find the cards on this machine and keep a list of TARGETS (ledger #1626, stage 0 of PICKER_SCOPE_v1.md). |
| . | score_testgen.py | 1..4 (4 files) | v4 | score_testgen_v4.py (ledger #1832): score_testgen_v3.py (left as it is) importing score_pick_v10, so a build name may also end in j<K> (the  |
| . | scwaves.py | 1 | v1 | scwaves_v1.py - a design too big for one run, split into WAVES (ledger #1547).  Pure host-side functions: no card, no printing. |
| . | scwin.py | 26,38 | v38 | scwin_v38.py (ledger #1908): scwin_v37.py (left as it is) on shell score_shell_v49 (the `import` command of v48, the wrong-window hint, SCOR |
| . | shared_ram_check.py | 1 | v1 | shared_ram_check_v1.py - look at one block's SHARED data RAM through the host commands M (write) and L (read), the same ones scblocks.py use |
| . | shared_ram_first.py | 1 | v1 | shared_ram_first_v1.py - tells apart "the shared RAM's READ ADDRESS is stuck at word 0" from "the read data only updates ONCE after loading" |
| . | shared_ram_spaced.py | 1 | v1 | shared_ram_spaced_v1.py - the shared-RAM test with every host request sent ON ITS OWN, with a pause after it (ledger #1477).  Writes ONLY th |
| . | shared_ram_walk.py | 1 | v1 | shared_ram_walk_v1.py - find out HOW one block's shared RAM goes wrong (ledger #1477), through the host commands M (write) and L (read).  Wr |
| . | sim_card.py | 1,2,3 | v3 | sim_card_v3.py (ledger #1869): sim_card_v2.py (left as it is) with the WAIT TIMEOUT of the sequencer (batch_seq.v: a 16-bit count of 1,024-c |
| . | sleep_sweep.py | 1 | v1 | sleep_sweep_v1.py (ledger #1847): how short can the fixed waits of a run be?  Runs crc_files_v10 on the card for a list of wait settings, fr |
| . | state_test.sh | 1 | v1 | !/bin/sh |
| . | tang_builds.json | 1 | v1 | { |
| . | tang_ping.py | 1 | v1 | tang_ping_v1.py - ask a Tang Nano 20K running sc_top_tang_v2 for its V reply over each serial port (115200 8N1). |
| . | tang_synth_estimates.json | 1 | v1 | { |
| . | targets.json | 1 | v1 | { |
| . | tb_sys.v | 2 | v2 | `timescale 1ns/1ps |
| . | test_bigjobs.py | 1 | v1 | bigjobs_v1 + the shell's `addbig`: long data cut into pieces, the pieces' answers combined.  The combining is checked against the reference  |
| . | test_bigrun.py | 3 | v3 | test_bigrun_v3.py (ledger #1717; test_bigrun_v2.py on bigrun_v3 and score_shell_v30, the `clear` line; test_bigrun_v1.py on bigrun_v2 and sc |
| . | test_blockflow.py | 1 | v1 | test_blockflow_v1.py (ledger #1853): blockflow_v1 offline against sim_card_v1 (a sequencer per block that finishes a script only after it ha |
| . | test_bridge_rate.py | 1 | v1 | test_bridge_rate_v1.py (ledger #1824): jtag_link_v2 feeding the real host_bridge_v13 with a stream of 'M' word writes (fpga/tb_bridge_rate_v |
| . | test_build_score_manual.py | 1 | v1 | test_build_score_manual_v1.py (ledger #1920): the S-Core manual generator.  Checks: it builds into a temporary file, every document in SECTI |
| . | test_calibrate.py | 1 | v1 | sc_calibrate_v1: fit, best width, wrong-answer guard, save/load, and the sweep with a fake card (ledger #1398).  No board.  python3 test_cal |
| . | test_card_label.py | 1 | v1 | test_card_label_v1.py (ledger #1556): the label record and the block probe, on a FAKE card that obeys the rule read from host_bridge_v13.v ( |
| . | test_card_trap.py | 1 | v1 | test_card_trap_v1.py (ledger #1619): the trap scan on a FAKE card (a per-block table of tid -> (cause, address)).  It proves the program log |
| . | test_card_usage.py | 2 | v2 | test_card_usage_v2.py (ledger #1813; v1 test plus the launch_err line): the usage read-out on a FAKE card (per-block status and busy counter |
| . | test_crc_files.py | 9 | v9 | test_crc_files_v9.py (ledger #1846): the NO ANSWER error keeps the whole tail (1,500 characters) of the failed run; runs that work are untou |
| . | test_crc_profile.py | 1 | v1 | test_crc_profile_v1.py (ledger #1848): the profile hook starts at round_start, stops at load_start, keeps one profile per round, and the rep |
| . | test_divc.py | 1 | v1 | test_divc_v1.py - divide by a constant with one multiply (ledger #1590): divconst_v1.py and programs/vdivc.s on the host interpreter, with t |
| . | test_dsh_harness.py | 2 | v2 | test_dsh_harness_v2.py (ledger #1814): test_dsh_harness_v1.py (left as proven) for the v24 chain (sc_top_k7_v24, sc_block_v12, sc_sys_v31).  |
| . | test_dsh_sim.py | 2 | v2 | test_dsh_sim_v2.py (ledger #1814; test_dsh_sim_v1 on the v24 chain, DSH up to 8192; ledger #1794): jobs with BIG windows (more than 256 shar |
| . | test_fit_equiv.py | 2 | v2 | test_fit_equiv_v2.py (ledger #1594, clone of test_fit_equiv.py) - proves fit_search_tree_v2 (sc_sys_v25, width values given as inputs) and,  |
| . | test_flow_card.py | 1 | v1 | test_flow_card_v1.py (ledger #1853): flow_card_v1 offline against sim_card_v1. |
| . | test_handoff.py | 1 | v1 | test_handoff_v1.py (ledger #1852): handoff_v1 offline, against a stand-in bridge that has one far RAM, a shared RAM and a copy window per bl |
| . | test_hostext.py | 2 | v2 | test_hostext_v2.py - host side of the high multiply, the byte/half loads and the byte-store unit (ledger #1598): asm_ext_v1.py, jobio_ext_v2 |
| . | test_hubnarrow.py | 3 | v3 | test_hubnarrow_v2.py plus NEWTOP=13 (far RAM as two banks, ledger #1475); v2 left as proven.  test_hubnarrow_v1.py plus NEWTOP=12 (the comma |
| . | test_import_editor.py | 1 | v1 | test_import_editor_v1.py (ledger #1904): the import editor page (editor/import_editor_v1.html).  The page's CORE (state -> recipe JSON, and  |
| . | test_import_engine.py | 1 | v1 | test_import_engine_v1.py (ledger #1901): import_engine_v1: the PXRD recipe gives exactly unmix_import_v1's numbers; layouts; word steps equa |
| . | test_isa.py | 1 | v1 | test_isa_v1.py - what the S-Core core runs, checked on the RTL (ledger #1587).  Every legal instruction of the core (read from uc_core_v2v.v |
| . | test_job_editor.js | 2 | v2 | // test_job_editor_v2.js: runs the page's script in node with a stub page and checks build() (ledger #1751).  usage: node test_job_editor_v2 |
| . | test_jobio_ext.py | 1 | v1 | test_jobio_ext_v1.py - the multiply library and unit count of jobio_ext_v1 (ledger #1582, #1584): software path, unit path (modelled in jobi |
| . | test_jobmaker.py | 5 | v5 | test_jobmaker_v5.py (ledger #1717): test_jobmaker_v4.py on the current shell score_shell_v30 (it ran score_shell_v29). test_jobmaker_v4.py ( |
| . | test_jtag_link_k.py | 1 | v1 | test_jtag_link_k_v1.py (ledger #1824): jtag_link_v2 with a bigger window K, a smaller RXGAP and a bigger FIFO (FAW), hammered by the stress  |
| . | test_jtagport.py | 2,3 | v3 | test_jtagport_v3.py (ledger #1839): jtagport_v3 must behave exactly like jtagport_v2. |
| . | test_ladder.py | 1 | v1 | The ladder of LADDER.md on the host: the job files load, give the answers the guide promises, compile; ladder_show compares a result file; t |
| . | test_lengthest.py | 1 | v1 | lengthest_v1: the host-only length estimate, the dispatcher model and the width chooser (ledger #1411).  No board.  python3 test_lengthest_v |
| . | test_looprun.py | 2 | v2 | test_looprun_v2.py (ledger #1757): the loop runner in Python only (no card, no tools). |
| . | test_make_mb.py | 21 | v21 | test_make_mb_v21.py (ledger #1825): k7/make_mb_v21.py writes what make_mb_v20.py writes when the 8th argument JK (the JTAG scan window in by |
| . | test_matmul_rect.py | 1 | v1 | test_matmul_rect_v1.py (ledger #1866): programs/matmul_rect.s (row panel x column panel, sizes packed in arg) on the reference interpreter,  |
| . | test_matrix_big.py | 2 | v2 | test_matrix_big_v2.py (ledger #1863): matrix_big_v2 offline: the tiling and the host sum against plain Python (several sizes), and the drive |
| . | test_matrix_test.py | 3 | v3 | test_matrix_test_v3.py (ledger #1858): matrix_test_v3 offline: the program against the Python answer on the reference interpreter (several n |
| . | test_order_crit.py | 1 | v1 | jobcomp_v2: submit order and the critical flag; scblocks --submit-order / --crit (ledger #1406).  No board.  python3 test_order_crit_v1.py |
| . | test_own_examples.py | 1 | v1 | The own-program examples of ledger #1418 (vmin, vxor) on the host: registry checks, the reference interpreter against the Python answers, th |
| . | test_panel_matrix.py | 2 | v2 | test_panel_matrix_v2.py (ledger #1869): panel_matrix_v2 (the WAIT limit of the sequencer, estimated from the data) against the offline stand |
| . | test_profile_plan.py | 1 | v1 | Per-batch automatic width from a card profile (scblocks --lw auto --profile, ledger #1401).  No board.  python3 test_profile_plan_v1.py |
| . | test_ram_kept.py | 3 | v3 | test_ram_kept_v2.py (ledger #1851; test_ram_kept_v1 with a stand-in bridge that keeps ONE COPY WINDOW A BLOCK, as host_bridge_v11 does, and  |
| . | test_scale_t10.py | 1 | v1 | test_scale_t10_v1.py (ledger #1792): scale_t10_v1.py against the real shell (score_shell_v38) with a stand-in card behind `_call_scblocks`;  |
| . | test_scale_t1_t2.py | 4 | v4 | test_scale_t1_t2_v4.py (ledger #1781): scale_t1_t2_v4.py against the real shell (score_shell_v37) with a stand-in card behind `_call_scblock |
| . | test_scale_t3_t4.py | 3 | v3 | test_scale_t3_t4_v3.py (ledger #1765): scale_t3_v3.py and scale_t4_v3.py against stand-in memories with faults put in on purpose (no card). |
| . | test_scale_t3_whole.py | 1 | v1 | test_scale_t3_whole_v1.py (ledger #1768): scale_t3_whole_v1.py against a stand-in far RAM that can lose words to aliasing and can drop the l |
| . | test_scale_t5_t6.py | 6 | v6 | test_scale_t5_t6_v6.py (ledger #1781): scale_t5_t6_v6.py against the real shell (score_shell_v37) with a stand-in card behind `_call_scblock |
| . | test_scale_t7.py | 2 | v2 | test_scale_t7_v2.py (ledger #1780): scale_t7_v2.py against the real shell (score_shell_v37) with a stand-in card behind `_call_scblocks`; th |
| . | test_scale_t8.py | 1 | v1 | test_scale_t8_v1.py (ledger #1787): scale_t8_v1.py against the real shell (score_shell_v37) with a stand-in card behind `_call_scblocks`; th |
| . | test_scale_t9.py | 1 | v1 | test_scale_t9_v1.py (ledger #1790): scale_t9_v1.py against the real shell (score_shell_v38) with a stand-in card behind `_call_scblocks`; th |
| . | test_scblocks.py | 8 | v8 | test_scblocks_v8.py (ledger #1844): batched readback of scblocks_v8, offline, on the link model of test_jtagport_v2 with a stand-in bridge t |
| . | test_score_add.py | 1 | v1 | test_score_add_v1.py (ledger #1834): `add` in score_shell_v43 (an independent job is checked alone) against score_shell_v42 (every add re-ch |
| . | test_score_build.py | 9 | v9 | test_score_build_v9.py (ledger #1846; clone of test_score_build_v5.py, which imports score_build_v8, with score_build_v9 and the two checks  |
| . | test_score_execute_fast.py | 1 | v1 | test_score_execute_fast_v1.py (ledger #1851): score_shell_v47's PLAIN_LINE fast path gives the same words as shlex.split(line, comments=True |
| . | test_score_jk.py | 1 | v1 | test_score_jk_v1.py (ledger #1828): the JTAG scan window in the names and commands: score_pick_v10 (name, legality, commands), score_build_v |
| . | test_score_names.py | 2 | v2 | tests for score_names_v2 (ledger #1659): the user's own name is a table row beside the bitstream; the shape name is never changed |
| . | test_score_shell.py | 49 | v49 | test_score_shell_v49.py (ledger #1908; clone of test_score_shell_v48.py with the names changed and the v49 checks added at the end).  Old he |
| . | test_score_targets.py | 1 | v1 | test_score_targets_v1.py (ledger #1626): the scan on a FAKE /sys and /dev/serial tree, and the target registry.  No card, no USB.  python3 t |
| . | test_score_testgen.py | 3,4,5 | v5 | test_score_testgen_v5.py (ledger #1717): test_score_testgen_v4.py on the current shell score_shell_v30 (it ran score_shell_v29). test_score_ |
| . | test_score_waves.py | 4 | v4 | test_score_waves_v4.py (ledger #1717): test_score_waves_v3.py on the current shell score_shell_v30 (it ran score_shell_v29). test_score_wave |
| . | test_scwin.py | 38 | v38 | test_scwin_v38.py (ledger #1887; clone of test_scwin_v36.py for scwin_v38 on score_shell_v49 and score_store_v6).  test_scwin_v36.py (ledger |
| . | test_sleep_sweep.py | 1 | v1 | test_sleep_sweep_v1.py (ledger #1847): scblocks_v9 waits from the environment, host_sc flush wait, the sweep script's parsing and its stop a |
| . | test_sstore_versions.py | 1 | v1 | test_sstore_versions_v1.py - does each dispatcher version lose a shared store when a fused unit stores twice in quick succession?  (ledger # |
| . | test_sys31_shl.py | 1 | v1 | test_sys31_shl_v1.py (ledger #1811): gate for sc_sys_v31, the shared-window checks rewritten as 'word index below the select bit < window le |
| . | test_unmix_blind_flow.py | 4 | v4 | test_unmix_blind_flow_v4.py (ledger #1899): unmix_blind_flow_v4 against the offline stand-in board (sim_card_v3.JobTimeModel + the multiply- |
| . | test_unmix_flow.py | 7 | v7 | test_unmix_flow_v7.py (ledger #1882): unmix_flow_v7, the 64-point flow with the multiply unit (units whose state is saved to far RAM and car |
| . | test_unmix_pat.py | 4 | v4 | test_unmix_pat_v4.py (ledger #1882): programs/unmix_pat_v4.s (the 64-point resumable unmixing unit with the HARDWARE MULTIPLY UNIT; v3, the  |
| . | uc_core.v | 2..2 (6 files) | v2w | // uc_core_v2w.v - uc_core_v2v plus byte and halfword LOADS (lb lh lbu lhu; ledger #1595): the decode accepts them and two outputs (ld_nar,  |
| . | unmix_blind_flow.py | 4 | v4 | unmix_blind_flow_v4.py (ledger #1899; clone of v3 plus a family check for the AT027 scans: the fumaric fraction in each file name (Fum0375,  |
| . | unmix_blind_ref.py | 1,3 | v3 | unmix_blind_ref_v3.py (ledger #1891; clone of v2 plus --init spread: start at K mixtures picked far apart; v2: clone of v1 plus --from-truth |
| . | unmix_flow.py | 6,7 | v7 | unmix_flow_v7.py (ledger #1882; v6 (#1881, run on the card for 32 mixtures) is left as it is).  v7 is v6 with the program programs/unmix_pat |
| . | unmix_import.py | 1 | v1 | unmix_import_v1.py (ledger #1896): read a folder (or several) of .xy files -- one 'position intensity' pair a line, one file a mixture, the  |
| . | unmix_ref.py | 1 | v1 | unmix_ref_v1 -- plain-Python reference for the optimal-transport unmixing idea |
| . | window_run_big.score | 3 | v3 | Long test run for the window (ledger #1439): 500 heavy jobs in 100 batches |
| . | window_run_medium.score | 3 | v3 | Long test run for the window (ledger #1439): 100 heavy jobs in 20 batches |
| archive | INTERPRETER_SCOPE.md | 1 | v1 | The interpreter system: scoping (ledger #1725, 1 Dec 2026) |
| archive | MUL_UNIT_DESIGN.md | 1 | v1 | Memory-mapped multiply unit: design note (ledger #1580, 27 Nov 2026) - a plan for Alan to approve, nothing of the hardware is built |
| archive | SHELL.md | 2..40 (35 files) | v40 | The S-Core shell (`score_shell_v40.py`): commands |
| archive | S_CORE_MANUAL.md | 1,2,3 | v3 | The S-Core manual (v3, DRAFT, 7 Dec 2026) |
| archive | bigrun.py | 1,2 | v2 | bigrun_v2 (ledger #1715; clone of bigrun_v1, left as it is): runs on score_shell_v29 and sets the code store to IMEM = 256 words (the made p |
| archive | crc_files.py | 1,2 | v2 | v2 (ledger #1820): clone of crc_files_v1 (left as proven); big files run in rounds of --round-jobs jobs (default 50) because v1's plan refus |
| archive | jtag_rate.py | 1 | v1 | jtag_rate_v1.py (ledger #1822): how fast one JTAG scan goes through OpenOCD, with nothing to send (empty scans, read-only; no JPROGRAM, no d |
| archive | link_check.py | 1 | v1 | link_check_v1.py - is the JTAG link to the card sound? (ledger #1564) |
| archive | looprun.py | 1 | v1 | looprun_v1.py (ledger #1755): the LOOP of INTERPRETER_SCOPE_v2.md section 8, host side.  No card and no tools are needed to use or test it. |
| archive | make_sys.py | 16 | v16 | make_sys_v16.py - writes sc_sys_v16.v from sc_sys_v15.v (v15 stays as proven)  (ledger #1378, step I1 of FUSION_PLAN.md). |
| archive | make_unit.py | 1..10 (10 files) | v10 | make_unit_v10.py L - writes uc_unitm<W>.v and uc_unitx<W>.v (ledger #1607): byte and halfword LOADS (lb lh lbu lhu) in a FUSED unit. |
| archive | matrix_big.py | 1 | v1 | matrix_big_v1.py (ledger #1861): a BIG matrix product on the card, cut into tiles, with the answer checked as a whole. |
| archive | matrix_test.py | 1,2 | v2 | matrix_test_v2.py (ledger #1856): matrix_test_v1 (left as it was) with the last column replaced: v1 printed "vs Python" as card time against |
| archive | order_test.sh | 1 | v1 | !/bin/sh |
| archive | profile_matrix.py | 3b | v3b | Re-run of the v3 duration-profile comparison (FIFO vs longest-first cold vs warm).  Reconstructed script: |
| archive | scale_t1_t2.py | 1,2 | v2 | scale_t1_t2_v2.py (ledger #1775): scale_t1_t2_v1.py (left as it is) after Alan's first card runs (#1775): v2 (1) closes the OpenOCD links th |
| archive | scale_t3.py | 1,2 | v2 | scale_t3_v2.py (ledger #1764): scale_t3_v1.py (left as it is) after Alan's first card run (it passed 58 of 65 chunks, then the JTAG link dro |
| archive | scale_t4.py | 1,2 | v2 | scale_t4_v2.py (ledger #1764): scale_t4_v1.py (left as it is) after Alan's first card run, which failed through MY fault: v1 opened a second |
| archive | scale_t5_t6.py | 1,4,5 | v5 | scale_t5_t6_v5.py (ledger #1805): scale_t5_t6_v4.py (left as it is) with one correction: v4 printed the shared RAM size of its own setting ( |
| archive | scale_t7.py | 1 | v1 | scale_t7_v1.py (ledger #1779): scale test T7 (soak) of USAGE_MANUAL_AND_SCALE_TESTS_PLAN_v1.md, through the shell's own `run` (score_shell_v |
| archive | scblocks.py | 4 | v4 | scblocks_v4.py (ledger #1696): scblocks_v3.py (left as it is) reading jobs through scbatch_v2 (per-job lw 5 allowed).  Nothing else changed. |
| archive | score_build.py | 4 | v4 | score_build_v4.py (ledger #1723): score_build_v3.py (left as it is) importing score_pick_v6.  score_build_v3.py (ledger #1717): score_build_ |
| archive | score_pick.py | 2,3 | v3 | score_pick_v3.py (ledger #1673): score_pick_v2.py with a WIDTH TERM in the fit (a 32-lane unit costs about 230 LUTs per block more than a 16 |
| archive | score_shell.py | 2..40 (35 files) | v40 | score_shell_v40.py (ledger #1813): score_shell_v39.py (left as proven) with ONE change: `usage` reads card_usage_v2.py and warns, per block, |
| archive | score_store.py | 1,2,3 | v3 | score_store_v3.py (ledger #1598, cloned from score_store_v2.py which stays as it is): the multiply LEVEL from the build name letter when the |
| archive | scwin.py | 2..37 (33 files) | v37 | scwin_v37.py (ledger #1887): scwin_v36.py (left as it is) on shell score_shell_v47 and score_store_v6 (the window had stayed on shell v39 wh |
| archive | test_bigrun.py | 1,2 | v2 | test_bigrun_v2.py (ledger #1715; test_bigrun_v1.py on bigrun_v2 and score_shell_v29, set imem 256 in the file).  bigrun_v1: the long test ru |
| archive | test_card_usage.py | 1 | v1 | test_card_usage_v1.py (ledger #1686): the usage read-out on a FAKE card (per-block status and busy counters).  It proves the program logic a |
| archive | test_crc_files.py | 1..8 (8 files) | v8 | test_crc_files_v8.py (ledger #1844): crc_files_v8 probes scblocks_v8 and defaults to score_shell_v44 (an explicit --shell is kept).  No card |
| archive | test_dsh_harness.py | 1 | v1 | Harness for test_dsh_sim_v1.py (ledger #1794): builds fpga/tb_k7mb_v2.v with the level-6 top (sc_top_k7_v23, sc_block_v11, sc_sys_v30, far_a |
| archive | test_dsh_sim.py | 1 | v1 | test_dsh_sim_v1.py (ledger #1794): jobs with BIG windows (more than 256 shared words) on the simulated level-6 block (sc_top_k7_v23, sc_sys_ |
| archive | test_hubnarrow.py | 1,2 | v2 | test_hubnarrow_v1.py plus NEWTOP=12 (the command-bus top sc_top_k7_v12 with host_bridge_v13, blk_rd_v2, blk_cmd_v1; ledger #1459) and SHOWE= |
| archive | test_jobmaker.py | 1..4 (4 files) | v4 | test_jobmaker_v4.py (ledger #1715): test_jobmaker_v3.py on the current shell score_shell_v29 (it ran score_shell_v28). jobmaker_v2 (more ope |
| archive | test_looprun.py | 1 | v1 | test_looprun_v1.py (ledger #1755): the loop runner in Python only (no card, no tools). |
| archive | test_make_mb.py | 19,20 | v20 | test_make_mb_v20.py (ledger #1794): k7/make_mb_v20.py writes the same files as make_mb_v18.py when DSH is left out, and with a DSH puts it i |
| archive | test_matrix_big.py | 1 | v1 | test_matrix_big_v1.py (ledger #1861): matrix_big_v1 offline: the tiling and the host sum against plain Python (several sizes), and the drive |
| archive | test_matrix_test.py | 1,2 | v2 | test_matrix_test_v2.py (ledger #1856): matrix_test_v2 offline: the program against the Python answer on the reference interpreter (several n |
| archive | test_panel_matrix.py | 1 | v1 | test_panel_matrix_v1.py (ledger #1867): panel_matrix_v1 (the matrix product with the adding and the assembly on the card) against the offlin |
| archive | test_ram_kept.py | 1,2 | v2 | test_ram_kept_v2.py (ledger #1851; test_ram_kept_v1 with a stand-in bridge that keeps ONE COPY WINDOW A BLOCK, as host_bridge_v11 does, and  |
| archive | test_scale_t1_t2.py | 1,2,3 | v3 | test_scale_t1_t2_v3.py (ledger #1778): scale_t1_t2_v3.py against the real shell (score_shell_v37) with a stand-in card behind `_call_scblock |
| archive | test_scale_t3_t4.py | 1,2 | v2 | test_scale_t3_t4_v2.py (ledger #1764): scale_t3_v2.py and scale_t4_v2.py against stand-in memories with faults put in on purpose (no card). |
| archive | test_scale_t5_t6.py | 1..5 (5 files) | v5 | test_scale_t5_t6_v5.py (ledger #1781): scale_t5_t6_v5.py against the real shell (score_shell_v37) with a stand-in card behind `_call_scblock |
| archive | test_scale_t7.py | 1 | v1 | test_scale_t7_v1.py (ledger #1779): scale_t7_v1.py against the real shell (score_shell_v37) with a stand-in card behind `_call_scblocks`; th |
| archive | test_score_build.py | 1..5 (5 files) | v5 | test_score_build_v8.py (ledger #1645): the Kintex `build` module with a FAKE vivado (a shell script that writes the files a real run leaves, |
| archive | test_score_names.py | 1 | v1 | tests for score_names_v1 (ledger #1659): the user's own name is a table row beside the bitstream; the shape name is never changed |
| archive | test_score_shell.py | 1..48 (44 files) | v48 | test_score_shell_v48.py (ledger #1902; clone of test_score_shell_v47.py with the names changed and the `import` checks added at the end).  O |
| archive | test_score_testgen.py | 1..4 (7 files) | v4 | test_score_testgen_v4.py (ledger #1715): test_score_testgen_v3.py on the current shell score_shell_v29 (it ran score_shell_v28). test_score_ |
| archive | test_score_waves.py | 1,2,3 | v3 | test_score_waves_v3.py (ledger #1715): test_score_waves_v2.py on the current shell score_shell_v29 (it ran score_shell_v28). score_shell_v29 |
| archive | test_scwin.py | 2..37 (23 files) | v37 | test_scwin_v37.py (ledger #1887; clone of test_scwin_v36.py for scwin_v37 on score_shell_v47 and score_store_v6).  test_scwin_v36.py (ledger |
| archive | test_unmix_blind_flow.py | 1,2,3 | v3 | test_unmix_blind_flow_v3.py (ledger #1896): unmix_blind_flow_v3 against the offline stand-in board (sim_card_v3.JobTimeModel + the multiply- |
| archive | test_unmix_flow.py | 1..6 (6 files) | v6 | test_unmix_flow_v6.py (ledger #1881): unmix_flow_v6, the 64-point flow (units whose state is saved to far RAM and carried on by the card) ag |
| archive | test_unmix_pat.py | 1,2,3 | v3 | test_unmix_pat_v3.py (ledger #1881): programs/unmix_pat_v3.s (the 64-POINT resumable unmixing unit; test_unmix_pat_v2.py is the 16-point one |
| archive | unmix_blind_flow.py | 1,2,3 | v3 | unmix_blind_flow_v3.py (ledger #1896; clone of v2 plus --xy FOLDER...: run on real scans, one .xy file a mixture, read and cleaned by unmix_ |
| archive | unmix_blind_ref.py | 2 | v2 | unmix_blind_ref_v2.py (ledger #1890; clone of v1 plus --from-truth: start the loop at the TRUE bases to see whether it stays): the BLIND unm |
| archive | unmix_flow.py | 1..5 (5 files) | v5 | unmix_flow_v5.py (ledger #1880; v4 (#1879, run on the card in #1880) is left as it is.  v5 only moves the host's own Python check OUT of the |
| archive | window_run_big.score | 1,2 | v2 | Long test run for the window (ledger #1439): 500 heavy jobs in 100 batches |
| archive | window_run_medium.score | 1,2 | v2 | Long test run for the window (ledger #1439): 100 heavy jobs in 20 batches |
