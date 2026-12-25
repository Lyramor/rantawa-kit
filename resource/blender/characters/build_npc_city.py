"""NPC kota Rantawa, satu entri per orang.

    Blender -b --factory-startup -P build_npc_city.py -- npc_bakso [turn face clip|none]

Satu proses satu orang: pustaka badan menyimpan tulang ayun di variabel global,
jadi dua karakter dalam satu proses bisa saling mengotori.
Ukuran, umur, clip, dan pilihan warna semuanya di CAST, lalu ditulis ke
resource/glb/npc/index.json (entri orang lain di berkas itu tidak disentuh).
"""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("KLIP_SCRATCH", "/private/tmp/claude-501/s/189422828807/scratchpad/npc/body")
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import body as B
import bpy
import numpy as np

import clay
import extras_npc as X
from build_jaya import backpack

OUT = clay.GLB / "npc"
PREVIEW = OUT / "preview"
OLD_BROW = "#4A3C35"


def person(id_, build, skin, face):
    c = B.Character(id_, scale=CAST[id_]["scale"], build=build, skin=skin, detail=.5)
    c.add_face(face)
    return c


def gold():
    return B.cmat("metal_gold", "#D9A441", .35)


# ---------------------------------------------------------------- orang-orangnya

def npc_bakso():
    """Tukang bakso: kurus liat, kulit gosong matahari, senyum lebar."""
    c = person("npc_bakso", B.Build.preset("slim", belly=.010, arm=.044), "skin_4",
               B.Face(width=.97, jaw=.93, cheek=.90, chin=.016, eye_w=.040, eye_up=.0290, eye_lo=.0270, eye_tilt=-.002, lid=.22, iris=.0275, pupil=.0148,
                      iris_color="#4A2A18", brow_h=.0120, brow_arch=.013, brow_z=.062, brow_tilt=-.004, nose=(.033, .024, .021), mouth_w=.045,
                      mouth_curve=.0085, lip="#7E4433", blush=.30, creases=1.0, ear=1.12))
    X.moustache(c, "#2A211E", w=.036, thick=.0080, droop=.007)
    main = B.cloth("#C0664A", "shirt")
    c.add("outfit", B.tee(c, main, hem=.475, sleeve=.44, trim=B.cloth("#8E4433", "trim"), loose=.004), B.trousers(c, B.cloth("#77654F", "pants"), hem=.155, ease=.016, flare=.010),
          X.flip_flops(c, "#5FA0A0", "ink"))
    c.add("outfit", X.towel(c), X.waist_bag(c))
    c.add_skin(arm_from=.30, leg_from=.225, foot="shod")
    c.add("hair", X.buzz(c))
    c.add("outfit", X.cap_hat(c, B.cloth("#3F6B73", "cap"), badge=None))
    return c


def npc_bapak():
    """Bapak-bapak kaus polos: perut maju, rambut mundur, mata ngantuk."""
    c = person("npc_bapak", B.Build.preset("belly", belly=.060), "skin_3",
               B.Face(width=1.02, jaw=1.10, cheek=1.12, chin=.004, eye_w=.039, eye_up=.0285, eye_lo=.0280, eye_tilt=-.005, lid=.34, iris=.0275, pupil=.0150,
                      iris_color="#55321D", brow_h=.0088, brow_arch=.006, brow_z=.066, brow_tilt=-.006, brow_color=OLD_BROW, nose=(.036, .026, .023),
                      mouth_w=.036, mouth_curve=.002, lip="#93543F", blush=.45, creases=.9, ear=1.15))
    X.stubble(c, 1.0)
    c.add("outfit", B.tee(c, B.cloth("#9DBBC6", "shirt"), ease=.014, hem=.485, sleeve=.40, trim=B.cloth("#4C6478", "trim"), loose=.004),
          B.shorts(c, B.cloth("#6E5B4A", "pants"), hem=.255), X.flip_flops(c, "#B5483A", "cream"))
    c.add_skin(arm_from=.27, leg_from=.33, foot="shod")
    c.add("hair", B.hair_thin(c, "#4A413C", target=5200))
    return c


def npc_ibu_belanja():
    """Ibu belanja: daster bunga dan kerudung pendek, alis tipis, siap nawar."""
    c = person("npc_ibu_belanja", "stout", "skin_2",
               B.Face(width=1.0, jaw=1.08, cheek=1.13, eye_w=.043, eye_up=.0325, eye_lo=.0290, eye_tilt=.006, lid=.12, iris=.0290, pupil=.0150, iris_color="#5C3520",
                      lash=.0036, wing=.009, brow_h=.0060, brow_arch=.016, brow_z=.0615, brow_x=(-.036, .038), brow_tilt=.000, nose=(.030, .021, .018), mouth_w=.033, mouth_curve=.0055,
                      lip="#B9473F", lip_h=.0050, blush=.95, creases=.5, ear=0))
    X.mole(c, .052, 1.128)
    c.add("outfit", B.dress(c, "plum", hem=.155, sleeve=.52, paint=B.flower_print("#8A6590", "#F3DFC4", "mustard", "#7F9A72", spacing=.082, size=1.15), tag="daster"),
          B.sandals(c, "#C98A9B", "#5A4A44", "slide"))
    c.add_skin(arm_from=.40, leg_from=.225, foot="shod", neck=False)
    c.add("outfit", B.hijab_draped(c, B.cloth("#E4C08A", "hijab"), front=.800, back=.835, side=.858, window=(.157, 1.224, .169), target=9500))
    return c


def npc_ojol():
    """Pengemudi GASIN: jaket kuning-ungu, helm terpasang sebagai prop_helmet."""
    c = person("npc_ojol", B.Build.preset("medium", belly=.012), "#AD6F46",
               B.Face(width=.99, jaw=1.03, cheek=.95, chin=.010, eye_w=.043, eye_up=.0330, eye_lo=.0290, eye_tilt=.000, lid=.18, iris=.0290, pupil=.0155, iris_color="#5E3620",
                      brow_h=.0130, brow_arch=.008, brow_z=.0640, brow_tilt=.002, nose=(.031, .025, .020), mouth_w=.041, mouth_curve=.0070, lip="#8F4F3B", blush=.40, ear=.92))
    X.stubble(c, .60)
    X.moustache(c, w=.028, thick=.0052, droop=.008)
    y, p = B.cloth("#E0A63A", "jacket"), B.cloth("#55394F", "jacket_trim")
    # Ungu di pundak dan garis miring di pinggang, sama dengan motornya.
    yoke = lambda x, z, y_: np.maximum(.862 + .10 * np.clip(x - .02, 0, .2) - z, x - .40)
    c.add("outfit", B.jacket(c, y, gap=0, trim=p, panels=[(p, yoke)], target=6800))
    f = c.top.f0
    refl = B.cloth("#F3E3C7", "stripe")
    a = np.arange(28) * 2 * np.pi / 28
    c.add("outfit", B.strap_piece(c.top.torso, np.stack([np.sin(a) * .2, -np.cos(a) * .16, np.full(28, .632)], 1), .0100, refl, .0060, .0055, closed=True, n=64))
    gasin = X.label("label_gasin_cloth", X.TEX / "gasin.png")
    c.add("outfit", X.patch(f, (0, 0, .752), .160, .072, gasin, .0035, back=True, crop=(.08, .14, .92, .86)), X.patch(f, (.078, 0, .800), .062, .026, gasin, .0035, crop=(.08, .14, .92, .86)))
    c.add("outfit", B.trousers(c, B.cloth("#4B4850", "pants"), ease=.013), B.shoes(c, "#5A4A44", "#A08C74", "ink"))
    c.add_skin(arm_from=.80, foot=None)
    c.add("hair", X.buzz(c))
    X.helmet_prop(c)
    return c


def npc_kantor_pria():
    """Orang kantor: jangkung, kacamata kotak, kemeja masuk, dasi, kartu pegawai."""
    c = person("npc_kantor_pria", B.Build.preset("slim", chest_w=.132, neck=.074), "skin_1",
               B.Face(width=.96, jaw=.94, cheek=.84, chin=.018, eye_w=.041, eye_up=.0300, eye_lo=.0285, eye_tilt=.004, lid=.16, iris=.0285, pupil=.0155, iris_color="#5B3A24",
                      brow_h=.0095, brow_arch=.007, brow_z=.0720, brow_tilt=.003, nose=(.024, .027, .019), mouth_w=.034, mouth_curve=.003, lip="#B06B55", blush=.40))
    c.add("outfit", B.shirt(c, B.cloth("#C3D6DF", "shirt"), sleeve=.93, hem=.560, buttons="cream"))
    c.add("outfit", B.trousers(c, B.cloth("#4A4F5E", "pants"), waist=.62), B.shoes(c, "#5B3D2E", "ink", "#3A2820", h=.022))
    c.add("outfit", X.belt(c, .564, "#3A2820", gold()), X.tie(c, B.cloth("#8C4450", "tie")),
          X.slab(c.top.f0, (.074, .775), .046, .062, B.cloth("white"), .0065), X.slab(c.top.f0, (.074, .783), .024, .024, B.cloth("#5E86A0"), .0085, r=.004, target=120))
    c.add_skin(arm_from=.80, foot=None)
    c.add("hair", X.hair_side(c, "#2A211E"))
    c.add("prop_glasses", X.glasses(c, "#3A302C", .061, .046, .0046, 3.2))
    return c


def npc_kantor_wanita():
    """Orang kantor perempuan: sanggul rendah, blus peach, rok span, anting."""
    c = person("npc_kantor_wanita", B.Build.preset("petite", bust=.012, hip_w=.136), "#DBA06F",
               B.Face(width=.95, jaw=.91, cheek=.96, chin=.008, eye_w=.045, eye_up=.0350, eye_lo=.0290, eye_tilt=.009, lid=.14, iris=.0305, pupil=.0155, iris_color="#6B4226",
                      lash=.0042, wing=.013, brow_h=.0072, brow_arch=.014, brow_z=.0710, brow_tilt=.001, nose=(.021, .020, .016), mouth_w=.033, mouth_curve=.0055,
                      lip="#B5414A", lip_h=.0050, blush=.70, ear=.88))
    c.add("outfit", B.shirt(c, B.cloth("#EBC0AE", "shirt"), sleeve=.80, hem=.570, open_=.012, buttons="mustard"))
    c.add("outfit", X.pencil_skirt(c, B.cloth("#6B4A63", "skirt")), X.flats(c, "#4A3640"))
    c.add("outfit", X.belt(c, .578, "#4A3640", gold(), .0115), X.lanyard(c, "#4E9A94", low=.715))
    c.add_skin(arm_from=.68, leg_from=.30, foot="shod")
    c.add("hair", X.hair_low_bun(c, "#33241D", 4, .070, tie="#B5483A", wisps=False), X.fringe(c, "#33241D", 26, 30, 1500))
    for s in (1, -1):
        c.add("outfit", B.ball_piece((s * .224, -.008, 1.168), (.017, .017, .017), gold(), "head", 1))
    return c


def npc_mahasiswa():
    """Mahasiswa gondrong belah tengah, flanel kebuka, tas selempang."""
    c = person("npc_mahasiswa", B.Build.preset("slim", chest_w=.127), "#C78A58",
               B.Face(width=.97, jaw=.92, cheek=.82, chin=.014, eye_w=.043, eye_up=.0320, eye_lo=.0305, eye_tilt=-.003, lid=.26, iris=.0300, pupil=.0160, iris_color="#6A4327",
                      brow_h=.0100, brow_arch=.006, brow_z=.0660, brow_tilt=-.003, nose=(.025, .026, .018), mouth_w=.036, mouth_curve=.0035, lip="#A8604A", blush=.45))
    X.moustache(c, w=.023, thick=.0034, droop=.007)
    j = B.jacket(c, B.cloth("#A9543F", "flannel"), "#EFE3CC", sleeve=.90, ease=.024, hem=.465, gap=.040, zipper=None, collar="none", rib=False,
                             paint=B.checks("#A9543F", "#3E4A63", "#EBC79A", .050), target=7200)
    c.add("outfit", j[0], X.inner_tee(c, "#EFE3CC", .040, .0125))
    c.add("outfit", B.trousers(c, B.cloth("#5C7894", "pants"), ease=.014, flare=.008), B.shoes(c, B.cloth("#F0E6D6", "shoes"), "#D9C4A0", "#5C7894"))
    c.add("outfit", X.sling_bag(c, "#45586B"))
    c.add_skin(arm_from=.77, foot=None)
    c.add("hair", X.hair_curtain(c))
    return c


def npc_mahasiswi():
    """Mahasiswi: kerudung lilac rapi, sweter krem, rok panjang, ransel."""
    c = person("npc_mahasiswi", "petite", "skin_1",
               B.Face(width=.96, jaw=.94, cheek=1.12, chin=.0, eye_w=.047, eye_up=.0390, eye_lo=.0325, eye_tilt=.006, lid=.06, iris=.0325, pupil=.0168, iris_color="#7B4A2A",
                      lash=.0036, wing=.009, brow_h=.0068, brow_arch=.011, brow_z=.0630, brow_x=(-.036, .034), nose=(.021, .018, .015), mouth_w=.031, mouth_curve=.0075, lip="#C76A62",
                      lip_h=.0046, blush=1.0, ear=0))
    c.add("outfit", B.hoodie(c, B.cloth("#EBD7B4", "sweater"), trim=B.cloth("#D3B78C", "trim"), ease=.028, hem=.505, strings=None, pocket=False, target=5400)[:6])
    c.add("outfit", B.skirt(c, B.cloth("#71819F", "skirt"), hem=.085, flare=.062, pleat=.030, n_pleat=11), B.shoes(c, "#F0E6D6", "#D9C4A0", "#B9A3C9"))
    c.add_skin(arm_from=.80, foot=None, neck=False)
    c.add("outfit", B.hijab_sporty(c, B.cloth("#BBA5CB", "hijab"), trim=B.cloth("#9C84AE", "hijab_trim"), window=(.160, 1.226, .170), target=6000))
    c.add("prop_backpack", backpack(c, B.cloth("#C9727A", "bag"), B.cloth("#8E4A55", "bag_trim")))
    return c


def npc_satpam():
    """Satpam: tegap, kumis tebal, seragam biru dongker, topi pet."""
    c = person("npc_satpam", B.Build.preset("athletic", chest_w=.152, chest_d=.110, belly=.022, waist_w=.132, neck=.088), "#8E5836",
               B.Face(width=1.0, jaw=1.14, cheek=.95, chin=.012, eye_w=.040, eye_up=.0290, eye_lo=.0265, eye_tilt=.003, lid=.20, iris=.0275, pupil=.0150, iris_color="#452818",
                      brow_h=.0155, brow_arch=.005, brow_z=.0600, brow_tilt=.002, brow_x=(-.044, .046), nose=(.036, .026, .021), mouth_w=.036, mouth_curve=.001, lip="#7A4231",
                      blush=.25, creases=.5, ear=1.08))
    X.moustache(c, w=.043, thick=.0125, droop=.012, z=1.1745, target=700)
    navy, dark, g = B.cloth("#3D4F72", "uniform"), B.cloth("#2C3853", "uniform_dark"), gold()
    c.add("outfit", B.shirt(c, navy, sleeve=.45, hem=.560, buttons=g))
    f = c.top.f0
    c.add("outfit", B.trousers(c, dark, waist=.62), B.shoes(c, "#37322F", "ink", "#4A4340", high=.02))
    c.add("outfit", X.belt(c, .564, "#37322F", g, .0185), X.epaulettes(c, dark, g), X.whistle_cord(c),
          [X.slab(f, (s * .070, .792), .058, .026, dark, .0052) for s in (1, -1)], X.slab(f, (-.070, .826), .056, .016, B.cloth("cream"), .0050),
          B.ball_piece(B.snap_to(f, [(.070, -.2, .842)], .004)[0], (.026, .010, .030), g, "chest", 1))
    c.add_skin(arm_from=.33, foot=None)
    c.add("hair", X.buzz(c))
    c.add("outfit", X.peaked_cap(c, navy, dark, gold=g))
    return c


def npc_kasir():
    """Penjaga SERBA DEKAT: rompi teal bis merah, poni, kuncir kuda, senyum siap jual pulsa."""
    c = person("npc_kasir", B.Build.preset("petite", chest_w=.126, bust=.010), "#D0935F",
               B.Face(width=.98, jaw=1.0, cheek=1.08, chin=-.002, eye_w=.044, eye_up=.0345, eye_lo=.0300, eye_tilt=.002, lid=.10, iris=.0305, pupil=.0160, iris_color="#5A3621",
                      lash=.0042, wing=.013, brow_h=.0072, brow_arch=.008, brow_z=.0670, nose=(.027, .021, .017), mouth_w=.040, mouth_curve=.0090, lip="#B55A50", blush=.80))
    X.mole(c, -.070, 1.182, .0040)
    c.add("outfit", B.tee(c, B.cloth("#F3E3C7", "shirt"), hem=.495, sleeve=.44, trim=B.cloth("#B5483A", "vest_trim")))
    c.add("outfit", B.trousers(c, B.cloth("#4B4850", "pants")), B.shoes(c, "#B5483A", "cream", "cream"))
    c.add("outfit", X.vest(c, B.cloth("#4E9A94", "vest"), B.cloth("#B5483A", "vest_trim")))
    f = lambda P: c.top.torso_only(P) - .011
    logo = X.label("label_serba_dekat", X.TEX / "serba_dekat.png")
    c.add("outfit", X.patch(f, (0, 0, .765), .150, .094, logo, .004, back=True, crop=(.12, .265, .88, .735)), X.patch(f, (.080, 0, .800), .052, .032, logo, .004, nx=5, crop=(.12, .265, .88, .735)),
          X.slab(f, (-.080, .805), .050, .020, B.cloth("cream"), .0040))
    c.add_skin(arm_from=.31, foot=None)
    c.add("hair", B.hair_ponytail(c, "#2E211C", tie=B.cloth("#B5483A", "vest_trim"), length=.33, target=6400), X.fringe(c, "#2E211C", 14, 24, 1700))
    return c


def npc_remaja():
    """Remaja nongkrong: kaus kegedean, celana longgar, kaus kaki tinggi, headphone."""
    c = person("npc_remaja", B.Build.preset("slim", arm=.038, forearm=.034), "#BD7F50",
               B.Face(width=.98, jaw=.90, cheek=1.02, chin=-.004, eye_w=.045, eye_up=.0360, eye_lo=.0320, eye_tilt=.007, lid=.20, iris=.0310, pupil=.0165, iris_color="#6B3F24",
                      brow_h=.0092, brow_arch=.004, brow_z=.0640, brow_tilt=-.002, nose=(.025, .019, .016), mouth_w=.032, mouth_curve=-.001, lip="#9C5A45", blush=.55, ear=1.10))
    base = "#7468A6"
    c.add("outfit", B.tee(c, B.cloth(base, "shirt"), hem=.435, sleeve=.60, loose=.020, trim=B.cloth("#F0D9A8", "trim"), target=5600))
    c.add("outfit", X.slab(c.top.f0, (0, .765), .130, .030, B.cloth("#F0D9A8", "trim"), .0035), X.slab(c.top.f0, (0, .722), .130, .014, B.cloth("#D9773F"), .0035))
    c.add("outfit", B.shorts(c, B.cloth("#D2C2A4", "pants"), hem=.215, ease=.026, flare=.020), B.sandals(c, "#D9773F", "cream", "slide", .026))
    c.add("outfit", X.socks(c, "#F6EDDE"), X.headphones(c))
    c.add_skin(arm_from=.47, leg_from=.285, foot=None)
    c.add("hair", X.two_block(c))
    return c


def npc_nenek():
    """Nenek: kebaya kembang, kain batik, sanggul putih kecil, senyum keriput."""
    c = person("npc_nenek", B.Build.preset("soft", waist_w=.146, belly=.022, arm=.048), "#B97F52",
               B.Face(width=.97, jaw=1.02, cheek=1.02, chin=.006, eye_w=.037, eye_up=.0255, eye_lo=.0245, eye_tilt=-.008, lid=.26, iris=.0255, pupil=.0138, iris_color="#5B4030",
                      lash=.0022, brow_h=.0058, brow_arch=.012, brow_z=.0620, brow_tilt=-.007, brow_color="#B9AFA3", nose=(.031, .023, .021), mouth_w=.034, mouth_curve=.0095,
                      lip="#99564A", lip_h=.0030, blush=.60, creases=1.5, ear=1.08))
    kebaya = B.cloth("#D39AA0", "kebaya")
    j = B.jacket(c, kebaya, "#F3E3C7", sleeve=.86, ease=.018, hem=.435, gap=.026, zipper=None, collar="none", rib=False,
                             paint=B.flower_print("#D39AA0", "#F6E6D0", "#C4623F", "#8C9A6E", spacing=.070, size=.85, seed=4), target=6400)
    c.add("outfit", j[0], X.inner_tee(c, "#F3E3C7", .026))
    t = c.top
    edge = [B.strap_piece(t.f0, [t.front(s * (.026 * float(np.interp(z, [.46, .7, .96], [1.15, .95, 1.25])) + .005), z) for z in np.linspace(.925, .450, 9)], .0080,
                          B.cloth("#A65F6B", "kebaya_trim"), .0036, .0008, n=36) for s in (1, -1)]
    c.add("outfit", edge, B.ball_piece(B.snap_to(t.f0, [(0, -.2, .800)], -.004)[0], (.022, .012, .022), gold(), "chest", 1))
    c.add("outfit", B.sarong(c, "#6B4630", hem=.075, paint=B.batik("#6B4630", "#D9B98A", "#4A3340", .062), over=False, tag="batik")[0], B.sandals(c, "#7A5236", "ink", "slide"))
    c.add_skin(arm_from=.72, leg_from=.15, foot="shod")
    c.add("hair", X.hair_low_bun(c, "#CFC7BC", 46, .066, wisps=False, hairline=[(0, 44), (22, 42), (44, 30), (60, 12), (72, -2), (82, -3), (92, 5), (106, 1), (122, -22), (145, -38), (180, -42)]))
    for s in (1, -1):
        c.add("outfit", B.ball_piece((s * .236, -.006, 1.152), (.016, .016, .020), gold(), "head", 1))
    c.add("prop_glasses", X.glasses(c, "#A8763E", .054, .047, .0034, 2.0, 1.254))
    return c


# ---------------------------------------------------------------- daftar pemain

def _t(**kw):
    return {f"cloth_{k}": v for k, v in kw.items()}


CAST = dict(
    npc_bakso=dict(scale=.97, gender="m", age=43, walk_clip="walk", idle_clips=["idle", "talk_a", "cook"],
                   tints=[_t(shirt="#6E8052", trim="#4F5E3A", cap="#8E4433"), _t(shirt="#D9C09A", trim="#9A6A42", cap="#6B4A63")]),
    npc_bapak=dict(scale=.97, gender="m", age=49, walk_clip="walk_tired", idle_clips=["idle", "squat_idle", "talk_b", "sit_idle"],
                   tints=[_t(shirt="#D08A5E", trim="#8A4F33", pants="#5A6470"), _t(shirt="#A9BE93", trim="#5F7350", pants="#4E4A52"), _t(shirt="#EADCC2", trim="#B5483A", pants="#7B6A8A")]),
    npc_ibu_belanja=dict(scale=.93, gender="f", age=41, walk_clip="walk", idle_clips=["idle", "talk_big", "idle_hips"],
                         tints=[_t(hijab="#8FB0A8"), _t(hijab="#C98A9B"), _t(hijab="#6F86A3")]),
    npc_ojol=dict(scale=1.0, gender="m", age=31, walk_clip="walk_brisk", idle_clips=["idle", "phone_look", "sit_idle"],
                  tints=[_t(pants="#5B6B80"), _t(pants="#6E6552")]),
    npc_kantor_pria=dict(scale=1.05, gender="m", age=29, walk_clip="walk_brisk", idle_clips=["idle", "phone_call", "phone_look"],
                         tints=[_t(shirt="#F1E7D8", tie="#3F6B73", pants="#5B4A40"), _t(shirt="#D9B3AE", tie="#4A4F5E", pants="#3F4450"), _t(shirt="#B7C9A8", tie="#6B4630", pants="#5E5A62")]),
    npc_kantor_wanita=dict(scale=.98, gender="f", age=27, walk_clip="walk_brisk", idle_clips=["idle", "phone_look", "talk_a"],
                           tints=[_t(shirt="#BFD8C2", skirt="#4A5A66"), _t(shirt="#F1E7D8", skirt="#8A4038"), _t(shirt="#A9C6D3", skirt="#4B4850")]),
    npc_mahasiswa=dict(scale=1.04, gender="m", age=20, walk_clip="walk", idle_clips=["idle_tired", "phone_look", "lean_wall"],
                       tints=[_t(pants="#4B4850", shoes="#B5483A"), _t(pants="#A08B6A", shoes="#4B5A70")]),
    npc_mahasiswi=dict(scale=.94, gender="f", age=20, walk_clip="walk_brisk", idle_clips=["idle", "phone_look", "listen"],
                       tints=[_t(hijab="#D8B7A0", hijab_trim="#B78F76", sweater="#9DB79A", trim="#7E9A7C", skirt="#6B5648", bag="#D9A441", bag_trim="#9A6A42"),
                              _t(hijab="#8CA9B8", hijab_trim="#6C8A9A", sweater="#E3B4A6", trim="#C9917F", skirt="#55506A", bag="#4E7F7A", bag_trim="#355954"),
                              _t(hijab="#EADCC6", hijab_trim="#C9B28E", sweater="#A56A6E", trim="#834E55", skirt="#4B4850", bag="#6E8052", bag_trim="#4F5E3A")]),
    npc_satpam=dict(scale=1.03, gender="m", age=39, walk_clip="walk", idle_clips=["idle", "idle_hips", "listen"],
                    tints=[_t(uniform="#8A6F52", uniform_dark="#574433"), _t(uniform="#E6DCC8", uniform_dark="#3A4560")]),
    npc_kasir=dict(scale=.95, gender="f", age=22, walk_clip="walk", idle_clips=["idle", "talk_a", "listen"],
                   tints=[_t(shirt="#A9C6D3", pants="#5C6F88"), _t(shirt="#E9B9A0", pants="#6A5848")]),
    npc_remaja=dict(scale=.90, gender="m", age=15, walk_clip="walk", idle_clips=["phone_look", "idle_tired", "laugh"],
                    tints=[_t(shirt="#5F9488", trim="#F3E3C7", pants="#4F5668"), _t(shirt="#C96F54", trim="#F0D9A8", pants="#5F6B4F"), _t(shirt="#EFE3CC", trim="#4E7F7A", pants="#7A5A48")]),
    npc_nenek=dict(scale=.87, gender="f", age=71, walk_clip="walk_tired", idle_clips=["idle_tired", "sit_idle", "listen"],
                   tints=[_t(kebaya_print="#C9DCC4", kebaya_trim="#5F7F6A"), _t(kebaya_print="#C2D2E8", kebaya_trim="#566C8A")]),
)
CAST["npc_ibu_belanja"]["tints"] = [t | {"cloth_daster_print": m} for t, m in zip(CAST["npc_ibu_belanja"]["tints"], ("#FFD9A8", "#C8E6D2", "#FFC9C0"))]
CAST["npc_mahasiswa"]["tints"] = [t | {"cloth_flannel_print": m} for t, m in zip(CAST["npc_mahasiswa"]["tints"], ("#A9D8C8", "#C9C4E8"))]


# ---------------------------------------------------------------- pratinjau

FACES = dict(rest={}, smile=dict(smile=1), angry=dict(angry=1), surprised=dict(surprised=1), sad=dict(sad=1), blink=dict(blink_L=1, blink_R=1), mouth_A=dict(mouth_A=1),
             mouth_I=dict(mouth_I=1), mouth_U=dict(mouth_U=1), mouth_O=dict(mouth_O=1), mouth_M=dict(mouth_M=1), laugh=B.EMOTIONS["laugh"])
CLIPS = [("walk", .15), ("walk", .62), ("walk_brisk", .1), ("walk_brisk", .45), ("sit_idle", 1.0), ("talk_a", 1.84), ("phone_look", 4.0)]


def save_index(id_, c):
    path = OUT / "index.json"
    data = json.loads(path.read_text()) if path.exists() else {}
    names = {m.name for o in c.objects.values() for m in o.data.materials}
    for t in CAST[id_]["tints"]:
        assert set(t) <= names, f"{id_}: tint tidak dikenal {set(t) - names}"
    tris = sum(len(o.data.polygons) for o in c.objects.values())
    e = CAST[id_]
    data[id_] = dict(scale=e["scale"], tris=tris, gender=e["gender"], age=e["age"], walk_clip=e["walk_clip"], idle_clips=e["idle_clips"], tints=e["tints"])
    path.write_text(json.dumps(data, indent=1))


def sheet(c, parts):
    PREVIEW.mkdir(parents=True, exist_ok=True)
    os.makedirs(B.SCRATCH, exist_ok=True)
    tmp = lambda n: f"{B.SCRATCH}/{c.name}__{n}.jpg"
    rig, s = c.rig, c.scale
    if "turn" in parts:
        B.montage([B.shot(tmp(v), v, (620, 860), s) for v in ("front", "quarter", "side", "back")], PREVIEW / f"{c.name}_turnaround.jpg", 4)
    if "face" in parts:
        fs = []
        for i, (n, m) in enumerate(FACES.items()):
            B.set_morphs(c.objects["face"], **m)
            fs.append(B.face_shot(tmp(n), s, 14 if i % 2 == 0 else -28, (430, 460)))
        B.set_morphs(c.objects["face"])
        B.montage(fs, PREVIEW / f"{c.name}_face.jpg", 6)
    if "clip" in parts:
        fs = []
        for n, t in CLIPS:
            B.pose_clip(rig, n, t)
            seat = clay.box("tmp_seat", (.38, .36, .03), (0, .26, .31), B.cloth("wood")) if n == "sit_idle" else None
            for v in (28, 100, -150):
                fs.append(B.shot(tmp(f"{n}{t}_{v}"), v, (430, 540), s, (0, 0, .78), 5.2))
            if seat:
                bpy.data.objects.remove(seat)
        B.clear_pose(rig)
        B.montage(fs, PREVIEW / f"{c.name}_clips.jpg", 7)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not args or args[0] not in CAST:
        raise SystemExit("pilih satu: " + " ".join(CAST))
    c = globals()[args[0]]()
    c.finish(f"npc/{args[0]}")
    save_index(args[0], c)
    sheet(c, args[1:] or ["turn", "face", "clip"])
