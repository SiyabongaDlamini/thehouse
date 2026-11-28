"""Build the Interior Sanctuary: Double-Height Main Hall, Fireside Private Lounge, and Wing Interiors."""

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
    add_bevel,
)


def make_tiered_chandelier(name, x, y, z_ceiling, drop, collection, mats):
    """Build a grand double-height tiered bronze & warm alabaster ring chandelier."""
    bm_metal = bmesh.new()
    bm_glow = bmesh.new()

    # Ceiling canopy + central suspension rod
    mat_can = Matrix.Translation((x, y, z_ceiling - 0.06))
    bmesh.ops.create_cone(bm_metal, cap_ends=True, segments=24, radius1=0.32, radius2=0.18, depth=0.12, matrix=mat_can)
    add_box_to_bm(bm_metal, x - 0.025, x + 0.025, y - 0.025, y + 0.025, z_ceiling - drop, z_ceiling)

    # Two suspended illuminated architectural rings (lower wide, upper tighter)
    for ring_z, ring_r, n_rods in ((z_ceiling - drop + 0.35, 1.35, 8), (z_ceiling - drop + 1.15, 0.85, 6)):
        segs = 36
        for i in range(segs):
            a0 = 2 * math.pi * (i / segs)
            a1 = 2 * math.pi * ((i + 1) / segs)
            am = 0.5 * (a0 + a1)
            seg_len = ring_r * (2 * math.pi / segs) * 1.1
            px = x + ring_r * math.cos(am)
            py = y + ring_r * math.sin(am)
            m_ring = Matrix.Translation((px, py, ring_z)) @ Matrix.Rotation(am, 4, "Z") @ Matrix.Diagonal((0.06, seg_len, 0.12, 1.0))
            bmesh.ops.create_cube(bm_metal, size=1.0, matrix=m_ring)
            # Glowing alabaster diffuser strip underneath ring
            m_g = Matrix.Translation((px, py, ring_z - 0.07)) @ Matrix.Rotation(am, 4, "Z") @ Matrix.Diagonal((0.045, seg_len, 0.04, 1.0))
            bmesh.ops.create_cube(bm_glow, size=1.0, matrix=m_g)

        # Diagonal suspension cables up to central hub
        hub_z = ring_z + 0.85
        for k in range(n_rods):
            a = 2 * math.pi * (k / n_rods)
            p0 = Vector((x + ring_r * math.cos(a), y + ring_r * math.sin(a), ring_z + 0.05))
            p1 = Vector((x, y, hub_z))
            mid = 0.5 * (p0 + p1)
            vec = p1 - p0
            rot = vec.to_track_quat("Z", "Y").to_matrix().to_4x4()
            m_cab = Matrix.Translation(mid) @ rot @ Matrix.Diagonal((0.015, 0.015, vec.length, 1.0))
            bmesh.ops.create_cube(bm_metal, size=1.0, matrix=m_cab)

    o_m = create_mesh_object(f"{name}_Metal", bm_metal, collection, mat=mats["brass_gold"], smooth=False)
    o_g = create_mesh_object(f"{name}_Glow", bm_glow, collection, mat=mats["lantern_glow"], smooth=False)
    return [o_m, o_g]


def make_club_armchair(name, x, y, z, yaw_deg, collection, mats):
    """Create a sculptural executive cognac-leather club armchair with tapered walnut legs, brass ferrules & rolled arms."""
    bm_leath = bmesh.new()
    bm_wood = bmesh.new()
    bm_brass = bmesh.new()
    rot = Matrix.Rotation(math.radians(yaw_deg), 4, "Z")
    base = Matrix.Translation((x, y, z)) @ rot

    # Tapered walnut legs + antique brass foot ferrules
    for lx in (-0.34, 0.34):
        for ly in (-0.33, 0.33):
            splay = Matrix.Rotation(math.radians(-4 if ly < 0 else 6), 4, "X")
            m_leg = base @ Matrix.Translation((lx, ly, 0.13)) @ splay
            bmesh.ops.create_cone(bm_wood, cap_ends=True, segments=10, radius1=0.020, radius2=0.032, depth=0.22, matrix=m_leg)
            m_fer = base @ Matrix.Translation((lx, ly, 0.025)) @ splay
            bmesh.ops.create_cone(bm_brass, cap_ends=True, segments=10, radius1=0.019, radius2=0.022, depth=0.05, matrix=m_fer)

    # Walnut lower apron frame
    bmesh.ops.create_cube(bm_wood, size=1.0, matrix=base @ Matrix.Translation((0.0, 0.0, 0.22)) @ Matrix.Diagonal((0.76, 0.74, 0.06, 1.0)))

    # Sculpted curved seat cushion + plush lumbar cushion
    bmesh.ops.create_cube(bm_leath, size=1.0, matrix=base @ Matrix.Translation((0.0, -0.02, 0.33)) @ Matrix.Diagonal((0.62, 0.66, 0.18, 1.0)))
    # Curved backrest shell + inner plush back cushion
    bmesh.ops.create_cube(bm_leath, size=1.0, matrix=base @ Matrix.Translation((0.0, 0.31, 0.60)) @ Matrix.Rotation(math.radians(-12), 4, "X") @ Matrix.Diagonal((0.76, 0.14, 0.56, 1.0)))
    bmesh.ops.create_cube(bm_leath, size=1.0, matrix=base @ Matrix.Translation((0.0, 0.21, 0.55)) @ Matrix.Rotation(math.radians(-14), 4, "X") @ Matrix.Diagonal((0.58, 0.13, 0.40, 1.0)))
    # Rolled curved club armrests (cylindrical top bolsters over tapered panels)
    for sx in (-0.35, 0.35):
        bmesh.ops.create_cube(bm_leath, size=1.0, matrix=base @ Matrix.Translation((sx, 0.02, 0.44)) @ Matrix.Diagonal((0.12, 0.68, 0.28, 1.0)))
        m_roll = base @ Matrix.Translation((sx, 0.02, 0.58)) @ Matrix.Rotation(math.radians(90), 4, "X")
        bmesh.ops.create_cone(bm_leath, cap_ends=True, segments=12, radius1=0.072, radius2=0.072, depth=0.70, matrix=m_roll)

    o_w = create_mesh_object(f"{name}_Wood", bm_wood, collection, mat=mats["walnut_wood"], smooth=True)
    o_b = create_mesh_object(f"{name}_Brass", bm_brass, collection, mat=mats["brass_gold"], smooth=True)
    o_l = create_mesh_object(f"{name}_Leather", bm_leath, collection, mat=mats["cognac_leather"], smooth=True)
    add_bevel(o_l, width=0.04, segments=2)
    return [o_w, o_b, o_l]


def make_lounge_sofa(name, x, y, z, yaw_deg, collection, mats):
    """Create a tailored executive cream-linen & walnut 3-seat sofa with bolster pillows & brass legs."""
    bm_fab = bmesh.new()
    bm_wood = bmesh.new()
    bm_brass = bmesh.new()
    rot = Matrix.Rotation(math.radians(yaw_deg), 4, "Z")
    base = Matrix.Translation((x, y, z)) @ rot

    # Walnut architectural plinth + tapered brass feet
    bmesh.ops.create_cube(bm_wood, size=1.0, matrix=base @ Matrix.Translation((0.0, 0.0, 0.14)) @ Matrix.Diagonal((2.32, 0.90, 0.10, 1.0)))
    for lx in (-1.04, 0.0, 1.04):
        for ly in (-0.36, 0.36):
            bmesh.ops.create_cone(bm_brass, cap_ends=True, segments=10, radius1=0.018, radius2=0.026, depth=0.10, matrix=base @ Matrix.Translation((lx, ly, 0.05)))
    # 3 plush tailored seat cushions + 3 back pillows
    for sx in (-0.70, 0.0, 0.70):
        bmesh.ops.create_cube(bm_fab, size=1.0, matrix=base @ Matrix.Translation((sx, -0.05, 0.30)) @ Matrix.Diagonal((0.68, 0.76, 0.21, 1.0)))
        bmesh.ops.create_cube(bm_fab, size=1.0, matrix=base @ Matrix.Translation((sx, 0.25, 0.56)) @ Matrix.Rotation(math.radians(-10), 4, "X") @ Matrix.Diagonal((0.66, 0.18, 0.42, 1.0)))
    # Outer back & sculptural rolled arms
    bmesh.ops.create_cube(bm_fab, size=1.0, matrix=base @ Matrix.Translation((0.0, 0.38, 0.54)) @ Matrix.Diagonal((2.32, 0.16, 0.54, 1.0)))
    for sx in (-1.08, 1.08):
        bmesh.ops.create_cube(bm_fab, size=1.0, matrix=base @ Matrix.Translation((sx, 0.0, 0.42)) @ Matrix.Diagonal((0.16, 0.88, 0.38, 1.0)))
        m_arm = base @ Matrix.Translation((sx, 0.0, 0.60)) @ Matrix.Rotation(math.radians(90), 4, "X")
        bmesh.ops.create_cone(bm_fab, cap_ends=True, segments=12, radius1=0.085, radius2=0.085, depth=0.88, matrix=m_arm)

    o_w = create_mesh_object(f"{name}_Base", bm_wood, collection, mat=mats["walnut_wood"], smooth=False)
    o_b = create_mesh_object(f"{name}_Brass", bm_brass, collection, mat=mats["brass_gold"], smooth=True)
    o_f = create_mesh_object(f"{name}_Fabric", bm_fab, collection, mat=mats["linen_cream"], smooth=True)
    add_bevel(o_f, width=0.038, segments=2)
    return [o_w, o_b, o_f]


def build_interior_sanctuary(mats):
    """Build the Main Hall, Fireside Private Lounge, Mezzanine Gallery, and Wing Backdrop Interiors."""
    col_int = get_or_create_collection("04_Interior_Sanctuary")

    # ==================================================================
    # 1. CENTRAL PAVILION FLOORS, WALLS & DOUBLE-HEIGHT MAIN HALL
    # ==================================================================
    # Main ground floor slab (X in [-5.6, +5.6], Y in [-7.35, +9.3], Z = -0.25 to 0.0)
    make_box("Interior_MainFloor_Marble", -5.6, 5.6, -7.35, 9.3, -0.25, 0.0, col_int, mat=mats["marble_cream"], bevel=0.005)
    # Nero Marquina perimeter geometric floor inlay strips in Main Hall
    bm_inlay = bmesh.new()
    for xa, xb, ya, yb in (
        (-3.6, 3.6, -5.8, -5.55),
        (-3.6, 3.6, 1.0, 1.25),
        (-3.6, -3.35, -5.8, 1.25),
        (3.35, 3.6, -5.8, 1.25),
    ):
        add_box_to_bm(bm_inlay, xa, xb, ya, yb, -0.005, 0.004)
    create_mesh_object("MainHall_MarbleInlay", bm_inlay, col_int, mat=mats["marble_nero"], smooth=False)

    # Interior Side Walls of Central Atrium with GRAND ARCHED PORTALS into East Investor Room & West Innovation Suite!
    for sign, side in ((-1, "L"), (1, "R")):
        xw = sign * 5.35
        make_wall_with_openings(
            f"Interior_AtriumWall_Low_{side}",
            axis="Y",
            pos_const=xw,
            thickness=0.36,
            u_min=-6.8,
            u_max=9.3,
            z_min=0.0,
            z_max=4.65,
            openings=[{"u0": -3.50, "u1": -0.90, "z0": 0.0, "z1": 3.65, "arch": True}],
            collection=col_int,
            mat=mats["limestone_trim"],
            bevel=0.01,
        )
        make_box(f"Interior_AtriumWall_High_{side}", xw - 0.18, xw + 0.18, -6.8, 6.4, 4.65, 9.25, col_int, mat=mats["limestone_trim"])
        # Classical interior pilasters dividing bays
        bm_pil = bmesh.new()
        for py in (-5.8, -4.0, -0.4, 1.2, 5.2):
            add_box_to_bm(bm_pil, xw - sign * 0.30, xw + sign * 0.10, py - 0.24, py + 0.24, 0.0, 8.85)
        add_box_to_bm(bm_pil, xw - sign * 0.30, xw + sign * 0.10, 8.32, 8.88, 0.0, 4.30)
        obj_p = create_mesh_object(f"Interior_Pilasters_{side}", bm_pil, col_int, mat=mats["limestone_trim"], smooth=False)
        add_bevel(obj_p, width=0.01, segments=2)

    # Central Brass Compass Medallion in Main Hall Marble Floor (X=0, Y=-2.2)
    bm_med = bmesh.new()
    bmesh.ops.create_cone(bm_med, cap_ends=True, segments=32, radius1=1.45, radius2=1.45, depth=0.008, matrix=Matrix.Translation((0.0, -2.2, 0.004)))
    create_mesh_object("MainHall_FloorMedallion_Nero", bm_med, col_int, mat=mats["marble_nero"], smooth=True)
    bm_med_b = bmesh.new()
    bmesh.ops.create_cone(bm_med_b, cap_ends=True, segments=32, radius1=1.08, radius2=1.08, depth=0.010, matrix=Matrix.Translation((0.0, -2.2, 0.005)))
    create_mesh_object("MainHall_FloorMedallion_Brass", bm_med_b, col_int, mat=mats["brass_gold"], smooth=True)
    bm_med_c = bmesh.new()
    bmesh.ops.create_cone(bm_med_c, cap_ends=True, segments=32, radius1=0.98, radius2=0.98, depth=0.012, matrix=Matrix.Translation((0.0, -2.2, 0.006)))
    create_mesh_object("MainHall_FloorMedallion_Center", bm_med_c, col_int, mat=mats["marble_cream"], smooth=True)

    # Lower Garden Gallery Interior behind Door_RearGarden_Main (Z = -3.8 to 0.0, Y in [4.5, 9.3])
    make_box("LowerGallery_Floor", -5.6, 5.6, 4.5, 9.3, -4.0, -3.80, col_int, mat=mats["marble_cream"])
    make_box("LowerGallery_BackWall", -5.6, 5.6, 4.4, 4.7, -3.80, 0.0, col_int, mat=mats["limestone_trim"])
    for sign, side in ((-1, "L"), (1, "R")):
        xw = sign * 5.35
        make_box(f"LowerGallery_SideWall_{side}", xw - 0.18, xw + 0.18, 4.5, 9.3, -3.80, 0.0, col_int, mat=mats["limestone_trim"])

    # Double-Height Main Hall Coffered Ceiling (Y in [-6.8, +1.5], Z = 8.75 to 9.25)
    make_box("MainHall_Ceiling", -5.6, 5.6, -6.8, 1.5, 8.75, 9.25, col_int, mat=mats["limestone_trim"])
    # Coffered beams across ceiling
    bm_cof = bmesh.new()
    for cy in (-5.2, -2.4, 0.4):
        add_box_to_bm(bm_cof, -5.4, 5.4, cy - 0.20, cy + 0.20, 8.48, 8.78)
    for cx in (-3.2, 3.2):
        add_box_to_bm(bm_cof, cx - 0.20, cx + 0.20, -6.8, 1.5, 8.48, 8.78)
    create_mesh_object("MainHall_CeilingCoffers", bm_cof, col_int, mat=mats["limestone_trim"], smooth=False)

    # Grand Mezzanine Side Galleries (|X| in [3.4, 5.4], Y in [-6.6, +1.5], Z = 4.45m) + Bronze Balustrades
    for sign, side in ((-1, "L"), (1, "R")):
        xa, xb = (3.4, 5.4) if sign > 0 else (-5.4, -3.4)
        make_box(f"MainHall_MezzanineSlab_{side}", xa, xb, -6.6, 1.5, 4.25, 4.55, col_int, mat=mats["limestone_trim"], bevel=0.01)
        # Mezzanine bronze & brass balustrade along |X| = 3.45
        bx = sign * 3.45
        bm_mb = bmesh.new()
        add_box_to_bm(bm_mb, bx - 0.04, bx + 0.04, -6.5, 1.4, 5.38, 5.46)
        add_box_to_bm(bm_mb, bx - 0.03, bx + 0.03, -6.5, 1.4, 4.55, 4.62)
        for iy in range(18):
            py = -6.3 + iy * 0.44
            add_box_to_bm(bm_mb, bx - 0.018, bx + 0.018, py - 0.018, py + 0.018, 4.60, 5.40)
        create_mesh_object(f"MainHall_MezzRail_{side}", bm_mb, col_int, mat=mats["bronze_dark"], smooth=False)

    # Grand Tiered Chandelier hanging in Main Hall center (X=0, Y=-2.5, Z_ceiling=8.75)
    make_tiered_chandelier("Chandelier_MainHall", 0.0, -2.5, 8.75, 3.35, col_int, mats)

    # ==================================================================
    # 2. THE PRIVATE LOUNGE (Y in [+1.5, +9.1], Ground Level Z = 0.0 to 4.35)
    # ==================================================================
    # Framed monumental portal piers separating Main Hall from Private Lounge (Y = 1.5m)
    for sign, side in ((-1, "L"), (1, "R")):
        xa, xb = (2.6, 5.4) if sign > 0 else (-5.4, -2.6)
        make_box(f"Lounge_ThresholdPier_{side}", xa, xb, 1.25, 1.75, 0.0, 4.45, col_int, mat=mats["limestone_trim"], bevel=0.012)
    # Lintel + Upper Rear Gallery Floor Slab above Private Lounge (Z = 4.30 to 4.65, Y in [1.5, 9.2])
    make_box("Lounge_Ceiling_UpperGalleryFloor", -5.6, 5.6, 1.25, 9.2, 4.30, 4.65, col_int, mat=mats["marble_cream"], bevel=0.01)
    # Brushed brass & walnut architectural fascia band along gallery edge (Y = 1.24)
    make_box("Lounge_GalleryFascia_Walnut", -3.45, 3.45, 1.21, 1.26, 4.28, 4.66, col_int, mat=mats["walnut_wood"], bevel=0.008)
    make_box("Lounge_GalleryFascia_Brass", -3.45, 3.45, 1.19, 1.22, 4.44, 4.50, col_int, mat=mats["brass_gold"])
    # Dark Walnut Coffered Ceiling Underside in Private Lounge (Z = 4.18 to 4.30)
    make_box("Lounge_WalnutCeiling", -5.3, 5.3, 1.5, 9.1, 4.18, 4.30, col_int, mat=mats["walnut_wood"])

    # Walnut Wood Wall Wainscot Paneling & Built-In Shelving on Right Lounge Wall (X = +5.15m)
    make_box("Lounge_WalnutWall_R", 5.05, 5.25, 2.0, 8.6, 0.0, 4.18, col_int, mat=mats["walnut_wood"])
    bm_shelf = bmesh.new()
    for sz in (0.9, 1.65, 2.40, 3.15):
        add_box_to_bm(bm_shelf, 4.68, 5.08, 3.2, 7.6, sz, sz + 0.05)
    for sy in (3.2, 4.6, 6.2, 7.6):
        add_box_to_bm(bm_shelf, 4.68, 5.08, sy - 0.03, sy + 0.03, 0.0, 3.55)
    create_mesh_object("Lounge_LibraryShelves", bm_shelf, col_int, mat=mats["walnut_wood"], smooth=False)

    # Woven Wool Rug & Low Travertine Coffee Table (X=0, Y=5.4)
    make_box("Lounge_AreaRug", -2.9, 2.9, 2.9, 7.8, 0.0, 0.025, col_int, mat=mats["wool_rug"], bevel=0.01)
    make_box("Lounge_CoffeeTable_Top", -0.85, 0.85, 4.75, 6.05, 0.36, 0.43, col_int, mat=mats["limestone_trim"], bevel=0.012)
    make_box("Lounge_CoffeeTable_Base", -0.55, 0.55, 5.00, 5.80, 0.025, 0.36, col_int, mat=mats["bronze_dark"])

    # Sculpted Limestone Fireplace on Left Lounge Wall (X = -5.15, Y = 5.4)
    bm_fp = bmesh.new()
    add_box_to_bm(bm_fp, -5.25, -4.35, 3.85, 6.95, 0.0, 0.22)        # Hearth slab
    add_box_to_bm(bm_fp, -5.25, -4.58, 4.10, 4.65, 0.22, 1.65)       # Left jamb
    add_box_to_bm(bm_fp, -5.25, -4.58, 6.15, 6.70, 0.22, 1.65)       # Right jamb
    add_box_to_bm(bm_fp, -5.25, -4.48, 4.00, 6.80, 1.65, 1.95)       # Mantel shelf
    add_box_to_bm(bm_fp, -5.25, -4.75, 4.30, 6.50, 1.95, 4.20)       # Chimney breast
    obj_fp = create_mesh_object("Lounge_Fireplace", bm_fp, col_int, mat=mats["limestone_trim"], smooth=False)
    add_bevel(obj_fp, width=0.012, segments=2)

    # Firebox Dark Matte Cast-Iron Back + Forged Iron Grate + Charred Split Logs + Warm Ember Bed
    make_box("Lounge_Firebox", -5.22, -4.95, 4.65, 6.15, 0.22, 1.55, col_int, mat=mats["bronze_dark"])
    bm_grate = bmesh.new()
    for gy in (4.92, 5.16, 5.40, 5.64, 5.88):
        add_box_to_bm(bm_grate, -4.92, -4.56, gy - 0.015, gy + 0.015, 0.28, 0.31)
    for gx in (-4.88, -4.60):
        add_box_to_bm(bm_grate, gx - 0.018, gx + 0.018, 4.88, 5.92, 0.22, 0.30)
    create_mesh_object("Lounge_FireGrate", bm_grate, col_int, mat=mats["bronze_dark"], smooth=False)
    bm_logs = bmesh.new()
    for fy, fz, ang_z in ((5.08, 0.38, 0.24), (5.40, 0.37, -0.15), (5.70, 0.38, 0.32), (5.26, 0.48, -0.42), (5.52, 0.47, 0.38)):
        m_log = Matrix.Translation((-4.76, fy, fz)) @ Matrix.Rotation(ang_z, 4, "Z") @ Matrix.Rotation(math.radians(90), 4, "X")
        bmesh.ops.create_cone(bm_logs, cap_ends=True, segments=12, radius1=0.075, radius2=0.055, depth=0.68, matrix=m_log)
    create_mesh_object("Lounge_FireLogs", bm_logs, col_int, mat=mats["tree_bark"], smooth=True)

    bm_fire = bmesh.new()
    for fy in (5.05, 5.28, 5.42, 5.62, 5.75):
        m_em = Matrix.Translation((-4.82, fy, 0.28)) @ Matrix.Diagonal((0.18, 0.16, 0.08, 1.0))
        bmesh.ops.create_icosphere(bm_fire, subdivisions=2, radius=0.8, matrix=m_em)
    create_mesh_object("Lounge_FireEmbers", bm_fire, col_int, mat=mats["fire_ember"], smooth=True)

    # Coffee Table Brass Tray + Sculptural Architectural Art Above Mantel + Books on Walnut Shelves
    make_box("Lounge_ArtFrame", -4.74, -4.64, 4.72, 6.08, 2.25, 3.45, col_int, mat=mats["bronze_dark"], bevel=0.01)
    make_box("Lounge_ArtCanvas", -4.66, -4.60, 4.82, 5.98, 2.35, 3.35, col_int, mat=mats["interior_charcoal"])
    make_box("Lounge_ArtAccent", -4.62, -4.58, 5.15, 5.65, 2.60, 3.12, col_int, mat=mats["brass_gold"])
    make_box("Lounge_TableTray", -0.35, 0.35, 5.05, 5.75, 0.43, 0.46, col_int, mat=mats["brass_gold"], bevel=0.005)
    make_box("Lounge_TableBook", -0.22, 0.18, 5.18, 5.56, 0.46, 0.51, col_int, mat=mats["walnut_wood"], bevel=0.005)
    # Book clusters on walnut shelves
    bm_books = bmesh.new()
    for sz in (0.95, 1.70, 2.45):
        for sy in (3.55, 4.95, 6.55):
            add_box_to_bm(bm_books, 4.75, 5.02, sy, sy + 0.55, sz, sz + 0.32)
    create_mesh_object("Lounge_ShelfBooks", bm_books, col_int, mat=mats["cognac_leather"], smooth=False)

    # Fireside Seating (2 Cognac Leather Armchairs + Cream Linen Sofa + Brass Floor Lamps + Side Tables)
    make_club_armchair("Lounge_Chair_1", -2.35, 3.85, 0.025, 150.0, col_int, mats)
    make_club_armchair("Lounge_Chair_2", -2.35, 6.95, 0.025, 30.0, col_int, mats)
    make_lounge_sofa("Lounge_Sofa_Main", 2.25, 5.40, 0.025, -90.0, col_int, mats)

    # Twin Architectural Brass & Warm Linen Floor Lamps flanking the Lounge Sofa
    for idx_fl, ly in enumerate((3.75, 7.05)):
        bm_fl = bmesh.new()
        bmesh.ops.create_cone(bm_fl, cap_ends=True, segments=16, radius1=0.22, radius2=0.20, depth=0.04, matrix=Matrix.Translation((2.55, ly, 0.04)))
        bmesh.ops.create_cone(bm_fl, cap_ends=True, segments=10, radius1=0.018, radius2=0.016, depth=1.55, matrix=Matrix.Translation((2.55, ly, 0.80)))
        create_mesh_object(f"Lounge_FloorLamp_Base_{idx_fl+1}", bm_fl, col_int, mat=mats["brass_gold"], smooth=True)
        bm_sh = bmesh.new()
        bmesh.ops.create_cone(bm_sh, cap_ends=True, segments=18, radius1=0.26, radius2=0.18, depth=0.38, matrix=Matrix.Translation((2.55, ly, 1.62)))
        create_mesh_object(f"Lounge_FloorLamp_Shade_{idx_fl+1}", bm_sh, col_int, mat=mats["lantern_glow"], smooth=True)

    # ==================================================================
    # 3. UPPER REAR GALLERY OVERLOOK (Z = 4.65 to 9.25, Y in [1.5, 6.3])
    # ==================================================================
    # Gallery railing looking back down into Main Hall at Y = 1.55
    bm_gr = bmesh.new()
    add_box_to_bm(bm_gr, -3.45, 3.45, 1.48, 1.56, 5.42, 5.50)
    add_box_to_bm(bm_gr, -3.45, 3.45, 1.48, 1.56, 4.65, 4.72)
    for ix in range(17):
        px = -3.3 + ix * 0.41
        add_box_to_bm(bm_gr, px - 0.018, px + 0.018, 1.50, 1.54, 4.70, 5.44)
    create_mesh_object("UpperGallery_Rail", bm_gr, col_int, mat=mats["bronze_dark"], smooth=False)

    # Upper Gallery Ceiling (Y in [1.5, 6.5], Z = 8.75)
    make_box("UpperGallery_Ceiling", -5.6, 5.6, 1.5, 6.5, 8.75, 9.25, col_int, mat=mats["limestone_trim"])

    # Note: Ensure Door_RearUpper_Center glass pane doesn't block camera exit at Y=6.42, Z=4.75..7.95:
    # We replace or open the center glass door panel by hiding/removing the middle pane of Door_RearUpper_Center_Glass
    # (Done cleanly in animation/camera script or we cut an open walkthrough portal right here!).
    if "Door_RearUpper_Center_Glass" in bpy.data.objects:
        # Remove center glass pane so camera flies cleanly through open terrace doors!
        bpy.data.objects.remove(bpy.data.objects["Door_RearUpper_Center_Glass"], do_unlink=True)
    if "Door_RearUpper_Center_Frame" in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects["Door_RearUpper_Center_Frame"], do_unlink=True)
    # Build two open bronze French doors swung wide open inward/outward flanking X = ±1.70
    for side, sx in (("L", -1), ("R", 1)):
        pivot_x = sx * 1.72
        ang = sx * math.radians(78)
        rot = Matrix.Rotation(ang, 4, "Z")
        base_m = Matrix.Translation((pivot_x, 6.42, 4.65)) @ rot
        bm_df = bmesh.new()
        dx = -sx * 0.78
        bmesh.ops.create_cube(bm_df, size=1.0, matrix=base_m @ Matrix.Translation((dx, 0.0, 1.62)) @ Matrix.Diagonal((1.56, 0.06, 3.20, 1.0)))
        o_f = create_mesh_object(f"UpperBalcony_OpenDoor_{side}", bm_df, col_int, mat=mats["bronze_dark"], smooth=False)
        # Add clean cutout look via thin glass center inset? Actually solid bronze frame + glass strip:
        bpy.data.objects.remove(o_f, do_unlink=True)
        bm_df2 = bmesh.new()
        for ox, sx_w in ((0.0, 0.10), (-sx * 1.46, 0.10)):
            bmesh.ops.create_cube(bm_df2, size=1.0, matrix=base_m @ Matrix.Translation((ox - sx * 0.05, 0.0, 1.62)) @ Matrix.Diagonal((sx_w, 0.07, 3.22, 1.0)))
        for oz, sz_h in ((0.10, 0.18), (3.14, 0.14), (1.60, 0.06)):
            bmesh.ops.create_cube(bm_df2, size=1.0, matrix=base_m @ Matrix.Translation((-sx * 0.78, 0.0, oz)) @ Matrix.Diagonal((1.54, 0.07, sz_h, 1.0)))
        create_mesh_object(f"UpperBalcony_OpenDoorFrame_{side}", bm_df2, col_int, mat=mats["bronze_dark"], smooth=False)
        bm_dg2 = bmesh.new()
        bmesh.ops.create_cube(bm_dg2, size=1.0, matrix=base_m @ Matrix.Translation((-sx * 0.78, 0.0, 1.62)) @ Matrix.Diagonal((1.36, 0.018, 2.86, 1.0)))
        create_mesh_object(f"UpperBalcony_OpenDoorGlass_{side}", bm_dg2, col_int, mat=mats["glass_window"], smooth=False)

    # ==================================================================
    # 4. EAST WING: THE INVESTOR ROOM (X in [+5.6, +12.6], Y in [-5.4, +6.1], Z=0..4.3)
    #    WEST WING: THE INNOVATION & COLLABORATION SUITE (X in [-12.6, -5.6], Y in [-5.4, +6.1])
    # ==================================================================
    for sign, side in ((-1, "L"), (1, "R")):
        xa_c, xb_c = (5.5, 12.8) if sign > 0 else (-12.8, -5.5)
        make_box(f"WingConn_Floor_{side}", xa_c, xb_c, -5.6, 6.2, -0.25, 0.0, col_int, mat=mats["marble_cream"])
        make_box(f"WingConn_MidFloor_{side}", xa_c, xb_c, -5.6, 6.2, 4.28, 4.60, col_int, mat=mats["walnut_wood"])
        make_box(f"WingConn_Ceiling_{side}", xa_c, xb_c, -5.6, 6.2, 8.80, 9.10, col_int, mat=mats["limestone_trim"])
        # Keep 2F shadow partition ONLY on upper story (Z=4.6..9.0) so Ground Floor rooms are 100% open & walkable!
        make_box(f"WingConn_UpperPartition_{side}", xa_c, xb_c, -1.6, -1.2, 4.60, 9.0, col_int, mat=mats["interior_charcoal"])
        # Clean inner end wall enclosing each connector suite at |X| = 12.6
        make_box(f"WingSuite_OuterWall_{side}", sign * 12.65 - 0.16, sign * 12.65 + 0.16, -5.6, 6.2, 0.0, 4.30, col_int, mat=mats["limestone_trim"])

        xa_w, xb_w = (12.8, 22.1) if sign > 0 else (-22.1, -12.8)
        make_box(f"WingOuter_MidPartition_{side}", sign * 17.5 - 0.15, sign * 17.5 + 0.15, -6.4, 30.6, -3.8, 9.1, col_int, mat=mats["interior_charcoal"])
        make_box(f"WingOuter_FrontBackPartition_{side}", xa_w, xb_w, -2.5, -2.1, 0.0, 9.1, col_int, mat=mats["interior_charcoal"])
        make_box(f"WingOuter_Ceiling_{side}", xa_w, xb_w, -6.4, 30.6, 8.85, 9.15, col_int, mat=mats["interior_charcoal"])

    # --- 4A. THE INVESTOR ROOM (East Suite, X in [5.6, 12.5], Y in [-5.3, 6.0]) ---
    make_box("InvestorRoom_Rug", 6.5, 11.7, -3.8, 4.4, 0.0, 0.022, col_int, mat=mats["wool_rug"], bevel=0.008)
    # Monumental Walnut & Brass Boardroom Table (X in [8.1, 10.1], Y in [-2.6, 3.2])
    make_box("InvestorRoom_TableTop", 8.05, 10.15, -2.65, 3.25, 0.72, 0.79, col_int, mat=mats["walnut_wood"], bevel=0.015)
    make_box("InvestorRoom_TableInlay", 8.45, 9.75, -2.25, 2.85, 0.785, 0.795, col_int, mat=mats["marble_nero"])
    for py in (-1.6, 0.3, 2.2):
        make_box(f"InvestorRoom_TableBase_{int(py*10)}", 8.55, 9.65, py - 0.25, py + 0.25, 0.02, 0.72, col_int, mat=mats["bronze_dark"], bevel=0.01)
    # 10 Tailored Cognac Leather Executive Boardroom Chairs
    for idx_c, cy in enumerate((-1.8, -0.4, 1.0, 2.4)):
        make_club_armchair(f"InvestorChair_W_{idx_c+1}", 7.35, cy, 0.022, -90.0, col_int, mats)
        make_club_armchair(f"InvestorChair_E_{idx_c+1}", 10.85, cy, 0.022, 90.0, col_int, mats)
    make_club_armchair("InvestorChair_Head_N", 9.10, -3.35, 0.022, 180.0, col_int, mats)
    make_club_armchair("InvestorChair_Head_S", 9.10, 3.95, 0.022, 0.0, col_int, mats)

    # Acoustic Walnut Slats + Wide Illuminated Investor Briefing Wall Screen on East Wall (X = 12.42)
    bm_slats = bmesh.new()
    for iy in range(28):
        sy = -4.6 + iy * 0.36
        add_box_to_bm(bm_slats, 12.36, 12.48, sy, sy + 0.14, 0.0, 4.25)
    create_mesh_object("InvestorRoom_AcousticSlats", bm_slats, col_int, mat=mats["walnut_wood"], smooth=False)
    make_box("InvestorRoom_ScreenFrame", 12.24, 12.38, -2.15, 2.75, 1.05, 3.55, col_int, mat=mats["bronze_dark"], bevel=0.015)
    # Flat screen plane with exact 0..1 UVs facing -X into the boardroom (viewer left = +Y, right = -Y)
    bm_scr = bmesh.new()
    v0 = bm_scr.verts.new((12.22, 2.65, 1.15))
    v1 = bm_scr.verts.new((12.22, -2.05, 1.15))
    v2 = bm_scr.verts.new((12.22, -2.05, 3.45))
    v3 = bm_scr.verts.new((12.22, 2.65, 3.45))
    f_scr = bm_scr.faces.new([v0, v1, v2, v3])
    uv_l = bm_scr.loops.layers.uv.verify()
    for lp, uv in zip(f_scr.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
        lp[uv_l].uv = uv
    me_scr = bpy.data.meshes.new("InvestorRoom_DisplayScreen_Mesh")
    bm_scr.to_mesh(me_scr); bm_scr.free()
    o_scr = bpy.data.objects.new("InvestorRoom_DisplayScreen", me_scr)
    o_scr.data.materials.append(mats.get("investor_display", mats["lantern_glow"]))
    col_int.objects.link(o_scr)

    # Suspended Linear Brass & Alabaster Boardroom Chandelier
    make_box("InvestorRoom_Chandelier_Bar", 8.95, 9.25, -2.0, 2.6, 3.12, 3.24, col_int, mat=mats["brass_gold"], bevel=0.01)
    make_box("InvestorRoom_Chandelier_Glow", 9.00, 9.20, -1.95, 2.55, 3.07, 3.12, col_int, mat=mats["lantern_glow"])
    for py in (-1.4, 2.0):
        make_box(f"InvestorRoom_Chandelier_Rod_{int(py*10)}", 9.08, 9.12, py - 0.02, py + 0.02, 3.24, 4.30, col_int, mat=mats["bronze_dark"])

    # --- 4B. THE INNOVATION & COLLABORATION SUITE (West Suite, X in [-12.5, -5.6], Y in [-5.3, 6.0]) ---
    # Circular Raised Travertine & Brass Volumetric Showcase Stage (X = -8.9, Y = 0.5)
    bm_st = bmesh.new()
    bmesh.ops.create_cone(bm_st, cap_ends=True, segments=36, radius1=1.95, radius2=1.95, depth=0.14, matrix=Matrix.Translation((-8.9, 0.5, 0.07)))
    bmesh.ops.create_cone(bm_st, cap_ends=True, segments=36, radius1=1.55, radius2=1.55, depth=0.14, matrix=Matrix.Translation((-8.9, 0.5, 0.21)))
    create_mesh_object("Innovation_ShowcaseStage", bm_st, col_int, mat=mats["limestone_trim"], smooth=True)
    # Central Illuminated Pedestal & Floating Chrome Biometric Crown Visor (rotates in WebGL!)
    bm_pl = bmesh.new()
    bmesh.ops.create_cone(bm_pl, cap_ends=True, segments=32, radius1=0.52, radius2=0.46, depth=0.92, matrix=Matrix.Translation((-8.9, 0.5, 0.74)))
    create_mesh_object("Innovation_CenterPlinth", bm_pl, col_int, mat=mats["marble_nero"], smooth=True)
    # Recessed luminous holographic base ring on plinth top
    bm_pring = bmesh.new()
    for i in range(28):
        a = 2 * math.pi * (i / 28.0)
        bmesh.ops.create_cube(
            bm_pring, size=1.0,
            matrix=Matrix.Translation((-8.9 + 0.42 * math.cos(a), 0.5 + 0.42 * math.sin(a), 1.21))
            @ Matrix.Rotation(a, 4, "Z") @ Matrix.Diagonal((0.025, 0.11, 0.018, 1.0))
        )
    create_mesh_object("Innovation_PlinthRing", bm_pring, col_int, mat=mats["lantern_glow"], smooth=False)

    # Sculpted Chrome Biometric Crown Visor (local origin at (-8.9, 0.5, 1.72) so Three.js smoothly levitates & spins it!)
    visor_pivot = bpy.data.objects.new("Innovation_Visor_Pivot", None)
    visor_pivot.location = (-8.9, 0.5, 1.72)
    col_int.objects.link(visor_pivot)

    bm_chrome = bmesh.new()
    bm_lens = bmesh.new()
    bm_glow_v = bmesh.new()
    segs_v = 36
    # Aerodynamic full-360 sculptural liquid-chrome crown band + raised brow crest
    for i in range(segs_v):
        a0 = 2.0 * math.pi * (i / segs_v)
        # Elliptical cranial profile (slightly deeper front-to-back along X/Y)
        rx, ry = 0.42, 0.34
        px, py = rx * math.cos(a0), ry * math.sin(a0)
        tang_ang = math.atan2(ry * math.cos(a0), -rx * math.sin(a0))
        # Taper height: sleek wider front visor (+X side) tapering to refined neural crown band in back
        front_fac = 0.5 + 0.5 * math.cos(a0)
        band_h = 0.075 + 0.115 * (front_fac ** 1.6)
        z_off = 0.025 * math.cos(a0)
        seg_w = (2.0 * math.pi * 0.40 / segs_v) * 1.18

        # Outer liquid-chrome upper & lower structural crown rails
        for s_z in (-1, 1):
            m_rail = (
                Matrix.Translation((px, py, z_off + s_z * band_h * 0.44))
                @ Matrix.Rotation(tang_ang, 4, "Z")
                @ Matrix.Diagonal((seg_w, 0.036, 0.024, 1.0))
            )
            bmesh.ops.create_cube(bm_chrome, size=1.0, matrix=m_rail)

        # Front 170-deg dark obsidian mirror optical visor lens + rear brushed chrome cranial band
        if math.cos(a0) > -0.15:
            m_l = (
                Matrix.Translation((px * 1.02, py * 1.02, z_off))
                @ Matrix.Rotation(tang_ang, 4, "Z")
                @ Matrix.Diagonal((seg_w, 0.022, band_h * 0.78, 1.0))
            )
            bmesh.ops.create_cube(bm_lens, size=1.0, matrix=m_l)
            # Subtle hairline luminous neural optical slit across visor center
            m_gl = (
                Matrix.Translation((px * 1.045, py * 1.045, z_off + 0.008))
                @ Matrix.Rotation(tang_ang, 4, "Z")
                @ Matrix.Diagonal((seg_w * 0.96, 0.008, 0.010, 1.0))
            )
            bmesh.ops.create_cube(bm_glow_v, size=1.0, matrix=m_gl)
        else:
            m_bk = (
                Matrix.Translation((px, py, z_off))
                @ Matrix.Rotation(tang_ang, 4, "Z")
                @ Matrix.Diagonal((seg_w, 0.028, band_h * 0.72, 1.0))
            )
            bmesh.ops.create_cube(bm_chrome, size=1.0, matrix=m_bk)

    # Twin biometric temple sensor medallions (left & right at ±Y)
    for sy in (-0.35, 0.35):
        m_t = Matrix.Translation((0.02, sy, 0.0)) @ Matrix.Rotation(math.radians(90), 4, "X")
        bmesh.ops.create_cone(bm_chrome, cap_ends=True, segments=20, radius1=0.068, radius2=0.056, depth=0.032, matrix=m_t)
        bmesh.ops.create_cone(bm_glow_v, cap_ends=True, segments=20, radius1=0.036, radius2=0.036, depth=0.038, matrix=m_t)

    o_vc = create_mesh_object("Innovation_Visor_Chrome", bm_chrome, col_int, mat=mats.get("chrome_liquid", mats["brass_gold"]), smooth=True)
    o_vl = create_mesh_object("Innovation_Visor_Lens", bm_lens, col_int, mat=mats["bronze_dark"], smooth=True)
    o_vg = create_mesh_object("Innovation_Visor_Accent", bm_glow_v, col_int, mat=mats["lantern_glow"], smooth=True)
    for ov in (o_vc, o_vl, o_vg):
        ov.parent = visor_pivot
    # Suspended Halo Light Ring above Stage
    bm_halo = bmesh.new()
    for i in range(32):
        a = 2 * math.pi * (i / 32.0)
        px = -8.9 + 1.65 * math.cos(a)
        py = 0.5 + 1.65 * math.sin(a)
        bmesh.ops.create_cube(bm_halo, size=1.0, matrix=Matrix.Translation((px, py, 3.25)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Diagonal((0.06, 0.35, 0.07, 1.0)))
    create_mesh_object("Innovation_HaloLight", bm_halo, col_int, mat=mats["lantern_glow"], smooth=False)

    # Backlit Spatial Deal-Structuring Whiteboard Wall on West Wall (X = -12.35)
    make_box("Innovation_BoardFrame", -12.42, -12.28, -2.15, 2.75, 0.95, 3.45, col_int, mat=mats["bronze_dark"], bevel=0.015)
    bm_wb = bmesh.new()
    v0 = bm_wb.verts.new((-12.26, -2.05, 1.05))
    v1 = bm_wb.verts.new((-12.26, 2.65, 1.05))
    v2 = bm_wb.verts.new((-12.26, 2.65, 3.35))
    v3 = bm_wb.verts.new((-12.26, -2.05, 3.35))
    f_wb = bm_wb.faces.new([v0, v1, v2, v3])
    uv_w = bm_wb.loops.layers.uv.verify()
    for lp, uv in zip(f_wb.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
        lp[uv_w].uv = uv
    me_wb = bpy.data.meshes.new("Innovation_Whiteboard_Mesh")
    bm_wb.to_mesh(me_wb); bm_wb.free()
    o_wb = bpy.data.objects.new("Innovation_Whiteboard", me_wb)
    o_wb.data.materials.append(mats.get("innovation_board", mats["linen_cream"]))
    col_int.objects.link(o_wb)
    # Co-working walnut credenza + curved lounge seating facing showcase stage
    make_box("Innovation_Credenza", -12.35, -11.65, -2.0, 2.6, 0.0, 0.78, col_int, mat=mats["walnut_wood"], bevel=0.01)
    make_club_armchair("Innovation_Chair_1", -7.25, 3.45, 0.0, -145.0, col_int, mats)
    make_club_armchair("Innovation_Chair_2", -10.35, 3.45, 0.0, 145.0, col_int, mats)

    # Soft pleated linen sheer curtain panels tucked inside major front & courtyard windows (Image 4, 7, 10)
    bm_curt = bmesh.new()

    def _add_pleated_curtain(xc0, xc1, yc, z0, z1, n_pleats=10):
        prev_bot = None
        prev_top = None
        for ip in range(n_pleats + 1):
            t = ip / n_pleats
            px = xc0 + t * (xc1 - xc0)
            py = yc + 0.045 * math.sin(t * math.pi * 5.0)
            vb = bm_curt.verts.new((px, py, z0))
            vt = bm_curt.verts.new((px, py, z1))
            if prev_bot is not None:
                bm_curt.faces.new([prev_bot, vb, vt, prev_top])
            prev_bot, prev_top = vb, vt

    for cx_w in (-14.65, -7.40, 7.40, 14.65):
        yf_w = -6.28 if abs(cx_w) > 13.0 else -5.38
        for dx in (-0.68, 0.68):
            _add_pleated_curtain(cx_w + dx - 0.24, cx_w + dx + 0.24, yf_w, 0.80, 3.78)
            _add_pleated_curtain(cx_w + dx - 0.24, cx_w + dx + 0.24, yf_w, 5.34, 7.98)
    create_mesh_object("Interior_WindowDrapes", bm_curt, col_int, mat=mats["linen_cream"], smooth=True)
