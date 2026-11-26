#!/usr/bin/env python3
"""Sum up the world's news of Thursday 26 November 2026 in one image.

A Python 3.13 standard-library-only program. It draws a one-page
newspaper front page -- masthead, the day's date, three hero stories,
twelve smaller panels, a numbered list of the day's remaining stories,
a world map with the stories pinned, and a date-check footer -- and
writes it to /output/entry.png (or $MAKEFUN_OUTPUT_DIR/entry.png).

Everything is drawn from scratch in this file: a hand-made 5x7 pixel
font, a tiny raster canvas, flat vector scenes for each story, and a
minimal PNG encoder. No network, no randomness, no time: two runs
write byte-identical files.

Stories were gathered from the morning wires of 26 November 2026
(AP, BBC, Reuters, NASA, the Bank of Korea calendar, the European
Council programme) and are listed with their sources in NEWS.md.
Only events that happened, or were first reported, on Thursday
26 November 2026 in some time zone are counted as the day's news;
bigger stories that belong to earlier days are named in the footer
under DATE CHECK instead of being passed off as today's.
"""

import os
import struct
import sys
import zlib

# ---------------------------------------------------------------- font
# Hand-made 5x7 pixel font. Each glyph is 7 rows of 5 bits, written as
# seven 5-character strings of '0' and '1', top row first. Drawn at
# scale 1 a glyph is 5 px wide and 7 px tall; characters advance 6 px.
FONT = {
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '"': ("01010", "01010", "01010", "00000", "00000", "00000", "00000"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "$": ("00100", "01111", "10101", "01110", "00101", "11110", "00100"),
    "%": ("11000", "11010", "00010", "00100", "01000", "10110", "00011"),
    "&": ("01110", "10001", "10010", "01010", "10101", "10010", "01101"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "(": ("00011", "00100", "01000", "01000", "01000", "00100", "00011"),
    ")": ("11000", "00100", "00010", "00010", "00010", "00100", "11000"),
    "*": ("00000", "01010", "00100", "11111", "00100", "01010", "00000"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    ",": ("00000", "00000", "00000", "00000", "00100", "00100", "01000"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00010", "00100", "00100", "00100"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "01100", "01000"),
    "<": ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    ">": ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    "?": ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    "@": ("01110", "10001", "10111", "10101", "10100", "10000", "01110"),
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01110"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "11001", "10101", "10011", "10011", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "[": ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    "\\": ("10000", "01000", "01000", "00100", "00100", "00010", "00001"),
    "]": ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
    "^": ("00100", "01010", "00000", "00000", "00000", "00000", "00000"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "`": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "a": ("00000", "00000", "01111", "00001", "01111", "10001", "01110"),
    "b": ("10000", "10000", "11110", "10001", "10001", "10001", "11110"),
    "c": ("00000", "00000", "01110", "10000", "10000", "10001", "01110"),
    "d": ("00001", "00001", "01111", "10001", "10001", "10001", "01111"),
    "e": ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    "f": ("00110", "01001", "01000", "11100", "01000", "01000", "01000"),
    "g": ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    "h": ("10000", "10000", "11110", "10001", "10001", "10001", "10001"),
    "i": ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    "j": ("00001", "00000", "00110", "00010", "00010", "00010", "01100"),
    "k": ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    "l": ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    "m": ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    "n": ("00000", "00000", "11110", "10001", "10001", "10001", "10001"),
    "o": ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    "p": ("00000", "11110", "10001", "10001", "11110", "10000", "10000"),
    "q": ("00000", "01111", "10001", "10001", "01111", "00001", "00001"),
    "r": ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    "s": ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    "t": ("01000", "01000", "11100", "01000", "01000", "01000", "00110"),
    "u": ("00000", "00000", "10001", "10001", "10001", "10001", "01110"),
    "v": ("00000", "00000", "10001", "10001", "10001", "01010", "00100"),
    "w": ("00000", "00000", "10001", "10101", "10101", "10101", "01010"),
    "x": ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
    "y": ("00000", "10001", "10001", "10001", "01111", "00001", "01110"),
    "z": ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
    "{": ("00011", "00100", "00100", "01100", "00100", "00100", "00011"),
    "|": ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
    "}": ("11000", "00100", "00100", "00110", "00100", "00100", "11000"),
    "~": ("00000", "00000", "00101", "01010", "00000", "00000", "00000"),
    "\u00b7": ("00000", "00000", "00000", "01100", "00000", "00000", "00000"),
    "\u2014": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
}

# ------------------------------------------------------------- palette
PAPER = (247, 243, 232)   # warm newsprint cream
INK = (22, 22, 26)        # near-black type
RED = (178, 34, 34)       # headline accent
NAVY = (16, 28, 52)       # masthead bar
BLUE = (30, 70, 130)
TEAL = (0, 108, 108)
ORANGE = (210, 108, 18)
GOLD = (172, 128, 16)
GREEN = (44, 118, 58)
PURPLE = (118, 60, 146)
ROSE = (186, 58, 88)
STEEL = (18, 106, 148)
GRAY = (112, 110, 102)
LIGHT = (233, 229, 218)   # panel tint
MID = (214, 209, 196)     # hairlines
CREAM = (250, 247, 240)
WHITE = (255, 255, 255)
SKY = (158, 196, 222)
DUSK = (52, 68, 96)

# Region colours, used for chips, kickers and map dots.
REGION_COLOR = {
    "N. AMERICA": RED,
    "LATIN AMERICA": ORANGE,
    "EUROPE": BLUE,
    "MIDDLE EAST": TEAL,
    "N. AFRICA": GOLD,
    "AFRICA": GREEN,
    "SOUTH ASIA": PURPLE,
    "EAST ASIA": ROSE,
    "OCEANIA": STEEL,
    "GLOBAL": GRAY,
}

W, H = 1024, 1024


# ------------------------------------------------------------ PNG out
def write_png(path, width, height, rgb):
    """Write a plain RGB PNG. Deterministic: fixed filter and level."""
    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    data = zlib.compress(bytes(raw), 9)

    def chunk(kind, payload):
        out = struct.pack(">I", len(payload)) + kind + payload
        out += struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    blob = b"\x89PNG\r\n\x1a\n"
    blob += chunk(b"IHDR", ihdr)
    blob += chunk(b"IDAT", data)
    blob += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(blob)


# -------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, width, height, bg):
        self.w = width
        self.h = height
        self.px = bytearray(bg) * (width * height)

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x, y, w, h, color):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + (x1 - x0) * 3] = bytes(color) * (x1 - x0)

    def frame(self, x, y, w, h, color, t=1):
        self.rect(x, y, w, t, color)
        self.rect(x, y + h - t, w, t, color)
        self.rect(x, y, t, h, color)
        self.rect(x + w - t, y, t, h, color)

    def hline(self, x, y, w, color, t=1):
        self.rect(x, y, w, t, color)

    def vline(self, x, y, h, color, t=1):
        self.rect(x, y, t, h, color)

    def line(self, x0, y0, x1, y1, color):
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, color)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, color)

    def ring(self, cx, cy, r, color, t=1):
        for yy in range(cy - r - t, cy + r + t + 1):
            for xx in range(cx - r - t, cx + r + t + 1):
                d2 = (xx - cx) ** 2 + (yy - cy) ** 2
                if (r - t) ** 2 < d2 <= (r + t) ** 2:
                    self.set(xx, yy, color)

    def poly(self, pts, color):
        """Fill a polygon with a scanline fill."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if y0 == y1:
                    continue
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                self.rect(int(round(xs[j])), y,
                          max(1, int(round(xs[j + 1])) - int(round(xs[j]))),
                          1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for yy in range(cy - ry, cy + ry + 1):
            for xx in range(cx - rx, cx + rx + 1):
                if ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0:
                    self.set(xx, yy, color)


# ------------------------------------------------------------ text
def glyph_for(ch):
    return FONT.get(ch, FONT["?"])


def text_width(text, scale):
    return len(text) * 6 * scale


def draw_text(cv, x, y, text, scale, color, bold=False):
    """Draw text at (x, y); returns the x just past the last glyph."""
    cx = x
    for ch in text:
        g = glyph_for(ch)
        for row in range(7):
            bits = g[row]
            for col in range(5):
                if bits[col] == "1":
                    cv.rect(cx + col * scale, y + row * scale,
                            scale, scale, color)
                    if bold:
                        cv.rect(cx + col * scale + 1, y + row * scale,
                                scale, scale, color)
        cx += 6 * scale
    return cx


def draw_text_center(cv, cx, y, text, scale, color, bold=False):
    x = cx - text_width(text, scale) // 2
    return draw_text(cv, x, y, text, scale, color, bold)


def wrap_text(text, max_w, scale):
    """Greedy word wrap; returns a list of lines that fit max_w."""
    words = text.split(" ")
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_width(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def fit_scale(text, max_w, start):
    """Largest scale <= start at which text fits max_w."""
    s = start
    while s > 1 and text_width(text, s) > max_w:
        s -= 1
    return s

# ------------------------------------------------------------ stories
# Every story below happened, or was first reported, on Thursday
# 26 November 2026 in some time zone. Sources are listed in NEWS.md.
# Fields: n = story number (matches the map dots), city, region,
# field, kicker line, headline, body, scene = vector drawing key,
# lon/lat for the map, why = "why it matters" (heroes only).
PANELS = [
    dict(n=1, city="CAIRO, EGYPT", region="N. AFRICA", field="DISASTER",
         kicker="31 DEAD",
         head="Tanker fire kills 31 on Cairo ring road",
         body=("A fuel tanker overturned above a tunnel in "
               "Al-Warraq, Giza, and burst into flames, charring "
               "27 vehicles. 21 hurt; DNA tests will name "
               "the dead."),
         why="Egypt's worst road crash this year",
         scene="fire", lon=31.2, lat=30.0, hero=True),
    dict(n=2, city="MIDDLETOWN, IOWA", region="N. AMERICA", field="USA",
         kicker="9,500 LB BLOWN UP",
         head="Army blows up stockpile of unstable explosive",
         body=("The Army blew up 68 drums of degraded lead azide, "
               "9,500 lb, at the Iowa ammunition plant. Smoke rose "
               "hundreds of feet; lead dust may drift 100 miles."),
         why="It ends a court fight over disposal",
         scene="blast", lon=-91.3, lat=40.8, hero=True),
    dict(n=3, city="PITTSBURGH", region="N. AMERICA", field="SPORT",
         kicker="4-TIME MVP CUT",
         head="Steelers cut Rodgers after blast at coach",
         body=("Pittsburgh released Aaron Rodgers, 42, hours after "
               "he ripped coach Mike McCarthy on TV. Benched for "
               "Mason Rudolph, he said: \"That ship has sailed.\""),
         why="He may have played his last game",
         scene="football", lon=-80.0, lat=40.4, hero=True),
    dict(n=4, city="WASHINGTON", region="N. AMERICA", field="TECH",
         kicker="NO PARDON NEEDED",
         head="Vance: Huang will not need a pardon",
         body=("VP JD Vance played down a pardon for Nvidia chief "
               "Jensen Huang. He testifies to Congress next week."),
         scene="capitol", lon=-77.0, lat=38.9),
    dict(n=5, city="BRUSSELS", region="EUROPE", field="POLITICS",
         kicker="SUMMIT 26-27 NOV",
         head="EU leaders meet on budget and Ukraine cash",
         body=("EU leaders open a special summit in Brussels on "
               "the next budget and Ukraine funding for 2027."),
         scene="stars", lon=4.4, lat=50.8),
    dict(n=6, city="TALLINN", region="EUROPE", field="DIPLOMACY",
         kicker="BORDER ROW",
         head="Russia warns Estonia over border closures",
         body=("Moscow said Estonia is \"on the verge of triggering "
               "open war\" over planned border closures."),
         scene="fence", lon=24.7, lat=59.4),
    dict(n=7, city="KYIV", region="EUROPE", field="WAR",
         kicker="5 JETS HIT",
         head="Ukraine says it hit five Russian jets",
         body=("Ukraine said it hit five Russian military jets in "
               "an airfield strike."),
         scene="jets", lon=30.5, lat=50.4),
    dict(n=8, city="DUBAI", region="MIDDLE EAST", field="TECH",
         kicker="DAY TWO",
         head="Dubai start-up summit enters second day",
         body=("The start-up summit continues with workshops for "
               "founders and investors in Dubai."),
         scene="skyline", lon=55.3, lat=25.2),
    dict(n=9, city="NEW YORK", region="N. AMERICA", field="CULTURE",
         kicker="WINERY FIGHT ENDS",
         head="Jolie and Pitt settle winery legal battle",
         body=("Angelina Jolie and Brad Pitt settled their long "
               "legal fight over French winery Chateau Miraval."),
         scene="vineyard", lon=-74.0, lat=40.7),
    dict(n=10, city="WASHINGTON", region="N. AMERICA", field="JUSTICE",
         kicker="NVIDIA PROBE",
         head="Attorney general dodges Nvidia questions",
         body=("The US attorney general dodged questions about "
               "the Nvidia investigation."),
         scene="court", lon=-77.0, lat=38.9),
    dict(n=11, city="WASHINGTON", region="N. AMERICA", field="POLITICS",
         kicker="44 TRADES",
         head="Trump accounts traded Nvidia 44 times",
         body=("President Trump's accounts traded Nvidia shares "
               "44 times this year, records show."),
         scene="chart", lon=-77.0, lat=38.9),
    dict(n=12, city="NEW YORK", region="N. AMERICA", field="HOLIDAY",
         kicker="PARADE OFF",
         head="Macy's parade postponed by weather",
         body=("The Thanksgiving Day parade was postponed by bad "
               "weather. US markets are shut for the holiday."),
         scene="balloon", lon=-74.0, lat=40.7),
    dict(n=13, city="CAPE TOWN", region="AFRICA", field="HEALTH",
         kicker="EU LOAN",
         head="Biovac to raise vaccine output with EU loan",
         body=("South Africa's Biovac aims to sharply increase "
               "vaccine production with an EU loan."),
         scene="vial", lon=18.4, lat=-33.9),
    dict(n=14, city="NEW DELHI", region="SOUTH ASIA", field="EDUCATION",
         kicker="CONSTITUTION DAY",
         head="IITs to add 6,000 seats in AI and robotics",
         body=("India marked Constitution Day; its IITs will add "
               "6,000 seats in robotics, AI and space from 2027."),
         scene="flag_in", lon=77.2, lat=28.6),
    dict(n=15, city="RIYADH", region="MIDDLE EAST", field="HEALTH",
         kicker="OUT OF HOSPITAL",
         head="Two Indians hurt in Saudi attack go home",
         body=("Two Indians injured in an attack in Saudi Arabia "
               "were discharged from hospital, officials said."),
         scene="hospital", lon=46.7, lat=24.7),
]

# The rest of the day, one line each: number, city, short summary.
BRIEFS = [
    (16, "SEOUL", "BoK decides today; 3.25% rise seen"),
    (17, "SPACE", "Cargo ship Progress 97 docks at ISS today"),
    (18, "GENEVA", "Chess title match 1-1; game 3 today"),
    (19, "LONDON", "Duran Duran's Andy Taylor dies at 65"),
    (20, "QUITO", "Ecuador campaigns end before Sunday vote"),
    (21, "BUENOS AIRES", "Argentina unions march today"),
    (22, "CALIFORNIA", "King tides flood the coastline"),
    (23, "WELLINGTON", "NZ group warns on Australia web rules"),
    (24, "NEW ZEALAND", "India eye first Test win in NZ"),
    (25, "LONDON", "England recall Steward for All Blacks clash"),
    (26, "NEW DELHI", "India space economy to hit $45bn"),
    (27, "ADDIS ABABA", "African health summit continues"),
    (28, "USA", "Thanksgiving NFL games today"),
    (29, "SANTIAGO", "Farewell to actress Guzman, 98"),
    (30, "YAMANASHI", "Bank of Japan hawk Tamura speaks"),
    (31, "CARDIFF", "Wales coach defends omitting Botham"),
    (32, "WASHINGTON", "US offices shut for Thanksgiving"),
]

# Briefs also pinned on the map (lon, lat per brief number).
BRIEF_POS = {
    16: (127.0, 37.5), 17: (0.0, 0.0), 18: (6.1, 46.2), 19: (-0.1, 51.5),
    20: (-78.5, -0.2), 21: (-58.4, -34.6), 22: (-122.0, 37.0),
    23: (174.8, -41.3), 24: (172.6, -43.5), 25: (-0.1, 51.5),
    26: (77.2, 28.6), 27: (38.7, 9.0), 28: (-96.0, 39.0),
    29: (-70.7, -33.4), 30: (138.6, 35.7), 31: (-3.2, 51.5),
    32: (-77.0, 38.9),
}

# Big stories that are NOT today's news, named so nobody mistakes them.
DATE_CHECK_LEFT_OUT = (
    "Left out, earlier than Thursday: US tariffs Wed; "
    "Netanyahu judges Wed 25 Nov; N. Korea expels Swiss envoy "
    "Wed; Colombia rescue Wed; Hera Dimorphos images Wed 25 "
    "Nov; Russia 500,000 war dead Mon 23 Nov; Chen Jining "
    "probe Tue 24 Nov; Huawei verdict Tue 24 Nov; BepiColombo "
    "at Mercury Sat 21 Nov; Pakistan astronaut docked Wed "
    "25 Nov."
)

SOURCES_LINE = (
    "Sources: AP, BBC, Reuters, NASA, European Council, Bank of Korea. "
    "Every drawing original."
)

# Coarse continent outlines (lon, lat) for the world map strip.
CONTINENTS = [
    [(-168, 66), (-140, 70), (-125, 72), (-110, 73), (-95, 80), (-85, 70),
     (-75, 72), (-65, 60), (-55, 52), (-60, 45), (-70, 42), (-75, 35),
     (-80, 32), (-85, 29), (-90, 21), (-97, 16), (-105, 20), (-115, 28),
     (-125, 40), (-125, 48), (-135, 58), (-155, 58), (-165, 60)],
    [(-80, 10), (-75, 5), (-60, 0), (-50, -5), (-40, -10), (-35, -15),
     (-40, -25), (-50, -30), (-60, -35), (-70, -40), (-70, -50),
     (-70, -55), (-65, -45), (-70, -30), (-75, -20), (-80, -10), (-80, 0)],
    [(-17, 15), (-10, 30), (0, 35), (10, 37), (20, 32), (30, 31),
     (35, 28), (40, 15), (48, 10), (51, 12), (43, 0), (40, -10),
     (35, -20), (30, -30), (20, -35), (15, -30), (12, -18), (8, -5),
     (0, 5), (-8, 5), (-15, 10)],
    [(-10, 36), (-9, 43), (-2, 48), (0, 50), (5, 53), (8, 57), (10, 59),
     (18, 56), (21, 55), (24, 59), (28, 60), (30, 62), (25, 65),
     (20, 70), (15, 70), (10, 68), (5, 60), (0, 55), (-5, 50), (-10, 45)],
    [(30, 62), (40, 68), (60, 70), (80, 73), (100, 76), (120, 73),
     (140, 72), (160, 70), (178, 66), (170, 60), (160, 55), (150, 60),
     (140, 50), (135, 43), (127, 40), (122, 32), (120, 25), (110, 20),
     (105, 10), (100, 5), (95, 15), (90, 22), (85, 25), (80, 15),
     (75, 10), (72, 20), (68, 25), (60, 25), (55, 26), (50, 28),
     (45, 30), (40, 35), (35, 36), (30, 42)],
    [(113, -22), (114, -30), (115, -35), (120, -34), (125, -33),
     (130, -32), (135, -35), (140, -38), (145, -38), (150, -37),
     (153, -32), (153, -27), (150, -22), (146, -19), (142, -15),
     (142, -11), (137, -12), (135, -15), (132, -12), (130, -13),
     (126, -14), (122, -17), (118, -20), (113, -22)],
]

# ------------------------------------------------------------ scenes
# Flat vector drawings, one per panel. Each takes the scene box
# (x, y, w, h) and draws only inside it.

def scene_fire(cv, x, y, w, h):
    cv.rect(x, y, w, h, (44, 52, 72))
    cv.rect(x, y + h - 16, w, 16, (30, 30, 34))
    cv.rect(x, y + h - 16, w, 2, (200, 200, 200))
    cv.rect(x + w // 2 - 34, y + h - 34, 68, 18, (210, 210, 205))
    cv.rect(x + w // 2 - 34, y + h - 40, 68, 6, (178, 34, 34))
    cv.circle(x + w // 2 - 24, y + h - 15, 4, INK)
    cv.circle(x + w // 2 + 24, y + h - 15, 4, INK)
    for dx, col in ((-14, (255, 120, 20)), (0, (255, 180, 30)),
                    (14, (230, 60, 20))):
        cx = x + w // 2 + dx
        cv.poly([(cx - 12, y + h - 32), (cx, y + 8), (cx + 12, y + h - 32)],
                col)
    cv.circle(x + w - 26, y + 12, 9, (120, 120, 118))
    cv.circle(x + w - 34, y + 18, 7, (140, 140, 138))
    cv.rect(x + 8, y + h - 26, 22, 10, (90, 90, 96))
    cv.rect(x + 34, y + h - 24, 18, 8, (110, 110, 116))


def scene_blast(cv, x, y, w, h):
    cv.rect(x, y, w, h, (196, 208, 220))
    cv.rect(x, y + h - 14, w, 14, (120, 104, 78))
    for dx, dy, r, col in ((-30, 6, 22, (214, 196, 160)),
                           (0, -2, 30, (232, 216, 182)),
                           (30, 8, 20, (206, 188, 152)),
                           (-8, -14, 16, (240, 226, 196))):
        cv.circle(x + w // 2 + dx, y + h // 2 + dy, r, col)
    cv.circle(x + w // 2, y + h // 2, 10, (255, 140, 30))
    cv.circle(x + w // 2, y + h // 2, 5, (255, 220, 80))
    cv.rect(x + 10, y + h - 30, 26, 16, (90, 96, 104))
    cv.rect(x + 40, y + h - 26, 18, 12, (110, 114, 120))
    cv.rect(x + w - 34, y + h - 28, 22, 14, (100, 104, 112))


def scene_football(cv, x, y, w, h):
    cv.rect(x, y, w, h, (38, 120, 62))
    for i in range(1, 6):
        xx = x + i * w // 6
        cv.vline(xx, y, h, (240, 240, 240))
    cv.hline(x, y + h // 2, w, (240, 240, 240))
    cv.ellipse(x + w // 2, y + h // 2, 26, 15, (122, 74, 34))
    cv.ellipse(x + w // 2, y + h // 2, 20, 10, (150, 94, 44))
    cv.line(x + w // 2 - 14, y + h // 2, x + w // 2 + 14, y + h // 2,
            WHITE)
    cv.line(x + w // 2, y + h // 2 - 8, x + w // 2, y + h // 2 + 8, WHITE)
    cv.line(x + 10, y + 8, x + 10, y + h - 8, (255, 220, 60))
    cv.line(x + 10, y + 8, x + 26, y + 8, (255, 220, 60))
    cv.line(x + 10, y + 8, x + 26, y + 8, (255, 220, 60))


def scene_capitol(cv, x, y, w, h):
    cv.rect(x, y, w, h, SKY)
    cx = x + w // 2
    cv.ellipse(cx, y + h - 34, 30, 22, WHITE)
    cv.rect(cx - 30, y + h - 34, 60, 8, WHITE)
    for dx in (-24, -12, 0, 12, 24):
        cv.rect(cx + dx - 2, y + h - 26, 4, 14, WHITE)
    cv.rect(cx - 34, y + h - 12, 68, 12, (226, 226, 222))
    cv.rect(cx - 1, y + 6, 2, 14, INK)
    cv.poly([(cx + 1, y + 6), (cx + 18, y + 10), (cx + 1, y + 14)], RED)
    cv.circle(x + w - 20, y + 12, 8, (255, 230, 130))


def scene_stars(cv, x, y, w, h):
    cv.rect(x, y, w, h, BLUE)
    cx, cy = x + w // 2, y + h // 2 - 4
    for i in range(12):
        import math
        a = 2 * math.pi * i / 12 - math.pi / 2
        cv.circle(int(cx + 26 * math.cos(a)), int(cy + 20 * math.sin(a)),
                  2, (255, 210, 60))
    cv.rect(x + 10, y + h - 22, w - 20, 12, (210, 210, 205))
    for dx in range(0, w - 20, 14):
        cv.rect(x + 12 + dx, y + h - 20, 6, 8, (120, 130, 150))


def scene_fence(cv, x, y, w, h):
    cv.rect(x, y, w, h, (206, 214, 222))
    cv.rect(x, y + h - 18, w, 18, (110, 150, 90))
    for i in range(7):
        xx = x + 8 + i * (w - 16) // 6
        cv.vline(xx, y + 14, h - 30, (70, 70, 74))
    cv.line(x, y + 22, x + w, y + 18, (70, 70, 74))
    cv.line(x, y + 34, x + w, y + 30, (70, 70, 74))
    cx = x + w // 2
    cv.poly([(cx, y + 6), (cx + 14, y + 26), (cx - 14, y + 26)], RED)
    cv.rect(cx - 1, y + 12, 2, 8, WHITE)
    cv.circle(cx, y + 22, 1, WHITE)


def scene_jets(cv, x, y, w, h):
    cv.rect(x, y, w, h, SKY)
    cv.circle(x + 24, y + 12, 10, WHITE)
    cv.circle(x + 36, y + 16, 8, WHITE)
    cv.circle(x + w - 30, y + 10, 8, WHITE)
    for i, dx in enumerate((0, 34, 68, 102, 136)):
        jx, jy = x + 16 + dx, y + 18 + (i % 2) * 12
        cv.poly([(jx, jy), (jx - 12, jy + 8), (jx - 2, jy + 6),
                 (jx - 2, jy + 12), (jx + 6, jy + 6)], (60, 64, 72))
        cv.line(jx - 12, jy + 6, jx - 26, jy + 4, WHITE)
    cx, cy = x + w - 40, y + h - 18
    for dx, dy in ((0, 0), (-10, -6), (10, -6), (-8, 8), (9, 7)):
        cv.line(cx, cy, cx + dx * 2, cy + dy * 2, (255, 140, 30))
    cv.circle(cx, cy, 5, (255, 200, 60))


def scene_skyline(cv, x, y, w, h):
    cv.rect(x, y, w, h, (240, 190, 110))
    cv.circle(x + w - 28, y + 16, 12, (255, 220, 120))
    for i, (bw, bh) in enumerate(((26, 52), (20, 70), (30, 44),
                                  (18, 62), (24, 48))):
        # Buildings must stay inside the scene box: the tallest is
        # 70px but a small panel's box is only 38px, and anything
        # taller paints over the panel above's body text.
        bh = max(8, bh * (h - 10) // 70)
        bx = x + 8 + i * 34
        cv.rect(bx, y + h - bh, bw, bh, (52, 64, 88))
        for wy in range(y + h - bh + 6, y + h - 6, 10):
            for wx in range(bx + 4, bx + bw - 4, 9):
                cv.set(wx, wy, (255, 220, 120))
    cv.rect(x, y + h - 8, w, 8, (40, 52, 72))


def scene_vineyard(cv, x, y, w, h):
    cv.rect(x, y, w, h, SKY)
    cv.circle(x + 20, y + 12, 9, (255, 230, 130))
    cv.poly([(x, y + h), (x, y + h - 26), (x + w, y + h - 14),
             (x + w, y + h)], (96, 150, 80))
    cv.poly([(x, y + h), (x, y + h - 12), (x + w, y + h - 4),
             (x + w, y + h)], (60, 120, 60))
    for i in range(6):
        xx = x + 10 + i * (w - 20) // 5
        cv.line(xx, y + h - 26, xx + 8, y + h - 4, (40, 90, 40))
    cx = x + w - 30
    cv.rect(cx - 5, y + 8, 10, 26, (40, 90, 40))
    cv.rect(cx - 2, y + 2, 4, 8, (40, 90, 40))
    cv.rect(cx - 5, y + 16, 10, 4, (240, 230, 210))


def scene_court(cv, x, y, w, h):
    cv.rect(x, y, w, h, SKY)
    cx = x + w // 2
    cv.poly([(cx - 34, y + 22), (cx + 34, y + 22), (cx, y + 6)], WHITE)
    for dx in (-26, -13, 0, 13, 26):
        cv.rect(cx + dx - 3, y + 22, 6, 22, WHITE)
    cv.rect(cx - 38, y + 44, 76, 8, WHITE)
    cv.rect(cx - 44, y + 52, 88, 6, (200, 200, 196))
    cv.rect(cx - 44, y + 58, 88, 4, (180, 180, 176))
    cv.rect(cx - 6, y + 30, 12, 14, (70, 70, 78))


def scene_chart(cv, x, y, w, h):
    cv.rect(x, y, w, h, WHITE)
    for gy in range(y + 8, y + h - 4, 12):
        cv.hline(x + 4, gy, w - 8, (226, 226, 222))
    pts = [(x + 8, y + 12), (x + w // 4, y + 16), (x + w // 2, y + 14),
           (x + 3 * w // 4, y + 30), (x + w - 10, y + h - 12)]
    for i in range(len(pts) - 1):
        cv.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], RED)
        cv.line(pts[i][0], pts[i][1] + 1, pts[i + 1][0], pts[i + 1][1] + 1,
                RED)
    cv.rect(x + w - 34, y + 6, 26, 18, INK)
    for dx in range(0, 26, 6):
        cv.vline(x + w - 30 + dx, y + 10, 10, (120, 200, 120))
    cv.rect(x + 8, y + h - 14, 60, 8, (178, 34, 34))


def scene_balloon(cv, x, y, w, h):
    cv.rect(x, y, w, h, SKY)
    for i, bh in enumerate((34, 48, 40, 30)):
        # Keep buildings inside the scene box (same overflow fix as
        # scene_skyline: a 48px building in a 38px box paints over
        # the panel above's body text).
        bh = max(8, bh * (h - 8) // 48)
        bx = x + 6 + i * 30
        cv.rect(bx, y + h - bh, 22, bh, (120, 126, 134))
        for wy in range(y + h - bh + 5, y + h - 4, 9):
            cv.set(bx + 5, wy, (255, 230, 130))
            cv.set(bx + 15, wy + 4, (255, 230, 130))
    cx, cy = x + w // 2 + 18, y + 22
    cv.ellipse(cx, cy, 22, 16, RED)
    cv.ellipse(cx, cy, 14, 16, (200, 60, 60))
    cv.line(cx - 6, cy + 14, cx - 4, cy + 24, INK)
    cv.line(cx + 6, cy + 14, cx + 4, cy + 24, INK)
    cv.rect(cx - 6, y + 46, 12, 7, (122, 74, 34))
    for dx, dy, col in ((-16, 8, RED), (26, 30, GOLD), (-24, 34, BLUE),
                        (10, 6, GREEN)):
        cv.circle(x + w // 2 + dx, y + dy, 2, col)


def scene_vial(cv, x, y, w, h):
    cv.rect(x, y, w, h, (232, 238, 242))
    cx = x + w // 2 - 14
    cv.rect(cx, y + 10, 28, 40, WHITE)
    cv.frame(cx, y + 10, 28, 40, INK)
    cv.rect(cx, y + 30, 28, 20, (90, 160, 220))
    cv.rect(cx + 8, y + 4, 12, 6, INK)
    cx2 = x + w // 2 + 26
    cv.rect(cx2 - 2, y + 14, 4, 22, RED)
    cv.rect(cx2 - 10, y + 22, 20, 4, RED)
    cv.circle(x + 16, y + 14, 5, GREEN)
    cv.circle(x + 16, y + 30, 4, (90, 160, 220))


def scene_flag_in(cv, x, y, w, h):
    cv.rect(x, y, w, h, WHITE)
    cv.rect(x, y, w, h // 3, (255, 153, 51))
    cv.rect(x, y + 2 * h // 3, w, h - 2 * h // 3, (19, 136, 8))
    cx, cy = x + w // 2, y + h // 2
    cv.ring(cx, cy, 10, NAVY)
    for i in range(8):
        import math
        a = 2 * math.pi * i / 8
        cv.line(cx, cy, int(cx + 9 * math.cos(a)),
                int(cy + 9 * math.sin(a)), NAVY)
    cv.circle(cx, cy, 2, NAVY)


def scene_hospital(cv, x, y, w, h):
    cv.rect(x, y, w, h, (232, 238, 242))
    cx = x + w // 2
    cv.rect(cx - 34, y + 16, 68, h - 26, WHITE)
    cv.frame(cx - 34, y + 16, 68, h - 26, (150, 150, 150))
    cv.rect(cx - 12, y + 22, 24, 8, RED)
    cv.rect(cx - 4, y + 18, 8, 16, RED)
    cv.rect(cx - 16, y + h - 16, 32, 6, INK)
    for wx in range(cx - 28, cx + 28, 12):
        cv.rect(wx, y + 32, 6, 6, SKY)


SCENES = {
    "fire": scene_fire, "blast": scene_blast, "football": scene_football,
    "capitol": scene_capitol, "stars": scene_stars, "fence": scene_fence,
    "jets": scene_jets, "skyline": scene_skyline, "vineyard": scene_vineyard,
    "court": scene_court, "chart": scene_chart, "balloon": scene_balloon,
    "vial": scene_vial, "flag_in": scene_flag_in, "hospital": scene_hospital,
}


# ------------------------------------------------------------ layout
M = 14          # page margin
GAP = 10        # gap between panels
COLW = 325      # panel column width


def region_counts():
    counts = {}
    for p in PANELS:
        counts[p["region"]] = counts.get(p["region"], 0) + 1
    return counts


def brief_region(n):
    # Briefs carry no region of their own; map them to a region by city.
    city = BRIEFS[n - 16][1]
    return {
        "SEOUL": "EAST ASIA", "SPACE": "GLOBAL", "GENEVA": "EUROPE",
        "LONDON": "EUROPE", "QUITO": "LATIN AMERICA",
        "BUENOS AIRES": "LATIN AMERICA", "CALIFORNIA": "N. AMERICA",
        "WELLINGTON": "OCEANIA", "NEW ZEALAND": "OCEANIA",
        "NEW DELHI": "SOUTH ASIA", "ADDIS ABABA": "AFRICA",
        "USA": "N. AMERICA", "SANTIAGO": "LATIN AMERICA",
        "YAMANASHI": "EAST ASIA", "CARDIFF": "OCEANIA",
        "WASHINGTON": "N. AMERICA",
    }[city]


def all_counts():
    counts = region_counts()
    for n, _city, _text in BRIEFS:
        r = brief_region(n)
        counts[r] = counts.get(r, 0) + 1
    return counts


def draw_badge(cv, x, y, n, color, size=13):
    cv.rect(x, y, size, size, color)
    s = str(n)
    tw = text_width(s, 1)
    draw_text(cv, x + (size - tw) // 2, y + 3, s, 1, WHITE, bold=True)


def draw_panel(cv, x, y, w, h, p, hero):
    cv.rect(x, y, w, h, CREAM)
    cv.frame(x, y, w, h, MID)
    scene_h = 84 if hero else 38
    lh = 17 if hero else 16
    SCENES[p["scene"]](cv, x + 1, y + 1, w - 2, scene_h)
    draw_badge(cv, x + 5, y + 5, p["n"], REGION_COLOR[p["region"]])
    kx = x + 8
    ky = y + scene_h + 5
    col = REGION_COLOR[p["region"]]
    draw_text(cv, kx, ky, p["city"], 1, col, bold=True)
    kx2 = draw_text(cv, kx, ky, p["city"], 1, col, bold=True)
    draw_text(cv, kx2 + 6, ky, p["kicker"], 1, RED, bold=True)
    hy = ky + 11
    hscale = 2
    lines = wrap_text(p["head"], w - 16, hscale)
    for i, ln in enumerate(lines[:2]):
        draw_text(cv, x + 8, hy + i * lh, ln, hscale, INK, bold=True)
    by = hy + len(lines[:2]) * lh + 3
    blines = wrap_text(p["body"], w - 16, 1)
    max_body = 3 if hero else 2
    for i, ln in enumerate(blines[:max_body]):
        draw_text(cv, x + 8, by + i * 9, ln, 1, INK)
    if hero and p.get("why"):
        wy = by + len(blines[:max_body]) * 9 + 4
        wlines = wrap_text("WHY IT MATTERS: " + p["why"], w - 16, 1)
        for i, ln in enumerate(wlines[:1]):
            draw_text(cv, x + 8, wy + i * 9, ln, 1, RED)


def draw_map(cv, x, y, w, h):
    cv.rect(x, y, w, h, (221, 229, 236))
    cv.frame(x, y, w, h, MID)
    lon0, lon1, lat0, lat1 = -180.0, 180.0, 82.0, -56.0

    def proj(lon, lat):
        px = x + int((lon - lon0) / (lon1 - lon0) * w)
        py = y + int((lat0 - lat) / (lat0 - lat1) * h)
        return px, py

    for poly_lonlat in CONTINENTS:
        pts = [proj(lon, lat) for lon, lat in poly_lonlat]
        cv.poly(pts, (199, 190, 168))
    points = []
    for p in PANELS:
        points.append((p["n"], p["lon"], p["lat"], p["region"]))
    for n, _c, _t in BRIEFS:
        lon, lat = BRIEF_POS[n]
        points.append((n, lon, lat, brief_region(n)))
    for n, lon, lat, region in points:
        px, py = proj(lon, lat)
        cv.circle(px, py, 7, REGION_COLOR[region])
        cv.ring(px, py, 7, WHITE)
        s = str(n)
        draw_text(cv, px - text_width(s, 1) // 2, py - 3, s, 1, WHITE,
                  bold=True)


def render():
    cv = Canvas(W, H, PAPER)
    counts = all_counts()
    total = sum(counts.values())

    # ---- masthead bar
    cv.rect(0, 0, W, 26, NAVY)
    draw_text(cv, 14, 9, "THE WORLD IN ONE DAY", 1, CREAM, bold=True)
    right = "%d STORIES - %d REGIONS" % (total, len(counts))
    draw_text(cv, W - 14 - text_width(right, 1), 9, right, 1, CREAM,
              bold=True)

    # ---- date headline
    date = "Thursday 26 November 2026"
    ds = fit_scale(date, W - 2 * M, 6)
    draw_text_center(cv, W // 2, 34, date, ds, INK, bold=True)

    # ---- subline
    sub = ("31 killed in Cairo tanker fire - Iowa Army blast - "
           "Steelers cut Rodgers")
    draw_text_center(cv, W // 2, 84, sub, 2, RED, bold=True)

    # ---- region strip
    order = ["N. AMERICA", "LATIN AMERICA", "EUROPE", "MIDDLE EAST",
             "N. AFRICA", "AFRICA", "SOUTH ASIA", "EAST ASIA",
             "OCEANIA", "GLOBAL"]
    rx = M
    ry = 106
    for r in order:
        if r not in counts:
            continue
        label = "%s %d" % (r, counts[r])
        cv.rect(rx, ry, 9, 9, REGION_COLOR[r])
        draw_text(cv, rx + 13, ry + 1, label, 1, INK, bold=True)
        rx += 13 + text_width(label, 1) + 14
    cv.hline(M, 122, W - 2 * M, MID)

    # ---- stat strip
    stats = [
        ("31", "killed in Cairo tanker fire"),
        ("9,500 lb", "of explosive blown up in Iowa"),
        ("44", "Nvidia trades in Trump accounts"),
        ("6,000", "new IIT seats in AI and robotics"),
        ("3 t", "of supplies on Progress 97"),
    ]
    sw = (W - 2 * M) // len(stats)
    for i, (num, lab) in enumerate(stats):
        sx = M + i * sw
        if i:
            cv.vline(sx, 130, 40, MID)
        draw_text_center(cv, sx + sw // 2, 130, num, 3, RED, bold=True)
        for j, ln in enumerate(wrap_text(lab, sw - 16, 1)[:2]):
            draw_text_center(cv, sx + sw // 2, 154 + j * 9, ln, 1, INK)
    cv.hline(M, 176, W - 2 * M, MID)

    # ---- hero panels
    hy = 182
    heroes = [p for p in PANELS if p.get("hero")]
    for i, p in enumerate(heroes):
        draw_panel(cv, M + i * (COLW + GAP), hy, COLW, 190, p, True)
    # ---- small panels, 4 rows of 3
    small = [p for p in PANELS if not p.get("hero")]
    py = hy + 190 + 8
    for row in range(4):
        for col_i in range(3):
            p = small[row * 3 + col_i]
            draw_panel(cv, M + col_i * (COLW + GAP), py, COLW, 112,
                       p, False)
        py += 112 + 8

    # ---- also on this day: map + numbered briefs
    ay = py + 2
    draw_text(cv, M, ay, "ALSO ON THURSDAY 26 NOVEMBER", 2, INK, bold=True)
    note = "WHERE IT HAPPENED - dots are story numbers"
    draw_text(cv, W - M - text_width(note, 1), ay + 4, note, 1, GRAY,
              bold=True)
    by = ay + 20
    map_w, map_h = 330, 96
    draw_map(cv, M, by, map_w, map_h)
    bx = M + map_w + 12
    col_w = (W - M - bx - 6) // 2
    rows = (len(BRIEFS) + 1) // 2
    for i, (n, city, text) in enumerate(BRIEFS):
        col_i = i // rows
        row_i = i % rows
        x0 = bx + col_i * (col_w + 8)
        y0 = by + row_i * 11
        draw_badge(cv, x0, y0, n, REGION_COLOR[brief_region(n)], size=11)
        line = city + " " + text
        lines = wrap_text(line, col_w - 16, 1)
        draw_text(cv, x0 + 15, y0 + 2, lines[0], 1, INK)

    # ---- footer: date check + sources
    fy = by + map_h + 6
    cv.hline(M, fy - 2, W - 2 * M, RED)
    draw_text(cv, M, fy + 2, "DATE CHECK", 1, RED, bold=True)
    dx = M + text_width("DATE CHECK  ", 1)
    for j, ln in enumerate(wrap_text(DATE_CHECK_LEFT_OUT, W - M - dx, 1)):
        draw_text(cv, dx, fy + 2 + j * 9, ln, 1, INK)
    sy = fy + 2 + len(wrap_text(DATE_CHECK_LEFT_OUT, W - M - dx, 1)) * 9 + 3
    draw_text(cv, M, sy, SOURCES_LINE, 1, GRAY)
    assert sy + 7 <= H, "footer overflow: sources line past canvas"
    return cv


def main(argv):
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    if len(argv) > 1:
        out_dir = argv[1]
    os.makedirs(out_dir, exist_ok=True)
    cv = render()
    path = os.path.join(out_dir, "entry.png")
    write_png(path, cv.w, cv.h, bytes(cv.px))
    size = os.path.getsize(path)
    print("wrote %s (%d bytes, %dx%d)" % (path, size, cv.w, cv.h))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
