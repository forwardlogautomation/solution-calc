"""Forwardlog CAD helpers. Each function encodes a problem already met once - see references/lessons.md."""
import json,logging,re,ezdxf
from ezdxf import xref,bbox,colors
logging.getLogger('ezdxf').setLevel(logging.ERROR)
RED,CYAN,BLACK,GREY=1,4,7,8
OURS=('FORWARD','COPY OF FORWARD','FLA','COPY OF FLA')

def load(name):
    """name.dxf + name.json made by convert.mjs"""
    return ezdxf.readfile(name+'.dxf'),json.load(open(name+'.json'))

def pages(doc,all_tabs=False):
    """Printed pages in tab order, with the model-space window each one prints.
    Tabs with no PDF printer (AutoCAD's untouched default tabs) are not pages and are skipped unless all_tabs."""
    out=[]
    for n in doc.layouts.names_in_taborder():
        l=doc.layouts.get(n)
        if n=='Model' or not(all_tabs or 'PDF' in (l.dxf.get('plot_configuration_file') or '').upper()):continue
        v=[v for v in l.query('VIEWPORT') if v.dxf.get('id',0)!=1]
        if not v:continue
        v=max(v,key=lambda v:v.dxf.width*v.dxf.height);k=v.dxf.view_height/v.dxf.height
        t,c=v.dxf.get('view_target_point',(0,0,0)),v.dxf.view_center_point
        X=lambda x:(x-v.dxf.center[0])*k+t[0]+c[0];Y=lambda y:(y-v.dxf.center[1])*k+t[1]+c[1]
        w=[l.dxf.get('plot_window_'+q) for q in('x1','y1','x2','y2')]
        if l.dxf.get('plot_type')!=4 or None in w or w[0]==w[2]:
            w=[v.dxf.center[0]-v.dxf.width/2,v.dxf.center[1]-v.dxf.height/2,v.dxf.center[0]+v.dxf.width/2,v.dxf.center[1]+v.dxf.height/2]
        out.append(dict(name=n,ctb=l.dxf.get('current_style_sheet'),window=(X(w[0]),Y(w[1]),X(w[2]),Y(w[3]))))
    return out

def tree(doc,names):
    """all block names used by the given blocks, nested ones included"""
    seen=set();st=list(names)
    while st:
        n=st.pop()
        if n in seen or n not in doc.blocks:continue
        seen.add(n);st+=[e.dxf.name for e in doc.blocks.get(n) if e.dxftype()=='INSERT']
    return seen

def region(doc,x0,y0,x1,y1,types=None):
    """handles of model-space entities fully inside a rectangle"""
    c=bbox.Cache();out=[]
    for e in doc.modelspace():
        if types and e.dxftype() not in types:continue
        try:b=bbox.extents([e],fast=True,cache=c)
        except Exception:continue
        if b.has_data and b.extmin.x>=x0 and b.extmin.y>=y0 and b.extmax.x<=x1 and b.extmax.y<=y1:out.append(e.dxf.handle)
    return out

def replace_text(doc,handle,old,new):
    e=doc.entitydb[handle];assert old in e.text,(handle,old,e.text[:200]);e.text=e.text.replace(old,new)

def frame_window(doc,insert_handle):
    """Print window for one framed sheet: the frame block's outermost closed rectangle.
    In the company frame blocks this rectangle is exactly the window the user picks when plotting."""
    best=None
    def walk(e):
        nonlocal best
        for x in e.virtual_entities():
            if x.dxftype()=='INSERT':walk(x)
            elif x.dxftype()=='LWPOLYLINE' and x.closed:
                b=bbox.extents([x],fast=True)
                if b.has_data and (best is None or b.size.x*b.size.y>best.size.x*best.size.y):best=b
    walk(doc.entitydb[insert_handle]);assert best,'no closed rectangle in this frame block'
    return best.extmin.x,best.extmin.y,best.extmax.x,best.extmax.y

def add_page(N,name,window,after=None):
    """New printed tab set up the way the user does it: A3 landscape, AutoCAD PDF (High Quality Print), acad.ctb,
    plot type Window, Fit, centred. `window` is in model units; it is widened to A3 shape so nothing is cut."""
    x0,y0,x1,y1=window;w,h=x1-x0,y1-y0;cx,cy=(x0+x1)/2,(y0+y1)/2;h=max(h,w*297/420)
    l=N.layouts.new(name)
    if not N.layers.has_entry('Defpoints'):N.layers.add('Defpoints',color=7)
    N.layers.get('Defpoints').dxf.plot=0                       # viewport border never prints
    v=l.add_viewport(center=(210,148.5),size=(420,297),view_center_point=(cx,cy),view_height=h,status=2);v.dxf.layer='Defpoints'
    for k,q in dict(plot_configuration_file='AutoCAD PDF (High Quality Print).pc3',paper_size='ISO_full_bleed_A3_(420.00_x_297.00_MM)',
        current_style_sheet='acad.ctb',paper_width=420,paper_height=297,left_margin=0,bottom_margin=0,right_margin=0,top_margin=0,
        plot_window_x1=0,plot_window_y1=0,plot_window_x2=420,plot_window_y2=297,plot_type=4,plot_layout_flags=564,plot_paper_units=1,
        plot_rotation=0,standard_scale_type=0,scale_numerator=1,scale_denominator=1,plot_origin_x_offset=0,plot_origin_y_offset=0,
        limmin=(0,0),limmax=(420,297)).items():l.dxf.set(k,q)
    names=[n for n in N.layouts.names_in_taborder() if n not in('Model',name)]
    names.insert(names.index(after)+1 if after else len(names),name)
    for i,n in enumerate(names):N.layouts.get(n).dxf.taborder=i+1
    return l

# ------------------------------------------------ new drawing from the company one
def _styles(N,js):
    T=js['tables']
    for s in T['STYLE']['entries']:
        if s['name'] and N.styles.has_entry(s['name']):
            z=N.styles.get(s['name']);z.dxf.font=s.get('font') or '';z.dxf.bigfont=s.get('bigFont') or ''
            z.dxf.width=s.get('widthFactor') or 1;z.dxf.height=s.get('fixedTextHeight') or 0
    H0={'FORWARD':dict(dimtxt=200,dimasz=200,dimexo=.0625,dimexe=.18,dimgap=.09,dimtih=1,dimtoh=1,dimtad=0,dimtofl=0,dimzin=0),
        'FLA':dict(dimtxt=200,dimasz=140,dimexo=.625,dimexe=1.25,dimgap=.625,dimtih=0,dimtoh=0,dimtad=1,dimtofl=1,dimzin=8)}
    for n,v in H0.items():                                       # unused styles are not copied, so make sure both exist
        if not N.dimstyles.has_entry(n):N.dimstyles.new(n,dxfattribs=dict(v,dimclrd=RED,dimclre=RED,dimclrt=CYAN,dimdec=0,dimatfit=3,dimlunit=2,dimtxsty='Standard'))
    keep='dimdec dimtxt dimasz dimgap dimtih dimtoh dimtad dimtofl dimzin dimexo dimexe dimdli dimtdec dimlunit dimatfit dimscale dimlfac'.split()
    H={s['handle'].upper():s['name'] for s in T['STYLE']['entries']}
    for q in T['DIMSTYLE']['entries']:
        if not N.dimstyles.has_entry(q['name']):continue
        z=N.dimstyles.get(q['name'])
        for k,v in q.items():
            k=k.lower()
            if k in('dimclrd','dimclre','dimclrt'):z.dxf.set(k,v['rgb']&255 if v['method']==195 else 256 if v['method']==192 else 0)
            elif k in keep:z.dxf.set(k,v)
        z.dxf.dimtxsty=H.get('%X'%q['DIMTXSTY'] if isinstance(q.get('DIMTXSTY'),int) else '','Standard') or 'Standard'

def start(J,js,remove=()):
    """Clean new R2018 drawing holding everything of the company drawing J except the handles in `remove`."""
    N=ezdxf.new('R2018',setup=False);N.layouts.rename('Layout1','_tmp')
    rm=set(remove);miss=[h for h in rm if h not in J.entitydb];assert not miss,('unknown handles',miss)
    L=xref.Loader(J,N,conflict_policy=xref.ConflictPolicy.KEEP)
    L.load_modelspace(filter_fn=lambda e:e.dxf.handle not in rm)
    names=[n for n in J.layouts.names_in_taborder() if n!='Model']
    for n in names:L.load_paperspace_layout(J.layouts.get(n))
    L.execute()
    if names:N.layouts.delete('_tmp')
    for i,n in enumerate(names):N.layouts.get(n).dxf.taborder=i+1
    _styles(N,js)
    for k in('$INSUNITS','$MEASUREMENT','$LTSCALE','$CELTSCALE','$PSLTSCALE','$TEXTSTYLE','$DIMSTYLE','$TEXTSIZE'):
        if J.header.get(k) is not None:N.header[k]=J.header.get(k)
    if J.header.get('$DIMSTYLE') and not N.dimstyles.has_entry(J.header['$DIMSTYLE']):N.header['$DIMSTYLE']='Standard'
    return N

def copy_parts(J,N,name,entities):
    """put some entities of the company drawing (e.g. from inside a removed block) into a new block"""
    from ezdxf.addons import importer
    b=N.blocks.new(name);i=importer.Importer(J,N);i.import_entities(entities,b);i.finalize();return b

# ------------------------------------------------ supplier side
def clean_supplier(S,grey_blocks=()):
    """No supplier layers, no white true colour (invisible on paper), no REGION/OLE; pattern hatches and `grey_blocks` grey.
    Solid fills keep their colour: they mean something (red charging zone, yellow entry zone)."""
    LY={l.dxf.name.lower():l for l in S.layers};n=0
    for b in S.blocks:
        for e in list(b):
            if e.dxftype() in('REGION','OLE2FRAME','3DSOLID','BODY'):b.delete_entity(e);n+=1;continue
            if e.dxftype()=='SPLINE':                                 # damaged curves break bounding boxes and may break AutoCAD
                try:bbox.extents([e],fast=True)
                except Exception:b.delete_entity(e);n+=1;continue
            l=LY.get(e.dxf.layer.lower())
            if l is not None:
                if e.dxf.get('color',256)==256:e.dxf.color=abs(l.dxf.color)
                if e.dxf.get('linetype','BYLAYER').upper()=='BYLAYER':e.dxf.linetype=l.dxf.linetype
            e.dxf.lineweight=-1;e.dxf.layer='0'
            t=e.dxf.get('true_color')
            if t is not None and min(colors.int2rgb(t))>=250:e.dxf.discard('true_color');e.dxf.color=BLACK
            if e.dxftype()=='HATCH' and not e.dxf.solid_fill:e.dxf.color=GREY
            for a in getattr(e,'attribs',None) or []:a.dxf.layer='0'
    for g in tree(S,grey_blocks):
        for e in S.blocks.get(g):
            if e.dxftype()!='INSERT':e.dxf.color=GREY;e.dxf.discard('true_color')
    return n

def bring(S,N,parts):
    """parts = {new block name:(supplier handles,(base x,base y))}; base = the point that lands on the insert point"""
    L=xref.Loader(S,N,conflict_policy=xref.ConflictPolicy.NUM_PREFIX)
    for n,(hs,base) in parts.items():
        hs=set(hs);miss=[h for h in hs if h not in S.entitydb];assert hs and not miss,(n,'unknown handles',miss)
        b=N.blocks.new(n,base_point=(*base,0))
        L.load_modelspace(target_layout=b,filter_fn=lambda e,hs=hs:e.dxf.handle in hs)
    L.execute()
    for n in tree(N,parts):                                           # supplier text in company font
        for e in N.blocks.get(n):
            if e.dxftype() in('TEXT','MTEXT'):
                e.dxf.style='Standard'
                if e.dxftype()=='MTEXT':e.text=re.sub(r'\\[fF][^;]*;','',e.text)

def black(N,names,small=400):
    """structure prints black; red connector parts smaller than `small` mm stay red; grey and BYBLOCK stay"""
    B=tree(N,names);o=tree(N,[e.dxf.name for e in N.modelspace().query('INSERT') if e.dxf.name not in names])
    assert not B&o,('blocks shared with other equipment',B&o)
    for n in B:
        for e in N.blocks.get(n):
            c=e.dxf.get('color',256);t=e.dxf.get('true_color')
            if t is None and c in(0,GREY):continue
            if (t is None and c==RED) or t==0xff0000:
                x=bbox.extents([e],fast=True)
                if x.has_data and max(x.size.x,x.size.y)<small:continue
            e.dxf.discard('true_color');e.dxf.color=BLACK

def put(N,name,x,y,layer='RACKING'):
    if not N.layers.has_entry(layer):N.layers.add(layer,color=7)
    return N.modelspace().add_blockref(name,(x,y),dxfattribs={'layer':layer})

# ------------------------------------------------ dimensions and text
def dim(N,p1,p2,base,angle=0,style='FORWARD',loc=None,text='<>',**ov):
    """dimdec=1 only for machining details. text may add to the measured value ('<>%%p0.5'), never replace it."""
    assert '<>' in text
    ov={'dimdec':0,**ov};ov={**ov,'dimrnd':10.0**-ov['dimdec'] if ov['dimdec'] else 0,'dimzin':8 if ov['dimdec'] else 0,'dimclrd':RED,'dimclre':RED,'dimclrt':CYAN,'dimdsep':46,'dimlunit':2}
    d=N.modelspace().add_linear_dim(base=base,p1=p1,p2=p2,angle=angle,dimstyle=style,override=ov,location=loc,text=text,dxfattribs={'layer':'S-DIM'})
    d.render();return d

def redo_dim(J,N,handle,p1,p2,keep_text_pos=False,base=None):
    """Re-create company dimension `handle` between new points. Pass its handle to start(remove=...) too.
    keep_text_pos: for narrow gaps where the number sits outside the lines."""
    e=J.entitydb[handle];o=e.override().dimstyle_attribs
    ov={k:v for k,v in o.items() if k in('dimtxt','dimasz','dimgap','dimtad','dimtih','dimtoh','dimtix','dimtofl')}
    st=e.dxf.dimstyle if e.dxf.dimstyle.upper().startswith(OURS) else 'FORWARD'
    return dim(N,p1,p2,base or e.dxf.defpoint.vec2,e.dxf.get('angle',0),st,tuple(e.dxf.text_midpoint.vec2) if keep_text_pos else None,**ov)

def text(N,s,x,y,h,align=5,width=0,color=CYAN):
    return N.modelspace().add_mtext(s,dxfattribs=dict(insert=(x,y),char_height=h,style='Standard',attachment_point=align,width=width,color=color,layer='S-DIM'))

# ------------------------------------------------ first version of a project: supplier views on an empty company sheet
def empty_sheet(J,js,frame):
    """New drawing with only the company frame (handle `frame` of a finished drawing of the same product) and no tabs."""
    N=start(J,js,remove=[e.dxf.handle for e in J.modelspace() if e.dxf.handle!=frame])
    N.layouts.new('_keep')
    for n in list(N.layouts.names_in_taborder()):
        if n not in('Model','_keep'):N.layouts.delete(n)
    return N,N.modelspace().query('INSERT')[0]

def copy_frame(N,frame):
    """another sheet with the same frame block; then call fit_frame on it"""
    return N.modelspace().add_blockref(frame.dxf.name,frame.dxf.insert,dxfattribs={k:frame.dxf.get(k) for k in('xscale','yscale','zscale','layer') if frame.dxf.hasattr(k)})

def fit_frame(N,frame,content,area=(.05,.30,.95,.95),scale=None):
    """Scale and move the frame round `content` (x0,y0,x1,y1), as the user does: geometry stays 1:1, the frame changes size.
    `area` = free drawing area as fractions of the frame's outer rectangle. Returns the print window for add_page."""
    x0,y0,x1,y1=frame_window(N,frame.dxf.handle);w,h=x1-x0,y1-y0;i=frame.dxf.insert
    k=scale or max((content[2]-content[0])/(w*(area[2]-area[0])),(content[3]-content[1])/(h*(area[3]-area[1])))
    ox=(content[0]+content[2])/2-k*w*(area[0]+area[2])/2;oy=(content[1]+content[3])/2-k*h*(area[1]+area[3])/2
    frame.dxf.insert=(ox+(i.x-x0)*k,oy+(i.y-y0)*k)
    for q in('xscale','yscale','zscale'):frame.dxf.set(q,frame.dxf.get(q,1)*k)
    return ox,oy,ox+w*k,oy+h*k

def restyle_dims(S,N,handles,height,dx=0,dy=0,style='FORWARD'):
    """Re-create supplier linear/aligned dimensions in company style. Prints what a person must look at."""
    import math
    n=0
    for h in handles:
        e=S.entitydb[h];t=e.dxf.get('dimtype',0)&7
        if t not in(0,1):print('NOT CONVERTED (not linear)',h);continue
        p,q=e.dxf.defpoint2,e.dxf.defpoint3;b=e.dxf.defpoint
        ang=e.dxf.get('angle',0) if t==0 else math.degrees(math.atan2(q.y-p.y,q.x-p.x))
        ang=(ang+89.99)%180-89.99                                  # 180/270 would print upside down with arrows outside
        a=math.radians(ang)
        if (q.x-p.x)*math.cos(a)+(q.y-p.y)*math.sin(a)<0:p,q=q,p              # picked right to left
        m=abs((q.x-p.x)*math.cos(a)+(q.y-p.y)*math.sin(a))
        x=e.dxf.get('text','');shown=x if x not in('','<>') else None
        try:lf=e.override().get('dimlfac',1) or 1
        except Exception:lf=1
        if shown or abs(lf-1)>1e-6:print('CHECK',h,'supplier shows',shown or round(m*lf,1),'geometry is',round(m,1))
        if abs(m-round(m))>.05:print('ROUNDED',h,round(m,2))
        nx,ny=-math.sin(a),math.cos(a);o=[(b.x-v.x)*nx+(b.y-v.y)*ny for v in(p,q)];g=min(o,key=abs);gap=2.2*height
        if 0<abs(g)<gap:k=(gap-abs(g))*(1 if g>0 else -1);b=type(b)(b.x+nx*k,b.y+ny*k)    # room for the bigger company text
        dim(N,(p.x+dx,p.y+dy),(q.x+dx,q.y+dy),(b.x+dx,b.y+dy),ang,style,dimtxt=height,dimasz=height*.6);n+=1
    return n

def finish(N,path):
    ms=N.modelspace()
    if '_keep' in N.layouts.names() and len(N.layouts.names())>2:N.layouts.delete('_keep')
    for e in list(N.entitydb.values()):
        if e.has_extension_dict and e.dxftype()!='LAYOUT' and e is not ms.block_record:
            try:e.discard_extension_dict()
            except ValueError:                                  # half-copied dictionary (AIRROB PRO file)
                e.extension_dict=None
    a=N.audit();print('audit: errors',len(a.errors),'fixes',len(a.fixes));N.saveas(path)
    N.saveas(path)   # twice: arrow blocks are created during the first save, after the next-handle counter was written
