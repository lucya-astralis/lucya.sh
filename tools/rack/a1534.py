"""Apple MacBook (Retina, 12-inch, 2017), model A1534: ceres, open on the desk.

    blender -b --factory-startup -P tools/rack/a1534.py -- [--render hero,back,left,right,keys,closed]
        [--samples 256] [--scale 1.0] [--out <dir>] [--save] [--gltf <dir>] [--off]
        [--finish spacegray|silver|gold|rosegold] [--hinge 112]

Apple's Tech Specs for the MacBook (Retina, 12-inch, 2017): 280.5 x 196.5 mm, 3.5 to
13.1 mm high, a wedge; the display 2304 x 1440 at 226 ppi (so 259.0 x 161.8 mm lit);
one USB-C port on the left, the headphone jack on the right; the butterfly keyboard
with the function keys half high and the arrows' left and right full high, the Force
Touch trackpad. The keys are the German ISO layout, printed as Apple prints it.

Not stated anywhere and estimated from photos: the key pitch (18.0 mm), the trackpad
(112 x 70 mm), the corners seen from above (9.5 mm), the lid (2.3 mm thick, so the
deck stands 1.2 mm over the table at the front and 10.8 mm at the back), the bezels,
where the two ports sit and the size of the apple on the lid.

The base is built with its deck flat (the deck's frame: the deck's top at z = 0, the
body under it, its bottom sloping up towards the front) and then tilted back TILT
degrees about x, so its bottom lies on the table. Origin: under the middle of the
footprint, on the table, the front facing -Y. Node names: a1534 (the root), base,
deck (tilted), lid (the hinge, a child of deck: its x turn opens the lid, 90 degrees
less the opening angle, so 0 stands it square to the deck and 90 shuts it; in the
world the lid turns TILT more). Lamp: screen.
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
                       glyphs, lid_shell, loft, prism, resmooth, ring_band, rounded, rr, screen_quad, standing,
                       swap_yz)

import bpy  # noqa: E402

NAME = "a1534"

W, DEPTH = 280.5, 196.5
FRONT, BACK = -DEPTH / 2, DEPTH / 2
FOOT = 0.45                    # the rubber feet
LID = 2.3                      # the lid, shut, on the deck
HT = LID / 2
DECK = (3.5 - LID, 13.1 - LID)        # the deck over the table at its front and back edge
T = (DECK[0] - FOOT, DECK[1] - FOOT)  # the body's thickness there
TILT = math.degrees(math.atan((T[1] - T[0]) / DEPTH))
R = 9.5                        # corners seen from above
ROLL = 3.0                     # how far the bottom rolls in
EDGE = 0.45                    # the deck's rounded rim

# keyboard: 14.5 keys across, rows from the space bar up, the function row half high
P = 18.0
CAP = 16.6
KW = 14.5 * P
KX0 = -KW / 2
TP = (112.0, 70.0, 6.0)        # trackpad: width, depth, corner
TP_Y0 = FRONT + 9.0
ROW0 = TP_Y0 + TP[1] + 9.0
FN_H = 9.3
FN_Y0 = ROW0 + 4 * P + CAP + (P - CAP)
KEY_Z = (-1.25, -0.25)

# the lid, upright about its hinge in the deck's frame
LL = DEPTH - HT
PIVOT = (0.0, BACK - HT, HT)
LIT = (2304 / 226 * 25.4, 1440 / 226 * 25.4)
GLASS_IN = 1.0
GLASS_Z0 = 3.0
TOP_BEZEL = 10.0
LOGO = 26.0

FINISH = {"spacegray": ("alu_spacegray", "glass_spacegray", "print_silver"),
          "silver": ("alu", "glass_silver", "print_grey"),
          "gold": ("alu_gold", "glass_gold", "print_grey"),
          "rosegold": ("alu_rosegold", "glass_rosegold", "print_grey")}
ALU, PAD, INK = FINISH["spacegray"]


def thick(y):
    return T[0] + (T[1] - T[0]) * (y - FRONT) / DEPTH


def outline(d):
    return rounded(-W / 2 + d, W / 2 - d, FRONT + d, BACK - d, R - d, 10, (14, 10))


# ------------------------------------------------------------------ keyboard
def keyboard():
    kb = Keys(P, CAP, KX0, ROW0, KEY_Z, slit=0.4, corner=1.5, round_top=0.25)
    for k, row in APPLE_DE.items():
        kb.row(k, row)
    kb.row(0, APPLE_DE_BOTTOM)
    kb.iso_return((13.5, 1.0), (13.75, 0.75), APPLE_RETURN)
    kb.arrows(11.5, full=True)
    apple_fn(kb, FN_Y0, FN_Y0 + FN_H, power="⏻")
    return kb


KB = None


# ------------------------------------------------------------------ base
def build_body(deck):
    """The unibody in the deck's frame: the bottom rolling up into the sides, the deck's
    rim rounded; every ring follows the bottom's slope, so the wedge thins to the front."""
    prof = []
    for k in range(9):
        t = D(90.0 * k / 8)
        prof.append(("f", 0.36 * (1 - math.cos(t)), ROLL * (1 - math.sin(t))))
    for f in (0.42, 0.55, 0.7, 0.86):
        prof.append(("f", f, 0.0))
    for k in range(4):
        t = D(90.0 * k / 3)
        prof.append(("d", EDGE * (1 - math.sin(t)), EDGE * (1 - math.cos(t))))
    rings = []
    for kind, v, d in prof:
        ring = []
        for x, y in outline(d):
            z = -(thick(y) - EDGE) * (1 - v) - EDGE if kind == "f" else -v
            ring.append((x, y, z))
        rings.append(ring)
    body = obj("body", loft(rings), [ALU], deck, smooth=40)
    fx0, fx1, fy0, fy1 = KB.extent()
    carve(body, fx0, fx1, fy0, fy1, -1.6, 1.0)
    return body


def build_deck(deck):
    """The keys set in, the trackpad flush in its hairline gap."""
    KB.set_in(deck, ALU, 0.0, "key_black", "print_white", floor=1.5)
    w, d, r = TP
    y0 = TP_Y0
    pad = rr(-w / 2, w / 2, y0, y0 + d, r, 8)
    obj("trackpad", soften(prism(pad, -0.5, 0.04), 0.25, 2, axis=2, side=1), [PAD], deck)
    gap = ring_band(rr(-w / 2 - 0.35, w / 2 + 0.35, y0 - 0.35, y0 + d + 0.35, r + 0.35, 8), pad, 0.02)
    obj("trackpad-gap", gap, ["hole"], deck, smooth=0)


def build_sides(deck, body):
    """USB-C on the left, the headphone jack on the right, both towards the back."""
    y = BACK - 30.0
    z = -thick(y) * 0.44
    usb = K.place(K.usb_c(), (-W / 2, y, z), "-X")
    jack = K.Socket()
    jack.bore(K.circle(1.8, 32), 0.0, 6.0, "plastic", floor="dark")
    jack.ring(K.circle(0.9, 16), K.circle(1.8, 32), 4.0, "metal")
    jack.finish(K.circle(1.8, 32), margin=0.15)
    jack = K.place(jack, (W / 2, y, z), "+X")
    for s, sock in ((-1, usb), (1, jack)):
        c = sock.cut[0]
        x = s * W / 2
        x0, x1 = (x - 7.0, x + 1.0) if s > 0 else (x - 1.0, x + 7.0)
        carve(body, x0, x1, c[0], c[1], c[2], c[3])
    sockets("ports", [usb, jack], deck, panel=ALU, metal="silver")
    flat_caps(resmooth(body))


def build_bottom(base):
    """In the world's frame, under the tilted body: four round feet and the print, read
    with the laptop turned over towards you."""
    feet = [C.soften(C.cyl_z(sx * (W / 2 - 24.0), y, 4.5, 0.0, FOOT + 0.2, 28), 0.3, 2, axis=2, side=-1)
            for sx in (-1, 1) for y in (FRONT + 16.0, BACK - 16.0)]
    obj("feet", join(*feet), ["rubber"], base)
    lines = [glyphs("MacBook", 5.0, 0.0, 5.5, 0.0, res=4),
             glyphs("Designed by Apple in California  Assembled in China  Model A1534", 1.5, 0.0, -1.4, 0.0),
             glyphs("Apple Inc.  20.3V  1.5A", 1.5, 0.0, -4.0, 0.0)]
    bm = join(*lines)
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(D(180), 3, "X"), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0.0, 20.0, FOOT - 0.04), verts=bm.verts)
    obj("bottom-print", bm, [INK], base, smooth=0)


# ------------------------------------------------------------------ lid
def build_lid(lid):
    flat_caps(obj("lid-shell", lid_shell(W, LL, HT, R, 0.4, 0.9), [ALU], lid, smooth=40), axis=1)
    glass = swap_yz(prism(glass_outline(W, LL, R, GLASS_IN, GLASS_Z0, 2.0), -HT - 0.1, -HT + 0.25))
    obj("glass", glass, ["glass_black"], lid, smooth=0)
    s1 = LL - GLASS_IN - TOP_BEZEL
    s0 = s1 - LIT[1]
    y = -HT - 0.11
    obj("screen", screen_quad(-LIT[0] / 2, LIT[0] / 2, s0, s1, y), ["screen"], lid, smooth=0)
    cz = (s1 + LL - GLASS_IN) / 2
    obj("camera", join(tint(C.cyl_y(0.0, cz, 1.0, y - 0.01, y + 0.1, 24), 0),
                       tint(C.cyl_y(0.0, cz, 0.45, y - 0.02, y + 0.1, 16), 1)), ["glass_black", "hole"], lid)
    obj("lid-print", standing("MacBook", 3.3, 0.0, y - 0.01, (GLASS_Z0 + s0) / 2, res=4), ["print_silver"], lid,
        smooth=0)
    C.logo("logo", "apple.svg", lid, (0.0, HT + 0.02, LL / 2), "chrome", height=LOGO, facing="+Y")


# ------------------------------------------------------------------ build, look, keep
def pose(deg):
    bpy.data.objects["lid"].rotation_euler = (D(90.0 - deg), 0.0, 0.0)
    bpy.context.view_layer.update()


def extra(ap):
    ap.add_argument("--finish", default="spacegray", choices=sorted(FINISH))
    ap.add_argument("--hinge", type=float, default=112.0, help="how far the lid is open from the deck, degrees")


HINGE = [112.0]


def build(args):
    global ALU, PAD, INK, KB
    ALU, PAD, INK = FINISH[args.finish]
    HINGE[0] = args.hinge
    KB = keyboard()
    root = empty(NAME)
    base = empty("base", root)
    # the deck's frame: its bottom's front edge, (FRONT, -T[0]), comes down onto the table
    t = D(TILT)
    deck = empty("deck", base, loc=(0.0, 0.0, FOOT - (FRONT * math.sin(t) - T[0] * math.cos(t))))
    deck.rotation_euler = (t, 0.0, 0.0)
    body = build_body(deck)
    build_deck(deck)
    build_sides(deck, body)
    build_bottom(base)
    lid = empty("lid", deck, loc=PIVOT)
    build_lid(lid)
    pose(args.hinge)
    C.studio(centre=(0, 0.0, 0.08), spread=0.6)
    return root


region, model_points = C.region, C.model_points


def at(deg, **kw):
    """A shot with the lid opened deg (None: as --hinge asked)."""
    def shot():
        pose(HINGE[0] if deg is None else deg)
        return {k: (v() if callable(v) else v) for k, v in kw.items()}
    return shot


SHOTS = {
    "hero": at(None, pts=model_points, az=-32, el=20, res=(1600, 1200), lens=50, margin=0.06),
    "front": at(None, pts=model_points, az=0, el=12, res=(1600, 1200), lens=50, margin=0.06),
    "back": at(None, pts=model_points, az=148, el=18, res=(1600, 1200), lens=50, margin=0.06),
    "keys": at(None, pts=lambda: region(-W / 2, W / 2, FRONT, BACK, 2.0, 11.0), az=0, el=58,
               res=(1600, 1000), lens=50, margin=0.02),
    "left": at(None, pts=lambda: region(-W / 2, -W / 2, FRONT, BACK, 0.0, 14.0), az=-90, el=0, ortho=True,
               res=(1600, 500), margin=0.04),
    "right": at(None, pts=lambda: region(W / 2, W / 2, FRONT, BACK, 0.0, 14.0), az=90, el=0, ortho=True,
                res=(1600, 500), margin=0.04),
    "closed": at(0, pts=model_points, az=-30, el=28, res=(1600, 1200), lens=50, margin=0.06),
}


if __name__ == "__main__":
    C.run(NAME, build, SHOTS, default="hero,back,keys,left,right,closed", extra=extra)
