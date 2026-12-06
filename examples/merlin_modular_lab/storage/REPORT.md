# Modular storage concept — simulated bounds

**No hardware is selected or measured.** These are calculations from editable assumptions.
Capacity uses the declared whole-device replica groups and reserve. The direct enclosure
case excludes an extra mini computer. Power includes the active modules with a declared
power budget; a null client power budget excludes it. Defaults include an allocated network share.

Configured read/copy size: **4 decimal TB**, one delivered copy.

| Scenario | Capacity budget (TB) | Raw link ceiling (MB/s) | Assumed payload bound (MB/s) | Optimistic read (hours) | Payload bottleneck |
| --- | ---: | ---: | ---: | ---: | --- |
| Direct enclosure / USB5 | 4.80 | 625.00 | 437.50 | 2.54 | link:hub_to_client |
| Mini node / 1GbE | 4.80 | 125.00 | 112.50 | 9.88 | link:node_to_network |
| Mini node / 2.5GbE | 4.80 | 312.50 | 281.25 | 3.95 | link:node_to_network |
| Mini node / 10GbE | 4.80 | 625.00 | 437.50 | 2.54 | link:hub_to_node |

The raw column only applies signaling limits. The payload column additionally applies
editable efficiencies and module read limits. Neither is measured throughput. The time
column is a minimum implied by an upper bound, not a promised completion time.
The estimate covers one delivered read copy, not ingestion with replication or recovery.

## Power and placement

| Scenario | Required peak DC (W) | Assumed peak wall (W) | Assumed average wall (W) | Annual energy (kWh) | Required copy domains independent? |
| --- | ---: | ---: | ---: | ---: | --- |
| Direct enclosure / USB5 | 30.00 | 35.29 | 16.47 | 144.28 | No |
| Mini node / 1GbE | 48.00 | 55.29 | 29.80 | 261.08 | No |
| Mini node / 2.5GbE | 48.00 | 55.29 | 29.80 | 261.08 | No |
| Mini node / 10GbE | 48.00 | 55.29 | 29.80 | 261.08 | No |

Each No above means the declared copy-placement requirements are not met.
The JSON lists shared domains per replica group. A Yes only describes the assumed
topology. The capacity budget is not a claim of node-loss protection or a backup.
Filesystem/index overhead and compression savings are unknown and are not credited.

## Inspect each scenario

### Direct enclosure / USB5

- Copy fits the planned capacity budget: True.
- Supply budgets satisfied: True; port budgets satisfied: True.
- Assumed annual electricity cost: USD 21.64 at USD 0.15/kWh.
- Unusable excess in unequal replica groups, before reserve: 0 bytes.

- usb_power: 30.00 W peak demand / 36.00 W assumed capacity; 6.00 W headroom.

### Mini node / 1GbE

- Copy fits the planned capacity budget: True.
- Supply budgets satisfied: True; port budgets satisfied: True.
- Assumed annual electricity cost: USD 39.16 at USD 0.15/kWh.
- Unusable excess in unequal replica groups, before reserve: 0 bytes.

- usb_power: 30.00 W peak demand / 36.00 W assumed capacity; 6.00 W headroom.
- pc_power: 15.00 W peak demand / 30.00 W assumed capacity; 15.00 W headroom.
- network_power: 3.00 W peak demand / 5.00 W assumed capacity; 2.00 W headroom.

### Mini node / 2.5GbE

- Copy fits the planned capacity budget: True.
- Supply budgets satisfied: True; port budgets satisfied: True.
- Assumed annual electricity cost: USD 39.16 at USD 0.15/kWh.
- Unusable excess in unequal replica groups, before reserve: 0 bytes.

- usb_power: 30.00 W peak demand / 36.00 W assumed capacity; 6.00 W headroom.
- pc_power: 15.00 W peak demand / 30.00 W assumed capacity; 15.00 W headroom.
- network_power: 3.00 W peak demand / 5.00 W assumed capacity; 2.00 W headroom.

### Mini node / 10GbE

- Copy fits the planned capacity budget: True.
- Supply budgets satisfied: True; port budgets satisfied: True.
- Assumed annual electricity cost: USD 39.16 at USD 0.15/kWh.
- Unusable excess in unequal replica groups, before reserve: 0 bytes.

- usb_power: 30.00 W peak demand / 36.00 W assumed capacity; 6.00 W headroom.
- pc_power: 15.00 W peak demand / 30.00 W assumed capacity; 15.00 W headroom.
- network_power: 3.00 W peak demand / 5.00 W assumed capacity; 2.00 W headroom.

## What this lab establishes

It checks units, data-port roles, shared-link bounds, topology reachability, replica
placement and assumed supply/port budgets. A stronger network helps only until
another modeled link or module becomes the bottleneck.

It does not qualify USB devices, endurance, TRIM behavior, temperature, drive health,
power-loss behavior, hardware prices, filesystem behavior, production reliability,
private data handling or actual 4 TB transfers. No thermal physics model is included.

Edit lab.json to explore assumptions. See README.md for the contract and RESEARCH.md
for 15 public primary-source anchors. No third-party runtime is needed.

Local model execution: 0.001818 seconds
(validation plus arithmetic only).
