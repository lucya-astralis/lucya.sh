"""Ubiquiti EdgeSwitch 48 Lite (ES-48-LITE): sw-01 in the rack.

    blender -b --factory-startup -P tools/rack/es48lite.py -- [--render front,hero,rear,rear34]
        [--samples 256] [--scale 1.0] [--out <dir>] [--save] [--gltf <dir>] [--off]

The box, the ears, the ports with their numbers, the lights, the label on the lid. The
jacks, cages, inlets and the console come from tools/connectors.py.

Ubiquiti's quick start guide (dl.ubnt.com/qsg/ES-48-Lite): 443 x 43 x 286 mm, 1U. Front:
48 RJ45 in four blocks of 2 x 6, two SFP+ and two SFP cages, the system light under the
logo, a light in each jack, reset. Back: the RJ45 console, two fans, the 25 V DC input,
the C14 power inlet. Positions are read off the guide's straight front and back
drawings, scaled to the 443 mm body (0.668 mm a pixel in front, 0.657 behind).

Origin: the bottom of its unit, centred, on the plane where the ears meet the rack
posts; the front faces -Y. Node names: es48lite (the root). Lamps: led_link (the jacks),
led_system. Ports (common.ports): 1 to 48 and SFP+1, SFP+2, SFP1, SFP2 as the front
prints them; console, dc and power behind.
"""
import os
import sys

import bmesh
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
from common import (K, bbox, box, cyl_y, empty, grid, holes, join, label, mirror_x, obj, ports,  # noqa: E402
                    slab, sockets, text, tint, tube_y)

NAME = "es48lite"

FLANGE = 2.0                  # the ears' plate, against the rack posts at y = 0
FRONT = -FLANGE               # the face, flush with the ears
BACK = FRONT + 286.0
W2 = 443.0 / 2
EAR_X = 482.6 / 2
Z0, Z1 = 0.7, 43.7            # 43 mm, centred in its unit (44.45 mm)
SHEET = 1.0


def fx(px):
    """x on the front from the guide's drawing (body 12..675 px)."""
    return (px - 343.5) * 0.668


def bx(px):
    """x on the back from the guide's drawing (body 12..686 px); seen from behind, its
    left is our +x."""
    return -(px - 349.0) * 0.657


def bz(py):
    return Z1 - (py - 59.0) * 0.662


# front, from the drawing
BLOCKS = [(fx(72), fx(201)), (fx(204), fx(334)), (fx(336), fx(465)), (fx(468), fx(595))]
BLOCK_Z = (10.6, 35.1)
ROW_Z = (29.0, 16.7)          # the top row's latch is up, the bottom row's down
CAGES = [((fx(604) + fx(626)) / 2, "SFP+"), ((fx(628) + fx(649.5)) / 2, "SFP")]
CAGE_Z = ((25.6, 34.2), (11.5, 20.1))        # each column: two cages, 8.6 mm inside


# ------------------------------------------------------------------ chassis
def side_panel(inward):
    """A side wall with its vent field near the back, built flat in XZ and turned into
    YZ: x in the slab is depth here."""
    holes = grid(178.0, 262.0, 8.0, 36.0, 2.2, 2.2, 3.6, 3.6)
    if inward > 0:      # the left wall: its outer face is at -W2
        bm = slab(FRONT + 1.2, BACK - SHEET, Z0, Z1, W2 - SHEET, W2, holes, near=0, far=0, wall=1)
    else:
        bm = slab(FRONT + 1.2, BACK - SHEET, Z0, Z1, -W2, -W2 + SHEET, holes, near=0, far=0, wall=1)
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(C.D(90), 3, "Z"), verts=bm.verts)
    return bm


def build_chassis(root):
    obj("cover", join(bbox(-W2, W2, FRONT + 1.2, BACK, Z1 - SHEET, Z1, 0.45),
                      bbox(-W2, W2, FRONT + 1.2, BACK, Z0, Z0 + SHEET, 0.45)), ["paint_charcoal"], root)
    # the regulatory label on the lid, by the back
    label("cover-label", -60.0, 40.0, BACK - 62.0, BACK - 20.0, Z1, root, seed=48, mark="ubiquiti.svg",
          title="EdgeSwitch 48 Lite", lines=("Model: ES-48-LITE", "100-240V~ 50/60Hz 1.5A"),
          signs=("ce.svg", "fcc.svg", "weee.svg"))
    obj("side-right", side_panel(-1), ["paint_charcoal", "hole"], root)
    obj("side-left", side_panel(1), ["paint_charcoal", "hole"], root)
    # dark behind the side vents; the ports reach further in than its ends
    obj("inside", box(-W2 + 1.05, W2 - 1.05, FRONT + 45.0, BACK - 18.0, Z0 + 1.05, Z1 - 1.05), ["hole"], root)


def build_ears(root):
    # L-brackets screwed to the sides, their plates against the posts; two slots each,
    # on the unit's outer holes
    for side, name in ((1, "ear-right"), (-1, "ear-left")):
        slots = [(EAR_X - 8.75 - 4.5, EAR_X - 8.75 + 4.5, z - 3.25, z + 3.25) for z in (6.35, 38.1)]
        plate = slab(W2, EAR_X, Z0, Z1, FRONT, 0.0, slots, 0)
        leg = box(W2, W2 + 2.0, 0.0, 34.0, 5.0, 39.5)
        screws = [cyl_y(0, 0, 2.6, 0, 0.8, 20) for _ in range(2)]
        for bm, (y, z) in zip(screws, ((12.0, 13.0), (24.0, 31.0))):
            bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(C.D(-90), 3, "Z"), verts=bm.verts)
            bmesh.ops.translate(bm, vec=(W2 + 2.0, y, z), verts=bm.verts)
        bm = join(tint(plate, 0), tint(leg, 0), *[tint(s, 1) for s in screws])
        if side < 0:
            mirror_x(bm)
        obj(name, bm, ["paint_charcoal", "zinc_dark"], root)


# ------------------------------------------------------------------ front
def build_front(root):
    y0, y1 = FRONT, FRONT + 1.2
    fy = FRONT + 0.4              # the jacks and cages sit a little behind the face
    zc = (ROW_Z[0] + ROW_Z[1]) / 2
    # four blocks of twelve jacks, the top row's latches up, one light in each jack
    blocks = [K.place(K.rj45_block(6, 2, pitch=((x1 - x0) / 6, ROW_Z[0] - ROW_Z[1]), lights=("led_link", None),
                                   size=(x1 - x0, BLOCK_Z[1] - BLOCK_Z[0])), ((x0 + x1) / 2, fy, zc))
              for x0, x1 in BLOCKS]
    # SFP+ and SFP: two cages stacked in each column
    pitch = (CAGE_Z[0][0] + CAGE_Z[0][1]) / 2 - (CAGE_Z[1][0] + CAGE_Z[1][1]) / 2
    cages = [K.place(K.sfp_block(1, 2, pitch=(0.0, pitch)), (cx, fy, zc)) for cx, _ in CAGES]
    cuts = holes(blocks + cages) + [(fx(661) - 0.5, fx(661) + 0.5, 13.4, 14.4)]           # and reset
    obj("front-panel", slab(-W2, W2, Z0, Z1, y0, y1, cuts, 0, 0, 1), ["paint_charcoal", "hole"], root)
    for b, block in enumerate(blocks, 1):
        sockets(f"jacks-{b}", [block], root, panel="paint_charcoal")
        # a block's top row first: the odd numbers, then the even ones under them
        first = (b - 1) * 12
        ports([block], [first + 2 * c + 1 for c in range(6)] + [first + 2 * c + 2 for c in range(6)], root)
    # each jack's number: the odd ones over the top row, the even ones under the bottom
    nums = []
    for b, (x0, x1) in enumerate(BLOCKS):
        for c in range(6):
            cx = x0 + (c + 0.5) * (x1 - x0) / 6
            nums.append((cx, BLOCK_Z[1] + 1.6, b * 12 + 2 * c + 1))
            nums.append((cx, BLOCK_Z[0] - 3.3, b * 12 + 2 * c + 2))
    for cx, z, n in nums:
        text(f"port-{n}", str(n), 1.9, root, (cx, FRONT - 0.05, z), "print_white")
    sockets("cages", cages, root)
    ports(cages, ["SFP+1", "SFP+2", "SFP1", "SFP2"], root)
    # the SFP+ pair sits in a white printed frame
    cx = CAGES[0][0]
    obj("sfp-plus-frame", slab(cx - 8.2, cx + 8.2, 4.7, 40.4, FRONT - 0.05, FRONT, cages[0].cut, 0),
        ["print_white"], root)
    p = FRONT - 0.06
    for cx, kind in CAGES:
        ink = "print_dark" if kind == "SFP+" else "print_white"
        text(f"label-{kind}-1", f"{kind}1" if kind == "SFP+" else f"{kind} 1", 2.1, root, (cx, p, 36.6), ink)
        text(f"label-{kind}-2", f"{kind}2" if kind == "SFP+" else f"{kind} 2", 2.1, root, (cx, p, 6.4), ink)

    # left end: the logo, the system light under it, the model name
    C.logo("logo", "ubiquiti.svg", root, (fx(38), p, 23.5), "print_white", height=8.4)
    obj("system-light", cyl_y(fx(38), 13.3, 1.0, FRONT - 0.15, FRONT + 0.6, 20), ["led_system"], root)
    text("model", "EdgeSwitch 48", 3.2, root, (-217.0, p, 4.9), "print_white", align="LEFT", shear=0.2)
    obj("model-lite", box(-191.0, -185.0, p - 0.01, p + 0.05, 4.7, 7.4), ["print_white"], root)


# ------------------------------------------------------------------ back
def build_back(root):
    y0 = BACK - SHEET
    yb = BACK + 0.04
    back = dict(facing="+Y")
    console = K.place(K.rj45(latch="up", face=None, lights=False),
                      ((bx(96) + bx(115)) / 2, BACK, (bz(92.5) + bz(105.5)) / 2), **back)
    dc = K.place(K.dc_barrel(), (bx(524), BACK, bz(98)), **back)
    inlet = K.place(K.iec_c14(), ((bx(639) + bx(591)) / 2, BACK, (bz(113) + bz(77)) / 2), **back)
    obj("back-panel", slab(-W2, W2, Z0, Z1, y0, BACK, holes([console, dc, inlet]), 0, 0, 0),
        ["paint_charcoal", "hole"], root)
    sockets("back-ports", [console, dc, inlet], root, panel="paint_charcoal")
    ports([console, dc, inlet], ["console", "dc", "power"], root)
    # the console's surround is only a print: a darker square round the jack
    obj("console-print", slab(bx(118), bx(93), bz(110.5), bz(89), BACK, yb, console.cut, 0), ["panel_dark"], root)

    def fan(name, fx_, fz):
        rings = [tint(cyl_y(fx_, fz, 13.8, BACK, yb, 48), 0)]
        rings += [tint(tube_y(fx_, fz, r0, r1, BACK, yb + 0.06, 48), 1)
                  for r0, r1 in ((13.8, 12.4), (10.0, 8.8), (6.4, 5.2))]
        rings += [tint(box(fx_ - 0.7, fx_ + 0.7, BACK, yb + 0.06, fz - 12.6, fz + 12.6), 1),
                  tint(box(fx_ - 12.6, fx_ + 12.6, BACK, yb + 0.06, fz - 0.7, fz + 0.7), 1),
                  tint(cyl_y(fx_, fz, 3.4, BACK, yb + 0.07, 24), 1)]
        obj(name, join(*rings), ["hole", "paint_charcoal"], root)

    fan("fan-1", bx(173.75), bz(97))
    fan("fan-2", bx(562.5), bz(97))

    # screws along the top, the product label in the middle
    obj("back-screws", join(*[cyl_y(bx(px), bz(77), 2.2, BACK, BACK + 0.7, 20) for px in (34.5, 337.5, 667.0)]),
        ["zinc_dark"], root)
    text("back-model", "EdgeSwitch 48", 3.6, root, (bx(415.5), BACK + 0.02, bz(82)), "print_white",
         align="LEFT", facing="+Y", shear=0.2)
    obj("back-qr", join(tint(box(bx(510), bx(494.5), BACK, BACK + 0.03, bz(101), bz(87)), 0),
                        tint(box(bx(508), bx(496.5), BACK, BACK + 0.05, bz(99), bz(89)), 1)),
        ["print_white", "print_dark"], root)


# ------------------------------------------------------------------ build, look, keep
def build(args):
    root = empty(NAME)
    build_chassis(root)
    build_ears(root)
    build_front(root)
    build_back(root)
    C.studio(centre=(0, 0.14, 0.022), strength=0.8)
    return root


region, model_points = C.region, C.model_points

SHOTS = {
    "front": lambda: dict(pts=region(-EAR_X, EAR_X, FRONT, FRONT, Z0, Z1), az=0, el=0, ortho=True,
                          res=(2400, 300), margin=0.02),
    "rear": lambda: dict(pts=region(-W2, W2, BACK, BACK, Z0, Z1), az=180, el=0, ortho=True,
                         res=(2400, 300), margin=0.02),
    "hero": lambda: dict(pts=model_points(), az=-30, el=22, res=(1920, 1080), lens=50, margin=0.05),
    "rear34": lambda: dict(pts=model_points(), az=150, el=20, res=(1920, 1080), lens=50, margin=0.05),
}


if __name__ == "__main__":
    C.run(NAME, build, SHOTS, default="front,hero,rear34")
