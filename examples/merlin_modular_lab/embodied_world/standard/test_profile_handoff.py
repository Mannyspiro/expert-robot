"""Bounded synthetic conformance and failure-injection tests; no hardware."""
import copy
import json
import multiprocessing
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from profile_handoff import (
    Bundle, ConformanceError, FencedWriter, IntegrityError, ROLES, Simulator,
    descriptor, encoded, envelope, unpack, validate_evidence, validate_manifest, validate_module,
)

HERE = Path(__file__).resolve().parent


def competing_writer(root, bundle, token, suffix, barrier, queue):
    simulator = Simulator(root, bundle, session_id="test-session")
    barrier.wait(timeout=5)
    try:
        simulator.write_state(token, f"race-{suffix}", {"writer": suffix})
        queue.put("committed")
    except FencedWriter:
        queue.put("fenced")


class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="test-run-", dir=HERE)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.bundle_path = self.root / "bundle"
        shutil.copytree(HERE / "bundle", self.bundle_path)
        self.runtime = self.root / "runtime"
        self.sim = Simulator(self.runtime, self.bundle_path, session_id="test-session")

    def reopen(self):
        return Simulator(self.runtime, self.bundle_path, session_id="test-session")

    def switch(self, target, operation_id):
        transition = self.sim.begin_handoff(self.sim.acquire(), target, operation_id)
        for expected in ("checkpointed", "verified", "complete"):
            self.sim = self.reopen()
            transition = self.sim.advance_handoff(operation_id, transition["generation"])
            self.assertEqual(transition["phase"], expected)
        return transition

    def frozen(self):
        return self.sim.begin_handoff(self.sim.acquire(), "builder", "handoff-1")

    def test_three_profiles_share_one_blob_and_distinct_state_namespaces(self):
        bundle = Bundle(self.bundle_path)
        self.assertEqual(len({encoded(value["shared_base"]) for value in bundle.manifests.values()}), 1)
        self.assertEqual(len({value["state_namespace"] for value in bundle.manifests.values()}), 3)
        self.assertEqual(len(list((self.bundle_path / "shared").iterdir())), 1)
        for manifest in bundle.manifests.values():
            self.assertFalse(manifest["production_enabled"])

    def test_roundtrip_profile_state_isolation_and_resume_after_every_stage(self):
        notes = {"notes": ["public synthetic evidence", "温度 is a label, not a measured value"]}
        self.sim.write_state(self.sim.acquire(), "notes", notes)
        self.switch("builder", "to-builder")
        self.assertEqual(self.sim.read_state(self.sim.acquire()), {})
        self.sim.write_state(self.sim.acquire(), "plan", {"stages": ["draft", "check"]})
        self.switch("verifier", "to-verifier")
        self.assertEqual(self.sim.read_state(self.sim.acquire()), {})
        self.switch("researcher", "to-researcher")
        self.assertEqual(self.sim.read_state(self.sim.acquire()), notes)
        self.assertEqual(self.sim.status()["generation"], 4)

    def test_freeze_fences_prior_writer_before_checkpoint_exists(self):
        old = self.sim.acquire()
        transition = self.frozen()
        self.assertEqual(transition["phase"], "frozen")
        self.assertEqual(list((self.runtime / "checkpoints").iterdir()), [])
        with self.assertRaises(FencedWriter):
            self.sim.write_state(old, "late", {"wrong": True})
        with self.assertRaises(FencedWriter):
            self.sim.acquire()

    def test_stale_writer_after_return_to_same_profile_is_rejected(self):
        old = self.sim.acquire()
        self.switch("builder", "away")
        self.switch("researcher", "back")
        self.assertEqual(self.sim.acquire()["profile_id"], old["profile_id"])
        with self.assertRaises(FencedWriter):
            self.sim.write_state(old, "stale-after-return", {})

    def test_revision_fences_second_writer_in_same_generation(self):
        token = self.sim.acquire()
        other = self.reopen()
        self.sim.write_state(token, "first", {"n": 1})
        with self.assertRaises(FencedWriter):
            other.write_state(token, "second", {"n": 2})
        self.assertEqual(other.read_state(other.acquire()), {"n": 1})

    def test_two_processes_cannot_both_commit_one_revision(self):
        context = multiprocessing.get_context("fork")
        barrier, queue = context.Barrier(2), context.Queue()
        token = self.sim.acquire()
        processes = [context.Process(target=competing_writer,
                     args=(str(self.runtime), str(self.bundle_path), token, suffix, barrier, queue))
                     for suffix in ("a", "b")]
        for process in processes:
            process.start()
        for process in processes:
            process.join(timeout=10)
            if process.is_alive():
                process.terminate()
                process.join()
                self.fail("bounded competing-writer process timed out")
            self.assertEqual(process.exitcode, 0)
        self.assertEqual(sorted([queue.get(timeout=1), queue.get(timeout=1)]), ["committed", "fenced"])
        queue.close()

    def test_write_acknowledgement_is_idempotent_and_payload_cannot_change(self):
        token = self.sim.acquire()
        receipt = self.sim.write_state(token, "same-write", {"n": 1})
        stored = self.sim.stored_bytes()
        self.assertEqual(self.reopen().write_state(token, "same-write", {"n": 1}), receipt)
        self.assertEqual(self.sim.stored_bytes(), stored)
        with self.assertRaises(ConformanceError):
            self.sim.write_state(token, "same-write", {"n": 2})

    def test_precommit_crash_keeps_candidate_immutable_and_exact_retry_recovers(self):
        token = self.sim.acquire()
        with patch.object(self.sim, "_save", side_effect=OSError("synthetic before-control failure")):
            with self.assertRaises(OSError):
                self.sim.write_state(token, "candidate", {"n": 1})
        self.sim = self.reopen()
        self.assertEqual(self.sim.read_state(self.sim.acquire()), {})
        with self.assertRaises(IntegrityError):
            self.sim.write_state(token, "candidate", {"n": 2})
        self.sim.write_state(token, "candidate", {"n": 1})
        self.assertEqual(self.sim.read_state(self.sim.acquire()), {"n": 1})

    def test_commit_then_lost_acknowledgement_does_not_double_write(self):
        token, save = self.sim.acquire(), self.sim._save
        def committed_then_failure(control):
            save(control)
            raise OSError("synthetic acknowledgement loss")
        with patch.object(self.sim, "_save", side_effect=committed_then_failure):
            with self.assertRaises(OSError):
                self.sim.write_state(token, "ack-lost", {"once": True})
        receipt = self.reopen().write_state(token, "ack-lost", {"once": True})
        self.assertEqual(receipt["state"]["revision"], 1)
        self.assertEqual(len(self.sim.status()["write_receipts"]), 1)

    def test_handoff_is_idempotent_and_rejects_stale_generation_or_changed_target(self):
        token = self.sim.acquire()
        started = self.sim.begin_handoff(token, "builder", "handoff")
        self.assertEqual(self.sim.begin_handoff(token, "builder", "handoff"), started)
        with self.assertRaises(ConformanceError):
            self.sim.begin_handoff(token, "verifier", "handoff")
        with self.assertRaises(FencedWriter):
            self.sim.advance_handoff("handoff", started["generation"] + 1)
        for _ in range(3):
            receipt = self.sim.advance_handoff("handoff", started["generation"])
        size = self.sim.stored_bytes()
        self.assertEqual(self.sim.advance_handoff("handoff", started["generation"]), receipt)
        self.assertEqual(self.sim.begin_handoff(token, "builder", "handoff"), receipt)
        self.assertEqual(self.sim.stored_bytes(), size)

    def test_checkpoint_publication_crash_resumes_same_immutable_bytes(self):
        pending = self.frozen()
        with patch.object(self.sim, "_save", side_effect=OSError("synthetic checkpoint commit failure")):
            with self.assertRaises(OSError):
                self.sim.advance_handoff("handoff-1", pending["generation"])
        checkpoint = self.runtime / "checkpoints/handoff-1.json"
        original = checkpoint.read_bytes()
        self.sim = self.reopen()
        self.assertEqual(self.sim.status()["pending"]["phase"], "frozen")
        self.sim.advance_handoff("handoff-1", pending["generation"])
        self.assertEqual(checkpoint.read_bytes(), original)

    def test_corrupt_checkpoint_rejected_before_readback_and_before_activation(self):
        pending = self.frozen()
        self.sim.advance_handoff("handoff-1", pending["generation"])
        checkpoint = self.runtime / "checkpoints/handoff-1.json"
        original = checkpoint.read_bytes()
        checkpoint.write_bytes(original + b"corrupt")
        with self.assertRaises(IntegrityError):
            self.sim.advance_handoff("handoff-1", pending["generation"])
        checkpoint.write_bytes(original)
        self.sim.advance_handoff("handoff-1", pending["generation"])
        checkpoint.write_bytes(original + b"corrupt")
        with self.assertRaises(IntegrityError):
            self.sim.advance_handoff("handoff-1", pending["generation"])
        self.assertEqual(self.sim.status()["active_profile"], "researcher")

    def test_rehashed_checkpoint_with_wrong_target_fails_semantic_pins(self):
        pending = self.frozen()
        self.sim.advance_handoff("handoff-1", pending["generation"])
        checkpoint = self.runtime / "checkpoints/handoff-1.json"
        payload = unpack(checkpoint.read_bytes())
        payload["to_profile"] = "verifier"
        wrong = envelope(payload)
        checkpoint.write_bytes(wrong)
        control_path = self.runtime / "control.json"
        control = unpack(control_path.read_bytes())
        control["pending"]["checkpoint"] = descriptor("checkpoints/handoff-1.json", wrong)
        control_path.write_bytes(envelope(control))
        with self.assertRaises(IntegrityError):
            self.sim.advance_handoff("handoff-1", pending["generation"])

    def test_target_state_corruption_is_rejected_before_activation(self):
        pending = self.frozen()
        for _ in range(2):
            self.sim.advance_handoff("handoff-1", pending["generation"])
        target = self.runtime / pending["target_head"]["path"]
        target.write_bytes(target.read_bytes() + b"x")
        with self.assertRaises(IntegrityError):
            self.sim.advance_handoff("handoff-1", pending["generation"])

    def test_shared_base_and_manifest_changes_are_rejected(self):
        base = self.bundle_path / "shared/base_model_fixture.json"
        original = base.read_bytes()
        base.write_bytes(original + b" ")
        with self.assertRaises(IntegrityError):
            self.sim.acquire()
        base.write_bytes(original)
        manifest = self.bundle_path / "profiles/builder.json"
        manifest.write_bytes(manifest.read_bytes() + b" ")
        with self.assertRaises(IntegrityError):
            self.reopen()

    def test_rehashed_cross_profile_state_is_rejected(self):
        control_path = self.runtime / "control.json"
        control = unpack(control_path.read_bytes())
        control["heads"]["builder"] = control["heads"]["researcher"]
        control_path.write_bytes(envelope(control))
        with self.assertRaises(ConformanceError):
            self.reopen()

    def test_private_labels_paths_symlinks_nonfinite_and_oversized_inputs_are_rejected(self):
        with self.assertRaises(ConformanceError):
            Simulator(self.root / "private-runtime", self.bundle_path, content_class="private")
        self.assertFalse((self.root / "private-runtime").exists())
        token = self.sim.acquire()
        for operation in ("../escape", "/escape", "has/slash"):
            with self.assertRaises(ConformanceError):
                self.sim.write_state(token, operation, {})
        for data in ({"v": float("nan")}, {"v": float("inf")}, {"text": "x" * 9000}):
            with self.assertRaises(ConformanceError):
                self.sim.write_state(token, "invalid", data)
        bad_token = {**token, "generation": True}
        with self.assertRaises(ConformanceError):
            self.sim.write_state(bad_token, "boolean-generation", {})
        state_file = self.runtime / "profiles/researcher/initial.json"
        saved = self.root / "saved.json"
        state_file.rename(saved)
        state_file.symlink_to(saved)
        with self.assertRaises(ConformanceError):
            self.sim.acquire()

    def test_full_byte_budget_rejects_new_write_without_claiming_commit(self):
        token = self.sim.acquire()
        with patch("profile_handoff.MAX_STORE_BYTES", self.sim.stored_bytes()):
            with self.assertRaises(ConformanceError):
                self.sim.write_state(token, "no-room", {"v": 1})
        self.assertEqual(self.sim.read_state(self.sim.acquire()), {})

    def test_manifest_cannot_claim_hardware_or_production_qualification(self):
        bundle = Bundle(self.bundle_path)
        for field in ("production_enabled", "physical_verified", "qualified"):
            manifest = copy.deepcopy(bundle.manifests["researcher"])
            manifest[field] = True
            with self.assertRaises(ConformanceError):
                validate_manifest(manifest, "researcher", bundle.base)

    def test_storage_module_unknowns_and_evidence_boundaries(self):
        module = json.loads((HERE / "storage_node_module.json").read_text())
        self.assertTrue(validate_module(module))
        bad = copy.deepcopy(module)
        bad["electrical"]["peak_current_a"] = 3
        with self.assertRaises(ConformanceError):
            validate_module(bad)
        bad = copy.deepcopy(module)
        bad["evidence"]["eligible_for_physical_use"] = True
        with self.assertRaises(ConformanceError):
            validate_module(bad)
        evidence = {
            "schema": "merlin-profile-evidence/0.1", "claim_id": "future-physical",
            "scope": "physical_device", "kind": "physical_measurement", "outcome": "not_run",
            "artifact_sha256": None, "method": "No real apparatus exists in this reference.",
            "actual_costs": dict.fromkeys(["wall_ms", "cpu_ms", "peak_python_bytes", "stored_bytes", "host_energy_joules", "financial_cost"]),
            "benefits": [], "qualification": {"status": "unqualified", "assessor": None, "scheme": None, "receipt_sha256": None},
        }
        self.assertTrue(validate_evidence(evidence))
        for changes in ({"outcome": "passed"}, {"kind": "software_test"},
                        {"qualification": {"status": "qualified", "assessor": "self", "scheme": "invented", "receipt_sha256": "0" * 64}}):
            with self.assertRaises(ConformanceError):
                validate_evidence({**evidence, **changes})


if __name__ == "__main__":
    unittest.main(verbosity=2)
