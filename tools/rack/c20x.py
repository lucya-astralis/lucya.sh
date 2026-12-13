"""Lenovo ThinkStation C20x (type 4269): backup-01, lying on its side in the rack.

    blender -b --factory-startup -P tools/rack/c20x.py -- [--render front,hero,rear34]
        [--samples 256] [--scale 1.0] [--out <dir>] [--save] [--gltf <dir>] [--off]

The box with softened edges, the honeycomb front, the optical drive and the front I/O;
the side covers' seams, the feet and the covers' thumbscrews. The ports come from
tools/connectors.py.

Lenovo's hardware maintenance manual for the C20/C20x gives 130 mm wide, 427 mm high,
444 mm deep. Lenovo's own drawings of the front were out of reach, so the front follows
the rack photo on the site: a honeycomb bezel, the optical drive standing near the top
on the left (DROP under it, honeycomb over it), beside it a column with FireWire, USB,
microphone, headphone, USB, the power button and its light, and the ThinkStation name
across the lower half. The drive's prints (an LG Super Multi with M-DISC), the 1394 and
the USB tridents over the ports, and the Windows 7 and Intel Xeon badges by the drive
are from the photo too. The back is an estimate: the supply at the top, the board's I/O
under it, a fan, five slot covers.

Built standing up, as Lenovo sells it: origin under the middle of the footprint, the
front facing -Y. In the rack it lies on its right side, top to the right, filling three
units; the rack scene turns it. Node names: c20x (the root). Ports (common.ports):
fw400, usb-front-1 (the lower) and -2, audio-front-1 (the lower) and -2 in front;
usb-rear-1 to -4 (bottom up), LAN1 (the lower) and LAN2, audio-rear-1 to -6 and power
behind. Lamp: led_power.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
from common import (K, bbox, box, carve, cyl_y, cyl_z, empty, hexprints, holes, join, obj, round_corners,  # noqa: E402
                    rrect_y, screw_heads, slab, sockets, text, tint, tube_y)

NAME = "c20x"

W2, H, D2 = 130.0 / 2, 427.0, 444.0 / 2
FRONT, BACK = -D2, D2
BEZEL = 8.0                   # the plastic front's depth
DROP = 25.0                   # how far the drive and the I/O column sit under the top
ODD = (-60.0, -17.7, 268.0 - DROP, 416.0 - DROP)        # a half-height drive, standing
IO = (-16.0, 6.0, 268.0 - DROP, 416.0 - DROP)
COL = -5.0                    # the I/O column's axis
NAME_Z = 201.0 - DROP         # the ThinkStation name's baseline


# ------------------------------------------------------------------ body
def build_body(root):
    """The case, solid, and the bezel, open behind the I/O column; returns the case."""
    case = obj("case", bbox(-W2, W2, FRONT + BEZEL, BACK, 0.0, H, 1.6, 3), ["paint_black"], root)
    # the side cover's front edge, a dark gap on each side behind the bezel, and the
    # feet it stands on
    obj("cover-seams", join(*[box(sx * W2 - 0.2, sx * W2 + 0.2, FRONT + BEZEL + 14.0, FRONT + BEZEL + 14.8,
                                  3.0, H - 3.0) for sx in (-1, 1)]), ["hole"], root)
    obj("feet", join(*[cyl_z(sx * 44.0, sy * 190.0, 7.0, -2.5, 0.2, 24) for sx in (-1, 1) for sy in (-1, 1)]),
        ["rubber"], root)
    y = FRONT
    fields = [(-60.0, 60.0, 6.0, NAME_Z - 6.0), (-60.0, 60.0, NAME_Z + 13.0, ODD[2] - 6.0),
              (8.0, 60.0, ODD[2] - 6.0, 421.0), (-60.0, 8.0, ODD[3] + 6.0, 421.0)]
    cells = [hexprints(*f, y - 0.03, 3.8, 8.4) for f in fields]
    x0, x1, z0, z1 = IO
    front = round_corners(slab(-W2, W2, 0.0, H, y, y + BEZEL, [(x0 + 1.0, x1 - 1.0, z0 + 1.0, z1 - 1.0)], 0, 0, 1),
                          3.0, 3)
    obj("bezel", join(tint(front, 0), *[tint(c, 1) for c in cells]), ["plastic_black", "hole"], root)
    C.logo("name", "thinkstation.svg", root, (0.0, y - 0.05, NAME_Z + 3.5), "print_white", width=48.0,
           colours={"#d30000": "print_red"})
    return case


def build_drive(root):
    """The optical drive, standing: its bezel, the tray's seam and the eject button, and
    what is printed on the tray."""
    x0, x1, z0, z1 = ODD
    y = FRONT
    obj("optical", join(tint(slab(x0 - 0.6, x1 + 0.6, z0 - 0.6, z1 + 0.6, y - 0.05, y + 0.6,
                                  [(x0, x1, z0, z1)], 0), 0),
                        tint(rrect_y(x0, x1, z0, z1, 0.8, y - 0.6, y + 2.0, 2), 1),
                        tint(box(x1 - 9.6, x1 - 9.0, y - 0.65, y - 0.6, z0 + 6.0, z1 - 22.0), 0),
                        tint(rrect_y(x1 - 7.5, x1 - 3.0, z1 - 20.0, z1 - 8.0, 0.8, y - 1.0, y - 0.6, 2), 2)),
        ["hole", "plastic_gloss", "plastic_dark"], root)
    # the tray's prints, as the photo shows them with the case on its side: M-DISC, LG,
    # super multi along it, so each turned a quarter to read up the standing drive (up
    # as read is -x, right is +z)
    mid, yp, ink = -43.0, y - 0.62, "print_white"
    C.logo("odd-mdisc-m", "m-disc.svg", root, (mid, yp, z0 + 22.0), ink, only=(0,), height=5.2, spin=90,
           align="RIGHT")
    C.logo("odd-mdisc-disc", "m-disc.svg", root, (mid + 2.6, yp, z0 + 23.2), ink, only=(1, 2, 3, 4), height=2.7,
           spin=90, align="LEFT", valign="BOTTOM")
    C.logo("odd-maker", "lg.svg", root, (mid, yp, z0 + 62.0), ink, height=5.6, spin=90,
           colours={"#ffffff": "plastic_gloss"})
    for k, word in enumerate(("super", "multi")):
        text(f"odd-multi-{k + 1}", word, 3.0, root, (mid - 0.2 + k * 2.9, yp, z1 - 40.0), ink, align="LEFT",
             spin=90)


def build_io(root):
    """The front I/O column, bottom to top: FireWire, USB, microphone, headphone, USB,
    the power button and its light."""
    x0, x1, z0, z1 = IO
    y = FRONT - 0.3
    # shallow enough to end before the case, 8 mm behind the bezel's face
    ports = [K.place(K.firewire400(depth=7.0), (COL, y, 281.1 - DROP)),
             K.place(K.usb_a(gen=2, depth=7.5), (COL, y, 300.0 - DROP)),
             K.place(K.audio(ring="metal", proud=0.4, depth=7.0), (COL, y, 317.4 - DROP)),
             K.place(K.audio(ring="metal", proud=0.4, depth=7.0), (COL, y, 328.8 - DROP)),
             K.place(K.usb_a(gen=2, depth=7.5), (COL, y, 351.0 - DROP))]
    parts = [tint(round_corners(slab(x0, x1, z0, z1, y, FRONT + 1.0, holes(ports), 0), 1.5, 2), 0),
             tint(tube_y(COL, 378.5 - DROP, 9.0, 8.0, y - 0.8, y, 48), 1),
             tint(cyl_y(COL, 378.5 - DROP, 8.0, y - 0.5, y, 48), 2)]
    obj("front-io", join(*parts), ["plastic_dark", "zinc_dark", "plastic_black"], root)
    sockets("front-ports", ports, root, panel="plastic_dark", metal="zinc_dark")
    C.ports(ports, ["fw400", "usb-front-1", "audio-front-1", "audio-front-2", "usb-front-2"], root)
    obj("power-light", box(COL - 2.0, COL + 2.0, y - 0.3, y, 400.0 - DROP, 404.0 - DROP), ["led_power"], root)
    # over each port as read: 1394, and the USB trident
    text("io-1394", "1394", 2.2, root, (COL - 6.6, y - 0.02, 281.1 - DROP), "print_white", spin=90)
    for k, z in enumerate((300.0, 351.0)):
        C.logo(f"io-usb-{k + 1}", "usb.svg", root, (COL - 8.0, y - 0.02, z - DROP), "print_white", width=5.2,
               spin=90)


def build_badges(root):
    """The case badges by the drive, stuck on for a tower and so lying across the bezel
    with the case on its side, where they read upright: Windows 7, its flag over the name
    on black; and Intel Xeon on blue, inside on a light band. As read, up is -x and right
    is +z; each badge's middle is (x, z)."""
    y = FRONT
    x, z = -42.0, 226.0
    obj("badge-windows", rrect_y(x - 10.0, x + 10.0, z - 7.5, z + 7.5, 1.6, y - 0.22, y, 4), ["plastic_gloss"], root)
    C.logo("badge-windows-flag", "windows-flag.svg", root, (x - 2.8, y - 0.23, z), "print_white", height=8.4, spin=90,
           colours={"#f86830": "vinyl_red", "#90c200": "vinyl_green", "#00b3f1": "vinyl_sky",
                    "#ffc200": "vinyl_amber"})
    text("badge-windows-name", "Windows 7", 2.3, root, (x + 6.9, y - 0.23, z), "print_white", spin=90)
    x = -16.5
    obj("badge-xeon", join(tint(rrect_y(x - 11.0, x + 11.0, z - 8.0, z + 8.0, 1.6, y - 0.22, y, 4), 0),
                           tint(box(x + 3.4, x + 9.8, y - 0.235, y - 0.2, z - 8.0, z + 8.0), 1)),
        ["badge_blue", "vinyl_sky"], root)
    C.logo("badge-xeon-intel", "intel-inside.svg", root, (x - 5.4, y - 0.24, z), "print_white", width=12.5,
           only=range(8), spin=90)
    text("badge-xeon-name", "Xeon", 4.2, root, (x + 1.6, y - 0.24, z), "print_white", spin=90)
    C.logo("badge-xeon-inside", "intel-inside.svg", root, (x + 6.6, y - 0.25, z), "badge_navy", width=8.0,
           only=range(8, 15), spin=90)


# ------------------------------------------------------------------ back (an estimate)
def build_back(root, case):
    y = BACK
    psu = (-60.0, 60.0, 338.0, 420.0)
    shield = (-58.0, -14.0, 222.0, 330.0)
    slots = [(-58.0, 58.0, 62.0 + k * 26.0, 80.0 + k * 26.0) for k in range(5)]
    # the board's ports through its shield: four USB, two network jacks, six audio jacks;
    # the supply's inlet; each in a pocket cut into the case behind it
    back = dict(facing="+Y")
    ys = y + 0.4
    ports = [K.place(K.usb_a(gen=2), (-45.4, ys, 234.9 + k * 10.0), **back) for k in range(4)]
    ports += [K.place(K.rj45(latch="down"), (-44.0, ys, z), **back) for z in (282.5, 299.5)]
    ports += [K.place(K.audio(), (x, ys, z), **back) for z in (312.0, 320.0) for x in (-48.0, -38.0, -28.0)]
    inlet = K.place(K.iec_c14(), (38.0, y + 0.6, 379.0), **back)
    carve(case, shield[0] + 1.0, shield[1] - 1.0, y - 18.0, y + 0.5, shield[2] + 1.0, shield[3] - 1.0)
    ix0, ix1, iz0, iz1 = inlet.cut[0]
    carve(case, ix0, ix1, y - 13.0, y + 0.5, iz0, iz1)
    parts = [tint(slab(*psu[:2], *psu[2:], y, y + 0.6, inlet.cut, 0, 0, 2), 0),
             tint(slab(*shield[:2], *shield[2:], y, ys, holes(ports), 1), 1)]
    parts += [tint(box(*s[:2], y, y + 0.5, *s[2:]), 1) for s in slots]
    parts += [tint(hexprints(s[0] + 6.0, s[1] - 10.0, s[2] + 3.0, s[3] - 3.0, y + 0.52, 1.0, 2.6, 1), 2) for s in slots]
    fan = (22.0, 276.0)
    parts.append(tint(hexprints(fan[0] - 32.0, fan[0] + 32.0, fan[1] - 46.0, fan[1] + 46.0, y + 0.03, 2.6, 6.0, 1), 2))
    # the supply: its fan guard and inlet
    for r0, r1 in ((30.0, 28.2), (20.0, 18.6), (10.0, 8.6)):
        parts.append(tint(tube_y(-22.0, 379.0, r0, r1, y + 0.6, y + 1.2, 48), 3))
    parts.append(tint(cyl_y(-22.0, 379.0, 30.0, y + 0.6, y + 0.62, 48), 2))
    obj("back", join(*parts), ["psu", "zinc", "hole", "zinc_dark"], root)
    # the thumbscrews that hold the side cover, at the back's top corner
    screw_heads("cover-screws", [(60.5, y, z) for z in (300.0, 250.0)], root, facing="+Y", r=3.8, h=3.0,
                material="zinc_dark")
    sockets("back-ports", ports, root)
    sockets("power-inlet", [inlet], root, panel="psu")
    C.ports(ports, ["usb-rear-1", "usb-rear-2", "usb-rear-3", "usb-rear-4", "LAN1", "LAN2"]
            + [f"audio-rear-{k}" for k in range(1, 7)], root)
    C.ports([inlet], ["power"], root)


# ------------------------------------------------------------------ build, look, keep
def build(args):
    root = empty(NAME)
    case = build_body(root)
    build_drive(root)
    build_io(root)
    build_badges(root)
    build_back(root, case)
    C.studio(centre=(0, 0, 0.21), strength=1.2)
    return root


region, model_points = C.region, C.model_points

SHOTS = {
    "front": lambda: dict(pts=region(-W2, W2, FRONT, FRONT, 0, H), az=0, el=0, ortho=True,
                          res=(500, 1500), margin=0.03),
    "hero": lambda: dict(pts=model_points(), az=-36, el=16, res=(1200, 1400), lens=50, margin=0.05),
    "rear34": lambda: dict(pts=model_points(), az=150, el=16, res=(1200, 1400), lens=50, margin=0.05),
}


if __name__ == "__main__":
    C.run(NAME, build, SHOTS, default="front,hero,rear34")
