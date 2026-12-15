#!/usr/bin/env python3
"""wfres_v1.py (ledger #2030): the PRELOADER's resource record for sinks named by ID. It knows which ID is which cell (where it is) and whether it is free; a request for a busy or unknown ID is refused here, without trying the fabric, and a release makes the ID available again. It does not choose a path: only checks that the destination can be asked for. (The top keeps its own record of the same thing, `ktaken`, as the safety net.)
  r = SinkRecord({5: 8, 3: 19, 9: 22}); r.request(3) -> ('ok', 19); r.request(3) -> ('busy', None); r.release(3); r.free() -> [ids]"""
class SinkRecord:
    def __init__(self, id_to_cell): self.cell = dict(id_to_cell); self.busy = {}
    def request(self, sid, owner=None):
        if sid not in self.cell: return ('unknown', None)
        if sid in self.busy: return ('busy', self.busy[sid])
        self.busy[sid] = owner; return ('ok', self.cell[sid])
    def release(self, sid): self.busy.pop(sid, None)
    def release_all(self): self.busy.clear()
    def free(self): return sorted(i for i in self.cell if i not in self.busy)
    def where(self, sid): return self.cell.get(sid)
