"""IKEA LACK side table, the square one, in white: what the rack is built from.

    blender -b --factory-startup -P tools/rack/lack.py -- [--render front,hero]
        [--samples 256] [--scale 1.0] [--out <dir>] [--save] [--gltf <dir>]

55 x 55 cm, 45 cm high: a 50 mm top on four 50 mm square legs, flush with its corners,
each on a felt glide. The legs stand 450 mm apart inside, so a 19-inch box fits between
them and its ears screw to the front legs' faces: eight units under the top (LEG_H; a
ninth would want 400.05 mm of the 400, and nothing slides in that tight).

Origin: under the middle of the footprint, on the floor; the front faces -Y. A rack
scene puts the plane where ears meet posts on the front legs' faces, at y = -S.
Node names: lack (the root), top, leg-1 to leg-4 (front left, front right, back left,
back right).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
from common import box, cyl_z, empty, join, obj, round_corners, tint  # noqa: E402

NAME = "lack"

S = 550.0 / 2                 # half the top's side
TOP = 50.0                    # the top's thickness
LEG = 50.0                    # the legs' side
H = 450.0                     # over all
LEG_H = H - TOP               # under the top: 400 mm, eight units
GLIDE = 1.5                   # the felt glides' thickness


def build(args):
    root = empty(NAME)
    obj("top", round_corners(round_corners(box(-S, S, -S, S, LEG_H, H), 2.0, 2, axis=2), 1.2, 2, axis=0),
        ["lack_white"], root)
    for n, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1)), 1):
        x0, x1 = sorted((sx * S, sx * (S - LEG)))
        y0, y1 = sorted((sy * S, sy * (S - LEG)))
        leg = round_corners(box(x0, x1, y0, y1, GLIDE, LEG_H), 1.2, 2, axis=2)
        glide = cyl_z((x0 + x1) / 2, (y0 + y1) / 2, 14.0, 0.0, GLIDE, 32)
        obj(f"leg-{n}", join(tint(leg, 0), tint(glide, 1)), ["lack_white", "felt"], root)
    C.studio(centre=(0, 0, 0.25), spread=1.4)
    return root


region, model_points = C.region, C.model_points

SHOTS = {
    "front": lambda: dict(pts=region(-S, S, -S, -S, 0, H), az=0, el=0, ortho=True, res=(1200, 1000), margin=0.04),
    "hero": lambda: dict(pts=model_points(), az=-34, el=20, res=(1600, 1600), lens=50, margin=0.05),
}


if __name__ == "__main__":
    C.run(NAME, build, SHOTS, default="front,hero")
