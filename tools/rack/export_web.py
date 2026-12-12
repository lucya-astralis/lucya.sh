"""The test stack for the website: tools/rack/stack.blend as .gltf + .bin, one node per
machine, ready for concept/rack/rack3d.js to move them one at a time.

    blender -b tools/rack/stack.blend -P tools/rack/export_web.py -- [--out concept/rack]

Build stack.blend first (stack.py --save); this only reads it and never saves it back.

The same goes for a machine the page shows on its own, in the stack's place. For aoi's
MacBook Pro the lid stays a node of its own, so the page can open it:

    blender -b tools/rack/a2141.blend -P tools/rack/export_web.py -- --name a2141 --apart lid

gives a2141 (the base, a2141-mesh) and under it lid (lid-mesh), turning about x.

What changes on the way out:
  - the floor, the lights and the cameras stay behind: the page lights its own scene;
  - every machine's parts are joined into one mesh under its root, so a machine costs
    one draw call per material instead of one per part (183k triangles in some 370
    parts become 14 nodes);
  - the two tables are renamed lack-lower and lack-upper, since three.js drops the dot
    from lack.001;
  - no UVs: nothing on the rack has a texture, every look is a material from
    common.PALETTE at its plain values. The surfaces the renders put over them
    (common.FINISHES: grain, wear, rounded edges, coats) come off, and acrylic and the
    plugs lose their transmission. Lamps go out lit; the page dims and lights them itself;
  - quantized (KHR_mesh_quantization, which three.js reads without a decoder, so the
    CSP stays as it is): positions as 16-bit steps of the machine's largest extent
    (0.01 mm on a 700 mm server), normals as 8-bit. The step and the corner go on the
    mesh node as scale and translation, one scale on all three axes, so the normals need
    no correction. 24 bytes a vertex become 12.

Node names, each a child of the scene: lack-lower, lack-upper, x3650m3, case3u, r720,
rpi4, es48lite, x3650m5, rx1330m1, c20x, sys5018d, ds918, macmini, surfacepro5, z230,
z440, and cables and
trinkets when the stack was built with --decor. Each holds one mesh, <name>-mesh; a
sticker is in the mesh of what it is stuck to. Axes as glTF has them: +Y up, the fronts
face +Z, metres.
"""
import argparse
import hashlib
import json
import os
import sys

import bpy
import numpy as np
from mathutils import Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.normpath(os.path.join(HERE, "..", ".."))
RENAME = {"lack": "lack-lower", "lack.001": "lack-upper"}
STUDIO = ("floor",)
# what plain() leaves behind that only the renders want: a coat of nothing still makes
# three.js take its heavier physical shader
RENDER_ONLY = ("KHR_materials_transmission", "KHR_materials_volume", "KHR_materials_clearcoat",
               "KHR_materials_sheen")


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(prog="export_web")
    ap.add_argument("--out", default=os.path.join(SITE, "concept", "rack"))
    ap.add_argument("--name", default="stack")
    ap.add_argument("--apart", default="",
                    help="nodes to keep apart from their machine, joined on their own, so the page "
                         "can move them: lid for the A2141")
    return ap.parse_args(argv)


def strip_studio():
    for ob in list(bpy.data.objects):
        if ob.type in ("LIGHT", "CAMERA") or ob.name in STUDIO:
            bpy.data.objects.remove(ob)


def join_machine(root, apart=()):
    """Joins every mesh under root into one, a child of root, named <root>-mesh. A node
    named in `apart` and what hangs from it are left out, to be joined on their own."""
    def kept(ob):
        while ob is not None and ob is not root:
            if ob.name in apart:
                return True
            ob = ob.parent
        return False
    parts = [o for o in root.children_recursive if o.type == "MESH" and not kept(o)]
    if root.type == "MESH":
        parts.insert(0, root)
    if not parts:
        return None
    for ob in bpy.data.objects:
        ob.select_set(False)
    for ob in parts:
        if ob.data.users > 1:              # a linked duplicate: join would share its data
            ob.data = ob.data.copy()
        ob.select_set(True)
    keep = parts[0]
    with bpy.context.temp_override(active_object=keep, selected_editable_objects=parts,
                                   selected_objects=parts):
        bpy.ops.object.join()
    # a node kept apart hangs from the root itself, where it is, so the empties it hung
    # from can go: the lid of a base built tilted keeps the tilt in its own turn
    for ob in list(root.children_recursive):
        if ob.name in apart and ob.parent is not root:
            world = ob.matrix_world.copy()
            ob.parent = root
            ob.matrix_world = world
    # whatever was parented in between (empties) has nothing left to carry
    for ob in list(root.children_recursive):
        if ob.type == "EMPTY" and not kept(ob):
            bpy.data.objects.remove(ob)
    if keep is not root:
        world = keep.matrix_world.copy()
        keep.parent = root
        keep.matrix_world = world
    keep.name = keep.data.name = f"{root.name}-mesh"
    return keep


FLOAT, BYTE, USHORT = 5126, 5120, 5123
ARRAY_BUFFER = 34962


def quantize(path):
    """Rewrites the .gltf + .bin beside it with quantized positions and normals (see
    the docstring). Indices and everything else are carried over as they are."""
    with open(path, encoding="utf8") as f:
        g = json.load(f)
    bin_path = os.path.join(os.path.dirname(path), g["buffers"][0]["uri"])
    with open(bin_path, "rb") as f:
        old = f.read()

    def read(i):
        a = g["accessors"][i]
        v = g["bufferViews"][a["bufferView"]]
        dtype = {FLOAT: np.float32, USHORT: np.uint16, 5125: np.uint32}[a["componentType"]]
        width = {"SCALAR": 1, "VEC3": 3}[a["type"]]
        start = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        return np.frombuffer(old, dtype, a["count"] * width, start).reshape(-1, width)

    out = bytearray()
    views, accessors = [], []

    def put(data, stride=None, target=None, **accessor):
        while len(out) % 4:
            out.append(0)
        view = {"buffer": 0, "byteOffset": len(out), "byteLength": len(data)}
        if stride:
            view["byteStride"] = stride
        if target:
            view["target"] = target
        out.extend(data)
        views.append(view)
        accessors.append(dict(bufferView=len(views) - 1, **accessor))
        return len(accessors) - 1

    remap = {}
    for node in g["nodes"]:
        if "mesh" not in node:
            continue
        mesh = g["meshes"][node["mesh"]]
        prims = mesh["primitives"]
        pos = np.concatenate([read(p["attributes"]["POSITION"]) for p in prims])
        lo = pos.min(axis=0)
        step = float((pos.max(axis=0) - lo).max()) / 65535.0
        for p in prims:
            p_pos = read(p["attributes"]["POSITION"])
            q = np.zeros((len(p_pos), 4), np.uint16)            # padded to 8 bytes a vertex
            q[:, :3] = np.clip(np.rint((p_pos - lo) / step), 0, 65535)
            n = read(p["attributes"]["NORMAL"])
            qn = np.zeros((len(n), 4), np.int8)                  # padded to 4 bytes a vertex
            qn[:, :3] = np.clip(np.rint(n * 127.0), -127, 127)
            p["attributes"]["POSITION"] = put(
                q.tobytes(), 8, ARRAY_BUFFER, componentType=USHORT, count=len(q), type="VEC3",
                min=q[:, :3].min(axis=0).tolist(), max=q[:, :3].max(axis=0).tolist())
            p["attributes"]["NORMAL"] = put(
                qn.tobytes(), 4, ARRAY_BUFFER, componentType=BYTE, normalized=True,
                count=len(qn), type="VEC3")
            i = p["indices"]
            if i not in remap:
                a = g["accessors"][i]
                remap[i] = put(read(i).tobytes(), None, 34963, componentType=a["componentType"],
                               count=a["count"], type="SCALAR")
            p["indices"] = remap[i]
        # the step and the corner become the node's own: T R S x T(lo) S(step)
        t = Vector(node.get("translation", (0, 0, 0)))
        x, y, z, w = node.get("rotation", (0, 0, 0, 1))
        r = Quaternion((w, x, y, z))
        s = Vector(node.get("scale", (1, 1, 1)))
        node["translation"] = list(t + r @ (s * Vector(lo.tolist())))
        node["scale"] = list(s * step)

    g["accessors"], g["bufferViews"] = accessors, views
    g["buffers"][0]["byteLength"] = len(out)
    # the .bin's version rides in its uri, so a new export never meets an old cached one
    g["buffers"][0]["uri"] = f"{os.path.basename(bin_path)}?v={hashlib.sha256(out).hexdigest()[:10]}"
    # see-through acrylic and plugs are for the renders: transmission costs three.js a pass
    # of its own, so on the page they stay as their plain colour
    for m in g.get("materials", []):
        for ext in RENDER_ONLY:
            m.get("extensions", {}).pop(ext, None)
        if not m.get("extensions", True):
            del m["extensions"]
    for key in ("extensionsUsed", "extensionsRequired"):
        g[key] = sorted((set(g.get(key, [])) - set(RENDER_ONLY)) | {"KHR_mesh_quantization"})
    with open(bin_path, "wb") as f:
        f.write(out)
    with open(path, "w", encoding="utf8", newline="\n") as f:
        json.dump(g, f, separators=(",", ":"))
    return len(old), len(out)


def main():
    a = args()
    apart = {n for n in a.apart.split(",") if n}
    strip_studio()
    C.plain()
    for name in apart:
        join_machine(bpy.data.objects[name])
    roots = [o for o in bpy.data.objects if o.parent is None]
    for root in roots:
        if root.type != "EMPTY":
            # a machine whose root is its own body: give it an empty to hang from
            holder = bpy.data.objects.new(root.name, None)
            root.users_collection[0].objects.link(holder)
            holder.matrix_world = root.matrix_world.copy()
            world = root.matrix_world.copy()
            root.name = f"{holder.name}-body"
            root.parent = holder
            root.matrix_world = world
            root = holder
        join_machine(root, apart)
        root.name = RENAME.get(root.name, root.name)
    for ob in bpy.data.objects:
        ob.select_set(True)
    os.makedirs(a.out, exist_ok=True)
    path = os.path.join(a.out, f"{a.name}.gltf")
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLTF_SEPARATE", use_selection=True, export_apply=True,
        export_texcoords=False, export_normals=True, export_tangents=False,
        export_lights=False, export_cameras=False, export_yup=True, export_extras=False,
        export_animations=False)
    before, after = quantize(path)
    for name in sorted(o.name for o in bpy.data.objects if o.parent is None):
        print("node", name, flush=True)
    print(f"wrote {path}, .bin {before / 1e6:.2f} MB quantized to {after / 1e6:.2f} MB", flush=True)
    with open(path, "rb") as f:
        print(f"MODEL_URL version for concept/rack/rack3d.js: ?v={hashlib.sha256(f.read()).hexdigest()[:10]}",
              flush=True)


main()
