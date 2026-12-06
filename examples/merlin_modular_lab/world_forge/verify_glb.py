"""Bounded, dependency-free checks of this generator's exported GLB.

This checks embedded buffers, scene mesh reuse and actual transformed positions.
It is not a complete glTF conformance validator or an interactive-engine test.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct


def multiply(a, b):
    return [[sum(a[row][k] * b[k][col] for k in range(4))
             for col in range(4)] for row in range(4)]


def node_matrix(node):
    if "matrix" in node:
        return [[node["matrix"][col * 4 + row] for col in range(4)] for row in range(4)]
    x, y, z, w = node.get("rotation", [0, 0, 0, 1])
    rotation = [
        [1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w), 0],
        [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w), 0],
        [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y), 0],
        [0, 0, 0, 1],
    ]
    scale = node.get("scale", [1, 1, 1])
    translation = node.get("translation", [0, 0, 0])
    for row in range(3):
        for col in range(3):
            rotation[row][col] *= scale[col]
        rotation[row][3] = translation[row]
    return rotation


def verify(path, expected):
    payload = path.read_bytes()
    magic, version, total = struct.unpack_from("<4sII", payload)
    assert magic == b"glTF" and version == 2 and total == len(payload)
    offset, chunks = 12, []
    while offset < total:
        size, kind = struct.unpack_from("<I4s", payload, offset)
        offset += 8
        assert size % 4 == 0 and offset + size <= total
        chunks.append((kind, payload[offset:offset+size]))
        offset += size
    assert offset == total and [kind for kind, _ in chunks] == [b"JSON", b"BIN\0"]
    document = json.loads(chunks[0][1])
    binary = chunks[1][1]
    assert document["asset"]["version"] == "2.0"
    assert len(document["buffers"]) == 1
    assert "uri" not in document["buffers"][0]
    assert document["buffers"][0]["byteLength"] <= len(binary)
    assert not any("uri" in image for image in document.get("images", []))

    position_cache = {}
    def positions(index):
        if index in position_cache:
            return position_cache[index]
        accessor = document["accessors"][index]
        assert accessor["componentType"] == 5126 and accessor["type"] == "VEC3"
        assert "sparse" not in accessor
        view = document["bufferViews"][accessor["bufferView"]]
        assert view.get("buffer", 0) == 0
        begin = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
        stride = view.get("byteStride", 12)
        assert stride >= 12
        assert begin + (accessor["count"]-1)*stride + 12 <= view.get("byteOffset", 0) + view["byteLength"]
        values = [struct.unpack_from("<3f", binary, begin+i*stride) for i in range(accessor["count"])]
        assert all(math.isfinite(value) for point in values for value in point)
        position_cache[index] = values
        return values

    lower, upper = [math.inf]*3, [-math.inf]*3
    seen, mesh_references, triangles = set(), [], []
    identity = [[int(row == col) for col in range(4)] for row in range(4)]
    def visit(index, parent):
        assert index not in seen, "Cycle or multiply parented node"
        seen.add(index)
        node = document["nodes"][index]
        transform = multiply(parent, node_matrix(node))
        if "mesh" in node:
            mesh_references.append(node["mesh"])
            for primitive in document["meshes"][node["mesh"]]["primitives"]:
                assert primitive.get("mode", 4) == 4
                index_count = document["accessors"][primitive["indices"]]["count"]
                assert index_count % 3 == 0
                triangles.append(index_count // 3)
                for point in positions(primitive["attributes"]["POSITION"]):
                    transformed = [sum(transform[row][col]*point[col] for col in range(3))+transform[row][3] for row in range(3)]
                    for axis, value in enumerate(transformed):
                        lower[axis] = min(lower[axis], value)
                        upper[axis] = max(upper[axis], value)
        for child in node.get("children", []):
            visit(child, transform)
    for root in document["scenes"][document.get("scene", 0)]["nodes"]:
        visit(root, identity)
    # glTF uses Y up; this exporter converts Blender Z up as (x, z, -y).
    converted = {"min": [lower[0], -upper[2], lower[1]], "max": [upper[0], -lower[2], upper[1]]}
    difference = max(abs(converted[side][axis]-expected["bounds_metres"][side][axis])
                     for side in ("min", "max") for axis in range(3))
    assert difference <= .01, "Exported geometry exceeds one-centimetre bounds tolerance"
    assert len(mesh_references) == expected["mesh_objects"]
    assert len(set(mesh_references)) == expected["unique_mesh_datablocks"]
    assert sum(triangles) == expected["instanced_scene_triangles"]
    return {"schema": "merlin-glb-check/1", "file": path.name,
            "sha256": hashlib.sha256(payload).hexdigest(), "bytes": len(payload),
            "glb_version": version, "embedded_buffers": True,
            "mesh_nodes": len(mesh_references), "distinct_referenced_meshes": len(set(mesh_references)),
            "instantiated_triangles": sum(triangles),
            "bounds_in_blender_metres": converted, "max_bounds_difference_m": difference,
            "checks_passed": True, "scope": "Bounded structural and actual-position checks; no complete glTF validator or game-engine import was run."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path, nargs="?", default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    report = verify(args.directory / "Merlin_World_Forge.glb", json.loads((args.directory / "metrics.json").read_text()))
    (args.directory / "glb_validation.json").write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps(report, indent=2))
