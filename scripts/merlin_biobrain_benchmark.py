#!/usr/bin/env python3
"""Reproducible, local synthetic qualification; never opens Drive or a model."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import platform
import random
import statistics
import sys
import tempfile
import time
import tracemalloc
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from merlin.biobrain import BioBrain, FilmRoll, SparseAssociativeRecall, SyntheticEpisode, build_film_roll
from merlin.project_registry import MerlinRegistry


def encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()


def datasets(seed=20261205):
    rng = random.Random(seed)
    cases = {}
    for name, unique_count in (("repeated_json", 16), ("revised_json", 128)):
        records = []
        for i in range(128):
            j = i % unique_count
            body = {"fixture": "synthetic", "experiment": "water flow simulation",
                    "sequence": j, "temperature_c": 20 + j % 7,
                    "readings": [round((k + j) / 10, 2) for k in range(32)],
                    "repeated_description": "This is synthetic qualification data. " * 96}
            records.append(SyntheticEpisode(f"episode-{i:04d}", encoded(body),
                           ("water", "simulation", f"trial{j}"), f"Derived summary of synthetic trial {j}"))
        cases[name] = records
    cases["incompressible_control"] = [
        SyntheticEpisode(f"random-{i:04d}", rng.randbytes(8192), ("seeded", "random")) for i in range(64)]
    return cases


def independent_representation(episodes, *, compressed):
    """Same exact payloads and metadata, one indexed file-frame per episode.

    Count serialized index/envelope and payload bytes, not filesystem blocks.
    The baseline deliberately has no deduplication, and retains all summaries.
    """
    frames, chunks, offset = [], [], 0
    for episode in episodes:
        coded = zlib.compress(episode.payload, 6) if compressed else episode.payload
        codec = "zlib" if compressed and len(coded) < len(episode.payload) else "raw"
        chunk = coded if codec == "zlib" else episode.payload
        frames.append({"episode_id": episode.episode_id, "sha256": hashlib.sha256(episode.payload).hexdigest(),
                       "stored_sha256": hashlib.sha256(chunk).hexdigest(), "offset": offset,
                       "raw_bytes": len(episode.payload), "stored_bytes": len(chunk), "codec": codec,
                       "tags": list(episode.tags), "summary": episode.summary,
                       "summary_kind": "absent" if episode.summary is None else "lossy_derived"})
        chunks.append(chunk)
        offset += len(chunk)
    header = encoded({"schema": "synthetic-baseline/1", "frames": frames})
    return len(header).to_bytes(8, "big") + header + b"".join(chunks)


def percentile(values, percent):
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, max(0, int((len(ordered) - 1) * percent)))]


def benchmark_case(name, episodes, root):
    registry_root = root / name
    registry = MerlinRegistry(registry_root)
    brain = BioBrain(registry, working_set_bytes=16384)
    raw = independent_representation(episodes, compressed=False)
    independent = independent_representation(episodes, compressed=True)
    monolithic = zlib.compress(raw, 6)
    assert zlib.decompress(monolithic) == raw
    tracemalloc.start()
    start = time.perf_counter_ns()
    receipt = brain.consolidate(episodes, "0001")
    consolidation_ms = (time.perf_counter_ns() - start) / 1e6
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    ref = receipt["artifact_ref"]
    path = registry.blobs / ref["sha256"][:2] / ref["sha256"][2:]
    start = time.perf_counter_ns()
    roll = FilmRoll(path, expected_sha256=ref["sha256"])
    full_open_ms = (time.perf_counter_ns() - start) / 1e6
    by_id = {e.episode_id: e.payload for e in episodes}
    shuffled = list(by_id)
    random.Random(200).shuffle(shuffled)
    latencies = []
    for episode_id in shuffled:
        start = time.perf_counter_ns()
        result = roll.retrieve(episode_id)
        latencies.append((time.perf_counter_ns() - start) / 1e6)
        assert result == by_id[episode_id]
    start = time.perf_counter_ns()
    replay = list(brain.replay())
    replay_ms = (time.perf_counter_ns() - start) / 1e6
    assert replay == [(e.episode_id, e.payload) for e in episodes]
    reopened = BioBrain(MerlinRegistry(registry_root), working_set_bytes=16384)
    assert list(reopened.replay()) == replay
    pack = path.read_bytes()
    damaged = root / (name + "-corrupt.tmp")
    corrupt = bytearray(pack)
    corrupt[-1] ^= 1
    damaged.write_bytes(corrupt)
    rejected = False
    try:
        FilmRoll(damaged, expected_sha256=ref["sha256"])
    except ValueError:
        rejected = True
    finally:
        damaged.unlink()
    assert rejected
    inventory = registry.inventory("biobrain-qualification")["artifacts"]
    originals = sum(a["size_bytes"] for a in inventory if "/originals/" in a["logical_path"])
    sqlite_bytes = sum(p.stat().st_size for p in registry_root.glob("merlin.sqlite3*") if p.is_file())
    all_bytes = sum(p.stat().st_size for p in registry_root.rglob("*") if p.is_file())
    metrics = roll.metrics()
    return {
        "case": name, "fixture_episodes": len(episodes), "unique_payloads": metrics["unique_payloads"],
        "logical_payload_bytes": sum(len(e.payload) for e in episodes),
        "representations": {
            "raw_plus_complete_index_bytes": len(raw),
            "independent_compression_plus_complete_index_bytes": len(independent),
            "monolithic_zlib_entire_raw_representation_bytes": len(monolithic),
            "film_roll_complete_bytes": len(pack),
            "film_roll_index_and_envelope_bytes": metrics["index_and_envelope_bytes"],
            "film_roll_stored_frame_bytes": metrics["stored_frame_bytes"],
            "film_roll_vs_raw_total_ratio": len(pack) / len(raw),
            "film_roll_vs_independent_total_ratio": len(pack) / len(independent),
            "film_roll_vs_monolithic_total_ratio": len(pack) / len(monolithic),
        },
        "actual_persisted_storage": {
            "canonical_originals_retained_bytes": originals,
            "archive_bytes": len(pack), "sqlite_bytes": sqlite_bytes,
            "all_file_bytes": all_bytes,
            "accounting_reconciles": all_bytes == originals + len(pack) + sqlite_bytes,
            "filesystem_allocated_blocks_measured": False,
            "encryption_overhead_bytes": 0, "encryption_applied": False,
            "net_local_disk_saving_claimed": False,
        },
        "timing": {
            "consolidate_with_registry_ms": consolidation_ms,
            "peak_tracemalloc_python_bytes_during_consolidation": peak,
            "full_open_and_hash_ms": full_open_ms,
            "random_retrieval_p50_ms": statistics.median(latencies),
            "random_retrieval_p95_ms": percentile(latencies, .95),
            "full_replay_ms": replay_ms,
            "retrieval_observations": len(latencies),
            "cache_conditions": "local filesystem, warm OS cache; no cloud, no LRU for random-read measurement",
        },
        "io": {"full_open_verification_bytes": metrics["full_open_verification_bytes"],
               "random_reads_total_stored_frame_bytes": metrics["random_access_frame_bytes_read"],
               "monolithic_has_independently_decodable_frames": False,
               "monolithic_access_note": "Later byte ranges require sequential prefix decoding; a full-stream decode is not required for every range. Monolithic access latency was not benchmarked."},
        "checks": {"all_episodes_byte_exact": True, "reopen_and_replay_exact": True,
                   "corrupt_pack_rejected": rejected,
                   "working_set_within_budget": brain.status()["working_set_bytes"] <= 16384},
        "artifact_ref": ref,
    }


def recall_comparison(root):
    """Matched exact-label fixture queries; parameters fixed before results."""
    labels = ["water flow sensor", "heat temperature chamber", "light spectrum prism",
              "sound vibration membrane", "soil nutrient root", "motion speed wheel",
              "pressure valve pipe", "electric voltage circuit", "chemical reaction vessel",
              "magnet field compass", "gravity mass pendulum", "solar energy panel"]
    episodes = [SyntheticEpisode(f"topic-{i:02d}", f"synthetic original {label}".encode(),
                                  tuple(label.split()), f"Synthetic experiment on {label}")
                for i, label in enumerate(labels)]
    brain = BioBrain(MerlinRegistry(root / "recall-comparison"))
    brain.consolidate(episodes, "0001")
    sparse = SparseAssociativeRecall(seed=17)
    for episode in episodes:
        sparse.add(episode.episode_id, " ".join([*episode.tags, episode.summary or ""]))
    observations = []
    for i, label in enumerate(labels):
        query = label.split()[1]
        expected = f"topic-{i:02d}"
        lexical = brain.recall(query, limit=1)
        projected = sparse.recall(query, limit=1)
        observations.append({"query": query, "expected": expected,
                             "lexical_top1": lexical[0]["episode_id"] if lexical else None,
                             "sparse_top1": projected[0]["episode_id"] if projected else None})
    baseline_correct = sum(row["lexical_top1"] == row["expected"] for row in observations)
    sparse_correct = sum(row["sparse_top1"] == row["expected"] for row in observations)
    return {"scope": "optional algorithmic motif, not a connectome simulation",
            "motif_references": ["https://doi.org/10.1126/science.aam9868",
                                 "https://doi.org/10.1371/journal.pcbi.1004683"],
            "projection_seed": 17, "input_bins": 64, "expanded_units": 256,
            "fan_in": 6, "active_units": 12, "queries": len(observations),
            "lexical_top1_correct": baseline_correct, "sparse_top1_correct": sparse_correct,
            "default_remains_lexical": True,
            "decision": "no general quality gain established; retain as opt-in experiment",
            "observations": observations,
            "limits": "Small synthetic exact-label queries; not semantic recall, unseen workloads, ant navigation, or full fly wiring."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Write a JSON report (outside the source tree preferred)")
    parser.add_argument("--state-dir", type=Path, help="Keep generated synthetic registry artifacts in a NEW directory")
    args = parser.parse_args()
    if args.state_dir and args.state_dir.exists():
        parser.error("--state-dir must be a new directory to keep each benchmark isolated")
    temporary = None
    if args.state_dir:
        root = args.state_dir
        root.mkdir(parents=True)
    else:
        temporary = tempfile.TemporaryDirectory(prefix="merlin-biobrain-")
        root = Path(temporary.name)
    try:
        report = {
            "schema": "merlin-biobrain-benchmark/1", "scope": "local synthetic qualification only",
            "seed": 20261205, "python": platform.python_version(), "platform": platform.platform(),
            "zlib_version": zlib.ZLIB_VERSION, "production_deployment": False,
            "drive_roundtrip_tested": False, "titan_protection_tested": False,
            "llm_inference_tested": False, "biological_fidelity_claimed": False,
            "method": "Matched exact episodes and metadata; serialized representation bytes include all indexes; canonical originals retained and accounted separately.",
            "acceptance": {"byte_exact_recovery": "all episodes", "corrupt_pack": "must reject",
                           "working_set": "must remain <=16384 bytes",
                           "storage": "report advantages and regressions versus every baseline; no blanket compression win"},
            "cases": [benchmark_case(name, episodes, root) for name, episodes in datasets().items()],
            "sparse_recall_experiment": recall_comparison(root),
            "limits": ["Small deterministic fixtures are not a model-weight or real-workload benchmark.",
                       "Monolithic compression can be substantially smaller but lacks independent frame access.",
                       "No authenticated/encrypted envelope, network behavior, or 4-TB-scale performance measured.",
                       "Timings are one local run with warm filesystem cache, not latency guarantees.",
                       "Originals and archive coexist; deduplication in archive is not net local disk reclamation."]}
        text = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(text)
        else:
            print(text)
        return 0
    finally:
        if temporary is not None:
            temporary.cleanup()


if __name__ == "__main__":
    raise SystemExit(main())
