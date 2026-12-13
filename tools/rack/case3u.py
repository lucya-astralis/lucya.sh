"""A plain 3U rackmount case for an ATX board, no maker's name on it, with a mesh front.

    blender -b --factory-startup -P tools/rack/case3u.py -- [--render front,hero,rear,rear34]
        [--samples 256] [--scale 1.0] [--out <dir>] [--save] [--gltf <dir>] [--off]

Sheet steel painted black, 430 mm wide (482.6 over the ears), 132.5 high, 450 deep
behind the ears. In front a bezel over the whole width between the ears: a window of
honeycomb mesh over most of it, and on the right a column with the power button in its
lit ring, the reset button, the power and drive lights and two USB 3.0 ports. On each ear
a bar handle between the two rack screws.

Behind, as an ATX board lying flat has it: seen from the back, the board's I/O shield
on the left with a vent over it, then five full-height slots under their covers, the
ATX supply up on the right with its fan, inlet and switch, a vent under it; the cover's
screws along the back of the top, a rating label on it. The ports come from
tools/connectors.py. Every size not given here is the usual one for its part: the I/O
shield 158.75 x 44.45, the slots on a 20.32 pitch, the supply 150 x 86.

Origin: the bottom of its three units, centred, on the plane where the ears meet the
rack posts; the front faces -Y. Node names: case3u (the root). Ports (common.ports):
usb-front-1 (the upper) and -2; on the board's shield usb-rear-1 and -2, vga, hdmi, lan,
usb-rear-3 and -4 (USB 3.0, under the lan jack), audio-1 to -3 (bottom up); the
supply's inlet, power. Lamps: led_power (the ring and the light), led_drive.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
from common import (K, box, cyl_y, disc_plate, empty, hexprints, holes, join, obj, round_corners,  # noqa: E402
                    slab, sockets, text, tint, tube_y)

NAME = "case3u"

W2 = 430.0 / 2
EAR_X = 482.6 / 2
FLANGE = 2.0                  # the ears and the front plate, in front of the posts
BEZEL = -12.0                 # the bezel's face
SIDE = 212.0                  # the bezel's ends; the ears show beyond them
BACK = 450.0
Z0, Z1 = 0.425, 132.925       # 132.5 mm, centred in its three units (133.35 mm)

WINDOW = (-201.0, 150.0, 12.0, 121.5)    # the mesh
SHEET = -7.0                             # the mesh's face, set back into the bezel
CX = (WINDOW[1] + SIDE) / 2              # the control column's middle
HANDLE_X = 226.0
SCREWS_Z = (6.35, 127.0)                 # the first unit's lowest hole, the third's highest


# ------------------------------------------------------------------ chassis
def build_chassis(root):
    obj("cover", C.shell(-W2, W2, 0.0, BACK, Z0, Z1, 1.0, 1.4), ["paint_black"], root)
    obj("inside", box(-W2 + 1.05, W2 - 1.05, 0.5, BACK - 2.0, Z0 + 1.05, Z1 - 1.05), ["hole"], root)
    C.screw_heads("cover-screws", [(x, BACK - 7.0, Z1) for x in (-160.0, 0.0, 160.0)], root, r=2.6, h=0.9)
    C.label("cover-label", 70.0, 170.0, BACK - 95.0, BACK - 45.0, Z1, root, seed=3301,
            title="3U ATX CHASSIS", lines=("ATX PSU 100-240V~ 50/60Hz",), signs=("ce.svg", "weee.svg"))


# ------------------------------------------------------------------ front
def build_ears(root):
    """The front plate across the whole width, its ends the ears, each with a handle
    between its two screws."""
    obj("front-plate", round_corners(box(-EAR_X, EAR_X, -FLANGE, 0.0, Z0, Z1), 1.5, 3), ["paint_black"], root)
    C.screw_heads("ear-screws", [(sx * 232.5, -FLANGE, z) for sx in (-1, 1) for z in SCREWS_Z], root,
                  facing="-Y", r=4.4, h=1.6, material="zinc")
    parts = []
    for sx in (-1, 1):
        x = sx * HANDLE_X
        path = C.spline([(x, -FLANGE - 2.0, 24.0), (x, -18.0, 24.0), (x, -29.0, 33.0), (x, -30.0, 66.5),
                         (x, -29.0, 100.0), (x, -18.0, 109.0), (x, -FLANGE - 2.0, 109.0)], step=3.0)
        parts.append(tint(C.tube(path, 4.0, sides=14), 0))
        for z in (24.0, 109.0):
            parts.append(tint(cyl_y(x, z, 6.5, -FLANGE - 2.5, -FLANGE, 28), 1))
    obj("handles", join(*parts), ["alu", "paint_black"], root)


def build_bezel(root):
    usb = [K.place(K.usb_a(gen=3), (CX, BEZEL, z)) for z in (36.0, 21.0)]
    obj("bezel", slab(-SIDE, SIDE, Z0, Z1, BEZEL, -FLANGE, [WINDOW] + holes(usb), 0), ["paint_black"], root)
    sockets("front-usb", usb, root, panel="paint_black")
    C.ports(usb, ["usb-front-1", "usb-front-2"], root)
    # the mesh: a sheet set into the window, its honeycomb punched through
    x0, x1, z0, z1 = WINDOW
    obj("mesh", box(x0, x1, SHEET, SHEET + 1.0, z0, z1), ["paint_charcoal"], root)
    obj("mesh-holes", hexprints(x0 + 2.0, x1 - 2.0, z0 + 2.0, z1 - 2.0, SHEET - 0.03, 2.9, 6.5), ["hole"], root)

    # the controls: the power button in its ring, reset, the two lights, their print
    y = BEZEL
    obj("power-ring", tube_y(CX, 100.0, 9.0, 7.6, y - 0.4, y, 48), ["led_power"], root)
    obj("power-button", join(tint(cyl_y(CX, 100.0, 7.4, y - 1.8, y, 48), 0),
                             tint(tube_y(CX, 100.0, 7.6, 7.4, y - 0.6, y, 48), 1)),
        ["plastic_gloss", "hole"], root)
    obj("reset", join(tint(cyl_y(CX, 79.0, 3.2, y - 0.6, y, 28), 0), tint(tube_y(CX, 79.0, 3.8, 3.2, y - 0.02, y, 28), 1)),
        ["plastic_black", "hole"], root)
    obj("light-power", cyl_y(CX - 8.0, 61.0, 1.6, y - 0.5, y, 16), ["led_power"], root)
    obj("light-drive", cyl_y(CX + 8.0, 61.0, 1.6, y - 0.5, y, 16), ["led_drive"], root)
    for word, x, z in (("RESET", CX, 72.0), ("PWR", CX - 8.0, 55.0), ("HDD", CX + 8.0, 55.0)):
        text(f"print-{word.lower()}", word, 2.6, root, (x, y - 0.02, z), "print_white", res=4)


# ------------------------------------------------------------------ back
# seen from behind, its left is our +x
SHIELD = (46.0, 46.0 + 158.75, 10.4, 10.4 + 44.45)
SLOTS = [44.0 - 10.16 - k * 20.32 for k in range(5)]
PSU = (-212.0, -62.0, Z1 - 3.0 - 86.0, Z1 - 3.0)
FAN = (-104.0, (PSU[2] + PSU[3]) / 2, 39.0)


def build_back(root):
    obj("back-panel", slab(-W2, W2, Z0, Z1, BACK - 1.0, BACK, [SHIELD, PSU], 0, 0, 0), ["paint_black"], root)
    yb = BACK + 0.03
    obj("back-vents", join(hexprints(SHIELD[0] + 4.0, SHIELD[1] - 4.0, SHIELD[3] + 6.0, Z1 - 7.0, yb, 2.0, 5.0, 1),
                           hexprints(PSU[0] + 6.0, PSU[1] - 6.0, Z0 + 8.0, PSU[2] - 6.0, yb, 2.0, 5.0, 1)),
        ["hole"], root)
    build_shield(root)
    build_slots(root)
    build_psu(root)


def build_shield(root):
    """The board's I/O shield, as a plain ATX board of the case's age has it: two USB
    stacks, VGA, HDMI, the network port over two more USB, the three audio jacks."""
    y = BACK - 0.5
    back = dict(facing="+Y")
    x1 = SHIELD[1]
    ports = [K.place(K.usb_a(gen=2), (x1 - 12.0, y, z), **back) for z in (22.0, 38.0)]
    ports += [K.place(K.dsub("vga", proud=3.0), (x1 - 40.0, y, 27.0), **back),
              K.place(K.hdmi(), (x1 - 66.0, y, 22.0), **back),
              K.place(K.rj45(), (x1 - 88.0, y, 40.0), **back)]
    ports += [K.place(K.usb_a(gen=3), (x1 - 88.0, y, z), **back) for z in (16.0, 26.0)]
    ports += [K.place(K.audio(ring="plastic"), (SHIELD[0] + 14.0, y, z), **back) for z in (19.0, 31.0, 43.0)]
    obj("shield", slab(SHIELD[0], SHIELD[1], SHIELD[2], SHIELD[3], y, y + 0.5, holes(ports), 0), ["zinc"], root)
    sockets("shield-ports", ports, root)
    C.ports(ports, ["usb-rear-1", "usb-rear-2", "vga", "hdmi", "lan", "usb-rear-3", "usb-rear-4",
                    "audio-1", "audio-2", "audio-3"], root)


def build_slots(root):
    """Five full-height slots under their covers, each held by its screw at the top."""
    parts = []
    for cx in SLOTS:
        parts += [tint(box(cx - 9.2, cx + 9.2, BACK, BACK + 0.6, 12.0, 119.0), 0),
                  tint(box(cx - 9.2, cx + 9.2, BACK, BACK + 1.2, 119.0, 126.0), 0),
                  tint(hexprints(cx - 5.5, cx + 5.5, 22.0, 108.0, BACK + 0.63, 1.2, 3.0, 1), 1),
                  tint(cyl_y(cx, 122.5, 2.6, BACK + 1.2, BACK + 2.6, 20), 2)]
    obj("slots", join(*parts), ["zinc_dark", "hole", "zinc"], root)


def build_psu(root):
    """The ATX supply: its fan behind a ringed guard, the inlet on end, the rocker switch
    under it, four screws."""
    x0, x1, z0, z1 = PSU
    y = BACK
    fx, fz, fr = FAN
    sq = fr + 1.0
    inlet = K.place(K.iec_c14(housing=False), (x0 + 30.0, y, z1 - 28.0), "+Y", spin=90)
    face = slab(x0 + 0.3, x1 - 0.3, z0 + 0.3, z1 - 0.3, y - 0.6, y,
                [(fx - sq, fx + sq, fz - sq, fz + sq)] + inlet.cut, 0)
    parts = [tint(face, 0),
             tint(disc_plate(fx, fz, sq, fr, y - 0.6, y, 64), 0),
             tint(cyl_y(fx, fz, fr + 0.5, y - 12.0, y - 11.0, 64), 1),
             tint(cyl_y(fx, fz, 14.0, y - 11.2, y - 10.7, 40), 2)]
    for r0, r1 in ((fr, fr - 1.4), (30.5, 29.3), (22.0, 20.8), (13.5, 12.3)):
        parts.append(tint(tube_y(fx, fz, r0, r1, y - 0.6, y + 0.4, 64), 3))
    for dx, dz in ((1, 0), (0, 1)):
        parts.append(tint(box(fx - dx * fr - dz * 0.6, fx + dx * fr + dz * 0.6, y - 0.2, y + 0.2,
                              fz - dz * fr - dx * 0.6, fz + dz * fr + dx * 0.6), 3))
    sw = (x0 + 30.0, z0 + 18.0)
    parts += [tint(box(sw[0] - 7.0, sw[0] + 7.0, y, y + 1.5, sw[1] - 9.0, sw[1] + 9.0), 4),
              tint(box(sw[0] - 5.5, sw[0] + 5.5, y + 1.5, y + 3.0, sw[1] - 7.5, sw[1] + 1.0), 4),
              tint(box(sw[0] - 5.5, sw[0] + 5.5, y + 1.5, y + 2.2, sw[1] + 1.0, sw[1] + 7.5), 4)]
    obj("psu", join(*parts), ["psu", "fan", "print_white", "zinc", "plastic_black"], root)
    sockets("psu-inlet", [inlet], root, panel="psu")
    C.ports([inlet], ["power"], root)
    C.screw_heads("psu-screws", [(x, y, z) for x in (x0 + 6.0, x1 - 6.0) for z in (z0 + 6.0, z1 - 6.0)], root,
                  facing="+Y", r=2.6, h=0.8)


# ------------------------------------------------------------------ build, look, keep
def build(args):
    root = empty(NAME)
    build_chassis(root)
    build_ears(root)
    build_bezel(root)
    build_back(root)
    C.studio(centre=(0, 0.22, 0.066))
    return root


region, model_points = C.region, C.model_points

SHOTS = {
    "front": lambda: dict(pts=region(-EAR_X, EAR_X, BEZEL, BEZEL, Z0, Z1), az=0, el=0, ortho=True,
                          res=(2400, 700), margin=0.02),
    "rear": lambda: dict(pts=region(-W2, W2, BACK, BACK, Z0, Z1), az=180, el=0, ortho=True,
                         res=(2400, 760), margin=0.02),
    "hero": lambda: dict(pts=model_points(), az=-34, el=20, res=(1920, 1080), lens=50, margin=0.05),
    "rear34": lambda: dict(pts=model_points(), az=146, el=18, res=(1920, 1080), lens=50, margin=0.05),
}


if __name__ == "__main__":
    C.run(NAME, build, SHOTS, default="front,hero,rear34")
