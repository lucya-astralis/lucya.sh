"""A Japanese street-corner utility pole (電柱) for the footer, modelled from scratch.

    blender -b --factory-startup -P tools/mast/scene.py -- [--out <dir>] [--samples 128] [--draft] [--save]

Writes, into concept/street/ unless --out says otherwise:

    mast.gltf + mast.bin   the pole and everything fixed to it, plain PBR values (no procedural finish)
    mast.lines.json        the lines strung from it: each one's two ends, its sag, its radius and kind,
                           and the camera the page frames it with. The page hangs the lines itself, so
                           they can move in the wind; the glTF carries no line.
and into tools/mast/renders/:
    still.png              the same scene at dusk with the lamp lit, for lite devices (build.py makes
                           the WebP from it)

What is modelled, from the usual 6.6 kV distribution pole of a Japanese residential street (a 14 m
concrete pole, 12 m of it above the ground; sizes from photos and the common catalogues, not from
one maker's drawing):

    pole        tapered spun concrete, 370 mm at the ground, 190 mm at the top, with its cap
    steps       足場ボルト, the climbing bolts, staggered from 2.6 m up
    HV arm      腕金, a 1.8 m steel arm with its two arm ties and three pin insulators (高圧ピン碍子)
    cutouts     高圧カットアウト on a second arm, leads down to the transformer
    transformer 柱上変圧器 on two bands, its bushings on the lid
    LV rack     低圧ラック with three spool insulators
    telecom     a bracket for the messenger and the cable, with a closure (クロージャ)
    lamp        an LED street light on its arm; its lens is the material "lamp"
    signs       a blue address plate (星見町 1, a made-up ward), the pole number plate and a
                wrapped band
    guy         支線 with its insulator and the yellow guard (支線ガード)

Metres, Z up, the pole's foot at the origin, the street along X, the camera on -Y.
"""
import argparse
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:   # run from Blender's Text Editor
    HERE = os.path.dirname(bpy.path.abspath(bpy.context.space_data.text.filepath))
REPO = os.path.dirname(os.path.dirname(HERE))
D = math.radians

# ---- sizes ---------------------------------------------------------------------------------------------
H = 12.0                       # above the ground
R0, R1 = 0.185, 0.095          # radius at the ground, at the top


def r_at(z):
    """the pole's radius at height z"""
    return R0 + (R1 - R0) * max(0.0, min(1.0, z / H))


HV_Z = 11.55                   # top of the HV arm
CUT_Z = 10.95                  # the cutouts' arm
TR_Z = 9.05                    # the transformer's foot
LV_Z = (8.45, 8.15, 7.85)      # the rack's spools
TEL_Z = 6.35                   # the telecom bracket
LAMP_Z = 5.25                  # the lamp's arm
GUY_TOP = 10.55

# the camera the page frames the scene with (and the still): low on the street, looking up
CAMERA = {"pos": [-7.4, -10.6, 1.45], "target": [-1.6, 0.0, 7.4], "fov": 46.0}


# ---- scene ---------------------------------------------------------------------------------------------
def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    return sc


def lin(h):
    """sRGB hex to linear RGBA"""
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c) + (1.0,)


MATS = {}


def material(name, color, metal=0.0, rough=0.5, emit=None, strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = lin(color)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    if emit:
        p.inputs["Emission Color"].default_value = lin(emit)
        p.inputs["Emission Strength"].default_value = strength
    MATS[name] = m
    return m


def make_materials():
    material("concrete", "#8d8a84", rough=0.92)
    material("concrete_band", "#6f6c67", rough=0.9)
    material("steel", "#8f9497", metal=0.85, rough=0.45)       # hot-dip galvanised
    material("steel_dark", "#55595c", metal=0.8, rough=0.55)
    material("porcelain", "#e9e7e1", rough=0.18)
    material("porcelain_brown", "#6b4a35", rough=0.2)
    material("paint", "#a3a8a6", metal=0.1, rough=0.5)          # the transformer's grey
    material("cable", "#161616", rough=0.62)
    material("closure", "#3b3d3f", rough=0.55)
    material("guard", "#e8b81c", rough=0.5)
    material("guard_stripe", "#1b1b1b", rough=0.5)
    material("sign_blue", "#1f4fa1", rough=0.4)
    material("sign_white", "#f2f2ee", rough=0.45)
    material("sign_ink", "#1c1c1c", rough=0.5)
    material("band_red", "#b3292f", rough=0.5)
    material("lamp_body", "#c9cccd", metal=0.2, rough=0.4)
    material("lamp", "#fff2dc", rough=0.3, emit="#ffd9a0", strength=0.0)


def obj(name, bm, mats, parent=None, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(MATS[m])
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if parent:
        ob.parent = parent
    return ob


def cyl(bm, r1, r2, z0, z1, seg=24, mat=0, caps=True, m=None):
    """a frustum from z0 to z1 along Z, transformed by m"""
    res = bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=seg,
                                radius1=r1, radius2=r2, depth=z1 - z0)
    verts = res["verts"]
    bmesh.ops.translate(bm, verts=verts, vec=(0, 0, (z0 + z1) / 2))
    if m is not None:
        bmesh.ops.transform(bm, matrix=m, verts=verts)
    for f in {f for v in verts for f in v.link_faces}:
        f.material_index = mat
    return verts


def box(bm, sx, sy, sz, c=(0, 0, 0), mat=0, m=None):
    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res["verts"]
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=verts)
    bmesh.ops.translate(bm, verts=verts, vec=c)
    if m is not None:
        bmesh.ops.transform(bm, matrix=m, verts=verts)
    for f in {f for v in verts for f in v.link_faces}:
        f.material_index = mat
    return verts


def rod(bm, a, b, r, seg=10, mat=0):
    """a round bar from a to b"""
    a, b = Vector(a), Vector(b)
    d = b - a
    q = d.to_track_quat("Z", "Y")
    m = Matrix.Translation(a) @ q.to_matrix().to_4x4()
    return cyl(bm, r, r, 0, d.length, seg=seg, mat=mat, m=m)


def flat(bm, a, b, w, t, mat=0, up=(0, 0, 1)):
    """a flat bar from a to b, w wide, t thick"""
    a, b = Vector(a), Vector(b)
    d = b - a
    q = d.to_track_quat("Z", "Y")
    m = Matrix.Translation(a) @ q.to_matrix().to_4x4()
    return box(bm, w, t, d.length, c=(0, 0, d.length / 2), mat=mat, m=m)


def band(bm, z, h=0.05, t=0.012, mat=0):
    """a pole band at z"""
    r = r_at(z)
    cyl(bm, r + t, r + t, z - h / 2, z + h / 2, seg=28, mat=mat, caps=False)


# ---- the parts -----------------------------------------------------------------------------------------
def build_pole():
    bm = bmesh.new()
    # spun concrete, in rings so it can taper smoothly and carry the bands
    cyl(bm, R0, R1, 0.0, H, seg=40, mat=0)
    # the cap
    cyl(bm, R1 + 0.006, R1 * 0.55, H, H + 0.07, seg=40, mat=1)
    # the darker ring a pole carries at its set depth mark, and the maker's band
    cyl(bm, r_at(0.0) + 0.002, r_at(0.35) + 0.002, 0.0, 0.35, seg=40, mat=1, caps=False)
    return obj("pole", bm, ["concrete", "concrete_band"], smooth=True)


def build_steps():
    """climbing bolts, staggered on the two faces across the street"""
    bm = bmesh.new()
    z, side = 2.6, 1
    while z < 10.4:
        r = r_at(z)
        ang = D(90 if side > 0 else -90) + D(12 * side)
        d = Vector((math.cos(ang), math.sin(ang), 0))
        a = d * (r - 0.02) + Vector((0, 0, z))
        b = d * (r + 0.2) + Vector((0, 0, z))
        rod(bm, a, b, 0.011, seg=8)
        rod(bm, b, b + Vector((0, 0, 0.045)), 0.011, seg=8)   # the upturned tip
        # the nut against the pole
        cyl(bm, 0.022, 0.022, 0, 0.025, seg=6,
            m=Matrix.Translation(d * r + Vector((0, 0, z))) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4())
        z += 0.45
        side = -side
    return obj("steps", bm, ["steel"])


def pin_insulator(bm, at, mat=0):
    """a 6.6 kV pin insulator on its pin; returns where the line lies in its top groove"""
    x, y, z = at
    t = Matrix.Translation((x, y, 0))
    cyl(bm, 0.012, 0.012, z, z + 0.05, seg=10, mat=1, m=t)                 # the pin
    cyl(bm, 0.032, 0.05, z + 0.04, z + 0.07, seg=24, mat=mat, m=t)          # foot
    cyl(bm, 0.085, 0.06, z + 0.07, z + 0.095, seg=28, mat=mat, m=t)         # lower shed
    cyl(bm, 0.045, 0.045, z + 0.095, z + 0.12, seg=24, mat=mat, m=t)
    cyl(bm, 0.07, 0.05, z + 0.12, z + 0.14, seg=28, mat=mat, m=t)           # upper shed
    cyl(bm, 0.045, 0.038, z + 0.14, z + 0.175, seg=24, mat=mat, m=t)        # head with its groove
    return [x, y, z + 0.17]


def build_hv():
    bm = bmesh.new()
    y = 0.0
    r = r_at(HV_Z)
    # the arm: a 75 mm square steel pipe through a band on the pole, 1.8 m along the street
    box(bm, 1.8, 0.075, 0.075, c=(0, -(r + 0.04), HV_Z - 0.0375), mat=1)
    band(bm, HV_Z - 0.04, h=0.09, mat=1)
    # the arm ties, from the arm to a band 0.5 m lower
    for s in (-1, 1):
        flat(bm, (s * 0.62, -(r + 0.04), HV_Z - 0.075), (0, -(r_at(HV_Z - 0.5) + 0.02), HV_Z - 0.5),
             0.032, 0.006, mat=1)
    band(bm, HV_Z - 0.5, h=0.05, mat=1)
    # three pin insulators: two to the left of the pole, one to the right
    tops = [pin_insulator(bm, (x, -(r + 0.04), HV_Z)) for x in (-0.78, -0.36, 0.72)]
    ob = obj("hv", bm, ["porcelain", "steel"], smooth=False)
    return ob, tops


def build_cutouts():
    """the second arm with three cutouts, and the leads down to the transformer's bushings"""
    bm = bmesh.new()
    r = r_at(CUT_Z)
    box(bm, 1.2, 0.06, 0.06, c=(-0.25, -(r + 0.035), CUT_Z), mat=1)
    band(bm, CUT_Z, h=0.08, mat=1)
    feet = []
    for x in (-0.72, -0.48, -0.24):
        # a cutout: a white porcelain box on a bracket below the arm, its fuse door to the street
        box(bm, 0.11, 0.09, 0.26, c=(x, -(r + 0.09), CUT_Z - 0.2), mat=0)
        box(bm, 0.09, 0.012, 0.2, c=(x, -(r + 0.14), CUT_Z - 0.2), mat=0)
        rod(bm, (x, -(r + 0.035), CUT_Z - 0.03), (x, -(r + 0.07), CUT_Z - 0.07), 0.008, mat=1)
        feet.append((x, -(r + 0.09), CUT_Z - 0.34))
    return obj("cutouts", bm, ["porcelain", "steel"]), feet


def build_transformer(feet):
    """a 10 kVA pole transformer on two bands, on the pole's left"""
    bm = bmesh.new()
    cx, cy = -0.5, -0.04
    t = Matrix.Translation((cx, cy, 0))
    rr = 0.23
    cyl(bm, rr, rr, TR_Z, TR_Z + 0.78, seg=36, mat=0, m=t)              # the tank
    cyl(bm, rr + 0.012, rr + 0.012, TR_Z + 0.78, TR_Z + 0.81, seg=36, mat=0, m=t)   # lid flange
    cyl(bm, rr + 0.005, rr * 0.82, TR_Z + 0.81, TR_Z + 0.87, seg=36, mat=0, m=t)    # the domed lid
    cyl(bm, rr * 0.9, rr, TR_Z - 0.04, TR_Z, seg=36, mat=0, m=t)        # the bottom
    # cooling ribs down the tank
    for i in range(10):
        a = D(200 + i * 14)
        p = Vector((cx + math.cos(a) * rr, cy + math.sin(a) * rr, 0))
        m = Matrix.Translation(p) @ Matrix.Rotation(a, 4, "Z")
        box(bm, 0.05, 0.012, 0.62, c=(0.02, 0, TR_Z + 0.4), mat=0, m=m)
    # the hanger: two channel brackets to two bands
    for z in (TR_Z + 0.16, TR_Z + 0.66):
        band(bm, z, h=0.06, mat=1)
        box(bm, 0.28, 0.16, 0.05, c=(-(r_at(z) + 0.1), cy, z), mat=1)
    # HV bushings on the lid, LV bushings on the side to the street
    tops = []
    for i, x in enumerate((-0.09, 0.09)):
        bt = Matrix.Translation((cx + x, cy, 0))
        for k in range(3):
            z = TR_Z + 0.86 + k * 0.04
            cyl(bm, 0.035, 0.024, z, z + 0.04, seg=16, mat=2, m=bt)
        tops.append((cx + x, cy, TR_Z + 0.99))
    for k, a in enumerate((D(-100), D(-80))):
        p = Vector((cx + math.cos(a) * rr, cy + math.sin(a) * rr, TR_Z + 0.62))
        m = Matrix.Translation(p) @ Matrix.Rotation(D(90), 4, "X") @ Matrix.Rotation(0, 4, "Z")
        cyl(bm, 0.025, 0.02, 0, 0.08, seg=14, mat=2, m=Matrix.Translation(p) @ Matrix.Rotation(-D(90), 4, "X"))
    ob = obj("transformer", bm, ["paint", "steel", "porcelain"], smooth=False)
    # the leads from the cutouts to the bushings: short, stiff, part of the model
    lb = bmesh.new()
    for f, t2 in zip(feet[:2], tops):
        mid = Vector(((f[0] + t2[0]) / 2, (f[1] + t2[1]) / 2, max(f[2], t2[2]) + 0.12))
        rod(lb, f, mid, 0.006, seg=6)
        rod(lb, mid, t2, 0.006, seg=6)
    rod(lb, feet[2], (feet[2][0], feet[2][1], TR_Z + 1.25), 0.006, seg=6)   # the third phase passes by
    obj("leads", lb, ["cable"])
    return ob


def build_lv():
    """the LV rack: a flat bar on two bands, three spools standing off to the street"""
    bm = bmesh.new()
    ends = []
    zt, zb = LV_Z[0] + 0.12, LV_Z[-1] - 0.12
    r = r_at((zt + zb) / 2)
    y0 = -(r + 0.07)
    for z in (zt, zb):
        band(bm, z, h=0.05, mat=1)
        box(bm, 0.05, 0.07, 0.04, c=(0, -(r_at(z) + 0.035), z), mat=1)
    box(bm, 0.05, 0.012, zt - zb + 0.06, c=(0, y0, (zt + zb) / 2), mat=1)
    for z in LV_Z:
        # a spool insulator on its bolt
        rod(bm, (0, y0, z), (0, y0 - 0.1, z), 0.008, seg=8, mat=1)
        m = Matrix.Translation((0, y0 - 0.055, z)) @ Matrix.Rotation(D(90), 4, "X")
        cyl(bm, 0.038, 0.038, -0.035, -0.025, seg=20, mat=0, m=m)
        cyl(bm, 0.028, 0.028, -0.025, 0.025, seg=20, mat=0, m=m)
        cyl(bm, 0.038, 0.038, 0.025, 0.035, seg=20, mat=0, m=m)
        ends.append([0.0, y0 - 0.055, z + 0.03])
    return obj("lv", bm, ["porcelain_brown", "steel"]), ends


def build_telecom():
    """the telecom bracket on the far side: the messenger, the cable lashed under it, a closure"""
    bm = bmesh.new()
    r = r_at(TEL_Z)
    band(bm, TEL_Z, h=0.06, mat=1)
    y = r + 0.24
    box(bm, 0.05, 0.25, 0.05, c=(0, r + 0.12, TEL_Z), mat=1)
    rod(bm, (-0.05, y, TEL_Z), (0.05, y, TEL_Z), 0.012, mat=1)
    # the closure on the cable, a little along the street
    m = Matrix.Translation((0.95, y, TEL_Z - 0.09)) @ Matrix.Rotation(D(90), 4, "Y")
    cyl(bm, 0.075, 0.075, -0.32, 0.32, seg=24, mat=0, m=m)
    cyl(bm, 0.05, 0.075, -0.4, -0.32, seg=24, mat=0, m=m)
    cyl(bm, 0.075, 0.05, 0.32, 0.4, seg=24, mat=0, m=m)
    ob = obj("telecom", bm, ["closure", "steel"], smooth=True)
    return ob, [0.0, y, TEL_Z], [0.0, y, TEL_Z - 0.06]


def build_lamp():
    """an LED street light on a curved arm, reaching over the street to the camera's side"""
    bm = bmesh.new()
    r = r_at(LAMP_Z)
    band(bm, LAMP_Z, h=0.07, mat=0)
    band(bm, LAMP_Z - 0.35, h=0.07, mat=0)
    ang = D(-115)
    d = Vector((math.cos(ang), math.sin(ang), 0))
    pts = []
    for i in range(9):
        t = i / 8
        pts.append(d * (r + 0.02 + 0.95 * t) + Vector((0, 0, LAMP_Z + 0.32 * math.sin(t * math.pi * 0.6))))
    for a, b in zip(pts, pts[1:]):
        rod(bm, a, b, 0.024, seg=12, mat=0)
    rod(bm, d * (r + 0.01) + Vector((0, 0, LAMP_Z - 0.35)), pts[3], 0.014, seg=8, mat=0)
    head = pts[-1] + d * 0.16 + Vector((0, 0, -0.03))
    m = Matrix.Translation(head) @ d.to_track_quat("X", "Z").to_matrix().to_4x4()
    box(bm, 0.42, 0.16, 0.06, mat=0, m=m)
    box(bm, 0.34, 0.12, 0.012, c=(0, 0, -0.033), mat=1, m=m)   # the lens, lit at night
    ob = obj("lamp", bm, ["lamp_body", "lamp"])
    return ob, list(head + Vector((0, 0, -0.06)))


def text_mesh(name, body, size, mat, font_path=None, align="CENTER"):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.size = size
    cu.align_x = align
    cu.align_y = "CENTER"
    if font_path and os.path.exists(font_path):
        cu.font = bpy.data.fonts.load(font_path, check_existing=True)
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(MATS[mat])
    return ob


JP_FONT = next((p for p in (r"C:\Windows\Fonts\YuGothB.ttc", r"C:\Windows\Fonts\meiryob.ttc",
                            r"C:\Windows\Fonts\msgothic.ttc",
                            "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc")
                if os.path.exists(p)), None)


def plate_on_pole(name, z, w, h, mat, ang=D(-90)):
    """a curved sheet wrapped on the pole at z, centred on the angle ang (−90°: the camera's side)"""
    bm = bmesh.new()
    r = r_at(z) + 0.004
    seg = 10
    span = w / r
    verts = []
    for i in range(seg + 1):
        a = ang - span / 2 + span * i / seg
        for zz in (z - h / 2, z + h / 2):
            verts.append(bm.verts.new((math.cos(a) * r, math.sin(a) * r, zz)))
    for i in range(seg):
        bm.faces.new((verts[2 * i], verts[2 * i + 2], verts[2 * i + 3], verts[2 * i + 1]))
    return obj(name, bm, [mat], smooth=True)


def facing_text(name, body, size, z, mat, ang=D(-90), lift=0.008, dz=0.0):
    """text standing on the pole's face at angle ang"""
    ob = text_mesh(name, body, size, mat, JP_FONT)
    r = r_at(z) + lift
    ob.location = (math.cos(ang) * r, math.sin(ang) * r, z + dz)
    ob.rotation_euler = (D(90), 0, ang + D(90))
    return ob


def build_signs():
    # the address plate: blue, white characters, 星見町 1 (a made-up ward: "star-viewing town")
    plate_on_pole("sign_addr", 2.55, 0.2, 0.46, "sign_blue")
    facing_text("sign_addr_text", "星\n見\n町", 0.085, 2.6, "sign_white", dz=0.0)
    facing_text("sign_addr_no", "1", 0.07, 2.37, "sign_white")
    # the pole number plate higher up: white with black
    plate_on_pole("sign_no", 3.6, 0.14, 0.2, "sign_white")
    facing_text("sign_no_text", "星見\n12", 0.045, 3.6, "sign_ink")
    # a wrapped band near eye height (the red and white of a clinic's sign, no name)
    plate_on_pole("band_red", 1.75, 0.26, 0.5, "band_red")
    facing_text("band_text", "内\n科", 0.12, 1.75, "sign_white")
    # every text curve to a mesh, so the glTF carries them
    for ob in [o for o in bpy.context.scene.objects if o.type == "FONT"]:
        bpy.context.view_layer.objects.active = ob
        for o in bpy.context.selected_objects:
            o.select_set(False)
        ob.select_set(True)
        bpy.ops.object.convert(target="MESH")


def build_guy():
    """the guy wire to the street's +X side, its insulator, and the yellow guard at the foot"""
    bm = bmesh.new()
    top = Vector((0.0, 0.05, GUY_TOP))
    foot = Vector((4.1, 0.35, 0.0))
    band(bm, GUY_TOP, h=0.06, mat=1)
    d = (foot - top).normalized()
    ins = top + (foot - top) * 0.32
    rod(bm, top + d * 0.12, ins - d * 0.06, 0.007, seg=6, mat=1)
    rod(bm, ins + d * 0.06, foot, 0.007, seg=6, mat=1)
    # the guy insulator: a brown porcelain ball
    res = bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=0.05)
    bmesh.ops.translate(bm, verts=res["verts"], vec=ins)
    for f in {f for v in res["verts"] for f in v.link_faces}:
        f.material_index = 2
    # the guard: a yellow half-round sleeve on the lowest 2 m, with black stripes
    L = 2.0 / abs(d.z)
    q = d.to_track_quat("Z", "Y")
    seg = 8
    for k in range(seg):
        a0 = foot - d * L * (k + 1) / seg
        m = Matrix.Translation(a0) @ q.to_matrix().to_4x4()
        cyl(bm, 0.045, 0.045, 0, L / seg, seg=18, mat=3 if k % 2 else 4, m=m)
    # the anchor rod's eye in the ground
    cyl(bm, 0.06, 0.06, -0.02, 0.03, seg=12, mat=1, m=Matrix.Translation(foot))
    return obj("guy", bm, ["steel", "steel_dark", "porcelain_brown", "guard_stripe", "guard"])


def build_ground():
    """a patch of asphalt with the kerb and a strip of concrete round the pole's foot"""
    bm = bmesh.new()
    box(bm, 60, 40, 0.1, c=(0, 2, -0.05), mat=0)
    cyl(bm, 0.38, 0.38, -0.01, 0.012, seg=32, mat=1)
    box(bm, 60, 0.18, 0.15, c=(0, -0.75, 0.075), mat=1)   # the kerb along the street
    return obj("ground", bm, ["asphalt", "kerb"])


# ---- the lines -----------------------------------------------------------------------------------------
def lines(hv, lv, tel_msg, tel_cable):
    """every line strung from the pole. far ends lie well out of the frame; the page hangs each as a
    catenary with the given sag at its middle and swings it in the wind"""
    out = []
    X = 42.0
    for i, p in enumerate(hv):
        for s in (-1, 1):
            out.append({"kind": "hv", "a": p, "b": [s * X, p[1] - 0.4 * s, p[2] - 0.3], "sag": 0.75, "r": 0.0065})
    for p in lv:
        for s in (-1, 1):
            out.append({"kind": "lv", "a": p, "b": [s * X, p[1] - 0.3 * s, p[2] - 0.2], "sag": 0.9, "r": 0.008})
    for s in (-1, 1):
        out.append({"kind": "msg", "a": tel_msg, "b": [s * X, tel_msg[1] + 0.2, tel_msg[2] - 0.1], "sag": 0.55, "r": 0.004})
        out.append({"kind": "tel", "a": tel_cable, "b": [s * X, tel_cable[1] + 0.2, tel_cable[2] - 0.16], "sag": 0.6, "r": 0.016})
    # service drops to the house across the street, behind the camera's left
    out.append({"kind": "drop", "a": lv[1], "b": [-11.0, -15.5, 5.4], "sag": 0.45, "r": 0.007})
    out.append({"kind": "drop", "a": lv[2], "b": [-11.2, -15.5, 5.25], "sag": 0.45, "r": 0.007})
    out.append({"kind": "drop", "a": tel_cable, "b": [-10.8, -15.5, 4.6], "sag": 0.35, "r": 0.004})
    return [{**l, "a": [round(v, 4) for v in l["a"]], "b": [round(v, 4) for v in l["b"]]} for l in out]


def catenary(a, b, sag, n=48):
    a, b = Vector(a), Vector(b)
    return [a.lerp(b, i / n) - Vector((0, 0, sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]


def strung(spec):
    """the lines as curves, for the still only"""
    for i, l in enumerate(spec):
        cu = bpy.data.curves.new(f"line{i}", "CURVE")
        cu.dimensions = "3D"
        cu.bevel_depth = l["r"]
        cu.bevel_resolution = 2
        sp = cu.splines.new("POLY")
        pts = catenary(l["a"], l["b"], l["sag"])
        sp.points.add(len(pts) - 1)
        for p, v in zip(sp.points, pts):
            p.co = (v.x, v.y, v.z, 1)
        ob = bpy.data.objects.new(f"line{i}", cu)
        ob.data.materials.append(MATS["cable"])
        bpy.context.scene.collection.objects.link(ob)


# ---- build, export, render -----------------------------------------------------------------------------
def build():
    make_materials()
    material("asphalt", "#2a2a2c", rough=0.95)
    material("kerb", "#77746f", rough=0.9)
    build_pole()
    build_steps()
    _, hv = build_hv()
    _, feet = build_cutouts()
    build_transformer(feet)
    _, lv = build_lv()
    _, msg, cab = build_telecom()
    _, lamp = build_lamp()
    build_signs()
    build_guy()
    ground = build_ground()
    return lines(hv, lv, msg, cab), lamp, ground


def export(out, spec, lamp):
    os.makedirs(out, exist_ok=True)
    for o in bpy.context.scene.objects:
        o.select_set(o.type == "MESH" and o.name != "ground")
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, "mast.gltf"), export_format="GLTF_SEPARATE",
                              use_selection=True, export_apply=True, export_yup=True,
                              export_lights=False, export_cameras=False, export_extras=False)
    data = {
        "about": "lines strung from the pole and the camera (Z up, metres); written by tools/mast/scene.py",
        "camera": CAMERA, "lamp": [round(v, 4) for v in lamp], "lines": spec,
    }
    with open(os.path.join(out, "mast.lines.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=1)
        f.write("\n")


def finish():
    """surface for the still only: concrete gets its grain, asphalt its wear"""
    for name, scale, k in (("concrete", 40.0, 0.12), ("asphalt", 25.0, 0.25), ("concrete_band", 40.0, 0.12)):
        m = MATS[name]
        nt = m.node_tree
        p = nt.nodes["Principled BSDF"]
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = scale
        noise.inputs["Detail"].default_value = 8
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = k
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])


def stage(samples, res):
    """dusk: a violet sky, the sun gone, the lamp lit"""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    w = bpy.data.worlds.new("dusk")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    sky = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(sky.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    ramp.color_ramp.elements[0].position = 0.5
    ramp.color_ramp.elements[0].color = lin("#5a4378")
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = lin("#100e2a")
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.6
    # the lamp
    MATS["lamp"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 18.0
    cam_d = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cam_d)
    sc.collection.objects.link(cam)
    cam.location = CAMERA["pos"]
    d = Vector(CAMERA["target"]) - Vector(CAMERA["pos"])
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam_d.sensor_fit = "VERTICAL"
    cam_d.angle_y = D(CAMERA["fov"])
    sc.camera = cam


def add_lamp_light(at):
    li = bpy.data.lights.new("lamp_light", "SPOT")
    li.energy = 260
    li.color = lin("#ffd9a0")[:3]
    li.spot_size = D(96)
    li.spot_blend = 0.6
    li.shadow_soft_size = 0.15
    ob = bpy.data.objects.new("lamp_light", li)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = at
    # aimed out over the street, away from the pole, as street.js aims it
    d = Vector((at[0] * 2.2, at[1] * 2.2, -at[2])).normalized()
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(REPO, "concept", "street"))
    ap.add_argument("--samples", type=int, default=128)
    ap.add_argument("--draft", action="store_true")
    ap.add_argument("--save", action="store_true")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--cam", help="x,y,z,tx,ty,tz,fov: look from elsewhere (a check, not the page's frame)")
    ap.add_argument("--name", default="still")
    args = ap.parse_args(argv)
    fresh()
    spec, lamp, ground = build()
    export(args.out, spec, lamp)
    if args.no_render:
        return
    strung(spec)
    finish()
    res = (960, 540) if args.draft else (2400, 1350)
    if args.cam:
        v = [float(x) for x in args.cam.split(",")]
        CAMERA.update(pos=v[:3], target=v[3:6], fov=v[6])
    stage(16 if args.draft else args.samples, res)
    add_lamp_light(lamp)
    os.makedirs(os.path.join(HERE, "renders"), exist_ok=True)
    bpy.context.scene.render.filepath = os.path.join(HERE, "renders", args.name + ".png")
    bpy.ops.render.render(write_still=True)
    if args.save:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "mast.blend"))


if __name__ == "__main__":
    main()
