"""Real AutoCAD associative rectangular arrays in DXF. Layout copied object by object from the arrays in the company AIRROB template."""
from ezdxf.entities import factory,DXFClass
from ezdxf.lldxf.extendedtags import ExtendedTags
CL={'ACDBASSOCNETWORK':'AcDbAssocNetwork','ACDBASSOCACTION':'AcDbAssocAction','ACDBASSOCARRAYACTIONBODY':'AcDbAssocArrayActionBody','ACDBASSOCDEPENDENCY':'AcDbAssocDependency','ACDBASSOCVERTEXACTIONPARAM':'AcDbAssocVertexActionParam'}
BK='*ADSK_ASSOC_ENTITY_BACKUPS'
class Arrays:
    def __init__(s,doc):s.d=doc;s.todo=[];s.h=doc.entitydb.next_handle
    def add(s,block,at,cols,dx,rows=1,dy=1.,layer='RACKING'):
        """array of one block reference; returns the array object (INSERT)"""
        d=s.d;src=d.blocks.new_anonymous_block('U');src.add_blockref(block,(0,0),dxfattribs={'layer':layer})
        res=d.blocks.new_anonymous_block('U');res.block_record.dxf.explode=1;res.block_record.dxf.scale=1
        if not d.layers.has_entry(BK):
            l=d.layers.add(BK,color=7);l.dxf.flags=5;l.dxf.color=-7
        res.add_blockref(src.name,(0,0),dxfattribs={'layer':BK});it=[]
        for r in range(rows):
            for c in range(cols):it.append((c,r,res.add_blockref(src.name,(c*dx,r*dy),dxfattribs={'layer':'0','linetype':'ByBlock','lineweight':-2,'color':0,'transparency':0x01000000})))
        i=d.modelspace().add_blockref(res.name,at,dxfattribs={'layer':layer});s.todo.append((src,res,it,i,cols,dx,rows,dy));return i
    def _put(s,tags):
        e=factory.load(ExtendedTags.from_text(''.join('%3d\n%s\n'%t for t in tags)),s.d);s.d.entitydb.add(e);s.d.objects.add_object(e);return e
    def commit(s):
        """call once, after everything else (cleaning, audit)"""
        d=s.d;h=s.h;ms=d.modelspace().block_record
        for n,c in CL.items():
            if not any(x.dxf.name==n for x in d.classes):d.classes.register(DXFClass.new(dxfattribs={'name':n,'cpp_class_name':c,'app_name':'ObjectDBX Classes','flags':1025,'was_a_proxy':0,'is_an_entity':0},doc=d))
        root=d.rootdict.get_required_dict('ACAD_ASSOCNETWORK') if 'ACAD_ASSOCNETWORK' in d.rootdict else d.rootdict.add_new_dict('ACAD_ASSOCNETWORK')
        xd=(ms.get_extension_dict() if ms.has_extension_dict else ms.new_extension_dict()).dictionary
        md=xd.add_new_dict('ACAD_ASSOCNETWORK',hard_owned=True)
        G,M=h(),h();N=len(s.todo);acts=[h() for _ in s.todo]
        def net(me,dic,parent,ix,last,code,L):
            return s._put([(0,'ACDBASSOCNETWORK'),(5,me),(102,'{ACAD_REACTORS'),(330,dic),(102,'}'),(330,dic),(100,'AcDbAssocAction'),(90,2),(90,0),(330,parent),(360,0),(90,ix)]+[(90,0)]*6+[(100,'AcDbAssocNetwork'),(90,0),(90,last),(90,len(L))]+[(code,q) for q in L]+[(90,0)])
        root['ACAD_ASSOCNETWORK']=net(G,root.dxf.handle,'0',0,1,330,[M]);md['ACAD_ASSOCNETWORK']=net(M,md.dxf.handle,G,1,N,360,acts)
        for k,(A,(src,res,it,ins,cols,dx,rows,dy)) in enumerate(zip(acts,s.todo)):
            B=h();D=[h() for _ in range(3)];V=[h() for _ in range(3)];T=[]
            for n,u,c,v in(('AlignItems',0,90,0),('AxesAngle',2,40,1.570796326794897),('ItemSpacing',1,40,float(dx)),('Items',0,90,cols),('LevelSpacing',1,40,1.),('Levels',0,90,1),('RowElevation',1,40,0.),('RowSpacing',1,40,float(dy)),('Rows',0,90,rows)):
                T+=[(90,0),(1,n),(90,u),(90,1),(c,v),(330,0),(330,0)]
            s._put([(0,'ACDBASSOCACTION'),(5,A),(330,M),(100,'AcDbAssocAction'),(90,2),(90,0),(330,M),(360,B),(90,k+1),(90,3),(90,3)]+[(360,q) for q in D]+[(90,0),(90,3)]+[(360,q) for q in V]+[(90,0),(90,9)]+T)
            t=[(0,'ACDBASSOCARRAYACTIONBODY'),(5,B),(330,A),(100,'AcDbAssocActionBody'),(90,2),(100,'AcDbAssocArrayActionBody'),(90,1),(1,'AcDbAssocArrayRectangularParameters'),(90,0),(90,len(it)),(1,'AcDbAssocArrayItem')]
            for c,r,e in it:t+=[(100,'AcDbAssocArrayItem'),(90,0),(90,c),(90,r),(90,0),(90,8),(11,float(c*dx)),(21,float(r*dy)),(31,0.),(330,e.dxf.handle)]
            p=ins.dxf.insert;s._put(t+[(40,float(q)) for q in(1,0,0,p.x,0,1,0,p.y,0,0,1,0,0,0,0,1)])
            for j,(on,rd,wr,od) in enumerate(((res.block_record,0,1,0),(src.block_record,1,0,0),(ins,1,1,-2147483648))):
                s._put([(0,'ACDBASSOCDEPENDENCY'),(5,D[j]),(330,A),(100,'AcDbAssocDependency'),(90,2),(90,0),(290,rd),(290,wr),(290,1),(290,1),(90,od),(330,on.dxf.handle),(290,0),(330,0),(330,0),(360,0),(90,j+1)]);on.append_reactor_handle(D[j])
            for v,n,z in zip(V,('BaseNormal','Origin','basePoint'),(1.,0.,0.)):
                s._put([(0,'ACDBASSOCVERTEXACTIONPARAM'),(5,v),(330,A),(100,'AcDbAssocActionParam'),(90,1),(90,0),(1,n),(100,'AcDbAssocSingleDependencyActionParam'),(90,0),(330,0),(100,'AcDbAssocVertexActionParam'),(90,0),(10,0.),(20,0.),(30,z)])
