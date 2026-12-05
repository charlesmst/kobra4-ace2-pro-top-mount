"""Nests two shelf quarters, front or back, on one 260 mm bed: their L shapes
interlock when one is turned around. Reads the STLs that make_top_mount.py wrote.
Usage: make_shelf_plate.py front|back"""

import math
import os
import sys

import make_riser as mr

import trimesh
from shapely.geometry import Polygon, box
from shapely.affinity import translate


OUT_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_3MF = "k4_shelf_{row}_plate.3mf"
BED = 260.0
MARGIN = 3.0
GAP = 3.0  # between the parts


def footprint(mesh):
    """Outline on the bed: every loop in a slice through the plate, even-odd."""
    section = mesh.section(plane_origin=[0, 0, 7.0], plane_normal=[0, 0, 1])
    out = Polygon()
    for loop in section.discrete:
        out = out.symmetric_difference(Polygon(loop[:, :2]).buffer(0))
    return out


def turned(mesh, degrees):
    m = mesh.copy()
    m.apply_transform(trimesh.transformations.rotation_matrix(math.radians(degrees), [0, 0, 1]))
    return m


def main(row):
    left = trimesh.load(os.path.join(OUT_DIR, f"k4_top_mount_shelf_{row}_left.stl"))
    right = trimesh.load(os.path.join(OUT_DIR, f"k4_top_mount_shelf_{row}_right.stl"))
    lo, hi = MARGIN, BED - MARGIN
    usable = box(lo, lo, hi, hi)
    best = None
    for rot_a in (0, 90, 180, 270):
        for rot_b in (0, 90, 180, 270):
            a, b = turned(left, rot_a), turned(right, rot_b)
            fa, fb = footprint(a), footprint(b)
            # Each part pushed into a corner, the corners diagonally opposite.
            for ax, bx, ay, by in ((lo, hi, lo, hi), (lo, hi, hi, lo)):
                pa = translate(fa, ax - (fa.bounds[0] if ax == lo else fa.bounds[2]), ay - (fa.bounds[1] if ay == lo else fa.bounds[3]))
                pb = translate(fb, bx - (fb.bounds[2] if bx == hi else fb.bounds[0]), by - (fb.bounds[3] if by == hi else fb.bounds[1]))
                gap = pa.distance(pb)
                if usable.buffer(0.01).contains(pa) and usable.buffer(0.01).contains(pb) and (best is None or gap > best[0]):
                    move_a = (pa.bounds[0] - fa.bounds[0], pa.bounds[1] - fa.bounds[1], 0.0)
                    move_b = (pb.bounds[0] - fb.bounds[0], pb.bounds[1] - fb.bounds[1], 0.0)
                    best = (gap, a, b, move_a, move_b)
    assert best is not None and best[0] >= GAP, "the two quarters do not nest on the bed"
    gap, a, b, move_a, move_b = best
    print(f"gap between the parts {gap:.1f} mm; left at {move_a[:2]}, right at {move_b[:2]}")
    colour = (150, 150, 150, 255)
    mr.write_3mf(os.path.join(OUT_DIR, OUTPUT_3MF.format(row=row)), [(f"shelf {row} left", [(f"shelf {row} left", a, colour)], move_a),
                                                                     (f"shelf {row} right", [(f"shelf {row} right", b, colour)], move_b)])


if __name__ == "__main__":
    main(sys.argv[1])
