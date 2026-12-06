# Source copy and companion assets

The portable avatar GLB is at `../web/assets/Merlin_Avatar.glb`. The editable Blender file and four inspected PNGs are in the companion Drive package. The generator below recreates those outputs in its chosen output directory.

# Merlin Scout — original embodied research avatar

An original, small robotic mage for a **player-controlled** research world. Its sculpted bent cap, teal ceramic/metal panels, bronze trim, mint visor marks and chest core match the Sonoran World Forge palette. The marks and gestures are authored visual design; no real-person likeness, feelings, autonomous activity or hardware functionality is claimed.

The portable model uses **parented rigid pieces**. No skinning, model weights, downloaded textures, external assets or add-ons are needed. Both walk and greeting motion are actual glTF animation clips.

## Main deliverables

| File | Purpose |
|---|---|
| `Merlin_Avatar.glb` | Self-contained original model with Walk and Wave clips; no preview studio. |
| `Merlin_Avatar.blend` | Editable meshes, materials, named pivots, NLA tracks and a separate preview studio collection. |
| `Merlin_Avatar_Preview.png` | Accepted sage-ceramic neutral preview, 640 × 640. |
| `Merlin_Avatar_Walk_Pose.png` | Actual Walk track at frame 6 / 0.25 seconds. |
| `Merlin_Avatar_Wave_Pose.png` | Actual Wave track at frame 24 / 1.0 seconds. |
| `Look_A_Deep_Metal.png` | Same-frame material alternative retained as look-development evidence. |
| `build_avatar.py`, `avatar_recipe.json`, `scene_brief.json` | Original generator, editable parameters and validated director brief. |
| `avatar_metrics.json`, `glb_validation.json`, `godot_import_check.json` | Measured construction/render data and exact export/import checks. |
| `verify_avatar.py` | Standard-library GLB scene, bounds, hierarchy and animation checks. |
| `visual_review.json`, `delivery_manifest.json` | Accepted look, review scope, exact file hashes and sizes. |

The **sage ceramic** look was selected after inspecting both same-frame renders. It separates the forearms, shins and chest from the dark joints more clearly than the dark all-metal alternative while retaining a metallic teal cap and bronze accents. The visor, separated fingers and boot silhouettes remain readable at the delivered size. Fine path-tracing grain is visible in highlights and shadows; this installed Blender build has no OpenImageDenoise, so the recipe explicitly renders without it.

An independent collaborator inspected the exact neutral, walk-pose and wave-pose PNGs and found no blocking framing or obvious mesh-intersection defect. Qualified subjective still-preview scores were **8/10** each for implementation readability, visual interest, attention/focal hierarchy and visual quality. That reviewer did not inspect Look A or judge full gait playback, foot sliding or physics. The detailed scope and exact preview hashes are in `visual_review.json`.

## Dimensions and coordinates

One scene unit is **one metre**. The neutral glTF bounds, calculated from the actual transformed vertices, are:

```text
Minimum: (-0.38489524, 0.00000000, -0.32200000)
Maximum: ( 0.38489524, 1.60000002,  0.32200000)
```

The model is approximately **0.770 m wide × 1.600 m high × 0.644 m deep**, including hands and cap. The root `MerlinAvatar` is at the ground between the feet. Neutral sole height differs from zero only by float precision.

| Convention | Value |
|---|---|
| Blender up / front | `+Z` / `-Y` |
| glTF and Godot up / model front | `+Y` / `+Z` |
| Authored side suffixes | `_L` uses negative local X; `_R` uses positive local X |
| Root motion | None; the world/controller owns translation and heading |
| Deformation | Rigid parent transforms, no skin or morph targets |

If a controller uses **-Z as its forward convention**, rotate an outer visual holder by 180° about Y. Keep the imported internal hierarchy intact for its animation tracks. No collision shape is included or qualified; add and test the game's chosen collision proxy separately. Sampled animation bounds are recorded in `glb_validation.json`; a raised hand extends beyond the neutral width.

## Named pivots

| Node | Parent |
|---|---|
| `MerlinAvatar` | Scene root |
| `Pelvis` | `MerlinAvatar` |
| `Torso` | `Pelvis` |
| `Head` | `Torso` |
| `UpperArm_L`, `UpperArm_R` | `Torso` |
| `LowerArm_L`, `LowerArm_R` | Corresponding `UpperArm_*` |
| `Hand_L`, `Hand_R` | Corresponding `LowerArm_*` |
| `Thigh_L`, `Thigh_R` | `Pelvis` |
| `Shin_L`, `Shin_R` | Corresponding `Thigh_*` |
| `Foot_L`, `Foot_R` | Corresponding `Shin_*` |

Mesh children have descriptive names such as `Eye_L`, `Visor_DarkInset`, `Hat_BentCrown`, `Torso_CeramicShell`, `Core_MintCrystal`, `Finger_R_0` and `Boot_Sole_L`. The full hierarchy is in `avatar_metrics.json` and was compared exactly with the exported node-parent relationships.

## Animation and integration

**Walk** is a **1.0-second** in-place cycle at 24 authored samples per second. It animates 13 named pivots with opposing arm/leg motion and a small pelvis adjustment. Its start/end transforms match within approximately 1.9 × 10⁻⁹ in the exported matrix comparison. **Wave** is a **2.0-second** raised-hand gesture affecting `Torso`, `Head`, `UpperArm_R`, `LowerArm_R` and `Hand_R`; it returns to its starting pose.

Loop intent is a runtime setting; glTF does not carry an application playback policy. In Godot, the imported scene exposes an `AnimationPlayer` with `Walk` and `Wave`. Set Walk to loop explicitly, play Wave as a one-shot action, and return to the controller's chosen state afterward. These are whole-clip authored motions; layered waving while walking is not included or tested.

The saved Blender file opens in a neutral pose with both NLA tracks muted. To inspect a clip in Blender's Python Console:

```python
import bpy
for obj in bpy.data.collections["MerlinAvatar_Export"].objects:
    if obj.animation_data:
        for track in obj.animation_data.nla_tracks:
            track.mute = track.name != "Walk"  # use "Wave" for the gesture
bpy.context.scene.frame_set(6)
```

The separate `PreviewStudio_NotExported` collection contains the camera, lights and plinth. It remains editable in the `.blend` but is excluded from the GLB, as verified in both the binary parser and native Godot import.

## Actual checks and measured cost

The accepted model has **63 mesh objects**, **15 rigid pivot nodes plus one root**, **6,148 mesh-local vertices**, and **12,066 instantiated triangles**, below the 20,000 target. The GLB is **535,736 bytes** and embeds its material factors without textures. It uses the standard `KHR_materials_emissive_strength` extension for the mint marks/core.

On the observed local Blender **4.3.2** run, geometry plus animation construction took **0.648 s**, GLB export **0.588 s**, and the four 640 × 640 CPU Cycles renders took **5.40–5.61 s each**. Total inside-generator time was **23.230 s**. These are one local observation, not a hardware-independent performance claim. Process startup, verification and review are outside this timer. Peak process memory and gameplay frame rate were not measured.

`verify_avatar.py` checked the GLB container/buffers, actual vertex bounds, triangle indices/count, exact node hierarchy, no studio/skin/external resources, two named clips, finite values, duration, nonconstant animation channels, stationary root and matching endpoints. It samples rotations with quaternion slerp. This is a focused check, not complete glTF certification or continuous collision validation.

The exact GLB was also imported by **Godot 4.7.2-stable official**, source revision `ed1daf0bf001b61586d9930840f2f1394092c079`. The native headless check found all 63 mesh instances and 15 named pivots, imported both clips with the correct lengths, and confirmed visible-transform changes when sampling Walk at 0.25 s and Wave at 0.85 s. It did not render the game, run a player controller or test collision physics.

## Reproduce

```bash
blender -b --threads 4 --python build_avatar.py
python -B verify_avatar.py
```

Use `-- --no-render` after the generator command for a geometry/animation/export-only run, or `-- --output /absolute/output/directory` for a separate output directory. The generator reads the recipe beside its source. Rebuilding replaces outputs in the selected directory and changes file hashes; review and record new evidence before replacing an accepted delivery.

The small native import probe is in `import_probe/`. Copy the accepted GLB there, then run:

```bash
godot --headless --path import_probe --editor --import --quit
godot --headless --path import_probe --script verify_import.gd
```

The generated Godot import cache is intermediate. The probe project is not the embodied research world and contains no player controller.

## Scope and licensing

This deliverable establishes original geometry, a renderer look and authored kinematic animation. It does not establish consciousness, feelings, autonomous research activity, hardware behavior, physical balance, cloth simulation, humanoid biomechanics or collision correctness.

`build_avatar.py` is **GPL-3.0-or-later**; the standard GPL text is included in `COPYING.GPL-3.0.txt`. Original generated `.blend`, `.glb`, PNGs, authored metadata and the independent checker/probe code are separately **MIT**; see `LICENSE.md` and `MIT-LICENSE.txt`. This scoped licensing does not relicense Blender, Godot or their implementations.
