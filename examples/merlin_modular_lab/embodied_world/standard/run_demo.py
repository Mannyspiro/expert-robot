"""Measure one bounded synthetic handoff loop; no model or hardware execution."""
import json
from pathlib import Path
import platform
import tempfile
import time
import tracemalloc

from profile_handoff import Bundle, FencedWriter, Simulator, sha256, validate_evidence, validate_module

HERE = Path(__file__).resolve().parent


def write_json(name, value):
    data = (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")
    (HERE / name).write_bytes(data)
    return sha256(data)


def main():
    bundle = Bundle(HERE / "bundle")
    validate_module(json.loads((HERE / "storage_node_module.json").read_text()))
    wall_start, cpu_start = time.perf_counter(), time.process_time()
    tracemalloc.start()
    with tempfile.TemporaryDirectory(prefix="demo-run-", dir=HERE) as temporary:
        runtime = Path(temporary) / "runtime"
        sim = Simulator(runtime, bundle, session_id="profile-demo-v1")
        notes = {"claim_id": "synthetic-task-1", "notes": ["Keep exact source identity", "Separate proposal from checked result"]}
        sim.write_state(sim.acquire(), "research-note", notes)
        stale = sim.acquire()
        trace, initially_empty = [], {}
        for target, operation in [("builder", "to-builder"), ("verifier", "to-verifier"), ("researcher", "to-researcher")]:
            handoff = sim.begin_handoff(sim.acquire(), target, operation)
            trace.append({"operation": operation, "phase": handoff["phase"], "generation": handoff["generation"]})
            for _ in range(3):
                sim = Simulator(runtime, bundle, session_id="profile-demo-v1")
                handoff = sim.advance_handoff(operation, handoff["generation"])
                trace.append({"operation": operation, "phase": handoff["phase"], "generation": handoff["generation"]})
            if target == "builder":
                initially_empty[target] = sim.read_state(sim.acquire()) == {}
                sim.write_state(sim.acquire(), "assembly-plan", {"scope": "synthetic planning only",
                                "stages": ["survey", "foundation", "frame", "panel", "verify"]})
            elif target == "verifier":
                initially_empty[target] = sim.read_state(sim.acquire()) == {}
                sim.write_state(sim.acquire(), "verification-note", {"checked_shared_fixture_sha256": bundle.base["sha256"],
                                "scope": "software integrity only; no hardware or model inference"})
        restored = sim.read_state(sim.acquire()) == notes
        stale_rejected = False
        try:
            sim.write_state(stale, "stale-writer-attempt", {"invalid": True})
        except FencedWriter:
            stale_rejected = True
        control = sim.status()
        assert restored and stale_rejected and all(initially_empty.values())
        assert len(control["handoff_receipts"]) == 3 and control["generation"] == 4
        runtime_files = [{"path": str(path.relative_to(runtime)), "size_bytes": path.stat().st_size,
                          "sha256": sha256(path.read_bytes())}
                         for path in sorted(runtime.rglob("*")) if path.is_file()]
        runtime_bytes = sim.stored_bytes()
        bundle_bytes = sum(path.stat().st_size for path in bundle.root.rglob("*") if path.is_file())
        summary = {
            "schema": "merlin-profile-demo-result/0.1", "source": "local_profile_simulation",
            "content_class": "synthetic", "session_id": "profile-demo-v1",
            "source_sha256": sha256((HERE / "profile_handoff.py").read_bytes()),
            "bundle_sha256": bundle.sha256, "shared_fixture": bundle.base,
            "profiles": list(bundle.manifests), "active_profile": control["active_profile"],
            "generation": control["generation"], "completed_handoffs": len(control["handoff_receipts"]),
            "committed_profile_writes": len(control["write_receipts"]),
            "restored_research_state_equals_original": restored, "stale_writer_rejected": stale_rejected,
            "target_state_initially_empty": initially_empty, "transition_trace": trace,
            "runtime_files": runtime_files, "runtime_persisted_bytes": runtime_bytes,
            "immutable_bundle_bytes": bundle_bytes, "total_reference_data_bytes": runtime_bytes + bundle_bytes,
            "physical_tests_run": 0, "model_calls": 0, "production_instances_started": 0,
        }
        wall_ms = (time.perf_counter() - wall_start) * 1000
        cpu_ms = (time.process_time() - cpu_start) * 1000
        peak_python = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    summary_hash = write_json("demo_state.json", summary)
    evidence = {
        "schema": "merlin-profile-evidence/0.1", "claim_id": "three-profile-resume",
        "scope": "profile_simulation", "kind": "simulation", "outcome": "passed",
        "artifact_sha256": summary_hash,
        "method": f"Python {platform.python_version()}, {platform.system()}; one local synthetic loop across 3 profiles with reopen between each stage. Wall/CPU include initialization, fsync writes, hash readback and result inspection, with tracemalloc enabled; excludes final report writes and temporary-directory cleanup. Peak memory is traced Python allocations, not RSS/GPU/model memory. One sample; no hardware or LLM performance comparison.",
        "actual_costs": {"wall_ms": wall_ms, "cpu_ms": cpu_ms, "peak_python_bytes": peak_python,
                         "stored_bytes": runtime_bytes + bundle_bytes, "host_energy_joules": None, "financial_cost": None},
        "benefits": [
            {"claim": "Completed handoffs with exact readback and stage resume", "basis": "measured", "value": 3, "unit": "handoffs"},
            {"claim": "Research state survives a round trip without being copied into the other profiles", "basis": "measured", "value": 1, "unit": "round_trips"},
            {"claim": "One fixture copy versus three avoids two identical payload copies; metadata is counted separately and exceeds this tiny payload saving", "basis": "derived_from_fixture", "value": 2 * bundle.base["size_bytes"], "unit": "logical_bytes"},
            {"claim": "Higher task quality or lower live model RAM with specialized profiles", "basis": "hypothesis", "value": None, "unit": "unmeasured"},
        ],
        "qualification": {"status": "unqualified", "assessor": None, "scheme": None, "receipt_sha256": None},
    }
    validate_evidence(evidence)
    write_json("demo_evidence.json", evidence)
    print(json.dumps({"result": "passed_local_reference_simulation", "summary_sha256": summary_hash,
                      "actual_costs": evidence["actual_costs"], "shared_fixture_bytes": bundle.base["size_bytes"],
                      "runtime_bytes": runtime_bytes, "bundle_bytes": bundle_bytes}, indent=2))


if __name__ == "__main__":
    main()
