# Merlin capability tree: 20-domain proposal and first 30 leaves

This is an inert design catalog. The target is exactly 1,000 distinct future capability outcomes; the starter set is at most 12. No hardware is assumed owned. No capability becomes installed or validated because its source family is documented.

## Domain boundaries

| Domain | Owns | Excludes |
| --- | --- | --- |
| Modular systems and interface contracts | Requirements, interfaces, compatibility, component boundaries and trade studies. | Implementation belongs to the relevant software, CAD, electronics or network domain. |
| Durable orchestration and bounded experiments | Request identity, staged execution, checkpoints, leases and experiment run control. | Scientific methods belong to research/math; runtime security policy belongs to governance. |
| Exact memory, storage and archives | Canonical bytes, versions, independent frames, retrieval by identity, transfer and restoration. | Content interpretation/search belongs to data; hardware topology belongs to networks/systems. |
| Data intake, retrieval and knowledge | Parsing, normalization, indexing, query ranking and structured knowledge records. | Exact storage is storage; assessing scientific claims is research. |
| Networks and distributed communication | Transport paths, services, messaging, topology, synchronization and network simulation. | Local durable job ownership belongs to execution; purchasing and security policy belong to governance. |
| Open models, inference and compute fit | Model artifact selection, inference configuration, context/memory and task routing. | Quality benchmarks belong to software/research; model cards do not establish local qualification. |
| Software engineering and verification | Source changes, program contracts, debugging, builds, tests and deterministic checks. | Long-run orchestration is execution; production security permission is governance. |
| Research, evidence and scientific critique | Question formulation, primary-source capture, claim/method review and supported synthesis. | Numerical estimators belong to math; dispatching experiment runs belongs to execution. |
| Mathematics, statistics and decisions | Exact calculations, numerical analysis, statistical inference and uncertainty propagation. | Domain physics models belong to simulation; financial operations belong to business. |
| Mechanical CAD and manufacturing planning | Dimensioned solids, mechanisms, fit, drawings, fabrication files and manufacturability. | Artistic terrain/meshes belong to geometry; structural/thermal solving belongs to simulation. |
| Electronics, embedded design and instrumentation | Low-voltage circuit models, schematics, PCB checks, firmware contracts and sensor readout. | Control laws belong to controls; this roadmap provides no real-world safety certification. |
| Controls, robotics and motion planning | Simulated plant control, kinematics, estimation, navigation and bounded robot behavior. | World-game rules belong to worlds; hardware actuation requires separate later qualification. |
| Scientific and environmental simulation | Explicit mathematical models of mechanics, fields, fluids, energy, ecology and populations. | Aesthetic noise is geometry; a simulation is not empirical or engineering validation. |
| Business operations and financial scenarios | Synthetic operational records, cash-flow models, inventory, services and decision scenarios. | Marketing/product discovery belongs to product; no legal, tax or investment certification is implied. |
| Product design, usability and accessibility | User needs, product flows, information design, accessibility and measured product decisions. | Rendering/media assets belong to media; implementation belongs to software. |
| Terrain, procedural geometry and world assets | Seeded artistic geometry, foliage, scattering, PBR assets and scene interchange. | Physical models are simulation; gameplay rules are worlds; dimensioned engineering parts are CAD. |
| World behavior, game systems and agents | Spatial world state, interactions, navigation, economies, quests and simulated agents. | Lore/narrative content is narrative; general robotics is controls; visual assets are geometry. |
| Narrative, language and world lore | Creative briefs, story structure, characters, cultures, dialogue and continuity. | These are authored creative artifacts; empirical cultural/scientific claims belong to research. |
| Rendering, audio and media production | Cameras, lighting, image/audio sequences, editing, captions and export verification. | Asset modeling is geometry; narrative content is narrative; no tool is activated by this catalog. |
| Security, reliability and resource governance | Content gates, permissions, privacy, operational observability, budgets and adoption evidence. | This is a control layer; it does not replace qualified security providers or professional safety review. |

## First 30 concrete capabilities

Each acceptance condition below is a proposed target. Existing local test evidence is separate in the JSON. Resource bands are qualitative, unmeasured design estimates; actual RAM, storage, latency and money remain null.

| Rank | Capability | Stage | Starter | Proposed acceptance target |
| --- | --- | --- | --- | --- |
| 1 | Reject unsupported content-class labels before artifact writes | available_now | yes | For public/synthetic/private/business/unqualified labels, accept only the first two and create zero artifacts for rejected labels |
| 2 | Pin an exact artifact version by SHA-256 | available_now | yes | Write versions A and B; the original reference must still return A and reject a one-byte corrupted blob |
| 3 | Resume a staged run from its canonical checkpoint | available_now | yes | Reconstruct the controller between three stages; finish each exactly once and retain all three result references |
| 4 | Promote only deterministically checked evidence | available_now | yes | A correct integer-square fixture is promoted, an incorrect one rejected, and self-asserted verified output rejected |
| 5 | Compare a durable workflow with the same direct computation | available_now | yes | Both variants return identical payloads; report timing scope, complete retained-file bytes and unknown infrastructure cost |
| 6 | Retrieve an exact synthetic episode from a film-roll frame | available_now | yes | All empty, Unicode, duplicate and incompressible fixtures round-trip exactly; altered frame bytes are rejected |
| 7 | Enforce bounded calls while preserving unknown token and cost usage | available_now | yes | Reject finite token budget with no enforceable ceiling; unmetered token/cost totals stay null; late results never complete |
| 8 | Reject a superseded worker result | available_now | yes | Expire worker A, claim B, then submit A: reject A without publishing an accepted artifact and allow B |
| 9 | Record primary-source identity and capture scope | trial_candidate | yes | Five public-source entries must each identify publisher and supported claim; absent revision is null, never invented |
| 10 | Author a world brief with explicit design constraints | trial_candidate | yes | The brief includes setting, scale, playable actions, aesthetic rules and five falsifiable production constraints |
| 11 | Describe a world using typed entities and references | trial_candidate | yes | A 20-entity fixture has unique IDs, no dangling links and an acyclic parent tree; malformed references are rejected |
| 12 | Generate a small deterministic heightfield recipe | trial_candidate | yes | Two runs with the same seed/config yield the same height hash; all heights are finite and within declared relief |
| 13 | Retrieve episode metadata with a deterministic lexical baseline | available_now | no | A fixed 12-query synthetic corpus returns the same ranking across reopen; report recall separately from compression savings |
| 14 | Resume an immutable upload from its acknowledged offset | available_now | no | A fake transport interrupts twice; resumption sends only acknowledged-following bytes and rejects impossible offsets or changed hashes |
| 15 | Specify a custom module's inputs, outputs and invariants | trial_candidate | no | A three-port storage/compute module declares direction, units, bounds and at least one rejection case for every port |
| 16 | Calculate a storage-to-client throughput upper bound | trial_candidate | no | For five synthetic paths, the bound equals the minimum rated link after consistent bit/byte conversion; never label it measured throughput |
| 17 | Model synthetic business cash runway | trial_candidate | no | A 12-month fixture reconciles opening plus inflows minus outflows to closing cash each month; unknown cash items remain explicit |
| 18 | Validate a CSV against a declared table contract | trial_candidate | no | A fixture with Unicode, missing values, duplicate headers and invalid units preserves valid rows and reports every malformed row |
| 19 | Propagate uncertain component values through a formula | trial_candidate | no | For five monotone synthetic formulas, computed bounds contain corner evaluations and unknown inputs prevent a false point estimate |
| 20 | Test one product flow against a task script | trial_candidate | no | Three synthetic walkthroughs each record success, errors and blocking step without substituting preference for task completion |
| 21 | Map research claims to supporting and conflicting evidence | trial_candidate | no | Ten public claims each cite a source span or are explicitly unsupported; a conflicting source is retained rather than dropped |
| 22 | Build a module compatibility matrix | trial_candidate | no | Ten synthetic pairings include unit, protocol and range mismatches; unknown evidence never becomes compatible |
| 23 | Tune a PID controller on a declared simulated plant | planned | no | Compare the same plant and disturbance using baseline and tuned parameters; report overshoot, settling criterion and saturation violations |
| 24 | Simulate a low-voltage RC step response | planned | no | For R=1000 ohms and C=1 microfarad, sampled response agrees with the analytic curve within a declared tolerance and unit checks pass |
| 25 | Exclude procedural instances from protected routes | planned | no | For ten seeded scatter trials, zero instance bounds intersect the declared path buffer |
| 26 | Analyze a synthetic packet trace for loss and reordering | planned | no | An authored 100-packet trace with three drops and two swaps reports those events exactly and does not invent wall-clock latency |
| 27 | Simulate a lumped thermal module model | planned | no | Zero-power and constant-power fixtures match analytical limits; energy residual and timestep sensitivity are reported |
| 28 | Parameterize a small module enclosure | planned | no | Three dimension variants remain closed solids and retain declared minimum wall and connector clearance; no fabrication certification claimed |
| 29 | Create a reproducible reference lighting rig | planned | no | Two rerenders preserve camera/exposure settings; a neutral test object has no clipped diagnostic patch under the declared threshold |
| 30 | Qualify one small model on a fixed task fixture | planned | no | Use the same 20 public fixtures; record exact model revision, unknown usage, correctness, latency and peak memory before any upgrade |

## Ranking and evidence

The scorer reuses Merlin's canonical capability graph validator. It rejects duplicate IDs/titles/semantic keys, missing dependencies, cycles, more than 12 starter capabilities, and starters whose prerequisite closure exceeds that set. A complete catalog additionally requires 20 domains, 10 clusters/domain and 5 leaves/cluster.

The score makes our editorial preferences inspectable. Higher usefulness, reuse, present demand, testability and reversibility help; estimated footprint, implementation effort, maintenance and uncertainty reduce priority. It does not claim that a higher score has a measured monetary return. Human review is still required to detect differently worded conceptual overlap.

Every leaf separates implementation maturity, recipe validation, model validation, production qualification, source-family evidence and selected-implementation licensing. The current public source revision for newly authored Merlin recipes is pending publication; no exact public permalink or license verification is invented.
