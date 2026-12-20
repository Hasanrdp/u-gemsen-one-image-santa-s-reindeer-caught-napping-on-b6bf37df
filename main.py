#!/usr/bin/env python3
"""One wordless picture: Santa's reindeer caught napping on Christmas Eve.

Pure standard library. Draws a flat picture-book scene with simple shapes
at double size, box-downsamples it, and writes a deterministic PNG.
The gag, readable at a glance: the reindeer is fast asleep on the snowy
rooftop, head on a gift-box pillow, Santa hat slipped over one eye, one
harness strap buckled and the other trailing unbuckled in the snow, an
alarm clock ringing ignored beside its ear, while Santa stands hands on
hips next to the loaded, waiting sleigh.
"""
import hashlib
import math
import os
import struct
import zlib

S = 2                 # supersample factor
W = 1024 * S
H = 1024 * S
buf = bytearray(W * H * 3)


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i:i + 3] = bytes(c)


def span(y, x0, x1, c):
    y = int(y); x0 = max(0, int(x0)); x1 = min(W - 1, int(x1))
    if 0 <= y < H and x1 >= x0:
        i = (y * W + x0) * 3
        buf[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)


def ell(cx, cy, rx, ry, c, rot=0.0):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    co, si = math.cos(rot), math.sin(rot)
    ext = math.hypot(rx, ry) + 2
    for y in range(int(cy - ext), int(cy + ext) + 1):
        dy = y - cy
        # solve the rotated ellipse row span analytically
        a = (co / rx) ** 2 + (si / ry) ** 2
        b = 2 * dy * co * si * (1 / rx ** 2 - 1 / ry ** 2)
        d = dy * dy * ((si / rx) ** 2 + (co / ry) ** 2) - 1
        disc = b * b - 4 * a * d
        if disc < 0:
            continue
        r = math.sqrt(disc)
        span(y, cx + (-b - r) / (2 * a), cx + (-b + r) / (2 * a), c)


def circ(cx, cy, r, c):
    ell(cx, cy, r, r, c)


def poly(pts, c):
    p = [(x * S, y * S) for x, y in pts]
    ys = [q[1] for q in p]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for i in range(len(p)):
            x1, y1 = p[i]; x2, y2 = p[(i + 1) % len(p)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, xs[i], xs[i + 1], c)


def line(x1, y1, x2, y2, w, c):
    n = max(2, int(math.hypot(x2 - x1, y2 - y1) * S / 2))
    for i in range(n + 1):
        t = i / n
        circ(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, c)


def path(pts, w, c):
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], w, c)


def arc(cx, cy, r, a0, a1, w, c):
    n = max(8, int(abs(a1 - a0) * r * S / 3))
    pts = [(cx + r * math.cos(a0 + (a1 - a0) * i / n),
            cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
    path(pts, w, c)


def rect(x, y, w, h, c):
    for yy in range(int(y * S), int((y + h) * S)):
        span(yy, x * S, (x + w) * S, c)


# palette
NAVY = (24, 32, 74); SKY2 = (58, 62, 122); SKY3 = (112, 84, 138)
MOON = (252, 238, 196); STAR = (255, 246, 205)
SNOW = (238, 242, 252); SNOW_SH = (196, 208, 238); ROOF = (74, 52, 84)
BROWN = (164, 102, 62); BROWN_D = (122, 70, 40); TAN = (226, 178, 128)
CREAM = (248, 228, 196); ANTLER = (214, 172, 112); HOOF = (70, 48, 44)
RED = (206, 44, 52); RED_D = (150, 28, 40); GOLD = (246, 190, 66)
GREEN = (46, 128, 84); GREEN_D = (30, 94, 64); TEAL = (64, 160, 168)
INK = (42, 30, 52); PINK = (244, 150, 150); WHITE = (255, 252, 246)
SKIN = (246, 192, 156); GREY = (210, 214, 226)


def sky():
    for y in range(H):
        t = y / H
        if t < 0.55:
            k = t / 0.55
            c = tuple(int(NAVY[i] + (SKY2[i] - NAVY[i]) * k) for i in range(3))
        else:
            k = (t - 0.55) / 0.45
            c = tuple(int(SKY2[i] + (SKY3[i] - SKY2[i]) * k) for i in range(3))
        span(y, 0, W - 1, c)
    # deterministic stars
    seed = 1234567
    for _ in range(170):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = seed % 1024
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        y = seed % 620
        r = 1.6 + (seed % 3)
        circ(x, y, r, STAR)
        if seed % 7 == 0:
            line(x - 7, y, x + 7, y, 2, STAR)
            line(x, y - 7, x, y + 7, 2, STAR)
    # moon, top left, with a sleepy crater face-free glow
    circ(150, 140, 86, (70, 74, 128))
    circ(150, 140, 72, MOON)
    circ(122, 118, 13, (238, 218, 168))
    circ(176, 164, 10, (238, 218, 168))
    circ(160, 104, 8, (238, 218, 168))


def rooftops():
    # far rooftops silhouette
    poly([(0, 640), (120, 580), (260, 640), (260, 1024), (0, 1024)], (44, 40, 84))
    poly([(700, 620), (850, 548), (1024, 620), (1024, 1024), (700, 1024)], (44, 40, 84))
    for x, y in [(70, 700), (150, 740), (790, 680), (900, 720), (950, 660)]:
        rect(x, y, 26, 34, (250, 206, 110))
        line(x + 13, y, x + 13, y + 34, 3, (44, 40, 84))
    # main snowy rooftop the scene sits on
    poly([(0, 716), (1024, 664), (1024, 1024), (0, 1024)], SNOW)
    poly([(0, 716), (1024, 664), (1024, 700), (0, 754)], SNOW_SH)
    poly([(0, 716), (1024, 664), (1024, 682), (0, 736)], WHITE)
    # roof edge + string lights along it
    cols = [RED, GOLD, TEAL, PINK, GREEN]
    for i in range(17):
        x = 24 + i * 60
        y = 736 - i * 3 + (14 if i % 2 else 0)
        if i:
            line(x - 60, 736 - (i - 1) * 3 + (14 if (i - 1) % 2 else 0), x, y, 3, INK)
        circ(x, y + 12, 9, cols[i % 5])
        circ(x - 3, y + 9, 3, WHITE)
    # chimney with curling smoke, left
    rect(52, 560, 74, 150, (128, 72, 76))
    rect(44, 544, 90, 26, SNOW)
    for i in range(3):
        rect(52, 596 + i * 38, 74, 6, (104, 56, 62))
    for i, (x, y, r) in enumerate([(92, 512, 20), (116, 478, 27), (152, 440, 35), (196, 404, 44)]):
        circ(x, y, r, (226, 230, 246))


def sleigh_and_santa():
    # waiting sleigh, right side, loaded with gifts
    ell(812, 690, 196, 26, SNOW_SH)                      # shadow
    path([(648, 676), (760, 700), (930, 700), (986, 652)], 13, GOLD)   # runner
    path([(700, 640), (716, 686)], 10, GOLD)
    path([(900, 640), (896, 688)], 10, GOLD)
    arc(972, 640, 30, -1.4, 1.2, 11, GOLD)               # runner curl
    poly([(656, 556), (952, 556), (920, 652), (700, 652)], RED)        # body
    poly([(656, 556), (952, 556), (944, 592), (664, 592)], RED_D)
    ell(804, 556, 150, 26, (232, 76, 80))
    arc(672, 560, 44, 2.6, 5.6, 16, GOLD)                # front curl
    circ(640, 522, 15, GOLD)
    # gift sack + presents piled in the sleigh
    ell(872, 500, 74, 66, GREEN)
    ell(872, 446, 30, 20, GREEN_D)
    rect(736, 470, 76, 66, TEAL); rect(766, 470, 14, 66, GOLD); rect(736, 496, 76, 12, GOLD)
    rect(792, 428, 62, 56, RED); rect(817, 428, 12, 56, CREAM); rect(792, 450, 62, 10, CREAM)
    circ(724, 452, 24, GOLD); circ(724, 452, 10, RED)
    # Santa standing up in the waiting sleigh, hands on hips, boot
    # tapping the sleigh rim: full figure visible above the reindeer
    cx, cy = 700, 330                                    # head centre
    path([(cx - 20, cy + 196), (cx - 30, cy + 252)], 30, RED_D)   # legs
    path([(cx + 22, cy + 196), (cx + 58, cy + 236)], 30, RED_D)   # tapping leg
    ell(cx - 38, cy + 258, 27, 12, INK)                  # boot on the rim
    ell(cx + 68, cy + 244, 27, 12, INK)                  # tapping boot, raised
    arc(cx + 68, cy + 276, 32, 0.3, 2.2, 6, GOLD)        # tap motion arcs
    arc(cx + 68, cy + 276, 50, 0.5, 2.0, 6, GOLD)
    ell(cx, cy + 128, 64, 88, RED)                       # coat
    ell(cx, cy + 154, 45, 60, (222, 62, 66))
    rect(cx - 60, cy + 148, 120, 20, INK)                # belt
    rect(cx - 14, cy + 150, 28, 16, GOLD)
    arc(cx, cy + 196, 56, 0.25, 2.9, 13, WHITE)          # coat hem trim
    path([(cx - 50, cy + 78), (cx - 104, cy + 128), (cx - 64, cy + 168)], 26, RED)
    path([(cx + 50, cy + 78), (cx + 104, cy + 128), (cx + 64, cy + 168)], 26, RED)
    circ(cx - 64, cy + 168, 15, SKIN); circ(cx + 64, cy + 168, 15, SKIN)
    ell(cx, cy + 34, 54, 60, WHITE)                      # beard
    circ(cx, cy, 41, SKIN)                               # face
    ell(cx, cy + 46, 41, 35, WHITE)
    circ(cx - 16, cy - 4, 5, INK); circ(cx + 16, cy - 4, 5, INK)
    line(cx - 28, cy - 18, cx - 8, cy - 10, 6, WHITE)    # raised brows
    line(cx + 28, cy - 18, cx + 8, cy - 10, 6, WHITE)
    circ(cx, cy + 12, 9, PINK)                           # nose
    arc(cx, cy + 28, 16, 3.6, 5.8, 6, (150, 90, 90))     # flat, waiting mouth
    poly([(cx - 44, cy - 26), (cx + 44, cy - 26), (cx + 92, cy - 84), (cx + 28, cy - 40)], RED)
    ell(cx, cy - 28, 50, 14, WHITE)                      # hat brim
    circ(cx + 94, cy - 86, 17, WHITE)


def reindeer():
    ell(430, 800, 320, 44, SNOW_SH)                      # shadow in snow
    # tail
    ell(668, 640, 34, 52, BROWN_D, rot=0.6)
    ell(682, 612, 20, 30, CREAM, rot=0.6)
    # hind legs kicked up in sleep, crossed
    path([(600, 700), (700, 640), (756, 668)], 44, BROWN)
    path([(590, 736), (676, 700), (724, 736)], 44, BROWN_D)
    ell(766, 672, 30, 18, HOOF, rot=0.5)
    ell(734, 742, 30, 18, HOOF, rot=-0.4)
    # body sprawled on its side
    ell(452, 688, 248, 128, BROWN, rot=-0.06)
    ell(452, 716, 196, 92, TAN, rot=-0.06)               # belly
    ell(560, 636, 120, 66, (178, 116, 72), rot=-0.2)    # haunch highlight
    # spots on the rump
    for x, y, r in [(596, 612, 15), (640, 648, 12), (566, 656, 11), (626, 596, 10)]:
        circ(x, y, r, CREAM)
    # front legs stretched out, one draped over the other
    path([(300, 752), (196, 792), (120, 788)], 40, BROWN_D)
    path([(322, 716), (232, 744), (158, 730)], 40, BROWN)
    ell(104, 788, 30, 17, HOOF, rot=0.1)
    ell(142, 728, 30, 17, HOOF, rot=-0.2)
    # neck + head resting toward the gift pillow
    path([(300, 640), (238, 612)], 96, BROWN)
    # antlers, sprawling upward
    for sgn, bx in [(1, 252), (-1, 196)]:
        path([(bx, 520), (bx + 26 * sgn, 452), (bx + 66 * sgn, 402)], 17, ANTLER)
        path([(bx + 18 * sgn, 472), (bx + 62 * sgn, 448)], 13, ANTLER)
        path([(bx + 44 * sgn, 428), (bx + 92 * sgn, 424)], 12, ANTLER)
        path([(bx + 8 * sgn, 494), (bx - 30 * sgn, 462)], 12, ANTLER)
    # ears, one flopped
    ell(300, 548, 44, 20, BROWN_D, rot=-0.7)
    ell(300, 548, 28, 11, PINK, rot=-0.7)
    ell(168, 540, 42, 19, BROWN_D, rot=0.9)
    ell(168, 540, 26, 10, PINK, rot=0.9)
    # head
    ell(232, 606, 104, 88, BROWN, rot=0.18)
    ell(176, 650, 66, 48, TAN, rot=0.25)                 # muzzle
    circ(126, 628, 27, (238, 60, 66))                    # glowing red nose
    circ(118, 618, 9, (255, 170, 170))
    circ(126, 628, 40, (238, 60, 66)) if False else None
    # closed sleeping eye: a happy downward curve + lashes
    arc(238, 596, 26, 0.25, 2.9, 8, INK)
    line(216, 612, 206, 624, 6, INK)
    line(262, 612, 272, 624, 6, INK)
    circ(282, 642, 20, PINK)                             # blush cheek
    # contented smile + tongue lolling out
    arc(176, 668, 30, 0.4, 2.4, 7, INK)
    ell(196, 700, 17, 26, (240, 130, 150), rot=0.3)
    line(196, 684, 200, 716, 4, (210, 96, 120))
    # Santa hat slipped sideways in sleep: cone flopped over one ear,
    # brim slid down across the brow, pompom dangling by the cheek
    poly([(196, 540), (300, 512), (332, 560), (268, 584), (300, 636), (238, 596)], RED)
    poly([(268, 584), (300, 636), (262, 648), (238, 596)], RED_D)
    ell(248, 540, 60, 18, WHITE, rot=-0.24)              # brim across the brow
    circ(272, 660, 23, WHITE)                            # dangling pompom
    # harness: one strap buckled round the chest with bells...
    arc(356, 688, 118, -1.9, 1.9, 30, RED)
    arc(356, 688, 118, -1.9, 1.9, 30, RED)
    for a in (-1.5, -0.9, -0.3, 0.35, 0.95, 1.5):
        x = 356 + 118 * math.cos(a); y = 688 + 118 * math.sin(a)
        circ(x, y, 15, GOLD); circ(x - 4, y - 4, 5, WHITE)
    rect(452, 664, 34, 30, GOLD); rect(460, 672, 18, 14, RED_D)  # buckle
    # ...the other strap half off: slipped to the belly, one end loose
    # and trailing unbuckled across the snow toward the sleigh
    arc(512, 700, 112, 0.15, 2.75, 26, RED_D)
    path([(612, 762), (690, 806), (762, 798)], 22, RED_D)
    rect(758, 782, 38, 32, GOLD); rect(768, 791, 18, 14, SNOW)   # open buckle
    for x, y in [(648, 828), (708, 840), (592, 842)]:    # bells spilled in snow
        circ(x, y, 14, GOLD); circ(x - 4, y - 4, 4, WHITE)
    # slack reins from the buckled strap up to Santa's waiting hand
    path([(462, 596), (548, 516), (636, 492)], 7, (120, 78, 52))
    path([(470, 624), (560, 556), (640, 522)], 7, (120, 78, 52))


def props():
    # gift-box pillow under the head
    rect(96, 712, 190, 96, GREEN)
    rect(96, 712, 190, 22, GREEN_D)
    rect(176, 712, 30, 96, GOLD)
    circ(168, 706, 20, GOLD); circ(216, 706, 20, GOLD); circ(192, 712, 13, RED)


def clock():
    # alarm clock ringing, ignored, in front of the sleeping reindeer
    ell(330, 916, 66, 13, SNOW_SH)
    circ(330, 848, 52, RED)
    circ(330, 848, 42, WHITE)
    circ(292, 800, 18, GOLD); circ(368, 800, 18, GOLD)   # bells
    line(330, 848, 330, 818, 7, INK)                     # hands near midnight
    line(330, 848, 352, 858, 7, INK)
    circ(330, 848, 7, RED)
    for a in range(12):
        x = 330 + 34 * math.cos(a * math.pi / 6)
        y = 848 + 34 * math.sin(a * math.pi / 6)
        circ(x, y, 3.5, INK)
    path([(306, 894), (292, 918)], 9, INK); path([(354, 894), (368, 918)], 9, INK)
    arc(330, 848, 74, -2.6, -1.9, 7, GOLD)               # ring motion arcs
    arc(330, 848, 74, -1.25, -0.55, 7, GOLD)
    arc(330, 848, 94, -2.5, -2.0, 7, GOLD)
    arc(330, 848, 94, -1.15, -0.65, 7, GOLD)
    # snore bubble growing from the nose + drifting sleep sparkles
    circ(96, 580, 16, (206, 228, 250))
    circ(90, 574, 6, WHITE)
    circ(66, 536, 24, (206, 228, 250))
    circ(56, 526, 8, WHITE)
    for x, y, r in [(392, 420, 13), (452, 356, 17), (528, 300, 22)]:
        # crescent moons instead of letters: sleep, wordlessly
        circ(x, y, r, MOON)
        circ(x + r * 0.55, y - r * 0.3, r * 0.85, (43, 47, 102))
    for x, y in [(340, 330), (486, 430), (590, 360)]:
        line(x - 12, y, x + 12, y, 5, STAR)
        line(x, y - 12, x, y + 12, 5, STAR)
    # snow mounds + hoofprints wandering in
    ell(120, 950, 180, 42, WHITE)
    ell(880, 956, 220, 48, WHITE)
    ell(520, 972, 240, 40, (246, 248, 255))
    for x, y in [(820, 856), (768, 884), (716, 856), (664, 884)]:
        ell(x, y, 16, 9, SNOW_SH, rot=0.4)
    # string lights along the front edge of the roof, foreground warmth
    cols = [RED, GOLD, TEAL, PINK, GREEN]
    prev = None
    for i in range(15):
        x = 36 + i * 68
        y = 946 + (16 if i % 2 else 0)
        if prev:
            line(prev[0], prev[1], x, y, 3, INK)
        circ(x, y + 13, 10, cols[i % 5])
        circ(x - 3, y + 10, 3, WHITE)
        prev = (x, y)


def render():
    sky()
    rooftops()
    sleigh_and_santa()
    props()
    reindeer()
    clock()
    # the gift pillow must sit under the head: redraw its front face
    rect(96, 760, 190, 48, GREEN)
    rect(176, 760, 30, 48, GOLD)
    # falling snow, sparse and still
    seed = 987654
    for _ in range(90):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = seed % 1024
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        circ(x, seed % 1024, 3.2, (255, 255, 255))


def png_bytes():
    # box downsample 2x -> 1024x1024, then encode
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        for x in range(1024):
            i = r0 + 6 * x; j = r1 + 6 * x
            raw.append((buf[i] + buf[i + 3] + buf[j] + buf[j + 3]) >> 2)
            raw.append((buf[i + 1] + buf[i + 4] + buf[j + 1] + buf[j + 4]) >> 2)
            raw.append((buf[i + 2] + buf[i + 5] + buf[j + 2] + buf[j + 5]) >> 2)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff))

    ihdr = struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


EXPECTED_BYTES = 55350
EXPECTED_SHA256 = "ea675caff93519fc613a7f36a75a6ece09c56f214fe5e9881615dd438ee3be67"


def main():
    render()
    data = png_bytes()
    # deterministic output: both runs must write exactly these bytes
    assert len(data) == EXPECTED_BYTES, len(data)
    assert hashlib.sha256(data).hexdigest() == EXPECTED_SHA256
    out = "/output/entry.png" if os.path.isdir("/output") else "entry.png"
    with open(out, "wb") as f:
        f.write(data)
    print(out, len(data))


if __name__ == "__main__":
    main()
