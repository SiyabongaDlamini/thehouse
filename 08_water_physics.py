"""Physics-driven Water Surface (FFT Ocean + Radial Splash Ripples) & Newtonian Ballistic Fountains."""

import math
import bpy
import bmesh
from mathutils import Matrix, Vector

from house_utils import (
    get_or_create_collection,
    create_mesh_object,
    link_obj,
    set_material,
)


def _make_subdivided_water_patch(bm, x0, x1, y0, y1, z, step=0.09):
    """Create a finely subdivided top-surface quad grid for physical wave displacement."""
    nx = max(2, int(round((x1 - x0) / step)))
    ny = max(2, int(round((y1 - y0) / step)))
    grid = []
    for iy in range(ny + 1):
        ty = y0 + (y1 - y0) * (iy / ny)
        row = []
        for ix in range(nx + 1):
            tx = x0 + (x1 - x0) * (ix / nx)
            row.append(bm.verts.new((tx, ty, z)))
        grid.append(row)
    for iy in range(ny):
        for ix in range(nx):
            bm.faces.new([grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]])


def _build_radial_ripple_gn(name, centers_xy, amp=0.018, wave_k=12.5, omega=9.5, decay=0.52):
    """
    Create a Geometry Nodes group that displaces water Z by superposed physical circular
    gravity-capillary waves radiating outward from each fountain splash point.
    """
    if name in bpy.data.node_groups:
        bpy.data.node_groups.remove(bpy.data.node_groups[name])
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    n_in = ng.nodes.new("NodeGroupInput")
    n_out = ng.nodes.new("NodeGroupOutput")
    pos = ng.nodes.new("GeometryNodeInputPosition")
    time_n = ng.nodes.new("GeometryNodeInputSceneTime")

    total_z = None
    for cx, cy in centers_xy:
        # r = length((x - cx, y - cy, 0))
        sub_c = ng.nodes.new("ShaderNodeVectorMath")
        sub_c.operation = "SUBTRACT"
        sub_c.inputs[1].default_value = (cx, cy, 0.0)
        ng.links.new(pos.outputs["Position"], sub_c.inputs[0])

        mul_xy = ng.nodes.new("ShaderNodeVectorMath")
        mul_xy.operation = "MULTIPLY"
        mul_xy.inputs[1].default_value = (1.0, 1.0, 0.0)
        ng.links.new(sub_c.outputs["Vector"], mul_xy.inputs[0])

        dist_r = ng.nodes.new("ShaderNodeVectorMath")
        dist_r.operation = "LENGTH"
        ng.links.new(mul_xy.outputs["Vector"], dist_r.inputs[0])

        # phase = k * r - omega * t
        kr = ng.nodes.new("ShaderNodeMath"); kr.operation = "MULTIPLY"; kr.inputs[1].default_value = wave_k
        ng.links.new(dist_r.outputs["Value"], kr.inputs[0])

        wt = ng.nodes.new("ShaderNodeMath"); wt.operation = "MULTIPLY"; wt.inputs[1].default_value = omega
        ng.links.new(time_n.outputs["Seconds"], wt.inputs[0])

        ph = ng.nodes.new("ShaderNodeMath"); ph.operation = "SUBTRACT"
        ng.links.new(kr.outputs["Value"], ph.inputs[0])
        ng.links.new(wt.outputs["Value"], ph.inputs[1])

        sin_p = ng.nodes.new("ShaderNodeMath"); sin_p.operation = "SINE"
        ng.links.new(ph.outputs["Value"], sin_p.inputs[0])

        # damping = exp(-decay * r)
        neg_dr = ng.nodes.new("ShaderNodeMath"); neg_dr.operation = "MULTIPLY"; neg_dr.inputs[1].default_value = -decay
        ng.links.new(dist_r.outputs["Value"], neg_dr.inputs[0])

        exp_d = ng.nodes.new("ShaderNodeMath"); exp_d.operation = "EXPONENT"
        ng.links.new(neg_dr.outputs["Value"], exp_d.inputs[0])

        w1 = ng.nodes.new("ShaderNodeMath"); w1.operation = "MULTIPLY"
        ng.links.new(sin_p.outputs["Value"], w1.inputs[0])
        ng.links.new(exp_d.outputs["Value"], w1.inputs[1])

        w_amp = ng.nodes.new("ShaderNodeMath"); w_amp.operation = "MULTIPLY"; w_amp.inputs[1].default_value = amp
        ng.links.new(w1.outputs["Value"], w_amp.inputs[0])

        if total_z is None:
            total_z = w_amp
        else:
            add_z = ng.nodes.new("ShaderNodeMath"); add_z.operation = "ADD"
            ng.links.new(total_z.outputs["Value"], add_z.inputs[0])
            ng.links.new(w_amp.outputs["Value"], add_z.inputs[1])
            total_z = add_z

    comb_off = ng.nodes.new("ShaderNodeCombineXYZ")
    ng.links.new(total_z.outputs["Value"], comb_off.inputs["Z"])

    set_pos = ng.nodes.new("GeometryNodeSetPosition")
    ng.links.new(n_in.outputs["Geometry"], set_pos.inputs["Geometry"])
    ng.links.new(comb_off.outputs["Vector"], set_pos.inputs["Offset"])
    ng.links.new(set_pos.outputs["Geometry"], n_out.inputs["Geometry"])
    return ng


def _build_ballistic_fountain_gn(name, drop_proto, target_height, spread_vel=0.38):
    """
    Create an analytical Newtonian projectile fountain solver in Geometry Nodes (g = 9.81 m/s^2):
      x(tau) = vx * tau
      y(tau) = vy * tau
      z(tau) = vz * tau - 0.5 * 9.81 * tau^2
    where tau = modulo(t + phase_offset, 2 * vz / 9.81).
    """
    if name in bpy.data.node_groups:
        bpy.data.node_groups.remove(bpy.data.node_groups[name])
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    n_in = ng.nodes.new("NodeGroupInput")
    n_out = ng.nodes.new("NodeGroupOutput")
    time_n = ng.nodes.new("GeometryNodeInputSceneTime")

    g = 9.81
    v_nom = math.sqrt(2.0 * g * target_height)

    # Random vertical launch speed vz in [0.68*v_nom, 1.04*v_nom]
    rnd_vz = ng.nodes.new("FunctionNodeRandomValue")
    rnd_vz.data_type = "FLOAT"
    rnd_vz.inputs[2].default_value = v_nom * 0.65
    rnd_vz.inputs[3].default_value = v_nom * 1.04
    rnd_vz.inputs[8].default_value = 101

    # Random radial speed vr in [0.02, spread_vel] & azimuth theta in [0, 2*pi]
    rnd_vr = ng.nodes.new("FunctionNodeRandomValue")
    rnd_vr.data_type = "FLOAT"
    rnd_vr.inputs[2].default_value = 0.02
    rnd_vr.inputs[3].default_value = spread_vel
    rnd_vr.inputs[8].default_value = 202

    rnd_th = ng.nodes.new("FunctionNodeRandomValue")
    rnd_th.data_type = "FLOAT"
    rnd_th.inputs[2].default_value = 0.0
    rnd_th.inputs[3].default_value = 2.0 * math.pi
    rnd_th.inputs[8].default_value = 303

    # Flight period T = 2 * vz / g
    t_flight = ng.nodes.new("ShaderNodeMath"); t_flight.operation = "MULTIPLY"; t_flight.inputs[1].default_value = 2.0 / g
    ng.links.new(rnd_vz.outputs[1], t_flight.inputs[0])

    # Random phase offset phi in [0, 4.0]s
    rnd_phi = ng.nodes.new("FunctionNodeRandomValue")
    rnd_phi.data_type = "FLOAT"
    rnd_phi.inputs[2].default_value = 0.0
    rnd_phi.inputs[3].default_value = 4.0
    rnd_phi.inputs[8].default_value = 404

    t_plus = ng.nodes.new("ShaderNodeMath"); t_plus.operation = "ADD"
    ng.links.new(time_n.outputs["Seconds"], t_plus.inputs[0])
    ng.links.new(rnd_phi.outputs[1], t_plus.inputs[1])

    tau = ng.nodes.new("ShaderNodeMath"); tau.operation = "MODULO"
    ng.links.new(t_plus.outputs["Value"], tau.inputs[0])
    ng.links.new(t_flight.outputs["Value"], tau.inputs[1])

    # vx = vr * cos(theta), vy = vr * sin(theta)
    cos_th = ng.nodes.new("ShaderNodeMath"); cos_th.operation = "COSINE"
    ng.links.new(rnd_th.outputs[1], cos_th.inputs[0])
    sin_th = ng.nodes.new("ShaderNodeMath"); sin_th.operation = "SINE"
    ng.links.new(rnd_th.outputs[1], sin_th.inputs[0])

    vx = ng.nodes.new("ShaderNodeMath"); vx.operation = "MULTIPLY"
    ng.links.new(rnd_vr.outputs[1], vx.inputs[0])
    ng.links.new(cos_th.outputs["Value"], vx.inputs[1])

    vy = ng.nodes.new("ShaderNodeMath"); vy.operation = "MULTIPLY"
    ng.links.new(rnd_vr.outputs[1], vy.inputs[0])
    ng.links.new(sin_th.outputs["Value"], vy.inputs[1])

    px = ng.nodes.new("ShaderNodeMath"); px.operation = "MULTIPLY"
    ng.links.new(vx.outputs["Value"], px.inputs[0])
    ng.links.new(tau.outputs["Value"], px.inputs[1])

    py = ng.nodes.new("ShaderNodeMath"); py.operation = "MULTIPLY"
    ng.links.new(vy.outputs["Value"], py.inputs[0])
    ng.links.new(tau.outputs["Value"], py.inputs[1])

    # pz = vz * tau - 4.905 * tau^2
    vz_tau = ng.nodes.new("ShaderNodeMath"); vz_tau.operation = "MULTIPLY"
    ng.links.new(rnd_vz.outputs[1], vz_tau.inputs[0])
    ng.links.new(tau.outputs["Value"], vz_tau.inputs[1])

    tau2 = ng.nodes.new("ShaderNodeMath"); tau2.operation = "MULTIPLY"
    ng.links.new(tau.outputs["Value"], tau2.inputs[0])
    ng.links.new(tau.outputs["Value"], tau2.inputs[1])

    gtau2 = ng.nodes.new("ShaderNodeMath"); gtau2.operation = "MULTIPLY"; gtau2.inputs[1].default_value = 0.5 * g
    ng.links.new(tau2.outputs["Value"], gtau2.inputs[0])

    pz = ng.nodes.new("ShaderNodeMath"); pz.operation = "SUBTRACT"
    ng.links.new(vz_tau.outputs["Value"], pz.inputs[0])
    ng.links.new(gtau2.outputs["Value"], pz.inputs[1])

    comb_pos = ng.nodes.new("ShaderNodeCombineXYZ")
    ng.links.new(px.outputs["Value"], comb_pos.inputs["X"])
    ng.links.new(py.outputs["Value"], comb_pos.inputs["Y"])
    ng.links.new(pz.outputs["Value"], comb_pos.inputs["Z"])

    set_pos = ng.nodes.new("GeometryNodeSetPosition")
    ng.links.new(n_in.outputs["Geometry"], set_pos.inputs["Geometry"])
    ng.links.new(comb_pos.outputs["Vector"], set_pos.inputs["Position"])

    # Instance glistening water droplets at each simulated particle position
    obj_info = ng.nodes.new("GeometryNodeObjectInfo")
    obj_info.transform_space = "ORIGINAL"
    obj_info.inputs["Object"].default_value = drop_proto
    obj_info.inputs["As Instance"].default_value = True

    inst = ng.nodes.new("GeometryNodeInstanceOnPoints")
    ng.links.new(set_pos.outputs["Geometry"], inst.inputs["Points"])
    ng.links.new(obj_info.outputs["Geometry"], inst.inputs["Instance"])

    rnd_sc = ng.nodes.new("FunctionNodeRandomValue")
    rnd_sc.data_type = "FLOAT"
    rnd_sc.inputs[2].default_value = 0.55
    rnd_sc.inputs[3].default_value = 1.65
    rnd_sc.inputs[8].default_value = 505

    comb_sc = ng.nodes.new("ShaderNodeCombineXYZ")
    ng.links.new(rnd_sc.outputs[1], comb_sc.inputs["X"])
    ng.links.new(rnd_sc.outputs[1], comb_sc.inputs["Y"])
    # Elongate droplet vertically slightly for motion-streak realism
    sc_z = ng.nodes.new("ShaderNodeMath"); sc_z.operation = "MULTIPLY"; sc_z.inputs[1].default_value = 2.1
    ng.links.new(rnd_sc.outputs[1], sc_z.inputs[0])
    ng.links.new(sc_z.outputs["Value"], comb_sc.inputs["Z"])
    ng.links.new(comb_sc.outputs["Vector"], inst.inputs["Scale"])

    ng.links.new(inst.outputs["Instances"], n_out.inputs["Geometry"])
    return ng


def _make_point_cloud_emitter(name, loc, n_points, col, gn_group):
    bm = bmesh.new()
    for i in range(n_points):
        bm.verts.new((0.0, 0.0, 0.0))
    me = bpy.data.meshes.new(f"{name}_Pts")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = Vector(loc)
    link_obj(ob, col)
    mod = ob.modifiers.new(name=gn_group.name, type="NODES")
    mod.node_group = gn_group
    return ob


def _add_ocean_displace(obj, spatial_size=6, wave_scale=0.065, wind=1.6):
    mod = obj.modifiers.new(name="OceanWaves", type="OCEAN")
    mod.geometry_mode = "DISPLACE"
    mod.spectrum = "PHILLIPS"
    mod.spatial_size = spatial_size
    mod.resolution = 10
    mod.viewport_resolution = 8
    mod.wave_scale = wave_scale
    mod.choppiness = 0.85
    mod.wind_velocity = wind
    drv = mod.driver_add("time").driver
    drv.expression = "frame / 24.0 * 1.15"
    return mod


def build_physical_water_and_fountains(mats):
    """Replace static water/cones with FFT Ocean + Radial Wave Ripples + Newtonian Ballistic Fountains."""
    col_water = get_or_create_collection("06_Landscape_Water")
    col_proto = get_or_create_collection("00_Botanical_Prototypes")

    # Remove legacy static water boxes & cone plumes created by 03_rear_courtyard_wings
    for obj in list(bpy.data.objects):
        if obj.name.startswith("CourtPool_Water") or obj.name.startswith("CourtFountain_Jet") or obj.name.startswith("FrontFountain_Water") or obj.name.startswith("FrontFountain_Jet"):
            bpy.data.objects.remove(obj, do_unlink=True)

    # 1. Build Water Droplet Prototype underground
    bm_dr = bmesh.new()
    bmesh.ops.create_icosphere(bm_dr, subdivisions=1, radius=0.018)
    me_dr = bpy.data.meshes.new("Proto_WaterDrop_Mesh")
    bm_dr.to_mesh(me_dr)
    bm_dr.free()
    me_dr.shade_smooth()
    me_dr.materials.append(mats["water_droplet"])
    proto_drop = bpy.data.objects.new("Proto_WaterDrop", me_dr)
    proto_drop.location = Vector((6.0, 0.0, -45.0))
    link_obj(proto_drop, col_proto)

    # ------------------------------------------------------------------
    # 2. SUNKEN COURTYARD POOL: Subdivided Wave Mesh + Ocean + 3-Jet Ripples
    # ------------------------------------------------------------------
    bm_cp = bmesh.new()
    _make_subdivided_water_patch(bm_cp, -3.42, 3.42, 12.18, 14.82, -3.60, step=0.09)
    _make_subdivided_water_patch(bm_cp, -2.30, 2.30, 14.82, 24.98, -3.60, step=0.09)
    _make_subdivided_water_patch(bm_cp, -3.42, 3.42, 24.98, 27.62, -3.60, step=0.09)
    bmesh.ops.remove_doubles(bm_cp, verts=bm_cp.verts, dist=0.002)
    court_water = create_mesh_object("CourtPool_Water_Physics", bm_cp, col_water, mat=mats["pool_water"], smooth=True)

    _add_ocean_displace(court_water, spatial_size=7, wave_scale=0.055, wind=1.5)
    gn_court_ripples = _build_radial_ripple_gn(
        "GN_CourtPool_Ripples",
        centers_xy=[(0.0, 13.6), (0.0, 19.9), (0.0, 26.2)],
        amp=0.022,
        wave_k=12.0,
        omega=9.5,
        decay=0.45,
    )
    mod_cr = court_water.modifiers.new(name="RadialSplashRipples", type="NODES")
    mod_cr.node_group = gn_court_ripples

    # ------------------------------------------------------------------
    # 3. FRONT FORECOURT FOUNTAIN BASIN: Subdivided Wave Mesh + Ocean + Ripples
    # ------------------------------------------------------------------
    bm_ff = bmesh.new()
    _make_subdivided_water_patch(bm_ff, -4.02, 4.02, -16.32, -15.28, 0.34, step=0.07)
    front_water = create_mesh_object("FrontFountain_Water_Physics", bm_ff, col_water, mat=mats["pool_water"], smooth=True)
    _add_ocean_displace(front_water, spatial_size=5, wave_scale=0.040, wind=1.4)
    gn_front_ripples = _build_radial_ripple_gn(
        "GN_FrontFountain_Ripples",
        centers_xy=[(-2.35, -15.80), (0.0, -15.80), (2.35, -15.80)],
        amp=0.018,
        wave_k=15.0,
        omega=10.5,
        decay=0.75,
    )
    mod_fr = front_water.modifiers.new(name="RadialSplashRipples", type="NODES")
    mod_fr.node_group = gn_front_ripples

    # ------------------------------------------------------------------
    # 4. NEWTONIAN BALLISTIC FOUNTAIN JETS + SURFACE SPLASH FOAM RINGS
    # ------------------------------------------------------------------
    gn_jet_tall = _build_ballistic_fountain_gn("GN_BallisticJet_Tall", proto_drop, target_height=3.45, spread_vel=0.42)
    gn_jet_mid = _build_ballistic_fountain_gn("GN_BallisticJet_Mid", proto_drop, target_height=2.75, spread_vel=0.35)
    gn_jet_front = _build_ballistic_fountain_gn("GN_BallisticJet_Front", proto_drop, target_height=2.45, spread_vel=0.30)

    # Courtyard 3 Newtonian Jets + Subtle Aerated Nozzle Core (no flat disc; droplets + ripples form natural splash!)
    for idx, (fy, gn_j) in enumerate(((13.6, gn_jet_mid), (19.9, gn_jet_tall), (26.2, gn_jet_mid))):
        _make_point_cloud_emitter(f"CourtBallisticJet_{idx+1}", (0.0, fy, -3.58), 2800, col_water, gn_j)
        bm_sp = bmesh.new()
        bmesh.ops.create_cone(bm_sp, cap_ends=True, segments=14, radius1=0.08, radius2=0.025, depth=1.95, matrix=Matrix.Translation((0.0, fy, -2.62)))
        create_mesh_object(f"CourtSplashFoam_{idx+1}", bm_sp, col_water, mat=mats["fountain_foam"], smooth=True)

    # Front Forecourt 3 Newtonian Jets + Aerated Nozzle Core
    for idx, (fx, gn_j, core_h) in enumerate(((-2.35, gn_jet_front, 1.45), (0.0, gn_jet_mid, 1.75), (2.35, gn_jet_front, 1.45))):
        _make_point_cloud_emitter(f"FrontBallisticJet_{idx+1}", (fx, -15.80, 0.35), 2000, col_water, gn_j)
        bm_sp = bmesh.new()
        bmesh.ops.create_cone(bm_sp, cap_ends=True, segments=12, radius1=0.065, radius2=0.022, depth=core_h, matrix=Matrix.Translation((fx, -15.80, 0.35 + core_h * 0.5)))
        create_mesh_object(f"FrontSplashFoam_{idx+1}", bm_sp, col_water, mat=mats["fountain_foam"], smooth=True)
