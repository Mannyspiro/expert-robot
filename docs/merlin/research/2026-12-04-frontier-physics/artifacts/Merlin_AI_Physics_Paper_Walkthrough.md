# Three AI-assisted physics papers with Merlin

These papers span an analytic radiation calculation, a perturbative claim about a phase transition, and a published analysis of archived collider measurements. Each supplies a different check that can carry over to Merlin. I selected them because their methods have small, executable examples and the AI contributions are explicitly documented.

| Paper | AI contribution described by the source | Independent check in this walkthrough |
| --- | --- | --- |
| Brenner, Cohen-Addad and Woodruff, *Solving an Open Problem in Theoretical Physics using AI-Assisted Discovery* | Gemini Deep Think with tree search and numerical feedback produced six solution methods for a cosmic-string radiation integral. | Implemented the published Legendre Galerkin method and checked against independently computed direct sphere integrals. |
| Claude (Anthropic), *The Hawking–Page transition at weak coupling* | The preprint credits Claude with the perturbative calculation of the Polyakov-loop quartic coefficient. | Solved the reported effective potential for coexistence with the paper's coefficient as input. |
| Badea et al., *Agentic AI—Physicist Collaboration in Experimental Particle Physics* | Physicists directed AI agents that implemented and iterated an analysis of archived ALEPH events. | Derived an exact small-event thrust oracle and ran a synthetic detector-response and unfolding check. |

## 1. Cosmic strings: use symmetry to reduce an oscillatory integral

The preprint treats radiation harmonics of the Garfinkle–Vachaspati loop family. The loop geometry enters through an opening angle \(\alpha\). The paper writes the power at positive integer harmonic \(N\) as a prefactor times a spherical integral,

\[
P_N=\frac{32G\mu^2}{\pi^3N^2}I(N,\alpha),\qquad
I(N,\alpha)=\int_{S^2}f_N(\hat u\cdot\hat a)f_N(\hat u\cdot\hat b)\,d\Omega,
\]

where \(\hat a\cdot\hat b=\cos\alpha\) and
\[
f_N(t)=\frac{1-(-1)^N\cos(N\pi t)}{1-t^2}.
\]

At \(t=\pm1\), numerator and denominator both vanish. For integer \(N\), the quotient has a removable endpoint and tends to zero. For direct integration I wrote the numerator as \(2\sin^2[N\pi(1-|t|)/2]\). This measures the small quantity directly and avoids cancellation in \(1-\cos x\).

The Galerkin route expands the even \(f_N\) in Legendre polynomials, \(f_N=\sum_{\ell\text{ even}}C_\ell P_\ell\). Multiplying by \(1-t^2\) and projecting against the same basis produces a tridiagonal system on even degrees, since \(t^2P_\ell\) only involves degrees \(\ell-2,\ell,\ell+2\). The right side is known in spherical Bessel functions. Rotational orthogonality then gives

\[
I(N,\alpha)=4\pi\sum_{\ell\text{ even}}\frac{C_\ell^2}{2\ell+1}P_\ell(\cos\alpha).
\]

This is a diagonalization of the angular convolution. The original two-axis integral becomes a one-dimensional sequence of weights determined solely by \(N\), which can then be reused for any angle.

I implemented the paper's Galerkin system and compared it with Gauss–Legendre latitude quadrature and a uniform azimuth grid. I checked seven harmonics from \(1\) to \(64\) and eight angles, including aligned, opposite, nearly aligned and orthogonal axes. Over all 56 cases, changing the direct grid from \(256\times512\) to \(384\times768\) changed the result by at most \(4.69\times10^{-13}\) relatively. The degree-256 Galerkin result agreed within \(3.90\times10^{-13}\). These are agreement checks in double precision.

| Highest angular degree | Largest relative error at harmonic \(N=64\) |
| ---: | ---: |
| 64 | 8.81% |
| 128 | 0.849% |
| 256 | \(3.90\times10^{-13}\) |

The calculation gives Merlin a concrete method for oscillatory angular kernels. Establish the removable limit, choose a basis adapted to the symmetry, and test the truncation at higher harmonics before reusing it. The exact series and its finite evaluated approximation have different error properties. The calculation concerns a theoretical loop family. It does not establish that cosmic strings produce a measured gravitational-wave background.

[Brenner, Cohen-Addad and Woodruff, equations (1)–(4), (21) and §5.1](https://arxiv.org/abs/2603.04735)

## 2. Hawking–Page: extract the consequence of a negative quartic

The AI-written preprint studies large-\(N\), weakly coupled \(\mathcal N=4\) super Yang–Mills on \(S^3\). The order parameter \(u=|u_1|\) is the magnitude of the first Polyakov-loop moment. The author reports \(b\simeq-1.481\times10^{-3}\lambda^2\) for the quartic coefficient of its effective action. The paper infers a first-order deconfinement transition with a saddle pattern analogous to the gravity-side Hawking–Page transition. The reported result is for this model and this coupling regime.

One instructive contribution can be worked out without the three-loop machinery. The symmetry takes \(u_j\) to \(e^{ij\theta}u_j\), so the coupling \(u_1^2\overline{u_2}\) has total phase charge zero. Completing the square in a massive \(u_2\) contributes \(-|\kappa|^2/m_2^2\) to the quartic of \(u_1\). This explains one negative contribution to \(b\). The paper computes other terms and reports checks against simpler sectors, a mismatch in one pure-glue comparison and terms calculated by only one engine. This walkthrough takes the combined coefficient as an input.

For \(0\le u\le1/2\), the leading reduced potential is \(m^2u^2+bu^4\). Beyond \(u=1/2\), the large-\(N\) eigenvalue constraint adds a wall

\[
V(u)-u^2,\qquad V(u)=\frac14-\frac12\log[2(1-u)].
\]

At weak coupling, the \(u=0\) minimum and the one near \(u=1/2\) have equal action approximately when \(m^2=|b|/4\). The intermediate extremum is unstable at \(u_s=\sqrt{m^2/(2|b|)}\). I found the gapped stationary minimum by solving \(S(u)=S'(u)=0\) after eliminating \(m^2\), then scanned the potential independently for lower values.

| Input coupling \(\lambda\) | Gapped minimum \(u\) at equal action | \(m^2/|b|\) |
| ---: | ---: | ---: |
| 0.40 | 0.503888 | 0.252593 |
| 0.20 | 0.501934 | 0.251290 |
| 0.10 | 0.500965 | 0.250643 |
| 0.05 | 0.500482 | 0.250321 |

I separately solved the free one-particle partition equation \(z(x_H)=1\) and recovered \(x_H=7-4\sqrt3\) and \(T_H^{(0)}R=0.37966286\) in natural units with sphere radius \(R\). With the paper's slope \(x_Hz'(x_H)=3/2\) and its \(b\), the leading \((T_H-T_c)/T_H\) is \(9.3713\times10^{-5}\lambda^2\). This reproduces the paper's quoted leading consequence; the small numerical shifts in the table use the truncated effective potential with the wall retained. They are not precision predictions for the full theory. This pass did not independently calculate the three-loop coefficient or establish what happens at all intermediate couplings.

[Claude, *The Hawking–Page transition at weak coupling*, §§2–3, 7–8](https://hexagonmath.org/pdf/2611.00175v1) · [Anthropic's account of the AI contribution](https://www.anthropic.com/research/claude-black-hole-physics) · [State of Proof review status](https://stateofproof.org/paper-watch/hexagon-2611-00175)

## 3. Collider thrust: verify the observable and challenge the detector model

The published paper analyzes electron–positron collisions at \(91.2\) GeV using archived ALEPH events. Thrust measures how strongly an event's three-momenta line up along one axis. The paper constructs a detector response from Monte Carlo events, applies iterative Bayesian unfolding and makes additional event-selection corrections and uncertainty estimates. It is a useful example of AI agents working inside a measurement process with physicist guidance and a published comparison.

The observable is

\[
T=\max_{\|\hat n\|=1}\frac{\sum_i|\mathbf p_i\cdot\hat n|}{\sum_i\|\mathbf p_i\|}.
\]

For a fixed axis, each absolute value is the maximum of its two signed versions. The two maxima then exchange order and give an exact finite check:

\[
T=\frac{\max_{s_i=\pm1}\|\sum_i s_i\mathbf p_i\|}{\sum_i\|\mathbf p_i\|}.
\]

Reversing all signs changes nothing, so one sign may be fixed. This is exponential in event size, which makes it a useful reference for small fixtures. Two opposite momenta give \(T=1\). Three equal momenta 120 degrees apart give \(T=2/3\). The implementation also preserved thrust under a common orthogonal transformation, rescaling and particle permutation on 64 seeded momentum-balanced events. This transfers the signed-vector representation from the earlier Xenomaths prefix project to a different objective, the maximum terminal resultant.

I then constructed a synthetic three-bin truth spectrum \((1200,3000,5800)\) and a response \(R_{ij}=P(\text{detector bin }i\mid\text{truth bin }j)\). The column sums are efficiencies, so missed events are represented explicitly. The detector expectations were \((1364,2668,4964)\). Starting from a flat prior, the iterative estimate was updated by

\[
t_j^{\rm new}=t_j\frac{1}{\epsilon_j}\sum_i R_{ij}\frac{d_i}{(Rt)_i}.
\]

I ran the same algorithm with the generating response and with a different migration matrix having the same efficiencies. Error below is the sum of absolute bin deviations divided by the reference total.

| Response used | Iterations | Relative error against detector spectrum after refolding | Relative error against known truth |
| --- | ---: | ---: | ---: |
| Generating response | 4 | 1.50% | 2.40% |
| Generating response | 200 | \(2.53\times10^{-17}\) | \(9.10\times10^{-17}\) |
| Wrong migration, same efficiencies | 4 | 1.81% | 9.70% |
| Wrong migration, same efficiencies | 200 | \(3.46\times10^{-13}\) | 9.81% |

Both responses can reproduce the observed detector counts. Their unfolded spectra differ. This is a concrete reason to require validation with independently varied detector and event-generator models, in addition to refolding. The test isolates the inverse problem. It did not reprocess ALEPH's detector data or reproduce the experiment's uncertainty budget.

[Published ALEPH analysis](https://doi.org/10.53941/hihep.2026.100010) · [Detailed arXiv version, observable and unfolding sections](https://arxiv.org/abs/2603.05735) · [Prior Xenomaths signed-prefix study](Merlin_Xenomaths_Proof_Techniques.md)

## What Merlin can reuse

- **Radiation and simulation.** Keep an independent direct quadrature next to each symmetry-reduced implementation. For a new setup, vary frequency, angle and resolution together. The spectral basis uses continuum symmetry while the test controls finite truncation.
- **Phase and glyph research.** Encode winding charge \(j\) as the exact transformation rule of moment \(u_j\). Charge conservation checks whether products may appear before their coefficients are calculated. The critical transition also depends on positivity of the eigenvalue density and equality of the free energies. Phase labels alone cannot decide it.
- **Model-based measurements.** For small events, use exhaustive signed momenta as an independent oracle. Carry generator truth, detector response, reconstructed observations and response variants through the whole calculation. Independent axes of the response have concrete meanings. Fractional efficiencies are probabilities, so fuzzy scores add no information to this check.

The next measurable extension is a resolution rule for the spherical Galerkin model. The current results suggest increasing the highest angular degree with harmonic number. A justified rule needs a quantitative bound on omitted modes, or tests on held-out harmonics and angles with budgets set before comparison. The test harness already contains an independent quadrature baseline.

## Evidence and reproduction

- Merlin Production retrieved the published ALEPH analysis through Crossref job `87b9e0604c1746a3963765d8b7660056`, matching DOI `10.53941/hihep.2026.100010`. The host matched recorded and recomputed SHA-256 `aee9b813520ab62cfc49023ae57a81b0396a0becafbc328d5da13aba4d383ef7` for the saved provider response. I read the original papers and ran all calculations locally. Studio inference was not used.
- Run the accompanying Python script with NumPy and SciPy. The run used Python 3.12.16, NumPy 2.3.5 and SciPy 1.17.0. The script SHA-256 is `078d20e02ef9798b6dabab0f2d081ed9be3a1d2201f006c7428ee82e87a8cd40`. The checks include bounded numerical agreements, exact identities derived in this walkthrough and a synthetic inverse problem. No new physical observations were taken.
