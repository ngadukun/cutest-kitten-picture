#!/usr/bin/env python3
"""Momo the kitten -- one maximally endearing kitten picture, drawn in pure
stdlib Python. No Pillow, no numpy, no fonts, no network: a tiny rasterizer
plus a zlib/struct PNG encoder. Deterministic: same bytes on every run.

Run:  python3 main.py
Writes entry.png (900x900) next to this file, or into $MAKEFUN_OUTPUT_DIR.
"""

import os
import struct
import zlib

W = 900
H = 900

# ---------------------------------------------------------------- palette
CREAM = (255, 236, 205)
PEACH = (255, 214, 170)
GLOW = (255, 244, 214)
FUR = (248, 196, 130)
FUR_DARK = (232, 164, 92)
FUR_LIGHT = (255, 224, 178)
STRIPE = (214, 138, 66)
PINK = (255, 158, 178)
PINK_DEEP = (240, 110, 140)
NOSE = (235, 105, 130)
EYE = (176, 122, 46)
EYE_DARK = (90, 58, 20)
WHITE = (255, 255, 255)
INK = (74, 52, 40)
BLUSH = (255, 150, 150)
YARN = (214, 69, 84)
YARN_DARK = (178, 44, 60)
BOW = (244, 114, 182)

# ---------------------------------------------------------------- canvas
buf = bytearray(W * H * 3)


def px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i], buf[i + 1], buf[i + 2] = c


def blend(x, y, c, a):
    """Paint colour c over pixel (x, y) with opacity a (0..1)."""
    if 0 <= x < W and 0 <= y < H and 0.0 < a:
        i = (y * W + x) * 3
        if a >= 1.0:
            buf[i], buf[i + 1], buf[i + 2] = c
        else:
            buf[i] = int(buf[i] + (c[0] - buf[i]) * a)
            buf[i + 1] = int(buf[i + 1] + (c[1] - buf[i + 1]) * a)
            buf[i + 2] = int(buf[i + 2] + (c[2] - buf[i + 2]) * a)


def disc(cx, cy, r, c, a=1.0):
    r2 = r * r
    for y in range(int(cy - r), int(cy + r) + 1):
        dy = y - cy
        dx = int((r2 - dy * dy) ** 0.5) if r2 - dy * dy > 0 else 0
        for x in range(int(cx - dx), int(cx + dx) + 1):
            blend(x, y, c, a)


def ellipse(cx, cy, rx, ry, c, a=1.0):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = 1.0 - ((y - cy) / ry) ** 2
        if t <= 0:
            continue
        dx = int(rx * t ** 0.5)
        for x in range(int(cx - dx), int(cx + dx) + 1):
            blend(x, y, c, a)


def poly(points, c, a=1.0):
    """Scanline fill of a simple polygon."""
    ys = [p[1] for p in points]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            for x in range(int(xs[k]), int(xs[k + 1]) + 1):
                blend(x, y, c, a)


def thick_line(x1, y1, x2, y2, w, c, a=1.0):
    import math
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(1, int(dist))
    for s in range(steps + 1):
        t = s / steps
        disc(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2.0, c, a)


def ring(cx, cy, r, w, c, a=1.0):
    for y in range(int(cy - r - w), int(cy + r + w) + 1):
        for x in range(int(cx - r - w), int(cx + r + w) + 1):
            d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
            if abs(d - r) <= w / 2.0:
                blend(x, y, c, a)


def paw(cx, cy, s, c, a=1.0):
    """A tiny paw print: one big pad plus three toes."""
    ellipse(cx, cy, 11 * s, 8 * s, c, a)
    for dx, dy in ((-11, -11), (0, -14), (11, -11)):
        disc(cx + dx * s, cy + dy * s, 5 * s, c, a)


# ---------------------------------------------------------------- background
def background():
    for y in range(H):
        t = y / (H - 1)
        r = int(CREAM[0] + (PEACH[0] - CREAM[0]) * t)
        g = int(CREAM[1] + (PEACH[1] - CREAM[1]) * t)
        b = int(CREAM[2] + (PEACH[2] - CREAM[2]) * t)
        for x in range(W):
            i = (y * W + x) * 3
            buf[i], buf[i + 1], buf[i + 2] = r, g, b
    # warm glow behind the kitten
    for y in range(120, 780):
        for x in range(80, 820):
            d = ((x - 450) ** 2 + (y - 430) ** 2) ** 0.5
            if d < 340:
                blend(x, y, GLOW, 0.55 * (1 - d / 340))
    # soft bokeh dots
    for (bx, by, br, bc, ba) in [
        (120, 130, 26, WHITE, 0.55), (790, 110, 20, WHITE, 0.5),
        (840, 300, 14, PINK, 0.35), (70, 420, 16, WHITE, 0.45),
        (830, 640, 24, WHITE, 0.5), (110, 720, 18, PINK, 0.3),
        (700, 800, 15, WHITE, 0.45), (210, 90, 12, WHITE, 0.5),
        (620, 70, 10, PINK, 0.35), (60, 600, 12, WHITE, 0.4),
    ]:
        disc(bx, by, br, bc, ba)
    # scattered tiny paw prints
    for (px_, py_, s, a) in [
        (150, 250, 0.9, 0.28), (760, 220, 0.8, 0.25), (820, 480, 0.9, 0.28),
        (120, 540, 0.8, 0.25), (700, 120, 0.7, 0.22), (250, 830, 0.8, 0.22),
    ]:
        paw(px_, py_, s, FUR_DARK, a)


# ---------------------------------------------------------------- kitten
def ear(cx, cy, tip_x, tip_y, inner_c):
    poly([(cx - 62, cy + 40), (tip_x, tip_y), (cx + 62, cy + 40)], FUR)
    poly([(cx - 36, cy + 28), (tip_x, tip_y + 34), (cx + 36, cy + 28)], inner_c)


def eye(cx, cy):
    disc(cx, cy, 48, WHITE)
    disc(cx, cy, 40, EYE)
    disc(cx, cy, 19, EYE_DARK)
    disc(cx - 13, cy - 15, 13, WHITE)
    disc(cx + 12, cy + 12, 5, WHITE, 0.9)
    disc(cx - 4, cy - 20, 4, WHITE, 0.9)


def kitten():
    # yarn ball, bottom right, tucked against the body
    disc(700, 762, 70, YARN)
    ring(700, 762, 50, 4, YARN_DARK, 0.8)
    ring(700, 762, 30, 4, YARN_DARK, 0.8)
    disc(700, 762, 7, YARN_DARK)
    # loose thread curling away from the ball
    thick_line(648, 806, 566, 824, 7, YARN_DARK, 0.9)
    thick_line(566, 824, 508, 796, 7, YARN_DARK, 0.9)
    thick_line(508, 796, 478, 814, 7, YARN_DARK, 0.9)

    # body hint + two front paws peeking at the bottom
    ellipse(450, 880, 240, 120, FUR)
    ellipse(450, 880, 240, 120, FUR_LIGHT, 0.25)
    ellipse(330, 800, 62, 42, FUR_LIGHT)
    ellipse(570, 800, 62, 42, FUR_LIGHT)
    for dx in (-18, 0, 18):
        thick_line(330 + dx, 782, 330 + dx, 812, 3, STRIPE, 0.7)
        thick_line(570 + dx, 782, 570 + dx, 812, 3, STRIPE, 0.7)

    # ears -- shorter and rounder than a first sketch, tips tucked in
    ear(296, 312, 242, 186, PINK)
    ear(604, 312, 658, 186, PINK)
    # head
    ellipse(450, 470, 218, 196, FUR)
    ellipse(450, 500, 218, 196, FUR_LIGHT, 0.22)
    # forehead stripes, tapered so they read as fur, not a barcode
    for dx, tilt in ((-70, -14), (-35, -6), (0, 0), (35, 6), (70, 14)):
        poly([(450 + dx - 8, 292), (450 + dx + 8, 292),
              (450 + dx + 10 + tilt, 352), (450 + dx - 10 + tilt, 352)], STRIPE)
    # blush
    ellipse(300, 560, 34, 20, BLUSH, 0.55)
    ellipse(600, 560, 34, 20, BLUSH, 0.55)
    # eyes -- huge and glossy
    eye(348, 452)
    eye(552, 452)
    # tiny pink nose + w mouth
    poly([(450, 520), (428, 548), (472, 548)], NOSE)
    thick_line(450, 548, 428, 568, 5, INK, 0.85)
    thick_line(450, 548, 472, 568, 5, INK, 0.85)
    thick_line(428, 568, 414, 556, 5, INK, 0.85)
    thick_line(472, 568, 486, 556, 5, INK, 0.85)
    # whiskers
    for (sx, sy, ex, ey) in [
        (268, 520, 138, 492), (268, 548, 142, 548), (272, 574, 152, 606),
        (632, 520, 762, 492), (632, 548, 758, 548), (628, 574, 748, 606),
    ]:
        thick_line(sx, sy, ex, ey, 4, WHITE, 0.9)
    # little pink bow sitting fully on the right ear
    bx, by = 626, 252
    poly([(bx, by), (bx - 52, by - 30), (bx - 52, by + 30)], BOW)
    poly([(bx, by), (bx + 52, by - 30), (bx + 52, by + 30)], BOW)
    disc(bx, by, 15, PINK_DEEP)
    disc(bx, by, 15, WHITE, 0.25)


# ---------------------------------------------------------------- PNG encode
def png_bytes():
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)  # filter: none
        raw += buf[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        return out + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


def out_path():
    d = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if d:
        os.makedirs(d, exist_ok=True)
        return os.path.join(d, "entry.png")
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(here, "entry.png")


def main():
    background()
    kitten()
    data = png_bytes()
    path = out_path()
    with open(path, "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes, %dx%d)" % (path, len(data), W, H))


if __name__ == "__main__":
    main()
