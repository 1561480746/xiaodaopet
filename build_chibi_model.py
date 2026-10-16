"""
3D Chibi Desktop Pet Character Model Generator for Blender 4.x / 5.x
Features:
- Complete stylized chibi figurine based strictly on reference images:
  - Layered anime spiky hair with highlights
  - Independent black-framed rectangular glasses + transparent lenses
  - Expressive anime eyes (warm brown iris, pupil, specular star)
  - Tailored dark navy suit, light blue collared shirt, red necktie
  - Left breast pocket with white pocket square + red rose lapel pin
  - Dark navy trousers and polished dark brown dress shoes
  - Chibi hands in standard 40-degree A-Pose
  - Circular white display pedestal
- PBR Principled BSDF Materials with SSS skin, matte fabric, polished leather, gloss glasses
- Humanoid Armature Rigging (Root, Hips, Spine, Chest, Neck, Head, Arms, Hands, Legs, Feet)
- Facial Shape Keys (Blendshapes): Basis, EyeBlink_L, EyeBlink_R, Eye_Happy, Eye_Surprised, Mouth_Open, Mouth_Smile, Brow_Up
"""

import bpy
import bmesh
import math
from mathutils import Vector, Matrix, Euler

def clean_scene():
    """Clear default objects (meshes, curves, armatures) but preserve collections if needed."""
    if bpy.context.active_object and bpy.context.active_object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT')
    for obj in list(bpy.data.objects):
        if obj.type in {'MESH', 'ARMATURE', 'CURVE'}:
            bpy.data.objects.remove(obj, do_unlink=True)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)
    for arm in list(bpy.data.armatures):
        bpy.data.armatures.remove(arm)

def setup_studio_environment():
    """Setup clean studio lighting and camera framing for character viewing."""
    world = bpy.context.scene.world
    if not world:
        world = bpy.data.worlds.new("StudioWorld")
        bpy.context.scene.world = world
    world.use_nodes = True
    bg_node = next((n for n in world.node_tree.nodes if n.type == 'BACKGROUND'), None)
    if bg_node:
        bg_node.inputs['Color'].default_value = (0.92, 0.93, 0.95, 1.0)
        bg_node.inputs['Strength'].default_value = 0.85

    # Setup Lights
    for light_name in ['KeyLight', 'FillLight', 'RimLight']:
        if light_name in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[light_name], do_unlink=True)

    # Key light (warm, front-right)
    key_data = bpy.data.lights.new(name="KeyLight", type='AREA')
    key_data.energy = 280.0
    key_data.size = 2.0
    key_data.color = (1.0, 0.98, 0.95)
    key_obj = bpy.data.objects.new(name="KeyLight", object_data=key_data)
    bpy.context.collection.objects.link(key_obj)
    key_obj.location = (2.2, -2.6, 3.2)
    key_obj.rotation_euler = (math.radians(45), math.radians(15), math.radians(40))

    # Fill light (cool, front-left)
    fill_data = bpy.data.lights.new(name="FillLight", type='AREA')
    fill_data.energy = 140.0
    fill_data.size = 2.5
    fill_data.color = (0.92, 0.96, 1.0)
    fill_obj = bpy.data.objects.new(name="FillLight", object_data=fill_data)
    bpy.context.collection.objects.link(fill_obj)
    fill_obj.location = (-2.4, -2.2, 2.5)
    fill_obj.rotation_euler = (math.radians(45), math.radians(-15), math.radians(-40))

    # Rim light (back-top-left for hair and silhouette separation)
    rim_data = bpy.data.lights.new(name="RimLight", type='SPOT')
    rim_data.energy = 380.0
    rim_data.spot_size = math.radians(65)
    rim_data.color = (1.0, 1.0, 1.0)
    rim_obj = bpy.data.objects.new(name="RimLight", object_data=rim_data)
    bpy.context.collection.objects.link(rim_obj)
    rim_obj.location = (-1.5, 2.8, 3.5)
    rim_obj.rotation_euler = (math.radians(-130), math.radians(20), math.radians(-160))

    # Setup Camera
    cam_obj = bpy.data.objects.get("Camera")
    if not cam_obj:
        cam_data = bpy.data.cameras.new(name="Camera")
        cam_obj = bpy.data.objects.new(name="Camera", object_data=cam_data)
        bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = (0.0, -4.2, 1.35)
    cam_obj.rotation_euler = (math.radians(88), 0.0, 0.0)
    cam_obj.data.lens = 70
    bpy.context.scene.camera = cam_obj

def create_pbr_material(name, base_color, roughness=0.5, specular=0.5, metallic=0.0, sss_weight=0.0, sss_color=None, transmission=0.0, ior=1.45):
    """Create a high-quality Principled BSDF material compatible with Blender 4.x/5.x."""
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
    """Create all specific materials for the Chibi figurine."""
    mats = {}
    mats['Skin'] = create_pbr_material(
        "M_Skin",
        base_color=(0.96, 0.83, 0.77, 1.0),
        roughness=0.42,
        specular=0.45,
        sss_weight=0.18,
        sss_color=(0.95, 0.45, 0.25)
    )
    mats['Hair'] = create_pbr_material(
        "M_Hair",
        base_color=(0.10, 0.08, 0.08, 1.0),
        roughness=0.38,
        specular=0.55
    )
    mats['Suit'] = create_pbr_material(
        "M_SuitNavy",
        base_color=(0.07, 0.09, 0.19, 1.0),
        roughness=0.68,
        specular=0.35
    )
    mats['Shirt'] = create_pbr_material(
        "M_ShirtBlue",
        base_color=(0.76, 0.84, 0.94, 1.0),
        roughness=0.55,
        specular=0.3
    )
    mats['Tie'] = create_pbr_material(
        "M_TieRed",
        base_color=(0.75, 0.06, 0.09, 1.0),
        roughness=0.32,
        specular=0.6
    )
    mats['Rose'] = create_pbr_material(
        "M_RoseRed",
        base_color=(0.85, 0.05, 0.10, 1.0),
        roughness=0.4,
        specular=0.5
    )
    mats['PocketSquare'] = create_pbr_material(
        "M_PocketSquare",
        base_color=(0.96, 0.96, 0.98, 1.0),
        roughness=0.5,
        specular=0.4
    )
    mats['GlassesFrame'] = create_pbr_material(
        "M_GlassesFrame",
        base_color=(0.02, 0.02, 0.02, 1.0),
        roughness=0.18,
        specular=0.8
    )
    mats['GlassesLens'] = create_pbr_material(
        "M_GlassesLens",
        base_color=(0.95, 0.98, 1.0, 0.2),
        roughness=0.04,
        specular=0.9,
        transmission=0.92,
        ior=1.45
    )
    mats['EyeWhite'] = create_pbr_material(
        "M_EyeWhite",
        base_color=(0.96, 0.96, 0.97, 1.0),
        roughness=0.2,
        specular=0.7
    )
    mats['EyeIris'] = create_pbr_material(
        "M_EyeIris",
        base_color=(0.28, 0.15, 0.08, 1.0),
        roughness=0.15,
        specular=0.9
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
        roughness=0.5,
        specular=0.3
    )
    mats['MouthInterior'] = create_pbr_material(
        "M_MouthInterior",
        base_color=(0.65, 0.18, 0.22, 1.0),
        roughness=0.3,
        specular=0.4
    )
    mats['Shoes'] = create_pbr_material(
        "M_ShoesBrown",
        base_color=(0.14, 0.08, 0.05, 1.0),
        roughness=0.28,
        specular=0.65
    )
    mats['Pedestal'] = create_pbr_material(
        "M_PedestalWhite",
        base_color=(0.94, 0.95, 0.96, 1.0),
        roughness=0.35,
        specular=0.5
    )
    return mats

def create_cylinder_mesh(bm, radius, depth, segments=16, matrix=Matrix.Identity(4)):
    """Helper to create a cylinder using bmesh.ops.create_cone."""
    return bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius,
        radius2=radius,
        depth=depth,
        matrix=matrix
    )

def create_pedestal(mats):
    """Create the circular figurine display base with beveled edge."""
    mesh = bpy.data.meshes.new("PedestalMesh")
    obj = bpy.data.objects.new("Pedestal", mesh)
    bpy.context.collection.objects.link(obj)

    bm = bmesh.new()
    create_cylinder_mesh(
        bm,
        radius=1.35,
        depth=0.18,
        segments=48,
        matrix=Matrix.Translation(Vector((0, 0, 0.09)))
    )
    bm.to_mesh(mesh)
    bm.free()

    bev = obj.modifiers.new("Bevel", 'BEVEL')
    bev.width = 0.02
    bev.segments = 3
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.shade_smooth()

    obj.data.materials.append(mats['Pedestal'])
    return obj

def create_chibi_head(mats):
    """Create stylized cute chibi head mesh with chubby anime cheeks."""
    mesh = bpy.data.meshes.new("HeadMesh")
    obj = bpy.data.objects.new("Character_Head", mesh)
    bpy.context.collection.objects.link(obj)

    bm = bmesh.new()
    bmesh.ops.create_uvsphere(
        bm,
        u_segments=32,
        v_segments=24,
        radius=0.52,
        matrix=Matrix.Translation(Vector((0, 0, 1.88)))
    )

    for v in bm.verts:
        rel_z = v.co.z - 1.88
        if rel_z < 0:
            t = abs(rel_z) / 0.52
            v.co.x *= (1.0 - t * 0.28)
            if v.co.y < 0:
                if -0.2 < rel_z < 0.1:
                    v.co.x *= 1.08
                    v.co.y *= 1.05
                if rel_z < -0.35:
                    v.co.y -= 0.04 * (1.0 - abs(v.co.x) * 3)
        if v.co.y > 0:
            v.co.y *= 1.04

    bm.to_mesh(mesh)
    bm.free()

    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.shade_smooth()

    sub = obj.modifiers.new("Subsurf", 'SUBSURF')
    sub.levels = 1
    sub.render_levels = 2

    obj.data.materials.append(mats['Skin'])
    return obj

def create_ears(mats, head_obj):
    """Create stylized chibi ears on left and right."""
    for side, sign in [("Left", 1), ("Right", -1)]:
        mesh = bpy.data.meshes.new(f"Ear_{side}_Mesh")
        ear_obj = bpy.data.objects.new(f"Ear_{side}", mesh)
        bpy.context.collection.objects.link(ear_obj)

        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=12, radius=0.12)
        for v in bm.verts:
            v.co.x *= 0.35
            v.co.y *= 0.75
            v.co.z *= 1.15
        bm.to_mesh(mesh)
        bm.free()

        ear_obj.location = (sign * 0.51, 0.02, 1.84)
        ear_obj.rotation_euler = (math.radians(-10), math.radians(sign * 18), math.radians(sign * -15))
        ear_obj.data.materials.append(mats['Skin'])
        ear_obj.parent = head_obj

def create_eyes_and_brows(mats, head_obj):
    """Create big expressive anime eyes, pupils, specular highlights, and eyebrows."""
    for side, sign in [("Left", -1), ("Right", 1)]:
        sclera_mesh = bpy.data.meshes.new(f"EyeSclera_{side}")
        sclera_obj = bpy.data.objects.new(f"EyeSclera_{side}", sclera_mesh)
        bpy.context.collection.objects.link(sclera_obj)

        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=16, radius=0.15)
        for v in bm.verts:
            v.co.x *= 1.15
            v.co.y *= 0.35
            v.co.z *= 1.1
        bm.to_mesh(sclera_mesh)
        bm.free()

        sclera_obj.location = (sign * 0.23, -0.47, 1.86)
        sclera_obj.rotation_euler = (math.radians(5), math.radians(sign * -6), math.radians(sign * 4))
        sclera_obj.data.materials.append(mats['EyeWhite'])
        sclera_obj.parent = head_obj

        # Iris
        iris_mesh = bpy.data.meshes.new(f"EyeIris_{side}")
        iris_obj = bpy.data.objects.new(f"EyeIris_{side}", iris_mesh)
        bpy.context.collection.objects.link(iris_obj)

        bm = bmesh.new()
        bmesh.ops.create_circle(bm, cap_ends=True, radius=0.105, segments=24)
        bm.to_mesh(iris_mesh)
        bm.free()

        iris_obj.location = (sign * 0.23, -0.525, 1.86)
        iris_obj.rotation_euler = (math.radians(90), 0, math.radians(sign * 4))
        iris_obj.data.materials.append(mats['EyeIris'])
        iris_obj.parent = head_obj

        # Specular Highlight
        hl_mesh = bpy.data.meshes.new(f"EyeHighlight_{side}")
        hl_obj = bpy.data.objects.new(f"EyeHighlight_{side}", hl_mesh)
        bpy.context.collection.objects.link(hl_obj)

        bm = bmesh.new()
        bmesh.ops.create_circle(bm, cap_ends=True, radius=0.032, segments=16)
        bm.to_mesh(hl_mesh)
        bm.free()

        hl_obj.location = (sign * 0.23 - 0.035, -0.53, 1.895)
        hl_obj.rotation_euler = (math.radians(90), 0, 0)
        hl_obj.data.materials.append(mats['EyeHighlight'])
        hl_obj.parent = head_obj

        # Eyebrow
        brow_mesh = bpy.data.meshes.new(f"Eyebrow_{side}")
        brow_obj = bpy.data.objects.new(f"Eyebrow_{side}", brow_mesh)
        bpy.context.collection.objects.link(brow_obj)

        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co.x *= 0.17
            v.co.y *= 0.025
            v.co.z *= 0.032
            t = abs(v.co.x) / 0.17
            v.co.z += (1.0 - t*t) * 0.02
        bm.to_mesh(brow_mesh)
        bm.free()

        brow_obj.location = (sign * 0.24, -0.495, 2.03)
        brow_obj.rotation_euler = (math.radians(10), math.radians(sign * -12), math.radians(sign * 8))
        brow_obj.data.materials.append(mats['Eyebrow'])
        brow_obj.parent = head_obj

def create_mouth_and_nose(mats, head_obj):
    """Create cute small anime nose and mouth smile."""
    nose_mesh = bpy.data.meshes.new("NoseMesh")
    nose_obj = bpy.data.objects.new("Character_Nose", nose_mesh)
    bpy.context.collection.objects.link(nose_obj)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.03)
    for v in bm.verts:
        v.co.y *= 1.4
    bm.to_mesh(nose_mesh)
    bm.free()
    nose_obj.location = (0.0, -0.525, 1.77)
    nose_obj.data.materials.append(mats['Skin'])
    nose_obj.parent = head_obj

    mouth_mesh = bpy.data.meshes.new("MouthMesh")
    mouth_obj = bpy.data.objects.new("Character_Mouth", mouth_mesh)
    bpy.context.collection.objects.link(mouth_obj)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= 0.12
        v.co.y *= 0.015
        v.co.z *= 0.015
        t = abs(v.co.x) / 0.12
        v.co.z += (t * t) * 0.015
    bm.to_mesh(mouth_mesh)
    bm.free()
    mouth_obj.location = (0.0, -0.51, 1.68)
    mouth_obj.rotation_euler = (math.radians(-10), 0, 0)
    mouth_obj.data.materials.append(mats['MouthInterior'])
    mouth_obj.parent = head_obj

def create_glasses(mats, head_obj):
    """Create independent black-framed rectangular glasses + transparent lenses."""
    glasses_group = bpy.data.objects.new("Glasses_Root", None)
    bpy.context.collection.objects.link(glasses_group)
    glasses_group.location = (0.0, 0.0, 0.0)
    glasses_group.parent = head_obj

    frame_mesh = bpy.data.meshes.new("GlassesFrameMesh")
    frame_obj = bpy.data.objects.new("Glasses_Frame", frame_mesh)
    bpy.context.collection.objects.link(frame_obj)
    frame_obj.parent = glasses_group

    bm = bmesh.new()
    for sign in [-1, 1]:
        # Top bar
        bmesh.ops.create_cube(
            bm, size=1.0,
            matrix=Matrix.Translation(Vector((sign * 0.23, -0.56, 1.86 + 0.10))) @ Matrix.Diagonal(Vector((0.27, 0.035, 0.035, 1.0)))
        )
        # Bottom bar
        bmesh.ops.create_cube(
            bm, size=1.0,
            matrix=Matrix.Translation(Vector((sign * 0.23, -0.56, 1.86 - 0.10))) @ Matrix.Diagonal(Vector((0.27, 0.035, 0.035, 1.0)))
        )
        # Outer vertical side
        bmesh.ops.create_cube(
            bm, size=1.0,
            matrix=Matrix.Translation(Vector((sign * 0.355, -0.56, 1.86))) @ Matrix.Diagonal(Vector((0.035, 0.035, 0.21, 1.0)))
        )
        # Inner vertical side
        bmesh.ops.create_cube(
            bm, size=1.0,
            matrix=Matrix.Translation(Vector((sign * 0.105, -0.56, 1.86))) @ Matrix.Diagonal(Vector((0.035, 0.035, 0.21, 1.0)))
        )
        # Temple arm going back to ear
        bmesh.ops.create_cube(
            bm, size=1.0,
            matrix=Matrix.Translation(Vector((sign * 0.40, -0.28, 1.87))) @ Matrix.Diagonal(Vector((0.032, 0.54, 0.035, 1.0)))
        )

    # Nose Bridge
    bmesh.ops.create_cube(
        bm, size=1.0,
        matrix=Matrix.Translation(Vector((0.0, -0.555, 1.88))) @ Matrix.Diagonal(Vector((0.18, 0.035, 0.032, 1.0)))
    )

    bm.to_mesh(frame_mesh)
    bm.free()

    frame_obj.data.materials.append(mats['GlassesFrame'])
    bev = frame_obj.modifiers.new("Bevel", 'BEVEL')
    bev.width = 0.006
    bev.segments = 2
    bpy.context.view_layer.objects.active = frame_obj
    bpy.ops.object.shade_smooth()

    # Glass Lenses
    for side, sign in [("Left", -1), ("Right", 1)]:
        lens_mesh = bpy.data.meshes.new(f"GlassesLens_{side}")
        lens_obj = bpy.data.objects.new(f"Glasses_Lens_{side}", lens_mesh)
        bpy.context.collection.objects.link(lens_obj)
        lens_obj.parent = glasses_group

        bm = bmesh.new()
        bmesh.ops.create_cube(
            bm, size=1.0,
            matrix=Matrix.Translation(Vector((sign * 0.23, -0.558, 1.86))) @ Matrix.Diagonal(Vector((0.23, 0.008, 0.18, 1.0)))
        )
        bm.to_mesh(lens_mesh)
        bm.free()
        lens_obj.data.materials.append(mats['GlassesLens'])

    return glasses_group

def create_layered_anime_hair(mats, head_obj):
    """Construct the signature layered spiky anime hair matching the reference images."""
    hair_mesh = bpy.data.meshes.new("HairMesh")
    hair_obj = bpy.data.objects.new("Character_Hair", hair_mesh)
    bpy.context.collection.objects.link(hair_obj)
    hair_obj.parent = head_obj

    bm = bmesh.new()

    def add_hair_clump(start_pt, mid_pt, end_pt, base_radius=0.14, mid_radius=0.10, tip_radius=0.02, segments=6):
        steps = 5
        ring_verts = []
        for s in range(steps + 1):
            t = s / steps
            pt = (1 - t)**2 * start_pt + 2 * (1 - t) * t * mid_pt + t**2 * end_pt
            tangent = 2 * (1 - t) * (mid_pt - start_pt) + 2 * t * (end_pt - mid_pt)
            tangent.normalize()
            up = Vector((0, 0, 1))
            if abs(tangent.dot(up)) > 0.9:
                up = Vector((0, 1, 0))
            normal = tangent.cross(up).normalized()
            binormal = tangent.cross(normal).normalized()
            if t < 0.5:
                r = base_radius * (1 - t * 2) + mid_radius * (t * 2)
            else:
                r = mid_radius * (1 - (t - 0.5) * 2) + tip_radius * ((t - 0.5) * 2)

            ring = []
            for i in range(segments):
                angle = 2 * math.pi * i / segments
                offset = (normal * math.cos(angle) + binormal * math.sin(angle)) * r
                offset.y *= 0.75
                vert = bm.verts.new(pt + offset)
                ring.append(vert)
            ring_verts.append(ring)

        for s in range(steps):
            for i in range(segments):
                v1 = ring_verts[s][i]
                v2 = ring_verts[s][(i + 1) % segments]
                v3 = ring_verts[s + 1][(i + 1) % segments]
                v4 = ring_verts[s + 1][i]
                bm.faces.new([v1, v2, v3, v4])
        tip_vert = bm.verts.new(end_pt)
        for i in range(segments):
            bm.faces.new([ring_verts[-1][i], ring_verts[-1][(i + 1) % segments], tip_vert])

    # 1. Base Skull Cap / Hair Volume
    bmesh.ops.create_uvsphere(
        bm,
        u_segments=24,
        v_segments=18,
        radius=0.55,
        matrix=Matrix.Translation(Vector((0, 0.05, 1.94)))
    )

    # 2. Front Bangs
    bangs_specs = [
        (Vector((-0.05, -0.40, 2.22)), Vector((-0.18, -0.56, 2.10)), Vector((-0.14, -0.57, 1.96)), 0.16, 0.12, 0.02),
        (Vector((-0.22, -0.35, 2.20)), Vector((-0.38, -0.52, 2.06)), Vector((-0.32, -0.54, 1.92)), 0.14, 0.10, 0.02),
        (Vector((0.08, -0.42, 2.24)), Vector((0.16, -0.57, 2.12)), Vector((0.24, -0.56, 1.98)), 0.15, 0.11, 0.02),
        (Vector((-0.02, -0.44, 2.28)), Vector((0.02, -0.58, 2.18)), Vector((0.06, -0.58, 2.06)), 0.13, 0.09, 0.02),
        (Vector((0.26, -0.36, 2.20)), Vector((0.36, -0.50, 2.08)), Vector((0.40, -0.51, 1.94)), 0.14, 0.10, 0.02),
    ]
    for s, m, e, br, mr, tr in bangs_specs:
        add_hair_clump(s, m, e, br, mr, tr)

    # 3. Top Crown Spikes
    crown_specs = [
        (Vector((-0.12, -0.15, 2.35)), Vector((-0.18, -0.18, 2.56)), Vector((-0.24, -0.15, 2.62)), 0.18, 0.12, 0.03),
        (Vector((0.08, -0.12, 2.36)), Vector((0.14, -0.16, 2.58)), Vector((0.20, -0.14, 2.64)), 0.18, 0.12, 0.03),
        (Vector((-0.02, 0.02, 2.38)), Vector((0.0, 0.02, 2.62)), Vector((0.02, 0.05, 2.68)), 0.20, 0.14, 0.03),
        (Vector((0.22, 0.02, 2.34)), Vector((0.35, 0.05, 2.52)), Vector((0.42, 0.08, 2.56)), 0.16, 0.11, 0.03),
        (Vector((-0.24, 0.04, 2.34)), Vector((-0.36, 0.06, 2.52)), Vector((-0.44, 0.08, 2.55)), 0.16, 0.11, 0.03),
    ]
    for s, m, e, br, mr, tr in crown_specs:
        add_hair_clump(s, m, e, br, mr, tr)

    # 4. Sideburns
    side_specs = [
        (Vector((-0.42, -0.18, 2.15)), Vector((-0.52, -0.26, 1.98)), Vector((-0.48, -0.28, 1.76)), 0.14, 0.10, 0.02),
        (Vector((-0.44, -0.05, 2.10)), Vector((-0.56, -0.08, 1.94)), Vector((-0.52, -0.10, 1.74)), 0.13, 0.09, 0.02),
        (Vector((0.42, -0.18, 2.15)), Vector((0.52, -0.26, 1.98)), Vector((0.48, -0.28, 1.76)), 0.14, 0.10, 0.02),
        (Vector((0.44, -0.05, 2.10)), Vector((0.56, -0.08, 1.94)), Vector((0.52, -0.10, 1.74)), 0.13, 0.09, 0.02),
    ]
    for s, m, e, br, mr, tr in side_specs:
        add_hair_clump(s, m, e, br, mr, tr)

    # 5. Back of Head Tufts
    back_specs = [
        (Vector((-0.18, 0.40, 2.05)), Vector((-0.24, 0.54, 1.92)), Vector((-0.22, 0.56, 1.68)), 0.16, 0.11, 0.03),
        (Vector((0.18, 0.40, 2.05)), Vector((0.24, 0.54, 1.92)), Vector((0.22, 0.56, 1.68)), 0.16, 0.11, 0.03),
        (Vector((0.0, 0.42, 2.08)), Vector((0.0, 0.58, 1.90)), Vector((0.0, 0.58, 1.66)), 0.18, 0.12, 0.03),
    ]
    for s, m, e, br, mr, tr in back_specs:
        add_hair_clump(s, m, e, br, mr, tr)

    bm.to_mesh(hair_mesh)
    bm.free()

    hair_obj.data.materials.append(mats['Hair'])
    bpy.context.view_layer.objects.active = hair_obj
    bpy.ops.object.shade_smooth()

    sub = hair_obj.modifiers.new("Subsurf", 'SUBSURF')
    sub.levels = 1
    sub.render_levels = 2

    return hair_obj

def create_body_and_outfit(mats):
    """Create the torso with tailored dark navy suit jacket, lapels, collar, red tie, trousers, and shoes."""
    body_parts = {}

    # 1. Neck & Shirt Collar
    neck_mesh = bpy.data.meshes.new("NeckMesh")
    neck_obj = bpy.data.objects.new("Body_Neck", neck_mesh)
    bpy.context.collection.objects.link(neck_obj)
    bm = bmesh.new()
    create_cylinder_mesh(bm, radius=0.18, depth=0.28, segments=16,
                         matrix=Matrix.Translation(Vector((0, 0, 1.42))))
    bm.to_mesh(neck_mesh)
    bm.free()
    neck_obj.data.materials.append(mats['Skin'])
    body_parts['neck'] = neck_obj

    # Shirt Collar Wings (Light Blue)
    collar_mesh = bpy.data.meshes.new("CollarMesh")
    collar_obj = bpy.data.objects.new("Outfit_Collar", collar_mesh)
    bpy.context.collection.objects.link(collar_obj)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.16, radius2=0.08, depth=0.22,
                          matrix=Matrix.Translation(Vector((-0.10, -0.15, 1.34))) @ Matrix.Rotation(math.radians(35), 4, 'Y'))
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.16, radius2=0.08, depth=0.22,
                          matrix=Matrix.Translation(Vector((0.10, -0.15, 1.34))) @ Matrix.Rotation(math.radians(-35), 4, 'Y'))
    bm.to_mesh(collar_mesh)
    bm.free()
    collar_obj.data.materials.append(mats['Shirt'])
    body_parts['collar'] = collar_obj

    # 2. Crimson Red Necktie
    tie_mesh = bpy.data.meshes.new("TieMesh")
    tie_obj = bpy.data.objects.new("Outfit_Tie", tie_mesh)
    bpy.context.collection.objects.link(tie_obj)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.065,
                             matrix=Matrix.Translation(Vector((0, -0.18, 1.33))))
    bmesh.ops.create_cube(bm, size=1.0,
                          matrix=Matrix.Translation(Vector((0, -0.19, 1.12))) @ Matrix.Diagonal(Vector((0.09, 0.025, 0.38, 1.0))))
    bm.to_mesh(tie_mesh)
    bm.free()
    tie_obj.data.materials.append(mats['Tie'])
    body_parts['tie'] = tie_obj

    # 3. Suit Jacket Torso (Navy Blue)
    torso_mesh = bpy.data.meshes.new("SuitTorsoMesh")
    torso_obj = bpy.data.objects.new("Outfit_SuitTorso", torso_mesh)
    bpy.context.collection.objects.link(torso_obj)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0,
                          matrix=Matrix.Translation(Vector((0, 0, 1.18))) @ Matrix.Diagonal(Vector((0.68, 0.40, 0.48, 1.0))))
    bmesh.ops.create_cube(bm, size=1.0,
                          matrix=Matrix.Translation(Vector((0, 0, 0.88))) @ Matrix.Diagonal(Vector((0.64, 0.38, 0.28, 1.0))))
    bm.to_mesh(torso_mesh)
    bm.free()
    torso_obj.data.materials.append(mats['Suit'])
    sub = torso_obj.modifiers.new("Subsurf", 'SUBSURF')
    sub.levels = 1
    bpy.context.view_layer.objects.active = torso_obj
    bpy.ops.object.shade_smooth()
    body_parts['torso'] = torso_obj

    # Suit Lapels
    lapel_mesh = bpy.data.meshes.new("LapelMesh")
    lapel_obj = bpy.data.objects.new("Outfit_Lapels", lapel_mesh)
    bpy.context.collection.objects.link(lapel_obj)
    bm = bmesh.new()
    for sign in [-1, 1]:
        bmesh.ops.create_cube(bm, size=1.0,
                              matrix=Matrix.Translation(Vector((sign * 0.16, -0.22, 1.20))) @ Matrix.Rotation(math.radians(sign * 18), 4, 'Y') @ Matrix.Diagonal(Vector((0.14, 0.04, 0.35, 1.0))))
    bm.to_mesh(lapel_mesh)
    bm.free()
    lapel_obj.data.materials.append(mats['Suit'])
    lapel_obj.parent = torso_obj
    body_parts['lapels'] = lapel_obj

    # Pocket Square (Left chest pocket, folded crisp white handkerchief)
    ps_mesh = bpy.data.meshes.new("PocketSquareMesh")
    ps_obj = bpy.data.objects.new("Outfit_PocketSquare", ps_mesh)
    bpy.context.collection.objects.link(ps_obj)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, radius1=0.04, radius2=0.01, depth=0.06,
                          matrix=Matrix.Translation(Vector((0.21, -0.21, 1.25))) @ Matrix.Rotation(math.radians(-15), 4, 'Y'))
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
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.038,
                             matrix=Matrix.Translation(Vector((0.18, -0.23, 1.34))))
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
        create_cylinder_mesh(bm, radius=0.125, depth=0.52, segments=16,
                             matrix=Matrix.Translation(Vector((0, 0, -0.26))))
        bm.to_mesh(arm_mesh)
        bm.free()
        arm_obj.data.materials.append(mats['Suit'])
        
        arm_obj.location = (sign * 0.38, 0.0, 1.32)
        arm_obj.rotation_euler = (math.radians(8), math.radians(sign * -40), math.radians(sign * 5))
        bpy.context.view_layer.objects.active = arm_obj
        bpy.ops.object.shade_smooth()
        body_parts[f'arm_{side}'] = arm_obj

        # Shirt cuff
        cuff_mesh = bpy.data.meshes.new(f"Cuff_{side}")
        cuff_obj = bpy.data.objects.new(f"Outfit_Cuff_{side}", cuff_mesh)
        bpy.context.collection.objects.link(cuff_obj)
        bm = bmesh.new()
        create_cylinder_mesh(bm, radius=0.10, depth=0.06, segments=16)
        bm.to_mesh(cuff_mesh)
        bm.free()
        cuff_obj.data.materials.append(mats['Shirt'])
        cuff_obj.location = (sign * 0.72, -0.06, 0.92)
        cuff_obj.rotation_euler = arm_obj.rotation_euler
        body_parts[f'cuff_{side}'] = cuff_obj

        # Hand & Fingers
        hand_mesh = bpy.data.meshes.new(f"Hand_{side}")
        hand_obj = bpy.data.objects.new(f"Character_Hand_{side}", hand_mesh)
        bpy.context.collection.objects.link(hand_obj)
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0,
                              matrix=Matrix.Diagonal(Vector((0.14, 0.09, 0.15, 1.0))))
        bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=8, radius=0.045,
                                  matrix=Matrix.Translation(Vector((sign * -0.07, -0.04, -0.02))))
        create_cylinder_mesh(bm, radius=0.06, depth=0.12, segments=12,
                             matrix=Matrix.Translation(Vector((0, 0, -0.12))))
        bm.to_mesh(hand_mesh)
        bm.free()
        hand_obj.data.materials.append(mats['Skin'])
        hand_obj.location = (sign * 0.78, -0.07, 0.82)
        hand_obj.rotation_euler = (math.radians(10), math.radians(sign * -40), math.radians(sign * 15))
        bpy.context.view_layer.objects.active = hand_obj
        bpy.ops.object.shade_smooth()
        body_parts[f'hand_{side}'] = hand_obj

    # 5. Trousers (Pants Legs - Navy Blue)
    for side, sign in [("Left", -1), ("Right", 1)]:
        pants_mesh = bpy.data.meshes.new(f"PantsLeg_{side}")
        pants_obj = bpy.data.objects.new(f"Outfit_Pants_{side}", pants_mesh)
        bpy.context.collection.objects.link(pants_obj)
        bm = bmesh.new()
        create_cylinder_mesh(bm, radius=0.15, depth=0.55, segments=18,
                             matrix=Matrix.Translation(Vector((0, 0, -0.275))))
        bm.to_mesh(pants_mesh)
        bm.free()
        pants_obj.data.materials.append(mats['Suit'])
        pants_obj.location = (sign * 0.18, 0.0, 0.74)
        pants_obj.rotation_euler = (0, math.radians(sign * -3), 0)
        bpy.context.view_layer.objects.active = pants_obj
        bpy.ops.object.shade_smooth()
        body_parts[f'pants_{side}'] = pants_obj

        # 6. Dress Shoes (Oxford Brown Leather)
        shoe_mesh = bpy.data.meshes.new(f"Shoe_{side}")
        shoe_obj = bpy.data.objects.new(f"Outfit_Shoe_{side}", shoe_mesh)
        bpy.context.collection.objects.link(shoe_obj)
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0,
                              matrix=Matrix.Translation(Vector((0, -0.06, 0.08))) @ Matrix.Diagonal(Vector((0.17, 0.32, 0.12, 1.0))))
        bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.085,
                                  matrix=Matrix.Translation(Vector((0, -0.18, 0.07))))
        bm.to_mesh(shoe_mesh)
        bm.free()
        shoe_obj.data.materials.append(mats['Shoes'])
        shoe_obj.location = (sign * 0.18, 0.0, 0.18)
        bpy.context.view_layer.objects.active = shoe_obj
        bpy.ops.object.shade_smooth()
        bev = shoe_obj.modifiers.new("Bevel", 'BEVEL')
        bev.width = 0.015
        bev.segments = 2
        body_parts[f'shoe_{side}'] = shoe_obj

    return body_parts

def setup_humanoid_rigging():
    """Build standard Humanoid Armature for the character."""
    arm_data = bpy.data.armatures.new("ChibiArmature")
    arm_obj = bpy.data.objects.new("Armature_ChibiPet", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')

    edit_bones = arm_data.edit_bones

    root = edit_bones.new("Root")
    root.head = Vector((0, 0, 0.18))
    root.tail = Vector((0, 0, 0.35))

    hips = edit_bones.new("Hips")
    hips.head = Vector((0, 0, 0.74))
    hips.tail = Vector((0, 0, 0.95))
    hips.parent = root

    spine = edit_bones.new("Spine")
    spine.head = Vector((0, 0, 0.95))
    spine.tail = Vector((0, 0, 1.15))
    spine.parent = hips

    chest = edit_bones.new("Chest")
    chest.head = Vector((0, 0, 1.15))
    chest.tail = Vector((0, 0, 1.38))
    chest.parent = spine

    neck = edit_bones.new("Neck")
    neck.head = Vector((0, 0, 1.38))
    neck.tail = Vector((0, 0, 1.55))
    neck.parent = chest

    head = edit_bones.new("Head")
    head.head = Vector((0, 0, 1.55))
    head.tail = Vector((0, 0, 2.35))
    head.parent = neck

    for side, sign in [("L", 1), ("R", -1)]:
        shoulder = edit_bones.new(f"Shoulder_{side}")
        shoulder.head = Vector((sign * 0.08, 0, 1.34))
        shoulder.tail = Vector((sign * 0.38, 0, 1.32))
        shoulder.parent = chest

        upperarm = edit_bones.new(f"UpperArm_{side}")
        upperarm.head = Vector((sign * 0.38, 0, 1.32))
        upperarm.tail = Vector((sign * 0.58, -0.03, 1.08))
        upperarm.parent = shoulder

        forearm = edit_bones.new(f"Forearm_{side}")
        forearm.head = Vector((sign * 0.58, -0.03, 1.08))
        forearm.tail = Vector((sign * 0.76, -0.06, 0.88))
        forearm.parent = upperarm

        hand = edit_bones.new(f"Hand_{side}")
        hand.head = Vector((sign * 0.76, -0.06, 0.88))
        hand.tail = Vector((sign * 0.86, -0.08, 0.76))
        hand.parent = forearm

    for side, sign in [("L", 1), ("R", -1)]:
        thigh = edit_bones.new(f"Thigh_{side}")
        thigh.head = Vector((sign * 0.18, 0, 0.74))
        thigh.tail = Vector((sign * 0.18, 0, 0.44))
        thigh.parent = hips

        shin = edit_bones.new(f"Shin_{side}")
        shin.head = Vector((sign * 0.18, 0, 0.44))
        shin.tail = Vector((sign * 0.18, 0, 0.22))
        shin.parent = thigh

        foot = edit_bones.new(f"Foot_{side}")
        foot.head = Vector((sign * 0.18, 0, 0.22))
        foot.tail = Vector((sign * 0.18, -0.16, 0.18))
        foot.parent = shin

    bpy.ops.object.mode_set(mode='OBJECT')
    arm_obj.show_in_front = False
    return arm_obj

def add_facial_shape_keys(head_obj):
    """Add standard facial Blendshapes / Shape Keys to the head mesh."""
    bpy.context.view_layer.objects.active = head_obj
    basis = head_obj.shape_key_add(name="Basis", from_mix=False)
    
    sk_blink_l = head_obj.shape_key_add(name="EyeBlink_L", from_mix=False)
    for v in head_obj.data.vertices:
        if v.co.x > 0.12 and v.co.y < -0.32 and 1.85 < v.co.z < 2.02:
            sk_blink_l.data[v.index].co.z -= 0.065
            sk_blink_l.data[v.index].co.y += 0.015

    sk_blink_r = head_obj.shape_key_add(name="EyeBlink_R", from_mix=False)
    for v in head_obj.data.vertices:
        if v.co.x < -0.12 and v.co.y < -0.32 and 1.85 < v.co.z < 2.02:
            sk_blink_r.data[v.index].co.z -= 0.065
            sk_blink_r.data[v.index].co.y += 0.015

    sk_happy = head_obj.shape_key_add(name="Eye_Happy", from_mix=False)
    for v in head_obj.data.vertices:
        if abs(v.co.x) > 0.12 and v.co.y < -0.32:
            if 1.76 < v.co.z < 1.90:
                sk_happy.data[v.index].co.z += 0.045
            elif 1.90 < v.co.z < 2.04:
                sk_happy.data[v.index].co.z -= 0.045

    sk_mouth_open = head_obj.shape_key_add(name="Mouth_Open", from_mix=False)
    for v in head_obj.data.vertices:
        if abs(v.co.x) < 0.22 and v.co.y < -0.35 and 1.55 < v.co.z < 1.75:
            if v.co.z < 1.69:
                sk_mouth_open.data[v.index].co.z -= 0.07
                sk_mouth_open.data[v.index].co.y += 0.02
            else:
                sk_mouth_open.data[v.index].co.z += 0.03

    sk_smile = head_obj.shape_key_add(name="Mouth_Smile", from_mix=False)
    for v in head_obj.data.vertices:
        if abs(v.co.x) < 0.28 and v.co.y < -0.38 and 1.62 < v.co.z < 1.74:
            sk_smile.data[v.index].co.z += 0.035
            sk_smile.data[v.index].co.x *= 1.15

    sk_brow_up = head_obj.shape_key_add(name="Brow_Up", from_mix=False)
    for v in head_obj.data.vertices:
        if abs(v.co.x) > 0.10 and v.co.y < -0.38 and 1.98 < v.co.z < 2.12:
            sk_brow_up.data[v.index].co.z += 0.055

def main():
    print("=== Starting 3D Chibi Pet Figurine Generation ===")
    clean_scene()
    setup_studio_environment()
    mats = build_materials_library()
    
    pedestal = create_pedestal(mats)
    head = create_chibi_head(mats)
    create_ears(mats, head)
    create_eyes_and_brows(mats, head)
    create_mouth_and_nose(mats, head)
    glasses = create_glasses(mats, head)
    hair = create_layered_anime_hair(mats, head)
    body = create_body_and_outfit(mats)
    armature = setup_humanoid_rigging()
    add_facial_shape_keys(head)
    
    char_collection = bpy.data.collections.new("ChibiDesktopPet")
    bpy.context.scene.collection.children.link(char_collection)
    for obj in [head, glasses, hair, pedestal, armature] + list(body.values()):
        if obj.name in bpy.context.collection.objects:
            bpy.context.collection.objects.unlink(obj)
            char_collection.objects.link(obj)

    print("=== Successfully Built 3D Chibi Pet Character Model! ===")

if __name__ == "__main__":
    main()
