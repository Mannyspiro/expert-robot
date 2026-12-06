# Merlin modular storage lab

A small, original Python laboratory for the six-drive storage-node idea. It models an editable module graph and publishes explicit bounds. It does not operate storage hardware.

**Concept stage:** all hardware models and actual measurements are null. The included values are hypothetical inputs, not product specifications, purchase recommendations, or measured performance.

## Run

Python 3.10 or newer is sufficient. There are no third-party runtime dependencies.

```bash
python3 -B -m unittest -v test_simulate
python3 -B simulate.py --config lab.json --json results.json --report REPORT.md
```

Run those commands from this directory. The script's default paths also work when it is invoked from another directory. It reads one bounded JSON input and writes two ordinary files. It does not inspect device directories, use network services, format storage, mount filesystems, invoke RAID tools, or request elevated privileges.

## Files

| File | Purpose |
| --- | --- |
| lab.json | Editable module, interface, power, copy-placement and scenario assumptions. |
| contract.schema.json | Reusable JSON Schema describing the structural contract. |
| simulate.py | Standard-library validation, shared-path bounds, copy-placement and power calculations. |
| test_simulate.py | Known-answer and invalid-contract regression checks. |
| results.json / REPORT.md | Actual simulation output and readable report from the recorded run. |
| RUN_RECORD.json / TEST_RESULTS.txt | Observed local execution timing, test outcome, artifact sizes and hashes. |
| RESEARCH.md | Preserved concept research with 15 public primary-source URLs and exact claims. |
| LICENSE | MIT license for the original lab materials. External sources retain their own terms. |

## Default experiment

Six hypothetical USB-attached SSDs, or SSD-plus-bridge modules, each have 2 decimal TB of capacity, an assumed 500 MB/s read limit, 4.5 W peak DC demand and 2 W average demand. The powered data hub has one USB 5 Gbps upstream link. Its own power is separate from downstream drive consumption.

The direct enclosure baseline connects that hub to the client PC. Three other scenarios add a mini computer and Ethernet at 1, 2.5 or 10 Gbps. USB payload efficiency is assumed to be 0.70; Ethernet efficiency is assumed to be 0.90. These are editable assumptions. No hardware compatibility or payload efficiency was measured.

Three whole-device pairs represent two retained copies. The smallest drive in each pair determines its useful capacity. The default 20% reserve is a planning choice, not a filesystem rule. This gives 12 TB raw, 6 TB after paired copies, and a 4.8 TB budget after reserve. Filesystem/index overhead and compression savings are unknown; neither is credited.

## Module/interface contract

Modules have typed USB host/device or Ethernet peer ports. A connection names exact endpoints and a link profile. Scenarios select connections and may override profiles. The direction is the data-read path from drives toward a client; it is distinct from USB power direction.

Version 1 accepts an acyclic read tree with one active uplink per module. A physical port cannot be used twice. USB links require one host and one device role, so a proposed host-to-host cable is rejected. Only drive modules may declare USB bus power; hubs, compute and network modules require external DC. Cascaded bus-powered hubs are outside this model and are rejected. The model does not simulate link aggregation, simultaneous writes, latency, queues, protocol negotiation or packet-level behavior.

The Python validator adds checks that cannot be expressed usefully by a standalone structural schema: endpoint references, compatible roles, reused ports, cycles, reachability, bus-powered supply consistency, replica coverage, average-versus-peak power and exact integer bytes. A JSON Schema package is not needed to run the lab.

Quantities always carry units. Capacity accepts B, KB, MB, GB, TB and binary KiB/MiB/GiB/TiB. Raw link profiles use Mbps or Gbps; assumed module read limits accept the documented byte/bit rate units. Power is W or mW, and the tariff is USD/kWh. Units are case-sensitive. Positive base quantities must be between 1e-9 and 1e18; capacities must resolve to whole bytes. Efficiencies are bounded to 1e-6 through 1 for numerical modeling.

The contract is deliberately limited to unselected conceptual hardware. A future measured-hardware extension should use a versioned schema with provenance rather than silently putting actual measurements into assumption fields.

## Read bounds and copy time

The raw result applies only signaling limits to the graph. The payload result additionally applies the configured efficiencies and assumed module limits. A small max-flow calculation handles parallel drive branches while counting their common upstream link once. The reported minimum cut identifies the modeled limiting link or module.

Efficiencies constrain each link's throughput; they are not multiplied once per hop. The read model assumes parallel independent requests and enough scheduling to use the topology. It is an aggregate upper bound, not a single-file speed guarantee.

Copy time is bytes divided by that bound: **an optimistic minimum time**, not a completion forecast. The default request is 4 decimal TB delivered once to the client. Creating redundant copies, ingest writes, parity, repair and backup traffic are outside the model.

Expected default payload bounds are 437.5 MB/s for direct USB, 112.5 MB/s for 1 GbE, 281.25 MB/s for 2.5 GbE, and 437.5 MB/s for 10 GbE. The stronger network exposes the unchanged USB upstream bottleneck.

## Copy placement and common failures

Replica groups must cover every active drive exactly once. Device, hub, storage host and power-supply identities are derived from the topology and power assignments. Supply dependencies include the path through the first storage host, so separate USB supplies do not hide a shared computer power source. Site identities are explicit assumptions.

The default pairs use different devices but share hub, supply and host domains. They therefore fail the requested independence check. A separate two-node test fixture verifies the positive case, while retaining a shared-site warning. A single copy cannot claim independent redundancy.

A successful assumption check is not physical qualification. Shared networking can still interrupt access, and mirrored current content is not a separately retained, versioned backup.

## Power and energy

Per-supply peak DC demand is the sum of its active components. The model checks both aggregate supply capacity and configured downstream port limits, reporting deficits rather than treating an undersized supply as working hardware. Average power must not exceed peak power.

Assumed wall power is DC power divided by assumed supply efficiency. Annual energy assumes constant average operation for 8,760 hours. The default tariff of USD 0.15/kWh is hypothetical. Client-PC power is excluded by a null budget in every default case; network power is an explicitly allocated assumption.

The network cases hold their power assumptions constant to isolate bandwidth effects. They do not establish that real 1, 2.5 and 10 GbE hardware consumes equal energy. There is no thermal physics, startup-transient, cable-loss, fan, duty-cycle or battery model. Capital prices and operating effort remain unpriced.

## Validation and evidence

The tests exercise numerical known answers, shared-link contention, a client bottleneck, unequal replica capacities, too-large copy requests, common power/host failures, split-node placement, power deficits, unit errors, malformed efficiency values, host-to-host USB, reused ports, disconnected paths, cycles and bounded JSON input.

RUN_RECORD.json records an actual local run of this original code, including elapsed time and output sizes. That timing is Python arithmetic/test timing, not storage throughput. All hardware measurement fields remain null.

Hardware feasibility, prior art, published USB speeds and the future small file-copy/hash experiment are documented in RESEARCH.md. The lab is useful for rejecting inconsistent plans and choosing the next measurement; it does not validate production or 4 TB-scale operation.

## License

Original code, schema, configuration and authored documentation: MIT, see LICENSE. No third-party implementation was imported. Linked manufacturer and standards documents retain their own copyrights and terms.
