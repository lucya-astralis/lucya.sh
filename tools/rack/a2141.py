"""Apple MacBook Pro (16-inch, 2019), model A2141: aoi, open on the desk.

    blender -b --factory-startup -P tools/rack/a2141.py -- [--render hero,back,left,right,keys,closed]
        [--samples 256] [--scale 1.0] [--out <dir>] [--save] [--gltf <dir>] [--off]
        [--finish spacegray|silver] [--hinge 112]

Apple's Tech Specs for the MacBook Pro (16-inch, 2019): 357.9 x 245.9 x 16.2 mm, the
display 3072 x 1920 at 226 ppi (so 345.3 x 215.8 mm lit), four Thunderbolt 3 ports
(USB-C), the headphone jack, the Magic Keyboard with a physical Escape, the Touch Bar,
Touch ID and the inverted-T arrows, the Force Touch trackpad. The keys are the German
ISO layout (66 keys), printed as Apple prints it.

Not stated anywhere and estimated from photos: the key pitch (18.9 mm), the trackpad
(160 x 100 mm), the corners seen from above (11.5 mm), how the height splits between
base (10 mm on 0.9 mm feet) and lid (5.3 mm), the thumb notch, the bezels, where the
ports sit along the sides (two a side towards the back, the jack on the right ahead of
them) and the size of the apple on the lid.

Origin: under the middle of the footprint, on the table, the front facing -Y. Node
names: a2141 (the root), base, lid (the hinge: its x turn opens the lid, 90 degrees
less the opening angle, so 0 stands it upright and 90 shuts it). Lamps: screen,
touchbar.
"""
import math
import os
import sys

import bmesh
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
from common import K, D, box, carve, empty, join, obj, soften, sockets, tint  # noqa: E402
from clamshell import (APPLE_DE, APPLE_DE_BOTTOM, APPLE_RETURN, WORD, Keys, flat_caps, glass_outline,  # noqa: E402
                       glyphs, lay, lid_shell, loft, prism, resmooth, ring_band, rounded, rr, screen_quad,
                       spread, standing, swap_yz)

import bpy  # noqa: E402

NAME = "a2141"

W, DEPTH = 357.9, 245.9
FOOT = 0.9                     # the rubber feet
TOP = 10.9                     # the deck
LID = 16.2 - TOP               # 5.3: the lid, shut, on the deck
R = 11.5                       # corners seen from above
ROLL = (5.5, 4.0)              # how far the bottom rolls in, and over what height
EDGE = 0.8                     # the deck's rounded rim
FRONT, BACK = -DEPTH / 2, DEPTH / 2

# the thumb notch in the deck's front edge: flat across NOTCH[0], fading out by NOTCH[1],
# NOTCH[2] deep at the top and gone NOTCH[3] below it
NOTCH = (24.0, 36.0, 2.4, 2.8)

# keyboard: 14.5 keys across, rows from the space bar up
P = 18.9                       # key pitch
CAP = 16.2                     # a key's cap
GAP = P - CAP
KW = 14.5 * P
KX0 = -KW / 2
TP = (160.0, 100.0, 7.0)       # trackpad: width, depth, corner
TP_Y0 = FRONT + 12.5
ROW0 = TP_Y0 + TP[1] + 12.0    # the bottom row's front edge
TB_Y0 = ROW0 + 4 * P + CAP + GAP
TB_H = 10.4                    # the top row: Escape, the Touch Bar, Touch ID
KEY_Z = (TOP - 1.65, TOP - 0.3)
SLIT = 0.45                    # the gap round a key in the deck
GRILLE = (KW / 2 + 9.5, KW / 2 + 32.5)

# the lid, built standing upright about its hinge: x across, y through it (the display
# at -y), z up from the hinge's axis. Its foot is a half cylinder round the axis.
HT = LID / 2
LL = DEPTH - HT                # hinge axis to the lid's top edge
PIVOT = (0.0, BACK - HT, TOP + HT)
LIT = (345.3, 215.8)           # the display's lit area
GLASS_IN = 1.5                 # the aluminium rim round the glass
GLASS_Z0 = 4.0                 # the glass's foot, above the axis
TOP_BEZEL = 8.0                # glass top to lit area
LOGO = 33.0                    # the apple, leaf included

PORT_Z = 7.5                   # the side ports' axis, on the flat of the side

FINISH = {"spacegray": ("alu_spacegray", "glass_spacegray"), "silver": ("alu", "glass_silver")}
ALU, PAD = FINISH["spacegray"]


# ------------------------------------------------------------------ outlines
def front_xs():
    """Where the deck's front edge is sampled: finely over the notch, coarsely beyond.
    The same for every ring, so the loft joins up."""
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


def deck_outline(d, dent=0.0, seg=10):
    """The base seen from above, drawn in by d, the notch dent deep, counter-clockwise
    from the back right."""
    return rounded(-W / 2 + d, W / 2 - d, FRONT + d, BACK - d, R - d, seg, (14, 9),
                   front=(FRONT_XS, lambda x: dent * notch(x)))


# ------------------------------------------------------------------ keyboard
def keyboard():
    """The German ISO keys laid out, Apple's print on them; the top row's Escape, and
    openings for the Touch Bar and Touch ID, which are built apart. Returns the keys and
    those openings."""
    kb = Keys(P, CAP, KX0, ROW0, KEY_Z, slit=SLIT)
    for k, row in APPLE_DE.items():
        kb.row(k, row)
    kb.row(0, APPLE_DE_BOTTOM)
    kb.iso_return((13.5, 1.0), (13.75, 0.75), APPLE_RETURN)
    kb.arrows(11.5)
    t0, t1 = TB_Y0, TB_Y0 + TB_H
    x0, x1 = kb.x(0, 1)
    kb.key(x0, x1, t0, t1, [("esc", "c", WORD, "sans")])
    ix0, ix1 = kb.x(13.5, 1)
    return kb, [(x1 + GAP, ix0 - GAP, t0, t1), (ix0, ix1, t0, t1)]


KB, KB_EXTRA = None, None


def build_keyboard(base, ink):
    """Each key in its own opening in the deck, as Apple cuts it; the Touch Bar, Touch
    ID and the Control Strip lit at the Touch Bar's right end."""
    (bx0, bx1, t0, t1), (ix0, ix1, _, _) = KB_EXTRA
    zk0 = KEY_Z[0]
    obj("touchbar", prism(rr(bx0, bx1, t0, t1, 1.4), zk0, TOP - 0.18), ["glass_black"], base)
    obj("touch-id", soften(prism(rr(ix0, ix1, t0, t1, 1.8), zk0, TOP - 0.2), 0.3, 2, axis=2, side=1),
        ["glass_black"], base)
    # brightness, volume, mute, Siri
    lit = []
    for k in range(4):
        cx = bx1 - 7.5 - k * 12.0
        lit.append(prism(rr(cx - 4.6, cx + 4.6, t0 + 2.2, t1 - 2.2, 1.2), TOP - 0.2, TOP - 0.17))
    obj("control-strip", join(*lit), ["touchbar"], base)
    return KB.set_in(base, ALU, TOP, "key_black", ink, extra=KB_EXTRA)


# ------------------------------------------------------------------ base
def build_base(base):
    """The unibody: a flat bottom rolling up into straight sides, the deck's rim rounded,
    the thumb notch in its front edge."""
    a, b = ROLL
    prof = []
    for k in range(9):
        t = D(90.0 * k / 8)
        prof.append((FOOT + b * (1 - math.cos(t)), a * (1 - math.sin(t))))
    # the side's flat band, ringed close at both ends so its normals stand straight
    # where the ports are cut
    for z in (FOOT + b + 0.5, 6.5, TOP - NOTCH[3], TOP - 2.1, TOP - 1.5, TOP - EDGE - 0.4):
        prof.append((z, 0.0))
    for k in range(4):
        t = D(90.0 * k / 3)
        prof.append((TOP - EDGE + EDGE * math.sin(t), EDGE * (1 - math.cos(t))))
    rings = []
    for z, d in prof:
        u = max(0.0, (z - (TOP - NOTCH[3])) / NOTCH[3])
        dent = NOTCH[2] * u * u
        rings.append([(x, y, z) for x, y in deck_outline(d, dent)])
    body = obj("body", loft(rings), [ALU], base, smooth=40)

    fx0, fx1, fy0, fy1 = KB.extent(extra=KB_EXTRA)
    carve(body, fx0, fx1, fy0, fy1, TOP - 1.8, TOP + 1.0)
    return flat_caps(body)


def build_deck(base):
    """The trackpad, flush, in its hairline gap; the speakers' grilles beside the keys."""
    w, d, r = TP
    y0 = TP_Y0
    pad = rr(-w / 2, w / 2, y0, y0 + d, r, 8)
    obj("trackpad", soften(prism(pad, TOP - 0.6, TOP + 0.04), 0.25, 2, axis=2, side=1), [PAD], base)
    gap = ring_band(rr(-w / 2 - 0.4, w / 2 + 0.4, y0 - 0.4, y0 + d + 0.4, r + 0.4, 8), pad, TOP + 0.02)
    obj("trackpad-gap", gap, ["hole"], base, smooth=0)

    dots = []
    for s in (-1, 1):
        x0, x1 = sorted((s * GRILLE[0], s * GRILLE[1]))
        dots.append(lay(C.hexprints(x0, x1, ROW0, TB_Y0 + TB_H, TOP + 0.025, 0.33, 1.3)))
    obj("grilles", join(*dots), ["hole"], base, smooth=0)


def build_sides(base, body):
    """Two Thunderbolt 3 ports a side towards the back, the headphone jack on the
    right."""
    placed = []
    for s, facing in ((-1, "-X"), (1, "+X")):
        for y in (95.0, 76.0):
            placed.append((s, K.place(K.usb_c(), (s * W / 2, y, PORT_Z), facing)))
    jack = K.Socket()
    jack.bore(K.circle(1.85, 32), 0.0, 7.0, "plastic", floor="dark")
    jack.ring(K.circle(0.9, 16), K.circle(1.85, 32), 4.5, "metal")
    jack.finish(K.circle(1.85, 32), margin=0.15)
    placed.append((1, K.place(jack, (W / 2, 40.0, PORT_Z), "+X")))
    for s, sock in placed:
        c = sock.cut[0]
        x = s * W / 2
        x0, x1 = (x - 8.0, x + 1.0) if s > 0 else (x - 1.0, x + 8.0)
        carve(body, x0, x1, c[0], c[1], c[2], c[3])
    sockets("ports", [sock for _, sock in placed], base, panel=ALU, metal="silver")
    flat_caps(resmooth(body))


def build_bottom(base, ink):
    """The feet, the pentalobe screws round the edge, the intake slots along the sides
    and the print, read with the laptop turned over towards you."""
    feet = []
    for x in (-1, 1):
        for y in (FRONT + 17.0, BACK - 22.0):
            cx = x * (W / 2 - 32.0)
            feet.append(C.soften(prism(rr(cx - 12.0, cx + 12.0, y - 3.5, y + 3.5, 3.5, 6), 0.0, FOOT + 0.3),
                                 0.4, 2, axis=2, side=-1))
    obj("feet", join(*feet), ["rubber"], base)
    screws = [C.cyl_z(x, y, 1.2, FOOT - 0.03, FOOT + 0.1, 16)
              for x in (-150.0, -60.0, 60.0, 150.0) for y in (FRONT + 9.0, BACK - 9.0)]
    obj("screws", join(*screws), ["zinc_dark"], base)
    slots = [box(s * (W / 2 - 7.8) - 0.8, s * (W / 2 - 7.8) + 0.8, 18.0, 102.0, FOOT - 0.03, FOOT + 0.1)
             for s in (-1, 1)]
    obj("intake", join(*[C.round_corners(b, 0.79, 4, axis=2) for b in slots]), ["hole"], base, smooth=0)

    lines = [glyphs("MacBook Pro", 5.5, 0.0, 6.0, 0.0, res=4),
             glyphs("Designed by Apple in California  Assembled in China  Model A2141", 1.7, 0.0, -1.5, 0.0),
             glyphs("Apple Inc.  20.0V  4.3A", 1.7, 0.0, -4.4, 0.0)]
    bm = join(*lines)
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(D(180), 3, "X"), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0.0, 30.0, FOOT - 0.04), verts=bm.verts)
    obj("bottom-print", bm, [ink], base, smooth=0)


# ------------------------------------------------------------------ lid
def build_lid(lid):
    flat_caps(obj("lid-shell", lid_shell(W, LL, HT, R, 0.6, 1.8), [ALU], lid, smooth=40), axis=1)

    # the glass, edge to edge inside the rim, and what lights behind it
    glass = swap_yz(prism(glass_outline(W, LL, R, GLASS_IN, GLASS_Z0), -HT - 0.12, -HT + 0.3))
    obj("glass", glass, ["glass_black"], lid, smooth=0)
    s1 = LL - GLASS_IN - TOP_BEZEL
    s0 = s1 - LIT[1]
    y = -HT - 0.13
    obj("screen", screen_quad(-LIT[0] / 2, LIT[0] / 2, s0, s1, y), ["screen"], lid, smooth=0)

    # the camera over the display, and the name under it
    cz = (s1 + LL - GLASS_IN) / 2
    cam = join(tint(C.cyl_y(0.0, cz, 1.25, y - 0.01, y + 0.1, 24), 0),
               tint(C.cyl_y(0.0, cz, 0.55, y - 0.02, y + 0.1, 16), 1))
    obj("camera", cam, ["glass_black", "hole"], lid)
    obj("lid-print", standing("MacBook Pro", 3.6, 0.0, y - 0.01, (GLASS_Z0 + s0) / 2, res=4), ["print_silver"], lid,
        smooth=0)

    # the apple on the back, polished, standing the right way up for whoever faces the
    # open lid from behind
    C.logo("logo", "apple.svg", lid, (0.0, HT + 0.02, LL / 2), "chrome", height=LOGO, facing="+Y")


# ------------------------------------------------------------------ build, look, keep
def pose(deg):
    bpy.data.objects["lid"].rotation_euler = (D(90.0 - deg), 0.0, 0.0)
    bpy.context.view_layer.update()


def extra(ap):
    ap.add_argument("--finish", default="spacegray", choices=sorted(FINISH))
    ap.add_argument("--hinge", type=float, default=112.0, help="how far the lid is open, degrees")


HINGE = [112.0]


def build(args):
    global ALU, PAD
    ALU, PAD = FINISH[args.finish]
    HINGE[0] = args.hinge
    ink = "print_white"
    global KB, KB_EXTRA
    KB, KB_EXTRA = keyboard()
    root = empty(NAME)
    base = empty("base", root)
    body = build_base(base)
    build_keyboard(base, ink)
    build_deck(base)
    build_sides(base, body)
    build_bottom(base, "print_silver" if args.finish == "spacegray" else "print_grey")
    lid = empty("lid", root, loc=PIVOT)
    build_lid(lid)
    pose(args.hinge)
    C.studio(centre=(0, 0.0, 0.1), spread=0.7)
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
    "keys": at(None, pts=lambda: region(-W / 2, W / 2, FRONT, BACK - 10, TOP, TOP), az=0, el=58,
               res=(1600, 1000), lens=50, margin=0.02),
    "left": at(None, pts=lambda: region(-W / 2, -W / 2, 20.0, BACK, 0.0, 30.0), az=-90, el=0, ortho=True,
               res=(1600, 500), margin=0.04),
    "right": at(None, pts=lambda: region(W / 2, W / 2, 20.0, BACK, 0.0, 30.0), az=90, el=0, ortho=True,
                res=(1600, 500), margin=0.04),
    "closed": at(0, pts=model_points, az=-30, el=28, res=(1600, 1200), lens=50, margin=0.06),
}


if __name__ == "__main__":
    C.run(NAME, build, SHOTS, default="hero,back,keys,left,right,closed", extra=extra)
