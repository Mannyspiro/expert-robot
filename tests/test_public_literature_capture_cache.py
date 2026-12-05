"""Offline regressions for evidence capture and the summary cache.

Run: PYTHONPATH=python python3 -B -m unittest discover -s tests \
    -p test_public_literature_capture_cache.py
"""
import hashlib
import json
import unittest
from unittest.mock import patch

from merlin import public_literature as literature


class CaptureCacheTests(unittest.TestCase):
    def setUp(self):
        self.cache = {}
        self.calls = []
        for name, value in (("_CACHE", self.cache), ("_NEXT_ALLOWED", {})):
            replacement = patch.object(literature, name, value)
            replacement.start()
            self.addCleanup(replacement.stop)
        replacement = patch.object(literature, "_crossref", self.provider)
        replacement.start()
        self.addCleanup(replacement.stop)
        self.client = literature.PublicLiteratureSearch(
            clock=lambda: 100.0, sleeper=lambda _: None,
        )

    def provider(self, query, limit, opener, timeout):
        self.calls.append(query)
        raw = json.dumps({"query": query, "limit": limit}).encode()
        return [{"source_id": query, "title": "synthetic"}], raw

    def assert_evidence(self, result, evidence):
        self.assertEqual(
            result["source_response_sha256"],
            {source: hashlib.sha256(raw).hexdigest()
             for source, raw in evidence.items()},
        )
        self.assertEqual(result["claim_verification"], "NOT_VERIFIED")

    def test_captured_jobs_do_not_accumulate_summary_entries(self):
        for index in range(100):
            query = "synthetic " + str(index)
            evidence = {}
            result = self.client.search(
                query, source="crossref", limit=1,
                capture=evidence.__setitem__,
            )
            self.assertEqual(result["cache"], "MISS")
            self.assertEqual(result["results"], [
                {"source_id": query, "title": "synthetic"},
            ])
            self.assertEqual(json.loads(evidence["crossref"]),
                             {"query": query, "limit": 1})
            self.assert_evidence(result, evidence)
        self.assertEqual(len(self.calls), 100)
        self.assertEqual(self.cache, {})

    def test_plain_search_still_uses_summary_cache(self):
        first = self.client.search("direct synthetic", source="crossref", limit=1)
        second = self.client.search("direct synthetic", source="crossref", limit=1)
        self.assertEqual((first["cache"], second["cache"]), ("MISS", "HIT"))
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(len(self.cache), 1)

    def test_falsey_capture_bypasses_but_does_not_replace_cached_summary(self):
        self.client.search("direct synthetic", source="crossref", limit=1)
        key = ("crossref", "direct synthetic", 1)
        cached = self.cache[key]

        class FalseyCapture:
            def __init__(self):
                self.evidence = {}

            def __bool__(self):
                return False

            def __call__(self, source, raw):
                self.evidence[source] = raw

        capture = FalseyCapture()
        result = self.client.search(
            "direct synthetic", source="crossref", limit=1, capture=capture,
        )
        self.assertEqual(result["cache"], "MISS")
        self.assertEqual(len(self.calls), 2)
        self.assertIs(self.cache[key], cached)
        self.assert_evidence(result, capture.evidence)

    def test_failed_capture_preserves_error_without_caching(self):
        with patch.object(literature, "_crossref",
                          side_effect=RuntimeError("synthetic provider failure")):
            result = self.client.search(
                "failed synthetic", source="crossref", limit=1,
                capture=lambda *_: None,
            )
        self.assertEqual(result["errors"], [
            {"source": "crossref", "error_class": "RuntimeError"},
        ])
        self.assertEqual(result["source_response_sha256"], {})
        self.assertEqual(result["results"], [])
        self.assertEqual(self.cache, {})


if __name__ == "__main__":
    unittest.main()
