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
    from random import Random
    from math import atan2, degrees
    # Preserve real chronologically ordered months, counts, and activity totals.
    months = {}
    for day in data['days']:
        m=months.setdefault(day['date'][:7],{'count':0,'active_days':0})
        m['count']+=day['count'];m['active_days']+=int(day['count']>0)
    stops=list(months.items());n=len(stops)
    if not 1<=n<=13: raise ValueError('Unexpected number of monthly stations')
    assert sum(m['count'] for _,m in stops)==data['total']
    assert sum(m['active_days'] for _,m in stops)==data['active_days']
    W,H=1120,790
    # Irregular but deliberately collision-free constellation. Stable randomness
    # means a daily contribution refresh won't reshuffle the same month's route.
    rng=Random('anjali-station-constellation-'+stops[0][0]);positions=[];rows=[]
    counts=[(n+2)//3,(n+1)//3,n//3]
    for row,k in enumerate(counts):
        if not k: continue
        xs=[560] if k==1 else [125+j*870/(k-1) for j in range(k)]
        if row%2: xs.reverse()
        for x in xs:
            positions.append((round(x+rng.randint(-40,40),2),162+row*205+rng.randint(-32,32)))
            rows.append(row)
    dwell=0.67; travel=1.13; period=dwell+travel
    arrive=[i*period for i in range(n)]
    retstart=arrive[-1]+dwell
    return_time=4.65;duration=retstart+return_time
    t0=[t/duration for t in arrive];t1=[(t+dwell)/duration for t in arrive]
    def cubic(a,b,c,d,u):
        v=1-u
        return tuple(v**3*a[i]+3*v*v*u*b[i]+3*v*u*u*c[i]+u**3*d[i] for i in (0,1))
    def tangent(a,b,c,d,u):
        v=1-u
        return tuple(3*v*v*(b[i]-a[i])+6*v*u*(c[i]-b[i])+3*u*u*(d[i]-c[i]) for i in (0,1))
    def fmt(p):return f'{p[0]:.2f} {p[1]:.2f}'
    def cmd(segment):
        a,b,c,d=segment
        return f'M{fmt(a)}C{fmt(b)} {fmt(c)} {fmt(d)}'
    legs=[]
    for i,(a,d) in enumerate(zip(positions,positions[1:])):
        x,y=a;nx,ny=d; direction=1 if rows[i]%2==0 else -1
        if rows[i]==rows[i+1]:
            dx=nx-x; b=(x+dx*.37,y);c=(nx-dx*.37,ny)
        else:
            # Bank around the outer edge with horizontal tangents at the docks.
            edge=1090 if direction==1 else 30
            b=(edge,y);c=(edge,ny)
        legs.append((a,b,c,d))
    # Return outside the clipped map, then approach the first dock from the left.
    last=positions[-1];first=positions[0];dirlast=1 if rows[-1]%2==0 else -1
    edge=1160 if dirlast==1 else -40
    outer=1220 if dirlast==1 else -100
    # Four joined cubic arcs follow a complete closed flight corridor. The
    # off-map portion stays invisible rather than teleporting or snapping.
    return_legs=[(last,(edge,last[1]),(outer,last[1]),(outer,last[1]+55)),
                 ((outer,last[1]+55),(outer,840),(outer,850),(560,850)),
                 ((560,850),(-100,850),(-100,780),(-100,first[1]+60)),
                 ((-100,first[1]+60),(-100,first[1]),(first[0]-80,first[1]),first)]
    if dirlast==-1:
        # For rare short calendars the final station faces left. Return along
        # that side and enter along the same initial tangent.
        return_legs=[(last,(-20,last[1]),(-100,last[1]),(-100,last[1]-45)),
                     ((-100,last[1]-45),(-100,first[1]-110),(-100,first[1]-65),(-100,first[1])),
                     ((-100,first[1]),(-40,first[1]),(first[0]-65,first[1]),first)]
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="title desc">',
         '<title id="title">Contribution activity — space station constellation</title>',
         f'<desc id="desc">{escape(data["username"])}: {data["total"]} real contributions on {data["active_days"]} active days between {data["from"]} and {data["to"]}. Monthly stations form an irregular constellation. A spacecraft visits them chronologically, departs beyond the map, and returns smoothly to the starting dock.</desc>',
         panel_background(W,H,'station-constellation','#69e7f1'),
         '<defs><clipPath id="flight-window"><rect x="8" y="114" width="1104" height="629" rx="10"/></clipPath></defs>',
         '<path d="M25 54H1095" stroke="#34496e" stroke-opacity=".8"/>',
         '<circle cx="33" cy="27" r="5" fill="#7de5ff"/>',
         svg_text(48,32,'CONTRIBUTION ACTIVITY',19,'#eff6ff',weight='700'),
         svg_text(1086,32,'@'+data['username'].lower(),13,'#9cb6d0','end',mono=True),
         svg_text(31,81,'ORBITAL CONTRIBUTION CONSTELLATION',13,'#75dff0',mono=True,weight='700'),
         svg_text(31,107,f'{data["total"]} contributions  ·  {data["active_days"]} active days',22,'#e9f5ff',weight='700'),
         svg_text(1086,107,f'{data["from"]}  —  {data["to"]}',13,'#a9bdd6','end',mono=True)]
    out.append('<g clip-path="url(#flight-window)">')
    for i,segment in enumerate(legs):
        d=cmd(segment)
        out.append(f'<path d="{d}" stroke="#41698a" stroke-width="1.7" stroke-dasharray="4 7" fill="none" stroke-linecap="round"/>')
        out.append(f'<path d="{d}" stroke="#66e9ed" stroke-width="2.2" stroke-opacity=".8" opacity="0" fill="none">')
        out.append(section_anim('opacity',[0,0,1,1,0,0],[0,t0[i+1]-.025,t0[i+1],retstart/duration,min(retstart/duration+.08,.9),1],duration))
        out.append('</path>')
    # Visible portions of the departing and incoming corridors.
    for seg in (return_legs[0],return_legs[-1]):
        out.append(f'<path d="{cmd(seg)}" stroke="#63809d" stroke-width="1.5" stroke-dasharray="3 9" fill="none" opacity=".48"/>')
    out.append('</g>')
    peak=max((m['count'] for _,m in stops),default=0)
    for i,((key,m),(x,y)) in enumerate(zip(stops,positions)):
        count=m['count'];active=m['active_days'];accent='#ffd28c' if count and count==peak else ('#65e7de' if count else '#697fa8')
        label=date.fromisoformat(key+'-01').strftime("%b '%y").upper();sy=y+30
        out.append(f'<g><title>{key}: {count} contributions across {active} active days</title>')
        out.append(f'<path d="M{x} {y}V{sy-14}" stroke="{accent}" stroke-opacity=".65" stroke-width="1.2"/>')
        out.append(f'<circle cx="{x}" cy="{y}" r="4.8" fill="{accent}" stroke="#10213a" stroke-width="1.5"/>')
        out.append(f'<circle cx="{x}" cy="{sy}" r="29" fill="#101c32" stroke="{accent}" stroke-opacity=".65" stroke-width="1.7"/>')
        # Each station has a slightly different orbital angle and beacon detail.
        angle=rng.randint(-35,35)
        out.append(f'<ellipse cx="{x}" cy="{sy}" rx="38" ry="12" transform="rotate({angle} {x} {sy})" fill="none" stroke="{accent}" opacity=".38"/>')
        out.append(f'<g transform="translate({x} {sy})" stroke="{accent}" stroke-width="1.8" stroke-linejoin="round" fill="#102439">')
        out.append('<rect x="-27" y="-8" width="17" height="16" rx="2"/><rect x="10" y="-8" width="17" height="16" rx="2"/>'
                   '<path d="M-21 -8v16m5-16v16m-11-8H-10M16-8v16m5-16v16M10 0H27M-10 0H-7M7 0H10" fill="none" opacity=".7"/>'
                   '<rect x="-7" y="-14" width="14" height="28" rx="5"/>'
                   '<path d="M0 -14v-6m-5 1h10M-4 14l-4 5h16l-4-5" fill="none"/>'
                   f'<circle cx="0" cy="0" r="3.5" fill="{accent}" stroke="none"/></g>')
        if i==0:
            times=[0,t1[i],t1[i]+.012,.98,1];values=[1,1,0,0,1]
        else:
            a=t0[i];b=t1[i];times=[0,a-.012,a,b,b+.012,1];values=[0,0,1,1,0,0]
        out.append(f'<circle cx="{x}" cy="{sy}" r="35" fill="none" stroke="{accent}" stroke-width="2.6" opacity="{1 if i==0 else 0}">')
        out.append(section_anim('opacity',values,times,duration));out.append('</circle>')
        out.append(svg_text(x,sy+44,label,16,'#dce8f7','middle',weight='700'))
        out.append(svg_text(x,sy+68,f'{count:,}',23,accent,'middle',weight='700'))
        out.append(svg_text(x,sy+86,f'{active} active day'+('s' if active!=1 else ''),12,'#9fb2ce','middle',mono=True));out.append('</g>')
    # Sample cubic curves with tangent-based attitude, retaining dwell stops.
    # Explicit animation keyframes ensure the last translation equals the first.
    vals=[];times=[];angles=[]
    def frame(t,p,angle):
        if angles:
            while angle-angles[-1]>180: angle-=360
            while angle-angles[-1]<-180: angle+=360
        vals.append(fmt(p));times.append(t/duration);angles.append(angle)
    def heading(seg,u):
        dx,dy=tangent(*seg,u)
        return degrees(atan2(dy,dx))
    frame(0,first,0)
    for i,p in enumerate(positions):
        h=heading(legs[i],0) if i<len(legs) else heading(return_legs[0],0)
        frame(arrive[i]+dwell,p,h)
        if i<len(legs):
            seg=legs[i]
            for k in range(1,25):
                u=k/24;frame(arrive[i]+dwell+travel*u,cubic(*seg,u),heading(seg,u))
    # Keep the return outside the visible map yet use it as part of the real
    # timeline. More time is allotted to the long outside transit.
    fractions=([.20,.34,.30,.16] if len(return_legs)==4 else [.35,.4,.25]);elapsed=retstart
    for seg,fraction in zip(return_legs,fractions):
        for k in range(1,33):
            u=k/32;frame(elapsed+return_time*fraction*u,cubic(*seg,u),heading(seg,u))
        elapsed+=return_time*fraction
    assert vals[0]==vals[-1] and abs(times[-1]-1)<1e-8
    assert all(a<b for a,b in zip(times,times[1:])), 'Non-monotonic keyframes'
    assert abs((angles[-1]-angles[0])%360)<1e-6 or abs((angles[0]-angles[-1])%360)<1e-6
    keytimes=';'.join(f'{t:.7f}' for t in times)
    out.append(f'<g clip-path="url(#flight-window)"><g transform="translate({fmt(first)})"><animateTransform attributeName="transform" type="translate" values="{";".join(vals)}" keyTimes="{keytimes}" dur="{duration:.6f}s" repeatCount="indefinite"/>')
    out.append(f'<g><animateTransform attributeName="transform" type="rotate" values="{";".join(f"{a:.4f}" for a in angles)}" keyTimes="{keytimes}" dur="{duration:.6f}s" repeatCount="indefinite"/>')
    out.append('<path d="M-15 -5L-29 0L-15 5Z" fill="#f9b86a"><animate attributeName="opacity" values=".3;1;.3" dur=".48s" repeatCount="indefinite"/></path>'
               '<path d="M-15 -6L-6 -11L14 -3L20 0L14 3L-6 11L-15 6Z" fill="#e9f5ff" stroke="#70c9eb" stroke-width="1.2"/>'
               '<path d="M0 -4L9 0L0 4Z" fill="#198bae"/>'
               '<path d="M-6 -11L-14 -16L-12 -6M-6 11L-14 16L-12 6" fill="#82e3f5" stroke="#82e3f5" stroke-width="1"/>'
               '</g></g></g>')
    cumulative=0
    for i,(key,m) in enumerate(stops):
        cumulative+=m['count'];end=t0[i+1] if i+1<n else retstart/duration
        status=f'STATION {i+1:02d}/{n:02d}  ·  {cumulative:,} CONTRIBUTIONS LOGGED'
        out.append(f'<g opacity="{1 if i==0 else 0}">');out.append(svg_text(1086,80,status,12,'#75e0f1','end',mono=True,weight='700'))
        if i==0:out.append(section_anim('opacity',[1,0,0,1],[0,end,.999,1],duration,'discrete'))
        else:out.append(section_anim('opacity',[0,1,0,0],[0,t0[i],end,1],duration,'discrete'))
        out.append('</g>')
    out.append('<g opacity="0">'+svg_text(1086,80,'RETURNING TO LAUNCH STATION',12,'#75e0f1','end',mono=True,weight='700')+section_anim('opacity',[0,1,1,0],[0,retstart/duration,.999,1],duration,'discrete')+'</g>')
    out+=['<path d="M26 746H1094" stroke="#34496e"/>','<circle cx="38" cy="766" r="4.4" fill="#65e7de"/>',svg_text(50,771,'ACTIVE MONTH',11.5,'#a7c6df',mono=True),'<circle cx="175" cy="766" r="4.4" fill="#697fa8"/>',svg_text(187,771,'NO ACTIVITY',11.5,'#a7c6df',mono=True),'<circle cx="305" cy="766" r="4.4" fill="#ffd28c"/>',svg_text(317,771,'PEAK MONTH',11.5,'#a7c6df',mono=True),svg_text(1086,771,'REAL GITHUB DATA  ·  CONTINUOUS ORBIT',11.5,'#a7c6df','end',mono=True),'</svg>']
    return '\n'.join(out)+'\n'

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
