"""Local deterministic qualification; no provider/model/network credentials."""
from dataclasses import dataclass, replace
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from merlin.event_outbox import LeaseConflict, OutboxConflict
from merlin.experiment_graph import Budget, BudgetExceeded, CallLimits, ExperimentGraph, Node, StepResult
from merlin.project_registry import MerlinRegistry


class Clock:
    value = 1000.0
    def __call__(self): return self.value


def verify_square(dispatch, payload):
    return payload.get("square") == dispatch.input["n"] ** 2


class ExperimentGraphTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.registry = MerlinRegistry(self.temp.name)
        self.clock = Clock()
        self.graph = ExperimentGraph(self.registry, clock=self.clock, verifier=verify_square)
        self.budget = Budget(elapsed_seconds=100, tokens=100, result_bytes=20000, cost_microusd=0)
        self.limits = CallLimits(timeout_seconds=5, token_ceiling=10, result_byte_ceiling=4096, cost_ceiling_microusd=0)

    def create(self, nodes=(Node("a", "proposer"),), **kwargs):
        return self.graph.create("synthetic-request", nodes, {"n": 7},
                                 budget=kwargs.pop("budget", self.budget),
                                 limits=kwargs.pop("limits", self.limits), **kwargs)

    def result(self, **kwargs):
        return StepResult(kwargs or {"square": 49}, tokens_used=2, cost_microusd=0)

    def test_propose_check_save_reopens_and_keeps_evidence_typed(self):
        nodes = (Node("save", "synthesis", ("check",)), Node("check", "verifier", ("propose",)), Node("propose", "proposer"))
        run = self.create(nodes)
        first = self.graph.claim(run)
        self.assertEqual(first.node.node_id, "propose")
        self.assertIsNone(self.graph.claim(run, "another-worker"))
        a = self.graph.finish(first, self.result())
        self.assertEqual(a["evidence_class"], "proposal")
        self.graph = ExperimentGraph(MerlinRegistry(self.temp.name), clock=self.clock, verifier=verify_square)
        second = self.graph.claim(run)
        self.assertEqual(second.node.node_id, "check")
        self.assertEqual(second.dependencies["propose"]["payload"]["square"], 49)
        b = self.graph.finish(second, self.result())
        self.assertEqual(b["evidence_class"], "verified_result")
        third = self.graph.claim(run)
        c = self.graph.finish(third, self.result())
        self.assertEqual(c["evidence_class"], "proposal")
        checkpoint = self.graph.checkpoint(run)
        self.assertEqual(checkpoint["status"], "completed")
        self.assertEqual(checkpoint["accounting"]["tokens_measured"], 6)
        self.assertEqual(checkpoint["accounting"]["cost_unknown_attempts"], 0)
        self.assertIsNone(self.graph.claim(run))
        for receipt in (a, b, c):
            self.assertTrue(self.registry.resolve_artifact_ref(receipt["artifact_ref"])["verified"])

    def test_duplicate_request_and_completion_are_idempotent_not_overwrites(self):
        run = self.create()
        self.assertEqual(run, self.create())
        with self.assertRaises(OutboxConflict):
            self.graph.create("synthetic-request", (Node("a", "proposer"),), {"n": 8}, budget=self.budget, limits=self.limits)
        dispatch = self.graph.claim(run)
        first = self.graph.finish(dispatch, self.result())
        self.assertEqual(first, self.graph.finish(dispatch, self.result()))
        with self.assertRaises(LeaseConflict):
            self.graph.finish(dispatch, self.result(square=999))

    def test_timeout_is_retryable_and_unknown_usage_is_not_reported_free(self):
        run = self.create()
        def timed_out(dispatch):
            raise TimeoutError("synthetic provider message should not persist")
        self.graph.execute_next(run, timed_out)
        before = self.graph.checkpoint(run)
        self.assertEqual(before["nodes"][0]["state"], "pending")
        self.assertEqual(before["nodes"][0]["failure_category"], "timeout")
        self.assertEqual(before["accounting"]["tokens_charged"], 10)
        self.assertIsNone(before["accounting"]["tokens_measured"])
        self.assertEqual(before["accounting"]["token_usage_unknown_attempts"], 1)
        resumed = ExperimentGraph(MerlinRegistry(self.temp.name), clock=self.clock)
        second = resumed.claim(run)
        self.assertEqual(second.attempt, 2)
        resumed.finish(second, self.result())
        after = resumed.checkpoint(run)
        self.assertEqual(after["status"], "completed")
        self.assertEqual(after["accounting"]["tokens_charged"], 12)

    def test_expired_worker_is_fenced_and_cannot_publish_result(self):
        run = self.create()
        old = self.graph.claim(run, "worker-a")
        self.clock.value += 11
        current = self.graph.claim(run, "worker-b")
        artifacts_before = len(self.registry.inventory("experiment-qualification")["artifacts"])
        with self.assertRaises(LeaseConflict):
            self.graph.finish(old, self.result())
        self.assertEqual(len(self.registry.inventory("experiment-qualification")["artifacts"]), artifacts_before)
        self.graph.finish(current, self.result())
        self.assertEqual(self.graph.checkpoint(run)["accounting"]["tokens_charged"], 12)

    def test_worker_cannot_forge_larger_limits_or_later_deadline(self):
        run = self.create()
        dispatch = self.graph.claim(run)
        for forged in (replace(dispatch, deadline=dispatch.deadline + 100),
                       replace(dispatch, limits=replace(dispatch.limits, token_ceiling=1000)),
                       replace(dispatch, node=Node("a", "verifier"))):
            with self.subTest(forged=forged.node.role), self.assertRaises(LeaseConflict):
                self.graph.finish(forged, self.result())
        self.graph.finish(dispatch, self.result())

    def test_verifier_reads_canonical_input_not_worker_mutation(self):
        run = self.create((Node("a", "verifier"),))
        dispatch = self.graph.claim(run)
        dispatch.input["n"] = 8
        with self.assertRaisesRegex(ValueError, "verifier"):
            self.graph.finish(dispatch, self.result(square=64))
        self.graph.finish(dispatch, self.result(square=49))

    def test_unconfigured_or_failing_verifier_cannot_promote_evidence(self):
        run = self.create((Node("a", "verifier"),))
        self.graph.verifier = None
        dispatch = self.graph.claim(run)
        with self.assertRaises(ValueError):
            self.graph.finish(dispatch, self.result())
        self.assertIsNone(self.graph.checkpoint(run)["nodes"][0]["artifact_ref"])
        with self.assertRaises(ValueError):
            StepResult({"claimed": True}, evidence_kind="verified_result")

    def test_unknown_cost_ceiling_blocks_finite_budget_but_stays_unknown_when_allowed(self):
        run = self.create(limits=replace(self.limits, cost_ceiling_microusd=None))
        self.assertIsNone(self.graph.claim(run))
        self.assertEqual(self.graph.checkpoint(run)["stop_reason"], "unknown_cost_ceiling")
        other = self.graph.create("unknown-cost-allowed", (Node("a", "proposer"),), {"n": 7},
                                  budget=replace(self.budget, cost_microusd=None),
                                  limits=replace(self.limits, cost_ceiling_microusd=None))
        dispatch = self.graph.claim(other)
        self.graph.finish(dispatch, StepResult({"square": 49}, tokens_used=2, cost_microusd=None))
        accounting = self.graph.checkpoint(other)["accounting"]
        self.assertIsNone(accounting["cost_charged_microusd"])
        self.assertIsNone(accounting["cost_measured_microusd"])
        self.assertEqual(accounting["cost_unknown_attempts"], 1)

    def test_unmetered_tokens_are_explicit_and_block_a_finite_budget(self):
        run = self.create(limits=replace(self.limits, token_ceiling=None))
        self.assertIsNone(self.graph.claim(run))
        self.assertEqual(self.graph.checkpoint(run)["stop_reason"], "unknown_token_ceiling")
        other = self.graph.create("unmetered-tokens-allowed", (Node("a", "proposer"),), {"n": 7},
                                  budget=replace(self.budget, tokens=None),
                                  limits=replace(self.limits, token_ceiling=None))
        dispatch = self.graph.claim(other)
        before = self.graph.checkpoint(other)["accounting"]
        self.assertIsNone(before["tokens_charged"])
        self.assertIsNone(before["tokens_measured"])
        self.graph.finish(dispatch, StepResult({"square": 49}, tokens_used=None, cost_microusd=0))
        after = self.graph.checkpoint(other)["accounting"]
        self.assertIsNone(after["tokens_charged"])
        self.assertIsNone(after["tokens_measured"])
        self.assertEqual(after["token_usage_unknown_attempts"], 1)

    def test_token_byte_and_elapsed_budgets_stop_before_next_dispatch(self):
        for name, budget in (("tokens", replace(self.budget, tokens=9)),
                             ("bytes", replace(self.budget, result_bytes=100))):
            with self.subTest(name=name):
                run = self.graph.create("budget-" + name, (Node("a", "proposer"),), {"n": 7}, budget=budget, limits=self.limits)
                self.assertIsNone(self.graph.claim(run))
                self.assertEqual(self.graph.checkpoint(run)["status"], "budget_exhausted")
        run = self.create()
        self.clock.value += 101
        self.assertIsNone(self.graph.claim(run))
        self.assertEqual(self.graph.checkpoint(run)["stop_reason"], "elapsed_time_limit")

    def test_late_or_oversized_completion_is_not_accepted(self):
        for name, result in (("bytes", StepResult({"text": "x" * 5000}, 2, 0)),
                             ("tokens", StepResult({"square": 49}, 11, 0))):
            with self.subTest(name=name):
                run = self.graph.create("exceeded-" + name, (Node("a", "proposer"),), {"n": 7},
                                        budget=self.budget, limits=self.limits)
                with self.assertRaises(BudgetExceeded):
                    self.graph.finish(self.graph.claim(run), result)
                self.assertEqual(self.graph.checkpoint(run)["status"], "budget_exhausted")
                self.assertIsNone(self.graph.checkpoint(run)["nodes"][0]["artifact_ref"])
        run = self.create()
        dispatch = self.graph.claim(run)
        self.clock.value += 6
        with self.assertRaises(TimeoutError):
            self.graph.finish(dispatch, self.result())
        self.assertIsNone(self.graph.checkpoint(run)["nodes"][0]["artifact_ref"])

    def test_verification_elapsed_time_is_checked_before_publication(self):
        run = self.create((Node("a", "verifier"),))
        def slow_verifier(dispatch, payload):
            self.clock.value += 100
            return True
        self.graph.verifier = slow_verifier
        artifacts_before = len(self.registry.inventory("experiment-qualification")["artifacts"])
        with self.assertRaises(TimeoutError):
            self.graph.finish(self.graph.claim(run), self.result())
        self.assertEqual(len(self.registry.inventory("experiment-qualification")["artifacts"]), artifacts_before)
        checkpoint = self.graph.checkpoint(run)
        self.assertIsNone(checkpoint["nodes"][0]["artifact_ref"])
        self.assertNotEqual(checkpoint["status"], "completed")
        self.assertEqual(checkpoint["accounting"]["tokens_measured"], 2)

    def test_known_overspend_remains_measured_when_rejected(self):
        run = self.create(budget=replace(self.budget, cost_microusd=20),
                          limits=replace(self.limits, cost_ceiling_microusd=5))
        self.assertIsNone(self.graph.execute_next(run, lambda dispatch: StepResult({"square": 49}, 15, 8)))
        checkpoint = self.graph.checkpoint(run)
        self.assertEqual(checkpoint["status"], "budget_exhausted")
        self.assertEqual(checkpoint["stop_reason"], "reported_usage_limit")
        self.assertEqual(checkpoint["accounting"]["tokens_measured"], 15)
        self.assertEqual(checkpoint["accounting"]["tokens_charged"], 15)
        self.assertEqual(checkpoint["accounting"]["cost_measured_microusd"], 8)
        self.assertEqual(checkpoint["accounting"]["cost_charged_microusd"], 8)
        self.assertIsNone(checkpoint["nodes"][0]["artifact_ref"])
        self.assertIsNone(self.graph.claim(run))

    def test_output_publication_cannot_turn_a_late_result_into_completion(self):
        run = self.create()
        dispatch = self.graph.claim(run)
        original = self.registry.put_artifact
        def slow_put(*args, **kwargs):
            result = original(*args, **kwargs)
            self.clock.value += 6
            return result
        with patch.object(self.registry, "put_artifact", side_effect=slow_put):
            with self.assertRaises(TimeoutError):
                self.graph.finish(dispatch, self.result())
        checkpoint = self.graph.checkpoint(run)
        self.assertIsNone(checkpoint["nodes"][0]["artifact_ref"])
        self.assertGreater(checkpoint["accounting"]["result_bytes_charged"], 0)
        self.graph.fail(dispatch, "timeout")
        self.assertGreater(self.graph.checkpoint(run)["accounting"]["result_bytes_charged"], 0)

    def test_pre_ack_candidate_is_immutable_and_identical_retry_recovers(self):
        run = self.create()
        dispatch = self.graph.claim(run)
        with patch.object(self.graph.outbox, "acknowledge", side_effect=OSError("synthetic crash before ACK")):
            with self.assertRaises(OSError):
                self.graph.finish(dispatch, self.result())
        with self.assertRaises(OutboxConflict):
            self.graph.finish(dispatch, self.result(square=999))
        receipt = self.graph.finish(dispatch, self.result())
        ref = receipt["artifact_ref"]
        history = self.registry.artifact_history(ref["project_id"], ref["logical_path"])
        self.assertEqual(len(history), 1)
        self.assertEqual(self.graph.checkpoint(run)["accounting"]["result_bytes_charged"], history[0]["size_bytes"])

    def test_cancellation_fences_work_without_losing_completed_checkpoint(self):
        run = self.create((Node("a", "proposer"), Node("b", "synthesis", ("a",))))
        first = self.graph.finish(self.graph.claim(run), self.result())
        current = self.graph.claim(run)
        checkpoint = self.graph.cancel(run)
        self.assertEqual(checkpoint["status"], "cancelled")
        self.assertEqual(checkpoint["nodes"][0]["artifact_ref"], first["artifact_ref"])
        with self.assertRaises(LeaseConflict):
            self.graph.finish(current, self.result())
        self.assertIsNone(self.graph.claim(run))

    def test_reservation_survives_crash_before_claim_without_double_charge(self):
        run = self.create()
        with patch.object(self.graph.outbox, "claim_next", side_effect=OSError("synthetic crash")):
            with self.assertRaises(OSError):
                self.graph.claim(run)
        reopened = ExperimentGraph(MerlinRegistry(self.temp.name), clock=self.clock)
        dispatch = reopened.claim(run)
        self.assertEqual(dispatch.attempt, 1)
        self.assertEqual(reopened.checkpoint(run)["accounting"]["tokens_charged"], 10)
        reopened.finish(dispatch, self.result())

    def test_outbox_acknowledgement_recovers_after_accounting_checkpoint_crash(self):
        run = self.create()
        dispatch = self.graph.claim(run)
        with patch.object(self.graph, "_save", side_effect=OSError("synthetic crash after acknowledgement")):
            with self.assertRaises(OSError):
                self.graph.finish(dispatch, self.result())
        self.clock.value += 101
        reopened = ExperimentGraph(MerlinRegistry(self.temp.name), clock=self.clock)
        self.assertIsNone(reopened.claim(run))
        checkpoint = reopened.checkpoint(run)
        self.assertEqual(checkpoint["status"], "completed")
        self.assertEqual(checkpoint["accounting"]["tokens_charged"], 2)
        self.assertIsNone(reopened.claim(run))

    def test_external_job_binding_and_same_worker_resume_are_durable(self):
        run = self.create()
        dispatch = self.graph.claim(run, "native-worker")
        self.graph.bind_external_run(dispatch, provider="synthetic-provider", external_run_id="synthetic-run-001")
        self.graph.bind_external_run(dispatch, provider="synthetic-provider", external_run_id="synthetic-run-001")
        with self.assertRaises(OutboxConflict):
            self.graph.bind_external_run(dispatch, provider="synthetic-provider", external_run_id="different-run")
        reopened = ExperimentGraph(MerlinRegistry(self.temp.name), clock=self.clock)
        resumed = reopened.current_dispatch(run, "native-worker")
        self.assertEqual(resumed.lease_token, dispatch.lease_token)
        self.assertEqual(resumed.attempt, dispatch.attempt)
        self.assertIsNone(reopened.current_dispatch(run, "other-worker"))
        self.assertEqual(reopened.checkpoint(run)["nodes"][0]["external_run"]["run_id"], "synthetic-run-001")
        self.assertNotIn(dispatch.lease_token, json.dumps(reopened.checkpoint(run)))
        reopened.finish(resumed, self.result())

    def test_invalid_dags_and_private_inputs_fail_before_artifact_write(self):
        @dataclass(frozen=True)
        class InvalidNode:
            node_id: str = "a"
            role: str = "unknown-role"
            dependencies: tuple = ()
        invalid = [(), (Node("a", "proposer", ("missing",)),),
                   (Node("a", "proposer", ("b",)), Node("b", "verifier", ("a",))),
                   (Node("a", "proposer"), Node("a", "synthesis")), (InvalidNode(),)]
        for nodes in invalid:
            with self.subTest(nodes=nodes), self.assertRaises(ValueError):
                self.create(nodes)
        for content_class in ("private", "business", "unqualified"):
            with self.subTest(content_class=content_class), self.assertRaises(PermissionError):
                self.create(content_class=content_class)
        self.assertEqual(self.registry.inventory("experiment-qualification")["artifacts"], [])
        with self.assertRaises(ValueError):
            CallLimits(timeout_seconds=121)
        with self.assertRaises(ValueError):
            Budget(elapsed_seconds=float("nan"))


if __name__ == "__main__":
    unittest.main()
