# Merlin Originals — compact World Forge replays

Three original episodes run the existing synthetic world from small, deterministic recipes. They reuse the Sonoran World Forge environment, Merlin avatar and `../web/render.mjs`. There is no model route, streamed video, frame archive, external asset, package dependency or uploaded telemetry in this gallery.

## Run

From `embodied_forge_work/`, serve the complete folder using an existing HTTP server, for example `python3 -m http.server 8000`, and visit `/replays/`. ES module imports and the shared GLB asset fetches need HTTP; opening this unbundled `index.html` directly from a file URL is not the portable delivery. The parent product will package the standalone HTML and Site.

Run acceptance checks with:

```sh
node --test replays/replay.test.mjs
node replays/measure.mjs
```

`measure.mjs` writes only inside `replays/`: `episode_results.json` and `RESOURCE_REPORT.json`. `TEST_RESULTS.tap` is the recorded test command output. Measurements describe this local Node run; browser rendering has separate costs, shown from actual frames in the page and reviewed by the parent.

## Episodes

| Recipe | Declared duration | Actual intended evidence |
|---|---:|---|
| A little more sun | 108 simulated seconds | Compare three fixed sites; assemble foundation, frame and panel; record the core's four verification checks and one artifact. |
| Find the charge | 180 simulated seconds | Start at 12% avatar energy; follow the baseline charge rule to the pad; observe delivered energy, wireless loss, 80% recovery and goal release. |
| After the dark | 128 simulated seconds | Start with an empty station; cut light after tick 20; stored energy runs out; worker motion and work stop; restore light after tick 300; the same project resumes and verifies once. |

The fixed tick is **0.1 seconds**, at most 6,000 ticks and 64 commands per recipe. A command at boundary `n` is applied before the step from `n` to `n+1`. Thus the sun-off command at tick 20 first affects world state 21. This boundary convention is tested. Seconds entered for seeking round to the nearest fixed tick.

Site research uses three predefined candidates and a disclosed reference-light/cable-length score; it is not a claim of fresh model research. Recovery in the third episode is a power shortage within one in-memory session, not a process-crash, machine-restart or grid-reliability test. Geometry/rendering and energy/navigation arithmetic remain separate evidence levels. No hardware, biological, emotional or field-performance validation is implied.

## Playback and evidence

`ReplayRunner` reconstructs from `createWorld` plus the recipe, then invokes the same shared `stepWorld`. It stores the current world, bounded transition events, a compact 10-second state timeline, scalar counters and derived actor animation phase. It does not store per-frame world snapshots or images. Backward seeking resets and reconstructs; forward seeking continues the same ticks. A completed run has 12–19 compact samples here. Repeated and nonmonotonic seeks are checked against direct core stepping, including exact state, events, energy ledger and derived rigid animation pose.

Pause, camera, wall time and requested playback speed are outside the deterministic simulation. Playback consumes bounded batches (at most 80 ticks per animation callback); software rendering is throttled and the page does not redraw unchanged paused frames. Actual visual frame rate is device-dependent. The GUI offers keyboard-operable controls, range seeking, chapter buttons, labelled numeric evidence, a textual recipe/state view and reduced-motion-friendly nonanimated presentation. Playback begins only on request and pauses when the page becomes hidden.

The chapter list is computed from a complete run of the selected recipe. It is a navigation aid with future entries visibly unreached. **Observed so far** checks and charts come only from the current replay position. The download contains the recipe and current report, never borrowed future checks. Expected results are targets until observed. The dark episode also checks all zero-delivered-load-power ticks for worker movement/work violations.

## Integration contract

- Browser entry: `app.mjs`; renderer import: `../web/render.mjs`; core import: `../core/world.mjs`.
- Shared assets: `../web/assets/Merlin_World_Forge.glb` and `../web/assets/Merlin_Avatar.glb`. Relative URLs are resolved against the module with `new URL(…, import.meta.url)`.
- `app.mjs` exports `replayBridge`: `list()`, `select(id)`, `play()`, `pause()`, `seek(tick)`, `report()` and `state()`. The last two return data, and `state()` returns a detached copy. The bridge does not call Production Merlin.
- Pure engine: import `ReplayRunner`, `validateRecipe` or `analyzeEpisode` from `runner.mjs`; import immutable `EPISODES` and `TICK_S` from `episodes.mjs`.
- No existing `web/`, `core/` or avatar/world source is modified. Standalone bundling must include those shared modules/assets and rewrite their imports and asset URLs. The raw shared assets are fetched once at startup and reused across episodes.
- The independent Node test uses the actual core, not a mocked replay engine. Codec round-trip checks exercise `exportWorld`/`importWorld` on all three final states.

## Resource evidence and scope

`RESOURCE_REPORT.json` records exact source/asset byte sizes and SHA-256 hashes, complete-run timings, recipe bytes, stored-frame/model-call counts, and an explicitly estimated base64 payload size for a future standalone HTML. Gzip sizes are local byte estimates, not a claim about an HTTP server's compression or installed RAM. No 4 TB storage capacity is asserted or required by this page.

Original HTML, JavaScript, recipe metadata and illustration SVGs in this folder are MIT licensed. Shared original assets retain their existing scope; Blender generator sources elsewhere remain GPL-3.0-or-later. This gallery copies no third-party streaming-service branding, assets or proprietary code. Browser acceptance and publication are owned by the parent product; this folder does not claim a browser check that has not occurred.
