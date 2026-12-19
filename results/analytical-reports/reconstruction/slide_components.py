import visual_components as v
from slidekit import slide,group

def build(data):
    return [dict(slide='report_opening',args=d) for d in data]

def report_opening(title:str='',scope:str='',authors:str='',photo:str='',credit:str='',_source:list[list[str]]=[],_paper:str='#FFFFFF',_size:list[float]=[1280.0,720.0]):
    """Introduce a report or section. Use a concise title, scope for the study population and question, authors for the institution or investigators. Optional photo is an illustrative asset cropped on the right. Credit attributes it. New pages are 1280 by 720."""
    if _source:return slide(*v._original(_source,*_size),background=_paper)
    w=580 if photo else 1000
    a=v._cover(photo)
    items=[v._t(t,w,h,z,b,'#FFFFFF') for t,h,z,b in [(title,240,66,True),(scope,210,32,False),(authors,80,22,False)] if t]
    y=(720-sum(i.h+26 for i in items))/2
    for i in items:a.append(i.at(68,y));y+=i.h+26
    if credit:a.append(v._t(credit,w,40,16,False,'#FFFFFF').at(68,666))
    return slide(*a,background=v._I)

def _credit(a,credit):
    if credit:a.append(v._t(credit,1152,36,17,False,v._G).at(64,664))
    return slide(*a)

def reading(figure:"Visual",title:str,context:str,interpretation:str='',credit:str=''):
    """Develop one finding. A left column holds the question or finding, context for the design and population, then an optional interpretation with caveats. Supply a default 744 by 490 visual such as panel or estimates on the right. Credit names the data source."""
    a=[figure.at(849,350,'center')]
    items=[v._t(t,382,h,z,b,c) for t,h,z,b,c in [(title,174,41,True,v._I),(context,250 if interpretation else 380,25,False,v._I),(interpretation,142,23,True,v._A)] if t]
    y=(680-sum(q.h for q in items)-26*(len(items)-1))/2
    for q in items:a.append(q.at(53,y));y+=q.h+26
    return _credit(a,credit)

def exhibit(figure:"Visual",title:str='',setup:str='',credit:str=''):
    """Present one detailed comparison or complete source panel. Set visual width 1152, height 490. Title names the finding or question. Setup defines measure, conditions or denominator in one sentence. Credit cites source. For a sparse figure alone use height up to 640."""
    a=[]
    y=25
    for t,z,b,h in [(title,42,True,85),(setup,24,False,57)]:
        if t:
            q=v._t(t,1152,h,z,b)
            a.append(q.at(64,y))
            y+=q.h+7
    a.append(figure.at(640,(y+(658 if credit else 700))/2,'center'))
    return _credit(a,credit)

def paired_evidence(first:"Visual",second:"Visual",first_condition:str,second_condition:str,question:str='',explanation:str='',credit:str=''):
    """Compare two conditions, hypotheses or populations. Pass visuals at width 560 and height 430 with shared limits and order. Condition names identify each intervention. Question frames the contrast, explanation connects the resulting evidence in up to two lines, credit cites source."""
    a=[]
    top=92 if question else 44
    if question:a.append(v._t(question,1152,65,40,True).at(64,18))
    for x,obj,label in [(64,first,first_condition),(656,second,second_condition)]:
        a.extend([v._t(label,560,44,26,True,v._A).at(x,top),obj.at(x+280,top+264,'center')])
    if explanation:a.append(v._t(explanation,1152,72,25).at(64,top+484))
    return _credit(a,credit)

def finding(figure:"Visual",result:str,interpretation:str,qualification:str='',credit:str=''):
    """Close with a supported result. Use a compact 650 by 510 figure on the left, result for a short conclusion, interpretation for its consequence and qualification for a limit on inference. Credit cites the evidence."""
    a=[figure.at(377,348,'center')]
    items=[v._t(t,468,h,z,b,c) for t,h,z,b,c in [(result,200,49,True,v._A),(interpretation,228,28,False,v._I),(qualification,110,22,False,v._G)] if t]
    y=(680-sum(i.h+24 for i in items))/2
    for q in items:a.append(q.at(752,y));y+=q.h+24
    return _credit(a,credit)
