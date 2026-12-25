"""Pohon hemat untuk jarak jauh dan daun gembul untuk perdu.

Semua normalnya dihitung dari elips asalnya, bukan dari segitiga, jadi bola
80 segitiga pun terlihat halus.
"""
import math

import numpy as np

from kampung_lib import curve, ico, mix, smooth, tube


def ellipsoid(c, r, sub=2, R=None):
    """Titik, muka, dan normal elips. r = jari-jari tiap sumbu, R = putaran."""
    D, F = ico(sub)
    V, N = D * r, D / np.asarray(r, float)
    N /= np.linalg.norm(N, axis=1)[:, None]
    if R is not None:
        V, N = V @ R.T, N @ R.T
    return V + c, F[0], N


def crown(b, base, lobes, tone, seen=None, mat="far", fade=None, light="#C3D07A", dark="#48684A"):
    """Tajuk dari beberapa gumpal. Muka yang tenggelam di gumpal lain, di perut
    bawah, atau membelakangi desa dibuang."""
    base = np.asarray(base, float)
    C = np.array([l[0] for l in lobes], float)
    R = np.array([l[1] for l in lobes], float)
    lo, hi = (C[:, 1] - R[:, 1]).min(), (C[:, 1] + R[:, 1]).max()
    for i in range(len(lobes)):
        V, F, N = ellipsoid(C[i], R[i])
        keep = N[F][:, :, 1].max(1) > -.5
        for j in range(len(lobes)):
            if j != i:
                keep &= ~((((V[F] - C[j]) / R[j]) ** 2).sum(-1) < .92).all(1)
        if seen is not None:
            keep &= (N[F].mean(1) @ seen > -.3)
        F = F[keep]
        if not len(F):
            continue
        used, inv = np.unique(F, return_inverse=True)
        V, N, F = V[used], N[used], inv.reshape(F.shape)
        # Terang di puncak, gelap di perut dan di lekuk antargumpal.
        t = np.clip((V[:, 1] - lo) / (hi - lo), 0, 1) * .55 + np.clip(N[:, 1] * .5 + .5, 0, 1) * .45
        near = np.min([(((V - C[j]) / R[j]) ** 2).sum(1) if j != i else np.full(len(V), 9.) for j in range(len(lobes))], 0)
        t = t * (.62 + .38 * smooth((near - .9) / .8))
        c = np.where(t[:, None] < .52, mix(mix(tone, dark, .72), tone, smooth(t / .52)), mix(tone, mix(tone, light, .62), smooth((t - .52) / .42)))
        b.add((V + base, [F]), fade(c) if fade else c, mat, closed=False, normal=N)


def tree_lobes(rng, w, h, n):
    """Letak gumpal: satu besar di tengah, sisanya melingkar dan naik."""
    out = [((0, h * .52, 0), (w * .34, h * .42, w * .34))]
    a0 = rng.uniform(0, 6.28)
    for i in range(n - 1):
        a = a0 + i * 2.39996
        u = (i + .5) / (n - 1)
        r = w * (.32 - .2 * u) * rng.uniform(.85, 1.15)
        k = w * rng.uniform(.19, .27)
        out.append(((math.cos(a) * r, h * (.3 + .5 * u), math.sin(a) * r), (k, k * rng.uniform(.75, .98), k)))
    return out


def trunk(b, base, h, r, mat="far", fade=None, lean=(0, 0)):
    p = np.asarray(base, float)
    V, F = tube([p - [0, .4, 0], p + [lean[0], h, lean[1]]], [r, r * .7], 5)
    c = np.repeat(mix("#7A5C46", "#9A7A5C", .4)[None], len(V), 0)
    b.add((V, F), fade(c) if fade else c, mat)


def palm_lod(b, base, h, seed, fronds=9, segs=4, L=2.3, mat="far", fade=None, bend=.8, tr=.15):
    """Kelapa hemat: tiap pelepah dua lembar terlipat dengan tepi bergerigi."""
    rng = np.random.default_rng(seed)
    f = fade or (lambda c: c)
    a = rng.uniform(0, 6.28)
    P = np.asarray(base, float) + curve([(0, -.2, 0), (math.cos(a) * bend * .4, h * .6, math.sin(a) * bend * .4), (math.cos(a) * bend, h, math.sin(a) * bend)], 6)
    V, F = tube(P, [tr * 1.5, tr, tr * .8], 5)
    b.add((V, F), f(np.repeat(mix("trunk", "#B59A78", .4)[None], len(V), 0)), mat)
    top = P[-1]
    m = segs * 2 + 1
    t = np.linspace(0, 1, m)
    for i in range(fronds):
        yaw = i * 2.39996 + seed
        el = [1.0, .5, .05][i % 3] + rng.uniform(-.1, .1)
        ang = el - 1.5 * t ** 1.2
        hz = np.concatenate([[0], np.cumsum(np.cos(ang[:-1]))]) * L / (m - 1)
        y = np.concatenate([[0], np.cumsum(np.sin(ang[:-1]))]) * L / (m - 1)
        d, s = np.array([math.sin(yaw), 0, math.cos(yaw)]), np.array([math.cos(yaw), 0, -math.sin(yaw)])
        mid = top + hz[:, None] * d + (y + .08)[:, None] * [0, 1, 0]
        w = L * .27 * np.sin(np.pi * np.clip(t * .85 + .12, 0, 1)) ** .7 * np.where(np.arange(m) % 2, 1.12, .66)
        w[-1] = .02
        for q in (-1, 1):
            edge = mid + (s * q) * w[:, None] * .86 + d * (w * .45)[:, None] - np.array([0, 1, 0]) * (w * .5)[:, None]
            V = np.concatenate([mid, edge])
            k = np.arange(m - 1)
            F = np.stack([k, k + 1, k + 1 + m, k + m], 1)
            N = np.tile(np.array([0, .92, 0]) + s * q * .28 + d * .15, (2 * m, 1))
            c = np.concatenate([mix("leaf", "#C6CE78", .3 + .4 * t), mix("leaf_dark", "leaf", .3 + .6 * t)])
            b.add((V, [F]), f(c), mat, closed=False, normal=N / np.linalg.norm(N, axis=1)[:, None])


def bamboo_lod(b, base, h, seed, fade=None, mat="far"):
    """Rumpun bambu jauh: bulu-bulu tinggi yang merunduk ke luar."""
    rng = np.random.default_rng(seed)
    f = fade or (lambda c: c)
    for i in range(6):
        a = i * 2.39996 + seed
        out = rng.uniform(.7, 1.5)
        hh = h * rng.uniform(.75, 1.05)
        d = np.array([math.cos(a), 0, math.sin(a)])
        P = np.asarray(base, float) + curve([d * .15, d * out * .4 + [0, hh * .6, 0], d * out * 1.5 + [0, hh, 0]], 5)
        V, F = tube(P, [.09, .05], 3)
        b.add((V, F), f(np.repeat(mix("bamboo_green", "bamboo", rng.random())[None], len(V), 0)), mat)
        for u, r in ((.62, .75), (.82, .72), (.98, .5)):
            c = np.array([np.interp(u, np.linspace(0, 1, 5), P[:, k]) for k in range(3)])
            crown(b, c, [((0, 0, 0), (r * 1.15, r * .95, r * 1.15))], mix("#93AE58", "leaf", rng.random() * .6), None, mat, fade)


def plump_leaf(L, w, th=.5, seg=5):
    """Daun tebal berujung bulat, tumbuh ke +Z. 30 segitiga."""
    t = np.array([.0, .22, .55, .84, 1.0])
    r = np.array([.0, .74, 1.0, .68, .0]) * w / 2
    a = np.arange(seg) * math.tau / seg
    V, N = [[0, 0, 0]], [[0, .3, -1]]
    for i in (1, 2, 3):
        dr = (r[i + 1] - r[i - 1]) / ((t[i + 1] - t[i - 1]) * L)
        for q in a:
            V.append([r[i] * math.cos(q), r[i] * th * math.sin(q) + .12 * L * t[i] * (1 - t[i]) * 2, t[i] * L])
            N.append([math.cos(q) * th, math.sin(q), -dr * .6])
    V.append([0, 0, L])
    N.append([0, .3, 1])
    F3 = [[0, 1 + (k + 1) % seg, 1 + k] for k in range(seg)] + [[1 + 2 * seg + k, 1 + 2 * seg + (k + 1) % seg, 1 + 3 * seg] for k in range(seg)]
    F4 = [[1 + i * seg + k, 1 + i * seg + (k + 1) % seg, 1 + (i + 1) * seg + (k + 1) % seg, 1 + (i + 1) * seg + k] for i in (0, 1) for k in range(seg)]
    N = np.array(N, float)
    return np.array(V, float), [np.array(F3), np.array(F4)], N / np.linalg.norm(N, axis=1)[:, None]
