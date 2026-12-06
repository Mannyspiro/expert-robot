# Merlin World Forge — sourced stack and twelve recipe cards

Research checkpoint: **December 5, 2026, America/Phoenix**. Scope: public-source research and proposed reproducible scene recipes. No new software, extensions, model weights, or asset libraries were installed. Runtime inspection found **Blender 4.3.2** already installed; its use for the accompanying bounded exemplar is distinct from the newer recommended deployment pins below. Software availability does not establish a tested integration.

## Recommended smallest useful stack

Use **Blender as the authoring and rendering host**, a small pinned terrain extension and foliage extension only after a compatibility smoke test, **Geometry Nodes** for deterministic scattering, **Material Maker** when reusable texture graphs are needed, and **Godot** for interactive delivery. Keep the first world small enough to inspect and reproduce. The value is a recipe with editable source, seed, exact tools, provenance, accepted outputs and a repeatable test; a large download catalogue is not a capability demonstration.

| Role | Concrete choice | License and current evidence | Adoption decision |
|---|---|---|---|
| Host, editing, procedural geometry | Blender **5.2.5 LTS** as a prospective deployment pin; existing **4.3.2** for the current example | Official release page reports 5.2.5 updated November 24, 2026. Blender source defaults to GPL-2.0-or-later; distributed binaries use GPL-3.0-or-later with bundled components. Artwork is not automatically GPL. [B1–B2] | Do not upgrade a working runtime during a scene task. Qualify the chosen host/extension pair separately. |
| Dedicated terrain | **A.N.T. Landscape 0.2.0** | GPL-2.0-or-later; listing says Blender 4.2 LTS and newer. Official listing explicitly describes limited support, with an older release. [T1] | Lightweight starting generator; retain native heightfield generation as the deterministic fallback. Do not describe its noise presets as erosion physics. |
| Dedicated foliage | **Sapling Tree Gen 1.2.0** for Blender 5.2+ | GPL-3.0-or-later; official listing reports November 21, 2026. Its 1.0 rewrite added live Geometry Nodes trees and revised wind/rigging. The version-history search snapshot lagged the current listing; pin the downloaded package checksum before use. [F1–F2] | Suitable current foliage candidate on the matching host. Not compatible with the currently installed 4.3.2 exemplar. Start that example with original procedural plants. |
| Placement, masking, instancing | Built-in **Blender Geometry Nodes** | Blender component. Distribute Points on Faces exposes a seed and surface sampling; Instance on Points supplies shared geometry. [G1] | Essential. Keep instances until a tested export requires conversion. Explicit height, slope and path-clearance masks are easier to validate than an opaque “biome” score. |
| Preview and final renderer | **EEVEE / Cycles**, included in Blender | EEVEE targets interactive raster rendering; Cycles uses path tracing. Standalone Cycles source is Apache-2.0; that does not change the Blender binary’s license. [B2, R1] | EEVEE for iteration if the runtime supports it; bounded CPU Cycles is a portable headless fallback. No external renderer needed initially. |
| Procedural materials | **Material Maker 1.8** | MIT unless a file says otherwise. Release dated October 25, 2026; commit pin `7d6daae3c74c09720afe4138ce09699ab3591ce1`. Export materials/maps into the chosen runtime. [M1–M2] | Add after the first world works with native Blender shaders. Bake explicitly identified PBR maps for glTF portability. |
| Interactive world | **Godot 4.7.2-stable** | MIT; release dated August 18, 2026; commit `ed1daf0bf001b61586d9930840f2f1394092c079`. The game’s assets remain separately licensed. [I1–I2] | Export a `.glb` first, inspect scale/material/collision behavior, then add movement and interaction. Blender procedural shaders and physics settings do not automatically become game behavior. |
| Small initial assets | **Poly Haven, ambientCG, Kenney** | Official asset policies are CC0. Individual download provenance must still be retained; website logos, code, API use and third-party assets are distinct. [A1–A3] | Download only assets actually referenced by a recipe. For the first exemplar use original geometry and no external assets. |

### Candidates to keep optional

| Candidate | Evidence / maintenance signal | Appropriate use and limit |
|---|---|---|
| **Instant Meshes** | BSD-3-Clause text; default-branch revision `7b3160864a2e1025af498c84cfed91cbfb613698`, last commit November 3, 2019. [O1] | Optional retopology utility, not a core dependency. Older maintenance means modern platform compatibility needs a smoke test. A recent web crawl is not recent code maintenance. |
| **MeshLab** | GPL-3.0; latest API-reported release `MeshLab-2025.07`; default branch `71e7b0b53cd98f520f84cb17b31bac6f1ef947cc`, July 24, 2026. [O2] | Useful for inspection, simplification and mesh repair. Add only when a concrete mesh-quality issue needs it. |
| **Infinigen** | Main repository BSD-3-Clause; separate `infinigen_gpl` repository is GPL-3.0. Head `53033dd55c7191cbc436be6ffbb63c026935a509`, November 11, 2026. GitHub latest-release endpoint reported `2.0.0a5` (November 5); the alpha-looking version is not treated as a production qualification. [O3] | Heavy procedural scene variation and synthetic data generation. Isolate versions/dependencies and review GPL components and external assets. Prefer its documented minimal installation when later authorized. |
| **BlenderProc** | GPL-3.0. Head `76bd8b82ee19489843578ff045298642197bf883`, January 7, 2026; latest release endpoint `v.2.8.0`, October 22, 2024. [O4] | Camera sampling and RGB/depth/normal/segmentation datasets. Useful after a scene exists; not necessary to build an interactive world. Supported datasets have their own licenses. |
| **friggog/tree-gen** | README says source GPL-3.0, but generated models exclude **direct sale as assets** from its stated unrestricted uses. README blob `85a5da1e9dc28b9ef821cffd4175d825b0f4e843`. [F3] | Do not treat this as an unrestricted asset-product generator. Prefer original authored plant parameters for the starter. Sapling’s current listing credits tree-gen presets; resolve any inherited preset/output restrictions before reselling those generated assets. This is a flag for review, not a legal conclusion about enforceability. |
| **Gaea** | Proprietary product; free Community edition is explicitly noncommercial. Official FAQ also restricts AI-training use of software/assets without written consent. Gaea-to-engine plugins being open source does not make Gaea itself open source. [C1] | Optional paid terrain workflow only after its terms fit the intended use. Excluded from an all-open-source starter and from automatic Merlin training ingestion. |
| **World Machine** | Proprietary product; free Basic/Community edition explicitly excludes commercial output use and limits output size. Paid licenses enable commercial export. [C2] | Optional licensed terrain workflow. “Free download” is not open source or unrestricted commercial asset permission. |

These dates are repository/release observations, not promises of ongoing support. For installation, store the exact version, full source revision where available, download hash, source URL and bundled license. The current default branch is not necessarily the release to install.

## Resource classes — planning estimates, not measurements

The following estimates concern a **small single-scene recipe**, not an infinite world or all tools installed together. Render time varies substantially with hardware, resolution, samples, geometry and lighting; run a low-resolution probe before scheduling a full render.

| Class | Suggested initial bounds | Estimated working resources |
|---|---|---|
| S — blockout / stylized | 25k–250k evaluated triangles; 0–4 small texture sets; 640–960px preview | 2–8 GB RAM; roughly 10–300 MB editable/exported scene; CPU generation seconds to a few minutes; preview seconds to minutes. |
| M — compact detailed world | 250k–2M evaluated triangles, instanced foliage, 1K/2K textures, 1080p tests | 8–24 GB RAM; roughly 0.3–3 GB scene/assets/cache; 4–8 GB GPU memory helpful, not guaranteed sufficient; rendering minutes to hours. |
| L — photorealistic variation / datasets | Millions of evaluated triangles, several camera batches, simulation caches | 32–64+ GB RAM and 8–16+ GB GPU memory as an initial planning class; roughly 5–50+ GB per retained experiment batch. Profile the actual generator; optional Infinigen/BlenderProc jobs can exceed this. |

Store `.blend`, `.glb`, recipes, textures, licenses, previews and accepted simulation caches as distinct artifacts. Keep immutable source and accepted outputs; evict reproducible intermediates by an explicit policy. Archive space does not expand render memory or GPU capacity.

## Recipe contract

Every card produces `recipe.json`, editable `.blend`, portable `.glb` when its features permit, at least one inspected preview, an asset/license manifest and a measured result record. Minimum fields: recipe ID/version; exact Blender/build/add-on pins; integer seed; metres/seconds/radians; mesh and instance budgets; material parameters and color-management settings; output resolution/samples; acceptance results; file hashes/sizes; wall time and measured peak memory where available.

An identical seed guarantees reproducibility only within the pinned implementation, configuration and ordering. Test a stable semantic geometry signature; do not assume entire `.blend` files or path-traced pixels are byte-identical across different versions, devices or thread counts.

### Useful glyph notation

Use compact typed labels that compile to ordinary operations, for example:

- `T(seed, width_m, resolution) → Heightfield`
- `∇T → SlopeMask`; `H(T, low_m, high_m) → HabitatMask`
- `S(mesh, mask, density_per_m2, seed) → Instances`
- `P(material_parameters) → Material`; `R(scene, camera, engine) → Image`
- `E(scene, glTF_profile) → GLB`; `V(artifact, criteria) → EvidenceRecord`

The glyph is a readable recipe symbol, not a new storage medium or a proof of extra capability. The retained benefit is shorter, typed composition with explicit units. A Xenomaths experiment earns inclusion only when an alternative coordinate system makes a concrete operation easier or provides a measured benefit. Standard hex coordinates, torus parameterization and portal transforms are useful existing mathematics; they should not be advertised as newly invented laws.

## Twelve reproducible recipe cards

These are implementation-ready **design proposals**, not twelve already-built worlds. Acceptance numbers are initial targets to be revised after a measured probe.

The accompanying `world_forge_demo/` now demonstrates one bounded native variant of Recipe 01 on Blender 4.3.2: seeded sine-based terrain, an 8 m plant-origin clearing, original shared foliage/rock meshes, two matched 640 × 512 style previews, editable `.blend` files and one verified `.glb`. It does not demonstrate the other eleven cards or a physics/interactive runtime. The example's Blender-Python generator is marked GPL-3.0-or-later following Blender's API-script guidance; original generated artwork/config assets have a separately scoped permissive license. See the example's README and machine-readable evidence for the actual acceptance scope.

### 01 — Sonoran observatory garden (starter; S)

Seed `104729`; 48 × 48 m terrain on a 97 × 97 grid; bounded fractal height noise; a level 9 m-radius clearing; original tapered succulent silhouettes, rock clusters and a modular observation pavilion. Protect a 2 m walking route. Style A uses sand, terracotta and sage daylight; Style B uses charcoal, mint emissions and violet twilight on the **same geometry**. Render one oblique establishing view and one useful close view.

**Accept:** terrain coordinates finite; no plants in the clearing/path exclusion mask; named materials and shared mesh instances retained; exact seed/config regenerates the geometry signature; GLB bounding box agrees within 1 cm; both style previews readable. Estimated scene/export 10–100 MB; CPU-friendly generation and a bounded Cycles preview. This is geometry/lighting generation, not a desert ecosystem or structural simulation.

### 02 — Forest research trail (M)

Seed `12011`; 80 × 80 m mild heightfield; three original tree parameter families or qualified Sapling presets; 250 tree instances plus sparse understory; density limited by slope <30° and a 3 m path buffer. A curve defines a 40 m camera walkthrough. Share meshes and materials rather than duplicating full trees.

**Accept:** zero trunk origins in the path buffer; instance count ≤500 before grass; tree/terrain bounds finite; no accidental full realization during the authoring pass; leaf alpha and normals survive a GLB round trip. Estimate 0.3–2 GB assets/scene; tune density before adding high-resolution foliage.

### 03 — Crystal cavern atlas (S/M)

Seed `32771`; a bounded cave-like enclosure from a bent tube/Boolean mesh, not a geological simulation; crystals formed from hexagonal prisms, varied 0.3–3 m; placement via a mask excluding the central route. Two material presets: opaque mineral and emissive stylized crystal. Use three fixed camera stations to expose silhouettes and access.

**Accept:** collision proxy is continuous along the route; no zero-area prism faces; 1.8 m avatar clearance; emission values within the declared range; all cameras remain outside solid geometry. Estimate 50–500 MB, depending on shader baking and tessellation.

### 04 — Floating archipelago (S/M)

Seed `524287`; seven terrain islands generated from radial falloff and ridged noise, with tapered undersides; bridges connect a spanning tree of island anchors. Reserve one landing zone per island and use instanced shrubs/rocks. The setting is visibly fantastical; no claim of physical levitation.

**Accept:** graph traversal reaches every island; bridge ends match anchors within 2 cm; bridge collision proxies have no gaps; maximum evaluated geometry budget enforced. Estimate 100–800 MB; only render distant detail that affects the planned view.

### 05 — Modular maker district (S/M)

Seed `65537`; 6 × 6 building lots on a 4 m grid; a small kit of floor, wall, window, door and roof modules; a fixed palette with constrained seeded facade variation. Separate navigable doors from decorative panels. Produce a daylight image and a nighttime lighting pass.

**Accept:** module seams on grid within 1 mm; all designated entrances reachable; no coincident duplicate walls; door height ≥2.2 m; each building has a stable asset ID. Estimate 100–800 MB. Test one building before instancing a district.

### 06 — Hex-biome map (S)

Seed `99991`; 127 hex cells, radius 2 m. Use standard axial coordinates and the explicit mapping `x = √3·r·(q + s/2)`, `y = 1.5·r·s`. Height and moisture masks assign three visual biome families; transitions blend material values rather than mixing incompatible meshes indiscriminately.

**Accept:** each declared neighbor’s center separation matches the grid; shared tile edges agree within 1 mm; stable cell IDs survive export; moisture is labeled a design field, not measured climate. Estimate 20–200 MB. This is a good first glyph/coordinate-system lesson with a conventional baseline.

### 07 — Ring garden (S/M)

Seed `100003`; toroidal walking surface with major radius 18 m and minor radius 3 m; original repeated planting modules at 24 angular stations; a modular light spine and four landmarks. Compare Cartesian placement against toroidal coordinates for bookkeeping clarity.

**Accept:** the closed seam matches position and normal tolerance; each landmark appears exactly once; camera near-plane does not clip the route; exported collision geometry is tested separately. Estimate 100–600 MB. Toroidal coordinates do not imply new gravity or altered physical laws.

### 08 — Stylized reef study (S/M)

Seed `131071`; 30 × 30 m seabed; original coral-like branches, rounded stones and ribbon seagrass; no copied animal meshes. Underwater look comes from a bounded volume and directional light pattern. Optional fish silhouettes follow predefined curves, explicitly labeled animation.

**Accept:** no self-intersecting camera path; volume has a finite bounding box; render histogram retains visible midtone detail; looped curve animation matches its endpoints. Estimate 100 MB–1 GB; volumetric rendering can dominate time, so compare against a volume-free control.

### 09 — Snow ridge expedition (M)

Seed `196613`; 256 × 256 m heightfield at 257 × 257 samples; ridge noise plus a carved route; snow mask combines height and upward-facing normal, with a controllable transition. Three distance-based terrain mesh levels share boundary samples.

**Accept:** LOD triangle counts decrease monotonically; shared borders remain closed; route inclination stays within the declared navigation limit; terrain scale survives export. Estimate 0.2–2 GB. The snow mask is visual authoring, not a snowpack stability assessment.

### 10 — Pocket retro-future city (S)

Seed `262147`; 12 × 12 cell blockout at 2 m cell size; low polygon buildings, rooftop gardens and emissive route markers. Use two constrained color palettes and an orthographic/isometric camera pair. Keep local landmark text legible in the intended preview resolution.

**Accept:** ≤100k evaluated triangles; no unlicensed branding; palette assignment is deterministic; every landmark is identifiable from one overview; mobile-scale preview remains readable. Estimate 10–150 MB; good for rapid style comparisons and later learning-game integration.

### 11 — Modular handling-cell simulation (S/M)

Seed `393241`; original modular workbench, bins, 20 simple blocks and a bounded rigid-body drop path. Blender native rigid-body settings define units, mass, friction, timestep and initial conditions. Render geometry first, then run a separate short simulation to a cache with explicit limits.

**Accept:** count remains 20; no NaN transforms; blocks remain inside declared bounds; repeatable endpoint tolerances on the same runtime; save the initial scene separately from the cache. Estimate 20–300 MB plus the short cache. This is a software behavior test, not a certified machine design or a physical performance claim.

### 12 — Walkable portal museum (M)

Seed `524309`; export four compact original rooms/themes from Blender as GLB. In Godot create one player controller, collision surfaces, named portal anchors and a return route. Portal transport uses an explicit rigid coordinate transform between paired anchors; keep render effects and movement logic separately testable.

**Accept:** every room reachable and escapable; portal round trip returns position/orientation within tolerance; avatar never spawns inside collision; keyboard controls and reset work; record actual frame time/memory on the target device. Estimate 0.3–3 GB project. The delivered prototype is a small original explorable world inspired by the broad idea of diverse immersive spaces, not a recreation of Ready Player One’s protected characters or scenes.

## Sequencing and adoption gates

1. Complete Recipe 01 with installed Blender and original geometry; inspect the actual render and GLB, record seed/signature/time/sizes.
2. Qualify terrain and foliage extensions on one deliberately selected Blender version; retain their exact package hashes.
3. Add one reusable material graph and export profile. Compare its result against the native shader baseline.
4. Import the small GLB into Godot; verify scale, materials, collisions, one interaction and reopening.
5. Add a genuinely useful optional tool when a failed acceptance criterion demands it. Infinigen/BlenderProc are later alternatives for measured variation/dataset goals, not prerequisites for a scene.

## Primary-source ledger

- **B1** Blender supported releases: https://www.blender.org/releases/ — active stable/LTS versions and update dates; retrieved through official search results.
- **B2** Blender license and artwork distinction: https://www.blender.org/about/license/ — official page retrieved through indexed primary content.
- **T1** A.N.T. Landscape: https://extensions.blender.org/add-ons/antlandscape/ and https://extensions.blender.org/add-ons/antlandscape/versions/ — 0.2.0, GPL-2.0-or-later, Blender 4.2+ and limited support. Direct open failed; official indexed page text supplied metadata.
- **F1** Sapling listing: https://extensions.blender.org/add-ons/sapling-tree-gen/ — 1.2.0, November 21, 2026, GPL-3.0-or-later, Blender 5.2+.
- **F2** Sapling history: https://extensions.blender.org/add-ons/sapling-tree-gen/versions/ — indexed history still displayed 1.0.0; compatibility and rewrite details. Example immutable 1.0 commit: https://projects.blender.org/extensions/add_curve_sapling/commit/04507f83f0e200801179d510449a38d8abba161d . This is not asserted as the 1.2.0 revision.
- **F3** tree-gen README: https://github.com/friggog/tree-gen/blob/master/README.md — fetched completely through the GitHub connector; source GPL-3.0 and direct-asset-sale restriction on outputs stated by publisher.
- **G1** Blender distribution node: https://docs.blender.org/manual/en/5.1/modeling/geometry_nodes/point/distribute_points_on_faces.html — seed/surface-distribution behavior.
- **R1** Blender renderer comparison: https://docs.blender.org/manual/en/latest/render/render_engines.html — EEVEE, Cycles and Workbench roles; an indexed official localized version supplied full comparison.
- **M1** Material Maker repository/license: https://github.com/RodZill4/material-maker ; release https://github.com/RodZill4/material-maker/releases/tag/1.8 ; pinned release commit https://github.com/RodZill4/material-maker/commit/7d6daae3c74c09720afe4138ce09699ab3591ce1 . Head observed December 5, 2026: `8ab66fa760e241a125cfcacf54a204778d349f51`.
- **M2** Material Maker export documentation: https://rodzill4.github.io/material-maker/doc/export.html .
- **I1** Godot license: https://godotengine.org/license/ ; release https://github.com/godotengine/godot/releases/tag/4.7.2-stable ; pinned release commit https://github.com/godotengine/godot/commit/ed1daf0bf001b61586d9930840f2f1394092c079 .
- **I2** Godot import pipeline: https://docs.godotengine.org/en/stable/tutorials/assets_pipeline/importing_3d_scenes/available_formats.html and https://docs.godotengine.org/en/latest/tutorials/assets_pipeline/importing_3d_scenes/model_export_considerations.html .
- **A1** Poly Haven asset license: https://polyhaven.com/license . API/code/website terms are distinct; API README: https://github.com/Poly-Haven/Public-API .
- **A2** ambientCG asset license: https://docs.ambientcg.com/license/ .
- **A3** Kenney asset license statement: https://kenney.nl/support .
- **O1** Instant Meshes: https://github.com/wjakob/instant-meshes and https://github.com/wjakob/instant-meshes/blob/master/LICENSE.txt ; immutable head https://github.com/wjakob/instant-meshes/commit/7b3160864a2e1025af498c84cfed91cbfb613698 .
- **O2** MeshLab: https://www.meshlab.net/ ; https://github.com/cnr-isti-vclab/meshlab/releases/tag/MeshLab-2025.07 ; https://github.com/cnr-isti-vclab/meshlab/commit/71e7b0b53cd98f520f84cb17b31bac6f1ef947cc .
- **O3** Infinigen: https://github.com/princeton-vl/infinigen ; https://github.com/princeton-vl/infinigen/blob/main/LICENSE ; https://github.com/princeton-vl/infinigen_gpl ; https://github.com/princeton-vl/infinigen/blob/main/docs/source/Installation.md ; https://infinigen.cs.princeton.edu/docs/latest/ConfiguringInfinigen.html ; immutable head https://github.com/princeton-vl/infinigen/commit/53033dd55c7191cbc436be6ffbb63c026935a509 .
- **O4** BlenderProc: https://github.com/DLR-RM/BlenderProc ; https://github.com/DLR-RM/BlenderProc/blob/main/LICENSE ; https://www.dlr.de/en/rm/research/publications-and-downloads/software/blenderproc ; immutable head https://github.com/DLR-RM/BlenderProc/commit/76bd8b82ee19489843578ff045298642197bf883 .
- **C1** Gaea licensing/product constraints: https://quadspinner.com/FAQ/ and https://www.quadspinner.com/Download .
- **C2** World Machine edition terms: https://www.world-machine.com/download.php?page=basic and https://www.world-machine.com/purchase.php .

Repository pins and release dates above were returned by the GitHub connector’s public repository endpoints, not inferred from search-crawl timestamps. No install or compatibility result is implied by a metadata read.
