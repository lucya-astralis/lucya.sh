"""Fujitsu PRIMERGY RX1330 M1 with ten 2.5-inch hot-plug bays.

    blender -b --factory-startup -P tools/rack/rx1330m1.py -- [--render front,hero,rear,rear34]
        [--samples 256] [--scale 1.0] [--out <dir>] [--save] [--gltf <dir>] [--off]

The box, the bays, the rack ears with the control panel, the ports and the supply; on
the cover its seam, the green touch points, the label, and the rail pins on the sides.
The ports come from tools/connectors.py.

Fujitsu's data sheet: 42.8 mm high, 435.4 mm wide (482.6 over the ears), 572 mm deep;
the ten-bay base unit has one USB 2.0 port in front and no front VGA or optical drive,
and behind two USB 3.0, two USB 2.0, serial, VGA, two Gbit LAN and the iRMC's own port,
three low profile slots and a hot-plug supply. Its rear photo is what the back is read
off (1.63 mm a pixel across, 1.6 up); the second supply's bay is blanked. The RX1330
M2's operating manual shows the ten-bay variant's control panel on the right rack ear
(fig. 8): the USB port on end, the power and ID buttons, the CSS, error and drive lights,
the reset and NMI pinholes; the drives in two rows of five, their green release tabs at
the right. The left ear is taken to carry the badge and its green cap, as the M1's
right ear does in the other variants; how far the ears stand ahead of the drives is
estimated.

Origin: the bottom of its unit, centred, on the plane where the ears meet the rack posts;
the front faces -Y. Node names: rx1330m1 (the root), bay-0 to bay-9 (top row left to
right, then the bottom row), psu-1. Ports (common.ports): usb-front; usb-rear-1 and -2
(USB 3.0), -3 and -4, serial, vga, iRMC, LAN1 and LAN2 (left to right from behind; which
jack is the iRMC's is an estimate), and the supply's inlet, power. Lamps: led_drive,
led_fault, led_power, led_id, led_link, led_activity, led_psu.
"""
import os
import sys

import bmesh

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
from common import (K, box, carve, cyl_y, empty, hexprints, holes, inst, join, obj, round_corners,  # noqa: E402
                    rrect_y, slab, sockets, text, tint, tube_y)

NAME = "rx1330m1"

FLANGE = 2.0
FRONT = -(FLANGE + 9.0)       # the drives' faces (an estimate)
EAR_Y = FRONT - 15.0          # the ear blocks stand this far ahead of them (an estimate)
REACH = EAR_Y + 572.0         # the supply's handle: the data sheet's depth
BACK = REACH - 6.0            # the back panel
W2 = 435.4 / 2
EAR_X = 482.6 / 2
Z0, Z1 = 0.825, 43.625        # 42.8 mm, centred in its unit

BAYS = (-W2 + 1.5, W2 - 1.5, Z0 + 1.0, Z1 - 4.6)        # two rows of five
PITCH = (BAYS[1] - BAYS[0]) / 5
ROW = (BAYS[3] - BAYS[2]) / 2


def bx(px):
    """x on the back from the data sheet's photo (body 18..285 px); seen from behind,
    its left is our +x."""
    return -(px - 151.5) * 1.63


def bz(py):
    return Z0 + (86.5 - py) * 1.6


def tri(xc, zb, w, h, y):
    """A flat triangle, point up, facing -Y."""
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in ((xc - w / 2, y, zb), (xc + w / 2, y, zb), (xc, y, zb + h))]
    bm.faces.new(vs)
    return bm


# ------------------------------------------------------------------ chassis
def build_chassis(root):
    obj("cover", join(tint(C.shell(-W2, W2, FRONT + 6.0, BACK, Z0, Z1, 1.0, 1.4), 0),
                      tint(box(-60.0, -20.0, FRONT + 14.0, FRONT + 18.0, Z1, Z1 + 0.1), 1)),
        ["zinc", "green_touch"], root)
    obj("inside", box(-W2 + 1.05, W2 - 1.05, FRONT + 14.0, BACK - 30.0, Z0 + 1.05, Z1 - 1.05), ["hole"], root)
    # the cover slides back: its front edge behind the fans, the green touch points to
    # push it by, the label by the back, the rail pins
    seam = FRONT + 128.0
    obj("cover-seam", box(-W2 + 1.2, W2 - 1.2, seam - 0.5, seam + 0.5, Z1 - 0.2, Z1 + 0.02), ["hole"], root)
    obj("cover-push", join(*[C.bbox(x - 18.0, x + 18.0, seam + 10.0, seam + 26.0, Z1 - 0.1, Z1 + 0.5, 1.2)
                             for x in (-120.0, 120.0)]), ["green_touch"], root)
    C.label("cover-label", -170.0, -60.0, BACK - 110.0, BACK - 50.0, Z1, root, seed=1330,
            mark=("fujitsu.svg", dict(material="print_red")), title="PRIMERGY RX1330 M1",
            lines=("100-240V~ 50/60Hz 4.0-2.0A",), signs=("ce.svg", "weee.svg"))
    for side in (-1, 1):
        C.side_studs(f"rail-pins-{'left' if side < 0 else 'right'}", side * W2,
                     [(FRONT + 50.0, 22.2), (FRONT + 290.0, 22.2), (FRONT + 520.0, 22.2)], root)


def ear_block(x0, x1):
    return round_corners(box(x0, x1, EAR_Y, -FLANGE, Z0, Z1), 1.5, 3, axis=2)


def build_ears(root):
    """The left ear: the badge under a green cap. The right: the control panel."""
    # left
    x0, x1 = -EAR_X, -W2
    parts = [tint(ear_block(x0, x1), 0),
             tint(round_corners(box(x0 - 0.2, x1 + 0.2, EAR_Y - 0.2, EAR_Y + 9.0, Z1 - 6.0, Z1 + 0.2),
                                1.5, 3, axis=2), 1),
             tint(rrect_y(x0 + 1.6, x1 - 1.6, Z0 + 4.0, Z0 + 12.0, 0.8, EAR_Y - 0.3, EAR_Y + 0.1, 2), 2),
             tint(box(x0, x1 + 0.5, -FLANGE, 0.0, Z0, Z1), 3)]
    obj("ear-left", join(*parts), ["plastic_black", "green_touch", "silver", "zinc"], root)
    C.logo("badge", "fujitsu.svg", root, ((x0 + x1) / 2, EAR_Y - 0.32, Z0 + 8.0), "print_red",
           width=min(abs(x1 - x0) - 5.0, 12.5))

    # right: the USB port on end, power and ID, the lights, the pinholes
    x0, x1 = W2, EAR_X

    def u(f):
        return x0 + f * (x1 - x0)

    def v(f):
        return Z1 - f * (Z1 - Z0)
    usb = K.place(K.usb_a(gen=2), (u(0.24), EAR_Y, v(0.43)), spin=90)
    block = obj("ear-right", join(tint(ear_block(x0, x1), 0),
                                  tint(box(x0 - 0.5, x1, -FLANGE, 0.0, Z0, Z1), 1)),
                ["plastic_black", "zinc"], root)
    c = usb.cut[0]
    carve(block, c[0], c[1], EAR_Y - 1.0, EAR_Y + 14.0, c[2], c[3])
    sockets("front-usb", [usb], root, panel="plastic_black")
    C.ports([usb], ["usb-front"], root)
    y = EAR_Y
    parts = [tint(rrect_y(u(0.51), u(0.86), v(0.34), v(0.11), 1.2, y - 1.0, y + 0.2, 3), 0),
             tint(rrect_y(u(0.51), u(0.86), v(0.60), v(0.38), 1.2, y - 1.0, y + 0.2, 3), 0),
             tint(box(u(0.03), u(0.97), y - 0.1, y, v(0.94), v(0.64)), 1)]
    obj("panel", join(*parts), ["plastic_dark", "plastic_gloss"], root)
    cx, cz = (u(0.51) + u(0.86)) / 2, (v(0.34) + v(0.11)) / 2
    obj("power", join(tube_y(cx, cz - 0.3, 2.3, 1.7, y - 1.1, y - 1.0, 24),
                      box(cx - 0.3, cx + 0.3, y - 1.1, y - 1.0, cz + 0.2, cz + 2.6)), ["led_power"], root)
    text("id", "ID", 4.0, root, ((u(0.51) + u(0.86)) / 2, y - 1.02, v(0.55)), "led_id")
    yl = y - 0.12
    obj("css", box(u(0.05), u(0.30), yl, yl + 0.05, v(0.81), v(0.72)), ["led_fault"], root)
    text("css-print", "CSS", 1.6, root, ((u(0.05) + u(0.30)) / 2, yl - 0.02, v(0.795)), "print_white")
    obj("error", tri((u(0.37) + u(0.56)) / 2, v(0.79), u(0.56) - u(0.37), v(0.67) - v(0.79), yl), ["led_fault"], root)
    obj("hdd", rrect_y(u(0.64), u(0.78), v(0.77), v(0.65), 0.8, yl, yl + 0.05, 2), ["led_drive"], root)
    text("reset-print", "RESET", 1.4, root, ((u(0.03) + u(0.33)) / 2, yl - 0.02, v(0.91)), "print_white")
    text("nmi-print", "NMI", 1.4, root, (u(0.72), yl - 0.02, v(0.86)), "print_white")
    obj("pinholes", join(cyl_y(u(0.42), v(0.89), 0.5, yl - 0.01, yl, 12),
                         cyl_y(u(0.90), v(0.80), 0.5, yl - 0.01, yl, 12)), ["hole"], root)


# ------------------------------------------------------------------ front
def tray():
    """A 2.5-inch hot-plug tray lying flat, centred on x = z = 0: the honeycomb face, the
    handle block on the right with its green release bar and the two lights."""
    hw, hh = PITCH / 2 - 0.6, ROW / 2 - 0.3
    y = FRONT + 0.3
    return join(tint(rrect_y(-hw, hw, -hh, hh, 0.8, y, FRONT + 4.0, 2), 0),
                tint(hexprints(-hw + 2.0, hw - 18.0, -hh + 1.6, hh - 1.6, y - 0.03, 2.1, 4.9), 1),
                tint(rrect_y(hw - 16.0, hw - 1.0, -hh + 1.0, hh - 1.0, 1.2, y - 1.2, y + 0.2, 3), 2),
                tint(rrect_y(hw - 13.0, hw - 10.6, -hh + 3.0, hh - 3.0, 0.8, y - 1.8, y - 1.0, 2), 3),
                tint(box(hw - 6.5, hw - 4.0, y - 1.3, y - 1.2, 1.5, 3.5), 4),
                tint(box(hw - 6.5, hw - 4.0, y - 1.3, y - 1.2, -2.5, -0.5), 5))


def build_front(root):
    y = FRONT + 0.6
    obj("front-frame", slab(-W2, W2, Z0, Z1, y, FRONT + 6.0,
                            [(BAYS[0] - 0.3, BAYS[1] + 0.3, BAYS[2], BAYS[3])], 0, 0, 1),
        ["paint_black", "hole"], root)
    obj("front-vents", hexprints(-W2 + 3.0, W2 - 3.0, BAYS[3] + 0.4, Z1 - 0.6, y - 0.03, 1.3, 3.2), ["hole"], root)
    proto = None
    for k in range(10):
        row, col = divmod(k, 5)
        loc = (BAYS[0] + PITCH * (col + 0.5), 0, BAYS[3] - ROW * (row + 0.5))
        if proto is None:
            proto = obj("bay-0", tray(), ["plastic_black", "hole", "plastic_dark", "green_touch", "led_drive",
                                          "led_fault"], root, loc=loc)
        else:
            inst(f"bay-{k}", proto, root, loc=loc)
    # the size label on the lower row's last drive, on end as the rack photo shows it
    x, z, yl = 150.0, BAYS[3] - ROW * 1.5, FRONT + 0.3
    obj("ssd-label", rrect_y(x - 2.5, x + 2.5, z - 7.0, z + 7.0, 0.4, yl - 0.2, yl - 0.02, 2), ["label_white"], root)
    for k, word in enumerate(("120GB", "SATA SSD")):
        text(f"ssd-label-{k + 1}", word, 1.5, root, (x - 0.5 + k * 1.9, yl - 0.21, z), "print_dark", spin=90, res=4)


# ------------------------------------------------------------------ back
PSU = (bx(63), bx(20))                 # the hot-plug supply, left seen from the front
BLANK = (bx(117), bx(72))              # the second supply's bay, blanked
SLOTS = [(bx(177), bx(122)), (bx(228), bx(181)), (bx(280), bx(230))]
PORT_Z = bz(81)


def build_back(root):
    back = dict(facing="+Y")
    ports = [K.place(K.usb_a(gen=3), (bx(cx), BACK, PORT_Z), **back) for cx in (132.5, 145.5)]
    ports += [K.place(K.usb_a(gen=2), (bx(cx), BACK, PORT_Z), **back) for cx in (156.0, 168.0)]
    ports += [K.place(K.dsub("serial", insulator="plastic", proud=3.0), (bx(193), BACK, PORT_Z), **back),
              K.place(K.dsub("vga", proud=3.0), (bx(214.5), BACK, PORT_Z), **back)]
    ports += [K.place(K.rj45(), (bx(cx), BACK, PORT_Z), **back) for cx in (243.0, 259.0, 275.0)]
    cuts = [(PSU[0], PSU[1], Z0 + 1.2, Z1 - 3.0)] + holes(ports)
    # inside the cover's walls: its dark edges must not lie in the cover's sides
    obj("back-panel", slab(-W2 + 0.5, W2 - 0.5, Z0 + 0.5, Z1 - 0.5, BACK - 1.0, BACK, cuts, 0, 0, 1), ["zinc", "hole"], root)
    sockets("back-ports", ports, root)
    C.ports(ports, ["usb-rear-1", "usb-rear-2", "usb-rear-3", "usb-rear-4", "serial", "vga", "iRMC", "LAN1", "LAN2"],
            root)

    yb = BACK + 0.03
    perf = [hexprints(bx(121), bx(116), Z0 + 2.0, Z1 - 3.0, yb, 0.9, 2.3, 1),
            hexprints(bx(285), bx(281), Z0 + 2.0, Z1 - 3.0, yb, 0.9, 2.3, 1),
            hexprints(bx(236), bx(224), Z0 + 4.0, Z0 + 15.0, yb, 0.9, 2.3, 1)]
    obj("back-vents", join(*perf), ["hole"], root)

    # the ID button and the CSS and error lights beside the USB ports
    cx = bx(178.5)
    obj("rear-panel", rrect_y(cx - 2.6, cx + 2.6, PORT_Z - 6.0, PORT_Z + 6.0, 1.2, BACK, BACK + 0.5, 2),
        ["plastic_black"], root)
    for k, lamp in enumerate(("led_id", "led_fault", "led_fault")):
        obj(f"rear-{k + 1}", cyl_y(cx, PORT_Z + 3.6 - k * 3.6, 1.0, BACK + 0.5, BACK + 1.0, 16), [lamp], root)

    # three low profile slots: their covers, perforated, each held by a screw
    parts = []
    for k, (x0, x1) in enumerate(SLOTS):
        z0, z1 = bz(76), bz(62)
        parts += [tint(box(x0 + 0.5, x1 - 0.5, BACK, BACK + 0.6, z0, z1), 0),
                  tint(hexprints(x0 + 12.0, x1 - 14.0, z0 + 3.0, z1 - 3.0, BACK + 0.63, 1.4, 3.4, 1), 1),
                  tint(cyl_y(x1 - 6.0, (z0 + z1) / 2, 2.4, BACK + 0.6, BACK + 2.4, 20), 2)]
    parts.append(tint(box(-W2 + 1.0, bx(121), BACK, BACK + 0.3, bz(77.2), bz(76.2)), 1))
    obj("slots", join(*parts), ["zinc_dark", "hole", "zinc"], root)

    obj("psu-blank", join(tint(rrect_y(BLANK[0], BLANK[1], Z0 + 1.5, Z1 - 3.5, 1.0, BACK, BACK + 0.8, 2), 0),
                          tint(cyl_y(bx(80), bz(73.5), 1.6, BACK + 0.8, BACK + 1.4, 16), 1),
                          tint(cyl_y(bx(111), bz(73.5), 1.6, BACK + 0.8, BACK + 1.4, 16), 1)),
        ["zinc_dark", "plastic_black"], root)
    build_psu(root)


def build_psu(root):
    """The hot-plug supply: its fan behind a ringed guard, the rating on its hub, the
    inlet on end, the green release latch and the green handle loop under the fan, one
    light."""
    x0, x1 = PSU
    z0, z1 = Z0 + 1.2, Z1 - 3.0
    y = BACK
    fan_x, cz = bx(34), Z0 + 23.0
    inlet = K.place(K.iec_c14(housing=False), (bx(51), y, cz), "+Y", spin=90)
    face = slab(x0 + 0.3, x1 - 0.3, z0 + 0.3, z1 - 0.3, y - 0.6, y,
                [(fan_x - 15.0, fan_x + 15.0, cz - 15.0, cz + 15.0)] + inlet.cut, 0)
    parts = [tint(face, 0),
             tint(cyl_y(fan_x, cz, 15.5, y - 10.0, y - 9.0, 40), 1),
             tint(cyl_y(fan_x, cz, 6.0, y - 9.2, y - 8.7, 32), 2)]
    for r0, r1 in ((15.0, 13.6), (10.6, 9.6), (7.0, 6.2)):
        parts.append(tint(tube_y(fan_x, cz, r0, r1, y - 0.6, y, 40), 0))
    hx0, hx1 = bx(45), bx(22)
    parts += [tint(box(hx0, hx1, y, REACH, z0 + 1.0, z0 + 4.0), 3),
              tint(box(hx0, hx0 + 2.5, y, REACH, z0 + 1.0, z0 + 8.0), 3),
              tint(box(hx1 - 2.5, hx1, y, REACH, z0 + 1.0, z0 + 8.0), 3),
              tint(rrect_y(bx(59), bx(56.5), z0 + 3.0, z0 + 27.0, 1.0, y, y + 2.0, 2), 3)]
    root_psu = empty("psu-1", root)
    obj("psu-1-body", join(*parts), ["paint_black", "fan", "print_white", "green_touch"], root_psu)
    sockets("psu-1-inlet", [inlet], root_psu, panel="paint_black")
    C.ports([inlet], ["power"], root_psu)
    obj("psu-1-light", cyl_y(bx(61.5), z1 - 4.0, 1.0, y - 0.1, y + 0.6, 16), ["led_psu"], root_psu)


# ------------------------------------------------------------------ build, look, keep
def build(args):
    root = empty(NAME)
    build_chassis(root)
    build_ears(root)
    build_front(root)
    build_back(root)
    C.studio(centre=(0, 0.27, 0.022))
    return root


region, model_points = C.region, C.model_points

SHOTS = {
    "front": lambda: dict(pts=region(-EAR_X, EAR_X, EAR_Y, EAR_Y, Z0, Z1), az=0, el=0, ortho=True,
                          res=(2400, 280), margin=0.02),
    "rear": lambda: dict(pts=region(-W2, W2, BACK, BACK, Z0, Z1), az=180, el=0, ortho=True,
                         res=(2400, 280), margin=0.02),
    "hero": lambda: dict(pts=model_points(), az=-34, el=20, res=(1920, 1080), lens=50, margin=0.05),
    "rear34": lambda: dict(pts=model_points(), az=146, el=18, res=(1920, 1080), lens=50, margin=0.05),
}


if __name__ == "__main__":
    C.run(NAME, build, SHOTS, default="front,hero,rear34")
