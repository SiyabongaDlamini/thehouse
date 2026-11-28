"""PBR Image-Textured and Animated Shader Materials for THE HOUSE (Blender 4.5 + glTF/WebGL Ready)."""

import os
import bpy

TEX_DIR = "/Users/siyabonga/Documents/thhouse/textures"


def _load_tex(filename, colorspace="sRGB"):
    path = os.path.join(TEX_DIR, filename)
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = colorspace
    try:
        img.pack()
    except Exception:
        pass
    return img


def _new_mat(name):
    if name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[name])
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (280, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def _add_uv_mapping(nt, scale=(1.0, 1.0, 1.0), loc=(-880, 0)):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = loc
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (loc[0] + 200, loc[1])
    mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    return tc, mp


def _wire_pbr_maps(
    nt,
    bsdf,
    albedo_file=None,
    normal_file=None,
    rough_file=None,
    uv_scale=(1.0, 1.0, 1.0),
    normal_strength=1.0,
    roughness_val=0.5,
    metallic_val=0.0,
    coat_weight=0.0,
    coat_roughness=0.1,
    emission_file=None,
    emission_strength=0.0,
):
    """Wire glTF-compatible UV Image Textures into Principled BSDF."""
    tc, mp = _add_uv_mapping(nt, scale=uv_scale, loc=(-920, 0))
    vec_out = mp.outputs["Vector"]

    if albedo_file:
        tex_a = nt.nodes.new("ShaderNodeTexImage")
        tex_a.location = (-440, 260)
        tex_a.image = _load_tex(albedo_file, "sRGB")
        nt.links.new(vec_out, tex_a.inputs["Vector"])
        nt.links.new(tex_a.outputs["Color"], bsdf.inputs["Base Color"])

    if rough_file:
        tex_r = nt.nodes.new("ShaderNodeTexImage")
        tex_r.location = (-440, -10)
        tex_r.image = _load_tex(rough_file, "Non-Color")
        nt.links.new(vec_out, tex_r.inputs["Vector"])
        nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = roughness_val

    if normal_file:
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.location = (-440, -290)
        tex_n.image = _load_tex(normal_file, "Non-Color")
        nt.links.new(vec_out, tex_n.inputs["Vector"])
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.location = (-100, -290)
        nmap.inputs["Strength"].default_value = normal_strength
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    if emission_file:
        tex_e = nt.nodes.new("ShaderNodeTexImage")
        tex_e.location = (-440, 520)
        tex_e.image = _load_tex(emission_file, "sRGB")
        nt.links.new(vec_out, tex_e.inputs["Vector"])
        nt.links.new(tex_e.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    bsdf.inputs["Metallic"].default_value = metallic_val
    if coat_weight > 0.0:
        bsdf.inputs["Coat Weight"].default_value = coat_weight
        bsdf.inputs["Coat Roughness"].default_value = coat_roughness
    return tc, mp


def _tex_coord_object(nt, loc=(-900, 0)):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = loc
    return tc


def build_all_materials():
    """Build and return a dictionary of all named materials for THE HOUSE."""
    mats = {}

    # ------------------------------------------------------------------
    # 1. Limestone Ashlar Masonry (4m x 4m seamless PBR maps)
    # ------------------------------------------------------------------
    mat, nt, bsdf, _ = _new_mat("Mat_Limestone_Ashlar")
    _wire_pbr_maps(
        nt,
        bsdf,
        albedo_file="limestone_ashlar_albedo.png",
        normal_file="limestone_ashlar_normal.png",
        rough_file="limestone_ashlar_rough.png",
        uv_scale=(1.0, 1.0, 1.0),
        normal_strength=1.15,
    )
    bsdf.inputs["Diffuse Roughness"].default_value = 0.45
    mats["limestone_ashlar"] = mat

    # ------------------------------------------------------------------
    # 2. Smooth Dressed Limestone Trim (columns, cornices, surrounds)
    # ------------------------------------------------------------------
    mat, nt, bsdf, _ = _new_mat("Mat_Limestone_Trim")
    _wire_pbr_maps(
        nt,
        bsdf,
        albedo_file="limestone_trim_albedo.png",
        normal_file="limestone_trim_normal.png",
        uv_scale=(1.0, 1.0, 1.0),
        normal_strength=0.65,
        roughness_val=0.54,
    )
    bsdf.inputs["Diffuse Roughness"].default_value = 0.38
    mats["limestone_trim"] = mat

    # ------------------------------------------------------------------
    # 3. Dark Standing-Seam Zinc Roof
    # ------------------------------------------------------------------
    mat, nt, bsdf, _ = _new_mat("Mat_Zinc_Roof_Dark")
    _wire_pbr_maps(
        nt,
        bsdf,
        albedo_file="zinc_roof_albedo.png",
        normal_file="zinc_roof_normal.png",
        uv_scale=(1.33, 1.33, 1.0),
        normal_strength=1.25,
        roughness_val=0.40,
        metallic_val=0.58,
    )
    mats["zinc_roof"] = mat

    # ------------------------------------------------------------------
    # 4. Blackened Architectural Bronze / Steel (mullions, doors, railings)
    # ------------------------------------------------------------------
    mat, nt, bsdf, _ = _new_mat("Mat_Bronze_Dark")
    bsdf.inputs["Base Color"].default_value = (0.026, 0.024, 0.022, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.88
    bsdf.inputs["Roughness"].default_value = 0.28
    mats["bronze_dark"] = mat

    # ------------------------------------------------------------------
    # 5. Warm Brushed Antique Brass (monograms, hardware, chandeliers)
    # ------------------------------------------------------------------
    mat, nt, bsdf, _ = _new_mat("Mat_Brass_Gold")
    bsdf.inputs["Base Color"].default_value = (0.78, 0.59, 0.28, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.96
    bsdf.inputs["Roughness"].default_value = 0.22
    mats["brass_gold"] = mat

    # 5B. Liquid Mirror Chrome (Biometric Crown Visor Hardware)
    mat, nt, bsdf, _ = _new_mat("Mat_Chrome_Liquid")
    bsdf.inputs["Base Color"].default_value = (0.90, 0.92, 0.96, 1.0)
    bsdf.inputs["Metallic"].default_value = 1.0
    bsdf.inputs["Roughness"].default_value = 0.06
    mats["chrome_liquid"] = mat

    # ------------------------------------------------------------------
    # 6. Crystal Architectural Glass (glTF-compliant transparent reflective tint)
    # ------------------------------------------------------------------
    mat, nt, bsdf, _ = _new_mat("Mat_Glass_Architectural")
    mat.surface_render_method = "BLENDED"
    mat.use_transparent_shadow = True
    bsdf.inputs["Base Color"].default_value = (0.07, 0.10, 0.13, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.04
    bsdf.inputs["IOR"].default_value = 1.52
    bsdf.inputs["Specular IOR Level"].default_value = 1.0
    bsdf.inputs["Alpha"].default_value = 0.34
    mats["glass_window"] = mat

    # ------------------------------------------------------------------
    # 7. Smoked Bronze Tempered Balustrade Glass (courtyard railings)
    # ------------------------------------------------------------------
    mat, nt, bsdf, _ = _new_mat("Mat_Glass_Balustrade")
    mat.surface_render_method = "BLENDED"
    mat.use_transparent_shadow = True
    bsdf.inputs["Base Color"].default_value = (0.12, 0.15, 0.18, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.05
    bsdf.inputs["IOR"].default_value = 1.52
    bsdf.inputs["Specular IOR Level"].default_value = 0.9
    bsdf.inputs["Alpha"].default_value = 0.44
    mats["glass_balustrade"] = mat

    # ------------------------------------------------------------------
    # 8. Cobblestone Motor Court Pavers (2.5m tile -> UV scale 1.6)
    # ------------------------------------------------------------------
    mat, nt, bsdf, _ = _new_mat("Mat_Cobblestone_Drive")
    _wire_pbr_maps(
        nt,
        bsdf,
        albedo_file="cobblestone_albedo.png",
        normal_file="cobblestone_normal.png",
        rough_file="cobblestone_rough.png",
        uv_scale=(1.6, 1.6, 1.0),
        normal_strength=1.35,
    )
    mats["cobblestone"] = mat

    # ------------------------------------------------------------------
    # 9. Honed Courtyard Terrace Stone Pavers
    # ------------------------------------------------------------------
    mat, nt, bsdf, _ = _new_mat("Mat_Terrace_Paver")
    _wire_pbr_maps(
        nt,
        bsdf,
        albedo_file="terrace_paver_albedo.png",
        normal_file="terrace_paver_normal.png",
        uv_scale=(1.1, 1.1, 1.0),
        normal_strength=0.95,
        roughness_val=0.42,
    )
    mats["terrace_paver"] = mat

    # ------------------------------------------------------------------
    # 10. Oiled Teak Courtyard Pool Deck Planks
    # ------------------------------------------------------------------
    mat, nt, bsdf, _ = _new_mat("Mat_Teak_Deck")
    _wire_pbr_maps(
        nt,
        bsdf,
        albedo_file="teak_deck_albedo.png",
        normal_file="teak_deck_normal.png",
        uv_scale=(1.6, 1.6, 1.0),
        normal_strength=1.05,
        roughness_val=0.36,
    )
    mats["teak_deck"] = mat

    # ------------------------------------------------------------------
    # 11. Pool Basin Blue Mosaic Tile + Animated Underwater Caustics (Blender)
    # ------------------------------------------------------------------
    mat, nt, bsdf, _ = _new_mat("Mat_Pool_Tile")
    _wire_pbr_maps(
        nt,
        bsdf,
        albedo_file="pool_tile_albedo.png",
        uv_scale=(1.8, 1.8, 1.0),
        roughness_val=0.18,
    )
    # Animated Voronoi Caustic light network on Emission for Blender EEVEE renders
    tc_obj = _tex_coord_object(nt, (-1050, -340))
    map_c = nt.nodes.new("ShaderNodeMapping")
    map_c.location = (-840, -340)
    nt.links.new(tc_obj.outputs["Object"], map_c.inputs["Vector"])
    drv_cx = map_c.inputs["Location"].driver_add("default_value", 0).driver
    drv_cx.expression = "frame * 0.018"
    drv_cy = map_c.inputs["Location"].driver_add("default_value", 1).driver
    drv_cy.expression = "-frame * 0.014"

    noise_warp = nt.nodes.new("ShaderNodeTexNoise")
    noise_warp.location = (-740, -520)
    noise_warp.inputs["Scale"].default_value = 2.4
    noise_warp.inputs["Detail"].default_value = 4.0
    nt.links.new(map_c.outputs["Vector"], noise_warp.inputs["Vector"])

    mix_vec = nt.nodes.new("ShaderNodeMix")
    mix_vec.data_type = "VECTOR"
    mix_vec.inputs[0].default_value = 0.24
    mix_vec.location = (-600, -360)
    nt.links.new(map_c.outputs["Vector"], mix_vec.inputs[4])
    nt.links.new(noise_warp.outputs["Color"], mix_vec.inputs[5])

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.location = (-400, -360)
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 3.4
    nt.links.new(mix_vec.outputs[1], vor.inputs["Vector"])

    ramp_caust = nt.nodes.new("ShaderNodeValToRGB")
    ramp_caust.location = (-180, -360)
    ramp_caust.color_ramp.elements[0].position = 0.0
    ramp_caust.color_ramp.elements[0].color = (0.45, 0.88, 0.98, 1.0)
    ramp_caust.color_ramp.elements[1].position = 0.08
    ramp_caust.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(vor.outputs["Distance"], ramp_caust.inputs["Fac"])
    nt.links.new(ramp_caust.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.28
    mats["pool_tile"] = mat

    # ------------------------------------------------------------------
    # 12. True Dielectric Refractive Pool Water (paired with Ocean + Wave Mesh)
    # ------------------------------------------------------------------
    mat, nt, bsdf, _ = _new_mat("Mat_Pool_Water")
    mat.surface_render_method = "BLENDED"
    mat.use_raytrace_refraction = True
    mat.refraction_depth = 0.95
    bsdf.inputs["Base Color"].default_value = (0.42, 0.84, 0.88, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.015
    bsdf.inputs["IOR"].default_value = 1.333
    bsdf.inputs["Transmission Weight"].default_value = 0.95
    bsdf.inputs["Specular IOR Level"].default_value = 1.0
    bsdf.inputs["Alpha"].default_value = 0.86

    tc = _tex_coord_object(nt, (-950, 0))
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (-740, 0)
    nt.links.new(tc.outputs["Object"], mapping.inputs["Vector"])
    drv_x = mapping.inputs["Location"].driver_add("default_value", 0).driver
    drv_x.expression = "frame * 0.016"
    drv_y = mapping.inputs["Location"].driver_add("default_value", 1).driver
    drv_y.expression = "frame * 0.011"

    noise_w1 = nt.nodes.new("ShaderNodeTexNoise")
    noise_w1.location = (-500, 80)
    noise_w1.inputs["Scale"].default_value = 5.5
    noise_w1.inputs["Detail"].default_value = 6.0
    noise_w1.inputs["Roughness"].default_value = 0.42
    nt.links.new(mapping.outputs["Vector"], noise_w1.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-160, -80)
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.008
    nt.links.new(noise_w1.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["pool_water"] = mat

    # ------------------------------------------------------------------
    # 13. Glistening Physical Water Droplets & Splash Foam
    # ------------------------------------------------------------------
    mat, nt, bsdf, _ = _new_mat("Mat_Water_Droplet")
    mat.surface_render_method = "BLENDED"
    bsdf.inputs["Base Color"].default_value = (0.94, 0.98, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.03
    bsdf.inputs["IOR"].default_value = 1.333
    bsdf.inputs["Specular IOR Level"].default_value = 1.0
    bsdf.inputs["Coat Weight"].default_value = 0.85
    bsdf.inputs["Alpha"].default_value = 0.68
    bsdf.inputs["Emission Color"].default_value = (0.90, 0.96, 1.0, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.22
    mats["water_droplet"] = mat

    mat, nt, bsdf, _ = _new_mat("Mat_Fountain_Foam")
    mat.surface_render_method = "BLENDED"
    bsdf.inputs["Base Color"].default_value = (0.95, 0.98, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.22
    bsdf.inputs["Emission Color"].default_value = (0.90, 0.95, 1.0, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.18
    bsdf.inputs["Alpha"].default_value = 0.52
    mats["fountain_foam"] = mat

    # ------------------------------------------------------------------
    # 14. Interior Marble, Nero Marquina, Walnut, Leather, Rug, Lanterns, Displays
    # ------------------------------------------------------------------
    mat, nt, bsdf, _ = _new_mat("Mat_Marble_Floor")
    _wire_pbr_maps(
        nt,
        bsdf,
        albedo_file="marble_cream_albedo.png",
        uv_scale=(0.75, 0.75, 1.0),
        roughness_val=0.14,
        coat_weight=0.35,
        coat_roughness=0.08,
    )
    mats["marble_cream"] = mat

    mat, nt, bsdf, _ = _new_mat("Mat_Nero_Marble")
    _wire_pbr_maps(
        nt,
        bsdf,
        albedo_file="marble_nero_albedo.png",
        uv_scale=(0.85, 0.85, 1.0),
        roughness_val=0.10,
        coat_weight=0.50,
        coat_roughness=0.06,
    )
    mats["marble_nero"] = mat

    mat, nt, bsdf, _ = _new_mat("Mat_Walnut_Wood")
    _wire_pbr_maps(
        nt,
        bsdf,
        albedo_file="walnut_albedo.png",
        normal_file="walnut_normal.png",
        uv_scale=(1.25, 1.25, 1.0),
        normal_strength=0.75,
        roughness_val=0.28,
    )
    mats["walnut_wood"] = mat

    # Investor Room Briefing Wall Display (emissive screen, exact 0..1 UV)
    mat, nt, bsdf, _ = _new_mat("Mat_Investor_Display")
    _wire_pbr_maps(
        nt,
        bsdf,
        albedo_file="investor_display.png",
        emission_file="investor_display.png",
        uv_scale=(1.0, 1.0, 1.0),
        roughness_val=0.14,
        emission_strength=1.35,
    )
    mats["investor_display"] = mat

    # Innovation Suite Spatial Deal-Structuring Whiteboard (exact 0..1 UV)
    mat, nt, bsdf, _ = _new_mat("Mat_Innovation_Board")
    _wire_pbr_maps(
        nt,
        bsdf,
        albedo_file="innovation_board.png",
        emission_file="innovation_board.png",
        uv_scale=(1.0, 1.0, 1.0),
        roughness_val=0.30,
        emission_strength=0.14,
    )
    mats["innovation_board"] = mat

    # Deep Warm Shadow Interior Plaster
    mat, nt, bsdf, _ = _new_mat("Mat_Interior_Charcoal")
    bsdf.inputs["Base Color"].default_value = (0.065, 0.058, 0.052, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.82
    mats["interior_charcoal"] = mat

    # Cognac Leather
    mat, nt, bsdf, _ = _new_mat("Mat_Cognac_Leather")
    bsdf.inputs["Base Color"].default_value = (0.29, 0.11, 0.045, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.36
    bsdf.inputs["Specular IOR Level"].default_value = 0.55
    mats["cognac_leather"] = mat

    # Crisp Cream Linen
    mat, nt, bsdf, _ = _new_mat("Mat_Linen_Cream")
    bsdf.inputs["Base Color"].default_value = (0.85, 0.82, 0.76, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.84
    bsdf.inputs["Sheen Weight"].default_value = 0.45
    mats["linen_cream"] = mat

    # Warm Woven Rug
    mat, nt, bsdf, _ = _new_mat("Mat_Wool_Rug")
    bsdf.inputs["Base Color"].default_value = (0.22, 0.19, 0.16, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.92
    bsdf.inputs["Sheen Weight"].default_value = 0.6
    mats["wool_rug"] = mat

    # Warm Architectural Lantern Glow (amber 2700K)
    mat, nt, bsdf, _ = _new_mat("Mat_Lantern_Glow")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.78, 0.44, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.2
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.72, 0.34, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 12.0
    mats["lantern_glow"] = mat

    # Animated Fireplace Flame / Ember Glow
    mat, nt, bsdf, _ = _new_mat("Mat_Fire_Ember")
    bsdf.inputs["Base Color"].default_value = (0.95, 0.28, 0.03, 1.0)
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.34, 0.04, 1.0)
    drv_em = bsdf.inputs["Emission Strength"].driver_add("default_value").driver
    drv_em.expression = "7.5 + 2.5 * sin(frame * 0.45) + 1.5 * cos(frame * 0.92)"
    mats["fire_ember"] = mat

    # ------------------------------------------------------------------
    # 15. Natural Foliage, Boxwood, Tree Canopy, Bark, Parkland Grass
    # ------------------------------------------------------------------
    mat, nt, bsdf, _ = _new_mat("Mat_Leaf_Botanical")
    tc = _tex_coord_object(nt, (-860, 0))
    noise_lf = nt.nodes.new("ShaderNodeTexNoise")
    noise_lf.location = (-560, 60)
    noise_lf.inputs["Scale"].default_value = 3.5
    noise_lf.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], noise_lf.inputs["Vector"])
    ramp_lf = nt.nodes.new("ShaderNodeValToRGB")
    ramp_lf.location = (-260, 80)
    ramp_lf.color_ramp.elements[0].position = 0.20
    ramp_lf.color_ramp.elements[0].color = (0.028, 0.068, 0.016, 1.0)
    ramp_lf.color_ramp.elements[1].position = 0.80
    ramp_lf.color_ramp.elements[1].color = (0.105, 0.185, 0.042, 1.0)
    nt.links.new(noise_lf.outputs["Fac"], ramp_lf.inputs["Fac"])
    nt.links.new(ramp_lf.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.42
    bsdf.inputs["Subsurface Weight"].default_value = 0.48
    bsdf.inputs["Subsurface Radius"].default_value = (0.45, 0.85, 0.15)
    bsdf.inputs["Subsurface Scale"].default_value = 0.08
    mats["leaf_botanical"] = mat

    mat, nt, bsdf, _ = _new_mat("Mat_Grass_Blade")
    tc = _tex_coord_object(nt, (-860, 0))
    noise_gb = nt.nodes.new("ShaderNodeTexNoise")
    noise_gb.location = (-560, 60)
    noise_gb.inputs["Scale"].default_value = 0.55
    noise_gb.inputs["Detail"].default_value = 5.0
    nt.links.new(tc.outputs["Object"], noise_gb.inputs["Vector"])
    ramp_gb = nt.nodes.new("ShaderNodeValToRGB")
    ramp_gb.location = (-260, 80)
    ramp_gb.color_ramp.elements[0].position = 0.22
    ramp_gb.color_ramp.elements[0].color = (0.038, 0.095, 0.020, 1.0)
    ramp_gb.color_ramp.elements[1].position = 0.78
    ramp_gb.color_ramp.elements[1].color = (0.115, 0.185, 0.040, 1.0)
    nt.links.new(noise_gb.outputs["Fac"], ramp_gb.inputs["Fac"])
    nt.links.new(ramp_gb.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.52
    bsdf.inputs["Subsurface Weight"].default_value = 0.42
    bsdf.inputs["Subsurface Radius"].default_value = (0.40, 0.80, 0.15)
    bsdf.inputs["Subsurface Scale"].default_value = 0.05
    mats["grass_blade"] = mat

    # Boxwood Hedge (also clean image-backed green for web glTF!)
    mat, nt, bsdf, _ = _new_mat("Mat_Boxwood_Leaf")
    _wire_pbr_maps(
        nt,
        bsdf,
        albedo_file="lawn_albedo.png",
        normal_file="lawn_normal.png",
        uv_scale=(2.4, 2.4, 1.0),
        normal_strength=1.5,
        roughness_val=0.68,
    )
    bsdf.inputs["Subsurface Weight"].default_value = 0.18
    bsdf.inputs["Subsurface Scale"].default_value = 0.04
    mats["boxwood"] = mat

    # Mature Deciduous Tree Foliage (fallback/base canopy)
    mat, nt, bsdf, _ = _new_mat("Mat_Tree_Foliage")
    _wire_pbr_maps(
        nt,
        bsdf,
        albedo_file="lawn_albedo.png",
        normal_file="lawn_normal.png",
        uv_scale=(1.6, 1.6, 1.0),
        normal_strength=1.4,
        roughness_val=0.62,
    )
    bsdf.inputs["Subsurface Weight"].default_value = 0.25
    bsdf.inputs["Subsurface Scale"].default_value = 0.06
    mats["tree_foliage"] = mat

    # Tree Bark (walnut texture mapped deeply for rich gnarled bark in both Blender & glTF)
    mat, nt, bsdf, _ = _new_mat("Mat_Tree_Bark")
    _wire_pbr_maps(
        nt,
        bsdf,
        albedo_file="walnut_albedo.png",
        normal_file="walnut_normal.png",
        uv_scale=(1.8, 1.8, 1.0),
        normal_strength=1.6,
        roughness_val=0.88,
    )
    mats["tree_bark"] = mat

    # Estate Parkland Lawn Grass (seamless lawn PBR maps for both Blender & WebGL)
    mat, nt, bsdf, _ = _new_mat("Mat_Lawn_Grass")
    _wire_pbr_maps(
        nt,
        bsdf,
        albedo_file="lawn_albedo.png",
        normal_file="lawn_normal.png",
        uv_scale=(0.8, 0.8, 1.0),
        normal_strength=0.9,
        roughness_val=0.88,
    )
    mats["lawn_grass"] = mat

    return mats
