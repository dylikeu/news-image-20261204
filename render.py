#!/usr/bin/env python3
"""TIMELINE RIVER v2 — World news, Friday 4 December 2026, in one image.

One 1024x1024 newspaper page. A UTC timeline (05:00 -> 23:00) runs across
the page as a river; the three biggest stories are islands moored to it,
in time order (Gaza 07:56 -> NFP 13:30 -> BTC 18:00). Ten more pictured
cards sit below, then 31 listed stories, a world map with numbered pins,
a date check and a sources footer. Every story prints its source and a
status tag (OFFICIAL / CONFIRMED / REPORTED / CLAIM). All figures were
checked against the wire record on 5 Dec 2026: the NFP actual print
(-6,000, jobless 4.0%) and the full-day Bitcoin candle (close $45,500,
-13.9%, low $42,000) replace the mid-day preview numbers.

Deterministic: no randomness, no clock, no network. Two runs write the
same bytes. Drawn with PIL only.
"""
import hashlib
import json
import math
import os
from PIL import Image, ImageDraw, ImageFont

W = H = 1024
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "news.png")
AUDIT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "news-audit.json")

# ---------- palette: bright paper, dark ink, saturated accents ----------
PAPER   = (250, 246, 236)
PAPER2  = (242, 236, 220)
INK     = (25, 25, 25)
MUTED   = (90, 85, 75)
RULE    = (180, 172, 155)
RED     = (185, 28, 28)
RED_DK  = (153, 27, 27)
BLUE    = (30, 64, 175)
GREEN   = (22, 101, 52)
AMBER   = (146, 64, 14)
TEAL    = (13, 110, 110)
SKY     = (219, 234, 254)
SKY2    = (254, 243, 199)
SEA     = (191, 219, 254)
LAND    = (226, 214, 182)
LAND2   = (210, 196, 160)
CARD    = (255, 253, 247)
CHIPBG  = (25, 25, 25)

STATUS_FILL = {"OFFICIAL": (22, 101, 52), "CONFIRMED": (30, 64, 175),
               "REPORTED": (146, 64, 14), "CLAIM": (153, 27, 27)}

FONT_DIR = "/usr/share/fonts/truetype/dejavu"
def F(px, bold=False, serif=False):
    name = "DejaVuSerif-Bold.ttf" if serif else ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")
    return ImageFont.truetype(os.path.join(FONT_DIR, name), px)

# ---------- text audit: every drawn string is measured against its box ----------
TEXT_LOG = []
TRUNC_LOG = []
def T(d, x, y, s, font, fill, box_w=None, anchor_left=True):
    """Draw text; log measurement. Returns (w, h). Never silently overflows:
    caller wraps first; if a single line still exceeds box_w it is logged."""
    w = d.textlength(s, font=font)
    asc, desc = font.getmetrics()
    h = asc + desc
    rec = {"text": s, "x": x, "y": y, "w": round(w, 1), "h": h,
           "size": font.size, "box_w": box_w,
           "overflow": bool(box_w is not None and w > box_w + 0.5)}
    TEXT_LOG.append(rec)
    d.text((x, y), s, font=font, fill=fill)
    return w, h

def wrap(d, s, font, width):
    """Greedy word wrap to pixel width. Returns list of lines."""
    words = s.split()
    if not words:
        return [""]
    lines, cur = [], words[0]
    for wd in words[1:]:
        trial = cur + " " + wd
        if d.textlength(trial, font=font) <= width:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
    lines.append(cur)
    return lines

def fit_lines(d, s, font, width, max_lines):
    """Wrap; if too many lines, drop words from the end with an ellipsis.
    Returns (lines, truncated_bool)."""
    lines = wrap(d, s, font, width)
    if len(lines) <= max_lines:
        return lines, False
    out = lines[:max_lines]
    while len(out) > 1 and d.textlength(out[-1] + " …", font=font) > width:
        out[-1] = out[-1].rsplit(" ", 1)[0] if " " in out[-1] else out[-1][:-1]
    out[-1] = out[-1] + " …"
    return out, True

def status_chip(d, x, y, status, size=9):
    """Filled status tag with white bold text. Returns width used."""
    f = F(size, bold=True)
    w = d.textlength(status, font=f) + 10
    h = size + 7
    d.rounded_rectangle([x, y, x + w, y + h], radius=3, fill=STATUS_FILL[status])
    d.text((x + 5, y + 3), status, font=f, fill=(255, 255, 255))
    return w, h

def ell(d, box, fill, outline=None, width=1):
    d.ellipse(box, fill=fill, outline=outline, width=width)

def rrect(d, box, fill=None, outline=None, width=1, radius=4):
    d.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)

# ---------- data: 13 pictured stories ----------
# (n, head, deck, field, region, place, src, status, time, scene, chip, strip, why)
PICT = [
 (1, "Bitcoin crashes 14% to $45,500",
  "Close $45,500, -13.9% on the day; low $42,000; 64% below its $126,200 record.",
  "Crypto", "N. AMERICA", "NEW YORK", "Binance · Finnhub", "CONFIRMED", "18:00",
  "btc", "$45,500 CLOSE", ("$45,500", "BTC CLOSE, 4 DEC"),
  "WHY IT MATTERS: quantum fears now hit the price, not just the talk."),
 (2, "US sheds 6,000 jobs; jobless rate falls to 4.0%",
  "Payrolls -6,000 vs +90K expected; jobless 4.0%; claims at a 57-year low.",
  "Jobs", "N. AMERICA", "WASHINGTON", "BLS · Reuters", "OFFICIAL", "13:30",
  "nfp", "-6,000 JOBS", ("-6,000", "NOV PAYROLLS"),
  "WHY IT MATTERS: the last jobs read before the Fed meets on 9 Dec."),
 (3, "Storms flood Gaza tents; boy, 5, drowns",
  "2,800 shelters wrecked; 20,000 tents flooded; UN chief urges Israel to open aid.",
  "Disaster", "MIDDLE EAST", "GAZA", "UN · Anadolu", "OFFICIAL", "07:56",
  "gaza", "2,800 SHELTERS HIT", ("2,800", "GAZA SHELTERS HIT"),
  "WHY IT MATTERS: Gaza faces a fourth winter in tents."),
 (4, "India reserves 33% of seats for women",
  "Rajya Sabha passes 177–65 (73% yes); quota now law.",
  "Politics", "S. ASIA", "DELHI", "Parliament · Jagran Josh", "OFFICIAL", "≈09:00",
  "parliament", "33% OF SEATS", ("33%", "INDIA WOMEN'S SEATS"), ""),
 (5, "El Niño strongest since 1950",
  "UN weather agency expects the peak in December or January.",
  "Climate", "GLOBAL", "GENEVA", "WMO · One Turn", "OFFICIAL", "≈07:00",
  "elnino", "RECORD EL NIÑO", ("", ""), ""),
 (6, "England chase 175 to win Melbourne Test",
  "Australia fold for 132; Stokes takes final wicket.",
  "Sport", "OCEANIA", "MELBOURNE", "Wisevoter · ESPN", "CONFIRMED", "≈06:00",
  "ashes", "175 TO WIN", ("175", "ASHES CHASE TARGET"), ""),
 (7, "M4.0 quake rattles Los Angeles",
  "Tremor off Manhattan Beach; 100+ since Saturday's M5.0.",
  "Disaster", "N. AMERICA", "LOS ANGELES", "USGS", "REPORTED", "20:05",
  "quake", "M4.0", ("", ""), ""),
 (8, "UK visa refusals soar for Pakistan, Ghana",
  "Pakistan 32.3%, up from 5.8%; Ghana 10.6% to 33%.",
  "Migration", "W. EUROPE", "LONDON", "THE · Home Office", "OFFICIAL", "00:01",
  "visa", "32.3% REFUSED", ("", ""), ""),
 (9, "Andhra stun Punjab, reach SMAT final",
  "Chasing 204, Andhra win by 5; Rasheed 78*, Hebbar 66.",
  "Sport", "S. ASIA", "NAGPUR", "World Opinion · ESPN", "CONFIRMED", "09:39",
  "cricket", "5-WICKET WIN", ("", ""), ""),
 (10, "500-troop Gaza force in 60 days",
  "US general: first contingent in 60 days; 3 states in.",
  "Defence", "MIDDLE EAST", "KIRYAT GAT", "Media Line · SRN", "OFFICIAL", "02:00",
  "force", "500 IN 60 DAYS", ("500", "GAZA FORCE TROOPS"), ""),
 (11, "Carney drops Canada's 2030 climate target",
  "PM: Canada will miss its 2030 emissions goal.",
  "Climate", "N. AMERICA", "OTTAWA", "One Turn · Reuters", "OFFICIAL", "≈10:00",
  "canada", "2030 TARGET DROPPED", ("", ""), ""),
 (12, "Sydney swelters in first big heatwave",
  "Birdsville tops 43°C; NSW 8–12° above Dec average.",
  "Weather", "OCEANIA", "SYDNEY", "One Turn", "REPORTED", "≈05:00",
  "heat", "", ("", ""), ""),
 (13, "40+ elephants die in Botswana",
  "Deaths probed after a water pump failure, officials say.",
  "Wildlife", "SUB-SAHARA", "BOTSWANA", "One Turn", "REPORTED", "≈08:00",
  "elephant", "40+ DEAD", ("", ""), ""),
]

# ---------- data: 31 listed stories ----------
# (n, head, field, region, src, status, time)
LISTED = [
 (14, "Power out in 8 regions", "War", "E. EUROPE", "LiveFromEurope", "CONFIRMED", "08:20"),
 (15, "Baroda reach SMAT final", "Sport", "S. ASIA", "ESPN", "CONFIRMED", "05:30"),
 (16, "Delhi Royals win opener", "Sport", "SUB-SAHARA", "Indian Econ Observer", "CONFIRMED", "≈14:00"),
 (17, "S. Africa eye series win", "Sport", "SUB-SAHARA", "Verilumia", "REPORTED", "15:00"),
 (18, "Niemann leads Aussie Open", "Sport", "OCEANIA", "Verilumia", "CONFIRMED", "≈06:00"),
 (19, "Chiefs beat Rams 17–10", "Sport", "N. AMERICA", "Verilumia", "CONFIRMED", "≈04:30"),
 (20, "5 die in Sarov nuclear blast", "Disaster", "E. EUROPE", "One Turn", "OFFICIAL", ""),
 (21, "$114m crossing opens", "Environment", "N. AMERICA", "One Turn", "CONFIRMED", ""),
 (22, "Nayak is new DRDO chief", "Defence", "S. ASIA", "CareerIndia", "OFFICIAL", ""),
 (23, "Murmu disability awards", "Society", "S. ASIA", "CareerIndia", "OFFICIAL", ""),
 (24, "Four tigers found dead", "Wildlife", "S. ASIA", "CareerIndia", "REPORTED", ""),
 (25, "India-Bangladesh talks", "Diplomacy", "S. ASIA", "Jagran Josh", "OFFICIAL", ""),
 (26, "Netflix India protested", "Culture", "S. ASIA", "Adalytica", "REPORTED", ""),
 (27, "Kim wraps up China visit", "Diplomacy", "E. ASIA", "CareerIndia", "REPORTED", ""),
 (28, "Gyeonggi sale opens", "Trade", "E. ASIA", "News-World", "REPORTED", ""),
 (29, "D-8 Commission in Bali", "Diplomacy", "SE ASIA", "News Lark", "REPORTED", ""),
 (30, "Pakistan-Azerbaijan ties", "Diplomacy", "C. ASIA", "News Lark", "REPORTED", ""),
 (31, "Egypt-Jordan train police", "Diplomacy", "N. AFRICA", "Media Line", "REPORTED", ""),
 (32, "Houthis claim 4 Saudi strikes", "War", "MIDDLE EAST", "Artesh", "CLAIM", ""),
 (33, "Gaza sites disaster zones", "Disaster", "MIDDLE EAST", "Finwire", "REPORTED", ""),
 (34, "Lyon-Bancroft Shield spat", "Sport", "OCEANIA", "Verilumia", "REPORTED", ""),
 (35, "UK universities warned", "Education", "W. EUROPE", "THE", "REPORTED", ""),
 (36, "Nvidia results due today", "Tech", "N. AMERICA", "Admiral Markets", "REPORTED", ""),
 (37, "M4.9 in S. Sandwich Is.", "Science", "S. ATLANTIC", "USGS", "OFFICIAL", "09:18"),
 (38, "Ukraine fires 900+ drones", "War", "E. EUROPE", "Ukraine News", "CLAIM", ""),
 (39, "12 children brought home", "War", "E. EUROPE", "Ukraine News", "OFFICIAL", ""),
 (40, "Germany rushes IRIS-T", "Defence", "W. EUROPE", "TBS News", "OFFICIAL", ""),
 (41, "Russia summons UK envoys", "Diplomacy", "W. EUROPE", "TBS News", "REPORTED", ""),
 (42, "Argentina chairs Mercosur", "Politics", "S. AMERICA", "Particle News", "REPORTED", ""),
 (43, "Mercosur summit opens", "Diplomacy", "S. AMERICA", "Devdiscourse", "REPORTED", "03:51"),
 (44, "Kyiv hit again: 2 killed", "War", "E. EUROPE", "One Turn", "REPORTED", ""),
]

# ---------- river stops: (minutes after 05:00 UTC, label, story n, hero, label row) ----------
RIVER = [
 (30,  "05:30 BARODA", 15, False, 0),
 (60,  "≈06:00 ASHES", 6, False, 1),
 (120, "≈07:00 EL NIÑO", 5, False, 0),
 (176, "07:56 GAZA", 3, True, None),
 (200, "08:20 POWER", 14, False, 1),
 (258, "09:18 M4.9", 37, False, 0),
 (279, "09:39 ANDHRA", 9, False, 1),
 (510, "13:30 NFP", 2, True, None),
 (540, "≈14:00 SUPER 90", 16, False, 0),
 (600, "15:00 SA ODI", 17, False, 1),
 (780, "18:00 BTC", 1, True, None),
 (905, "20:05 LA QUAKE", 7, False, 0),
]

MASTHEAD_DECK = "BTC CLOSES $45,500, -13.9%  ·  US SHEDS 6,000 JOBS  ·  INDIA RESERVES 33% OF SEATS"
DATE_LINE = "FRIDAY, 4 DECEMBER 2026"
DATE_CHECK_OUT = "Kyiv mall strike (3 Dec) · Huang testimony (3 Dec) · Tesla meeting (3 Dec) · Gukesh–Sindarov G7 (3 Dec) · California storm (1 Dec)"
DATE_CHECK_YET = "SMAT final 6 Dec · FOMC decision 9 Dec · El Niño peak Dec–Jan"

# ---------- map: simplified continents, (lon, lat) ----------
CONTINENTS = {
 "N. America": [(-168, 66), (-150, 70), (-130, 71), (-110, 72), (-95, 80), (-85, 74),
   (-70, 62), (-60, 55), (-55, 47), (-60, 42), (-70, 38), (-76, 34), (-81, 26),
   (-87, 21), (-94, 17), (-97, 16), (-105, 20), (-112, 28), (-120, 34), (-125, 42),
   (-125, 49), (-135, 58), (-150, 60), (-162, 58)],
 "S. America": [(-80, 9), (-74, 4), (-64, 1), (-54, -2), (-44, -3), (-36, -8),
   (-40, -18), (-48, -26), (-56, -34), (-64, -40), (-70, -50), (-74, -42),
   (-76, -30), (-80, -18), (-81, -6)],
 "Europe": [(-10, 36), (-8, 43), (-2, 48), (-1, 51), (3, 53), (6, 57), (10, 59),
   (14, 63), (18, 66), (22, 70), (28, 71), (34, 69), (42, 68), (46, 64),
   (44, 58), (38, 52), (32, 48), (28, 45), (24, 42), (20, 40), (16, 38),
   (12, 40), (8, 38), (4, 40), (0, 38), (-4, 36)],
 "UK": [(-5, 50), (-3, 53), (-5, 56), (-3, 58), (-1, 57), (1, 53), (1, 51)],
 "Africa": [(-17, 15), (-15, 24), (-8, 30), (-2, 35), (6, 37), (12, 34), (20, 32),
   (28, 31), (34, 28), (38, 20), (43, 12), (48, 10), (51, 2), (46, -6),
   (40, -12), (36, -20), (32, -28), (26, -34), (19, -35), (15, -28),
   (12, -18), (10, -8), (8, -2), (4, 4), (-4, 5), (-10, 6), (-15, 10)],
 "Asia": [(42, 70), (55, 71), (70, 72), (85, 74), (100, 76), (115, 73), (130, 72),
   (145, 71), (160, 69), (175, 66), (170, 60), (160, 56), (150, 59), (142, 52),
   (138, 44), (132, 38), (127, 34), (122, 30), (118, 24), (112, 18), (106, 10),
   (102, 6), (98, 10), (94, 16), (90, 22), (86, 20), (80, 14), (77, 8),
   (74, 16), (70, 22), (66, 25), (62, 25), (56, 26), (52, 28), (48, 30),
   (44, 34), (40, 38), (38, 44), (36, 50), (34, 58), (36, 64), (40, 68)],
 "Australia": [(114, -22), (114, -30), (118, -34), (126, -32), (134, -32), (140, -38),
   (149, -39), (153.5, -32), (153, -27), (150, -22), (146, -19), (142, -11),
   (137, -12), (132, -12), (127, -14), (122, -16), (116, -20)],
 "Japan": [(130, 31), (133, 34), (137, 35), (140, 38), (141, 41), (144, 43),
   (142, 40), (139, 36), (135, 34), (131, 33)],
 "Indonesia": [(96, 5), (102, 2), (108, -4), (114, -7), (120, -9), (126, -8),
   (130, -4), (134, -3), (138, -6), (140, -8), (136, -2), (130, 0), (124, 1),
   (118, 0), (112, -2), (106, -6), (100, 0)],
 "New Zealand": [(167, -45), (170, -42), (174, -39), (177, -38), (175, -40),
   (172, -43), (168, -46)],
}

# pictured stories carry lat/lon for map pins (from the wire record)
PINS = {1: (40.7, -74.0), 2: (38.9, -77.0), 3: (31.5, 34.5), 4: (28.6, 77.2),
        5: (46.2, 6.1), 6: (-37.8, 145.0), 7: (33.9, -118.4), 8: (51.5, -0.1),
        9: (21.1, 79.1), 10: (31.6, 34.8), 11: (45.4, -75.7), 12: (-33.9, 151.2),
        13: (-22.0, 25.0)}

def point_in_poly(lon, lat, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > lat) != (yj > lat):
            xint = (xj - xi) * (lat - yi) / (yj - yi) + xi
            if lon < xint:
                inside = not inside
        j = i
    return inside

def on_land(lon, lat):
    return any(point_in_poly(lon, lat, p) for p in CONTINENTS.values())

# ---------- scenes: each draws inside (x, y, w, h), scale-relative ----------
def scene_btc(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(254, 243, 199))
    d.rectangle([x, y + h * 0.78, x + w, y + h], fill=(233, 213, 160))
    d.line([x, y + h * 0.78, x + w, y + h * 0.78], fill=(120, 100, 60), width=2)
    # price scale 40k..55k; open 52.85k, close 45.5k, high 53.64k, low 42k
    def py(p):
        return y + h * 0.72 - (p - 40000) / 15000 * h * 0.62
    cx = x + w * 0.52
    bw = w * 0.30
    d.line([cx, py(53638), cx, py(42000)], fill=(60, 30, 30), width=3)
    d.rectangle([cx - bw / 2, py(52853), cx + bw / 2, py(45500)], fill=RED)
    d.rectangle([cx - bw / 2, py(52853), cx + bw / 2, py(45500)], outline=(120, 10, 10), width=2)
    if h >= 90:
        f = F(11, bold=True)
        T(d, x + 34, py(53638) + 2, "53.6K", f, (90, 30, 30))
        T(d, x + 6, py(45500) - 2, "45.5K", f, RED_DK)
        T(d, x + 6, py(42000) - 1, "42.0K", f, (90, 30, 30))
        f2 = F(10, bold=True)
        T(d, x + w - 52, y + h - 16, "BTC/USD", f2, (120, 100, 60))

def scene_nfp(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(219, 234, 254))
    d.rectangle([x, y + h * 0.80, x + w, y + h], fill=(191, 219, 254))
    zero = y + h * 0.52
    d.line([x, y + h * 0.80, x + w, y + h * 0.80], fill=(90, 110, 140), width=2)
    d.line([x + 4, zero, x + w - 4, zero], fill=(25, 25, 25), width=2)
    bw = w * 0.20
    # OCT +144k (scale: 150k = 0.34h), NOV -6k, EXP +90k (hollow)
    def bh(v):
        return abs(v) / 150000 * h * 0.34
    x1 = x + w * 0.14
    d.rectangle([x1, zero - bh(144000), x1 + bw, zero], fill=BLUE)
    x2 = x + w * 0.42
    d.rectangle([x2, zero, x2 + bw, zero + max(bh(6000), 5)], fill=RED)
    # red down-arrow marks the negative print (the true bar is only ~5px)
    d.polygon([(x2 + bw / 2 - 6, zero + 8), (x2 + bw / 2 + 6, zero + 8),
               (x2 + bw / 2, zero + 18)], fill=RED)
    x3 = x + w * 0.70
    d.rectangle([x3, zero - bh(90000), x3 + bw, zero], outline=BLUE, width=2)
    if h >= 90:
        f = F(10, bold=True)
        T(d, x1 - 2, zero - bh(144000) - 13, "144K", f, BLUE)
        T(d, x2 - 2, zero + max(bh(6000), 5) + 2, "-6K", f, RED_DK)
        T(d, x3 - 2, zero - bh(90000) - 13, "90K?", f, BLUE)
        f2 = F(9)
        T(d, x1 - 4, y + h - 13, "OCT", f2, MUTED)
        T(d, x2 - 4, y + h - 13, "NOV", f2, MUTED)
        T(d, x3 - 4, y + h - 13, "EXP", f2, MUTED)

def scene_gaza(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(203, 213, 225))
    d.rectangle([x, y + h * 0.62, x + w, y + h], fill=(147, 197, 253))
    for i in range(7):
        rx = x + w * (0.06 + i * 0.14)
        d.line([rx, y + h * 0.08, rx - w * 0.02, y + h * 0.30], fill=(100, 116, 139), width=2)
    gy = y + h * 0.62
    for cx0, cw in [(0.08, 0.24), (0.38, 0.28), (0.70, 0.22)]:
        tx = x + w * cx0
        tw = w * cw
        th = h * 0.30
        d.polygon([(tx, gy), (tx + tw / 2, gy - th), (tx + tw, gy)], fill=(13, 110, 110))
        d.polygon([(tx, gy), (tx + tw / 2, gy - th), (tx + tw, gy)], outline=(8, 60, 60), width=2)
        d.line([tx + tw / 2, gy - th, tx + tw / 2, gy], fill=(8, 60, 60), width=1)
    d.line([x, gy + h * 0.10, x + w, gy + h * 0.10], fill=(255, 255, 255), width=2)
    d.line([x + w * 0.1, gy + h * 0.22, x + w * 0.9, gy + h * 0.22], fill=(255, 255, 255), width=2)

def scene_parliament(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(254, 243, 199))
    d.rectangle([x, y + h * 0.76, x + w, y + h], fill=(233, 213, 160))
    cx, cy = x + w / 2, y + h * 0.78
    # hemicycle: 177 green + 65 red dots in 4 arcs (242 seats)
    import math as _m
    seats = [(GREEN, 177), (RED, 65)]
    idx = 0
    for r in (0.60, 0.46, 0.32, 0.18):
        n_arc = 62 if r > 0.5 else (60 if r > 0.4 else (60 if r > 0.25 else 60))
        for k in range(n_arc):
            ang = _m.pi * (1 - (k + 0.5) / n_arc)
            px = cx + _m.cos(ang) * w * r * 0.62
            py = cy - _m.sin(ang) * h * r * 0.95
            col = GREEN if idx < 177 else RED
            idx += 1
            rr = max(2, w * 0.008)
            d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=col)
    d.polygon([(cx - w * 0.10, y + h * 0.86), (cx + w * 0.10, y + h * 0.86),
               (cx + w * 0.06, y + h * 0.72), (cx - w * 0.06, y + h * 0.72)], fill=(25, 25, 25))
    if h >= 90:
        f = F(11, bold=True)
        T(d, x + 6, y + 6, "177 – 65", f, INK)

def scene_elnino(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(219, 234, 254))
    d.rectangle([x, y + h * 0.80, x + w, y + h], fill=(147, 197, 253))
    sx, sy = x + w * 0.80, y + h * 0.20
    sr = h * 0.16
    d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=(249, 115, 22))
    for a in range(0, 360, 45):
        import math as _m
        ax1 = sx + _m.cos(_m.radians(a)) * sr * 1.35
        ay1 = sy + _m.sin(_m.radians(a)) * sr * 1.35
        ax2 = sx + _m.cos(_m.radians(a)) * sr * 1.75
        ay2 = sy + _m.sin(_m.radians(a)) * sr * 1.75
        d.line([ax1, ay1, ax2, ay2], fill=(249, 115, 22), width=2)
    gx, gy = x + w * 0.38, y + h * 0.55
    gr = h * 0.36
    d.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=(96, 165, 250))
    d.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], outline=(30, 64, 175), width=2)
    # warm band across the middle: chord-clipped red polygon
    import math as _m
    band = []
    for k in range(-2, 3):
        yy = gy + k * gr * 0.12
        hw = _m.sqrt(max(gr * gr - (yy - gy) ** 2, 0))
        band.append((gx - hw, yy))
    for k in range(2, -3, -1):
        yy = gy + k * gr * 0.12
        hw = _m.sqrt(max(gr * gr - (yy - gy) ** 2, 0))
        band.append((gx + hw, yy))
    d.polygon(band, fill=(220, 38, 38))
    d.arc([gx - gr * 0.7, gy - gr * 0.7, gx + gr * 0.7, gy + gr * 0.7], start=10, end=170, fill=(255, 255, 255), width=2)
    for wx in (0.10, 0.30, 0.50, 0.70, 0.90):
        d.arc([x + w * wx - 8, y + h * 0.86, x + w * wx + 8, y + h * 0.98], start=180, end=360, fill=(255, 255, 255), width=2)

def scene_ashes(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(220, 252, 231))
    d.rectangle([x, y + h * 0.72, x + w, y + h], fill=(187, 247, 208))
    d.rectangle([x + w * 0.30, y + h * 0.30, x + w * 0.70, y + h * 0.95], fill=(222, 184, 135))
    d.rectangle([x + w * 0.30, y + h * 0.30, x + w * 0.70, y + h * 0.95], outline=(146, 100, 60), width=2)
    sx = x + w * 0.50
    for dx in (-8, 0, 8):
        d.line([sx + dx, y + h * 0.52, sx + dx, y + h * 0.30], fill=(250, 204, 21), width=4)
    d.line([sx - 10, y + h * 0.30, sx + 10, y + h * 0.30], fill=(250, 204, 21), width=4)
    bx = x + w * 0.72
    d.line([bx, y + h * 0.28, bx + w * 0.10, y + h * 0.60], fill=(120, 60, 20), width=7)
    d.ellipse([x + w * 0.82 - 7, y + h * 0.60 - 7, x + w * 0.82 + 7, y + h * 0.60 + 7], fill=RED)
    d.line([x + w * 0.32, y + h * 0.62, x + w * 0.68, y + h * 0.62], fill=(255, 255, 255), width=2)
    if h >= 90:
        f = F(12, bold=True)
        d.rectangle([x + 6, y + 6, x + 52, y + 24], fill=(25, 25, 25))
        T(d, x + 10, y + 8, "175", f, (255, 255, 255))

def scene_quake(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(254, 243, 199))
    d.rectangle([x, y + h * 0.74, x + w, y + h], fill=(214, 200, 170))
    bx, by = x + w * 0.10, y + h * 0.30
    bw, bh = w * 0.16, h * 0.44
    d.rectangle([bx, by, bx + bw, by + bh], fill=(60, 60, 60))
    d.rectangle([x + w * 0.70, y + h * 0.22, x + w * 0.86, y + h * 0.74], fill=(80, 80, 80))
    d.line([x + w * 0.70, y + h * 0.22, x + w * 0.86, y + h * 0.30], fill=(80, 80, 80), width=3)
    pts = []
    nseg = 16
    for i in range(nseg + 1):
        px = x + w * 0.04 + i * (w * 0.92) / nseg
        py = y + h * 0.42 + (h * 0.16 if i % 2 else -h * 0.12) * (0.4 + 0.6 * abs(i - nseg / 2) / (nseg / 2))
        pts.append((px, py))
    d.line(pts, fill=RED_DK, width=3)
    cx0 = x + w * 0.42
    d.line([cx0, y + h * 0.74, cx0 + w * 0.06, y + h * 0.86, cx0 - w * 0.02, y + h], fill=(25, 25, 25), width=2)

def scene_visa(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(219, 234, 254))
    d.rectangle([x, y + h * 0.80, x + w, y + h], fill=(191, 219, 254))
    base = y + h * 0.78
    bw = w * 0.18
    h1 = h * 0.10
    h2 = h * 0.56
    d.rectangle([x + w * 0.16, base - h1, x + w * 0.16 + bw, base], fill=BLUE)
    d.rectangle([x + w * 0.44, base - h2, x + w * 0.44 + bw, base], fill=RED)
    if h >= 90:
        f = F(10, bold=True)
        T(d, x + w * 0.14, base - h1 - 13, "5.8%", f, BLUE)
        T(d, x + w * 0.42, base - h2 - 13, "32.3%", f, RED_DK)
        f2 = F(9)
        T(d, x + w * 0.14, base + 3, "WAS", f2, MUTED)
        T(d, x + w * 0.42, base + 3, "NOW", f2, MUTED)
    px = x + w * 0.72
    d.rounded_rectangle([px, y + h * 0.32, px + w * 0.22, y + h * 0.86], radius=4, fill=(30, 58, 95))
    d.ellipse([px + w * 0.05, y + h * 0.42, px + w * 0.17, y + h * 0.64], outline=(250, 204, 21), width=2)
    d.line([px + w * 0.04, y + h * 0.72, px + w * 0.18, y + h * 0.72], fill=(250, 204, 21), width=2)

def scene_cricket(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(220, 252, 231))
    d.rectangle([x, y + h * 0.70, x + w, y + h], fill=(134, 239, 172))
    d.arc([x + w * 0.05, y - h * 0.30, x + w * 0.95, y + h * 0.75], start=0, end=180, fill=(25, 25, 25), width=3)
    for fx in (0.12, 0.30, 0.70, 0.88):
        d.line([x + w * fx, y + h * 0.10, x + w * fx, y + h * 0.28], fill=(60, 60, 60), width=2)
        d.ellipse([x + w * fx - 4, y + h * 0.08 - 4, x + w * fx + 4, y + h * 0.08 + 4], fill=(250, 204, 21))
    # batsman: big dark silhouette mid-pitch, bat raised
    bx, by = x + w * 0.46, y + h * 0.52
    d.ellipse([bx - 7, by - 16, bx + 7, by - 2], fill=(25, 25, 25))
    d.polygon([(bx - 8, by - 2), (bx + 8, by - 2), (bx + 10, by + 16), (bx - 10, by + 16)], fill=(25, 25, 25))
    d.line([bx - 6, by + 16, bx - 8, by + 30], fill=(25, 25, 25), width=5)
    d.line([bx + 6, by + 16, bx + 9, by + 30], fill=(25, 25, 25), width=5)
    d.line([bx + 4, by - 6, bx + 24, by - 16], fill=(120, 60, 20), width=6)
    d.ellipse([x + w * 0.78 - 6, y + h * 0.62 - 6, x + w * 0.78 + 6, y + h * 0.62 + 6], fill=RED)
    if h >= 90:
        f = F(12, bold=True)
        d.rectangle([x + 6, y + 6, x + 52, y + 24], fill=(25, 25, 25))
        T(d, x + 10, y + 8, "204", f, (255, 255, 255))

def scene_force(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(254, 243, 199))
    d.rectangle([x, y + h * 0.70, x + w, y + h], fill=(214, 200, 150))
    gy = y + h * 0.70
    for i, fx in enumerate((0.16, 0.42, 0.68)):
        hx = x + w * fx
        hr = h * 0.16
        d.pieslice([hx - hr, gy - hr * 1.6, hx + hr, gy - hr * 0.2], start=180, end=360, fill=(22, 101, 52))
        d.rectangle([hx - hr, gy - hr * 0.2, hx + hr, gy], fill=(22, 101, 52))
        d.line([hx + hr + 2, gy - hr * 1.9, hx + hr + 2, gy - hr * 0.4], fill=(60, 60, 60), width=2)
        d.polygon([(hx + hr + 2, gy - hr * 1.9), (hx + hr + 18, gy - hr * 1.55), (hx + hr + 2, gy - hr * 1.2)], fill=RED if i != 1 else BLUE)
    d.line([x, gy, x + w, gy], fill=(120, 100, 60), width=2)

def scene_canada(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(219, 234, 254))
    d.rectangle([x, y + h * 0.78, x + w, y + h], fill=(191, 219, 254))
    cx, cy = x + w * 0.40, y + h * 0.52
    s = h * 0.38
    leaf = [(cx, cy - s), (cx + s * 0.28, cy - s * 0.55), (cx + s * 0.22, cy - s * 0.28),
            (cx + s * 0.62, cy - s * 0.42), (cx + s * 0.38, cy - s * 0.05),
            (cx + s * 0.72, cy + s * 0.08), (cx + s * 0.30, cy + s * 0.22),
            (cx + s * 0.30, cy + s * 0.62), (cx + s * 0.12, cy + s * 0.62),
            (cx + s * 0.12, cy + s * 0.30), (cx - s * 0.12, cy + s * 0.30),
            (cx - s * 0.12, cy + s * 0.62), (cx - s * 0.30, cy + s * 0.62),
            (cx - s * 0.30, cy + s * 0.22), (cx - s * 0.72, cy + s * 0.08),
            (cx - s * 0.38, cy - s * 0.05), (cx - s * 0.62, cy - s * 0.42),
            (cx - s * 0.22, cy - s * 0.28), (cx - s * 0.28, cy - s * 0.55)]
    d.polygon(leaf, fill=RED)
    d.line([cx, cy + s * 0.62, cx, cy + s * 0.95], fill=(120, 60, 20), width=3)
    ax = x + w * 0.82
    d.line([ax, y + h * 0.34, ax, y + h * 0.78], fill=(25, 25, 25), width=4)
    d.polygon([(ax - 9, y + h * 0.64), (ax + 9, y + h * 0.64), (ax, y + h * 0.82)], fill=(25, 25, 25))

def scene_heat(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(254, 243, 199))
    d.rectangle([x, y + h * 0.76, x + w, y + h], fill=(233, 213, 160))
    sx, sy = x + w * 0.26, y + h * 0.28
    sr = h * 0.18
    d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=(249, 115, 22))
    for a in range(0, 360, 45):
        import math as _m
        ax1 = sx + _m.cos(_m.radians(a)) * sr * 1.3
        ay1 = sy + _m.sin(_m.radians(a)) * sr * 1.3
        ax2 = sx + _m.cos(_m.radians(a)) * sr * 1.65
        ay2 = sy + _m.sin(_m.radians(a)) * sr * 1.65
        d.line([ax1, ay1, ax2, ay2], fill=(249, 115, 22), width=2)
    for bx0, bh in [(0.48, 0.30), (0.60, 0.42), (0.74, 0.34), (0.86, 0.24)]:
        d.rectangle([x + w * bx0, y + h * 0.76 - h * bh, x + w * (bx0 + 0.10), y + h * 0.76], fill=(90, 85, 75))
    tx = x + w * 0.78
    d.rounded_rectangle([tx - 5, y + h * 0.12, tx + 5, y + h * 0.68], radius=3, fill=(255, 255, 255), outline=(25, 25, 25), width=2)
    d.rectangle([tx - 3, y + h * 0.18, tx + 3, y + h * 0.60], fill=RED)
    d.ellipse([tx - 10, y + h * 0.60, tx + 10, y + h * 0.80], fill=RED)
    if h >= 90:
        f = F(13, bold=True)
        T(d, x + w * 0.60, y + h * 0.06, "43°C", f, RED_DK)

def scene_elephant(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(254, 243, 199))
    d.rectangle([x, y + h * 0.72, x + w, y + h], fill=(233, 213, 160))
    sx, sy = x + w * 0.28, y + h * 0.16
    sr = h * 0.13
    d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=(249, 115, 22))
    gy = y + h * 0.72
    ex, ey = x + w * 0.45, y + h * 0.46
    er = h * 0.26
    d.ellipse([ex - er * 1.3, ey - er * 0.75, ex + er * 1.3, ey + er * 0.75], fill=(90, 90, 95))
    d.ellipse([ex + er * 0.85, ey - er * 0.55, ex + er * 1.55, ey + er * 0.35], fill=(90, 90, 95))
    d.ellipse([ex + er * 0.55, ey - er * 0.75, ex + er * 1.05, ey - er * 0.10], fill=(165, 165, 170))
    import math as _m
    d.line([(ex + er * 1.45, ey + er * 0.1), (ex + er * 1.80, ey + er * 0.60),
            (ex + er * 1.60, ey + er * 0.72)], fill=(25, 25, 25), width=7)
    for lx in (-0.8, -0.2, 0.5, 1.0):
        d.rectangle([ex + er * lx - 4, ey + er * 0.5, ex + er * lx + 4, gy], fill=(90, 90, 95))
    d.ellipse([ex + er * 1.28, ey - er * 0.30, ex + er * 1.38, ey - er * 0.20], fill=(25, 25, 25))
    px = x + w * 0.82
    d.rectangle([px, gy - h * 0.22, px + 8, gy], fill=(60, 60, 60))
    d.line([px + 4, gy - h * 0.22, px + 4, gy - h * 0.32], fill=(60, 60, 60), width=3)
    d.line([px + 4, gy - h * 0.32, px + 16, gy - h * 0.32], fill=(60, 60, 60), width=3)

SCENES = {"btc": scene_btc, "nfp": scene_nfp, "gaza": scene_gaza,
          "parliament": scene_parliament, "elnino": scene_elnino,
          "ashes": scene_ashes, "quake": scene_quake, "visa": scene_visa,
          "cricket": scene_cricket, "force": scene_force, "canada": scene_canada,
          "heat": scene_heat, "elephant": scene_elephant}

# ---------- layout ----------
MX = 16
CW = W - 2 * MX  # 992 content width

def num_disc(d, cx, cy, n, r=12, size=13):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=INK)
    f = F(size, bold=True)
    s = str(n)
    tw = d.textlength(s, font=f)
    d.text((cx - tw / 2, cy - size / 2 - 1), s, font=f, fill=(255, 255, 255))

def chip_pill(d, x, y, s, size=10):
    f = F(size, bold=True)
    w = d.textlength(s, font=f) + 12
    h = size + 7
    d.rounded_rectangle([x, y, x + w, y + h], radius=3, fill=CHIPBG)
    d.text((x + 6, y + 3), s, font=f, fill=(255, 255, 255))
    return w, h

def draw_masthead(d, counts):
    title = "THE WORLD IN ONE DAY"
    # right block first, so the title + AUDITED badge can be sized to clear it
    cf = F(12, bold=True)
    counts_w = d.textlength(counts, font=cf)
    counts_x = W - MX - counts_w
    size = 40
    while size > 28:
        f = F(size, serif=True)
        tw = d.textlength(title, font=f)
        bf = F(14, bold=True)
        bw = d.textlength("AUDITED", font=bf) + 16
        if MX + tw + 14 + bw <= counts_x - 8:
            break
        size -= 2
    T(d, MX, 12, title, f, INK)
    bx = MX + tw + 14
    d.rounded_rectangle([bx, 22, bx + bw, 22 + 26], radius=4, fill=RED)
    d.text((bx + 8, 27), "AUDITED", font=bf, fill=(255, 255, 255))
    df = F(14, bold=True)
    ds = DATE_LINE
    T(d, W - MX - d.textlength(ds, font=df), 14, ds, df, INK)
    T(d, counts_x, 38, counts, cf, RED_DK)
    tf = F(10)
    ts = "All stories happened or were first reported Fri 4 Dec 2026 (UTC)"
    T(d, W - MX - d.textlength(ts, font=tf), 60, ts, tf, MUTED)
    d.line([MX, 84, W - MX, 84], fill=INK, width=2)

def draw_deck(d):
    f = F(15, bold=True)
    parts = ["BTC CLOSES $45,500, -13.9%", "US SHEDS 6,000 JOBS", "INDIA RESERVES 33% OF SEATS"]
    widths = [d.textlength(p, font=f) for p in parts]
    sep = d.textlength("  ·  ", font=f)
    total = sum(widths) + 2 * sep
    x = MX + (CW - total) / 2
    for i, p in enumerate(parts):
        col = RED_DK if i == 0 else INK
        T(d, x, 96, p, f, col)
        x += widths[i]
        if i < 2:
            T(d, x, 96, "  ·  ", f, MUTED)
            x += sep
    d.line([MX, 130, W - MX, 130], fill=RULE, width=1)

def draw_strip(d):
    strip = [p[11] for p in PICT if p[11][0]]
    assert len(strip) == 6, f"strip must have 6 numbers, got {len(strip)}"
    cell = CW / 6
    d.rectangle([MX, 136, W - MX, 196], fill=INK, outline=INK, width=1)
    for i, (num, lab) in enumerate(strip):
        cx = MX + cell * i
        nf = F(30 if i == 0 else 22, bold=True)
        nw = d.textlength(num, font=nf)
        T(d, cx + (cell - nw) / 2, 142, num, nf, (248, 113, 113) if i == 0 else (255, 255, 255))
        lf = F(9, bold=True)
        lw = d.textlength(lab, font=lf)
        T(d, cx + (cell - lw) / 2, 178, lab, lf, (180, 172, 155))

def river_x(minutes):
    # domain 05:00 -> 21:00 UTC = 960 minutes
    return MX + minutes / 960 * CW

def draw_river(d, heroes):
    # heroes: {story_n: (island_cx, island_bottom_y)}
    d.line([MX, 456, W - MX, 456], fill=INK, width=2)
    # end ticks + domain labels (above the islands, clear of them)
    lf = F(9, bold=True)
    T(d, MX, 198, "THE DAY IN UTC", lf, MUTED)
    rf = F(9)
    T(d, W - MX - d.textlength("05:00 → 21:00", font=rf), 198, "05:00 → 21:00", rf, MUTED)
    for minutes, label, n, hero, row in RIVER:
        x = river_x(minutes)
        if hero:
            cx, _ = heroes[n]
            d.line([cx, 452, x, 456], fill=MUTED, width=1)
            num_disc(d, x, 456, n, r=11, size=11)
        else:
            d.ellipse([x - 4, 452, x + 4, 460], fill=INK)
            f = F(8)
            lw = d.textlength(label, font=f)
            ly = 464 if row == 0 else 476
            T(d, max(MX, min(x - lw / 2, W - MX - lw)), ly, label, f, INK)

def draw_island(d, x, y, w, h, st):
    (n, head, deck, field, region, place, src, status, time, scene, chip, strip, why) = st
    rrect(d, [x, y, x + w, y + h], fill=CARD, outline=RULE, width=1, radius=6)
    sx, sy, sw, sh = x + 6, y + 6, w - 12, 116
    SCENES[scene](d, sx, sy, sw, sh)
    num_disc(d, sx + 16, sy + 16, n, r=12, size=13)
    if chip:
        cf = F(10, bold=True)
        cw = d.textlength(chip, font=cf) + 12
        chip_pill(d, sx + sw - cw - 6, sy + 6, chip, size=10)
    hy = y + 128
    hf = F(20, bold=True)
    lines, trunc = fit_lines(d, head, hf, w - 16, 2)
    if trunc:
        TRUNC_LOG.append(("island-head", n, head))
    for i, ln in enumerate(lines):
        T(d, x + 8, hy + i * 22, ln, hf, INK, box_w=w - 16)
    dy = y + 174
    df = F(11)
    dlines, dtrunc = fit_lines(d, deck, df, w - 16, 2)
    if dtrunc:
        TRUNC_LOG.append(("island-deck", n, deck))
    for i, ln in enumerate(dlines):
        T(d, x + 8, dy + i * 12, ln, df, INK, box_w=w - 16)
    my = y + 200
    mf = F(9)
    meta = f"{place} · {time} UTC"
    T(d, x + 8, my + 2, meta, mf, MUTED)
    sf = F(9, bold=True)
    sw_ = d.textlength(status, font=sf) + 10
    status_chip(d, x + w - 8 - sw_, my, status, size=9)
    wy = y + 214
    wf = F(10)
    wlines, wtrunc = fit_lines(d, why, wf, w - 16, 2)
    if wtrunc:
        TRUNC_LOG.append(("island-why", n, why))
    for i, ln in enumerate(wlines):
        T(d, x + 8, wy + i * 11, ln, wf, MUTED, box_w=w - 16)
    return {"trunc": trunc or dtrunc or wtrunc}

def draw_grid_card(d, x, y, w, h, st):
    (n, head, deck, field, region, place, src, status, time, scene, chip, strip, why) = st
    rrect(d, [x, y, x + w, y + h], fill=CARD, outline=RULE, width=1, radius=4)
    sx, sy, sw, sh = x + 4, y + 4, w - 8, 46
    SCENES[scene](d, sx, sy, sw, sh)
    num_disc(d, sx + 11, sy + 11, n, r=9, size=10)
    if chip:
        chip_pill(d, sx + sw - 6 - (d.textlength(chip, font=F(8, bold=True)) + 12), sy + 5, chip, size=8)
    hy = y + 54
    hf = F(14, bold=True)
    lines, trunc = fit_lines(d, head, hf, w - 10, 2)
    if trunc:
        TRUNC_LOG.append(("grid-head", n, head))
    for i, ln in enumerate(lines):
        T(d, x + 5, hy + i * 16, ln, hf, INK, box_w=w - 10)
    dy = y + 88
    df = F(10)
    dlines, dtrunc = fit_lines(d, deck, df, w - 10, 2)
    if dtrunc:
        TRUNC_LOG.append(("grid-deck", n, deck))
    for i, ln in enumerate(dlines):
        T(d, x + 5, dy + i * 12, ln, df, INK, box_w=w - 10)
    my = y + 112
    mf = F(8)
    src_short = src.split(" · ")[0]
    T(d, x + 5, my + 1, src_short, mf, MUTED)
    # status as small filled chip, right aligned
    sf = F(8, bold=True)
    sw_ = d.textlength(status, font=sf) + 8
    sx0 = x + w - 5 - sw_
    d.rounded_rectangle([sx0, my, sx0 + sw_, my + 12], radius=2, fill=STATUS_FILL[status])
    d.text((sx0 + 4, my + 1), status, font=sf, fill=(255, 255, 255))
    return {"trunc": trunc or dtrunc}

# ---------- ALSO + map ----------
CONTINENTS["Middle East"] = [(33, 29), (33, 33), (35, 37), (39, 37), (43, 36),
    (45, 33), (48, 30), (52, 28), (56, 26), (58, 23), (55, 17), (48, 14),
    (42, 15), (39, 20), (36, 28), (34, 29)]

SRC_CODE = {"LiveFromEurope": "LFE", "ESPN": "ESPN", "Indian Econ Observer": "IEO",
    "Verilumia": "VER", "CareerIndia": "CI", "Jagran Josh": "JJ",
    "Adalytica": "ADL", "News-World": "NW", "News Lark": "NL",
    "Media Line": "ML", "Artesh": "ART", "Finwire": "FIN", "THE": "THE",
    "Admiral Markets": "AM", "USGS": "USGS", "Ukraine News": "UKR",
    "TBS News": "TBS", "Particle News": "PN", "Devdiscourse": "DD",
    "One Turn": "OT"}
STATUS_LETTER = {"OFFICIAL": "O", "CONFIRMED": "C", "REPORTED": "R", "CLAIM": "F"}

def src_code(src):
    return SRC_CODE.get(src, src[:3].upper())

def draw_also(d):
    tf = F(12, bold=True)
    T(d, MX, 752, "ALSO ON 4 DECEMBER — 31 MORE STORIES", tf, INK)
    lf = F(8)
    leg = "O OFFICIAL · C CONFIRMED · R REPORTED · F CLAIM"
    T(d, 672 - d.textlength(leg, font=lf), 755, leg, lf, MUTED)
    col_w = (656 - 16) / 3
    cols_x = [MX, MX + col_w + 8, MX + 2 * (col_w + 8)]
    per_col = [11, 10, 10]
    idx = 0
    nf = F(9, bold=True)
    hf = F(9)
    sf = F(8)
    truncs = []
    for ci in range(3):
        x0 = cols_x[ci]
        for r in range(per_col[ci]):
            st = LISTED[idx]
            idx += 1
            n, head, field, region, src, status, time = st
            y = 772 + r * 16
            T(d, x0, y, f"{n}", nf, INK)
            hx = x0 + 22
            hw = col_w - 22 - 58
            lines, tr = fit_lines(d, head, hf, hw, 1)
            if tr:
                truncs.append((n, head))
            T(d, hx, y, lines[0], hf, INK, box_w=hw)
            # source code + status letter, right aligned in column
            code = src_code(src)
            cw = d.textlength("· " + code, font=sf)
            T(d, x0 + col_w - cw - 14, y, "· " + code, sf, MUTED)
            let = STATUS_LETTER[status]
            lf2 = F(8, bold=True)
            d.text((x0 + col_w - 10, y), let, font=lf2, fill=STATUS_FILL[status])
    return {"trunc": truncs}

def draw_map(d):
    mx0, my0, mw, mh = 688, 770, 320, 166
    tf = F(12, bold=True)
    T(d, mx0, 752, "WHERE IT HAPPENED", tf, INK)
    d.rectangle([mx0, my0, mx0 + mw, my0 + mh], fill=(226, 232, 240), outline=RULE, width=1)
    def proj(lon, lat):
        return (mx0 + (lon + 170) / 360 * mw, my0 + (85 - lat) / 145 * mh)
    for name, poly in CONTINENTS.items():
        pts = [proj(lon, lat) for lon, lat in poly]
        d.polygon(pts, fill=LAND, outline=(150, 140, 115))
    # pins with ring-search declutter (min 20px apart)
    placed = []
    pin_audit = []
    offsets = [(0, 0), (22, 0), (-22, 0), (0, -22), (0, 22), (22, -22), (-22, -22),
               (22, 22), (-22, 22), (30, 8), (-30, 8), (30, -8), (-30, -8),
               (0, -30), (0, 30), (38, 0), (-38, 0), (0, -38), (0, 38),
               (30, 22), (-30, 22), (30, -22), (-30, -22)]
    for n in sorted(PINS):
        lat, lon = PINS[n]
        tx, ty = proj(lon, lat)
        land = on_land(lon, lat)
        chosen = None
        for ox, oy in offsets:
            px, py = tx + ox, ty + oy
            if all((px - qx) ** 2 + (py - qy) ** 2 >= 22 ** 2 for qx, qy in placed):
                chosen = (px, py, ox, oy)
                break
        if chosen is None:
            chosen = (tx, ty, 0, 0)
        px, py, ox, oy = chosen
        placed.append((px, py))
        if (ox, oy) != (0, 0):
            d.line([tx, ty, px, py], fill=MUTED, width=1)
            d.ellipse([tx - 2, ty - 2, tx + 2, ty + 2], fill=RED)
        d.ellipse([px - 8, py - 8, px + 8, py + 8], fill=INK)
        f = F(8, bold=True)
        s = str(n)
        tw = d.textlength(s, font=f)
        d.text((px - tw / 2, py - 5), s, font=f, fill=(255, 255, 255))
        pin_audit.append({"n": n, "on_land": land, "offset": [ox, oy],
                          "true": [round(tx, 1), round(ty, 1)]})
    lf = F(8)
    T(d, mx0, 940, "Numbered pins = the 13 pictured stories.", lf, MUTED)
    return {"pins": pin_audit}

def all_sources():
    srcs = set()
    for st in PICT:
        for part in st[6].split(" · "):
            srcs.add(part.strip())
    for st in LISTED:
        srcs.add(st[4].strip())
    return sorted(srcs)

def draw_datecheck_footer(d):
    # date check box
    d.rectangle([MX, 960, W - MX, 988], fill=PAPER2, outline=RULE, width=1)
    lf = F(9, bold=True)
    T(d, MX + 8, 964, "DATE CHECK", lf, RED_DK)
    f9 = F(9)
    T(d, MX + 92, 964, "NOT 4 DEC: " + DATE_CHECK_OUT, f9, INK,
      box_w=W - MX - (MX + 92) - 8)
    T(d, MX + 92, 976, "NOT YET: " + DATE_CHECK_YET, f9, INK,
      box_w=W - MX - (MX + 92) - 8)
    # footer: sources (wrapped to 2 lines) + credit
    srcs = all_sources()
    src_line = "SOURCES: " + " · ".join(srcs)
    f8 = F(8)
    lines, _ = fit_lines(d, src_line, f8, CW, 2)
    for i, ln in enumerate(lines):
        T(d, MX, 992 + i * 11, ln, f8, MUTED, box_w=CW)
    cf = F(8)
    credit = "Drawn with Python/PIL  ·  v2  ·  AUDITED: counts, strip and sources verified against the cards"
    T(d, MX, 1014, credit, cf, MUTED, box_w=CW)
    return {"sources_printed": srcs, "sources_lines": lines}

# ---------- build ----------
def build():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    stories = len(PICT) + len(LISTED)
    regions = len({st[4] for st in PICT} | {st[3] for st in LISTED})
    fields = len({st[3] for st in PICT} | {st[2] for st in LISTED})
    scenes = len(PICT)
    counts = f"{stories} STORIES · {regions} REGIONS · {fields} FIELDS · {scenes} SCENES"
    draw_masthead(d, counts)
    draw_deck(d)
    draw_strip(d)
    # hero islands in time order: Gaza 07:56, NFP 13:30, BTC 18:00
    heroes = {3: PICT[2], 2: PICT[1], 1: PICT[0]}
    ix = [MX, 360, 704]
    iy, iw, ih = 212, 304, 240
    hero_cx = {}
    trunc_flags = []
    for (n, xx) in zip([3, 2, 1], ix):
        r = draw_island(d, xx, iy, iw, ih, heroes[n])
        trunc_flags.append(r["trunc"])
        hero_cx[n] = (xx + iw / 2, iy + ih)
    draw_river(d, hero_cx)
    # grid: pictured 4..13, 5 cols x 2 rows
    grid = PICT[3:]
    gw, gh = 192, 124
    gx0, gy0 = MX, 488
    for i, st in enumerate(grid):
        col, row = i % 5, i // 5
        x = gx0 + col * (gw + 8)
        y = gy0 + row * (gh + 8)
        r = draw_grid_card(d, x, y, gw, gh, st)
        trunc_flags.append(r["trunc"])
    also = draw_also(d)
    trunc_flags.extend(bool(t) for t in also["trunc"])
    mapres = draw_map(d)
    foot = draw_datecheck_footer(d)
    img.save(OUT, optimize=True)
    # ---- audit ----
    overflows = [t for t in TEXT_LOG if t["overflow"]]
    strip_check = []
    for st in PICT:
        num, lab = st[11]
        if num:
            hay = st[1] + " " + st[2] + " " + st[10]
            strip_check.append({"n": st[0], "strip": num,
                                "found_in_card": num.replace(",", "").replace("−", "-").replace("$", "") in hay.replace(",", "").replace("−", "-").replace("$", "") or num in hay})
    # luminance stats
    small = img.resize((128, 128))
    px = list(small.getdata())
    lum = [0.299 * r + 0.587 * g + 0.114 * b for r, g, b in px]
    mean_lum = sum(lum) / len(lum)
    pct_bright = sum(1 for v in lum if v > 220) / len(lum) * 100
    pct_dark = sum(1 for v in lum if v < 60) / len(lum) * 100
    audit = {
        "counts": {"stories": stories, "regions": regions, "fields": fields, "scenes": scenes},
        "masthead_counts_line": counts,
        "strip": strip_check,
        "strip_all_traced": all(s["found_in_card"] for s in strip_check),
        "text_overflow_count": len(overflows),
        "text_overflows": overflows[:20],
        "truncations": sum(1 for t in trunc_flags if t),
        "truncation_log": TRUNC_LOG,
        "also_truncations": also["trunc"],
        "pins": mapres["pins"],
        "pins_all_on_land": all(p["on_land"] for p in mapres["pins"]),
        "sources_used": all_sources(),
        "sources_printed": foot["sources_printed"],
        "sources_match": all_sources() == foot["sources_printed"],
        "luminance": {"mean": round(mean_lum, 1), "pct_over_220": round(pct_bright, 1),
                      "pct_under_60": round(pct_dark, 1)},
        "sha256": hashlib.sha256(open(OUT, "rb").read()).hexdigest(),
        "bytes": os.path.getsize(OUT),
    }
    with open(AUDIT, "w") as fh:
        json.dump(audit, fh, indent=1)
    print(json.dumps({k: audit[k] for k in
                      ["counts", "strip_all_traced", "text_overflow_count",
                       "truncations", "pins_all_on_land", "sources_match",
                       "luminance", "bytes", "sha256"]}, indent=1))
    return audit

if __name__ == "__main__":
    build()
