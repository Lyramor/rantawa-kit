"""Lukis semua label dan pola properti jadi PNG kecil di tex/.

    ~/.venvs/tools/bin/python resource/blender/props/textures.py

Dilukis dobel ukuran lalu dikecilkan, biar tepi hurufnya halus. Warna selalu rata,
tanpa gradasi, dan semua merek di sini karangan sendiri.
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).parent / "tex"
OUT.mkdir(exist_ok=True)
ROUND = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"
BOLD = "/System/Library/Fonts/Supplemental/Arial Black.ttf"
HAND = "/System/Library/Fonts/Supplemental/ChalkboardSE.ttc"
CREAM, INK, WHITE = "#F3E3C7", "#3A302C", "#FAF3E8"
RED, TEAL, MUSTARD, ORANGE = "#B5483A", "#4E9A94", "#E0A63A", "#D9773F"
BLUE, LEAF, WOOD, MOSS, PLUM = "#A9C6D3", "#7FA35B", "#9A6A42", "#6E8052", "#6B4A63"
S = 2


def canvas(w, h, bg):
    im = Image.new("RGB", (w * S, h * S), bg)
    return im, ImageDraw.Draw(im)


def save(im, name):
    im.resize((im.width // S, im.height // S), Image.LANCZOS).save(OUT / f"{name}.png", optimize=True)


def text(d, xy, s, size, fill=INK, font=ROUND, fit=None, anchor="mm", spacing=6):
    """Tulisan di tengah xy; `fit` = lebar maksimal, hurufnya mengecil sendiri."""
    size *= S
    while True:
        f = ImageFont.truetype(font, int(size))
        box = d.multiline_textbbox((0, 0), s, font=f, anchor="mm" if "\n" not in s else "ma", spacing=spacing * S)
        if not fit or box[2] - box[0] <= fit * S:
            break
        size *= 0.95
    if "\n" in s:
        h = box[3] - box[1]
        d.multiline_text((xy[0] * S, xy[1] * S - h / 2), s, font=f, fill=fill, anchor="ma",
                         align="center", spacing=spacing * S)
    else:
        d.text((xy[0] * S, xy[1] * S), s, font=f, fill=fill, anchor=anchor)


def rr(d, box, r, **kw):
    if "width" in kw:
        kw["width"] *= S
    d.rounded_rectangle([v * S for v in box], r * S, **kw)


def ell(d, cx, cy, rx, ry, **kw):
    d.ellipse([(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S], **kw)


def line(d, pts, w, fill=INK):
    d.line([(x * S, y * S) for x, y in pts], fill=fill, width=int(w * S), joint="curve")
    for x, y in pts:
        ell(d, x, y, w / 2, w / 2, fill=fill)


def plates():
    for name, s in dict(plate_a="B 3417 KRN", plate_b="B 6082 TWA", plate_ojol="B 4725 GSN",
                        plate_mobil="B 1906 RTU", plate_angkot="B 2071 KNR", plate_bajaj="B 7713 BJR").items():
        yellow = name in ("plate_angkot", "plate_bajaj")
        im, d = canvas(256, 96, MUSTARD if yellow else WHITE)
        rr(d, (5, 5, 251, 91), 14, outline=INK, width=4)
        text(d, (128, 42), s, 44, fit=226)
        text(d, (128, 76), "11.29", 15)
        save(im, name)


def signs():
    im, d = canvas(256, 128, MUSTARD)  # KILATKU sudah oranye, jadi GASIN kuning-ungu
    text(d, (128, 66), "GASIN", 66, "#55394F", fit=220)
    save(im, "gasin")
    im, d = canvas(512, 96, WHITE)
    rr(d, (8, 10, 92, 86), 16, fill=RED)
    text(d, (50, 49), "07", 48, WHITE)
    text(d, (300, 49), "KENARI - STASIUN", 42, INK, fit=390)
    save(im, "angkot_route")
    im, d = canvas(512, 96, WHITE)
    text(d, (256, 49), "Hati-hati, sopir belum sarapan", 34, RED, HAND, fit=480)
    save(im, "angkot_rear")

    im, d = canvas(512, 160, RED)
    rr(d, (8, 8, 504, 152), 20, outline=CREAM, width=5)
    text(d, (256, 60), "BAKSO PAK KUMIS", 54, CREAM, fit=460)
    text(d, (256, 118), "Bakso Urat, Mie Ayam, Es Teh", 27, MUSTARD, fit=460)
    save(im, "bakso")
    im, d = canvas(512, 160, MUSTARD)
    rr(d, (8, 8, 504, 152), 20, outline=INK, width=5)
    text(d, (256, 60), "GORENGAN", 66, RED, fit=440)
    text(d, (256, 120), "Bakwan, Tahu Isi, Pisang Goreng", 27, INK, fit=460)
    save(im, "gorengan")

    im, d = canvas(1024, 192, MOSS)
    rr(d, (12, 12, 1012, 180), 34, outline=CREAM, width=7)
    text(d, (512, 84), "GANG KENARI", 104, CREAM, fit=900)
    text(d, (512, 152), "RT 04 / RW 07", 32, MUSTARD)
    save(im, "gang_kenari")

    im, d = canvas(1024, 256, CREAM)
    d.rectangle([0, 0, 1024 * S, 30 * S], fill=RED)
    d.rectangle([0, 226 * S, 1024 * S, 256 * S], fill=RED)
    text(d, (512, 98), "KERJA BAKTI WARGA GANG KENARI", 62, RED, fit=940)
    text(d, (512, 170), "Minggu pagi jam 7, jangan pura-pura tidur ya!", 40, INK, HAND, fit=940)
    save(im, "spanduk")

    im, d = canvas(256, 256, MUSTARD)
    rr(d, (12, 12, 244, 244), 26, outline=INK, width=8)
    text(d, (128, 128), "PELAN\nPELAN\nBANYAK\nBOCAH", 40, INK, fit=200, spacing=2)
    save(im, "rambu")

    im, d = canvas(512, 384, "#C99B6B")
    for i in range(90):  # bintik gabus, posisinya dari sudut emas biar tidak acak
        ell(d, (i * 197.3) % 512, (i * 131.7) % 384, 2.4, 2.4, fill="#B4854F")
    def note(x, y, w, h, bg, title, body, col=INK):
        rr(d, (x + 3, y + 4, x + w + 3, y + h + 4), 5, fill="#A97B4B")
        rr(d, (x, y, x + w, y + h), 5, fill=bg)
        text(d, (x + w / 2, y + 28), title, 21, col, fit=w - 18)
        text(d, (x + w / 2, y + h / 2 + 18), body, 17, INK, HAND, fit=w - 22, spacing=2)
        ell(d, x + w / 2, y + 7, 6, 6, fill=RED)
    note(18, 22, 176, 158, WHITE, "JADWAL RONDA", "Senin: Pak Somad\nSelasa: Ucup\nRabu: Jaya\nKamis: Pak Kumis", RED)
    note(212, 28, 136, 132, "#F2D98C", "DICARI!", "Kucing oren\nsuka maling ikan")
    note(366, 20, 128, 172, BLUE, "INFO KOS", "Masih ada\n1 kamar\nTanya\nBu Endang")
    note(26, 200, 150, 162, "#E9B9A0", "IURAN RT", "Bulan ini\nRp20.000\nBayar ya,\njangan kabur")
    note(196, 184, 156, 176, WHITE, "POSYANDU", "Rabu, jam 8 pagi\ndi rumah\nBu RT", TEAL)
    note(372, 212, 118, 146, "#C9DBB2", "LES", "Matematika\nSD dan SMP\nHubungi\nNadia")
    save(im, "papan")


def screens():
    im, d = canvas(320, 640, TEAL)
    ell(d, 252, 520, 190, 190, fill="#3F827D")
    ell(d, 40, 610, 170, 150, fill=MOSS)
    text(d, (160, 128), "19.45", 84, WHITE, fit=270)
    text(d, (160, 192), "Jumat, 4 Desember", 24, WHITE)
    rr(d, (22, 250, 298, 336), 22, fill=CREAM)
    ell(d, 62, 293, 24, 24, fill=LEAF)
    text(d, (98, 278), "Ibu", 24, anchor="lm")
    text(d, (98, 308), "Sudah makan, Nak?", 20, anchor="lm", fit=185)
    rr(d, (118, 610, 202, 618), 4, fill=WHITE)
    save(im, "hp")

    im, d = canvas(640, 400, CREAM)
    d.rectangle([0, 0, 640 * S, 44 * S], fill=PLUM)
    text(d, (24, 23), "Laporan Bulanan FINAL v7", 21, WHITE, anchor="lm")
    d.rectangle([0, 44 * S, 130 * S, 400 * S], fill="#E5D2B2")
    for i in range(6):
        rr(d, (18, 66 + i * 36, 112 - (i % 3) * 14, 78 + i * 36), 6, fill=WOOD if i == 1 else "#C3AE8C")
    for i, h in enumerate((70, 120, 92, 160, 134, 188)):
        rr(d, (168 + i * 72, 330 - h, 212 + i * 72, 330), 8, fill=(ORANGE, TEAL, MUSTARD)[i % 3])
    line(d, [(156, 334), (606, 334)], 4)
    for i, w in enumerate((260, 330, 200)):
        rr(d, (156, 66 + i * 22, 156 + w, 76 + i * 22), 5, fill="#C3AE8C")
    save(im, "laptop")

    im, d = canvas(512, 360, WHITE)
    rows_l = ["Jaya - mie 2, telur 1", "Ucup - kopi 4", "Ucup - kopi lagi", "Ucup - gorengan 6", "Pak Somad - kopi 2"]
    rows_r = ["Nadia - LUNAS", "Wulan - es teh 1", "Ucup - KAPAN BAYAR?!", "Jaya - nasi telur", "Tiara - permen 3"]
    for x0, rows, title in ((18, rows_l, "November"), (274, rows_r, "Desember")):
        text(d, (x0 + 110, 34), title, 25, RED, HAND)
        for i in range(5):
            d.line([(x0 * S, (100 + i * 53) * S), ((x0 + 220) * S, (100 + i * 53) * S)], fill=BLUE, width=S * 2)
        for i, r in enumerate(rows):
            text(d, (x0 + 4, 84 + i * 53), r, 21, RED if "KAPAN" in r else INK, HAND, anchor="lm", fit=212)
    d.line([(256 * S, 0), (256 * S, 360 * S)], fill="#D8C9AE", width=S * 4)
    save(im, "buku_isi")
    # Sampul terbentang: belakang di kiri, depan di kanan.
    im, d = canvas(512, 360, RED)
    rr(d, (300, 70, 470, 200), 12, fill=CREAM)
    text(d, (385, 135), "BUKU\nUTANG", 40, INK, fit=140)
    text(d, (385, 268), "Bu Endang", 28, CREAM, HAND)
    d.rectangle([240 * S, 0, 272 * S, 360 * S], fill="#8E382D")
    save(im, "buku_sampul")


def goods():
    im, d = canvas(256, 256, ORANGE)
    d.polygon([(x * S, y * S) for x, y in ((140, 26), (84, 118), (124, 118), (108, 176), (176, 88), (134, 88), (158, 26))], fill=CREAM)
    text(d, (128, 214), "KILATKU", 48, CREAM, fit=224)
    save(im, "kilatku")
    im, d = canvas(256, 176, WHITE)
    text(d, (78, 30), "KILATKU", 26, ORANGE)
    text(d, (14, 66), "Kepada: Jaya", 20, anchor="lm")
    text(d, (14, 92), "Kos Bu Endang", 18, anchor="lm")
    text(d, (14, 116), "Gang Kenari, Jakarta", 17, anchor="lm", fit=170)
    x = 16
    for i in range(30):
        w = 2 + (i * 7) % 4
        d.rectangle([x * S, 134 * S, (x + w) * S, 164 * S], fill=INK)
        x += w + 2 + (i * 5) % 3
    rr(d, (190, 20, 240, 70), 6, fill=INK)
    for i in range(16):
        if (i * 5) % 7 < 4:
            d.rectangle([(196 + i % 4 * 10) * S, (26 + i // 4 * 10) * S, (204 + i % 4 * 10) * S, (34 + i // 4 * 10) * S], fill=WHITE)
    save(im, "paket_label")
    im, d = canvas(256, 256, WHITE)
    rr(d, (18, 60, 238, 196), 24, fill=TEAL)
    text(d, (128, 128), "SERBA\nDEKAT", 56, WHITE, fit=196, spacing=2)
    save(im, "serba_dekat")
    im, d = canvas(512, 128, "#5E97B3")
    for x in (128, 384):
        text(d, (x, 54), "SEGERIN", 46, WHITE, fit=210)
        text(d, (x, 96), "air minum galon", 22, WHITE)
    save(im, "galon")
    im, d = canvas(128, 128, "#7FA35B")
    text(d, (64, 66), "3 kg", 44, WHITE)
    save(im, "gas")


def fabrics():
    def plaid(name, a, b, c, n=128):
        im, d = canvas(n, n, a)
        d.rectangle([0, 34 * S, n * S, 62 * S], fill=b)
        ov, od = canvas(n, n, a)
        od.rectangle([34 * S, 0, 62 * S, n * S], fill=b)
        im = Image.blend(im, ov, 0.5)
        d = ImageDraw.Draw(im)
        for y in (92, 104):
            d.rectangle([0, y * S, n * S, (y + 4) * S], fill=c)
            d.rectangle([y * S, 0, (y + 4) * S, n * S], fill=c)
        save(im, name)
    plaid("sarung", "#7E9DB0", "#46647A", CREAM)
    im, d = canvas(128, 128, CREAM)
    for i in range(4):
        d.rectangle([0, (i * 32) * S, 128 * S, (i * 32 + 15) * S], fill=TEAL)
    save(im, "handuk")
    im, d = canvas(256, 256, "#B5563F")
    for i in range(8):
        for j in range(4):
            x, y = j * 64 + (32 if i % 2 else 0) + 16, i * 32 + 16
            for k in range(5):
                a = k * math.tau / 5
                ell(d, x + 8 * math.cos(a), y + 8 * math.sin(a), 5, 5, fill="#F0C9A0")
            ell(d, x, y, 4, 4, fill=MUSTARD)
    save(im, "daster")


for f in (plates, signs, screens, goods, fabrics):
    f()
print(len(list(OUT.glob("*.png"))), "tekstur")
