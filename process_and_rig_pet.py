"""
Process, Clean, Rig and Add Blendshapes to the High-Resolution Chibi Figurine Model
- Extracts and isolates the single front figurine from the 3-statue GLB
- Centers origin to (0, 0, 0) and aligns feet/pedestal to ground
- Builds full Humanoid Armature (Root, Hips, Spine, Chest, Neck, Head, Arms, Hands, Legs, Feet)
- Applies Armature Skinning with vertex weights
- Adds facial Blendshapes / Shape Keys (Basis, EyeBlink_L, EyeBlink_R, Eye_Happy, Mouth_Open, Mouth_Smile)
- Sets up an Idle Breath & Blink animation clip
- Saves project as 'xiaodao_desktop_pet_rigged.blend'
- Exports 'xiaodao_desktop_pet_rigged.glb' ready for desktop pet engines
"""

import bpy
import bmesh
import math
from mathutils import Vector, Matrix

def run_pipeline():
    print("=== Step 1: Loading raw GLB model ===")
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.meshes):
        bpy.data.meshes.remove(m, do_unlink=True)
    for a in list(bpy.data.armatures):
        bpy.data.armatures.remove(a, do_unlink=True)

    glb_path = r"C:\Users\曹晨松\Downloads\c37bf2403171129df9734c03b8171865.glb"
    bpy.ops.import_scene.gltf(filepath=glb_path)
    mesh_obj = bpy.data.objects.get("node_0")
    if not mesh_obj:
        raise RuntimeError("Failed to find imported mesh 'node_0'")
    mesh_obj.name = "Xiaodao_Chibi_Pet"

    print("=== Step 2: Isolating single Front Figurine ===")
    bpy.context.view_layer.objects.active = mesh_obj
    bm = bmesh.new()
    bm.from_mesh(mesh_obj.data)

    # Delete vertices with x > -0.17 to remove the middle and right duplicated figures
    verts_to_delete = [v for v in bm.verts if v.co.x > -0.17]
    bmesh.ops.delete(bm, geom=verts_to_delete, context='VERTS')
    bm.to_mesh(mesh_obj.data)
    bm.free()

    # Center origin to geometry bounds bottom
    bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
    
    # Calculate bottom offset so base rests at z = 0.0
    min_z = min((mesh_obj.matrix_world @ Vector(b))[2] for b in mesh_obj.bound_box)
    mesh_obj.location.x = 0.0
    mesh_obj.location.y = 0.0
    mesh_obj.location.z = -min_z
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)

    # Let's inspect final dimensions
    dim = mesh_obj.dimensions
    print(f"Isolated figurine dimensions: X={dim.x:.3f}, Y={dim.y:.3f}, Z={dim.z:.3f}, Verts={len(mesh_obj.data.vertices)}")

    print("=== Step 3: Adding Facial Blendshapes (Shape Keys) ===")
    # Add Basis
    basis = mesh_obj.shape_key_add(name="Basis", from_mix=False)

    # Find eye and mouth regions dynamically from bounding box
    max_z = max(v.co.z for v in mesh_obj.data.vertices)
    head_z_min = max_z * 0.55
    head_z_max = max_z * 0.98
    front_y_min = min(v.co.y for v in mesh_obj.data.vertices) # in this model, negative Y or positive Y depends on orientation
    
    # Find front-most Y
    y_values = [v.co.y for v in mesh_obj.data.vertices if v.co.z > head_z_min]
    front_y = min(y_values) # front face has lowest Y
    
    eye_z_center = max_z * 0.72
    mouth_z_center = max_z * 0.62

    # 1. EyeBlink_L (Character's left eye, positive X)
    sk_blink_l = mesh_obj.shape_key_add(name="EyeBlink_L", from_mix=False)
    for v in mesh_obj.data.vertices:
        if v.co.x > 0.02 and v.co.x < 0.12 and abs(v.co.z - eye_z_center) < 0.045 and v.co.y < front_y + 0.06:
            # Pull upper eyelid down
            dist = 1.0 - (abs(v.co.z - eye_z_center) / 0.045)
            sk_blink_l.data[v.index].co.z -= 0.025 * dist
            sk_blink_l.data[v.index].co.y += 0.005 * dist

    # 2. EyeBlink_R (Character's right eye, negative X)
    sk_blink_r = mesh_obj.shape_key_add(name="EyeBlink_R", from_mix=False)
    for v in mesh_obj.data.vertices:
        if v.co.x < -0.02 and v.co.x > -0.12 and abs(v.co.z - eye_z_center) < 0.045 and v.co.y < front_y + 0.06:
            dist = 1.0 - (abs(v.co.z - eye_z_center) / 0.045)
            sk_blink_r.data[v.index].co.z -= 0.025 * dist
            sk_blink_r.data[v.index].co.y += 0.005 * dist

    # 3. Eye_Happy (Crescent smile eyes)
    sk_happy = mesh_obj.shape_key_add(name="Eye_Happy", from_mix=False)
    for v in mesh_obj.data.vertices:
        if abs(v.co.x) > 0.02 and abs(v.co.x) < 0.12 and abs(v.co.z - eye_z_center) < 0.05 and v.co.y < front_y + 0.06:
            dist = 1.0 - (abs(v.co.z - eye_z_center) / 0.05)
            if v.co.z < eye_z_center:
                sk_happy.data[v.index].co.z += 0.018 * dist
            else:
                sk_happy.data[v.index].co.z -= 0.015 * dist

    # 4. Mouth_Open (Talking / Eating)
    sk_mouth_open = mesh_obj.shape_key_add(name="Mouth_Open", from_mix=False)
    for v in mesh_obj.data.vertices:
        if abs(v.co.x) < 0.055 and abs(v.co.z - mouth_z_center) < 0.035 and v.co.y < front_y + 0.05:
            dist = 1.0 - (abs(v.co.z - mouth_z_center) / 0.035)
            sk_mouth_open.data[v.index].co.z -= 0.022 * dist
            sk_mouth_open.data[v.index].co.y += 0.005 * dist

    # 5. Mouth_Smile (Happy wide smile)
    sk_mouth_smile = mesh_obj.shape_key_add(name="Mouth_Smile", from_mix=False)
    for v in mesh_obj.data.vertices:
        if abs(v.co.x) < 0.075 and abs(v.co.z - mouth_z_center) < 0.03 and v.co.y < front_y + 0.05:
            sk_mouth_smile.data[v.index].co.z += 0.010
            sk_mouth_smile.data[v.index].co.x *= 1.08

    print("=== Step 4: Building Humanoid Armature Rigging ===")
    arm_data = bpy.data.armatures.new("ChibiArmatureData")
    arm_obj = bpy.data.objects.new("Chibi_Armature", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')

    eb = arm_data.edit_bones

    # Proportional bone heights based on max_z
    root = eb.new("Root")
    root.head = Vector((0, 0, 0))
    root.tail = Vector((0, 0, max_z * 0.08))

    hips = eb.new("Hips")
    hips.head = Vector((0, 0, max_z * 0.28))
    hips.tail = Vector((0, 0, max_z * 0.38))
    hips.parent = root

    spine = eb.new("Spine")
    spine.head = Vector((0, 0, max_z * 0.38))
    spine.tail = Vector((0, 0, max_z * 0.48))
    spine.parent = hips

    chest = eb.new("Chest")
    chest.head = Vector((0, 0, max_z * 0.48))
    chest.tail = Vector((0, 0, max_z * 0.55))
    chest.parent = spine

    neck = eb.new("Neck")
    neck.head = Vector((0, 0, max_z * 0.55))
    neck.tail = Vector((0, 0, max_z * 0.60))
    neck.parent = chest

    head = eb.new("Head")
    head.head = Vector((0, 0, max_z * 0.60))
    head.tail = Vector((0, 0, max_z * 0.95))
    head.parent = neck

    # Left & Right Legs
    leg_x = dim.x * 0.16
    for side, sign in [("L", 1), ("R", -1)]:
        thigh = eb.new(f"Thigh_{side}")
        thigh.head = Vector((sign * leg_x, 0, max_z * 0.28))
        thigh.tail = Vector((sign * leg_x, 0, max_z * 0.15))
        thigh.parent = hips

        shin = eb.new(f"Shin_{side}")
        shin.head = Vector((sign * leg_x, 0, max_z * 0.15))
        shin.tail = Vector((sign * leg_x, 0, max_z * 0.05))
        shin.parent = thigh

        foot = eb.new(f"Foot_{side}")
        foot.head = Vector((sign * leg_x, 0, max_z * 0.05))
        foot.tail = Vector((sign * leg_x, -dim.y * 0.25, max_z * 0.04))
        foot.parent = shin

    # Left & Right Arms
    arm_x = dim.x * 0.32
    for side, sign in [("L", 1), ("R", -1)]:
        shoulder = eb.new(f"Shoulder_{side}")
        shoulder.head = Vector((sign * dim.x * 0.12, 0, max_z * 0.53))
        shoulder.tail = Vector((sign * arm_x, 0, max_z * 0.52))
        shoulder.parent = chest

        upperarm = eb.new(f"UpperArm_{side}")
        upperarm.head = Vector((sign * arm_x, 0, max_z * 0.52))
        upperarm.tail = Vector((sign * (arm_x + 0.02), 0, max_z * 0.40))
        upperarm.parent = shoulder

        forearm = eb.new(f"Forearm_{side}")
        forearm.head = Vector((sign * (arm_x + 0.02), 0, max_z * 0.40))
        forearm.tail = Vector((sign * arm_x, -0.02, max_z * 0.30))
        forearm.parent = upperarm

        hand = eb.new(f"Hand_{side}")
        hand.head = Vector((sign * arm_x, -0.02, max_z * 0.30))
        hand.tail = Vector((sign * (arm_x - 0.02), -0.04, max_z * 0.24))
        hand.parent = forearm

    bpy.ops.object.mode_set(mode='OBJECT')

    print("=== Step 5: Binding Armature to Mesh with Vertex Groups ===")
    mesh_obj.select_set(True)
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')

    print("=== Step 6: Creating Desktop Pet Idle Breath & Blink Animation ===")
    arm_obj.animation_data_create()
    action = bpy.data.actions.new("DesktopPet_Idle")
    arm_obj.animation_data.action = action

    # Animate breathing on Chest bone: subtle Z scale / rotation
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='POSE')
    
    chest_pbone = arm_obj.pose.bones.get("Chest")
    head_pbone = arm_obj.pose.bones.get("Head")

    if chest_pbone:
        chest_pbone.rotation_mode = 'XYZ'
        chest_pbone.rotation_euler = (0, 0, 0)
        chest_pbone.keyframe_insert(data_path="rotation_euler", frame=1)
        chest_pbone.rotation_euler = (math.radians(2.5), 0, 0)
        chest_pbone.keyframe_insert(data_path="rotation_euler", frame=30)
        chest_pbone.rotation_euler = (0, 0, 0)
        chest_pbone.keyframe_insert(data_path="rotation_euler", frame=60)

    if head_pbone:
        head_pbone.rotation_mode = 'XYZ'
        head_pbone.rotation_euler = (0, 0, 0)
        head_pbone.keyframe_insert(data_path="rotation_euler", frame=1)
        head_pbone.rotation_euler = (math.radians(-1.5), 0, math.radians(2.0))
        head_pbone.keyframe_insert(data_path="rotation_euler", frame=30)
        head_pbone.rotation_euler = (0, 0, 0)
        head_pbone.keyframe_insert(data_path="rotation_euler", frame=60)

    bpy.ops.object.mode_set(mode='OBJECT')

    # Animate EyeBlink shape key in timeline
    if mesh_obj.data.shape_keys:
        kb_l = mesh_obj.data.shape_keys.key_blocks.get("EyeBlink_L")
        kb_r = mesh_obj.data.shape_keys.key_blocks.get("EyeBlink_R")
        if kb_l and kb_r:
            for kb in [kb_l, kb_r]:
                kb.value = 0.0
                kb.keyframe_insert(data_path="value", frame=1)
                kb.value = 0.0
                kb.keyframe_insert(data_path="value", frame=20)
                kb.value = 1.0
                kb.keyframe_insert(data_path="value", frame=23)
                kb.value = 0.0
                kb.keyframe_insert(data_path="value", frame=26)
                kb.value = 0.0
                kb.keyframe_insert(data_path="value", frame=60)

    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = 60

    print("=== Step 7: Saving .blend file ===")
    blend_path = r"D:\IdeaProjects\ccs\xiaodaopet\xiaodao_desktop_pet_rigged.blend"
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"Saved project: {blend_path}")

    print("=== Step 8: Exporting .glb file ===")
    glb_export_path = r"D:\IdeaProjects\ccs\xiaodaopet\xiaodao_desktop_pet_rigged.glb"
    bpy.ops.export_scene.gltf(
        filepath=glb_export_path,
        export_format='GLB',
        use_selection=False,
        export_animations=True,
        export_morph=True, # Exports Shape Keys / Blendshapes!
        export_skins=True, # Exports Armature Skinning!
        export_materials='EXPORT'
    )
    print(f"Exported rigged GLB: {glb_export_path}")

    # Studio Lighting & Camera for Beauty Render
    cam_data = bpy.data.cameras.new('BeautyCam')
    cam = bpy.data.objects.new('BeautyCam', cam_data)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    cam.location = (0.5, -1.0, max_z * 0.6)
    cam.rotation_euler = (math.radians(82), 0, math.radians(26))

    key_data = bpy.data.lights.new('KeyLight', 'AREA')
    key_data.energy = 60
    key_data.size = 1.2
    key_light = bpy.data.objects.new('KeyLight', key_data)
    bpy.context.collection.objects.link(key_light)
    key_light.location = (0.6, -1.0, max_z * 0.9)

    fill_data = bpy.data.lights.new('FillLight', 'AREA')
    fill_data.energy = 25
    fill_data.size = 1.8
    fill_light = bpy.data.objects.new('FillLight', fill_data)
    bpy.context.collection.objects.link(fill_light)
    fill_light.location = (-0.8, -0.8, max_z * 0.5)

    bpy.context.scene.render.image_settings.file_format = 'PNG'
    bpy.context.scene.render.filepath = r"D:\IdeaProjects\ccs\xiaodaopet\xiaodao_rigged_beauty_render.png"
    bpy.ops.render.render(write_still=True)
    print("Rendered beauty render: xiaodao_rigged_beauty_render.png")
    print("=== Pipeline Completed Successfully! ===")

if __name__ == "__main__":
    run_pipeline()
