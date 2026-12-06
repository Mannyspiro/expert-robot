import hashlib
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import struct
import tempfile
import threading
import unittest
from unittest.mock import patch
import zlib

from merlin.biobrain import BioBrain, FilmRoll, MAGIC, SparseAssociativeRecall, SyntheticEpisode, build_film_roll
from merlin.project_registry import MerlinRegistry


class FilmRollTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "roll.mbr"

    def open_bytes(self, data):
        self.path.write_bytes(data)
        return FilmRoll(self.path, expected_sha256=hashlib.sha256(data).hexdigest())

    def rewrite_header(self, data, change):
        count = struct.unpack(">I", data[len(MAGIC):len(MAGIC) + 4])[0]
        manifest = json.loads(data[len(MAGIC) + 4:len(MAGIC) + 4 + count])
        change(manifest)
        header = json.dumps(manifest, ensure_ascii=False, separators=(",", ":")).encode()
        return MAGIC + struct.pack(">I", len(header)) + header + data[len(MAGIC) + 4 + count:]

    def test_exact_unicode_empty_and_duplicate_payloads(self):
        values = [b"", "Synthetic \u2605 water experiment: \u03b1\u03b2\u03b3".encode(), b"a" * 6000, b"a" * 6000]
        roll = self.open_bytes(build_film_roll([
            SyntheticEpisode(f"e{i}", value, ("synthetic",), "derived summary")
            for i, value in enumerate(values)]))
        self.assertEqual([roll.retrieve(f"e{i}") for i in range(4)], values)
        self.assertEqual(roll.metrics()["unique_payloads"], 3)
        self.assertEqual(roll.metrics()["logical_payload_bytes"], sum(map(len, values)))
        self.assertEqual(roll.metrics()["index_and_envelope_bytes"] + roll.metrics()["stored_frame_bytes"], self.path.stat().st_size)
        self.assertEqual(roll.full_verification_bytes, self.path.stat().st_size)

    def test_empty_roll(self):
        roll = self.open_bytes(build_film_roll([]))
        self.assertEqual(roll.metrics()["episodes"], 0)
        self.assertEqual(roll.metrics()["unique_payloads"], 0)
        with self.assertRaises(KeyError):
            roll.retrieve("missing")

    def test_random_retrieval_reads_only_selected_stored_frame_after_open(self):
        values = [bytes(range(256)) * 20, b"repeated" * 800]
        roll = self.open_bytes(build_film_roll([SyntheticEpisode(f"e{i}", value) for i, value in enumerate(values)]))
        self.assertEqual(roll.frame_read_bytes, 0)
        self.assertEqual(roll.retrieve("e1"), values[1])
        expected = roll.frames[hashlib.sha256(values[1]).hexdigest()]["stored_bytes"]
        self.assertEqual(roll.frame_read_bytes, expected)
        self.assertLess(roll.frame_read_bytes, roll.total_bytes)

    def test_pack_mutation_and_frame_mutation_are_rejected(self):
        data = build_film_roll([SyntheticEpisode("e0", b"compressible" * 200)])
        roll = self.open_bytes(data)
        corrupted = bytearray(data)
        corrupted[-1] ^= 1
        self.path.write_bytes(corrupted)
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            FilmRoll(self.path, expected_sha256=hashlib.sha256(data).hexdigest())
        with self.assertRaisesRegex(ValueError, "stored frame integrity"):
            roll.retrieve("e0")

    def test_bounds_overlap_and_trailing_bytes_rejected_even_with_matching_pack_hash(self):
        data = build_film_roll([SyntheticEpisode("e0", b"hello")])
        variants = [data + b"extra", data[:-1], b"BADMAGIC" + data[8:]]
        variants.append(self.rewrite_header(data, lambda m: m["frames"][0].update(offset=1)))
        variants.append(self.rewrite_header(data, lambda m: m["frames"][0].update(raw_bytes=True)))
        variants.append(self.rewrite_header(data, lambda m: m["episodes"].append(m["episodes"][0])))
        variants.append(self.rewrite_header(data, lambda m: m.update(content_class="business")))
        for variant in variants:
            with self.subTest(length=len(variant)), self.assertRaises(ValueError):
                self.open_bytes(variant)

    def test_malformed_zlib_declared_size_is_bounded_and_rejected(self):
        data = build_film_roll([SyntheticEpisode("e0", b"x" * 50000)])
        data = self.rewrite_header(data, lambda m: m["frames"][0].update(raw_bytes=1))
        roll = self.open_bytes(data)
        with self.assertRaisesRegex(ValueError, "size or termination"):
            roll.retrieve("e0")

    def test_wrong_decoded_digest_is_rejected(self):
        data = build_film_roll([SyntheticEpisode("e0", b"x" * 3000)])
        def change(m):
            m["frames"][0]["sha256"] = "0" * 64
            m["episodes"][0]["sha256"] = "0" * 64
        roll = self.open_bytes(self.rewrite_header(data, change))
        with self.assertRaisesRegex(ValueError, "decoded frame integrity"):
            roll.retrieve("e0")

    def test_raw_negative_control_does_not_expand_payload_layer(self):
        import random
        payload = random.Random(17).randbytes(8192)
        roll = self.open_bytes(build_film_roll([SyntheticEpisode("e0", payload)]))
        self.assertEqual(roll.frames[hashlib.sha256(payload).hexdigest()]["codec"], "raw")
        self.assertEqual(roll.metrics()["stored_frame_bytes"], len(payload))
        self.assertGreater(roll.metrics()["pack_bytes"], len(payload))

    def test_duplicate_identifiers_and_invalid_types_rejected(self):
        with self.assertRaises(ValueError):
            build_film_roll([SyntheticEpisode("same", b"a"), SyntheticEpisode("same", b"b")])
        with self.assertRaises(TypeError):
            build_film_roll([{"episode_id": "e", "payload": b"hello"}])
        for bad_id in ("../escape", "", "a/b"):
            with self.subTest(bad_id=bad_id), self.assertRaises(ValueError):
                SyntheticEpisode(bad_id, b"x")


class BioBrainTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.registry = MerlinRegistry(self.temp.name)
        self.brain = BioBrain(self.registry, working_set_bytes=80)

    def fixtures(self):
        return [SyntheticEpisode("water-1", b"synthetic exact state 1", ("water", "flow"), "A deliberately lossy sketch"),
                SyntheticEpisode("water-2", b"synthetic exact state 1", ("water",), None),
                SyntheticEpisode("heat-1", b"synthetic exact state 2", ("heat",), "temperature trend")]

    def test_consolidation_reopen_exact_replay_and_typed_recall(self):
        fixtures = self.fixtures()
        receipt = self.brain.consolidate(fixtures, "0001")
        self.assertEqual(receipt["metrics"]["unique_payloads"], 2)
        reopened = BioBrain(MerlinRegistry(self.temp.name), working_set_bytes=80)
        self.assertEqual(list(reopened.replay()), [(e.episode_id, e.payload) for e in fixtures])
        matches = reopened.recall("water")
        self.assertEqual([m["episode_id"] for m in matches], ["water-1", "water-2"])
        self.assertEqual(matches[0]["summary_kind"], "lossy_derived")
        self.assertFalse(matches[0]["exact_payload_loaded"])
        self.assertEqual(reopened.retrieve("water-1"), fixtures[0].payload)
        self.assertEqual(reopened.recall("not_present"), [])

    def test_bounded_cache_deduplicates_and_skips_oversized_items(self):
        episodes = [SyntheticEpisode("a", b"a" * 60), SyntheticEpisode("b", b"b" * 60),
                    SyntheticEpisode("a-copy", b"a" * 60), SyntheticEpisode("large", b"z" * 100)]
        self.brain.consolidate(episodes, "0001")
        self.brain.retrieve("a")
        self.brain.retrieve("a-copy")
        self.assertEqual(self.brain.status()["working_set_entries"], 1)
        self.brain.retrieve("b")
        self.brain.retrieve("large")
        self.assertEqual(self.brain.status()["working_set_bytes"], 60)
        self.assertEqual(self.brain.retrieve("a"), b"a" * 60)
        self.assertLessEqual(self.brain.status()["working_set_bytes"], 80)

    def test_no_supported_real_content_route_or_synthetic_relabel_of_existing_project(self):
        with self.assertRaises(PermissionError):
            BioBrain(self.registry, content_class="business")
        with self.assertRaises(PermissionError):
            BioBrain(self.registry, content_class="public")
        self.registry.register_project("real-project", "Existing")
        with self.assertRaises(PermissionError):
            BioBrain(self.registry, project_id="real-project")
        status = self.brain.status()
        self.assertFalse(status["production_qualified"])
        self.assertFalse(status["titan_route_qualified"])
        self.assertFalse(status["drive_connected"])

    def test_roll_is_immutable_and_repeat_is_idempotent(self):
        first = self.brain.consolidate(self.fixtures(), "0001")
        second = self.brain.consolidate(self.fixtures(), "0001")
        self.assertEqual(first["artifact_ref"], second["artifact_ref"])
        self.assertTrue(second["idempotent"])
        with self.assertRaisesRegex(ValueError, "immutable"):
            self.brain.consolidate([SyntheticEpisode("different", b"new")], "0001")
        with self.assertRaisesRegex(ValueError, "already published"):
            self.brain.consolidate(self.fixtures(), "0002")

    def test_interrupted_publication_exposes_no_partial_roll_and_retry_recovers(self):
        original_put = self.registry.put_artifact
        def fail_pack(project, path, content, media_type="application/octet-stream", **kwargs):
            if path.endswith(".mbr"):
                raise OSError("synthetic interrupted publication")
            return original_put(project, path, content, media_type, **kwargs)
        with patch.object(self.registry, "put_artifact", side_effect=fail_pack):
            with self.assertRaises(OSError):
                self.brain.consolidate(self.fixtures(), "0001")
        reopened = BioBrain(self.registry)
        self.assertEqual(reopened.status()["episodes"], 0)
        self.assertEqual(list(reopened.replay()), [])
        reopened.consolidate(self.fixtures(), "0001")
        self.assertEqual(reopened.status()["episodes"], 3)

    def test_originals_are_retained_separately_from_pack(self):
        result = self.brain.consolidate(self.fixtures(), "0001")
        inventory = self.registry.inventory("biobrain-qualification")["artifacts"]
        self.assertEqual(len([a for a in inventory if "/originals/" in a["logical_path"]]), 2)
        self.assertEqual(len([a for a in inventory if "/rolls/" in a["logical_path"]]), 1)
        self.assertGreater(sum(a["size_bytes"] for a in inventory), result["metrics"]["pack_bytes"])

    def test_stale_instance_rejects_duplicate_before_persisting_an_invalid_roll(self):
        stale = BioBrain(self.registry)
        first = [SyntheticEpisode("same-episode", b"synthetic first state")]
        self.brain.consolidate(first, "0001")
        with self.assertRaisesRegex(ValueError, "already published"):
            stale.consolidate([SyntheticEpisode("same-episode", b"synthetic different state")], "0002")
        paths = self.registry.artifact_paths("biobrain-qualification", prefix="biobrain/rolls/")["paths"]
        self.assertEqual(paths, ["biobrain/rolls/0001.mbr"])
        self.assertEqual(list(BioBrain(MerlinRegistry(self.temp.name)).replay()),
                         [("same-episode", b"synthetic first state")])
        self.assertTrue(stale.consolidate(first, "0001")["idempotent"])

    def test_overlapping_writer_cannot_publish_until_catalogue_is_refreshed(self):
        other = BioBrain(self.registry)
        entered, release = threading.Event(), threading.Event()
        put = self.registry.put_artifact

        def held_publication(project, path, content, media_type="application/octet-stream", **kwargs):
            if path.endswith(".mbr"):
                entered.set()
                if not release.wait(timeout=5):
                    raise RuntimeError("synthetic test synchronization timed out")
            return put(project, path, content, media_type, **kwargs)

        with ThreadPoolExecutor(max_workers=1) as workers:
            with patch.object(self.registry, "put_artifact", side_effect=held_publication):
                future = workers.submit(self.brain.consolidate, [SyntheticEpisode("same", b"first")], "0001")
                try:
                    self.assertTrue(entered.wait(timeout=5))
                    with self.assertRaisesRegex(RuntimeError, "publication busy"):
                        other.consolidate([SyntheticEpisode("same", b"second")], "0002")
                finally:
                    release.set()
                future.result(timeout=5)
        with self.assertRaisesRegex(ValueError, "already published"):
            other.consolidate([SyntheticEpisode("same", b"second")], "0002")
        self.assertEqual(list(BioBrain(MerlinRegistry(self.temp.name)).replay()), [("same", b"first")])


class SparseRecallTests(unittest.TestCase):
    def test_sparse_projection_is_repeatable_bounded_and_keeps_exact_data_separate(self):
        left, right = SparseAssociativeRecall(seed=17), SparseAssociativeRecall(seed=17)
        text = "synthetic water flow temperature observation"
        self.assertEqual(left.signature(text), right.signature(text))
        self.assertLessEqual(len(left.signature(text)), 12)
        self.assertEqual(left.signature(""), frozenset())
        left.add("fixture", text)
        result = left.recall(text, limit=1)
        self.assertEqual(result[0]["episode_id"], "fixture")
        self.assertEqual(result[0]["overlap_fraction"], 1)
        self.assertFalse(result[0]["exact_payload_loaded"])

    def test_invalid_projection_dimensions_and_unbounded_labels_fail(self):
        for kwargs in ({"units": True}, {"fan_in": 1000}, {"active_units": 5000}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                SparseAssociativeRecall(**kwargs)
        with self.assertRaises(ValueError):
            SparseAssociativeRecall().signature("x" * 4001)


if __name__ == "__main__":
    unittest.main()
