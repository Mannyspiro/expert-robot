"""Tiny synthetic integrity/atomicity tests. SPDX-License-Identifier: MIT."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import restore_model as tool


class RestoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="model-restore-test-")
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.payload = b"public synthetic fixture\x00" + bytes(range(64))
        self.output = self.folder / "fixture.gguf"
        self.manifest = self.folder / "model-parts.json"
        self.data = {
            "schema": "merlin-model-parts/1", "artifact_name": self.output.name,
            "model_id": "synthetic/fixture", "revision": "fixture-1", "license": "MIT",
            "total_size_bytes": len(self.payload),
            "sha256": hashlib.sha256(self.payload).hexdigest(), "part_bytes": 32,
            "parts": [], "weights_executed": False,
        }
        for i, start in enumerate(range(0, len(self.payload), 32), 1):
            content = self.payload[start:start + 32]
            name = f"{self.output.name}.part{i:04d}"
            (self.folder / name).write_bytes(content)
            self.data["parts"].append({"name": name, "size_bytes": len(content),
                                       "sha256": hashlib.sha256(content).hexdigest()})
        self.save_manifest()

    def save_manifest(self):
        self.manifest.write_text(json.dumps(self.data), encoding="utf-8")

    def part(self, index=0):
        return self.folder / self.data["parts"][index]["name"]

    def assert_no_artifact(self):
        self.assertFalse(self.output.exists())
        self.assertEqual(list(self.folder.glob("*.partial")), [])

    def test_success_and_verified_idempotence_even_without_parts(self):
        with patch.object(tool.os, "replace", wraps=os.replace) as replace:
            result = tool.restore(self.manifest)
        self.assertEqual(replace.call_count, 1)
        self.assertEqual(result["status"], "restored")
        self.assertEqual(result["parts_verified"], 3)
        self.assertFalse(result["weights_executed"])
        self.assertEqual(self.output.read_bytes(), self.payload)
        identity = self.output.stat().st_ino, self.output.stat().st_mtime_ns
        for part in self.data["parts"]:
            (self.folder / part["name"]).unlink()
        again = tool.restore(self.manifest)
        self.assertEqual(again["status"], "already_verified")
        self.assertEqual(again["parts_verified"], 0)
        self.assertEqual((self.output.stat().st_ino, self.output.stat().st_mtime_ns), identity)

    def test_same_size_corrupt_part_is_rejected_without_artifact(self):
        content = self.part().read_bytes()
        self.part().write_bytes(bytes([content[0] ^ 1]) + content[1:])
        with self.assertRaisesRegex(tool.RestoreError, "Part SHA-256"):
            tool.restore(self.manifest)
        self.assert_no_artifact()

    def test_missing_part_is_rejected_without_artifact(self):
        self.part(1).unlink()
        with self.assertRaises(FileNotFoundError):
            tool.restore(self.manifest)
        self.assert_no_artifact()

    def test_reordered_manifest_is_rejected_before_publication(self):
        self.data["parts"][0], self.data["parts"][1] = self.data["parts"][1], self.data["parts"][0]
        self.save_manifest()
        with self.assertRaisesRegex(tool.RestoreError, "order"):
            tool.restore(self.manifest)
        self.assert_no_artifact()

    def test_swapped_part_file_bytes_are_rejected(self):
        first, second = self.part().read_bytes(), self.part(1).read_bytes()
        self.part().write_bytes(second)
        self.part(1).write_bytes(first)
        with self.assertRaises(tool.RestoreError):
            tool.restore(self.manifest)
        self.assert_no_artifact()

    def test_duplicate_part_filename_is_rejected(self):
        self.data["parts"][1] = dict(self.data["parts"][0])
        self.save_manifest()
        with self.assertRaisesRegex(tool.RestoreError, "Duplicate"):
            tool.restore(self.manifest)
        self.assert_no_artifact()

    def test_declared_hash_mismatch_is_rejected_at_part_and_total_levels(self):
        original_part_hash = self.data["parts"][0]["sha256"]
        self.data["parts"][0]["sha256"] = "0" * 64
        self.save_manifest()
        with self.assertRaisesRegex(tool.RestoreError, "Part SHA-256"):
            tool.restore(self.manifest)
        self.assert_no_artifact()
        self.data["parts"][0]["sha256"] = original_part_hash
        self.data["sha256"] = "0" * 64
        self.save_manifest()
        with self.assertRaisesRegex(tool.RestoreError, "Assembled"):
            tool.restore(self.manifest)
        self.assert_no_artifact()

    def test_total_and_part_size_schedule_must_be_exact(self):
        original = json.loads(json.dumps(self.data))
        for mutate in [lambda m: m.update(total_size_bytes=len(self.payload) + 1),
                       lambda m: m["parts"][0].update(size_bytes=31),
                       lambda m: m.update(part_bytes=True),
                       lambda m: m.update(total_size_bytes=-1),
                       lambda m: m.update(parts=m["parts"][:-1])]:
            self.data = json.loads(json.dumps(original))
            mutate(self.data)
            self.save_manifest()
            with self.assertRaises(tool.RestoreError):
                tool.restore(self.manifest)
            self.assert_no_artifact()

    def test_truncated_or_extended_part_is_rejected(self):
        original = self.part().read_bytes()
        for content in [original[:-1], original + b"extra"]:
            self.part().write_bytes(content)
            with self.assertRaisesRegex(tool.RestoreError, "Part size"):
                tool.restore(self.manifest)
            self.assert_no_artifact()

    def test_filename_traversal_absolute_paths_and_reserved_names_are_rejected(self):
        original = self.data["artifact_name"]
        for name in ["../escape.gguf", "/tmp/escape.gguf", "sub/model.gguf", "sub\\model.gguf", "..", "CON.gguf", "model."]:
            self.data["artifact_name"] = name
            self.save_manifest()
            with self.assertRaisesRegex(tool.RestoreError, "filename"):
                tool.restore(self.manifest)
        self.data["artifact_name"] = original
        self.data["parts"][0]["name"] = "../escape.part0001"
        self.save_manifest()
        with self.assertRaisesRegex(tool.RestoreError, "filename"):
            tool.restore(self.manifest)
        self.assert_no_artifact()

    def test_directory_and_symlink_parts_are_not_followed(self):
        self.part().unlink()
        self.part().mkdir()
        with self.assertRaisesRegex(tool.RestoreError, "regular"):
            tool.restore(self.manifest)
        self.part().rmdir()
        if hasattr(os, "symlink"):
            try:
                self.part().symlink_to(self.part(1))
            except OSError:
                pass
            else:
                with self.assertRaisesRegex(tool.RestoreError, "regular"):
                    tool.restore(self.manifest)
        self.assert_no_artifact()

    def test_existing_different_output_is_never_overwritten(self):
        for content in [b"different", b"x" * len(self.payload)]:
            self.output.write_bytes(content)
            with self.assertRaisesRegex(tool.RestoreError, "Refusing existing"):
                tool.restore(self.manifest)
            self.assertEqual(self.output.read_bytes(), content)
        self.assertEqual(list(self.folder.glob("*.partial")), [])

    def test_existing_output_directory_is_refused(self):
        self.output.mkdir()
        with self.assertRaisesRegex(tool.RestoreError, "Refusing existing"):
            tool.restore(self.manifest)
        self.assertTrue(self.output.is_dir())

    def test_duplicate_json_keys_and_oversized_manifest_are_rejected(self):
        self.manifest.write_text('{"schema":"merlin-model-parts/1","schema":"other"}')
        with self.assertRaisesRegex(tool.RestoreError, "Duplicate JSON"):
            tool.restore(self.manifest)
        self.manifest.write_bytes(b" " * (tool.MAX_MANIFEST_BYTES + 1))
        with self.assertRaisesRegex(tool.RestoreError, "exceeds"):
            tool.restore(self.manifest)
        self.assert_no_artifact()

    def test_failed_atomic_replace_cleans_temporary_file(self):
        with patch.object(tool.os, "replace", side_effect=OSError("injected replace failure")):
            with self.assertRaisesRegex(OSError, "injected"):
                tool.restore(self.manifest)
        self.assert_no_artifact()

    def test_failed_readback_does_not_leave_a_claimed_output(self):
        with patch.object(tool, "_verify_file", side_effect=tool.RestoreError("injected readback failure")):
            with self.assertRaisesRegex(tool.RestoreError, "readback"):
                tool.restore(self.manifest)
        self.assert_no_artifact()

    def test_reads_are_bounded_and_alternate_output_directory_works(self):
        original = tool._regular_read
        from contextlib import contextmanager
        reads = []
        @contextmanager
        def checked(path):
            with original(path) as (stream, info):
                class Reader:
                    def read(self, count):
                        reads.append((path.name, count))
                        self_test.assertGreater(count, 0)
                        self_test.assertLessEqual(count, tool.CHUNK_BYTES + 1)
                        return stream.read(count)
                yield Reader(), info
        self_test = self
        destination = self.folder / "output"
        destination.mkdir()
        with patch.object(tool, "_regular_read", checked):
            receipt = tool.restore(self.manifest, destination)
        self.assertEqual((destination / self.output.name).read_bytes(), self.payload)
        self.assertFalse(self.output.exists())
        self.assertEqual(receipt["status"], "restored")
        self.assertTrue(reads)

    @unittest.skipUnless(os.name == "posix", "POSIX lock semantics")
    def test_concurrent_restore_is_refused_by_os_lock(self):
        with tool._restore_lock(self.folder, self.output.name):
            with self.assertRaises(OSError):
                tool.restore(self.manifest)
        self.assert_no_artifact()
        self.assertEqual(tool.restore(self.manifest)["status"], "restored")


if __name__ == "__main__":
    unittest.main()
