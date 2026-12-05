"""A seat that drops over the Kobra 4's white end cap, where the top beam meets
the upright, shaped from caliper measurements of the real printer (plastic
vernier caliper, so about +-0.5 mm):

  beam, front to back       57 mm
  cap, front to back        58 mm
  cap, beam side to outside 41 mm near its ends, 43.5 mm at its widest
  recess in the cap's front 23 mm wide, starting 6 mm below the cap's top

A hook on the seat's front wall goes into that recess, under the cap's top lip,
so the seat can't lift or slide: hook it in first, then rock the back down over
the cap. The white bar inside the recess is left alone: the hook only reaches
HOOK_REACH past the cap's front face, near the top of the recess.

Everything else about the cap in the render (its height, the recess's height and
depth from photo proportions, the beam and upright under it) is a stand-in. Frame: x = 0 at the seam between beam and cap, +x
outward, y = 0 at the cap's middle, +y back, z = 0 on top of the cap.

The right seat is modelled; the left one is its mirror image. Printed with the
roof on the bed, so no supports. Writes both STLs, a plate for the slicer and a
render.
"""

import math
import os

import make_riser as mr  # also puts the shared .pydeps on the path

import manifold3d as m3d
import numpy as np
import trimesh
from shapely.geometry import Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

from make_riser import block, to_trimesh


OUT_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_PART = "k4_cap_seat_{side}.stl"
OUTPUT_3MF = "k4_cap_seat_plate.3mf"
OUTPUT_RENDER = "k4_cap_seat_preview.png"

BEAM_D = 57.0
CAP_D = 58.0
CAP_W_END = 41.0  # measured CAP_W_END_Y from the middle
CAP_W_END_Y = 20.0  # estimated from the photos
CAP_W_MAX = 43.5
CAP_CORNER = 5.0  # smaller than the real corners look, so the pocket can't bind on them
RECESS_W = 23.0
RECESS_X = CAP_W_MAX / 2 - 1.0  # moved 1 mm toward the beam after a test print on the real cap
RECESS_TOP = 6.0  # below the cap's top

FIT = 0.6  # per side, on top of the caliper's own error
WALL = 3.5
ROOF = 4.0
SKIRT = 12.0  # how far the walls reach down the cap
NOTCH_W = RECESS_W + 5.4  # slits either side of the hook's wall
FRONT_STUB = 5.0
HOOK_W = RECESS_W - 2.0
HOOK_WALL_EXTRA = 0.25  # the wall the tooth stands on is this much wider each side
HOOK_REACH = 2.0  # past the cap's front face; the white bar sits behind it
HOOK_GAP = 0.5  # under the lip; the hook's top prints as a short overhang and may droop
HOOK_H = 3.0
HOOK_LEAD = 1.0  # height of the hook's blunt tip; the rest ramps back to the wall
TONGUE = 25.0  # how far the roof reaches in over the beam
SEAM_GAP = 0.5  # walls stop this far short of the seam

# Stand-in only: nothing has been measured for these.
CAP_H_GUESS = 22.0  # from photo proportions
RECESS_H_GUESS = 8.0  # from photo proportions
RECESS_DEPTH_GUESS = 4.0
CAP_FILLET = 2.5  # the cap's top edge, modelled as a chamfer; it looks rounder than this in the photos
CAP_STEP_GUESS = 6.0  # cap's top above the beam's top

# Taped across both seats on the printer, outer edge to outer edge.
ACROSS_SEATS = 381.0

SEAT_OUT = CAP_W_MAX + FIT + WALL  # seat's outer edge, from the seam
SEAT_HALF = CAP_D / 2 + FIT + WALL  # seat's front and back edges, from its middle
SEAM_X = ACROSS_SEATS / 2 - SEAT_OUT  # the seam, from the middle of the beam

BED = 260.0
SEG = 90


def extrude(poly, z0, z1):
    """Extrude a polygon, holes included, between two heights."""
    poly = orient(poly, 1)  # holes come out clockwise, which the fill rule cuts
    contours = [list(poly.exterior.coords)[:-1]] + [list(r.coords)[:-1] for r in poly.interiors]
    return m3d.CrossSection(contours).extrude(z1 - z0).translate([0, 0, z0])


def cap_outline():
    """Straight on the beam side, a shallow arc on the outside."""
    sag = CAP_W_MAX - CAP_W_END
    radius = (CAP_W_END_Y ** 2 + sag ** 2) / (2 * sag)
    circle = Point(CAP_W_MAX - radius, 0).buffer(radius, quad_segs=SEG)
    shape = circle.intersection(box(-1, -CAP_D / 2, CAP_W_MAX + 1, CAP_D / 2))
    return shape.buffer(-CAP_CORNER, quad_segs=16).buffer(CAP_CORNER, quad_segs=16).union(box(-1, -CAP_D / 2, CAP_CORNER, CAP_D / 2))


def make_seat():
    """One solid cut down from the outer shape, so the walls and roof share no
    touching faces. The walls are on three sides; the beam side stays open."""
    pocket = cap_outline().buffer(FIT, quad_segs=16)
    outer = pocket.buffer(WALL, quad_segs=16)
    half = outer.bounds[3]
    seat = extrude(outer.intersection(box(0, -100, 100, 100)).union(box(-TONGUE, -half, 0.01, half)), -SKIRT, ROOF)

    x0, x1 = RECESS_X - HOOK_W / 2, RECESS_X + HOOK_W / 2
    wall_x0, wall_x1 = x0 - HOOK_WALL_EXTRA, x1 + HOOK_WALL_EXTRA
    notch_x0, notch_x1 = RECESS_X - NOTCH_W / 2, RECESS_X + NOTCH_W / 2
    below = -SKIRT - 1
    z_top = -RECESS_TOP - HOOK_GAP
    z_low = z_top - HOOK_H

    seat -= extrude(unary_union([pocket, box(-200, -200, SEAM_GAP, 200), box(notch_x0, -100, wall_x0, 0),
                                 box(wall_x1, -100, notch_x1, 0)]), below, 0)
    # The stub beside the hook stays short: a long one would hit the cap's front as the seat rocks on.
    seat -= extrude(box(-1, -100, notch_x0 + 0.5, 0), below, -FRONT_STUB)
    seat -= extrude(box(wall_x0 - 0.5, -100, wall_x1 + 0.5, 0), below, z_low)

    # The tooth, in (y, z), starting inside the hook's wall.
    y_wall = -CAP_D / 2 - FIT
    y_tip = -CAP_D / 2 + HOOK_REACH
    tooth = Polygon([(y_wall - 1, z_top), (y_tip, z_top), (y_tip, z_top - HOOK_LEAD), (y_wall, z_low + 0.05), (y_wall - 1, z_low + 0.05)])
    return seat + mr.yz_extrude(tooth, x0, x1)


def stand_in_arch():
    """The cap, beam and upright under the seat: only the cap's outline and the
    beam's depth are measured."""
    plan = cap_outline().intersection(box(0, -100, 100, 100))
    cap = extrude(plan, -CAP_H_GUESS, -CAP_FILLET)
    cap += m3d.Manifold.batch_hull([extrude(plan, -CAP_FILLET - 0.01, -CAP_FILLET),
                                    extrude(plan.buffer(-CAP_FILLET), -0.01, 0)])
    centre = RECESS_X
    cap -= block(centre - RECESS_W / 2, centre + RECESS_W / 2, -CAP_D / 2 - 1, -CAP_D / 2 + RECESS_DEPTH_GUESS, -RECESS_TOP - RECESS_H_GUESS, -RECESS_TOP)
    beam = block(-150, 0, -BEAM_D / 2, BEAM_D / 2, -CAP_STEP_GUESS - 26, -CAP_STEP_GUESS)
    upright = block(3, CAP_W_END - 3, -BEAM_D / 2 + 3, BEAM_D / 2 - 3, -170, -CAP_H_GUESS)
    return cap, beam, upright


def on_bed(mesh):
    """Roof on the bed, walls up."""
    m = mesh.copy()
    m.apply_transform(trimesh.transformations.rotation_matrix(math.pi, [1, 0, 0]))
    lo, hi = m.bounds
    m.apply_translation([-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]])
    return m


def main():
    seat = make_seat()
    right, left = to_trimesh(seat), to_trimesh(seat.mirror([1, 0, 0]))
    for side, mesh in (("right", right), ("left", left)):
        assert mesh.is_watertight, f"{side} seat is not watertight"
        laid = on_bed(mesh)
        laid.export(os.path.join(OUT_DIR, OUTPUT_PART.format(side=side)))
        print(f"{side}: {laid.extents[0]:.1f} x {laid.extents[1]:.1f} x {laid.extents[2]:.1f} mm, {mesh.volume / 1000:.1f} cm3")

    cap, beam, upright = stand_in_arch()
    clash = (seat ^ cap).volume()
    print(f"seat vs cap overlap {clash:.3f} mm3")
    assert clash < 1e-6, "the seat runs into the cap"
    # Rock it on: hook's tip under the lip, back of the seat lifted until its wall clears the cap.
    pivot = np.array([0.0, -CAP_D / 2 + HOOK_REACH, -RECESS_TOP - HOOK_GAP])
    for angle in (16, 14, 12, 10, 8, 6, 4, 2, 1, 0.5):
        tilted = seat.translate((-pivot).tolist()).rotate([angle, 0, 0]).translate(pivot.tolist())
        print(f"  rocked {angle:>4} deg: overlap with the cap {(tilted ^ cap).volume():.2f} mm3")

    blue = (70, 130, 200, 255)
    mr.write_3mf(os.path.join(OUT_DIR, OUTPUT_3MF), [
        ("cap seat right", [("cap seat right", on_bed(right), blue)], (BED / 2, BED / 2 + 40, 0)),
        ("cap seat left", [("cap seat left", on_bed(left), blue)], (BED / 2, BED / 2 - 40, 0)),
    ])

    white, grey = (235, 235, 232, 255), (165, 165, 165, 255)
    arch = [("cap", to_trimesh(cap), white), ("beam", to_trimesh(beam), grey), ("upright", to_trimesh(upright), grey)]
    seat_mesh = ("seat", right, blue)
    cut = block(-200, RECESS_X, -100, 100, -300, 100)
    section = [("cap", to_trimesh(cap ^ cut), white), ("seat", to_trimesh(seat ^ cut), blue)]
    lifted = right.copy().apply_translation([0, 0, 45])
    mr.write_render(os.path.join(OUT_DIR, OUTPUT_RENDER), [
        ("Seat on the cap, from the front (only the cap outline and beam depth are measured)", arch + [seat_mesh], (760, 640), 4.6, (5, 0, -10), 30.0, -25.0),
        ("Lifted off: the hook on the front wall goes into the recess", arch + [("seat", lifted, blue)], (760, 640), 4.0, (5, 0, 5), 30.0, -25.0),
        ("From below: the pocket and the hook", [("seat", right, blue)], (640, 640), 6.0, (5, 0, 0), -55.0, -25.0),
        ("Cut through the middle, front on the left: hook under the lip", section, (760, 640), 9.0, (20, 0, -8), 5.0, -90.0),
    ])


if __name__ == "__main__":
    main()
