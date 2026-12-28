#!/usr/bin/env python3
"""Generate a script-free animated space-station journey from GitHub's calendar."""
from __future__ import annotations
import argparse
from datetime import date, timedelta
from html import escape
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
from urllib.parse import quote
from urllib.request import Request, urlopen
from space_theme import panel_background

LEVEL = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2,
         "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
COLORS = ("#1b2941", "#245879", "#257f9f", "#61d9df", "#ffd28c")

def normalize(username, records, source, declared_total=None):
    rows = sorted(records, key=lambda x: x["date"])
    if not 350 <= len(rows) <= 367:
        raise ValueError(f"Unexpected calendar length: {len(rows)}")
    parsed = [date.fromisoformat(x["date"]) for x in rows]
    if any((b-a).days != 1 for a,b in zip(parsed,parsed[1:])):
        raise ValueError("Calendar contains missing or duplicate dates")
    if any(type(r["count"]) != int or r["count"] < 0 or
           type(r["level"]) != int or not 0 <= r["level"] <= 4 or
           (r["count"] == 0) != (r["level"] == 0) for r in rows):
        raise ValueError("Invalid count/level in calendar")
    total = sum(r["count"] for r in rows)
    if declared_total is not None and int(declared_total) != total:
        raise ValueError(f"Calendar total mismatch: {total} vs {declared_total}")
    return {"username":username,"from":rows[0]["date"],"to":rows[-1]["date"],
            "source":source,"total":total,"active_days":sum(r["count"]>0 for r in rows),
            "days":rows}

def read_url(url, data=None, token=None):
    headers = {"User-Agent":"Anjali-Contribution-Expedition/2.0",
               "Accept":"application/json" if data else "text/html"}
    if data is not None: headers["Content-Type"]="application/json"
    if token: headers["Authorization"]="Bearer "+token
    with urlopen(Request(url,data=data,headers=headers),timeout=35) as response:
        return response.read().decode("utf-8")

def from_graphql(username, token):
    query = """query($login: String!) { user(login: $login) { contributionsCollection {
      contributionCalendar { totalContributions weeks { contributionDays {
        date contributionCount contributionLevel } } } } } }"""
    body = json.dumps({"query":query,"variables":{"login":username}}).encode()
    payload = json.loads(read_url("https://api.github.com/graphql",body,token))
    if payload.get("errors"):
        raise RuntimeError("GitHub GraphQL did not return an accessible contribution calendar")
    calendar = payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days=[{"date":d["date"],"count":d["contributionCount"],"level":LEVEL[d["contributionLevel"]]}
          for w in calendar["weeks"] for d in w["contributionDays"]]
    return normalize(username,days,"GitHub GraphQL contribution calendar",calendar["totalContributions"])

class PublicCalendarParser(HTMLParser):
    """Public GitHub calendar uses data-date/data-level plus accessible tooltip text."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.cells={}; self.tooltips={}; self.active=None
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if a.get("id") and a.get("data-date") and a.get("data-level") is not None:
            self.cells[a["id"]]=(a["data-date"],int(a["data-level"]),a.get("data-count"))
        if tag=="tool-tip" and a.get("for"):
            self.active=a["for"]; self.tooltips.setdefault(self.active,"")
    def handle_data(self, d):
        if self.active: self.tooltips[self.active]+=d
    def handle_endtag(self, tag):
        if tag=="tool-tip": self.active=None
def from_public_calendar(username):
    parser=PublicCalendarParser()
    parser.feed(read_url("https://github.com/users/"+quote(username,safe="")+"/contributions"))
    records=[]
    for cell,(day,level,direct_count) in parser.cells.items():
        text=parser.tooltips.get(cell,"").strip()
        match=re.match(r"^([\d,]+)\s+contributions?\b",text)
        if direct_count is not None: count=int(direct_count)
        elif text.lower().startswith("no contributions"): count=0
        elif match: count=int(match.group(1).replace(",",""))
        else: raise ValueError(f"Missing count for {day}; refusing to fabricate data")
        records.append({"date":day,"count":count,"level":level})
    return normalize(username,records,"GitHub public contribution calendar")

def fetch(username):
    token=os.environ.get("GITHUB_TOKEN","")
    if token:
        try:
            return from_graphql(username,token)
        except Exception as error:
            # Do not print secrets or the authenticated response.
            print(f"GraphQL unavailable ({type(error).__name__}); trying the public calendar.")
    return from_public_calendar(username)

def svg_text(x,y,text,size=13,fill="#9ca9b8",anchor="start",weight="400",mono=False):
    family="ui-monospace, SFMono-Regular, Consolas, monospace" if mono else "Arial, sans-serif"
    return f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}" font-family="{family}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(text))}</text>'
def section_anim(attr, values, times, dur, mode="linear"):
    return (f'<animate attributeName="{attr}" values="{";".join(map(str,values))}" '
            f'keyTimes="{";".join(f"{x:.6f}" for x in times)}" dur="{dur:.6f}s" '
            f'repeatCount="indefinite" calcMode="{mode}"/>')

def render(data):
    # Aggregate the verified rolling calendar; each station is one real month.
    months = {}
    for day in data["days"]:
        key = day["date"][:7]
        m = months.setdefault(key, {"count": 0, "active_days": 0})
        m["count"] += day["count"]
        m["active_days"] += int(day["count"] > 0)
    stops = list(months.items())
    if not 1 <= len(stops) <= 13:
        raise ValueError("Unexpected number of monthly stations")
    assert sum(m["count"] for _, m in stops) == data["total"]
    assert sum(m["active_days"] for _, m in stops) == data["active_days"]
    split = (len(stops) + 1) // 2
    step = 150
    left = (1120 - step*(split-1))/2
    positions = [(left + step*i, 135) for i in range(split)]
    positions += [(left + step*(split-1-i), 329) for i in range(len(stops)-split)]
    W,H=1120,508
    duration = len(stops)*1.55 + 1.45
    t0 = [i*1.55/duration for i in range(len(stops))]
    t1 = [(i*1.55+.77)/duration for i in range(len(stops))]
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="title desc">',
         '<title id="title">Contribution activity — space station expedition</title>',
         f'<desc id="desc">{escape(data["username"])}: {data["total"]} real contributions on {data["active_days"]} active days between {data["from"]} and {data["to"]}. A spacecraft visits each monthly station in chronological order. Each station shows its actual contribution total and active-day count; zero months remain zero.</desc>',
         panel_background(W,H,"station-expedition","#69e7f1"),
         '<path d="M25 54H1095" stroke="#34496e" stroke-opacity=".8"/>',
         '<circle cx="33" cy="27" r="5" fill="#7de5ff"/>',
         svg_text(48,32,"CONTRIBUTION ACTIVITY",19,"#eff6ff",weight="700"),
         svg_text(1086,32,"@"+data["username"].lower(),13,"#9cb6d0","end",mono=True),
         svg_text(31,81,"SPACE STATION EXPEDITION",13,"#75dff0",mono=True,weight="700"),
         svg_text(31,108,f'{data["total"]} contributions  ·  {data["active_days"]} active days',22,"#e9f5ff",weight="700"),
         svg_text(1086,107,f'{data["from"]}  —  {data["to"]}',13,"#a9bdd6","end",mono=True)]
    # Dashed flight corridor, with a rounded U-turn at the right of the map.
    for i,((x,y),(nx,ny)) in enumerate(zip(positions,positions[1:])):
        if y==ny:
            path=f'M{x:.1f} {y}H{nx:.1f}'
        else:
            path=f'M{x:.1f} {y}C{x+62:.1f} {y} {x+62:.1f} {ny} {nx:.1f} {ny}'
        out.append(f'<path d="{path}" stroke="#42698a" stroke-width="1.8" stroke-dasharray="4 7" fill="none" stroke-linecap="round"/>')
        # Segment becomes illuminated as the spacecraft completes this leg.
        arrival=t0[i+1]
        out.append(f'<path d="{path}" stroke="#64e3f2" stroke-width="2.5" stroke-opacity=".8" opacity="0" fill="none">')
        out.append(section_anim("opacity",[0,1,1,0],[0,arrival,0.985,1],duration,"discrete"))
        out.append('</path>')
        if y==ny:
            mid=(x+nx)/2
            direction=1 if nx>x else -1
            out.append(f'<path d="M{mid-4*direction:.1f} {y-3}L{mid+3*direction:.1f} {y}L{mid-4*direction:.1f} {y+3}" fill="none" stroke="#6a91b7" stroke-width="1.4"/>')
    peak=max((m["count"] for _,m in stops), default=0)
    for i,((key,m),(x,y)) in enumerate(zip(stops,positions)):
        count=m["count"]; active=m["active_days"]
        accent="#ffd28c" if count and count==peak else ("#65e7de" if count else "#657eaa")
        label=date.fromisoformat(key+"-01").strftime("%b '%y").upper()
        sy=y+30
        out.append(f'<g><title>{key}: {count} contributions across {active} active days</title>')
        out.append(f'<path d="M{x} {y}V{sy-14}" stroke="{accent}" stroke-opacity=".68" stroke-width="1.2"/>')
        # Station docking beacon, circle and orbit.
        out.append(f'<circle cx="{x}" cy="{y}" r="4.8" fill="{accent}" stroke="#10213a" stroke-width="1.5"/>')
        out.append(f'<circle cx="{x}" cy="{sy}" r="29" fill="#101c32" stroke="{accent}" stroke-opacity=".56" stroke-width="1.6"/>')
        out.append(f'<ellipse cx="{x}" cy="{sy}" rx="35" ry="10" transform="rotate(-22 {x} {sy})" fill="none" stroke="{accent}" opacity=".28"/>')
        out.append(f'<g transform="translate({x} {sy})" stroke="{accent}" stroke-width="1.8" stroke-linejoin="round" fill="#102439">')
        # Original orbital station: core, solar arrays and docking mast.
        out.append('<rect x="-25" y="-7" width="15" height="14" rx="2"/><rect x="10" y="-7" width="15" height="14" rx="2"/>'
                   '<path d="M-20 -7v14m5-14v14m-10-7H-10M15-7v14m5-14v14M10 0H25M-10 0H-7M7 0H10" fill="none" opacity=".7"/>'
                   '<rect x="-7" y="-14" width="14" height="28" rx="5"/>'
                   '<path d="M0 -14v-6m-5 1h10M-4 14l-4 5h16l-4-5" fill="none"/>'
                   f'<circle cx="0" cy="0" r="3.5" fill="{accent}" stroke="none"/></g>')
        # Glow ring, activated only during docking.
        a=t0[i]; b=min(t1[i],.98)
        if i==0: times=[0,b,b+.008,1]; values=[1,1,0,0]
        else: times=[0,a,a+.006,b,b+.008,1]; values=[0,0,1,1,0,0]
        out.append(f'<circle cx="{x}" cy="{sy}" r="34" fill="none" stroke="{accent}" stroke-width="2.6" opacity="{1 if i==0 else 0}">')
        out.append(section_anim("opacity",values,times,duration))
        out.append('</circle>')
        out.append(svg_text(x,sy+47,label,15,"#dce8f7","middle",weight="700"))
        out.append(svg_text(x,sy+71,f"{count:,}",23,accent,"middle",weight="700"))
        out.append(svg_text(x,sy+88,f'{active} active day'+('s' if active!=1 else ''),11.5,"#9fb2ce","middle",mono=True))
        out.append('</g>')
    # Ship stays docked for each station, then departs for the next. The U-turn
    # is traversed through sampled cubic points, not an instant diagonal jump.
    vals=[];times=[]
    def at(t,x,y):
        vals.append(f"{x:.3f} {y:.3f}");times.append(t/duration)
    at(0,*positions[0])
    for i,(x,y) in enumerate(positions):
        at(i*1.55+.77,x,y)
        if i+1<len(positions):
            nx,ny=positions[i+1]
            if y!=ny:
                for k in range(1,9):
                    u=k/9;v=1-u
                    xx=v**3*x+3*v*v*u*(x+62)+3*v*u*u*(x+62)+u**3*nx
                    yy=v**3*y+3*v*v*u*y+3*v*u*u*ny+u**3*ny
                    at(i*1.55+.77+.78*u,xx,yy)
            at((i+1)*1.55,nx,ny)
    at(duration,*positions[-1])
    out.append(f'<g transform="translate({positions[0][0]} {positions[0][1]})">')
    out.append(f'<animateTransform attributeName="transform" type="translate" values="{";".join(vals)}" keyTimes="{";".join(f"{t:.6f}" for t in times)}" dur="{duration:.6f}s" repeatCount="indefinite"/>')
    # A spaceship facing the direction of travel; no collisions and no attacks.
    out.append('<g>')
    # Rotate during the curved transfer. The separate inner group preserves position.
    if len(positions)>split:
        turn0=((split-1)*1.55+.77)/duration
        turn1=(split*1.55)/duration
        out.append(f'<animateTransform attributeName="transform" type="rotate" values="0;0;90;180;180" keyTimes="0;{turn0:.6f};{(turn0+turn1)/2:.6f};{turn1:.6f};1" dur="{duration:.6f}s" repeatCount="indefinite"/>')
    out.append('<path d="M-12 -4L-21 0L-12 4Z" fill="#f9b86a"><animate attributeName="opacity" values=".4;1;.4" dur=".45s" repeatCount="indefinite"/></path>'
               '<path d="M-13 -5L-6 -9L12 -2L17 0L12 2L-6 9L-13 5Z" fill="#e9f5ff" stroke="#70c9eb" stroke-width="1.1"/>'
               '<path d="M0 -3L8 0L0 3Z" fill="#1e8db5"/>'
               '<path d="M-6 -9L-12 -13L-10 -5M-6 9L-12 13L-10 5" fill="#82e3f5" stroke="#82e3f5" stroke-width="1"/>'
               '</g></g>')
    # Header telemetry changes at each actual chronological stop.
    cumulative=0
    for i,((key,m),_) in enumerate(zip(stops,positions)):
        cumulative+=m["count"]
        status=f'STATION {i+1:02d}/{len(stops):02d}  ·  {cumulative:,} CONTRIBUTIONS LOGGED'
        out.append(f'<g opacity="{1 if i==0 else 0}">')
        out.append(svg_text(1086,80,status,12,"#75e0f1","end",mono=True,weight="700"))
        if i==0 and len(stops)>1:
            out.append(section_anim("opacity",[1,0,0],[0,t0[1],1],duration,"discrete"))
        elif i==len(stops)-1:
            if i>0: out.append(section_anim("opacity",[0,1,1],[0,t0[i],1],duration,"discrete"))
        else:
            out.append(section_anim("opacity",[0,1,0,0],[0,t0[i],t0[i+1],1],duration,"discrete"))
        out.append('</g>')
    out += ['<path d="M26 464H1094" stroke="#34496e"/>',
            '<circle cx="38" cy="483" r="4.4" fill="#65e7de"/>',
            svg_text(50,488,"ACTIVE MONTH",11.5,"#a7c6df",mono=True),
            '<circle cx="175" cy="483" r="4.4" fill="#657eaa"/>',
            svg_text(187,488,"NO ACTIVITY",11.5,"#a7c6df",mono=True),
            '<circle cx="305" cy="483" r="4.4" fill="#ffd28c"/>',
            svg_text(317,488,"PEAK MONTH",11.5,"#a7c6df",mono=True),
            svg_text(1086,488,"REAL GITHUB DATA  ·  MONTHLY STOPS",11.5,"#a7c6df","end",mono=True),'</svg>']
    return "\n".join(out)+"\n"

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--username",default="AnjaliChaurasiya11")
    p.add_argument("--input",type=Path,help="Verified JSON snapshot for offline rendering")
    p.add_argument("--output",type=Path,default=Path("assets/contribution-expedition.svg"))
    p.add_argument("--data-output",type=Path,default=Path("assets/contributions.json"))
    args=p.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9-]{1,39}",args.username): p.error("Invalid GitHub username")
    if args.input:
        raw=json.loads(args.input.read_text())
        data=normalize(args.username,raw["days"],raw.get("source","Verified snapshot"),raw.get("total"))
    else: data=fetch(args.username)
    svg=render(data)
    for path,content in [(args.output,svg),(args.data_output,json.dumps(data,indent=2)+"\n")]:
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(content,encoding="utf-8")
    print(f"{data['total']} contributions, {data['active_days']} active days: {data['from']} to {data['to']}")
if __name__=="__main__":
    main()
