# -*- coding: utf-8 -*-
"""Scenes 1-7 for 'Be kind for no reason' — panel 720x450, matched to sheet A."""
import math
from .library import *

F = 1  # facing alias

# ---------------------------------------------------------------- common bits
def windows_row(x0, y0, n, w, h, gap, fill=WIN_D, frame="#4a4238"):
    out = []
    for i in range(n):
        x = x0 + i * (w + gap)
        out.append(rect(x, y0, w, h, fill, rx=2, stroke=frame, sw=2))
    return "".join(out)

def brick_texture(x, y, w, h, color=BRICK2, op=0.25):
    out = []
    step = 14
    yy = y
    r = 0
    while yy < y + h:
        off = 0 if r % 2 == 0 else 7
        xx = x + off
        while xx < x + w:
            out.append(line(xx, yy + 12, min(xx + 12, x + w), yy + 12, color, 1, opacity=op))
            xx += 12
        out.append(line(x, yy, x + w, yy, color, 1, opacity=op * 0.7))
        yy += 12; r += 1
    return "".join(out)

def awning(x0, y0, w, h, c1, c2, stripes=8):
    out = [P(f"M{f(x0)} {f(y0)} L{f(x0+w)} {f(y0)} L{f(x0+w)} {f(y0+h*0.5)} L{f(x0)} {f(y0+h*0.5)} Z", fill=c1)]
    sw_ = w / stripes
    for i in range(stripes):
        if i % 2 == 0:
            out.append(rect(x0 + i * sw_, y0, sw_, h * 0.5, c2))
    for i in range(stripes):
        cx = x0 + i * sw_ + sw_ / 2
        out.append(P(f"M{f(x0+i*sw_)} {f(y0+h*0.5)} q{f(sw_/2)} {f(h*0.55)} {f(sw_)} 0 Z", fill=c1 if i % 2 else c2))
    return "".join(out)

def taxi(x, y, s=1.0, wheel_ang=0.0, door_open=0.0):
    out = []
    b = []
    b.append(rect(0, -46, 150, 34, TAXIY, rx=12))
    b.append(P("M28 -46 L44 -70 L118 -70 L134 -46 Z", fill=TAXIY))
    b.append(P("M50 -66 L68 -66 L68 -50 L42 -50 Z", fill="#3d4a56"))
    b.append(P("M76 -66 L108 -66 L108 -50 L76 -50 Z", fill="#3d4a56"))
    b.append(line(74, -66, 74, -50, "#2a2a2a", 2))
    b.append(rect(60, -78, 30, 8, "#2a2a2a", rx=2))
    b.append(rect(60, -78, 30, 8, "#f2e6cf", rx=2, opacity=0.25))
    b.append(circle(30, -8, 15, "#24211e"))
    b.append(circle(30, -8, 6.5, "#8a857c"))
    b.append(circle(122, -8, 15, "#24211e"))
    b.append(circle(122, -8, 6.5, "#8a857c"))
    for cx in (30, 122):
        a = math.radians(wheel_ang)
        b.append(line(cx - 9 * math.cos(a), -8 - 9 * math.sin(a),
                      cx + 9 * math.cos(a), -8 + 9 * math.sin(a), "#4a4640", 2.5))
    if door_open > 0:
        a = door_open * 50
        b.append(g(rect(118, -46, 30, 32, "#e0a51e", rx=3, stroke="#a87c12", sw=1.5),
                  transform=f"rotate({f(a)} 118 -46)"))
    else:
        b.append(rect(118, -46, 30, 32, "#e0a51e", rx=3, stroke="#a87c12", sw=1.5))
    b.append(rect(4, -40, 108, 5, "#d19c16", rx=2))
    out.append(g("".join(b), transform=f"translate({f(x)},{f(y)}) scale({f(s)},{f(s)})"))
    return "".join(out)

def manhole(x, y, open_p=1.0, t=0.0):
    out = []
    if open_p > 0.05:
        out.append(ellipse(x, y, 27, 10, "#17130e"))
        out.append(ellipse(x, y, 21, 7, "#0c0906"))
        tilt = 82 * open_p
        out.append(g(ellipse(0, 0, 26, 9, "#5f584e") +
                     "".join(line(-14 + i * 7, -6, -14 + i * 7, 6, "#4a443c", 1.6) for i in range(5)),
                     transform=f"translate({f(x+30)},{f(y-8)}) rotate({f(tilt)})"))
    else:
        out.append(ellipse(x, y, 26, 9, "#6b655e"))
        out.append(ellipse(x, y, 20, 6, "#5f584e"))
        for i in range(-2, 3):
            out.append(line(x + i * 9, y - 6, x + i * 9, y + 6, "#514b43", 1.6))
    return "".join(out)

def kid(x, y, s=1.0, facing=1, shirt=REDC, arms_up=False, jump=0.0, t=0.0, swim=False):
    out = []
    b = []
    b.append(line(-3, -14, -3, 0, "#3a3440", 4))
    b.append(line(3, -14, 3, 0, "#3a3440", 4))
    b.append(rect(-8, -34, 16, 22, shirt, rx=5))
    if arms_up:
        b.append(P("M-6 -30 Q-14 -40 -12 -46", stroke=shirt, sw=4))
        b.append(P("M6 -30 Q14 -40 12 -46", stroke=shirt, sw=4))
        b.append(circle(-12, -47, 2.6, SKIN))
        b.append(circle(12, -47, 2.6, SKIN))
    else:
        b.append(P("M-6 -30 Q-10 -22 -8 -16", stroke=shirt, sw=4))
        b.append(P("M6 -30 Q10 -22 8 -16", stroke=shirt, sw=4))
    b.append(circle(0, -40, 8.5, SKIN))
    if swim:
        b.append(P("M-8 -44 q8 -8 16 0 l0 -3 q-8 -7 -16 0 Z", fill="#e0e0e0"))
    else:
        b.append(P("M-8 -44 q8 -7 16 0 q-8 4 -16 0 Z", fill="#5a4638"))
    b.append(circle(3, -41, 1.3, "#1c1c1c"))
    b.append(P("M1 -37 q3 2 5.5 0.5", stroke="#a34a3a", sw=1.3))
    yy = y - jump
    out.append(g("".join(b), transform=f"translate({f(x)},{f(yy)}) scale({f(s*facing)},{f(s)})"))
    return "".join(out)

def splash_drops(x, y, p, n=6, r_spread=26, color=WATER2):
    out = []
    if p <= 0 or p >= 1: return ""
    for i in range(n):
        a = math.pi * (i / (n - 1)) if n > 1 else math.pi / 2
        dist = r_spread * p
        dx = math.cos(a) * dist
        dy = -math.sin(a) * dist * 1.3 + 30 * p * p
        rr = 2.6 * (1 - p * 0.6)
        out.append(circle(x + dx, y + dy, rr, color, opacity=1 - p * 0.8))
    return "".join(out)

def ripple(x, y, p, color=WATER2, rx0=12):
    if p <= 0 or p >= 1: return ""
    return ellipse(x, y, rx0 + p * 30, (rx0 + p * 30) * 0.22, "none",
                   stroke=color, sw=1.6, opacity=(1 - p) * 0.8)

# ---------------------------------------------------------------- SCENE 1
def scene1(tl):
    out = []
    # street backdrop
    out.append(rect(0, 0, 720, 305, WALL))
    out.append(rect(0, 0, 430, 305, WALL2))
    out.append(windows_row(40, 60, 4, 52, 74, 28, "#5a5148"))
    out.append(windows_row(60, 180, 3, 46, 60, 40, "#4a4238"))
    out.append(brick_texture(0, 240, 430, 60))
    # distant taxis on road
    out.append(rect(0, 262, 430, 43, "#948a78"))
    out.append(taxi(30, 300, 0.55))
    out.append(taxi(170, 296, 0.45))
    out.append(line(0, 262, 430, 262, "#7a7264", 2))
    # bakery (right)
    out.append(rect(430, 0, 290, 262, BRICK))
    out.append(brick_texture(430, 0, 290, 262))
    out.append(awning(430, 148, 290, 46, REDC, "#e0e0d8"))
    glow_op = 0.92 + 0.08 * math.sin(tl * 2.2)
    out.append(rect(452, 60, 240, 202, GLOW, opacity=glow_op))
    out.append(rect(452, 60, 240, 202, "none", stroke="#6b4a28", sw=7))
    out.append(line(572, 60, 572, 262, "#6b4a28", 6))
    for sy, items in ((110, 3), (170, 3), (228, 2)):
        out.append(rect(462, sy + 16, 100, 5, "#8a5a2c"))
        for i in range(items):
            out.append(ellipse(480 + i * 28, sy + 4, 11, 7, "#e0a24e"))
            out.append(ellipse(480 + i * 28, sy + 1, 6, 4, "#f2c078"))
    for i in range(3):
        out.append(ellipse(610 + (i % 2) * 34, 128 + (i % 2) * 40, 13, 9, "#d99c46"))
    out.append(circle(640, 100, 12, "#e0b26a"))
    # sidewalk
    out.append(rect(0, 305, 720, 145, PAVE))
    out.append(rect(0, 305, 720, 10, PAVE2))
    for i in range(6):
        out.append(line(60 + i * 120, 318, 30 + i * 120, 450, PAVE2, 2, opacity=0.5))
    out.append(line(430, 262, 430, 305, "#8a5a2c", 4))
    # manhole
    open_p = 1.0 if tl < 0.9 else max(0.0, 1 - seg(tl, 0.9, 1.25))
    out.append(manhole(428, 416, open_p))
    # lady
    if tl < 1.6:
        lx = lerp(545, 478, seg(tl, 0, 0.7))
        scare = seg(tl, 0.68, 1.0) * (1 - seg(tl, 1.15, 1.6))
        lx += scare * 20
        ph = (tl * 1.7) % 1 if tl < 0.72 else None
        out.append(lady(lx, 412, 0.98, 1, ph, bag=True, scare=scare))
    else:
        lx = lerp(495, 615, seg(tl, 1.6, 3.9))
        ph = (tl * 1.7) % 1
        out.append(lady(lx, 412, 0.98, 1, ph, bag=True))
    # gentleman
    if tl < 0.95:
        gx = lerp(140, 322, seg(tl, 0, 0.9))
        rp = seg(tl, 0.45, 0.95)
        out.append(gentleman(gx, 448, 1.3, 1, (tl * 1.8) % 1, umbrella=None,
                             coffee=True, back=True,
                             reach=(rp * 68, rp * 14) if rp > 0 else None))
    elif tl < 1.6:
        out.append(gentleman(438, 436, 1.08, -1, None, umbrella=None, coffee=True))
        if tl > 1.05:
            out.append(gentleman(438, 436, 1.08, -1, None, umbrella=None, coffee=False,
                                 reach=(-30, -2), opacity=min(1.0, (tl - 1.05) * 4)))
    else:
        gx = lerp(438, 590, seg(tl, 1.6, 3.9))
        out.append(gentleman(gx, 436, 1.08, 1, (tl * 1.75) % 1, umbrella="closed", coffee=True))
    return "".join(out)

# ---------------------------------------------------------------- SCENE 2
def scene2(tl):
    out = []
    out.append(rect(0, 0, 720, 260, SKY))
    out.append(rect(0, 210, 720, 50, "#d8cdb4"))
    for bx, bw in ((0, 120), (140, 90), (250, 70), (560, 100), (670, 50)):
        out.append(rect(bx, 118, bw, 92, "#c4b494"))
        out.append(windows_row(bx + 14, 140, max(1, bw // 40), 22, 30, 14, "#5a5148"))
    # washington arch
    out.append(rect(150, 96, 26, 130, "#cfc4b0"))
    out.append(rect(288, 96, 26, 130, "#cfc4b0"))
    out.append(P("M150 96 Q232 34 314 96 L314 116 Q232 62 150 116 Z", fill="#cfc4b0"))
    out.append(P("M176 226 Q232 128 288 226 L288 226 L288 226 Z", fill="none"))
    out.append(P("M176 226 Q232 128 288 226", stroke="#b8ad9a", sw=5))
    out.append(rect(150, 84, 164, 14, "#d8cdb8"))
    # trees
    for tx, ty, ts in ((60, 220, 1.1), (520, 200, 0.9), (640, 230, 1.0)):
        out.append(rect(tx - 5, ty - 30 * ts, 10, 46 * ts, "#6a5238"))
        out.append(circle(tx, ty - 55 * ts, 34 * ts, TREE))
        out.append(circle(tx - 22 * ts, ty - 42 * ts, 22 * ts, TREE2))
        out.append(circle(tx + 24 * ts, ty - 44 * ts, 20 * ts, TREE2))
    out.append(rect(0, 240, 720, 210, PAVE))
    out.append(rect(0, 240, 720, 8, PAVE2))
    # fountain
    out.append(ellipse(400, 332, 176, 40, "#cbbfa8"))
    out.append(ellipse(400, 328, 156, 30, "#b8ab92"))
    out.append(ellipse(400, 330, 142, 25, WATER))
    out.append(ellipse(400, 326, 142, 22, "#c5dde4", opacity=0.5))
    out.append(ellipse(400, 322, 16, 6, "#d8e8ec"))
    for i in range(3):
        p = ((tl * 0.5 + i * 0.33) % 1.0)
        out.append(ripple(400 + (i - 1) * 40, 328 + i * 4, p))
    # kids in fountain
    out.append(kid(340, 322, 0.62, 1, REDC, arms_up=(tl > 3.6), jump=8 * max(0, math.sin((tl - 3.6) * 7)) if tl > 3.6 else 0))
    out.append(kid(470, 320, 0.52, -1, "#4a7a9c", t=tl, swim=True))
    if 1.5 < tl < 3.5:
        out.append(splash_drops(340, 308, ((tl - 1.5) * 1.6) % 1.0, 5, 18))
    # gentleman fishing
    gx0 = lerp(672, 500, seg(tl, 0, 1.15))
    gx = gx0 if tl < 1.15 else 500
    ph = (tl * 1.75) % 1 if tl < 1.15 else None
    lean = seg(tl, 1.15, 1.6) * 0.5 - seg(tl, 3.85, 4.35) * 0.9
    lean = max(lean, -0.32 * seg(tl, 4.35, 4.9))
    fish = seg(tl, 1.6, 1.9)
    lift = seg(tl, 3.25, 3.85)
    reach = (14 * fish + 2, 24 * fish + 2) if fish > 0 else None
    out.append(gentleman(gx, 440, 1.05, -1, ph, umbrella=None, coffee=True,
                         lean=max(0, lean), reach=reach))
    # umbrella stick (fishing)
    if fish > 0:
        hx = gx - 26 - 12 * fish
        hy = 440 - 86 - 20 * fish
        tipx = hx - 52 - 10 * lift
        tipy = hy + (58 if lift < 0.1 else -46 * lift + 58 * (1 - lift))
        tipy = lerp(hy + 58, hy - 40, lift)
        out.append(line(hx, hy, tipx, tipy, UMB, 3.5))
        mx_, my_ = (hx + tipx) / 2, (hy + tipy) / 2 + 6
        out.append(ellipse(mx_, my_, 15, 4, UMB2, rot=math.degrees(math.atan2(tipy - hy, tipx - hx))))
        out.append(P(f"M{f(hx)} {f(hy)} q-6 6 2 9", stroke=UMB, sw=3))
        out.append(circle(hx, hy, 3.2, SKIN))
        if fish >= 1 and lift < 0.1:
            out.append(splash_drops(tipx, 334, ((tl - 1.9) * 1.3) % 1.0, 6, 22))
            out.append(ripple(tipx, 334, ((tl - 1.9) * 0.8) % 1.0))
        # red ball
        if tl > 2.5:
            bp = seg(tl, 2.5, 3.25)
            bx_ = lerp(tipx - 34, tipx, bp)
            by_ = lerp(332, 336, bp)
        else:
            bx_ = tipx - 34 if fish >= 1 else tipx - 34
            by_ = 332 + math.sin(tl * 3) * 3
        if lift > 0:
            bx_, by_ = tipx, tipy - 8
        if tl > 3.85:
            tp = seg(tl, 3.85, 4.45)
            bx_ = lerp(tipx, 348, tp)
            by_ = lerp(tipy - 8, 292, tp) - math.sin(tp * math.pi) * 55
        out.append(circle(bx_, by_, 8.5, REDC))
        out.append(circle(bx_ - 2.5, by_ - 2.5, 3, "#e0706a"))
        if lift > 0.15 and tl < 3.9:
            out.append(circle(bx_ - 6, by_ + 14 + 20 * (tl - 3.4), 2.2, WATER2, opacity=0.8))
            out.append(circle(bx_ + 7, by_ + 10 + 26 * (tl - 3.4), 1.9, WATER2, opacity=0.7))
    return "".join(out)

# ---------------------------------------------------------------- SCENE 3
def scene3(tl):
    out = []
    out.append(rect(0, 0, 720, 300, WALL2))
    out.append(windows_row(30, 40, 3, 58, 90, 40, "#5a5148"))
    out.append(rect(390, 0, 330, 300, BRICK))
    out.append(brick_texture(390, 0, 330, 200))
    out.append(windows_row(420, 50, 3, 60, 84, 36, "#4a4238"))
    out.append(rect(420, 190, 110, 110, "#3a3430"))
    out.append(rect(420, 190, 110, 8, "#2e2a26"))
    out.append(rect(0, 300, 720, 90, "#8a8578"))
    for i in range(5):
        out.append(rect(30 + i * 150, 342, 60, 6, "#c8bda9", opacity=0.6))
    out.append(rect(0, 390, 720, 60, PAVE))
    out.append(rect(0, 390, 720, 8, PAVE2))
    # taxi
    tx0 = lerp(0, -260, seg(tl, 2.2, 3.0))
    door_open = seg(tl, 1.4, 1.8) * (1 - seg(tl, 2.1, 2.3))
    out.append(taxi(60 + tx0, 386, 1.0, wheel_ang=(max(0, tx0) * -2.4), door_open=door_open))
    if tl > 2.25:
        pp = ((tl - 2.25) * 2) % 1
        out.append(circle(40 + tx0 - pp * 30, 372 - pp * 8, 5 + pp * 9, "#b8b2a6", opacity=0.5 * (1 - pp)))
    if door_open > 0.2:
        out.append(rect(178 + tx0, 340, 32, 46, "#26221e"))
    # businessman
    bx = 292 + tx0 * 0.0
    lean = 0.85 * (1 - seg(tl, 1.55, 2.05))
    relief = seg(tl, 2.0, 2.5)
    out.append(man(bx, 428, 1.0, 1, None, coat=SUITG, pants="#4a4a50", hair="#3a2c20",
                   tie=REDC, bag=True, lean=lean,
                   arms_up=(relief > 0.5)))
    # tie: caught in door then free
    neckx, necky = bx - 8, 428 - 84
    if tl < 1.55:
        dox = 178 + tx0 + 16
        out.append(P(f"M{f(neckx)} {f(necky)} Q{f((neckx+dox)/2)} {f(necky+2)} {f(dox)} {f(necky+4)}",
                     stroke=REDC, sw=4))
        out.append(P(f"M{f(neckx)} {f(necky)} q-2 6 -1 10", stroke=REDC, sw=4))
    else:
        wv = max(0.0, 1 - seg(tl, 1.55, 2.3))
        out.append(P(f"M{f(neckx)} {f(necky)} q8 {f(14+16*wv)} {f(2)} {f(30+20*wv)}",
                     stroke=REDC, sw=4))
        out.append(P(f"M{f(2+neckx)} {f(necky+30)} l3.5 6 l-3.5 6 l-3.5 -6 Z", fill=REDC,
                     transform=f"translate(0 {f(20*wv)})"))
    # gentleman
    gx = lerp(700, 380, seg(tl, 0, 0.9))
    rp = seg(tl, 0.95, 1.4)
    reach = None
    if rp > 0:
        reach = (-34 * rp - 36 * rp, -34 * rp)
    if tl > 2.35:
        gx = lerp(380, 400, seg(tl, 2.35, 2.9))
        out.append(gentleman(gx, 434, 1.02, 1, None, umbrella=None, coffee=True,
                             lean=-0.28 * seg(tl, 2.5, 2.9)))
    else:
        out.append(gentleman(gx, 434, 1.02, 1, (tl * 1.8) % 1 if tl < 0.9 else None,
                             umbrella=None, coffee=True, reach=reach))
    return "".join(out)

# ---------------------------------------------------------------- SCENE 4
def scene4(tl):
    out = []
    out.append(rect(0, 0, 720, 300, WALL))
    out.append(rect(0, 40, 720, 260, "#d3c3a2"))
    out.append(windows_row(40, 70, 2, 56, 84, 46, "#5a5148"))
    out.append(windows_row(250, 70, 2, 56, 84, 46, "#5a5148"))
    out.append(rect(480, 0, 240, 300, BRICK))
    out.append(brick_texture(480, 0, 240, 300))
    out.append(windows_row(510, 60, 2, 58, 80, 40, "#4a4238"))
    out.append(rect(0, 300, 720, 150, PAVE))
    out.append(rect(0, 300, 720, 8, PAVE2))
    # crosswalk + sign
    for i in range(4):
        out.append(rect(610 + i * 26, 360, 14, 90, "#e8e2d2", opacity=0.85))
    out.append(rect(90, 240, 6, 100, "#5a564e"))
    out.append(rect(70, 196, 66, 26, "#3a6a4c", rx=4))
    out.append(rect(72, 199, 62, 20, "#e8e2d2", rx=3))
    out.append(line(84, 209, 118, 209, "#3a6a4c", 3))
    # map men
    manA_x, manB_x = 430, 488
    fold = 1 - seg(tl, 2.45, 2.75)
    flipA = seg(tl, 2.6, 2.85)
    faA = 1 if flipA < 0.5 else -1
    out.append(man(manA_x, 424, 1.0, faA, None, coat="#7a5a3a", pants="#4a3a30",
                   skin="#b07a4a", hair="#241c14", suspenders=True, shirt="#e8dcc0"))
    out.append(man(manB_x, 428, 1.02, faA, None, coat="#5a6a7a", pants="#3a3a42",
                   hair="#c8a050", tie="#3a5a8a"))
    # map
    if fold > 0.05:
        mw, mh = 150 * fold, 66
        mcx = (manA_x + manB_x) / 2 + 8
        mcy = 352
        mp = [rect(mcx - mw / 2, mcy - mh / 2, mw, mh, BEIGE, rx=3, stroke="#b8a67c", sw=1.5)]
        if fold > 0.6:
            mp.append(line(mcx - mw / 6, mcy - mh / 2, mcx - mw / 6, mcy + mh / 2, "#c4b28a", 1.4))
            mp.append(line(mcx + mw / 6, mcy - mh / 2, mcx + mw / 6, mcy + mh / 2, "#c4b28a", 1.4))
            mp.append(P(f"M{f(mcx-mw/2+8)} {f(mcy)} q20 -14 40 0 t40 0 t30 -8",
                        stroke="#8a9ab0", sw=2.4))
            mp.append(circle(mcx - 10, mcy + 8, 4, REDC))
            mp.append(line(mcx - 14, mcy + 4, mcx - 6, mcy + 12, REDC, 1.6))
            mp.append(line(mcx - 6, mcy + 4, mcx - 14, mcy + 12, REDC, 1.6))
        out.append(g("".join(mp), transform=f"rotate(-4 {f(mcx)} {f(mcy)})"))
        out.append(line(manA_x - 10, 424 - 78, mcx - mw / 2 + 6, mcy - 8, "#b07a4a", 6))
        out.append(line(manB_x + 10, 428 - 78, mcx + mw / 2 - 6, mcy - 8, "#5a6a7a", 6))
    # gentleman
    gx = lerp(70, 285, seg(tl, 0, 0.7))
    lean = 0.42 * seg(tl, 0.75, 1.2) * (1 - seg(tl, 1.85, 2.1))
    rp = seg(tl, 1.3, 1.9)
    rp2 = seg(tl, 1.95, 2.4)
    handover = seg(tl, 2.1, 2.5)
    has_umb = handover < 1
    reach = None
    if rp > 0 and rp2 <= 0:
        reach = (66 * rp + 4, 8 * rp + 2)
    elif rp2 > 0:
        reach = (44 * rp2, -26 * rp2)
    ph = (tl * 1.8) % 1 if tl < 0.7 else None
    out.append(gentleman(gx, 434, 1.04, 1, ph, umbrella="closed" if has_umb else None,
                         coffee=True, lean=lean, reach=reach))
    # umbrella handover object
    if 0.05 < handover < 1:
        ux = lerp(gx + 16, manB_x - 6, handover)
        uy = lerp(434 - 60, 428 - 62, handover)
        out.append(line(ux, uy, ux + 14, uy + 62, UMB, 3.5))
        out.append(ellipse(ux + 8, uy + 32, 15, 4, UMB2, rot=78))
        out.append(P(f"M{f(ux)} {f(uy)} q-6 6 2 9", stroke=UMB, sw=3))
    elif handover >= 1:
        ux, uy = manB_x - 6, 428 - 62
        if flipA < 0.5:
            out.append(line(ux, uy, ux + 16, uy + 64, UMB, 3.5))
            out.append(ellipse(ux + 9, uy + 34, 15, 4, UMB2, rot=76))
            out.append(P(f"M{f(ux)} {f(uy)} q-6 6 2 9", stroke=UMB, sw=3))
        else:
            out.append(line(ux + 6, uy, ux - 10, uy + 64, UMB, 3.5))
            out.append(ellipse(ux - 2, uy + 34, 15, 4, UMB2, rot=-76))
    return "".join(out)

# ---------------------------------------------------------------- SCENE 5
def scene5(tl):
    out = []
    out.append(rect(0, 0, 720, 400, "#8d5344"))
    out.append(rect(240, 0, 240, 400, "#a5654f"))
    out.append(brick_texture(0, 0, 240, 400, BRICK2, 0.3))
    out.append(brick_texture(480, 0, 240, 400, BRICK2, 0.3))
    out.append(brick_texture(240, 0, 240, 400, "#7a4436", 0.35))
    out.append(windows_row(30, 60, 1, 60, 70, 0, "#3a3430"))
    out.append(windows_row(30, 200, 1, 60, 70, 0, "#3a3430"))
    out.append(windows_row(630, 140, 1, 66, 76, 0, WIN_D, "#2e2a26"))
    # fire escapes
    for side in (0, 1):
        x0 = 20 if side == 0 else 500
        for py in (110, 190, 270):
            out.append(rect(x0, py, 190 if side == 0 else 180, 7, "#332e2a"))
            out.append(line(x0, py, x0, py - 26, "#332e2a", 3))
            out.append(line(x0 + (190 if side == 0 else 180), py,
                            x0 + (190 if side == 0 else 180), py - 26, "#332e2a", 3))
            for i in range(6):
                xx = x0 + i * 32 + 6
                out.append(line(xx, py, xx, py - 24, "#332e2a", 2))
        out.append(line(x0 + 170, 190, x0 + 190, 240, "#332e2a", 4))
    # ground
    out.append(rect(0, 380, 720, 70, "#9a8f7e"))
    out.append(rect(0, 380, 720, 6, "#867c6c"))
    # clothesline
    lx1, ly1, lx2, ly2 = 235, 138, 485, 150
    gust = 1 + 0.9 * max(0.0, math.sin(tl * 2.2)) * (1.2 if tl < 1.3 else 0.5)
    out.append(line(lx1, ly1, lx2, ly2, "#3a3430", 2))
    clothes = [(278, 46, 50, WHITE, "shirt"), (336, 40, 44, "#6a8aa8", "towel"),
               (392, 34, 58, "#3a3a42", "pants"), (446, 26, 24, "#d0c8b8", "socks")]
    for i, (cx, cw, ch, cc, kind) in enumerate(clothes):
        pin_y = ly1 + (ly2 - ly1) * (cx - lx1) / (lx2 - lx1)
        sway = math.sin(tl * 3.1 + i * 1.3) * 7 * gust
        if kind == "shirt":
            d = (P(f"M-22 0 L-22 26 Q-22 44 -14 44 L-6 44 L-4 20 L4 20 L6 44 L14 44 "
                   f"Q22 44 22 26 L22 0 Z", fill=cc, stroke="#d8d2c4", sw=1.2) +
                 P("M-22 2 Q-34 10 -30 24 L-24 20", fill=cc) + P("M22 2 Q34 10 30 24 L24 20", fill=cc))
        elif kind == "towel":
            d = (rect(-15, 0, 30, 42, cc, rx=2) + line(-15, 10, 15, 10, "#5a7a98", 2) +
                 line(-15, 32, 15, 32, "#5a7a98", 2))
        elif kind == "pants":
            d = (P("M-17 0 L17 0 L14 56 L4 56 L0 26 L-4 56 L-14 56 Z", fill=cc))
        else:
            d = (rect(-11, 0, 9, 22, cc, rx=3) + rect(2, 0, 9, 22, cc, rx=3) +
                 rect(-10, -6, 7, 7, cc, rx=2) + rect(3, -6, 7, 7, cc, rx=2))
        out.append(g(d, transform=f"translate({f(cx)},{f(pin_y)}) rotate({f(sway)})"))
        out.append(line(cx - 3, pin_y - 4, cx - 3, pin_y + 1, "#2a2622", 2))
        out.append(line(cx + 3, pin_y - 4, cx + 3, pin_y + 1, "#2a2622", 2))
    # flying papers
    for i in range(3):
        pp = ((tl * 0.55 + i * 0.34) % 1.0)
        px = lerp(520, 20, pp)
        py = 190 + 46 * math.sin(pp * 7 + i * 2) + i * 26
        rr = math.sin(pp * 12 + i) * 50
        out.append(rect(px, py, 15, 19, WHITE, rx=1, opacity=0.9,
                        transform=f"rotate({f(rr)} {f(px)} {f(py)})"))
    # falling shirt
    shirt_at_hand = None
    if 0.7 < tl < 1.45:
        fp = seg(tl, 0.7, 1.42)
        sx = lerp(278, 172, fp)
        sy = lerp(160, 330, fp) + 20 * fp * fp
        rr = 300 * fp
        out.append(g(P("M-22 0 L-22 26 Q-22 44 -14 44 L-6 44 L-4 20 L4 20 L6 44 L14 44 "
                       "Q22 44 22 26 L22 0 Z", fill=WHITE, stroke="#d8d2c4", sw=1.2),
                     transform=f"translate({f(sx)},{f(sy)}) rotate({f(rr)})"))
    # resident at window
    rwin = seg(tl, 1.05, 1.5)
    if rwin > 0:
        ry = 176
        out.append(g(rect(612, 138, 74, 92, WIN_D, stroke="#2e2a26", sw=3) +
                     rect(612, 138, 74, 10, "#2e2a26"),
                     opacity=1))
        out.append(g(circle(646, 176, 12, SKIN) +
                     P("M636 172 q4 -12 14 -9 q8 2 8 9 q-11 -4 -22 0 Z", fill="#8a8278") +
                     circle(656, 166, 6, "#8a8278") +
                     circle(651, 178, 1.5, "#1c1c1c") +
                     P("M648 183 q3 2 6 0.5", stroke="#a34a3a", sw=1.3) +
                     rect(634, 188, 26, 22, "#7a6a54", rx=4) +
                     P("M636 194 Q622 206 626 214", stroke="#7a6a54", sw=6) +
                     circle(627, 216, 3.4, SKIN) +
                     P("M658 194 Q670 204 668 212", stroke="#7a6a54", sw=6) +
                     circle(668, 214, 3.4, SKIN),
                     transform=f"translate(0 {f((1-rwin)*-40)}) opacity {f(rwin)}"))
    # gentleman
    gx = lerp(48, 160, seg(tl, 0, 0.6))
    catch = seg(tl, 1.3, 1.42)
    hold = tl >= 1.42
    reach = None
    if 0.85 < tl < 1.42:
        rp = seg(tl, 0.85, 1.35)
        reach = (26 * rp, -46 * rp)
    elif hold and tl < 2.62:
        reach = (24, -50)
    ph = (tl * 1.8) % 1 if tl < 0.6 else None
    out.append(gentleman(gx, 446, 0.96, 1, ph, umbrella=None, coffee=False, reach=reach,
                         lean=-0.25 if hold else 0))
    if hold:
        hx_, hy_ = gx + 24 * 0.96, 446 + (-50 - 92 + 6) * 0.96 + 92 * 0.0
        hy_ = 446 - 88 * 0.96 - 50 * 0.96 + 44
        hy_ = 446 - 92 * 0.96 - 44
        hx_ = gx + 24 * 0.96
        if tl < 2.62:
            out.append(g(P("M-22 0 L-22 26 Q-22 44 -14 44 L-6 44 L-4 20 L4 20 L6 44 L14 44 "
                           "Q22 44 22 26 L22 0 Z", fill=WHITE, stroke="#d8d2c4", sw=1.2),
                         transform=f"translate({f(hx_)},{f(hy_+46)}) rotate({f(math.sin(tl*2)*4)})"))
            shirt_at_hand = (hx_, hy_)
        else:
            tp = seg(tl, 2.62, 2.92)
            tx_, ty_ = lerp(hx_, 640, tp), lerp(hy_ + 10, 210, tp) - math.sin(tp * math.pi) * 70
            out.append(g(P("M-22 0 L-22 26 Q-22 44 -14 44 L-6 44 L-4 20 L4 20 L6 44 L14 44 "
                           "Q22 44 22 26 L22 0 Z", fill=WHITE, opacity=1 - tp * 0.3),
                         transform=f"translate({f(tx_)},{f(ty_)}) rotate({f(tp*120)})"))
            if tp >= 1:
                out.append(circle(640, 214, 3, SKIN))
    return "".join(out)

# ---------------------------------------------------------------- SCENE 6
def scene6(tl):
    out = []
    out.append(rect(0, 0, 720, 330, "#c9b598"))
    hs = [(0, "#a5654f"), (240, "#9a5a48"), (480, "#b0715a")]
    for hx, hc in hs:
        out.append(rect(hx, 20, 240, 310, hc))
        out.append(brick_texture(hx, 20, 240, 310, "#7a4436", 0.28))
        out.append(windows_row(hx + 40, 60, 2, 44, 58, 30, "#4a4238"))
        out.append(windows_row(hx + 40, 160, 1, 44, 46, 30, "#4a4238"))
        # stoop
        out.append(P(f"M{f(hx+60)} 330 L{f(hx+110)} 330 L{f(hx+130)} 258 L{f(hx+40)} 258 Z",
                     fill="#c4b294"))
        for i in range(4):
            yy = 330 - i * 18
            out.append(line(hx + 46 + i * 5, yy, hx + 124 - i * 5, yy, "#a89678", 2.5))
        out.append(rect(hx + 88, 216, 34, 44, "#3a3026", rx=2))
        out.append(circle(hx + 114, 240, 2, "#c8b88a"))
        out.append(line(hx + 42, 258, hx + 42, 330, "#332e2a", 4))
        out.append(line(hx + 128, 258, hx + 128, 330, "#332e2a", 4))
        for i in range(4):
            out.append(line(hx + 42, 268 + i * 16, hx + 128, 268 + i * 16, "#332e2a", 2.5))
    out.append(rect(0, 330, 720, 120, PAVE))
    out.append(rect(0, 330, 720, 8, PAVE2))
    # walker + dogs
    wx, wy = 400, 428
    spin_p = seg(tl, 2.0, 2.7)
    settle = seg(tl, 2.7, 3.3)
    bundle = (wx - 8, wy - 106)
    jit = math.sin(tl * 10) * 5 if 1.4 < tl < 2.0 else 0
    bx, by = bundle[0] + jit, bundle[1] + jit * 0.6
    dog_defs = [(250, 434, 0.85, 1, "#8a5c3a"), (298, 440, 0.7, 1, "#9a938a"),
                (470, 436, 0.8, -1, "#5a4638"), (528, 440, 0.65, -1, "#e0d8c8"),
                (580, 434, 0.9, -1, "#b8824e")]
    # leashes
    if spin_p <= 0:
        for i, (dx_, dy_, ds_, df_, dc_) in enumerate(dog_defs):
            sag = 16 + (i % 2) * 10
            out.append(leash(bx, by, dx_ + df_ * 10, dy_ - 16, sag))
        out.append(ellipse(360, 372, 34, 20, "none", stroke="#5a4636", sw=2.2, rot=25))
        out.append(ellipse(438, 366, 30, 18, "none", stroke="#5a4636", sw=2.2, rot=-30))
        out.append(ellipse(398, 352, 26, 15, "none", stroke="#5a4636", sw=2.2, rot=60))
        for dx_, dy_, ds_, df_, dc_ in dog_defs:
            lean_out = 0.12 * math.sin(tl * 5 + dx_)
            out.append(dog(dx_, dy_, ds_, df_, dc_, t=tl))
    else:
        # spin: dogs orbit
        R = 150
        th0 = spin_p * 360
        for k in range(3):
            thg = (th0 - 24 * k) * math.pi / 180
            opg = 0.28 if k > 0 else 1.0
            fan = []
            for i in range(5):
                th = thg + i * 72 * math.pi / 180
                ddx, ddy = 400 + math.cos(th) * R, 360 + math.sin(th) * R * 0.42
                fan.append(leash(bx, by, ddx, ddy - 14, 10, opacity=opg))
            out.append(g("".join(fan), opacity=opg))
        out.append(tag("circle", None, cx="400", cy="360", r=f(R * 0.9), fill="none",
                       stroke="#8a857c", stroke_width="2", opacity="0.4",
                       stroke_dasharray="10 12"))
        out.append(tag("circle", None, cx="400", cy="360", r=f(R * 0.55), fill="none",
                       stroke="#8a857c", stroke_width="2", opacity="0.3",
                       stroke_dasharray="8 10"))
        for i in range(5):
            th = th0 * math.pi / 180 + i * 72 * math.pi / 180
            ddx, ddy = 400 + math.cos(th) * R, 360 + math.sin(th) * R * 0.42
            out.append(dog(ddx, ddy, 0.7, 1 if math.cos(th) > 0 else -1, "#8a5c3a", t=tl))
    # walker
    if spin_p <= 0 and settle <= 0:
        out.append(man(wx, wy, 1.0, 1, None, coat="#7a4a78", pants="#4a3a68", hair="#241c14",
                       hatn="#4a3a68"))
        out.append(line(wx - 8, wy - 88, bx - 4, by + 4, "#7a4a78", 7))
        out.append(line(wx + 8, wy - 88, bx + 4, by + 4, "#7a4a78", 7))
        out.append(circle(bx, by, 5, "#5a4636"))
    elif settle > 0:
        out.append(man(wx, wy, 1.0, 1, None, coat="#7a4a78", pants="#4a3a68", hair="#241c14",
                       hatn="#4a3a68"))
        for i, (dx_, dy_, ds_, df_, dc_) in enumerate(dog_defs):
            out.append(leash(wx - 6, wy - 60, dx_ + df_ * 8, dy_ - 16, 18))
        for dx_, dy_, ds_, df_, dc_ in dog_defs:
            out.append(dog(dx_, dy_, ds_, df_, dc_, t=tl, sit=(settle > 0.6)))
        out.append(circle(wx - 6, wy - 60, 4.5, "#5a4636"))
    else:
        out.append(g(man(wx, wy, 1.0, 1, None, coat="#7a4a78", pants="#4a3a68", hair="#241c14",
                         hatn="#4a3a68"), opacity=0.0))
    # gentleman
    if tl < 3.3:
        gx = lerp(64, 240, seg(tl, 0, 0.8))
        kneel = seg(tl, 0.85, 1.25) > 0.5 and tl < 2.75
        rp = seg(tl, 1.3, 1.7)
        reach = (40 * rp + 6, -8) if kneel else None
        ph = (tl * 1.8) % 1 if tl < 0.8 else None
        out.append(gentleman(gx, 440, 1.02, 1, ph, umbrella=None, coffee=False,
                             kneel=kneel, reach=reach, lean=-0.3 if spin_p > 0.1 else 0))
    else:
        gx = lerp(240, 330, seg(tl, 3.35, 4.0))
        out.append(gentleman(gx, 440, 1.02, 1, (tl * 1.75) % 1, umbrella="closed", coffee=True))
        # puppy runs to him then trots beside
        px_ = lerp(500, gx + 44, seg(tl, 3.3, 3.7))
        out.append(dog(px_, 442, 0.5, -1, "#d8a878", t=tl))
    return "".join(out)

# ---------------------------------------------------------------- SCENE 7
def scene7(tl):
    out = []
    out.append(rect(0, 0, 720, 160, "#e8a86a"))
    out.append(rect(0, 160, 720, 60, "#d88a7e"))
    out.append(rect(0, 220, 720, 60, "#a86a80"))
    out.append(rect(0, 280, 720, 50, "#7a5678"))
    out.append(circle(120, 120, 42, "#f2c48a", opacity=0.85))
    out.append(circle(120, 120, 62, "#f2c48a", opacity=0.3))
    out.append(rect(0, 60, 720, 14, "#5a4452"))
    for bx, bw, bh in ((0, 150, 130), (170, 100, 100), (660, 60, 150)):
        out.append(rect(bx, 240 - bh, bw, bh + 40, "#5a4452"))
    # cafe facade
    out.append(rect(300, 40, 420, 340, "#4a3838"))
    out.append(brick_texture(300, 40, 420, 340, "#3a2c2c", 0.3))
    # window
    glow_op = 0.95 + 0.05 * math.sin(tl * 1.8)
    out.append(rect(330, 150, 220, 175, GLOW, opacity=glow_op))
    out.append(rect(330, 150, 220, 175, "none", stroke="#2e2622", sw=6))
    out.append(line(440, 150, 440, 325, "#2e2622", 5))
    for i, px_ in enumerate((370, 415, 500)):
        out.append(line(px_, 150, px_, 175, "#2e2622", 3))
        out.append(circle(px_, 182, 7, "#f2e2b0"))
        out.append(P(f"M{f(px_-9)} 322 v-60 q0 -18 18 -18 q18 0 18 18 v60", fill="#3a2f2a",
                     opacity=0.75))
        out.append(circle(px_, 258, 11, "#3a2f2a", opacity=0.85))
    # awning
    out.append(awning(318, 128, 346, 40, AWNING, "#e8e2d2"))
    # door (open) + interior
    out.append(rect(575, 130, 68, 195, GLOW3))
    out.append(rect(575, 130, 68, 195, "none", stroke="#2e2622", sw=5))
    out.append(line(575, 130, 575, 325, "#2e2622", 5))
    out.append(g(rect(643, 130, 26, 195, "#5a3a2c", stroke="#2e2622", sw=3),
                transform=f"rotate(-34 643 325)"))
    out.append(circle(592, 118, 5, "#d8b24a"))
    out.append(line(592, 118, 592, 124, "#8a6a20", 2))
    if 1.55 < tl < 1.85:
        bp_ = seg(tl, 1.55, 1.85)
        out.append(P("M592 118 q-10 -10 -4 -18", stroke="#e8e2d2", sw=2, opacity=1 - bp_))
        out.append(P("M592 118 q10 -8 6 -16", stroke="#e8e2d2", sw=2, opacity=0.8 * (1 - bp_)))
    # light spill
    out.append(poly([(575, 325), (643, 325), (700, 430), (520, 430)], GLOW, opacity=0.22))
    # chalkboard
    out.append(g(rect(-26, -40, 52, 64, "#2e2a26", rx=3, stroke="#8a5a34", sw=4) +
                 P("M-16 -20 q10 -6 20 0 q8 5 14 -2", stroke="#e8e2d2", sw=2) +
                 P("M-14 -6 h26 M-14 2 h18", stroke="#c8b88a", sw=2),
                 transform=f"translate(300,416) rotate(-3)"))
    # couple outside
    out.append(man(238, 436, 0.9, 1, None, coat="#5a4a5a", pants="#3a3440", hair="#241c14"))
    out.append(man(272, 440, 0.92, -1, None, coat="#8a4a4a", pants="#3a3a42",
                   hair="#4a3020", tie="#8a2a2a"))
    if tl < 1.9:
        out.append(circle(255, 356, 3, "#f2e2b0", opacity=0.6 + 0.4 * math.sin(tl * 3)))
    # string lights
    out.append(P("M20 70 Q360 110 700 66", stroke="#3a3230", sw=1.6, dash="2 6"))
    for i in range(8):
        px_ = 60 + i * 84
        py_ = 70 + 40 * math.sin(math.pi * (px_ - 20) / 680) * 0.9
        out.append(circle(px_, py_ + 4, 3, "#f2c48a", opacity=0.9))
    # ground
    out.append(rect(0, 380, 720, 70, "#8a7c6c"))
    out.append(rect(0, 380, 720, 6, "#766a5c"))
    # gentleman walking to cafe
    gx = lerp(56, 340, seg(tl, 0, 1.3))
    if tl < 1.5:
        out.append(gentleman(gx, 444, 1.04, 1, (tl * 1.8) % 1, umbrella="closed", coffee=True))
    elif tl < 2.0:
        gx2 = lerp(340, 560, seg(tl, 1.5, 1.95))
        op = 1 - seg(tl, 1.88, 2.0)
        out.append(gentleman(gx2, lerp(444, 428, seg(tl, 1.5, 1.95)), 1.04, 1,
                             (tl * 1.5) % 1, umbrella="closed", coffee=True, opacity=op))
    return "".join(out)

SCENES = [(scene1, 4.0), (scene2, 5.0), (scene3, 3.0), (scene4, 3.0),
          (scene5, 3.0), (scene6, 4.0), (scene7, 2.0)]

def panel_body(t):
    tl = t
    for fn, dur in SCENES:
        if tl < dur - 1e-6 or fn is SCENES[-1][0]:
            return fn(min(tl, dur - 1e-6)), dur, tl
        tl -= dur
    return scene7(1.999), 2.0, 22.0
