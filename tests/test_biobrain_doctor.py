"""Offline diagnostics tests; no host or network access."""
import importlib.util
import json
from pathlib import Path
import unittest

_PATH = Path(__file__).resolve().parents[1] / "scripts" / "merlin_biobrain_doctor.py"
_SPEC = importlib.util.spec_from_file_location("biobrain_doctor", _PATH)
doctor = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(doctor)


class DoctorTests(unittest.TestCase):
    def test_missing_core_and_working_text_route_are_separate(self):
        result = doctor.summarize_status({"ready": True, "plugin_text_chat": True,
                 "model": {"configured": True, "reachable": True},
                 "core_runtime": {"available": False, "healthy": False}})
        self.assertEqual(result["core_category"], "core_binary_unavailable_at_startup")
        self.assertTrue(result["studio_ready"])
        self.assertTrue(result["text_chat_available"])
        self.assertFalse(result["live_inference_tested"])
        self.assertFalse(result["current_binary_filesystem_checked"])

    def test_no_raw_tokens_paths_endpoints_or_error_messages_leave_projection(self):
        marker = "SYNTHETIC_SECRET_MARKER"
        result = doctor.summarize_status({"ready": True, "session_token": marker,
            "workspace": "/private/" + marker,
            "model": {"endpoint": "http://127.0.0.1/" + marker, "model_id": marker},
            "core_runtime": {"available": True, "healthy": False, "error": "Permission denied " + marker}})
        self.assertNotIn(marker, json.dumps(result))
        self.assertEqual(result["core_category"], "core_execution_permission_error")

    def test_missing_detail_and_non_boolean_values_do_not_invent_health(self):
        result = doctor.summarize_status({"studio_ready": "true", "core_protocol_healthy": False})
        self.assertEqual(result["core_category"], "core_detail_not_exposed")
        self.assertIsNone(result["studio_ready"])
        self.assertIsNone(result["core_available_at_startup"])

    def test_loopback_request_is_get_only_and_fixed_path(self):
        seen = []
        class Response:
            status = 200
            def read(self, maximum):
                seen.append(("read_bound", maximum))
                return b'{"ready":true,"core_runtime":{"available":false,"healthy":false}}'
        class Connection:
            def __init__(self, host, port, timeout):
                seen.append(("connect", host, port, timeout))
            def request(self, method, path, headers):
                seen.append(("request", method, path, headers))
            def getresponse(self):
                return Response()
            def close(self):
                seen.append(("closed",))
        result = doctor.read_status(18771, connection_factory=Connection)
        self.assertEqual(seen[0], ("connect", "127.0.0.1", 18771, 5))
        self.assertEqual(seen[1][1:3], ("GET", "/api/status"))
        self.assertEqual(seen[2], ("read_bound", doctor.MAX_STATUS_BYTES + 1))
        self.assertEqual(seen[-1], ("closed",))
        self.assertTrue(result["studio_ready"])

    def test_redirect_or_http_error_is_not_followed_or_body_read(self):
        class Response:
            status = 302
            def read(self, maximum):
                raise AssertionError("body must not be read")
        class Connection:
            def __init__(self, *args, **kwargs): pass
            def request(self, *args, **kwargs): pass
            def getresponse(self): return Response()
            def close(self): pass
        with self.assertRaisesRegex(doctor.DiagnosticError, "http_error"):
            doctor.read_status(18771, connection_factory=Connection)

    def test_invalid_port_rejected_before_connection(self):
        for port in (True, -1, 0, 65536, "18771"):
            with self.subTest(port=port), self.assertRaises(doctor.DiagnosticError):
                doctor.read_status(port, connection_factory=lambda *a, **k: self.fail("unexpected connection"))


if __name__ == "__main__":
    unittest.main()
