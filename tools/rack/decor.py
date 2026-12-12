"""What the rack wears: patch cables, stickers, keychains and the figures standing on it,
as on the user's photo of the rack (concept/projects/rack.webp), which the machines' own
scripts leave out.

    stack.py builds it, decor.build(roots), once every machine stands in place.

Everything here is in the stack's world millimetres. A sticker is parented to the root
of what it is stuck to, keeping where it is, so it comes and goes with that machine or
table. The patch cables are a root of their own, cables, and so are the figures and
keychains, trinkets.

The photo was taken close and from low on the left, so every place and size here is an
estimate, read against the RX1330's drive bays (86.5 mm apart) and the ThinkStation's
optical drive. The Arch logo is drawn as on the photo; the characters on the stickers and acrylic figures are not: each is a figure of
its own, die-cut, in the colours of the one on the photo.

What is where, from the photo:
  - the EdgeSwitch: patch cables in teal, white, light blue, blue, yellow and grey in
    its first two blocks and a few beyond, falling over the lower table's edge and in
    under its top, back over the R720 and down behind;
  - the Supermicro: white and grey cables in IPMI and three network ports and a VGA
    cable, all leaving up and to the left over its handle; a keyring through a vent on
    the left with a yellow fish and a blue figure on it, and one further right with a
    figure in light blue hanging in front of the ThinkStation's drive;
  - the ThinkStation (its case badges are its own, in c20x.py): on the RX1330 in front
    of it, from the left, a clear acrylic name tag (LUCYA and a QR code), the
    Arch logo in copper, a red tiled badge in a chrome frame, a red toadstool on a
    yellow cube, an acrylic standee;
  - the RX1330: a white pixel dinosaur on a bay; a small yellow cube with a green
    toadstool stands on the x3650 M5 in front of its left bays;
  - the x3650 M5: a figure sticker on each blank bay panel, a calico cat over a white
    splash on the media bay;
  - the upper table's front legs: on the right the penguin, and a cat under it; on the
    left a dark picture and a figure in blues.

Node names: cables, trinkets.
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
from common import bbox, box, cyl_y, empty, join, obj, rrect_y, slab  # noqa: E402
import es48lite  # noqa: E402
import lack  # noqa: E402
import rx1330m1  # noqa: E402
import sys5018d  # noqa: E402
import x3650m5  # noqa: E402

POST = -lack.S                 # the front legs' faces
TOP_LOW = lack.H               # the lower table's top: the upper table's units count from it
LIFT = 0.12                    # how far each layer of print stands off what it is on


# ------------------------------------------------------------------ flat shapes, in mm
def ell(cx, cy, rx, ry, rot=0.0, n=32):
    a = math.radians(rot)
    c, s = math.cos(a), math.sin(a)
    return [(cx + rx * math.cos(t) * c - ry * math.sin(t) * s, cy + rx * math.cos(t) * s + ry * math.sin(t) * c)
            for t in (2 * math.pi * k / n for k in range(n))]


def rr(cx, cy, w, h, r, rot=0.0, seg=4):
    r = max(min(r, w / 2.02, h / 2.02), 0.05)
    pts = []
    for qx, qy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for k in range(seg + 1):
            t = math.radians(a0 + 90 * k / seg)
            pts.append((qx * (w / 2 - r) + r * math.cos(t), qy * (h / 2 - r) + r * math.sin(t)))
    a = math.radians(rot)
    c, s = math.cos(a), math.sin(a)
    return [(cx + x * c - y * s, cy + x * s + y * c) for x, y in pts]


def shape(p, grow=0.0):
    """A shape from its description: ("e", cx, cy, rx, ry[, rot]) an ellipse, ("r", cx, cy,
    w, h, r[, rot]) a rounded rectangle, ("p", points) a polygon; grown outward by grow."""
    if p[0] == "e":
        _, cx, cy, rx, ry, *rot = p
        return ell(cx, cy, rx + grow, ry + grow, rot[0] if rot else 0.0)
    if p[0] == "r":
        _, cx, cy, w, h, r, *rot = p
        return rr(cx, cy, w + 2 * grow, h + 2 * grow, r + grow, rot[0] if rot else 0.0)
    return list(p[1])


def area(pts):
    return 0.5 * sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))


def hull(pts):
    """The convex outline round points, counter-clockwise."""
    pts = sorted(set(pts))

    def half(seq):
        out = []
        for p in seq:
            while len(out) > 1 and ((out[-1][0] - out[-2][0]) * (p[1] - out[-2][1])
                                    - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0])) <= 0:
                out.pop()
            out.append(p)
        return out
    lo, hi = half(pts), half(pts[::-1])
    return lo[:-1] + hi[:-1]


def outline(prims, grow):
    """One outline round a group of shapes: the cut line of an acrylic or a charm."""
    return hull([p for s in prims for p in shape(s, grow)])


def moved(pts, at=(0.0, 0.0), s=1.0, rot=0.0):
    a = math.radians(rot)
    c, si = math.cos(a), math.sin(a)
    return [(at[0] + s * (x * c - y * si), at[1] + s * (x * si + y * c)) for x, y in pts]


# ------------------------------------------------------------------ building
class Face:
    """A plane to print on or cut from: the point under (0, 0), its right (u) and its up
    (v). n, out of it toward whoever looks at it, is u x v."""

    def __init__(self, origin, u=(1, 0, 0), v=(0, 0, 1)):
        self.o, self.u, self.v = Vector(origin), Vector(u).normalized(), Vector(v).normalized()
        self.n = self.u.cross(self.v)

    def at(self, x, y, out=0.0):
        return self.o + self.u * x + self.v * y + self.n * out


FRONT = dict(u=(1, 0, 0), v=(0, 0, 1))          # a face looking at -Y, as every front does


class Part:
    """A mesh being put together, with its own materials by name."""

    def __init__(self):
        self.bm = bmesh.new()
        self.mats = []

    def mi(self, name):
        if name not in self.mats:
            self.mats.append(name)
        return self.mats.index(name)

    def add(self, bm, *names):
        """Another bmesh, its material indices standing for names."""
        idx = [self.mi(n) for n in names]
        for f in bm.faces:
            f.material_index = idx[min(f.material_index, len(idx) - 1)]
        self.bm = join(self.bm, bm)
        return self

    def face(self, pts, name):
        f = self.bm.faces.new([self.bm.verts.new(p) for p in pts])
        f.material_index = self.mi(name)

    def prints(self, face, layers, at=(0.0, 0.0), s=1.0, rot=0.0, base=0.0):
        """Flat print on a face: [(shape, material, layer)], each layer LIFT further out,
        the whole scaled by s, turned by rot and moved to at on the face."""
        for p, m, k in layers:
            pts = moved(shape(p) if isinstance(p, tuple) else p, at, s, rot)
            if area(pts) < 0:
                pts = pts[::-1]
            self.face([face.at(x, y, base + LIFT * (k + 1)) for x, y in pts], m)

    def plate(self, face, pts, thick, name):
        """A shape cut from a sheet thick mm: its front in the face, its back behind it."""
        if area(pts) < 0:
            pts = pts[::-1]
        m = self.mi(name)
        fr = [self.bm.verts.new(face.at(x, y)) for x, y in pts]
        bk = [self.bm.verts.new(face.at(x, y, -thick)) for x, y in pts]
        n = len(pts)
        faces = [fr, bk[::-1]] + [[bk[i], bk[(i + 1) % n], fr[(i + 1) % n], fr[i]] for i in range(n)]
        for vs in faces:
            self.bm.faces.new(vs).material_index = m

    def move(self, loc, turn=0.0, lean=0.0):
        """Stood up at the origin, front to -Y: leaned back by lean degrees, turned by turn
        (counter-clockwise from above), moved to loc."""
        bmesh.ops.transform(self.bm, matrix=placement(loc, turn, lean), verts=self.bm.verts)
        return self

    def put(self, name, parent, keep=False):
        """The object, in world millimetres; keep parents it to a root that has moved,
        holding it where it is."""
        ob = obj(name, self.bm, self.mats, None if keep else parent, smooth=30)
        if keep:
            bpy.context.view_layer.update()
            ob.parent = parent
            ob.matrix_parent_inverse = parent.matrix_world.inverted()
        return ob


def placement(loc, turn=0.0, lean=0.0):
    return (Matrix.Translation(Vector(loc)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
            @ Matrix.Rotation(math.radians(-lean), 4, "X"))


def lathe(profile, seg=40):
    """A solid of revolution about Z from (r, z) points, top to bottom, r = 0 at both ends."""
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        if r < 1e-6:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([bm.verts.new((r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg), z))
                          for k in range(seg)])
    for a, b in zip(rings, rings[1:]):
        if len(a) == 1:
            for k in range(seg):
                bm.faces.new([a[0], b[(k + 1) % seg], b[k]])
        elif len(b) == 1:
            for k in range(seg):
                bm.faces.new([a[k], a[(k + 1) % seg], b[0]])
        else:
            for k in range(seg):
                bm.faces.new([a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def loft_y(a, y0, b, y1):
    """A solid between two outlines (x, z) of as many points, at y0 and y1."""
    bm = bmesh.new()
    ra = [bm.verts.new((x, y0, z)) for x, z in a]
    rb = [bm.verts.new((x, y1, z)) for x, z in b]
    n = len(a)
    bm.faces.new(ra)
    bm.faces.new(rb[::-1])
    for k in range(n):
        bm.faces.new([ra[k], ra[(k + 1) % n], rb[(k + 1) % n], rb[k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def extent(*roots):
    """The highest top and the furthest back of everything under these roots, in world
    mm: what a cable lying over them and down behind them has to clear."""
    top = back = -1e9
    for root in roots:
        for ob in root.children_recursive:
            if ob.type != "MESH":
                continue
            for c in ob.bound_box:
                v = ob.matrix_world @ Vector(c) / C.MM
                top, back = max(top, v.z), max(back, v.y)
    return top, back


def world(root, x, y, z):
    """A point given in a root's own millimetres, in the world's."""
    return (root.matrix_world @ (Vector((x, y, z)) * C.MM)) / C.MM


# ------------------------------------------------------------------ stickers
def tux():
    """The penguin, sitting, about 46 x 57 mm, on a white die-cut border."""
    body = [("e", 0, 24, 17, 22), ("e", 0, 45, 11.5, 11), ("e", -14.5, 20, 5, 13, -22), ("e", 14.5, 20, 5, 13, 22)]
    feet = [("e", -11, 4, 11, 4.8, 8), ("e", 11, 4, 11, 4.8, -8)]
    out = [(shape(p, 1.8), "vinyl_white", 0) for p in body + feet]
    out += [(p, "vinyl_black", 1) for p in body]
    out += [(("e", 0, 20, 12, 17), "vinyl_white", 2),
            (("e", -3.7, 46.5, 3.3, 4.3), "vinyl_white", 2), (("e", 3.7, 46.5, 3.3, 4.3), "vinyl_white", 2),
            (("e", -3.1, 46.0, 1.5, 2.2), "vinyl_black", 3), (("e", 3.1, 46.0, 1.5, 2.2), "vinyl_black", 3),
            (("e", 0, 40.3, 6.6, 3.1), "vinyl_amber", 3)]
    out += [(p, "vinyl_amber", 3) for p in feet]
    return out


def cat(calico=False):
    """A cat lying as a loaf, 24 x 16 mm, outlined in black, on a white border."""
    body = [("r", 0, 6.5, 24, 13, 6.4), ("e", -8.3, 12.6, 2.8, 3.6, 20), ("e", 8.3, 12.6, 2.8, 3.6, -20)]
    out = [(shape(p, 1.5), "vinyl_white", 0) for p in body]
    out += [(shape(p, 0.5), "vinyl_black", 1) for p in body]
    out += [(p, "vinyl_white", 2) for p in body]
    out += [(("e", 4.5, 8.2, 4.0, 3.0, -10), "vinyl_black", 3), (("e", 8.3, 12.8, 2.0, 2.7, -20), "vinyl_black", 3),
            (("e", -4.6, 6.0, 0.7, 0.9), "vinyl_black", 3), (("e", -0.6, 6.0, 0.7, 0.9), "vinyl_black", 3)]
    if calico:
        out.append((("e", -7.5, 3.6, 3.0, 2.2, 10), "vinyl_orange", 3))
    return out


def figure(hair, suit, accent):
    """A standing figure as a die-cut sticker, 26 x 63 mm: not the character on the photo,
    only its colours."""
    hair_p = [("e", 0, 52, 10.6, 10.2), ("r", 0, 45, 19, 10, 4)]
    head = ("e", 0, 50, 9.0, 9.5)
    torso = ("r", 0, 30, 14, 20, 5)
    arms = [("r", -8.6, 30, 4.4, 19, 2.2, -6), ("r", 8.6, 30, 4.4, 19, 2.2, 6)]
    legs = [("r", -3.4, 11, 6.0, 22, 2.8), ("r", 3.4, 11, 6.0, 22, 2.8)]
    sil = hair_p + [head, torso] + arms + legs
    out = [(shape(p, 1.6), "vinyl_white", 0) for p in sil]
    out += [(shape(p, 0.35), "vinyl_navy", 1) for p in sil]
    out += [(p, suit, 2) for p in [torso] + arms + legs]
    out += [(p, hair, 3) for p in hair_p]
    out += [(("r", 0, 34, 10, 2.2, 1.0), accent, 3), (("r", -3.4, 4.5, 5.0, 2.2, 1.0), accent, 3),
            (("r", 3.4, 4.5, 5.0, 2.2, 1.0), accent, 3),
            (("e", 0, 48.5, 6.6, 7.0), "vinyl_skin", 4),
            (("e", -2.4, 48.5, 0.9, 1.3), "vinyl_black", 5), (("e", 2.4, 48.5, 0.9, 1.3), "vinyl_black", 5)]
    return out


# a long-neck of its own, standing in for the game's dinosaur on the photo
DINO = ["..........XXX.",
        "..........X.XX",
        "..........XX..",
        ".........XX...",
        ".........XX...",
        "...XXXXXXXX...",
        "..XXXXXXXXX...",
        ".XXXXXXXXXX...",
        "XX.XXXXXXX....",
        "...XX..XX.....",
        "...XX..XX....."]


def dino(px=1.25):
    """A pixel dinosaur, white on a black border, its feet at y = 0."""
    out = []
    rows = len(DINO)
    for r, line in enumerate(DINO):
        for c, ch in enumerate(line):
            if ch == "X":
                x, y = c * px, (rows - 1 - r) * px
                out.append((("p", [(x - 0.45, y - 0.45), (x + px + 0.45, y - 0.45), (x + px + 0.45, y + px + 0.45),
                                   (x - 0.45, y + px + 0.45)]), "vinyl_black", 0))
                out.append((("p", [(x, y), (x + px, y), (x + px, y + px), (x, y + px)]), "vinyl_white", 1))
    return out


def splash(seed=7):
    """A white brushed patch with black flecks, 30 x 21 mm."""
    rnd = random.Random(seed)
    out = [(("r", 0, 0, 30, 21, 2.5), "vinyl_white", 0)]
    for _ in range(34):
        x, y = rnd.uniform(-13, 13), rnd.uniform(-8.5, 8.5)
        out.append((("e", x, y, rnd.uniform(0.2, 0.9), rnd.uniform(0.15, 0.4), rnd.uniform(0, 180)), "vinyl_black", 1))
    return out


def picture():
    """A dark picture sticker, 22 x 32 mm, about its middle: a pale winged figure on navy,
    a line of print under it."""
    return [(("r", 0, 0, 22, 32, 1.5), "vinyl_white", 0), (("r", 0, 1.0, 19, 27, 0.8), "vinyl_navy", 1),
            (("e", 0, 6.5, 2.6, 2.8), "vinyl_pale", 2), (("r", 0, -0.5, 4.4, 10, 1.8), "vinyl_pale", 2),
            (("e", -5.5, 3.0, 5.5, 2.0, 28), "vinyl_lilac", 2), (("e", 5.5, 3.0, 5.5, 2.0, -28), "vinyl_lilac", 2),
            (("r", 0, -13.0, 15, 1.6, 0.6), "vinyl_white", 2)]


def stickers(roots):
    # the upper table's right front leg: the penguin, right of the Supermicro's ear, and
    # a cat under it
    leg = Face((251.8, POST, 740.0), **FRONT)
    p = Part()
    p.prints(leg, tux(), s=0.97)
    p.prints(leg, cat(), at=(1.0, -22.0), s=1.05)
    p.put("sticker-tux", roots["lack-upper"], keep=True)

    # its left front leg, left of the ears: a dark picture sticker beside the Supermicro,
    # a figure in blues lower down
    leg = Face((-259.5, POST, 0.0), **FRONT)
    p = Part()
    p.prints(leg, picture(), at=(0.0, 800.0))
    p.prints(leg, figure("vinyl_blue", "vinyl_navy", "vinyl_sky"), at=(0.0, 690.0), s=0.62)
    p.put("sticker-left-leg", roots["lack-upper"], keep=True)

    # the x3650 M5: a figure on each blank panel (bays 8 to 15), a cat over a white
    # splash on the media bay
    m5 = roots["x3650m5"]
    z0 = world(m5, 0, 0, 0).z
    fy = POST + x3650m5.FRONT + 0.25
    for k, (hair, suit, accent) in enumerate((("vinyl_sky", "vinyl_pale", "vinyl_red"),
                                             ("vinyl_black", "vinyl_purple", "vinyl_green"))):
        cx = x3650m5.BAYS[0] + (8 + 4 * k + 2) * x3650m5.PITCH + 7.0
        p = Part()
        p.prints(Face((cx, fy - 0.05, z0 + 11.0), **FRONT), figure(hair, suit, accent), s=0.95)
        p.put(f"sticker-figure-{k + 1}", m5, keep=True)
    media = Face((104.0, POST + x3650m5.FRONT + 0.35, z0 + 62.0), **FRONT)
    p = Part()
    p.prints(media, splash(), at=(-8.0, 0.0))
    p.prints(media, cat(calico=True), at=(4.0, -7.5), s=0.95, base=2 * LIFT)
    p.put("sticker-cat", m5, keep=True)

    # the RX1330: a pixel dinosaur on the third bay of the lower row
    rx = roots["rx1330m1"]
    p = Part()
    p.prints(Face((-27.0, POST - 11.0 - 1.4, world(rx, 0, 0, 0).z + 4.0), **FRONT), dino())
    p.put("sticker-dino", rx, keep=True)


# ------------------------------------------------------------------ trinkets
def charm(prims, layers, thick, border, material="acrylic"):
    """A shape cut round prims (grown by border) from a sheet, the print on its front; stood
    up at the origin, front to -Y. Returns the part and its top."""
    p = Part()
    face = Face((0, 0, 0), **FRONT)
    cut = outline(prims, border)
    p.plate(face, cut, thick, material)
    p.prints(face, layers)
    return p, max(y for _, y in cut)


def keyring(centre, r=12.0, wire=0.9):
    cx, cy, cz = centre
    path = [(cx + r * math.sin(a), cy, cz + r * math.cos(a)) for a in (2 * math.pi * k / 40 for k in range(40))]
    return C.tube(path, wire, 8, closed=True)


def chain(top, links, pitch=3.4):
    """Small links hanging from top, each turned a quarter from the last; returns them and
    where the last ends."""
    x, y, z = top
    parts = []
    for k in range(links):
        cz = z - pitch * (k + 0.5)
        r = pitch * 0.62
        if k % 2:
            path = [(x + r * 0.55 * math.sin(a), y, cz + r * math.cos(a)) for a in (2 * math.pi * j / 16 for j in range(16))]
        else:
            path = [(x, y + r * 0.55 * math.sin(a), cz + r * math.cos(a)) for a in (2 * math.pi * j / 16 for j in range(16))]
        parts.append(C.tube(path, 0.45, 6, closed=True))
    return parts, z - pitch * links


def figure_charm(hair, suit, skin="vinyl_skin", pose="sit"):
    """An acrylic charm of a figure, about 24 x 46 mm: colours only, no character."""
    if pose == "sit":
        prims = [("e", 0, 35, 9.4, 9), ("e", 0, 33, 8, 8.5), ("r", 0, 28, 17, 7, 3), ("r", 0, 17, 13, 16, 5),
                 ("r", 0, 6, 18, 9, 4), ("r", -7.5, 17, 4, 13, 2, -10), ("r", 7.5, 17, 4, 13, 2, 10)]
        layers = [(shape(p, 0.8), "vinyl_white", 0) for p in prims]
        layers += [(shape(p, 0.3), "vinyl_navy", 1) for p in prims]
        layers += [(p, suit, 2) for p in prims[3:]]
        layers += [(prims[0], hair, 3), (prims[2], hair, 3), (("e", 0, 32, 6, 6.2), skin, 4),
                   (("e", -2.1, 32, 0.8, 1.1), "vinyl_black", 5), (("e", 2.1, 32, 0.8, 1.1), "vinyl_black", 5)]
    else:
        prims = [("e", 0, 41, 7.6, 7.8), ("r", 0, 25, 11, 22, 4), ("r", -3, 8, 5, 16, 2, 8), ("r", 3.5, 8, 5, 16, 2, -12),
                 ("r", 8, 33, 4, 14, 2, -35), ("e", -1, 44, 9, 6.5, 15)]
        layers = [(shape(p, 0.8), "vinyl_white", 0) for p in prims]
        layers += [(shape(p, 0.3), "vinyl_navy", 1) for p in prims]
        layers += [(p, suit, 2) for p in prims[1:5]]
        layers += [(prims[5], hair, 3), (("e", 0.6, 40, 5.4, 5.4), skin, 4), (("r", 0, 28, 9, 2, 0.8), "vinyl_sky", 3)]
    return charm(prims, layers, 3.0, 1.8)


def fish():
    """A round yellow fish with a white wing, facing left: a rubber charm."""
    p = Part()
    face = Face((0, 0, 0), **FRONT)
    p.plate(face, ell(0, 0, 11, 9), 5.0, "toy_yellow")
    p.prints(face, [(("e", 5.5, 6.5, 5.5, 3.6, -30), "vinyl_white", 0), (("e", -4.8, 2.4, 3.0, 3.4), "vinyl_white", 0),
                    (("e", -5.4, 2.3, 1.4, 2.0), "vinyl_black", 1), (("e", -9.6, -2.4, 2.2, 2.8), "vinyl_red", 0)])
    return p


def toy_cube(edge):
    """A yellow toy cube, its edges rounded, a raised square on its front; its base
    centred at the origin. Plain on purpose: the one on the photo is a game's prop, so
    this keeps only its colour and size."""
    h = edge / 2
    bm = bbox(-h, h, -h, h, 0.0, edge, edge * 0.08, 3)
    w = h * 0.62
    pad = bbox(-w, w, -h - edge * 0.04, -h + 0.5, h - w, h + w, edge * 0.05, 2)
    return join(C.tint(bm, 0), C.tint(pad, 1))


def mushroom(cap_r, cap, spot):
    """A toadstool: a cream stem, a domed cap, white spots on the cap; its foot at the
    origin. Returns the part."""
    p = Part()
    sr = cap_r * 0.55
    sh = cap_r * 0.75
    p.add(lathe([(0, sh), (sr * 0.95, sh), (sr, sh * 0.5), (sr * 0.92, 0), (0, 0)], 32), "toy_cream")
    prof = [(cap_r * math.sin(math.radians(a)), sh * 0.8 + cap_r * 0.95 * math.cos(math.radians(a))) for a in range(0, 91, 10)]
    prof.append((cap_r * 0.5, sh * 0.8 - 0.3))
    prof.append((0, sh * 0.8 - 0.3))
    p.add(lathe(prof, 40), cap)
    centre = Vector((0, 0, sh * 0.8))
    for el, az, s in ((0, 0, 0.36), (55, -90, 0.3), (60, -150, 0.26), (60, -30, 0.26), (70, 150, 0.24), (70, 30, 0.24)):
        n = Vector((math.sin(math.radians(el)) * math.cos(math.radians(az)),
                    math.sin(math.radians(el)) * math.sin(math.radians(az)), math.cos(math.radians(el))))
        at = centre + Vector((n.x * cap_r, n.y * cap_r, n.z * cap_r * 0.95))
        sp = lathe([(0, 0.5), (cap_r * s * 0.7, 0.35), (cap_r * s, 0), (0, -0.5)], 20)
        rot = n.to_track_quat("Z", "Y").to_matrix().to_4x4()
        bmesh.ops.transform(sp, matrix=Matrix.Translation(at) @ rot, verts=sp.verts)
        p.add(sp, spot)
    return p


def tiled_badge():
    """A chrome frame, 56 x 60 mm, round a hole, ten red enamel tiles on it in a ring of
    three by four; front at y = 0, foot at z = 0."""
    p = Part()
    frame = C.round_corners(slab(-28, 28, 0, 60, 0, 3.5, [(-8, 8, 19, 41)], 0), 7.0, 4)
    p.add(frame, "chrome")
    w, h, g = (51.6 - 2 * 2.2) / 3, (55.6 - 3 * 2.2) / 4, 2.2
    for col in range(3):
        for row in range(4):
            if col == 1 and row in (1, 2):
                continue
            x0 = -25.8 + col * (w + g)
            z0 = 2.2 + row * (h + g)
            corner = col != 1 and row in (0, 3)
            p.add(rrect_y(x0, x0 + w, z0, z0 + h, 4.5 if corner else 1.2, -0.5, 0.2, 4), "enamel_red")
    return p


def arch_a():
    """The Arch Linux logo cut from copper, 42 x 74 mm, 1.2 mm sheet: a tall A, its sides
    drawn in, the arch at its foot flaring out to the ground."""
    side = [(21.0 * t ** 1.18, 74.0 * (1 - t)) for t in (i / 12 for i in range(13))]
    arch = [(11.5, 0.0), (9.4, 1.2), (8.0, 3.4), (7.3, 7.0), (6.8, 12.0), (5.9, 18.0), (4.5, 23.5),
            (2.6, 27.6), (0.0, 30.0)]
    pts = side + arch + [(-x, y) for x, y in arch[-2::-1]] + [(-x, y) for x, y in side[-1:0:-1]]
    p = Part()
    p.plate(Face((0, 0, 0), **FRONT), pts, 1.2, "copper")
    return p


def name_tag(parent, loc, turn, lean):
    """A clear acrylic tag standing on its edge, 44 x 54 mm: a winged emblem, LUCYA, and a
    QR pattern (not a working code)."""
    p = Part()
    face = Face((0, 0, 0), **FRONT)
    p.plate(face, rr(0, 27, 44, 54, 3), 3.0, "acrylic")
    wing = [(0, 0), (-4, 3), (-14, 10), (-9, 4.5), (-16, 5), (-8, 1), (-12, -1)]
    ink = [(("p", moved(wing, (-6, 42))), "print_dark", 0), (("p", moved([(-x, y) for x, y in wing], (-6, 42))), "print_dark", 0),
           (("p", [(-6, 47), (-8.2, 42), (-6, 36), (-3.8, 42)]), "print_dark", 0)]
    rnd = random.Random(1954)
    cell, n = 0.72, 21
    qx, qy = 2.0, 4.0
    for r in range(n):
        for c in range(n):
            finder = any(r0 <= r < r0 + 7 and c0 <= c < c0 + 7 for r0, c0 in ((0, 0), (0, n - 7), (n - 7, 0)))
            if finder:
                rr_, cc = (r % 7 if r < 7 else (r - (n - 7)) % 7), (c % 7 if c < 7 else (c - (n - 7)) % 7)
                on = rr_ in (0, 6) or cc in (0, 6) or (2 <= rr_ <= 4 and 2 <= cc <= 4)
            else:
                on = rnd.random() < 0.48
            if on:
                x, y = qx + c * cell, qy + (n - 1 - r) * cell
                ink.append((("p", [(x, y), (x + cell, y), (x + cell, y + cell), (x, y + cell)]), "print_dark", 0))
    p.prints(face, ink)
    p.move(loc, turn, lean)
    p.put("name-tag", parent)
    m = placement(loc, turn, lean)
    t = C.text("name-tag-text", "LUCYA", 6.4, parent, m @ Vector((-10.0, -0.25, 8.0)), "print_dark",
               shear=0.0, track=1.08)
    t.rotation_euler = (math.radians(90 - lean), 0, math.radians(turn))


def trinkets(roots):
    root = empty("trinkets")
    top = world(roots["rx1330m1"], 0, 0, rx1330m1.Z1).z          # what stands on the RX1330 stands here

    # left to right in front of the ThinkStation, on the RX1330
    name_tag(root, (-95.0, -276.0, top), -24.0, 2.0)
    arch_a().move((-10.0, -262.0, top), 0.0, 4.0).put("copper-a", root)
    tiled_badge().move((55.0, -264.0, top), -4.0, 3.0).put("tiled-badge", root)
    Part().add(toy_cube(28.0), "toy_yellow", "vinyl_amber").move((110.0, -271.5, top), -8.0).put("cube", root)
    mushroom(12.0, "toy_red", "vinyl_white").move((110.0, -271.5, top + 28.0), -8.0).put("mushroom", root)

    # the standee: a clear base, a figure in lilac, a dark jacket, glasses, a pink bubble
    base = Part().add(bbox(-25, 25, -9, 9, 0, 4, 1.2, 2), "acrylic")
    base.move((172.0, -270.0, top), -12.0).put("standee-base", root)
    prims = [("e", 0, 44, 21, 19), ("e", -14, 26, 9, 18, 10), ("e", 15, 28, 8, 16, -12),
             ("e", -9, 63, 7, 4, 35), ("e", 9, 63, 7, 4, -35), ("r", 0, 13, 30, 26, 8)]
    layers = [(shape(p, 0.8), "vinyl_white", 0) for p in prims]
    layers += [(shape(p, 0.3), "vinyl_navy", 1) for p in prims]
    layers += [(prims[0], "vinyl_lilac", 2), (prims[1], "vinyl_lilac", 2), (prims[2], "vinyl_lilac", 2),
               (prims[3], "vinyl_purple", 2), (prims[4], "vinyl_purple", 2), (prims[5], "vinyl_navy", 2),
               (("e", 3, 40, 11, 10), "vinyl_skin", 3), (("r", 3, 46, 24, 3.0, 1.2), "vinyl_black", 4),
               (("e", 13, 31, 5.5, 5.5), "vinyl_pink", 4), (("r", 0, 25, 14, 3, 1.4), "vinyl_white", 3)]
    st, _ = charm(prims, layers, 3.0, 2.2)
    st.move((172.0, -268.5, top + 2.0), -12.0).put("standee", root)

    # in front of the RX1330's left bays, on the x3650 M5: a small cube and a green mushroom
    m5_top = world(roots["x3650m5"], 0, 0, x3650m5.Z1).z
    Part().add(toy_cube(16.0), "toy_yellow", "vinyl_amber").move((-197.0, -295.5, m5_top), 5.0).put(
        "small-cube", root)
    mushroom(7.0, "toy_green", "vinyl_white").move((-197.0, -295.5, m5_top + 16.0), 5.0).put("small-mushroom", root)

    # keyrings through the Supermicro's lowest vents, hanging in front of the ThinkStation
    sm = world(roots["sys5018d"], 0, sys5018d.FRONT, 0)
    y = sm.y - 1.2
    hook = sm.z + 6.0
    for name, x, hangs in (("keys-left", -80.0, (("fish", -5.0, 1, -14.0), ("blue", 3.0, 4, 6.0))),
                           ("keys-right", 88.0, (("sky", 0.0, 4, 0.0),))):
        ring = keyring((x, y, hook - 12.0), 12.0)
        Part().add(ring, "chrome").put(f"{name}-ring", root)
        for kind, dx, links, swing in hangs:
            links_, end = chain((x + dx, y, hook - 23.0), links)
            Part().add(join(*links_), "chrome").put(f"{name}-{kind}-chain", root)
            if kind == "fish":
                f = fish()
                f.move((x + dx, y - 2.5, end - 9.0), swing)
                f.put(f"{name}-fish", root)
                continue
            if kind == "blue":
                ch, ctop = figure_charm("vinyl_navy", "vinyl_blue", pose="stand")
            else:
                ch, ctop = figure_charm("vinyl_sky", "vinyl_pale")
            ch.move((x + dx, y - 1.5, end - ctop - 0.6), swing)
            ch.put(f"{name}-{kind}-charm", root)
    return root


# ------------------------------------------------------------------ patch cables
CABLE_R = 2.9
CABLE_STEP = 5.0               # mm between a cable's rings in its bends; C.thin drops the rest


def rj45_plug(x, y, z, sg, colour):
    """An RJ45 plug in a jack whose face is at y and whose middle is (x, z), its latch up
    (sg 1) or down: the clear body standing out 10 mm, the boot over it with its hood on
    the latch's side, tapering to the cable 26 mm out. Returns the part and where the
    cable leaves it."""
    p = Part()
    zb = (-4.4, 2.4) if sg > 0 else (-2.4, 4.4)
    zl = (2.4, 3.6) if sg > 0 else (-3.6, -2.4)
    p.add(box(x - 5.75, x + 5.75, y - 10.0, y + 6.0, z + zb[0], z + zb[1]), "plug_clear")
    p.add(box(x - 3.0, x + 3.0, y - 10.0, y + 2.0, z + zl[0], z + zl[1]), "plug_clear")
    a = [(x + u, z + 0.9 * sg + v) for u, v in rr(0, 0, 13.6, 10.8, 2.2)]
    b = [(x + u, z + v) for u, v in rr(0, 0, 6.4, 6.4, 3.1)]
    p.add(loft_y(a, y - 8.5, b, y - 26.0), colour)
    return p, (x, y - 26.0, z)


def vga_plug(x, y, z):
    """A VGA cable's plug: its blue hood and two thumbscrews; returns the part and where
    the cable leaves it."""
    p = Part()
    p.add(bbox(x - 15.5, x + 15.5, y - 16.0, y + 0.2, z - 7.5, z + 7.5, 2.0, 2), "port_blue")
    for sx in (-1, 1):
        p.add(cyl_y(x + sx * 12.6, z, 2.6, y - 9.0, y + 0.2, 20), "zinc")
    p.add(loft_y([(x + u, z + v) for u, v in rr(0, 0, 14.0, 9.0, 3.0)], y - 16.0,
                 [(x + u, z + v) for u, v in rr(0, 0, 8.0, 8.0, 3.9)], y - 26.0), "cable_black")
    return p, (x, y - 26.0, z)


SWITCH_CABLES = [(1, "cable_teal"), (2, "cable_yellow"), (3, "cable_white"), (4, "cable_teal"), (5, "cable_sky"),
                 (6, "cable_white"), (7, "cable_white"), (8, "cable_blue"), (9, "cable_blue"), (10, "cable_yellow"),
                 (11, "cable_white"), (12, "cable_sky"), (13, "cable_yellow"), (14, "cable_white"),
                 (15, "cable_white"), (16, "cable_grey"), (17, "cable_grey"), (19, "cable_sky"), (20, "cable_blue"),
                 (21, "cable_white"), (25, "cable_teal")]


def switch_ports():
    """Each RJ45 port of the switch: number -> (x, z, latch), its own millimetres; the odd
    ones are the top row, latch up."""
    out = {}
    zc = sum(es48lite.ROW_Z) / 2
    for b, (x0, x1) in enumerate(es48lite.BLOCKS):
        for c in range(6):
            cx = x0 + (c + 0.5) * (x1 - x0) / 6
            out[b * 12 + 2 * c + 1] = (cx, zc + 6.15, 1)
            out[b * 12 + 2 * c + 2] = (cx, zc - 6.15, -1)
    return out


def cables(roots):
    root = empty("cables")
    rnd = random.Random(48)
    sw = roots["es48lite"]
    fy = world(sw, 0, es48lite.FRONT + 0.4, 0).y
    z0 = world(sw, 0, 0, 0).z
    ports = switch_ports()
    # the switch: each cable stands out of its jack and falls over the lower table's front
    # edge, turns in under its top, runs back over the R720 side by side with the rest
    # and goes down behind the machines to the floor
    under = lack.LEG_H                       # the lower table top's underside
    shelf, back = extent(roots["r720"], roots["x3650m3"], roots["case3u"])
    order = sorted(range(len(SWITCH_CABLES)), key=lambda k: ports[SWITCH_CABLES[k][0]][0])
    for k, (n, colour) in enumerate(SWITCH_CABLES):
        x, z, sg = ports[n]
        z += z0
        plug, (sx, sy, sz) = rj45_plug(x, fy, z, sg, colour)
        lane = order.index(k)
        bx = -62.0 + lane * 6.4              # its place in the run under the top
        hi = 7.0 if sg > 0 else 0.0          # the top row's cables ride over the bottom's
        drop = rnd.uniform(0.0, 26.0)
        edge = POST - 6.0 - CABLE_R - rnd.uniform(0.0, 12.0) - hi
        path = C.spline([(sx, sy, sz), (sx, sy - 12.0 - hi, sz - 2.0),
                         (sx + rnd.uniform(-3, 3), edge - 4.0, TOP_LOW - 8.0 - drop * 0.3),
                         (sx + rnd.uniform(-4, 4), edge, TOP_LOW - 36.0 - drop * 0.5),
                         (sx * 0.7 + bx * 0.3, POST - 8.0 - hi * 0.5, under - 24.0 - drop * 0.6),
                         (sx * 0.25 + bx * 0.75, POST + 36.0, under - 12.0 - hi),
                         (bx, POST + 150.0, under - 26.0 - hi),
                         (bx, POST + 330.0, shelf + CABLE_R + 0.6 + hi),
                         (bx, back - 10.0, shelf + CABLE_R + 0.6 + hi),
                         (bx, back + 18.0 + hi, shelf - 24.0),
                         (bx, back + 22.0 + hi, 90.0),
                         (bx + rnd.uniform(-6, 6), back + 48.0 + hi, CABLE_R + 0.2),
                         (bx * 1.3 + rnd.uniform(-10, 10), back + 170.0, CABLE_R + 0.2)], CABLE_STEP)
        plug.add(C.tube(C.thin(path), CABLE_R, 8), colour)
        plug.put(f"cable-switch-{n}", root)

    # the Supermicro: IPMI and three network ports, and VGA, all up and away to the left
    # over its handle, back past the upper table's left leg under its top
    sm = roots["sys5018d"]
    fy = world(sm, 0, sys5018d.FRONT + 0.6, 0).y
    z0 = world(sm, 0, 0, 0).z
    lx, lz = sys5018d.LAN_X, sys5018d.LAN_Z
    runs = [((sys5018d.IPMI[0], sys5018d.IPMI[1], 1), "cable_white"),
            ((lx[0], lz[0], 1), "cable_white"), ((lx[0], lz[1], -1), "cable_grey"),
            ((lx[1], lz[0], 1), "cable_white")]
    ceiling = TOP_LOW + lack.LEG_H
    for k, ((x, z, sg), colour) in enumerate(runs + [("vga", "cable_black")]):
        if colour == "cable_black":
            x, z = sys5018d.VGA
            plug, (sx, sy, sz) = vga_plug(x, fy - 1.5, z + z0)
            r = 3.4
        else:
            plug, (sx, sy, sz) = rj45_plug(x, fy, z + z0, sg, colour)
            r = CABLE_R
        dz = k * 2.6
        path = C.spline([(sx, sy, sz), (sx - 6.0, sy - 16.0, sz + 6.0),
                         (sx - 40.0 - k * 6.0, sy - 30.0, ceiling - 40.0 + dz),
                         (-190.0 - k * 3.0, POST - 30.0 - k * 2.0, ceiling - 22.0 + dz * 0.5),
                         (-lack.S - 8.0, POST - 16.0, ceiling - 14.0 + dz * 0.3),
                         (-lack.S - 8.0, POST + 40.0, ceiling - 12.0 + dz * 0.2),
                         (-lack.S - 8.0, POST + 95.0, ceiling - 12.0 + dz * 0.2)], CABLE_STEP)
        plug.add(C.tube(C.thin(path), r, 8), colour)
        plug.put(f"cable-supermicro-{k + 1}", root)
    return root


# ------------------------------------------------------------------ all of it
def build(roots):
    """roots: each machine's root by its node name, the tables as lack-lower and
    lack-upper."""
    bpy.context.view_layer.update()
    C.collection("decor")
    stickers(roots)
    trinkets(roots)
    cables(roots)
