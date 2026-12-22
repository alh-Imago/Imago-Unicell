# Archive (retired versions)

Retired at ledger #1674 so the working folder holds only the current line. Nothing was changed or deleted; the files moved here with `git mv`, so their history is kept.

Moved: the picker shell versions v2, v3, v5 to v11 and v13 to v18 (`score_shell_vN.py`, `test_score_shell_vN.py`, `SHELL_vN.md`) and the window versions `scwin_v2` to `scwin_v21` with their tests.

Held back in `s-core/` because live code still imports them: `score_shell_v1.py` (bigrun_v1), `score_shell_v4.py` (test_score_waves_v1), `score_shell_v12.py` (scwin_v23, the current window), with their tests and help files.

These files import their sibling modules by plain name, so they do not run from here. To run one, copy it back next to the others. Current: `score_shell_v21.py`, `scwin_v23.py`.

## Second retirement (ledger #1714)

The front end and the tests now run on the current shell, so these moved here with `git mv` too (nothing deleted, history kept): `score_shell_v4`, `v12` and `v19` to `v27` with their `SHELL_vN.md` and `test_score_shell_vN.py`; `score_store_v1` to `v3`; `score_pick_v2`, `v3`; `scblocks_v4`; `scwin_v23` and `test_scwin_v23`; and the tests that ran on those shells (`test_score_waves_v1`, `test_jobmaker_v2`, `test_score_testgen_v1`, `test_score_testgen_v2`).

Their replacements, all on `score_shell_v28`: `scwin_v24.py` and `test_scwin_v24.py` (the window; its builds panel now skips Tang Nano builds, and the settings menu lists `fused-split`), `test_score_waves_v2.py`, `test_jobmaker_v3.py`, `test_score_testgen_v1b.py`, `test_score_testgen_v3.py`.

Held back in `s-core/` because live code still uses them: `score_shell_v1.py` (bigrun_v1, jobmaker_v1 and their tests) and `score_build_v1.py` (its test). `bigrun_v1` could not move to v28: its `wb_heavy7` program needs 132 code words and the default code store is 128 (test_bigrun_v2, tried and not kept).

Current: `score_shell_v28.py`, `scwin_v24.py`.

## Third retirement (ledger #1715)

Shell v29 (a program is checked against the shell's `imem` setting, not always 128 words) became the current one, so the v28 generation moved here: `score_shell_v28.py`, `SHELL_v28.md`, `test_score_shell_v28.py`, `scwin_v24.py`, `test_scwin_v24.py`, `test_score_waves_v2.py`, `test_score_testgen_v1b.py`, `test_score_testgen_v3.py`, `test_jobmaker_v3.py`, and `bigrun_v1.py` with `test_bigrun_v1.py` and the two `window_run_*_v1.score` files (they did not set the code store, so they fail on the current compiler). Replacements: `score_shell_v29.py`, `scwin_v25.py`, `test_score_waves_v3.py`, `test_score_testgen_v1c.py`, `test_score_testgen_v4.py`, `test_jobmaker_v4.py`, `bigrun_v2.py` and its files.

(Current at that time: `score_shell_v29.py`, `scwin_v25.py`; see the next section.)

## Fourth retirement (ledger #1719)

Shell v30 (picker level 6 note corrected; the 500-job run of #1718 was made on it) is the current one, so the v29 generation moved here: `score_shell_v29.py`, `SHELL_v29.md`, `test_score_shell_v29.py`, `scwin_v25.py`, `test_scwin_v25.py`, `test_score_waves_v3.py`, `test_score_testgen_v1c.py`, `test_score_testgen_v4.py`, `test_jobmaker_v4.py`, `bigrun_v2.py`, `test_bigrun_v2.py`, `window_run_medium_v2.score`, `window_run_big_v2.score`; and `test_hubnarrow_v1.py` and `test_hubnarrow_v2.py` (the older steps of a test family whose newest version, `test_hubnarrow_v3.py`, is a clone of them with more options; not run again). Replacements, all on `score_shell_v30`: `scwin_v26.py`, `test_score_waves_v4.py`, `test_score_testgen_v1d.py`, `test_score_testgen_v5.py`, `test_jobmaker_v5.py`, `bigrun_v3.py` and its files.

Current: `score_shell_v31.py`, `scwin_v27.py` (#1723; the v30 generation, `score_shell_v30.py`, `scwin_v26.py`, `bigrun_v3.py` and the tests that import them, stays in `s-core/` until a `bigrun_v4` is made on v31). The map of all numbered files, in both folders: `s-core/FILE_MAP_v2.md`.

## The old README (ledger #1720)

`README_s-core_2026-11-16.md` is the `s-core/README.md` of 16 Nov 2026, kept whole: the Tang Nano 20K line (v5 to v17 designs), the original single-core and array experiments, and how to run those simulations. The new `s-core/README.md` describes the current Kintex `ht` line and points here for the older material.


## Fifth retirement (ledger #1921)

*Alan (8 Dec 2026): tidy and move the older parts into the archive side.* 154 older numbered files moved here with `git mv` (history kept, content unchanged, nothing deleted). Which ones: in each family of numbered files (`NAME_vN.ext`, ext one of py, md, score, json, sh, html, directly in `s-core/`) every version except the newest, **unless** a file that stays still mentions it in its code (an import, a default such as `--shell score_shell_v48`, a name in a script or a JSON file; prose in `.md` files and a script's header comment do not count). That check was made by `retire_old_versions_v1.py` (run it without arguments for the list, with the file that holds each held-back one; `--do` moves). 103 older files stayed because live code still mentions them (for example `score_shell_v48.py` is the default of the scale-test scripts T7 to T10, and the older `bigrun_v3` and `crc_files_v10` families hold theirs); two files, `test_score_testgen_v3.py` and `test_score_testgen_v4.py`, stayed because an older, different file of the same name is already in this folder (not overwritten).

Moved (family and versions): `INTERPRETER_SCOPE` v1; `MUL_UNIT_DESIGN` v1; `SHELL` v31, v32, v33, v34, v35, v36, v40; `S_CORE_MANUAL` v1, v2, v3; `crc_files` v1, v2; `jtag_rate` v1; `link_check` v1; `looprun` v1; `make_sys` v16; `make_unit` v1, v10, v2, v3, v4, v5, v6, v7, v8, v9; `matrix_big` v1; `matrix_test` v1, v2; `order_test` v1; `profile_matrix` v3b; `scale_t1_t2` v1, v2; `scale_t3` v1, v2; `scale_t4` v1, v2; `scale_t5_t6` v1, v4, v5; `scale_t7` v1; `score_build` v4; `score_shell` v31, v32, v33, v34, v35, v36, v40; `scwin` v27, v28, v29, v30, v31, v32, v33, v34, v35, v36, v37; `test_card_usage` v1; `test_crc_files` v1, v2, v3, v4, v5, v6, v7, v8; `test_dsh_harness` v1; `test_dsh_sim` v1; `test_jobmaker` v1; `test_looprun` v1; `test_make_mb` v19, v20; `test_matrix_big` v1; `test_matrix_test` v1, v2; `test_panel_matrix` v1; `test_ram_kept` v1, v2; `test_scale_t1_t2` v1, v2, v3; `test_scale_t3_t4` v1, v2; `test_scale_t5_t6` v1, v2, v3, v4, v5; `test_scale_t7` v1; `test_score_build` v1, v2, v3, v4, v5; `test_score_names` v1; `test_score_shell` v1, v30, v31, v32, v33, v34, v35, v36, v37, v38, v39, v40, v41, v42, v43, v44, v45, v46, v47, v48; `test_score_testgen` v1d; `test_scwin` v26, v27, v28, v29, v30, v31, v32, v33, v34, v35, v36, v37; `test_unmix_blind_flow` v1, v2, v3; `test_unmix_flow` v1, v2, v3, v4, v5, v6; `test_unmix_pat` v1, v2, v3; `unmix_blind_flow` v1, v2, v3; `unmix_blind_ref` v2; `unmix_flow` v1, v2, v3, v4, v5.

Not touched: Verilog and everything outside the top level of `s-core/`, the newest version of every family, files with no `_vN` number. These files import their neighbours by plain name, so they do not run from here; copy one back next to the others to run it. Current: `score_shell_v49.py`, `scwin_v38.py`, `S_CORE_MANUAL_v4.md`, `IMPORT_GUIDE_v1.md`; the map of all numbered files is `s-core/FILE_MAP_v2.md` (regenerated).

## GPS chain (ledger #2219)

The GPS cleaning chain moved to `archive/gps-chain/` and to its own repository, alh-Imago/Imago-FPGA-Explorations. See `archive/gps-chain/README.md`.
