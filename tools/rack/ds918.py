"""Synology DiskStation DS918+: vega, standing on top of the cabinet beside lynx.

    blender -b --factory-startup -P tools/rack/ds918.py -- [--render front,hero,rear34]
        [--samples 256] [--scale 1.0] [--out <dir>] [--save] [--gltf <dir>] [--off]

The shell, the four trays, the indicator column, the fans and ports, the rubber feet.

Synology's data sheet gives 166 mm high, 199 mm wide, 223 mm deep. The panels follow the
pictures in Synology's hardware installation guide, which are photographs at an angle,
so every position on them is an estimate to a few millimetres: the four trays in a
recess with their locks, beside them the STATUS and DISK 1 to 4 lights, the front USB
3.0 port and the power button; behind, two 92 mm fans and under them the two network
jacks, eSATA, the power input, the lock slot and the second USB port. The name stands
on both sides. The ports come from tools/connectors.py.

Origin under the middle of the footprint, the front facing -Y. Node names: ds918 (the
root), tray-1 to tray-4 (left to right). Lamps: led_power (STATUS), led_drive (DISK 1 to
4), led_button (the power button's ring), led_link, led_activity. Ports (common.ports):
usb-front; behind, LAN1 and LAN2 (left to right seen from behind, an estimate like the
rest of the back), eSATA, power and usb-rear.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
from common import (K, box, carve, cyl_y, cyl_z, disc_plate, empty, holes, inst, join, obj,  # noqa: E402
                    round_corners, rrect_y, slab, sockets, text, tint, tube_y)

NAME = "ds918"

W2, D2, H = 199.0 / 2, 223.0 / 2, 166.0
FRONT, BACK = -D2, D2
FOOT = 3.5                    # rubber feet
R = 7.0                       # the shell's corners, seen from the front
PLATE = 4.0                   # the front plate's depth
RECESS = (-82.0, 67.0, 20.0, 152.0)
TRAYS = (-79.0, 64.0, 38.0, 149.0)
PITCH = (TRAYS[1] - TRAYS[0]) / 4
COL = 84.0                    # the axis of the column right of the trays
FANS = [(47.0, 112.0), (-47.0, 112.0)]


# ------------------------------------------------------------------ shell
def build_shell(root):
    """The shell, solid between the plates, and the name and feet; returns the shell."""
    shell = obj("shell", rrect_y(-W2, W2, FOOT, H, R, FRONT + PLATE, BACK - 3.0, 6), ["paint_black"], root)
    for side in (-1, 1):
        C.logo(f"name-{'right' if side > 0 else 'left'}", "synology.svg", root, (side * (W2 + 0.04), 8.0, 85.1),
               "plastic_gloss", width=100.0, drop=(8,), facing="+X" if side > 0 else "-X")
    feet = [cyl_z(sx * 78.0, sy * 88.0, 9.0, 0.0, FOOT + 0.5, 32) for sx in (-1, 1) for sy in (-1, 1)]
    obj("feet", join(*feet), ["rubber"], root)
    return shell


# ------------------------------------------------------------------ front
def tray():
    """A tray's face, centred on x = 0: the panel, the seam over its handle, the lock."""
    w = PITCH / 2 - 0.6
    z0, z1 = TRAYS[2], TRAYS[3]
    y = FRONT + 1.5
    lz = 64.0
    return join(tint(rrect_y(-w, w, z0, z1, 1.2, y, FRONT + PLATE + 2.0, 3), 0),
                tint(box(-w + 0.4, w - 0.4, y - 0.05, y, 79.0, 79.6), 1),
                tint(tube_y(0.0, lz, 3.4, 2.4, y - 0.8, y, 32), 2),
                tint(cyl_y(0.0, lz, 2.4, y - 0.5, y, 32), 3),
                tint(box(-0.45, 0.45, y - 0.55, y - 0.5, lz - 1.8, lz + 1.8), 1))


def build_front(root, shell):
    # USB 3.0, standing, its tongue to the left, in a pocket in the shell behind the plate
    usb = K.place(K.usb_a(gen=3), (COL, FRONT, 43.7), spin=90)
    carve(shell, COL - 4.5, COL + 4.5, FRONT, FRONT + 16.0, 36.0, 51.4)
    plate = round_corners(slab(-W2, W2, FOOT, H, FRONT, FRONT + PLATE, [RECESS] + usb.cut, 0), R, 6)
    obj("front-plate", plate, ["plastic_black"], root)
    x0, x1, z0, z1 = RECESS
    # its face a little in front of the shell's, so the two never share a plane
    obj("bay", box(x0, x1, FRONT + PLATE - 0.3, FRONT + 60.0, z0, z1), ["hole"], root)

    proto = obj("tray-1", tray(), ["plastic_dark", "hole", "zinc_dark", "plastic_black"], root,
                loc=(TRAYS[0] + PITCH / 2, 0, 0))
    for k in range(1, 4):
        inst(f"tray-{k + 1}", proto, root, loc=(TRAYS[0] + PITCH * (k + 0.5), 0, 0))

    # the indicator column: labels left of their lights, top to bottom
    y = FRONT - 0.05
    for k, label in enumerate(("STATUS", "DISK 1", "DISK 2", "DISK 3", "DISK 4")):
        z = 129.0 - 9.5 * k
        text(f"label-{k}", label, 2.4, root, (COL + 3.5, y, z - 0.8), "print_white", align="RIGHT")
        obj(f"light-{k}", box(COL + 5.5, COL + 8.5, FRONT - 0.3, FRONT + 0.1, z - 0.6, z + 0.6),
            ["led_power" if k == 0 else "led_drive"], root)

    # the USB port, and the power button with its lit ring, the model name under it
    sockets("front-usb", [usb], root, panel="plastic_black")
    C.ports([usb], ["usb-front"], root)
    obj("power", rrect_y(COL - 6.0, COL + 6.0, 12.0, 24.0, 1.5, FRONT - 0.8, FRONT + 0.5, 3),
        ["plastic_gloss"], root)
    obj("power-ring", join(tube_y(COL, 18.0, 2.8, 2.2, FRONT - 0.85, FRONT - 0.8, 32),
                           box(COL - 0.3, COL + 0.3, FRONT - 0.85, FRONT - 0.8, 18.5, 21.6)),
        ["led_button"], root)
    text("model", "DS918+", 3.0, root, (COL, y, 6.4), "print_white")


# ------------------------------------------------------------------ back
def build_back(root, shell):
    # seen from behind, the network jacks, eSATA and the power input are on the left
    # (+x), the lock slot and USB under the right fan; each group in a pocket in the shell
    back = dict(facing="+Y")
    ports = [K.place(K.rj45_block(2, 1, pitch=(16.0, 0.0), latch="up"), (74.0, BACK, 54.0), **back),
             K.place(K.esata(), (59.5, BACK, 38.8), **back),
             K.place(K.din(4), (70.0, BACK, 26.0), **back),
             K.place(K.kensington(), (-46.5, BACK, 40.0), **back),
             K.place(K.usb_a(gen=3, flip=True), (-47.0, BACK, 17.25), **back)]
    carve(shell, 50.0, 92.0, BACK - 18.0, BACK, 18.0, 62.5)
    carve(shell, -55.0, -39.0, BACK - 14.0, BACK, 13.0, 43.0)
    cuts = [(cx - 46.0, cx + 46.0, cz - 46.0, cz + 46.0) for cx, cz in FANS] + holes(ports)
    plate = round_corners(slab(-W2, W2, FOOT, H, BACK - 3.0, BACK, cuts, 0), R, 6)
    obj("back-plate", plate, ["paint_black"], root)
    sockets("back-ports", ports, root, panel="paint_black")
    C.ports(ports, ["LAN1", "LAN2", "eSATA", "power", "usb-rear"], root)     # the lock slot is no port
    for n, (cx, cz) in enumerate(FANS, 1):
        parts = [tint(disc_plate(cx, cz, 46.0, 44.0, BACK - 3.0, BACK, 64), 0),
                 tint(cyl_y(cx, cz, 44.5, BACK - 16.0, BACK - 15.0, 48), 1),
                 tint(cyl_y(cx, cz, 15.0, BACK - 15.0, BACK - 8.0, 32), 2)]
        for r0 in (43.0, 34.0, 25.0, 16.0):
            parts.append(tint(tube_y(cx, cz, r0, r0 - 1.3, BACK - 1.2, BACK - 0.2, 64), 0))
        parts += [tint(box(cx - 0.7, cx + 0.7, BACK - 1.2, BACK - 0.2, cz - 43.0, cz + 43.0), 0),
                  tint(box(cx - 43.0, cx + 43.0, BACK - 1.2, BACK - 0.2, cz - 0.7, cz + 0.7), 0)]
        obj(f"fan-{n}", join(*parts), ["paint_black", "hole", "fan"], root)

    # the reset pinhole, and eSATA's red mark over it
    yb = BACK + 0.05
    obj("back-prints", join(tint(cyl_y(48.0, 54.0, 0.8, BACK, yb, 12), 0),
                            tint(box(55.0, 64.0, BACK, yb, 41.9, 43.1), 1)), ["hole", "print_red"], root)


# ------------------------------------------------------------------ build, look, keep
def build(args):
    root = empty(NAME)
    shell = build_shell(root)
    build_front(root, shell)
    build_back(root, shell)
    C.studio(centre=(0, 0, 0.083), strength=1.2)
    return root


region, model_points = C.region, C.model_points

SHOTS = {
    "front": lambda: dict(pts=region(-W2, W2, FRONT, FRONT, 0, H), az=0, el=0, ortho=True,
                          res=(1200, 1000), margin=0.03),
    "rear": lambda: dict(pts=region(-W2, W2, BACK, BACK, 0, H), az=180, el=0, ortho=True,
                         res=(1200, 1000), margin=0.03),
    "hero": lambda: dict(pts=model_points(), az=36, el=16, res=(1600, 1200), lens=50, margin=0.06),
    "rear34": lambda: dict(pts=model_points(), az=146, el=16, res=(1600, 1200), lens=50, margin=0.06),
}


if __name__ == "__main__":
    C.run(NAME, build, SHOTS, default="front,hero,rear34")
