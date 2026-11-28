"""Export THE HOUSE to a lightweight Draco-compressed WebGL GLB + scene_manifest.json (with exact branch-tip tree lobes)."""

import os
import json
import bpy
import bmesh
from mathutils import Vector

ROOT = "/Users/siyabonga/Documents/thhouse"
WEB_ASSETS = os.path.join(ROOT, "web", "assets")
os.makedirs(WEB_ASSETS, exist_ok=True)


def _world_bbox(obj):
    corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    xs = [c.x for c in corners]
    ys = [c.y for c in corners]
    zs = [c.z for c in corners]
    return {
        "min": [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)],
        "max": [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)],
        "center": [
            round(0.5 * (min(xs) + max(xs)), 3),
            round(0.5 * (min(ys) + max(ys)), 3),
            round(0.5 * (min(zs) + max(zs)), 3),
        ],
        "size": [
            round(max(xs) - min(xs), 3),
            round(max(ys) - min(ys), 3),
            round(max(zs) - min(zs), 3),
        ],
    }


def _extract_mesh_islands(obj):
    """Extract world-space center & radius of every connected icosphere lobe in a Tree_*_Canopy mesh."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    mw = obj.matrix_world
    visited = set()
    lobes = []

    for v in bm.verts:
        if v.index in visited:
            continue
        stack = [v]
        visited.add(v.index)
        pts = []
        while stack:
            cur = stack.pop()
            pts.append(mw @ cur.co)
            for e in cur.link_edges:
                nb = e.other_vert(cur)
                if nb.index not in visited:
                    visited.add(nb.index)
                    stack.append(nb)
        if not pts:
            continue
        xs = [p.x for p in pts]
        ys = [p.y for p in pts]
        zs = [p.z for p in pts]
        cx = 0.5 * (min(xs) + max(xs))
        cy = 0.5 * (min(ys) + max(ys))
        cz = 0.5 * (min(zs) + max(zs))
        rx = 0.5 * (max(xs) - min(xs))
        ry = 0.5 * (max(ys) - min(ys))
        rz = 0.5 * (max(zs) - min(zs))
        lobes.append([round(cx, 2), round(cy, 2), round(cz, 2), round(max(rx, ry), 2), round(rz, 2)])

    bm.free()
    return lobes


def export_web_bundle():
    scene = bpy.context.scene
    scene.frame_set(1)

    if "Mat_Innovation_Board" in bpy.data.materials:
        mat_wb = bpy.data.materials["Mat_Innovation_Board"]
        for node in mat_wb.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED":
                node.inputs["Emission Strength"].default_value = 0.14

    manifest = {
        "coordinate_note": "Blender Z-up coords; glTF/Three.js Y-up maps (bx, by, bz) -> (bx, bz, -by)",
        "tree_canopies": [],
        "hedges": [],
        "pools": [
            {
                "name": "front_fountain",
                "shape": "rect",
                "x0": -4.02,
                "x1": 4.02,
                "y0": -16.32,
                "y1": -15.28,
                "z": 0.34,
            },
            {
                "name": "courtyard_main",
                "shape": "cruciform",
                "z": -3.60,
                "rects": [
                    [-3.42, 3.42, 12.18, 14.82],
                    [-2.30, 2.30, 14.82, 24.98],
                    [-3.42, 3.42, 24.98, 27.62],
                ],
            },
        ],
        "fountains": [
            {"zone": "front", "pos": [-2.35, -15.80, 0.35], "height": 2.45, "spread": 0.24, "count": 520},
            {"zone": "front", "pos": [0.00, -15.80, 0.35], "height": 2.85, "spread": 0.28, "count": 650},
            {"zone": "front", "pos": [2.35, -15.80, 0.35], "height": 2.45, "spread": 0.24, "count": 520},
            {"zone": "courtyard", "pos": [0.00, 13.60, -3.58], "height": 2.85, "spread": 0.28, "count": 650},
            {"zone": "courtyard", "pos": [0.00, 19.90, -3.58], "height": 3.65, "spread": 0.34, "count": 900},
            {"zone": "courtyard", "pos": [0.00, 26.20, -3.58], "height": 2.85, "spread": 0.28, "count": 650},
        ],
        "lawn_patches": [
            {"x0": -36.0, "x1": -16.0, "y0": -44.0, "y1": -10.0, "z": -0.02, "count": 1400},
            {"x0": 16.0, "x1": 36.0, "y0": -44.0, "y1": -10.0, "z": -0.02, "count": 1400},
            {"x0": -36.0, "x1": 36.0, "y0": 34.0, "y1": 52.0, "z": -0.02, "count": 1200},
        ],
    }

    total_lobes = 0
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        nm = obj.name
        if nm.startswith("Tree_") and "Canopy" in nm:
            bb = _world_bbox(obj)
            is_far = any(m.name.endswith("_Far") for m in obj.modifiers if m.type == "NODES")
            lobes = _extract_mesh_islands(obj)
            total_lobes += len(lobes)
            manifest["tree_canopies"].append({
                "name": nm,
                "center": bb["center"],
                "size": bb["size"],
                "min_z": bb["min"][2],
                "max_z": bb["max"][2],
                "far": is_far,
                "lobes": lobes,
            })
        elif any(k in nm for k in ("Hedge", "Boxwood", "Parterre")):
            if "Border" not in nm and "Curb" not in nm and "Planter" not in nm:
                bb = _world_bbox(obj)
                if bb["size"][0] > 0.3 and bb["size"][2] > 0.2:
                    manifest["hedges"].append({
                        "name": nm,
                        "min": bb["min"],
                        "max": bb["max"],
                    })

    manifest_path = os.path.join(WEB_ASSETS, "scene_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, separators=(",", ":"))
    print(f"Wrote {manifest_path}: {len(manifest['tree_canopies'])} trees, {total_lobes} exact branch lobes, {len(manifest['hedges'])} hedges")

    # Convert FONT objects (Sign_THE_HOUSE) to MESH
    bpy.ops.object.select_all(action="DESELECT")
    for obj in list(bpy.data.objects):
        if obj.type == "FONT":
            obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
            bpy.ops.object.convert(target="MESH")
            obj.select_set(False)

    proto_col = bpy.data.collections.get("00_Botanical_Prototypes")
    proto_objs = set(proto_col.all_objects) if proto_col else set()

    for dname in ("MainDoor_Pivot_L", "MainDoor_Pivot_R"):
        dobj = bpy.data.objects.get(dname)
        if dobj:
            dobj.animation_data_clear()
            dobj.rotation_euler = (0.0, 0.0, 0.0)

    # IMPORTANT: EXCLUDE Tree_*_Canopy icosphere emitters completely!
    # Keep ONLY Tree_*_Trunk (realistic multi-order gnarled trunks & branches) in the GLB!
    export_objs = []
    for obj in bpy.data.objects:
        if obj in proto_objs:
            continue
        if obj.type not in ("MESH", "EMPTY"):
            continue
        if obj.type == "EMPTY" and not (
            obj.name.startswith("MainDoor_Pivot_") or obj.name == "Innovation_Visor_Pivot"
        ):
            continue
        nm = obj.name
        if (
            nm.startswith("Proto_")
            or nm.startswith("Parkland_3DGrass")
            or nm.startswith("CourtBallisticJet_")
            or nm.startswith("FrontBallisticJet_")
            or nm.startswith("CourtPool_Water_Physics")
            or nm.startswith("FrontFountain_Water_Physics")
            or (nm.startswith("Tree_") and "Canopy" in nm)
        ):
            continue

        for mod in list(obj.modifiers):
            if mod.type in ("NODES", "OCEAN"):
                obj.modifiers.remove(mod)

        export_objs.append(obj)

    bpy.ops.object.select_all(action="DESELECT")
    for obj in export_objs:
        obj.select_set(True)
    if export_objs:
        bpy.context.view_layer.objects.active = export_objs[0]

    glb_path = os.path.join(WEB_ASSETS, "the_house.glb")
    print(f"Exporting {len(export_objs)} objects (zero icosphere canopies!) to {glb_path} ...")

    export_kwargs = dict(
        filepath=glb_path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_cameras=False,
        export_lights=False,
        export_animations=False,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
        export_draco_position_quantization=14,
        export_draco_normal_quantization=10,
        export_draco_texcoord_quantization=12,
    )
    try:
        bpy.ops.export_scene.gltf(**export_kwargs, export_image_format="WEBP", export_image_quality=82)
    except TypeError:
        bpy.ops.export_scene.gltf(**export_kwargs, export_image_format="AUTO")

    size_mb = os.path.getsize(glb_path) / (1024 * 1024)
    print(f"SUCCESS: Exported {glb_path} ({size_mb:.2f} MB)")

    # Reload pristine the_house.blend
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "the_house.blend"))
    print("Reloaded pristine the_house.blend.")


if __name__ == "__main__":
    export_web_bundle()
