"""IBM System x3650 M5 (type 5462) with eight 2.5-inch hot-swap bays: esxi-02 in the rack.

    blender -b --factory-startup -P tools/rack/x3650m5.py -- [--render front,hero,rear,rear34]
        [--samples 256] [--scale 1.0] [--out <dir>] [--save] [--gltf <dir>] [--off]

The box, the bays, the media bay, the ports and the supplies; the cover's seam behind
the fixed top, the blue cover-release latch, the labels, and the rail pins on the sides.
The ports come from tools/connectors.py.

Lenovo Press, product guide TIPS1193 (the x3650 M5, type 5462): 86.5 mm high, 445.6 mm
wide, 800 mm deep overall; fig. 2 (front, 16 x 2.5-inch bays) and fig. 3 (back) are what
the positions are read off, 0.489 mm a pixel in front and 0.218 behind at the scale they
were measured; fig. 5 shows the 8 x 2.5-inch model, whose bays 8 to 15 are two blank
panels. The rack photo on the site shows that model, IBM badged. Where the front stands
ahead of the rack posts, and how the 800 mm split between the back panel and the supply
handles, is not given: 28 mm and 765 + 35 mm here.

Origin: the bottom of its two units, centred, on the plane where the ears meet the rack
posts; the front faces -Y. Node names: x3650m5 (the root), bay-0 to bay-7 (left to
right), psu-1 (top), psu-2. Ports (common.ports): vga-front and usb-front-1 (USB 3.0) to
-3 in front; IMM, vga-rear, usb-rear-1 and -2 (USB 3.0), -3 and -4, the four gigabit
jacks 1 to 4 (left to right from behind, as fig. 3 shows them), and the supplies'
inlets PSU1 and PSU2. Lamps: led_drive, led_power, led_id, led_info, led_link,
led_activity, led_psu.
"""
import os
import sys


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
from common import (K, bbox, box, cyl_y, cyl_z, empty, hexprints, holes, inst, join, label, obj,  # noqa: E402
                    round_corners, rrect_y, shell, side_studs, slab, sockets, text, tint, tube_y)

NAME = "x3650m5"

FLANGE = 2.0
FRONT = -(FLANGE + 28.0)      # the face of the bays and the ears (an estimate)
BACK = FRONT + 765.0          # the back panel (an estimate)
REACH = FRONT + 800.0         # the supply handles: Lenovo's overall depth
W2 = 445.6 / 2
Z0, Z1 = 1.2, 87.7            # 86.5 mm, centred in two units (88.9 mm)


def fx(px):
    """x on the front from fig. 2, enlarged twice (ears 62..1045 px)."""
    return (px - 553.5) * 0.4893


def fz(py):
    return Z1 - (py - 95.0) * 0.4893


def bx(px):
    """x on the back from fig. 3, enlarged four times (body 30..2075 px); seen from
    behind, its left is our +x."""
    return -(px - 1052.5) * 0.2179


def bz(py):
    return Z1 - (py - 65.0) * 0.2179


EAR_X = -fx(62)
EAR_IN = -fx(118)
BAYS = (fx(126), fx(713), fz(263), fz(113))       # sixteen 2.5-inch bays wide
PITCH = (BAYS[1] - BAYS[0]) / 16
MEDIA = (fx(716), fx(988), BAYS[2], BAYS[3])


# ------------------------------------------------------------------ chassis
SEAM = FRONT + 178.0          # where the cover meets the fixed top over the bays and fans


def build_chassis(root):
    obj("cover", shell(-W2, W2, FRONT + 6.0, BACK, Z0, Z1, 1.0, 1.8), ["zinc"], root)
    obj("inside", box(-W2 + 1.05, W2 - 1.05, FRONT + 16.0, BACK - 30.0, Z0 + 1.05, Z1 - 1.05), ["hole"], root)
    # the cover lifts off behind the fixed top: the gap between them, and the rib its
    # front edge is pressed into
    obj("cover-seam", join(tint(box(-W2 + 1.2, W2 - 1.2, SEAM - 0.5, SEAM + 0.5, Z1 - 0.2, Z1 + 0.02), 0),
                           tint(bbox(-W2 + 6.0, W2 - 6.0, SEAM + 3.0, SEAM + 9.0, Z1 - 0.4, Z1 + 0.35, 0.3), 1)),
        ["hole", "zinc"], root)
    # the cover-release latch: a blue lever lying in a pressed well, a lock in its tail
    lx, ly = 40.0, SEAM + 52.0
    obj("cover-latch", join(tint(bbox(lx - 46.0, lx + 46.0, ly - 15.0, ly + 15.0, Z1 - 0.6, Z1 + 0.05, 1.5), 0),
                            tint(bbox(lx - 40.0, lx + 40.0, ly - 10.5, ly + 10.5, Z1 - 0.2, Z1 + 1.6, 2.0), 1),
                            tint(bbox(lx - 30.0, lx + 18.0, ly - 4.0, ly + 4.0, Z1 + 1.5, Z1 + 1.66, 1.0), 2),
                            tint(cyl_z(lx + 30.0, ly, 3.4, Z1 + 1.5, Z1 + 1.9, 24), 3),
                            tint(box(lx + 29.4, lx + 30.6, ly - 2.0, ly + 2.0, Z1 + 1.9, Z1 + 1.93), 2)),
        ["zinc_dark", "blue_touch", "hole", "zinc"], root)
    label("cover-label", -W2 + 40.0, -W2 + 150.0, BACK - 150.0, BACK - 82.0, Z1, root, seed=52,
          mark=("ibm.svg", dict(drop=(37,))), title="System x3650 M5",
          lines=("Machine Type: 5462", "100-240V~ 50/60Hz 9.8-4.0A"), signs=("ce.svg", "fcc.svg", "weee.svg"))
    label("model-label", 110.0, 180.0, SEAM + 120.0, SEAM + 150.0, Z1, root, seed=53, paper="label_silver",
          ink="print_dark", code=False, mark=("ibm.svg", dict(drop=(37,))), title="System x3650 M5",
            lines=("Machine Type: 5462",), fine=False)
    # the pins the slide rails hook onto, three a side
    for side in (-1, 1):
        side_studs(f"rail-pins-{'left' if side < 0 else 'right'}", side * W2,
                   [(FRONT + 60.0, 44.5), (FRONT + 370.0, 44.5), (FRONT + 690.0, 44.5)], root)


def build_ears(root):
    """Moulded covers over the mounting plates: the video port and the System x label on
    the left, the IBM badge on the right, a blue pull strip on each."""
    vga = K.place(K.dsub("vga", proud=0.3, screws=False), (fx(88), FRONT, fz(125)), spin=90)
    for side in (-1, 1):
        x0, x1 = (fx(62), fx(118)) if side < 0 else (-fx(118), -fx(62))
        name = "ear-left" if side < 0 else "ear-right"
        plate = (W2, EAR_X) if side > 0 else (-EAR_X, -W2)
        cover = round_corners(slab(x0, x1, Z0, Z1, FRONT, -FLANGE, vga.cut if side < 0 else []), 2.0, 2)
        parts = [tint(cover, 0),
                 tint(box(x0 + 1.5, x1 - 1.5, FRONT - 0.05, FRONT + 0.1, fz(199), fz(195)), 1),
                 tint(box(*plate, -FLANGE, 0.0, Z0, Z1), 2)]
        obj(name, join(*parts), ["plastic_dark", "port_blue", "zinc"], root)
    sockets("front-vga", [vga], root, panel="plastic_dark")
    C.ports([vga], ["vga-front"], root)
    text("ear-label", "System x", 3.0, root, (fx(90), FRONT - 0.06, fz(225)), "print_white")
    C.logo("ear-badge", "ibm.svg", root, (-fx(90), FRONT - 0.06, fz(258) + 2.2), "print_white", height=4.6,
           drop=(37,))


# ------------------------------------------------------------------ front
def carrier():
    """A 2.5-inch hot-swap carrier, centred on x = 0: perforated face over its release
    handle, the activity light on top."""
    w = PITCH / 2 - 0.25
    z0, z1 = BAYS[2] + 0.3, BAYS[3] - 0.3
    return join(tint(rrect_y(-w, w, z0, z1, 0.8, FRONT + 0.3, FRONT + 4.0, 2), 0),
                tint(hexprints(-w + 1.6, w - 1.6, z0 + 24.0, z1 - 7.0, FRONT + 0.27, 1.05, 2.5), 1),
                tint(rrect_y(-w + 0.8, w - 0.8, z0 + 2.0, z0 + 21.0, 0.6, FRONT - 1.2, FRONT + 0.4, 2), 2),
                tint(box(-w + 1.2, w - 1.2, FRONT - 1.3, FRONT - 1.15, z0 + 17.0, z0 + 18.0), 1),
                tint(box(-w + 2.0, -w + 4.5, FRONT + 0.1, FRONT + 0.3, z1 - 4.2, z1 - 2.4), 3))


def build_front(root):
    obj("front-frame", slab(-EAR_IN, EAR_IN, Z0, Z1, FRONT + 0.6, FRONT + 6.0,
                            [(BAYS[0] - 0.4, BAYS[1] + 0.4, BAYS[2] - 0.4, BAYS[3] + 0.4),
                             (MEDIA[0] - 0.4, MEDIA[1] + 0.4, MEDIA[2] - 0.4, MEDIA[3] + 0.4)], 0, 0, 1),
        ["paint_black", "hole"], root)

    proto = obj("bay-0", carrier(), ["plastic_black", "hole", "plastic_dark", "led_drive"], root,
                loc=(BAYS[0] + PITCH / 2, 0, 0))
    for k in range(1, 8):
        inst(f"bay-{k}", proto, root, loc=(BAYS[0] + PITCH * (k + 0.5), 0, 0))

    # bays 8 to 15 are two blank panels, perforated
    for k, x0 in enumerate((BAYS[0] + 8 * PITCH, BAYS[0] + 12 * PITCH)):
        x1 = x0 + 4 * PITCH
        obj(f"bay-blank-{k + 1}", join(tint(rrect_y(x0 + 0.3, x1 - 0.3, BAYS[2] + 0.3, BAYS[3] - 0.3, 1.0,
                                                    FRONT + 0.3, FRONT + 4.0, 2), 0),
                                      tint(hexprints(x0 + 4.0, x1 - 4.0, BAYS[2] + 4.0, BAYS[3] - 4.0,
                                                     FRONT + 0.27, 1.6, 3.6), 1)),
            ["plastic_black", "hole"], root)

    # the media bay: light path panel, USB, power, status lights, the slim optical bay,
    # a perforated field under it
    x0, x1, z0, z1 = MEDIA
    y = FRONT + 0.4
    usb = [K.place(K.usb_a(gen=3), ((fx(860) + fx(898)) / 2, y, (fz(160) + fz(146)) / 2))]
    usb += [K.place(K.usb_a(gen=2), ((a + b) / 2, y, (fz(168) + fz(154)) / 2))
            for a, b in ((fx(915), fx(945)), (fx(950), fx(984)))]
    parts = [tint(slab(x0, x1, z0, z1, y, FRONT + 6.0, holes(usb), 0), 0),
             tint(hexprints(x0 + 2.0, x1 - 2.0, z0 + 2.0, fz(205), y - 0.03, 1.5, 3.4), 1),
             tint(rrect_y(fx(718), fx(978), fz(200), fz(181), 1.0, y - 0.6, y, 2), 2),
             tint(box(fx(718) + 2.0, fx(978) - 2.0, y - 0.65, y - 0.6, fz(191) - 0.3, fz(191) + 0.3), 1),
             tint(rrect_y(fx(720), fx(800), fz(160), fz(125), 1.0, y - 0.4, y, 2), 3)]
    obj("media-bay", join(*parts), ["plastic_dark", "hole", "plastic_gloss", "plastic_black"], root)
    sockets("media-usb", usb, root, panel="plastic_dark")
    C.ports(usb, ["usb-front-1", "usb-front-2", "usb-front-3"], root)
    # over the ports: SuperSpeed's mark, and one trident over the two USB 2.0 ports
    C.logo("media-usb3-mark", "usb-superspeed.svg", root, (fx(879), y - 0.02, fz(146) + 2.4), "print_white",
           height=2.3)
    C.logo("media-usb2-mark", "usb.svg", root, (fx(949.5), y - 0.02, fz(154) + 2.3), "print_white", height=2.1)
    obj("odd-eject", box(fx(880), fx(895), y - 0.9, y - 0.6, fz(194), fz(189)), ["port_blue"], root)
    obj("power", join(tint(tube_y(fx(930), fz(128), 3.4, 2.7, y - 0.6, y, 32), 0),
                      tint(cyl_y(fx(930), fz(128), 2.7, y - 0.9, y, 32), 1)), ["zinc", "led_power"], root)
    for k, lamp in enumerate(("led_id", "led_info", "led_info")):
        cx = fx(952) + k * 5.5
        obj(f"status-{k + 1}", box(cx - 1.6, cx + 1.6, y - 0.5, y, fz(132), fz(124)), [lamp], root)


# ------------------------------------------------------------------ back
PSU_X = (bx(2060), bx(1660))
PSU_Z = [(bz(262), bz(80)), (bz(455), bz(270))]
GBE = [bx(1250), bx(1332), bx(1435), bx(1517)]


def build_back(root):
    y0 = BACK - 1.0
    # the I/O row: IMM, VGA, two USB 3.0, two USB 2.0, four GbE jacks (latches up)
    back = dict(facing="+Y")
    ports = [K.place(K.rj45(latch="up"), (bx(188), BACK, bz(410)), **back),
             K.place(K.dsub("vga", proud=3.0), (bx(340), BACK, bz(410)), **back)]
    ports += [K.place(K.usb_a(gen=3), (cx, BACK, bz(407)), **back) for cx in (bx(495), bx(601))]
    ports += [K.place(K.usb_a(gen=2), (cx, BACK, bz(407)), **back) for cx in (bx(1030), bx(1135))]
    ports += [K.place(K.rj45(latch="up"), (cx, BACK, bz(415)), **back) for cx in GBE]
    cuts = [(PSU_X[0], PSU_X[1], PSU_Z[1][0], PSU_Z[0][1])] + holes(ports)
    # inside the cover's walls: its dark edges must not lie in the cover's sides
    obj("back-panel", slab(-W2 + 0.5, W2 - 0.5, Z0 + 0.5, Z1 - 0.5, y0, BACK, cuts, 0, 0, 1), ["zinc", "hole"], root)
    sockets("back-ports", ports, root)
    C.ports(ports, ["IMM", "vga-rear", "usb-rear-1", "usb-rear-2", "usb-rear-3", "usb-rear-4", "1", "2", "3", "4"],
            root)

    yb = BACK + 0.03
    perf = [hexprints(bx(555), bx(205), z0 + 2.5, z1 - 2.5, yb, 0.9, 2.4, 1)
            for z0, z1 in ((bz(180), bz(95)), (bz(270), bz(190)), (bz(365), bz(280)))]
    perf.append(hexprints(bx(960), bx(680), bz(380), bz(110), yb, 0.9, 2.4, 1))
    perf.append(hexprints(bx(1545), bx(1030), bz(365), bz(85), yb, 1.1, 2.8, 1))
    obj("back-vents", join(*perf), ["hole"], root)
    # the slot covers' edges, the label strip by the supplies
    edges = [box(bx(605), bx(95), BACK, BACK + 0.6, z, z + 0.8) for z in (bz(185), bz(275))]
    obj("slot-edges", join(*edges), ["zinc_dark"], root)
    obj("label-strip", join(tint(box(bx(1610), bx(1545), BACK, BACK + 0.05, bz(385), bz(310)), 0),
                            tint(box(bx(1610), bx(1545), BACK, BACK + 0.05, bz(310), bz(150)), 1)),
        ["print_yellow", "orange"], root)

    build_psus(root)


def build_psus(root):
    """Two 750 W hot-swap supplies stacked on the left, each with its fan, inlet, lights,
    orange release tab and a handle reaching out to the 800 mm."""
    x0, x1 = PSU_X
    for n, (z0, z1) in enumerate(PSU_Z, 1):
        cz = (z0 + z1) / 2
        y = BACK - 0.6
        fan_x = bx(1770)
        inlet = K.place(K.iec_c14(housing=False), ((bx(1975) + bx(1870)) / 2, y + 0.6, cz), "+Y")
        face = slab(x0 + 0.3, x1 - 0.3, z0 + 0.3, z1 - 0.3, y, y + 0.6,
                    [(fan_x - 15.0, fan_x + 15.0, cz - 15.0, cz + 15.0)] + inlet.cut, 0)
        parts = [tint(face, 0),
                 tint(cyl_y(fan_x, cz, 15.5, y - 10.0, y - 9.0, 40), 1)]
        for r0, r1 in ((15.0, 13.6), (10.2, 9.0), (5.6, 4.4)):
            parts.append(tint(tube_y(fan_x, cz, r0, r1, y, y + 0.6, 40), 0))
        parts += [tint(box(fan_x - 0.6, fan_x + 0.6, y, y + 0.6, cz - 14.0, cz + 14.0), 0),
                  tint(box(fan_x - 14.0, fan_x + 14.0, y, y + 0.6, cz - 0.6, cz + 0.6), 0)]
        parts += [tint(box(bx(2010), bx(1960), y, y + 1.2, z0 + 1.5, cz - 1.0), 3),
                  tint(box(x0 + 1.5, x0 + 7.5, y + 0.6, REACH, cz - 9.0, cz - 6.0), 4),
                  tint(box(x0 + 1.5, x0 + 7.5, y + 0.6, REACH, cz + 6.0, cz + 9.0), 4),
                  tint(box(x0 + 1.5, x0 + 7.5, REACH - 3.0, REACH, cz - 6.0, cz + 6.0), 4)]
        root_psu = empty(f"psu-{n}", root)
        obj(f"psu-{n}-body", join(*parts), ["psu", "hole", "zinc", "orange", "plastic_black"], root_psu)
        sockets(f"psu-{n}-inlet", [inlet], root_psu, panel="psu")
        C.ports([inlet], [f"PSU{n}"], root_psu)
        obj(f"psu-{n}-lights", join(*[box(x0 + 0.6, x0 + 2.0, y - 0.2, y + 0.65, cz + dz - 0.7, cz + dz + 0.7)
                                      for dz in (8.0, 4.0, 0.0)]), ["led_psu"], root_psu)


# ------------------------------------------------------------------ build, look, keep
def build(args):
    root = empty(NAME)
    build_chassis(root)
    build_ears(root)
    build_front(root)
    build_back(root)
    C.studio(centre=(0, 0.36, 0.045))
    return root


region, model_points = C.region, C.model_points

SHOTS = {
    "front": lambda: dict(pts=region(-EAR_X, EAR_X, FRONT, FRONT, Z0, Z1), az=0, el=0, ortho=True,
                          res=(2400, 480), margin=0.02),
    "rear": lambda: dict(pts=region(-W2, W2, BACK, BACK, Z0, Z1), az=180, el=0, ortho=True,
                         res=(2400, 480), margin=0.02),
    "hero": lambda: dict(pts=model_points(), az=-34, el=20, res=(1920, 1080), lens=50, margin=0.05),
    "rear34": lambda: dict(pts=model_points(), az=146, el=18, res=(1920, 1080), lens=50, margin=0.05),
}


if __name__ == "__main__":
    C.run(NAME, build, SHOTS, default="front,hero,rear34")
