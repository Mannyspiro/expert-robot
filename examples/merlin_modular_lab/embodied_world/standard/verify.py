"""Run the bounded software suite and save exact, source-bound evidence."""
import io
import json
from pathlib import Path
import time
import unittest

from profile_handoff import Bundle, sha256, validate_evidence, validate_module
import test_profile_handoff

HERE = Path(__file__).resolve().parent


def main():
    started, cpu_started = time.perf_counter(), time.process_time()
    stream = io.StringIO()
    suite = unittest.defaultTestLoader.loadTestsFromModule(test_profile_handoff)
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    output = stream.getvalue().encode("utf-8")
    (HERE / "test_results.txt").write_bytes(output)
    bundle = Bundle(HERE / "bundle")
    validate_module(json.loads((HERE / "storage_node_module.json").read_text()))
    json.loads((HERE / "evidence.schema.json").read_text())
    evidence = {
        "schema": "merlin-profile-evidence/0.1", "claim_id": "bounded-software-conformance",
        "scope": "software_contract", "kind": "software_test",
        "outcome": "passed" if result.wasSuccessful() else "failed",
        "artifact_sha256": sha256(output),
        "method": "Standard-library unittest suite; local synthetic fixtures and injected I/O failures. Includes a two-process competing-writer case. This is software behavior under the recorded tests, not physical power-loss, authentication or standards qualification.",
        "actual_costs": {"wall_ms": (time.perf_counter() - started) * 1000,
                         "cpu_ms": (time.process_time() - cpu_started) * 1000,
                         "peak_python_bytes": None, "stored_bytes": None,
                         "host_energy_joules": None, "financial_cost": None},
        "benefits": [{"claim": "Executed bounded software contract cases", "basis": "measured",
                      "value": result.testsRun, "unit": "test_cases"}],
        "qualification": {"status": "unqualified", "assessor": None, "scheme": None, "receipt_sha256": None},
    }
    validate_evidence(evidence)
    report = {
        "schema": "merlin-profile-verification/0.1", "passed": result.wasSuccessful(),
        "tests_run": result.testsRun, "failures": len(result.failures), "errors": len(result.errors),
        "skipped": len(result.skipped), "source_sha256": sha256((HERE / "profile_handoff.py").read_bytes()),
        "test_source_sha256": sha256((HERE / "test_profile_handoff.py").read_bytes()),
        "bundle_sha256": bundle.sha256, "module_concept_validated": True,
        "json_schema_parses": True, "generic_json_schema_engine_run": False,
        "evidence": evidence,
    }
    (HERE / "verification.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps({key: report[key] for key in ["passed", "tests_run", "failures", "errors", "source_sha256"]}, indent=2))
    if not result.wasSuccessful():
        raise SystemExit(1)


if __name__ == "__main__":
    main()
