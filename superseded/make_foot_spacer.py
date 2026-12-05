"""A spacer that lifts a leg's foot by LIFT, to try a taller leg before
reprinting one: a solid block with a shallow cup on top that the foot drops
into. The cup is symmetric, so one STL serves both legs (print two). Prints cup
up, no supports. Writes the STL and a plate with two."""

import os

import make_top_mount as tm
import make_riser as mr

from shapely.geometry import box

from make_riser import to_trimesh
from make_cap_seat import extrude


OUT_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_STL = "k4_foot_spacer_x2.stl"
OUTPUT_3MF = "k4_foot_spacer_plate.3mf"

LIFT = 15.0  # how much taller the leg gets
CUP_DEPTH = 4.0  # how far the cup's walls reach up the foot
CUP_FIT = 0.4  # per side around the foot
WALL = 3.0
LEAD_IN = 1.0  # chamfer on the cup's top edge
CORNER_R = 2.0

FOOT_W = tm.FOOT_X  # across the leg
FOOT_L = tm.LEG_Y + tm.FOOT_BACK  # front to back


def make_spacer():
    cw, cl = FOOT_W / 2 + CUP_FIT, FOOT_L / 2 + CUP_FIT
    cup = box(-cw, -cl, cw, cl)
    outer = cup.buffer(WALL, join_style=2).buffer(-CORNER_R, join_style=1).buffer(CORNER_R)
    top = LIFT + CUP_DEPTH
    spacer = extrude(outer, 0, top)
    spacer -= extrude(cup, LIFT, top + 1)
    import manifold3d as m3d
    spacer -= m3d.Manifold.batch_hull([extrude(cup, top - LEAD_IN, top - LEAD_IN + 0.01),
                                       extrude(cup.buffer(LEAD_IN, join_style=2), top + 0.5, top + 0.51)])
    return spacer


def main():
    mesh = to_trimesh(make_spacer())
    assert mesh.is_watertight, "the spacer is not watertight"
    mesh.export(os.path.join(OUT_DIR, OUTPUT_STL))
    print(f"spacer {mesh.extents[0]:.1f} x {mesh.extents[1]:.1f} x {mesh.extents[2]:.1f} mm, "
          f"{mesh.volume / 1000:.1f} cm3; foot sits {LIFT:.0f} mm up, in a cup {CUP_DEPTH:.0f} mm deep")
    colour = (150, 150, 150, 255)
    mr.write_3mf(os.path.join(OUT_DIR, OUTPUT_3MF), [("foot spacer 1", [("foot spacer", mesh, colour)], (95, 130, 0)),
                                                     ("foot spacer 2", [("foot spacer", mesh, colour)], (165, 130, 0))])


if __name__ == "__main__":
    main()
