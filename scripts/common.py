"""Shared helpers for the Kobra 4 / ACE 2 Pro top mount scripts: output
folders, the ACE 2 Pro's size, solid-building shortcuts, a plain 3MF and GLB
writer and a small software renderer for the preview images."""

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
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient


# ACE 2 Pro body (Anycubic spec), x = width, y = depth, z = height.
ACE_W = 368.0
ACE_D = 291.5
ACE_H = 236.5
ACE_FIT = 1.5  # clearance between the ACE and the shelf's rim

PRINT_BED = 260.0  # Kobra 4


def output(name):
    """Where a generated file goes: images/, stl/, assembly/ or plates/, by its type."""
    ext = os.path.splitext(name)[1]
    folder = {".png": "images", ".stl": "stl", ".glb": "assembly"}.get(ext)
    if folder is None:
        folder = "assembly" if "assembly" in name else "plates"
    os.makedirs(os.path.join(ROOT, folder), exist_ok=True)
    return os.path.join(ROOT, folder, name)


def cross_section(poly: Polygon):
    return m3d.CrossSection([list(orient(poly, 1).exterior.coords)[:-1]])


def yz_extrude(poly: Polygon, x0, x1):
    """A (y, z) profile extruded across x from x0 to x1."""
    m = cross_section(poly).extrude(x1 - x0)
    return m.transform(np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]], dtype=float))


def block(x0, x1, y0, y1, z0, z1):
    return m3d.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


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

