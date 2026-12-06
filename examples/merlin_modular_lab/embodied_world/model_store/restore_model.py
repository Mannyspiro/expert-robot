#!/usr/bin/env python3
"""Restore merlin-model-parts/1; no inference or network.
SPDX-License-Identifier: MIT
"""
import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile

CHUNK_BYTES = 1024 * 1024
MAX_MANIFEST_BYTES = 1024 * 1024
SHA256 = re.compile(r"[0-9a-f]{64}\Z")
FILENAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,199}\Z")
RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)),
            *(f"LPT{i}" for i in range(1, 10))}


class RestoreError(ValueError):
    pass


def _filename(value):
    if (not isinstance(value, str) or not FILENAME.fullmatch(value)
            or value.endswith(".") or value.split(".")[0].upper() in RESERVED):
        raise RestoreError("Unsafe filename")
    return value


def _integer(value, name):
    if type(value) is not int or not 0 < value <= (1 << 63) - 1:
        raise RestoreError(f"Invalid positive integer: {name}")
    return value


def _hash(value):
    if not isinstance(value, str) or not SHA256.fullmatch(value):
        raise RestoreError("Invalid lowercase SHA-256")
    return value


def _unique_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise RestoreError(f"Duplicate JSON key: {key}")
        value[key] = item
    return value


@contextlib.contextmanager
def _regular_read(path):
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode):
        raise RestoreError(f"Not a regular file: {path.name}")
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    try:
        current = os.fstat(fd)
        if (not stat.S_ISREG(current.st_mode)
                or (before.st_dev, before.st_ino) != (current.st_dev, current.st_ino)):
            raise RestoreError(f"File changed: {path.name}")
        with os.fdopen(fd, "rb") as stream:
            fd = None
            yield stream, current
    finally:
        if fd is not None:
            os.close(fd)


def load_manifest(path):
    with _regular_read(path) as (stream, _):
        raw = stream.read(MAX_MANIFEST_BYTES + 1)
    if len(raw) > MAX_MANIFEST_BYTES:
        raise RestoreError("Manifest exceeds 1 MiB")
    try:
        manifest = json.loads(raw, object_pairs_hook=_unique_object)
    except (UnicodeError, json.JSONDecodeError) as error:
        raise RestoreError(f"Invalid manifest JSON: {error}") from error
    required = {"schema", "artifact_name", "total_size_bytes", "sha256", "part_bytes", "parts"}
    optional = {"model_id", "revision", "source_url", "license", "weights_executed", "purpose"}
    if (not isinstance(manifest, dict) or not required <= manifest.keys()
            or manifest.keys() - required - optional):
        raise RestoreError("Invalid manifest fields")
    if manifest["schema"] != "merlin-model-parts/1":
        raise RestoreError("Unsupported manifest schema")
    name = _filename(manifest["artifact_name"])
    total = _integer(manifest["total_size_bytes"], "total_size_bytes")
    part_bytes = _integer(manifest["part_bytes"], "part_bytes")
    _hash(manifest["sha256"])
    parts = manifest["parts"]
    if (not isinstance(parts, list) or not 1 <= len(parts) <= 9999
            or len(parts) != (total + part_bytes - 1) // part_bytes):
        raise RestoreError("Part count/size mismatch")
    seen = set()
    for index, part in enumerate(parts, 1):
        if not isinstance(part, dict) or set(part) != {"name", "size_bytes", "sha256"}:
            raise RestoreError("Invalid part fields")
        part_name = _filename(part["name"])
        if part_name in seen:
            raise RestoreError(f"Duplicate part filename: {part_name}")
        seen.add(part_name)
        if part_name != f"{name}.part{index:04d}":
            raise RestoreError("Parts must follow .part0001 order")
        expected = min(part_bytes, total - (index - 1) * part_bytes)
        if _integer(part["size_bytes"], "part size") != expected:
            raise RestoreError(f"Part size schedule mismatch: {part_name}")
        _hash(part["sha256"])
    return manifest


def _verify_file(path, size, digest):
    count, actual = 0, hashlib.sha256()
    with _regular_read(path) as (stream, info):
        if info.st_size != size:
            raise RestoreError(f"Size mismatch: {path.name}")
        while block := stream.read(CHUNK_BYTES):
            count += len(block)
            if count > size:
                raise RestoreError(f"File grew while reading: {path.name}")
            actual.update(block)
    if count != size or actual.hexdigest() != digest:
        raise RestoreError(f"SHA-256 or size mismatch: {path.name}")


def _existing(path, manifest):
    try:
        path.lstat()
    except FileNotFoundError:
        return False
    try:
        _verify_file(path, manifest["total_size_bytes"], manifest["sha256"])
    except (OSError, RestoreError) as error:
        raise RestoreError(f"Refusing existing output: {path.name}") from error
    return True


def _sync_directory(directory):
    if os.name == "posix":
        fd = os.open(directory, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


@contextlib.contextmanager
def _restore_lock(directory, name):
    path = directory / f".{name}.restore.lock"
    fd = os.open(path, os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode) or path.is_symlink():
            raise RestoreError("Unsafe restore lock file")
        if os.name == "posix":
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        elif os.name == "nt":
            import msvcrt
            if os.fstat(fd).st_size == 0:
                os.write(fd, b"\0")
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        else:
            raise RestoreError("Unsupported lock platform")
        yield
    finally:
        os.close(fd)


def restore(manifest_path, output_dir=None):
    manifest_path = Path(manifest_path).absolute()
    manifest = load_manifest(manifest_path)
    directory = Path(output_dir).absolute() if output_dir else manifest_path.parent
    if not directory.is_dir():
        raise RestoreError("Output directory must exist")
    target = directory / manifest["artifact_name"]
    result = {"schema": "merlin-model-restore/1", "output": str(target),
              "size_bytes": manifest["total_size_bytes"], "sha256": manifest["sha256"],
              "weights_executed": False}
    with _restore_lock(directory, manifest["artifact_name"]):
        if _existing(target, manifest):
            return {**result, "status": "already_verified", "parts_verified": 0}
        temporary = None
        published_identity = None
        try:
            fd, temporary_name = tempfile.mkstemp(prefix=f".{target.name}.", suffix=".partial", dir=directory)
            temporary = Path(temporary_name)
            total, whole_hash = 0, hashlib.sha256()
            with os.fdopen(fd, "wb") as output:
                for part in manifest["parts"]:
                    path = manifest_path.parent / part["name"]
                    count, part_hash = 0, hashlib.sha256()
                    with _regular_read(path) as (source, info):
                        if info.st_size != part["size_bytes"]:
                            raise RestoreError(f"Part size mismatch: {part['name']}")
                        while block := source.read(CHUNK_BYTES):
                            count += len(block)
                            if count > part["size_bytes"]:
                                raise RestoreError(f"Part grew while reading: {part['name']}")
                            part_hash.update(block)
                            whole_hash.update(block)
                            output.write(block)
                    if count != part["size_bytes"] or part_hash.hexdigest() != part["sha256"]:
                        raise RestoreError(f"Part SHA-256 or size mismatch: {part['name']}")
                    total += count
                if total != manifest["total_size_bytes"] or whole_hash.hexdigest() != manifest["sha256"]:
                    raise RestoreError("Assembled size or SHA-256 mismatch")
                output.flush()
                os.fsync(output.fileno())
                info = os.fstat(output.fileno())
                published_identity = (info.st_dev, info.st_ino)
            if _existing(target, manifest):
                return {**result, "status": "already_verified", "parts_verified": len(manifest["parts"])}
            os.replace(temporary, target)
            temporary = None
            _sync_directory(directory)
            _verify_file(target, total, manifest["sha256"])
            return {**result, "status": "restored", "parts_verified": len(manifest["parts"])}
        except BaseException:
            if temporary is None and published_identity is not None:
                try:
                    info = target.lstat()
                    if (info.st_dev, info.st_ino) == published_identity:
                        target.unlink()
                        _sync_directory(directory)
                except FileNotFoundError:
                    pass
            raise
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", nargs="?", default="model-parts.json")
    parser.add_argument("--output-dir", help="Existing destination directory")
    args = parser.parse_args()
    try:
        print(json.dumps(restore(args.manifest, args.output_dir), sort_keys=True))
    except (OSError, RestoreError) as error:
        print(f"Restore failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
