# Changes still to be added to the command-line side (wfab, and the later wfload)

Kept as a running list (started 14 Dec 2026, after ledger #1994). Nothing here is built yet. When an item is done, log it in the ledger and mark it here with the entry number.

## wfab (`wfab_cli_v1.py`) needs, for the general grid (#1991 to #1994)
1. `build general`: today it refuses ("no general grid top"). It should call `tang/gen_grid_v1.py --out DIR --w W --h H --name NAME --date DATE` and `tang/build_wfgrid_v1.sh DIR`, write the build record (usage, simulation result, layout of the grid), id type 2.
2. Target/plan for general: ask for the grid size W x H (or a target cell count and pick W x H), use the measured general-cell cost (665 LUT4 before place and route, 15 cells = 8,690 placed = 41 %) in `plan` and keep the 80 % limit; the old compute/wire ratio does not apply to the grid (every cell is a full cell).
3. `test` for a general build: use `wfgrid_host_v1.py` (load a program, run products) instead of `wfmult_host_v2.py`; the id reply has type 2 and the fields W, cells, H (the pure multiplier fields are bits, cells, NB). `id` and `builds` must read both.
4. Run the generated testbench (`tb_wfgrid.v`) as the simulation step, as for the multiplier.
5. Help text (`wfab_help_v1.txt`) and manual (`WFAB_MANUAL_v1.md`): new `general` type, grid size, the RAM test builds.
6. RAM test builds (`tang/build_wfram_v1.sh`, `run_wfram_v1.sh`, `wfram_host_v1.py`): a `ram` check in the CLI, optional.

## wfload (the preloader and loader CLI, not started)
7. Place and route a program on the grid (the multiplier placement is a fixed one so far), write the script, tables, sources and config into the RAM over serial (`wfgrid_prog_v1.py` is the format), run, read the result.
8. Destination-ID match (header entry bit 21) once the grid top implements it; the switch idea (inputs and outputs with IDs, temporary addresses) as a simulation first.
9. Store plans next to the builds (decision 6 of LOADER_SCOPE_v2).

## Data watch and fail-over (asked by Alan, 14 Dec 2026, with the routing part of wfload)
10. Data watch: a watchdog per open path that sees whether data is still moving (a valid bit passing, or the sink's progress) and flags a path that makes no progress for a set number of clocks. It must tell a stall that is legitimate (the sink is not ready, back-pressure) from a stall in the fabric (a cell that stopped answering); that needs the ready / valid signals at the path's ends and, to name the cell, a per-cell activity flag that the present cell does not export (only `leak` and the lock / failed flags). Decide in the design of the watch.
11. Fail-over: when a path is flagged, release it (halt and clear, as the header engine does), mark the suspect cells as blocked for the router, find a new path, set it up again, and restart the transfer. Open points: data already sent is lost, so the source must be able to replay from a known position (today a source restarts at bit 0 on `go`); a cell that fails silently inside a path is hard to name, so the first version blocks the whole old path and tries another, then narrows down by trial; the header engine already times out and aborts a header (hok / fail_idx), which is the setup-time half of this. First as a simulation with an injected dead cell, then on the card.

## Switch experiments (Alan, 14 Dec 2026, 19:08)
12. **Plugboard mode first (yes):** edge cells stand in for board pins; a table "input pin -> output pin" (the header engine's script is already that table); random tables on a grid of wire cells; measure how many connections are refused (output collisions, blocked paths) and the setup times. Simulation only, no new hardware beyond the edge-cell roles. Needs a placement step for the pins and the table format in `wfload`.
13. **In-band addressing second (maybe):** the input port reads the first bits of its stream as the destination ID and sends the scout itself; needs the destination-ID match (header entry bit 21 reserved) and a port cell that issues scouts. Decide after 12.
14. **Second card (not planned):** carrying a cell face across a board-to-board link so the wave continues onto a second card. Needs a second card (this one took weeks to arrive), a pin budget, clock-domain crossing. Parked.

## Monitor tap / two outputs (Alan, 14 Dec 2026, 19:10)
15. A second line off one input: either a MONITOR (watch a stream without disturbing it) or MULTICAST (route to two outputs at the same time). Serial data only. Two ways in, to be compared in simulation: (a) outside the fabric, at the pin: the input pin feeds TWO edge source cells with the same bits, each sets up its own path (works with the cell as it is; costs a second path and a second port cell; the header engine just gets a second header); (b) inside the fabric: a fork node that copies a path to two exits (a new cell function, not built; the cell today is point to point as far as I have checked, one source and one sink per path). Design point to settle: back-pressure. Multicast waits for the slower of the two outputs; a monitor must NOT stall the main line, so its copy drops bits when it is not ready. After the plugboard experiment (12).

## Computation in the stream (Alan, 14 Dec 2026, 19:11)
16. A core placed in a switch path processes the passing stream (the multiplier already does this bit-serially). A core has an 8-entry truth table for its output and one carried state bit, so the easy cases are inversion, XOR with a fixed pattern, running parity, a bit-serial adder or comparator; anything with more state (a checksum, a cipher with a key register) needs a chain of cores and is untested. Only the multiplier has been run so far. Experiment after 12 and 15: a plugboard path with one core in it (invert or XOR), checked in simulation, then on the card.
