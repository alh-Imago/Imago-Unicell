"""fused_image_v2.py (ledger #2149): fused_image_v1.build plus LEN_A, the far-RAM address of the job window's header word w1 (the number of input words), which the stream adapter wf_sc_adapter_v2 reads; w3 (the number of output words) is at LEN_A + 2.
usage: python3 fused_image_v2.py out.txt [N] [vsum|vscale]"""
import sys, fused_image_v1 as F1
def build(n=4, kind='vsum'):
    d = F1.build(n, kind); d['len_a'] = d['in_base'] - d['job'].in_off + 1
    assert d['image'][d['len_a']] == n, (d['image'][d['len_a']], n)
    assert d['image'][d['len_a'] + 2] == d['outw']
    return d
if __name__ == '__main__':
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    d = build(n, sys.argv[3] if len(sys.argv) > 3 else 'vsum')
    with open(sys.argv[1], 'w') as f:
        for a in sorted(d['image']): f.write('%x %x\n' % (a, d['image'][a]))
    print('SCRIPT_A=%d IN_BASE=%d LEN_A=%d OUT_BASE=%d OUTW=%d words=%d lines=%d' % (d['script'], d['in_base'], d['len_a'], d['out_base'], d['outw'], n, len(d['image'])))
