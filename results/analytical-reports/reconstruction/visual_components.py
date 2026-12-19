import math
import statistics
import re
from functools import lru_cache
from slidekit import group,rect,text,run,path,circle,image,line
from slidekit.transforms import rotated,translucent,detail

_I='#153D40'
_A='#007887'
_B='#BB492C'
_G='#566A73'
_L='#D2DFDF'
_P=['#087B85','#AF472A','#474682','#9B7117','#468452','#733868']

@lru_cache(maxsize=20000)
def _width(s,b=False):
    return text(s,20,bold=b).w/20

def _wrap(t,w,z,b):
    lines=[]
    for part in str(t).split('\n'):
        s=''
        for word in part.split():
            if s and _width(s+' '+word,b)*z>w:
                lines.append(s)
                s=''
            s=(s+' '+word).strip()
        lines.append(s)
    return '\n'.join(lines)

def _t(t,w,h,z=24,b=False,c=_I,a='left'):
    while True:
        v=_wrap(t,w,z,b)
        if z<5 or ((1+v.count('\n'))*1.22*z<=h and _width(v,b)*z<=w):break
        z*=.94
    return text(v,z,color=c,bold=b,width=w,align=a)

def _frame(w,h):
    return [rect(w,h,None)]

def _archive_text(rows,w,h,anchor,kind):
    pars=[]
    for e in rows:
        if e[0]=='para':
            pars.append([e,[]])
        elif e[0]=='break':pars[-1][1].append(('\n',None))
        else:
            for token in re.findall(r'\n|[^\s]+[ \t]*|[ \t]+',e[1]):
                pars[-1][1].append((token,e))
    def compose(scale):
        results=[]
        cy=0
        for p,words in pars:
            _,al,mark,indent,gap=p
            align={'ctr':'center','r':'right'}.get(al,'left')
            off=max(0,min(float(indent),w*.38)) if mark else 0
            width=max(1,w-off)
            if cy:cy+=float(gap)*scale
            lines=[[]]
            length=0
            if not words:
                cy+=12*scale
                continue
            for word,style in words:
                if style is None or word=='\n':
                    lines.append([])
                    length=0
                    continue
                sz=max(.1,float(style[2]))*scale
                ratio=.83 if 'Narrow' in style[3] else .958 if 'Arial' not in style[3] else 1
                ww=(_width(word,style[5]=='1')-.06)*sz*ratio
                if length and ww+length>width+sz*.24:
                    lines.append([])
                    length=0
                lines[-1].append((word,style,sz))
                length+=ww
            for j,linewords in enumerate(lines):
                if not linewords:cy+=12*scale;continue
                _,base,sz=max(linewords,key=lambda q:q[2])
                parts=[run(word,color=f[4],bold=f[5]=='1',italic=f[6]=='1') for word,f,_ in linewords]
                if mark and j==0:results.append(text(mark,sz,color=base[4]).at(max(0,off-sz),cy))
                results.append(text(parts,sz,font=base[3] or 'Arial',width=width,align=align).at(off,cy))
                cy+=1.18*sz
        return results,cy
    items,total=compose(1)
    if total>h*1.1 and h>5 and (len(items)>1 or kind=='cell') and anchor!='b':
        items,total=compose(max(.62,(h/total)**.68))
    dy=(h-total)*{'ctr':.5,'b':1}.get(anchor,0)
    return [q.move(0,dy) for q in items]

def _archive_chart(entries,style,w,h):
    typ,orient,mode,title=style
    a=[]
    series=[]
    for e in entries:
        if e[0]=='series':series.append([e[1],e[2] or _A,[]])
        else:
            try:series[-1][2].append((e[1],float(e[2])))
            except ValueError:pass
    series=[r for r in series if r[2]]
    if not series:return []
    top=h*.15 if title else h*.06
    if title:a.append(_t(title,w,h*.13,16,True,a='center'))
    if typ in ('pieChart','doughnutChart'):
        vals=series[0][2]
        total=sum(abs(v) for _,v in vals) or 1
        angle=-math.pi/2
        cx,cy,r=w*.5,h*.48,min(w,h)*.34
        for i,(label,v) in enumerate(vals):
            end=angle+math.tau*abs(v)/total
            pts=[(cx+r*math.cos(angle+(end-angle)*k/40),cy+r*math.sin(angle+(end-angle)*k/40)) for k in range(41)]
            a.append(path([(cx,cy)]+pts,closed=True,stroke=None,fill=_P[i%6] if i==0 or len(vals)>2 else _L))
            angle=end
        if typ=='doughnutChart':a.append(circle(r*.56,'#FFFFFF').at(cx,cy,'center'))
        a.append(_t(str(round(vals[0][1]/total*100,1))+'%',w,h*.2,15,True,a='center').at(cx,cy,'center'))
        return a
    cats=list(dict.fromkeys(k for _,_,vs in series for k,v in vs))
    vs=[v for _,_,vals in series for k,v in vals]
    lo=min(0,min(vs));hi=max(0,max(vs))
    stack='tacked' in mode
    if stack:hi=max(sum(dict(t).get(k,0) for _,_,t in series) for k in cats)
    n=len(series)
    dx=w*.94/len(cats)
    if n>1:top+=h*.1
    dy=(h*.81-top)/(hi-lo or 1)
    base=h*.81+lo*dy
    for i,k in enumerate(cats):
        x=.03*w+i*dx
        a.append(_t(k,dx,h*.18,11,a='center').at(x,h*.82))
    totals=[0]*len(cats)
    for j,(name,col,values) in enumerate(series):
        pts=[]
        if n>1:a.append(_t(name,w/n,h*.09,12,True,col,'center').at(j*w/n,top-h*.1))
        for k,v in values:
            i=cats.index(k)
            x=.03*w+(i+.5)*dx
            y=base-(v+totals[i])*dy
            if 'bar' in typ:
                bw=dx*.78/(1 if stack else n)
                x=x if stack else x+(j-(n-1)*.5)*bw
                if v:a.append(rect(bw,max(.1,abs(v*dy)),col).at(x,min(y,y+v*dy),'top'))
                if stack:totals[i]+=v
            else:
                pts.append((x,y))
                a.append(circle(2.5,col).at(x,y,'center'))
            if not stack and len(cats)*n<26:
                a.append(_t(f'{v:g}',dx/n,h*.09,11,True,col,'center').at(x,y,'bottom'))
        if len(pts)>1 and typ!='scatterChart':a.append(path(pts,stroke=col))
    return a

def _original(records,width,height):
    a=[]
    stream=iter(records)
    for e in stream:
        kind=e[0]
        if kind=='chart':
            x,y,w,h=map(float,e[1:5])
            rows=list(iter(lambda:next(stream),['end']))
            a.extend(t.move(x,y) for t in _archive_chart(rows,e[5:],w,h))
            continue
        x,y,w,h,angle=map(float,e[1:6])
        args=e[6:]
        if kind=='text':
            rows=list(iter(lambda:next(stream),['end']))
            for t in _archive_text(rows,w,h,*args):
                dx,dy=t.x+t.w/2-w/2,t.y+t.h/2-h/2
                co,si=math.cos(math.radians(angle)),math.sin(math.radians(angle))
                if angle:t=rotated(t,angle)
                a.append(t.at(x+w/2+dx*co-dy*si,y+h/2+dx*si+dy*co,'center'))
            continue
        if kind=='pic':
            file=args[0]
            l,t,r,b,opacity=map(float,args[1:])
            l,t,r,b=map(lambda v:max(0,v),(l,t,r,b))
            obj=detail(file,[l,t,1-r,1-b],w,h) if 0<sum([l,t,r,b]) and l+r<1 and t+b<1 else image(file,w,h)
            if opacity<1:obj=translucent(obj,max(0,opacity))
        elif kind=='line':
            fh,fv,col,weight=args
            if fh=='1':x+=w;w=-w
            if fv=='1':y+=h;h=-h
            a.append(line(x,y,x+w,y+h,col,float(weight)))
            continue
        else:
            fill,stroke,weight=args
            kw=dict(fill=fill or None,stroke=stroke or None,weight=float(weight))
            if kind=='ellipse':
                obj=path([(w/2*math.cos(i*math.pi/24),h/2*math.sin(i*math.pi/24)) for i in range(48)],closed=True,**kw)
            elif kind in ['rightArrow','downArrow']:
                if kind=='downArrow':w,h=h,w;angle+=90;x,y=x+(h-w)/2,y+(w-h)/2
                obj=path([(0,h/4),(.65*w,h/4),(.65*w,0),(w,h/2),(.65*w,h),(.65*w,h*.75),(0,h*.75)],closed=True,**kw)
            else:obj=rect(max(w,.05),max(h,.05),**kw)
        if angle:obj=rotated(obj,angle)
        a.append(obj.at(x+w*.5,y+h*.5,'center'))
    return a or _frame(width,height)

def _fmt(vals,unit='',signed=False):
    n=0
    while n<9 and any(abs(v-round(v,n))>1e-9 for v in vals):n+=1
    if n>3:
        n=3
        while n<9 and len({round(v,n) for v in vals})<len(set(vals)):n+=1
    suffix=unit if unit in ('%','°','') else ' '+unit
    return lambda v:('+' if signed and v>0 else '')+f'{v:,.{n}f}'+suffix

def _select(names,values,focus,eligible):
    ok=[v for k,v in zip(names,values) if not eligible or k in eligible]
    if focus in ('max','min','absolute') and ok:
        fn=abs if focus=='absolute' else float
        val=(min if focus=='min' else max)(map(fn,ok))
        return {i for i,(k,v) in enumerate(zip(names,values)) if (not eligible or k in eligible) and math.isclose(fn(v),val,rel_tol=1e-12,abs_tol=1e-13)}
    return {i for i,k in enumerate(names) if focus and k==focus}

def _domain(vals,limits):
    if len(limits)==2:return limits
    l,r=min(vals),max(vals)
    if l==r:return l-1,r+1
    d=(r-l)*.06
    return l-d,r+d

def _lin(domain,left,right):
    lo,hi=domain
    return lambda value:left+(right-left)*(value-lo)/(hi-lo)

def _dot(x,y,r=6,col=_A,focus=False):
    return circle(r+int(focus),col,stroke=_I if focus else '#FFFFFF',weight=3 if focus else 1).at(x,y,'center')

def estimates(groups:list[str],values:list[float],measure:str,unit:str='',reference:list[float]=[],mode:str='level',lower:list[float]=[],upper:list[float]=[],focus:str='',eligible:list[str]=[],notes:list[str]=[],limits:list[float]=[],show_reference_only:bool=False,width:int=744,height:int=490):
    """Compare 2–9 named estimates on one horizontal scale. Measure names the quantity and period. Level shows values and optional lower/upper bounds or open reference dots. Difference subtracts reference (percentage points for %), relative shows percent change from positive reference. Focus a group or max, min, absolute on the displayed measure among eligible names, including ties. Optional notes align by group. Supply complete lists, increasing limits including zero, and use show_reference_only for a registered baseline reveal in level mode. Width 1152 fills exhibit."""
    vals=values
    if mode=='difference':
        vals=[v-u for v,u in zip(values,reference)]
        if unit=='%':unit='pp'
    elif mode=='relative':
        vals=[100*(v-u)/u for v,u in zip(values,reference)]
        unit='%'
    compare=mode=='level' and reference
    fmt=_fmt(vals+(reference if compare else []),unit,mode!='level')
    span=_domain(vals+[0]+(reference+lower+upper if mode=='level' else []),limits)
    a=_frame(width,height)
    left=width*.25
    end=width*(.72 if notes else 1)
    margin=min((end-left)*.26,max(50,max(_width(fmt(v),True)*18 for v in vals)+7))
    xx=_lin(span,left+margin*(min(vals)<0 or bool(compare or lower)),end-margin)
    top=56
    step=(height-top)/len(groups)
    a.append(_t(measure,width,44,24,True))
    a.append(line(xx(0),top,xx(0),height,_G,1.4))
    chosen=_select(groups,vals,focus,eligible)
    for i,(label,v) in enumerate(zip(groups,vals)):
        y=top+(i+.5)*step
        hot=i in chosen and not show_reference_only
        col=_B if hot else _A
        a.append(_t(label,left-16,step*.91,21,hot,_I,'right').at(left-14,y,'right'))
        if notes and notes[i]:a.append(_t(notes[i],width-end-12,step*.95,18,hot,_I).at(end+12,y,'left'))
        if compare:
            x0=xx(reference[i])
            if not show_reference_only:a.append(line(x0,y,xx(v),y,_G,3))
            a.append(_dot(x0,y,10,'#FFFFFF',True))
        elif lower and upper and mode=='level':
            a.append(line(xx(lower[i]),y,xx(upper[i]),y,col,3))
            for u in [lower[i],upper[i]]:a.append(line(xx(u),y-6,xx(u),y+6,col,2))
        else:
            a.append(line(xx(0),y,xx(v),y,col,min(18,.34*step)))
        if show_reference_only and compare:continue
        a.append(_dot(xx(v),y,6,col,hot).named(label))
        side='right' if v<0 else 'left'
        x=xx(v)+(-11 if v<0 else 11)
        if lower and upper or compare:
            x=xx(v)
            y-=min(20,step*.27)
            side='center'
        a.append(_t(fmt(v),margin,min(26,step*.45),19,True,col,{'left':'left','right':'right','center':'center'}[side]).at(x,y,side))
    return group(*a)

def cross_tab(rows:list[str],columns:list[str],observations:list[list[float]],unit:str='',basis:str='raw',focus:str='',focus_row:str='',focus_column:str='',missing:list[list[bool]]=[],reveal:int=0,width:int=744,height:int=490):
    """Display a 2–9 by 2–7 matrix with exact cell labels and one color scale. Supply raw values or nonnegative counts with basis row or column for shares in %. True missing cells and empty denominators show dashes. Focus max, min or absolute within optional named row and/or column, or specify just row and column for one cell. Reveal the first n columns (0 all), preserving final scale and position."""
    data={}
    for i,r in enumerate(observations):
        for j,v in enumerate(r):
            if not missing or not missing[i][j]:data[i,j]=v
    if basis in ('row','column'):
        k=int(basis=='column')
        den={p:sum(t for q,t in data.items() if p[k]==q[k]) for p in data}
        data={p:100*v/den[p] for p,v in data.items() if den[p]}
        unit='%'
    pool=[p for p in data if (not focus_row or rows[p[0]]==focus_row) and (not focus_column or columns[p[1]]==focus_column)]
    selected={pool[i] for i in _select(['']*len(pool),[data[p] for p in pool],focus,[])} if focus else set(pool) if focus_row or focus_column else set()
    fmt=_fmt(list(data.values()),unit)
    a=_frame(width,height)
    dx=width*.73/len(columns)
    dy=(height-74)/len(rows)
    mag=max(map(abs,data.values()),default=0) or 1
    for j,label in enumerate(columns):
        x=width*.27+j*dx
        a.append(_t(label,dx-7,68,19,True,_I,'center').at(x+dx/2,66,'bottom'))
        for i,r in enumerate(rows):
            y=74+i*dy
            if not j:a.append(_t(r,x-12,dy-3,20,False,_I,'right').at(x-12,y+dy/2,'right'))
            if reveal and j>=reveal:continue
            v=data.get((i,j))
            ratio=abs(v or 0)/mag
            base=(14,100,108) if (v or 0)>=0 else (175,65,34)
            color='#'+''.join('%02X'%round(247*(1-ratio)+c*ratio) for c in base)
            hot=(i,j) in selected
            a.append(rect(dx-5,dy-5,color,stroke=_I if hot else None,weight=4).at(x+2.5,y+2.5).named(r+' / '+label))
            a.append(_t('—' if v is None else fmt(v),dx-10,dy-8,22,hot,'#FFFFFF' if ratio>.62 else _I,'center').at(x+dx/2,y+dy/2,'center'))
    return group(*a)

def samples(groups:list[str],observations:list[list[float]],measure:str,unit:str='',focus:str='',eligible:list[str]=[],limits:list[float]=[],show_summary:bool=True,width:int=744,height:int=490):
    """Compare raw samples in 1–6 groups of 2–60. Each dot is one observation, stacked for nearby values. Optional thick segments are inclusive quartiles and labeled bars are medians. Focus a group, max or min median within eligible groups. Measure explains what was observed. Set limits for registration. No density assumption."""
    data=sum(observations,[])
    med=[statistics.median(v) for v in observations]
    fmt=_fmt(med+data,unit)
    chosen=_select(groups,med,focus,eligible)
    a=_frame(width,height)
    xx=_lin(_domain(data,limits),width*.29,width-54)
    step=(height-86)/len(groups)
    a.append(_t(measure,width,43,24,True))
    for val in set((min(data),max(data))):
        a.extend([line(xx(val),50,xx(val),height-32,_L,1),_t(fmt(val),104,30,17,a='center').at(xx(val),height,'bottom')])
    for i,(name,vs) in enumerate(zip(groups,observations)):
        y=50+step*i
        hot=i in chosen
        c=_B if hot else _A
        a.append(_t(name,width*.245,step-5,20,hot).at(0,y+step/2,'left'))
        a.append(line(width*.27,y+step-2,width-20,y+step-2,_L,1))
        q1,m,q3=statistics.quantiles(vs,n=4,method='inclusive')
        points=[]
        for r in [5,4,3,2,1.3]:
            points=[]
            for x in sorted(map(xx,vs)):
                layer=0
                while any(abs(x-u)<r*2.1 and layer==k for u,k in points):layer+=1
                points.append((x,layer))
            if (max(k for _,k in points)+1)*r*2.1<step-34:break
        for x,k in points:
            a.append(_dot(x,y+step-18-k*min(2.1*r,(step-34)/(1+max(t for _,t in points))),r,c))
        if show_summary:
            a.extend([line(xx(q1),y+step-6,xx(q3),y+step-6,c,6),line(xx(m),y+step-14,xx(m),y+step-1,_I,4),_t(fmt(m),100,25,18,True,c,'center').at(xx(m),y,'top')])
    return group(*a)

def _ticks(l,r):
    d=(r-l)/4
    s=10**math.floor(math.log10(d))
    step=next(m*s for m in (1,2,2.5,5,10) if m*s>=d)
    return [i*step for i in range(math.ceil(l/step),math.floor(r/step)+1)]

def association(x:list[float],y:list[float],x_measure:str,y_measure:str,names:list[str]=[],focus:str='',eligible:list[str]=[],statistic:str='y',ordered:bool=False,through:int=0,x_limits:list[float]=[],y_limits:list[float]=[],trend:bool=False,width:int=744,height:int=490):
    """Show two numeric measurements per case or one ordered trajectory. Include units in axis names. Optional names label focused observations. Focus a name, max, min or absolute among eligible names by statistic x, y, change (adjacent y), rate (change per x) or residual (from linear fit). Ordered joins in input order, through n reveals first n on final axes (0 all). Trend adds least squares fit to visible cases. Use increasing fixed limits to compare scenarios."""
    a=_frame(width,height)
    xd=_domain(x,x_limits);yd=_domain(y,y_limits)
    xx=_lin(xd,92,width-28)
    yy=_lin(yd,height-78,52)
    a.extend([_t(y_measure,width,40,22,True),_t(x_measure,width,40,21,True,a='center').at(width/2,height,'bottom')])
    for v in _ticks(*xd):
        a.append(_t(f'{v:g}',88,28,17,a='center').at(min(width-44,xx(v)),height-69,'top'))
    for v in _ticks(*yd):
        a.extend([line(85,yy(v),width-14,yy(v),_L,1),_t(f'{v:g}',76,28,17,a='right').at(76,yy(v),'right')])
    n=through or len(x)
    slope=0
    if len(set(x[:n]))>1:
        slope,inter=statistics.linear_regression(x[:n],y[:n])
    else:inter=statistics.mean(y[:n])
    if trend and len(set(x[:n]))>1:
        lo,hi=min(x[:n]),max(x[:n])
        if slope:
            p,q=sorted((v-inter)/slope for v in yd)
            lo=max(lo,p);hi=min(hi,q)
        a.append(line(xx(lo),yy(inter+slope*lo),xx(hi),yy(inter+slope*hi),_G,2))
    marks=[(xx(u),yy(v)) for u,v in zip(x[:n],y[:n])]
    if ordered and len(marks)>1:a.append(path(marks,stroke=_A,weight=3))
    delta=statistic in ('change','rate')
    ix=[i for i in range(int(delta),n) if statistic!='rate' or x[i]!=x[i-1]]
    labels=names or ['']*len(x)
    def metric(i):
        if statistic=='x':return x[i]
        if statistic=='residual':return y[i]-slope*x[i]-inter
        if delta:return (y[i]-y[i-1])/((x[i]-x[i-1]) if statistic=='rate' else 1)
        return y[i]
    chosen={ix[j] for j in _select([labels[i] for i in ix],[metric(i) for i in ix],focus,eligible)}
    occupied=[]
    for i,(u,v) in enumerate(marks):
        if i not in chosen:a.append(_dot(u,v,5))
    for i in sorted(chosen):
        u,v=marks[i]
        if delta:a.append(line(*marks[i-1],u,v,_B,5))
        a.append(_dot(u,v,7,_B,True))
        label=(labels[i]+'  '+_fmt([metric(k) for k in ix],signed=delta)(metric(i))).strip()
        tx=u-150 if u>width*.7 else u+14
        ty=min(max(46,v-28),height-110)
        for candidate in [ty]+[46+28*j for j in range(int((height-140)/28))]:
            if all(abs(tx-p)>138 or abs(candidate-q)>26 for p,q in occupied) and all(not (tx-5<mx<tx+139 and candidate-4<my<candidate+29) for mx,my in marks):
                ty=candidate;break
        occupied.append((tx,ty))
        a.extend([line(u,v,tx if tx>u else tx+135,ty+12,_B,1),_t(label,135,25,17,True,_B,'left' if tx>u else 'right').at(tx,ty)])
    return group(*a)

def transfers(origins:list[str],destinations:list[str],amounts:list[list[float]],unit:str='',focus_origin:str='',focus_destination:str='',extreme:str='',basis:str='amount',show_flows:bool=True,width:int=744,height:int=490):
    """Trace a cohort, resource or material through a change. Give 1–6 sources and outcomes with a nonnegative matrix of transfers (include losses as an outcome). Both margins and ribbons share one quantity scale. Select by either or both endpoints, optionally max or min positive link overall or within selection by amount or origin share (basis share). Emphasized links carry values. Hide flows to present margins first."""
    a=_frame(width,height)
    l=[sum(r) for r in amounts]
    r=[sum(c) for c in zip(*amounts)]
    fmt=_fmt(l+r+sum(amounts,[]),unit)
    scale=(height-max(len(l),len(r))*35)/(sum(l) or 1)
    x1=width*.245;x2=width*.755
    def stacks(labels,totals,x,left):
        y=0
        ys=[]
        gap=(height-sum(totals)*scale)/len(labels)
        for name,value in zip(labels,totals):
            y+=gap/2
            ys.append(y)
            if value:a.append(rect(10,value*scale,_I).at(x-5,y).named(name))
            a.append(_t(name+'\n'+fmt(value),x1-16,value*scale+gap-4,19,True,_I,'right' if left else 'left').at(x+(-12 if left else 12),y+value*scale/2,'right' if left else 'left'))
            y+=value*scale+gap/2
        return ys
    sy=stacks(origins,l,x1,True);ty=stacks(destinations,r,x2,False)
    if not show_flows:return group(*a)
    links=[]
    for i,row in enumerate(amounts):
        for j,q in enumerate(row):
            if not q:continue
            val=q if basis=='amount' else 100*q/l[i]
            match=(not focus_origin or origins[i]==focus_origin) and (not focus_destination or destinations[j]==focus_destination)
            links.append((match,val,i,j,q,sy[i],ty[j]))
            sy[i]+=q*scale;ty[j]+=q*scale
    eligible=[v for ok,v,*_ in links if ok]
    best=(max if extreme=='max' else min)(eligible) if eligible and extreme else None
    labels=[]
    for ok,val,i,j,q,y1,y2 in sorted(links,key=lambda t:(t[0],t[1]==best)):
        hot=ok and bool(extreme or focus_origin or focus_destination) and (best is None or math.isclose(val,best))
        pts=[]
        for k in range(25):
            t=k/24
            pts.append((x1+5+(x2-x1-10)*t,y1+(y2-y1)*t*t*(3-2*t)))
        a.append(path(pts+[(u,v+q*scale) for u,v in pts[::-1]],closed=True,fill=_B+'ED' if hot else _P[i%6]+'80',stroke=None).named(origins[i]+' → '+destinations[j]))
        if hot:
            label=fmt(q) if basis=='amount' else f'{val:.1f}%'
            lx,ly=pts[5 if focus_destination else 19]
            labels.append(group(rect(78,24,'#FFFFFF'),_t(label,78,24,17,True,_B,'center')).at(lx,ly+q*scale/2,'center'))
    return group(*a,*labels)

def panel(file:str,caption:str='',credit:str='',labels:list[str]=[],targets:list[list[float]]=[],reveal:int=0,width:int=744,height:int=490):
    """Preserve a complete supplied image, including legend, from a bare asset filename. Use with reading, exhibit (width 1152) or paired_evidence (width 560). Caption explains the observation, credit cites the source. Up to five short labels point to matching [horizontal,vertical] fractions from top left of original. Order labels vertically. Reveal first n, -1 hides and 0 shows all. Pixel bounds stay fixed."""
    a=_frame(width,height)
    h=height-(64 if caption else 0)-(35 if credit else 0)
    w=width*(.72 if labels else 1)
    obj=image(file,w,h).at(w/2,h/2,'center')
    a.append(obj)
    for j,(label,(x,y)) in enumerate(zip(labels,targets)):
        if reveal and j>=reveal:continue
        px=obj.x+obj.w*x;py=obj.y+obj.h*y
        ty=(j+.5)*h/len(labels)
        for col,weight in [('#FFFFFF',4),(_B,2)]:
            a.append(path([(px,py),(w+4,py),(w+15,ty)],stroke=col,weight=weight))
        a.extend([_dot(px,py,5,_B),_t(label,width-w-20,h/len(labels)-6,19,True).at(w+20,ty,'left')])
    if caption:a.append(_t(caption,width,58,21).at(0,h+5))
    if credit:a.append(_t(credit,width,31,16,False,_G).at(0,height,'bottom-left'))
    return group(*a)

def _cover(photo):
    items=[rect(1280,13,'#F0CB40')]
    if photo:items.append(image(photo,560,707,fit='cover').at(720,13))
    return items

def trajectories(periods:list[str],groups:list[str],values:list[list[float]],measure:str,unit:str='',baseline:int=-1,through:int=0,focus:str='',focus_period:str='',metric:str='level',eligible:list[str]=[],limits:list[float]=[],width:int=744,height:int=490):
    """Follow 1–5 groups across 2–12 equally spaced periods. Give a complete numeric row per group. Measure identifies quantity and population. Baseline is a zero-based period for differences, -1 keeps levels. Through reveals the first n periods (0 all), keeping final scale and direct labels. Focus group or max, min, absolute across visible displayed levels or adjacent changes (metric change), optionally only at focus_period or among eligible group names. Set increasing limits to compare panels."""
    a=_frame(width,height)
    data=[[u-row[baseline] for u in row] if baseline>=0 else row for row in values]
    if baseline>=0 and unit=='%':unit='pp'
    vals=sum(data,[])
    n=through or len(periods)
    dx=(width*.75-88)/(len(periods)-1)
    domain=_domain(vals,limits)
    yy=_lin(domain,height-69,65)
    a.append(_t(measure,width,42,23,True))
    ticks=_ticks(*domain)
    tf=_fmt(ticks,unit)
    for v in ticks:
        a.extend([line(85,yy(v),width*.75+5,yy(v),_L if v else _G,1),_t(tf(v),78,32,17,a='right').at(78,yy(v),'right')])
    for j,p in enumerate(periods):
        a.append(_t(p,min(140,dx*.98),55,17,p==focus_period,_I,'center').at(88+dx*j,height-55,'top'))
    compare=metric=='change'
    candidates=[(i,j) for i in range(len(groups)) for j in range(int(compare),n) if not focus_period or focus_period==periods[j]]
    metrics=[data[i][j]-data[i][j-1] if compare else data[i][j] for i,j in candidates]
    selected={candidates[k] for k in _select([groups[i] for i,j in candidates],metrics,focus,eligible)}
    fmt=_fmt(metrics,'pp' if compare and unit=='%' else unit,compare or baseline>=0)
    order=sorted(range(len(data)),key=lambda i:-data[i][-1])
    label_y=25
    for pos,i in enumerate(order):
        row=data[i]
        pts=[(88+j*dx,yy(v)) for j,v in enumerate(row[:n])]
        col=_P[i]
        if n>=2:a.append(path(pts,stroke=col,weight=3.5).named(groups[i]))
        for j,(x,y) in enumerate(pts):
            hot=(i,j) in selected
            if hot and compare:a.append(line(*pts[j-1],x,y,_I,6))
            a.append(_dot(x,y,6 if hot else 4,col,hot))
            if hot and (focus_period or focus!=groups[i]):
                num=fmt(row[j]-row[j-1] if compare else row[j])
                a.append(_t(num,min(dx,100),23,17,True,_I,'center').at(x,y-8 if y>87 else y+8,'bottom' if y>87 else 'top'))
        label_y=min(height-66-44*(len(order)-pos-1),max(label_y+44,yy(row[-1])))
        if n==len(row):a.append(line(*pts[-1],width*.75+17,label_y,col,1.4))
        a.append(_t(groups[i],width*.25-24,42,19,True,col).at(width*.75+21,label_y,'left'))
    return group(*a)
