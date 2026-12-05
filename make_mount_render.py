"""A picture of the finished mount in gray PLA, with the ACE on it. The arch's
width, the caps and the height are measured; the printer's base and the ACE's
shape are plain stand-ins. Writes k4_mounted_preview.png."""

import math
import os

import make_top_mount as tm
import make_cap_seat as cs
import make_riser as mr

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from make_riser import block, to_trimesh


OUTPUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "k4_mounted_preview.png")
PANEL = (820, 860)
HEADER = 60

PLA = (118, 121, 127, 255)
COUPLER = (95, 98, 104, 255)
SILVER = (205, 205, 200, 255)
WHITE = (240, 240, 236, 255)
ACE = (60, 64, 72, 255)
TABLE = (222, 205, 180, 255)
RED = (175, 25, 25)


def font(size, bold=False):
    return ImageFont.truetype(os.path.join(r"C:\Windows\Fonts", "arialbd.ttf" if bold else "arial.ttf"), size)


def project(point, scale, center, elevation, azimuth):
    az, el = math.radians(azimuth), math.radians(elevation)
    spin = np.array([[math.cos(az), -math.sin(az), 0.0], [math.sin(az), math.cos(az), 0.0], [0.0, 0.0, 1.0]])
    tilt = np.array([[1.0, 0.0, 0.0], [0.0, math.sin(el), math.cos(el)], [0.0, -math.cos(el), math.sin(el)]])
    rotation = tilt @ spin
    p, c = rotation @ np.asarray(point, float), rotation @ np.asarray(center, float)
    return PANEL[0] / 2 + (p[0] - c[0]) * scale, PANEL[1] / 2 - (p[1] - c[1]) * scale + HEADER


def panel(title, parts, view, labels=(), lines=()):
    scale, center, elevation, azimuth = view
    canvas = Image.new("RGB", (PANEL[0], PANEL[1] + HEADER), "white")
    canvas.paste(mr.zbuffer_render(parts, PANEL, scale, center, elevation, azimuth), (0, HEADER))
    draw = ImageDraw.Draw(canvas)
    draw.text((20, 18), title, font=font(26, True), fill=(30, 30, 30))
    for a, b in lines:
        pa, pb = project(a, *view), project(b, *view)
        draw.line([pa, pb], fill=RED, width=3)
        for p in (pa, pb):
            draw.ellipse([p[0] - 4, p[1] - 4, p[0] + 4, p[1] + 4], fill=RED)
    for point, text, offset in labels:
        x, y = project(point, *view)
        draw.multiline_text((x + offset[0], y + offset[1]), text, font=font(20, True), fill=RED,
                            stroke_width=3, stroke_fill="white", spacing=3)
    return canvas


def main():
    printer = tm.stand_in_printer()
    arch = []
    for i, solid in enumerate(printer):
        colour = WHITE if i < 2 else SILVER
        arch.append(("Kobra 4", to_trimesh(solid), colour))
    table = [("table", to_trimesh(block(-340, 340, -300, 380, tm.DESK_Z - 8, tm.DESK_Z)), TABLE)]

    seat = cs.make_seat().translate([cs.SEAM_X, 0, 0])
    upper, lower, coupler = tm.make_leg_upper(), tm.make_leg_lower(), tm.make_coupler()
    mount = [(name, to_trimesh(p), PLA) for name, p in tm.quarters().items()]
    mount += [("seat", to_trimesh(s), PLA) for s in (seat, seat.mirror([1, 0, 0]))]
    for s in (upper, lower, upper.mirror([1, 0, 0]), lower.mirror([1, 0, 0])):
        mount.append(("leg", to_trimesh(s), PLA))
    mount += [("coupler", to_trimesh(c), COUPLER) for c in (coupler, coupler.mirror([1, 0, 0]))]
    ace = [("ACE 2 Pro", to_trimesh(block(-tm.ACE_W / 2, tm.ACE_W / 2, tm.ACE_Y0, tm.ACE_Y0 + tm.ACE_D,
                                          tm.SHELF_TOP, tm.SHELF_TOP + tm.ACE_H)), ACE)]
    everything = table + arch + mount + ace

    top = tm.SHELF_TOP + tm.ACE_H
    side_y = tm.SHELF_Y1
    views = [
        panel("From the front", everything, (0.82, (0, 100, -115), 18.0, -32.0),
              [((0, tm.ACE_Y0, tm.SHELF_TOP + 120), "ACE 2 Pro", (-60, -14))]),
        panel("From the back", everything, (0.82, (0, 100, -115), 18.0, 148.0),
              [((tm.LEG_XC, tm.LEG_Y1, -230), "legs reach\nthe table", (-150, -20))]),
        panel("From the side (front on the left)", table + arch + mount + ace, (0.82, (120, 0, -115), 1.0, -90.0),
              [((0, 0, tm.DESK_Z - 8), "", (0, 0)),
               ((side_y / 2, 0, top + 18), "about 27 cm behind the beam's middle", (-180, -36)),
               ((0, 0, -220), "beam's\nmiddle", (-85, -20))],
              lines=[((0, 0, top + 18), (0, side_y, top + 18))]),
    ]
    width, height = PANEL[0], PANEL[1] + HEADER
    sheet = Image.new("RGB", (width * 3, height + 44), "white")
    for i, view in enumerate(views):
        sheet.paste(view, (i * width, 0))
    ImageDraw.Draw(sheet).text((20, height + 10),
                               "Dark gray = your printed parts.  Very dark box = the ACE 2 Pro, as a plain block.  "
                               "The printer's base is a rough stand-in; the beam, caps, width and height come from your measurements.",
                               font=font(20), fill=(70, 70, 70))
    sheet.save(OUTPUT)
    print(OUTPUT, sheet.size)


if __name__ == "__main__":
    main()
