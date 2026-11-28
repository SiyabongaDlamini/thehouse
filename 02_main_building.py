"""Build the Main Mansion Front Facade, Porte-Cochere, Juliet Balconies, and Side Extensions."""

import math
import bpy
import bmesh
from mathutils import Matrix, Vector

from house_utils import (
    get_or_create_collection,
    create_mesh_object,
    make_box,
    add_box_to_bm,
    make_wall_with_openings,
    make_window_unit,
    make_fluted_column,
    add_bevel,
    set_material,
    link_obj,
)


def make_curved_juliet_balcony(name, cx, y_wall, z_floor, width, collection, mat_stone, mat_iron, mat_boxwood=None, is_planter=False):
    """Build a sculpted bow-front limestone corbel Juliet balcony with ornate curved wrought-iron railing."""
    objs = []
    half_w = width * 0.5
    depth = 0.58
    segs = 14

    # 1. Curved molded limestone corbel base (layered stepped arc profile)
    bm_corbel = bmesh.new()
    # Profile layers from bottom point (-0.78 below z_floor) up to slab top (z_floor)
    layers = [
        (-0.76, 0.24, 0.14),
        (-0.62, 0.44, 0.28),
        (-0.44, 0.68, 0.42),
        (-0.24, 0.90, 0.54),
        (-0.14, 1.00, 0.62),
        (-0.04, 1.03, 0.65),
        (0.02, 1.05, 0.67),
    ]
    rings = []
    for dz, w_scale, d_scale in layers:
        ring_front = []
        ring_back = []
        rx = (half_w + 0.12) * w_scale
        ry = depth * d_scale
        z = z_floor + dz
        for i in range(segs + 1):
            ang = math.pi * (i / segs)
            px = cx - rx * math.cos(ang)
            py = y_wall - ry * math.sin(ang)
            ring_front.append(bm_corbel.verts.new((px, py, z)))
        # Close back along wall
        rings.append(ring_front)

    for r_i in range(len(rings) - 1):
        r0, r1 = rings[r_i], rings[r_i + 1]
        for i in range(segs):
            bm_corbel.faces.new([r0[i], r0[i + 1], r1[i + 1], r1[i]])
        # End caps along wall
        bm_corbel.faces.new([r0[0], r1[0], r1[-1], r0[-1]])

    # Cap top & bottom
    bm_corbel.faces.new(rings[-1])
    bm_corbel.faces.new(list(reversed(rings[0])))

    obj_corbel = create_mesh_object(f"{name}_Corbel", bm_corbel, collection, mat=mat_stone, smooth=True)
    objs.append(obj_corbel)

    # 2. Curved wrought-iron railing (bottom rail, top rail, vertical balusters + scroll circles)
    bm_iron = bmesh.new()
    rx_r = half_w + 0.08
    ry_r = depth * 0.60
    z_bot = z_floor + 0.05
    z_top = z_floor + 0.92

    def rail_pt(t_frac, z):
        ang = math.pi * t_frac
        return Vector((cx - rx_r * math.cos(ang), y_wall - ry_r * math.sin(ang), z))

    # Top and bottom curved rails
    for z_r, thick in ((z_bot, 0.032), (z_top, 0.042), (z_top - 0.12, 0.024)):
        for i in range(segs):
            p0 = rail_pt(i / segs, z_r)
            p1 = rail_pt((i + 1) / segs, z_r)
            mid = 0.5 * (p0 + p1)
            vec = p1 - p0
            length = vec.length
            ang_z = math.atan2(vec.y, vec.x)
            mat = Matrix.Translation(mid) @ Matrix.Rotation(ang_z, 4, "Z") @ Matrix.Diagonal((length * 1.05, thick, thick, 1.0))
            bmesh.ops.create_cube(bm_iron, size=1.0, matrix=mat)

    # Vertical balusters + ornate circular wrought-iron scroll rings (Image 4 detail)
    n_bal = 13
    for i in range(n_bal):
        t = i / (n_bal - 1)
        p = rail_pt(t, 0.5 * (z_bot + z_top))
        mat = Matrix.Translation(p) @ Matrix.Diagonal((0.020, 0.020, z_top - z_bot, 1.0))
        bmesh.ops.create_cube(bm_iron, size=1.0, matrix=mat)
        if i < n_bal - 1:
            pm = rail_pt((i + 0.5) / (n_bal - 1), z_top - 0.06)
            for k in range(8):
                ak = 2 * math.pi * (k / 8.0)
                pk = pm + Vector((0.042 * math.cos(ak), 0.0, 0.042 * math.sin(ak)))
                bmesh.ops.create_cube(bm_iron, size=1.0, matrix=Matrix.Translation(pk) @ Matrix.Diagonal((0.014, 0.014, 0.014, 1.0)))
            pm2 = rail_pt((i + 0.5) / (n_bal - 1), 0.5 * (z_bot + z_top - 0.12))
            for k in range(10):
                ak = 2 * math.pi * (k / 10.0)
                pk = pm2 + Vector((0.052 * math.cos(ak), 0.0, 0.14 * math.sin(ak)))
                bmesh.ops.create_cube(bm_iron, size=1.0, matrix=Matrix.Translation(pk) @ Matrix.Diagonal((0.013, 0.013, 0.013, 1.0)))

    obj_iron = create_mesh_object(f"{name}_Rail", bm_iron, collection, mat=mat_iron, smooth=False)
    add_bevel(obj_iron, width=0.003, segments=1)
    objs.append(obj_iron)

    # 3. Optional lush boxwood planter shrub inside ground-floor Juliet balcony
    if is_planter and mat_boxwood is not None:
        bm_pl = bmesh.new()
        for k in (-0.38, 0.0, 0.38):
            mat = Matrix.Translation((cx + k, y_wall - 0.22, z_floor + 0.28)) @ Matrix.Diagonal((0.36, 0.24, 0.28, 1.0))
            bmesh.ops.create_icosphere(bm_pl, subdivisions=2, radius=1.0, matrix=mat)
        obj_pl = create_mesh_object(f"{name}_Foliage", bm_pl, collection, mat=mat_boxwood, smooth=True)
        objs.append(obj_pl)

    return objs


def make_wall_lantern(name, x, y, z, scale, collection, mat_bronze, mat_glow, hanging=False, drop_len=1.2):
    """Build an architectural hexagonal bronze and warm-glowing lantern (wall sconce or pendant)."""
    objs = []
    bm_metal = bmesh.new()
    bm_glass = bmesh.new()

    r = 0.22 * scale
    h = 0.72 * scale

    if hanging:
        # Suspension chain/rod from z + drop_len down to top of lantern
        add_box_to_bm(bm_metal, x - 0.02 * scale, x + 0.02 * scale, y - 0.02 * scale, y + 0.02 * scale, z + h * 0.5, z + drop_len)
        # Ceiling canopy cap
        mat_cap = Matrix.Translation((x, y, z + drop_len - 0.04)) @ Matrix.Diagonal((0.18 * scale, 0.18 * scale, 0.06, 1.0))
        bmesh.ops.create_cone(bm_metal, cap_ends=True, segments=12, radius1=1.0, radius2=0.5, depth=1.0, matrix=mat_cap)
    else:
        # Wall bracket arm reaching out along -Y or +Y
        add_box_to_bm(bm_metal, x - 0.05 * scale, x + 0.05 * scale, y - 0.05 * scale, y + 0.32 * scale, z + h * 0.22, z + h * 0.34)
        add_box_to_bm(bm_metal, x - 0.09 * scale, x + 0.09 * scale, y + 0.26 * scale, y + 0.34 * scale, z - h * 0.15, z + h * 0.45)

    # Lantern metal crown & base cap (6-sided)
    for dz, r1, r2, d in (
        (h * 0.46, r * 1.12, r * 0.25, 0.24 * scale),
        (-h * 0.44, r * 0.20, r * 0.92, 0.18 * scale),
    ):
        mat = Matrix.Translation((x, y, z + dz))
        bmesh.ops.create_cone(bm_metal, cap_ends=True, segments=6, radius1=r1, radius2=r2, depth=d, matrix=mat)

    # 6 corner ribs
    for i in range(6):
        a = 2.0 * math.pi * (i / 6.0)
        rx = x + r * 0.95 * math.cos(a)
        ry = y + r * 0.95 * math.sin(a)
        add_box_to_bm(bm_metal, rx - 0.015 * scale, rx + 0.015 * scale, ry - 0.015 * scale, ry + 0.015 * scale, z - h * 0.36, z + h * 0.36)

    # Inner glowing amber core cylinder/hex prism
    mat_g = Matrix.Translation((x, y, z))
    bmesh.ops.create_cone(bm_glass, cap_ends=True, segments=6, radius1=r * 0.72, radius2=r * 0.80, depth=h * 0.68, matrix=mat_g)

    obj_m = create_mesh_object(f"{name}_Frame", bm_metal, collection, mat=mat_bronze, smooth=False)
    obj_g = create_mesh_object(f"{name}_Core", bm_glass, collection, mat=mat_glow, smooth=False)
    objs.extend([obj_m, obj_g])
    return objs


def make_canopy_marquee(name, cx, y_wall, z_height, width, depth, collection, mat_bronze, mat_glass):
    """Build a sleek architectural iron-and-glass entrance marquee canopy with tie rods."""
    bm_m = bmesh.new()
    hw = width * 0.5
    # Outer perimeter frame
    add_box_to_bm(bm_m, cx - hw, cx + hw, y_wall - depth, y_wall - depth + 0.10, z_height - 0.06, z_height + 0.08)
    add_box_to_bm(bm_m, cx - hw, cx - hw + 0.09, y_wall - depth, y_wall, z_height - 0.05, z_height + 0.06)
    add_box_to_bm(bm_m, cx + hw - 0.09, cx + hw, y_wall - depth, y_wall, z_height - 0.05, z_height + 0.06)
    add_box_to_bm(bm_m, cx - 0.03, cx + 0.03, y_wall - depth, y_wall, z_height - 0.04, z_height + 0.04)

    # Diagonal tension rods back to wall
    for sx in (-1, 1):
        rx = cx + sx * (hw - 0.12)
        p0 = Vector((rx, y_wall - depth + 0.15, z_height + 0.06))
        p1 = Vector((rx, y_wall, z_height + 0.85))
        mid = 0.5 * (p0 + p1)
        vec = p1 - p0
        ang_x = math.atan2(vec.z, vec.y)
        mat = Matrix.Translation(mid) @ Matrix.Rotation(ang_x, 4, "X") @ Matrix.Diagonal((0.028, vec.length, 0.028, 1.0))
        bmesh.ops.create_cube(bm_m, size=1.0, matrix=mat)

    obj_m = create_mesh_object(f"{name}_Metal", bm_m, collection, mat=mat_bronze, smooth=False)

    bm_g = bmesh.new()
    add_box_to_bm(bm_g, cx - hw + 0.08, cx + hw - 0.08, y_wall - depth + 0.08, y_wall, z_height - 0.01, z_height + 0.02)
    obj_g = create_mesh_object(f"{name}_Glass", bm_g, collection, mat=mat_glass, smooth=False)
    return [obj_m, obj_g]


def make_main_entrance_portal(collection, mats):
    """
    Build the monumental Central Bronze Entrance Portal at Y = -7.0m with animated swinging doors
    and subtle brushed brass 'THE HOUSE' transom lettering.
    Returns (door_left_obj, door_right_obj).
    """
    y_wall = -7.0
    y_front = -7.52

    # 1. Projecting bronze architectural vestibule surround
    bm_port = bmesh.new()
    # Left/right fluted dark bronze portal jambs
    for sx in (-1, 1):
        add_box_to_bm(bm_port, sx * 1.48 - 0.24, sx * 1.48 + 0.24, y_front, y_wall + 0.15, 0.0, 4.10)
        # Decorative vertical side reveal bars
        add_box_to_bm(bm_port, sx * 1.66 - 0.05, sx * 1.66 + 0.05, y_front - 0.04, y_front + 0.12, 0.15, 3.95)
    # Stepped classical bronze portal frieze & cornice header
    add_box_to_bm(bm_port, -1.85, 1.85, y_front - 0.06, y_wall + 0.15, 3.25, 4.18)
    add_box_to_bm(bm_port, -1.96, 1.96, y_front - 0.14, y_wall + 0.15, 4.18, 4.38)
    add_box_to_bm(bm_port, -1.82, 1.82, y_front - 0.02, y_wall + 0.10, 0.0, 0.05)  # threshold
    obj_port = create_mesh_object("MainPortal_BronzeSurround", bm_port, collection, mat=mats["bronze_dark"], smooth=False)
    add_bevel(obj_port, width=0.01, segments=2)

    # 2. Carved limestone classical recessed wall architrave & plaque panel around portal (Image 4 & 7)
    bm_arch = bmesh.new()
    for sx in (-1, 1):
        # Vertical stone surround pilasters framing central bay
        add_box_to_bm(bm_arch, sx * 3.15 - 0.16, sx * 3.15 + 0.16, y_wall - 0.14, y_wall + 0.02, 0.35, 7.20)
        # Corner pilaster steps
        add_box_to_bm(bm_arch, sx * 2.55 - 0.65, sx * 2.55 + 0.65, y_wall - 0.14, y_wall + 0.02, 7.20, 7.55)
    # Center stone relief frame above portal
    add_box_to_bm(bm_arch, -0.78, 0.78, y_wall - 0.14, y_wall + 0.02, 4.65, 5.45)
    obj_arch = create_mesh_object("MainPortal_StoneArchitrave", bm_arch, collection, mat=mats["limestone_trim"], smooth=False)
    add_bevel(obj_arch, width=0.012, segments=2)

    # 3. Brushed Brass 'THE HOUSE' Transom Sign
    bpy.ops.object.text_add(location=(0.0, y_front - 0.075, 3.64), rotation=(math.radians(90), 0.0, 0.0))
    txt = bpy.context.active_object
    txt.name = "Sign_THE_HOUSE"
    txt.data.body = "THE HOUSE"
    txt.data.align_x = "CENTER"
    txt.data.align_y = "CENTER"
    txt.data.size = 0.25
    txt.data.space_character = 1.24
    txt.data.extrude = 0.018
    txt.data.bevel_depth = 0.003
    link_obj(txt, collection)
    set_material(txt, mats["brass_gold"])

    # 4. Animated Left & Right Swinging Bronze-and-Glass Double Doors
    # Hinge at X = -1.24 and X = +1.24, Y = -7.28
    door_objs = []
    for side, sx, hinge_x in (("L", -1, -1.24), ("R", 1, 1.24)):
        # Create parent pivot at hinge
        pivot = bpy.data.objects.new(f"MainDoor_Pivot_{side}", None)
        pivot.empty_display_type = "PLAIN_AXES"
        pivot.empty_display_size = 0.3
        pivot.location = (hinge_x, -7.28, 0.0)
        link_obj(pivot, collection)

        # Door leaf width = 1.23m extending from hinge towards center (X=0)
        leaf_w = 1.23
        x_a = 0.0 if sx == -1 else -leaf_w
        x_b = leaf_w if sx == -1 else 0.0

        bm_d = bmesh.new()
        # Outer stiles & rails
        add_box_to_bm(bm_d, x_a, x_a + 0.12, -0.04, 0.04, 0.04, 3.22)
        add_box_to_bm(bm_d, x_b - 0.12, x_b, -0.04, 0.04, 0.04, 3.22)
        add_box_to_bm(bm_d, x_a, x_b, -0.04, 0.04, 0.04, 0.26)
        add_box_to_bm(bm_d, x_a, x_b, -0.04, 0.04, 3.06, 3.22)
        # Decorative mid-mullions
        add_box_to_bm(bm_d, 0.5 * (x_a + x_b) - 0.025, 0.5 * (x_a + x_b) + 0.025, -0.03, 0.03, 0.26, 3.06)
        add_box_to_bm(bm_d, x_a + 0.12, x_b - 0.12, -0.03, 0.03, 1.55, 1.62)

        obj_d = create_mesh_object(f"MainDoor_Leaf_{side}", bm_d, collection, mat=mats["bronze_dark"], smooth=False)
        add_bevel(obj_d, width=0.004, segments=1)
        obj_d.parent = pivot

        # Glass pane inside door leaf
        bm_dg = bmesh.new()
        add_box_to_bm(bm_dg, x_a + 0.11, x_b - 0.11, -0.01, 0.01, 0.25, 3.07)
        obj_dg = create_mesh_object(f"MainDoor_Glass_{side}", bm_dg, collection, mat=mats["glass_window"], smooth=False)
        obj_dg.parent = pivot

        # Brass vertical pull handle near center stile
        hx = (x_b - 0.18) if sx == -1 else (x_a + 0.18)
        bm_h = bmesh.new()
        add_box_to_bm(bm_h, hx - 0.02, hx + 0.02, -0.10, 0.10, 1.05, 1.75)
        obj_h = create_mesh_object(f"MainDoor_Handle_{side}", bm_h, collection, mat=mats["brass_gold"], smooth=False)
        obj_h.parent = pivot

        door_objs.append(pivot)

    return door_objs[0], door_objs[1]


def build_main_building(mats):
    """Build the Main East-West Mansion Spine, Porte-Cochere, and Front Facade."""
    col_main = get_or_create_collection("01_Architecture_Main")
    col_det = get_or_create_collection("05_Architectural_Details")

    # ==================================================================
    # 1. CENTRAL PAVILION FRONT WALL (X in [-5.6, +5.6], Y = -7.0m)
    # ==================================================================
    central_openings = [
        {"u0": -1.35, "u1": 1.35, "z0": 0.0, "z1": 3.45},     # Main double door opening
        {"u0": -1.10, "u1": 1.10, "z0": 5.55, "z1": 7.65},    # Upper center gallery window
        {"u0": -5.35, "u1": -5.34, "z0": 0.0, "z1": 0.1},     # dummy anchor
    ]
    # Cleanly remove dummy anchor; central openings only
    central_openings = central_openings[:2]
    make_wall_with_openings(
        "Central_FrontWall",
        axis="X",
        pos_const=-6.78,
        thickness=0.45,
        u_min=-5.6,
        u_max=5.6,
        z_min=0.0,
        z_max=9.65,
        openings=central_openings,
        collection=col_main,
        mat=mats["limestone_ashlar"],
    )
    # Upper gallery window
    make_window_unit(
        "Win_Central_2F",
        axis="X",
        center_u=0.0,
        pos_const=-6.88,
        z0=5.55,
        z1=7.65,
        width=2.20,
        collection=col_main,
        mat_frame=mats["bronze_dark"],
        mat_glass=mats["glass_window"],
        mat_stone=mats["limestone_trim"],
        panes_x=3,
        panes_z=2,
        eared_trim=True,
    )

    # Central Pavilion Side Returns (connecting Y=-7.0 back to Y=-5.8 at X=±5.6)
    for sign, side in ((-1, "L"), (1, "R")):
        make_box(
            f"Central_SideReturn_{side}",
            sign * 5.6 - (0.45 if sign > 0 else 0.0),
            sign * 5.6 + (0.0 if sign > 0 else 0.45),
            -7.0,
            -5.5,
            0.0,
            9.65,
            col_main,
            mat=mats["limestone_ashlar"],
        )

    # ==================================================================
    # 2. MONUMENTAL FOUR-COLUMN PORTE-COCHERE (Y = -12.6 to -7.0m)
    # ==================================================================
    col_x_positions = (-4.75, -2.35, 2.35, 4.75)
    for idx, cx in enumerate(col_x_positions):
        make_fluted_column(
            f"PorteCochere_Col_{idx+1}",
            x=cx,
            y=-12.02,
            z_base=0.0,
            height=7.95,
            radius=0.43,
            collection=col_main,
            mat=mats["limestone_trim"],
            flutes=24,
        )

    # Rear stone wall pilasters aligned behind outer & inner columns
    bm_pil = bmesh.new()
    for cx in col_x_positions:
        add_box_to_bm(bm_pil, cx - 0.45, cx + 0.45, -7.22, -6.95, 0.0, 7.95)
    obj_pil = create_mesh_object("PorteCochere_WallPilasters", bm_pil, col_main, mat=mats["limestone_trim"], smooth=False)
    add_bevel(obj_pil, width=0.012, segments=2)

    # Porte-Cochere Entablature Roof Slab, Stepped Cornice & Coffered Soffit
    bm_ent = bmesh.new()
    # Lower architrave beam perimeter + solid ceiling deck above Z=7.95
    add_box_to_bm(bm_ent, -5.42, 5.42, -12.58, -6.78, 7.95, 8.95)
    # Frieze band
    add_box_to_bm(bm_ent, -5.52, 5.52, -12.68, -6.78, 8.95, 9.35)
    # Projecting classical stepped cornice
    add_box_to_bm(bm_ent, -5.70, 5.70, -12.86, -6.78, 9.35, 9.65)
    # Parapet cap
    add_box_to_bm(bm_ent, -5.55, 5.55, -12.70, -6.78, 9.65, 9.88)
    obj_ent = create_mesh_object("PorteCochere_Entablature", bm_ent, col_main, mat=mats["limestone_trim"], smooth=False)
    add_bevel(obj_ent, width=0.015, segments=2)

    # Recessed Circular Ceiling Medallion Ring inside Porte-Cochere soffit (Image 4 & 7)
    bm_med = bmesh.new()
    for r_ring, h_ring in ((1.75, 0.08), (1.35, 0.05)):
        n_s = 36
        for i in range(n_s):
            a0 = 2 * math.pi * (i / n_s)
            a1 = 2 * math.pi * ((i + 1) / n_s)
            am = 0.5 * (a0 + a1)
            seg_len = r_ring * (2 * math.pi / n_s) * 1.1
            px = r_ring * math.cos(am)
            py = -9.65 + r_ring * math.sin(am)
            mat = Matrix.Translation((px, py, 7.92)) @ Matrix.Rotation(am, 4, "Z") @ Matrix.Diagonal((0.12, seg_len, h_ring, 1.0))
            bmesh.ops.create_cube(bm_med, size=1.0, matrix=mat)
    obj_med = create_mesh_object("PorteCochere_CeilingMedallion", bm_med, col_det, mat=mats["limestone_trim"], smooth=False)

    # Grand Hanging Lantern under Porte-Cochere & Twin Entry Wall Sconces
    make_wall_lantern("Lantern_PorteCochere_Main", 0.0, -9.65, 5.75, 1.55, col_det, mats["bronze_dark"], mats["lantern_glow"], hanging=True, drop_len=2.18)
    for sign, side in ((-1, "L"), (1, "R")):
        make_wall_lantern(f"Lantern_MainEntry_{side}", sign * 3.72, -7.28, 3.35, 1.25, col_det, mats["bronze_dark"], mats["lantern_glow"], hanging=False)

    # Animated Main Portal & Doors
    door_l, door_r = make_main_entrance_portal(col_det, mats)

    # ==================================================================
    # 3. INTERMEDIATE RECESSED CONNECTORS (|X| in [5.6, 12.8], Y = -5.8m)
    # ==================================================================
    for sign, side in ((-1, "L"), (1, "R")):
        u_a, u_b = (5.6, 12.8) if sign > 0 else (-12.8, -5.6)
        cx_inner = sign * 7.40
        cx_outer = sign * 11.00

        conn_openings = [
            # Inner bay GF + 2F windows
            {"u0": cx_inner - 0.98, "u1": cx_inner + 0.98, "z0": 0.78, "z1": 3.82},
            {"u0": cx_inner - 0.98, "u1": cx_inner + 0.98, "z0": 5.32, "z1": 8.02},
            # Outer bay 2F French window behind curved Juliet balcony
            {"u0": cx_outer - 0.92, "u1": cx_outer + 0.92, "z0": 5.32, "z1": 8.02},
        ]
        make_wall_with_openings(
            f"Connector_FrontWall_{side}",
            axis="X",
            pos_const=-5.58,
            thickness=0.45,
            u_min=u_a,
            u_max=u_b,
            z_min=0.0,
            z_max=9.15,
            openings=conn_openings,
            collection=col_main,
            mat=mats["limestone_ashlar"],
        )

        # Inner bay windows + carved spandrel stone panel
        make_window_unit(f"Win_Conn_Inner_GF_{side}", "X", cx_inner, -5.70, 0.78, 3.82, 1.96, col_main, mats["bronze_dark"], mats["glass_window"], mats["limestone_trim"], 2, 3)
        make_window_unit(f"Win_Conn_Inner_2F_{side}", "X", cx_inner, -5.70, 5.32, 8.02, 1.96, col_main, mats["bronze_dark"], mats["glass_window"], mats["limestone_trim"], 2, 2)
        # Carved spandrel relief panel between GF and 2F
        make_box(f"Panel_Conn_Spandrel_{side}", cx_inner - 0.95, cx_inner + 0.95, -5.88, -5.74, 4.18, 5.02, col_det, mat=mats["limestone_trim"], bevel=0.01)

        # Outer bay: 2F Eared French Window + Curved Juliet Balconies (GF planter & 2F Juliet)
        make_window_unit(f"Win_Conn_Juliet_2F_{side}", "X", cx_outer, -5.70, 5.32, 8.02, 1.84, col_main, mats["bronze_dark"], mats["glass_window"], mats["limestone_trim"], 2, 2, eared_trim=True)
        make_curved_juliet_balcony(f"Juliet_2F_{side}", cx_outer, -5.80, 5.20, 1.88, col_det, mats["limestone_trim"], mats["bronze_dark"])
        make_curved_juliet_balcony(f"Juliet_GF_{side}", cx_outer, -5.80, 1.18, 1.88, col_det, mats["limestone_trim"], mats["bronze_dark"], mats["boxwood"], is_planter=True)
        # Molded recessed wall panel behind GF Juliet balcony
        make_box(f"Panel_Conn_GF_{side}", cx_outer - 0.90, cx_outer + 0.90, -5.85, -5.75, 1.25, 3.82, col_det, mat=mats["limestone_trim"], bevel=0.01)

    # ==================================================================
    # 4. OUTER TWO-STORY FLANKING PAVILIONS (|X| in [12.8, 22.4], Y = -6.7m)
    # ==================================================================
    for sign, side in ((-1, "L"), (1, "R")):
        u_a, u_b = (12.8, 22.4) if sign > 0 else (-22.4, -12.8)
        cx_inner = sign * 14.65
        cx_portal = sign * 19.35

        outer_openings = [
            # Inner bay GF + 2F windows
            {"u0": cx_inner - 0.98, "u1": cx_inner + 0.98, "z0": 0.78, "z1": 3.82},
            {"u0": cx_inner - 0.98, "u1": cx_inner + 0.98, "z0": 5.32, "z1": 8.02},
            # Outer bay GF Grand Arched Portal
            {"u0": cx_portal - 1.25, "u1": cx_portal + 1.25, "z0": 0.0, "z1": 4.05, "arch": True},
            # Narrow sidelight lantern niches flanking portal
            {"u0": cx_portal - 2.15 - 0.24, "u1": cx_portal - 2.15 + 0.24, "z0": 1.15, "z1": 3.15},
            {"u0": cx_portal + 2.15 - 0.24, "u1": cx_portal + 2.15 + 0.24, "z0": 1.15, "z1": 3.15},
            # Outer bay 2F Tripartite vertical windows (3 tall slender openings)
            {"u0": cx_portal - 1.05 - 0.34, "u1": cx_portal - 1.05 + 0.34, "z0": 5.38, "z1": 7.95},
            {"u0": cx_portal - 0.34, "u1": cx_portal + 0.34, "z0": 5.38, "z1": 7.95},
            {"u0": cx_portal + 1.05 - 0.34, "u1": cx_portal + 1.05 + 0.34, "z0": 5.38, "z1": 7.95},
        ]
        make_wall_with_openings(
            f"OuterWing_FrontWall_{side}",
            axis="X",
            pos_const=-6.48,
            thickness=0.45,
            u_min=u_a,
            u_max=u_b,
            z_min=0.0,
            z_max=9.35,
            openings=outer_openings,
            collection=col_main,
            mat=mats["limestone_ashlar"],
        )

        # Side return back from Y=-6.7 to connector Y=-5.8 at |X|=12.8
        x_ret = sign * 12.8
        make_box(
            f"OuterWing_InnerReturn_{side}",
            x_ret - (0.45 if sign > 0 else 0.0),
            x_ret + (0.0 if sign > 0 else 0.45),
            -6.70,
            -5.50,
            0.0,
            9.35,
            col_main,
            mat=mats["limestone_ashlar"],
        )

        # Inner bay windows
        make_window_unit(f"Win_Outer_Inner_GF_{side}", "X", cx_inner, -6.60, 0.78, 3.82, 1.96, col_main, mats["bronze_dark"], mats["glass_window"], mats["limestone_trim"], 2, 3)
        make_window_unit(f"Win_Outer_Inner_2F_{side}", "X", cx_inner, -6.60, 5.32, 8.02, 1.96, col_main, mats["bronze_dark"], mats["glass_window"], mats["limestone_trim"], 2, 2)

        # Outer bay Arched Portal + Marquee Canopy + Flanking Lantern Slits
        make_window_unit(f"Door_Outer_Portal_{side}", "X", cx_portal, -6.60, 0.0, 4.05, 2.50, col_main, mats["bronze_dark"], mats["glass_window"], mats["limestone_trim"], 2, 3, is_arched=True, sill_depth=0.04)
        make_canopy_marquee(f"Canopy_Outer_{side}", cx_portal, -6.70, 2.86, 2.68, 1.05, col_det, mats["bronze_dark"], mats["glass_window"])

        for s_off, s_tag in ((-2.15, "In"), (2.15, "Out")):
            sx_pos = cx_portal + s_off
            make_window_unit(f"Slit_Outer_{s_tag}_{side}", "X", sx_pos, -6.60, 1.15, 3.15, 0.48, col_main, mats["bronze_dark"], mats["glass_window"], mats["limestone_trim"], 1, 2)
            make_wall_lantern(f"Lantern_Outer_{s_tag}_{side}", sx_pos, -6.92, 2.25, 0.78, col_det, mats["bronze_dark"], mats["lantern_glow"], hanging=False)

        # Outer bay 2F Tripartite vertical windows + unified classical stone frieze surround
        for t_idx, t_off in enumerate((-1.05, 0.0, 1.05)):
            make_window_unit(f"Win_Tripartite_{side}_{t_idx+1}", "X", cx_portal + t_off, -6.60, 5.38, 7.95, 0.68, col_main, mats["bronze_dark"], mats["glass_window"], mats["limestone_trim"], 1, 2)
        make_box(f"Tripartite_Header_{side}", cx_portal - 1.75, cx_portal + 1.75, -6.82, -6.65, 8.02, 8.30, col_det, mat=mats["limestone_trim"], bevel=0.01)

    # ==================================================================
    # 5. FAR OUTER SINGLE-STORY WINGS (|X| in [22.4, 26.8], Y in [-5.6, +12.0])
    # ==================================================================
    for sign, side in ((-1, "L"), (1, "R")):
        u_a, u_b = (22.4, 26.8) if sign > 0 else (-26.8, -22.4)
        cx_ext = sign * 24.60
        make_wall_with_openings(
            f"SideExt_FrontWall_{side}",
            axis="X",
            pos_const=-5.38,
            thickness=0.45,
            u_min=u_a,
            u_max=u_b,
            z_min=0.0,
            z_max=4.65,
            openings=[{"u0": cx_ext - 0.90, "u1": cx_ext + 0.90, "z0": 0.72, "z1": 3.55}],
            collection=col_main,
            mat=mats["limestone_ashlar"],
        )
        make_window_unit(f"Win_SideExt_Front_{side}", "X", cx_ext, -5.50, 0.72, 3.55, 1.80, col_main, mats["bronze_dark"], mats["glass_window"], mats["limestone_trim"], 2, 2)

        # Outer side wall running back to Y = +14.0 (wrapping around toward rear terrace garden)
        x_out = sign * 26.58
        make_wall_with_openings(
            f"SideExt_OuterWall_{side}",
            axis="Y",
            pos_const=x_out,
            thickness=0.45,
            u_min=-5.6,
            u_max=14.0,
            z_min=0.0,
            z_max=4.65,
            openings=[
                {"u0": -1.5, "u1": 0.5, "z0": 0.72, "z1": 3.55},
                {"u0": 5.5, "u1": 7.5, "z0": 0.72, "z1": 3.55},
            ],
            collection=col_main,
            mat=mats["limestone_ashlar"],
        )
        for idx, wy in enumerate((-0.5, 6.5)):
            make_window_unit(f"Win_SideExt_Side_{side}_{idx+1}", "Y", wy, sign * 26.70, 0.72, 3.55, 2.00, col_main, mats["bronze_dark"], mats["glass_window"], mats["limestone_trim"], 2, 2)

        # Flat stone roof deck + cornice + balustrade parapet on single-story wing
        xa_r, xb_r = (22.4, 26.8) if sign > 0 else (-26.8, -22.4)
        make_box(f"SideExt_RoofDeck_{side}", xa_r, xb_r, -5.6, 14.0, 4.35, 4.65, col_main, mat=mats["limestone_trim"], bevel=0.015)
        make_box(f"SideExt_Cornice_{side}", xa_r - (0.0 if sign > 0 else 0.18), xb_r + (0.18 if sign > 0 else 0.0), -5.78, 14.15, 4.48, 4.82, col_main, mat=mats["limestone_trim"], bevel=0.015)

    # ==================================================================
    # 6. CONTINUOUS FRONT CLASSICAL MOULDINGS (Plinth, Belt Courses, Cornices)
    # ==================================================================
    bm_mold = bmesh.new()
    bm_nero_base = bmesh.new()
    # Ground plinth, Nero Marquina marble kickplate, mid belt & top dentil entablature
    sections = [
        ("Center_L", -5.72, -1.85, -7.08, 9.65),
        ("Center_R", 1.85, 5.72, -7.08, 9.65),
        ("Conn_L", -12.88, -5.58, -5.88, 9.15),
        ("Conn_R", 5.58, 12.88, -5.88, 9.15),
        ("Outer_L", -22.52, -12.78, -6.78, 9.35),
        ("Outer_R", 12.78, 22.52, -6.78, 9.35),
    ]
    for sec_name, xa, xb, yf, z_top in sections:
        # Polished Nero Marquina marble base kickplate (Image 4 & 7 detail!)
        if "Outer" not in sec_name:
            add_box_to_bm(bm_nero_base, xa, xb, yf - 0.08, yf + 0.35, 0.0, 0.19)
            add_box_to_bm(bm_mold, xa, xb, yf - 0.06, yf + 0.35, 0.19, 0.38)
        else:
            # Skip arched side door span around ±19.35
            sign_s = -1 if xa < 0 else 1
            p_door = sign_s * 19.35
            for sa, sb in ((xa, p_door - 1.30), (p_door + 1.30, xb)):
                if sb > sa + 0.05:
                    add_box_to_bm(bm_nero_base, sa, sb, yf - 0.08, yf + 0.35, 0.0, 0.19)
                    add_box_to_bm(bm_mold, sa, sb, yf - 0.06, yf + 0.35, 0.19, 0.38)

        # Mid-floor classical belt course
        if "Center" not in sec_name:
            add_box_to_bm(bm_mold, xa, xb, yf - 0.12, yf + 0.35, 4.30, 4.68)
        # Stepped main roof cornice & carved dentil blocks
        add_box_to_bm(bm_mold, xa, xb, yf - 0.12, yf + 0.45, z_top - 0.52, z_top - 0.25)
        add_box_to_bm(bm_mold, xa - 0.15, xb + 0.15, yf - 0.30, yf + 0.45, z_top - 0.25, z_top)
        n_dent = max(2, int((xb - xa) / 0.34))
        for idn in range(n_dent):
            dx = xa + 0.17 + idn * ((xb - xa - 0.20) / max(1, n_dent - 1))
            add_box_to_bm(bm_mold, dx - 0.07, dx + 0.07, yf - 0.22, yf - 0.10, z_top - 0.36, z_top - 0.24)

    # Full-width cornice across Center top too
    add_box_to_bm(bm_mold, -1.90, 1.90, -7.20, -6.65, 9.13, 9.65)

    obj_mold = create_mesh_object("Front_Classical_Mouldings", bm_mold, col_main, mat=mats["limestone_trim"], smooth=False)
    add_bevel(obj_mold, width=0.012, segments=2)
    obj_nero = create_mesh_object("Front_NeroMarble_Plinth", bm_nero_base, col_main, mat=mats["marble_nero"], smooth=False)
    add_bevel(obj_nero, width=0.006, segments=2)

    return {
        "door_left": door_l,
        "door_right": door_r,
    }
