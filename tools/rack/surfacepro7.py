"""Microsoft Surface Pro 7 (2019) in Platinum, standing on its kickstand, the Type Cover
lying in front of it: kolibri.

    blender -b --factory-startup -P tools/rack/surfacepro7.py -- [--render hero,back,side,keys]
        [--samples 256] [--scale 1.0] [--out <dir>] [--save] [--gltf <dir>] [--off]
        [--cover black|platinum]

The tablet is the Surface Pro 5's (surfacepro5.py: the same 292 x 201 x 8.5 mm body,
the 12.3-inch display, the kickstand), with the Pro 7's ports down the right edge, from
the top: USB-C, USB-A, Surface Connect; the headset jack on the left as before.

The Type Cover, black unless --cover platinum: its keys the German layout as Microsoft
prints it, lower case, the function row half high, the glass trackpad, the fold strip
along its back edge where the magnets hold it to the display's bottom bezel; here it
lies flat. Its size (289 x 219 x 4.9 mm), the key pitch (18.3 mm) and the trackpad (102
x 54 mm) are estimates from photos, as is where the USB ports sit on the edge.

Origin: under the middle of the tablet's bottom edge, on the table. Node names:
surfacepro7 (the root), tablet (tipped), kickstand, cover. Lamp: screen.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
from common import K, D, box, empty, obj  # noqa: E402
from clamshell import PC_DE_RETURN, Keys, loft, pc_de, prism, rounded, rr, sign, word  # noqa: E402
import surfacepro5 as S  # noqa: E402

NAME = "surfacepro7"

COVER = (289.0, 219.0, 4.9)    # width, depth, thickness
STRIP = 22.0                   # the fold strip along the back
CP = 18.3
CCAP = 16.0
FN_H = 9.0
TP = (102.0, 54.0, 3.0)
FABRIC = {"black": ("fabric_black", "key_black", "print_white"),
          "platinum": ("fabric_platinum", "key_platinum", "print_dark")}


def pro7_ports():
    """The right edge from the top: USB-C, USB-A, Surface Connect."""
    connect = K.Socket()
    slot = K.rrect(11.0, 2.4, 1.2, 4)
    connect.bore(slot, 0.0, 3.0, "metal", floor="dark")
    connect.box(-4.5, 4.5, 2.6, 3.0, -0.35, 0.35, "gold")
    connect.finish(slot)
    return [(K.usb_c(depth=6.0), 121.0, 7.0), (K.usb_a(gen=3, depth=10.0), 100.0, 11.0), (connect, 52.0, 4.0)]


def build_cover(root, finish):
    """Flat on the table in front of the tablet, its back edge at the tablet's foot."""
    fabric, cap, ink = FABRIC[finish]
    cover = empty("cover", root)
    w, d, t = COVER
    y1 = -S.T - 1.5
    y0 = y1 - d
    r, e = 4.0, 1.6

    def outline(k):
        return rounded(-w / 2 + k, w / 2 - k, y0 + k, y1 - k, r - min(k, r - 0.5), 6, (14, 10))
    prof = [(e * (1 - math.cos(D(a))), e * (1 - math.sin(D(a)))) for a in (0, 30, 60, 90)]
    prof += [(t - e + e * math.sin(D(a)), e * (1 - math.cos(D(a)))) for a in (0, 30, 60, 90)]
    obj("cover-body", loft([[(x, y, z) for x, y in outline(k)] for z, k in prof]), [fabric], cover, smooth=40)
    # the fold strip's crease
    obj("crease", box(-w / 2 + 2.0, w / 2 - 2.0, y1 - STRIP - 0.4, y1 - STRIP + 0.4, t - 0.02, t + 0.03), ["hole"],
        cover)

    row0 = y1 - STRIP - FN_H - (CP - CCAP) - 4 * CP - CCAP - 2.0
    kb = Keys(CP, CCAP, -7.5 * CP, row0, (t, t + 0.9), corner=1.3, round_top=0.25)
    for k, row in pc_de(lower=True).items():
        kb.row(k, row)
    kb.row(0, [(1.25, word("Strg")), (1, word("Fn")), (1, sign("⊞", "c", 4.2)), (1, word("Alt")), (5.25, []),
               (1, word("Alt Gr")), (1, word("Strg"))])
    kb.iso_return((13.5, 1.5), (13.75, 1.25), PC_DE_RETURN)
    kb.arrows(12.0, size=2.6, signs=("◄", "▼", "▲", "►"))
    names = ["Esc"] + [f"F{i}" for i in range(1, 13)] + ["Pos1", "Ende", "Entf"]
    fw = 15 / len(names)
    fy0 = row0 + 4 * CP + CCAP + (CP - CCAP)
    for i, n in enumerate(names):
        x0, x1 = kb.x(i * fw, fw)
        kb.key(x0, x1, fy0, fy0 + FN_H, word(n, "c", 2.4))
    kb.standing_on(cover, cap, ink)

    tw, td, tr = TP
    ty1 = row0 - 9.0
    obj("trackpad", prism(rr(-tw / 2, tw / 2, ty1 - td, ty1, tr, 4), t - 0.3, t + 0.05), ["glass_black"], cover)
    obj("trackpad-rim", box(-tw / 2 - 0.4, tw / 2 + 0.4, ty1 - td - 0.4, ty1 + 0.4, t - 0.02, t + 0.03), ["hole"],
        cover)
    return cover


def extra(ap):
    ap.add_argument("--cover", default="black", choices=sorted(FABRIC))


def build(args):
    root = empty(NAME)
    tablet = empty("tablet", root)
    tablet.rotation_euler = (-D(S.LEAN), 0, 0)
    S.build_tablet(tablet, right=pro7_ports())
    S.build_kickstand(tablet, S.kick_angle())
    build_cover(root, args.cover)
    C.studio(centre=(0, -0.05, 0.08), spread=0.65)
    return root


region, model_points = C.region, C.model_points

SHOTS = {
    "hero": lambda: dict(pts=model_points(), az=-30, el=18, res=(1600, 1200), lens=50, margin=0.06),
    "back": lambda: dict(pts=model_points(), az=150, el=14, res=(1600, 1200), lens=50, margin=0.06),
    "side": lambda: dict(pts=model_points(), az=90, el=0, ortho=True, res=(1600, 1000), margin=0.06),
    "keys": lambda: dict(pts=region(-COVER[0] / 2, COVER[0] / 2, -S.T - 1.5 - COVER[1], -S.T, 0.0, COVER[2]),
                         az=0, el=62, res=(1600, 1100), lens=50, margin=0.03),
}


if __name__ == "__main__":
    C.run(NAME, build, SHOTS, default="hero,back,side,keys", extra=extra)
