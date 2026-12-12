#!/usr/bin/env python3
"""Render the locked paths at the busiest tick of a run -> snapshot.png"""
import math, colorsys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import RegularPolygon
from wirefab_v1 import Fabric, random_requests

f = Fabric(24, 24, seed=103, detect='quiet')
random_requests(f, 16, 32, radius=8)
f.run(); f.check_clean()
lock, pin = f.peak_snapshot
fig, ax = plt.subplots(figsize=(9, 8))
for c in range(f.g.n):
    q, r = f.g.qr(c)
    x, y = math.sqrt(3) * (q + r / 2), 1.5 * r
    if lock[c] >= 0:
        h = (lock[c] * 0.381966) % 1.0
        col = colorsys.hsv_to_rgb(h, 0.65, 0.9)
    else:
        col = '#f2f2f2'
    ax.add_patch(RegularPolygon((x, y), 6, radius=1.0, orientation=0, facecolor=col,
                                edgecolor='#bbbbbb', lw=0.4))
    if pin[c] >= 0:
        ax.plot(x, y, 'ko', ms=4)
ax.set_xlim(-2, math.sqrt(3) * (24 + 12) + 1); ax.set_ylim(-2, 1.5 * 24 + 1)
ax.set_aspect('equal'); ax.invert_yaxis(); ax.axis('off')
ax.set_title(f'Locked paths at busiest tick (t={f.peak_t}): {f.peak_lock} of {f.g.n} cells locked; dots = endpoints in use')
fig.tight_layout(); fig.savefig('snapshot.png', dpi=110)
print('peak tick', f.peak_t, 'locked', f.peak_lock)
