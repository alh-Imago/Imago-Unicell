# The preloader and loader command line: scope (ledger #1990, 14 Dec 2026)

**Status: a scope, not a design.** Nothing here is built. Facts are read from the files named; what is my reading or my guess says so. Alan's brief (14 Dec): a CLI for the preloader and the loader; they need the details of the loaded design, hence the name string in the design (done in #1988, read back on a card in #1989).

## 1 What the two programs are

* **Preloader (host side).** Takes a program (sources, compute nodes with their 8-bit output and next-state tables, a sink, and which node feeds which) and the record of the design on the card (its grid and cells, from `<build>.build.json`), and produces a **plan**: where each part goes, the order of the headers, the table of each core, the word of each source. It checks the plan with a dry run before anything is sent, and keeps good plans as stored solutions.
* **Loader (card side plus host side).** Takes a plan and sets it up on the card: loads the tables, then sends the headers one at a time (arm the destination, launch the source, wait for the answer, halt, wait for the lock, clear), starts the data, collects the result, reports failure, releases the paths.
* **The CLI** is the front of both: choose a program, say which design is on the card (it asks the card), `preload`, look at the plan, `load`, `run`, read the result, keep the plan.

## 2 What already exists (read from the files)

| Piece | Where | State |
|---|---|---|
| Model of the fabric (cells, waves, paths) | `wirefab_v11.py` (and earlier versions) | Python model only |
| Header-order search, model checked against the RTL | `preload_v1.py`, `compare_model_v2.py`, `tang/find_orders_v*.py`, `solutions/chain3_layout*.json` | #1944 to #1946: the model agreed with the RTL on all 120 orders in two layouts, for the **old one-plane cell** and the chain (A op B) op C |
| Placement search | `place_search_v2.py`, `join_place_v1.py` (placement by joins, no coordinates), `many_exp_v8.py` (better placer) | model only |
| Stored solutions with contextual lookup | `solution_library_v1.py` (Aether `web_score`), `solutions/library_v1.json`, `lib_exp_v1.py` | model only; on moved copies the stored order works 91 % (random 49 %), no gain on unrelated placements (#1947) |
| Chunker with back-tracking, program size sweep, many programs on one grid | `sweep_exp_v2.py`, `many_exp_v*.py`, `flow_exp_v1.py` | model only |
| Loader in RTL, script-driven | `tang/wf_loader_v4.v` + `wf_top_bram_v3.v` + `tang/wf_host.py` | a 16-entry header script in a RAM filled over the serial port; **old cell, 5 headers**; the block-RAM version failed on the card (only the 32-bit-wide BRAM shape reads right on this chip: #1936, #1937), the LUT-RAM version is the one to use; the card run of the final version is not recorded here |
| Loader in RTL, for the real cell | the FSM inside `tang/gen_tang_v2.py` output (`board_top_wfmultN.v`) | **hand-fixed for one program**: header list and truth tables are written into the Verilog; runs on the card (4, 8, 16 bits) |
| The real cell | `rtl/wf_mut2_v7.v` (+ `wf_func_v5.v`) | every cell can be core, source or sink (one role at a time), per-cell control ports `go`, `abort`, `arm_a`, `arm_b`, `cfg_we`, `cfg_tto`, `cfg_ttn`; crowded loading of 12 programs on 14 x 10 identical cells in simulation (#1979): mean 4.6 loaded, 0 wrong answers, 0 leaked locks |
| Design record and id | `wfab_cli_v1.py`, `tang/gen_tang_v2.py` | done, on a card (#1989) |

**The gap that matters.** The preloader work was done against the model and the old cell; the real cell (`wf_mut2_v7`, two banks, NOSELF) is what is on the card. #1979 found the model's load counts do not match the RTL seed for seed (different loading policy). So a plan the model likes may not load in the RTL, and the preloader needs either a model updated to the real cell and checked against RTL (as #1946 did for the old cell), or an RTL dry run, or the card's own failure report and a retry.

## 3 What the card needs that does not exist yet

A **general grid top** for the Tang (`build general` in wfab says this today). Its parts, and what is known about each:
1. **The grid of identical cells** of `wf_mut2_v7`, each with all roles available (the crowded test does exactly this in simulation). Size on the Tang by the sum of the cell sizes: 54 cells at 1:2 = 16,272 LUT4 (78.5 %), **loader not counted** (#1988 `plan general`). The cell sizes are yosys figures before place and route.
2. **Per-cell control.** Today each cell's `go`, `arm`, `cfg` lines are separate wires from the hand-made loader. For N cells the loader needs a selected-cell address and a decoder; its size is not known.
3. **A header engine on the card.** In the multiplier loader `halt` and `clr_all` are decoded in the **same clock** the destination answers (`wait_exit`), clock for clock as the testbench did it (#1982). A host cannot do that over a serial link, so the header handshake must be an FSM on the card; the host sends a list of headers (source cell, destination cell, port). This is the `wf_loader_v4` idea (a script in RAM, headers one at a time) for the real cell.
4. **Script and table storage:** the header list, the 8-bit tables of each core, the words of each source. Use LUT RAM (or the 32-bit BRAM shape): not the narrow BRAM shapes (#1937).
5. **Serial commands:** write script, write tables, write source words, run, read result and status (the `wf_top_bram` protocol is a model: `P`, `W`, `R`, `G`), plus the `V`/`I` ones already there. Source and sink words: how many ports, how wide; the direction noted earlier is banked RAM for I/O at scale, not decided for this grid.
6. **The id with type 2 = general** and the grid shape in the record (the byte and the record field are reserved in #1988).

## 4 The CLI (a suggestion; names follow wfab)

A second program `wfload_cli_v1.py` using the same store and the same record, or more commands inside wfab (decision below). Commands:

| command | does |
|---|---|
| `card` / `id` | reads the id from the card, finds the record in the store, shows the grid, roles and sizes (wfab has this for the multiplier) |
| `program NAME` / `programs` | the program to run: sources, compute nodes (operation or table), sink, joins; a small text file the user writes; examples: the chain (A op B) op C, the XOR tree, the multiplier |
| `preload PROGRAM` | makes a **plan** for the design on the card: placement, header order, tables, source words; dry run in the model (and, if decided, the RTL); stored solutions looked up first (Aether-style), a search when none fits, the chunker for large programs; says how sure it is |
| `plans`, `plan NAME` | the stored plans and solutions; one in words |
| `load PLAN` | sends tables and script, runs the header engine, reports each header (locked, failed, timed out), how many clocks setup took |
| `run PLAN [words]` | sends the source words, starts the data, reads the sink and the status |
| `release`, `status` | free the paths; what is locked on the card |
| `library` | the stored solutions: how many, which shapes, lookups and hits |

## 5 What can be tested where

* **Here, without a card:** the program format, the plan, the dry runs, the library, the whole grid top in simulation (the chain and the multiplier expressed as plans), place and route and the size on the Tang, the CLI with a fake card.
* **Only on the card:** whether the plan loads on the real silicon, the clocks, the stalling-sink behaviour (the card found a fault in #1985 that simulation did not).
* **Honest limit:** the 54-cell grid and the 80 % budget leave only what is left after the loader and the I/O logic; the figures above do not count them.

## 6 Suggested order of work (each step has a result that can be checked)

1. **Program format and a plan file** (no card): port `preload_v1.py` and the library into a CLI on the model for the chain; says what it can and cannot place.
2. **Bring the model up to the real cell** (or decide to use RTL dry runs): re-check against `wf_mut2_v7` as #1946 did for the old cell; the #1979 mismatch is the thing to explain.
3. **The general grid top, small first** (for example 4 x 4 cells, 16 identical cells): generated by wfab as `build general`, with the header engine, script RAM, serial commands, and id type 2. Simulate loading the chain, then the 4 x 4 multiplier **as a plan** and compare its answers and setup clocks with the hand-wired one (189 clocks setup, 46 data for the 8 x 8).
4. **On the card:** the chain, then the multiplier through the loader; size and Fmax of the grid against the hand-wired 4,626 LUT4 for the 8 x 8.
5. **Then** scale the grid toward the 80 % line, the library and chunker, several programs at once.

## 7 Decisions for Alan (my suggestion in brackets)

1. **One CLI or two?** (one more program, `wfload`, same store and record; wfab stays the build and card-identity tool.)
2. **Who does the header handshake?** (an engine on the card, driven by a script from the host: the same-clock halt and clear cannot be done over a serial link.)
3. **Model or RTL for the dry run?** (update the model to the real cell first, as #1946 did, and use RTL only for the final check; the card reports failures anyway.)
4. **First grid:** (a small one, 4 x 4 identical cells, to prove the loader before the 54-cell size.)
5. **Program format:** (a small text file with named nodes and joins; I will propose one in the first step. Or do you want to start from the S-Core `.s` style?)
6. **Where plans live:** (in the same store, next to the builds, so a plan names the build it was made for.)
7. **The multiplier as the first real program for the general grid** (it is already proven by hand on the card at 4, 8 and 16 bits, so it is the best test of the loader).
