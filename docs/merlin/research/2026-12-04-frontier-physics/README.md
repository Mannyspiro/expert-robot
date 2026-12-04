# Merlin research handoff, December 4, 2026

Start with the [full research conversation](TRANSCRIPT.md) for context. The accompanying reports and scripts preserve the calculations behind it. The Lean quantum mechanics checkpoint is the recommended entry point for a later chat.

## Lean quantum mechanics checkpoint

Yin, Taylor, Englund and Koppens formalize Nielsen and Chuang Exercise 4.32 as a local **unread** measurement leaving the other subsystem's reduced state unchanged. The paper names the theorem `unreadState_reducedLeft_onRight`. The authors' audit counts 433 complete, 56 partial and 16 borderline items out of 505. [Pinned preprint v1](https://arxiv.org/html/2612.02353v1) · [AxQMLib source](https://github.com/Axiomatic-AI/AxQMLib)

| Case | Exact local result |
| --- | --- |
| Sum all outcomes of a trace-preserving local measurement | The other qubit retains reduced state \(I/2\). |
| Condition on the nonzero-probability jump at \(x=1/2\) | The branch probability is \(8/25\) and the conditional state is \(\lvert1\rangle\!\langle1\rvert\). |
| Ask for the jump at \(x=0\) | Its probability is zero, so the normalized conditional state is undefined. |

The reproduced result uses SymPy and concerns the explicit Bell-pair family. The upstream Lean statement was reviewed from the paper. An upstream build, an axiom audit for this theorem and a new Merlin Lean integration remain open.

To continue, locate the theorem in the upstream revision, record its commit and toolchain, check that its type expresses the unread result, and capture a kernel-build and axiom-audit receipt. Use the selected-outcome and zero-probability cases as checks against changing the meaning of the formal statement. The [frontier walkthrough](artifacts/Merlin_Frontier_Physics_Walkthrough.md#3-formal-quantum-mechanics-a-theorem-can-depend-on-one-word) gives the states, maps and proof sketch.

The quantum fixture can be run by itself from the repository root with NumPy, SciPy and SymPy installed.

```bash
PYTHONPATH=docs/merlin/research/2026-12-04-frontier-physics/artifacts python3 -B -c \
  'from Merlin_Frontier_Physics_Checks import check_unread_measurement; print(check_unread_measurement())'
```

Expected results include the unread diagonal \((1/2,1/2)\), the selected diagonal \((0,1)\), and a zero-probability branch at \(x=0\).

## Earlier work in the conversation

| Topic | Report | Reproduction |
| --- | --- | --- |
| Euclidean tensor geometry and optimal four-state phase distortion | [Walkthrough](artifacts/Merlin_Tensor_Geometry_Walkthrough.md) | [Python](artifacts/Merlin_Tensor_Geometry_Checks.py) |
| Xenomaths proof techniques, including balancing, recursive diamonds and radix counts | [Walkthrough](artifacts/Merlin_Xenomaths_Proof_Techniques.md) | [Python](artifacts/Merlin_Xenomaths_Proof_Techniques.py) |
| Zeta zeros, quantum spectra and prime-power traces | [Walkthrough](artifacts/Merlin_Zeta_Quantum_Spectrum_Research.md) | [Python](artifacts/Merlin_Zeta_Spectrum_Check.py) · [Figure](artifacts/Merlin_Zeta_Spectrum.png) |
| AI-assisted cosmic-string, phase-transition and collider papers | [Walkthrough](artifacts/Merlin_AI_Physics_Paper_Walkthrough.md) | [Python](artifacts/Merlin_AI_Physics_Paper_Checks.py) |
| Null-cone focusing, 1D fermion energy and Lean quantum research | [Walkthrough](artifacts/Merlin_Frontier_Physics_Walkthrough.md) | [Python](artifacts/Merlin_Frontier_Physics_Checks.py) |

The archived programs and images preserve their original bytes. Report copies use repository links where possible, and private workspace references have been removed. Model outputs, numerical checks, symbolic results and reported formal proofs retain their original evidence scope. [Earlier Cloud Codex handoff](https://github.com/Mannyspiro/expert-robot/pull/235)
