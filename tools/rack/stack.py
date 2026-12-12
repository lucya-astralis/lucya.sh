"""The rack as it stands, as a test: two LACK tables, one on the other, the machines under
and on them.

    blender -b --factory-startup -P tools/rack/stack.py -- [--render front,hero,rear34,side]
        [--samples 256] [--scale 1.0] [--out <dir>] [--save] [--off] [--decor]

Bottom to top. Under the lower table, from the floor: the System x3650 M3, the plain 3U
case with the mesh front, the PowerEdge R720 with the Raspberry Pi 4 on its lid, in the
unit left free under the top. The upper table stands on the lower one;
under it, from the lower table's top: the EdgeSwitch, the System x3650 M5, the PRIMERGY
RX1330 M1, the ThinkStation lying on its side, the Supermicro. On the upper table: the
DS918+ on the left with the Mac mini on it, the Surface Pro on its kickstand to their
right. On the floor to the rack's right, fronts in line with its legs' faces: the HP
Z230 and the Z440 standing on it. With
--decor, what the rack wears on the user's photo too, from decor.py: the patch cables,
the stickers, the keychains, the figures in front of the ThinkStation.

Each rack machine is screwed by its ears to the front legs' faces, units counted up
from what its table stands on (LOWER, UPPER: model, lowest unit); a LACK table has eight
under its top. The ThinkStation has no ears: it lies on the RX1330, its front behind
the legs' faces by -C20X_AHEAD, which leaves the ledge the figures stand on. Everything
is built by its own script's build(), each in its own collection, and moved into place;
the studio lights the whole.

Node names: each model's root under its own name (lack and lack.001 for the tables),
floor; with --decor, cables and trinkets.
"""
import importlib
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
from common import MM, U, D, box, obj  # noqa: E402
import decor  # noqa: E402
import lack  # noqa: E402

NAME = "stack"

POST = -lack.S                # the front legs' faces: where ears meet posts
LOWER = [("x3650m3", 1), ("case3u", 3), ("r720", 6)]
UPPER = [("es48lite", 1), ("x3650m5", 2), ("rx1330m1", 4), ("c20x", 5), ("sys5018d", 8)]
C20X_AHEAD = -20.0             # negative: set back, on the photo
TOP = 2 * lack.H              # the upper table's top
NAS = (-150.0, -125.0)        # the DS918+'s footprint middle
TABLET = (112.0, -150.0)      # the middle of the edge the Surface stands on
TOWERS = lack.S + 35.0 + 85.0  # the HP towers' middle: clear of the table's legs by 35 mm
PI = (120.0, POST + 110.0, 4.0)  # the Pi on the R720's lid: its middle, and how far it is turned (deg)


def add(name, args, loc, rot=(0.0, 0.0, 0.0)):
    """Builds one model into a collection of its own and puts its root at loc (mm)."""
    C.collection(name)
    root = importlib.import_module(name).build(args)
    root.location = Vector(loc) * MM
    root.rotation_euler = rot
    return root


def build(args):
    home = C.COLL
    studio, C.studio = C.studio, lambda *a, **k: None       # one light for the whole scene
    try:
        roots = {"lack-lower": add("lack", args, (0, 0, 0)), "lack-upper": add("lack", args, (0, 0, lack.H))}
        for base, row in ((0.0, LOWER), (lack.H, UPPER)):
            for name, unit in row:
                z = base + (unit - 1) * U
                if name == "c20x":
                    c20x = importlib.import_module("c20x")
                    # on its right side, top to the right: turned a quarter about Y,
                    # its height now across, its width now up
                    roots[name] = add(name, args, (-c20x.H / 2, POST - C20X_AHEAD - c20x.FRONT, z + c20x.W2 + 0.5),
                                      (0.0, D(90), 0.0))
                else:
                    roots[name] = add(name, args, (0.0, POST, z))
                if name == "r720":
                    r720 = importlib.import_module("r720")
                    roots["rpi4"] = add("rpi4", args, (PI[0], PI[1], z + r720.Z1), (0.0, 0.0, D(PI[2])))
        z230 = importlib.import_module("z230")
        roots["z230"] = add("z230", args, (TOWERS, POST, 0.0))
        roots["z440"] = add("z440", args, (TOWERS, POST, z230.H))
        ds918 = importlib.import_module("ds918")
        roots["ds918"] = add("ds918", args, (NAS[0], NAS[1], TOP))
        roots["macmini"] = add("macmini", args, (NAS[0], NAS[1], TOP + ds918.H))
        roots["surfacepro5"] = add("surfacepro5", args, (TABLET[0], TABLET[1], TOP))
        if args.decor:
            decor.build(roots)
    finally:
        C.studio = studio
        C.COLL = home
    obj("floor", box(-2500.0, 2500.0, -2500.0, 2500.0, -1.0, 0.0), ["floor"], None)
    C.studio(centre=(0, 0.15, 0.55), spread=2.0)


def stack_points():
    return C.points([o for o in bpy.data.objects if o.type == "MESH" and o.name != "floor"])


SHOTS = {
    "front": lambda: dict(pts=stack_points(), az=0, el=0, ortho=True, res=(1400, 2000), margin=0.08),
    "hero": lambda: dict(pts=stack_points(), az=-32, el=14, res=(1600, 2000), lens=50, margin=0.3),
    "rear34": lambda: dict(pts=stack_points(), az=145, el=14, res=(1600, 2000), lens=50, margin=0.3),
    "side": lambda: dict(pts=stack_points(), az=90, el=0, ortho=True, res=(1600, 1600), margin=0.1),
    # as the user's photo of the rack: close, from low on the left, on the upper table
    "photo": lambda: dict(pts=C.region(-250.0, 280.0, -330.0, -250.0, 470.0, 850.0), az=-26, el=-4,
                          res=(1400, 1400), lens=35, margin=0.02),
}


if __name__ == "__main__":
    C.run(NAME, build, SHOTS, default="front,hero,rear34",
          extra=lambda ap: (ap.add_argument("--lcd", default="esx-01", help="what the R720's LCD shows"),
                            ap.add_argument("--decor", action="store_true", help="the cables, stickers and figures")))
