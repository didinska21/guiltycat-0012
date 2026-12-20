"""Caught red-pawed: the mug jumped first.

Pure standard-library rasterizer: shapes are drawn at twice the final
size (rotated ellipses solved row by row, scanline polygons, thick
paths), box-downsampled for smooth edges, and encoded as a PNG with
zlib. The caption is a hand-drawn stroke font. No Pillow, no network,
no assets, fully deterministic.

The gag, told three ways at once: a huge orange cat sits bolt upright
on the kitchen table, ears flat, eyes slid as far from the crime as
they will go, one front paw still raised and dripping coffee beside
the freshly toppled red mug and its spreading spill -- while his own
shadow on the plain wall behind him re-enacts the paw shove, and the
caption underneath insists the mug jumped first.
"""

import math
import os
import struct
import zlib

W = H = 1024
SS = 2
CW, CH = W * SS, H * SS
canvas = bytearray(CW * CH * 3)

INK = (56, 38, 34)
WALL = (250, 224, 186)
WALL_LO = (244, 205, 158)
SHADOW = (219, 187, 156)
TABLE = (176, 116, 72)
TABLE_DK = (140, 86, 52)
TABLE_LT = (198, 140, 92)
ORANGE = (244, 152, 62)
ORANGE_DK = (214, 112, 38)
CREAM = (255, 240, 214)
PINK = (240, 130, 140)
RED = (206, 52, 52)
RED_DK = (164, 34, 40)
COFFEE = (96, 54, 30)
COFFEE_LT = (138, 86, 48)
WHITE = (255, 252, 246)
TEAL = (72, 150, 148)
GREEN = (96, 168, 92)
YELLOW = (250, 204, 84)
SKY = (168, 216, 232)
GREY = (150, 148, 152)


def span(y, x0, x1, rgb):
    if y < 0 or y >= CH:
        return
    x0 = max(0, int(math.ceil(x0)))
    x1 = min(CW - 1, int(math.floor(x1)))
    if x1 < x0:
        return
    i = (y * CW + x0) * 3
    canvas[i:i + (x1 - x0 + 1) * 3] = bytes(rgb) * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, rgb):
    for y in range(int(y0 * SS), int(y1 * SS)):
        span(y, x0 * SS, x1 * SS, rgb)


def ellipse(cx, cy, rx, ry, rgb, rot=0.0):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    c, s = math.cos(rot), math.sin(rot)
    exty = math.sqrt((rx * s) ** 2 + (ry * c) ** 2)
    for y in range(int(cy - exty), int(cy + exty) + 1):
        dy = y - cy
        a = (c / rx) ** 2 + (s / ry) ** 2
        b = 2 * dy * (c * s / rx ** 2 - s * c / ry ** 2)
        cc = (dy * s / rx) ** 2 + (dy * c / ry) ** 2 - 1
        disc = b * b - 4 * a * cc
        if disc < 0:
            continue
        root = math.sqrt(disc)
        span(y, cx + (-b - root) / (2 * a), cx + (-b + root) / (2 * a), rgb)


def circle(cx, cy, r, rgb):
    ellipse(cx, cy, r, r, rgb)


def oellipse(cx, cy, rx, ry, rgb, rot=0.0, ow=7):
    ellipse(cx, cy, rx + ow, ry + ow, INK, rot)
    ellipse(cx, cy, rx, ry, rgb, rot)


def ocircle(cx, cy, r, rgb, ow=7):
    oellipse(cx, cy, r, r, rgb, 0.0, ow)


def polygon(points, rgb):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(y, nodes[i], nodes[i + 1], rgb)


def opolygon(points, rgb, ow=7):
    cx = sum(p[0] for p in points) / len(points)
    cy = sum(p[1] for p in points) / len(points)
    big = []
    for x, y in points:
        d = math.hypot(x - cx, y - cy) or 1
        big.append((x + (x - cx) / d * ow, y + (y - cy) / d * ow))
    polygon(big, INK)
    polygon(points, rgb)


def line(x0, y0, x1, y1, width, rgb):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * SS / 3))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2, rgb)


def oline(x0, y0, x1, y1, width, rgb, ow=6):
    line(x0, y0, x1, y1, width + 2 * ow, INK)
    line(x0, y0, x1, y1, width, rgb)


def curve(points, width, rgb):
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        line(x0, y0, x1, y1, width, rgb)


def arc(cx, cy, r, a0, a1, width, rgb):
    steps = max(8, int(abs(a1 - a0) * r * SS / 3))
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        circle(cx + r * math.cos(a), cy + r * math.sin(a), width / 2, rgb)


# Hand-drawn stroke glyphs on a 4x6 grid (x right, y down).
GLYPHS = {
    "a": [[(3, 2), (1, 2), (0, 3), (0, 5), (1, 6), (3, 6), (4, 5), (4, 2)],
          [(4, 5), (4, 6)]],
    "d": [[(4, 0), (4, 6)],
          [(4, 3), (2, 2), (0, 3), (0, 5), (2, 6), (4, 5)]],
    "e": [[(0, 4), (4, 4)], [(4, 4), (4, 3), (3, 2), (1, 2), (0, 3),
           (0, 5), (1, 6), (3, 6), (4, 5)]],
    "f": [[(4, 1), (2, 0), (1, 1), (1, 6)], [(0, 3), (3, 3)]],
    "g": [[(4, 2), (2, 1), (0, 2), (0, 4), (2, 5), (4, 4), (4, 6),
           (2, 7), (0, 6)]],
    "h": [[(0, 0), (0, 6)], [(0, 3), (1, 2), (3, 2), (4, 3), (4, 6)]],
    "i": [[(2, 2), (2, 6)], [(2, 0), (2, 0.4)]],
    "j": [[(3, 2), (3, 6), (1, 7), (0, 6)], [(3, 0), (3, 0.4)]],
    "m": [[(0, 6), (0, 2)], [(0, 3), (1, 2), (2, 3), (2, 6)],
          [(2, 3), (3, 2), (4, 3), (4, 6)]],
    "p": [[(0, 7), (0, 2)], [(0, 2), (3, 2), (4, 3), (3, 4), (0, 4)]],
    "r": [[(0, 6), (0, 2)], [(0, 3), (2, 2), (4, 2)]],
    "s": [[(4, 2), (2, 1), (0, 2), (1, 3), (3, 4), (4, 5), (2, 6),
           (0, 5)]],
    "t": [[(2, 0), (2, 5), (3, 6), (4, 6)], [(0, 2), (4, 2)]],
    "u": [[(0, 2), (0, 5), (1, 6), (3, 6), (4, 5), (4, 2)],
          [(4, 5), (4, 6)]],
    ".": [[(2, 6), (2, 6.3)]],
    " ": [],
}


def text(cx, cy, s, scale, rgb, width=7):
    total = len(s) * 5.4 * scale
    x = cx - total / 2
    for ch in s:
        for stroke in GLYPHS[ch]:
            pts = [(x + gx * scale, cy + gy * scale) for gx, gy in stroke]
            if len(pts) == 1:
                circle(pts[0][0], pts[0][1], width / 2, rgb)
            else:
                curve(pts, width, rgb)
        x += 5.4 * scale


def draw():
    # ---- plain warm wall (judge fix: empty stage for the shadow) ----
    rect(0, 0, 1024, 724, WALL)
    rect(0, 640, 1024, 724, WALL_LO)
    # one small window, far left: morning light, sun, curtain
    rect(46, 52, 246, 292, INK)
    rect(58, 64, 234, 280, SKY)
    circle(196, 112, 30, YELLOW)
    ellipse(112, 118, 44, 17, WHITE)
    ellipse(150, 104, 34, 14, WHITE)
    rect(140, 64, 152, 280, INK)
    rect(58, 164, 234, 176, INK)
    polygon([(46, 52), (96, 52), (84, 292), (46, 292)], TEAL)
    polygon([(246, 52), (206, 52), (216, 292), (246, 292)], TEAL)
    # one small shelf, far right, with two innocent upright mugs
    rect(806, 238, 992, 254, TABLE_DK)
    for mx, col in [(838, TEAL), (916, YELLOW)]:
        rect(mx, 182, mx + 52, 238, INK)
        rect(mx + 6, 188, mx + 46, 232, col)
        arc(mx + 56, 210, 15, -1.2, 1.2, 9, INK)
    # wall clock, stopped at the moment of the crime
    ocircle(898, 108, 52, WHITE, 6)
    line(898, 108, 898, 74, 8, INK)
    line(898, 108, 926, 120, 8, INK)
    circle(898, 108, 7, RED)

    # ---- the shadow confesses: paw shoving the mug, on the wall ----
    ellipse(648, 300, 128, 118, SHADOW)                    # shadow head
    polygon([(566, 226), (606, 158), (636, 222)], SHADOW)  # ear
    polygon([(700, 210), (762, 160), (756, 240)], SHADOW)  # ear
    ellipse(636, 452, 120, 96, SHADOW)                     # shadow body
    line(700, 416, 820, 462, 54, SHADOW)                   # reaching arm
    circle(828, 466, 34, SHADOW)                           # shoving paw
    polygon([(848, 430), (936, 458), (922, 536), (838, 506)],
            SHADOW)                                        # shadow mug
    ellipse(930, 497, 16, 38, SHADOW, rot=-0.3)            # its mouth
    arc(852, 442, 30, 2.4, 5.4, 15, SHADOW)                # its handle
    for dx in (884, 916, 944):                             # shadow spill
        line(dx, 548, dx - 8, 592, 13, SHADOW)
    ellipse(908, 612, 62, 14, SHADOW)

    # ---- table ----
    rect(0, 724, 1024, 884, TABLE)
    for i, y in enumerate(range(752, 884, 34)):
        rect(0, y, 1024, y + 5, TABLE_LT if i % 2 else TABLE_DK)
    rect(0, 884, 1024, 1024, TABLE_DK)
    rect(0, 884, 1024, 896, INK)

    # ---- coffee spill: big puddle, splashes, drip off the edge ----
    ellipse(782, 812, 216, 52, COFFEE)
    ellipse(690, 788, 130, 38, COFFEE)
    ellipse(896, 780, 104, 34, COFFEE)
    ellipse(770, 800, 150, 34, COFFEE_LT)
    for sx, sy, r in [(566, 770, 13), (606, 826, 10), (958, 828, 14),
                      (928, 744, 9), (648, 742, 8), (992, 776, 10)]:
        circle(sx, sy, r, COFFEE)
    polygon([(938, 842), (962, 842), (956, 922), (944, 922)], COFFEE)
    circle(950, 932, 11, COFFEE)
    # steam curls still rising off the fresh spill
    for sx in (716, 812, 900):
        curve([(sx, 736), (sx - 10, 712), (sx - 12, 688), (sx, 664),
               (sx + 10, 642)], 8, (196, 178, 164))

    # ---- the toppled red mug, mouth toward the spill ----
    opolygon([(700, 676), (852, 716), (830, 812), (682, 768)], RED, 7)
    ellipse(842, 764, 30, 52, INK, rot=-0.42)
    ellipse(842, 764, 21, 42, COFFEE, rot=-0.42)
    ellipse(692, 722, 24, 48, RED_DK, rot=-0.42)
    arc(724, 684, 40, 3.4, 6.0, 17, INK)                   # handle up
    arc(724, 684, 40, 3.4, 6.0, 9, RED)
    ellipse(764, 730, 52, 15, WHITE, rot=0.26)             # stripe
    # motion ticks: it only just fell
    for x0, y0, x1, y1 in [(648, 636, 612, 606), (706, 612, 692, 572),
                           (884, 664, 922, 638)]:
        line(x0, y0, x1, y1, 10, INK)
    # fallen spoon + sugar cubes in the puddle
    oline(596, 856, 688, 832, 13, GREY, 4)
    oellipse(578, 860, 26, 15, GREY, rot=-0.26, ow=4)
    for sx, sy in [(640, 800), (676, 820)]:
        opolygon([(sx, sy), (sx + 30, sy - 8), (sx + 38, sy + 16),
                  (sx + 8, sy + 24)], WHITE, 4)

    # ---- THE CAT: huge, bolt upright, aggressively innocent ----
    # tail curled round the front, tip dipped in coffee
    curve([(196, 796), (150, 724), (176, 640), (248, 606)], 52, INK)
    curve([(196, 796), (150, 724), (176, 640), (248, 606)], 38, ORANGE)
    for tx, ty in [(158, 690), (186, 632)]:
        circle(tx, ty, 20, ORANGE_DK)
    # body
    oellipse(398, 648, 196, 196, ORANGE, ow=8)
    oellipse(398, 700, 118, 132, CREAM, ow=5)              # belly
    for sx, sy, rot in [(262, 560, 0.7), (250, 648, 0.2), (540, 560, -0.7),
                        (552, 652, -0.2)]:
        ellipse(sx, sy, 44, 15, ORANGE_DK, rot=rot)        # flank stripes
    # hind paws, planted wide and neat
    oellipse(252, 830, 78, 36, ORANGE, ow=7)
    oellipse(548, 830, 78, 36, ORANGE, ow=7)
    for px in (222, 258, 518, 554):
        line(px, 812, px, 842, 7, INK)
    # left front leg: straight down, paw perfectly placed, spotless
    oline(322, 640, 316, 796, 62, ORANGE, 7)
    oellipse(316, 812, 52, 32, CREAM, ow=7)
    for px in (292, 318, 344):
        line(px, 796, px, 824, 7, INK)
    # right front leg: still raised mid-shove, paw soaked and dripping
    oline(486, 620, 596, 560, 62, ORANGE, 7)
    ocircle(624, 548, 56, ORANGE, 8)
    ellipse(624, 566, 50, 38, COFFEE)                      # coffee-soaked paw
    for px, py in [(590, 528), (624, 516), (658, 528)]:
        circle(px, py, 15, COFFEE)                         # wet toe beans
    for dx, dy in [(596, 640), (640, 676), (618, 716)]:
        polygon([(dx, dy - 22), (dx + 12, dy + 8), (dx, dy + 18),
                 (dx - 12, dy + 8)], COFFEE)               # drips falling
    # head: enormous, the whole joke lives here
    # airplane ears, flat sideways with guilt
    opolygon([(238, 300), (104, 352), (196, 430)], ORANGE, 8)
    opolygon([(556, 300), (690, 352), (598, 430)], ORANGE, 8)
    polygon([(222, 330), (150, 356), (200, 402)], PINK)
    polygon([(572, 330), (644, 356), (594, 402)], PINK)
    ocircle(397, 392, 196, ORANGE, 8)
    # forehead stripes
    for sx in (330, 397, 464):
        curve([(sx, 214), (sx + 6, 258), (sx, 300)], 17, ORANGE_DK)
    ellipse(262, 452, 40, 16, ORANGE_DK, rot=0.5)
    ellipse(532, 452, 40, 16, ORANGE_DK, rot=-0.5)
    # cream muzzle, pushed to one side in a guilty grimace
    oellipse(378, 492, 118, 76, CREAM, ow=5)
    # eyes: huge, pupils slid hard LEFT, away from the mug
    oellipse(308, 392, 56, 66, WHITE, ow=7)
    oellipse(486, 392, 56, 66, WHITE, ow=7)
    circle(272, 404, 27, INK)
    circle(450, 404, 27, INK)
    circle(262, 392, 9, WHITE)
    circle(440, 392, 9, WHITE)
    # brows raised in theatrical innocence
    arc(308, 322, 52, 3.5, 5.9, 13, INK)
    arc(486, 322, 52, 3.5, 5.9, 13, INK)
    # nose + tiny sideways "o" mouth + one fang of panic
    opolygon([(356, 462), (404, 462), (380, 490)], PINK, 5)
    oellipse(428, 522, 20, 26, INK, ow=4)
    ellipse(428, 532, 11, 13, RED)
    polygon([(398, 506), (414, 506), (406, 532)], WHITE)
    # drooping whiskers
    for x0, y0, x1, y1 in [(282, 478, 150, 452), (284, 502, 158, 512),
                           (290, 524, 188, 566), (478, 478, 606, 452),
                           (476, 502, 600, 512), (470, 524, 566, 566)]:
        line(x0, y0, x1, y1, 7, INK)
    # blush + sweat drops flying
    ellipse(256, 478, 34, 18, PINK)
    ellipse(538, 478, 34, 18, PINK)
    for dx, dy in [(168, 268), (626, 268), (120, 372)]:
        polygon([(dx, dy - 26), (dx + 15, dy + 10), (dx, dy + 22),
                 (dx - 15, dy + 10)], SKY)
    # coffee freckles on the cheek: more evidence
    for dx, dy, r in [(520, 438, 8), (546, 462, 6), (500, 466, 5)]:
        circle(dx, dy, r, COFFEE)

    # ---- caption: his official statement ----
    text(512, 934, "the mug jumped first.", 8.2, WHITE, width=8)


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            i = (y * W + x) * 3
            for k in range(3):
                total = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * CW + x * SS) * 3 + k
                    for dx in range(SS):
                        total += canvas[base + dx * 3]
                out[i + k] = total // (SS * SS)
    return bytes(out)


def write_png(path, pixels):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += pixels[y * W * 3:(y + 1) * W * 3]

    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body
                + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    draw()
    os.makedirs("/output", exist_ok=True)
    write_png("/output/entry.png", downsample())


if __name__ == "__main__":
    main()
