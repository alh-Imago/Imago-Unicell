# gen_grid_v53.py (ledger #2199): gen_grid_v52.py (left as it ran, #2194) plus `--rsel N` (2..4, default 2; needs --sel): the data-chosen route select is N bits wide (4, 8 or 16 stored routes, route memory keys --rmem BASE + class). With N > 2 the build needs --ram10 and the stored-route slots sit at RAM 0x40 + 4*sel (3 words each, 0x40..0x7F for 16 classes; free in the 1024-word RAM because the tables moved to 0x100+c and the sources to 0x200+c); with N = 2 everything is as v52 (slots at 0x20) and the loop still refuses --ram10 unless --rsel is given. --loop now works with --ram10 (the source word is written at 0x200 + cell). The slot words, the select and the key are the same as before, only wider.
# gen_grid_v52.py (ledger #2194): gen_grid_v51.py (left as it ran, #2192) plus `--scret` (needs --rmem): ROUTE TO THE S-CORE inside the loop. When a word of the loop was delivered to the S-Core input cell (--ports IN, the sink cell found is IN) the grid then waits for the S-Core adapter's result (input ad_res_i, timeout about 16 M clocks = bad), copies the return header at RAM 0x36 (host writes ent(OUT,2,ANS,1,0)) to RAM 0, runs it as a plain run, and takes the S-Core ANSWER word and the answer sink cell as the delivered word and sink of that loop word. The slot of the class keeps the S-Core input cell (route memory unchanged). Frame n+i = first(31) | via S-Core(30) | clocks(23:8) | sink cell. Without --scret the output is gen_grid_v51 byte for byte. Was gen_grid_v51.py (ledger #2188): gen_grid_v50.py (left as is) plus `--rmem BASE` (needs --loop and --loopclk): ROUTE MEMORY, design WIREFAB_ROUTE_MEMORY_DESIGN_v1.md. In the loop, when the stored-route slot of the word's class (RAM 0x20 + 4*sel, word 0) is ZERO, the word is a FIRST ARRIVAL: the grid reads the template at RAM 0x37, puts the ID BASE + sel into it and runs it (a search by ID, port 6, source = the template's source field); the sink cell found (ksel_r = h_k) is written into the slot as ent(OUT2,2,cell,1,0), so later words of that class replay it. A stored route that fails (status not 3) is cleared and the word is done again once as a first arrival; a failed search stops the loop (bad). Frame n+i = (first << 31) | (clocks << 8) | sink cell. Without --rmem the output is gen_grid_v50 byte for byte. Was gen_grid_v50.py (ledger #2186): gen_grid_v49.py (left as it ran, #2185) plus `--loopclk` (needs --loop): each loop word also records its CLOCK COUNT: frame n+i of the buffer is now (clocks << 8) | sink cell instead of the sink cell alone (clocks = 16 bits, counted from the start of the word in the loop (H_RD) to its record (H_REC2)), so Y 2n shows the sink cell in the low 8 bits and the clocks per word above them. Without --loopclk the output is gen_grid_v49 byte for byte. Was gen_grid_v49.py (ledger #2181): gen_grid_v48.py (left as it ran on the card, #2174) plus `--loop SRC` (needs --sel and --ports2): the GRID-SIDE STREAM LOOP, command `h` (0x68 + 2 bytes n, n = 1..256, reply `h 00`), design WIREFAB_STREAM_LOOP_DESIGN_v1.md. For each of the n data words the host uploaded with U (buffer frames 0..n-1) the grid itself does what the host does per word: writes the word to RAM 0x80 + SRC (the window source cell SRC), copies the header at RAM 0x34 (source SRC to the detector input) to RAM 0, runs, copies the header at RAM 0x35 (detector output to the answer sink) to RAM 0, then the g flow (waits for ad2_res_i, key run, route copy by the key's low 2 bits, route run), writes the DELIVERED word over buffer frame i and the sink cell into frame n + i, and goes on with word i + 1. It stops at the first window with a run status other than 3 or a detector that does not answer (timeout 65535 clocks): the record (command A) has a_bad, a_done and the number of words done in the count field; on success a_done and the count n. The host reads the frames with `Y 2n`. Needs the adapter wf_det_adapter_v3 (key frame, then the word frame) on the ad2 ports. The stream engine (P) is not used.
# gen_grid_v49.py (ledger #2170): gen_grid_v47.py (left as is) plus `--ports2 IN2,OUT2` (needs --ports and --auto --sel): a SECOND port pair for a second adapter (the detector): IN2 a sink cell (K) whose bits go out on ad2_k_vld/ad2_k_bit/ad2_k_tail (taken only when ad2_in_ready), OUT2 a source cell (S) whose bits come from ad2_out_bit/ad2_out_tail (ad2_out_adv says one was taken); the input ad2_res_i is the second adapter's result-ready level. New command `g` (0x67, reply `g 00`): the same select as `f`, but the key run starts when ad2_res_i is high (the detector has a class ready), not at once: the host writes the key header (OUT2 -> key sink) at RAM 0 and the four stored routes as for `f`, sends `g`, then sends the window word to IN2 by an ordinary run. `d`, `e`, `f` are unchanged.
# gen_grid_v47.py (ledger #2166): gen_grid_v46.py (left as is) plus command `f` (0x66, reply `f 00`; with --sel): the data picks one of FOUR STORED ROUTES. After the key run the low two bits of the key word select a table of three header words at RAM 0x20 + 4*sel (+0, +1, +2); the grid copies them to RAM 0, 1, 2 and runs them as a HOLD run (the last header carries its own last bit). The state register is widened to 6 bits (all 5-bit codes were used); new states F_D6 = 32. `d` and `e` are unchanged. Record `A` as for `d`.
# gen_grid_v46.py (ledger #2164): gen_grid_v45.py (left as is) plus command `e` (0x65, reply `e 00`): the same data-chosen select as `d`, but the payload run is a HOLD run, so the route to the sink with that ID stays up and the host sends the remaining words with U and P 0 (as for the stream into DATA IN). `d` is unchanged.
# gen_grid_v45.py (ledger #2161): gen_grid_v44.py (left as is) plus `--sel` (needs --auto): the DATA-CHOSEN PATH. Serial command `d` (0x64, reply `d 00`): arms one select. The grid then (1) runs the header at RAM 0 (the key run, a plain run: key source -> key sink, one word), (2) takes the low 8 bits of the key word as an ID, reads the header template at RAM 0x37, puts the ID in its destination field, writes it to RAM 0 and (3) runs it (a plain run: payload source -> sink BY ID, port 6). Record `A`: done flag, status of the second run (a_st), its word (a_w), the cell number of the sink that took it (a_cnt, low 8 bits). Bad key run (status not 3) sets bad.
# gen_grid_v38.py (ledger #2131): gen_grid_v37.py (left as is) plus BANKS for the masks of the kill, failure-map, cell-list and cell-state features above 64 cells: the masks are NBK x 64 bits wide, the frames stay as they are (64 cells each) and the new command 0x4E + a bank byte (reply 0x4E, bank) chooses which 64 cells K, L, M, X and the C lists talk about. Up to 64 cells the generated text is the same as v37.
# gen_grid_v37.py (ledger #2128): gen_grid_v36.py (left as is) with the limit of 64 cells lifted to 256 (cell numbers and IDs are one byte). Only the base features (hold, routes, stream) are meant above 64 cells.
#!/usr/bin/env python3
"""gen_grid_v44.py (ledger #2157): gen_grid_v43.py (left as it ran in the simulation, #2156) plus the RETURN TABLE for job sequencing: new command `b n k` (0x62: n result words, k = 1..8 returns): the grid does k autonomous returns in a row; before return j (j >= 1) it copies the header word from the wirefab RAM word 0x38 + j to RAM word 0 (return 0 uses the header the host wrote at RAM word 0), then waits for the next result (res_ready) and returns again. `A` record: the flags byte now also holds, in its low 3 bits, the number of the last return done; `done` is set when all k returns are done. `a n` (one return) is as in v42/v43. Was gen_grid_v43.py (ledger #2156): gen_grid_v42.py (left as it ran on the card, #2152-#2155) with the autonomous return run as a PLAIN HOLD run (mode_keep 0) and mode_keep set to 1 again before the frames are played (as the serial P command does; the resend needs KEEP). See #2156: the cells are reset first, so a route still held from the input run, e.g. to the DATA IN sink, is dropped; found in the chain simulation: with KEEP the return into the DATA IN sink could not take the sink, run status 0). Was gen_grid_v42.py (ledger #2151): gen_grid_v41.py (left as it ran on the card, #2150) plus `--auto` (needs --ports, --stream, --routes, --hold): the AUTONOMOUS RETURN. New input port ad_res_i (the adapter's res_ready). New serial commands: `a n` (0x61, n = 1..32 result words; arms ONE autonomous return, reply `a n`, or `a FF` if n is not 1..32) and `A` (0x41, reply: A, flags {armed, done, bad}, run status, word 0, play count, play status). When armed and res_ready rises (the fsm idle, no run going), the grid itself starts a KEEP+HOLD run with the header already in the wirefab RAM (the host wrote it before arming: config 0xC0 with the route base, script at 0), takes result word 0 from that run and plays n-1 more frames over the held route of that run (the serial buffer's P machinery); the received words are in the receive RAM for `Y n-1`. No serial reply is sent by the autonomous run. Was gen_grid_v41.py (ledger #2149): gen_grid_v40.py (left as it ran on the card, #2147) with ONE change: ad_run_start is the header engine's run start (eng_start, once per host G run) instead of `start` (the data-phase pulse, which the serial buffer P also gives once per frame): the adapter rewinds its output only at a real run. Was gen_grid_v40.py (ledger #2145): gen_grid_v39.py (left as is) plus `--ports IN,OUT` (two cell numbers): the cell IN (a sink, role K) hands every bit it receives to the outside (module ports ad_k_vld / ad_k_bit / ad_k_tail, flow control ad_in_ready) and the cell OUT (a source, role S) takes its bits from the outside (ad_out_bit / ad_out_tail; ad_out_adv says a bit was taken; ad_run_start is the grid's data-phase start pulse): the two flagged ports of the fused wirefab + S-Core design (wf_sc_adapter_v1 is the other side). Without --ports the output is the same as v39.

gen_grid_v39.py (ledger #2136): gen_grid_v38.py (left as is) plus `--ram10`: the RAM is 1024 words (wf_ram_v2) and the serial write/read commands get a PAGE register (command 0x4F p, answer 0x4F p; power-up page 0). The RAM word address is {page, byte}. Map: page 0 = script, config 0xC0, TOL 0xC1 (as before); page 1: 0x100 + cell = the sink table; page 2: 0x200 + cell = the source words; so up to 256 cells. Needed above 128 cells (the old map collides: sources 0x80 + cell hit the config word at cell 64). Without --ram10 the output is v38's. Was: gen_grid_v36.py (ledger #2111): gen_grid_v35.py (left as is) plus `--cellstate` (needs --killable): the card keeps a version number (EPOCH, 16 bits) of the dead (retired) cell mask that counts up every time the mask changes (K applying, Z, L, or a cell dying in the simulation), and two new serial commands: `L` mask(8) delay(2, ignored) = REVIVE those cells only (Z revives all), answer `L`; `M` = read the mask: answer `M`, 8 bytes mask (bit k = cell k), 2 bytes epoch (11 bytes). The cell STATES ok / suspect / dead are kept by the host (wfcellstate_v1.py); the card holds only the mask and its version. Was gen_grid_v35.py (ledger #2109): gen_grid_v34.py (left as is) plus `--failmap` (needs --routes; combines with --cells, killable): the FAILURE MAP. When a header fails (the engine aborts: no destination answered or no lock) the card keeps a snapshot of where the scout wave got to: the wave mark of every cell (a cell the wave passed through) and the lock bit of every cell (busy with a route), with the header number, the source cell and the destination of the header. Cleared at the start of the next run; the LAST failed header of a run is kept. Serial byte 0x58 -> 21 bytes: `X`, flags (bit 7 valid, bit 6 the destination ANSWERED: the wave was stopped at the destination and the way back failed; 0 = nobody answered, the wave had flooded everything it could reach), header number, source cell, destination, 8 bytes marks (bit k = cell k), 8 bytes locks. Cells wf_mut2_v26 / v27 (mkv output). Was gen_grid_v34.py (ledger #2103): gen_grid_v33.py (left as is) plus `--celloffs` (needs --routes, not with --cells): the ROUTE RECORD as OFFSETS (3 bits a hop, 88 bits a route, 24 hops at most) instead of a lock bitmap: a walker follows the locked path from its source cell using the in/out faces of the cell slots (cells wf_mut2_v24 / v25). Same command byte 0x80 + n; reply C n flags (bit 7 valid, bit 6 held, bit 5 walker overrun) then {first cell 6, in-face 3, bank 1, truncated 1, hops 5, offsets 72}, 40 zero bits. Was gen_grid_v33.py (ledger #2101): gen_grid_v32.py (left as is) plus `--cells` (needs --routes): the CELL LIST of each route. When the header of a source has locked its path (the engine's clr_all pulse), the cells that got locked since the previous header are the cells of that route (two bits per cell: slot a and slot b of the cell); they are kept next to the route table, and the serial command with the byte 0x80 + n (n = route 0..7) answers 'C' n flags(1: bit7 valid, bit6 held) cells_a(8 bytes, bit k = cell k, big endian) cells_b(8 bytes). Needs wf_mut2_v22/v23 (the cell pair with an lkv output). Without the flag the output is identical to gen_grid_v32.py.
 gen_grid_v32.py (ledger #2097): gen_grid_v30.py (left as is) plus `--sharedbuf` (needs --stream): ONE buffer RAM (512 frames, 16 block RAMs) instead of two. U writes the frames; P reads frame i, plays it, and writes the received word over frame i; Y reads the RAM back. Saves one wf_bram_v1 (16 block RAMs and its 16-to-1 select); the transmit frames are overwritten by the received words (equal when the route only carries the word through), so a second P replays the received words, not the uploaded ones. Without the flag the output is identical to gen_grid_v30.py.
 gen_grid_v30.py (ledger #2091): gen_grid_v29.py (left as is) plus `--stream` (needs --routes): the SERIAL BUFFER (item 18, part 4) in three phases. U n + 4n bytes: the host loads n 32-bit frames into a transmit block RAM (512 frames, 16 block RAMs of wf_bram_v1.v each). P route n: the card plays n frames over the HELD route `route` of the route table, one frame per resend (the source is loaded with the next frame, the sink word is read when the sink is done, about 40 clocks a frame), and writes each received word into a receive block RAM; the host is idle meanwhile. Y n: the first n received words come back (4n bytes after a Y). Frame length = the bits setting (config slen) of the run that set the route up; bit 31 of a frame is data. Refused (status 1) when the route is not in the table, not held, a run is going, n = 0 or n > 512; status 2 = a frame did not arrive in 4000 clocks. Without --stream the output is byte-identical to v29.

Was gen_grid_v29.py (ledger #2089): gen_grid_v28.py (left as is) plus `--tol` (needs --routes): the TIME-OUT of held routes (item 18, TOL). One shared tick, every TOL clocks, TOL = the low 24 bits of the RAM word 0xC1 (the host writes it; 0 = no time-out, the power-up value); the cells (wf_cell_v12), sources (wf_srcp_v3) and sinks (wf_sinkp_v5) hold two flags each and give up a held route that saw no data for two ticks in a row (a time-out between 1 and 2 ticks). The route table (command T) shows only the records whose source still holds its route. Without --tol the output is byte-identical to v28. Cost measured in #2088.

Was gen_grid_v28.py (ledger #2086): gen_grid_v27.py (left as is) plus `--routes` (needs --hold): the ROUTE TABLE (item 18, step 1). Eight records (route number 0..7), each {valid, held, source cell, sink cell}, written when a header locks a route (the source, and the sink that was granted), numbered config bits 23:16 (route base) + the header number of the run; cleared by a plain run (cells reset), non-held routes dropped at the start of a KEEP run, entries released by a REL run dropped. Serial command T (0x54) replies {0x54, 8 records of 3 bytes: flags (bit 7 valid, bit 6 held), source, sink}; the Q reply bit 5 of its status byte = a RESEND was asked of a source that has no valid route (not delivered). Without --routes the output is byte-identical to v27.

Was gen_grid_v27.py (ledger #2084): gen_grid_v26.py (left as is) plus `--hold` (needs --anysink --idcell; not with --flag/--flag2/--fork/--framed/--ids2/--ebuf/--boot): HELD ROUTES (items 18 and 13, steps 1 and 2). Cells wf_mut2_v20 (pass units wf_cell_v9, source wf_srcp_v2, sink wf_sinkp_v4). The mode byte of the serial command G gets three more bits: bit 3 KEEP (the top does not reset the cells at the start of the run, so the routes held by earlier runs stay locked; a held sink takes a new word), bit 4 HOLD (routes set up in this run are held: the tail does not release them), bit 5 REL (the tail releases the held routes it passes). A held source sends its word again in a KEEP run when bit 31 of its word is set (so words of such sources have at most 31 bits). A header entry with source role 1 is a NOP (it takes about 10 clocks and always locks): a run that only re-sends or only releases uses it as its whole script. A KEEP run reads out the sink given by bits 31:24 of the config word (RAM 0xC0) unless a header of the run names another. Held sinks are not offered again to any-sink or ID waves (khold). Without --hold the output is that of gen_grid_v26 (checked with cmp). Limits: a held route is a pass-through route (source to sink, no cores); a header that names a held sink by cell number is not supported.
Was gen_grid_v26.py (ledger #2078): gen_grid_v25.py (left as is) plus `--srcid` (needs --idcell; not with --inband): the DESTINATION ID IN THE SOURCE'S OWN STREAM (item 13, in-band addressing). Config word (RAM 0xC0) bit 14 = SRCID for the run: every source word starts with 8 bits that are the destination ID; they are not sent as data (the stream starts at bit 8: one global adder, no adder per cell). A header entry with destination port 7 ("ID from the stream of the source named in its source field") does what port 6 does (the scout carries an ID, the sink that holds it answers) but takes the ID from bits 7:0 of that source's word, not from its own destination field (unused then). With bit 14 clear, or no port 7 entry, a run is a v25 run. Without --srcid the output is that of gen_grid_v25 (checked with cmp). Limit: 8 ID bits + at most 24 stream bits (slen + 1 + 8 <= 32). It is a direct source to sink route (a plugboard route); a core output has no stream to take an ID from.
Was gen_grid_v25.py:
gen_grid_v25.py (ledger #2076): gen_grid_v24.py (left as is) with a MULTI-PLAN BOOT. `--boot FILE` takes either the old JSON {"words": [[addr, data], ...], "expect": N} (one plan) or {"plans": [{"name": ..., "words": [...], "expect": N, "expect2": M or null}, ...]} (1 to 5 plans). The ROM of RAM words is now a BLOCK RAM (marked ram_style block, because yosys 0.33 turns a ROM of about 80 words into 300 LUT4 and 40 flip-flops otherwise, found in the first build; SPX9 blocks, no LUT4; read takes one clock, so every word takes two clocks in the boot state machine). At power-up the card writes plan 1, runs it, records pass/fail and the sink words (and second sink words), then plan 2, and so on. LED3 = every plan passed. Serial command `B` (0x42) replies {B, number of plans, flags (bit 7 boot finished, bits 4..0 plan passed), the sink word of each plan (4 bytes each)}; command 0x43 replies {0x43, the second sink word of each plan}. Without --boot the output is the same as gen_grid_v24; with --boot it differs from gen_grid_v24 (block RAM ROM, per-plan results).
`--idgroup` (with --ebuf or --ebufreg): the scout-ID line (idarm, idbus: the engine's destination wires, which went to all 20 cells directly, found as the failing net eb_i0[8] / eb_i0[10] of three boot builds) is also taken from the group copies, so it is registered like the other group wires. Without --idgroup the output is that of the version before.
gen_grid_v24.py (ledger #2070): gen_grid_v23.py (left as is) plus `--ebufreg`: like --ebuf but each group copy is a REGISTERED copy (rtl/wf_ebufr_v1.v, a flip-flop per wire), so the group sees the engine address one clock late. Without --ebufreg the output is the same as gen_grid_v23.
gen_grid_v23.py (ledger #2065): gen_grid_v22.py (left as is) plus `--ids2`: the SECOND SINK BY ID. A fork header (source role 3) with destination port 6 carries the second sink's ID in its destination field (the scout-carried ID of ledger #2035, until now only for the first sink); the answering sink is recorded in ksel2 (as ksel is for the first sink), marked taken at the clear, and the first-sink logic ignores role 3 as before. Needs --idcell and --fork. Without --ids2 the output is the same as gen_grid_v22.\ngen_grid_v22.py (ledger #2063): gen_grid_v21.py (left as is) plus `--ebuf`: the header engine's address wires (eng_arm/go/ab/dst/src/port/role, any_k, tfree, idc) and halt / clr_all are copied by LUT buffers (rtl/wf_ebuf_v1.v) once per GROUP of cells, a line along the shorter side of the grid (columns when H <= W), and each cell's decoder and the cell itself use its group's copy; the return selectors (got_sel, lk_sel) become AND-OR over per-cell hit wires. No clock, no timing change (the simulation sees plain wires): only the fan-out of the routed nets changes (the failing nets of ledger #2056 / #2062). Without --ebuf the output is the same as gen_grid_v21.
gen_grid_v21.py (ledger #2058): gen_grid_v20.py (left as is) plus `--flag2` (implies --flag; --cmdw N as before): MORE THAN ONE COMMAND GROUP in a frame, each stage taking its own. Cells are wf_mut2_v19 (core wf_func_v11). The config word (RAM 0xC0) gets three fields: bits [11:9] NG = the number of command groups (CMDW bits each) that the emitted stream starts with (the sources set the flag on the first NG * CMDW bits), bit 12 STRIP = every source takes its own in-slice operation from the first CMDW bits of its word and does not send them (the stream it sends is the word from bit CMDW on, so the slice stage of a source no longer touches a command bit: a flagged bit always passes the stage unchanged), bit 13 STEER = at a core with both outputs in use the first command group goes to the fork output only and the command bits after it to the normal output only. The cores handle the command parts of their two inputs on their own, so inputs may have different numbers of command bits. With bits 9..13 clear a run is a v20 run. Without --flag2 the output is that of gen_grid_v20 (checked with cmp).
gen_grid_v20.py (ledger #2056): gen_grid_v19.py (left as is) plus `--flag` (needs --fork, --sliceout and --framed): the HEADER FLAG. Every data bit carries one more bit through the whole fabric (wires dh): 1 = command part, 0 = data part. The sources set it on the first CMDW bits of a frame (`--cmdw N`, default 3, 3..8; a source word then starts with CMDW command bits), the cores (wf_func_v10) forward a command bit of input a with its flag and compute only on flag-0 bits (no counter), the sinks (wf_sinkp_v3, output k_h) take the flagged bits as their command and store only the data bits. All cells are wf_mut2_v18 (parameter FORK = 1 on the fork cells, 0 on the others, whose fork pins are tied off). With CMDW = 3 the words are those of v19. Without --flag the output is that of gen_grid_v19 (checked with cmp).
gen_grid_v19.py (ledger #2053): gen_grid_v18.py (left as is) plus `--framed` (needs --fork and --sliceout): FRAMED streams. Bit 8 of the config word (RAM 0xC0) switches it on for a run. The first three bits of every frame are a COMMAND: the fork cells (wf_mut2_v17, core wf_func_v9) forward input a's command through the core and drop input b's; the sinks take the first three bits they see as the operation of their out-slice (instead of the header's) and keep only the data bits after them in the captured word (so the word is three bits shorter than the frame). Cores that are not fork cells do not forward commands: in a framed program every core must sit on a fork cell. Without --framed the logic is that of gen_grid_v18, but the text is NOT byte-identical (the out-slice stage goes through two helper wires); the in-band test of v18 is repeated on v19 to show the behaviour is the same.\ngen_grid_v18.py (ledger #2052): gen_grid_v17.py (left as is) plus `--inband` (needs --slicein): a source cell whose header carries slice operation 7 takes its operation FROM ITS OWN STREAM: the first three bits of the source word are the operation (1 not, 2 delay, 3 negate, 4 running xor, 5 running or, 6 increment, 0 or 7 none) and are stripped; the data follows from bit 3, and the three bits at the end of the frame are filled with zeros so the stream keeps its length (the cores need equal lengths) and the stage works on them like on the data. Without --inband the top is byte-identical to gen_grid_v17 (checked with cmp). Source side only: a command in the stream cannot pass through a compute core, so a stage behind a core would need the core to forward commands (not built).\ngen_grid_v17.py (ledger #2051): gen_grid_v16.py (left as is) with the slice operation carried by the HEADER instead of the cell's table word: header bits [24:22] (wf_hdr_eng_v2, output slop). `--slicein CELLS` as before (the in-slice of a source is set by the header of the route that starts at that source), `--sliceout` is now a flag without cells (one out-slice stage on the first sink and one on the second sink, set by the header of the route to that sink; the sink may be any cell, named by number or by ID). All operations are cleared at the start of every run, so no stale operation can stay behind. Without the options the top is byte-identical to gen_grid_v15.\nWas gen_grid_v16.py (ledger #2050): gen_grid_v15.py (left as is) plus the optional SLICE stages: `--slicein CELLS` puts a one-bit compute stage between the cell's source word and its source role (compute on the way IN), `--sliceout CELLS` between the sink role and the captured word (compute on the way OUT; it works on the sink cell that is selected, and on the second sink of a fork). The operation is chosen per run by the cell's table word (RAM 0x40 + cell): bits [27:25] the in-slice, bits [30:28] the out-slice; 0 = off (the bit passes unchanged), 1 not, 2 delay (shift up by one), 3 negate (two's complement), 4 running xor, 5 running or, 6 increment, 7 off. Streams go least significant bit first, one state bit per stage, cleared at the start of a run. Cells without the option are generated exactly as in gen_grid_v15 (checked with cmp).
gen_grid_v15.py (ledger #2046): gen_grid_v13.py (left as is) with the fork cell wf_mut2_v16 (core wf_func_v8: fork-only cores). Otherwise the same.
gen_grid_v13.py (ledger #2038): gen_grid_v12.py (left as is) plus --fork [CELLS] (needs --anysink --idcell): the FORK. Without CELLS every cell can fork; with CELLS (comma separated cell numbers, only cells that have a core) only those cells are the fork cell wf_mut2_v14 (about 40 LUT4 each in yosys), the others stay wf_mut2_v13: a program can fork only the result of a core placed on one of them. Cells are wf_mut2_v14 (the core wf_func_v6 has a second output). A header with source role 3 (field [17:16]) and port 2 makes the core of its source cell scout a SECOND path to the sink cell named in its dst field (named by cell number only, not id_mode); both sinks then receive every result bit (multicast: the slower sink sets the pace). The first sink stays the one the Q reply reports; the second sink word is read by the new serial command S -> S word2(4) sink2_cell(1) flags(1, bit0 = a fork header ran). The run ends when both sinks are done; status bit1 = both done. Without --fork the output is byte-identical to gen_grid_v12.
gen_grid_v12.py (ledger #2035): gen_grid_v11.py (left as is) plus --idcell (needs --anysink, not with --idtab/--sinkids): the SCOUT-CARRIED ID. Cells are wf_mut2_v13: every sink holds its own ID (bit 8 valid, [7:0] the ID) in bits 24:16 of ITS table word (RAM 0x40 + cell, the word the sweep already visits; cores keep using bits 15:0), and arms itself when the ID on the scout-ID line equals it. A header entry with dst_port 6 puts the dst field [7:0] on the scout-ID line and raises the line for the header; no table and no arm decode in the top. A sink that already holds a path does not answer again, so a taken ID is refused by the cell itself (the header times out; fail_idx). To re-point an ID the host writes the new sink cell's table word (and clears the old one). Without --idcell the output is identical to gen_grid_v11.py.
gen_grid_v11.py (ledger #2031): gen_grid_v10.py (left as is) plus --idtab N (needs --anysink, not with --sinkids): the sink ID table is held in the RAM, NOT in the logic. RAM word 0xC8 + ID (ID 0..N-1, N up to 56) = 0x100 | cell: bit 8 valid, [7:0] the sink cell the ID points to; 0 = ID not in use. The sweep at the start of every run copies the N words into a register table, so the host (or an external device through the host) can re-point an ID between runs by writing one RAM word, with no rebuild. A table entry that does not point at a sink-capable cell is refused like an unknown ID. Without --idtab the output is identical to gen_grid_v10.py EXCEPT that --sinkids builds put the by-ID write of ksel into the same always block as the any-sink write (gen_grid_v10 drove ksel from two always blocks: simulation takes the last writer, synthesis warns of conflicting drivers; ledger #2031 correction).
gen_grid_v10.py (ledger #2030): gen_grid_v9.py (left as is) plus --sinkids LIST (needs --anysink): a sink named by an ID. LIST = comma separated ids, one per sink-capable cell (kinds F I K) in cell order, each 0..255 and distinct. A header entry with dst_port 5 names the sink by ID in the dst field [7:0]: the top looks the ID up (a constant table in logic), checks that the sink is FREE (not taken by an earlier header of this run: the resource record `ktaken`) and arms only that sink; an unknown or taken ID arms nothing and the header times out (fail_idx). The scout is not given a path, only the destination; the answer, the grant and the latch are as for any-sink. Without --sinkids the output is identical to gen_grid_v9.py.
gen_grid_v9.py (ledger #2029): gen_grid_v8.py (left as is) plus --anysink: the ANY-SINK route. A header entry with bit 21 (id_mode) set and dst_port 2 arms EVERY free sink-capable cell except the source of that header; the wave is answered by whichever sink it reaches first; as soon as one has answered all others are disarmed in the same clock, and when two answer in the same clock (a tie) the lowest cell number is granted and only it sends its backtrace (cell wf_mut2_v12 with the input k_grant, sink wf_sinkp_v2). That cell becomes the collecting sink (sink_cell in Q); sinks taken by earlier headers of the run are not offered again. Only the card cell (lock slots 1+1) is supported with --anysink. Headers with bit 21 = 0 behave as in v8; WITHOUT --anysink the output is identical to gen_grid_v8.py (checked by diff). In simulation a clock with two sinks answering at once prints ANYSINK_DOUBLE.
gen_grid_v8.py (ledger #2025): gen_grid_v7.py (left as is) plus --boot FILE: FILE is JSON {"words": [[addr, data], ...], "expect": N}. The words are written into the RAM at power-up by a small state machine (a ROM of the words in logic), the run starts by itself, and LED3 then shows whether the run locked, finished AND the sink word equals `expect` (LED3 is updated by every run, a serial G too). The serial commands work as before. Without --boot the output is identical to gen_grid_v7.py.
gen_grid_v7.py (ledger #2014): gen_grid_v6.py (left as is) plus --lockmap STR: one character per cell (1 = the card cell, 1 lock per bank; 2 = 2+1 lock slots; 3 = 2+2), so lock slots can be given only to the cells that need them (a mixed grid). Without --lockmap the output is v6's (--locks A,B for all cells). Was gen_grid_v6.py (ledger #2012): gen_grid_v5.py (left as is) plus --locks A,B (lock slots in the bank A and bank B pass unit; default 1,1 = the card cell wf_mut2_v10; anything else = wf_mut2_v11 with NLA, NLB) so EVERY kind (F W I C S K) can be built with several lock slots. Was gen_grid_v5.py (ledger #2009): gen_grid_v4.py (left as is) with two more cell kinds, S = wire cell plus the SOURCE role only and K = wire cell plus the SINK role only (kinds F W I C S K), cells are wf_mut2_v10 (the card cell, 1 lock slot per bank, with the source and sink roles separate). --locks/--cellv are not used here. Was gen_grid_v4.py (ledger #2005): gen_grid_v3.py (left as is) plus --locks A,B (default 1,1): the cells are wf_mut2_v8 with A lock slots in the bank A pass unit and B in bank B (1,1 = the cell of v3). Was gen_grid_v3.py (ledger #1999): gen_grid_v2.py (left as proven on the card, #1998) plus --watch N: the DATA WATCH. In the data phase a counter counts the clocks in which the sink was ready to take a bit and none arrived; any bit at the sink clears it; at N the run is cut short (instead of waiting for the 4000 clock timeout) and status bit 4 is set = "stalled". A sink that itself holds back (mode bit0) is not counted, so back-pressure is not mistaken for a dead cell. Without --watch the output is the same as v2 (checked by diff).
gen_grid_v2.py (ledger #1996): gen_grid_v1.py (left as proven on the card, #1995) plus --kinds (per-cell kind string, row by row, F full cell = core + source/sink, W plain wire cell, I source/sink only, C core only) and a simulation-only dead-cell mask (+dead=HEX plusarg with -DSIM: the listed cells never answer, as a failed cell; absent from card builds). No testbench is generated here: use wfgrid_sim_v1.py with tb_wfgrid_cmd_v1.v. The text below is v1's.
gen_grid_v1.py (ledger #1994): the GENERAL GRID top for the Tang Nano 20K: a W x H hex grid of identical wirefab cells (wf_mut2_v7, C1=0 C2=1 IO=1: every cell can be a core, a source or a sink, one role at a time),
the RAM (rtl/wf_ram_v1.v), the header engine (rtl/wf_hdr_eng_v1.v), a sweep that loads the core tables and source words from the RAM, the serial commands, LEDs.
  python3 gen_grid_v1.py --out DIR [--w 5] [--h 3] [--name NAME] [--date YYYYMMDD] [--ram 1] [--n 8]
writes DIR/board_top_wfgrid.v and DIR/tb_wfgrid.v (a testbench that plays the PC over the serial pins and loads the n-bit multiplier of wfgrid_prog_v1.py); the card build is build_wfgrid_v1.sh DIR.
Cell index c = r * W + q (q across, r down), neighbours as in gen_tang_v2.py. RAM map and the program format: wfgrid_prog_v1.py. At most 256 cells (v37; the 64-bit masks of the kill, failure-map and cell-list features are NOT widened yet: use those features only up to 64 cells).
Run sequence for 'G' (the order of the multiplier tops): reset the cells 4 clocks, 2 idle, SWEEP (config word, then every cell's table word as cfg strobes, then every cell's source word), header engine runs the script (it ends with `done` = the start clock of the old loader), data phase until the selected sink is done (timeout 4000 clocks), 20 more clocks, result.
The sink: the cell named as destination of a header with port 2 (sink) is the collecting sink (one sink collector).
Serial protocol (115200 8N1):
  (with --killable, test builds only:  'K' mask(8, bit k = cell k) delay(2) -> 'K'  arms a kill: `delay` clocks after the next run starts those cells stop answering for good;  'Z' -> 'Z'  revives every cell and disarms)
  'V'          -> 'V' W H ncells ram_impl
  'I'          -> 'I' name(16) date(4, YYYYMMDD big endian) type(2) W ncells H          (24 bytes after the 'I'; type 2 = general grid; for type 1 the fields are bits / cells / NB)
  'W' a d(4)   -> 'W'       RAM word write (only when no run is active)
  'R' a        -> 'R' d(4)  RAM word read
  'G' mode     -> 'Q' status(1) word(4) t_set(2) t_dat(2) nhdr(1) fail_idx(1) sink_cell(1) clocks(2)       status bit0 all headers locked, bit1 sink done, bit2 leftover state in a cell, bit3 timeout in the data phase, bit4 (--watch builds) stalled: the data watch tripped
                  mode: bit0 sink stalls, bits 2:1 stall rate (0 every clock, 1 every 2, 2 every 4, 3 every 16)
"""
import sys, os
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
import wfgrid_prog_v1 as wp
av = sys.argv[1:]; opt = {}
KILL = '--killable' in av
ANY = '--anysink' in av
IDC = '--idcell' in av
FORK = '--fork' in av
FORKSET = None
if FORK:
    k = av.index('--fork'); del av[k]
    if k < len(av) and not av[k].startswith('--'): FORKSET = set(int(v) for v in av[k].split(',')); del av[k]
SLIN = set(); SLOUT = set()
SLOUT = False
FRAMED = '--framed' in av
if FRAMED: av.remove('--framed')
IDS2 = '--ids2' in av
if IDS2: av.remove('--ids2')
EBUF = '--ebuf' in av
if EBUF: av.remove('--ebuf')
EBUFR = '--ebufreg' in av
if EBUFR: av.remove('--ebufreg'); EBUF = True
IDGRP = '--idgroup' in av
if IDGRP: av.remove('--idgroup'); assert EBUF, '--idgroup needs --ebuf or --ebufreg'
FLAG2 = '--flag2' in av
if FLAG2: av.remove('--flag2')
FLAG = '--flag' in av or FLAG2
if '--flag' in av: av.remove('--flag')
INBAND = '--inband' in av
if INBAND: av.remove('--inband')
SRCID = '--srcid' in av
if SRCID: av.remove('--srcid'); assert '--idcell' in av and not INBAND, '--srcid needs --idcell and not --inband'
SS = FLAG2 or SRCID
HOLD = '--hold' in av
if HOLD:
    av.remove('--hold')
    for o in ('--flag2', '--flag', '--fork', '--framed', '--ids2', '--ebuf', '--ebufreg', '--boot', '--inband'): assert o not in av, '--hold does not combine with ' + o
    assert '--anysink' in av and '--idcell' in av, '--hold needs --anysink --idcell'
CELLS = '--cells' in av
if CELLS: av.remove('--cells')
CSTATE = '--cellstate' in av
if CSTATE: av.remove('--cellstate')
FMAP = '--failmap' in av
if FMAP: av.remove('--failmap')
COFF = '--celloffs' in av
if COFF: av.remove('--celloffs')
assert not (CELLS and COFF), '--cells and --celloffs exclude each other'
SHARED = '--sharedbuf' in av
if SHARED: av.remove('--sharedbuf')
RAM10 = '--ram10' in av
if RAM10: av.remove('--ram10')
STREAM = '--stream' in av
AUTO = '--auto' in av
SEL = '--sel' in av
if SEL: av.remove('--sel')
if AUTO: av.remove('--auto')
if STREAM: av.remove('--stream')
TOL = '--tol' in av
if TOL: av.remove('--tol')
ROUTES = '--routes' in av
if ROUTES:
    av.remove('--routes'); assert HOLD, '--routes needs --hold'
assert ROUTES or not TOL, '--tol needs --routes'
assert ROUTES or not STREAM, '--stream needs --routes'
assert STREAM or not SHARED, '--sharedbuf needs --stream'
assert ROUTES or not CELLS, '--cells needs --routes'
assert ROUTES or not COFF, '--celloffs needs --routes'
assert ROUTES or not FMAP, '--failmap needs --routes'
assert KILL or not CSTATE, '--cellstate needs --killable'
assert not (FMAP and COFF), '--failmap and --celloffs exclude each other'
if '--sliceout' in av: av.remove('--sliceout'); SLOUT = True
if '--slicein' in av:
    k = av.index('--slicein'); SLIN.update(int(v) for v in av[k + 1].split(',')); del av[k:k + 2]
LCLK = '--loopclk' in av
if LCLK: av.remove('--loopclk')
SCR = '--scret' in av
if SCR: av.remove('--scret')
if IDC: av.remove('--idcell')
if ANY: av.remove('--anysink')
if KILL: av.remove('--killable')
for o in ('--rsel', '--rmem', '--idcell-unused-opt', '--idtab', '--sinkids', '--boot', '--out', '--name', '--date', '--w', '--h', '--ram', '--n', '--kinds', '--watch', '--locks', '--lockmap', '--cmdw', '--ports', '--ports2', '--loop'):
    if o in av: k = av.index(o); opt[o] = av[k + 1]; del av[k:k + 2]
BOOT = None
if '--boot' in opt:
    import json; BOOT = json.load(open(opt['--boot']))
    if 'plans' not in BOOT: BOOT = {'plans': [{'name': 'plan', 'words': BOOT['words'], 'expect': BOOT['expect'], 'expect2': BOOT.get('expect2')}]}
    assert 1 <= len(BOOT['plans']) <= 5 and all(p['words'] for p in BOOT['plans']) and sum(len(p['words']) for p in BOOT['plans']) <= 1000
CMDW = int(opt.get('--cmdw', 3)); assert 3 <= CMDW <= 8
W = int(opt.get('--w', 5)); H = int(opt.get('--h', 3)); NCELL = W * H; RAMI = int(opt.get('--ram', 1)); NTB = int(opt.get('--n', 8)); WATCH = int(opt.get('--watch', 0)); assert 0 <= WATCH < 1024
NLA, NLB = (int(v) for v in opt.get('--locks', '1,1').split(',')); assert 1 <= NLA <= 3 and 1 <= NLB <= 3   # a unit has 7 ports and a path uses 2: more than 3 slots could never be filled
CELLNAME = 'wf_mut2_v10' if (NLA, NLB) == (1, 1) else 'wf_mut2_v11'; LOCKP = '' if (NLA, NLB) == (1, 1) else '.NLA(%d), .NLB(%d), ' % (NLA, NLB)
LMAP = opt.get('--lockmap')
if LMAP is not None: assert len(LMAP) == NCELL and set(LMAP) <= set('123'), 'lockmap: one of 1 2 3 per cell'
LOCKS = {'1': (1, 1), '2': (2, 1), '3': (2, 2)}
def cell_of(k):
    if HOLD: return ('wf_mut2_v20', '')
    la, lb = LOCKS[LMAP[k]] if LMAP else (NLA, NLB)
    if FLAG2: return ('wf_mut2_v19', '.CMDW(%d), .FORK(%d), ' % (CMDW, int(FORKSET is None or k in FORKSET)))
    if FLAG: return ('wf_mut2_v18', '.FORK(%d), ' % int(FORKSET is None or k in FORKSET))
    if ANY: assert (la, lb) == (1, 1), '--anysink: the card cell (lock slots 1+1) only'; return ((('wf_mut2_v17' if FRAMED else 'wf_mut2_v16') if (FORK and (FORKSET is None or k in FORKSET)) else 'wf_mut2_v13' if IDC else 'wf_mut2_v12'), '')
    return ('wf_mut2_v10', '') if (la, lb) == (1, 1) else ('wf_mut2_v11', '.NLA(%d), .NLB(%d), ' % (la, lb))
assert 1 <= NCELL <= 256 and RAMI in (0, 1)
assert RAM10 or NCELL <= 128, 'above 128 cells the RAM map needs --ram10'
RSEL = int(opt.get('--rsel', '2')); assert 2 <= RSEL <= 4, '--rsel is 2..4'
assert RSEL == 2 or RAM10, '--rsel above 2 needs --ram10 (the slots move to 0x40)'
SLB = 0x20 if RSEL == 2 and not RAM10 else 0x40 if RAM10 else 0x20
NBK = (NCELL + 63) // 64; MW = 64 * NBK; LW = 2 * MW   # v38: masks in banks of 64 cells (NBK = 1 up to 64 cells: the generated text is then the same as v37)
KINDS = opt.get('--kinds', 'F' * NCELL); assert len(KINDS) == NCELL and set(KINDS) <= set('FWICSK'), 'kinds: one of F W I C S K per cell, W*H characters'
SIDS = None; IDT = int(opt['--idtab']) if '--idtab' in opt else 0
assert not IDT or (ANY and '--sinkids' not in opt and 1 <= IDT <= 56), '--idtab N needs --anysink, 1 <= N <= 56, and not --sinkids'
if '--sinkids' in opt:
    assert ANY, '--sinkids needs --anysink'
    SIDS = [int(v) for v in opt['--sinkids'].split(',')]
BYID = SIDS is not None or IDT > 0
assert not FORK or (ANY and IDC), '--fork needs --anysink --idcell'
assert not IDC or (ANY and not BYID), '--idcell needs --anysink and not --idtab/--sinkids'
HASC2 = [k in 'FC' for k in KINDS]; HASIO = [k in 'FI' for k in KINDS]; HASSRC = [k in 'FIS' for k in KINDS]; HASSNK = [k in 'FIK' for k in KINDS]
out = os.path.abspath(opt['--out']) if '--out' in opt else os.path.join(here, 'wfgrid_%dx%d' % (W, H)); os.makedirs(out, exist_ok=True)
ID_NAME = opt.get('--name', 'wfgrid%dx%d' % (W, H)); ID_DATE = int(opt.get('--date', '0'))
assert 0 < len(ID_NAME) <= 16 and all(32 <= ord(ch) < 127 for ch in ID_NAME)
assert ID_DATE == 0 or 20000101 <= ID_DATE <= 29991231
ID_BYTES = ID_NAME.encode('ascii').ljust(16, b'\0') + ID_DATE.to_bytes(4, 'big') + bytes([2, W, NCELL & 255, H]); assert len(ID_BYTES) == 24
SIGS = ('wv', 'bt', 'dv', 'dd', 'dt', 'rdy') + (('dh',) if FLAG else ())
DQR = [(1, 0), (1, -1), (0, -1), (-1, 0), (-1, 1), (0, 1)]
V = []; w = V.append
w('// board_top_wfgrid.v -- GENERATED by s-core/wirefab/tang/gen_grid_v3.py (ledger #1999); do not hand-edit. kinds (row by row): %s.' % KINDS + ' build id: name %s, date %s, type 2 (general grid), %d x %d = %d cells, RAM impl %d' % (ID_NAME, ID_DATE or 'none', W, H, NCELL, RAMI))
w('`default_nettype none\n`timescale 1ns / 1ps\n`include "wf_ports_v2.vh"\n`include "wf_ports12_v1.vh"')
w('module board_top_wfgrid #(parameter integer CPB = 234) (')
w('    input wire BOARD_CLK, input wire UART_RX, output wire UART_TX, output wire LED0_N, output wire LED1_N, output wire LED2_N, output wire LED3_N);')
w('localparam integer NCELL = %d, W = %d, H = %d;' % (NCELL, W, H))
w('wire clk = BOARD_CLK;')
if KILL: w("reg [63:0] deadmask = 64'd0;   // TEST BUILD (--killable): serial K arms a kill (cell mask + clock after the run starts), Z revives every cell")
else: w("`ifdef SIM\nreg [63:0] deadmask = 64'd0;   // simulation only: cells that never answer (+dead=HEX)\ninitial if (!$value$plusargs(\"dead=%h\", deadmask)) deadmask = 64'd0;\n`else\nwire [63:0] deadmask = 64'd0;\n`endif")
w("reg [7:0] por_cnt = 8'h00; wire por = (por_cnt != 8'hFF); always @(posedge clk) if (por) por_cnt <= por_cnt + 8'd1;")
w("reg crst_r = 1'b0; wire rst = por | crst_r;")
if HOLD: w("reg mode_keep = 1'b0, mode_hold = 1'b0, mode_rel = 1'b0; wire rst_c = por | (crst_r & ~mode_keep);   // v27: the cells are not reset in a KEEP run (the routes held by earlier runs stay)\nwire ksel_ld; wire [7:0] ksel_cfg; wire [NCELL-1:0] rs_s; reg [NCELL-1:0] khold = 0;")
w('// ---------------- cell control (decoded from the header engine outputs)')
w('wire eng_halt, eng_clr, eng_arm, eng_go, eng_ab, eng_busy, eng_done, eng_own, eng_re, eng_hok, eng_idm; wire [7:0] eng_addr, eng_dst, eng_src, eng_nh, eng_fail; wire [2:0] eng_port; wire [1:0] eng_role; reg eng_start = 1\'b0;')
w('wire halt = eng_halt, clr_all = eng_clr, start = eng_done;')
if SRCID: w("wire [7:0] eng_dst_r; wire [2:0] eng_port_r;   // v26: the engine's own destination fields; eng_dst / eng_port are what the top uses (port 7 = the ID comes from the stream of the source, shown to the rest as port 6)")
if IDC: w('reg [NCELL-1:0] cfg_kid_we;')
w('reg [NCELL-1:0] go_c2, ab_c2, arm_a2, arm_b2, go_s, ab_s, arm_k_v, cfg_we2; wire [NCELL-1:0] got_a2, got_b2, lk_c2, fl_c2, lk_s, fl_s, sadv_s, hdr_k, k_vld, k_bit, k_tail, k_done, leak;')
w("reg [7:0] cfg_tto = 8'h00, cfg_ttn = 8'h00;")
w('integer ci;')
if SIDS is not None:
    SC = [c for c in range(NCELL) if HASSNK[c]]
    assert len(SIDS) == len(SC) and len(set(SIDS)) == len(SIDS) and all(0 <= v < 256 for v in SIDS), '--sinkids: one distinct id 0..255 per sink cell (%d)' % len(SC)
if ANY:
    w("localparam [NCELL-1:0] SNKM = %d'h%x;" % (NCELL, sum(1 << k for k in range(NCELL) if HASSNK[k])))
    w("wire any_k = eng_idm && (eng_port == 3'd2);")
    if IDC: w("wire idarm = eng_arm && (eng_port == 3'd6); wire [7:0] idbus = eng_dst;   // the scout-ID line (one header in flight)")
    w("reg [NCELL-1:0] ktaken = 0; wire [NCELL-1:0] kfree = SNKM & ~ktaken" + (" & ~khold" if HOLD else "") + ";")
    w("reg [7:0] kwin; integer cj; always @* begin kwin = 8'd0; for (cj = NCELL-1; cj >= 0; cj = cj - 1) if (hdr_k[cj] && kfree[cj]) kwin = cj; end")
    w("wire kany = |(hdr_k & kfree); wire [NCELL-1:0] kone = {{(NCELL-1){1'b0}}, 1'b1} << kwin;   // the one sink that is granted")
    w("wire [NCELL-1:0] karm = kany ? kone : kfree;   // as soon as one sink has answered, every other sink is disarmed in the same clock")
    w("wire [NCELL-1:0] kgrant = any_k ? kone : {NCELL{1'b1}};")
    if IDT:
        w("wire [7:0] idc; wire idv; wire by_id = (eng_port == 3'd5); wire tfree = by_id && idv && kfree[idc] && (idc != eng_src);   // ID table from the RAM (assigned below the sweep declarations)")
    if SIDS is not None:
        w("// sink ID table (constant): ID in the dst field of a header with port 5 -> cell; unknown ID = no sink")
        w("reg [7:0] idc; reg idv; always @* begin idv = 1'b0; idc = 8'd0; case (eng_dst)")
        for i, c in zip(SIDS, SC): w("  8'd%d: begin idc = 8'd%d; idv = 1'b1; end" % (i, c))
        w("  default: ; endcase end")
        w("wire by_id = (eng_port == 3'd5); wire tfree = by_id && idv && kfree[idc] && (idc != eng_src);   // tfree: the resource record says this sink is free")
w('always @* begin')
w("  go_c2 = 0; ab_c2 = 0; arm_a2 = 0; arm_b2 = 0; go_s = 0; ab_s = 0; arm_k_v = 0;")
w('  for (ci = 0; ci < NCELL; ci = ci + 1) begin')
if ANY: w("    if (eng_arm && any_k && karm[ci] && eng_src != ci) arm_k_v[ci] = 1'b1;")
if BYID: w("    if (eng_arm && tfree && idc == ci) arm_k_v[ci] = 1'b1;")
w("    if (eng_arm && %seng_dst == ci) begin arm_a2[ci] = (eng_port == 3'd3); arm_b2[ci] = (eng_port == 3'd4); arm_k_v[ci] = (eng_port == 3'd2); end" % ("!any_k && " if ANY else ""))
w("    if (eng_src == ci) begin go_s[ci] = eng_go && (eng_role == 2'd0); ab_s[ci] = eng_ab && (eng_role == 2'd0); go_c2[ci] = eng_go && (eng_role == 2'd2); ab_c2[ci] = eng_ab && (eng_role == 2'd2); end")
w('  end')
w('end')
w("wire got_sel = (eng_port == 3'd3) ? got_a2[eng_dst] : (eng_port == 3'd4) ? got_b2[eng_dst] : %s(eng_port == 3'd2) ? %s : %s;" % ("(eng_port == 3'd6) ? (|(hdr_k & kfree)) : " if IDC else "", "(any_k ? (|(hdr_k & kfree)) : hdr_k[eng_dst])" if ANY else "hdr_k[eng_dst]", "(tfree && hdr_k[idc])" if BYID else "1'b0"))
w("wire lk_sel = (eng_role == 2'd0) ? lk_s[eng_src] : (eng_role == 2'd2) ? lk_c2[eng_src] : 1'b0;")
if ANY:
    w("reg [7:0] ksel = 8'd0; reg kfix = 1'b0; always @(posedge clk) begin if (!eng_arm) kfix <= 1'b0; if (eng_arm && %s) begin if (%s) ksel <= eng_dst; else if (!kfix && kany) begin ksel <= kwin; kfix <= 1'b1; end end%s end" % ("(eng_port == 3'd2 || eng_port == 3'd6)" if IDC else "eng_port == 3'd2", "!any_k && eng_port == 3'd2" if IDC else "!any_k", " if (eng_arm && tfree) ksel <= idc;" if BYID else ""))
    w("always @(posedge clk) begin if (rst || eng_start) ktaken <= 0; else if (eng_clr && eng_port == 3'd2 && (kfix || !any_k)) ktaken[ksel] <= 1'b1;%s%s end" % (" else if (eng_clr && eng_port == 3'd6 && kfix) ktaken[ksel] <= 1'b1;" if IDC else "", " else if (eng_clr && tfree && hdr_k[idc]) ktaken[idc] <= 1'b1;" if BYID else ""))

    w("`ifdef SIM\nreg [NCELL-1:0] hkp = 0; always @(posedge clk) begin hkp <= hdr_k & kfree; if (eng_arm && any_k && ((hdr_k & kfree) != hkp)) $display(\"ANYSINK_HDR t=%0t %b\", $time, hdr_k & kfree); end\n`endif")
else:
    w("reg [7:0] ksel = 8'd0; always @(posedge clk) if (eng_arm && eng_port == 3'd2) ksel <= eng_dst;")
w('wire k_vld_s = k_vld[ksel], k_bit_s = k_bit[ksel], k_done_s = k_done[ksel];')
w("reg stall_en = 1'b0; reg [1:0] stall_sel = 2'd0; reg [4:0] tcn = 5'd0; always @(posedge clk) tcn <= tcn + 5'd1;")
w("wire tog = (stall_sel == 2'd0) ? tcn[0] : (stall_sel == 2'd1) ? tcn[1] : (stall_sel == 2'd2) ? tcn[2] : tcn[4];")
w("wire kready = stall_en ? tog : 1'b1;")
w('// ---------------- source stream words, one per cell, loaded from the RAM by the sweep')
w('wire [31:0] rdata; wire rv_h, rv_e; reg [5:0] slen = 6\'d0; reg [NCELL-1:0] ld_src = 0;')
w('wire [NCELL-1:0] sbit, stail;')
if FLAG: w("wire [NCELL-1:0] sflag, k_h; reg framed = 1'b0; localparam [5:0] CMDW = 6'd%d;   // the header flag: the first CMDW bits of a framed frame are command bits" % CMDW)
if SRCID: w("reg srcid = 1'b0;   // v26: config word bit 14: the first 8 bits of every source word are the destination ID, not data")
if SRCID and not FLAG2: w("wire [5:0] sstart = srcid ? 6'd8 : 6'd0; wire [5:0] slen_e = slen + sstart;")
if FLAG2: w("reg sstrip = 1'b0, steer = 1'b0; reg [2:0] ngrp = 3'd0; wire stp = framed && sstrip; wire [5:0] sstart = %s; wire [5:0] slen_e = slen + sstart; wire [5:0] ngc_e = {3'd0, ngrp} * CMDW + sstart;   // v21: number of command groups, sources strip their own group (a source starts at word bit CMDW: one global adder, no adder per cell), steer the first group to the fork output" % ("(stp ? CMDW : 6'd0) + (srcid ? 6'd8 : 6'd0)" if SRCID else "stp ? CMDW : 6'd0"))
for k in range(NCELL):
    if HASSRC[k]:
        w("reg [31:0] wsrc_%d = 32'd0; reg [5:0] sidx_%d = 6'd0;" % (k, k))
        if HOLD: w("assign rs_s[%d] = start & mode_keep & wsrc_%d[31];   // v27: a held source with bit 31 set sends again" % (k, k))
        if SS: w("assign sbit[%d] = (sidx_%d <= slen_e && !sidx_%d[5]) ? wsrc_%d[sidx_%d[4:0]] : 1'b0; assign stail[%d] = (sidx_%d == slen_e);" % ((k,) * 7))
        else: w("assign sbit[%d] = (sidx_%d <= slen && !sidx_%d[5]) ? wsrc_%d[sidx_%d[4:0]] : 1'b0; assign stail[%d] = (sidx_%d == slen);" % (k, k, k, k, k, k, k))
        if FLAG: w("assign sflag[%d] = framed && (sidx_%d < %s);" % (k, k, 'ngc_e' if FLAG2 else 'CMDW'))
        w("always @(posedge clk) begin if (ld_src[%d]) wsrc_%d <= rdata; if (go_s[%d]) sidx_%d <= " % ((k,) * 4) + ("sstart" if SS else "6'd0") + "; else if (sadv_s[%d]) sidx_%d <= sidx_%d + 6'd1; end" % ((k,) * 3))
    else:
        w("assign sbit[%d] = 1'b0; assign stail[%d] = 1'b0;" % (k, k))
        if HOLD: w("assign rs_s[%d] = 1'b0;" % k)
        if FLAG: w("assign sflag[%d] = 1'b0;" % k)
if SRCID:
    terms = ' | '.join("({8{eng_src == 8'd%d}} & wsrc_%d[7:0])" % (k, k) for k in range(NCELL) if HASSRC[k])
    w("wire [7:0] ibyte = %s;   // v26: low 8 bits of the word of the source named in the header entry" % terms)
    w("assign eng_dst = (eng_port_r == 3'd7) ? ibyte : eng_dst_r; assign eng_port = (eng_port_r == 3'd7) ? 3'd6 : eng_port_r;")
w("reg [31:0] word_s = 0; reg [5:0] cs = 6'd0;")
w("always @(posedge clk) begin if (rst || start) begin cs <= 6'd0; word_s <= 0; end else if (k_vld_s) begin word_s[cs[4:0]] <= k_bit_s; cs <= cs + 6'd1; end end")
w('// ---------------- the cells')
for k in range(NCELL):
    q, r = k % W, k // W; pre = 'c%d' % k
    for sig in SIGS: w('wire [11:0] %s_o_%s, %s_i_%s;' % (pre, sig, pre, sig))
    for f in range(12):
        ff, bb = f % 6, f // 6; dq, dr = DQR[ff]; nq, nr = q + dq, r + dr; of = (ff + 3) % 6 + 6 * bb
        for sig in SIGS:
            w('assign %s_i_%s[%d] = %s;' % (pre, sig, f, ('(c%d_o_%s[%d] & ~deadmask[%d])' % (nr * W + nq, sig, of, nr * W + nq)) if (0 <= nq < W and 0 <= nr < H) else "1'b0"))
    conn = ', '.join('.%s_i(%s_i_%s), .%s_o(%s_o_%s)' % (s, pre, s, s, pre, s) for s in SIGS)
    w(cell_of(k)[0] + " #(" + cell_of(k)[1] + ".NB(0), .NOSELF(1), .C1(0), .C2(%d), .SRC(%d), .SNK(%d), .VIA(1)) u_c%d (.clk(clk), .rst(rst), .halt(halt), .clr_all(clr_all), %s, "
      ".go_c2(go_c2[%d]), .abort_c2(ab_c2[%d]), .arm_a2(arm_a2[%d]), .arm_b2(arm_b2[%d]), .cfg_we2(cfg_we2[%d]), .cfg_tto2(cfg_tto), .cfg_ttn2(cfg_ttn), .got_a2(got_a2[%d]), .got_b2(got_b2[%d]), .c2_locked(lk_c2[%d]), .c2_failed(fl_c2[%d]), "
      ".go_c(1'b0), .abort_c(1'b0), .arm_a(1'b0), .arm_b(1'b0), .cfg_we(1'b0), .cfg_tto(8'h00), .cfg_ttn(8'h00), .got_a(), .got_b(), .c_locked(), .c_failed(), "
      ".go_s(go_s[%d]), .start(start), .abort_s(ab_s[%d]), .s_bit(sbit[%d]), .s_tail(stail[%d]), .s_adv(sadv_s[%d]), .s_locked(lk_s[%d]), .s_failed(fl_s[%d]), .s_done(), "
      ".arm_k(arm_k_v[%d]), .k_hdr(hdr_k[%d]), .k_ready(kready), .k_vld(k_vld[%d]), .k_bit(k_bit[%d]), .k_tail(k_tail[%d]), .k_done(k_done[%d]), .leak(leak[%d]));" % ((int(HASC2[k]), int(HASSRC[k]), int(HASSNK[k]), k, conn) + (k,) * 9 + (k,) * 7 + (k,) * 7))
w('// ---------------- RAM and header engine')
w("reg [7:0] h_addr = 8'd0; reg h_we = 1'b0, h_re = 1'b0; reg [31:0] h_wd = 32'd0;")
w("reg sw_act = 1'b0, sw_re = 1'b0; reg [7:0] sw_addr = 8'd0;")
w("wire own_all = sw_act | eng_own; wire [7:0] r_addr = sw_act ? sw_addr : eng_addr; wire r_re = sw_act ? sw_re : eng_re;")
w("wf_ram_v1 #(.IMPL(%d)) ram (.clk(clk), .own_eng(own_all), .h_addr(h_addr), .h_we(h_we), .h_wd(h_wd), .h_re(h_re), .e_addr(r_addr), .e_we(1'b0), .e_wd(32'd0), .e_re(r_re), .rdata(rdata), .rv_h(rv_h), .rv_e(rv_e));" % RAMI)
w("wf_hdr_eng_v1 #(.TMO(199)) eng (.clk(clk), .rst(rst), .start(eng_start), .base(8'd0), .own_eng(eng_own), .e_addr(eng_addr), .e_re(eng_re), .rdata(rdata), .rv_e(rv_e), .got(got_sel), .lk(lk_sel),")
w("  .dst_cell(%s), .dst_port(%s), .src_cell(eng_src), .src_role(eng_role), .id_mode(eng_idm), .arm(eng_arm), .go(eng_go), .ab(eng_ab), .halt(eng_halt), .clr_all(eng_clr), .busy(eng_busy), .done(eng_done), .hok(eng_hok), .hdr_idx(eng_nh), .fail_idx(eng_fail));" % (("eng_dst_r", "eng_port_r") if SRCID else ("eng_dst", "eng_port")))
w('// ---------------- run sequence')
w("localparam [3:0] R_IDLE = 4'd0, R_RST = 4'd1, R_RW = 4'd2, SW_ISS = 4'd3, SW_APP = 4'd4, SW_GO = 4'd5, R_HDR = 4'd6, R_DATA = 4'd7, R_FIN = 4'd8, R_CHK = 4'd9, R_DONE = 4'd10;")
w("reg [3:0] rs = R_IDLE; reg [7:0] cnt = 8'd0; reg [11:0] dcnt = 12'd0; reg [1:0] ph = 2'd0; reg [7:0] sci = 8'd0; reg run_go = 1'b0, run_done = 1'b0;")
if WATCH: w("reg [9:0] wd = 10'd0; reg wst = 1'b0;   // data watch: clocks with the sink ready and no bit; wst = stalled")
w("reg [15:0] t_set = 16'd0, t_dat = 16'd0, t_all = 16'd0; reg [3:0] status = 4'd0; reg tcnt_en = 1'b0; reg [31:0] word_r = 32'd0; reg [7:0] nh_r = 8'd0, fail_r = 8'd0, ksel_r = 8'd0;")
if IDC: w("wire [8:0] cfg_kid = rdata[24:16];")
if IDT:
    w("reg [8:0] idt [0:%d];" % (IDT - 1))
    w("always @(posedge clk) if (rs == SW_APP && ph == 2'd3) idt[sci] <= rdata[8:0];")
    w("wire [8:0] idw = (eng_dst < %d) ? idt[eng_dst] : 9'd0; assign idv = idw[8]; assign idc = idw[7:0];" % IDT)
    w("always @* begin sw_act = (rs == SW_ISS) || (rs == SW_APP); sw_re = (rs == SW_ISS); sw_addr = (ph == 2'd0) ? 8'hC0 : (ph == 2'd1) ? (8'h40 + sci) : (ph == 2'd2) ? (8'h80 + sci) : (8'hC8 + sci);")
else:
    w("always @* begin sw_act = (rs == SW_ISS) || (rs == SW_APP); sw_re = (rs == SW_ISS); sw_addr = (ph == 2'd0) ? 8'hC0 : (ph == 2'd1) ? (8'h40 + sci) : (8'h80 + sci);")
w("  cfg_we2 = 0; ld_src = 0; %scfg_tto = rdata[7:0]; cfg_ttn = rdata[15:8]; eng_start = (rs == SW_GO);" % ("cfg_kid_we = 0; " if IDC else ""))
if IDC: w("  if (rs == SW_APP && ph == 2'd1) cfg_kid_we[sci] = 1'b1;")
w("  if (rs == SW_APP && ph == 2'd1) cfg_we2[sci] = 1'b1;")
w("  if (rs == SW_APP && ph == 2'd2) ld_src[sci] = 1'b1; end")
w("always @(posedge clk) begin")
w("  run_done <= 1'b0; crst_r <= 1'b0;")
w("  if (tcnt_en) t_set <= t_set + 16'd1; t_all <= (rs == R_IDLE) ? 16'd0 : t_all + 16'd1;")
w("  if (rs == SW_APP && ph == 2'd0) slen <= rdata[5:0];" if not SRCID else "  if (rs == SW_APP && ph == 2'd0) begin slen <= rdata[5:0]; srcid <= rdata[14]; end")
w("  case (rs)")
w("    R_IDLE: if (run_go) begin crst_r <= 1'b1; cnt <= 8'd0; rs <= R_RST; t_set <= 16'd0; t_dat <= 16'd0; status <= 4'd0;" + (" wd <= 10'd0; wst <= 1'b0;" if WATCH else "") + " end")
w("    R_RST:  begin cnt <= cnt + 8'd1; crst_r <= 1'b1; if (cnt == 8'd3) begin crst_r <= 1'b0; cnt <= 8'd0; rs <= R_RW; end end")
w("    R_RW:   begin cnt <= cnt + 8'd1; if (cnt == 8'd1) begin cnt <= 8'd0; ph <= 2'd0; sci <= 8'd0; rs <= SW_ISS; end end")
w("    SW_ISS: rs <= SW_APP;")
w("    SW_APP: begin")
w("      if (ph == 2'd0) begin ph <= 2'd1; sci <= 8'd0; rs <= SW_ISS; end")
if IDT: w("      else if (sci == ((ph == 2'd3) ? %d : NCELL - 1)) begin sci <= 8'd0; if (ph == 2'd1) begin ph <= 2'd2; rs <= SW_ISS; end else if (ph == 2'd2) begin ph <= 2'd3; rs <= SW_ISS; end else rs <= SW_GO; end" % (IDT - 1))
else: w("      else if (sci == NCELL - 1) begin sci <= 8'd0; if (ph == 2'd1) begin ph <= 2'd2; rs <= SW_ISS; end else rs <= SW_GO; end")
w("      else begin sci <= sci + 8'd1; rs <= SW_ISS; end end")
w("    SW_GO:  begin tcnt_en <= 1'b1; rs <= R_HDR; end")
w("    R_HDR:  if (eng_done) begin dcnt <= 12'd0; t_dat <= 16'd0; tcnt_en <= 1'b0; rs <= R_DATA; end")
if WATCH: w("    R_DATA: begin dcnt <= dcnt + 12'd1; t_dat <= t_dat + 16'd1; if (k_vld_s) wd <= 10'd0; else if (kready) wd <= wd + 10'd1; if (k_done_s) begin cnt <= 8'd0; rs <= R_FIN; end else if (wd == 10'd%d) begin wst <= 1'b1; rs <= R_CHK; end else if (dcnt == 12'd4000) begin status[3] <= 1'b1; rs <= R_CHK; end end" % WATCH)
else: w("    R_DATA: begin dcnt <= dcnt + 12'd1; t_dat <= t_dat + 16'd1; if (k_done_s) begin cnt <= 8'd0; rs <= R_FIN; end else if (dcnt == 12'd4000) begin status[3] <= 1'b1; rs <= R_CHK; end end")
w("    R_FIN:  begin cnt <= cnt + 8'd1; if (cnt == 8'd20) rs <= R_CHK; end")
w("    R_CHK:  begin status <= {status[3], (|leak), k_done_s, eng_hok}; word_r <= word_s; nh_r <= eng_nh; fail_r <= eng_fail; ksel_r <= ksel; rs <= R_DONE; end")
w("    R_DONE: begin run_done <= 1'b1; rs <= R_IDLE; end")
w("    default: rs <= R_IDLE;")
w("  endcase")
w("end")
w('// ---------------- serial link and frames')
w("reg rx_pin_q = 1'b1; always @(posedge clk) rx_pin_q <= UART_RX;")
w("wire rx_v; wire [7:0] rx_d; board_uart_rx #(.CPB(CPB)) urx (.clk(clk), .rx(rx_pin_q), .valid(rx_v), .data(rx_d));")
w("wire tx_busy; reg tx_start = 1'b0; reg [7:0] tx_data = 8'h00;")
w("board_uart_tx #(.CPB(CPB)) utx (.clk(clk), .start(tx_start), .data(tx_data), .tx(UART_TX), .busy(tx_busy));")
w("localparam [3:0] F_IDLE = 4'd0, F_W = 4'd1, F_WGO = 4'd2, F_R = 4'd3, F_RGO = 4'd4, F_RW = 4'd5, F_G = 4'd6, F_GRUN = 4'd7, F_REPLY = 4'd8;")
if BOOT: w("localparam [3:0] F_B0 = 4'd10, F_B2 = 4'd12, F_B3 = 4'd13, F_B5 = 4'd14, F_B6 = 4'd15;")
if BOOT:
    PL = BOOT['plans']; NP = len(PL); allw = [x for p in PL for x in p['words']]; NW = len(allw); ends = []; t = 0
    for p in PL: t += len(p['words']); ends.append(t - 1)
    assert FORK or all(p.get('expect2') is None for p in PL), 'a plan with expect2 needs a --fork design'
    w("reg [9:0] bidx = 10'd0; reg [2:0] bpi = 3'd0; reg boot_done = 1'b0; reg [39:0] brom_q = 40'd0; (* ram_style = \"block\" *) reg [39:0] brom_m [0:%d];" % (NW - 1))
    w("initial begin")
    for i, (a_, d_) in enumerate(allw): w("  brom_m[%d] = {8'h%02x, 32'h%08x};" % (i, a_, d_))
    w("end\nwire [9:0] bidx_d1, bidx_d2; wf_ebuf_v1 #(.N(10)) bdl1 (.i(bidx), .o(bidx_d1)); wf_ebuf_v1 #(.N(10)) bdl2 (.i(bidx_d1), .o(bidx_d2));   // two LUT buffers on the ROM address: the block RAM's address pins need the address later than a flip-flop next to them gives it (hold violation of 0.12 ns at brom_m ADB pins in the first routed boot build)\nalways @(posedge clk) brom_q <= brom_m[bidx_d2];   // block RAM ROM: one clock to read")
    w("function [9:0] pend(input [2:0] p); case (p)")
    for i, e_ in enumerate(ends): w("  3'd%d: pend = 10'd%d;" % (i, e_))
    w("  default: pend = 10'd0;\nendcase endfunction")
    w("function [31:0] pexp(input [2:0] p); case (p)")
    for i, p in enumerate(PL): w("  3'd%d: pexp = 32'h%08x;" % (i, p['expect']))
    w("  default: pexp = 32'd0;\nendcase endfunction")
    w("function [31:0] pexp2(input [2:0] p); case (p)")
    for i, p in enumerate(PL): w("  3'd%d: pexp2 = 32'h%08x;" % (i, p['expect2'] or 0))
    w("  default: pexp2 = 32'd0;\nendcase endfunction")
    w("function pdo2(input [2:0] p); case (p)")
    for i, p in enumerate(PL): w("  3'd%d: pdo2 = 1'b%d;" % (i, 1 if p.get('expect2') is not None else 0))
    w("  default: pdo2 = 1'b0;\nendcase endfunction")
    w("reg [%d:0] bok = %d'd0;" % (NP - 1, NP))
    for i in range(NP): w("reg [31:0] bw%d = 32'd0, bv%d = 32'd0;" % (i, i))
if KILL: w("reg [79:0] kacc = 80'd0; reg [3:0] kc = 4'd0; reg [63:0] kill_mask = 64'd0; reg [15:0] kill_delay = 16'd0; reg kill_armed = 1'b0; localparam [3:0] F_K = 4'd9;")
w("reg [3:0] fs = F_IDLE; reg [2:0] bc = 3'd0; reg [39:0] acc = 40'd0; reg [199:0] txq = 200'd0; reg [4:0] txn = 5'd0; reg [191:0] idq;")
idhex = ID_BYTES.hex()
w("localparam [191:0] ID_REC = 192'h%s;" % idhex)
w("always @(posedge clk) begin")
w("  tx_start <= 1'b0; run_go <= 1'b0; h_we <= 1'b0; h_re <= 1'b0;")
if KILL: w("  if (kill_armed && rs != R_IDLE && t_all == kill_delay) begin deadmask <= deadmask | kill_mask; kill_armed <= 1'b0; end")
w("  if (por) begin fs <= %s; txn <= 5'd0; end else case (fs)" % ("F_B0" if BOOT else "F_IDLE"))
if BOOT:
    w("    F_B0:   begin bidx <= 10'd0; bpi <= 3'd0; fs <= F_B5; end")
    w("    F_B5:   fs <= F_B6;   // the block RAM ROM answers one clock after the address")
    w("    F_B6:   begin h_addr <= brom_q[39:32]; h_wd <= brom_q[31:0]; h_we <= 1'b1; bidx <= bidx + 10'd1; if (bidx == pend(bpi)) fs <= F_B2; else fs <= F_B5; end")
    w("    F_B2:   begin stall_en <= 1'b0; run_go <= 1'b1; fs <= F_B3; end")
    rec = " ".join("if (bpi == 3'd%d) begin bw%d <= word_r; bv%d <= %s; end" % (i, i, i, 'word_r2' if FORK else "32'd0") for i in range(NP))
    w("    F_B3:   if (run_done) begin bok[bpi] <= status[0] && status[1] && !status[3] && (word_r == pexp(bpi)) && (!pdo2(bpi) || word_r2 == pexp2(bpi)); %s if (bpi == 3'd%d) begin boot_done <= 1'b1; fs <= F_IDLE; end else begin bpi <= bpi + 3'd1; fs <= F_B5; end end" % (rec, NP - 1))
w("    F_IDLE: if (rx_v) begin bc <= 3'd0;")
w("               if (rx_d == 8'h56) begin txq <= {8'h56, 8'd%d, 8'd%d, 8'd%d, 8'd%d, 160'd0}; txn <= 5'd5; fs <= F_REPLY; end" % (W, H, NCELL & 255, RAMI))
w("               else if (rx_d == 8'h49) begin txq <= {8'h49, ID_REC}; txn <= 5'd25; fs <= F_REPLY; end")
if BOOT:
    pad = 200 - 24 - 32 * NP
    w("               else if (rx_d == 8'h42) begin txq <= {8'h42, 8'd%d, boot_done, 2'd0, %d'd0, bok, %s%s}; txn <= 5'd%d; fs <= F_REPLY; end" % (NP, 5 - NP, ', '.join('bw%d' % i for i in range(NP)), (", %d'd0" % pad) if pad else '', 3 + 4 * NP))
    w("               else if (rx_d == 8'h43) begin txq <= {8'h43, %s%s}; txn <= 5'd%d; fs <= F_REPLY; end" % (', '.join('bv%d' % i for i in range(NP)), (", %d'd0" % (200 - 8 - 32 * NP)), 1 + 4 * NP))
if KILL: w("               else if (rx_d == 8'h4B) begin kc <= 4'd0; fs <= F_K; end else if (rx_d == 8'h5A) begin deadmask <= 64'd0; kill_armed <= 1'b0; txq <= {8'h5A, 192'd0}; txn <= 5'd1; fs <= F_REPLY; end")
w("               else if (rx_d == 8'h57) fs <= F_W; else if (rx_d == 8'h52) fs <= F_R; else if (rx_d == 8'h47) fs <= F_G; end")
w("    F_W:    if (rx_v) begin acc <= {acc[31:0], rx_d}; bc <= bc + 3'd1; if (bc == 3'd4) begin h_addr <= acc[31:24]; h_wd <= {acc[23:0], rx_d}; h_we <= 1'b1; fs <= F_WGO; end end")
if KILL: w("    F_K:    if (rx_v) begin kacc <= {kacc[71:0], rx_d}; kc <= kc + 4'd1; if (kc == 4'd9) begin kill_mask <= kacc[71:8]; kill_delay <= {kacc[7:0], rx_d}; kill_armed <= 1'b1; txq <= {8'h4B, 192'd0}; txn <= 5'd1; fs <= F_REPLY; end end")
w("    F_WGO:  begin txq <= {8'h57, 192'd0}; txn <= 5'd1; fs <= F_REPLY; end")
w("    F_R:    if (rx_v) begin h_addr <= rx_d; h_re <= 1'b1; fs <= F_RGO; end")
w("    F_RGO:  fs <= F_RW;")
w("    F_RW:   if (rv_h) begin txq <= {8'h52, rdata, 160'd0}; txn <= 5'd5; fs <= F_REPLY; end")
w("    F_G:    if (rx_v) begin stall_en <= rx_d[0]; stall_sel <= rx_d[2:1];" + (" mode_keep <= rx_d[3]; mode_hold <= rx_d[4]; mode_rel <= rx_d[5];" if HOLD else "") + " run_go <= 1'b1; fs <= F_GRUN; end")
w("    F_GRUN: if (run_done) begin txq <= {8'h51, %s, status, word_r, t_set, t_dat, nh_r, fail_r, ksel_r, t_all, 80'd0}; txn <= 5'd15; fs <= F_REPLY; end" % ("3'd0, wst" if WATCH else "4'd0"))
w("    F_REPLY: begin if (txn == 5'd0) fs <= F_IDLE; else if (!tx_busy && !tx_start) begin tx_data <= txq[199:192]; tx_start <= 1'b1; txq <= {txq[191:0], 8'h00}; txn <= txn - 5'd1; end end")
w("    default: fs <= F_IDLE;")
w("  endcase")
w("end")
w("reg [23:0] hb = 24'd0; always @(posedge clk) hb <= hb + 24'd1;")
w("reg sticky_err = 1'b0; always @(posedge clk) if (run_done && !(status[0] && status[1] && !status[3])) sticky_err <= 1'b1;")
if BOOT:
    w("assign LED0_N = ~hb[23]; assign LED1_N = ~(rs != R_IDLE); assign LED2_N = ~sticky_err; assign LED3_N = ~(boot_done && (&bok));   // boot build: LED3 = every plan locked, finished and gave its expected words")
else: w("assign LED0_N = ~hb[23]; assign LED1_N = ~(rs != R_IDLE); assign LED2_N = ~sticky_err; assign LED3_N = ~(status[0] & status[1]);")
w('endmodule\n`default_nettype wire')
if ANY:
    import re
    V = [re.sub(r'\.arm_k\(arm_k_v\[(\d+)\]\)', r'.arm_k(arm_k_v[\1]), .k_grant(kgrant[\1])' + (r', .k_idarm(idarm), .k_idbus(idbus), .cfg_kid_we(cfg_kid_we[\1]), .cfg_kid(cfg_kid)' if IDC else ''), l) for l in V]
if FORK:
    T = '\n'.join(V)
    def tr(a, b):
        global T
        assert T.count(a) == 1, (a[:80], T.count(a)); T = T.replace(a, b)
    tr("integer ci;", "integer ci; reg [NCELL-1:0] go_c2f, ab_c2f; wire [NCELL-1:0] lk_c2f, fl_c2f;")
    tr("go_s = 0; ab_s = 0; arm_k_v = 0;", "go_s = 0; ab_s = 0; arm_k_v = 0; go_c2f = 0; ab_c2f = 0;")
    tr("ab_c2[ci] = eng_ab && (eng_role == 2'd2); end", "ab_c2[ci] = eng_ab && (eng_role == 2'd2); go_c2f[ci] = eng_go && (eng_role == 2'd3); ab_c2f[ci] = eng_ab && (eng_role == 2'd3); end")
    tr("(eng_role == 2'd2) ? lk_c2[eng_src] : 1'b0;", "(eng_role == 2'd2) ? lk_c2[eng_src] : (eng_role == 2'd3) ? lk_c2f[eng_src] : 1'b0;")
    tr("reg [7:0] ksel = 8'd0; reg kfix", "reg [7:0] ksel2 = 8'd0; always @(posedge clk) if (eng_arm && eng_role == 2'd3) ksel2 <= eng_dst;   // second sink of a fork header (named by cell)\nreg [7:0] ksel = 8'd0; reg kfix")
    tr("if (eng_arm && (eng_port == 3'd2 || eng_port == 3'd6)) begin", "if (eng_arm && eng_role != 2'd3 && (eng_port == 3'd2 || eng_port == 3'd6)) begin")
    tr("else if (eng_clr && eng_port == 3'd2 && (kfix || !any_k)) ktaken[ksel] <= 1'b1;", "else if (eng_clr && eng_port == 3'd2 && eng_role == 2'd3) ktaken[ksel2] <= 1'b1; else if (eng_clr && eng_port == 3'd2 && (kfix || !any_k)) ktaken[ksel] <= 1'b1;")
    tr("cs <= cs + 6'd1; end end", "cs <= cs + 6'd1; end end\nwire k_vld_s2 = k_vld[ksel2], k_bit_s2 = k_bit[ksel2], k_done_s2 = k_done[ksel2];\nreg fk_used = 1'b0; always @(posedge clk) begin if (eng_start) fk_used <= 1'b0; else if (eng_arm && eng_role == 2'd3) fk_used <= 1'b1; end\nreg [31:0] word_s2 = 0; reg [5:0] cs2 = 6'd0;\nalways @(posedge clk) begin if (rst || start) begin cs2 <= 6'd0; word_s2 <= 0; end else if (k_vld_s2 && fk_used) begin word_s2[cs2[4:0]] <= k_bit_s2; cs2 <= cs2 + 6'd1; end end\nwire both_done = k_done_s && (!fk_used || k_done_s2);")
    tr("reg [31:0] word_r = 32'd0;", "reg [31:0] word_r = 32'd0; reg [31:0] word_r2 = 32'd0; reg [7:0] ksel2_r = 8'd0; reg fk_r = 1'b0;")
    tr("if (k_done_s) begin cnt <= 8'd0; rs <= R_FIN; end", "if (both_done) begin cnt <= 8'd0; rs <= R_FIN; end")
    tr("status <= {status[3], (|leak), k_done_s, eng_hok};", "status <= {status[3], (|leak), both_done, eng_hok};")
    tr("ksel_r <= ksel; rs <= R_DONE;", "ksel_r <= ksel; word_r2 <= word_s2; ksel2_r <= ksel2; fk_r <= fk_used; rs <= R_DONE;")
    tr("else if (rx_d == 8'h57) fs <= F_W;", "else if (rx_d == 8'h53) begin txq <= {8'h53, word_r2, ksel2_r, 7'd0, fk_r, 144'd0}; txn <= 5'd7; fs <= F_REPLY; end else if (rx_d == 8'h57) fs <= F_W;")
    import re
    def fk_conn(m):
        k = int(m.group(1))
        FRS = '.fr(framed), ' + ('.steer(steer), ' if FLAG2 else '')
        if FORKSET is None or k in FORKSET: return (FRS if FRAMED else '') + '.go_c2(go_c2[%d]), .go_c2f(go_c2f[%d]), .abort_c2f(ab_c2f[%d]), .c2f_locked(lk_c2f[%d]), .c2f_failed(fl_c2f[%d])' % ((k,) * 5)
        if FLAG: return FRS + ".go_c2(go_c2[%d]), .go_c2f(1'b0), .abort_c2f(1'b0), .c2f_locked(), .c2f_failed()" % k   # a plain cell of a flagged grid: the fork pins are tied off
        return m.group(0)
    T = re.sub(r'\.go_c2\(go_c2\[(\d+)\]\)', fk_conn, T)
    if FORKSET is not None:
        T = T.replace('endmodule\n`default_nettype wire', ''.join('assign lk_c2f[%d] = 1\'b0; assign fl_c2f[%d] = 1\'b0;\n' % (k, k) for k in range(NCELL) if k not in FORKSET) + 'endmodule\n`default_nettype wire')
    if FLAG:
        T = re.sub(r'\.s_bit\(sbit\[(\d+)\]\)', lambda m: '.s_h(sflag[%s]), .s_bit(sbit[%s])' % (m.group(1), m.group(1)), T)
        T = re.sub(r'\.k_tail\(k_tail\[(\d+)\]\)', lambda m: '.k_tail(k_tail[%s]), .k_h(k_h[%s])' % (m.group(1), m.group(1)), T)
    V = T.split('\n')
if SLIN or SLOUT:
    T = '\n'.join(V)
    def tr(a, b):
        global T
        assert T.count(a) == 1, (a[:80], T.count(a)); T = T.replace(a, b)
    for k in SLIN: assert HASSRC[k], 'slicein cell %d has no source role' % k
    TAB = "function [7:0] slc_tab(input [2:0] op); case (op) 3'd1: slc_tab = 8'h03; 3'd2: slc_tab = 8'hCA; 3'd3: slc_tab = 8'hE6; 3'd4: slc_tab = 8'h66; 3'd5: slc_tab = 8'hEE; 3'd6: slc_tab = 8'hB9; default: slc_tab = 8'h00; endcase endfunction   // {next-state table, output table}, index {a, state}\n"
    blk = TAB + "wire [2:0] eng_slop;\n"
    for k in sorted(SLIN):
        if INBAND:
            blk += "reg [2:0] slin_op_%d = 3'd0; reg slin_st_%d = 1'b0; wire inb_%d = (slin_op_%d == 3'd7); wire [5:0] sidx3_%d = sidx_%d + 6'd3; wire sraw_%d = inb_%d ? ((sidx3_%d <= slen && !sidx3_%d[5]) ? wsrc_%d[sidx3_%d[4:0]] : 1'b0) : sbit[%d]; wire [2:0] opeff_%d = inb_%d ? wsrc_%d[2:0] : slin_op_%d;\n" % ((k,) * 17 + (k,) * 0)
            blk += "wire [7:0] slin_t_%d = slc_tab(opeff_%d); wire [1:0] slin_i_%d = {sraw_%d, slin_st_%d}; wire slin_b_%d = (opeff_%d == 3'd0 || opeff_%d == 3'd7) ? sraw_%d : slin_t_%d[slin_i_%d];\n" % ((k,) * 11)
        elif FLAG2:
            blk += "reg [2:0] slin_op_%d = 3'd0; reg slin_st_%d = 1'b0; wire [2:0] opeff_%d = (framed && sstrip) ? wsrc_%d[2:0] : slin_op_%d; wire [7:0] slin_t_%d = slc_tab(opeff_%d); wire [1:0] slin_i_%d = {sbit[%d], slin_st_%d}; wire slin_b_%d = (sflag[%d] || opeff_%d == 3'd0 || opeff_%d == 3'd7) ? sbit[%d] : slin_t_%d[slin_i_%d];\n" % ((k,) * 17)
            if SRCID: blk = blk.replace('? wsrc_%d[2:0] :' % k, '? (srcid ? wsrc_%d[10:8] : wsrc_%d[2:0]) :' % (k, k))
        else:
            blk += "reg [2:0] slin_op_%d = 3'd0; reg slin_st_%d = 1'b0; wire [7:0] slin_t_%d = slc_tab(slin_op_%d); wire [1:0] slin_i_%d = {sbit[%d], slin_st_%d}; wire slin_b_%d = (slin_op_%d == 3'd0 || slin_op_%d == 3'd7) ? sbit[%d] : slin_t_%d[slin_i_%d];\n" % ((k,) * 4 + (k, k, k) + (k,) * 6)
        blk += "always @(posedge clk) begin if (go_s[%d]) slin_st_%d <= 1'b0; else if (sadv_s[%d]%s) slin_st_%d <= slin_t_%d[4 + slin_i_%d]; end\n" % (k, k, k, (' && !sflag[%d]' % k) if FLAG2 else '', k, k, k)
        blk += "always @(posedge clk) begin if (eng_start) slin_op_%d <= 3'd0; else if (eng_arm && eng_role == 2'd0 && eng_src == 8'd%d) slin_op_%d <= eng_slop; end   // set by the header of the route that starts at this source\n" % (k, k, k)
    if SLOUT:
        assert not FRAMED or FORK, '--framed needs --fork'
        blk += "reg [2:0] slo_op1 = 3'd0; always @(posedge clk) begin if (eng_start) slo_op1 <= 3'd0; else if (eng_arm && eng_role != 2'd3 && (eng_port == 3'd2 || eng_port == 3'd5 || eng_port == 3'd6)) slo_op1 <= eng_slop; end   // set by the header of the route to the first sink\n"
        if FRAMED:
            if FLAG: blk += "wire k_h_s = k_h[ksel]; reg [7:0] slo_cmd1 = 8'd0; reg [3:0] slo_pc1 = 4'd0; wire slo_inc1 = framed && k_h_s;\nalways @(posedge clk) begin if (rst || start) begin slo_pc1 <= 4'd0; slo_cmd1 <= 8'd0; end else if (k_vld_s && slo_inc1) begin slo_cmd1[slo_pc1[2:0]] <= k_bit_s; if (slo_pc1 != 4'd15) slo_pc1 <= slo_pc1 + 4'd1; end end   // flagged: the bits the flag marks at the first sink are its command (first three = the slice operation)\nwire [2:0] slo_opx1 = framed ? slo_cmd1[2:0] : slo_op1;\n"
            else: blk += "reg framed = 1'b0; reg [2:0] slo_cmd1 = 3'd0; reg [1:0] slo_pc1 = 2'd0; wire slo_inc1 = framed && slo_pc1 != 2'd3;\nalways @(posedge clk) begin if (rst || start) begin slo_pc1 <= 2'd0; slo_cmd1 <= 3'd0; end else if (k_vld_s && slo_inc1) begin slo_cmd1[slo_pc1] <= k_bit_s; slo_pc1 <= slo_pc1 + 2'd1; end end   // framed: the first three bits at the first sink are its command\nwire [2:0] slo_opx1 = framed ? slo_cmd1 : slo_op1;\n"
        else: blk += "wire [2:0] slo_opx1 = slo_op1; wire slo_inc1 = 1'b0;\n"
        blk += "reg slo_st1 = 1'b0; wire [7:0] slo_t1 = slc_tab(slo_opx1); wire [1:0] slo_i1 = {k_bit_s, slo_st1}; wire slo_b1 = (slo_opx1 == 3'd0 || slo_opx1 == 3'd7) ? k_bit_s : slo_t1[slo_i1];\n"
        blk += "always @(posedge clk) begin if (rst || start) slo_st1 <= 1'b0; else if (k_vld_s && !slo_inc1) slo_st1 <= slo_t1[4 + slo_i1]; end\n"
        tr("word_s[cs[4:0]] <= k_bit_s;", "word_s[cs[4:0]] <= slo_b1;")
        if FRAMED: tr("else if (k_vld_s) begin word_s[cs[4:0]] <= slo_b1;", "else if (k_vld_s && !slo_inc1) begin word_s[cs[4:0]] <= slo_b1;")
    tr("reg [31:0] word_s = 0; reg [5:0] cs = 6'd0;", blk + "reg [31:0] word_s = 0; reg [5:0] cs = 6'd0;")
    if SLOUT and FORK:
        fr2 = ("wire k_h_s2 = k_h[ksel2]; reg [7:0] slo_cmd2 = 8'd0; reg [3:0] slo_pc2 = 4'd0; wire slo_inc2 = framed && k_h_s2;\nalways @(posedge clk) begin if (rst || start) begin slo_pc2 <= 4'd0; slo_cmd2 <= 8'd0; end else if (k_vld_s2 && fk_used && slo_inc2) begin slo_cmd2[slo_pc2[2:0]] <= k_bit_s2; if (slo_pc2 != 4'd15) slo_pc2 <= slo_pc2 + 4'd1; end end\nwire [2:0] slo_opx2 = framed ? slo_cmd2[2:0] : slo_op2;\n" if FLAG else "reg [2:0] slo_cmd2 = 3'd0; reg [1:0] slo_pc2 = 2'd0; wire slo_inc2 = framed && slo_pc2 != 2'd3;\nalways @(posedge clk) begin if (rst || start) begin slo_pc2 <= 2'd0; slo_cmd2 <= 3'd0; end else if (k_vld_s2 && fk_used && slo_inc2) begin slo_cmd2[slo_pc2] <= k_bit_s2; slo_pc2 <= slo_pc2 + 2'd1; end end\nwire [2:0] slo_opx2 = framed ? slo_cmd2 : slo_op2;\n") if FRAMED else "wire [2:0] slo_opx2 = slo_op2; wire slo_inc2 = 1'b0;\n"
        tr("reg [31:0] word_s2 = 0; reg [5:0] cs2 = 6'd0;", "reg [2:0] slo_op2 = 3'd0; always @(posedge clk) begin if (eng_start) slo_op2 <= 3'd0; else if (eng_arm && eng_role == 2'd3 && eng_port == 3'd2) slo_op2 <= eng_slop; end\n" + fr2 + "reg slo_st2 = 1'b0; wire [7:0] slo_t2 = slc_tab(slo_opx2); wire [1:0] slo_i2 = {k_bit_s2, slo_st2}; wire slo_b2 = (slo_opx2 == 3'd0 || slo_opx2 == 3'd7) ? k_bit_s2 : slo_t2[slo_i2];\nalways @(posedge clk) begin if (rst || start) slo_st2 <= 1'b0; else if (k_vld_s2 && fk_used && !slo_inc2) slo_st2 <= slo_t2[4 + slo_i2]; end\nreg [31:0] word_s2 = 0; reg [5:0] cs2 = 6'd0;")
        tr("word_s2[cs2[4:0]] <= k_bit_s2;", "word_s2[cs2[4:0]] <= slo_b2;")
        if FRAMED: tr("else if (k_vld_s2 && fk_used) begin word_s2[cs2[4:0]] <= slo_b2;", "else if (k_vld_s2 && fk_used && !slo_inc2) begin word_s2[cs2[4:0]] <= slo_b2;")
    if FRAMED: tr("reg run_go = 1'b0, run_done = 1'b0;", "reg run_go = 1'b0, run_done = 1'b0;\nalways @(posedge clk) if (rs == SW_APP && ph == 2'd0) " + ("begin framed <= rdata[8]; ngrp <= rdata[11:9]; sstrip <= rdata[12]; steer <= rdata[13]; end" if FLAG2 else "framed <= rdata[8];"))
    tr("wf_hdr_eng_v1 #(.TMO(199)) eng (", "wf_hdr_eng_v2 #(.TMO(199)) eng (.slop(eng_slop), ")
    for k in SLIN: tr(".s_bit(sbit[%d])" % k, ".s_bit(slin_b_%d)" % k)
    V = T.split('\n')
if IDS2:
    assert IDC and FORK, '--ids2 needs --idcell and --fork'
    T = '\n'.join(V)
    def trr(a, b):
        global T
        assert T.count(a) == 1, (a[:90], T.count(a)); T = T.replace(a, b)
    trr("reg [7:0] ksel2 = 8'd0; always @(posedge clk) if (eng_arm && eng_role == 2'd3) ksel2 <= eng_dst;", "reg [7:0] ksel2 = 8'd0;")
    trr("reg [7:0] ksel = 8'd0; reg kfix = 1'b0; always @(posedge clk) begin if (!eng_arm) kfix <= 1'b0; if (eng_arm && eng_role != 2'd3 && (eng_port == 3'd2 || eng_port == 3'd6)) begin if (!any_k && eng_port == 3'd2) ksel <= eng_dst; else if (!kfix && kany) begin ksel <= kwin; kfix <= 1'b1; end end end",
        "reg [7:0] ksel = 8'd0; reg kfix = 1'b0; always @(posedge clk) begin if (!eng_arm) kfix <= 1'b0; if (eng_arm && eng_role == 2'd3 && eng_port != 3'd6) ksel2 <= eng_dst; if (eng_arm && eng_role == 2'd3 && eng_port == 3'd6 && !kfix && kany) begin ksel2 <= kwin; kfix <= 1'b1; end if (eng_arm && eng_role != 2'd3 && (eng_port == 3'd2 || eng_port == 3'd6)) begin if (!any_k && eng_port == 3'd2) ksel <= eng_dst; else if (!kfix && kany) begin ksel <= kwin; kfix <= 1'b1; end end end   // v23: the second sink by cell (port 2) or by the scout-carried ID (port 6)")
    trr("else if (eng_clr && eng_port == 3'd2 && eng_role == 2'd3) ktaken[ksel2] <= 1'b1;", "else if (eng_clr && eng_port == 3'd2 && eng_role == 2'd3) ktaken[ksel2] <= 1'b1; else if (eng_clr && eng_port == 3'd6 && eng_role == 2'd3 && kfix) ktaken[ksel2] <= 1'b1;")
    V = T.split('\n')
if EBUF:
    import re
    T = '\n'.join(V)
    byrow = H > W
    GI = (lambda c: c // W) if byrow else (lambda c: c % W); NG = (H if byrow else W)
    sigs = [('eng_arm', 1), ('eng_go', 1), ('eng_ab', 1), ('eng_dst', 8), ('eng_src', 8), ('eng_port', 3), ('eng_role', 2), ('halt', 1), ('clr_all', 1)]
    for nm in ('any_k', 'tfree'):
        if re.search(r'wire %s\b|wire \w+ = .*\b%s =|wire %s =' % (nm, nm, nm), T) or ('wire any_k' in T if nm == 'any_k' else 'tfree =' in T): sigs.append((nm, 1))
    if 'wire [7:0] idc' in T or 'reg [7:0] idc' in T: sigs.append(('idc', 8))
    BW = sum(wd for _, wd in sigs)
    a = T.index("always @* begin\n  go_c2 = 0;")
    blk = "// ---- ebuf: one LUT-buffered copy of the engine address wires per group of cells (ledger #2063)\nwire [NCELL-1:0] dst_hit, src_hit;\n"
    for g in range(NG):
        off = 0; names = []
        for nm, wd in sigs: names.append(nm); off += wd
        blk += "wire [%d:0] eb_i%d = {%s}; wire [%d:0] eb_o%d; %s #(.N(%d)) eb%d (%s.i(eb_i%d), .o(eb_o%d));\n" % (BW - 1, g, ', '.join(reversed(names)), BW - 1, g, 'wf_ebufr_v1' if EBUFR else 'wf_ebuf_v1', BW, g, '.clk(clk), ' if EBUFR else '', g, g)
        off = 0
        for nm, wd in sigs:
            blk += "wire %s%s_g%d = eb_o%d[%d%s];\n" % ('' if wd == 1 else '[%d:0] ' % (wd - 1), nm, g, g, off + wd - 1, '' if wd == 1 else ':%d' % off); off += wd
    if IDGRP:
        for g in range(NG): blk += "wire idarm_g%d = eng_arm_g%d && (eng_port_g%d == 3'd6); wire [7:0] idbus_g%d = eng_dst_g%d;\n" % (g, g, g, g, g)
    for k in range(NCELL): blk += "assign dst_hit[%d] = (eng_dst_g%d == 8'd%d); assign src_hit[%d] = (eng_src_g%d == 8'd%d);\n" % (k, GI(k), k, k, GI(k), k)
    st = T.index("  for (ci = 0; ci < NCELL; ci = ci + 1) begin\n", a); bd0 = st + len("  for (ci = 0; ci < NCELL; ci = ci + 1) begin\n"); bd1 = T.index("\n  end\nend", bd0)
    body = T[bd0:bd1]; un = ''
    names = [n for n, _ in sigs]
    for k in range(NCELL):
        b = re.sub(r'\bci\b', str(k), body)
        b = re.sub(r'\b(%s)\b' % '|'.join(n for n in names if n not in ('halt', 'clr_all')), lambda m: '%s_g%d' % (m.group(1), GI(k)), b)
        un += b + '\n'
    T = T[:a] + blk + T[a:st] + un.rstrip('\n') + T[bd1 + len('\n  end'):]
    for old, new in (('got_a2[eng_dst]', '(|(got_a2 & dst_hit))'), ('got_b2[eng_dst]', '(|(got_b2 & dst_hit))'), ('hdr_k[eng_dst]', '(|(hdr_k & dst_hit))'), ('lk_s[eng_src]', '(|(lk_s & src_hit))'), ('lk_c2[eng_src]', '(|(lk_c2 & src_hit))'), ('lk_c2f[eng_src]', '(|(lk_c2f & src_hit))')):
        if old in T: T = T.replace(old, new)
    cnt = [0]
    def hc(m): cnt[0] += 1; k = int(m.group(1)); return 'u_c%d (.clk(clk), .rst(rst), .halt(halt_g%d), .clr_all(clr_all_g%d)' % (k, GI(k), GI(k))
    T = re.sub(r'u_c(\d+) \(\.clk\(clk\), \.rst\(rst\), \.halt\(halt\), \.clr_all\(clr_all\)', hc, T); assert cnt[0] == NCELL, cnt
    if IDGRP:
        nl = []; ci = 0
        for ln in T.split('\n'):
            mm = re.search(r' u_c(\d+) \(', ln)
            if mm and '.k_idarm(idarm)' in ln and '.k_idbus(idbus)' in ln: g = GI(int(mm.group(1))); ln = ln.replace('.k_idarm(idarm)', '.k_idarm(idarm_g%d)' % g).replace('.k_idbus(idbus)', '.k_idbus(idbus_g%d)' % g); ci += 1
            nl.append(ln)
        assert ci == NCELL, ci; T = '\n'.join(nl)
    V = T.split('\n')
if HOLD:
    import re
    T = '\n'.join(V)
    T = re.sub(r'(u_c(\d+) \(\.clk\(clk\), )\.rst\(rst\)', r'\1.rst(rst_c)', T)
    T = re.sub(r'\.arm_k\(arm_k_v\[(\d+)\]\)', r'.hold_i(mode_hold), .keep_i(mode_keep), .rel_i(mode_rel), .resend(rs_s[\1]), .arm_k(arm_k_v[\1])', T)
    T = re.sub(r'if \(go_s\[(\d+)\]\) sidx_(\d+) <=', r'if (go_s[\1] || rs_s[\1]) sidx_\2 <=', T)
    a = 'reg [7:0] ksel = 8\'d0; reg kfix = 1\'b0; always @(posedge clk) begin if (!eng_arm) kfix <= 1\'b0;'; assert T.count(a) == 1
    T = T.replace(a, a + ' if (ksel_ld) ksel <= ksel_cfg;   // v27: a KEEP run reads out the sink in the config word bits 31:24 unless a header names another\n  ')
    for nm in ('got_sel', 'lk_sel'):
        i = T.index('wire %s = ' % nm); j = T.index(';\n', i); T = T[:i] + 'wire %s = (eng_role == 2\'d1) | (' % nm + T[i + len('wire %s = ' % nm):j] + ')' + T[j:]
    b = "  if (rs == SW_APP && ph == 2'd0) slen <= rdata[5:0];" if not SRCID else "  if (rs == SW_APP && ph == 2'd0) begin slen <= rdata[5:0]; srcid <= rdata[14]; end"; assert T.count(b) == 1
    T = T.replace(b, b + "\n  // v27: khold = the sinks that hold a path when the header phase starts\n  ")
    T = T.replace('endmodule', "assign ksel_ld = (rs == SW_APP && ph == 2'd0); assign ksel_cfg = rdata[31:24];\nalways @(posedge clk) if (por) khold <= 0; else if (eng_start) khold <= hdr_k;\nendmodule", 1) if False else T
    i = T.rindex('endmodule'); T = T[:i] + "assign ksel_ld = (rs == SW_APP && ph == 2'd0); assign ksel_cfg = rdata[31:24];\nalways @(posedge clk) if (por) khold <= 0; else if (eng_start) khold <= hdr_k;\n" + T[i:]
    V = T.split('\n')
if ROUTES:
    T = '\n'.join(V)
    srcs = [k for k in range(NCELL) if HASSRC[k]]
    b = ["// ---------------- v28: the route table (8 records)",
     "reg [7:0] rbase = 8'd0; reg [7:0] rt_src [0:7]; reg [7:0] rt_snk [0:7]; reg [7:0] rt_v = 8'd0, rt_h = 8'd0, rt_new = 8'd0; reg rs_bad = 1'b0;",
     "wire [2:0] rt_ix = rbase[2:0] + eng_nh[2:0];",
     "integer ri; initial for (ri = 0; ri < 8; ri = ri + 1) begin rt_src[ri] = 8'd0; rt_snk[ri] = 8'd0; end",
     "always @(posedge clk) begin",
     "  if (ksel_ld) rbase <= rdata[23:16];",
     "  if (por) begin rt_v <= 8'd0; rt_h <= 8'd0; rt_new <= 8'd0; end",
     "  else if (eng_start) begin rt_new <= 8'd0; if (!mode_keep) rt_v <= 8'd0; else rt_v <= rt_v & rt_h; end",
     "  else begin",
     "    if (eng_clr && eng_role == 2'd0) begin rt_v[rt_ix] <= 1'b1; rt_h[rt_ix] <= mode_hold; rt_new[rt_ix] <= 1'b1; rt_src[rt_ix] <= eng_src; rt_snk[rt_ix] <= ksel; end",
     "    if (start && mode_rel) for (ri = 0; ri < 8; ri = ri + 1) if (rt_new[ri] || rs_s[rt_src[ri]]) rt_v[ri] <= 1'b0;",
     "  end",
     "end"]
    # a resend asked of a source without a valid record
    for k in srcs:
        b.append("wire srv_%d = |{%s};" % (k, ', '.join("(rt_v[%d] && rt_src[%d] == 8'd%d)" % (i, i, k) for i in range(8))))
    b.append("wire rs_badnow = %s;" % ' | '.join("(rs_s[%d] & ~srv_%d)" % (k, k) for k in srcs))
    b.append("always @(posedge clk) if (eng_start) rs_bad <= 1'b0; else if (rs_badnow) rs_bad <= 1'b1;")
    b.append("wire [199:0] rt_reply = {8'h54, " + ', '.join("rt_v[%d], rt_h[%d], 6'd0, rt_src[%d], rt_snk[%d]" % (i, i, i, i) for i in range(8)) + "};")
    T = T[:T.rindex('endmodule')] + '\n'.join(b) + '\n' + T[T.rindex('endmodule'):]
    a = "else if (rx_d == 8'h57) fs <= F_W;"; assert T.count(a) == 1
    T = T.replace(a, "else if (rx_d == 8'h54) begin txq <= rt_reply; txn <= 5'd25; fs <= F_REPLY; end " + a)
    a = "3'd0, wst"; assert T.count(a) == 1
    T = T.replace(a, "2'd0, rs_bad, wst")
    V = T.split('\n')
if TOL:
    T = '\n'.join(V)
    assert T.count('wf_mut2_v20 #') > 0
    T = T.replace('wf_mut2_v20 #', 'wf_mut2_v21 #').replace('.hold_i(mode_hold)', '.hold_i(mode_hold), .tick_i(tick)')
    # the table shows only the records whose source still holds its route
    T = T.replace('wire srv_', 'wire srv_', 1)
    i0 = T.index('wire srv_')
    T = T[:i0] + "wire [7:0] rt_vm; genvar gi; generate for (gi = 0; gi < 8; gi = gi + 1) begin : rtm assign rt_vm[gi] = rt_v[gi] & lk_s[rt_src[gi]]; end endgenerate\n" + T[i0:]
    import re as _re
    T = _re.sub(r'^(wire srv_.*|wire \[199:0\] rt_reply.*)$', lambda m: m.group(1).replace('rt_v[', 'rt_vm['), T, flags=_re.M)
    ex = ["// ---------------- v29: the time-out tick (TOL = RAM word 0xC1, 0 = off)",
          "reg [23:0] tolr = 24'd0; always @(posedge clk) if (h_we && h_addr == 8'hC1) tolr <= h_wd[23:0];",
          "reg [23:0] tgc = 24'd0; always @(posedge clk) if (tolr == 24'd0) tgc <= 24'd0; else if (tgc == 24'd0) tgc <= tolr - 24'd1; else tgc <= tgc - 24'd1;",
          "wire tick = (tolr != 24'd0) && (tgc == 24'd0);"]
    i = T.rindex('endmodule'); T = T[:i] + '\n'.join(ex) + '\n' + T[i:]
    V = T.split('\n')
if STREAM:
    T = '\n'.join(V)
    def rp(a, b, c=1):
        global T
        assert T.count(a) == c, (a[:70], T.count(a)); T = T.replace(a, b)
    rtv = 'rt_vm' if TOL else 'rt_v'
    rp('start = eng_done;', 'start = eng_done | sx_start;')
    rp('wire halt = eng_halt,', 'wire sx_start; wire sx_kld; wire sx_ld; wire [7:0] sx_snk, sx_src; wire [31:0] sx_word;\nwire halt = eng_halt,')
    for k in range(NCELL):
        if HASSRC[k]:
            a = "assign rs_s[%d] = start & mode_keep & wsrc_%d[31];" % (k, k)
            rp(a, "assign rs_s[%d] = (eng_done & mode_keep & wsrc_%d[31]) | (sx_start & sx_src == 8'd%d);" % (k, k, k))
            a = "if (ld_src[%d]) wsrc_%d <= rdata;" % (k, k)
            rp(a, "if (ld_src[%d]) wsrc_%d <= rdata; else if (sx_ld && sx_src == 8'd%d) wsrc_%d <= sx_word;" % (k, k, k, k))
    rp(' if (ksel_ld) ksel <= ksel_cfg;', ' if (sx_kld) ksel <= sx_snk; else if (ksel_ld) ksel <= ksel_cfg;')
    rp("localparam [3:0] F_IDLE = 4'd0,", "localparam [4:0] F_IDLE = 5'd0,")
    rp("reg [3:0] fs = F_IDLE;", "reg [4:0] fs = F_IDLE;")
    rp("F_REPLY = 4'd8;", "F_REPLY = 4'd8; localparam [4:0] F_U0 = 5'd10, F_UD = 5'd11, F_P0 = 5'd12, F_P1 = 5'd13, F_P2 = 5'd14, F_Y0 = 5'd15, F_Y1 = 5'd16, F_Y2 = 5'd17, F_Y3 = 5'd18, F_Y4 = 5'd19;")
    rp("tx_start <= 1'b0; run_go <= 1'b0; h_we <= 1'b0; h_re <= 1'b0;", "tx_start <= 1'b0; run_go <= 1'b0; h_we <= 1'b0; h_re <= 1'b0; uw <= 1'b0; sx_go <= 1'b0;")
    rp("else if (rx_d == 8'h57) fs <= F_W;", "else if (rx_d == 8'h55) begin bc <= 3'd0; fs <= F_U0; end else if (rx_d == 8'h50) begin bc <= 3'd0; fs <= F_P0; end else if (rx_d == 8'h59) begin bc <= 3'd0; fs <= F_Y0; end else if (rx_d == 8'h57) fs <= F_W;")
    states = """    F_U0:   if (rx_v) begin bc <= bc + 3'd1; if (bc == 3'd0) un_h <= rx_d; else begin un <= {un_h[1:0], rx_d}; ua <= 10'd0; ub <= 2'd0; bc <= 3'd0; fs <= ({un_h[1:0], rx_d} == 10'd0 || {un_h[1:0], rx_d} > 10'd512) ? F_UD + 5'd0 : F_UD; if ({un_h[1:0], rx_d} == 10'd0 || {un_h[1:0], rx_d} > 10'd512) begin txq <= {8'h55, 8'hFF, 184'd0}; txn <= 5'd2; fs <= F_REPLY; end end end
    F_UD:   if (rx_v) begin uacc <= {uacc[23:0], rx_d}; ub <= ub + 2'd1; if (ub == 2'd3) begin uw_d <= {uacc[23:0], rx_d}; uwa <= ua[8:0]; uw <= 1'b1; ua <= ua + 10'd1; if (ua + 10'd1 == un) begin txq <= {8'h55, 6'd0, un, 176'd0}; txn <= 5'd3; fs <= F_REPLY; end end end
    F_P0:   if (rx_v) begin bc <= bc + 3'd1; if (bc == 3'd0) pr <= rx_d[2:0]; else if (bc == 3'd1) pn_h <= rx_d; else begin pn <= {pn_h[1:0], rx_d}; bc <= 3'd0;
               if (RTV[pr] && rt_h[pr] && rs == R_IDLE && ({pn_h[1:0], rx_d} != 10'd0) && ({pn_h[1:0], rx_d} <= 10'd512)) begin mode_keep <= 1'b1; mode_rel <= 1'b0; stall_en <= 1'b0; sx_srcr <= rt_src[pr]; sx_snkr <= rt_snk[pr]; sx_n <= {pn_h[1:0], rx_d}; sx_go <= 1'b1; fs <= F_P1; end
               else begin txq <= {8'h50, 8'h01, 32'd0, 152'd0}; txn <= 5'd6; fs <= F_REPLY; end end end
    F_P1:   fs <= F_P2;
    F_P2:   if (!sx_busy) begin txq <= {8'h50, 5'd0, sx_stat, 6'd0, sx_cnt, sx_clk, 152'd0}; txn <= 5'd6; fs <= F_REPLY; end
    F_Y0:   if (rx_v) begin bc <= bc + 3'd1; if (bc == 3'd0) pn_h <= rx_d; else begin yn <= {pn_h[1:0], rx_d}; yi <= 10'd0; ya <= 9'd0; bc <= 3'd0; fs <= F_Y1; end end
    F_Y1:   if (!tx_busy && !tx_start) begin tx_data <= 8'h59; tx_start <= 1'b1; fs <= (yn == 10'd0 || yn > 10'd512) ? F_IDLE : F_Y2; end
    F_Y2:   begin ysh <= yq; yb <= 2'd0; fs <= F_Y3; end
    F_Y3:   if (!tx_busy && !tx_start) begin tx_data <= ysh[31:24]; tx_start <= 1'b1; ysh <= {ysh[23:0], 8'h00}; yb <= yb + 2'd1; if (yb == 2'd3) begin yi <= yi + 10'd1; ya <= yi[8:0] + 9'd1; fs <= (yi + 10'd1 == yn) ? F_IDLE : F_Y4; end end
    F_Y4:   fs <= F_Y2;
""".replace('RTV', rtv)
    rp("    default: fs <= F_IDLE;", states + "    default: fs <= F_IDLE;")
    ex = r"""// ---------------- v30: the serial buffer (U upload, P play, Y read back)
reg uw = 1'b0; reg [8:0] uwa = 9'd0; reg [31:0] uw_d = 32'd0; reg [9:0] un = 10'd0, ua = 10'd0; reg [1:0] ub = 2'd0, yb = 2'd0; reg [1:0] un_h = 2'd0, pn_h = 2'd0; reg [31:0] uacc = 32'd0, ysh = 32'd0; reg [2:0] pr = 3'd0; reg [9:0] pn = 10'd0, yn = 10'd0, yi = 10'd0; reg [8:0] ya = 9'd0; wire [31:0] yq;
wire [8:0] tx_a = uw ? uwa : sx_i; wire [8:0] rx_a = (sxs == 3'd5) ? sx_i : ya;
wf_bram_v1 #(.NB(16), .AW(9)) txram (.clk(clk), .a(tx_a), .we(uw), .wd(uw_d), .q(sx_wq));
wf_bram_v1 #(.NB(16), .AW(9)) rxram (.clk(clk), .a(rx_a), .we(sxs == 3'd5), .wd(word_s), .q(yq));
reg sx_go = 1'b0, sx_busy = 1'b0; reg [2:0] sxs = 3'd0; reg [9:0] sx_n = 10'd0, sx_cnt = 10'd0; reg [8:0] sx_i = 9'd0; reg [7:0] sx_srcr = 8'd0, sx_snkr = 8'd0; reg [11:0] sx_to = 12'd0; reg [2:0] sx_stat = 3'd0; reg [15:0] sx_clk = 16'd0; wire [31:0] sx_wq;
assign sx_word = sx_wq; assign sx_src = sx_srcr; assign sx_snk = sx_snkr;
assign sx_kld = (sxs == 3'd1); assign sx_ld = (sxs == 3'd2); assign sx_start = (sxs == 3'd3);
always @(posedge clk) begin
  if (por) begin sxs <= 3'd0; sx_busy <= 1'b0; end
  else case (sxs)
    3'd0: if (sx_go) begin sxs <= 3'd1; sx_busy <= 1'b1; sx_i <= 9'd0; sx_cnt <= 10'd0; sx_stat <= 3'd0; sx_clk <= 16'd0; sx_to <= 12'd0; end else sx_busy <= 1'b0;
    3'd1: begin sx_clk <= sx_clk + 16'd1; sxs <= 3'd2; end
    3'd2: begin sx_clk <= sx_clk + 16'd1; sxs <= 3'd3; end
    3'd3: begin sx_clk <= sx_clk + 16'd1; sxs <= 3'd4; sx_to <= 12'd0; end
    3'd4: begin sx_clk <= sx_clk + 16'd1; if (k_done_s) sxs <= 3'd5; else if (sx_to == 12'd4000) begin sx_stat <= 3'd2; sxs <= 3'd0; end else sx_to <= sx_to + 12'd1; end
    3'd5: begin sx_clk <= sx_clk + 16'd1; sxs <= 3'd6; end
    3'd6: begin sx_clk <= sx_clk + 16'd1; sx_cnt <= sx_cnt + 10'd1; sx_i <= sx_i + 9'd1; if (sx_cnt + 10'd1 == sx_n) sxs <= 3'd0; else sxs <= 3'd1; end
    default: sxs <= 3'd0;
  endcase
end
"""
    if SHARED:
        a1 = "wire [8:0] tx_a = uw ? uwa : sx_i; wire [8:0] rx_a = (sxs == 3'd5) ? sx_i : ya;\n"
        a2 = "wf_bram_v1 #(.NB(16), .AW(9)) txram (.clk(clk), .a(tx_a), .we(uw), .wd(uw_d), .q(sx_wq));\nwf_bram_v1 #(.NB(16), .AW(9)) rxram (.clk(clk), .a(rx_a), .we(sxs == 3'd5), .wd(word_s), .q(yq));\n"
        assert ex.count(a1 + a2) == 1
        ex = ex.replace(a1 + a2, "wire [8:0] bf_a = uw ? uwa : (sx_busy ? sx_i : ya); wire bf_we = uw | (sxs == 3'd5); wire [31:0] bf_d = uw ? uw_d : word_s;\nwf_bram_v1 #(.NB(16), .AW(9)) bufram (.clk(clk), .a(bf_a), .we(bf_we), .wd(bf_d), .q(sx_wq)); assign yq = sx_wq;   // ONE buffer RAM (--sharedbuf)\n")
    i = T.rindex('endmodule'); T = T[:i] + ex + T[i:]
    V = T.split('\n')
if CELLS:
    T = '\n'.join(V)
    import re as _rc
    old = 'wf_mut2_v21 #' if TOL else 'wf_mut2_v20 #'; new = 'wf_mut2_v23 #' if TOL else 'wf_mut2_v22 #'
    assert T.count(old) > 0; T = T.replace(old, new)
    T = _rc.sub(r"\.leak\(leak\[(\d+)\]\)", lambda m: ".leak(leak[%s]), .lkv(lkv[%d:%d])" % (m.group(1), 2 * int(m.group(1)) + 1, 2 * int(m.group(1))), T)
    a = "wire eng_halt, eng_clr,"; assert T.count(a) == 1
    T = T.replace(a, "wire [%d:0] lkv; " % (2 * NCELL - 1) + a)
    rtv2 = 'rt_vm' if TOL else 'rt_v'
    b = ["// ---------------- v33: the cell list of each route (two lock bits per cell)",
         "reg [127:0] cvec [0:7]; reg [127:0] lkbase = 128'd0;",
         "wire [127:0] lknow = %s;" % ("lkv" if 2 * NCELL == LW else "{%d'd0, lkv}" % (LW - 2 * NCELL)),
         "integer ci2; initial for (ci2 = 0; ci2 < 8; ci2 = ci2 + 1) cvec[ci2] = 128'd0;",
         "// the engine pulses clr_all when a header has locked its path: the cells locked since the last pulse are the cells of that route",
         "always @(posedge clk) begin",
         "  if (por) lkbase <= 128'd0;",
         "  else if (eng_start) lkbase <= mode_keep ? lknow : 128'd0;",
         "  else if (eng_clr) begin if (eng_role == 2'd0) cvec[rt_ix] <= lknow & ~lkbase; lkbase <= lknow; end",
         "end",
         "wire [127:0] cw = cvec[rx_d[2:0]]; wire [63:0] cwa, cwb;",
         "genvar gk; generate for (gk = 0; gk < 64; gk = gk + 1) begin : cdi assign cwa[gk] = (gk < %d) ? cw[2 * gk] : 1'b0; assign cwb[gk] = (gk < %d) ? cw[2 * gk + 1] : 1'b0; end endgenerate" % (NCELL, NCELL),
         "wire [199:0] cl_reply = {8'h43, 5'd0, rx_d[2:0], %s[rx_d[2:0]], rt_h[rx_d[2:0]], 6'd0, cwa, cwb, 48'd0};" % rtv2]
    T = T[:T.rindex('endmodule')] + '\n'.join(b) + '\n' + T[T.rindex('endmodule'):]
    a = "else if (rx_d == 8'h57) fs <= F_W;"; assert T.count(a) == 1
    T = T.replace(a, "else if (rx_d[7:3] == 5'b10000) begin txq <= cl_reply; txn <= 5'd19; fs <= F_REPLY; end " + a)
    V = T.split('\n')
if COFF:
    T = '\n'.join(V)
    import re as _rc
    old = 'wf_mut2_v21 #' if TOL else 'wf_mut2_v20 #'; new = 'wf_mut2_v25 #' if TOL else 'wf_mut2_v24 #'
    assert T.count(old) > 0; T = T.replace(old, new)
    T = _rc.sub(r"\.leak\(leak\[(\d+)\]\)", lambda m: ".leak(leak[%s]), .lkv(lkv[%d:%d]), .fcv(fcv[%d:%d])" % (m.group(1), 2 * int(m.group(1)) + 1, 2 * int(m.group(1)), 12 * int(m.group(1)) + 11, 12 * int(m.group(1))), T)
    a = "wire eng_halt, eng_clr,"; assert T.count(a) == 1
    T = T.replace(a, "wire [%d:0] lkv; wire [%d:0] fcv; " % (2 * NCELL - 1, 12 * NCELL - 1) + a)
    rtv2 = 'rt_vm' if TOL else 'rt_v'
    ncase = []
    for c in range(NCELL):
        q, r = c % W, c // W
        for f in range(6):
            nq, nr = q + DQR[f][0], r + DQR[f][1]
            if 0 <= nq < W and 0 <= nr < H: ncase.append("      {6'd%d, 3'd%d}: nbr = {1'b1, 6'd%d};" % (c, f, nr * W + nq))
    fcase = ["      6'd%d: fsel = {lkv[%d:%d], fcv[%d:%d]};" % (c, 2 * c + 1, 2 * c, 12 * c + 11, 12 * c) for c in range(NCELL)]
    b = ["// ---------------- v34: the route record as offsets (walker)",
         "function [6:0] nbr(input [5:0] c, input [2:0] f);   // {valid, cell} of the neighbour of cell c through face f",
         "  begin nbr = 7'd0; case ({c, f})"] + ncase + ["      default: nbr = 7'd0; endcase end", "endfunction",
         "function [13:0] fsel(input [5:0] c);   // {lock b, lock a, out b, in b, out a, in a} of cell c",
         "  begin fsel = 14'd0; case (c)"] + fcase + ["      default: fsel = 14'd0; endcase end", "endfunction",
         "reg [87:0] orec [0:7]; integer oi2; initial for (oi2 = 0; oi2 < 8; oi2 = oi2 + 1) orec[oi2] = 88'd0;",
         "reg [2:0] ws = 3'd0; reg [5:0] w_s = 6'd0, w_c = 6'd0, w_first = 6'd0; reg [2:0] w_f = 3'd0, w_in = 3'd0, w_in1 = 3'd0, w_ix = 3'd0; reg w_nv = 1'b0, w_bank = 1'b0, w_tr = 1'b0, w_ovr = 1'b0; reg [4:0] w_cnt = 5'd0; reg [71:0] w_offs = 72'd0; reg [13:0] w_fv = 14'd0;",
         "wire [2:0] w_opp = (w_f >= 3'd3) ? (w_f - 3'd3) : (w_f + 3'd3);",
         "wire [2:0] w_ina = w_fv[2:0], w_outa = w_fv[5:3], w_inb = w_fv[8:6], w_outb = w_fv[11:9]; wire w_lka = w_fv[12], w_lkb = w_fv[13];",
         "wire [2:0] w_out = w_bank ? w_outb : w_outa; wire [2:0] w_ino = w_bank ? w_inb : w_ina; wire w_lko = w_bank ? w_lkb : w_lka;",
         "wire [3:0] w_dif = {1'b0, w_out} + 4'd6 - {1'b0, w_in}; wire [2:0] w_off = (w_dif >= 4'd6) ? (w_dif - 4'd6) : w_dif[2:0];",
         "wire [2:0] w_nin = (w_out >= 3'd3) ? (w_out - 3'd3) : (w_out + 3'd3);",
         "wire [6:0] w_n1 = nbr(w_s, w_f), w_n2 = nbr(w_c, w_out);",
         "always @(posedge clk) begin",
         "  w_fv <= fsel(w_c);",
         "  if (por) begin ws <= 3'd0; w_ovr <= 1'b0; end",
         "  else begin",
         "    if (eng_start) w_ovr <= 1'b0;",
         "    case (ws)",
         "      3'd0: if (eng_clr && eng_role == 2'd0) begin w_s <= eng_src[5:0]; w_f <= 3'd0; w_ix <= rt_ix; w_offs <= 72'd0; w_cnt <= 5'd0; w_tr <= 1'b0; ws <= 3'd1; end",
         "      3'd1: begin w_c <= w_n1[5:0]; w_nv <= w_n1[6]; ws <= 3'd2; end                      // look at the neighbour of the source through face w_f",
         "      3'd2: ws <= 3'd3;                                                                    // w_fv catches up",
         "      3'd3: begin                                                                          // first cell: a locked slot whose in-face points back at the source",
         "        if (w_nv && w_lka && w_ina == w_opp) begin w_bank <= 1'b0; w_first <= w_c; w_in <= w_opp; w_in1 <= w_opp; ws <= 3'd4; end",
         "        else if (w_nv && w_lkb && w_inb == w_opp) begin w_bank <= 1'b1; w_first <= w_c; w_in <= w_opp; w_in1 <= w_opp; ws <= 3'd4; end",
         "        else if (w_f == 3'd5) begin orec[w_ix] <= 88'd0; ws <= 3'd0; end                   // no first cell: empty record",
         "        else begin w_f <= w_f + 3'd1; ws <= 3'd1; end end",
         "      3'd4: begin                                                                          // one hop: offset of the cell w_c, then step to the next cell",
         "        w_offs <= {w_offs[68:0], w_off}; w_cnt <= w_cnt + 5'd1; w_c <= w_n2[5:0]; w_nv <= w_n2[6]; w_in <= w_nin;",
         "        if (w_cnt == 5'd23) begin w_tr <= 1'b1; ws <= 3'd6; end else ws <= 3'd5; end",
         "      3'd5: ws <= 3'd7;",
         "      3'd7: begin if (w_nv && w_lko && w_ino == w_in) ws <= 3'd4; else ws <= 3'd6; end   // the next cell is on the path, or it is the sink",
         "      3'd6: begin orec[w_ix] <= {w_first, w_in1, w_bank, w_tr, w_cnt, w_offs}; ws <= 3'd0; end",
         "      default: ws <= 3'd0;",
         "    endcase",
         "    if (eng_clr && eng_role == 2'd0 && ws != 3'd0) w_ovr <= 1'b1;",
         "  end",
         "end",
         "wire [87:0] ow = orec[rx_d[2:0]];",
         "wire [199:0] cl_reply = {8'h43, 5'd0, rx_d[2:0], %s[rx_d[2:0]], rt_h[rx_d[2:0]], w_ovr, 5'd0, ow, 40'd0, 48'd0};" % rtv2]
    T = T[:T.rindex('endmodule')] + '\n'.join(b) + '\n' + T[T.rindex('endmodule'):]
    a = "else if (rx_d == 8'h57) fs <= F_W;"; assert T.count(a) == 1
    T = T.replace(a, "else if (rx_d[7:3] == 5'b10000) begin txq <= cl_reply; txn <= 5'd19; fs <= F_REPLY; end " + a)
    V = T.split('\n')
if FMAP:
    T = '\n'.join(V)
    import re as _rf
    if CELLS: old = 'wf_mut2_v23 #' if TOL else 'wf_mut2_v22 #'
    else: old = 'wf_mut2_v21 #' if TOL else 'wf_mut2_v20 #'
    new = 'wf_mut2_v27 #' if TOL else 'wf_mut2_v26 #'
    assert T.count(old) > 0; T = T.replace(old, new)
    if CELLS:
        T = _rf.sub(r"(\.lkv\(lkv\[(\d+):(\d+)\]\))", lambda m: m.group(1) + ", .mkv(mkv[%s:%s])" % (m.group(2), m.group(3)), T)
        decl = "wire [%d:0] mkv; " % (2 * NCELL - 1)
    else:
        T = _rf.sub(r"\.leak\(leak\[(\d+)\]\)", lambda m: ".leak(leak[%s]), .lkv(lkv[%d:%d]), .mkv(mkv[%d:%d])" % (m.group(1), 2 * int(m.group(1)) + 1, 2 * int(m.group(1)), 2 * int(m.group(1)) + 1, 2 * int(m.group(1))), T)
        decl = "wire [%d:0] lkv; wire [%d:0] mkv; " % (2 * NCELL - 1, 2 * NCELL - 1)
    a = "wire eng_halt, eng_clr,"; assert T.count(a) == 1
    T = T.replace(a, decl + a)
    cm = "".join("  assign fm_mkc[%d] = mkv[%d] | mkv[%d]; assign fm_lkc[%d] = lkv[%d] | lkv[%d];\n" % (c, 2 * c, 2 * c + 1, c, 2 * c, 2 * c + 1) for c in range(NCELL))
    b = ["// ---------------- v35: the failure map (where the scout wave got to when a header failed)",
         "wire [63:0] fm_mkc = 64'd0, fm_lkc = 64'd0;" if False else "wire [63:0] fm_mkc, fm_lkc;",
         "assign fm_mkc[%d:%d] = 0; assign fm_lkc[%d:%d] = 0;" % (MW - 1, NCELL, MW - 1, NCELL) if NCELL < MW else "",
         cm.rstrip('\n'),
         "reg fm_ans = 1'b0; always @(posedge clk) begin if (por || eng_start || eng_clr) fm_ans <= 1'b0; else if (got_sel) fm_ans <= 1'b1; end",
         "reg fm_v = 1'b0; reg [7:0] fm_hdr = 8'd0, fm_src = 8'd0, fm_dst = 8'd0; reg [63:0] fm_mk = 64'd0, fm_lk = 64'd0; reg fm_ans_r = 1'b0;",
         "always @(posedge clk) begin",
         "  if (por || eng_start) fm_v <= 1'b0;",
         "  else if (eng_ab && eng_role == 2'd0) begin fm_v <= 1'b1; fm_ans_r <= fm_ans; fm_hdr <= eng_nh; fm_src <= eng_src; fm_dst <= eng_dst; fm_mk <= fm_mkc; fm_lk <= fm_lkc; end",
         "end",
         "wire [199:0] fm_reply = {8'h58, fm_v, fm_ans_r, 6'd0, fm_hdr, fm_src, fm_dst, fm_mk, fm_lk, 32'd0};"]
    T = T[:T.rindex('endmodule')] + '\n'.join(b) + '\n' + T[T.rindex('endmodule'):]
    a = "else if (rx_d == 8'h57) fs <= F_W;"; assert T.count(a) == 1
    T = T.replace(a, "else if (rx_d == 8'h58) begin txq <= fm_reply; txn <= 5'd21; fs <= F_REPLY; end " + a)
    V = T.split('\n')
if CSTATE:
    T = '\n'.join(V)
    a = "begin kill_mask <= kacc[71:8]; kill_delay <= {kacc[7:0], rx_d}; kill_armed <= 1'b1; txq <= {8'h4B, 192'd0};"
    assert T.count(a) == 1
    T = T.replace(a, "begin if (krev) begin deadmask <= deadmask & ~kacc[71:8]; txq <= {8'h4C, 192'd0}; end else begin kill_mask <= kacc[71:8]; kill_delay <= {kacc[7:0], rx_d}; kill_armed <= 1'b1; txq <= {8'h4B, 192'd0}; end")
    a = "else if (rx_d == 8'h4B) begin kc <= 4'd0; fs <= F_K; end"
    assert T.count(a) == 1
    T = T.replace(a, "else if (rx_d == 8'h4B) begin kc <= 4'd0; krev <= 1'b0; fs <= F_K; end else if (rx_d == 8'h4C) begin kc <= 4'd0; krev <= 1'b1; fs <= F_K; end else if (rx_d == 8'h4D) begin txq <= {8'h4D, deadmask, epoch, 112'd0}; txn <= 5'd11; fs <= F_REPLY; end")
    a = "wire eng_halt, eng_clr,"; assert T.count(a) == 1
    T = T.replace(a, "reg krev = 1'b0; reg [15:0] epoch = 16'd0; reg [63:0] dm_prev = 64'd0; " + a)
    b = ["// ---------------- v36: the version (epoch) of the dead cell mask",
         "always @(posedge clk) begin if (por) begin epoch <= 16'd0; dm_prev <= 64'd0; end else if (deadmask != dm_prev) begin dm_prev <= deadmask; epoch <= epoch + 16'd1; end end"]
    T = T[:T.rindex('endmodule')] + '\n'.join(b) + '\n' + T[T.rindex('endmodule'):]
    V = T.split('\n')
if NBK > 1:
    T = '\n'.join(V)
    assert not COFF, 'celloffs is not made for more than 64 cells'
    def pp(a, b, optional=False):
        global T
        n = T.count(a)
        assert n >= 1 or optional, 'v38 post-pass: not found: ' + a[:80]
        T = T.replace(a, b)
    mw1 = str(MW - 1); mw = str(MW); lw1 = str(LW - 1); lw = str(LW)
    # the bank register and its command
    pp("wire eng_halt, eng_clr,", "localparam [4:0] F_BK = 5'd20; reg [1:0] bank = 2'd0; wire eng_halt, eng_clr,")
    if "reg [3:0] fs = F_IDLE;" in T:
        pp("reg [3:0] fs = F_IDLE;", "reg [4:0] fs = F_IDLE;"); pp("localparam [3:0] F_IDLE = 4'd0,", "localparam [4:0] F_IDLE = 5'd0,")
    pp("else if (rx_d == 8'h57) fs <= F_W;", "else if (rx_d == 8'h4E) fs <= F_BK; else if (rx_d == 8'h57) fs <= F_W;")
    pp("    F_REPLY:", "    F_BK:   if (rx_v) begin bank <= rx_d[1:0]; txq <= {8'h4E, rx_d, 184'd0}; txn <= 5'd2; fs <= F_REPLY; end\n    F_REPLY:")
    # kill hardware
    pp("reg [63:0] deadmask = 64'd0;", "reg [" + mw1 + ":0] deadmask = " + mw + "'d0;", True)
    pp("wire [63:0] deadmask = 64'd0;", "wire [" + mw1 + ":0] deadmask = " + mw + "'d0;", True)
    pp("deadmask = 64'd0;\n`else", "deadmask = " + mw + "'d0;\n`else", True)
    pp("reg [63:0] kill_mask = 64'd0;", "reg [" + mw1 + ":0] kill_mask = " + mw + "'d0;", True)
    pp("deadmask <= 64'd0; kill_armed", "deadmask <= " + mw + "'d0; kill_armed", True)
    pp("kill_mask <= kacc[71:8];", "kill_mask[{bank, 6'd0} +: 64] <= kacc[71:8];", True)
    pp("deadmask <= deadmask & ~kacc[71:8];", "deadmask <= deadmask & ~({" + str(MW - 64) + "'d0, kacc[71:8]} << {bank, 6'd0});", True)
    pp("{8'h4D, deadmask, epoch, 112'd0}", "{8'h4D, dm_sel, epoch, 112'd0}", True)
    pp("reg krev = 1'b0; reg [15:0] epoch = 16'd0; reg [63:0] dm_prev = 64'd0;", "reg krev = 1'b0; reg [15:0] epoch = 16'd0; reg [" + mw1 + ":0] dm_prev = " + mw + "'d0; wire [" + mw1 + ":0] dm_sh = deadmask >> {bank, 6'd0}; wire [63:0] dm_sel = dm_sh[63:0];", True)
    pp("dm_prev <= 64'd0;", "dm_prev <= " + mw + "'d0;", True)
    # cell lists
    pp("reg [127:0] cvec [0:7]; reg [127:0] lkbase = 128'd0;", "reg [" + lw1 + ":0] cvec [0:7]; reg [" + lw1 + ":0] lkbase = " + lw + "'d0;", True)
    pp("wire [127:0] lknow =", "wire [" + lw1 + ":0] lknow =", True)
    pp("cvec[ci2] = 128'd0;", "cvec[ci2] = " + lw + "'d0;", True)
    pp("if (por) lkbase <= 128'd0;", "if (por) lkbase <= " + lw + "'d0;", True)
    pp("lkbase <= mode_keep ? lknow : 128'd0;", "lkbase <= mode_keep ? lknow : " + lw + "'d0;", True)
    pp("wire [127:0] cw = cvec[rx_d[2:0]];", "wire [" + lw1 + ":0] cw0 = cvec[rx_d[2:0]]; wire [" + lw1 + ":0] cw = cw0 >> {bank, 7'd0};", True)
    # failure map
    pp("wire [63:0] fm_mkc, fm_lkc;", "wire [" + mw1 + ":0] fm_mkc, fm_lkc;", True)
    pp("reg [63:0] fm_mk = 64'd0, fm_lk = 64'd0;", "reg [" + mw1 + ":0] fm_mk = " + mw + "'d0, fm_lk = " + mw + "'d0; wire [" + mw1 + ":0] fm_mk_s = fm_mk >> {bank, 6'd0}; wire [" + mw1 + ":0] fm_lk_s = fm_lk >> {bank, 6'd0};", True)
    pp("fm_dst, fm_mk, fm_lk, 32'd0}", "fm_dst, fm_mk_s[63:0], fm_lk_s[63:0], 32'd0}", True)
    V = T.split('\n')
if RAM10:
    assert not IDT if 'IDT' in globals() else True
    assert not BOOT, '--ram10 is not made with --boot'
    T = '\n'.join(V)
    def p10(a, b):
        global T
        assert T.count(a) >= 1, 'v39 post-pass: not found: ' + a[:80]
        T = T.replace(a, b)
    p10("reg [7:0] h_addr = 8'd0;", "reg [9:0] h_addr = 10'd0; reg [1:0] page = 2'd0;")
    p10("reg [7:0] sw_addr = 8'd0;", "reg [9:0] sw_addr = 10'd0;")
    p10("wire [7:0] r_addr = sw_act ? sw_addr : eng_addr;", "wire [9:0] r_addr = sw_act ? sw_addr : {2'b00, eng_addr};")
    p10("wf_ram_v1 #(.IMPL(%d)) ram (" % RAMI, "wf_ram_v2 ram (")
    p10("sw_addr = (ph == 2'd0) ? 8'hC0 : (ph == 2'd1) ? (8'h40 + sci) : (8'h80 + sci);", "sw_addr = (ph == 2'd0) ? 10'h0C0 : (ph == 2'd1) ? (10'h100 + {2'b00, sci}) : (10'h200 + {2'b00, sci});")
    p10("h_addr <= acc[31:24];", "h_addr <= {page, acc[31:24]};")
    p10("h_addr <= rx_d; h_re <= 1'b1;", "h_addr <= {page, rx_d}; h_re <= 1'b1;")
    if TOL: p10("h_addr == 8'hC1", "h_addr == 10'h0C1")
    # the page command
    if "reg [3:0] fs = F_IDLE;" in T:
        p10("reg [3:0] fs = F_IDLE;", "reg [4:0] fs = F_IDLE;"); p10("localparam [3:0] F_IDLE = 4'd0,", "localparam [4:0] F_IDLE = 5'd0,")
    p10("wire eng_halt, eng_clr,", "localparam [4:0] F_PG = 5'd21; wire eng_halt, eng_clr,")
    p10("else if (rx_d == 8'h57) fs <= F_W;", "else if (rx_d == 8'h4F) fs <= F_PG; else if (rx_d == 8'h57) fs <= F_W;")
    p10("    F_REPLY:", "    F_PG:   if (rx_v) begin page <= rx_d[1:0]; txq <= {8'h4F, rx_d, 184'd0}; txn <= 5'd2; fs <= F_REPLY; end\n    F_REPLY:")
    V = T.split('\n')
if '--ports' in opt:
    PIN, POUT = (int(v) for v in opt['--ports'].split(','))
    assert HASSNK[PIN] and HASSRC[POUT], '--ports IN,OUT: IN must be a sink cell (K), OUT a source cell (S)'
    T = '\n'.join(V)
    def pp(a, b):
        global T
        assert T.count(a) == 1, 'v40 --ports: expected one of: ' + a[:90] + ' found %d' % T.count(a)
        T = T.replace(a, b)
    pp("output wire LED3_N);", "output wire LED3_N,\n    output wire ad_k_vld, output wire ad_k_bit, output wire ad_k_tail, input wire ad_in_ready, input wire ad_out_bit, input wire ad_out_tail, output wire ad_out_adv, output wire ad_run_start);")
    pp(".k_ready(kready), .k_vld(k_vld[%d])" % PIN, ".k_ready(kready & ad_in_ready), .k_vld(k_vld[%d])" % PIN)
    pp(".s_bit(sbit[%d]), .s_tail(stail[%d])" % (POUT, POUT), ".s_bit(ad_out_bit), .s_tail(ad_out_tail)")
    i = T.rindex('endmodule')
    T = T[:i] + "assign ad_k_vld = k_vld[%d]; assign ad_k_bit = k_bit[%d]; assign ad_k_tail = k_tail[%d]; assign ad_out_adv = sadv_s[%d]; assign ad_run_start = eng_start;\n" % (PIN, PIN, PIN, POUT) + T[i:]
    if '--ports2' in opt:
        PIN2, POUT2 = (int(v) for v in opt['--ports2'].split(','))
        assert HASSNK[PIN2] and HASSRC[POUT2] and PIN2 != PIN and POUT2 != POUT, '--ports2 IN2,OUT2: IN2 a sink cell (K), OUT2 a source cell (S), both different from --ports'
        pp("output wire ad_k_vld,", "output wire ad2_k_vld, output wire ad2_k_bit, output wire ad2_k_tail, input wire ad2_in_ready, input wire ad2_out_bit, input wire ad2_out_tail, output wire ad2_out_adv, input wire ad2_res_i,\n    output wire ad_k_vld,")
        pp(".k_ready(kready), .k_vld(k_vld[%d])" % PIN2, ".k_ready(kready & ad2_in_ready), .k_vld(k_vld[%d])" % PIN2)
        pp(".s_bit(sbit[%d]), .s_tail(stail[%d])" % (POUT2, POUT2), ".s_bit(ad2_out_bit), .s_tail(ad2_out_tail)")
        i2 = T.rindex('endmodule')
        T = T[:i2] + "assign ad2_k_vld = k_vld[%d]; assign ad2_k_bit = k_bit[%d]; assign ad2_k_tail = k_tail[%d]; assign ad2_out_adv = sadv_s[%d];\n" % (PIN2, PIN2, PIN2, POUT2) + T[i2:]
    V = T.split('\n')
if AUTO:
    assert STREAM and '--ports' in opt and ROUTES and HOLD, '--auto needs --stream --ports --routes --hold'
    T = '\n'.join(V)
    def qq(a, b):
        global T
        assert T.count(a) == 1, 'v42 --auto: expected one of: ' + a[:90] + ' found %d' % T.count(a)
        T = T.replace(a, b)
    qq("output wire ad_run_start);", "output wire ad_run_start, input wire ad_res_i);")
    qq("F_REPLY = 4'd8;", "F_REPLY = 4'd8; localparam [4:0] F_AA = 5'd22, F_AR = 5'd23, F_AP = 5'd24, F_AP2 = 5'd25, F_AC1 = 5'd26, F_AC2 = 5'd27, F_AB = 5'd28, F_AB2 = 5'd29; reg [3:0] a_rem = 4'd0; reg [2:0] a_j = 3'd0; reg [5:0] a_nb = 6'd0; reg a_arm = 1'b0, a_done = 1'b0, a_bad = 1'b0; reg [5:0] a_n = 6'd0; reg [3:0] a_st = 4'd0; reg [31:0] a_w = 32'd0; reg [9:0] a_cnt = 10'd0; reg [2:0] a_sst = 3'd0; wire a_go = a_arm & ad_res_i & (rs == R_IDLE) & ~rx_v;")
    qq("    F_IDLE: if (rx_v) begin bc <= 3'd0;", "    F_IDLE: if (a_go) begin a_arm <= 1'b0; mode_keep <= 1'b0; mode_hold <= 1'b1; mode_rel <= 1'b0; stall_en <= 1'b0; run_go <= 1'b1; fs <= F_AR; end else if (rx_v) begin bc <= 3'd0;")
    qq("else if (rx_d == 8'h57) fs <= F_W;", "else if (rx_d == 8'h61) fs <= F_AA; else if (rx_d == 8'h62) fs <= F_AB; else if (rx_d == 8'h41) begin txq <= {8'h41, a_arm, a_done, a_bad, 2'd0, a_j, 4'd0, a_st, a_w, 6'd0, a_cnt, 5'd0, a_sst, 120'd0}; txn <= 5'd10; fs <= F_REPLY; end else if (rx_d == 8'h57) fs <= F_W;")
    states = """    F_AA:   if (rx_v) begin if (rx_d != 8'd0 && rx_d <= 8'd32) begin a_n <= rx_d[5:0]; a_rem <= 4'd1; a_j <= 3'd0; a_arm <= 1'b1; a_done <= 1'b0; a_bad <= 1'b0; a_cnt <= 10'd0; a_sst <= 3'd0; txq <= {8'h61, rx_d, 184'd0}; end else txq <= {8'h61, 8'hFF, 184'd0}; txn <= 5'd2; fs <= F_REPLY; end
    F_AR:   if (run_done) begin a_st <= status; a_w <= word_r;
               if (a_n > 6'd1 && rt_v[rbase[2:0]] && rt_h[rbase[2:0]]) begin sx_srcr <= rt_src[rbase[2:0]]; sx_snkr <= rt_snk[rbase[2:0]]; sx_n <= {4'd0, a_n} - 10'd1; mode_keep <= 1'b1; mode_rel <= 1'b0; sx_go <= 1'b1; fs <= F_AP; end
               else begin if (a_n > 6'd1) a_bad <= 1'b1; if (a_rem > 4'd1) begin a_rem <= a_rem - 4'd1; a_j <= a_j + 3'd1; h_addr <= 8'h38 + {5'd0, a_j} + 8'd1; h_re <= 1'b1; fs <= F_AC1; end else begin a_done <= 1'b1; fs <= F_IDLE; end end end
    F_AB:   if (rx_v) begin if (rx_d != 8'd0 && rx_d <= 8'd32) begin a_nb <= rx_d[5:0]; fs <= F_AB2; end else begin txq <= {8'h62, 8'hFF, 184'd0}; txn <= 5'd2; fs <= F_REPLY; end end
    F_AB2:  if (rx_v) begin if (rx_d != 8'd0 && rx_d <= 8'd8) begin a_n <= a_nb; a_rem <= rx_d[3:0]; a_j <= 3'd0; a_arm <= 1'b1; a_done <= 1'b0; a_bad <= 1'b0; a_cnt <= 10'd0; a_sst <= 3'd0; txq <= {8'h62, 2'd0, a_nb, rx_d, 176'd0}; end else txq <= {8'h62, 8'hFF, 184'd0}; txn <= 5'd3; fs <= F_REPLY; end
    F_AC1:  fs <= F_AC2;
    F_AC2:  if (rv_h) begin h_addr <= 8'h00; h_wd <= rdata; h_we <= 1'b1; a_arm <= 1'b1; fs <= F_IDLE; end
    F_AP:   fs <= F_AP2;
    F_AP2:  if (!sx_busy) begin a_cnt <= sx_cnt; a_sst <= sx_stat; if (a_rem > 4'd1) begin a_rem <= a_rem - 4'd1; a_j <= a_j + 3'd1; h_addr <= 8'h38 + {5'd0, a_j} + 8'd1; h_re <= 1'b1; fs <= F_AC1; end else begin a_done <= 1'b1; fs <= F_IDLE; end end
"""
    qq("    F_REPLY:", states + "    F_REPLY:")

    TRIG2 = "ad2_res_i" if '--ports2' in opt else "1'b1"
    if SEL:
        qq("localparam [4:0] F_AA = 5'd22,", "localparam [4:0] F_D1 = 5'd9, F_D4 = 5'd30, F_D5 = 5'd31; reg d_arm = 1'b0; reg d_h = 1'b0; reg d_f = 1'b0; localparam DSELW = " + str(RSEL) + "; localparam [7:0] SLBASE = 8'd" + str(SLB) + "; reg [DSELW-1:0] d_sel = 0; reg [1:0] d_i = 2'd0; localparam [5:0] F_D6 = 6'd32; reg [7:0] d_key = 8'd0; reg d_on = 1'b0; reg d_g = 1'b0; wire d_go = d_arm & (rs == R_IDLE) & ~rx_v & (~d_g | "+TRIG2+"); localparam [4:0] F_AA = 5'd22,")
        qq("    F_IDLE: if (a_go) begin", "    F_IDLE: if (d_go) begin d_arm <= 1'b0; d_on <= 1'b1; mode_keep <= 1'b0; mode_hold <= 1'b0; mode_rel <= 1'b0; stall_en <= 1'b0; run_go <= 1'b1; fs <= F_D1; end else if (a_go) begin")
        qq("else if (rx_d == 8'h61) fs <= F_AA;", "else if (rx_d == 8'h64) begin d_arm <= 1'b1; d_g <= 1'b0; d_h <= 1'b0; d_f <= 1'b0; a_done <= 1'b0; a_bad <= 1'b0; a_cnt <= 10'd0; a_sst <= 3'd0; txq <= {8'h64, 8'h00, 184'd0}; txn <= 5'd2; fs <= F_REPLY; end else if (rx_d == 8'h67) begin d_arm <= 1'b1; d_g <= 1'b1; d_h <= 1'b1; d_f <= 1'b1; a_done <= 1'b0; a_bad <= 1'b0; a_cnt <= 10'd0; a_sst <= 3'd0; txq <= {8'h67, 8'h00, 184'd0}; txn <= 5'd2; fs <= F_REPLY; end else if (rx_d == 8'h66) begin d_arm <= 1'b1; d_g <= 1'b0; d_h <= 1'b1; d_f <= 1'b1; a_done <= 1'b0; a_bad <= 1'b0; a_cnt <= 10'd0; a_sst <= 3'd0; txq <= {8'h66, 8'h00, 184'd0}; txn <= 5'd2; fs <= F_REPLY; end else if (rx_d == 8'h65) begin d_arm <= 1'b1; d_g <= 1'b0; d_h <= 1'b1; d_f <= 1'b0; a_done <= 1'b0; a_bad <= 1'b0; a_cnt <= 10'd0; a_sst <= 3'd0; txq <= {8'h65, 8'h00, 184'd0}; txn <= 5'd2; fs <= F_REPLY; end else if (rx_d == 8'h61) fs <= F_AA;")
        qq("    F_AC2:  if (rv_h) begin h_addr <= 8'h00; h_wd <= rdata; h_we <= 1'b1; a_arm <= 1'b1; fs <= F_IDLE; end",
           "    F_AC2:  if (rv_h) begin h_addr <= 8'h00; if (d_on && d_f) begin h_addr <= {6'd0, d_i}; h_wd <= rdata; fs <= F_D6; end else if (d_on) begin h_wd <= {rdata[31:8], d_key}; fs <= F_D4; end else begin h_wd <= rdata; a_arm <= 1'b1; fs <= F_IDLE; end h_we <= 1'b1; end\n"
           "    F_D1:   if (run_done) begin a_st <= status; if (status != 4'd3) begin a_bad <= 1'b1; a_done <= 1'b1; d_on <= 1'b0; fs <= F_IDLE; end else if (d_f) begin d_sel <= word_r[DSELW-1:0]; d_i <= 2'd0; h_addr <= SLBASE + {word_r[DSELW-1:0], 2'b00}; h_re <= 1'b1; fs <= F_AC1; end else begin d_key <= word_r[7:0]; h_addr <= 8'h37; h_re <= 1'b1; fs <= F_AC1; end end\n"
           "    F_D4:   if (rs == R_IDLE && !h_we) begin mode_keep <= 1'b0; mode_hold <= d_h; mode_rel <= 1'b0; stall_en <= 1'b0; run_go <= 1'b1; fs <= F_D5; end\n"
           "    F_D6:   if (d_i == 2'd2) fs <= F_D4; else begin d_i <= d_i + 2'd1; h_addr <= SLBASE + {d_sel, 2'd0} + {6'd0, d_i} + 8'd1; h_re <= 1'b1; fs <= F_AC1; end\n    F_D5:   if (run_done) begin a_st <= status; a_w <= word_r; a_cnt <= {2'd0, ksel_r}; a_done <= 1'b1; d_on <= 1'b0; fs <= F_IDLE; end")

    assert not SCR or ('--rmem' in opt), '--scret needs --rmem'
    if '--loop' in opt:
        assert SEL and '--ports2' in opt and (RSEL > 2 or not RAM10), '--loop needs --sel and --ports2; with --ram10 only together with --rsel'
        HSRC = int(opt['--loop']); assert 0 <= HSRC < NCELL and HSRC < 128
        qq("reg d_on = 1'b0; reg d_g = 1'b0;", "reg d_on = 1'b0; reg d_g = 1'b0; localparam [5:0] H_N0 = 6'd40, H_N1 = 6'd41, H_RD = 6'd42, H_RD2 = 6'd43, H_RD3 = 6'd44, H_R1 = 6'd45, H_R1B = 6'd46, H_R2 = 6'd47, H_G1 = 6'd48, H_G2 = 6'd49, H_K1 = 6'd50, H_K2 = 6'd51, H_REC = 6'd52, H_REC2 = 6'd53, H_REC3 = 6'd54; reg h_on = 1'b0, h_go = 1'b0, h_bwe = 1'b0; reg [8:0] h_i = 9'd0, h_n = 9'd0, h_ba = 9'd0; reg [31:0] h_bd = 32'd0, h_w = 32'd0; reg [7:0] h_k = 8'd0; reg [3:0] h_st = 4'd0; reg [15:0] h_to = 16'd0;")
        qq("wire [8:0] bf_a = uw ? uwa : (sx_busy ? sx_i : ya); wire bf_we = uw | (sxs == 3'd5); wire [31:0] bf_d = uw ? uw_d : word_s;",
           "wire [8:0] bf_a = h_on ? h_ba : (uw ? uwa : (sx_busy ? sx_i : ya)); wire bf_we = h_bwe | uw | (sxs == 3'd5); wire [31:0] bf_d = h_on ? h_bd : (uw ? uw_d : word_s);")
        qq("else if (rx_d == 8'h61) fs <= F_AA;", "else if (rx_d == 8'h68) fs <= H_N0; else if (rx_d == 8'h61) fs <= F_AA;")
        qq("    F_IDLE: if (d_go) begin", "    F_IDLE: if (h_go) begin h_go <= 1'b0; fs <= H_RD; end else if (h_on && d_arm && h_to == 16'hFFFF) begin d_arm <= 1'b0; h_on <= 1'b0; a_bad <= 1'b1; a_done <= 1'b1; a_cnt <= {1'b0, h_i}; end else if (h_on && d_arm && !d_go) h_to <= h_to + 16'd1; else if (d_go) begin")
        qq("if (status != 4'd3) begin a_bad <= 1'b1; a_done <= 1'b1; d_on <= 1'b0; fs <= F_IDLE; end else if (d_f)",
           "if (status != 4'd3) begin a_bad <= 1'b1; a_done <= 1'b1; d_on <= 1'b0; if (h_on) begin h_on <= 1'b0; a_cnt <= {1'b0, h_i}; end fs <= F_IDLE; end else if (d_f)")
        qq("F_D5:   if (run_done) begin a_st <= status; a_w <= word_r; a_cnt <= {2'd0, ksel_r}; a_done <= 1'b1; d_on <= 1'b0; fs <= F_IDLE; end",
           "F_D5:   if (run_done) begin a_st <= status; a_w <= word_r; d_on <= 1'b0; if (h_on) begin h_w <= word_r; h_k <= ksel_r; h_st <= status; " + ("h_ks <= ksel_r; " if SCR else "") + "fs <= H_REC; end else begin a_cnt <= {2'd0, ksel_r}; a_done <= 1'b1; fs <= F_IDLE; end end")
        STOPBAD = "a_bad <= 1'b1; a_done <= 1'b1; a_cnt <= {1'b0, h_i}; h_on <= 1'b0; d_on <= 1'b0; h_bwe <= 1'b0; fs <= F_IDLE;"
        loopstates = (
        "    H_N0:   if (rx_v) begin h_n[8] <= rx_d[0]; fs <= H_N1; end\n"
        "    H_N1:   if (rx_v) begin if ({h_n[8], rx_d} == 9'd0) begin txq <= {8'h68, 8'h01, 184'd0}; txn <= 5'd2; fs <= F_REPLY; end else begin h_n[7:0] <= rx_d; h_i <= 9'd0; h_on <= 1'b1; h_go <= 1'b1; h_to <= 16'd0; d_g <= 1'b1; d_h <= 1'b1; d_f <= 1'b1; d_arm <= 1'b0; a_done <= 1'b0; a_bad <= 1'b0; a_cnt <= 10'd0; a_sst <= 3'd0; txq <= {8'h68, 8'h00, 184'd0}; txn <= 5'd2; fs <= F_REPLY; end end\n"
        "    H_RD:   begin h_ba <= h_i; h_bwe <= 1'b0; fs <= H_RD2; end\n"
        "    H_RD2:  fs <= H_RD3;\n"
        "    H_RD3:  begin h_addr <= %s; h_wd <= sx_wq; h_we <= 1'b1; fs <= H_R1; end\n" % ("10'd%d" % (0x200 + HSRC) if RAM10 else "8'd%d" % (0x80 + HSRC)) +
        "    H_R1:   begin h_addr <= 8'h34; h_re <= 1'b1; fs <= H_R1B; end\n"
        "    H_R1B:  fs <= H_R2;\n"
        "    H_R2:   if (rv_h) begin h_addr <= 8'h00; h_wd <= rdata; h_we <= 1'b1; fs <= H_G1; end\n"
        "    H_G1:   if (rs == R_IDLE && !h_we) begin mode_keep <= 1'b0; mode_hold <= 1'b0; mode_rel <= 1'b0; stall_en <= 1'b0; run_go <= 1'b1; fs <= H_G2; end\n"
        "    H_G2:   if (run_done) begin if (status != 4'd3) begin " + STOPBAD + " end else begin h_addr <= 8'h35; h_re <= 1'b1; fs <= H_K1; end end\n"
        "    H_K1:   fs <= H_K2;\n"
        "    H_K2:   if (rv_h) begin h_addr <= 8'h00; h_wd <= rdata; h_we <= 1'b1; h_to <= 16'd0; d_arm <= 1'b1; fs <= F_IDLE; end\n"
        "    H_REC:  if (h_st != 4'd3) begin " + STOPBAD + " end else begin h_ba <= h_i; h_bd <= h_w; h_bwe <= 1'b1; fs <= H_REC2; end\n"
        "    H_REC2: begin h_ba <= h_n + h_i; h_bd <= {24'd0, h_k}; h_bwe <= 1'b1; fs <= H_REC3; end\n"
        "    H_REC3: begin h_bwe <= 1'b0; h_i <= h_i + 9'd1; if (h_i + 9'd1 == h_n) begin h_on <= 1'b0; a_cnt <= {1'b0, h_n}; a_done <= 1'b1; fs <= F_IDLE; end else fs <= H_RD; end\n")
        RM = '--rmem' in opt
        if RM:
            assert LCLK, '--rmem needs --loopclk'
            RMB = int(opt['--rmem'], 0); assert 0 <= RMB < 252
            DOUTC = int(opt['--ports2'].split(',')[1]); ENTB = (DOUTC << 8) | (2 << 18) | (1 << 31)
            qq("reg d_on = 1'b0; reg d_g = 1'b0;", "reg d_on = 1'b0; reg d_g = 1'b0; localparam [5:0] H_SV = 6'd55, H_CL = 6'd56; reg h_srch = 1'b0, h_first = 1'b0;" + (" localparam [5:0] H_SC0 = 6'd57, H_SC1 = 6'd58, H_SC2 = 6'd59, H_SC3 = 6'd60, H_SC4 = 6'd61; reg h_sc = 1'b0; reg [7:0] h_ks = 8'd0, h_to2 = 8'd0;" if SCR else ""))
            lines = loopstates.split('\n'); out_l = []
            for ln in lines:
                if ln.startswith("    H_RD:   "): ln = "    H_RD:   begin h_ba <= h_i; h_bwe <= 1'b0; h_srch <= 1'b0; h_first <= 1'b0; fs <= H_RD2; end"
                elif ln.startswith("    H_REC:  "): ln = ("    H_REC:  if (h_st != 4'd3) begin if (h_first) begin " + STOPBAD + " end else fs <= H_CL; end else if (h_srch) fs <= H_SV; else begin h_ba <= h_i; h_bd <= h_w; h_bwe <= 1'b1; fs <= H_REC2; end\n"
                    "    H_SV:   begin h_addr <= SLBASE + {d_sel, 2'd0}; h_wd <= 32'h%08x | {24'd0, h_k}; h_we <= 1'b1; h_srch <= 1'b0; d_f <= 1'b1; h_ba <= h_i; h_bd <= h_w; h_bwe <= 1'b1; fs <= H_REC2; end\n"
                    "    H_CL:   begin h_addr <= SLBASE + {d_sel, 2'd0}; h_wd <= 32'd0; h_we <= 1'b1; fs <= H_RD; end") % ENTB
                out_l.append(ln)
            loopstates = '\n'.join(out_l)
            if SCR:
                loopstates = loopstates.replace("h_srch <= 1'b0; h_first <= 1'b0; fs <= H_RD2;", "h_srch <= 1'b0; h_first <= 1'b0; h_sc <= 1'b0; fs <= H_RD2;")
                assert "h_sc <= 1'b0; fs <= H_RD2" in loopstates
                rec = "end else if (h_srch) fs <= H_SV;"
                assert loopstates.count(rec) == 1
                loopstates = loopstates.replace(rec, "end else if (h_k == 8'd%d && !h_sc) begin h_to <= 16'd0; h_to2 <= 8'd0; fs <= H_SC0; end else if (h_srch) fs <= H_SV;" % PIN)
                sv = "h_wd <= 32'h%08x | {24'd0, h_k}; h_we <= 1'b1; h_srch" % ENTB
                assert loopstates.count(sv) == 1
                loopstates = loopstates.replace(sv, "h_wd <= 32'h%08x | {24'd0, h_ks}; h_we <= 1'b1; h_srch" % ENTB)
                loopstates += ("    H_SC0:  if (rs == R_IDLE && ad_res_i && !h_we) begin h_addr <= 8'h36; h_re <= 1'b1; fs <= H_SC1; end else begin h_to <= h_to + 16'd1; if (h_to == 16'hFFFF) h_to2 <= h_to2 + 8'd1; if (h_to == 16'hFFFF && h_to2 == 8'hFF) begin " + STOPBAD + " end end\n"
                    "    H_SC1:  fs <= H_SC2;\n"
                    "    H_SC2:  if (rv_h) begin h_addr <= 8'h00; h_wd <= rdata; h_we <= 1'b1; fs <= H_SC3; end\n"
                    "    H_SC3:  if (rs == R_IDLE && !h_we) begin mode_keep <= 1'b0; mode_hold <= 1'b0; mode_rel <= 1'b0; stall_en <= 1'b0; run_go <= 1'b1; fs <= H_SC4; end\n"
                    "    H_SC4:  if (run_done) begin if (status != 4'd3) begin " + STOPBAD + " end else begin h_w <= word_r; h_k <= ksel_r; h_st <= status; h_sc <= 1'b1; fs <= H_REC; end end\n")
            assert "H_SV:" in loopstates and "h_srch <= 1'b0; h_first" in loopstates
            qq("if (d_on && d_f) begin h_addr <= {6'd0, d_i}; h_wd <= rdata; fs <= F_D6; end else if (d_on)",
               "if (d_on && d_f && h_on && d_i == 2'd0 && rdata == 32'd0) begin h_addr <= 8'h37; h_re <= 1'b1; d_f <= 1'b0; d_key <= 8'd%d + {{(8-DSELW){1'b0}}, d_sel}; h_srch <= 1'b1; h_first <= 1'b1; fs <= F_AC1; end else if (d_on && d_f) begin h_addr <= {6'd0, d_i}; h_wd <= rdata; fs <= F_D6; end else if (d_on)" % RMB)
            qq("end h_we <= 1'b1; end\n    F_D1:", "end if (!(d_on && d_f && h_on && d_i == 2'd0 && rdata == 32'd0)) h_we <= 1'b1; end\n    F_D1:")
        if LCLK: assert "h_bd <= {24'd0, h_k};" in loopstates; loopstates = loopstates.replace("h_bd <= {24'd0, h_k};", "h_bd <= {8'd0, h_clk, h_k};")
        if '--rmem' in opt: loopstates = loopstates.replace("{8'd0, h_clk, h_k}", "{h_first, h_sc, 6'd0, h_clk, h_k}" if SCR else "{h_first, 7'd0, h_clk, h_k}"); assert "h_first, " in loopstates
        qq("    F_REPLY:", loopstates + "    F_REPLY:")
        if LCLK:
            qq("reg d_on = 1'b0; reg d_g = 1'b0;", "reg d_on = 1'b0; reg d_g = 1'b0; reg [15:0] h_clk = 16'd0;")
            i = T.rindex('endmodule'); T = T[:i] + "always @(posedge clk) begin if (fs == 6'd42) h_clk <= 16'd1; else if (h_on && h_clk != 16'hFFFF) h_clk <= h_clk + 16'd1; end   // v50: clocks per loop word (from H_RD)\n" + T[i:]
    V = T.split('\n')
V = [l.replace('reg [4:0] fs = F_IDLE;', 'reg [5:0] fs = F_IDLE;').replace('localparam [4:0] F_', 'localparam [5:0] F_') for l in V]
open(os.path.join(out, 'board_top_wfgrid.v'), 'w').write('\n'.join(V) + '\n')

print('wrote', out, '(%d cells, kinds %s)' % (NCELL, KINDS))
