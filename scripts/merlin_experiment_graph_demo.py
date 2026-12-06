#!/usr/bin/env python3
"""Measure a tiny durable propose/check/save experiment against direct execution.

All handlers are ordinary deterministic Python functions. There are no LLM calls,
models, downloads, network operations, paid runners or hidden background workers.
The deliberate proposal errors are a fault-injection fixture, not an AI score.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import platform
import sys
import tempfile
import time
import tracemalloc

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from merlin.experiment_graph import Budget, CallLimits, ExperimentGraph, Node, StepResult
from merlin.project_registry import MerlinRegistry


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def fixture():
    return {"fixture": "synthetic addition with four deliberate proposal faults",
            "tasks": [{"id": f"sum-{i:02d}", "a": i + 2, "b": 3 * i + 1} for i in range(16)]}


def propose(data):
    return {"results": [{"id": task["id"], "sum": task["a"] + task["b"] + (1 if i % 4 == 0 else 0)}
                        for i, task in enumerate(data["tasks"])], "fixture_faults_injected": 4}


def check(data, proposal):
    correct = [{"id": task["id"], "sum": task["a"] + task["b"]} for task in data["tasks"]]
    proposed = {row["id"]: row["sum"] for row in proposal["results"]}
    return {"results": correct,
            "errors_corrected": sum(proposed.get(row["id"]) != row["sum"] for row in correct),
            "verification": "integer_addition_recomputed_for_every_fixture"}


def synthesize(checked):
    return {"results": checked["results"], "errors_corrected": checked["errors_corrected"],
            "scope": "synthetic integer additions only"}


def validator(dispatch, output):
    expected = [{"id": task["id"], "sum": task["a"] + task["b"]} for task in dispatch.input["tasks"]]
    proposal = dispatch.dependencies["propose"]["payload"]
    proposed = {row["id"]: row["sum"] for row in proposal["results"]}
    corrections = sum(proposed.get(row["id"]) != row["sum"] for row in expected)
    return output.get("results") == expected and output.get("errors_corrected") == corrections


def handler(dispatch):
    if dispatch.node.role == "proposer":
        output, evidence = propose(dispatch.input), "proposal"
    elif dispatch.node.role == "verifier":
        output, evidence = check(dispatch.input, dispatch.dependencies["propose"]["payload"]), "observation"
    elif dispatch.node.role == "synthesis":
        output, evidence = synthesize(dispatch.dependencies["check"]["payload"]), "observation"
    else:
        raise ValueError("this small demo has no challenger stage")
    return StepResult(output, tokens_used=0, cost_microusd=0, evidence_kind=evidence)


def measure(operation):
    tracemalloc.start()
    wall, cpu = time.perf_counter_ns(), time.process_time_ns()
    result = operation()
    cpu_ms, wall_ms = (time.process_time_ns() - cpu) / 1e6, (time.perf_counter_ns() - wall) / 1e6
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return result, {"wall_ms": wall_ms, "process_cpu_ms": cpu_ms, "peak_python_allocated_bytes": peak}


def file_bytes(root):
    return sum(path.stat().st_size for path in root.rglob("*") if path.is_file())


def run_demo(root):
    data = fixture()
    root.mkdir(parents=True, exist_ok=False)
    direct_dir = root / "direct"
    direct_dir.mkdir()
    def direct():
        result = synthesize(check(data, propose(data)))
        (direct_dir / "result.json").write_bytes(canonical(result))
        return result
    direct_result, direct_metrics = measure(direct)
    direct_metrics["stored_file_bytes"] = file_bytes(direct_dir)
    graph_dir = root / "durable"
    def durable():
        registry = MerlinRegistry(graph_dir)
        graph = ExperimentGraph(registry, verifier=validator)
        run_id = graph.create("synthetic-addition-demo", (
            Node("propose", "proposer"), Node("check", "verifier", ("propose",)), Node("save", "synthesis", ("check",))),
            data, content_class="synthetic",
            budget=Budget(elapsed_seconds=60, tokens=0, result_bytes=20000, cost_microusd=0),
            limits=CallLimits(timeout_seconds=5, token_ceiling=0, result_byte_ceiling=4096, cost_ceiling_microusd=0))
        receipts, stages = [], []
        for _ in range(3):
            # Reconstruct the controller between every stage. State comes from
            # the existing registry/outbox, not an in-memory call chain.
            graph = ExperimentGraph(MerlinRegistry(graph_dir), verifier=validator)
            started = time.perf_counter_ns()
            receipt = graph.execute_next(run_id, handler)
            if receipt is None:
                raise RuntimeError("synthetic stage did not complete")
            receipts.append(receipt)
            stages.append({"evidence_class": receipt["evidence_class"],
                           "wall_ms": (time.perf_counter_ns() - started) / 1e6})
        checkpoint = graph.checkpoint(run_id)
        if checkpoint["status"] != "completed":
            raise RuntimeError("synthetic graph did not complete")
        final = json.loads(registry.read_artifact_ref(receipts[-1]["artifact_ref"])["content"])["payload"]
        return final, checkpoint, stages
    (graph_result, checkpoint, stages), graph_metrics = measure(durable)
    graph_metrics["stored_file_bytes"] = file_bytes(graph_dir)
    graph_metrics["stage_wall_ms"] = stages
    assert graph_result == direct_result
    expected = {task["id"]: task["a"] + task["b"] for task in data["tasks"]}
    correct = lambda output: sum(expected.get(row["id"]) == row["sum"] for row in output["results"])
    return {
        "schema": "merlin-experiment-graph-demo/1", "scope": "deterministic local synthetic qualification",
        "python": platform.python_version(), "fixture_sha256": hashlib.sha256(canonical(data)).hexdigest(),
        "fixture_count": len(data["tasks"]), "proposal_faults_injected": 4,
        "proposal_only_correct": correct(propose(data)), "direct_checked_correct": correct(direct_result),
        "durable_graph_correct": correct(graph_result), "matched_final_payloads": True,
        "model_calls": 0, "llm_quality_measured": False, "provider_api_cost_microusd": 0,
        "infrastructure_cost_measured": False,
        "direct_propose_check_save": direct_metrics, "durable_propose_check_save": graph_metrics,
        "measured_durability_overhead": {
            "wall_ms": graph_metrics["wall_ms"] - direct_metrics["wall_ms"],
            "process_cpu_ms": graph_metrics["process_cpu_ms"] - direct_metrics["process_cpu_ms"],
            "stored_file_bytes": graph_metrics["stored_file_bytes"] - direct_metrics["stored_file_bytes"]},
        "checkpoint": checkpoint,
        "interpretation": "The same deterministic checking repairs four injected faults in both modes. The graph adds durable restart, fencing and accounting; this run establishes no accuracy advantage from extra model calls.",
        "limits": ["Small fixture and one local timing run, not production capacity or LLM accuracy.",
                   "Python allocation peak excludes native allocations and does not measure full process RSS.",
                   "The durable variant retains definitions, intermediate evidence and SQLite metadata; the direct baseline retains only its final output.",
                   "Handlers must enforce request deadlines; the graph rejects late results but does not forcibly preempt arbitrary Python.",
                   "No live Drive transfer, protected content, model download, or automatic background execution was tested."],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-dir", type=Path, help="New directory in which to retain the synthetic checkpoints")
    parser.add_argument("--output", type=Path, help="JSON report output")
    args = parser.parse_args()
    temporary = None
    if args.state_dir is None:
        temporary = tempfile.TemporaryDirectory(prefix="merlin-experiment-")
        state = Path(temporary.name) / "run"
    else:
        state = args.state_dir
    try:
        if state.exists():
            parser.error("--state-dir must name a new directory")
        report = run_demo(state)
        output = json.dumps(report, indent=2) + "\n"
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(output)
        else:
            print(output)
    finally:
        if temporary:
            temporary.cleanup()


if __name__ == "__main__":
    main()
