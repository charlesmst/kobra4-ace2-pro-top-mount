"""A small test kit for the Kobra 4 top mount (make_top_mount.py): print it,
try it on the printer, and find out what doesn't fit before printing the whole
mount.

One saddle, two wedges and one coupler are the real parts, so if they fit they
go straight into the mount. The rest is only for testing:

  * Corner gauge: pegs onto the saddle with its underside at the real shelf
    height and reaches the shelf's real front edge and side, so it shows whether
    the shelf clears whatever is on top of the printer's upright.
  * Reach gauge: pegs onto the saddle and holds the leg's real footprint in the
    air where the leg will stand, so you can look through it and see what the
    leg would land on.
  * Dovetail pair and leg socket: the shelf joint and the leg joint at their
    real clearances, printed the way the real parts print. The leg socket also
    has the real cable groove.

Both gauges have through holes and flat faces: flip one over to test the other
side of the printer.
"""

import math
import os

import make_top_mount as tm
import make_riser as mr

import numpy as np
import trimesh
from shapely.geometry import LineString, MultiPoint, Polygon, box
from shapely.ops import unary_union

from make_riser import block, to_trimesh


OUT_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_PART = "k4_fit_test_{part}.stl"
OUTPUT_3MF = "k4_fit_test_plate.3mf"
OUTPUT_RENDER = "k4_fit_test_preview.png"

GAUGE_T = 6.0  # only the underside's height matters; thick enough for the pegs
GAUGE_X0 = tm.SADDLE_X - tm.SADDLE_W / 2
ARM_W = 14.0
PADDLE_RIM = 6.0
SOCKET_LEN = 20.0
COUPON_W = 30.0
COUPON_L = 20.0

BED = 260.0
BED_MARGIN = 4.0
PART_GAP = 5.0


def peg_holes():
    r = tm.PEG_D / 2 + tm.PEG_FIT
    return [Polygon(tm.circle_pts(x, y, r)) for x, y in tm.saddle_peg_points()[2:]]


def gauge(outline):
    return tm.extrude(outline.difference(unary_union(peg_holes())), tm.SHELF_Z0, tm.SHELF_Z0 + GAUGE_T)


def make_corner_gauge():
    outline = box(GAUGE_X0, tm.SHELF_Y0, tm.SHELF_W / 2, 30.0).intersection(tm.shelf_outline())
    return gauge(outline.difference(tm.rounded_rect(GAUGE_X0 + 46, -18, tm.SHELF_W / 2 - 12, 18, 6.0)))


def make_reach_gauge():
    head = box(GAUGE_X0, -15, GAUGE_X0 + tm.SADDLE_W, 15)
    arm = LineString([(tm.SADDLE_X, 0), (tm.LEG_XC, tm.LEG_Y0 + PADDLE_RIM / 2)]).buffer(ARM_W / 2, cap_style=2)
    paddle = box(tm.LEG_X0, tm.LEG_Y0, tm.LEG_X1, tm.LEG_Y1)
    opening = box(tm.LEG_X0 + PADDLE_RIM, tm.LEG_Y0 + PADDLE_RIM, tm.LEG_X1 - PADDLE_RIM, tm.LEG_Y1 - PADDLE_RIM)
    return gauge(unary_union([head, arm, paddle]).difference(opening))


def make_dovetail_pair():
    tab = tm.dovetail(0.0, 0.0, 1, False)
    half = COUPON_W / 2
    return (tm.extrude(box(-half, -COUPON_L, half, 0).union(tab), 0, tm.PLATE_T),
            tm.extrude(box(-half, 0, half, COUPON_L).difference(tab.buffer(tm.DOVETAIL_FIT, join_style=2)), 0, tm.PLATE_T))


def make_leg_socket():
    socket = block(tm.LEG_X0, tm.LEG_X1, tm.LEG_Y0, tm.LEG_Y1, 0, SOCKET_LEN)
    socket -= tm.extrude(tm.diamond(tm.SPIGOT_HALF + tm.SPIGOT_FIT, tm.LEG_XC, tm.LEG_YC - 4), -1, SOCKET_LEN + 1)
    return socket - tm.cable_groove(-1, SOCKET_LEN + 1)


def centred(mesh):
    m = mesh.copy()
    lo, hi = m.bounds
    m.apply_translation([-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]])
    return m


def fit_on_bed(mesh):
    """Turn a long flat part to the angle that takes the least room on the bed."""
    def largest(angle):
        a = math.radians(angle)
        xy = mesh.vertices[:, :2] @ np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
        return (xy.max(axis=0) - xy.min(axis=0)).max()
    best = min(range(0, 180), key=largest)
    m = mesh.copy()
    m.apply_transform(trimesh.transformations.rotation_matrix(math.radians(-best), [0, 0, 1]))
    return centred(m)


def arrange(parts):
    """Largest first: each part goes on the first free spot on the bed."""
    placed, usable = [], box(BED_MARGIN, BED_MARGIN, BED - BED_MARGIN, BED - BED_MARGIN)
    positions = {}
    grid = [(x, y) for y in np.arange(0, BED, 4.0) for x in np.arange(0, BED, 4.0)]
    for name, mesh, _ in sorted(parts, key=lambda p: -p[1].convex_hull.volume):
        hull = MultiPoint(mesh.vertices[:, :2]).convex_hull
        candidates = grid if placed else [(BED / 2, BED / 2)]
        for x, y in candidates:
            candidate = Polygon([(px + x, py + y) for px, py in hull.exterior.coords])
            if usable.contains(candidate) and not any(candidate.buffer(PART_GAP).intersects(p) for p in placed):
                positions[name] = (x, y)
                placed.append(candidate)
                break
        assert name in positions, f"{name} does not fit on the bed"
    return positions


def main():
    corner, reach = make_corner_gauge(), make_reach_gauge()
    tab, socket = make_dovetail_pair()
    leg_socket = make_leg_socket()
    saddle, coupler, wedge = tm.make_saddle(), tm.make_coupler(), mr.make_wedge()

    # Test-only parts get their own STLs; make_top_mount.py already writes the real ones.
    blue, orange, green = (70, 130, 200, 255), (230, 120, 50, 255), (60, 170, 90, 255)
    test_only = [
        ("corner_gauge", fit_on_bed(to_trimesh(corner)), blue),
        ("reach_gauge", fit_on_bed(to_trimesh(reach)), blue),
        ("dovetail_tab", centred(to_trimesh(tab)), blue),
        ("dovetail_socket", centred(to_trimesh(socket)), blue),
        ("leg_socket", mr.print_layout(to_trimesh(leg_socket), "right"), blue),
    ]
    real = [
        ("saddle", mr.print_layout(to_trimesh(saddle), "right"), orange),
        ("wedge 1", mr.print_layout(to_trimesh(wedge), None), green),
        ("wedge 2", mr.print_layout(to_trimesh(wedge), None), green),
        ("coupler", tm.coupler_layout(to_trimesh(coupler)), orange),
    ]
    volume = 0.0
    for name, mesh, _ in test_only + real:
        assert mesh.is_watertight, f"{name} is not watertight"
        volume += mesh.volume
        print(f"{name}: {mesh.extents[0]:.0f} x {mesh.extents[1]:.0f} x {mesh.extents[2]:.0f} mm, {mesh.volume / 1000:.1f} cm3")
    for name, mesh, _ in test_only:
        mesh.export(os.path.join(OUT_DIR, OUTPUT_PART.format(part=name)))
    print(f"total solid volume {volume / 1000:.0f} cm3")

    plate = test_only + real
    positions = arrange(plate)
    objects = [(name, [(name, mesh, rgba)], (*positions[name], 0.0)) for name, mesh, rgba in plate]
    mr.write_3mf(os.path.join(OUT_DIR, OUTPUT_3MF), objects)

    # Render: each gauge on the stand-in printer, then the plate.
    bar_depth = 30.0
    grey = (150, 150, 150, 255)
    printer = [("Kobra 4 stand-in", to_trimesh(p), grey) for p in mr.stand_in_printer(bar_depth)]
    mounted = [("saddle", to_trimesh(saddle.translate([tm.SADDLE_X, 0, 0])), orange)]
    for w in mr.wedges_in_place(bar_depth):
        mounted.append(("wedge", to_trimesh(w.translate([tm.SADDLE_X + tm.SADDLE_W / 2 - mr.RAIL_X_OUT, 0, 0])), green))
    on_bed = [(name, mesh.copy().apply_translation([*positions[name], 0.0]), rgba) for name, mesh, rgba in plate]
    bed = trimesh.creation.box(extents=[BED, BED, 0.5])
    bed.apply_translation([BED / 2, BED / 2, -0.3])
    on_bed.append(("bed", bed, (225, 225, 225, 255)))
    mr.write_render(os.path.join(OUT_DIR, OUTPUT_RENDER), [
        ("Corner gauge on the saddle: does the shelf clear the upright?", printer + mounted + [("corner", to_trimesh(corner), blue)],
         (800, 800), 2.6, (120, 0, -5), 28.0, 140.0),
        ("Reach gauge on the saddle: what is under the leg?", printer + mounted + [("reach", to_trimesh(reach), blue)],
         (800, 800), 1.0, (60, 90, -120), 30.0, 145.0),
        ("The test plate (260 mm bed)", on_bed, (800, 800), 2.9, (BED / 2, BED / 2, 0), 89.9, 0.0),
    ])


if __name__ == "__main__":
    main()
