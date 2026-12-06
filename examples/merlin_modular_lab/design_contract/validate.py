# SPDX-License-Identifier: MIT
"""Validate local design metadata and its references; never execute a design."""
import hashlib
import importlib.metadata
import json
import math
from pathlib import Path
import time

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path):
    return json.loads(path.read_text(), parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))


def resolve_pointer(document, pointer):
    for part in pointer.split("/")[1:]:
        key = part.replace("~1", "/").replace("~0", "~")
        if isinstance(document, list):
            if not key.isdigit() or (len(key) > 1 and key.startswith("0")):
                raise ValueError(f"Invalid array index in JSON Pointer: {pointer}")
            document = document[int(key)]
        else:
            document = document[key]
    return document


def validate_manifest(path, validator):
    manifest = read_json(path)
    errors = sorted(validator.iter_errors(manifest), key=lambda error: str(list(error.path)))
    if errors:
        raise ValueError("; ".join(f"{list(e.path)}: {e.message}" for e in errors))
    evidence = {}
    for key, entry in manifest["evidence"].items():
        relative = Path(entry["path"])
        if relative.is_absolute():
            raise ValueError("Evidence paths must be local relative paths")
        target = (path.parent / relative).resolve()
        if not target.is_file() or target.stat().st_size != entry["bytes"] or digest(target) != entry["sha256"]:
            raise ValueError(f"Missing or changed evidence: {key}")
        evidence[key] = target

    references = 0
    def resolve(ref):
        nonlocal references
        references += 1
        target = evidence[ref["evidence_id"]]
        if not ref["json_pointer"]:
            return None
        if target.suffix != ".json":
            raise ValueError("Nonempty JSON Pointer requires JSON evidence")
        return resolve_pointer(read_json(target), ref["json_pointer"])

    types, modules = manifest["interface_types"], manifest["modules"]
    unit_symbols = set(manifest["units"].values())
    for declaration in types.values():
        if declaration["unit"] is not None and declaration["unit"] not in unit_symbols:
            raise ValueError("Interface unit is not declared")
    for ref in manifest["configuration_refs"]:
        if manifest["evidence"][ref["evidence_id"]]["kind"] != "configuration":
            raise ValueError("Configuration reference points to non-configuration evidence")
        resolve(ref)
    for module in modules.values():
        for ref in module["source_refs"]:
            resolve(ref)
        for port in list(module["inputs"].values()) + list(module["outputs"].values()):
            if port["type"] not in types:
                raise ValueError("Undeclared interface type")
    connections = set()
    for connection in manifest["connections"]:
        start, end = connection["from"], connection["to"]
        identity = (start["module"], start["port"], end["module"], end["port"])
        if identity in connections:
            raise ValueError("Duplicate connection")
        connections.add(identity)
        output = modules[start["module"]]["outputs"][start["port"]]
        input_ = modules[end["module"]]["inputs"][end["port"]]
        if output["type"] != input_["type"]:
            raise ValueError("Connection has mismatched declared interface types")
    for budget in manifest["resource_budgets"].values():
        if budget["unit"] not in unit_symbols:
            raise ValueError("Budget unit is not declared")
        for side in ("planned", "actual"):
            if budget[side] is not None:
                value = resolve(budget[side]["source"])
                if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
                    raise ValueError("Budget reference must resolve to a finite nonnegative number")
    check_ids = set()
    counts = {"pass": 0, "fail": 0, "not_evaluated": 0}
    for check in manifest["acceptance"]:
        if check["id"] in check_ids:
            raise ValueError("Duplicate acceptance ID")
        check_ids.add(check["id"])
        counts[check["status"]] += 1
        for ref in check["evidence_refs"]:
            resolve(ref)
    return {"file": path.name, "sha256": digest(path), "schema_valid": True,
            "reference_checks_valid": True, "evidence_files_verified": len(evidence),
            "references_resolved": references, "module_count": len(modules),
            "typed_connections_checked": len(connections), "declared_acceptance_statuses": counts,
            "evidence_level": manifest["evidence_level"]["kind"]}


def main():
    started = time.perf_counter()
    schema_path = ROOT / "design.schema.json"
    schema = read_json(schema_path)
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    results = [validate_manifest(ROOT / name, validator)
               for name in ("storage_node.design.json", "world_forge.design.json")]
    record = {"schema": "merlin-design-manifest-validation/1", "result": "pass",
              "validator": "jsonschema.Draft202012Validator",
              "jsonschema_version": importlib.metadata.version("jsonschema"),
              "schema_sha256": digest(schema_path), "validator_source_sha256": digest(Path(__file__)),
              "examples": results, "elapsed_seconds": time.perf_counter()-started,
              "scope": "Schema, local evidence hashes/sizes, JSON Pointers, declared port directions/types and numeric budget-reference checks. Acceptance statuses are documented evidence claims, not rerun or certified by this metadata validator. No simulator, renderer, scheduler, network or hardware access is invoked."}
    (ROOT / "VALIDATION.json").write_text(json.dumps(record, indent=2)+"\n")
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
