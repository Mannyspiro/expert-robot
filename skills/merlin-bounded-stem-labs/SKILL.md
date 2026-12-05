---
name: merlin-bounded-stem-labs
description: Run and explain bounded educational population, reaction-kinetics and RC-circuit models with explicit assumptions and reproducible checks.
---

# Bounded STEM labs
Scope: three ideal analytic models, not general biology/chemistry/engineering capability. Created from measured task evidence, not a model assurance. This repository skill is not automatically installed in Production Merlin or the cloud skill catalog.

Enter the existing Merlin Orchestrator/Skeptical Scientist workflow once. Preserve Titan/content, shared budget and sub-bot rules. Use public/synthetic inputs only until the actual content route is qualified. Prefer deterministic execution; no model or extra specialist call is needed for these equations.

## Inputs, method and outputs
Use the original functions in src/labs.mjs:
- population: logistic growth with fixed carrying capacity; initial population between zero and capacity, nonnegative constant growth rate. Dimensionless population with a declared time unit. No individual physiology or clinical inference.
- reaction: ideal irreversible first-order A to B, closed constant-volume system. Both species must preserve total concentration. This is a kinetics illustration, not a laboratory synthesis method.
- rcCircuit: ideal step response with zero initial capacitor voltage, positive resistance/capacitance, constant source. Seconds and volts; no physical device qualification.

All functions return a named model, scope, units and at most 1,001 time samples. Use the declared parameter limits; do not silently clamp invalid values. Unknown input values do not become zero. For a new domain or equation, create a separately tested extension rather than relabeling these models.

## Reproducible acceptance
With Node's built-in test runner, from this skill directory:
```sh
node --test test/labs.test.mjs
```
Four groups test population equilibrium/bounds/monotonicity, reaction mass balance/half-life, RC initial condition/time constant/polarity, and invalid/oversized work. These are finite software checks plus specified analytic identities, not formal proof, model calibration or empirical validation.

Original demo source revision: c5c6955a603785c1f1b2f1f05570097975105669, Sites version 6. All 13 demo server/model/media test groups passed in that source environment; four concern these model functions. Invitee visual playback was not verified. Copying this skill into another runtime requires re-running these checks there and verifying actual loader discovery.

## Presentation and cost
Bind plots, text and HUDs to the same returned samples. Show assumptions and units beside the visual; distinguish time/unit choices between models. Browser-side rendering must preserve finite bounds and stop unnecessary animation when hidden. Prefer compact replay data over repeated rendering. No downloads, dependencies or external inference are required by these functions. Do not promise a measured runtime or RAM improvement from the sample ceiling alone.

## Learning and revision
Retain failing cases. Extend only for a concrete reusable benefit with baseline, acceptance and cost estimate. Keep old revisions and rollback references; do not overwrite unrelated user work. Use the existing source/skill inventory to avoid duplicate instructions. Independent production physics/biology verification remains outside this skill.

## Rights
The bundled model implementation and test code are original task code released under the adjacent 0BSD license. This does not relicense external papers, datasets, software, models or other repository files.
