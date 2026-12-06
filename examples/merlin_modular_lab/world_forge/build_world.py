# SPDX-License-Identifier: GPL-3.0-or-later
"""Original bounded World Forge scene for installed Blender 4.3.2.

Run: blender -b --threads 4 --python build_world.py -- --output /absolute/path
No external packages/assets, network calls, models, or add-ons are required.
This generates geometry and renderer output; no physics solver is run.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import random
import struct
import sys
import time

import bpy
from mathutils import Vector


START = time.perf_counter()
HERE = Path(__file__).resolve().parent
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
parser = argparse.ArgumentParser()
parser.add_argument("--output", default=str(HERE))
parser.add_argument("--no-render", action="store_true")
options = parser.parse_args(args)
OUT = Path(options.output).resolve()
OUT.mkdir(parents=True, exist_ok=True)
cfg = json.loads((HERE / "recipe.json").read_text())
rng = random.Random(cfg["seed"])

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
    for block in list(datablocks):
        if block.users == 0:
            datablocks.remove(block)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 1.0
scene.render.engine = cfg["render"]["engine"]
scene.cycles.device = cfg["render"]["device"]
scene.cycles.samples = cfg["render"]["samples"]
scene.cycles.use_denoising = cfg["render"]["denoising"]
scene.cycles.seed = cfg["seed"]
scene.render.threads_mode = "FIXED"
scene.render.threads = cfg["render"]["threads"]
scene.render.resolution_x = cfg["render"]["width"]
scene.render.resolution_y = cfg["render"]["height"]
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = False
scene.view_settings.view_transform = "AgX"
scene["recipe_id"] = cfg["recipe_id"]
scene["seed"] = cfg["seed"]
scene["evidence_scope"] = cfg["scope"]


def material(name, color, roughness=0.65, metallic=0.0, emission=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = roughness
    p.inputs["Metallic"].default_value = metallic
    p.inputs["Emission Color"].default_value = (*color, 1)
    p.inputs["Emission Strength"].default_value = emission
    m.diffuse_color = (*color, 1)
    return m


materials = {
    "sand": material("WF Sand", (0.52, 0.30, 0.14)),
    "sand_light": material("WF Sand Light", (0.66, 0.43, 0.23)),
    "sand_dark": material("WF Sand Dark", (0.43, 0.21, 0.10)),
    "cut_earth": material("WF Earth Section", (0.19, 0.085, 0.045)),
    "foliage": material("WF Sage Foliage", (0.09, 0.28, 0.18)),
    "agave": material("WF Blue Agave", (0.17, 0.39, 0.31)),
    "trunk": material("WF Bark", (0.21, 0.18, 0.065)),
    "rock": material("WF Red Stone", (0.34, 0.15, 0.085)),
    "ceramic": material("WF Ceramic", (0.73, 0.72, 0.58), 0.48),
    "metal": material("WF Dark Metal", (0.075, 0.12, 0.105), 0.35, 0.55),
    "panel": material("WF Canopy Panels", (0.05, 0.18, 0.20), 0.3, 0.35),
    "path": material("WF Route Pavers", (0.44, 0.26, 0.13)),
    "mint": material("WF Mint Indicators", (0.24, 0.75, 0.49), 0.35, 0.05, 1.7),
}


def mesh_object(name, vertices, faces, mat, collection=None):
    mesh = bpy.data.meshes.new(name + " Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    (collection or scene.collection).objects.link(obj)
    return obj


def cylinder(name, location, radius, depth, mat, vertices=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=location)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(mat)
    return o


def cube(name, location, scale, mat, bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(mat)
    if bevel:
        mod = o.modifiers.new("Small manufactured edge", "BEVEL")
        mod.width, mod.segments = bevel, 2
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return o


def smoothstep(low, high, v):
    t = max(0, min(1, (v - low) / (high - low)))
    return t * t * (3 - 2 * t)


phases = [rng.uniform(-math.pi, math.pi) for _ in range(6)]


def route_x(y):
    return 2.8 * math.sin((y + 24) * 0.12)


def route_distance(x, y):
    return abs(x - route_x(y)) if y < -3 else 100


def height(x, y):
    raw = (1.00 * math.sin(x * 0.13 + phases[0]) * math.cos(y * 0.11 + phases[1])
           + 0.45 * math.sin(x * 0.28 + y * 0.12 + phases[2])
           + 0.14 * math.cos(x * 0.66 - y * 0.41 + phases[3]))
    clearing = smoothstep(6.3, 10, math.hypot(x, y))
    path_blend = smoothstep(1.0, 2.6, route_distance(x, y))
    return raw * clearing * path_blend


width, n = cfg["terrain"]["width_m"], cfg["terrain"]["grid_samples"]
terrain_vertices = []
for j in range(n):
    y = -width / 2 + width * j / (n - 1)
    for i in range(n):
        x = -width / 2 + width * i / (n - 1)
        terrain_vertices.append((x, y, height(x, y)))
terrain_faces = [(j*n+i, j*n+i+1, (j+1)*n+i+1, (j+1)*n+i)
                 for j in range(n-1) for i in range(n-1)]
terrain = mesh_object("Terrain 48m seeded heightfield", terrain_vertices, terrain_faces, materials["sand"])
terrain.data.materials.append(materials["sand_light"])
terrain.data.materials.append(materials["sand_dark"])
for polygon in terrain.data.polygons:
    c = polygon.center
    polygon.material_index = 1 if c.z > 0.60 else 2 if c.z < -0.55 else 0
    polygon.use_smooth = True

# Closed soil side section; this is display geometry, not a ground simulation.
edge = list(range(n)) + [j*n+n-1 for j in range(1,n)] + [n*(n-1)+i for i in range(n-2,-1,-1)] + [j*n for j in range(n-2,0,-1)]
v = [terrain_vertices[i] for i in edge]
v += [(x,y,cfg["terrain"]["base_z_m"]) for x,y,z in v]
count = len(edge)
f = [(i,(i+1)%count,(i+1)%count+count,i+count) for i in range(count)]
f.append(tuple(reversed(range(count,2*count))))
mesh_object("Terrain cutaway sides", v, f, materials["cut_earth"])

# Human-readable modular observatory; components are individually editable.
cylinder("Foundation module", (0,0,0.10), 5.8, 0.26, materials["metal"], 72)
cylinder("Pavilion platform", (0,0,0.31), 5.5, 0.24, materials["ceramic"], 72)
cylinder("Inner garden ring", (0,0,0.48), 2.4, 0.16, materials["sand_dark"], 48)
for index in range(6):
    angle = math.tau * index / 6
    x,y = 4.2*math.cos(angle),4.2*math.sin(angle)
    cylinder("Column module %02d" % index, (x,y,1.95), 0.16, 3.1, materials["metal"], 12)
    cylinder("Column light %02d" % index, (x,y,2.70), 0.19, 0.13, materials["mint"], 12)
    # A distinct annular roof segment is a replaceable kit component.
    segments=6
    vs=[]
    for z in (3.55,3.77):
        for r in (2.7,5.25):
            for j in range(segments+1):
                a=angle+0.04+(math.tau/6-0.08)*j/segments
                vs.append((r*math.cos(a),r*math.sin(a),z))
    row=segments+1
    fs=[]
    for j in range(segments):
        fs.extend([(j,j+1,row+j+1,row+j),(2*row+j,3*row+j,3*row+j+1,2*row+j+1),
                   (j,2*row+j,2*row+j+1,j+1),(row+j,row+j+1,3*row+j+1,3*row+j)])
    fs.extend([(0,row,3*row,2*row),(segments,2*row-1,4*row-1,3*row-1)])
    mesh_object("Canopy replaceable panel %02d"%index,vs,fs,materials["panel"])
    if index in (0,2,3):
        bench=cube("Bench module %02d"%index,(3.15*math.cos(angle),3.15*math.sin(angle),0.75),(1.8,.55,.3),materials["ceramic"],.08)
        bench.rotation_euler.z=angle+math.pi/2

# Original central sculptural instrument: presentation concept, no performance claim.
cylinder("Instrument pedestal",(0,0,0.95),.85,1.0,materials["ceramic"],32)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=.65,location=(0,0,2.25))
instrument=bpy.context.object
instrument.name="Concept instrument core"
instrument.data.materials.append(materials["mint"])
for index,rotation in enumerate(((0.4,0.2,0),(1.25,.3,.5),(0,.7,1.1))):
    bpy.ops.mesh.primitive_torus_add(major_radius=1.25,minor_radius=.045,major_segments=48,minor_segments=6,location=(0,0,2.25),rotation=rotation)
    bpy.context.object.name="Instrument ring %02d"%index
    bpy.context.object.data.materials.append(materials["metal"])

for index in range(16):
    y=-23+index*1.05
    x=route_x(y)
    p=cube("Route paver %02d"%index,(x,y,height(x,y)+.055),(1.45,.82,.10),materials["path"],.05)
    p.rotation_euler.z=-math.atan(.336*math.cos((y+24)*.12))
    if index%3==0:
        for side in (-1,1):
            mx=x+side*1.48
            cylinder("Route marker %02d %d"%(index,side),(mx,y,height(mx,y)+.35),.06,.7,materials["metal"],8)
            cylinder("Route glow %02d %d"%(index,side),(mx,y,height(mx,y)+.72),.14,.10,materials["mint"],10)


def add_segment(vs,fs,p0,p1,r0,r1,sides=8):
    axis=(Vector(p1)-Vector(p0)).normalized()
    u=axis.cross(Vector((0,1,0)) if abs(axis.y)<.9 else Vector((1,0,0))).normalized()
    w=axis.cross(u).normalized()
    start=len(vs)
    for p,r in ((Vector(p0),r0),(Vector(p1),r1)):
        for i in range(sides):
            a=math.tau*i/sides
            vs.append(tuple(p+r*(math.cos(a)*u+math.sin(a)*w)))
    fs.extend([(start+i,start+(i+1)%sides,start+sides+(i+1)%sides,start+sides+i) for i in range(sides)])
    fs.append(tuple(reversed(range(start,start+sides))))
    fs.append(tuple(range(start+sides,start+2*sides)))


def make_template(name,vs,fs,mat):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vs,[],fs)
    mesh.materials.append(mat)
    mesh.update()
    return mesh


templates=[]
for variant in range(3):
    vs=[];fs=[]
    length=2.5+variant*.55
    add_segment(vs,fs,(0,0,0),(0,0,length),.23,.16,10)
    for side in (-1,1):
        z=1.05+(variant+int(side>0))*.25
        add_segment(vs,fs,(0,0,z),(.70*side,0,z+.18),.13,.11,8)
        add_segment(vs,fs,(.70*side,0,z+.18),(.70*side,0,z+.85),.11,.075,8)
    templates.append(make_template("Shared succulent %d"%variant,vs,fs,materials["foliage"]))
for variant in range(2):
    vs=[];fs=[]
    for leaf in range(11):
        a=math.tau*leaf/11+variant*.4
        l=1.0+variant*.25+(leaf%3)*.11
        base=len(vs)
        # Four-sided original leaf blade, tapered toward a lifted tip.
        vs.extend([(0,0,.04),(.31*math.cos(a+.4),.31*math.sin(a+.4),.34),(l*math.cos(a),l*math.sin(a),.52+variant*.15),(.31*math.cos(a-.4),.31*math.sin(a-.4),.34),(l*.50*math.cos(a),l*.50*math.sin(a),.51)])
        fs.extend([(base,base+1,base+4),(base+1,base+2,base+4),(base+2,base+3,base+4),(base+3,base,base+4)])
    templates.append(make_template("Shared rosette %d"%variant,vs,fs,materials["agave"]))

instance_locations=[]
for index in range(cfg["plant_instances"]):
    for attempt in range(1000):
        x,y=rng.uniform(-22,22),rng.uniform(-22,22)
        if math.hypot(x,y)>cfg["clear_radius_m"] and route_distance(x,y)>cfg["path_half_width_m"]:
            break
    else:
        raise RuntimeError("Could not satisfy plant exclusion mask")
    template=templates[rng.randrange(len(templates))]
    o=bpy.data.objects.new("Foliage instance %03d"%index,template)
    scene.collection.objects.link(o)
    o.location=(x,y,height(x,y)+.02)
    o.rotation_euler.z=rng.uniform(0,math.tau)
    s=rng.uniform(.60,1.25)
    o.scale=(s,s,s*rng.uniform(.88,1.15))
    o["instance_family"]="original_native_foliage"
    instance_locations.append((x,y))

rock_meshes=[]
for variant in range(3):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1)
    o=bpy.context.object
    mesh=o.data
    mesh.name="Shared rock %d"%variant
    for vtx in mesh.vertices:
        s=.8+rng.random()*.35
        vtx.co.x*=s
        vtx.co.y*=s
        vtx.co.z*=.50+rng.random()*.3
    mesh.materials.append(materials["rock"])
    rock_meshes.append(mesh)
    bpy.data.objects.remove(o,do_unlink=True)
for index in range(cfg["rock_instances"]):
    for attempt in range(1000):
        x,y=rng.uniform(-23,23),rng.uniform(-23,23)
        if math.hypot(x,y)>7 and route_distance(x,y)>1.7:
            break
    o=bpy.data.objects.new("Rock instance %03d"%index,rock_meshes[index%3])
    scene.collection.objects.link(o)
    s=rng.uniform(.20,.85)
    o.location=(x,y,height(x,y)+s*.22)
    o.scale=(s,s*rng.uniform(.8,1.3),s)
    o.rotation_euler.z=rng.uniform(0,math.tau)
    o["instance_family"]="original_native_rocks"

bpy.ops.object.camera_add(location=(40,-48,38))
camera=bpy.context.object
camera.name="World Forge comparison camera"
direction=Vector((0,0,0.0))-camera.location
camera.rotation_euler=direction.to_track_quat("-Z","Y").to_euler()
camera.data.type="ORTHO"
camera.data.ortho_scale=cfg["camera"]["ortho_scale_m"]
camera.data.lens=40
scene.camera=camera
bpy.ops.object.light_add(type="AREA", location=(-12,-18,32))
key=bpy.context.object
key.name="World Forge broad key"
key.data.energy=2600
key.data.shape="DISK"
key.data.size=22
key.rotation_euler=(Vector((0,0,0))-key.location).to_track_quat("-Z","Y").to_euler()
bpy.ops.object.light_add(type="SUN",location=(0,0,20))
sun=bpy.context.object
sun.name="World Forge sun"
sun.rotation_euler=(math.radians(28),math.radians(-18),math.radians(-30))
sun.data.energy=2.0
sun.data.angle=.13
world=bpy.data.worlds.new("World Forge editable environment")
world.use_nodes=True
scene.world=world


def geometry_signature():
    signature=hashlib.sha256()
    for obj in sorted((o for o in scene.objects if o.type=="MESH"),key=lambda o:o.name):
        signature.update(obj.name.encode())
        signature.update(struct.pack("<16d",*(value for row in obj.matrix_world for value in row)))
        for vtx in obj.data.vertices:
            signature.update(struct.pack("<3d",*vtx.co))
        for face in obj.data.polygons:
            signature.update(struct.pack("<I",len(face.vertices)))
            signature.update(struct.pack("<%dI"%len(face.vertices),*face.vertices))
    return signature.hexdigest()


def bounds():
    points=[o.matrix_world@Vector(corner) for o in scene.objects if o.type=="MESH" for corner in o.bound_box]
    if not all(math.isfinite(value) for p in points for value in p):
        raise RuntimeError("Nonfinite geometry")
    return {"min":[min(p[i] for p in points) for i in range(3)],"max":[max(p[i] for p in points) for i in range(3)]}


def set_style(style):
    day=style=="desert_day"
    colors={
        "sand":(.52,.30,.14) if day else (.055,.075,.095),
        "sand_light":(.66,.43,.23) if day else (.09,.12,.14),
        "sand_dark":(.43,.21,.10) if day else (.035,.045,.065),
        "cut_earth":(.19,.085,.045) if day else (.018,.025,.035),
        "foliage":(.09,.28,.18) if day else (.10,.32,.21),
        "agave":(.17,.39,.31) if day else (.17,.48,.40),
        "rock":(.34,.15,.085) if day else (.13,.09,.20),
        "ceramic":(.73,.72,.58) if day else (.37,.54,.48),
        "metal":(.075,.12,.105) if day else (.055,.11,.09),
        "panel":(.05,.18,.20) if day else (.055,.15,.22),
        "path":(.44,.26,.13) if day else (.12,.18,.20),
        "mint":(.24,.75,.49) if day else (.16,.95,.52),
    }
    for name,color in colors.items():
        m=materials[name]
        m.diffuse_color=(*color,1)
        p=m.node_tree.nodes.get("Principled BSDF")
        p.inputs["Base Color"].default_value=(*color,1)
        p.inputs["Emission Color"].default_value=(*color,1)
        p.inputs["Emission Strength"].default_value=(1.7 if day else 5.0) if name=="mint" else 0
    background=world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value=(.40,.31,.21,1) if day else (.065,.085,.16,1)
    background.inputs["Strength"].default_value=.40 if day else .35
    key.data.energy=2600 if day else 3800
    key.data.color=(1,.83,.64) if day else (.40,.75,1)
    sun.data.energy=2.0 if day else .7
    sun.data.color=(1,.86,.67) if day else (.55,.62,1)
    scene["style"]=style


bpy.context.view_layer.update()
assert len(instance_locations)==cfg["plant_instances"]
assert all(math.hypot(x,y)>cfg["clear_radius_m"] and route_distance(x,y)>cfg["path_half_width_m"] for x,y in instance_locations)
meshes=[o for o in scene.objects if o.type=="MESH"]
unique={o.data.as_pointer():o.data for o in meshes}
triangle_count=sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in meshes)
signature=geometry_signature()
initial_bounds=bounds()
metrics={"schema":"merlin-world-generation-evidence/1","recipe":cfg,"blender_version":bpy.app.version_string,
         "scope":cfg["scope"],"generation_seconds":time.perf_counter()-START,
         "mesh_objects":len(meshes),"unique_mesh_datablocks":len(unique),
         "shared_mesh_instances":sum(o.data.users>1 for o in meshes),
         "foliage_instances":cfg["plant_instances"],"rock_instances":cfg["rock_instances"],
         "unique_vertices":sum(len(m.vertices) for m in unique.values()),
         "instanced_scene_triangles":triangle_count,"bounds_metres":initial_bounds,
         "protected_route_plant_origins":0,"clearing_plant_origins":0,
         "physics_solver_run":False,"external_assets":[],"style_results":[],"files":{}}

for style in cfg["styles"]:
    set_style(style)
    bpy.context.view_layer.update()
    current_signature=geometry_signature()
    if current_signature!=signature or bounds()!=initial_bounds:
        raise RuntimeError("Style changed geometry or transforms")
    basename="Merlin_World_Forge" if style=="desert_day" else "Merlin_World_Forge_Twilight"
    blend_path=OUT/(basename+".blend")
    render_path=OUT/("Preview_"+style+".png")
    scene.render.filepath="//"+render_path.name
    save_start=time.perf_counter()
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    save_elapsed=time.perf_counter()-save_start
    export_elapsed=None
    if style=="desert_day":
        export_start=time.perf_counter()
        bpy.ops.export_scene.gltf(filepath=str(OUT/"Merlin_World_Forge.glb"),export_format="GLB",export_cameras=False,export_lights=False,export_yup=True,export_apply=False)
        export_elapsed=time.perf_counter()-export_start
    render_elapsed=None
    if not options.no_render:
        render_start=time.perf_counter()
        bpy.ops.render.render(write_still=True)
        render_elapsed=time.perf_counter()-render_start
    metrics["style_results"].append({"style":style,"geometry_sha256":current_signature,"bounds_metres":bounds(),
                                     "save_seconds":save_elapsed,"export_seconds":export_elapsed,"render_seconds":render_elapsed,
                                     "preview":render_path.name if not options.no_render else None})

metrics["same_geometry_across_styles"]=len({r["geometry_sha256"] for r in metrics["style_results"]})==1
metrics["total_wall_seconds"]=time.perf_counter()-START
# Hash this run's inputs and outputs only. Later verification reports are separate
# evidence artifacts; including an earlier report would create stale references.
artifact_paths=[HERE/"build_world.py",HERE/"recipe.json",HERE/"scene_brief.json"]
for result in metrics["style_results"]:
    basename="Merlin_World_Forge" if result["style"]=="desert_day" else "Merlin_World_Forge_Twilight"
    artifact_paths.append(OUT/(basename+".blend"))
    if result["preview"]:
        artifact_paths.append(OUT/result["preview"])
    if result["style"]=="desert_day":
        artifact_paths.append(OUT/"Merlin_World_Forge.glb")
for p in sorted(artifact_paths):
    metrics["files"][p.name]={"bytes":p.stat().st_size,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()}
(OUT/"metrics.json").write_text(json.dumps(metrics,indent=2)+"\n")
print("WORLD_FORGE_COMPLETE "+json.dumps({"mesh_objects":metrics["mesh_objects"],"unique_meshes":metrics["unique_mesh_datablocks"],"triangles":triangle_count,"wall_seconds":metrics["total_wall_seconds"],"same_geometry":metrics["same_geometry_across_styles"]}))
