"""Lukis papan nama dan tekstur ubin buat kota Jakarta. Jalankan pakai Python biasa
yang punya PIL (~/.venvs/tools/bin/python), bukan Python Blender.

Hasilnya di tex/, lalu dipakai jakarta_kit.py. Semua warna rata, tanpa gradasi,
dan hurufnya sedikit goyang supaya kelihatan dicat tangan.
"""
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = Path(__file__).parent / "tex"
OUT.mkdir(exist_ok=True)
SUP = "/System/Library/Fonts/Supplemental/"
FONT = {
    "round": (SUP + "Arial Rounded Bold.ttf", 0),
    "marker": ("/System/Library/Fonts/MarkerFelt.ttc", 1),
    "chalk": (SUP + "ChalkboardSE.ttc", 2),
    "black": (SUP + "Arial Black.ttf", 0),
    "rock": (SUP + "Rockwell.ttc", 2),
    "impact": (SUP + "Impact.ttf", 0),
    "brush": (SUP + "Brush Script.ttf", 0),
}
INK, CREAM, RED, MUSTARD, TEAL = "#3A302C", "#F8EDD8", "#B5483A", "#E6AE48", "#3F8580"
BLUE, MOSS, ORANGE, PLUM = "#3F6F93", "#5F7747", "#D9773F", "#6B4A63"
rng = random.Random(7)


def fit(text, key, w, h):
    size = int(h)
    while size > 8:
        f = ImageFont.truetype(FONT[key][0], size, index=FONT[key][1])
        x0, y0, x1, y1 = f.getbbox(text)
        if x1 - x0 <= w and y1 - y0 <= h:
            return f
        size -= 2
    return f


def paint(img, text, key, cx, cy, w, h, color, wobble=0.0, shadow=None):
    """Tulis per huruf biar bisa digoyang sedikit; semua huruf satu garis dasar."""
    f = fit(text, key, w, h)
    total = f.getlength(text)
    _, top, _, bot = f.getbbox("H")
    x, base = cx - total / 2, cy + (bot - top) / 2
    for ch in text:
        adv = f.getlength(ch)
        pad = int(f.size)
        g = Image.new("L", (int(adv) + pad * 2, pad * 3), 0)
        ImageDraw.Draw(g).text((pad, pad * 1.8), ch, font=f, fill=255, anchor="ls")
        g = g.rotate(rng.uniform(-3, 3) * wobble, resample=Image.BICUBIC, center=(pad + adv / 2, pad * 1.8))
        dy = rng.uniform(-0.025, 0.025) * f.size * wobble
        spot = (int(x - pad), int(base + dy - pad * 1.8))
        if shadow:
            d = max(2, int(f.size * 0.06))
            img.paste(Image.new("RGB", g.size, shadow), (spot[0] + d, spot[1] + d), g)
        img.paste(Image.new("RGB", g.size, color), spot, g)
        x += adv


def board(name, size, bg, lines, border=None, extra=None):
    img = Image.new("RGB", size, bg)
    d = ImageDraw.Draw(img)
    W, H = size
    if border:
        m = int(min(W, H) * 0.05)
        d.rounded_rectangle((m, m, W - m, H - m), radius=m * 2, outline=border, width=max(3, m // 2))
    if extra:
        extra(d, W, H)
    for text, key, cx, cy, w, h, color, *rest in lines:
        paint(img, text, key, cx * W, cy * H, w * W, h * H, color,
              rest[0] if rest else 0.6, rest[1] if len(rest) > 1 else None)
    img.save(OUT / f"{name}.png", optimize=True)


def bowl(cx, cy, r, color, steam):
    def go(d, W, H):
        x, y, s = cx * W, cy * H, r * H
        d.pieslice((x - s, y - s, x + s, y + s), 0, 180, fill=color)
        d.rectangle((x - s * 1.12, y - s * .1, x + s * 1.12, y + s * .08), fill=color)
        d.rectangle((x - s * .4, y + s * .9, x + s * .4, y + s * 1.08), fill=color)
        for k in (-.45, 0, .45):
            pts = [(x + s * k + math.sin(t * 1.1) * s * .1, y - s * .3 - t * s * .13) for t in range(7)]
            d.line(pts, fill=steam, width=max(3, int(s * .1)), joint="curve")
    return go


def signs():
    def warung(d, W, H):
        bowl(.085, .5, .24, MUSTARD, CREAM)(d, W, H)
        bowl(.915, .5, .24, MUSTARD, CREAM)(d, W, H)
    board("sign_warung", (1024, 200), RED, [
        ("WARUNG BU ENDANG", "round", .5, .39, .70, .36, CREAM, .8, "#7E2E25"),
        ("kopi   mi rebus   nasi rames   gorengan", "marker", .5, .75, .62, .16, MUSTARD)], border=CREAM, extra=warung)
    board("sign_kos", (768, 320), CREAM, [
        ("TERIMA KOS", "round", .5, .30, .84, .30, RED, .9),
        ("PUTRA PUTRI", "round", .5, .60, .72, .20, TEAL, .8),
        ("kamar mandi dalam, tanya Bu Endang", "marker", .5, .82, .82, .11, INK)], border=TEAL)
    board("sign_kos_small", (256, 384), TEAL, [
        ("KOS", "round", .5, .28, .7, .22, CREAM), ("BU", "round", .5, .52, .4, .13, MUSTARD),
        ("ENDANG", "round", .5, .73, .8, .14, CREAM)], border=CREAM)
    board("sign_menu", (384, 512), "#3F4A41", [
        ("MENU", "chalk", .5, .10, .5, .1, MUSTARD),
        ("Kopi hitam   4rb", "chalk", .5, .25, .8, .07, CREAM), ("Es teh   5rb", "chalk", .5, .37, .6, .07, CREAM),
        ("Mi rebus telur   12rb", "chalk", .5, .49, .84, .07, CREAM), ("Nasi rames   15rb", "chalk", .5, .61, .8, .07, CREAM),
        ("Gorengan   2rb", "chalk", .5, .73, .7, .07, CREAM), ("Boleh utang dulu? TIDAK", "chalk", .5, .90, .86, .07, ORANGE)])
    board("sign_minimarket", (1024, 160), CREAM, [
        ("SERBA DEKAT", "black", .5, .5, .62, .5, RED, 0)],
        extra=lambda d, W, H: (d.rectangle((0, 0, W, H * .13), fill=TEAL), d.rectangle((0, H * .87, W, H), fill=MUSTARD)))
    board("sign_minimarket_pole", (256, 384), RED, [
        ("SERBA", "black", .5, .36, .84, .16, CREAM, 0), ("DEKAT", "black", .5, .57, .84, .16, CREAM, 0),
        ("24 JAM", "round", .5, .84, .6, .1, MUSTARD, 0)])
    board("sign_promo", (384, 512), MUSTARD, [
        ("PROMO", "impact", .5, .2, .8, .18, RED, 0), ("Beli 2", "round", .5, .47, .7, .14, INK, 0),
        ("Gratis 1", "round", .5, .65, .8, .14, INK, 0), ("sabun dan mi instan", "round", .5, .86, .8, .07, RED, 0)], border=RED)
    board("sign_laundry", (640, 256), "#CFE3E6", [
        ("LAUNDRY KILOAN", "round", .5, .36, .86, .26, BLUE), ("6rb per kilo, wangi 3 hari", "marker", .5, .72, .8, .17, INK)], border=BLUE)
    board("sign_pulsa", (512, 256), MUSTARD, [
        ("PULSA", "impact", .5, .33, .62, .36, RED), ("token listrik  paket data", "round", .5, .74, .84, .15, INK)], border=RED)
    board("sign_ronda", (640, 192), "#55713F", [
        ("POS RONDA", "round", .5, .38, .74, .36, CREAM), ("RT 05  Gang Kenari", "marker", .5, .76, .6, .2, MUSTARD)], border=CREAM)
    board("sign_musala", (768, 192), "#3E7C60", [
        ("MUSALA AL IKHLAS", "round", .5, .40, .82, .34, CREAM, .3), ("Gang Kenari RT 05", "marker", .5, .77, .5, .18, MUSTARD)], border=MUSTARD)
    board("sign_bengkel", (640, 192), BLUE, [
        ("BENGKEL PAK UDIN", "impact", .5, .38, .84, .38, CREAM), ("tambal ban  ganti oli", "marker", .5, .78, .66, .19, MUSTARD)])
    board("sign_warteg", (900, 192), "#4E8F6B", [
        ("WARTEG MBAK YUL", "round", .5, .40, .84, .42, CREAM, .6, "#2F5A42"), ("masakan rumahan, bisa bungkus", "marker", .5, .80, .6, .16, MUSTARD)])
    board("sign_bangunan", (900, 192), MUSTARD, [
        ("TOKO BANGUNAN MAKMUR", "impact", .5, .40, .84, .40, RED), ("cat  pipa  semen  paku", "round", .5, .80, .5, .15, INK)])
    board("sign_fotokopi", (900, 192), "#F0D9C0", [
        ("FOTOKOPI & ATK", "black", .5, .40, .8, .42, BLUE, 0), ("jilid  print  laminating", "round", .5, .80, .5, .15, RED)])
    board("sign_apotek", (900, 192), CREAM, [
        ("APOTEK SEHAT WARAS", "round", .55, .5, .78, .4, "#3E7C60", 0)],
        extra=lambda d, W, H: (d.rounded_rectangle((W * .05, H * .36, W * .135, H * .64), 8, fill="#3E7C60"),
                               d.rounded_rectangle((W * .077, H * .2, W * .108, H * .8), 8, fill="#3E7C60")))
    board("sign_salon", (900, 192), PLUM, [
        ("Salon Cantika", "brush", .5, .40, .7, .5, "#F2C9B0", .2), ("potong  creambath  smoothing", "round", .5, .82, .56, .13, CREAM)])
    board("sign_kopi", (900, 192), INK, [
        ("KOPI TETANGGA", "rock", .5, .5, .7, .42, MUSTARD, 0)])
    board("sign_halte", (640, 160), BLUE, [("HALTE KENARI", "round", .5, .5, .8, .5, CREAM, 0)])
    board("sign_dijual", (384, 256), CREAM, [
        ("DIJUAL", "impact", .5, .34, .8, .36, RED), ("tanpa perantara", "marker", .5, .72, .76, .17, INK)], border=INK)
    board("sign_parkir", (384, 256), CREAM, [
        ("JANGAN PARKIR", "impact", .5, .34, .86, .24, RED), ("depan pintu, makasih", "marker", .5, .70, .84, .17, INK)], border=RED)
    board("sign_flyover", (900, 220), "#3E7C60", [
        ("Pusat Kota", "round", .34, .33, .5, .27, CREAM, 0), ("Terminal Timur", "round", .40, .71, .62, .27, CREAM, 0)], border=CREAM,
        extra=lambda d, W, H: (d.line((W * .87, H * .78, W * .87, H * .3), fill=CREAM, width=16),
                               d.polygon([(W * .87, H * .14), (W * .83, H * .36), (W * .91, H * .36)], fill=CREAM)))


def mural():
    """Mural warga di tembok samping ruko: matahari, bukit atap, burung kenari."""
    W, H = 1024, 384
    img = Image.new("RGB", (W, H), "#A9C6D3")
    d = ImageDraw.Draw(img)
    d.ellipse((640, 40, 860, 260), fill=MUSTARD)
    for x, w, h, c in [(0, 130, 200, "#7C9AA8"), (120, 90, 270, "#8FAAB5"), (230, 120, 160, "#7C9AA8"), (820, 90, 230, "#8FAAB5"), (920, 104, 170, "#7C9AA8")]:
        d.rounded_rectangle((x, H - h, x + w, H + 20), 14, fill=c)
        for yy in range(H - h + 24, H - 60, 30):
            for xx in range(x + 16, x + w - 20, 26):
                d.rounded_rectangle((xx, yy, xx + 13, yy + 17), 3, fill="#F0D9A8")
    cols = ["#EFC2A0", "#BFD8C2", "#F3E3C7", "#D9A27E", "#C9D8DC"]
    for i in range(9):
        x = i * 118 - 20
        h = 70 + (i * 37) % 50
        d.rectangle((x, H - h, x + 108, H), fill=cols[i % 5])
        d.polygon([(x - 12, H - h), (x + 54, H - h - 48), (x + 120, H - h)], fill=[ORANGE, RED, "#A85C40"][i % 3])
        d.rounded_rectangle((x + 40, H - 46, x + 66, H), 5, fill="#7A5236")
        d.rounded_rectangle((x + 12, H - h + 16, x + 32, H - h + 38), 3, fill=BLUE)
    for x, y, s in [(440, 110, 1.2), (560, 70, .8), (330, 60, .7)]:
        d.ellipse((x - 34 * s, y - 20 * s, x + 30 * s, y + 22 * s), fill="#F2C54E")
        d.ellipse((x + 12 * s, y - 34 * s, x + 46 * s, y - 2 * s), fill="#F2C54E")
        d.polygon([(x + 44 * s, y - 22 * s), (x + 60 * s, y - 16 * s), (x + 44 * s, y - 10 * s)], fill=ORANGE)
        d.polygon([(x - 30 * s, y - 4 * s), (x - 70 * s, y - 22 * s), (x - 62 * s, y + 6 * s)], fill="#D9A23C")
        d.polygon([(x - 14 * s, y - 6 * s), (x + 12 * s, y - 2 * s), (x - 20 * s, y + 16 * s)], fill="#D9A23C")
        d.ellipse((x + 28 * s, y - 25 * s, x + 34 * s, y - 19 * s), fill=INK)
    paint(img, "GANG KENARI", "round", 215, 56, 380, 58, CREAM, 1.2, "#55717E")
    img.save(OUT / "mural.png", optimize=True)


def shade(hex_, k):
    c = [int(hex_[i:i + 2], 16) for i in (1, 3, 5)]
    return tuple(max(0, min(255, int(v * k))) for v in c)


def tiles():
    """Tekstur berulang: harus nyambung di keempat tepi."""
    # Conblock susunan bata selang-seling, 1.2 m per ulangan.
    S = 768
    img = Image.new("RGB", (S, S), "#8E857C")
    d = ImageDraw.Draw(img)
    bw, bh = S // 6, S // 12
    tones = ["#B8ACA0", "#B1A599", "#BFB2A4", "#AEA49B", "#B9A898"]
    for r in range(12):
        off = (r % 2) * bw // 2
        first = [tones[rng.randrange(5)] for _ in range(6)]
        for c in range(-1, 7):
            x, y = c * bw + off, r * bh
            col = shade(first[c % 6], 1.0)
            d.rounded_rectangle((x + 3, y + 3, x + bw - 4, y + bh - 4), 9, fill=col)
    img.save(OUT / "paving.png", optimize=True)

    def ceramic(name, base, grout, motif=None, n=4, size=512, var=.03):
        im = Image.new("RGB", (size, size), grout)
        dd = ImageDraw.Draw(im)
        t = size // n
        for r in range(n):
            for c in range(n):
                x, y = c * t, r * t
                dd.rounded_rectangle((x + 3, y + 3, x + t - 4, y + t - 4), 6, fill=shade(base, 1 + rng.uniform(-var, var)))
                if motif:
                    motif(dd, x, y, t, r, c)
        im.save(OUT / f"{name}.png", optimize=True)

    def flower(dd, x, y, t, r, c):
        m = t / 2
        for a in range(4):
            an = math.pi / 4 + a * math.pi / 2
            px, py = x + m + math.cos(an) * t * .21, y + m + math.sin(an) * t * .21
            dd.ellipse((px - t * .13, py - t * .13, px + t * .13, py + t * .13), fill="#C4623F")
        dd.ellipse((x + m - t * .1, y + m - t * .1, x + m + t * .1, y + m + t * .1), fill=MUSTARD)
        for sx in (0, 1):
            for sy in (0, 1):
                cx, cy = x + 4 + sx * (t - 9), y + 4 + sy * (t - 9)
                dd.pieslice((cx - t * .2, cy - t * .2, cx + t * .2, cy + t * .2), [0, 270, 90, 180][sx * 2 + sy], [90, 360, 180, 270][sx * 2 + sy], fill="#4E8F8A")

    def checker(dd, x, y, t, r, c):
        if (r + c) % 2:
            dd.rounded_rectangle((x + 3, y + 3, x + t - 4, y + t - 4), 6, fill="#C0755A")

    ceramic("tile_white", "#EFE6D6", "#C9BBA8")
    ceramic("tile_green", "#8DB5A0", "#D9D2C0", var=.06)
    ceramic("tile_blue", "#8FB2C2", "#DAD6CA", var=.06)
    ceramic("tile_motif", "#F0E2C8", "#C2B29C", flower, 2)
    ceramic("tile_check", "#EAD9BF", "#BFAE98", checker)
    ceramic("tile_floor", "#C98A6C", "#A56F56", var=.05)

    # Bata telanjang untuk tembok yang plesternya copot.
    img = Image.new("RGB", (512, 512), "#C2B09A")
    d = ImageDraw.Draw(img)
    for r in range(8):
        first = [rng.choice(["#B9694A", "#C07452", "#AD5F43", "#C47E5C"]) for _ in range(4)]
        for c in range(-1, 5):
            x, y = c * 128 + (r % 2) * 64, r * 64
            d.rounded_rectangle((x + 4, y + 4, x + 123, y + 59), 10, fill=first[c % 4])
    img.save(OUT / "brick.png", optimize=True)


signs()
mural()
tiles()
print(len(list(OUT.glob("*.png"))), "tekstur")
