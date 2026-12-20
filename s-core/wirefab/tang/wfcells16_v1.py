"""wfcells16_v1.py: the cell geometry helpers of wfcells_card_v1.py (nbrs, chain_ok, cells_of) for the 16 x 8 plugboard (128 cells). No hardware."""
W, H = 16, 8
DQR = [(1, 0), (1, -1), (0, -1), (-1, 0), (-1, 1), (0, 1)]
def nbrs(c):
    q, r = c % W, c // W; o = set()
    for dq, dr in DQR:
        nq, nr = q + dq, r + dr
        if 0 <= nq < W and 0 <= nr < H: o.add(nr * W + nq)
    return o
def chain_ok(cs, s, k):
    if not cs or not (nbrs(s) & cs) or not (nbrs(k) & cs): return False
    seen = {min(cs)}; todo = [min(cs)]
    while todo:
        x = todo.pop()
        for y in nbrs(x) & cs - seen: seen.add(y); todo.append(y)
    return seen == cs
def cells_of(a): return {c for c in range(W * H) if (a >> c) & 1}
