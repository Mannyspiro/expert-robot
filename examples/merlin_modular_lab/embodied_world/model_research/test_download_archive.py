"""Current retired-route contract; tiny local fixtures, no auth/network/model calls.

The former live-transfer suite remains unchanged in the historical research zip.
"""
import builtins
import contextlib
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

import download_archive as downloader
from download_archive import ArchiveError, LIVE_RETIRED_MESSAGE, MODEL_ID, REVISION, archive

HERE = Path(__file__).resolve().parent
NAME = "model-00001-of-00048.safetensors"
DATA = b"synthetic-bytes-0123456789"


def manifest():
    return {"schema": "merlin-pinned-model-archive/1", "model_id": MODEL_ID,
            "revision": REVISION, "total_bytes": len(DATA), "files": [{
                "path": NAME, "size_bytes": len(DATA), "sha256": hashlib.sha256(DATA).hexdigest(),
                "url": f"https://huggingface.co/{MODEL_ID}/resolve/{REVISION}/{NAME}"}]}


def forbidden(*args, **kwargs):
    raise AssertionError("retired/read-only route reached a forbidden boundary")


class RetiredRouteTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="retired-archive-test-", dir=HERE)
        self.addCleanup(temp.cleanup)
        self.parent = Path(temp.name)
        self.destination = self.parent / "archive"
        self.transport = Mock(side_effect=forbidden)
        for name in ("urlopen", "build_opener"):
            patched = patch.object(downloader.urllib.request, name, self.transport)
            patched.start()
            self.addCleanup(patched.stop)

    def assert_retired(self, operation):
        with self.assertRaises(ArchiveError) as caught:
            operation()
        self.assertEqual(str(caught.exception), LIVE_RETIRED_MESSAGE)
        self.transport.assert_not_called()

    def test_live_api_refuses_before_manifest_destination_or_transport(self):
        with patch.object(downloader, "preflight", side_effect=forbidden), \
             patch.object(downloader, "safe_destination", side_effect=forbidden), \
             patch.object(downloader.os, "open", side_effect=forbidden), \
             patch.object(Path, "mkdir", side_effect=forbidden):
            for offline in (False, True):
                with self.subTest(offline=offline):
                    self.assert_retired(lambda: archive(object(), object(), run=True, offline=offline,
                        confirmed_drive_free_bytes=10**15, open_url=self.transport,
                        free_bytes=forbidden, progress=forbidden))
        self.assertFalse(self.destination.exists())

    def test_live_cli_refuses_before_reading_missing_manifest_or_cache(self):
        args = ["download_archive.py", str(self.parent / "missing.json"), str(self.destination),
                "--run", "--local-cache-path", str(self.parent / "missing-cache"),
                "--confirmed-drive-free-bytes", str(10**15)]
        with patch.object(sys, "argv", args), \
             patch.object(Path, "stat", side_effect=forbidden), \
             patch.object(Path, "read_text", side_effect=forbidden), \
             patch.object(downloader, "safe_destination", side_effect=forbidden), \
             patch.object(downloader.os, "open", side_effect=forbidden):
            self.assert_retired(downloader.main)
        self.assertFalse(self.destination.exists())

    def test_notebook_embeds_retired_source_and_live_cells_refuse_before_auth(self):
        notebook = json.loads((HERE / "Download_DeepSeek_Archive.ipynb").read_text())
        source = (HERE / "download_archive.py").read_text()
        expected = source.split('\nif __name__ == "__main__":\n', 1)[0].rstrip() + "\n"
        self.assertEqual("".join(notebook["cells"][2]["source"]), expected)
        for index in (6, 8):
            code = compile("".join(notebook["cells"][index]["source"]), "<retired-live-cell>", "exec")
            namespace = {"RUN_DOWNLOAD": True, "VERIFY_EXISTING": False,
                         "ArchiveError": ArchiveError, "LIVE_RETIRED_MESSAGE": LIVE_RETIRED_MESSAGE,
                         "preflight": forbidden, "archive": forbidden, "Path": forbidden}
            with self.subTest(cell=index), patch.object(builtins, "__import__", side_effect=forbidden):
                self.assert_retired(lambda: exec(code, namespace))

    def test_notebook_default_runs_only_read_only_planning(self):
        notebook = json.loads((HERE / "Download_DeepSeek_Archive.ipynb").read_text())
        namespace, output = {}, io.StringIO()
        original_import = builtins.__import__
        def no_provider_import(name, *args, **kwargs):
            if name.startswith("google") or name == "requests":
                forbidden()
            return original_import(name, *args, **kwargs)
        with patch.object(builtins, "__import__", side_effect=no_provider_import), \
             patch.object(Path, "mkdir", side_effect=forbidden), contextlib.redirect_stdout(output):
            for index, cell in enumerate(notebook["cells"]):
                if cell["cell_type"] != "code":
                    continue
                exec(compile("".join(cell["source"]), "<retired-notebook-default>", "exec"), namespace)
                if index == 4:
                    namespace["DESTINATION"] = self.destination
        self.assertIs(namespace["RUN_DOWNLOAD"], False)
        self.assertIs(namespace["VERIFY_EXISTING"], False)
        self.assertEqual(namespace["PLAN"]["network_requests"], 0)
        self.assertIsNone(namespace["PLAN"]["provider_drive_quota_bytes"])
        self.assertIn("live route is retired", output.getvalue())
        self.assertFalse(self.destination.exists())
        self.transport.assert_not_called()

    def test_default_plan_creates_nothing_and_does_not_claim_verified_hashes(self):
        with patch.object(Path, "mkdir", side_effect=forbidden):
            result = archive(manifest(), self.destination, open_url=self.transport)
        self.assertEqual(result["outcome"], "dry_run")
        self.assertEqual(result["payload_bytes"], len(DATA))
        self.assertEqual(result["remaining_payload_bytes"], len(DATA))
        self.assertIsNone(result["provider_drive_quota_bytes"])
        self.assertFalse(result["existing_hashes_verified_by_preflight"])
        self.assertFalse(self.destination.exists())
        self.transport.assert_not_called()

    def test_offline_verifies_existing_bytes_and_preserves_corruption(self):
        self.destination.mkdir()
        target = self.destination / NAME
        target.write_bytes(DATA)
        original_open = os.open
        def read_only_open(path, flags, *args, **kwargs):
            self.assertEqual(flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND), 0)
            return original_open(path, flags, *args, **kwargs)
        with patch.object(downloader.os, "open", side_effect=read_only_open), \
             patch.object(downloader.os, "replace", side_effect=forbidden), \
             patch.object(downloader, "_atomic_metadata", side_effect=forbidden):
            result = archive(manifest(), self.destination, offline=True, open_url=self.transport)
        self.assertEqual(result["outcome"], "offline_verified")
        self.assertEqual(result["network_requests"], 0)
        self.assertEqual(result["bytes_downloaded_this_run"], 0)
        self.assertEqual([p.name for p in self.destination.iterdir()], [NAME])
        corrupt = b"!" * len(DATA)
        target.write_bytes(corrupt)
        with self.assertRaisesRegex(ArchiveError, "SHA-256"):
            archive(manifest(), self.destination, offline=True, open_url=self.transport)
        self.assertEqual(target.read_bytes(), corrupt)
        self.assertEqual([p.name for p in self.destination.iterdir()], [NAME])
        self.transport.assert_not_called()

    def test_offline_missing_or_partial_files_are_not_created_or_promoted(self):
        missing = archive(manifest(), self.destination, offline=True, open_url=self.transport)
        self.assertEqual(missing["outcome"], "offline_incomplete")
        self.assertEqual(missing["files"][0]["status"], "missing")
        self.assertFalse(self.destination.exists())
        self.destination.mkdir()
        partial = self.destination / (NAME + ".part")
        partial.write_bytes(DATA[:5])
        with patch.object(downloader.os, "replace", side_effect=forbidden):
            result = archive(manifest(), self.destination, offline=True, open_url=self.transport)
        self.assertEqual(result["files"][0]["status"], "partial_not_complete")
        self.assertEqual(partial.read_bytes(), DATA[:5])
        self.assertFalse((self.destination / NAME).exists())
        self.transport.assert_not_called()

    def test_plan_rejects_invalid_paths_hashes_units_and_payload_budget(self):
        for key, value in [("path", "../escape"), ("url", "http://127.0.0.1/private"),
                           ("sha256", "bad"), ("size_bytes", True), ("path", "inference.py")]:
            bad = copy.deepcopy(manifest())
            bad["files"][0][key] = value
            with self.subTest(key=key), self.assertRaises(ArchiveError):
                archive(bad, self.destination, open_url=self.transport)
        with self.assertRaises(ArchiveError):
            archive(manifest(), self.destination, max_total_bytes=1, open_url=self.transport)
        with self.assertRaises(ArchiveError):
            archive(manifest(), self.destination / ".." / "escape", open_url=self.transport)
        self.assertFalse(self.destination.exists())
        self.transport.assert_not_called()

    def test_plan_and_offline_reject_oversized_partial_and_symlink(self):
        self.destination.mkdir()
        partial = self.destination / (NAME + ".part")
        partial.write_bytes(DATA + b"x")
        with self.assertRaises(ArchiveError):
            archive(manifest(), self.destination, open_url=self.transport)
        partial.unlink()
        outside = self.parent / "outside"
        outside.write_bytes(DATA)
        target = self.destination / NAME
        target.symlink_to(outside)
        with self.assertRaises(ArchiveError):
            archive(manifest(), self.destination, offline=True, open_url=self.transport)
        self.assertEqual(outside.read_bytes(), DATA)
        self.transport.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
