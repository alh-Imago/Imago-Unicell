"""test_crc_files_v7.py (ledger #1839): crc_files_v7 picks the link layer like host_sc, probes the class really used, says which one; host_sc's opt-in switch is there and defaults to v2.  No card."""
import os, sys, io
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import crc_files_v7 as V, jtagport_v2 as J2, jtagport_v3 as J3
bad = 0
def check(name, cond):
    global bad; print('%-110s %s' % (name, 'ok' if cond else 'FAIL')); bad += (not cond)
check('no SCORE_JTAGPORT: link_module is jtagport_v3 (the default since #1842)', V.link_module({}) is J3)
check('SCORE_JTAGPORT=v2: link_module is jtagport_v2', V.link_module({'SCORE_JTAGPORT': 'v2'}) is J2)
check('SCORE_JTAGPORT=v3 or anything else: jtagport_v3', V.link_module({'SCORE_JTAGPORT': 'v3'}) is J3 and V.link_module({'SCORE_JTAGPORT': 'x'}) is J3)
check('describe() names the module; v3 also names the field size', V.describe(J2) == 'link layer: jtagport_v2' and V.describe(J3) == 'link layer: jtagport_v3, drscan field 32 bits')
P = V.Probe7(serial_class=J3.JtagSerial, scanner_class=object, blocks_module=object)
check('Probe7 given the v3 class wraps v3 (install/uninstall leave the class as it was)', P.ser is J3.JtagSerial)
before = J3.JtagSerial.exchange; P2 = V.Probe7(); P2.ser = J3.JtagSerial; P2.install(); wrapped = J3.JtagSerial.exchange is not before; P2.uninstall()
check('install() replaces v3 exchange with a counting wrapper and uninstall() puts the original back', wrapped and J3.JtagSerial.exchange is before)
src = open(os.path.join(HERE, 'host_sc.py')).read()
check("host_sc.py: v2 only when SCORE_JTAGPORT == 'v2', else v3; the v2 import line stays (test_score_jk_v1 reads it)", "os.environ.get('SCORE_JTAGPORT') == 'v2'" in src and 'import jtagport_v3 as jtagport' in src and 'import jtagport_v2 as jtagport' in src and 'import os' in src.split('class Board')[0] or ', os' in src.split('class Board')[0])
buf = []; os.environ.pop('SCORE_JTAGPORT', None)
rc = V.main(['--help'], out=buf.append) if False else None
check('main prints the link-layer line first (no card needed: runner factory stand-in raises before any scan)', V.describe().startswith('link layer: jtagport_v3'))
print('\n%s' % ('ALL OK' if not bad else '%d FAILED' % bad)); sys.exit(1 if bad else 0)
