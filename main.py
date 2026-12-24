#!/usr/bin/env python3
"""The Midnight Meow Bakery - a cat secretly running a Christmas bakery.

Drawn entirely programmatically with the Python standard library only:
a tiny scanline rasteriser renders the scene at 2x supersampling, box
downsamples it to 1024x1024, and encodes the PNG with zlib + struct.
Writes /output/entry.png. Deterministic (fixed seed).
"""
import binascii
import math
import os
import random
import struct
import zlib

W = H = 1024
SS = 2                      # supersampling factor for smooth edges
S = W * SS
rng = random.Random(1225)
buf = [bytearray(S * 3) for _ in range(S)]


def _blend_tables(col, a):
    """Per-channel translation tables for alpha-blending a fixed colour."""
    ia = 255 - a
    return tuple(bytes((c * a + v * ia) // 255 for v in range(256))
                 for c in col[:3])


_tables = {}


def span(y, x0, x1, col):
    """Fill one supersampled scanline span [x0, x1) on row y."""
    if y < 0 or y >= S:
        return
    x0 = max(0, x0)
    x1 = min(S, x1)
    if x1 <= x0:
        return
    row = buf[y]
    if len(col) == 3 or col[3] >= 255:
        row[x0 * 3:x1 * 3] = bytes(col[:3]) * (x1 - x0)
    elif col[3] > 0:
        key = (col[:3], col[3])
        tabs = _tables.get(key)
        if tabs is None:
            tabs = _tables[key] = _blend_tables(col, col[3])
        for ch in range(3):
            seg = bytes(row[x0 * 3 + ch:x1 * 3:3])
            row[x0 * 3 + ch:x1 * 3:3] = seg.translate(tabs[ch])


def _sc(v):
    return int(round(v * SS))


def rect(x0, y0, x1, y1, col):
    xa, xb = _sc(x0), _sc(x1)
    for y in range(_sc(y0), _sc(y1)):
        span(y, xa, xb, col)


def _rr_span(y, xa, ya, xb, yb, r):
    """Horizontal span of a rounded rect on supersampled row y."""
    if y < ya or y >= yb:
        return None
    inset = 0
    if y < ya + r:
        dy = ya + r - y - 0.5
        inset = int(r - math.sqrt(max(0.0, r * r - dy * dy)))
    elif y >= yb - r:
        dy = y - (yb - r) + 0.5
        inset = int(r - math.sqrt(max(0.0, r * r - dy * dy)))
    return xa + inset, xb - inset


def rr(x0, y0, x1, y1, rad, col, outline=None, ow=3):
    """Rounded rectangle, optionally with an outline ring."""
    xa, ya, xb, yb, r = _sc(x0), _sc(y0), _sc(x1), _sc(y1), _sc(rad)
    if outline is not None:
        o = _sc(ow)
        for y in range(ya, yb):
            outer = _rr_span(y, xa, ya, xb, yb, r)
            inner = _rr_span(y, xa + o, ya + o, xb - o, yb - o,
                             max(0, r - o))
            if inner is None:
                span(y, outer[0], outer[1], outline)
            else:
                span(y, outer[0], inner[0], outline)
                span(y, inner[1], outer[1], outline)
        if col is not None:
            rr(x0 + ow, y0 + ow, x1 - ow, y1 - ow,
               max(0, rad - ow), col)
        return
    for y in range(ya, yb):
        sp = _rr_span(y, xa, ya, xb, yb, r)
        if sp:
            span(y, sp[0], sp[1], col)


def _ell_span(y, cx, cy, rx, ry):
    if ry <= 0 or y < cy - ry or y > cy + ry:
        return None
    t = (y - cy) / ry
    dx = int(rx * math.sqrt(max(0.0, 1.0 - t * t)))
    return cx - dx, cx + dx + 1


def ell(cx, cy, rx, ry, col, outline=None, ow=3):
    """Ellipse by centre and radii, optionally with an outline ring."""
    cx, cy, rx, ry = _sc(cx), _sc(cy), _sc(rx), _sc(ry)
    if outline is not None:
        o = _sc(ow)
        for y in range(cy - ry, cy + ry + 1):
            outer = _ell_span(y, cx, cy, rx, ry)
            inner = _ell_span(y, cx, cy, rx - o, ry - o)
            if outer is None:
                continue
            if inner is None:
                span(y, outer[0], outer[1], outline)
            else:
                span(y, outer[0], inner[0], outline)
                span(y, inner[1], outer[1], outline)
        if col is not None:
            ell(cx / SS, cy / SS, (rx - o) / SS, (ry - o) / SS, col)
        return
    for y in range(cy - ry, cy + ry + 1):
        sp = _ell_span(y, cx, cy, rx, ry)
        if sp:
            span(y, sp[0], sp[1], col)


def circ(x, y, r, col, outline=None, ow=3):
    ell(x, y, r, r, col, outline, ow)


def poly(pts, col, outline=None, ow=3):
    """Filled polygon (scanline even-odd), optionally outlined."""
    sp = [(_sc(x), _sc(y)) for x, y in pts]
    ys = [p[1] for p in sp]
    n = len(sp)
    if col is not None:
        for y in range(min(ys), max(ys)):
            yc = y + 0.5
            nodes = []
            for i in range(n):
                x1, y1 = sp[i]
                x2, y2 = sp[(i + 1) % n]
                if (y1 <= yc < y2) or (y2 <= yc < y1):
                    nodes.append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                span(y, int(round(nodes[i])), int(round(nodes[i + 1])), col)
    if outline is not None:
        for i in range(n):
            line([pts[i], pts[(i + 1) % n]], outline, ow)


def line(pts, col, width=4):
    """Thick polyline with round joints and caps."""
    r = width / 2.0
    for i in range(len(pts) - 1):
        (x1, y1), (x2, y2) = pts[i], pts[i + 1]
        dx, dy = x2 - x1, y2 - y1
        ln = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / ln * r, dx / ln * r
        poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
              (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], col)
    for x, y in pts:
        circ(x, y, r, col)


def arc(cx, cy, rx, ry, a0, a1, col, width=4):
    """Elliptical arc, angles in degrees (0 = east, clockwise)."""
    steps = max(8, int(abs(a1 - a0) / 6))
    pts = []
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    line(pts, col, width)


def glow(x, y, r, col, alpha=60):
    """Soft radial glow: concentric translucent discs, strongest inside."""
    steps = 14
    for i in range(steps, 0, -1):
        circ(x, y, r * i / steps, col + (max(2, alpha // steps),))


# --- tiny stroke font (cap height 1, width 0.7) for signs and menus ---
_FONT = {
    "A": [[(0, 1), (.35, 0), (.7, 1)], [(.16, .66), (.54, .66)]],
    "B": [[(0, 0), (0, 1)],
          [(0, 0), (.42, 0), (.6, .16), (.6, .32), (.42, .48), (0, .48)],
          [(0, .48), (.48, .48), (.66, .66), (.66, .84), (.48, 1), (0, 1)]],
    "C": [[(.66, .18), (.48, .02), (.24, .02), (.06, .2), (.02, .5),
           (.06, .8), (.24, .98), (.48, .98), (.66, .82)]],
    "D": [[(0, 0), (0, 1)],
          [(0, 0), (.4, 0), (.64, .24), (.64, .76), (.4, 1), (0, 1)]],
    "E": [[(.62, 0), (0, 0), (0, 1), (.62, 1)], [(0, .5), (.5, .5)]],
    "F": [[(.62, 0), (0, 0), (0, 1)], [(0, .5), (.48, .5)]],
    "G": [[(.66, .2), (.48, .02), (.24, .02), (.06, .2), (.02, .5),
           (.06, .8), (.24, .98), (.5, .98), (.66, .82), (.66, .58),
           (.42, .58)]],
    "H": [[(0, 0), (0, 1)], [(.7, 0), (.7, 1)], [(0, .5), (.7, .5)]],
    "I": [[(.35, 0), (.35, 1)], [(.12, 0), (.58, 0)], [(.12, 1), (.58, 1)]],
    "K": [[(0, 0), (0, 1)], [(.64, 0), (0, .52)], [(.18, .38), (.66, 1)]],
    "L": [[(0, 0), (0, 1), (.62, 1)]],
    "M": [[(0, 1), (0, 0), (.35, .55), (.7, 0), (.7, 1)]],
    "N": [[(0, 1), (0, 0), (.7, 1), (.7, 0)]],
    "O": [[(.35, 0), (.58, .08), (.7, .3), (.7, .7), (.58, .92), (.35, 1),
           (.12, .92), (0, .7), (0, .3), (.12, .08), (.35, 0)]],
    "P": [[(0, 1), (0, 0), (.44, 0), (.64, .16), (.64, .36), (.44, .52),
           (0, .52)]],
    "R": [[(0, 1), (0, 0), (.44, 0), (.64, .16), (.64, .36), (.44, .52),
           (0, .52)], [(.36, .52), (.68, 1)]],
    "S": [[(.64, .16), (.46, .02), (.22, .04), (.06, .2), (.1, .4),
           (.3, .5), (.52, .58), (.64, .74), (.56, .94), (.32, 1),
           (.08, .88)]],
    "T": [[(0, 0), (.7, 0)], [(.35, 0), (.35, 1)]],
    "U": [[(0, 0), (0, .72), (.14, .95), (.35, 1), (.56, .95), (.7, .72),
           (.7, 0)]],
    "W": [[(0, 0), (.16, 1), (.35, .35), (.54, 1), (.7, 0)]],
    "Y": [[(0, 0), (.35, .45), (.7, 0)], [(.35, .45), (.35, 1)]],
    "(": [[(.5, 0), (.24, .18), (.14, .5), (.24, .82), (.5, 1)]],
    ")": [[(.2, 0), (.46, .18), (.56, .5), (.46, .82), (.2, 1)]],
    "-": [[(.08, .52), (.58, .52)]],
    "~": [[(.02, .55), (.2, .38), (.38, .55), (.56, .38), (.68, .5)]],
    "'": [[(.35, 0), (.3, .24)]],
}


def text(x, y, s, size, col, shadow=None):
    """Centred stroke-font text; size is the cap height in pixels."""
    s = s.upper()
    adv = [0.52 * size if ch == " " else 0.88 * size for ch in s]
    total = sum(adv) - (0.18 * size if s else 0)
    cx = x - total / 2.0
    top = y - size / 2.0
    width = max(2.0, size * 0.17)
    passes = [(shadow, 2.0, 2.5)] if shadow else []
    passes.append((col, 0.0, 0.0))
    for colour, ox, oy in passes:
        px = cx
        for ch, a in zip(s, adv):
            if ch == ".":
                circ(px + 0.35 * size + ox, top + 0.94 * size + oy,
                     width * 0.55, colour)
            elif ch == "!":
                line([(px + 0.35 * size + ox, top + oy),
                      (px + 0.35 * size + ox, top + 0.68 * size + oy)],
                     colour, width)
                circ(px + 0.35 * size + ox, top + 0.94 * size + oy,
                     width * 0.55, colour)
            elif ch in _FONT:
                for stroke in _FONT[ch]:
                    line([(px + gx * size + ox, top + gy * size + oy)
                          for gx, gy in stroke], colour, width)
            px += a


# ---------- background: cosy night bakery wall + floor ----------
for yy in range(H):
    t = yy / H
    if yy < 760:
        col = (int(28 + 58 * t), int(56 + 32 * t), int(68 - 8 * t))
    else:
        f = (yy - 760) / 264
        col = (int(98 - 32 * f), int(64 - 20 * f), 38)
    rect(0, yy, W, yy + 1, col)
for x in range(0, W, 128):                       # wall planks
    line([(x, 0), (x, 760)], (255, 255, 255, 16), 2)
for y in range(90, 760, 90):
    line([(0, y), (W, y)], (0, 0, 0, 28), 2)
for x in range(-200, W + 200, 110):              # floor boards
    line([(x, 760), (x - 70, H)], (0, 0, 0, 60), 3)
glow(512, 430, 440, (255, 176, 84), 84)          # warm hearth light

# ---------- window (left top): snowy night, moon, CLOSED sign ----------
rr(36, 118, 252, 392, 18, (16, 32, 64), (92, 58, 34), 12)
circ(196, 172, 30, (250, 240, 200))
circ(183, 163, 26, (16, 32, 64))                 # crescent moon
for _ in range(80):                              # snowfall outside
    circ(rng.uniform(50, 238), rng.uniform(132, 378),
         rng.uniform(1.6, 3.6), (255, 255, 255, 225))
poly([(40, 392), (92, 328), (142, 392)], (30, 70, 60))
poly([(120, 392), (182, 316), (248, 392)], (24, 58, 50))
ell(144, 392, 102, 14, (240, 248, 255))          # snow sill
line([(144, 118), (144, 392)], (92, 58, 34), 8)
line([(36, 255), (252, 255)], (92, 58, 34), 8)
line([(96, 262), (112, 292)], (210, 190, 160), 3)   # hanging sign strings
line([(192, 262), (176, 292)], (210, 190, 160), 3)
rr(82, 290, 206, 344, 8, (250, 243, 222), (140, 40, 40), 4)
text(144, 309, "CLOSED", 21, (160, 32, 32))
text(144, 332, "(SHHH...)", 12, (90, 70, 55))

# ---------- wooden shop sign ----------
rr(262, 34, 762, 118, 16, (104, 64, 36), (64, 38, 20), 6)
rr(274, 44, 750, 108, 12, None, (255, 214, 140, 150), 3)
text(512, 60, "THE MIDNIGHT MEOW", 29, (255, 226, 160), (40, 22, 10))
text(512, 91, "B A K E R Y", 19, (255, 196, 120), (40, 22, 10))
for x in (292, 732):
    circ(x, 76, 7, (60, 36, 18))

# ---------- clock: midnight ----------
circ(884, 96, 52, (250, 244, 224), (92, 58, 34), 8)
for a in range(0, 360, 30):
    x1 = 884 + 40 * math.sin(math.radians(a))
    y1 = 96 - 40 * math.cos(math.radians(a))
    x2 = 884 + 46 * math.sin(math.radians(a))
    y2 = 96 - 46 * math.cos(math.radians(a))
    line([(x1, y1), (x2, y2)], (70, 50, 35), 3)
line([(884, 96), (884, 58)], (40, 30, 25), 6)    # both hands on 12
line([(884, 96), (891, 65)], (40, 30, 25), 4)
circ(884, 96, 6, (180, 40, 40))

# ---------- string lights ----------
bulb_cols = [(255, 90, 80), (255, 200, 70), (90, 220, 140),
             (110, 180, 255), (255, 140, 210)]
for swag, (x0, x1, sag) in enumerate([(0, 360, 56), (330, 700, 64),
                                      (670, W, 56)]):
    pts = [(x0 + (x1 - x0) * i / 40,
            128 + sag * 4 * (i / 40) * (1 - i / 40)) for i in range(41)]
    line(pts, (30, 46, 36), 4)
    for i in range(1, 10):
        t = i / 10
        x = x0 + (x1 - x0) * t
        y = 128 + sag * 4 * t * (1 - t)
        c = bulb_cols[(i + swag * 2) % len(bulb_cols)]
        circ(x, y + 13, 16, c + (64,))
        circ(x, y + 12, 8, c)
        circ(x - 3, y + 9, 3, (255, 255, 255, 230))

# ---------- brick oven (left) with fire + loaves ----------
rr(30, 430, 268, 742, 22, (128, 66, 48), (84, 40, 28), 5)
for yy in range(462, 730, 44):
    line([(38, yy), (260, yy)], (0, 0, 0, 55), 3)
    for xx in range(70 + (yy // 44 % 2) * 34, 260, 68):
        line([(xx, yy), (xx, yy + 44)], (0, 0, 0, 45), 3)
rr(96, 392, 202, 452, 10, (110, 56, 40), (84, 40, 28), 4)
ell(149, 566, 83, 74, (38, 18, 12))              # arched mouth
rr(66, 566, 232, 692, 6, (38, 18, 12))
glow(172, 624, 92, (255, 130, 40), 170)
for fx, fh, fc in [(138, 72, (255, 120, 30)), (172, 104, (255, 160, 40)),
                   (204, 76, (255, 120, 30)), (172, 64, (255, 220, 110))]:
    poly([(fx - 20, 684), (fx, 684 - fh), (fx + 20, 684)], fc)
for lx in (130, 172, 208):                       # logs
    rr(lx - 26, 668, lx + 26, 690, 10, (74, 44, 24))
    circ(lx + 20, 679, 9, (196, 150, 100))
rr(44, 700, 254, 716, 6, (92, 58, 34))           # oven shelf
for lx in (84, 148, 212):                        # fresh loaves
    ell(lx, 685, 30, 17, (222, 158, 82), (160, 102, 44), 3)
    for s in (-14, 0, 14):
        line([(lx + s - 6, 682), (lx + s + 6, 676)], (250, 226, 180), 4)

# ---------- shelves (right): candy jars, cookie jars ----------
for sy in (300, 448):
    rr(776, sy, 1000, sy + 16, 5, (104, 64, 36))
    line([(800, sy + 16), (800, sy + 40)], (70, 42, 22), 7)
    line([(976, sy + 16), (976, sy + 40)], (70, 42, 22), 7)
jar_cols = [(220, 70, 70), (240, 180, 70), (120, 200, 130),
            (250, 240, 220), (200, 130, 220)]
for i, jx in enumerate((812, 866, 920, 968)):
    rr(jx - 21, 238, jx + 21, 300, 9, (226, 238, 244), (180, 200, 205), 3)
    for k in range(9):
        circ(jx + rng.uniform(-13, 13), rng.uniform(258, 290), 6,
             jar_cols[(i + k) % 5])
    rr(jx - 23, 226, jx + 23, 242, 6, (170, 44, 44))
for jx in (820, 884, 948):
    rr(jx - 27, 382, jx + 27, 448, 10, (226, 238, 244), (180, 200, 205), 3)
    for k in range(6):
        cx = jx + rng.uniform(-14, 14)
        cy = rng.uniform(400, 434)
        circ(cx, cy, 10, (196, 132, 70))
        circ(cx + rng.uniform(-4, 4), cy + rng.uniform(-4, 4), 2.5,
             (90, 52, 26))
    rr(jx - 29, 368, jx + 29, 386, 7, (52, 110, 70))

# flour sack + rolling pin on a side table
rr(782, 636, 1002, 656, 6, (104, 64, 36))
line([(806, 656), (796, 742)], (80, 50, 28), 10)
line([(978, 656), (988, 742)], (80, 50, 28), 10)
poly([(806, 636), (818, 548), (884, 548), (896, 636)],
     (238, 226, 196), (190, 168, 128), 3)
rr(818, 548, 884, 574, 8, (222, 206, 168))
text(851, 607, "FLOUR", 23, (140, 96, 52))
rr(902, 592, 986, 620, 14, (226, 188, 132), (170, 128, 76), 3)
rr(884, 600, 906, 612, 6, (150, 100, 58))
rr(982, 600, 1002, 612, 6, (150, 100, 58))
ell(851, 633, 55, 11, (255, 255, 255, 190))      # spilt flour

# ---------- little Christmas tree (far right) + wreath ----------
for ty, tw in [(470, 64), (540, 88), (620, 112)]:
    poly([(958 - tw, ty + 110), (958, ty), (958 + tw, ty + 110)],
         (34, 96, 58), (22, 70, 42), 3)
for _ in range(26):
    tx = 958 + rng.uniform(-72, 72)
    ty = rng.uniform(505, 715)
    if abs(tx - 958) < (ty - 455) * 0.42:
        circ(tx, ty, 7, bulb_cols[rng.randrange(5)])
        circ(tx - 2, ty - 2, 2.5, (255, 255, 255, 220))
poly([(958, 428), (966, 448), (988, 448), (970, 460), (977, 482),
      (958, 468), (939, 482), (946, 460), (928, 448), (950, 448)],
     (255, 210, 70))
circ(304, 432, 44, (36, 100, 58))                # wreath beside the cat
circ(304, 432, 26, (52, 82, 78))
for a in range(0, 360, 30):
    circ(304 + 36 * math.cos(math.radians(a)),
         432 + 36 * math.sin(math.radians(a)), 7, (214, 48, 48))
poly([(304, 476), (281, 463), (283, 488)], (190, 36, 44))
poly([(304, 476), (327, 463), (325, 488)], (190, 36, 44))
circ(304, 476, 8, (160, 28, 36))


# ---------- helpers for bakes ----------
def gingerbread(x, y, s=1.0):
    body = (176, 106, 54)
    icing = (255, 250, 240)
    circ(x, y - 26 * s, 15 * s, body)
    rr(x - 13 * s, y - 14 * s, x + 13 * s, y + 26 * s, 11 * s, body)
    line([(x - 12 * s, y - 4 * s), (x - 30 * s, y + 8 * s)], body, 13 * s)
    line([(x + 12 * s, y - 4 * s), (x + 30 * s, y + 8 * s)], body, 13 * s)
    line([(x - 7 * s, y + 22 * s), (x - 16 * s, y + 44 * s)], body, 13 * s)
    line([(x + 7 * s, y + 22 * s), (x + 16 * s, y + 44 * s)], body, 13 * s)
    circ(x - 5 * s, y - 29 * s, 2.4 * s, icing)
    circ(x + 5 * s, y - 29 * s, 2.4 * s, icing)
    arc(x, y - 25 * s, 6 * s, 5 * s, 20, 160, icing, max(2, 2.5 * s))
    for i, c in enumerate([(214, 48, 48), (70, 170, 90), (250, 200, 70)]):
        circ(x, y + i * 11 * s, 3.4 * s, c)


def cupcake(x, y, s=1.0, frost=(250, 170, 200)):
    poly([(x - 24 * s, y), (x + 24 * s, y),
          (x + 17 * s, y + 34 * s), (x - 17 * s, y + 34 * s)],
         (214, 150, 84), (170, 108, 52), 2)
    for dx in (-13, 0, 13):
        line([(x + dx * s, y + 4 * s), (x + dx * 0.75 * s, y + 30 * s)],
             (170, 108, 52), max(2, 3 * s))
    ell(x, y - 8 * s, 27 * s, 14 * s, frost)
    ell(x, y - 23 * s, 18 * s, 13 * s, frost)
    circ(x, y - 40 * s, 8 * s, (206, 36, 48))
    circ(x - 3 * s, y - 43 * s, 2.6 * s, (255, 255, 255, 220))
    for _ in range(7):
        circ(x + rng.uniform(-20, 20) * s, y + rng.uniform(-26, -4) * s,
             2.2 * s, bulb_cols[rng.randrange(5)])


def croissant(x, y, s=1.0):
    for dx, r in [(-30, 13), (-16, 19), (0, 23), (16, 19), (30, 13)]:
        ell(x + dx * s, y, r * s, r * 0.72 * s,
            (226, 162, 82), (176, 116, 50), 2)
    for dx in (-16, 0, 16):
        arc(x + dx * s, y, 12 * s, 15 * s, 300, 420,
            (250, 220, 170), max(2, 3 * s))


def pawprint(x, y, s=1.0, col=(255, 255, 255, 190), ang=0):
    ca, sa = math.cos(ang), math.sin(ang)

    def rot(dx, dy):
        return (x + (dx * ca - dy * sa) * s, y + (dx * sa + dy * ca) * s)

    pts = [rot(13 * math.cos(a), 10 * math.sin(a))
           for a in [i * math.pi / 8 for i in range(16)]]
    poly(pts, col)
    for dx, dy in [(-15, -11), (-5, -16), (5, -16), (15, -11)]:
        px, py = rot(dx, dy)
        circ(px, py, 5 * s, col)


# ---------- THE CAT (centre, behind the counter) ----------
# Orange tabby in a Santa hat and flour-dusted apron, caught mid-shush:
# one paw to its lips, the other balancing a tray of fresh gingerbread,
# eyes glancing sideways toward the window in case a human walks in.
ORANGE, ORANGE_D, CREAM = (242, 150, 62), (198, 104, 36), (255, 236, 204)
tail = [(648, 720), (716, 680), (742, 596), (724, 512), (676, 472)]
line(tail, ORANGE, 46)                           # striped tail curling up
for tx, ty in [(726, 640), (736, 568), (712, 506)]:
    line([(tx - 16, ty - 12), (tx + 14, ty + 16)], ORANGE_D, 13)
circ(668, 466, 25, CREAM)
ell(512, 645, 160, 145, ORANGE)                  # body
poly([(408, 540), (616, 540), (652, 770), (372, 770)],
     (252, 248, 238), (214, 196, 168), 3)        # apron
poly([(408, 540), (616, 540), (624, 596), (400, 596)], (206, 44, 52))
line([(452, 540), (470, 478)], (206, 44, 52), 14)   # apron straps
line([(572, 540), (554, 478)], (206, 44, 52), 14)
rr(462, 664, 562, 742, 12, (246, 238, 222), (206, 44, 52), 4)
gingerbread(512, 694, 0.62)                      # pocket gingerbread
pawprint(438, 640, 0.8, (240, 228, 205, 230), 0.4)
pawprint(592, 626, 0.7, (240, 228, 205, 230), -0.5)
# left arm stretched out, balancing a tray of fresh bakes
line([(392, 592), (300, 612)], ORANGE, 52)
ell(305, 609, 67, 13, (196, 204, 212), (140, 150, 160), 3)
ell(305, 597, 53, 9, (226, 232, 238))
gingerbread(282, 548, 0.85)
gingerbread(330, 552, 0.8)
cupcake(306, 574, 0.62, (170, 220, 190))
ell(296, 623, 24, 11, CREAM)                     # paw under the tray
for dx in (-12, 0, 12):
    line([(296 + dx, 618), (296 + dx, 630)], ORANGE_D, 3)
# ears
poly([(386, 330), (366, 196), (486, 262)], ORANGE, ORANGE_D, 4)
poly([(638, 330), (658, 196), (538, 262)], ORANGE, ORANGE_D, 4)
poly([(394, 306), (386, 232), (452, 268)], (250, 170, 170))
poly([(630, 306), (638, 232), (572, 268)], (250, 170, 170))
# head
ell(512, 393, 172, 155, ORANGE)
ell(512, 476, 92, 72, CREAM)                     # muzzle
for dx in (-52, 0, 52):                          # forehead stripes
    line([(512 + dx, 252), (512 + dx * 0.8, 300)], ORANGE_D, 11)
for sx, sy in [(366, 400), (372, 442), (658, 400), (652, 442)]:
    line([(sx, sy), (sx + (34 if sx < 512 else -34), sy + 8)], ORANGE_D, 9)
# Santa hat, flopped to one side
poly([(398, 286), (470, 150), (596, 128), (700, 216), (726, 300),
      (648, 268), (560, 214), (452, 238)], (206, 44, 52), (160, 30, 40), 4)
rr(382, 252, 646, 308, 26, (255, 250, 242), (224, 210, 190), 3)
circ(724, 306, 34, (255, 250, 242), (224, 210, 190), 3)   # pom-pom
circ(714, 294, 10, (255, 255, 255))
# eyes glancing sideways toward the window (caught in the act!)
for ex in (448, 576):
    ell(ex, 390, 34, 34, (255, 255, 255))
    circ(ex - 13, 390, 21, (64, 150, 84))        # iris, looking left
    ell(ex - 13, 390, 6, 22, (24, 24, 24))       # slit pupil
    circ(ex - 20, 378, 6, (255, 255, 255))
    arc(ex, 390, 34, 34, 180, 360, ORANGE_D, 6)  # upper eyelid
line([(410, 338), (482, 326)], ORANGE_D, 9)      # raised brows
line([(542, 326), (614, 338)], ORANGE_D, 9)
# nose, little "o" mouth, whiskers, flour on the nose
poly([(494, 446), (530, 446), (512, 466)], (232, 110, 130))
ell(512, 488, 14, 14, (146, 62, 52))
ell(512, 489, 7, 7, (90, 34, 30))
for wy, tilt in [(448, -14), (466, 0), (484, 14)]:
    line([(430, wy), (322, wy + tilt)], (255, 255, 255, 210), 4)
    line([(594, wy), (702, wy + tilt)], (255, 255, 255, 210), 4)
circ(512, 440, 9, (255, 255, 255, 200))          # flour dab
circ(398, 470, 13, (255, 255, 255, 130))
# right paw raised to the lips: "shhh!"
line([(632, 600), (612, 516)], ORANGE, 50)
ell(607, 474, 33, 50, CREAM, ORANGE_D, 3)
line([(588, 430), (588, 488)], ORANGE_D, 5)      # one toe up = shh
for dx in (14, 30):
    line([(588 + dx, 450), (588 + dx, 492)], (226, 196, 160), 4)
ell(607, 505, 15, 13, (250, 170, 180))           # paw pad


# ---------- counter ----------
rr(28, 706, 996, 748, 10, (150, 96, 54), (104, 64, 34), 4)
rr(28, 706, 996, 722, 8, (196, 138, 84))
rr(48, 748, 976, 948, 8, (44, 92, 84), (30, 64, 58), 4)
for px in (76, 380, 668):                        # front panels
    rr(px, 772, px + 280, 924, 12, None, (255, 220, 160, 120), 4)
for gx0 in (60, 372, 664):                       # garland swags
    pts = [(gx0 + 300 * i / 30,
            762 + 34 * 4 * (i / 30) * (1 - i / 30)) for i in range(31)]
    line(pts, (36, 104, 60), 13)
    for i in range(1, 8):
        t = i / 8
        circ(gx0 + 300 * t, 762 + 34 * 4 * t * (1 - t), 7, bulb_cols[i % 5])
# glass display cases full of bakes (left + right panels)
for dx0 in (92, 684):
    rr(dx0, 792, dx0 + 248, 916, 10, (214, 238, 244, 110),
       (240, 250, 252), 4)
    line([(dx0 + 8, 854), (dx0 + 240, 854)], (240, 250, 252, 170), 4)
    croissant(dx0 + 58, 832, 0.95)
    cupcake(dx0 + 128, 816, 0.8, (250, 170, 200))
    gingerbread(dx0 + 196, 812, 0.78)
    cupcake(dx0 + 56, 884, 0.8, (170, 220, 190))
    croissant(dx0 + 132, 894, 0.95)
    cupcake(dx0 + 200, 884, 0.8, (250, 214, 140))
    line([(dx0 + 26, 906), (dx0 + 96, 800)], (255, 255, 255, 90), 12)
# chalk menu in the middle panel
rr(386, 792, 638, 916, 10, (38, 52, 50), (150, 104, 62), 6)
text(512, 818, "~ TONIGHT ONLY ~", 20, (255, 226, 160))
text(512, 848, "GINGERBREAD - PIES", 15, (240, 246, 240))
text(512, 876, "MILK - CATNIP COCOA", 14, (240, 246, 240))
text(512, 903, "NO HUMANS ALLOWED", 15, (250, 190, 190))
# on the counter top: gingerbread house
hx, hy = 86, 706
rr(hx - 44, hy - 62, hx + 44, hy, 6, (176, 106, 54), (140, 78, 36), 3)
poly([(hx - 54, hy - 58), (hx, hy - 104), (hx + 54, hy - 58)],
     (150, 84, 40), (120, 62, 28), 3)
line([(hx - 54, hy - 58), (hx, hy - 104), (hx + 54, hy - 58)],
     (255, 250, 242), 10)                        # icing roofline
rr(hx - 15, hy - 46, hx + 15, hy, 8, (120, 62, 28))
circ(hx + 8, hy - 23, 4, (255, 214, 100))
for wx in (hx - 32, hx + 32):
    rr(wx - 11, hy - 56, wx + 11, hy - 34, 5,
       (255, 224, 140), (255, 250, 242), 4)
for i in range(9):
    circ(hx - 52 + i * 13, hy - 72 - (24 - abs(i - 4) * 6), 5,
         bulb_cols[i % 5])
# tiered stand of cupcakes (right)
line([(862, 706), (862, 596)], (196, 204, 212), 8)
ell(862, 702, 56, 10, (196, 204, 212))
ell(862, 645, 86, 11, (226, 232, 238), (160, 170, 180), 3)
ell(862, 584, 62, 10, (226, 232, 238), (160, 170, 180), 3)
cupcake(818, 606, 0.85, (250, 170, 200))
cupcake(872, 606, 0.85, (170, 220, 190))
cupcake(922, 606, 0.85, (250, 214, 140))
cupcake(862, 546, 0.9, (255, 240, 245))
# mixing bowl + eggs (left of the cat): half-ellipse bowl body
poly([(310 + 58 * math.cos(math.radians(a)),
       656 + 52 * math.sin(math.radians(a))) for a in range(0, 181, 10)],
     (206, 44, 52))
ell(310, 656, 58, 17, (252, 244, 224))
circ(292, 654, 13, (255, 250, 240))
circ(330, 650, 13, (255, 250, 240))
line([(338, 652), (384, 596)], (170, 128, 76), 9)   # spoon
ell(390, 592, 12, 14, (196, 150, 92))
# flour pawprints marching across the counter top
for i, px in enumerate(range(420, 780, 62)):
    pawprint(px, 728 + (i % 2) * 8 - 4, 0.62,
             (255, 255, 255, 200), 0.5 if i % 2 else -0.4)
for _ in range(50):                              # flour dust
    circ(rng.uniform(50, 974), rng.uniform(712, 742),
         rng.uniform(1.5, 3.5), (255, 255, 255, 150))

# ---------- floor strip: rug, pawprint trail, secret mouse customers ----------
rr(48, 948, 976, 1024, 0, (74, 48, 32))
ell(512, 990, 250, 40, (150, 44, 52))
ell(512, 991, 220, 33, (178, 64, 70))
ell(512, 995, 172, 29, (206, 150, 84))
for i, px in enumerate(range(120, 460, 56)):
    pawprint(px, 982 + (i % 2) * 22, 0.7, (255, 244, 224, 170), 1.2)


def mouse(x, y, s=1.0, flip=1):
    ell(x, y, 34 * s, 26 * s, (168, 168, 178))
    circ(x + 30 * flip * s, y - 12 * s, 19 * s, (178, 178, 188))
    circ(x + 18 * flip * s, y - 32 * s, 12 * s, (168, 168, 178))
    circ(x + 18 * flip * s, y - 32 * s, 7 * s, (250, 190, 200))
    circ(x + 38 * flip * s, y - 16 * s, 3.5 * s, (30, 30, 34))
    circ(x + 49 * flip * s, y - 8 * s, 4.5 * s, (240, 130, 150))
    line([(x - 32 * flip * s, y + 14 * s), (x - 66 * flip * s, y + 24 * s),
          (x - 92 * flip * s, y + 8 * s)], (240, 190, 198), max(2, 5 * s))
    poly([(x + 2 * flip * s, y - 34 * s), (x + 34 * flip * s, y - 40 * s),
          (x + 10 * flip * s, y - 66 * s)], (206, 44, 52))   # tiny Santa hat
    circ(x + 10 * flip * s, y - 66 * s, 7 * s, (255, 250, 242))
    line([(x + 2 * flip * s, y - 34 * s), (x + 34 * flip * s, y - 40 * s)],
         (255, 250, 242), max(3, 7 * s))


mouse(150, 982, 1.0, 1)                          # queueing mice
mouse(252, 996, 0.8, 1)
circ(196, 962, 11, (255, 210, 80), (210, 160, 40), 3)   # a shiny coin
circ(196, 962, 4, (210, 160, 40))
mouse(880, 986, 0.95, -1)                        # mouse with a gingerbread
gingerbread(822, 972, 0.55)
for _ in range(26):                              # warm sparkles
    sx, sy = rng.uniform(40, 984), rng.uniform(140, 690)
    r = rng.uniform(3, 7)
    line([(sx - r, sy), (sx + r, sy)], (255, 232, 170, 170), 2)
    line([(sx, sy - r), (sx, sy + r)], (255, 232, 170, 170), 2)

# soft vignette: translucent dark corners, strongest at the very edge
for i in range(10, 0, -1):
    rr(-40 * i, -40 * i, W + 40 * i, H + 40 * i, 260 + 40 * i,
       None, (10, 14, 24, 13), 42)


# ---------- downsample 2x and encode PNG (zlib + struct only) ----------
def downsample():
    rows = []
    for y in range(H):
        r0 = buf[2 * y]
        r1 = buf[2 * y + 1]
        out = bytearray(W * 3)
        for x in range(W):
            i = x * 6
            j = x * 3
            out[j] = (r0[i] + r0[i + 3] + r1[i] + r1[i + 3] + 2) >> 2
            out[j + 1] = (r0[i + 1] + r0[i + 4] + r1[i + 1] + r1[i + 4]
                          + 2) >> 2
            out[j + 2] = (r0[i + 2] + r0[i + 5] + r1[i + 2] + r1[i + 5]
                          + 2) >> 2
        rows.append(bytes(out))
    return rows


def chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF))


def write_png(path, rows):
    raw = b"".join(b"\x00" + row for row in rows)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


os.makedirs("/output", exist_ok=True)
size = write_png("/output/entry.png", downsample())
print("wrote /output/entry.png", (W, H), size, "bytes")
