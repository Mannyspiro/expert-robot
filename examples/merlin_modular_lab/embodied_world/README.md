# Merlin Embodied World — a small playable workshop

This module turns the original Sonoran World Forge scene into a playable research workshop. Merlin has an original 1.6 m robotic-mage body, a third-person player controller, and structured observations of simulated motion, contact, light, energy and temperature. Three visible bots carry out one bounded project: survey candidate sites, assemble a solar module and verify the result.

The world is deliberately small. The local controller and experiment run without an LLM. New model inference is currently blocked by the commercial-use and cost policy in both the browser and the Site relay before queue insertion. The world remains playable locally. Its assets and renderer require no model weights or external asset libraries; the separate model archive pilot is described below.

## Current status and policy

The existing owner-only Production Site is **published at v23**, from commit `342a4ccc31bbed0a16475e68d26de05869653a9a`, with its MCP capability present. Publication is separate from native model health or inference qualification. The earlier native text run failed after about 120 seconds; its root cause remains unknown. Current inference refusal is an intentional policy decision, not a diagnosis of that earlier failure.

Only the exact pinned MIT/Apache-2.0 archives in `model_policy/policy.json` are eligible: DeepSeek-V4.1-Flash-1017, Qwen4-35B-A3B-FP8 and the Qwen3-0.6B Q8 pilot. Custom-license models and unreviewed releases are excluded, even if a historical benchmark comparison ranks them highly. All inference is disabled until a separately trusted host, model identity, resource budget and cost qualification exist. A caller-supplied Boolean cannot provide that qualification.

The cap on **new external spend is $0**. Unknown or nonzero cost estimates are refused. An explicitly declared zero estimate is an admission condition, not a provider billing receipt or independent billing enforcement. Permissive model licenses do not make storage, electricity or compute free. [Current model policy](model_research/CURRENT_POLICY.md) distinguishes the active rules from the earlier research snapshots.

The user reports **5,000,000,000,000 bytes available** and, separately, **14 GB used**. These are user-reported planning inputs, not verified provider quota. Do not subtract the used figure from an amount already reported as available. Live archival still requires the authenticated provider's quota check before writes.

## Run the portable world

From the repository root:

```sh
python -m http.server 8765 --directory examples/merlin_modular_lab/embodied_world
```

Open `http://localhost:8765/web/` in a browser. The package contains the exact original GLB files. Use **Enter the world**, move with WASD or the arrow keys, hold Shift to run, drag to orbit and scroll to zoom. The on-screen direction buttons also work with touch. Overview frames the workshop; Wave plays the authored two-second gesture.

**Start the power project** activates Scout, Mason and Gauge. They travel to actual simulation positions. Scout evaluates three sites using a declared light/clearance/cable-length preference. Mason completes the foundation, frame and panel stages only after the modeled work is supplied. Gauge checks stage completion, placement, the electrical account and output uniqueness. A successful project activates the additional panel and retains its survey, construction and checks in an artifact.

The team is a deterministic software experiment. It does not independently browse, run external code, manufacture hardware or perform LLM research. Its source and results are useful starting points for adding separately qualified workers.

## Body feedback and homeostasis

The simulation exports readings with units and `source: simulation`. Internal electrical energy and temperature affect the controller. Manual controls let the player request charging, shade or rest; a local homeostasis controller can also choose these actions based on declared thresholds. Manual input overrides automatic travel.

The body uses a horizontal collision proxy and bounded speed. Feet follow the exported terrain, pavilion surfaces and paver-top proxies. Vegetation remains scenic, the terrain edge is bounded, and this is not a full rigid-body or biomechanical simulator. Walk and Wave are authored rigid-node clips, not learned locomotion.

Temperature follows a declared lumped heat-capacity model with ambient exchange, solar heating and a fraction of operational power becoming heat. The thermal model is separate from the electrical ledger. Heat cannot create electrical energy in this implementation. Fatigue is a small activity accumulator used by the controller; none of these numbers establishes subjective feeling or consciousness.

`ingestSensorSample` is a typed future adapter for temperature, light, contact and velocity. It preserves source labels and sequence numbers. `hardware_unverified` samples are retained separately and cannot inject energy or alter authoritative state. The current model-prompt path and Forge importer refuse those hardware-labeled samples. No physical sensor or actuator is connected.

## Environmental electricity

The assumed base panel area is 0.45 m². A completed module adds 0.35 m². The model uses 1,000 W/m² reference irradiation, 22% panel conversion and 90% controller efficiency; sunlight scales the input. These values are scenario assumptions, not measurements of a proposed apparatus. Panel geometry in the browser reflects the modeled area.

The station begins with explicitly declared stored energy. It supplies base electronics, the bots' idealized power bus and the charging pad. The pad is bounded at 80 W input and 72% delivered efficiency. At that bound the body receives 57.6 W; transfer loss is 22.4 W. The proximity test is a toy control abstraction, not an electromagnetic coupling calculation or a safe hardware design.

The account conserves incident solar energy plus initial stored energy against current storage, panel/controller losses, overflow, loads, body consumption and wireless loss. There is no electrical supply without a source or stored energy. The model tracks saturation and curtailment rather than allowing a full battery to create capacity.

Tesla-inspired wireless delivery is represented as transfer from a known source. Existing wireless-power research, including ORNL's demonstrations, motivates that architecture. Its measured apparatus results are not substituted for this toy model's parameters.

## Slow work that remains useful

Simulation time can run at 1×, 4× or 12×. Slower work is supported through explicit state, saved progress and reviewable outputs, not artificial waits. Hidden tabs stop advancing the world. Paused scenes stop redrawing until the view or state changes.

**Save here** writes a checkpoint to this browser. **Export** creates a JSON envelope for Drive or Forge. **Import file** and **Restore saved** verify the exact UTF-8 payload SHA-256 and validate state invariants before replacing the current world. Restoration pauses for review. Renderer-only animation timers reset; authoritative work progress is restored.

SHA-256 detects changed bytes; it does not authenticate the author. A self-consistent imported simulation is still a simulation claim. Do not use it as proof of physical construction, qualified performance or permission to promote production source.

The hosted **Ask for a next action** control is disabled under the current policy. The Site `callTool` boundary independently refuses new inference requests before inserting work into the native queue, so bypassing the browser control does not enable inference. Status, read and cancellation routes remain available. The existing adapter retains exact run IDs through reload, bounds polling/cancellation and accepts only supported action names with 1–30 simulated-second durations; those mechanisms do not override the policy.

A standalone static server has no native relay. The earlier live text test failed after about 120 seconds, with the cause still unknown. A separate historical Production Merlin literature retrieval completed, and retained provider responses passed hash recomputation. These historical responses do not establish model/license/cost qualification or successful model-controlled movement.

## Reuse Merlin Forge

The canonical source is `python/merlin/virtual_repository.py` in `Mannyspiro/expert-robot`. It already provides SQLite content-addressed files, commits, branches, internal pull requests, protected checks, backup and a leased CI queue. The adapter here imports into an isolated synthetic lab using that class unchanged.

```sh
cd examples/merlin_modular_lab/embodied_world
python forge/import_checkpoint.py evidence/demo_checkpoint.json \
  --database local-data/world.sqlite \
  --backup local-data/world-checkpoint-001.sqlite
```

When using the standalone Drive package, also pass `--merlin-source /path/to/expert-robot`. The adapter refuses unrelated databases, validates the shared world contract, commits the exact checkpoint and artifact bytes on a content-addressed branch, opens an internal PR and verifies the backup. Repeating the same import reuses its records. `main` remains protected and unchanged.

The browser-produced completed checkpoint was imported and replayed successfully. No production Forge executor was connected, no CI jobs or signed check receipts were fabricated, and no protected branch was merged. Local review records remain `UNVERIFIED` for production promotion.

## Resource evidence

The original world is 909,212 bytes and the avatar is 535,736 bytes: 1,444,948 bytes together. The avatar contains 12,066 triangles, 63 rigid meshes and two real animation clips. Blender 4.3.2 built it; the exact GLB also imported and animated in Godot 4.7.2.

The renderer uses WebGL2 where available. A software Canvas2D fallback projects the same 3D assets, uses a 25×25 display terrain mesh and painter sorting, and retains the original 97×97 terrain for foot height. This trades visual precision for broader compatibility. The browser QA environment did not expose WebGL2; actual interaction was checked through the software path. The WebGL2 path has source/math checks but no successful GPU browser run in this environment.

Observed software-render CPU times were roughly 29–37 ms during the refined active-browser test, with a slower first frame. These are descriptive observations, not a stable FPS guarantee or GPU timing. No new runtime npm dependencies were added.

The deterministic Node demo completed 93.4 simulated seconds, three surveyed sites, three construction stages and one artifact in a measured 93.10 ms wall time, including validation and checkpoint round trip. Process CPU was 132.43 ms and process peak RSS was about 56.6 MB. RSS includes the runtime; this is not the browser's memory footprint. The electrical residual was about 5.42 × 10⁻¹⁰ J.

`core/benchmark_results.json` compares a 10,000-tick idle baseline and one project in separate processes. These single samples report 62.29 versus 74.76 ms wall time, 113.20 versus 125.61 ms CPU, and 58.38 versus 60.73 MB process peak RSS. The project yields an artifact and a larger checkpoint. Host electricity, monetary cost, model resource use and browser peak memory were not measured.

## Verification

Run the focused code checks:

```sh
node --test core/world.test.mjs tests/renderer-model.test.mjs replays/replay.test.mjs
python -B -m unittest discover -s forge -p 'test_*.py'
```

The current core suite has 21 tests, the renderer/model boundary suite has eight and replay has 14: **43 tests** across those three suites. The canonical Forge adapter has 13 separate tests. Cases cover collision and diagonal movement, thermal inertia, zero-source power, capacity/overflow, source labels, invalid model proposals, sensor quarantine, checkpoint integrity, identical continuation after a mid-build restore, inconsistent imported construction, actual Forge readback, idempotence and protected-main blocking.

The Site wrapper passed **32 tests**, including the inference-policy boundary, and its built Worker passed validation. Browser checks exercised movement, the full bot project, charging, pause, export and reload/restore. The v22 checks also exercised the Models & Cost planner with all selections, the 5 TB available input, invalid and insufficient input, reset and an actual downloaded JSON plan whose totals were checked. The world's model control was visibly disabled. These are scoped UI/source checks, not inference-host qualification; see `evidence/models_browser_review.json` and the retained test receipts.

## Grow one useful branch at a time

This module builds on the existing 1,000-capability planning tree; it does not install those capabilities. `capability_progress.json` relates current scoped evidence to existing IDs without silently changing catalog rankings or production qualification.

The next practical gains are completing a permitted archive within verified quota, diagnosing the historical text failure through an authorized status-only route, and separately qualifying a bounded local host or Forge worker before inference or production work is enabled. Dedicated terrain/foliage packages, additional model weights, networking, physical electronics and physical-sensor feedback should enter only when their use case, license and resource budget justify them. The earlier USB/shared-bus storage simulator and Drive restore tests remain separate reusable modules.

## One bounded improvement experiment

`improvement/` runs the actual core unchanged. Four first-generation threshold controllers and four bounded second-generation mutations use three search scenarios; one candidate is then frozen before three held-out scenarios. The objective is ready seconds under explicit energy, toy temperature and fatigue thresholds, subject to energy conservation, checkpoint replay and project-completion constraints.

The search winner improved the mean from 488.5000 to 494.4667 ready seconds per 500-second scenario. Every second-generation mutation tied that winner. Held-out means were 495.4333 for the baseline and 497.6667 for the candidate: **+2.2333 seconds**, below the preregistered 5-second requirement. The accepted controller remains the baseline and no production promotion occurred.

The held-out baseline left only 4.5667 seconds of mean headroom, making that 5-second gate infeasible on this set. The experiment records this limitation and leaves the gate unchanged. It demonstrates bounded parameter search and honest rejection; it does not demonstrate recursive frontier-model improvement or generalization beyond the authored scenarios.

The run completed 33 evaluations and 167,112 counted ticks within a 180,000-tick cap, including replay work. All 33 energy and checkpoint checks passed. Measured local totals were 1.1679 seconds wall time, 1.6998 seconds CPU and 124,448,768 bytes process peak RSS; retained run output was 109,480 bytes. Four focused tests and independent review passed. Local electricity and total monetary cost remain unknown. See `improvement/VERIFICATION.json` and `improvement/INDEPENDENT_REVIEW.json`.

## Research anchors and license scope

- Keramati and Gutkin, 2014, *Homeostatic reinforcement learning for integrating reward collection and physiological stability*: https://doi.org/10.7554/eLife.04811 . This is conceptual background. The implemented baseline is a rule-based controller, not a reproduction of that learning algorithm.
- ORNL's 2024 wireless-transfer demonstration: https://www.ornl.gov/news/charging-commute . Demonstrates powered transfer between engineered coils; it does not establish room-wide or source-free energy.
- WebGL implementation background: https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API . Rendering support depends on the browser/device; the fallback is separate original code.

Original web/core/adapter/checker code and generated assets are MIT under the enclosing example's license. `avatar_source/build_avatar.py` and the earlier world generator are GPL-3.0-or-later. See `LICENSE_SCOPE.md` and the enclosing `LICENSES/GPL-3.0-or-later.txt`. The adapter reuses pre-existing canonical Merlin code under that repository's existing terms; this example does not relicense it. No third-party mesh, texture or foliage library was incorporated into the world or avatar. Separately archived model files retain their pinned publisher licenses and are not relicensed as Merlin code.


## Merlin Originals: small, reproducible demonstrations

Open `replays/index.html` from the same HTTP server. Three episodes reconstruct the actual core from compact initial conditions and timed commands: a solar module completes at 93.4 simulated seconds; a low-battery avatar crosses 80% at 171.6 seconds; a power outage produces 191 zero-load-power ticks with no worker motion or work before the same project resumes. Controls include play, pause, speed, timeline/chapter seeking, current-cursor evidence and a recipe/evidence download.

The raw recipes contain 1,171, 1,198 and 1,529 bytes. They reuse 1,444,948 bytes of original GLB assets. Fourteen deterministic replay tests passed. Root browser checks exercised all three outcomes using the software renderer; GPU and mobile performance remain unmeasured. `evidence/replay_browser_review.json` records a corrected stale playback badge and the actual recheck. Agent review/resource receipts remain bound to their original measured snapshots; the delivery archive manifest binds final bytes.

`build_standalone.mjs` bundles **four standalone HTML files** using esbuild: `Merlin_World_Forge.html`, `Merlin_Originals.html`, `Merlin_Models_and_Cost.html` and `Merlin_Research_Log.html`. Pass `--esbuild=/absolute/path/to/esbuild/lib/main.js` when esbuild is not installed beside the source and `--out=/absolute/destination` to choose output. The world and gallery embed the original GLBs; episodes reuse those assets without storing MP4/video frames. Models & Cost embeds the approved registry and archive evidence links. Standalone simulation and planning remain local; model inference stays disabled under the current policy.

## Merlin Modular Interface Draft 0.1

`standard/DRAFT_SPEC.md` defines six contracts: mechanical/mounting, electrical power, data/protocol, thermal limits, identity/version/repair and evidence. The six-drive module remains an unbuilt concept. This is a proposed interoperability draft, not an ISO/IEC-recognized standard.

The executable software slice provides researcher, builder and verifier profile manifests sharing one immutable synthetic fixture and isolated state. `standard/profile_handoff.py` stages freeze, checkpoint, verification and activation with generation fencing. Twenty tests and eight independent failure probes passed; three measured handoffs preserve profile state. These results cover cooperating processes on one local POSIX store. They do not establish real USB hot-unplug safety, a bootable image, a distributed lock or production host clones.

Evidence explicitly distinguishes software tests, simulations, physical measurements and qualified assessments. Unknown hardware measurements, electricity consumption and monetary costs stay null. Adoption should begin with two independently built compatible modules and repeatable compatibility/repair measurements before expanding the catalogue.

## Model storage and business use

`model_store/restore_model.py` is the small standard-library archive-restoration tool. Eighteen tiny-fixture tests cover corruption, ordering, path safety, publication failures and idempotence. The official pinned Qwen3-0.6B Q8_0 weight file is 639,446,688 bytes. Every stored part was read back from Drive and reconstructed to its exact publisher digest. README and LICENSE were also read back and verified, bringing the **fully restored three-file pilot to 639,464,468 bytes**. This is storage evidence; no model was executed. See `evidence/pilot_documents_drive_restore.json` and the weight-restoration evidence.

The current policy permits these exact archive scopes only:

| Pinned model | License | Selected archive bytes | Current evidence |
|---|---|---:|---|
| DeepSeek-V4.1-Flash-1017 | MIT | 510,310,573,012 | 48 original weight shards plus seven inert files; full archive pending |
| Qwen4-35B-A3B-FP8 | Apache-2.0 | 60,170,449,768 | 37-file inert archive subset; not archived or qualified for inference |
| Qwen3-0.6B-GGUF, Q8_0 pilot | Apache-2.0 | 639,464,468 | Weights, README and LICENSE restored and verified; not executed |

`models/` is the original **Models & Cost** planning UI. It reads the approved registry, separates selected bytes from already verified archive bytes and treats the user-reported 5 TB as available space. Its plan download is inspectable JSON. It cannot authorize inference, install a model or spend money.

`model_stream/Stream_DeepSeek_to_Drive.ipynb` is the prepared direct-API archive route. **Dry run is the default and performs no authentication.** The exact manifest/license/cost guard runs before live authorization or transfer. The notebook requires the user's official Google authorization and an exact destination folder for live execution, then checks provider quota. Unknown quota or cost stops the operation.

The client streams payload chunks bounded at 8 MiB without a giant local weight file, keeps partial files marked incomplete, and verifies Drive size and SHA-256 before final naming. This is a payload-buffer bound, not a whole-kernel RAM bound. Active-kernel retries preserve acknowledged byte offsets. After a lost kernel, completed files are verified and skipped while the incomplete file restarts in place. **23 mock/guard tests** and a bounded public-source compatibility probe passed; an authenticated full frontier transfer is still pending. The older filesystem/Drive-mount runner's live execution route is retired. Its earlier 112.28 GB local-space requirement and executable archive remain historical evidence, not a supported alternative; see `model_research/FILESYSTEM_ROUTE_RETIREMENT.json`.

Drive supplies persistent storage, not inference RAM, GPU memory or model compute. A future inference milestone requires separately trusted host/model/resource/cost qualification before a bounded task comparison can be enabled. Historical research and custom-license comparisons remain available for context but do not broaden the active three-model allowlist.

Herdr.org is the intended inspiration. Its public landing page describes task routing, workflow memory, human gates and observability, but the inspected page exposes no source repository or license. No Herdr code was copied or installed. The local project uses original implementation and the existing canonical Merlin Forge.

## Recorded research and serial continuation

The read-only [Research Log](experiments/README.md) preserves both completed controller trials. V1 rejected a +2.2333-second gain against its unchanged five-second gate, which exceeded remaining headroom. V2's development cases saturated at 600/600 seconds, so it froze the baseline; final cases compared that baseline with itself and achieved zero gain. Neither result advances a controller or establishes model training. Exact preregistration, results, independent reviews and measurements remain in `improvement/` and `improvement_v2/`.

The current `plan.json` follows the user's one-goal-at-a-time instruction. Each completed milestone records its outcome; a concrete blocker allows the next independent ready milestone. The ranked roadmap supplies proposals, while the plan supplies current state. Research outcomes do not silently change model admission or production source.
