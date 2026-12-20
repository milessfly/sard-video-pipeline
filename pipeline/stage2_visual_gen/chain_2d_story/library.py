# -*- coding: utf-8 -*-
"""SVG helpers + palette + characters for 'Be kind for no reason' rebuild."""
import math

# ---------- palette ----------
INK    = "#1d1d1f"
HATC   = "#141416"
SKIN   = "#eab68a"
COAT   = "#26262a"
PANTS  = "#3a3a42"
SHOEC  = "#2e2620"
UMB    = "#8a5a34"
UMB2   = "#a5713f"
CREAM  = "#f2e6cf"
REDC   = "#c03a34"
GLOW   = "#ffd98a"
GLOW2  = "#f2b95a"
GLOW3  = "#e89b46"
PAVE   = "#c8bda9"
PAVE2  = "#b3a68f"
CURB   = "#a3947c"
WALL   = "#dcc9a4"
WALL2  = "#cbb490"
BRICK  = "#a5654f"
BRICK2 = "#8d5344"
WATER  = "#b7d4de"
WATER2 = "#9fc0cd"
SKY    = "#efe7d4"
TREE   = "#7fa06a"
TREE2  = "#6a8a58"
TAXIY  = "#f2b722"
WIN_D  = "#5a5148"
WHITE  = "#f7f4ec"
GRAY   = "#9a938a"
DGRAY  = "#6b655e"
SUITG  = "#8d8d94"
BEIGE  = "#e6d7b4"
AWNING = "#4a7a5c"

def f(v):
    s = f"{v:.2f}".rstrip('0').rstrip('.')
    return s if s != "-0" else "0"

def tag(name, body="", **attrs):
    a = ""
    for k, v in attrs.items():
        k = k.replace('_', '-').lower()
        if v is None: continue
        if isinstance(v, bool): v = str(v).lower()
        a += f' {k}="{v}"'
    if body is None:
        return f"<{name}{a}/>"
    return f"<{name}{a}>{body}</{name}>"

def g(body, transform=None, opacity=None, fill=None, stroke=None):
    return tag("g", body, transform=transform, opacity=opacity,
               fill=fill, stroke=stroke)

def rect(x, y, w, h, fill, rx=0, opacity=1, stroke=None, sw=0, transform=None):
    return tag("rect", None, x=f(x), y=f(y), width=f(w), height=f(h), fill=fill,
               rx=f(rx) if rx else None, opacity=op_or_none(opacity),
               stroke=stroke, stroke_width=sw or None, transform=transform)

def op_or_none(op):
    return None if op >= 1 else f(op)

def circle(cx, cy, r, fill, opacity=1, stroke=None, sw=0, transform=None):
    return tag("circle", None, cx=f(cx), cy=f(cy), r=f(r), fill=fill,
               opacity=op_or_none(opacity), stroke=stroke,
               stroke_width=sw or None, transform=transform)

def ellipse(cx, cy, rx, ry, fill, opacity=1, stroke=None, sw=0, transform=None, rot=None):
    if rot is not None:
        transform = (f"rotate({f(rot)} {f(cx)} {f(cy)})" +
                     (f" {transform}" if transform else ""))
    return tag("ellipse", None, cx=f(cx), cy=f(cy), rx=f(rx), ry=f(ry), fill=fill,
               opacity=op_or_none(opacity), stroke=stroke, stroke_width=sw or None,
               transform=transform)

def P(d, fill="none", stroke=None, sw=0, cap="round", join="round", opacity=1, transform=None, dash=None):
    return tag("path", None, d=d, fill=fill, stroke=stroke,
               stroke_width=sw or None, stroke_linecap=cap if stroke else None,
               stroke_linejoin=join if stroke else None, opacity=op_or_none(opacity),
               transform=transform, stroke_dasharray=dash)

def line(x1, y1, x2, y2, stroke, sw, opacity=1, cap="round", dash=None, transform=None):
    return tag("line", None, x1=f(x1), y1=f(y1), x2=f(x2), y2=f(y2), stroke=stroke,
               stroke_width=f(sw), stroke_linecap=cap, opacity=op_or_none(opacity),
               stroke_dasharray=dash, transform=transform)

def poly(pts, fill, opacity=1, stroke=None, sw=0, transform=None):
    p = " ".join(f"{f(a)},{f(b)}" for a, b in pts)
    return tag("polygon", None, points=p, fill=fill, opacity=op_or_none(opacity),
               stroke=stroke, stroke_width=sw or None, transform=transform)

def lim(x, a, b):
    return max(a, min(b, x))

def ease(p):
    p = lim(p, 0.0, 1.0)
    return p * p * (3 - 2 * p)

def lerp(a, b, p):
    return a + (b - a) * ease(p)

def seg(t, a, b):
    """progress of t within [a,b] clamped 0..1"""
    return ease((t - a) / (b - a)) if b > a else (1.0 if t >= a else 0.0)

def lerpv(a, b, p):
    return (a[0] + (b[0] - a[0]) * p, a[1] + (b[1] - a[1]) * p)

# ---------- walk limbs ----------
def limb2(x, y, ang, L, bend, color, w, mirror=1):
    """two-segment limb from hip (x,y); ang degrees from straight-down; bend forward offset."""
    a = math.radians(ang)
    kx = x + math.sin(a) * L * 0.5 * mirror + bend * mirror
    ky = y + math.cos(a) * L * 0.5
    fx = x + math.sin(a) * L * mirror + bend * mirror * 1.2
    fy = y + math.cos(a) * L
    return (P(f"M{f(x)} {f(y)} Q{f(kx)} {f(ky)} {f(fx)} {f(fy)}", stroke=color, sw=w),
            (fx, fy))

def shoe_shape(fx, fy, color, s=1.0, facing=1):
    return ellipse(fx + 4 * facing * s, fy, 7 * s, 3.5 * s, color)

# ---------- GENTLEMAN ----------
def gentleman(x, y, s=1.0, facing=1, phase=None, umbrella="closed", coffee=True,
              reach=None, back=False, kneel=False, sway=0.0, opacity=1, hat=True,
              lean=0.0, coat_lift=0.0):
    """x,y = feet. phase None -> standing; 0..1 walking. reach=(dx,dy) arm target rel."""
    out = []
    body = []
    a1 = a2 = 0.0
    bob = 0.0
    if phase is not None:
        a1 = 26 * math.sin(2 * math.pi * phase)
        a2 = -26 * math.sin(2 * math.pi * phase)
        bob = 2.5 * abs(math.cos(2 * math.pi * phase))
    kx = 0
    hipy = -48 + (bob) - (20 if kneel else 0)
    mirror = 1
    # legs
    if kneel:
        body.append(P(f"M{f(-2)} {f(hipy)} Q{f(-14)} {f(hipy+18)} {f(-16)} 0", stroke=PANTS, sw=9))
        body.append(shoe_shape(-16, 0, SHOEC, s, 1))
        body.append(P(f"M{f(4)} {f(hipy)} Q{f(16)} {f(hipy+14)} {f(22)} {f(-10)}", stroke=PANTS, sw=9))
        body.append(shoe_shape(24, -10, SHOEC, s, 1))
    else:
        for ang in (a1, a2):
            sh, (fx, fy) = limb2(kx, hipy, ang, 48 + bob * 0.4, 3, PANTS, 9, mirror)
            body.append(sh)
            body.append(shoe_shape(fx, fy, SHOEC, s, 1))
    # coat (trapezoid, hem ~hipy+6)
    hem = hipy + 8
    sh_y = hipy - 52
    sw2 = sway
    coat = P(f"M{f(-14)} {f(sh_y)} C{f(-22)} {f(sh_y+6)} {f(-26+sw2*6)} {f(sh_y+30)} "
             f"{f(-24+sw2*8)} {f(hem)} L{f(24+sw2*8)} {f(hem)} "
             f"C{f(26+sw2*6)} {f(sh_y+30)} {f(22)} {f(sh_y+6)} {f(14)} {f(sh_y)} Z", fill=COAT)
    body.append(coat)
    if not back:
        body.append(P(f"M0 {f(sh_y+4)} L0 {f(hem-2)}", stroke="#101012", sw=1.5, opacity=0.6))
        body.append(circle(3, sh_y + 18, 1.6, "#4a4a52"))
        body.append(circle(3, sh_y + 30, 1.6, "#4a4a52"))
        body.append(poly([(-4, sh_y), (5, sh_y), (1, sh_y + 12)], WHITE))       # collar
        body.append(rect(-3, sh_y + 1, 7, 5, REDC, rx=1.5))                     # scarf knot
    else:
        body.append(P(f"M0 {f(sh_y+2)} L0 {f(hem-2)}", stroke="#0c0c0e", sw=2, opacity=0.8))
        body.append(ellipse(0, sh_y + 26, 16, 12, "#2f2f34", opacity=0.55))
    lean_t = f"rotate({f(lean*8*facing)} 0 {f(sh_y)})" if lean else None
    upper = []
    # back arm (coffee) behind coat
    if coffee and not kneel:
        cupx, cupy = 17, sh_y + 26
        upper.append(P(f"M{f(-10)} {f(sh_y+8)} Q{f(8)} {f(sh_y+18)} {f(cupx-4)} {f(cupy-4)}",
                       stroke=COAT, sw=8))
        upper.append(rect(cupx - 6, cupy - 6, 12, 11, WHITE, rx=2))
        upper.append(P(f"M{f(cupx+6)} {f(cupy-3)} q5 2 0 6", stroke=WHITE, sw=2))
    # umbrella arm / free arm
    if umbrella == "closed":
        hx, hy = 12, sh_y + 10
        dx, dy = 26, 62
        upper.append(P(f"M{f(-11)} {f(sh_y+8)} Q{f(4)} {f(sh_y+6)} {f(hx-2)} {f(hy+2)}",
                       stroke=COAT, sw=8))
        ang = math.atan2(dy, dx)
        L = math.hypot(dx, dy)
        tipx, tipy = hx + math.cos(ang) * (L + 26), hy + math.sin(ang) * (L + 26)
        upper.append(line(hx, hy, tipx, tipy, UMB, 3.5))
        midx, midy = hx + math.cos(ang) * (L * 0.55), hy + math.sin(ang) * (L * 0.55)
        upper.append(ellipse(midx, midy, 16, 4.5, UMB2,
                             rot=math.degrees(ang)))
        upper.append(P(f"M{f(hx)} {f(hy)} q-6 6 2 9", stroke=UMB, sw=3))
        upper.append(circle(hx, hy, 3.4, SKIN))
    elif umbrella == "open":
        hx, hy = 14, sh_y + 12
        upper.append(P(f"M{f(-11)} {f(sh_y+8)} Q{f(4)} {f(sh_y+8)} {f(hx-2)} {f(hy+2)}",
                       stroke=COAT, sw=8))
        upper.append(line(hx, hy, hx + 6, hy - 30, UMB, 3.5))
        upper.append(P(f"M{f(hx-20)} {f(hy-28)} Q{f(hx+6)} {f(hy-52)} {f(hx+32)} {f(hy-28)} "
                       f"Q{f(hx+6)} {f(hy-38)} {f(hx-20)} {f(hy-28)} Z", fill=UMB2, stroke=UMB, sw=1.5))
        upper.append(circle(hx, hy, 3.4, SKIN))
    elif umbrella is None:
        hx, hy = 12, sh_y + 26
        upper.append(P(f"M{f(-11)} {f(sh_y+8)} Q{f(4)} {f(sh_y+10)} {f(hx-2)} {f(hy)}",
                       stroke=COAT, sw=8))
        upper.append(circle(hx, hy, 3.4, SKIN))
    if reach is not None:
        dx, dy = reach
        sx, sy = 10, sh_y + 6
        ex, ey = sx + dx, sy + dy
        upper.append(P(f"M{f(sx-2)} {f(sy)} Q{f((sx+ex)/2)} {f(sy-6)} {f(ex)} {f(ey)}",
                       stroke=COAT, sw=8))
        upper.append(circle(ex, ey, 3.6, SKIN))
    if back:
        upper = [u for u in upper if True]
    body.append(g("".join(upper), transform=lean_t))
    # head
    hy2 = sh_y - 14
    if not back:
        body.append(circle(1, hy2, 12.5, SKIN))
        body.append(P(f"M{f(-8)} {f(hy2-6)} q-4 -8 2 -11 q6 -3 10 1", fill="#1a1512"))
        body.append(circle(7, hy2 - 1, 1.7, "#1c1c1c"))
        body.append(P(f"M{f(3)} {f(hy2+7)} q4 2.5 7 0", stroke="#7a4a34", sw=1.6))
        body.append(P(f"M{f(11)} {f(hy2+1)} q3 1 1 4", stroke=SKIN, sw=2.4))
        if hat:
            body.append(ellipse(0, hy2 - 9, 20, 5.5, HATC))
            body.append(tag("rect", None, x=-11, y=f(hy2 - 27), width=22, height=19,
                            rx=6, fill=HATC))
            body.append(rect(-11, hy2 - 13, 22, 4.5, "#2e2e34"))
    else:
        body.append(circle(0, hy2, 12.5, SKIN))
        body.append(P(f"M{f(-10)} {f(hy2-4)} q-3 -10 4 -12 q8 -2 12 3 q4 4 2 9 q-8 4 -18 0 Z",
                      fill="#1a1512"))
        if hat:
            body.append(ellipse(0, hy2 - 8, 20, 5.5, HATC))
            body.append(tag("rect", None, x=-11, y=f(hy2 - 26), width=22, height=19,
                            rx=6, fill=HATC))
    out.append(g("".join(body), opacity=opacity,
                 transform=f"translate({f(x)},{f(y)}) scale({f(s*facing)},{f(s)})"))
    return "".join(out)

def steam(x, y, t, s=1.0, opacity=0.5):
    p = []
    for i in range(2):
        ph = (t * 0.9 + i * 0.5) % 1.0
        yy = y - 10 - ph * 22 * s
        xx = x + math.sin(ph * 6 + i * 2) * 4 * s
        p.append(circle(xx, yy, (2.6 - ph * 1.8) * s, WHITE,
                        opacity=opacity * (1 - ph)))
    return "".join(p)

# ---------- LADY ----------
def lady(x, y, s=1.0, facing=1, phase=None, bag=True, scare=0.0, opacity=1):
    out = []
    body = []
    a1 = a2 = 0.0
    bob = 0.0
    if phase is not None:
        a1 = 22 * math.sin(2 * math.pi * phase)
        a2 = -22 * math.sin(2 * math.pi * phase)
        bob = 2.0 * abs(math.cos(2 * math.pi * phase))
    hipy = -44 + bob
    for ang in (a1, a2):
        sh, (fx, fy) = limb2(0, hipy, ang, 44 + bob * 0.4, 2, "#5a4638", 8)
        body.append(sh)
        body.append(shoe_shape(fx, fy, "#3a2c20", s, 1))
    sh_y = hipy - 46
    jolt = scare * 3
    body.append(P(f"M{f(-12)} {f(sh_y)} C{f(-17)} {f(sh_y+8)} {f(-18)} {f(sh_y+26)} "
                  f"{f(-16+jolt)} {f(hipy+4)} L{f(16+jolt)} {f(hipy+4)} "
                  f"C{f(18)} {f(sh_y+26)} {f(17)} {f(sh_y+8)} {f(12)} {f(sh_y)} Z", fill=CREAM))
    body.append(circle(0, sh_y - 13, 11.5, SKIN))
    body.append(P(f"M{f(-10)} {f(sh_y-16)} q2 -10 12 -8 q6 1 6 8 q-4 5 -9 3 Z", fill="#2a2018"))
    body.append(circle(9, sh_y - 20, 5.5, "#2a2018"))
    body.append(circle(6, sh_y - 12, 1.6, "#1c1c1c"))
    body.append(P(f"M{f(3)} {f(sh_y-5)} q3.5 2 6.5 0", stroke="#a34a3a", sw=1.5))
    body.append(P(f"M{f(-9)} {f(sh_y-6)} Q0 {f(sh_y-1)} {f(9)} {f(sh_y-6)} L{f(8)} {f(sh_y+4)} "
                  f"Q0 {f(sh_y+8)} {f(-8)} {f(sh_y+4)} Z", fill=REDC))
    arm = P(f"M{f(-10)} {f(sh_y+8)} Q{f(-16-scare*6)} {f(sh_y+22)} {f(-13-scare*10)} {f(sh_y+34)}",
            stroke=CREAM, sw=7)
    body.append(arm)
    if scare > 0.2:
        body.append(P(f"M{f(10)} {f(sh_y+8)} Q{f(18)} {f(sh_y+2)} {f(20)} {f(sh_y-6)}",
                      stroke=CREAM, sw=7))
        body.append(circle(20, sh_y - 8, 3.2, SKIN))
    if bag:
        body.append(P(f"M{f(-13-scare*10)} {f(sh_y+34)} l2 12", stroke=SKIN, sw=3.4))
        body.append(rect(-17 - scare * 10, sh_y + 46, 13, 15, "#c9a05a", rx=1.5))
    out.append(g("".join(body), opacity=opacity,
                 transform=f"translate({f(x)},{f(y)}) scale({f(s*facing)},{f(s)})"))
    return "".join(out)

# ---------- generic man ----------
def man(x, y, s=1.0, facing=1, phase=None, coat=SUITG, pants="#4a4a50", skin=SKIN,
        hair="#3a2c20", tie=None, bag=False, bald=False, hatn=None, suspenders=False,
        shirt=WHITE, opacity=1, lean=0.0, arms_up=False):
    out = []
    body = []
    a1 = a2 = 0.0
    bob = 0.0
    if phase is not None:
        a1 = 24 * math.sin(2 * math.pi * phase)
        a2 = -24 * math.sin(2 * math.pi * phase)
        bob = 2.2 * abs(math.cos(2 * math.pi * phase))
    hipy = -46 + bob
    for ang in (a1, a2):
        sh, (fx, fy) = limb2(0, hipy, ang, 46 + bob * 0.4, 2, pants, 8)
        body.append(sh)
        body.append(shoe_shape(fx, fy, "#2e2620", s, 1))
    sh_y = hipy - 46
    lean_t = f"rotate({f(lean*10*facing)} 0 {f(sh_y)})" if lean else None
    body.append(P(f"M{f(-12)} {f(sh_y)} L{f(-14)} {f(hipy+4)} L{f(14)} {f(hipy+4)} "
                  f"L{f(12)} {f(sh_y)} Z", fill=coat))
    if suspenders:
        body.append(line(-5, sh_y + 2, -7, hipy, "#5a3a28", 3))
        body.append(line(5, sh_y + 2, 7, hipy, "#5a3a28", 3))
    if tie:
        body.append(poly([(-1.5, sh_y + 2), (1.5, sh_y + 2), (1, sh_y + 20), (-1, sh_y + 20)], tie))
        body.append(poly([(0, sh_y + 20), (3.5, sh_y + 25), (0, sh_y + 30), (-3.5, sh_y + 25)], tie))
    if arms_up:
        body.append(P(f"M{f(-10)} {f(sh_y+6)} Q{f(-20)} {f(sh_y-6)} {f(-18)} {f(sh_y-18)}",
                      stroke=coat, sw=7))
        body.append(P(f"M{f(10)} {f(sh_y+6)} Q{f(20)} {f(sh_y-6)} {f(18)} {f(sh_y-18)}",
                      stroke=coat, sw=7))
        body.append(circle(-18, sh_y - 20, 3.2, skin))
        body.append(circle(18, sh_y - 20, 3.2, skin))
    else:
        body.append(P(f"M{f(-10)} {f(sh_y+4)} Q{f(-14)} {f(sh_y+20)} {f(-11)} {f(sh_y+34)}",
                      stroke=coat, sw=7))
        body.append(P(f"M{f(10)} {f(sh_y+4)} Q{f(14)} {f(sh_y+20)} {f(11)} {f(sh_y+34)}",
                      stroke=coat, sw=7))
        body.append(circle(-11, sh_y + 36, 3.2, skin))
        body.append(circle(11, sh_y + 36, 3.2, skin))
        if bag:
            body.append(line(11, sh_y + 36, 11, sh_y + 44, "#3a2c20", 2))
            body.append(rect(4, sh_y + 44, 15, 13, "#6e4a2c", rx=1.5))
    body.append(circle(0, sh_y - 13, 11.5, skin))
    if bald:
        body.append(P(f"M{f(-9)} {f(sh_y-16)} q3 -3 8 -2 q6 1 9 4 l-1 3 q-8 -4 -16 -2 Z",
                      fill=hair))
    else:
        body.append(P(f"M{f(-10)} {f(sh_y-17)} q2 -9 11 -8 q7 1 8 8 q-9 -4 -19 0 Z", fill=hair))
    body.append(circle(6, sh_y - 12, 1.6, "#1c1c1c"))
    body.append(P(f"M{f(3)} {f(sh_y-5)} q3.5 2 6.5 0", stroke="#7a4a34", sw=1.5))
    if hatn:
        body.append(ellipse(0, sh_y - 24, 16, 4.5, hatn))
        body.append(tag("rect", None, x=-9, y=f(sh_y - 36), width=18, height=13, rx=4, fill=hatn))
    out.append(g("".join(body), opacity=opacity,
                 transform=f"translate({f(x)},{f(y)}) scale({f(s*facing)},{f(s)})",
                 ))
    return "".join(out)

# ---------- dog ----------
def dog(x, y, s=1.0, facing=1, color="#8a5c3a", t=0.0, sit=False, opacity=1, blur=False):
    out = []
    body = []
    wag = math.sin(t * 9) * 14
    if sit:
        body.append(ellipse(0, -8, 12, 8, color))
        body.append(P(f"M{f(-8)} {-4} l-1 8", stroke=color, sw=5))
        body.append(P(f"M{f(2)} {-8} q4 2 3 8", stroke=color, sw=5))
    else:
        body.append(ellipse(0, -13, 13, 6.5, color))
        for lx in (-7, -3, 4, 8):
            body.append(line(lx, -10, lx, 0, color, 4))
    body.append(circle(13, -18, 6.5, color))
    body.append(P(f"M{f(9)} {f(-22)} l-3 -5 l4 -1 Z", fill=color))
    body.append(P(f"M{f(16)} {f(-23)} l1 -5 l3 3 Z", fill=color))
    body.append(circle(16, -19, 1.4, "#1c1c1c"))
    body.append(circle(18.5, -17, 1.8, "#2e2620"))
    body.append(P(f"M{f(-12)} {f(-14)} q-8 -2 -10 {f(-10 - wag * 0.3)}", stroke=color, sw=3.5))
    body.append(circle(12.6, -19.5, 1.1, "#1c1c1c"))
    op = opacity
    out.append(g("".join(body), opacity=op,
                 transform=f"translate({f(x)},{f(y)}) scale({f(s*facing)},{f(s)})"))
    return "".join(out)

def leash(x1, y1, x2, y2, sag=14, color="#5a4636", sw=2.4, opacity=1):
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2 + sag
    return P(f"M{f(x1)} {f(y1)} Q{f(mx)} {f(my)} {f(x2)} {f(y2)}",
             stroke=color, sw=sw, opacity=opacity)
