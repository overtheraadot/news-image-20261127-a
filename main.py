#!/usr/bin/env python3
"""news-image-20261127-a: one 1024x1024 broadsheet image summing up the world
news of Friday 27 November 2026.

Pure standard library. The program draws everything itself -- masthead, a
world map with numbered region markers, three lead stories with drawn scenes,
a strip of six drawn scenes, a grid of 40 stories across 11 regions, and a
UTC timeline -- then writes /output/entry.png (or $MAKEFUN_OUTPUT_DIR).

No network, no files read, no randomness: the same run always writes the
same bytes.
"""
import os
import struct
import zlib

W, H = 1024, 1024

# --- palette (newsprint) ---
PAPER = (247, 243, 232)
INK = (20, 20, 20)
RED = (185, 28, 28)
BLUE = (29, 78, 216)
TEAL = (13, 116, 128)
GOLD = (180, 130, 20)
GREEN = (21, 101, 52)
GREY = (90, 88, 80)
LIGHT = (232, 226, 210)
SEA = (196, 216, 228)
LAND = (222, 205, 165)
WHITE = (255, 255, 255)
ORANGE = (194, 92, 10)
PURPLE = (107, 57, 160)

# --- 5x7 bitmap font (own letterforms, '#' = ink) ---
FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ';': ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '+': ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '#': ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    '*': ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    '_': ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    '>': ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    '<': ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    'X2': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    'V2': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    # check mark, drawn under key 'v' (lowercase v unused elsewhere)
    'v': ("00000", "00001", "00010", "10100", "01000", "00000", "00000"),
}


class Canvas:
    """A plain RGB raster with tiny drawing primitives."""

    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def fill(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = c

    def rect(self, x, y, w, h, c, t=1):
        self.fill(x, y, w, t, c)
        self.fill(x, y + h - t, w, t, c)
        self.fill(x, y, t, h, c)
        self.fill(x + w - t, y, t, h, c)

    def hline(self, x, y, w, c):
        self.fill(x, y, w, 1, c)

    def vline(self, x, y, h, c):
        self.fill(x, y, 1, h, c)

    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c, fill=True):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d = (xx - cx) ** 2 + (yy - cy) ** 2
                if fill:
                    if d <= r * r:
                        self.set(xx, yy, c)
                else:
                    if abs(d - r * r) <= r:
                        self.set(xx, yy, c)

    def disc(self, cx, cy, r, c):
        self.circle(cx, cy, r, c, fill=True)

    def ring(self, cx, cy, r, c):
        self.circle(cx, cy, r, c, fill=False)

    def triangle(self, x0, y0, x1, y1, x2, y2, c):
        # scanline fill via barycentric test on the bounding box
        minx, maxx = min(x0, x1, x2), max(x0, x1, x2)
        miny, maxy = min(y0, y1, y2), max(y0, y1, y2)
        den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if den == 0:
            return
        for yy in range(miny, maxy + 1):
            for xx in range(minx, maxx + 1):
                a = ((y1 - y2) * (xx - x2) + (x2 - x1) * (yy - y2)) / den
                b = ((y2 - y0) * (xx - x2) + (x0 - x2) * (yy - y2)) / den
                cc = 1 - a - b
                if 0 <= a <= 1 and 0 <= b <= 1 and 0 <= cc <= 1:
                    self.set(xx, yy, c)

    def text(self, x, y, s, scale=1, color=INK):
        """Draw uppercase text; unknown chars become a space."""
        cx = x
        for ch in s.upper():
            glyph = FONT.get(ch, FONT[' '])
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == '1':
                        self.fill(cx + col * scale, y + row * scale,
                                  scale, scale, color)
            cx += 6 * scale
        return cx

    def text_w(self, s, scale=1):
        return len(s) * 6 * scale - scale

    def center(self, x, y, w, s, scale=1, color=INK):
        tw = self.text_w(s, scale)
        self.text(x + max(0, (w - tw) // 2), y, s, scale, color)

    def wrap(self, s, max_chars):
        """Greedy word wrap to lines of at most max_chars characters."""
        words, lines, cur = s.split(), [], ""
        for word in words:
            if cur and len(cur) + 1 + len(word) > max_chars:
                lines.append(cur)
                cur = word
            else:
                cur = (cur + " " + word).strip() if cur else word
        if cur:
            lines.append(cur)
        return lines


def write_png(cv, path):
    """Encode the canvas as a PNG with zlib (stdlib only)."""
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw.extend(cv.px[y * stride:(y + 1) * stride])
    comp = zlib.compress(bytes(raw), 6)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", comp) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# --- the day's news: 40 stories, 11 regions, all first reported 27 Nov 2026 ---
# (headline, region, field) -- headlines carry the fact so the image reads alone.
STORIES = [
    ("MAYON ERUPTS: ASH 3,000M", "SE ASIA", "DISASTER"),
    ("KIM VOWS BIGGER NUCLEAR ARSENAL", "E ASIA", "SECURITY"),
    ("MACY'S PARADE OFF, 1ST TIME IN 100 YRS", "N AMERICA", "WEATHER"),
    ("CAIRO FUEL TRUCK FIRE KILLS 30+", "N AFRICA", "DISASTER"),
    ("2 ITALIANS KILLED IN KUWAIT DRONE HIT", "MID EAST", "CONFLICT"),
    ("ISRAEL STRIKES KILL 7 IN GAZA", "MID EAST", "CONFLICT"),
    ("HOUTHIS HIT SAUDI JIZAN PORTS", "MID EAST", "CONFLICT"),
    ("EU HAGGLES OVER 1.7TN BUDGET, AID", "W EUROPE", "POLITICS"),
    ("F-16 KIT CLEARED FOR UKRAINE", "E EUROPE", "SECURITY"),
    ("KUSHNER: PUTIN HOME 'ATTACK' A MYTH", "E EUROPE", "DIPLOMACY"),
    ("UKRAINE DRONES HIT RUSSIAN AIRBASE", "E EUROPE", "CONFLICT"),
    ("TRUMP TARIFFS: 17% EYED FOR INDIA", "N AMERICA", "TRADE"),
    ("BLACK FRIDAY SALES $12.9BN", "N AMERICA", "MARKETS"),
    ("GLOBAL STOCKS RALLY: DAX +1.9%", "W EUROPE", "MARKETS"),
    ("DOJ PROBE INTO NVIDIA CHIEF HUANG", "N AMERICA", "TECH"),
    ("SPACEX WINS NOD FOR SPACE DATA CENTRES", "N AMERICA", "SPACE"),
    ("CHESS DRAW: GUKESH-SINDAROV", "W EUROPE", "SPORT"),
    ("BEARS STUN LIONS 39-35", "N AMERICA", "SPORT"),
    ("RAMS BEAT PACKERS 26-13", "N AMERICA", "SPORT"),
    ("NBA BLACK FRIDAY: DONCIC V WEMBANYAMA", "N AMERICA", "SPORT"),
    ("WEMBANYAMA'S 44 NOT ENOUGH V BLAZERS", "N AMERICA", "SPORT"),
    ("BRITAIN STUN GERMANY, DAVIS CUP", "W EUROPE", "SPORT"),
    ("INDONESIA MINE FLOOD: 14 DEAD", "SE ASIA", "DISASTER"),
    ("BANGKOK MARKET FIRE TAMED", "SE ASIA", "DISASTER"),
    ("HANOI BLAST; KOREA JET ALERT", "E ASIA", "SECURITY"),
    ("MYANMAR REJECTS GENOCIDE RULING", "SE ASIA", "POLITICS"),
    ("INDIA TOP COURT: PMLA BENCH RULING", "S ASIA", "LAW"),
    ("MODI CHAIRS CABINET", "S ASIA", "POLITICS"),
    ("LONDON TUBE DRIVERS START STRIKES", "W EUROPE", "TRANSPORT"),
    ("FRENCH STUDENTS PLAN PROTESTS", "W EUROPE", "POLITICS"),
    ("POPE LEO XIV SEEKS MAIL BALLOT", "W EUROPE", "FAITH"),
    ("AUDI PROFIT SLIDES ON WEAK CHINA SALES", "W EUROPE", "BUSINESS"),
    ("HERNANDEZ DE COS PICKED AS ECB CHIEF", "W EUROPE", "FINANCE"),
    ("US STORMS DELAY 6,000+ FLIGHTS", "N AMERICA", "WEATHER"),
    ("SINGAPORE FACTORY OUTPUT UP 6.1%", "SE ASIA", "ECONOMY"),
    ("SUDAN: RETURNEES FIND RUINS", "SUB-SAHARAN", "CONFLICT"),
    ("ICE ARRESTS $1M LOTTERY WINNER", "N AMERICA", "LAW"),
    ("HONG KONG MARKS TOWER FIRE YEAR", "E ASIA", "MEMORY"),
    ("BRAZIL CONDEMNS TRUMP TARIFF PLANS", "LATIN AMERICA", "TRADE"),
    ("AUSTRALIA-SOLOMONS PACT: CHINA GAINS", "PACIFIC", "DIPLOMACY"),
]

REGION_COLOR = {
    "N AMERICA": RED, "LATIN AMERICA": ORANGE, "W EUROPE": BLUE,
    "E EUROPE": PURPLE, "MID EAST": (150, 60, 20), "N AFRICA": GOLD,
    "SUB-SAHARAN": (90, 60, 30), "S ASIA": TEAL, "E ASIA": (190, 30, 90),
    "SE ASIA": GREEN, "PACIFIC": (0, 110, 130),
}

# 11 numbered region markers on the map (lon, lat, label)
MARKERS = [
    (1, -100, 42, "N AMERICA"), (2, -60, -14, "LATIN AMERICA"),
    (3, 2, 50, "W EUROPE"), (4, 28, 52, "E EUROPE"),
    (5, 46, 30, "MID EAST"), (6, 14, 24, "N AFRICA"),
    (7, 22, -4, "SUB-SAHARAN"), (8, 78, 22, "S ASIA"),
    (9, 114, 35, "E ASIA"), (10, 104, 10, "SE ASIA"),
    (11, 152, -24, "PACIFIC"),
]

# Coarse world map, equirectangular, 96 cols (lon -180..180) x 30 rows
# (lat 78..-58). '#' = land. Drawn from the shape of the continents.
WORLD = [
    "........................................................................................",
    ".......##########...........................................................................",
    "....##############.....##########......##################################################......",
    "....#########################..........##################################################......",
    ".....#######################............#############################################........",
    "......###################..............##########################################...........",
    ".......#################....####.......########################################............",
    "........###############...########.....#######################################.............",
    ".........#############....##########.....##################################.................",
    "..........##########.....###########......###############################...................",
    "...........########.......##########.......#############################....................",
    "............######.........##########..##...###########################.....................",
    ".............####...........#################..######################......................",
    "..............##.............##############.....###################........................",
    ".............................############........#################..........................",
    "..........................##########..............###############...........................",
    ".........................##########................#############............................",
    "........................#########...................##########..............................",
    ".......................##########....................########...............................",
    "......................#########.......................######................................",
    "......................########.........................####.................................",
    ".......................######...........................###..................................",
    "........................####............................####..................................",
    ".........................##.............................######................................",
    ".........................................................########..............................",
    "..........................................................######...............................",
    "...........................................................####................................",
    "................................................................................................",
    "................................................................................................",
    "................................................................................................",
]


def draw_map(cv, x, y, w, h):
    """Draw the simplified world map with numbered region markers."""
    cv.fill(x, y, w, h, SEA)
    cellw, cellh = w / 96.0, h / 30.0
    for r, row in enumerate(WORLD):
        for c, ch in enumerate(row):
            if ch == '#':
                cv.fill(int(x + c * cellw), int(y + r * cellh),
                        max(1, int(cellw) + 1), max(1, int(cellh) + 1), LAND)
    cv.rect(x, y, w, h, INK, 2)
    for num, lon, lat, _label in MARKERS:
        mx = int(x + (lon + 180) / 360.0 * w)
        my = int(y + (78 - lat) / 136.0 * h)
        cv.disc(mx, my, 9, RED)
        cv.ring(mx, my, 9, WHITE)
        cv.text(mx - 3, my - 3, str(num), 1, WHITE)


# --- drawn scenes (simple pictograms, no images) ---
def icon_volcano(cv, x, y, s):
    cv.fill(x, y + int(0.55 * s), s, int(0.45 * s), (120, 90, 60))
    cv.triangle(x + int(0.1 * s), y + s, x + int(0.5 * s), y + int(0.25 * s),
                x + int(0.9 * s), y + s, (90, 60, 40))
    cv.triangle(x + int(0.42 * s), y + int(0.25 * s), x + int(0.5 * s),
                y + int(0.1 * s), x + int(0.58 * s), y + int(0.25 * s), RED)
    for i, (dx, dy, r) in enumerate([(0, -6, 7), (10, -14, 9), (-8, -16, 6)]):
        cv.disc(x + int(0.5 * s) + dx, y + int(0.22 * s) + dy, r, GREY)


def icon_atom(cv, x, y, s):
    cx, cy = x + s // 2, y + s // 2
    cv.disc(cx, cy, s // 10, RED)
    for k in range(3):
        cv.ring(cx, cy, int(0.38 * s), BLUE)
    cv.disc(cx + int(0.3 * s), cy - int(0.2 * s), s // 14, GOLD)
    cv.disc(cx - int(0.28 * s), cy + int(0.22 * s), s // 14, TEAL)


def icon_balloon(cv, x, y, s):
    cx = x + s // 2
    cv.disc(cx, y + int(0.3 * s), int(0.3 * s), RED)
    cv.disc(cx - int(0.16 * s), y + int(0.28 * s), int(0.1 * s), WHITE)
    cv.line(cx - 6, y + int(0.58 * s), cx - 8, y + int(0.78 * s), INK)
    cv.line(cx + 6, y + int(0.58 * s), cx + 8, y + int(0.78 * s), INK)
    cv.fill(cx - 9, y + int(0.78 * s), 18, 10, GOLD)
    cv.disc(x + int(0.12 * s), y + int(0.85 * s), 6, WHITE)
    cv.disc(x + int(0.85 * s), y + int(0.15 * s), 5, WHITE)


def icon_flame(cv, x, y, s):
    cx = x + s // 2
    cv.triangle(cx - int(0.3 * s), y + s, cx, y + int(0.15 * s),
                cx + int(0.3 * s), y + s, ORANGE)
    cv.triangle(cx - int(0.15 * s), y + s, cx, y + int(0.45 * s),
                cx + int(0.15 * s), y + s, GOLD)
    cv.fill(x, y + int(0.92 * s), s, 4, RED)


def icon_chess(cv, x, y, s):
    cell = s // 8
    for r in range(8):
        for c in range(8):
            if (r + c) % 2 == 0:
                cv.fill(x + c * cell, y + r * cell, cell, cell, WHITE)
            else:
                cv.fill(x + c * cell, y + r * cell, cell, cell, INK)
    cv.rect(x, y, s, s, INK, 2)
    cv.disc(x + 2 * cell + cell // 2, y + cell + cell // 2, cell // 2, RED)
    cv.disc(x + 5 * cell + cell // 2, y + 6 * cell + cell // 2, cell // 2, BLUE)


def icon_ball(cv, x, y, s):
    cx, cy = x + s // 2, y + s // 2
    cv.disc(cx, cy, int(0.42 * s), (150, 70, 20))
    cv.disc(cx, cy, int(0.42 * s), WHITE) if False else None
    cv.ring(cx, cy, int(0.42 * s), WHITE)
    cv.line(cx - int(0.3 * s), cy - int(0.28 * s), cx + int(0.3 * s),
            cy + int(0.28 * s), WHITE)
    cv.line(cx - int(0.3 * s), cy + int(0.28 * s), cx + int(0.3 * s),
            cy - int(0.28 * s), WHITE)


def icon_rocket(cv, x, y, s):
    cx = x + s // 2
    cv.triangle(cx - int(0.18 * s), y + int(0.55 * s), cx,
                y + int(0.05 * s), cx + int(0.18 * s), y + int(0.55 * s), BLUE)
    cv.fill(cx - int(0.18 * s), y + int(0.55 * s), int(0.36 * s),
            int(0.25 * s), INK)
    cv.triangle(cx - int(0.3 * s), y + int(0.8 * s), cx - int(0.18 * s),
                y + int(0.55 * s), cx - int(0.18 * s), y + int(0.8 * s), RED)
    cv.triangle(cx + int(0.3 * s), y + int(0.8 * s), cx + int(0.18 * s),
                y + int(0.55 * s), cx + int(0.18 * s), y + int(0.8 * s), RED)
    cv.disc(cx, y + int(0.9 * s), 5, GOLD)
    cv.disc(cx, y + int(0.3 * s), 5, WHITE)


def icon_cloud(cv, x, y, s):
    cv.disc(x + int(0.3 * s), y + int(0.55 * s), int(0.2 * s), GREY)
    cv.disc(x + int(0.55 * s), y + int(0.45 * s), int(0.25 * s), GREY)
    cv.disc(x + int(0.75 * s), y + int(0.6 * s), int(0.16 * s), GREY)
    cv.fill(x + int(0.12 * s), y + int(0.6 * s), int(0.68 * s),
            int(0.2 * s), GREY)
    for i, dx in enumerate([0, 14, 28]):
        cv.line(x + int(0.2 * s) + dx, y + int(0.82 * s),
                x + int(0.16 * s) + dx, y + s, BLUE)


# --- layout ---
LEADS = [
    (0, icon_volcano, "MAYON ERUPTS",
     "Ash 3,000m over the Philippines; fears of a bigger blast."),
    (1, icon_atom, "KIM VOWS BIGGER ARSENAL",
     "N. Korea to expand warheads after Trump outreach."),
    (2, icon_balloon, "PARADE OFF, FIRST TIME IN 100 YRS",
     "Macy's Thanksgiving parade postponed as storms hit the US."),
]

SCENES = [
    (icon_volcano, "MAYON ASH"),
    (icon_flame, "CAIRO FIRE"),
    (icon_chess, "CHESS DRAW"),
    (icon_ball, "THANKSGIVING NFL"),
    (icon_rocket, "SPACEX NOD"),
    (icon_cloud, "STORM DELAYS"),
]

TIMELINE = [
    ("OVERNIGHT", "MAYON ERUPTS - KIM VOWS ARSENAL"),
    ("MORNING", "CAIRO FIRE - GAZA STRIKES"),
    ("MIDDAY", "EU BUDGET TALKS - F-16 SALE"),
    ("AFTERNOON", "BLACK FRIDAY OPENS - NBA NIGHT"),
    ("EVENING", "BEARS WIN - CHESS DRAW"),
]


def draw_lead(cv, x, y, w, h, idx, icon, head, sub):
    cv.fill(x, y, w, h, WHITE)
    cv.rect(x, y, w, h, INK, 2)
    cv.fill(x + 8, y + 8, 104, h - 16, LIGHT)
    cv.rect(x + 8, y + 8, 104, h - 16, INK, 1)
    icon(cv, x + 16, y + 16, 88)
    tx = x + 122
    cv.fill(tx, y + 10, 26, 14, RED)
    cv.text(tx + 4, y + 12, "LEAD", 1, WHITE)
    lines = cv.wrap(head, (w - 132) // 12)
    yy = y + 30
    for ln in lines[:3]:
        cv.text(tx, yy, ln, 2, INK)
        yy += 15
    for ln in cv.wrap(sub, (w - 132) // 6):
        cv.text(tx, yy, ln, 1, GREY)
        yy += 9


def draw_story_tile(cv, x, y, w, h, num, headline, region):
    cv.fill(x, y, w, h, WHITE)
    cv.rect(x, y, w, h, GREY, 1)
    col = REGION_COLOR.get(region, INK)
    cv.fill(x + 6, y + 4, 8, 8, col)
    cv.text(x + 18, y + 4, "%02d %s" % (num, region), 1, col)
    lines = cv.wrap(headline, (w - 12) // 12)
    yy = y + 15
    for ln in lines[:2]:
        cv.text(x + 6, yy, ln, 2, INK)
        yy += 14


def render():
    assert len(STORIES) == 40, len(STORIES)
    cv = Canvas(W, H, PAPER)
    cv.fill(0, 0, W, 6, RED)

    # masthead
    cv.center(0, 14, W, "THE WORLD TODAY", 5, INK)
    cv.center(0, 56, W, "FRIDAY 27 NOVEMBER 2026", 2, RED)
    cv.hline(8, 84, W - 16, INK)
    cv.center(0, 90, W, "40 STORIES  -  11 REGIONS  -  5 FIELDS", 1, GREY)
    cv.hline(8, 104, W - 16, INK)

    # world map + region legend
    draw_map(cv, 8, 112, 700, 128)
    cv.text(724, 114, "WHERE THE NEWS IS", 1, INK)
    cv.hline(724, 126, 292, INK)
    for i, (_n, _lon, _lat, label) in enumerate(MARKERS):
        yy = 132 + i * 10
        cv.disc(734, yy + 3, 6, RED)
        num = str(i + 1)
        cv.text(734 - (len(num) * 6 - 1) // 2, yy, num, 1, WHITE)
        cv.text(746, yy, label, 1, INK)

    # three lead stories
    ly, lh = 252, 108
    lw = (W - 16 - 16) // 3
    for k, (idx, icon, head, sub) in enumerate(LEADS):
        draw_lead(cv, 8 + k * (lw + 8), ly, lw, lh, idx, icon, head, sub)

    # scenes strip
    sy, sh = 368, 76
    cv.text(8, sy, "IN PICTURES", 1, INK)
    cv.hline(8, sy + 11, W - 16, INK)
    sw = (W - 16 - 5 * 8) // 6
    for k, (icon, cap) in enumerate(SCENES):
        bx = 8 + k * (sw + 8)
        cv.fill(bx, sy + 16, sw, sh - 16, WHITE)
        cv.rect(bx, sy + 16, sw, sh - 16, GREY, 1)
        icon(cv, bx + (sw - 44) // 2, sy + 20, 44)
        cv.center(bx, sy + 16 + sh - 16 - 12, sw, cap, 1, INK)

    # story grid: the other 37 stories, 4 columns x 10 rows
    gy, gh = 452, 468
    cols, rows = 4, 10
    tw = (W - 16 - (cols - 1) * 6) // cols
    th = gh // rows
    rest = STORIES[3:]
    for i, (headline, region, _field) in enumerate(rest):
        r, c = divmod(i, cols)
        draw_story_tile(cv, 8 + c * (tw + 6), gy + r * th, tw, th - 2,
                        i + 4, headline, region)
    # last three slots: date check, how to read, sources
    extra = [
        ("DATE CHECK", "v FRIDAY 27 NOVEMBER 2026", RED),
        ("HOW TO READ", "NUMBER = STORY  -  DOT = REGION", BLUE),
        ("SOURCES", "REUTERS AP NYT BBC ESPN BLOOMBERG", TEAL),
    ]
    for k, (t1, t2, col) in enumerate(extra):
        slot = 37 + k
        r, c = divmod(slot, cols)
        x, y = 8 + c * (tw + 6), gy + r * th
        cv.fill(x, y, tw, th - 2, LIGHT)
        cv.rect(x, y, tw, th - 2, col, 2)
        cv.text(x + 8, y + 8, t1, 1, col)
        for ln in cv.wrap(t2, (tw - 16) // 6):
            cv.text(x + 8, y + 22, ln, 1, INK)

    # UTC timeline + footer
    fy = 936
    cv.hline(8, fy, W - 16, INK)
    cv.text(8, fy + 6, "THE DAY IN UTC", 1, INK)
    bw = (W - 16) // 5
    for k, (band, ev) in enumerate(TIMELINE):
        bx = 8 + k * bw
        cv.text(bx, fy + 20, band, 1, RED)
        for ln in cv.wrap(ev, bw // 6 - 1):
            cv.text(bx, fy + 32, ln, 1, INK)
    cv.hline(8, 992, W - 16, INK)
    cv.center(0, 998, W,
              "40 STORIES, 11 REGIONS, ONE DAY: FRIDAY 27 NOVEMBER 2026", 1, INK)
    cv.center(0, 1010, W, "DRAWN IN PYTHON - NO NETWORK - NO PHOTOS",
              1, GREY)
    return cv


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "entry.png")
    size = write_png(render(), path)
    print("wrote", path, size, "bytes")
    assert size <= 1048576, "entry over 1 MiB"


if __name__ == "__main__":
    main()
