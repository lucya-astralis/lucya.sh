"""Connectors, built once to their standards and shared by every model under tools/.
The rack's models moved to forma, with the original of this file; this copy stays for
tools/laptop until the laptop follows, and a change to one goes to the other.

    import connectors as K
    s = K.usb_a(gen=3)                    # one socket, in its own frame
    K.place(s, (x, y, z), facing="+Y")    # onto a panel, in place
    s.cut                                 # the rectangles the panel leaves open for it
    s.outline                             # the opening itself, for a boolean cut
    s.ports                               # where a cable goes in, one entry per opening

A socket is built in millimetres in its own frame: the panel's outer face is the plane
y = 0, the opening faces -Y and is centred on x = z = 0, x runs to the right and z up as
seen looking into it, and what lies behind the panel is at y > 0. place() spins it about
that axis (counter-clockwise as seen from outside, for a port standing on end), turns it
to face -Y, +Y, -X or +X and moves it; s.cut and s.outline follow, in the panel's own
(across, z), across being x on a -Y or +Y face and y on a -X or +X face.

Faces carry the index of a role in ROLES, not a material: each model maps the roles onto
its own materials. "panel" is the collar that closes a rectangular cut round a shaped
opening, flush with the panel's face, so it takes the panel's material.

What the standards fix and the eye can see is kept: the openings (USB A 12.5 x 5.12,
USB-C 8.34 x 2.56, HDMI A 14 x 4.55, HDMI D 6.4 x 2.8, DisplayPort 16.1 x 4.76, the RJ45 jack 11.7 wide, the SFP cage 13.7 x 8.6,
the D-sub E shell with its 24.99 mm screw pitch), the tongues, how many contacts and at
what pitch, the HD-15 and DE-9 grids, the IEC 60320 C14 and C8 inlets. Depths and what
sits further in are typical, not exact.

s.ports lists the openings a cable or a module goes into, for whatever lists or draws
them later (common.ports() names them on a model, export_web.py writes them beside the
glTF). One entry per opening, in the order the socket built them (a block row by row
from the top, each row from the left as seen looking in): kind ("rj45", "sfp",
"usb-a", "vga", "c14", …), at (the opening's centre on the panel's face), rot (the
port's own frame as the rows of a 3 x 3: x across, y into the panel, z up as seen
looking in), size (the opening's w, h) and leds (role, (dx, dz) from the centre, (w, h))
for the light windows beside it. place() moves at and turns rot with the socket; size
and leds stay in the port's frame. Card slots and lock slots are not ports.
"""
import functools
import math

import bmesh

ROLES = ("metal", "dark", "plastic", "gold", "blue", "teal", "red", "white", "panel",
         "led_link", "led_activity", "led_link-100", "led_link-off")


# ------------------------------------------------------------------ outlines (x, z), counter-clockwise
def _clean(pts):
    out = []
    for p in pts:
        if not out or abs(p[0] - out[-1][0]) > 1e-6 or abs(p[1] - out[-1][1]) > 1e-6:
            out.append(p)
    if len(out) > 1 and abs(out[0][0] - out[-1][0]) < 1e-6 and abs(out[0][1] - out[-1][1]) < 1e-6:
        out.pop()
    return out


def rect(w, h, cx=0.0, cz=0.0):
    return [(cx - w / 2, cz - h / 2), (cx + w / 2, cz - h / 2), (cx + w / 2, cz + h / 2), (cx - w / 2, cz + h / 2)]


def rrect(w, h, r, seg=4, cx=0.0, cz=0.0):
    r = min(r, w / 2, h / 2)
    if r <= 1e-6:
        return rect(w, h, cx, cz)
    pts = []
    for ox, oz, a0 in ((w / 2 - r, -h / 2 + r, -90), (w / 2 - r, h / 2 - r, 0),
                       (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            pts.append((cx + ox + r * math.cos(a), cz + oz + r * math.sin(a)))
    return _clean(pts)


def circle(r, n=24, cx=0.0, cz=0.0):
    return [(cx + r * math.cos(2 * math.pi * i / n), cz + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def _unit(x, z):
    d = math.hypot(x, z)
    return x / d, z / d


def offset(pts, d):
    """A convex outline grown by d (shrunk if d < 0), its corners mitred."""
    n, out = len(pts), []
    for i in range(n):
        (ax, az), (bx, bz), (cx, cz) = pts[i - 1], pts[i], pts[(i + 1) % n]
        e1, e2 = _unit(bx - ax, bz - az), _unit(cx - bx, cz - bz)
        n1, n2 = (e1[1], -e1[0]), (e2[1], -e2[0])
        k = d / max(1e-9, 1 + n1[0] * n2[0] + n1[1] * n2[1])
        out.append((bx + (n1[0] + n2[0]) * k, bz + (n1[1] + n2[1]) * k))
    return out


def fillet(pts, r, seg=3):
    """A convex outline with every corner rounded to r."""
    n, out = len(pts), []
    for i in range(n):
        (ax, az), (bx, bz), (cx, cz) = pts[i - 1], pts[i], pts[(i + 1) % n]
        u, v = _unit(ax - bx, az - bz), _unit(cx - bx, cz - bz)
        ang = math.acos(max(-1.0, min(1.0, u[0] * v[0] + u[1] * v[1])))
        if ang > math.pi - 1e-3:
            out.append((bx, bz))
            continue
        bis = _unit(u[0] + v[0], u[1] + v[1])
        h = r / math.sin(ang / 2)
        ox, oz = bx + bis[0] * h, bz + bis[1] * h
        t = r / math.tan(ang / 2)
        a1 = math.atan2(bz + u[1] * t - oz, bx + u[0] * t - ox)
        a2 = math.atan2(bz + v[1] * t - oz, bx + v[0] * t - ox)
        sweep = (a2 - a1) % (2 * math.pi)
        for k in range(seg + 1):
            a = a1 + sweep * k / seg
            out.append((ox + r * math.cos(a), oz + r * math.sin(a)))
    return _clean(out)


def _hit(pts, a):
    """Where a ray from the origin at angle a leaves an outline that is star-shaped
    about the origin."""
    dx, dz = math.cos(a), math.sin(a)
    best = None
    n = len(pts)
    for i in range(n):
        (x0, z0), (x1, z1) = pts[i], pts[(i + 1) % n]
        ex, ez = x1 - x0, z1 - z0
        den = dx * ez - dz * ex
        if abs(den) < 1e-12:
            continue
        t = (x0 * ez - z0 * ex) / den
        u = (x0 * dz - z0 * dx) / den
        if t > 1e-9 and -1e-7 <= u <= 1 + 1e-7 and (best is None or t < best):
            best = t
    return dx * best, dz * best


def _band(inner, outer, c=(0.0, 0.0)):
    """Two matching rings, one on each outline, met at every corner of either: the
    flat band between them, seen from the centre c."""
    cx, cz = c
    i_ = [(x - cx, z - cz) for x, z in inner]
    o_ = [(x - cx, z - cz) for x, z in outer]
    angles = sorted({round(math.atan2(z, x), 7) for x, z in i_ + o_})
    ri = [(cx + p[0], cz + p[1]) for p in (_hit(i_, a) for a in angles)]
    ro = [(cx + p[0], cz + p[1]) for p in (_hit(o_, a) for a in angles)]
    return ri, ro


def _bounds(pts):
    xs, zs = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), max(xs), min(zs), max(zs)


# ------------------------------------------------------------------ the socket
class Socket:
    """One connector's geometry, by role, and what a panel must leave open for it."""

    def __init__(self):
        self.bm = bmesh.new()
        self.cut = []
        self.outline = []
        self.ports = []

    def _f(self, vs, role):
        f = self.bm.faces.new(vs)
        f.material_index = ROLES.index(role)
        return f

    def _vs(self, pts, y):
        return [self.bm.verts.new((x, y, z)) for x, z in pts]

    def plate(self, pts, y, role, back=False):
        """A flat face at depth y, seen from the front (or from behind)."""
        vs = self._vs(pts, y)
        self._f(vs[::-1] if back else vs, role)

    def walls(self, pts, y0, y1, role, inward=False):
        a, b = self._vs(pts, y0), self._vs(pts, y1)
        n = len(pts)
        for i in range(n):
            j = (i + 1) % n
            q = [a[i], b[i], b[j], a[j]]
            self._f(q[::-1] if inward else q, role)

    def prism(self, pts, y0, y1, role, front=True, back=False):
        self.walls(pts, y0, y1, role)
        if front:
            self.plate(pts, y0, role)
        if back:
            self.plate(pts, y1, role, back=True)

    def bore(self, pts, y0, y1, role, floor=None):
        """An opening's walls seen from inside, and its floor."""
        self.walls(pts, y0, y1, role, inward=True)
        if floor:
            self.plate(pts, y1, floor)

    def ring(self, inner, outer, y, role, c=(0.0, 0.0), back=False):
        ri, ro = _band(inner, outer, c)
        vi, vo = self._vs(ri, y), self._vs(ro, y)
        n = len(ri)
        for i in range(n):
            j = (i + 1) % n
            q = [vo[i], vo[j], vi[j], vi[i]]
            self._f(q[::-1] if back else q, role)

    def tube(self, outer, inner, y0, y1, role, inner_role=None, c=(0.0, 0.0)):
        """A sleeve: its front rim at y0, its outside, and its inside seen from within."""
        self.ring(inner, outer, y0, role, c)
        self.walls(outer, y0, y1, role)
        self.walls(inner, y0, y1, inner_role or role, inward=True)

    def box(self, x0, x1, y0, y1, z0, z1, role, back=False):
        self.prism(rect(x1 - x0, z1 - z0, (x0 + x1) / 2, (z0 + z1) / 2), y0, y1, role, back=back)

    def pin(self, cx, cz, r, y0, y1, role, seg=12):
        self.prism(circle(r, seg, cx, cz), y0, y1, role)

    def strip(self, x, w, p0, p1, t, role):
        """A thin strip w wide across x, running from (y0, z0) to (y1, z1) in the plane
        through x, t thick: a spring contact at a slant."""
        (y0, z0), (y1, z1) = p0, p1
        dy, dz = _unit(y1 - y0, z1 - z0)
        ny, nz = -dz * t / 2, dy * t / 2
        pts = [(y0 - ny, z0 - nz), (y1 - ny, z1 - nz), (y1 + ny, z1 + nz), (y0 + ny, z0 + nz)]
        vs = [self.bm.verts.new((xx, yy, zz)) for xx in (x - w / 2, x + w / 2) for yy, zz in pts]
        faces = [self._f([vs[i] for i in f], role)
                 for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0))]
        bmesh.ops.recalc_face_normals(self.bm, faces=faces)

    def holed(self, x0, x1, z0, z1, y0, y1, holes, role, hole_role=None):
        """A plate standing in XZ from y0 to y1 with rectangular holes (x0, x1, z0, z1);
        holes that touch merge. The holes' walls take hole_role."""
        hole_role = hole_role or role
        xs = sorted({x0, x1} | {h[0] for h in holes} | {h[1] for h in holes})
        zs = sorted({z0, z1} | {h[2] for h in holes} | {h[3] for h in holes})
        nx, nz = len(xs) - 1, len(zs) - 1

        def solid(i, j):
            if i < 0 or j < 0 or i >= nx or j >= nz:
                return False
            cx, cz = (xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
            return not any(h[0] < cx < h[1] and h[2] < cz < h[3] for h in holes)

        vs = {}

        def v(i, j, y):
            if (i, j, y) not in vs:
                vs[(i, j, y)] = self.bm.verts.new((xs[i], y, zs[j]))
            return vs[(i, j, y)]

        def edge_role(i, j):
            inside = 0 <= i < nx and 0 <= j < nz
            return hole_role if inside else role

        for i in range(nx):
            for j in range(nz):
                if not solid(i, j):
                    continue
                self._f([v(i, j, y0), v(i + 1, j, y0), v(i + 1, j + 1, y0), v(i, j + 1, y0)], role)
                self._f([v(i, j + 1, y1), v(i + 1, j + 1, y1), v(i + 1, j, y1), v(i, j, y1)], role)
                if not solid(i - 1, j):
                    self._f([v(i, j, y0), v(i, j + 1, y0), v(i, j + 1, y1), v(i, j, y1)], edge_role(i - 1, j))
                if not solid(i + 1, j):
                    self._f([v(i + 1, j, y0), v(i + 1, j, y1), v(i + 1, j + 1, y1), v(i + 1, j + 1, y0)],
                            edge_role(i + 1, j))
                if not solid(i, j - 1):
                    self._f([v(i, j, y0), v(i, j, y1), v(i + 1, j, y1), v(i + 1, j, y0)], edge_role(i, j - 1))
                if not solid(i, j + 1):
                    self._f([v(i, j + 1, y0), v(i + 1, j + 1, y0), v(i + 1, j + 1, y1), v(i, j + 1, y1)],
                            edge_role(i, j + 1))

    def finish(self, outline, margin=0.1, collar=True, cut=None):
        """Sets the outline and the cut (its bounds, margin wider, unless given), and
        closes the cut up to the outline with the panel's collar."""
        self.outline = outline
        if cut is None:
            x0, x1, z0, z1 = _bounds(outline)
            cut = [(x0 - margin, x1 + margin, z0 - margin, z1 + margin)]
        self.cut = cut
        if collar and len(cut) == 1:
            x0, x1, z0, z1 = cut[0]
            self.ring(outline, rect(x1 - x0, z1 - z0, (x0 + x1) / 2, (z0 + z1) / 2), 0.0, "panel")
        return self


def place(s, at=(0.0, 0.0, 0.0), facing="-Y", spin=0.0):
    """Spins the socket about its axis, turns it to face -Y, +Y, -X or +X and moves it
    to at, in place; its cut and outline follow, in the panel's (across, z), and its
    ports with it."""
    a, t = math.radians(spin), math.radians({"-Y": 0, "+X": 90, "+Y": 180, "-X": -90}[facing])
    ca, sa, ct, st = math.cos(a), math.sin(a), math.cos(t), math.sin(t)
    ox, oy, oz = at

    def move(x, y, z):
        x, z = x * ca - z * sa, x * sa + z * ca
        return x * ct - y * st + ox, x * st + y * ct + oy, z + oz

    for v in s.bm.verts:
        v.co = move(*v.co)
    across = 0 if facing in ("-Y", "+Y") else 1

    def panel(x, z):
        p = move(x, 0.0, z)
        return p[across], p[2]

    s.cut = [_bounds([panel(x, z) for x in (h[0], h[1]) for z in (h[2], h[3])]) for h in s.cut]
    s.outline = [panel(x, z) for x, z in s.outline]
    # the same turn as move(), as a matrix: the spin about y, then the facing about z
    turn = ((ct * ca, -st, -ct * sa), (st * ca, ct, -st * sa), (sa, 0.0, ca))
    for p in s.ports:
        p["at"] = move(*p["at"])
        p["rot"] = _mul3(turn, p["rot"])
    return s


# ------------------------------------------------------------------ ports
_I3 = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))


def _mul3(m, n):
    return tuple(tuple(sum(m[i][k] * n[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def _port(s, kind, cx, cz, w, h, leds=()):
    """One opening of s, centred on (cx, cz) in the socket's frame; leds are the light
    windows beside it as ((x0, x1, z0, z1), role), in the same frame."""
    s.ports.append({"kind": kind, "at": (cx, 0.0, cz), "rot": _I3, "size": (w, h),
                    "leds": [(role, ((x0 + x1) / 2 - cx, (z0 + z1) / 2 - cz), (x1 - x0, z1 - z0))
                             for (x0, x1, z0, z1), role in leds]})


def _single(kind):
    """For a socket of one opening: unless it marked its ports itself, it is one port of
    kind (or of kind(*args, **kwargs), when that depends on the call), the size and the
    centre of its outline."""
    def wrap(make):
        @functools.wraps(make)
        def made(*args, **kwargs):
            s = make(*args, **kwargs)
            if not s.ports:
                x0, x1, z0, z1 = _bounds(s.outline)
                k = kind(*args, **kwargs) if callable(kind) else kind
                _port(s, k, (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0)
            return s
        return made
    return wrap


def merge(socks):
    """One bmesh from several sockets, each face keeping its role."""
    out = bmesh.new()
    for s in socks:
        vmap = {v: out.verts.new(v.co) for v in s.bm.verts}
        for f in s.bm.faces:
            out.faces.new([vmap[v] for v in f.verts]).material_index = f.material_index
        s.bm.free()
    return out


# ------------------------------------------------------------------ USB, HDMI, DisplayPort
@_single("usb-a")
def usb_a(gen=3, tongue=None, depth=12.0, flip=False, collar=True):
    """USB Type-A: the shell 12.5 x 5.12 inside, the tongue 11 x 1.84 lying toward one
    side (flip puts it down), four contacts on its open face and, from USB 3.0, five
    more further in; blue from 3.0 unless tongue names another role. Detent springs top
    and bottom."""
    s = Socket()
    iw, ih = 12.5, 5.12
    inner, outer = rrect(iw, ih, 0.3, 2), rrect(iw + 0.6, ih + 0.6, 0.6, 3)
    s.tube(outer, inner, -0.15, depth, "metal")
    s.plate(inner, depth, "dark")
    k = -1 if flip else 1
    tz, tt = 0.75 * k, 1.84
    s.box(-5.5, 5.5, 0.9, depth, tz - tt / 2, tz + tt / 2, tongue or ("blue" if gen >= 3 else "plastic"))
    face = tz - k * tt / 2
    z0, z1 = sorted((face, face - k * 0.06))
    end = depth - (6.2 if gen >= 3 else 1.0)
    for x, y0 in ((-3.5, 1.4), (-1.0, 2.0), (1.0, 2.0), (3.5, 1.4)):
        s.box(x - 0.5, x + 0.5, y0, end, z0, z1, "gold")
    if gen >= 3:
        for i in range(5):
            x = -3.0 + 1.5 * i
            s.box(x - 0.35, x + 0.35, depth - 5.6, depth - 1.0, z0, z1, "gold")
    for x in (-3.6, 3.6):
        for za, zb in ((ih / 2 - 0.25, ih / 2), (-ih / 2, -ih / 2 + 0.25)):
            s.box(x - 1.0, x + 1.0, 1.2, 3.0, za, zb, "metal")
    return s.finish(outer, collar=collar)


@_single("usb-c")
def usb_c(depth=6.5, collar=True):
    """USB Type-C: the shell 8.34 x 2.56 inside, rounded end to end, the tongue
    6.69 x 0.7 with twelve contacts a side at 0.5 mm."""
    s = Socket()
    inner, outer = rrect(8.34, 2.56, 1.28, 6), rrect(8.84, 3.06, 1.53, 6)
    s.tube(outer, inner, -0.1, depth, "metal")
    s.plate(inner, depth, "dark")
    s.box(-3.345, 3.345, 0.8, depth, -0.35, 0.35, "plastic")
    for i in range(12):
        x = (i - 5.5) * 0.5
        s.box(x - 0.125, x + 0.125, 1.3, depth - 0.4, 0.35, 0.39, "gold")
        s.box(x - 0.125, x + 0.125, 1.3, depth - 0.4, -0.39, -0.35, "gold")
    return s.finish(outer, collar=collar)


@_single("hdmi")
def hdmi(depth=11.0, collar=True):
    """HDMI type A: 14 x 4.55 with the lower corners cut, the tongue above the middle,
    ten contacts on top and nine under it, staggered at 1 mm; two springs in the roof."""
    s = Socket()
    inner = [(-5.3, -2.275), (5.3, -2.275), (7.0, -0.575), (7.0, 2.275), (-7.0, 2.275), (-7.0, -0.575)]
    outer = offset(inner, 0.3)
    s.tube(outer, inner, -0.15, depth, "metal")
    s.plate(inner, depth, "dark")
    s.box(-6.2, 6.2, 1.0, depth, 0.0, 1.1, "plastic")
    for i in range(10):
        x = i - 4.5
        s.box(x - 0.22, x + 0.22, 1.6, depth - 0.6, 1.1, 1.15, "gold")
    for i in range(9):
        x = i - 4.0
        s.box(x - 0.22, x + 0.22, 1.6, depth - 0.6, -0.05, 0.0, "gold")
    for x in (-6.2, 6.2):
        s.box(x - 0.5, x + 0.5, 1.0, 2.6, 2.075, 2.275, "metal")
    return s.finish(outer, collar=collar)


@_single("micro-hdmi")
def micro_hdmi(depth=6.5, collar=True):
    """HDMI type D: 6.4 x 2.8 outside with the lower corners cut, the tongue in the
    middle, its 19 contacts at 0.4 mm, ten on top and nine under it."""
    s = Socket()
    inner = [(-2.6, -1.1), (2.6, -1.1), (3.0, -0.7), (3.0, 1.1), (-3.0, 1.1), (-3.0, -0.7)]
    outer = offset(inner, 0.3)
    s.tube(outer, inner, -0.1, depth, "metal")
    s.plate(inner, depth, "dark")
    s.box(-2.3, 2.3, 0.9, depth, -0.3, 0.3, "plastic")
    for i in range(10):
        x = (i - 4.5) * 0.4
        s.box(x - 0.1, x + 0.1, 1.3, depth - 0.4, 0.3, 0.33, "gold")
    for i in range(9):
        x = (i - 4.0) * 0.4
        s.box(x - 0.1, x + 0.1, 1.3, depth - 0.4, -0.33, -0.3, "gold")
    return s.finish(outer, collar=collar)


@_single("mini-dp")
def mini_dp(depth=8.0, collar=True):
    """Mini DisplayPort, and Thunderbolt 1 and 2 in the same shell: 7.5 x 4.6 with the
    lower corners cut, the tongue with ten contacts a side at 0.5 mm."""
    s = Socket()
    inner = [(-2.75, -2.3), (2.75, -2.3), (3.75, -1.3), (3.75, 2.3), (-3.75, 2.3), (-3.75, -1.3)]
    outer = offset(inner, 0.25)
    s.tube(outer, inner, -0.1, depth, "metal")
    s.plate(inner, depth, "dark")
    s.box(-2.9, 2.9, 0.9, depth, -0.15, 0.75, "plastic")
    for i in range(10):
        x = (i - 4.5) * 0.5
        s.box(x - 0.13, x + 0.13, 1.4, depth - 0.5, 0.75, 0.79, "gold")
        s.box(x - 0.13, x + 0.13, 1.4, depth - 0.5, -0.19, -0.15, "gold")
    return s.finish(outer, collar=collar)


@_single("dp")
def displayport(depth=9.0, collar=True):
    """DisplayPort, full size: 16.1 x 4.76 with one lower corner cut, the tongue near the
    top with twenty contacts under it at 0.5 mm."""
    s = Socket()
    inner = [(-8.05, -2.38), (6.85, -2.38), (8.05, -1.18), (8.05, 2.38), (-8.05, 2.38)]
    outer = offset(inner, 0.3)
    s.tube(outer, inner, -0.1, depth, "metal")
    s.plate(inner, depth, "dark")
    s.box(-6.3, 6.3, 1.0, depth, 0.15, 1.25, "plastic")
    for i in range(20):
        x = (i - 9.5) * 0.5
        s.box(x - 0.12, x + 0.12, 1.5, depth - 0.5, 0.11, 0.15, "gold")
    return s.finish(outer, collar=collar)


# ------------------------------------------------------------------ RJ45 and SFP
RJ45_W, RJ45_BODY, RJ45_NOTCH = 11.7, 7.0, (6.2, 2.0)
RJ45_FACE = (15.9, 13.4)


def _zr(sg, a, b):
    return min(sg * a, sg * b), max(sg * a, sg * b)


def rj45_opening(latch="down", cx=0.0, cz=0.0):
    """The jack's opening as two rectangles: the body, and the latch's notch beyond it
    (above it with latch up), the whole centred on (cx, cz)."""
    sg = 1 if latch == "up" else -1
    h = (RJ45_BODY + RJ45_NOTCH[1]) / 2
    b = _zr(sg, -h, h - RJ45_NOTCH[1])
    n = _zr(sg, h - RJ45_NOTCH[1], h)
    return [(cx - RJ45_W / 2, cx + RJ45_W / 2, cz + b[0], cz + b[1]),
            (cx - RJ45_NOTCH[0] / 2, cx + RJ45_NOTCH[0] / 2, cz + n[0], cz + n[1])]


def _rj45_outline(latch, cx, cz):
    (bx0, bx1, bz0, bz1), (nx0, nx1, nz0, nz1) = rj45_opening(latch, cx, cz)
    if latch == "up":
        return [(bx0, bz0), (bx1, bz0), (bx1, bz1), (nx1, bz1), (nx1, nz1), (nx0, nz1), (nx0, bz1), (bx0, bz1)]
    return [(bx0, bz0), (nx0, bz0), (nx0, nz0), (nx1, nz0), (nx1, bz0), (bx1, bz0), (bx1, bz1), (bx0, bz1)]


def _rj45_windows(latch, cx, cz, roles):
    """The light windows either side of the notch, with their lamps' roles (left,
    right); a side whose role is None has none."""
    (_, _, nz0, nz1) = rj45_opening(latch, cx, cz)[1]
    zc = (nz0 + nz1) / 2
    return [((cx + sx * 3.9 - 0.9, cx + sx * 3.9 + 0.9, zc - 0.6, zc + 0.6), role)
            for sx, role in zip((-1, 1), roles) if role]


def _rj45_inside(s, latch, cx, cz, y0, depth, fingers, inset=0.0):
    """The jack behind its opening: plastic walls (inset from the opening, where the
    panel's own edge is in front of them), the floor, eight contact springs rising from
    the side away from the latch, the comb between them."""
    sg = 1 if latch == "up" else -1
    s.bore(offset(_rj45_outline(latch, cx, cz), -inset), y0, depth, "plastic", floor="dark")
    (_, _, bz0, bz1) = rj45_opening(latch, cx, cz)[0]
    base = bz0 if latch == "up" else bz1          # the wall the springs rise from
    # the springs run 6.3 mm and rise 2.8; a shallow jack gets shorter ones, as steep
    a = y0 + min(2.2, 0.25 * (depth - y0))
    b = min(y0 + 8.5, depth - 0.2)
    rise = 0.2 + 2.8 * (b - a) / 6.3
    for i in range(8):
        x = cx + (i - 3.5) * 1.02
        s.strip(x, 0.45, (a, base + sg * 0.2), (b, base + sg * rise), 0.18, "gold")
    for i in range(9):
        x = cx + (i - 4.0) * 1.02
        za, zb = sorted((base, base + sg * 0.9))
        s.box(x - 0.18, x + 0.18, y0 + 0.6, depth, za, zb, "plastic")
    if fingers:
        for sx in (-1, 1):
            xa, xb = sorted((cx + sx * RJ45_W / 2, cx + sx * (RJ45_W / 2 - 0.25)))
            mid = (bz0 + bz1) / 2
            s.box(xa, xb, y0 + 0.4, y0 + 3.0, mid - 1.0, mid + 1.0, "metal")


def rj45_block(cols=1, rows=1, pitch=(15.88, 13.4), latch="down", lights=True, face="shield",
               size=None, depth=16.0, collar=True):
    """RJ45 jacks, one or ganged: rows of cols on pitch (x, z), the whole centred. Two
    rows stack with their latches outward (top row up, bottom row down), one row takes
    latch. face is "shield" (a metal front), "plastic", or None for a bare opening in
    the panel; size is that front's (w, h), by default 15.9 x 13.4 a jack. Lights sit
    either side of each notch: True is activity on the left and link on the right, a
    pair of roles (or None) sets each side, False none. A side may also be a list with a
    role for each jack, in the order they are made (each row left to right, the top row
    first): a light that shows its link's speed in its colour, one jack's lit for 100
    Mbps and the next for 1000."""
    s = Socket()
    if lights is True:
        lights = ("led_activity", "led_link")
    elif not lights:
        lights = (None, None)
    px, pz = pitch
    jacks = []
    for r in range(rows):
        cz = (rows - 1) / 2 * pz - r * pz
        lt = ("up" if r == 0 else "down") if rows == 2 else latch
        for c in range(cols):
            jacks.append((c * px - (cols - 1) / 2 * px, cz, lt))
    holes = [h for cx, cz, lt in jacks for h in rj45_opening(lt, cx, cz)]

    def roles(j):
        return tuple(r[j] if isinstance(r, (list, tuple)) else r for r in lights)

    for j, (cx, cz, lt) in enumerate(jacks):
        _port(s, "rj45", cx, cz, RJ45_W, RJ45_BODY + RJ45_NOTCH[1], _rj45_windows(lt, cx, cz, roles(j)) if face else ())
    if face:
        fw, fh = size or ((cols - 1) * px + RJ45_FACE[0], (rows - 1) * pz + RJ45_FACE[1])
        wins = [w for j, (cx, cz, lt) in enumerate(jacks) for w in _rj45_windows(lt, cx, cz, roles(j))]
        s.holed(-fw / 2, fw / 2, -fh / 2, fh / 2, 0.0, 0.3, holes + [w for w, _ in wins],
                "metal" if face == "shield" else "plastic")
        for (x0, x1, z0, z1), role in wins:
            s.box(x0, x1, 0.08, 1.2, z0, z1, role)
        for cx, cz, lt in jacks:
            _rj45_inside(s, lt, cx, cz, 0.3, depth, face == "shield")
        return s.finish(rect(fw, fh), margin=0.05, collar=collar)
    for cx, cz, lt in jacks:
        _rj45_inside(s, lt, cx, cz, 0.0, depth, False, inset=0.03)
    if len(jacks) == 1:
        out = _rj45_outline(jacks[0][2], jacks[0][0], jacks[0][1])
    else:
        x0, x1, z0, z1 = _bounds([(x, z) for h in holes for x in h[:2] for z in h[2:]])
        out = rect(x1 - x0, z1 - z0, (x0 + x1) / 2, (z0 + z1) / 2)
    return s.finish(out, collar=False, cut=holes)


def rj45(latch="down", lights=True, face="shield", size=None, depth=16.0, collar=True):
    """One RJ45 jack; see rj45_block."""
    return rj45_block(1, 1, latch=latch, lights=lights, face=face, size=size, depth=depth, collar=collar)


SFP_IN, SFP_SHEET = (13.7, 8.6), 0.25


def sfp_block(cols=1, rows=1, pitch=(15.5, 11.4), depth=40.0, collar=True):
    """SFP and SFP+ cages (one size), rows of cols on pitch (x, z), centred: the cage,
    the spring fingers round its mouth, the latch tab on its floor, the host
    connector's slot at the back."""
    s = Socket()
    px, pz = pitch
    iw, ih = SFP_IN
    ow, oh = iw + 2 * SFP_SHEET, ih + 2 * SFP_SHEET
    for r in range(rows):
        for c in range(cols):
            cx, cz = c * px - (cols - 1) / 2 * px, (rows - 1) / 2 * pz - r * pz
            _port(s, "sfp", cx, cz, iw, ih)
            s.tube(rect(ow, oh, cx, cz), rect(iw, ih, cx, cz), -0.3, depth, "metal", c=(cx, cz))
            s.plate(rect(iw, ih, cx, cz), depth, "plastic")
            s.box(cx - 4.8, cx + 4.8, depth - 0.3, depth - 0.25, cz - 0.5, cz + 0.5, "dark")
            s.strip(cx, 3.0, (6.0, cz - ih / 2), (9.0, cz - ih / 2 + 0.7), 0.2, "metal")
            # spring fingers on the outside of the mouth
            for n, half, along in ((7, ow / 2, "x"), (4, oh / 2, "z")):
                span = 2 * (half - 0.3)
                for k in range(n):
                    a = -span / 2 + (k + 0.5) * span / n
                    if along == "x":
                        for sz in (-1, 1):
                            za, zb = sorted((cz + sz * oh / 2, cz + sz * (oh / 2 + 0.35)))
                            s.box(cx + a - 0.6, cx + a + 0.6, -0.3, 2.2, za, zb, "metal")
                    else:
                        for sx in (-1, 1):
                            xa, xb = sorted((cx + sx * ow / 2, cx + sx * (ow / 2 + 0.35)))
                            s.box(xa, xb, -0.3, 2.2, cz + a - 0.6, cz + a + 0.6, "metal")
    w = (cols - 1) * px + ow + 0.74
    h = (rows - 1) * pz + oh + 0.74
    return s.finish(rect(w, h), margin=0.0, collar=False)


# ------------------------------------------------------------------ D-sub
def _dshell(top, h, r=1.2):
    b = top - 2 * h * math.tan(math.radians(10))
    return fillet([(-b / 2, -h / 2), (b / 2, -h / 2), (top / 2, h / 2), (-top / 2, h / 2)], r, 3)


@_single(lambda kind="vga", *_, **__: kind)
def dsub(kind="vga", insulator=None, proud=5.0, screws=True, depth=2.0, collar=True):
    """A D-subminiature E shell. kind "vga" is the HD-15 socket (three rows of five
    holes, 2.29 mm apart, rows 1.98 apart, the middle one half a pitch over), its
    insulator blue unless given; "serial" is the DE-9 plug (five and four pins, 2.77 mm
    apart, rows 2.84 apart, deep in a larger shell), teal unless given. The shell stands
    proud of the panel, beside it the two 4-40 hex standoffs 24.99 mm apart."""
    s = Socket()
    male = kind == "serial"
    outer = _dshell(17.72, 9.16) if male else _dshell(16.3, 8.0)
    inner = offset(outer, -0.4)
    face = -proud + (4.0 if male else 0.7)
    s.tube(outer, inner, -proud, max(depth, face + 0.5), "metal")
    role = insulator or ("teal" if male else "blue")
    s.plate(offset(inner, -0.02), face, role)
    if male:
        for row, n, z in ((0, 5, 1.42), (1, 4, -1.42)):
            for i in range(n):
                x = (i - (n - 1) / 2) * 2.77
                s.plate(circle(0.75, 16, x, z), face - 0.01, "dark")
                s.pin(x, z, 0.5, face - 3.0, face - 0.01, "gold")
    else:
        for z, shift in ((1.98, 0.57), (0.0, -0.57), (-1.98, 0.57)):
            for i in range(5):
                x = (i - 2) * 2.29 + shift
                s.plate(circle(0.55, 12, x, z), face - 0.01, "dark")
                s.plate(circle(0.28, 8, x, z), face - 0.02, "gold")
    if screws:
        hexa = [(math.cos(math.radians(30 + 60 * k)) * 2.77, math.sin(math.radians(30 + 60 * k)) * 2.77)
                for k in range(6)]
        for sx in (-12.495, 12.495):
            pts = [(sx + x, z) for x, z in hexa]
            s.prism(pts, -min(proud, 4.9), 0.0, "metal")
            s.plate(circle(1.3, 16, sx, 0.0), -min(proud, 4.9) - 0.01, "dark")
    return s.finish(outer, margin=0.2, collar=collar)


# ------------------------------------------------------------------ round ones
@_single("audio")
def audio(ring="plastic", depth=8.0, proud=0.3, collar=True):
    """A 3.5 mm jack: its bezel (ring names the colour role), the bore, the contacts
    deep inside."""
    s = Socket()
    if proud > 0:
        s.tube(circle(3.1, 32), circle(1.9, 32), -proud, 0.0, ring)
    else:
        s.ring(circle(1.9, 32), circle(3.1, 32), 0.0, ring)
    s.bore(circle(1.9, 32), 0.0, depth, "plastic", floor="dark")
    s.ring(circle(0.9, 16), circle(1.9, 32), depth - 2.5, "metal")
    return s.finish(circle(3.1, 32), collar=collar)


@_single("dc")
def dc_barrel(od=5.5, pin=2.0, depth=10.0, collar=True):
    """A barrel jack for a plug od across: the bore, the centre pin pin across, the
    sleeve's spring along the floor."""
    s = Socket()
    r = od / 2 + 0.45
    s.tube(circle(r + 0.9, 40), circle(r, 40), -0.2, 0.0, "plastic")
    s.bore(circle(r, 40), 0.0, depth, "plastic", floor="dark")
    s.pin(0.0, 0.0, pin / 2, min(2.0, 0.3 * depth), depth, "metal", 20)
    s.box(-0.8, 0.8, min(3.0, 0.3 * depth), depth - min(1.5, 0.2 * depth), -r, -r + 0.35, "metal")
    return s.finish(circle(r + 0.9, 40), collar=collar)


@_single("din")
def din(pins=4, depth=6.0, collar=True):
    """A round power socket of the DIN kind: a metal ring with its key, the insulator
    and its pins (four on a 3.6 mm square)."""
    s = Socket()
    s.tube(circle(6.2, 48), circle(5.0, 48), -1.0, 0.0, "metal")
    s.bore(circle(5.0, 48), 0.0, 2.0, "metal")
    s.plate(circle(5.0, 48), 2.0, "plastic")
    s.box(-0.8, 0.8, -1.0, 2.0, -5.0, -4.2, "metal")
    spots = [(-1.8, 1.8), (1.8, 1.8), (-1.8, -1.8), (1.8, -1.8)][:pins]
    for x, z in spots:
        s.plate(circle(0.75, 16, x, z), 1.99, "dark")
        s.pin(x, z, 0.45, 0.8, 1.98, "gold")
    return s.finish(circle(6.2, 48), collar=collar)


# ------------------------------------------------------------------ mains inlets
@_single("c14")
def iec_c14(housing=True, depth=12.0, collar=True):
    """IEC 60320 C14: the recess 24.2 x 15.6 with its upper corners cut, the earth blade
    high in the middle, line and neutral 14 mm apart below; a moulded surround in front
    unless housing is False (a recess cut straight into a supply's face)."""
    s = Socket()
    recess = fillet([(-12.1, -7.8), (12.1, -7.8), (12.1, 3.8), (8.1, 7.8), (-8.1, 7.8), (-12.1, 3.8)], 0.8, 2)
    y0 = -1.5 if housing else 0.0
    if housing:
        out = rrect(30.0, 22.0, 1.5, 3)
        s.ring(recess, out, y0, "plastic")
        s.walls(out, y0, 0.0, "plastic")
    else:
        out = recess
    s.bore(recess, y0, depth, "plastic", floor="plastic")
    for x, z, front in ((-7.0, -2.0, 4.0), (7.0, -2.0, 4.0), (0.0, 3.2, 3.0)):
        s.box(x - 1.0, x + 1.0, front, depth, z - 2.0, z + 2.0, "metal")
    return s.finish(out, collar=collar)


def _eight(r=2.95, d=2.5, n=20):
    """A figure of eight: two lobes r round, d either side of the middle."""
    w = math.degrees(math.acos(d / r))
    a0 = 180 - w
    pts = [(d + r * math.cos(math.radians(-a0 + 2 * a0 * i / n)), r * math.sin(math.radians(-a0 + 2 * a0 * i / n)))
           for i in range(n + 1)]
    pts += [(-d + r * math.cos(math.radians(w + (360 - 2 * w) * i / n)),
             r * math.sin(math.radians(w + (360 - 2 * w) * i / n))) for i in range(n + 1)]
    return _clean(pts)


@_single("c8")
def iec_c8(depth=8.0, housing=None, collar=True):
    """IEC 60320 C8, the figure-eight inlet: its two pins in the lobes. housing, if
    given, is the outline of the recess round it (a round one on a Mac mini)."""
    s = Socket()
    eight = _eight()
    out = housing or eight
    if housing:
        s.bore(housing, 0.0, 1.2, "plastic")
        s.ring(eight, housing, 1.2, "plastic")
        y0 = 1.2
    else:
        y0 = 0.0
    s.bore(eight, y0, depth, "plastic", floor="plastic")
    for x in (-2.5, 2.5):
        s.pin(x, 0.0, 0.8, 3.0, depth, "metal", 16)
    return s.finish(out, collar=collar)


# ------------------------------------------------------------------ the rest
@_single("fw800")
def firewire800(depth=9.0, collar=True):
    """FireWire 800 (1394b, nine pins): the shell with its key in the roof, the tongue
    with five contacts on top and four under it."""
    s = Socket()
    inner, outer = rrect(9.6, 5.4, 0.6, 2), rrect(10.2, 6.0, 0.9, 2)
    s.tube(outer, inner, -0.1, depth, "metal")
    s.plate(inner, depth, "dark")
    s.box(-1.5, 1.5, 0.0, depth, 1.8, 2.7, "metal")
    s.box(-3.6, 3.6, 0.9, depth, -1.1, 0.5, "plastic")
    for n, z0, z1 in ((5, 0.5, 0.55), (4, -1.15, -1.1)):
        for i in range(n):
            x = (i - (n - 1) / 2) * 1.2
            s.box(x - 0.3, x + 0.3, 1.5, depth - 0.6, z0, z1, "gold")
    return s.finish(outer, collar=collar)


@_single("fw400")
def firewire400(depth=9.0, collar=True):
    """FireWire 400 (1394, six pins): square at one end, rounded at the other, the
    tongue with three contacts a side."""
    s = Socket()

    def shape(w):
        r = 2.9 + w
        pts = [(-5.0 - w, -r), (2.1, -r)]
        pts += [(2.1 + r * math.cos(math.radians(-90 + 180 * i / 10)), r * math.sin(math.radians(-90 + 180 * i / 10)))
                for i in range(11)]
        return _clean(pts + [(-5.0 - w, r)])

    inner, outer = shape(0.0), shape(0.3)
    s.tube(outer, inner, -0.1, depth, "metal")
    s.plate(inner, depth, "dark")
    s.box(-3.6, 2.6, 0.9, depth, -0.6, 0.6, "plastic")
    for i in range(3):
        x = -2.4 + i * 1.8
        s.box(x - 0.35, x + 0.35, 1.5, depth - 0.6, 0.6, 0.65, "gold")
        s.box(x - 0.35, x + 0.35, 1.5, depth - 0.6, -0.65, -0.6, "gold")
    return s.finish(outer, collar=collar)


@_single("esata")
def esata(tongue="plastic", depth=10.0, collar=True):
    """eSATA: the shell 14 x 4.5, the tongue low in it with seven contacts at 1.27 mm."""
    s = Socket()
    inner, outer = rrect(14.0, 4.5, 0.3, 2), rrect(14.6, 5.1, 0.6, 2)
    s.tube(outer, inner, -0.1, depth, "metal")
    s.plate(inner, depth, "dark")
    s.box(-6.0, 6.0, 0.9, depth, -1.3, -0.3, tongue)
    for i in range(7):
        x = (i - 3) * 1.27
        s.box(x - 0.3, x + 0.3, 1.5, depth - 0.6, -0.3, -0.25, "gold")
    return s.finish(outer, collar=collar)


def sd_slot(w=24.6, h=2.6, depth=6.0, collar=True):
    """A card slot: the mouth, the guide and its spring at one end."""
    s = Socket()
    mouth = rrect(w, h, 0.4, 2)
    s.bore(mouth, 0.0, depth, "plastic", floor="dark")
    s.box(-w / 2 + 1.5, -w / 2 + 4.0, min(1.5, 0.3 * depth), depth - min(0.5, 0.2 * depth), h / 2 - 0.3, h / 2,
          "metal")
    return s.finish(mouth, collar=collar)


def kensington(w=7.0, h=3.0, depth=3.0, collar=True):
    """A lock slot: the slot through a metal plate, dark behind it."""
    s = Socket()
    slot = rrect(w, h, 0.6, 2)
    s.bore(slot, 0.0, min(1.0, depth), "metal")
    s.bore(slot, min(1.0, depth), depth, "dark", floor="dark")
    return s.finish(slot, collar=collar)
