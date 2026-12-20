"""wfbank_host_v1.py (ledger #2131): the host side of the banked masks (gen_grid_v38, command 0x4E) for grids above 64 cells.
`card` is a wfgrid_host_v3.Card (ask(frame, n, timeout)).  Every function selects the bank itself (N b) before the frame it sends, and works on cell numbers or wide masks (bit c = cell c).
  set_bank(card, b)       0x4E b
  kill(card, cells)       K for every bank that has a cell in the set (the other banks get a zero mask: the arm is per run)
  revive(card, cells)     L (needs a cellstate build), same
  dead(card, nbank)       M of every bank: (wide mask, epoch)
  failmap(card, nbank)    X of every bank: dict(valid, answered, header, source, dest, marked, locked) with wide masks
  cell_list(card, n, nbank)  C of route n in every bank: (flags, wide mask of the cells locked by it)
UNTESTED on the card (the simulation of the commands is wfbank_sim_v1.py)."""
def set_bank(card, b):
    r = card.ask(b'N' + bytes([b]), 2, 5.0)
    if r != b'N' + bytes([b]): raise ValueError('the card did not take bank %d (answer %r): is this a build above 64 cells?' % (b, r))
def _bank_masks(cells, nbank):
    return [sum(1 << (c - 64 * b) for c in cells if c // 64 == b) for b in range(nbank)]
def kill(card, cells, nbank, cmd=b'K'):
    for b, m in enumerate(_bank_masks(cells, nbank)):
        set_bank(card, b)
        if card.ask(cmd + m.to_bytes(8, 'big') + (0).to_bytes(2, 'big'), 1, 5.0) != cmd: raise ValueError('the card did not answer %s' % cmd.decode())
def revive(card, cells, nbank): kill(card, cells, nbank, b'L')
def dead(card, nbank):
    wide, ep = 0, 0
    for b in range(nbank):
        set_bank(card, b); m = card.ask(b'M', 11, 5.0)
        if m[0:1] != b'M': raise ValueError('the card did not answer M (needs the cellstate feature)')
        wide |= int.from_bytes(m[1:9], 'big') << (64 * b); ep = int.from_bytes(m[9:11], 'big')
    return wide, ep
def failmap(card, nbank):
    mk = lk = 0; head = None
    for b in range(nbank):
        set_bank(card, b); x = card.ask(b'X', 21, 5.0)
        if x[0:1] != b'X': raise ValueError('the card did not answer X (needs the failmap feature)')
        if head is None: head = dict(valid=x[1] >> 7, answered=(x[1] >> 6) & 1, header=x[2], source=x[3], dest=x[4])
        mk |= int.from_bytes(x[5:13], 'big') << (64 * b); lk |= int.from_bytes(x[13:21], 'big') << (64 * b)
    head['marked'] = mk; head['locked'] = lk; return head
def cell_list(card, n, nbank):
    wide = 0; flags = None
    for b in range(nbank):
        set_bank(card, b); c = card.ask(bytes([0x80 + n]), 19, 5.0)
        if c[0:1] != b'C' or c[1] != n: raise ValueError('the card did not answer the cell list (needs the cells feature): %r' % c[:3])
        if flags is None: flags = c[2]
        wide |= (int.from_bytes(c[3:11], 'big') | int.from_bytes(c[11:19], 'big')) << (64 * b)
    return flags, wide
def cells_of(wide, ncell): return {c for c in range(ncell) if (wide >> c) & 1}
