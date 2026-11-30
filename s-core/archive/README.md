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

Current: `score_shell_v29.py`, `scwin_v25.py`.

