"""Apple iMac (21.5-inch, Mid 2011), model A1311: orcus, on its stand.

    blender -b --factory-startup -P tools/rack/a1311.py -- [--render hero,front,back,left,right,ports]
        [--samples 256] [--scale 1.0] [--out <dir>] [--save] [--gltf <dir>] [--off]

Apple's Tech Specs for the iMac (21.5-inch, Mid 2011): 450 mm high with the stand,
528 mm wide, 185 mm deep with it; the display 1920 x 1080 at 21.5 inches (so 476.6 x
268.1 mm lit) under glass that runs to the aluminium rim, black round it, the FaceTime
HD camera over it; the aluminium chin under the glass with the apple in black; on the
back, low on the right as you face it, the headphone and the audio in, four USB 2.0,
FireWire 800, Thunderbolt, Gigabit Ethernet; the power inlet low in the middle; the
SDXC slot and the SuperDrive's slot down the right edge; the power button low on the
back's left; the stand a bent aluminium sheet with a hole for the cables.

Not stated anywhere and estimated from photos: the chin (64 mm) and the black border
round the display, the body's depth (18 mm of straight rim, the back swelling to 50 mm
in its middle) and its corners, the stand (175 mm wide, 4.5 mm thick, its bend), where
on the back the ports sit, and the apples' sizes.

Origin: on the table under the middle of the glass's bottom edge, the front facing -Y.
Node names: a1311 (the root). Lamp: screen.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
from common import K, D, box, carve, empty, join, obj, sockets, tint  # noqa: E402
from clamshell import arc, flat_caps, loft, move, prism, resmooth, rounded, screen_quad, swap_yz, turn_x  # noqa: E402

NAME = "a1311"

W = 528.0
TOP = 450.0
CHIN = 64.0
LIT = (476.6, 268.1)
BORDER = 24.0                  # black glass round the lit area, top and bottom
RIM = 1.6                      # the aluminium round the glass
GLASS_Z0 = TOP - RIM - BORDER * 2 - LIT[1]
Z0 = GLASS_Z0 - CHIN           # the body's bottom edge over the table
R = 18.0                       # corners seen from the front
STAND_W = 175.0
STAND_T = 4.5
STAND_D = 185.0 - 2.0          # from the glass to the bend's back (Apple: 185 deep in all)
STAND_LEAN = 30.5              # the neck, forward from upright: it meets the back ~190 over its edge


def ring(d, y):
    """The body's outline seen from the front, drawn in by d, at depth y: (x, y, z)."""
    h = (TOP - Z0) / 2 - d
    r = min(R + 0.55 * d, h - 4.0)
    pts = rounded(-W / 2 + d, W / 2 - d, Z0 + d, TOP - d, r, 10, (12, 8))
    return [(x, y, z) for x, z in pts]


RIM_D, BACK_D, SWELL = 17.5, 50.0, 140.0   # the rim's depth, the back's, how far in it swells


def back_y(d):
    """How deep the back is where it is drawn in by d: a quarter ellipse from the rim
    straight back to the flat middle."""
    t = min(1.0, d / SWELL)
    return RIM_D + (BACK_D - RIM_D) * math.sqrt(1 - (1 - t) ** 2)


# the body from the front back: (depth, inset): the front's rounded rim, the straight
# rim round the sides, then the back swelling out to its flat middle
PROFILE = [(0.0, 1.4), (0.2, 0.6), (0.7, 0.15), (1.4, 0.0), (9.0, 0.0), (RIM_D, 0.0)]
PROFILE += [(back_y(SWELL * (1 - math.cos(D(a)))), SWELL * (1 - math.cos(D(a)))) for a in range(6, 91, 6)]


def build_body(root):
    rings = [ring(d, y) for y, d in PROFILE]
    body = obj("body", loft(rings), ["alu"], root, smooth=35)

    # the glass over the upper part, the lit area behind it, the camera
    gx, gz1, gz0 = W / 2 - RIM, TOP - RIM, GLASS_Z0
    rt = R - RIM
    pts = arc(gx - rt, gz1 - rt, rt, 0, 90, 10) + arc(-gx + rt, gz1 - rt, rt, 90, 180, 10)
    pts += [(-gx, gz0), (gx, gz0)]
    obj("glass", swap_yz(prism(pts, -0.35, 0.2)), ["glass_black"], root, smooth=0)
    s0 = GLASS_Z0 + BORDER
    # the picture a little proud of the glass, so the page's depth buffer keeps them apart
    obj("screen", screen_quad(-LIT[0] / 2, LIT[0] / 2, s0, s0 + LIT[1], -0.6), ["screen"], root, smooth=0)
    cz = TOP - RIM - BORDER / 2
    obj("camera", join(tint(C.cyl_y(0.0, cz, 1.6, -0.6, -0.2, 24), 0), tint(C.cyl_y(0.0, cz, 0.7, -0.62, -0.2, 16), 1)),
        ["glass_black", "hole"], root)
    # the apple on the chin, black
    C.logo("chin-logo", "apple.svg", root, (0.0, -0.02, Z0 + CHIN / 2 + 1.0), "plastic_gloss", height=24.0,
           facing="-Y")
    return body


def build_back(root, body):
    """The ports' panel low on the right of the back as you face the front, the power
    inlet, the power button, the slots down the right edge, the apple."""
    # the ports sit in a shallow bay with a flat floor, cut into the swelling back
    x0, x1, z0, z1 = 118.0, 234.0, Z0 + 26.0, Z0 + 43.0
    py = back_y(z0 - Z0) - 0.4
    carve(body, x0, x1, py, py + 30.0, z0, z1)
    zc = (z0 + z1) / 2
    ports = [(126.0, K.rj45(lights=False)), (142.0, K.mini_dp()), (155.0, K.firewire800()),
             (168.0, K.usb_a(gen=2)), (182.0, K.usb_a(gen=2)), (196.0, K.usb_a(gen=2)), (210.0, K.usb_a(gen=2)),
             (221.0, K.audio(ring="plastic", proud=0.0)), (228.5, K.audio(ring="plastic", proud=0.0))]
    placed = []
    for x, sock in ports:
        sock = K.place(sock, (x, py, zc), "+Y")
        c = sock.cut[0]
        carve(body, c[0], c[1], py - 17.0, py + 1.0, c[2], c[3])
        placed.append(sock)
    placed.append(K.place(K.iec_c8(), (0.0, back_y(40.0) + 0.3, Z0 + 40.0), "+Y"))
    sockets("ports", placed, root, panel="alu", metal="silver", plastic="plastic_black")
    obj("power-button", C.cyl_y(-W / 2 + 46.0, Z0 + 40.0, 5.5, back_y(40.0) - 1.0, back_y(40.0) + 0.6, 32),
        ["alu"], root)
    # down the right edge: the SDXC slot low, the SuperDrive's slot high
    sd = K.place(K.sd_slot(), (W / 2, 9.0, Z0 + 40.0), "+X", spin=90)
    c = sd.cut[0]
    carve(body, W / 2 - 7.0, W / 2 + 1.0, c[0], c[1], c[2], c[3])
    sockets("sd", [sd], root, panel="alu", metal="silver", plastic="plastic_black")
    obj("drive-slot", box(W / 2 - 0.3, W / 2 + 0.05, 7.8, 10.2, Z0 + 150.0, Z0 + 280.0), ["hole"], root)
    flat_caps(resmooth(body, 35), axis=1)
    C.logo("back-logo", "apple.svg", root, (0.0, PROFILE[-1][0] + 0.05, Z0 + 255.0), "chrome", height=62.0,
           facing="+Y")


def build_stand(root):
    """A sheet of aluminium STAND_W wide: the foot on the table, a bend, the neck leaning
    forward up to the back; the hole for the cables low in the neck."""
    rb = 34.0 - STAND_T / 2
    cy = STAND_D - 34.0
    path = [(y, STAND_T / 2) for y in (14.0, 60.0, 110.0, cy)]
    for k in range(1, 17):
        a = D(-90 + (90 + STAND_LEAN) * k / 16)
        path.append((cy + rb * math.cos(a), 34.0 + rb * math.sin(a)))
    ey, ez = path[-1]
    top = ez + (ey - BACK_D - STAND_T / 2) / math.tan(D(STAND_LEAN))
    n = 6
    for k in range(1, n + 1):
        z = ez + (top - ez) * k / n
        path.append((ey - (z - ez) * math.tan(D(STAND_LEAN)), z))
    rings = []
    for i, (y, z) in enumerate(path):
        a = path[max(0, i - 1)]
        b = path[min(len(path) - 1, i + 1)]
        ty, tz = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(ty, tz) or 1.0
        ny, nz = -tz / ln, ty / ln
        h = STAND_T / 2
        rings.append([(sx * STAND_W / 2, y + sy * ny * h, z + sy * nz * h)
                      for sx, sy in ((1, -1), (1, 1), (-1, 1), (-1, -1))])
    obj("stand", loft(rings), ["alu"], root, smooth=30)
    # the cable hole, a dark oval through the neck
    hy, hz = path[len(path) - n + 1]
    hole = C.cyl_y(0.0, 0.0, 1.0, -1.0, 1.0, 40)
    for v in hole.verts:
        x, yy, zz = v.co
        v.co = (x * 22.0, yy * 3.2, zz * 14.0)
    turn_x(hole, -STAND_LEAN)
    move(hole, 0.0, hy, hz + 6.0)
    obj("stand-hole", hole, ["hole"], root)
    obj("stand-feet", box(-STAND_W / 2 + 10.0, STAND_W / 2 - 10.0, 20.0, 140.0, -0.2, 0.05), ["rubber"], root)


def build(args):
    root = empty(NAME)
    body = build_body(root)
    build_back(root, body)
    build_stand(root)
    C.studio(centre=(0, 0.05, 0.25), spread=1.2)
    return root


region, model_points = C.region, C.model_points

SHOTS = {
    "hero": lambda: dict(pts=model_points(), az=-28, el=10, res=(1400, 1400), lens=50, margin=0.06),
    "front": lambda: dict(pts=model_points(), az=0, el=4, res=(1400, 1400), lens=50, margin=0.06),
    "back": lambda: dict(pts=model_points(), az=150, el=10, res=(1400, 1400), lens=50, margin=0.06),
    "left": lambda: dict(pts=model_points(), az=-90, el=0, ortho=True, res=(1000, 1400), margin=0.06),
    "right": lambda: dict(pts=model_points(), az=90, el=0, ortho=True, res=(1000, 1400), margin=0.06),
    "ports": lambda: dict(pts=region(110.0, 240.0, 30.0, 45.0, Z0 + 20.0, Z0 + 50.0), az=180, el=6, res=(1600, 600),
                          lens=50, margin=0.04),
}


if __name__ == "__main__":
    C.run(NAME, build, SHOTS, default="hero,front,back,right,ports")
