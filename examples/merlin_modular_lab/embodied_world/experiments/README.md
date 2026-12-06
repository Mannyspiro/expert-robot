# Merlin Research Log

Original MIT read-only static UI for the single bounded parameter-adaptation goal. It preserves v1's failed fixed gate and displays v2 only after complete results, final verification and independent review exist. It does not run simulations, import the world core, call a model/API, submit a job, install a package or poll for progress. Case selection and local JSON export are the only stateful controls; acceptance criteria have no sliders or edit path.

`build_data.py` reads the exact local preregistration, results, verification, independent review and source files. It checks source/core pins, available receipt run-file sizes/hashes, recorded gain and the unchanged original gate. The deterministic compact `data.mjs` contains actual paired rows and measured resources, plus exact source path/size/SHA-256 bindings. It does not embed full checkpoints. A missing v2 final receipt leaves its outcome/resources/comparisons pending; changed source pins stop generation. It never starts an experiment.

```sh
python -B embodied_forge_work/experiments/build_data.py
cd embodied_forge_work/experiments
python -B -m unittest -v test_build_data.py
```

Serve the parent folder and open `experiments/`. The app imports only `data.mjs`; no JSON fetch, external library, font, asset or CDN is used. The root owns browser acceptance and publication.

## Integration

The exact entry marker is `<script type="module" src="./app.mjs"></script>`. Bundle its static data import normally for standalone HTML; no `import.meta` asset replacement is needed. An empty JSON tag `research-evidence-links` may receive a map of recorded relative source paths to published URLs/data URLs. Without overrides, a served folder links to its sibling source evidence. A `file:` page shows source paths/hashes as text unless links are explicitly supplied. Escape `<` when injecting JSON. Navigation uses `/world-forge`, `/world-forge/replays` and `/world-forge/models`; root owns offline navigation rewriting.

The JSON export is a compact **projection**, not the full experiment store or an authenticated history. It includes the selected experiment, all displayed pairs, fixed verdict, source hashes and selection context. Unknown total monetary cost and local energy remain null. Wall/CPU/RSS are the recorded experiment invocations; source/tests, this viewer and final report writes are outside that measurement. Retained bytes count `run/*.json` only. Displaying evidence creates no claim of frontier-model recursive improvement, physical validity or automatic production promotion.

Version 2's final comparison remains **baseline versus frozen baseline** because no development candidate was selected. Development alternatives are labeled as development rows; their scores are not represented as final-case trials. V1 and v2 have different cases and horizons, so cross-version score differences are not an improvement benchmark.
