#!/usr/bin/env python3
"""Reproduce the inert 1,000-capability Merlin roadmap from authored leaves.

No downloads, installations, service calls or capability activation occur.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path

from build_sample import FAMILIES, catalog_base, materialize
from leaves_foundations import DESIGNS as FOUNDATIONS
from leaves_engineering import DESIGNS as ENGINEERING
from leaves_simulation_business import DESIGNS as SIMULATION_BUSINESS
from leaves_creative_governance import DESIGNS as CREATIVE_GOVERNANCE
from rank_catalog import rank
from sample_rows import ROWS

HERE = Path(__file__).resolve().parent
DESIGNS = {**FOUNDATIONS, **ENGINEERING, **SIMULATION_BUSINESS, **CREATIVE_GOVERNANCE}
SOURCE_BY_DOMAIN = {
    "systems": "json_schema", "execution": "merlin_core", "storage": "google_drive",
    "data": "python_stdlib", "networks": "ietf_transport", "models": "llama_qwen",
    "software": "python_stdlib", "research": "research_methods", "math": "nist_statistics",
    "cad": "freecad", "electronics": "ngspice", "controls": "control_methods",
    "simulation": "scipy_numerics", "business": "authored_recipe", "product": "w3c_accessibility",
    "geometry": "blender_geometry", "worlds": "godot_worlds", "narrative": "ink_narrative",
    "media": "blender_render", "governance": "merlin_core",
}
FOOTPRINT_BY_DOMAIN = {"models": 3, "cad": 2, "electronics": 1, "controls": 1,
                       "simulation": 2, "geometry": 2, "worlds": 2, "media": 2, "networks": 1}
ROOT_REF = "storage.canonical_artifacts.immutable_ref"
CONTRACT = "systems.interfaces.module_contract"
BASE_DEPENDENCIES = {
    "systems": [ROOT_REF], "execution": ["execution.checkpoints.restart_stage"],
    "storage": [ROOT_REF], "data": [ROOT_REF], "networks": [CONTRACT],
    "models": [ROOT_REF], "software": [ROOT_REF],
    "research": ["research.evidence_capture.source_manifest"], "math": [CONTRACT],
    "cad": [CONTRACT], "electronics": [CONTRACT], "controls": [CONTRACT],
    "simulation": [CONTRACT], "business": [ROOT_REF], "product": [CONTRACT],
    "geometry": ["narrative.world_briefs.bounded_world_brief", ROOT_REF],
    "worlds": ["worlds.entity_state.entity_relationships"],
    "narrative": ["narrative.world_briefs.bounded_world_brief"],
    "media": [ROOT_REF], "governance": ["governance.content_scope.public_synthetic_gate"],
}
EXTRA_DEPENDENCIES = {
    "systems.trade_studies.bottleneck_upgrade": ["networks.transport_limits.path_bottleneck"],
    "systems.design_reviews.design_release_manifest": ["systems.design_provenance.evidence_freeze"],
    "storage.archive_formats.archive_roundtrip": ["storage.archive_formats.archive_manifest"],
    "storage.deduplication.cross_pack_dedup": ["storage.canonical_artifacts.content_addressing"],
    "storage.retention.deletion_preview": ["storage.deduplication.reference_counts"],
    "storage.integrity_restore.corrupt_copy_restore": ["storage.archive_formats.archive_manifest"],
    "data.semantic_retrieval.hybrid_ranking": ["data.lexical_retrieval.keyword_baseline", "data.semantic_retrieval.embedding_trial"],
    "data.semantic_retrieval.sparse_motif_trial": ["data.lexical_retrieval.keyword_baseline"],
    "data.knowledge_graphs.graph_query": ["data.knowledge_graphs.typed_relations"],
    "data.source_linking.derived_table_trace": ["data.tabular_normalization.schema_csv"],
    "networks.traffic_analysis.fairness_report": ["networks.transport_limits.concurrent_streams"],
    "networks.network_simulation.recovery_scenario": ["networks.service_contracts.request_dedup"],
    "models.model_selection.small_model_trial": ["models.artifact_provenance.weight_manifest"],
    "models.quantization.quality_delta": ["models.quantization.quantization_plan", "models.model_selection.small_model_trial"],
    "models.model_routing.cheap_first_trial": ["models.model_selection.small_model_trial"],
    "models.adaptation.adapter_trial_plan": ["models.adaptation.adaptation_need", "models.adaptation.training_data_manifest"],
    "software.integration_tests.fault_injection": ["software.implementation.adapter_injection"],
    "software.quality_evaluation.blind_comparison": ["software.quality_evaluation.task_benchmark"],
    "research.comparative_reviews.review_conclusion": ["research.claim_ledgers.claim_support"],
    "math.inference.multiple_comparisons": ["math.inference.hypothesis_test"],
    "cad.parametric_parts.extruded_part": ["cad.parametric_parts.dimensioned_sketch"],
    "cad.assemblies.interference_check": ["cad.assemblies.assembly_datums"],
    "cad.bom_manufacturability.prototype_packet": ["cad.assemblies.assembly_bom", "cad.technical_drawings.drawing_export"],
    "electronics.pcb_constraints.fabrication_manifest": ["electronics.schematics.schematic_netlist", "electronics.pcb_constraints.net_completion"],
    "controls.kinematics.inverse_kinematics": ["controls.kinematics.forward_kinematics"],
    "controls.kinematics.jacobian": ["controls.kinematics.forward_kinematics"],
    "controls.motion_planning.path_smoothing": ["controls.motion_planning.grid_path"],
    "simulation.solver_validation.timestep_convergence": ["simulation.solver_validation.analytic_benchmark"],
    "business.unit_economics.break_even_units": ["business.unit_economics.contribution_margin"],
    "business.reporting.metric_reconciliation": ["business.reporting.operating_dashboard"],
    "product.usability_tests.usability_revision": ["product.usability_tests.task_walkthrough"],
    "product.roadmaps.resource_gate": ["governance.resource_measurement.matched_baseline"],
    "geometry.mesh_cleanup.mesh_decimation": ["geometry.mesh_cleanup.normal_orientation"],
    "geometry.foliage.foliage_lod": ["geometry.foliage.seeded_branches"],
    "geometry.interchange.gltf_roundtrip": ["geometry.interchange.texture_relocation"],
    "worlds.navigation.dynamic_obstacle": ["worlds.navigation.route_query"],
    "worlds.quests.reward_ledger": ["worlds.quests.objective_counter"],
    "worlds.playtesting.checkpoint_seek": ["worlds.entity_state.save_state", "worlds.playtesting.input_replay"],
    "narrative.interactive_narrative.branch_rejoin": ["narrative.interactive_narrative.branch_map", "narrative.interactive_narrative.stateful_choices"],
    "narrative.continuity.revision_impact": ["narrative.lore_rules.canon_register"],
    "media.video_editing.shot_assembly": ["media.rendering.beauty_output"],
    "media.delivery_quality.av_alignment": ["media.video_editing.shot_assembly"],
    "media.delivery_quality.delivery_manifest": ["media.delivery_quality.sequence_integrity", "governance.licensing.license_scope"],
    "governance.adoption_gates.benefit_cost_review": ["governance.resource_measurement.matched_baseline"],
}


def author_rows():
    samples = {row[0]: row for row in ROWS}
    used_samples = set()
    result = []
    for domain, text in DESIGNS.items():
        cluster = None
        for line in text.strip().splitlines():
            line = line.strip()
            if not line:
                continue
            if line.startswith("[") and line.endswith("]"):
                cluster = line[1:-1]
                continue
            if cluster is None:
                raise ValueError("leaf before its cluster")
            if line.startswith("@"):
                ident = line[1:]
                if ident in used_samples or not ident.startswith(domain + "." + cluster + "."):
                    raise ValueError("sample marker duplicated or in wrong cluster: " + ident)
                result.append(materialize(samples[ident]))
                used_samples.add(ident)
                continue
            slug, title, acceptance = [part.strip() for part in line.split("|")]
            ident = domain + "." + cluster + "." + slug
            footprint = FOOTPRINT_BY_DOMAIN.get(domain, 0)
            condition = "A needed public/synthetic task has at least one baseline failure of this check: " + acceptance
            raw = (ident, title, "A retained, reviewable result that can " + title[0].lower() + title[1:],
                   acceptance, condition, list(BASE_DEPENDENCIES[domain]), "planned", footprint,
                   SOURCE_BY_DOMAIN[domain], False, None)
            row = materialize(raw)
            row["adoption_trigger"].update({"metric": ident + ".baseline_failed_checks", "operator": ">=",
                                            "threshold": 1, "required_requested_use_case": True,
                                            "observed_value": None})
            # The requirement is concrete but unmeasured: a passing proposed
            # test is not inferred just because its source family is documented.
            row["acceptance"]["measurement_record"] = None
            result.append(row)
    if used_samples != set(samples):
        raise ValueError("not every reviewed sample is present: " + repr(set(samples) - used_samples))
    return result


def near_duplicates(rows):
    stop = {"a", "an", "the", "of", "to", "for", "with", "and", "in", "from", "its", "declared", "small", "bounded", "synthetic", "explicit"}
    tokens = {row["id"]: set(row["title"].lower().replace("-", " ").split()) - stop for row in rows}
    pairs = []
    for i, left in enumerate(rows):
        for right in rows[i + 1:]:
            a, b = tokens[left["id"]], tokens[right["id"]]
            score = len(a & b) / max(1, len(a | b))
            if score >= 0.70:
                pairs.append({"left": left["id"], "right": right["id"], "title_token_jaccard": round(score, 3),
                              "left_title": left["title"], "right_title": right["title"]})
    return sorted(pairs, key=lambda p: (-p["title_token_jaccard"], p["left"], p["right"]))


def main():
    FAMILIES["ink_narrative"] = {
        "urls": ["https://www.inklestudios.com/ink/", "https://github.com/inkle/ink"],
        "review": "publisher page read for interactive-narrative implementation scope; authored story/lore recipes are original and untested",
        "license_status": "selected implementation revision and third-party story/assets require separate review"}
    FAMILIES["insect_sparse_motifs"] = {
        "urls": ["https://doi.org/10.1126/science.aam9868", "https://doi.org/10.1371/journal.pcbi.1004683"],
        "review": "primary fly-associative and ant-route model papers located in earlier BioBrain research; motif only, no connectome or biological-brain reproduction claim",
        "license_status": "paper access/quotation and any selected implementation code have separate terms; code reuse not qualified"}
    FAMILIES["storage_redundancy"] = {
        "urls": ["https://openzfs.github.io/openzfs-docs/Basic%20Concepts/Data%20Storage/Checksums.html",
                 "https://docs.ceph.com/en/tentacle/rados/operations/erasure-code/"],
        "review": "primary reference anchors independently opened by the parent reviewer; checksums and redundancy concepts only, no installation, owned hardware, measured capacity or failure-domain qualification",
        "license_status": "documentation references only; any future selected storage implementation and exact revision require separate license review"}
    rows = author_rows()
    for row in rows:
        if row["id"] == "data.semantic_retrieval.sparse_motif_trial":
            row["source_family_ids"] = ["insect_sparse_motifs", "merlin_core"]
        elif row["id"] == "storage.capacity_accounting.replicated_capacity":
            row["source_family_ids"] = ["storage_redundancy"]
        elif row["id"] == "systems.failure_domains.failure_tree":
            row["source_family_ids"] = ["storage_redundancy", "usb_network"]
        row["depends_on"] = sorted(set(row["depends_on"] + EXTRA_DEPENDENCIES.get(row["id"], [])))
    catalog = catalog_base(rows, scope="inert exact 1,000-capability eventual custom Merlin roadmap; no activation or hardware ownership implied")
    catalog["count"] = len(rows)
    catalog["review_notes"] = [
        "The 1,000 count is a scope-design decision, not an assertion that 1,000 tools are necessary.",
        "Primary-source families map methods or implementation references; source coverage is not a capability benchmark.",
        "Acceptance targets and quantitative adoption thresholds are proposed; observed trigger values remain unknown.",
        "All resource quantities are unmeasured nulls. Footprint bands and priority ratings are editable planning estimates.",
        "The 12 starter candidates form a prerequisite-closed plan; no item is automatically enabled.",
        "Conceptual uniqueness needs human boundary review in addition to exact title/key and graph validation.",
    ]
    ranked = rank(catalog)
    source_text = json.dumps(catalog, indent=2, ensure_ascii=False) + "\n"
    output_text = json.dumps(ranked, indent=2, ensure_ascii=False) + "\n"
    (HERE / "capability_catalog.source.json").write_text(source_text)
    (HERE / "capability_catalog.json").write_text(output_text)
    counts = Counter(row["id"].split(".")[0] for row in rows)
    stages = Counter(row["maturity"]["stage"] for row in rows)
    validation = {**ranked["validation"], "schema": "merlin-capability-catalog-validation/1",
                  "exact_target_count": len(rows) == 1000, "domain_counts": dict(sorted(counts.items())),
                  "stage_counts": dict(sorted(stages.items())),
                  "unique_titles": len({row["title"].casefold() for row in rows}),
                  "unique_acceptance_targets": len({row["acceptance"]["target"] for row in rows}),
                  "all_resource_actuals_null": True, "all_production_and_catalog_activation_false": True,
                  "source_file_sha256": hashlib.sha256(source_text.encode()).hexdigest(),
                  "ranked_file_sha256": hashlib.sha256(output_text.encode()).hexdigest(),
                  "source_coverage_scope": "source-family anchors; exact-version/license/recipe validation separately unresolved where stated",
                  "ranking_scope": "deterministic preference ordering, not objective global optimality or measured ROI"}
    (HERE / "validation.json").write_text(json.dumps(validation, indent=2) + "\n")
    candidates = near_duplicates(rows)
    (HERE / "overlap_review_candidates.json").write_text(json.dumps({"method": "title token Jaccard >= 0.70; a heuristic, not semantic proof", "candidates": candidates}, indent=2) + "\n")
    print(json.dumps(validation, indent=2))
    print("Near-title review candidates:", len(candidates))


if __name__ == "__main__":
    main()
