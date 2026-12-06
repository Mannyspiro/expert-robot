"""MIT. Build a small read-only evidence projection; never runs an experiment or network."""
import hashlib
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def require(value, message):
    if not value:
        raise ValueError(message)


def mean(values):
    return sum(values) / len(values) if values else None


def snapshot(path):
    return {"path": "../" + str(path.relative_to(BASE)), "bytes": path.stat().st_size, "sha256": digest(path)}


def row_summary(row):
    keys = ["readySeconds", "readyTicks", "depletedTicks", "hotTicks", "highFatigueTicks",
            "projectCompletedTick", "checkpointMatch", "invariantsPassed"]
    return {key: row[key] for key in keys}


def pair_rows(rows, scenarios, split, policy_id, candidate_label, horizon):
    pairs = []
    for scenario in scenarios:
        def one(identity):
            values = [r for r in rows if r["split"] == split and r["scenarioId"] == scenario["id"] and r["policyId"] == identity]
            require(len(values) == 1, f"Expected one exact {split}/{scenario['id']}/{identity} row")
            return values[0]
        baseline, candidate = one("baseline"), one(policy_id)
        for row in [baseline, candidate]:
            require(row["source"] == "simulation" and row["status"] == "completed", "Unsupported row evidence")
            require(math.isfinite(row["readySeconds"]) and 0 <= row["readySeconds"] <= horizon, "Readiness outside horizon")
        pairs.append({"id": f"{split}/{scenario['id']}/{policy_id}", "scenarioId": scenario["id"],
                      "split": split, "candidateLabel": candidate_label,
                      "initial": scenario.get("initial", {k:v for k,v in scenario.items() if k != "id"}),
                      "sunlightInterruption": scenario.get("sunlightInterruption"),
                      "baseline": row_summary(baseline), "candidate": row_summary(candidate)})
    return pairs


def experiment(version):
    directory = BASE / ("improvement" if version == 1 else "improvement_v2")
    prereg = directory / ("run/preregistration.json" if version == 1 else "PREREGISTRATION.json")
    declaration = read(prereg)
    plan = declaration["plan"] if version == 1 else declaration
    horizon = (plan["horizonTicks"] * plan["dtSeconds"] if version == 1 else
               plan["budget"]["horizonTicks"] * plan["budget"]["dtSeconds"])
    paths = [prereg]
    if version == 2:
        paths.append(directory / "DESIGN_REVIEW.json")
    result_path, verification_path, review_path = [directory / name for name in
        ["run/results.json", "VERIFICATION.json", "INDEPENDENT_REVIEW.json"]]
    item = {"id": f"v{version}", "title": "Original fixed-gain trial" if version == 1 else "Separate deficit-recovery trial",
            "status": "pending", "horizonSeconds": horizon,
            "metric": "Ready time: energy ≥20% capacity, toy temperature ≤38.4 °C, fatigue ≤0.55.",
            "gateText": "Mean gain ≥5 seconds, with no paired readiness, safety, project or checkpoint regression." if version == 1 else
                        "Mean gain ≥max(1 second, 10% of baseline unready time), with every per-case gate. Deficit <1 second is not assessable.",
            "gateIsEditable": False, "comparison": None, "verdict": None, "pairs": [], "development": [],
            "frozenPolicy": None, "resources": None,
            "note": "Awaiting complete results plus final verification and independent review; no final outcome is claimed.",
            "sources": []}
    if not all(p.is_file() for p in [result_path, verification_path, review_path]):
        item["sources"] = [snapshot(p) for p in paths if p.is_file()]
        return item
    result, verification, review = read(result_path), read(verification_path), read(review_path)
    require(result.get("complete") is True, "Final receipt cannot qualify incomplete results")
    paths += [result_path, verification_path, review_path, directory / "experiment.mjs", BASE / "core/world.mjs"]
    identity = result["identity"]
    source_key = "sourceSha256" if version == 1 else "engineSha256"
    require(identity[source_key] == digest(directory / "experiment.mjs"), "Experiment source pin changed")
    require(identity["coreSha256"] == digest(BASE / "core/world.mjs"), "Core source pin changed")
    if version == 2:
        require(identity["preregistrationSha256"] == digest(prereg), "Preregistration changed")
        require(identity["designReviewSha256"] == digest(directory / "DESIGN_REVIEW.json"), "Design review changed")
        for path, key in [(directory / "preregister.mjs", "constructionSourceSha256"),
                          (BASE / "improvement/experiment.mjs", "reusedV1HelperSha256"),
                          (BASE / "improvement/run/results.json", "priorEvidenceSha256")]:
            require(identity[key] == digest(path), "Prior evidence or reused source changed")
            paths.append(path)
    for ref in verification.get("run_files", []):
        target = directory / ref["path"]
        require(target.stat().st_size == ref["bytes"] and digest(target) == ref["sha256"], "Receipt run-file binding changed")
    if "identity" in verification:
        require(verification["identity"] == identity, "Verification/results identity mismatch")
    frozen = result["frozenCandidate" if version == 1 else "frozen"]
    final_split = "heldout" if version == 1 else "final"
    final_scenarios = plan["heldout" if version == 1 else "final"]
    final_label = "Frozen baseline" if frozen["id"] == "baseline" else frozen["id"]
    pairs = pair_rows(result["rows"], final_scenarios, final_split, "frozen", final_label, horizon)
    baseline_mean = mean([p["baseline"]["readySeconds"] for p in pairs])
    candidate_mean = mean([p["candidate"]["readySeconds"] for p in pairs])
    verdict = result["verdict"]
    require(verdict.get("productionPromoted") is False, "Unexpected promotion evidence")
    require(verdict["meanGainSeconds"] is None or math.isclose(candidate_mean-baseline_mean, verdict["meanGainSeconds"], abs_tol=1e-8), "Recorded gain disagrees with actual pairs")
    if version == 1:
        required = verification["experiment"]["minimum_required_gain_seconds"]
        require(required == plan["minimumMeanGainSeconds"], "Original gain gate changed")
        require(math.isclose(baseline_mean, verification["experiment"]["heldout_mean_baseline_seconds"], abs_tol=1e-8), "Baseline mean changed")
        development = [{"id":identity, "readyMeanSeconds": mean([r["readySeconds"] for r in result["rows"] if r["split"] == "search" and r["policyId"] == identity])} for identity in ["baseline", frozen["id"]]]
        pairs += pair_rows(result["rows"], plan["search"], "search", frozen["id"], frozen["id"], horizon)
        note = "Original rejection preserved. The fixed five-second gate exceeded the held-out baseline’s remaining readiness headroom. Generation two added no gain."
        freeze_count = result["frozenAfterEvaluationCount"]
    else:
        required = verdict["requiredMeanGainSeconds"]
        development = []
        for policy in [{"id":"baseline"}] + plan["candidates"]:
            found = [r for r in result["rows"] if r["split"] == "development" and r["policyId"] == policy["id"]]
            require(len(found) == len(plan["development"]), "Incomplete development rows")
            development.append({"id":policy["id"], "readyMeanSeconds":mean([r["readySeconds"] for r in found])})
            if policy["id"] != "baseline":
                pairs += pair_rows(result["rows"], plan["development"], "development", policy["id"], policy["id"], horizon)
        saturated = all(math.isclose(p["readyMeanSeconds"], horizon, abs_tol=1e-8) for p in development)
        note = ("Development saturated: all 12 baseline/candidate evaluations reached 600/600 ready seconds. There was no learning signal, so baseline was frozen. Final cases compare baseline with frozen baseline; alternatives were not tested on final cases." if saturated and frozen["id"] == "baseline" else
                "The declared policy was frozen after development and before final cases. The recorded verdict is retained without retuning.")
        freeze_count = result["frozenAtEvaluationCount"]
    invocations = result["invocations"]
    run_files = sorted((directory / "run").glob("*.json"))
    resources = {"wallSeconds":sum(i["wallSeconds"] for i in invocations),
        "cpuSeconds":sum(i["userCpuSeconds"]+i["systemCpuSeconds"] for i in invocations),
        "processPeakRssBytes":max(i["processPeakRssBytes"] for i in invocations),
        "retainedRunJsonBytes":sum(p.stat().st_size for p in run_files),
        "observedCompletedTicks":result["observedCompletedTicks"],
        "reservedTicks":result["ledger"]["reservedTicks"],
        "externalApiCalls":sum(i["externalApiCalls"] for i in invocations),
        "measuredLocalEnergyJ":None, "measuredTotalCostUsd":None,
        "scope":verification["resources"]["measurement_scope"] + " Retained size counts run/*.json only. This viewer and test/review work are separate."}
    for projected, recorded in [("wallSeconds","wall_seconds"),("cpuSeconds","cpu_seconds"),("processPeakRssBytes","process_peak_rss_bytes")]:
        require(math.isclose(resources[projected], verification["resources"][recorded], abs_tol=1e-8), "Resource receipt disagreement")
    output_key = "listed_run_output_bytes" if version == 1 else "retained_run_output_bytes"
    require(resources["retainedRunJsonBytes"] == verification["budget"][output_key], "Retained output size changed")
    require(all(i["measuredLocalEnergyJ"] is None and i["measuredTotalCostUsd"] is None for i in invocations), "Review newly measured energy/cost before changing this display")
    item.update(status="accepted_offline" if verdict["passed"] else "not_assessable" if verdict.get("assessable") is False else "rejected",
        note=note, verdict=verdict, frozenPolicy=frozen, frozenAfterEvaluations=freeze_count,
        evaluationCount=len(result["rows"]), finalSplit=final_split, finalCandidateLabel=final_label,
        comparison={"baselineMeanSeconds":baseline_mean,"candidateMeanSeconds":candidate_mean,
                    "gainSeconds":verdict["meanGainSeconds"],"requiredMeanGainSeconds":required,
                    "baselineHeadroomSeconds":horizon-baseline_mean},
        pairs=pairs, development=development, resources=resources,
        verificationResult=verification.get("result", verification.get("status", "Recorded receipt")),
        independentReview=review.get("result", review.get("status", "Recorded independent receipt")),
        sources=[snapshot(p) for p in paths])
    return item


def build():
    return {"schema":"merlin-research-log/1", "source":"synthetic_simulation_evidence", "readOnly":True,
            "scope":"Bounded parameter adaptation in one synthetic world. No frontier-model training, physical validation, source self-rewrite or production promotion.",
            "provenance":"Deterministic projection of exact local receipts/results; no experiment, model, network request or job is executed by generation or display.",
            "experiments":[experiment(1), experiment(2)]}


if __name__ == "__main__":
    data=build()
    output="/* MIT. Generated by build_data.py from exact local evidence; do not hand-edit. */\nexport const researchLog="+json.dumps(data,ensure_ascii=False,separators=(",",":"),allow_nan=False)+";\n"
    (HERE/"data.mjs").write_text(output)
    print(json.dumps({"experiments":[{"id":x["id"],"status":x["status"]} for x in data["experiments"]],"bytes":len(output.encode()),"sha256":hashlib.sha256(output.encode()).hexdigest()}))
