#!/usr/bin/env python3
"""wfboot_multi_v1.py (ledger #2076): simulation group for the MULTI-PLAN BOOT (gen_grid_v25 --boot with plans). Plans: add3_flagged_ids (two sinks by ID), fan_core3 (fan-out by copies, tap), two_progs_fan (two programs at once), each placed by wfplace_v10.preload (RTL simulation, first placement kept) on the registered flag design. Checks: (1) the boot design, sent NOTHING, runs all three plans: B reply says 3 plans, all three passed, boot finished, the sink words equal the expected words, C reply the second sink words, LED3 lit; (2) the same with the expected word of the SECOND plan flipped in the ROM: flag of plan 2 clear, plans 1 and 3 passed, LED3 dark (the check can fail)."""
import sys, os, copy
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import wfplace_v10 as P, wfprog_v12 as PR, wfboot_sim_v2 as B
W, H = 5, 4; kinds = B.KINDS; fc = B.FC; sl = list(range(20))
def make(name):
    prog = PR.Program(open(os.path.join(HERE, '..', 'programs', name + '.wfp')).read())
    found = P.preload(prog, W, H, kinds, watch=40, tries=12, ninputs=3, say=lambda *a: None, keep=1, forkcells=fc, sim='v22', slicein=sl, sliceout=True, framed=True)
    assert found, name
    f = found[0]; pp = PR.PlacedProgram(prog, f['place'], f['sink_cell'], W, H, [f['inputs'][0]], sink2_cell=f.get('sink2_cell'))
    return dict(name=name, words=[[a, d] for a, d in pp.fixed() + pp.per_run(0, 0)], expect=pp.expect(0, 0), expect2=(pp.expect2(0, 0) if prog.sink2 else None))
plans = [make(n) for n in ('add3_flagged_ids', 'fan_core3', 'two_progs_fan')]
for p in plans: print('plan %s: %d RAM words, expect 0x%x, expect2 %s' % (p['name'], len(p['words']), p['expect'], None if p['expect2'] is None else hex(p['expect2'])), flush=True)
bad = 0
r = B.boot_run(plans); print('boot, nothing sent: nplans %d flags 0x%02x LED3 %s words %s words2 %s' % (r['nplans'], r['flags'], 'lit' if r['led3_lit'] else 'dark', [hex(x) for x in r['words']], [hex(x) for x in r['words2']]), flush=True)
ok = r['nplans'] == 3 and r['flags'] == 0x87 and r['led3_lit'] and r['words'] == [p['expect'] for p in plans] and r['words2'] == [p['expect2'] or r['words2'][i] for i, p in enumerate(plans)] and all(r['words2'][i] == p['expect2'] for i, p in enumerate(plans) if p['expect2'] is not None)
print('(1) all three plans passed, words and LED3 as expected:', 'PASS' if ok else 'FAIL'); bad += (not ok)
pb = copy.deepcopy(plans); pb[1]['expect'] ^= 1
r = B.boot_run(pb); print('boot with plan 2 expected word flipped: flags 0x%02x LED3 %s' % (r['flags'], 'lit' if r['led3_lit'] else 'dark'), flush=True)
ok = r['flags'] == 0x85 and not r['led3_lit']
print('(2) the flipped plan fails, the others pass, LED3 dark:', 'PASS' if ok else 'FAIL'); bad += (not ok)
print('RESULT:', 'PASS' if bad == 0 else 'FAIL'); sys.exit(1 if bad else 0)
