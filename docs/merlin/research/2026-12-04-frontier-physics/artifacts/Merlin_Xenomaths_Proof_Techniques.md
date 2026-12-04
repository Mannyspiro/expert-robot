# Three AI proof techniques for Merlin and Xenomaths

I chose three papers for the methods they transfer to other problems. Each has a checkable finite example: minimize the largest intermediate imbalance, sum local distance inequalities across scales, or turn a bound at one scale into a bound at a larger scale.

| Source | Technique | Reusable research question |
| --- | --- | --- |
| OpenAI, *The Euclidean Steinitz–Bergström theorem*, September 24, 2026 | Signed prefix bounds and transfer to rearrangements | Can one signing or ordering satisfy every intermediate constraint? |
| OpenAI, *Distortion of countably branching diamonds from midpoint and tree energies*, September 27, 2026 | Accumulate an energy inequality through a refinement hierarchy | Do local geometric rules still work after repeated refinement? |
| Tsoukalas et al., *Advancing Mathematics Research with AI-Driven Formal Proof Search*, arXiv:2605.22763, Erdős #125 | Match two scales, split into blocks, and certify loss before iterating | Can enough admissible states be ruled out at infinitely many scales? |

## 1. Balance the whole walk

**Paper result.** For any ordered sequence of Euclidean unit vectors, there is one choice of signs that keeps the norm of every signed prefix below \(C\sqrt d\), with an absolute constant \(C\). It also yields a rearrangement bound of \(C\sqrt d\) for any zero-sum family in the unit ball. The signed theorem uses a filtered convex body to control contracted prefix states, then compensates for the contractions with an auxiliary coordinate construction. The paper derives the rearrangement theorem by a shorter transfer argument.

Take an optimal ordering of the zero-sum family and write \(A_j\) for its original prefix and \(B_j\) for a signed prefix. The positive and negative contributions to \(A_j\) are \((A_j+B_j)/2\) and \((A_j-B_j)/2\). Read the positive-sign indices forward and then the negative-sign indices backward. A prefix in the first part is a positive contribution. In the second part it is the negative of the remaining negative contribution, because the total is zero. If the original ordering's maximum prefix norm is \(\beta\) and the signing bound is \(L\), the new ordering's maximum is at most \((\beta+L)/2\). Minimality yields \(\beta\le L\). The transfer keeps every indexed input and its original unsigned vector.

[Preprint, Theorems 1.1–1.2 and §2](https://github.com/openai/math/tree/main/preprints/The-Euclidean-Steinitz-Bergstrom-theorem-September-24-2026) · [OpenAI's Lean scope](https://github.com/openai/math/blob/main/lean/docs/097.md) · [Constructive comparison by Dutta, Jha and Jiang](https://arxiv.org/abs/2604.13355)

**Executable transfer.** If a glyph operation can be applied with either sign along \(d\) additive axes, choose a schedule by its highest prefix norm. The simple control always minimizes the next norm. For \(v=((1,0),(1,0),(2,1))\), it cancels the first two vectors and ends with squared norm \(5\), regardless of how the first tie is broken. Signs \((-,-,+)\) have squared prefix norms \(1,4,1\). A squared peak below \(4\) would force the first two vectors to cancel, which forces the final squared norm \(5\). Thus the optimum is exactly \(4\). A common normalization by \(\sqrt5\) puts these vectors in the unit ball without changing the comparison.

I used dynamic programming with the current vector sum as state and the smallest peak for that state as its stored value. Two histories reaching the same sum have the same future choices, so the smaller historical peak dominates. An independent full sign enumeration agreed on all 22,620 sequences of lengths 1–4 over 12 directions and magnitudes, represented up to reversal of individual vectors. Even the best possible tie choices within the greedy rule missed the optimum on 528 sequences. The first pilot, with coordinates in \(\{-1,0,1\}\), found no witness in 4,680 sequences. The reported successes and failures describe those declared alphabets and lengths.

For Merlin, a proof-search or glyph scheduler can measure peak imbalance before committing to a rule. If operations have prerequisites, only a subset of signs are allowed, or cancellation has physical limits, model those constraints explicitly. They change the optimization problem and may break the theorem's premises.

## 2. Turn a local obstruction into a multiscale bound

**Paper result.** The September 27 preprint studies countably branching diamonds and derives distortion bounds in specified Banach spaces. Its geometric mechanism tracks how much separation each refinement must create, then budgets that separation over a tree. Our finite Hilbert calculation is a worked analogue using the classical finite diamond argument of Lee and Naor.

Start with a unit edge. At each refinement replace every edge by two length-preserving paths through two new midpoints. The four child edges each have half the parent's length. Shortest-path distances among old vertices survive: replace each old edge by a new two-edge path, and compress every two-edge passage between old vertices back to an old edge. For a parent of length \(2^{-j}\), the two new midpoint vertices are also at intrinsic distance \(2^{-j}\).

Rescale a Hilbert embedding so that each distance stays at least its graph distance and grows by at most a factor \(D\). Write \(E_j\) for the sum of the squared Euclidean lengths of all stage-\(j\) edges. Each quadrilateral inequality bounds the sum of its squared diagonals by the sum of its squared sides. One diagonal is the parent edge. The other is the midpoint pair, whose squared Euclidean distance must be at least \(4^{-j}\). There are \(4^j\) parents at stage \(j\), so

\[
E_{j+1}\ge E_j+1,\qquad E_0\ge1,\qquad E_k\le D^2 .
\]

The last inequality uses \(4^k\) final edges of length \(2^{-k}\). Therefore \(D\ge\sqrt{k+1}\). At \(k=1\) this reproduces the four-state ring bound. The same local inequality, summed over refinement levels, produces a stronger requirement.

[Countably branching preprint, introduction and §2](https://github.com/openai/math/tree/main/preprints/Diamond-distortion-from-midpoint-and-tree-energies-September-27-2026) · [Lee and Naor's finite diamond result](https://web.math.princeton.edu/~naor/homepage%20files/diamond1.pdf) · [Earlier Merlin tensor geometry walkthrough](Merlin_Tensor_Geometry_Walkthrough.md)

**Test of a natural encoding.** Place the two new vertices at the Euclidean parent midpoint plus or minus a fresh perpendicular vector of length half the parent's graph length. This achieves squared stretching \(j+1\) on each edge at stage \(j\). The full metric is harder. At depth 2, two vertices on separate branches at graph distance \(1\) have Euclidean distance squared \(5/8\), even though the edge calculation is exact. The encoding's squared distortion is \(24/5\), above the lower bound of \(3\) for every embedding. At depths 0–4, I checked 15,725 distinct vertex pairs across the five graphs using exact integer coordinates, breadth-first graph distances and rational ratios. The test verifies this candidate's behavior, and the inequality supplies the general lower bound. The optimal distortion at higher depths was outside this check.

For Merlin, a hierarchy of phase glyphs can inherit long-range distances from its transitions. Check cross-branch pairs and fundamental cycles whenever a new coordinate encoding claims to preserve that metric. The recursive diamond is a useful regression case because its edges alone do not expose the demonstrated failure.

## 3. Turn nearby powers into a counting proof

**Paper result.** AlphaProof Nexus used this argument for Erdős #125. Let \(A\) be the nonnegative integers with only digits \(0,1\) in base \(3\) and \(B\) the analogous set in base \(4\). The paper and linked Lean proof give a negative answer to the positive lower-density question for \(A+B\). The argument matches powers \(3^k\) and \(4^m\), then splits each accepted number into high and low digits. Agreement of the scales bounds the number of possible remainders for each feasible high part. The paper reports correcting the formal statement when the problem's informal reference to density was found ambiguous.

[DeepMind preprint, §3 and supplementary proof for #125](https://arxiv.org/abs/2605.22763) · [Published Science article](https://doi.org/10.1126/science.aej2213) · [Lean source for #125](https://github.com/google-deepmind/alphaproof-nexus-results/blob/main/APNOutputs/ErdosProblems/erdos_125.variants.positive_lower_density.lean) · [Erdős problem statement](https://www.erdosproblems.com/125)

**Generalization derived in this walkthrough.** Let \(A_r\) and \(B_s\) use arbitrary fixed digit sets containing zero in integer bases \(r,s\ge2\), with maximum digits \(u,v\). If

\[
\lambda=\frac{u}{r-1}+\frac{v}{s-1}<1,
\]

then \(A_r+B_s\) has lower density zero. Define \(F(N)=|(A_r+B_s)\cap[0,N)|\), let \(P=r^k,\ Q=s^m\), and put \(M=\min(P,Q)\). Write the summands as \(P a_h+a_\ell\) and \(Q b_h+b_\ell\), where \(a_h\in A_r,\ b_h\in B_s\). If the sum is below \(MN\), then \(a_h+b_h<N\) since all terms are nonnegative. Relative to \(M(a_h+b_h)\), the remaining part is a nonnegative integer bounded by

\[
R=|P-Q|(N-1)+u\frac{P-1}{r-1}+v\frac{Q-1}{s-1}.
\]

This gives \(F(MN)\le F(N)(R+1)\). For fixed \(N\), there are arbitrarily large scale pairs with \(P/Q\to 1\). A rational ratio of the base logarithms gives exact matched powers, and an irrational ratio gives them asymptotically by rational approximation. Thus \((R+1)/M\) approaches \(\lambda\). Fix any \(\rho\) with \(\lambda<\rho<1\) and choose a sufficiently close pair afresh at each step. The resulting subsequence of densities drops by a factor at most \(\rho\) per step, which proves the lower-density claim. The upper-density question requires additional information.

The strict inequality matters for this general guarantee. When both bases are \(3\) and both digit sets are \(\{0,1\}\), the normalized digit spans sum to \(1\), and every ternary digit \(0,1,2\) is the sum of two allowed digits without a carry. The sumset is all the nonnegative integers.

**Executed checks.** I enumerated 1,280 small cases across four base pairs, four digit-set pairs per base pair, 16 exponent pairs and five cutoffs. The integer count bound passed in all cases, and 10 certificates gave a strict contraction. For bases \(3,4\) and cutoff \(3\), \(P=243,Q=256\) give a certified factor of \(233/243\) and an exact next count of \(626/729\), compared with \(3/3\) initially. At cutoff \(1{,}000\), exponents \(665,527\) certify a contraction factor below \(0.877\) without enumerating the resulting interval. The bounded nearest-power search found no factor at most \(0.9\) at cutoff \(10^6\). Its ranges were \(1\le k\le1000\) and \(1\le m\le800\). That null result shows the cost of this search budget and is compatible with the existence proof. The original #125 Lean file was located. The generalized statement above was derived on paper and checked with finite cases.

## What Merlin can reuse

1. **Keep the proof objective explicit.** Use a prefix maximum for a walk, distortion over every pair for an embedding, and the correct liminf or limsup for a density statement. Those choices change the valid proof and the test.
2. **Bind each glyph operation to a mathematical object.** Here a signed step is an indexed vector, a refinement is a shortest-path graph replacement, and a radix block is a restricted digit expansion. N-ality tracks independent vector components or branch directions. Phase maths contributes the four-state cycle as the base obstruction. Continuum and convex arguments explain the Steinitz and Hilbert tools. A probability simplex and fuzzy scoring add no information to these exact checks.
3. **Route constructive and negative evidence together.** Keep a feasible signing next to the minimax certificate, a proposed embedding next to an exact contracting pair, and a count bound next to the exponents that make it contract. The most direct next production benchmark is to compare exact prefix search with bounded lookahead on larger constrained sequences using the same peak objective. This study already supplies a small regression oracle and a minimal counterexample.

The source selection followed the idea of extracting reusable mathematical techniques from AI manuscripts. I focused on a concrete, checkable transfer from each of these three papers. These examples do not establish novelty for the techniques or the restricted-digit generalization. [*What the Machine Invented*](https://arxiv.org/abs/2610.17090)

## Evidence record

- Merlin Production retrieved the matching Science article via its literature queue. The integrity check matched the recorded and recomputed SHA-256 `449ed600250eea82de8cc524f926558e1c305232576c01c7ac569487071d878b` for the saved provider response. I read the preprint and worked the arguments locally. Studio model inference was not used in this pass.
- The earlier tensor walkthrough is the parent checkpoint for the four-state ring. The finite calculations were run in Python 3.12.16. Run the accompanying script with the standard library. Its SHA-256 is `0fdc2698a7b67d46a276987500754bbcd13b57b755b045e32fe216a09489038f`.
- This pass reviewed theorem statements and relevant proof sections and linked upstream Lean material. It did not rebuild the upstream Lean developments or compile a new Lean formalization.
