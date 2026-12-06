# Merlin World Forge — original procedural garden

A small, editable **geometry and rendering concept study** built with the existing Blender 4.3.2 installation and its Python standard library. The scene combines seeded desert terrain, original instanced succulent and agave meshes, shared rock meshes, a modular observatory pavilion, and a curved marked route. It uses no downloaded assets, model weights, extensions, or external Python packages.

The two previews use exactly the same mesh vertices, faces and object transforms. `desert_day` uses sand, terracotta and sage; `mint_twilight` uses indigo, cool ceramic and brighter mint indicators. A SHA-256 geometry signature and bounds check enforce that changing the style does not change geometry. This is a reproducible design sample, not a physical, ecological, structural, or hardware-performance simulation. No physics solver runs.

## Files

| File | Purpose |
|---|---|
| `build_world.py` | Original procedural geometry, material/light presets, camera, export and measurement logic. |
| `recipe.json` | Seed, units, terrain sampling, instance counts, exclusion masks, render settings and camera scale. |
| `scene_brief.json` | Revision, visual intent and acceptance criteria, validated using the Merlin Video Director scene checker. |
| `Merlin_World_Forge.blend` | Editable daylight scene with named mesh objects, shared datablocks and native materials. |
| `Merlin_World_Forge_Twilight.blend` | Same geometry with the contrasting twilight material/light preset. |
| `Merlin_World_Forge.glb` | Self-contained daylight geometry/material export, preserving shared mesh references. No light or camera export. |
| `Preview_desert_day.png`, `Preview_mint_twilight.png` | Inspected 640 × 512 rendered previews. |
| `metrics.json` | Recorded scene counts, bounds, style signatures, file hashes/sizes and script timings. |
| `verify_glb.py`, `glb_validation.json` | Bounded independent parser checks of the GLB and its transformed vertex bounds. |
| `reproducibility.json` | Result from generating the scene again in a fresh Blender process without rendering. |

## Reproduce and edit

From this directory, with Blender on the executable path:

```bash
blender -b --threads 4 --python build_world.py -- --output /absolute/output/directory
python verify_glb.py /absolute/output/directory
```

The generator reads the `recipe.json` next to the script. Adjust the seed, terrain sampling and instance counts there; the tested recipe uses seed **104729**, a **48 × 48 m** heightfield with **97 × 97** samples, **160** foliage instances and **90** rock instances. The 8 m clearing radius and 1.8 m path half-width exclude **plant origins**; full foliage-shape collision clearance has not been tested. The terrain height function and modular pavilion dimensions are ordinary editable Python in the generator. Materials and light colors are grouped in `set_style`.

To skip previews while changing geometry:

```bash
blender -b --threads 4 --python build_world.py -- --no-render --output /absolute/probe/directory
```

Open either `.blend` directly to edit objects and materials. Render paths use Blender's relative `//` form, so each saved scene can render its preview beside itself. The two saved scenes are separate style snapshots; edits to one do not automatically propagate to the other. Regenerate both from the recipe to preserve their shared design.

## Evidence and limits

The accepted run used Cycles CPU, four render threads, 64 samples, AgX color management and no denoising. The installed build lacks OpenImageDenoise support; the selected settings avoid that dependency. Fine grain remains visible around small emissive elements and shadowed canopy surfaces. The first composition clipped terrain corners; revision 2 increased the orthographic scale from 65 to 75 m, and both final renders were inspected after that change.

Recorded scene metrics are **321 mesh objects**, **79 unique mesh datablocks**, **250 objects sharing meshes**, **13,881 unique vertices**, and **44,026 instantiated triangles**. Mesh bounds are approximately `[-24, -24, -2.4]` to `[24, 24, 5.390003]` metres. The validation reads actual GLB vertex positions and node transforms, converts its Y-up axes back to Blender's Z-up convention, and compares bounds within a 1 cm acceptance tolerance. The observed discrepancy is about **4.4 × 10⁻⁸ m**. GLB mesh-reference and triangle counts agree with Blender, and all buffers are embedded.

The observed accepted render run took **9.56 seconds inside the generator**, including roughly **0.45 seconds** for geometry creation and **4.3 seconds per preview**. These are one local observation, not a hardware-independent speed claim. See `metrics.json` for the exact final run. Blender process startup, tool transport and review time are outside this script timer. Peak process memory was not measured. Each `.blend` is about **2.52 MB**, the `.glb` **0.91 MB**, and each PNG approximately **0.41–0.44 MB**; these are decimal MB.

The geometry signature hashes sorted mesh object names, world transforms, mesh-local vertices and polygon indices. It intentionally excludes materials, lights and the camera. Both styles have the same signature. A fresh second Blender process with the same script/configuration produced the same geometry counts, bounds and signature, and a byte-identical `.glb`. This does not promise identical files or rendered pixels across Blender versions, devices, thread counts or changed recipes.

`verify_glb.py` is a focused check of this export. It is not a complete glTF conformance validator, and no Godot/game-engine import, controller, collision simulation, frame-rate benchmark or interaction is included. The GLB contains portable geometry and simple material values; the Blender renderer's lighting and look are not automatically reproduced in another renderer.

## Provenance

All scene meshes, placements and materials were generated by the accompanying original script. No third-party asset set or foliage preset was imported. `build_world.py` is marked **GPL-3.0-or-later**, following Blender's published guidance for distributed scripts using its Python API. The parent project supplies the standard GPL text when publishing. Original generated `.blend`, `.glb`, PNG and recipe assets have a separate permissive publication scope; the generator's software license and artwork/output rights are distinct. Consult the parent project's scoped license manifest rather than assuming one license covers every file. Primary guidance: https://www.blender.org/about/license/ .

The research companion, `World_Forge_Research.md`, records primary-source license evidence for the proposed extension/tool stack; none of those optional packages are needed for this example.

The research card for this garden is a proposal; this bounded implementation uses a sine-based seeded heightfield, an 8 m plant-origin exclusion radius and two matched overview cameras. It does not claim the proposal's optional close view, erosion process, navigable route, or all twelve recipe cards as completed capabilities.
