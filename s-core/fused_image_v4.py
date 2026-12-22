# fused_image_v4.py (ledger #2215): fused_image_v3.py (left as it ran on the card, #2214) with the job gps_filter_v3.s (gap flag); layout otherwise identical.
"""fused_image_v4.py (ledger #2215): far-RAM image for the fused wirefab + S-Core build with the GPS FILTER job (programs/gps_filter_v3.s).  Like fused_image_v2 but:
 * the job window holds 22 input words (word 0 = the fix, words 1..21 = the filter state) and 22 output words (word 0 = the answer, words 1..21 = the new state); the header says 1 input word and 1 output word, which is what the stream adapter (wf_sc_adapter_v3) uses: it writes the fix to input word 0, starts the batch after ONE word and reads ONE answer word;
 * the batch script has a second SAVE after the answer: output words 1..21 -> far RAM input words 1..21, so the next job's LOAD_DATA finds the state there.
Code store 1024 words, shared RAM 256 words (the build).  usage: python3 fused_image_v4.py out.txt"""
import sys, os, progs, jobio as J, batch as B
SCRIPT, IMAGES, RESULTS = 0x100, 0x200, 0x1000
HERE = os.path.dirname(os.path.abspath(__file__))
def build():
    progs.register('gpsf3', os.path.join(HERE, 'programs', 'gps_filter_v3.s'), expect='iss', out=22, base_dir=HERE, imem=1024, dsh=256, replace=True, check=False)
    job = J.Job(0, 'gpsf3', [0] * 22, 22, hdr_out_len=1)
    link = J.build_link([job], shared_words=256, code_words=1024); lay = B.Layout(IMAGES); sc = B.Script()
    if link.lib[1]: sc.library(*link.lib)
    for cid, k in sorted(link.classes.items()):
        sc.region(cid, k['cbase'], k['clen'], k['dlen'])
        if k['win'] and k['win'][1]: sc.window(cid, *k['win'])
    sc.load_code(0, lay.put(link.words), len(link.words))
    base = J.window_base(link, job); img = [0] * job.window_words
    for a, v in J.prepare(link, job).items(): img[a - base] = v
    img[J.F_IN_LEN] = 1                                              # the adapter waits for ONE word (the fix); the program does not use the count
    wa = lay.put(img); sc.load_data(base, wa, job.window_words)
    sc.submit(0, link.classes[job.cid]['entry'], job.cid); sc.wait(300)
    sc.save(base + job.out_off, RESULTS, 1)                          # the answer word, what the adapter reads
    sc.save(base + job.out_off + 1, wa + job.in_off + 1, 21)         # the new state -> the input words 1..21 of the window image
    sc.end(0x600D)
    lay.put(sc.words(), at=SCRIPT)
    assert SCRIPT + len(sc) <= IMAGES and lay.next < RESULTS, (lay.next, RESULTS)
    d = dict(outw=1, image=lay.image, script=SCRIPT, in_base=wa + job.in_off, out_base=RESULTS, n=1, job=job, link=link, base=base, win_addr=wa)
    d['len_a'] = d['in_base'] - job.in_off + 1
    assert d['image'][d['len_a']] == 1 and d['image'][d['len_a'] + 2] == 1
    return d
if __name__ == '__main__':
    d = build()
    with open(sys.argv[1], 'w') as f:
        for a in sorted(d['image']): f.write('%x %x\n' % (a, d['image'][a]))
    print('SCRIPT_A=%d IN_BASE=%d LEN_A=%d OUT_BASE=%d OUTW=%d lines=%d code words=%d' % (d['script'], d['in_base'], d['len_a'], d['out_base'], d['outw'], len(d['image']), len(d['link'].words)))
