"""Bounded Google Drive cold-archive protocol for SYNTHETIC qualification only.

This is a transfer adapter, not a second project registry. Its private SQLite
ledger holds resumable sessions; callers may register the returned non-secret
receipt through MerlinRegistry/ArtifactRef and acknowledge their existing outbox
event only after readback verification. No OAuth acquisition or Titan provider is
implemented here. Real-content operations deliberately remain unavailable.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import time
from typing import Callable, Mapping, Protocol
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

try:
    import fcntl
except ImportError:  # Fail closed rather than silently drop the transfer lock.
    fcntl = None


API = "https://www.googleapis.com/drive/v3"
UPLOAD = "https://www.googleapis.com/upload/drive/v3/files"
QUANTUM = 256 * 1024
MAX_METADATA = 64 * 1024
MAX_PACK = 256 * 1024 * 1024


class DriveArchiveError(RuntimeError):
    """A sanitized adapter error; never contains provider bodies/session URLs."""


class DriveRetryableError(DriveArchiveError):
    """Retry the same operation later; acknowledged progress remains durable."""


class DriveProtocolError(DriveArchiveError):
    """Provider response violated a checked protocol invariant."""


class DriveQuotaError(DriveArchiveError):
    """Provider capacity or the explicit local storage budget is insufficient."""


@dataclass(frozen=True)
class DriveResponse:
    status: int
    headers: Mapping[str, str] = field(default_factory=dict, repr=False)
    body: bytes = field(default=b"", repr=False)


class DriveTransport(Protocol):
    def request(self, method: str, url: str, *, headers: Mapping[str, str],
                body: bytes, max_response_bytes: int) -> DriveResponse: ...


def _integer(value, name: str, *, minimum: int = 0) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")
    return value


def _provider_integer(value, name: str) -> int:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{1,20}", value):
        raise DriveProtocolError(f"invalid provider {name}")
    result = int(value)
    if result > 2**63 - 1:
        raise DriveProtocolError(f"provider {name} exceeds supported integer range")
    return result


def _identifier(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,200}", value):
        raise ValueError("Drive identifier is invalid")
    return value


def _allowed_url(url: str, *, session: bool = False) -> None:
    try:
        parts = urlsplit(url)
        allowed = (parts.scheme == "https" and parts.hostname == "www.googleapis.com"
                   and parts.port in (None, 443) and not parts.username
                   and not parts.password and not parts.fragment
                   and not any(c in url for c in "\r\n\x00"))
        allowed = allowed and (parts.path == "/upload/drive/v3/files" if session else
                              parts.path.startswith("/drive/v3/") or
                              parts.path == "/upload/drive/v3/files")
    except (TypeError, ValueError):
        allowed = False
    if not allowed:
        raise DriveProtocolError("unapproved Drive request origin or path")


def _synthetic(classification: str) -> None:
    if classification != "synthetic":
        raise PermissionError(
            "Drive archive is synthetic-only; a qualified live Titan route is not implemented"
        )


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class UrllibDriveTransport:
    """Optional standard-library HTTPS transport; credentials remain external.

    No redirects are followed, including same-origin redirects. The token
    provider must supply a short-lived access token. It is neither persisted nor
    printed. A live OAuth consent/refresh implementation is outside this adapter.
    """
    def __init__(self, token_provider: Callable[[], str], *, timeout: float = 30):
        if not callable(token_provider) or not isinstance(timeout, (int, float)) or not 0 < timeout <= 60:
            raise ValueError("token provider and a timeout of 0..60 seconds are required")
        self._token_provider = token_provider
        self._timeout = timeout
        self._opener = build_opener(_NoRedirect())

    def request(self, method: str, url: str, *, headers: Mapping[str, str],
                body: bytes, max_response_bytes: int) -> DriveResponse:
        _allowed_url(url)
        _integer(max_response_bytes, "max_response_bytes", minimum=1)
        if max_response_bytes > MAX_PACK or method not in {"GET", "POST", "PUT"}:
            raise ValueError("unsupported request bounds or method")
        try:
            # The callback is outside this adapter's error contract. Even an
            # exception using one of our public error classes may contain an
            # OAuth response or token, so never rethrow callback text verbatim.
            try:
                token = self._token_provider()
            except Exception:
                raise DriveRetryableError("access-token provider failed") from None
            if (not isinstance(token, str) or not token or len(token) > 16384
                    or any(c.isspace() for c in token)):
                raise DriveArchiveError("access-token provider returned an invalid token")
            request_headers = dict(headers)
            if any(k.lower() == "authorization" for k in request_headers):
                raise DriveArchiveError("authorization must come from the external token provider")
            request_headers["Authorization"] = "Bearer " + token
            request = Request(url, data=body if method != "GET" else None,
                              headers=request_headers, method=method)
            try:
                response = self._opener.open(request, timeout=self._timeout)
            except HTTPError as error:
                response = error
            with response:
                content = response.read(max_response_bytes + 1)
                if len(content) > max_response_bytes:
                    raise DriveProtocolError("provider response exceeds byte bound")
                return DriveResponse(response.code, dict(response.headers), content)
        except DriveArchiveError:
            raise
        except Exception:
            raise DriveRetryableError("Drive transport failed; retry the recorded operation") from None


@dataclass(frozen=True)
class DriveQuota:
    limit_bytes: int | None
    usage_bytes: int
    max_upload_bytes: int | None

    @property
    def available_bytes(self) -> int | None:
        return None if self.limit_bytes is None else max(0, self.limit_bytes - self.usage_bytes)

    @classmethod
    def from_about(cls, data: Mapping) -> "DriveQuota":
        quota = data.get("storageQuota")
        if not isinstance(quota, dict) or "usage" not in quota:
            raise DriveProtocolError("provider did not return storageQuota usage")
        # A missing limit is not evidence of a particular purchased allocation.
        limit = _provider_integer(quota["limit"], "quota limit") if "limit" in quota else None
        usage = _provider_integer(quota["usage"], "quota usage")
        maximum = _provider_integer(data["maxUploadSize"], "upload maximum") if "maxUploadSize" in data else None
        return cls(limit, usage, maximum)


class DriveArchive:
    """Serialize bounded immutable synthetic packs into an explicit Drive folder.

    POSIX only: a nonblocking file lock allows a single upload worker per private
    state directory. Local budget counts complete AND pending packs. Retrying the
    same folder/digest reuses the pre-generated Drive ID. This is a qualification
    adapter, not a high-throughput transfer service or a Titan qualification.
    """
    def __init__(self, transport: DriveTransport, state_dir: str | Path, *,
                 storage_budget_bytes: int, reserve_bytes: int = 0,
                 chunk_bytes: int = QUANTUM, max_pack_bytes: int = 64 * 1024 * 1024):
        self.transport = transport
        self.storage_budget_bytes = _integer(storage_budget_bytes, "storage_budget_bytes", minimum=1)
        self.reserve_bytes = _integer(reserve_bytes, "reserve_bytes")
        self.chunk_bytes = _integer(chunk_bytes, "chunk_bytes", minimum=QUANTUM)
        self.max_pack_bytes = _integer(max_pack_bytes, "max_pack_bytes", minimum=1)
        if self.chunk_bytes % QUANTUM or self.chunk_bytes > 8 * 1024 * 1024:
            raise ValueError("chunk_bytes must be a multiple of 256 KiB and at most 8 MiB")
        if self.max_pack_bytes > MAX_PACK:
            raise ValueError("pack byte ceiling exceeds this bounded prototype")
        self.state_dir = Path(state_dir)
        if ".." in self.state_dir.parts or self.state_dir.is_symlink():
            raise ValueError("state directory must be traversal-free and not a symlink")
        self.state_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        os.chmod(self.state_dir, 0o700)
        self._db_path = self.state_dir / "drive-transfers.sqlite3"

    def _request(self, method: str, url: str, *, headers=None, body=b"",
                 limit: int = MAX_METADATA) -> DriveResponse:
        _allowed_url(url)
        try:
            response = self.transport.request(method, url, headers=headers or {}, body=body,
                                              max_response_bytes=limit)
        except DriveArchiveError:
            raise
        except Exception:
            raise DriveRetryableError("Drive transport interrupted; progress was retained") from None
        if not isinstance(response, DriveResponse) or not isinstance(response.body, bytes):
            raise DriveProtocolError("invalid transport response")
        if len(response.body) > limit:
            raise DriveProtocolError("provider response exceeds byte bound")
        if response.status == 429 or 500 <= response.status <= 599:
            raise DriveRetryableError("Drive temporary failure; retry later within the quota budget")
        return response

    @staticmethod
    def _json(response: DriveResponse) -> dict:
        try:
            value = json.loads(response.body)
        except (ValueError, UnicodeError):
            raise DriveProtocolError("provider returned invalid JSON") from None
        if not isinstance(value, dict):
            raise DriveProtocolError("provider JSON must be an object")
        return value

    @staticmethod
    def _header(response: DriveResponse, key: str) -> str | None:
        return next((v for k, v in response.headers.items() if k.lower() == key.lower()), None)

    @contextmanager
    def _ledger(self):
        if fcntl is None:
            raise DriveArchiveError("this qualification adapter requires POSIX file locking")
        lock_path = self.state_dir / "transfer.lock"
        flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(lock_path, flags, 0o600)
        try:
            try:
                fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise DriveRetryableError("another upload owns this transfer ledger") from None
            if self._db_path.is_symlink():
                raise DriveArchiveError("transfer ledger cannot be a symlink")
            db = sqlite3.connect(self._db_path)
            os.chmod(self._db_path, 0o600)
            db.row_factory = sqlite3.Row
            try:
                db.execute("""CREATE TABLE IF NOT EXISTS transfers (
                    transfer_key TEXT PRIMARY KEY, digest TEXT NOT NULL,
                    size_bytes INTEGER NOT NULL, folder_id TEXT NOT NULL,
                    file_id TEXT, session_url TEXT, acknowledged INTEGER NOT NULL DEFAULT 0,
                    sent_until INTEGER NOT NULL DEFAULT 0, receipt_json TEXT)""")
                db.commit()
                yield db
            finally:
                db.close()
        finally:
            os.close(descriptor)

    def read_quota(self) -> DriveQuota:
        response = self._request("GET", API + "/about?fields=storageQuota,maxUploadSize")
        if response.status != 200:
            raise DriveArchiveError("Drive quota read failed")
        return DriveQuota.from_about(self._json(response))

    def _check_capacity(self, size: int, already_reserved: int) -> None:
        if already_reserved + size > self.storage_budget_bytes:
            raise DriveQuotaError("projected archive exceeds the explicit local storage budget")
        quota = self.read_quota()
        if quota.max_upload_bytes is not None and size > quota.max_upload_bytes:
            raise DriveQuotaError("pack exceeds provider maximum upload size")
        if quota.available_bytes is not None and size + self.reserve_bytes > quota.available_bytes:
            raise DriveQuotaError("provider free capacity is below pack size plus reserve")

    def download_range(self, file_id: str, start: int, end: int, *, total_bytes: int,
                       expected_sha256: str | None = None, classification: str = "synthetic") -> bytes:
        """Read an inclusive bounded byte range; optional digest covers that range."""
        _synthetic(classification)
        _identifier(file_id)
        _integer(start, "start")
        _integer(end, "end")
        _integer(total_bytes, "total_bytes", minimum=1)
        if end < start or end >= total_bytes or end - start + 1 > self.chunk_bytes:
            raise ValueError("range must fit the object and configured chunk bound")
        if expected_sha256 is not None and not re.fullmatch(r"[0-9a-f]{64}", expected_sha256):
            raise ValueError("expected_sha256 must be a lowercase SHA-256 digest")
        response = self._request("GET", API + "/files/" + file_id + "?alt=media",
                                 headers={"Range": f"bytes={start}-{end}"}, limit=end - start + 1)
        expected_range = f"bytes {start}-{end}/{total_bytes}"
        if (response.status != 206 or self._header(response, "Content-Range") != expected_range
                or len(response.body) != end - start + 1):
            raise DriveProtocolError("Drive range readback did not match the requested bytes")
        if expected_sha256 is not None and hashlib.sha256(response.body).hexdigest() != expected_sha256:
            raise DriveProtocolError("range SHA-256 mismatch")
        return response.body

    def _verify(self, file_id: str, size: int, digest: str) -> None:
        result = hashlib.sha256()
        for start in range(0, size, self.chunk_bytes):
            result.update(self.download_range(file_id, start, min(size, start + self.chunk_bytes) - 1,
                                              total_bytes=size))
        if result.hexdigest() != digest:
            raise DriveProtocolError("complete Drive readback SHA-256 mismatch")

    def _finish(self, db, key: str, row: Mapping, response: DriveResponse | None = None) -> dict:
        if response is not None:
            metadata = self._json(response)
            if metadata.get("id") != row["file_id"]:
                raise DriveProtocolError("completed upload returned a different file ID")
            if "size" in metadata and _provider_integer(metadata["size"], "file size") != row["size_bytes"]:
                raise DriveProtocolError("completed upload returned a different file size")
        self._verify(row["file_id"], row["size_bytes"], row["digest"])
        receipt = {"schema": "merlin-synthetic-drive-receipt/1", "classification": "synthetic",
                   "file_id": row["file_id"], "folder_id": row["folder_id"],
                   "sha256": row["digest"], "size_bytes": row["size_bytes"],
                   "verification": "complete-range-readback-sha256", "verified_at": time.time(),
                   "production_qualified": False}
        db.execute("UPDATE transfers SET receipt_json=?,session_url=NULL,acknowledged=size_bytes WHERE transfer_key=?",
                   (json.dumps(receipt, sort_keys=True, separators=(",", ":")), key))
        db.commit()
        return receipt

    @staticmethod
    def _ack(response: DriveResponse, row: Mapping) -> int:
        header = DriveArchive._header(response, "Range")
        if header is None:
            offset = 0
        else:
            match = re.fullmatch(r"bytes=0-([0-9]{1,20})", header)
            if not match:
                raise DriveProtocolError("invalid upload acknowledgement range")
            offset = int(match[1]) + 1
        if not row["acknowledged"] <= offset <= row["sent_until"] or offset > row["size_bytes"]:
            raise DriveProtocolError("upload acknowledgement exceeds sent bytes or regresses")
        return offset

    def upload_pack(self, path: str | Path, *, folder_id: str,
                    classification: str = "synthetic") -> dict:
        _synthetic(classification)
        _identifier(folder_id)
        path = Path(path)
        if ".." in path.parts or path.is_symlink():
            raise ValueError("pack source must be traversal-free and not a symlink")
        # Avoid blocking on a FIFO and avoid following a swapped final symlink.
        source_fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
                            | getattr(os, "O_NONBLOCK", 0))
        with os.fdopen(source_fd, "rb") as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= self.max_pack_bytes:
                raise ValueError("pack must be a nonempty regular file within the byte ceiling")
            content = stream.read(self.max_pack_bytes + 1)
        if len(content) != info.st_size:
            raise ValueError("pack size changed during its bounded immutable snapshot")
        # Snapshot bytes once: later path changes cannot alter the submitted pack.
        size = len(content)
        digest = hashlib.sha256(content).hexdigest()
        key = hashlib.sha256((folder_id + ":" + digest).encode()).hexdigest()
        with self._ledger() as db:
            row = db.execute("SELECT * FROM transfers WHERE transfer_key=?", (key,)).fetchone()
            if row is None:
                reserved = db.execute("SELECT COALESCE(SUM(size_bytes),0) FROM transfers").fetchone()[0]
                self._check_capacity(size, reserved)
                db.execute("INSERT INTO transfers(transfer_key,digest,size_bytes,folder_id) VALUES(?,?,?,?)",
                           (key, digest, size, folder_id))
                db.commit()
                row = db.execute("SELECT * FROM transfers WHERE transfer_key=?", (key,)).fetchone()
            if row["receipt_json"] is not None:
                # A replayed receipt states its original verification time; it is
                # not a claim that this later call rechecked remote storage.
                return json.loads(row["receipt_json"])
            # A restart may supply a smaller current budget. Persisted pending
            # reservations are not authority to exceed that new ceiling. This
            # check is local and occurs before querying or sending more bytes.
            reserved = db.execute("SELECT COALESCE(SUM(size_bytes),0) FROM transfers").fetchone()[0]
            if reserved > self.storage_budget_bytes:
                raise DriveQuotaError("reserved archive exceeds the current explicit local storage budget")
            if row["file_id"] is None:
                response = self._request("GET", API + "/files/generateIds?count=1&space=drive&type=files")
                if response.status != 200:
                    raise DriveArchiveError("Drive file-ID reservation failed")
                ids = self._json(response).get("ids")
                if not isinstance(ids, list) or len(ids) != 1:
                    raise DriveProtocolError("Drive did not return one reserved file ID")
                file_id = _identifier(ids[0])
                db.execute("UPDATE transfers SET file_id=? WHERE transfer_key=?", (file_id, key))
                db.commit()
                row = db.execute("SELECT * FROM transfers WHERE transfer_key=?", (key,)).fetchone()
            if row["session_url"]:
                _allowed_url(row["session_url"], session=True)
                response = self._request("PUT", row["session_url"],
                                         headers={"Content-Length": "0", "Content-Range": f"bytes */{size}"})
                if response.status in (200, 201):
                    return self._finish(db, key, row, response)
                if response.status == 308:
                    offset = self._ack(response, row)
                    db.execute("UPDATE transfers SET acknowledged=? WHERE transfer_key=?", (offset, key))
                    db.commit()
                elif response.status in (404, 410):
                    # A pre-generated ID lets us resolve a lost completion reply
                    # without publishing a second copy under a different ID.
                    probe = self._request("GET", API + "/files/" + row["file_id"] + "?fields=id,size")
                    if probe.status == 200:
                        return self._finish(db, key, row, probe)
                    if probe.status != 404:
                        raise DriveArchiveError("expired upload needs a successful file-ID check")
                    db.execute("UPDATE transfers SET session_url=NULL,acknowledged=0,sent_until=0 WHERE transfer_key=?", (key,))
                    db.commit()
                else:
                    raise DriveArchiveError("Drive upload status query failed")
                row = db.execute("SELECT * FROM transfers WHERE transfer_key=?", (key,)).fetchone()
            if not row["session_url"]:
                metadata = {"id": row["file_id"], "name": "synthetic-pack-" + digest + ".bin",
                            "mimeType": "application/octet-stream", "parents": [folder_id],
                            "appProperties": {"classification": "synthetic", "sha256": digest}}
                response = self._request("POST", UPLOAD + "?uploadType=resumable&fields=id,size",
                                         headers={"Content-Type": "application/json; charset=UTF-8",
                                                  "X-Upload-Content-Type": "application/octet-stream",
                                                  "X-Upload-Content-Length": str(size)},
                                         body=json.dumps(metadata, sort_keys=True).encode())
                if response.status == 409:
                    probe = self._request("GET", API + "/files/" + row["file_id"] + "?fields=id,size")
                    if probe.status == 200:
                        return self._finish(db, key, row, probe)
                if response.status != 200:
                    raise DriveArchiveError("Drive resumable initialization failed")
                session = self._header(response, "Location")
                _allowed_url(session, session=True)
                db.execute("UPDATE transfers SET session_url=? WHERE transfer_key=?", (session, key))
                db.commit()
            for _ in range(size // self.chunk_bytes + 3):
                row = db.execute("SELECT * FROM transfers WHERE transfer_key=?", (key,)).fetchone()
                start = row["acknowledged"]
                if start >= size:
                    raise DriveRetryableError("all bytes acknowledged; final completion response is still required")
                stop = min(size, start + self.chunk_bytes)
                # Persist the upper bound before sending: interruption can occur
                # after the provider receives bytes but before it acknowledges.
                db.execute("UPDATE transfers SET sent_until=? WHERE transfer_key=?", (stop, key))
                db.commit()
                row = db.execute("SELECT * FROM transfers WHERE transfer_key=?", (key,)).fetchone()
                response = self._request("PUT", row["session_url"],
                                         headers={"Content-Length": str(stop - start),
                                                  "Content-Range": f"bytes {start}-{stop - 1}/{size}"},
                                         body=content[start:stop])
                if response.status in (200, 201):
                    if stop != size:
                        raise DriveProtocolError("provider reported completion before all bytes were submitted")
                    return self._finish(db, key, row, response)
                if response.status != 308:
                    raise DriveArchiveError("Drive upload chunk failed; retained session requires a status check")
                offset = self._ack(response, row)
                db.execute("UPDATE transfers SET acknowledged=? WHERE transfer_key=?", (offset, key))
                db.commit()
                if offset == start:
                    raise DriveRetryableError("upload made no acknowledged progress; retry later")
            raise DriveRetryableError("upload exceeded its bounded request budget; resume later")
