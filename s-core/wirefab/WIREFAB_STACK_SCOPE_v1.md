# More outs for the wirefab: one larger grid, or several joined (scope v1, 29 Dec 2026)

A plan, nothing built. Alan (29 Dec): two ways. (1) A larger array, say 32 x 16 or more, which means changing the routing system around it, the id widths and so on. (2) Stack several wirefabs: the first, with the main in, uses 4 of its outs for S-Cores, 8 are direct, 4 go to other wirefabs. These need not be the same size, only large enough for the data passed on. More division as needed.

## What is known, all on the Kintex card at 50 MHz

| grid | build | LUT | setup slack |
|---|---|---|---|
| 16 x 8, 128 cells, all features | `wfk7_16x8t` (#2137) | 22,033 (7.4 %) | +5.07 ns |
| 32 x 8, 256 cells, 38 sources, 38 sinks | `wfk7_32x8` (#2138) | 48,350 (16.2 %) | +4.53 ns |
| 16 x 8 with S-Core, id table and explorable memory | xmem6 (#2258) | 55,940 (18.7 %) | +1.39 ns |

A plain word takes about 1,867 clocks through the 16 x 8 grid of today's chip (37 us, about 26,800 words a second), as the grid takes one word at a time.

## Way 1: a larger grid

**Up to 256 cells it exists**: 32 x 8 passed 9 of 9 checks on the card. Not shown there: the later parts (S-Core adapters, stored routes chosen by the data, id table).

**Above 256 cells much has to change**, because a cell number is one byte (`gen_grid`: `1 <= NCELL <= 256`). For 32 x 16 = 512 cells:
- source, sink and ID fields in the header words, the route table and the serial answers
- the RAM map: the sink table at 0x100 + cell and the source words at 0x200 + cell would run into each other, so 2,048 words
- eight banks of kill masks instead of four, and all host programs and card tests

Size by simple arithmetic from the 32 x 8 build: near 97,000 LUT, a third of the chip. An estimate of that kind was too low by more than a third before (#2138). Timing not known.

**It does not get faster.** There is still one engine that takes one word at a time, and its sweep at the start of a run visits every cell, so more cells mean more clocks for each word.

## Way 2: several wirefabs

- Every wirefab keeps its own one-byte numbers, engine, RAM and table. Nothing in the proven grid changes.
- Sizes can differ. The generator makes any W x H up to 256 cells.
- Each has its own engine, so they work at the same time, on different words.
- Alan's example: 4 S-Cores, 8 direct and 4 further wirefabs of 16 outs give 8 + 64 = 72 direct outs. By the table above four more 16 x 8 grids are about 88,000 LUT, with xmem6 near half of the chip. The slack of +1.39 ns in xmem6 is the thing to watch.

**The joint is one block**: sink of the first -> small queue -> source of the next, which starts its own run. That is the live way in, already planned as step 1 of `bridges/docs/PLAN_JOIN_v1.md`. The same block serves a bridge in front of a wirefab and a wirefab behind another.

What it costs:
- one more word time for each stage (about 37 us)
- the entrance stays the limit: all that comes in by the first wirefab shares its 26,800 words a second. More speed needs entrances on several wirefabs
- a full queue must hold the sink before it or report; nothing may vanish

**The real limit is the word, not the grid.** It has 4 bits of channel: 16 names. The outs of a second stage can only be told apart if the word says more. Two ways:
- a) each wirefab has its own table, and the queue can write a new channel number into the word for the next stage. Helps when the stages have different traffic, but one entrance still carries 16 channels only
- b) a longer channel number. Four bits are nearly free: 3 bits of protocol, which are the same for every word of a channel and could stand in a table, as the scale does (picker-7), and 1 spare bit. That gives 8 bits, 256 channels, with the 24-bit value untouched

## Recommendation

Way 2, with (b) decided before the first joint is built, because every table and test depends on it. Keep 32 x 8 as a size to choose for a stage that needs many outs. Do not go above 256 cells.

| step | what | done when |
|---|---|---|
| 1 | live way in, a queue in front of a grid (PLAN_JOIN step 1) | words from the queue arrive as uploaded ones do |
| 2 | two wirefabs, 16 x 8 and a smaller one, joined by it | whole chip in simulation: words to direct outs of both; stage two kept busy, nothing lost |
| 3 | card build of step 2 | card test |
| 4 | 8-bit channel | 256 names in simulation; old words still right |
| 5 | several second stages, S-Cores on some outs | card test |

## Decisions for Alan

1. Channel number of 8 bits, with the protocol moved to the table?
2. Entrances on the first wirefab only, or on others too?
