#!/usr/bin/env python3
"""The Cat Clearly Did Not Knock Over That Mug.

One square picture, drawn entirely with the Python standard library:
an orange tabby sitting beside a freshly tipped coffee mug, wearing a
tilted halo, whistling, looking pointedly the other way -- while a trail
of coffee paw-prints leads from the spill straight to its raised,
still-dripping paw.

Writes /output/entry.png when that directory exists (the make.fun
harness), otherwise ./entry.png. 1024x1024, rendered at 2x and
box-downsampled for clean edges.
"""

import math
import os
import struct
import zlib

SS = 2                      # supersample factor
W = H = 1024
CW, CH = W * SS, H * SS

# ---------------------------------------------------------------- canvas

class Canvas:
    def __init__(self):
        self.rows = [bytearray(CW * 3) for _ in range(CH)]

    def span(self, y, x0, x1, color, alpha=255):
        """Fill one horizontal span (canvas pixels) with colour/alpha."""
        if y < 0 or y >= CH:
            return
        x0 = max(0, int(x0)); x1 = min(CW - 1, int(x1))
        if x1 < x0:
            return
        row = self.rows[y]
        r, g, b = color
        if alpha >= 255:
            row[x0 * 3:(x1 + 1) * 3] = bytes((r, g, b)) * (x1 - x0 + 1)
        else:
            a = alpha / 255.0
            ia = 1.0 - a
            seg = row[x0 * 3:(x1 + 1) * 3]
            out = bytearray(len(seg))
            out[0::3] = bytes(int(r * a + v * ia) for v in seg[0::3])
            out[1::3] = bytes(int(g * a + v * ia) for v in seg[1::3])
            out[2::3] = bytes(int(b * a + v * ia) for v in seg[2::3])
            row[x0 * 3:(x1 + 1) * 3] = out

    def rect(self, x, y, w, h, color, alpha=255):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self.span(yy, x * SS, (x + w) * SS - 1, color, alpha)

    def vgrad(self, y0, y1, top, bottom, x0=0, x1=W):
        for yy in range(int(y0 * SS), int(y1 * SS)):
            t = (yy / SS - y0) / max(1.0, y1 - y0)
            c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
            self.span(yy, x0 * SS, x1 * SS - 1, c)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255, rot=0.0):
        if rot:
            pts = []
            cr, sr = math.cos(rot), math.sin(rot)
            for i in range(72):
                t = 2 * math.pi * i / 72
                ex, ey = rx * math.cos(t), ry * math.sin(t)
                pts.append((cx + ex * cr - ey * sr, cy + ex * sr + ey * cr))
            self.polygon(pts, color, alpha)
            return
        y_lo, y_hi = int((cy - ry) * SS), int((cy + ry) * SS)
        for yy in range(y_lo, y_hi + 1):
            dy = (yy / SS - cy) / ry
            if abs(dy) > 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy)
            self.span(yy, (cx - dx) * SS, (cx + dx) * SS - 1, color, alpha)

    def polygon(self, pts, color, alpha=255):
        """Even-odd scanline fill; pts may hold several contours
        separated by None (for rings / holes)."""
        contours, cur = [], []
        for p in pts:
            if p is None:
                if cur:
                    contours.append(cur); cur = []
            else:
                cur.append(p)
        if cur:
            contours.append(cur)
        edges = []
        for c in contours:
            for i in range(len(c)):
                x1, y1 = c[i]; x2, y2 = c[(i + 1) % len(c)]
                if y1 != y2:
                    edges.append((min(y1, y2), max(y1, y2), x1, y1, x2, y2))
        if not edges:
            return
        y_lo = int(min(e[0] for e in edges) * SS)
        y_hi = int(max(e[1] for e in edges) * SS)
        for yy in range(y_lo, y_hi + 1):
            y = (yy + 0.5) / SS
            xs = []
            for (ya, yb, x1, y1, x2, y2) in edges:
                if ya <= y < yb:
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(yy, xs[i] * SS, xs[i + 1] * SS - 1, color, alpha)

    def capsule(self, x1, y1, x2, y2, r, color, alpha=255):
        dx, dy = x2 - x1, y2 - y1
        ln = math.hypot(dx, dy) or 1.0
        px, py = -dy / ln * r, dx / ln * r
        self.polygon([(x1 + px, y1 + py), (x2 + px, y2 + py),
                      (x2 - px, y2 - py), (x1 - px, y1 - py)], color, alpha)
        self.ellipse(x1, y1, r, r, color, alpha)
        self.ellipse(x2, y2, r, r, color, alpha)

    def stroke(self, pts, r, color, alpha=255):
        for i in range(len(pts) - 1):
            self.capsule(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                         r, color, alpha)

    def arc(self, cx, cy, rx, ry, a0, a1, r, color, alpha=255, rot=0.0):
        n = max(8, int(abs(a1 - a0) * max(rx, ry) / 6))
        pts = []
        cr, sr = math.cos(rot), math.sin(rot)
        for i in range(n + 1):
            t = a0 + (a1 - a0) * i / n
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + ex * cr - ey * sr, cy + ex * sr + ey * cr))
        self.stroke(pts, r, color, alpha)

    def bezier(self, p0, p1, p2, p3, r, color, alpha=255):
        pts = []
        for i in range(33):
            t = i / 32; u = 1 - t
            pts.append((u**3 * p0[0] + 3 * u * u * t * p1[0] +
                        3 * u * t * t * p2[0] + t**3 * p3[0],
                        u**3 * p0[1] + 3 * u * u * t * p1[1] +
                        3 * u * t * t * p2[1] + t**3 * p3[1]))
        self.stroke(pts, r, color, alpha)


def bez_pts(p0, p1, p2, p3, n=24):
    pts = []
    for i in range(n + 1):
        t = i / n; u = 1 - t
        pts.append((u**3 * p0[0] + 3 * u * u * t * p1[0] +
                    3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] +
                    3 * u * t * t * p2[1] + t**3 * p3[1]))
    return pts

# ---------------------------------------------------------------- palette

CREAM_WALL_TOP = (250, 238, 214)
CREAM_WALL_BOT = (243, 222, 186)
TILE = (168, 205, 196)
TILE_DARK = (140, 184, 174)
TABLE_TOP = (196, 138, 86)
TABLE_BOT = (160, 102, 58)
TABLE_EDGE = (122, 74, 40)
INK = (58, 40, 34)
ORANGE = (240, 150, 62)
ORANGE_DARK = (214, 116, 40)
ORANGE_DEEP = (188, 92, 30)
CREAM_FUR = (255, 240, 218)
PINK = (242, 140, 150)
PINK_DEEP = (224, 104, 122)
GREEN_EYE = (62, 158, 96)
COFFEE = (122, 72, 38)
COFFEE_DARK = (70, 36, 18)
COFFEE_LIGHT = (150, 96, 52)
MUG_RED = (206, 52, 48)
MUG_DARK = (164, 34, 34)
MUG_LIGHT = (232, 96, 84)
GOLD = (246, 196, 72)
WHITE = (255, 252, 246)

# ---------------------------------------------------------------- scene

def draw(cv):
    # --- room -----------------------------------------------------------
    cv.vgrad(0, 700, CREAM_WALL_TOP, CREAM_WALL_BOT)
    # mint tile band
    cv.rect(0, 560, W, 140, TILE)
    for x in range(0, W + 1, 128):
        cv.rect(x - 3, 560, 6, 140, TILE_DARK)
    cv.rect(0, 624, W, 6, TILE_DARK)
    cv.rect(0, 552, W, 10, (226, 196, 152))
    # soft light pool behind the cat
    cv.ellipse(430, 430, 430, 430, (255, 246, 222), alpha=45)

    # crooked picture frame, top right: a fish, hanging by one corner
    frame = [(742, 92), (942, 128), (918, 292), (718, 256)]
    cv.polygon([(x + 8, y + 10) for x, y in frame], (120, 84, 52), alpha=90)
    cv.polygon(frame, (146, 96, 56))
    inner = [(766, 118), (916, 146), (898, 266), (748, 238)]
    cv.polygon(inner, (214, 234, 238))
    # little fish inside, also looking away
    cv.ellipse(828, 196, 52, 26, (110, 176, 208), rot=0.16)
    cv.polygon([(876, 196), (904, 172), (902, 222)], (86, 150, 188))
    cv.ellipse(796, 188, 6, 6, INK)
    cv.arc(782, 202, 12, 8, 0.4, 2.4, 3, INK)

    # wall clock, top left, stopped at the moment of the crime
    cv.ellipse(128, 138, 74, 74, (146, 96, 56))
    cv.ellipse(128, 138, 62, 62, WHITE)
    for i in range(12):
        a = i * math.pi / 6
        cv.capsule(128 + 50 * math.cos(a), 138 + 50 * math.sin(a),
                   128 + 56 * math.cos(a), 138 + 56 * math.sin(a), 3, INK)
    cv.capsule(128, 138, 128, 96, 5, INK)          # minute hand up
    cv.capsule(128, 138, 160, 152, 5, INK)         # hour hand
    cv.ellipse(128, 138, 7, 7, MUG_RED)

    # --- table ----------------------------------------------------------
    cv.vgrad(700, 1024, TABLE_TOP, TABLE_BOT)
    cv.rect(0, 700, W, 10, (216, 162, 108))
    for i, y in enumerate((782, 872, 956)):        # plank seams
        cv.rect(0, y, W, 5, TABLE_EDGE, alpha=110)
    for (x, y, ln) in ((60, 742, 240), (700, 748, 260), (120, 916, 300),
                       (640, 1000, 320), (40, 1004, 200)):
        cv.capsule(x, y, x + ln, y, 3, TABLE_EDGE, alpha=45)

    # shadows
    cv.ellipse(440, 896, 300, 52, (90, 50, 26), alpha=110)
    cv.ellipse(790, 892, 200, 34, (90, 50, 26), alpha=60)

    # --- coffee spill (under everything on the table) -------------------
    for (x, y, rx, ry) in ((760, 892, 210, 52), (640, 902, 130, 40),
                           (880, 884, 120, 42), (700, 866, 120, 34),
                           (830, 924, 150, 34), (580, 922, 80, 28)):
        cv.ellipse(x, y, rx, ry, COFFEE)
    cv.ellipse(770, 890, 160, 36, COFFEE_DARK, alpha=90)
    cv.ellipse(710, 872, 96, 18, COFFEE_LIGHT, alpha=130)
    cv.ellipse(856, 908, 70, 14, COFFEE_LIGHT, alpha=90)
    for (x, y, r) in ((512, 916, 15), (978, 868, 11), (932, 946, 13),
                      (600, 958, 10), (990, 916, 8), (548, 876, 9)):
        cv.ellipse(x, y, r, r * 0.55, COFFEE)
    # one short drip over the table edge
    cv.capsule(862, 936, 862, 978, 8, COFFEE)
    cv.ellipse(862, 984, 10, 12, COFFEE)

    # --- tail, waving casually on the far side from the mug -----------
    tail = bez_pts((292, 856), (188, 820), (172, 700), (226, 612))
    tail += bez_pts((226, 612), (238, 552), (272, 522), (306, 536))[1:]
    cv.stroke(tail, 27, ORANGE)
    for t in (0.22, 0.46, 0.68):
        i = int(t * (len(tail) - 1))
        x, y = tail[i]
        cv.capsule(x - 24, y - 6, x + 22, y + 10, 8, ORANGE_DEEP)
    tip = tail[-1]
    cv.ellipse(tip[0], tip[1], 26, 24, CREAM_FUR)

    # --- cat body -------------------------------------------------------
    # haunches + torso: one big calm pear
    body = (bez_pts((252, 884), (236, 660), (300, 520), (430, 500)) +
            bez_pts((430, 500), (560, 520), (624, 660), (608, 884))[1:] +
            [(252, 884)])
    cv.polygon(body, ORANGE)
    # side shading
    cv.ellipse(560, 720, 66, 170, ORANGE_DARK, alpha=110, rot=0.12)
    cv.ellipse(300, 720, 52, 160, ORANGE_DARK, alpha=80, rot=-0.12)
    # cream chest bib
    bib = (bez_pts((356, 560), (340, 700), (372, 830), (430, 852)) +
           bez_pts((430, 852), (488, 830), (520, 700), (504, 560))[1:] +
           bez_pts((504, 560), (466, 596), (394, 596), (356, 560))[1:])
    cv.polygon(bib, CREAM_FUR)
    # flank stripes
    for (x, y, dx) in ((292, 640, 44), (286, 712, 50), (568, 640, -44),
                       (574, 712, -50)):
        cv.capsule(x, y, x + dx, y + 16, 10, ORANGE_DEEP)

    # planted front leg (left), paw neat on the table
    cv.capsule(366, 700, 356, 852, 40, ORANGE)
    cv.ellipse(352, 868, 52, 30, CREAM_FUR)
    for dx in (-26, 0, 26):
        cv.capsule(352 + dx, 848, 352 + dx, 876, 4, ORANGE_DEEP)

    # hind paws peeking out at the base
    cv.ellipse(272, 884, 66, 34, ORANGE)
    cv.ellipse(272, 890, 52, 26, CREAM_FUR)
    for dx in (-28, 0, 28):
        cv.capsule(272 + dx, 872, 272 + dx, 900, 4, ORANGE_DEEP)

    cv.ellipse(566, 884, 60, 32, ORANGE)
    cv.ellipse(566, 890, 46, 24, CREAM_FUR)
    for dx in (-24, 0, 24):
        cv.capsule(566 + dx, 874, 566 + dx, 900, 4, ORANGE_DEEP)

    # raised front leg (right): bent, paw dangling, coffee dripping off it
    cv.capsule(512, 668, 612, 742, 38, ORANGE)
    cv.capsule(612, 742, 640, 656, 34, ORANGE)
    for (x, y) in ((566, 712), (622, 700)):
        cv.capsule(x - 26, y - 8, x + 24, y + 14, 8, ORANGE_DEEP)
    # dangling paw, toes down, pad showing
    cv.ellipse(646, 632, 44, 52, CREAM_FUR, rot=0.25)
    cv.ellipse(650, 648, 20, 24, PINK, rot=0.25)
    for (x, y) in ((618, 612), (642, 600), (668, 606)):
        cv.ellipse(x, y, 10, 13, PINK_DEEP)
    # the drip: a coffee bead falling from the paw toward the spill
    cv.ellipse(668, 702, 11, 18, COFFEE)
    cv.ellipse(668, 764, 8, 14, COFFEE, alpha=210)
    cv.ellipse(668, 834, 14, 7, COFFEE)
    cv.arc(668, 840, 34, 11, 0.15 * math.pi, 0.85 * math.pi, 4,
           COFFEE_LIGHT, alpha=210)

    # --- head -----------------------------------------------------------
    # ears
    for (pts, inner_pts) in (
            ([(268, 300), (252, 138), (392, 216)],
             [(292, 272), (288, 186), (356, 232)]),
            ([(592, 300), (608, 138), (468, 216)],
             [(568, 272), (572, 186), (504, 232)])):
        cv.polygon(pts, ORANGE)
        cv.polygon(inner_pts, PINK)
    # skull: wide cheeks, calm round face
    cv.ellipse(430, 372, 208, 186, ORANGE)
    cv.ellipse(430, 448, 196, 128, ORANGE)          # cheek mass
    # forehead stripes
    for (x, y0, y1) in ((430, 196, 252), (372, 206, 258), (488, 206, 258)):
        cv.capsule(x, y0, x, y1, 11, ORANGE_DEEP)
    # cheek stripes
    for (x, y, dx) in ((252, 420, 52), (258, 478, 48), (608, 420, -52),
                       (602, 478, -48)):
        cv.capsule(x, y, x + dx, y + 10, 9, ORANGE_DEEP)
    # cream muzzle
    cv.ellipse(430, 486, 118, 78, CREAM_FUR)
    cv.ellipse(376, 462, 62, 48, CREAM_FUR)
    cv.ellipse(484, 462, 62, 48, CREAM_FUR)

    # eyes: huge, wide, and looking hard the other way (up-left)
    for cx in (342, 518):
        cv.ellipse(cx, 372, 54, 62, WHITE)
        cv.ellipse(cx - 26, 344, 30, 38, GREEN_EYE)     # iris, averted
        cv.ellipse(cx - 30, 342, 13, 24, INK)           # pupil
        cv.ellipse(cx - 38, 326, 8, 10, WHITE)          # glint
        cv.arc(cx, 372, 56, 64, math.pi * 1.12, math.pi * 1.88, 5, INK)
    # raised innocent brows
    cv.arc(342, 300, 52, 30, math.pi * 1.15, math.pi * 1.85, 8, ORANGE_DEEP)
    cv.arc(518, 300, 52, 30, math.pi * 1.15, math.pi * 1.85, 8, ORANGE_DEEP)

    # nose + whistling mouth, pushed to the side away from the mug
    cv.polygon([(408, 452), (452, 452), (430, 478)], PINK_DEEP)
    cv.capsule(430, 478, 430, 494, 5, INK)
    cv.ellipse(392, 512, 17, 20, INK)                    # whistle 'o'
    cv.ellipse(392, 512, 8, 11, (122, 62, 58))
    cv.arc(452, 500, 34, 22, 0.15 * math.pi, 0.75 * math.pi, 6, INK)
    # blush: caught, but composed
    cv.ellipse(300, 478, 34, 18, PINK, alpha=110)
    cv.ellipse(560, 478, 34, 18, PINK, alpha=110)
    # whiskers, perfectly still
    for (y0, y1) in ((452, 428), (478, 478), (504, 528)):
        cv.capsule(330, y0, 196, y1, 4, (255, 255, 255), alpha=220)
        cv.capsule(530, y0, 664, y1, 4, (255, 255, 255), alpha=220)

    # tilted halo: innocence, slightly askew
    cv.arc(430, 128, 104, 30, 0, 2 * math.pi, 11, GOLD, rot=-0.10)
    cv.arc(430, 128, 104, 30, math.pi * 1.05, math.pi * 1.7, 5,
           (255, 226, 140), rot=-0.10)
    for (x, y, r) in ((306, 96, 7), (560, 84, 6), (522, 150, 5)):
        cv.polygon([(x, y - r * 2), (x + r, y), (x, y + r * 2), (x - r, y)],
                   GOLD)

    # whistling notes drifting up-left, away from the scene of the crime
    for (x, y, s, col) in ((206, 478, 0.85, INK), (158, 402, 0.68, INK),
                           (128, 330, 0.52, INK)):
        cv.ellipse(x, y, 16 * s, 12 * s, col, rot=-0.35)
        cv.capsule(x + 14 * s, y - 4 * s, x + 14 * s, y - 58 * s, 6 * s, col)
        cv.polygon([(x + 14 * s, y - 58 * s), (x + 42 * s, y - 44 * s),
                    (x + 14 * s, y - 30 * s)], col)

    # --- the mug, on its side, still steaming ---------------------------
    # handle: a small loop kicked up above the body, both ends attached
    cv.arc(836, 734, 60, 54, math.pi * 0.88, math.pi * 2.12, 15, MUG_DARK)
    cv.arc(836, 734, 60, 54, math.pi * 0.88, math.pi * 2.12, 9, MUG_RED)
    # body: a tipped cylinder lying toward the cat, flat base to the right
    mug = (bez_pts((706, 730), (800, 706), (896, 714), (922, 760)) +
           bez_pts((922, 760), (936, 820), (916, 872), (862, 888))[1:] +
           bez_pts((862, 888), (780, 900), (712, 892), (692, 856))[1:] +
           bez_pts((692, 856), (680, 800), (686, 752), (706, 730))[1:])
    cv.polygon(mug, MUG_RED)
    cv.ellipse(816, 756, 92, 26, MUG_LIGHT, alpha=150, rot=0.06)
    # a paw print printed on the mug (the owner's mark)
    cv.ellipse(848, 828, 18, 15, WHITE, rot=0.3)
    for (x, y) in ((820, 806), (840, 796), (862, 798), (878, 810)):
        cv.ellipse(x, y, 8, 10, WHITE, rot=0.3)
    # open mouth of the mug, facing the cat, coffee pooled in the rim
    cv.ellipse(700, 808, 44, 80, MUG_DARK, rot=0.08)
    cv.ellipse(700, 808, 34, 68, WHITE, rot=0.08)
    cv.ellipse(700, 808, 27, 58, (238, 226, 210), rot=0.08)
    cv.ellipse(702, 846, 24, 34, COFFEE, rot=0.08)
    cv.ellipse(694, 826, 10, 16, COFFEE_LIGHT, alpha=160, rot=0.08)
    # coffee pouring from the lip into the puddle
    cv.polygon([(672, 856), (702, 868), (696, 904), (660, 898)], COFFEE)
    cv.ellipse(680, 904, 28, 10, COFFEE_DARK)

    # steam curls off the mug mouth and the spill, thin and faint
    for (x, y, s) in ((716, 706, 0.9), (812, 688, 0.7)):
        cv.bezier((x, y), (x - 30 * s, y - 48 * s), (x + 30 * s, y - 88 * s),
                  (x - 4 * s, y - 138 * s), 6 * s, WHITE, alpha=115)

    # --- the evidence: coffee paw-prints from spill to cat --------------
    def pawprint(x, y, s, rot):
        cr, sr = math.cos(rot), math.sin(rot)
        def place(dx, dy):
            return (x + (dx * cr - dy * sr) * s, y + (dx * sr + dy * cr) * s)
        px, py = place(0, 10)
        cv.ellipse(px, py, 17 * s, 13 * s, COFFEE_DARK, alpha=225, rot=rot)
        for (dx, dy) in ((-20, -8), (-7, -16), (7, -16), (20, -8)):
            px, py = place(dx, dy)
            cv.ellipse(px, py, 7 * s, 9 * s, COFFEE_DARK, alpha=225, rot=rot)

    pawprint(618, 918, 1.05, -0.5)
    pawprint(538, 944, 1.0, -0.9)
    pawprint(458, 932, 0.95, -1.25)
    pawprint(386, 950, 0.9, -1.5)

    # vignette corners for a finished poster feel
    for (x, y) in ((0, 0), (W, 0), (0, H), (W, H)):
        cv.ellipse(x, y, 340, 340, (96, 58, 34), alpha=20)

# ---------------------------------------------------------------- output

def downsample(cv):
    out = []
    for y in range(H):
        r0, r1 = cv.rows[2 * y], cv.rows[2 * y + 1]
        row = bytearray(W * 3)
        for x in range(W):
            i, j = x * 6, x * 3
            row[j] = (r0[i] + r0[i + 3] + r1[i] + r1[i + 3]) >> 2
            row[j + 1] = (r0[i + 1] + r0[i + 4] + r1[i + 1] + r1[i + 4]) >> 2
            row[j + 2] = (r0[i + 2] + r0[i + 5] + r1[i + 2] + r1[i + 5]) >> 2
        out.append(bytes(row))
    return out


def write_png(path, rows):
    raw = b"".join(b"\x00" + r for r in rows)
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(raw, 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    cv = Canvas()
    draw(cv)
    rows = downsample(cv)
    out = "/output/entry.png" if os.path.isdir("/output") else "entry.png"
    size = write_png(out, rows)
    print(f"wrote {out} {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
