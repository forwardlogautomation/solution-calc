"""AIRROB drawing maker. make(job,v,read) -> (dxf text, summary). job = form fields, v = values of the portal calculation, read(name) -> text of parts.dxf / base.dxf"""
import io,json,runpy,contextlib,ezdxf
import flcad as F
from rules import rules,levels
from ezdxf import bbox
from assoc import Arrays
import os;LIB=os.path.join(os.path.dirname(os.path.abspath(__file__)),'library.py')
class Problem(Exception):pass
clean=lambda t:' '.join(str(t or '').replace('\\','/').replace('{','(').replace('}',')').replace('^',' ').split())
def rd(t):return ezdxf.read(io.StringIO(t))
def make(j,v,read,step_=lambda s:None):
    g=j['calc'];step=int(g.get('pitch') or 75)
    W0,H0,LN,G0=(int(v[k]) for k in('toteW','toteH','toteL','toteGap'))
    P,L1,GAP=rules(g['toteType'],H0,step,j.get('pro',False));usable=int(v['spaceH']-(g.get('setbackH') or 0))
    if not v.get('racksPerRow') or v['racksPerRow']<1 or v['doubleRows']<0:raise Problem('The space is too small for one rack row on each side of an aisle.')
    if step not in(50,75):raise Problem('The drawing works for upright hole steps of 75 or 50 only.')
    LV=min(levels(usable,P,L1,GAP),levels(12000,P,L1,GAP));NB,ND,NA=int(v['racksPerRow']),int(v['doubleRows']),int(v['aisles']);AW=int(v['aisleWidth'])
    ROB=int(v['robotsPerAisle'])
    if LV<3:raise Problem('Only %d level%s fit under %d. The drawing needs at least 3.'%(max(LV,0),'' if LV==1 else 's',usable))
    if not 1<=ROB<=5:raise Problem('The drawing works for 1 to 5 AIRROB per aisle.')
    if not 300<=P<=(675 if step==75 else 650):raise Problem('Level height %d is outside the block range (300 to 675).'%P)
    TOP=int(j.get('topTrackLevel') or LV)
    if not 2<=TOP<=LV:raise Problem('Top track level must be from 2 to %d.'%LV)
    NTR=3 if (TOP-1)*P>6000 else 2;MID=(TOP+2)//2
    BW=4*W0+5*G0;BP=BW+90;ROW=NB*BP+90;D=LN+20;HT=L1+(LV-1)*P+50+GAP;SL,SW=int(v['spaceL']),int(v['spaceW'])
    SUM=2*D+ND*2*D+NA*AW;cells=4*LV*NB*(2+2*ND);allow=int(cells*.95)//4*4;track=(ROW+254)*NTR*NA
    SUMMARY=dict(dict(portal_levels=v['levels'],levels=LV,pitch=P,first=L1,top_space=GAP,height=HT,usable=usable,bays=NB,row=ROW,doubles=ND,aisles=NA,depth=SUM,cells=cells,allow=allow,track=track,tracks=NTR,mid=MID),tote=[LN,W0,H0])
    if ROW>SL or SUM>SW:raise Problem('The racks do not fit in the space.')
    # ---------- company sheet
    step_('Preparing the company sheet')
    N=rd(read('base.dxf'));FB=N.blocks['AIRROB FL Frame'];MT={k:next(e for e in FB.query('MTEXT') if t in e.text) for k,t in dict(ID='{ID}',PROJECT='{PROJECT}',DATE='{DATE}',DESIGNED='{DESIGNED}',CHECKED='{CHECKED}',CONTACT='{CONTACT}',REF='{REF}',TRACK='{TRACK}',NOTES='Number of AIRROB').items()}
    T=MT['NOTES'];n=lambda x:format(int(x),',')
    A,B_='\\P\\pxi-4,l5,t4,35;','\\P\\pxi0,l0,t4,35;'
    gr=lambda k:'%d group%s'%(k,'' if k==1 else 's')
    left=[A+'1.\tSingle layer display of rack: %d*%d*%dmm L*W*H, %d levels, total %d totes, %s;'%(BW+180,D,HT,LV,4*LV,gr(2*NB))]
    if ND:left.append(B_+'\tDouble layer display of rack: %d*%d*%dmm L*W*H, %d levels, total %d totes, %s;'%(BW+180,2*D,HT,LV,8*LV,gr(ND*NB)))
    left+=[B_+'\tTotal cells and allowable number of totes can be used for AIRROB workplace: %s cells & %s totes'%(n(cells),n(allow)),
     A+'2.\tMeasurement of totes: %d*%d*%dmm L*W*H;'%(LN,W0,H0),A+'3.\tClearance of opening height: %dmm, height %dmm (including beam);'%(P-50,P),
     A+'4.\tClearance of horizontal length of each group of shelf beam: %dmm, 50*30P type tube;'%BW,
     A+'5.\tFloor to bottom of first beam: %dmm, upright hole step %dmm;'%(L1,step),
     A+'6.\tAIRROB track levels: %s, space above top beam %dmm;'%(', '.join(map(str,[1]+([MID] if NTR==3 else [])))+' & %d'%TOP,GAP)]
    while len(left)<8:left.append(B_)
    i=T.text.index('{\\H0.90447x;}');k=T.text.index(A+'1.\tNumber of AIRROB')
    right=['Number of %s: %d units'%('AIRROB PRO' if j.get('pro') else 'AIRROB',ROB*NA)]+['Number of %s: %d unit%s'%(a,j[b],'' if j[b]==1 else 's') for a,b in(('Floorbot','floorbots'),('Charging Station','chargers'))]+['AIRROB Efficiency: %d totes / hour'%v['efficiency'],'Number of Workstation: %d unit%s'%(j['workstations'],'' if j['workstations']==1 else 's')]
    T.text='{\\fArial|b1|i0|c0|p34;%s}'%('AIRROB PRO' if j.get('pro') else 'AIRROB')+''.join(left)+T.text[i:k]+''.join(A+'%d.\t'%(q+1)+s for q,s in enumerate(right))
    def sub(h,s):s=clean(s) or ' ';e=MT[h];a=e.text.index('p34;')+4;e.text=e.text[:a]+s+'}'
    sub('ID',j['id']);sub('PROJECT',j['project']);sub('DATE',j['date']);sub('DESIGNED',j.get('designer') or ' ');sub('CHECKED',j.get('checker') or ' ');sub('CONTACT',j.get('contact') or ' ');sub('REF',j.get('ref','A'))
    MT['TRACK'].text='Track: %smm'%n(track)
    ms=N.modelspace();f1=next(e for e in ms.query('INSERT') if e.dxf.name=='AIRROB FL Frame');DET=[e for e in ms if e is not f1]
    if g['toteType']!='Big':                                                     # the pictures show the Big tote
        for e in DET:ms.delete_entity(e)
        for z in N.dimstyles:z.reactors=None                                     # they pointed at the deleted pictures
        DET=[]
    f2,f3=F.copy_frame(N,f1),F.copy_frame(N,f1)
    step_('Building the racks and AIRROB')
    with contextlib.redirect_stdout(io.StringIO()):runpy.run_path(LIB,init_globals=dict(DOC=N,PARTS=rd(read('parts.dxf')),CFG=dict(P=P,L1=L1,W0=W0,G0=G0,H0=H0,LN=LN,GAP=GAP,LEV=LV,TOPL=TOP,MIDL=MID,NTR=NTR,BAYS=NB,ROB=ROB,S=step)))
    AR=Arrays(N)
    for nm,rw in(('FL_BAY_TOP_SINGLE',1),('FL_BAY_TOP_DOUBLE',2)):              # one bay, the array repeats it
        b=N.blocks.new(nm);q=lambda x0,y0,x1,y1:b.add_lwpolyline([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],close=True,dxfattribs={'color':7})
        q(0,0,90,rw*D);q(90,0,90+BW,rw*D);q(90+BW,0,180+BW,rw*D)
        for r_ in range(rw):
            for t in range(4):
                x0,y0=90+G0+(W0+G0)*t,10+D*r_;q(x0,y0,x0+W0,y0+LN);b.add_line((x0,y0),(x0+W0,y0+LN),dxfattribs={'color':7});b.add_line((x0,y0+LN),(x0+W0,y0),dxfattribs={'color':7})
    F.put(N,'FL_RACK_FRONT',-1e6,0).destroy()                                     # makes the RACKING layer
    AREA=(.05,.37,.95,.95);CY=F.CYAN
    def dims(W):
        h,s=round(W*.0115,-1),round(W*.0058,-1);return h,s,lambda a,b,c,an=0,big=0,**k:F.dim(N,a,b,c,an,dimtxt=h if big else s,dimasz=(h if big else s)*.6,**k)
    rect=lambda x0,y0,x1,y1,c=7,**k:ms.add_lwpolyline([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],close=True,dxfattribs={'color':c,'layer':'0',**k})
    note=lambda s,x,y,h,al=5,c=7:F.text(N,s,x,y,h,al,0,c)
    step_('Drawing the sheets')
    # ---------- sheet 1: top view. 0,0 = bottom left corner of the space
    wall=min(j.get('rackToWall',450),SW-SUM);X=round((SL-ROW)/2);Y=SW-wall
    f=SL*.02+350
    w=F.fit_frame(N,f1,(-5.2*f,-3*f,SL+4.6*f,SW+6*f),AREA);h,s,d=dims(w[2]-w[0])
    rect(0,0,SL,SW)
    y=Y-D;ys=[(Y,'A001')];AR.add('FL_BAY_TOP_SINGLE',(X,y),NB,BP);faces=[y];rows=[(Y-D,Y)]
    for q in range(ND):y-=AW+2*D;AR.add('FL_BAY_TOP_DOUBLE',(X,y),NB,BP);faces.append(y);rows.append((y,y+2*D))
    y-=AW+D;AR.add('FL_BAY_TOP_SINGLE',(X,y),NB,BP);rows.append((y,y+D));bot=y
    for y in faces:F.put(N,'FL_AIRROB_TOP',X,y,'AIRROB')
    d((0,SW),(SL,SW),(0,SW+3.6*h),0,1);d((X,Y),(X+ROW,Y),(X,SW+1.5*h),0,1);d((X+90,bot),(X+90+BW,bot),(X,bot-1.6*s))
    d((0,0),(0,SW),(-5.6*h,0),90,1);d((X,bot),(X,Y),(-1.9*h,0),90,1)
    x=X+ROW;c=SL+2.6*s
    for q,(a,b) in enumerate(rows):
        d((x,a),(x,b),(c,a),90)
        if q+1<len(rows):d((x,rows[q+1][1]),(x,a),(c,a),90)
    if SW-Y:d((x,Y),(SL,SW),(c,Y),90)
    if bot>300:d((x,bot),(SL,0),(SL+7*s,0),90);note('FLOORBOT & WORKSTATION AREA',SL/2,bot/2,h*.8,5)
    note('TOP VIEW',SL/2,SW+6*h,h*1.2);F.add_page(N,'Layout1',w)
    # ---------- sheet 2: front view of one bay and side view of all rows. 0 = floor
    Z=-SW-40000;SX=BW+90+round(HT*.55);xs=[SX+D];x=SX+D
    for q in range(ND):x+=AW+2*D;xs.append(x)
    xe=x+AW+D;f=HT*.0165
    w=F.fit_frame(N,f2,(-HT*.45,Z-7*f,xe+HT*.62,Z+HT+9*f),AREA);h,s,d=dims(w[2]-w[0])
    ms.add_line((-1300,Z),(xe+600,Z),dxfattribs={'color':7,'layer':'0'})
    F.put(N,'FL_RACK_FRONT',0,Z+L1);F.put(N,'FL_AIRROB_FRONT',0,Z+L1,'AIRROB')
    F.put(N,'FL_RACK_SIDE_SINGLE',xs[0],Z+L1)
    for x in xs[1:]:F.put(N,'FL_RACK_SIDE_DOUBLE',x,Z+L1)
    F.put(N,'FL_RACK_SIDE_SINGLE',xe,Z+L1)
    for x in xs:F.put(N,'FL_AIRROB_SIDE',x,Z+L1,'AIRROB')
    c=-90-600-s*1.2;d((-90,Z),(-90,Z+L1),(c,Z),90)
    for q in range(LV-1):d((-90,Z+L1+q*P),(-90,Z+L1+q*P+P),(c,Z),90)
    d((-90,Z+HT-GAP),(-90,Z+HT),(c-4*s,Z),90);d((-90,Z),(-90,Z+HT),(c-4*s-2.6*h,Z),90,1)
    d((0,Z),(BW,Z),(0,Z-1.6*h),0,1);d((-90,Z),(BW+90,Z),(0,Z-3.4*h),0,1)
    e=[SX]
    for x in xs:e+=[x,x+AW]
    e+=[xe]
    for a,b in zip(e,e[1:]):d((a,Z),(b,Z),(a,Z-1.8*s))
    d((SX,Z),(xe,Z),(SX,Z-1.8*s-2*h),0,1);d((SX,Z),(SX,Z+HT),(SX-2.2*h,Z),90,1)
    note('FRONT VIEW',BW/2,Z+HT+2.2*h,h*1.2);note('SIDE VIEW',(SX+xe)/2,Z+HT+2.2*h,h*1.2)
    # tote and floorbot pictures
    if DET:
        b=bbox.extents(DET,fast=True);dx,dy=xe+HT*.14-b.extmin.x,Z+HT*.2-b.extmin.y
        for x in DET:
            x.translate(dx,dy,0)
            if x.dxftype()=='MTEXT' and 'Measurement' in x.text:x.text='Measurement of totes:\\P%dx%dx%dmm'%(LN,W0,H0);x.dxf.style='Standard';x.translate(0,1.9*x.dxf.char_height,0)
    F.add_page(N,'Layout2',w)
    # ---------- sheet 3: whole row under the usable height
    Z=2*Z;f=max(SL,HT*1.4)*.02+100
    w=F.fit_frame(N,f3,(-6*f,Z-5*f,SL+6*f,Z+usable+7*f),AREA);h,s,d=dims(w[2]-w[0])
    ms.add_lwpolyline([(0,Z),(SL,Z),(SL,Z+usable),(0,Z+usable)],close=True,dxfattribs={'color':7,'layer':'0'})
    AR.add('FL_RACK_FRONT_ROW',(X+90,Z+L1),NB,BP)
    for q in range(LV):note('%dF'%(q+1),X-max(1.3*s,min(X/2,2*s)),Z+L1+q*P+50+H0/2,min(s,H0*.5)*.7,5,CY)
    d((0,Z+usable),(SL,Z+usable),(0,Z+usable+3.6*h),0,1);d((X,Z+HT),(X+ROW,Z+HT),(X,Z+usable+1.5*h),0,1)
    for q in range(NB):d((X+90+q*BP,Z),(X+90+q*BP+BW,Z),(X,Z-1.8*s))
    yy=Z-1.8*s-1.6*h;d((0,Z),(X,Z),(0,yy),loc=(-2.2*s,yy));d((X+ROW,Z),(SL,Z),(0,yy),loc=(SL+2.2*s,yy))
    d((X,Z),(X,Z+HT),(-2.6*h,Z),90,1);d((SL,Z),(SL,Z+usable),(SL+1.8*h,Z),90,1)
    note('FRONT ELEVATION - USABLE HEIGHT %d'%usable,SL/2,Z+usable+6*h,h*1.2);F.add_page(N,'Layout3',w)
    # ---------- save. Like flcad.finish, but the dynamic block data must stay
    N.layouts.delete('_keep')
    for e in list(N.entitydb.values()):
        if e.has_extension_dict and e.dxftype()!='LAYOUT' and e is not ms.block_record:
            try:
                if 'ACAD_ENHANCEDBLOCK' in e.get_extension_dict().dictionary:continue
                e.discard_extension_dict()
            except(ValueError,AttributeError):e.extension_dict=None
    for nm in('FL_RACK_TOP_SINGLE','FL_RACK_TOP_DOUBLE'):N.blocks.delete_block(nm,safe=False)      # replaced by the arrays
    N.entitydb.purge();N.objects.purge()
    N.audit();AR.commit();a=N.audit()
    if a.errors:raise RuntimeError('drawing check failed: '+a.errors[0].message)
    step_('Saving the DXF')
    o=io.StringIO();N.write(o);o=io.StringIO();N.write(o)          # twice: arrow blocks are created during the first write
    return o.getvalue(),SUMMARY

