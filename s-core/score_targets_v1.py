#!/usr/bin/env python3
"""score_targets_v1.py - find the cards on this machine and keep a list of TARGETS (ledger #1626, stage 0 of PICKER_SCOPE_v1.md).

Two parts, no card needed:
  scan(...)      what is plugged in: USB devices (vendor:product, serial number, USB position, product text) with the ones this project knows marked, and the
                 serial devices (/dev/serial/by-id).  Read from /sys and /dev only; no root, nothing is opened or sent.
  registry       a list of targets kept in the shell's config file (the same JSON as loader / openocd): id -> card type + how to reach it.  The shell's commands
                 `card scan`, `card add`, `card remove`, `card`, `card ID` use these functions.

What is NOT known (and is not guessed here): the USB id of the Tang Nano 20K's on-board adapter (list every device with `scan(all_devices=True)` and read it off while the board is
plugged in); whether two Kintex cables carry different FT232H serial numbers (the scan shows the serial so you can see).
Identity of a target: the adapter's serial number when it has one, and the USB port position as a fallback (the position changes if the cable is moved)."""
import os, re, json

SYSFS = '/sys/bus/usb/devices'
SERIAL_DIR = '/dev/serial/by-id'
HERE = os.path.dirname(os.path.abspath(__file__))
ID_RE = re.compile(r'^[a-z][a-z0-9_-]{0,15}$')
# (vendor, product) -> what this project knows about it.  Extend it from the config key "usb_ids" (see known_ids).
KNOWN = {('0403', '6014'): dict(kind='ft232h', card_type='kintex_xc7k480t', what='FT232H JTAG adapter (the Kintex card cable)'),
         ('0403', '6010'): dict(kind='ft2232h', card_type='tang_nano_20k', product_contains='sipeed', what='Sipeed USB Debugger (the Tang Nano 20K: two serial ports, which one is JTAG and which the UART is not checked)')}      # read off Alan's machine by `card scan all` (ledger #1627); 0403:6010 is a generic FTDI id, so the product text must say Sipeed

RESERVED = ('scan', 'add', 'remove', 'stamp', 'all', 'list')       # `card WORD` is a command, so these cannot be target ids
class TargetError(Exception): pass

def _read(p):
    try: return open(p).read().strip()
    except OSError: return ''

def known_ids(cfg=None):
    k = dict(KNOWN)
    for s, v in ((cfg or {}).get('usb_ids') or {}).items():           # "0403:6014": {"kind": ..., "card_type": ..., "what": ...}
        if ':' in s: vid, pid = s.lower().split(':', 1); k[(vid, pid)] = dict(v)
    return k

def scan_usb(sysfs=SYSFS, known=None, all_devices=False):
    """-> list of dicts: vid, pid, bus, dev, path, serial, product, manufacturer, known (None or the entry).  Only devices in the known table, unless all_devices (then hubs and everything else too)."""
    known = known if known is not None else KNOWN
    out = []
    try: names = sorted(os.listdir(sysfs))
    except OSError: return out
    for n in names:
        p = os.path.join(sysfs, n); vid, pid = _read(p + '/idVendor').lower(), _read(p + '/idProduct').lower()
        if not vid or not pid or ':' in n: continue                    # entries like 1-2:1.0 are interfaces, not devices
        k = known.get((vid, pid)); prod = _read(p + '/product')
        if k and k.get('product_contains') and k['product_contains'].lower() not in prod.lower(): k = None       # a generic id: only when the product text matches
        if not k and not all_devices: continue                          # by default only devices this project knows; `all` shows everything (to read off an unknown id)
        try: bus, dev = int(_read(p + '/busnum') or 0), int(_read(p + '/devnum') or 0)
        except ValueError: bus = dev = 0
        out.append(dict(vid=vid, pid=pid, bus=bus, dev=dev, path=n, serial=_read(p + '/serial'), product=_read(p + '/product'), manufacturer=_read(p + '/manufacturer'), known=k))
    return out

def scan_serial(serial_dir=SERIAL_DIR):
    """-> list of dicts: name (the stable by-id name), device (the real /dev/ttyUSBn), from /dev/serial/by-id"""
    try: names = sorted(os.listdir(serial_dir))
    except OSError: return []
    return [dict(name=n, device=os.path.realpath(os.path.join(serial_dir, n))) for n in names]

def scan(sysfs=SYSFS, serial_dir=SERIAL_DIR, cfg=None, all_devices=False):
    """-> dict(usb=[...], serial=[...], registry_matches={usb path or serial name: target id}); the second part says which found things are already targets"""
    usb = scan_usb(sysfs, known_ids(cfg), all_devices); ser = scan_serial(serial_dir)
    match = {}
    for tid, t in targets(cfg).items():
        l = t.get('link') or {}
        for u in usb:
            if (l.get('serial') and u['serial'] == l['serial'] and (not l.get('vid') or (u['vid'], u['pid']) == (l['vid'], l['pid']))) or (not l.get('serial') and l.get('usbpath') and u['path'] == l['usbpath']): match[u['path']] = tid
        for s in ser:
            if l.get('serial_name') == s['name']: match[s['name']] = tid
    return dict(usb=usb, serial=ser, registry_matches=match)

def lines(sc):
    """the scan as the lines the shell prints"""
    out = []
    for u in sc['usb']:
        k = u['known']; tid = sc['registry_matches'].get(u['path'])
        out.append('usb %s:%s  %-10s serial %-12s %s%s%s' % (u['vid'], u['pid'], 'position ' + u['path'], u['serial'] or '(none)', (u['manufacturer'] + ' ' + u['product']).strip() or '(no name)',
                   ('  = ' + k['what']) if k else '', ('  [target %s]' % tid) if tid else ''))
    for s in sc['serial']:
        tid = sc['registry_matches'].get(s['name'])
        out.append('serial %s -> %s%s' % (s['name'], s['device'], ('  [target %s]' % tid) if tid else ''))
    return out

# ---------------------------------------------------------------- the registry (inside the shell's config dict)
def targets(cfg): return dict((cfg or {}).get('targets') or {})
def current_id(cfg):
    t = targets(cfg); c = (cfg or {}).get('current_target')
    return c if c in t else None

def add(cfg, tid, card_type, link=None, card_types=None):
    """add or replace a target.  link: dict with any of serial, vid, pid, usbpath, serial_name, port.  Returns the target dict.  cfg is changed in place."""
    if tid in RESERVED: raise TargetError('%r is a card command, choose another id' % tid)
    if not ID_RE.match(tid or ''): raise TargetError('target id %r: lower-case letters, digits, - and _, starting with a letter, at most 16 characters' % (tid,))
    if card_types is None: card_types = [k for k in json.load(open(os.path.join(HERE, 'targets_v1.json'))) if not k.startswith('_')]
    if card_type not in card_types: raise TargetError('unknown card type %r (known: %s)' % (card_type, ', '.join(card_types)))
    link = dict(link or {})
    bad = [k for k in link if k not in ('serial', 'vid', 'pid', 'usbpath', 'serial_name', 'port')]
    if bad: raise TargetError('unknown link field %s' % ', '.join(bad))
    t = cfg.setdefault('targets', {})
    for other, o in t.items():                                                 # two targets must not claim the same adapter
        if other != tid and link and o.get('link') == link: raise TargetError('target %s already uses that link' % other)
    used = {o.get('tcl_port') for o in t.values() if o.get('tcl_port')}
    port = (t.get(tid) or {}).get('tcl_port') or next(p for p in range(6666, 6766) if p not in used)       # a TCL port of its own, so two OpenOCDs never clash
    t[tid] = dict(type=card_type, link=link, tcl_port=port)
    if not current_id(cfg): cfg['current_target'] = tid
    return t[tid]

def remove(cfg, tid):
    t = cfg.get('targets') or {}
    if tid not in t: raise TargetError('no target %r' % tid)
    del t[tid]
    if cfg.get('current_target') == tid: cfg['current_target'] = next(iter(sorted(t)), None)

def select(cfg, tid):
    if tid not in (cfg.get('targets') or {}): raise TargetError('no target %r (card shows the list)' % tid)
    cfg['current_target'] = tid

def link_from_usb(u):
    """the link entry for a scanned USB device: the serial number when it has one, else the USB position"""
    l = dict(vid=u['vid'], pid=u['pid'])
    if u['serial']: l['serial'] = u['serial']
    else: l['usbpath'] = u['path']
    return l

def port_string(t):
    """the port string the tools take: jtag:HOST:PORT for a JTAG target (an OpenOCD of its own on its own TCL port), or the serial device"""
    l = t.get('link') or {}
    if l.get('port'): return l['port']
    return 'jtag:127.0.0.1:%d' % t['tcl_port']

def openocd_cfg(t, base_cfg_text):
    """the OpenOCD config for target t: the base config plus the line that picks THIS adapter (its serial number, else its USB position).  The option names are OpenOCD 0.12's
    (`adapter serial`, `adapter usb location`): NOT yet tried with two adapters on a machine."""
    l = t.get('link') or {}
    if l.get('serial'): extra = 'adapter serial %s\n' % l['serial']
    elif l.get('usbpath'): extra = 'adapter usb location %s\n' % l['usbpath']
    else: return base_cfg_text
    out, done = [], False
    for ln in base_cfg_text.split('\n'):
        out.append(ln)
        if not done and ln.strip().startswith('ftdi vid_pid'): out.append(extra.rstrip('\n')); done = True
    if not done: raise TargetError('the base OpenOCD config has no "ftdi vid_pid" line to put the adapter choice after')
    return '\n'.join(out)


def find_adapter(t, sysfs=SYSFS):
    """the USB device of target t -> dict (as scan_usb) or None.  By serial number, else by USB position, else (no link recorded) the first device of the known kind."""
    l = t.get('link') or {}
    for u in scan_usb(sysfs, all_devices=True):
        if l.get('serial'):
            if u['serial'] == l['serial'] and (not l.get('vid') or (u['vid'], u['pid']) == (l['vid'], l['pid'])): return u
        elif l.get('usbpath'):
            if u['path'] == l['usbpath']: return u
        elif u['known'] and u['known'].get('card_type') == t.get('type'): return u
    return None

class Watch:
    """like link_check_v2.Watch but for ONE target: remembers the device number of ITS adapter between checks.  check() -> (status, message), status 'ok' | 'first' | 'dropped' | 'missing'"""
    def __init__(self, t, sysfs=SYSFS): self.t, self.sysfs, self.last = t, sysfs, None
    def check(self):
        u = find_adapter(self.t, self.sysfs)
        if not u:
            self.last = None
            return 'missing', 'the adapter of this target is not on the USB bus (%s): check the USB lead and the header board, then plug it in again' % (self.describe())
        prev, self.last = self.last, (u['bus'], u['dev'])
        if prev is None: return 'first', 'the adapter is on USB (bus %d, device %d)' % self.last
        if prev != self.last: return 'dropped', 'the adapter dropped off USB and came back since the last check (device %d -> %d): look for a loose header board or lead' % (prev[1], self.last[1])
        return 'ok', 'the adapter is on USB (bus %d, device %d), unchanged' % self.last
    def describe(self):
        l = self.t.get('link') or {}
        return ('serial ' + l['serial']) if l.get('serial') else (('USB position ' + l['usbpath']) if l.get('usbpath') else 'no adapter recorded for it')

def write_openocd_cfg(tid, t, base_cfg_path, folder):
    """write the OpenOCD config of target tid into folder and return its path"""
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, 'openocd_%s.cfg' % tid)
    open(path, 'w').write('# GENERATED for target %s by score_targets_v1.py: the base config plus this adapter\n' % tid + openocd_cfg(t, open(base_cfg_path).read()))
    return path
