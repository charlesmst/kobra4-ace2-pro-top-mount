"""A small plate to check the mount's joints before printing the big parts: the
shelf's dovetails and the leg's socket and cable groove at their real clearances,
printed the way the real parts print, plus one real coupler to try in the socket.
"""

import os

import make_top_mount as tm
import make_riser as mr

from shapely.geometry import box

from make_riser import block, to_trimesh
from make_cap_seat import extrude


OUT_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_3MF = "k4_joint_test_plate.3mf"
SOCKET_LEN = 20.0
COUPON_W = 30.0
COUPON_L = 20.0


def make_dovetail_pair():
    tab = tm.dovetail(0.0, 0.0, 1, False)
    half = COUPON_W / 2
    return (extrude(box(-half, -COUPON_L, half, 0).union(tab), 0, tm.PLATE_T),
            extrude(box(-half, 0, half, COUPON_L).difference(tab.buffer(tm.DOVETAIL_FIT, join_style=2)), 0, tm.PLATE_T))


def make_leg_socket():
    socket = block(tm.LEG_X0, tm.LEG_X1, tm.LEG_Y0, tm.LEG_Y1, 0, SOCKET_LEN)
    socket -= extrude(tm.diamond(tm.SPIGOT_HALF + tm.SPIGOT_FIT, tm.LEG_XC, tm.LEG_YC - 4), -1, SOCKET_LEN + 1)
    return socket - tm.cable_groove(-1, SOCKET_LEN + 1)


def main():
    tab, socket = make_dovetail_pair()
    blue, orange = (70, 130, 200, 255), (230, 120, 50, 255)
    parts = [
        ("dovetail tab", tm.lay_flat(to_trimesh(tab), False), blue, (60, 130)),
        ("dovetail socket", tm.lay_flat(to_trimesh(socket), False), blue, (110, 130)),
        ("leg socket", mr.print_layout(to_trimesh(make_leg_socket()), "right"), blue, (160, 130)),
        ("coupler", tm.coupler_layout(to_trimesh(tm.make_coupler())), orange, (110, 85)),
    ]
    volume = 0.0
    for name, mesh, _, _ in parts:
        assert mesh.is_watertight, f"{name} is not watertight"
        volume += mesh.volume
        print(f"{name}: {mesh.extents[0]:.0f} x {mesh.extents[1]:.0f} x {mesh.extents[2]:.0f} mm")
    print(f"total solid volume {volume / 1000:.0f} cm3")
    mr.write_3mf(os.path.join(OUT_DIR, OUTPUT_3MF),
                 [(name, [(name, mesh, rgba)], (x, y, 0.0)) for name, mesh, rgba, (x, y) in parts])


if __name__ == "__main__":
    main()
