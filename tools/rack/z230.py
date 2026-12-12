"""HP Z230 Tower Workstation, built from the shapes all the Z towers of its day share
(hpz.py).

    blender -b --factory-startup -P tools/rack/z230.py -- [--render front,rear,hero,rear34]
        [--samples 256] [--scale 1.0] [--out <dir>] [--save] [--gltf <dir>] [--off]

HP's QuickSpecs (c04111362): 399 x 170 x 442 mm (H x W x D) standing; the handle in the
top 5.25-inch bay, the media card reader in the second, the slim drive under them; the
round power button with its blue light, a USB 2.0 charging port, a USB 2.0 port and two
USB 3.0 ports, headphone and microphone, top to bottom; behind, the two PS/2 ports, two
USB 2.0 and the network port, two DisplayPort, DVI-I, two USB 3.0 and two USB 2.0, three
audio jacks, five slots. Everywhere else as on its photos.

Origin: under the middle of the front, on the floor; the front faces -Y. Node names:
z230 (the root). Lamps: led_button, led_drive, led_link, led_activity.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import hpz  # noqa: E402

NAME = "z230"

T = hpz.Tower(
    name=NAME, H=399.0, W=170.0, D=442.0, label="Z230",
    handle=(12.0, 50.0), teeth=False,
    bays=[(54.0, 96.0, "reader")], odd=(99.0, 112.0), fins_top=115.0,
    strip=dict(label=(122.0, 156.0), power=168.0, light=184.0, usb=(200.0, 210.0, 220.0, 230.0),
               audio=(246.0, 258.0)),
    power="round", usb=[2, 2, 3, 3], logo=(30.0, 44.0, 26.0), side_logo=False,
    slots=5, fan_v=200.0,
    io=[("ps2-purple", 21.0, 128.0), ("ps2-green", 38.0, 128.0),
        ("usb2", 17.0, 152.0), ("usb2", 26.0, 152.0), ("rj45", 41.0, 153.0),
        ("dp", 20.0, 178.0), ("dp", 34.0, 178.0), ("dvi", 24.0, 211.0),
        ("usb3", 16.0, 243.0), ("usb3", 25.0, 243.0), ("usb2", 34.0, 243.0), ("usb2", 43.0, 243.0),
        ("audio-blue", 17.0, 263.0), ("audio-teal", 29.0, 263.0), ("audio-red", 41.0, 263.0)],
)
H, W, D = T.H, T.W, T.D


def build(args):
    return hpz.build(T)


SHOTS = hpz.shots(T)


if __name__ == "__main__":
    C.run(NAME, build, SHOTS, default="front,hero,rear34")
