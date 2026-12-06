# Research update: small, testable improvement

Prepared December 5, 2026 (America/Phoenix). This is public/synthetic qualification work. Production Merlin supplied literature retrieval; the local experiment and independent review ran in the build environment. No private resource, model inference, paid API, biological specimen or physical device was used.

## What was actually learned

The original world can compare bounded controller candidates, preserve a candidate before held-out evaluation, resume interrupted work and retain the baseline after a failed gate. The first experiment also exposed a benchmark-design defect: its final baseline left less headroom than the required improvement. This is an actionable negative result, not evidence that frontier-model recursive self-improvement was achieved.

The exact experiment and results are in `../improvement/`. It ran 33 evaluations and 167,112 actual core ticks. Search selected a controller that sought shade earlier; the four generation-two mutations only tied it. Final mean readiness rose from 495.4333 to 497.6667 seconds per 500-second case. The 2.2333-second gain missed the preregistered 5-second gate, so the actual accepted parameters remain the original baseline. A perfect controller could have gained only 4.5667 seconds on that set. The threshold and result were preserved.

## Original research consulted

| Source | Useful idea for Merlin | Evidence boundary |
|---|---|---|
| Zhang et al., [Darwin Godel Machine](https://arxiv.org/abs/2505.22954), current paper revision March 2026 | Keep candidate lineage and evaluate changes empirically before accepting them. | The paper studies foundation-model-driven coding-agent changes. Merlin's current experiment changes controller parameters only and does not reproduce that system or its benchmark gains. |
| Sakana AI, [MASS technical report](https://pub.sakana.ai/mass/) and [paper](https://arxiv.org/abs/2610.12176), October 2026 | Distinct roles can share a base model; workflow improvement and model training are different operations. | Shared models can share blind spots. No MASS code, weights, training or claimed efficiency gains are incorporated. Its repository license has not been reviewed here. |
| Wei, Guo and Webb, [Learning with sparse reward in a gap junction network inspired by the insect mushroom body](https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1012086), 2024 | Test a small state-transition graph for navigating toward a useful goal when reward is delayed. | It is an insect-inspired learning model. It does not establish that Merlin has a fly/ant brain, that this world implements the paper, or that biological efficiency transfers to this hardware. |
| Keramati and Gutkin, [Homeostatic reinforcement learning](https://elifesciences.org/articles/04811), 2014 | Separate internal energy/thermal state from externally awarded task success. | The implemented world uses explicit rules and a reduced thermal model, not the paper's learned controller or subjective sensation. |

## Production Merlin retrieval quality

Merlin completed two public searches: one about self-improving agents and held-out program search, and one about insect mushroom-body/central-complex learning. Four retained provider-response integrity checks passed. Integrity establishes unchanged response bytes; the scientific verification state remains `NOT_VERIFIED`.

The broad improvement search had poor precision: some returned records concerned nanomaterials or unrelated reports. Those were excluded as evidence. A refined arXiv query for Darwin Godel Machine returned no parsed records. The paper was acquired separately through its original arXiv page; the empty Merlin result is retained rather than reported as successful paper discovery. The insect search returned the relevant PLOS paper above as well as irrelevant records, which were likewise filtered.

Provider-response SHA-256 values:

- Improvement Crossref: `9fe7969e95773e84d140b25532d40bbb6a42da67217dea03b7df06af9cf7ebd9`
- Improvement arXiv: `ac50b0a008aaad10186836d49bc99711e047d64721432b3a37246e1c8947c275`
- Insect Crossref: `ce948041daa77c9dad79e8b002e08319c61af7abb4250340f0ca2ee73182551e`
- Insect arXiv: `93b0917eab837bb2978dfc7c8a303c1ed478972c56b0cf1b525c5f34338930bb`

Operational identifiers and full native receipts remain in the private delivery, not this public brief.

## The next discriminating experiment

Prepare a new preregistration before running a new final set. Establish objective headroom on development cases; use varied light, temperature, initial energy and interruptions. Separate task completion, useful ready time, safety constraints and total work. Choose a feasible minimum useful gain before evaluating candidates. Freeze the winner, then evaluate new held-out cases once. Report all cases, including regressions and rejected candidates. A score improvement alone does not authorize production promotion.

Compare a small transition-graph policy against the existing rule baseline under equal simulation ticks and output-byte budgets. Add an LLM proposer only after the exact license, runtime, resource and zero-paid-cost route are qualified; keep the final evaluator outside its editable state. Persist inputs, source and result hashes, accepted parameters and rollback evidence. Do not expand into a large connectome or a council of models before this small comparison demonstrates value.

## Mathematical representations

Conservation equations, bounded time steps, state machines and content hashes materially help the current task. A graph representation is a proposed next experiment. Glyphs can be a compact notation for typed operations only when a reversible decoder and ordinary-unit tests exist. Xenomaths, phase maths, simplex/n-ality and new physical axioms are deferred because no concrete advantage over this baseline has been demonstrated. Fuzzy thresholds could be compared later if threshold discontinuities become an observed problem. Intuition proposes candidates; executable evidence decides whether to retain them.
