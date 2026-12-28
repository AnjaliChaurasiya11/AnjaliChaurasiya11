#!/usr/bin/env python3
"""Animate the existing transparent chibi artwork in a GitHub-friendly GIF.

The source artwork remains untouched. Each SVG frame places two clipped
layers of the same image, with a wrist pivot, eyelids, and stepping motion.
Dependencies: Python 3, Inkscape CLI, FFmpeg.
Run from any directory: python scripts/animate_chibi.py
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from math import cos, pi, sin
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
W, H = 1120, 320
FPS = 16
FRAMES = 128

def smooth(a: float, b: float, t: float) -> float:
    """Cubic eased transition, clamped to its interval."""
    u = min(1.0, max(0.0, (t-a)/(b-a)))
    return u*u*(3-2*u)

def make_frame(i: int, frames: int = FRAMES) -> str:
    t = i / frames
    # Say hello, take a few side steps toward the left, and return.
    outward = smooth(.33,.57,t)
    homeward = smooth(.62,.87,t)
    dx = -53*(outward-homeward)
    walk_window = (smooth(.33,.37,t)-smooth(.53,.57,t))+(smooth(.62,.66,t)-smooth(.83,.87,t))
    phase = 2*pi*(3*(t-.33)/.24 if t < .60 else 3*(t-.62)/.25)
    gait = walk_window*sin(phase)
    bounce = -1.7*(1-cos(2*pi*2*t)) - walk_window*(2.0+2.8*abs(cos(phase)))
    tilt = 1.25*sin(2*pi*t) + 1.2*gait
    # Alternating lower-leg rotation and slight lift at the ankle.
    left_angle, right_angle = 5.0*gait, -5.0*gait
    left_lift = -15*max(0,gait)
    right_lift = -15*max(0,-gait)
    wave_window = smooth(.01,.035,t)-smooth(.28,.33,t)
    wave_window += .6*(smooth(.88,.91,t)-smooth(.965,.997,t))
    hand_angle = 15.5*wave_window*sin(2*pi*5*t)
    ray_alpha = .52*wave_window*(.6+.4*cos(2*pi*5*t))
    # Brief, natural slow-closing/fast-opening blinks.
    blink = 0
    for centre in (.16,.51,.79,.94):
        blink = max(blink, smooth(centre-.014,centre-.003,t)-smooth(centre+.005,centre+.020,t))
    shadow_rx = 34 + bounce*.6
    body = (ASSETS / "anjali-chibi.png").as_uri()
    card = (ASSETS / "space" / "about-base.png").as_uri()
    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
      <defs>
        <clipPath id="left"><rect width="810" height="320"/></clipPath>
        <clipPath id="hand"><path d="M140 332H222L255 372L266 372L290 377L291 433L280 457L273 470L238 483L205 478L140 441Z"/></clipPath>
        <!-- Overlapping torso and separate trouser legs for a smooth stepping gait. -->
        <clipPath id="torso"><path clip-rule="evenodd" d="M0 0H977V1018H0Z M140 332H222L255 372L266 372L290 377L291 433L280 457L273 470L238 483L205 478L140 441Z"/></clipPath>
        <clipPath id="leg-left"><path d="M0 975H460L474 1065L498 1190L515 1340L539 1430L535 1609H0Z"/></clipPath>
        <clipPath id="leg-right"><path d="M456 975H977V1609H536V1430L514 1340L494 1190L471 1065Z"/></clipPath>
        <linearGradient id="lid" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#eab28c"/><stop offset="1" stop-color="#d99476"/></linearGradient>
        <linearGradient id="lid-r" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#e5ac82"/><stop offset="1" stop-color="#d89371"/></linearGradient>
      </defs>
      <image xlink:href="{card}" x="0" y="0" width="1120" height="320"/>
      <ellipse cx="{1002+dx:.3f}" cy="301.5" rx="{shadow_rx:.3f}" ry="3.5" fill="#080d14" opacity=".35"/>
      <g transform="translate({dx:.4f} {bounce:.4f}) rotate({tilt:.4f} 994 300)">
        <g transform="translate(900 12) scale(.181)">
          <g transform="translate(0 {right_lift:.3f}) rotate({right_angle:.3f} 550 995)">
            <image xlink:href="{body}" width="977" height="1609" clip-path="url(#leg-right)"/>
          </g>
          <g transform="translate(0 {left_lift:.3f}) rotate({left_angle:.3f} 420 995)">
            <image xlink:href="{body}" width="977" height="1609" clip-path="url(#leg-left)"/>
          </g>
          <image xlink:href="{body}" width="977" height="1609" clip-path="url(#torso)"/>
          <g transform="rotate({hand_angle:.4f} 250 464)">
            <image xlink:href="{body}" width="977" height="1609" clip-path="url(#hand)"/>
          </g>
          <!-- Closed eyelids preserve the original clear-glasses frames and eyebrows. -->
          <g opacity="{blink:.4f}">
            <path d="M351 235 Q370 211 402 228 Q426 239 426 259 Q423 280 410 283 Q379 288 361 271 Q350 256 351 235Z" fill="url(#lid)"/>
            <path d="M481 284 Q497 260 526 261 Q557 265 570 283 Q563 307 548 315 Q519 318 495 305 Q480 295 481 284Z" fill="url(#lid-r)"/>
            <path d="M354 250 Q375 269 397 266 Q416 264 425 253 M482 286 Q505 301 528 304 Q550 303 565 291" fill="none" stroke="#4b2d28" stroke-width="4.8" stroke-linecap="round"/>
            <path d="M354 251l-6 -6 M565 291l7 -4" stroke="#4b2d28" stroke-width="3" fill="none" stroke-linecap="round"/>
          </g>
        </g>
        <g stroke="#58d8cb" stroke-width="1.6" stroke-linecap="round" opacity="{ray_alpha:.4f}">
          <path d="M924 77l-6 -4 M922 85l-7 0 M927 70l-3 -5"/>
        </g>
      </g>
    </svg>'''

def run(command: list[str]) -> None:
    subprocess.run(command, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

def render(args: argparse.Namespace) -> None:
    for dep in ("inkscape","ffmpeg"):
        if not shutil.which(dep): raise SystemExit(f"Required executable not found: {dep}")
    for name in ("space/about-base.png", "anjali-chibi.png"):
        if not (ASSETS/name).is_file(): raise SystemExit(f"Missing asset: {name}")
    with tempfile.TemporaryDirectory(prefix="chibi-frames-") as tmp:
        folder = Path(tmp)
        def frame(i: int) -> None:
            svg=folder/f"frame-{i:03}.svg"
            png=folder/f"frame-{i:03}.png"
            svg.write_text(make_frame(i),encoding="utf-8")
            run(["inkscape",str(svg),f"--export-filename={png}"])
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            list(pool.map(frame,range(FRAMES)))
        # Palette computed across the entire animation; no color flicker.
        args.output.parent.mkdir(parents=True,exist_ok=True)
        pattern=str(folder/"frame-%03d.png")
        palette=str(folder/"palette.png")
        run(["ffmpeg","-v","error","-y","-framerate",str(FPS),"-i",pattern,
            "-vf","palettegen=max_colors=256:stats_mode=full","-frames:v","1",palette])
        run(["ffmpeg","-v","error","-y","-framerate",str(FPS),"-i",pattern,"-i",palette,
            "-lavfi","paletteuse=dither=none:diff_mode=rectangle",
            "-loop","0",str(args.output)])
    print(f"Saved {args.output} ({FRAMES} frames, {FPS} fps)")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,default=ASSETS/"anjali-about-card.gif")
    p.add_argument("--workers",type=int,default=4)
    p.add_argument("--sample",type=int,help="Write one SVG test frame without rendering the GIF.")
    a=p.parse_args()
    if a.sample is None: render(a)
    else: a.output.write_text(make_frame(a.sample),encoding="utf-8")
