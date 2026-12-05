"""How to put the legs together, in Portuguese: the new lower piece (with the
foot), the coupler and the upper piece already glued to the shelf. Colours only
tell the parts apart; all print in gray. Writes k4_como_montar_pernas.png."""

import math
import os
import textwrap

import make_top_mount as tm
import make_cap_seat as cs
import make_riser as mr

import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont

from make_riser import block, to_trimesh


OUTPUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "k4_como_montar_pernas.png")
PANEL = (800, 720)
HEADER = 100

GRAY = (130, 133, 140, 255)
NEW = (225, 120, 45, 255)
COUPLER = (55, 115, 205, 255)
SILVER = (200, 200, 196, 255)
WHITE = (242, 242, 238, 255)
ACE = (70, 74, 84, 70)
TABLE = (222, 205, 180, 255)
ARROW = (215, 40, 40, 255)
RED = (175, 25, 25)


def font(size, bold=False):
    return ImageFont.truetype(os.path.join(r"C:\Windows\Fonts", "arialbd.ttf" if bold else "arial.ttf"), size)


def arrow(start, end, radius=1.5):
    start, end = np.asarray(start, float), np.asarray(end, float)
    way = (end - start) / np.linalg.norm(end - start)
    head = radius * 6
    cone = trimesh.creation.cone(radius=radius * 2.8, height=head)
    cone.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], way))
    cone.apply_translation(end - way * head)
    return [("arrow", trimesh.creation.cylinder(radius=radius, segment=[start, end - way * head]), ARROW),
            ("arrow", cone, ARROW)]


def project(point, scale, center, elevation, azimuth):
    az, el = math.radians(azimuth), math.radians(elevation)
    spin = np.array([[math.cos(az), -math.sin(az), 0.0], [math.sin(az), math.cos(az), 0.0], [0.0, 0.0, 1.0]])
    tilt = np.array([[1.0, 0.0, 0.0], [0.0, math.sin(el), math.cos(el)], [0.0, -math.cos(el), math.sin(el)]])
    rotation = tilt @ spin
    p, c = rotation @ np.asarray(point, float), rotation @ np.asarray(center, float)
    return PANEL[0] / 2 + (p[0] - c[0]) * scale, PANEL[1] / 2 - (p[1] - c[1]) * scale + HEADER


def panel(step, title, caption, parts, view, labels=()):
    canvas = Image.new("RGB", (PANEL[0], PANEL[1] + HEADER), "white")
    canvas.paste(mr.zbuffer_render(parts, PANEL, *view), (0, HEADER))
    draw = ImageDraw.Draw(canvas)
    draw.ellipse([16, 14, 60, 58], fill=(40, 90, 170))
    draw.text((38, 36), str(step), font=font(26, True), fill="white", anchor="mm")
    draw.text((74, 12), title, font=font(26, True), fill=(30, 30, 30))
    draw.multiline_text((74, 46), "\n".join(textwrap.wrap(caption, 76)), font=font(18), fill=(70, 70, 70), spacing=3)
    draw.line([(0, 0), (0, PANEL[1] + HEADER)], fill=(225, 225, 225))
    draw.line([(0, 0), (PANEL[0], 0)], fill=(225, 225, 225))
    for point, text, offset in labels:
        x, y = project(point, *view)
        at = (x + offset[0], y + offset[1])
        x0, y0, x1, y1 = draw.multiline_textbbox(at, text, font=font(20, True), spacing=2)
        near = (min(max(x, x0), x1), min(max(y, y0), y1))
        if math.dist(near, (x, y)) > 18:
            draw.line([near, (x, y)], fill=RED, width=2)
        draw.multiline_text(at, text, font=font(20, True), fill=RED, stroke_width=3, stroke_fill="white", spacing=2)
    return canvas


def main():
    upper, lower, coupler = tm.make_leg_upper(), tm.make_leg_lower(), tm.make_coupler()
    joint = tm.SHOULDER_Z
    top_of_coupler = joint + tm.SPIGOT_L
    xc, yc = tm.LEG_XC, tm.LEG_YC - 4
    table = [("table", to_trimesh(block(-340, 340, -300, 420, tm.DESK_Z - 8, tm.DESK_Z)), TABLE)]

    # 1: the whole thing from behind, new pieces in orange.
    printer = tm.stand_in_printer()
    arch = [("Kobra 4", to_trimesh(s), WHITE if i < 2 else SILVER) for i, s in enumerate(printer)]
    seat = cs.make_seat().translate([cs.SEAM_X, 0, 0])
    whole = table + arch
    whole += [("seat", to_trimesh(s), GRAY) for s in (seat, seat.mirror([1, 0, 0]))]
    whole += [(n, to_trimesh(p), GRAY) for n, p in tm.quarters().items()]
    for flip in (False, True):
        u, l, c = (s.mirror([1, 0, 0]) if flip else s for s in (upper, lower, coupler))
        whole += [("upper", to_trimesh(u), GRAY), ("lower", to_trimesh(l), NEW), ("coupler", to_trimesh(c), COUPLER)]
    whole += [("ACE", to_trimesh(block(-tm.ACE_W / 2, tm.ACE_W / 2, tm.ACE_Y0, tm.ACE_Y0 + tm.ACE_D,
                                       tm.SHELF_TOP, tm.SHELF_TOP + tm.ACE_H)), ACE)]
    view1 = (0.8, (0, 120, -120), 16.0, 152.0)
    panel1 = panel(1, "Visão geral, por trás",
                   "Laranja = peças novas (de baixo, com o pé). Azul = acoplador. Cinza = o que já está montado: "
                   "prateleira, apoios no braço e a parte de cima das pernas.",
                   whole, view1,
                   [((tm.LEG_XC, tm.LEG_Y1, joint + 90), "parte de cima\n(já colada)", (30, -40)),
                    ((tm.LEG_XC, tm.LEG_Y1, tm.DESK_Z + 120), "parte de baixo\nnova", (30, -10)),
                    ((-tm.LEG_XC, tm.LEG_Y1, joint), "emenda", (-120, -10))])

    # 2: glue the coupler into the new lower piece.
    lift = 70.0
    step2 = [("lower", to_trimesh(lower), NEW), ("coupler", to_trimesh(coupler.translate([0, 0, lift])), COUPLER)]
    step2 += arrow((tm.LEG_X1 + 14, yc, joint + lift + 30), (tm.LEG_X1 + 14, yc, joint + 4))
    view2 = (3.4, (xc, tm.LEG_YC, joint + 25), 22.0, 208.0)
    panel2 = panel(2, "Cole o acoplador na peça nova",
                   "Cola no furo de cima da peça de baixo e enfie o acoplador até o fundo: "
                   f"{tm.LOWER_SOCKET:.0f} mm ficam dentro, {tm.SPIGOT_L:.0f} mm ficam para fora.",
                   step2, view2,
                   [((xc, yc, joint + lift + tm.SPIGOT_L), "acoplador", (40, -30)),
                    ((tm.LEG_X1, tm.LEG_YC, joint - 70), "peça nova", (40, 0))])

    # 3: lower the shelf (with its upper pieces) onto the coupler.
    drop = 60.0
    step3 = [("lower", to_trimesh(lower), NEW), ("coupler", to_trimesh(coupler), COUPLER),
             ("upper", to_trimesh(upper.translate([0, 0, drop])), GRAY)]
    step3 += arrow((tm.LEG_X1 + 14, yc, joint + drop + 70), (tm.LEG_X1 + 14, yc, joint + 6))
    view3 = (2.6, (xc, tm.LEG_YC, joint + 40), 18.0, 208.0)
    panel3 = panel(3, "Encaixe a parte de cima",
                   "Com o pé apoiado na mesa, desça a prateleira (com as partes de cima) sobre os acopladores "
                   "até as duas peças encostarem. Sem espaçador. Confira o nível antes da cola secar.",
                   step3, view3,
                   [((tm.LEG_X1, tm.LEG_YC, joint + drop + 60), "parte de cima\n(presa na prateleira)", (40, -20)),
                    ((tm.LEG_X1, tm.LEG_Y1, joint), "as peças\nencostam aqui", (50, 10)),
                    ((xc, yc, top_of_coupler), "", (0, 0))])

    # 4: the feet from behind and above: they point inward and backward.
    cut = tm.DESK_Z + 110
    feet = [("table", to_trimesh(block(-260, 260, tm.LEG_Y0 - 150, tm.LEG_Y1 + 110, tm.DESK_Z - 8, tm.DESK_Z)), TABLE)]
    for leg in (lower, lower.mirror([1, 0, 0])):
        feet.append(("leg", to_trimesh(leg ^ block(-500, 500, -500, 700, tm.DESK_Z - 1, cut)), NEW))
    z = tm.DESK_Z + 1.5
    x_in = tm.LEG_X1 - tm.FOOT_X
    y_back = tm.LEG_Y1 + tm.FOOT_BACK
    for sx in (1, -1):
        feet += arrow((sx * (x_in - 4), tm.LEG_YC, z), (sx * (x_in - 45), tm.LEG_YC, z), 2.2)
        feet += arrow((sx * tm.LEG_XC, y_back + 4, z), (sx * tm.LEG_XC, y_back + 45, z), 2.2)
    feet += arrow((0, tm.LEG_Y1 + 40, z), (0, tm.LEG_Y0 - 130, z), 4.0)
    view4 = (1.75, (0, tm.LEG_YC - 20, tm.DESK_Z + 40), 38.0, 180.0)
    panel4 = panel(4, "Pé para dentro e para trás (visto de trás)",
                   f"O lado de fora do pé fica alinhado com a perna. Ele avança {tm.FOOT_X - tm.LEG_X:.0f} mm "
                   f"para dentro (para o meio) e {tm.FOOT_BACK:.0f} mm para trás, longe da impressora.",
                   feet, view4,
                   [((x_in - 45, tm.LEG_YC, z), "para dentro", (10, -40)),
                    ((-(x_in - 45), tm.LEG_YC, z), "para dentro", (-125, -40)),
                    ((tm.LEG_XC, y_back + 45, z), "para trás", (-45, 12)),
                    ((-tm.LEG_XC, y_back + 45, z), "para trás", (-45, 12)),
                    ((0, tm.LEG_Y0 - 130, z), "para a impressora (frente)", (-130, -40)),
                    ((tm.LEG_XC, tm.LEG_YC, cut), "leg_lower_right", (-80, -40)),
                    ((-tm.LEG_XC, tm.LEG_YC, cut), "leg_lower_left", (-80, -40))])

    width, height = PANEL[0], PANEL[1] + HEADER
    sheet = Image.new("RGB", (width * 2, height * 2 + 44), "white")
    for i, p in enumerate((panel1, panel2, panel3, panel4)):
        sheet.paste(p, ((i % 2) * width, (i // 2) * height))
    ImageDraw.Draw(sheet).text((16, height * 2 + 10),
                               "As cores servem só para diferenciar as peças: tudo é impresso em PLA cinza. "
                               "A base da impressora e o ACE são só blocos de referência.", font=font(19), fill=(70, 70, 70))
    sheet.save(OUTPUT)
    print(OUTPUT, sheet.size)


if __name__ == "__main__":
    main()
