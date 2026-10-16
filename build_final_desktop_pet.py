"""
Production-Ready 3D Chibi Desktop Pet Character Asset Pipeline
- Isolates front figurine from high-poly textured GLB
- Replaces broken/cut raw pedestal with pristine beveled white circular base
- Scales and standardizes dimensions (Height = 1.6m standard humanoid scale)
- Constructs complete Humanoid Armature (Root, Hips, Spine, Chest, Neck, Head, Limbs)
- Assigns smooth vertex groups for clean bone deformation
- Adds 5 facial Blendshapes / Shape Keys (Blink_L, Blink_R, Happy, Mouth_Open, Smile)
- Binds with Armature modifier and builds 60-frame looping idle animation
- Exports production GLB ('xiaodao_pet_animated.glb') and Blender project ('xiaodao_pet_animated.blend')
- Renders beauty presentation render ('xiaodao_pet_presentation.png')
"""

import bpy
import bmesh
import math
from mathutils import Vector, Matrix

def build_final_pet():
    print("=== Step 1: Resetting Scene ===")
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.meshes):
        bpy.data.meshes.remove(m, do_unlink=True)
    for a in list(bpy.data.armatures):
        bpy.data.armatures.remove(a, do_unlink=True)

    print("=== Step 2: Importing and Isolating High-Res Mesh ===")
    glb_path = r"C:\Users\曹晨松\Downloads\c37bf2403171129df9734c03b8171865.glb"
    bpy.ops.import_scene.gltf(filepath=glb_path)
    char_obj = bpy.data.objects.get("node_0")
    if not char_obj:
        raise RuntimeError("Could not find imported node_0")
    char_obj.name = "Xiaodao_Pet_Mesh"

    bm = bmesh.new()
    bm.from_mesh(char_obj.data)

    # 1. Delete middle and right duplicate figures (x > -0.17)
    del_verts = [v for v in bm.verts if v.co.x > -0.17]
    bmesh.ops.delete(bm, geom=del_verts, context='VERTS')
    bm.to_mesh(char_obj.data)
    bm.free()

    bpy.context.view_layer.objects.active = char_obj
    bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')

    # 2. Delete cut raw pedestal at bottom (z < -0.133)
    bm = bmesh.new()
    bm.from_mesh(char_obj.data)
    pedestal_verts = [v for v in bm.verts if v.co.z < -0.132]
    bmesh.ops.delete(bm, geom=pedestal_verts, context='VERTS')
    bm.to_mesh(char_obj.data)
    bm.free()

    bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')

    # 3. Scale up to standard humanoid height (1.6 meters)
    current_height = char_obj.dimensions.z
    scale_factor = 1.55 / current_height
    char_obj.scale = (scale_factor, scale_factor, scale_factor)
    bpy.ops.object.transform_apply(scale=True)

    # Move so lowest point of shoes rests at Z = 0.08 (on top of pedestal)
    min_z = min((char_obj.matrix_world @ Vector(b))[2] for b in char_obj.bound_box)
    char_obj.location = Vector((0.0, 0.0, 0.08 - min_z))
    bpy.ops.object.transform_apply(location=True)

    dim = char_obj.dimensions
    max_z = max(v.co.z for v in char_obj.data.vertices)
    print(f"Figurine normalized: Width={dim.x:.2f}m, Depth={dim.y:.2f}m, Height={dim.z:.2f}m, Top_Z={max_z:.2f}m")

    print("=== Step 3: Creating Clean Beveled Pedestal Base ===")
    ped_mesh = bpy.data.meshes.new("PedestalMesh")
    ped_obj = bpy.data.objects.new("Pedestal", ped_mesh)
    bpy.context.collection.objects.link(ped_obj)

    bm_ped = bmesh.new()
    bmesh.ops.create_cone(
        bm_ped,
        cap_ends=True,
        cap_tris=False,
        segments=48,
        radius1=0.48,
        radius2=0.48,
        depth=0.08,
        matrix=Matrix.Translation(Vector((0, 0, 0.04)))
    )
    bm_ped.to_mesh(ped_mesh)
    bm_ped.free()

    bev = ped_obj.modifiers.new("Bevel", 'BEVEL')
    bev.width = 0.012
    bev.segments = 3
    bpy.context.view_layer.objects.active = ped_obj
    bpy.ops.object.shade_smooth()

    # Pedestal Material
    ped_mat = bpy.data.materials.new(name="M_PedestalClean")
    ped_mat.use_nodes = True
    bsdf = next(n for n in ped_mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = (0.95, 0.95, 0.96, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.35
    ped_obj.data.materials.append(ped_mat)

    print("=== Step 4: Adding Facial Shape Keys (Blendshapes) ===")
    basis = char_obj.shape_key_add(name="Basis", from_mix=False)

    # Calculate face reference zones
    head_z_start = max_z * 0.52
    face_verts = [v for v in char_obj.data.vertices if v.co.z > head_z_start]
    front_y = min(v.co.y for v in face_verts) # front of face has lowest Y
    eye_z = max_z * 0.725
    mouth_z = max_z * 0.625

    # 1. EyeBlink_L (Character Left / Viewer Right, X > 0)
    sk_blink_l = char_obj.shape_key_add(name="EyeBlink_L", from_mix=False)
    for v in char_obj.data.vertices:
        if 0.05 < v.co.x < 0.40 and abs(v.co.z - eye_z) < 0.18 and v.co.y < front_y + 0.22:
            dist = 1.0 - (abs(v.co.z - eye_z) / 0.18)
            sk_blink_l.data[v.index].co.z -= 0.085 * dist
            sk_blink_l.data[v.index].co.y += 0.018 * dist

    # 2. EyeBlink_R (Character Right / Viewer Left, X < 0)
    sk_blink_r = char_obj.shape_key_add(name="EyeBlink_R", from_mix=False)
    for v in char_obj.data.vertices:
        if -0.40 < v.co.x < -0.05 and abs(v.co.z - eye_z) < 0.18 and v.co.y < front_y + 0.22:
            dist = 1.0 - (abs(v.co.z - eye_z) / 0.18)
            sk_blink_r.data[v.index].co.z -= 0.085 * dist
            sk_blink_r.data[v.index].co.y += 0.018 * dist

    # 3. Eye_Happy (Crescent Smiling Eyes)
    sk_happy = char_obj.shape_key_add(name="Eye_Happy", from_mix=False)
    for v in char_obj.data.vertices:
        if 0.05 < abs(v.co.x) < 0.40 and abs(v.co.z - eye_z) < 0.20 and v.co.y < front_y + 0.22:
            dist = 1.0 - (abs(v.co.z - eye_z) / 0.20)
            if v.co.z < eye_z:
                sk_happy.data[v.index].co.z += 0.065 * dist
            else:
                sk_happy.data[v.index].co.z -= 0.055 * dist

    # 4. Mouth_Open (Speaking / Surprised)
    sk_mouth_open = char_obj.shape_key_add(name="Mouth_Open", from_mix=False)
    for v in char_obj.data.vertices:
        if abs(v.co.x) < 0.20 and abs(v.co.z - mouth_z) < 0.14 and v.co.y < front_y + 0.18:
            dist = 1.0 - (abs(v.co.z - mouth_z) / 0.14)
            sk_mouth_open.data[v.index].co.z -= 0.075 * dist
            sk_mouth_open.data[v.index].co.y += 0.015 * dist

    # 5. Mouth_Smile (Happy Wide Smile)
    sk_smile = char_obj.shape_key_add(name="Mouth_Smile", from_mix=False)
    for v in char_obj.data.vertices:
        if abs(v.co.x) < 0.24 and abs(v.co.z - mouth_z) < 0.12 and v.co.y < front_y + 0.18:
            sk_smile.data[v.index].co.z += 0.035
            sk_smile.data[v.index].co.x *= 1.10

    print("=== Step 5: Building Humanoid Armature Rigging ===")
    arm_data = bpy.data.armatures.new("ChibiArmatureData")
    arm_obj = bpy.data.objects.new("Armature_ChibiPet", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')

    eb = arm_data.edit_bones

    root = eb.new("Root")
    root.head = Vector((0, 0, 0))
    root.tail = Vector((0, 0, 0.15))

    hips = eb.new("Hips")
    hips.head = Vector((0, 0, 0.45))
    hips.tail = Vector((0, 0, 0.62))
    hips.parent = root

    spine = eb.new("Spine")
    spine.head = Vector((0, 0, 0.62))
    spine.tail = Vector((0, 0, 0.78))
    spine.parent = hips

    chest = eb.new("Chest")
    chest.head = Vector((0, 0, 0.78))
    chest.tail = Vector((0, 0, 0.90))
    chest.parent = spine

    neck = eb.new("Neck")
    neck.head = Vector((0, 0, 0.90))
    neck.tail = Vector((0, 0, 0.98))
    neck.parent = chest

    head = eb.new("Head")
    head.head = Vector((0, 0, 0.98))
    head.tail = Vector((0, 0, max_z))
    head.parent = neck

    # Limbs
    leg_x = 0.15
    for side, sign in [("L", 1), ("R", -1)]:
        thigh = eb.new(f"Thigh_{side}")
        thigh.head = Vector((sign * leg_x, 0, 0.45))
        thigh.tail = Vector((sign * leg_x, 0, 0.25))
        thigh.parent = hips

        shin = eb.new(f"Shin_{side}")
        shin.head = Vector((sign * leg_x, 0, 0.25))
        shin.tail = Vector((sign * leg_x, 0, 0.12))
        shin.parent = thigh

        foot = eb.new(f"Foot_{side}")
        foot.head = Vector((sign * leg_x, 0, 0.12))
        foot.tail = Vector((sign * leg_x, -0.15, 0.08))
        foot.parent = shin

    arm_x = 0.28
    for side, sign in [("L", 1), ("R", -1)]:
        shoulder = eb.new(f"Shoulder_{side}")
        shoulder.head = Vector((sign * 0.10, 0, 0.88))
        shoulder.tail = Vector((sign * arm_x, 0, 0.86))
        shoulder.parent = chest

        upperarm = eb.new(f"UpperArm_{side}")
        upperarm.head = Vector((sign * arm_x, 0, 0.86))
        upperarm.tail = Vector((sign * (arm_x + 0.05), 0, 0.65))
        upperarm.parent = shoulder

        forearm = eb.new(f"Forearm_{side}")
        forearm.head = Vector((sign * (arm_x + 0.05), 0, 0.65))
        forearm.tail = Vector((sign * (arm_x + 0.02), -0.04, 0.48))
        forearm.parent = upperarm

        hand = eb.new(f"Hand_{side}")
        hand.head = Vector((sign * (arm_x + 0.02), -0.04, 0.48))
        hand.tail = Vector((sign * arm_x, -0.06, 0.38))
        hand.parent = forearm

    bpy.ops.object.mode_set(mode='OBJECT')

    print("=== Step 6: Assigning Vertex Weights to Mesh ===")
    # Create Vertex Groups corresponding to each bone
    bone_names = [
        "Root", "Hips", "Spine", "Chest", "Neck", "Head",
        "Shoulder_L", "UpperArm_L", "Forearm_L", "Hand_L",
        "Shoulder_R", "UpperArm_R", "Forearm_R", "Hand_R",
        "Thigh_L", "Shin_L", "Foot_L",
        "Thigh_R", "Shin_R", "Foot_R"
    ]
    for bname in bone_names:
        if bname not in char_obj.vertex_groups:
            char_obj.vertex_groups.new(name=bname)

    vg = char_obj.vertex_groups

    # Assign weights with smooth blending
    for v in char_obj.data.vertices:
        x, y, z = v.co.x, v.co.y, v.co.z
        
        # 1. Head (z >= 0.96)
        if z >= 0.96:
            vg["Head"].add([v.index], 1.0, 'REPLACE')
        elif 0.88 <= z < 0.96:
            # Neck blend
            t = (z - 0.88) / 0.08
            vg["Head"].add([v.index], t, 'REPLACE')
            vg["Neck"].add([v.index], 1.0 - t, 'REPLACE')
        elif 0.76 <= z < 0.88:
            # Chest area
            if abs(x) > 0.22:
                # Shoulders / Arms
                side = "L" if x > 0 else "R"
                vg[f"Shoulder_{side}"].add([v.index], 0.85, 'REPLACE')
                vg["Chest"].add([v.index], 0.15, 'REPLACE')
            else:
                vg["Chest"].add([v.index], 0.90, 'REPLACE')
                vg["Neck"].add([v.index], 0.10, 'REPLACE')
        elif 0.60 <= z < 0.76:
            # Spine & Arms
            if abs(x) > 0.24:
                side = "L" if x > 0 else "R"
                vg[f"UpperArm_{side}"].add([v.index], 0.90, 'REPLACE')
            else:
                vg["Spine"].add([v.index], 1.0, 'REPLACE')
        elif 0.44 <= z < 0.60:
            # Hips & Forearms
            if abs(x) > 0.24:
                side = "L" if x > 0 else "R"
                vg[f"Forearm_{side}"].add([v.index], 0.85, 'REPLACE')
                vg[f"Hand_{side}"].add([v.index], 0.15, 'REPLACE')
            else:
                vg["Hips"].add([v.index], 1.0, 'REPLACE')
        elif 0.24 <= z < 0.44:
            # Thighs & Hands (pocket area)
            if abs(x) > 0.24:
                side = "L" if x > 0 else "R"
                vg[f"Hand_{side}"].add([v.index], 0.90, 'REPLACE')
            else:
                side = "L" if x > 0 else "R"
                vg[f"Thigh_{side}"].add([v.index], 1.0, 'REPLACE')
        elif 0.11 <= z < 0.24:
            # Shin / Lower legs
            side = "L" if x > 0 else "R"
            vg[f"Shin_{side}"].add([v.index], 1.0, 'REPLACE')
        else:
            # Feet (z < 0.11)
            side = "L" if x > 0 else "R"
            vg[f"Foot_{side}"].add([v.index], 1.0, 'REPLACE')

    # Add Armature Modifier
    arm_mod = char_obj.modifiers.new("ArmatureSkinning", 'ARMATURE')
    arm_mod.object = arm_obj
    char_obj.parent = arm_obj

    print("=== Step 7: Creating Looping Idle Motion Animation ===")
    arm_obj.animation_data_create()
    action = bpy.data.actions.new("Pet_Idle_Loop")
    arm_obj.animation_data.action = action

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='POSE')

    chest_pb = arm_obj.pose.bones.get("Chest")
    head_pb = arm_obj.pose.bones.get("Head")

    if chest_pb:
        chest_pb.rotation_mode = 'XYZ'
        chest_pb.rotation_euler = (0, 0, 0)
        chest_pb.keyframe_insert(data_path="rotation_euler", frame=1)
        chest_pb.rotation_euler = (math.radians(2.2), 0, 0)
        chest_pb.keyframe_insert(data_path="rotation_euler", frame=30)
        chest_pb.rotation_euler = (0, 0, 0)
        chest_pb.keyframe_insert(data_path="rotation_euler", frame=60)

    if head_pb:
        head_pb.rotation_mode = 'XYZ'
        head_pb.rotation_euler = (0, 0, 0)
        head_pb.keyframe_insert(data_path="rotation_euler", frame=1)
        head_pb.rotation_euler = (math.radians(-1.8), 0, math.radians(2.5))
        head_pb.keyframe_insert(data_path="rotation_euler", frame=28)
        head_pb.rotation_euler = (math.radians(1.2), 0, math.radians(-1.8))
        head_pb.keyframe_insert(data_path="rotation_euler", frame=48)
        head_pb.rotation_euler = (0, 0, 0)
        head_pb.keyframe_insert(data_path="rotation_euler", frame=60)

    bpy.ops.object.mode_set(mode='OBJECT')

    # Animate Blinking on shape keys
    if char_obj.data.shape_keys:
        kb_l = char_obj.data.shape_keys.key_blocks.get("EyeBlink_L")
        kb_r = char_obj.data.shape_keys.key_blocks.get("EyeBlink_R")
        for kb in [kb_l, kb_r]:
            if kb:
                kb.value = 0.0
                kb.keyframe_insert(data_path="value", frame=1)
                kb.value = 0.0
                kb.keyframe_insert(data_path="value", frame=22)
                kb.value = 1.0
                kb.keyframe_insert(data_path="value", frame=25)
                kb.value = 0.0
                kb.keyframe_insert(data_path="value", frame=28)
                kb.value = 0.0
                kb.keyframe_insert(data_path="value", frame=60)

    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = 60

    print("=== Step 8: Saving Projects & Exporting ===")
    blend_path = r"D:\IdeaProjects\ccs\xiaodaopet\xiaodao_pet_animated.blend"
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"Saved: {blend_path}")

    glb_export_path = r"D:\IdeaProjects\ccs\xiaodaopet\xiaodao_pet_animated.glb"
    bpy.ops.export_scene.gltf(
        filepath=glb_export_path,
        export_format='GLB',
        use_selection=False,
        export_animations=True,
        export_morph=True,
        export_skins=True,
        export_materials='EXPORT'
    )
    print(f"Exported: {glb_export_path}")

    # Studio Lighting & Camera
    cam_data = bpy.data.cameras.new('PresCam')
    cam = bpy.data.objects.new('PresCam', cam_data)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    cam.location = (0.75, -2.4, 0.95)
    cam.rotation_euler = (math.radians(82), 0, math.radians(20))
    cam.data.lens = 65

    key_data = bpy.data.lights.new('KeyLight', 'AREA')
    key_data.energy = 160
    key_data.size = 2.0
    key_data.color = (1.0, 0.97, 0.95)
    key_light = bpy.data.objects.new('KeyLight', key_data)
    bpy.context.collection.objects.link(key_light)
    key_light.location = (1.4, -2.2, 1.8)

    fill_data = bpy.data.lights.new('FillLight', 'AREA')
    fill_data.energy = 80
    fill_data.size = 2.5
    fill_data.color = (0.93, 0.96, 1.0)
    fill_light = bpy.data.objects.new('FillLight', fill_data)
    bpy.context.collection.objects.link(fill_light)
    fill_light.location = (-1.8, -1.8, 1.2)

    rim_data = bpy.data.lights.new('RimLight', 'SPOT')
    rim_data.energy = 220
    rim_data.spot_size = math.radians(65)
    rim_light = bpy.data.objects.new('RimLight', rim_data)
    bpy.context.collection.objects.link(rim_light)
    rim_light.location = (-0.8, 2.2, 2.2)
    rim_light.rotation_euler = (math.radians(-135), math.radians(15), math.radians(-165))

    bpy.context.scene.render.image_settings.file_format = 'PNG'
    bpy.context.scene.render.filepath = r"D:\IdeaProjects\ccs\xiaodaopet\xiaodao_pet_presentation.png"
    bpy.ops.render.render(write_still=True)
    print("Rendered: xiaodao_pet_presentation.png")
    print("=== Pipeline Complete! ===")

if __name__ == "__main__":
    build_final_pet()
