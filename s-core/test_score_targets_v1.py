#!/usr/bin/env python3
"""test_score_targets_v1.py (ledger #1626): the scan on a FAKE /sys and /dev/serial tree, and the target registry.  No card, no USB.  python3 test_score_targets_v1.py"""
import os, sys, tempfile, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import score_targets_v1 as T
bad = 0
def check(name, cond):
    global bad
    print('%-122s %s' % (name, 'ok' if cond else 'FAIL')); bad += (not cond)
def dev(root, name, vid, pid, serial='', product='', manu='', cls='00', bus=1, num=2):
    d = os.path.join(root, name); os.makedirs(d)
    for k, v in dict(idVendor=vid, idProduct=pid, bDeviceClass=cls, busnum=str(bus), devnum=str(num), serial=serial, product=product, manufacturer=manu).items():
        if v != '': open(os.path.join(d, k), 'w').write(v + '\n')
tmp = tempfile.mkdtemp(); sysfs = os.path.join(tmp, 'usb'); sd = os.path.join(tmp, 'serial'); os.makedirs(sysfs); os.makedirs(sd)
dev(sysfs, 'usb1', '1d6b', '0002', cls='09', product='xHCI Host Controller')            # root hub
dev(sysfs, '1-1', '8087', '0024', cls='09')                                                 # a hub
dev(sysfs, '1-2', '0403', '6014', serial='FT9ABCDE', product='Single RS232-HS', manu='FTDI', bus=1, num=7)      # Kintex cable A
dev(sysfs, '1-3.2', '0403', '6014', serial='FT9ZZZZZ', product='Single RS232-HS', manu='FTDI', bus=1, num=9)    # Kintex cable B
dev(sysfs, '1-4', '046d', 'c52b', product='Receiver', manu='Logitech', num=4)               # a mouse dongle: not ours
os.makedirs(os.path.join(sysfs, '1-2:1.0'))                                                 # an interface entry: must be ignored
real = os.path.join(tmp, 'ttyUSB1'); open(real, 'w').close(); os.symlink(real, os.path.join(sd, 'usb-Sipeed_Debugger_1234-if01-port0'))
sc = T.scan(sysfs, sd)
check('only the two Kintex cables are listed by default (hubs, mouse and interface entries left out)', [u['path'] for u in sc['usb']] == ['1-2', '1-3.2'])
check('the serial numbers and positions are read', [u['serial'] for u in sc['usb']] == ['FT9ABCDE', 'FT9ZZZZZ'] and sc['usb'][1]['path'] == '1-3.2')
check('they are marked as the Kintex cable', all(u['known'] and u['known']['card_type'] == 'kintex_xc7k480t' for u in sc['usb']))
check('the serial device is listed with its real device', sc['serial'] == [dict(name='usb-Sipeed_Debugger_1234-if01-port0', device=os.path.realpath(real))])
sa = T.scan(sysfs, sd, all_devices=True); check('all_devices lists everything that is a device (hubs, mouse), still not interface entries', len(sa['usb']) == 5)
check('a missing /sys or /dev/serial gives an empty scan, not an error', T.scan(os.path.join(tmp, 'nope'), os.path.join(tmp, 'nope2')) == dict(usb=[], serial=[], registry_matches={}))
cfg = {'usb_ids': {'350B:1301': {'kind': 'tang', 'card_type': 'tang_nano_20k', 'what': 'Tang adapter'}}}
dev(sysfs, '1-5', '350b', '1301', serial='TANG1', product='Debugger')
check('a usb id added in the config is recognised (case does not matter)', [u['known']['kind'] for u in T.scan(sysfs, sd, cfg)['usb'] if u['path'] == '1-5'] == ['tang'])
# the generic FTDI id is the Tang only when the product text says Sipeed (ledger #1627)
dev(sysfs, '1-6', '0403', '6010', serial='2025030317', product='SIPEED USB Debugger', manu='SIPEED'); dev(sysfs, '1-7', '0403', '6010', serial='OTHER', product='Dual RS232-HS', manu='FTDI')
s6 = T.scan(sysfs, sd); check('0403:6010 with product Sipeed is recognised as the Tang Nano 20K', any(u['path'] == '1-6' and u['known'] and u['known']['card_type'] == 'tang_nano_20k' for u in s6['usb']))
check('0403:6010 of another product is NOT taken for a Tang', not any(u['path'] == '1-7' for u in s6['usb']))
# registry
cfg = {}
a = T.add(cfg, 'k7a', 'kintex_xc7k480t', T.link_from_usb(sc['usb'][0]))
b = T.add(cfg, 'k7b', 'kintex_xc7k480t', T.link_from_usb(sc['usb'][1]))
check('the first target becomes current', cfg['current_target'] == 'k7a')
check('each target has a TCL port of its own', a['tcl_port'] != b['tcl_port'] and a['tcl_port'] == 6666)
check('the link keeps the serial number', a['link'] == dict(vid='0403', pid='6014', serial='FT9ABCDE'))
check('a device without a serial number is identified by its USB position', T.link_from_usb(dict(vid='0403', pid='6014', serial='', path='1-9')) == dict(vid='0403', pid='6014', usbpath='1-9'))
sc2 = T.scan(sysfs, sd, cfg); check('the scan says which found devices are already targets', sc2['registry_matches'] == {'1-2': 'k7a', '1-3.2': 'k7b'})
check('the printed lines carry the target id and the serial number', any('FT9ABCDE' in l and '[target k7a]' in l for l in T.lines(sc2)) and any(l.startswith('serial ') for l in T.lines(sc2)))
T.select(cfg, 'k7b'); check('card ID switches the current target', cfg['current_target'] == 'k7b')
for f, args in ((T.select, ('nope',)), (T.remove, ('nope',))):
    try: f(cfg, *args); ok = False
    except T.TargetError: ok = True
    check('an unknown id is an error (%s)' % f.__name__, ok)
for args, why in ((('Bad Id', 'kintex_xc7k480t'), 'a bad id'), (('x1', 'no_such_card'), 'an unknown card type'), (('x2', 'kintex_xc7k480t', {'colour': 1}), 'an unknown link field'), (('x3', 'kintex_xc7k480t', T.link_from_usb(sc['usb'][0])), 'the same adapter twice')):
    try: T.add(cfg, *args); ok = False
    except T.TargetError: ok = True
    check('add refuses ' + why, ok)
T.remove(cfg, 'k7b'); check('removing the current target makes another one current', cfg['current_target'] == 'k7a' and list(cfg['targets']) == ['k7a'])
T.remove(cfg, 'k7a'); check('removing the last target leaves none current', cfg['current_target'] is None)
c2 = {}; T.add(c2, 'm1', 'kintex_xc7k480t', {'serial': 'S1'}); T.add(c2, 'm2', 'kintex_xc7k480t', {'serial': 'S2'}); T.remove(c2, 'm1'); T.add(c2, 'm3', 'kintex_xc7k480t', {'serial': 'S3'})
check('a freed TCL port is used again, never one that is in use', c2['targets']['m3']['tcl_port'] == 6666 and c2['targets']['m2']['tcl_port'] == 6667)
t = dict(type='kintex_xc7k480t', link=dict(serial='FT9ABCDE'), tcl_port=6667)
base = open(os.path.join(HERE, 'k7', 'openocd_ft232h.cfg')).read()
o = T.openocd_cfg(t, base); lines_ = o.split('\n'); i = [n for n, l in enumerate(lines_) if l.startswith('ftdi vid_pid')][0]
check('the OpenOCD config gets the adapter serial right after the vid_pid line, nothing else changes', lines_[i + 1] == 'adapter serial FT9ABCDE' and '\n'.join(lines_[:i + 1] + lines_[i + 2:]) == base)
check('by position when there is no serial number', 'adapter usb location 1-3.2' in T.openocd_cfg(dict(link=dict(usbpath='1-3.2')), base))
check('with no adapter choice the base config is returned unchanged', T.openocd_cfg(dict(link={}), base) == base)
check('port_string: a JTAG target talks to its own OpenOCD', T.port_string(t) == 'jtag:127.0.0.1:6667' and T.port_string(dict(link=dict(port='/dev/ttyUSB1'), tcl_port=1)) == '/dev/ttyUSB1')
json.dumps(cfg); check('the registry is plain JSON (it is kept in the shell config file)', True)
print('FAILED %d' % bad if bad else 'ALL PASSED'); sys.exit(1 if bad else 0)
