# SPDX-License-Identifier: MIT
"""Bounded local GLB scene/animation checks for the original Merlin avatar."""
import bisect
import hashlib
import json
import math
from pathlib import Path
import struct

HERE = Path(__file__).resolve().parent


def multiply(a,b):
    return [[sum(a[r][k]*b[k][c] for k in range(4)) for c in range(4)] for r in range(4)]


def matrix(node, override=None):
    values=dict(node)
    values.update(override or {})
    if "matrix" in values:
        assert not override
        return [[values["matrix"][c*4+r] for c in range(4)] for r in range(4)]
    x,y,z,w=values.get("rotation",[0,0,0,1])
    result=[[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),0],
            [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),0],
            [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y),0],[0,0,0,1]]
    scale=values.get("scale",[1,1,1]); translation=values.get("translation",[0,0,0])
    for r in range(3):
        for c in range(3): result[r][c]*=scale[c]
        result[r][3]=translation[r]
    return result


def interpolate(a,b,t,rotation):
    if not rotation:
        return [x+(y-x)*t for x,y in zip(a,b)]
    dot=sum(x*y for x,y in zip(a,b))
    if dot<0:
        b=[-x for x in b]; dot=-dot
    dot=max(-1,min(1,dot))
    if dot>.9995:
        result=[x+(y-x)*t for x,y in zip(a,b)]
    else:
        angle=math.acos(dot); sine=math.sin(angle)
        result=[(x*math.sin((1-t)*angle)+y*math.sin(t*angle))/sine for x,y in zip(a,b)]
    length=math.sqrt(sum(x*x for x in result))
    return [x/length for x in result]


def main():
    path=HERE/"Merlin_Avatar.glb"
    payload=path.read_bytes()
    magic,version,total=struct.unpack_from("<4sII",payload)
    assert magic==b"glTF" and version==2 and total==len(payload)
    offset=12; chunks=[]
    while offset<total:
        size,kind=struct.unpack_from("<I4s",payload,offset); offset+=8
        assert size%4==0 and offset+size<=total
        chunks.append((kind,payload[offset:offset+size])); offset+=size
    assert offset==total and [x[0] for x in chunks]==[b"JSON",b"BIN\0"]
    doc=json.loads(chunks[0][1]); binary=chunks[1][1]
    assert doc["asset"]["version"]=="2.0"
    assert len(doc["buffers"])==1 and "uri" not in doc["buffers"][0]
    assert not doc.get("images") and not doc.get("skins") and not doc.get("cameras")
    cache={}
    def accessor(index):
        if index in cache: return cache[index]
        a=doc["accessors"][index]; v=doc["bufferViews"][a["bufferView"]]
        assert "sparse" not in a and v.get("buffer",0)==0
        count={"SCALAR":1,"VEC2":2,"VEC3":3,"VEC4":4,"MAT4":16}[a["type"]]
        code,width={5121:("B",1),5123:("H",2),5125:("I",4),5126:("f",4)}[a["componentType"]]
        begin=v.get("byteOffset",0)+a.get("byteOffset",0)
        stride=v.get("byteStride",count*width)
        assert stride>=count*width and begin+(a["count"]-1)*stride+count*width<=v.get("byteOffset",0)+v["byteLength"]<=len(binary)
        result=[struct.unpack_from("<"+code*count,binary,begin+i*stride) for i in range(a["count"])]
        assert all(math.isfinite(x) for row in result for x in row)
        cache[index]=result
        return result
    nodes=doc["nodes"]; names=[n.get("name") for n in nodes]
    assert len(names)==len(set(names))
    assert not any(name.startswith("Studio_") for name in names)
    root_index=names.index("MerlinAvatar")
    assert doc["scenes"][doc.get("scene",0)]["nodes"]==[root_index]
    assert nodes[root_index].get("translation",[0,0,0])==[0,0,0]
    expected=json.loads((HERE/"avatar_metrics.json").read_text())
    assert set(expected["rigid_pivot_nodes"])<=set(names)
    parents={names[root_index]:None}
    for node in nodes:
        for child in node.get("children",[]):
            assert names[child] not in parents
            parents[names[child]]=node["name"]
    assert parents==expected["hierarchy"]
    identity=[[int(r==c) for c in range(4)] for r in range(4)]
    mesh_nodes=[]; triangle_count=0
    for index,node in enumerate(nodes):
        if "mesh" not in node: continue
        mesh_nodes.append(index)
        for primitive in doc["meshes"][node["mesh"]]["primitives"]:
            assert primitive.get("mode",4)==4
            positions=accessor(primitive["attributes"]["POSITION"])
            indices=accessor(primitive["indices"])
            assert len(indices)%3==0 and all(0<=i[0]<len(positions) for i in indices)
            triangle_count+=len(indices)//3
    assert triangle_count==expected["instantiated_triangles"]<20000
    assert len(mesh_nodes)==expected["mesh_objects"]
    def transforms(overrides=None):
        result={}; overrides=overrides or {}
        def visit(index,parent):
            assert index not in result, "Repeated or cyclic scene node"
            result[index]=multiply(parent,matrix(nodes[index],overrides.get(index)))
            for child in nodes[index].get("children",[]): visit(child,result[index])
        visit(root_index,identity)
        assert len(result)==len(nodes)
        return result
    def bounds(transformed):
        low=[math.inf]*3; high=[-math.inf]*3
        for index in mesh_nodes:
            m=transformed[index]
            for primitive in doc["meshes"][nodes[index]["mesh"]]["primitives"]:
                for point in accessor(primitive["attributes"]["POSITION"]):
                    p=[sum(m[r][c]*point[c] for c in range(3))+m[r][3] for r in range(3)]
                    for axis,value in enumerate(p):
                        low[axis]=min(low[axis],value); high[axis]=max(high[axis],value)
        return {"min":low,"max":high}
    neutral=bounds(transforms())
    assert abs(neutral["min"][1])<1e-5
    assert abs(neutral["max"][1]-neutral["min"][1]-1.6)<1e-4
    blender_bounds={"min":[neutral["min"][0],-neutral["max"][2],neutral["min"][1]],
                    "max":[neutral["max"][0],-neutral["min"][2],neutral["max"][1]]}
    envelope=expected["neutral_bounds_metres_blender"]
    for axis in range(3):
        assert blender_bounds["min"][axis]>=envelope["min"][axis]-1e-5
        assert blender_bounds["max"][axis]<=envelope["max"][axis]+1e-5
    clips={}
    assert {a["name"] for a in doc["animations"]}=={"Walk","Wave"}
    for animation in doc["animations"]:
        samplers=[]; moved=set(); targets=set()
        for channel in animation["channels"]:
            sampler=animation["samplers"][channel["sampler"]]
            assert sampler.get("interpolation","LINEAR")=="LINEAR"
            times=[v[0] for v in accessor(sampler["input"])]; values=accessor(sampler["output"])
            assert len(times)==len(values) and times[0]==0 and all(a<b for a,b in zip(times,times[1:]))
            node=channel["target"]["node"]; prop=channel["target"]["path"]
            assert node!=root_index and prop in {"translation","rotation","scale"}
            targets.add(names[node])
            if any(max(abs(x-y) for x,y in zip(values[0],v))>1e-6 for v in values[1:]): moved.add(names[node])
            samplers.append((node,prop,times,values))
        duration=max(s[2][-1] for s in samplers)
        assert abs(duration-({"Walk":1.0,"Wave":2.0}[animation["name"]]))<1e-6
        assert len(moved)>=5
        def pose(time):
            overrides={}
            for node,prop,times,values in samplers:
                right=bisect.bisect_right(times,time)
                if right==0: result=values[0]
                elif right>=len(times): result=values[-1]
                else:
                    left=right-1; t=(time-times[left])/(times[right]-times[left])
                    result=interpolate(values[left],values[right],t,prop=="rotation")
                overrides.setdefault(node,{})[prop]=result
            return transforms(overrides)
        first,last=pose(0),pose(duration)
        difference=max(abs(first[i][r][c]-last[i][r][c]) for i in first for r in range(4) for c in range(4))
        assert difference<1e-5
        sample_bounds=[bounds(pose(duration*i/24)) for i in range(25)]
        clips[animation["name"]]={"duration_seconds":duration,"channels":len(samplers),
            "animated_nodes":sorted(targets),"nonconstant_nodes":sorted(moved),
            "root_motion":False,"endpoint_transform_max_difference":difference,
            "sampled_bounds_y_up_metres":{"min":[min(b["min"][i] for b in sample_bounds) for i in range(3)],"max":[max(b["max"][i] for b in sample_bounds) for i in range(3)]}}
    report={"schema":"merlin-avatar-glb-check/1","checks_passed":True,"file":path.name,
        "sha256":hashlib.sha256(payload).hexdigest(),"bytes":len(payload),"node_count":len(nodes),
        "mesh_nodes":len(mesh_nodes),"instantiated_triangles":triangle_count,"skins":0,
        "external_resources":False,"studio_excluded":True,"root_name":"MerlinAvatar",
        "pivot_parent_map":{name:parents[name] for name in ["MerlinAvatar"]+expected["rigid_pivot_nodes"]},
        "neutral_actual_vertex_bounds_y_up_metres":neutral,"neutral_actual_vertex_bounds_blender_metres":blender_bounds,
        "height_metres":neutral["max"][1]-neutral["min"][1],"animations":clips,
        "extensions_used":doc.get("extensionsUsed",[]),
        "scope":"Bounded standard-library checks of scene, actual transformed vertex bounds, named rigid hierarchy and linear/slerp-sampled authored clips. Not a full glTF conformance certification, continuous collision test or physics validation."}
    (HERE/"glb_validation.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))


if __name__=="__main__": main()
