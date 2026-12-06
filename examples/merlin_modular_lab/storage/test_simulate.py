# SPDX-License-Identifier: MIT
"""Known answers and concrete invalid-contract risks; no hardware or network."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

import simulate as lab

ROOT = Path(__file__).resolve().parent


class StorageModelTests(unittest.TestCase):
    def setUp(self):
        self.config = lab.load_config(ROOT / "lab.json")

    def run_model(self):
        return {s["id"]: s for s in lab.simulate(self.config)["scenarios"]}

    def test_known_capacity_and_unknown_measurements(self):
        result = lab.simulate(self.config)
        self.assertIsNone(result["actual_measurements"])
        for s in result["scenarios"]:
            self.assertEqual(s["capacity"]["raw_bytes"], 12_000_000_000_000)
            self.assertEqual(s["capacity"]["after_copies_bytes"], 6_000_000_000_000)
            self.assertEqual(s["capacity"]["after_reserve_bytes"], 4_800_000_000_000)
            self.assertIsNone(s["capacity"]["compression_savings_bytes"])
            self.assertIsNone(s["read"]["actual_read_Bps"])
            self.assertIsNone(s["read"]["actual_copy_seconds"])

    def test_known_shared_link_bounds_and_minimum_times(self):
        results = self.run_model()
        expected = {"direct_usb5": (625_000_000, 437_500_000),
                    "node_1g": (125_000_000, 112_500_000),
                    "node_2p5g": (312_500_000, 281_250_000),
                    "node_10g": (625_000_000, 437_500_000)}
        for name, (raw, payload) in expected.items():
            read = results[name]["read"]
            self.assertEqual(read["raw_link_only_ceiling_Bps"], raw)
            self.assertEqual(read["assumption_based_payload_bound_Bps"], payload)
            self.assertAlmostEqual(read["assumption_based_optimistic_minimum_copy_seconds"],
                                   4e12 / payload)
        self.assertEqual(results["node_10g"]["read"]["payload_min_cut"], ["link:hub_to_node"])
        self.assertEqual(results["node_1g"]["read"]["payload_min_cut"], ["link:node_to_network"])

    def test_efficiency_is_a_link_rate_not_compounded_per_hop(self):
        self.config["link_profiles"]["usb5"]["assumed_payload_efficiency"] = .5
        read = self.run_model()["direct_usb5"]["read"]
        self.assertEqual(read["assumption_based_payload_bound_Bps"], 312_500_000)
        self.assertEqual(read["raw_link_only_ceiling_Bps"], 625_000_000)

    def test_client_payload_limit_can_be_the_bottleneck(self):
        self.config["modules"]["client_pc"]["read_payload_limit"] = {"value": 50, "unit": "MB/s"}
        result = self.run_model()["direct_usb5"]["read"]
        self.assertEqual(result["assumption_based_payload_bound_Bps"], 50_000_000)
        self.assertEqual(result["raw_link_only_ceiling_Bps"], 625_000_000)
        self.assertEqual(result["payload_min_cut"], ["module:client_pc"])

    def test_unequal_replica_groups_do_not_overstate_capacity(self):
        self.config["modules"]["drive1"]["capacity"] = {"value": 1, "unit": "TB"}
        capacity = self.run_model()["direct_usb5"]["capacity"]
        self.assertEqual(capacity["raw_bytes"], 11e12)
        self.assertEqual(capacity["after_copies_bytes"], 5e12)
        self.assertEqual(capacity["after_reserve_bytes"], 4e12)
        self.assertEqual(capacity["stranded_bytes_before_reserve"], 1e12)

    def test_copy_larger_than_budget_is_flagged(self):
        for module in self.config["modules"].values():
            if module["kind"] == "drive":
                module["capacity"]["value"] = 1
        s = self.run_model()["direct_usb5"]
        self.assertEqual(s["capacity"]["after_reserve_bytes"], 2.4e12)
        self.assertFalse(s["read"]["copy_fits_capacity_budget"])

    def test_shared_failure_domains_are_derived_from_topology(self):
        for s in self.run_model().values():
            placement = s["replica_placement"]
            self.assertFalse(placement["requirements_satisfied"])
            for group in placement["groups"]:
                self.assertTrue(group["independent"]["device"])
                for domain in ("supply", "hub", "host", "site"):
                    self.assertFalse(group["independent"][domain])
                self.assertEqual(group["shared_domains"]["hub"], ["hub"])
                self.assertIn("usb_power", group["shared_domains"]["supply"])

    def split_node_config(self):
        c = self.config
        c["scenarios"] = [deepcopy(c["scenarios"][1])]
        s = c["scenarios"][0]
        s["profile_overrides"]["network_to_client"] = "eth2p5"
        c["supplies"]["usb_power_b"] = deepcopy(c["supplies"]["usb_power"])
        c["supplies"]["pc_power_b"] = deepcopy(c["supplies"]["pc_power"])
        c["modules"]["hub_b"] = deepcopy(c["modules"]["hub"])
        c["modules"]["hub_b"]["power"]["supply"] = "usb_power_b"
        c["modules"]["mini_pc_b"] = deepcopy(c["modules"]["mini_pc"])
        c["modules"]["mini_pc_b"]["power"]["supply"] = "pc_power_b"
        c["modules"]["network"]["ports"]["node_b"] = {"protocol": "Ethernet", "role": "peer"}
        for i in (2, 4, 6):
            c["modules"][f"drive{i}"]["power"]["supply"] = "usb_power_b"
            c["connections"][f"drive{i}_usb"]["to"]["module"] = "hub_b"
        c["connections"]["hub_b_to_node"] = {
            "from": {"module": "hub_b", "port": "up"},
            "to": {"module": "mini_pc_b", "port": "usb"}, "profile": "usb5"}
        c["connections"]["node_b_to_network"] = {
            "from": {"module": "mini_pc_b", "port": "net"},
            "to": {"module": "network", "port": "node_b"}, "profile": "eth1"}
        s["connections"] += ["hub_b_to_node", "node_b_to_network"]
        return c

    def test_two_separate_nodes_pass_declared_domains_but_not_site(self):
        c = self.split_node_config()
        result = lab.simulate(c)["scenarios"][0]
        self.assertTrue(result["replica_placement"]["requirements_satisfied"])
        self.assertTrue(all(not g["independent"]["site"]
                            for g in result["replica_placement"]["groups"]))
        self.assertEqual(result["read"]["assumption_based_payload_bound_Bps"], 225_000_000)

    def test_shared_host_supply_is_a_failure_domain_too(self):
        c = self.split_node_config()
        c["modules"]["mini_pc_b"]["power"]["supply"] = "pc_power"
        result = lab.simulate(c)["scenarios"][0]["replica_placement"]
        self.assertFalse(result["requirements_satisfied"])
        for group in result["groups"]:
            self.assertTrue(group["independent"]["host"])
            self.assertEqual(group["shared_domains"]["supply"], ["pc_power"])

    def test_one_copy_cannot_claim_independent_redundancy(self):
        self.config["planning"]["copies"] = 1
        self.config["planning"]["replica_groups"] = [[f"drive{i}"] for i in range(1, 7)]
        for scenario in self.run_model().values():
            self.assertFalse(scenario["replica_placement"]["has_multiple_copies"])
            self.assertFalse(scenario["replica_placement"]["requirements_satisfied"])

    def test_known_power_and_energy_accounting(self):
        results = self.run_model()
        direct = results["direct_usb5"]["power"]
        node = results["node_1g"]["power"]
        self.assertEqual(direct["peak_required_dc_W"], 30)
        self.assertAlmostEqual(direct["average_wall_W"], 14 / .85)
        self.assertAlmostEqual(direct["annual_energy_kWh"], 14 / .85 * 8.76)
        self.assertEqual(node["peak_required_dc_W"], 48)
        self.assertAlmostEqual(node["peak_required_wall_W"], 30 / .85 + 15 / .9 + 3 / .9)
        self.assertTrue(node["supply_budgets_satisfied"])
        self.assertTrue(node["port_budgets_satisfied"])
        self.assertIsNone(node["thermal_model"])

    def test_undersized_power_is_reported_without_claiming_valid_hardware(self):
        self.config["supplies"]["usb_power"]["dc_output_capacity"]["value"] = 20
        self.config["modules"]["hub"]["ports"]["down1"]["power_limit"]["value"] = 4
        result = self.run_model()["direct_usb5"]["power"]
        self.assertFalse(result["supply_budgets_satisfied"])
        self.assertFalse(result["port_budgets_satisfied"])
        self.assertEqual(result["supplies"]["usb_power"]["headroom_at_peak_dc_W"], -10)

    def test_bus_powered_hub_rejected_instead_of_skipping_upstream_budget(self):
        self.config["modules"]["hub"]["power"]["input"] = "usb_bus"
        self.config["modules"]["client_pc"]["power"] = {
            "supply": "usb_power", "input": "external_dc",
            "peak": {"value": 0, "unit": "W"}, "average": {"value": 0, "unit": "W"}}
        self.config["modules"]["client_pc"]["ports"]["usb"]["power_limit"] = {
            "value": 1, "unit": "W"}
        with self.assertRaisesRegex(lab.ContractError, "USB bus power on drives only"):
            lab.simulate(self.config)

    def test_units_nonfinite_efficiency_and_boolean_counts_rejected(self):
        cases = []
        c = deepcopy(self.config)
        c["link_profiles"]["usb5"]["raw_rate"]["unit"] = "GBps"
        cases.append(c)
        c = deepcopy(self.config)
        c["modules"]["drive1"]["capacity"]["unit"] = "Gbps"
        cases.append(c)
        for efficiency in (0, 1e-320, 1.01, float("nan"), float("inf")):
            c = deepcopy(self.config)
            c["link_profiles"]["usb5"]["assumed_payload_efficiency"] = efficiency
            cases.append(c)
        c = deepcopy(self.config)
        c["planning"]["copies"] = True
        cases.append(c)
        for c in cases:
            with self.subTest(c=c):
                with self.assertRaises(lab.ContractError):
                    lab.simulate(c)

    def test_host_to_host_usb_rejected(self):
        self.config["modules"]["hub"]["ports"]["up"]["role"] = "host"
        with self.assertRaisesRegex(lab.ContractError, "host and a device"):
            lab.simulate(self.config)

    def test_reused_port_and_disconnected_path_rejected(self):
        c = deepcopy(self.config)
        c["connections"]["drive2_usb"]["to"]["port"] = "down1"
        with self.assertRaisesRegex(lab.ContractError, "port reused"):
            lab.simulate(c)
        c = deepcopy(self.config)
        c["scenarios"][1]["connections"].remove("hub_to_node")
        with self.assertRaisesRegex(lab.ContractError, "no complete read path"):
            lab.simulate(c)

    def test_cycle_rejected(self):
        c = self.config
        c["scenarios"] = [deepcopy(c["scenarios"][0])]
        for mid in ("loop_a", "loop_b"):
            c["modules"][mid] = deepcopy(c["modules"]["network"])
        for cid, start, end in (("loop_ab", "loop_a", "loop_b"),
                                ("loop_ba", "loop_b", "loop_a")):
            c["connections"][cid] = {"from": {"module": start, "port": "node"},
                                    "to": {"module": end, "port": "client"}, "profile": "eth1"}
            c["scenarios"][0]["connections"].append(cid)
        with self.assertRaisesRegex(lab.ContractError, "cycle"):
            lab.simulate(c)

    def test_fake_bus_power_independence_and_duplicate_copy_rejected(self):
        c = deepcopy(self.config)
        c["modules"]["drive1"]["power"]["supply"] = "pc_power"
        with self.assertRaisesRegex(lab.ContractError, "supply must match"):
            lab.simulate(c)
        c = deepcopy(self.config)
        c["planning"]["replica_groups"][0] = ["drive1", "drive1"]
        with self.assertRaisesRegex(lab.ContractError, "duplicate device"):
            lab.simulate(c)

    def test_json_loader_rejects_nonfinite_literals_and_oversized_input(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / "invalid.json"
            p.write_text('{"value": NaN}')
            with self.assertRaises(lab.ContractError):
                lab.load_config(p)
            p.write_bytes(b" " * (lab.MAX_INPUT_BYTES + 1))
            with self.assertRaisesRegex(lab.ContractError, "1 MiB"):
                lab.load_config(p)


if __name__ == "__main__":
    unittest.main()
