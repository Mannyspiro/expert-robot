"""Reproduce public synthetic draft fixtures; writes only beside this script."""
import json
from pathlib import Path
from profile_handoff import CAPABILITIES, ROLES, descriptor

HERE = Path(__file__).resolve().parent
BUNDLE = HERE / "bundle"


def write(relative, value):
    data = (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")
    target = BUNDLE / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return descriptor(relative, data)


def main():
    base = write("shared/base_model_fixture.json", {
        "schema": "merlin-shared-base-fixture/0.1", "source": "synthetic_fixture",
        "content_class": "synthetic", "model_weights": False, "execution": "none", "contract": "0.1",
        "fixture": "One immutable public test payload shared by three profile declarations. This is not an LLM, bootable image or operating system.",
    })
    descriptions = {
        "researcher": ("Organize explicitly public evidence and unresolved questions for one bounded task.",
                       "Retain its own note state after a researcher-builder-verifier-researcher round trip; no notes appear automatically in other states."),
        "builder": ("Draft a bounded assembly plan from explicitly supplied public requirements.",
                    "Persist a staged plan in builder state; a stale researcher token cannot write it or bypass the handoff."),
        "verifier": ("Record exact artifact-integrity checks and distinguish simulation from physical evidence.",
                     "Reject altered checkpoint/base bytes and unsupported qualification claims before activation; retain its own check state."),
    }
    profiles = {}
    for role in ROLES:
        task, acceptance = descriptions[role]
        profiles[role] = write(f"profiles/{role}.json", {
            "schema": "merlin-profile/0.1", "profile_id": role, "role": role,
            "shared_base": base, "state_namespace": f"profiles/{role}",
            "capabilities": CAPABILITIES[role],
            "permissions": {"network": False, "hardware_control": False, "process_execution": False,
                            "cross_profile_state_read": False},
            "state_schema": "merlin-profile-state/0.1", "content_classes": ["synthetic", "public"],
            "availability": "reference_simulation", "production_enabled": False,
            "physical_verified": False, "qualified": False,
            "useful_task": task, "acceptance_target": acceptance,
            "resource_actuals": {"model_ram_bytes": None, "switch_latency_ms": None,
                                 "host_power_watts": None, "financial_cost": None},
        })
    write("bundle.json", {"schema": "merlin-profile-bundle/0.1", "status": "draft_reference",
                          "shared_base": base, "profiles": profiles})


if __name__ == "__main__":
    main()
