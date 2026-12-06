#!/usr/bin/env python3
"""Build an inert 30-capability review sample from authored source rows."""
import json
from pathlib import Path
from sample_rows import ROWS
from taxonomy import domains
from rank_catalog import WEIGHTS, rank

HERE = Path(__file__).resolve().parent
SEARCH_TERMS = {
    "networks.transport_limits.path_bottleneck": ["six-drive", "six drives", "six drive storage", "USB", "powered data hub", "mini computer", "storage node"],
    "storage.capacity_accounting.replicated_capacity": ["six-drive", "six drives", "six drive storage", "USB storage node", "usable capacity", "replication reserve"],
    "systems.failure_domains.failure_tree": ["six-drive", "six drives", "USB", "powered data hub", "mini computer", "storage node", "shared power supply", "USB controller"],
}
FAMILIES = {
    "merlin_core": {"urls": ["https://github.com/Mannyspiro/expert-robot", "https://www.sqlite.org/atomiccommit.html", "https://docs.python.org/3/library/hashlib.html"], "review": "local implementation and scoped synthetic evidence inspected; current public implementation revision must be pinned before release", "license_status": "selected Merlin reuse terms require explicit repository-license review"},
    "research_methods": {"urls": ["https://www.w3.org/TR/prov-primer/"], "review": "primary provenance reference anchor; capability-specific method review pending", "license_status": "reference only; reuse rights not assessed"},
    "authored_recipe": {"urls": ["https://github.com/Mannyspiro/expert-robot"], "review": "original proposed Merlin recipe; exact public design permalink pending catalog publication", "license_status": "original design; future implementation/dependency licenses require review"},
    "blender_geometry": {"urls": ["https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/", "https://projects.blender.org/extensions/ant_landscape"], "review": "primary source family under independent world-stack review; does not validate this recipe", "license_status": "pin and review selected Blender/add-on licenses before reuse"},
    "blender_render": {"urls": ["https://docs.blender.org/manual/en/latest/render/"], "review": "primary documentation anchor; local rendering untested", "license_status": "selected distribution/add-on license review required"},
    "godot_worlds": {"urls": ["https://docs.godotengine.org/en/stable/", "https://godotengine.org/license/"], "review": "primary engine documentation anchor; no engine installed or benchmarked", "license_status": "engine/assets/plugins require separate exact-version review"},
    "json_schema": {"urls": ["https://json-schema.org/draft/2020-12/json-schema-core"], "review": "primary specification anchor; individual interface contracts remain proposed", "license_status": "specification reference only; validator choice unpinned"},
    "usb_network": {"urls": ["https://www.usb.org/usb-32-0", "https://docs.kernel.org/usb/gadget_configfs.html"], "review": "primary anchors independently checked; no owned/measured device inferred", "license_status": "documentation/specification use and hardware implementations separately reviewed"},
    "freecad": {"urls": ["https://www.freecad.org/features/"], "review": "official feature documentation read; no local CAD execution", "license_status": "exact application, add-on and dependency licenses not pinned"},
    "ngspice": {"urls": ["https://ngspice.sourceforge.io/docs.html", "https://docs.kicad.org/"], "review": "official ngspice documentation index and KiCad documentation read; exact selected manual/version and local simulation review remain pending", "license_status": "exact simulator, schematic tool and device-model terms require review"},
    "control_methods": {"urls": ["https://python-control.readthedocs.io/en/latest/"], "review": "primary library documentation anchor; no solver installed or controller validated", "license_status": "exact package/dependency license review pending"},
    "scipy_numerics": {"urls": ["https://docs.scipy.org/doc/scipy/reference/integrate.html"], "review": "primary numerical-library documentation anchor; no physical validation implied", "license_status": "exact package/dependency license review pending"},
    "w3c_accessibility": {"urls": ["https://www.w3.org/WAI/test-evaluate/"], "review": "primary evaluation-method anchor; actual interface remains untested", "license_status": "reference only; reuse rights separately assessed"},
    "llama_qwen": {"urls": ["https://github.com/ggml-org/llama.cpp", "https://huggingface.co/Qwen/Qwen3.5-0.8B"], "review": "publisher evidence and exact artifacts available in existing open_source_catalog.json; no inference/hardware benchmark", "license_status": "reviewed examples have recorded licenses; future selected model/runtime must be pinned separately"},
    "google_drive": {"urls": ["https://developers.google.com/workspace/drive/api/guides/manage-uploads", "https://developers.google.com/workspace/drive/api/reference/rest/v3/about"], "review": "official API anchors and synthetic transport tests; live quota/OAuth/protected route unqualified", "license_status": "API/service terms and optional transfer implementation licenses differ"},
    "nist_statistics": {"urls": ["https://www.itl.nist.gov/div898/handbook/"], "review": "primary statistics handbook anchor; detailed topic page selection pending", "license_status": "reference material; tool implementation choice unpinned"},
    "python_stdlib": {"urls": ["https://docs.python.org/3/library/csv.html", "https://docs.python.org/3/library/json.html"], "review": "primary standard-library references; proposed CSV contract still requires its acceptance test", "license_status": "Python distribution/license notice review required for redistributed runtime"},
    "ietf_transport": {"urls": ["https://www.rfc-editor.org/rfc/rfc9293.html"], "review": "primary protocol reference anchor; synthetic trace analyzer unimplemented", "license_status": "reference specification; implementation/license choice unpinned"},
}


def materialize(row):
    ident, title, output, test, trigger, deps, stage, footprint, family, starter, evidence = row
    return {
        "id": ident, "title": title, "semantic_key": " ".join(output.casefold().split()), "outcome": output,
        "search_terms": SEARCH_TERMS.get(ident, []),
        "depends_on": deps,
        "activation": {"starter_candidate": starter, "enabled_by_catalog": False, "production_enabled": False},
        "maturity": {"stage": stage, "recipe_validation": "scoped_local_evidence" if evidence else "not_tested",
                     "model_validation": "not_established", "production_qualification": False,
                     "evidence": evidence, "availability_scope": "source and synthetic development only; no user host ownership or installation implied"},
        "resource_estimate": {"measured": False, "basis": "qualitative design estimate; measure before adoption",
                              "footprint_band": footprint, "hardware_assumption": "no_user_hardware_owned",
                              "download_bytes": None, "peak_ram_bytes": None, "cpu_seconds": None,
                              "gpu_seconds": None, "incremental_storage_bytes": None, "cost_usd": None},
        "adoption_trigger": {"condition": trigger, "decision_rule": "document a baseline observation satisfying this condition before activation"},
        "acceptance": {"target": test, "status": "proposed_target", "fixture_class": "public_or_synthetic"},
        "source_family_ids": [family], "source_scope": "method/implementation anchor, not evidence this capability works",
        "license": {"status": "review_required_for_selected_implementation", "spdx": None,
                    "note": "A family anchor or an upstream open-source label is not a verified license receipt for a future module."},
        "priority_inputs": {"goal_fit": 5 if starter else 4, "reuse": 5 if starter else 3,
                            "current_demand": 5 if starter else 3, "testability": 5 if evidence else 4,
                            "reversibility": 5 if footprint < 2 else 3, "footprint": footprint,
                            "implementation_effort": 1 if evidence else 2 if stage == "trial_candidate" else 4,
                            "maintenance": 1 if footprint < 2 else 3, "uncertainty": 1 if evidence else 3},
    }


def catalog_base(rows, *, scope):
    return {"schema": "merlin-capability-tree-proposal/1", "scope": scope,
               "count_target": 1000, "domain_count_target": 20, "starter_limit": 12,
               "design_policy": "Start small; adopt one measured missing capability at a time. No installation or activation by catalog creation.",
               "maturity_meanings": {"available_now": "implementation/source present with scoped local evidence; not production/hardware availability",
                                     "trial_candidate": "small proposed recipe for a bounded next test, not validated",
                                     "planned": "eventual design requiring prerequisites and a later measured need"},
               "resource_bands": {"0": "text/metadata or existing-core operation", "1": "small bounded CPU recipe",
                                  "2": "optional desktop/engineering tool", "3": "model or heavier simulation",
                                  "4": "large data/GPU/distributed proposal", "5": "unknown/highest planning penalty"},
               "ranking": {"weights": WEIGHTS, "claim": "editable preference ranking; not measured or exhaustive objective best",
                           "algorithm": "weighted editorial score plus bounded cross-domain enabling/maturity/starter bonuses; highest-score prerequisite-ready capability first; ID tie-break"},
               "domains": domains(), "source_families": FAMILIES,
               "capabilities": rows}


def main():
    catalog = catalog_base([materialize(row) for row in ROWS], scope="inert eventual 1,000-capability roadmap; sample review first")
    if len(ROWS) != 30:
        raise ValueError("sample must contain exactly 30 authored leaves")
    ranked = rank(catalog, complete=False)
    (HERE / "sample_30.json").write_text(json.dumps(ranked, indent=2, ensure_ascii=False) + "\n")
    lines = ["# Merlin capability tree: 20-domain proposal and first 30 leaves", "",
             "This is an inert design catalog. The target is exactly 1,000 distinct future capability outcomes; the starter set is at most 12. No hardware is assumed owned. No capability becomes installed or validated because its source family is documented.", "",
             "## Domain boundaries", "", "| Domain | Owns | Excludes |", "| --- | --- | --- |"]
    for domain in catalog["domains"]:
        lines.append(f'| {domain["title"]} | {domain["owns"]} | {domain["excludes"]} |')
    lines += ["", "## First 30 concrete capabilities", "", "Each acceptance condition below is a proposed target. Existing local test evidence is separate in the JSON. Resource bands are qualitative, unmeasured design estimates; actual RAM, storage, latency and money remain null.", "",
              "| Rank | Capability | Stage | Starter | Proposed acceptance target |", "| --- | --- | --- | --- | --- |"]
    for row in ranked["capabilities"]:
        lines.append(f'| {row["priority"]["dependency_order_rank"]} | {row["title"]} | {row["maturity"]["stage"]} | {"yes" if row["activation"]["starter_candidate"] else "no"} | {row["acceptance"]["target"]} |')
    lines += ["", "## Ranking and evidence", "",
              "The scorer reuses Merlin's canonical capability graph validator. It rejects duplicate IDs/titles/semantic keys, missing dependencies, cycles, more than 12 starter capabilities, and starters whose prerequisite closure exceeds that set. A complete catalog additionally requires 20 domains, 10 clusters/domain and 5 leaves/cluster.", "",
              "The score makes our editorial preferences inspectable. Higher usefulness, reuse, present demand, testability and reversibility help; estimated footprint, implementation effort, maintenance and uncertainty reduce priority. It does not claim that a higher score has a measured monetary return. Human review is still required to detect differently worded conceptual overlap.", "",
              "Every leaf separates implementation maturity, recipe validation, model validation, production qualification, source-family evidence and selected-implementation licensing. The current public source revision for newly authored Merlin recipes is pending publication; no exact public permalink or license verification is invented.", ""]
    (HERE / "DOMAIN_AND_SAMPLE_PROPOSAL.md").write_text("\n".join(lines))
    print(json.dumps(ranked["validation"], indent=2))


if __name__ == "__main__":
    main()
