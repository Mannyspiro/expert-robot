"""Original local admission guard. No network, model execution or billing API."""
import hashlib
import json
from pathlib import Path

POLICY = json.loads(Path(__file__).with_name("policy.json").read_text())


class PolicyDenied(ValueError):
    pass


def validate_model(identity, revision, license_hash, operation, estimated_bytes, *,
                   license_spdx, manifest_bytes=None, estimated_external_usd=None,
                   external_budget_usd=None):
    model = next((m for m in POLICY["models"] if m["id"] == identity), None)
    if not model or (revision, license_hash, license_spdx) != (
            model["revision"], model["license_sha256"], model["license_spdx"]):
        raise PolicyDenied("unknown model/revision/license pin")
    if license_spdx not in ("MIT", "Apache-2.0"):
        raise PolicyDenied("custom licenses are not approved")
    if operation != "archive":
        raise PolicyDenied("inference/API/paid execution unavailable: no qualified local host and resource-budget provider")
    if any(type(v) not in (int, float) or v != 0
           for v in (estimated_external_usd, external_budget_usd)):
        raise PolicyDenied("known zero incremental external cost and zero spending cap required")
    if type(estimated_bytes) is not int or estimated_bytes != model["archive_bytes"]:
        raise PolicyDenied("archive must match the complete approved file-set byte bound")
    if type(manifest_bytes) is not bytes or hashlib.sha256(manifest_bytes).hexdigest() != model["archive_manifest_sha256"]:
        raise PolicyDenied("exact approved archive manifest bytes required")
    return {"allowed": True, "operation": "archive", "bytes": estimated_bytes,
            "external_spend_cap_usd": 0, "model_execution": False,
            "cost_basis": "declared incremental estimate; not a billing receipt"}
