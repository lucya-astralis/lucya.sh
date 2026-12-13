"""Dell PowerEdge R720 with the 8 x 3.5-inch drive chassis: esxi-01 in the rack.

    blender -b --factory-startup -P tools/rack/r720.py -- [--render front,hero,rear,rear34,panel,drive,top]
        [--samples 256] [--scale 1.0] [--out <dir>] [--save] [--gltf <dir>] [--off] [--lcd esx-01]

Writes renders to tools/rack/renders/ (r720-<shot>.png), --save writes tools/rack/r720.blend,
--gltf the model as .gltf + .bin. --off draws it powered down, every lamp dark.

Measured from Dell's own documents:
  Technical Guide, fig. 18 (chassis dimensions): 482.4 mm over the ears, 444.0 mm body,
  87.3 mm high; without the bezel the front stands 18.0 mm ahead of the rack flange, the
  back panel 684.0 mm behind it and the PSU handles 723.0 mm.
  Owner's Manual: front of the 3.5-inch chassis (fig. 1), LCD control panel (Technical
  Guide fig. 9), drive indicators (fig. 6), drive carrier (fig. 25), cover latch (fig. 13),
  back panel (fig. 7). Positions on the faces are read off those drawings, 0.236 mm a
  pixel at the scale they were measured.

Front: the control panel (power, NMI, ID, VGA, LCD and its three buttons, the slide-out
information tag), vFlash and two USB 2.0 next to it, the slim optical drive on the right
of the top strip, and eight carriers in two rows of four. Back: riser 1 with three
low-profile slots, risers 2 and 3 with two full-height slots each, iDRAC, serial, VGA,
two USB, the four-port network daughter card, and two hot-plug 750 W supplies.

Node names a page can use: r720 (the root), bay-<row><col> (row a on top, columns 1-4
from the left), psu-1, psu-2. Ports (common.ports): vga-front, usb-front-1 and -2 in
front; iDRAC, serial, vga-rear, usb-rear-1 (the upper) and -2, the network daughter
card's 1 to 4 (left to right from behind), and the supplies' inlets PSU1 and PSU2.
The lamps are materials named for what they show (lcd, led_power, led_drive,
led_drive_status, led_link, led_activity, led_psu, led_status_rear, led_id); see
common.LAMPS.
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
from common import (K, box, channel, cyl_y, cyl_z, disc_plate, empty, grid, holes, inst, join, label,  # noqa: E402
                    logo, mirror_x, obj, round_corners, rotate_y, rrect_y, side_studs, slab, sockets, text, tint,
                    tube_y)

NAME = "r720"

# ---- the box, in mm (see the module docstring for where each number comes from)
FLANGE = 2.0                 # the ears' mounting plate, against the rack posts at y = 0
FRONT = -(FLANGE + 18.0)     # the face of the drives and the ears
BACK = 684.0                 # the back panel
REACH = 723.0                # the PSU handles
W2 = 222.0                   # half the body's width
EAR = 19.2                   # each ear: (482.4 - 444.0) / 2
Z0, Z1 = 0.8, 88.1           # 87.3 mm, centred in its two units (88.9 mm)
LID_FROM = 52.6              # the cover starts behind the fixed top over the drive cage

# front, top strip: three modules side by side, then two rows of four carriers
TOP = (60.0, 87.5)
PANEL = (-214.5, -85.0)
USBMOD = (-82.5, -31.5)
ODDBAY = (-29.5, 214.5)
CARRIER_W, CARRIER_H = 105.0, 26.0
COLS = [-162.0, -54.0, 54.0, 162.0]          # centres; 3 mm ribs between, the middle one on the axis
ROWS = [45.0, 16.6]                           # centres, top row first

# back, as seen from the front's axes (x > 0 is the right side, which is the left seen from behind)
RISER1 = [(134.0, 208.0, 68.0, 83.3), (134.0, 208.0, 47.5, 63.0), (134.0, 208.0, 26.0, 41.5)]
RISER2 = [(20.0, 113.0, 67.8, 82.1), (20.0, 113.0, 47.5, 61.8)]
RISER3 = [(-113.0, -24.0, 67.8, 82.1), (-113.0, -24.0, 47.5, 61.8)]
PSU_BAYS = [(-121.5, -31.5), (-216.5, -126.5)]
PSU_Z = (4.4, 43.2)
NDC = (-12.3, 80.5, 3.5, 25.0)
NDC_PORTS = [69.2, 46.3, 23.4, 0.5]
IDRAC = (183.0, 15.2)
SERIAL, VGA = (155.8, 14.0), (121.0, 14.0)
USB_REAR = [(92.0, 19.6), (92.0, 8.2)]
VENTS = (grid(121.0, 132.5, 44.0, 84.0, 3.2, 3.2, 5.4, 5.4)
         + grid(-14.0, 112.0, 37.3, 45.0, 3.2, 3.2, 5.4, 4.4)
         + grid(-29.5, -14.5, 5.0, 27.0, 3.2, 3.2, 5.4, 5.4)
         + grid(-216.0, -146.0, 56.0, 85.5, 3.4, 3.4, 5.4, 5.4))


# ------------------------------------------------------------------ chassis
def build_chassis(root):
    # the sheet metal: bottom and sides in bare zinc, a black cover over the top that
    # folds down a little over each side; the fixed part over the drives, then the lid
    obj("chassis", channel(-W2, W2, -15.0, BACK, Z0, Z1 - 11.0 - Z0, 1.0, 1.6), ["zinc"], root)

    def cover(y0, y1):
        return channel(-W2, W2, y0, y1, Z1, 11.0, 1.0, 2.0, down=True)

    obj("cover-front", cover(-15.0, LID_FROM - 0.6), ["paint_black"], root)
    obj("lid", cover(LID_FROM, BACK), ["paint_black"], root)
    # the latch and its release lock, near the left edge (Owner's Manual fig. 13)
    latch = round_corners(box(-208.0, -192.0, 500.0, 566.0, Z1, Z1 + 0.7), 3.0, 4, axis=2)
    obj("lid-latch", latch, ["plastic_gloss"], root)
    obj("lid-lock", join(tint(cyl_z(-200.0, 552.0, 4.0, Z1 + 0.7, Z1 + 1.1), 0),
                         tint(box(-200.4, -199.6, 549.4, 554.6, Z1 + 1.1, Z1 + 1.15), 1)),
        ["zinc", "print_dark"], root)
    # what is inside reads as dark through every gap and vent
    # (it stops behind the slots' brackets, which stand 1 mm in from the back)
    obj("inside", box(-W2 + 1.05, W2 - 1.05, -10.5, BACK - 2.4, Z0 + 1.05, Z1 - 1.05), ["hole"], root)
    # the service tag's pull-out twin on the lid, by the back, and the rail pins
    label("lid-label", 60.0, 170.0, BACK - 118.0, BACK - 60.0, Z1, root, seed=720, mark="dell.svg",
          title="PowerEdge R720", lines=("Regulatory Model: E14S", "Regulatory Type: E14S001",
                                         "100-240V~ 10A-5A 50/60Hz"), signs=("ce.svg", "fcc.svg", "weee.svg"))
    for side in (-1, 1):
        side_studs(f"rail-pins-{'left' if side < 0 else 'right'}", side * W2,
                   [(40.0, 30.0), (330.0, 30.0), (620.0, 30.0)], root)


def build_ears(root):
    # moulded covers over the mounting plates, a lighter pull in the lower half (fig. 1)
    for side, name in ((1, "ear-right"), (-1, "ear-left")):
        parts = [tint(rrect_y(W2, W2 + EAR, Z0, Z1, 2.0, FRONT, -FLANGE), 0),
                 tint(rrect_y(W2 + 2.0, W2 + EAR - 1.8, 4.0, 40.5, 1.2, FRONT - 0.4, FRONT + 0.1), 1),
                 tint(box(W2, W2 + EAR, -FLANGE, 0.0, Z0, Z1), 2)]
        bm = join(*parts)
        if side < 0:
            mirror_x(bm)
        obj(name, bm, ["plastic_dark", "plastic_grey", "zinc"], root)


# ------------------------------------------------------------------ front
def build_front_frame(root):
    holes = []
    for x0, x1 in (PANEL, USBMOD, ODDBAY):
        holes.append((x0 - 0.3, x1 + 0.3, TOP[0] - 0.3, TOP[1] + 0.3))
    for cz in ROWS:
        for cx in COLS:
            holes.append((cx - CARRIER_W / 2 - 0.3, cx + CARRIER_W / 2 + 0.3,
                          cz - CARRIER_H / 2 - 0.3, cz + CARRIER_H / 2 + 0.3))
    obj("front-frame", slab(-W2, W2, Z0, Z1, FRONT + 0.4, -15.0, holes, 0, 0, 1),
        ["paint_black", "hole"], root)


def build_control_panel(root, lcd_text):
    """The LCD control panel, after the Technical Guide's photo of it (fig. 9)."""
    x0, x1 = PANEL
    z0, z1 = TOP
    y = FRONT
    vga = (-172.5, 73.9)
    port = K.place(K.dsub("vga", proud=0.6, screws=False), (vga[0], y, vga[1]))
    cuts = port.cut + [(-131.0, -94.5, 70.2, 77.0),            # LCD window
                       (-132.0, -93.5, 62.4, 67.0)]            # information tag slot
    obj("panel", join(slab(x0, x1, z0, z1, y, y + 2.5, cuts, 0, 1, 1),
                      tint(box(x0, x1, y + 2.5, -6.0, z0, z1), 1)),
        ["plastic_gloss", "plastic_black"], root)
    sockets("panel-vga", [port], root, panel="plastic_gloss")
    C.ports([port], ["vga-front"], root)
    obj("panel-vga-screws", join(cyl_y(vga[0] - 12.4, vga[1], 1.3, y - 0.05, y + 0.5, 16),
                                 cyl_y(vga[0] + 12.4, vga[1], 1.3, y - 0.05, y + 0.5, 16)), ["hole"], root)
    # power button with its lamp around it, the NMI pinhole, the blue ID button
    obj("power-ring", tube_y(-204.0, 73.6, 3.2, 2.45, y - 0.45, y + 0.2), ["led_power"], root)
    obj("power-button", cyl_y(-204.0, 73.6, 2.45, y - 0.65, y + 0.2), ["plastic_dark"], root)
    obj("nmi", cyl_y(-196.0, 68.8, 0.7, y - 0.05, y + 0.5, 12), ["hole"], root)
    obj("id-button", cyl_y(-193.5, 73.6, 1.5, y - 0.55, y + 0.2, 20), ["led_id"], root)
    # LCD menu buttons: left, select, right
    keys = [tint(rrect_y(x, x + 5.4, 74.6, 79.9, 0.8, y - 0.55, y + 0.1), 0) for x in (-152.5, -146.4, -140.3)]
    obj("lcd-buttons", join(*keys), ["plastic_dark"], root)
    text("lcd-key-left", "<", 3.6, root, (-149.8, y - 0.57, 76.0), "print_white")
    text("lcd-key-right", ">", 3.6, root, (-137.6, y - 0.57, 76.0), "print_white")
    tick = join(rotate_y(box(-144.9, -143.9, y - 0.6, y - 0.56, 75.8, 77.6), -144.4, 76.7, 40),
                rotate_y(box(-143.8, -142.8, y - 0.6, y - 0.56, 75.6, 79.0), -143.3, 77.3, -35))
    obj("lcd-key-select", tick, ["print_white"], root)
    # the LCD, lit blue, with the host's name on it
    obj("lcd", box(-131.0, -94.5, -18.6, -17.4, 70.2, 77.0), ["lcd"], root)
    text("lcd-text", lcd_text, 3.4, root, (-129.4, -18.65, 72.3), "lcd_text", align="LEFT")
    # the information tag: a slide-out label, dark grips at its ends
    obj("info-tag", join(tint(box(-127.5, -98.0, y - 0.3, y + 2.4, 62.9, 66.5), 0),
                         tint(box(-131.5, -127.5, y - 0.3, y + 2.4, 62.9, 66.5), 1),
                         tint(box(-98.0, -94.0, y - 0.3, y + 2.4, 62.9, 66.5), 1)),
        ["plastic_grey", "plastic_black"], root)
    # prints: Dell's mark, the model, the video icon
    logo("panel-logo", "dell.svg", root, (-207.6, y - 0.02, 82.3), "print_white", height=7.0)
    text("panel-model", "PowerEdge R720", 4.0, root, (-113.2, y - 0.02, 79.4), "print_white", shear=0.22)
    text("panel-vga-icon", "IOI", 2.6, root, (vga[0], y - 0.02, 66.3), "print_white")


def build_usb_module(root):
    x0, x1 = USBMOD
    z0, z1 = TOP
    y = FRONT
    # two USB 2.0 ports, and the vFlash card slot over them
    ports = [K.place(K.usb_a(gen=2), (cx, y, 65.4)) for cx in (-67.0, -46.5)]
    ports.append(K.place(K.sd_slot(w=25.6, h=2.2, depth=4.0), (-57.5, y, 80.6)))
    cuts = holes(ports)
    obj("usb-module", join(slab(x0, x1, z0, z1, y, y + 2.5, cuts, 0, 1, 1),
                           tint(slab(x0, x1, z0, z1, y + 2.5, -6.0, cuts, 1), 1)),
        ["plastic_gloss", "plastic_black"], root)
    sockets("usb-front", ports, root, panel="plastic_gloss")
    C.ports(ports, ["usb-front-1", "usb-front-2"], root)       # the vFlash slot is no port


def build_optical(root):
    x0, x1 = ODDBAY
    z0, z1 = TOP
    y = FRONT + 0.2
    odd = (68.0, 196.0, 61.5, 74.2)      # a 128 x 12.7 mm slim drive
    obj("optical-bay", join(slab(x0, x1, z0, z1, y, y + 2.3, [(odd[0] - 0.2, odd[1] + 0.2, odd[2] - 0.2, odd[3] + 0.2)], 0, 1, 1),
                            tint(box(x0, x1, y + 2.3, -6.0, z0, z1), 1)),
        ["plastic_black", "hole"], root)
    yo = FRONT
    obj("optical-drive", join(tint(box(odd[0], odd[1], yo, -6.0, odd[2], odd[3]), 0),
                              tint(box(odd[0] + 0.5, odd[1] - 0.5, yo - 0.04, yo + 0.1, 72.9, 73.2), 1)),
        ["plastic_gloss", "hole"], root)
    obj("optical-eject", rrect_y(176.5, 184.5, 63.0, 65.8, 0.8, yo - 0.45, yo + 0.1), ["plastic_dark"], root)
    obj("optical-led", box(171.0, 173.5, yo - 0.12, yo + 0.05, 63.9, 64.9), ["lightpipe"], root)
    obj("optical-pinhole", cyl_y(188.5, 64.4, 0.55, yo - 0.04, yo + 0.5, 12), ["hole"], root)
    logo("optical-logo", "dvd.svg", root, (80.0, yo - 0.02, 67.2), "print_white", width=8.0, drop=(1,))


def build_carriers(root):
    """Eight 3.5-inch carriers: activity and status lamps, the release button in its
    bezel, and the silver lever with its four windows and the finger pull (figs. 6, 25).
    Built once at the origin, front face at y = 0; every bay shares the meshes."""
    w2, h2 = CARRIER_W / 2, CARRIER_H / 2
    proto = empty("carrier", root)
    parts = []
    lever_holes = [(x, x + 8.2, -6.8, 6.8) for x in (-22.1, -9.7, 2.5, 14.7)] + [(30.0, 44.5, -5.0, 5.0)]
    parts.append(obj("carrier-lever", round_corners(slab(-29.1, w2 - 0.3, -h2 + 1.0, h2 - 1.0, 0.0, 1.8, lever_holes), 3.0, 4),
                     ["silver"], proto))
    parts.append(obj("carrier-body", box(-w2, w2, 1.8, 9.0, -h2, h2), ["plastic_black"], proto))
    parts.append(obj("carrier-bezel", join(tint(rrect_y(-46.2, -33.8, -6.8, 6.8, 1.5, 0.8, 1.8), 0),
                                           tint(tube_y(-40.0, 0.0, 3.6, 2.4, 0.4, 0.8, 32), 1),
                                           tint(cyl_y(-40.0, 0.0, 2.4, 0.5, 0.8, 32), 2)),
                     ["silver", "bronze", "plastic_dark"], proto))
    parts.append(obj("carrier-window", box(-51.6, -47.3, 1.2, 1.8, -4.0, 6.0), ["plastic_grey"], proto))
    parts.append(obj("carrier-activity", box(-50.6, -48.3, 0.9, 1.2, 2.6, 5.1), ["led_drive"], proto))
    parts.append(obj("carrier-status", box(-50.6, -48.3, 0.9, 1.2, -3.1, -0.7), ["led_drive_status"], proto))
    for r, cz in enumerate(ROWS):
        for c, cx in enumerate(COLS):
            bay = empty(f"bay-{'ab'[r]}{c + 1}", root, (cx, FRONT - 0.2, cz))
            for p in parts:
                inst(f"{p.name}.{'ab'[r]}{c + 1}", p, bay)
    for p in parts:   # the prototype itself stays out of the model
        bpy.data.objects.remove(p)
    bpy.data.objects.remove(proto)


# ------------------------------------------------------------------ back
def build_back(root):
    y = BACK
    idrac = K.place(K.rj45(latch="down"), (IDRAC[0], y, IDRAC[1]), "+Y")
    ndc = [K.place(K.rj45(latch="down"), (cx, y + 0.6, 16.0), "+Y") for cx in NDC_PORTS]
    serial = K.place(K.dsub("serial", proud=4.0), (SERIAL[0], y + 0.1, SERIAL[1]), "+Y")
    vga = K.place(K.dsub("vga", proud=4.0), (VGA[0], y + 0.1, VGA[1]), "+Y")
    usb = [K.place(K.usb_a(gen=2), (cx, y, cz), "+Y") for cx, cz in USB_REAR]
    cuts = list(RISER1 + RISER2 + RISER3 + VENTS)
    cuts += [(x0, x1, PSU_Z[0], PSU_Z[1]) for x0, x1 in PSU_BAYS]
    cuts.append(NDC)
    cuts += holes([idrac, serial, vga] + usb)
    obj("back-panel", slab(-W2 + 1.0, W2 - 1.0, Z0 + 1.0, Z1 - 1.0, y - 1.0, y, cuts, 1, 0, 0),
        ["zinc", "hole"], root)

    # expansion slots: blank brackets set in, each with its row of vents
    for k, (x0, x1, z0, z1) in enumerate(RISER1 + RISER2 + RISER3, 1):
        cz = (z0 + z1) / 2
        vx0, vx1 = (x0 + 10.0, x1 - 6.0) if x0 > 120 else (x0 + 8.0, x1 - 8.0)
        obj(f"slot-{k}", slab(x0 + 0.3, x1 - 0.3, z0 + 0.3, z1 - 0.3, y - 2.0, y - 1.0,
                              grid(vx0, vx1, cz - 1.7, cz + 1.7, 3.4, 3.4, 5.0, 4.0)), ["zinc_dark"], root)
    obj("riser-1-labels", box(208.5, 218.0, y, y + 0.6, 26.0, 83.3), ["zinc"], root)
    for n, (x0, x1, z0, z1) in zip("123", RISER1):
        text(f"slot-label-{n}", n, 6.0, root, (213.2, y + 0.62, (z0 + z1) / 2 - 2.1), "print_dark", facing="+Y")
    for name, (bx0, bx1), slots, digits, clip in (
            ("riser-2", (-7.5, 7.0), RISER2, "45", (114.5, 119.5)),
            ("riser-3", (-142.4, -126.8), RISER3, "67", (-21.5, -16.5))):
        obj(f"{name}-tab", join(tint(box(bx0, bx1, y, y + 2.0, 44.0, 85.7), 0),
                                tint(box(bx0 + 1.0, bx1 - 1.0, y + 2.0, y + 2.6, 44.5, 47.8), 1)),
            ["zinc", "blue_touch"], root)
        for n, (x0, x1, z0, z1) in zip(digits, slots):
            text(f"slot-label-{n}", n, 6.5, root, ((bx0 + bx1) / 2, y + 2.02, (z0 + z1) / 2 - 2.3), "print_dark",
                 facing="+Y")
            obj(f"slot-clip-{n}", rrect_y(clip[0], clip[1], (z0 + z1) / 2 - 5.0, (z0 + z1) / 2 + 5.0, 1.0, y, y + 2.0),
                ["plastic_black"], root)

    # the I/O row, left to right as seen from behind
    obj("id-button-rear", join(tint(tube_y(211.8, 14.0, 3.4, 2.3, y, y + 1.6), 0),
                               tint(cyl_y(211.8, 14.0, 2.3, y, y + 1.3), 1)),
        ["led_status_rear", "plastic_gloss"], root)
    obj("id-connector", join(tint(tube_y(199.8, 14.0, 2.4, 1.3, y, y + 1.0, 24), 0),
                             tint(cyl_y(199.8, 14.0, 1.3, y - 0.8, y + 0.95, 24), 1)),
        ["zinc", "hole"], root)
    sockets("idrac", [idrac], root)
    C.ports([idrac], ["iDRAC"], root)
    text("idrac-label", "iDRAC", 2.6, root, (IDRAC[0], y + 0.02, 4.6), "print_dark", facing="+Y")
    # serial and VGA, each on its colour-coded field
    for name, port, area, colour in (("serial", serial, (136.2, 170.6), "port_cyan"),
                                     ("vga", vga, (101.5, 136.2), "port_blue")):
        obj(f"{name}-area", slab(area[0], area[1], 3.5, 23.5, y, y + 0.1, port.cut), [colour], root)
        sockets(name, [port], root, panel=colour)
    C.ports([serial, vga], ["serial", "vga-rear"], root)
    sockets("usb-rear", usb, root)
    C.ports(usb, ["usb-rear-1", "usb-rear-2"], root)
    # network daughter card: four gigabit jacks, their link and activity lamps in them
    x0, x1, z0, z1 = NDC
    obj("ndc", slab(x0, x1, z0, z1, y - 1.5, y + 0.6, holes(ndc)), ["zinc_dark"], root)
    sockets("ndc-jacks", ndc, root, panel="zinc_dark")
    C.ports(ndc, ["1", "2", "3", "4"], root)                  # the NDC's, left to right from behind
    # the black bar over the NDC, and the two holes under the vents on the right
    obj("back-bar", rrect_y(-17.0, 113.0, 29.5, 35.5, 2.95, y, y + 2.5, 6), ["plastic_black"], root)
    obj("back-holes", join(cyl_y(-157.8, 50.5, 2.8, y - 0.6, y + 0.1, 24),
                           cyl_y(-175.7, 50.5, 2.8, y - 0.6, y + 0.1, 24)), ["hole"], root)
    build_psus(root)


def build_psus(root):
    """Two hot-plug supplies. Seen from behind: the handle with its orange release on the
    side toward the middle, the C14 inlet, the status lamp and the fan."""
    (x0, x1), (z0, z1) = PSU_BAYS[0], PSU_Z
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    w2, h2 = (x1 - x0) / 2 - 0.3, (z1 - z0) / 2 - 0.3
    y = BACK + 1.5
    first = empty("psu-1", root, (cx, 0.0, cz))
    fx = -18.7                     # the fan, from the supply's middle
    inlet = K.place(K.iec_c14(), (22.5, y, 0.0), "+Y", spin=90)    # earth toward the handle
    parts = []
    # a sleeve, dark inside, and the face plate with openings for the fan and the inlet
    parts.append(obj("psu-body", join(tint(slab(-w2, w2, -h2, h2, 600.0, y - 0.8, [(-w2 + 1.0, w2 - 1.0, -h2 + 1.0, h2 - 1.0)]), 0),
                                      tint(box(-w2 + 1.0, w2 - 1.0, 600.0, y - 9.5, -h2 + 1.0, h2 - 1.0), 1),
                                      tint(slab(-w2, w2, -h2, h2, y - 0.8, y,
                                                [(fx - 17.8, fx + 17.8, -17.8, 17.8)] + inlet.cut), 0)),
                     ["psu", "hole"], first))
    spokes = [rotate_y(box(fx - 1.1, fx + 1.1, y - 0.8, y, 6.0, 17.2), fx, 0.0, a) for a in (45, 135, 225, 315)]
    parts.append(obj("psu-guard", join(tint(disc_plate(fx, 0.0, 17.8, 17.0, y - 0.8, y), 0), *[tint(s, 0) for s in spokes],
                                       tint(cyl_y(fx, 0.0, 6.5, y - 1.5, y + 0.1, 32), 1),
                                       tint(cyl_y(fx, 0.0, 16.6, y - 8.0, y - 7.0, 32), 2),
                                       *[tint(cyl_y(fx + sx * 15.6, sz * 15.6, 1.3, y, y + 0.6, 12), 3)
                                         for sx in (-1, 1) for sz in (-1, 1)]),
                     ["psu", "plastic_black", "fan", "zinc"], first))
    parts.append(obj("psu-label", _psu_label(y + 0.12), ["print_white"], first, smooth=0, mm=False))
    parts.append(sockets("psu-inlet", [inlet], first, panel="psu"))
    hx0, hx1 = w2 - 8.0, w2 - 1.0
    parts.append(obj("psu-handle", join(tint(box(hx0, hx1, y, REACH - 1.0, h2 - 4.5, h2 - 0.5), 0),
                                        tint(box(hx0, hx1, y, REACH - 1.0, -h2 + 0.5, -h2 + 4.5), 0),
                                        tint(rrect_y(hx0, hx1, -h2 + 0.5, h2 - 0.5, 2.0, REACH - 8.0, REACH - 1.0), 0),
                                        tint(box(hx0 + 0.5, hx1 - 0.5, REACH - 1.0, REACH, 2.0, 10.0), 1)),
                     ["plastic_black", "orange"], first))
    parts.append(obj("psu-led", box(5.0, 8.0, y, y + 0.3, -15.0, -13.0), ["led_psu"], first))
    second = empty("psu-2", root, ((PSU_BAYS[1][0] + PSU_BAYS[1][1]) / 2, 0.0, cz))
    for p in parts:
        inst(p.name.replace("psu-", "psu2-"), p, second)
    # a shared mesh is no second port: each supply marks its own inlet
    C.ports([inlet], ["PSU1"], first)
    C.ports([inlet], ["PSU2"], second)


def _psu_label(y):
    """'750W' on the fan hub, as a mesh in metres for obj(mm=False)."""
    import bmesh
    from mathutils import Matrix
    cu = bpy.data.curves.new("psu-label", "FONT")
    cu.body, cu.size, cu.align_x, cu.align_y = "750W", 3.0 * C.MM, "CENTER", "CENTER"
    tmp = bpy.data.objects.new("tmp", cu)
    me = bpy.data.meshes.new_from_object(tmp)
    bpy.data.objects.remove(tmp)
    bpy.data.curves.remove(cu)
    bm = bmesh.new()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)
    m = Matrix.Translation((-18.7 * C.MM, y * C.MM, 0)) @ Matrix.Rotation(C.D(180), 4, "Z") @ Matrix.Rotation(C.D(90), 4, "X")
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return bm


# ------------------------------------------------------------------ build, look, keep
def build(args):
    root = empty(NAME)
    build_chassis(root)
    build_ears(root)
    build_front_frame(root)
    build_control_panel(root, args.lcd)
    build_usb_module(root)
    build_optical(root)
    build_carriers(root)
    build_back(root)
    C.studio()
    return root


region, model_points = C.region, C.model_points

SHOTS = {
    # straight at the front and the back, orthographic, to lay over Dell's drawings
    "front": lambda: dict(pts=region(-W2 - EAR, W2 + EAR, FRONT, FRONT, Z0, Z1), az=0, el=0, ortho=True,
                          res=(2400, 480), margin=0.02),
    "rear": lambda: dict(pts=region(-W2, W2, BACK, BACK, Z0, Z1), az=180, el=0, ortho=True,
                         res=(2400, 480), margin=0.02),
    "hero": lambda: dict(pts=model_points(), az=-34, el=20, res=(1920, 1080), lens=50, margin=0.05),
    "rear34": lambda: dict(pts=model_points(), az=146, el=18, res=(1920, 1080), lens=50, margin=0.05),
    "top": lambda: dict(pts=model_points(), az=-20, el=62, res=(1920, 1080), lens=50, margin=0.05),
    "panel": lambda: dict(pts=region(-W2 - EAR, -25.0, FRONT, FRONT, 55.0, Z1), az=-14, el=8,
                          res=(1800, 640), lens=85, margin=0.04),
    "drive": lambda: dict(pts=region(-W2 - EAR, -100.0, FRONT, FRONT, 28.0, 62.0), az=-18, el=10,
                          res=(1600, 700), lens=85, margin=0.04),
}


if __name__ == "__main__":
    C.run(NAME, build, SHOTS, default="front,hero,rear34",
          extra=lambda ap: ap.add_argument("--lcd", default="esx-01", help="what the LCD shows"))
