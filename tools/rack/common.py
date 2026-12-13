"""What every model in the rack is built from: the scene, one palette, mesh builders,
the studio light and the cameras.

Models are written in millimetres and land in Blender in metres. Axes: X to the right
seen from the front, Y from the front of the rack to the back (fronts face -Y), Z up.
A unit's origin is the bottom of its lowest U, centred, on the plane where its ears
meet the rack posts, so a model drops into a rack at z = (u - 1) * U. What stands on
top of the cabinet instead has its origin under the middle of its footprint.

A model script describes its geometry and calls run(), which builds, renders, saves
and exports from the command line (see run() for the flags every script takes).

Makers' marks are their own drawings, in logos/ (SVG from Wikimedia Commons, public
domain as drawings; the marks stay their owners' trademarks): logo() lays one on a face
as print, and label() puts one at the head of a service label.
"""
import argparse
import json
import math
import os
import sys
import zlib

import bmesh
import bpy
from mathutils import Matrix, Vector

MM = 0.001
U = 44.45            # one rack unit, mm
D = math.radians
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.dirname(HERE))
import connectors as K  # noqa: E402  (tools/connectors.py: every port, to its standard)

scene = None
COLL = None
_MATS = {}


# ------------------------------------------------------------------ scene
def setup_scene(name, samples=256):
    """The open scene, emptied and renamed, rendering with Cycles on the GPU."""
    global scene
    scene = bpy.context.scene
    scene.name = name
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    for coll in list(bpy.data.collections):
        bpy.data.collections.remove(coll)
    _MATS.clear()
    for kind in ("meshes", "materials", "lights", "cameras", "worlds", "curves"):
        coll = getattr(bpy.data, kind)
        for block in list(coll):
            if block.users == 0:
                coll.remove(block)
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.length_unit = "MILLIMETERS"
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.preview_samples = 32
    scene.cycles.use_denoising = True
    # the denoiser told what is colour and what is shape, so it keeps the fine grain of
    # a finish; glossy paths a little softened and the indirect light clamped, against
    # fireflies off the chrome and the zinc
    for key, value in (("denoiser", "OPENIMAGEDENOISE"), ("denoising_input_passes", "RGB_ALBEDO_NORMAL"),
                       ("denoising_prefilter", "ACCURATE"), ("blur_glossy", 0.3), ("sample_clamp_indirect", 10.0)):
        if hasattr(scene.cycles, key):
            setattr(scene.cycles, key, value)
    scene.cycles.max_bounces = 8
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            if any(d.type == backend for d in prefs.devices):
                for d in prefs.devices:
                    d.use = d.type == backend
                scene.cycles.device = "GPU"
                break
        except TypeError:
            continue
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "8"
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    return scene


def collection(name):
    """Where the parts of one model go; a rack scene later links several of them."""
    global COLL
    COLL = bpy.data.collections.new(name)
    scene.collection.children.link(COLL)
    return COLL


# ------------------------------------------------------------------ palette
def lin(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c) + (1.0,)


# Plain Principled values only, so they survive glTF. The lamps are their own materials,
# named for what they show, so a page can switch them with the machine's state.
PALETTE = {
    "paint_black": dict(color="#131417", rough=0.68),
    "plastic_black": dict(color="#0e0f11", rough=0.5),
    "plastic_gloss": dict(color="#0b0c0d", rough=0.28),
    "plastic_dark": dict(color="#1b1d20", rough=0.5),
    "plastic_grey": dict(color="#50545a", rough=0.5),
    "zinc": dict(color="#b6b9bd", metal=1.0, rough=0.42),
    "zinc_dark": dict(color="#8f9398", metal=1.0, rough=0.44),
    "silver": dict(color="#a3a7ad", metal=0.7, rough=0.3),
    "bronze": dict(color="#8a6c4e", metal=0.7, rough=0.38),
    "hole": dict(color="#030303", rough=0.95, spec=0.1),
    "print_white": dict(color="#d6d7d8", rough=0.55),
    "print_dark": dict(color="#18191a", rough=0.6),
    "port_blue": dict(color="#1b57b8", rough=0.45),
    "port_cyan": dict(color="#2fa3d3", rough=0.45),
    "print_red": dict(color="#d3241c", rough=0.5),
    "print_yellow": dict(color="#e6c13a", rough=0.5),
    "orange": dict(color="#ef641b", rough=0.45),
    "blue_touch": dict(color="#2a6ccd", rough=0.45),
    "green_touch": dict(color="#57c22a", rough=0.45),
    "psu": dict(color="#9da1a6", metal=1.0, rough=0.42),
    "fan": dict(color="#0b0b0c", rough=0.6),
    "contact": dict(color="#c9a24a", metal=1.0, rough=0.3),
    "lightpipe": dict(color="#c9d6c9", rough=0.15),
    "alu": dict(color="#b4b7bb", metal=1.0, rough=0.4),
    "panel_dark": dict(color="#2a2b2e", rough=0.5),
    "paint_charcoal": dict(color="#25262a", rough=0.7, spec=0.35),
    "lack_white": dict(color="#efefec", rough=0.32),
    "felt": dict(color="#d9d6cf", rough=0.9),
    "glass_black": dict(color="#050608", rough=0.06),
    "magnesium": dict(color="#b9bcc0", metal=0.85, rough=0.38),
    "chrome": dict(color="#d8dadd", metal=1.0, rough=0.12),
    "label_white": dict(color="#e4e4df", rough=0.55),
    "label_silver": dict(color="#c4c7ca", metal=0.6, rough=0.32),
    "print_grey": dict(color="#5d6064", rough=0.6),
    "rubber": dict(color="#121212", rough=0.85, spec=0.3),
    "floor": dict(color="#0b0c0e", rough=0.34),
    # what the rack wears (decor.py): vinyl stickers, acrylic, toys, patch cables. trans
    # is for the renders: the web export takes it off again, so acrylic stays opaque there
    "acrylic": dict(color="#eef3f7", rough=0.04, trans=1.0),
    "plug_clear": dict(color="#dfe5e9", rough=0.12, trans=0.8),
    "vinyl_white": dict(color="#f1f1ec", rough=0.38),
    "vinyl_pale": dict(color="#dfe3ea", rough=0.38),
    "vinyl_black": dict(color="#141414", rough=0.4),
    "vinyl_amber": dict(color="#f0a21c", rough=0.38),
    "vinyl_orange": dict(color="#e47a28", rough=0.38),
    "vinyl_red": dict(color="#d42620", rough=0.38),
    "vinyl_sky": dict(color="#7fbbea", rough=0.38),
    "vinyl_blue": dict(color="#3157c6", rough=0.38),
    "vinyl_navy": dict(color="#1c2860", rough=0.38),
    "vinyl_purple": dict(color="#6a4aa6", rough=0.38),
    "vinyl_lilac": dict(color="#b9a9e6", rough=0.38),
    "vinyl_pink": dict(color="#ef9fbe", rough=0.38),
    "vinyl_green": dict(color="#55b947", rough=0.38),
    "vinyl_skin": dict(color="#f1d3bd", rough=0.4),
    "vinyl_grey": dict(color="#8a8f96", rough=0.4),
    "badge_blue": dict(color="#1d4fb0", metal=0.4, rough=0.25),
    "badge_navy": dict(color="#101c4a", metal=0.4, rough=0.25),
    "copper": dict(color="#9a6240", metal=0.9, rough=0.38),
    "enamel_red": dict(color="#c0140e", rough=0.3),
    "toy_yellow": dict(color="#f3bd18", rough=0.42),
    "toy_red": dict(color="#d8221b", rough=0.4),
    "pi_red": dict(color="#c8102e", rough=0.36),
    "pi_white": dict(color="#f2f1ed", rough=0.36),
    "pcb": dict(color="#1d5a34", rough=0.42),
    # a MacBook Pro's: anodised space grey, its glass trackpad, the keys, their print
    "alu_spacegray": dict(color="#7b7c80", metal=1.0, rough=0.46),
    "glass_spacegray": dict(color="#47484c", rough=0.3),
    "glass_silver": dict(color="#c2c4c7", rough=0.3),
    "alu_gold": dict(color="#cdb79b", metal=1.0, rough=0.42),
    "glass_gold": dict(color="#cbbba6", rough=0.3),
    "alu_rosegold": dict(color="#d8b2a6", metal=1.0, rough=0.42),
    "alu_gunmetal": dict(color="#56585d", metal=1.0, rough=0.4),
    "alu_platinum": dict(color="#a4a7ab", metal=1.0, rough=0.5),
    "magnesium_black": dict(color="#2a2b2e", metal=0.75, rough=0.45),
    "fabric_black": dict(color="#1b1c1f", rough=0.88),
    "fabric_platinum": dict(color="#b8b7b2", rough=0.88),
    "key_platinum": dict(color="#c9c9c5", rough=0.55),
    "glass_rosegold": dict(color="#d5bab1", rough=0.3),
    "key_black": dict(color="#141517", rough=0.56),
    "print_silver": dict(color="#a6a9ad", rough=0.5),
    "toy_green": dict(color="#33b43a", rough=0.4),
    "toy_cream": dict(color="#f3e3c3", rough=0.45),
    "cable_teal": dict(color="#17948e", rough=0.45),
    "cable_white": dict(color="#e1e4e6", rough=0.45),
    "cable_sky": dict(color="#56b3e4", rough=0.45),
    "cable_blue": dict(color="#2947c4", rough=0.45),
    "cable_yellow": dict(color="#e9c42a", rough=0.45),
    "cable_grey": dict(color="#a3a8ad", rough=0.45),
    "cable_black": dict(color="#151515", rough=0.5),
    # lamps: lit by default; set_lamps() turns them off
    "lcd": dict(color="#0a2580", rough=0.2, emit="#1f4fe0", strength=1.1),
    "lcd_text": dict(color="#dbe5ff", rough=0.3, emit="#dbe5ff", strength=3.0),
    "led_power": dict(color="#1c7a2a", rough=0.3, emit="#36ff55", strength=5.0),
    "led_drive": dict(color="#1c7a2a", rough=0.3, emit="#36ff55", strength=4.0),
    "led_drive_status": dict(color="#1c7a2a", rough=0.3, emit="#36ff55", strength=4.0),
    "led_link": dict(color="#1c7a2a", rough=0.3, emit="#36ff55", strength=4.0),
    "led_activity": dict(color="#8a5a10", rough=0.3, emit="#ffae2a", strength=4.0),
    "led_psu": dict(color="#1c7a2a", rough=0.3, emit="#36ff55", strength=3.0),
    "led_status_rear": dict(color="#1d3c9a", rough=0.3, emit="#3a7cff", strength=3.0),
    "led_id": dict(color="#2446c4", rough=0.3, emit="#3a7cff", strength=0.0),   # only while identifying
    "led_button": dict(color="#1d3c9a", rough=0.3, emit="#3a7cff", strength=3.0),
    "led_sleep": dict(color="#bfbfbf", rough=0.3, emit="#ffffff", strength=2.5),
    "led_system": dict(color="#bfbfbf", rough=0.3, emit="#ffffff", strength=3.0),
    "led_red": dict(color="#5a1616", rough=0.3, emit="#ff2a1a", strength=3.0),        # a board's power light
    "led_info": dict(color="#5a1616", rough=0.3, emit="#ff2a1a", strength=0.0),       # only on a fault
    "led_fault": dict(color="#3a2a12", rough=0.3, emit="#ffae2a", strength=0.0),      # amber, only on a fault
    "screen": dict(color="#0b1220", rough=0.08, emit="#2a4a7e", strength=0.8),        # a display, switched on
    "touchbar": dict(color="#16171a", rough=0.3, emit="#4a4e55", strength=1.2),        # the Touch Bar's keys, lit
    "apple_glow": dict(color="#e9ebee", rough=0.35, emit="#ffffff", strength=2.2),      # a lid's apple, lit from inside
    "halo": dict(color="#8a9bab", rough=0.3, emit="#d2e4ff", strength=1.4),            # keys drawn in light on glass
}
LAMPS = [k for k, v in PALETTE.items() if "emit" in v]

# ------------------------------------------------------------------ surfaces (renders only)
# What each colour is on, for Cycles: the stuff it is (powder-coated steel, moulded
# plastic, zinc-plated sheet, blasted aluminium, foil laminate, glass) and how it has
# been handled. It goes on through nodes over the plain values above; plain() unhooks
# them again before an export, so glTF and the page keep the palette as it is.
#   grain, fine  (feature mm, bump strength): the finish's own texture, orange peel,
#                the spark-eroded texture of a mould, the fibres of a label
#   mill         (length mm, width mm, roughness swing): rolling marks along x
#   swing, tone  (amount, patch mm): how far roughness, and the colour's value, wander;
#                kept small, since a grazing light shows a roughness change as clouds
#   edge         mm the edges are rounded by (the Bevel node: catches the light as a
#                real deburred or moulded edge does)
#   smudge       handling: hazier on a gloss, glossier on a matte finish
#   scratch      hairlines, raising roughness
#   dust         settled in patches on faces that look up
#   dirt         darkening in tight corners and seams (local AO)
#   coat         (weight, roughness): a clear layer over the base, a gloss or a lens
#   sheen        felt and cloth
FINISHES = {
    "plain": {},
    "powder": dict(grain=(0.7, 0.28), fine=(0.12, 0.1), swing=(0.02, 120), tone=(0.03, 60), edge=0.4,
                   smudge=0.06, dust=1.0, dirt=0.35),
    "plastic": dict(grain=(0.16, 0.2), fine=(0.05, 0.08), swing=(0.025, 60), tone=(0.03, 50), edge=0.35,
                    smudge=0.07, dust=0.9, dirt=0.3),
    "plastic_smooth": dict(grain=(1.2, 0.03), swing=(0.02, 40), tone=(0.02, 30), edge=0.3, smudge=0.06,
                           dust=0.6, dirt=0.2),
    "gloss": dict(swing=(0.02, 60), tone=(0.01, 60), edge=0.3, coat=(1.0, 0.03), smudge=0.1, scratch=0.12,
                  dust=0.7, dirt=0.2),
    "glass": dict(edge=0.2, smudge=0.08, scratch=0.06),
    "clear": dict(edge=0.2, smudge=0.06, scratch=0.08),
    "lens": dict(edge=0.15, coat=(1.0, 0.04)),
    "zinc": dict(grain=(0.4, 0.05), mill=(30.0, 0.25, 0.03), swing=(0.015, 90), tone=(0.01, 90), edge=0.25,
                 smudge=0.05, dust=0.5, dirt=0.45),
    "blasted": dict(grain=(0.06, 0.06), swing=(0.02, 80), tone=(0.012, 80), edge=0.6, smudge=0.05, dust=0.4,
                    dirt=0.25),
    "chrome": dict(swing=(0.015, 40), edge=0.3, smudge=0.08, scratch=0.1, dirt=0.2),
    "metal": dict(grain=(0.25, 0.04), swing=(0.03, 40), tone=(0.03, 40), edge=0.25, smudge=0.05, dirt=0.3),
    "laminate": dict(grain=(3.0, 0.06), fine=(0.12, 0.04), swing=(0.025, 120), tone=(0.006, 120), edge=1.5,
                     smudge=0.06, dust=0.6, dirt=0.25),
    "rubber": dict(grain=(0.15, 0.35), swing=(0.04, 20), tone=(0.04, 20), edge=0.5, dust=1.2, dirt=0.3),
    "ink": dict(grain=(0.06, 0.04), swing=(0.04, 10), tone=(0.03, 15)),
    "paper": dict(grain=(0.04, 0.1), swing=(0.04, 15), tone=(0.015, 20), edge=0.15, smudge=0.05, dust=0.5),
    "foil": dict(grain=(0.05, 0.04), swing=(0.03, 15), edge=0.15, smudge=0.05),
    "vinyl": dict(grain=(0.08, 0.04), swing=(0.03, 15), tone=(0.02, 20), edge=0.15, smudge=0.05),
    "felt": dict(grain=(0.1, 0.6), tone=(0.05, 10), sheen=0.8),
    "floor": dict(grain=(1.5, 0.04), fine=(0.2, 0.03), swing=(0.08, 300), tone=(0.06, 500), smudge=0.05,
                  scratch=0.04),
}
SURFACE = {
    "paint_black": "powder", "paint_charcoal": "powder",
    "plastic_black": "plastic", "plastic_dark": "plastic", "plastic_grey": "plastic", "panel_dark": "plastic",
    "fan": "plastic", "plastic_gloss": "gloss", "glass_black": "glass", "lightpipe": "clear",
    "zinc": "zinc", "zinc_dark": "zinc", "psu": "zinc", "silver": "metal", "bronze": "metal", "contact": "chrome",
    "alu": "blasted", "magnesium": "blasted", "chrome": "chrome", "lack_white": "laminate", "felt": "felt",
    "rubber": "rubber", "floor": "floor", "label_white": "paper", "label_silver": "foil",
    "port_blue": "plastic_smooth", "port_cyan": "plastic_smooth", "orange": "plastic_smooth",
    "blue_touch": "plastic_smooth", "green_touch": "plastic_smooth",
    "acrylic": "clear", "plug_clear": "clear", "copper": "metal", "enamel_red": "gloss", "lcd": "glass",
    "screen": "glass", "pi_red": "plastic_smooth", "pi_white": "plastic_smooth", "pcb": "plastic_smooth",
    "alu_spacegray": "blasted", "glass_spacegray": "glass", "glass_silver": "glass", "alu_gold": "blasted",
    "glass_gold": "glass", "alu_rosegold": "blasted", "glass_rosegold": "glass",
    "alu_gunmetal": "metal", "alu_platinum": "metal", "magnesium_black": "blasted",
    "fabric_black": "powder", "fabric_platinum": "powder", "key_platinum": "plastic", "key_black": "plastic",
    "touchbar": "glass",
}
for _k in PALETTE:
    for _prefix, _kind in (("print_", "ink"), ("vinyl_", "vinyl"), ("badge_", "gloss"), ("toy_", "plastic_smooth"),
                           ("cable_", "plastic_smooth"), ("led_", "lens")):
        if _k.startswith(_prefix):
            SURFACE.setdefault(_k, _kind)
DUST = "#8f8b84"


class _Tree:
    """Node helpers for one material's tree; every texture runs on Object coordinates, so
    it stays put on a part however the part is moved."""

    def __init__(self, m, seed):
        self.nt = m.node_tree
        self.seed = seed
        self.co = self.node("ShaderNodeTexCoord").outputs["Object"]

    def node(self, kind):
        return self.nt.nodes.new(kind)

    def feed(self, socket, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.nt.links.new(v, socket)
        else:
            socket.default_value = v

    def noise(self, size, detail=2.0, rough=0.55, stretch=None, k=0):
        """Noise with features about size mm; stretch scales the coordinates first."""
        n = self.node("ShaderNodeTexNoise")
        n.noise_dimensions = "4D"
        n.inputs["W"].default_value = self.seed + 7.3 * k
        n.inputs["Scale"].default_value = 1.0 / (size * MM)
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        vec = self.co
        if stretch:
            mp = self.node("ShaderNodeMapping")
            mp.inputs["Scale"].default_value = stretch
            self.feed(mp.inputs["Vector"], vec)
            vec = mp.outputs["Vector"]
        self.feed(n.inputs["Vector"], vec)
        return n.outputs["Fac"]

    def remap(self, v, a, b, lo, hi):
        n = self.node("ShaderNodeMapRange")
        n.clamp = True
        for sock, val in zip(n.inputs[:5], (v, a, b, lo, hi)):
            self.feed(sock, val)
        return n.outputs[0]

    def math(self, op, a, b=0.0, clamp=False):
        n = self.node("ShaderNodeMath")
        n.operation, n.use_clamp = op, clamp
        self.feed(n.inputs[0], a)
        self.feed(n.inputs[1], b)
        return n.outputs[0]

    def total(self, base, terms, lo=0.0, hi=1.0):
        out = base
        for t in terms:
            out = self.math("ADD", out, t)
        return self.math("MAXIMUM", self.math("MINIMUM", out, hi), lo) if terms else base

    def mix(self, fac, a, b):
        n = self.node("ShaderNodeMix")
        n.data_type = "RGBA"
        ins = {s.identifier: s for s in n.inputs}
        self.feed(ins["Factor_Float"], fac)
        self.feed(ins["A_Color"], a)
        self.feed(ins["B_Color"], b)
        return next(o for o in n.outputs if o.identifier == "Result_Color")

    def bump(self, height, strength, distance, normal=None):
        n = self.node("ShaderNodeBump")
        n.inputs["Strength"].default_value = strength
        n.inputs["Distance"].default_value = distance
        self.feed(n.inputs["Height"], height)
        if normal is not None:
            self.feed(n.inputs["Normal"], normal)
        return n.outputs["Normal"]


def surface(m, b, p, f):
    """The finish f over a material whose BSDF b holds the plain values p."""
    if not f:
        return
    t = _Tree(m, (zlib.crc32(m.name.encode()) % 997) / 9.97)
    rough, metal = p.get("rough", 0.5), p.get("metal", 0.0)

    # the normal: the edges rounded, then the finish's grain, then the mill's marks
    edge = None
    if f.get("edge"):
        bv = t.node("ShaderNodeBevel")
        bv.samples = 8
        bv.inputs["Radius"].default_value = f["edge"] * MM
        edge = bv.outputs["Normal"]
    normal = edge
    for k, key in enumerate(("grain", "fine")):
        if key in f:
            size, strength = f[key]
            normal = t.bump(t.noise(size, k=k + 1), strength, size * MM * 0.15, normal)
    terms = []
    if "mill" in f:
        length, width, swing = f["mill"]
        marks = t.noise(width, detail=1.0, stretch=(width / length, 1.0, 1.0), k=3)
        normal = t.bump(marks, 0.03, width * MM * 0.1, normal)
        terms.append(t.remap(marks, 0.3, 0.7, -swing, swing))
    if normal is not None:
        t.feed(b.inputs["Normal"], normal)

    # what handling and the room leave on it
    if "swing" in f:
        amount, size = f["swing"]
        terms.append(t.remap(t.noise(size, k=4), 0.3, 0.7, -amount, amount))
    smudge = scratch = dust = dirt = None
    if f.get("smudge"):
        blot = t.remap(t.noise(30.0, detail=3.0, k=5), 0.55, 0.72, 0.0, 1.0)
        smudge = t.math("MULTIPLY", blot, t.remap(t.noise(0.6, detail=1.0, k=6), 0.35, 0.65, 0.4, 1.0))
    if f.get("scratch"):
        v = t.node("ShaderNodeTexVoronoi")
        v.feature = "DISTANCE_TO_EDGE"
        v.inputs["Scale"].default_value = 1.0 / (3.0 * MM)
        mp = t.node("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1.0, 6.0, 1.0)
        t.feed(mp.inputs["Vector"], t.co)
        t.feed(v.inputs["Vector"], mp.outputs["Vector"])
        lines = t.remap(v.outputs["Distance"], 0.0, 0.02, 1.0, 0.0)
        scratch = t.math("MULTIPLY", lines, t.remap(t.noise(40.0, k=7), 0.5, 0.65, 0.0, 1.0))
    if f.get("dust"):
        geo = t.node("ShaderNodeNewGeometry")
        sep = t.node("ShaderNodeSeparateXYZ")
        t.feed(sep.inputs[0], geo.outputs["Normal"])
        up = t.remap(sep.outputs["Z"], 0.6, 0.95, 0.0, 1.0)
        patch = t.math("ADD", t.remap(t.noise(60.0, detail=4.0, k=8), 0.45, 0.75, 0.0, 0.35),
                       t.remap(t.noise(0.25, detail=1.0, k=9), 0.58, 0.72, 0.0, 0.65))
        dust = t.math("MULTIPLY", t.math("MULTIPLY", up, patch), f["dust"])
    if f.get("dirt"):
        ao = t.node("ShaderNodeAmbientOcclusion")
        ao.only_local, ao.samples = True, 8
        ao.inputs["Distance"].default_value = 5.0 * MM
        dirt = t.remap(ao.outputs["AO"], 0.4, 1.0, f["dirt"], 0.0)

    # roughness, or the coat's: a gloss goes hazy where it is handled and scratched, a
    # matte finish goes a little glossy where it is handled
    glossy = "coat" in f or rough < 0.3
    marks = []
    if smudge is not None:
        marks.append(t.math("MULTIPLY", smudge, f["smudge"] * (2.0 if glossy else -0.5)))
    if scratch is not None:
        marks.append(t.math("MULTIPLY", scratch, f["scratch"] * 2.0))
    for v, k in ((dust, 0.06), (dirt, 0.12)):
        if v is not None:
            terms.append(t.math("MULTIPLY", v, k))
    if "coat" in f:
        weight, coat_rough = f["coat"]
        b.inputs["Coat Weight"].default_value = weight
        t.feed(b.inputs["Coat Roughness"], t.total(coat_rough, marks))
        if edge is not None:
            t.feed(b.inputs["Coat Normal"], edge)
        if terms:
            t.feed(b.inputs["Roughness"], t.total(rough, terms))
    elif terms or marks:
        t.feed(b.inputs["Roughness"], t.total(rough, terms + marks, lo=0.02))

    # the colour: its value wandering, dust over it, dirt in the corners
    if "tone" in f or dust is not None or dirt is not None:
        col = lin(p["color"])
        out = col
        if "tone" in f:
            amount, size = f["tone"]
            hsv = t.node("ShaderNodeHueSaturation")
            hsv.inputs["Color"].default_value = col
            t.feed(hsv.inputs["Value"], t.remap(t.noise(size, k=10), 0.3, 0.7, 1.0 - amount, 1.0 + amount))
            out = hsv.outputs["Color"]
        if dust is not None:
            out = t.mix(t.math("MULTIPLY", dust, 0.012), out, lin(DUST))
        if dirt is not None:
            out = t.mix(dirt, out, (0.01, 0.01, 0.01, 1.0))
        t.feed(b.inputs["Base Color"], out)
        if dust is not None and metal > 0:
            t.feed(b.inputs["Metallic"], t.remap(dust, 0.0, 1.0, metal, metal * 0.6))

    if "sheen" in f:
        b.inputs["Sheen Weight"].default_value = f["sheen"]
        b.inputs["Sheen Roughness"].default_value = 0.5


def mat(name):
    if name in _MATS:
        return _MATS[name]
    p = PALETTE[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(p["color"])
    b.inputs["Metallic"].default_value = p.get("metal", 0.0)
    b.inputs["Roughness"].default_value = p.get("rough", 0.5)
    b.inputs["Specular IOR Level"].default_value = p.get("spec", 0.5)
    if "trans" in p:
        b.inputs["Transmission Weight"].default_value = p["trans"]
    if "emit" in p:
        b.inputs["Emission Color"].default_value = lin(p["emit"])
        b.inputs["Emission Strength"].default_value = p["strength"]
    surface(m, b, p, FINISHES[SURFACE.get(name, "plain")])
    m.diffuse_color = lin(p["color"])
    _MATS[name] = m
    return m


def plain():
    """Every material back to its plain values, as glTF and the page take them: whatever
    feeds the Principled BSDF unhooked, the coat and the sheen off."""
    for m in bpy.data.materials:
        if not m.node_tree:
            continue
        for n in m.node_tree.nodes:
            if n.type != "BSDF_PRINCIPLED":
                continue
            for sock in n.inputs:
                for link in list(sock.links):
                    m.node_tree.links.remove(link)
            for key in ("Coat Weight", "Sheen Weight"):
                n.inputs[key].default_value = 0.0


def set_lamps(on=True):
    for name in LAMPS:
        if name in _MATS:
            b = _MATS[name].node_tree.nodes["Principled BSDF"]
            b.inputs["Emission Strength"].default_value = PALETTE[name]["strength"] if on else 0.0


# ------------------------------------------------------------------ mesh builders (mm)
def tint(bm, index):
    for f in bm.faces:
        f.material_index = index
    return bm


def join(*parts):
    """One bmesh from several, each keeping the material indices it was given."""
    out = bmesh.new()
    for bm in parts:
        me = bpy.data.meshes.new("tmp")
        bm.to_mesh(me)
        out.from_mesh(me)
        bpy.data.meshes.remove(me)
        bm.free()
    return out


def box(x0, x1, y0, y1, z0, z1):
    bm = bmesh.new()
    v = [bm.verts.new((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        bm.faces.new([v[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def slab(x0, x1, z0, z1, y0, y1, holes=(), near=0, far=None, wall=None, dissolve=True):
    """A plate standing in XZ, from y0 to y1, with rectangular holes (x0, x1, z0, z1).
    Holes that touch merge, so a T or an L is two of them. near is the material index
    of the face at y0, far of the one at y1, wall of every edge face."""
    far = near if far is None else far
    wall = near if wall is None else wall
    cut = [(max(h[0], x0), min(h[1], x1), max(h[2], z0), min(h[3], z1)) for h in holes]
    xs = sorted({x0, x1} | {c[0] for c in cut} | {c[1] for c in cut})
    zs = sorted({z0, z1} | {c[2] for c in cut} | {c[3] for c in cut})
    nx, nz = len(xs) - 1, len(zs) - 1

    def solid(i, j):
        if i < 0 or j < 0 or i >= nx or j >= nz:
            return False
        cx, cz = (xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
        return not any(c[0] < cx < c[1] and c[2] < cz < c[3] for c in cut)

    bm = bmesh.new()
    vs = {}

    def v(i, j, y):
        k = (i, j, y)
        if k not in vs:
            vs[k] = bm.verts.new((xs[i], y, zs[j]))
        return vs[k]

    def quad(vv, idx):
        f = bm.faces.new(vv)
        f.material_index = idx

    for i in range(nx):
        for j in range(nz):
            if not solid(i, j):
                continue
            quad([v(i, j, y0), v(i + 1, j, y0), v(i + 1, j + 1, y0), v(i, j + 1, y0)], near)
            quad([v(i, j + 1, y1), v(i + 1, j + 1, y1), v(i + 1, j, y1), v(i, j, y1)], far)
            if not solid(i - 1, j):
                quad([v(i, j, y0), v(i, j + 1, y0), v(i, j + 1, y1), v(i, j, y1)], wall)
            if not solid(i + 1, j):
                quad([v(i + 1, j, y0), v(i + 1, j, y1), v(i + 1, j + 1, y1), v(i + 1, j + 1, y0)], wall)
            if not solid(i, j - 1):
                quad([v(i, j, y0), v(i, j, y1), v(i + 1, j, y1), v(i + 1, j, y0)], wall)
            if not solid(i, j + 1):
                quad([v(i, j + 1, y0), v(i + 1, j + 1, y0), v(i + 1, j + 1, y1), v(i, j + 1, y1)], wall)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if dissolve:
        bmesh.ops.dissolve_limit(bm, angle_limit=D(0.5), verts=bm.verts, edges=bm.edges,
                                 delimit={"MATERIAL"})
    return bm


def grid(x0, x1, z0, z1, w, h, px, pz):
    """Square vent holes, w x h on a px x pz pitch, centred in the field."""
    nx = max(1, int((x1 - x0 - w) // px) + 1)
    nz = max(1, int((z1 - z0 - h) // pz) + 1)
    ox = (x0 + x1) / 2 - (nx - 1) * px / 2
    oz = (z0 + z1) / 2 - (nz - 1) * pz / 2
    return [(ox + i * px - w / 2, ox + i * px + w / 2, oz + j * pz - h / 2, oz + j * pz + h / 2)
            for i in range(nx) for j in range(nz)]


def hexprints(x0, x1, z0, z1, y, r, pitch, facing=-1):
    """A perforated field as flat dark hexagons standing in XZ at y, facing -Y (or +Y):
    rows pitch apart across, every other row shifted half a pitch, centred in the field;
    only whole cells."""
    bm = bmesh.new()
    xc, zc = (x0 + x1) / 2, (z0 + z1) / 2
    dz = pitch * math.sqrt(3) / 2
    nj = int((z1 - z0) / dz) + 2
    ni = int((x1 - x0) / pitch) + 2
    for j in range(-nj, nj + 1):
        cz = zc + j * dz
        if cz - r < z0 or cz + r > z1:
            continue
        for i in range(-ni, ni + 1):
            cx = xc + (i + (0.5 if j % 2 else 0.0)) * pitch
            if cx - r < x0 or cx + r > x1:
                continue
            vs = [bm.verts.new((cx + r * math.cos(math.radians(30 + 60 * k)), y,
                                cz + r * math.sin(math.radians(30 + 60 * k)))) for k in range(6)]
            bm.faces.new(vs if facing < 0 else vs[::-1])
    return bm


def round_corners(bm, r, seg=4, axis=1):
    """Rounds the edges that run along the axis (1 = Y) at the outline's corners: with Y,
    the plate's silhouette seen head on; with Z (2), a part's corners seen from above."""
    a, b = [i for i in range(3) if i != axis]
    lo_a, hi_a = min(v.co[a] for v in bm.verts), max(v.co[a] for v in bm.verts)
    lo_b, hi_b = min(v.co[b] for v in bm.verts), max(v.co[b] for v in bm.verts)
    e = 1e-4
    edges = [ed for ed in bm.edges
             if abs(ed.verts[0].co[a] - ed.verts[1].co[a]) < e and abs(ed.verts[0].co[b] - ed.verts[1].co[b]) < e
             and min(abs(ed.verts[0].co[a] - lo_a), abs(ed.verts[0].co[a] - hi_a)) < e
             and min(abs(ed.verts[0].co[b] - lo_b), abs(ed.verts[0].co[b] - hi_b)) < e]
    if edges:
        bmesh.ops.bevel(bm, geom=edges, offset=r, offset_type="OFFSET", segments=seg,
                        profile=0.5, affect="EDGES", clamp_overlap=True)
    return bm


def mirror_x(bm):
    """The same part on the other side."""
    bmesh.ops.scale(bm, vec=(-1, 1, 1), verts=bm.verts)
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    return bm


def rotate_y(bm, cx, cz, deg):
    """Turns a part about an axis along Y through (cx, cz), counter-clockwise seen from
    the front."""
    from mathutils import Matrix
    bmesh.ops.rotate(bm, cent=(cx, 0, cz), matrix=Matrix.Rotation(D(-deg), 3, "Y"), verts=bm.verts)
    return bm


def cyl_z(cx, cy, r, z0, z1, seg=32):
    bm = bmesh.new()
    pts = [(cx + r * math.cos(2 * math.pi * k / seg), cy + r * math.sin(2 * math.pi * k / seg)) for k in range(seg)]
    a = [bm.verts.new((x, y, z0)) for x, y in pts]
    b = [bm.verts.new((x, y, z1)) for x, y in pts]
    bm.faces.new(a[::-1])
    bm.faces.new(b)
    for k in range(seg):
        bm.faces.new([a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _ring(cx, cz, r, seg, y, a0=0.0):
    return [(cx + r * math.cos(a0 + 2 * math.pi * k / seg), y, cz + r * math.sin(a0 + 2 * math.pi * k / seg))
            for k in range(seg)]


def cyl_y(cx, cz, r, y0, y1, seg=32):
    """A round button or post, its axis along Y."""
    bm = bmesh.new()
    a = [bm.verts.new(p) for p in _ring(cx, cz, r, seg, y0)]
    b = [bm.verts.new(p) for p in _ring(cx, cz, r, seg, y1)]
    bm.faces.new(a)
    bm.faces.new(b[::-1])
    for k in range(seg):
        bm.faces.new([a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def tube_y(cx, cz, r_out, r_in, y0, y1, seg=32):
    bm = bmesh.new()
    rings = [[bm.verts.new(p) for p in _ring(cx, cz, r, seg, y)]
             for r, y in ((r_out, y0), (r_out, y1), (r_in, y1), (r_in, y0))]
    for a, b in zip(rings, rings[1:] + rings[:1]):
        for k in range(seg):
            bm.faces.new([a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def soften(bm, r, seg=3, axis=1, side=1):
    """Rounds the rim of a part's face at one end of an axis (side 1: the far end, -1 the
    near), every edge that lies wholly in that face's plane."""
    cs = [v.co[axis] for v in bm.verts]
    end = max(cs) if side > 0 else min(cs)
    edges = [e for e in bm.edges if all(abs(v.co[axis] - end) < 1e-4 for v in e.verts)]
    if edges:
        bmesh.ops.bevel(bm, geom=edges, offset=r, offset_type="OFFSET", segments=seg,
                        profile=0.5, affect="EDGES", clamp_overlap=True)
    return bm


def rrect_y(x0, x1, z0, z1, r, y0, y1, seg=4):
    """A block with its corners rounded as seen from the front."""
    return round_corners(box(x0, x1, y0, y1, z0, z1), min(r, (x1 - x0) / 2.01, (z1 - z0) / 2.01), seg)


def disc_plate(cx, cz, half, r, y0, y1, seg=48):
    """A square plate with a round hole: a fan guard's frame."""
    bm = bmesh.new()
    sq, ci = [], []
    for k in range(seg):
        a = 2 * math.pi * k / seg
        c, s = math.cos(a), math.sin(a)
        m = max(abs(c), abs(s))
        sq.append((cx + half * c / m, cz + half * s / m))
        ci.append((cx + r * c, cz + r * s))
    layers = [[bm.verts.new((x, y, z)) for x, z in pts] for pts, y in ((sq, y0), (ci, y0), (ci, y1), (sq, y1))]
    for a, b in zip(layers, layers[1:] + layers[:1]):
        for k in range(seg):
            bm.faces.new([a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


# ------------------------------------------------------------------ finish
def _rrect_loop(x0, x1, z0, z1, r, seg):
    """A rounded rectangle's outline in XZ, counter-clockwise seen from the front."""
    pts = []
    for cx, cz, a0 in ((x1 - r, z0 + r, -90), (x1 - r, z1 - r, 0), (x0 + r, z1 - r, 90), (x0 + r, z0 + r, 180)):
        for k in range(seg + 1):
            a = math.radians(a0 + 90 * k / seg)
            pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return pts


def shell(x0, x1, y0, y1, z0, z1, t=1.0, r=1.6, seg=4):
    """Sheet steel folded round a chassis: top, both sides and the bottom as one part, t
    thick, its four long edges bent with the outer radius r, open at both ends. A bend
    catches the light along its length, which a box's knife edge never does."""
    bm = bmesh.new()
    outer = _rrect_loop(x0, x1, z0, z1, r, seg)
    inner = _rrect_loop(x0 + t, x1 - t, z0 + t, z1 - t, max(r - t, 0.15), seg)
    rings = [[bm.verts.new((x, y, z)) for x, z in loop] for loop, y in ((outer, y0), (outer, y1), (inner, y1), (inner, y0))]
    n = len(outer)
    for a, b in zip(rings, rings[1:] + rings[:1]):
        for k in range(n):
            bm.faces.new([a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def channel(x0, x1, y0, y1, z, h, t=1.0, r=1.6, seg=4, down=False):
    """Sheet steel bent into a U along Y: the web at z, the legs h long rising from it
    (or hanging from it, down), both bends rounded with the outer radius r. A tray under
    a chassis, or a cover folding down over its sides."""
    s = -1.0 if down else 1.0
    ri = max(r - t, 0.15)
    end = z + s * h
    sec = [(x0, end)]
    for cx, a0, rr in ((x0 + r, 180.0, r), (x1 - r, 270.0, r)):
        for k in range(seg + 1):
            a = math.radians(a0 + 90.0 * k / seg)
            sec.append((cx + rr * math.cos(a), z + s * r + s * rr * math.sin(a)))
    sec.append((x1, end))
    sec.append((x1 - t, end))
    for cx, a0 in ((x1 - r, 360.0), (x0 + r, 270.0)):
        for k in range(seg + 1):
            a = math.radians(a0 - 90.0 * k / seg)
            sec.append((cx + ri * math.cos(a), z + s * r + s * ri * math.sin(a)))
    sec.append((x0 + t, end))
    bm = bmesh.new()
    a = [bm.verts.new((x, y0, zz)) for x, zz in sec]
    b = [bm.verts.new((x, y1, zz)) for x, zz in sec]
    n = len(sec)
    bm.faces.new(a)
    bm.faces.new(b[::-1])
    for k in range(n):
        bm.faces.new([a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def spline(ctrl, step=5.0):
    """A smooth path through control points (mm): Catmull-Rom, about step mm apart."""
    P = [Vector(p) for p in ctrl]
    P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]
    out = [P[1].copy()]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        n = max(2, int((p2 - p1).length / step))
        for k in range(1, n + 1):
            t = k / n
            out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    return out


def thin(path, turn=4.0, longest=80.0):
    """A path with the points it does not need dropped: one is kept where the path turns
    by more than turn degrees since the last kept point, or every longest mm."""
    pts = [Vector(p) for p in path]
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, b = pts[i] - out[-1], pts[i + 1] - pts[i]
        if a.length > longest or (a.length > 1e-6 and b.length > 1e-6 and a.angle(b) > math.radians(turn)):
            out.append(pts[i])
    out.append(pts[-1])
    return out


def tube(path, r, sides=8, caps=True, closed=False):
    """Round wire or cable along a path of points (mm). Each ring's frame is carried on
    from the one before, so the tube does not twist; closed joins the end to the start."""
    pts = [Vector(p) for p in path]
    n = len(pts)
    tang = []
    for i in range(n):
        a = pts[(i - 1) % n] if closed else pts[max(i - 1, 0)]
        b = pts[(i + 1) % n] if closed else pts[min(i + 1, n - 1)]
        tang.append((b - a).normalized())
    side = tang[0].cross(Vector((0, 0, 1)) if abs(tang[0].z) < 0.9 else Vector((1, 0, 0))).normalized()
    bm = bmesh.new()
    rings = []
    for i, p in enumerate(pts):
        if i:
            axis = tang[i - 1].cross(tang[i])
            if axis.length > 1e-9:
                side = Matrix.Rotation(tang[i - 1].angle(tang[i]), 3, axis.normalized()) @ side
        up = tang[i].cross(side)
        rings.append([bm.verts.new(p + r * (math.cos(a) * side + math.sin(a) * up))
                      for a in (2 * math.pi * k / sides for k in range(sides))])
    pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed else [])
    for r0, r1 in pairs:
        for k in range(sides):
            bm.faces.new([r0[k], r0[(k + 1) % sides], r1[(k + 1) % sides], r1[k]])
    if caps and not closed:
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def bbox(x0, x1, y0, y1, z0, z1, r=0.6, seg=2):
    """A box with every edge eased by r: a moulded or pressed part, not a cut block."""
    bm = box(x0, x1, y0, y1, z0, z1)
    r = min(r, (x1 - x0) / 2.05, (y1 - y0) / 2.05, (z1 - z0) / 2.05)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=r, offset_type="OFFSET", segments=seg,
                    profile=0.5, affect="EDGES", clamp_overlap=True)
    return bm


def quad_z(x0, x1, y0, y1, z):
    """One flat face lying at height z, facing up: print on a top."""
    bm = bmesh.new()
    bm.faces.new([bm.verts.new(p) for p in ((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))])
    return bm


def label(name, x0, x1, y0, y1, z, parent, seed=1, paper="label_white", ink="print_grey", code=True,
          mark=None, title=None, lines=(), signs=(), words="print_dark", fine=True):
    """A sticker lying on a top at z, read with its top edge at +y, as a service label
    sits facing whoever pulls the machine out: its paper; across its head the maker's
    mark (a logos/ file, or the file and logo()'s keywords) and title; lines of print
    under them; then, if fine, rows of fine print, drawn so they read as print from a
    step back, not as words; a barcode in its lower right if code; and along its foot the signs
    it carries (logos/ files: ce.svg, fcc.svg, weee.svg). The fine print is in ink, what
    is real in words. Returns the paper; the words and marks are its children."""
    import random
    rnd = random.Random(seed)
    zi = z + 0.12               # the print, clear of the paper's top for a depth buffer
    m = 2.0
    u0, u1, v0, v1 = x0 + m, x1 - m, y0 + m, y1 - m
    ink_parts = []
    paper_ob = None
    kept = []

    def keep(ob):
        kept.append(ob)
        return ob

    v = v1
    if mark or title:
        head = min(5.0, (v1 - v0) * 0.22)
        u = u0
        if mark:
            file, kw = (mark, {}) if isinstance(mark, str) else mark
            kw = dict(kw)
            ob = keep(logo(f"{name}-mark", file, None, (u, v - head / 2, zi), kw.pop("material", words),
                           facing="+Z", align="LEFT", height=kw.pop("height", head * 0.8), **kw))
            u += ob.dimensions.x / MM + 2.2
        if title:
            keep(text(f"{name}-title", title, head * 0.62, None, (u, v - head / 2 - head * 0.22, zi), words,
                      align="LEFT", facing="+Z", res=4))
        v -= head + 1.2
    for k, line in enumerate(lines):
        keep(text(f"{name}-line-{k + 1}", line, 1.5, None, (u0, v - 1.15, zi), words, align="LEFT", facing="+Z",
                  res=3))
        v -= 2.05
    first = not (mark or title or lines)
    foot = v0 + (4.6 if signs else 0.0)
    code_w = min(28.0, (u1 - u0) * 0.4) if code else 0.0
    code_h = min(9.0, (v1 - v0) * 0.3) if code else 0.0
    while fine and v - 1.0 > foot:
        h = 1.3 if first else 0.62
        u = u0
        end = u1 - (code_w + 2.0 if code and v - h < v0 + code_h + 1.0 else 0.0)
        while u < end - 2.0:
            w = min(rnd.uniform(1.5, 9.0) * (1.6 if first else 1.0), end - u)
            if w > 1.0:
                ink_parts.append(quad_z(u, u + w, v - h, v, zi))
            u += w + rnd.uniform(0.9, 1.6)
        v -= (2.4 if first else 1.25) + (1.3 if rnd.random() < 0.18 else 0.0)
        first = False
    if code:
        u = u1 - code_w
        while u < u1:
            w = rnd.choice((0.18, 0.18, 0.3, 0.45))
            ink_parts.append(quad_z(u, min(u + w, u1), v0, v0 + code_h, zi))
            u += w + rnd.choice((0.18, 0.3, 0.3, 0.45))
    u = u0
    for k, sign in enumerate(signs):
        ob = keep(logo(f"{name}-sign-{k + 1}", sign, None, (u, v0 + 1.9, zi), words, facing="+Z", align="LEFT",
                       height=4.4 if sign == "weee.svg" else 3.4))
        u += ob.dimensions.x / MM + 2.4
    paper_ob = obj(name, join(tint(box(x0, x1, y0, y1, z, z + 0.08), 0), *[tint(p, 1) for p in ink_parts]),
                   [paper, ink], parent, smooth=0)
    for ob in kept:
        ob.parent = paper_ob
    return paper_ob


def screw_heads(name, spots, parent, facing="+Z", r=2.3, h=0.7, material="zinc"):
    """Pan-head screws, one at each spot (the two coordinates across the face it sits on,
    and its height off it: (x, y, z) for +Z, (x, y, z) with y the face for -Y/+Y), with a
    cross in the head."""
    parts = []
    for x, y, z in spots:
        if facing == "+Z":
            head = tint(cyl_z(x, y, r, z, z + h, 20), 0)
            cross = [tint(box(x - r * 0.62, x + r * 0.62, y - 0.22, y + 0.22, z + h, z + h + 0.03), 1),
                     tint(box(x - 0.22, x + 0.22, y - r * 0.62, y + r * 0.62, z + h, z + h + 0.03), 1)]
        else:
            s = -1 if facing == "-Y" else 1
            y1 = y + s * h
            head = tint(cyl_y(x, z, r, min(y, y1), max(y, y1), 20), 0)
            yc = (y1, y1 + s * 0.03)
            cross = [tint(box(x - r * 0.62, x + r * 0.62, min(yc), max(yc), z - 0.22, z + 0.22), 1),
                     tint(box(x - 0.22, x + 0.22, min(yc), max(yc), z - r * 0.62, z + r * 0.62), 1)]
        parts += [head] + cross
    return obj(name, join(*parts), [material, "hole"], parent)


def side_studs(name, x, spots, parent, r=3.2, h=1.6, material="zinc"):
    """The pins a rail hooks into, standing off a side wall at x (outward by the sign of
    x), at (y, z) each."""
    s = 1 if x > 0 else -1
    parts = []
    for y, z in spots:
        bm = cyl_z(y, z, r, 0.0, h, 20)                     # built along z, then laid on x
        for v in bm.verts:
            cy, cz, d = v.co.x, v.co.y, v.co.z
            v.co = Vector((x + s * d, cy, cz))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        parts.append(bm)
        head = cyl_z(y, z, r * 1.55, 0.0, 0.5, 20)
        for v in head.verts:
            cy, cz, d = v.co.x, v.co.y, v.co.z
            v.co = Vector((x + s * (h + d), cy, cz))
        bmesh.ops.recalc_face_normals(head, faces=head.faces)
        parts.append(head)
    return obj(name, join(*parts), [material], parent)


# ------------------------------------------------------------------ connectors
# the roles tools/connectors.py gives its faces, on this palette
SOCKET_MATS = {"metal": "zinc", "dark": "hole", "plastic": "plastic_black", "gold": "contact",
               "blue": "port_blue", "teal": "port_cyan", "red": "print_red", "white": "print_white",
               "led_link": "led_link", "led_activity": "led_activity"}


def sockets(name, socks, parent, panel="zinc", **roles):
    """Placed connectors as one object: their roles on the palette, the collars in the
    panel's material, any role given another material by keyword (metal="psu")."""
    bm = K.merge(socks)
    table = dict(SOCKET_MATS, panel=panel, **roles)
    used = sorted({f.material_index for f in bm.faces})
    remap = {i: k for k, i in enumerate(used)}
    for f in bm.faces:
        f.material_index = remap[f.material_index]
    return obj(name, bm, [table[K.ROLES[i]] for i in used], parent)


def ports(socks, names, parent):
    """Names where a cable goes in: one empty for each port of the placed sockets, in the
    order they made them (K.Socket.ports), under the parent their object hangs from.
    names gives one name a port: what the machine prints beside it, without spaces ("1",
    "SFP+1", "iDRAC", "LAN2"), or else a short lowercase word ("console", "power"),
    numbered when there are several and with front- or rear- where the same kind is on
    both; unique on the machine. None leaves that port out. Each empty is named
    port:<name>, looks out of the port along its -Y (the frame as connectors.py builds a
    socket), and keeps what the export needs as properties: port, kind, size and leds, in
    metres. export_web.py writes them to <name>.ports.json and leaves them out of the
    model."""
    found = [p for s in socks for p in s.ports]
    names = list(names)
    if len(names) != len(found):
        raise ValueError(f"{len(found)} ports and {len(names)} names under {parent.name}")
    marks = []
    for p, n in zip(found, names):
        if n is None:
            continue
        ob = empty(f"port:{n}", parent, p["at"])
        ob.rotation_euler = Matrix(p["rot"]).to_euler()
        ob.empty_display_size = 0.004
        ob["port"], ob["kind"] = str(n), p["kind"]
        ob["size"] = [v * MM for v in p["size"]]
        ob["leds"] = json.dumps([[role.removeprefix("led_"), [dx * MM, dz * MM], [w * MM, h * MM]]
                                 for role, (dx, dz), (w, h) in p["leds"]])
        marks.append(ob)
    return marks


def carve(ob, x0, x1, y0, y1, z0, z1):
    """Cuts a box (mm) out of a solid part, for a pocket behind a panel that ports go
    into: a boolean, applied."""
    cutter = obj("_carve", box(x0, x1, y0, y1, z0, z1), [], ob.parent)
    mod = ob.modifiers.new("carve", "BOOLEAN")
    mod.operation, mod.solver, mod.object = "DIFFERENCE", "EXACT", cutter
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    ob.modifiers.remove(mod)
    old, ob.data = ob.data, me
    bpy.data.meshes.remove(old)
    bpy.data.meshes.remove(cutter.data)
    return ob


def holes(socks):
    """The rectangles a panel leaves open for placed connectors."""
    return [h for s in socks for h in s.cut]


# ------------------------------------------------------------------ objects
def obj(name, bm, mats, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), smooth=30, mm=True):
    if mm:
        bmesh.ops.scale(bm, vec=(MM, MM, MM), verts=bm.verts)
    bm.normal_update()
    if smooth:
        lim = D(smooth)
        for f in bm.faces:
            f.smooth = True
        for e in bm.edges:
            if len(e.link_faces) != 2 or e.calc_face_angle(0.0) > lim:
                e.smooth = False
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(mat(m) if isinstance(m, str) else m)
    ob = bpy.data.objects.new(name, me)
    COLL.objects.link(ob)
    ob.parent = parent
    ob.location = Vector(loc) * MM
    ob.rotation_euler = rot
    return ob


def inst(name, src, parent, loc=(0, 0, 0), rot=(0, 0, 0)):
    """Another of the same part, sharing its mesh."""
    ob = bpy.data.objects.new(name, src.data)
    COLL.objects.link(ob)
    ob.parent = parent
    ob.location = Vector(loc) * MM
    ob.rotation_euler = rot
    return ob


def empty(name, parent=None, loc=(0, 0, 0)):
    ob = bpy.data.objects.new(name, None)
    COLL.objects.link(ob)
    ob.parent = parent
    ob.location = Vector(loc) * MM
    ob.empty_display_size = 0.05
    return ob


FACING = {"-Y": (D(90), 0, 0), "+Y": (D(90), 0, D(180)), "+X": (D(90), 0, D(90)),
          "-X": (D(90), 0, D(-90)), "+Z": (0, 0, 0)}


def text(name, body, size, parent, loc, material, align="CENTER", facing="-Y", shear=0.0,
         track=1.0, valign="BASELINE", spin=0.0, res=12):
    """Print as a flat mesh lying on a face, its origin on the baseline; size is the
    font size in mm (capitals stand about 0.7 of it). spin turns it on the face,
    counter-clockwise as seen looking at it; res is the curves' steps (fewer for fine
    print, which is all corners from a step back)."""
    cu = bpy.data.curves.new(name, "FONT")
    cu.resolution_u = res
    cu.body = body
    cu.size = size * MM
    cu.align_x = align
    cu.align_y = "TOP_BASELINE" if valign == "BASELINE" else valign
    cu.shear = shear
    cu.space_character = track
    tmp = bpy.data.objects.new(name, cu)
    me = bpy.data.meshes.new_from_object(tmp)
    bpy.data.objects.remove(tmp)
    bpy.data.curves.remove(cu)
    bm = bmesh.new()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)
    if spin:
        from mathutils import Matrix
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(D(spin), 3, "Z"), verts=bm.verts)
    return obj(name, bm, [material], parent, loc=loc, rot=FACING[facing], smooth=0, mm=False)


# ------------------------------------------------------------------ makers' marks
LOGOS = os.path.join(HERE, "logos")
_SHAPES = {}


def _hex(rgb):
    """A material's linear colour back as the sRGB hex an SVG fill is written in."""
    def srgb(v):
        return 12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055
    return "#%02x%02x%02x" % tuple(round(255 * max(0.0, min(1.0, srgb(v)))) for v in rgb[:3])


def shapes(file, res=12):
    """The filled shapes of logos/<file>, in the order the SVG paints them: each a
    (points, faces, fill) with points in the drawing's own units, y up, and fill its
    colour as hex (None where the SVG gives none); res steps to each curve. Read once a
    run for each res."""
    if (file, res) in _SHAPES:
        return _SHAPES[file, res]
    import addon_utils
    addon_utils.enable("io_curve_svg")
    colls, mats = set(bpy.data.collections), set(bpy.data.materials)
    bpy.ops.import_curve.svg(filepath=os.path.join(LOGOS, file))
    coll = next(c for c in bpy.data.collections if c not in colls)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for ob in list(coll.objects):                     # linked as painted, bottom first
        ob.data.resolution_u = res
        dg.update()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        pts = [tuple(ob.matrix_world @ v.co)[:2] for v in me.vertices]
        faces = [tuple(f.vertices) for f in me.polygons]
        fill = _hex(ob.active_material.diffuse_color) if ob.active_material else None
        bpy.data.meshes.remove(me)
        if faces:
            out.append((pts, faces, fill))
        data = ob.data
        bpy.data.objects.remove(ob)
        bpy.data.curves.remove(data)
    bpy.data.collections.remove(coll)
    for m in set(bpy.data.materials) - mats:
        bpy.data.materials.remove(m)
    _SHAPES[file, res] = out
    return out


def _near(fill, colours):
    """colours' entry for fill, matched to the nearest listed hex within a small step."""
    if fill is None or not colours:
        return colours.get(None, ...) if colours else ...
    rgb = [int(fill[i:i + 2], 16) for i in (1, 3, 5)]
    best, gap = ..., 40
    for key, value in colours.items():
        if key is None:
            continue
        d = max(abs(a - int(key[i:i + 2], 16)) for a, i in zip(rgb, (1, 3, 5)))
        if d < gap:
            best, gap = value, d
    return best


def logo(name, file, parent, loc, material, width=None, height=None, colours=None, only=None, drop=(),
         paint=None, facing="-Y", align="CENTER", valign="CENTER", spin=0.0, lift=0.01):
    """A maker's mark from logos/<file>, a vector drawing, as flat print lying on a face
    the way text() lays words: width or height in mm, loc its middle (align LEFT or
    RIGHT, valign BOTTOM or TOP: that edge there instead), spin counter-clockwise as seen
    looking at it. Every shape takes material, or colours[its fill] where listed there
    (by hex, nearest within a step; None as a value leaves the shape out); only and drop
    pick shapes by their place in the drawing's paint order, and paint gives a shape
    by that place its material where the fills do not tell. A shape painted over
    another stands lift mm in front of it, so a white face on a red disc shows."""
    colours = colours or {}
    picked = []
    # steps to a curve by the size it is printed at: a few for a mark 4 mm high, a dozen
    # for one across a case
    res = max(4, min(12, round((width or height) / 5.0)))
    for k, (pts, faces, fill) in enumerate(shapes(file, res)):
        if (only is not None and k not in only) or k in drop:
            continue
        m = _near(fill, colours)
        m = material if m is ... else m
        m = (paint or {}).get(k, m)
        if m is not None:
            picked.append((pts, faces, m))
    xs = [p[0] for pts, _, _ in picked for p in pts]
    ys = [p[1] for pts, _, _ in picked for p in pts]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    s = (width / (x1 - x0) if width else height / (y1 - y0)) * MM
    ox = {"LEFT": x0, "RIGHT": x1}.get(align, (x0 + x1) / 2)
    oy = {"BOTTOM": y0, "TOP": y1}.get(valign, (y0 + y1) / 2)
    mats = []
    bm = bmesh.new()
    for k, (pts, faces, m) in enumerate(picked):
        if m not in mats:
            mats.append(m)
        z = k * lift * MM
        vs = [bm.verts.new(((x - ox) * s, (y - oy) * s, z)) for x, y in pts]
        for f in faces:
            try:
                face = bm.faces.new([vs[i] for i in f])
            except ValueError:                        # a doubled face in the drawing
                continue
            face.material_index = mats.index(m)
            face.normal_update()
            if face.normal.z < 0:
                face.normal_flip()
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=s * 1e-4)
    if spin:
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(D(spin), 3, "Z"), verts=bm.verts)
    return obj(name, bm, mats, parent, loc=loc, rot=FACING[facing], smooth=0, mm=False)


# ------------------------------------------------------------------ light and cameras
REFLECT = (0.35, 140.0)       # the studio picture's strength, and its turn about z (degrees)


def studio(centre=(0, 0.3, 0.045), strength=1.0, spread=1.0):
    """A soft grey room: a lit ceiling, a big key from front left, a fill from the right
    and a rim from behind, all aimed at the model. spread moves the lights out and grows
    them, for something bigger than one machine, keeping how brightly they light it."""
    w = bpy.data.worlds.new("studio")
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs[2], ramp.inputs["Fac"])
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = 0.35, (0.012, 0.012, 0.014, 1)
    el[1].position, el[1].color = 0.75, (0.075, 0.077, 0.08, 1)
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.5 * strength
    # what the glossy and metal parts see besides the lights: a small photo studio, dim,
    # off every ray but the camera's own, so the backdrop stays as it is. The picture is
    # Poly Haven's studio_small_01 (CC0), shipped with Blender.
    path = os.path.join(bpy.utils.system_resource("DATAFILES", path="studiolights/world"), "studio.exr")
    if os.path.exists(path):
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(path, check_existing=True)
        turn = nt.nodes.new("ShaderNodeMapping")
        turn.inputs["Rotation"].default_value = (0.0, 0.0, D(REFLECT[1]))
        nt.links.new(tc.outputs["Generated"], turn.inputs["Vector"])
        nt.links.new(turn.outputs["Vector"], env.inputs["Vector"])
        room = nt.nodes.new("ShaderNodeBackground")
        room.inputs["Strength"].default_value = REFLECT[0] * strength
        nt.links.new(env.outputs["Color"], room.inputs["Color"])
        both = nt.nodes.new("ShaderNodeAddShader")
        nt.links.new(bg.outputs[0], both.inputs[0])
        nt.links.new(room.outputs[0], both.inputs[1])
        path_ = nt.nodes.new("ShaderNodeLightPath")
        pick = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(path_.outputs["Is Camera Ray"], pick.inputs["Fac"])
        nt.links.new(both.outputs[0], pick.inputs[1])
        nt.links.new(bg.outputs[0], pick.inputs[2])
        nt.links.new(pick.outputs[0], nt.nodes["World Output"].inputs["Surface"])
    c = Vector(centre)
    for name, pos, size, energy, color in (
            ("key", (-0.75, -1.05, 0.95), 1.4, 80, (1.0, 0.97, 0.93)),
            ("fill", (1.1, -0.7, 0.35), 1.8, 30, (0.86, 0.9, 1.0)),
            ("rim", (0.6, 1.7, 0.9), 1.2, 60, (1.0, 1.0, 1.0)),
            ("top", (0.0, 0.3, 1.3), 2.0, 10, (1.0, 1.0, 1.0)),
            ("back", (-1.1, 1.4, 0.45), 2.4, 45, (0.95, 0.97, 1.0))):
        lt = bpy.data.objects.new(name, bpy.data.lights.new(name, "AREA"))
        scene.collection.objects.link(lt)
        lt.data.size = size * spread
        lt.data.energy = energy * strength * spread ** 2
        lt.data.color = color
        lt.location = c + Vector(pos) * spread
        lt.rotation_mode = "QUATERNION"
        lt.rotation_quaternion = (lt.location - c).to_track_quat("Z", "Y")


def floor():
    """The studio floor under the model, dark and a little glossy, so it stands on its
    shadow and a faint reflection instead of floating. It belongs to the studio, not the
    model: it is not in COLL, so a shot's fit and an export pass it over."""
    pts = model_points()
    if not pts:
        return None
    z = min(p.z for p in pts)
    cx = sum(p.x for p in pts) / len(pts)
    cy = sum(p.y for p in pts) / len(pts)
    bm = box(-4000.0, 4000.0, -4000.0, 4000.0, -1.0, 0.0)
    bmesh.ops.scale(bm, vec=(MM, MM, MM), verts=bm.verts)
    me = bpy.data.meshes.new("floor")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat("floor"))
    ob = bpy.data.objects.new("floor", me)
    scene.collection.objects.link(ob)
    ob.location = (cx, cy, z - 0.0001)
    return ob


def points(objs):
    """World-space vertices of the objects as Blender evaluates them."""
    deps = bpy.context.evaluated_depsgraph_get()
    pts = []
    for ob in objs:
        if ob.type != "MESH":
            continue
        ev = ob.evaluated_get(deps)
        me = ev.to_mesh()
        mw = ev.matrix_world.copy()
        pts += [mw @ v.co for v in me.vertices]
        ev.to_mesh_clear()
    return pts


def camera():
    cam = scene.camera
    if not cam:
        cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
        scene.collection.objects.link(cam)
        scene.camera = cam
        cam.data.sensor_width = 36
        cam.data.clip_start = 0.005
        cam.data.clip_end = 50
    return cam


def shoot(path, pts, az=0.0, el=0.0, ortho=False, res=(1920, 1080), lens=50, margin=0.06):
    """Look at the points from azimuth az (0 is straight at the front, positive swings to
    the right) and elevation el, fit them in the frame, and render to path."""
    cam = camera()
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    a, e = D(az), D(el)
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = (-d).to_track_quat("-Z", "Y")
    cam.data.type = "ORTHO" if ortho else "PERSP"
    cam.data.lens = lens
    bpy.context.view_layer.update()
    centre = sum(pts, Vector()) / len(pts)
    if ortho:
        # fit by hand: the box the points make on the view plane, the wider side filling
        # the frame's width or its height, whichever is tighter
        rot = cam.rotation_quaternion.to_matrix()
        local = [rot.transposed() @ (p - centre) for p in pts]
        lo = Vector((min(v.x for v in local), min(v.y for v in local), 0))
        hi = Vector((max(v.x for v in local), max(v.y for v in local), 0))
        aspect = res[0] / res[1]
        cam.data.sensor_fit = "HORIZONTAL"
        cam.data.ortho_scale = max(hi.x - lo.x, (hi.y - lo.y) * aspect) * (1 + margin)
        cam.location = centre + rot @ ((lo + hi) / 2) + d * 3.0
    else:
        deps = bpy.context.evaluated_depsgraph_get()
        loc, _ = cam.camera_fit_coords(deps, [c for p in pts for c in p])
        cam.data.sensor_fit = "AUTO"
        cam.location = loc + d * ((centre - loc).length * margin)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


# ------------------------------------------------------------------ build, look, keep
def region(x0, x1, y0, y1, z0, z1):
    """The corners of a box given in mm, in metres: what a shot is to fit."""
    return [Vector((x * MM, y * MM, z * MM)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]


def model_points():
    return points([o for o in COLL.objects if o.type == "MESH"])


def render(name, shots, out, names, scale=1.0):
    os.makedirs(out, exist_ok=True)
    written = []
    for shot in names:
        kw = shots[shot]()
        kw["res"] = tuple(round(v * scale) for v in kw["res"])
        written.append(shoot(os.path.join(out, f"{name}-{shot}.png"), **kw))
    return written


def save(name):
    path = os.path.join(HERE, f"{name}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
    return path


def export_gltf(name, out):
    """The model alone as .gltf + .bin (no .glb: the site's CSP refuses the blob: URLs a
    .glb's images would need)."""
    os.makedirs(out, exist_ok=True)
    plain()
    for ob in bpy.data.objects:
        ob.select_set(ob.name in COLL.objects)
    path = os.path.join(out, f"{name}.gltf")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLTF_SEPARATE", use_selection=True,
                              export_apply=True, export_lights=False, export_cameras=False, export_yup=True)
    return path


def run(name, build, shots, default="front,hero", extra=None):
    """The command line every model shares:

        blender -b --factory-startup -P tools/rack/<model>.py -- [--render a,b] [--samples 256]
            [--scale 1.0] [--out <dir>] [--off] [--save] [--gltf <dir>]

    build(args) makes the model; extra(parser) adds a model's own flags."""
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(prog=name)
    ap.add_argument("--render", default=default, help="shots: " + ",".join(shots))
    ap.add_argument("--out", default=os.path.join(HERE, "renders"))
    ap.add_argument("--samples", type=int, default=256)
    ap.add_argument("--scale", type=float, default=1.0, help="resolution factor, for drafts")
    ap.add_argument("--off", action="store_true", help="powered down: every lamp dark")
    ap.add_argument("--save", action="store_true", help=f"also write tools/rack/{name}.blend")
    ap.add_argument("--gltf", default="", help="also export .gltf + .bin into this folder")
    if extra:
        extra(ap)
    args = ap.parse_args(argv)
    if bpy.app.background:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    setup_scene(name, args.samples)
    collection(name)
    build(args)
    if not bpy.data.objects.get("floor"):
        floor()
    set_lamps(not args.off)
    for path in render(name, shots, args.out, [n for n in args.render.split(",") if n], args.scale):
        print("wrote", path, flush=True)
    if args.save:
        print("wrote", save(name), flush=True)
    if args.gltf:
        print("wrote", export_gltf(name, args.gltf), flush=True)
