# Loader scope v2 (14 Dec 2026, ledger #1991)

`LOADER_SCOPE_v1.md` stays as written. This adds the decisions and the order of work Alan set on 14 Dec ("its ram first, then engine, then top").

## Order of work (Alan)
1. **RAM side** (this entry, built and simulated, card run pending): `rtl/wf_ram_v1.v`.
2. **Header engine**: reads the script from the RAM and does the header handshake clock for clock as the testbench task and the generated multiplier loader do; it must be on the card because halt and clear-all are decoded in the same clock the destination answers.
3. **General grid top**: cells, per-cell control and decoder, engine, RAM, serial commands; `wfab build general`, id type 2.
4. **Preloader and loader CLI** on top.

## Decisions
| # | Decision | Status |
|---|---|---|
| 2 | Header engine on the card, reading the script from the RAM; the host only fills the RAM and starts it | Alan's (implied by "the header engine will need access to the ram") |
| 1 | One new CLI, `wfload`, sharing the `wfab` store | my suggestion, not yet confirmed |
| 3 | Update the model to the real cell first; RTL only as the final check | my suggestion, decided at the preloader step |
| 4 | First grid small, 4 x 4 identical cells | my suggestion |
| 5 | Program format: a small text file; exact form proposed at the preloader step | my suggestion |
| 6 | Plans stored in the same store next to the builds | my suggestion |
| 7 | The multiplier is the first real program for the general grid | my suggestion |

## RAM side as built
- 256 words x 32 bits (1 KB), one access a clock, two requesters (host, engine) chosen by `own_eng`: the host owns it while the engine is idle. Read data one clock after the request, with `rv_h` / `rv_e` saying whose it is. Whole-word writes only (no byte enables, no read-modify-write).
- IMPL 0: LUT RAM. IMPL 1: 8 blocks of 32 words x 32 bits in block RAM, the only block-RAM shape that read right on this chip in the board probe (#1936/#1937).
- **Proposed memory map (not built yet; word addresses):** script 0x00-0x3F (64 header entries), per-cell tables 0x40-0x7F, source data 0x80-0x9F, sink data 0xA0-0xBF, status 0xC0-0xFF. Entry layout is decided in the engine step.
- Known open point: the RAM gives 32 bits a clock, but a source cell needs its operand bits one per clock; sources will need a small shift register loaded from the RAM before the data phase. Decided in the engine step.
