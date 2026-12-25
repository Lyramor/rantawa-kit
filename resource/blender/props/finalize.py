"""Tulis index.json dari hasil `check.py -- --index`, lalu susun lembar pratinjau.

    ~/.venvs/tools/bin/python finalize.py
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "glb" / "props"
raw = json.loads(Path("/private/tmp/claude-501/s/189422828807/scratchpad/props/raw.json").read_text())

FACE_UP = "hp piring_nasi sendok mangkok_bakso gelas_teh payung buku_utang wajan spatula gitar".split()
UPRIGHT = "plastik_belanja paket helm helm_ojol tas_kurir koper laptop".split()
HANGING = "pot_gantung kabel_kusut kandang_burung spanduk layangan".split()
index = {}
for pid, d in sorted(raw.items()):
    e = dict(size=d["size"], tris=d["tris"], nodes=d["nodes"], min=d["min"], draws=d["draws"])
    # rest = cara menaruh barang pegangan di lantai atau meja, sumbu glTF.
    if pid in FACE_UP:
        e["rest"] = dict(rotX=-90, y=round(-d["min"][2], 3))
    elif pid in UPRIGHT:
        e["rest"] = dict(rotX=0, y=round(-d["min"][1], 3))
    e["origin"] = "grip" if pid in FACE_UP + UPRIGHT else "hang" if pid in HANGING else "floor"
    if pid in ("helm", "helm_ojol"):
        e["origin"] = "head_center"
    if pid in ("laptop", "paket"):
        e["origin"] = "floor"
    index[pid] = e
(OUT / "index.json").write_text(json.dumps(index, indent=1, ensure_ascii=False))

SHEETS = {
    "vehicles_1": "motor_a_f motor_a_b motor_a_s motor_b_f motor_b_b motor_b_s",
    "vehicles_2": "motor_ojol_f motor_ojol_b motor_ojol_s sepeda_f sepeda_b sepeda_s",
    "vehicles_3": "mobil_f mobil_b mobil_s angkot_f angkot_b angkot_s",
    "vehicles_4": "bajaj_f bajaj_b gerobak_bakso_f gerobak_bakso_b gerobak_gorengan_f gerobak_gorengan_b",
    "plants_1": "pot_a_f pot_b_f pot_c_f pot_gantung_f semak_f pisang_f",
    "plants_2": "pohon_mangga_f pohon_mangga_b pohon_ketapang_f pohon_ketapang_b",
    "street_1": "tiang_listrik_f lampu_jalan_f kabel_kusut_f jemuran_f tong_sampah_f galon_f",
    "street_2": "tabung_gas_f kursi_plastik_f meja_warung_f bangku_panjang_f ember_f sapu_f",
    "street_3": "sandal_pasang_f kandang_burung_f rambu_jalan_f portal_gang_f papan_pengumuman_f spanduk_f",
    "animals": "kucing_a_f kucing_a_n kucing_b_f kucing_b_n ayam_f layangan_f",
    "handheld_1": "hp_f piring_nasi_f sendok_f mangkok_bakso_f gelas_teh_f plastik_belanja_f",
    "handheld_2": "payung_f paket_f helm_f helm_ojol_f helm_ojol_b tas_kurir_b",
    "handheld_3": "buku_utang_f wajan_f spatula_f gitar_f koper_f laptop_f",
}
(OUT / "preview").mkdir(exist_ok=True)
for name, tiles in SHEETS.items():
    subprocess.run([sys.executable, HERE / "sheet.py", OUT / "preview" / f"{name}.jpg", *tiles.split()], check=True)
over = [p for p, e in index.items() if e["tris"] > 10000]
off = [p for p, e in index.items() if e["origin"] == "floor" and abs(e["min"][1]) > .004]
print(len(index), "properti; lewat anggaran:", over, "; tidak di lantai:", off)
