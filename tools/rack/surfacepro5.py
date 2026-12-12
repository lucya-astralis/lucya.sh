"""Microsoft Surface Pro (5th generation, 2017) as a tablet, standing on its kickstand.

    blender -b --factory-startup -P tools/rack/surfacepro5.py -- [--render hero,back,side]
        [--samples 256] [--scale 1.0] [--out <dir>] [--save] [--gltf <dir>] [--off]

292 x 201 x 8.5 mm in magnesium, the 12.3-inch 3:2 display (260 x 173 mm) under glass
that runs to the edges, the cameras over it. On the right edge, from the top: Mini
DisplayPort, USB 3.0, the Surface Connect port; the headset jack high on the left; power
and volume on the top edge, left; the vent round the top and the upper sides. The
kickstand is the lower back up to its hinge (HINGE, an estimate), the logo on it; no
Type Cover.

It leans back LEAN on the bottom edge of its back, the kickstand opened until its foot
meets the table: built upright about that edge, then tipped. Origin: under the middle
of that edge, on the table. Node names: surfacepro5 (the root), tablet (tipped),
kickstand (its child, turned about the hinge). Lamp: screen.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
from common import K, D, box, carve, cyl_y, empty, join, obj, rrect_y, sockets, tint  # noqa: E402

NAME = "surfacepro5"

W2, H, T = 292.0 / 2, 201.0, 8.5
R = 4.0                        # the corners, seen from the front
GLASS = 0.6
SCREEN = (260.1 / 2, (H - 173.4) / 2, (H + 173.4) / 2)
HINGE = 125.0                  # the kickstand's hinge, above the bottom edge
LEAN = 22.0                    # degrees back from upright
MID = -T / 2 + 0.3             # the side ports' axis, behind the glass


def kick_angle():
    """How far the kickstand opens for the tablet to lean LEAN: its outer foot on the
    table, found by halving."""
    t, length = D(LEAN), HINGE - 0.5

    def foot(b):
        lows = []
        for yk in (0.0, 1.0):
            y = yk * math.cos(b) + length * math.sin(b)
            z = HINGE + yk * math.sin(b) - length * math.cos(b)
            lows.append(-y * math.sin(t) + z * math.cos(t))
        return min(lows)
    lo, hi = 0.0, D(90)
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if foot(mid) > 0 else (mid, hi)
    return (lo + hi) / 2


def pro5_ports():
    """The right edge from the top: Mini DisplayPort, USB 3.0, Surface Connect; with how
    deep each is cut."""
    connect = K.Socket()
    slot = K.rrect(11.0, 2.4, 1.2, 4)
    connect.bore(slot, 0.0, 3.0, "metal", floor="dark")
    connect.box(-4.5, 4.5, 2.6, 3.0, -0.35, 0.35, "gold")
    connect.finish(slot)
    return [(K.mini_dp(depth=6.0), 118.0, 7.0), (K.usb_a(gen=3, depth=10.0), 93.0, 11.0), (connect, 52.0, 4.0)]


def build_tablet(tablet, right=None):
    """Built upright: the back's face on y = 0, its bottom edge on the x axis. right:
    the ports down the right edge, (socket, height, depth cut), the Pro 5's if None."""
    body = obj("body", join(tint(C.soften(rrect_y(-W2, W2, 0.0, H, R, -T + GLASS, 0.0, 4), 1.8, 3), 0),
                            tint(rrect_y(-W2, W2, 0.0, H, R, -T, -T + GLASS, 4), 1)),
               ["magnesium", "glass_black"], tablet)
    hw, z0, z1 = SCREEN
    obj("screen", box(-hw, hw, -T - 0.02, -T, z0, z1), ["screen"], tablet)
    obj("cameras", join(cyl_y(0.0, H - 6.5, 1.3, -T - 0.03, -T, 20), cyl_y(-9.0, H - 6.5, 0.9, -T - 0.03, -T, 16),
                        cyl_y(9.0, H - 6.5, 0.9, -T - 0.03, -T, 16)), ["hole"], tablet)
    obj("rear-camera", join(tint(cyl_y(127.0, H - 9.0, 2.6, 0.0, 0.3, 24), 0),
                            tint(cyl_y(127.0, H - 9.0, 1.6, 0.3, 0.32, 20), 1)), ["glass_black", "hole"], tablet)

    # the vent: a dark slit just behind the glass, along the top and down the sides
    vent = [box(-W2 + 6.0, W2 - 6.0, -6.0, -4.8, H - 0.02, H + 0.02)]
    vent += [box(sx * W2 - 0.02, sx * W2 + 0.02, -6.0, -4.8, 125.0, H - 6.0) for sx in (-1, 1)]
    obj("vent", join(*vent), ["hole"], tablet)
    obj("buttons", join(box(-113.0, -103.0, -5.6, -3.2, H, H + 0.5), box(-95.0, -73.0, -5.6, -3.2, H, H + 0.5)),
        ["magnesium"], tablet)

    # the ports: right edge, from the top, then the headset jack on the left
    ports = []
    for sock, z, depth in right or pro5_ports():
        sock = K.place(sock, (W2, MID, z), facing="+X", spin=90)
        c = sock.cut[0]
        carve(body, W2 - depth, W2 + 1.0, c[0], c[1], c[2], c[3])
        ports.append(sock)
    jack = K.place(K.audio(ring="plastic", proud=0.0, depth=7.0), (-W2, MID, 170.0), "-X")
    c = jack.cut[0]
    carve(body, -W2 - 1.0, -W2 + 8.0, c[0], c[1], c[2], c[3])
    sockets("ports", ports + [jack], tablet, panel="magnesium")


def build_kickstand(tablet, angle):
    """The kickstand, built with its hinge at the origin: the lower back, the logo in its
    middle."""
    length = HINGE - 0.5
    parts = [tint(C.soften(rrect_y(-W2 + 0.5, W2 - 0.5, -length, 0.0, R - 0.5, 0.0, 1.0, 4), 0.5, 2), 0)]
    for dx in (-1, 1):
        for dz in (-1, 1):
            cx, cz = dx * 3.9, -length / 2 + dz * 3.9
            parts.append(tint(box(cx - 3.5, cx + 3.5, 1.0, 1.04, cz - 3.5, cz + 3.5), 1))
    obj("kickstand", join(*parts), ["magnesium", "chrome"], tablet, loc=(0, 0, HINGE), rot=(angle, 0, 0))


def build(args):
    root = empty(NAME)
    tablet = empty("tablet", root)
    tablet.rotation_euler = (-D(LEAN), 0, 0)
    build_tablet(tablet)
    build_kickstand(tablet, kick_angle())
    C.studio(centre=(0, 0.05, 0.1), spread=0.6)
    return root


region, model_points = C.region, C.model_points

SHOTS = {
    "hero": lambda: dict(pts=model_points(), az=-30, el=14, res=(1600, 1200), lens=50, margin=0.06),
    "back": lambda: dict(pts=model_points(), az=150, el=14, res=(1600, 1200), lens=50, margin=0.06),
    "side": lambda: dict(pts=model_points(), az=90, el=0, ortho=True, res=(1200, 1200), margin=0.06),
}


if __name__ == "__main__":
    C.run(NAME, build, SHOTS, default="hero,back,side")
