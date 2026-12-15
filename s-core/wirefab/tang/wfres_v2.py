#!/usr/bin/env python3
"""wfres_v2.py (ledger #2031): wfres_v1.py (left as is) plus the RAM form of the ID table: `words()` = the RAM words (0xC8 + ID = 0x100 | cell, 0 for an unused ID) the grid built with --idtab N reads at the start of every run; `repin(id, cell)` re-points an ID (an external device moved its connection to another pin or sink), refused while the ID is busy; `remove(id)`. After a repin the host writes `word(id)` to the RAM; no rebuild.
  r = SinkRecord({5: 8, 3: 19}, size=16); r.repin(3, 22); r.words() / r.word(3) -> (0xCB, 0x116)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wfres_v1 import SinkRecord as _V1
class SinkRecord(_V1):
    BASE = 0xC8
    def __init__(self, id_to_cell, size=16): super().__init__(id_to_cell); self.size = size; assert all(0 <= i < size <= 56 for i in self.cell)
    def word(self, sid): return (self.BASE + sid, (0x100 | self.cell[sid]) if sid in self.cell else 0)
    def words(self): return [self.word(i) for i in range(self.size)]
    def repin(self, sid, cell):
        if sid in self.busy: return ('busy', self.busy[sid])
        self.cell[sid] = cell; return ('ok', cell)
    def remove(self, sid):
        if sid in self.busy: return ('busy', self.busy[sid])
        self.cell.pop(sid, None); return ('ok', None)
