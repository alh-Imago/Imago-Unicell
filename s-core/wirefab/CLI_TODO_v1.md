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
