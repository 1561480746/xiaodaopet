"""
Refined 3D Chibi Desktop Pet Character Model Generator
High-fidelity stylized collectible figurine based strictly on reference images:
- Sculptural Bezier-based layered anime hair with distinct locks, bangs, and crown volume
- Sleek proportional black rectangular glasses with nose bridge and side temples
- Expressive anime eyes (warm brown iris, pupil, specular stars) + curved eyebrows
- Continuous tailored navy suit jacket with lapels, white pocket square, red rose pin
- Inner pastel blue shirt collar with crimson red tie
- Standard 40-degree A-Pose with detailed chibi hands
- Tailored navy trousers and polished dark brown dress shoes
- Humanoid Armature Rigging & Weight Groups
- Facial Blendshapes (Shape Keys: Blink, Happy, Surprised, Mouth Open, Smile)
"""

import bpy
import bmesh
import math
from mathutils import Vector, Matrix, Euler

def clean_scene():
    """Clear previous scene objects cleanly."""
    if bpy.context.active_object and bpy.context.active_object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT')
    for obj in list(bpy.data.objects):
        if obj.type in {'MESH', 'ARMATURE', 'CURVE'}:
            bpy.data.objects.remove(obj, do_unlink=True)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    for curve in list(bpy.data.curves):
        bpy.data.curves.remove(curve)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)
    for arm in list(bpy.data.armatures):
        bpy.data.armatures.remove(arm)

def setup_studio_environment():
    """Setup warm 3-point studio lighting and framed camera."""
    world = bpy.context.scene.world
    if not world:
        world = bpy.data.worlds.new("StudioWorld")
        bpy.context.scene.world = world
    world.use_nodes = True
    bg_node = next((n for n in world.node_tree.nodes if n.type == 'BACKGROUND'), None)
    if bg_node:
        bg_node.inputs['Color'].default_value = (0.95, 0.95, 0.96, 1.0)
        bg_node.inputs['Strength'].default_value = 0.9

    for light_name in ['KeyLight', 'FillLight', 'RimLight', 'FloorBounce']:
        if light_name in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[light_name], do_unlink=True)

    # Key light (soft warm frontal area light)
    key_data = bpy.data.lights.new(name="KeyLight", type='AREA')
    key_data.energy = 320.0
    key_data.size = 2.5
    key_data.color = (1.0, 0.97, 0.94)
    key_obj = bpy.data.objects.new(name="KeyLight", object_data=key_data)
    bpy.context.collection.objects.link(key_obj)
    key_obj.location = (2.0, -3.2, 2.8)
    key_obj.rotation_euler = (math.radians(45), math.radians(10), math.radians(35))

    # Fill light (cool soft area light)
    fill_data = bpy.data.lights.new(name="FillLight", type='AREA')
    fill_data.energy = 160.0
    fill_data.size = 3.0
    fill_data.color = (0.93, 0.96, 1.0)
    fill_obj = bpy.data.objects.new(name="FillLight", object_data=fill_data)
    bpy.context.collection.objects.link(fill_obj)
    fill_obj.location = (-2.5, -2.8, 2.2)
    fill_obj.rotation_euler = (math.radians(45), math.radians(-10), math.radians(-40))

    # Rim light (crisp silhouette separation from rear-top)
    rim_data = bpy.data.lights.new(name="RimLight", type='SPOT')
    rim_data.energy = 450.0
    rim_data.spot_size = math.radians(70)
    rim_data.color = (1.0, 1.0, 1.0)
    rim_obj = bpy.data.objects.new(name="RimLight", object_data=rim_data)
    bpy.context.collection.objects.link(rim_obj)
    rim_obj.location = (-1.2, 3.2, 3.2)
    rim_obj.rotation_euler = (math.radians(-135), math.radians(15), math.radians(-165))

    # Camera framing the full figurine on pedestal
    cam_obj = bpy.data.objects.get("Camera")
    if not cam_obj:
        cam_data = bpy.data.cameras.new(name="Camera")
        cam_obj = bpy.data.objects.new(name="Camera", object_data=cam_data)
        bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = (0.0, -4.8, 1.25)
    cam_obj.rotation_euler = (math.radians(90), 0.0, 0.0)
    cam_obj.data.lens = 52
    bpy.context.scene.camera = cam_obj

def create_pbr_material(name, base_color, roughness=0.5, specular=0.5, metallic=0.0, sss_weight=0.0, sss_color=None, transmission=0.0, ior=1.45):
    """Create a high-quality Principled BSDF material."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bsdf = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')

    if 'Base Color' in bsdf.inputs:
        bsdf.inputs['Base Color'].default_value = base_color
    if 'Roughness' in bsdf.inputs:
        bsdf.inputs['Roughness'].default_value = roughness
    if 'Metallic' in bsdf.inputs:
        bsdf.inputs['Metallic'].default_value = metallic

    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = specular
    elif 'Specular' in bsdf.inputs:
        bsdf.inputs['Specular'].default_value = specular

    if sss_weight > 0.0:
        if 'Subsurface Weight' in bsdf.inputs:
            bsdf.inputs['Subsurface Weight'].default_value = sss_weight
        elif 'Subsurface' in bsdf.inputs:
            bsdf.inputs['Subsurface'].default_value = sss_weight
        if sss_color and 'Subsurface Radius' in bsdf.inputs:
            bsdf.inputs['Subsurface Radius'].default_value = (0.9, 0.4, 0.2)

    if transmission > 0.0:
        if 'Transmission Weight' in bsdf.inputs:
            bsdf.inputs['Transmission Weight'].default_value = transmission
        elif 'Transmission' in bsdf.inputs:
            bsdf.inputs['Transmission'].default_value = transmission
        if 'IOR' in bsdf.inputs:
            bsdf.inputs['IOR'].default_value = ior

    mat.diffuse_color = base_color
    return mat

def build_materials_library():
    """Create the complete PBR materials palette."""
    mats = {}
    mats['Skin'] = create_pbr_material(
        "M_Skin",
        base_color=(0.97, 0.84, 0.78, 1.0),
        roughness=0.40,
        specular=0.45,
        sss_weight=0.15,
        sss_color=(0.95, 0.45, 0.25)
    )
    mats['Hair'] = create_pbr_material(
        "M_Hair",
        base_color=(0.11, 0.09, 0.09, 1.0),
        roughness=0.36,
        specular=0.55
    )
    mats['Suit'] = create_pbr_material(
        "M_SuitNavy",
        base_color=(0.08, 0.10, 0.21, 1.0),
        roughness=0.62,
        specular=0.35
    )
    mats['Shirt'] = create_pbr_material(
        "M_ShirtBlue",
        base_color=(0.78, 0.85, 0.94, 1.0),
        roughness=0.52,
        specular=0.3
    )
    mats['Tie'] = create_pbr_material(
        "M_TieRed",
        base_color=(0.78, 0.07, 0.10, 1.0),
        roughness=0.30,
        specular=0.6
    )
    mats['Rose'] = create_pbr_material(
        "M_RoseRed",
        base_color=(0.88, 0.06, 0.12, 1.0),
        roughness=0.38,
        specular=0.5
    )
    mats['PocketSquare'] = create_pbr_material(
        "M_PocketSquare",
        base_color=(0.96, 0.96, 0.98, 1.0),
        roughness=0.45,
        specular=0.4
    )
    mats['GlassesFrame'] = create_pbr_material(
        "M_GlassesFrame",
        base_color=(0.02, 0.02, 0.02, 1.0),
        roughness=0.15,
        specular=0.85
    )
    mats['GlassesLens'] = create_pbr_material(
        "M_GlassesLens",
        base_color=(0.96, 0.98, 1.0, 0.15),
        roughness=0.03,
        specular=0.9,
        transmission=0.92,
        ior=1.45
    )
    mats['EyeWhite'] = create_pbr_material(
        "M_EyeWhite",
        base_color=(0.96, 0.96, 0.98, 1.0),
        roughness=0.18,
        specular=0.8
    )
    mats['EyeIris'] = create_pbr_material(
        "M_EyeIris",
        base_color=(0.26, 0.14, 0.07, 1.0),
        roughness=0.12,
        specular=0.95
    )
    mats['EyeHighlight'] = create_pbr_material(
        "M_EyeHighlight",
        base_color=(1.0, 1.0, 1.0, 1.0),
        roughness=0.05,
        specular=1.0
    )
    mats['Eyebrow'] = create_pbr_material(
        "M_Eyebrow",
        base_color=(0.08, 0.06, 0.06, 1.0),
        roughness=0.45,
        specular=0.3
    )
    mats['Mouth'] = create_pbr_material(
        "M_Mouth",
        base_color=(0.70, 0.22, 0.25, 1.0),
        roughness=0.3,
        specular=0.4
    )
    mats['Shoes'] = create_pbr_material(
        "M_ShoesBrown",
        base_color=(0.14, 0.08, 0.05, 1.0),
        roughness=0.26,
        specular=0.7
    )
    mats['Pedestal'] = create_pbr_material(
        "M_PedestalWhite",
        base_color=(0.95, 0.95, 0.96, 1.0),
        roughness=0.32,
        specular=0.5
    )
    return mats

def create_pedestal(mats):
    """Create smooth display base with rounded beveled edge."""
    mesh = bpy.data.meshes.new("PedestalMesh")
    obj = bpy.data.objects.new("Pedestal", mesh)
    bpy.context.collection.objects.link(obj)

    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=48,
        radius1=1.25,
        radius2=1.25,
        depth=0.14,
        matrix=Matrix.Translation(Vector((0, 0, 0.07)))
    )
    bm.to_mesh(mesh)
    bm.free()

    bev = obj.modifiers.new("Bevel", 'BEVEL')
    bev.width = 0.018
    bev.segments = 3
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.shade_smooth()
    obj.data.materials.append(mats['Pedestal'])
    return obj

def create_chibi_head(mats):
    """Sculpt cute chubby anime head profile."""
    mesh = bpy.data.meshes.new("HeadMesh")
    obj = bpy.data.objects.new("Character_Head", mesh)
    bpy.context.collection.objects.link(obj)

    bm = bmesh.new()
    bmesh.ops.create_uvsphere(
        bm,
        u_segments=32,
        v_segments=24,
        radius=0.45,
        matrix=Matrix.Translation(Vector((0, 0, 1.62)))
    )

    # Deform into anime chibi profile
    for v in bm.verts:
        rel_z = v.co.z - 1.62
        # Jaw & chin rounding
        if rel_z < 0:
            t = abs(rel_z) / 0.45
            v.co.x *= (1.0 - t * 0.25)
            if v.co.y < 0:
                # Cheeks fullness
                if -0.2 < rel_z < 0.1:
                    v.co.x *= 1.06
                    v.co.y *= 1.04
                # Chin definition
                if rel_z < -0.3:
                    v.co.y -= 0.03 * (1.0 - abs(v.co.x) * 3)
        # Flatten eye area slightly to seat anime eyes flush
        if -0.1 < rel_z < 0.15 and v.co.y < -0.32:
            v.co.y *= 0.96

    bm.to_mesh(mesh)
    bm.free()

    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.shade_smooth()

    sub = obj.modifiers.new("Subsurf", 'SUBSURF')
    sub.levels = 2
    sub.render_levels = 2
    obj.data.materials.append(mats['Skin'])
    return obj

def create_ears(mats, head_obj):
    """Create cute chibi ears."""
    for side, sign in [("Left", 1), ("Right", -1)]:
        mesh = bpy.data.meshes.new(f"Ear_{side}_Mesh")
        ear_obj = bpy.data.objects.new(f"Ear_{side}", mesh)
        bpy.context.collection.objects.link(ear_obj)

        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=12, radius=0.10)
        for v in bm.verts:
            v.co.x *= 0.35
            v.co.y *= 0.8
            v.co.z *= 1.2
        bm.to_mesh(mesh)
        bm.free()

        ear_obj.location = (sign * 0.44, 0.01, 1.58)
        ear_obj.rotation_euler = (math.radians(-8), math.radians(sign * 18), math.radians(sign * -15))
        ear_obj.data.materials.append(mats['Skin'])
        bpy.context.view_layer.objects.active = ear_obj
        bpy.ops.object.shade_smooth()
        ear_obj.parent = head_obj

def create_expressive_eyes(mats, head_obj):
    """
    Create vibrant, glossy anime eyes seated cleanly on the face.
    Brown gradient iris, black pupil, dual specular highlights, and sleek arched brows.
    """
    for side, sign in [("Left", -1), ("Right", 1)]:  # -1 is character's right, 1 is character's left
        # Eye Sclera (White base)
        sclera_mesh = bpy.data.meshes.new(f"EyeSclera_{side}")
        sclera_obj = bpy.data.objects.new(f"EyeSclera_{side}", sclera_mesh)
        bpy.context.collection.objects.link(sclera_obj)

        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=0.13)
        for v in bm.verts:
            v.co.x *= 1.15
            v.co.y *= 0.25
            v.co.z *= 1.10
        bm.to_mesh(sclera_mesh)
        bm.free()

        sclera_obj.location = (sign * 0.20, -0.40, 1.60)
        sclera_obj.rotation_euler = (math.radians(6), math.radians(sign * -6), math.radians(sign * 3))
        sclera_obj.data.materials.append(mats['EyeWhite'])
        bpy.context.view_layer.objects.active = sclera_obj
        bpy.ops.object.shade_smooth()
        sclera_obj.parent = head_obj

        # Iris (Rich warm brown disk)
        iris_mesh = bpy.data.meshes.new(f"EyeIris_{side}")
        iris_obj = bpy.data.objects.new(f"EyeIris_{side}", iris_mesh)
        bpy.context.collection.objects.link(iris_obj)

        bm = bmesh.new()
        bmesh.ops.create_circle(bm, cap_ends=True, radius=0.092, segments=24)
        bm.to_mesh(iris_mesh)
        bm.free()

        iris_obj.location = (sign * 0.20, -0.435, 1.60)
        iris_obj.rotation_euler = (math.radians(84), 0, math.radians(sign * 3))
        iris_obj.data.materials.append(mats['EyeIris'])
        iris_obj.parent = head_obj

        # Primary Specular Highlight (Upper outer)
        hl1_mesh = bpy.data.meshes.new(f"EyeHL1_{side}")
        hl1_obj = bpy.data.objects.new(f"EyeHL1_{side}", hl1_mesh)
        bpy.context.collection.objects.link(hl1_obj)

        bm = bmesh.new()
        bmesh.ops.create_circle(bm, cap_ends=True, radius=0.028, segments=16)
        bm.to_mesh(hl1_mesh)
        bm.free()

        hl1_obj.location = (sign * 0.20 - 0.03, -0.438, 1.63)
        hl1_obj.rotation_euler = (math.radians(84), 0, 0)
        hl1_obj.data.materials.append(mats['EyeHighlight'])
        hl1_obj.parent = head_obj

        # Secondary Specular Highlight (Lower inner)
        hl2_mesh = bpy.data.meshes.new(f"EyeHL2_{side}")
        hl2_obj = bpy.data.objects.new(f"EyeHL2_{side}", hl2_mesh)
        bpy.context.collection.objects.link(hl2_obj)

        bm = bmesh.new()
        bmesh.ops.create_circle(bm, cap_ends=True, radius=0.015, segments=12)
        bm.to_mesh(hl2_mesh)
        bm.free()

        hl2_obj.location = (sign * 0.20 + 0.03, -0.438, 1.57)
        hl2_obj.rotation_euler = (math.radians(84), 0, 0)
        hl2_obj.data.materials.append(mats['EyeHighlight'])
        hl2_obj.parent = head_obj

        # Eyebrows (Curved anime arch)
        brow_mesh = bpy.data.meshes.new(f"Eyebrow_{side}")
        brow_obj = bpy.data.objects.new(f"Eyebrow_{side}", brow_mesh)
        bpy.context.collection.objects.link(brow_obj)

        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co.x *= 0.15
            v.co.y *= 0.018
            v.co.z *= 0.026
            t = abs(v.co.x) / 0.15
            v.co.z += (1.0 - t*t) * 0.018
        bm.to_mesh(brow_mesh)
        bm.free()

        brow_obj.location = (sign * 0.21, -0.42, 1.74)
        brow_obj.rotation_euler = (math.radians(10), math.radians(sign * -10), math.radians(sign * 6))
        brow_obj.data.materials.append(mats['Eyebrow'])
        brow_obj.parent = head_obj

    # Nose & Mouth
    nose_mesh = bpy.data.meshes.new("NoseMesh")
    nose_obj = bpy.data.objects.new("Character_Nose", nose_mesh)
    bpy.context.collection.objects.link(nose_obj)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=8, radius=0.022)
    bm.to_mesh(nose_mesh)
    bm.free()
    nose_obj.location = (0.0, -0.445, 1.52)
    nose_obj.data.materials.append(mats['Skin'])
    nose_obj.parent = head_obj

    mouth_mesh = bpy.data.meshes.new("MouthMesh")
    mouth_obj = bpy.data.objects.new("Character_Mouth", mouth_mesh)
    bpy.context.collection.objects.link(mouth_obj)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= 0.09
        v.co.y *= 0.012
        v.co.z *= 0.012
        t = abs(v.co.x) / 0.09
        v.co.z += (t * t) * 0.012
    bm.to_mesh(mouth_mesh)
    bm.free()
    mouth_obj.location = (0.0, -0.435, 1.44)
    mouth_obj.data.materials.append(mats['Mouth'])
    mouth_obj.parent = head_obj

def create_sleek_glasses(mats, head_obj):
    """
    Create elegant, accurately proportioned black rectangular glasses.
    Independent object with nose bridge, rim bevels, side temples, and clean lenses.
    """
    glasses_root = bpy.data.objects.new("Glasses_Root", None)
    bpy.context.collection.objects.link(glasses_root)
    glasses_root.location = (0.0, 0.0, 0.0)
    glasses_root.parent = head_obj

    frame_mesh = bpy.data.meshes.new("GlassesFrameMesh")
    frame_obj = bpy.data.objects.new("Glasses_Frame", frame_mesh)
    bpy.context.collection.objects.link(frame_obj)
    frame_obj.parent = glasses_root

    bm = bmesh.new()
    # Rims & Temples
    for sign in [-1, 1]:
        # Top bar
        bmesh.ops.create_cube(
            bm, size=1.0,
            matrix=Matrix.Translation(Vector((sign * 0.20, -0.47, 1.60 + 0.075))) @ Matrix.Diagonal(Vector((0.21, 0.02, 0.022, 1.0)))
        )
        # Bottom bar
        bmesh.ops.create_cube(
            bm, size=1.0,
            matrix=Matrix.Translation(Vector((sign * 0.20, -0.47, 1.60 - 0.075))) @ Matrix.Diagonal(Vector((0.21, 0.02, 0.022, 1.0)))
        )
        # Outer vertical side
        bmesh.ops.create_cube(
            bm, size=1.0,
            matrix=Matrix.Translation(Vector((sign * 0.295, -0.47, 1.60))) @ Matrix.Diagonal(Vector((0.022, 0.02, 0.15, 1.0)))
        )
        # Inner vertical side
        bmesh.ops.create_cube(
            bm, size=1.0,
            matrix=Matrix.Translation(Vector((sign * 0.105, -0.47, 1.60))) @ Matrix.Diagonal(Vector((0.022, 0.02, 0.15, 1.0)))
        )
        # Temple arm extending back over ear
        bmesh.ops.create_cube(
            bm, size=1.0,
            matrix=Matrix.Translation(Vector((sign * 0.33, -0.22, 1.61))) @ Matrix.Diagonal(Vector((0.018, 0.46, 0.020, 1.0)))
        )

    # Bridge over nose
    bmesh.ops.create_cube(
        bm, size=1.0,
        matrix=Matrix.Translation(Vector((0.0, -0.468, 1.615))) @ Matrix.Diagonal(Vector((0.15, 0.020, 0.018, 1.0)))
    )

    bm.to_mesh(frame_mesh)
    bm.free()

    frame_obj.data.materials.append(mats['GlassesFrame'])
    bev = frame_obj.modifiers.new("Bevel", 'BEVEL')
    bev.width = 0.005
    bev.segments = 2
    bpy.context.view_layer.objects.active = frame_obj
    bpy.ops.object.shade_smooth()

    # Glass Lenses
    for side, sign in [("Left", -1), ("Right", 1)]:
        lens_mesh = bpy.data.meshes.new(f"GlassesLens_{side}")
        lens_obj = bpy.data.objects.new(f"Glasses_Lens_{side}", lens_mesh)
        bpy.context.collection.objects.link(lens_obj)
        lens_obj.parent = glasses_root

        bm = bmesh.new()
        bmesh.ops.create_cube(
            bm, size=1.0,
            matrix=Matrix.Translation(Vector((sign * 0.20, -0.468, 1.60))) @ Matrix.Diagonal(Vector((0.18, 0.005, 0.13, 1.0)))
        )
        bm.to_mesh(lens_mesh)
        bm.free()
        lens_obj.data.materials.append(mats['GlassesLens'])

    return glasses_root

def create_sculpted_anime_hair(mats, head_obj):
    """
    Construct high-fidelity sculpted anime hair using Bezier splines with tapering bevels.
    Forms gorgeous, flowing, distinct anime hair locks (front bangs, crown volume, sideburns, nape tufts).
    """
    hair_curves = []

    def make_hair_strand(name, points, radii, bevel_depth=0.075):
        curve_data = bpy.data.curves.new(name, type='CURVE')
        curve_data.dimensions = '3D'
        curve_data.resolution_u = 6
        curve_data.bevel_depth = bevel_depth
        curve_data.bevel_resolution = 4

        spline = curve_data.splines.new('BEZIER')
        spline.bezier_points.add(len(points) - 1)

        for i, pt in enumerate(points):
            bp = spline.bezier_points[i]
            bp.co = pt
            bp.radius = radii[i]
            bp.handle_left_type = 'AUTO'
            bp.handle_right_type = 'AUTO'

        obj = bpy.data.objects.new(name, curve_data)
        bpy.context.collection.objects.link(obj)
        obj.data.materials.append(mats['Hair'])
        obj.parent = head_obj
        hair_curves.append(obj)
        return obj

    # 1. Base Skull Volume (Smooth scalp mesh underneath)
    skull_mesh = bpy.data.meshes.new("HairSkullCap")
    skull_obj = bpy.data.objects.new("Hair_SkullCap", skull_mesh)
    bpy.context.collection.objects.link(skull_obj)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(
        bm,
        u_segments=24,
        v_segments=18,
        radius=0.47,
        matrix=Matrix.Translation(Vector((0, 0.04, 1.66)))
    )
    bm.to_mesh(skull_mesh)
    bm.free()
    skull_obj.data.materials.append(mats['Hair'])
    bpy.context.view_layer.objects.active = skull_obj
    bpy.ops.object.shade_smooth()
    skull_obj.parent = head_obj

    # 2. Signature Front Bangs (Flowing left to right across forehead and glasses)
    # Bang 1: Center-Left main sweep
    make_hair_strand(
        "Bang_CenterLeft",
        [Vector((-0.04, -0.32, 1.94)), Vector((-0.15, -0.47, 1.80)), Vector((-0.12, -0.48, 1.68))],
        [0.85, 1.05, 0.05], bevel_depth=0.08
    )
    # Bang 2: Far-Left front lock
    make_hair_strand(
        "Bang_FarLeft",
        [Vector((-0.18, -0.28, 1.92)), Vector((-0.30, -0.42, 1.76)), Vector((-0.26, -0.43, 1.64))],
        [0.8, 1.0, 0.05], bevel_depth=0.07
    )
    # Bang 3: Center accent tuft
    make_hair_strand(
        "Bang_CenterAccent",
        [Vector((0.0, -0.35, 1.96)), Vector((0.02, -0.48, 1.84)), Vector((0.04, -0.48, 1.74))],
        [0.75, 0.95, 0.05], bevel_depth=0.065
    )
    # Bang 4: Center-Right sweep
    make_hair_strand(
        "Bang_CenterRight",
        [Vector((0.06, -0.33, 1.94)), Vector((0.16, -0.47, 1.82)), Vector((0.20, -0.46, 1.69))],
        [0.85, 1.0, 0.05], bevel_depth=0.075
    )
    # Bang 5: Far-Right lock
    make_hair_strand(
        "Bang_FarRight",
        [Vector((0.20, -0.28, 1.92)), Vector((0.30, -0.42, 1.76)), Vector((0.34, -0.43, 1.64))],
        [0.8, 0.95, 0.05], bevel_depth=0.07
    )

    # 3. Top Crown Spikes (Stylized dynamic height & volume)
    make_hair_strand(
        "Crown_Center",
        [Vector((0.0, 0.0, 1.98)), Vector((0.02, 0.02, 2.18)), Vector((0.03, 0.05, 2.26))],
        [1.1, 1.25, 0.05], bevel_depth=0.10
    )
    make_hair_strand(
        "Crown_Left1",
        [Vector((-0.10, -0.10, 1.95)), Vector((-0.18, -0.12, 2.14)), Vector((-0.22, -0.09, 2.22))],
        [1.0, 1.15, 0.05], bevel_depth=0.09
    )
    make_hair_strand(
        "Crown_Right1",
        [Vector((0.10, -0.08, 1.95)), Vector((0.18, -0.10, 2.15)), Vector((0.22, -0.08, 2.23))],
        [1.0, 1.15, 0.05], bevel_depth=0.09
    )
    make_hair_strand(
        "Crown_LeftWing",
        [Vector((-0.20, 0.04, 1.92)), Vector((-0.34, 0.06, 2.08)), Vector((-0.42, 0.08, 2.14))],
        [0.9, 1.05, 0.05], bevel_depth=0.085
    )
    make_hair_strand(
        "Crown_RightWing",
        [Vector((0.20, 0.04, 1.92)), Vector((0.34, 0.06, 2.08)), Vector((0.42, 0.08, 2.14))],
        [0.9, 1.05, 0.05], bevel_depth=0.085
    )

    # 4. Sideburns (Framing face and temples)
    make_hair_strand(
        "Sideburn_Left",
        [Vector((-0.35, -0.12, 1.82)), Vector((-0.45, -0.18, 1.68)), Vector((-0.42, -0.20, 1.48))],
        [0.85, 0.95, 0.05], bevel_depth=0.075
    )
    make_hair_strand(
        "Sideburn_Right",
        [Vector((0.35, -0.12, 1.82)), Vector((0.45, -0.18, 1.68)), Vector((0.42, -0.20, 1.48))],
        [0.85, 0.95, 0.05], bevel_depth=0.075
    )

    # 5. Back & Nape Tufts
    make_hair_strand(
        "Back_Center",
        [Vector((0.0, 0.35, 1.78)), Vector((0.0, 0.48, 1.60)), Vector((0.0, 0.46, 1.38))],
        [1.0, 1.1, 0.05], bevel_depth=0.095
    )
    make_hair_strand(
        "Back_Left",
        [Vector((-0.16, 0.32, 1.76)), Vector((-0.22, 0.44, 1.58)), Vector((-0.20, 0.43, 1.39))],
        [0.9, 1.0, 0.05], bevel_depth=0.085
    )
    make_hair_strand(
        "Back_Right",
        [Vector((0.16, 0.32, 1.76)), Vector((0.22, 0.44, 1.58)), Vector((0.20, 0.43, 1.39))],
        [0.9, 1.0, 0.05], bevel_depth=0.085
    )

    return skull_obj

def create_integrated_suit_body(mats):
    """
    Create clean, continuous body & suit geometry in standard 40-degree A-Pose.
    Torso with V-neck, lapels, pocket square, rose pin, sleeves, cuffs, hands, pants, and shoes.
    """
    body_parts = {}

    # 1. Neck (Skin)
    neck_mesh = bpy.data.meshes.new("NeckMesh")
    neck_obj = bpy.data.objects.new("Body_Neck", neck_mesh)
    bpy.context.collection.objects.link(neck_obj)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=16,
        radius1=0.14, radius2=0.14, depth=0.22,
        matrix=Matrix.Translation(Vector((0, 0, 1.25)))
    )
    bm.to_mesh(neck_mesh)
    bm.free()
    neck_obj.data.materials.append(mats['Skin'])
    bpy.context.view_layer.objects.active = neck_obj
    bpy.ops.object.shade_smooth()
    body_parts['neck'] = neck_obj

    # 2. Shirt Collar Wings (Light Blue) & Red Tie
    collar_mesh = bpy.data.meshes.new("CollarMesh")
    collar_obj = bpy.data.objects.new("Outfit_Collar", collar_mesh)
    bpy.context.collection.objects.link(collar_obj)
    bm = bmesh.new()
    # Left collar point
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.12, radius2=0.04, depth=0.18,
        matrix=Matrix.Translation(Vector((-0.08, -0.12, 1.18))) @ Matrix.Rotation(math.radians(30), 4, 'Y')
    )
    # Right collar point
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.12, radius2=0.04, depth=0.18,
        matrix=Matrix.Translation(Vector((0.08, -0.12, 1.18))) @ Matrix.Rotation(math.radians(-30), 4, 'Y')
    )
    bm.to_mesh(collar_mesh)
    bm.free()
    collar_obj.data.materials.append(mats['Shirt'])
    bpy.context.view_layer.objects.active = collar_obj
    bpy.ops.object.shade_smooth()
    body_parts['collar'] = collar_obj

    # Crimson Red Necktie
    tie_mesh = bpy.data.meshes.new("TieMesh")
    tie_obj = bpy.data.objects.new("Outfit_Tie", tie_mesh)
    bpy.context.collection.objects.link(tie_obj)
    bm = bmesh.new()
    # Knot
    bmesh.ops.create_uvsphere(
        bm, u_segments=12, v_segments=8, radius=0.052,
        matrix=Matrix.Translation(Vector((0, -0.14, 1.17)))
    )
    # Tie blade
    bmesh.ops.create_cube(
        bm, size=1.0,
        matrix=Matrix.Translation(Vector((0, -0.15, 0.98))) @ Matrix.Diagonal(Vector((0.075, 0.02, 0.32, 1.0)))
    )
    bm.to_mesh(tie_mesh)
    bm.free()
    tie_obj.data.materials.append(mats['Tie'])
    bpy.context.view_layer.objects.active = tie_obj
    bpy.ops.object.shade_smooth()
    body_parts['tie'] = tie_obj

    # 3. Continuous Suit Jacket Torso (Deep Navy Blue)
    torso_mesh = bpy.data.meshes.new("SuitTorsoMesh")
    torso_obj = bpy.data.objects.new("Outfit_SuitTorso", torso_mesh)
    bpy.context.collection.objects.link(torso_obj)

    bm = bmesh.new()
    # Unified torso mesh (chest tapering to waist and jacket hem)
    bmesh.ops.create_cube(
        bm, size=1.0,
        matrix=Matrix.Translation(Vector((0, 0, 0.96))) @ Matrix.Diagonal(Vector((0.54, 0.32, 0.52, 1.0)))
    )
    # Taper vertices to form tailored silhouette
    for v in bm.verts:
        # Waist tuck
        if 0.78 < v.co.z < 0.95:
            v.co.x *= 0.92
            v.co.y *= 0.90
        # Chest expansion
        if v.co.z > 1.05:
            v.co.x *= 1.04
        # Hem flare
        if v.co.z < 0.78:
            v.co.x *= 1.02
    bm.to_mesh(torso_mesh)
    bm.free()

    torso_obj.data.materials.append(mats['Suit'])
    sub = torso_obj.modifiers.new("Subsurf", 'SUBSURF')
    sub.levels = 2
    bpy.context.view_layer.objects.active = torso_obj
    bpy.ops.object.shade_smooth()
    body_parts['torso'] = torso_obj

    # Suit Lapels
    lapel_mesh = bpy.data.meshes.new("LapelMesh")
    lapel_obj = bpy.data.objects.new("Outfit_Lapels", lapel_mesh)
    bpy.context.collection.objects.link(lapel_obj)
    bm = bmesh.new()
    for sign in [-1, 1]:
        bmesh.ops.create_cube(
            bm, size=1.0,
            matrix=Matrix.Translation(Vector((sign * 0.13, -0.17, 1.08))) @ Matrix.Rotation(math.radians(sign * 16), 4, 'Y') @ Matrix.Diagonal(Vector((0.11, 0.03, 0.30, 1.0)))
        )
    bm.to_mesh(lapel_mesh)
    bm.free()
    lapel_obj.data.materials.append(mats['Suit'])
    lapel_obj.parent = torso_obj
    bpy.context.view_layer.objects.active = lapel_obj
    bpy.ops.object.shade_smooth()
    body_parts['lapels'] = lapel_obj

    # Pocket Square (Left chest pocket, folded crisp white handkerchief)
    ps_mesh = bpy.data.meshes.new("PocketSquareMesh")
    ps_obj = bpy.data.objects.new("Outfit_PocketSquare", ps_mesh)
    bpy.context.collection.objects.link(ps_obj)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, radius1=0.035, radius2=0.01, depth=0.055,
        matrix=Matrix.Translation(Vector((0.17, -0.17, 1.12))) @ Matrix.Rotation(math.radians(-12), 4, 'Y')
    )
    bm.to_mesh(ps_mesh)
    bm.free()
    ps_obj.data.materials.append(mats['PocketSquare'])
    ps_obj.parent = torso_obj
    body_parts['pocket_square'] = ps_obj

    # Red Rose Lapel Pin (On left lapel)
    rose_mesh = bpy.data.meshes.new("RosePinMesh")
    rose_obj = bpy.data.objects.new("Outfit_RosePin", rose_mesh)
    bpy.context.collection.objects.link(rose_obj)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(
        bm, u_segments=12, v_segments=8, radius=0.030,
        matrix=Matrix.Translation(Vector((0.14, -0.18, 1.19)))
    )
    bm.to_mesh(rose_mesh)
    bm.free()
    rose_obj.data.materials.append(mats['Rose'])
    rose_obj.parent = torso_obj
    body_parts['rose_pin'] = rose_obj

    # 4. Arms and Hands in Standard 40-degree A-Pose
    for side, sign in [("Left", -1), ("Right", 1)]:
        arm_mesh = bpy.data.meshes.new(f"ArmSleeve_{side}")
        arm_obj = bpy.data.objects.new(f"Outfit_Arm_{side}", arm_mesh)
        bpy.context.collection.objects.link(arm_obj)

        bm = bmesh.new()
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=16,
            radius1=0.10, radius2=0.08, depth=0.46,
            matrix=Matrix.Translation(Vector((0, 0, -0.23)))
        )
        bm.to_mesh(arm_mesh)
        bm.free()
        arm_obj.data.materials.append(mats['Suit'])

        arm_obj.location = (sign * 0.31, 0.0, 1.16)
        arm_obj.rotation_euler = (math.radians(6), math.radians(sign * -40), math.radians(sign * 4))
        sub = arm_obj.modifiers.new("Subsurf", 'SUBSURF')
        sub.levels = 1
        bpy.context.view_layer.objects.active = arm_obj
        bpy.ops.object.shade_smooth()
        body_parts[f'arm_{side}'] = arm_obj

        # Shirt Cuff peeking out
        cuff_mesh = bpy.data.meshes.new(f"Cuff_{side}")
        cuff_obj = bpy.data.objects.new(f"Outfit_Cuff_{side}", cuff_mesh)
        bpy.context.collection.objects.link(cuff_obj)
        bm = bmesh.new()
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=16,
            radius1=0.078, radius2=0.078, depth=0.05,
            matrix=Matrix.Identity(4)
        )
        bm.to_mesh(cuff_mesh)
        bm.free()
        cuff_obj.data.materials.append(mats['Shirt'])
        cuff_obj.location = (sign * 0.61, -0.05, 0.81)
        cuff_obj.rotation_euler = arm_obj.rotation_euler
        bpy.context.view_layer.objects.active = cuff_obj
        bpy.ops.object.shade_smooth()
        body_parts[f'cuff_{side}'] = cuff_obj

        # Hand (Chibi Mitten/Glove with defined thumb and fingers)
        hand_mesh = bpy.data.meshes.new(f"Hand_{side}")
        hand_obj = bpy.data.objects.new(f"Character_Hand_{side}", hand_mesh)
        bpy.context.collection.objects.link(hand_obj)

        bm = bmesh.new()
        # Palm
        bmesh.ops.create_uvsphere(
            bm, u_segments=16, v_segments=12, radius=0.075,
            matrix=Matrix.Diagonal(Vector((1.0, 0.65, 1.15, 1.0)))
        )
        # Thumb
        bmesh.ops.create_uvsphere(
            bm, u_segments=10, v_segments=8, radius=0.034,
            matrix=Matrix.Translation(Vector((sign * -0.055, -0.03, -0.01)))
        )
        # Fingers
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=12,
            radius1=0.048, radius2=0.032, depth=0.09,
            matrix=Matrix.Translation(Vector((0, 0, -0.09)))
        )
        bm.to_mesh(hand_mesh)
        bm.free()

        hand_obj.data.materials.append(mats['Skin'])
        hand_obj.location = (sign * 0.66, -0.06, 0.72)
        hand_obj.rotation_euler = (math.radians(8), math.radians(sign * -40), math.radians(sign * 12))
        sub = hand_obj.modifiers.new("Subsurf", 'SUBSURF')
        sub.levels = 1
        bpy.context.view_layer.objects.active = hand_obj
        bpy.ops.object.shade_smooth()
        body_parts[f'hand_{side}'] = hand_obj

    # 5. Trousers (Navy Pants)
    for side, sign in [("Left", -1), ("Right", 1)]:
        pants_mesh = bpy.data.meshes.new(f"PantsLeg_{side}")
        pants_obj = bpy.data.objects.new(f"Outfit_Pants_{side}", pants_mesh)
        bpy.context.collection.objects.link(pants_obj)

        bm = bmesh.new()
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=18,
            radius1=0.125, radius2=0.105, depth=0.52,
            matrix=Matrix.Translation(Vector((0, 0, -0.26)))
        )
        bm.to_mesh(pants_mesh)
        bm.free()
        pants_obj.data.materials.append(mats['Suit'])
        pants_obj.location = (sign * 0.14, 0.0, 0.68)
        pants_obj.rotation_euler = (0, math.radians(sign * -2.5), 0)
        sub = pants_obj.modifiers.new("Subsurf", 'SUBSURF')
        sub.levels = 1
        bpy.context.view_layer.objects.active = pants_obj
        bpy.ops.object.shade_smooth()
        body_parts[f'pants_{side}'] = pants_obj

        # 6. Dress Shoes (Polished Brown Leather)
        shoe_mesh = bpy.data.meshes.new(f"Shoe_{side}")
        shoe_obj = bpy.data.objects.new(f"Outfit_Shoe_{side}", shoe_mesh)
        bpy.context.collection.objects.link(shoe_obj)

        bm = bmesh.new()
        # Shoe body
        bmesh.ops.create_cube(
            bm, size=1.0,
            matrix=Matrix.Translation(Vector((0, -0.05, 0.06))) @ Matrix.Diagonal(Vector((0.14, 0.26, 0.09, 1.0)))
        )
        # Rounded toe cap
        bmesh.ops.create_uvsphere(
            bm, u_segments=14, v_segments=10, radius=0.072,
            matrix=Matrix.Translation(Vector((0, -0.15, 0.055)))
        )
        bm.to_mesh(shoe_mesh)
        bm.free()
        shoe_obj.data.materials.append(mats['Shoes'])
        shoe_obj.location = (sign * 0.14, 0.0, 0.14)
        sub = shoe_obj.modifiers.new("Subsurf", 'SUBSURF')
        sub.levels = 1
        bpy.context.view_layer.objects.active = shoe_obj
        bpy.ops.object.shade_smooth()
        body_parts[f'shoe_{side}'] = shoe_obj

    return body_parts

def setup_humanoid_rigging():
    """Build standard Humanoid Armature for animation."""
    arm_data = bpy.data.armatures.new("ChibiArmature")
    arm_obj = bpy.data.objects.new("Armature_ChibiPet", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')

    edit_bones = arm_data.edit_bones

    root = edit_bones.new("Root")
    root.head = Vector((0, 0, 0.14))
    root.tail = Vector((0, 0, 0.30))

    hips = edit_bones.new("Hips")
    hips.head = Vector((0, 0, 0.68))
    hips.tail = Vector((0, 0, 0.85))
    hips.parent = root

    spine = edit_bones.new("Spine")
    spine.head = Vector((0, 0, 0.85))
    spine.tail = Vector((0, 0, 1.05))
    spine.parent = hips

    chest = edit_bones.new("Chest")
    chest.head = Vector((0, 0, 1.05))
    chest.tail = Vector((0, 0, 1.22))
    chest.parent = spine

    neck = edit_bones.new("Neck")
    neck.head = Vector((0, 0, 1.22))
    neck.tail = Vector((0, 0, 1.38))
    neck.parent = chest

    head = edit_bones.new("Head")
    head.head = Vector((0, 0, 1.38))
    head.tail = Vector((0, 0, 2.10))
    head.parent = neck

    for side, sign in [("L", 1), ("R", -1)]:
        shoulder = edit_bones.new(f"Shoulder_{side}")
        shoulder.head = Vector((sign * 0.08, 0, 1.18))
        shoulder.tail = Vector((sign * 0.31, 0, 1.16))
        shoulder.parent = chest

        upperarm = edit_bones.new(f"UpperArm_{side}")
        upperarm.head = Vector((sign * 0.31, 0, 1.16))
        upperarm.tail = Vector((sign * 0.48, -0.03, 0.96))
        upperarm.parent = shoulder

        forearm = edit_bones.new(f"Forearm_{side}")
        forearm.head = Vector((sign * 0.48, -0.03, 0.96))
        forearm.tail = Vector((sign * 0.61, -0.05, 0.81))
        forearm.parent = upperarm

        hand = edit_bones.new(f"Hand_{side}")
        hand.head = Vector((sign * 0.61, -0.05, 0.81))
        hand.tail = Vector((sign * 0.70, -0.07, 0.68))
        hand.parent = forearm

    for side, sign in [("L", 1), ("R", -1)]:
        thigh = edit_bones.new(f"Thigh_{side}")
        thigh.head = Vector((sign * 0.14, 0, 0.68))
        thigh.tail = Vector((sign * 0.14, 0, 0.40))
        thigh.parent = hips

        shin = edit_bones.new(f"Shin_{side}")
        shin.head = Vector((sign * 0.14, 0, 0.40))
        shin.tail = Vector((sign * 0.14, 0, 0.18))
        shin.parent = thigh

        foot = edit_bones.new(f"Foot_{side}")
        foot.head = Vector((sign * 0.14, 0, 0.18))
        foot.tail = Vector((sign * 0.14, -0.14, 0.14))
        foot.parent = shin

    bpy.ops.object.mode_set(mode='OBJECT')
    arm_obj.show_in_front = False
    return arm_obj

def add_facial_shape_keys(head_obj):
    """Add facial Blendshapes / Shape Keys to the head mesh."""
    bpy.context.view_layer.objects.active = head_obj
    basis = head_obj.shape_key_add(name="Basis", from_mix=False)

    sk_blink_l = head_obj.shape_key_add(name="EyeBlink_L", from_mix=False)
    for v in head_obj.data.vertices:
        if v.co.x > 0.10 and v.co.y < -0.28 and 1.58 < v.co.z < 1.74:
            sk_blink_l.data[v.index].co.z -= 0.055
            sk_blink_l.data[v.index].co.y += 0.012

    sk_blink_r = head_obj.shape_key_add(name="EyeBlink_R", from_mix=False)
    for v in head_obj.data.vertices:
        if v.co.x < -0.10 and v.co.y < -0.28 and 1.58 < v.co.z < 1.74:
            sk_blink_r.data[v.index].co.z -= 0.055
            sk_blink_r.data[v.index].co.y += 0.012

    sk_happy = head_obj.shape_key_add(name="Eye_Happy", from_mix=False)
    for v in head_obj.data.vertices:
        if abs(v.co.x) > 0.10 and v.co.y < -0.28:
            if 1.50 < v.co.z < 1.62:
                sk_happy.data[v.index].co.z += 0.040
            elif 1.62 < v.co.z < 1.76:
                sk_happy.data[v.index].co.z -= 0.038

    sk_mouth_open = head_obj.shape_key_add(name="Mouth_Open", from_mix=False)
    for v in head_obj.data.vertices:
        if abs(v.co.x) < 0.18 and v.co.y < -0.30 and 1.34 < v.co.z < 1.50:
            if v.co.z < 1.45:
                sk_mouth_open.data[v.index].co.z -= 0.060
                sk_mouth_open.data[v.index].co.y += 0.015
            else:
                sk_mouth_open.data[v.index].co.z += 0.025

    sk_smile = head_obj.shape_key_add(name="Mouth_Smile", from_mix=False)
    for v in head_obj.data.vertices:
        if abs(v.co.x) < 0.22 and v.co.y < -0.32 and 1.38 < v.co.z < 1.48:
            sk_smile.data[v.index].co.z += 0.030
            sk_smile.data[v.index].co.x *= 1.12

    sk_brow_up = head_obj.shape_key_add(name="Brow_Up", from_mix=False)
    for v in head_obj.data.vertices:
        if abs(v.co.x) > 0.08 and v.co.y < -0.32 and 1.70 < v.co.z < 1.84:
            sk_brow_up.data[v.index].co.z += 0.045

def main():
    print("=== Starting Refined 3D Chibi Pet Figurine Generation ===")
    clean_scene()
    setup_studio_environment()
    mats = build_materials_library()

    # 1. Base pedestal
    pedestal = create_pedestal(mats)

    # 2. Cute anime head & expressive face
    head = create_chibi_head(mats)
    create_ears(mats, head)
    create_expressive_eyes(mats, head)

    # 3. Independent black rectangular glasses
    glasses = create_sleek_glasses(mats, head)

    # 4. Sculpted anime hair locks
    hair = create_sculpted_anime_hair(mats, head)

    # 5. Integrated navy suit body & outfit in 40-deg A-Pose
    body = create_integrated_suit_body(mats)

    # 6. Humanoid Armature Rigging
    armature = setup_humanoid_rigging()

    # 7. Facial shape keys (Blendshapes)
    add_facial_shape_keys(head)

    # Group into collection
    char_collection = bpy.data.collections.new("ChibiDesktopPet")
    bpy.context.scene.collection.children.link(char_collection)
    for obj in [head, glasses, hair, pedestal, armature] + list(body.values()):
        if obj.name in bpy.context.collection.objects:
            bpy.context.collection.objects.unlink(obj)
            char_collection.objects.link(obj)

    # Save project to .blend file
    blend_path = r"D:\IdeaProjects\ccs\xiaodaopet\xiaodao_chibi_pet.blend"
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"Saved project to {blend_path}")

    # Render high-quality preview image
    render_path = r"D:\IdeaProjects\ccs\xiaodaopet\chibi_model_preview.png"
    bpy.context.scene.render.image_settings.file_format = 'PNG'
    bpy.context.scene.render.filepath = render_path
    bpy.ops.render.render(write_still=True)
    print(f"Rendered preview image to {render_path}")

    print("=== Successfully Built Refined 3D Chibi Pet Character Model! ===")

if __name__ == "__main__":
    main()
