#!/usr/bin/env python3
"""tests for score_names_v2 (ledger #1659): the user's own name is a table row beside the bitstream; the shape name is never changed"""
import os, sys, json, tempfile, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import score_names_v2 as N, score_store_v5 as ST
fails = []
def check(c, m):
    if not c: fails.append(m); print('FAIL', m)

check(N.label_problem('hs4s8u16n1i1024'), 'a shape name is refused as a user name')
check(N.label_problem('') and N.label_problem('x' * 61) and N.label_problem('a\x01b'), 'empty, too long and control characters are refused')
check(N.label_problem('nov 2026 - bigger card') is None, 'free words, dates and spaces are fine')

tmp = tempfile.mkdtemp()
try:
    name = 'hs4s8u16n1i1024'
    d = os.path.join(tmp, 'vivado_out_%s' % name); os.makedirs(d)
    open(os.path.join(d, name + '.bit'), 'wb').write(b'A' * 64)
    json.dump({'build': name, 'line': 'hs', 'blocks': 4, 'slices_per_block': 8, 'unit_lanes': 16, 'units_per_block': 1, 'unit_lw': 4, 'imem_words': 1024, 'mul_units': 1, 'narrow_loads': True}, open(os.path.join(tmp, 'sc_k7_%s.manifest.json' % name), 'w'))
    b = ST.get_build(tmp, name)
    check(N.row_path(b) == os.path.join(d, name + '.build.json'), 'the row sits beside the bitstream')
    r = N.set_label(name, user_name='Nov 29 test card', note='first run', store=tmp)
    check(os.path.exists(N.row_path(b)) and r['user_name'] == 'Nov 29 test card', 'label writes the row')
    check(N.resolve('nov 29 TEST card', tmp) == name, 'the user name resolves, case ignored')
    check(N.resolve('hs4s8u16n1i1024', tmp) is None, 'a shape name is not taken for a user name')
    check(ST.get_build(tmp, name)['name'] == name, 'the build keeps its shape name')
    try: N.set_label(name, user_name='hs4s8u16n1i1024', store=tmp); check(False, 'shape name accepted')
    except ValueError: pass
    # second build with the same user name is refused
    n2 = 'hs2s16u16n1i1024'; d2 = os.path.join(tmp, 'vivado_out_%s' % n2); os.makedirs(d2)
    open(os.path.join(d2, n2 + '.bit'), 'wb').write(b'B' * 64)
    json.dump({'build': n2, 'line': 'hs', 'blocks': 2, 'slices_per_block': 16, 'unit_lanes': 16, 'units_per_block': 1, 'unit_lw': 4, 'imem_words': 1024, 'mul_units': 1, 'narrow_loads': True}, open(os.path.join(tmp, 'sc_k7_%s.manifest.json' % n2), 'w'))
    try: N.set_label(n2, user_name='NOV 29 test card', store=tmp); check(False, 'duplicate user name accepted')
    except ValueError as e: check(name in str(e), 'duplicate refused naming the other build')
    check('Nov 29 test card' in N.table_text(tmp), 'the table lists the row')
    # archive: same bitstream -> nothing moves; different run -> moved, not deleted
    newbit = os.path.join(tmp, 'new.bit'); open(newbit, 'wb').write(b'A' * 64)
    check(N.archive_old(tmp, name, 1.0, newbit) is None, 'identical bitstream is not archived')
    row = json.load(open(N.row_path(b))); row['job_started'] = 100.0; json.dump(row, open(N.row_path(b), 'w'))
    open(newbit, 'wb').write(b'C' * 64)
    a = N.archive_old(tmp, name, 500.0, newbit)
    check(a and os.path.exists(os.path.join(a, 'vivado_out_%s' % name, name + '.bit')) and os.path.exists(os.path.join(a, 'vivado_out_%s' % name, name + '.build.json')), 'old build and its row moved to the archive')
    check(os.path.exists(os.path.join(a, 'sc_k7_%s.manifest.json' % name)), 'old manifest archived too')
    check(not os.path.exists(d), 'current folder cleared for the new run')
finally:
    shutil.rmtree(tmp)
print('ALL PASSED' if not fails else '%d FAILED' % len(fails)); sys.exit(1 if fails else 0)
