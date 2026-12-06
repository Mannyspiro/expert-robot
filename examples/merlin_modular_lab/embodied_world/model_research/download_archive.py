"""Archive pinned public model bytes; never load a model or publisher code.

Standard library only. Default: read-only, no network. Live mode requires an
explicit flag, a payload budget, and user-confirmed free Drive capacity. Use
one writer on one POSIX host; a Drive mount is not a distributed lock service.
"""
from __future__ import annotations

import argparse
import contextlib
import fcntl
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import shutil
import stat
import time
import urllib.error
import urllib.parse
import urllib.request

MODEL_ID = "deepseek-ai/DeepSeek-V4.1-Flash-1017"
REVISION = "08c8657f02291e11b6f6b63e0e16014f8e748518"
DEFAULT_MAX_BYTES = 520_000_000_000
CHUNK_BYTES = 64 * 1024 * 1024
READ_BYTES = 1024 * 1024
SPOOL_RESERVE_BYTES = 10 * 1024 * 1024 * 1024
SAFE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,159}\Z")
SHA256 = re.compile(r"[a-f0-9]{64}\Z")
CONTENT_RANGE = re.compile(r"bytes ([0-9]+)-([0-9]+)/([0-9]+)\Z")
DOCUMENTS = {"LICENSE", "README.md", "chat_template.jinja", "config.json",
             "model.safetensors.index.json", "tokenizer.json", "tokenizer_config.json"}


class ArchiveError(ValueError):
    """A bounded archive operation could not be safely completed."""


def require(condition, message):
    if not condition:
        raise ArchiveError(message)


def integer(value, minimum=0):
    require(type(value) is int and value >= minimum, "nonnegative integer byte budget required")
    return value


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def validate_manifest(manifest, max_total_bytes=DEFAULT_MAX_BYTES):
    integer(max_total_bytes, 1)
    require(type(manifest) is dict and manifest.get("schema") == "merlin-pinned-model-archive/1",
            "unsupported archive manifest")
    require(manifest.get("model_id") == MODEL_ID and manifest.get("revision") == REVISION,
            "this runner accepts only its pinned official DeepSeek revision")
    files = manifest.get("files")
    require(type(files) is list and 1 <= len(files) <= 128, "bounded file list required")
    names, total = set(), 0
    for entry in files:
        require(type(entry) is dict, "file descriptor required")
        name = entry.get("path")
        require(isinstance(name, str) and SAFE_NAME.fullmatch(name), "safe original basename required")
        require(name not in names and not name.endswith((".part", ".lock")), "duplicate/reserved filename")
        names.add(name)
        require(name in DOCUMENTS or re.fullmatch(r"model-[0-9]{5}-of-[0-9]{6}\.safetensors", name)
                or re.fullmatch(r"model-[0-9]{5}-of-[0-9]{5}\.safetensors", name),
                "only original safetensors and inert model metadata are allowed")
        integer(entry.get("size_bytes"), 1)
        require(isinstance(entry.get("sha256"), str) and SHA256.fullmatch(entry["sha256"]),
                "exact SHA-256 required for every file")
        expected = f"https://huggingface.co/{MODEL_ID}/resolve/{REVISION}/{name}"
        require(entry.get("url") == expected, "file URL must match the pinned official source")
        total += entry["size_bytes"]
    require(total == manifest.get("total_bytes"), "manifest byte total mismatch")
    require(total <= max_total_bytes, "manifest exceeds the explicit total payload budget")
    return files, total


def safe_destination(destination):
    root = Path(destination).absolute()
    require(".." not in root.parts, "destination must not contain parent traversal")
    for path in [root, *root.parents]:
        require(not path.is_symlink(), "symlink destinations are unsupported")
    require(not root.exists() or root.is_dir(), "destination must be a directory")
    return root


def file_size(path):
    require(not path.is_symlink(), "symlink archive files are unsupported")
    if not path.exists():
        return None
    info = path.stat()
    require(stat.S_ISREG(info.st_mode), "regular archive file required")
    return info.st_size


def _reported_free(path):
    while not path.exists():
        path = path.parent
    return shutil.disk_usage(path).free


def preflight(manifest, destination, max_total_bytes=DEFAULT_MAX_BYTES):
    files, total = validate_manifest(manifest, max_total_bytes)
    root = safe_destination(destination)
    existing, remaining = 0, 0
    for entry in files:
        final = file_size(root / entry["path"])
        partial = file_size(root / (entry["path"] + ".part"))
        require(final is None or partial is None, "both final and partial exist; preserve and inspect them")
        require(final is None or final == entry["size_bytes"], "existing final file has the wrong size")
        require(partial is None or partial <= entry["size_bytes"], "partial is larger than its pinned file")
        present = final if final is not None else partial or 0
        existing += present
        remaining += entry["size_bytes"] - present
    return {"schema": "merlin-archive-preflight/1", "model_id": MODEL_ID, "revision": REVISION,
            "file_count": len(files), "payload_bytes": total, "payload_gb_decimal": total / 1e9,
            "largest_file_bytes": max(entry["size_bytes"] for entry in files),
            "max_total_payload_bytes": max_total_bytes, "existing_payload_bytes": existing,
            "remaining_payload_bytes": remaining,
            "filesystem_reported_free_bytes": _reported_free(root),
            "provider_drive_quota_bytes": None,
            "quota_note": "Filesystem free space is not authenticated Google account quota; check Drive storage separately.",
            "existing_hashes_verified_by_preflight": False, "network_requests": 0,
            "inference_run": False, "publisher_code_executed": False}


def verify_file(path, entry):
    require(file_size(path) == entry["size_bytes"], f"size mismatch: {entry['path']}")
    digest, count = hashlib.sha256(), 0
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    with os.fdopen(fd, "rb") as stream:
        while True:
            block = stream.read(READ_BYTES)
            if not block:
                break
            count += len(block)
            require(count <= entry["size_bytes"], "file grew during verification")
            digest.update(block)
    require(count == entry["size_bytes"] and digest.hexdigest() == entry["sha256"],
            f"SHA-256 mismatch; file preserved without promotion: {entry['path']}")
    return digest.hexdigest()


def allowed_host(url):
    parsed = urllib.parse.urlsplit(url)
    host = parsed.hostname or ""
    return (parsed.scheme == "https" and parsed.username is None and parsed.password is None
            and parsed.port in (None, 443)
            and (host == "huggingface.co" or host.endswith(".huggingface.co")
                 or host == "hf.co" or host.endswith(".hf.co")))


class PublisherRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        require(allowed_host(newurl), "publisher redirect host is outside the supported HTTPS allowlist")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _response_headers(response, start, end, total):
    length = end - start + 1
    status = response.status
    if status == 206:
        match = CONTENT_RANGE.fullmatch(response.headers.get("Content-Range", "").strip())
        require(match and tuple(map(int, match.groups())) == (start, end, total), "wrong Content-Range; no bytes appended")
    else:
        require(status == 200 and start == 0 and end == total - 1,
                "server ignored a bounded/resumed Range request; no bytes appended")
    encoding = response.headers.get("Content-Encoding", "identity").lower()
    require(encoding in ("", "identity"), "encoded HTTP response is not accepted for exact-byte archives")
    declared = response.headers.get("Content-Length")
    require(declared is None or (declared.isdigit() and int(declared) == length), "wrong Content-Length")
    return length


def _append_range(entry, partial, start, end, open_url, free_bytes, reserve_bytes):
    req = urllib.request.Request(entry["url"], headers={"Range": f"bytes={start}-{end}",
            "Accept-Encoding": "identity", "User-Agent": "Merlin-pinned-archive/1"})
    try:
        with open_url(req, timeout=60) as response:
            expected = _response_headers(response, start, end, entry["size_bytes"])
            require(free_bytes(partial.parent) >= expected + reserve_bytes,
                    "reported filesystem free space is below the range and reserve budget")
            fd = os.open(partial, os.O_CREAT | os.O_WRONLY | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0), 0o600)
            with os.fdopen(fd, "ab", buffering=0) as stream:
                require(os.fstat(stream.fileno()).st_size == start, "partial changed before append; stop concurrent writers")
                received = 0
                while received < expected:
                    block = response.read(min(READ_BYTES, expected - received))
                    require(block, "range interrupted; rerun to resume the actual partial length")
                    written = stream.write(block)
                    require(written == len(block), "short filesystem write; partial preserved")
                    received += written
                if response.read(1):
                    stream.truncate(start)
                    os.fsync(stream.fileno())
                    raise ArchiveError("response exceeded its bounded range; appended range rolled back")
                stream.flush()
                os.fsync(stream.fileno())
                return received
    except (OSError, urllib.error.URLError, http.client.HTTPException) as exc:
        # Third-party exceptions can contain signed CDN URLs: never echo them.
        raise ArchiveError(f"transfer/storage interrupted for {entry['path']}; partial preserved; rerun to resume") from None


def _atomic_metadata(path, data):
    require(not path.is_symlink(), "symlink metadata is unsupported")
    temp = path.with_name(path.name + ".tmp")
    require(not temp.is_symlink(), "symlink metadata temporary file is unsupported")
    fd = os.open(temp, os.O_CREAT | os.O_WRONLY | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0), 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temp, path)


def archive(manifest, destination, *, run=False, offline=False,
            max_total_bytes=DEFAULT_MAX_BYTES, max_new_bytes=DEFAULT_MAX_BYTES,
            confirmed_drive_free_bytes=None, drive_reserve_bytes=50_000_000_000,
            filesystem_reserve_bytes=2_000_000_000, chunk_bytes=CHUNK_BYTES,
            spool_reserve_bytes=SPOOL_RESERVE_BYTES,
            open_url=None, free_bytes=_reported_free, progress=print):
    """Dry-run by default. Offline rehashes existing final files without writes.

    A live run streams ranges to .part, rereads mounted bytes for SHA-256, then
    uses os.replace in that directory. Cloud durability/atomicity is not proven
    by a mounted-filesystem readback. No credentials or model code are loaded.
    """
    require(not (run and offline), "live and offline modes are mutually exclusive")
    integer(max_new_bytes)
    integer(drive_reserve_bytes)
    integer(filesystem_reserve_bytes)
    integer(spool_reserve_bytes)
    integer(chunk_bytes, 1)
    require(chunk_bytes <= CHUNK_BYTES, "range size is bounded to 64 MiB")
    plan = preflight(manifest, destination, max_total_bytes)
    required_spool = plan["largest_file_bytes"] + spool_reserve_bytes
    plan["minimum_reported_local_free_bytes_for_new_transfer"] = required_spool
    plan["spool_gate_basis"] = "largest original file plus explicit reserve; conservative allowance, not measured DriveFUSE behavior"
    if not run and not offline:
        return {**plan, "outcome": "dry_run", "message": "No directory created, authentication requested, or model bytes transferred."}
    root = safe_destination(destination)
    files, _ = validate_manifest(manifest, max_total_bytes)
    if offline:
        results = []
        for entry in files:
            path = root / entry["path"]
            status = "missing"
            if path.exists():
                verify_file(path, entry)
                status = "verified"
            elif (root / (entry["path"] + ".part")).exists():
                status = "partial_not_complete"
            results.append({"path": entry["path"], "status": status})
        return {**plan, "outcome": "offline_verified" if all(r["status"] == "verified" for r in results) else "offline_incomplete",
                "files": results, "network_requests": 0, "bytes_downloaded_this_run": 0}
    integer(confirmed_drive_free_bytes)
    require(confirmed_drive_free_bytes >= plan["remaining_payload_bytes"] + drive_reserve_bytes,
            "confirm enough current free Drive capacity for all remaining bytes plus reserve")
    if plan["remaining_payload_bytes"]:
        require(free_bytes(root) >= required_spool,
                "host fails conservative largest-file spool gate; use a capacity-sufficient host or a separately implemented direct Drive API worker")
    require(free_bytes(root) >= min(plan["remaining_payload_bytes"], chunk_bytes) + filesystem_reserve_bytes,
            "reported filesystem free space is below the initial range and reserve budget")
    root.mkdir(parents=True, exist_ok=True)
    lock = root / ".merlin_archive.lock"
    require(not lock.is_symlink(), "symlink archive lock is unsupported")
    fd = os.open(lock, os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0), 0o600)
    with os.fdopen(fd, "ab") as lock_stream:
        try:
            fcntl.flock(lock_stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise ArchiveError("another local writer holds the archive, or this filesystem cannot lock it") from None
        # Revalidate after acquiring the local lock. Other Colab hosts are outside
        # this single-writer contract; stop the old runtime before a new one runs.
        plan = preflight(manifest, root, max_total_bytes)
        require(confirmed_drive_free_bytes >= plan["remaining_payload_bytes"] + drive_reserve_bytes,
                "capacity must cover the current remaining payload after locking")
        metadata = root / ".merlin_archive_manifest.json"
        pinned = canonical(manifest)
        if metadata.exists():
            require(file_size(metadata) == len(pinned) and metadata.read_bytes() == pinned,
                    "destination belongs to a different manifest; select a new directory")
        else:
            _atomic_metadata(metadata, pinned)
        opener = open_url or urllib.request.build_opener(PublisherRedirects()).open
        downloaded, requests, results = 0, 0, []
        started = time.monotonic()
        for entry in files:
            final, partial = root / entry["path"], root / (entry["path"] + ".part")
            if final.exists():
                verify_file(final, entry)
                results.append({"path": entry["path"], "status": "verified_existing", "sha256": entry["sha256"]})
                progress(f"Verified existing: {entry['path']}")
                continue
            offset = file_size(partial) or 0
            while offset < entry["size_bytes"] and downloaded < max_new_bytes:
                length = min(chunk_bytes, entry["size_bytes"] - offset, max_new_bytes - downloaded)
                requests += 1
                received = _append_range(entry, partial, offset, offset + length - 1, opener,
                                         free_bytes, filesystem_reserve_bytes)
                offset += received
                downloaded += received
            if offset < entry["size_bytes"]:
                results.append({"path": entry["path"], "status": "partial", "size_bytes": offset})
                break
            verify_file(partial, entry)  # Bounded-memory readback from the mounted destination.
            require(not final.exists(), "final appeared during transfer; stop concurrent writers")
            os.replace(partial, final)
            results.append({"path": entry["path"], "status": "verified_download", "sha256": entry["sha256"]})
            progress(f"Verified and promoted: {entry['path']} ({entry['size_bytes']:,} bytes)")
        complete = len(results) == len(files) and all(r["status"].startswith("verified_") for r in results)
        receipt = {"schema": "merlin-archive-run/1", "model_id": MODEL_ID, "revision": REVISION,
                   "manifest_sha256": hashlib.sha256(pinned).hexdigest(),
                   "outcome": "complete" if complete else "paused_at_byte_budget", "files": results,
                   "bytes_downloaded_this_run": downloaded, "network_requests": requests,
                   "wall_seconds": time.monotonic() - started, "provider_quota_verified": False,
                   "verification_scope": "SHA-256 of mounted-file readback; no remote server checksum queried",
                   "inference_run": False, "publisher_code_executed": False}
        _atomic_metadata(root / ".merlin_archive_receipt.json", canonical(receipt))
        return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("destination", type=Path)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--run", action="store_true", help="explicitly allow network transfer")
    modes.add_argument("--offline", action="store_true", help="rehash existing final files only")
    parser.add_argument("--max-total-bytes", type=int, default=DEFAULT_MAX_BYTES)
    parser.add_argument("--max-new-bytes", type=int, default=DEFAULT_MAX_BYTES)
    parser.add_argument("--confirmed-drive-free-bytes", type=int)
    parser.add_argument("--drive-reserve-bytes", type=int, default=50_000_000_000)
    parser.add_argument("--local-cache-path", type=Path,
                        help="actual local filesystem/cache directory; required for a live CLI run")
    args = parser.parse_args()
    if args.run:
        require(args.local_cache_path is not None, "a live run requires --local-cache-path for the actual host filesystem")
        cache = safe_destination(args.local_cache_path)
        require(cache.is_dir(), "local cache/filesystem directory must already exist")
        def available(path):
            return min(_reported_free(path), shutil.disk_usage(cache).free)
    else:
        available = _reported_free
    require(args.manifest.stat().st_size <= 1_000_000, "manifest exceeds 1MB")
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    result = archive(manifest, args.destination, run=args.run, offline=args.offline,
                     max_total_bytes=args.max_total_bytes, max_new_bytes=args.max_new_bytes,
                     confirmed_drive_free_bytes=args.confirmed_drive_free_bytes,
                     drive_reserve_bytes=args.drive_reserve_bytes, free_bytes=available)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
