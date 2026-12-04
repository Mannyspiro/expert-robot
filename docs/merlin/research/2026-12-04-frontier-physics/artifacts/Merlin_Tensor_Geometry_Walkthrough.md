# Euclidean tensor geometry with Merlin

The November 24, 2026 preprint assigns an algebraic price to tensor correlations placed in Euclidean space. One common bit across several sites costs the normalized mean width of their convex hull. The direct application to Merlin is a lower bound for replicating a common label across spatial sites. The four-state phase glyph supplies a precise boundary on that application. Its two readings recover the phase, but every Euclidean representation distorts at least one of the shortest-arc distances.

[OpenAI preprint and source](https://github.com/openai/math/tree/main/preprints/Euclidean-geometry-in-the-asymptotic-spectrum-of-tensors-November-24-2026)

## 1. What has a price

Place one tensor factor at each site in a finite set \(S\). The diagonal tensor

\[
\Delta_S(q)=\sum_{j=1}^{q}\bigotimes_{s\in S}e_j
\]

represents a single \(q\)-valued label whose value agrees at every site. If a site has several factors, combine them into one local space. A spectral point \(F_S\) multiplies under tensor product, adds under block direct sum, and is monotone under local linear maps. A compatible price \(H\) is a scaled base-two logarithm of \(F_S\). Compatibility says that adjoining unused sites does not affect the price. Tensor products add prices, so separately supplied resources have additive costs.

Theorem 1.1 constructs such prices over any field with sites in a real Hilbert space. A binary wire between \(a\) and \(b\) has price \(\|a-b\|\). Theorem 5.3 forces the common-label price on a Euclidean flat:

\[
H(\Delta_S(q))=W(S)\log_2 q,
\qquad
W(S)=\sqrt{2\pi}\,\mathbb E \max_{s\in S}\langle g,s\rangle .
\]

Here \(g\) is standard Gaussian in a Euclidean space containing the finite placement. The factor normalizes a segment to its length. For example, for endpoints \(0,v\), the expected maximum is \(\|v\|/\sqrt{2\pi}\). The price has units of the chosen distance scale times a base-two log of label cardinality. Interpreting that log as Shannon entropy requires a uniform random label.

[Theorem 1.1, §2 and Theorem 5.3](https://mathcommunity.github.io/oai-math-revised/papers/Euclidean-geometry-in-the-asymptotic-spectrum-of-tensors-November-24-2026/paper.pdf)

## 2. Why the formula has this shape

Fix a direction \(u\) and project every site to \(u\cdot s\). A threshold cut splits a common label exactly when its threshold lies between the least and greatest projection. Across such a cut the diagonal tensor flattens to a matrix of rank \(q\). On an unsplit cut its rank is one. The integral of the log rank over thresholds in that direction therefore equals the projection span times \(\log_2 q\).

In the plane, average the projection span over directions and multiply by \(\pi/2\). To see the half-perimeter result, walk around a convex polygon. The total variation of the projected walk is twice the span. If \(e\) is an edge vector, integrating its absolute projection over half a turn gives \(2\|e\|\). Hence the integral of the span over half a turn is the perimeter, and the normalization yields half of it. For a collinear set the result is the distance between its extreme sites.

This computation evaluates the diagonal. Extending it to arbitrary tensors requires more. Take a horizontal and vertical binary wire on a square, and use the two midline cuts. The two cut-rank pairs are \((2,1)\) and \((1,2)\). Exponentiating an equally weighted average of the log ranks gives \(\sqrt2\) on each wire and \(3\) on their block direct sum. Additivity would require \(2\sqrt2\). This is the paper's small witness that an average of log ranks does not generally define a spectral point.

The paper obtains exact geodesic extensions and jointly convex placement prices, and its crossing identity yields CAT(0) comparison in a geodesic spectral space. On an existing Euclidean flat, convexity and discarding a leg show that adding a site inside the convex hull leaves the diagonal price unchanged. The copying inequality and a restriction of independent triangle wires fix triangle prices. Approximation by triangle support functions then gives the general mean-width law. Establishing that there are spectral flats of every finite dimension is a separate argument. Parts II–III use exclusion of higher-dimensional cubes, routing, network compression, and a diagonal contradiction. Section 6 passes to Hilbert-space prices through compatibility and limits.

[Introduction, Theorem 1.2, and §§3–6](https://mathcommunity.github.io/oai-math-revised/papers/Euclidean-geometry-in-the-asymptotic-spectrum-of-tensors-November-24-2026/paper.pdf)

## 3. Worked controls and a routing experiment

For the \(3\)-\(4\)-\(5\) triangle, the same three sites support different tensor resources.

| Resource | Calculation | Price |
| --- | --- | ---: |
| One common bit at all three sites | \((3+4+5)/2\) | 6 |
| One common label with eight values | \(6\log_2 8\) | 18 |
| Three independent binary wires around the triangle | \(3+4+5\) | 12 |
| Two binary wires on the cheapest tree using only the three given sites | \(3+4\) | 7 |

The tree of price 7 can supply the common bit by locally equating the wire labels. With all three edges available, the largest shortest-path distance is 5, so the spectral price 6 improves that lower bound. The paper's Proposition 5.2 also bounds the additional price of copying a label already common to several sites even when it is part of a larger tensor. In the unit square, a new copy at its center gives increment 0. A new copy at \((2,1/2)\) gives diagonal price increment \((\sqrt5-1)/2\), about 0.618, since the right edge is replaced by two longer edges. For a more general tensor carrying the common bit, those increments are upper bounds on the price increase.

In the routing control, terminals \(A,B,C,D\) are the four corners of a unit square in order. The first allowed graph has the four perimeter links. The second keeps \(AB\) and \(BC\), and reaches \(D\) from \(A\) by a three-link detour outside the square. Each link is one unit long and carries the same single label when used. Exact subset search gives minimum tree lengths 3 and 5. Both terminal sets have spectral price 2. The largest shortest-path distance between terminals gives a graph-based lower bound of 2 and 5 respectively. Every connecting tree must contain a path between the two farthest terminals. Keeping the graph therefore closes the gap in the detour control.

For an additional numerical check, I compared an independent angular-projection implementation with the half-perimeter formula on all 511 nonempty subsets of a \(3\times3\) integer grid. With 2,048 midpoint directions per subset and a preselected error tolerance of \(10^{-5}\), the largest difference was \(3.92\times10^{-7}\). The same run passed 2,295 one-site monotonicity checks and 120,975 submodularity checks on distinct intersecting pairs, each with tolerance \(10^{-12}\). These are finite checks under the stated arithmetic. The script runs with Python 3.12 and the standard library.

The submodularity check has a geometric explanation. When two site sets intersect, their projection intervals overlap in every direction. The interval of their union is the union of the intervals. The interval of their intersection fits inside the overlap. Taking lengths and averaging yields \(W(A\cup B)+W(A\cap B)\le W(A)+W(B)\). The intersection hypothesis matters. Two distinct singletons each have width zero and their union has positive width.

[Proposition 5.2 and Theorem 5.3](https://mathcommunity.github.io/oai-math-revised/papers/Euclidean-geometry-in-the-asymptotic-spectrum-of-tensors-November-24-2026/paper.pdf)

## 4. An exact result for the four-state phase glyph

The existing phase-character file uses \(\chi=(0,1,0,-1)\) and reads both \(\chi(r)\) and \(\chi(r+1)\), with the index taken modulo 4. The ordered pairs are \((0,1),(1,0),(0,-1),(-1,0)\). The four residues still decode exactly. Viewed as points, their adjacent chord lengths are \(\sqrt 2\) and their opposite chord lengths are 2.

Measure intrinsic ring distance by the number of quarter-turns along the shortest arc. The four edges have length 1 and the two opposite distances have length 2. Every Hilbert-space quadruple \(a,b,c,d\) satisfies

\[
d(a,c)^2+d(b,d)^2\ \le\
d(a,b)^2+d(b,c)^2+d(c,d)^2+d(d,a)^2.
\]

Expanding norms shows that the right side minus the left side is \(\|a+c-b-d\|^2\). Ring distances give \(8\le4\), a contradiction. The chord representation satisfies equality with \(8=8\), and uniform rescaling of either metric leaves the obstruction intact. The finite check used exact integers for the squared distances.

The same inequality gives the best possible distortion. Rescale an arbitrary Euclidean embedding so that no pair contracts and every pair stretches by at most a factor \(D\). The diagonals then contribute at least 8 to the inequality and the sides at most \(4D^2\). Thus \(D\ge\sqrt2\). The original phase readings attain this bound: the opposite pairs keep distance 2 and the adjacent pairs stretch from 1 to \(\sqrt2\). The encoding is optimal for the worst pairwise distortion of this specific four-state metric.

Use the chord model when a cost is genuinely about Euclidean placement. For a ring handoff, use shortest-arc travel or the measured weighted transition graph, according to the workflow. The phase readings preserve the state and cyclic order. They cannot transfer the Euclidean theorem to intrinsic ring distances. This also leaves the prior handoff objective intact as a different optimization: choosing which ordered local merge rules to enable.

Existing phase-character definitions · Weighted handoff study

## 5. Computation and physics implications

- **Arithmetic circuits.** A network of independent wire tensors starts with the sum of their prices. Local contractions can only lower the price. This lets a suitably placed output tensor impose a lower bound on the resources of a candidate network. The matrix multiplication companion reports \(\omega=9/4\). An external paper by Amir Shpilka rederives the upper bound. The current OpenAI catalogue also describes Lean statements for the square exponent and invariance under division, while excluding the manuscript's specific finite-size bound \(\lceil n^{9/4}/2\rceil\) from its stated formal coverage. These are arithmetic statements. A timing claim for an implementation would require a separate benchmark. [Matrix multiplication companion](https://github.com/openai/math/blob/main/preprints/The-matrix-multiplication-exponent-is-nine-fourths-November-24-2026/README.md) · [Lean catalogue](https://github.com/openai/math/blob/main/lean/docs/379.md) · [Shpilka's upper-bound derivation](https://eccc.weizmann.ac.il/report/2026/281/)
- **Combinatorics.** The sunflower companion reports a fixed-petal exponential bound. For each fixed \(r\ge3\), there is a constant \(C_r\) such that more than \(C_r^k\) distinct \(k\)-element sets force \(r\) sets with identical pairwise intersections. This is a different application of the same price machinery. OpenAI's Lean scope gives the fixed-base statement and identifies a sharper quantitative dependence as outside its formalization. [Sunflower companion](https://github.com/openai/math/blob/main/preprints/An-exponential-bound-for-sunflowers-November-24-2026/README.md) · [Lean catalogue](https://github.com/openai/math/blob/main/lean/docs/379.md)
- **Quantum information.** Over the complex field, the normalized binary diagonal can be prepared as a GHZ state. The common label in its computational-basis readout can also be produced by a separable mixture of the all-zero and all-one states. Those preparations agree on the computational-basis distribution and differ on the global \(X^{\otimes n}\) measurement, whose expectation is 1 for the plus GHZ state and 0 for the mixture. Reading the shared label alone gives no access to that coherence.
- **Quantum gravity.** Holographic models also connect tensor-network or state structure with geometry. In the Ryu–Takayanagi prescription the relevant quantity is an entropy associated with a bulk minimal surface under holographic assumptions. This preprint uses an algebraic spectral invariant of a tensor with Euclidean placements. Its attainable conclusion here is a mathematical link between correlation structure and geometry. A gravity proposal would need a state-to-geometry dictionary, a dynamics, and a prediction that could distinguish it from an existing model. [Ryu and Takayanagi](https://arxiv.org/abs/hep-th/0603001) · [Pastawski, Yoshida, Harlow and Preskill](https://arxiv.org/abs/1503.06237)

## 6. What to carry into Merlin

Keep label identity, alphabet size, site membership and metric in a shared-label declaration. Price separate independent declarations by summation. Use the Euclidean diagonal law on supported placements and retain the graph for any feasible routing calculation. The square case shows why a cache keyed by the scalar price alone would merge distinct routing problems. The phase case shows why converting a cyclic state to a point must record which distance semantics the consumer uses.

The chosen comparison combined common-label identity with Euclidean placement and used explicit graph routing as the operational control. The pure phase embedding was kept as a boundary test. N-ality was useful for distinguishing the number of local tensor factors, the number of shared sites, and the dimension of their placement. Continuum geometry supplied the projection formula. Glyphs serve as typed notation for those operations. Interpolation uses convex combinations, but a probability simplex or a fuzzy score would add no information to the exact metric or resource tests.

A concrete next benchmark is to hold placed terminals and label sizes fixed while varying allowed graphs. Compare the geometric bound, the graph diameter bound, their maximum, and the exact minimum on small graphs. Check that both bounds stay below or equal to the exact optimum under the same edge accounting. Compare pruning with identical search and measurements of objectives, states visited and time. A lower bound can be mathematically correct and still too loose to accelerate the search.

## Evidence record

- Reviewed OpenAI's November 24 edition, including the statements and proof route in the introduction, the cut-rank witness, §§2 and 5, and the scope of the construction in §6. The source notes describe finite-dimensional Lean coverage and a mean-width result on convex Euclidean charts with jointly convex diagonal prices. The catalogue identifies the paper's infinite-dimensional Hilbert extension as unformalized. No upstream Lean rebuild was performed for this walkthrough. [Lean scope](https://github.com/openai/math/blob/main/lean/docs/379.md)
- Ran the finite checks in Python 3.12.16. Script SHA-256 is `b1d1c21191725f5384e2ef0ffd1afd63472d798ba5dcbd17d801c3452570ce86`. The examples use assumed geometries and link costs. No physical measurements were taken.
- Merlin Production retrieved the correct Pastawski et al. reference through Crossref via its literature queue. Its evidence check matched recorded and recomputed SHA-256 `d398e54080d31cc5f40f32a5bef9afa4b22c3532ec3960e3692e401ca03d10df` for the saved provider response. The first arXiv search returned no records, the arXiv identifier retry had an HTTP error, and a DOI-only Crossref search returned an unrelated record. I checked the linked original for the comparison.
- Merlin Studio returned no substantive response for either of its two review runs. Both moved to failed after about 120 seconds. The tool returned a generic failure and did not expose the cause. The derivations and finite checks in this report were completed independently of those model runs.
