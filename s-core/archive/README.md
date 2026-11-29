# Archive (retired versions)

Retired at ledger #1674 so the working folder holds only the current line. Nothing was changed or deleted; the files moved here with `git mv`, so their history is kept.

Moved: the picker shell versions v2, v3, v5 to v11 and v13 to v18 (`score_shell_vN.py`, `test_score_shell_vN.py`, `SHELL_vN.md`) and the window versions `scwin_v2` to `scwin_v21` with their tests.

Held back in `s-core/` because live code still imports them: `score_shell_v1.py` (bigrun_v1), `score_shell_v4.py` (test_score_waves_v1), `score_shell_v12.py` (scwin_v23, the current window), with their tests and help files.

These files import their sibling modules by plain name, so they do not run from here. To run one, copy it back next to the others. Current: `score_shell_v21.py`, `scwin_v23.py`.
