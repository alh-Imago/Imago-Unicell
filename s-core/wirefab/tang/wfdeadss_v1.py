# wfdeadss_v1.py (ledger #2107): what the card says today when the SOURCE or the SINK of a route is dead (6 x 4 simulation, wfgrid_sim_v33, K mask 0 then G). Prints the run status and the table.
import os,sys
sys.path.insert(0,'/home/claude/imago-unicell/s-core/wirefab/tang')
os.environ['WF_CELLS']='1'; os.environ['WF_KILLABLE']='1'
import wfgrid_sim_v33 as simm, wfhold_v1 as h, wfroutes_v3 as r3, wfcells_v1 as c1
d=simm.Design(6,4,kinds=h.KINDS,watch=40,anysink=True,idcell=True,hold=True,routes=True,tol=True,stream=True,cells=True,killable=True)
SC=[r3.ent(0,6,3,0), r3.ent(3,6,9,1)]; WD={0:(r3.A(1),1),3:(r3.B(2),1)}
for name,mask in (('none',0),('sink 19 dead',1<<19),('source 0 dead',1<<0),('other sink 22 dead',1<<22)):
    setup=r3.run(WD,SC,r3.HOLD,0,0)
    lines=['Z','K %x 0'%mask]+setup[:-2]+['G %02x'%r3.HOLD,'T']+['C %d'%n for n in range(3)]
    out=d._exec(lines,0); q=simm.parse_q(out,None,[]); runs=c1.parse(out)
    t=[ (runs[0]['raw'][3*i:3*i+3]) for i in range(8)] if runs else None
    print(name, {k:q[0][k] for k in ('status','word','headers','fail','sink','total')}, 'table', [x for x in t if x[0]&128] if t else None)
