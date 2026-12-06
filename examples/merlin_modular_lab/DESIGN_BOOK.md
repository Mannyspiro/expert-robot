# Merlin Modular Design Book

## Version 0.1 — a small workshop with a large capability map

**Research and implementation checkpoint: December 5, 2026, America/Phoenix.**

Merlin Modular World Lab is a reusable way to describe, compare and test custom technology. Its first release includes a 1,000-entry capability catalog, a common design manifest, a six-drive storage-node calculation lab, an original procedural Blender world, and a measured experiment in compact terrain data. The aim is to make each successful experiment reusable while keeping installation, operating cost and unsupported claims under control.

This release establishes a starting design system. It does not establish that every modern technology has been designed, simulated or physically validated. Hardware remains conceptual: no mini computer or drives have been selected or purchased. The original world has been generated and rendered; no physical world simulation or game runtime has been demonstrated.

## 1. What exists now

| Component | Delivered work | Evidence level |
|---|---|---|
| Capability atlas | Exactly 1,000 stable entries; 20 domains; 200 clusters; 12 dependency-closed starter candidates; source and license leads | Authored planning metadata and graph validation |
| Modular design contract | A common manifest/schema and two examples referring to the authoritative storage configuration and world recipe | Structural and reference checks |
| Storage laboratory | Four shared-link scenarios; capacity, replica placement, assumed power and energy calculations | Checked numerical bounds; 19 regression tests |
| World Forge | Original Sonoran observatory garden; two styles; editable Blender scenes; portable GLB | Geometry, export, regeneration and visual checks |
| Terrain representation | Exact float32 master and a bounded-error uint16 derivative, each compared with ordinary compression | Measured bytes and reconstruction error on one synthetic fixture |
| Capability browser | A self-contained HTML search/filter view with no background network requests | JavaScript syntax and actual filtering logic checked; live browser layout not verified in this environment |

The lab reuses Merlin's existing artifact references, graph validator and staged-execution work. It introduces no competing scheduler, model server or vector database. The new source has scoped open licenses; those licenses do not relicense unrelated pre-existing components or referenced third-party projects.

## 2. The common module contract

A useful module is replaceable because its boundary is explicit. Each design records a purpose, version, inputs, outputs, units, dependencies, assumptions, resource budgets, failure domains and acceptance observations. A module can represent a physical part, software stage, geometry operation or data artifact. These categories share bookkeeping, but their validation methods remain different.

For a storage design, the interfaces include USB host/device roles, Ethernet peers, power demands and declared supply limits. For a procedural world, the interfaces include a seeded heightfield, instance placement, materials, a camera, an export profile and measured geometry. The common manifest points to the detailed model rather than copying and maintaining another configuration.

Use these questions at every replacement boundary:

1. What exact value, file, signal or physical interface enters and leaves the module?
2. Which units, coordinate conventions, schema revision and tolerances apply?
3. Which assumptions are supported by measurements, and which are still proposals?
4. What happens when this module is missing, late, malformed or unavailable?
5. Which result would show that a replacement is better for this task?

Evidence must remain specific. A structurally valid manifest does not prove a design works. A visually convincing render does not establish mechanics or thermal behavior. A tested numerical model does not establish actual drive reliability. These distinctions make it possible to extend the same design book into electronics, CAD, controls, robotics, business tools or interactive worlds without making a universal-validation claim.

## 3. The 1,000-capability tree

The atlas has twenty domains, each with ten clusters of five concrete outcomes. It includes modular systems, durable execution, storage, data retrieval, networking, model evaluation, software verification, research, mathematics, CAD, electronics, controls, simulation, business operations, product design, geometry, game worlds, narrative, media and governance/resource accounting.

Every entry has a stable ID, outcome, dependencies, adoption trigger, proposed acceptance target, source-family leads, license status, maturity stage and resource estimate. All actual RAM, download, CPU, GPU, latency and monetary values remain unknown until measured. Ordinal footprint bands are planning estimates, not actual consumption.

The first twelve candidates are deliberately foundational:

| Order | Candidate |
|---:|---|
| 1 | Check declared content scope before artifact writes |
| 2 | Pin an exact artifact version by its hash |
| 3 | Resume a staged run from a canonical checkpoint |
| 4 | Promote only results accepted by a deterministic checker |
| 5 | Compare a staged workflow with the same direct baseline |
| 6 | Retrieve an exact episode from a film-roll frame |
| 7 | Bound calls while keeping unknown usage explicit |
| 8 | Reject results from a superseded worker |
| 9 | Author a bounded world brief |
| 10 | Record primary-source identity and capture scope |
| 11 | Describe world entities and references |
| 12 | Generate a small deterministic heightfield recipe |

These are candidates, not twelve newly installed powers. Ten catalog entries refer to existing source and scoped local evidence, twelve are proposed small trials, and 978 are eventual designs. Some existing demonstrations cover a narrower scope than a proposed catalog acceptance target; they are not silently promoted to full validation.

The rank combines editable preferences for usefulness, reuse, present demand, testability and reversibility, with penalties for footprint, implementation effort, maintenance and uncertainty. A bounded bonus accounts for enabling other domains, maturity and starter status. The next eligible item is the highest-scoring one whose prerequisites have already appeared. This produces a practical dependency order, not an objective ranking of the world's best technology.

Do not install a tool merely because it appears in the catalog. Start with a baseline and one addition. Retain the addition only when a matched trial meets its acceptance condition or resolves a documented need. The catalog is also an inventory of reasons to defer work.

## 4. Six drives, one small box, and a network

### Feasible architecture

A charging-only block does not combine storage data. A powered **USB data hub** or suitable drive enclosure can connect several storage devices to a host computer. An independent storage node adds a mini computer and a network connection; a direct enclosure can use an existing client computer without the extra mini computer. USB-IF distinguishes charger, hub, host and device roles and identifies 5, 10 and 20 Gbps USB 3.2 signaling rates. [S1–S2]

Parallel attachment supplies more devices and possibly more aggregate local capacity. It does not multiply a shared upstream link. A host computer is also not automatically a USB mass-storage peripheral: Linux's gadget documentation requires an appropriate USB Device Controller for device-mode behavior. [S3]

The software model is a read tree: drive branches converge at their hub and host, then reach a client directly or through Ethernet. It computes a shared-path throughput bound rather than summing six headline drive speeds. It rejects incompatible port roles, disconnected paths, reused ports, invalid units and unsupported power arrangements.

### Explicit default assumptions

The example uses six hypothetical 2 TB SSD/bridge modules. Each is assigned a 500 MB/s read limit, 4.5 W peak and 2 W average DC demand. USB payload efficiency is assumed to be 0.70; Ethernet efficiency 0.90. The shared USB upstream is 5 Gbps. These values are editable assumptions, not measurements or specifications for selected products.

Three whole-device pairs model two retained copies. A pair's useful capacity is limited by its smaller drive. With equal 2 TB devices and an assumed 20% operating reserve:

**12 TB raw → 6 TB after paired copies → 4.8 TB planning capacity.**

With six 1 TB devices, the same calculation yields 2.4 TB. Neither case credits compression. Filesystem/index overhead is unknown. TB means decimal bytes.

### Calculated read bounds

| Scenario | Raw shared-path ceiling | Assumed payload bound | Optimistic minimum for one delivered 4 TB read |
|---|---:|---:|---:|
| Direct USB 5 Gbps enclosure | 625 MB/s | 437.5 MB/s | 2.54 hours |
| Mini node, 1 GbE | 125 MB/s | 112.5 MB/s | 9.88 hours |
| Mini node, 2.5 GbE | 312.5 MB/s | 281.25 MB/s | 3.95 hours |
| Mini node, 10 GbE | 625 MB/s | 437.5 MB/s | 2.54 hours |

The raw rates apply signaling limits; protocol, encoding, filesystems, workloads and actual devices reduce real payload throughput. The payload column applies the declared efficiency assumptions and module limits. Time is bytes divided by an upper bound, so these are optimistic lower bounds, not forecasts. Creating replicas, writing new data, repair traffic and recovery are outside this read model.

The design decision is already useful: a faster network helps until another shared link limits the path. In this assumed design, a 10 GbE network reaches the USB bottleneck. Expanding capacity and increasing delivered bandwidth are separate decisions.

### Shared failures and operating cost

The paired copies use different drives but share their hub, supply and storage host. The model correctly marks those replicas as failing the requested independence across those domains. A two-node regression fixture separates those domains while still sharing a site. No data-center reliability is established.

Checksums can detect corruption; repair additionally needs a good copy. Mirroring current content does not retain an earlier version after an accidental deletion. OpenZFS's documentation distinguishes checksum verification and repair from redundancy, while Ceph explicitly ties distributed redundancy to selected failure domains. [S4–S5]

Under the declared constant-duty power assumptions, the direct enclosure uses an estimated 16.47 W average at the wall, and the mini-node scenarios 29.80 W. At a hypothetical USD 0.15/kWh, annual energy is approximately USD 21.64 and USD 39.16 respectively. Client-PC energy is excluded. Network scenarios deliberately use the same assumed power to isolate their bandwidth difference; actual 1, 2.5 and 10 GbE equipment need not consume the same energy.

The model checks supply and per-port budgets. It does not simulate heat flow, startup transients, cable loss, flash endurance, controller behavior or physical power safety. The enclosure still needs dimensions, cooling design and actual component measurements before a build decision.

## 5. World Forge: one recipe, two styles

The first original scene is a **Sonoran observatory garden**: a 48 × 48 m landform, a small modular pavilion, a central instrument, a curved marked route, shared rock meshes and original succulent/agave forms. It uses the already-installed Blender 4.3.2, native Python and native rendering. No external assets, extensions or model weights were downloaded.

The editable recipe fixes the seed, units, terrain samples, foliage count, route masks, render resolution and camera scale. The daylight style uses sand, terracotta and sage; the twilight style uses indigo and mint light. Both styles preserve vertices, topology and object transforms.

| Measured property | Result |
|---|---:|
| Mesh objects / unique mesh datablocks | 321 / 79 |
| Foliage / rock instances | 160 / 90 |
| Instantiated triangles | 44,026 |
| Portable GLB size | 909,212 bytes |
| Geometry generation | 0.449 seconds |
| Two 640 × 512 previews | 4.340 and 4.267 seconds |
| Total inside-generator time | 9.556 seconds |
| Maximum GLB-versus-Blender bounds difference | 4.42 × 10⁻⁸ m |

These are one local run's observations, not hardware-independent performance guarantees. Peak memory was not measured. The exact final previews were inspected. A fresh Blender process reproduced the geometry signature and a byte-identical GLB. Pixel identity across devices or versions is not promised.

The plant-origin exclusion masks pass their checks; full foliage-shape collision clearance has not been tested. The scene is generated geometry and lighting, not an ecological, structural or physics simulation. A game-engine import, controller and collision setup remain future capabilities.

### Twelve design recipes

| Recipe | Useful next experiment | Current state |
|---|---|---|
| Sonoran observatory garden | Same geometry in two styles; stable regeneration and export | Bounded native variant built |
| Forest research trail | Shared trees, slope masks and a clear route | Proposed |
| Crystal cavern atlas | Interior silhouettes, readable navigation and material variants | Proposed |
| Floating archipelago | Terrain islands and bounded bridges | Proposed |
| Modular maker district | Reusable building modules and consistent connection dimensions | Proposed |
| Hex-biome map | Tile adjacency, typed biome data and matching boundaries | Proposed |
| Ring garden | Torus coordinates with seam and placement tests | Proposed |
| Stylized reef | Instancing, palettes and controlled visual density | Proposed |
| Snow ridge and detail levels | Compare lower-detail exports against a geometry/error budget | Proposed |
| Retro-future city | Reusable streets, facades and lighting recipes | Proposed |
| Modular handling cell | A declared rigid-body experiment with analytical controls | Proposed |
| Walkable portal museum | Godot import, movement and portal-state semantics | Proposed |

The separate world-research document gives concrete acceptance conditions and resource estimates for each proposal. Native Blender is sufficient for this first sample. A.N.T. Landscape and Sapling Tree Gen are candidates when their supported Blender versions and output terms fit a real task. Material Maker can supply reusable material graphs; Godot can supply an interactive runtime. They are not installed or qualified by this release. [W1–W5]

## 6. Efficient data types with measurable error

The terrain experiment compares a 65,536-sample float32 heightfield with a uint16 derivative. Metadata retains units, shape, scale, offset, source identity and a reconstruction-error bound. The exact float32 master remains available.

For an assumed representable range of 0 to 256 metres, uniform 16-bit quantization has an ideal half-step error bound of approximately 1.953 mm. The measured maximum error on this fixture was 1.9531 mm, below the scenario's explicitly assumed 1 cm display tolerance.

| Representation | Retained bytes for that comparison |
|---|---:|
| Exact float32, ordinary zlib compression | 226,825 |
| Quantized uint16, zlib plus derivative metadata | 123,678 |

The derivative is **45.5% smaller** than the exact compressed baseline. That reduction is lossy and task-dependent. Retaining the master and all experimental variants currently uses **743,719 bytes**, so the experiment does not claim net reclaimed storage. Encoding took approximately 12.24 ms and decoding 3.34 ms in one local run; process peak memory was not measured.

This is ordinary bounded quantization, not a new fundamental codec. The earlier film-roll prototype addresses exact indexed episodes; this derivative experiment addresses tolerated numerical loss. An accordion interface can expose metadata, summaries, derived previews and exact sources without confusing them. Independently decodable frames and seek tables are also established storage techniques; the Zstandard seekable format is a relevant baseline. [D1]

Glyphs can make a recipe concise: `T(seed, width, samples)` for a heightfield, `S(mesh, mask, density, seed)` for instances, and `V(artifact, criteria)` for a check. Each symbol must retain a text identifier, units and executable semantics. A speculative mathematical notation earns adoption by simplifying a defined task or improving a matched result. A novel symbol alone supplies no extra compression, memory or compute.

## 7. Make long work productive

Use time for useful stages: draft a brief, create a low-resolution candidate, check it, save an exact reference, then refine the accepted design. Each stage should have an identity, deadline, cost/resource record and a resumable checkpoint. Reopen the same recorded attempt where supported instead of launching duplicates after losing a handle.

Scheduling preferences can favor low-priority execution, CPU-friendly recipes, smaller batches or deferred high-quality renders. Deliberate idle delay does not improve reasoning. A provider timeout remains a failed or incomplete attempt even when the overall project is intended to take hours or days.

Start with direct computation or one configured model. Introduce additional models only for a named experiment with matched inputs, an independent checker and total communication/verification cost. Model agreement can reflect a shared error. Model files stored in Drive do not supply the RAM, GPU memory or electricity needed to run them. Open source and no license fee also do not imply free inference infrastructure.

The earlier durable workflow supplies canonical artifact references, stage checkpoints, lease fencing and explicit unknown usage. Its local overhead is measurable; its benefit is recovery and auditability. It does not prove that a mixture of models outperforms a simpler route. The insect-inspired sparse-memory trial likewise remains an experiment, not a simulated complete fly/ant nervous system or evidence of consciousness.

## 8. Adoption order and the next useful measurements

The first productive direction is the world recipe: it already works with available software and produces inspectable, editable artifacts. The storage lab supports choosing hardware later, once an actual workload and budget exist. It can reject inconsistent assumptions today without purchasing equipment.

Next add one scene requirement that exposes a limitation: a clear walking route with shape-level collision checks, an alternate terrain parameterization, or a small interactive import. Compare that addition with the current recipe and retain its exact evidence. Keep every extra application optional until the current tool fails a stated need.

For hardware, the first physical trial should involve selected actual components and a small disposable-file copy/hash test, followed by real topology, sustained I/O, power and temperature measurements. The published research describes that future experiment. No physical test, format, RAID change or large transfer has been performed by this lab.

## 9. Open-source and commercial-use scope

Original catalog metadata, storage calculations, data-representation code, common manifests and authored documentation have a scoped MIT license. The Blender Python generator is GPL-3.0-or-later, with the full license text included. Original generated scenes, previews and recipe assets have a separate permissive scope. Blender's published guidance distinguishes software/API scripts from artwork produced with Blender. [W1]

Referenced projects retain their own licenses. Source-code licensing, model-weight licensing, training-data rights, generated-asset rights, hosted-service terms and trademarks are separate questions. A catalog entry is not clearance to sell every output from the linked project. Review a selected version before acquisition and preserve its license and provenance with the recipe.

## Primary sources and local evidence

- **S1:** [USB-IF, USB-C Product Matrix](https://www.usb.org/sites/default/files/USB-C%20Product%20Matrix%202022%2008%2003.pdf) — charger, host, hub and device role distinctions.
- **S2:** [USB-IF, USB 3.2](https://usb.org/usb-32-0) — published signaling rates and lowest-common-capability behavior.
- **S3:** [Linux USB gadget configuration](https://docs.kernel.org/usb/gadget_configfs.html) — device-mode controller and function requirements.
- **S4:** [OpenZFS checksums](https://openzfs.github.io/openzfs-docs/Basic%20Concepts/Data%20Storage/Checksums.html) — integrity verification and repair context.
- **S5:** [Ceph erasure coding](https://docs.ceph.com/en/tentacle/rados/operations/erasure-code/) — redundancy overhead and failure-domain configuration.
- **W1:** [Blender license](https://www.blender.org/about/license/) — software, API-script and artwork distinctions.
- **W2:** [A.N.T. Landscape](https://extensions.blender.org/add-ons/antlandscape/) — terrain generator and compatibility/license listing.
- **W3:** [Sapling Tree Gen](https://extensions.blender.org/add-ons/sapling-tree-gen/) — foliage generator and current compatibility/license listing.
- **W4:** [Material Maker](https://github.com/RodZill4/material-maker) — procedural material graph tool.
- **W5:** [Godot](https://github.com/godotengine/godot) — interactive world runtime.
- **D1:** [Zstandard seekable format](https://github.com/meta/zstd/blob/dev/contrib/seekable_format/README.md) — independent frames and seek table.

The package's `storage/REPORT.md`, `storage/RUN_RECORD.json`, `world_forge/metrics.json`, `world_forge/glb_validation.json`, `world_forge/reproducibility.json`, `data_types/REPORT.json` and `capabilities/validation.json` provide the local evidence behind the numerical and implementation claims. `research/World_Forge_Research.md` and `storage/RESEARCH.md` retain the broader source comparisons and proposed experiments.
