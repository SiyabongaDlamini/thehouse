"""Setup Golden-Hour GI Lighting, Compositor Optical FX, Animated Doors, and Pure Archviz Camera."""

import math
import bpy
from mathutils import Vector

from house_utils import get_or_create_collection, link_obj


def _add_point_light(name, loc, power, color, radius, col, animated_flicker=False, specular_fac=0.25):
    ldata = bpy.data.lights.new(name, type="POINT")
    ldata.energy = power
    ldata.color = color
    ldata.shadow_soft_size = radius
    ldata.specular_factor = specular_fac
    lobj = bpy.data.objects.new(name, ldata)
    lobj.location = loc
    link_obj(lobj, col)
    if animated_flicker:
        drv = ldata.driver_add("energy").driver
        drv.expression = f"{power} + {power * 0.22} * sin(frame * 0.48) + {power * 0.12} * cos(frame * 0.95)"
    return lobj


def _add_area_light(name, loc, rot_deg, size_x, size_y, power, color, col):
    ldata = bpy.data.lights.new(name, type="AREA")
    ldata.shape = "RECTANGLE"
    ldata.size = size_x
    ldata.size_y = size_y
    ldata.energy = power
    ldata.color = color
    lobj = bpy.data.objects.new(name, ldata)
    lobj.location = loc
    lobj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    link_obj(lobj, col)
    return lobj


def setup_world_and_lighting():
    """Configure Nishita golden-hour sky, crisp solar sun, GI probes, and warm architectural practicals."""
    scene = bpy.context.scene
    col_light = get_or_create_collection("08_Lighting_Cameras")

    for obj in list(bpy.data.objects):
        if obj.name.startswith("Sun_Preview"):
            bpy.data.objects.remove(obj, do_unlink=True)

    # 1. Physical Nishita Sky tuned to late-afternoon Golden Hour
    world = scene.world
    if world is None:
        world = bpy.data.worlds.new("World_GoldenHour")
        scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "NISHITA"
    sky.sun_disc = False
    sky.sun_elevation = math.radians(22.0)
    sky.sun_rotation = math.radians(-122.0)
    sky.altitude = 140.0
    sky.air_density = 1.05
    sky.dust_density = 0.80
    sky.ozone_density = 2.3

    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.38
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # 2. Primary Golden-Hour Sun Lamp (crisp natural 0.85 deg solar penumbra, rich warm golden sunlight)
    sun_data = bpy.data.lights.new("Sun_GoldenHour", type="SUN")
    sun_data.energy = 7.2
    sun_data.color = (1.0, 0.87, 0.70)
    sun_data.angle = math.radians(0.85)
    sun_obj = bpy.data.objects.new("Sun_GoldenHour", sun_data)
    shine_dir = Vector((0.76, 0.48, -0.42)).normalized()
    sun_obj.rotation_euler = (-shine_dir).to_track_quat("Z", "Y").to_euler()
    link_obj(sun_obj, col_light)

    # 3. Architectural Practical Warm Lights (2700K amber glow)
    amber = (1.0, 0.72, 0.36)
    warm_white = (1.0, 0.82, 0.56)

    _add_point_light("Light_PorteCochere_Main", (0.0, -9.65, 5.45), 620.0, amber, 0.45, col_light)
    for sx in (-3.72, 3.72):
        _add_point_light(f"Light_EntrySconce_{'L' if sx<0 else 'R'}", (sx, -7.45, 3.35), 140.0, amber, 0.25, col_light)

    for sx in (-19.35, 19.35):
        for off in (-2.15, 2.15):
            _add_point_light(f"Light_OuterPortal_{int(sx)}_{int(off)}", (sx + off, -7.15, 2.25), 95.0, amber, 0.2, col_light)

    # Main Hall Chandelier + Coffered Ceiling Fill
    _add_point_light("Light_MainHall_Chandelier", (0.0, -2.50, 5.40), 760.0, warm_white, 0.85, col_light, specular_fac=0.15)
    _add_area_light("Light_MainHall_SkyBounce", (0.0, -3.5, 0.4), (180, 0, 0), 5.5, 5.5, 160.0, warm_white, col_light)
    _add_area_light("Light_MainHall_TopWash", (0.0, -2.5, 8.2), (0, 0, 0), 6.0, 6.0, 180.0, warm_white, col_light)

    # Private Lounge Fireside Flicker & Executive Glow
    _add_point_light("Light_Lounge_Fireplace", (-4.45, 5.40, 0.75), 250.0, (1.0, 0.44, 0.12), 0.35, col_light, animated_flicker=True, specular_fac=0.02)
    _add_area_light("Light_Lounge_CeilingWash", (0.0, 5.40, 4.05), (0, 0, 0), 5.2, 5.0, 95.0, (1.0, 0.74, 0.42), col_light)
    _add_point_light("Light_UpperGallery_Warm", (0.0, 3.80, 7.60), 260.0, warm_white, 0.65, col_light, specular_fac=0.1)
    _add_point_light("Light_LowerGallery_Warm", (0.0, 6.80, -1.30), 260.0, warm_white, 0.65, col_light, specular_fac=0.1)

    # Flanking Wings Warm Window Backlights + Dedicated Interior Suite Lighting
    # East Wing: The Investor Room (X in [5.6, 12.5])
    _add_area_light("Light_InvestorRoom_Chandelier", (9.10, 0.30, 3.00), (0, 0, 0), 1.4, 4.4, 340.0, warm_white, col_light)
    _add_point_light("Light_InvestorRoom_Fill", (7.60, 0.30, 2.60), 180.0, amber, 0.75, col_light, specular_fac=0.08)

    # West Wing: The Innovation & Collaboration Suite (X in [-12.5, -5.6])
    _add_area_light("Light_InnovationSuite_Halo", (-8.90, 0.50, 3.15), (0, 0, 0), 3.0, 3.0, 360.0, warm_white, col_light)
    _add_point_light("Light_InnovationSuite_BoardWash", (-10.80, 0.30, 2.55), 180.0, warm_white, 0.75, col_light, specular_fac=0.08)

    # Grand Estate Entry Gate Pier Lanterns (Y = -46.8, X = ±7.2)
    for sx in (-7.2, 7.2):
        _add_point_light(f"Light_EstateGate_{'L' if sx<0 else 'R'}", (sx, -46.8, 4.25), 220.0, amber, 0.35, col_light)

    for sx in (-14.65, -19.35, 14.65, 19.35):
        _add_point_light(f"Light_WingGlow_1F_{int(sx)}", (sx, -4.2, 2.5), 160.0, amber, 0.6, col_light, specular_fac=0.05)
    for sx in (-7.4, -14.65, -19.35, 7.4, 14.65, 19.35):
        _add_point_light(f"Light_WingGlow_2F_{int(sx)}", (sx, -4.2, 6.8), 160.0, amber, 0.6, col_light, specular_fac=0.05)

    # Courtyard Rear Portal, Arcade Sconces, Bollards & Underwater Caustic Bounce
    for sx in (-1.95, 1.95):
        _add_point_light(f"Light_RearPortal_{'L' if sx<0 else 'R'}", (sx, 9.95, -1.65), 140.0, amber, 0.25, col_light)
    for sign in (-1, 1):
        for idx, py in enumerate((12.9, 17.1, 21.3, 25.5)):
            _add_point_light(f"Light_Arcade_{sign}_{idx}", (sign * 8.85, py, -1.65), 110.0, amber, 0.25, col_light)
        for idx, by in enumerate((15.45, 24.35)):
            _add_point_light(f"Light_Bollard_{sign}_{idx}", (sign * 5.05, by, -2.95), 75.0, amber, 0.22, col_light)

    for idx, py in enumerate((14.2, 19.9, 25.6)):
        _add_point_light(f"Light_PoolCaustic_{idx}", (0.0, py, -3.35), 140.0, (0.35, 0.85, 1.0), 0.75, col_light, specular_fac=0.05)


def setup_compositor():
    """Configure photographic optical Glare (Fog Glow) and subtle Cinema Lens Dispersion."""
    scene = bpy.context.scene
    scene.use_nodes = True
    nt = scene.node_tree
    nt.nodes.clear()

    rl = nt.nodes.new("CompositorNodeRLayers")
    rl.location = (-400, 0)

    glare = nt.nodes.new("CompositorNodeGlare")
    glare.location = (-100, 0)
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    if "Threshold" in glare.inputs:
        glare.inputs["Threshold"].default_value = 1.35
    if "Strength" in glare.inputs:
        glare.inputs["Strength"].default_value = 0.16
    if "Size" in glare.inputs:
        try:
            glare.inputs["Size"].default_value = 0.45
        except Exception:
            pass

    lens = nt.nodes.new("CompositorNodeLensdist")
    lens.location = (180, 0)
    if "Distortion" in lens.inputs:
        lens.inputs["Distortion"].default_value = -0.005
    if "Dispersion" in lens.inputs:
        lens.inputs["Dispersion"].default_value = 0.003
    if hasattr(lens, "use_fit"):
        lens.use_fit = True
    elif "Fit" in lens.inputs:
        lens.inputs["Fit"].default_value = True

    comp = nt.nodes.new("CompositorNodeComposite")
    comp.location = (440, 0)

    nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
    nt.links.new(glare.outputs["Image"], lens.inputs["Image"])
    nt.links.new(lens.outputs["Image"], comp.inputs["Image"])


def setup_animation_and_camera(main_res):
    """Keyframe opening bronze doors and build a pure 20-second (480-frame) photoreal archviz camera tour."""
    scene = bpy.context.scene
    col_cam = get_or_create_collection("08_Lighting_Cameras")

    scene.frame_start = 1
    scene.frame_end = 480
    scene.render.fps = 24

    # 1. Animate Main Bronze Entrance Doors swinging open smoothly (frames 95 -> 165)
    door_l = main_res.get("door_left")
    door_r = main_res.get("door_right")
    for obj, open_deg in ((door_l, 92.0), (door_r, -92.0)):
        if obj is None:
            continue
        obj.rotation_euler = (0.0, 0.0, 0.0)
        obj.keyframe_insert(data_path="rotation_euler", index=2, frame=1)
        obj.keyframe_insert(data_path="rotation_euler", index=2, frame=95)
        obj.rotation_euler = (0.0, 0.0, math.radians(open_deg))
        obj.keyframe_insert(data_path="rotation_euler", index=2, frame=165)
        obj.keyframe_insert(data_path="rotation_euler", index=2, frame=480)

        if obj.animation_data and obj.animation_data.action:
            for fc in obj.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = "BEZIER"
                    kp.handle_left_type = "AUTO_CLAMPED"
                    kp.handle_right_type = "AUTO_CLAMPED"

    # 2. Pure Architectural Cinema Camera + Track-To Target Empty
    target = bpy.data.objects.new("Cam_Target", None)
    target.empty_display_type = "SPHERE"
    target.empty_display_size = 0.4
    link_obj(target, col_cam)

    cam_data = bpy.data.cameras.new("Camera_TheHouse")
    cam_data.lens = 30.0
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.1
    cam_data.clip_end = 500.0
    cam_data.dof.use_dof = True
    cam_data.dof.focus_object = target
    cam_data.dof.aperture_fstop = 8.0

    cam_obj = bpy.data.objects.new("Camera_TheHouse", cam_data)
    link_obj(cam_obj, col_cam)
    scene.camera = cam_obj

    trk = cam_obj.constraints.new(type="TRACK_TO")
    trk.target = target
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"

    # Pure architectural 20s (480-frame) choreography (zero people, showcasing trees, water physics, house):
    waypoints = [
        (1,   (13.2, -43.5, 3.25),  (0.0, -7.0, 5.05),  28.0),  # Hero arrival: trees, 3D parterres, cobblestones
        (75,  (2.4,  -21.5, 2.15),  (0.0, -7.5, 3.40),  28.0),  # Low glide past ballistic front fountains
        (145, (0.0,  -11.6, 1.98),  (0.0,  0.5, 2.55),  24.0),  # Centered under 4 fluted columns, doors opening
        (200, (0.0,   -3.8, 2.05),  (0.0,  5.5, 1.85),  24.0),  # Soaring marble Main Hall
        (250, (0.0,   -0.5, 2.30),  (-0.7, 5.8, 1.75),  24.0),  # Fireside Private Lounge & courtyard vista
        (295, (0.0,    0.3, 6.25),  (0.0, 12.0, 5.85),  25.0),  # Smooth vertical rise in atrium -> balcony
        (335, (0.0,    6.8, 6.55),  (0.0, 22.0, 4.90),  25.0),  # Gliding out open 2F French balcony doors
        (375, (0.0,   11.5, 8.25),  (0.0, 21.5,-2.10),  25.0),  # Overlooking physics pool waves & droplet jets!
        (425, (5.2,   29.0, 9.50),  (0.0, 13.0, 1.80),  28.0),  # Sweeping over glass bridge & colonnades
        (480, (0.0,   44.5, 21.0),  (0.0, 11.5, 3.20),  30.0),  # Iconic U-shaped estate & 3D woodland finale
    ]

    for f, cloc, tloc, lens in waypoints:
        cam_obj.location = cloc
        cam_obj.keyframe_insert(data_path="location", frame=f)
        target.location = tloc
        target.keyframe_insert(data_path="location", frame=f)
        cam_data.lens = lens
        cam_data.keyframe_insert(data_path="lens", frame=f)

    for obj_anim in (cam_obj, target):
        if obj_anim.animation_data and obj_anim.animation_data.action:
            for fc in obj_anim.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = "BEZIER"
                    kp.handle_left_type = "AUTO_CLAMPED"
                    kp.handle_right_type = "AUTO_CLAMPED"
    if cam_data.animation_data and cam_data.animation_data.action:
        for fc in cam_data.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = "AUTO_CLAMPED"
                kp.handle_right_type = "AUTO_CLAMPED"

    return cam_obj, target


def configure_render_settings(res_x=1920, res_y=1080, samples=32):
    """Configure Blender 4.5 EEVEE Next Multi-Bounce Raytraced GI + AgX + Compositor."""
    scene = bpy.context.scene

    try:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    except TypeError:
        pass

    scene.eevee.use_raytracing = True
    scene.eevee.ray_tracing_method = "SCREEN"
    scene.eevee.use_fast_gi = True
    scene.eevee.fast_gi_method = "GLOBAL_ILLUMINATION"
    scene.eevee.gi_diffuse_bounces = 3
    scene.eevee.use_shadows = True
    scene.eevee.shadow_ray_count = 3
    scene.eevee.shadow_step_count = 10
    scene.eevee.taa_render_samples = samples
    scene.eevee.taa_samples = 16

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - High Contrast"
    except TypeError:
        pass
    scene.view_settings.exposure = -0.26

    setup_compositor()
    try:
        scene.render.compositor_device = "GPU"
    except Exception:
        pass

    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.ffmpeg.ffmpeg_preset = "GOOD"
    scene.render.filepath = "/Users/siyabonga/Documents/thhouse/the_house_photoreal.mp4"
