"""Baca motions.glb langsung dari byte-nya, persis yang dilihat three.js.

Sengaja tidak lewat importer Blender: kalau eksportirnya salah, importir yang
sama bisa saja menutupi kesalahannya.
"""
import json
import struct

import numpy as np

TYPES = {"SCALAR": 1, "VEC3": 3, "VEC4": 4, "MAT4": 16}
# glTF (Y atas) ke Blender (Z atas)
AXIS = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)


def quat_matrix(q):
    x, y, z, w = np.moveaxis(q / np.linalg.norm(q, axis=-1, keepdims=True), -1, 0)
    return np.stack((1 - 2 * (y*y + z*z), 2 * (x*y - w*z), 2 * (x*z + w*y),
                     2 * (x*y + w*z), 1 - 2 * (x*x + z*z), 2 * (y*z - w*x),
                     2 * (x*z - w*y), 2 * (y*z + w*x), 1 - 2 * (x*x + y*y)), -1).reshape(q.shape[:-1] + (3, 3))


class MotionFile:
    def __init__(self, path):
        raw = open(path, "rb").read()
        size = struct.unpack("<I", raw[12:16])[0]
        self.doc = json.loads(raw[20:20 + size])
        self.bin = raw[28 + size:]
        self.nodes = self.doc["nodes"]
        self.names = [n.get("name", f"node{i}") for i, n in enumerate(self.nodes)]
        self.parent = [None] * len(self.nodes)
        for i, n in enumerate(self.nodes):
            for k in n.get("children", []):
                self.parent[k] = i
        self.order = []
        stack = list(self.doc["scenes"][0]["nodes"])
        while stack:
            i = stack.pop()
            self.order.append(i)
            stack += self.nodes[i].get("children", [])
        self.clips = {a["name"]: a for a in self.doc.get("animations", [])}

    def data(self, i):
        a = self.doc["accessors"][i]
        v = self.doc["bufferViews"][a["bufferView"]]
        n = TYPES[a["type"]]
        start = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        return np.frombuffer(self.bin, "<f4", a["count"] * n, start).reshape(-1, n).astype(float)

    def tracks(self, clip):
        a = self.clips[clip]
        for ch in a["channels"]:
            s = a["samplers"][ch["sampler"]]
            yield self.names[ch["target"]["node"]], ch["target"]["path"], self.data(s["input"])[:, 0], self.data(s["output"])

    def pose(self, clip=None, fps=30):
        """Rotasi delta dan posisi tiap tulang dalam sumbu Blender, per frame."""
        tracks, dur = {}, 0.0
        if clip:
            for name, path, t, v in self.tracks(clip):
                tracks[name, path] = (t, v)
                dur = max(dur, t[-1])
        n = int(round(dur * fps)) + 1
        time = np.arange(n) / fps
        rot, pos = {}, {}
        for i in self.order:
            node, name = self.nodes[i], self.names[i]
            q = np.tile(np.array(node.get("rotation", (0, 0, 0, 1)), float), (n, 1))
            p = np.tile(np.array(node.get("translation", (0, 0, 0)), float), (n, 1))
            for path in ("rotation", "translation"):
                if (name, path) in tracks:
                    t, v = tracks[name, path]
                    out = np.stack([np.interp(time, t, v[:, k]) for k in range(v.shape[1])], 1)
                    if path == "rotation":
                        q = out
                    else:
                        p = out
            m = quat_matrix(q)
            if self.parent[i] is not None:
                pn = self.names[self.parent[i]]
                p = pos[pn] + np.einsum("fij,fj->fi", rot[pn], p)
                m = rot[pn] @ m
            rot[name], pos[name] = m, p
        return time, rot, pos

    def load(self, clip):
        _, r0, p0 = self.pose()
        time, r, p = self.pose(clip)
        D, P, H = {}, {}, {}
        for b in r:
            D[b] = AXIS @ r[b] @ np.swapaxes(r0[b], -1, -2) @ AXIS.T
            P[b] = p[b] @ AXIS.T
            H[b] = (p0[b] @ AXIS.T)[0]
        return time, D, P, H
