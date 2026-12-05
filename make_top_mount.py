"""Kobra 4 / ACE 2 Pro top mount: a remix of "Kobra 3 ACE PRO - Top Mount" by
Chad_Taylor (https://www.printables.com/model/1170302), CC BY 4.0.

Same idea as the original: a flat shelf with a rim and a big window sits on
the printer's top beam at the front, and two legs carry its back end down to
the table, so the ACE's weight is shared between the printer and the table.
No screws.

What changed for the Kobra 4 and the ACE 2 Pro:

  * The shelf is sized for the ACE 2 Pro (368 x 291.5 mm) instead of the ACE
    Pro, and splits into four quarters that fit the Kobra 4's 260 mm bed and
    lock together with dovetails (glue them).
  * The original's front corners drop over the Kobra 3's corner covers. Here two
    seats from make_cap_seat.py hook over the Kobra 4's white end caps, shaped
    from measurements of the real printer, and the shelf is glued on top of them
    with the seats on the caps, so it can't come out misaligned.
  * The legs stand straight down behind the printer rather than leaning in,
    to clear the Kobra 4's base. A separate square coupler joins their two
    pieces: glue it fully into the lower piece, then glue the upper piece
    onto it, let the foot settle on the table, let it cure. That sets the leg
    length to the printer, whatever the table-to-cap height is within
    a range of LEG_RANGE. (The coupler is its own part because a spigot
    grown from the leg would print in mid-air.)
  * Each leg keeps a snap-in groove for a cable, moved from the back to the
    inner face so it prints without supports.

Every part prints without supports. Writes the printable STLs, an assembly
(.3mf for a slicer, .glb) with a stand-in printer and ACE, and a render.
"""

import math
import os

import make_riser as mr  # also puts the shared .pydeps on the path
import make_cap_seat as cs

import manifold3d as m3d
import numpy as np
import trimesh
from shapely.geometry import Polygon, box

from make_riser import block, to_trimesh
from make_cap_seat import extrude


OUT_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_PART = "k4_top_mount_{part}.stl"
OUTPUT_3MF = "k4_top_mount_assembly.3mf"
OUTPUT_GLB = "k4_top_mount_assembly.glb"
OUTPUT_RENDER = "k4_top_mount_preview.png"
OUTPUT_LEGS_PLATE = "k4_top_mount_legs_plate.3mf"
OUTPUT_LOWER_PLATE = "k4_top_mount_lower_legs_plate.3mf"

# Frame: beam centre at y = 0, top of the white end caps at z = 0, +y back.
ACE_W, ACE_D, ACE_H, ACE_FIT = mr.ACE_W, mr.ACE_D, mr.ACE_H, mr.ACE_FIT
LEG_RANGE = mr.LEG_RANGE
# Table to the top of the caps. Taped as 461 (465 to the top of a seat, less its
# roof). The first legs were built for that with their pieces LEG_RANGE apart,
# and fitted with a 15 mm spacer in the joint instead: the table is
# 15 - LEG_RANGE = 3 mm further down, at 464.
FIRST_CAP_TOP_Z = 461.0  # what the upper legs were printed for
CAP_TOP_Z = 464.0
DESK_Z = -CAP_TOP_Z

# Shelf.
RIM_T = 6.0
RIM_H = 6.0
RIM_CHAMFER = 3.0
PLATE_T = 8.0
CORNER_R = 10.0
WINDOW_INSET = 60.0  # band the ACE stands on
WINDOW_R = 25.0
DOVETAIL = (12.0, 18.0, 10.0)  # root width, tip width, depth
DOVETAIL_FIT = 0.15  # per side

# Legs.
LEG_X = 28.0
LEG_Y = 44.0
LEG_WINDOW_W = 12.0
SPIGOT_HALF = 10.0  # half diagonal of the diamond coupler; sockets point up when printing
SPIGOT_FIT = 0.3
SPIGOT_OVERLAP = 35.0
COUPLER_CHAMFER = 1.0  # clears the sockets' corners and the elephant's foot
LOWER_SOCKET = 30.0  # how far the coupler sits in the lower leg
FOOT_X = 40.0
FOOT_BACK = 20.0  # how far the foot reaches behind the leg
FOOT_H = 10.0
CABLE_D = 7.6  # ACE power cord; the groove snaps it in
CABLE_OPENING = CABLE_D - 1.2

PEG_D, PEG_L, PEG_FIT = 6.0, 5.0, 0.2
PEG_HOLE_DEPTH = 5.5

PRINT_BED = mr.PRINT_BED
SEG = 40

SHELF_W = ACE_W + 2 * ACE_FIT + 2 * RIM_T
SHELF_D = ACE_D + 2 * ACE_FIT + 2 * RIM_T
SHELF_Y0 = -cs.SEAT_HALF  # front edge flush with the seats' front
SHELF_Y1 = SHELF_Y0 + SHELF_D
SHELF_Z0 = cs.ROOF  # sits straight on the seats
SHELF_TOP = SHELF_Z0 + PLATE_T
SPLIT_Y = (SHELF_Y0 + SHELF_Y1) / 2
ACE_Y0 = SHELF_Y0 + RIM_T + ACE_FIT

LEG_X1 = SHELF_W / 2  # outer face flush with the shelf's side
LEG_X0 = LEG_X1 - LEG_X
LEG_Y1 = SHELF_Y1  # back face flush with the shelf's back
LEG_Y0 = LEG_Y1 - LEG_Y
LEG_XC = (LEG_X0 + LEG_X1) / 2
LEG_YC = (LEG_Y0 + LEG_Y1) / 2
LEG_TOP = SHELF_Z0
SPIGOT_L = SPIGOT_OVERLAP + LEG_RANGE
SOCKET_DEPTH = SPIGOT_L + 1.0
# Bottom of the upper leg, picked so both leg pieces come out the same length.
SPLIT_Z = (LEG_TOP + PEG_L - FIRST_CAP_TOP_Z + LEG_RANGE) / 2
# The lower leg now reaches right up to the upper one (15 mm longer than first
# printed), so the two pieces meet with the coupler all the way in.
SHOULDER_Z = SPLIT_Z


def rounded_rect(x0, y0, x1, y1, r):
    return box(x0 + r, y0 + r, x1 - r, y1 - r).buffer(r, quad_segs=8)


# ---------------------------------------------------------------- shelf


def shelf_outline():
    return rounded_rect(-SHELF_W / 2, SHELF_Y0, SHELF_W / 2, SHELF_Y1, CORNER_R)


def make_shelf():
    outline = shelf_outline()
    window = rounded_rect(-SHELF_W / 2 + WINDOW_INSET, SHELF_Y0 + WINDOW_INSET,
                          SHELF_W / 2 - WINDOW_INSET, SHELF_Y1 - WINDOW_INSET, WINDOW_R)
    shelf = extrude(outline.difference(window), SHELF_Z0, SHELF_TOP)
    # Rim with a lead-in on its inside edge.
    pocket = rounded_rect(-ACE_W / 2 - ACE_FIT, ACE_Y0 - ACE_FIT, ACE_W / 2 + ACE_FIT, ACE_Y0 + ACE_D + ACE_FIT, 4.0)
    rim = extrude(outline.difference(pocket), SHELF_TOP - 0.01, SHELF_TOP + RIM_H)
    lead_in = m3d.Manifold.batch_hull([
        extrude(pocket, SHELF_TOP + RIM_H - RIM_CHAMFER - 0.01, SHELF_TOP + RIM_H - RIM_CHAMFER),
        extrude(pocket.buffer(RIM_CHAMFER * 0.8, join_style=2), SHELF_TOP + RIM_H + 0.5, SHELF_TOP + RIM_H + 0.51)])
    shelf += rim - lead_in
    # Peg holes for the legs.
    for x, y in leg_peg_points():
        shelf -= extrude(Polygon(circle_pts(x, y, PEG_D / 2 + PEG_FIT)), SHELF_Z0 - 1, SHELF_Z0 + PEG_HOLE_DEPTH)
    return shelf


def circle_pts(x, y, r, n=SEG):
    return [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def leg_peg_points():
    return [(sx * LEG_XC, LEG_YC + dy) for sx in (-1, 1) for dy in (-12, 12)]


def dovetail(u, v0, sign, along_y, grow=0.0):
    """A dovetail tab centred at u on a seam at v0, pointing toward sign."""
    root, tip, depth = DOVETAIL
    pts = [(-root / 2 - grow, -grow), (root / 2 + grow, -grow), (tip / 2 + grow, depth + grow), (-tip / 2 - grow, depth + grow)]
    pts = [(u + a, v0 + sign * (b - 0.01)) for a, b in pts]
    if along_y:  # seam runs along y at x = v0: (u, v) -> (v, u)
        pts = [(b, a) for a, b in pts]
    return Polygon(pts)


def quarters():
    """The shelf cut at x = 0 and y = SPLIT_Y. Left pieces send tabs across
    x = 0; front pieces send tabs across y = SPLIT_Y."""
    shelf = make_shelf()
    big = 1000.0
    tabs_x = [dovetail(u, 0.0, 1, True) for u in ((SHELF_Y0 + SHELF_Y0 + WINDOW_INSET) / 2,
                                                   (SHELF_Y1 + SHELF_Y1 - WINDOW_INSET) / 2)]
    tabs_y = [dovetail(u, SPLIT_Y, 1, False) for u in (-(SHELF_W / 2 - WINDOW_INSET / 2), SHELF_W / 2 - WINDOW_INSET / 2)]
    pieces = {}
    for xs, xname in ((-1, "left"), (1, "right")):
        for ys, yname in ((-1, "front"), (1, "back")):
            region = box(min(0, xs * big), SPLIT_Y if ys > 0 else -big, max(0, xs * big), SPLIT_Y if ys < 0 else big)
            for t in tabs_x:
                if (ys < 0) == (t.centroid.y < SPLIT_Y):
                    region = region.union(t) if xs < 0 else region.difference(t.buffer(DOVETAIL_FIT, join_style=2))
            for t in tabs_y:
                if (xs < 0) == (t.centroid.x < 0):
                    region = region.union(t) if ys < 0 else region.difference(t.buffer(DOVETAIL_FIT, join_style=2))
            cutter = extrude(region, SHELF_Z0 - 1, SHELF_TOP + RIM_H + 1)
            pieces[f"shelf_{yname}_{xname}"] = shelf ^ cutter
    return pieces


# ---------------------------------------------------------------- legs


def diamond(half, cx, cy):
    """Square on its corner, corners on +-x and +-y: self-supporting when the
    leg prints on its side."""
    return Polygon([(cx + half, cy), (cx, cy + half), (cx - half, cy), (cx, cy - half)])


def leg_body(z0, z1):
    return block(LEG_X0, LEG_X1, LEG_Y0, LEG_Y1, z0, z1)


def leg_window(z0, z1):
    r = LEG_WINDOW_W / 2
    yc = LEG_YC - 4
    slot = box(yc - r, z0 + r, yc + r, z1 - r).buffer(r, quad_segs=8)
    return mr.yz_extrude(slot, LEG_X0 - 1, LEG_X1 + 1)


def cable_groove(z0, z1):
    """Snap-in groove down the leg's inner face, near the back. It opens upward
    when the leg prints on its outer face, so both lips grow in from the sides
    and need no support; on the back face one lip would start in mid-air."""
    r = CABLE_D / 2
    depth = math.sqrt(r * r - (CABLE_OPENING / 2) ** 2)  # circle centre below the inner face
    sec = m3d.CrossSection.circle(r, SEG) +         m3d.CrossSection.square([depth + 1, CABLE_OPENING], True).translate([-(depth + 1) / 2, 0])
    return sec.extrude(z1 - z0).translate([LEG_X0 + depth, LEG_Y1 - r - 3.2, z0])


def make_leg_upper():
    leg = leg_body(SPLIT_Z, LEG_TOP)
    for x, y in leg_peg_points()[2:]:
        leg += extrude(Polygon(circle_pts(x, y, PEG_D / 2)), LEG_TOP - 0.5, LEG_TOP + PEG_L)
    leg -= extrude(diamond(SPIGOT_HALF + SPIGOT_FIT, LEG_XC, LEG_YC - 4), SPLIT_Z - 1, SPLIT_Z + SOCKET_DEPTH)
    leg -= leg_window(SPLIT_Z + SOCKET_DEPTH + 10, LEG_TOP - 18)
    leg -= cable_groove(SPLIT_Z - 1, LEG_TOP + 1)
    return leg


def make_leg_lower():
    shoulder = SHOULDER_Z
    leg = leg_body(DESK_Z, shoulder)
    leg += block(LEG_X1 - FOOT_X, LEG_X1, LEG_Y0, LEG_Y1 + FOOT_BACK, DESK_Z, DESK_Z + FOOT_H)
    leg += m3d.Manifold.batch_hull([block(LEG_X1 - FOOT_X, LEG_X1, LEG_Y0, LEG_Y1 + FOOT_BACK, DESK_Z + FOOT_H - 1, DESK_Z + FOOT_H),
                                    block(LEG_X0, LEG_X1, LEG_Y0, LEG_Y1, DESK_Z + FOOT_H + 22, DESK_Z + FOOT_H + 23)])
    leg -= extrude(diamond(SPIGOT_HALF + SPIGOT_FIT, LEG_XC, LEG_YC - 4), shoulder - LOWER_SOCKET - 1, shoulder + 1)
    leg -= leg_window(DESK_Z + FOOT_H + 34, shoulder - LOWER_SOCKET - 10)
    leg -= cable_groove(DESK_Z + FOOT_H + 24, shoulder + 1)
    return leg


def make_coupler():
    """The square bar joining a leg's two pieces, in place on the right leg."""
    h = SPIGOT_HALF - COUPLER_CHAMFER
    xc, yc = LEG_XC, LEG_YC - 4
    section = diamond(SPIGOT_HALF, xc, yc).intersection(box(xc - h, yc - h, xc + h, yc + h))
    return extrude(section, SHOULDER_Z - LOWER_SOCKET, SHOULDER_Z + SPIGOT_L)


def coupler_layout(mesh):
    """Flat on one of its square faces: strong along the bar, no supports."""
    m = mesh.copy()
    m.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [0, 1, 0]))
    m.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 4, [1, 0, 0]))
    lo, hi = m.bounds
    m.apply_translation([-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]])
    return m


# ---------------------------------------------------------------- output


def stand_in_printer():
    """The arch from the measurements, on a rough base from the published size:
    how far the real base reaches behind the beam isn't measured."""
    cap = cs.stand_in_arch()[0].translate([cs.SEAM_X, 0, 0])
    step = cs.CAP_STEP_GUESS
    parts = [cap, cap.mirror([1, 0, 0]),
             block(-455.4 / 2, 455.4 / 2, -445.3 / 2, 445.3 / 2, DESK_Z, DESK_Z + 90.0),
             block(-cs.SEAM_X, cs.SEAM_X, -cs.BEAM_D / 2, cs.BEAM_D / 2, -step - 26.0, -step)]
    for sx in (-1, 1):
        x0, x1 = sorted((sx * (cs.SEAM_X + 3.0), sx * (cs.SEAM_X + cs.CAP_W_END - 3.0)))
        parts.append(block(x0, x1, -cs.BEAM_D / 2 + 1, cs.BEAM_D / 2 - 1, DESK_Z + 90.0, -cs.CAP_H_GUESS))
    return parts


def lay_flat(mesh, flip):
    m = mesh.copy()
    if flip:
        m.apply_transform(trimesh.transformations.rotation_matrix(math.pi, [1, 0, 0]))
    if max(m.extents[:2]) > PRINT_BED - 6:
        m.apply_transform(trimesh.transformations.rotation_matrix(math.radians(45), [0, 0, 1]))
    lo, hi = m.bounds
    m.apply_translation([-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]])
    return m


def main():
    pieces = quarters()
    coupler = make_coupler()
    legs = {"right": {"leg_upper": make_leg_upper(), "leg_lower": make_leg_lower()}}
    legs["left"] = {k: v.mirror([1, 0, 0]) for k, v in legs["right"].items()}
    seat = cs.make_seat()
    seats = [seat.translate([cs.SEAM_X, 0, 0]), seat.translate([cs.SEAM_X, 0, 0]).mirror([1, 0, 0])]

    printable = [(name, to_trimesh(p), lambda m: lay_flat(m, False)) for name, p in pieces.items()]
    for side, parts in legs.items():
        for name, solid in parts.items():
            printable.append((f"{name}_{side}", to_trimesh(solid), lambda m, s=side: mr.print_layout(m, s)))
    printable.append(("coupler_x2", to_trimesh(coupler), coupler_layout))
    total = 2 * seat.volume()
    laid_parts = {}
    for name, mesh, layout in printable:
        assert mesh.is_watertight, f"{name} is not watertight"
        laid = layout(mesh)
        ext = laid.extents
        assert ext[0] <= PRINT_BED - 4 and ext[1] <= PRINT_BED - 4, f"{name} does not fit the bed: {ext}"
        laid.export(os.path.join(OUT_DIR, OUTPUT_PART.format(part=name)))
        laid_parts[name] = laid
        total += mesh.volume * (2 if name.endswith("_x2") else 1)
        print(f"{name}: {ext[0]:.0f} x {ext[1]:.0f} x {ext[2]:.0f} mm on the bed, {mesh.volume / 1000:.0f} cm3")
    print(f"total solid volume, with the two seats, {total / 1000:.0f} cm3")

    # All four legs and both couplers on one plate.
    orange = (230, 120, 50, 255)
    spots = [("leg_lower_right", 130, 36), ("leg_lower_left", 130, 105), ("leg_upper_right", 130, 164),
             ("leg_upper_left", 130, 213), ("coupler_x2", 75, 247), ("coupler_x2", 170, 247)]
    mr.write_3mf(os.path.join(OUT_DIR, OUTPUT_LOWER_PLATE),
                 [(f"{name} {i}", [(name, laid_parts[name], orange)], (x, y, 0.0)) for i, (name, x, y) in
                  enumerate([("leg_lower_right", 130, 45), ("leg_lower_left", 130, 125), ("coupler_x2", 75, 195), ("coupler_x2", 170, 195)])])
    mr.write_3mf(os.path.join(OUT_DIR, OUTPUT_LEGS_PLATE),
                 [(f"{name} {i}", [(name, laid_parts[name], orange)], (x, y, 0.0)) for i, (name, x, y) in enumerate(spots)])

    printer = stand_in_printer()
    for name, solid in [*pieces.items(), *((f"{k} {side}", v) for side, parts in legs.items() for k, v in parts.items())]:
        for i, s in enumerate(seats):
            clash = (solid ^ s).volume()
            assert clash < 1e-3, f"{name} runs into seat {i}: {clash:.3f} mm3"
        hits = sum((solid ^ p).volume() for p in printer)
        if hits > 1e-3:
            print(f"WARNING: {name} runs into the stand-in printer by {hits:.1f} mm3")

    dark, grey, ace_colour = (190, 95, 35, 255), (150, 150, 150, 255), (90, 90, 100, 70)
    blue = (70, 130, 200, 255)
    solids = [("Kobra 4 stand-in", p, grey) for p in printer]
    solids += [(name.replace("_", " "), p, orange) for name, p in pieces.items()]
    solids += [("seat", s, blue) for s in seats]
    for side, parts in legs.items():
        for name, solid in parts.items():
            solids.append((f"{name.replace('_', ' ')} {side}", solid, orange))
    solids.append(("coupler right", coupler, dark))
    solids.append(("coupler left", coupler.mirror([1, 0, 0]), dark))
    ace = ("ACE 2 Pro stand-in", block(-ACE_W / 2, ACE_W / 2, ACE_Y0, ACE_Y0 + ACE_D, SHELF_TOP, SHELF_TOP + ACE_H), ace_colour)
    whole = [(name, to_trimesh(s), rgba) for name, s, rgba in solids + [ace]]

    mr.write_3mf(os.path.join(OUT_DIR, OUTPUT_3MF), [("Kobra 4 top mount (stand-in printer and ACE)", whole, (0, 0, 0))])
    mr.write_glb(os.path.join(OUT_DIR, OUTPUT_GLB), whole)

    exploded = []
    lift = {"shelf": 80.0, "seat": 25.0, "leg upper": -40.0, "coupler": -90.0, "leg lower": -140.0}
    for n, s, c in solids:
        if "stand-in" in n:
            continue
        dz = next((v for k, v in lift.items() if n.startswith(k)), 0.0)
        exploded.append((n, to_trimesh(s.translate([0, 0, dz])), c))
    mr.write_render(os.path.join(OUT_DIR, OUTPUT_RENDER), [
        ("On the printer, from the back left (printer base and ACE are stand-ins)", whole, (900, 900), 0.95, (0, 60, -100), 22.0, 135.0),
        ("Shelf on the seats, from the front right", [(n, m, c) for n, m, c in whole if n != "ACE 2 Pro stand-in" and not n.startswith(("leg", "coupler"))],
         (900, 900), 1.6, (0, 90, -20), 40.0, -25.0),
        ("Pulled apart: shelf, seats, legs + couplers", exploded, (900, 900), 0.8, (0, 40, -170), 18.0, 215.0),
    ])

    print(f"shelf {SHELF_W:.1f} x {SHELF_D:.1f}; seats' outer edges at x +-{cs.ACROSS_SEATS / 2:.1f}; shelf back at y {SHELF_Y1:.1f}; "
          f"legs at y {LEG_Y0:.1f}-{LEG_Y1:.1f}, feet to y {LEG_Y1 + FOOT_BACK:.1f}, x +-{LEG_X0:.1f}-{LEG_X1:.1f}")
    print(f"table to cap top: {CAP_TOP_Z:.0f} mm with the leg pieces pushed together, up to {CAP_TOP_Z + 2 * LEG_RANGE:.0f} pulled apart")


if __name__ == "__main__":
    main()
