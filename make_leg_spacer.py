"""A spacer for the leg joint: slides onto the square coupler between the upper
and lower leg pieces and makes the leg LIFT longer, to try a longer leg before
reprinting one. Same outline as the leg, with the cable groove carried through.

Made for the right leg; turned over, it is the left leg's, so print two from one
STL. Prints flat, no supports. Writes the STL and a plate with two."""

import os

import make_top_mount as tm
import make_riser as mr

from make_riser import block, to_trimesh
from make_cap_seat import extrude


OUT_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_STL = "k4_leg_spacer_x2.stl"
OUTPUT_3MF = "k4_leg_spacer_plate.3mf"

LIFT = 15.0


def make_spacer():
    spacer = block(tm.LEG_X0, tm.LEG_X1, tm.LEG_Y0, tm.LEG_Y1, 0, LIFT)
    spacer -= extrude(tm.diamond(tm.SPIGOT_HALF + tm.SPIGOT_FIT, tm.LEG_XC, tm.LEG_YC - 4), -1, LIFT + 1)
    return spacer - tm.cable_groove(-1, LIFT + 1)


def main():
    spacer = make_spacer()
    mesh = to_trimesh(spacer)
    assert mesh.is_watertight, "the spacer is not watertight"
    coupler = tm.make_coupler()
    # The coupler must pass through without touching, anywhere along it.
    clash = (coupler ^ spacer.translate([0, 0, tm.SHOULDER_Z])).volume()
    print(f"spacer vs coupler overlap {clash:.3f} mm3")
    assert clash < 1e-6
    # The other leg: turned over, it should match the mirrored spacer exactly.
    turned = spacer.mirror([1, 0, 0])
    flipped = spacer.rotate([0, 180, 0]).translate([0, 0, LIFT])
    print(f"turned-over vs mirrored mismatch {(turned - flipped).volume() + (flipped - turned).volume():.3f} mm3")
    laid = mesh.copy()
    lo, hi = laid.bounds
    laid.apply_translation([-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]])
    laid.export(os.path.join(OUT_DIR, OUTPUT_STL))
    grip = tm.SPIGOT_L - LIFT
    print(f"spacer {laid.extents[0]:.1f} x {laid.extents[1]:.1f} x {laid.extents[2]:.1f} mm, {mesh.volume / 1000:.1f} cm3; "
          f"coupler left in the upper piece: {grip:.0f} mm")
    colour = (150, 150, 150, 255)
    mr.write_3mf(os.path.join(OUT_DIR, OUTPUT_3MF), [("leg spacer 1", [("leg spacer", laid, colour)], (110, 130, 0)),
                                                     ("leg spacer 2", [("leg spacer", laid, colour)], (150, 130, 0))])


if __name__ == "__main__":
    main()
