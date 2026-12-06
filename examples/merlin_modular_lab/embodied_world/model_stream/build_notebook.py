"""Build a self-contained dry-run notebook. No authentication or network."""
import hashlib
import json
import argparse
from pathlib import Path
from stream_to_drive import Runner

HERE = Path(__file__).resolve().parent


def cell(kind, source):
    value = {"cell_type": kind, "metadata": {}, "source": source.splitlines(keepends=True)}
    if kind == "code":
        value.update(execution_count=None, outputs=[])
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder-id", default="YOUR_DRIVE_FOLDER_ID")
    parser.add_argument("--output", type=Path, default=HERE / "Stream_DeepSeek_to_Drive.ipynb")
    args = parser.parse_args()
    source = (HERE / "stream_to_drive.py").read_text()
    manifest_path = HERE / "deepseek_manifest.json"
    if not manifest_path.exists():
        manifest_path.write_bytes((HERE.parent / "model_research/deepseek_archive_manifest.json").read_bytes())
    raw_manifest = manifest_path.read_text()
    manifest_hash = hashlib.sha256(raw_manifest.encode()).hexdigest()
    plan = Runner(json.loads(raw_manifest), args.folder_id).plan()
    notebook = {"nbformat": 4, "nbformat_minor": 5,
                "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3"}, "language_info": {"name": "python"}},
                "cells": [
        cell("markdown", "# Stream the pinned DeepSeek archive directly to one Drive folder\n\nPrepared software, not a completed archive. **Dry run by default.** 55 files, 510.31 GB decimal; no local weight spool, no GPU/inference, no publisher code. Read the embedded runner and the source README before authorizing. Only one active kernel. Keep this notebook's output free of credentials/session objects.\n\nCompleted files resume by provider hash; after a lost kernel an incomplete file restarts in place. 8 MiB payload buffer plus library overhead. Drive quota and throughput/user limits still apply. This full route has not been live-qualified.\n"),
        cell("code", source),
        cell("code", f"RUN_LIVE = False\nDESTINATION_FOLDER_ID = {args.folder_id!r}\nMANIFEST_JSON = {raw_manifest!r}\nassert hashlib.sha256(MANIFEST_JSON.encode()).hexdigest() == {manifest_hash!r}\nmanifest = json.loads(MANIFEST_JSON)\nplan_runner = Runner(manifest, DESTINATION_FOLDER_ID)\nprint(json.dumps(plan_runner.run(), indent=2))\n"),
        cell("markdown", "## Explicit user authorization and transfer\n\nOnly change `RUN_LIVE` after checking the destination and full byte total. The first authorized API call checks quota. Authorize with your own Google account through Colab. Re-run this final cell to preserve in-memory upload sessions; do not print session or credential objects. Partial ranges require206. HTTP200 is accepted only for an entire file within8MiB, exact length/identity body and pinned full-file SHA256.\n"),
        cell("code", "if not RUN_LIVE:\n    print('Dry run only. No authorization or transfer performed.')\nelse:\n    if DESTINATION_FOLDER_ID == 'YOUR_DRIVE_FOLDER_ID':\n        raise RuntimeError('Choose your destination folder before authorization.')\n    if 'live_runner' not in globals():\n        from google.colab import auth\n        import google.auth\n        from google.auth.transport.requests import AuthorizedSession\n        import requests\n        auth.authenticate_user()\n        credentials, _ = google.auth.default()\n        anonymous = requests.Session()\n        anonymous.trust_env = False\n        live_runner = Runner(manifest, DESTINATION_FOLDER_ID, drive=AuthorizedSession(credentials), source=anonymous)\n    if live_runner.parent != DESTINATION_FOLDER_ID or live_runner.pin != plan_runner.pin:\n        raise RuntimeError('Configuration changed: use a fresh kernel before authorizing a different archive.')\n    try:\n        print(json.dumps(live_runner.run(live=True), indent=2))\n    except StreamError as error:\n        print('Stopped:', str(error))\n"),
    ]}
    args.output.write_text(json.dumps(notebook, indent=2) + "\n")
    if args.folder_id == "YOUR_DRIVE_FOLDER_ID":
        (HERE / "dry_run_plan.json").write_text(json.dumps(plan, indent=2) + "\n")
    print(json.dumps({"notebook": args.output.name, "manifest_sha256": manifest_hash,
                      "runner_sha256": hashlib.sha256(source.encode()).hexdigest(), "plan": plan}, indent=2))


if __name__ == "__main__":
    main()
