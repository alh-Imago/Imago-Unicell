# Wirefab + S-Core in one card: scope of the first fused test (ledger #2139, 20 Dec 2026)

Status: a PLAN. Nothing in it is built. Numbers marked (measured) come from builds already on the Kintex; everything else is an estimate or a design choice, said so.

## What Alan asked (20 Dec, 16:15-16:17)
Use the wirefab as the routing matrix and S-Core as the maths side, in one unit. Start with a small fused S-Core ("8x2"), enough to fuse, compute, and return the result to the wirefab. The UniCell nano at width 1 is already covered by the wirefab compute core (and, or, xor, nand, nor, xnor, not, pass, delay, serial add); a wide nano only becomes interesting if bit-serial speed is the limit.

**Reading of "8x2" (to be confirmed by Alan):** the S-Core build `ht2s8u32n2i1024` = 2 blocks, 8 slices per block, fusion unit of 32 lanes (a job can ask for width 1, 2, 4 or 8 on 8 slices), 2 units per block, 1024 code words. It is built and proven on the card (measured: 28,514 LUT6, 18,349 registers, 8 DSP, setup +3.049 ns, hold +0.056 ns; 500 of 500 jobs correct, #1718).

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
