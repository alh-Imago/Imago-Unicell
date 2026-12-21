# Route memory, design v1 (ledger #2187). Design only, nothing built.

Alan (20:39, 22:28): the grid saves the path it found for a key the first time and replays it on later arrivals; later the host only defines the sinks (rules per kind of data).

## What exists (checked in gen_grid_v50.py)
- Loop `h n` (#2181): per word the grid runs the window, the key run, then copies the 3-word stored route at RAM 0x20 + 4*sel (sel = key low 2 bits) into RAM 0..2 and runs it. The host writes the four slots by hand, with the sink CELL in the header (`ent(DOUT,2,sink,1,0)`).
- `d` flow (#2161): the key's low 8 bits are taken as an ID, put into the header template at RAM 0x37 (port 6), and the scout finds the sink that holds that ID (sink ID is bits 24:16 of its table word RAM 0x40 + cell; bit 8 of that field = valid). The cell found is `ksel_r` (reported in the record).

## Proposal (gen_grid_v51 `--rmem`, needs --loop)
1. Per word, after the key run: slot = RAM 0x20 + 4*sel. Read slot word 0. Zero = empty.
2. Empty (first arrival): ID = ID_BASE + sel (ID_BASE a RAM word set by the host, e.g. 0x10; the sinks 100..103 carry IDs 0x10..0x13 in their table words). Run the template (port 6, search by ID). On success write `ent(DOUT,2,ksel_r,1,0)` into slot word 0 (words 1, 2 stay 0). The word is delivered by that same run.
3. Not empty (repeat): replay as now (copy the slot, run it).
4. A stored route that fails (status not 3): clear the slot and redo the word as a first arrival once; a second failure stops the loop as today (bad).
5. Record per word: sink cell (low 8 bits) and clocks (`--loopclk`), plus one bit "first arrival (searched)" in bit 31 of the frame so the host can compare first against repeat.
Host side: one write per class of the sink ID into the sink table word; the four slots start at zero (so the host no longer writes routes: the grid learns them).

## Why the ID is class-based, and a choice I made
The key is `{16'd0, conf, class}`, so its low 8 bits are not a clean ID (conf is mixed in). I use class + a base. This is my choice; it also fits step 6 (host defines the sink, not the source).

## Unchecked / open
- Whether a replay is faster at all: sim #2186 shows 1870 clocks for every word with a stored route (three different sinks); the first arrival with a search is not measured. The saving may be small; measure before claiming.
- The shared RAM port and the F_D flow are reused; collisions with the loop states are not checked.
- A failed stored route leaves held routes in the grid: the retry must release them (plain run resets held routes, per the notes).
- Several slots per class (ID of the data, not the class) are a later step.
