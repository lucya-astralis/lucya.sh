"""Supermicro SuperServer 5018D-FN4T on the SC505-203B chassis: chimera in the rack.

    blender -b --factory-startup -P tools/rack/sys5018d.py -- [--render front,hero,rear,rear34]
        [--samples 256] [--scale 1.0] [--out <dir>] [--save] [--gltf <dir>] [--off]

The box, the ears, everything on the front, the cover's seam, screws and label; no
icons or port labels. The ports come from tools/connectors.py. Two things no drawing
shows come from the user's photo of the rack (concept/projects/rack.webp): a pull handle
on each ear, and the card in the slot, an NVIDIA Quadro M2000 lying flat on the riser,
its four DisplayPorts in a row along the bracket.

Supermicro's own documents: the product page gives 437 x 43 x 249 mm; the user's manual
(5018D-FN4T, rev. 1.0) draws the chassis front in fig. 6-1, and the quick reference guide
names what is on it. The SC505 is a front-I/O box: the board's back panel faces the
front. Left to right: the control panel (fault, LAN 2, LAN 1, drive and power lights,
reset and power) over a vent field; the I/O shield (IPMI LAN over two USB 3.0, the GbE
pair LAN 2 over LAN 1, the 10GBase-T pair LAN 4 over LAN 3, the UID button, VGA); the
PCIe slot, 98 mm across; the badge. Positions are read off fig. 6-1, 0.0817 mm a pixel
across and 0.0799 up at the scale it was measured. The back is not drawn anywhere: the
200 W supply on the left with its inlet, and a vent field, are an estimate.

Origin: the bottom of its unit, centred, on the plane where the ears meet the rack
posts; the front faces -Y. Node names: sys5018d (the root). Lamps: led_info, led_link,
led_activity, led_power, led_id. Ports (common.ports): IPMI, usb-1 (the upper) and
usb-2, LAN1 to LAN4 as the quick reference guide names them, vga, the Quadro's dp-1 to
dp-4 from the left; power behind.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
from common import (K, bbox, box, cyl_y, empty, grid, holes, join, label, mirror_x, obj, rrect_y,  # noqa: E402
                    screw_heads, shell, slab, sockets, tint, tube_y)

NAME = "sys5018d"

FLANGE = 2.0                  # the ears, against the rack posts at y = 0
FRONT = -FLANGE               # the face, flush with the ears
BACK = FRONT + 249.0
W2 = 437.0 / 2
EAR_X = 244.0
Z0, Z1 = 0.7, 43.7            # 43 mm, centred in its unit


def fx(px):
    """x on the front from fig. 6-1 (body 320..5654 px)."""
    return (px - 2987.0) * 0.0817


def fz(py):
    return Z1 - (py - 10.0) * 0.0799


def overlaps(a, b):
    return a[0] < b[1] and b[0] < a[1] and a[2] < b[3] and b[2] < a[3]


# ------------------------------------------------------------------ front, from fig. 6-1
SHIELD = (fx(1330), fx(3208), fz(515), fz(50))
PCI = (fx(3401), fx(4607), fz(295), fz(130))
IPMI = (fx(1530), fz(166))
USB = [(fx(1450), fx(1610), fz(350), fz(270)), (fx(1450), fx(1610), fz(455), fz(377))]
LAN_X = [fx(2242), fx(2512)]                  # GbE pair, 10GBase-T pair
LAN_Z = [fz(237), fz(404)]                    # top row latch up, bottom row down
VGA = (fx(2934), fz(430))
UID = (fx(2913), fx(2961), fz(350), fz(315))
LIGHTS = [(560, "led_info"), (632, "led_link"), (707, "led_link"), (780, "led_activity"), (853, "led_power")]


# ------------------------------------------------------------------ chassis
def build_chassis(root):
    obj("cover", shell(-W2, W2, FRONT + 1.0, BACK, Z0, Z1, 1.0, 1.4), ["paint_black"], root)
    # dark behind the vents, from behind the deepest port
    obj("inside", box(-W2 + 1.05, W2 - 1.05, FRONT + 18.0, BACK - 14.0, Z0 + 1.05, Z1 - 1.05), ["hole"], root)
    # the top cover slides back off the chassis: its front edge, three screws along the
    # back, the serial label
    obj("cover-seam", box(-W2 + 1.0, W2 - 1.0, FRONT + 24.5, FRONT + 25.3, Z1 - 0.2, Z1 + 0.02), ["hole"], root)
    screw_heads("cover-screws", [(x, BACK - 6.0, Z1) for x in (-150.0, 0.0, 150.0)], root, r=2.2, h=0.6,
                material="zinc_dark")
    label("cover-label", 95.0, 175.0, BACK - 70.0, BACK - 28.0, Z1, root, seed=18,
          mark=("supermicro.svg", dict(drop=(0, 3))), title="SuperServer 5018D-FN4T",
          lines=("SYS-5018D-FN4T", "100-240V~ 50/60Hz 4-2A"), signs=("ce.svg", "fcc.svg", "weee.svg"))


def build_ears(root):
    # fixed ears, three oval holes each on the unit's hole pattern
    for side, name in ((1, "ear-right"), (-1, "ear-left")):
        holes = [rrect_y(-fx(132) - 4.7, -fx(132) + 4.7, z - 3.45, z + 3.45, 3.4, FRONT - 0.05, FRONT + 0.2, 6)
                 for z in (6.35, 22.225, 38.1)]
        bm = join(tint(bbox(W2, EAR_X, FRONT, 0.0, Z0, Z1, 0.5), 0), *[tint(h, 1) for h in holes])
        if side < 0:
            mirror_x(bm)
        obj(name, bm, ["paint_black", "hole"], root)


def build_front(root):
    y0, y1 = FRONT, FRONT + 1.0
    vents = (grid(fx(395), fx(1262), fz(500), fz(312), 4.1, 4.3, 5.55, 5.4)
             + grid(fx(3270), fx(4600), fz(110), fz(55), 4.1, 3.6, 5.55, 5.0)
             + grid(fx(3270), fx(4880), fz(500), fz(380), 4.1, 4.3, 5.55, 5.4)
             + grid(fx(4890), fx(5490), fz(500), fz(315), 4.1, 4.3, 5.55, 5.4))
    obj("front-panel", slab(-W2, W2, Z0, Z1, y0, y1, vents + [SHIELD, PCI], 0, 0, 1),
        ["paint_black", "hole"], root)

    # control panel: a dark bezel with five lights, reset and power
    obj("control-bezel", rrect_y(fx(478), fx(1210), fz(285), fz(58), 4.0, FRONT - 0.8, FRONT + 0.2, 6),
        ["plastic_dark"], root)
    yb = FRONT - 0.8
    lz = fz(198)
    for px, lamp in LIGHTS:
        obj(f"light-{lamp}-{px}", cyl_y(fx(px), lz, 1.6, yb - 0.3, yb + 0.2, 24), [lamp], root)
    bz = fz(165)
    obj("reset", join(tint(tube_y(fx(962), bz, 2.9, 2.4, yb - 0.02, yb + 0.1, 32), 0),
                      tint(cyl_y(fx(962), bz, 2.4, yb + 0.1, yb + 0.6, 32), 1)), ["hole", "plastic_grey"], root)
    obj("power", join(tint(tube_y(fx(1072), bz, 3.9, 3.3, yb - 0.25, yb + 0.1, 40), 0),
                      tint(cyl_y(fx(1072), bz, 3.3, yb - 0.4, yb + 0.6, 40), 1)), ["zinc", "plastic_black"], root)

    # the board's I/O shield, bare metal, set back a little in its opening, and the ports
    # behind it: IPMI over two USB 3.0, the two stacked LAN pairs (top latches up), VGA
    sy0, sy1 = FRONT + 0.6, FRONT + 1.3
    ports = [K.place(K.rj45(latch="up"), (IPMI[0], sy0, IPMI[1]))]
    ports += [K.place(K.usb_a(gen=3), ((x0 + x1) / 2, sy0, (z0 + z1) / 2)) for x0, x1, z0, z1 in USB]
    ports += [K.place(K.rj45_block(1, 2, pitch=(0.0, LAN_Z[0] - LAN_Z[1])), (cx, sy0, sum(LAN_Z) / 2))
              for cx in LAN_X]
    ports.append(K.place(K.dsub("vga", proud=1.5), (VGA[0], sy0, VGA[1])))
    cuts = holes(ports)
    cuts += (grid(fx(1720), fx(1845), fz(225), fz(100), 4.1, 4.1, 5.5, 5.5)
             + [(fx(1700), fx(1850), fz(350), fz(272)), (fx(1700), fx(1850), fz(455), fz(377))]
             + grid(fx(1950), fx(2080), fz(475), fz(175), 4.1, 4.4, 5.5, 5.4)
             + grid(fx(1991), fx(3206), fz(140), fz(92), 4.1, 3.6, 5.55, 5.0))
    uid = (UID[0] - 0.3, UID[1] + 0.3, UID[2] - 0.3, UID[3] + 0.3)
    cuts += [h for h in grid(fx(2731), fx(3206), fz(350), fz(160), 4.4, 4.4, 5.55, 5.4)
             if not overlaps(h, (uid[0] - 1.0, uid[1] + 1.0, uid[2], uid[3]))]
    cuts.append(uid)
    obj("io-shield", slab(*SHIELD[:2], *SHIELD[2:], sy0, sy1, cuts, 0), ["zinc"], root)
    sockets("io-ports", ports, root)
    C.ports(ports, ["IPMI", "usb-1", "usb-2", "LAN2", "LAN1", "LAN4", "LAN3", "vga"], root)
    obj("uid-button", rrect_y(*UID, 0.6, sy0 - 0.5, sy1, 3), ["led_id"], root)

    # the slot: the Quadro M2000 on its riser, its bracket lying along the slot with the
    # four DisplayPorts from the left and vented round them; then the slot's thumbscrew
    # bracket
    x0, x1, z0, z1 = PCI
    cz = (z0 + z1) / 2
    gpu = [K.place(K.displayport(), (x0 + 12.5 + k * 21.0, FRONT + 0.4, cz)) for k in range(4)]
    cut = [c for d in gpu for c in d.cut]
    keep = [(c[0] - 1.0, c[1] + 1.0, c[2] - 1.0, c[3] + 1.0) for c in cut]
    perf = [h for h in grid(x0 + 1.5, x1 - 1.5, z0 + 1.2, z1 - 1.2, 1.5, 1.5, 3.0, 3.0)
            if not any(overlaps(h, k) for k in keep)]
    obj("gpu-bracket", slab(x0, x1, z0, z1, FRONT + 0.4, FRONT + 0.9, cut + perf, 0), ["zinc"], root)
    sockets("gpu-ports", gpu, root)
    C.ports(gpu, ["dp-1", "dp-2", "dp-3", "dp-4"], root)
    obj("pci-bracket", join(tint(rrect_y(fx(4647), fx(4937), fz(350), fz(55), 3.0, FRONT - 0.6, FRONT + 0.2, 4), 0),
                            tint(cyl_y(fx(4875), fz(175), 3.3, FRONT - 3.0, FRONT - 0.6, 32), 1)),
        ["paint_black", "zinc"], root)

    # badge, and the two screws by the right ear
    bx0, bx1, bz0, bz1 = fx(4977), fx(5487), fz(238), fz(95)
    obj("badge", rrect_y(bx0, bx1, bz0, bz1, 2.0, FRONT - 0.6, FRONT + 0.2, 4), ["plastic_gloss"], root)
    C.logo("badge-logo", "supermicro.svg", root, ((bx0 + bx1) / 2, FRONT - 0.62, (bz0 + bz1) / 2), "print_white",
           width=abs(bx1 - bx0) - 5.0, drop=(0, 1, 3), paint={2: "print_red"})
    obj("front-screws", join(*[cyl_y(fx(5572), fz(py), 2.0, FRONT - 0.6, FRONT, 20) for py in (120, 405)]),
        ["zinc_dark"], root)


def build_handles(root):
    """A pull handle on each ear, as on the user's photo: a round bar bent into a D on two
    feet, between the ear's holes."""
    for side in (-1, 1):
        x = side * (W2 + EAR_X) / 2
        path = C.spline([(x, FRONT + 0.5, 14.0), (x, FRONT - 14.0, 14.0), (x, FRONT - 23.0, 17.0),
                         (x, FRONT - 25.0, 22.2), (x, FRONT - 23.0, 27.4), (x, FRONT - 14.0, 30.4),
                         (x, FRONT + 0.5, 30.4)], 1.5)
        feet = [cyl_y(x, z, 4.2, FRONT - 3.0, FRONT + 0.2, 24) for z in (14.0, 30.4)]
        obj(f"handle-{'left' if side < 0 else 'right'}", join(C.tube(path, 3.0, 12), *feet), ["paint_black"],
            root, smooth=50)


# ------------------------------------------------------------------ back (an estimate)
PSU = (-W2 + 1.5, -W2 + 83.0, Z0 + 1.5, Z0 + 42.0)


def build_back(root):
    vents = grid(-60.0, 150.0, 8.0, 36.0, 4.1, 4.1, 5.55, 5.4)
    # inside the cover's walls: its dark edges must not lie in the cover's sides
    obj("back-panel", slab(-W2 + 0.5, W2 - 0.5, Z0 + 0.5, Z1 - 0.5, BACK - 1.0, BACK, vents + [PSU], 0, 0, 1),
        ["paint_black", "hole"], root)
    # the 200 W supply's face: a perforated field and the C14 inlet
    x0, x1, z0, z1 = PSU
    perf = grid(x0 + 3.0, x0 + 52.0, z0 + 3.0, z1 - 3.0, 2.6, 2.6, 3.8, 3.8)
    inlet = K.place(K.iec_c14(housing=False), (x1 - 15.0, BACK - 1.1, z0 + 20.0), "+Y")
    obj("psu-face", slab(x0, x1, z0, z1, BACK - 1.6, BACK - 1.1, perf + inlet.cut, 0, 0, 0), ["psu"], root)
    sockets("power-inlet", [inlet], root, panel="psu")
    C.ports([inlet], ["power"], root)


# ------------------------------------------------------------------ build, look, keep
def build(args):
    root = empty(NAME)
    build_chassis(root)
    build_ears(root)
    build_handles(root)
    build_front(root)
    build_back(root)
    C.studio(centre=(0, 0.12, 0.022), strength=0.8)
    return root


region, model_points = C.region, C.model_points

SHOTS = {
    "front": lambda: dict(pts=region(-EAR_X, EAR_X, FRONT, FRONT, Z0, Z1), az=0, el=0, ortho=True,
                          res=(2400, 260), margin=0.02),
    "rear": lambda: dict(pts=region(-W2, W2, BACK, BACK, Z0, Z1), az=180, el=0, ortho=True,
                         res=(2400, 260), margin=0.02),
    "hero": lambda: dict(pts=model_points(), az=-30, el=22, res=(1920, 1080), lens=50, margin=0.05),
    "rear34": lambda: dict(pts=model_points(), az=150, el=20, res=(1920, 1080), lens=50, margin=0.05),
}


if __name__ == "__main__":
    C.run(NAME, build, SHOTS, default="front,hero,rear34")
