#!/usr/bin/env python3
"""wfcellstate_v1.py (ledger #2111): the HOST side of the cell states: ok / suspect / dead, the strikes, and the append-only log of the maps. The card holds only the retired (dead) mask and its version number (epoch: serial M reads them, K retires cells, L revives cells, Z revives all); everything else is decided here.
Rules (Alan's, ledger #2107/#2108):
  * a header that fails and leaves a failure map (X) is read as: nothing marked = the SOURCE is dead (it never sent the wave); the destination ANSWERED = the way back or the sink is broken (no cell is blamed yet: the return path test comes later); nobody answered and nothing unreached = the ID does not exist (no cell blamed); nobody answered and a POCKET of unreached cells = the region is cut off: the RING (marked cells next to the pocket) is blamed.
  * a blamed cell gets one strike and is SUSPECT; with `limit` strikes (default 2, so one retry after a pause) it is DEAD: the host retires it (K) and the card's epoch counts up. A cell that was dead for the card only as a test (K) behaves the same.
  * a successful run of the same header clears the suspects that header's failure had blamed (the cause is gone: the cells were only resting); a cell that is in a held route's cell list is alive (strikes 0).
  * every run is appended to the log (JSON lines): time, epoch, retired mask, event, who was blamed, the states, the table and the cell lists, so the stored maps can be told which cells they use and which epoch they were built under.
No hardware: this is a library (used by wfcellstate_sim_v1.py and wfcellstate_card_v1.py)."""
import json, time

class CellStates:
    def __init__(self, w, h, nbrs, log_path=None, limit=2):
        self.w, self.h, self.nbrs, self.log_path, self.limit = w, h, nbrs, log_path, limit
        self.strikes = {c: 0 for c in range(w * h)}; self.state = {c: 'ok' for c in range(w * h)}; self.blame = {}
        self.events = []
    def dead(self): return {c for c, s in self.state.items() if s == 'dead'}
    def suspect(self): return {c for c, s in self.state.items() if s == 'suspect'}
    def read_failure(self, x):
        """x: dict valid, ans, src, marked(set), locked(set). Returns (event, blamed cells)."""
        if not x['valid']: return 'ok', set()
        marked, locked, src = x['marked'], x['locked'], x['src']
        if not marked: return 'source dead', {src}
        if x['ans']: return 'destination answered, way back failed', set()
        pocket = {c for c in range(self.w * self.h) if c not in marked and c not in locked and c != src}
        if not pocket: return 'nobody answers (the ID does not exist)', set()
        return 'region cut off', {c for c in marked if self.nbrs(c) & pocket} - self.dead()
    def after_run(self, key, x, lists=None, table=None, epoch=None, mask=None):
        """key: what identifies the header (source, destination). Returns dict(event, blamed, retire, suspects, dead)."""
        event, blamed = self.read_failure(x)
        retire = set()
        if event == 'ok':
            for c in self.blame.pop(key, set()):
                if self.state[c] == 'suspect': self.state[c] = 'ok'; self.strikes[c] = 0
            for cs in (lists or {}).values():
                for c in cs:
                    if self.state[c] != 'dead': self.state[c] = 'ok'; self.strikes[c] = 0
        else:
            self.blame.setdefault(key, set()).update(blamed)
            for c in blamed:
                self.strikes[c] += 1
                if self.strikes[c] >= self.limit: self.state[c] = 'dead'; retire.add(c)
                else: self.state[c] = 'suspect'
        res = dict(event=event, blamed=sorted(blamed), retire=sorted(retire), suspects=sorted(self.suspect()), dead=sorted(self.dead()))
        self.events.append(res)
        if self.log_path:
            with open(self.log_path, 'a') as f:
                f.write(json.dumps(dict(t=time.strftime('%Y-%m-%d %H:%M:%S'), key=list(key), epoch=epoch, retired_mask=mask, **res, table=table, lists={str(k): sorted(v) for k, v in (lists or {}).items()})) + '\n')
        return res
