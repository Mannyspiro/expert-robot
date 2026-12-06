import unittest
from pathlib import Path
from policy import POLICY, PolicyDenied, validate_model


class Tests(unittest.TestCase):
    def request(self, model=None, **changes):
        m = model or POLICY["models"][0]
        values = dict(identity=m["id"], revision=m["revision"], license_hash=m["license_sha256"],
                      license_spdx=m["license_spdx"], operation="archive", estimated_bytes=m["archive_bytes"],
                      manifest_bytes=(Path(__file__).parent / m["archive_manifest"]).read_bytes(),
                      estimated_external_usd=0, external_budget_usd=0)
        values.update(changes)
        return validate_model(**values)

    def test_exact_three_approved_archives(self):
        for m in POLICY["models"]:
            self.assertTrue(self.request(m)["allowed"])

    def test_mismatched_pins_and_bytes(self):
        for changes in ({"identity": "custom/model"}, {"revision": "main"}, {"license_hash": "0"*64},
                        {"license_spdx": "Custom"}, {"estimated_bytes": True}, {"estimated_bytes": 1},
                        {"manifest_bytes": b"{}"}):
            with self.assertRaises(PolicyDenied): self.request(**changes)

    def test_paid_unknown_nonfinite_and_boolean_costs_denied(self):
        for value in (None, 1, -1, True, False, float("nan"), float("inf")):
            for key in ("estimated_external_usd", "external_budget_usd"):
                with self.assertRaises(PolicyDenied): self.request(**{key: value})

    def test_inference_and_apis_cannot_self_qualify(self):
        for operation in ("inference", "api", "paid_compute", "execute"):
            with self.assertRaises(PolicyDenied): self.request(operation=operation)
        with self.assertRaises(TypeError): self.request(host_qualified=True)


if __name__ == "__main__": unittest.main()
