"""Shows how the mount goes together: end cap, seat, shelf, ACE. The seat is blue
and the shelf orange here so they can be told apart; both really print in gray.
The printer's base and the ACE's shape are stand-ins. Writes k4_how_it_mounts.png."""

import math
import os
import textwrap

import make_top_mount as tm
import make_cap_seat as cs
import make_riser as mr

import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont
from shapely.affinity import translate
from shapely.geometry import box

from make_riser import block, to_trimesh


OUTPUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "k4_how_it_mounts.png")
PANEL = (800, 700)
HEADER = 96

SHELF = (230, 120, 50, 255)
SEAT = (60, 120, 205, 255)
LEG = (205, 105, 45, 255)
SILVER = (195, 195, 190, 255)
WHITE = (242, 242, 238, 255)
ACE = (60, 64, 72, 255)
ACE_GHOST = (70, 74, 84, 80)
TABLE = (222, 205, 180, 255)
ARROW = (215, 40, 40, 255)
RED = (175, 25, 25)


def font(size, bold=False):
    return ImageFont.truetype(os.path.join(r"C:\Windows\Fonts", "arialbd.ttf" if bold else "arial.ttf"), size)


def arrow(start, end, radius=2.0):
    start, end = np.asarray(start, float), np.asarray(end, float)
    way = (end - start) / np.linalg.norm(end - start)
    head = radius * 6
    cone = trimesh.creation.cone(radius=radius * 2.8, height=head)
    cone.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], way))
    cone.apply_translation(end - way * head)
    return [("arrow", trimesh.creation.cylinder(radius=radius, segment=[start, end - way * head]), ARROW), ("arrow", cone, ARROW)]


def project(point, scale, center, elevation, azimuth):
    az, el = math.radians(azimuth), math.radians(elevation)
    spin = np.array([[math.cos(az), -math.sin(az), 0.0], [math.sin(az), math.cos(az), 0.0], [0.0, 0.0, 1.0]])
    tilt = np.array([[1.0, 0.0, 0.0], [0.0, math.sin(el), math.cos(el)], [0.0, -math.cos(el), math.sin(el)]])
    rotation = tilt @ spin
    p, c = rotation @ np.asarray(point, float), rotation @ np.asarray(center, float)
    return PANEL[0] / 2 + (p[0] - c[0]) * scale, PANEL[1] / 2 - (p[1] - c[1]) * scale + HEADER


def panel(step, title, caption, parts, view, labels=()):
    canvas = Image.new("RGB", (PANEL[0], PANEL[1] + HEADER), "white")
    scale, center, elevation, azimuth = view
    canvas.paste(mr.zbuffer_render(parts, PANEL, scale, center, elevation, azimuth), (0, HEADER))
    draw = ImageDraw.Draw(canvas)
    draw.ellipse([16, 14, 60, 58], fill=(40, 90, 170))
    draw.text((38, 36), str(step), font=font(26, True), fill="white", anchor="mm")
    draw.text((74, 12), title, font=font(26, True), fill=(30, 30, 30))
    draw.multiline_text((74, 44), "\n".join(textwrap.wrap(caption, 78)), font=font(17), fill=(70, 70, 70), spacing=3)
    draw.line([(0, 0), (0, PANEL[1] + HEADER)], fill=(225, 225, 225))
    draw.line([(0, 0), (PANEL[0], 0)], fill=(225, 225, 225))
    for point, text, offset in labels:
        x, y = project(point, *view)
        at = (x + offset[0], y + offset[1])
        x0, y0, x1, y1 = draw.multiline_textbbox(at, text, font=font(19, True), spacing=2)
        near = (min(max(x, x0), x1), min(max(y, y0), y1))
        if math.dist(near, (x, y)) > 18:
            draw.line([near, (x, y)], fill=RED, width=2)
        draw.multiline_text(at, text, font=font(19, True), fill=RED, stroke_width=3, stroke_fill="white", spacing=2)
    return canvas


def glue_area():
    """How much of a seat's flat top touches the shelf."""
    half = cs.SEAT_HALF
    roof = box(cs.SEAM_X - cs.TONGUE, -half, cs.ACROSS_SEATS / 2, half)
    window = tm.rounded_rect(-tm.SHELF_W / 2 + tm.WINDOW_INSET, tm.SHELF_Y0 + tm.WINDOW_INSET,
                             tm.SHELF_W / 2 - tm.WINDOW_INSET, tm.SHELF_Y1 - tm.WINDOW_INSET, tm.WINDOW_R)
    return roof.intersection(tm.shelf_outline().difference(window)).area


def main():
    print(f"a seat's top touches the shelf over about {glue_area() / 100:.0f} cm2")
    printer = tm.stand_in_printer()
    arch = [("Kobra 4", to_trimesh(s), WHITE if i < 2 else SILVER) for i, s in enumerate(printer)]
    table = [("table", to_trimesh(block(-340, 340, -300, 380, tm.DESK_Z - 8, tm.DESK_Z)), TABLE)]
    seat_r = cs.make_seat().translate([cs.SEAM_X, 0, 0])
    seats = [seat_r, seat_r.mirror([1, 0, 0])]
    pieces = tm.quarters()
    shelf = [(n, to_trimesh(p), SHELF) for n, p in pieces.items()]
    ace = block(-tm.ACE_W / 2, tm.ACE_W / 2, tm.ACE_Y0, tm.ACE_Y0 + tm.ACE_D, tm.SHELF_TOP, tm.SHELF_TOP + tm.ACE_H)
    upper, lower, coupler = tm.make_leg_upper(), tm.make_leg_lower(), tm.make_coupler()
    legs = [("leg", to_trimesh(s), LEG) for s in (upper, lower, coupler, upper.mirror([1, 0, 0]), lower.mirror([1, 0, 0]), coupler.mirror([1, 0, 0]))]

    x_seat = cs.SEAM_X + cs.CAP_W_MAX / 2

    # 1: the pieces stacked apart, above the right-hand cap.
    lift_seat, lift_shelf, lift_ace = 70.0, 150.0, 290.0
    stack = arch + [("seat", to_trimesh(s.translate([0, 0, lift_seat])), SEAT) for s in seats]
    stack += [(n, to_trimesh(p.translate([0, 0, lift_shelf])), SHELF) for n, p in pieces.items()]
    stack += [("ACE", to_trimesh(ace.translate([0, 0, lift_ace])), ACE)]
    for x in (x_seat, -x_seat):
        stack += arrow((x, 0, lift_seat + 12), (x, 0, 20), 2.2)
        stack += arrow((x, 0, lift_shelf + 4 - 2), (x, 0, lift_seat + 20), 2.2)
    panel1 = panel(1, "Three layers, stacked",
                   "Seats go on the printer's arm. The shelf is glued on top of the seats. The ACE sits in the shelf's rim.",
                   stack, (0.86, (10, 90, 130), 20.0, -30.0),
                   [((0, tm.ACE_Y0, lift_ace + 120), "ACE 2 Pro", (-50, -14)),
                    ((tm.SHELF_W / 2, 40, lift_shelf + 8), "shelf", (20, -44)),
                    ((cs.ACROSS_SEATS / 2, 20, lift_seat), "seat", (28, -24)),
                    ((cs.ACROSS_SEATS / 2, 0, -8), "end cap on the arm", (-30, 42))])

    # 2: one corner, from the front and below, assembled.
    corner = arch + [("seat", to_trimesh(s), SEAT) for s in seats] + shelf
    panel2 = panel(2, "One corner, put together",
                   "Seen from the front and slightly below: the blue seat is hooked on the cap, and the orange shelf is glued flat on the seat's top.",
                   corner, (3.2, (150, 0, -8), -12.0, -28.0),
                   [((tm.SHELF_W / 2 - 30, tm.SHELF_Y0, tm.SHELF_TOP), "shelf", (-20, -66)),
                    ((cs.SEAM_X + 5, -cs.SEAT_HALF, -3), "seat", (-150, -10)),
                    ((x_seat, -cs.CAP_D / 2, -18), "cap", (-40, 60)),
                    ((cs.SEAM_X - 60, -cs.BEAM_D / 2, -18), "the arm", (-40, 44))])

    # 3: a slice through that corner.
    cut_x = cs.SEAM_X + cs.RECESS_X
    cut = block(-400, cut_x, -300, 400, -600, 400)
    cap_r = printer[0]
    section = [("upright", to_trimesh(printer[-1] ^ cut), SILVER), ("cap", to_trimesh(cap_r ^ cut), WHITE),
               ("seat", to_trimesh(seat_r ^ cut), SEAT)]
    section += [(n, to_trimesh(p ^ cut), SHELF) for n, p in pieces.items() if not (p ^ cut).is_empty()]
    section += [("ACE", to_trimesh(ace ^ cut), ACE)]
    panel3 = panel(3, "Cut through that corner",
                   "Looking in from the side, front on the left. From the bottom up: printer, seat, shelf, ACE. The seat's hook goes into the hole in the cap.",
                   section, (5.4, (cut_x, 12, 10), 2.0, -90.0),
                   [((cut_x, -cs.CAP_D / 2 + 1, -cs.RECESS_TOP - 2), "hook in\nthe hole", (-160, 40)),
                    ((cut_x, 10, tm.SHELF_Z0), "glued here", (-46, 50)),
                    ((cut_x, 50, tm.SHELF_TOP + 40), "ACE", (-20, -60)),
                    ((cut_x, 60, tm.SHELF_Z0 + 4), "shelf", (60, 10)),
                    ((cut_x, 0, -15), "end cap", (-30, 34))])

    # 4: all of it.
    whole = table + arch + [("seat", to_trimesh(s), SEAT) for s in seats] + shelf + legs + [("ACE", to_trimesh(ace), ACE_GHOST)]
    panel4 = panel(4, "All of it mounted",
                   "The ACE is see-through here. Its front rests on the seats on the arm, its back on the two legs standing on the table.",
                   whole, (0.8, (0, 100, -110), 22.0, -32.0),
                   [((x_seat, 0, tm.SHELF_Z0), "seat", (40, -70)),
                    ((-x_seat, 0, tm.SHELF_Z0), "seat", (-90, -50)),
                    ((tm.LEG_XC, tm.LEG_Y0, -250), "leg", (60, 30))])

    width, height = PANEL[0], PANEL[1] + HEADER
    sheet = Image.new("RGB", (width * 2, height * 2 + 44), "white")
    for i, p in enumerate((panel1, panel2, panel3, panel4)):
        sheet.paste(p, ((i % 2) * width, (i // 2) * height))
    ImageDraw.Draw(sheet).text((16, height * 2 + 10),
                               "Colours are only to tell the parts apart: seat, shelf and legs all print in gray. "
                               "The printer's base and the ACE are plain stand-ins.", font=font(19), fill=(70, 70, 70))
    sheet.save(OUTPUT)
    print(OUTPUT, sheet.size)


if __name__ == "__main__":
    main()
