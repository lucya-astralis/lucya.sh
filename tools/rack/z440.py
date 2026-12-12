"""HP Z440 Workstation, built from the shapes all the Z towers of its day share (hpz.py).

    blender -b --factory-startup -P tools/rack/z440.py -- [--render front,rear,hero,rear34]
        [--samples 256] [--scale 1.0] [--out <dir>] [--save] [--gltf <dir>] [--off]

HP's datasheet: 432 x 169 x 445 mm (H x W x D) standing; two 5.25-inch bays and a slim
optical bay; in front four USB 3.0 ports, headset and microphone; behind four USB 3.0,
two USB 2.0, two PS/2, the network port, audio in and out; six slots. Its front as the
datasheet's photo shows it: the handle in the top with its row of teeth and the name
beside it, a blank and the card reader in the bays, the slim drive, the upright power
button, the HP mark embossed on the left side panel. Its back is not shown: it is the
Z230's, with these ports.

Origin: under the middle of the front, on the floor; the front faces -Y. Node names:
z440 (the root). Lamps: led_system, led_drive, led_link, led_activity.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import hpz  # noqa: E402

NAME = "z440"

T = hpz.Tower(
    name=NAME, H=432.0, W=169.0, D=445.0, label="Z440",
    handle=(22.0, 70.0), teeth=True,
    bays=[(74.0, 114.0, "blank"), (116.0, 158.0, "reader")], odd=(160.0, 173.0), fins_top=176.0,
    strip=dict(label=(24.0, 68.0), power=194.0, light=214.0, usb=(228.0, 238.0, 248.0, 258.0),
               audio=(272.0, 284.0)),
    power="bar", usb=[3, 3, 3, 3], logo=(29.0, 34.0, 27.0), side_logo=True,
    slots=6, fan_v=205.0,
    io=[("ps2-purple", 21.0, 128.0), ("ps2-green", 38.0, 128.0),
        ("usb2", 17.0, 152.0), ("usb2", 26.0, 152.0), ("rj45", 41.0, 153.0),
        ("usb3", 16.0, 182.0), ("usb3", 25.0, 182.0), ("usb3", 34.0, 182.0), ("usb3", 43.0, 182.0),
        ("audio-blue", 22.0, 212.0), ("audio-teal", 36.0, 212.0)],
)
H, W, D = T.H, T.W, T.D


def build(args):
    return hpz.build(T)


SHOTS = hpz.shots(T)


if __name__ == "__main__":
    C.run(NAME, build, SHOTS, default="front,hero,rear34")
