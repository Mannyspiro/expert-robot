"""Build a self-contained policy-gated dry-run notebook. No authentication or network."""
import hashlib
import json
import argparse
from pathlib import Path
from stream_to_drive import Runner, MODEL

HERE = Path(__file__).resolve().parent


def cell(kind, source):
    value = {"cell_type": kind, "metadata": {}, "source": source.splitlines(keepends=True)}
    if kind == "code":
        value.update(execution_count=None, outputs=[])
    return value


def build_notebook(folder_id="YOUR_DRIVE_FOLDER_ID"):
    source = (HERE / "stream_to_drive.py").read_text()
    raw_manifest = (HERE / "deepseek_manifest.json").read_bytes()
    policy_root = HERE.parent / "model_policy"
    policy_bytes = (policy_root / "policy.json").read_bytes()
    guard = (policy_root / "policy.py").read_text()
    policy = json.loads(policy_bytes)
    selected = next(m for m in policy["models"] if m["id"] == MODEL)
    manifest_hash = hashlib.sha256(raw_manifest).hexdigest()
    policy_hash = hashlib.sha256(policy_bytes).hexdigest()
    guard_hash = hashlib.sha256(guard.encode()).hexdigest()
    admission = dict(manifest_bytes=raw_manifest, license_spdx=selected["license_spdx"],
                     license_sha256=selected["license_sha256"], external_budget_usd=0)
    manifest = json.loads(raw_manifest)
    # Only offline identity validation here; this does not establish the user's cost estimate.
    Runner(manifest, folder_id, **admission, estimated_external_usd=0).admit_live()
    plan = Runner(manifest, folder_id, **admission).plan()
    loader = 'POLICY = json.loads(Path(__file__).with_name("policy.json").read_text())'
    if guard.count(loader) != 1:
        raise RuntimeError("Policy loader changed; review notebook embedding before regeneration.")
    embedded_guard = (f"# Original local guard, source SHA-256: {guard_hash}\n"
                      f"POLICY_BYTES = {policy_bytes!r}\nimport hashlib\n"
                      f"if hashlib.sha256(POLICY_BYTES).hexdigest() != {policy_hash!r}:\n"
                      "    raise RuntimeError('Embedded policy bytes changed.')\n" +
                      guard.replace(loader, "POLICY = json.loads(POLICY_BYTES)"))
    start = source.index("# BEGIN LOCAL_POLICY_IMPORT")
    end = source.index("# END LOCAL_POLICY_IMPORT") + len("# END LOCAL_POLICY_IMPORT")
    embedded_runner = source[:start] + "# validate_model and PolicyDenied are the embedded original guard above." + source[end:]
    setup = ("RUN_LIVE = False\n"
             "ESTIMATED_EXTERNAL_USD = None  # Unknown: live admission refuses. Do not guess.\n"
             "EXTERNAL_SPEND_CAP_USD = 0\n"
             f"DESTINATION_FOLDER_ID = {folder_id!r}\n"
             f"LICENSE_SPDX = {selected['license_spdx']!r}\n"
             f"LICENSE_SHA256 = {selected['license_sha256']!r}\n"
             f"MANIFEST_BYTES = {raw_manifest!r}\n"
             f"if hashlib.sha256(MANIFEST_BYTES).hexdigest() != {manifest_hash!r}:\n"
             "    raise RuntimeError('Embedded manifest bytes changed.')\n"
             "manifest = json.loads(MANIFEST_BYTES)\n"
             "plan_runner = Runner(manifest, DESTINATION_FOLDER_ID, manifest_bytes=MANIFEST_BYTES,\n"
             "    license_spdx=LICENSE_SPDX, license_sha256=LICENSE_SHA256,\n"
             "    estimated_external_usd=ESTIMATED_EXTERNAL_USD, external_budget_usd=EXTERNAL_SPEND_CAP_USD)\n"
             "print(json.dumps(plan_runner.run(), indent=2))\n")
    live = """if not RUN_LIVE:
    print('Dry run only. No authorization or transfer performed.')
else:
    if DESTINATION_FOLDER_ID == 'YOUR_DRIVE_FOLDER_ID':
        raise RuntimeError('Choose your destination folder before authorization.')
    admission_args = dict(manifest_bytes=MANIFEST_BYTES, license_spdx=LICENSE_SPDX,
        license_sha256=LICENSE_SHA256, estimated_external_usd=ESTIMATED_EXTERNAL_USD,
        external_budget_usd=EXTERNAL_SPEND_CAP_USD)
    candidate = Runner(manifest, DESTINATION_FOLDER_ID, **admission_args)
    admission_receipt = candidate.admit_live()  # Must pass BEFORE Colab auth/imports.
    if 'live_runner' in globals():
        if (live_runner.parent != candidate.parent or live_runner.pin != candidate.pin
                or live_runner.manifest_bytes != candidate.manifest_bytes):
            raise RuntimeError('Configuration changed: use a fresh kernel for a different archive.')
        live_runner.admit_live()
    else:
        from google.colab import auth
        import google.auth
        from google.auth.transport.requests import AuthorizedSession
        import requests
        auth.authenticate_user()
        credentials, _ = google.auth.default()
        anonymous = requests.Session()
        anonymous.trust_env = False
        live_runner = Runner(manifest, DESTINATION_FOLDER_ID, drive=AuthorizedSession(credentials),
                             source=anonymous, **admission_args)
    try:
        print(json.dumps(live_runner.run(live=True), indent=2))
    except StreamError as error:
        print('Stopped:', str(error))
"""
    notebook = {"nbformat": 4, "nbformat_minor": 5,
        "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3"},
                     "language_info": {"name": "python"}},
        "cells": [
            cell("markdown", "# Stream the pinned DeepSeek archive to one Drive folder\n\nPrepared software, not a completed archive. **Dry run by default; unknown cost refuses live admission.** 55 files, 510,310,573,012 bytes. No local weight spool, GPU, inference or publisher code. The original guard, approved registry and exact manifest are embedded below. Only one active kernel per destination. Keep notebook output free of credentials/session objects.\n\nUse a **free CPU runtime with no paid compute units or purchased resources**. This is a requested operating choice, not an automatic account/billing check. Resources and session lifetime are not guaranteed; the full transfer may not finish. See [Colab FAQ](https://research.google.com/colaboratory/faq.html) and [Drive API quotas and usage limits](https://developers.google.com/workspace/drive/api/guides/quotas).\n"),
            cell("code", embedded_guard),
            cell("code", embedded_runner),
            cell("code", setup),
            cell("markdown", "## Explicit admission, then authorization\n\nInspect the source, destination, license pin and complete byte total. Leave `ESTIMATED_EXTERNAL_USD=None` when incremental external cost is unknown. Only declare numeric `0` when your account/runtime/transfer arrangement supports that estimate; the spending cap remains `0`. **A declared zero estimate is not provider billing enforcement or a billing receipt.** This notebook cannot verify paid-plan status or guarantee free network/storage/compute. It makes no purchases. Change `RUN_LIVE=True` only after your checks.\n\nExact policy admission runs before Colab authentication and before every live run. The first authorized API call checks quota; quota does not reserve space. Use your own Google account via official Colab authentication. No model executes.\n\nRe-run the final cell to preserve in-memory upload sessions. Completed files skip by provider hash. After a lost kernel, an incomplete file restarts in place. Payload buffer is 8 MiB plus library overhead. Ranges require HTTP 206; HTTP 200 is accepted only for an entire file within 8 MiB with exact length, identity encoding and pinned full-file SHA-256. The full live route remains unqualified.\n"),
            cell("code", live)]}
    return notebook, plan, {"manifest_sha256": manifest_hash, "policy_sha256": policy_hash,
                           "guard_sha256": guard_hash, "runner_sha256": hashlib.sha256(source.encode()).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder-id", default="YOUR_DRIVE_FOLDER_ID")
    parser.add_argument("--output", type=Path, default=HERE / "Stream_DeepSeek_to_Drive.ipynb")
    args = parser.parse_args()
    notebook, plan, hashes = build_notebook(args.folder_id)
    args.output.write_text(json.dumps(notebook, indent=2) + "\n")
    if args.folder_id == "YOUR_DRIVE_FOLDER_ID":
        (HERE / "dry_run_plan.json").write_text(json.dumps(plan, indent=2) + "\n")
    print(json.dumps({"notebook": args.output.name, **hashes, "plan": plan}, indent=2))


if __name__ == "__main__":
    main()
