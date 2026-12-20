"""wfbank_host_v2.py: wfbank_host_v1.py (left as is) plus cell_list2 (the cell list of route n over all banks, as the 'or' of the wave and lock halves AND the two halves side by side, for the disjointness checks of the fail-over suites). No hardware."""
from wfbank_host_v1 import *
def cell_list2(card, n, nbank):
    orw = cat = 0; flags = None
    for b in range(nbank):
        set_bank(card, b); c = card.ask(bytes([0x80 + n]), 19, 5.0)
        if c[0:1] != b'C' or c[1] != n: raise ValueError('the card did not answer the cell list: %r' % c[:3])
        if flags is None: flags = c[2]
        lo, hi = int.from_bytes(c[3:11], 'big'), int.from_bytes(c[11:19], 'big')
        orw |= (lo | hi) << (64 * b); cat |= (lo | (hi << 64)) << (128 * b)
    return flags, orw, cat
