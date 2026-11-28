"""Build the Standing-Seam Dark Zinc Hipped Roofs, Barrel Dormers, and Skylights."""

import math
import bpy
import bmesh
from mathutils import Matrix, Vector

from house_utils import (
    get_or_create_collection,
    create_mesh_object,
    add_box_to_bm,
    add_bevel,
)


def _add_zinc_batten_cap(bm, p0, p1, radius=0.055):
    """Add a 3D rolled zinc ridge/hip seam cap along edge p0 -> p1."""
    v0, v1 = Vector(p0), Vector(p1)
    vec = v1 - v0
    if vec.length < 0.05:
        return
    mid = 0.5 * (v0 + v1) + Vector((0.0, 0.0, 0.02))
    rot = vec.to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.create_cone(
        bm, cap_ends=True, segments=8, radius1=radius, radius2=radius, depth=vec.length,
        matrix=Matrix.Translation(mid) @ rot
    )


def make_hip_roof(name, x0, x1, y0, y1, z_eave, z_ridge, ridge_axis, collection, mat):
    """
    Create a watertight mitered hipped roof prism with 3D rolled zinc ridge & hip batten caps.
    ridge_axis: 'X' (ridge runs East-West) or 'Y' (ridge runs North-South).
    """
    bm = bmesh.new()
    cx = 0.5 * (x0 + x1)
    cy = 0.5 * (y0 + y1)
    wx = x1 - x0
    wy = y1 - y0
    overhang = 0.25

    bx0, bx1 = x0 - overhang, x1 + overhang
    by0, by1 = y0 - overhang, y1 + overhang

    # Base eave quad vertices
    v_bl = bm.verts.new((bx0, by0, z_eave))
    v_br = bm.verts.new((bx1, by0, z_eave))
    v_tr = bm.verts.new((bx1, by1, z_eave))
    v_tl = bm.verts.new((bx0, by1, z_eave))

    if ridge_axis == "X":
        hip_inset = min((wx + 2 * overhang) * 0.36, (wy + 2 * overhang) * 0.50)
        rx0, rx1 = bx0 + hip_inset, bx1 - hip_inset
        if rx1 <= rx0 + 0.1:
            rx0 = rx1 = cx
        r0 = bm.verts.new((rx0, cy, z_ridge))
        r1 = bm.verts.new((rx1, cy, z_ridge))
        bm.faces.new([v_bl, v_br, r1, r0])
        bm.faces.new([v_br, v_tr, r1])
        bm.faces.new([v_tr, v_tl, r0, r1])
        bm.faces.new([v_tl, v_bl, r0])
        bm.faces.new([v_tl, v_tr, v_br, v_bl])
        for pa, pb in (((rx0, cy, z_ridge), (rx1, cy, z_ridge)),
                       ((bx0, by0, z_eave), (rx0, cy, z_ridge)),
                       ((bx1, by0, z_eave), (rx1, cy, z_ridge)),
                       ((bx1, by1, z_eave), (rx1, cy, z_ridge)),
                       ((bx0, by1, z_eave), (rx0, cy, z_ridge))):
            _add_zinc_batten_cap(bm, pa, pb)
    else:
        hip_inset = min((wy + 2 * overhang) * 0.36, (wx + 2 * overhang) * 0.50)
        ry0, ry1 = by0 + hip_inset, by1 - hip_inset
        if ry1 <= ry0 + 0.1:
            ry0 = ry1 = cy
        r0 = bm.verts.new((cx, ry0, z_ridge))
        r1 = bm.verts.new((cx, ry1, z_ridge))
        bm.faces.new([v_bl, v_br, r0])
        bm.faces.new([v_br, v_tr, r1, r0])
        bm.faces.new([v_tr, v_tl, r1])
        bm.faces.new([v_tl, v_bl, r0, r1])
        bm.faces.new([v_tl, v_tr, v_br, v_bl])
        for pa, pb in (((cx, ry0, z_ridge), (cx, ry1, z_ridge)),
                       ((bx0, by0, z_eave), (cx, ry0, z_ridge)),
                       ((bx1, by0, z_eave), (cx, ry0, z_ridge)),
                       ((bx1, by1, z_eave), (cx, ry1, z_ridge)),
                       ((bx0, by1, z_eave), (cx, ry1, z_ridge))):
            _add_zinc_batten_cap(bm, pa, pb)

    obj = create_mesh_object(name, bm, collection, mat=mat, smooth=False)
    add_bevel(obj, width=0.015, segments=2)
    return obj


def make_barrel_dormer(name, cx, cy_face, z_base, width, height, depth, facing_dir, collection, mats):
    """
    Build a classical barrel-vaulted standing-seam zinc dormer with recessed arched window.
    facing_dir: '-Y' (front), '+Y' (rear), '-X', '+X'
    """
    bm_zinc = bmesh.new()
    bm_frame = bmesh.new()
    bm_glass = bmesh.new()

    hw = width * 0.5
    arch_r = hw
    wall_h = max(0.25, height - arch_r)
    segs = 14

    # Local coords: u in [-hw, hw], v from 0 (front face) to depth (back into roof), z from 0 to wall_h + arch_r
    def to_world(u, v, z_loc):
        if facing_dir == "-Y":
            return Vector((cx + u, cy_face + v, z_base + z_loc))
        elif facing_dir == "+Y":
            return Vector((cx - u, cy_face - v, z_base + z_loc))
        elif facing_dir == "-X":
            return Vector((cy_face + v, cx - u, z_base + z_loc))
        else:
            return Vector((cy_face - v, cx + u, z_base + z_loc))

    # 1. Barrel hood outer shell (extruded along v from -0.10 overhang back to +depth)
    profile_pts = [(-hw - 0.08, 0.0), (-hw - 0.08, wall_h)]
    for i in range(segs + 1):
        ang = math.pi * (1.0 - i / segs)
        profile_pts.append(((hw + 0.08) * math.cos(ang), wall_h + (arch_r + 0.08) * math.sin(ang)))
    profile_pts.append((hw + 0.08, 0.0))

    front_ring = [bm_zinc.verts.new(to_world(u, -0.12, z)) for u, z in profile_pts]
    back_ring = [bm_zinc.verts.new(to_world(u, depth, z)) for u, z in profile_pts]
    n = len(profile_pts)
    for i in range(n - 1):
        bm_zinc.faces.new([front_ring[i], front_ring[i + 1], back_ring[i + 1], back_ring[i]])
    bm_zinc.faces.new(front_ring)
    bm_zinc.faces.new(list(reversed(back_ring)))

    # 2. Front dark-bronze arched window frame & mullions placed cleanly IN FRONT of the zinc hood cap (v = -0.14)
    inner_pts = [(-hw + 0.08, 0.06), (-hw + 0.08, wall_h)]
    for i in range(segs + 1):
        ang = math.pi * (1.0 - i / segs)
        inner_pts.append(((hw - 0.08) * math.cos(ang), wall_h + (arch_r - 0.08) * math.sin(ang)))
    inner_pts.append((hw - 0.08, 0.06))

    gf_front = [bm_glass.verts.new(to_world(u, -0.15, z)) for u, z in inner_pts]
    gf_back = [bm_glass.verts.new(to_world(u, -0.125, z)) for u, z in inner_pts]
    bm_glass.faces.new(gf_front)
    bm_glass.faces.new(list(reversed(gf_back)))
    for i in range(len(inner_pts)):
        j = (i + 1) % len(inner_pts)
        bm_glass.faces.new([gf_front[i], gf_front[j], gf_back[j], gf_back[i]])

    # Window mullions (center vertical + horizontal transom + jamb/arch frame strips)
    def add_local_box(bm, u0, u1, v0, v1, z0, z1):
        corners = [
            to_world(u0, v0, z0), to_world(u1, v0, z0), to_world(u1, v1, z0), to_world(u0, v1, z0),
            to_world(u0, v0, z1), to_world(u1, v0, z1), to_world(u1, v1, z1), to_world(u0, v1, z1),
        ]
        vs = [bm.verts.new(c) for c in corners]
        faces_idx = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
        for f in faces_idx:
            bm.faces.new([vs[k] for k in f])

    add_local_box(bm_frame, -0.025, 0.025, -0.18, -0.11, 0.05, wall_h + arch_r - 0.08)
    add_local_box(bm_frame, -hw + 0.06, hw - 0.06, -0.18, -0.11, wall_h - 0.03, wall_h + 0.03)
    add_local_box(bm_frame, -hw - 0.02, -hw + 0.10, -0.19, -0.11, 0.0, wall_h)
    add_local_box(bm_frame, hw - 0.10, hw + 0.02, -0.19, -0.11, 0.0, wall_h)
    add_local_box(bm_frame, -hw - 0.02, hw + 0.02, -0.20, -0.11, 0.0, 0.09)

    o_z = create_mesh_object(f"{name}_Hood", bm_zinc, collection, mat=mats["zinc_roof"], smooth=True)
    o_f = create_mesh_object(f"{name}_Frame", bm_frame, collection, mat=mats["bronze_dark"], smooth=False)
    o_g = create_mesh_object(f"{name}_Glass", bm_glass, collection, mat=mats["glass_window"], smooth=False)
    return [o_z, o_f, o_g]


def make_skylight(name, cx, cy, z_base, width, length, pitch_deg, collection, mats):
    """Create a flush standing-seam skylight embedded into the pitched connector roof."""
    bm_f = bmesh.new()
    bm_g = bmesh.new()

    rot = Matrix.Rotation(math.radians(pitch_deg), 4, "X")
    m_base = Matrix.Translation((cx, cy, z_base)) @ rot

    # Outer bronze frame rim
    bmesh.ops.create_cube(bm_f, size=1.0, matrix=m_base @ Matrix.Diagonal((width, length, 0.14, 1.0)))
    # Glass pane slightly raised above frame center
    bmesh.ops.create_cube(bm_g, size=1.0, matrix=m_base @ Matrix.Translation((0.0, 0.0, 0.05)) @ Matrix.Diagonal((width - 0.14, length - 0.14, 0.06, 1.0)))

    o_f = create_mesh_object(f"{name}_Frame", bm_f, collection, mat=mats["bronze_dark"], smooth=False)
    o_g = create_mesh_object(f"{name}_Glass", bm_g, collection, mat=mats["glass_window"], smooth=False)
    return [o_f, o_g]


def make_pitched_wing_roof(name, x0, x1, y0, y1, z_eave, z_ridge, axis, collection, mat):
    """Create a clean triangular pitched gable-prism roof (intersects cleanly into adjacent hip roofs)."""
    bm = bmesh.new()
    overhang = 0.25
    if axis == "X":
        # Ridge runs along X from x0 to x1 at y_mid
        ym = 0.5 * (y0 + y1)
        by0, by1 = y0 - overhang, y1 + overhang
        v0 = bm.verts.new((x0, by0, z_eave))
        v1 = bm.verts.new((x1, by0, z_eave))
        v2 = bm.verts.new((x1, by1, z_eave))
        v3 = bm.verts.new((x0, by1, z_eave))
        r0 = bm.verts.new((x0, ym, z_ridge))
        r1 = bm.verts.new((x1, ym, z_ridge))
        bm.faces.new([v0, v1, r1, r0])
        bm.faces.new([v2, v3, r0, r1])
        bm.faces.new([v3, v2, v1, v0])
        bm.faces.new([v0, r0, v3])
        bm.faces.new([v1, v2, r1])
    else:
        # Ridge runs along Y from y0 to y1 at x_mid
        xm = 0.5 * (x0 + x1)
        bx0, bx1 = x0 - overhang, x1 + overhang
        v0 = bm.verts.new((bx0, y0, z_eave))
        v1 = bm.verts.new((bx1, y0, z_eave))
        v2 = bm.verts.new((bx1, y1, z_eave))
        v3 = bm.verts.new((bx0, y1, z_eave))
        r0 = bm.verts.new((xm, y0, z_ridge))
        r1 = bm.verts.new((xm, y1, z_ridge))
        bm.faces.new([v0, r0, r1, v3])
        bm.faces.new([v1, v2, r1, r0])
        bm.faces.new([v3, r1, v2])
        bm.faces.new([v0, v1, r0])
        bm.faces.new([v0, v3, v2, v1])

    obj = create_mesh_object(name, bm, collection, mat=mat, smooth=False)
    add_bevel(obj, width=0.015, segments=2)
    return obj


def build_roofs_and_dormers(mats):
    """Build all dark zinc standing-seam roofs, barrel dormers, and skylights."""
    col_roof = get_or_create_collection("03_Architecture_Roofs")

    # 1. Central Pavilion Main Hipped Roof (X in [-5.75, +5.75], Y in [-7.1, +6.5], eave=9.65, ridge=13.95)
    make_hip_roof("Roof_Central_Main", -5.75, 5.75, -7.1, 6.5, 9.65, 13.95, "X", col_roof, mats["zinc_roof"])

    # Central Front 3 Barrel Dormers (proudly visible above Porte-Cochere cornice like Image 1 & 3!)
    make_barrel_dormer("Dormer_Central_Center", 0.0, -5.05, 11.15, 1.85, 1.75, 2.8, "-Y", col_roof, mats)
    make_barrel_dormer("Dormer_Central_FrontL", -2.30, -5.05, 11.15, 1.25, 1.50, 2.5, "-Y", col_roof, mats)
    make_barrel_dormer("Dormer_Central_FrontR", 2.30, -5.05, 11.15, 1.25, 1.50, 2.5, "-Y", col_roof, mats)
    # Central Rear Barrel Dormer facing Courtyard (Image 2, 9, 11)
    make_barrel_dormer("Dormer_Central_Rear", 0.0, 4.15, 10.95, 1.95, 1.65, 2.8, "+Y", col_roof, mats)

    # Porte-Cochere Flat Stone Terrace Deck Cap (Z = 9.72m)
    bm_pc_cap = bmesh.new()
    add_box_to_bm(bm_pc_cap, -5.40, 5.40, -12.55, -6.95, 9.65, 9.78)
    create_mesh_object("Roof_PorteCochere_Cap", bm_pc_cap, col_roof, mat=mats["terrace_paver"], smooth=False)

    # 2. Left & Right Connector Continuous Pitched Roofs + Skylights (interpenetrating cleanly into central & wing hips)
    for sign, side in ((-1, "L"), (1, "R")):
        xa, xb = (3.8, 16.5) if sign > 0 else (-16.5, -3.8)
        make_pitched_wing_roof(f"Roof_Connector_{side}", xa, xb, -5.95, 6.45, 9.15, 11.95, "X", col_roof, mats["zinc_roof"])
        make_skylight(f"Skylight_Front_{side}", sign * 7.60, -3.55, 10.35, 1.25, 1.55, -24.5, col_roof, mats)
        make_skylight(f"Skylight_Rear_{side}", sign * 7.60, 4.05, 10.35, 1.25, 1.55, 24.5, col_roof, mats)

    # 3. Left & Right Outer Front Pavilion Hipped Roofs + Front Barrel Dormers
    for sign, side in ((-1, "L"), (1, "R")):
        xa, xb = (12.6, 22.55) if sign > 0 else (-22.55, -12.6)
        make_hip_roof(f"Roof_OuterFront_{side}", xa, xb, -6.85, 5.2, 9.35, 12.95, "X", col_roof, mats["zinc_roof"])
        make_barrel_dormer(f"Dormer_OuterFront_{side}", sign * 17.65, -4.65, 10.65, 1.55, 1.60, 2.8, "-Y", col_roof, mats)

    # 4. Left & Right Rear Wing Long Continuous Roofs + Rear Corner Pavilion Hips + Rear End Dormers
    for sign, side in ((-1, "L"), (1, "R")):
        xa, xb = (13.65, 22.55) if sign > 0 else (-22.55, -13.65)
        make_pitched_wing_roof(f"Roof_RearWing_Mid_{side}", xa, xb, -0.5, 28.0, 9.15, 12.65, "Y", col_roof, mats["zinc_roof"])
        # Rear corner pavilion hipped roof (Y in [25.0, 31.15], |X| in [12.6, 22.55])
        xap, xbp = (12.6, 22.55) if sign > 0 else (-22.55, -12.6)
        make_hip_roof(f"Roof_RearPavilion_{side}", xap, xbp, 25.0, 31.15, 9.35, 12.65, "X", col_roof, mats["zinc_roof"])
        make_barrel_dormer(f"Dormer_RearEnd_{side}", sign * 17.65, 29.25, 10.45, 1.45, 1.45, 2.6, "+Y", col_roof, mats)
