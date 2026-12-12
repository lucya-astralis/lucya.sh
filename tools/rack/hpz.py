"""The HP Z workstation towers of 2013 to 2015, which share one face: the shapes z230.py
and z440.py build from, each with its own Tower.

Read off HP's QuickSpecs and datasheets (the Z230 Tower's QuickSpecs c04111362, its
front and rear photos with their numbered parts; the Z440's datasheet, its front photo
and its lists of ports). Black sheet steel round a black plastic bezel. On the bezel,
from the top: the handle in the top bay, the 5.25-inch bays under their blanks, one
holding the media card reader, the slim optical drive; under them vertical fins down to
the floor, the HP mark low on the left; down the right a narrow strip: the model's name
on end, the power button and the drive light, the front USB ports one over the other and
the two audio jacks. On the left side panel its handle by the back (and on the Z440 the
mark, embossed). Behind, in bare steel: the supply at the top with its honeycomb, the
board's I/O standing on end down the left (seen from behind), the rear fan beside it,
the recessed handle and the padlock loop, the slot covers at the bottom.

A Tower gives the sizes and what differs; every place on the front is measured down
from the top (v) and on the back from the left seen from behind (u) and down from the
top, read off the photos at their scale. Where the Z440's back is not shown, it is the
Z230's, with the Z440's own ports and six slots.

Origin: under the middle of the front, on the floor; the front faces -Y, the depth runs
to +Y. Lamps: led_drive, the power button's (led_button on the Z230, led_system on the
Z440), led_link and led_activity on the network port.
"""
import math
import os
import sys
from dataclasses import dataclass, field

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
from common import (K, box, cyl_y, cyl_z, disc_plate, empty, hexprints, join, obj, rrect_y,  # noqa: E402
                    slab, sockets, text, tint, tube_y)

FEET = 6.0                    # the rubber feet: the body stands this high
BZ = 20.0                     # the bezel's depth
FINS = (8.0, 34.0)            # the fin field's margins: left, and right where the strip is
STRIP = 19.0                  # the strip's middle, in from the right edge
PITCH = 9.6                   # the fins


@dataclass
class Tower:
    name: str
    H: float
    W: float
    D: float
    label: str                              # the name on end in the strip
    handle: tuple                           # the top handle's opening, v from the top
    teeth: bool                             # the Z440's handle has a row of them
    bays: list                              # 5.25-inch bays, (v0, v1, what): "blank" or "reader"
    odd: tuple                              # the slim optical drive, v
    fins_top: float
    strip: dict                             # v of: label (top, bottom), power, light, usb, audio
    power: str                              # "round" or "bar"
    usb: list                               # front USB, top down: 2 or 3
    logo: tuple                             # the mark on the fins: (from the left, up from the floor, across)
    side_logo: bool
    slots: int
    fan_v: float
    io: list = field(default_factory=list)  # the I/O shield: (kind, u, v)


# ------------------------------------------------------------------ the body
def build_body(t, root):
    w2 = t.W / 2
    obj("body", C.shell(-w2, w2, BZ - 2.0, t.D - 0.5, FEET, t.H, 1.0, 4.0), ["paint_black"], root)
    obj("inside", box(-w2 + 1.05, w2 - 1.05, BZ - 1.0, t.D - 24.0, FEET + 1.05, t.H - 1.05), ["hole"], root)
    feet = [cyl_z(sx * (w2 - 22.0), y, 9.0, 0.0, FEET, 24) for sx in (-1, 1) for y in (40.0, t.D - 40.0)]
    obj("feet", join(*feet), ["rubber"], root)
    # the side panel's handle, by the back on the left: a recess and its grip
    zc, yc = t.H * 0.55, t.D - 60.0
    x = -w2
    obj("side-handle", join(tint(box(x - 0.06, x, yc - 14.0, yc + 14.0, zc - 38.0, zc + 38.0), 0),
                            tint(box(x - 1.2, x - 0.06, yc - 9.0, yc + 9.0, zc - 30.0, zc + 30.0), 1)),
        ["hole", "plastic_black"], root)
    if t.side_logo:
        C.logo("side-mark", "hp.svg", root, (x - 0.08, t.D * 0.6, t.H * 0.53), "plastic_gloss", width=90.0,
               facing="-X")


# ------------------------------------------------------------------ the front
def build_front(t, root):
    w2 = t.W / 2
    H = t.H

    def z(v):
        return H - v
    x0, x1 = -w2 + 8.0, w2 - 8.0
    hx1 = w2 - FINS[1]
    holes = [(x0, hx1, z(t.handle[1]), z(t.handle[0]))]
    holes += [(x0, x1, z(v1), z(v0)) for v0, v1, _ in t.bays]
    holes += [(x0, x1, z(t.odd[1]), z(t.odd[0])), (-w2 + FINS[0], hx1, FEET + 8.0, z(t.fins_top))]
    ports = build_strip(t, root)
    # a hair inside the body's sides and top, which it overlaps for 2 mm
    obj("bezel", slab(-w2 + 0.2, w2 - 0.2, FEET, H - 0.2, 0.0, BZ, holes + C.holes(ports), 0), ["plastic_black"],
        root)
    sockets("front-ports", ports, root, panel="plastic_black")

    # the handle: a deep dark slot, its grip the bezel over it
    h0, h1 = z(t.handle[1]), z(t.handle[0])
    parts = [tint(box(x0, hx1, BZ - 2.0, BZ, h0, h1), 0)]
    if t.teeth:
        n = int((hx1 - x0) // 8.0)
        for k in range(n):
            cx = x0 + (k + 0.5) * (hx1 - x0) / n
            parts.append(tint(box(cx - 2.2, cx + 2.2, 2.0, BZ - 2.0, h0, h0 + 9.0), 1))
    obj("handle", join(*parts), ["hole", "plastic_black"], root)

    # the bays: blanks set back a little, the reader's slots, the slim drive's tray
    parts = []
    for v0, v1, what in t.bays:
        b0, b1 = z(v1), z(v0)
        parts.append(tint(box(x0 + 0.6, x1 - 0.6, 1.5, 4.0, b0 + 0.6, b1 - 0.6), 0))
        if what == "reader":
            cz = (b0 + b1) / 2
            parts += [tint(rrect_y(-50.0, 50.0, cz - 11.0, cz + 11.0, 1.5, 0.8, 1.5, 2), 1),
                      tint(box(-44.0, -14.0, 0.75, 0.8, cz - 4.0, cz - 1.5), 2),
                      tint(box(-44.0, -20.0, 0.75, 0.8, cz + 2.0, cz + 4.0), 2),
                      tint(box(-4.0, 40.0, 0.75, 0.8, cz - 1.0, cz + 2.0), 2)]
    o0, o1 = z(t.odd[1]), z(t.odd[0])
    parts += [tint(box(x0 + 0.5, x1 - 0.5, 0.8, 3.0, o0 + 0.5, o1 - 0.5), 3),
              tint(rrect_y(x1 - 34.0, x1 - 22.0, o0 + 3.5, o1 - 3.5, 1.0, 0.4, 0.8, 2), 0)]
    obj("bays", join(*parts), ["plastic_black", "plastic_dark", "hole", "plastic_gloss"], root)
    obj("odd-light", box(x1 - 44.0, x1 - 42.5, 0.7, 0.8, (o0 + o1) / 2 - 0.6, (o0 + o1) / 2 + 0.6), ["led_drive"],
        root)

    # the fins, dark between them
    f0, f1 = -w2 + FINS[0], hx1
    fz0, fz1 = FEET + 8.0, z(t.fins_top)
    parts = [tint(box(f0, f1, 13.0, 14.0, fz0, fz1), 0)]
    n = int((f1 - f0) // PITCH)
    for k in range(n + 1):
        cx = f0 + 2.0 + k * (f1 - f0 - 4.0) / n
        parts.append(tint(C.round_corners(box(cx - 2.0, cx + 2.0, 0.2, 13.0, fz0, fz1), 1.6, 3, axis=2), 1))
    obj("fins", join(*parts), ["hole", "plastic_black"], root)
    lx, lz, d = t.logo
    obj("mark-boss", cyl_y(-w2 + lx, lz, d / 2 + 2.0, -0.8, 0.2, 48), ["plastic_black"], root)
    C.logo("mark", "hp.svg", root, (-w2 + lx, -0.85, lz), "chrome", width=d)


def build_strip(t, root):
    """The strip down the right: the name, the power button and the light; returns its
    ports, placed, for the bezel to leave room for."""
    w2 = t.W / 2
    H = t.H
    xs = w2 - STRIP
    s = t.strip
    lv0, lv1 = s["label"]
    big = (lv1 - lv0) * 0.36
    # the name on end, read upward: the Z large, the number after it
    text("model-z", t.label[0], big, root, (xs + big * 0.36, -0.02, H - lv1), "label_silver", spin=90,
         align="LEFT")
    text("model-n", t.label[1:], big * 0.55, root, (xs + big * 0.36, -0.02, H - lv1 + big * 0.78), "label_silver",
         spin=90, align="LEFT")
    pz = H - s["power"]
    if t.power == "round":
        obj("power-ring", tube_y(xs, pz, 6.8, 5.6, -0.6, 0.0, 40), ["led_button"], root)
        obj("power", cyl_y(xs, pz, 5.6, -1.6, 0.0, 40), ["plastic_gloss"], root)
    else:
        obj("power", rrect_y(xs - 5.0, xs + 5.0, pz - 11.0, pz + 11.0, 3.0, -1.4, 0.0, 4), ["plastic_gloss"], root)
        obj("power-light", join(tube_y(xs, pz + 1.0, 2.6, 2.0, -1.5, -1.4, 24),
                                box(xs - 0.3, xs + 0.3, -1.5, -1.4, pz + 1.8, pz + 4.4)), ["led_system"], root)
    lz = H - s["light"]
    obj("drive-light", box(xs - 1.2, xs + 1.2, -0.3, 0.0, lz - 1.2, lz + 1.2), ["led_drive"], root)
    ports = [K.place(K.usb_a(gen=g), (xs, 0.0, H - v)) for g, v in zip(t.usb, s["usb"])]
    ports += [K.place(K.audio(), (xs, 0.0, H - v)) for v in s["audio"]]
    return ports


# ------------------------------------------------------------------ the back
def ps2(cx, cz, y, colour):
    """A PS/2 port, on end as the board stands: its coloured surround, the socket."""
    return [tint(rrect_y(cx - 6.5, cx + 6.5, cz - 6.5, cz + 6.5, 1.5, y, y + 0.6, 2), colour),
            tint(cyl_y(cx, cz, 4.6, y + 0.6, y + 0.65, 32), 2),
            tint(box(cx - 0.8, cx + 0.8, y + 0.65, y + 0.7, cz - 4.0, cz - 2.6), 3)]


def dvi(cx, cz, y):
    """DVI-I on end: its white insulator in the metal shell, the two screws."""
    parts = [tint(rrect_y(cx - 5.5, cx + 5.5, cz - 19.5, cz + 19.5, 1.0, y, y + 0.8, 2), 0),
             tint(rrect_y(cx - 3.8, cx + 3.8, cz - 15.0, cz + 15.0, 1.5, y + 0.8, y + 1.0, 2), 1)]
    for k in range(8):
        for j in range(3):
            parts.append(tint(box(cx - 2.6 + j * 2.0, cx - 1.8 + j * 2.0, y + 1.0, y + 1.05,
                                  cz - 11.0 + k * 2.6, cz - 10.2 + k * 2.6), 2))
    for sz in (-1, 1):
        parts.append(tint(cyl_y(cx, cz + sz * 17.0, 1.6, y + 0.8, y + 3.0, 16), 0))
    return parts


def build_back(t, root):
    w2 = t.W / 2
    H, D = t.H, t.D

    def x(u):
        return w2 - u

    def z(v):
        return H - v
    psu = (x(150.0), x(8.0), z(96.0), z(8.0))
    io = (x(53.0), x(9.0), z(271.0), z(112.0))
    fu, fv, fr = 105.0, t.fan_v, 44.0
    fx, fz = x(fu), z(fv)
    sq = fr + 1.0
    s0 = H - 12.0 - t.slots * 20.32 - 4.0                  # the slot field's top, v
    slots = (x(120.0), x(12.0), z(H - 10.0), z(s0))
    back = (-w2 + 1.0, w2 - 1.0, FEET + 1.0, H - 1.0)
    hx0, hx1, hz0, hz1 = x(150.0), x(113.0), z(162.0), z(122.0)
    obj("back-panel", slab(*back, D - 1.0, D, [psu, io, (fx - sq, fx + sq, fz - sq, fz + sq), slots], 0),
        ["zinc"], root)
    yb = D

    # the supply: its face, the honeycomb over its fan, the inlet on end, four screws
    inlet = K.place(K.iec_c14(housing=False), (x(26.0), yb, z(66.0)), "+Y", spin=90)
    face = slab(psu[0], psu[1], psu[2], psu[3], yb - 0.6, yb, inlet.cut, 0)
    obj("psu", join(tint(face, 0), tint(hexprints(x(124.0), x(48.0), z(90.0), z(14.0), yb + 0.03, 2.6, 6.2, 1), 1)),
        ["psu", "hole"], root)
    sockets("psu-inlet", [inlet], root, panel="psu")
    C.screw_heads("psu-screws", [(xx, yb, zz) for xx in (psu[0] + 5.0, psu[1] - 5.0) for zz in (psu[2] + 5.0, psu[3] - 5.0)],
                  root, facing="+Y", r=2.4, h=0.8)

    # the rear fan behind its guard
    parts = [tint(disc_plate(fx, fz, sq, fr, yb - 1.0, yb, 64), 0),
             tint(cyl_y(fx, fz, fr - 1.0, yb - 16.0, yb - 15.0, 48), 1),
             tint(cyl_y(fx, fz, 14.0, yb - 15.2, yb - 14.7, 32), 2)]
    for r0, r1 in ((fr - 0.5, fr - 1.8), (33.0, 31.8), (22.0, 20.8), (11.0, 9.8)):
        parts.append(tint(tube_y(fx, fz, r0, r1, yb - 0.6, yb + 0.4, 64), 0))
    for a in range(4):
        c, s = math.cos(math.radians(45 + 90 * a)), math.sin(math.radians(45 + 90 * a))
        for k in range(12):
            r = 10.0 + k * (fr - 11.0) / 11
            parts.append(tint(box(fx + c * r - 0.7, fx + c * r + 0.7, yb - 0.2, yb + 0.3,
                                  fz + s * r - 0.7, fz + s * r + 0.7), 0))
    obj("rear-fan", join(*parts), ["zinc", "fan", "print_white"], root)
    C.screw_heads("fan-screws", [(fx + dx * (fr - 3.0), yb, fz + dz * (fr - 3.0)) for dx in (-1, 1) for dz in (-1, 1)],
                  root, facing="+Y", r=2.0, h=0.6)

    # the board's I/O on end: the shield, the ports the Tower lists
    y = yb - 0.4
    socks, audio, extra = [], [], []
    for kind, u, v in t.io:
        at = (x(u), y, z(v))
        if kind == "usb2":
            socks.append(K.place(K.usb_a(gen=2), at, "+Y", spin=90))
        elif kind == "usb3":
            socks.append(K.place(K.usb_a(gen=3), at, "+Y", spin=90))
        elif kind == "rj45":
            socks.append(K.place(K.rj45(), at, "+Y", spin=90))
        elif kind == "dp":
            socks.append(K.place(K.displayport(), at, "+Y", spin=90))
        elif kind.startswith("audio"):
            audio.append(K.place(K.audio(ring=kind.split("-")[1]), at, "+Y"))
        elif kind.startswith("ps2"):
            extra += ps2(x(u), z(v), y, 1 if kind == "ps2-purple" else 4)
        elif kind == "dvi":
            extra += dvi(x(u), z(v), y)
    obj("io-shield", slab(io[0], io[1], io[2], io[3], y - 0.4, y, C.holes(socks + audio), 0), ["zinc_dark"], root)
    sockets("io-ports", socks, root)
    sockets("io-audio", audio, root, red="vinyl_pink", teal="vinyl_green", blue="vinyl_sky")
    if extra:
        obj("io-other", join(*extra), ["zinc", "vinyl_purple", "hole", "plastic_black", "vinyl_green", "print_white"],
            root)

    # the handle's bracket with its slot, and the padlock loop
    obj("rear-handle", join(tint(box(hx0, hx1, yb, yb + 2.0, hz0, hz1), 0),
                            tint(box(hx0 + 5.0, hx1 - 5.0, yb + 2.0, yb + 2.05, hz1 - 16.0, hz1 - 6.0), 1),
                            tint(box(hx0 + 6.0, hx0 + 12.0, yb + 2.0, yb + 2.05, hz0 + 6.0, hz0 + 12.0), 1)),
        ["zinc_dark", "hole"], root)
    obj("padlock-loop", join(box(x(162.0) - 1.5, x(162.0) + 1.5, yb, yb + 12.0, z(150.0), z(136.0)),
                             box(x(162.0) - 1.5, x(162.0) + 1.5, yb + 9.0, yb + 12.0, z(150.0) - 6.0, z(150.0))),
        ["zinc"], root)

    # the slot covers, each held at its end, and the vents beside them
    parts = []
    for k in range(t.slots):
        v0 = s0 + 4.0 + k * 20.32
        c0, c1 = z(v0 + 18.0), z(v0 + 1.0)
        parts += [tint(box(x(116.0), x(16.0), yb, yb + 0.6, c0, c1), 0),
                  tint(hexprints(x(100.0), x(30.0), c0 + 3.0, c1 - 3.0, yb + 0.63, 1.1, 3.0, 1), 1),
                  tint(cyl_y(x(10.0), (c0 + c1) / 2, 2.4, yb, yb + 2.0, 20), 2)]
    parts.append(tint(hexprints(x(150.0), x(128.0), z(H - 14.0), z(s0 + 4.0), yb + 0.03, 1.8, 4.6, 1), 1))
    obj("slots", join(*parts), ["zinc_dark", "hole", "zinc"], root)


def build(t):
    root = empty(t.name)
    build_body(t, root)
    build_front(t, root)
    build_back(t, root)
    C.studio(centre=(0, 0.22, t.H / 2000), spread=1.2)
    return root


def shots(t):
    w2 = t.W / 2
    return {
        "front": lambda: dict(pts=C.region(-w2, w2, 0, 0, 0, t.H), az=0, el=0, ortho=True, res=(800, 1800),
                              margin=0.03),
        "rear": lambda: dict(pts=C.region(-w2, w2, t.D, t.D, 0, t.H), az=180, el=0, ortho=True, res=(800, 1800),
                             margin=0.03),
        "hero": lambda: dict(pts=C.model_points(), az=-34, el=14, res=(1400, 1800), lens=50, margin=0.05),
        "rear34": lambda: dict(pts=C.model_points(), az=146, el=14, res=(1400, 1800), lens=50, margin=0.05),
    }
