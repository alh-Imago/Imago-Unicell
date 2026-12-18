# Items 18 and 13 (rest): held routes, idle release, a stream from the host (scope, 18 Dec 2026, ledger #2083)

Design reading, nothing here is built. Facts below come from the RTL as read (wf_cell_v5.v, gen_grid_v26.py) and from the card runs of #2078 to #2082.

## What the cell does today
- `clr_all` clears only the MARKS (the wave's trail), not the locks. A lock is released by the TAIL bit passing through the cell, or by `rst`.
- The run sequence resets the cells first (crst), so every run starts with no locks. A route therefore lives for one run: header phase, one word per source, tail, gone.
- A source holds ONE 32-bit word (wsrc, loaded from the RAM by the sweep); with the ID byte, 24 data bits at most. A sink collects one 32-bit word.
- So nothing can be idle today: every source streams its whole word at once. "Idle" appears only once the host (or a pin) feeds bits at its own pace.

## What is needed, in the order it would be built
1. **Route table (card side, small).** Route number -> source cell, sink cell and ID, state (locked, released, timed out). Set-up returns the number and the sink actually reached (the Q reply has it now). A source accepts data only while its route is locked; otherwise the write is refused with a status. (Alan, 20:04: the host must know where the stream goes, or it can land on the wrong source.)
2. **Held route.** (a) no cell reset between runs when a run asks to keep its routes (a run bit; `rst` still clears all at power-up); (b) the cell's lock ignores the tail bit when a `perm` flag is set; `perm` is one global wire from the top (a config bit) latched by the cell when it locks, so one run sets standing routes and another sets one-word routes; (c) release = the source sends a tail (releases cell by cell as it passes) or a global reset. Cost: a new cell version (wf_cell_v9 -> wf_mut2_v20 -> generator v27) with a flop per lock slot and one more input; every cell kind that has a lock needs it.
3. **TOL (time of life).** Release a lock after N clocks without a bit. Rule shared with the data watch (#1999): count only clocks in which the next stage is ready and nothing arrives, so a sink that holds back is not mistaken for a dead path. In the cell: one counter per lock slot (about 10 flops and a few LUT4 each, 40 slots on 20 cells = a few hundred flops, about 2 % of the card; measure it). A per-path timer can instead sit at the SOURCE (the source sends the tail when its buffer has run dry for N clocks), which needs no cell change but only works for idle at the source end.
4. **A source that takes a stream (serial buffer).** The source reads its bits from a block RAM FIFO that the host fills over the serial port, instead of one register. Frames: each starts with the ID byte; the tail ends the frame and releases the route unless `perm`. The sink must pass its bits on (to the host FIFO) instead of storing 32 bits. A core's carry state across frames is NOT checked (believed cleared at the start of a run).
5. **A source that scouts by itself** (frames arriving while the grid runs): the missing port cell of item 13. Needs the route table and a scout arbiter (one header in flight today).

## Open and untested
- Routing: the order of the headers decides whether eight named paths fit (#2081, #2082); a retry loop needs a count of tries; two of five refused runs did not lock in 12 tries in either rule.
- Whether more lock slots per cell (2+1, `--lockmap`, #2005) remove the refusals.
- Cost of per-slot TOL counters and of the `perm` flop: not measured.
- The frame overhead: a route set-up is 15 to 55 clocks per frame (card runs), long against 24-bit frames.

## Suggested first build
Step 1 and 2 (route table, held route with a global `perm` bit, release by tail), simulated on the 6 x 4 plugboard, then the card; TOL (3) after, measured on the same grid; the serial buffer (4) last.
