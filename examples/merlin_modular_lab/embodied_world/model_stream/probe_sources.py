"""Explicit bounded public source probe; never authorizes or writes Drive."""
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError

HERE = Path(__file__).resolve().parent


def main():
    manifest = json.loads((HERE.parent / "model_research/deepseek_archive_manifest.json").read_text())
    document = next(x for x in manifest["files"] if x["path"] == "LICENSE")
    shard = next(x for x in manifest["files"] if x["path"].endswith(".safetensors"))
    results = []
    for item, limit in [(document, document["size_bytes"]), (shard, 256 * 1024)]:
        row = {"file": item["path"], "requested_bytes": limit, "status": None, "received_bytes": 0,
               "sha256_of_received_bytes": None, "scope": "whole_public_document" if item is document else "weight_prefix_only_not_full_shard_verification"}
        request = Request(item["url"], headers={"Range": f"bytes=0-{limit - 1}", "Accept-Encoding": "identity",
                          "User-Agent": "Merlin-bounded-public-source-probe/1"})
        try:
            with urlopen(request, timeout=45) as response:
                row["status"] = response.status
                valid_status = response.status == 206 or (item is document and response.status == 200)
                valid_range = response.status != 206 or response.headers.get("Content-Range") == f"bytes 0-{limit - 1}/{item['size_bytes']}"
                if not valid_status or not valid_range or response.headers.get("Content-Length") != str(limit):
                    row["result"] = "rejected_headers_without_reading_body"
                else:
                    data = response.read(limit)
                    row["received_bytes"] = len(data)
                    row["sha256_of_received_bytes"] = hashlib.sha256(data).hexdigest()
                    row["result"] = "bounded_prefix_received" if item is shard else ("exact_document_hash_verified" if row["sha256_of_received_bytes"] == item["sha256"] and len(data) == limit else "document_mismatch")
        except HTTPError as error:
            row["status"], row["result"] = error.code, "http_error_no_body_retained"
        except Exception:
            row["result"] = "transport_error_details_withheld"
        results.append(row)
    report = {"schema": "merlin-public-source-probe/1", "drive_calls": 0, "auth_used": False,
              "weight_body_byte_limit": 262144, "results": results}
    (HERE / "source_probe.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
