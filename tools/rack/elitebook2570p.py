"""HP EliteBook 2570p (12.5-inch, 2012): delta, open on the desk.

    blender -b --factory-startup -P tools/rack/elitebook2570p.py -- [--render hero,back,left,right,keys,closed]
        [--samples 256] [--scale 1.0] [--out <dir>] [--save] [--gltf <dir>] [--off] [--hinge 118]

HP's QuickSpecs: 305 x 209 x 27 mm at the front, 1.6 kg; the 12.5-inch display at
1366 x 768 (so 276.6 x 155.6 mm lit) behind a black bezel with the webcam over it; a
fixed 9.5 mm optical drive; DisplayPort, VGA, eSATA/USB, USB 3.0, two USB 2.0, Ethernet,
an ExpressCard/34 slot, the SD slot, the headphone and microphone jacks, the dock
connector underneath and the lock slot; the pointing stick with the touchpad. On the
left the power jack, Ethernet and the drive; VGA and the two USB 2.0 ports on the back
(as the reviews have them). The keys are the German ISO layout, island style, black.

Not stated anywhere and estimated from photos: the colours (the lid gunmetal, the palm
rest platinum, the tub black), how the height splits between base (19 mm on 1.5 mm
feet) and lid (8 mm), the key pitch (18.5 mm) and caps (15.5 mm), the touchpad (82 x 44
mm) and its buttons, the corners, what sits where on the right side (the ExpressCard
slot, the jacks, USB 3.0, eSATA/USB, DisplayPort, the lock), the power button and the
speaker grille over the keys, the fingerprint reader, the bezels and the size of the
logo.

Origin: under the middle of the footprint, on the table, the front facing -Y. Node
names: elitebook2570p (the root), base, lid (the hinge: its x turn opens the lid, 90
degrees less the opening angle). Lamps: screen, led_power.
"""
import math
import os
import sys

import bmesh
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
from common import K, D, box, carve, empty, join, obj, soften, sockets, tint  # noqa: E402
from clamshell import (PC_DE_RETURN, Keys, flat_caps, glass_outline, glyphs, lay, lid_shell, loft,  # noqa: E402
                       pc_de, prism, resmooth, rod_x, rounded, rr, screen_quad, sign, standing, swap_yz, word)

import bpy  # noqa: E402

NAME = "elitebook2570p"

W, DEPTH = 305.0, 209.0
FOOT = 1.5
TOP = 19.0
LID = 27.0 - TOP
R = 6.0                        # corners seen from above
FRONT, BACK = -DEPTH / 2, DEPTH / 2
SEAM = TOP - 2.6               # where the platinum top meets the black tub

P = 18.5
CAP = 15.5
GAP = P - CAP
KW = 15 * P
KX0 = -KW / 2
TP = (82.0, 44.0, 2.5)
TP_Y0 = FRONT + 22.0
BTN = 8.5                      # the touchpad's buttons, deep
ROW0 = TP_Y0 + TP[1] + BTN + 13.0
FN_H = 9.8
FN_Y0 = ROW0 + 4 * P + CAP + GAP
KEY_Z = (TOP - 2.0, TOP - 0.4)

HT = LID / 2
LL = DEPTH - HT
PIVOT = (0.0, BACK - HT, TOP + HT)
LIT = (276.6, 155.6)
BEZEL_IN = 1.2                 # the lid's rim round the bezel
BEZEL_Z0 = 5.0
BOTTOM_BEZEL = 24.0
LOGO = 24.0

PORT_Z = 8.6
LIDC, DECK, TUB = "alu_gunmetal", "alu_platinum", "plastic_black"


def outline(d):
    return rounded(-W / 2 + d, W / 2 - d, FRONT + d, BACK - d, R - d, 8, (14, 10))


def keyboard():
    kb = Keys(P, CAP, KX0, ROW0, KEY_Z, slit=0.6, corner=1.2, round_top=0.3)
    for k, row in pc_de().items():
        kb.row(k, row)
    kb.row(0, [(1, word("fn")), (1.25, word("Strg")), (1, sign("⊞", "c", 4.4)), (1, word("Alt")), (5, []),
               (1, word("Alt Gr")), (1, word("Strg"))])
    kb.iso_return((13.5, 1.5), (13.75, 1.25), PC_DE_RETURN)
    kb.arrows(12.0, size=2.6, signs=("◄", "▼", "▲", "►"))
    names = ["esc"] + [f"F{i}" for i in range(1, 13)] + ["Druck", "Einfg", "Entf"]
    w = 15 / len(names)
    for i, n in enumerate(names):
        x0, x1 = kb.x(i * w, w)
        kb.key(x0, x1, FN_Y0, FN_Y0 + FN_H, word(n, "c", 2.5))
    return kb


KB = None


# ------------------------------------------------------------------ base
def build_body(base):
    """The black tub and the platinum top on it, one outline: the bottom rolling in a
    little, the sides straight, the top's rim rounded."""
    tub = [(FOOT + 1.6 * (1 - math.cos(D(a))), 2.0 * (1 - math.sin(D(a)))) for a in (0, 30, 60, 90)]
    tub += [(z, 0.0) for z in (FOOT + 2.4, 5.0, 8.6, 12.2, SEAM - 0.6, SEAM)]
    top = [(z, 0.0) for z in (SEAM, TOP - 1.4)]
    top += [(TOP - 1.2 + 1.2 * math.sin(D(a)), 1.2 * (1 - math.cos(D(a)))) for a in (0, 30, 60, 90)]
    tub_ob = obj("tub", loft([[(x, y, z) for x, y in outline(d)] for z, d in tub]), [TUB], base, smooth=40)
    deck = obj("palmrest", loft([[(x, y, z) for x, y in outline(d)] for z, d in top]), [DECK], base, smooth=40)
    fx0, fx1, fy0, fy1 = KB.extent(margin=2.5)
    carve(deck, fx0, fx1, fy0, fy1, TOP - 2.6, TOP + 1.0)
    # the touchpad's well with its buttons
    w, d, _ = TP
    carve(deck, -w / 2 - 1.0, w / 2 + 1.0, TP_Y0 - BTN - 1.0, TP_Y0 + d + BTN + 1.0, TOP - 1.2, TOP + 1.0)
    return tub_ob, deck


def build_deck(base):
    """The keys, the pointing stick between G, H and B, the touchpad with its buttons,
    the speaker grille and the power button over the keys, the fingerprint reader."""
    KB.set_in(base, TUB, TOP - 0.9, "key_black", "print_white", floor=1.3, skin=1.6)
    # the stick: between G and H, over B
    y = ROW0 + P + CAP + GAP / 2
    obj("stick", soften(C.cyl_z(KX0 + 6.75 * P, y, 3.1, KEY_Z[0], KEY_Z[1] + 0.3, 24), 0.8, 3, axis=2, side=1),
        ["rubber"], base)

    w, d, r = TP
    z = TOP - 1.2
    obj("touchpad-well", box(-w / 2 - 1.0, w / 2 + 1.0, TP_Y0 - BTN - 1.0, TP_Y0 + d + BTN + 1.0, z - 0.2, z + 0.05),
        ["hole"], base)
    obj("touchpad", prism(rr(-w / 2, w / 2, TP_Y0, TP_Y0 + d, r, 4), z - 0.3, z + 0.35), ["plastic_dark"], base)
    buttons = []
    for i in range(3):          # the stick's three, over the pad
        x0 = -w / 2 + i * w / 3
        buttons.append(box(x0 + 0.4, x0 + w / 3 - 0.4, TP_Y0 + d + 0.8, TP_Y0 + d + BTN, z - 0.3, z + 0.45))
    for i in range(2):          # the pad's two, under it
        x0 = -w / 2 + i * w / 2
        buttons.append(box(x0 + 0.4, x0 + w / 2 - 0.4, TP_Y0 - BTN, TP_Y0 - 0.8, z - 0.3, z + 0.45))
    obj("touchpad-buttons", join(*[C.round_corners(b, 0.8, 3, axis=2) for b in buttons]), ["plastic_black"], base)

    # over the keys: the grille across the middle, the power button on the left
    gy0, gy1 = FN_Y0 + FN_H + 3.0, BACK - 9.0
    obj("grille-plate", box(-95.0, 95.0, gy0, gy1, TOP - 0.05, TOP + 0.02), [TUB], base)
    obj("grille", lay(C.hexprints(-92.0, 92.0, gy0 + 1.0, gy1 - 1.0, TOP + 0.03, 0.4, 1.4)), ["hole"], base,
        smooth=0)
    px = -W / 2 + 22.0
    py = (gy0 + gy1) / 2
    obj("power", soften(C.cyl_z(px, py, 3.6, TOP - 0.6, TOP + 0.5, 32), 0.3, 2, axis=2, side=1), ["plastic_black"],
        base)
    obj("power-light", C.cyl_z(px, py, 2.6, TOP + 0.5, TOP + 0.52, 28), ["led_power"], base, smooth=0)
    # the fingerprint reader, right of the pad
    fx = w / 2 + 34.0
    obj("fingerprint", join(tint(box(fx - 7.0, fx + 7.0, TP_Y0 + 10.0, TP_Y0 + 30.0, TOP - 0.3, TOP + 0.2), 0),
                            tint(box(fx - 4.5, fx + 4.5, TP_Y0 + 19.5, TP_Y0 + 20.5, TOP + 0.2, TOP + 0.24), 1)),
        ["plastic_black", "silver"], base)
    obj("badge", glyphs("EliteBook", 3.2, W / 2 - 18.0, FRONT + 12.0, TOP + 0.01, "semi", "RIGHT", res=3),
        ["print_dark"], base, smooth=0)


def drive_face(y0, y1):
    """The optical drive's bezel on the left side, flush: the tray's line, its eject
    button and its light."""
    x = -W / 2
    z0, z1 = PORT_Z - 4.2, PORT_Z + 4.2
    parts = [tint(box(x - 0.05, x + 0.4, y0, y1, z0, z1), 0)]
    parts.append(tint(box(x - 0.08, x + 0.1, y0 + 2.0, y1 - 2.0, PORT_Z - 0.2, PORT_Z + 0.2), 1))
    parts.append(tint(box(x - 0.3, x + 0.2, y0 + 8.0, y0 + 18.0, z0 + 1.2, z0 + 3.0), 0))
    return join(*parts)


def build_sides(base, tub):
    left = [(92.0, K.dc_barrel(od=4.5, pin=0.6, depth=8.0), 9.0), (72.0, K.rj45(latch="down", lights=False), 17.0)]
    right = [(-78.0, K.audio(ring="plastic", proud=0.0), 9.0), (-68.0, K.audio(ring="plastic", proud=0.0), 9.0),
             (-48.0, K.usb_a(gen=3), 13.0), (-28.0, K.esata(), 11.0), (-8.0, K.displayport(), 10.0),
             (88.0, K.kensington(), 4.0)]
    back = [(-60.0, K.dsub("vga", proud=0.15), 8.0), (40.0, K.usb_a(gen=2), 13.0), (60.0, K.usb_a(gen=2), 13.0)]
    placed = []
    for s, facing, ports in ((-1, "-X", left), (1, "+X", right)):
        for y, sock, depth in ports:
            sock = K.place(sock, (s * W / 2, y, PORT_Z), facing)
            c = sock.cut[0]
            x = s * W / 2
            x0, x1 = (x - depth, x + 1.0) if s > 0 else (x - 1.0, x + depth)
            carve(tub, x0, x1, c[0], c[1], c[2], c[3])
            placed.append(sock)
    for x, sock, depth in back:
        sock = K.place(sock, (x, BACK, PORT_Z), "+Y")
        c = sock.cut[0]
        carve(tub, c[0], c[1], BACK - depth, BACK + 1.0, c[2], c[3])
        placed.append(sock)
    # the ExpressCard slot near the front of the right side, its cover in
    ec = K.Socket()
    mouth = K.rrect(36.0, 6.0, 0.8, 3)
    ec.bore(mouth, 0.0, 1.2, "plastic", floor="plastic")
    ec.finish(mouth)
    ec = K.place(ec, (W / 2, FRONT + 30.0, PORT_Z), "+X")
    c = ec.cut[0]
    carve(tub, W / 2 - 1.2, W / 2 + 1.0, c[0], c[1], c[2], c[3])
    placed.append(ec)
    sockets("ports", placed, base, panel=TUB, metal="silver", plastic="plastic_black", blue="port_blue")
    obj("drive", drive_face(-74.0, 54.0), [TUB, "hole"], base)
    # the SD slot in the front edge, the lights beside it
    sd = K.place(K.sd_slot(), (-70.0, FRONT, PORT_Z - 2.0), "-Y")
    c = sd.cut[0]
    carve(tub, c[0], c[1], FRONT - 1.0, FRONT + 7.0, c[2], c[3])
    sockets("sd", [sd], base, panel=TUB, metal="silver", plastic="plastic_black")
    flat_caps(resmooth(tub))


def build_bottom(base):
    feet = [C.round_corners(box(sx * (W / 2 - 40.0) - 14.0, sx * (W / 2 - 40.0) + 14.0, y - 3.0, y + 3.0, 0.0,
                                FOOT + 0.4), 2.9, 4, axis=2)
            for sx in (-1, 1) for y in (FRONT + 14.0, BACK - 16.0)]
    obj("feet", join(*feet), ["rubber"], base)
    vents = [box(30.0 + k * 4.0, 31.8 + k * 4.0, 20.0, 70.0, FOOT - 0.03, FOOT + 0.1) for k in range(14)]
    obj("vents", join(*vents), ["hole"], base, smooth=0)
    bm = join(glyphs("HP EliteBook 2570p", 3.0, 0.0, 2.5, 0.0, "semi"),
              glyphs("Notebook PC   19V  3.42A", 2.0, 0.0, -1.5, 0.0))
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(D(180), 3, "X"), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(-60.0, -40.0, FOOT - 0.04), verts=bm.verts)
    obj("bottom-print", bm, ["print_grey"], base, smooth=0)


# ------------------------------------------------------------------ lid
def build_lid(lid):
    flat_caps(obj("lid-shell", lid_shell(W, LL, HT, R, 1.0, 2.6, 8), [LIDC], lid, smooth=40), axis=1)
    # the hinges at either end, the lid's foot between them
    obj("hinges", join(*[rod_x(s * (W / 2 - 34.0) - 16.0, s * (W / 2 - 34.0) + 16.0, 0.0, 0.0, HT + 0.4, 28)
                         for s in (-1, 1)]), ["zinc_dark"], lid)
    # the bezel, matte, the display behind its opening
    bezel = swap_yz(prism(glass_outline(W, LL, R, BEZEL_IN, BEZEL_Z0, 1.5, 8), -HT - 0.6, -HT + 0.5))
    obj("bezel", bezel, ["plastic_black"], lid, smooth=0)
    s0 = BEZEL_Z0 + BOTTOM_BEZEL
    s1 = s0 + LIT[1]
    y = -HT - 0.3
    obj("panel", box(-LIT[0] / 2 - 1.2, LIT[0] / 2 + 1.2, y - 0.31, y, s0 - 1.2, s1 + 1.2), ["glass_black"], lid)
    obj("screen", screen_quad(-LIT[0] / 2, LIT[0] / 2, s0, s1, y - 0.32), ["screen"], lid, smooth=0)
    cz = (s1 + LL - BEZEL_IN) / 2
    obj("camera", join(tint(C.cyl_y(0.0, cz, 1.6, y - 0.62, y - 0.5, 24), 0),
                       tint(C.cyl_y(0.0, cz, 0.7, y - 0.64, y - 0.5, 16), 1)), ["glass_black", "hole"], lid)
    obj("bezel-print", standing("EliteBook", 3.4, -W / 2 + 32.0, -HT - 0.62, BEZEL_Z0 + BOTTOM_BEZEL / 2, "semi"),
        ["print_grey"], lid, smooth=0)
    C.logo("logo", "hp.svg", lid, (0.0, HT + 0.02, LL / 2 + 6.0), "chrome", height=LOGO, facing="+Y")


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
    tub, _ = build_body(base)
    build_deck(base)
    build_sides(base, tub)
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
    "left": at(None, pts=lambda: region(-W / 2, -W / 2, FRONT, BACK, 0.0, 28.0), az=-90, el=0, ortho=True,
               res=(1600, 500), margin=0.04),
    "right": at(None, pts=lambda: region(W / 2, W / 2, FRONT, BACK, 0.0, 28.0), az=90, el=0, ortho=True,
                res=(1600, 500), margin=0.04),
    "rear": at(None, pts=lambda: region(-W / 2, W / 2, BACK, BACK, 0.0, 28.0), az=180, el=0, ortho=True,
               res=(1600, 400), margin=0.04),
    "closed": at(0, pts=model_points, az=-30, el=28, res=(1600, 1200), lens=50, margin=0.06),
}


if __name__ == "__main__":
    C.run(NAME, build, SHOTS, default="hero,back,keys,left,right,rear,closed", extra=extra)
