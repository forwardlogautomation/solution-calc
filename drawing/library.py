"""Builds AIRROB_BLOCK_LIBRARY from the robot shapes in the user's own template. Usage: python3 library.py template.dxf
Front/side blocks 0,0 = bottom of first rack beam at the rack face; top blocks 0,0 = left end of the row at the rack face."""
import ezdxf,logging,sys;logging.disable(50)
from ezdxf import bbox
from ezdxf.enums import TextEntityAlignment as TA
G_=globals();C=dict(P=450,L1=671,W0=450,G0=30,H0=370,LN=580,GAP=580,LEV=16,TOPL=16,MIDL=9,NTR=3,BAYS=7,ROB=1,S=75);C.update(G_.get('CFG') or {})
PT=G_.get('PARTS');SAVE=G_.get('SAVE');T=None if PT else ezdxf.readfile(G_.get('TPL') or sys.argv[1])   # the user's AIRROB_TEMPLATE_V3.dwg, converted to DXF
def stored(name,make):
    if PT:return [f.copy() for f in PT.blocks['P_'+name]]
    L=make()
    if SAVE is not None:
        b=SAVE.blocks.new('P_'+name)
        for f in L:
            f=f.copy();f.dxf.discard('linetype');b.add_foreign_entity(f,copy=False)
    return L
OX,FL=-32871,37137;LT=671;P,L1,W0,G0,H0,LN,GP,S_=(C[k] for k in('P','L1','W0','G0','H0','LN','GAP','S'))
BW=4*W0+5*G0;BP=BW+90;DEP=LN+20;TG_=50+GP      # clear bay, bay to bay, rack depth, top beam bottom to rack top
LEVN,NBAY,TOPL,MIDL=C['LEV'],C['BAYS'],C['TOPL'],C['MIDL'];RACK=L1+(LEVN-1)*P+TG_
OWN=G_.get('DOC') is None;N=G_.get('DOC') or ezdxf.new('R2018',setup=False)
if OWN:N.header['$INSUNITS']=4;N.header['$LTSCALE']=1;N.styles.get('Standard').dxf.font='arial.ttf'
M=N.modelspace()
parts={k:[] for k in('TRACK','TOP','MAST','FLOORBOT','BODY')};mid=0;seen=set()
def flat(e):
    if e.dxftype()=='INSERT':
        for v in e.virtual_entities():
            c=e.dxf.color
            if v.dxf.color==0 or(v.dxf.color==256 and v.dxf.layer=='0'):v.dxf.color=c if c not in(0,256) else 7
            yield from flat(v)
    else:yield e
if T:
    for e in T.entitydb['15D90'].virtual_entities():
        x=bbox.extents([e]);a,b=x.extmin.y-FL,x.extmax.y-FL;c=e.dxf.color
        if e.dxftype()=='TEXT':continue
        if e.dxf.hasattr('true_color'):e.dxf.discard('true_color')
        if b<560 and c!=2:k='FLOORBOT'
        elif b-a>700:k='MAST'
        elif 3280<a and b<3500:mid+=1;continue
        elif 5980<a and b<6200:k='TRACK'
        elif 580<a and b<800 and(c!=2 or(x.extmin.x-T.entitydb['15D90'].dxf.insert.x>320 and x.extmax.x-T.entitydb['15D90'].dxf.insert.x<998)):mid+=1;continue   # bent bottom track, replaced by the straight one
        elif a>6800:k='TOP'
        else:k='BODY'
        for f in flat(e):
            x=bbox.extents([f]);key=(k,f.dxftype(),f.dxf.color)+tuple(round(v,1) for p in(x.extmin,x.extmax) for v in(p.x,p.y))+((round(f.dxf.start.x,1),round(f.dxf.start.y,1)) if f.dxftype()=='LINE' else (id(f),))
            if key in seen:continue
            seen.add(key);f.translate(-OX,-FL-LT,0);f.dxf.layer='0'
            if f.dxf.color==256:f.dxf.color=7
            parts[k].append(f)
for k_ in parts:parts[k_]=stored('F_'+k_,lambda:parts[k_])
print({k:len(v) for k,v in parts.items()},'mid skipped',mid)
def fill(name,es,dx=0,dy=0):
    b=N.blocks.new(name)
    for f in es:
        f=f.copy();f.translate(dx,dy,0);b.add_foreign_entity(f,copy=False)
    return b
from dynblock import Dyn
for f in parts['FLOORBOT']:                            # the tote on the floorbot follows the tote size (template: 450 x 370, standing at 169)
    if f.dxftype()=='LINE' and f.dxf.color==7 and max(f.dxf.start.y,f.dxf.end.y)+LT>500:
        for q in('start','end'):
            p=f.dxf.get(q);f.dxf.set(q,(p.x+(1 if p.x>1069 else -1)*(W0-450)/2,p.y+(H0-370 if p.y+LT>400 else 0)))
MT=7201-LT;fill('FL_AR_MAST_TOP',parts['TOP'],-1000,-MT);fill('FL_AR_FLOORBOT_FRONT',parts['FLOORBOT'],0,LT);fill('FL_AR_BRACKETS',[f for f in parts['TRACK'] if f.dxf.color==2],0,-5400)
fill('FL_AR_BODY',[f for f in parts['BODY']])
from ezdxf.entities import LWPolyline
def poly(f):          # small ellipses / splines / cut arcs become polylines, so they can stretch
    if f.dxftype() in('LINE','LWPOLYLINE','CIRCLE'):return f
    p=[(v.x,v.y) for v in f.flattening(.2)];q=LWPolyline.new(dxfattribs={'layer':'0','color':f.dxf.color});q.set_points(p,format='xy');return q
BEAM=[poly(f) for f in parts['TRACK'] if f.dxf.color!=2]
for f in BEAM:                                        # rail ends follow the bay width
    far=lambda p:p[0]>1850
    if f.dxftype()=='LINE':
        for q in('start','end'):
            p=f.dxf.get(q)
            if far(p):f.dxf.set(q,(p.x+BW-1950,p.y))
    elif f.dxftype()=='LWPOLYLINE':f.set_points([(p[0]+(BW-1950 if far(p) else 0),*p[1:]) for p in f.get_points('xyseb')],format='xyseb')
    elif far(f.dxf.center):f.translate(BW-1950,0,0)
B=N.blocks.new('FL_AIRROB_FRONT')
def put(f,dy=0):
    f=f.copy();f.translate(0,dy,0);B.add_foreign_entity(f,copy=False);return f
D=RACK-L1-MT;mast=[]
for f in parts['MAST']:
    f=put(f);s,e=f.dxf.start,f.dxf.end
    if max(s.y,e.y)+LT>6900:
        mast.append(f)
        if s.y>e.y:f.dxf.start=(s.x,s.y+D)
        else:f.dxf.end=(e.x,e.y+D)
B.add_blockref('FL_AR_BODY',(0,0));mast.append(B.add_blockref('FL_AR_MAST_TOP',(1000,RACK-L1)));bot=B.add_blockref('FL_AR_FLOORBOT_FRONT',(0,-L1))
track=lambda y:[put(f,y-5400) for f in BEAM]+[B.add_blockref('FL_AR_BRACKETS',(0,y))]
t1,t2,t3=track(0),track((MIDL-1)*P),track((TOPL-1)*P)
g=Dyn(N,B)
g.linear('Top track height',(-450,0),(-450,(TOPL-1)*P),'From bottom of first rack beam',300,15000,S_,off=350);g.move('Top track height',t3)
g.linear('Middle track height',(-450,0),(-450,(MIDL-1)*P),'From bottom of first rack beam',300,15000,S_,off=350);g.move('Middle track height',t2)
g.linear('Mast height',(1037,0),(1037,RACK-L1),'From bottom of first rack beam',1000,20000,off=350)
print('mast parts',g.stretch('Mast height',mast,(430,RACK-L1-479,1550,RACK-L1+171)))
g.linear('First beam height',(-450,0),(-450,-L1),'Floor to bottom of first rack beam',300,2000,off=350);g.move('First beam height',[bot])
g.linear('Bay width',(0,-250),(BW,-250),'Clear width between uprights',1200,4000,off=150)
print('track ends',g.stretch('Bay width',[f for f in t1+t2+t3 if f.dxftype()!='INSERT'],(BW-100,-900,BW+750,16000)))
g.visibility('Tracks',(-450,300),dict(sorted({'3 tracks':([],[]),'2 tracks':(t2,['Middle track height'])}.items(),key=lambda t:t[0][0]!=str(C['NTR']))),'2 or 3 horizontal tracks')
g.commit()

# ================= racks: every corner carries multipliers for tote width/gap (x), level height (y) ...
import math
from collections import defaultdict
from ezdxf.upright import upright
class Pts:
    def __init__(s,b):s.b=b;s.v=[]
    def rect(s,x0,y0,x1,y1,c,m):      # m(corner x side 0/1, corner y side 0/1) -> {parameter:multiplier}
        e=s.b.add_lwpolyline([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],close=True,dxfattribs={'color':c})
        for k,(x,y,i,j) in enumerate(((x0,y0,0,0),(x1,y0,1,0),(x1,y1,1,1),(x0,y1,0,1))):s.v.append((e,k,(x,y),m(i,j)))
        return e
    def line(s,p,q,c,mp,mq):
        e=s.b.add_line(p,q,dxfattribs={'color':c});s.v+=[(e,0,p,mp),(e,1,q,mq)];return e
    def ins(s,n,p,m):e=s.b.add_blockref(n,p);s.v.append((e,0,p,m));return e
import numpy as np
SHARED=0
def actions(g,P,splits):
    """One stretch per parameter and multiplier, cut into as few frames as possible.
    A frame may hold only its own corners; where another corner sits on the very same spot, it must belong to an object that is not in the action."""
    global SHARED
    n=0;XY=np.array([p for _,_,p,_ in P.v]);ID=np.array([id(e) for e,_,_,_ in P.v])
    for par in splits:
        V=np.array([m.get(par,0) for _,_,_,m in P.v],float)
        for mu in sorted(set(V[V!=0])):
            ix=np.where(V==mu)[0];rows=defaultdict(list)
            for k in ix:rows[(round(XY[k][1]),0) if splits[par] else (0,0)].append(k)
            def bad(L):
                a,b=XY[L].min(0)-1,XY[L].max(0)+1;f=((XY>=a)&(XY<=b)).all(1)&(V!=mu)
                return f
            cur=[];out=[]
            for y in sorted(rows):
                if cur and not bad(cur+rows[y]).any():cur=cur+rows[y]
                else:
                    if cur:out.append(cur)
                    cur=rows[y]
            out.append(cur)
            for L in out:
                f=bad(L)
                if f.any():
                    mine=set(ID[L]);assert not any(ID[k] in mine for k in np.where(f)[0]),(par,mu);SHARED+=1
                g.stretch_pts(par,[P.v[k][:3] for k in L],mu);n+=1
    return n
TW,TG,TH,TL,PI,FB,GAP='Tote width','Tote gap','Tote height','Tote length','Level height','First beam height','Top gap'
MAXL=max(26,LEVN);one,yk=0,1
# ---- front view rack: 0,0 = same reference point as AIRROB
for k in range(MAXL):
    b=N.blocks.new('FL_LEVEL_%02d'%(k+1));b.add_text('%dF'%(k+1),height=100,dxfattribs={'color':4}).set_placement((0,0))
# parts of the user's own rack: upright holes (75 pitch) and beam hooks
lc=lambda f:{'03':1,'中心线':1}.get(f.dxf.layer,7) if f.dxf.color in(0,256) else f.dxf.color
def cleaned(es,dx,dy):
    k0=set();out=[]
    for f in es:
        if f.dxftype() in('REGION','MTEXT'):continue
        x=bbox.extents([f]);k=(f.dxftype(),)+tuple(round(v,1) for p in(x.extmin,x.extmax) for v in(p.x,p.y))+((round((f.dxf.end.x-f.dxf.start.x)*(f.dxf.end.y-f.dxf.start.y),1),) if f.dxftype()=='LINE' else ())
        if k in k0:continue
        k0.add(k);c=lc(f)
        q=f.copy();q.translate(dx,dy,0);q.dxf.layer='0';q.dxf.color=c;q.dxf.discard('linetype');q.dxf.discard('true_color');out.append(q)
    return out
def part(name,L,copies=(0,)):
    b=N.blocks.new(name)
    for f in L:
        for j in copies:q=f.copy();q.translate(0,S_*j,0);b.add_foreign_entity(q,copy=False)
def holes():
    U=list(T.blocks['Upright Beam_75mm']);ux,uy=9807.273,357.49
    H_=[f for f in U if not(f.dxftype()=='LINE' and(abs(f.dxf.start.y-f.dxf.end.y)>74 or abs(f.dxf.start.x-f.dxf.end.x)>89))]
    return cleaned(H_,-ux,-uy)
HT_=stored('HOLES',holes)
part('FL_UP_UP',HT_,range(5 if S_==75 else 7));part('FL_UP_DOWN',HT_,range(-4 if S_==75 else -6,0));part('FL_UP_LOW',HT_,range(-int((L1-S_+4)//S_),0));part('FL_UP_TOP',HT_,range(int((TG_-S_-60)//S_)+1))
part('FL_UP_FLOOR',HT_);part('FL_UP_END',HT_,(-1,))
def hooks():
    pnl=next(e for e in T.blocks['*U75'] if e.dxftype()=='INSERT' and e.dxf.name=='Horizontal panel_big tote');io=T.entitydb['15DF8'].dxf.insert
    def fl2(e):
        if e.dxftype()=='INSERT':
            for v in e.virtual_entities():yield from fl2(v)
        else:yield e
    hs=[e for e in pnl.virtual_entities() if e.dxftype()=='INSERT']
    out={}
    for e in hs:
        es=[f for f in fl2(e) if f.dxftype()!='REGION'];x=bbox.extents(es);left=x.extmin.x+io.x-(-32871)<900
        out['L' if left else 'R']=cleaned(es,io.x+32871-(0 if left else 1950),io.y-37137-671-.5)
    return out
HK={} if PT else hooks()
for q_ in 'LR':part('FL_HOOK_'+q_,stored('HOOK_'+q_,lambda:HK[q_]))
for FN in('FL_RACK_FRONT','FL_RACK_FRONT_ROW'):
    RF=N.blocks.new(FN);P1=Pts(RF);lev={};upr={};G4=4
    base=[]
    for s_,x in((0,-90),(1,BW)):
        m={TW:4*s_,TG:5*s_};base+=[P1.ins('FL_UP_LOW',(x,G4),m),P1.ins('FL_UP_FLOOR',(x,-L1),{**m,FB:1})]
    for k in range(MAXL):
        y=k*P;L=[]
        for yy in(y,y+50):L.append(P1.line((6,yy),(BW-6,yy),7,{PI:k},{TW:4,TG:5,PI:k}))
        L+=[P1.ins('FL_HOOK_L',(0,y),{PI:k}),P1.ins('FL_HOOK_R',(BW,y),{TW:4,TG:5,PI:k})]
        for t in range(4):
            x=G0+(W0+G0)*t;L.append(P1.rect(x,y+50,x+W0,y+50+H0,8,lambda i,j:{TW:t+i,TG:t+1,PI:k,TH:j}))
        if FN=='FL_RACK_FRONT':L.append(P1.ins('FL_LEVEL_%02d'%(k+1),(BW+240,y+180),{TW:4,TG:5,PI:k}))
        top=y+TG_;up=[]
        for s_,x in((0,-90),(1,BW)):
            m={TW:4*s_,TG:5*s_}
            if k:L+=[P1.ins('FL_UP_UP',(x,y-P+G4),{**m,PI:k-1}),P1.ins('FL_UP_DOWN',(x,y+G4),{**m,PI:k})]      # holes between level k and k+1
            up+=[P1.ins('FL_UP_TOP',(x,y+G4),{**m,PI:k}),P1.ins('FL_UP_END',(x,top),{**m,PI:k,GAP:1})]
            up.append(P1.rect(x,-L1,x+90,top,7,lambda i,j:{**m,PI:k*j,GAP:j,FB:1-j}))
            up+=[P1.line((x+d,-L1),(x+d,top),7,{**m,FB:1},{**m,PI:k,GAP:1}) for d in(37.5,43,47,52.5)]
        lev[k+1]=L;upr[k+1]=up
    g=Dyn(N,RF)
    g.linear(PI,(-300,0),(-300,P),'Beam to beam: Big 450, Small 375',300,675 if S_==75 else 650,S_,off=150)
    g.linear(TW,(G0,-120),(G0+W0,-120),'Tote size along the bay: Big 450, Small 415',200,800,off=-100);g.linear(TG,(G0+W0,-330),(2*G0+W0,-330),'Space between totes: Big 30, Small 28',5,200,off=-100)
    g.linear(TH,(255,50),(255,50+H0),'Big 370, Small 260',100,800,off=60)
    g.linear(FB,(-300,0),(-300,-L1),'Floor to bottom of first rack beam',300,2000,off=150)
    g.linear(GAP,(BW+450,(LEVN-1)*P+50),(BW+450,(LEVN-1)*P+TG_),'Top beam to top of rack: Big min 580, Small min 500',200,3000,off=150)
    print('front rack actions',actions(g,P1,{TW:one,TG:one,PI:yk,TH:yk,GAP:yk,FB:one}))
    def states(lev,upr,first):
        return {('%d levels'%n):([e for k,L in lev.items() if k>n for e in L]+[e for k,L in upr.items() if k!=n for e in L],[]) for n in [first]+[q for q in range(3,MAXL+1) if q!=first]}
    g.visibility('Levels',(BW+450,300),states(lev,upr,LEVN),'Number of rack levels');g.commit()
# ---- side view racks, as the user's template: uprights, top and bottom ties, zigzag bracing. 0,0 = rack face towards AIRROB, bottom of first beam
for nm,rows,st in(('FL_RACK_SIDE_SINGLE',1,1),('FL_RACK_SIDE_DOUBLE',2,1.5)):
    B_=N.blocks.new(nm);P2=Pts(B_);lev=defaultdict(list);upr={};D_=DEP*rows;R_=(-60,0);L_=(-D_+60,rows)
    P2.line((R_[0],-77),(L_[0],-77),7,{},{TL:rows})
    j=0
    while j*st<MAXL-1:                      # bracing: one line per level (single) or per 1.5 levels (double)
        a_,b_=(R_,L_) if j%2 else (L_,R_)
        lev[math.ceil((j+1)*st)+1].append(P2.line((a_[0],j*st*P-77),(b_[0],(j+1)*st*P-77),7,{TL:a_[1],PI:j*st},{TL:b_[1],PI:(j+1)*st}));j+=1
    for k in range(MAXL):
        y=k*P;top=y+TG_;last=int(k/st+1e-9);a_,b_=(R_,L_) if last%2 else (L_,R_)
        upr[k+1]=[P2.rect(-60,-L1,0,top,7,lambda i,j:{PI:k*j,GAP:j,FB:1-j}),P2.rect(-D_,-L1,-D_+60,top,7,lambda i,j:{TL:rows,PI:k*j,GAP:j,FB:1-j}),
          P2.line((R_[0],top-53),(L_[0],top-53),7,{PI:k,GAP:1},{TL:rows,PI:k,GAP:1}),P2.line((a_[0],last*st*P-77),(b_[0],top-53),7,{TL:a_[1],PI:last*st},{TL:b_[1],PI:k,GAP:1})]
    g=Dyn(N,B_);x_=-D_-250
    g.linear(PI,(x_,0),(x_,P),'Same as front view',300,675 if S_==75 else 650,S_,off=150)
    g.linear(TL,(-10,-150),(-10-LN,-150),'Tote size across the rack; rack depth = tote + 20',300,900,off=100)
    g.linear(FB,(x_,0),(x_,-L1),'Same as front view',300,2000,off=150);g.linear(GAP,(x_,(LEVN-1)*P+50),(x_,(LEVN-1)*P+TG_),'Same as front view',200,3000,off=150)
    print(nm,actions(g,P2,{PI:yk,TL:one,GAP:yk,FB:one}))
    g.visibility('Levels',(x_,300),states(lev,upr,LEVN),'Same as front view');g.commit()
# ---- top view racks: 0,0 = left end of the row, face towards AIRROB; rack goes up
MAXB=max(20,NBAY)
for nm,rows in(('FL_RACK_TOP_SINGLE',1),('FL_RACK_TOP_DOUBLE',2)):
    B_=N.blocks.new(nm);P3=Pts(B_);bay={};D_=DEP*rows
    up=lambda k:P3.rect(BP*k,0,BP*k+90,D_,7,lambda i,j:{TW:4*k,TG:5*k,TL:rows*j})
    U0=up(0)
    for k in range(MAXB):
        x0=BP*k+90;L=[P3.rect(x0,0,x0+BW,D_,7,lambda i,j:{TW:4*(k+i),TG:5*(k+i),TL:rows*j}),up(k+1)]
        for r_ in range(rows):
            for t in range(4):
                x=x0+G0+(W0+G0)*t;y=10+DEP*r_;m=lambda i,j:{TW:4*k+t+i,TG:5*k+t+1,TL:r_+j}
                L+=[P3.rect(x,y,x+W0,y+LN,7,m),P3.line((x,y),(x+W0,y+LN),7,m(0,0),m(1,1)),P3.line((x,y+LN),(x+W0,y),7,m(0,1),m(1,0))]
        bay[k+1]=L
    g=Dyn(N,B_)
    g.linear(TW,(90+G0,D_+150),(90+G0+W0,D_+150),'Big 450, Small 415',200,800,off=80);g.linear(TG,(90+G0+W0,D_+330),(90+2*G0+W0,D_+330),'Big 30, Small 28',5,200,off=80)
    g.linear(TL,(-150,10),(-150,10+LN),'Tote size across the rack; rack depth = tote + 20',300,900,off=100)
    print(nm,actions(g,P3,{TW:one,TG:one,TL:one}))
    g.visibility('Bays',(-150,-150),{('%d bays'%n if n>1 else '1 bay'):([e for k,L in bay.items() if k>n for e in L],[]) for n in [NBAY]+[q for q in range(1,MAXB+1) if q!=NBAY]},'Number of bays in the row');g.commit()
# ---- side view AIRROB
X_,F_=-26565,37137;SD=defaultdict(list);seen=set()
if T:
    for e in T.entitydb['15DBC'].virtual_entities():
        x=bbox.extents([e]);a,b=x.extmin.y-F_,x.extmax.y-F_
        k='MAST' if b-a>700 and e.dxftype()=='LINE' else 'BR0' if a>=690 and b<=960 else 'BR' if 3390<a and b<3650 else 'BR2' if 6090<a and b<6350 else 'TOP' if a>7100 else 'BODY'
        if k in('BR0','BR2'):continue
        for f in flat(e):
            f.translate(-X_,-F_-LT,0);f.dxf.layer='0';f.dxf.color=2;f.dxf.discard('true_color')
            if f.dxf.hasattr('linetype'):f.dxf.discard('linetype')
            SD[k].append(f)
for k_ in('MAST','BR','TOP','BODY'):SD[k_]=stored('S_'+k_,lambda:SD[k_])
print({k:len(v) for k,v in SD.items()})
SH=-86        # template side view sat higher than the front view; now the track section sits on the front view height
fill('FL_AR_SIDE_BRACKET',SD['BR'],0,-(3371-LT)+SH);fill('FL_AR_SIDE_TOP',SD['TOP'],-200,-MT);fill('FL_AR_SIDE_BODY',SD['BODY'])
B=N.blocks.new('FL_AIRROB_SIDE');mast=[];foot=max([max(f.dxf.start.y,f.dxf.end.y) for f in SD['BODY'] if f.dxftype()=='LINE' and max(f.dxf.start.y,f.dxf.end.y)<20 and abs(f.dxf.start.x-f.dxf.end.x)<1] or [-450])
for f in SD['MAST']:
    f=put(f);lo,hi=('start','end') if f.dxf.start.y<f.dxf.end.y else('end','start');p,q=f.dxf.get(lo),f.dxf.get(hi)
    if p.y+LT<960:f.dxf.set(lo,(p.x,-420))       # mast now runs behind the bottom bracket, like the other brackets
    if q.y+LT>6900:f.dxf.set(hi,(q.x,q.y+D));mast.append(f)
B.add_blockref('FL_AR_SIDE_BODY',(0,0));mast.append(B.add_blockref('FL_AR_SIDE_TOP',(200,RACK-L1)))
s1,s2,s3=[B.add_blockref('FL_AR_SIDE_BRACKET',(0,y)) for y in(0,(MIDL-1)*P,(TOPL-1)*P)]
g=Dyn(N,B)
g.linear('Top track height',(950,0),(950,(TOPL-1)*P),'Same as front view',300,15000,S_,off=-350);g.move('Top track height',[s3])
g.linear('Middle track height',(950,0),(950,(MIDL-1)*P),'Same as front view',300,15000,S_,off=-350);g.move('Middle track height',[s2])
g.linear('Mast height',(200,0),(200,RACK-L1),'Same as front view',1000,20000,off=350);print('side mast',g.stretch('Mast height',mast,(20,RACK-L1-479,400,RACK-L1+171)))
g.visibility('Tracks',(950,300),dict(sorted({'3 tracks':([],[]),'2 tracks':([s2],['Middle track height'])}.items(),key=lambda t:t[0][0]!=str(C['NTR']))),'2 or 3 horizontal tracks');g.commit()
# ---- top view AIRROB: 0,0 = left end of the rack row, rack face; robot goes down into the aisle
ROW=BP*NBAY+90;X_,Y_=-37518,20555
from ezdxf.math import Matrix44
def topview():
    TR=[];RB=[]
    for e in T.entitydb['15FFC'].virtual_entities():
        if e.dxftype()=='INSERT':
            if e.dxf.name=='AIRROB Robot_Top':RB=list(flat(e))
            continue
        TR+=list(flat(e))
    x=bbox.extents(RB,fast=True);CX=(x.extmin.x+x.extmax.x)/2
    for f in RB:f.translate(-CX,-Y_,0);f.transform(Matrix44.scale(-1,1,1));upright(f);f.dxf.layer='0';f.dxf.color=2;f.dxf.discard('true_color')
    out=[]
    for f in TR:
        upright(f);f=poly(f) if f.dxftype()!='LINE' else f;f=f.copy();f.translate(-X_,-Y_,0);f.dxf.layer='0';f.dxf.color=2;f.dxf.discard('true_color');out.append(f)
    return RB,out
RB,TR=(None,None) if PT else topview()
fill('FL_AR_ROBOT_TOP',stored('T_ROBOT',lambda:RB));TR=stored('T_TRACK',lambda:TR)
b=N.blocks.new('FL_AR_PANEL');b.add_lwpolyline([(-150,20),(0,20),(0,532),(-150,532)],close=True,dxfattribs={'color':1})
from ezdxf.enums import TextEntityAlignment as TA
b.add_text('Control Panel',height=45,rotation=90,dxfattribs={'color':1}).set_placement((-75,276),align=TA.MIDDLE_CENTER)
B=N.blocks.new('FL_AIRROB_TOP');tr=[];SEEN=set()
for f in TR:
    f=f.copy()
    if f.dxftype()=='LINE' and abs(f.dxf.start.x-f.dxf.end.x)>3000:
        s,e=sorted((f.dxf.start,f.dxf.end),key=lambda p:p.x);f.dxf.start=(s.x,s.y);f.dxf.end=(e.x+ROW-6210,s.y)
    else:
        x=bbox.extents([f]);dy=0
        if x.extmin.x>3105:
            if not(x.extmin.y>-3 and x.size.y<.5):dy=13.9
            f.translate(ROW-6210,dy,0)
    # turn the track round: control panel end = fixed end at 0,0, free end on the right
    if f.dxftype()=='LINE':
        for q in('start','end'):p=f.dxf.get(q);f.dxf.set(q,(ROW-p.x,p.y))
    elif f.dxftype()=='LWPOLYLINE':f.set_points([(ROW-p[0],p[1],p[2],p[3],-p[4]) for p in f.get_points('xyseb')],format='xyseb')
    elif f.dxftype()=='CIRCLE':f.dxf.center=(ROW-f.dxf.center.x,f.dxf.center.y)
    else:raise TypeError(f.dxftype())
    B.add_foreign_entity(f,copy=False);tr.append(f)
pn=B.add_blockref('FL_AR_PANEL',(0,0));pos=[ROW*(k+.5)/C['ROB'] for k in range(C['ROB'])];pos+=[ROW*q for q in(.74,.26,.91,.09)][:5-len(pos)]
rb=[B.add_blockref('FL_AR_ROBOT_TOP',(x,0)) for x in pos]
g=Dyn(N,B);g.linear('Rack row length',(0,560),(ROW,560),'Control panel end stays, pull the other end',2000,60000,off=120)
print('track end',g.stretch('Rack row length',tr,(ROW-1200,-200,ROW+400,300)))
for k,x in enumerate(pos):g.linear('AIRROB %d position'%(k+1),(0,-900-120*k),(x,-900-120*k),'From control panel end to centre of AIRROB',0,60000,off=-100);g.move('AIRROB %d position'%(k+1),[rb[k]])
g.visibility('Number of AIRROB',(-300,-450),{'%d AIRROB'%n:(rb[n:],['AIRROB %d position'%q for q in range(n+1,6)]) for n in sorted(range(1,6),key=lambda q:(q!=C['ROB'],q))},'AIRROB on this track');g.commit()
print('frames sharing a spot',SHARED)
if OWN:
    # ================= sheet: the six blocks put together as one design (Big, 16 levels, 7 bays)
    N.header['$INSBASE']=(0,0,0)
    N.dimstyles.new('FORWARD',dxfattribs=dict(dimclrd=1,dimclre=1,dimclrt=4,dimtad=0,dimtih=1,dimtoh=1,dimdec=0,dimlunit=2,dimscale=1,dimlfac=1,dimtxt=200,dimasz=120,dimgap=60,dimexe=40,dimexo=60,dimzin=8,dimtxsty='Standard'))
    N.layers.add('S-DIM',color=7)
    def txt(s,x,y,h=110,c=7,al=TA.LEFT):M.add_text(s,height=h,dxfattribs={'color':c}).set_placement((x,y),align=al)
    FX,SX,TX,TY=0,5200,0,-9000
    def place(M):
        M.add_line((FX-1200,-L1),(SX+4600,-L1),dxfattribs={'color':8})
        for n in('FL_RACK_FRONT','FL_AIRROB_FRONT'):M.add_blockref(n,(FX,0))
        for n,x in(('FL_RACK_SIDE_SINGLE',0),('FL_AIRROB_SIDE',0),('FL_RACK_SIDE_DOUBLE',2050),('FL_AIRROB_SIDE',2050),('FL_RACK_SIDE_SINGLE',3500)):M.add_blockref(n,(SX+x,0))
        for n,y in(('FL_RACK_TOP_SINGLE',3500),('FL_AIRROB_TOP',3500),('FL_RACK_TOP_DOUBLE',1450),('FL_AIRROB_TOP',1450),('FL_RACK_TOP_SINGLE',0)):M.add_blockref(n,(TX,TY+y))
    place(M)
    txt('FRONT VIEW',FX+600,7800,200);txt('SIDE VIEW',SX+1000,7800,200);txt('TOP VIEW',TX+6000,TY+5400,200)
    N.set_modelspace_vport(18000,(6000,-500))
    out='AIRROB_BLOCK_LIBRARY_V5.dxf';N.saveas(out);a=ezdxf.readfile(out).audit();print('audit',len(a.errors),len(a.fixes))
