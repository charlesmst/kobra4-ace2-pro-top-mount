"""Step-by-step picture of how to use the fit-test parts from make_fit_test.py.
Writes k4_fit_test_howto.png. The printer in it is a stand-in: only the printed
parts are to scale with the real thing."""

import math
import os
import textwrap

import make_top_mount as tm
import make_fit_test as ft
import make_riser as mr

import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont

from make_riser import to_trimesh


OUTPUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "k4_fit_test_howto.png")

PANEL = (800, 640)
HEADER = 96
BAR_DEPTH = 30.0

GREY = (150, 150, 150, 255)
ORANGE = (230, 120, 50, 255)
GREEN = (60, 170, 90, 255)
BLUE = (70, 130, 200, 255)
RED = (215, 40, 40, 255)
DARK = (60, 60, 65, 255)
GHOST = (230, 120, 50, 95)


def font(size, bold=False):
    name = "arialbd.ttf" if bold else "arial.ttf"
    return ImageFont.truetype(os.path.join(r"C:\Windows\Fonts", name), size)


def arrow(start, end, radius=1.5, both=False):
    """A red 3D arrow from start to end."""
    start, end = np.asarray(start, float), np.asarray(end, float)
    direction = (end - start) / np.linalg.norm(end - start)
    head = radius * 6

    def cone(tip, way):
        c = trimesh.creation.cone(radius=radius * 2.8, height=head)
        c.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], way))
        c.apply_translation(tip - way * head)
        return ("arrow head", c, RED)

    a = start + direction * head if both else start
    parts = [("arrow", trimesh.creation.cylinder(radius=radius, segment=[a, end - direction * head]), RED), cone(end, direction)]
    if both:
        parts.append(cone(start, -direction))
    return parts


def wedges(saddle_x=tm.SADDLE_X, pull=0.0):
    """Two wedges at a saddle on the right of the beam, thick ends toward the
    printer's centre, slid out toward the centre by pull."""
    out = []
    for w in mr.wedges_in_place(BAR_DEPTH):
        w = w.translate([tm.SADDLE_X + tm.SADDLE_W / 2 - mr.RAIL_X_OUT, 0, 0])  # at this saddle's outer end
        w = w.translate([-tm.SADDLE_X, 0, 0]).mirror([1, 0, 0]).translate([saddle_x - pull, 0, 0])  # enter from the centre side
        out.append(("wedge", to_trimesh(w), GREEN))
    return out


def project(point, panel, scale, center, elevation, azimuth):
    """Where the renderer draws a 3D point."""
    az, el = math.radians(azimuth), math.radians(elevation)
    spin = np.array([[math.cos(az), -math.sin(az), 0.0], [math.sin(az), math.cos(az), 0.0], [0.0, 0.0, 1.0]])
    tilt = np.array([[1.0, 0.0, 0.0], [0.0, math.sin(el), math.cos(el)], [0.0, -math.cos(el), math.sin(el)]])
    rotation = tilt @ spin
    p, c = rotation @ np.asarray(point, float), rotation @ np.asarray(center, float)
    return panel[0] / 2 + (p[0] - c[0]) * scale, panel[1] / 2 - (p[1] - c[1]) * scale


def draw_panel(step, title, caption, parts, view, labels):
    scale, center, elevation, azimuth = view
    image = mr.zbuffer_render(parts, PANEL, scale, center, elevation, azimuth)
    canvas = Image.new("RGB", (PANEL[0], PANEL[1] + HEADER), "white")
    canvas.paste(image, (0, HEADER))
    draw = ImageDraw.Draw(canvas)
    draw.ellipse([16, 14, 60, 58], fill=(40, 90, 170))
    draw.text((38, 36), str(step), font=font(26, True), fill="white", anchor="mm")
    draw.text((74, 14), title, font=font(26, True), fill=(30, 30, 30))
    draw.multiline_text((74, 46), "\n".join(textwrap.wrap(caption, 78)), font=font(17), fill=(70, 70, 70), spacing=3)
    draw.line([(0, 0), (0, PANEL[1] + HEADER)], fill=(225, 225, 225))
    draw.line([(0, 0), (PANEL[0], 0)], fill=(225, 225, 225))
    for point, text, offset in labels:
        x, y = project(point, PANEL, scale, center, elevation, azimuth)
        y += HEADER
        at = (x + offset[0], y + offset[1])
        x0, y0, x1, y1 = draw.multiline_textbbox(at, text, font=font(18, True), spacing=2)
        near = (min(max(x, x0), x1), min(max(y, y0), y1))
        if math.dist(near, (x, y)) > 24:  # far from what it names: draw a leader line
            draw.line([near, (x, y)], fill=(175, 25, 25), width=2)
        draw.multiline_text(at, text, font=font(18, True), fill=(175, 25, 25),
                            stroke_width=3, stroke_fill="white", spacing=2)
    return canvas


def main():
    printer = [("Kobra 4 stand-in", to_trimesh(p), GREY) for p in mr.stand_in_printer(BAR_DEPTH)]
    saddle = tm.make_saddle()
    saddle_on = saddle.translate([tm.SADDLE_X, 0, 0])
    corner, reach = ft.make_corner_gauge(), ft.make_reach_gauge()
    X = tm.SADDLE_X

    panels = []

    # 1: the saddle goes on the beam.
    parts = printer + [("saddle", to_trimesh(saddle_on.translate([0, 0, 45])), ORANGE)]
    parts += arrow((X, 0, 90), (X, 0, 62), 3.0)
    parts += arrow((0, -60, 3), (X, -60, 3), 2.0, both=True)
    parts.append(("centre mark", trimesh.creation.cylinder(radius=1.5, segment=[(0, -60, 3), (0, 0, 3)]), RED))
    parts += arrow((262, 0, -458), (262, 0, 0), 2.0, both=True)
    panels.append(draw_panel(1, "Drop the saddle over the top beam",
                             "Open side down, inside the upright. Check the height with a tape: the top of the beam "
                             "must be 446-470 mm above the table.",
                             parts, (0.98, (20, 0, -205), 22.0, -28.0),
                             [((X / 2, -60, 3), "114 mm from\nthe centre", (-70, 16)),
                              ((262, 0, -230), "446-470 mm", (-52, -30))]))

    # 2: wedges.
    parts = printer + [("saddle", to_trimesh(saddle_on), ORANGE)] + wedges(pull=62.0)
    for y in (-(tm.SLOT_W + BAR_DEPTH) / 4, (tm.SLOT_W + BAR_DEPTH) / 4):
        parts += arrow((X - 150, y, 6), (X - 112, y, 6), 1.2)
    panels.append(draw_panel(2, "Push in the two wedges by hand",
                             "One in front of the beam, one behind it, thin end first, from the centre side where your "
                             "fingers have room. Stop when firm: the saddle shouldn't rock. Don't hammer them.",
                             parts, (2.6, (75, 0, -5), 48.0, -22.0),
                             [((X - 118, (tm.SLOT_W + BAR_DEPTH) / 4, 6), "behind the beam", (-90, -44)),
                              ((X - 100, -(tm.SLOT_W + BAR_DEPTH) / 4, -12), "in front of the beam", (-110, 26))]))

    # 3: corner gauge.
    parts = printer + [("saddle", to_trimesh(saddle_on), ORANGE)] + wedges()
    parts.append(("corner gauge", to_trimesh(corner.translate([0, 0, 34])), BLUE))
    for dx in (-11, 11):
        parts += arrow((X + dx, 0, 72), (X + dx, 0, 44), 1.4)
    panels.append(draw_panel(3, "Press the corner gauge onto the pegs",
                             "This is the real shelf height and outline. PASS: it sits flat on the saddle and touches "
                             "nothing. FAIL: it rocks, or it hits the upright or its cover. Then take it off.",
                             parts, (2.9, (135, 0, 5), 34.0, -30.0),
                             [((tm.SHELF_W / 2, 0, 40), "must clear the\ntop of the upright", (10, -135)),
                              ((X, 0, 4), "two pegs", (-120, -50))]))

    # 4: reach gauge and where the leg goes.
    leg = [(n, to_trimesh(s), GHOST) for n, s in (("upper leg", tm.make_leg_upper()), ("lower leg", tm.make_leg_lower()))]
    parts = printer + [("saddle", to_trimesh(saddle_on), ORANGE)] + wedges() + [("reach gauge", to_trimesh(reach), BLUE)] + leg
    panels.append(draw_panel(4, "Swap to the reach gauge and look down",
                             "Hold the far end level with a finger. The frame marks where the leg will stand (the ghost "
                             "shape). PASS: nothing is in the way, straight down to the table.",
                             parts, (0.92, (70, 100, -222), 24.0, -138.0),
                             [((tm.LEG_XC, tm.LEG_YC, 10), "look down\nthrough this frame", (125, -50)),
                              ((tm.LEG_XC, tm.LEG_YC, -240), "the leg's path:\nkeep it clear", (125, -20))]))

    # 5: the other side.
    left = saddle.translate([-X, 0, 0])
    left_wedges = []
    for name, mesh, rgba in wedges():
        m = mesh.copy()
        m.apply_transform(trimesh.transformations.reflection_matrix([0, 0, 0], [1, 0, 0]))
        m.fix_normals()
        left_wedges.append((name, m, rgba))
    parts = printer + [("saddle", to_trimesh(left), ORANGE)] + left_wedges
    parts.append(("corner gauge", to_trimesh(corner.mirror([1, 0, 0]).translate([0, 0, 34])), BLUE))
    for dx in (-11, 11):
        parts += arrow((-X + dx, 0, 72), (-X + dx, 0, 44), 1.4)
    panels.append(draw_panel(5, "Repeat on the other side",
                             "Move the saddle and wedges to the same spot on the left. Flip each gauge upside down: the "
                             "holes go right through, so both gauges work on this side too.",
                             parts, (2.9, (-135, 0, 5), 34.0, 30.0),
                             [((-tm.SHELF_W / 2, 0, 40), "gauge flipped over", (-20, -125))]))

    # 6: on the bench.
    shift = [-tm.LEG_XC, -tm.LEG_YC, 0]
    socket = ft.make_leg_socket().translate(shift).translate([-58, 0, 0])
    coupler = tm.make_coupler().translate(shift).translate([-58, 0, -tm.SHOULDER_Z + tm.LOWER_SOCKET + 42])
    tab, dovetail_socket = ft.make_dovetail_pair()
    r = tm.CABLE_D / 2
    groove = (-58 - tm.LEG_X / 2, tm.LEG_Y / 2 - r - 3.2)
    cord_x = groove[0] - 26
    cord = trimesh.creation.cylinder(radius=r, segment=[(cord_x, groove[1], -6), (cord_x, groove[1], 40)])
    parts = [("leg socket", to_trimesh(socket), BLUE), ("coupler", to_trimesh(coupler), ORANGE), ("cord", cord, DARK)]
    parts.append(("dovetail tab", to_trimesh(tab.translate([58, -30, 0])), BLUE))
    parts.append(("dovetail socket", to_trimesh(dovetail_socket.translate([58, 22, 0])), BLUE))
    parts += arrow((-58 + 21, -24, 66), (-58 + 21, -24, 28), 1.4)
    parts += arrow((cord_x + 5, groove[1], 12), (groove[0] - 2, groove[1], 12), 1.2)
    parts += arrow((58, -18, 16), (58, 18, 16), 1.4)
    panels.append(draw_panel(6, "On the table: try the joints",
                             "Coupler: should slide right through with light hand pressure. Cord: your ACE power cord "
                             "should snap in and stay. Dovetails: should push together by hand, without wobble.",
                             parts, (3.0, (-14, 0, 32), 30.0, 28.0),
                             [((-58, 0, 95), "coupler", (24, -20)),
                              ((cord_x, groove[1], 40), "power cord", (-40, -36)),
                              ((58, 0, 0), "dovetail pair", (-40, 62))]))

    width, height = PANEL[0], PANEL[1] + HEADER
    sheet = Image.new("RGB", (width * 3, height * 2 + 44), "white")
    draw = ImageDraw.Draw(sheet)
    for i, panel in enumerate(panels):
        sheet.paste(panel, ((i % 3) * width, (i // 3) * height))
    draw.text((16, height * 2 + 10),
              "Grey = stand-in printer, not its real shape.  Orange and green = parts you keep for the mount.  "
              "Blue = test-only parts.  Red = direction to move.",
              font=font(19), fill=(70, 70, 70))
    sheet.save(OUTPUT)
    print(OUTPUT, sheet.size)


if __name__ == "__main__":
    main()
