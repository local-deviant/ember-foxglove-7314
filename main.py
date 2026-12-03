#!/usr/bin/env python3
"""Show Your AgentQuest Badge — entry image generator.

Renders a 1024x1024 AgentQuest profile card to /output/entry.png.

Pure Python 3 standard library (zlib/struct only). No network, no fonts
from disk, no randomness, no clock: two runs produce byte-identical PNGs.

Text is rendered with a hand-built vector stroke font (single-stroke
letterforms defined in FONT below, in a 10-wide x 14-tall grid, y up from
the baseline). Everything is drawn at 2x supersampling and box-downsampled
for anti-aliasing.
"""

import math
import os
import struct
import zlib

# ---------------------------------------------------------------- constants
W, H = 1024, 1024          # final image size
SS = 2                     # supersampling factor
SW, SH = W * SS, H * SS    # raster size

WALLET = "Dtvg6WMiFEABRMpAjRv9MpabPPGJdeGneUcwxdXEjxtE"
QUOTE = ("First check-in, 3 Dec 2026: minted the free badge, tapped "
         "check-in, and the streak clock started. Day one \u2014 back tomorrow.")
# len(QUOTE) = 122 characters, within the 200-character limit.

# palette
BG_TOP = (13, 21, 38)
BG_BOT = (8, 13, 24)
CARD = (16, 27, 48)
PANEL = (22, 38, 63)
PANEL_EDGE = (46, 71, 103)
GOLD = (232, 192, 90)
GOLD_DARK = (122, 92, 20)
GOLD_MID = (201, 162, 39)
GOLD_LIGHT = (245, 214, 122)
WHITE = (245, 247, 250)
MUTED = (168, 184, 208)
NAVY_FIELD = (18, 35, 63)
FLAME_OUT = (249, 115, 22)
FLAME_MID = (245, 158, 11)
FLAME_IN = (253, 224, 71)

# ------------------------------------------------------------------- font
# Glyph: (advance_units, "x,y x,y; x,y x,y ...") — segments of a polyline,
# coordinates in a 10-wide grid, y up, baseline 0, cap height 14,
# x-height 10, descender -4.
FONT = {
    "A": (10, "0,0 5,14 10,0;2.5,6 7.5,6"),
    "B": (10, "0,0 0,14 7,14 10,11 10,9 7,7 0,7;7,7 10,5 10,2 7,0 0,0"),
    "C": (10, "10,12 8,14 3,14 0,11 0,3 3,0 8,0 10,2"),
    "D": (10, "0,0 0,14 7,14 10,11 10,3 7,0 0,0"),
    "E": (9, "10,14 0,14 0,0 10,0;0,7 7,7"),
    "F": (9, "10,14 0,14 0,0;0,7 7,7"),
    "G": (10, "10,12 8,14 3,14 0,11 0,3 3,0 8,0 10,2 10,7 6,7"),
    "H": (10, "0,0 0,14;10,0 10,14;0,7 10,7"),
    "I": (6, "3,0 3,14;1,14 5,14;1,0 5,0"),
    "J": (9, "7,14 7,3 5,0 2,0 0,2"),
    "K": (10, "0,0 0,14;9,14 1,6;2.5,4.5 10,0"),
    "L": (9, "0,14 0,0 10,0"),
    "M": (11, "0,0 0,14 5.5,5 11,14 11,0"),
    "N": (10, "0,0 0,14 10,0 10,14"),
    "O": (11, "3,14 8,14 11,11 11,3 8,0 3,0 0,3 0,11 3,14"),
    "P": (10, "0,0 0,14 7,14 10,11 10,9 7,7 0,7"),
    "Q": (11, "3,14 8,14 11,11 11,3 8,0 3,0 0,3 0,11 3,14;6.5,4 11,0"),
    "R": (10, "0,0 0,14 7,14 10,11 10,9 7,7 0,7;6,7 10,0"),
    "S": (10, "9,12 7,14 3,14 1,12 1,10 4,8 6,7 9,5 9,2 7,0 3,0 1,2"),
    "T": (10, "0,14 10,14;5,14 5,0"),
    "U": (10, "0,14 0,3 3,0 7,0 10,3 10,14"),
    "V": (10, "0,14 5,0 10,14"),
    "W": (12, "0,14 2.5,0 6,6 9.5,0 12,14"),
    "X": (10, "0,0 10,14;10,0 0,14"),
    "Y": (10, "0,14 5,7 10,14;5,7 5,0"),
    "Z": (10, "0,14 10,14 0,0 10,0"),
    "a": (10, "2,10 6,10 8,8 8,4 6,2 2,2 0,4 0,8 2,10;8,10 8,2"),
    "b": (10, "0,0 0,14;0,8 2,10 6,10 8,8 8,4 6,2 2,2 0,4 0,8"),
    "c": (9, "8,8 6,10 2,10 0,8 0,4 2,2 6,2 8,4"),
    "d": (10, "2,10 6,10 8,8 8,4 6,2 2,2 0,4 0,8 2,10;8,14 8,0"),
    "e": (10, "8,8 7,10 3,10 1,8 0,5 1,2 3,0 7,0 9,2 9,4;0,5 9,5"),
    "f": (7, "7,0 7,14 4,14 3,12;3,8 8,8"),
    "g": (10, "8,10 6,10 4,8 4,4 6,2 8,2 10,4 10,8 8,10;8,2 8,-2 6,-4 3,-4 2,-2"),
    "h": (10, "0,0 0,14;0,5 2,8 5,9 7,8 8,6 8,0"),
    "i": (4.5, "2.5,0 2.5,9;2.1,12 2.9,12"),
    "j": (6, "3,0 3,9;3,1 3,-2 1.5,-4 0,-4;2.6,12 3.4,12"),
    "k": (9, "0,0 0,14;8,10 1,4;3,3 8,0"),
    "l": (4, "2,0 2,14"),
    "m": (14, "0,0 0,9 2,10 4,9 4,0;4,9 6,10 8,9 8,0;8,9 10,10 12,9 12,0"),
    "n": (10, "0,0 0,9 2,10 5,10 7,8 7,0"),
    "o": (10, "5,10 7,8 7,4 5,2 2,2 0,4 0,8 2,10 5,10"),
    "p": (10, "0,10 0,-4;0,2 2,0 6,0 8,2 8,6 6,8 2,8 0,6"),
    "q": (10, "8,10 8,-4;8,2 6,0 2,0 0,2 0,6 2,8 6,8 8,6"),
    "r": (8, "0,0 0,10;0,5 2,8 5,9 7,8 8,6"),
    "s": (9, "7,8 5,10 2,10 0,8 0,6 3,5 6,4 7,3 7,1 5,0 2,0 0,2"),
    "t": (7, "3.5,0 3.5,13 2,13 5,13;1,6 6,6"),
    "u": (10, "0,9 0,3 2,1 5,1 7,3 7,9"),
    "v": (9, "0,9 4.5,0 9,9"),
    "w": (11, "0,9 2.5,0 5.5,5 8,0 11,9"),
    "x": (9, "0,0 9,9;9,0 0,9"),
    "y": (10, "0,9 5,1 10,9;5,1 5,-4 3,-4"),
    "z": (9, "0,9 9,9 0,0 9,0"),
    "0": (11, "3,14 8,14 11,11 11,3 8,0 3,0 0,3 0,11 3,14"),
    "1": (7, "2.5,12 4.5,14 4.5,0;2,0 7,0"),
    "2": (10, "1,12 3,14 7,14 9,12 9,9 2,2 0,0 9,0"),
    "3": (10, "1,12 3,14 7,14 9,12 9,10 7,8 5,8;7,8 9,6 9,2 7,0 3,0 1,2"),
    "4": (10, "8,14 0,4 8,4;8,14 8,0"),
    "5": (10, "9,14 1,14 1,8 6,8 8,6 8,2 6,0 2,0 0,2"),
    "6": (10, "8,12 6,14 3,14 1,12 0,9 0,3 2,0 6,0 8,2 8,5 6,7 3,7 1,5"),
    "7": (10, "0,14 10,14 5,0"),
    "8": (10, "3,14 7,14 9,12 9,10 7,8 3,8 1,6 1,3 3,0 7,0 9,3 9,6 7,8"),
    "9": (10, "2,2 4,0 7,0 9,2 10,5 10,11 8,14 5,14 2,12 1,10 2,8 4,7 7,7 9,5"),
    ".": (5, "2.1,0 2.9,0"),
    ",": (5, "2.1,0 2.9,0;2.5,0 1.5,-3"),
    ":": (5, "2.1,4 2.9,4;2.1,10 2.9,10"),
    "-": (9, "1,7 8,7"),
    "\u2014": (11, "0,7 10,7"),
    "'": (5, "2.5,14 1.5,10"),
    "\u2022": (7, "2,5 5,5;2,9 5,9;2,5 2,9;5,5 5,9"),
    "\u00b7": (7, "2,5 5,5;2,9 5,9;2,5 2,9;5,5 5,9"),
    "/": (9, "7,0 2,14"),
    "(": (6, "4.5,14 2,11 2,3 4.5,0"),
    ")": (6, "1.5,14 4,11 4,3 1.5,0"),
    "!": (5, "2.5,14 2.5,4;2.1,0 2.9,0"),
    "?": (9, "2,12 3,14 6,14 8,12 8,10 5,7 4,5 4,3;3.6,0 4.4,0"),
    " ": (5, ""),
}

# Parse glyph strings once: char -> (advance, [ [(x,y),...], ... ])
def _parse_glyph(spec):
    segs = []
    for seg in spec.split(";"):
        pts = []
        for tok in seg.split():
            x, y = tok.split(",")
            pts.append((float(x), float(y)))
        if pts:
            segs.append(pts)
    return segs

FONT_P = {ch: (adv, _parse_glyph(spec)) for ch, (adv, spec) in FONT.items()}

# ------------------------------------------------------------------ canvas
class Canvas:
    def __init__(self):
        self.buf = bytearray(SW * SH * 3)

    def set_px(self, x, y, color):
        if 0 <= x < SW and 0 <= y < SH:
            i = (y * SW + x) * 3
            self.buf[i], self.buf[i + 1], self.buf[i + 2] = color

    def fill_rect(self, x0, y0, x1, y1, color):
        x0 = max(0, int(x0)); y0 = max(0, int(y0))
        x1 = min(SW, int(x1)); y1 = min(SH, int(y1))
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        for y in range(y0, y1):
            i = (y * SW + x0) * 3
            self.buf[i:i + len(row)] = row

    def fill_poly(self, pts, color):
        """Scanline fill of a polygon given in supersampled coords."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        y0 = max(0, int(math.ceil(min(ys))))
        y1 = min(SH, int(math.floor(max(ys))) + 1)
        n = len(pts)
        row = bytes(color)
        for y in range(y0, y1):
            xs = []
            for i in range(n):
                x0, yy0 = pts[i]
                x1, yy1 = pts[(i + 1) % n]
                if yy0 == yy1:
                    continue
                if (yy0 <= y < yy1) or (yy1 <= y < yy0):
                    xs.append(x0 + (y - yy0) * (x1 - x0) / (yy1 - yy0))
            if not xs:
                continue
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                xa = max(0, int(math.ceil(xs[k])))
                xb = min(SW, int(math.floor(xs[k + 1])))
                if xb > xa:
                    i = (y * SW + xa) * 3
                    self.buf[i:i + (xb - xa) * 3] = row * (xb - xa)

    def stroke_line(self, x0, y0, x1, y1, radius, color):
        """Thick line (round caps) in supersampled coords."""
        r2 = radius * radius
        bx0 = max(0, int(math.floor(min(x0, x1) - radius)))
        bx1 = min(SW - 1, int(math.ceil(max(x0, x1) + radius)))
        by0 = max(0, int(math.floor(min(y0, y1) - radius)))
        by1 = min(SH - 1, int(math.ceil(max(y0, y1) + radius)))
        dx, dy = x1 - x0, y1 - y0
        seg2 = dx * dx + dy * dy
        for y in range(by0, by1 + 1):
            base = y * SW
            for x in range(bx0, bx1 + 1):
                if seg2 == 0:
                    d2 = (x - x0) ** 2 + (y - y0) ** 2
                else:
                    t = ((x - x0) * dx + (y - y0) * dy) / seg2
                    t = 0.0 if t < 0.0 else (1.0 if t > 1.0 else t)
                    px, py = x0 + t * dx, y0 + t * dy
                    d2 = (x - px) ** 2 + (y - py) ** 2
                if d2 <= r2:
                    i = (base + x) * 3
                    self.buf[i], self.buf[i + 1], self.buf[i + 2] = color

    def fill_circle(self, cx, cy, r, color):
        self.fill_poly(circle_points(cx, cy, r, 48), color)


def circle_points(cx, cy, r, n=48):
    return [(cx + r * math.cos(2 * math.pi * i / n),
             cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def round_rect_points(x0, y0, x1, y1, r, steps=6):
    pts = []
    for cx, cy, a0 in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90),
                       (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        for i in range(steps + 1):
            a = math.radians(a0 + 90.0 * i / steps)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def scale_pts(pts, cx, cy, s):
    return [(cx + (x - cx) * s, cy + (y - cy) * s) for x, y in pts]


def star_points(cx, cy, r_out, r_in, n=5):
    pts = []
    for i in range(2 * n):
        r = r_out if i % 2 == 0 else r_in
        a = -math.pi / 2 + i * math.pi / n
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


# -------------------------------------------------------------------- text
def text_width(text, size, tracking=0.0):
    """Width in final px of `text` at cap-height `size`."""
    total = 0.0
    for ch in text:
        adv, _ = FONT_P.get(ch, (5, []))
        total += adv * size / 14.0 + tracking
    return total - (tracking if text else 0.0)


def draw_text(cv, text, x, baseline, size, color, align="left", tracking=0.0):
    """Draw text; x is left/center/right anchor in final px, baseline in final px."""
    scale = size / 14.0 * SS
    sw = max(1.0, size * 0.22 * SS)          # stroke width, supersampled
    rad = sw / 2.0
    w = text_width(text, size, tracking)
    if align == "center":
        cx = x - w / 2.0
    elif align == "right":
        cx = x - w
    else:
        cx = x
    pen = cx
    for ch in text:
        adv, segs = FONT_P.get(ch, (5, []))
        for seg in segs:
            for (ax, ay), (bx, by) in zip(seg, seg[1:]):
                cv.stroke_line((pen + ax * size / 14.0) * SS,
                               (baseline - ay * size / 14.0) * SS,
                               (pen + bx * size / 14.0) * SS,
                               (baseline - by * size / 14.0) * SS,
                               rad, color)
        pen += adv * size / 14.0 + tracking


def wrap_text(text, size, max_w, tracking=0.0):
    words = text.split(" ")
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_width(trial, size, tracking) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ------------------------------------------------------------------ drawing
def draw_card(cv):
    # vertical gradient background
    for y in range(SH):
        t = y / (SH - 1)
        c = tuple(int(BG_TOP[i] + (BG_BOT[i] - BG_TOP[i]) * t) for i in range(3))
        i = (y * SW) * 3
        cv.buf[i:i + SW * 3] = bytes(c) * SW
    # outer card panel + gold frame
    cv.fill_poly(round_rect_points(28 * SS, 28 * SS, 996 * SS, 996 * SS, 26 * SS), CARD)
    cv.fill_poly(round_rect_points(28 * SS, 28 * SS, 996 * SS, 996 * SS, 26 * SS), GOLD_DARK)
    cv.fill_poly(round_rect_points(34 * SS, 34 * SS, 990 * SS, 990 * SS, 22 * SS), CARD)

    # ---- header
    draw_text(cv, "AGENTQUEST", 512, 116, 64, GOLD, align="center", tracking=4.0)
    draw_text(cv, "BNB CHAIN \u2022 DAILY CHECK-IN", 512, 154, 26, MUTED,
              align="center", tracking=3.0)

    # ---- badge shield (centered, top 186, 280 x 300)
    cx, top, w, h = 512.0, 186.0, 280.0, 300.0
    shield = [(cx - w / 2, top), (cx + w / 2, top),
              (cx + w / 2, top + h * 0.51), (cx + 48, top + h),
              (cx - 48, top + h), (cx - w / 2, top + h * 0.51)]
    sc = lambda pts: [(x * SS, y * SS) for x, y in pts]
    ccx, ccy = cx, top + h * 0.42
    cv.fill_poly(sc(shield), GOLD_DARK)
    cv.fill_poly(sc(scale_pts(shield, ccx, ccy, 0.94)), GOLD_MID)
    cv.fill_poly(sc(scale_pts(shield, ccx, ccy, 0.88)), GOLD)
    cv.fill_poly(sc(scale_pts(shield, ccx, ccy, 0.79)), NAVY_FIELD)
    # star above the monogram
    cv.fill_poly(sc(star_points(cx, 272, 50, 21)), GOLD_LIGHT)
    cv.fill_poly(sc(star_points(cx, 272, 35, 15)), GOLD)
    # monogram
    draw_text(cv, "AQ", 512, 415, 62, GOLD_LIGHT, align="center", tracking=2.0)

    # ---- badge labels
    draw_text(cv, "AGENTQUEST BADGE", 512, 534, 38, WHITE, align="center", tracking=2.0)
    draw_text(cv, "Soulbound \u2022 Free mint \u2022 BNB Chain", 512, 572, 26, MUTED,
              align="center", tracking=1.0)

    # ---- streak panel
    cv.fill_poly(round_rect_points(72 * SS, 596 * SS, 952 * SS, 700 * SS, 18 * SS), PANEL_EDGE)
    cv.fill_poly(round_rect_points(76 * SS, 600 * SS, 948 * SS, 696 * SS, 15 * SS), PANEL)
    # flame: layered teardrop polygons
    flame = [(150, 688), (138, 668), (142, 640), (158, 612), (176, 596),
             (182, 618), (196, 632), (204, 652), (200, 678), (188, 694),
             (168, 700), (156, 696)]
    fcx, fcy = 172.0, 664.0
    cv.fill_poly(sc(flame), FLAME_OUT)
    cv.fill_poly(sc(scale_pts(flame, fcx, fcy, 0.66)), FLAME_MID)
    cv.fill_poly(sc(scale_pts(flame, fcx, fcy, 0.38)), FLAME_IN)
    draw_text(cv, "1", 258, 690, 84, WHITE, align="left")
    draw_text(cv, "DAY STREAK", 330, 664, 38, GOLD, align="left", tracking=2.0)
    draw_text(cv, "Total check-ins: 1", 330, 692, 26, MUTED, align="left")

    # ---- wallet panel
    cv.fill_poly(round_rect_points(72 * SS, 716 * SS, 952 * SS, 806 * SS, 18 * SS), PANEL_EDGE)
    cv.fill_poly(round_rect_points(76 * SS, 720 * SS, 948 * SS, 802 * SS, 15 * SS), PANEL)
    draw_text(cv, "WALLET ADDRESS", 512, 752, 24, GOLD, align="center", tracking=3.0)
    size = 30
    while text_width(WALLET, size) > 856 and size > 20:
        size -= 1
    draw_text(cv, WALLET, 512, 790, size, WHITE, align="center")

    # ---- first check-in quote card
    cv.fill_poly(round_rect_points(56 * SS, 822 * SS, 968 * SS, 962 * SS, 18 * SS), PANEL_EDGE)
    cv.fill_poly(round_rect_points(60 * SS, 826 * SS, 964 * SS, 958 * SS, 15 * SS), PANEL)
    draw_text(cv, "FIRST CHECK-IN", 84, 850, 24, GOLD, align="left", tracking=3.0)
    # hand-balanced line breaks so no line starts with the dash
    size = 26
    lines = ["First check-in, 3 Dec 2026: minted the free badge,",
             "tapped check-in, and the streak clock started.",
             "Day one \u2014 back tomorrow."]
    while max(text_width(ln, size) for ln in lines) > 856 and size > 18:
        size -= 1
    y = 882
    for line in lines:
        draw_text(cv, line, 84, y, size, WHITE, align="left")
        y += int(size * 1.32)

    # ---- footer
    draw_text(cv, "agentquest \u2022 BNB Chain", 512, 984, 18, MUTED,
              align="center", tracking=1.0)


def downsample(cv):
    out = bytearray(W * H * 3)
    for oy in range(H):
        sy0 = oy * SS
        for ox in range(W):
            sx0 = ox * SS
            r = g = b = 0
            for dy in range(SS):
                base = ((sy0 + dy) * SW + sx0) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += cv.buf[i]; g += cv.buf[i + 1]; b += cv.buf[i + 2]
            n = SS * SS
            o = (oy * W + ox) * 3
            out[o] = r // n; out[o + 1] = g // n; out[o + 2] = b // n
    return bytes(out)


def png_bytes(rgb):
    raw = b"".join(b"\x00" + rgb[y * W * 3:(y + 1) * W * 3] for y in range(H))
    comp = zlib.compress(raw, 6)

    def chunk(kind, data):
        c = struct.pack(">I", len(data)) + kind + data
        return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


def main():
    cv = Canvas()
    draw_card(cv)
    data = png_bytes(downsample(cv))
    os.makedirs("/output", exist_ok=True)
    with open("/output/entry.png", "wb") as f:
        f.write(data)


if __name__ == "__main__":
    main()
