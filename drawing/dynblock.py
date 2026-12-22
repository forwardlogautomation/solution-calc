"""Write AutoCAD dynamic blocks (linear grips with move / stretch, visibility list) into a DXF made with ezdxf.
Object layout copied from AutoCAD's own files: the user's template and the AutoCAD sample of LibreDWG."""
import uuid
from ezdxf.entities import factory,DXFClass
from ezdxf.lldxf.extendedtags import ExtendedTags
CL={'ACAD_EVALUATION_GRAPH':'AcDbEvalGraph','BLOCKVISIBILITYPARAMETER':'AcDbBlockVisibilityParameter','BLOCKVISIBILITYGRIP':'AcDbBlockVisibilityGrip',
 'BLOCKGRIPLOCATIONCOMPONENT':'AcDbBlockGripExpr','ACDB_DYNAMICBLOCKPURGEPREVENTER_VERSION':'AcDbDynamicBlockPurgePreventer','BLOCKLINEARPARAMETER':'AcDbBlockLinearParameter',
 'BLOCKLINEARGRIP':'AcDbBlockLinearGrip','BLOCKSTRETCHACTION':'AcDbBlockStretchAction','BLOCKMOVEACTION':'AcDbBlockMoveAction'}
class Dyn:
    def __init__(s,doc,block):
        s.d,s.b=doc,block;s.nodes=[];s.edges=[];s.n=0;s.lin={};s.used=set();s.vis=None
        s.h=lambda:doc.entitydb.next_handle();s.graph=s.h()
        for n in('AcDbBlockRepETag','AcDbDynamicBlockTrueName','AcDbDynamicBlockGUID'):
            if n not in doc.appids:doc.appids.new(n)
        for n,c in CL.items():
            if not any(x.dxf.name==n for x in doc.classes):doc.classes.register(DXFClass.new(dxfattribs={'name':n,'cpp_class_name':c,'app_name':'ObjectDBX Classes','flags':1153,'was_a_proxy':0,'is_an_entity':0},doc=doc))
    def _node(s,typ,tags,label=None):
        s.n+=1;h=s.h();e=[(0,typ),(5,h),(330,s.graph),(100,'AcDbEvalExpr'),(90,s.n),(98,33),(99,248)]
        if label:e+=[(100,'AcDbBlockElement'),(300,label),(98,33),(99,248),(1071,0)]
        s.nodes.append([s.n,h,e+tags]);return s.nodes[-1]
    def _edge(s,a,b,refs):s.edges.append((s.nodes.index(a),s.nodes.index(b),refs))
    def _comp(s,p,name):c=s._node('BLOCKGRIPLOCATIONCOMPONENT',[(100,'AcDbBlockGripExpr'),(91,p[0]),(300,name)]);s._edge(p,c,1);return c
    def linear(s,name,p1,p2,desc='',vmin=None,vmax=None,step=None,off=100):
        """One end grip. Distance p1-p2 is the default value."""
        i=s.n+1;g=i+1;fl=(vmin is not None)|(vmax is not None)*2|(step is not None)*4
        P=lambda c,p:[(1000+c,float(p[0])),(1010+c,float(p[1])),(1020+c,0.)]
        p=s._node('BLOCKLINEARPARAMETER',[(100,'AcDbBlockParameter'),(280,1),(281,0),(100,'AcDbBlock2PtParameter')]+P(10,p1)+P(11,p2)+
          [(170,4),(91,0),(91,g),(91,0),(91,0),(171,0),(172,0),(173,1),(94,g),(303,'DisplacementX'),(174,1),(95,g),(304,'DisplacementY'),(177,0),
           (100,'AcDbBlockLinearParameter'),(305,name),(306,desc),(140,float(off)),(307,''),(96,int(fl)),(141,float(vmin or 0)),(142,float(vmax or 0)),(143,float(step or 0)),(175,0)],name)
        gr=s._node('BLOCKLINEARGRIP',[(100,'AcDbBlockGrip'),(91,g+1),(92,g+2)]+P(10,p2)+[(280,1),(93,-1),(100,'AcDbBlockLinearGrip'),(140,float(p2[0]-p1[0])),(141,float(p2[1]-p1[1])),(142,0.)],'End Grip')
        s._comp(p,'UpdatedEndX');s._comp(p,'UpdatedEndY');s._edge(gr,p,2);s.lin[name]=(p,gr,p2);return name
    def _act(s,typ,name,ents,body,label,at):
        p,gr,_=s.lin[name];first=name not in s.used;s.used.add(name);deps=([gr[1]] if first else [])+[e.dxf.handle for e in ents]
        a=s._node(typ,[(100,'AcDbBlockAction'),(70,0),(71,len(deps))]+[(330,h) for h in deps]+[(1010,float(at[0])),(1020,float(at[1])),(1030,0.)]+body(p[0]),label)
        s._edge(p,a,2);return a
    def move(s,name,ents):
        q=s.lin[name][2]
        return s._act('BLOCKMOVEACTION',name,ents,lambda i:[(100,'AcDbBlockMoveAction'),(92,i),(301,'EndXDelta'),(93,i),(302,'EndYDelta'),(140,1.),(141,0.),(280,0)],'Move '+name,(q[0]-200,q[1]))
    def stretch_pts(s,name,pts,mult=1.):
        """pts: [(entity,vertex number,(x,y))] that all move by mult x the change. The frame is drawn tightly around them."""
        X=[p[0] for _,_,p in pts];Y=[p[1] for _,_,p in pts];L={}
        for e,k,_ in pts:L.setdefault(e.dxf.handle,[]).append(k)
        box=(min(X)-1,min(Y)-1,max(X)+1,max(Y)+1)
        body=lambda i:[(100,'AcDbBlockStretchAction'),(92,i),(301,'EndXDelta'),(93,i),(302,'EndYDelta'),(72,2),(1011,box[2]),(1021,box[3]),(1011,box[0]),(1021,box[1]),(73,len(L))]+[t for h,ix in L.items() for t in[(331,h),(74,len(ix))]+[(94,k) for k in sorted(ix)]]+[(75,0),(140,float(mult)),(141,0.),(280,0)]
        class H:  # only a handle is needed
            def __init__(q,h):q.dxf=type('d',(),{'handle':h})
        s._act('BLOCKSTRETCHACTION',name,[H(h) for h in L],body,'Stretch '+name,(box[2],box[3]))
        return box
    def stretch(s,name,ents,frame):
        x0,y0,x1,y1=frame;inn=lambda p:x0<=p[0]<=x1 and y0<=p[1]<=y1;L=[]
        for e in ents:
            t=e.dxftype()
            if t=='LINE':ix=[k for k,p in enumerate((e.dxf.start,e.dxf.end)) if inn(p)]
            elif t=='LWPOLYLINE':ix=[k for k,p in enumerate(e.get_points('xy')) if inn(p)]
            elif t=='INSERT':ix=[0] if inn(e.dxf.insert) else []
            elif t in('CIRCLE',):ix=[0] if inn(e.dxf.center) else []
            elif t=='ARC':ix=[k for k,p in enumerate((e.start_point,e.end_point)) if inn(p)];assert len(ix)!=1,'arc cut by frame'
            else:raise TypeError(t)
            if ix:L.append((e,ix))
        body=lambda i:[(100,'AcDbBlockStretchAction'),(92,i),(301,'EndXDelta'),(93,i),(302,'EndYDelta'),(72,2),(1011,float(x1)),(1021,float(y1)),(1011,float(x0)),(1021,float(y0)),(73,len(L))]+[t for e,ix in L for t in[(331,e.dxf.handle),(74,len(ix))]+[(94,k) for k in ix]]+[(75,0),(140,1.),(141,0.),(280,0)]
        s._act('BLOCKSTRETCHACTION',name,[e for e,_ in L],body,'Stretch '+name,(x1,y1));return len(L)
    def visibility(s,name,at,states,desc=''):
        """states: {name:(hidden entities, hidden linear parameters)}; first one is the default. Call last."""
        i=s.n+1;ents=list(s.b);allp=[n for n in s.nodes if n[2][0][1] in('BLOCKLINEARPARAMETER','BLOCKLINEARGRIP','BLOCKSTRETCHACTION','BLOCKMOVEACTION')];t=[]
        for st,(he,hp) in states.items():
            hid={e.dxf.handle for e in he};E=[e.dxf.handle for e in ents if e.dxf.handle not in hid]
            H={n[1] for q in hp for n in s.lin[q][:2]};N=[n[1] for n in allp if n[1] not in H]
            t+=[(303,st),(94,len(E))]+[(332,h) for h in E]+[(95,len(N))]+[(333,h) for h in N]
        P=[(1010,float(at[0])),(1020,float(at[1])),(1030,0.)]
        p=s._node('BLOCKVISIBILITYPARAMETER',[(100,'AcDbBlockParameter'),(280,1),(281,0),(100,'AcDbBlock1PtParameter')]+P+[(93,i+1),(170,0),(171,0),(100,'AcDbBlockVisibilityParameter'),(281,1),(301,name),(302,desc),(91,0),(93,len(ents))]+[(331,e.dxf.handle) for e in ents]+[(92,len(states))]+t,name)
        g=s._node('BLOCKVISIBILITYGRIP',[(100,'AcDbBlockGrip'),(91,i+2),(92,i+3)]+P+[(280,0),(93,-1),(100,'AcDbBlockVisibilityGrip')],'Grip')
        s._edge(g,p,1);s._comp(p,'UpdatedX');s._comp(p,'UpdatedY')
        for e in next(iter(states.values()))[0]:e.dxf.invisible=1
    def commit(s):
        d=s.d;r=s.b.block_record;xd=r.new_extension_dict().dictionary;xd.dxf.hard_owned=1;xd._value_code=360;r.dxf.units=4;xh=xd.dxf.handle
        def add(tags):
            e=factory.load(ExtendedTags.from_text(''.join('%3d\n%s\n'%(c,v) for c,v in tags)),d);d.entitydb.add(e);d.objects.add_object(e);return e
        react=[(102,'{ACAD_REACTORS'),(330,xh),(102,'}'),(330,xh)]
        g=[(0,'ACAD_EVALUATION_GRAPH'),(5,s.graph)]+react+[(100,'AcDbEvalGraph'),(96,s.n),(97,s.n)]
        I={k:[j for j,e in enumerate(s.edges) if e[1]==k] for k in range(len(s.nodes))};U={k:[j for j,e in enumerate(s.edges) if e[0]==k] for k in range(len(s.nodes))}
        for k,(i,h,_) in enumerate(s.nodes):
            g+=[(91,k),(93,32),(95,i),(360,h)]+[(92,v) for L in(I[k],U[k]) for v in((L[0],L[-1]) if L else(-1,-1))]
        nb=lambda L,j:(L[L.index(j)-1] if L.index(j) else -1,L[L.index(j)+1] if L.index(j)+1<len(L) else -1)
        for j,(a,b,n) in enumerate(s.edges):g+=[(92,j),(93,0),(94,n),(91,a),(91,b)]+[(92,v) for v in nb(I[b],j)+nb(U[a],j)+(-1,)]
        G=add(g)
        for _,_,t in s.nodes:add(t)
        q=add([(0,'ACDB_DYNAMICBLOCKPURGEPREVENTER_VERSION'),(5,s.h())]+react+[(100,'AcDbDynamicBlockPurgePreventer'),(70,1)])
        xd['ACAD_ENHANCEDBLOCK']=G;xd['AcDbDynamicBlockRoundTripPurgePreventer']=q
        for k,e in enumerate(s.b):e.set_xdata('AcDbBlockRepETag',[(1070,1),(1071,k),(1005,e.dxf.handle)])
        r.set_xdata('AcDbBlockRepETag',[(1070,1),(1071,len(s.b))]);r.set_xdata('AcDbDynamicBlockTrueName',[(1000,s.b.name)])
        r.set_xdata('AcDbDynamicBlockGUID',[(1000,'{%s}'%str(uuid.uuid4()).upper())])
