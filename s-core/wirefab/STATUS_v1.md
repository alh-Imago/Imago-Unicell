# wirefab status (ledger #2119, 19 Dec 2026, evening): what is built, what is proven where, what is not

Written as a baseline before the larger (Kintex) build. Every line says where it was shown: CARD (Tang Nano 20K, 16 x 4 = 64 cells), SIM (RTL simulation, mostly 6 x 4), or NOT. Nothing here is a claim about anything but those two places.

## What the design is
A grid of unaddressed 1-bit hex cells. A scout wave marks cells from the source, the destination answers the first arrival, a backtrace locks the path, bits stream through, the tail bit releases it. The loader (header engine) sequences the headers; the card runs on 27 MHz and is controlled by a serial port at 115,200 baud.

## Proven on the card (build `wffeat_16x4_20261219_8`, 16,306 LUT4 = 78 %, `wffeat_cli_v8.py test`, ledger #2112 and #2117)
| feature | ledger | result |
|---|---|---|
| held routes (HOLD, KEEP, REL, refusal of a busy sink) | #2085 and later | 51/51 |
| route table (8 records: source, sink, held) | #2087 | 24/24 |
| serial buffer (512 frames, 47.0 clocks a frame) | #2092 | 36/36 |
| cell list of each held route | #2102 | 27/27 |
| kill command and fail-over by rebuild (stored program) | #2106 | 3/3, rebuild 0.01 s |
| failure map (where the wave got to when a header failed) | #2110 | 6/6 |
| cell states with the version number of the retired mask | #2112 | 11/11 |
| rebuild from the route table alone (routes set up in separate runs) | #2117 | 3/3; 0.43 s with a full RAM rewrite |
Not all of these have been re-run on every size variant; the time-out suite (#2098) was run on a build without the kill hardware (it does not fit with it).

## Written, passes in simulation, NOT yet run on the card
* The one-retry rule (`tang/wfcellstate_v2.py`, sim 5/5, #2118): destination answered and the route failed, retry the same header once; the same failure again means the sink is dead. Card suite `wfretry_card_v1.py` written.
* The trimmed rebuild (`tang/wfreseq_card_v2.py`): only 7 words written instead of the whole RAM image; timing not measured.
* The card commands `status`, `lists`, `kill`, `revive`, `failmap`, `rebuild` of `wffeat_cli_v10.py` (`tang/wfcardcmd_v1.py`): parse only; no card, no simulation of the commands themselves.

## Measured negatives and corrections (kept on purpose)
* Route records as offsets instead of the bitmap: LARGER at 64 cells (16,181 against 15,020), not recommended (#2103).
* Cell lists cost +605 LUT4, the kill hardware +787, the failure map +235, the cell state version +264: my earlier estimates for the first two were too low (#2101, #2105).
* The first reading of the failure map was wrong (dead cells are marked dead ends, not holes); fixed with a pocket/ring rule and an "answered" flag (#2109).
* The mid-run kill in the simulation (`g`) could not be tied to the wave; a dead cell on the way back has NOT been simulated (#2113, #2114).
* The rebuild-from-table cost was first given as about 5 bytes a route; the measured test took 0.43 s because the test script rewrote the whole RAM (#2117).

## Known limits (accepted or open)
* Corner cells of the grid have two neighbours only (accepted; wrapping grid edges would remove it: not tried).
* The route table holds 8 routes; the kill mask, failure map and cell lists are 64-bit: they must grow with a bigger grid.
* The time-out (about 1,000 LUT4) does not fit next to the kill hardware on this card (80 % target = 16,588 LUT4; the build is at 16,306).
* The failure map keeps only the last failure; fields are stale when its valid flag is 0.
* Several failures in one run, routes with source operations other than the default, and a cell dying in the middle of a run on the card: NOT shown.
* The table does not hold the role, port or source operation of a header, so a rebuild from the table covers plain source routes only. The sink IDs are the host's list.
* Telling a dead sink from a dead way back: only by one retry, and a successful retry does not name the cell (#2114, #2118).
* Dead cells are announced by the host noticing a failed run, not by the card (no data watch: item 10 of `CLI_TODO_v1.md`).

## Where the work is and how to run it
Branch `S-Core_go` of alh-Imago/Imago-Unicell, folder `s-core/wirefab/`; the ledger entries #2101 to #2119 hold the details and the pasted card outputs are in `tang/*results*.txt`. `WFFEAT_CLI_v1.md` is the manual of `wffeat_cli_v10.py` (build, test, card commands). Build: `python3 wffeat_cli_v10.py build hold tol=off buffer=shared cells=on kill=on failmap=on cellstate=on` (about 15 to 20 minutes); test: `python3 wffeat_cli_v10.py test BUILD`.

## Questions for the bigger build
What changes with the grid size (the 64-bit masks, the 8-route table, the wave time against the time-out, the serial reply lengths), what fits that did not (the time-out), and which of the unproven items above are worth proving first. None of this has been started.
