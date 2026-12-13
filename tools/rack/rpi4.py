"""Raspberry Pi 4 Model B in its official case, lying on the R720.

    blender -b --factory-startup -P tools/rack/rpi4.py -- [--render hero,rear34,end,side]
        [--samples 256] [--scale 1.0] [--out <dir>] [--save] [--gltf <dir>] [--off]

The case: a red base and a white lid, soft cornered, the openings for the board's ports
cut through both; about 97 x 70 x 27 mm (the shop pages give 96 to 97 by 70, 25 to 30
high, so these are a fair middle). The board as its mechanical drawing has it, 85 x 56:
down one long side USB-C at 11.2 mm from the card end, the two micro-HDMI at 26 and 39.5,
the audio jack at 53.5; at the far end the USB 2.0 pair by that side's edge (9 mm), the
USB 3.0 pair in the middle (27), the network port by the header's edge (45.75); the card
slot under the near end. The two lights, red for power and green for the card, by the
card end at the header's side, show through two small windows there.

Origin: under the middle, on the surface; the card end faces -Y, the USB and network end
+Y, the long side with USB-C and HDMI +X. Node names: rpi4 (the root). Ports
(common.ports): power (the USB-C), hdmi0 and hdmi1 as the board prints them, audio;
usb2-1 (the lower) and -2, usb3-1 (the lower) and -2, and eth0. Lamps: led_red (power),
led_drive (the card's activity).
"""
import math
import os
import sys

import bmesh
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
from common import K, _rrect_loop, box, cyl_y, empty, holes, join, obj, round_corners, slab, sockets, tint  # noqa: E402

NAME = "rpi4"

L2, W2 = 48.5, 35.0     # half the case's length (Y) and width (X)
H = 27.0
SEAM = 12.0             # where the red base meets the white lid
R = 6.0                 # its corners, seen from above
RT = 2.6                # the lid's top edge
T = 1.8                 # walls and top
FLOOR = 1.5
SEG = 6

BZ0, BZ1 = 4.0, 5.4     # the board, on its standoffs


def by_x(by):
    """The board's coordinate across, from the HDMI edge, onto the case's x."""
    return 31.5 - by


def bx_y(bx):
    """The board's coordinate along, from the card end, onto the case's y."""
    return -40.8 + bx


# ------------------------------------------------------------------ shapes
def loft(rings):
    """A solid from rounded outlines seen from above, each (inset, z), capped at both ends."""
    bm = bmesh.new()
    loops = [[bm.verts.new((x, y, z)) for x, y in _rrect_loop(-W2 + d, W2 - d, -L2 + d, L2 - d, R - d, SEG)]
             for d, z in rings]
    n = len(loops[0])
    for a, b in zip(loops, loops[1:]):
        for k in range(n):
            bm.faces.new([a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]])
    bm.faces.new(loops[0][::-1])
    bm.faces.new(loops[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def cut(ob, bm):
    """Takes a solid (a bmesh, mm) away from a part: a boolean, applied."""
    cutter = obj("_cut", bm, [], ob.parent)
    mod = ob.modifiers.new("cut", "BOOLEAN")
    mod.operation, mod.solver, mod.object = "DIFFERENCE", "EXACT", cutter
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    ob.modifiers.remove(mod)
    old, ob.data = ob.data, me
    bpy.data.meshes.remove(old)
    bpy.data.meshes.remove(cutter.data)
    return ob


def settle(ob):
    """Flat faces shade flat: the boolean leaves long slivers on them that smooth shading
    would streak, while the corners stay smooth."""
    for p in ob.data.polygons:
        if max(abs(c) for c in p.normal) > 0.999:
            p.use_smooth = False


def hollow(z0, z1):
    return round_corners(box(-W2 + T, W2 - T, -L2 + T, L2 - T, z0, z1), R - T, SEG, axis=2)


# ------------------------------------------------------------------ the board's ports
def ports():
    """The ports, placed, by the wall they look out of."""
    zt = BZ1
    side = [K.place(K.usb_c(collar=False), (W2 - 1.2, bx_y(11.2), zt + 1.6), "+X"),
            K.place(K.micro_hdmi(collar=False), (W2 - 1.2, bx_y(26.0), zt + 1.6), "+X"),
            K.place(K.micro_hdmi(collar=False), (W2 - 1.2, bx_y(39.5), zt + 1.6), "+X"),
            K.place(K.audio(proud=0, collar=False), (W2 - 1.2, bx_y(53.5), zt + 3.0), "+X")]
    y = L2 - 1.0
    end = [K.place(K.usb_a(gen=g, collar=False), (by_x(b), y, zt + h), "+Y")
           for g, b in ((2, 9.0), (3, 27.0)) for h in (4.2, 13.0)]
    net = [K.place(K.rj45(collar=False), (by_x(45.75), y, zt + 6.8), "+Y")]
    return side, end, net


def build(args):
    root = empty(NAME)
    side, end, net = ports()

    base = obj("base", loft([(0.8, 0.0), (0.0, 0.8), (0.0, SEAM)]), ["pi_red"], root)
    rings = [(0.0, SEAM), (0.0, H - RT)]
    rings += [(RT * (1 - math.cos(math.radians(a))), H - RT + RT * math.sin(math.radians(a))) for a in (30, 60, 80)]
    lid = obj("lid", loft(rings + [(RT * 0.8, H)]), ["pi_white"], root)
    cut(base, hollow(FLOOR, SEAM + 1.0))
    cut(lid, hollow(SEAM - 1.0, H - T))

    # the openings: each port's with a little room round it, the card's notch, the windows
    m = 1.0
    for s in side:
        for a0, a1, z0, z1 in s.cut:
            hole = box(W2 - T - 1.0, W2 + 1.0, a0 - m, a1 + m, z0 - m, z1 + m)
            for part in (base, lid):
                cut(part, round_corners(hole.copy(), 1.0, 3, axis=0))
            hole.free()
    for x, w, z1 in ((by_x(9.0), 8.2, BZ1 + 17.0), (by_x(27.0), 8.2, BZ1 + 17.0), (by_x(45.75), 9.0, BZ1 + 14.6)):
        for part in (base, lid):
            cut(part, round_corners(box(x - w, x + w, L2 - T - 1.0, L2 + 1.0, BZ1 - 0.6, z1), 1.2, 3, axis=1))
    sd = by_x(28.0)
    cut(base, round_corners(box(sd - 7.5, sd + 7.5, -L2 - 1.0, -L2 + T + 1.0, FLOOR - 0.3, BZ0 + 0.8), 1.0, 3,
                            axis=1))
    lights = [(by_x(47.0), "led_drive"), (by_x(51.0), "led_red")]
    for x, _ in lights:
        cut(base, C.cyl_y(x, 7.2, 1.1, -L2 - 1.0, -L2 + T + 1.0, 20))
    settle(base)
    settle(lid)

    # the board, the card under its near end, the metal round each USB pair
    obj("board", box(-24.5, 31.5, bx_y(0.0), bx_y(85.0), BZ0, BZ1), ["pcb"], root)
    obj("card", join(tint(box(sd - 5.5, sd + 5.5, bx_y(-2.4), bx_y(12.0), BZ0 - 1.0, BZ0 - 0.2), 0),
                     tint(box(sd - 5.0, sd + 5.0, bx_y(-2.4) - 0.01, bx_y(-1.0), BZ0 - 0.95, BZ0 - 0.25), 1)),
        ["plastic_dark", "print_white"], root)
    plates = []
    for b, pair in ((9.0, end[:2]), (27.0, end[2:])):
        x = by_x(b)
        plates.append(slab(x - 7.25, x + 7.25, BZ1, BZ1 + 16.4, L2 - 1.4, L2 - 1.0, holes(pair), 0))
    obj("usb-shields", join(*plates), ["silver"], root)
    sockets("ports", side + end + net, root, panel="silver")
    C.ports(side + end + net, ["power", "hdmi0", "hdmi1", "audio", "usb2-1", "usb2-2", "usb3-1", "usb3-2", "eth0"],
            root)
    for x, lamp in lights:
        obj(f"light-{lamp}", cyl_y(x, 7.2, 1.1, -L2 + 0.25, -L2 + T, 20), [lamp], root)
    # four soft feet under the base
    feet = [C.cyl_z(sx * (W2 - 9.0), sy * (L2 - 9.0), 3.0, -0.01, 0.0, 16) for sx in (-1, 1) for sy in (-1, 1)]
    obj("feet", join(*feet), ["rubber"], root)
    C.studio(centre=(0, 0, 0.014), strength=0.5)
    return root


region, model_points = C.region, C.model_points

SHOTS = {
    "hero": lambda: dict(pts=model_points(), az=-32, el=26, res=(1600, 1100), lens=60, margin=0.08),
    "rear34": lambda: dict(pts=model_points(), az=128, el=20, res=(1600, 1100), lens=60, margin=0.08),
    "end": lambda: dict(pts=region(-W2, W2, L2, L2, 0, H), az=180, el=0, ortho=True, res=(1400, 560), margin=0.04),
    "side": lambda: dict(pts=region(W2, W2, -L2, L2, 0, H), az=90, el=0, ortho=True, res=(1800, 520), margin=0.04),
    "front": lambda: dict(pts=region(-W2, W2, -L2, -L2, 0, H), az=0, el=0, ortho=True, res=(1400, 560),
                          margin=0.04),
}


if __name__ == "__main__":
    C.run(NAME, build, SHOTS, default="hero,rear34")
