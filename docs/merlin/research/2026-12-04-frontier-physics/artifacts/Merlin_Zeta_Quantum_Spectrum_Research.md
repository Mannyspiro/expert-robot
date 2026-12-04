# Which quantum system would have the zeta zeros as energy levels?

No identified system has an accepted proof of the required exact spectrum. The Hilbert–Pólya idea asks for a self-adjoint operator derived from independently specified arithmetic or dynamics. Random matrices explain the resemblance in local spacing. The explicit formula gives a more selective target for a candidate: the full signed, weighted prime-power trace. Our numerical checks recovered both fingerprints from Andrew Odlyzko's first 100,000 tabulated zeros.

[Clay Mathematics Institute](https://www.claymath.org/millennium/Riemann-Hypothesis/) · [Institute for Advanced Study, primes and random matrices](https://www.ias.edu/ideas/2013/primes-random-matrices)

## Which numbers would be the energies?

The objects are the nontrivial zeros of \(\zeta(s)\), not the prime numbers themselves. For a zero \(\rho=\beta+i\gamma\), the corresponding candidate spectral parameter is

\[
E=\frac{\rho-\frac12}{i}=\gamma-i\left(\beta-\frac12\right).
\]

If every such parameter is a genuine eigenvalue of a self-adjoint operator, it is real, hence \(\beta=\frac12\). A diagonal operator built by entering the ordinates \(\gamma\) of a computed zero table will have those real values irrespective of the real parts of the original zeros. The missing step is an independently defined operator and a proof that its spectral equation captures the full complex zero set, with multiplicities. Within its finite height range, the interval-arithmetic result of Platt and Trudgian supplies direct verification of the critical-line property.

A precise target uses \(\xi(s)=\tfrac12s(s-1)\pi^{-s/2}\Gamma(s/2)\zeta(s)\) and \(\Xi(z)=\xi(\tfrac12+iz)\). For example, a positive self-adjoint operator \(H\) with discrete spectrum and trace-class \(H^{-2}\) would suffice if one could prove the entire-function identity

\[
\frac{\Xi(z)}{\Xi(0)}=\det\bigl(I-z^2H^{-2}\bigr).
\]

The determinant vanishes at the positive and negative eigenvalues of \(H\), with the associated multiplicities. This formulation makes both directions of the spectral claim explicit. A physical interpretation could also derive dynamics and units, but abstract operator theory alone can pose the mathematical problem.

[Clay problem statement](https://www.claymath.org/millennium/Riemann-Hypothesis/) · [Platt and Trudgian's rigorous finite verification](https://arxiv.org/abs/2004.09765)

## What level repulsion tells us

Wigner used random matrices to model statistical properties of complex nuclear spectra. In a random-matrix model it is the eigenvalues that exhibit repulsion. The matrices are sampled from a specified ensemble. For example, the GUE joint eigenvalue density has a factor \(\prod_{i<j}|E_i-E_j|^2\), so near-coincidences are suppressed. GUE is the symmetry class associated with chaotic dynamics without the relevant time-reversal symmetry. Nuclear spectra have their own symmetry classes. Many different Hamiltonians can share the same normalized spacing laws.

Montgomery's pair-correlation theorem gives restricted information under RH. Dyson recognized the GUE correlation law suggested by the result. The full conjecture goes beyond that theorem. Odlyzko supplied extensive numerical tests. In this report I used the ratio of consecutive gaps as a separate, simpler statistic.

[Montgomery's paper](https://public.websites.umich.edu/~hlm/paircor1.pdf) · [Odlyzko's spacing study](https://www.jstor.org/stable/2007890) · [Atas et al. on gap ratios](https://arxiv.org/abs/1212.5611) · [Random matrices and nuclear spectra](https://www.mdpi.com/2073-8994/1/1/64)

### Executed spacing comparison

For two consecutive positive gaps \(g,h\), use \(r=\min(g,h)/\max(g,h)\). A smooth local rescaling cancels to first order in this ratio. I used the raw ordinates in three fixed disjoint index blocks, 1–20,000, 40,001–60,000, and 80,001–100,000, without crossing block edges. The GUE comparison used the central 64 eigenvalues of each of 128 independently drawn \(96\times96\) complex Hermitian Gaussian matrices. The Poisson comparison was analytic: \(F(r)=2r/(1+r)\), from independent exponential gaps.

| Spectrum | Gap ratios | Mean ratio | Largest CDF difference from zeta on a 1,001-point grid |
| --- | ---: | ---: | ---: |
| Zeta zeros | 59,994 | 0.61135 | — |
| GUE sample | 7,936 | 0.59636 | 0.03040 |
| Poisson | Analytic | 0.38629 | 0.37050 |

The three zeta means were 0.61340, 0.61058, and 0.61008. This is a finite descriptive comparison. The zeta and GUE curves visibly differ, and the ratios overlap within sequences, so no independence-based significance test was used.

## What the primes tell us

The trace-formula analogy compares \(\log p\) with the primitive periods of a putative dynamics, and \(m\log p\) with their repetitions. In the explicit formula the prime-power weight is \(\Lambda(n)/\sqrt n\), with \(\Lambda(p^m)=\log p\). The sign matters. A candidate has to account for the weighted terms and the mean level density together. A list of primes acting as literal energy levels would miss this relationship.

I computed a cosine trace at \(t=\log n\), for each integer \(2\le n\le31\). Write \(W(E)=e^{-(E-T)^2/(2\sigma^2)}\). The measured normalized trace was

\[
A_T(t)=\frac{\sqrt{2\pi}}{\sigma}\left[
\sum_\gamma W(\gamma)\cos(t\gamma)
-\int W(E)\bar d(E)\cos(tE)\,dE\right],
\quad
\bar d(E)=\frac{\Re\psi(1/4+iE/2)-\log\pi}{2\pi}.
\]

Here \(\psi\) is the digamma function and the sum uses the tabulated positive ordinates near \(T\). The Fourier transform of the windowed cosine is a sum of two Gaussians centered at \(\pm t\). Under the convention \(\widehat h(u)=\int h(E)e^{-iuE}\,dE\), the prime-power term in the explicit formula is

\[
-\frac{1}{2\pi}\sum_{n\ge2}\frac{\Lambda(n)}{\sqrt n}
\bigl(\widehat h(\log n)+\widehat h(-\log n)\bigr).
\]

At \(t=\log n\), the matching term gives \(-\Lambda(n)/\sqrt n\) after normalization. Neighboring frequencies give small window-dependent corrections. The exact explicit formula also has pole contributions, and this implementation truncates the Gaussian and approximates the integral numerically. The comparison tests the isolated-line approximation using observable heights. It gives no rigorous remainder bound outside the tabulated region.

[Berry and Keating, §2](https://michaelberryphysics.wordpress.com/wp-content/uploads/2013/06/berry307.pdf) · [Weil's explicit formula, Murty](https://cjhb.site/Files.php/Books/Book%20Series/GTM/206%20Problems%20in%20Analytic%20Number%20Theory%20%20M.%20Ram%20Murty.pdf)

### Executed prime-power comparison

The fixed centers were \(T=5{,}000,25{,}000,65{,}000\), with \(\sigma=180\), a cutoff at seven standard deviations and no fitted amplitude. The tested frequencies included 17 prime powers and 13 integers that are neither primes nor prime powers. In each negative control, I mapped the window to the smooth level-count coordinate, permuted the gaps, and mapped back. This keeps the gap multiset in the smooth coordinate and the window endpoints while changing their order. The fixed maximum absolute error threshold was 0.005 in normalized trace units.

| Center \(T\) | Zeros in window | Maximum observed error across all 30 frequencies | Median maximum error after gap shuffling | Shuffles meeting threshold |
| ---: | ---: | ---: | ---: | ---: |
| 5,000 | 2,675 | \(1.84\times10^{-8}\) | 0.832 | 0 of 64 |
| 25,000 | 3,324 | \(1.26\times10^{-8}\) | 0.826 | 0 of 64 |
| 65,000 | 3,707 | \(9.13\times10^{-9}\) | 0.824 | 0 of 64 |

All 51 prime-power observations had the predicted negative sign. The largest magnitude at a non-prime-power frequency was \(1.84\times10^{-8}\). Doubling the numerical integration grid changed the unnormalized background by at most \(5.45\times10^{-11}\). This test reproduces a consequence of a known arithmetic identity. It shows why matching spacing is too weak to identify the missing quantum system.

The Xenomaths interpretation is an exact choice of phase coordinate, \(E\log n\pmod{2\pi}\), with algebraic weights determined by prime powers. A glyph can encode a phase rotation and the sign of its contribution. Such a notation can preserve the trace calculation, but a dynamical proposal needs a Hilbert space, an operator domain, and a mechanism for generating these phases and weights from its own rules.

## Which candidate comes closest?

| Candidate | Established or reported result | Missing step toward the full answer |
| --- | --- | --- |
| **Berry–Keating \(xp\)** | The phase-space cutoff of the classical scaling Hamiltonian gives the leading smooth counting terms. | A spectral construction explaining the exact fluctuations and producing all zeros. |
| **Connes's adèle-class construction** | A trace-formula framework interprets critical zeros as an absorption spectrum, and potential off-critical zeros as resonances. | The framework does not establish the absence of all off-critical zeros. |
| **Connes–Consani–Moscovici, Zeta Spectral Triples** | A family of self-adjoint operators from prime data and a rank-one modification of the scaling operator. The authors report accurate low-lying eigenvalues with finite prime cutoffs. | Establish the required limit, with control strong enough in the complex plane to recover \(\Xi\) and its complete zero set. |
| **Trapped-ion Floquet qubit** | An engineered periodic drive detects selected zeros of supplied functions through quasienergy crossings and coherent dynamics. | A positive comparison for emulation. Obtaining the drive from the target function leaves the independent spectral derivation open. |
| **Bender–Brody–Müller Hamiltonian** | A proposed difference-operator construction connects a boundary condition to zeta zeros. | Its spectral route does not supply an accepted self-adjoint realization proving RH. Bellissard identifies objections to the proposed proof strategy. |

[Berry–Keating](https://doi.org/10.1137/S0036144598347497) · [Connes](https://arxiv.org/abs/math/9811068) · [Spectral triples](https://arxiv.org/abs/2511.22755) · [Trapped-ion experiment](https://www.nature.com/articles/s41534-021-00446-7) · [Difference-operator proposal](https://arxiv.org/abs/1608.03679) · [Bellissard's response](https://arxiv.org/abs/1704.02644)

The simplest scaling model can be rejected as the complete operator by a direct calculation. In units \(\hbar=1\), symmetrizing \(xp\) gives \(-i(x\,d/dx+1/2)\) on the positive half-line. The unitary change of variables \(y=\log x,\ g(y)=e^{y/2}f(e^y)\) carries it to \(-i\,d/dy\) on the full line with continuous spectrum. On a fixed interval of logarithmic length \(L\), a self-adjoint phase-twisted periodic boundary \(g(L)=e^{i\theta}g(0)\) gives eigenvalues \((2\pi k+\theta)/L\) for \(k\in\mathbb Z\). Its positive-level count is linear. The zeta counting law instead starts with \(T/(2\pi)[\log(T/(2\pi))-1]\). Berry and Keating's separate semiclassical cutoff recovers this growth from a phase-space area. The simple fixed-interval quantization cannot.

The strongest candidate to investigate next is the spectral-triple family. Its outlook proposes convergence of normalized regularized determinants, followed by Hurwitz's theorem. A finite sweep could predeclare the prime cutoffs and truncation sizes, then track spectra on withheld zero ranges, the prime-power trace, and the error of the normalized determinant on fixed complex contours. The controlling question is convergence as both cutoffs change. The numerical checks in this report used the true zeros and did not run the spectral-triple construction.

[Berry–Keating scaling and counting argument](https://michaelberryphysics.wordpress.com/wp-content/uploads/2013/06/berry307.pdf) · [Spectral triples, §§5–7](https://arxiv.org/abs/2511.22755)

## Evidence and reproduction

- Merlin Production retrieved the Berry–Keating paper metadata from Crossref via its literature queue. The host recomputed and matched SHA-256 `e2edb89406fbb87105c813f12de6350f4d451eae58ad0cea066c25092d2da9d9` on the saved provider response. I read the original papers independently and ran the calculations locally. Studio inference was not used.
- The input was Odlyzko's public `zeros1` table, SHA-256 `3436c916a7878261ac183fd7b9448c9a4736b8bbccf1356874a6ce1788541632`. It contains 100,000 tabulated ordinates. The run used Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0 and Matplotlib 3.10.8, with random seed 20261204. [Source and stated precision](https://www-users.cse.umn.edu/~odlyzko/zeta_tables/)
- Run the accompanying Python script to reproduce the metrics and PNG. It downloads the pinned public table by default or accepts a local copy via `--zeros PATH`. NumPy, SciPy and Matplotlib are required. Script SHA-256 `9db5e7196285431739d6919ef1b546a88348b972d8bee4f72d9dd8f1cfca6074`.
