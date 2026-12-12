"""Apple MacBook Pro (Retina, 13-inch, Mid 2014), model A1502 (MacBookPro11,1): rubicon,
open on the desk.

    blender -b --factory-startup -P tools/rack/a1502.py -- [--render hero,back,left,right,keys,closed]
        [--samples 256] [--scale 1.0] [--out <dir>] [--save] [--gltf <dir>] [--off] [--hinge 112]

Apple's Tech Specs for the MacBook Pro (Retina, 13-inch, Mid 2014): 314 x 219 x 18 mm,
silver; the display 2560 x 1600 at 227 ppi (so 286.5 x 179.0 mm lit) under glass that
runs to the rim; on the left MagSafe 2, two Thunderbolt 2 ports, USB 3 and the
headphone jack, on the right the SDXC slot, HDMI and USB 3; the scissor keyboard,
backlit, its function keys half high with the power key at their end, the arrows an
inverted T; the glass trackpad; the apple on the lid lit from inside. The keys are the
German ISO layout, printed as Apple prints it.

Not stated anywhere and estimated from photos: the key pitch (18.9 mm) and caps (15.6
mm), the trackpad (105 x 76 mm), the corners seen from above (9.5 mm), how the height
splits between base (12.6 mm on 0.9 mm feet) and lid (5.4 mm), the thumb notch, the
bezels, where the ports sit along the sides and the size of the apple.

Origin: under the middle of the footprint, on the table, the front facing -Y. Node
names: a1502 (the root), base, lid (the hinge: its x turn opens the lid, 90 degrees
less the opening angle, so 0 stands it upright and 90 shuts it). Lamps: screen,
apple_glow.
"""
import math
import os
import sys

import bmesh
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
from common import K, D, carve, empty, join, obj, soften, sockets, tint  # noqa: E402
from clamshell import (APPLE_DE, APPLE_DE_BOTTOM, APPLE_RETURN, Keys, apple_fn, flat_caps, glass_outline,  # noqa: E402
                       glyphs, lid_shell, loft, prism, resmooth, ring_band, rod_x, rounded, rr, screen_quad,
                       spread, standing, swap_yz)

import bpy  # noqa: E402

NAME = "a1502"

W, DEPTH = 314.0, 219.0
FOOT = 0.9
TOP = 12.6
LID = 18.0 - TOP
R = 9.5
ROLL = (5.0, 3.6)
EDGE = 0.7
FRONT, BACK = -DEPTH / 2, DEPTH / 2
NOTCH = (22.0, 34.0, 2.2, 2.6)

P = 18.9
CAP = 15.6
GAP = P - CAP
KW = 14.5 * P
KX0 = -KW / 2
TP = (105.0, 76.0, 6.5)
TP_Y0 = FRONT + 12.0
ROW0 = TP_Y0 + TP[1] + 12.5
FN_H = 9.6
FN_Y0 = ROW0 + 4 * P + CAP + GAP
KEY_Z = (TOP - 1.7, TOP - 0.25)

HT = LID / 2
LL = DEPTH - HT
PIVOT = (0.0, BACK - HT, TOP + HT)
LIT = (2560 / 227 * 25.4, 1600 / 227 * 25.4)
GLASS_IN = 1.3
GLASS_Z0 = 4.5
TOP_BEZEL = 10.5
LOGO = 29.0

PORT_Z = 6.6
ALU = "alu"


def front_xs():
    e = W / 2 - R
    xs = spread(-e, -NOTCH[1] - 6, 8.0) + [-NOTCH[1] - 6] + spread(-NOTCH[1] - 6, NOTCH[1] + 6, 1.0)
    return xs + [NOTCH[1] + 6] + spread(NOTCH[1] + 6, e, 8.0)


FRONT_XS = front_xs()


def notch(x):
    a = abs(x)
    if a <= NOTCH[0]:
        return 1.0
    if a >= NOTCH[1]:
        return 0.0
    return 0.5 + 0.5 * math.cos(math.pi * (a - NOTCH[0]) / (NOTCH[1] - NOTCH[0]))


def outline(d, dent=0.0):
    return rounded(-W / 2 + d, W / 2 - d, FRONT + d, BACK - d, R - d, 10, (14, 9),
                   front=(FRONT_XS, lambda x: dent * notch(x)))


def keyboard():
    kb = Keys(P, CAP, KX0, ROW0, KEY_Z, slit=0.5, corner=1.5, round_top=0.35)
    for k, row in APPLE_DE.items():
        kb.row(k, row)
    kb.row(0, APPLE_DE_BOTTOM)
    kb.iso_return((13.5, 1.0), (13.75, 0.75), APPLE_RETURN)
    kb.arrows(11.5)
    apple_fn(kb, FN_Y0, FN_Y0 + FN_H, power="⏻", esc=1.25)
    return kb


KB = None


# ------------------------------------------------------------------ base
def build_base(base):
    a, b = ROLL
    prof = []
    for k in range(9):
        t = D(90.0 * k / 8)
        prof.append((FOOT + b * (1 - math.cos(t)), a * (1 - math.sin(t))))
    for z in (FOOT + b + 0.5, 6.6, TOP - NOTCH[3], TOP - 2.1, TOP - 1.5, TOP - EDGE - 0.4):
        prof.append((z, 0.0))
    for k in range(4):
        t = D(90.0 * k / 3)
        prof.append((TOP - EDGE + EDGE * math.sin(t), EDGE * (1 - math.cos(t))))
    rings = []
    for z, d in prof:
        u = max(0.0, (z - (TOP - NOTCH[3])) / NOTCH[3])
        rings.append([(x, y, z) for x, y in outline(d, NOTCH[2] * u * u)])
    body = obj("body", loft(rings), [ALU], base, smooth=40)
    fx0, fx1, fy0, fy1 = KB.extent()
    carve(body, fx0, fx1, fy0, fy1, TOP - 1.9, TOP + 1.0)
    return body


def build_deck(base):
    KB.set_in(base, ALU, TOP, "key_black", "print_white", floor=1.8)
    w, d, r = TP
    y0 = TP_Y0
    pad = rr(-w / 2, w / 2, y0, y0 + d, r, 8)
    obj("trackpad", soften(prism(pad, TOP - 0.6, TOP + 0.03), 0.2, 2, axis=2, side=1), ["glass_silver"], base)
    gap = ring_band(rr(-w / 2 - 0.4, w / 2 + 0.4, y0 - 0.4, y0 + d + 0.4, r + 0.4, 8), pad, TOP + 0.015)
    obj("trackpad-gap", gap, ["hole"], base, smooth=0)


def magsafe2():
    """MagSafe 2: a shallow oblong well, metal, its five gold contacts on the floor."""
    s = K.Socket()
    well = K.rrect(16.0, 4.2, 2.1, 6)
    s.bore(well, 0.0, 2.0, "metal", floor="metal")
    for i in range(5):
        s.pin(-4.0 + i * 2.0, 0.0, 0.55, 1.4, 2.0, "gold")
    return s.finish(well, margin=0.12)


def build_sides(base, body):
    """Left: MagSafe 2, two Thunderbolt 2, USB 3, the headphone jack; right: USB 3, HDMI,
    the SDXC slot, back to front."""
    left = [(92.0, magsafe2(), 3.0), (70.0, K.mini_dp(), 9.0), (58.0, K.mini_dp(), 9.0),
            (40.0, K.usb_a(gen=3, tongue="plastic"), 13.0), (22.0, K.audio(ring="plastic", proud=0.0), 9.0)]
    right = [(70.0, K.usb_a(gen=3, tongue="plastic"), 13.0), (50.0, K.hdmi(), 12.0),
             (10.0, K.sd_slot(), 7.0)]
    placed = []
    for s, facing, ports in ((-1, "-X", left), (1, "+X", right)):
        for y, sock, depth in ports:
            placed.append((s, K.place(sock, (s * W / 2, y, PORT_Z), facing), depth))
    for s, sock, depth in placed:
        c = sock.cut[0]
        x = s * W / 2
        x0, x1 = (x - depth, x + 1.0) if s > 0 else (x - 1.0, x + depth)
        carve(body, x0, x1, c[0], c[1], c[2], c[3])
    sockets("ports", [sock for _, sock, _ in placed], base, panel=ALU, metal="silver", plastic="plastic_black")
    flat_caps(resmooth(body))


def build_bottom(base):
    feet = [C.soften(C.cyl_z(sx * (W / 2 - 24.0), y, 5.0, 0.0, FOOT + 0.3, 28), 0.4, 2, axis=2, side=-1)
            for sx in (-1, 1) for y in (FRONT + 17.0, BACK - 17.0)]
    obj("feet", join(*feet), ["rubber"], base)
    spots = [(x, FRONT + 8.0) for x in (-138.0, -46.0, 46.0, 138.0)]
    spots += [(x, BACK - 8.0) for x in (-145.0, -96.0, -32.0, 32.0, 96.0, 145.0)]
    obj("screws", join(*[C.cyl_z(x, y, 1.1, FOOT - 0.03, FOOT + 0.08, 16) for x, y in spots]), ["zinc_dark"], base)
    lines = [glyphs("MacBook Pro", 5.2, 0.0, 6.0, 0.0, res=4),
             glyphs("Designed by Apple in California  Assembled in China  Model A1502  EMC 2875", 1.6, 0.0, -1.5, 0.0),
             glyphs("Apple Inc.  14.85V  4.5A", 1.6, 0.0, -4.2, 0.0)]
    bm = join(*lines)
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(D(180), 3, "X"), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0.0, 25.0, FOOT - 0.04), verts=bm.verts)
    obj("bottom-print", bm, ["print_grey"], base, smooth=0)


# ------------------------------------------------------------------ lid
def build_lid(lid):
    flat_caps(obj("lid-shell", lid_shell(W, LL, HT, R, 0.6, 2.0), [ALU], lid, smooth=40), axis=1)
    # the black clutch cover along the hinge, between the hinges' ends
    obj("clutch", rod_x(-W / 2 + 26.0, W / 2 - 26.0, 0.0, 0.0, HT + 0.05, 32), ["plastic_black"], lid)
    glass = swap_yz(prism(glass_outline(W, LL, R, GLASS_IN, GLASS_Z0, 2.5), -HT - 0.12, -HT + 0.3))
    obj("glass", glass, ["glass_black"], lid, smooth=0)
    s1 = LL - GLASS_IN - TOP_BEZEL
    s0 = s1 - LIT[1]
    y = -HT - 0.13
    obj("screen", screen_quad(-LIT[0] / 2, LIT[0] / 2, s0, s1, y), ["screen"], lid, smooth=0)
    cz = (s1 + LL - GLASS_IN) / 2
    obj("camera", join(tint(C.cyl_y(0.0, cz, 1.2, y - 0.01, y + 0.1, 24), 0),
                       tint(C.cyl_y(0.0, cz, 0.5, y - 0.02, y + 0.1, 16), 1)), ["glass_black", "hole"], lid)
    obj("lid-print", standing("MacBook Pro", 3.4, 0.0, y - 0.01, (GLASS_Z0 + s0) / 2, res=4), ["print_silver"], lid,
        smooth=0)
    # the apple, lit from inside while the display is on
    C.logo("logo", "apple.svg", lid, (0.0, HT + 0.02, LL / 2), "apple_glow", height=LOGO, facing="+Y")


def pose(deg):
    bpy.data.objects["lid"].rotation_euler = (D(90.0 - deg), 0.0, 0.0)
    bpy.context.view_layer.update()


def extra(ap):
    ap.add_argument("--hinge", type=float, default=112.0, help="how far the lid is open, degrees")


HINGE = [112.0]


def build(args):
    global KB
    HINGE[0] = args.hinge
    KB = keyboard()
    root = empty(NAME)
    base = empty("base", root)
    body = build_base(base)
    build_deck(base)
    build_sides(base, body)
    build_bottom(base)
    lid = empty("lid", root, loc=PIVOT)
    build_lid(lid)
    pose(args.hinge)
    C.studio(centre=(0, 0.0, 0.1), spread=0.65)
    return root


region, model_points = C.region, C.model_points


def at(deg, **kw):
    def shot():
        pose(HINGE[0] if deg is None else deg)
        return {k: (v() if callable(v) else v) for k, v in kw.items()}
    return shot


SHOTS = {
    "hero": at(None, pts=model_points, az=-32, el=20, res=(1600, 1200), lens=50, margin=0.06),
    "front": at(None, pts=model_points, az=0, el=12, res=(1600, 1200), lens=50, margin=0.06),
    "back": at(None, pts=model_points, az=148, el=18, res=(1600, 1200), lens=50, margin=0.06),
    "keys": at(None, pts=lambda: region(-W / 2, W / 2, FRONT, BACK, TOP, TOP + 3.0), az=0, el=58,
               res=(1600, 1000), lens=50, margin=0.02),
    "left": at(None, pts=lambda: region(-W / 2, -W / 2, FRONT, BACK, 0.0, 20.0), az=-90, el=0, ortho=True,
               res=(1600, 500), margin=0.04),
    "right": at(None, pts=lambda: region(W / 2, W / 2, FRONT, BACK, 0.0, 20.0), az=90, el=0, ortho=True,
                res=(1600, 500), margin=0.04),
    "closed": at(0, pts=model_points, az=-30, el=28, res=(1600, 1200), lens=50, margin=0.06),
}


if __name__ == "__main__":
    C.run(NAME, build, SHOTS, default="hero,back,keys,left,right,closed", extra=extra)
