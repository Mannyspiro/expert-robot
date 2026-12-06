"""Small resumable public/synthetic experiment graph on Merlin's existing outbox.

One bounded stage runs at a time. The canonical registry owns artifacts and the
existing MerlinEventOutbox owns jobs, leases, retries and completion. Only a run
definition/budget checkpoint table is added to that same SQLite database.

This is not a provider, daemon, automatic research service or production security
route. Classification is a caller assertion. Dispatchers must enforce their own
request deadline; this module rejects late results but cannot preempt arbitrary
Python functions. An expired attempt retains conservative usage reservations.
Integer token/cost ceilings are contracts the dispatcher must actually enforce.
Use None when a provider supplies no enforceable ceiling; a finite run budget
then blocks dispatch. Neither request wording nor a declared number meters an API.
"""
from __future__ import annotations

from contextlib import closing, contextmanager
from dataclasses import asdict, dataclass
import hashlib
import json
import math
import os
import re
import sqlite3
import time
from typing import Any, Callable, Mapping
from uuid import uuid4

try:
    import fcntl
except ImportError:
    fcntl = None

from .artifact_ref import ArtifactRef
from .branch_research import Branch, branch_catalogue
from .event_outbox import LeaseConflict, MerlinEventOutbox, OutboxConflict
from .project_registry import MerlinRegistry

_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,95}\Z")
ROLES = frozenset({"proposer", "challenger", "verifier", "synthesis"})
MAX_ARTIFACT_BYTES = 1024 * 1024


def _json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def _id(value, name):
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise ValueError(f"{name} must be a bounded safe identifier")
    return value


def _int(value, name, maximum=10**12):
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError(f"{name} must be a bounded nonnegative integer")
    return value


def _seconds(value, name, maximum):
    if type(value) not in (int, float) or not math.isfinite(value) or not 0 < value <= maximum:
        raise ValueError(f"{name} must be positive and bounded")
    return float(value)


@dataclass(frozen=True)
class Node:
    node_id: str
    role: str
    dependencies: tuple[str, ...] = ()

    def __post_init__(self):
        _id(self.node_id, "node_id")
        if self.role not in ROLES or not isinstance(self.dependencies, tuple):
            raise ValueError("a known role and a dependency tuple are required")
        for value in self.dependencies:
            _id(value, "dependency")


@dataclass(frozen=True)
class Budget:
    elapsed_seconds: float = 3600
    tokens: int | None = 4096
    result_bytes: int = 1024 * 1024
    cost_microusd: int | None = None
    attempts_per_node: int = 3

    def __post_init__(self):
        _seconds(self.elapsed_seconds, "elapsed_seconds", 30 * 86400)
        if self.tokens is not None:
            _int(self.tokens, "tokens")
        _int(self.result_bytes, "result_bytes", 32 * MAX_ARTIFACT_BYTES)
        if self.cost_microusd is not None:
            _int(self.cost_microusd, "cost_microusd")
        if type(self.attempts_per_node) is not int or not 1 <= self.attempts_per_node <= 10:
            raise ValueError("attempts_per_node must be 1..10")


@dataclass(frozen=True)
class CallLimits:
    """Dispatcher-enforced ceilings; None explicitly means unmetered usage."""

    timeout_seconds: float = 120
    token_ceiling: int | None = 256
    result_byte_ceiling: int = 64 * 1024
    cost_ceiling_microusd: int | None = None

    def __post_init__(self):
        _seconds(self.timeout_seconds, "timeout_seconds", 120)
        if self.token_ceiling is not None:
            _int(self.token_ceiling, "token_ceiling")
        _int(self.result_byte_ceiling, "result_byte_ceiling", MAX_ARTIFACT_BYTES)
        if self.result_byte_ceiling < 1:
            raise ValueError("result_byte_ceiling must be positive")
        if self.cost_ceiling_microusd is not None:
            _int(self.cost_ceiling_microusd, "cost_ceiling_microusd")


@dataclass(frozen=True)
class StepResult:
    payload: Mapping[str, Any]
    tokens_used: int | None = None
    cost_microusd: int | None = None
    evidence_kind: str = "proposal"

    def __post_init__(self):
        if not isinstance(self.payload, Mapping) or self.evidence_kind not in {"proposal", "observation"}:
            raise ValueError("a result must contain an object and proposal/observation classification")
        if self.tokens_used is not None:
            _int(self.tokens_used, "tokens_used")
        if self.cost_microusd is not None:
            _int(self.cost_microusd, "cost_microusd")


@dataclass(frozen=True)
class Dispatch:
    run_id: str
    request_id: str
    node: Node
    input: Mapping[str, Any]
    dependencies: Mapping[str, Any]
    event_id: str
    worker_id: str
    lease_token: str
    attempt: int
    deadline: float
    limits: CallLimits


class BudgetExceeded(RuntimeError):
    pass


class ExperimentGraph:
    """A minimal serial DAG executor; outbox state remains authoritative.

    A caller-supplied deterministic verifier can approve a verifier-stage result.
    Ordinary handler output cannot self-assert verified status. Approval is scoped
    to that callable's check, never a general scientific or production approval.
    This prototype requires POSIX local file locking for coordinated publication.
    """

    def __init__(self, registry: MerlinRegistry, *, project_id="experiment-qualification",
                 clock=time.time, verifier: Callable[[Dispatch, Mapping], bool] | None = None):
        _id(project_id, "project_id")
        if not callable(clock) or (verifier is not None and not callable(verifier)):
            raise ValueError("clock and optional verifier must be callable")
        self.registry, self.project_id, self.clock, self.verifier = registry, project_id, clock, verifier
        self.outbox = MerlinEventOutbox(registry.db_path)
        try:
            prior = registry.inventory(project_id)
        except KeyError:
            registry.register_project(project_id, "Public/synthetic experiment qualification",
                                      metadata={"content_scope": "public_or_synthetic"})
        else:
            if prior["metadata"].get("content_scope") != "public_or_synthetic":
                raise PermissionError("existing project has no public/synthetic qualification scope")
        with closing(self._db()) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS experiment_graph_runs(
                run_id TEXT PRIMARY KEY, project_id TEXT NOT NULL,
                request_id TEXT NOT NULL, definition_sha TEXT NOT NULL, definition_ref TEXT NOT NULL,
                status TEXT NOT NULL, created_at REAL NOT NULL, updated_at REAL NOT NULL,
                accounting_json TEXT NOT NULL, stop_reason TEXT,
                UNIQUE(project_id,request_id))""")

    def _db(self):
        db = sqlite3.connect(self.registry.db_path, timeout=10)
        db.row_factory = sqlite3.Row
        return db

    @contextmanager
    def _locked(self):
        if fcntl is None:
            raise RuntimeError("experiment qualification requires POSIX local locking")
        descriptor = os.open(self.registry.root / "experiment-graph.lock",
                             os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0), 0o600)
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX)
            yield
        finally:
            os.close(descriptor)

    def _load(self, run_id):
        _id(run_id, "run_id")
        with closing(self._db()) as db:
            row = db.execute("SELECT * FROM experiment_graph_runs WHERE run_id=? AND project_id=?",
                             (run_id, self.project_id)).fetchone()
        if row is None:
            raise KeyError(run_id)
        run = dict(row)
        run["accounting"] = json.loads(run.pop("accounting_json"))
        run["definition_ref"] = json.loads(run["definition_ref"])
        if ArtifactRef.from_mapping(run["definition_ref"]).sha256 != run["definition_sha"]:
            raise RuntimeError("experiment definition identity differs from its checkpoint")
        definition = json.loads(self.registry.read_artifact_ref(run["definition_ref"], max_bytes=128 * 1024)["content"])
        return run, definition

    def _save(self, run):
        with closing(self._db()) as db, db:
            db.execute("UPDATE experiment_graph_runs SET status=?,updated_at=?,accounting_json=?,stop_reason=? WHERE run_id=?",
                       (run["status"], self.clock(), _json(run["accounting"]), run.get("stop_reason"), run["run_id"]))

    @staticmethod
    def _event_key(run_id, node_id):
        return "experiment:" + run_id + ":" + node_id

    def _event(self, run_id, node_id):
        event_id = "evt_" + hashlib.sha256(self._event_key(run_id, node_id).encode()).hexdigest()
        return self.outbox.get(event_id)

    def create(self, request_id: str, nodes: tuple[Node, ...], payload: Mapping[str, Any], *,
               content_class="synthetic", budget=Budget(), limits=CallLimits()) -> str:
        _id(request_id, "request_id")
        if content_class not in {"synthetic", "public"}:
            raise PermissionError("private or unqualified content is not supported")
        if (not isinstance(nodes, tuple) or not all(isinstance(n, Node) for n in nodes)
                or not isinstance(payload, Mapping)):
            raise ValueError("bounded node tuple and input object required")
        if not isinstance(budget, Budget) or not isinstance(limits, CallLimits):
            raise ValueError("typed budget and call limits required")
        branch_catalogue([Branch(n.node_id, n.role, 0, n.dependencies) for n in nodes])
        definition = {"schema": "merlin-experiment-definition/1", "content_class": content_class,
                      "nodes": [asdict(n) for n in sorted(nodes, key=lambda n: n.node_id)],
                      "input": dict(payload), "budget": asdict(budget), "limits": asdict(limits)}
        encoded = _json(definition).encode()
        if len(encoded) > 128 * 1024:
            raise ValueError("experiment definition exceeds 128 KiB")
        digest = hashlib.sha256(encoded).hexdigest()
        with self._locked():
            with closing(self._db()) as db:
                old = db.execute("SELECT run_id,definition_sha FROM experiment_graph_runs WHERE project_id=? AND request_id=?",
                                 (self.project_id, request_id)).fetchone()
            if old:
                if old["definition_sha"] != digest:
                    raise OutboxConflict("request ID was reused for a different experiment")
                return old["run_id"]
            run_id = uuid4().hex
            path = f"experiments/{run_id}/definition.json"
            self.registry.put_artifact(self.project_id, path, encoded, "application/json")
            ref = self.registry.artifact_ref(self.project_id, path)
            now = self.clock()
            with closing(self._db()) as db, db:
                db.execute("INSERT INTO experiment_graph_runs VALUES(?,?,?,?,?,'running',?,?,?,NULL)",
                           (run_id, self.project_id, request_id, digest, _json(ref), now, now, _json({"attempts": {}})))
            return run_id

    @staticmethod
    def _totals(accounting):
        rows = list(accounting["attempts"].values())
        unknown_tokens = sum(r.get("tokens_actual") is None for r in rows)
        unknown_cost = sum(r.get("cost_actual") is None for r in rows)
        unbounded_tokens = any(r.get("tokens_actual") is None and r["token_ceiling"] is None for r in rows)
        unbounded_cost = any(r.get("cost_actual") is None and r["cost_ceiling"] is None for r in rows)
        return {
            "tokens_charged": None if unbounded_tokens else sum(r["token_ceiling"] if r.get("tokens_actual") is None else r["tokens_actual"] for r in rows),
            "tokens_measured": None if unknown_tokens else sum(r["tokens_actual"] for r in rows),
            "token_usage_unknown_attempts": unknown_tokens,
            "result_bytes_charged": sum(r["byte_ceiling"] if r.get("bytes_actual") is None else r["bytes_actual"] for r in rows),
            "cost_charged_microusd": None if unbounded_cost else sum((r["cost_ceiling"] or 0) if r.get("cost_actual") is None else r["cost_actual"] for r in rows),
            "cost_measured_microusd": None if unknown_cost else sum(r["cost_actual"] for r in rows),
            "cost_unknown_attempts": unknown_cost,
        }

    def _stop(self, run, definition, status, reason):
        run["status"], run["stop_reason"] = status, reason
        self._save(run)
        for node in definition["nodes"]:
            event = self._event(run["run_id"], node["node_id"])
            if event and event["state"] not in {"acknowledged", "cancelled", "quarantined"}:
                self.outbox.cancel(event["event_id"], "experiment-graph", reason, now=self.clock())

    def claim(self, run_id, worker_id="local-worker") -> Dispatch | None:
        _id(worker_id, "worker_id")
        with self._locked():
            run, definition = self._load(run_id)
            if run["status"] != "running":
                return None
            now = self.clock()
            budget, limits = Budget(**definition["budget"]), CallLimits(**definition["limits"])
            nodes = [Node(n["node_id"], n["role"], tuple(n["dependencies"])) for n in definition["nodes"]]
            events = {node.node_id: self._event(run_id, node.node_id) for node in nodes}
            # Reconcile a crash after durable outbox acknowledgement, before the
            # small accounting checkpoint was written. The outbox owns truth.
            for event in events.values():
                if event and event["state"] == "acknowledged":
                    result = event["result"]
                    key = event["event_id"] + ":" + str(result["attempt"])
                    if key in run["accounting"]["attempts"]:
                        run["accounting"]["attempts"][key].update(result["usage"], state="completed")
            if all(event and event["state"] == "acknowledged" for event in events.values()):
                run["status"] = "completed"
                self._save(run)
                return None
            if now - run["created_at"] >= budget.elapsed_seconds:
                self._stop(run, definition, "budget_exhausted", "elapsed_time_limit")
                return None
            if any(event and event["state"] in {"cancelled", "quarantined"} for event in events.values()):
                self._stop(run, definition, "failed", "stage_unavailable")
                return None
            if any(event and event["state"] == "leased" and event["lease_expires_at"] > now for event in events.values()):
                return None
            ready = [n for n in nodes if not (events[n.node_id] and events[n.node_id]["state"] == "acknowledged")
                     and all(events[p] and events[p]["state"] == "acknowledged" for p in n.dependencies)]
            if not ready:
                raise RuntimeError("valid experiment has no executable stage")
            node = ready[0]
            event = events[node.node_id] or self.outbox.enqueue(
                self._event_key(run_id, node.node_id), "experiment." + run_id,
                {"run_id": run_id, "node_id": node.node_id, "definition_ref": run["definition_ref"]}, now=now)
            if event["attempts"] >= budget.attempts_per_node:
                self._stop(run, definition, "failed", "attempt_limit")
                return None
            attempt_key = event["event_id"] + ":" + str(event["attempts"] + 1)
            if attempt_key not in run["accounting"]["attempts"]:
                proposed = {"token_ceiling": limits.token_ceiling, "byte_ceiling": limits.result_byte_ceiling,
                            "cost_ceiling": limits.cost_ceiling_microusd, "tokens_actual": None,
                            "bytes_actual": None, "cost_actual": None, "state": "reserved"}
                run["accounting"]["attempts"][attempt_key] = proposed
                totals = self._totals(run["accounting"])
                unknown_tokens = budget.tokens is not None and limits.token_ceiling is None
                unknown_cost = budget.cost_microusd is not None and limits.cost_ceiling_microusd is None
                exceeded = ((budget.tokens is not None and totals["tokens_charged"] is not None
                             and totals["tokens_charged"] > budget.tokens)
                            or totals["result_bytes_charged"] > budget.result_bytes
                            or (budget.cost_microusd is not None and totals["cost_charged_microusd"] is not None
                                and totals["cost_charged_microusd"] > budget.cost_microusd))
                if unknown_tokens or unknown_cost or exceeded:
                    del run["accounting"]["attempts"][attempt_key]
                    reason = "unknown_token_ceiling" if unknown_tokens else "unknown_cost_ceiling" if unknown_cost else "resource_reservation_limit"
                    self._stop(run, definition, "budget_exhausted", reason)
                    return None
                # Reserve before claiming. A crash in between reuses this same
                # event/attempt reservation; it cannot produce an uncharged call.
            run["accounting"]["attempts"][attempt_key]["deadline"] = min(now + limits.timeout_seconds, run["created_at"] + budget.elapsed_seconds)
            self._save(run)
            leased = self.outbox.claim_next(worker_id, topics=("experiment." + run_id,),
                                            lease_seconds=min(limits.timeout_seconds + 5, budget.elapsed_seconds - (now - run["created_at"])), now=now)
            if leased is None:
                return None
            if leased["event_id"] != event["event_id"]:
                raise RuntimeError("unexpected experiment event claimed")
            return self._dispatch(run, definition, node, leased)

    def _dispatch(self, run, definition, node, event):
        dependencies = {}
        for parent in node.dependencies:
            ref = self._event(run["run_id"], parent)["result"]["artifact_ref"]
            dependencies[parent] = json.loads(self.registry.read_artifact_ref(ref, max_bytes=MAX_ARTIFACT_BYTES)["content"])
        key = event["event_id"] + ":" + str(event["attempts"])
        return Dispatch(run["run_id"], run["request_id"], node, definition["input"], dependencies,
                        event["event_id"], event["lease_owner"], event["lease_token"], event["attempts"],
                        run["accounting"]["attempts"][key]["deadline"], CallLimits(**definition["limits"]))

    def current_dispatch(self, run_id, worker_id="local-worker") -> Dispatch | None:
        """Recover this trusted local worker's current lease; no new call is started."""
        _id(worker_id, "worker_id")
        with self._locked():
            run, definition = self._load(run_id)
            if run["status"] != "running":
                return None
            for spec in definition["nodes"]:
                event = self._event(run_id, spec["node_id"])
                if event and event["state"] == "leased" and event["lease_owner"] == worker_id and event["lease_expires_at"] > self.clock():
                    node = Node(spec["node_id"], spec["role"], tuple(spec["dependencies"]))
                    return self._dispatch(run, definition, node, event)
            return None

    def bind_external_run(self, dispatch, *, provider, external_run_id):
        """Checkpoint an existing public/synthetic provider run ID, not credentials."""
        _id(provider, "provider")
        _id(external_run_id, "external_run_id")
        with self._locked():
            run, _ = self._load(dispatch.run_id)
            self._active(dispatch, self.clock())
            key = dispatch.event_id + ":" + str(dispatch.attempt)
            old = run["accounting"]["attempts"][key].get("external")
            value = {"provider": provider, "run_id": external_run_id}
            if old is not None and old != value:
                raise OutboxConflict("attempt already names a different external run")
            run["accounting"]["attempts"][key]["external"] = value
            self._save(run)

    def _active(self, dispatch, now):
        event = self.outbox.get(dispatch.event_id)
        if event is None:
            raise LeaseConflict("experiment event is absent")
        if (event["state"] != "leased" or event["lease_owner"] != dispatch.worker_id
                or event["lease_token"] != dispatch.lease_token or event["attempts"] != dispatch.attempt
                or event["lease_expires_at"] <= now
                or event["payload"].get("run_id") != dispatch.run_id
                or event["payload"].get("node_id") != dispatch.node.node_id):
            raise LeaseConflict("current experiment lease and fencing token required")
        return event

    @staticmethod
    def _output_path(dispatch):
        return f"experiments/{dispatch.run_id}/attempt-output/{dispatch.node.node_id}-{dispatch.attempt}.json"

    def _candidate(self, dispatch):
        """Recover an immutable pre-ACK output; never create a second version."""
        try:
            ref = self.registry.artifact_ref(self.project_id, self._output_path(dispatch))
        except KeyError:
            return None, None
        if ref["version"] != 1:
            raise RuntimeError("an experiment attempt output must be immutable")
        content = self.registry.read_artifact_ref(ref, max_bytes=MAX_ARTIFACT_BYTES)["content"]
        return ref, content

    def finish(self, dispatch: Dispatch, result: StepResult) -> dict:
        if not isinstance(dispatch, Dispatch) or not isinstance(result, StepResult):
            raise TypeError("typed dispatch and result required")
        payload = json.loads(_json(dict(result.payload)))
        fingerprint = hashlib.sha256(_json({"payload": payload, "tokens": result.tokens_used,
                                            "cost": result.cost_microusd, "kind": result.evidence_kind}).encode()).hexdigest()
        with self._locked():
            run, definition = self._load(dispatch.run_id)
            event = self.outbox.get(dispatch.event_id)
            if event and event["state"] == "acknowledged":
                old = event["result"]
                if old["fence"] == dispatch.lease_token and old["result_fingerprint"] == fingerprint:
                    return old
                raise LeaseConflict("completed result belongs to another fenced attempt")
            if run["status"] != "running":
                raise LeaseConflict("experiment is no longer running")
            now = self.clock()
            event = self._active(dispatch, now)
            spec = next((s for s in definition["nodes"] if s["node_id"] == event["payload"]["node_id"]), None)
            if spec is None or event["payload"].get("run_id") != dispatch.run_id:
                raise LeaseConflict("lease does not identify this graph stage")
            node = Node(spec["node_id"], spec["role"], tuple(spec["dependencies"]))
            trusted = self._dispatch(run, definition, node, event)
            if (dispatch.node != trusted.node or dispatch.limits != trusted.limits
                    or dispatch.deadline != trusted.deadline or dispatch.request_id != trusted.request_id):
                raise LeaseConflict("worker cannot change the canonical stage or its bounds")
            # Use canonical input/dependency bytes, not a worker-mutated snapshot,
            # when checking evidence or selecting accounting limits.
            dispatch = trusted
            artifact_ref, candidate = self._candidate(dispatch)
            if candidate is not None and json.loads(candidate).get("result_fingerprint") != fingerprint:
                raise OutboxConflict("an attempt already retains a different result candidate")
            key = dispatch.event_id + ":" + str(dispatch.attempt)
            persisted_bytes = len(candidate) if candidate is not None else 0

            def rejected(category, *, stop=False):
                # Provider-reported usage remains measured even when its output
                # is rejected. A persisted pre-ACK candidate still costs bytes.
                run["accounting"]["attempts"][key].update(
                    tokens_actual=result.tokens_used, cost_actual=result.cost_microusd,
                    bytes_actual=persisted_bytes, state=category)
                if stop:
                    self._stop(run, definition, "budget_exhausted", category)
                else:
                    self._save(run)

            def bounded_now():
                current = self.clock()
                if current >= dispatch.deadline:
                    rejected("timeout")
                    raise TimeoutError("bounded stage deadline elapsed; result was not committed")
                self._active(dispatch, current)
                return current

            bounded_now()
            limits = dispatch.limits
            if ((limits.token_ceiling is not None and result.tokens_used is not None
                 and result.tokens_used > limits.token_ceiling)
                    or (limits.cost_ceiling_microusd is not None and result.cost_microusd is not None
                        and result.cost_microusd > limits.cost_ceiling_microusd)):
                rejected("reported_usage_limit", stop=True)
                raise BudgetExceeded("reported usage exceeds the reserved call ceiling")
            evidence = result.evidence_kind
            if dispatch.node.role == "verifier":
                if self.verifier is None or self.verifier(dispatch, payload) is not True:
                    rejected("verification_failed")
                    raise ValueError("deterministic verifier unavailable or rejected the result")
                evidence = "verified_result"
            bounded_now()
            body = {"schema": "merlin-experiment-result/1", "run_id": dispatch.run_id,
                    "node_id": dispatch.node.node_id, "role": dispatch.node.role,
                    "attempt": dispatch.attempt, "content_class": definition["content_class"],
                    "evidence_class": evidence, "verification_scope": "configured_deterministic_check" if evidence == "verified_result" else "none",
                    "payload": payload, "result_fingerprint": fingerprint,
                    "dependency_artifact_refs": {p: self._event(dispatch.run_id, p)["result"]["artifact_ref"] for p in dispatch.node.dependencies}}
            encoded = _json(body).encode()
            if len(encoded) > limits.result_byte_ceiling:
                rejected("result_byte_limit", stop=True)
                raise BudgetExceeded("result artifact exceeds its reserved byte ceiling")
            bounded_now()
            if candidate is None:
                path = self._output_path(dispatch)
                self.registry.put_artifact(self.project_id, path, encoded, "application/json")
                artifact_ref = self.registry.artifact_ref(self.project_id, path)
                persisted_bytes = len(encoded)
            elif candidate != encoded:
                raise OutboxConflict("an attempt cannot alter its persisted evidence candidate")
            usage = {"tokens_actual": result.tokens_used, "cost_actual": result.cost_microusd, "bytes_actual": len(encoded)}
            receipt = {"artifact_ref": artifact_ref, "evidence_class": evidence, "attempt": dispatch.attempt,
                       "fence": dispatch.lease_token, "result_fingerprint": fingerprint, "usage": usage}
            # Verification and filesystem work can consume the remaining time.
            # The final lease and deadline check must use a fresh timestamp.
            now = bounded_now()
            self.outbox.acknowledge(dispatch.event_id, dispatch.worker_id, dispatch.lease_token, result=receipt, now=now)
            run["accounting"]["attempts"][key].update(usage, state="completed")
            if all((e := self._event(dispatch.run_id, n["node_id"])) and e["state"] == "acknowledged" for n in definition["nodes"]):
                run["status"] = "completed"
            self._save(run)
            return receipt

    def fail(self, dispatch: Dispatch, category="handler_error", *, retryable=True):
        if category not in {"timeout", "handler_error", "verification_failed", "budget_violation"}:
            raise ValueError("fixed failure category required")
        with self._locked():
            run, definition = self._load(dispatch.run_id)
            if run["status"] != "running":
                raise LeaseConflict("experiment is no longer running")
            now = self.clock()
            self._active(dispatch, now)
            budget = Budget(**definition["budget"])
            event = self.outbox.retry(dispatch.event_id, dispatch.worker_id, dispatch.lease_token, category,
                                      max_attempts=budget.attempts_per_node if retryable else dispatch.attempt, now=now)
            key = dispatch.event_id + ":" + str(dispatch.attempt)
            # A crash can leave an unacknowledged artifact. It remains retained
            # and charged even if this attempt is retried or quarantined.
            _, candidate = self._candidate(dispatch)
            run["accounting"]["attempts"][key].update(state=category, bytes_actual=len(candidate) if candidate is not None else 0)
            if event["state"] == "quarantined":
                run["status"], run["stop_reason"] = "failed", category
            self._save(run)

    def cancel(self, run_id):
        with self._locked():
            run, definition = self._load(run_id)
            if run["status"] not in {"completed", "cancelled"}:
                self._stop(run, definition, "cancelled", "operator_cancelled")
        return self.checkpoint(run_id)

    def execute_next(self, run_id, dispatch_handler: Callable[[Dispatch], StepResult], *, worker_id="local-worker"):
        """Invoke one cooperative bounded handler; never silently extend its timeout."""
        dispatch = self.claim(run_id, worker_id)
        if dispatch is None:
            return None
        try:
            result = dispatch_handler(dispatch)
            return self.finish(dispatch, result)
        except TimeoutError:
            try:
                self.fail(dispatch, "timeout")
            except LeaseConflict:
                pass  # The expired lease is retryable; stale work cannot commit.
        except BudgetExceeded:
            try:
                self.fail(dispatch, "budget_violation", retryable=False)
            except LeaseConflict:
                pass  # finish already stopped the graph on measured overspend.
        except LeaseConflict:
            return None
        except Exception:
            # Never persist arbitrary provider exception strings or credentials.
            try:
                self.fail(dispatch, "handler_error")
            except LeaseConflict:
                pass
        return None

    def checkpoint(self, run_id):
        run, definition = self._load(run_id)
        nodes = []
        for node in definition["nodes"]:
            event = self._event(run_id, node["node_id"])
            accounting = None
            if event and event["attempts"]:
                key = event["event_id"] + ":" + str(event["attempts"])
                accounting = run["accounting"]["attempts"].get(key)
                if event["state"] == "acknowledged" and accounting is not None:
                    accounting.update(event["result"]["usage"], state="completed")
            nodes.append({"node_id": node["node_id"], "role": node["role"],
                          "dependencies": node["dependencies"], "state": event["state"] if event else "waiting",
                          "attempts": event["attempts"] if event else 0,
                          "failure_category": event["last_error"] if event else None,
                          "artifact_ref": event["result"]["artifact_ref"] if event and event["result"] else None,
                          "evidence_class": event["result"]["evidence_class"] if event and event["result"] else None,
                          "lease_expired": bool(event and event["state"] == "leased" and event["lease_expires_at"] <= self.clock()),
                          "external_run": accounting.get("external") if accounting else None})
        if run["status"] == "running" and all(n["state"] == "acknowledged" for n in nodes):
            run["status"] = "completed"
        history = [{"event_id": key.rsplit(":", 1)[0], "attempt": int(key.rsplit(":", 1)[1]),
                    "state": value["state"], "external_run": value.get("external"),
                    "tokens_measured": value.get("tokens_actual"), "cost_measured_microusd": value.get("cost_actual"),
                    "result_bytes_measured": value.get("bytes_actual")}
                   for key, value in run["accounting"]["attempts"].items()]
        return {"schema": "merlin-experiment-checkpoint/1", "run_id": run_id, "request_id": run["request_id"],
                "status": run["status"], "stop_reason": run.get("stop_reason"), "definition_ref": run["definition_ref"],
                "content_class": definition["content_class"], "nodes": nodes,
                "elapsed_seconds": max(0, self.clock() - run["created_at"]),
                "budget": definition["budget"], "accounting": self._totals(run["accounting"]), "attempt_history": history,
                "production_qualified": False, "automatic_background_execution": False}


__all__ = ["Node", "Budget", "CallLimits", "StepResult", "Dispatch", "ExperimentGraph", "BudgetExceeded"]
