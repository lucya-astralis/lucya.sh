"""IBM System x3650 M3 (type 7945) with 2.5-inch hot-swap bays.

    blender -b --factory-startup -P tools/rack/x3650m3.py -- [--render front,hero,rear,rear34]
        [--samples 256] [--scale 1.0] [--out <dir>] [--save] [--gltf <dir>] [--off]

The box, the bays, the media side, the ports and the supplies; the cover's seam behind
the fixed top, the blue cover-release latch, the labels, and the rail pins on the sides.
The ports come from tools/connectors.py.

IBM's installation and user guide for types 4255 and 7945 (German edition): 85.2 mm high,
443.6 mm wide (482 over the ears), 698 mm from the rack flange to the back and 729 over
all. Fig. 5 (front, sixteen 2.5-inch bays) and fig. 9 (back) are what the positions are
read off: 0.1474 mm a pixel in front, 0.1246 across and 0.1264 up behind, at the scale
they were measured. The base model has eight drives; bays 8 to 15 behind one filler
panel (DRIVES). The back's supply handles are taken to stand 8 mm proud.

Origin: the bottom of its two units, centred, on the plane where the ears meet the rack
posts; the front faces -Y. Node names: x3650m3 (the root), bay-0 to bay-7 (left to
right), psu-1 (left, seen from the front), psu-2. Ports (common.ports): vga-front,
usb-front-1 and -2 in front; IMM, the gigabit jacks 1 to 4 (left to right from behind),
vga-rear, serial, usb-rear-1 and -2, and the supplies' inlets PSU1 and PSU2. Lamps:
led_drive, led_fault, led_power, led_link, led_id, led_info, led_psu.
"""
import os
import sys

import bmesh

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
from common import (K, box, cyl_y, empty, hexprints, holes, inst, join, obj, round_corners, rrect_y,  # noqa: E402
                    slab, sockets, text, tint, tube_y)

NAME = "x3650m3"
DRIVES = 8                    # the rest of the sixteen bays sit behind one filler

FLANGE = 2.0
FRONT = -(FLANGE + 29.0)      # 729 over all less 698 behind the flange
REACH = 698.0                 # the supply handles
BACK = REACH - 8.0            # the back panel
W2 = 443.6 / 2
Z0, Z1 = 1.85, 87.05          # 85.2 mm, centred in two units (88.9 mm)


def fx(px):
    """x on the front from fig. 5 (centre 1689.5 px)."""
    return (px - 1689.5) * 0.1474


def fz(py):
    return Z1 - (py - 23.5) * 0.1474


def bx(px):
    """x on the back from fig. 9 (centre 1963 px); seen from behind, its left is our +x."""
    return -(px - 1963.0) * 0.1246


def bz(py):
    return Z0 + (722.0 - py) * 0.1264


EAR_X = -fx(53)
EAR_IN = -fx(205)
CAGE = (fx(272), fx(2208), fz(560), fz(63))
BAY_PX, PITCH_PX, BAY_W_PX = 281.0, 120.4, 108.1
PITCH = PITCH_PX * 0.1474
PANEL = (fx(2226), fx(3145), fz(428), fz(322))        # the operator panel's recess
ODD = (fx(2226), fx(3145), fz(553), fz(444))          # the slim optical drive's


def tri(xc, zb, w, h, y):
    """A flat triangle, point up, facing -Y."""
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in ((xc - w / 2, y, zb), (xc + w / 2, y, zb), (xc, y, zb + h))]
    bm.faces.new(vs)
    return bm


# ------------------------------------------------------------------ chassis
def build_chassis(root):
    obj("cover", C.shell(-W2, W2, FRONT + 6.0, BACK, Z0, Z1, 1.0, 1.8), ["zinc"], root)
    obj("inside", box(-W2 + 1.05, W2 - 1.05, FRONT + 16.0, BACK - 30.0, Z0 + 1.05, Z1 - 1.05), ["hole"], root)
    # the cover lifts off behind the fixed top over the bays and fans: the gap, the rib
    # pressed into its front edge, the blue cover-release latch with its lock
    seam = FRONT + 196.0
    obj("cover-seam", join(tint(box(-W2 + 1.2, W2 - 1.2, seam - 0.5, seam + 0.5, Z1 - 0.2, Z1 + 0.02), 0),
                           tint(C.bbox(-W2 + 6.0, W2 - 6.0, seam + 3.0, seam + 9.0, Z1 - 0.4, Z1 + 0.35, 0.3), 1)),
        ["hole", "zinc"], root)
    lx, ly = -60.0, seam + 48.0
    obj("cover-latch", join(tint(C.bbox(lx - 42.0, lx + 42.0, ly - 14.0, ly + 14.0, Z1 - 0.6, Z1 + 0.05, 1.5), 0),
                            tint(C.bbox(lx - 36.0, lx + 36.0, ly - 9.5, ly + 9.5, Z1 - 0.2, Z1 + 1.6, 2.0), 1),
                            tint(C.bbox(lx - 26.0, lx + 16.0, ly - 3.6, ly + 3.6, Z1 + 1.5, Z1 + 1.66, 1.0), 2),
                            tint(C.cyl_z(lx + 27.0, ly, 3.2, Z1 + 1.5, Z1 + 1.9, 24), 3),
                            tint(box(lx + 26.4, lx + 27.6, ly - 1.9, ly + 1.9, Z1 + 1.9, Z1 + 1.93), 2)),
        ["zinc_dark", "blue_touch", "hole", "zinc"], root)
    C.label("cover-label", 40.0, 170.0, BACK - 160.0, BACK - 80.0, Z1, root, seed=33,
            mark=("ibm.svg", dict(drop=(37,))), title="System x3650 M3",
            lines=("Machine Type: 7945", "100-240V~ 50/60Hz 8.6-4.3A"), signs=("ce.svg", "fcc.svg", "weee.svg"))
    C.label("model-label", -190.0, -120.0, seam + 110.0, seam + 140.0, Z1, root, seed=34, paper="label_silver",
            ink="print_dark", code=False, mark=("ibm.svg", dict(drop=(37,))), title="System x3650 M3",
            lines=("Machine Type: 7945",), fine=False)
    for side in (-1, 1):
        C.side_studs(f"rail-pins-{'left' if side < 0 else 'right'}", side * W2,
                     [(FRONT + 60.0, 44.5), (FRONT + 360.0, 44.5), (FRONT + 660.0, 44.5)], root)


def build_ears(root):
    """Moulded covers over the mounting plates, each with its rack release lever (a
    grip over an oval hole); the model's label on the left, the IBM badge on the right."""
    for side in (-1, 1):
        x0, x1 = sorted((side * EAR_IN, side * EAR_X))
        plate = (W2, EAR_X) if side > 0 else (-EAR_X, -W2)
        cover = round_corners(slab(x0, x1, Z0, Z1, FRONT, -FLANGE), 2.0, 2)
        lx0, lx1 = x0 + 1.0, x1 - 1.0
        oval = (fx(75), fx(145)) if side < 0 else (-fx(145), -fx(75))
        parts = [tint(cover, 0),
                 tint(rrect_y(lx0, lx1, fz(598), fz(258), 3.0, FRONT - 2.0, FRONT + 0.5, 3), 1),
                 tint(rrect_y(*oval, fz(383), fz(334), 3.5, FRONT - 2.05, FRONT - 1.9, 4), 2),
                 tint(rrect_y(lx0 + 1.0, lx1 - 1.0, fz(446), fz(398), 2.0, FRONT - 3.2, FRONT - 1.9, 3), 3),
                 tint(box(*plate, -FLANGE, 0.0, Z0, Z1), 4)]
        obj("ear-left" if side < 0 else "ear-right", join(*parts),
            ["plastic_black", "plastic_dark", "hole", "plastic_black", "zinc"], root)
    # the label window on the left, the badge on the right
    obj("ear-label", rrect_y(fx(80), fx(190), fz(172), fz(62), 1.0, FRONT - 0.3, FRONT + 0.1, 2),
        ["plastic_gloss"], root)
    text("ear-label-print", "x3650 M3", 2.3, root, ((fx(80) + fx(190)) / 2, FRONT - 0.32, fz(125)), "print_white")
    obj("badge", rrect_y(fx(3150), fx(3315), fz(205), fz(35), 1.2, FRONT - 0.4, FRONT + 0.6, 2),
        ["plastic_gloss"], root)
    C.logo("badge-print", "ibm.svg", root, ((fx(3150) + fx(3315)) / 2, FRONT - 0.42, fz(120)), "print_white",
           height=4.8, drop=(37,))


# ------------------------------------------------------------------ front
def carrier():
    """A 2.5-inch hot-swap carrier standing on end, centred on x = 0: the activity and
    status lights and the hot-swap mark on top, the handle with its windows, the orange
    release latch at the foot."""
    def u(p):
        return (p - BAY_W_PX / 2) * 0.1474
    w = BAY_W_PX / 2 * 0.1474
    y = FRONT + 0.3
    parts = [tint(rrect_y(-w, w, fz(552), fz(65), 0.8, y, FRONT + 4.0, 2), 0),
             tint(box(-w + 0.3, w - 0.3, y - 0.05, y, fz(80), fz(78)), 1),
             tint(rrect_y(u(19), u(89), fz(452), fz(140), 1.0, y - 1.2, y + 0.2, 2), 2)]
    for z0, z1 in ((146, 235), (248, 342), (356, 446)):
        parts.append(tint(box(u(25), u(83), y - 1.25, y - 1.2, fz(z1), fz(z0)), 1))
    parts += [tint(box(u(9), u(21), y - 0.15, y, fz(106), fz(97)), 3),
              tint(box(u(9), u(21), y - 0.15, y, fz(121), fz(111)), 4),
              tint(tri((u(44) + u(66)) / 2, fz(116), u(66) - u(44), fz(98) - fz(116), y - 0.05), 5),
              tint(rrect_y(u(6), u(102), fz(533), fz(464), 1.0, y - 0.8, y + 0.2, 2), 6)]
    return join(*parts)


def build_front(root):
    y = FRONT + 0.6
    vga = K.place(K.dsub("vga", proud=1.0), (fx(2347), y - 0.4, fz(256)))
    usb = [K.place(K.usb_a(gen=2), (fx(px), y, fz(256))) for px in (2590.0, 2712.5)]
    obj("front-frame", slab(-EAR_IN, EAR_IN, Z0, Z1, y, FRONT + 6.0,
                            [(CAGE[0] - 0.4, CAGE[1] + 0.4, CAGE[2], CAGE[3]), PANEL, ODD]
                            + holes([vga] + usb), 0, 0, 1),
        ["paint_black", "hole"], root)
    obj("front-vents", hexprints(fx(2235), fx(3140), fz(200), fz(35), y - 0.03, 1.0, 2.6), ["hole"], root)
    obj("vga-plate", round_corners(slab(fx(2238), fx(2456), fz(294), fz(218), y - 0.4, y, vga.cut), 1.8, 3),
        ["zinc_dark"], root)
    sockets("front-ports", [vga] + usb, root, panel="paint_black")
    C.ports([vga] + usb, ["vga-front", "usb-front-1", "usb-front-2"], root)

    proto = obj("bay-0", carrier(), ["plastic_black", "hole", "plastic_dark", "led_drive", "led_fault",
                                     "print_white", "orange"], root,
                loc=(fx(BAY_PX + BAY_W_PX / 2), 0, 0))
    for k in range(1, DRIVES):
        inst(f"bay-{k}", proto, root, loc=(fx(BAY_PX + k * PITCH_PX + BAY_W_PX / 2), 0, 0))
    if DRIVES < 16:
        x0 = fx(BAY_PX + DRIVES * PITCH_PX) - 0.3
        x1 = fx(BAY_PX + 15 * PITCH_PX + BAY_W_PX) + 0.3
        obj("bay-filler", join(tint(rrect_y(x0, x1, fz(552), fz(65), 1.0, FRONT + 0.3, FRONT + 4.0, 2), 0),
                               tint(hexprints(x0 + 3.0, x1 - 3.0, fz(540), fz(80), FRONT + 0.27, 1.6, 3.6), 1)),
            ["plastic_black", "hole"], root)
    build_panel(root)
    build_odd(root)


def build_panel(root):
    """The operator panel in its recess: the pull tab of the light path panel, the power
    button under its cover, the network, locator, information and error lights, the
    release handle."""
    x0, x1, z0, z1 = PANEL
    yf = FRONT + 2.2                       # the recess's floor
    ym = FRONT + 1.2                       # the module's face
    parts = [tint(box(x0, x1, yf, yf + 0.5, z0, z1), 0),
             tint(box(fx(2230), fx(2807), ym, yf, fz(420), fz(329)), 1)]
    for px in (2272, 2284, 2296):
        parts.append(tint(box(fx(px), fx(px + 6), ym - 0.6, ym, fz(396), fz(350)), 2))
    parts += [tint(box(fx(2322), fx(2324), ym - 0.05, ym, fz(420), fz(329)), 3),
              tint(box(fx(2422), fx(2424), ym - 0.05, ym, fz(420), fz(329)), 3),
              tint(rrect_y(fx(2818), fx(2866), fz(414), fz(335), 1.5, ym - 2.5, ym, 3), 2)]
    obj("panel", join(*parts), ["paint_black", "plastic_dark", "plastic_black", "hole"], root)
    cx, cz = fx(2375), fz(373)
    obj("power", join(tint(tube_y(cx, cz, 3.6, 2.9, ym - 0.4, ym, 32), 0),
                      tint(cyl_y(cx, cz, 2.9, ym - 0.7, ym, 32), 1)), ["led_power", "plastic_black"], root)
    for k in range(4):                      # Ethernet 1 to 4
        px = 2450 + k * 22
        obj(f"lan-{k + 1}", box(fx(px), fx(px + 12), ym - 0.2, ym, fz(380), fz(368)), ["led_link"], root)
    obj("light-path-mark", rrect_y(fx(2557), fx(2600), fz(395), fz(350), 0.4, ym - 0.1, ym, 2), ["print_white"], root)
    for px, lamp in ((2650, "led_id"), (2700, "led_fault"), (2750, "led_info")):
        obj(f"lamp-{lamp}", box(fx(px), fx(px + 14), ym - 0.2, ym, fz(381), fz(367)), [lamp], root)


def build_odd(root):
    """The slim optical drive: its bezel with the eject button, the emergency eject hole
    and the busy light, the tab on its right."""
    x0, x1, z0, z1 = ODD
    y = FRONT + 0.8
    parts = [tint(box(x0, x1, y + 1.0, y + 1.5, z0, z1), 0),
             tint(rrect_y(fx(2232), fx(3103), fz(550), fz(450), 0.8, y, y + 1.0, 2), 1),
             tint(rrect_y(fx(3108), fx(3145), fz(553), fz(444), 2.5, y - 0.5, y + 1.0, 3), 1),
             tint(rrect_y(fx(2762), fx(2834), fz(516), fz(488), 0.6, y - 0.5, y, 2), 2),
             tint(cyl_y(fx(2725), fz(515), 0.9, y - 0.05, y, 16), 3),
             tint(cyl_y(fx(2871), fz(516), 0.6, y - 0.1, y, 12), 4)]
    obj("odd", join(*parts), ["hole", "plastic_black", "plastic_dark", "hole", "lightpipe"], root)


# ------------------------------------------------------------------ back
PSU_X = [(bx(3165), bx(2730)), (bx(3640), bx(3205))]       # seen from the front: left, right
PSU_Z = (bz(700), bz(385))
PSU_STEP = 475.0                                           # px, one supply to the next


def build_back(root):
    y0 = BACK - 1.0
    back = dict(facing="+Y")
    ports = [K.place(K.rj45(latch="up"), (bx(520.5), BACK, bz(625)), **back)]
    ports += [K.place(K.rj45_block(2, 1, pitch=(138 * 0.1246, 0), latch="up"), (bx(cx), BACK, bz(632)), **back)
              for cx in (740.0, 1186.5)]
    ports += [K.place(K.dsub("vga", proud=3.0), (bx(1515), BACK, bz(612)), **back),
              K.place(K.dsub("serial", proud=3.0), (bx(1988), BACK, bz(612)), **back)]
    ports += [K.place(K.usb_a(gen=2), (bx(cx), BACK, bz(631)), **back) for cx in (2306.0, 2561.0)]
    cuts = [(x0, x1, PSU_Z[0], PSU_Z[1]) for x0, x1 in PSU_X] + holes(ports)
    # inside the cover's walls: its dark edges must not lie in the cover's sides
    obj("back-panel", slab(-W2 + 0.5, W2 - 0.5, Z0 + 0.5, Z1 - 0.5, y0, BACK, cuts, 0, 0, 1), ["zinc", "hole"], root)
    sockets("back-ports", ports, root)
    C.ports(ports, ["IMM", "1", "2", "3", "4", "vga-rear", "serial", "usb-rear-1", "usb-rear-2"], root)

    yb = BACK + 0.03
    perf = [hexprints(bx(x1), bx(x0), bz(z1), bz(z0), yb, 0.9, 2.4, 1)
            for x0, x1, z0, z1 in ((300, 2680, 445, 550), (300, 410, 560, 680), (895, 1030, 560, 680),
                                   (1655, 1840, 560, 620), (1280, 1675, 95, 410), (2740, 3685, 95, 365))]
    obj("back-vents", join(*perf), ["hole"], root)

    # the system lights: power, locator, error
    obj("rear-lights", rrect_y(bx(1810), bx(1685), bz(670), bz(638), 1.5, BACK, BACK + 0.6, 3), ["plastic_black"], root)
    for px, lamp in ((1715, "led_power"), (1748, "led_id"), (1782, "led_fault")):
        obj(f"rear-{lamp}", cyl_y(bx(px), bz(654), 1.2, BACK + 0.6, BACK + 1.0, 16), [lamp], root)

    build_risers(root)
    build_psus(root)


def build_risers(root):
    """Two risers, each with two slots: their covers, the strip of vents between them,
    the frames' latches."""
    parts = []
    for off in (0.0, 1385.0):
        parts.append(tint(box(bx(1265 + off), bx(345 + off), BACK, BACK + 0.4, bz(420), bz(95)), 0))
        for z0, z1 in ((118, 222), (285, 390)):
            parts += [tint(box(bx(1230 + off), bx(462 + off), BACK + 0.4, BACK + 0.9, bz(z1), bz(z0)), 1),
                      tint(box(bx(462 + off), bx(440 + off), BACK + 0.4, BACK + 2.5, bz(z1), bz(z0)), 1),
                      tint(rrect_y(bx(1250 + off), bx(1228 + off), bz(z1 - 12), bz(z0 + 12), 1.2,
                                   BACK + 0.4, BACK + 3.0, 2), 2)]
        for a, b in ((477, 527), (592, 667), (731, 806), (871, 946), (965, 1097)):
            parts.append(tint(box(bx(b + off), bx(a + off), BACK + 0.4, BACK + 0.45, bz(262), bz(245)), 3))
    obj("risers", join(*parts), ["zinc_dark", "zinc", "blue_touch", "hole"], root)


def build_psus(root):
    """Two hot-swap supplies side by side, each with its vents, three lights, handle,
    inlet in its moulded surround and orange release latch."""
    z0, z1 = PSU_Z
    y = BACK                                # the supplies' faces, flush with the panel
    for n, (x0, x1) in enumerate(PSU_X, 1):
        off = (n - 1) * PSU_STEP

        def px(p):
            return bx(p + off)
        inlet = K.place(K.iec_c14(), ((px(2913) + px(3158)) / 2, y, (bz(393) + bz(577)) / 2), "+Y")
        led = [(px(2770), bz(pz)) for pz in (558, 598, 638)]
        parts = [tint(slab(x0 + 0.3, x1 - 0.3, z0 + 0.3, z1 - 0.3, y - 0.6, y, inlet.cut, 0), 0),
                 tint(hexprints(px(2815), px(2750), bz(520), bz(400), y + 0.03, 1.0, 2.6, 1), 1),
                 tint(hexprints(px(2870), px(2808), bz(690), bz(540), y + 0.03, 1.0, 2.6, 1), 1),
                 tint(rrect_y(px(2910), px(2875), bz(690), bz(400), 2.0, y, REACH, 3), 2),
                 tint(rrect_y(px(3093), px(3057), bz(700), bz(575), 1.5, y, y + 1.6, 2), 3),
                 tint(box(px(2993), px(2913), y, y + 0.1, bz(672), bz(585)), 4)]
        root_psu = empty(f"psu-{n}", root)
        obj(f"psu-{n}-body", join(*parts), ["psu", "hole", "plastic_black", "orange", "print_white"], root_psu)
        sockets(f"psu-{n}-inlet", [inlet], root_psu, panel="psu")
        C.ports([inlet], [f"PSU{n}"], root_psu)
        obj(f"psu-{n}-lights", join(*[tint(cyl_y(x, z, 1.5, y - 0.1, y + 0.8, 16), k)
                                      for k, (x, z) in enumerate(led)]),
            ["led_psu", "led_psu", "led_fault"], root_psu)


# ------------------------------------------------------------------ build, look, keep
def build(args):
    root = empty(NAME)
    build_chassis(root)
    build_ears(root)
    build_front(root)
    build_back(root)
    C.studio(centre=(0, 0.33, 0.045))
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
