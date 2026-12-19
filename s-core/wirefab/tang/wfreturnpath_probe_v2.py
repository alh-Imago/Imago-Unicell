import sys
sys.path.insert(0,'/home/claude/imago-unicell/s-core/wirefab/tang')
import wffailmap_v1 as f
simm,h,r3,W,H=f.simm,f.h,f.r3,f.W,f.H
d=simm.Design(W,H,kinds=h.KINDS,watch=40,anysink=True,idcell=True,hold=True,routes=True,tol=True,stream=True,killable=True,failmap=True)
setup=r3.run(f.WD,f.SC,r3.HOLD,0,0)
for n,cell in ((12,7),(0,7)):
    out=d._exec(['Z']+setup[:-2]+['g %02x %x %x'%(r3.HOLD,n,1<<cell),'X','T'],0)
    print(n,cell); print('\n'.join(l for l in out.splitlines() if l[:1] in 'QXTD')[:600],flush=True)
