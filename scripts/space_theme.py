"""Shared, deterministic sci-fi dashboard background for profile graphics."""
from random import Random
from hashlib import sha256

ACCENT = "#69e7f1"
INK = "#edf5ff"
MUTED = "#b7c9e1"
BORDER = "#30466e"

def panel_background(w=1120,h=176,seed="space",accent=ACCENT,orbit=True):
    rng=Random(int(sha256(seed.encode()).hexdigest()[:12],16))
    s=[f'''<defs>
      <linearGradient id="space-bg" x1="0%" y1="0%" x2="100%" y2="100%">
        <stop stop-color="#07101f"/><stop offset=".56" stop-color="#111a33"/><stop offset="1" stop-color="#0a1020"/>
      </linearGradient>
      <radialGradient id="space-nebula" cx="83%" cy="34%" r="68%">
        <stop stop-color="#564090" stop-opacity=".27"/><stop offset=".55" stop-color="#235b91" stop-opacity=".13"/><stop offset="1" stop-color="#081120" stop-opacity="0"/>
      </radialGradient>
      <radialGradient id="space-teal" cx="0%" cy="100%" r="60%">
        <stop stop-color="#136c85" stop-opacity=".16"/><stop offset="1" stop-color="#101426" stop-opacity="0"/>
      </radialGradient>
      <clipPath id="space-clip"><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="17"/></clipPath>
    </defs><rect width="{w}" height="{h}" rx="18" fill="#080f1b"/>
    <g clip-path="url(#space-clip)">
      <rect x="1" y="1" width="{w-2}" height="{h-2}" fill="url(#space-bg)"/>
      <rect x="1" y="1" width="{w-2}" height="{h-2}" fill="url(#space-nebula)"/>
      <rect x="1" y="1" width="{w-2}" height="{h-2}" fill="url(#space-teal)"/>''']
    for _ in range(max(30,int(w*h/4500))):
        x,y=rng.randint(8,w-8),rng.randint(8,h-8)
        r=rng.choice([.6,.7,.9,1.1,1.5]); opacity=rng.uniform(.12,.45)
        # Keep central copy especially clear; stars are strongest near the edge.
        if .15*w < x < .85*w: opacity*=.43
        s.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{rng.choice(["#d2e9ff","#95c9ff","#ddc4ff"])}" opacity="{opacity:.3f}"/>')
    if orbit:
        s.append(f'<g stroke="{accent}" fill="none" opacity=".12"><ellipse cx="{w-39}" cy="{h*.42:.1f}" rx="{w*.19:.0f}" ry="{max(24,h*.35):.1f}" transform="rotate(-26 {w-39} {h*.42:.1f})"/><ellipse cx="{w-20}" cy="{h*.49:.1f}" rx="{w*.26:.0f}" ry="{max(30,h*.49):.1f}" transform="rotate(-26 {w-20} {h*.49:.1f})"/></g>')
    s.append(f'''</g><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="17" fill="none" stroke="{BORDER}" stroke-width="1.5"/>
      <path d="M20 27V20Q20 13 27 13H53 M{w-53} {h-13}H{w-27}Q{w-20} {h-13} {w-20} {h-20}V{h-27}" fill="none" stroke="{accent}" stroke-width="1.6" stroke-linecap="round" opacity=".7"/>''')
    return "\n".join(s)
