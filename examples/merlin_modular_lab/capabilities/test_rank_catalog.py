"""Bounded validation tests; no capability activation or external calls."""
import copy
import json
from pathlib import Path
import unittest

from rank_catalog import rank, validate


class CatalogValidationTests(unittest.TestCase):
    def setUp(self):
        self.catalog = json.loads((Path(__file__).parent / "sample_30.json").read_text())

    def test_deterministic_prerequisite_first_ranking(self):
        first = rank(self.catalog, complete=False)
        second = rank(copy.deepcopy(self.catalog), complete=False)
        self.assertEqual(first, second)
        position = {r["id"]: i for i, r in enumerate(first["capabilities"])}
        for row in first["capabilities"]:
            self.assertTrue(all(position[d] < position[row["id"]] for d in row["depends_on"]))
        self.assertEqual(first["validation"]["starter_count"], 12)

    def test_duplicate_semantic_outcome_rejected(self):
        self.catalog["capabilities"][1]["semantic_key"] = self.catalog["capabilities"][0]["semantic_key"]
        with self.assertRaisesRegex(ValueError, "duplicate semantic"):
            validate(self.catalog, complete=False)

    def test_missing_dependency_and_cycle_rejected(self):
        for missing in (True, False):
            fixture = copy.deepcopy(self.catalog)
            for row in fixture["capabilities"]:
                row["activation"]["starter_candidate"] = False
            if missing:
                fixture["capabilities"][0]["depends_on"] = ["absent.cluster.leaf"]
            else:
                a, b = fixture["capabilities"][:2]
                a["depends_on"], b["depends_on"] = [b["id"]], [a["id"]]
            with self.assertRaisesRegex(ValueError, "canonical graph"):
                validate(fixture, complete=False)

    def test_starter_limit_and_dependency_closure_rejected(self):
        fixture = copy.deepcopy(self.catalog)
        for row in fixture["capabilities"]:
            row["activation"]["starter_candidate"] = True
        with self.assertRaisesRegex(ValueError, "at most 12"):
            validate(fixture, complete=False)
        starter = next(r for r in self.catalog["capabilities"] if r["activation"]["starter_candidate"] and r["depends_on"])
        dependency = next(r for r in self.catalog["capabilities"] if r["id"] == starter["depends_on"][0])
        dependency["activation"]["starter_candidate"] = False
        with self.assertRaisesRegex(ValueError, "starter dependencies"):
            validate(self.catalog, complete=False)

    def test_unknown_measurement_cannot_be_presented_as_measured(self):
        self.catalog["capabilities"][0]["resource_estimate"]["measured"] = True
        with self.assertRaisesRegex(ValueError, "unmeasured"):
            validate(self.catalog, complete=False)

    def test_sample_cannot_be_called_complete(self):
        with self.assertRaisesRegex(ValueError, "exactly 1,000"):
            validate(self.catalog, complete=True)

    def test_catalog_cannot_activate_capabilities(self):
        self.catalog["capabilities"][0]["activation"]["enabled_by_catalog"] = True
        with self.assertRaisesRegex(ValueError, "must not activate"):
            validate(self.catalog, complete=False)

    def test_no_false_production_or_measurement_claims(self):
        for target, field, value in (("activation", "production_enabled", True),
                                     ("maturity", "production_qualification", True),
                                     ("resource_estimate", "cost_usd", 0),
                                     ("resource_estimate", "peak_ram_bytes", 1)):
            fixture = copy.deepcopy(self.catalog)
            fixture["capabilities"][0][target][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate(fixture, complete=False)

    def test_complete_catalog_has_exact_group_counts_and_targets(self):
        full = json.loads((Path(__file__).parent / "capability_catalog.source.json").read_text())
        result = validate(full)
        self.assertEqual(result["node_count"], 1000)
        self.assertEqual(len({r["acceptance"]["target"] for r in full["capabilities"]}), 1000)
        first = full["capabilities"][0]
        first["acceptance"]["target"] = full["capabilities"][1]["acceptance"]["target"]
        with self.assertRaisesRegex(ValueError, "duplicate acceptance"):
            validate(full)


if __name__ == "__main__":
    unittest.main()
