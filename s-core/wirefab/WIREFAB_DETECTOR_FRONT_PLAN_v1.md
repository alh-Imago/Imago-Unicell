# Detector in front of the wirefab: plan after the run-time bank (ledger #2174)

Follows `WIREFAB_DETECTOR_FRONT_SCOPE_v1.md` (#2169, left as is). State: the detector in front is proven on the Kintex card with a fixed bank (#2172) and with a bank the host loads at run time (#2174). The detector is still my toy (3 classes, 12 wires, own classifier, not the Hex-N core).

Order agreed with Alan (21 Dec):

1. Run-time bank: DONE on the card (#2173 written, #2174 card PASS).
2. A stream of windows in a row (one decision per window, many windows).
3. Route memory (Alan, 20:39): the grid saves the path it found for a key (class or ID) in a table slot the first time, and replays it on later arrivals instead of searching again. Test: clocks of the first arrival against a repeat (not measured yet). Open: a saved path that becomes blocked must fall back to a fresh search; number of slots.
4. A route to the S-Core (a class steered into the S-Core input, answer back through the grid).
5. The real Hex-N core in place of the toy classifier.
6. Sink-defined rules (Alan, 20:42): the host states "all data of this class goes to these ports" and does not supply the source or the route; the fabric delivers whatever arrives to those sinks. Option, not on the main path: one class to several sinks at once (fan-out), a bigger change than one sink per class.
7. Sink groups (Alan, 20:53): a group of physical sinks is one LOGICAL destination, so a word can go to whichever member is free (possible help with the bandwidth problem). Costs to watch: word order (a stream to the S-Core must stay in order; groups suit unordered data), a clean busy signal per sink, collecting results from several places. First small experiment: two sinks with the SAME ID in simulation, to see what the scout does (not tested yet, nothing is assumed). The existing open item "a grid-side collector for several sinks" (CLI_TODO_v1.md 12d) is related.

Design note: steps 3, 6 and 7 are all about one table, a logical destination (class or ID) mapped to physical sinks with a saved path, so the table layout designed for step 3 should leave room for 6 and 7. The stored-route table today is RAM 0x20 + 4*sel (4 routes of 3 header words, key low 2 bits); more classes need `f`/`g` widened and the table moved.
