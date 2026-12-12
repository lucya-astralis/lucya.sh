"""Apple Mac mini (Late 2012, Macmini6,2): lynx, standing on top of the cabinet.

    blender -b --factory-startup -P tools/rack/macmini.py -- [--render hero,rear,rear34,front]
        [--samples 256] [--scale 1.0] [--out <dir>] [--save] [--gltf <dir>] [--off]

The shape, the ports, and the apple on the lid, glossy black. The ports come from
tools/connectors.py, set into a pocket cut behind the port panel.

Apple's Tech Specs (support.apple.com/kb/SP659): 197 mm square, 36 mm high. The ports and
their order come from the connections picture on that page; positions on the back are
read off it, scaled to the dark panel's width. Not stated anywhere: how round the corners
are seen from above (15 mm here) and the size of the round foot (156 mm across).

Origin: under the middle of the foot, the front facing -Y. Node names: macmini (the root).
Lamp: led_sleep, the white light on the front.
"""
import math
import os
import sys

import bmesh

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
from common import (K, box, carve, cyl_y, cyl_z, empty, holes, join, obj, round_corners, slab,  # noqa: E402
                    sockets, tint, tube_y)

NAME = "macmini"

S = 197.0 / 2          # half the footprint
R = 15.0               # corner radius seen from above (an estimate)
H = 36.0               # over all, foot included
FOOT_R, FOOT_H = 78.0, 2.6
ROLL = (6.0, 5.0)      # how far the shell rolls in under itself, and over what height
EDGE = 1.6             # the soft top edge
SEG = 10               # segments in each corner

# the dark port panel on the back, and a map from Apple's picture (pixels) onto it
PANEL = (-82.5, 82.5, 5.6, 34.8)


def bx(px):
    """x on the back from Apple's picture: seen from behind its left end is our +x."""
    return 82.5 - (px - 15.0) * 165.0 / 638.0


def bz(py):
    return H - (py - 72.5) * 0.313


# ------------------------------------------------------------------ shell
def outline(d, z):
    """The rounded square, stood in by d, at height z, counter-clockwise from above."""
    h, r = S - d, max(R - d, 0.5)
    pts = []
    for cx, cy, a0 in ((h - r, h - r, 0), (-h + r, h - r, 90), (-h + r, -h + r, 180), (h - r, -h + r, 270)):
        for k in range(SEG + 1):
            a = math.radians(a0 + 90.0 * k / SEG)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
    return pts


def shell():
    """One aluminium piece: it rolls in under itself to the foot, stands straight, and
    rounds softly over the top."""
    a, b = ROLL
    prof = []
    for k in range(7):
        t = math.radians(90.0 * k / 6)
        prof.append((FOOT_H + b * (1 - math.cos(t)), a * (1 - math.sin(t))))
    for k in range(5):
        t = math.radians(90.0 * k / 4)
        prof.append((H - EDGE + EDGE * math.sin(t), EDGE * (1 - math.cos(t))))
    bm = bmesh.new()
    rings = [[bm.verts.new(p) for p in outline(d, z)] for z, d in prof]
    n = len(rings[0])
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    for lo, hi in zip(rings, rings[1:]):
        for k in range(n):
            bm.faces.new([lo[k], lo[(k + 1) % n], hi[(k + 1) % n], hi[k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def build_body(root):
    return obj("shell", shell(), ["alu"], root, smooth=40)


LOGO = 24.0            # how tall the apple on the lid stands, leaf included (an estimate)


def build_front(root):
    obj("foot", cyl_z(0, 0, FOOT_R, 0.0, FOOT_H + 0.5, 96), ["plastic_black"], root)
    # the sleep light, low on the right of the front
    obj("sleep-light", cyl_y(80.0, 11.0, 0.75, -S - 0.05, -S + 0.5, 16), ["led_sleep"], root)


# ------------------------------------------------------------------ back
def build_back(root, shell):
    """Seen from behind, left to right: power button, power inlet, Ethernet, FireWire 800,
    HDMI, Thunderbolt, four USB 3 standing up, the SDXC slot with the two audio jacks
    under it, and the slatted exhaust."""
    y = S + 0.12                  # the panel's face, a hair proud of the shell
    zc, zu = bz(108), bz(112)
    back = dict(facing="+Y")
    ports = [K.place(K.iec_c8(housing=K.rrect(15.6, 8.4, 4.1, 6)), (bx(95), y, zc), **back),
             K.place(K.rj45(latch="up", face=None, lights=False), (bx(158), y, zc), **back),
             K.place(K.firewire800(), (bx(212), y, zu), spin=90, **back),
             K.place(K.hdmi(), (bx(272), y, zc), **back),
             K.place(K.mini_dp(), (bx(325), y, zc), **back)]
    ports += [K.place(K.usb_a(gen=3, tongue="plastic"), (bx(p), y, zu), spin=90, **back) for p in (365, 403, 440, 476)]
    ports.append(K.place(K.sd_slot(w=22.0, h=2.2, depth=5.0), (bx(542), y, zc), **back))
    ports += [K.place(K.audio(ring="panel", proud=0.0), (bx(p), y, bz(147)), **back) for p in (537, 577)]

    carve(shell, PANEL[0] + 1.0, PANEL[1] - 1.0, S - 18.0, S + 2.0, PANEL[2] + 0.6, PANEL[3] - 0.6)
    panel = round_corners(slab(*PANEL[:2], *PANEL[2:], S - 1.0, y, holes(ports), 0), 4.5, 6)
    obj("port-panel", panel, ["panel_dark"], root)
    sockets("ports", ports, root, panel="panel_dark", metal="silver")

    def flat(x0, x1, z0, z1, r=0.6, lift=0.04):
        return C.rrect_y(x0, x1, z0, z1, r, y - 0.2, y + lift, 3)

    # power button: a ring of shadow round a slightly domed key
    px = bx(35)
    shadow = [tube_y(px, zc, 4.6, 4.1, y - 0.2, y + 0.04, 40)]
    plastic = [cyl_y(px, zc, 4.1, y - 0.2, y + 0.25, 40)]
    # the exhaust under the ports, slatted
    x0, x1, z0, z1 = bx(460), bx(210), bz(158), bz(143)
    shadow.append(flat(x0, x1, z0, z1, (z1 - z0) / 2.01))
    n = int((x1 - x0 - 3.0) // 2.6)
    for k in range(n):
        cx = (x0 + x1) / 2 + (k - (n - 1) / 2) * 2.6
        plastic.append(box(cx - 0.45, cx + 0.45, y - 0.2, y + 0.08, z0 + 0.6, z1 - 0.6))
    obj("button-exhaust", join(*[tint(b, 0) for b in shadow], *[tint(b, 1) for b in plastic]),
        ["hole", "panel_dark"], root)


# ------------------------------------------------------------------ build, look, keep
def build(args):
    root = empty(NAME)
    shell = build_body(root)
    C.logo("logo", "apple.svg", root, (0.0, 0.0, H + 0.03), "plastic_gloss", height=LOGO, facing="+Z")
    build_front(root)
    build_back(root, shell)
    C.studio(centre=(0, 0, 0.018), strength=0.55)
    return root


region, model_points = C.region, C.model_points

SHOTS = {
    "hero": lambda: dict(pts=model_points(), az=-32, el=24, res=(1600, 1000), lens=60, margin=0.06),
    "rear34": lambda: dict(pts=model_points(), az=150, el=16, res=(1600, 1000), lens=60, margin=0.06),
    "rear": lambda: dict(pts=region(-S, S, S, S, 0, H), az=180, el=0, ortho=True, res=(1800, 360), margin=0.02),
    "front": lambda: dict(pts=region(-S, S, -S, -S, 0, H), az=0, el=0, ortho=True, res=(1800, 360), margin=0.02),
}


if __name__ == "__main__":
    C.run(NAME, build, SHOTS, default="hero,rear34")
