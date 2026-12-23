#!/usr/bin/env python3
"""The Midnight Meow Bakery - a cat secretly running a Christmas bakery.
Drawn entirely programmatically with PIL. Writes /output/entry.png (1024x1024).
Revision note: comment-only pass, artwork unchanged.
"""
import math, os, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W = H = 1024
rng = random.Random(1225)
img = Image.new("RGB", (W, H), (26, 42, 52))
d = ImageDraw.Draw(img, "RGBA")

def font(size, bold=True):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    for p in (f"/usr/share/fonts/truetype/dejavu/{name}", name):
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            pass
    return ImageFont.load_default()

def rr(box, rad, fill, outline=None, width=1):
    d.rounded_rectangle(box, rad, fill=fill, outline=outline, width=width)

def ell(box, fill, outline=None, width=1):
    d.ellipse(box, fill=fill, outline=outline, width=width)

def circ(x, y, r, fill, outline=None, width=1):
    ell([x - r, y - r, x + r, y + r], fill, outline, width)

def line(pts, fill, width=4):
    d.line(pts, fill=fill, width=width, joint="curve")

def poly(pts, fill, outline=None, width=1):
    d.polygon(pts, fill=fill, outline=outline, width=width)

def text(x, y, s, size, fill, anchor="mm", bold=True):
    d.text((x, y), s, font=font(size, bold), fill=fill, anchor=anchor,
           stroke_width=max(1, size // 22), stroke_fill=(0, 0, 0, 90))

def glow(x, y, r, color, alpha=90):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.ellipse([x - r, y - r, x + r, y + r], fill=color + (alpha,))
    img.paste(Image.alpha_composite(img.convert("RGBA"),
              layer.filter(ImageFilter.GaussianBlur(r // 2))).convert("RGB"), (0, 0))

# ---------- background: cosy night bakery wall + floor ----------
for y in range(H):
    t = y / H
    col = (int(30 + 55 * t), int(58 + 30 * t), int(66 - 6 * t)) if y < 760 \
        else (int(96 - 30 * (y - 760) / 264), int(62 - 18 * (y - 760) / 264), 38)
    d.line([(0, y), (W, y)], fill=col)
# wall planks / bricks hint
for x in range(0, W, 128):
    line([(x, 0), (x, 760)], (255, 255, 255, 14), 2)
for y in range(90, 760, 90):
    line([(0, y), (W, y)], (0, 0, 0, 26), 2)
# floor boards
for x in range(-200, W + 200, 110):
    line([(x, 760), (x - 70, H)], (0, 0, 0, 60), 3)
glow(512, 430, 430, (255, 176, 84), 70)          # warm hearth light
d = ImageDraw.Draw(img, "RGBA")

# ---------- window (left top): snowy night, moon, CLOSED sign ----------
rr([36, 118, 252, 392], 18, (18, 34, 66), (92, 58, 34), 12)
circ(196, 172, 30, (250, 240, 200)); circ(184, 164, 26, (18, 34, 66))
for _ in range(70):
    x, y = rng.uniform(48, 240), rng.uniform(130, 380)
    circ(x, y, rng.uniform(1.5, 3.5), (255, 255, 255, 220))
poly([(40, 392), (90, 330), (140, 392)], (30, 70, 60))
poly([(120, 392), (180, 318), (248, 392)], (24, 58, 50))
ell([30, 372, 258, 410], (240, 248, 255))        # snow sill
line([(144, 118), (144, 392)], (92, 58, 34), 8)
line([(36, 255), (252, 255)], (92, 58, 34), 8)
# hanging CLOSED sign in the window -> the secret
line([(96, 262), (112, 292)], (210, 190, 160), 3)
line([(192, 262), (176, 292)], (210, 190, 160), 3)
rr([82, 290, 206, 344], 8, (250, 243, 222), (140, 40, 40), 4)
text(144, 310, "CLOSED", 27, (160, 32, 32))
text(144, 334, "(shhh...)", 17, (90, 70, 55))

# ---------- wooden shop sign ----------
rr([262, 34, 762, 118], 16, (104, 64, 36), (64, 38, 20), 6)
rr([274, 44, 750, 108], 12, None, (255, 214, 140, 160), 3)
text(512, 66, "THE MIDNIGHT MEOW", 40, (255, 226, 160))
text(512, 98, "B A K E R Y", 26, (255, 196, 120))
for x in (292, 732):
    circ(x, 76, 7, (60, 36, 18))

# ---------- clock: midnight ----------
circ(884, 96, 52, (250, 244, 224), (92, 58, 34), 8)
for a in range(0, 360, 30):
    x1 = 884 + 40 * math.sin(math.radians(a)); y1 = 96 - 40 * math.cos(math.radians(a))
    x2 = 884 + 46 * math.sin(math.radians(a)); y2 = 96 - 46 * math.cos(math.radians(a))
    line([(x1, y1), (x2, y2)], (70, 50, 35), 3)
line([(884, 96), (884, 58)], (40, 30, 25), 6)    # both hands on 12
line([(884, 96), (890, 66)], (40, 30, 25), 4)
circ(884, 96, 6, (180, 40, 40))

# ---------- string lights ----------
bulb_cols = [(255, 90, 80), (255, 200, 70), (90, 220, 140), (110, 180, 255), (255, 140, 210)]
for swag, (x0, x1, sag) in enumerate([(0, 360, 56), (330, 700, 64), (670, W, 56)]):
    pts = []
    for i in range(41):
        t = i / 40
        pts.append((x0 + (x1 - x0) * t, 128 + sag * 4 * t * (1 - t)))
    line(pts, (30, 46, 36), 4)
    for i in range(1, 10):
        t = i / 10
        x = x0 + (x1 - x0) * t; y = 128 + sag * 4 * t * (1 - t)
        c = bulb_cols[(i + swag * 2) % len(bulb_cols)]
        circ(x, y + 13, 15, c + (70,))
        circ(x, y + 12, 8, c)
        circ(x - 3, y + 9, 3, (255, 255, 255, 230))

# ---------- brick oven (left) with fire + loaves ----------
rr([30, 430, 268, 742], 22, (128, 66, 48), (84, 40, 28), 5)
for yy in range(462, 730, 44):
    line([(36, yy), (262, yy)], (0, 0, 0, 55), 3)
    for xx in range(70 + (yy // 44 % 2) * 34, 260, 68):
        line([(xx, yy), (xx, yy + 44)], (0, 0, 0, 45), 3)
rr([96, 392, 202, 452], 10, (110, 56, 40), (84, 40, 28), 4)   # chimney breast
# arched mouth
d.pieslice([66, 492, 232, 640], 180, 360, fill=(38, 18, 12))
rr([66, 566, 232, 692], 6, (38, 18, 12))
glow(149, 630, 95, (255, 130, 40), 120); d = ImageDraw.Draw(img, "RGBA")
for fx, fh, fc in [(105, 66, (255, 120, 30)), (140, 92, (255, 160, 40)),
                   (175, 70, (255, 120, 30)), (140, 58, (255, 220, 110))]:
    poly([(fx - 20, 682), (fx, 682 - fh), (fx + 20, 682)], fc)
for lx in (92, 140, 188):                        # logs
    rr([lx - 26, 668, lx + 26, 690], 10, (74, 44, 24))
    circ(lx + 20, 679, 9, (196, 150, 100))
# loaves on the oven shelf
rr([44, 700, 254, 716], 6, (92, 58, 34))
for lx in (84, 148, 212):
    ell([lx - 30, 668, lx + 30, 702], (222, 158, 82), (160, 102, 44), 3)
    for s in (-14, 0, 14):
        line([(lx + s - 6, 682), (lx + s + 6, 676)], (250, 226, 180), 4)

# ---------- shelves (right): jars, flour sack, rolling pin ----------
for sy in (300, 448):
    rr([776, sy, 1000, sy + 16], 5, (104, 64, 36))
    line([(800, sy + 16), (800, sy + 40)], (70, 42, 22), 7)
    line([(976, sy + 16), (976, sy + 40)], (70, 42, 22), 7)
jar_cols = [(220, 70, 70), (240, 180, 70), (120, 200, 130), (250, 240, 220), (200, 130, 220)]
for i, jx in enumerate((812, 866, 920, 968)):
    rr([jx - 21, 238, jx + 21, 300], 9, (235, 245, 250, 150), (180, 200, 205), 3)
    for _ in range(9):
        circ(jx + rng.uniform(-13, 13), rng.uniform(258, 292), 6, jar_cols[(i + _) % 5])
    rr([jx - 23, 226, jx + 23, 242], 6, (170, 44, 44))
for i, jx in enumerate((820, 884, 948)):          # cookie jars, lower shelf
    rr([jx - 27, 382, jx + 27, 448], 10, (235, 245, 250, 140), (180, 200, 205), 3)
    for _ in range(6):
        circ(jx + rng.uniform(-14, 14), rng.uniform(398, 436), 10, (196, 132, 70))
        circ(jx + rng.uniform(-14, 14), rng.uniform(398, 436), 2.5, (90, 52, 26))
    rr([jx - 29, 368, jx + 29, 386], 7, (52, 110, 70))
# flour sack + rolling pin on a side table
rr([782, 636, 1002, 656], 6, (104, 64, 36))
line([(806, 656), (796, 742)], (80, 50, 28), 10)
line([(978, 656), (988, 742)], (80, 50, 28), 10)
poly([(806, 636), (818, 548), (884, 548), (896, 636)], (238, 226, 196), (190, 168, 128), 3)
rr([818, 548, 884, 574], 8, (222, 206, 168))
text(851, 606, "FLOUR", 24, (140, 96, 52))
rr([902, 592, 986, 620], 14, (226, 188, 132), (170, 128, 76), 3)   # rolling pin
rr([884, 600, 906, 612], 6, (150, 100, 58)); rr([982, 600, 1002, 612], 6, (150, 100, 58))
ell([796, 622, 906, 644], (255, 255, 255, 200))                     # spilt flour

# ---------- little Christmas tree (far right, behind counter) ----------
for i, (ty, tw) in enumerate([(470, 64), (540, 88), (620, 112)]):
    poly([(958 - tw, ty + 110), (958, ty), (958 + tw, ty + 110)], (34, 96, 58))
    poly([(958 - tw, ty + 110), (958, ty), (958 + tw, ty + 110)], None, (22, 70, 42), 3)
for _ in range(26):
    tx = 958 + rng.uniform(-78, 78); ty = rng.uniform(500, 720)
    circ(tx, ty, 7, bulb_cols[rng.randrange(5)])
    circ(tx - 2, ty - 2, 2.5, (255, 255, 255, 220))
poly([(958, 428), (966, 448), (988, 448), (970, 460), (977, 482),
      (958, 468), (939, 482), (946, 460), (928, 448), (950, 448)], (255, 210, 70))
# wreath on wall between sign and shelves
circ(712, 250, 46, (36, 100, 58)); circ(712, 250, 27, (44, 74, 74))
for a in range(0, 360, 30):
    circ(712 + 38 * math.cos(math.radians(a)), 250 + 38 * math.sin(math.radians(a)), 7, (214, 48, 48))
poly([(712, 296), (688, 282), (690, 308)], (190, 36, 44))
poly([(712, 296), (736, 282), (734, 308)], (190, 36, 44))
circ(712, 296, 8, (160, 28, 36))

# ---------- helpers for bakes ----------
def gingerbread(x, y, s=1.0, icing=(255, 250, 240)):
    body = (176, 106, 54)
    circ(x, y - 26 * s, 15 * s, body)
    rr([x - 13 * s, y - 14 * s, x + 13 * s, y + 26 * s], int(11 * s), body)
    line([(x - 12 * s, y - 4 * s), (x - 30 * s, y + 8 * s)], body, int(13 * s))
    line([(x + 12 * s, y - 4 * s), (x + 30 * s, y + 8 * s)], body, int(13 * s))
    line([(x - 7 * s, y + 22 * s), (x - 16 * s, y + 44 * s)], body, int(13 * s))
    line([(x + 7 * s, y + 22 * s), (x + 16 * s, y + 44 * s)], body, int(13 * s))
    circ(x - 5 * s, y - 29 * s, 2.4 * s, icing); circ(x + 5 * s, y - 29 * s, 2.4 * s, icing)
    d.arc([x - 6 * s, y - 30 * s, x + 6 * s, y - 18 * s], 15, 165, fill=icing, width=max(2, int(2.5 * s)))
    for i, c in enumerate([(214, 48, 48), (70, 170, 90), (250, 200, 70)]):
        circ(x, y + (0 + i * 11) * s, 3.4 * s, c)

def cupcake(x, y, s=1.0, frost=(250, 170, 200)):
    poly([(x - 24 * s, y), (x + 24 * s, y), (x + 17 * s, y + 34 * s), (x - 17 * s, y + 34 * s)],
         (214, 150, 84), (170, 108, 52), 2)
    for dx in (-13, 0, 13):
        line([(x + dx * s, y + 4 * s), (x + dx * 0.75 * s, y + 30 * s)], (170, 108, 52), max(2, int(3 * s)))
    ell([x - 27 * s, y - 22 * s, x + 27 * s, y + 6 * s], frost)
    ell([x - 18 * s, y - 36 * s, x + 18 * s, y - 10 * s], frost)
    circ(x, y - 40 * s, 8 * s, (206, 36, 48))
    circ(x - 3 * s, y - 43 * s, 2.6 * s, (255, 255, 255, 220))
    for _ in range(7):
        circ(x + rng.uniform(-20, 20) * s, y + rng.uniform(-26, -4) * s, 2.2 * s,
             bulb_cols[rng.randrange(5)])

def croissant(x, y, s=1.0):
    for dx, r in [(-30, 13), (-16, 19), (0, 23), (16, 19), (30, 13)]:
        ell([x + (dx - r) * s, y - r * 0.72 * s, x + (dx + r) * s, y + r * 0.72 * s],
            (226, 162, 82), (176, 116, 50), 2)
    for dx in (-16, 0, 16):
        d.arc([x + (dx - 12) * s, y - 15 * s, x + (dx + 12) * s, y + 15 * s],
              300, 60, fill=(250, 220, 170), width=max(2, int(3 * s)))

def pawprint(x, y, s=1.0, col=(255, 255, 255, 190), ang=0):
    ca, sa = math.cos(ang), math.sin(ang)
    def rot(dx, dy):
        return (x + (dx * ca - dy * sa) * s, y + (dx * sa + dy * ca) * s)
    pts = [rot(13 * math.cos(a), 10 * math.sin(a)) for a in
           [i * math.pi / 8 for i in range(16)]]
    poly(pts, col)
    for dx, dy in [(-15, -11), (-5, -16), (5, -16), (15, -11)]:
        px, py = rot(dx, dy); circ(px, py, 5 * s, col)

# ---------- THE CAT (centre, behind the counter) ----------
# The baker himself: orange tabby, Santa hat, caught mid-shush.
ORANGE, ORANGE_D, CREAM = (242, 150, 62), (198, 104, 36), (255, 236, 204)
# tail curling up on the right, striped, tip flicking
tail = [(648, 720), (716, 680), (742, 596), (724, 512), (676, 472)]
line(tail, ORANGE, 46)
for tx, ty in [(726, 640), (736, 568), (712, 506)]:
    line([(tx - 16, ty - 12), (tx + 14, ty + 16)], ORANGE_D, 13)
circ(668, 466, 25, CREAM)
# body + apron
ell([352, 500, 672, 790], ORANGE)
poly([(408, 540), (616, 540), (652, 770), (372, 770)], (252, 248, 238), (214, 196, 168), 3)
poly([(408, 540), (616, 540), (624, 596), (400, 596)], (206, 44, 52))   # apron bib trim
line([(452, 540), (470, 478)], (206, 44, 52), 14)                       # straps
line([(572, 540), (554, 478)], (206, 44, 52), 14)
rr([462, 664, 562, 742], 12, (246, 238, 222), (206, 44, 52), 4)        # pocket
gingerbread(512, 694, 0.62)
pawprint(438, 640, 0.8, (240, 228, 205, 230), 0.4)                      # floury pawprints
pawprint(592, 626, 0.7, (240, 228, 205, 230), -0.5)
# left arm stretched out, balancing a tray of fresh gingerbread
line([(392, 592), (300, 612)], ORANGE, 52)
ell([238, 596, 372, 622], (196, 204, 212), (140, 150, 160), 3)         # tray
ell([252, 588, 358, 606], (226, 232, 238))
gingerbread(282, 548, 0.85); gingerbread(330, 552, 0.8)
cupcake(306, 574, 0.62, (170, 220, 190))
ell([272, 612, 320, 634], CREAM)                                        # paw under tray
for dx in (-12, 0, 12):
    line([(296 + dx, 618), (296 + dx, 630)], ORANGE_D, 3)
# ears
poly([(386, 330), (366, 196), (486, 262)], ORANGE, ORANGE_D, 4)
poly([(638, 330), (658, 196), (538, 262)], ORANGE, ORANGE_D, 4)
poly([(394, 306), (386, 232), (452, 268)], (250, 170, 170))
poly([(630, 306), (638, 232), (572, 268)], (250, 170, 170))
# head
ell([340, 238, 684, 548], ORANGE)
ell([420, 404, 604, 548], CREAM)                                        # muzzle
for dx in (-52, 0, 52):                                                 # forehead stripes
    line([(512 + dx, 252), (512 + dx * 0.8, 300)], ORANGE_D, 11)
for sx, sy in [(366, 400), (372, 442), (658, 400), (652, 442)]:          # cheek stripes
    line([(sx, sy), (sx + (34 if sx < 512 else -34), sy + 8)], ORANGE_D, 9)
# Santa hat, flopped to one side
poly([(398, 286), (470, 150), (596, 128), (700, 216), (726, 300),
      (648, 268), (560, 214), (452, 238)], (206, 44, 52), (160, 30, 40), 4)
rr([382, 252, 646, 308], 26, (255, 250, 242), (224, 210, 190), 3)
circ(724, 306, 34, (255, 250, 242), (224, 210, 190), 3)                 # pom-pom
circ(714, 294, 10, (255, 255, 255))
# eyes glancing sideways toward the door (caught in the act!)
for ex in (448, 576):
    ell([ex - 34, 356, ex + 34, 424], (255, 255, 255))
    circ(ex - 13, 390, 21, (64, 150, 84))                               # iris, looking left
    ell([ex - 19, 368, ex - 7, 412], (24, 24, 24))                      # slit pupil
    circ(ex - 20, 378, 6, (255, 255, 255))
    d.arc([ex - 34, 352, ex + 34, 420], 180, 360, fill=ORANGE_D, width=6)
line([(410, 338), (482, 326)], ORANGE_D, 9)                             # raised brows
line([(542, 326), (614, 338)], ORANGE_D, 9)
# nose, little "o" mouth, whiskers, flour on the nose
poly([(494, 446), (530, 446), (512, 466)], (232, 110, 130))
ell([498, 474, 526, 502], (146, 62, 52))
ell([505, 482, 519, 496], (90, 34, 30))
for wy, tilt in [(448, -14), (466, 0), (484, 14)]:
    line([(430, wy), (322, wy + tilt)], (255, 255, 255, 210), 4)
    line([(594, wy), (702, wy + tilt)], (255, 255, 255, 210), 4)
circ(512, 440, 9, (255, 255, 255, 200))                                 # flour dab
circ(398, 470, 13, (255, 255, 255, 130))
# right paw raised to the lips: "shhh!"
line([(632, 600), (612, 516)], ORANGE, 50)
ell([574, 424, 640, 524], CREAM, ORANGE_D, 3)
line([(588, 430), (588, 488)], ORANGE_D, 5)                             # one toe up = shh
for dx in (14, 30):
    line([(588 + dx, 450), (588 + dx, 492)], (226, 196, 160), 4)
ell([592, 492, 622, 518], (250, 170, 180))                              # paw pad

# ---------- counter ----------
rr([28, 706, 996, 748], 10, (150, 96, 54), (104, 64, 34), 4)           # counter top
rr([28, 706, 996, 722], 8, (196, 138, 84))
rr([48, 748, 976, 948], 8, (44, 92, 84), (30, 64, 58), 4)              # front
for px in (76, 380, 668):                                               # panels
    rr([px, 772, px + 280, 924], 12, None, (255, 220, 160, 120), 4)
# garland swagged along the counter front
for gx0 in (60, 372, 664):
    pts = [(gx0 + 300 * i / 30, 762 + 34 * 4 * (i / 30) * (1 - i / 30)) for i in range(31)]
    line(pts, (36, 104, 60), 13)
    for i in range(1, 8):
        t = i / 8
        circ(gx0 + 300 * t, 762 + 34 * 4 * t * (1 - t), 7, bulb_cols[i % 5])
# glass display cases full of bakes (left + right panels)
for dx0 in (92, 684):
    rr([dx0, 792, dx0 + 248, 916], 10, (214, 238, 244, 110), (240, 250, 252), 4)
    line([(dx0 + 8, 854), (dx0 + 240, 854)], (240, 250, 252, 170), 4)
    croissant(dx0 + 58, 832, 0.95); cupcake(dx0 + 128, 816, 0.8, (250, 170, 200))
    gingerbread(dx0 + 196, 812, 0.78)
    cupcake(dx0 + 56, 884, 0.8, (170, 220, 190)); croissant(dx0 + 132, 894, 0.95)
    cupcake(dx0 + 200, 884, 0.8, (250, 214, 140))
    line([(dx0 + 26, 906), (dx0 + 96, 800)], (255, 255, 255, 90), 12)   # glass shine
# chalk menu in the middle panel
rr([386, 792, 638, 916], 10, (38, 52, 50), (150, 104, 62), 6)
text(512, 820, "~ tonight only ~", 24, (255, 226, 160))
text(512, 852, "gingerbread • mince pies", 20, (240, 246, 240))
text(512, 882, "warm milk • catnip cocoa", 20, (240, 246, 240))
text(512, 906, "(no humans allowed)", 18, (250, 190, 190))
# on the counter top: gingerbread house, cake stand, mixing bowl
hx, hy = 70, 706
rr([hx - 44, hy - 62, hx + 44, hy], 6, (176, 106, 54), (140, 78, 36), 3)
poly([(hx - 54, hy - 58), (hx, hy - 104), (hx + 54, hy - 58)], (150, 84, 40), (120, 62, 28), 3)
line([(hx - 54, hy - 58), (hx, hy - 104), (hx + 54, hy - 58)], (255, 250, 242), 10)
rr([hx - 15, hy - 46, hx + 15, hy], 8, (120, 62, 28))
circ(hx + 8, hy - 23, 4, (255, 214, 100))
for wx in (hx - 32, hx + 32):
    rr([wx - 11, hy - 56, wx + 11, hy - 34], 5, (255, 224, 140), (255, 250, 242), 4)
for i in range(9):
    circ(hx - 52 + i * 13, hy - 72 - (24 - abs(i - 4) * 6), 5, bulb_cols[i % 5])
# tiered stand of cupcakes (right)
line([(862, 706), (862, 596)], (196, 204, 212), 8)
ell([806, 692, 918, 712], (196, 204, 212))
ell([776, 634, 948, 656], (226, 232, 238), (160, 170, 180), 3)
ell([800, 574, 924, 594], (226, 232, 238), (160, 170, 180), 3)
cupcake(818, 606, 0.85, (250, 170, 200)); cupcake(872, 606, 0.85, (170, 220, 190))
cupcake(922, 606, 0.85, (250, 214, 140)); cupcake(862, 546, 0.9, (255, 240, 245))
# mixing bowl + eggs (left of cat)
d.pieslice([252, 640, 368, 740], 0, 180, fill=(206, 44, 52))
ell([252, 640, 368, 678], (252, 244, 224))
circ(292, 654, 13, (255, 250, 240)); circ(330, 650, 13, (255, 250, 240))
line([(338, 652), (384, 596)], (170, 128, 76), 9)                       # spoon
ell([378, 578, 402, 606], (196, 150, 92))
# flour pawprints marching across the counter top
for i, px in enumerate(range(420, 780, 62)):
    pawprint(px, 728 + (i % 2) * 8 - 4, 0.62, (255, 255, 255, 200), 0.5 if i % 2 else -0.4)
for _ in range(50):                                                      # flour dust + sprinkles
    circ(rng.uniform(50, 974), rng.uniform(712, 742), rng.uniform(1.5, 3.5),
         (255, 255, 255, 150))

# ---------- floor strip: rug, pawprint trail, secret mouse customers ----------
rr([48, 948, 976, 1024], 0, (74, 48, 32))
ell([262, 950, 762, 1030], (150, 44, 52))
ell([292, 958, 732, 1024], (178, 64, 70))
ell([340, 966, 684, 1024], (206, 150, 84))
for i, px in enumerate(range(120, 460, 56)):
    pawprint(px, 982 + (i % 2) * 22, 0.7, (255, 244, 224, 170), 1.2)

def mouse(x, y, s=1.0, flip=1, hat=True):
    ell([x - 34 * s, y - 26 * s, x + 34 * s, y + 26 * s], (168, 168, 178))
    circ(x + 30 * flip * s, y - 12 * s, 19 * s, (178, 178, 188))
    circ(x + 18 * flip * s, y - 32 * s, 12 * s, (168, 168, 178))
    circ(x + 18 * flip * s, y - 32 * s, 7 * s, (250, 190, 200))
    circ(x + 38 * flip * s, y - 16 * s, 3.5 * s, (30, 30, 34))
    circ(x + 49 * flip * s, y - 8 * s, 4.5 * s, (240, 130, 150))
    line([(x - 32 * flip * s, y + 14 * s), (x - 66 * flip * s, y + 24 * s),
          (x - 92 * flip * s, y + 8 * s)], (240, 190, 198), max(2, int(5 * s)))
    if hat:
        poly([(x + 2 * flip * s, y - 34 * s), (x + 34 * flip * s, y - 40 * s),
              (x + 10 * flip * s, y - 66 * s)], (206, 44, 52))
        circ(x + 10 * flip * s, y - 66 * s, 7 * s, (255, 250, 242))
        line([(x + 2 * flip * s, y - 34 * s), (x + 34 * flip * s, y - 40 * s)],
             (255, 250, 242), max(3, int(7 * s)))

mouse(150, 982, 1.0, 1)                                                  # queueing mice
mouse(252, 996, 0.8, 1)
circ(196, 962, 11, (255, 210, 80), (210, 160, 40), 3)                   # a shiny coin
text(196, 962, "¢", 15, (150, 105, 25))
mouse(880, 986, 0.95, -1)                                                # mouse with a crumb
gingerbread(822, 972, 0.55)
# a few warm sparkles
for _ in range(26):
    sx, sy = rng.uniform(40, 984), rng.uniform(140, 690)
    r = rng.uniform(3, 7)
    line([(sx - r, sy), (sx + r, sy)], (255, 232, 170, 170), 2)
    line([(sx, sy - r), (sx, sy + r)], (255, 232, 170, 170), 2)

# soft vignette
vig = Image.new("L", (W, H), 0)
vd = ImageDraw.Draw(vig)
vd.ellipse([-220, -220, W + 220, H + 220], fill=255)
vig = vig.filter(ImageFilter.GaussianBlur(160))
img = Image.composite(img, Image.new("RGB", (W, H), (16, 20, 30)), vig)

# Save the finished 1024x1024 scene.
os.makedirs("/output", exist_ok=True)
img.save("/output/entry.png", optimize=True)
print("wrote /output/entry.png", img.size)

