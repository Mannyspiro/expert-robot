# Merlin frontier physics walkthrough

Research checkpoint, December 4, 2026. This continues the [first AI-physics walkthrough](Merlin_AI_Physics_Paper_Walkthrough.md). I chose three preprints from the latest few days, each with a statement precise enough to check independently.

| Paper | Version | Scope of this check |
| --- | --- | --- |
| Venkatesa Chandrasekaran, *An algebraic quantization of gravity from the null cone* | v3, December 3 | The classical null-focusing clock used by the proposed quantization. The author credits GPT-6 Astra with contributing to calculations and proofs. |
| Thiago Carvalho Corso, *Ground-state energy is always convex in the number of electrons for one dimensional systems* | v1, November 30 | The paper's finite-lattice model and an exact counterexample when interaction convexity is removed. No AI contribution is disclosed in the source reviewed. |
| Yin, Taylor, Englund and Koppens, *Autonomous formalisation of finite-dimensional quantum mechanics grounded in axiomatic foundations* | v1, December 1 | An exact symbolic instance of the paper's example of a theorem grounded in quantum postulates. |

## 1. Null-cone gravity: what part of the shear history survives?

The v3 paper proposes a background-independent quantization of four-dimensional vacuum general relativity on intersecting null cones. The classical construction lets gravitational shear influence an area-based relational clock. The paper goes on to propose quantum states and gluing rules and reports results on selected amplitudes. It explicitly leaves a finite-\(G_N\), finite-\(\hbar\) evaluation of its \(2\to2\) scattering amplitude for future work. The calculation here addresses the classical constraint in equations (3.25)–(3.27).

Normalize the target area radius and initial affine expansion speed to one. On a single expanding generator, choose the conformal two-metric \(\bar q=\operatorname{diag}(e^{2s},e^{-2s})\). This has determinant one. The contraction of the raised derivative with the lower derivative is \(8(ds/dv)^2\) in the normalized area coordinate \(v\). Thus the clock in equation (3.27) takes the form

\[
\Xi(v)=\int_0^v y\,s'(y)^2\,dy,\qquad
u_*=\int_0^1 e^{\Xi(v)}\,dv,\qquad
\left.\frac{d\varrho}{du}\right|_{v=1}=e^{-\Xi(1)}.
\]

I compared the area-coordinate formula with direct affine-time integration of the Raychaudhuri constraint. For \(s(v)=av\), the closed form is \(\sqrt{\pi/2}\operatorname{erfi}(a/\sqrt2)/a\) for \(a\ne0\), with limit 1 at zero. The six slope cases and two localized pulse cases agreed within \(2.14\times10^{-10}\) in normalized clock units.

| Profile | Support of focusing input in \(v\) | Terminal speed | Clock at target cut |
| --- | --- | ---: | ---: |
| No shear | — | 1 | 1 |
| Early smooth pulse | \([0.10,0.30]\) | 0.548812 | 1.651389 |
| Late smooth pulse | \([0.65,0.85]\) | 0.548812 | 1.199223 |

The pulses have identical total focusing \(\Xi(1)=0.6\). Earlier shear contributes to the integral over more subsequent cuts. Keeping only terminal area and expansion speed therefore cannot recover this clock, even for this simple family.

There is a separate boundary check. If the profile is specified as \(s(u)=1.5u\) in affine time, the equation is \(\ddot\varrho+1.5^2\varrho=0\). With vertex data \((0,1)\), the expanding branch reaches radius \(2/3\) at \(u=\pi/3\) and turns. A target radius of one cannot be reached on that branch. This distinguishes a prescribed affine-time profile from one prescribed in an area coordinate whose validity already requires expansion.

This is a classical calculation on a prescribed generator with normalized inputs. It does not check quantum gluing, ultraviolet convergence or graviton amplitudes.

[Chandrasekaran v3, §§3.2 and 7 and acknowledgements](https://arxiv.org/html/2611.34924v3)

## 2. Electron binding: which assumption makes the energy convex?

Corso proves that \(E_{n+1}+E_{n-1}-2E_n\ge0\) for the paper's one-dimensional fermions and nonnegative, convex, non-increasing interaction \(w\). The theorem allows the external-potential class specified in the paper. Its binding corollary says that a potential that strictly binds \(n\) electrons in the model also binds \(n-1\). The paper works on a lattice first, then proves the continuum limit. The bounded test here uses the same lattice Hamiltonian as Theorem 2.1.

The proof recodes each occupancy configuration \(S\) as an integer height \(h_S(i)=\#\{j\in S:j\le i\}\). Averaging heights from sectors \(n-1\) and \(n+1\), then rounding up and down, gives two legal \(n\)-particle configurations. Equivalently, sort the combined occupied sites with duplicates and give alternating entries to the two outputs. The total one-body contribution is preserved. Convex repulsion makes the sum of the two interaction energies decrease or stay equal. Corso extends this diagonal comparison to the full quantum problem through a positive short-time kernel, a discrete midpoint summation inequality, and the low-temperature trace limit.

I implemented nearest-neighbor hopping with the paper's diagonal discrete Laplacian term and diagonalized every particle sector on eight sites. Across 128 combinations of external field, spacing and allowed interaction profiles, all 896 second differences were positive. I also tested the exact integer interaction-averaging inequality on all 8,008 eligible pairs of configurations for one convex profile.

**Dropping convexity gives a concrete failure, even with repulsion.** A shoulder \(w(d)=100\mathbf1_{d\le2}\) is nonnegative and non-increasing at unit lattice spacing. For the external field \(20(1,0,-4,-3,-2,-1,2,3)\), the same hopping Hamiltonian gives approximately

\[
(E_2,E_3,E_4)=(-96.0500,\;5.8838,\;87.9542),\qquad
E_4+E_2-2E_3\approx-19.8635.
\]

The sign also follows with an exact bound. Enumerating static diagonal configurations before multiplying both potentials by 20 gives minima \((-5,0,4)\) in sectors \(2,3,4\). After scaling, the positive kinetic operator gives \(E_3\ge0\). A single occupation state minimizing the potential gives \(E_2\le -100+4\) and \(E_4\le80+8\), because its hopping expectation is zero. Therefore \(E_4+E_2-2E_3\le-8\) without relying on eigensolver rounding. In a smaller local witness, alternating the combined sites of \(\{0,3\}\) and \(\{1,2,4,5\}\) raises the sum of their unscaled unit-shoulder interaction energies from 3 to 4. These examples are failures outside the paper's convex-interaction hypothesis.

For a Xenomaths occupancy glyph, the site increments give an exact encoding and the rounded midpoint gives a typed operation. The transfer works when the one-body sum is preserved and the interaction inequality holds. The two witnesses specify what can fail when the operation is reused with a different interaction.

[Corso, Theorems 1.1 and 2.1 and §§2–3](https://arxiv.org/html/2611.40980v1) · [Di Marino, Lewin and Nenna, antecedent on midpoint interaction costs](https://arxiv.org/abs/2201.06859)

## 3. Formal quantum mechanics: a theorem can depend on one word

Yin and coauthors report that AI agents built a Lean 4 library on a fixed layer of finite-dimensional quantum postulates. Their audit of 505 formalized textbook items judged 433 complete, 56 partial and 16 borderline. The paper distinguishes checking a proof from checking that the formal statement captures the intended physics. Its worked example is Nielsen and Chuang Exercise 4.32, formalized as an **unread** local measurement leaving the other system's reduced state unchanged.

I checked a Bell pair with a two-outcome local measurement on Alice. Its measurement operators were

\[
K_0=\begin{pmatrix}1&0\\0&c\end{pmatrix},\qquad
K_1=\begin{pmatrix}0&s\\0&0\end{pmatrix},\qquad c^2+s^2=1,
\]

with real \(c,s\). When Bob does not condition on Alice's outcome, his state is \(I/2\). In the general argument, the expectation of a Bob observable \(B\) summed over Alice's outcomes is

\[
\sum_i \operatorname{Tr}\!\left[(K_i^\dagger K_i\otimes B)\rho\right]
=\operatorname{Tr}\!\left[(I\otimes B)\rho\right],
\]

by completeness and cyclicity of the trace.

For the concrete check, SymPy verified the identities symbolically using the rational parametrization \(c=(1-x^2)/(1+x^2)\), \(s=2x/(1+x^2)\). At \(x=1/2\), the jump branch has probability \(8/25\) and Bob's state conditioned on that branch is \(|1\rangle\langle1|\). At \(x=0\), that branch has zero probability, so conditioning on it is undefined. This illustrates why a proof request should carry both the outcome-selection semantics and the nonzero-probability assumption where needed. Learning which subensemble was selected requires outcome information.

The algebra above is independent of Lean. I inspected the published theorem statement and repository and did not rebuild the upstream library.

[Yin et al., results and Exercise 4.32](https://arxiv.org/html/2612.02353v1) · [AxQMLib](https://github.com/Axiomatic-AI/AxQMLib)

## What carries forward into Merlin

- Keep a history-dependent field and its endpoint summary as different observables. The null-cone test shows exactly what the endpoint loses.
- Put the domain and assumptions beside each computational rule. A convex decreasing repulsion and a decreasing shoulder both repel. The lattice witness shows why their energy guarantees differ.
- Keep unread, postselected and impossible measurement branches distinct. The density-matrix tests can become fixtures for later Lean integration. Xenomaths and glyph notation contribute exact representations here. Continuum geometry and occupancy axes preserve the corresponding operations. A fuzzy score would have no role in the exact acceptance checks.

## Evidence and reproduction

- Merlin Production's Crossref and arXiv searches did not return the December 1 formalization preprint. I retrieved that paper and both other preprints from arXiv directly. Merlin's follow-up search retrieved the published optimal-transport antecedent and a prior electron-energy convexity counterexample. It matched the saved Crossref response's SHA-256 `4b227dcc1928397fa1e8045735501d35369465e8d2ae7ac1b09e12b42f8531b8` on recomputation. I ran the calculations locally. Studio inference was not used.
- The accompanying script runs with NumPy, SciPy and SymPy. Run environment was Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0 and SymPy 1.14.0. Script SHA-256 `2e3df15e72e62be45c7d9c75448bac6d77c96a6ba7e3e975b367adebea5e6664`. The checks are classical calculations, a finite-dimensional simulation and symbolic identities. No physical measurements were taken.
