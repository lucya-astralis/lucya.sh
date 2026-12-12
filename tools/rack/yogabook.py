"""Lenovo Yoga Book, the first, with Windows (YB1-X91F, 2016): motte, open on the desk.

    blender -b --factory-startup -P tools/rack/yogabook.py -- [--render hero,back,left,right,keys,closed]
        [--samples 256] [--scale 1.0] [--out <dir>] [--save] [--gltf <dir>] [--off] [--hinge 118]

Lenovo's specs: 256.6 x 170.8 x 9.6 mm shut, 690 g, Carbon Black; the 10.1-inch display
at 1920 x 1200 (so 216.9 x 135.6 mm lit) under glass to the rim; no keys, but the Halo
keyboard: a flat black pane that lights the keys' outlines when it is a keyboard and is
the Create Pad for the pen when it is not; the watchband hinge along the back; micro-USB
and micro-HDMI, the headphone jack. The keys drawn as German QWERTZ.

Not stated anywhere and estimated from photos: how the height splits (two halves of 4.8
mm), the Halo keyboard's pitch (15.7 mm) and its touchpad (72 x 34 mm), the corners, the
bezels, how many links the hinge has, and where the ports and buttons sit (micro-HDMI
and micro-USB on the left, the jack, the volume rocker and the power button on the
right).

Origin: under the middle of the footprint, on the table, the front facing -Y. Node
names: yogabook (the root), base, lid (the hinge: its x turn opens the lid, 90 degrees
less the opening angle). Lamps: screen, halo.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
from common import K, D, box, carve, empty, join, obj, sockets, tint  # noqa: E402
from clamshell import (PC_DE_RETURN, Keys, flat_caps, glass_outline, lid_shell, loft, pc_de, prism,  # noqa: E402
                       resmooth, rod_x, rounded, rr, screen_quad, sign, standing, swap_yz, word)

import bpy  # noqa: E402

NAME = "yogabook"

W, DEPTH = 256.6, 170.8
FOOT = 0.3
TOP = 4.8
LID = 9.6 - TOP
R = 7.5
FRONT, BACK = -DEPTH / 2, DEPTH / 2
EDGE = 1.2

P = 15.7
CAP = 14.0
KW = 15 * P
KX0 = -KW / 2
TP = (72.0, 34.0, 2.0)
TP_Y0 = FRONT + 9.0
ROW0 = TP_Y0 + TP[1] + 7.0
FN_H = 7.2
FN_Y0 = ROW0 + 4 * P + CAP + (P - CAP)
PANE = (KW / 2 + 3.5, FRONT + 5.0, FN_Y0 + FN_H + 4.0)     # the Halo pane: half width, front, back

HT = LID / 2
LL = DEPTH - HT - 2.0
PIVOT = (0.0, BACK - HT - 2.0, TOP + HT)
LIT = (216.9, 135.6)
GLASS_IN = 0.8
GLASS_Z0 = 3.0
TOP_BEZEL = 13.5

BODY = "magnesium_black"


def outline(d):
    return rounded(-W / 2 + d, W / 2 - d, FRONT + d, BACK - d, R - d, 8, (14, 10))


def keyboard():
    """The Halo keyboard's keys, to be drawn as lit outlines."""
    kb = Keys(P, CAP, KX0, ROW0, (TOP - 0.2, TOP - 0.2), corner=1.4)
    for k, row in pc_de(lower=True).items():
        kb.row(k, row)
    kb.row(0, [(1.25, word("Strg")), (1, word("fn")), (1, sign("⊞", "c", 4.0)), (1, word("Alt")), (5.25, []),
               (1, word("Alt Gr")), (1, word("Strg"))])
    kb.iso_return((13.5, 1.5), (13.75, 1.25), PC_DE_RETURN)
    kb.arrows(12.0, size=2.4, signs=("◄", "▼", "▲", "►"))
    names = ["esc"] + [f"F{i}" for i in range(1, 13)] + ["Entf"]
    w = 15 / len(names)
    for i, n in enumerate(names):
        x0, x1 = kb.x(i * w, w)
        kb.key(x0, x1, FN_Y0, FN_Y0 + FN_H, word(n, "c", 2.3))
    w, d, _ = TP
    kb.key(-w / 2, w / 2, TP_Y0, TP_Y0 + d, r=2.0)
    return kb


KB = None


# ------------------------------------------------------------------ base
def build_base(base):
    """A thin slab, its edges rounded all round, the Halo pane flush in its top."""
    prof = [(FOOT + EDGE * (1 - math.cos(D(a))), EDGE * (1 - math.sin(D(a)))) for a in (0, 30, 60, 90)]
    prof += [(z, 0.0) for z in (FOOT + EDGE + 0.2, 2.6, TOP - EDGE - 0.2)]
    prof += [(TOP - EDGE + EDGE * math.sin(D(a)), EDGE * (1 - math.cos(D(a)))) for a in (0, 30, 60, 90)]
    body = obj("body", loft([[(x, y, z) for x, y in outline(d)] for z, d in prof]), [BODY], base, smooth=40)
    hx, y0, y1 = PANE
    carve(body, -hx, hx, y0, y1, TOP - 0.6, TOP + 1.0)
    obj("halo-pane", prism(rr(-hx, hx, y0, y1, 3.0, 6), TOP - 0.6, TOP - 0.05), ["glass_black"], base)
    KB.outlines(base, "halo", TOP - 0.02, line=0.28)
    return body


def build_hinge(base):
    """The watchband: links of the dark metal along the back, between the halves."""
    links = []
    x0, x1, n = -W / 2 + 22.0, W / 2 - 22.0, 44
    step = (x1 - x0) / n
    for k in range(n):
        a = x0 + k * step + 0.3
        links.append(tint(rod_x(a, a + step - 0.6, PIVOT[1], PIVOT[2] - 0.4, HT + 0.35, 20), k % 2))
    obj("hinge", join(*links), ["zinc_dark", "paint_black"], base)


def build_sides(base, body):
    """Left: micro-HDMI and micro-USB; right: the jack, the volume rocker, the power
    button."""
    z = TOP / 2 + 0.1
    musb = K.Socket()
    mouth = [(-3.5, -0.9), (3.5, -0.9), (2.7, 0.9), (-2.7, 0.9)]
    musb.bore(mouth, 0.0, 5.0, "metal", floor="dark")
    musb.box(-2.6, 2.6, 0.8, 5.0, 0.1, 0.5, "plastic")
    musb.finish(mouth)
    jack = K.Socket()
    jack.bore(K.circle(1.75, 32), 0.0, 6.0, "plastic", floor="dark")
    jack.finish(K.circle(1.75, 32), margin=0.15)
    placed = [(-1, K.place(K.micro_hdmi(), (-W / 2, 30.0, z), "-X")), (-1, K.place(musb, (-W / 2, 12.0, z), "-X")),
              (1, K.place(jack, (W / 2, 30.0, z), "+X"))]
    for s, sock in placed:
        c = sock.cut[0]
        x = s * W / 2
        x0, x1 = (x - 7.0, x + 1.0) if s > 0 else (x - 1.0, x + 7.0)
        carve(body, x0, x1, c[0], c[1], c[2], c[3])
    sockets("ports", [sock for _, sock in placed], base, panel=BODY, metal="silver", plastic="plastic_black")
    keys = [box(W / 2 - 0.1, W / 2 + 0.5, -20.0, 0.0, z - 0.9, z + 0.9), box(W / 2 - 0.1, W / 2 + 0.5, -40.0, -30.0,
                                                                             z - 0.9, z + 0.9)]
    obj("buttons", join(*[C.round_corners(b, 0.5, 3, axis=0) for b in keys]), [BODY], base)
    flat_caps(resmooth(body))


def build_bottom(base):
    feet = [C.round_corners(box(-W / 2 + 16.0, W / 2 - 16.0, y - 2.0, y + 2.0, 0.0, FOOT + 0.25), 1.9, 4, axis=2)
            for y in (FRONT + 10.0, BACK - 12.0)]
    obj("feet", join(*feet), ["rubber"], base)


# ------------------------------------------------------------------ lid
def build_lid(lid):
    flat_caps(obj("lid-shell", lid_shell(W, LL, HT, R, 1.0, 1.4, 8), [BODY], lid, smooth=40), axis=1)
    glass = swap_yz(prism(glass_outline(W, LL, R, GLASS_IN, GLASS_Z0, 2.5, 8), -HT - 0.1, -HT + 0.3))
    obj("glass", glass, ["glass_black"], lid, smooth=0)
    s1 = LL - GLASS_IN - TOP_BEZEL
    s0 = s1 - LIT[1]
    y = -HT - 0.11
    obj("screen", screen_quad(-LIT[0] / 2, LIT[0] / 2, s0, s1, y), ["screen"], lid, smooth=0)
    cz = (s1 + LL - GLASS_IN) / 2
    obj("camera", join(tint(C.cyl_y(0.0, cz, 1.0, y - 0.01, y + 0.1, 24), 0),
                       tint(C.cyl_y(0.0, cz, 0.45, y - 0.02, y + 0.1, 16), 1)), ["glass_black", "hole"], lid)
    obj("lid-print", standing("lenovo", 7.0, W / 2 - 30.0, HT + 0.02, 24.0, "semi", facing="+Y"), ["print_silver"],
        lid, smooth=0)


def pose(deg):
    bpy.data.objects["lid"].rotation_euler = (D(90.0 - deg), 0.0, 0.0)
    bpy.context.view_layer.update()


def extra(ap):
    ap.add_argument("--hinge", type=float, default=118.0, help="how far the lid is open, degrees")


HINGE = [118.0]


def build(args):
    global KB
    HINGE[0] = args.hinge
    KB = keyboard()
    root = empty(NAME)
    base = empty("base", root)
    body = build_base(base)
    build_hinge(base)
    build_sides(base, body)
    build_bottom(base)
    lid = empty("lid", root, loc=PIVOT)
    build_lid(lid)
    pose(args.hinge)
    C.studio(centre=(0, 0.0, 0.07), spread=0.55)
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
    "left": at(None, pts=lambda: region(-W / 2, -W / 2, FRONT, BACK, 0.0, 14.0), az=-90, el=0, ortho=True,
               res=(1600, 500), margin=0.04),
    "right": at(None, pts=lambda: region(W / 2, W / 2, FRONT, BACK, 0.0, 14.0), az=90, el=0, ortho=True,
                res=(1600, 500), margin=0.04),
    "closed": at(0, pts=model_points, az=-30, el=28, res=(1600, 1200), lens=50, margin=0.06),
}


if __name__ == "__main__":
    C.run(NAME, build, SHOTS, default="hero,back,keys,left,right,closed", extra=extra)
