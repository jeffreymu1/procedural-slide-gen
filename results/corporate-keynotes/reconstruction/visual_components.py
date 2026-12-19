"""Editable technical keynote figures."""
from slidekit import text,run,circle,line,path,rect,image,group,column
from slidekit.transforms import rotated,translucent,detail
import math,re,statistics
from functools import lru_cache

INK='#172440'
BLUE='#2854C5'
TEAL='#006E71'
RED='#B63831'
GREY='#53637A'
MIST='#E2E9F1'
WHITE='#FFFFFF'
W,H=720,490

@lru_cache(18000)
def _length(word,font,b):
    return text(word,100,font=font,bold=b).w/100-.06

def _fit(value,w,h,size=26,col=INK,bold=False,align='left',font='Arial'):
    for attempt in range(90):
        lines=[]
        for part in value.split('\n'):
            buf=''
            for word in part.split():
                tmp=(buf+' '+word).strip()
                if buf and _length(tmp,font,bold)*size>w-2:
                    lines.append(buf);buf=word
                else:buf=tmp
            lines.append(buf)
        if len(lines)*size*1.22<=h and all(_length(l,font,bold)*size<=w for l in lines):break
        size*=.95
    return text('\n'.join(lines),size,width=w,font=font,color=col,bold=bold,align=align)

def _arrow(x,y,u,v,col=BLUE,width=3,head=True):
    a=math.atan2(v-y,u-x)
    tip=max(7,width*3)
    pts=[(u-tip*math.cos(a+b),v-tip*math.sin(a+b)) for b in [-.43,.43]]
    shaft=line(x,y,u,v,col,width)
    return group(shaft,path([pts[0],(u,v),pts[1]],fill=col,stroke=col,closed=True)) if head else shaft

def _restore(rows):
    result=[];i=1
    while i<len(rows):
        kind,*r=rows[i];i+=1
        x,y,w,h,rot=map(float,r[:5]);args=r[5:]
        n=None
        if kind=='body':
            anchor,wrap=args;parts=[];top=0
            while i<len(rows) and rows[i][0]=='p':
                _,size,font,align,before,spacing,indent,*spans=rows[i];i+=1
                f=float(size);top+=float(before);left=float(indent)
                width=max(1,w-left)
                lines=[[]];used=0
                for val,c,b,it in zip(*[iter(spans)]*4):
                    for tok in re.findall(r'\n|[^\s]+[ \t]*|[ \t]+',val):
                        length=_length(tok,font,b in ('1','true'))*f
                        if tok=='\n' or (wrap!='none' and used and used+length>width+f*.22):
                            lines.append([]);used=0
                        if tok!='\n':
                            lines[-1].append(run(tok,color=c[:7],bold=b in ('1','true'),italic=it in ('1','true')));used+=length
                for a in lines:
                    if a:parts.append(text(a,f,font=font,width=width,align=align).at(left,top))
                    top+=f*1.18*float(spacing)
            if parts:
                n=group(*parts).move(x,y+{'ctr':.5,'b':1}.get(anchor,0)*(h-top))
                if rot:
                    n=group(*(rotated(k,rot).move(n.x,n.y) for k in n.data))
                result.append(n);continue
        elif kind=='line':
            c,t,fh,fv,head,tail=args
            a,b=(x+w,x) if fh in ('1','true') else (x,x+w)
            d,e=(y+h,y) if fv in ('1','true') else (y,y+h)
            n=_arrow(a,d,b,e,c,float(t),tail!='none')
            if head!='none':n=group(n,_arrow(b,e,a,d,c,float(t)))
            rot=0
        elif kind=='pic':
            file=args[0];a,b,c,d,opacity=map(float,args[1:])
            if min(a,b,c,d)>=0 and 0<a+c+b+d and a+c<1 and b+d<1:
                n=detail(file,[a,b,1-c,1-d],w,h)
            else:n=image(file,w,h,fit='cover')
            n=n.at(x+w/2,y+h/2,'center')
            if 0<=opacity<1:n=translucent(n,opacity)
        else:
            fill,stroke,weight,*coords=args
            opt=dict(fill=fill or None,stroke=stroke or None,weight=float(weight))
            if kind=='poly':
                n=path(list(zip(*[iter(map(float,coords))]*2)),closed=bool(fill),**opt)
            elif w>0 and h>0:
                if kind=='ellipse':
                    if abs(w-h)<.2:n=circle(w/2,**opt).at(x,y)
                    else:n=path([(x+w*(1+math.cos(i*math.pi/20))/2,y+h*(1+math.sin(i*math.pi/20))/2) for i in range(40)],closed=True,**opt)
                elif kind in ('triangle','rightArrow','homePlate','diamond','chevron'):
                    pts={'triangle':[(0,1),(.5,0),(1,1)],'diamond':[(0,.5),(.5,0),(1,.5),(.5,1)],'rightArrow':[(0,.25),(.65,.25),(.65,0),(1,.5),(.65,1),(.65,.75),(0,.75)]}.get(kind,[(0,0),(.8,0),(1,.5),(.8,1),(0,1)])
                    n=path([(x+a*w,y+b*h) for a,b in pts],closed=True,**opt)
                else:n=rect(w,h,**opt).at(x,y)
        if n is not None:result.append(rotated(n,rot) if rot else n)
    return result or [rect(float(rows[0][2]),float(rows[0][3]),rows[0][1])]

def _frame(items,w=W,h=H):
    return group(rect(w,h,None),*items)

def _extreme(pairs,focus,eligible):
    pool=[(k,v) for k,v in pairs if not eligible or k in eligible]
    if focus in ('min','max') and pool:
        target=(min if focus=='min' else max)(v for k,v in pool)
        return {k for k,v in pool if math.isclose(v,target,abs_tol=1e-12,rel_tol=1e-13)}
    return {focus} if focus else set()

def _fmt(values):
    digits=next((d for d in range(9) if all(abs(round(v,d)-v)<1e-10 for v in values)),None)
    return lambda v:format(v,',.'+str(digits)+'f') if digits!=None else format(v,'.12g')

def picture(file:str,caption:str='',credit:str='',points:list[list[float]]=[],labels:list[str]=[],show:int=-1,region:list[float]=[],wide:bool=False,compact:bool=False):
    """Full image or cropped detail on 720×490, or 1140×490 with wide, 550×490 compact for paired. Supply a bare asset filename to use inside briefing, evidence or paired. Up to four points [x,y] in original image fractions and parallel short labels get leaders in vertical order. Show first N labels (-1 all) in fixed space. Region is optional [left,top,right,bottom] fractions. Keep caption for interpretation and credit for attribution."""
    w=550 if compact else 1140 if wide else W
    aw=w-(213 if points else 0);ah=H-(60 if caption else 0)-(27 if credit else 0)
    pic=(detail(file,region,aw,ah) if region else image(file,aw,ah)).at(aw/2,ah/2,'center')
    items=[pic]
    a,b,c,d=region or [0,0,1,1]
    for j,i in enumerate(sorted(range(len(points)),key=lambda k:points[k][1])):
        if show>=0 and i>=show:continue
        x,y=points[i];u=pic.x+pic.w*(x-a)/(c-a);v=pic.y+pic.h*(y-b)/(d-b)
        if not (a<=x<=c and b<=y<=d):continue
        t=ah*(j+.5)/len(points)
        for color,weight in [(WHITE,5),(BLUE,2.5)]:
            items.extend([line(u,v,aw+19,t,color,weight),circle(5,color).at(u,v,'center')])
        items.append(_fit(labels[i],185,ah/len(points)-8,21,BLUE,True).at(aw+26,t,'left'))
    if caption:items.append(_fit(caption,w,56,21).at(0,ah+4))
    if credit:items.append(_fit(credit,w,24,16,GREY).at(0,H-24))
    return _frame(items,w)

def benchmark(names:list[str],values:list[float],unit:str='',reference:list[float]=[],measure:str='value',focus:str='',eligible:list[str]=[],notes:list[str]=[],reveal:bool=True):
    """Compare 1–7 named readings on a zero-based shared signed scale. Supply suffix unit, optional parallel reference readings. Measure 'value' plots readings with baseline ticks, 'change' subtracts references (percentage points for %), 'growth' computes percent changes from positive references. Focus by name or min/max of plotted quantity among eligible names, including ties. Optional short row notes. Set reveal false to see only baseline ticks, holding final scale fixed. Omit missing observations."""
    if measure=='change':
        vals=[a-b for a,b in zip(values,reference)];unit=' pp' if unit=='%' else unit
    elif measure=='growth':
        vals=[100*(a-b)/b for a,b in zip(values,reference)];unit='%'
    else:vals=values
    base=reference if measure=='value' else []
    selected=_extreme(zip(names,vals),focus,eligible)
    domain=vals+base+[0];lo=min(domain);hi=max(domain)
    fmt=_fmt(domain)
    margin=min(138,max(75,max(text(fmt(v)+unit,20,bold=True).w for v in domain)+12))
    X=lambda v:180+margin+(W-2*margin-180)*(v-lo)/(hi-lo or 1)
    pitch=(H-8)/len(names);items=[line(X(0),6,X(0),H-6,GREY,1.5)]
    for i,(name,v) in enumerate(zip(names,vals)):
        y=(i+.5)*pitch+4;hot=name in selected and reveal
        c=RED if hot else BLUE
        items.append(_fit(name,166,pitch-8,22,INK,hot,'right').at(0,y,'left'))
        if reveal:
            if v:items.append(rect(abs(X(v)-X(0)),min(30,pitch*.35),c).at(min(X(v),X(0)),y,'left').named(name))
            else:items.append(circle(5,c).at(X(0),y,'center'))
            if hot:items.append(circle(7,WHITE,stroke=RED,weight=4).at(X(v),y,'center'))
            items.append(_fit(fmt(v)+unit,margin-10,31,21,c,True,'left' if v>=0 else 'right').at(X(v)+(10 if v>=0 else -10),y,'left' if v>=0 else 'right'))
            if i<len(notes) and notes[i]:items.append(_fit(notes[i],W-190,pitch*.5-16,18,GREY).at(185,y+16))
        if base:
            u=X(base[i])
            items.append(line(u,y-19,u,y+15,INK,3))
            if not reveal:items.append(_fit(fmt(base[i])+unit,margin-5,26,20).at(u+4,y,'left'))
    return _frame(items)

def incidence(rows:list[str],columns:list[str],counts:list[list[float]],mode:str='count',focus:str='',eligible_rows:list[str]=[],eligible_columns:list[str]=[],cell:list[int]=[],unit:str=''):
    """Up to 7×6 nonnegative counts or readings. Row or column mode divides by that margin for percentages, 'count' uses raw inputs plus suffix unit. Use -1 for missing, shown as a dash like undefined rates. Focus 'max' or 'min' outlines all eligible ties on displayed measure. Alternatively cell=[row,column] zero based. Eligible lists contain names. Color scales across all cells."""
    vals={}
    for i,row in enumerate(counts):
        for j,v in enumerate(row):
            total=sum(max(0,x) for x in row) if mode=='row' else sum(max(0,r[j]) for r in counts) if mode=='column' else 100
            if v>=0 and total:vals[i,j]=100*v/total
    pool=[(k,v) for k,v in vals.items() if (not eligible_rows or rows[k[0]] in eligible_rows) and (not eligible_columns or columns[k[1]] in eligible_columns)]
    chosen={tuple(cell)} if cell else _extreme(pool,focus,[])
    high=max(vals.values(),default=1) or 1
    fmt=_fmt(vals.values()) if mode=='count' else lambda v:format(v,'.4g')
    dx=534/len(columns);dy=404/len(rows);items=[]
    for j,name in enumerate(columns):items.append(_fit(name,dx-6,76,20,INK,True,'center').at(184+dx*(j+.5),78,'bottom'))
    for i,name in enumerate(rows):
        y=84+i*dy
        items.append(_fit(name,170,dy-6,21,INK,True,'right').at(0,y+dy/2,'left'))
        for j in range(len(columns)):
            x=184+j*dx;v=vals.get((i,j));f=(v or 0)/high
            col='#'+''.join('%02x'%round(a+(b-a)*f) for a,b in zip([239,245,251],[22,59,154]))
            hot=(i,j) in chosen
            items.extend([rect(dx-6,dy-6,col if v!=None else WHITE,stroke=RED if hot else None,weight=4).at(x+3,y+3),_fit('—' if v==None else fmt(v)+(unit if mode=='count' else '%'),dx-12,dy-10,24,WHITE if f>.56 else INK,hot,'center').at(x+dx/2,y+dy/2,'center')])
    return _frame(items)

def topology(tiers:list[list[str]],links:list[list[str]],inactive:list[str]=[],failed:list[str]=[],route:list[str]=[],messages:list[str]=[],progress:int=-1,compact:bool=False):
    """Trace traffic, replication or work between 2–4 ordered tiers (each 1–4 unique names). Links are [from,to] pairs between adjacent tiers with optional parallel short messages. Hollow standby nodes and crossed failed nodes keep their slots. Route lists adjacent names on an active path. Progress shows first N route hops (-1 all). Compact for paired. Prefer sparse links and brief names."""
    w=550 if compact else W
    step=w/len(tiers);bw=step*.62;pos={};items=[]
    for i,tier in enumerate(tiers):
        for j,name in enumerate(tier):pos[name]=(step*(i+.5),H*(j+.5)/len(tier))
    active=list(zip(route,route[1:]))
    if progress>=0:active=active[:progress]
    for hot in (False,True):
        for i,(a,b) in enumerate(links):
            if ((a,b) in active)!=hot:continue
            x,y=pos[a];u,v=pos[b];sgn=1 if u>x else -1
            c=BLUE if hot else '#8996AC'
            items.append(_arrow(x+sgn*bw/2,y,u-sgn*(bw/2+3),v,c,5 if hot else 2).named(a+' to '+b))
            if i<len(messages) and messages[i]:
                items.append(_fit(messages[i],step-bw-3,46,17,c,True,'center').at((x+u)/2,(y+v)/2-8,'bottom'))
    for name,(x,y) in pos.items():
        live=name in route[:len(active)+1]
        c=RED if name in failed else BLUE if live else INK
        hollow=name in inactive or name in failed
        items.extend([rect(bw,80,WHITE if hollow else c,stroke=c,weight=3).at(x,y,'center').named(name),_fit(name,bw-10,60,20,c if hollow else WHITE,True,'center').at(x,y,'center')])
        if name in failed:
            for d in [-1,1]:items.append(line(x-10,y-40-d*10,x+10,y-40+d*10,RED,5))
        if name in inactive:items.append(line(x-bw*.35,y+32,x+bw*.35,y+32,GREY,2))
    return _frame(items,w)

def service_pool(services:list[str],capacity:list[int],running:list[int],failed:list[list[int]]=[],load:list[int]=[],compact:bool=False):
    """Show traffic or capacity loss for 1–5 named services. Each has 1–10 physical slots. Running counts enable first N slots, failed lists contain one-based slot numbers per service. Dots mark available replicas, crosses failures. Optional integer requests per service distribute evenly across surviving replicas, remainder left first. Keep capacity fixed for transitions. Compact for paired."""
    w=550 if compact else W
    dx=w/max(capacity);dy=H/len(services);items=[]
    for i,(name,n,count) in enumerate(zip(services,capacity,running)):
        bad=failed[i] if i<len(failed) else []
        alive=[k for k in range(1,count+1) if k not in bad]
        requests=load[i] if load else 0
        y=i*dy+dy/2
        label=name+'    '+str(len(alive))+' / '+str(n)
        if requests and not alive:label+='    '+str(requests)+' unserved'
        items.append(_fit(label,w,32,23,INK,True).at(0,y-43))
        for j in range(1,n+1):
            x=(j-.5)*dx;t=y+15
            c=RED if j in bad else TEAL if j in alive else GREY
            items.append(rect(dx-10,47,WHITE if j not in alive else c,stroke=c,weight=2).at(x,t,'center').named(name+' '+str(j)))
            if j in bad:
                for d in [-1,1]:items.append(line(x-11,t-11*d,x+11,t+11*d,RED,4))
            elif j in alive:
                if load:
                    q,r=divmod(requests,len(alive))
                    items.append(_fit(str(q+(alive.index(j)<r)),dx-14,36,23,WHITE,True,'center').at(x,t,'center'))
                else:items.append(circle(6,WHITE).at(x,t,'center'))
    return _frame(items,w)

def interface(fields:list[str],values:list[str],focus:str='',errors:list[str]=[],hidden:list[str]=[],checked:list[str]=[],action:str='',status:str='',compact:bool=False):
    """Editable interface for keyboard or validation scenarios. Supply 1–4 field names and current text values. A checked name displays a tick. Errors are parallel short explanations. Hide names without shifting remaining controls. Focus names one visible field or action button with a double border. Status is feedback following action. Compact for paired."""
    w=550 if compact else W
    items=[rect(w-4,486,WHITE,stroke=MIST,weight=2).at(2,2)]
    pitch=362/len(fields)
    for i,k in enumerate(fields):
        if k in hidden:continue
        y=12+i*pitch
        err=errors[i] if i<len(errors) else ''
        items.append(_fit(k,w-50,24,19,INK,True).at(23,y))
        items.append(rect(w-48,38,WHITE,stroke=RED if err else GREY,weight=2).at(24,y+28).named(k))
        if k==focus:items.append(rect(w-58,28,None,stroke=BLUE,weight=3).at(29,y+33))
        items.append(_fit(('✓  ' if k in checked else '')+values[i],w-82,26,20).at(40,y+47,'left'))
        if err:items.append(_fit(err,w-50,20,16,RED,True).at(24,y+68))
    if action:
        items.extend([rect(206,50,BLUE).at(24,393),_fit(action,185,44,22,WHITE,True,'center').at(127,418,'center')])
        if action==focus:items.append(rect(216,60,None,stroke=INK,weight=3).at(19,388))
    if status:items.append(_fit(status,w-280,88,21,TEAL,True).at(250,420,'left'))
    return _frame(items,w)

def schedule(tasks:list[str],starts:list[float],durations:list[float],unit:str='',elapsed:float=-1.0,focus:str='',eligible:list[str]=[],notes:list[str]=[]):
    """Locate overlapping work and delays on a common time axis. Give 1–6 task names, nonnegative starts and durations in the same unit. Elapsed time fills completed intervals (-1 shows entire schedule). Focus a name or min/max duration among eligible names, ties included. Optional parallel short notes identify dependency or event."""
    end=max([a+b for a,b in zip(starts,durations)]+[elapsed,1e-12]);dx=480/end
    selected=_extreme(zip(tasks,durations),focus,eligible)
    fmt=_fmt(starts+durations+[end]);items=[line(182,455,662,455,GREY)]
    pitch=448/len(tasks)
    for i,(name,a,b) in enumerate(zip(tasks,starts,durations)):
        x=182+a*dx;y=(i+.5)*pitch
        c=RED if name in selected else BLUE
        items.append(_fit(name,165,pitch-6,21,INK,name in selected,'right').at(0,y,'left'))
        size=max(b*dx,2);fill=b if elapsed<0 else max(0,min(b,elapsed-a))
        items.append(rect(size,21,MIST,stroke=c,weight=3 if name in selected else 1).at(x,y,'left'))
        if fill:items.append(rect(fill*dx,21,c).at(x,y,'left'))
        items.append(_fit(fmt(b)+unit,146,23,19,c,True).at(min(x,570),y-13,'bottom'))
        if i<len(notes) and notes[i]:items.append(_fit(notes[i],310,22,18,GREY).at(min(x,405),y+13))
    for x,label in [(182,'0'+unit),(662,fmt(end)+unit)]:items.append(_fit(label,114,29,19,INK,False,'center').at(x,460,'top'))
    if elapsed>=0:items.append(line(182+elapsed*dx,0,182+elapsed*dx,455,INK,2))
    return _frame(items)

def distribution(groups:list[str],samples:list[list[float]],unit:str='',focus:str='',eligible:list[str]=[]):
    """Compare 1–5 groups of raw numeric observations. Dots stack for repeats. A diamond marks each median. Focus one name or min/max median among eligible names, with ties. Use up to 20 observations per group and short unit suffixes. No mean-only inputs."""
    med=[statistics.median(a) for a in samples]
    values=sum(samples,[]);lo=min(values);hi=max(values);fmt=_fmt(values+med)
    X=lambda a:420 if lo==hi else 196+450*(a-lo)/(hi-lo)
    hot=_extreme(zip(groups,med),focus,eligible);pitch=432/len(groups);items=[]
    for i,(name,row) in enumerate(zip(groups,samples)):
        y=(i+.5)*pitch;c=RED if name in hot else BLUE
        items.append(_fit(name,158,pitch-8,22,INK,name in hot,'right').at(0,y,'left'))
        items.append(line(196,y+8,646,y+8,MIST,1))
        last=[]
        for v in sorted(row):
            x=X(v);j=next((j for j,a in enumerate(last) if x-a>=13),len(last))
            if j==len(last):last.append(x)
            else:last[j]=x
            items.append(circle(5,c).at(x,y-4-j*min(12,(pitch*.45-8)/max(1,len(row)-1)),'center'))
        x=X(med[i])
        items.extend([path([(x-7,y+9),(x,y+2),(x+7,y+9),(x,y+16)],fill=INK,stroke=INK,closed=True),_fit(fmt(med[i])+unit,140,24,19,c,True,'center').at(x,y+18,'top')])
    for v in sorted({lo,hi}):items.append(_fit(fmt(v)+unit,145,32,20,GREY,False,'center').at(X(v),450,'top'))
    return _frame(items)

def association(names:list[str],x:list[float],y:list[float],horizontal:str,vertical:str,focus:str='',measure:str='y',eligible:list[str]=[],labelled:list[str]=[],ordered:bool=False):
    """Plot paired observations for 2–20 names. Axis titles include units. Focus a named observation or 'min'/'max' on x or y among eligible names. Ties share emphasis. Label up to five names including focused points. Connect in supplied order only for an ordered trajectory. Exact coincidences share a location."""
    hot=_extreme(zip(names,x if measure=='x' else y),focus,eligible)
    items=[line(99,52,99,397,GREY),line(99,397,644,397,GREY),_fit(horizontal,542,36,22,INK,True,'center').at(368,450,'top'),_fit(vertical,615,34,22,INK,True).at(99,2)]
    axes=[]
    for j,values in enumerate([x,y]):
        lo,hi=min(values),max(values)
        if hi==lo:lo-=1;hi+=1
        rough=(hi-lo)/4
        mag=10**math.floor(math.log10(rough))
        step=next(f*mag for f in [1,2,2.5,5,10] if f*mag>=rough)
        a=math.floor(lo/step);b=math.ceil(hi/step)
        pos=lambda val:(397 if j else 99)+(-345 if j else 545)*(val/step-a)/(b-a)
        ticks=[float(format(i*step,'.12g')) for i in range(a,b+1)]
        fmt=_fmt(ticks)
        for t in ticks:
            p=pos(t)
            if j:
                items.append(line(99,p,644,p,MIST,1))
                items.append(_fit(fmt(t),87,28,18,GREY,False,'right').at(0,p,'left'))
            else:items.append(_fit(fmt(t),92,28,18,GREY,False,'center').at(p,408,'top'))
        axes.append(list(map(pos,values)))
    pts=list(zip(*axes))
    if ordered:items.append(path(pts,stroke=GREY,weight=2))
    prev=-100
    order=sorted(range(len(names)),key=lambda k:pts[k][1])
    remain=sum(1 for k in names if k in hot or k in labelled)
    for i in order:
        u,v=pts[i];k=names[i];c=RED if k in hot else BLUE
        items.append(circle(7,c,stroke=WHITE,weight=1).at(u,v,'center').named(k))
        if k in hot:items.append(circle(11,None,stroke=c,weight=2).at(u,v,'center'))
        if k in hot or k in labelled:
            remain-=1; t=min(394-28*remain,max(54,prev+28,v-20));prev=t
            d=1 if u<485 else -1
            items.extend([line(u,v,u+d*19,t,c,1.5),_fit(k,148,27,18,c,True,'left' if d==1 else 'right').at(u+d*21,t,'left' if d==1 else 'right')])
    return _frame(items)

def code_trace(lines:list[str],executing:int=0,observations:list[str]=[],through:int=-1):
    """Show 1–12 source lines, up to 42 characters each. Executing is one-based current line (0 none). Parallel observations give local result or variable value on each line. Through reveals first N observations (-1 all). Keep code fixed for repeated calls."""
    pitch=456/len(lines);items=[rect(W,H,INK)]
    size=min(23,440/max(1,max(_length(x,'Menlo',False) for x in lines)))
    for i,value in enumerate(lines):
        y=17+pitch*(i+.5)
        if executing==i+1:items.append(rect(712,pitch,'#29457A').at(4,y,'left'))
        items.extend([text(i+1,16,color='#A6BBDD').at(41,y,'right'),text(value,size,font='Menlo',color=WHITE).at(58,y,'left')])
        if i<len(observations) and observations[i] and (through<0 or i<through):
            items.append(_fit(observations[i],189,pitch-5,18,'#8EEADB',True).at(514,y,'left'))
    return _frame(items)
