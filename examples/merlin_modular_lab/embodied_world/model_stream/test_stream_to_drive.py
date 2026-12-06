import copy
import hashlib
import io
import unittest
from unittest.mock import patch
from stream_to_drive import Runner, StreamError, MODEL, REVISION, RESERVE, CHUNK

PARENT = "synthetic_folder_123"
SESSION = "https://www.googleapis.com/upload/drive/v3/files/f1?upload_id=SECRET_SESSION"


class Response:
    def __init__(self, status=200, data=None, headers=None, raw=b""):
        self.status_code, self.data, self.headers = status, data, headers or {}
        self.raw = io.BytesIO(raw)
    def json(self):
        return copy.deepcopy(self.data)
    def close(self):
        pass


def manifest(data):
    return {"schema": "merlin-pinned-model-archive/1", "model_id": MODEL, "revision": REVISION,
            "publisher_code_included": False, "publisher_code_executed": False,
            "total_bytes": len(data), "files": [{"path": "LICENSE", "kind": "document", "size_bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(), "url": f"https://huggingface.co/{MODEL}/resolve/{REVISION}/LICENSE"}]}


class Source:
    def __init__(self, data, mode=None):
        self.data, self.mode, self.requests = data, mode, []
    def get(self, url, **kwargs):
        self.requests.append(kwargs)
        start, end = map(int, kwargs["headers"]["Range"].split("=")[1].split("-"))
        body = self.data[start:end + 1]
        headers = {"Content-Range": f"bytes {start}-{end}/{len(self.data)}", "Content-Length": str(len(body))}
        if self.mode == "range":
            headers["Content-Range"] = "bytes 0-99/999"
        if self.mode == "short":
            body = body[:-1]
        if self.mode == "huge":
            body += b"x"
        if self.mode == "encoded":
            headers["Content-Encoding"] = "gzip"
        if self.mode == "length":
            headers["Content-Length"] = str(CHUNK + 100)
        if self.mode == "whole_wrong_hash":
            body = bytes([body[0] ^ 1]) + body[1:]
        return Response(200 if self.mode in ("ignored", "whole_wrong_hash") else 206, headers=headers, raw=body)


class Drive:
    def __init__(self, mode=None):
        self.mode, self.files, self.content, self.calls = mode, {}, b"", []
        self.puts, self.starts, self.renames = 0, 0, 0
    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        assert kwargs["allow_redirects"] is False
        if url.endswith("/about"):
            quota = {"limit": str(RESERVE + (1 if self.mode == "full" else 10**12)), "usage": "0"}
            if self.mode == "unknown_quota":
                del quota["limit"]
            return Response(data={"storageQuota": quota, "maxUploadSize": str(10**12)})
        if url.endswith("/files/" + PARENT):
            return Response(data={"id": PARENT, "mimeType": "application/vnd.google-apps.folder", "trashed": False,
                                  "capabilities": {"canAddChildren": True}})
        if url.endswith("/files") and method == "GET":
            q = kwargs["params"]["q"]
            assert PARENT in q and "merlinManifest" in q and REVISION in q
            return Response(data={"files": list(self.files.values()), "incompleteSearch": self.mode == "incomplete"})
        if url.endswith("/files") and method == "POST":
            value = {**kwargs["json"], "id": "f1", "trashed": False, "size": "0"}
            self.files["f1"] = value
            return Response(200, value)
        if "/upload/" in url and method == "PATCH":
            self.starts += 1
            self.content = b""
            self.total = int(kwargs["headers"]["X-Upload-Content-Length"])
            return Response(headers={"Location": "https://evil.invalid/session" if self.mode == "origin" else SESSION})
        if method == "PUT":
            if kwargs["headers"]["Content-Length"] == "0":
                if self.mode == "expired_once":
                    self.mode = None
                    return Response(404)
                return Response(200 if len(self.content) == self.total else 308,
                                headers={"Range": f"bytes=0-{len(self.content)-1}"} if self.content else {})
            self.puts += 1
            start = int(kwargs["headers"]["Content-Range"].split()[1].split("-")[0])
            assert start == len(self.content)
            body = bytes(kwargs["data"])
            if self.mode == "partial" and self.puts == 1:
                body = body[:3]
            self.content += body
            if len(self.content) == self.total:
                self.files["f1"]["size"] = str(self.total)
                self.files["f1"]["sha256Checksum"] = hashlib.sha256(self.content).hexdigest()
                if self.mode == "hash":
                    self.files["f1"]["sha256Checksum"] = "0" * 64
                if self.mode == "missing_hash":
                    del self.files["f1"]["sha256Checksum"]
            if self.mode == "lost_ack" and self.puts == 1:
                raise RuntimeError("secret: " + SESSION)
            if self.mode == "bad_ack":
                return Response(308, headers={"Range": "bytes=5-9"})
            if self.mode == "overshoot":
                return Response(308, headers={"Range": "bytes=0-999999999"})
            return Response(200 if len(self.content) == self.total else 308,
                            headers={"Range": f"bytes=0-{len(self.content)-1}"})
        if url.endswith("/files/f1") and method == "GET":
            return Response(data=self.files["f1"])
        if url.endswith("/files/f1") and method == "PATCH":
            self.renames += 1
            self.files["f1"].update(kwargs["json"])
            if self.mode == "rename_ack":
                self.mode = None
                raise RuntimeError("secret rename details")
            return Response(data=self.files["f1"])
        raise AssertionError((method, url))


class Tests(unittest.TestCase):
    def setUp(self):
        # These pre-existing tiny fixtures test transfer protocol only. Real guard
        # integration is exercised independently in test_policy_integration.py.
        self.admission = patch.object(Runner, "admit_live", return_value={"protocol_test_only": True})
        self.admission.start()
        self.addCleanup(self.admission.stop)

    def runner(self, mode=None, source_mode=None, data=b"public synthetic fixture"):
        drive, source = Drive(mode), Source(data, source_mode)
        return Runner(manifest(data), PARENT, drive=drive, source=source), drive, source

    def test_default_is_zero_network_dry_run(self):
        runner, drive, source = self.runner()
        self.assertTrue(runner.run()["dry_run"])
        self.assertEqual(drive.calls, [])
        self.assertEqual(source.requests, [])

    def test_original_name_only_after_provider_hash_and_idempotent_skip(self):
        runner, drive, source = self.runner()
        self.assertEqual(runner.run(live=True)["verified_files"][0]["status"], "verified_published")
        self.assertEqual(drive.files["f1"]["name"], "LICENSE")
        requests = len(source.requests)
        self.assertEqual(runner.run(live=True)["verified_files"][0]["status"], "verified_existing")
        self.assertEqual(len(source.requests), requests)
        self.assertEqual(drive.renames, 1)

    def test_partial_acknowledgement_uses_exact_server_offset(self):
        runner, drive, source = self.runner("partial", data=b"x" * 600000)
        with patch("stream_to_drive.CHUNK", 262144):
            runner.run(live=True)
        self.assertEqual(source.requests[1]["headers"]["Range"], "bytes=3-262146")
        self.assertEqual(len(drive.content), 600000)

    def test_lost_ack_probes_and_does_not_expose_session(self):
        runner, drive, _ = self.runner("lost_ack")
        result = runner.run(live=True)
        self.assertNotIn("SECRET_SESSION", str(result))
        self.assertEqual(drive.puts, 1)

    def test_missing_or_bad_provider_hash_leaves_partial(self):
        for mode in ("hash", "missing_hash"):
            runner, drive, _ = self.runner(mode)
            with self.assertRaises(StreamError):
                runner.run(live=True)
            self.assertEqual(drive.renames, 0)
            self.assertEqual(drive.files["f1"]["name"], "LICENSE.merlin-partial")

    def test_malformed_range_short_huge_or_encoded_source_is_rejected(self):
        for mode in ("range", "short", "huge", "encoded", "length", "whole_wrong_hash"):
            runner, drive, _ = self.runner(source_mode=mode)
            with self.assertRaises(StreamError):
                runner.run(live=True)
            self.assertEqual(drive.puts, 0)
            self.assertEqual(drive.renames, 0)

    def test_small_whole_file_200_requires_hash_but_partial_200_is_rejected(self):
        runner, drive, _ = self.runner(source_mode="ignored")
        runner.run(live=True)
        self.assertEqual(drive.files["f1"]["name"], "LICENSE")
        runner, drive, _ = self.runner(source_mode="ignored", data=b"x" * 600000)
        with patch("stream_to_drive.CHUNK", 262144):
            with self.assertRaises(StreamError):
                runner.run(live=True)
        self.assertEqual(drive.puts, 0)

    def test_bad_acknowledgements_are_rejected(self):
        for mode in ("bad_ack", "overshoot"):
            runner, drive, _ = self.runner(mode)
            with self.assertRaises(StreamError):
                runner.run(live=True)
            self.assertEqual(drive.renames, 0)

    def test_unknown_and_insufficient_quota_block_before_writes(self):
        for mode in ("unknown_quota", "full"):
            runner, drive, _ = self.runner(mode)
            with self.assertRaises(StreamError):
                runner.run(live=True)
            self.assertTrue(all(method == "GET" for method, _, _ in drive.calls))
            self.assertTrue(drive.calls[0][1].endswith("/about"))

    def test_incomplete_inventory_blocks_all_writes(self):
        runner, drive, _ = self.runner("incomplete")
        with self.assertRaises(StreamError):
            runner.run(live=True)
        self.assertTrue(all(method == "GET" for method, _, _ in drive.calls))

    def test_partial_after_lost_kernel_restarts_same_file_id(self):
        runner, drive, source = self.runner(source_mode="short")
        with self.assertRaises(StreamError):
            runner.run(live=True)
        source.mode = None
        other = Runner(runner.manifest, PARENT, drive=drive, source=source)
        other.run(live=True)
        self.assertEqual(list(drive.files), ["f1"])
        self.assertEqual(drive.starts, 2)

    def test_rename_ack_loss_recovers_as_verified_complete(self):
        runner, drive, source = self.runner("rename_ack")
        with self.assertRaises(StreamError) as error:
            runner.run(live=True)
        self.assertNotIn("secret", str(error.exception).lower())
        count = len(source.requests)
        runner.run(live=True)
        self.assertEqual(len(source.requests), count)

    def test_expired_session_restarts_partial_in_same_runner(self):
        runner, drive, source = self.runner(source_mode="short")
        with self.assertRaises(StreamError):
            runner.run(live=True)
        source.mode, drive.mode = None, "expired_once"
        runner.run(live=True)
        self.assertEqual(drive.starts, 2)
        self.assertEqual(list(drive.files), ["f1"])

    def test_foreign_parent_duplicate_or_final_mismatch_is_not_overwritten(self):
        for mode in ("parent", "duplicate", "checksum"):
            runner, drive, _ = self.runner()
            runner.run(live=True)
            if mode == "parent":
                drive.files["f1"]["parents"] = ["someone_else"]
            elif mode == "duplicate":
                drive.files["f2"] = {**drive.files["f1"], "id": "f2"}
            else:
                drive.files["f1"]["sha256Checksum"] = "0" * 64
            with self.assertRaises(StreamError):
                runner.run(live=True)
            self.assertEqual(drive.renames, 1)

    def test_untrusted_session_origin_and_unpinned_manifest_fail(self):
        runner, drive, _ = self.runner("origin")
        with self.assertRaises(StreamError):
            runner.run(live=True)
        self.assertEqual(drive.puts, 0)
        for change in ({"revision": "main"}, {"total_bytes": 2}, {"publisher_code_included": True}):
            with self.assertRaises(StreamError):
                Runner({**manifest(b"hello"), **change}, PARENT)

    def test_one_payload_buffer_never_exceeds_eight_mib(self):
        runner, drive, source = self.runner(data=b"x" * (CHUNK + 13))
        runner.run(live=True)
        lengths = [int(kwargs["headers"]["Content-Length"]) for method, _, kwargs in drive.calls
                   if method == "PUT" and kwargs["headers"]["Content-Length"] != "0"]
        self.assertEqual(lengths, [CHUNK, 13])


if __name__ == "__main__":
    unittest.main(verbosity=2)
