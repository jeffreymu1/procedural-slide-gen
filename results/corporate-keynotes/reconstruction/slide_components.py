"""Technical keynote compositions on 1280 by 720 pixels."""
from slidekit import slide,column,group
import visual_components as v

def keynote(statement:str='',context:str='',speaker:str='',_source:list[list[str]]=[]):
    """A short standalone proposition, section question or title on dark ground. Context states conditions, speaker identifies presenter or quoted source."""
    if _source:return slide(*v._restore(_source),background=_source[0][1])
    parts=[v._fit(statement,1080,305,82,v.WHITE,True)]
    if context:parts.append(v._fit(context,980,166,34,'#CCE5FA'))
    if speaker:parts.append(v._fit(speaker,960,58,23,'#A0D9DE',True))
    return slide(column(*parts,gap=25,align='start').at(100,363,'left'),background=v.INK)

def briefing(figure:"Visual",claim:str,explanation:str='',credit:str=''):
    """Put a claim or motivating question and up to 65 words of context to the left of any standard figure, including picture. Explain conditions or implications. Optional credit is attribution. Keep wide false."""
    blocks=[v._fit(claim,390,206 if explanation else 440,48,v.INK,True)]
    if explanation:blocks.append(v._fit(explanation,388,329,26,v.GREY))
    nodes=[column(*blocks,gap=26,align='start').at(52,342,'left'),figure.at(865,344,'center')]
    if credit:nodes.append(v._fit(credit,1160,38,18,v.GREY).at(55,667))
    return slide(*nodes)

def evidence(figure:"Visual",heading:str='',context:str='',credit:str=''):
    """Center a figure or wide picture intact. Optional concise heading identifies the question. Context explains the measure or action in up to two lines. Keep these fields fixed for registered reveals. Credit for source only."""
    nodes=[]
    if heading:nodes.append(v._fit(heading,1150,68,45,v.INK,True).at(64,26))
    if context:nodes.append(v._fit(context,1150,68,25,v.GREY).at(65,97 if heading else 36))
    y=165 if heading and context else 104 if heading or context else 44
    nodes.append(figure.at(640,(y+(659 if credit else 700))/2,'center'))
    if credit:nodes.append(v._fit(credit,1140,37,18,v.GREY).at(64,668))
    return slide(*nodes)

def paired(left:"Visual",right:"Visual",left_label:str,right_label:str,question:str='',interpretation:str=''):
    """Compare two compact figures made with compact=True, or two 550-wide pictures via compact=True, keeping inputs registered. Label each condition and optionally state the question and one implication."""
    nodes=[left.at(331,370,'center'),right.at(949,370,'center')]
    for x,label in [(331,left_label),(949,right_label)]:
        nodes.append(v._fit(label,552,49,30,v.BLUE,True,'center').at(x,100,'center'))
    if question:nodes.append(v._fit(question,1160,58,40,v.INK,True,'center').at(640,37,'center'))
    if interpretation:nodes.append(v._fit(interpretation,1140,88,26,v.INK,False,'center').at(640,652,'center'))
    return slide(*nodes)

def build(data):
    return [{'slide':'keynote','args':{'_source':page}} for page in data]

def walkthrough(figure:"Visual",conditions:str,steps:list[str],current:int=0,consequence:str=''):
    """Place a standard 720-wide visual left of 2–5 operating steps. Conditions summarize the initial state above. Current is a one-based step to emphasize (0 none). Consequence states the observed outcome below. Pair with topology, interface, picture or code_trace and advance their state explicitly."""
    nodes=[figure.at(47,112),v._fit(conditions,1175,78,36,v.INK,True).at(50,25)]
    pitch=448/len(steps)
    for i,value in enumerate(steps):
        hot=i+1==current
        nodes.append(v._fit(str(i+1)+'   '+value,393,pitch-12,25,v.BLUE if hot else v.GREY,hot).at(830,132+pitch*(i+.5),'left'))
    if consequence:nodes.append(v._fit(consequence,1160,78,26,v.INK,True).at(50,621))
    return slide(*nodes)
