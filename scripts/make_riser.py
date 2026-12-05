"""Riser that puts an Anycubic ACE 2 Pro on top of a Kobra 4, behind the gantry.
No screws: the parts wedge, peg and glue together.

Two rails run from the gantry's top bar back under the ACE, one under each
side. The ACE's front edge sits over the bar and the rest of it reaches back
over the printer, so each rail is a beam carried at both ends: at the front
by the bar, at the back by a leg down to the desk. The ACE's weight is split
about evenly between the printer and the two legs.

  * Front: a saddle drops over the bar, a slot with a leg in front of and
    behind it. The slot fits any bar from SLOT_MIN_BAR to SLOT_MAX_BAR deep
    (the Kobra 4's isn't published). A printed wedge pushed into the gap on
    each side of the bar jams it tight; pushing both in equally keeps the
    rail centred. Snip off what sticks out.
  * Back: a leg glues to the rail's outer face, with two printed pegs that
    line it up. The leg prints in two pieces that slide one inside the
    other, so it finds its own length when it reaches the desk: glue the
    sliding joint, let the foot settle on the desk, and leave it to cure.
    That covers BAR_TOP_Z +- LEG_RANGE from the desk to the top of the bar.
  * Top: a fence along the rail's outer edge and a stop at each end box the
    ACE in, so the ACE also ties the two rails together.

Every part prints with no supports, and fits the Kobra 4's 260 mm bed (the
long ones diagonally).

Writes the printable STLs, an assembly (.3mf for a slicer, .glb), and a
render. The printer in the assembly is a stand-in drawn from the Kobra 4's
overall size, not its real shape.
"""

import math
import os
import sys
import zipfile

# The repository root, one level above scripts/.
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "..", "case", ".pydeps"))  # a local library folder, if there is one

import manifold3d as m3d
import numpy as np
import trimesh
from PIL import Image, ImageDraw
from shapely.geometry import Polygon, box
from shapely.geometry.polygon import orient


# This first riser design is superseded; its files go to superseded/.
OUT_DIR = os.path.join(ROOT, "superseded")
OUTPUT_PART = "ace2_riser_{part}.stl"
OUTPUT_3MF = "ace2_riser_assembly.3mf"
OUTPUT_GLB = "ace2_riser_assembly.glb"
OUTPUT_RENDER = "ace2_riser_preview.png"

def output(name):
    """Where a generated file goes: images/, stl/, assembly/ or plates/, by its type."""
    ext = os.path.splitext(name)[1]
    folder = {".png": "images", ".stl": "stl", ".glb": "assembly"}.get(ext)
    if folder is None:
        folder = "assembly" if "assembly" in name else "plates"
    os.makedirs(os.path.join(ROOT, folder), exist_ok=True)
    return os.path.join(ROOT, folder, name)


# Frame: bar centre at y = 0, bar top at z = 0, +y toward the back.

# ACE 2 Pro body (Anycubic spec), x = width, y = depth, z = height.
ACE_W = 368.0
ACE_D = 291.5
ACE_H = 236.5
ACE_FIT = 1.5  # clearance between the ACE and each fence

# Saddle over the gantry top bar.
SLOT_MIN_BAR = 20.0
SLOT_MAX_BAR = 45.0
SLOT_W = SLOT_MAX_BAR + 1.0
SADDLE_DROP = 12.0  # how far the saddle reaches down the bar's faces
SADDLE_T = 7.0

# Wedges that take up the gap between the saddle and the bar. One wedge
# covers every gap from WEDGE_T0 to WEDGE_T1; the taper is shallow enough
# that PLA on PLA or aluminium stays put.
WEDGE_L = 80.0
WEDGE_T0 = 1.2
WEDGE_T1 = (SLOT_W - SLOT_MIN_BAR) / 2 + 0.5
WEDGE_H = SADDLE_DROP - 1.0

# Desk to the top of the bar. The Kobra 4 is 461 mm tall overall; the
# sliding leg joint covers LEG_RANGE either way.
BAR_TOP_Z = 458.0
LEG_RANGE = 12.0

# Rails.
RAIL_W = 32.0
RAIL_H = 22.0
RAIL_X_INSET = 0.0  # move both rails inward if something on the bar is in the way
SIDE_FENCE_H = 10.0
END_STOP_H = 14.0
FENCE_T = 4.0
FENCE_CHAMFER = 3.0  # lead-in on the fences' inner top edge
WINDOW_WALL = 5.0
WINDOW_PITCH = 42.0
WINDOW_RIB = 7.0

# Rear legs.
LEG_X = 22.0  # across the printer
LEG_Y = 26.0  # front to back
LEG_PLATE_L = 44.0  # length of the leg's top plate along the rail
PEG_D = 6.0
PEG_L = 6.0
PEG_SPACING = 24.0
PEG_FIT = 0.2  # per side
SPIGOT = (14.0, 16.0)  # x, y of the sliding joint's inner piece
SPIGOT_FIT = 0.25  # per side; room for glue
SPIGOT_OVERLAP = 35.0  # at BAR_TOP_Z
FOOT_BLOCK = 30.0
FOOT_BLOCK_H = 18.0

PRINT_BED = 260.0
CIRCLE_SEGMENTS = 40

RAIL_L = ACE_D + 2 * ACE_FIT + 2 * FENCE_T
SADDLE_HALF = SLOT_W / 2 + SADDLE_T
RAIL_Y0 = -SADDLE_HALF  # front end, flush with the saddle's front leg
RAIL_Y1 = RAIL_Y0 + RAIL_L
RAIL_X_OUT = ACE_W / 2 + ACE_FIT + FENCE_T - RAIL_X_INSET
RAIL_X_IN = RAIL_X_OUT - RAIL_W
ACE_Y0 = RAIL_Y0 + FENCE_T + ACE_FIT
LEG_Y_MID = RAIL_Y1 - LEG_PLATE_L / 2
LEG_X_MID = RAIL_X_OUT + LEG_X / 2
DESK_Z = -BAR_TOP_Z
LEG_TOP_Z = RAIL_H
SPIGOT_L = SPIGOT_OVERLAP + LEG_RANGE
SOCKET_DEPTH = SPIGOT_OVERLAP + LEG_RANGE + 1.0
# Bottom of the upper leg, chosen so both leg pieces come out the same length.
# The lower piece's shoulder sits LEG_RANGE below it at BAR_TOP_Z.
SPLIT_Z = (LEG_TOP_Z + DESK_Z + LEG_RANGE - SPIGOT_L) / 2


# ---------------------------------------------------------------- helpers


def cross_section(poly: Polygon):
    return m3d.CrossSection([list(orient(poly, 1).exterior.coords)[:-1]])


def yz_extrude(poly: Polygon, x0, x1):
    """A (y, z) profile extruded across x from x0 to x1."""
    m = cross_section(poly).extrude(x1 - x0)
    return m.transform(np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]], dtype=float))


def block(x0, x1, y0, y1, z0, z1):
    return m3d.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def along_x(section, x0, length, y, z):
    """Extrude a section in (y, z) from x0 toward +x."""
    return section.extrude(length).transform(np.array([[0, 0, 1, x0], [1, 0, 0, y], [0, 1, 0, z]], dtype=float))


def peg_points():
    return [(LEG_Y_MID + s * PEG_SPACING / 2, RAIL_H / 2) for s in (-1, 1)]


# ---------------------------------------------------------------- parts


def rail_profile():
    """Side profile of the rail in (y, z): a flat beam with the saddle at the
    front, braced into the beam behind it."""
    pts = [
        (RAIL_Y0, RAIL_H), (RAIL_Y1, RAIL_H), (RAIL_Y1, 0.0),
        (SADDLE_HALF + 9, 0.0), (SADDLE_HALF, -9.0),
        (SADDLE_HALF, -SADDLE_DROP), (SLOT_W / 2, -SADDLE_DROP), (SLOT_W / 2, 0.0),
        (-SLOT_W / 2, 0.0), (-SLOT_W / 2, -SADDLE_DROP), (-SADDLE_HALF, -SADDLE_DROP),
    ]
    poly = Polygon(pts)
    assert poly.is_valid
    return poly


def rail_windows():
    y_start = SADDLE_HALF + 14
    y_end = RAIL_Y1 - LEG_PLATE_L - 6
    count = max(1, round((y_end - y_start) / WINDOW_PITCH))
    cell = (y_end - y_start - (count - 1) * WINDOW_RIB) / count
    windows = []
    for i in range(count):
        a = y_start + i * (cell + WINDOW_RIB)
        windows.append(box(a, WINDOW_WALL, a + cell, RAIL_H - WINDOW_WALL).buffer(-2.5).buffer(2.5))
    return windows


def make_rail():
    """Right-hand rail (outer fence on +x), in assembly position."""
    rail = yz_extrude(rail_profile(), RAIL_X_IN, RAIL_X_OUT)
    for w in rail_windows():
        rail -= yz_extrude(w, RAIL_X_IN - 1, RAIL_X_OUT + 1)

    top = RAIL_H
    c = FENCE_CHAMFER
    side = Polygon([(RAIL_X_OUT - FENCE_T, top), (RAIL_X_OUT, top), (RAIL_X_OUT, top + SIDE_FENCE_H),
                    (RAIL_X_OUT - FENCE_T + c * 0.6, top + SIDE_FENCE_H), (RAIL_X_OUT - FENCE_T, top + SIDE_FENCE_H - c)])
    # (x, z) profile extruded along y.
    rail += cross_section(side).extrude(RAIL_L).rotate([90, 0, 0]).translate([0, RAIL_Y1, 0])
    for sign, y_end in ((1, RAIL_Y1), (-1, RAIL_Y0)):
        inner = y_end - sign * FENCE_T
        stop = Polygon([(y_end, top), (inner, top), (inner, top + END_STOP_H - c),
                        (inner + sign * c * 0.6, top + END_STOP_H), (y_end, top + END_STOP_H)])
        rail += yz_extrude(stop, RAIL_X_IN, RAIL_X_OUT)

    # Holes for the leg's pegs, in the outer face.
    for y, z in peg_points():
        rail -= along_x(m3d.CrossSection.circle(PEG_D / 2 + PEG_FIT, CIRCLE_SEGMENTS), RAIL_X_OUT - PEG_L - 1, PEG_L + 2, y, z)
    return rail


def make_leg_upper():
    x0, x1 = RAIL_X_OUT, RAIL_X_OUT + LEG_X
    ly0, ly1 = LEG_Y_MID - LEG_Y / 2, LEG_Y_MID + LEG_Y / 2
    plate = block(x0, x1, RAIL_Y1 - LEG_PLATE_L, RAIL_Y1, 0, LEG_TOP_Z)
    neck = block(x0, x1, ly0, ly1, -LEG_PLATE_L * 0.6, -LEG_PLATE_L * 0.6 + 1)
    leg = m3d.Manifold.batch_hull([plate, neck]) + block(x0, x1, ly0, ly1, SPLIT_Z, 0)
    for y, z in peg_points():
        leg += along_x(m3d.CrossSection.circle(PEG_D / 2, CIRCLE_SEGMENTS), x0 - PEG_L, PEG_L + 0.5, y, z)
    sx, sy = SPIGOT
    leg -= block(LEG_X_MID - sx / 2 - SPIGOT_FIT, LEG_X_MID + sx / 2 + SPIGOT_FIT,
                 LEG_Y_MID - sy / 2 - SPIGOT_FIT, LEG_Y_MID + sy / 2 + SPIGOT_FIT, SPLIT_Z - 1, SPLIT_Z + SOCKET_DEPTH)
    return leg


def make_leg_lower(slide=0.0):
    """Lower leg; slide moves it along the joint (+ is further out, for a
    taller desk-to-bar height)."""
    x0, x1 = RAIL_X_OUT, RAIL_X_OUT + LEG_X
    ly0, ly1 = LEG_Y_MID - LEG_Y / 2, LEG_Y_MID + LEG_Y / 2
    half = FOOT_BLOCK / 2
    foot = block(LEG_X_MID - half, LEG_X_MID + half, LEG_Y_MID - half, LEG_Y_MID + half, DESK_Z, DESK_Z + FOOT_BLOCK_H)
    neck = block(x0, x1, ly0, ly1, DESK_Z + FOOT_BLOCK_H + 14, DESK_Z + FOOT_BLOCK_H + 15)
    shoulder = SPLIT_Z - LEG_RANGE
    leg = m3d.Manifold.batch_hull([foot, neck]) + block(x0, x1, ly0, ly1, DESK_Z + FOOT_BLOCK_H, shoulder)
    sx, sy = SPIGOT
    leg += block(LEG_X_MID - sx / 2, LEG_X_MID + sx / 2, LEG_Y_MID - sy / 2, LEG_Y_MID + sy / 2, shoulder - 1, shoulder + SPIGOT_L)
    return leg.translate([0, 0, -slide])


def make_wedge():
    """Flat on the bed: length along x, thickness along y, height along z."""
    poly = Polygon([(0, 0), (WEDGE_L, 0), (WEDGE_L, WEDGE_T1), (0, WEDGE_T0)])
    wedge = cross_section(poly).extrude(WEDGE_H)
    # Finger grip at the thick end.
    for i in range(3):
        wedge -= block(WEDGE_L - 6 - i * 4, WEDGE_L - 4.5 - i * 4, WEDGE_T1 - 0.8, WEDGE_T1 + 1, -1, WEDGE_H + 1)
    return wedge


def wedges_in_place(bar_depth):
    """The right rail's two wedges, pushed in from the outer side until they
    jam on a bar this deep."""
    gap = (SLOT_W - bar_depth) / 2
    u = (gap - WEDGE_T0) / (WEDGE_T1 - WEDGE_T0) * WEDGE_L  # where the wedge is as thick as the gap
    x0 = RAIL_X_OUT - u
    w = make_wedge()
    return [
        w.mirror([0, 1, 0]).translate([x0, SLOT_W / 2, -SADDLE_DROP]),  # behind the bar
        w.translate([x0, -SLOT_W / 2, -SADDLE_DROP]),  # in front of it
    ]


def stand_in_printer(bar_depth):
    """Rough Kobra 4 from its published size: base, two uprights, top bar."""
    base_h = 90.0
    upright = 30.0
    ux = ACE_W / 2 - upright / 2
    parts = [
        block(-455.4 / 2, 455.4 / 2, -445.3 / 2, 445.3 / 2, DESK_Z, DESK_Z + base_h),
        block(-ux - upright / 2, ux + upright / 2, -bar_depth / 2, bar_depth / 2, -30.0, 0.0),
    ]
    for sx in (-1, 1):
        parts.append(block(sx * ux - upright / 2, sx * ux + upright / 2, -bar_depth / 2, bar_depth / 2, DESK_Z + base_h, 0.0))
    return parts


# ---------------------------------------------------------------- output


def to_trimesh(manifold):
    mesh = manifold.to_mesh()
    return trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts), process=True)


def print_layout(mesh: trimesh.Trimesh, side):
    """Lay a part on its outer face (side None: as it is); turn it 45 degrees
    if it is too long for the bed."""
    m = mesh.copy()
    if side is not None:
        outer = 1 if side == "right" else -1
        m.apply_transform(trimesh.transformations.rotation_matrix(outer * math.pi / 2, [0, 1, 0]))
    if max(m.extents[:2]) > PRINT_BED - 6:
        m.apply_transform(trimesh.transformations.rotation_matrix(math.radians(45), [0, 0, 1]))
    lo, hi = m.bounds
    m.apply_translation([-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]])
    return m


def write_3mf(path, objects):
    """A plain 3MF: each object is one build item made of named, colored parts.
    objects is a list of (name, parts, translation), parts (name, trimesh, rgba)."""
    colors = []
    for _, parts, _ in objects:
        for _, _, rgba in parts:
            if tuple(rgba) not in colors:
                colors.append(tuple(rgba))
    resources = ['<basematerials id="1">']
    resources += [f'<base name="color {i}" displaycolor="#{r:02X}{g:02X}{b:02X}{a:02X}"/>' for i, (r, g, b, a) in enumerate(colors)]
    resources.append("</basematerials>")
    items = []
    next_id = 2
    for name, parts, translation in objects:
        component_ids = []
        for part_name, mesh, rgba in parts:
            vertices = "".join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in mesh.vertices)
            triangles = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in mesh.faces)
            resources.append(
                f'<object id="{next_id}" type="model" name="{part_name}" pid="1" pindex="{colors.index(tuple(rgba))}">'
                f"<mesh><vertices>{vertices}</vertices><triangles>{triangles}</triangles></mesh></object>"
            )
            component_ids.append(next_id)
            next_id += 1
        components = "".join(f'<component objectid="{i}"/>' for i in component_ids)
        resources.append(f'<object id="{next_id}" type="model" name="{name}"><components>{components}</components></object>')
        tx, ty, tz = translation
        items.append(f'<item objectid="{next_id}" transform="1 0 0 0 1 0 0 0 1 {tx:.4f} {ty:.4f} {tz:.4f}"/>')
        next_id += 1
    model = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n'
        f'<resources>{"".join(resources)}</resources>\n<build>{"".join(items)}</build>\n</model>\n'
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
        "</Types>\n"
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
        "</Relationships>\n"
    )
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", content_types)
        archive.writestr("_rels/.rels", rels)
        archive.writestr("3D/3dmodel.model", model)


def write_glb(path, parts):
    scene = trimesh.Scene()
    for i, (name, mesh, rgba) in enumerate(parts):
        mesh = mesh.copy()
        alpha = rgba[3] / 255.0
        mesh.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(
            baseColorFactor=[rgba[0] / 255.0, rgba[1] / 255.0, rgba[2] / 255.0, alpha],
            alphaMode="BLEND" if alpha < 1.0 else "OPAQUE", metallicFactor=0.0, roughnessFactor=0.7, doubleSided=True))
        scene.add_geometry(mesh, geom_name=f"{i:02d}_{name.replace(' ', '_')}")
    scene.export(path)


def zbuffer_render(parts, size, scale, center, elevation, azimuth):
    """Shaded orthographic render with a depth buffer; translucent parts blend over."""
    az, el = math.radians(azimuth), math.radians(elevation)
    spin = np.array([[math.cos(az), -math.sin(az), 0.0], [math.sin(az), math.cos(az), 0.0], [0.0, 0.0, 1.0]])
    tilt = np.array([[1.0, 0.0, 0.0], [0.0, math.sin(el), math.cos(el)], [0.0, -math.cos(el), math.sin(el)]])
    rotation = tilt @ spin  # x right, y up the screen, z toward the viewer
    light = np.array([-0.35, 0.55, 0.75])
    light /= np.linalg.norm(light)
    width, height = size
    center = rotation @ np.asarray(center, dtype=float)

    def rasterize(mesh, rgba, color, depth):
        tri = mesh.triangles @ rotation.T
        normals = mesh.face_normals @ rotation.T
        px = (tri[:, :, 0] - center[0]) * scale + width / 2
        py = height / 2 - (tri[:, :, 1] - center[1]) * scale
        pz = tri[:, :, 2]
        shade = 0.38 + 0.62 * np.clip(np.abs(normals @ light), 0.0, 1.0)
        for i in range(len(tri)):
            x0, x1 = int(max(px[i].min(), 0)), int(min(px[i].max() + 1, width))
            y0, y1 = int(max(py[i].min(), 0)), int(min(py[i].max() + 1, height))
            if x0 >= x1 or y0 >= y1:
                continue
            (ax, bx, cx_), (ay, by, cy_) = px[i], py[i]
            area = (bx - ax) * (cy_ - ay) - (cx_ - ax) * (by - ay)
            if abs(area) < 1e-9:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
            w0 = ((bx - gx) * (cy_ - gy) - (cx_ - gx) * (by - gy)) / area
            w1 = ((cx_ - gx) * (ay - gy) - (ax - gx) * (cy_ - gy)) / area
            w2 = 1.0 - w0 - w1
            inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
            if not inside.any():
                continue
            z = w0 * pz[i][0] + w1 * pz[i][1] + w2 * pz[i][2]
            window = depth[y0:y1, x0:x1]
            nearer = inside & (z > window)
            window[nearer] = z[nearer]
            color[y0:y1, x0:x1][nearer] = np.asarray(rgba[:3]) * shade[i]

    depth = np.full((height, width), -np.inf)
    color = np.full((height, width, 3), 255.0)
    for _, mesh, rgba in parts:
        if rgba[3] == 255:
            rasterize(mesh, rgba, color, depth)
    for _, mesh, rgba in parts:
        if rgba[3] < 255:
            layer_depth = np.full((height, width), -np.inf)
            layer = np.zeros((height, width, 3))
            rasterize(mesh, rgba, layer, layer_depth)
            over = layer_depth > depth
            alpha = rgba[3] / 255.0
            color[over] = color[over] * (1.0 - alpha) + layer[over] * alpha
    return Image.fromarray(np.clip(color, 0, 255).astype(np.uint8))


def write_render(path, views):
    images = []
    for title, parts, size, scale, center, elevation, azimuth in views:
        image = zbuffer_render(parts, size, scale, center, elevation, azimuth)
        ImageDraw.Draw(image).text((12, 10), title, fill="black")
        images.append(image)
    sheet = Image.new("RGB", (sum(i.width for i in images), max(i.height for i in images)), "white")
    x = 0
    for image in images:
        sheet.paste(image, (x, 0))
        x += image.width
    sheet.save(path)


def main():
    bar_depth = 30.0  # only for the assembly; the saddle takes 20-45
    right = {"rail": make_rail(), "leg_upper": make_leg_upper(), "leg_lower": make_leg_lower()}
    sides = {"right": right, "left": {k: v.mirror([1, 0, 0]) for k, v in right.items()}}

    printable = [(f"{name}_{side}", solid, side) for side, parts in sides.items() for name, solid in parts.items()]
    printable.append(("wedge_x4", make_wedge(), None))
    for name, solid, side in printable:
        mesh = to_trimesh(solid)
        assert mesh.is_watertight, f"{name} is not watertight"
        laid = print_layout(mesh, side)
        ext = laid.extents
        assert ext[0] <= PRINT_BED - 4 and ext[1] <= PRINT_BED - 4, f"{name} does not fit the bed: {ext}"
        laid.export(os.path.join(OUT_DIR, OUTPUT_PART.format(part=name)))
        print(f"{name}: {ext[0]:.0f} x {ext[1]:.0f} x {ext[2]:.0f} mm on the bed, {mesh.volume / 1000:.0f} cm3")

    blue, leg_blue, wedge_green = (59, 111, 214, 255), (40, 84, 170, 255), (60, 170, 90, 255)
    grey, orange = (150, 150, 150, 255), (220, 110, 50, 80)
    solids = [("Kobra 4 stand-in", p, grey) for p in stand_in_printer(bar_depth)]
    for side, parts in sides.items():
        flip = (lambda m: m) if side == "right" else (lambda m: m.mirror([1, 0, 0]))
        solids.append((f"rail {side}", parts["rail"], blue))
        solids.append((f"leg upper {side}", parts["leg_upper"], leg_blue))
        solids.append((f"leg lower {side}", parts["leg_lower"], leg_blue))
        for w in wedges_in_place(bar_depth):
            solids.append((f"wedge {side}", flip(w), wedge_green))
    ace = ("ACE 2 Pro stand-in", block(-ACE_W / 2, ACE_W / 2, ACE_Y0, ACE_Y0 + ACE_D, RAIL_H, RAIL_H + ACE_H), orange)
    whole = [(name, to_trimesh(solid), rgba) for name, solid, rgba in solids + [ace]]

    write_3mf(os.path.join(OUT_DIR, OUTPUT_3MF), [("riser on a Kobra 4 (stand-in printer and ACE)", whole, (0, 0, 0))])
    write_glb(os.path.join(OUT_DIR, OUTPUT_GLB), whole)

    # Close-ups of the right side: the saddle with its wedges, and the leg.
    def crop(region):
        out = []
        for name, solid, rgba in solids:
            if "left" in name:
                continue
            cut = solid ^ region
            if not cut.is_empty():
                out.append((name, to_trimesh(cut), rgba))
        return out

    saddle = crop(block(RAIL_X_IN - 40, RAIL_X_OUT + 60, -70, 70, -60, RAIL_H + 30))
    leg_parts = [(n, to_trimesh(s), c) for n, s, c in solids if n in ("rail right", "leg upper right")]
    leg_parts.append(("leg lower right", to_trimesh(make_leg_lower().translate([0, 0, -45])), leg_blue))
    write_render(os.path.join(OUT_DIR, OUTPUT_RENDER), [
        ("On the printer, from the back left (printer and ACE are stand-ins)", whole, (900, 900), 0.95, (0, 20, -100), 22.0, 135.0),
        ("Saddle on a 30 mm bar, wedges (green) pushed in from the outside", saddle, (700, 900), 4.2, (RAIL_X_OUT, 0, -10), 30.0, 300.0),
        ("Leg: pegs into the rail, lower piece slides into the upper (pulled apart here)", leg_parts, (700, 900), 1.15, (RAIL_X_OUT, 150, -230), 15.0, 230.0),
    ])

    print(f"rail {RAIL_L:.1f} long; ACE from {ACE_Y0:.1f} to {ACE_Y0 + ACE_D:.1f} behind the bar centre; "
          f"legs at {LEG_Y_MID:.1f} behind it, x = +-{LEG_X_MID:.1f}")
    print(f"desk to bar top covered: {BAR_TOP_Z - LEG_RANGE:.0f} to {BAR_TOP_Z + LEG_RANGE:.0f} mm; "
          f"bars {SLOT_MIN_BAR:.0f} to {SLOT_MAX_BAR:.0f} mm deep")


if __name__ == "__main__":
    main()
