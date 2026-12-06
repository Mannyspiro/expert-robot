"""Protocol qualification with synthetic bytes and an injectable fake provider."""
import hashlib
import io
import json
from pathlib import Path
import re
import sqlite3
import tempfile
import unittest
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

from merlin.drive_archive import (
    API, QUANTUM, DriveArchive, DriveArchiveError, DriveProtocolError,
    DriveQuota, DriveQuotaError, DriveResponse, DriveRetryableError,
    UrllibDriveTransport,
)


def reply(status, data=None, headers=None):
    return DriveResponse(status, headers or {}, b"" if data is None else json.dumps(data).encode())


class FakeDrive:
    """A bounded, literal fake of the exercised Drive HTTP contract; no sockets."""
    def __init__(self):
        self.about = {"storageQuota": {"limit": str(10 * QUANTUM), "usage": "0"},
                      "maxUploadSize": str(10 * QUANTUM)}
        self.calls = []
        self.files = {}
        self.sessions = {}
        self.next_id = 0
        self.interrupt_bytes = None
        self.bad_ack = None
        self.corrupt_readback = False
        self.bad_range = False
        self.location = None
        self.lose_final_reply = False
        self.expire_status = False

    def request(self, method, url, *, headers, body, max_response_bytes):
        parsed = urlsplit(url)
        query = parse_qs(parsed.query)
        # Test records deliberately omit authorization and session URLs.
        self.calls.append((method, parsed.path, dict(headers), len(body)))
        if method == "GET" and parsed.path.endswith("/about"):
            return reply(200, self.about)
        if method == "GET" and parsed.path.endswith("/generateIds"):
            self.next_id += 1
            return reply(200, {"ids": [f"synthetic_file_{self.next_id}"]})
        if method == "POST":
            metadata = json.loads(body)
            file_id = metadata["id"]
            if file_id in self.files:
                return reply(409)
            session_id = file_id
            self.sessions[session_id] = {"data": b"", "id": file_id,
                                         "total": int(headers["X-Upload-Content-Length"])}
            location = self.location or (
                "https://www.googleapis.com/upload/drive/v3/files?uploadType=resumable&upload_id=" + session_id
            )
            return reply(200, headers={"Location": location})
        if method == "PUT":
            session = self.sessions[query["upload_id"][0]]
            if not body:
                if self.expire_status:
                    self.expire_status = False
                    return reply(404)
                if session["id"] in self.files:
                    return reply(200, {"id": session["id"], "size": str(len(session["data"]))})
                ack = f"bytes=0-{len(session['data'])-1}" if session["data"] else None
                return reply(308, headers={"Range": ack} if ack else {})
            match = re.fullmatch(r"bytes ([0-9]+)-([0-9]+)/([0-9]+)", headers["Content-Range"])
            start, end, total = map(int, match.groups())
            assert start == len(session["data"]), "client skipped or repeated acknowledged bytes"
            assert end - start + 1 == len(body)
            assert total == session["total"]
            if self.interrupt_bytes is not None:
                session["data"] += body[:self.interrupt_bytes]
                self.interrupt_bytes = None
                raise OSError("synthetic network interruption with provider details that must be suppressed")
            session["data"] += body
            if self.bad_ack is not None:
                return reply(308, headers={"Range": self.bad_ack})
            if len(session["data"]) == total:
                self.files[session["id"]] = session["data"]
                if self.lose_final_reply:
                    self.lose_final_reply = False
                    raise OSError("synthetic lost final completion")
                return reply(201, {"id": session["id"], "size": str(total)})
            return reply(308, headers={"Range": f"bytes=0-{len(session['data'])-1}"})
        if method == "GET" and "/files/" in parsed.path:
            file_id = parsed.path.rsplit("/", 1)[1]
            if file_id not in self.files:
                return reply(404)
            data = self.files[file_id]
            if query.get("alt") != ["media"]:
                return reply(200, {"id": file_id, "size": str(len(data))})
            start, end = map(int, re.fullmatch(r"bytes=([0-9]+)-([0-9]+)", headers["Range"]).groups())
            part = data[start:end + 1]
            if self.corrupt_readback:
                part = bytes([part[0] ^ 1]) + part[1:]
            content_range = f"bytes {start}-{end}/{len(data)}"
            if self.bad_range:
                content_range = f"bytes {start + 1}-{end + 1}/{len(data)}"
            return DriveResponse(206, {"Content-Range": content_range}, part)
        raise AssertionError("unexpected fake request")


class DriveArchiveTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.fake = FakeDrive()
        self.archive = DriveArchive(self.fake, self.root / "private-state",
                                    storage_budget_bytes=8 * QUANTUM)
        self.path = self.root / "synthetic-pack.bin"
        self.data = bytes(range(256)) * (QUANTUM // 256) + b"synthetic-tail"
        self.path.write_bytes(self.data)

    def upload(self, **kwargs):
        return self.archive.upload_pack(self.path, folder_id="synthetic_folder", **kwargs)

    def ledger_row(self):
        with sqlite3.connect(self.root / "private-state" / "drive-transfers.sqlite3") as db:
            db.row_factory = sqlite3.Row
            return dict(db.execute("SELECT * FROM transfers").fetchone())

    def test_complete_readback_receipt_and_idempotent_replay(self):
        receipt = self.upload()
        self.assertEqual(receipt["sha256"], hashlib.sha256(self.data).hexdigest())
        self.assertEqual(receipt["size_bytes"], len(self.data))
        self.assertFalse(receipt["production_qualified"])
        self.assertNotIn("session", json.dumps(receipt))
        self.assertEqual(self.fake.files[receipt["file_id"]], self.data)
        self.assertIsNone(self.ledger_row()["session_url"])
        calls = len(self.fake.calls)
        self.assertEqual(self.upload(), receipt)
        self.assertEqual(len(self.fake.calls), calls)
        self.assertEqual((self.root / "private-state").stat().st_mode & 0o777, 0o700)
        self.assertEqual((self.root / "private-state" / "drive-transfers.sqlite3").stat().st_mode & 0o777, 0o600)

    def test_interrupted_partial_chunk_resumes_at_provider_acknowledgement(self):
        self.fake.interrupt_bytes = 43000
        with self.assertRaises(DriveRetryableError) as context:
            self.upload()
        self.assertNotIn("provider details", str(context.exception))
        pending = self.ledger_row()
        self.assertEqual(pending["acknowledged"], 0)
        self.assertEqual(pending["sent_until"], QUANTUM)
        self.assertTrue(pending["session_url"])
        # New adapter instance models process restart; same private state resumes.
        self.archive = DriveArchive(self.fake, self.root / "private-state", storage_budget_bytes=8 * QUANTUM)
        receipt = self.upload()
        self.assertEqual(self.fake.files[receipt["file_id"]], self.data)
        chunks = [headers["Content-Range"] for method, _, headers, size in self.fake.calls
                  if method == "PUT" and size]
        self.assertEqual(chunks[1], f"bytes 43000-{len(self.data)-1}/{len(self.data)}")
        self.assertEqual(self.fake.next_id, 1)

    def test_lost_completion_then_expired_session_recovers_by_reserved_file_id(self):
        self.fake.lose_final_reply = True
        with self.assertRaises(DriveRetryableError):
            self.upload()
        self.fake.expire_status = True
        receipt = self.upload()
        self.assertEqual(self.fake.files[receipt["file_id"]], self.data)
        self.assertEqual(self.fake.next_id, 1)
        self.assertEqual(sum(method == "POST" for method, *_ in self.fake.calls), 1)

    def test_expired_incomplete_session_restarts_same_reserved_file_id(self):
        self.fake.interrupt_bytes = 100
        with self.assertRaises(DriveRetryableError):
            self.upload()
        self.fake.expire_status = True
        receipt = self.upload()
        self.assertEqual(self.fake.files[receipt["file_id"]], self.data)
        self.assertEqual(self.fake.next_id, 1)
        self.assertEqual(sum(method == "POST" for method, *_ in self.fake.calls), 2)

    def test_acknowledgement_cannot_skip_unsent_bytes(self):
        self.fake.bad_ack = f"bytes=0-{len(self.data)-1}"
        with self.assertRaisesRegex(DriveProtocolError, "acknowledgement"):
            self.upload()
        self.assertIsNone(self.ledger_row()["receipt_json"])

    def test_acknowledgement_must_be_contiguous_from_zero(self):
        self.fake.bad_ack = "bytes=100-200"
        with self.assertRaisesRegex(DriveProtocolError, "acknowledgement"):
            self.upload()

    def test_corrupted_complete_readback_never_returns_success_receipt(self):
        self.fake.corrupt_readback = True
        with self.assertRaisesRegex(DriveProtocolError, "SHA-256 mismatch"):
            self.upload()
        self.assertIsNone(self.ledger_row()["receipt_json"])
        self.fake.corrupt_readback = False
        receipt = self.upload()
        self.assertEqual(receipt["sha256"], hashlib.sha256(self.data).hexdigest())

    def test_provider_range_must_match_exact_request(self):
        self.fake.bad_range = True
        with self.assertRaisesRegex(DriveProtocolError, "range readback"):
            self.upload()

    def test_provider_quota_and_local_budget_are_distinct(self):
        self.fake.about["storageQuota"] = {"limit": "1000", "usage": "100"}
        with self.assertRaisesRegex(DriveQuotaError, "provider free"):
            self.upload()
        self.assertFalse(self.fake.sessions)
        self.fake.about["storageQuota"] = {"limit": str(10 * QUANTUM), "usage": "0"}
        self.archive.storage_budget_bytes = 10
        with self.assertRaisesRegex(DriveQuotaError, "local storage budget"):
            self.upload()
        self.assertFalse(self.fake.sessions)

    def test_provider_reserve_and_maximum_upload_are_enforced(self):
        self.archive.reserve_bytes = 10 * QUANTUM
        with self.assertRaises(DriveQuotaError):
            self.upload()
        self.archive.reserve_bytes = 0
        self.fake.about["maxUploadSize"] = "10"
        with self.assertRaises(DriveQuotaError):
            self.upload()

    def test_quota_missing_limit_is_unknown_not_assumed_four_tb(self):
        quota = DriveQuota.from_about({"storageQuota": {"usage": "700"}})
        self.assertIsNone(quota.limit_bytes)
        self.assertIsNone(quota.available_bytes)
        for bad in ({}, {"storageQuota": {}}, {"storageQuota": {"usage": "-1"}},
                    {"storageQuota": {"usage": 100}}, {"storageQuota": {"usage": True}}):
            with self.subTest(bad=bad), self.assertRaises(DriveProtocolError):
                DriveQuota.from_about(bad)

    def test_pending_pack_reserves_local_budget(self):
        self.fake.interrupt_bytes = 1
        with self.assertRaises(DriveRetryableError):
            self.upload()
        self.archive.storage_budget_bytes = len(self.data) + 2
        second = self.root / "another.bin"
        second.write_bytes(b"other synthetic contents")
        with self.assertRaises(DriveQuotaError):
            self.archive.upload_pack(second, folder_id="synthetic_folder")

    def test_restart_cannot_resume_pending_upload_above_current_lower_budget(self):
        self.fake.interrupt_bytes = 1
        with self.assertRaises(DriveRetryableError):
            self.upload()
        call_count = len(self.fake.calls)
        self.archive = DriveArchive(self.fake, self.root / "private-state", storage_budget_bytes=1)
        with self.assertRaisesRegex(DriveQuotaError, "current explicit local storage budget"):
            self.upload()
        self.assertEqual(len(self.fake.calls), call_count)
        self.assertIsNone(self.ledger_row()["receipt_json"])
        # Restoring a sufficient cap resumes the same reservation successfully.
        self.archive = DriveArchive(self.fake, self.root / "private-state", storage_budget_bytes=8 * QUANTUM)
        self.assertEqual(self.upload()["size_bytes"], len(self.data))

    def test_wrong_classification_cannot_start_content_operation(self):
        for classification in ("business", "private", "public", "production", "Synthetic", None):
            with self.subTest(classification=classification), self.assertRaises(PermissionError):
                self.upload(classification=classification)
            with self.subTest(classification=classification), self.assertRaises(PermissionError):
                self.archive.download_range("synthetic", 0, 0, total_bytes=1, classification=classification)
        self.assertFalse(self.fake.calls)

    def test_untrusted_resumable_origin_is_never_followed(self):
        self.fake.location = "https://untrusted.example/upload?secret=not-a-real-token"
        with self.assertRaisesRegex(DriveProtocolError, "origin") as context:
            self.upload()
        self.assertNotIn("not-a-real-token", str(context.exception))
        self.assertFalse(any(method == "PUT" for method, *_ in self.fake.calls))

    def test_source_path_and_pack_bounds(self):
        self.path.write_bytes(b"")
        with self.assertRaises(ValueError):
            self.upload()
        self.path.write_bytes(self.data)
        self.archive.max_pack_bytes = 10
        with self.assertRaises(ValueError):
            self.upload()
        link = self.root / "link.bin"
        link.symlink_to(self.path)
        with self.assertRaises(ValueError):
            self.archive.upload_pack(link, folder_id="synthetic_folder")
        with self.assertRaises(ValueError):
            self.archive.upload_pack(self.root / ".." / "outside.bin", folder_id="synthetic_folder")
        self.assertFalse(self.fake.calls)

    def test_invalid_ranges_and_identifiers_fail_before_transport(self):
        for start, end, total in ((-1, 0, 1), (1, 0, 2), (0, 2, 2),
                                  (0, QUANTUM, QUANTUM + 1), (True, 1, 2), (0, 0, 0)):
            with self.subTest(values=(start, end, total)), self.assertRaises(ValueError):
                self.archive.download_range("synthetic", start, end, total_bytes=total)
        with self.assertRaises(ValueError):
            self.archive.download_range("../outside", 0, 0, total_bytes=1)
        self.assertFalse(self.fake.calls)

    def test_range_digest_covers_exact_slice(self):
        self.fake.files["synthetic"] = b"abcdef"
        self.assertEqual(self.archive.download_range("synthetic", 1, 3, total_bytes=6,
                         expected_sha256=hashlib.sha256(b"bcd").hexdigest()), b"bcd")
        with self.assertRaises(DriveProtocolError):
            self.archive.download_range("synthetic", 1, 3, total_bytes=6, expected_sha256="0" * 64)

    def test_transport_rejects_unapproved_origin_before_accessing_credentials(self):
        calls = []
        transport = UrllibDriveTransport(lambda: calls.append("called") or "synthetic-token")
        for url in ("http://www.googleapis.com/drive/v3/about", "https://example.org/drive/v3/about",
                    "https://www.googleapis.com:444/drive/v3/about", "https://www.googleapis.com.evil.test/drive/v3/about"):
            with self.subTest(url=url), self.assertRaises(DriveProtocolError):
                transport.request("GET", url, headers={}, body=b"", max_response_bytes=100)
        self.assertEqual(calls, [])

    def test_response_repr_does_not_expose_location_or_bytes(self):
        response = DriveResponse(308, {"Location": "synthetic-session-secret"}, b"synthetic-content")
        self.assertEqual(repr(response), "DriveResponse(status=308)")

    def test_transport_does_not_retry_or_follow_a_redirect_response(self):
        class RedirectOpener:
            calls = 0

            def open(self, request, timeout):
                self.calls += 1
                raise HTTPError(request.full_url, 302, "redirect", {
                    "Location": "https://untrusted.example/collect"
                }, io.BytesIO(b""))

        transport = UrllibDriveTransport(lambda: "synthetic-token")
        opener = RedirectOpener()
        transport._opener = opener
        response = transport.request("GET", API + "/about", headers={}, body=b"", max_response_bytes=100)
        self.assertEqual(response.status, 302)
        self.assertEqual(opener.calls, 1)

    def test_token_provider_failure_is_sanitized_without_network(self):
        def broken_provider():
            raise RuntimeError("synthetic-secret-must-not-appear")

        transport = UrllibDriveTransport(broken_provider)
        with self.assertRaises(DriveRetryableError) as context:
            transport.request("GET", API + "/about", headers={}, body=b"", max_response_bytes=100)
        self.assertNotIn("synthetic-secret", str(context.exception))

    def test_external_token_provider_cannot_bypass_sanitization_with_adapter_error_class(self):
        for exception_class in (DriveArchiveError, DriveProtocolError, DriveRetryableError):
            def broken_provider():
                raise exception_class("synthetic-secret-must-not-appear")
            transport = UrllibDriveTransport(broken_provider)
            with self.subTest(exception_class=exception_class), self.assertRaises(DriveRetryableError) as context:
                transport.request("GET", API + "/about", headers={}, body=b"", max_response_bytes=100)
            self.assertNotIn("synthetic-secret", str(context.exception))
            self.assertTrue(context.exception.__suppress_context__)


if __name__ == "__main__":
    unittest.main()
