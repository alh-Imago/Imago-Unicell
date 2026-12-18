# wirefab build notes v1 (ledger #2066): routing results differ between machines

Measured facts about place-and-route of the 5 x 4 flag builds on the Tang Nano 20K (nextpnr-himbaechel, GW2AR-18). Written because the same design and seed gave different results on two machines. Not an explanation, a record.

| build (ledger) | what is in it | workspace (nextpnr 0.11.1) | Alan's OptiPlex (nextpnr version not yet recorded) |
|---|---|---|---|
| wfflag5x4 (#2059) | flag2, all cells F, fork cells 14,9,4,19,5 | seed 1 routed, 14,377 LUT4 | seed 2 routed, 14,377 LUT4, 67.1 MHz |
| wfflagc5x4 (#2062) | corner-aware kinds, fork cells 7,12,6,13,8, no buffers | seeds 2, 1, 3 all FAILED (eng_dst[3], eng_dst[2], eng_port[0]) | not tried |
| wfflagb5x4 (#2063) | + group copies of the engine address wires (--ebuf) | seed 1 routed, 14,570 LUT4 | seed 1 routed, 14,570 LUT4, 68.8 MHz |
| wfflagi5x4 (#2065) | + second sink by ID (--ids2) | seed 1 routed, 14,535 LUT4, 67.1 MHz | seed 1 FAILED (net eb_i0[8]), seed 2 FAILED (eb_i0[18]) |

* Same design, same seed, different result: wfflagi5x4 seed 1 routes in the workspace and fails on the OptiPlex. So a seed that routes on one machine is no promise on the other. Builds that matter for a card test are made on the machine that carries the card, or the bitstream made elsewhere is copied across (done 18 Dec: the workspace bitstream of wfflagi5x4 ran on Alan's card, ledger #2066, so bitstreams are portable).
* Every failure named in a log stopped on a header-engine address net (eng_src, eng_dst, eng_port, or a bit of the buffer input bundle eb_i0 that carries them), including the four failures of #2056.
* The router is not the only variable: in the workspace `--router router2` on the failed wfflagc5x4 seed 1 also failed, on the first arc of eng_dst[2] (from a flip-flop at X19Y15 to a LUT input at X24Y15, five tiles on the same row), so the arc is not lost to congestion in an obvious way. Cause not found.
* To record next time: `yosys -V` and `yowasp-nextpnr-himbaechel-gowin --version` of the machine that builds (asked of Alan on 18 Dec, not answered yet), and put them in the build log.
