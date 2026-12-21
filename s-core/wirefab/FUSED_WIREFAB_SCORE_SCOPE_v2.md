# Wirefab + S-Core in one card: scope and state of the fused build (v2, ledger #2168, 21 Dec 2026)

v2 is v1 (ledger #2139, left as is) with a new first section, "Where it stands". Everything below that section is v1 unchanged: it is the plan as written on 20 Dec, kept for the reasoning; where it says "nothing is built" or "to do", the section below is the later truth.

## Where it stands (21 Dec 2026, ledger #2167)
All on the Kintex card YPCB-00338, 16 x 8 wirefab (128 cells) + S-Core `ht2s8u32n2i1024` in one bitstream, SRAM load only, timing met for every build (`.bit` written only if setup and hold are met and no net is unrouted). Every step was simulated first (iverilog, real S-Core) and then run on the card; all card tests passed, in the numbers shown.

| step | what it shows | ledger | build (LUT, WNS, WHS) | card result |
|---|---|---|---|---|
| one word in, S-Core job, result out | the adapter (a sink and a source on the wirefab talking to the S-Core far RAM) | #2143 to #2148 | see ledger | PASS |
| stream of N words | N = 1 to 32 words in over a held route, S-Core job, N words out; adapter v2 counts words from the job header | #2149, #2150 | wfstreamf: 46,337 LUT, +2.175, +0.013 | PASS (1, 4, 32 words, 3 rounds) |
| autonomous return | the grid starts the return run itself when the result is ready (`a n`, record `A`) | #2151, #2152 | wfautof: 47,368 LUT, +2.442, +0.016 | PASS (1, 4, 32) |
| return by ID | the result finds its sink by ID (scout wave, port 6) on the same bitstream | #2154, #2155 | same bitstream | PASS (4, 32 words) |
| job sequencing | K jobs in a row after one arm (`b n k`, return table, K up to 8); the same job is run K times | #2156 to #2158 | wfseqf: 46,568 LUT, +2.690, +0.042 | PASS (K = 1, 2, 3, 8; up to 32 words) |
| compute cores | add, sub (cell 18), xor, and (cell 19) alone, and a core result into the S-Core job, answer 2*(a op b)+1 | #2159, #2160 | wfcoref: timing met, numbers not logged | PASS (3 rounds) |
| data-chosen path | the low byte of a key word is the sink ID; the payload goes to the sink with that ID (`d`) | #2161 to #2163 | wfselc: 47,105 LUT, +2.833, +0.033 | PASS (18 of 18) |
| edge cases | unknown ID rejected (status 0, no word); held multi-word payload over the chosen route (`e`): 1, 3, 4, 8, 32 words | #2164, #2165 | wfselh: 47,817 LUT, +1.894, +0.011 | PASS (18 of 18) |
| data chooses core, sink or S-Core | the key's low two bits select one of four stored routes (`f`): add core, xor core, plain sink, S-Core input; the state register was widened to 6 bits | #2166, #2167 | wfroute: 47,732 LUT, +1.465, +0.015 | PASS (18 of 18) |

All builds are about 16 % of the 298,600 LUT6 (under the 80 % rule). The setup margin shrinks as features are added (+2.833 to +1.465 ns over the last four builds); hold margins are thin (+0.011 to +0.043 ns) but positive. Both are to be watched, not yet a problem.

Files (all in `s-core/wirefab/` unless stated): generator `tang/gen_grid_v47.py` (each version left as is: v41 to v47 add the stream, autonomous return, return table, `--sel` data-chosen path, held payload, four stored routes); adapters `rtl/wf_sc_adapter_v2.v`, `v3.v`; S-Core tops `s-core/fpga/sc_top_k7_fused_v3.v`, `v4.v` (made by `make_fused_top_v2.py`, `v3.py`); card tops and Vivado scripts in `k7/` (`wfk7_fused_top_v2..v4.v`, `run_vivado_wfk7_fused_v2..v4.tcl`, v4 used for every build since #2158); card scripts `tang/wffused_card_v3.py` to `v10.py` (v10 = data-chosen choice); simulations `tang/wfused_*_sim_*.py`, `wfcore_sim_v1.py`, `v2.py`, `wfsel_sim_v1.py` to `v3.py`.

How it is used (host side, one OpenOCD session, S-Core on user register 1 and wirefab on user register 2): write the S-Core image; for each job write the source word, header(s) and tables into the wirefab RAM; `G` runs a header list; `U`/`P`/`Y` upload, play and read words over a held route; `a`, `b`, `d`, `e`, `f` arm the autonomous return, the return table, and the three data-chosen forms; `A` reads the record (armed, done, bad, return index, run status, word 0, count or sink cell, play status).

Not shown yet (so not to be relied on): the grid doing the S-Core return by itself after a data-chosen route (the return header uses RAM word 0, which the route copy overwrites); different jobs in one chain (the adapter starts one script, SCRIPT_A); a stream of several words through a core or through a key-chosen route; a core -> S-Core -> core chain; a second input port on the adapter (so the S-Core return need not share the DATA IN sink); interleaving source and sink points along the edges; an unused key (a route with no stored table); two sinks with one ID (a numbering fault, not a hardware case, Alan 21 Dec); contention on the shared block RAM; the S-Core compute time on the card (not measured separately); long runs; err codes 2 and 5 of the adapter. Alan's design suggestions not yet built: the return to its own point, and the interleaved edge placement (a `--kinds` experiment).

Rules kept throughout: nothing is written to any card's flash; a bitstream that did not meet timing is never loaded (what damaged the Kintex before); one card test at a time, stopping at the first odd answer; no comparison of the S-Core with CPUs or GPUs.

---

## What Alan asked (20 Dec, 16:15-16:17)
Use the wirefab as the routing matrix and S-Core as the maths side, in one unit. Start with a small fused S-Core ("8x2"), enough to fuse, compute, and return the result to the wirefab. The UniCell nano at width 1 is already covered by the wirefab compute core (and, or, xor, nand, nor, xnor, not, pass, delay, serial add); a wide nano only becomes interesting if bit-serial speed is the limit.

**Reading of "8x2" (confirmed by Alan, 20 Dec 16:28):** the S-Core build `ht2s8u32n2i1024` = 2 blocks, 8 slices per block, fusion unit of 32 lanes (a job can ask for width 1, 2, 4 or 8 on 8 slices), 2 units per block, 1024 code words. It is built and proven on the card (measured: 28,514 LUT6, 18,349 registers, 8 DSP, setup +3.049 ns, hold +0.056 ns; 500 of 500 jobs correct, #1718).

## The parts
| part | what | size | state |
|---|---|---|---|
| wirefab 32 x 8 | routing matrix, 38 sources, 38 sinks, 1024-word RAM with page register | 48,350 LUT6, WNS +4.530 ns (measured, #2138) | PASS 9/9 on the card |
| wirefab 16 x 8 | the smaller matrix | 22,033 LUT6 with time-out, WNS +5.070 ns (measured, #2137) | PASS on the card |
| S-Core `ht2s8u32n2i1024` | 2 blocks x 8 slices, fusable | 28,514 LUT6 (measured) | PASS on the card |
| ADAPTER | the new part: a sink and a source on the wirefab that talk to the S-Core far RAM | not designed | to do |

Sum of the two measured builds, not a build of both: 32 x 8 + S-Core = 76,864 LUT6 = 25.7 % of 298,600; 16 x 8 + S-Core = 50,547 = 16.9 %. Both far under the 80 % rule. Routing and timing of the joined design are NOT known (both close at the 50 MHz board clock separately; the wirefab alone is about 65 MHz by arithmetic).

## The join: what is the interface
Seen from the wirefab, S-Core is one sink (an ID) that takes a stream in and one source that sends the result out. Nothing in the fabric changes: routing, fail-over, kill and the time-out all see an ordinary sink and source.

The S-Core side already has the hook: `batch_seq_v2` runs a script of 4-word steps from far RAM with no host in between (copy in, submit a job, wait, copy out) and uses only the commands the host uses. So the adapter does NOT need to touch the dispatcher. It needs:
1. **IN side**: the wirefab sink hands each received bit to a deserialiser; whole words are written into a far-RAM input region (the adapter is one more requester on the far RAM, through `far_arb`).
2. **TRIGGER**: when the stream's tail bit arrives, the adapter starts `batch_seq_v2` at a script address the host prepared once (the script copies the input region into the job's window, submits the job at the width written in it, waits for the answer, copies the result to an output region).
3. **OUT side**: when the sequencer is done, a flag is set; the wirefab source for the return route is loaded from the output region (a word at a time through the existing port-form source, `wf_srcp`, whose word register sits on the RAM side).

## Two things that decide the first version
- **Who starts the return route?** In the wirefab a header is issued only during a host-started run (`G`), not by hardware on its own. So the first version is two runs: run 1 sets up source -> adapter sink (HOLD), sends the word(s); the adapter computes in hardware; run 2 (KEEP) sends adapter source -> final sink. The host only sequences with G; the DATA never goes through the host. Autonomous return (the adapter asks the header engine to start) is a later step.
- **One JTAG link, two designs.** The wirefab link and the S-Core link are both `jtag_link_v2` on BSCANE2 user register 1. Two links in one chip need the second on user register 2 (a `jtag_link` variant with the chain as a parameter, and the host port for it). Alternative: one link with a command prefix. Not decided.

## Phases
- **F0 (paper, this file):** agree the interface and the first test.
- **F1 (simulation):** adapter + the S-Core block in the RTL simulator, one word in, `a + b` or `a * b` out; fabric replaced by a plain bit stream.
- **F2 (one card, 16 x 8 + S-Core):** build both together (smaller wirefab first to keep Vivado time down); host loads the S-Core program once; two G runs; check the result word against the host's own.
- **F3:** a stream of N words through the serial buffer; compare to the host's answer.
- **F4 (the point of the exercise):** run the same job at width 1 and at width 8 and show the answer is the same and the clock count falls (S-Core's own claim, #1919), now with the data arriving through the fabric.
- **F5:** autonomous return, then the 32 x 8 matrix, then several S-Core jobs from different sources at once.

## Test that shows something the fabric alone cannot do
A 32 x 32 multiply (or a sum of N words and a table lookup): one S-Core operation, against the wirefab's chain of serial cells; the answer is checked by the host in Python.

## Not known / to check before building
- how many far-RAM requesters `far_arb` takes and whether a third (the adapter) fits its fixed priority without starving the copy engines;
- whether `batch_seq_v2` can be started by a pulse from the adapter (it has `start` and `start_a`; the host normally pulses them);
- clock: the S-Core build is proven at 50 MHz; the joined design is not;
- the cost of the adapter (expected small: a deserialiser, a serialiser, a small state machine; a guess, not measured).

## The return route and its release (Alan, 20 Dec 16:28; added by #2140)
Alan's point: what comes back from S-Core is data only; it carries none of the wirefab's routing detail, and no command (header, tail, release) ever passes through the S-Core side. So (1) the route back must be established BEFORE the result flows, and (2) at the end something must release it, which is where the time-out comes in.
Checked against the design:
- (1) holds. Only the wirefab's header engine can set up a route; the S-Core never sees it.
- (2) is partly right. The adapter, which sits on the wirefab side and knows how many words it sends, can supply the tail bit itself, and the tail releases the route as for any source. So a normal release does not need S-Core. The time-out is then the SAFETY NET (S-Core hangs, the adapter dies, the result never comes: a held route would otherwise stay locked for ever), and the release if the first version holds the route without a tail.
- The catch: the time-out counts silence. A return route that is held while S-Core computes is silent. TOL is 24 bits, at most 0.335 s at 50 MHz (#2137), so a route held across a job that takes longer is dropped before the result arrives. Short jobs (milliseconds: eight small jobs took 8 ms in #1743) are fine; the heavy 500-job runs (2 s) are not.
Three ways, to choose:
  A. Return route pre-established and held, short jobs only (works with the hardware that exists; the first test).
  B. The route is set up AFTER the compute: the adapter pulses a "start the next header" trigger at the header engine when the result is ready (a new small feature in the grid generator; nothing is held while S-Core works, no time-out dependence; the same engine run must not reset the held cells).
  C. A prescaler in front of the time-out tick (a longer time-out; a hardware change, cheap, to be added to the next wirefab build in any case).
Recommendation: A for F2, C added to the next wirefab build, B when the autonomous return is built (F5).

## Decision and idea (Alan, 20 Dec 16:34; added by #2141)
- Decision: option A first (return route pre-established and held, short jobs).
- Idea for the later autonomous return: the S-Core output stays tied to ONE fixed point of the fabric (the adapter's own source cell, which never changes). What changes is the route: the destination is DATA in a volatile table that the host can rewrite at any time, so no destination is tied to the hardware. When the result is ready the adapter triggers a header run from the table entry of that job: either a stored header with a destination ID (the scout wave finds the sink wherever it is: header port 6), or a stored header naming a sink cell (port 2, a saved path), or no header at all because the route is already held (option A).
- Why it fits what exists: the table is the header script in the wirefab RAM (entries of 32 bits, `(src<<8)|(port<<18)|dst|(last<<31)`), and the run already takes a first-record number (`base`, field of the config word 0xC0) and a mode (KEEP leaves the held routes standing). The new part is only a trigger: the adapter pulses the run FSM (as the serial `G` does) with KEEP|HOLD and the job's base. To check before building: the run sweep re-reads the sink table and source words each run (about 3 x 256 words at 256 cells, a few hundred clocks); where the job's base comes from (a register the adapter writes, or the config word the host prepared); that a triggered run cannot start while a host run is in progress.

## The three special ports of the adapter and the order of events (Alan, 20 Dec 16:42; added by #2142)
Alan: the S-Core can be set up in advance, ready for the data; a second port tied to its configuration system, perhaps a block of its own, as a precursor to the data on the wirefab side; so the order is S-Core set-up, then the wirefab header, then the data stream, then the return; the S-Core in and out are to be flagged as special ports so actions can be ascribed to them.
Design that follows, using what exists: the wirefab already has PORT-FORM cells (`wf_sinkp` hands each received bit out on a 1-bit port: valid, bit, tail, ready; `wf_srcp` takes bit and tail in and says when the far end took one). The adapter is the "RAM side" of three such cells, instead of the wirefab RAM:
| port | cell | event the adapter ascribes to it |
|---|---|---|
| CONFIG in | a sink with its own ID | the received word is a job descriptor (job number, width, return-table entry): the adapter arms that job (selects a script already in far RAM) |
| DATA in | a sink with its own ID | words go to the far-RAM input region; the TAIL starts the armed job (`batch_seq_v2`) |
| DATA out | a source | when the job is done the adapter feeds it the result words and gives the tail itself; the return header comes from the table entry the descriptor named (option A: the route was held in advance) |
Order: 0. the host sets S-Core up over its own link (code, job script in far RAM): as today. 1. (A) the return route is set up and held. 2. a header to CONFIG, one descriptor word. 3. a header to DATA, the stream; the tail starts the job. 4. S-Core computes. 5. the result goes out on the return route; the tail releases it (the time-out is the safety net).
The first test (F2) needs only DATA in and DATA out, with one fixed job armed by the host. CONFIG comes with F3. Loading S-Core's CODE through the fabric would mean the adapter acting as the host's bridge (code store, library window): much more; left for later, the host keeps that.
In the generator this would be a list of cells flagged as adapter ports (`--ports`), each with its role; no new cell kinds.
