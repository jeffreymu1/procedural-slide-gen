from zipfile import ZipFile
from lxml import etree as ET
from functools import lru_cache
from io import BytesIO
import posixpath as path
from PIL import Image, ImageOps
import colorsys

def tag(e):return ET.QName(e).localname
def find(e,s):
    if e is not None:return e.find('/'.join('{*}'+t for t in s.split('/')))
def attr(e,k,d=''):
    return d if e is None else e.get(k,d)
def num(e,k,d=0):
    v=str(attr(e,k,d))
    return float(v[:-1])*1000 if v.endswith('%') else float(v)
def first(seq):
    return next((v for v in seq if v is not None),None)
def child(e,s):
    return None if e is None else e.find('.//{*}'+s)
def prop(seq,k,d):
    return next((x.get(k) for x in seq if x is not None and k in x.attrib),d)
def typ(e):
    return attr(child(e,'ph'),'type','obj')
def read_deck(pptx_path,assets_dir):
    with ZipFile(pptx_path) as z:
        assets={}
        @lru_cache(None)
        def xml(n):return ET.fromstring(z.read(n)) if n else None
        @lru_cache(None)
        def rel(n):
            base,name=path.split(n)
            key=path.join(base,'_rels',name+'.rels')
            return {a.get('Id'):(a.get('Type').split('/')[-1],path.normpath(path.join(base,a.get('Target'))).lstrip('/')) for a in xml(key) if a.get('TargetMode')!='External'} if key in z.NameToInfo else {}
        def link(n,s):
            return next((p for t,p in rel(n).values() if t==s),'')
        def target(n,e,key):
            return rel(n).get(attr(e,'{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'+key),('',''))[1]
        main='ppt/presentation.xml'
        pres=xml(main)
        size=find(pres,'sldSz')
        W,H=[num(size,k)/9525 for k in ['cx','cy']]
        pages=[]
        for number,ref in enumerate(find(pres,'sldIdLst'),1):
            sn=target(main,ref,'id')
            ln=link(sn,'slideLayout')
            mn=link(ln,'slideMaster')
            s,l,m=map(xml,(sn,ln,mn))
            theme=xml(link(mn,'theme'))
            pal={'dk1':'000000','lt1':'FFFFFF','dk2':'19384F','lt2':'EFEFEF','accent1':'4282AE'}
            for a in list(child(theme,'clrScheme')):
                if len(a):pal[tag(a)]=a[0].get('lastClr',a[0].get('val'))
            mapping=find(m,'clrMap')
            if mapping is not None:
                for k,v in mapping.attrib.items():pal[k]=pal.get(v,'000000')
            def color(e,default='',alpha=False):
                if e is None:return default
                for a in e:
                    k=tag(a)
                    if k=='noFill':return ''
                    if k in ('solidFill','gradFill','gsLst','gs','pattFill','fgClr'):return color(a,default,alpha)
                    if k not in ('sysClr','schemeClr','srgbClr','prstClr'):continue
                    v=a.get('lastClr',a.get('val'))
                    v=pal.get(v,v)
                    try:r,g,b=[int(v[i:i+2],16)/255 for i in (0,2,4)]
                    except Exception:return default
                    h,u,t=colorsys.rgb_to_hls(r,g,b)
                    opacity=1
                    for q in a:
                        f=num(q,'val')/100000
                        if tag(q) in ('shade','lumMod'):u*=f
                        if tag(q)=='lumOff':u+=f
                        if tag(q)=='tint':u=1-(1-u)*f
                        if tag(q)=='alpha':opacity=f
                    rgb=colorsys.hls_to_rgb(h,min(1,max(0,u)),t)
                    return '#'+''.join('%02X'%round(255*i) for i in rgb)+('%02X'%round(255*opacity) if alpha and opacity<1 else '')
                return default
            rows=[]
            def add(*args):rows.append(list(map(str,args)))
            def picture(n,fill,x,y,w,h,rot):
                blip=child(fill,'blip')
                fn=target(n,blip,'embed')
                if not fn or fn not in z.NameToInfo:return
                if fn not in assets:
                    data=z.read(fn)
                    try:
                        im=Image.open(BytesIO(data))
                        fmt=im.format
                        if fmt not in ('PNG','JPEG'):
                            buf=BytesIO()
                            im.convert('RGBA').save(buf,'PNG')
                            data=buf.getvalue()
                            fmt='PNG'
                        file='panel'+str(len(assets))+('.jpg' if fmt=='JPEG' else '.png')
                        (assets_dir/file).write_bytes(data)
                        assets[fn]=file
                    except Exception:assets[fn]=''
                if assets[fn]:
                    crop=find(fill,'srcRect')
                    add('pic',x,y,w,h,rot,assets[fn],*[num(crop,k)/100000 for k in 'ltrb'],num(find(blip,'alphaModFix'),'amt',100000)/100000)
            bg='#FFFFFF'
            for n in (sn,ln,mn):
                b=find(xml(n),'cSld/bg')
                if b is None:continue
                bg=color(find(b,'bgPr'),color(find(b,'bgRef'),bg))[:7]
                picture(n,find(b,'bgPr'),0,0,W,H,0)
                break
            def words(chain,x,y,w,h,angle,kind,sc=1,default=''):
                body=find(chain[0],'txBody')
                if body is None or child(body,'t') is None:return
                bp=[find(e,'txBody/bodyPr') for e in chain]
                anchor=prop(bp,'anchor','ctr' if kind=='cell' else 't')
                scale=num(find(bp[0],'normAutofit'),'fontScale',100000)/100000*sc
                a,b,c,d=[float(prop(bp,k+'Ins',v))/9525*sc for k,v in zip('ltrb',(91440,45720,91440,45720))]
                if w<=a+c:a=c=0
                if h<=b+d:b=d=0
                add('text',x+a,y+b,w-a-c,h-b-d,angle,anchor,kind)
                style='titleStyle' if kind in ('title','ctrTitle') else 'bodyStyle' if kind in ('body','obj') else 'otherStyle'
                for para in body.findall('{*}p'):
                    pp=find(para,'pPr')
                    lvl='lvl'+str(int(attr(pp,'lvl',0))+1)+'pPr'
                    opts=[pp]+[find(t,'txBody/lstStyle/'+lvl) for t in chain]+[find(m,'txStyles/'+style+'/'+lvl),find(pres,'defaultTextStyle/'+lvl)]
                    align=prop(opts,'algn','l')
                    bullet=first(bu for pp2 in opts if pp2 is not None for bu in pp2 if tag(bu) in ('buNone','buChar','buAutoNum'))
                    mark=attr(bullet,'char')
                    if mark and ord(mark[0])>60000:mark='•'
                    space=first(find(t,'spcBef/spcPts') for t in opts)
                    add('para',align,mark,float(prop(opts,'marL','0'))/9525*sc,num(space,'val')/75*sc)
                    for r in para:
                        if tag(r)=='br':add('break')
                        t=find(r,'t')
                        if t is None or not t.text:continue
                        rp=[find(r,'rPr')]+[find(q,'defRPr') for q in opts]
                        sz=float(prop(rp,'sz','1800'))/75*scale
                        face=prop([find(q,'latin') for q in rp],'typeface','Arial')
                        if face.startswith('+'):face=attr(child(child(theme,'majorFont' if face.startswith('+mj') else 'minorFont'),'latin'),'typeface','Arial')
                        col=first(color(q) or None for q in rp) or color(find(chain[0],'style/fontRef')) or default or '#'+pal.get('tx1','000000')
                        val=str(number) if r.get('type')=='slidenum' else t.text
                        add('run',val,sz,face,col,prop(rp,'b','0'),prop(rp,'i','0'))
                add('end')
            def chart(frame,x,y,w,h):
                cname=target(sn,child(frame,'chart'),'id')
                if not cname:return
                area=child(xml(cname),'plotArea')
                for c in area:
                    if not tag(c).endswith('Chart'):continue
                    add('chart',x,y,w,h,tag(c),attr(find(c,'barDir'),'val'),attr(find(c,'grouping'),'val'),''.join(t.text or '' for t in child(xml(cname),'title').iter('{*}t')) if child(xml(cname),'title') is not None else '')
                    for j,ser in enumerate(c.findall('{*}ser')):
                        def points(key):
                            part=find(ser,key)
                            return {int(p.get('idx')):find(p,'v').text or '' for p in part.iter('{*}pt') if find(p,'v') is not None} if part is not None else {}
                        cats=points('cat') or points('xVal')
                        vals=points('val') or points('yVal')
                        add('series',points('tx').get(0,''),color(find(ser,'spPr'),'#'+pal.get('accent'+str(1+j%6),'4477AA')))
                        for i,v in vals.items():add('observation',cats.get(i,str(i+1)),v)
                    add('end')
            def shapes(n,tree,ox=0,oy=0,sx=1,sy=1):
                if tree is None:return
                for e in tree:
                    k=tag(e)
                    if k not in ('sp','pic','graphicFrame','grpSp','cxnSp'):continue
                    ph=child(e,'ph')
                    kind=typ(e) if ph is not None else 'other'
                    if ph is not None and n!=sn and kind!='sldNum':continue
                    if ph is not None and n!=sn and (n==mn or any(typ(q)=='sldNum' for q in find(s,'cSld/spTree'))):continue
                    chain=[e]
                    if ph is not None:
                        layout=next((q for q in find(l,'cSld/spTree') if child(q,'ph') is not None and child(q,'ph').get('idx','0')==ph.get('idx','0')),None)
                        if layout is not None:chain.append(layout)
                        mk={'ctrTitle':'title','obj':'body','subTitle':'body'}.get(kind,kind)
                        chain.append(next((q for q in find(m,'cSld/spTree') if typ(q)==mk),None))
                    tr=first(child(q,'xfrm') for q in chain)
                    if tr is None:continue
                    off,ext=find(tr,'off'),find(tr,'ext')
                    x=ox+num(off,'x')*sx/9525
                    y=oy+num(off,'y')*sy/9525
                    w=max(.05,num(ext,'cx')*sx/9525)
                    h=max(.05,num(ext,'cy')*sy/9525)
                    rot=num(tr,'rot')/60000
                    if k=='grpSp':
                        ce,co=find(tr,'chExt'),find(tr,'chOff')
                        rx=w/(num(ce,'cx') or w*9525)
                        ry=h/(num(ce,'cy') or h*9525)
                        shapes(n,e,x-num(co,'x')*rx,y-num(co,'y')*ry,rx*9525,ry*9525)
                        continue
                    if k=='graphicFrame':
                        tbl=child(e,'tbl')
                        if tbl is None:chart(e,x,y,w,h);continue
                        widths=[num(a,'w')*sx/9525 for a in find(tbl,'tblGrid')]
                        for i,row in enumerate(tbl.findall('{*}tr')):
                            hh=num(row,'h')*sy/9525
                            xx=x
                            for j,tc in enumerate(row.findall('{*}tc')):
                                if j>=len(widths):break
                                ww=sum(widths[j:j+int(tc.get('gridSpan',1))])
                                if tc.get('hMerge')!='1':
                                    fill=color(find(tc,'tcPr'),'#'+pal['accent1'] if not i else '#F2F5F8' if i%2 else '#FFFFFF')
                                    add('rect',xx,y,ww,hh,0,fill,'#C4CCD2',.7)
                                    words([tc],xx,y,ww,hh,0,'cell',sy,'#FFFFFF' if not i else '#141414')
                                xx+=widths[j]
                            y+=hh
                        continue
                    sp=find(e,'spPr')
                    geom=attr(find(sp,'prstGeom'),'prst','rect')
                    fillref=find(e,'style/fillRef')
                    lineref=find(e,'style/lnRef')
                    fill=color(sp,color(fillref,'',True) if num(fillref,'idx') else '',True)
                    lnpr=find(sp,'ln')
                    stroke=color(lnpr,color(lineref) if num(lineref,'idx') else '')
                    weight=num(lnpr,'w',12700)/9525
                    if k=='cxnSp' or geom=='line':
                        add('line',x,y,w,h,rot,tr.get('flipH','0'),tr.get('flipV','0'),stroke or '#333333',weight)
                    elif fill or stroke:
                        add(geom,x,y,w,h,rot,fill,stroke,weight)
                    picture(n,e if k=='pic' else sp,x,y,w,h,rot)
                    words(chain,x,y,w,h,rot,kind,sy)
            if s.get('showMasterSp')!='0' and l.get('showMasterSp')!='0':shapes(mn,find(m,'cSld/spTree'))
            if s.get('showMasterSp')!='0':shapes(ln,find(l,'cSld/spTree'))
            shapes(sn,find(s,'cSld/spTree'))
            pages.append({'_source':rows,'_paper':bg,'_size':[W,H]})
        return pages
