#!/usr/bin/env python3
"""Validate and rank a proposed capability tree without enabling any capability.

Reuses Merlin's canonical graph validator. Scores are explicit editorial
preferences and estimated costs, not benchmark measurements or an objective best.
"""
from __future__ import annotations

import argparse
from collections import Counter
import copy
import hashlib
import heapq
import json
from pathlib import Path
import sys

def find_repo():
    here = Path(__file__).resolve().parent
    for ancestor in (here, *here.parents):
        if (ancestor / "python/merlin/capability_registry.py").is_file():
            return ancestor
    # Intermediate-authoring layout only; published scripts find their repo
    # through the ancestor walk above and require no hard-coded machine path.
    for ancestor in (here, *here.parents):
        sibling = ancestor / "expert-robot"
        if (sibling / "python/merlin/capability_registry.py").is_file():
            return sibling
    raise RuntimeError("run within a Merlin repository containing its canonical capability validator")


REPO = find_repo()
sys.path.insert(0, str(REPO / "python"))
from merlin.capability_registry import validate_graph

STAGES = {"available_now", "trial_candidate", "planned"}
WEIGHTS = {"goal_fit": 10, "reuse": 8, "current_demand": 6, "testability": 4,
           "reversibility": 3, "footprint": -7, "implementation_effort": -5,
           "maintenance": -4, "uncertainty": -3}


def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()


def validate(catalog, *, complete=True):
    rows, domains, families = catalog["capabilities"], catalog["domains"], catalog["source_families"]
    domain_map = {d["id"]: d for d in domains}
    if len(domains) != 20 or len(domain_map) != 20:
        raise ValueError("exactly 20 unique domains required")
    if complete and len(rows) != 1000:
        raise ValueError("complete catalog must contain exactly 1,000 capabilities")
    by_id, semantics, titles, acceptances = {}, set(), set(), set()
    for row in rows:
        ident = row["id"]
        if ident in by_id:
            raise ValueError("duplicate capability ID: " + ident)
        by_id[ident] = row
        parts = ident.split(".")
        if len(parts) != 3 or parts[0] not in domain_map:
            raise ValueError("ID must contain a known domain, cluster and leaf")
        if parts[1] not in {c["id"] for c in domain_map[parts[0]]["clusters"]}:
            raise ValueError("unknown cluster: " + ident)
        semantic = row["semantic_key"]
        title = " ".join(row["title"].casefold().split())
        if semantic in semantics or title in titles:
            raise ValueError("duplicate semantic outcome or title: " + ident)
        semantics.add(semantic)
        titles.add(title)
        if row["maturity"]["stage"] not in STAGES:
            raise ValueError("invalid capability maturity")
        if row["maturity"]["stage"] == "available_now" and not row["maturity"]["evidence"]:
            raise ValueError("available_now requires scoped implementation evidence")
        if row["maturity"]["production_qualification"] is not False:
            raise ValueError("catalog leaves are not production qualified")
        if "no user host ownership or installation implied" not in row["maturity"]["availability_scope"]:
            raise ValueError("honest source-only availability scope required")
        if not row["acceptance"]["target"] or not row["adoption_trigger"]["condition"]:
            raise ValueError("concrete acceptance and adoption conditions required")
        if row["acceptance"]["target"] in acceptances:
            raise ValueError("duplicate acceptance target")
        acceptances.add(row["acceptance"]["target"])
        if row["acceptance"]["status"] != "proposed_target":
            raise ValueError("catalog acceptance targets must not masquerade as measured results")
        if row["resource_estimate"]["measured"] is not False:
            raise ValueError("resource estimates must remain explicitly unmeasured")
        if row["resource_estimate"]["hardware_assumption"] != "no_user_hardware_owned":
            raise ValueError("do not infer owned hardware")
        for metric in ("download_bytes", "peak_ram_bytes", "cpu_seconds", "gpu_seconds", "incremental_storage_bytes", "cost_usd"):
            if row["resource_estimate"][metric] is not None:
                raise ValueError("unknown actual resource metrics must remain null")
        if not row["source_family_ids"] or any(f not in families for f in row["source_family_ids"]):
            raise ValueError("unknown primary-source family")
        if (row["activation"]["enabled_by_catalog"] is not False
                or row["activation"]["production_enabled"] is not False):
            raise ValueError("the catalog must not activate capabilities")
        for name, weight in WEIGHTS.items():
            value = row["priority_inputs"][name]
            if type(value) is not int or not 0 <= value <= 5:
                raise ValueError("priority inputs must be explicit integers in 0..5")
        if len(row["depends_on"]) != len(set(row["depends_on"])) or ident in row["depends_on"]:
            raise ValueError("duplicate or self dependency")
    starter = {r["id"] for r in rows if r["activation"]["starter_candidate"]}
    if len(starter) > 12:
        raise ValueError("starter set must contain at most 12 capabilities")
    for ident in starter:
        if not set(by_id[ident]["depends_on"]) <= starter:
            raise ValueError("starter dependencies must fit inside its 12-item closure")
    if complete:
        counts = Counter(r["id"].split(".")[0] for r in rows)
        clusters = Counter(".".join(r["id"].split(".")[:2]) for r in rows)
        for domain in domains:
            if counts[domain["id"]] != 50 or len(domain["clusters"]) != 10:
                raise ValueError("each domain needs exactly 50 leaves in 10 clusters")
            if any(clusters[domain["id"] + "." + c["id"]] != 5 for c in domain["clusters"]):
                raise ValueError("each cluster needs exactly five distinct leaves")
    graph = {"nodes": [{"id": ident} for ident in by_id],
             "edges": [{"source": dependency, "target": row["id"], "relation": "prerequisite"}
                       for row in rows for dependency in row["depends_on"]]}
    result = validate_graph(graph, max_nodes=1000, max_edges=10000)
    if not result["valid"]:
        raise ValueError("canonical graph validation failed: " + json.dumps(result["errors"]))
    return result


def rank(catalog, *, complete=True):
    validation = validate(catalog, complete=complete)
    rows = copy.deepcopy(catalog["capabilities"])
    by_id = {row["id"]: row for row in rows}
    children = {ident: set() for ident in by_id}
    indegree = {}
    for row in rows:
        indegree[row["id"]] = len(row["depends_on"])
        for dependency in row["depends_on"]:
            children[dependency].add(row["id"])
    for row in rows:
        rating = row["priority_inputs"]
        value = sum(weight * rating[name] for name, weight in WEIGHTS.items())
        # A bounded enabling bonus rewards cross-domain reuse, not repeated
        # leaf duplication or an unbounded count of speculative dependents.
        enabled_domains = {child.split(".")[0] for child in children[row["id"]]}
        enable_bonus = min(15, 3 * len(enabled_domains))
        maturity_bonus = {"available_now": 20, "trial_candidate": 8, "planned": 0}[row["maturity"]["stage"]]
        starter_bonus = 30 if row["activation"]["starter_candidate"] else 0
        row["priority"] = {"score": value + enable_bonus + maturity_bonus + starter_bonus,
                           "preference_basis": "editable_editorial_ratings_and_unmeasured_resource_estimates",
                           "enabling_bonus": enable_bonus, "maturity_bonus": maturity_bonus,
                           "starter_bonus": starter_bonus}
    # Highest-score feasible item first; lexicographic ID breaks all ties.
    heap = [(-by_id[ident]["priority"]["score"], ident) for ident, degree in indegree.items() if degree == 0]
    heapq.heapify(heap)
    ordered = []
    while heap:
        _, ident = heapq.heappop(heap)
        row = by_id[ident]
        row["priority"]["dependency_order_rank"] = len(ordered) + 1
        ordered.append(row)
        for child in sorted(children[ident]):
            indegree[child] -= 1
            if indegree[child] == 0:
                heapq.heappush(heap, (-by_id[child]["priority"]["score"], child))
    return {**catalog, "capabilities": ordered,
            "validation": {"node_count": len(ordered), "edge_count": validation["edge_count"],
                           "dependency_graph_valid": True,
                           "semantic_uniqueness_scope": "exact authored semantic keys and normalized titles; human domain-boundary review still required",
                           "starter_count": sum(row["activation"]["starter_candidate"] for row in ordered),
                           "input_catalog_sha256": hashlib.sha256(canonical(catalog)).hexdigest()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--sample", action="store_true", help="Permit the 30-row review sample instead of complete 1,000")
    args = parser.parse_args()
    result = rank(json.loads(args.catalog.read_text()), complete=not args.sample)
    if args.output:
        args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(result["validation"], indent=2))


if __name__ == "__main__":
    main()
