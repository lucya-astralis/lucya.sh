"""Shared parts for the machines off the rack that open like a book, or sit on a desk with
a display: aoi's MacBook Pro (a2141.py), ceres' MacBook (a1534.py), rubicon's MacBook
Pro (a1502.py), delta's EliteBook (elitebook2570p.py), motte's Yoga Book (yogabook.py),
kolibri's Type Cover (surfacepro7.py). Millimetres; x across, y from the front back, z up.

  - outlines and lofts: arc, spread, rounded (a rounded rectangle sampled the same way
    at every inset, so its rings loft), loft, prism, rr, lay, swap_yz, ring_band;
  - shading after booleans: resmooth, flat_caps;
  - print: glyphs, Segoe UI and Segoe UI Symbol from C:/Windows/Fonts, as curves turned
    to meshes;
  - Keys: a keyboard laid out by its pitch, row by row or key by key, with the ISO
    Return and the arrows, then built set into its deck (caps in openings over a dark
    floor), standing on a cover (caps on fabric) or as lit outlines on glass (the Yoga
    Book's Halo keyboard);
  - the German layouts as rows of legends: Apple's (APPLE_DE, apple_fn) and the PC's
    (PC_DE);
  - lid_shell: a lid built upright about its hinge, its rim rounded, its foot a half
    cylinder round the axis; unibody: a base lofted from a rounded outline through a
    profile of heights and insets.
"""
import math
import os
import sys

import bmesh

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import K, D, box, join, obj, slab, soften  # noqa: E402

import bpy  # noqa: E402

FONTS = "C:/Windows/Fonts"     # Segoe UI for the print, Segoe UI Symbol for the signs


# ------------------------------------------------------------------ outlines and lofts
def arc(cx, cy, r, a0, a1, seg):
    return [(cx + r * math.cos(D(a0 + (a1 - a0) * k / seg)), cy + r * math.sin(D(a0 + (a1 - a0) * k / seg)))
            for k in range(seg + 1)]


def spread(a, b, step):
    """Points strictly between a and b, about step apart."""
    n = max(1, round(abs(b - a) / step))
    return [a + (b - a) * k / n for k in range(1, n)]


def between(a, b, n):
    """n - 1 points strictly between a and b, evenly: the same count at any length."""
    return [a + (b - a) * k / n for k in range(1, n)]


def rounded(x0, x1, y0, y1, r, seg=10, n=(12, 8), front=None):
    """A rounded rectangle, counter-clockwise from the back right, with the same number
    of points whatever its size: the straight runs in n[0] pieces across and n[1] along.
    front, if given, is (xs, dy): where to sample the front edge (inside the corners,
    left to right) and how far in it comes at each x, for a dent such as a thumb notch."""
    pts = arc(x1 - r, y1 - r, r, 0, 90, seg)
    pts += [(x, y1) for x in between(x1 - r, x0 + r, n[0])]
    pts += arc(x0 + r, y1 - r, r, 90, 180, seg)
    pts += [(x0, y) for y in between(y1 - r, y0 + r, n[1])]
    pts += arc(x0 + r, y0 + r, r, 180, 270, seg)
    if front:
        xs, dy = front
        pts += [(x, y0 + dy(x)) for x in xs]
    else:
        pts += [(x, y0) for x in between(x0 + r, x1 - r, n[0])]
    pts += arc(x1 - r, y0 + r, r, 270, 360, seg)
    pts += [(x1, y) for y in between(y0 + r, y1 - r, n[1])]
    return pts


def loft(rings):
    """A closed solid through rings of points (each a list of 3D points, all the same
    length), capped at both ends."""
    bm = bmesh.new()
    vs = [[bm.verts.new(p) for p in ring] for ring in rings]
    n = len(vs[0])
    bm.faces.new(vs[0])
    bm.faces.new(vs[-1][::-1])
    for a, b in zip(vs, vs[1:]):
        for k in range(n):
            bm.faces.new([a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def prism(pts, z0, z1):
    """An outline in XY (counter-clockwise) stood up from z0 to z1."""
    bm = bmesh.new()
    a = [bm.verts.new((x, y, z0)) for x, y in pts]
    b = [bm.verts.new((x, y, z1)) for x, y in pts]
    n = len(pts)
    bm.faces.new(a[::-1])
    bm.faces.new(b)
    for k in range(n):
        bm.faces.new([a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def rr(x0, x1, y0, y1, r, seg=4):
    return K.rrect(x1 - x0, y1 - y0, r, seg, (x0 + x1) / 2, (y0 + y1) / 2)


def lay(bm, z_up=True):
    """A flat part built standing in XZ laid flat: y and z swapped, faces turned to look
    up (or down). For open sheets, such as a field of dots."""
    for v in bm.verts:
        x, y, z = v.co
        v.co = (x, z, y)
    for f in bm.faces:
        f.normal_update()
        if (f.normal.z < 0) == z_up:
            f.normal_flip()
    return bm


def swap_yz(bm):
    """A solid built with y and z the other way round, put right."""
    for v in bm.verts:
        x, y, z = v.co
        v.co = (x, z, y)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def ring_band(outer, inner, z, up=True):
    """A flat band between two outlines with as many points, facing up (or down)."""
    bm = bmesh.new()
    a = [bm.verts.new((x, y, z)) for x, y in outer]
    b = [bm.verts.new((x, y, z)) for x, y in inner]
    n = len(a)
    for k in range(n):
        f = bm.faces.new([a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]])
        f.normal_update()
        if (f.normal.z < 0) == up:
            f.normal_flip()
    return bm


def resmooth(ob, angle=40):
    """Edges sharp again by their angle after a boolean, which leaves the walls it cuts
    smooth with the face they are cut into."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    lim = D(angle)
    for e in bm.edges:
        e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0.0) <= lim
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def flat_caps(ob, axis=2):
    """Big flat faces shaded flat: a cap is one n-gon, and smoothing it with the rim
    would bend the light across all of it."""
    for poly in ob.data.polygons:
        if abs(poly.normal[axis]) > 0.9999:
            poly.use_smooth = False
    return ob


def rod_x(x0, x1, y, z, r, seg=24):
    """A round bar along x, such as a hinge's barrel."""
    bm = prism([(y + r * math.cos(D(360.0 * k / seg)), z + r * math.sin(D(360.0 * k / seg))) for k in range(seg)],
               x0, x1)
    for v in bm.verts:
        a, b, c = v.co
        v.co = (c, a, b)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def turn_x(bm, deg, about=(0.0, 0.0, 0.0)):
    from mathutils import Matrix
    bmesh.ops.rotate(bm, cent=about, matrix=Matrix.Rotation(D(deg), 3, "X"), verts=bm.verts)
    return bm


def move(bm, x=0.0, y=0.0, z=0.0):
    bmesh.ops.translate(bm, vec=(x, y, z), verts=bm.verts)
    return bm


# ------------------------------------------------------------------ print
_FONTS = {}


def font(kind):
    if kind not in _FONTS:
        file = {"sans": "segoeui.ttf", "semi": "seguisb.ttf", "bold": "segoeuib.ttf", "light": "segoeuil.ttf",
                "sym": "seguisym.ttf"}[kind]
        _FONTS[kind] = bpy.data.fonts.load(os.path.join(FONTS, file), check_existing=True)
    return _FONTS[kind]


def glyphs(body, size, x, y, z, kind="sans", align="CENTER", valign="CENTER", res=3):
    """Print lying flat at (x, y, z), facing up and read from the front, size the font
    size in mm."""
    cu = bpy.data.curves.new("print", "FONT")
    cu.font = font(kind)
    cu.resolution_u = res
    cu.body = body
    cu.size = size
    cu.align_x = align
    cu.align_y = valign
    tmp = bpy.data.objects.new("print", cu)
    me = bpy.data.meshes.new_from_object(tmp)
    bpy.data.objects.remove(tmp)
    bpy.data.curves.remove(cu)
    bm = bmesh.new()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)
    bmesh.ops.translate(bm, vec=(x, y, z), verts=bm.verts)
    return bm


def standing(body, size, x, y, z, kind="sans", facing="-Y", res=3, align="CENTER"):
    """Print standing on a face that looks along -Y (the display's chin) or +Y (a lid's
    back), read by whoever faces it; (x, y, z) its middle."""
    bm = glyphs(body, size, 0.0, 0.0, 0.0, kind, align, res=res)
    turn_x(bm, 90)
    if facing == "+Y":
        from mathutils import Matrix
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(D(180), 3, "Z"), verts=bm.verts)
    return move(bm, x, y, z)


# ------------------------------------------------------------------ keyboards
# legend sizes in mm for a 16.2 mm cap, scaled with the cap
BIG, MID, SMALL, WORD, SIGN = 5.4, 3.9, 3.0, 3.0, 4.2


class Keys:
    """A keyboard laid out by its pitch P: row k's caps from y0 + k P, key p (in keys
    from the left) from x0 + p P, CAP square, z = (bottom, top) of the caps. Legends are
    (text, where, size, font) with where one of c, t, b, r, tl, tr, bl, br, l."""

    def __init__(self, pitch, cap, x0, y0, z, slit=0.45, corner=1.6, round_top=0.35):
        self.P, self.CAP, self.X0, self.Y0 = pitch, cap, x0, y0
        self.GAP = pitch - cap
        self.z0, self.z1 = z
        self.slit, self.corner, self.round_top = slit, corner, round_top
        self.s = cap / 16.2
        self.keys = []      # (outline, (x0, x1, y0, y1) for the legends, holes)
        self.prints = []

    def x(self, p, w=1.0):
        return self.X0 + p * self.P + self.GAP / 2, self.X0 + (p + w) * self.P - self.GAP / 2

    def y(self, k, h=1.0):
        y0 = self.Y0 + k * self.P
        return y0, y0 + self.CAP * h

    def key(self, x0, x1, y0, y1, legends=(), r=None, pts=None, holes=None):
        pts = pts or rr(x0, x1, y0, y1, self.corner if r is None else r)
        self.keys.append((pts, holes or [(x0, x1, y0, y1)]))
        for text, where, size, kind in legends:
            self.legend(text, where, size, kind, x0, x1, y0, y1)

    def legend(self, text, where, size, kind, x0, x1, y0, y1):
        s = self.s
        pad = 2.0 * s
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        size *= s
        h = 0.36 * size
        off = 0.204 * self.CAP
        spots = {"c": (cx, cy, "CENTER"), "t": (cx, cy + off, "CENTER"), "b": (cx, cy - off, "CENTER"),
                 "r": (x1 - pad, cy, "RIGHT"), "l": (x0 + pad, cy, "LEFT"),
                 "tl": (x0 + pad, y1 - pad - h, "LEFT"), "tr": (x1 - pad, y1 - pad - h, "RIGHT"),
                 "bl": (x0 + pad, y0 + pad + h, "LEFT"), "br": (x1 - pad, y0 + pad + h, "RIGHT")}
        x, y, align = spots[where]
        self.prints.append(glyphs(text, size, x, y, self.z1 + 0.012, kind, align))

    def row(self, k, items, p=0.0, y=None):
        """Keys along row k from p: (width in keys, legends), legends None for a gap."""
        y0, y1 = y or self.y(k)
        for w, legends in items:
            if legends is not None:
                x0, x1 = self.x(p, w)
                self.key(x0, x1, y0, y1, legends)
            p += w
        return p

    def iso_return(self, top, bottom, legends, k=3):
        """The ISO Return, an L: top = (p, w) on row k, bottom = (p, w) on the row under
        it, both ending at the same right edge; legends on its lower half."""
        yt0, yt1 = self.y(k)
        yb0, _ = self.y(k - 1)
        xt0, x1 = self.x(*top)
        xb0, _ = self.x(*bottom)
        r, rc, s = self.corner, 1.0, 4
        pts = arc(xb0 + r, yb0 + r, r, 180, 270, s) + arc(x1 - r, yb0 + r, r, 270, 360, s)
        pts += arc(x1 - r, yt1 - r, r, 0, 90, s) + arc(xt0 + r, yt1 - r, r, 90, 180, s)
        pts += arc(xt0 + r, yt0 + r, r, 180, 270, s) + arc(xb0 - rc, yt0 - rc, rc, 90, 0, s)
        self.keys.append((pts, [(xt0, x1, yt0, yt1), (xb0, x1, yb0, yt0)]))
        for text, where, size, kind in legends:
            self.legend(text, where, size, kind, xb0, x1, yb0, yb0 + self.CAP)

    def arrows(self, p, full=False, k=0, size=2.8, signs=("◀", "▼", "▲", "▶")):
        """The arrows from p on row k: up over down in the middle, left and right half
        high beside them (an inverted T), or full high where full is set."""
        y0, y1 = self.y(k)
        half = (self.CAP - 1.0) / 2
        low, high = (y0, y0 + half), (y1 - half, y1)
        side = (y0, y1) if full else low
        left, down, up, right = signs
        for q, yy, sign in ((p, side, left), (p + 1, low, down), (p + 1, high, up), (p + 2, side, right)):
            x0, x1 = self.x(q, 1)
            self.key(x0, x1, *yy, [(sign, "c", size, "sym")], r=min(self.corner, 1.4))

    def caps(self):
        return join(*[soften(prism(pts, self.z0, self.z1), self.round_top * self.s, 2, axis=2, side=1)
                      for pts, _ in self.keys])

    def holes(self, extra=()):
        sl = self.slit
        out = [(a - sl, b + sl, c - sl, d + sl) for _, hs in self.keys for a, b, c, d in hs]
        return out + [(a - sl, b + sl, c - sl, d + sl) for a, b, c, d in extra]

    def extent(self, margin=1.6, extra=()):
        rects = [h for _, hs in self.keys for h in hs] + list(extra)
        return (min(r[0] for r in rects) - margin, max(r[1] for r in rects) + margin,
                min(r[2] for r in rects) - margin, max(r[3] for r in rects) + margin)

    def set_in(self, parent, deck, top, cap="key_black", ink="print_white", floor=1.75, extra=(), skin=0.6):
        """The keys in their openings in the deck: the deck's skin with an opening for
        each, a dark floor `floor` under the deck's top, the caps and their print. extra:
        openings for parts built apart (a Touch Bar). Returns the area to carve from the
        body under the skin."""
        fx0, fx1, fy0, fy1 = self.extent(extra=extra)
        obj("keyboard-deck", swap_yz(slab(fx0, fx1, fy0, fy1, top - skin, top, self.holes(extra))), [deck], parent,
            smooth=0)
        obj("keyboard-floor", box(fx0, fx1, fy0, fy1, top - floor - 0.05, top - floor), ["hole"], parent)
        obj("keys", self.caps(), [cap], parent)
        if self.prints:
            obj("key-print", join(*self.prints), [ink], parent, smooth=0)
        return fx0, fx1, fy0, fy1

    def standing_on(self, parent, cap="key_black", ink="print_white"):
        """The keys standing on a cover, no deck round them."""
        obj("keys", self.caps(), [cap], parent)
        if self.prints:
            obj("key-print", join(*self.prints), [ink], parent, smooth=0)

    def outlines(self, parent, lamp, z, line=0.32):
        """Every key as a lit outline lying at z, its legends lit with it: a keyboard
        drawn on glass."""
        bands = []
        for pts, _ in self.keys:
            inner = [(x, y) for x, y in pts]
            cx = sum(p[0] for p in pts) / len(pts)
            cy = sum(p[1] for p in pts) / len(pts)
            outer = []
            for x, y in inner:
                dx, dy = x - cx, y - cy
                d = math.hypot(dx, dy) or 1.0
                outer.append((x + dx / d * line, y + dy / d * line))
            bands.append(ring_band(outer, inner, z))
        prints = []
        for bm in self.prints:
            for v in bm.verts:
                v.co.z = z + 0.005
            prints.append(bm)
        obj("halo-keys", join(*bands, *prints), [lamp], parent, smooth=0)


# Apple's legends: a letter, and the sign Option gives it where Apple prints one; two
# signs one over the other; a modifier's sign over its word
def ch(c, opt=None):
    return [(c, "c", BIG, "sans")] + ([(opt, "br", SMALL, "sans")] if opt else [])


def two(base, shift, opt=None):
    return [(shift, "t", MID, "sans"), (base, "b", MID, "sans")] + ([(opt, "r", SMALL, "sans")] if opt else [])


def mod(sign, word=None, side="l"):
    out = [(sign, "t" + side, SIGN, "sym")]
    if word:
        out.append((word, "b" + side, WORD, "sans"))
    return out


# Apple's German ISO rows above the bottom one, 14.5 keys wide with the Return (built
# apart: iso_return((13.5, 1.0), (13.75, 0.75), ...)) on rows 3 and 2
APPLE_DE = {
    4: [(1, two("^", "°")), (1, two("1", "!")), (1, two("2", '"')), (1, two("3", "§")), (1, two("4", "$")),
        (1, two("5", "%", "[")), (1, two("6", "&", "]")), (1, two("7", "/", "|")), (1, two("8", "(", "{")),
        (1, two("9", ")", "}")), (1, two("0", "=")), (1, two("ß", "?")), (1, two("´", "`")),
        (1.5, [("⌫", "br", SIGN, "sym")])],
    3: [(1.5, [("⇥", "bl", SIGN, "sym")])] + [(1, ch(c, "€" if c == "E" else None)) for c in "QWERTZUIOPÜ"]
       + [(1, two("+", "*"))],
    2: [(1.75, [("⇪", "bl", SIGN, "sym")])] + [(1, ch(c, "@" if c == "L" else None)) for c in "ASDFGHJKLÖÄ"]
       + [(1, two("#", "'"))],
    1: [(1.25, [("⇧", "bl", SIGN, "sym")]), (1, two("<", ">"))] + [(1, ch(c)) for c in "YXCVBNM"]
       + [(1, two(",", ";")), (1, two(".", ":")), (1, two("-", "_")), (2.25, [("⇧", "br", SIGN, "sym")])],
}
# the bottom row up to the arrows (from key 11.5)
APPLE_DE_BOTTOM = [(1, [("fn", "bl", WORD, "sans")]), (1, mod("⌃", "ctrl", "r")), (1, mod("⌥", "alt", "r")),
                   (1.25, mod("⌘", "cmd", "r")), (5, []), (1.25, mod("⌘", "cmd", "l")), (1, mod("⌥", "alt", "l"))]
APPLE_RETURN = [("↩", "br", SIGN, "sym")]

# F1 to F12 as Apple prints them, the sign over the key's name
APPLE_F = ["☼", "☀", "▭", "⊞", "⁘", "⁙", "◀◀", "▶‖", "▶▶", "◁", "◁)", "◁))"]


def apple_fn(kb, y0, y1, power="⏻", esc=1.25):
    """The function row: esc, F1 to F12, the power key at the right end, across the 14.5
    keys of the rows under it."""
    w = (14.5 - esc * 2) / 12
    x0, x1 = kb.x(0, esc)
    kb.key(x0, x1, y0, y1, [("esc", "bl", WORD, "sans")])
    for i, sign in enumerate(APPLE_F):
        x0, x1 = kb.x(esc + i * w, w)
        kb.key(x0, x1, y0, y1, [(sign, "t", 2.6, "sym"), (f"F{i + 1}", "b", 2.3, "sans")])
    x0, x1 = kb.x(14.5 - esc, esc)
    kb.key(x0, x1, y0, y1, [(power, "c", 3.2, "sym")] if power else [])


# A PC's German keys: the letter, or the shifted sign over the plain one, the sign AltGr
# gives bottom right; lower case where the keyboard prints it so
def pc(c, alt=None, lower=False, where="tl"):
    out = [(c.lower() if lower else c, where, 4.4 if lower else 4.0, "sans")]
    return out + ([(alt, "br", 2.8, "sans")] if alt else [])


def pc2(base, shift, alt=None):
    return [(shift, "tl", 3.4, "sans"), (base, "bl", 3.4, "sans")] + ([(alt, "br", 2.8, "sans")] if alt else [])


def word(w, where="bl", size=2.9):
    return [(w, where, size, "sans")]


def sign(s, where="bl", size=4.0):
    return [(s, where, size, "sym")]


PC_DE_RETURN = [("↵", "r", 4.6, "sym")]


def pc_de(lower=False, back=2.0, shift=2.75):
    """A PC's German rows 4 to 1, 15 keys wide with the ISO Return (iso_return((13.5,
    1.5), (13.75, 1.25), ...)): backspace `back` wide, the right Shift `shift`."""
    L = lambda c, alt=None: pc(c, alt, lower)  # noqa: E731
    return {
        4: [(1, pc2("^", "°")), (1, pc2("1", "!")), (1, pc2("2", '"', "²")), (1, pc2("3", "§", "³")),
            (1, pc2("4", "$")), (1, pc2("5", "%")), (1, pc2("6", "&")), (1, pc2("7", "/", "{")),
            (1, pc2("8", "(", "[")), (1, pc2("9", ")", "]")), (1, pc2("0", "=", "}")), (1, pc2("ß", "?", "\\")),
            (1, pc2("´", "`")), (back, sign("⟵", "l", 4.6))],
        3: [(1.5, sign("⇥", "l"))] + [(1, L(c, {"Q": "@", "E": "€"}.get(c))) for c in "QWERTZUIOPÜ"]
           + [(1, pc2("+", "*", "~"))],
        2: [(1.75, sign("⇪", "l"))] + [(1, L(c)) for c in "ASDFGHJKLÖÄ"] + [(1, pc2("#", "'"))],
        1: [(1.25, sign("⇧", "l")), (1, pc2("<", ">", "|"))] + [(1, L(c, "µ" if c == "M" else None))
                                                                 for c in "YXCVBNM"]
           + [(1, pc2(",", ";")), (1, pc2(".", ":")), (1, pc2("-", "_")), (shift, sign("⇧", "l"))],
    }


# ------------------------------------------------------------------ bodies
def lid_shell(W, LL, HT, R, front=0.6, back=1.8, seg=10):
    """A lid built standing upright about its hinge: x across, y through it (the display
    at -y), z up from the hinge's axis to its top edge at LL; 2 HT thick, the rim rounded
    `front` on the display's side and `back` on the other, the foot a half cylinder round
    the axis."""
    ys = [-HT + front * (1 - math.cos(D(a))) for a in (0, 30, 60, 90)]
    ys += [-HT + front + (2 * HT - front - back) * k / 6 for k in range(1, 6)]
    ys += [HT - back + back * math.sin(D(a)) for a in (0, 30, 60, 90)]
    rings = []
    for y in ys:
        lo, hi = -HT + front, HT - back
        if y < lo:
            e = front - math.sqrt(max(0.0, front * front - (y - lo) ** 2))
        elif y > hi:
            e = back - math.sqrt(max(0.0, back * back - (y - hi) ** 2))
        else:
            e = 0.0
        foot = -HT + (HT - math.sqrt(max(0.0, HT * HT - y * y)))
        x0, x1, z0, z1, r = -W / 2 + e, W / 2 - e, foot, LL - e, R - e
        pts = arc(x1 - r, z1 - r, r, 0, 90, seg) + arc(x0 + r, z1 - r, r, 90, 180, seg)
        pts += arc(x0 + r, z0 + r, r, 180, 270, seg) + arc(x1 - r, z0 + r, r, 270, 360, seg)
        rings.append([(x, y, z) for x, z in pts])
    return loft(rings)


def glass_outline(W, LL, R, inset, z0, foot_r=2.5, seg=10):
    """The display's glass seen from the front, in (x, z): inside the rim by inset, from
    z0 up to the lid's top edge, its top corners following the lid's."""
    gx, gz1, rt = W / 2 - inset, LL - inset, R - inset
    pts = arc(gx - rt, gz1 - rt, rt, 0, 90, seg) + arc(-gx + rt, gz1 - rt, rt, 90, 180, seg)
    pts += arc(-gx + foot_r, z0 + foot_r, foot_r, 180, 270, 4) + arc(gx - foot_r, z0 + foot_r, foot_r, 270, 360, 4)
    return pts


def screen_quad(x0, x1, z0, z1, y):
    """The display's lit face, a quad facing -y: the page puts its picture on it."""
    bm = bmesh.new()
    bm.faces.new([bm.verts.new(p) for p in ((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1))])
    return bm


def unibody(outline, profile, bottom=None):
    """A base lofted through `profile`, (z, inset) from the bottom up, each ring
    outline(inset); bottom(y), if given, is where the bottom lies at y and each z is
    measured from it to the top, scaled to the thickness there, for a wedge."""
    rings = []
    for z, d in profile:
        rings.append([(x, y, z if bottom is None else bottom(y, z)) for x, y in outline(d)])
    return loft(rings)
