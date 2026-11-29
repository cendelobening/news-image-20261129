#!/usr/bin/env python3
"""THE WORLD TODAY -- Sunday 29 November 2026.

Draws a newspaper front page summing up the day's world news, using
only the Python standard library (zlib + struct for the PNG encoder).
Deterministic: no clock, no randomness, no network, no external files.

Stories (all first reported on Sunday 29 November 2026):
  1. Taiwan: opposition KMT wins 11 of 22 local races; the nuclear
     referendum passes, 62% voting yes.
  2. Spain: snap general election today -- 38.7m voters, 350 seats.
  3. California: magnitude 5.0 quake off the coast, felt across L.A.
  4. Afghanistan: blast at a depot beside a school in Kunar kills 10,
     wounds 110, mostly children.
  Also: Spain reach the Davis Cup final; Gukesh-Sindarov level 2-2;
  two Italians killed in a drone attack in Kuwait.
"""

import os
import struct
import zlib

W, H = 1024, 1024

PAPER = (246, 241, 229)   # newsprint cream
INK = (18, 18, 18)        # near-black ink
RED = (176, 42, 32)       # headline accent red
BLUE = (28, 61, 110)      # dark blue accent
GREY = (110, 105, 95)     # muted grey
YELLOW = (245, 197, 66)   # Spain flag yellow
FLAGRED = (198, 40, 32)   # Spain flag red
WHITE = (255, 255, 255)

# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 bits, '#' = ink.
_G = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11100", "10010", "10001", "10001", "10001", "10010", "11100"),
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
    'W': ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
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
    '?': ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '+': ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    '*': ("00000", "10101", "01110", "10101", "00000", "00000", "00000"),
    '\u2022': ("00000", "00000", "01100", "01100", "01100", "00000", "00000"),
    '\u2014': ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
}


def text_width(s, scale):
    return len(s) * 6 * scale - scale


# ------------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg) * (w * h)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def rect(self, x0, y0, x1, y1, c):
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            for x in range(max(0, x0), min(self.w, x1 + 1)):
                self.set(x, y, c)

    def hline(self, x0, x1, y, c, t=1):
        for yy in range(y, y + t):
            for x in range(x0, x1 + 1):
                self.set(x, yy, c)

    def vline(self, x, y0, y1, c, t=1):
        for xx in range(x, x + t):
            for y in range(y0, y1 + 1):
                self.set(xx, y, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        x, y = x0, y0
        while True:
            for a in range(t):
                for b in range(t):
                    self.set(x + a, y + b, c)
            if x == x1 and y == y1:
                return
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def circle(self, cx, cy, r, c, fill=True):
        for y in range(cy - r, cy + r + 1):
            for x in range(cx - r, cx + r + 1):
                d = (x - cx) ** 2 + (y - cy) ** 2
                if fill and d <= r * r:
                    self.set(x, y, c)
                elif not fill and abs(d - r * r) <= r:
                    self.set(x, y, c)

    def ring(self, cx, cy, r, c, t=3):
        for k in range(t):
            self.circle(cx, cy, r - k, c, fill=False)

    def text(self, s, x, y, scale, c, align="left"):
        s = s.upper()
        w = text_width(s, scale)
        if align == "center":
            x -= w // 2
        elif align == "right":
            x -= w
        cx = x
        for ch in s:
            g = _G.get(ch, _G[' '])
            for row in range(7):
                bits = g[row]
                for col in range(5):
                    if bits[col] == '1':
                        self.rect(cx + col * scale, y + row * scale,
                                  cx + col * scale + scale - 1,
                                  y + row * scale + scale - 1, c)
            cx += 6 * scale
        return x + w

    def wrap(self, s, x, y, maxw, scale, c, leading=None):
        """Word-wrap text; returns y after the last line."""
        if leading is None:
            leading = 9 * scale
        words = s.split()
        line = ""
        for wd in words:
            trial = (line + " " + wd).strip()
            if text_width(trial, scale) <= maxw or not line:
                line = trial
            else:
                self.text(line, x, y, scale, c)
                y += leading
                line = wd
        if line:
            self.text(line, x, y, scale, c)
            y += leading
        return y


# ------------------------------------------------------------- scene pieces
def draw_ballot_box(cv, x, y, w, h, body, lid, label=None):
    """A ballot box with a ballot paper sliding into its slot."""
    # ballot paper, tilted, sticking out of the slot
    bx, by = x + w // 2 - 34, y - 66
    cv.line(bx, by + 78, bx + 8, by - 6, INK, 2)
    cv.line(bx + 8, by - 6, bx + 76, by + 2, INK, 2)
    cv.line(bx + 76, by + 2, bx + 68, by + 86, INK, 2)
    cv.line(bx + 68, by + 86, bx, by + 78, INK, 2)
    cv.rect(bx + 2, by + 2, bx + 74, by + 84, WHITE)
    # check mark on the ballot
    cv.line(bx + 14, by + 46, bx + 28, by + 64, RED, 5)
    cv.line(bx + 28, by + 64, bx + 58, by + 22, RED, 5)
    # lid with slot
    cv.rect(x - 8, y, x + w + 8, y + 22, lid)
    cv.rect(x + w // 2 - 46, y + 8, x + w // 2 + 46, y + 14, INK)
    # body
    cv.rect(x, y + 22, x + w, y + h, body)
    cv.rect(x, y + 22, x + w, y + h, INK)  # placeholder overwritten below
    cv.rect(x + 3, y + 25, x + w - 3, y + h - 3, body)
    if label:
        cv.text(label, x + w // 2, y + h // 2 + 8, 4, WHITE, align="center")


def draw_flag_spain(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h // 4, FLAGRED)
    cv.rect(x, y + h // 4, x + w, y + 3 * h // 4, YELLOW)
    cv.rect(x, y + 3 * h // 4, x + w, y + h, FLAGRED)
    cv.rect(x, y, x + w, y + h, INK)  # outline trick: redraw below
    cv.rect(x + 2, y + 2, x + w - 2, y + h // 4 - 1, FLAGRED)
    cv.rect(x + 2, y + h // 4 + 1, x + w - 2, y + 3 * h // 4 - 1, YELLOW)
    cv.rect(x + 2, y + 3 * h // 4 + 1, x + w - 2, y + h - 2, FLAGRED)


def draw_quake(cv, x, y, w, h):
    """Three shaking buildings, a red zig-zag crack, jagged ground."""
    base = y + h - 26
    heights = [120, 160, 100]
    bw = w // 3 - 14
    for i, hh in enumerate(heights):
        bx = x + 8 + i * (bw + 14)
        cv.rect(bx, base - hh, bx + bw, base, INK)
        cv.rect(bx + 3, base - hh + 3, bx + bw - 3, base - 3, PAPER)
        # windows
        for wy in range(base - hh + 16, base - 14, 26):
            for wx in range(bx + 12, bx + bw - 10, 24):
                cv.rect(wx, wy, wx + 12, wy + 12, BLUE)
    # red crack through the middle building
    cx = x + w // 2
    pts = [(cx - 50, base - 160), (cx - 24, base - 128), (cx - 44, base - 96),
           (cx - 14, base - 64), (cx - 36, base - 32), (cx - 8, base - 8)]
    for a, b in zip(pts, pts[1:]):
        cv.line(a[0], a[1], b[0], b[1], RED, 5)
    # jagged ground crack
    gx = x + 6
    gy = base + 4
    while gx < x + w - 20:
        nx = gx + 26
        ny = gy + (5 if (gx // 26) % 2 == 0 else -3)
        cv.line(gx, gy, nx, ny, INK, 3)
        gx, gy = nx, ny


def draw_school(cv, x, y, w, h):
    """A small schoolhouse with smoke and a crack in its wall."""
    base = y + h - 6
    # smoke puffs
    for cx, cy, r in ((x + w - 30, y + 14, 15), (x + w - 58, y + 26, 19),
                      (x + w - 8, y + 28, 11)):
        cv.circle(cx, cy, r, GREY)
    # walls
    cv.rect(x + 14, y + 52, x + w - 14, base, INK)
    cv.rect(x + 17, y + 55, x + w - 17, base - 3, PAPER)
    # roof: peak above the walls
    cv.line(x + 4, y + 56, x + w // 2, y + 16, INK, 5)
    cv.line(x + w // 2, y + 16, x + w - 4, y + 56, INK, 5)
    # red crack down the wall
    cv.line(x + 34, y + 58, x + 48, y + 74, RED, 4)
    cv.line(x + 48, y + 74, x + 36, y + 90, RED, 4)
    # door and windows
    cv.rect(x + w // 2 - 14, base - 40, x + w // 2 + 14, base - 3, INK)
    cv.rect(x + 30, y + 66, x + 58, y + 88, BLUE)
    cv.rect(x + w - 58, y + 66, x + w - 30, y + 88, BLUE)


# ------------------------------------------------------------------- the page
def draw_page():
    cv = Canvas(W, H, PAPER)
    M = 28
    R = W - M  # right edge of content

    # ---- masthead ----
    cv.text("THE WORLD TODAY", W // 2, 30, 8, INK, align="center")
    cv.hline(M, R, 100, INK, 4)
    cv.hline(M, R, 108, INK, 1)
    cv.text("SUNDAY 29 NOVEMBER 2026", W // 2, 122, 3, RED, align="center")
    cv.text("ONE DAY'S NEWS - IN ONE PICTURE", W // 2, 152, 2, GREY,
            align="center")
    cv.hline(M, R, 176, INK, 2)

    # ---- lead story: Taiwan ----
    cv.text("LEAD STORY - TAIWAN", M, 194, 2, RED)
    cv.text("TAIWAN VOTES", M, 220, 5, INK)
    cv.text("FOR CHANGE", M, 262, 5, INK)
    cv.hline(M, 600, 316, RED, 3)
    y = 336
    y = cv.wrap("KMT WINS 11 OF 22 MAYOR AND COUNTY RACES IN LOCAL POLLS.",
                M, y, 560, 3, INK)
    y += 6
    y = cv.wrap("NUCLEAR REFERENDUM PASSES: 62% VOTE YES TO KEEP ATOMIC POWER.",
                M, y, 560, 3, INK)
    y += 10
    cv.wrap("VOTERS BACK THE OPPOSITION AND A RETURN TO NUCLEAR ENERGY.",
            M, y, 560, 2, GREY)
    y += 34
    cv.wrap("POLLS CLOSED SATURDAY; RESULTS OUT SUNDAY.", M, y, 560, 2, GREY)
    # lead visual: ballot box + 62% YES badge
    draw_ballot_box(cv, 660, 300, 250, 150, BLUE, INK, label="VOTE")
    cv.rect(640, 470, 996, 536, RED)
    cv.text("62% SAY YES", 818, 488, 4, WHITE, align="center")

    cv.hline(M, R, 560, INK, 2)

    # ---- row 2: Spain | California quake ----
    # left panel
    cv.text("SPAIN VOTES TODAY", M, 580, 4, INK)
    draw_flag_spain(cv, M + 6, 640, 200, 84)
    draw_ballot_box(cv, 300, 700, 130, 74, INK, INK, label="VOTE")
    cv.wrap("SNAP ELECTION: 38.7M VOTERS, 350 SEATS, 176 FOR A MAJORITY.",
            M, 792, 452, 2, INK)
    cv.vline(508, 576, 836, INK, 2)
    # right panel
    cv.text("QUAKE SHAKES L.A.", 532, 580, 4, INK)
    draw_quake(cv, 532, 636, 464, 164)
    cv.wrap("MAGNITUDE 5.0 OFF THE CALIFORNIA COAST, FELT ACROSS "
            "LOS ANGELES.", 532, 800, 452, 2, INK)

    cv.hline(M, R, 844, INK, 2)

    # ---- row 3: Afghanistan ----
    cv.text("AFGHANISTAN", M, 858, 2, RED)
    cv.text("SCHOOL BLAST KILLS 10", M, 878, 4, INK)
    draw_school(cv, 830, 866, 166, 96)
    cv.wrap("EXPLOSION AT A DEPOT BESIDE A SCHOOL IN KUNAR: 110 HURT, "
            "MOSTLY CHILDREN.", M, 916, 780, 3, INK)

    cv.hline(M, R, 968, INK, 2)
    cv.text("ALSO: SPAIN INTO DAVIS CUP FINAL - GUKESH 2-2 - TWO ITALIANS "
            "KILLED IN KUWAIT", W // 2, 980, 2, GREY, align="center")
    return cv


# ------------------------------------------------------------------ PNG out
def png_bytes(cv):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * cv.w * 3:(y + 1) * cv.w * 3]
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    data = png_bytes(draw_page())
    with open(path, "wb") as f:
        f.write(data)
    os.chmod(path, 0o644)
    print(f"wrote {path} ({len(data)} bytes)")


if __name__ == "__main__":
    main()
