#!/usr/bin/env python3
"""Generate a script-free, animated contribution shooter from GitHub's calendar."""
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

LEVEL = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2,
         "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
COLORS = ("#26313d", "#17627e", "#2489ad", "#65d8e3", "#ffcf6c")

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
    headers = {"User-Agent":"Anjali-Contribution-Shooter/1.0",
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
    days=data["days"]
    first=date.fromisoformat(data["from"])
    start=first-timedelta(days=(first.weekday()+1)%7)
    x0,y0,dx,dy,cell=77,113,18.8,18,14.6
    ship_y=270
    any_active=[]
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="328" viewBox="0 0 1120 328" role="img" aria-labelledby="title desc">',
         '<title id="title">Animated GitHub contribution activity</title>',
         f'<desc id="desc">{escape(data["username"])} had {data["total"]} contributions across {data["active_days"]} days from {data["from"]} to {data["to"]}. A small spaceship travels horizontally and shoots real active cells. Hit score is animation-only.</desc>',
         '<rect x="1" y="1" width="1118" height="326" rx="16" fill="#10161e" stroke="#303a49"/>',
         '<rect x="1" y="1" width="1118" height="48" rx="16" fill="#19212c"/>',
         '<rect x="1" y="33" width="1118" height="16" fill="#19212c"/>',
         '<path d="M1 49H1119" stroke="#303a49"/>',
         '<rect x="30" y="18" width="12" height="12" rx="2" fill="#52c7f0"/>',
         svg_text(52,29,"CONTRIBUTION ACTIVITY",17,"#f0f6fc",weight="700"),
         svg_text(1085,29,"@"+data["username"].lower(),13,"#93a4b8","end",mono=True),
         svg_text(30,77,f"{data['total']} contributions  ·  {data['active_days']} active days",16,"#f0f6fc",weight="700"),
         svg_text(1085,76,f"{data['from']} — {data['to']}",12,"#a3afc0","end",mono=True)]
    last_month=None
    last_label_col=-999
    for day in days:
        d=date.fromisoformat(day["date"]); off=(d-start).days
        col,row=divmod(off,7); x=x0+col*dx; y=y0+row*dy
        if d.month!=last_month:
            # Avoid two labels in the same week, but retain true calendar position.
            if d.day==1 or (day is days[0] and d.day<=24):
                if col-last_label_col>=2:
                    out.append(svg_text(round(x,2),101,d.strftime("%b"),11,"#91a2b5",mono=True))
                    last_label_col=col
            last_month=d.month
        lev=day["level"]; n=day["count"]
        out.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{cell}" height="{cell}" rx="2" fill="{COLORS[lev]}"><title>{d}: {n} contribution{"s" if n!=1 else ""}</title></rect>')
        if n: any_active.append((x+cell/2,y+cell/2,n,d.isoformat()))
    for label,row in [("MON",1),("WED",3),("FRI",5)]:
        out.append(svg_text(58,int(y0+row*dy+11),label,10,"#8c9bad","end",mono=True))
    # Space lane. Only 18 representative real active days are animated on dense calendars.
    if len(any_active)>18:
        targets=[any_active[round(i*(len(any_active)-1)/17)] for i in range(18)]
    else: targets=any_active
    out+=['<path d="M77 247H1080" stroke="#202b39" stroke-dasharray="3 5"/>',
          '<path d="M77 289H1080" stroke="#2a3848"/>']
    count=len(targets)
    duration=max(5, count*1.22+1.6)
    if targets:
        xs=[t[0] for t in targets]
        vals=[f"{xs[0]:.2f} {ship_y}"]; times=[0]
        # Ship travels to each target, settles, then fires straight upward.
        for i,x in enumerate(xs):
            start_t=i*1.22
            if i>0:
                vals.append(f"{xs[i-1]:.2f} {ship_y}");times.append(start_t/duration)
            vals.append(f"{x:.2f} {ship_y}");times.append((start_t+.46)/duration)
            vals.append(f"{x:.2f} {ship_y}");times.append((start_t+1.13)/duration)
        vals.append(f"{xs[0]:.2f} {ship_y}"); times.append(1)
        out.append(f'<g transform="translate({xs[0]:.2f} {ship_y})">')
        out.append(f'<animateTransform attributeName="transform" type="translate" values="{";".join(vals)}" keyTimes="{";".join(f"{f:.6f}" for f in times)}" dur="{duration:.6f}s" repeatCount="indefinite"/>')
    else:
        out.append(f'<g transform="translate(570 {ship_y})">')
    # Distinct original pixel-inspired spacecraft.
    out += ['<path d="M0 -19L7 -7L17 8L8 5L5 13H-5L-8 5L-17 8L-7 -7Z" fill="#e7f1ff" stroke="#76b7db" stroke-width="1.4"/>',
            '<path d="M0 -10L4 -2L0 4L-4 -2Z" fill="#23c7ef"/>',
            '<path d="M-5 13L0 21L5 13Z" fill="#f9b86a">',
            '<animate attributeName="opacity" values=".48;1;.48" dur="0.38s" repeatCount="indefinite"/></path></g>']
    hit_times=[]
    for i,(x,y,n,day) in enumerate(targets):
        # Every projectile and impact has the same overall loop period.
        begin=(i*1.22+.49)/duration
        hit=(i*1.22+.93)/duration
        fade=(i*1.22+1.10)/duration
        hit_times.append(hit)
        out.append(f'<rect x="{x-1.3:.2f}" y="{ship_y-23}" width="2.6" height="9" rx="1" fill="#71ecff" opacity="0">')
        out.append(section_anim("y",[ship_y-23,ship_y-23,round(y-4,2),round(y-4,2),ship_y-23],[0,begin,hit,fade,1],duration))
        out.append(section_anim("opacity",[0,0,1,1,0,0],[0,begin,begin+.002,hit,hit+.002,1],duration))
        out.append('</rect>')
        out.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="4" stroke="#ffd370" stroke-width="1.4" fill="none" opacity="0">')
        out.append(section_anim("r",[4,4,11,11],[0,hit,fade,1],duration))
        out.append(section_anim("opacity",[0,0,1,0,0],[0,hit,hit+.002,fade,1],duration))
        out.append('</circle>')
    # Real data legend and animated game score are explicitly separate.
    out += [svg_text(30,310,f"SPACE RUN  /  {count} TARGETS",11,"#a5b3c6",mono=True),
            svg_text(260,310,"HITS",11,"#a5b3c6",mono=True)]
    for k in range(count+1):
        out.append(f'<text x="308" y="310" font-size="12" fill="#73dfff" font-family="monospace" font-weight="bold" opacity="{1 if k==0 else 0}">{k:02d}/{count:02d}')
        if count:
            if k==0: out.append(section_anim("opacity",[1,0,0],[0,hit_times[0],1],duration,"discrete"))
            elif k==count: out.append(section_anim("opacity",[0,1,1],[0,hit_times[-1],1],duration,"discrete"))
            else: out.append(section_anim("opacity",[0,1,0,0],[0,hit_times[k-1],hit_times[k],1],duration,"discrete"))
        out.append('</text>')
    out.append(svg_text(815,310,"LESS",11,"#9ca9b8",mono=True))
    for k,c in enumerate(COLORS):
        out.append(f'<rect x="{860+k*19}" y="299" width="14" height="14" rx="2" fill="{c}"/>')
    out.append(svg_text(961,310,"MORE",11,"#9ca9b8",mono=True))
    out.append(svg_text(1085,310,"GITHUB DATA",11,"#75cfe8","end",mono=True))
    out.append('</svg>')
    return "\n".join(out)+"\n"

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--username",default="AnjaliChaurasiya11")
    p.add_argument("--input",type=Path,help="Verified JSON snapshot for offline rendering")
    p.add_argument("--output",type=Path,default=Path("assets/contribution-shooter.svg"))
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
