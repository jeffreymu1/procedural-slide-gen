from slidekit import group, text, run, rect, circle, line, path, image, column
from slidekit.transforms import rotated, detail, translucent
import math
import random
import re
from statistics import median
from decimal import Decimal

_ink='#15171A'
_blue='#135B94'
_red='#B32B12'
_gray='#57636C'
_light='#D3DADF'
_font='PT Sans Narrow'

def _frame(w,h,items):
    return group(rect(w,h,None).named('Registration'),*items)

def _copy(s,w,h,size=42,color=_ink,bold=False,align='left',mono=False):
    face='Menlo' if mono else _font
    for _ in range(18):
        lines=[]
        for paragraph in s.split('\n'):
            a=''
            for word in paragraph.split(' '):
                q=a+' '+word if a else word
                if a and text(q,size,font=face,bold=bold).w>w*.957:
                    lines.append(a)
                    a=word
                else:a=q
            lines.append(a)
        t=text('\n'.join(lines),size,font=face,color=color,bold=bold,align=align)
        ratio=min(1,w*.98/t.w,h/t.h)
        if ratio>=.999:break
        size*=max(.80,ratio*.994)
    return t

def _archive(words,metrics,photos,ink,contours):
    layers=[]
    for rec,(i,x,y,w,h,angle,sz) in zip(words,metrics):
        runs=[run(t,color=c,bold=b=='1',italic=j=='1') for t,c,b,j in zip(rec[1::4],rec[2::4],rec[3::4],rec[4::4])]
        q=text(runs,sz,font=rec[0],width=w,height=h)
        layers.append((i,(rotated(q,angle) if angle else q).at(x,y)))
    for a in photos:
        i,x,y,w,h,r=map(float,a[:6])
        q=image(a[6],w,h,fit='cover')
        layers.append((i,(rotated(q,r) if r else q).at(x,y)))
    for a in ink:
        i,x,y,w,h,r=map(float,a[:6])
        k,f,c,b,u,v=a[6:]
        f,c,b=f or None,c or None,float(b)
        if k=='rect': q=rect(w,h,f,stroke=c,weight=b).at(x,y)
        elif k=='line':q=line(x+w*int(u),y+h*int(v),x+w*(1-int(u)),y+h*(1-int(v)),c or _ink,b)
        elif k=='ellipse':
            if abs(w-h)<.05:q=circle(w/2,f,stroke=c,weight=b).at(x,y)
            else:q=_oval(x+w/2,y+h/2,w/2,h/2,f,c,b)
        else:
            pts=contours[int(u)]
            q=path(list(zip(pts[::2],pts[1::2])),fill=f,stroke=c,weight=b,closed=v=='1')
        layers.append((i,rotated(q,r) if r and k!='line' else q))
    return group(*(q for i,q in sorted(layers,key=lambda a:a[0]))) if layers else rect(1,1,None)

def _oval(x,y,a,b,fill,stroke=None,weight=2):
    return path([(x+a*math.cos(t*math.pi/32),y+b*math.sin(t*math.pi/32)) for t in range(64)],fill=fill,stroke=stroke,weight=weight,closed=True)

def _pointer(a,b,color=_red,width=4):
    x,y=b
    theta=math.atan2(y-a[1],x-a[0])
    L=min(math.dist(a,b)*.4,4*width)
    ends=[(x-L*math.cos(theta+t),y-L*math.sin(theta+t)) for t in [-.48,.48]]
    return group(line(*a,*b,color,width),path([ends[0],b,ends[1]],closed=True,stroke=color,fill=color))

def _leaders(tips,w,h,margin):
    parts=[]
    for right in [False,True]:
        side=sorted([(y,x,s) for x,y,s in tips if (x>=w*.5)==right and s])
        if not side:continue
        gap=min(h/len(side),h*.18)
        last=-gap/2
        for j,(y,x,s) in enumerate(side):
            pos=max(last+gap,min(y,h-gap*(len(side)-j-.5)))
            last=pos
            tx=w-margin if right else margin
            label=_copy(s,margin-9,gap*.92,min(36,w*.043),_ink,True,'left' if right else 'right')
            parts.extend([line(tx,pos,x,y,'#FFFFFF',6),line(tx,pos,x,y,_red,2.7),circle(5,_red,stroke='#FFFFFF',weight=2).at(x,y,'center'),label.at(tx+(8 if right else -8),pos,'left' if right else 'right')])
    return parts

def picture(file:str='',labels:list[str]=[],targets:list[list[float]]=[],crop:list[float]=[],caption:str='',overlay_file:str='',opacity:float=0.5,width:int=860,height:int=620,source_words:list[list[str]]=[],source_metrics:list[list[float]]=[],source_photos:list[list[str]]=[],source_ink:list[list[str]]=[],source_contours:list[list[float]]=[]):
    """Fit one whole asset by bare filename for exhibit, explanation or pair. Use 1740 by 760 px for large panels. Optional crop [left,top,right,bottom] and one [x,y] target per short label are fractions of original, within crop. Blank labels reserve space for later. Overlay accepts aligned same-aspect image with opacity 0–1. Caption describes the image, put credit on slide."""
    if not file:return _archive(source_words,source_metrics,source_photos,source_ink,source_contours)
    l,t,r,b=crop or [0,0,1,1]
    m=width*.204 if targets else 0
    H=height*(.85 if caption else 1)
    def fit(name):
        node=detail(name,crop,width-2*m,H) if crop else image(name,width-2*m,H)
        return node.at(width/2,H/2,'center')
    photo=fit(file)
    items=[photo]
    if overlay_file:items.append(translucent(fit(overlay_file),opacity))
    tips=[(photo.x+(x-l)*photo.w/(r-l),photo.y+(y-t)*photo.h/(b-t),s) for (x,y),s in zip(targets,labels)]
    items.extend(_leaders(tips,width,H,m))
    if caption:items.append(_copy(caption,width,height-H-4,38,align='center').at(width/2,height,'bottom'))
    return _frame(width,height,items)

def hand(curl:list[float]=[],spread:float=1.0,right_hand:bool=True,skin:str='#E7B48D',outline:str='#583829',finger_colors:list[str]=[],labels:list[str]=[],palm_label:str='',wrist_label:str='',focus:list[int]=[],width:int=860,height:int=620):
    """Palm facing viewer. Five curl fractions in thumb, index, middle, ring, little order (0 extended, 1 folded into palm). Same order for optional five hex finger_colors or blanks and short fingertip labels. Focus rings use zero-based digit indices. Spread 0–1 fans extended fingers. Palm and wrist stay registered. Mirrored left option. Stylized flexion, no precise joint measurements. Dimensions in px."""
    s=min(height/650,width*.59/500)
    def pt(x,y):return (width/2+(x-250)*s*(1 if right_hand else -1),height/2+(y-325)*s)
    def ink(coords,fill=None,weight=3.4,stroke=outline):
        return path([pt(*p) for p in coords],fill=fill,closed=bool(fill),stroke=stroke,weight=s*weight)
    def curve(coords):
        points=coords[:]
        for i in range(3):
            new=[points[0]]
            for p,q in zip(points,points[1:]):
                new.extend([(p[0]*a+q[0]*(1-a),p[1]*a+q[1]*(1-a)) for a in (.75,.25)])
            points=new+[points[-1]]
        return points
    # Separate palm silhouette, heel and skin folds.
    items=[ink(curve([(191,628),(192,555),(155,514),(122,453),(120,387),(154,337),(159,272),(212,264),(270,247),(347,261),(436,305),(442,405),(422,492),(385,550),(390,628)]),skin).named('Palm and wrist')]
    for p in [[(153,342),(230,363),(262,468),(229,516)],[(192,320),(250,346),(331,341),(403,321)],[(261,393),(333,359),(413,365)],[(215,548),(294,564),(364,549)]]:
        items.append(ink(curve(p),weight=2.6))
    tips=[]
    for i,(x,y,length,r,angle) in enumerate([(172,430,194,40,-46),(193,280,204,36,-11),(267,266,212,37,-1),(340,279,202,35,9),(406,316,174,31,17)]):
        f=(curl or [0]*5)[i]
        hue=(finger_colors[i] if i<len(finger_colors) else '') or skin
        theta=math.radians((angle*spread*(1-f)) if i else (-16-31*spread)*(1-f)+48*f)
        if i==0:
            projection=length*(1-.22*f)
        else:
            projection=length*math.cos(f*math.pi*.82)
        # Build a tapered digit in local coordinates with a curved distal end.
        d=max(1,abs(projection))
        direction=1 if projection>=0 else -1
        def local(a,b):
            return x+a*math.cos(theta)+direction*b*math.sin(theta),y+a*math.sin(theta)-direction*b*math.cos(theta)
        radius=r*.84
        arc=[local(radius*math.cos(j*math.pi/20),d+radius*math.sin(j*math.pi/20)) for j in range(21)]
        sides=[local(r,-8),local(.95*r,d*.48),local(.91*r,d*.76)]+arc+[local(-.91*r,d*.76),local(-.95*r,d*.48),local(-r,-8)]
        pieces=[ink(sides,hue,stroke=None),ink(sides)]
        if direction<0:
            pieces.append(ink([local(r*math.cos(j*math.pi/20),-8-r*math.sin(j*math.pi/20)) for j in range(21)],hue))
            pieces.append(ink(curve([local(r*a,d+radius*b) for a,b in [(-.59,-.62),(-.53,.42),(0,.72),(.53,.42),(.59,-.62),(0,-.84),(-.59,-.62)]]),'#F4D4BF',2))
        if d>r*2:
            for frac in ([.67] if i==0 else [.43,.75]):
                pieces.append(ink(curve([local(r*a,d*frac+b) for a,b in [(-.64,1),(-.15,-5),(.63,1)]]),weight=2))
        tip=pt(*local(0,d))
        if i in focus:pieces.append(circle(s*(r+7),None,stroke=_red,weight=5*s).at(*tip,'center'))
        items.append(group(*pieces).named(['Thumb','Index','Middle','Ring','Little'][i]))
        tips.append((*tip,labels[i] if i<len(labels) else ''))
    tips.extend([(*pt(293,470),palm_label),(*pt(245,585),wrist_label)])
    return _frame(width,height,items+_leaders(tips,width,height,width*.197))

def search_field(rows:int=6,columns:int=10,targets:list[int]=[13,37],feature:str='color',seed:int=3,reveal:bool=False,target:str='3',others:str='825679',width:int=860,height:int=620):
    """Find targets on a fixed jittered grid. Zero-based row-major indices. Feature color, shape, tilt, conjunction (red disks among blue disks and red squares), or text (single target character among others). Reveal circles every answer. Keep seed and dimensions in px fixed to compare conditions."""
    rng=random.Random(seed)
    dx=width/columns
    dy=height/rows
    r=min(dx,dy)*.201
    items=[]
    for i in range(rows*columns):
        x=dx*(i%columns+.5+rng.uniform(-.1,.1))
        y=dy*(i//columns+.5+rng.uniform(-.1,.1))
        switch=rng.random()<.5
        char=rng.choice(others)
        hit=i in targets
        hue=_red if (feature=='color' and hit) or (feature=='conjunction' and (hit or switch)) else _blue
        if feature=='text':obj=text(target if hit else char,2.6*r,font='Menlo')
        elif feature=='tilt':obj=rotated(rect(r*.45,2.4*r,_ink),40 if hit else 0)
        elif (feature=='shape' and not hit) or (feature=='conjunction' and not hit and switch):
            obj=rect(r*math.sqrt(math.pi),r*math.sqrt(math.pi),hue)
        else:obj=circle(r,hue)
        items.append(obj.at(x,y,'center').named('Target' if hit else 'Distractor'))
        if reveal and hit:items.append(circle(1.81*r,None,stroke=_ink,weight=3).at(x,y,'center'))
    return _frame(width,height,items)

def magnitude(values:list[float],encoding:str='area',unit:str='',reveal:bool=False,maximum:float=0.0,width:int=860,height:int=620):
    """Estimate 2–5 positive quantities by area of disks, length of bars, or gray level (encoding gray, integer 0–255 including zero). Common baseline for length. Reveal prints values with unit. Hold maximum fixed across trials, normally largest input. Dimensions in px."""
    step=width/len(values)
    d=min(height*.72,step*.81)
    items=[]
    for i,z in enumerate(values):
        ratio=z/(maximum or max(values) or 1)
        x=(i+.5)*step
        if encoding=='area':mark=circle(d*.5*math.sqrt(ratio),_gray).at(x,height*.43,'center')
        elif encoding=='gray':mark=rect(d,d,'#'+('%02X'%int(z))*3).at(x,height*.43,'center')
        else:mark=rect(d*.52,height*.72*ratio,_gray).at(x,height*.79,'bottom')
        items.append(mark)
        if reveal:items.append(_copy(str(z)+unit,step*.98,.15*height,45).at(x,height*.9,'center'))
    return _frame(width,height,items)

def sequence(tokens:list[str],chunks:list[int]=[],names:list[str]=[],hidden:list[int]=[],focus:list[int]=[],order:list[int]=[],width:int=860,height:int=620):
    """Study, group, mask or permute 2–16 short tokens on a fixed line. Zero-based original token indices for hidden, focus and complete order permutation. Chunks are consecutive group sizes summing to count, optional names cue each group. Equal slots and fixed baseline across calls. Dimensions in px."""
    items=[]
    step=width/len(tokens)
    for j,i in enumerate(order or range(len(tokens))):
        x=step*(j+.5)
        if i in hidden:items.append(line(x-step*.34,height*.51,x+step*.34,height*.51,_gray,3))
        else:items.append(_copy(tokens[i],.89*step,.29*height,145,_red if i in focus else _ink,True,'center').at(x,.43*height,'center'))
    j=0
    for i,n in enumerate(chunks):
        a,b=(j+.08)*step,(j+n-.08)*step
        y=height*.61
        items.append(path([(a,y-14),(a,y),(b,y),(b,y-14)],stroke=_blue,weight=4))
        if i<len(names):items.append(_copy(names[i],b-a,height*.22,44,_blue,False,'center').at((a+b)/2,y+12,'top'))
        j+=n
    return _frame(width,height,items)

def passage(lines:list[str],highlight:list[int]=[],terms:list[str]=[],notes:list[str]=[],code:bool=False,visible:int=-1,width:int=860,height:int=620):
    """Read an excerpt, program, proof or worked procedure. One string per logical line, up to 10. Zero-based highlight rows and literal terms mark relationships. Parallel short notes explain individual lines. Code preserves indentation without wrapping. Visible is prefix count, default all. Keep notes list with blanks for stable positioning. Pixels."""
    w=width*(.64 if notes else .99)
    step=min(height/len(lines),height*.27)
    size=min(61,step*.69)
    if code:size=min(size,w*.95/max(text(s,1,font='Menlo').w for s in lines))
    items=[]
    for i,s in enumerate(lines):
        if visible>=0 and i>=visible:continue
        y=height*.5+step*(i+.5-len(lines)/2)
        if i in highlight:items.append(rect(w,step*.95,'#FFE9AD').at(0,y,'left'))
        t=_copy(s,.96*w,.91*step,size,mono=code)
        if terms:
            pieces=re.split('('+'|'.join(re.escape(k) for k in terms)+')',s)
            styled=[run(k,color=_red if k in terms else _ink,bold=k in terms) for k in pieces]
            font='Menlo' if code else _font
            t=text(styled,min(size,.95*w/text(styled,1,font=font).w),font=font)
        items.append(t.at(.02*w,y,'left'))
        if i<len(notes) and notes[i]:
            items.append(_copy(notes[i],width-w-30,step*.91,37,_blue).at(w+26,y,'left'))
    return _frame(width,height,items)

def _select(values,focus,eligible,marked):
    ids=[i for i,z in enumerate(values) if z is not None and (not eligible or i in eligible)]
    if focus and ids:
        key=lambda i:abs(values[i]) if focus=='absolute' else values[i]
        best=key((min if focus=='min' else max)(ids,key=key))
        return {i for i in ids if key(i)==best}
    return set(marked)&set(ids)

def _format(values):
    places=max([max(0,-Decimal(str(v)).normalize().as_tuple().exponent) for v in values if v is not None]+[0])
    return lambda z:f'{z:.{places}f}' if z is not None else '—'

def _scale(values,a,b,limits):
    lo,hi=limits or [min(values),max(values)]
    if hi==lo:
        e=abs(lo)*.1 or 1
        lo-=e
        hi+=e
    base=10**math.floor(math.log10((hi-lo)/4))
    step=next(u*base for u in (1,2,2.5,5,10) if u*base>=(hi-lo)/4)
    low=math.floor(lo/step+1e-9)
    high=math.ceil(hi/step-1e-9)
    if not limits:lo,hi=low*step,high*step
    ticks=[float(Decimal(str(step))*i) for i in range(low,high+1) if lo-step*1e-8<=i*step<=hi+step*1e-8]
    return (lambda x:a+(b-a)*(x-lo)/(hi-lo)),ticks

def comparison(names:list[str],values:list[float],measure:str,unit:str='',reference:list[float]=[],denominators:list[float]=[],intervals:list[list[float]]=[],focus:str='',eligible:list[int]=[],marked:list[int]=[],limits:list[float]=[],width:int=860,height:int=620):
    """Compare 2–10 estimates, or signed differences values minus matched reference (percent becomes pp), or rates as percent from raw denominators (zero unavailable). Use one mode. Measure names outcome and conditions. Intervals [low,high] in displayed units. Focus min, max or absolute selects all tied displayed extremes among eligible zero-based rows, or specify marked indices. Limits [low,high] include zero across reveals. Pixels."""
    def D(z):return Decimal(str(z))
    if denominators:
        values=[100*D(a)/D(b) if b else None for a,b in zip(values,denominators)]
        unit='%'
    elif reference:
        values=[float(D(a)-D(b)) for a,b in zip(values,reference)]
        if unit=='%':unit=' pp'
    hit=_select(values,focus,eligible,marked)
    if denominators:
        digits=1
        active=[z for z in values if z is not None]
        while len(set(round(z,digits) for z in active))<len(set(active)) and digits<12:digits+=1
        values=[float(round(z,digits)) if z is not None else None for z in values]
    fmt=_format(values)
    readings=[('+' if reference and v>0 else '')+fmt(v)+(unit if v is not None else '') for v in values]
    pad=min(width*.28,max(text(s,33,font=_font,bold=True).w for s in readings)+20)
    left=width*.31
    right=width-pad-20
    X,ticks=_scale([0]+[v for v in values if v is not None]+[a for pair in intervals for a in pair],left,right,limits)
    items=[_copy(measure,width,.105*height,43,_ink,True)]
    top=height*.145
    step=(height-top)/len(names)
    items.append(line(X(0),top,X(0),height,_gray,2))
    for i,(s,v,label) in enumerate(zip(names,values,readings)):
        y=top+(i+.5)*step
        color=_red if i in hit else _blue
        items.append(_copy(s,left-21,step*.9,39,_ink,i in hit,'right').at(left-18,y,'right'))
        a=b=X(v or 0)
        if v is not None:
            if intervals:
                a,b=map(X,intervals[i])
                items.append(line(a,y,b,y,color,4))
                for p in [a,b]:items.append(line(p,y-9,p,y+9,color,3))
            else:items.append(line(X(0),y,X(v),y,color,6))
            items.append(circle(9,color).at(X(v),y,'center'))
            if i in hit:items.append(circle(15,None,stroke=_ink,weight=3).at(X(v),y,'center'))
        if v is not None and v<0 and b<X(0):
            items.append(_copy(label,pad-9,step*.83,34,color,i in hit).at(max(X(0),b+12)+8,y,'left'))
        else:items.append(_copy(label,pad,step*.83,34,color,i in hit).at(b+18,y,'left'))
    return _frame(width,height,items)

def matrix(rows:list[str],columns:list[str],values:list[list[float]],unit:str='',normalize:str='',missing:list[list[int]]=[],focus:str='',eligible:list[list[int]]=[],marked:list[list[int]]=[],width:int=860,height:int=620):
    """Compare numeric cells on a common shade scale. Normalize nonnegative counts by row or column for percentages, otherwise leave blank. Missing [row,col] pairs and zero-total rates show dashes. Focus min or max within optional eligible cells, all ties outlined. Alternatively mark particular cells. Zero-based indices. Up to 7 by 7 at default pixel size."""
    R,C=len(rows),len(columns)
    vals=[None if [r,c] in missing else values[r][c] for r in range(R) for c in range(C)]
    if normalize:
        totals=[sum(Decimal(str(z)) for j,z in enumerate(vals) if z is not None and (j//C==i//C if normalize=='row' else j%C==i%C)) for i in range(R*C)]
        vals=[Decimal(str(z))*100/t if t and z is not None else None for z,t in zip(vals,totals)]
        unit='%'
    def ids(coords):return [r*C+c for r,c in coords]
    hit=_select(vals,focus,ids(eligible),ids(marked))
    nums=[float(z) for z in vals if z is not None]+[0]
    lo,hi=min(nums),max(nums)
    digits=1
    while normalize and len(set(round(z,digits) for z in vals if z is not None))<len(set(vals)-{None}) and digits<12:digits+=1
    shown=[round(z,digits) if normalize and z is not None else z for z in vals]
    fmt=_format(shown)
    left=width*.251
    top=height*.18
    dx,dy=(width-left)/C,(height-top)/R
    items=[]
    for c,s in enumerate(columns):items.append(_copy(s,dx*.96,top-8,36,_ink,True,'center').at(left+(c+.5)*dx,top-6,'bottom'))
    for r,s in enumerate(rows):items.append(_copy(s,left-14,dy*.95,36,_ink,False,'right').at(left-10,top+(r+.5)*dy,'right'))
    for i,z in enumerate(shown):
        y,x=top+(i//C+.5)*dy,left+(i%C+.5)*dx
        a=(float(vals[i])-lo)/(hi-lo or 1) if z is not None else 0
        color='#'+''.join('%02X'%round(u*(1-a)+v*a) for u,v in zip((242,246,249),(18,73,119)))
        items.append(rect(dx-4,dy-4,color if z is not None else '#FFFFFF',stroke=_ink if i in hit else None,weight=4).at(x,y,'center'))
        if i in hit:items.append(rect(dx-13,dy-13,None,stroke='#FFFFFF',weight=2).at(x,y,'center'))
        items.append(_copy(fmt(z)+(unit if z is not None else ''),dx-17,dy-14,36,'#FFFFFF' if a>.61 else _ink,i in hit).at(x,y,'center'))
    return _frame(width,height,items)

def observations(x:list[float],y:list[float],x_axis:str,y_axis:str,ordered:bool=False,labels:list[str]=[],focus:str='',marked:list[int]=[],eligible:list[int]=[],x_limits:list[float]=[],y_limits:list[float]=[],visible:int=-1,width:int=860,height:int=620):
    """Plot paired measurements. Axis titles include units. Connect only for ordered trajectories in input order. Optional sparse parallel labels, focus min or max y including ties within eligible indices, or mark zero-based points. Visible prefix keeps full scales. Limits are [low, high]. Pixels."""
    X,xt=_scale(x,width*.155,width*.922,x_limits)
    Y,yt=_scale(y,height*.784,height*.18,y_limits)
    hit=_select(y,focus,eligible,marked)
    items=[_copy(y_axis,width,.09*height,38,_ink,True),_copy(x_axis,width,.092*height,38,_ink,True).at(.53*width,height,'bottom')]
    for z in xt:
        items.append(_copy(_format(xt)(z),width*.146,height*.079,31).at(X(z),height*.816,'top'))
    for z in yt:
        items.extend([_copy(_format(yt)(z),width*.128,height*.08,31).at(width*.128,Y(z),'right'),line(width*.15,Y(z),width*.93,Y(z),_light,1.5)])
    pts=[(X(a),Y(b)) for a,b in zip(x,y)]
    if ordered and len(pts)>1 and visible not in (0,1):items.append(path(pts[:visible if visible>=0 else len(x)],stroke=_blue,weight=4))
    placed=[]
    for i,(u,v) in enumerate(pts):
        show=visible<0 or i<visible
        if show:
            items.append(circle(8 if i in hit else 6,_red if i in hit else _blue).at(u,v,'center'))
            if i in hit:items.append(circle(14,None,stroke=_ink,weight=3).at(u,v,'center'))
        if i<len(labels) and labels[i]:
            t=_copy(labels[i],width*.195,height*.105,30,_ink,True,'center')
            opts=[]
            for dy in [-1,1,-2,2,-3,3]:
                s=t.at(max(t.w/2+width*.14,min(width-t.w/2,u)),v+dy*(t.h/2+18),'center')
                if s.y<height*.09 or s.y+s.h>height*.8:continue
                score=sum(s.x-11<a<s.x+s.w+11 and s.y-12<b<s.y+s.h+12 for a,b in pts)
                score+=sum(s.x<q.x+q.w and s.x+s.w>q.x and s.y<q.y+q.h and s.y+s.h>q.y for q in placed)
                opts.append((score,s))
            s=min(opts,key=lambda a:a[0])[1]
            placed.append(s)
            if show:items.extend([line(u,v,s.x+s.w/2,s.y+(s.h if s.y<v else 0),_gray,1.5),s])
    return _frame(width,height,items)

def distribution(groups:list[str],samples:list[list[float]],axis:str,show_median:bool=False,focus:str='',eligible:list[int]=[],limits:list[float]=[],width:int=860,height:int=620):
    """Compare 1–5 small raw samples on one horizontal scale. Axis names units. Stack nearby dots, optionally draw median ticks. Focus min or max raw observation over eligible zero-based group indices, all ties. Limits [low, high] for comparisons. Pixels."""
    vals=[z for g in samples for z in g]
    X,ticks=_scale(vals or [0],.285*width,.94*width,limits)
    chosen=_select(vals,focus,[i for i,g in enumerate([k for k,row in enumerate(samples) for z in row]) if g in eligible],[])
    items=[_copy(axis,width,height*.095,39,_ink,True).at(width*.5,height,'bottom')]
    for z in ticks:
        items.extend([line(X(z),15,X(z),height*.79,_light,1.5),_copy(_format(ticks)(z),width*.135,height*.09,32).at(X(z),height*.8,'top')])
    dy=height*.79/len(groups)
    n=0
    for j,(name,g) in enumerate(zip(groups,samples)):
        y=(j+.5)*dy
        items.append(_copy(name,width*.24,dy*.9,39,_ink,False,'right').at(width*.24,y,'right'))
        if not g:items.append(text('—',32).at(width*.31,y,'left'))
        if g and show_median:items.append(line(X(median(g)),y-dy*.37,X(median(g)),y+dy*.37,_ink,4))
        radius=10
        while True:
            lanes=[]
            coords=[]
            for i,z in sorted(enumerate(g),key=lambda a:a[1]):
                lane=next((k for k,l in enumerate(lanes) if X(z)-l>=2.25*radius),len(lanes))
                if lane==len(lanes):lanes.append(0)
                lanes[lane]=X(z)
                coords.append((i,X(z),lane))
            if len(lanes)*radius*2.25<=dy*.85:break
            radius*=.87
        for i,x,k in coords:
            cy=y+(k-(len(lanes)-1)/2)*radius*2.25
            items.append(circle(radius,_red if n+i in chosen else _blue,stroke=_ink if n+i in chosen else '#FFFFFF',weight=2).at(x,cy,'center'))
        n+=len(g)
    return _frame(width,height,items)

def links(names:list[str],edges:list[list[int]],route:list[int]=[],directed:bool=True,edge_labels:list[str]=[],inactive:list[int]=[],focus:int=-1,width:int=860,height:int=620):
    """Trace navigation or signal flow between 2–8 entities in fixed circular order. Edges [from,to] use zero-based indices, no loops. Optional very short edge_labels at midpoints, route is successive node indices to trace, focus selects current node. Inactive lists edge indices to hide. Keep crossings sparse. Pixels."""
    n=len(names)
    positions=[(width*(.5-.37*math.cos(i*math.tau/n)),height*(.5-.365*math.sin(i*math.tau/n))) for i in range(n)]
    items=[]
    labels=[]
    for j,(a,b) in enumerate(edges):
        if j in inactive:continue
        x,y=positions[a]
        u,v=positions[b]
        selected=any((a,b)==(r,s) or (not directed and (b,a)==(r,s)) for r,s in zip(route,route[1:]))
        c=_red if selected else _gray
        thickness=6 if selected else 2.8
        d=max(abs(x-u)/(.116*width),abs(y-v)/(.071*height))
        end=u+(x-u)/d,v+(y-v)/d
        items.append(_pointer((x,y),end,c,thickness) if directed else line(x,y,u,v,c,thickness))
        if j<len(edge_labels) and edge_labels[j]:
            t=_copy(edge_labels[j],width*.154,height*.103,30,c,selected,'center')
            labels.append(group(rect(t.w+9,t.h,'#FFFFFF').at(0,0,'center'),t.at(0,0,'center')).at((x+u)/2,(y+v)/2,'center'))
    for i,(x,y) in enumerate(positions):
        items.append(rect(width*.224,height*.134,'#FFF0D7' if i==focus else '#FFFFFF',stroke=_red if i in route or i==focus else _ink,weight=5 if i==focus else 2).at(x,y,'center'))
        items.append(_copy(names[i],width*.21,height*.119,40,_ink,True,'center').at(x,y,'center'))
    return _frame(width,height,items+labels)

def trace(stages:list[str],variables:list[str],states:list[list[str]],through:int=-1,highlight_changes:bool=True,focus:list[list[int]]=[],width:int=860,height:int=620):
    """Track the same variables, objects or memory contents across 2–7 ordered stages. States are rows per variable with one short value per stage. Through is visible stage count, -1 for all. Changed values compared to previous stage appear in red bold. Optional [variable,stage] zero-based focus boxes. Pixels."""
    dx=width*.765/len(stages)
    dy=height*.78/len(variables)
    left=width*.235
    items=[_pointer((left,height*.176),(width-2,height*.176),_ink,3)]
    for i,name in enumerate(variables):
        y=height*.21+(i+.5)*dy
        items.append(_copy(name,left-16,dy*.88,38,_ink,True,'right').at(left-12,y,'right'))
    for j,s in enumerate(stages):
        x=left+(j+.5)*dx
        items.append(_copy(s,dx*.95,.144*height,38,_ink,True,'center').at(x,height*.14,'bottom'))
        items.append(line(x,height*.16,x,height*.193,_ink,3))
        if through>=0 and j>=through:continue
        for i,row in enumerate(states):
            changed=highlight_changes and j>0 and row[j]!=row[j-1]
            y=height*.21+(i+.5)*dy
            if [i,j] in focus:items.append(rect(dx*.95,dy*.82,None,stroke=_blue,weight=3).at(x,y,'center'))
            items.append(_copy(row[j],dx*.88,dy*.74,39,_red if changed else _ink,changed,'center').at(x,y,'center'))
    return _frame(width,height,items)
