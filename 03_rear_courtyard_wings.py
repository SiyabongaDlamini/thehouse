"""Build the U-Shaped Rear Wings, Arched Colonnades, Promenade Terraces, Reflecting Pool, and Courtyard."""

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
    add_bevel,
)
from importlib import import_module


def make_balustrade_pier(bm, x, y, z0, w=0.88, h=1.18):
    """Add a classical limestone balustrade pier with vertical slot motif (Image 2, 6, 9, 10)."""
    hw = w * 0.5
    # Base plinth
    add_box_to_bm(bm, x - hw - 0.06, x + hw + 0.06, y - hw - 0.06, y + hw + 0.06, z0, z0 + 0.16)
    # Main shaft with recessed vertical slot panel on front/back/sides (4 outer blocks leaving slot recess)
    slot_w = 0.06
    add_box_to_bm(bm, x - hw, x - slot_w, y - hw, y + hw, z0 + 0.16, z0 + h - 0.16)
    add_box_to_bm(bm, x + slot_w, x + hw, y - hw, y + hw, z0 + 0.16, z0 + h - 0.16)
    add_box_to_bm(bm, x - slot_w, x + slot_w, y - hw + 0.05, y + hw - 0.05, z0 + 0.16, z0 + h - 0.16)
    # Top & bottom solid bands across slot
    add_box_to_bm(bm, x - hw, x + hw, y - hw, y + hw, z0 + 0.16, z0 + 0.36)
    add_box_to_bm(bm, x - hw, x + hw, y - hw, y + hw, z0 + h - 0.34, z0 + h - 0.16)
    # Cap cornice
    add_box_to_bm(bm, x - hw - 0.08, x + hw + 0.08, y - hw - 0.08, y + hw + 0.08, z0 + h - 0.16, z0 + h)


def make_fountain_plume(name, x, y, z_water, height, radius, collection, mat_foam):
    """Create a delicate multi-strand aerated vertical fountain spray jet + animated splash ring."""
    bm = bmesh.new()
    # Slender primary core plume + 6 arching side spray strands
    mat_core = Matrix.Translation((x, y, z_water + height * 0.5))
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        segments=14,
        radius1=radius * 0.35,
        radius2=radius * 0.85,
        depth=height,
        matrix=mat_core,
    )
    for k in range(6):
        ang = 2.0 * math.pi * (k / 6.0)
        dx = math.cos(ang) * radius * 1.15
        dy = math.sin(ang) * radius * 1.15
        h_s = height * (0.62 if k % 2 == 0 else 0.45)
        m_s = (
            Matrix.Translation((x + dx * 0.7, y + dy * 0.7, z_water + h_s * 0.5))
            @ Matrix.Rotation(0.08 * (1 if dx >= 0 else -1), 4, "Y")
            @ Matrix.Rotation(0.08 * (-1 if dy >= 0 else 1), 4, "X")
        )
        bmesh.ops.create_cone(
            bm,
            cap_ends=True,
            segments=10,
            radius1=radius * 0.22,
            radius2=radius * 0.65,
            depth=h_s,
            matrix=m_s,
        )
    # Water splash ring at pool surface
    mat_ring = Matrix.Translation((x, y, z_water + 0.02))
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        segments=20,
        radius1=radius * 3.5,
        radius2=radius * 1.8,
        depth=0.05,
        matrix=mat_ring,
    )
    obj = create_mesh_object(name, bm, collection, mat=mat_foam, smooth=True)
    # Subtle animated Z-bobbing on fountain spray
    drv = obj.driver_add("scale", 2).driver
    drv.expression = "0.90 + 0.12 * sin(frame * 0.38 + " + str(round(y, 1)) + ")"
    return obj


def make_sun_lounger(name, x, y, z, yaw_deg, collection, mats):
    """Create a tailored luxury outdoor sun lounger with teak frame, cream cushion, and backrest."""
    bm_wood = bmesh.new()
    bm_cush = bmesh.new()

    rot = Matrix.Rotation(math.radians(yaw_deg), 4, "Z")
    base_mat = Matrix.Translation((x, y, z)) @ rot

    # Teak frame legs & base
    for lx in (-0.34, 0.34):
        for ly in (-0.88, 0.88):
            m = base_mat @ Matrix.Translation((lx, ly, 0.14)) @ Matrix.Diagonal((0.06, 0.06, 0.28, 1.0))
            bmesh.ops.create_cube(bm_wood, size=1.0, matrix=m)
    m_base = base_mat @ Matrix.Translation((0.0, 0.0, 0.28)) @ Matrix.Diagonal((0.78, 1.98, 0.07, 1.0))
    bmesh.ops.create_cube(bm_wood, size=1.0, matrix=m_base)

    # Flat seat cushion
    m_c1 = base_mat @ Matrix.Translation((0.0, -0.30, 0.37)) @ Matrix.Diagonal((0.74, 1.30, 0.11, 1.0))
    bmesh.ops.create_cube(bm_cush, size=1.0, matrix=m_c1)
    # Angled backrest cushion
    m_c2 = (
        base_mat
        @ Matrix.Translation((0.0, 0.62, 0.52))
        @ Matrix.Rotation(math.radians(28), 4, "X")
        @ Matrix.Diagonal((0.74, 0.66, 0.11, 1.0))
    )
    bmesh.ops.create_cube(bm_cush, size=1.0, matrix=m_c2)
    # Bolster head pillow
    m_p = (
        base_mat
        @ Matrix.Translation((0.0, 0.80, 0.68))
        @ Matrix.Rotation(math.radians(28), 4, "X")
        @ Matrix.Diagonal((0.54, 0.20, 0.09, 1.0))
    )
    bmesh.ops.create_cube(bm_cush, size=1.0, matrix=m_p)

    o_w = create_mesh_object(f"{name}_Frame", bm_wood, collection, mat=mats["teak_deck"], smooth=False)
    o_c = create_mesh_object(f"{name}_Cushion", bm_cush, collection, mat=mats["linen_cream"], smooth=False)
    add_bevel(o_c, width=0.025, segments=2)
    return [o_w, o_c]


def make_bollard_lantern(name, x, y, z, collection, mats):
    """Build a warm glowing bronze-and-glass courtyard bollard lantern (Image 6 & 10)."""
    bm_m = bmesh.new()
    bm_g = bmesh.new()
    # Base & cap + 4 corner posts
    add_box_to_bm(bm_m, x - 0.16, x + 0.16, y - 0.16, y + 0.16, z, z + 0.14)
    add_box_to_bm(bm_m, x - 0.17, x + 0.17, y - 0.17, y + 0.17, z + 0.78, z + 0.88)
    for sx in (-1, 1):
        for sy in (-1, 1):
            px, py = x + sx * 0.13, y + sy * 0.13
            add_box_to_bm(bm_m, px - 0.02, px + 0.02, py - 0.02, py + 0.02, z + 0.14, z + 0.78)
    # Glowing core
    add_box_to_bm(bm_g, x - 0.11, x + 0.11, y - 0.11, y + 0.11, z + 0.16, z + 0.76)
    o_m = create_mesh_object(f"{name}_Metal", bm_m, collection, mat=mats["bronze_dark"], smooth=False)
    o_g = create_mesh_object(f"{name}_Glow", bm_g, collection, mat=mats["lantern_glow"], smooth=False)
    return [o_m, o_g]


def build_rear_courtyard_and_wings(mats):
    """Build the Rear Facade, U-Shaped Side Wings, Colonnade Terraces, Rear Bridge, and Reflecting Pool."""
    col_court = get_or_create_collection("02_Architecture_Courtyard")
    col_det = get_or_create_collection("05_Architectural_Details")
    col_land = get_or_create_collection("06_Landscape_Water")
    main_mod = import_module("02_main_building")

    # ==================================================================
    # 1. CENTRAL REAR PROJECTION & UPPER RECESSED WALL (X in [-5.6, +5.6])
    # ==================================================================
    # Lower Garden Level + Main Terrace Level projecting rear facade at Y = +9.3m
    rear_proj_ops = [
        # Lower Courtyard Level (Z = -3.8 to 0.0): Center Arched Portal + 2 flanking windows
        {"u0": -1.25, "u1": 1.25, "z0": -3.80, "z1": -0.25, "arch": True},
        {"u0": -4.60, "u1": -3.00, "z0": -3.45, "z1": -0.45},
        {"u0": 3.00, "u1": 4.60, "z0": -3.45, "z1": -0.45},
        # Main Terrace Level (Z = 0.0 to 4.55): Tripartite central + 2 flanking windows
        {"u0": -1.32, "u1": -0.64, "z0": 0.72, "z1": 3.62},
        {"u0": -0.34, "u1": 0.34, "z0": 0.72, "z1": 3.62},
        {"u0": 0.64, "u1": 1.32, "z0": 0.72, "z1": 3.62},
        {"u0": -4.60, "u1": -3.00, "z0": 0.72, "z1": 3.62},
        {"u0": 3.00, "u1": 4.60, "z0": 0.72, "z1": 3.62},
    ]
    make_wall_with_openings(
        "RearCenter_ProjectionWall",
        axis="X",
        pos_const=9.28,
        thickness=0.45,
        u_min=-5.6,
        u_max=5.6,
        z_min=-3.8,
        z_max=4.65,
        openings=rear_proj_ops,
        collection=col_court,
        mat=mats["limestone_ashlar"],
    )
    # Windows & arched garden door on Central Rear Projection
    make_window_unit("Door_RearGarden_Main", "X", 0.0, 9.38, -3.80, -0.25, 2.50, col_court, mats["bronze_dark"], mats["glass_window"], mats["limestone_trim"], 2, 3, is_arched=True, sill_depth=0.04)
    for sx in (-3.80, 3.80):
        make_window_unit(f"Win_RearProj_Low_{'L' if sx<0 else 'R'}", "X", sx, 9.38, -3.45, -0.45, 1.60, col_court, mats["bronze_dark"], mats["glass_window"], mats["limestone_trim"], 2, 3)
        make_window_unit(f"Win_RearProj_Mid_{'L' if sx<0 else 'R'}", "X", sx, 9.38, 0.72, 3.62, 1.60, col_court, mats["bronze_dark"], mats["glass_window"], mats["limestone_trim"], 2, 2)
    for idx, tx in enumerate((-0.98, 0.0, 0.98)):
        make_window_unit(f"Win_RearProj_Trip_{idx+1}", "X", tx, 9.38, 0.72, 3.62, 0.68, col_court, mats["bronze_dark"], mats["glass_window"], mats["limestone_trim"], 1, 2)
    # Twin courtyard lanterns flanking rear garden portal
    for sx, tag in ((-1.95, "L"), (1.95, "R")):
        main_mod.make_wall_lantern(f"Lantern_RearPortal_{tag}", sx, 9.75, -1.65, 1.10, col_det, mats["bronze_dark"], mats["lantern_glow"], hanging=False)

    # Side walls of Central Rear Projection (X = ±5.6, Y in [6.3, 9.5]) + Terrace roof slab (Z=4.4..4.7)
    for sign, side in ((-1, "L"), (1, "R")):
        make_box(f"RearProj_SideWall_{side}", sign * 5.6 - (0.45 if sign > 0 else 0.0), sign * 5.6 + (0.0 if sign > 0 else 0.45), 6.2, 9.5, -3.8, 4.65, col_court, mat=mats["limestone_ashlar"])
    make_box("RearProj_TerraceRoof", -5.75, 5.75, 6.2, 9.65, 4.35, 4.68, col_court, mat=mats["terrace_paver"], bevel=0.015)

    # Upper Balcony Balustrade around RearProj_TerraceRoof (Image 6 & 9)
    bm_ub = bmesh.new()
    for sx in (-5.45, 5.45):
        add_box_to_bm(bm_ub, sx - 0.16, sx + 0.16, 6.4, 9.55, 4.68, 5.55)
    add_box_to_bm(bm_ub, -5.55, 5.55, 9.38, 9.60, 4.68, 4.86)
    add_box_to_bm(bm_ub, -5.55, 5.55, 9.42, 9.56, 5.45, 5.52)
    for ix in range(25):
        bx = -5.2 + ix * 0.43
        add_box_to_bm(bm_ub, bx - 0.02, bx + 0.02, 9.45, 9.53, 4.86, 5.46)
    create_mesh_object("RearProj_BalconyRail", bm_ub, col_det, mat=mats["bronze_dark"], smooth=False)

    # Upper Story Central Rear Wall (recessed at Y = +6.3m, Z = 4.65 to 9.65m)
    rear_upper_ops = [
        {"u0": -1.75, "u1": 1.75, "z0": 4.75, "z1": 7.95},
        {"u0": -4.40, "u1": -2.90, "z0": 5.20, "z1": 7.95},
        {"u0": 2.90, "u1": 4.40, "z0": 5.20, "z1": 7.95},
    ]
    make_wall_with_openings(
        "RearCenter_UpperWall",
        axis="X",
        pos_const=6.30,
        thickness=0.45,
        u_min=-5.6,
        u_max=5.6,
        z_min=4.65,
        z_max=9.65,
        openings=rear_upper_ops,
        collection=col_court,
        mat=mats["limestone_ashlar"],
    )
    make_window_unit("Door_RearUpper_Center", "X", 0.0, 6.42, 4.75, 7.95, 3.50, col_court, mats["bronze_dark"], mats["glass_window"], mats["limestone_trim"], 4, 2)
    for sx, tag in ((-3.65, "L"), (3.65, "R")):
        make_window_unit(f"Win_RearUpper_{tag}", "X", sx, 6.42, 5.20, 7.95, 1.50, col_court, mats["bronze_dark"], mats["glass_window"], mats["limestone_trim"], 2, 2)

    # ==================================================================
    # 2. CONNECTOR REAR WALLS (|X| in [5.6, 12.8], Y = +6.3m)
    # ==================================================================
    for sign, side in ((-1, "L"), (1, "R")):
        u_a, u_b = (5.6, 12.8) if sign > 0 else (-12.8, -5.6)
        wx_in, wx_out = sign * 7.45, sign * 10.65
        conn_rear_ops = [
            {"u0": wx_in - 0.85, "u1": wx_in + 0.85, "z0": 0.72, "z1": 3.62},
            {"u0": wx_out - 0.85, "u1": wx_out + 0.85, "z0": 0.72, "z1": 3.62},
            {"u0": wx_in - 0.85, "u1": wx_in + 0.85, "z0": 5.20, "z1": 7.95},
            {"u0": wx_out - 0.85, "u1": wx_out + 0.85, "z0": 5.20, "z1": 7.95},
        ]
        make_wall_with_openings(
            f"Connector_RearWall_{side}",
            axis="X",
            pos_const=6.30,
            thickness=0.45,
            u_min=u_a,
            u_max=u_b,
            z_min=-3.8,
            z_max=9.15,
            openings=conn_rear_ops,
            collection=col_court,
            mat=mats["limestone_ashlar"],
        )
        for wx, tag in ((wx_in, "In"), (wx_out, "Out")):
            make_window_unit(f"Win_ConnRear_1F_{tag}_{side}", "X", wx, 6.42, 0.72, 3.62, 1.70, col_court, mats["bronze_dark"], mats["glass_window"], mats["limestone_trim"], 2, 2)
            make_window_unit(f"Win_ConnRear_2F_{tag}_{side}", "X", wx, 6.42, 5.20, 7.95, 1.70, col_court, mats["bronze_dark"], mats["glass_window"], mats["limestone_trim"], 2, 2)

    # ==================================================================
    # 3. LEFT & RIGHT REAR WINGS + ARCHED COLONNADES + UPPER TERRACES
    # ==================================================================
    bay_ys = (10.8, 15.0, 19.2, 23.4, 27.6)
    pier_ys = (12.9, 17.1, 21.3, 25.5, 29.7)

    for sign, side in ((-1, "L"), (1, "R")):
        # 3a. Outer Wing Wall (|X| = 22.18, Y in [-6.7, +31.0]) closing the entire side!
        outer_side_ops = []
        for idx, wy in enumerate((0.5, 7.5, 14.5, 20.5, 26.5)):
            outer_side_ops.append({"u0": wy - 0.90, "u1": wy + 0.90, "z0": 5.25, "z1": 7.95})
            if wy > 14.2:
                outer_side_ops.append({"u0": wy - 0.90, "u1": wy + 0.90, "z0": 0.75, "z1": 3.65})
        make_wall_with_openings(
            f"RearWing_OuterWall_{side}",
            axis="Y",
            pos_const=sign * 22.18,
            thickness=0.45,
            u_min=-6.7,
            u_max=31.0,
            z_min=-0.2,
            z_max=9.35,
            openings=outer_side_ops,
            collection=col_court,
            mat=mats["limestone_ashlar"],
        )
        for idx, wy in enumerate((0.5, 7.5, 14.5, 20.5, 26.5)):
            make_window_unit(f"Win_WingOuter_2F_{side}_{idx+1}", "Y", wy, sign * 22.30, 5.25, 7.95, 1.80, col_court, mats["bronze_dark"], mats["glass_window"], mats["limestone_trim"], 2, 2)
            if wy > 14.2:
                make_window_unit(f"Win_WingOuter_1F_{side}_{idx+1}", "Y", wy, sign * 22.30, 0.75, 3.65, 1.80, col_court, mats["bronze_dark"], mats["glass_window"], mats["limestone_trim"], 2, 2)

        # 3b. Courtyard Inner Wing Wall (|X| = 12.80, Y in [6.3, 31.0], Z in [-3.8, 4.65])
        inner_ops = []
        for by in bay_ys:
            # Lower Loggia French doors (Z = -3.8 to -0.65)
            inner_ops.append({"u0": by - 1.15, "u1": by + 1.15, "z0": -3.80, "z1": -0.65})
            # Main Terrace Level Courtyard Windows (Z = 0.72 to 3.65)
            inner_ops.append({"u0": by - 0.92, "u1": by + 0.92, "z0": 0.72, "z1": 3.65})
        make_wall_with_openings(
            f"RearWing_InnerWall_{side}",
            axis="Y",
            pos_const=sign * 12.80,
            thickness=0.45,
            u_min=6.3,
            u_max=31.0,
            z_min=-3.8,
            z_max=4.65,
            openings=inner_ops,
            collection=col_court,
            mat=mats["limestone_ashlar"],
        )
        for idx, by in enumerate(bay_ys):
            make_window_unit(f"Door_Loggia_Back_{side}_{idx+1}", "Y", by, sign * 12.70, -3.80, -0.65, 2.30, col_court, mats["bronze_dark"], mats["glass_window"], mats["limestone_trim"], 2, 2, sill_depth=0.04)
            make_window_unit(f"Win_WingCourt_1F_{side}_{idx+1}", "Y", by, sign * 12.70, 0.72, 3.65, 1.84, col_court, mats["bronze_dark"], mats["glass_window"], mats["limestone_trim"], 2, 2, eared_trim=True)

        # 3c. Upper Recessed Wing Story (|X| = 13.80 for Y in [6.3, 25.5], stepping out to |X|=12.80 for rear end pavilion Y in [25.5, 31.0])
        upper_ops_mid = [{"u0": by - 0.85, "u1": by + 0.85, "z0": 5.25, "z1": 8.05} for by in bay_ys[:4]]
        make_wall_with_openings(
            f"RearWing_UpperWall_{side}",
            axis="Y",
            pos_const=sign * 13.80,
            thickness=0.45,
            u_min=6.3,
            u_max=25.5,
            z_min=4.65,
            z_max=9.15,
            openings=upper_ops_mid,
            collection=col_court,
            mat=mats["limestone_ashlar"],
        )
        for idx, by in enumerate(bay_ys[:4]):
            make_window_unit(f"Win_WingCourt_2F_{side}_{idx+1}", "Y", by, sign * 13.70, 5.25, 8.05, 1.70, col_court, mats["bronze_dark"], mats["glass_window"], mats["limestone_trim"], 2, 2)

        # Step-back side corner return connecting Connector_RearWall (Y=6.3) to RearWing_UpperWall (|X|=13.8)
        x_sb0, x_sb1 = (12.6, 14.0) if sign > 0 else (-14.0, -12.6)
        make_box(f"RearWing_NorthStepReturn_{side}", x_sb0, x_sb1, 6.1, 6.6, 4.65, 9.35, col_court, mat=mats["limestone_ashlar"])
        # Rear Corner Pavilion (Y in [25.5, 31.0], |X| in [12.8, 22.4], Z = -0.2 to 9.35)
        make_box(f"RearPavilion_StepReturn_{side}", sign * 12.6, sign * 14.0 if sign > 0 else sign * 12.6, 25.3, 25.8, 4.65, 9.35, col_court, mat=mats["limestone_ashlar"])
        xa_p, xb_p = (12.6, 22.4) if sign > 0 else (-22.4, -12.6)
        cx_p = sign * 17.50
        # Rear end wall at Y = +31.0 facing rear garden/bridge (Image 2 & 9!)
        end_ops = [
            {"u0": cx_p - 1.55, "u1": cx_p + 1.55, "z0": 5.35, "z1": 7.95},
            {"u0": cx_p - 1.35, "u1": cx_p + 1.35, "z0": 0.72, "z1": 3.65},
        ]
        make_wall_with_openings(
            f"RearWing_EndWall_{side}",
            axis="X",
            pos_const=30.78,
            thickness=0.45,
            u_min=xa_p,
            u_max=xb_p,
            z_min=-0.2,
            z_max=9.35,
            openings=end_ops,
            collection=col_court,
            mat=mats["limestone_ashlar"],
        )
        make_window_unit(f"Win_RearEnd_2F_{side}", "X", cx_p, 30.88, 5.35, 7.95, 3.10, col_court, mats["bronze_dark"], mats["glass_window"], mats["limestone_trim"], 3, 2)
        make_window_unit(f"Win_RearEnd_1F_{side}", "X", cx_p, 30.88, 0.72, 3.65, 2.70, col_court, mats["bronze_dark"], mats["glass_window"], mats["limestone_trim"], 3, 2, eared_trim=True)

        # Upper Pavilion inner wall at Y in [25.5, 31.0], |X|=12.8
        make_wall_with_openings(
            f"RearPavilion_InnerUpper_{side}",
            axis="Y",
            pos_const=sign * 12.80,
            thickness=0.45,
            u_min=25.5,
            u_max=31.0,
            z_min=4.65,
            z_max=9.35,
            openings=[{"u0": 27.2, "u1": 29.2, "z0": 5.35, "z1": 8.05}],
            collection=col_court,
            mat=mats["limestone_ashlar"],
        )
        make_window_unit(f"Win_RearPav_Inner2F_{side}", "Y", 28.2, sign * 12.70, 5.35, 8.05, 2.00, col_court, mats["bronze_dark"], mats["glass_window"], mats["limestone_trim"], 2, 2)

        # Wing Floor Slabs (Main terrace floor Z=0.0, Upper deck Z=4.65)
        make_box(f"RearWing_Deck_Mid_{side}", xa_p, xb_p, -6.5, 31.0, 4.30, 4.65, col_court, mat=mats["limestone_trim"])
        make_box(f"RearWing_Floor_Base_{side}", xa_p, xb_p, -6.5, 31.0, -0.35, 0.0, col_court, mat=mats["terrace_paver"])

        # 3d. Lower Arched Colonnade Arcade (|X| = 9.55, Y in [9.3, 30.2], Z in [-3.8, 0.0])
        colonnade_ops = [{"u0": by - 1.35, "u1": by + 1.35, "z0": -3.80, "z1": -0.65, "arch": True} for by in bay_ys]
        make_wall_with_openings(
            f"Colonnade_Arcade_{side}",
            axis="Y",
            pos_const=sign * 9.55,
            thickness=0.58,
            u_min=8.8,
            u_max=30.5,
            z_min=-3.8,
            z_max=0.0,
            openings=colonnade_ops,
            collection=col_court,
            mat=mats["limestone_trim"],
        )
        # Loggia walkway floor (Z=-3.8) & Upper Promenade Terrace slab above loggia (|X| in [9.2, 12.8], Z=-0.32..0.0)
        xa_l, xb_l = (9.2, 12.8) if sign > 0 else (-12.8, -9.2)
        make_box(f"Loggia_Floor_{side}", xa_l, xb_l, 8.8, 30.6, -4.00, -3.80, col_court, mat=mats["terrace_paver"])
        make_box(f"Promenade_Slab_{side}", xa_l, xb_l, 8.8, 30.8, -0.32, 0.0, col_court, mat=mats["terrace_paver"])

        # 3e. Carved Limestone Piers, Glass Balustrades, Pilasters & Pier Sconces along Promenade
        bm_piers = bmesh.new()
        bm_rail_m = bmesh.new()
        bm_rail_g = bmesh.new()
        for idx_p, py in enumerate(pier_ys):
            make_balustrade_pier(bm_piers, sign * 9.55, py, 0.0, w=0.82, h=1.18)
            # Classical pilaster corbel down the arcade face
            add_box_to_bm(bm_piers, sign * 9.55 - 0.34, sign * 9.55 + 0.34, py - 0.32, py + 0.32, -3.80, -0.35)
            if idx_p < len(pier_ys) - 1:
                py_next = pier_ys[idx_p + 1]
                # Bronze rail + tempered glass between piers
                add_box_to_bm(bm_rail_m, sign * 9.55 - 0.04, sign * 9.55 + 0.04, py + 0.42, py_next - 0.42, 0.96, 1.03)
                add_box_to_bm(bm_rail_m, sign * 9.55 - 0.04, sign * 9.55 + 0.04, py + 0.42, py_next - 0.42, 0.14, 0.20)
                add_box_to_bm(bm_rail_g, sign * 9.55 - 0.015, sign * 9.55 + 0.015, py + 0.42, py_next - 0.42, 0.20, 0.96)
            # Wall lantern sconce on lower arcade piers (Image 6 & 10)
            if idx_p < 4:
                main_mod.make_wall_lantern(f"Lantern_Arcade_{side}_{idx_p+1}", sign * 9.18, py, -1.65, 0.72, col_det, mats["bronze_dark"], mats["lantern_glow"], hanging=False)

        obj_p = create_mesh_object(f"Promenade_Piers_{side}", bm_piers, col_court, mat=mats["limestone_trim"], smooth=False)
        add_bevel(obj_p, width=0.01, segments=2)
        create_mesh_object(f"Promenade_RailMetal_{side}", bm_rail_m, col_det, mat=mats["bronze_dark"], smooth=False)
        create_mesh_object(f"Promenade_RailGlass_{side}", bm_rail_g, col_det, mat=mats["glass_balustrade"], smooth=False)

        # Linear boxwood hedge planter running beside terrace wall (Image 10)
        make_box(f"Terrace_Hedge_{side}", sign * 12.15 - 0.35, sign * 12.15 + 0.35, 9.8, 25.4, 0.0, 0.65, col_land, mat=mats["boxwood"], bevel=0.08)

    # ==================================================================
    # 4. FAR REAR TRANSVERSE OVERLOOK BRIDGE & TWIN STAIRS (Y = +29.7 to +32.5)
    # ==================================================================
    # Retaining wall below bridge closing sunken courtyard at Y = +30.0
    make_box("Courtyard_SouthRetainingWall", -12.8, 12.8, 29.7, 30.6, -4.0, -0.32, col_court, mat=mats["limestone_trim"])
    # Bridge promenade deck at Z = 0.0
    make_box("RearBridge_Deck", -12.8, 12.8, 29.6, 33.4, -0.32, 0.0, col_court, mat=mats["terrace_paver"])

    # Bridge stone piers + panoramic glass & bronze balustrade (Image 2, 6, 9)
    bm_bp = bmesh.new()
    bm_bm = bmesh.new()
    bm_bg = bmesh.new()
    bridge_pier_xs = (-9.55, -6.20, 6.20, 9.55)
    for px in bridge_pier_xs:
        make_balustrade_pier(bm_bp, px, 29.95, 0.0, w=0.92, h=1.22)
    # Panoramic central glass span & flanking spans
    for xa, xb in ((-9.10, -6.65), (-5.75, 5.75), (6.65, 9.10)):
        add_box_to_bm(bm_bp, xa, xb, 29.65, 30.25, 0.0, 0.24)  # stone curb base
        add_box_to_bm(bm_bm, xa, xb, 29.91, 29.99, 0.98, 1.05)  # top rail
        add_box_to_bm(bm_bm, xa, xb, 29.91, 29.99, 0.24, 0.29)  # bottom rail
        add_box_to_bm(bm_bg, xa, xb, 29.935, 29.965, 0.29, 0.98)  # glass
        # Intermediate mullions along central span
        if xb - xa > 5.0:
            for mx in (-2.85, 0.0, 2.85):
                add_box_to_bm(bm_bm, mx - 0.03, mx + 0.03, 29.90, 30.00, 0.24, 1.05)

    obj_bp = create_mesh_object("RearBridge_Piers", bm_bp, col_court, mat=mats["limestone_trim"], smooth=False)
    add_bevel(obj_bp, width=0.012, segments=2)
    create_mesh_object("RearBridge_RailMetal", bm_bm, col_det, mat=mats["bronze_dark"], smooth=False)
    create_mesh_object("RearBridge_RailGlass", bm_bg, col_det, mat=mats["glass_balustrade"], smooth=False)

    # Rear Terrace Overlook Plaza behind bridge (Y = 33.4 to 42.0, Z = -0.15 to 0.0) + outer balustrade piers & lush hedges
    make_box("RearPlaza_Terrace", -22.4, 22.4, 31.0, 40.5, -0.25, 0.0, col_court, mat=mats["terrace_paver"])
    make_box("RearPlaza_BorderHedge_C", -13.5, 13.5, 39.2, 41.0, 0.0, 1.35, col_land, mat=mats["boxwood"], bevel=0.08)
    for sx in (-1, 1):
        make_box(f"RearPlaza_BorderHedge_{'L' if sx<0 else 'R'}", sx * 16.5 - 3.5, sx * 16.5 + 3.5, 37.5, 40.5, 0.0, 1.20, col_land, mat=mats["boxwood"], bevel=0.08)

    # ==================================================================
    # 5. SUNKEN COURTYARD FLOOR, STEPPED REFLECTING POOL & LOUNGE DECKS
    # ==================================================================
    z_court = -3.80
    # Courtyard stone floor built cleanly AROUND the cruciform pool basin so pool drops full depth to -4.35m!
    bm_cfloor = bmesh.new()
    add_box_to_bm(bm_cfloor, -12.8, 12.8, 6.2, 12.2, -4.20, z_court)    # North plaza
    add_box_to_bm(bm_cfloor, -12.8, 12.8, 27.6, 30.2, -4.20, z_court)   # South plaza
    add_box_to_bm(bm_cfloor, -12.8, -3.4, 12.2, 27.6, -4.20, z_court)   # West promenade
    add_box_to_bm(bm_cfloor, 3.4, 12.8, 12.2, 27.6, -4.20, z_court)     # East promenade
    add_box_to_bm(bm_cfloor, -3.4, -2.3, 14.8, 25.0, -4.20, z_court)    # West waist pocket
    add_box_to_bm(bm_cfloor, 2.3, 3.4, 14.8, 25.0, -4.20, z_court)      # East waist pocket
    create_mesh_object("Courtyard_StoneFloor", bm_cfloor, col_land, mat=mats["terrace_paver"], smooth=False)

    # Stepped Cruciform Pool Geometry (Y in [12.2, 27.6], central width X in [-3.4, 3.4], waist cutouts X in [-2.3, 2.3] for Y in [14.6, 25.2])
    # Pool stone coping border + dark blue mosaic interior
    bm_coping = bmesh.new()
    bm_basin = bmesh.new()
    # North/South end wide basins + Central long channel
    add_box_to_bm(bm_basin, -3.4, 3.4, 12.2, 14.8, -4.45, -4.30)
    add_box_to_bm(bm_basin, -2.3, 2.3, 14.8, 25.0, -4.45, -4.30)
    add_box_to_bm(bm_basin, -3.4, 3.4, 25.0, 27.6, -4.45, -4.30)
    create_mesh_object("CourtPool_Basin", bm_basin, col_land, mat=mats["pool_tile"], smooth=False)

    # Raised limestone pool perimeter coping walls (z from -4.35 up to z_court + 0.24 = -3.56)
    z_cope = z_court + 0.24
    # North & South end coping
    add_box_to_bm(bm_coping, -3.72, 3.72, 11.88, 12.24, -4.40, z_cope)
    add_box_to_bm(bm_coping, -3.72, 3.72, 27.56, 27.92, -4.40, z_cope)
    # Wide end side walls
    for sx in (-1, 1):
        add_box_to_bm(bm_coping, sx * 3.40 - (0.32 if sx < 0 else 0.0), sx * 3.40 + (0.0 if sx < 0 else 0.32), 12.20, 14.85, -4.40, z_cope)
        add_box_to_bm(bm_coping, sx * 3.40 - (0.32 if sx < 0 else 0.0), sx * 3.40 + (0.0 if sx < 0 else 0.32), 24.95, 27.60, -4.40, z_cope)
        # Step-in returns
        add_box_to_bm(bm_coping, sx * 2.28 if sx > 0 else -3.72, 3.72 if sx > 0 else -2.28, 14.55, 14.88, -4.40, z_cope)
        add_box_to_bm(bm_coping, sx * 2.28 if sx > 0 else -3.72, 3.72 if sx > 0 else -2.28, 24.92, 25.25, -4.40, z_cope)
        # Narrow mid-channel side walls
        add_box_to_bm(bm_coping, sx * 2.28 - (0.32 if sx < 0 else 0.0), sx * 2.28 + (0.0 if sx < 0 else 0.32), 14.80, 25.00, -4.40, z_cope)

    obj_cope = create_mesh_object("CourtPool_Coping", bm_coping, col_land, mat=mats["limestone_trim"], smooth=False)
    add_bevel(obj_cope, width=0.012, segments=2)

    # Shimmering animated pool water surface
    bm_water = bmesh.new()
    add_box_to_bm(bm_water, -3.45, 3.45, 12.15, 14.85, -3.70, -3.62)
    add_box_to_bm(bm_water, -2.35, 2.35, 14.80, 25.00, -3.70, -3.62)
    add_box_to_bm(bm_water, -3.45, 3.45, 24.95, 27.65, -3.70, -3.62)
    create_mesh_object("CourtPool_Water", bm_water, col_land, mat=mats["pool_water"], smooth=True)

    # 3 Tall Aerated Vertical Fountain Jets along Pool Axis (Image 6 & 11)
    for idx, (fy, fh) in enumerate(((13.6, 2.85), (19.9, 3.45), (26.2, 2.85))):
        make_fountain_plume(f"CourtFountain_Jet_{idx+1}", 0.0, fy, -3.62, fh, 0.14, col_land, mats["fountain_foam"])

    # Recessed Warm Teak Lounge Decks nestled into Pool Side Pockets + Loungers + Boxwoods + Bollard Lanterns
    for sign, side in ((-1, "L"), (1, "R")):
        # Teak deck along pool waist (|X| in [2.60, 5.20], Y in [14.85, 24.95], slightly elevated z=-3.72)
        xa_d, xb_d = (2.60, 5.25) if sign > 0 else (-5.25, -2.60)
        make_box(f"CourtTeak_Deck_{side}", xa_d, xb_d, 14.88, 24.92, z_court, z_court + 0.10, col_land, mat=mats["teak_deck"], bevel=0.008)

        # Two crisp manicured boxwood hedge borders wrapping pool corners (Image 6 & 10)
        for y_h0, y_h1, tag_h in ((12.0, 14.6, "N"), (25.2, 27.8, "S")):
            hx0, hx1 = (3.75, 5.45) if sign > 0 else (-5.45, -3.75)
            make_box(f"CourtBoxwood_{side}_{tag_h}", hx0, hx1, y_h0, y_h1, z_court, z_court + 0.72, col_land, mat=mats["boxwood"], bevel=0.10)

        # 2 Luxury Sun Loungers per side facing pool + glowing bollard lanterns
        yaw = 90.0 if sign > 0 else -90.0
        lx = sign * 3.85
        for idx_l, ly in enumerate((17.0, 22.8)):
            make_sun_lounger(f"CourtLounger_{side}_{idx_l+1}", lx, ly, z_court + 0.10, yaw, col_det, mats)
            make_bollard_lantern(f"CourtBollard_{side}_{idx_l+1}", sign * 5.05, ly - 1.55 if idx_l == 0 else ly + 1.55, z_court + 0.10, col_det, mats)

        # Conical topiary cypresses along the colonnade bays (Image 6 & 10)
        for idx_t, ty in enumerate((11.6, 15.6, 19.9, 24.2, 28.2)):
            tx = sign * 8.65
            # Dark bronze planter pot
            make_box(f"CourtUrn_{side}_{idx_t+1}", tx - 0.24, tx + 0.24, ty - 0.24, ty + 0.24, z_court, z_court + 0.45, col_det, mat=mats["bronze_dark"], bevel=0.02)
            # Conical cypress tree shrub
            bm_cyp = bmesh.new()
            m_c = Matrix.Translation((tx, ty, z_court + 1.15))
            bmesh.ops.create_cone(bm_cyp, cap_ends=True, segments=12, radius1=0.34, radius2=0.05, depth=1.45, matrix=m_c)
            create_mesh_object(f"CourtCypress_{side}_{idx_t+1}", bm_cyp, col_land, mat=mats["boxwood"], smooth=True)

    # Courtyard perimeter stepped stone cornice at Z = 0.0 along rear wings
    bm_rc = bmesh.new()
    for sign in (-1, 1):
        xa_w, xb_w = (12.55, 22.65) if sign > 0 else (-22.65, -12.55)
        add_box_to_bm(bm_rc, xa_w, xb_w, -6.85, 31.25, 9.05, 9.38)
        # Belt course at Z=4.4..4.68
        add_box_to_bm(bm_rc, xa_w, xb_w, 6.2, 31.15, 4.35, 4.68)
    obj_rc = create_mesh_object("RearWings_Cornices", bm_rc, col_court, mat=mats["limestone_trim"], smooth=False)
    add_bevel(obj_rc, width=0.012, segments=2)
