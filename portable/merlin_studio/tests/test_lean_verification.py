"""Exercise the real Lean kernel through Studio's normal and private chat endpoints."""
from http.client import HTTPConnection
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import time
import unittest

from server import create_server


@unittest.skipUnless(os.environ.get("MERLIN_LEAN_ROOT"), "requires a configured Lean installation")
class LeanVerificationTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        model = self

        class FixtureModel:
            def complete(self, messages, tools, *, timeout):
                model.assertEqual(tools, [])
                model.assertIn("lean-claim", messages[0]["content"])
                return {"role": "assistant", "content":
                        "Addition by zero preserves a natural number.\n\n"
                        "```lean-claim\n∀ n : Nat, n + 0 = n\n```"}

        self.server = create_server(data_dir=self.root, model_factory=lambda _: FixtureModel(),
                                    start_bundled=False)
        worker = Thread(target=self.server.serve_forever, daemon=True)
        worker.start()
        self.addCleanup(worker.join, 2)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.status = self.request("GET", "/api/status")[1]
        self.assertTrue(self.status["lean"]["available"])

    def request(self, method, path, body=None):
        client = HTTPConnection("127.0.0.1", self.server.server_port, timeout=5)
        try:
            headers = {} if body is None else {
                "Content-Type": "application/json", "X-Merlin-Token": self.status["session_token"]}
            client.request(method, path, json.dumps(body) if body is not None else None, headers)
            response = client.getresponse()
            return response.status, json.loads(response.read())
        finally:
            client.close()

    def chat(self, prompt, *, private=True):
        endpoint = "/api/plugin/chat"
        fields = {"message": prompt}
        if not private:
            endpoint = "/api/chat"
            fields["conversation_id"] = self.request("POST", "/api/conversations", {})[1]["conversation"]["id"]
        code, run = self.request("POST", endpoint, fields)
        self.assertEqual(code, 202, run)
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            _, detail = self.request("GET", "/api/runs/" + run["run_id"])
            if detail["run"]["status"] in ("completed", "failed", "cancelled"):
                self.assertEqual(detail["run"]["status"], "completed", detail["run"])
                return next(e["receipt"] for e in detail["run"]["events"] if e["type"] == "lean_verification")
            time.sleep(.08)
        self.fail("Studio did not finish the proof check")

    def test_integer_reply_and_false_equality(self):
        result = self.chat("What is two plus two? Reply with only the number.", private=False)
        self.assertEqual((result["status"], result["value"]), ("proved", "4"))
        result = self.chat("Is 2 + 2 = 3?")
        self.assertEqual(result["status"], "disproved")
        self.assertIn("¬", result["proposition"])

    def test_imported_mathlib_tactic_proves_polynomial(self):
        if not os.environ.get("MERLIN_MATHLIB_PATH"):
            self.skipTest("requires Mathlib cache")
        self.assertTrue(self.status["lean"]["mathlib"])
        result = self.chat("Lean: ∀ a b : Int, (a+b)^2 = a^2 + 2*a*b + b^2")
        self.assertEqual((result["status"], result["library"]), ("proved", "Mathlib"), result)

    def test_incomplete_or_invalid_proposition_is_not_verified(self):
        for statement in ("(by sorry : Prop)", "True\naxiom injected : False"):
            self.assertEqual(self.chat("Lean: " + statement)["status"], "unproved")

    def test_model_formalization_is_checked_in_text_only_chat(self):
        self.server.app.save_settings({"model_url": "http://127.0.0.1:8080/v1/chat/completions"})
        result = self.chat("Prove that adding zero to any natural number preserves it.")
        self.assertEqual(result["status"], "proved", result)
        self.assertEqual(result["proposition"], "∀ n : Nat, n + 0 = n")


if __name__ == "__main__":
    unittest.main()
