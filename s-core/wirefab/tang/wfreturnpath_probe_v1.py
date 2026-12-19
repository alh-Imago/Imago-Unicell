import sys
sys.path.insert(0,'/home/claude/imago-unicell/s-core/wirefab/tang')
import wffailmap_v1 as f
simm,h,r3,W,H=f.simm,f.h,f.r3,f.W,f.H
d=simm.Design(W,H,kinds=h.KINDS,watch=40,anysink=True,idcell=True,hold=True,routes=True,tol=True,stream=True,killable=True,failmap=True)
for cell in (7,13,1):
  for n in (9,10,11,12,13,14,15):
    setup=r3.run(f.WD,f.SC,r3.HOLD,0,0)
    out=d._exec(['Z']+setup[:-2]+['g %02x %x %x'%(r3.HOLD,n,1<<cell),'X'],0)
    x=f.parse_x(out)
    print(cell,n,'valid',x['valid'],'ans',x['ans'],'marked',len(f.cells(x['marks'])),'locks',sorted(f.cells(x['locks'])),flush=True)
