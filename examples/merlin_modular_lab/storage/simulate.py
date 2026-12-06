#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Concept-only modular storage bounds. Standard library; no device access."""
from __future__ import annotations

import argparse
from collections import deque
from decimal import Decimal
import json
import math
from pathlib import Path
import re
import time

VERSION = "merlin-modular-storage-lab/1"
ROOT = Path(__file__).resolve().parent
MAX_INPUT_BYTES = 1_048_576
ID = re.compile(r"[a-z][a-z0-9_]{0,47}\Z")
CAPACITY = {"B": 1, "KB": 1000, "MB": 10**6, "GB": 10**9, "TB": 10**12,
            "KiB": 1024, "MiB": 1024**2, "GiB": 1024**3, "TiB": 1024**4}
RATE = {"bps": .125, "Mbps": 125000, "Gbps": 125000000,
        "MB/s": 10**6, "GB/s": 10**9, "MiB/s": 1024**2}
POWER = {"W": 1, "mW": .001}
DOMAINS = {"device", "supply", "hub", "host", "site"}
KINDS = {"drive", "data_hub", "compute", "network", "client"}
INF = 1e100


class ContractError(ValueError):
    """An invalid model, not a failed real device."""


def require(condition, message):
    if not condition:
        raise ContractError(message)


def fields(value, required, optional=(), where="object"):
    require(isinstance(value, dict), f"{where}: expected object")
    require(set(required) <= set(value), f"{where}: missing required field")
    require(set(value) <= set(required) | set(optional), f"{where}: unknown field")


def number(value, where, *, low=0, high=1e18, inclusive_low=True):
    require(type(value) in (int, float), f"{where}: expected finite number")
    require((value >= low if inclusive_low else value > low) and value <= high,
            f"{where}: out of range")
    require(math.isfinite(value), f"{where}: expected finite number")
    return float(value)


def quantity(value, units, where, *, positive=True, integral=False):
    fields(value, {"value", "unit"}, where=where)
    number(value["value"], where, inclusive_low=not positive)
    require(value["unit"] in units, f"{where}: invalid unit")
    result = Decimal(str(value["value"])) * Decimal(str(units[value["unit"]]))
    require(result <= 10**18, f"{where}: magnitude exceeds model bound")
    if positive:
        require(result >= Decimal("1e-9"), f"{where}: magnitude below model bound")
    if integral:
        require(result == result.to_integral_value(), f"{where}: fractional byte")
        return int(result)
    return float(result)


def identifier(value, where):
    require(isinstance(value, str) and ID.fullmatch(value), f"{where}: invalid ID")


def load_config(path):
    with Path(path).open("rb") as stream:
        data = stream.read(MAX_INPUT_BYTES + 1)
    require(len(data) <= MAX_INPUT_BYTES, "configuration exceeds 1 MiB")
    try:
        return json.loads(data, parse_constant=lambda _: (_ for _ in ()).throw(
            ValueError("nonfinite JSON")))
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise ContractError("configuration is not finite valid JSON") from exc


def validate(config):
    fields(config, {"schema", "hardware_status", "actual_measurements", "notes",
                    "modules", "supplies", "link_profiles", "connections",
                    "planning", "scenarios"}, where="configuration")
    require(config["schema"] == VERSION, "unsupported schema version")
    require(config["hardware_status"] == "concept_unselected",
            "this lab accepts concept_unselected models only")
    require(config["actual_measurements"] is None, "actual measurements must remain null")
    require(isinstance(config["notes"], list) and
            all(isinstance(x, str) for x in config["notes"]), "notes must be strings")
    for name, maximum in (("modules", 64), ("supplies", 64),
                          ("link_profiles", 32), ("connections", 256)):
        require(isinstance(config[name], dict) and 0 < len(config[name]) <= maximum,
                f"{name}: invalid object count")
        for key in config[name]:
            identifier(key, name)

    for sid, supply in config["supplies"].items():
        fields(supply, {"dc_output_capacity", "assumed_efficiency"}, where=sid)
        quantity(supply["dc_output_capacity"], POWER, sid)
        number(supply["assumed_efficiency"], sid, low=1e-6, high=1)

    for mid, module in config["modules"].items():
        fields(module, {"kind", "hardware_model", "actual_measurements", "site",
                        "ports", "power", "read_payload_limit"},
               {"capacity"}, where=mid)
        require(module["kind"] in KINDS, f"{mid}: invalid module kind")
        require(module["hardware_model"] is None and module["actual_measurements"] is None,
                f"{mid}: hardware and measurements must remain explicitly unknown")
        identifier(module["site"], f"{mid}.site")
        require(isinstance(module["ports"], dict) and 0 < len(module["ports"]) <= 32,
                f"{mid}: invalid ports")
        for pid, port in module["ports"].items():
            identifier(pid, mid)
            fields(port, {"protocol", "role"}, {"power_limit"}, where=f"{mid}.{pid}")
            require(port["protocol"] in {"USB", "Ethernet"}, f"{mid}.{pid}: protocol")
            roles = {"host", "device"} if port["protocol"] == "USB" else {"peer"}
            require(port["role"] in roles, f"{mid}.{pid}: incompatible data role")
            if "power_limit" in port:
                require(port["protocol"] == "USB" and port["role"] == "host",
                        f"{mid}.{pid}: only USB host ports have this power limit")
                quantity(port["power_limit"], POWER, f"{mid}.{pid}", positive=False)
        if module["kind"] == "drive":
            require("capacity" in module, f"{mid}: missing capacity")
            quantity(module["capacity"], CAPACITY, mid, integral=True)
        else:
            require("capacity" not in module, f"{mid}: capacity belongs to a drive")
        if module["read_payload_limit"] is not None:
            quantity(module["read_payload_limit"], RATE, mid)
        power = module["power"]
        if power is None:
            require(module["kind"] == "client", f"{mid}: power assumption required")
        else:
            fields(power, {"supply", "input", "peak", "average"}, where=f"{mid}.power")
            require(power["supply"] in config["supplies"], f"{mid}: unknown supply")
            require(power["input"] in {"usb_bus", "external_dc"}, f"{mid}: power input")
            require(power["input"] != "usb_bus" or module["kind"] == "drive",
                    f"{mid}: v1 models USB bus power on drives only; "
                    "other powered modules require external_dc")
            peak = quantity(power["peak"], POWER, mid, positive=False)
            average = quantity(power["average"], POWER, mid, positive=False)
            require(average <= peak, f"{mid}: average power exceeds peak")

    for pid, profile in config["link_profiles"].items():
        fields(profile, {"protocol", "raw_rate", "assumed_payload_efficiency"}, where=pid)
        require(profile["protocol"] in {"USB", "Ethernet"}, f"{pid}: protocol")
        quantity(profile["raw_rate"], {"Mbps": 125000, "Gbps": 125000000}, pid)
        number(profile["assumed_payload_efficiency"], pid, low=1e-6, high=1)
    for cid, connection in config["connections"].items():
        fields(connection, {"from", "to", "profile"}, where=cid)
        require(connection["profile"] in config["link_profiles"], f"{cid}: unknown profile")
        for side in ("from", "to"):
            endpoint = connection[side]
            fields(endpoint, {"module", "port"}, where=f"{cid}.{side}")
            require(endpoint["module"] in config["modules"], f"{cid}: unknown module")
            require(endpoint["port"] in config["modules"][endpoint["module"]]["ports"],
                    f"{cid}: unknown port")
        require(connection["from"]["module"] != connection["to"]["module"],
                f"{cid}: self link")

    plan = config["planning"]
    fields(plan, {"copies", "reserve_fraction", "copy_size", "replica_groups",
                  "required_independent_domains", "electricity_tariff"}, where="planning")
    require(type(plan["copies"]) is int and 1 <= plan["copies"] <= 16, "copies: invalid")
    number(plan["reserve_fraction"], "reserve_fraction", low=0, high=1)
    require(plan["reserve_fraction"] < 1, "reserve_fraction must be less than 1")
    quantity(plan["copy_size"], CAPACITY, "copy_size", integral=True)
    quantity(plan["electricity_tariff"], {"USD/kWh": 1}, "tariff", positive=False)
    groups = plan["replica_groups"]
    require(isinstance(groups, list) and 0 < len(groups) <= 64, "invalid replica groups")
    seen = set()
    for group in groups:
        require(isinstance(group, list) and len(group) == plan["copies"],
                "replica group length must equal copies")
        require(len(set(group)) == len(group), "duplicate device within replica group")
        for mid in group:
            require(mid in config["modules"] and config["modules"][mid]["kind"] == "drive",
                    "replica group must reference drives")
            require(mid not in seen, "drive used in more than one replica group")
            seen.add(mid)
    required = plan["required_independent_domains"]
    require(isinstance(required, list) and len(required) == len(set(required)) and
            set(required) <= DOMAINS, "invalid required failure domains")
    require(isinstance(config["scenarios"], list) and 1 <= len(config["scenarios"]) <= 16,
            "invalid scenario count")
    scenario_ids = set()
    for scenario in config["scenarios"]:
        fields(scenario, {"id", "title", "connections", "profile_overrides", "sink"},
               where="scenario")
        identifier(scenario["id"], "scenario")
        require(scenario["id"] not in scenario_ids, "duplicate scenario ID")
        scenario_ids.add(scenario["id"])
        require(isinstance(scenario["title"], str) and 0 < len(scenario["title"]) <= 160,
                "invalid scenario title")
        require(isinstance(scenario["connections"], list) and
                len(scenario["connections"]) == len(set(scenario["connections"])) and
                len(scenario["connections"]) > 0, "invalid scenario links")
        require(set(scenario["connections"]) <= set(config["connections"]),
                "scenario references unknown connection")
        require(isinstance(scenario["profile_overrides"], dict) and
                set(scenario["profile_overrides"]) <= set(scenario["connections"]),
                "override must target an active connection")
        require(set(scenario["profile_overrides"].values()) <= set(config["link_profiles"]),
                "override references unknown profile")
        require(scenario["sink"] in config["modules"] and
                config["modules"][scenario["sink"]]["kind"] == "client", "sink must be client")
        topology(config, scenario)
    return config


def topology(config, scenario):
    """Validate a directed read tree; physical endpoints cannot be reused."""
    modules = config["modules"]
    active, used_ports, links, outgoing = set(), set(), [], {}
    for cid in scenario["connections"]:
        connection = config["connections"][cid]
        profile = config["link_profiles"][scenario["profile_overrides"].get(
            cid, connection["profile"])]
        start, end = connection["from"], connection["to"]
        ports = []
        for endpoint in (start, end):
            key = (endpoint["module"], endpoint["port"])
            require(key not in used_ports, f"{scenario['id']}: physical port reused")
            used_ports.add(key)
            active.add(endpoint["module"])
            ports.append(modules[endpoint["module"]]["ports"][endpoint["port"]])
        require(all(p["protocol"] == profile["protocol"] for p in ports),
                f"{cid}: port/link protocol mismatch")
        if profile["protocol"] == "USB":
            require({p["role"] for p in ports} == {"host", "device"},
                    f"{cid}: USB needs a host and a device, not host-to-host")
        require(start["module"] not in outgoing, "one active read uplink per module required")
        outgoing[start["module"]] = end["module"]
        source_module, destination_module = modules[start["module"]], modules[end["module"]]
        if source_module["kind"] == "drive" and source_module["power"]["input"] == "usb_bus":
            require(profile["protocol"] == "USB" and ports[1]["role"] == "host",
                    f"{cid}: bus-powered drive needs upstream USB host")
            require(destination_module["power"] is not None and
                    source_module["power"]["supply"] == destination_module["power"]["supply"],
                    f"{cid}: bus-powered drive supply must match upstream module")
        links.append((cid, start["module"], end["module"], profile, ports[1]))
    sink = scenario["sink"]
    require(sink in active and sink not in outgoing, "sink cannot have a read uplink")
    drives = sorted(mid for mid in active if modules[mid]["kind"] == "drive")
    require(drives, "no active drives")
    require(set(drives) == {mid for group in config["planning"]["replica_groups"] for mid in group},
            "replica groups must cover exactly the active drives")
    paths = {}
    for mid in active:
        path, cursor = [], mid
        while cursor != sink:
            require(cursor not in path, "cycle in read topology")
            path.append(cursor)
            require(cursor in outgoing, f"{mid}: no complete read path to sink")
            cursor = outgoing[cursor]
        paths[mid] = path + [sink]
    return active, drives, links, paths


def flow_bound(modules, active, drives, links, sink, payload):
    """Max flow on finite node/link bounds; it respects shared upstream links."""
    capacity, adjacency, edges = {}, {}, []

    def edge(a, b, limit, label):
        capacity[(a, b)] = capacity.get((a, b), 0) + limit
        capacity.setdefault((b, a), 0)
        adjacency.setdefault(a, set()).add(b)
        adjacency.setdefault(b, set()).add(a)
        edges.append((a, b, limit, label))

    for mid in sorted(active):
        rate = modules[mid]["read_payload_limit"]
        limit = quantity(rate, RATE, mid) if payload and rate is not None else INF
        edge(mid + ":in", mid + ":out", limit, "module:" + mid)
    for mid in drives:
        edge("@source", mid + ":in", INF, "source:" + mid)
    edge(sink + ":out", "@sink", INF, "sink")
    for cid, start, end, profile, _ in links:
        limit = quantity(profile["raw_rate"], RATE, cid)
        if payload:
            limit *= profile["assumed_payload_efficiency"]
        edge(start + ":out", end + ":in", limit, "link:" + cid)
    residual = dict(capacity)
    total = 0.0
    while True:
        parent = {"@source": None}
        queue = deque(["@source"])
        while queue and "@sink" not in parent:
            node = queue.popleft()
            for nxt in sorted(adjacency[node]):
                if nxt not in parent and residual[(node, nxt)] > 0:
                    parent[nxt] = node
                    queue.append(nxt)
        if "@sink" not in parent:
            reachable = set(parent)
            break
        amount, node = INF, "@sink"
        while parent[node] is not None:
            previous = parent[node]
            amount = min(amount, residual[(previous, node)])
            node = previous
        node = "@sink"
        while parent[node] is not None:
            previous = parent[node]
            residual[(previous, node)] -= amount
            residual[(node, previous)] += amount
            node = previous
        total += amount
    cut = [label for a, b, limit, label in edges
           if a in reachable and b not in reachable and limit < INF]
    return total, sorted(cut)


def replica_check(config, drives, paths):
    modules, plan = config["modules"], config["planning"]
    domain_sets = {}
    for mid in drives:
        path = paths[mid]
        host = next((node for node in path if modules[node]["kind"] in {"compute", "client"}), None)
        require(host is not None, f"{mid}: no storage host on path")
        storage_path = path[:path.index(host) + 1]
        domain_sets[mid] = {
            "device": {mid},
            "supply": {modules[node]["power"]["supply"] for node in storage_path
                       if modules[node]["power"] is not None},
            "hub": {node for node in path if modules[node]["kind"] == "data_hub"},
            "host": {host},
            "site": {modules[mid]["site"]},
        }
    groups = []
    for index, group in enumerate(plan["replica_groups"], 1):
        independent, common = {}, {}
        for domain in sorted(DOMAINS):
            repeated = set()
            for i, first in enumerate(group):
                for second in group[i + 1:]:
                    repeated |= domain_sets[first][domain] & domain_sets[second][domain]
            common[domain] = sorted(repeated)
            independent[domain] = not repeated
        groups.append({"group": index, "copies": group, "independent": independent,
                       "shared_domains": common})
    return {
        "basis": "Assumed topology and supply IDs, not verified physical independence.",
        "required_domains": plan["required_independent_domains"],
        "has_multiple_copies": plan["copies"] > 1,
        "requirements_satisfied": plan["copies"] > 1 and all(
            g["independent"][d] for g in groups for d in plan["required_independent_domains"]),
        "groups": groups,
        "scope": "Shared data paths can still interrupt access. Copy placement is not versioned backup.",
    }


def power_model(config, active, links):
    groups = {}
    for mid in sorted(active):
        power = config["modules"][mid]["power"]
        if power is None:
            continue
        group = groups.setdefault(power["supply"], {"modules": [], "peak_dc_W": 0.0,
                                                   "average_dc_W": 0.0})
        group["modules"].append(mid)
        group["peak_dc_W"] += quantity(power["peak"], POWER, mid, positive=False)
        group["average_dc_W"] += quantity(power["average"], POWER, mid, positive=False)
    for sid, group in groups.items():
        supply = config["supplies"][sid]
        available = quantity(supply["dc_output_capacity"], POWER, sid)
        efficiency = supply["assumed_efficiency"]
        group.update({"supply_capacity_dc_W": available,
                      "headroom_at_peak_dc_W": available - group["peak_dc_W"],
                      "budget_satisfied": group["peak_dc_W"] <= available,
                      "assumed_efficiency": efficiency,
                      "peak_wall_W": group["peak_dc_W"] / efficiency,
                      "average_wall_W": group["average_dc_W"] / efficiency})
    port_failures = []
    for cid, start, _, _, receiving_port in links:
        module = config["modules"][start]
        if module["kind"] == "drive" and module["power"]["input"] == "usb_bus":
            if "power_limit" not in receiving_port:
                port_failures.append({"link": cid, "reason": "upstream port power limit unknown"})
            elif quantity(module["power"]["peak"], POWER, start, positive=False) > quantity(
                    receiving_port["power_limit"], POWER, cid, positive=False):
                port_failures.append({"link": cid, "reason": "assumed drive peak exceeds port limit"})
    average_wall = sum(g["average_wall_W"] for g in groups.values())
    annual_kwh = average_wall * 8.76
    tariff = quantity(config["planning"]["electricity_tariff"], {"USD/kWh": 1},
                      "tariff", positive=False)
    return {"basis": "Editable peak/average DC power and supply-efficiency assumptions.",
            "client_power_excluded": any(config["modules"][mid]["kind"] == "client"
                                         and config["modules"][mid]["power"] is None for mid in active),
            "excluded_power_modules": sorted(mid for mid in active
                                             if config["modules"][mid]["power"] is None),
            "supplies": groups,
            "peak_required_dc_W": sum(g["peak_dc_W"] for g in groups.values()),
            "peak_required_wall_W": sum(g["peak_wall_W"] for g in groups.values()),
            "average_wall_W": average_wall, "annual_energy_kWh": annual_kwh,
            "assumed_tariff_USD_per_kWh": tariff, "annual_energy_cost_USD": annual_kwh * tariff,
            "supply_budgets_satisfied": all(g["budget_satisfied"] for g in groups.values()),
            "port_budgets_satisfied": not port_failures, "port_budget_failures": port_failures,
            "thermal_model": None, "actual_measurements": None}


def evaluate_scenario(config, scenario):
    active, drives, links, paths = topology(config, scenario)
    modules, plan = config["modules"], config["planning"]
    capacities = {mid: quantity(modules[mid]["capacity"], CAPACITY, mid, integral=True)
                  for mid in drives}
    raw_capacity = sum(capacities.values())
    nominal = sum(min(capacities[mid] for mid in group) for group in plan["replica_groups"])
    usable = int(Decimal(nominal) * (Decimal(1) - Decimal(str(plan["reserve_fraction"]))))
    copy_bytes = quantity(plan["copy_size"], CAPACITY, "copy_size", integral=True)
    raw_rate, raw_cut = flow_bound(modules, active, drives, links, scenario["sink"], False)
    payload_rate, payload_cut = flow_bound(modules, active, drives, links, scenario["sink"], True)
    return {
        "id": scenario["id"], "title": scenario["title"], "active_modules": sorted(active),
        "capacity": {"model": "Whole-device replica groups; each group is limited by its smallest drive.",
                     "raw_bytes": raw_capacity, "copies": plan["copies"],
                     "after_copies_bytes": nominal, "reserve_fraction": plan["reserve_fraction"],
                     "after_reserve_bytes": usable,
                     "stranded_bytes_before_reserve": raw_capacity - nominal * plan["copies"],
                     "filesystem_and_index_overhead_bytes": None,
                     "compression_savings_bytes": None},
        "read": {"direction": "Aggregate archive read to client; one delivered copy.",
                 "raw_link_only_ceiling_Bps": raw_rate, "raw_min_cut": raw_cut,
                 "assumption_based_payload_bound_Bps": payload_rate,
                 "payload_min_cut": payload_cut,
                 "copy_bytes": copy_bytes, "copy_fits_capacity_budget": copy_bytes <= usable,
                 "raw_optimistic_minimum_copy_seconds": copy_bytes / raw_rate,
                 "assumption_based_optimistic_minimum_copy_seconds": copy_bytes / payload_rate,
                 "actual_read_Bps": None, "actual_copy_seconds": None,
                 "limits": "Upper bound assumes parallel reads/load balancing and modeled limits only; "
                           "time is an optimistic minimum. Writes, replication ingestion, rebuild, "
                           "cache effects and thermal throttling are not simulated."},
        "replica_placement": replica_check(config, drives, paths),
        "power": power_model(config, active, links),
        "link_budgets": [{"id": cid, "from": start, "to": end,
                         "profile_protocol": profile["protocol"],
                         "raw_rate_Bps": quantity(profile["raw_rate"], RATE, cid),
                         "assumed_payload_efficiency": profile["assumed_payload_efficiency"]}
                        for cid, start, end, profile, _ in links],
    }


def simulate(config):
    started = time.perf_counter()
    try:
        validate(config)
    except (TypeError, KeyError, IndexError) as exc:
        raise ContractError("invalid nested contract shape") from exc
    result = {"schema": VERSION, "hardware_status": config["hardware_status"],
              "actual_measurements": None, "assumption_notes": config["notes"],
              "scenarios": [evaluate_scenario(config, s) for s in config["scenarios"]]}
    result["execution"] = {"model_elapsed_seconds": time.perf_counter() - started,
                           "timing_scope": "Local Python validation plus all scenario arithmetic; not I/O performance."}
    return result


def friendly_report(result):
    copy_tb = result["scenarios"][0]["read"]["copy_bytes"] / 1e12
    lines = [
        "# Modular storage concept — simulated bounds",
        "",
        "**No hardware is selected or measured.** These are calculations from editable assumptions.",
        "Capacity uses the declared whole-device replica groups and reserve. The direct enclosure",
        "case excludes an extra mini computer. Power includes the active modules with a declared",
        "power budget; a null client power budget excludes it. Defaults include an allocated network share.",
        "",
        f"Configured read/copy size: **{copy_tb:g} decimal TB**, one delivered copy.",
        "",
        "| Scenario | Capacity budget (TB) | Raw link ceiling (MB/s) | Assumed payload bound (MB/s) | Optimistic read (hours) | Payload bottleneck |",
        "| --- | ---: | ---: | ---: | ---: | --- |",
    ]
    for s in result["scenarios"]:
        title = s["title"].replace("|", "/").replace("\n", " ")
        lines.append(f"| {title} | {s['capacity']['after_reserve_bytes']/1e12:.2f} | "
                     f"{s['read']['raw_link_only_ceiling_Bps']/1e6:.2f} | "
                     f"{s['read']['assumption_based_payload_bound_Bps']/1e6:.2f} | "
                     f"{s['read']['assumption_based_optimistic_minimum_copy_seconds']/3600:.2f} | "
                     f"{', '.join(s['read']['payload_min_cut'])} |")
    lines += ["", "The raw column only applies signaling limits. The payload column additionally applies",
              "editable efficiencies and module read limits. Neither is measured throughput. The time",
              "column is a minimum implied by an upper bound, not a promised completion time.",
              "The estimate covers one delivered read copy, not ingestion with replication or recovery.",
              "", "## Power and placement", "",
              "| Scenario | Required peak DC (W) | Assumed peak wall (W) | Assumed average wall (W) | Annual energy (kWh) | Required copy domains independent? |",
              "| --- | ---: | ---: | ---: | ---: | --- |"]
    for s in result["scenarios"]:
        p = s["power"]
        title = s["title"].replace("|", "/").replace("\n", " ")
        lines.append(f"| {title} | {p['peak_required_dc_W']:.2f} | "
                     f"{p['peak_required_wall_W']:.2f} | {p['average_wall_W']:.2f} | "
                     f"{p['annual_energy_kWh']:.2f} | "
                     f"{'Yes in the assumed topology' if s['replica_placement']['requirements_satisfied'] else 'No'} |")
    lines += ["", "Each No above means the declared copy-placement requirements are not met.",
              "The JSON lists shared domains per replica group. A Yes only describes the assumed",
              "topology. The capacity budget is not a claim of node-loss protection or a backup.",
              "Filesystem/index overhead and compression savings are unknown and are not credited.",
              "", "## Inspect each scenario", ""]
    for s in result["scenarios"]:
        lines += [f"### {s['title'].replace(chr(10), ' ')}", "",
                  f"- Copy fits the planned capacity budget: {s['read']['copy_fits_capacity_budget']}.",
                  f"- Supply budgets satisfied: {s['power']['supply_budgets_satisfied']}; "
                  f"port budgets satisfied: {s['power']['port_budgets_satisfied']}.",
                  f"- Assumed annual electricity cost: USD {s['power']['annual_energy_cost_USD']:.2f} "
                  f"at USD {s['power']['assumed_tariff_USD_per_kWh']:.2f}/kWh.",
                  f"- Unusable excess in unequal replica groups, before reserve: "
                  f"{s['capacity']['stranded_bytes_before_reserve']} bytes.",
                  ""]
        for sid, group in s["power"]["supplies"].items():
            lines.append(f"- {sid}: {group['peak_dc_W']:.2f} W peak demand / "
                         f"{group['supply_capacity_dc_W']:.2f} W assumed capacity; "
                         f"{group['headroom_at_peak_dc_W']:.2f} W headroom.")
        lines += [""]
    lines += ["## What this lab establishes", "",
              "It checks units, data-port roles, shared-link bounds, topology reachability, replica",
              "placement and assumed supply/port budgets. A stronger network helps only until",
              "another modeled link or module becomes the bottleneck.",
              "",
              "It does not qualify USB devices, endurance, TRIM behavior, temperature, drive health,",
              "power-loss behavior, hardware prices, filesystem behavior, production reliability,",
              "private data handling or actual 4 TB transfers. No thermal physics model is included.",
              "",
              "Edit lab.json to explore assumptions. See README.md for the contract and RESEARCH.md",
              "for 15 public primary-source anchors. No third-party runtime is needed.",
              "",
              f"Local model execution: {result['execution']['model_elapsed_seconds']:.6f} seconds",
              "(validation plus arithmetic only).", ""]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "lab.json")
    parser.add_argument("--json", type=Path, default=ROOT / "results.json")
    parser.add_argument("--report", type=Path, default=ROOT / "REPORT.md")
    args = parser.parse_args(argv)
    try:
        require(args.config.is_file(), "configuration must be a regular file")
        require(len({args.config.resolve(), args.json.resolve(), args.report.resolve()}) == 3,
                "input, JSON output and report paths must differ")
        for output in (args.json, args.report):
            require(not output.exists() or output.is_file(),
                    "outputs must be regular files, never device paths")
        result = simulate(load_config(args.config))
        json_bytes = (json.dumps(result, indent=2, allow_nan=False) + "\n").encode()
        report_bytes = friendly_report(result).encode()
        args.json.write_bytes(json_bytes)
        args.report.write_bytes(report_bytes)
    except (ContractError, OSError) as exc:
        parser.exit(2, f"Simulation could not complete: {exc}\n")
    print(json.dumps({"scenarios": len(result["scenarios"]),
                      "model_elapsed_seconds": result["execution"]["model_elapsed_seconds"],
                      "json_bytes": len(json_bytes), "report_bytes": len(report_bytes),
                      "actual_measurements": None}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
