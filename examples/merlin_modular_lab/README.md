# Merlin Modular World Lab

A small working design lab for custom modular technology and procedural worlds. It includes an exact 1,000-capability roadmap, a common module manifest, a six-drive storage calculation model, an original Blender world recipe, and a measured compact-heightfield experiment. The roadmap is inert: it installs and enables nothing.

Read [DESIGN_BOOK.md](DESIGN_BOOK.md) for the design decisions, calculations, recipe ideas, resource tradeoffs and source links.

## What is demonstrated

| Part | Actual scope |
|---|---|
| `capabilities/` | 1,000 authored leaves, 20 domains, 200 clusters, 1,105 acyclic prerequisite edges and 12 closed starter candidates. Nine validator tests. Planning ranks and resource estimates are not measurements. |
| `storage/` | Four assumed data paths, whole-device paired-copy capacity, shared failure domains, power budgets and annual energy. Nineteen tests. No storage hardware access or measurement. |
| `world_forge/` | Original 48 × 48 m garden, two material/light styles, 321 mesh objects, 79 unique meshes, 44,026 instantiated triangles and a 909,212-byte GLB. No physics or game-engine integration. |
| `data_types/` | A 65,536-sample uint16 terrain derivative, 45.5% smaller than the compressed exact float32 baseline, with observed max error below 2 mm. Exact master retained; no net disk-space reclamation claimed. |
| `design_contract/` | Common metadata schema and two manifests referencing authoritative inputs and exact evidence. Twenty evidence files, 60 references and 15 typed connections checked in the full artifact bundle. |
| `browser/` | Self-contained searchable catalog generator. Actual filter code and script syntax checked with Node; live browser layout was not validated because the installed Chromium wrapper lacks its binary. |

All demonstrations use public or original synthetic inputs. No user-owned hardware, production integration, deployed protection route, frontier-model performance or 4 TB-scale transfer is established here.

## Run the small pieces

The storage calculations and heightfield experiment use Python's standard library:

```bash
cd examples/merlin_modular_lab/storage
python -B -m unittest -v test_simulate
python -B simulate.py --config lab.json --json results.json --report REPORT.md
```

From the lab root, the data experiment writes a fresh set of comparison artifacts:

```bash
python -B data_types/heightfield_experiment.py --output-dir /absolute/new-heightfield-output
```

The capability archive is a deterministic gzip file. Its complete JSON can be rebuilt from the readable authored leaves, using the enclosing Merlin repository's graph validator:

```bash
cd capabilities
python -B build_catalog.py
python -B -m unittest discover -s . -p test_rank_catalog.py -q
```

Then, from the lab root:

```bash
python -B browser/build_catalog_browser.py capabilities/capability_catalog.json browser/Merlin_Capability_Atlas.html
node browser/check_catalog_browser.js browser/Merlin_Capability_Atlas.html
```

Open the generated HTML locally to browse by domain, evidence stage, starter status and search words. It does not execute capabilities or make background network calls. Clicking a source link is an explicit browser navigation.

## Reproduce the world

The accepted example used already-installed **Blender 4.3.2**, CPU Cycles with four threads, 64 samples and no denoising. From `world_forge/`:

```bash
blender -b --threads 4 --python build_world.py -- --output /absolute/new-world-output
python verify_glb.py /absolute/new-world-output
```

The original preview and editable scene files are in the companion artwork package, not duplicated in Git. The source recipe regenerates them. Exact geometry and GLB reproduction were checked with the tested version; pixel and whole-file identity across other versions/devices is not promised.

`metrics.json`, `reproducibility.json`, `glb_validation.json`, `visual_review.json` and `delivery_manifest.json` preserve the accepted run. New generation produces a new evidence record; do not present an old recorded time as the new run's measurement.

## Verify the complete artifact bundle

The Drive delivery includes the exact recorded world files beside the source, plus the expanded catalog and offline HTML. In that complete layout:

```bash
python -B design_contract/validate.py
```

This metadata validator uses **jsonschema**, already installed as 4.26.0 in the recorded environment. It verifies file hashes, references and declared typed connections; it does not rerun experiments or certify physical designs. A source-only Git checkout intentionally lacks the recorded artwork, so full evidence verification requires the companion bundle. Missing or changed evidence must fail; do not weaken the check to claim a clean result.

## Growth and deployment

Use the 12 starter candidates as a small planning set. Promote a capability only after a needed task and a bounded trial justify its additional resources. Ten entries cite existing source/scoped local evidence, twelve are trial proposals and 978 are future designs. All production, catalog-activation and actual-resource fields retain their explicit unqualified/unknown state.

The durable controller lives in the enclosing repository at `python/merlin/experiment_graph.py`, with `scripts/merlin_experiment_graph_demo.py` as a synthetic integration example. This example adds no background worker or production scheduler. A longer project should use useful bounded stages and real checkpoints; an individual request still has a deadline.

See [LICENSE_SCOPE.md](LICENSE_SCOPE.md) for MIT metadata/code, the GPL Blender generator, original artwork rights, and the separate terms of pre-existing and referenced components.


## Playable embodied workshop

[Embodied World](embodied_world/README.md) adds an original animated Merlin avatar, player controls, synthetic body feedback, conservative environmental power, visible survey/build/verify bots, checkpoint restoration and an importer that reuses canonical Merlin Forge. The 1,000-capability tree remains a planning catalog.
