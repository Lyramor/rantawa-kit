"""Buka ulang tiap GLB, ukur, dan render. Ini yang menilai hasil ekspor, bukan scene asalnya.

    Blender -b --factory-startup -P check.py -- [--index] [--view f|b|s] [id ...]
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *  # noqa: F403

DIR = clay.GLB / "props"
TILES = Path("/private/tmp/claude-501/s/189422828807/scratchpad/props/tiles")
TILES.mkdir(parents=True, exist_ok=True)
VIEWS = dict(f=(0.75, -1, 0.42), b=(-0.75, 1, 0.42), s=(1, -0.02, 0.12), n=(0.02, -1, 0.1), t=(0.3, -0.75, 1.1))
args = sys.argv[sys.argv.index("--") + 1:]
index = "--index" in args
views = args[args.index("--view") + 1] if "--view" in args else "f"
ids = [a for a in args if not a.startswith("--") and a != views] or sorted(p.stem for p in DIR.glob("*.glb"))
data = {}
for pid in ids:
    clay.reset()
    bpy.ops.import_scene.gltf(filepath=str(DIR / f"{pid}.glb"))
    bpy.context.view_layer.update()
    obs = [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.name.startswith("Icosphere")]
    pts = [o.matrix_world @ v.co for o in obs for v in o.data.vertices]
    lo = V([min(p[i] for p in pts) for i in range(3)])
    hi = V([max(p[i] for p in pts) for i in range(3)])
    size, mid = hi - lo, (hi + lo) / 2
    prims = sum(len(o.data.materials) for o in obs)
    nodes = sorted(o.name for o in bpy.context.scene.objects)
    data[pid] = dict(size=[round(size.x, 3), round(size.z, 3), round(size.y, 3)], min=[round(lo.x, 3), round(lo.z, 3), round(-hi.y, 3)],
                     tris=clay.tris(obs), draws=prims, nodes=nodes)
    print("CHECK", pid, data[pid])
    if index:
        continue
    for v in views:
        d = V(VIEWS[v]).normalized()
        dist = size.length * 0.5 / math.tan(math.atan(18 / 70)) * 1.06
        clay.preview(TILES / f"{pid}_{v}.jpg", mid + d * dist, mid, (700, 700), 70, 16, floor=lo.z > -0.02)
if index:
    (Path("/private/tmp/claude-501/s/189422828807/scratchpad/props") / "raw.json").write_text(json.dumps(data))
