"""Synthetic transport tests only: no auth, network, model execution or weights."""
import copy
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from download_archive import ArchiveError, MODEL_ID, REVISION, archive

HERE = Path(__file__).resolve().parent
NAME = "model-00001-of-000048.safetensors"
DATA = b"synthetic-bytes-0123456789"


def manifest(data=DATA):
    return {"schema": "merlin-pinned-model-archive/1", "model_id": MODEL_ID,
            "revision": REVISION, "total_bytes": len(data), "files": [{
                "path": NAME, "size_bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                "url": f"https://huggingface.co/{MODEL_ID}/resolve/{REVISION}/{NAME}"}]}


class Response(io.BytesIO):
    def __init__(self, body, start, end, total, *, status=206, headers=None):
        super().__init__(body)
        self.status = status
        self.headers = {"Content-Range": f"bytes {start}-{end}/{total}",
                        "Content-Length": str(end - start + 1), **(headers or {})}


class FakeTransport:
    def __init__(self, data=DATA, mode="normal"):
        self.data, self.mode, self.requests = data, mode, []

    def __call__(self, request, timeout):
        start, end = map(int, request.get_header("Range")[6:].split("-"))
        self.requests.append((start, end))
        body = self.data[start:end + 1]
        if self.mode == "wrong_range":
            return Response(body, start + 1, end + 1, len(self.data))
        if self.mode == "ignored_range":
            return Response(self.data, 0, len(self.data) - 1, len(self.data), status=200)
        if self.mode == "corrupt":
            body = b"!" * len(body)
        if self.mode == "overlong":
            body += b"x"
        if self.mode == "short":
            body = body[:2]
        if self.mode == "network_exception":
            raise OSError("secret-signed-url?token=do-not-echo")
        return Response(body, start, end, len(self.data))


class DownloaderTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="archive-test-", dir=HERE)
        self.addCleanup(temp.cleanup)
        self.parent = Path(temp.name)
        self.destination = self.parent / "archive"
        self.transport = FakeTransport()

    def run_archive(self, **kwargs):
        options = {"run": True, "max_total_bytes": 1000, "max_new_bytes": 1000,
                   "confirmed_drive_free_bytes": 1000, "drive_reserve_bytes": 20,
                   "filesystem_reserve_bytes": 10, "spool_reserve_bytes": 20, "chunk_bytes": 4,
                   "open_url": self.transport, "free_bytes": lambda path: 1000,
                   "progress": lambda message: None}
        options.update(kwargs)
        return archive(manifest(), self.destination, **options)

    def test_default_dry_run_creates_nothing_and_uses_no_network(self):
        result = archive(manifest(), self.destination, open_url=self.transport)
        self.assertEqual(result["outcome"], "dry_run")
        self.assertEqual(result["provider_drive_quota_bytes"], None)
        self.assertFalse(self.destination.exists())
        self.assertEqual(self.transport.requests, [])

    def test_complete_archive_rehashes_and_skips_verified_files(self):
        first = self.run_archive()
        self.assertEqual(first["outcome"], "complete")
        self.assertEqual((self.destination / NAME).read_bytes(), DATA)
        self.assertFalse((self.destination / (NAME + ".part")).exists())
        count = len(self.transport.requests)
        second = self.run_archive()
        self.assertEqual(second["files"][0]["status"], "verified_existing")
        self.assertEqual(second["bytes_downloaded_this_run"], 0)
        self.assertEqual(len(self.transport.requests), count)

    def test_byte_budget_leaves_exact_partial_and_resumes_at_actual_length(self):
        first = self.run_archive(max_new_bytes=6)
        self.assertEqual(first["outcome"], "paused_at_byte_budget")
        self.assertEqual((self.destination / (NAME + ".part")).read_bytes(), DATA[:6])
        self.assertFalse((self.destination / NAME).exists())
        count = len(self.transport.requests)
        second = self.run_archive()
        self.assertEqual(self.transport.requests[count][0], 6)
        self.assertEqual(second["outcome"], "complete")

    def test_short_network_body_preserves_actual_prefix_for_resume(self):
        self.transport.mode = "short"
        with self.assertRaises(ArchiveError):
            self.run_archive()
        self.assertEqual((self.destination / (NAME + ".part")).read_bytes(), DATA[:2])
        self.transport.mode = "normal"
        self.run_archive()
        self.assertEqual(self.transport.requests[1][0], 2)
        self.assertEqual((self.destination / NAME).read_bytes(), DATA)

    def test_wrong_content_range_does_not_append(self):
        self.transport.mode = "wrong_range"
        with self.assertRaisesRegex(ArchiveError, "Content-Range"):
            self.run_archive()
        self.assertFalse((self.destination / (NAME + ".part")).exists())
        self.assertFalse((self.destination / NAME).exists())

    def test_server_ignoring_a_resumed_range_does_not_overwrite_prefix(self):
        self.run_archive(max_new_bytes=4)
        self.transport.mode = "ignored_range"
        with self.assertRaisesRegex(ArchiveError, "ignored"):
            self.run_archive()
        self.assertEqual((self.destination / (NAME + ".part")).read_bytes(), DATA[:4])

    def test_overlong_body_rolls_back_only_the_unaccepted_range(self):
        self.run_archive(max_new_bytes=4)
        self.transport.mode = "overlong"
        with self.assertRaisesRegex(ArchiveError, "exceeded"):
            self.run_archive()
        self.assertEqual((self.destination / (NAME + ".part")).read_bytes(), DATA[:4])

    def test_corrupt_readback_is_preserved_without_final_promotion(self):
        self.transport.mode = "corrupt"
        with self.assertRaisesRegex(ArchiveError, "SHA-256"):
            self.run_archive()
        self.assertFalse((self.destination / NAME).exists())
        self.assertTrue((self.destination / (NAME + ".part")).exists())

    def test_complete_partial_after_lost_promotion_is_verified_without_download(self):
        self.destination.mkdir()
        (self.destination / (NAME + ".part")).write_bytes(DATA)
        result = self.run_archive(max_new_bytes=0)
        self.assertEqual(result["outcome"], "complete")
        self.assertEqual(self.transport.requests, [])
        self.assertEqual((self.destination / NAME).read_bytes(), DATA)

    def test_offline_verifies_without_network_or_metadata_writes(self):
        self.destination.mkdir()
        (self.destination / NAME).write_bytes(DATA)
        before = sorted(p.name for p in self.destination.iterdir())
        result = archive(manifest(), self.destination, offline=True, open_url=self.transport)
        self.assertEqual(result["outcome"], "offline_verified")
        self.assertEqual(sorted(p.name for p in self.destination.iterdir()), before)
        self.assertEqual(self.transport.requests, [])
        (self.destination / NAME).write_bytes(b"!" * len(DATA))
        with self.assertRaisesRegex(ArchiveError, "SHA-256"):
            archive(manifest(), self.destination, offline=True, open_url=self.transport)

    def test_capacity_and_payload_caps_fail_before_mutation(self):
        for options in ({"confirmed_drive_free_bytes": 1}, {"max_total_bytes": 1},
                        {"free_bytes": lambda path: 0}, {"confirmed_drive_free_bytes": None}):
            with self.subTest(options=options), self.assertRaises(ArchiveError):
                self.run_archive(**options)
            self.assertFalse(self.destination.exists())
        self.assertEqual(self.transport.requests, [])

    def test_spool_gate_rejects_host_that_has_only_enough_space_for_a_range(self):
        with self.assertRaisesRegex(ArchiveError, "spool gate"):
            self.run_archive(free_bytes=lambda path: 40)
        self.assertFalse(self.destination.exists())
        self.assertEqual(self.transport.requests, [])

    def test_invalid_paths_source_hashes_and_units_are_rejected(self):
        for key, value in [("path", "../escape"), ("url", "http://127.0.0.1/private"),
                           ("sha256", "bad"), ("size_bytes", True), ("path", "inference.py")]:
            bad = copy.deepcopy(manifest())
            bad["files"][0][key] = value
            with self.subTest(key=key), self.assertRaises(ArchiveError):
                archive(bad, self.destination)
        self.assertFalse(self.destination.exists())

    def test_oversized_partial_or_symlink_is_not_followed(self):
        self.destination.mkdir()
        partial = self.destination / (NAME + ".part")
        partial.write_bytes(DATA + b"x")
        with self.assertRaises(ArchiveError):
            self.run_archive()
        partial.unlink()
        outside = self.parent / "outside"
        outside.write_bytes(DATA)
        partial.symlink_to(outside)
        with self.assertRaises(ArchiveError):
            self.run_archive()
        self.assertEqual(outside.read_bytes(), DATA)
        self.assertEqual(self.transport.requests, [])

    def test_transport_error_does_not_echo_signed_url(self):
        self.transport.mode = "network_exception"
        with self.assertRaises(ArchiveError) as caught:
            self.run_archive()
        self.assertNotIn("secret", str(caught.exception))
        self.assertNotIn("token", str(caught.exception))


if __name__ == "__main__":
    unittest.main(verbosity=2)
