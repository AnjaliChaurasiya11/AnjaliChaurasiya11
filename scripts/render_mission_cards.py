#!/usr/bin/env python3
"""Generate individually illustrated, two-column sci-fi portfolio cards."""
from pathlib import Path
from html import escape
from random import Random
from math import sin, cos, pi
import json, subprocess, textwrap
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parent.parent
W,H=640,518
INK='#eef6ff'; MUTED='#adc1d7'

def txt(x,y,s,sz=20,col=INK,weight=400,mono=False,anchor='start'):
    f='DejaVu Sans Mono' if mono else 'DejaVu Sans'
    return f'<text x="{x}" y="{y}" font-family="{f}" font-size="{sz}" font-weight="{weight}" text-anchor="{anchor}" fill="{col}">{escape(s)}</text>'
def path(d,c,w=2,fill='none',op=1):return f'<path d="{d}" stroke="{c}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round" fill="{fill}" opacity="{op}"/>'
def circ(x,y,r,c,fill='none',op=1,w=1.5):return f'<circle cx="{x}" cy="{y}" r="{r}" stroke="{c}" stroke-width="{w}" fill="{fill}" opacity="{op}"/>'
def rect(x,y,w,h,c,fill='none',rx=4,op=1):return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" stroke="{c}" fill="{fill}" opacity="{op}"/>'
def ellipse(x,y,rx,ry,c,op=.5,angle=0):return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" stroke="{c}" fill="none" opacity="{op}" transform="rotate({angle} {x} {y})"/>'

def flight(c):
    # An orbital communications relay: antennae, spacecraft and planetary limb.
    s=ellipse(320,155,235,69,c,.28,-12)+ellipse(320,155,185,50,c,.55,-12)
    s+=f'<circle cx="380" cy="274" r="176" fill="url(#planet)" opacity=".86"/>'
    s+=path('M210 247Q342 117 552 211',c,2,op=.75)
    s+=path('M70 197L123 161L224 172',c,1.3,op=.5)+circ(123,161,4,c,c,.8)
    s+='<g transform="translate(309 147) rotate(-14)">'
    s+=path('M-107 5L-29 -10L0 -76L30 -10L107 5L108 21L32 14L18 46L-18 46L-32 14L-108 21Z',c,2.3,'#122c42')
    s+=path('M0 -76L0 46M-29 -10L-18 14H18L30 -10M-19 37H19',c,1.3,op=.65)
    s+=path('M-11 -34Q0 -49 11 -34L7 -10H-7Z',c,1.5,'#4e9cbb')
    s+='</g>'
    s+=path('M484 81Q519 91 529 120M483 96Q504 102 513 120M480 111Q490 114 497 123',c,2,op=.85)+circ(478,124,4,c,c)
    return s

def rail(c):
    # Perspective rails, illuminated train, station canopy and platform guides.
    s=''
    for i in range(7):
        x=320+(i-3)*88;s+=path(f'M320 66L{x} 254',c,1,op=.13)
    for j in range(5):
        y=100+j*j*9;s+=path(f'M55 {y}H585',c,.8,op=.12)
    s+=path('M50 256L270 116M590 256L370 116M96 256L281 116M544 256L359 116',c,2,op=.6)
    for y,x in [(170,91),(191,135),(216,191),(243,239)]:s+=path(f'M{320-x} {y}H{320+x}',c,2,op=.25)
    s+=path('M148 195L148 91L248 58H481L548 94V209',c,1.5,op=.42)
    s+=path('M186 91H492M215 77H467M482 58L481 212',c,1.2,op=.35)
    s+=path('M257 89Q320 68 383 89L412 122V203Q414 217 397 222H243Q226 217 228 203V122Z',c,2.4,'#132e3c')
    s+=path('M253 120Q320 106 387 120V162H253Z',c,1.7,'#1e4c5a')+path('M320 113V161M250 179H390M256 203H384',c,1.5,op=.8)
    for x in [257,383]:s+=circ(x,188,7,c,c,.92)
    s+=rect(300,172,40,11,c,'#0b1726',2)+path('M242 224L222 239M398 224L418 239',c,2)
    return s

def vision(c):
    # Head-point annotation on a stylised, abstract crowd in a vision monitor.
    s=rect(74,62,492,191,c,'#0b1a2c',12,.9)
    rng=Random(28)
    pts=[]
    for row in range(3):
        for j in range(7):
            x=109+j*69+rng.randint(-11,11)+(row%2)*9;y=99+row*49+rng.randint(-7,7);pts.append((x,y))
            s+=path(f'M{x-14} {y+22}Q{x} {y+5} {x+14} {y+22}',c,1.2,'#162e4b',.65)
            s+=circ(x,y,10,c,'#183c56',.75)+circ(x,y-10,2.7,'#ffdc92','#ffdc92',.98,0)
    s+=path('M94 100V79H125M545 100V79H514M94 214V235H125M545 214V235H514',c,2.6)
    s+=path('M79 183H561',c,1.6,op=.55)
    s+=rect(290,73,60,16,c,'#102b42',3,.85)
    s+=txt(320,85,'ROI',10,c,700,True,'middle')
    return s

def voice(c):
    # Voice embedding: spectral bars, a waveform and dimensional orbit rings.
    s=ellipse(320,158,228,76,c,.25,-14)+ellipse(320,158,175,60,c,.25,14)
    rng=Random(16)
    for i in range(53):
        x=91+i*8.8;h=6+72*(sin(i*.21)**2)*(.27+.73*rng.random())
        s+=path(f'M{x:.1f} {158-h:.1f}V{158+h:.1f}',c,3.1,op=.29+.45*rng.random())
    points=[]
    for i in range(120):
        x=92+i*456/119;amp=14+28*sin(i*.098)**2
        points.append(f'{x:.1f} {158+amp*sin(i*.56)*cos(i*.141):.1f}')
    s+=path('M'+'L'.join(points),'#f0eaff',2.4)
    for x in [92,548]:s+=circ(x,158,4,c,c,.95)
    s+=path('M92 85V68H150M548 85V68H490M92 232V248H150M548 232V248H490',c,1.8,op=.7)
    return s

def chat(c):
    # Offline knowledge console with messages, a retrieval index and linked documents.
    s=ellipse(320,191,233,57,c,.24,-8)
    for offset in [36,18,0]:
        s+=rect(100+offset,82-offset,176,122,c,'#102c36',9,.67 if offset else 1)
    s+=path('M123 111H247M123 132H233M123 153H249M123 174H204',c,2,op=.7)
    s+=rect(324,95,221,117,c,'#10313b',12)
    s+=path('M349 212L334 229V208',c,1.8,'#10313b')
    for x in [362,388,414]:s+=circ(x,132,4,c,c,.9)
    s+=path('M355 158H510M355 179H474',c,2,op=.74)
    s+=path('M276 143H301V125H324',c,2,op=.9)+circ(301,143,4,c,c)
    s+=rect(275,205,90,18,c,'#102c36',4,.8)+txt(320,218,'LOCAL',11,c,700,True,'middle')
    return s

def nodes(c):
    # Federated topology: a central model, distributed clients and isolated edge node.
    s=ellipse(320,157,217,89,c,.2,-5)+ellipse(320,157,145,72,c,.24,12)
    leaves=[(122,97),(238,67),(481,93),(517,191),(323,238),(143,212)]
    for i,(x,y) in enumerate(leaves):
        s+=path(f'M320 152L{x} {y}',c,1.8,op=.50 if i!=3 else .24)
        s+=circ(x,y,22,c,'#211a3a',.85 if i!=3 else .5)
        s+=rect(x-9,y-7,18,14,c,'#33234f',3,.9)+path(f'M{x-5} {y+11}H{x+5}M{x} {y+7}V{y+11}',c,1.2)
    s+=circ(320,152,49,c,'#201c3c',.95,2.2)+circ(320,152,38,c,'#322554',.8)
    for i in range(6):
        a=i*pi/3; x=320+22*cos(a);y=152+22*sin(a)
        s+=path(f'M320 152L{x:.1f} {y:.1f}',c,1.4)+circ(x,y,3,c,c)
    s+=circ(320,152,5,c,c)
    s+=path('M504 181L529 201M529 181L504 201','#f4aeca',2,op=.8)
    return s

def analytics(c):
    # Stylised data signal and rail route; schematic, no invented measurements.
    s=rect(75,62,490,189,c,'#161d28',10,.85)
    for i in range(5):s+=path(f'M96 {105+i*30}H545',c,.9,op=.16)
    for i in range(9):s+=path(f'M103 {226-i*0}V89',c,.8,op=.14) if i==0 else ''
    for x,h in zip([117,151,185,219,253,287,321,355,389,423,457,491],[37,53,40,76,52,100,64,90,117,73,106,126]):
        s+=rect(x,226-h,22,h,c,'#755735',2,.66)
    pts=[(111,167),(159,155),(204,169),(243,126),(287,143),(333,110),(378,130),(425,95),(486,109),(531,83)]
    s+=path('M'+'L'.join(f'{x} {y}' for x,y in pts),'#fff0b5',2.6)
    for x,y in pts:s+=circ(x,y,3.3,'#fff0b5','#fff0b5')
    s+=path('M103 89V232H545',c,1.5,op=.6)+txt(545,80,'ILLUSTRATIVE',10,c,400,True,'end')
    return s

ART={'flight':flight,'rail':rail,'vision':vision,'voice':voice,'chat':chat,'nodes':nodes,'analytics':analytics}
PALETTE={'flight':('#74ccff','#15395a'),'rail':('#77e3c7','#124135'),'vision':('#6ce7ff','#123858'),'voice':('#d9b1ff','#3e215c'),'chat':('#8af0bb','#16463b'),'nodes':('#cbb3ff','#35234e'),'analytics':('#ffd18b','#55381b')}
TITLES={'flight':['Indian Air Force','UDAAN'],'rail':['Indian Railways','Vadodara Division'],'vision':['CrowdVision — P2PNet'],'voice':['VoiceID','Speaker Identification'],'chat':['AI Help Desk'],'nodes':['Federated Learning &','Machine Unlearning'],'analytics':['Train Track','Accident Analysis']}
DESC={'flight':['Contributed to an offline multilingual AI','help desk with semantic retrieval','and voice intake.'],'rail':['YOLOv8x and ROI-based crowd','congestion monitoring for railway','station environments.'],'vision':['Co-developed head-point annotations','and a P2PNet training pipeline for','railway crowd counting.'],'voice':['Speaker recognition using ECAPA-TDNN,','embeddings, cosine similarity','and Streamlit.'],'chat':['Collaborative offline-first AI help desk','with semantic retrieval and LLM-based','ticket classification.'],'nodes':['Evaluated FedAvg, non-IID training,','adversarial-client robustness and','NegGrad+ on Fashion-MNIST.'],'analytics':['Analyzed national train accident counts,','reconciled source data, and built','interactive reporting dashboards.']}
STACK={'flight':['LLMs','Semantic retrieval','Multilingual speech'],'rail':['YOLOv8x','OpenCV','Real-time monitoring'],'vision':['P2PNet','PyTorch','Crowd counting'],'voice':['SpeechBrain','ECAPA-TDNN','Streamlit'],'chat':['LLMs','Retrieval','Ticket classification'],'nodes':['FedAvg','NegGrad+','Fashion-MNIST'],'analytics':['Python','SQL','Power BI']}

def render(meta):
    k=meta['kind'];c,base=PALETTE[k];rng=Random(k)
    s=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{escape(meta["title"],quote=True)}"><defs><linearGradient id="background" x1="0" y1="0" x2=".8" y2="1"><stop stop-color="{base}"/><stop offset=".6" stop-color="#101c2c"/><stop offset="1" stop-color="#0b1220"/></linearGradient><radialGradient id="halo"><stop stop-color="{c}" stop-opacity=".22"/><stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient><radialGradient id="planet"><stop stop-color="#244c79"/><stop offset="1" stop-color="#0b1527"/></radialGradient><clipPath id="art"><rect x="16" y="47" width="608" height="213" rx="14"/></clipPath><clipPath id="card"><rect x="1" y="1" width="638" height="516" rx="20"/></clipPath></defs><rect x="1" y="1" width="638" height="516" rx="20" fill="url(#background)" stroke="{c}" stroke-opacity=".47" stroke-width="2"/><g clip-path="url(#card)"><rect x="0" y="0" width="640" height="270" fill="{base}" opacity=".23"/><ellipse cx="320" cy="145" rx="282" ry="155" fill="url(#halo)"/>']
    for _ in range(65):
        x=rng.randint(20,620);y=rng.randint(50,252);r=rng.uniform(.5,1.7);s.append(circ(x,y,r,c,c,rng.uniform(.11,.46),0))
    s+=[f'<rect x="23" y="21" width="4" height="16" rx="2" fill="{c}"/>',txt(37,35,meta['label'],16,c,700,True),f'<g clip-path="url(#art)">{ART[k](c)}</g>',path('M25 263H615',c,1,op=.31),'<rect x="0" y="264" width="640" height="254" fill="#0b1322" opacity=".35"/>']
    for i,t in enumerate(TITLES[k]):s.append(txt(27,299+i*32,t,28 if len(t)>24 else 30,INK,700))
    for i,t in enumerate(DESC[k]):s.append(txt(27,367+i*26,t,22,MUTED))
    x=27
    for tag in STACK[k]:
        w=14+len(tag)*9.2;s.append(rect(x,439,w,27,c,'#10202e',6,.8));s.append(txt(x+7,458,tag,15,c,400,True));x+=w+8
    s+=[path('M27 481H613',c,1,op=.22)]
    if meta.get('link'):
        s.append(txt(27,503,'VIEW REPOSITORY  ↗',15,c,700,True))
        s.append(path('M590 493H608M601 486L608 493L601 500',c,1.7))
    else:
        s.append(txt(27,503,'EXPERIENCE' if meta['file'].startswith('experience') else 'PROJECT',15,'#869db6',400,True))
    s.append('</g></svg>');return ''.join(s)

def main():
    cards=json.loads((ROOT/'design/cards.json').read_text())
    def one(m):
        name='mission-'+m['file'];p=ROOT/'design/space'/f'{name}.svg';p.write_text(render(m),encoding='utf-8');subprocess.run(['inkscape',str(p),f'--export-filename={ROOT/"assets/space"/f"{name}.png"}','--export-width=1280'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    with ThreadPoolExecutor(max_workers=4) as e:list(e.map(one,cards))
    print('Rendered six distinct mission cards.')
if __name__=='__main__':main()
