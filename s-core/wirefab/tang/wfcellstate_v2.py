#!/usr/bin/env python3
"""wfcellstate_v2.py (ledger #2118): wfcellstate_v1.py (left as is) plus the ONE-RETRY RULE for 'destination answered, way back failed' (decision of ledger #2114, Alan: dead sink or dead way back?). No hardware.
  * first failure of a header with answered = 1: nobody is blamed; the result says action 'retry' (run the same header once more).
  * the retry fails again with answered = 1: the SINK is dead (or its way out): the sink cell gets the verdict DEAD and is retired (K); the first failure is the same cause, so no second pause is needed.
  * the retry succeeds: the sink is alive; the first failure was transient or a cell on the way back, which the wave now goes round (a cell dead from the start is never on the way: ledger #2113). The exact cell is not known and nobody is blamed.
  * any other failure or a success in between resets the pending retry. A retry decision needs `sink` (the sink CELL the host gave this header; the host keeps the ID list).
Used by wfcellstate_retry_sim_v1.py."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wfcellstate_v1 as v1

class CellStates(v1.CellStates):
    def __init__(self, *a, **k):
        super().__init__(*a, **k); self.answered = {}
    def after_run(self, key, x, lists=None, table=None, epoch=None, mask=None, sink=None):
        event, blamed = self.read_failure(x)
        if event.startswith('destination answered') and sink is not None:
            if key in self.answered:
                del self.answered[key]
                self.state[sink] = 'dead'; self.strikes[sink] = max(self.strikes[sink], self.limit)
                res = dict(event='sink dead (two answered failures)', blamed=[sink], retire=[sink], suspects=sorted(self.suspect()), dead=sorted(self.dead()), action='retire the sink, give the ID another sink')
            else:
                self.answered[key] = 1
                res = dict(event=event, blamed=[], retire=[], suspects=sorted(self.suspect()), dead=sorted(self.dead()), action='retry once')
            self.events.append(res); self._log(key, res, lists, table, epoch, mask); return res
        pend = self.answered.pop(key, None)
        res = super().after_run(key, x, lists, table, epoch, mask); res.setdefault('action', 'none' if res['event'] == 'ok' else 'blamed cells get strikes')
        if pend and res['event'] == 'ok':
            res['event'] = 'ok after an answered failure: sink alive, a cell on the way back died or rested'; res['action'] = 'none'
        return res
    def _log(self, key, res, lists, table, epoch, mask):
        if self.log_path:
            import json, time
            with open(self.log_path, 'a') as f:
                f.write(json.dumps(dict(t=time.strftime('%Y-%m-%d %H:%M:%S'), key=list(key), epoch=epoch, retired_mask=mask, **res, table=table, lists={str(k): sorted(v) for k, v in (lists or {}).items()})) + '\n')
