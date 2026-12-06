# SPDX-License-Identifier: GPL-3.0-or-later
"""Original Merlin Scout avatar for Blender 4.3.2; no external assets.

blender -b --threads 4 --python build_avatar.py
All outputs stay beside this source by default. Rigid authored animation is not
a physics solver, autonomous agent, emotional state, or character likeness.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
import time

import bpy
from mathutils import Matrix, Vector

START = time.perf_counter()
HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--output", type=Path, default=HERE)
parser.add_argument("--no-render", action="store_true")
args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
OUT = args.output.resolve()
OUT.mkdir(parents=True, exist_ok=True)
cfg = json.loads((HERE / "avatar_recipe.json").read_text())
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
for collection in list(bpy.data.collections):
    bpy.data.collections.remove(collection)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 1.0
scene.render.engine = cfg["render"]["engine"]
scene.cycles.device = cfg["render"]["device"]
scene.cycles.samples = cfg["render"]["samples"]
scene.cycles.use_denoising = cfg["render"]["denoising"]
scene.cycles.seed = 104729
scene.render.threads_mode = "FIXED"
scene.render.threads = cfg["render"]["threads"]
scene.render.resolution_x = cfg["render"]["width"]
scene.render.resolution_y = cfg["render"]["height"]
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.fps = cfg["animation"]["fps"]
scene.frame_start = 0
scene.frame_end = cfg["animation"]["wave_frames"]
scene.view_settings.view_transform = "AgX"
avatar = bpy.data.collections.new("MerlinAvatar_Export")
studio = bpy.data.collections.new("PreviewStudio_NotExported")
scene.collection.children.link(avatar)
scene.collection.children.link(studio)


def material(name, color, metallic=0, roughness=.4, emission=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metallic
    p.inputs["Roughness"].default_value = roughness
    p.inputs["Emission Color"].default_value = (*color, 1)
    p.inputs["Emission Strength"].default_value = emission
    m.diffuse_color = (*color, 1)
    return m


mat = {
    "body": material("Merlin Sage Ceramic", (.10,.34,.27), .28, .32),
    "hood": material("Merlin Deep Teal Metal", (.035,.19,.15), .60, .34),
    "dark": material("Merlin Graphite Joints", (.025,.045,.043), .55, .32),
    "bronze": material("Merlin Brushed Bronze", (.45,.23,.075), .78, .30),
    "visor": material("Merlin Visor Glasslike Surface", (.008,.028,.032), .30, .18),
    "mint": material("Merlin Mint Indicators", (.18,.95,.61), .08, .25, 2.4),
    "sole": material("Merlin Boot Soles", (.025,.043,.038), .10, .70),
    "stage": material("Studio Sage Graphite", (.055,.075,.070), .05, .80),
}


def collect(obj, collection=avatar):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    collection.objects.link(obj)
    return obj


def parent_keep_world(obj, parent):
    if parent is not None:
        bpy.context.view_layer.update()
        world = obj.matrix_world.copy()
        obj.parent = parent
        obj.matrix_parent_inverse = Matrix.Identity(4)
        obj.matrix_world = world
    return obj


def joint(name, location, parent=None):
    obj = bpy.data.objects.new(name, None)
    avatar.objects.link(obj)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = .055
    obj.location = location
    return parent_keep_world(obj, parent)


def finish(obj, name, material_, parent, collection=avatar, smooth=False):
    obj.name = name
    collect(obj, collection)
    obj.data.materials.append(material_)
    if smooth:
        for face in obj.data.polygons:
            face.use_smooth = True
    return parent_keep_world(obj, parent)


def box(name, center, size, material_, parent, bevel=.015, collection=avatar):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    obj = bpy.context.object
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        modifier = obj.modifiers.new("Rounded manufactured edges", "BEVEL")
        modifier.width = bevel
        modifier.segments = 3
        bpy.ops.object.modifier_apply(modifier=modifier.name)
        modifier = obj.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
        bpy.ops.object.modifier_apply(modifier=modifier.name)
    return finish(obj, name, material_, parent, collection)


def ellipsoid(name, center, scale, material_, parent, segments=20, rings=10):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=1, location=center)
    obj = bpy.context.object
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(obj, name, material_, parent, smooth=True)


def cylinder(name, p0, p1, radius, material_, parent, vertices=20, collection=avatar):
    vector = Vector(p1)-Vector(p0)
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=vector.length,
        location=(Vector(p0)+Vector(p1))*.5)
    obj = bpy.context.object
    obj.rotation_euler = vector.to_track_quat("Z", "Y").to_euler()
    return finish(obj, name, material_, parent, collection)


def torus(name, center, major, minor, material_, parent, rotation=(0,0,0), scale=(1,1,1)):
    bpy.ops.mesh.primitive_torus_add(major_segments=32, minor_segments=6,
        major_radius=major, minor_radius=minor, location=center, rotation=rotation)
    obj = bpy.context.object
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(obj, name, material_, parent, smooth=True)


def mesh(name, vertices, faces, material_, parent, smooth=False):
    data = bpy.data.meshes.new(name + "Mesh")
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    avatar.objects.link(obj)
    obj.data.materials.append(material_)
    if smooth:
        for face in data.polygons:
            face.use_smooth = True
    return parent_keep_world(obj, parent)


root = joint("MerlinAvatar", (0,0,0))
root["identity"] = cfg["identity"]
root["front_blender"] = "-Y"
root["front_gltf"] = "+Z"
root["rig_type"] = "Parented rigid pieces; no skinning"
root["evidence_scope"] = cfg["scope"]
pivots = {"Pelvis": joint("Pelvis", (0,0,.60), root)}
pivots["Torso"] = joint("Torso", (0,0,.83), pivots["Pelvis"])
pivots["Head"] = joint("Head", (0,0,1.10), pivots["Torso"])
for side, sign in (("L",-1),("R",1)):
    pivots["UpperArm_"+side] = joint("UpperArm_"+side, (sign*.30,0,1.015), pivots["Torso"])
    pivots["LowerArm_"+side] = joint("LowerArm_"+side, (sign*.30,0,.795), pivots["UpperArm_"+side])
    pivots["Hand_"+side] = joint("Hand_"+side, (sign*.30,0,.615), pivots["LowerArm_"+side])
    pivots["Thigh_"+side] = joint("Thigh_"+side, (sign*.12,0,.60), pivots["Pelvis"])
    pivots["Shin_"+side] = joint("Shin_"+side, (sign*.12,0,.37), pivots["Thigh_"+side])
    pivots["Foot_"+side] = joint("Foot_"+side, (sign*.12,0,.15), pivots["Shin_"+side])

# Compact manufactured body, with a rigid mantle rather than simulated cloth.
box("Torso_CeramicShell", (0,0,.865), (.445,.29,.385), mat["body"], pivots["Torso"], .058)
box("Torso_FrontPlate", (0,-.158,.87), (.305,.042,.235), mat["hood"], pivots["Torso"], .027)
box("Pelvis_Armor", (0,0,.60), (.32,.24,.145), mat["dark"], pivots["Pelvis"], .035)
torus("Belt_Bronze", (0,0,.683), .21, .018, mat["bronze"], pivots["Torso"], scale=(1,.69,1))
box("Belt_CenterClasp", (0,-.165,.683), (.105,.04,.065), mat["bronze"], pivots["Torso"], .012)
cylinder("Neck_Coupling", (0,0,1.045), (0,0,1.14), .095, mat["bronze"], pivots["Torso"], 24)
bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=.315, radius2=.15, depth=.115, location=(0,0,1.026))
finish(bpy.context.object, "Shoulder_Mantle", mat["hood"], pivots["Torso"])
torus("Mantle_BronzeEdge", (0,0,.9685), .31, .012, mat["bronze"], pivots["Torso"])
mesh("Rigid_BackMantle", [(-.20,.12,1.00),(.20,.12,1.00),(.17,.245,.64),(-.17,.245,.64),
    (-.20,.16,1.00),(.20,.16,1.00),(.17,.275,.64),(-.17,.275,.64)],
    [(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)], mat["hood"], pivots["Torso"])
torus("Core_BronzeSocket", (0,-.198,.885), .069, .013, mat["bronze"], pivots["Torso"], (math.pi/2,0,0))
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=.052, location=(0,-.213,.885))
core = bpy.context.object
core.scale = (1,.45,1)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
finish(core, "Core_MintCrystal", mat["mint"], pivots["Torso"])
for sign in (-1,1):
    box("Chest_Channel_"+str(sign), (sign*.103,-.189,.88), (.017,.008,.10), mat["bronze"], pivots["Torso"], .003)

# Visor eyes are original geometric indicators, not a real-person likeness.
ellipsoid("Head_CeramicCase", (0,0,1.245), (.222,.184,.193), mat["body"], pivots["Head"], 24,12)
box("Visor_BronzeFrame", (0,-.156,1.245), (.397,.077,.204), mat["bronze"], pivots["Head"], .040)
box("Visor_DarkInset", (0,-.204,1.245), (.352,.038,.160), mat["visor"], pivots["Head"], .032)
for sign,side in ((-1,"L"),(1,"R")):
    box("Eye_"+side, (sign*.079,-.227,1.259), (.037,.013,.065), mat["mint"], pivots["Head"], .013)
    cylinder("Temple_Hinge_"+side, (sign*.205,0,1.24), (sign*.237,0,1.24), .050, mat["bronze"], pivots["Head"], 16)
box("Visor_CenterMark", (0,-.227,1.199), (.041,.012,.010), mat["mint"], pivots["Head"], .004)

# Broad brim and a deliberately offset bent peak form the original mage outline.
cylinder("Hat_Brim", (0,.015,1.352), (0,.015,1.377), .300, mat["hood"], pivots["Head"], 48)
torus("Hat_BronzeBand", (0,.015,1.382), .264, .012, mat["bronze"], pivots["Head"])
rings = [(1.370,.265,0,.015),(1.435,.218,-.020,.022),(1.505,.145,-.060,.034),
         (1.568,.062,-.114,.043),(1.600,.012,-.165,.050)]
vertices=[]
for z,r,x,y in rings:
    vertices += [(x+r*math.cos(math.tau*i/32), y+r*math.sin(math.tau*i/32), z) for i in range(32)]
faces=[]
for ring in range(len(rings)-1):
    for i in range(32):
        j=(i+1)%32
        faces.append((ring*32+i, ring*32+j, (ring+1)*32+j, (ring+1)*32+i))
faces += [tuple(reversed(range(32))),tuple(range(128,160))]
mesh("Hat_BentCrown", vertices, faces, mat["hood"], pivots["Head"], smooth=True)
mesh("Hat_BronzeDiamond", [(-.026,-.237,1.401),(0,-.245,1.424),(.026,-.237,1.401),(0,-.245,1.384)], [(0,1,2),(0,2,3)], mat["bronze"], pivots["Head"])

for side, sign in (("L",-1),("R",1)):
    upper,lower,hand = (pivots[name+side] for name in ("UpperArm_","LowerArm_","Hand_"))
    thigh,shin,foot = (pivots[name+side] for name in ("Thigh_","Shin_","Foot_"))
    x=sign*.30
    ellipsoid("Shoulder_Joint_"+side, (x,0,1.015), (.069,.069,.069), mat["bronze"], upper,16,8)
    cylinder("UpperArm_Shell_"+side, (x,0,.985), (x,0,.825), .061, mat["body"], upper,20)
    ellipsoid("Elbow_Joint_"+side, (x,0,.795), (.053,.053,.053), mat["dark"], lower,16,8)
    cylinder("Forearm_Shell_"+side, (x,0,.768), (x,0,.64), .065, mat["body"], lower,20)
    torus("Wrist_Cuff_"+side, (x,0,.636), .061, .011, mat["bronze"], lower)
    box("Palm_"+side, (x,-.005,.578), (.088,.074,.092), mat["dark"], hand, .021)
    for finger in range(3):
        fx=x+(finger-1)*.029
        box("Finger_%s_%d"%(side,finger), (fx,-.009,.514), (.023,.047,.065), mat["bronze"], hand, .009)
    thumb=box("Thumb_"+side, (x+sign*.061,-.006,.570), (.035,.045,.068), mat["bronze"], hand, .012)
    thumb.rotation_euler.y=sign*.32
    x=sign*.12
    ellipsoid("Hip_Joint_"+side, (x,0,.60), (.061,.061,.061), mat["bronze"], thigh,16,8)
    cylinder("Thigh_Shell_"+side, (x,0,.567), (x,0,.402), .071, mat["hood"], thigh,20)
    ellipsoid("Knee_Joint_"+side, (x,0,.37), (.062,.062,.062), mat["dark"], shin,16,8)
    box("Knee_Plate_"+side, (x,-.061,.371), (.091,.033,.075), mat["bronze"], shin, .018)
    cylinder("Shin_Shell_"+side, (x,0,.337), (x,0,.18), .065, mat["body"], shin,20)
    ellipsoid("Ankle_Joint_"+side, (x,0,.15), (.051,.051,.051), mat["dark"], foot,16,8)
    box("Boot_Sole_"+side, (x,-.065,.027), (.177,.292,.054), mat["sole"], foot, .018)
    box("Boot_Upper_"+side, (x,-.055,.090), (.169,.268,.110), mat["hood"], foot, .032)
    box("Boot_ToeCap_"+side, (x,-.167,.077), (.143,.065,.087), mat["bronze"], foot, .022)

bpy.context.view_layer.update()
neutral = {name:(obj.location.copy(),obj.rotation_euler.copy(),obj.scale.copy()) for name,obj in pivots.items()}
avatar_meshes = [obj for obj in avatar.objects if obj.type=="MESH"]


def reset_pose():
    for name,obj in pivots.items():
        location,rotation,scale = neutral[name]
        obj.location, obj.rotation_euler, obj.scale = location.copy(),rotation.copy(),scale.copy()


def mesh_bounds(objects):
    bpy.context.view_layer.update()
    points=[obj.matrix_world@Vector(corner) for obj in objects for corner in obj.bound_box]
    if not all(math.isfinite(v) for p in points for v in p):
        raise RuntimeError("Nonfinite avatar geometry")
    return {"min":[min(p[i] for p in points) for i in range(3)],"max":[max(p[i] for p in points) for i in range(3)]}


def ground_feet():
    feet=[o for o in avatar_meshes if o.name.startswith("Boot_")]
    low=mesh_bounds(feet)["min"][2]
    pivots["Pelvis"].location.z -= low


def walk_pose(t):
    phase=math.tau*t
    pivots["Torso"].rotation_euler.z=.045*math.sin(phase)
    pivots["Head"].rotation_euler.z=-.035*math.sin(phase)
    for side,sign in (("L",1),("R",-1)):
        stride=sign*math.sin(phase)
        thigh=.32*stride
        knee=.40*max(0,-stride)
        pivots["Thigh_"+side].rotation_euler.x=thigh
        pivots["Shin_"+side].rotation_euler.x=knee
        pivots["Foot_"+side].rotation_euler.x=-(thigh+knee)*.85
        pivots["UpperArm_"+side].rotation_euler.x=-.28*stride
        pivots["LowerArm_"+side].rotation_euler.x=.10+.07*max(0,stride)
    ground_feet()


def wave_pose(t):
    ramp=min(1,t/.28,(1-t)/.25)
    ramp=max(0,ramp)
    ramp=ramp*ramp*(3-2*ramp)
    pivots["UpperArm_R"].rotation_euler.y=-2.08*ramp
    pivots["UpperArm_R"].rotation_euler.x=-.10*ramp
    pivots["LowerArm_R"].rotation_euler.y=-.92*ramp
    pivots["Hand_R"].rotation_euler.x=.38*math.sin(math.tau*3*t)*ramp
    pivots["Head"].rotation_euler.z=-.10*ramp
    pivots["Torso"].rotation_euler.z=-.035*ramp


def build_clip(name, frames, pose):
    for obj in pivots.values():
        obj.animation_data_create()
        for track in obj.animation_data.nla_tracks:
            track.mute=True
        obj.animation_data.action=bpy.data.actions.new(name+"_"+obj.name)
    for frame in range(frames+1):
        scene.frame_set(frame)
        reset_pose()
        pose(frame/frames)
        for obj in pivots.values():
            obj.keyframe_insert(data_path="location", frame=frame)
            obj.keyframe_insert(data_path="rotation_euler", frame=frame)
    for obj in pivots.values():
        action=obj.animation_data.action
        for curve in action.fcurves:
            for key in curve.keyframe_points:
                key.interpolation="LINEAR"
        obj.animation_data.action=None
        track=obj.animation_data.nla_tracks.new()
        track.name=name
        strip=track.strips.new(name,0,action)
        strip.blend_type="REPLACE"
        strip.extrapolation="NOTHING"
        track.mute=True
    reset_pose()
    scene.frame_set(0)


build_clip("Walk",cfg["animation"]["walk_frames"],walk_pose)
build_clip("Wave",cfg["animation"]["wave_frames"],wave_pose)


def select_clip(name=None,frame=0):
    for obj in pivots.values():
        for track in obj.animation_data.nla_tracks:
            track.mute=track.name!=name
    reset_pose()
    scene.frame_set(frame)
    bpy.context.view_layer.update()


select_clip()
neutral_bounds=mesh_bounds(avatar_meshes)
triangles=sum(sum(len(face.vertices)-2 for face in obj.data.polygons) for obj in avatar_meshes)
assert triangles<cfg["triangle_budget"],triangles
assert abs(neutral_bounds["min"][2])<1e-5,neutral_bounds
assert 1.55<=neutral_bounds["max"][2]-neutral_bounds["min"][2]<=1.65,neutral_bounds
assert tuple(root.location)==(0,0,0)
clip_bounds={}
for name,frames in (("Walk",cfg["animation"]["walk_frames"]),("Wave",cfg["animation"]["wave_frames"])):
    bounds=[]
    for frame in range(frames+1):
        select_clip(name,frame)
        bounds.append(mesh_bounds(avatar_meshes))
    clip_bounds[name]={"min":[min(b["min"][i] for b in bounds) for i in range(3)],"max":[max(b["max"][i] for b in bounds) for i in range(3)]}
select_clip()

# A separate studio is retained in the editable file but excluded from GLB.
cylinder("Studio_Plinth",(0,0,-.09),(0,0,-.015),.69,mat["stage"],None,64,studio)
world=bpy.data.worlds.new("Merlin Avatar Studio Environment")
world.use_nodes=True
world.node_tree.nodes["Background"].inputs["Color"].default_value=(.12,.16,.15,1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value=.42
scene.world=world
for name,position,energy,color,size in (
    ("Studio_Key",(-3,-4,4.5),550,(1,.86,.68),3.5),
    ("Studio_Fill",(3,-2,2.8),260,(.61,.83,1),3.0),
    ("Studio_Rim",(1,3,3.5),450,(.55,1,.78),2.5)):
    bpy.ops.object.light_add(type="AREA",location=position)
    light=collect(bpy.context.object,studio)
    light.name=name
    light.data.energy=energy
    light.data.color=color
    light.data.shape="DISK"
    light.data.size=size
    light.rotation_euler=(Vector((0,0,.85))-light.location).to_track_quat("-Z","Y").to_euler()
bpy.ops.object.camera_add(location=(2.7,-5.8,2.55))
camera=collect(bpy.context.object,studio)
camera.name="Studio_ComparisonCamera"
camera.rotation_euler=(Vector((0,0,.82))-camera.location).to_track_quat("-Z","Y").to_euler()
camera.data.type="ORTHO"
camera.data.ortho_scale=1.97
scene.camera=camera


def set_look(name):
    look=cfg["looks"][name]
    p=mat["body"].node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=(*look["body_color"],1)
    p.inputs["Metallic"].default_value=look["body_metallic"]
    p.inputs["Roughness"].default_value=look["body_roughness"]
    mat["body"].diffuse_color=(*look["body_color"],1)
    p=mat["hood"].node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=(*look["hood_color"],1)
    mat["hood"].diffuse_color=(*look["hood_color"],1)
    scene["selected_look"]=name


def signature():
    h=hashlib.sha256()
    for obj in sorted(avatar_meshes,key=lambda x:x.name):
        h.update(obj.name.encode())
        h.update(struct.pack("<16d",*(v for row in obj.matrix_world for v in row)))
        for vertex in obj.data.vertices:
            h.update(struct.pack("<3d",*vertex.co))
        for face in obj.data.polygons:
            h.update(struct.pack("<I",len(face.vertices)))
            h.update(struct.pack("<%dI"%len(face.vertices),*face.vertices))
    return h.hexdigest()


set_look(cfg["selected_look"])
select_clip()
geometry_hash=signature()
metrics={"schema":"merlin-avatar-evidence/1","blender_version":bpy.app.version_string,
    "recipe":cfg,"generation_and_animation_seconds":time.perf_counter()-START,
    "neutral_bounds_metres_blender":neutral_bounds,"sampled_clip_bounds_metres_blender":clip_bounds,
    "mesh_objects":len(avatar_meshes),"mesh_vertices":sum(len(o.data.vertices) for o in avatar_meshes),
    "instantiated_triangles":triangles,"neutral_geometry_sha256":geometry_hash,
    "root_name":root.name,"rigid_pivot_nodes":list(pivots),
    "hierarchy":{o.name:o.parent.name if o.parent else None for o in avatar.objects},
    "physics_solver_run":False,"skinning_used":False,"external_assets":[],"renders":[],"files":{}}
scene.render.filepath="//Merlin_Avatar_Preview.png"
blend_path=OUT/"Merlin_Avatar.blend"
t=time.perf_counter()
bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
metrics["save_seconds"]=time.perf_counter()-t
bpy.ops.object.select_all(action="DESELECT")
for obj in avatar.objects:
    obj.select_set(True)
bpy.context.view_layer.objects.active=root
t=time.perf_counter()
bpy.ops.export_scene.gltf(filepath=str(OUT/"Merlin_Avatar.glb"),export_format="GLB",
    use_selection=True,export_cameras=False,export_lights=False,export_yup=True,
    export_animations=True,export_animation_mode="NLA_TRACKS",export_nla_strips=True,
    export_force_sampling=True,export_frame_range=False,export_anim_slide_to_zero=True,
    export_extras=True,export_draco_mesh_compression_enable=False)
metrics["export_seconds"]=time.perf_counter()-t

if not args.no_render:
    shots=[("Look_A_Deep_Metal.png","deep_metal",None,0),
           ("Merlin_Avatar_Preview.png",cfg["selected_look"],None,0),
           ("Merlin_Avatar_Walk_Pose.png",cfg["selected_look"],"Walk",6),
           ("Merlin_Avatar_Wave_Pose.png",cfg["selected_look"],"Wave",24)]
    for filename,look,clip,frame in shots:
        set_look(look)
        select_clip(clip,frame)
        if clip is None and signature()!=geometry_hash:
            raise RuntimeError("Look change altered neutral geometry")
        scene.render.filepath=str(OUT/filename)
        t=time.perf_counter()
        bpy.ops.render.render(write_still=True)
        metrics["renders"].append({"file":filename,"look":look,"clip":clip,"frame":frame,"seconds":time.perf_counter()-t})
set_look(cfg["selected_look"])
select_clip()
metrics["total_inside_generator_seconds"]=time.perf_counter()-START
files=[HERE/"build_avatar.py",HERE/"avatar_recipe.json",HERE/"scene_brief.json",blend_path,OUT/"Merlin_Avatar.glb"]
files += [OUT/r["file"] for r in metrics["renders"]]
for p in files:
    metrics["files"][p.name]={"bytes":p.stat().st_size,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()}
(OUT/"avatar_metrics.json").write_text(json.dumps(metrics,indent=2)+"\n")
print("AVATAR_COMPLETE "+json.dumps({"triangles":triangles,"height_m":neutral_bounds["max"][2]-neutral_bounds["min"][2],"seconds":metrics["total_inside_generator_seconds"],"mesh_objects":len(avatar_meshes)}))
