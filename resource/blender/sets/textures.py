"""Melukis semua tekstur kecil buat set interior. Jalankan pakai python venv:

    ~/.venvs/tools/bin/python resource/blender/sets/textures.py

Hasilnya tex/<set>_atlas.png + tex/atlas.json (letak tiap gambar), dan beberapa
pola berulang tex/tile_*.png. Satu atlas per set supaya semua kertas, label, dan
poster cukup satu material.
"""
import json
import math
import random
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

OUT = Path(__file__).parent / "tex"
SS = 3  # digambar 3x lalu dikecilkan, biar tepinya halus
SUP = "/System/Library/Fonts/Supplemental/"
FONTS = dict(
    round=(SUP + "Arial Rounded Bold.ttf", 0),
    hand=("/System/Library/Fonts/MarkerFelt.ttc", 0),
    marker=("/System/Library/Fonts/MarkerFelt.ttc", 1),
    note=(SUP + "ChalkboardSE.ttc", 2),
    sans=("/System/Library/Fonts/Avenir Next.ttc", 0),
    cond=("/System/Library/Fonts/Avenir Next Condensed.ttc", 0),
)
INK, CREAM, WHITE = "#3A302C", "#F3E3C7", "#FAF3E8"
RED, TEAL, MUST, ORANGE = "#B5483A", "#4E9A94", "#E0A63A", "#D9773F"
MINT, PEACH, BLUE, MOSS, PLUM = "#BFD8C2", "#EFC2A0", "#A9C6D3", "#6E8052", "#6B4A63"
LEAF, WOOD, ROOF, GREY = "#7FA35B", "#9A6A42", "#C4623F", "#B9AFA3"

ART = {"kamar": {}, "warung": {}, "kantor": {}, "minimarket": {}}


class Pad:
    """Kanvas kecil dengan koordinat piksel akhir, tapi dilukis di ukuran besar."""

    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.im = Image.new("RGB", (w * SS, h * SS), bg)
        self.d = ImageDraw.Draw(self.im)

    def _s(self, xs):
        return [x * SS for x in xs]

    def rect(self, x, y, w, h, fill=None, r=0, line=None, lw=2):
        self.d.rounded_rectangle(self._s([x, y, x + w, y + h]), r * SS, fill=fill, outline=line, width=int(lw * SS))

    def oval(self, cx, cy, rx, ry=None, fill=None, line=None, lw=2):
        ry = ry or rx
        self.d.ellipse(self._s([cx - rx, cy - ry, cx + rx, cy + ry]), fill=fill, outline=line, width=int(lw * SS))

    def poly(self, pts, fill):
        self.d.polygon([(x * SS, y * SS) for x, y in pts], fill=fill)

    def line(self, pts, fill=INK, lw=2):
        self.d.line([(x * SS, y * SS) for x, y in pts], fill=fill, width=int(lw * SS), joint="curve")

    def text(self, x, y, s, size, fill=INK, font="round", anchor="mm", fit=None, rot=0):
        path, idx = FONTS[font]
        size = size * SS
        f = ImageFont.truetype(path, int(size), index=idx)
        if fit:
            while f.getlength(s) > fit * SS and size > 8:
                size *= 0.95
                f = ImageFont.truetype(path, int(size), index=idx)
        if rot:
            layer = Image.new("L", self.im.size, 0)
            ImageDraw.Draw(layer).text((x * SS, y * SS), s, 255, font=f, anchor=anchor)
            layer = layer.rotate(rot, center=(x * SS, y * SS), resample=Image.BICUBIC)
            self.im.paste(Image.new("RGB", self.im.size, fill), (0, 0), layer)
        else:
            self.d.text((x * SS, y * SS), s, fill, font=f, anchor=anchor)

    def done(self):
        return self.im.resize((self.w, self.h), Image.LANCZOS)


def art(set_, name, w, h, bg):
    def wrap(fn):
        p = Pad(w, h, bg)
        fn(p)
        ART[set_][name] = p.done()
        return fn
    return wrap


def share(name, src, dst):
    ART[dst][name] = ART[src][name]


# ---------------------------------------------------------------- lukisan umum
def hills(p, x, y, w, h, sky="#CFE3DF"):
    p.rect(x, y, w, h, sky)
    p.oval(x + w * .78, y + h * .25, h * .11, fill="#F6D58C")
    p.poly([(x, y + h * .62), (x + w * .28, y + h * .2), (x + w * .55, y + h * .62)], "#93B4A8")
    p.poly([(x + w * .35, y + h * .62), (x + w * .65, y + h * .34), (x + w, y + h * .62)], "#A8C3AE")
    for i, c in enumerate(("#8FB06A", "#A9BF6E", "#7FA35B", "#94AF62")):
        yy = y + h * (.55 + i * .115)
        pts = [(x + w * t / 12, yy + math.sin(t * .9 + i * 2) * h * .025) for t in range(13)]
        p.poly(pts + [(x + w, y + h), (x, y + h)], c)


def face(p, cx, cy, r, skin, hair=None, veil=None, shirt=MOSS, bun=False):
    p.d.pieslice(p._s([cx - r * 1.35, cy + r * .75, cx + r * 1.35, cy + r * 3.6]), 180, 360, fill=shirt)
    if veil:
        p.oval(cx, cy + r * .12, r * 1.25, r * 1.32, fill=veil)
        p.poly([(cx - r * 1.1, cy + r * .5), (cx + r * 1.1, cy + r * .5), (cx + r * .5, cy + r * 1.9), (cx - r * .5, cy + r * 1.9)], veil)
        p.oval(cx, cy + r * .05, r * .88, r * .92, fill=skin)
    else:
        if bun:
            p.oval(cx + r * 1.0, cy - r * .6, r * .42, fill=hair)
        p.oval(cx, cy - r * .16, r * 1.1, r * 1.08, fill=hair)
        p.oval(cx, cy + r * .14, r * .95, r * .9, fill=skin)
        p.d.pieslice(p._s([cx - r * 1.02, cy - r * 1.1, cx + r * 1.02, cy + r * .55]), 188, 352, fill=hair)
    for s in (-1, 1):
        p.oval(cx + s * r * .34, cy + r * .12, r * .09, r * .12, fill=INK)
        p.oval(cx + s * r * .55, cy + r * .38, r * .16, r * .1, fill="#DE8F6E")
    p.d.arc(p._s([cx - r * .3, cy + r * .15, cx + r * .3, cy + r * .6]), 20, 160, fill=INK, width=int(r * .09 * SS))


def month(p, x, y, w, h, start=2, days=31, marks=()):
    cw, ch = w / 7, h / 7
    for i, n in enumerate("MSSRKJS"):
        p.text(x + cw * (i + .5), y + ch * .5, n, ch * .62, RED if i == 0 else INK)
    for d in range(1, days + 1):
        c = (d - 1 + start) % 7
        r = (d - 1 + start) // 7 + 1
        cx, cy = x + cw * (c + .5), y + ch * (r + .5)
        if d in marks:
            p.oval(cx, cy, cw * .48, ch * .48, line=RED, lw=2)
        p.text(cx, cy, str(d), ch * .6, RED if c == 0 else INK)


# ---------------------------------------------------------------- kamar Jaya
@art("kamar", "calendar", 260, 360, WHITE)
def _(p):
    hills(p, 0, 0, 260, 130)
    p.text(130, 24, "TOKO BERAS REJEKI", 17, RED)
    p.rect(0, 130, 260, 40, TEAL)
    p.text(130, 151, "DESEMBER", 25, WHITE)
    month(p, 10, 176, 240, 158, marks=(5, 25))
    p.text(130, 346, "tgl 5 BAYAR KOS!!", 17, RED, "hand")


@art("kamar", "photo", 320, 240, "#D9E6DA")
def _(p):
    hills(p, 0, 0, 320, 240)
    face(p, 112, 108, 30, "#CF9163", veil="#EFE0C2", shirt="#9DB38E")
    face(p, 212, 100, 30, "#B97A4E", hair="#8C8782", shirt="#F3E3C7")
    face(p, 62, 158, 26, "#CF9163", hair=INK, shirt=MUST, bun=True)
    face(p, 162, 158, 28, "#CF9163", hair=INK, shirt=MOSS)


def window_bar(p, title, color=TEAL):
    p.rect(0, 0, p.w, 26, color)
    for i, c in enumerate((RED, MUST, LEAF)):
        p.oval(14 + i * 16, 13, 5, fill=c)
    p.text(p.w / 2 + 20, 13, title, 13, WHITE, fit=p.w - 110)


@art("kamar", "laptop", 420, 270, "#F6EFE2")
def _(p):
    window_bar(p, "laporan_FINAL_fix_banget(3).docx")
    p.rect(0, 26, 420, 24, "#E4DCCB")
    for i in range(9):
        p.rect(12 + i * 26, 31, 17, 13, "#C9BFAE", 3)
    p.rect(70, 62, 280, 230, WHITE, 3)
    p.text(210, 84, "Laporan Mingguan", 18, INK, "sans")
    random.seed(4)
    for i in range(9):
        p.rect(92, 104 + i * 15, 236 - random.randint(0, 90), 6, "#C7BBAA", 3)
    p.rect(300, 170, 108, 88, "#DDEBDD", 8)
    p.text(354, 188, "Ibu", 13, MOSS, "sans")
    p.text(354, 210, "Udah makan", 13, INK, "sans")
    p.text(354, 227, "belum, Nak?", 13, INK, "sans")


@art("kamar", "phone", 120, 220, "#33413F")
def _(p):
    p.text(60, 44, "22:47", 30, WHITE, "sans")
    p.rect(10, 78, 100, 40, "#F3E3C7", 8)
    p.text(60, 90, "Ibu", 13, MOSS)
    p.text(60, 106, "Nak, tidur ya", 12, INK, "sans")
    p.rect(10, 126, 100, 40, "#E8C9A8", 8)
    p.text(60, 138, "Bu Endang", 12, RED)
    p.text(60, 154, "Kos kapan?", 12, INK, "sans")


for i, (bg, a, b, c) in enumerate(((MUST, "MI GEMBIRA", "RASA SOTO", RED), (RED, "MI GEMBIRA", "GORENG PEDAS", MUST),
                                   (LEAF, "MI GEMBIRA", "AYAM BAWANG", WHITE))):
    @art("kamar", f"noodle_{i}", 130, 160, bg)
    def _(p):
        for k in range(22):
            for yy in (0, 153):
                p.rect(k * 6, yy, 3, 7, WHITE)
        p.rect(8, 16, 114, 34, WHITE, 10)
        p.text(65, 33, a, 18, RED if bg != RED else INK, fit=104)
        p.oval(65, 98, 46, 30, fill=WHITE)
        p.oval(65, 94, 40, 23, fill="#EBC25C")
        for k in range(7):
            p.d.arc(p._s([34 + k * 6, 80, 60 + k * 6, 104]), 0, 300, fill="#D29A33", width=5)
        p.oval(78, 88, 11, 9, fill=WHITE)
        p.oval(78, 88, 6, 5, fill=ORANGE)
        p.text(65, 141, b, 14, WHITE if bg != LEAF else INK, fit=112)


@art("kamar", "box_label", 260, 150, "#F0E2C6")
def _(p):
    p.rect(5, 5, 250, 140, line=INK, lw=2, r=4)
    p.text(16, 34, "Buat: JAYA", 27, INK, "hand", "lm")
    p.text(16, 68, "Dari: Ibu", 25, INK, "hand", "lm")
    p.text(16, 108, "Rendang + sambel.", 21, RED, "hand", "lm")
    p.text(16, 130, "Jangan dibanting!", 18, RED, "hand", "lm")


@art("kamar", "poster", 260, 370, "#35505A")
def _(p):
    p.oval(130, 150, 82, fill="#E9A24C")
    p.oval(130, 150, 66, fill="#F2C46D")
    p.poly([(0, 370), (0, 236), (60, 196), (120, 246), (178, 190), (260, 252), (260, 370)], "#243A42")
    for i, (x, h) in enumerate(((20, 60), (52, 96), (84, 72), (160, 104), (196, 78), (228, 92))):
        p.rect(x, 262 - h, 24, 120, "#2C464F", 2)
        for k in range(5):
            p.rect(x + 6, 270 - h + k * 14, 5, 6, "#F2C46D", 1)
    p.text(130, 34, "SENJA DI", 28, WHITE)
    p.text(130, 62, "STASIUN", 28, WHITE)
    p.text(130, 306, "KONSER GANG", 22, MUST)
    p.text(130, 332, "gratis, bawa tikar", 17, WHITE, "hand")


for n, bg, lines in (("sticky_a", "#F2D06B", ("telp Ibu", "malem ini!")), ("sticky_b", "#F0AE8E", ("beli galon", "+ sabun")),
                     ("sticky_c", "#BBD6A2", ("nabung", "dikit2"))):
    @art("kamar", n, 110, 110, bg)
    def _(p):
        p.text(55, 42, lines[0], 25, INK, "hand", fit=96)
        p.text(55, 72, lines[1], 25, INK, "hand", fit=96)


@art("kamar", "goals", 200, 270, WHITE)
def _(p):
    for i in range(8):
        p.line([(10, 58 + i * 27), (190, 58 + i * 27)], "#BFD0D6", 1)
    p.line([(26, 0), (26, 270)], "#E0A39A", 1)
    p.text(108, 30, "TARGET JAYA", 23, RED, "marker")
    for i, (t, ok) in enumerate((("dapet kerja", 1), ("kirim uang ke Ibu", 1), ("makan sayur", 0), ("tidur jam 10", 0), ("nabung 1 juta", 0), ("pulang lebaran", 0))):
        y = 72 + i * 30
        p.rect(34, y - 7, 14, 14, line=INK, lw=2, r=2)
        if ok:
            p.line([(35, y), (41, y + 6), (53, y - 12)], RED, 3)
        p.text(56, y, t, 19, INK, "hand", "lm", fit=136)


@art("kamar", "books", 260, 110, WHITE)
def _(p):
    # Lima punggung buku berjajar, dipotong pas dipasang ke tiap bukunya.
    for i, (c, t) in enumerate(((TEAL, "CARA HEMAT"), (RED, "KAMUS"), (MUST, "RESEP KOS"), (PLUM, "NOVEL RANTAU"), (MOSS, "CATATAN"))):
        p.rect(0, i * 22, 260, 22, c)
        p.rect(14, i * 22, 6, 22, CREAM)
        p.rect(240, i * 22, 6, 22, CREAM)
        p.text(130, i * 22 + 11, t, 15, WHITE)


@art("kamar", "cooker", 120, 70, "#E9E0D2")
def _(p):
    p.rect(6, 6, 108, 58, "#4A5553", 10)
    p.oval(34, 28, 8, fill=ORANGE)
    p.oval(34, 48, 6, fill="#8A918E")
    p.text(76, 28, "MASAK", 14, WHITE)
    p.text(76, 48, "HANGAT", 14, "#B9C2BE")


@art("kamar", "shampoo", 90, 120, "#8FC2BD")
def _(p):
    p.rect(8, 20, 74, 76, WHITE, 10)
    p.text(45, 44, "SAMPO", 17, TEAL)
    p.text(45, 64, "daun lidah", 12, MOSS)
    p.text(45, 80, "buaya", 12, MOSS)


@art("kamar", "detergent", 100, 130, "#E27F63")
def _(p):
    p.oval(50, 66, 42, fill=WHITE)
    p.text(50, 56, "KINCLONG", 17, RED, fit=78)
    p.text(50, 78, "deterjen", 14, INK)


@art("kamar", "wifi", 200, 120, "#F2D06B")
def _(p):
    p.text(100, 30, "WIFI KOS", 26, RED, "marker")
    p.text(100, 64, "sandi: bayardulu", 21, INK, "hand")
    p.text(100, 94, "- Bu Endang -", 18, INK, "hand")


# ---------------------------------------------------------------- warung
@art("warung", "menu", 760, 560, "#2F4A43")
def _(p):
    p.rect(10, 10, 740, 540, line="#E9DDBF", lw=3, r=10)
    p.text(380, 58, "WARUNG BU ENDANG", 50, MUST)
    p.text(380, 102, "masakan rumahan, harga teman", 27, "#E9DDBF", "note")
    p.line([(60, 128), (700, 128)], "#E9DDBF", 2)
    left = (("Nasi Rames", "12rb"), ("Nasi Telor", "10rb"), ("Nasi Ayam", "15rb"), ("Nasi Tempe Orek", "9rb"), ("Sayur Asem", "5rb"), ("Mi Rebus Telor", "10rb"))
    right = (("Es Teh", "4rb"), ("Es Jeruk", "6rb"), ("Kopi Item", "4rb"), ("Kopi Susu", "6rb"), ("Gorengan", "2rb"), ("Kerupuk", "1rb"))
    for col, x in ((left, 44), (right, 420)):
        w = 340 if x < 100 else 296
        for i, (a, b) in enumerate(col):
            y = 172 + i * 52
            p.text(x, y, a, 32, WHITE, "note", "lm", fit=w - 86)
            p.text(x + w, y, b, 32, MUST, "note", "rm")
    p.text(380, 502, "NAMBAH NASI BOLEH, NAMBAH UTANG JANGAN", 25, "#F0AE8E", fit=690)


@art("warung", "debt_book", 240, 330, "#3E6A8A")
def _(p):
    p.rect(0, 0, 34, 330, "#2F516B")
    p.rect(52, 40, 172, 120, CREAM, 8)
    p.text(138, 80, "BUKU", 42, INK, "marker")
    p.text(138, 126, "UTANG", 46, RED, "marker")
    p.text(138, 206, "Bu Endang", 27, WHITE, "hand")
    p.text(138, 246, "JANGAN", 22, MUST, "hand")
    p.text(138, 270, "DIHAPUS!!", 24, MUST, "hand")


@art("warung", "banner", 980, 200, "#B5483A")
def _(p):
    p.rect(8, 8, 964, 184, line="#F2D06B", lw=4, r=14)
    p.oval(104, 100, 72, fill="#F2D06B")
    p.d.pieslice(p._s([46, 58, 162, 162]), 0, 180, fill=WHITE)
    p.d.pieslice(p._s([58, 66, 150, 146]), 180, 360, fill=CREAM)
    p.oval(124, 90, 15, 13, fill=WHITE)
    p.oval(124, 90, 8, 7, fill=ORANGE)
    p.text(570, 72, "WARUNG BU ENDANG", 74, WHITE, fit=740)
    p.text(570, 142, "Nasi Rames - Gorengan - Kopi - Es", 38, "#F2D06B", fit=720)


@art("warung", "notice", 340, 210, "#F2D06B")
def _(p):
    p.rect(8, 8, 324, 194, line=RED, lw=4, r=8)
    p.text(170, 54, "BOLEH NGUTANG", 34, RED, fit=300)
    p.text(170, 106, "asal inget bayar.", 32, INK, "marker")
    p.text(170, 158, "Yang lupa, dicatet Tuhan", 22, INK, "hand")
    p.text(170, 182, "dan Bu Endang.", 22, INK, "hand")


@art("warung", "fridge", 340, 110, "#4E9A94")
def _(p):
    p.oval(44, 54, 30, fill="#DCEFEA")
    p.text(44, 54, "*", 60, TEAL)
    p.text(200, 42, "ES SEGERRR", 40, WHITE, fit=230)
    p.text(200, 82, "dingin dari kemarin", 20, "#F2D06B", "note")


for i, (bg, a, b) in enumerate((("#7A4B35", "TEH", "MELATI"), ("#E08A3A", "JERUK", "NYESS"), ("#6FAAB8", "AIR", "GUNUNG"), ("#8F3F52", "SODA", "KENARI"), ("#7FA35B", "KACANG", "IJO"))):
    @art("warung", f"drink_{i}", 100, 76, bg)
    def _(p):
        p.rect(0, 8, 100, 60, WHITE)
        p.text(50, 27, a, 24, bg, fit=88)
        p.text(50, 52, b, 19, INK, fit=88)


@art("warung", "cracker", 220, 110, "#B5483A")
def _(p):
    p.rect(8, 8, 204, 94, WHITE, 12)
    p.text(110, 38, "KERUPUK", 34, RED)
    p.text(110, 74, "renyah - 1rb", 25, INK, "note")


for i, (bg, fg, a, b) in enumerate((("#6B4432", MUST, "KOPI", "ITEM"), (MUST, RED, "SUSU", "MANIS"), (TEAL, WHITE, "SAMPO", "SEGER"), (RED, WHITE, "BUMBU", "AYAM"), (LEAF, WHITE, "JAMU", "KUAT"), ("#D98AA0", WHITE, "SABUN", "WANGI"))):
    @art("warung", f"sachet_{i}", 90, 120, bg)
    def _(p):
        p.rect(0, 0, 90, 8, "#E9DDBF")
        p.rect(0, 112, 90, 8, "#E9DDBF")
        p.oval(45, 60, 38, 34, fill="#FAF3E8" if fg != WHITE else INK)
        p.text(45, 50, a, 22, RED if fg != WHITE else WHITE, fit=68)
        p.text(45, 72, b, 17, INK if fg != WHITE else MUST, fit=62)


def clock(p):
    p.oval(120, 120, 118, fill=WHITE)
    for i in range(12):
        a = math.radians(i * 30)
        p.text(120 + math.sin(a) * 94, 120 - math.cos(a) * 94, str(i or 12), 27, INK)
    for i in range(60):
        a = math.radians(i * 6)
        p.oval(120 + math.sin(a) * 113, 120 - math.cos(a) * 113, 1.6, fill=INK)


@art("warung", "clock", 240, 240, WHITE)
def _(p):
    clock(p)
    p.text(120, 76, "CAP JAGO", 13, RED)


@art("warung", "calendar", 240, 330, WHITE)
def _(p):
    p.rect(0, 0, 240, 110, RED)
    p.text(120, 42, "TOKO SEMBAKO", 22, WHITE)
    p.text(120, 76, "MAJU MUNDUR", 26, MUST)
    p.text(120, 132, "DESEMBER", 24, INK)
    month(p, 10, 150, 220, 166, marks=(12,))


for i, (a, b) in enumerate((("GORENGAN", "2rb"), ("TELOR", "5rb"), ("AYAM", "9rb"), ("SAYUR", "4rb"), ("TEMPE", "3rb"))):
    @art("warung", f"tag_{i}", 130, 70, "#F2D06B")
    def _(p):
        p.rect(3, 3, 124, 64, line=RED, lw=3, r=5)
        p.text(65, 23, a, 22, INK, "marker", fit=112)
        p.text(65, 50, b, 26, RED, "marker")


for n, bg, t in (("kecap", "#3F2A22", "KECAP"), ("sambal", "#B5483A", "SAMBEL")):
    @art("warung", n, 100, 80, CREAM)
    def _(p):
        p.rect(0, 14, 100, 50, bg)
        p.text(50, 39, t, 25, WHITE, fit=90)


@art("warung", "rice_sack", 200, 260, "#EFE6D2")
def _(p):
    p.rect(14, 24, 172, 212, line=LEAF, lw=5, r=12)
    p.text(100, 60, "BERAS", 44, LEAF)
    p.oval(100, 128, 46, 34, fill="#F2D06B")
    for k in range(5):
        p.line([(100, 154), (70 + k * 15, 104)], LEAF, 4)
    p.text(100, 190, "CAP PADI KEMBAR", 20, RED, fit=160)
    p.text(100, 216, "25 kg", 22, INK)


@art("warung", "wall_photo", 200, 240, "#E9DDBF")
def _(p):
    hills(p, 0, 0, 200, 240, "#DDE7DC")
    face(p, 100, 120, 46, "#CF9163", hair=INK, shirt=RED, bun=True)


@art("warung", "tv", 320, 200, "#6FAAB8")
def _(p):
    p.poly([(0, 200), (0, 130), (90, 90), (200, 140), (320, 96), (320, 200)], "#7FA35B")
    face(p, 110, 90, 34, "#E3AC7E", hair=INK, shirt=PLUM)
    face(p, 212, 92, 34, "#B97A4E", hair=INK, shirt=ORANGE)
    p.rect(0, 164, 320, 36, RED)
    p.text(160, 182, "SINETRON: CINTA DI GANG 7", 19, WHITE, fit=300)


# ---------------------------------------------------------------- kantor
@art("kantor", "screen_sheet", 320, 200, "#F6EFE2")
def _(p):
    window_bar(p, "anggaran_Q4.xlsx", LEAF)
    random.seed(2)
    for r in range(9):
        for c in range(6):
            p.rect(6 + c * 52, 34 + r * 18, 50, 16, "#E3EBDD" if r == 0 or c == 0 else WHITE)
            p.rect(11 + c * 52, 40 + r * 18, random.randint(14, 38), 5, "#A9A196", 2)
    p.rect(162, 88, 50, 16, line=ORANGE, lw=2)


@art("kantor", "screen_chart", 320, 200, "#33454B")
def _(p):
    p.text(16, 20, "Kunjungan Situs", 16, WHITE, "sans", "lm")
    for i, h in enumerate((40, 62, 50, 84, 72, 104, 122)):
        p.rect(20 + i * 24, 178 - h, 16, h, (TEAL, MUST)[i == 6], 4)
    p.line([(200, 150), (222, 128), (246, 136), (272, 96), (304, 62)], ORANGE, 4)
    p.rect(196, 160, 110, 10, "#50666D", 4)
    p.oval(290, 30, 15, fill=TEAL)


@art("kantor", "screen_design", 320, 200, "#E9E2D6")
def _(p):
    p.rect(0, 0, 320, 18, "#4A4350")
    p.rect(0, 18, 38, 182, "#5B5362")
    for i in range(7):
        p.rect(10, 28 + i * 23, 17, 15, "#8A8192", 4)
    p.rect(62, 34, 72, 146, WHITE, 8)
    p.rect(68, 42, 60, 48, PEACH, 5)
    p.rect(68, 98, 48, 7, INK, 3)
    p.rect(68, 111, 58, 5, GREY, 2)
    p.rect(68, 152, 60, 18, ORANGE, 8)
    p.rect(150, 34, 72, 146, WHITE, 8)
    for i in range(4):
        p.rect(156, 44 + i * 32, 24, 24, (MINT, BLUE, PEACH, MUST)[i], 6)
        p.rect(186, 50 + i * 32, 30, 5, GREY, 2)
    p.rect(246, 18, 74, 182, "#F6EFE2")
    for i in range(6):
        p.oval(262 + (i % 3) * 21, 44 + (i // 3) * 22, 8, fill=(RED, MUST, LEAF, TEAL, PLUM, ORANGE)[i])


@art("kantor", "screen_chat", 320, 200, "#F6EFE2")
def _(p):
    p.rect(0, 0, 84, 200, PLUM)
    for i in range(6):
        p.rect(10, 16 + i * 26, 62, 10, "#8F6E87", 4)
    for i, (n, t, c) in enumerate((("Nadia", "revisi dikit ya", MUST), ("Jaya", "siap mbak...", LEAF), ("Nadia", "tadi dikit, ini banyak", MUST), ("Jaya", "*ketawa nangis*", LEAF))):
        y = 28 + i * 42
        p.oval(108, y + 4, 13, fill=c)
        p.text(130, y - 6, n, 14, INK, "sans", "lm")
        p.text(130, y + 11, t, 14, "#6B625A", "sans", "lm", fit=180)


@art("kantor", "screen_jaya", 420, 260, "#F6EFE2")
def _(p):
    window_bar(p, "presentasi_v7_FINAL_beneran.pptx", ORANGE)
    for i in range(4):
        p.rect(8, 36 + i * 54, 70, 46, WHITE, 4, line=ORANGE if i == 1 else GREY, lw=2)
        p.rect(16, 46 + i * 54, 40, 6, GREY, 2)
        p.rect(16, 58 + i * 54, 52, 16, (MINT, PEACH, BLUE, MUST)[i], 3)
    p.rect(92, 38, 316, 212, WHITE, 5)
    p.text(250, 72, "Kenapa Klien Berubah Pikiran", 21, INK, "sans", fit=290)
    p.oval(178, 160, 54, fill=TEAL)
    p.d.pieslice(p._s([124, 106, 232, 214]), -90, 150, fill=ORANGE)
    p.oval(178, 160, 24, fill=WHITE)
    for i, (c, t) in enumerate(((ORANGE, "revisi"), (TEAL, "revisi lagi"))):
        p.oval(264, 144 + i * 32, 8, fill=c)
        p.text(280, 144 + i * 32, t, 19, INK, "sans", "lm")


@art("kantor", "whiteboard", 860, 460, "#F7F3EA")
def _(p):
    p.text(40, 46, "RENCANA MINGGU INI", 40, TEAL, "marker", "lm")
    p.line([(40, 74), (420, 72)], TEAL, 4)
    for i, (t, c) in enumerate((("BELUM", RED), ("LAGI JALAN", MUST), ("BERES", LEAF))):
        x = 40 + i * 172
        p.text(x + 74, 104, t, 24, INK, "marker")
        if i:
            p.line([(x - 12, 92), (x - 14, 420)], INK, 3)
        for k in range((4, 2, 1)[i]):
            yy = 128 + k * 74
            p.rect(x + 8 + (k % 2) * 8, yy, 130, 62, ("#F2D06B", "#F0AE8E", "#BBD6A2", "#A9C6D3")[(k + i) % 4], 3)
    for x, y, t in ((114, 159, "revisi logo"), (122, 233, "balas klien"), (114, 307, "bug login"), (122, 381, "traktir bakso"), (286, 159, "presentasi"), (294, 233, "bug kemarin"), (458, 159, "ngopi")):
        p.text(x, y, t, 21, INK, "hand", fit=120)
    p.line([(590, 380), (590, 130)], INK, 4)
    p.line([(590, 380), (830, 380)], INK, 4)
    p.line([(596, 360), (640, 320), (680, 334), (730, 250), (770, 262), (816, 150)], RED, 6)
    p.poly([(816, 136), (828, 160), (802, 158)], RED)
    p.text(706, 104, "SEMANGAT!!", 34, ORANGE, "marker")
    p.text(710, 410, "jumlah revisi", 26, INK, "hand")
    p.line([(566, 432), (846, 430)], BLUE, 3)


@art("kantor", "meeting", 480, 270, "#33454B")
def _(p):
    p.rect(20, 20, 440, 230, WHITE, 6)
    p.text(240, 66, "RAPAT MINGGUAN", 36, TEAL, "sans")
    p.text(240, 106, "yang sebenarnya bisa lewat chat", 21, INK, "sans")
    for i, (h, c) in enumerate(((40, MINT), (66, BLUE), (52, PEACH), (90, MUST), (104, ORANGE))):
        p.rect(120 + i * 50, 236 - h, 34, h, c, 5)


@art("kantor", "motto", 260, 360, "#EFC2A0")
def _(p):
    p.oval(130, 210, 76, 62, fill="#C4623F")
    p.rect(62, 160, 136, 50, "#EFC2A0")
    p.oval(130, 162, 76, 16, fill="#6B4432")
    p.d.arc(p._s([180, 170, 240, 230]), -70, 110, fill="#C4623F", width=14 * SS)
    for k in range(3):
        p.d.arc(p._s([92 + k * 28, 96, 116 + k * 28, 144]), 90, 270, fill=WHITE, width=5 * SS)
    p.text(130, 40, "NGOPI DULU", 34, INK)
    p.text(130, 72, "baru mikir", 24, INK, "note")
    p.text(130, 316, "KERJA CERDAS", 22, RED)
    p.text(130, 340, "PULANG TENGGO", 22, RED)


@art("kantor", "pantry_note", 220, 150, "#F2D06B")
def _(p):
    p.text(110, 36, "CUCI GELAS", 30, RED, "marker")
    p.text(110, 74, "masing-masing ya!", 24, INK, "hand")
    p.text(110, 116, "gelas ga punya kaki :)", 20, INK, "hand")


@art("kantor", "printer_note", 180, 120, WHITE)
def _(p):
    p.text(90, 30, "KERTAS HABIS?", 22, RED, "marker")
    p.text(90, 62, "isi sendiri,", 21, INK, "hand")
    p.text(90, 88, "jangan kabur", 21, INK, "hand")


@art("kantor", "door_sign", 260, 90, TEAL)
def _(p):
    p.text(130, 32, "RUANG RAPAT", 28, WHITE)
    p.text(130, 64, "KENARI", 24, "#F2D06B")


@art("kantor", "exit", 220, 90, "#5E8F62")
def _(p):
    p.text(120, 46, "KELUAR", 38, WHITE)
    p.poly([(12, 46), (34, 28), (34, 64)], WHITE)


@art("kantor", "clock", 240, 240, WHITE)
def _(p):
    clock(p)


for n, bg, lines in (("sticky_a", "#F2D06B", ("deadline", "BESOK")), ("sticky_b", "#F0AE8E", ("telp Ibu", "jam 7")), ("sticky_c", "#BBD6A2", ("sabar,", "Jaya")), ("sticky_d", "#A9C6D3", ("gajian", "tgl 25!"))):
    @art("kantor", n, 110, 110, bg)
    def _(p):
        p.text(55, 42, lines[0], 27, INK, "hand", fit=96)
        p.text(55, 74, lines[1], 27, INK, "hand", fit=96)


@art("kantor", "paper", 150, 200, WHITE)
def _(p):
    p.text(75, 24, "NOTULEN", 20, INK, "sans")
    random.seed(8)
    for i in range(11):
        p.rect(16, 46 + i * 13, 118 - random.randint(0, 50), 5, "#BDB2A3", 2)


@art("kantor", "keys", 300, 100, "#E9E0D2")
def _(p):
    for r in range(4):
        n = (14, 13, 12, 11)[r]
        for c in range(n):
            w = 288 / n
            p.rect(6 + c * w, 5 + r * 19, w - 3, 16, "#FAF3E8", 4)
    for x, w in ((6, 50), (60, 150), (214, 80)):
        p.rect(x, 81, w, 15, "#FAF3E8", 4)


@art("kantor", "keys_warm", 300, 100, "#7E8F62")
def _(p):
    for r in range(4):
        n = (14, 13, 12, 11)[r]
        for c in range(n):
            w = 288 / n
            col = ORANGE if (r, c) in ((0, 0), (2, 11)) else CREAM
            p.rect(6 + c * w, 5 + r * 19, w - 3, 16, col, 4)
    for x, w in ((6, 50), (60, 150), (214, 80)):
        p.rect(x, 81, w, 15, CREAM, 4)


@art("kantor", "dispenser", 120, 70, "#DCEAEA")
def _(p):
    p.oval(34, 26, 11, fill=RED)
    p.oval(86, 26, 11, fill="#5E9DB5")
    p.text(34, 54, "PANAS", 14, INK)
    p.text(86, 54, "DINGIN", 14, INK)


@art("kantor", "coffee", 130, 60, "#3F3A3A")
def _(p):
    p.text(65, 22, "KOPI GRATIS", 17, MUST)
    for i in range(4):
        p.oval(25 + i * 27, 44, 7, fill=(LEAF, CREAM, CREAM, RED)[i])


share("photo", "kamar", "kantor")
ART["kantor"]["keys_laptop"] = ART["kantor"]["keys"]
ART["kamar"]["keys"] = ART["kantor"]["keys"]


# ---------------------------------------------------------------- minimarket SERBA DEKAT
@art("minimarket", "cooler", 960, 120, TEAL)
def _(p):
    p.rect(0, 0, 960, 12, MUST)
    p.text(480, 66, "MINUMAN DINGIN", 66, WHITE, fit=800)


@art("minimarket", "cashier", 460, 110, RED)
def _(p):
    p.rect(0, 98, 460, 12, MUST)
    p.text(230, 50, "BAYAR DI SINI", 50, CREAM, fit=410)


@art("minimarket", "promo", 300, 400, MUST)
def _(p):
    p.rect(10, 10, 280, 380, line=RED, lw=5, r=12)
    p.text(150, 82, "PROMO", 74, RED, fit=250)
    p.text(150, 172, "Beli 2", 50, INK)
    p.text(150, 236, "Bayar 2", 50, INK)
    p.text(150, 330, "selama masih buka", 25, RED, "hand")


@art("minimarket", "ac_note", 260, 180, WHITE)
def _(p):
    p.rect(6, 6, 248, 168, line=TEAL, lw=4, r=8)
    p.text(130, 44, "NUMPANG NGADEM", 25, TEAL, fit=226)
    p.text(130, 92, "maksimal 5 menit", 26, INK, "marker", fit=226)
    p.text(130, 138, "(atau beli sesuatu)", 21, INK, "hand", fit=226)


@art("minimarket", "price", 220, 40, WHITE)
def _(p):
    for i in range(4):
        p.rect(4 + i * 55, 4, 47, 32, MUST if i % 2 else CREAM, 3)
        p.text(27 + i * 55, 20, ("3.500", "5.000", "4.900", "8.500")[i], 14, RED)


for i, (bg, a, b, fg) in enumerate(((RED, "KRIUK", "balado", WHITE), (MUST, "SINGKONG", "asin", INK), (TEAL, "RUMPUT", "laut", WHITE), (PLUM, "COKLAT", "wafer", WHITE), (LEAF, "KACANG", "atom", INK), (ORANGE, "MI GORENG", "instan", WHITE))):
    @art("minimarket", f"snack_{i}", 120, 160, bg)
    def _(p):
        p.rect(8, 22, 104, 58, WHITE if fg != WHITE else CREAM, 12)
        p.text(60, 51, a, 24, INK, fit=94)
        p.text(60, 104, b, 24, fg, "hand", fit=100)
        for k in range(3):
            p.oval(34 + k * 26, 134, 9, fill=MUST if bg != MUST else RED)


# ---------------------------------------------------------------- pola berulang
def soft_noise(size, blur, amp, seed):
    """Bercak halus yang nyambung di tepinya."""
    rnd = random.Random(seed)
    im = Image.new("L", (size, size))
    im.putdata([rnd.randint(0, 255) for _ in range(size * size)])
    big = Image.new("L", (size * 3, size * 3))
    for i in range(3):
        for j in range(3):
            big.paste(im, (i * size, j * size))
    big = big.filter(ImageFilter.GaussianBlur(blur)).crop((size, size, size * 2, size * 2))
    lo, hi = big.getextrema()
    return big.point(lambda v: int(128 + ((v - lo) / max(1, hi - lo) - .5) * 2 * amp))


def mottled(im, amp=9, blur=14, seed=1):
    n = soft_noise(im.size[0], blur, amp, seed)
    n = Image.merge("RGB", (n, n, n))
    return ImageChops.add(im, n, scale=1, offset=-128)


def tile(name, size=512, bg=CREAM, amp=9, blur=14):
    def wrap(fn):
        p = Pad(size, size, bg)
        fn(p)
        mottled(p.done(), amp, blur).save(OUT / f"tile_{name}.png")
        return fn
    return wrap


def shade(hex_, k):
    c = [int(hex_[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02X%02X%02X" % tuple(max(0, min(255, int(v * k))) for v in c)


def ceramic(p, n, color, grout, spread, seed, r=7):
    rnd = random.Random(seed)
    s = p.w / n
    p.rect(0, 0, p.w, p.h, grout)
    for i in range(n):
        for j in range(n):
            c = shade(color, 1 + rnd.uniform(-spread, spread))
            p.rect(i * s + 2.5, j * s + 2.5, s - 5, s - 5, shade(c, .95), r)
            p.rect(i * s + 4, j * s + 4, s - 9, s - 9, c, r)


def main():
    OUT.mkdir(exist_ok=True)

    @tile("room_floor", amp=7)
    def _(p):
        ceramic(p, 2, "#E9D3AE", "#CDB48F", .025, 3, 6)

    @tile("bath_wall", amp=5)
    def _(p):
        ceramic(p, 4, "#A9CFCB", "#E6E9DD", .045, 5, 8)

    @tile("bath_floor", amp=6)
    def _(p):
        ceramic(p, 8, "#7FAFAE", "#D5DDD2", .09, 6, 5)

    @tile("tegel", amp=8)
    def _(p):
        # Tegel kunci jadul: dua warna selang-seling dengan bunga di tengahnya.
        for i in range(2):
            for j in range(2):
                x, y, a, b = i * 256, j * 256, "#C98A62", "#EBD7B2"
                if (i + j) % 2:
                    a, b = b, a
                p.rect(x, y, 256, 256, "#B98B69")
                p.rect(x + 3, y + 3, 250, 250, a, 6)
                if (i + j) % 2:
                    for k in range(8):
                        t = k * math.pi / 4
                        p.oval(x + 128 + math.cos(t) * 50, y + 128 + math.sin(t) * 50, 22, fill="#7FA096" if k % 2 else b)
                    p.oval(x + 128, y + 128, 24, fill="#C4623F")
                    for cx in (0, 256):
                        for cy in (0, 256):
                            q = [x + cx - 46, y + cy - 46, x + cx + 46, y + cy + 46]
                            p.d.pieslice(p._s(q), 0, 360, fill="#C98A62")
                            p.rect(x - 1, y - 1, 258, 258, line="#B98B69", lw=3)

    @tile("sheet", amp=5, bg="#F1E2CB")
    def _(p):
        rnd = random.Random(11)
        for i in range(4):
            for j in range(4):
                cx, cy = 64 + i * 128 + (24 if j % 2 else -24), 64 + j * 128
                r = 21 if (i + j) % 2 else 14
                col = ("#D98A6A", "#86A9A6", "#DDAF5A")[(i + 2 * j) % 3]
                t0 = rnd.random() * 6
                for k in range(2):
                    a = t0 + 1 + k * 2.4
                    p.oval(cx + math.cos(a) * r * 1.9, cy + math.sin(a) * r * 1.9, r * .55, fill="#9DB483")
                for k in range(5):
                    a = t0 + k * 2 * math.pi / 5
                    p.oval(cx + math.cos(a) * r * .8, cy + math.sin(a) * r * .8, r * .62, fill=col)
                p.oval(cx, cy, r * .42, fill="#F6E7BE")

    @tile("curtain", amp=5, bg="#E9B98F")
    def _(p):
        for i in range(8):
            p.rect(i * 64, 0, 26, 512, "#F0CDA8")
            p.rect(i * 64 + 40, 0, 6, 512, "#C98560")

    @tile("wood", amp=8, bg="#A87850")
    def _(p):
        # Serat memanjang ke arah U.
        rnd = random.Random(7)
        for k in range(26):
            y, a, f, ph = rnd.random() * 512, rnd.uniform(3, 9), rnd.choice((1, 2)), rnd.random() * 6
            c = shade("#A87850", rnd.uniform(.86, 1.08))
            for o in (-512, 0, 512):
                p.line([(x, y + o + a * math.sin(f * 2 * math.pi * x / 512 + ph)) for x in range(0, 513, 16)], c, rnd.uniform(1.5, 5))

    @tile("shop_floor", amp=4)
    def _(p):
        ceramic(p, 2, "#EFE9DC", "#CFC8BA", .012, 13, 4)

    @tile("carpet", amp=10, bg="#8FA3A6", blur=2)
    def _(p):
        for i in range(2):
            for j in range(2):
                p.rect(i * 256, j * 256, 256, 256, ("#90A5A8", "#8A9FA3")[(i + j) % 2])
                for k in range(16):
                    s = k * 16 + 8
                    a = [(i * 256 + s, j * 256), (i * 256 + s, j * 256 + 256)] if (i + j) % 2 else [(i * 256, j * 256 + s), (i * 256 + 256, j * 256 + s)]
                    p.line(a, "#96ABAD", 3)

    @tile("plank", amp=7, bg="#C9A478")
    def _(p):
        rnd = random.Random(9)
        for j in range(4):
            off = (0, 200, 90, 330)[j]
            for i in (-1, 0):
                c = shade("#CDA87C", rnd.uniform(.94, 1.04)) if i else shade("#CDA87C", 1 - j * .02)
                p.rect(off + i * 512, j * 128, 512, 128, "#A98560")
                p.rect(off + i * 512 + 1.5, j * 128 + 1.5, 509, 125, c, 3)
            for k in range(5):
                y = j * 128 + 14 + k * 24 + rnd.uniform(-5, 5)
                p.line([(x, y + 3 * math.sin(2 * math.pi * x / 512 + k)) for x in range(0, 513, 16)], "#BF996D", 2)

    @tile("oilcloth", amp=4, bg="#F3E3C7")
    def _(p):
        # Taplak plastik kotak-kotak.
        for i in range(4):
            p.rect(i * 128, 0, 64, 512, "#E5A08A")
        for j in range(4):
            for i in range(4):
                p.rect(i * 128, j * 128, 64, 64, "#C4624B")
                p.rect(i * 128 + 64, j * 128, 64, 64, "#E5A08A")

    @tile("sarong", amp=5, bg="#5E7F92")
    def _(p):
        for i in range(4):
            p.rect(i * 128 + 20, 0, 34, 512, "#44606F")
            p.rect(0, i * 128 + 20, 512, 34, "#4C6B7C")
            p.rect(i * 128 + 84, 0, 5, 512, "#E9D3AE")
            p.rect(0, i * 128 + 84, 512, 5, "#E9D3AE")

    regions = {}
    for set_, pics in ART.items():
        # Susun rak sederhana: dari yang paling tinggi, kiri ke kanan.
        pages, page = [], Image.new("RGB", (1024, 1024), CREAM)
        x = y = row = 0
        regions[set_] = {}
        for name, im in sorted(pics.items(), key=lambda kv: (-kv[1].size[1], kv[0])):
            w, h = im.size
            if x + w + 8 > 1024:
                x, y, row = 0, y + row, 0
            if y + h + 8 > 1024:
                pages.append(page)
                page = Image.new("RGB", (1024, 1024), CREAM)
                x = y = row = 0
            # Tepi dilebarkan 4 px supaya mipmap tidak bocor ke tetangganya.
            page.paste(im.resize((w + 8, h + 8)), (x, y))
            page.paste(im, (x + 4, y + 4))
            regions[set_][name] = dict(page=len(pages), uv=[(x + 4) / 1024, 1 - (y + 4 + h) / 1024, (x + 4 + w) / 1024, 1 - (y + 4) / 1024], aspect=w / h)
            x, row = x + w + 8, max(row, h + 8)
        pages.append(page)
        for i, pg in enumerate(pages):
            pg.save(OUT / f"{set_}_atlas_{i}.png")
        print(set_, len(pages), "halaman", len(pics), "gambar")
    (OUT / "atlas.json").write_text(json.dumps(regions, indent=1))


main()
