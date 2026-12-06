#!/usr/bin/env python3
"""Compare an exact float32 terrain fixture with a bounded-error uint16 derivative.

Original procedural data only. No model, network, device, or third-party package.
This is an established quantization technique with explicit units and error, not
a new codec or a claim of lossless compression. The exact master is retained.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import platform
import random
import struct
import time
import zlib


def encode_u16(values, lower, upper):
    if not (math.isfinite(lower) and math.isfinite(upper) and upper > lower):
        raise ValueError("finite increasing bounds required")
    if not values or any(not math.isfinite(v) or not lower <= v <= upper for v in values):
        raise ValueError("every finite height must lie within the declared bounds")
    quantum = (upper - lower) / 65535
    quantized = [round((value - lower) / quantum) for value in values]
    return struct.pack('<' + 'H' * len(quantized), *quantized), quantum


def decode_u16(data, lower, upper, count):
    if type(count) is not int or count < 1 or len(data) != 2 * count:
        raise ValueError("exact sample count and two bytes per sample required")
    if not (math.isfinite(lower) and math.isfinite(upper) and upper > lower):
        raise ValueError("finite increasing bounds required")
    quantum = (upper - lower) / 65535
    return [lower + value * quantum for value in struct.unpack('<' + 'H' * count, data)]


def reference_checks():
    cases = [([0.0, 256.0], 0.0, 256.0),
             ([-10.0, -5.0, 0.0, 10.0], -10.0, 10.0),
             ([0.5, 1.5, 2.5], 0.0, 3.0)]
    for values, lower, upper in cases:
        packed, quantum = encode_u16(values, lower, upper)
        restored = decode_u16(packed, lower, upper, len(values))
        assert max(abs(a-b) for a, b in zip(values, restored)) <= quantum / 2 + 1e-12
    for values, lower, upper in [([1.0], 0, 0), ([math.nan], 0, 1),
                                  ([2.0], 0, 1), ([], 0, 1)]:
        try:
            encode_u16(values, lower, upper)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid quantization input accepted")
    try:
        decode_u16(b'\0', 0, 1, 1)
    except ValueError:
        pass
    else:
        raise AssertionError("truncated sample accepted")
    return {"reference_cases": 3, "invalid_inputs_rejected": 5}


def run(destination):
    destination.mkdir(parents=True, exist_ok=False)
    checks = reference_checks()
    seed, width, height = 42, 256, 256
    generator = random.Random(seed)
    source = []
    for y in range(height):
        for x in range(width):
            # A smooth artificial landform with small seeded variation. This is
            # procedural geometry, not a physical erosion simulation.
            source.append(120 + 45 * math.sin(x / 31) * math.cos(y / 43)
                          + 25 * math.sin((x + y) / 79) + generator.uniform(-0.1, 0.1))
    master = struct.pack('<' + 'f' * len(source), *source)
    values = list(struct.unpack('<' + 'f' * len(source), master))
    lower, upper, allowed_error = 0.0, 256.0, 0.01
    wall, cpu = time.perf_counter_ns(), time.process_time_ns()
    packed, quantum = encode_u16(values, lower, upper)
    encoded_ms = (time.perf_counter_ns()-wall)/1e6
    encoded_cpu_ms = (time.process_time_ns()-cpu)/1e6
    wall = time.perf_counter_ns()
    restored = decode_u16(packed, lower, upper, len(values))
    decoded_ms = (time.perf_counter_ns()-wall)/1e6
    errors = [abs(a-b) for a, b in zip(values, restored)]
    maximum = max(errors)
    bound = quantum / 2
    assert maximum <= bound + 1e-12
    assert maximum <= allowed_error
    metadata = {
        "schema": "merlin-derived-heightfield/1", "dtype": "uint16_le",
        "shape": [height, width], "units": "metres", "seed": seed,
        "value_offset": lower, "value_quantum": quantum,
        "source_dtype": "float32_le", "source_sha256": hashlib.sha256(master).hexdigest(),
        "source_role": "exact_retained_master", "lossless": False,
        "declared_error_bound_m": bound, "observed_max_error_m": maximum,
        "scenario_allowed_error_m": allowed_error,
        "interpretation": "A display-terrain derivative. Do not substitute for engineering/scientific source values without an explicit error budget."
    }
    metadata_bytes = (json.dumps(metadata, sort_keys=True, indent=2) + '\n').encode()
    artifacts = {
        "terrain_master.f32": master,
        "terrain_master.f32.zlib": zlib.compress(master, 9),
        "terrain_preview.u16": packed,
        "terrain_preview.u16.zlib": zlib.compress(packed, 9),
        "terrain_preview.json": metadata_bytes,
    }
    for name, data in artifacts.items():
        (destination/name).write_bytes(data)
    # Exact readback for each retained representation; the derivative has an
    # explicit numerical reconstruction bound instead of master-byte equality.
    assert zlib.decompress((destination/'terrain_master.f32.zlib').read_bytes()) == master
    assert zlib.decompress((destination/'terrain_preview.u16.zlib').read_bytes()) == packed
    records = [{"name": name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
               for name, data in artifacts.items()]
    report = {
        "schema": "merlin-heightfield-experiment/1", "python": platform.python_version(),
        "source": "original synthetic procedural heightfield", "samples": len(values),
        "checks": checks, "seed": seed, "units": "metres",
        "exact_master_retained": True, "lossy_derivative": True,
        "source_range_m": [min(values), max(values)],
        "error_bound_m": bound, "observed_max_error_m": maximum,
        "rmse_m": math.sqrt(sum(e*e for e in errors)/len(errors)),
        "scenario_allowed_error_m": allowed_error,
        "accepted_for_this_scenario": maximum <= allowed_error,
        "master_raw_bytes": len(master), "master_compressed_bytes": len(artifacts['terrain_master.f32.zlib']),
        "derivative_raw_bytes_with_metadata": len(packed)+len(metadata_bytes),
        "derivative_compressed_bytes_with_metadata": len(artifacts['terrain_preview.u16.zlib'])+len(metadata_bytes),
        "all_retained_representation_bytes": sum(len(x) for x in artifacts.values()),
        "encode_wall_ms": encoded_ms, "encode_process_cpu_ms": encoded_cpu_ms,
        "decode_wall_ms": decoded_ms, "peak_process_memory_bytes": None,
        "measurements": "One local run on this exact synthetic fixture; no general performance claim.",
        "artifacts": records,
        "limits": ["Quantization is lossy; exact master remains separately retained.",
                   "The 1 cm error allowance is a declared display-terrain scenario, not a universal tolerance.",
                   "Retaining all comparison variants increases current storage; no net reclamation is claimed.",
                   "Glyphs and xenomaths are not responsible for these savings; the representation is ordinary bounded quantization.",
                   "Synthetic landform generation is not physical erosion or hardware simulation."]
    }
    (destination/'REPORT.json').write_text(json.dumps(report, indent=2)+'\n')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True, help='New directory for this synthetic experiment')
    result = run(parser.parse_args().output_dir)
    print(json.dumps({key: result[key] for key in ['samples','checks','error_bound_m','observed_max_error_m',
          'master_raw_bytes','master_compressed_bytes','derivative_raw_bytes_with_metadata',
          'derivative_compressed_bytes_with_metadata','encode_wall_ms','decode_wall_ms']}))
