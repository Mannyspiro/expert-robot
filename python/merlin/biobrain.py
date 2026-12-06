"""Bounded, synthetic-only memory qualification for Merlin.

Biological names are software metaphors, not biological simulations. Film rolls
use established exact deduplication and independent zlib frames; summaries are
explicitly lossy. This module has no Titan provider or live Drive integration.
It must not handle private/business content. A caller's synthetic label is not
an encryption or authorization receipt.
"""
from __future__ import annotations

from collections import OrderedDict
from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import random
import stat
import struct
from typing import Any, Iterable
import zlib

try:
    import fcntl
except ImportError:
    fcntl = None

from .artifact_ref import ArtifactRef
from .project_registry import MerlinRegistry

MAGIC = b"MBRAIN1\n"
MAX_EPISODES = 1024
MAX_FRAME_BYTES = 4 * 1024 * 1024
MAX_PACK_BYTES = 24 * 1024 * 1024
MAX_INDEX_BYTES = 2 * 1024 * 1024
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,95}\Z")
_SHA = re.compile(r"[0-9a-f]{64}\Z")
_TERMS = re.compile(r"\w+", re.UNICODE)


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _json(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def _integer(value: Any, low: int, high: int) -> bool:
    return type(value) is int and low <= value <= high


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate manifest key")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise ValueError("nonfinite JSON constant")


@dataclass(frozen=True)
class SyntheticEpisode:
    """An explicitly synthetic fixture. This class does not classify content."""

    episode_id: str
    payload: bytes
    tags: tuple[str, ...] = ()
    summary: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.episode_id, str) or not _ID.fullmatch(self.episode_id):
            raise ValueError("episode_id must be a bounded safe identifier")
        if not isinstance(self.payload, bytes) or len(self.payload) > MAX_FRAME_BYTES:
            raise ValueError("payload must be bytes of at most 4 MiB")
        if (not isinstance(self.tags, tuple) or len(self.tags) > 16
                or any(not isinstance(tag, str) or not tag or len(tag) > 80
                       for tag in self.tags)):
            raise ValueError("tags must be a bounded tuple of nonempty strings")
        if self.summary is not None and (
                not isinstance(self.summary, str) or len(self.summary) > 2000):
            raise ValueError("summary must be absent or at most 2000 characters")


def build_film_roll(episodes: Iterable[SyntheticEpisode]) -> bytes:
    """Encode one bounded roll, preserving order and duplicate episode payloads.

    Every unique payload is stored once. Independent frames have no dependency
    chain. Raw encoding is selected when zlib would expand a payload. All exact
    payload bytes can be recovered; the optional summaries are never substituted.
    """
    records: list[dict[str, Any]] = []
    frames: list[dict[str, Any]] = []
    encoded: list[bytes] = []
    seen_ids: set[str] = set()
    known: set[str] = set()
    offset = 0
    logical_bytes = 0
    for episode in episodes:
        if not isinstance(episode, SyntheticEpisode):
            raise TypeError("only SyntheticEpisode fixtures are supported")
        if len(records) >= MAX_EPISODES:
            raise ValueError("roll episode limit exceeded")
        if episode.episode_id in seen_ids:
            raise ValueError("duplicate episode identifier")
        logical_bytes += len(episode.payload)
        if logical_bytes > MAX_PACK_BYTES:
            raise ValueError("roll logical input limit exceeded")
        seen_ids.add(episode.episode_id)
        digest = _digest(episode.payload)
        if digest not in known:
            compressed = zlib.compress(episode.payload, level=6)
            use_zlib = len(compressed) < len(episode.payload)
            frame = compressed if use_zlib else episode.payload
            frames.append({"sha256": digest, "raw_bytes": len(episode.payload),
                           "stored_sha256": _digest(frame), "stored_bytes": len(frame),
                           "offset": offset, "codec": "zlib" if use_zlib else "raw"})
            encoded.append(frame)
            known.add(digest)
            offset += len(frame)
            if offset > MAX_PACK_BYTES:
                raise ValueError("roll payload limit exceeded")
        records.append({"episode_id": episode.episode_id, "sha256": digest,
                        "tags": list(episode.tags), "summary": episode.summary,
                        "summary_kind": "lossy_derived" if episode.summary is not None else "absent"})
    manifest = {"schema": "merlin-film-roll/1", "content_class": "synthetic",
                "frames": frames, "episodes": records}
    header = _json(manifest)
    if len(header) > MAX_INDEX_BYTES:
        raise ValueError("roll index limit exceeded")
    result = MAGIC + struct.pack(">I", len(header)) + header + b"".join(encoded)
    if len(result) > MAX_PACK_BYTES:
        raise ValueError("complete roll limit exceeded")
    return result


class FilmRoll:
    """Read verified indexed frames from a local immutable artifact.

    Opening streams the entire pack once to compare its externally supplied
    expected SHA-256. Subsequent retrieval reads only the requested stored frame
    and checks its encoded and decoded hashes. Hashes detect corruption; they
    neither authenticate an untrusted publisher nor replace encryption.
    """

    def __init__(self, path: str | Path, *, expected_sha256: str):
        self.path = Path(path)
        if not isinstance(expected_sha256, str) or not _SHA.fullmatch(expected_sha256):
            raise ValueError("an expected pack SHA-256 is required")
        self.expected_sha256 = expected_sha256
        self.full_verification_bytes = 0
        self.frame_read_bytes = 0
        size = self.path.stat().st_size
        if not len(MAGIC) + 4 <= size <= MAX_PACK_BYTES:
            raise ValueError("invalid or oversized film roll")
        digest = hashlib.sha256()
        with self.path.open("rb") as stream:
            while block := stream.read(256 * 1024):
                self.full_verification_bytes += len(block)
                digest.update(block)
        if digest.hexdigest() != expected_sha256:
            raise ValueError("film roll digest mismatch")
        with self.path.open("rb") as stream:
            if stream.read(len(MAGIC)) != MAGIC:
                raise ValueError("unsupported film roll magic")
            header_bytes = struct.unpack(">I", stream.read(4))[0]
            if not 1 <= header_bytes <= MAX_INDEX_BYTES or header_bytes > size - len(MAGIC) - 4:
                raise ValueError("invalid film roll index size")
            header = stream.read(header_bytes)
        try:
            manifest = json.loads(header, object_pairs_hook=_unique_object,
                                  parse_constant=_reject_constant)
        except (UnicodeError, ValueError, TypeError) as exc:
            raise ValueError("invalid film roll index") from exc
        self.payload_start = len(MAGIC) + 4 + header_bytes
        self.total_bytes = size
        self.manifest = manifest
        self._validate(size - self.payload_start)

    def _validate(self, payload_size: int) -> None:
        manifest = self.manifest
        if (not isinstance(manifest, dict)
                or set(manifest) != {"schema", "content_class", "frames", "episodes"}
                or manifest["schema"] != "merlin-film-roll/1"
                or manifest["content_class"] != "synthetic"):
            raise ValueError("unsupported film roll manifest")
        frames, records = manifest["frames"], manifest["episodes"]
        if (not isinstance(frames, list) or len(frames) > MAX_EPISODES
                or not isinstance(records, list) or len(records) > MAX_EPISODES):
            raise ValueError("invalid frame or episode table")
        self.frames: dict[str, dict[str, Any]] = {}
        next_offset = 0
        for frame in frames:
            if (not isinstance(frame, dict) or set(frame) != {
                    "sha256", "stored_sha256", "raw_bytes", "stored_bytes", "offset", "codec"}
                    or not isinstance(frame["sha256"], str) or not _SHA.fullmatch(frame["sha256"])
                    or not isinstance(frame["stored_sha256"], str) or not _SHA.fullmatch(frame["stored_sha256"])
                    or frame["sha256"] in self.frames
                    or not _integer(frame["raw_bytes"], 0, MAX_FRAME_BYTES)
                    or not _integer(frame["stored_bytes"], 0, MAX_FRAME_BYTES)
                    or not _integer(frame["offset"], 0, MAX_PACK_BYTES)
                    or frame["offset"] != next_offset
                    or frame["codec"] not in {"raw", "zlib"}
                    or (frame["codec"] == "raw" and frame["raw_bytes"] != frame["stored_bytes"])):
                raise ValueError("invalid or overlapping frame entry")
            next_offset += frame["stored_bytes"]
            if next_offset > payload_size:
                raise ValueError("frame exceeds pack bounds")
            self.frames[frame["sha256"]] = frame
        if next_offset != payload_size:
            raise ValueError("unindexed trailing pack bytes")
        self.episodes: OrderedDict[str, dict[str, Any]] = OrderedDict()
        referenced: set[str] = set()
        for record in records:
            if (not isinstance(record, dict) or set(record) != {
                    "episode_id", "sha256", "tags", "summary", "summary_kind"}
                    or not isinstance(record["episode_id"], str) or not _ID.fullmatch(record["episode_id"])
                    or record["episode_id"] in self.episodes
                    or not isinstance(record["sha256"], str) or record["sha256"] not in self.frames
                    or not isinstance(record["tags"], list) or len(record["tags"]) > 16
                    or any(not isinstance(tag, str) or not tag or len(tag) > 80 for tag in record["tags"])
                    or (record["summary"] is not None and (
                        not isinstance(record["summary"], str) or len(record["summary"]) > 2000))
                    or record["summary_kind"] != ("absent" if record["summary"] is None else "lossy_derived")):
                raise ValueError("invalid episode entry")
            self.episodes[record["episode_id"]] = record
            referenced.add(record["sha256"])
        if referenced != set(self.frames):
            raise ValueError("unreferenced frame")

    def retrieve(self, episode_id: str) -> bytes:
        frame = self.frames[self.episodes[episode_id]["sha256"]]
        with self.path.open("rb") as stream:
            stream.seek(self.payload_start + frame["offset"])
            encoded = stream.read(frame["stored_bytes"])
        self.frame_read_bytes += len(encoded)
        if len(encoded) != frame["stored_bytes"] or _digest(encoded) != frame["stored_sha256"]:
            raise ValueError("stored frame integrity mismatch")
        if frame["codec"] == "raw":
            result = encoded
        else:
            decoder = zlib.decompressobj()
            try:
                result = decoder.decompress(encoded, frame["raw_bytes"] + 1)
            except zlib.error as exc:
                raise ValueError("invalid compressed frame") from exc
            if (len(result) > frame["raw_bytes"] or not decoder.eof
                    or decoder.unconsumed_tail or decoder.unused_data):
                raise ValueError("compressed frame size or termination mismatch")
        if len(result) != frame["raw_bytes"] or _digest(result) != frame["sha256"]:
            raise ValueError("decoded frame integrity mismatch")
        return result

    def metrics(self) -> dict[str, Any]:
        return {
            "episodes": len(self.episodes), "unique_payloads": len(self.frames),
            "logical_payload_bytes": sum(self.frames[r["sha256"]]["raw_bytes"] for r in self.episodes.values()),
            "unique_raw_payload_bytes": sum(f["raw_bytes"] for f in self.frames.values()),
            "pack_bytes": self.total_bytes, "index_and_envelope_bytes": self.payload_start,
            "stored_frame_bytes": self.total_bytes - self.payload_start,
            "full_open_verification_bytes": self.full_verification_bytes,
            "random_access_frame_bytes_read": self.frame_read_bytes,
            "delta_depth": 0, "compression": "zlib-6-or-raw, exact-payload deduplication",
        }


class BioBrain:
    """Synthetic software memory with canonical registry artifacts and an LRU.

    Consolidation intentionally retains exact original CAS blobs as well as the
    archive. Archive size reduction is not a claim of lower total local disk use.
    Rolls are the commit marker: an interrupted publication may leave harmless
    original blobs, but does not expose an incomplete new roll. No background
    ingestion, training, remote transfer or model execution occurs. Cooperating
    POSIX writers serialize publication using the canonical registry DB inode.
    """

    def __init__(self, registry: MerlinRegistry, project_id: str = "biobrain-qualification",
                 *, working_set_bytes: int = 256 * 1024, content_class: str = "synthetic"):
        if content_class != "synthetic":
            raise PermissionError("BioBrain supports synthetic qualification only; no protected content route exists")
        if not isinstance(project_id, str) or not _ID.fullmatch(project_id):
            raise ValueError("project_id must be a bounded safe identifier")
        if not _integer(working_set_bytes, 0, MAX_PACK_BYTES):
            raise ValueError("working_set_bytes must be between 0 and 24 MiB")
        self.registry, self.project_id = registry, project_id
        self.working_set_limit = working_set_bytes
        self._cache: OrderedDict[str, bytes] = OrderedDict()
        self._cache_bytes = 0
        self._rolls: list[tuple[ArtifactRef, FilmRoll]] = []
        self._episodes: OrderedDict[str, tuple[FilmRoll, dict[str, Any]]] = OrderedDict()
        try:
            existing = registry.inventory(project_id)
        except KeyError:
            registry.register_project(project_id, "BioBrain synthetic qualification", metadata={"content_class": "synthetic"})
        else:
            if existing["metadata"].get("content_class") != "synthetic":
                raise PermissionError("existing project is not a synthetic qualification project")
        self._reload()

    def _reload(self) -> None:
        paths = self.registry.artifact_paths(self.project_id, prefix="biobrain/rolls/", suffix=".mbr", limit=1024)
        if paths["truncated"]:
            raise ValueError("synthetic roll catalogue exceeds bounded scan")
        rolls, episodes = [], OrderedDict()
        # Roll names define replay order; callers should use monotonic IDs.
        for path in paths["paths"]:
            ref = ArtifactRef.from_mapping(self.registry.artifact_ref(self.project_id, path))
            resolution = self.registry.resolve_artifact_ref(ref.to_dict())
            if resolution["size_bytes"] > MAX_PACK_BYTES:
                raise ValueError("registered film roll is oversized")
            roll = FilmRoll(self.registry.blobs / ref.sha256[:2] / ref.sha256[2:], expected_sha256=ref.sha256)
            for episode_id, record in roll.episodes.items():
                if episode_id in episodes:
                    raise ValueError("episode identifier repeats across rolls")
                episodes[episode_id] = (roll, record)
            rolls.append((ref, roll))
        self._rolls, self._episodes = rolls, episodes

    @contextmanager
    def _publication_lock(self):
        # Match the registry's existing cooperative publication convention. This
        # is not protection against code that bypasses this protocol. Holding an
        # advisory flock does not interfere with SQLite's transactional locks.
        if fcntl is None:
            raise RuntimeError("BioBrain publication requires POSIX file locking")
        descriptor = os.open(self.registry.db_path, os.O_RDONLY
                             | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0))
        try:
            info = os.fstat(descriptor)
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                raise RuntimeError("regular canonical registry database required")
            try:
                fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise RuntimeError("BioBrain publication busy; retry with the current catalogue") from None
            yield
        finally:
            os.close(descriptor)

    def consolidate(self, episodes: Iterable[SyntheticEpisode], roll_id: str) -> dict[str, Any]:
        if not isinstance(roll_id, str) or not _ID.fullmatch(roll_id):
            raise ValueError("roll_id must be a bounded safe identifier")
        entries = []
        for entry in episodes:
            if len(entries) >= MAX_EPISODES:
                raise ValueError("roll episode limit exceeded")
            entries.append(entry)
        pack = build_film_roll(entries)
        path = f"biobrain/rolls/{roll_id}.mbr"
        with self._publication_lock():
            # Another instance may have published since this instance opened.
            # Refresh and check conflicts BEFORE originals or a new roll commit.
            self._reload()
            return self._publish_pack(entries, path, pack)

    def _publish_pack(self, entries: list[SyntheticEpisode], path: str, pack: bytes) -> dict[str, Any]:
        """Called only with the publication lock held and a fresh catalogue."""
        try:
            existing = self.registry.artifact_ref(self.project_id, path)
        except KeyError:
            existing = None
        if existing is not None:
            if existing["sha256"] != _digest(pack):
                raise ValueError("roll IDs are immutable; use a new roll ID")
            self.registry.resolve_artifact_ref(existing)
            for ref, roll in self._rolls:
                if ref.logical_path == path:
                    return {"artifact_ref": ref.to_dict(), "metrics": roll.metrics(), "idempotent": True}
        collisions = set(self._episodes).intersection(e.episode_id for e in entries)
        if collisions:
            raise ValueError("episode identifier already published")
        # Originals first; publishing the complete pack is the visible commit.
        for entry in entries:
            self.registry.put_artifact(self.project_id, f"biobrain/originals/{_digest(entry.payload)}.bin", entry.payload)
        self.registry.put_artifact(self.project_id, path, pack, "application/vnd.merlin.film-roll")
        self._reload()
        ref, roll = next((ref, roll) for ref, roll in self._rolls if ref.logical_path == path)
        return {"artifact_ref": ref.to_dict(), "metrics": roll.metrics(), "idempotent": False}

    def retrieve(self, episode_id: str) -> bytes:
        roll, record = self._episodes[episode_id]
        digest = record["sha256"]
        if digest in self._cache:
            value = self._cache.pop(digest)
            self._cache[digest] = value
            return value
        value = roll.retrieve(episode_id)
        if len(value) <= self.working_set_limit and self.working_set_limit:
            while self._cache and self._cache_bytes + len(value) > self.working_set_limit:
                _, discarded = self._cache.popitem(last=False)
                self._cache_bytes -= len(discarded)
            self._cache[digest] = value
            self._cache_bytes += len(value)
        return value

    def recall(self, query: str, *, limit: int = 5) -> list[dict[str, Any]]:
        """Deterministic lexical ranking over labels/summaries, not semantic AI.

        Results identify derived summaries. Exact evidence requires retrieve().
        No-match returns an empty list instead of invented memories.
        """
        if not isinstance(query, str) or len(query) > 1000 or not _integer(limit, 1, 20):
            raise ValueError("bounded query and limit required")
        terms = set(_TERMS.findall(query.casefold()))
        if not terms:
            return []
        matches = []
        for episode_id, (_, record) in self._episodes.items():
            labels = " ".join([episode_id, *record["tags"], record["summary"] or ""])
            hits = terms & set(_TERMS.findall(labels.casefold()))
            if hits:
                matches.append({"episode_id": episode_id, "matched_terms": sorted(hits),
                                "score": len(hits), "summary": record["summary"],
                                "summary_kind": record["summary_kind"], "sha256": record["sha256"],
                                "exact_payload_loaded": False})
        return sorted(matches, key=lambda row: (-row["score"], row["episode_id"]))[:limit]

    def replay(self) -> Iterable[tuple[str, bytes]]:
        """Replay exact recorded episodes; this is not a physical re-simulation."""
        for episode_id in self._episodes:
            yield episode_id, self.retrieve(episode_id)

    def status(self) -> dict[str, Any]:
        return {"schema": "merlin-biobrain/1", "content_class": "synthetic",
                "production_qualified": False, "titan_route_qualified": False,
                "drive_connected": False, "biological_model": False,
                "episodes": len(self._episodes), "rolls": len(self._rolls),
                "working_set_bytes": self._cache_bytes, "working_set_limit_bytes": self.working_set_limit,
                "working_set_entries": len(self._cache), "roll_replay_order": "lexicographic roll ID, then recorded episode order",
                "artifact_refs": [ref.to_dict() for ref, _ in self._rolls]}


class SparseAssociativeRecall:
    """Optional synthetic sparse-circuit motif, separate from exact storage.

    A bag of hashed terms is expanded through fixed sparse projections, then
    only the strongest activations are retained. Similarity is overlap between
    these signatures. This is a small computational analogy to sparse sensory
    association, not a fly/ant connectome, learned neural model, or semantic LLM.
    Collisions and lost information are expected; lexical recall remains the
    default. The caller must validate every returned original independently.

    Motif references (not replicated connectomes or reported paper results):
    Dasgupta, Stevens & Navlakha, Science 2017, doi:10.1126/science.aam9868;
    Ardin et al., PLOS Computational Biology 2016,
    https://doi.org/10.1371/journal.pcbi.1004683. This small fixed projection
    omits biological dynamics, ant visual inputs and learned valence. It is an
    opt-in algorithmic comparison, with dimensions chosen for a cheap fixture.
    """

    def __init__(self, *, input_bins: int = 64, units: int = 256,
                 fan_in: int = 6, active_units: int = 12, seed: int = 17):
        if (not _integer(input_bins, 8, 1024) or not _integer(units, 16, 4096)
                or not _integer(fan_in, 1, input_bins)
                or not _integer(active_units, 1, units)
                or type(seed) is not int):
            raise ValueError("bounded sparse projection parameters required")
        self.input_bins, self.units, self.active_units = input_bins, units, active_units
        rng = random.Random(seed)
        self._projection = tuple(tuple(rng.sample(range(input_bins), fan_in)) for _ in range(units))
        self._records: dict[str, frozenset[int]] = {}

    def signature(self, text: str) -> frozenset[int]:
        if not isinstance(text, str) or len(text) > 4000:
            raise ValueError("bounded synthetic label text required")
        values = [0] * self.input_bins
        for term in set(_TERMS.findall(text.casefold())):
            bucket = int.from_bytes(hashlib.sha256(term.encode()).digest()[:8], "big") % self.input_bins
            values[bucket] += 1
        scored = [(sum(values[i] for i in inputs), unit)
                  for unit, inputs in enumerate(self._projection)]
        winners = sorted(((score, unit) for score, unit in scored if score > 0),
                         key=lambda value: (-value[0], value[1]))[:self.active_units]
        return frozenset(unit for _, unit in winners)

    def add(self, record_id: str, synthetic_labels: str) -> None:
        if not isinstance(record_id, str) or not _ID.fullmatch(record_id):
            raise ValueError("bounded record identifier required")
        if record_id not in self._records and len(self._records) >= MAX_EPISODES:
            raise ValueError("sparse recall record limit exceeded")
        self._records[record_id] = self.signature(synthetic_labels)

    def recall(self, query: str, *, limit: int = 5) -> list[dict[str, Any]]:
        if not _integer(limit, 1, 20):
            raise ValueError("bounded recall limit required")
        signature = self.signature(query)
        if not signature:
            return []
        results = []
        for record_id, stored in self._records.items():
            overlap = len(signature & stored)
            if overlap:
                results.append({"episode_id": record_id, "overlap_units": overlap,
                                "overlap_fraction": overlap / len(signature),
                                "exact_payload_loaded": False,
                                "method": "fixed_sparse_projection_top_k"})
        return sorted(results, key=lambda value: (-value["overlap_units"], value["episode_id"]))[:limit]
