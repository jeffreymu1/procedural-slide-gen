from slidekit import slide,column,group
import visual_components as v

def _heading(items,title,credit,w,h):
    a=.038*h
    b=.958*h
    if title:
        t=v._copy(title,.935*w,.18*h,.087*h,bold=True)
        items.append(t.at(.032*w,.024*h))
        a=.048*h+t.h
    if credit:
        t=v._copy(credit,.92*w,.079*h,.03*h,color=v._gray,align='right')
        items.append(t.at(.98*w,.985*h,'bottom-right'))
        b=.97*h-t.h
    return a,b

def exhibit(figure:"Visual",title:str='',caption:str='',credit:str='',width:int=1920,height:int=1080,source_background:str=''):
    """Give a scientific picture, graph or demonstration the floor. Optional heading asks one question, caption supplies conditions or consequence. Credit at foot. Use picture(file=...) or visual sized up to 1770×720 px with copy, 1900×1040 alone. No auto-scaling. Default slide 1920×1080."""
    if source_background:return slide(figure,background=source_background)
    items=[]
    a,b=_heading(items,title,credit,width,height)
    if caption:
        t=v._copy(caption,.91*width,max(35,b-a-figure.h-20),height*.047,align='center')
        items.append(column(figure,t,gap=20).at(width/2,(a+b)/2,'center'))
    else:items.append(figure.at(width/2,(a+b)/2,'center'))
    return slide(*items)

def explanation(figure:"Visual",heading:str,account:str,consequence:str='',figure_first:bool=True,credit:str='',width:int=1920,height:int=1080):
    """Put a substantial example beside an explanation. Heading names the mechanism, account describes setup and operation in connected sentences, consequence can interpret it. Use any visual, e.g. picture or hand, up to 1060×900 px. Figure first for observation before theory. Default canvas 1920×1080 px."""
    items=[]
    a,b=_heading(items,'',credit,width,height)
    gap=.04*width
    w=width*.925-figure.w-gap
    copy=[]
    if heading:copy.append(v._copy(heading,w,(b-a)*.265,height*.078,bold=True))
    if account:copy.append(v._copy(account,w,(b-a)*(.446 if consequence else .64),height*.049))
    if consequence:copy.append(v._copy(consequence,w,(b-a)*.205,height*.046,v._blue,True))
    y=(a+b)*.5
    items.append(figure.at(width*.0375 if figure_first else width*.9625,y,'left' if figure_first else 'right'))
    if copy:items.append(column(*copy,gap=height*.032,align='start').at(width*.9625 if figure_first else width*.0375,y,'right' if figure_first else 'left'))
    return slide(*items)

def pair(first:"Visual",second:"Visual",first_condition:str='',second_condition:str='',title:str='',first_note:str='',second_note:str='',credit:str='',width:int=1920,height:int=1080):
    """Compare matching observations side by side. Give both visuals equal dimensions up to 860×600 px, same scales and identity order. Title asks the judgment. Conditions describe the manipulation. Notes explain local observations, up to two lines each. Default canvas 1920×1080 px."""
    items=[]
    a,b=_heading(items,title,credit,width,height)
    w=.455*width
    head=height*.076 if first_condition or second_condition else 0
    tail=height*.111 if first_note or second_note else 0
    y=(a+head+b-tail)/2
    for x,figure,name,note in [(width*.26,first,first_condition,first_note),(width*.74,second,second_condition,second_note)]:
        items.append(figure.at(x,y,'center'))
        if name:items.append(v._copy(name,w,head-10,height*.051,bold=True,align='center').at(x,y-figure.h/2-9,'bottom'))
        if note:items.append(v._copy(note,w,tail-10,height*.04,align='center').at(x,y+figure.h/2+9,'top'))
    return slide(*items)

def experiment(stimulus:"Visual",instruction:str,conditions:str='',outcome:str='',credit:str='',width:int=1920,height:int=1080):
    """Pose a judgment, recall test or prediction using a fixed stimulus up to 1780×620 px. Instruction states the action. Conditions give relevant setup. Withhold outcome until the reveal. Keep stimulus dimensions fixed to preserve registration. Default 1920×1080 px."""
    w,h=width,height
    items=[stimulus.at(w/2,.515*h,'center')]
    if instruction:items.append(v._copy(instruction,.94*w,.108*h,.075*h,bold=True,align='center').at(w/2,.08*h,'center'))
    if conditions:items.append(v._copy(conditions,.93*w,.074*h,.043*h,align='center').at(w/2,.17*h,'center'))
    if outcome:items.append(v._copy(outcome,.91*w,.12*h,.048*h,v._blue,True,'center').at(w/2,.88*h,'center'))
    if credit:_heading(items,'',credit,w,h)
    return slide(*items)

def lecture(title:str,concepts:list[str],accounts:list[str],focus:int=-1,credit:str='',width:int=1920,height:int=1080):
    """Explain 1–4 concepts or present a short argument without pictures. Concepts are bold terms, accounts parallel explanatory sentences or concrete examples. Optional zero-based focus advances through a stable outline. Default 1920×1080 px."""
    items=[]
    a,b=_heading(items,title,credit,width,height)
    dy=(b-a)/len(concepts)
    for i,(name,body) in enumerate(zip(concepts,accounts)):
        y=a+(i+.5)*dy
        col=v._blue if i==focus else v._ink
        items.append(v._copy(name,.285*width,dy*.84,height*.059,col,True).at(.045*width,y,'left'))
        items.append(v._copy(body,.59*width,dy*.84,height*.05).at(.365*width,y,'left'))
    return slide(*items)

def build(data):
    w,h=data['size']
    return [{'slide':'exhibit','args':{'figure':{'visual':'picture','args':p['source']},'source_background':p['background'],'width':round(w),'height':round(h)}} for p in data['pages']]
