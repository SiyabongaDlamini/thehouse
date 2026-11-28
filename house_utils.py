"""Shared Blender geometry and scene construction helpers for THE HOUSE."""

import math
import bpy
import bmesh
from mathutils import Matrix, Vector, Euler


def reset_scene():
    """Clear all objects, meshes, materials, lights, cameras, and collections."""
    if bpy.context.active_object and bpy.context.active_object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)

    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)

    for datablock in (
        bpy.data.meshes,
        bpy.data.materials,
        bpy.data.lights,
        bpy.data.cameras,
        bpy.data.curves,
        bpy.data.images,
    ):
        for item in list(datablock):
            if item.users == 0:
                datablock.remove(item)


def get_or_create_collection(name, parent=None):
    """Return an existing collection by name or create and link a new one."""
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_obj(obj, collection):
    """Link object exclusively to the specified collection."""
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    collection.objects.link(obj)
    return obj


def set_material(obj, mat):
    """Assign a material to an object, replacing existing slots."""
    if obj.data is None:
        return
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat


def add_bevel(obj, width=0.015, segments=2, angle_limit=math.radians(30)):
    """Add a clean bevel modifier for crisp architectural specular highlights."""
    mod = obj.modifiers.new(name="Bevel", type="BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = angle_limit
    mod.harden_normals = False
    return mod


def apply_box_uvs(bm, scale=0.25):
    """Assign seamless world-space triplanar/box-projected UVs to every loop in a bmesh."""
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * scale, co.y * scale
            elif ay >= ax:
                u, v = co.x * scale, co.z * scale
            else:
                u, v = co.y * scale, co.z * scale
            loop[uv_layer].uv = (u, v)


def create_mesh_object(name, bm, collection, mat=None, smooth=False, location=(0.0, 0.0, 0.0), uv_scale=0.25):
    """Finalize a bmesh into a Blender Mesh object with recalculated normals and box-projected UVs."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    apply_box_uvs(bm, scale=uv_scale)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        mesh.shade_smooth()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(location)
    link_obj(obj, collection)
    if mat is not None:
        set_material(obj, mat)
    return obj


def make_box(name, x0, x1, y0, y1, z0, z1, collection, mat=None, bevel=0.012):
    """Create an axis-aligned architectural box from bounds."""
    bm = bmesh.new()
    cx = 0.5 * (x0 + x1)
    cy = 0.5 * (y0 + y1)
    cz = 0.5 * (z0 + z1)
    sx = max(0.002, abs(x1 - x0))
    sy = max(0.002, abs(y1 - y0))
    sz = max(0.002, abs(z1 - z0))
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(cx, cy, cz), verts=bm.verts)
    obj = create_mesh_object(name, bm, collection, mat=mat, smooth=False)
    if bevel and bevel > 0:
        add_bevel(obj, width=bevel, segments=2)
    return obj


def add_box_to_bm(bm, x0, x1, y0, y1, z0, z1):
    """Append an axis-aligned box into an existing bmesh."""
    cx = 0.5 * (x0 + x1)
    cy = 0.5 * (y0 + y1)
    cz = 0.5 * (z0 + z1)
    sx = max(0.002, abs(x1 - x0))
    sy = max(0.002, abs(y1 - y0))
    sz = max(0.002, abs(z1 - z0))
    mat = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)


def make_wall_with_openings(
    name,
    axis,
    pos_const,
    thickness,
    u_min,
    u_max,
    z_min,
    z_max,
    openings,
    collection,
    mat=None,
    bevel=0.01,
):
    """
    Build a manifold wall with arbitrary rectangular and/or arched openings using 2D cell subdivision.

    axis: 'X' (wall spans X in [u_min, u_max], thickness along Y centered at pos_const)
          or 'Y' (wall spans Y in [u_min, u_max], thickness along X centered at pos_const)
    openings: list of dicts with keys:
      - u0, u1: span along wall axis
      - z0, z1: vertical span (for arched openings, z1 is top of arch crown)
      - arch: bool (optional, default False)
      - arch_segs: int (optional, default 14)
    """
    bm = bmesh.new()
    half_t = thickness * 0.5

    def add_seg_box(ua, ub, za, zb):
        if ub - ua < 0.002 or zb - za < 0.002:
            return
        if axis == "X":
            add_box_to_bm(bm, ua, ub, pos_const - half_t, pos_const + half_t, za, zb)
        else:
            add_box_to_bm(bm, pos_const - half_t, pos_const + half_t, ua, ub, za, zb)

    def add_arch_spandrel(ua, ub, z_spring, z_top, segs=14):
        """Fill wall spandrel above semicircular arch inside [ua, ub] x [z_spring, z_top]."""
        uc = 0.5 * (ua + ub)
        r = 0.5 * (ub - ua)
        if z_top <= z_spring + 0.002:
            return
        front_verts = []
        back_verts = []

        def mk_pt(u, z, offset):
            if axis == "X":
                return Vector((u, pos_const + offset, z))
            return Vector((pos_const + offset, u, z))

        pts_uz = []
        for i in range(segs + 1):
            ang = math.pi * (i / segs)
            u = uc + r * math.cos(ang)
            z = z_spring + r * math.sin(ang)
            pts_uz.append((u, min(z, z_top - 0.004)))
        pts_uz.append((ua, z_top))
        pts_uz.append((ub, z_top))

        for u, z in pts_uz:
            front_verts.append(bm.verts.new(mk_pt(u, z, -half_t)))
            back_verts.append(bm.verts.new(mk_pt(u, z, +half_t)))

        bm.faces.new(front_verts)
        bm.faces.new(list(reversed(back_verts)))
        n = len(pts_uz)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new([front_verts[i], front_verts[j], back_verts[j], back_verts[i]])

    # Collect unique sorted u & z split lines
    u_cuts = {round(u_min, 5), round(u_max, 5)}
    z_cuts = {round(z_min, 5), round(z_max, 5)}
    norm_ops = []
    for op in openings:
        u0 = max(u_min, min(u_max, op["u0"]))
        u1 = max(u_min, min(u_max, op["u1"]))
        z0 = max(z_min, min(z_max, op["z0"]))
        z1 = max(z_min, min(z_max, op["z1"]))
        if u1 - u0 < 0.005 or z1 - z0 < 0.005:
            continue
        is_arch = op.get("arch", False)
        z_spring = (z1 - 0.5 * (u1 - u0)) if is_arch else z1
        u_cuts.add(round(u0, 5))
        u_cuts.add(round(u1, 5))
        z_cuts.add(round(z0, 5))
        z_cuts.add(round(z1, 5))
        if is_arch and z_spring > z0 + 0.005:
            z_cuts.add(round(z_spring, 5))
        norm_ops.append({
            "u0": u0, "u1": u1, "z0": z0, "z1": z1,
            "arch": is_arch, "z_spring": z_spring,
            "arch_segs": op.get("arch_segs", 14),
        })

    us = sorted(u_cuts)
    zs = sorted(z_cuts)

    handled_arches = set()
    for iu in range(len(us) - 1):
        ua, ub = us[iu], us[iu + 1]
        if ub - ua < 0.002:
            continue
        um = 0.5 * (ua + ub)
        for iz in range(len(zs) - 1):
            za, zb = zs[iz], zs[iz + 1]
            if zb - za < 0.002:
                continue
            zm = 0.5 * (za + zb)

            inside_open = False
            arch_hit = None
            for idx_op, op in enumerate(norm_ops):
                if op["u0"] <= um <= op["u1"] and op["z0"] <= zm <= op["z1"]:
                    if op["arch"] and zm >= op["z_spring"]:
                        arch_hit = (idx_op, op)
                    else:
                        inside_open = True
                    break

            if inside_open:
                continue
            if arch_hit is not None:
                idx_op, op = arch_hit
                if idx_op not in handled_arches:
                    handled_arches.add(idx_op)
                    add_arch_spandrel(op["u0"], op["u1"], op["z_spring"], op["z1"], segs=op["arch_segs"])
                continue

            add_seg_box(ua, ub, za, zb)

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    obj = create_mesh_object(name, bm, collection, mat=mat, smooth=False)
    if bevel and bevel > 0:
        add_bevel(obj, width=bevel, segments=2)
    return obj


def make_window_unit(
    name,
    axis,
    center_u,
    pos_const,
    z0,
    z1,
    width,
    collection,
    mat_frame,
    mat_glass,
    mat_stone,
    panes_x=2,
    panes_z=2,
    is_arched=False,
    eared_trim=False,
    sill_depth=0.14,
):
    """Create a recessed black-bronze casement window with limestone surround and glass."""
    objs = []
    half_w = width * 0.5
    u0, u1 = center_u - half_w, center_u + half_w

    # 1. Outer limestone architrave trim
    bm_stone = bmesh.new()
    trim_w = 0.14
    trim_d = 0.08
    if not is_arched:
        # Left, right jambs, head lintel, projecting sill
        if axis == "X":
            add_box_to_bm(bm_stone, u0 - trim_w, u0, pos_const - trim_d, pos_const + 0.05, z0, z1)
            add_box_to_bm(bm_stone, u1, u1 + trim_w, pos_const - trim_d, pos_const + 0.05, z0, z1)
            add_box_to_bm(bm_stone, u0 - trim_w, u1 + trim_w, pos_const - trim_d - 0.02, pos_const + 0.05, z1, z1 + trim_w * 1.1)
            add_box_to_bm(bm_stone, u0 - trim_w - 0.03, u1 + trim_w + 0.03, pos_const - sill_depth, pos_const + 0.05, z0 - 0.10, z0)
            if eared_trim:
                # Classical shouldered "eared" corner blocks (seen in Image 4 & 10)
                add_box_to_bm(bm_stone, u0 - trim_w - 0.08, u0 - trim_w + 0.02, pos_const - trim_d - 0.02, pos_const + 0.03, z1 - 0.25, z1 + trim_w * 1.1)
                add_box_to_bm(bm_stone, u1 + trim_w - 0.02, u1 + trim_w + 0.08, pos_const - trim_d - 0.02, pos_const + 0.03, z1 - 0.25, z1 + trim_w * 1.1)
        else:
            add_box_to_bm(bm_stone, pos_const - trim_d, pos_const + 0.05, u0 - trim_w, u0, z0, z1)
            add_box_to_bm(bm_stone, pos_const - trim_d, pos_const + 0.05, u1, u1 + trim_w, z0, z1)
            add_box_to_bm(bm_stone, pos_const - trim_d - 0.02, pos_const + 0.05, u0 - trim_w, u1 + trim_w, z1, z1 + trim_w * 1.1)
            add_box_to_bm(bm_stone, pos_const - sill_depth, pos_const + 0.05, u0 - trim_w - 0.03, u1 + trim_w + 0.03, z0 - 0.10, z0)
            if eared_trim:
                add_box_to_bm(bm_stone, pos_const - trim_d - 0.02, pos_const + 0.03, u0 - trim_w - 0.08, u0 - trim_w + 0.02, z1 - 0.25, z1 + trim_w * 1.1)
                add_box_to_bm(bm_stone, pos_const - trim_d - 0.02, pos_const + 0.03, u1 + trim_w - 0.02, u1 + trim_w + 0.08, z1 - 0.25, z1 + trim_w * 1.1)
    else:
        # Arched stone surround + keystone
        z_spring = z1 - half_w
        if axis == "X":
            add_box_to_bm(bm_stone, u0 - trim_w, u0, pos_const - trim_d, pos_const + 0.05, z0, z_spring)
            add_box_to_bm(bm_stone, u1, u1 + trim_w, pos_const - trim_d, pos_const + 0.05, z0, z_spring)
            add_box_to_bm(bm_stone, u0 - trim_w - 0.03, u1 + trim_w + 0.03, pos_const - sill_depth, pos_const + 0.05, z0 - 0.10, z0)
        else:
            add_box_to_bm(bm_stone, pos_const - trim_d, pos_const + 0.05, u0 - trim_w, u0, z0, z_spring)
            add_box_to_bm(bm_stone, pos_const - trim_d, pos_const + 0.05, u1, u1 + trim_w, z0, z_spring)
            add_box_to_bm(bm_stone, pos_const - sill_depth, pos_const + 0.05, u0 - trim_w - 0.03, u1 + trim_w + 0.03, z0 - 0.10, z0)

        # Arch ring
        segs = 14
        for i in range(segs):
            a0 = math.pi * (i / segs)
            a1 = math.pi * ((i + 1) / segs)
            am = 0.5 * (a0 + a1)
            rm = half_w + trim_w * 0.5
            seg_len = (half_w + trim_w) * (math.pi / segs) * 1.12
            cu = center_u + rm * math.cos(am)
            cz = z_spring + rm * math.sin(am)
            mat_cube = Matrix.Translation((cu, pos_const - trim_d * 0.4, cz) if axis == "X" else (pos_const - trim_d * 0.4, cu, cz))
            if axis == "X":
                rot = Matrix.Rotation(-(am - math.pi * 0.5), 4, "Y")
                scale = Matrix.Diagonal((seg_len, trim_d + 0.04, trim_w, 1.0))
            else:
                rot = Matrix.Rotation((am - math.pi * 0.5), 4, "X")
                scale = Matrix.Diagonal((trim_d + 0.04, seg_len, trim_w, 1.0))
            bmesh.ops.create_cube(bm_stone, size=1.0, matrix=mat_cube @ rot @ scale)

        # Keystone at crown
        if axis == "X":
            add_box_to_bm(bm_stone, center_u - 0.14, center_u + 0.14, pos_const - trim_d - 0.04, pos_const + 0.04, z1 - 0.04, z1 + trim_w + 0.10)
        else:
            add_box_to_bm(bm_stone, pos_const - trim_d - 0.04, pos_const + 0.04, center_u - 0.14, center_u + 0.14, z1 - 0.04, z1 + trim_w + 0.10)

    obj_stone = create_mesh_object(f"{name}_Trim", bm_stone, collection, mat=mat_stone, smooth=False)
    add_bevel(obj_stone, width=0.008, segments=2)
    objs.append(obj_stone)

    # 2. Dark bronze frame & muntins
    bm_frame = bmesh.new()
    fw = 0.055
    fd = 0.07
    z_frame_top = (z1 - half_w) if is_arched else z1
    if axis == "X":
        add_box_to_bm(bm_frame, u0, u0 + fw, pos_const - fd * 0.5, pos_const + fd * 0.5, z0, z_frame_top)
        add_box_to_bm(bm_frame, u1 - fw, u1, pos_const - fd * 0.5, pos_const + fd * 0.5, z0, z_frame_top)
        add_box_to_bm(bm_frame, u0, u1, pos_const - fd * 0.5, pos_const + fd * 0.5, z0, z0 + fw)
        if not is_arched:
            add_box_to_bm(bm_frame, u0, u1, pos_const - fd * 0.5, pos_const + fd * 0.5, z1 - fw, z1)
        # Vertical mullions
        for ix in range(1, panes_x):
            mu = u0 + width * (ix / panes_x)
            add_box_to_bm(bm_frame, mu - 0.022, mu + 0.022, pos_const - 0.025, pos_const + 0.025, z0 + fw, z_frame_top)
        # Horizontal transoms
        span_z = z_frame_top - z0
        for iz in range(1, panes_z):
            mz = z0 + span_z * (iz / panes_z)
            add_box_to_bm(bm_frame, u0 + fw, u1 - fw, pos_const - 0.025, pos_const + 0.025, mz - 0.022, mz + 0.022)
    else:
        add_box_to_bm(bm_frame, pos_const - fd * 0.5, pos_const + fd * 0.5, u0, u0 + fw, z0, z_frame_top)
        add_box_to_bm(bm_frame, pos_const - fd * 0.5, pos_const + fd * 0.5, u1 - fw, u1, z0, z_frame_top)
        add_box_to_bm(bm_frame, pos_const - fd * 0.5, pos_const + fd * 0.5, u0, u1, z0, z0 + fw)
        if not is_arched:
            add_box_to_bm(bm_frame, pos_const - fd * 0.5, pos_const + fd * 0.5, u0, u1, z1 - fw, z1)
        for ix in range(1, panes_x):
            mu = u0 + width * (ix / panes_x)
            add_box_to_bm(bm_frame, pos_const - 0.025, pos_const + 0.025, mu - 0.022, mu + 0.022, z0 + fw, z_frame_top)
        span_z = z_frame_top - z0
        for iz in range(1, panes_z):
            mz = z0 + span_z * (iz / panes_z)
            add_box_to_bm(bm_frame, pos_const - 0.025, pos_const + 0.025, u0 + fw, u1 - fw, mz - 0.022, mz + 0.022)

    if is_arched:
        z_spring = z1 - half_w
        if axis == "X":
            add_box_to_bm(bm_frame, u0, u1, pos_const - fd * 0.5, pos_const + fd * 0.5, z_spring - 0.025, z_spring + 0.025)
        else:
            add_box_to_bm(bm_frame, pos_const - fd * 0.5, pos_const + fd * 0.5, u0, u1, z_spring - 0.025, z_spring + 0.025)
        segs = 14
        for i in range(segs):
            a0 = math.pi * (i / segs)
            a1 = math.pi * ((i + 1) / segs)
            am = 0.5 * (a0 + a1)
            rm = half_w - fw * 0.5
            seg_len = half_w * (math.pi / segs) * 1.12
            cu = center_u + rm * math.cos(am)
            cz = z_spring + rm * math.sin(am)
            mat_cube = Matrix.Translation((cu, pos_const, cz) if axis == "X" else (pos_const, cu, cz))
            if axis == "X":
                rot = Matrix.Rotation(-(am - math.pi * 0.5), 4, "Y")
                scale = Matrix.Diagonal((seg_len, fd, fw, 1.0))
            else:
                rot = Matrix.Rotation((am - math.pi * 0.5), 4, "X")
                scale = Matrix.Diagonal((fd, seg_len, fw, 1.0))
            bmesh.ops.create_cube(bm_frame, size=1.0, matrix=mat_cube @ rot @ scale)

    obj_frame = create_mesh_object(f"{name}_Frame", bm_frame, collection, mat=mat_frame, smooth=False)
    add_bevel(obj_frame, width=0.004, segments=1)
    objs.append(obj_frame)

    # 3. Thin glass pane
    bm_glass = bmesh.new()
    if not is_arched:
        if axis == "X":
            add_box_to_bm(bm_glass, u0 + fw * 0.5, u1 - fw * 0.5, pos_const - 0.008, pos_const + 0.008, z0 + fw * 0.5, z1 - fw * 0.5)
        else:
            add_box_to_bm(bm_glass, pos_const - 0.008, pos_const + 0.008, u0 + fw * 0.5, u1 - fw * 0.5, z0 + fw * 0.5, z1 - fw * 0.5)
    else:
        z_spring = z1 - half_w
        if axis == "X":
            add_box_to_bm(bm_glass, u0 + fw * 0.5, u1 - fw * 0.5, pos_const - 0.008, pos_const + 0.008, z0 + fw * 0.5, z_spring)
        else:
            add_box_to_bm(bm_glass, pos_const - 0.008, pos_const + 0.008, u0 + fw * 0.5, u1 - fw * 0.5, z0 + fw * 0.5, z_spring)
        # Semicircular upper pane
        pts = []
        r_g = half_w - fw * 0.4
        for i in range(15):
            ang = math.pi * (i / 14)
            u = center_u + r_g * math.cos(ang)
            z = z_spring + r_g * math.sin(ang)
            pts.append((u, z))
        v1 = [bm_glass.verts.new((u, pos_const - 0.006, z) if axis == "X" else (pos_const - 0.006, u, z)) for u, z in pts]
        v2 = [bm_glass.verts.new((u, pos_const + 0.006, z) if axis == "X" else (pos_const + 0.006, u, z)) for u, z in pts]
        bm_glass.faces.new(v1)
        bm_glass.faces.new(list(reversed(v2)))
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            bm_glass.faces.new([v1[i], v1[j], v2[j], v2[i]])

    obj_glass = create_mesh_object(f"{name}_Glass", bm_glass, collection, mat=mat_glass, smooth=False)
    objs.append(obj_glass)
    return objs


def make_fluted_column(name, x, y, z_base, height, radius, collection, mat, flutes=24):
    """Create a classical fluted limestone column with plinth, Attic torus base, entasis shaft, and capital."""
    bm = bmesh.new()

    # Plinth height & base moldings
    plinth_h = 0.28
    base_h = 0.30
    cap_h = 0.48
    shaft_z0 = z_base + plinth_h + base_h
    shaft_z1 = z_base + height - cap_h
    shaft_h = max(0.5, shaft_z1 - shaft_z0)

    # 1. Square plinth
    pw = radius * 1.48
    add_box_to_bm(bm, x - pw, x + pw, y - pw, y + pw, z_base, z_base + plinth_h)

    # 2. Attic base profile (lathed rings)
    base_prof = [
        (0.0, radius * 1.38),
        (0.08, radius * 1.42),
        (0.14, radius * 1.24),
        (0.20, radius * 1.28),
        (0.26, radius * 1.12),
        (0.30, radius * 1.02),
    ]
    n_seg = flutes * 2
    rings = []
    for dz, rad in base_prof:
        ring = []
        for i in range(n_seg):
            a = 2.0 * math.pi * (i / n_seg)
            ring.append(bm.verts.new((x + rad * math.cos(a), y + rad * math.sin(a), z_base + plinth_h + dz)))
        rings.append(ring)
    for r_idx in range(len(rings) - 1):
        r0, r1 = rings[r_idx], rings[r_idx + 1]
        for i in range(n_seg):
            j = (i + 1) % n_seg
            bm.faces.new([r0[i], r0[j], r1[j], r1[i]])
    bm.faces.new(list(reversed(rings[0])))

    # 3. Fluted shaft with subtle classical entasis taper (1.0 -> 0.87)
    shaft_rings = []
    v_steps = 10
    flute_depth = radius * 0.045
    for iv in range(v_steps + 1):
        t = iv / v_steps
        z = shaft_z0 + t * shaft_h
        # Subtle classical entasis curve
        taper = 1.0 - 0.13 * (t ** 1.35)
        r_nom = radius * taper
        # Fade flutes smoothly at very bottom and top necking
        flute_fade = 1.0
        if t < 0.04:
            flute_fade = t / 0.04
        elif t > 0.94:
            flute_fade = (1.0 - t) / 0.06
        ring = []
        for i in range(n_seg):
            a = 2.0 * math.pi * (i / n_seg)
            # Alternating crest and concave flute trough
            is_trough = (i % 2 == 1)
            r_cur = r_nom - (flute_depth * flute_fade if is_trough else 0.0)
            ring.append(bm.verts.new((x + r_cur * math.cos(a), y + r_cur * math.sin(a), z)))
        shaft_rings.append(ring)

    for r_idx in range(len(shaft_rings) - 1):
        r0, r1 = shaft_rings[r_idx], shaft_rings[r_idx + 1]
        for i in range(n_seg):
            j = (i + 1) % n_seg
            bm.faces.new([r0[i], r0[j], r1[j], r1[i]])

    # 4. Classical Tuscan/Doric necking + echinus capital + square abacus
    r_top = radius * 0.87
    cap_prof = [
        (0.0, r_top),
        (0.05, r_top * 1.06),
        (0.10, r_top * 0.99),
        (0.20, r_top * 1.12),
        (0.32, r_top * 1.32),
        (0.36, r_top * 1.34),
    ]
    cap_rings = []
    for dz, rad in cap_prof:
        ring = []
        for i in range(n_seg):
            a = 2.0 * math.pi * (i / n_seg)
            ring.append(bm.verts.new((x + rad * math.cos(a), y + rad * math.sin(a), shaft_z1 + dz)))
        cap_rings.append(ring)
    for r_idx in range(len(cap_rings) - 1):
        r0, r1 = cap_rings[r_idx], cap_rings[r_idx + 1]
        for i in range(n_seg):
            j = (i + 1) % n_seg
            bm.faces.new([r0[i], r0[j], r1[j], r1[i]])
    bm.faces.new(cap_rings[-1])

    # Square abacus slab at very top
    ab_w = r_top * 1.44
    add_box_to_bm(bm, x - ab_w, x + ab_w, y - ab_w, y + ab_w, z_base + height - 0.14, z_base + height)

    obj = create_mesh_object(name, bm, collection, mat=mat, smooth=True)
    return obj
