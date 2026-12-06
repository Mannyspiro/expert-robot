"""Draft 0.1 profile validator and LOCAL POSIX handoff simulator.

No model execution, boot image, hardware operation, network, credentials, or
distributed lease service. SHA-256 detects changes; it does not authenticate
an author. Fencing protects cooperating writers to one local store, not an
attacker who can replace the whole store or a forked copy of its filesystem.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import tempfile

VERSION = "0.1"
ROLES = ("researcher", "builder", "verifier")
CAPABILITIES = {
    "researcher": ["organize_public_evidence"],
    "builder": ["draft_bounded_assembly_plan"],
    "verifier": ["check_artifact_integrity"],
}
MAX_DATA_BYTES = 8192
MAX_FILE_BYTES = 262144
MAX_STORE_BYTES = 1048576
MAX_WRITES = 32
MAX_HANDOFFS = 16
ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,63}\Z")
SHA = re.compile(r"[a-f0-9]{64}\Z")


class ConformanceError(ValueError):
    """Input is outside this draft's implemented contract."""


class IntegrityError(ConformanceError):
    """Stored bytes or pinned identities differ from the expected artifact."""


class FencedWriter(ConformanceError):
    """This token no longer owns the active profile/revision."""


def require(condition, message):
    if not condition:
        raise ConformanceError(message)


def fields(value, names, label):
    require(type(value) is dict and set(value) == set(names), f"{label}: exact fields required")


def safe_id(value):
    require(isinstance(value, str) and ID.fullmatch(value), "bounded safe identifier required")
    return value


def integer(value, low=0, high=1000000):
    require(type(value) is int and low <= value <= high, "bounded integer required")
    return value


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def _no_duplicates(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def decoded(data):
    def bad_constant(value):
        raise ConformanceError(f"nonfinite JSON constant: {value}")
    try:
        return json.loads(data, object_pairs_hook=_no_duplicates, parse_constant=bad_constant)
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ConformanceError("invalid bounded UTF-8 JSON") from exc


def validate_data(value, depth=0):
    require(depth <= 8, "state data nesting limit")
    if value is None or type(value) is bool:
        return
    if type(value) in (int, float):
        require(math.isfinite(value) and abs(value) <= 2**53 - 1, "finite bounded state number required")
    elif isinstance(value, str):
        require(len(value) <= 2048, "state string limit")
    elif type(value) is list:
        require(len(value) <= 64, "state array limit")
        for item in value:
            validate_data(item, depth + 1)
    elif type(value) is dict:
        require(len(value) <= 64, "state object limit")
        for key, item in value.items():
            require(isinstance(key, str) and 0 < len(key) <= 80, "state key limit")
            validate_data(item, depth + 1)
    else:
        raise ConformanceError("JSON-only state required")


def _read_bytes(path):
    require(not path.is_symlink(), "symlink files are not accepted")
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(fd, "rb") as stream:
            require(stat.S_ISREG(os.fstat(stream.fileno()).st_mode), "regular file required")
            data = stream.read(MAX_FILE_BYTES + 1)
    except OSError as exc:
        raise IntegrityError(f"required local artifact is unavailable: {path.name}") from exc
    require(len(data) <= MAX_FILE_BYTES, "artifact exceeds byte limit")
    return data


def _path(root, relative):
    require(isinstance(relative, str) and relative and "\\" not in relative, "relative POSIX path required")
    parts = relative.split("/")
    require(all(part not in ("", ".", "..") for part in parts), "unsafe relative path")
    cursor = root
    for part in parts:
        cursor = cursor / part
        require(not cursor.is_symlink(), "symlink path is outside local simulator contract")
    require(cursor.resolve().is_relative_to(root.resolve()), "path escapes local root")
    return cursor


def descriptor(relative, data, revision=None):
    result = {"path": relative, "sha256": sha256(data), "size_bytes": len(data)}
    if revision is not None:
        result["revision"] = revision
    return result


def validate_descriptor(value, state=False):
    fields(value, ["path", "sha256", "size_bytes"] + (["revision"] if state else []), "descriptor")
    require(isinstance(value["sha256"], str) and SHA.fullmatch(value["sha256"]), "invalid SHA-256 descriptor")
    integer(value["size_bytes"], 1, MAX_FILE_BYTES)
    if state:
        integer(value["revision"], 0, MAX_WRITES)


def _read_descriptor(root, desc, state=False):
    validate_descriptor(desc, state)
    data = _read_bytes(_path(root, desc["path"]))
    if len(data) != desc["size_bytes"] or sha256(data) != desc["sha256"]:
        raise IntegrityError("artifact hash/size mismatch")
    return data


def envelope(payload):
    data = encoded(payload)
    return encoded({"schema": "merlin-profile-record/0.1", "encoding": "utf-8",
                    "payload": data.decode("utf-8"), "sha256": sha256(data)})


def unpack(data):
    record = decoded(data)
    fields(record, ["schema", "encoding", "payload", "sha256"], "record envelope")
    require(record["schema"] == "merlin-profile-record/0.1" and record["encoding"] == "utf-8",
            "unsupported record envelope")
    require(isinstance(record["payload"], str), "exact payload text required")
    payload_bytes = record["payload"].encode("utf-8")
    if sha256(payload_bytes) != record["sha256"]:
        raise IntegrityError("record payload SHA-256 mismatch")
    payload = decoded(payload_bytes)
    require(encoded(payload) == payload_bytes, "noncanonical reference JSON payload")
    return payload


def validate_manifest(manifest, role, base):
    fields(manifest, ["schema", "profile_id", "role", "shared_base", "state_namespace",
                     "capabilities", "permissions", "state_schema", "content_classes",
                     "availability", "production_enabled", "physical_verified", "qualified",
                     "useful_task", "acceptance_target", "resource_actuals"], "profile manifest")
    require(manifest["schema"] == "merlin-profile/0.1" and manifest["profile_id"] == role
            and manifest["role"] == role and role in ROLES, "unknown/mismatched profile identity")
    require(manifest["shared_base"] == base, "profiles must pin one identical shared base descriptor")
    require(manifest["state_namespace"] == f"profiles/{role}", "profile state namespace is not isolated")
    require(manifest["capabilities"] == CAPABILITIES[role], "unsupported draft capability")
    permissions = manifest["permissions"]
    fields(permissions, ["network", "hardware_control", "process_execution", "cross_profile_state_read"], "permissions")
    require(all(value is False for value in permissions.values()), "reference profile cannot grant external authority")
    require(manifest["state_schema"] == "merlin-profile-state/0.1"
            and manifest["content_classes"] == ["synthetic", "public"], "unsupported profile state contract")
    require(manifest["availability"] == "reference_simulation"
            and all(manifest[key] is False for key in ["production_enabled", "physical_verified", "qualified"]),
            "reference manifest cannot claim production, physical or qualified evidence")
    for key in ["useful_task", "acceptance_target"]:
        require(isinstance(manifest[key], str) and 1 <= len(manifest[key]) <= 1000, "bounded profile description required")
    fields(manifest["resource_actuals"], ["model_ram_bytes", "switch_latency_ms", "host_power_watts", "financial_cost"], "profile actuals")
    require(all(value is None for value in manifest["resource_actuals"].values()), "unmeasured profile resources must be null")


def validate_token(token):
    fields(token, ["session_id", "profile_id", "generation", "revision", "manifest_sha256"], "writer token")
    safe_id(token["session_id"])
    require(token["profile_id"] in ROLES, "unknown token profile")
    integer(token["generation"], 1, MAX_HANDOFFS + 1)
    integer(token["revision"], 0, MAX_WRITES)
    require(isinstance(token["manifest_sha256"], str) and SHA.fullmatch(token["manifest_sha256"]), "token manifest digest required")


class Bundle:
    """Pinned local reference bundle; profiles are declarations, not executables."""

    def __init__(self, root):
        self.root = Path(root).resolve()
        self.raw = _read_bytes(self.root / "bundle.json")
        self.sha256 = sha256(self.raw)
        bundle = decoded(self.raw)
        fields(bundle, ["schema", "status", "shared_base", "profiles"], "bundle")
        require(bundle["schema"] == "merlin-profile-bundle/0.1" and bundle["status"] == "draft_reference",
                "draft reference bundle required")
        self.base = bundle["shared_base"]
        validate_descriptor(self.base)
        require(self.base["path"] == "shared/base_model_fixture.json", "only the synthetic base fixture is supported")
        base = decoded(_read_descriptor(self.root, self.base))
        fields(base, ["schema", "source", "content_class", "model_weights", "execution", "contract", "fixture"], "shared base")
        require(base["schema"] == "merlin-shared-base-fixture/0.1" and base["source"] == "synthetic_fixture"
                and base["content_class"] == "synthetic" and base["model_weights"] is False
                and base["execution"] == "none" and base["contract"] == VERSION,
                "shared fixture is not an actual model or executable")
        require(type(bundle["profiles"]) is dict and set(bundle["profiles"]) == set(ROLES), "exactly three reference profiles required")
        self.descriptors, self.manifests = bundle["profiles"], {}
        for role, desc in self.descriptors.items():
            validate_descriptor(desc)
            require(desc["path"] == f"profiles/{role}.json", "unsafe profile manifest path")
            manifest = decoded(_read_descriptor(self.root, desc))
            validate_manifest(manifest, role, self.base)
            self.manifests[role] = manifest

    def verify(self):
        if _read_bytes(self.root / "bundle.json") != self.raw:
            raise IntegrityError("bundle changed after pinning")
        _read_descriptor(self.root, self.base)
        for desc in self.descriptors.values():
            _read_descriptor(self.root, desc)


def _sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _atomic_write(path, data):
    fd, temp_name = tempfile.mkstemp(prefix=".write-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, path)
        _sync_directory(path.parent)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)


class Simulator:
    """Single-host cooperative reference state machine, with no worker process."""

    def __init__(self, root, bundle, *, session_id="local-demo", content_class="synthetic"):
        safe_id(session_id)
        require(content_class in ("synthetic", "public"), "private/unqualified content labels are unsupported")
        self.bundle = bundle if isinstance(bundle, Bundle) else Bundle(bundle)
        candidate = Path(root)
        require(not candidate.is_symlink(), "store root must not be a symlink")
        self.root = candidate.resolve()
        require(not self.root.is_relative_to(self.bundle.root) and not self.bundle.root.is_relative_to(self.root),
                "runtime state and immutable bundle must have separate roots")
        self.root.mkdir(parents=True, exist_ok=True)
        self.session_id, self.content_class = session_id, content_class
        with self._locked():
            if not (self.root / "control.json").exists():
                self._initialize()
            self._load()

    @contextmanager
    def _locked(self):
        path = self.root / "store.lock"
        require(not path.is_symlink(), "store lock must not be a symlink")
        fd = os.open(path, os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0), 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            yield
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
            os.close(fd)

    def _initialize(self):
        self.bundle.verify()
        for relative in ["profiles", "checkpoints"] + [f"profiles/{role}" for role in ROLES]:
            path = _path(self.root, relative)
            path.mkdir(exist_ok=True)
            _sync_directory(path.parent)
        heads = {}
        for role in ROLES:
            initial = self._state(role, 0, 0, "initial", {})
            heads[role] = self._immutable(f"profiles/{role}/initial.json", envelope(initial), revision=0)
        self._save({"schema": "merlin-profile-control/0.1", "session_id": self.session_id,
                    "content_class": self.content_class, "bundle_sha256": self.bundle.sha256,
                    "generation": 1, "active_profile": "researcher", "heads": heads,
                    "pending": None, "handoff_receipts": [], "write_receipts": []})

    def stored_bytes(self):
        total = 0
        for path in self.root.rglob("*"):
            require(not path.is_symlink(), "symlink in runtime store")
            if path.is_file():
                total += path.stat().st_size
        return total

    def _immutable(self, relative, data, revision=None):
        path = _path(self.root, relative)
        if path.exists():
            if _read_bytes(path) != data:
                raise IntegrityError("immutable candidate differs; operation ID cannot be reused")
        else:
            require(self.stored_bytes() + len(data) <= MAX_STORE_BYTES, "local store byte budget exceeded")
            _atomic_write(path, data)
        result = descriptor(relative, data, revision)
        _read_descriptor(self.root, result, revision is not None)
        return result

    def _save(self, control):
        data = envelope(control)
        require(len(data) <= MAX_FILE_BYTES, "control byte limit")
        # Include a simultaneous replacement temporary file in the peak budget.
        require(self.stored_bytes() + len(data) <= MAX_STORE_BYTES, "local store byte budget exceeded")
        _atomic_write(self.root / "control.json", data)

    def _state(self, role, revision, generation, operation_id, data):
        return {"schema": "merlin-profile-state/0.1", "session_id": self.session_id,
                "profile_id": role, "content_class": self.content_class,
                "manifest_sha256": self.bundle.descriptors[role]["sha256"],
                "shared_base_sha256": self.bundle.base["sha256"], "revision": revision,
                "written_generation": generation, "operation_id": operation_id, "data": data}

    def _read_state(self, role, head):
        require(head["path"].startswith(f"profiles/{role}/") and len(head["path"].split("/")) == 3,
                "state head crosses profile namespace")
        state = unpack(_read_descriptor(self.root, head, True))
        fields(state, ["schema", "session_id", "profile_id", "content_class", "manifest_sha256",
                       "shared_base_sha256", "revision", "written_generation", "operation_id", "data"], "profile state")
        expected = self._state(role, head["revision"], state["written_generation"], state["operation_id"], state["data"])
        require(state == expected, "state profile, version, session or base identity mismatch")
        integer(state["revision"], 0, MAX_WRITES)
        integer(state["written_generation"], 0, MAX_HANDOFFS + 1)
        safe_id(state["operation_id"])
        validate_data(state["data"])
        require(len(encoded(state["data"])) <= MAX_DATA_BYTES, "state payload byte limit")
        return state

    def _load(self):
        self.bundle.verify()
        control = unpack(_read_bytes(self.root / "control.json"))
        fields(control, ["schema", "session_id", "content_class", "bundle_sha256", "generation",
                         "active_profile", "heads", "pending", "handoff_receipts", "write_receipts"], "control")
        require(control["schema"] == "merlin-profile-control/0.1" and control["session_id"] == self.session_id
                and control["content_class"] == self.content_class and control["bundle_sha256"] == self.bundle.sha256,
                "session/content/bundle identity mismatch")
        integer(control["generation"], 1, MAX_HANDOFFS + 1)
        require(type(control["heads"]) is dict and set(control["heads"]) == set(ROLES), "three isolated heads required")
        for role, head in control["heads"].items():
            self._read_state(role, head)
        receipts = control["handoff_receipts"]
        writes = control["write_receipts"]
        require(type(receipts) is list and len(receipts) <= MAX_HANDOFFS and type(writes) is list
                and len(writes) <= MAX_WRITES, "bounded receipt history required")
        active, operation_ids = "researcher", set()
        for index, receipt in enumerate(receipts):
            self._validate_transition(receipt, completed=True)
            require(receipt["from_profile"] == active and receipt["generation"] == index + 2,
                    "handoff receipt chain mismatch")
            active = receipt["to_profile"]
            require(receipt["operation_id"] not in operation_ids, "duplicate operation ID")
            operation_ids.add(receipt["operation_id"])
        require(control["active_profile"] == active, "active profile differs from completed handoff chain")
        require(control["generation"] == len(receipts) + 1 + (control["pending"] is not None), "generation chain mismatch")
        if control["pending"] is not None:
            pending = control["pending"]
            self._validate_transition(pending)
            require(pending["generation"] == control["generation"] and pending["from_profile"] == active
                    and pending["source_head"] == control["heads"][active]
                    and pending["target_head"] == control["heads"][pending["to_profile"]], "pending handoff pin mismatch")
            require(pending["operation_id"] not in operation_ids, "duplicate operation ID")
            operation_ids.add(pending["operation_id"])
        revisions = dict.fromkeys(ROLES, 0)
        last = {}
        for receipt in writes:
            fields(receipt, ["operation_id", "request_sha256", "profile_id", "generation", "state"], "write receipt")
            safe_id(receipt["operation_id"])
            require(receipt["operation_id"] not in operation_ids, "duplicate operation ID")
            operation_ids.add(receipt["operation_id"])
            role = receipt["profile_id"]
            require(role in ROLES and SHA.fullmatch(receipt["request_sha256"]), "invalid write identity")
            integer(receipt["generation"], 1, control["generation"])
            validate_descriptor(receipt["state"], True)
            revisions[role] += 1
            require(receipt["state"]["revision"] == revisions[role], "write revision chain mismatch")
            last[role] = receipt["state"]
        for role, head in control["heads"].items():
            require(head["revision"] == revisions[role] and (role not in last or last[role] == head), "head differs from committed write chain")
        return control

    def _validate_transition(self, transition, completed=False):
        fields(transition, ["operation_id", "request_sha256", "from_profile", "to_profile", "generation",
                            "source_head", "target_head", "phase", "checkpoint"], "handoff")
        safe_id(transition["operation_id"])
        require(isinstance(transition["request_sha256"], str) and SHA.fullmatch(transition["request_sha256"]), "request digest required")
        require(transition["from_profile"] in ROLES and transition["to_profile"] in ROLES
                and transition["from_profile"] != transition["to_profile"], "distinct known handoff profiles required")
        integer(transition["generation"], 2, MAX_HANDOFFS + 1)
        validate_descriptor(transition["source_head"], True)
        validate_descriptor(transition["target_head"], True)
        require(transition["phase"] in (["complete"] if completed else ["frozen", "checkpointed", "verified"]), "invalid handoff phase")
        if transition["phase"] == "frozen":
            require(transition["checkpoint"] is None, "frozen phase cannot claim a checkpoint")
        else:
            validate_descriptor(transition["checkpoint"])
            require(transition["checkpoint"]["path"] == f"checkpoints/{transition['operation_id']}.json", "checkpoint identity mismatch")

    def status(self):
        with self._locked():
            return self._load()

    def _token(self, control):
        role = control["active_profile"]
        return {"session_id": self.session_id, "profile_id": role, "generation": control["generation"],
                "revision": control["heads"][role]["revision"],
                "manifest_sha256": self.bundle.descriptors[role]["sha256"]}

    def _check_token(self, control, token):
        validate_token(token)
        if control["pending"] is not None or token != self._token(control):
            raise FencedWriter("profile is frozen or generation/revision is stale")

    def acquire(self):
        with self._locked():
            control = self._load()
            if control["pending"] is not None:
                raise FencedWriter("handoff pending; no profile writer is active")
            return self._token(control)

    def read_state(self, token):
        with self._locked():
            control = self._load()
            self._check_token(control, token)
            return self._read_state(token["profile_id"], control["heads"][token["profile_id"]])["data"]

    def write_state(self, token, operation_id, data):
        safe_id(operation_id)
        validate_token(token)
        validate_data(data)
        require(len(encoded(data)) <= MAX_DATA_BYTES, "state payload byte limit")
        request_hash = sha256(encoded({"token": token, "operation_id": operation_id, "data": data}))
        with self._locked():
            control = self._load()
            for receipt in control["write_receipts"]:
                if receipt["operation_id"] == operation_id:
                    require(receipt["request_sha256"] == request_hash, "operation ID reused with different write")
                    self._read_state(receipt["profile_id"], receipt["state"])
                    return receipt  # A read-only acknowledgement replay, never a new write.
            require(operation_id not in [item["operation_id"] for item in control["handoff_receipts"]]
                    and (control["pending"] is None or operation_id != control["pending"]["operation_id"]), "operation ID already belongs to a handoff")
            self._check_token(control, token)
            require(len(control["write_receipts"]) < MAX_WRITES, "bounded write history is full")
            role = token["profile_id"]
            revision = token["revision"] + 1
            state = self._state(role, revision, token["generation"], operation_id, data)
            head = self._immutable(f"profiles/{role}/{operation_id}.json", envelope(state), revision)
            receipt = {"operation_id": operation_id, "request_sha256": request_hash,
                       "profile_id": role, "generation": token["generation"], "state": head}
            control["heads"][role] = head
            control["write_receipts"].append(receipt)
            self._save(control)
            return receipt

    def begin_handoff(self, token, target, operation_id):
        safe_id(operation_id)
        validate_token(token)
        require(target in ROLES, "unknown target profile")
        request_hash = sha256(encoded({"token": token, "target": target, "operation_id": operation_id}))
        with self._locked():
            control = self._load()
            existing = control["handoff_receipts"] + ([control["pending"]] if control["pending"] else [])
            for receipt in existing:
                if receipt["operation_id"] == operation_id:
                    require(receipt["request_sha256"] == request_hash, "operation ID reused with different handoff")
                    if receipt["phase"] == "complete":
                        self._verify_checkpoint(receipt)
                    return receipt
            require(operation_id not in [item["operation_id"] for item in control["write_receipts"]], "operation ID already belongs to a write")
            self._check_token(control, token)
            require(target != token["profile_id"], "target profile is already active")
            require(len(control["handoff_receipts"]) < MAX_HANDOFFS, "bounded handoff history is full")
            control["generation"] += 1  # Fences old writers before a checkpoint is credited.
            control["pending"] = {
                "operation_id": operation_id, "request_sha256": request_hash,
                "from_profile": token["profile_id"], "to_profile": target,
                "generation": control["generation"], "source_head": control["heads"][token["profile_id"]],
                "target_head": control["heads"][target], "phase": "frozen", "checkpoint": None,
            }
            self._save(control)
            return control["pending"]

    def _checkpoint_payload(self, pending):
        return {"schema": "merlin-profile-checkpoint/0.1", "session_id": self.session_id,
                "content_class": self.content_class, "bundle_sha256": self.bundle.sha256,
                "shared_base": self.bundle.base,
                **{key: pending[key] for key in ["operation_id", "request_sha256", "from_profile", "to_profile",
                                               "generation", "source_head", "target_head"]}}

    def _verify_checkpoint(self, pending):
        self.bundle.verify()
        payload = unpack(_read_descriptor(self.root, pending["checkpoint"]))
        if payload != self._checkpoint_payload(pending):
            raise IntegrityError("checkpoint does not match the frozen handoff")
        self._read_state(pending["from_profile"], pending["source_head"])
        self._read_state(pending["to_profile"], pending["target_head"])

    def advance_handoff(self, operation_id, generation):
        safe_id(operation_id)
        integer(generation, 2, MAX_HANDOFFS + 1)
        with self._locked():
            control = self._load()
            for receipt in control["handoff_receipts"]:
                if receipt["operation_id"] == operation_id:
                    if receipt["generation"] != generation:
                        raise FencedWriter("stale handoff generation")
                    self._verify_checkpoint(receipt)
                    return receipt
            pending = control["pending"]
            if not pending or pending["operation_id"] != operation_id or pending["generation"] != generation:
                raise FencedWriter("handoff identity or generation is stale")
            if pending["phase"] == "frozen":
                data = envelope(self._checkpoint_payload(pending))
                pending["checkpoint"] = self._immutable(f"checkpoints/{operation_id}.json", data)
                pending["phase"] = "checkpointed"
            elif pending["phase"] == "checkpointed":
                self._verify_checkpoint(pending)
                pending["phase"] = "verified"
            else:
                # Read back AGAIN immediately before activation; prior success
                # cannot excuse later corruption of target/base/checkpoint.
                self._verify_checkpoint(pending)
                pending["phase"] = "complete"
                control["active_profile"] = pending["to_profile"]
                control["handoff_receipts"].append(pending)
                control["pending"] = None
            self._save(control)
            return pending


def validate_evidence(evidence):
    """Validate the implemented local-evidence subset without a schema package."""
    fields(evidence, ["schema", "claim_id", "scope", "kind", "outcome", "artifact_sha256",
                      "method", "actual_costs", "benefits", "qualification"], "evidence")
    require(evidence["schema"] == "merlin-profile-evidence/0.1", "unsupported evidence schema")
    safe_id(evidence["claim_id"])
    require(evidence["scope"] in ("software_contract", "profile_simulation", "physical_device", "qualified_system"), "unknown evidence scope")
    kinds = {"software_test": "software_contract", "simulation": "profile_simulation",
             "physical_measurement": "physical_device", "qualified_assessment": "qualified_system"}
    require(evidence["kind"] in kinds and evidence["scope"] == kinds[evidence["kind"]], "evidence kind/scope mismatch")
    require(evidence["outcome"] in ("passed", "failed", "not_run"), "invalid evidence outcome")
    require(evidence["artifact_sha256"] is None or (isinstance(evidence["artifact_sha256"], str)
            and SHA.fullmatch(evidence["artifact_sha256"])), "evidence artifact digest required or null")
    require(isinstance(evidence["method"], str) and 1 <= len(evidence["method"]) <= 2000, "bounded method required")
    costs = evidence["actual_costs"]
    fields(costs, ["wall_ms", "cpu_ms", "peak_python_bytes", "stored_bytes", "host_energy_joules", "financial_cost"], "actual costs")
    for value in costs.values():
        require(value is None or (type(value) in (int, float) and math.isfinite(value) and value >= 0), "unknown costs must be null, measured costs finite")
    require(type(evidence["benefits"]) is list and len(evidence["benefits"]) <= 8, "bounded benefit list required")
    for benefit in evidence["benefits"]:
        fields(benefit, ["claim", "basis", "value", "unit"], "benefit")
        require(benefit["basis"] in ("measured", "derived_from_fixture", "hypothesis"), "benefit basis required")
        require(isinstance(benefit["claim"], str) and 1 <= len(benefit["claim"]) <= 500 and isinstance(benefit["unit"], str), "bounded benefit description required")
        value = benefit["value"]
        require(value is None or (type(value) in (int, float) and math.isfinite(value)), "finite benefit value or null")
        require(benefit["basis"] != "hypothesis" or value is None, "hypotheses cannot masquerade as measured benefits")
    qualification = evidence["qualification"]
    fields(qualification, ["status", "assessor", "scheme", "receipt_sha256"], "qualification")
    # This reference implementation cannot qualify external physical evidence.
    require(qualification == {"status": "unqualified", "assessor": None, "scheme": None, "receipt_sha256": None},
            "no actual qualification provider is implemented")
    if evidence["kind"] in ("physical_measurement", "qualified_assessment"):
        require(evidence["outcome"] == "not_run" and evidence["artifact_sha256"] is None
                and all(value is None for value in costs.values()), "reference simulator cannot emit physical/qualified success")
    elif evidence["outcome"] != "not_run":
        require(evidence["artifact_sha256"] is not None, "executed evidence needs its exact artifact digest")
    if evidence["outcome"] == "not_run":
        require(evidence["artifact_sha256"] is None and all(value is None for value in costs.values())
                and all(item["basis"] == "hypothesis" for item in evidence["benefits"]),
                "not-run evidence cannot carry measured costs or claimed benefits")
    return True


def validate_module(module):
    """Validate an explicitly unbuilt storage-node concept, not a device rating."""
    fields(module, ["schema", "module_id", "version", "status", "content_class", "mechanical", "electrical",
                    "data", "thermal", "identity_repair", "evidence", "sources", "acceptance_targets"], "module concept")
    require(module["schema"] == "merlin-module-concept/0.1" and module["module_id"] == "storage-node-six"
            and module["version"] == VERSION and module["status"] == "unbuilt_concept"
            and module["content_class"] == "synthetic", "only the unbuilt synthetic concept is supported")
    fields(module["mechanical"], ["unit", "envelope_xyz", "mounting_points", "mass_kg"], "mechanical")
    require(module["mechanical"]["unit"] == "mm" and all(module["mechanical"][key] is None
            for key in ["envelope_xyz", "mounting_points", "mass_kg"]), "unknown physical geometry must remain null")
    fields(module["electrical"], ["design_intent", "connector", "nominal_voltage_v", "peak_current_a",
                                   "supply_capacity_w", "negotiation", "protection_test"], "electrical")
    require(module["electrical"]["design_intent"] == "separately_powered_low_voltage_candidate"
            and all(value is None for key, value in module["electrical"].items() if key != "design_intent"),
            "unqualified power interface cannot invent ratings or a protection result")
    fields(module["data"], ["interface_families", "storage_slots_design", "usb_role_design", "ethernet_role_design",
                            "selected_versions", "measured_payload_bps", "physical_connector"], "data interface")
    require(module["data"]["interface_families"] == ["USB", "Ethernet"]
            and module["data"]["storage_slots_design"] == 6
            and type(module["data"]["storage_slots_design"]) is int
            and module["data"]["usb_role_design"] == "host_to_storage_candidate"
            and module["data"]["ethernet_role_design"] == "network_peer_candidate"
            and all(module["data"][key] is None for key in ["selected_versions", "measured_payload_bps", "physical_connector"]),
            "interface family is a design intention, not physical interoperability")
    fields(module["thermal"], ["ambient_min_c", "ambient_max_c", "case_limit_c", "measured_heat_w"], "thermal")
    require(all(value is None for value in module["thermal"].values()), "unmeasured thermal limits must remain null")
    fields(module["identity_repair"], ["serial", "replaceable_parts", "service_procedure", "power_isolation_procedure"], "identity/repair")
    require(module["identity_repair"]["serial"] is None
            and module["identity_repair"]["replaceable_parts"] == ["storage_drive", "data_hub", "compute_host", "power_supply"]
            and module["identity_repair"]["service_procedure"] is None
            and module["identity_repair"]["power_isolation_procedure"] is None, "unbuilt repair contract must remain explicit")
    fields(module["evidence"], ["physical_verified", "qualified", "eligible_for_physical_use", "production_enabled",
                               "physical_receipt", "qualification_receipt"], "module evidence")
    require(all(module["evidence"][key] is False for key in ["physical_verified", "qualified", "eligible_for_physical_use", "production_enabled"])
            and module["evidence"]["physical_receipt"] is None and module["evidence"]["qualification_receipt"] is None,
            "no physical or qualified provider exists in this reference")
    require(type(module["sources"]) is list and 2 <= len(module["sources"]) <= 8, "bounded informative source list required")
    for source in module["sources"]:
        require(isinstance(source, str) and source.startswith("https://") and len(source) <= 300, "informative HTTPS source required")
    targets = module["acceptance_targets"]
    require(type(targets) is dict and set(targets) == {"mechanical", "power", "data", "thermal", "repair", "evidence"}, "six module acceptance targets required")
    require(all(isinstance(value, str) and 1 <= len(value) <= 600 for value in targets.values()), "bounded acceptance targets required")
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path, help="folder containing bundle.json")
    args = parser.parse_args()
    bundle = Bundle(args.bundle)
    print(json.dumps({"status": "valid_draft_reference", "profiles": list(ROLES),
                      "shared_base_sha256": bundle.base["sha256"],
                      "shared_base_bytes": bundle.base["size_bytes"],
                      "production_enabled": False, "physical_verified": False, "qualified": False}, indent=2))


if __name__ == "__main__":
    main()
