"""Read the flat DrawingML used by the lecture collection."""
import zipfile, posixpath, math
from lxml import etree as E

def _fill(n, fallback=''):
    if n is None: return fallback
    c = n.find('{*}solidFill/{*}srgbClr')
    if c is None: return fallback
    alpha = c.find('{*}alpha')
    return '#' + c.get('val') + (f"{round(int(alpha.get('val'))*255/100000):02X}" if alpha is not None else '')

def _contours(geom, x,y,w,h):
    sx, sy = w/int(geom.get('w') or 1), h/int(geom.get('h') or 1)
    pts=[]
    for seg in geom:
        kind=E.QName(seg).localname
        if kind in ('moveTo','close') and pts:
            if len(pts)>1: yield kind=='close',pts
            pts=[]
        pp=[(x+int(a.get('x'))*sx,y+int(a.get('y'))*sy) for a in seg]
        if kind=='cubicBezTo':
            a=pts[-1]
            b,c,d=pp
            length=sum(math.dist(i,j) for i,j in [(a,b),(b,c),(c,d)])
            steps=min(28,max(2,round(math.sqrt(length))))
            for j in range(1,steps+1):
                t=j/steps
                s=1-t
                pts.append(tuple(s**3*u+3*s*s*t*v+3*s*t*t*l+t**3*r for u,v,l,r in zip(a,b,c,d)))
        else: pts.extend(pp)
    if len(pts)>1: yield False,pts

def read_deck(pptx_path, assets_dir):
    with zipfile.ZipFile(pptx_path) as z:
        def xml(p):return E.fromstring(z.read(p))
        def rels(p):
            folder,base=posixpath.split(p)
            return {r.get('Id'):posixpath.normpath(posixpath.join(folder,r.get('Target'))).lstrip('/') for r in xml(f'{folder}/_rels/{base}.rels')}
        p='ppt/presentation.xml'
        doc=xml(p)
        refs=rels(p)
        size=doc.find('{*}sldSz')
        result={'size':[int(size.get(k))/9525 for k in ('cx','cy')],'pages':[]}
        assets={}
        for ident in doc.find('{*}sldIdLst'):
            name=refs[ident.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')]
            slide=xml(name)
            linked=rels(name)
            bg=_fill(slide.find('.//{*}bgPr'),'#FFFFFF')
            words=[]
            typefaces=[]
            photos=[]
            ink=[]
            contours=[]
            for i,n in enumerate(slide.find('.//{*}spTree')):
                pr=n.find('{*}spPr')
                if pr is None: continue
                tr=pr.find('{*}xfrm')
                x,y,w,h=[int(q.get(key))/9525 for q,keys in zip(tr,[('x','y'),('cx','cy')]) for key in keys]
                box=[i,x,y,max(.001,w),max(.001,h),int(tr.get('rot','0'))/60000]
                blip=n.find('.//{*}blip')
                runs=n.findall('.//{*}r')
                if blip is not None:
                    src=linked[blip.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed')]
                    if src not in assets:
                        file=f'figure{len(assets)}.'+src.split('.')[-1]
                        (assets_dir/file).write_bytes(z.read(src))
                        assets[src]=file
                    photos.append([*map(str,box),assets[src]])
                elif runs:
                    line=[]
                    for r in runs:
                        style=r.find('{*}rPr')
                        face=style.find('{*}latin').get('typeface')
                        line.extend([r.findtext('{*}t',''),_fill(style,'#000000'),style.get('b','0'),style.get('i','0')])
                    words.append([face,*line])
                    typefaces.append([*box,int(style.get('sz'))/75])
                else:
                    shape=pr.find('{*}prstGeom')
                    stroke=pr.find('{*}ln')
                    kind=shape.get('prst') if shape is not None else 'contour'
                    weight=int(stroke.get('w','12700'))/9525 if stroke is not None else 1
                    fill=_fill(pr)
                    outline=_fill(stroke)
                    if kind=='contour':
                        for g in pr.findall('.//{*}path'):
                            for closed,pts in _contours(g,x,y,w,h):
                                ink.append([*map(str,box),kind,fill,outline,str(weight),str(len(contours)),str(int(closed))])
                                contours.append([round(d,4) for pt in pts for d in pt])
                    else:
                        ink.append([*map(str,box),kind,fill,outline,str(weight),tr.get('flipH','0'),tr.get('flipV','0')])
            args=dict(source_words=words,source_metrics=typefaces,source_photos=photos,source_ink=ink,source_contours=contours)
            result['pages'].append(dict(background=bg,source=args))
        return result
