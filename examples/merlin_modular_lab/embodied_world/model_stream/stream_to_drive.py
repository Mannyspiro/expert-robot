"""Public pinned bytes -> one Drive folder. Dry run by default; no auth here.

Only one live kernel may own this folder/revision. Sessions stay in memory.
No weights/publisher code are executed, and no local weight file is written.
"""
import hashlib
import json
import re
from urllib.parse import urlsplit

# BEGIN LOCAL_POLICY_IMPORT
import importlib.util
from pathlib import Path

_policy_path = Path(__file__).resolve().parent.parent / "model_policy" / "policy.py"
_policy_spec = importlib.util.spec_from_file_location("merlin_local_archive_policy", _policy_path)
_policy_module = importlib.util.module_from_spec(_policy_spec)
_policy_spec.loader.exec_module(_policy_module)
validate_model = _policy_module.validate_model
PolicyDenied = _policy_module.PolicyDenied
# END LOCAL_POLICY_IMPORT

CHUNK = 8 * 1024 * 1024
RESERVE = 1024 * 1024 * 1024
API = "https://www.googleapis.com/drive/v3"
UPLOAD = "https://www.googleapis.com/upload/drive/v3/files"
FIELDS = "id,name,parents,trashed,mimeType,size,sha256Checksum,appProperties"
MODEL = "deepseek-ai/DeepSeek-V4.1-Flash-1017"
REVISION = "08c8657f02291e11b6f6b63e0e16014f8e748518"
DOCUMENTS = {"LICENSE", "README.md", "chat_template.jinja", "config.json",
             "model.safetensors.index.json", "tokenizer.json", "tokenizer_config.json"}


class StreamError(RuntimeError):
    pass


def check(condition, message):
    if not condition:
        raise StreamError(message)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def validate(manifest):
    check(manifest.get("schema") == "merlin-pinned-model-archive/1"
          and manifest.get("model_id") == MODEL and manifest.get("revision") == REVISION,
          "unsupported model or unpinned revision")
    check(manifest.get("publisher_code_included") is False and manifest.get("publisher_code_executed") is False,
          "publisher code is outside archive scope")
    files = manifest.get("files")
    check(type(files) is list and 1 <= len(files) <= 55, "bounded file manifest required")
    names = set()
    for item in files:
        name = item.get("path", "")
        check(name in DOCUMENTS or re.fullmatch(r"model-000(?:0[1-9]|[1-3][0-9]|4[0-8])-of-00048\.safetensors", name),
              "unsupported original archive filename")
        check(name not in names, "duplicate manifest filename")
        names.add(name)
        check(type(item.get("size_bytes")) is int and 0 < item["size_bytes"] <= 200_000_000_000,
              "invalid pinned size")
        check(isinstance(item.get("sha256"), str) and re.fullmatch(r"[a-f0-9]{64}", item["sha256"]),
              "missing pinned SHA-256")
        check(item.get("url") == f"https://huggingface.co/{MODEL}/resolve/{REVISION}/{name}",
              "source must be the exact official pinned URL")
    check(manifest.get("total_bytes") == sum(item["size_bytes"] for item in files), "manifest byte total mismatch")
    return files


class Runner:
    def __init__(self, manifest, parent_id, *, drive=None, source=None,
                 manifest_bytes=None, license_spdx=None, license_sha256=None,
                 estimated_external_usd=None, external_budget_usd=0):
        self.manifest = json.loads(canonical(manifest))
        self.files = validate(self.manifest)
        check(isinstance(parent_id, str) and re.fullmatch(r"[A-Za-z0-9_-]{10,100}", parent_id), "explicit destination folder ID required")
        check(drive is None or source is None or drive is not source, "Drive credentials must never be used for HF")
        check(source is None or (getattr(source, "credentials", None) is None and getattr(source, "auth", None) is None
              and not getattr(source, "headers", {}).get("Authorization")), "HF session must be anonymous")
        self.parent, self.drive, self.source = parent_id, drive, source
        self.pin = hashlib.sha256(canonical(self.manifest)).hexdigest()
        self.manifest_bytes = manifest_bytes
        self.license_spdx, self.license_sha256 = license_spdx, license_sha256
        self.estimated_external_usd, self.external_budget_usd = estimated_external_usd, external_budget_usd
        self._sessions = {}  # Bearer session URLs are NEVER serialized or logged.

    def admit_live(self):
        """Offline admission, also called before notebook authentication and every live run."""
        check(type(self.manifest_bytes) is bytes, "exact raw manifest bytes required for live admission")
        try:
            bound = json.loads(self.manifest_bytes)
        except (ValueError, UnicodeError):
            raise StreamError("raw manifest is not valid JSON") from None
        check(canonical(bound) == canonical(self.manifest), "runner manifest differs from exact admitted bytes")
        check(self.files == validate(self.manifest)
              and self.pin == hashlib.sha256(canonical(self.manifest)).hexdigest(),
              "runner files or manifest identity changed after construction")
        license_file = next((item for item in self.files if item["path"] == "LICENSE"), None)
        check(license_file is not None and license_file["sha256"] == self.license_sha256,
              "archive LICENSE hash differs from the admission license pin")
        try:
            return validate_model(self.manifest["model_id"], self.manifest["revision"],
                                  self.license_sha256, "archive", self.manifest["total_bytes"],
                                  license_spdx=self.license_spdx, manifest_bytes=self.manifest_bytes,
                                  estimated_external_usd=self.estimated_external_usd,
                                  external_budget_usd=self.external_budget_usd)
        except PolicyDenied as error:
            raise StreamError("live admission denied: " + str(error)) from None

    def plan(self):
        return {"dry_run": True, "model": MODEL, "revision": REVISION, "folder_id": self.parent,
                "file_count": len(self.files), "total_bytes": sum(x["size_bytes"] for x in self.files),
                "payload_buffer_bytes": CHUNK, "local_weight_spool_bytes": 0,
                "resume": "active-kernel byte offsets; after kernel loss verified completed files skip, incomplete files restart in place",
                "archive_only": True, "inference_run": False,
                "live_admission": "required before authentication and requests; dry run is not admitted",
                "estimated_external_usd": self.estimated_external_usd,
                "external_spend_cap_usd": self.external_budget_usd,
                "billing_enforced": False, "actual_external_usd": None}

    def _request(self, method, url, **kwargs):
        parsed = urlsplit(url)
        check(parsed.scheme == "https" and parsed.netloc == "www.googleapis.com"
              and (parsed.path.startswith("/drive/v3/") or parsed.path.startswith("/upload/drive/v3/files")),
              "Drive request origin rejected")
        try:
            return self.drive.request(method, url, timeout=(20, 120), allow_redirects=False, **kwargs)
        except Exception:
            raise StreamError("Drive transport interrupted; no session URL exposed") from None

    def _json(self, method, url, **kwargs):
        response = self._request(method, url, **kwargs)
        try:
            check(response.status_code in (200, 201), f"Drive metadata request failed (HTTP {response.status_code})")
            value = response.json()
            check(type(value) is dict, "invalid Drive metadata")
            return value
        except StreamError:
            raise
        except Exception:
            raise StreamError("invalid Drive metadata response") from None
        finally:
            response.close()

    def _props(self, item):
        return {"merlinManifest": self.pin, "merlinRevision": REVISION, "merlinPath": item["path"],
                "merlinSHA256": item["sha256"], "merlinBytes": str(item["size_bytes"])}

    def _metadata(self, file_id):
        check(isinstance(file_id, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,100}", file_id), "invalid Drive file identity")
        value = self._json("GET", API + "/files/" + file_id, params={"fields": FIELDS})
        check(value.get("id") == file_id, "Drive returned the wrong file identity")
        return value

    def _scope(self, metadata, item):
        check(isinstance(metadata.get("id"), str) and re.fullmatch(r"[A-Za-z0-9_-]{1,100}", metadata["id"]), "invalid scoped file identity")
        check(metadata.get("parents") == [self.parent] and metadata.get("trashed") is False,
              "file is outside the exact destination or is trashed")
        check(metadata.get("mimeType") == "application/octet-stream"
              and metadata.get("appProperties") == self._props(item), "file metadata pin mismatch")
        check(metadata.get("name") in (item["path"], item["path"] + ".merlin-partial"), "unexpected archive filename")

    def _complete(self, metadata, item):
        return metadata.get("size") == str(item["size_bytes"]) and metadata.get("sha256Checksum") == item["sha256"]

    def _quota(self, needed):
        value = self._json("GET", API + "/about", params={"fields": "storageQuota(limit,usage),maxUploadSize"})
        quota = value.get("storageQuota", {})
        check(all(isinstance(quota.get(key), str) and quota[key].isdigit() for key in ("limit", "usage")),
              "finite Drive quota/usage unavailable; stop")
        check(int(quota["limit"]) - int(quota["usage"]) >= needed + RESERVE, "insufficient Drive quota including 1 GiB reserve")
        maximum = value.get("maxUploadSize")
        check(isinstance(maximum, str) and maximum.isdigit()
              and int(maximum) >= max(item["size_bytes"] for item in self.files), "Drive maximum upload size is unknown or insufficient")

    def _inventory(self):
        query = f"'{self.parent}' in parents and trashed = false and appProperties has {{ key='merlinManifest' and value='{self.pin}' }} and appProperties has {{ key='merlinRevision' and value='{REVISION}' }}"
        result, token, seen = {}, None, set()
        for _ in range(4):
            params = {"q": query, "spaces": "drive", "pageSize": 100, "fields": "nextPageToken,incompleteSearch,files(" + FIELDS + ")"}
            if token:
                params["pageToken"] = token
            page = self._json("GET", API + "/files", params=params)
            check(page.get("incompleteSearch") is False, "inventory completeness not confirmed; stop")
            check(type(page.get("files")) is list, "invalid scoped inventory")
            for metadata in page["files"]:
                name = metadata.get("appProperties", {}).get("merlinPath")
                item = next((x for x in self.files if x["path"] == name), None)
                check(item is not None and name not in result, "unknown or duplicate archive entry; stop")
                self._scope(metadata, item)
                result[name] = metadata
            token = page.get("nextPageToken")
            if not token:
                return result
            check(isinstance(token, str) and token not in seen, "invalid inventory page token")
            seen.add(token)
        raise StreamError("scoped inventory page bound exceeded")

    def _range(self, item, start):
        length = min(CHUNK, item["size_bytes"] - start)
        response = None
        try:
            response = self.source.get(item["url"], headers={"Range": f"bytes={start}-{start + length - 1}",
                                      "Accept-Encoding": "identity"}, stream=True, timeout=(20, 120))
            whole = start == 0 and length == item["size_bytes"] and length <= CHUNK
            check(response.status_code == 206 or (response.status_code == 200 and whole), "source ignored bounded partial Range")
            if response.status_code == 206:
                check(response.headers.get("Content-Range") == f"bytes {start}-{start + length - 1}/{item['size_bytes']}", "source Content-Range mismatch")
            check(response.headers.get("Content-Length") == str(length), "source chunk length mismatch")
            check(response.headers.get("Content-Encoding", "identity") == "identity", "encoded source body rejected")
            buffer = bytearray(length)
            view, cursor = memoryview(buffer), 0
            while cursor < length:
                part = view[cursor:min(cursor + 65536, length)]
                count = response.raw.readinto(part)
                check(type(count) is int and 0 < count <= len(part), "short or malformed source body")
                cursor += count
            check(not response.raw.read(1), "source body exceeds declared chunk")
            if response.status_code == 200:
                check(hashlib.sha256(buffer).hexdigest() == item["sha256"], "whole-file source hash mismatch")
            return buffer
        except StreamError:
            raise
        except Exception:
            raise StreamError("source transfer interrupted; source details withheld") from None
        finally:
            if response is not None:
                response.close()

    def _start(self, file_id, item):
        response = self._request("PATCH", UPLOAD + "/" + file_id, params={"uploadType": "resumable"},
                                 headers={"X-Upload-Content-Type": "application/octet-stream",
                                          "X-Upload-Content-Length": str(item["size_bytes"])}, json={})
        try:
            check(response.status_code == 200, "cannot start resumable upload")
            location = response.headers.get("Location", "")
            parsed = urlsplit(location)
            check(parsed.scheme == "https" and parsed.netloc == "www.googleapis.com"
                  and parsed.path.startswith("/upload/drive/v3/files"), "invalid resumable session origin")
            return {"url": location, "offset": 0, "sent_end": 0}
        finally:
            response.close()

    def _ack(self, response, session, total):
        if response.status_code == 404:
            session["expired"] = True
            raise StreamError("resumable session expired; rerun to restart this partial file")
        if response.status_code in (200, 201):
            check(session["sent_end"] == total, "premature upload completion")
            session["offset"] = total
            return True
        check(response.status_code == 308, f"upload stopped (HTTP {response.status_code}); partial remains")
        header = response.headers.get("Range")
        match = re.fullmatch(r"bytes=0-([0-9]+)", header) if isinstance(header, str) else None
        check(header is None or match is not None, "noncontiguous or malformed acknowledgement")
        offset = int(match.group(1)) + 1 if match else 0
        check(session["offset"] <= offset <= session["sent_end"] and offset < total,
              "acknowledgement regressed or exceeds sent bytes")
        session["offset"] = offset
        return False

    def _probe(self, session, total):
        response = self._request("PUT", session["url"], headers={"Content-Length": "0", "Content-Range": f"bytes */{total}"}, data=b"")
        try:
            return self._ack(response, session, total)
        finally:
            response.close()

    def _upload(self, file_id, item):
        session = self._sessions.get(file_id)
        complete = False
        if session:
            try:
                if not session.get("expired"):
                    complete = self._probe(session, item["size_bytes"])
            except StreamError:
                if not session.get("expired"):
                    raise
            if session.get("expired"):
                self._sessions.pop(file_id, None)
                session = None
        if session is None:
            session = self._start(file_id, item)
            self._sessions[file_id] = session
        stalled = 0
        while not complete:
            start = session["offset"]
            buffer = self._range(item, start)
            end = start + len(buffer)
            session["sent_end"] = end
            try:
                response = self._request("PUT", session["url"], headers={"Content-Length": str(len(buffer)),
                                        "Content-Range": f"bytes {start}-{end - 1}/{item['size_bytes']}"}, data=memoryview(buffer))
            except StreamError:
                del buffer
                complete = self._probe(session, item["size_bytes"])
            else:
                del buffer
                try:
                    if response.status_code >= 500:
                        complete = self._probe(session, item["size_bytes"])
                    else:
                        complete = self._ack(response, session, item["size_bytes"])
                finally:
                    response.close()
                del response  # Release PreparedRequest.body before allocating the next payload.
            stalled = stalled + 1 if session["offset"] == start else 0
            check(stalled < 3, "no acknowledged progress; stop and retain partial")

    def run(self, *, live=False):
        if not live:
            return self.plan()
        admission = self.admit_live()  # No provider request is reachable before this check.
        check(self.drive is not None and self.source is not None, "explicit user-authorized and anonymous sessions required")
        self._quota(0)  # First authorized call; no listing until quota is known.
        folder = self._json("GET", API + "/files/" + self.parent, params={"fields": "id,mimeType,trashed,capabilities(canAddChildren)"})
        check(folder.get("id") == self.parent and folder.get("mimeType") == "application/vnd.google-apps.folder"
              and folder.get("trashed") is False and folder.get("capabilities", {}).get("canAddChildren") is True,
              "destination folder cannot accept files")
        inventory, results = self._inventory(), []
        remaining = sum(item["size_bytes"] for item in self.files if not self._complete(inventory.get(item["path"], {}), item))
        self._quota(remaining)
        for item in self.files:
            metadata = inventory.get(item["path"])
            if metadata:
                metadata = self._metadata(metadata["id"])
                self._scope(metadata, item)
                if metadata["name"] == item["path"]:
                    check(self._complete(metadata, item), "final file hash/size missing or mismatched; refuse overwrite")
                    results.append({"name": item["path"], "status": "verified_existing", "file_id": metadata["id"]})
                    continue
            self._quota(max(remaining, 0 if metadata and self._complete(metadata, item) else item["size_bytes"]))
            if metadata is None:
                metadata = self._json("POST", API + "/files", params={"fields": FIELDS}, json={"name": item["path"] + ".merlin-partial",
                         "parents": [self.parent], "mimeType": "application/octet-stream", "appProperties": self._props(item)})
                self._scope(metadata, item)
            file_id = metadata["id"]
            if not self._complete(metadata, item):
                self._upload(file_id, item)
                remaining = max(0, remaining - item["size_bytes"])
            verified = self._metadata(file_id)
            self._scope(verified, item)
            check(self._complete(verified, item), "provider SHA-256/size not verified; partial name retained")
            self._json("PATCH", API + "/files/" + file_id, params={"fields": FIELDS}, json={"name": item["path"]})
            final = self._metadata(file_id)
            self._scope(final, item)
            check(final["name"] == item["path"] and self._complete(final, item), "post-publication verification failed")
            self._sessions.pop(file_id, None)
            results.append({"name": item["path"], "status": "verified_published", "file_id": file_id})
        return {"dry_run": False, "verified_files": results, "model_executed": False,
                "admission": admission, "billing_enforced": False, "actual_external_usd": None}
