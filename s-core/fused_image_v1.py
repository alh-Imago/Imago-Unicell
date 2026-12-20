"""fused_image_v1.py (ledger #2144): far-RAM image for the fused wirefab + S-Core simulation: ONE job (vsum over N input words), a batch script that loads the code and the
job window from far RAM, submits it, waits and saves the answer.  The N input words of the window image are left ZERO: the wirefab adapter writes them (IN_BASE).
Prints the adapter parameters; writes <out> as lines 'addr value' (hex).  usage: python3 fused_image_v1.py out.txt [N] [vsum|vscale]"""
import sys, jobio as J, batch as B
SCRIPT, IMAGES, RESULTS = 0x100, 0x200, 0x1000
def build(n=4, kind='vsum'):
    ol = n if kind == 'vscale' else 1
    job = J.Job(0, kind, list(range(1, n + 1)), ol)
    link = J.build_link([job]); lay = B.Layout(IMAGES); sc = B.Script()
    if link.lib[1]: sc.library(*link.lib)
    for cid, k in sorted(link.classes.items()):
        sc.region(cid, k['cbase'], k['clen'], k['dlen'])
        if k['win'] and k['win'][1]: sc.window(cid, *k['win'])
    sc.load_code(0, lay.put(link.words), len(link.words))
    base = J.window_base(link, job); img = [0] * job.window_words
    for a, v in J.prepare(link, job).items(): img[a - base] = v
    for i in range(n): img[job.in_off + i] = 0                       # the adapter fills these
    wa = lay.put(img); sc.load_data(base, wa, job.window_words)
    sc.submit(0, link.classes[job.cid]['entry'], job.cid); sc.wait(300)
    sc.save(base + job.out_off, RESULTS, ol); sc.end(0x600D)
    lay.put(sc.words(), at=SCRIPT)
    assert SCRIPT + len(sc) <= IMAGES and lay.next < RESULTS
    return dict(outw=ol, image=lay.image, script=SCRIPT, in_base=wa + job.in_off, out_base=RESULTS, n=n, job=job)
if __name__ == '__main__':
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    d = build(n, sys.argv[3] if len(sys.argv) > 3 else 'vsum')
    with open(sys.argv[1], 'w') as f:
        for a in sorted(d['image']): f.write('%x %x\n' % (a, d['image'][a]))
    print('SCRIPT_A=%d IN_BASE=%d OUT_BASE=%d OUTW=%d words=%d lines=%d' % (d['script'], d['in_base'], d['out_base'], d['outw'], n, len(d['image'])))
