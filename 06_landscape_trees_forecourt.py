"""Build Forecourt, Botanical 3D Leaf-Instanced Trees, 3D Leafy Boxwoods, and 3D Grass Lawns."""

import math
import random
import bpy
import bmesh
from mathutils import Matrix, Vector, Euler

from house_utils import (
    get_or_create_collection,
    create_mesh_object,
    make_box,
    add_box_to_bm,
    add_bevel,
    link_obj,
)


def _add_curved_3d_leaf(bm, origin, direction, up_hint, length, width, arch_rad=0.22, mat_idx=1):
    """Add a realistic 6-vertex curved pointed ovate 3D leaf blade with midrib fold."""
    fwd = Vector(direction).normalized()
    side = fwd.cross(Vector(up_hint)).normalized()
    if side.length < 0.01:
        side = fwd.cross(Vector((1.0, 0.0, 0.0))).normalized()
    up = side.cross(fwd).normalized()

    p_base = Vector(origin)
    p_mid = p_base + fwd * (length * 0.48) + up * (length * 0.08 * math.sin(arch_rad))
    p_tip = p_base + fwd * length - up * (length * 0.14 * math.sin(arch_rad))
    p_l1 = p_base + fwd * (length * 0.32) + side * (width * 0.50) + up * (width * 0.09)
    p_r1 = p_base + fwd * (length * 0.32) - side * (width * 0.50) + up * (width * 0.09)
    p_l2 = p_base + fwd * (length * 0.68) + side * (width * 0.36) + up * (width * 0.05)
    p_r2 = p_base + fwd * (length * 0.68) - side * (width * 0.36) + up * (width * 0.05)

    vb = bm.verts.new(p_base)
    vm = bm.verts.new(p_mid)
    vt = bm.verts.new(p_tip)
    vl1 = bm.verts.new(p_l1)
    vr1 = bm.verts.new(p_r1)
    vl2 = bm.verts.new(p_l2)
    vr2 = bm.verts.new(p_r2)

    for tri in (
        (vb, vl1, vm),
        (vb, vm, vr1),
        (vl1, vl2, vm),
        (vm, vr2, vr1),
        (vl2, vt, vm),
        (vm, vt, vr2),
    ):
        f = bm.faces.new(tri)
        f.material_index = mat_idx


def build_botanical_prototypes(mats):
    """Build underground 3D botanical twig, boxwood sprig, and grass clump prototypes for GPU instancing."""
    col_proto = get_or_create_collection("00_Botanical_Prototypes")
    hide_pos = Vector((0.0, 0.0, -45.0))

    # ------------------------------------------------------------------
    # 1. Tree Twig Prototype (~0.90m branchlet with woody stems + 28 curved 3D leaves)
    # ------------------------------------------------------------------
    bm_tw = bmesh.new()
    rng = random.Random(42)
    # Main woody stem along +Z/+Y
    bmesh.ops.create_cone(
        bm_tw, cap_ends=True, segments=5, radius1=0.014, radius2=0.004, depth=0.72,
        matrix=Matrix.Translation((0.0, 0.0, 0.36)),
    )
    for f in bm_tw.faces:
        f.material_index = 0

    # 3 side sub-twigs + 28 curved ovate leaves
    sub_stems = [
        (Vector((0.0, 0.0, 0.20)), Vector((0.24, 0.10, 0.48))),
        (Vector((0.0, 0.0, 0.36)), Vector((-0.26, -0.08, 0.64))),
        (Vector((0.0, 0.0, 0.50)), Vector((0.12, -0.24, 0.78))),
    ]
    for p0, p1 in sub_stems:
        vec = p1 - p0
        mid = 0.5 * (p0 + p1)
        rot = vec.to_track_quat("Z", "Y").to_matrix().to_4x4()
        ret = bmesh.ops.create_cone(bm_tw, cap_ends=True, segments=4, radius1=0.007, radius2=0.003, depth=vec.length, matrix=Matrix.Translation(mid) @ rot)
        for v in ret["verts"]:
            for f in v.link_faces:
                f.material_index = 0

    # Populate leaves spirally along main stem and sub-stems
    stem_axes = [(Vector((0, 0, 0.12)), Vector((0, 0, 0.72)))] + sub_stems
    for idx_s, (sa, sb) in enumerate(stem_axes):
        n_lv = 9 if idx_s == 0 else 6
        for k in range(n_lv):
            t = (k + 0.5) / n_lv
            pos = sa.lerp(sb, t)
            az = k * 2.399 + idx_s * 1.1  # golden-angle phyllotaxy!
            elev = rng.uniform(0.25, 0.85)
            ldir = Vector((math.cos(az) * math.cos(elev), math.sin(az) * math.cos(elev), math.sin(elev)))
            up_h = Vector((-math.sin(az) * 0.25, math.cos(az) * 0.25, 1.0))
            llen = rng.uniform(0.14, 0.23)
            lwid = llen * rng.uniform(0.52, 0.68)
            _add_curved_3d_leaf(bm_tw, pos, ldir, up_h, llen, lwid, arch_rad=rng.uniform(0.2, 0.5), mat_idx=1)

    bmesh.ops.recalc_face_normals(bm_tw, faces=bm_tw.faces)
    me_tw = bpy.data.meshes.new("Proto_TreeTwig_Mesh")
    bm_tw.to_mesh(me_tw)
    bm_tw.free()
    me_tw.shade_smooth()
    me_tw.materials.append(mats["tree_bark"])
    me_tw.materials.append(mats["leaf_botanical"])
    proto_twig = bpy.data.objects.new("Proto_TreeTwig", me_tw)
    proto_twig.location = hide_pos
    link_obj(proto_twig, col_proto)

    # ------------------------------------------------------------------
    # 2. Boxwood Hedge Sprig Prototype (~0.11m shoot with 10 small cupped leaves)
    # ------------------------------------------------------------------
    bm_bx = bmesh.new()
    for k in range(10):
        t = (k + 0.3) / 10.0
        pos = Vector((0.0, 0.0, t * 0.085))
        az = k * 2.4
        elev = 0.35 + 0.45 * t
        ldir = Vector((math.cos(az) * math.cos(elev), math.sin(az) * math.cos(elev), math.sin(elev)))
        _add_curved_3d_leaf(bm_bx, pos, ldir, Vector((0, 0, 1)), 0.045, 0.030, arch_rad=0.35, mat_idx=0)
    bmesh.ops.recalc_face_normals(bm_bx, faces=bm_bx.faces)
    me_bx = bpy.data.meshes.new("Proto_BoxwoodSprig_Mesh")
    bm_bx.to_mesh(me_bx)
    bm_bx.free()
    me_bx.shade_smooth()
    me_bx.materials.append(mats["boxwood"])
    proto_boxwood = bpy.data.objects.new("Proto_BoxwoodSprig", me_bx)
    proto_boxwood.location = hide_pos + Vector((2.0, 0.0, 0.0))
    link_obj(proto_boxwood, col_proto)

    # ------------------------------------------------------------------
    # 3. 3D Meadow Grass Clump Prototype (14 lush curved tapered 3D blades across 0.20m tuft)
    # ------------------------------------------------------------------
    bm_gr = bmesh.new()
    rng_g = random.Random(108)
    for k in range(14):
        az = (2.0 * math.pi * k / 14.0) + rng_g.uniform(-0.22, 0.22)
        r_off = rng_g.uniform(0.01, 0.11)
        bx = r_off * math.cos(az)
        by = r_off * math.sin(az)
        h_blade = rng_g.uniform(0.08, 0.16)
        lean = rng_g.uniform(0.035, 0.085)
        w_base = 0.011
        dx, dy = math.cos(az), math.sin(az)
        sx, sy = -dy, dx

        v0l = bm_gr.verts.new((bx - sx * w_base, by - sy * w_base, 0.0))
        v0r = bm_gr.verts.new((bx + sx * w_base, by + sy * w_base, 0.0))
        v1l = bm_gr.verts.new((bx + dx * lean * 0.45 - sx * w_base * 0.65, by + dy * lean * 0.45 - sy * w_base * 0.65, h_blade * 0.55))
        v1r = bm_gr.verts.new((bx + dx * lean * 0.45 + sx * w_base * 0.65, by + dy * lean * 0.45 + sy * w_base * 0.65, h_blade * 0.55))
        vtip = bm_gr.verts.new((bx + dx * lean, by + dy * lean, h_blade))
        bm_gr.faces.new([v0l, v0r, v1r, v1l])
        bm_gr.faces.new([v1l, v1r, vtip])

    bmesh.ops.recalc_face_normals(bm_gr, faces=bm_gr.faces)
    me_gr = bpy.data.meshes.new("Proto_GrassClump_Mesh")
    bm_gr.to_mesh(me_gr)
    bm_gr.free()
    me_gr.shade_smooth()
    me_gr.materials.append(mats["grass_blade"])
    proto_grass = bpy.data.objects.new("Proto_GrassClump", me_gr)
    proto_grass.location = hide_pos + Vector((4.0, 0.0, 0.0))
    link_obj(proto_grass, col_proto)

    return {
        "twig": proto_twig,
        "boxwood": proto_boxwood,
        "grass": proto_grass,
    }


def make_foliage_gn_group(name, proto_obj, density, scale_min, scale_max, keep_base=False, wind_amp=0.06, align_normal=True):
    """
    Create a Geometry Nodes group that distributes & GPU-instances a 3D botanical prototype
    across surface faces with organic scale variation and animated wind breeze!
    """
    if name in bpy.data.node_groups:
        bpy.data.node_groups.remove(bpy.data.node_groups[name])
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    n_in = ng.nodes.new("NodeGroupInput")
    n_out = ng.nodes.new("NodeGroupOutput")

    dist = ng.nodes.new("GeometryNodeDistributePointsOnFaces")
    dist.distribute_method = "RANDOM"
    dist.inputs["Density"].default_value = density
    ng.links.new(n_in.outputs["Geometry"], dist.inputs["Mesh"])

    obj_info = ng.nodes.new("GeometryNodeObjectInfo")
    obj_info.transform_space = "ORIGINAL"
    obj_info.inputs["Object"].default_value = proto_obj
    obj_info.inputs["As Instance"].default_value = True

    inst = ng.nodes.new("GeometryNodeInstanceOnPoints")
    ng.links.new(dist.outputs["Points"], inst.inputs["Points"])
    ng.links.new(obj_info.outputs["Geometry"], inst.inputs["Instance"])

    # Random scale variation
    rnd_sc = ng.nodes.new("FunctionNodeRandomValue")
    rnd_sc.data_type = "FLOAT"
    rnd_sc.inputs[2].default_value = scale_min
    rnd_sc.inputs[3].default_value = scale_max
    rnd_sc.inputs[8].default_value = 17

    comb_sc = ng.nodes.new("ShaderNodeCombineXYZ")
    ng.links.new(rnd_sc.outputs[1], comb_sc.inputs["X"])
    ng.links.new(rnd_sc.outputs[1], comb_sc.inputs["Y"])
    ng.links.new(rnd_sc.outputs[1], comb_sc.inputs["Z"])
    ng.links.new(comb_sc.outputs["Vector"], inst.inputs["Scale"])

    # Rotation: surface normal rotation + random yaw/tilt + gentle animated wind sway!
    time_n = ng.nodes.new("GeometryNodeInputSceneTime")
    pos_n = ng.nodes.new("GeometryNodeInputPosition")
    sep_p = ng.nodes.new("ShaderNodeSeparateXYZ")
    ng.links.new(pos_n.outputs["Position"], sep_p.inputs["Vector"])

    # Wind phase = Seconds * 1.6 + X * 0.35 + Y * 0.25
    m_t = ng.nodes.new("ShaderNodeMath"); m_t.operation = "MULTIPLY"; m_t.inputs[1].default_value = 1.6
    ng.links.new(time_n.outputs["Seconds"], m_t.inputs[0])
    m_x = ng.nodes.new("ShaderNodeMath"); m_x.operation = "MULTIPLY"; m_x.inputs[1].default_value = 0.35
    ng.links.new(sep_p.outputs["X"], m_x.inputs[0])
    add_ph = ng.nodes.new("ShaderNodeMath"); add_ph.operation = "ADD"
    ng.links.new(m_t.outputs["Value"], add_ph.inputs[0])
    ng.links.new(m_x.outputs["Value"], add_ph.inputs[1])
    sin_w = ng.nodes.new("ShaderNodeMath"); sin_w.operation = "SINE"
    ng.links.new(add_ph.outputs["Value"], sin_w.inputs[0])
    mul_w = ng.nodes.new("ShaderNodeMath"); mul_w.operation = "MULTIPLY"; mul_w.inputs[1].default_value = wind_amp
    ng.links.new(sin_w.outputs["Value"], mul_w.inputs[0])

    rnd_rot = ng.nodes.new("FunctionNodeRandomValue")
    rnd_rot.data_type = "FLOAT_VECTOR"
    spread = 0.42 if align_normal else 0.18
    rnd_rot.inputs[0].default_value = (-spread, -spread, -math.pi)
    rnd_rot.inputs[1].default_value = (spread, spread, math.pi)
    rnd_rot.inputs[8].default_value = 93

    comb_wind = ng.nodes.new("ShaderNodeCombineXYZ")
    ng.links.new(mul_w.outputs["Value"], comb_wind.inputs["X"])
    ng.links.new(mul_w.outputs["Value"], comb_wind.inputs["Y"])

    v_add = ng.nodes.new("ShaderNodeVectorMath")
    v_add.operation = "ADD"
    ng.links.new(rnd_rot.outputs[0], v_add.inputs[0])
    ng.links.new(comb_wind.outputs["Vector"], v_add.inputs[1])

    eul_to_rot = ng.nodes.new("FunctionNodeEulerToRotation")
    ng.links.new(v_add.outputs["Vector"], eul_to_rot.inputs["Euler"])

    if align_normal:
        rot_comb = ng.nodes.new("FunctionNodeRotateRotation")
        ng.links.new(dist.outputs["Rotation"], rot_comb.inputs["Rotation"])
        ng.links.new(eul_to_rot.outputs["Rotation"], rot_comb.inputs["Rotate By"])
        ng.links.new(rot_comb.outputs["Rotation"], inst.inputs["Rotation"])
    else:
        ng.links.new(eul_to_rot.outputs["Rotation"], inst.inputs["Rotation"])

    if keep_base:
        join = ng.nodes.new("GeometryNodeJoinGeometry")
        ng.links.new(n_in.outputs["Geometry"], join.inputs["Geometry"])
        ng.links.new(inst.outputs["Instances"], join.inputs["Geometry"])
        ng.links.new(join.outputs["Geometry"], n_out.inputs["Geometry"])
    else:
        ng.links.new(inst.outputs["Instances"], n_out.inputs["Geometry"])

    return ng


def _apply_gn_modifier(obj, ng):
    mod = obj.modifiers.new(name=ng.name, type="NODES")
    mod.node_group = ng
    return mod


def make_estate_tree(name, x, y, z, scale, seed, col_trees, mats, gn_tree_leaves):
    """
    Build a realistic multi-order branching hardwood estate tree:
    - Fluted root buttresses -> curved organic trunk -> 6 limbs -> 18 boughs -> 36 outer branches
    - Lightweight crown emitter mesh replaced at render/viewport by 1,200+ instanced 3D leafy twigs (~33,000 real leaves!)
    """
    rng = random.Random(seed)
    bm_bark = bmesh.new()
    bm_emitter = bmesh.new()

    trunk_h = 3.1 * scale
    r_base = 0.44 * scale
    r_top = 0.24 * scale

    # Fluted root buttress flares at ground contact
    for ir in range(5):
        ra = (2.0 * math.pi * ir / 5.0) + rng.uniform(-0.2, 0.2)
        p0 = Vector((x + math.cos(ra) * r_base * 1.45, y + math.sin(ra) * r_base * 1.45, z - 0.05))
        p1 = Vector((x + math.cos(ra) * r_base * 0.45, y + math.sin(ra) * r_base * 0.45, z + 0.85 * scale))
        vec = p1 - p0
        rot = vec.to_track_quat("Z", "Y").to_matrix().to_4x4()
        bmesh.ops.create_cone(bm_bark, cap_ends=True, segments=6, radius1=r_base * 0.42, radius2=r_base * 0.18, depth=vec.length, matrix=Matrix.Translation(0.5 * (p0 + p1)) @ rot)

    # Multi-segment slightly curved trunk
    lean_x = rng.uniform(-0.32, 0.32) * scale
    lean_y = rng.uniform(-0.32, 0.32) * scale
    p_mid = Vector((x + lean_x * 0.45, y + lean_y * 0.45, z + trunk_h * 0.52))
    p_top = Vector((x + lean_x, y + lean_y, z + trunk_h))

    for pa, pb, ra, rb in ((Vector((x, y, z)), p_mid, r_base, r_base * 0.72), (p_mid, p_top, r_base * 0.72, r_top)):
        vec = pb - pa
        rot = vec.to_track_quat("Z", "Y").to_matrix().to_4x4()
        bmesh.ops.create_cone(bm_bark, cap_ends=True, segments=10, radius1=ra, radius2=rb, depth=vec.length * 1.04, matrix=Matrix.Translation(0.5 * (pa + pb)) @ rot)

    # 6 primary limbs -> 3 secondary boughs -> 2 tertiary outer branches + crown emitter shells
    n_limbs = 6
    for i in range(n_limbs):
        ang = (2.0 * math.pi * i / n_limbs) + rng.uniform(-0.22, 0.22)
        b_len = rng.uniform(3.1, 4.3) * scale
        tilt = rng.uniform(0.58, 0.90)
        dir_v = Vector((math.cos(ang) * math.sin(tilt), math.sin(ang) * math.sin(tilt), math.cos(tilt))).normalized()
        p_start = p_top - Vector((0, 0, rng.uniform(0.15, 0.65) * scale))
        p_end = p_start + dir_v * b_len
        rot = dir_v.to_track_quat("Z", "Y").to_matrix().to_4x4()
        bmesh.ops.create_cone(bm_bark, cap_ends=True, segments=8, radius1=r_top * 0.68, radius2=r_top * 0.26, depth=b_len, matrix=Matrix.Translation(0.5 * (p_start + p_end)) @ rot)

        for f_idx in range(3):
            p_fork = p_start.lerp(p_end, 0.38 + 0.28 * f_idx)
            fang = ang + rng.uniform(-0.85, 0.85)
            ftilt = rng.uniform(0.32, 0.88)
            fdir = Vector((math.cos(fang) * math.sin(ftilt), math.sin(fang) * math.sin(ftilt), math.cos(ftilt))).normalized()
            flen = rng.uniform(1.6, 2.5) * scale
            fend = p_fork + fdir * flen
            frot = fdir.to_track_quat("Z", "Y").to_matrix().to_4x4()
            bmesh.ops.create_cone(bm_bark, cap_ends=True, segments=6, radius1=r_top * 0.26, radius2=r_top * 0.08, depth=flen, matrix=Matrix.Translation(0.5 * (p_fork + fend)) @ frot)

            # Tertiary outer branches + foliage emitter cloud shells (emitter itself is replaced by 3D twigs!)
            for t_idx in range(2):
                pt0 = p_fork.lerp(fend, 0.55 + 0.38 * t_idx)
                tang = fang + rng.uniform(-0.7, 0.7)
                ttilt = rng.uniform(0.25, 0.95)
                tdir = Vector((math.cos(tang) * math.sin(ttilt), math.sin(tang) * math.sin(ttilt), math.cos(ttilt))).normalized()
                tlen = rng.uniform(0.9, 1.5) * scale
                pt1 = pt0 + tdir * tlen
                trot = tdir.to_track_quat("Z", "Y").to_matrix().to_4x4()
                bmesh.ops.create_cone(bm_bark, cap_ends=True, segments=5, radius1=r_top * 0.10, radius2=r_top * 0.03, depth=tlen, matrix=Matrix.Translation(0.5 * (pt0 + pt1)) @ trot)

                # Emitter puff at branch tip
                rad_e = rng.uniform(0.95, 1.45) * scale
                bmesh.ops.create_icosphere(bm_emitter, subdivisions=1, radius=rad_e, matrix=Matrix.Translation(pt1) @ Matrix.Diagonal((1.15, 1.10, 0.78, 1.0)))

    # Central upper crown emitter shells
    for _ in range(5):
        c_pos = p_top + Vector((rng.uniform(-1.8, 1.8) * scale, rng.uniform(-1.8, 1.8) * scale, rng.uniform(2.6, 4.6) * scale))
        bmesh.ops.create_icosphere(bm_emitter, subdivisions=1, radius=rng.uniform(1.2, 1.7) * scale, matrix=Matrix.Translation(c_pos) @ Matrix.Diagonal((1.15, 1.15, 0.80, 1.0)))

    o_bk = create_mesh_object(f"{name}_Trunk", bm_bark, col_trees, mat=mats["tree_bark"], smooth=True)
    o_em = create_mesh_object(f"{name}_Canopy", bm_emitter, col_trees, mat=mats["leaf_botanical"], smooth=False)
    _apply_gn_modifier(o_em, gn_tree_leaves)
    return [o_bk, o_em]


def build_landscape_and_forecourt(mats):
    """Build Estate Grounds, Cobblestone Forecourt, 3D Grass Lawns, 3D Leafy Boxwoods, and Botanical Trees."""
    col_land = get_or_create_collection("06_Landscape_Water")
    col_trees = get_or_create_collection("07_Trees_Foliage")
    col_det = get_or_create_collection("05_Architectural_Details")

    # Build shared 3D botanical prototypes + LOD-tuned Geometry Nodes instancers
    protos = build_botanical_prototypes(mats)
    gn_tree = make_foliage_gn_group("GN_TreeBotanicalLeaves", protos["twig"], density=4.2, scale_min=0.95, scale_max=1.55, keep_base=False, wind_amp=0.045, align_normal=True)
    gn_tree_far = make_foliage_gn_group("GN_TreeBotanicalLeaves_Far", protos["twig"], density=2.2, scale_min=1.05, scale_max=1.65, keep_base=False, wind_amp=0.035, align_normal=True)
    gn_boxwood = make_foliage_gn_group("GN_Boxwood3DLeaves", protos["boxwood"], density=68.0, scale_min=1.05, scale_max=1.55, keep_base=True, wind_amp=0.015, align_normal=True)
    gn_grass = make_foliage_gn_group("GN_Real3DGrass", protos["grass"], density=22.0, scale_min=0.85, scale_max=1.45, keep_base=True, wind_amp=0.075, align_normal=False)

    # ==================================================================
    # 1. PARKLAND GROUND TERRAIN + CAMERA-FRUSTUM 3D BLADE LAWN BEDS
    # ==================================================================
    bm_grass = bmesh.new()
    add_box_to_bm(bm_grass, -240.0, 240.0, -240.0, 6.5, -0.35, -0.04)
    add_box_to_bm(bm_grass, -240.0, -12.8, 6.5, 240.0, -0.35, -0.04)
    add_box_to_bm(bm_grass, 12.8, 240.0, 6.5, 240.0, -0.35, -0.04)
    add_box_to_bm(bm_grass, -12.8, 12.8, 31.0, 240.0, -0.35, -0.04)
    create_mesh_object("Parkland_Lawn_Ground", bm_grass, col_land, mat=mats["lawn_grass"], smooth=False)

    # Focused 3D Grass Blade Lawn Patches on visible verges & courtyard garden (~620 m^2 -> crisp & fast!)
    bm_near_lawn = bmesh.new()
    for xa, xb, ya, yb in (
        (-36.0, -28.5, -36.0, -4.0),   # Left forecourt lawn border
        (28.5, 36.0, -36.0, -4.0),     # Right forecourt lawn border
        (-22.0, -6.7, -54.0, -46.0),   # Front-left approach verge
        (6.7, 22.0, -54.0, -46.0),     # Front-right approach verge
        (-18.0, 18.0, 40.5, 48.0),     # Rear garden lawn behind terrace
    ):
        v0 = bm_near_lawn.verts.new((xa, ya, -0.032))
        v1 = bm_near_lawn.verts.new((xb, ya, -0.032))
        v2 = bm_near_lawn.verts.new((xb, yb, -0.032))
        v3 = bm_near_lawn.verts.new((xa, yb, -0.032))
        bm_near_lawn.faces.new([v0, v1, v2, v3])
    o_near_lawn = create_mesh_object("Parkland_3DGrass_Beds", bm_near_lawn, col_land, mat=mats["lawn_grass"], smooth=False)
    _apply_gn_modifier(o_near_lawn, gn_grass)

    # ==================================================================
    # 2. FRONT COBBLESTONE MOTOR COURT & GRANITE CURBS
    # ==================================================================
    make_box("Forecourt_Cobblestone_Main", -28.5, 28.5, -46.0, -6.7, -0.04, 0.01, col_land, mat=mats["cobblestone"])
    make_box("Forecourt_PorteApron", -13.0, 13.0, -7.2, -5.6, -0.04, 0.01, col_land, mat=mats["cobblestone"])
    make_box("Driveway_Approach", -6.5, 6.5, -85.0, -45.8, -0.04, 0.01, col_land, mat=mats["cobblestone"])
    for sx, tag in ((-1, "L"), (1, "R")):
        make_box(f"Driveway_Curb_{tag}", sx * 6.5 - 0.15, sx * 6.5 + 0.15, -85.0, -45.8, 0.0, 0.12, col_land, mat=mats["limestone_trim"])

    # Grand Estate Entry Gate Piers, Glowing Gate Lanterns & Open Ornate Wrought-Iron Gates (Y = -46.8m)
    for sx, tag in ((-1, "L"), (1, "R")):
        gx = sx * 7.2
        make_box(f"EstateGate_PierBase_{tag}", gx - 0.68, gx + 0.68, -47.48, -46.12, 0.0, 0.45, col_det, mat=mats["marble_nero"], bevel=0.015)
        make_box(f"EstateGate_PierShaft_{tag}", gx - 0.58, gx + 0.58, -47.38, -46.22, 0.45, 3.25, col_det, mat=mats["limestone_trim"], bevel=0.02)
        make_box(f"EstateGate_PierCap_{tag}", gx - 0.72, gx + 0.72, -47.52, -46.08, 3.25, 3.55, col_det, mat=mats["limestone_trim"], bevel=0.02)
        # Gate Pier Lantern
        make_box(f"EstateGate_LanternBase_{tag}", gx - 0.24, gx + 0.24, -47.04, -46.56, 3.55, 3.72, col_det, mat=mats["bronze_dark"])
        make_box(f"EstateGate_LanternGlow_{tag}", gx - 0.17, gx + 0.17, -46.97, -46.63, 3.72, 4.18, col_det, mat=mats["lantern_glow"])
        make_box(f"EstateGate_LanternCap_{tag}", gx - 0.28, gx + 0.28, -47.08, -46.52, 4.18, 4.30, col_det, mat=mats["bronze_dark"])
        # Flanking Low Limestone Estate Boundary Wall extending outward
        wx0, wx1 = (gx + 0.68, 28.0) if sx > 0 else (-28.0, gx - 0.68)
        make_box(f"EstateBoundary_Wall_{tag}", wx0, wx1, -47.10, -46.50, 0.0, 1.65, col_det, mat=mats["limestone_ashlar"], bevel=0.015)
        make_box(f"EstateBoundary_Cap_{tag}", wx0, wx1, -47.18, -46.42, 1.65, 1.80, col_det, mat=mats["limestone_trim"], bevel=0.012)
        # Open Ornate Wrought-Iron Gate Leaf swung 82 deg inward along driveway
        bm_gt = bmesh.new()
        leaf_len = 5.4
        add_box_to_bm(bm_gt, -0.05, 0.05, 0.0, leaf_len, 0.15, 0.25)
        add_box_to_bm(bm_gt, -0.05, 0.05, 0.0, leaf_len, 2.55, 2.66)
        add_box_to_bm(bm_gt, -0.05, 0.05, 0.0, leaf_len, 1.25, 1.32)
        for ib in range(22):
            by = 0.18 + ib * (leaf_len - 0.30) / 21.0
            add_box_to_bm(bm_gt, -0.025, 0.025, by - 0.02, by + 0.02, 0.15, 2.78)
        o_gt = create_mesh_object(f"EstateGate_Leaf_{tag}", bm_gt, col_det, mat=mats["bronze_dark"], smooth=False)
        o_gt.location = (sx * 6.55, -46.8, 0.0)
        o_gt.rotation_euler = (0.0, 0.0, math.radians(-8.0 * sx))

    # ==================================================================
    # 3. CENTRAL FOUNTAIN ISLAND BASIN & OUTER 3D BOXWOOD PARTERRES
    # ==================================================================
    make_box("FrontFountain_Curb", -5.25, 5.25, -17.45, -14.15, 0.0, 0.14, col_land, mat=mats["limestone_trim"], bevel=0.015)

    bm_fh = bmesh.new()
    add_box_to_bm(bm_fh, -5.05, 5.05, -17.25, -16.55, 0.12, 0.66)
    add_box_to_bm(bm_fh, -5.05, 5.05, -15.05, -14.35, 0.12, 0.66)
    add_box_to_bm(bm_fh, -5.05, -4.25, -16.55, -15.05, 0.12, 0.66)
    add_box_to_bm(bm_fh, 4.25, 5.05, -16.55, -15.05, 0.12, 0.66)
    o_fh = create_mesh_object("FrontFountain_HedgeBorder", bm_fh, col_land, mat=mats["boxwood"], smooth=False)
    add_bevel(o_fh, width=0.05, segments=2)

    bm_fb = bmesh.new()
    add_box_to_bm(bm_fb, -4.25, 4.25, -16.55, -16.32, 0.0, 0.42)
    add_box_to_bm(bm_fb, -4.25, 4.25, -15.28, -15.05, 0.0, 0.42)
    add_box_to_bm(bm_fb, -4.25, -4.02, -16.32, -15.28, 0.0, 0.42)
    add_box_to_bm(bm_fb, 4.02, 4.25, -16.32, -15.28, 0.0, 0.42)
    create_mesh_object("FrontFountain_BasinWall", bm_fb, col_land, mat=mats["limestone_trim"], smooth=False)
    make_box("FrontFountain_TileFloor", -4.05, 4.05, -16.35, -15.25, 0.0, 0.08, col_land, mat=mats["pool_tile"])
    # Note: Physical wave mesh & ballistic fountains for FrontFountain + CourtPool are built in 08_water_physics.py!

    # Outer Front Parterre Hedge Island
    make_box("OuterIsland_Curb", -6.10, 6.10, -23.30, -20.10, 0.0, 0.15, col_land, mat=mats["limestone_trim"], bevel=0.03)
    for idx, (xa, xb) in enumerate(((-5.65, -2.05), (-1.80, 1.80), (2.05, 5.65))):
        make_box(f"OuterIsland_Hedge_{idx+1}", xa, xb, -22.85, -20.55, 0.15, 0.78, col_land, mat=mats["boxwood"], bevel=0.06)

    # ==================================================================
    # 4. FLANKING FACADE BOXWOODS, TOPIARY CYPRESSES & WING PARAPETS
    # ==================================================================
    for sign, side in ((-1, "L"), (1, "R")):
        xa, xb = (6.6, 16.5) if sign > 0 else (-16.5, -6.6)
        make_box(f"FrontBorder_Hedge_{side}", xa, xb, -14.2, -13.1, 0.0, 0.56, col_land, mat=mats["boxwood"], bevel=0.06)
        xc0, xc1 = (17.5, 28.5) if sign > 0 else (-28.5, -17.5)
        make_box(f"FrontCorner_LawnCurb_{side}", xc0, xc1, -24.5, -16.0, 0.0, 0.16, col_land, mat=mats["limestone_trim"], bevel=0.02)
        make_box(f"FrontCorner_Hedge_{side}", xc0 + 0.4, xc1 - 0.4, -23.8, -16.7, 0.16, 0.80, col_land, mat=mats["boxwood"], bevel=0.08)

        for idx_c, tx in enumerate((sign * 5.95, sign * 17.35, sign * 21.35)):
            ty = -7.35 if abs(tx) > 10.0 else -7.55
            make_box(f"FrontUrn_{side}_{idx_c+1}", tx - 0.24, tx + 0.24, ty - 0.24, ty + 0.24, 0.0, 0.45, col_det, mat=mats["bronze_dark"], bevel=0.02)
            bm_c = bmesh.new()
            bmesh.ops.create_cone(bm_c, cap_ends=True, segments=12, radius1=0.33, radius2=0.05, depth=1.52, matrix=Matrix.Translation((tx, ty, 1.20)))
            create_mesh_object(f"FrontCypress_{side}_{idx_c+1}", bm_c, col_land, mat=mats["boxwood"], smooth=True)

        xr0, xr1 = (22.4, 26.8) if sign > 0 else (-26.8, -22.4)
        make_box(f"SideExt_RoofHedge_{side}", xr0 + 0.35, xr1 - 0.35, -5.1, 13.5, 4.65, 5.22, col_land, mat=mats["boxwood"], bevel=0.06)
        # Perimeter estate garden hedge screening the far left/right horizon under trees (Image 3 & 5!)
        xh0, xh1 = (26.8, 56.0) if sign > 0 else (-56.0, -26.8)
        make_box(f"PerimeterHorizon_Hedge_{side}", xh0, xh1, -2.5, -1.2, 0.0, 1.55, col_land, mat=mats["boxwood"], bevel=0.08)

    # Attach 3D Boxwood Leaf Geometry Nodes modifier to EVERY hedge, boxwood, cypress & planter foliage in the scene!
    for obj in list(bpy.data.objects):
        if obj.type == "MESH" and any(k in obj.name for k in ("Hedge", "Boxwood", "Cypress", "Juliet_GF")):
            if obj.name.endswith("_Foliage") or any(k in obj.name for k in ("Hedge", "Boxwood", "Cypress")):
                _apply_gn_modifier(obj, gn_boxwood)

    # ==================================================================
    # 5. MATURE BOTANICAL TREES WITH 3D LEAF INSTANCING
    # ==================================================================
    tree_specs = [
        ("Tree_West_1", -30.5, -13.0, 0.0, 1.80, 101),
        ("Tree_West_2", -33.5, 0.5, 0.0, 2.05, 102),
        ("Tree_West_3", -31.5, 15.0, 0.0, 1.90, 103),
        ("Tree_West_4", -32.5, 29.5, 0.0, 1.90, 104),
        ("Tree_West_5", -27.0, 41.5, 0.0, 1.70, 105),
        ("Tree_East_1", 30.5, -13.0, 0.0, 1.78, 201),
        ("Tree_East_2", 33.5, 1.0, 0.0, 2.08, 202),
        ("Tree_East_3", 31.5, 16.0, 0.0, 1.90, 203),
        ("Tree_East_4", 32.5, 30.0, 0.0, 1.90, 204),
        ("Tree_East_5", 27.5, 41.5, 0.0, 1.75, 205),
        ("Tree_Rear_1", -17.5, 45.5, -0.5, 1.55, 301),
        ("Tree_Rear_2", -8.0, 48.0, -0.6, 1.48, 302),
        ("Tree_Rear_3", 1.5, 49.0, -0.6, 1.52, 303),
        ("Tree_Rear_4", 10.5, 47.5, -0.6, 1.48, 304),
        ("Tree_Rear_5", 19.0, 45.0, -0.5, 1.55, 305),
        ("Tree_Rear_Shrub1", -12.0, 42.5, -1.8, 1.15, 311),
        ("Tree_Rear_Shrub2", -3.0, 43.0, -1.9, 1.15, 312),
        ("Tree_Rear_Shrub3", 5.5, 43.0, -1.9, 1.15, 313),
        ("Tree_Rear_Shrub4", 13.5, 42.5, -1.8, 1.15, 314),
        ("Tree_Front_L", -26.0, -21.0, 0.0, 1.72, 401),
        ("Tree_Front_L_BG1", -42.0, -6.0, 0.0, 1.85, 411),
        ("Tree_Front_L_BG2", -48.0, 10.0, 0.0, 1.95, 412),
        ("Tree_Front_L_BG3", -42.0, 26.0, 0.0, 1.85, 413),
        ("Tree_Front_R_Hero", 24.5, -21.0, 0.0, 1.82, 402),
        ("Tree_Ave_L1", -13.5, -56.0, 0.0, 1.65, 403),
        ("Tree_Ave_R1", 13.5, -56.0, 0.0, 1.65, 404),
        ("Tree_Ave_L2", -14.5, -72.0, 0.0, 1.75, 405),
        ("Tree_Ave_R2", 14.5, -72.0, 0.0, 1.75, 406),
    ]
    for tname, tx, ty, tz, sc, sd in tree_specs:
        is_far = (abs(tx) > 38.0 or ty < -45.0 or ty > 44.0)
        make_estate_tree(tname, tx, ty, tz, sc, sd, col_trees, mats, gn_tree_far if is_far else gn_tree)

    return protos
