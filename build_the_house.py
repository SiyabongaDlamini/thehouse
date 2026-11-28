"""Master build script for THE HOUSE photorealistic architectural sanctuary & physics environment."""

import os
import sys
import importlib
import bpy

ROOT = "/Users/siyabonga/Documents/thhouse"
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import house_utils
importlib.reload(house_utils)

m1 = importlib.import_module("01_materials"); importlib.reload(m1)
m2 = importlib.import_module("02_main_building"); importlib.reload(m2)
m3 = importlib.import_module("03_rear_courtyard_wings"); importlib.reload(m3)
m4 = importlib.import_module("04_roofs_and_dormers"); importlib.reload(m4)
m5 = importlib.import_module("05_interior_sanctuary"); importlib.reload(m5)
m6 = importlib.import_module("06_landscape_trees_forecourt"); importlib.reload(m6)
m7 = importlib.import_module("07_lighting_animation_render"); importlib.reload(m7)
m8 = importlib.import_module("08_water_physics"); importlib.reload(m8)


def build_all(save_blend=True):
    house_utils.reset_scene()
    mats = m1.build_all_materials()
    main_res = m2.build_main_building(mats)
    m3.build_rear_courtyard_and_wings(mats)
    m4.build_roofs_and_dormers(mats)
    m5.build_interior_sanctuary(mats)
    m6.build_landscape_and_forecourt(mats)
    m8.build_physical_water_and_fountains(mats)
    m7.setup_world_and_lighting()
    cam_obj, target = m7.setup_animation_and_camera(main_res)
    m7.configure_render_settings()

    bpy.context.scene.frame_set(1)

    if save_blend:
        blend_path = os.path.join(ROOT, "the_house.blend")
        bpy.ops.wm.save_as_mainfile(filepath=blend_path)
        print(f"Saved {blend_path} with {len(bpy.data.objects)} objects.")

    return cam_obj, target


if __name__ == "__main__":
    build_all(save_blend=True)
