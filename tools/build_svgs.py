#!/usr/bin/env python3
"""Generates the animated SVG images used in README.md (no dependencies).

    python tools/build_svgs.py      -> writes assets/*.svg

GitHub READMEs cannot run JavaScript, so every "3D" effect is precomputed here:
the globe, orbit and floor grid are real 3D points projected to 2D, frame by frame,
and played back with SVG <animate> tags. Edit the constants below and re-run.
"""
import math
import os
import random

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")
os.makedirs(OUT, exist_ok=True)

# Palette
BG_TOP, BG_BOT = "#060914", "#121a3d"
CYAN, PINK, VIOLET, GOLD, MUTED = "#4cc9f0", "#f72585", "#7b2cbf", "#ffd166", "#9fb3ff"
SANS = "'Segoe UI Black','Arial Black','Helvetica Neue',Arial,sans-serif"
MONO = "'Cascadia Code','SFMono-Regular',Consolas,'Liberation Mono',monospace"

f1 = lambda v: f"{v:.1f}".rstrip("0").rstrip(".")


def defs_common(w, h):
    return f"""
  <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="{BG_TOP}"/><stop offset="1" stop-color="{BG_BOT}"/>
  </linearGradient>
  <linearGradient id="face" x1="0" y1="0" x2="1" y2="0" gradientUnits="objectBoundingBox" spreadMethod="reflect">
    <stop offset="0" stop-color="{CYAN}"/><stop offset=".45" stop-color="#ffffff"/>
    <stop offset=".55" stop-color="#ffffff"/><stop offset="1" stop-color="{PINK}"/>
    <animateTransform attributeName="gradientTransform" type="translate" values="0 0;2 0" dur="10s" repeatCount="indefinite"/>
  </linearGradient>
  <filter id="glow" x="-30%" y="-30%" width="160%" height="160%">
    <feGaussianBlur stdDeviation="2.2" result="b"/>
    <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
  <filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="18"/></filter>
  <clipPath id="card"><rect width="{w}" height="{h}" rx="18"/></clipPath>"""


def extruded(text, x, y, size, length, depth=10, anchor="start"):
    """3D block letters: `depth` copies stacked diagonally behind a gradient front face."""
    out = []
    for i in range(depth, 0, -1):
        t = i / depth
        r = int(0x2b + (0x7b - 0x2b) * (1 - t)); g = int(0x0a + (0x2c - 0x0a) * (1 - t)); b = int(0x3d + (0xbf - 0x3d) * (1 - t))
        out.append(f'<text x="{f1(x + i * 0.9)}" y="{f1(y + i * 0.9)}" fill="#{r:02x}{g:02x}{b:02x}">{text}</text>')
    out.append(f'<text x="{x}" y="{y}" fill="url(#face)" stroke="#ffffff" stroke-opacity=".35" stroke-width=".6">{text}</text>')
    return (f'<g font-family="{SANS}" font-weight="900" font-size="{size}" text-anchor="{anchor}" '
            '>'
            + "".join(o.replace("<text ", f'<text textLength="{length}" lengthAdjust="spacingAndGlyphs" ') for o in out) + "</g>")


def stars(rng, n, w, ymax):
    s = []
    for _ in range(n):
        x, y, r = rng.uniform(10, w - 10), rng.uniform(10, ymax), rng.choice([0.6, 0.8, 1, 1.2, 1.5])
        lo, dur, beg = rng.uniform(.15, .5), rng.uniform(2, 6), rng.uniform(0, 5)
        s.append(f'<circle cx="{f1(x)}" cy="{f1(y)}" r="{r}" fill="#fff" opacity="{lo:.2f}">'
                 f'<animate attributeName="opacity" values="{lo:.2f};1;{lo:.2f}" dur="{dur:.1f}s" begin="{beg:.1f}s" repeatCount="indefinite"/></circle>')
    return "".join(s)


def floor(w, h, horizon, vx, K=100.0, lines=22, frames=10, dur=2.4):
    """Perspective grid that scrolls toward the viewer (horizontal lines move, verticals are static)."""
    vals = []
    for fr in range(frames + 1):
        o = fr / frames
        d = []
        for k in range(lines):
            z = (k + 1) - o
            y = min(horizon + K / max(z, 0.01), h + 30)
            d.append(f"M0 {f1(y)}H{w}")
        vals.append("".join(d))
    vert = "".join(f"M{vx} {horizon}L{f1(vx + K * 1.3 * X)} {f1(horizon + K * 1.3)}" for X in range(-14, 15))
    return f"""
  <linearGradient id="fade" x1="0" y1="{horizon}" x2="0" y2="{h}" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".35" stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="1"/>
  </linearGradient>
  <mask id="floormask"><rect x="0" y="{horizon}" width="{w}" height="{h - horizon}" fill="url(#fade)"/></mask>
</defs>
<g mask="url(#floormask)" stroke="{PINK}" stroke-width="1.2" fill="none" opacity=".75">
  <path d="{vert}"/>
  <path d="{vals[0]}"><animate attributeName="d" dur="{dur}s" repeatCount="indefinite" values="{';'.join(vals)}"/></path>
</g>
<ellipse cx="{vx}" cy="{horizon}" rx="{w * 0.42}" ry="10" fill="{PINK}" opacity=".35" filter="url(#soft)"/>
<line x1="0" y1="{horizon}" x2="{w}" y2="{horizon}" stroke="{PINK}" stroke-opacity=".6"/>"""


class View:
    """Orthographic camera: spin about the globe axis, tilt toward the viewer, then roll on screen."""
    def __init__(self, cx, cy, tilt=20, roll=-14):
        self.cx, self.cy = cx, cy
        self.a, self.b = math.radians(tilt), math.radians(roll)

    def project(self, x, y, z):
        y2 = y * math.cos(self.a) - z * math.sin(self.a)
        z2 = y * math.sin(self.a) + z * math.cos(self.a)
        X = x * math.cos(self.b) - y2 * math.sin(self.b)
        Y = x * math.sin(self.b) + y2 * math.cos(self.b)
        return self.cx + X, self.cy - Y, z2


def sphere_pt(R, lat, lon):
    return (R * math.cos(lat) * math.sin(lon), R * math.sin(lat), R * math.cos(lat) * math.cos(lon))


def split_static(pts):
    """Polyline of (x, y, z) -> (front path, back path), split where it crosses the limb."""
    front, back, cur, side = [], [], [], None
    for p in pts:
        s = p[2] >= 0
        if side is not None and s != side:
            (front if side else back).append(cur); cur = [cur[-1]]
        cur.append(p); side = s
    if cur:
        (front if side else back).append(cur)
    mk = lambda runs: "".join("M" + "L".join(f"{f1(p[0])} {f1(p[1])}" for p in r) for r in runs if len(r) > 1)
    return mk(front), mk(back)


def globe(view, R, meridians=12, segs=16, frames=6, dur=2.0):
    """Wireframe Earth. Meridians repeat every 360/meridians degrees, so only that slice of the
    spin is animated and looped. Every segment exists in every frame (zero length when hidden),
    which keeps the path structure identical so the browser can interpolate smoothly."""
    period = 2 * math.pi / meridians
    fr_front, fr_back = [], []
    for fr in range(frames + 1):
        phi = period * fr / frames
        F, B = [], []
        for m in range(meridians):
            lon = m * period + phi
            pts = [view.project(*sphere_pt(R, -math.pi / 2 + math.pi * i / segs, lon)) for i in range(segs + 1)]
            for p, q in zip(pts, pts[1:]):
                seg = f"M{f1(p[0])} {f1(p[1])}L{f1(q[0])} {f1(q[1])}"
                dot = f"M{f1(p[0])} {f1(p[1])}L{f1(p[0])} {f1(p[1])}"
                vis = (p[2] + q[2]) / 2 >= 0
                F.append(seg if vis else dot); B.append(dot if vis else seg)
        fr_front.append("".join(F)); fr_back.append("".join(B))
    par_f, par_b = [], []
    for lat in (-60, -30, 0, 30, 60):
        pts = [view.project(*sphere_pt(R, math.radians(lat), 2 * math.pi * i / 72)) for i in range(73)]
        a, b = split_static(pts); par_f.append(a); par_b.append(b)
    anim = lambda vals: f'<animate attributeName="d" dur="{dur}s" repeatCount="indefinite" values="{";".join(vals)}"/>'
    back = (f'<g stroke="{CYAN}" stroke-width="1" fill="none" opacity=".22" stroke-linecap="butt">'
            f'<path d="{"".join(par_b)}"/><path d="{fr_back[0]}">{anim(fr_back)}</path></g>')
    front = (f'<g stroke="{CYAN}" stroke-width="1.5" fill="none" filter="url(#glow)" stroke-linecap="butt">'
             f'<path d="{"".join(par_f)}"/><path d="{fr_front[0]}">{anim(fr_front)}</path></g>')
    return back, front


def orbit(view, r, incl=28, samples=72, dur=9.0):
    """Inclined orbit ring + a small plane flying it. Depth drives opacity and size."""
    i = math.radians(incl)
    pts = []
    for k in range(samples + 1):
        t = 2 * math.pi * k / samples
        x, y, z = r * math.cos(t), r * math.sin(t) * math.sin(i), r * math.sin(t) * math.cos(i)
        pts.append(view.project(x, y, z))
    ring_f, ring_b = split_static(pts)
    tr, rot, sc, op = [], [], [], []
    prev = None
    for k in range(samples + 1):
        p, q = pts[k], pts[(k + 1) % samples]
        ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        if prev is not None:
            while ang - prev > 180: ang -= 360
            while ang - prev < -180: ang += 360
        prev = ang
        depth = (p[2] / r + 1) / 2  # 0 = far, 1 = near
        tr.append(f"{f1(p[0])} {f1(p[1])}"); rot.append(f1(ang))
        sc.append(f"{0.75 + 0.5 * depth:.2f}"); op.append(f"{0.25 + 0.75 * depth:.2f}")
    plane = ("M9 0L3 -1.6L-1 -8.5L-3 -8.5L-0.5 -1.6L-5.5 -1.4L-7.5 -4L-9 -4L-8 0L-9 4L-7.5 4L-5.5 1.4"
             "L-0.5 1.6L-3 8.5L-1 8.5L3 1.6Z")
    a = lambda attr, typ, vals: (f'<animateTransform attributeName="transform" type="{typ}" additive="sum" '
                                 f'dur="{dur}s" repeatCount="indefinite" values="{";".join(vals)}"/>')
    ring_back = f'<path d="{ring_b}" stroke="{GOLD}" stroke-width="1" stroke-dasharray="3 6" fill="none" opacity=".3"/>'
    ring_front = f'<path d="{ring_f}" stroke="{GOLD}" stroke-width="1.3" stroke-dasharray="3 6" fill="none" opacity=".8"/>'
    craft = (f'<g>{a("transform", "translate", tr)}{a("transform", "rotate", rot)}{a("transform", "scale", sc)}'
             f'<animate attributeName="opacity" dur="{dur}s" repeatCount="indefinite" values="{";".join(op)}"/>'
             f'<path d="{plane}" fill="{GOLD}" filter="url(#glow)"/></g>')
    return ring_back, ring_front, craft


def typing(x, y, phrases, prefix="> building with ", slot=3.2, cw=11.4, size=19):
    """Types each phrase out and back in turn, with a blinking caret."""
    n, T = len(phrases), len(phrases) * slot
    px = x + len(prefix) * cw
    parts = [f'<text x="{x}" y="{y}" font-family="{MONO}" font-size="{size}" fill="{MUTED}">{prefix}</text>']
    caret_x, caret_t = [], []
    for idx, ph in enumerate(phrases):
        w = len(ph) * cw + 4
        t0, t1, t2, t3 = idx / n, (idx + 0.35) / n, (idx + 0.8) / n, (idx + 1) / n
        kt = f"0;{t0:.4f};{t1:.4f};{t2:.4f};{t3:.4f};1"
        parts.append(
            f'<clipPath id="tc{idx}"><rect x="{f1(px)}" y="{y - size}" height="{size + 8}" width="0">'
            f'<animate attributeName="width" dur="{T}s" repeatCount="indefinite" keyTimes="{kt}" values="0;0;{f1(w)};{f1(w)};0;0"/>'
            f'</rect></clipPath><text x="{f1(px)}" y="{y}" font-family="{MONO}" font-size="{size}" fill="{CYAN}" '
            f'clip-path="url(#tc{idx})">{ph}</text>')
        caret_t += [t0, t1, t2, t3]; caret_x += [px, px + w, px + w, px]
    kt = ";".join(f"{t:.4f}" for t in caret_t)
    if caret_t[0] > 0: kt = "0;" + kt; caret_x = [px] + caret_x
    if caret_t[-1] < 1: kt += ";1"; caret_x += [px]
    parts.append(f'<rect x="{f1(px)}" y="{y - size + 3}" width="10" height="{size}" fill="{PINK}">'
                 f'<animate attributeName="x" dur="{T}s" repeatCount="indefinite" keyTimes="{kt}" values="{";".join(f1(v) for v in caret_x)}"/>'
                 f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;.5;.5;1" dur="1s" repeatCount="indefinite"/></rect>')
    return "".join(parts)


def svg(w, h, title, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'role="img" aria-label="{title}"><title>{title}</title>{body}</svg>\n')


def header():
    W, H, HOR = 1200, 440, 330
    rng = random.Random(7)
    view = View(960, 178)
    g_back, g_front = globe(view, 104)
    ring_back, ring_front, craft = orbit(view, 158)
    shooting = (f'<line x1="0" y1="0" x2="-90" y2="-28" stroke="#fff" stroke-width="1.6" stroke-linecap="round" opacity="0">'
                f'<animate attributeName="opacity" values="0;0;1;0" keyTimes="0;.86;.9;1" dur="7s" repeatCount="indefinite"/>'
                f'<animateTransform attributeName="transform" type="translate" values="560 40;560 40;760 102" keyTimes="0;.86;1" dur="7s" repeatCount="indefinite"/></line>')
    name = (f'<g><animateTransform attributeName="transform" type="translate" values="0 0;0 -6;0 0" dur="6s" repeatCount="indefinite"/>'
            + extruded("GEM ERIEN", 58, 158, 82, 430) + extruded("CAPISTRANO", 58, 242, 82, 560) + "</g>")
    body = (f"<defs>{defs_common(W, H)}" + floor(W, H, HOR, 600)
            .replace('<g mask', f'<g clip-path="url(#card)"><rect width="{W}" height="{H}" fill="url(#bg)"/>'
                                f'{stars(rng, 90, W, HOR - 20)}{shooting}<g mask', 1)
            + f'<circle cx="{view.cx}" cy="{view.cy}" r="150" fill="{VIOLET}" opacity=".35" filter="url(#soft)"/>'
            + f'<circle cx="{view.cx}" cy="{view.cy}" r="104" fill="#0b1030" opacity=".85"/>'
            + ring_back + g_back + g_front + ring_front + craft
            + f'<text x="60" y="66" font-family="{MONO}" font-size="18" fill="{CYAN}">// hello, world. i\'m</text>'
            + name
            + f'<text x="60" y="284" font-family="{SANS}" font-weight="700" font-size="15" letter-spacing="3" fill="{MUTED}">'
              f'COMPUTER SCIENCE · INTELLIGENT SYSTEMS</text>'
            + typing(60, 318, ["machine learning", "computer vision", "augmented reality", "3D on the web", "aviation tech"])
            + f'</g><rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="18" fill="none" stroke="{CYAN}" stroke-opacity=".25"/>')
    return svg(W, H, "Gem Erien A. Capistrano: Computer Science (Intelligent Systems)", body)


def banner(label, fname):
    W, H = 1200, 96
    rng = random.Random(len(label))
    body = (f"<defs>{defs_common(W, H)}</defs><g clip-path=\"url(#card)\">"
            f'<rect width="{W}" height="{H}" fill="url(#bg)"/>{stars(rng, 40, W, H - 8)}'
            + extruded(label, 40, 64, 44, int(len(label) * 31), depth=7)
            + f'<rect x="40" y="76" width="160" height="3" rx="1.5" fill="{PINK}" filter="url(#glow)">'
              f'<animate attributeName="width" values="60;{int(len(label) * 31)};60" dur="5s" repeatCount="indefinite"/></rect>'
            + f'</g><rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="18" fill="none" stroke="{CYAN}" stroke-opacity=".25"/>')
    open(os.path.join(OUT, fname), "w", encoding="utf-8").write(svg(W, H, label.title(), body))


def footer():
    W, H, HOR = 1200, 170, 96
    rng = random.Random(3)
    plane = ("M18 0L6 -3L-2 -17L-6 -17L-1 -3L-11 -2.8L-15 -8L-18 -8L-16 0L-18 8L-15 8L-11 2.8"
             "L-1 3L-6 17L-2 17L6 3Z")
    fly = (f'<g><animateTransform attributeName="transform" type="translate" values="-120 72;1320 60" dur="10s" repeatCount="indefinite"/>'
           f'<rect x="-260" y="-1.5" width="240" height="3" rx="1.5" fill="url(#trail)"/>'
           f'<path d="{plane}" fill="{GOLD}" filter="url(#glow)"/></g>')
    body = (f"<defs>{defs_common(W, H)}"
            f'<linearGradient id="trail" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
            f'<stop offset="1" stop-color="#fff" stop-opacity=".7"/></linearGradient>'
            + floor(W, H, HOR, 600, K=40, lines=14).replace(
                '<g mask', f'<g clip-path="url(#card)"><rect width="{W}" height="{H}" fill="url(#bg)"/>{stars(rng, 50, W, HOR - 10)}<g mask', 1)
            + fly
            + f'<text x="600" y="40" text-anchor="middle" font-family="{MONO}" font-size="17" fill="{MUTED}">'
              f'thanks for stopping by. let\'s build something that matters.</text>'
            + f'</g><rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="18" fill="none" stroke="{CYAN}" stroke-opacity=".25"/>')
    return svg(W, H, "Thanks for stopping by", body)


if __name__ == "__main__":
    open(os.path.join(OUT, "header.svg"), "w", encoding="utf-8").write(header())
    open(os.path.join(OUT, "footer.svg"), "w", encoding="utf-8").write(footer())
    banner("FEATURED WORK", "featured-work.svg")
    banner("BACKGROUND", "background.svg")
    banner("TOOLKIT", "toolkit.svg")
    banner("MOST USED LANGUAGES", "languages-title.svg")
    for f in sorted(os.listdir(OUT)):
        print(f, os.path.getsize(os.path.join(OUT, f)) // 1024, "KB")
