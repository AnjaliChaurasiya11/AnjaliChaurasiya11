#!/usr/bin/env python3
"""Render original space-dashboard cards as standalone PNGs using Inkscape."""
from __future__ import annotations
from pathlib import Path
import subprocess, textwrap, json
from html import escape
from concurrent.futures import ThreadPoolExecutor
from space_theme import panel_background, ACCENT, INK, MUTED
ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'assets'/'space'
SRC=ROOT/'design'/'space'
W=1120

def tx(x,y,txt,size=21,fill=MUTED,weight=400,anchor="start",mono=False):
    font="DejaVu Sans Mono, monospace" if mono else "DejaVu Sans, Arial, sans-serif"
    return f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" fill="{fill}">{escape(txt)}</text>'
def wrap(s,n):return textwrap.wrap(s,width=n,break_long_words=False,break_on_hyphens=False)
def lines(x,y,strings,size=20,dy=28,fill=MUTED,weight=400):
    return "".join(tx(x,y+i*dy,s,size,fill,weight) for i,s in enumerate(strings))
def svg(h,seed,body,accent=ACCENT,orbit=True):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}">{panel_background(W,h,seed,accent,orbit)}{body}</svg>'
def icon(kind,col,x=81,y=91):
    # Original vector insignia: clean, legible pictograms rather than real logos.
    glyph={
      'flight':'<path d="M-32 13L0 -30L32 13L16 9L10 25H-10L-16 9Z"/><path d="M-19 27L0 34L19 27 M0 -13V17"/>',
      'rail':'<rect x="-25" y="-30" width="50" height="54" rx="12"/><rect x="-16" y="-20" width="13" height="19" rx="3"/><rect x="3" y="-20" width="13" height="19" rx="3"/><circle cx="-12" cy="13" r="3"/><circle cx="12" cy="13" r="3"/><path d="M-15 24L-25 35M15 24L25 35M-18 30H18"/>',
      'vision':'<path d="M-32 0Q0 -31 32 0Q0 31 -32 0Z"/><circle r="13"/><circle r="5"/><path d="M-33 -17V-29H-20M33 -17V-29H20M-33 17V29H-20M33 17V29H20"/>',
      'voice':'<path d="M-34 0H-25L-20 -19L-12 21L-4 -30L4 30L12 -14L20 17L26 0H34" stroke-linecap="round"/>',
      'chat':'<path d="M-27 -22H27Q32 -22 32 -16V15Q32 22 23 22H-3L-23 32L-20 22H-27Q-32 22 -32 16V-16Q-32 -22 -27 -22Z"/><path d="M-18 -8H18M-18 4H10M-18 15H1"/>',
      'nodes':'<circle cx="0" cy="-22" r="7"/><circle cx="-25" cy="18" r="7"/><circle cx="25" cy="18" r="7"/><circle cx="0" cy="4" r="6"/><path d="M0 -15V-2M-20 13L-5 7M20 13L5 7M-4 -18L-22 12M4 -18L22 12M-18 18H18"/>',
      'analytics':'<path d="M-29 -27V28H32"/><rect x="-18" y="7" width="9" height="15" rx="1"/><rect x="-3" y="-4" width="9" height="26" rx="1"/><rect x="12" y="-18" width="9" height="40" rx="1"/><path d="M-17 -2L-3 -15L2 -10L21 -29M9 -29H21V-17"/>',
    }[kind]
    return f'''<g transform="translate({x} {y})"><circle r="59" fill="#0a1529" stroke="{col}" stroke-opacity=".34" stroke-width="1.3"/>
    <circle r="49" fill="none" stroke="{col}" stroke-dasharray="2 9" opacity=".55"/>
    <path d="M-57 0A57 57 0 0 1 0 -57 M57 0A57 57 0 0 1 0 57" stroke="{col}" stroke-width="2.4" fill="none" opacity=".8"/>
    <circle cx="0" cy="-57" r="3.1" fill="{col}"/><circle cx="57" cy="0" r="3.1" fill="{col}"/>
    <g fill="none" stroke="{col}" stroke-width="2.6" stroke-linejoin="round" stroke-linecap="round">{glyph}</g></g>'''
cards=[
 {"file":"experience-udaan","title":"Indian Air Force — UDAAN","kind":"flight","accent":"#78deff","label":"AI INTERNSHIP","desc":"Contributed to an offline, multilingual AI help desk with semantic retrieval and voice intake.","stack":"LLMs  /  Semantic retrieval  /  Multilingual speech"},
 {"file":"experience-railways","title":"Indian Railways — Vadodara Division","kind":"rail","accent":"#81ead6","label":"COMPUTER VISION INTERNSHIP","desc":"YOLOv8x and ROI-based railway crowd congestion monitoring.","stack":"YOLOv8x  /  OpenCV  /  Real-time monitoring"},
 {"file":"project-crowdvision","title":"CrowdVision — P2PNet","kind":"vision","accent":"#79deff","label":"COMPUTER VISION","desc":"Deep learning-based railway crowd counting and analysis. Co-developed a head-point annotation and P2PNet training pipeline.","stack":"P2PNet  /  PyTorch  /  Crowd counting","link":"https://github.com/AnjaliChaurasiya11/CrowdVision-p2PNET"},
 {"file":"project-voiceid","title":"VoiceID — Speaker Identification","kind":"voice","accent":"#bbacff","label":"SPEECH AI","desc":"Speaker recognition using SpeechBrain ECAPA-TDNN, embeddings, cosine similarity, and Streamlit.","stack":"SpeechBrain  /  ECAPA-TDNN  /  Streamlit","link":"https://github.com/AnjaliChaurasiya11/speaker-identification"},
 {"file":"project-helpdesk","title":"AI Help Desk","kind":"chat","accent":"#83f0c9","label":"GENERATIVE AI  ·  COLLABORATIVE","desc":"Contributed to an offline-first multilingual AI help desk using semantic retrieval and LLM-based ticket classification.","stack":"LLMs  /  Retrieval  /  Ticket classification","link":"https://github.com/AnjaliChaurasiya11/AI-HELP-DESK"},
 {"file":"project-trustworthy","title":"Federated Learning & Machine Unlearning","kind":"nodes","accent":"#d0afff","label":"TRUSTWORTHY AI","desc":"Evaluated FedAvg, non-IID training, robustness against adversarial clients, and NegGrad+ on Fashion-MNIST.","stack":"FedAvg  /  NegGrad+  /  Fashion-MNIST"},
 {"file":"project-railway-analytics","title":"Railway Accident Analysis","kind":"analytics","accent":"#ffd28c","label":"DATA SCIENCE","desc":"Analyzed historical railway accident data to identify severity patterns and operational risks.","stack":"Railway safety  /  Exploratory analysis  /  Risk patterns"},
]
def card(meta):
    color=meta['accent']; title=meta['title']; label=meta['label']; body=icon(meta['kind'],color)
    body+=f'<path d="M160 31V153" stroke="{color}" stroke-opacity=".26" stroke-width="1"/>'
    body+=tx(188,30,label,13.5,color,700,mono=True)
    body+=tx(188,65,title,29,INK,700)
    body+=lines(188,96,wrap(meta['desc'],86),20.0,27)
    body+=tx(188,156,meta['stack'],15.5,color,400,mono=True)
    if meta.get('link'):
        body+=tx(1070,30,"VIEW REPOSITORY  ↗",12.5,"#c4d4ff",700,"end",True)
    return svg(180,meta['file'],body,color)

def planet(cx,cy,r,col="#77e5ff"):
    return f'''<g transform="translate({cx} {cy})"><defs><radialGradient id="planet-fill" cx="28%" cy="28%" r="82%"><stop stop-color="#77c5ec"/><stop offset=".3" stop-color="#495fa8"/><stop offset=".74" stop-color="#211e4e"/><stop offset="1" stop-color="#090e20"/></radialGradient><clipPath id="planet-cut"><circle r="{r}"/></clipPath></defs>
    <ellipse rx="{r*1.75}" ry="{r*.45}" fill="none" stroke="{col}" opacity=".46" stroke-width="1.9" transform="rotate(-23)"/>
    <circle r="{r}" fill="url(#planet-fill)" stroke="{col}" stroke-opacity=".64"/>
    <g clip-path="url(#planet-cut)" stroke="#c9bafe" opacity=".22" stroke-width="2" fill="none">
    <path d="M-{r} -{r*.35}Q0 -{r*.85} {r} -{r*.4} M-{r} -{r*.15}Q0 -{r*.5} {r} -{r*.18} M-{r} {r*.22}Q0 -{r*.07} {r} {r*.31} M-{r} {r*.47}Q0 {r*.15} {r} {r*.65}"/>
    </g><path transform="rotate(-23)" d="M-{r*1.75} 0A{r*1.75} {r*.45} 0 0 0 {r*1.75} 0" fill="none" stroke="#a7f7fe" opacity=".75" stroke-width="2.2"/>
    <circle cx="{r*.72}" cy="-{r*1.25}" r="3" fill="#dac2ff"/></g>'''
def header():
    body=planet(960,104,64)
    body+=tx(48,49,"ANJALICHAURASIYA11",17,ACCENT,700,mono=True)
    body+=tx(48,104,"Anjali Chaurasiya",48,INK,700)
    body+=tx(49,145,"AI & Data Science Undergraduate",25,"#c9dbf0",500)
    body+=tx(49,180,"Machine Learning  /  Computer Vision  /  Generative AI",17.5,ACCENT,400,mono=True)
    return svg(214,"header",body,"#6ce7f8")
def about():
    body=tx(46,47,"ABOUT ME",17,ACCENT,700,mono=True)
    body+=tx(46,101,"Building intelligent systems",36,INK,700)
    body+=lines(48,144,["AI & Data Science undergraduate at Gati Shakti Vishwavidyalaya.",
                      "Building computer vision and generative AI solutions.",
                      "Currently exploring MLOps and trustworthy AI."],21,32)
    body+='<path d="M47 244H762" stroke="#3e557b" stroke-width="1" stroke-dasharray="5 5"/>'
    body+=tx(48,277,"GSV  /  CLASS OF 2027  /  AI RESEARCH",17,ACCENT,400,mono=True)
    body+='<g fill="none" stroke="#6ce7f8" opacity=".25"><ellipse cx="984" cy="299" rx="110" ry="13"/><ellipse cx="984" cy="299" rx="91" ry="9"/><path d="M865 300V22M1087 300V22" stroke-dasharray="3 8"/></g>'
    return svg(320,"about",body,"#6ce7f8")
def toolkit():
    rows=[("Programming & Data","Python, SQL, Java, C, NumPy, Pandas"),
          ("Machine Learning & Deep Learning","PyTorch, TensorFlow, Scikit-learn"),
          ("Computer Vision","OpenCV, YOLOv8, P2PNet"),
          ("Generative AI & Speech","LLMs, vector embeddings, vLLM, Faster-Whisper, SpeechBrain"),
          ("Deployment & Databases","FastAPI, Streamlit, REST APIs, Docker Compose, PostgreSQL, pgvector, Git & GitHub")]
    body=""
    for i,(k,v) in enumerate(rows):
        y=30+i*74
        body+=f'<rect x="28" y="{y-9}" width="1064" height="65" rx="9" fill="#0b162b" fill-opacity=".67" stroke="#34496e" stroke-opacity=".55"/><circle cx="52" cy="{y+8}" r="4.2" fill="{ACCENT}"/>'
        body+=tx(70,y+13,k,20,INK,700)+tx(70,y+42,v,18.5,MUTED)
    return svg(398,"toolkit",body)
def recognition():
    body=icon("analytics","#ffd28c",84,103)
    body+=tx(174,36,"IEEE GSCon 2027, NIT Surat",26,INK,700)
    body+=tx(174,67,"Co-author of an accepted research paper on real-time railway crowd counting using P2PNet.",18.5,MUTED)
    body+=tx(174,113,"NLDS ULIP Logistics Hackathon 2.0",25,INK,700)
    body+=tx(174,142,"Runner-up",19,"#ffd28c",500)
    body+='<path d="M32 170H1088" stroke="#34496e"/>'
    body+=tx(42,205,"NVIDIA DLI Certifications",25,INK,700)
    body+=lines(44,239,["•  Fundamentals of Deep Learning","•  Computer Vision for Industrial Inspection","•  Applications of AI for Predictive Maintenance"],20,28)
    return svg(319,"recognition",body,"#ffd28c")
def banner():
    # Static space-frame artwork around the original moving lab scene.
    body='<rect x="151" y="14" width="818" height="462" rx="12" fill="#080e1c" stroke="#448cae" stroke-width="2"/><rect x="155" y="18" width="810" height="454" rx="8" fill="#08101f"/>'
    body+=planet(72,112,27,"#80d4f1")
    body+='<g fill="none" stroke="#72d8f4" opacity=".65" stroke-width="1.7"><path d="M41 245H130M41 252H86M41 259H110M990 245H1079M1030 252H1079M1002 259H1079"/></g>'
    return svg(490,"lab",body,"#6ce7f8")
def main():
    OUT.mkdir(parents=True,exist_ok=True);SRC.mkdir(parents=True,exist_ok=True)
    all_svg={meta['file']:card(meta) for meta in cards}
    all_svg.update({"header":header(),"about-base":about(),"toolkit":toolkit(),"recognition":recognition(),"banner-frame":banner()})
    def render(kv):
        name,source=kv
        p=SRC/(name+".svg");p.write_text(source,encoding="utf-8")
        subprocess.run(["inkscape",str(p),f"--export-filename={OUT/(name+'.png')}"],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    with ThreadPoolExecutor(max_workers=4) as p:list(p.map(render,all_svg.items()))
    (ROOT/'design'/'cards.json').write_text(json.dumps(cards,indent=2,ensure_ascii=False))
    print(f"Rendered {len(all_svg)} space panels.")
if __name__=="__main__":main()
