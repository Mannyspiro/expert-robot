# Next-generation technology through efficient simulation
Date: 2026-12-05 (America/Phoenix). Scope: public research, existing production literature retrieval, and one bounded CPU experiment. No business content, hardware purchase, paid API session, Avrea dispatch, deployment, or file deletion.

## Finding
Useful virtual capabilities can precede the hardware that eventually implements them. Better mathematics and algorithms can also turn computationally impractical experiments into practical ones. Neither fact establishes universal efficient simulation or physically realizes a modeled device. The strongest immediate strategy for Merlin is a hybrid system that chooses the least expensive representation meeting a declared error criterion.

This is a scoped research assessment, not an exhaustive technology forecast. Novelty is not claimed for the benchmark or proposed combinations.

## What “impossible” can mean
1. **Hardware not available:** emulate its instruction set, interfaces, control logic, or limited physics to design and test software now. Hardware throughput, energy savings, or material properties are not inherited by the emulator.
2. **Too expensive to calculate directly:** exploit symmetry, sparsity, locality, low rank, exact transforms, reduced observables, or measured approximation error. Some workloads become dramatically cheaper.
3. **Mechanism scientifically unknown:** a model can explore conditional consequences; it cannot validate an invented mechanism without independent evidence.
4. **Rules inconsistent or physically unsupported:** a virtual Math World may implement different axioms. Its internal results establish properties of that world, not physical feasibility.
5. **General computational barrier:** structured cases and approximations can help, but there is no justified promise to fast-forward every arbitrary system or compute uncomputable answers.

A physics simulator predicts a specified observable under assumptions. An emulator implements another machine's behavior. A visual world generator can create plausible interactions without being a calibrated physical model.

## Candidate portfolio
These priorities are reasoned choices for Merlin, not measured rankings across all technologies.

| Priority / area | Useful work possible now | Cheapest first method | Required challenge |
|---|---|---|---|
| 1. Simulation method selection | Automatically recognize structure and select a representation, precision and solver | Rules, analytic checks, small matched benchmarks | Wrong-model rejection; dispatcher overhead; unseen inputs |
| 2. Efficient AI architectures | Test recurrent/state-space hybrids, memory policies, sparse computation and algorithm search | Small synthetic tasks, equal-budget baselines, frozen held-out tests | Quality loss, context scaling, evaluator leakage and total inference cost |
| 3. Scientific digital twins / inverse design | Screen thermal, mechanical, fluid, optical or material designs before fabrication | Analytic or reduced model, then adaptive numerical solver | Conservation, mesh/time convergence, parameter validity and eventual measurements |
| 4. Robot learning | Explore unsafe or rare scenarios virtually before physical trials | Low-dimensional control/contact model; selective rendering | Actuation, friction, sensor delay, contact and appearance mismatch |
| 5. Quantum and optical computing | Compare circuits, noise, connectivity, compact photonic components and control policies | Stabilizers or low-entanglement tensors; compact optical models | Exponential growth; noise/precision; conversion/control costs; hardware validation |
| 6. Invented mathematical worlds | Explore new rules and equivalent representations for useful algorithms | Exact finite models, algebraic derivation, counterexamples | Translate back to the original task; separate notation changes from algorithmic gains |

## Evidence ledger
- **Mamba-2 / structured state-space duality (ICML 2024):** demonstrates a relationship between structured state-space models and attention variants that supports efficient architecture design. Architecture-specific speed evidence is not a universal transformer replacement result. Read: abstract and bibliographic metadata. https://arxiv.org/abs/2405.21060
- **AlphaEvolve, May 2026:** its developers report algorithm-discovery work applied to infrastructure and scientific problems. This supports evaluating a propose–test–select loop, not assuming unattended self-improvement is reliable. Read: first-party overview and application sections; reported benefits not independently reproduced here. https://deepmind.google/blog/alphaevolve-impact/
- **Neural operators versus classical solvers, September 2026 preprint:** three benchmark classes exhibit accuracy-dependent advantages. Some high-accuracy workloads favor classical methods even after training is amortized. Read: abstract, contributions, cost model and benchmark definitions; no replication of the paper's code. https://arxiv.org/html/2609.24021v1
- **Genie 4, current first-party documentation:** interactive generated worlds remain subject to drift, imperfect interactions and limited duration. Visual coherence is not numerical physical validation. Read: model overview and limitations. https://deepmind.google/models/genie/
- **LucidSim, CoRL 2024:** demonstrates a particular quadruped visual-parkour sim-to-real pipeline. Transfer to other tasks or hardware needs new evidence. Read: authors' project, abstract and evaluation description. https://lucidsim.github.io/
- **Qiskit Aer 0.18.4 documentation:** offers dense-state, stabilizer and matrix-product-state representations with different applicability. A dense double-precision statevector needs 16 times 2^n bytes: 30 qubits require 16 GiB and 40 require 16 TiB before workspace overhead. This storage arithmetic is independent of performance marketing. Read: method and memory documentation. https://qiskit.github.io/qiskit-aer/stubs/qiskit_aer.AerSimulator.html
- **Photonic tensor-core example, 2024:** supports optical matrix-computation research as a real hardware direction. Only abstract-level material was available; full text retrieval failed. No system-level energy or speed claim is adopted. https://www.nature.com/articles/s41467-024-53261-x
- **Childs–Kothari simulation limits:** provides limits on generic Hamiltonian simulation under specified computational access assumptions, alongside tractable structured cases. It does not prohibit all useful fast simulations. Read: primary abstract. https://arxiv.org/abs/0908.4398

## Experiment executed: skip timesteps by preserving the operator
Question: For a known linear periodic diffusion rule, can we obtain the final state more cheaply while preserving the result?

Discrete update:
    u_i(t+1) = (1 - 2a) u_i(t) + a u_(i-1)(t) + a u_(i+1)(t)

Indices wrap periodically and 0 <= a <= 1/2. Fourier modes diagonalize this particular operator. Mode k is multiplied after T steps by:
    (1 - 4a sin^2(pi k/N))^T

We implemented an original standard-library-only radix-2 FFT and compared Fourier propagation with a straightforward direct Python timestep loop. This is a known mathematical method, not a newly discovered algorithm. All reported timing includes transform/setup work. Both methods return the full final state; neither is required to output all intermediate states.

Acceptance was declared before execution: maximum absolute error below 1e-10; include short and long workloads, independent closed-form controls, conservation/range checks, and a deliberately invalid transfer.

| N=256; a=0.2 | Direct median | Shortcut median | Direct / shortcut | Maximum absolute difference |
|---|---:|---:|---:|---:|
| 1 steps | 0.018628 ms | 0.478443 ms | 0.04 | 1.610e-15 |
| 64 steps | 1.159563 ms | 0.473946 ms | 2.45 | 4.441e-16 |
| 4096 steps | 77.607480 ms | 0.475308 ms | 163.28 | 6.550e-15 |

Seven timed samples per method/workload; one Cloud Linux x86_64 environment, Python 3.12.14. These are reference-implementation timings, not production-solver, GPU or physical-hardware benchmarks. No confidence interval is claimed.

Validation:
- 60 equivalence cases across grid size, coefficient and step count.
- Independent constant-state and single-Fourier-mode controls.
- Mass and range invariants checked within tolerance.
- The deliberately wrong shortcut for spatially varying conservative diffusion differed by 0.041835 and was rejected.
- Peak traced Python allocations: direct 16848 bytes; shortcut 41952 bytes. This is not RSS, GPU memory or production memory.
- The shortcut lost on the single-step workload and used about 2.5 times more traced memory. It won on the longer accepted workloads.
- No Lean executable was available on PATH. These are numerical checks plus a standard derivation, not a completed Lean proof.
- A 25-second process alarm bounded this experiment. No training or model calls were used by it.

The interpretation is narrow: exploit a proven structure when it exists, and reject that optimization when its assumptions fail. Matching this discrete model does not validate a real material, heat experiment, continuum approximation, quantum device or arbitrary nonlinear world.

## Bounded idea search and mathematical lenses
Six candidate ideas: A Fourier representation; B power the transition operator; C request final state only; D learned surrogate; E adaptive grid; F reduced precision. We considered four explicitly proposed groups of size 2–4: ABC, CD, CE and ABCF. The declared six-idea space contains 50 subsets of those sizes: 4 examined, 46 unexamined. ABC was selected; the other three were deferred because training, altered discretization or precision changes added obligations unnecessary to the first test. This is a deliberately structure-specific experiment, not an exhaustive or unbiased search of simulation methods.

- Xenomaths: exploratory for future alternative encodings; this experiment uses established mathematics.
- Glyph math: not applied; an extra notation layer supplies no demonstrated benefit here.
- Phase mathematics: applied as classical Fourier phase, not quantum coherence.
- Simplex: applied through the nonnegative normalized stencil weights, supporting range checks.
- N-ality: applied as separately typed size/coefficient/time test axes; no new complexity claim follows.
- Continuum mathematics: deferred for physical interpretation and convergence work; the verified target is discrete.
- Fuzzy logic: not applied to correctness or authorization; exact acceptance gates are appropriate.

## How to control the full cost
Define the observable, accuracy requirement, supported parameter range and failure behavior before choosing a tool. Track setup/data generation/training, inference, verification and fallbacks, rendering, storage, CPU/GPU time, peak RAM and paid model calls separately.

For a surrogate-first workflow, in consistent cost units:
    total = setup + Q * (surrogate + p * reference_fallback + verification) + rendering + storage
Here p is the measured fraction requiring a reference calculation after the surrogate was already evaluated. Training pays back only if the per-query saving remains positive and repeated queries recover setup cost. Ignore neither failures nor retraining after distribution shifts.

Use this order:
1. Dimensional checks, bounds, invariants, exact simplifications and counterexamples.
2. Sparse/event-driven/local updates; symmetry, FFTs, low-rank structure and reduced observables.
3. Established numerical methods with appropriate error/convergence checks.
4. Learned surrogates when repeated workloads justify training and uncertainty/fallback are tested.
5. High-fidelity multiphysics or hardware tests only for finalists.

Run numerical experiments without rendering; generate presentation frames only from accepted results. Cache by full model/input/solver identity. Keep deterministic seeds, provenance and a few useful checkpoints rather than every intermediate frame. Preserve required evidence and the existing verified-backup-only deletion rule.

For research allocation, start with one small discriminating experiment, eliminate failures early, and increase fidelity only where the result could change the decision. Keep evaluation cases separate from candidate generation, vary adversarial boundary cases, and retain negative results. Compare memory and energy/cost as well as speed; no universal best method is assumed.

## Recommended Merlin next milestone
Build a small advisory dispatcher for several declared model families, starting with constant versus variable-coefficient diffusion. It should choose a verified solver, predict cost, reject unsupported assumptions, and record error, wall time, memory and fallback reason. Acceptance: meet the same output tolerance, reject invalid transfers, and outperform the strongest measured available baseline on workloads where it selects an optimization. Include cases where doing nothing special is best.

Only after that should the portfolio expand to compact optical components, low-entanglement circuits, robot-control models and hybrid AI architectures. Use generated conjectures or new mathematical representations when they earn a measured benefit or a smaller proof obligation. Keep scientific and production promotion decisions separate.

## Merlin contribution and operational record
- Native status: bridge connected; Studio and text-chat available; literature queue ready; core_protocol_healthy false. These flags were treated separately.
- Public Crossref job: 56b299e2fd044e0b836d2e134ae14cb3, complete. Three records retained; retrieval errors none; response SHA-256 reported by Merlin: 213a49043f848fe22892d5038104cae3033d6687b9a3e2f1ca7e68f6ae8520fc. Raw bytes were not independently downloaded/rehashed; source claims remain unverified.
- A bounded 120-word model-suggestion request, run 98550ac215ba41469776d49ab2bf9485, returned failed after approximately 120 seconds. The detailed cause was not available through the tool. No retry was made.
- Source research and this CPU experiment were completed independently of that failed model request.
- Prior account metering gaps persist. No guaranteed aggregate Codex percentage is claimed. No Avrea runner or separately billed API inference was started.
- This research did not change the demo's access, production services, existing API credentials, or private-content boundaries.

## License and reproducibility
Run simulation_shortcut.py with Python 3 on Linux; no package installation is needed. It prints its verification and measurement JSON and does not write files. Hardware/runtime differences change timing. The original script has a scoped 0BSD license suitable for commercial use without an attribution condition. Referenced papers, codebases, weights, datasets and commercial services retain their own terms; no third-party implementation was copied or licensed for adoption by this report.

## Improvement-loop checkpoint
Observed improvement: for the accepted long-horizon final-state task, a change in mathematical representation removed sequential work. Observed losses: higher traced memory, worse short-run timing, and invalid transfer to variable coefficients. Decision: pursue explicit method selection and validity checks before learned surrogates or expensive hardware emulation. Next falsifier: a held-out model/workload where dispatch overhead or an unsupported assumption defeats the predicted benefit.
