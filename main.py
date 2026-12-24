#!/usr/bin/env python3
"""Draw the Wisp Open golf card for up-w.

Pure standard library: the PNG is encoded by hand (zlib + struct) and
every letter is drawn from the small bitmap font below, so the program
runs anywhere Python 3 does -- no Pillow, no font files, no network.
It writes a 1024x1024 entry.png, preferring /output/entry.png.
"""
import os
import struct
import zlib

W = H = 1024

# up-w's real round: (hole name, par in bytes, bytes played)
HOLES = [
    ("SUM", 170, 85),
    ("FIZZ", 234, 163),
    ("LETTERS", 227, 164),
    ("SAY", 250, 162),
    ("ROMAN", 406, 280),
    ("SPIRAL", 238, 342),
    ("LIFE", 511, 335),
    ("FACTORS", 315, 186),
    ("MAZE", 596, 392),
    ("CALC", 593, 342),
]
TOTAL_BYTES = 2451
TOTAL_PAR = 3540
UNDER = 1089

# 5x7 bitmap font, one string per row, '#' = ink.
FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "X": ["#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "0": [".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["#####", "...#.", "..#..", "...#.", "....#", "#...#", ".###."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
    ",": [".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    "+": [".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."],
    "/": ["....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."],
    ":": [".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."],
    "'": ["..#..", "..#..", ".#...", ".....", ".....", ".....", "....."],
    "(": ["...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."],
    ")": [".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."],
}

# palette: deep fairway green, cream card, clubhouse gold
GREEN_DARK = (16, 58, 38)
GREEN = (23, 84, 52)
GREEN_MID = (34, 112, 68)
CREAM = (250, 246, 231)
CREAM_SHADE = (238, 242, 222)
GOLD = (198, 154, 52)
GOLD_LIGHT = (232, 197, 110)
INK = (24, 48, 34)
MUTED = (96, 116, 98)
RED = (176, 62, 48)
WHITE = (255, 255, 255)

px = bytearray(W * H * 3)


def set_px(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i:i + 3] = bytes(color)


def blend_px(x, y, color, alpha):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        for k in range(3):
            px[i + k] = int(px[i + k] * (1 - alpha) + color[k] * alpha)


def rect(x0, y0, x1, y1, color):
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(W - 1, x1), min(H - 1, y1)
    row = bytes(color) * (x1 - x0 + 1)
    for y in range(y0, y1 + 1):
        i = (y * W + x0) * 3
        px[i:i + len(row)] = row


def rounded_rect(x0, y0, x1, y1, r, color):
    rect(x0 + r, y0, x1 - r, y1, color)
    rect(x0, y0 + r, x1, y1 - r, color)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, color)


def circle(cx, cy, r, color):
    for y in range(cy - r, cy + r + 1):
        dy = y - cy
        dx = int((r * r - dy * dy) ** 0.5)
        rect(cx - dx, y, cx + dx, y, color)


def ellipse(cx, cy, rx, ry, color):
    for y in range(cy - ry, cy + ry + 1):
        t = (y - cy) / ry
        dx = int(rx * (1 - t * t) ** 0.5)
        rect(cx - dx, y, cx + dx, y, color)


def thick_line(x0, y0, x1, y1, width, color):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    r = width // 2
    for s in range(steps + 1):
        x = x0 + (x1 - x0) * s // steps
        y = y0 + (y1 - y0) * s // steps
        circle(x, y, r, color)


def text_width(s, scale, tracking=None):
    tracking = scale if tracking is None else tracking
    return len(s) * (5 * scale + tracking) - tracking


def draw_text(x, y, s, scale, color, bold=False, tracking=None):
    tracking = scale if tracking is None else tracking
    cx = x
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[" "])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "#":
                    rect(cx + gx * scale, y + gy * scale,
                         cx + gx * scale + scale - 1,
                         y + gy * scale + scale - 1, color)
                    if bold:
                        rect(cx + gx * scale + max(1, scale // 3),
                             y + gy * scale,
                             cx + gx * scale + scale - 1 + max(1, scale // 3),
                             y + gy * scale + scale - 1, color)
        cx += 5 * scale + tracking
    return cx - tracking


def text_centered(cx, y, s, scale, color, bold=False, tracking=None):
    draw_text(cx - text_width(s, scale, tracking) // 2, y, s, scale,
              color, bold, tracking)


def text_right(x1, y, s, scale, color, bold=False, tracking=None):
    draw_text(x1 - text_width(s, scale, tracking), y, s, scale,
              color, bold, tracking)


def draw_background():
    # vertical gradient with mowing stripes, like a fairway at dusk
    for y in range(H):
        t = y / H
        base = tuple(int(GREEN_DARK[k] + (GREEN_MID[k] - GREEN_DARK[k]) * t)
                     for k in range(3))
        row = bytearray()
        for x in range(W):
            stripe = 10 if (x // 128) % 2 == 0 else 0
            row += bytes(min(255, c + stripe) for c in base)
        px[y * W * 3:(y + 1) * W * 3] = row


def draw_wisp_trail():
    # a dotted trail of glowing wisps arcing over the card to the flag
    import math
    for i in range(26):
        t = i / 25
        x = int(70 + 880 * t)
        y = int(120 - 78 * math.sin(t * math.pi) + 26 * t)
        r = 3 + int(7 * t)
        for rr, alpha in ((r * 3, 0.10), (r * 2, 0.18), (r, 0.85)):
            for yy in range(y - rr, y + rr + 1):
                dy = yy - y
                dx = int((rr * rr - dy * dy) ** 0.5)
                for xx in range(x - dx, x + dx + 1):
                    blend_px(xx, yy, GOLD_LIGHT, alpha)


def draw_flag(x, y):
    thick_line(x, y, x, y + 120, 5, WHITE)
    for i in range(46):  # triangular pennant
        h = 34 - i * 34 // 46
        rect(x + 3, y + 17 - h // 2, x + 3 + i, y + 17 + h // 2, GOLD)
    ellipse(x, y + 128, 30, 8, GREEN_DARK)


def draw_card():
    draw_background()
    draw_wisp_trail()

    # cream scorecard panel with a double gold border
    rounded_rect(56, 120, 968, 972, 28, GOLD)
    rounded_rect(64, 128, 960, 964, 24, CREAM)

    text_centered(512, 156, "THE WISP OPEN", 9, INK, bold=True)
    rect(150, 240, 874, 245, GOLD)
    text_centered(512, 262, "UP-W  -  10 OF 10 HOLES", 5, GREEN, bold=True)

    # table header
    hy = 330
    draw_text(150, hy, "HOLE", 4, MUTED, bold=True)
    text_right(640, hy, "PAR", 4, MUTED, bold=True)
    text_right(790, hy, "BYTES", 4, MUTED, bold=True)
    text_right(905, hy, "+/-", 4, MUTED, bold=True)
    rect(110, hy + 40, 914, hy + 43, GOLD_LIGHT)

    row_h = 50
    y = hy + 56
    for n, (name, par, played) in enumerate(HOLES, 1):
        if n % 2 == 0:
            rect(110, y - 8, 914, y + row_h - 14, CREAM_SHADE)
        circle(128, y + 15, 17, GREEN)
        text_centered(128, y + 5, str(n), 3, WHITE, bold=True)
        draw_text(164, y, name, 5, INK, bold=True)
        text_right(640, y, str(par), 5, MUTED)
        text_right(790, y, str(played), 5, INK, bold=True)
        diff = played - par
        label = ("+" if diff > 0 else "-") + str(abs(diff))
        text_right(905, y, label, 5, RED if diff > 0 else GREEN_MID,
                   bold=True)
        y += row_h

    # total band
    band_y = y + 14
    rounded_rect(110, band_y, 914, band_y + 92, 16, GREEN)
    draw_text(146, band_y + 22, "TOTAL", 6, GOLD_LIGHT, bold=True)
    text_right(878, band_y + 14, "2,451", 8, WHITE, bold=True)
    draw_text(146, band_y + 62, "BYTES", 3, GOLD_LIGHT)
    text_centered(512, band_y + 118, "1,089 UNDER PAR  (PAR 3,540)", 5,
                  GREEN, bold=True)

    draw_flag(902, 150)


def encode_png():
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)  # filter: none
        raw += px[y * stride:(y + 1) * stride]

    def chunk(kind, data):
        body = kind + data
        return (struct.pack(">I", len(data)) + body
                + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)  # 8-bit RGB
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    draw_card()
    data = encode_png()
    targets = []
    if os.path.isdir("/output"):
        targets.append("/output/entry.png")
    targets.append(os.path.join(os.getcwd(), "entry.png"))
    targets.append(os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "entry.png"))
    written = []
    for path in targets:
        try:
            with open(path, "wb") as f:
                f.write(data)
            written.append(path)
        except OSError:
            pass
    for path in written:
        print("wrote", path, len(data), "bytes")


if __name__ == "__main__":
    main()
