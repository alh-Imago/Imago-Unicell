"""wfp256_v1.py (ledger #2136): the host side of the 32 x 8 plugboard (256 cells, gen_grid_v39 --ram10).
Layout (kinds): top row (cells 0-31) = 32 source cells; left column rows 1-6 (cells 32, 64 .. 192) = 6 sources; bottom row (cells 224-255) = 32 sink cells; right column rows 1-6 (cells 63, 95 .. 223) = 6 sinks. 38 sources, 38 sinks, 180 plain wire cells.
Sink IDs: the bottom row cell 224 + i has ID 1 + i (1 .. 32); the right column cell 32 r + 31 has ID 32 + r (33 .. 38).
RAM map (page = high two bits of the word address, set with the page command 0x4F): page 0: script, config 0xC0, TOL 0xC1; page 1: 0x100 + cell = the sink table; page 2: 0x200 + cell = the source words.
PageCard wraps a wfgrid_host_v3.Card: w(ad, dt) takes the full 10-bit word address and sets the page when it changes. No hardware here."""
W, H = 32, 8; NC = W * H; NB = 4
SRCS = list(range(32)) + [32 * r for r in range(1, 7)]
SNKS = list(range(224, 256)) + [32 * r + 31 for r in range(1, 7)]
SINKID = {c: i + 1 for i, c in enumerate(SNKS)}
def kinds():
    return ''.join('S' if c in SRCS else 'K' if c in SNKS else 'W' for c in range(NC))
def id_of(cell): return SINKID[cell]
class PageCard:
    def __init__(self, card): self.card = card; self.page = None
    def set_page(self, p):
        if p != self.page:
            r = self.card.ask(b'\x4f' + bytes([p]), 2, 5.0)
            if r != b'\x4f' + bytes([p]): raise ValueError('the card did not take page %d (answer %r): is this a --ram10 build?' % (p, r))
            self.page = p
    def w(self, ad, dt): self.set_page(ad >> 8); self.card.w(ad & 255, dt)
    def __getattr__(self, n): return getattr(self.card, n)
def sink_writes(): return [(0x100 + c, ((0x100 | SINKID[c]) << 16) if c in SINKID else 0) for c in range(NC)]
def writes(words, script, rd, base, sinks=True, tol=None):
    """words: {source cell: (word, flag)}; script: header entries (cell numbers as they are); rd: readout cell; base: first script record"""
    ws = sink_writes() if sinks else []
    ws += [(0x200 + k, (words[k][0] | (words[k][1] << 31)) if k in words else 0) for k in SRCS]
    ws += [(0xC0, SLEN | (base << 16) | (rd << 24))] + ([(0xC1, tol)] if tol is not None else []) + [(i, e) for i, e in enumerate(script)]
    return ws
SLEN = None   # set from wfhold_v1 by the suite (rt.h.SLEN)
