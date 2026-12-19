"""Translate PowerPoint parts to figure descriptors. All relationships stay in the package."""
import posixpath,zipfile,io,math,re
from lxml import etree as E
from PIL import Image
from functools import lru_cache

def get(x,k,d=''):
    return x.get(k,d) if x is not None else d

def num(x,k,d=0):
    try:return float(get(x,k,d))
    except ValueError:return d

def first(nodes,path):
    return next((s.find(path) for s in nodes if s is not None and s.find(path) is not None),None)

def attr(nodes,k,d=''):
    return next((s.get(k) for s in nodes if s is not None and k in s.attrib),d)

def read_deck(pptx_path,assets_dir):
    z=zipfile.ZipFile(pptx_path)
    @lru_cache(20)
    def part(name):
        if name not in z.NameToInfo:return E.Element('empty')
        x=E.fromstring(z.read(name),parser=E.XMLParser(resolve_entities=False,huge_tree=True))
        for e in x.iter():
            if not isinstance(e.tag,str):continue
            e.tag=E.QName(e).localname
            for k,v in list(e.attrib.items()):
                if k.startswith('{'): e.set('rid' if k.endswith('}id') else E.QName(k).localname,v)
        return x
    @lru_cache(20)
    def rel(name):
        folder,n=posixpath.split(name)
        return {e.get('Id'):posixpath.normpath(posixpath.join(folder,e.get('Target'))).lstrip('/') for e in part(folder+'/_rels/'+n+'.rels') if e.get('TargetMode')!='External'}
    def related(name,kind):
        return next((v for v in rel(name).values() if '/'+kind in v),'')
    p='ppt/presentation.xml'
    W,H=[num(part(p).find('sldSz'),k)/9525 for k in ('cx','cy')]
    assets={}
    def asset(name):
        if name in assets:return assets[name]
        assets[name]=''
        if name not in z.NameToInfo:return ''
        raw=z.read(name)
        try:
            im=Image.open(io.BytesIO(raw))
            if im.format in ('PNG','JPEG'):ext='jpg' if im.format=='JPEG' else 'png'
            else:
                out=io.BytesIO();im.convert('RGBA').save(out,'PNG');raw=out.getvalue();ext='png'
            fname='media%d.%s'%(len(assets),ext)
            (assets_dir/fname).write_bytes(raw)
            assets[name]=fname
        except (ValueError,OSError,TypeError,NotImplementedError):pass
        return assets[name]
    pages=[]
    for sid in part(p).findall('sldIdLst/sldId'):
        sn=rel(p)[sid.get('rid')]; ln=related(sn,'slideLayouts');mn=related(ln,'slideMasters')
        s,l,m=map(part,[sn,ln,mn])
        theme=part(related(mn,'theme/'))
        pal=dict(dk1='000000',lt1='FFFFFF',dk2='223452',lt2='EEEEEE',accent1='3475AA')
        for c in theme.findall('.//clrScheme/*'):
            if len(c):pal[c.tag]=c[0].get('lastClr',c[0].get('val','000000'))
        cm=dict(bg1='lt1',tx1='dk1',tx2='dk2',bg2='lt2')
        for q in [m.find('clrMap'),l.find('.//overrideClrMapping'),s.find('.//overrideClrMapping')]:
            if q is not None:cm.update(q.attrib)
        def color(q,default='',alpha=False):
            if q is None:return default
            if q.find('noFill') is not None:return ''
            for c in q:
                if c.tag=='solidFill':return color(c,default,alpha)
                if c.tag=='gradFill':return color(c.find('gsLst/gs'),default,alpha)
                if c.tag not in ['srgbClr','schemeClr','sysClr','prstClr']:continue
                k=c.get('lastClr',c.get('val',''))
                h=pal.get(cm.get(k,k),k)
                if not re.fullmatch('[0-9a-fA-F]{6}',h):return default
                rgb=list(bytes.fromhex(h));a=255
                for tr in c:
                    f=num(tr,'val')/100000
                    if tr.tag=='alpha':a=round(255*f)
                    if tr.tag in ('lumMod','shade'):rgb=[v*f for v in rgb]
                    if tr.tag=='lumOff':rgb=[v+255*f for v in rgb]
                    if tr.tag=='tint':rgb=[255-(255-v)*f for v in rgb]
                return '#'+''.join('%02X'%min(255,max(0,round(v))) for v in rgb+([a] if alpha and a<255 else []))
            return default
        rows=[]
        def record(*fields):
            rows.append([str(f) for f in fields])
        def picture(q,owner,x,y,w,h,rot):
            blip=q.find('blip')
            fname=asset(rel(owner).get(get(blip,'embed')))
            if fname and w>0 and h>0:
                r=q.find('srcRect')
                record('pic',x,y,w,h,rot,fname,*[num(r,k)/100000 for k in 'ltrb'],num(q.find('blip/alphaModFix'),'amt',100000)/100000)
        bg='#'+pal.get(cm['bg1'],'FFFFFF')
        for owner in [sn,ln,mn]:
            b=part(owner).find('cSld/bg')
            if b is not None:
                a=b[0] if len(b) else b
                bg=color(a,bg)
                if a.find('blipFill') is not None:picture(a.find('blipFill'),owner,0,0,W,H,0)
                break
        def words(chain,x,y,w,h,rot,scale,role):
            body=chain[0].find('txBody')
            if body is None or not any(t.text for t in body.iter('t')):return
            props=[q.find('txBody/bodyPr') for q in chain]
            fit=num(body.find('bodyPr/normAutofit'),'fontScale',100000)/100000
            L,R,T,B=[float(attr(props,k,d))*scale/9525 for k,d in zip(('lIns','rIns','tIns','bIns'),(91440,91440,45720,45720))]
            title=role in ('title','ctrTitle')
            typ='titleStyle' if title else 'bodyStyle' if role in ('obj','body','subTitle') else 'otherStyle'
            lines=[]
            for par in body.findall('p'):
                pp=par.find('pPr')
                level='lvl%dPPr'%(int(num(pp,'lvl'))+1)
                ps=[pp]+[q.find('txBody/lstStyle/'+level) for q in chain]+[m.find('txStyles/'+typ+'/'+level),part(p).find('defaultTextStyle/'+level)]
                rs=[q.find('defRPr') for q in ps if q is not None]+[chain[0].find('style/fontRef')]
                align={'ctr':'center','r':'right'}.get(attr(ps,'algn'),'left')
                bullet=''
                for q in ps:
                    if q is None:continue
                    if q.find('buNone') is not None:break
                    if q.find('buChar') is not None or q.find('buAutoNum') is not None:
                        bullet='• ';break
                frags=[];size=0;font=''
                for rr in par:
                    if rr.tag=='br':frags+=['\n','#000000','0','0'];continue
                    if rr.tag not in ('fld','r'):continue
                    states=[rr.find('rPr')]+rs
                    val=rr.findtext('t','')
                    if not val:continue
                    if not size:
                        size=float(attr(states,'sz',3200 if title else 1800))*scale*fit/75
                        font=get(first(states,'latin'),'typeface','')
                        if font.startswith('+') or not font:font=get(theme.find('.//'+('majorFont' if title else 'minorFont')+'/latin'),'typeface','Arial')
                    col=next((color(q) for q in states if color(q)),'#'+pal.get(cm['tx1'],'000000'))
                    frags+=[bullet+val,col,attr(states,'b','0'),attr(states,'i','0')];bullet=''
                size=max(.5,size or float(attr(rs,'sz',1400))*scale/75)
                before=num(first(ps,'spcBef/spcPts'),'val')*scale/75 if lines else 0
                spacing=num(first(ps,'lnSpc/spcPct'),'val',100000)/100000
                indent=max(0,float(attr(ps,'marL',0))+float(attr(ps,'indent',0)))*scale/9525
                lines.append([size,font or 'Arial',align,before,spacing,indent,*frags])
            record('body',x+L,y+T,max(w-L-R,1),max(h-T-B,1),rot,attr(props,'anchor','t'),attr(props,'wrap','square'))
            for row in lines:record('p',*row)
        masters=m.findall('cSld/spTree/sp')
        layouts=l.findall('cSld/spTree/sp')
        def visit(tree,owner,ox=0,oy=0,sx=1/9525,sy=1/9525):
            for obj in tree:
                if obj.tag not in ('pic','sp','grpSp','cxnSp','graphicFrame'):continue
                ph=obj.find('./*/nvPr/ph')
                chain=[obj];role=''
                if ph is not None:
                    if owner!=sn:continue
                    role=ph.get('type','obj')
                    for a in layouts:
                        v=a.find('./*/nvPr/ph')
                        if v is not None and v.get('idx','0')==ph.get('idx','0'):
                            chain.append(a);role=v.get('type',role);break
                    target={'ctrTitle':'title','obj':'body','subTitle':'body'}.get(role,role)
                    chain.extend(a for a in masters if get(a.find('./*/nvPr/ph'),'type')==target)
                tf=first(chain,'./*/xfrm')
                if tf is None:tf=obj.find('xfrm')
                if tf is None:continue
                x=ox+sx*num(tf.find('off'),'x');y=oy+sy*num(tf.find('off'),'y')
                w=sx*num(tf.find('ext'),'cx');h=sy*num(tf.find('ext'),'cy')
                rot=num(tf,'rot')/60000
                if obj.tag=='grpSp':
                    a=w/(num(tf.find('chExt'),'cx') or w/sx or 1) or sx;b=h/(num(tf.find('chExt'),'cy') or h/sy or 1) or sy
                    visit(obj,owner,x-a*num(tf.find('chOff'),'x'),y-b*num(tf.find('chOff'),'y'),a,b)
                    continue
                if obj.tag=='graphicFrame':
                    tbl=obj.find('.//tbl')
                    if tbl is not None:
                        widths=[num(q,'w')*sx for q in tbl.findall('tblGrid/gridCol')]
                        for i,tr in enumerate(tbl.findall('tr')):
                            ht=num(tr,'h')*sy;xx=x
                            for j,(tc,ww) in enumerate(zip(tr.findall('tc'),widths)):
                                record('rect',xx,y,ww,ht,0,color(tc.find('tcPr'),'#ECF0F5' if i%2 else '#D8E2EF'),'#FFFFFF',1)
                                words([tc],xx,y,ww,ht,0,sy*9525,'')
                                xx+=ww
                            y+=ht
                    continue
                pr=obj.find('spPr')
                if pr is None:continue
                geo=get(pr.find('prstGeom'),'prst','rect')
                fillref=obj.find('style/fillRef');lnref=obj.find('style/lnRef')
                fill=color(pr,color(fillref) if num(fillref,'idx') else '',True)
                pen=pr.find('ln')
                stroke=color(pen,color(lnref) if num(lnref,'idx') else '')
                weight=max(.25,num(pen,'w',12700)/9525)
                if geo in ('line','straightConnector1') or obj.tag=='cxnSp':
                    if stroke:record('line',x,y,w,h,rot,stroke,weight,tf.get('flipH','0'),tf.get('flipV','0'),get(pr.find('ln/headEnd'),'type','none'),get(pr.find('ln/tailEnd'),'type','none'))
                elif fill or stroke:
                    if pr.find('custGeom') is not None:
                        for cp in pr.findall('custGeom/pathLst/path'):
                            pts=[]
                            for cmd in cp:
                                if len(cmd):
                                    pt=cmd[-1]
                                    pts.extend([round(x+w*num(pt,'x')/(num(cp,'w') or w/sx or 1),3),round(y+h*num(pt,'y')/(num(cp,'h') or h/sy or 1),3)])
                            if len(pts)>=4:record('poly',x,y,w,h,rot,fill if cp.get('fill')!='none' else '',stroke,weight,*pts)
                    else:record(geo,x,y,w,h,rot,fill,stroke,weight)
                blip=first([obj,pr],'blipFill')
                if blip is not None:picture(blip,owner,x,y,w,h,rot)
                words(chain,x,y,w,h,rot,sy*9525,role)
        if s.get('showMasterSp')!='0' and l.get('showMasterSp')!='0':visit(m.find('cSld/spTree'),mn)
        visit(l.find('cSld/spTree'),ln)
        visit(s.find('cSld/spTree'),sn)
        pages.append([['page',bg,str(W),str(H)]]+rows)
    z.close()
    return pages
