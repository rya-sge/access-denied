---
layout: post
title: "Zero-Knowledge Proof Systems — 15 Concepts and 15 Formulas to Read the Foundational Papers"
date:   2026-07-28
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: cryptography ZKP
tags: zkp snark stark sum-check r1cs qap air polynomial-commitment fiat-shamir folding
description: "A study guide to the foundational zero-knowledge papers: fifteen concepts and fifteen formulas found across GKR, Groth16, Bulletproofs, STARKs, Halo and Nova."
image: /assets/article/cryptographie/zero-knowledge-proof/foundations/2026-07-28-zk-proof-systems-concepts-formulas.png
isMath: true
---

Read the zero-knowledge literature paper by paper and it looks like a dozen unrelated inventions: quadratic arithmetic programs here, algebraic intermediate representations there, folding schemes somewhere else. Read it as a stack of interchangeable layers and most of it collapses into a handful of ideas reused with different components bolted on. This article sets out fifteen concepts and fifteen formulas that recur across the whole body of work, and says which paper to open for each one. "The library", in what follows, means the papers and lecture notes listed under References.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes basic algebra and public-key cryptography; the following mechanisms are used throughout without being derived.

- **Finite fields.** Arithmetic modulo a prime, or in an extension of such a field. Every polynomial, constraint and verifier challenge in the article lives in a field $$\mathbb F$$, and the field's size sets the soundness error.
- **Polynomial interpolation.** A univariate polynomial of degree less than $$n$$ is fixed by its values at $$n$$ points (Lagrange interpolation). QAPs and AIR traces use it to turn a table of values into a polynomial, and low-degree extensions use its multivariate form.
- **Prime-order groups and discrete logarithms.** In a suitable elliptic-curve group, computing $$g^a$$ from $$a$$ is cheap and recovering $$a$$ is believed hard; the article writes the group operation multiplicatively, as $$g^a$$, or additively, as $$aG$$. Pedersen commitments, pairings and KZG hide values as exponents in these groups.
- **Interactive proofs.** A prover and a verifier exchange messages. Completeness means an honest prover convinces the verifier of a true statement, soundness that a false statement is rejected except with small probability, and *public-coin* means the verifier's messages are only random challenges, which is what Fiat-Shamir replaces with a hash.
- **Merkle trees and the random oracle model.** A Merkle tree commits to a vector with one hash and opens any entry with a logarithmic path of hashes. The random oracle model analyses a protocol as if the hash function were a function drawn uniformly at random, the setting in which Fiat-Shamir is proved sound.
- **Multi-scalar multiplication.** The computation $$\sum_i a_i G_i$$ over many group elements, whose cost grows almost linearly with the number of terms $$n$$: Pippenger's method is only about a factor $$\log n$$ cheaper than computing the $$n$$ products one by one. It is the expensive step of Bulletproofs verification and the check Halo defers.

## The One Idea Everything Rests On

Every system discussed here does the same thing. It encodes a statement ("this program ran correctly on this input") as a polynomial identity, then checks that identity at a single random point rather than everywhere. Two distinct polynomials of bounded degree agree in very few places, so agreeing at a random point is convincing evidence that they are the same polynomial. Everything else is engineering: how you build the polynomials, how you stop the prover from changing them mid-protocol, and what you assume is computationally hard.

The papers differ in three choices, and almost nothing else:

- **Arithmetisation.** How the computation becomes polynomials (R1CS, QAP, or AIR).
- **The information-theoretic protocol.** What is proved about those polynomials, assuming the verifier can magically query them (sum-check, linear PCPs, proximity testing).
- **The commitment scheme.** What replaces that magic with real cryptography (pairings, discrete logs, or hashes).

Once you can name those three choices for a given paper, you can predict its proof size, its setup requirement, and whether a quantum computer breaks it.

![Family tree of the papers: LFKN and GKR lead to Spartan and STARK, Pinocchio to Groth16, Sonic and Marlin, Bulletproofs and Sonic to Halo, Halo and Spartan to Nova, with Zerocash as the application]({{site.url_complet}}/assets/article/cryptographie/zero-knowledge-proof/foundations/zk-paper-family-tree.png)

## Part I — Fifteen Concepts

### Group A: The engine underneath everything

#### 1. Polynomial fingerprinting via Schwartz-Zippel

A non-zero polynomial of total degree $$d$$ over a field $$\mathbb F$$ has at most $$d$$ roots, so a random point is very unlikely to be one. Comparing two objects therefore reduces to encoding each as a polynomial and comparing one evaluation.

This is the source of every soundness bound in the library. When a paper says "soundness error at most $$2^{-100}$$", it almost always means "degree divided by field size, times the number of times we did this". If you understand nothing else, understand that a proof system is a machine for converting a claim into a polynomial identity so that this lemma can be applied to it.

*Where to read it*: Thaler's COSC 544 lecture notes on the sum-check protocol state and use it directly.

#### 2. Low-degree extension

A function on the boolean hypercube $$\{0,1\}^v$$ is just a table of $$2^v$$ values. Its **low-degree extension** (in the multilinear case, its multilinear extension) is the unique polynomial of degree at most 1 per variable that agrees with the table on the cube and is defined everywhere else too.

Uniqueness is the whole point. Because there is exactly one such polynomial, two parties who compute the extension of the same table get the same polynomial and agree at every point. Two parties with tables that differ in a single entry get polynomials that disagree almost everywhere. A table of a million entries becomes checkable with one field element.

*Where to read it*: Thaler's COSC 544 notes on GKR and Kalai's MIT 6.5610 lecture notes on GKR both build it from scratch.

#### 3. The sum-check protocol

Given a $$v$$-variate polynomial $$g$$ and a claimed value for $$\sum_{b \in \{0,1\}^v} g(b)$$, the sum-check protocol reduces that claim to a single evaluation $$g(r_1, \ldots, r_v)$$ in $$v$$ rounds. Each round strips one variable: the prover sends a univariate polynomial, the verifier checks it against the previous round's value, and only then picks the next random challenge.

The ordering matters more than the algebra. The prover commits before seeing the challenge, so it cannot back-fit. Sum-check is the single most reused component in the library: GKR is built on it, Spartan is built on it, and it appears inside the constraint composition step of STARKs.

*Where to read it*: Thaler's sum-check lecture notes, then Spartan (ePrint 2019/550) to see it applied to a general NP statement.

### Group B: Arithmetisation, or how a computation becomes algebra

![Three routes from a program to one polynomial identity: R1CS proved with sum-check, a QAP divisibility test, or an AIR trace whose quotient is tested with FRI]({{site.url_complet}}/assets/article/cryptographie/zero-knowledge-proof/foundations/zk-arithmetisation-paths.png)

#### 4. R1CS as the common constraint language

A rank-1 constraint system describes a computation with three matrices $$A$$, $$B$$, $$C$$ and a vector $$\mathbf z$$ holding the constant 1, the public input, and the witness. Each row is one constraint saying that a linear combination of $$\mathbf z$$ times another linear combination equals a third.

R1CS is NP-complete and generalises arithmetic circuit satisfiability, which is why it became the interchange format. Marlin, Spartan, and Nova all take R1CS as input. When a paper says "we support R1CS", it means you can compile ordinary code to it with existing tooling and run the paper's prover and verifier on the result.

*Where to read it*: Spartan (ePrint 2019/550) has a clean treatment.

#### 5. QAPs and the divisibility criterion

A quadratic arithmetic program interpolates the columns of the constraint matrices into polynomials $$A(X)$$, $$B(X)$$, $$C(X)$$ over a set of points, one point per gate. The witness satisfies the circuit exactly when the polynomial $$A(X)B(X) - C(X)$$ vanishes at every gate point, which happens exactly when the vanishing polynomial $$Z(X)$$ of those points divides it.

Satisfiability has become a divisibility question, and divisibility is checkable at one random point. This was the step that made general-purpose SNARKs practical.

*Where to read it*: Pinocchio (ePrint 2013/279) introduces it; Groth16 (ePrint 2016/260) compresses the resulting proof to three group elements.

#### 6. AIR, execution traces, and the quotient

An algebraic intermediate representation describes a computation as a table with one row per execution step and one column per register. A **transition constraint** is a polynomial relation that must hold between every pair of consecutive rows. Interpolate each column into a polynomial over a multiplicative subgroup, and "the constraint holds on every step" becomes "this expression vanishes on the whole subgroup", which becomes "the quotient by the subgroup's vanishing polynomial is a genuine low-degree polynomial".

AIR is what makes STARK provers scale: the trace is uniform, so the constraints are described once regardless of how many steps the computation takes.

*Where to read it*: the STARK paper (ePrint 2018/046), sections on AIR and APR.

### Group C: The cryptographic layer

#### 7. Bilinear pairings as one multiplication in the exponent

A pairing is a map $$e: \mathbb G_1 \times \mathbb G_2 \to \mathbb G_T$$ satisfying $$e(g^a, h^b) = e(g,h)^{ab}$$. Ordinary group operations let you add hidden values; a pairing lets you multiply two hidden values, exactly once, and compare the result.

That "exactly once" is the design constraint behind every pairing-based SNARK. QAP verification needs one multiplicative check between committed values, which is precisely one pairing product equation. It is also the reason these systems are not post-quantum: pairing groups rest on discrete logarithms.

*Where to read it*: Groth16 (ePrint 2016/260), whose whole contribution is minimising this equation.

#### 8. The setup spectrum: per-circuit, universal, updatable, transparent

Some systems need a **structured reference string** produced from secret randomness that must then be destroyed. The library covers four points on that spectrum:

- **Per-circuit SRS** (Pinocchio, Groth16). A fresh ceremony for every circuit. Change one line of the program and you run the ceremony again.
- **Universal SRS** (Sonic). One ceremony supports every circuit up to a size bound.
- **Updatable SRS** (Sonic, Marlin). Later participants can strengthen the string; it stays secure as long as one contributor was honest.
- **Transparent** (STARK, Bulletproofs, Spartan, Halo). No secret ever existed. Parameters come from hashing public data.

This axis is usually the deciding factor in deployment, and it is independent of proof size.

*Where to read it*: Sonic (ePrint 2019/099) for the universal and updatable construction.

#### 9. Polynomial commitment schemes as a swappable module

A polynomial commitment binds the prover to a polynomial with one short value, then lets it prove evaluations at chosen points. Three families appear in the library, with different costs and different assumptions:

| Family | Commitment | Assumption | Setup | Proof size |
|---|---|---|---|---|
| KZG | one group element | pairings, q-type | trusted SRS | constant |
| Pedersen with an inner product argument | one group element | discrete log | none | logarithmic |
| Merkle tree with FRI | one hash | collision-resistant hash | none | polylogarithmic, large constants |

Swapping the family changes the system's entire profile while leaving the protocol above it untouched. Spartan is explicit about this: the same sum-check core yields different verifier costs depending on the commitment you attach.

*Where to read it*: Bulletproofs (ePrint 2017/1066) for the discrete-log family, the STARK paper (ePrint 2018/046) for the hash-based one.

### Group D: The modular view

![Four-layer stack: arithmetisation (R1CS, QAP, AIR), information-theoretic protocol, commitment scheme (KZG, Pedersen with IPA, Merkle with FRI), then Fiat-Shamir compilation]({{site.url_complet}}/assets/article/cryptographie/zero-knowledge-proof/foundations/zk-modular-stack.png)

#### 10. Interactive oracle proofs and algebraic holographic proofs

An **interactive oracle proof** is an interactive proof in which the prover's messages are oracles the verifier may query at a few positions rather than read in full. An **algebraic holographic proof** adds two restrictions: the oracles are polynomials, and the verifier never receives the circuit description either, only a holographic encoding of it.

The reason this abstraction matters is Marlin's methodology: design a public-coin AHP, prove it sound information-theoretically, then compile it with any extractable polynomial commitment scheme to obtain a preprocessing zkSNARK. Design and cryptography are separated, and each can be improved independently. Most systems published since follow this recipe.

*Where to read it*: Marlin (ePrint 2019/1047), the section defining AHPs.

#### 11. The inner product argument and logarithmic folding

To prove a statement about a length-$$d$$ vector, split it in half, take a random linear combination of the halves, and recurse. After $$\log_2 d$$ rounds, one scalar remains. Each round costs two group elements, so communication is logarithmic in the vector length.

The catch is at the end: the verifier must check that the folded generator matches a specific combination of the original generators, which is a multi-scalar multiplication linear in $$d$$. That single check is why Bulletproofs verification is linear, and removing it from the recursive path is the entire contribution of Halo.

*Where to read it*: Bulletproofs (ePrint 2017/1066), then Halo (ePrint 2019/1021) for what to do about the linear step.

#### 12. FRI and proximity to Reed-Solomon codes

FRI does not prove that a committed function is a low-degree polynomial. It proves that the function is *close* to one, in Hamming distance over the evaluation domain. That weaker guarantee is enough, because a function far from every low-degree polynomial cannot encode a satisfying assignment.

Mechanically it is a folding argument like the inner product argument, but over evaluations rather than group elements: split $$f$$ into even and odd parts, combine them with a verifier challenge, halve the degree, repeat. Because it uses nothing but hashes and field arithmetic, it is the only construction here that is plausibly post-quantum.

*Where to read it*: the STARK paper (ePrint 2018/046), the FRI section.

#### 13. Fiat-Shamir and transcript binding

Replace each verifier challenge with a hash of everything sent so far. The protocol becomes non-interactive, and in the random oracle model it stays sound.

The subtlety is what "everything sent so far" means. If the hash omits the public parameters, the statement, or any prior message, a prover can grind: try candidate messages until the derived challenge is one it can answer for a false claim. Several deployed systems have been broken exactly here, and the fix is always the same, namely hash the full transcript. When reading any non-interactive system, find the transcript definition and check what it covers.

*Where to read it*: every paper applies it; Halo (ePrint 2019/1021) is notable because the transform has to be consistent inside and outside a circuit.

### Group E: What the definitions promise

#### 14. Soundness, knowledge soundness, and simulation

Three distinct guarantees are easy to confuse.

- **Soundness** says a false statement is rejected. It says nothing about a true statement whose prover has no idea why it is true.
- **Knowledge soundness** says more: whenever a prover convinces the verifier, an **extractor** with access to that prover can recover a witness. This is what "argument of knowledge" means, and it is the property that matters for a payment system, where "some valid coin exists" is useless and "this prover holds a valid coin" is the point.
- **Zero knowledge** is defined by a **simulator** that produces transcripts indistinguishable from real ones without any witness. If such a simulator exists, the transcript demonstrably carries no witness information.

The library also contains a paper about the limits of these definitions. Goldreich and Krawczyk show that the original zero-knowledge definition is not closed under sequential composition, that black-box simulation zero knowledge is not closed under parallel execution, and that only languages in BPP have three-round black-box simulation zero-knowledge interactive proofs. Those results explain why later constructions are careful about parallel repetition and round counts rather than treating them as free parameters.

*Where to read it*: Goldreich and Krawczyk, *On the Composition of Zero-Knowledge Proof Systems*.

#### 15. Recursion: deferral versus folding

Recursive composition means a proof whose statement includes "the previous proof verified". It gives incrementally verifiable computation: one constant-size proof for a computation of any length. It requires the verifier to be cheap enough to express as a circuit, and two papers here take different routes to that.

- **Halo** defers. It splits verification into a logarithmic part, which goes in the circuit, and the linear multi-scalar multiplication, which does not. The outstanding check is carried forward as a fixed-size deferred state, merged at every step, and paid once by the final verifier.
- **Nova** folds. Instead of proving anything per step, it combines two relaxed R1CS instances into one with a random linear combination. Folding is far cheaper than proving, so the per-step circuit is about 10,000 constraints. A single succinct proof is applied at the end to compress the result.

Both need a cycle of elliptic curves so that each step's arithmetic is native to the curve it runs on.

*Where to read it*: Halo (ePrint 2019/1021) and Nova (ePrint 2021/370).

## Concept-to-Paper Map

The table lists, for each of the fifteen concepts, the paper or lecture notes to open first.

| # | Concept | Primary paper in the library |
|---|---------|------------------------------|
| 1 | Schwartz-Zippel fingerprinting | Thaler, sum-check lecture notes |
| 2 | Low-degree extension | Thaler and Kalai, GKR lecture notes |
| 3 | Sum-check protocol | Thaler, sum-check lecture notes; GKR paper of 2008 |
| 4 | R1CS | Spartan, ePrint 2019/550 |
| 5 | QAP and divisibility | Pinocchio, ePrint 2013/279 |
| 6 | AIR and execution traces | STARK, ePrint 2018/046 |
| 7 | Bilinear pairings | Groth16, ePrint 2016/260 |
| 8 | Setup spectrum | Sonic, ePrint 2019/099 |
| 9 | Polynomial commitments | Bulletproofs, ePrint 2017/1066 |
| 10 | IOPs and AHPs | Marlin, ePrint 2019/1047 |
| 11 | Inner product argument | Bulletproofs, ePrint 2017/1066 |
| 12 | FRI proximity testing | STARK, ePrint 2018/046 |
| 13 | Fiat-Shamir binding | all of them |
| 14 | Soundness, extraction, simulation | Goldreich and Krawczyk, 1990 |
| 15 | Recursion: deferral and folding | Halo, ePrint 2019/1021; Nova, ePrint 2021/370 |

## Part II — Fifteen Formulas

These are the expressions that carry the arguments. Each is stated, then read out in words, because the notation is usually the only barrier.

### F1. The Schwartz-Zippel bound

$$
\begin{aligned}
\Pr_{r \,\leftarrow\, S^n}\bigl[P(r) = 0\bigr] \leq \frac{d}{\lvert S \rvert}
\end{aligned}
$$

For a non-zero polynomial $$P$$ in $$n$$ variables of total degree $$d$$, evaluated at a point drawn uniformly from $$S^n$$ for a finite set $$S \subseteq \mathbb F$$. Read it as: a non-zero polynomial is almost never zero at a random point. Concretely, with $$d = 2$$ over a 128-bit field, the bound is about $$2^{-127}$$.

### F2. The multilinear extension

$$
\begin{aligned}
\tilde f(x_1, \ldots, x_v) = \sum_{h \in \{0,1\}^v} f(h) \cdot \prod_{i=1}^{v} \bigl( h_i x_i + (1 - h_i)(1 - x_i) \bigr)
\end{aligned}
$$

Each product term is a switch: it equals 1 at the corner $$h$$ and 0 at every other corner. So the sum reproduces the table on the cube and interpolates smoothly elsewhere. This is the unique such polynomial with degree at most 1 per variable.

### F3. The sum-check claim and its round consistency

$$
\begin{aligned}
H = \sum_{b \in \{0,1\}^v} g(b), \qquad
g_j(0) + g_j(1) = g_{j-1}(r_{j-1}), \qquad
\varepsilon \leq \frac{v \cdot d}{\lvert \mathbb F \rvert}
\end{aligned}
$$

The first is the claim. The second is the check the verifier performs in round $$j$$, with $$g_0(r_0)$$ defined to be $$H$$: the two halves of the current round's polynomial must reconstruct the previous round's answer. The third is the resulting soundness error, with $$d$$ the maximum degree in any single variable.

### F4. Rank-1 constraint systems

$$
\begin{aligned}
(A\mathbf z) \circ (B\mathbf z) = C\mathbf z, \qquad \mathbf z = (1,\ \mathbf x,\ \mathbf w)
\end{aligned}
$$

Here $$\circ$$ is the entrywise (Hadamard) product, $$\mathbf x$$ is the public input and $$\mathbf w$$ the witness. Row $$k$$ says: one linear combination of $$\mathbf z$$ multiplied by a second equals a third. Every arithmetic circuit can be written this way with one row per multiplication gate.

### F5. The QAP divisibility criterion

$$
\begin{aligned}
A(X) \cdot B(X) - C(X) = H(X) \cdot Z(X), \qquad Z(X) = \prod_{k=1}^{m} (X - \rho_k)
\end{aligned}
$$

The polynomials $$A$$, $$B$$, $$C$$ are witness-weighted combinations of fixed interpolation polynomials, one per wire. The points $$\rho_k$$ are the gate labels. The identity holds for some polynomial $$H$$ precisely when the constraint is satisfied at every gate. The verifier never checks every gate; it checks this identity at one secret point hidden in the SRS.

### F6. The AIR transition constraint and its quotient

$$
\begin{aligned}
C\bigl(T(x),\, T(\omega x)\bigr) = 0 \ \ \forall x \in H, \qquad
Q(X) = \frac{C\bigl(T(X), T(\omega X)\bigr)}{Z_H(X)}, \qquad
Z_H(X) = X^{\lvert H \rvert} - 1
\end{aligned}
$$

$$H$$ is a multiplicative subgroup whose elements index the execution steps, and $$\omega$$ is its generator, so $$\omega x$$ is "the next step". The constraint holding on every step is equivalent to $$Z_H$$ dividing the constraint expression, which is equivalent to $$Q$$ being a polynomial of the expected degree. Proving the computation reduces to proving $$Q$$ has low degree.

### F7. Pairing bilinearity

$$
\begin{aligned}
e(g^a,\ h^b) = e(g, h)^{ab}
\end{aligned}
$$

The exponents $$a$$ and $$b$$ are hidden inside group elements, yet their product appears in the target group. It works once: the output lives in $$\mathbb G_T$$, which has no pairing of its own, so you cannot chain multiplications.

### F8. The Groth16 verification equation

$$
\begin{aligned}
e(A,\, B) = e(\alpha,\, \beta) \cdot e(L,\, \gamma) \cdot e(C,\, \delta)
\end{aligned}
$$

$$A$$, $$C$$ and $$L$$ are in $$\mathbb G_1$$; $$B$$, $$\alpha$$, $$\beta$$, $$\gamma$$, $$\delta$$ are the $$\mathbb G_2$$ (and $$\mathbb G_1$$) setup elements. The proof is only $$(A, B, C)$$, three group elements. $$L$$ is computed by the verifier from the public inputs. The whole QAP divisibility check has been folded into this one equation, evaluated with three pairings.

### F9. KZG commitment and opening

$$
\begin{aligned}
C = g^{p(\tau)}, \qquad q(X) = \frac{p(X) - v}{X - z}, \qquad \pi = g^{q(\tau)}
\end{aligned}
$$

$$
\begin{aligned}
e\bigl(C \cdot g^{-v},\ h\bigr) = e\bigl(\pi,\ h^{\tau} \cdot h^{-z}\bigr)
\end{aligned}
$$

To prove $$p(z) = v$$, the prover exhibits the quotient $$q$$. That quotient is a polynomial exactly when $$X - z$$ divides $$p(X) - v$$, which happens exactly when $$p(z) = v$$. The verifier checks divisibility in the exponent with one pairing equation. The secret $$\tau$$ is never known to anyone; only its powers in the group are published.

### F10. The Pedersen vector commitment

$$
\begin{aligned}
\mathrm{Com}(\mathbf a;\ r) = \langle \mathbf a, \mathbf G \rangle + rH
\end{aligned}
$$

The generators $$\mathbf G$$ and $$H$$ come from hashing public data, so nobody knows a discrete log relation among them. The commitment is perfectly hiding thanks to $$r$$, computationally binding under the discrete log relation assumption, and additively homomorphic, which is what allows several openings to be batched into one.

### F11. Inner product folding and the challenge vector

$$
\begin{aligned}
\mathbf a' = \mathbf a_{\mathrm{lo}} \cdot u + \mathbf a_{\mathrm{hi}} \cdot u^{-1}, \qquad
\mathbf G' = \mathbf G_{\mathrm{lo}} \cdot u^{-1} + \mathbf G_{\mathrm{hi}} \cdot u
\end{aligned}
$$

$$
\begin{aligned}
g(X, u_1, \ldots, u_k) = \prod_{i=1}^{k} \bigl( u_i + u_i^{-1} X^{2^{i-1}} \bigr)
\end{aligned}
$$

The first line is one folding round: halve the vectors and recombine with the verifier's challenge $$u$$, using inverse exponents on the generators so the committed value is preserved. After $$k = \log_2 d$$ rounds a single scalar remains. The second line is why the verifier survives: the length-$$d$$ challenge vector implied by all the rounds has a product structure, so the *scalar* it induces costs $$O(\log d)$$ to evaluate even though the corresponding *group* computation costs $$O(d)$$. That asymmetry is the opening Halo exploits.

### F12. The FRI folding step

$$
\begin{aligned}
f(X) = f_e(X^2) + X \cdot f_o(X^2), \qquad f'(Y) = f_e(Y) + \beta \cdot f_o(Y)
\end{aligned}
$$

Split the polynomial into its even-degree and odd-degree halves, then take a random combination chosen by the verifier. The degree halves at every step, so $$\log$$ rounds reach a constant. The verifier spot-checks consistency between consecutive layers at randomly chosen positions, which is what turns this into a proximity test rather than an exact degree test.

### F13. The Fiat-Shamir challenge

$$
\begin{aligned}
r_j = H\bigl(\sigma,\ x,\ m_1,\ m_2,\ \ldots,\ m_j\bigr)
\end{aligned}
$$

The $$j$$-th challenge is a hash of the public parameters $$\sigma$$, the statement $$x$$, and every prover message up to that point. Drop any argument from that list and you have created a grinding attack. This formula is short and is the most frequently implemented incorrectly.

### F14. Knowledge soundness and the extractor

$$
\begin{aligned}
&\Pr\bigl[\langle P^\star, V\rangle(x) = 1\bigr] \geq \varepsilon \\
&\qquad \Longrightarrow \qquad \Pr\bigl[(x, w) \in R, \ \ w \leftarrow E^{P^\star}(x)\bigr] \geq \varepsilon - \kappa
\end{aligned}
$$

Here $$P^\star$$ is any cheating prover, $$\langle P^\star, V\rangle(x)$$ is the verifier's output after interacting with it on statement $$x$$, and $$R$$ is the relation pairing statements with valid witnesses. If that prover convinces the verifier with probability at least $$\varepsilon$$, then an extractor $$E$$ with oracle access to it recovers a valid witness with probability at least $$\varepsilon$$ minus the knowledge error $$\kappa$$. This is the formal content of "the prover knows a witness". Note what it does not say: nothing here claims the extractor is efficient enough to run in practice, and it is a thought experiment, never executed.

### F15. Relaxed R1CS and the Nova folding step

$$
\begin{aligned}
(A\mathbf z) \circ (B\mathbf z) = u \cdot (C\mathbf z) + \mathbf e
\end{aligned}
$$

$$
\begin{aligned}
\mathbf z \leftarrow \mathbf z_1 + r\,\mathbf z_2, \qquad
u \leftarrow u_1 + r\,u_2, \qquad
\mathbf e \leftarrow \mathbf e_1 + r\,\mathbf t + r^2\,\mathbf e_2
\end{aligned}
$$

The first line is R1CS relaxed with a scalar $$u$$ and an error vector $$\mathbf e$$. That relaxation is what makes the system closed under random linear combination: fold two satisfying instances and the result still satisfies the relaxed form, with $$\mathbf t$$ absorbing the cross terms. Ordinary R1CS is the special case $$u = 1$$ and $$\mathbf e = 0$$. Folding costs two multi-scalar multiplications and no proof at all, which is why Nova's per-step circuit is an order of magnitude smaller than Halo's.

## A Reading Order

The library is roughly chronological, but chronological is not the easiest path. Sum-check first, then one construction that uses it, then pick a branch.

![Reading order: sum-check and GKR notes first, then either the pairing branch (Pinocchio to Marlin) or the transparent branch (Bulletproofs, STARK, Spartan), then Halo, Nova, Zerocash and Goldreich-Krawczyk]({{site.url_complet}}/assets/article/cryptographie/zero-knowledge-proof/foundations/zk-reading-order.png)

Two notes on using it. First, the 2008 paper by Goldwasser, Kalai and Rothblum is the original GKR paper and is harder than the lecture notes covering the same protocol, so read Thaler's or Kalai's GKR notes first and treat the paper as a reference. Second, Zerocash (ePrint 2014/349) is worth reading early rather than last if you want motivation: it shows what the machinery is for, with coins as commitments, nullifiers preventing double spends, and Merkle membership proved in zero knowledge, all resting on a SNARK treated as a black box.

## Conclusion

The fifteen concepts above are not fifteen independent things to memorise. Three of them (Schwartz-Zippel, low-degree extension, sum-check) are the mathematical engine. Three more (R1CS, QAP, AIR) are alternative front ends. Three are the cryptographic back ends (pairings, discrete-log commitments, hash-based commitments), and the setup spectrum follows from which back end you pick. The remaining six describe how the pieces are bolted together and what the resulting object is guaranteed to do.

The formulas map onto the same structure. F1 to F3 are the engine, F4 to F6 the front ends, F7 to F12 the back ends, and F13 to F15 cover composition and recursion.

A practical way to use this: for any paper in the library, answer four questions before reading past the introduction:

1. Which arithmetisation does it use?
2. What is the information-theoretic protocol underneath?
3. Which commitment scheme instantiates it?
4. What does the setup require?

Four answers place the paper in the family tree, and the rest of the paper becomes the details of one particular route.

The diagram summarises the four questions, the layer each one names, and how the back end fixes the setup.

![Summary diagram: four questions about a paper (arithmetisation, information-theoretic protocol, commitment scheme, setup) lead to the front end, engine, back end and setup, which place it in the family tree]({{site.url_complet}}/assets/article/cryptographie/zero-knowledge-proof/foundations/2026-07-28-zk-proof-systems-concepts-formulas-conclusion.png)

![Mindmap of zero-knowledge proof systems covering the engine, arithmetisation, the information-theoretic core, commitments, setup, Fiat-Shamir, security notions, recursion and Zerocash]({{site.url_complet}}/assets/article/cryptographie/zero-knowledge-proof/foundations/2026-07-28-zk-proof-systems-concepts-formulas.png)

## Annex

### Key Terms

The table defines the terms the concepts and formulas rely on most often.

| Term | Definition |
|------|------------|
| **Arithmetisation** | The step that turns a program or circuit into polynomials and polynomial constraints, so that correctness becomes an algebraic identity. |
| **Low-degree extension** | The unique polynomial of bounded degree per variable that agrees with a given table on the boolean hypercube and is defined over the whole field. |
| **Sum-check protocol** | A $$v$$-round reduction from a claimed sum of a polynomial over $$\{0,1\}^v$$ to a single evaluation of that polynomial at a random point. |
| **R1CS** | A constraint system of the form $$(A\mathbf z) \circ (B\mathbf z) = C\mathbf z$$, used as the common input format by Marlin, Spartan and Nova. |
| **QAP** | A quadratic arithmetic program, which recasts circuit satisfiability as the divisibility of one polynomial by the vanishing polynomial of the gate points. |
| **AIR** | An algebraic intermediate representation: an execution trace plus polynomial constraints relating consecutive rows, used by STARKs. |
| **Structured reference string (SRS)** | Public parameters derived from secret randomness that must be discarded, classified as per-circuit, universal, or updatable. |
| **Polynomial commitment scheme** | A primitive binding a prover to a polynomial with one short value and allowing later proofs of its evaluations. |
| **Interactive oracle proof (IOP)** | An interactive proof in which prover messages are oracles the verifier queries at a few positions rather than reading in full. |
| **Folding scheme** | A primitive combining two instances of a relaxed constraint system into a single instance, cheaper than proving and used by Nova for recursion. |

### Security Implementation Checklist

The properties below are the recurring places where a correct-on-paper proof system becomes an insecure deployed one. They apply across the constructions in the library, whichever layer choices a given system makes.

#### Field, parameters and arithmetisation

These checks concern the field size and the completeness of the constraint system.

| Check | Security requirement | Failure mode if violated |
|:---:|------------|------------|
| ☐ | The field is large enough that (total degree) x (number of checks) divided by field size is negligible at the target security level. | Soundness degrades linearly with each reuse of Schwartz-Zippel; a small field makes a cheating prover's guess feasible. |
| ☐ | Every constraint the computation relies on is present in the constraint system, including range and boolean constraints on witness values. | An under-constrained witness is the most common real-world proof-system bug: the proof verifies for values the program would never produce. |
| ☐ | Public inputs are bound into the statement the proof commits to, not passed alongside it. | An unbound public input lets a valid proof be replayed against different claimed inputs. |

#### Setup and reference string

These checks concern who could hold a trapdoor and which circuit a key belongs to.

| Check | Security requirement | Failure mode if violated |
|:---:|------------|------------|
| ☐ | For an SRS-based system, the ceremony transcript is public and verifiable, and at least one contributor is independent. | Whoever retains the trapdoor can forge proofs for false statements, undetectably. |
| ☐ | For a transparent system, generators are derived by hash-to-curve from a public seed, with no discrete log relation known among them. | A known relation among generators breaks the binding property of the commitment. |
| ☐ | The circuit a verification key was generated for is pinned and checked, and keys cannot be reset or replaced by an unprivileged party. | A swapped verification key turns the verifier into a rubber stamp for a circuit of the attacker's choosing. |

#### Fiat-Shamir and challenge derivation

These checks concern what each hashed challenge covers.

| Check | Security requirement | Failure mode if violated |
|:---:|------------|------------|
| ☐ | The transcript hashed for each challenge covers the public parameters, the statement, and every prior prover message. | Grinding: the prover searches for a message whose derived challenge lets a false claim pass. |
| ☐ | Domain separation distinguishes challenges at different protocol positions, and the hash output is at least twice the target security level in bits. | Cross-position challenge reuse, and collisions cheap enough to reintroduce adaptive attacks. |
| ☐ | Challenges required to be invertible are checked to be non-zero, with re-derivation rather than a default substitute on failure. | A predictable substituted challenge makes one folding or evaluation round non-binding. |

#### Commitments, openings and proof handling

These checks concern the values a verifier accepts from a prover.

| Check | Security requirement | Failure mode if violated |
|:---:|------------|------------|
| ☐ | Group elements received from a prover are validated: on-curve, in the prime-order subgroup, and non-identity where required. | Invalid-curve and small-subgroup inputs satisfy the verification equations without committing to anything. |
| ☐ | Declared degree bounds are enforced on every committed polynomial. | An over-degree polynomial escapes the argument's structure, so the evaluation check no longer pins down the witness. |
| ☐ | For FRI-based systems, the number of query repetitions matches the claimed security level for the chosen code rate. | Too few queries let a function far from any low-degree polynomial pass the proximity test. |
| ☐ | Verification failure aborts; there is no path on which a partially checked proof is accepted. | A single skipped check is usually sufficient to accept arbitrary statements. |

#### Zero knowledge and recursion

These checks concern blinding and the state carried between recursive steps.

| Check | Security requirement | Failure mode if violated |
|:---:|------------|------------|
| ☐ | Blinding randomness is fresh per proof and drawn from a CSPRNG. | Reused blinding lets two proofs be subtracted, recovering witness values. |
| ☐ | Zero knowledge is claimed only where a simulator argument exists; folding schemes such as Nova's do not provide it natively. | Treating an intermediate folded instance as private leaks witness information. |
| ☐ | In a recursive chain, the base case is verified explicitly and the deferred or folded state is bound into each step's public inputs. | An unverified base case or unbound state lets a chain attest to a state that was never computed. |

## Frequently Asked Questions

**Q: If everything reduces to checking a polynomial identity at a random point, why are there so many different systems?**

Because the reduction is only half the problem. The verifier cannot evaluate the prover's polynomial itself, since receiving it would cost as much as redoing the computation. So the polynomial has to be committed, and the commitment scheme is where the real trade-offs live:

- **Pairing-based commitments** give constant-size proofs but need a trusted setup and break under quantum attack.
- **Discrete-log commitments** need no setup but verify in linear time.
- **Hash-based commitments** assume almost nothing and survive quantum computers, but produce proofs that are one or two orders of magnitude larger.

Every system in the library is a different answer to that question, and the differences in arithmetisation follow from which commitment you intend to use.

**Q: What is the actual difference between R1CS, QAP, and AIR? They all sound like ways of writing down a circuit.**

They are, but they differ in what kind of computation they express naturally.

- **R1CS** is a flat list of constraints with no assumed structure, which makes it a good interchange format and a good match for sum-check, since the constraint system becomes a low-degree multivariate polynomial.
- **A QAP** is R1CS transformed into univariate polynomials interpolated over gate points, which converts satisfiability into a divisibility question that a pairing can check in one equation.
- **AIR** assumes the computation is a repeated state transition, so the constraints are described once and reused for every step, which is what lets a STARK prover scale to very long executions.

Choosing AIR for a computation with no repetitive structure wastes its main advantage.

**Q: Why does Bulletproofs verification take linear time when the proof is logarithmic in size?**

The proof is short because the folding argument sends only two group elements per round, and there are $$\log_2 d$$ rounds. But the last check requires the verifier to confirm that the folded generator equals a specific combination of all $$d$$ original generators, and that is a multi-scalar multiplication over $$d$$ elements.

The corresponding scalar quantity is cheap, because the challenge vector has a product structure that F11 makes explicit, but the group computation has no such shortcut. Short proof, expensive verification, and the two are not in tension because they measure different things.

**Q: How does Halo remove that linear check when it is inherent to the argument?**

It does not remove it, it moves it. Halo splits verification into the logarithmic part and the linear multi-scalar multiplication, puts only the logarithmic part inside the recursive circuit, and carries the outstanding linear check forward as a fixed-size deferred state.

Each step merges the new outstanding check into the accumulated one, so the state never grows. The final verifier, standing outside every circuit, performs the linear computation exactly once for the whole chain. The cost of verifying a million steps ends up close to the cost of verifying one.

**Q: Which of these systems are broken by a quantum computer, and why is only one safe?**

Pairing-based systems and discrete-log systems all rest on the hardness of discrete logarithms in some group, which Shor's algorithm solves efficiently. The pairing-based ones in the library are Pinocchio, Groth16, Sonic and Marlin; the discrete-log ones are Bulletproofs, Halo, Spartan in its discrete-log instantiation, and Nova.

STARKs rest only on collision resistance of a hash function, and the best known quantum attack on that is Grover's algorithm, which merely halves the effective security level and is compensated by doubling the output size.

So the dividing line is not the proof system's design but the commitment scheme underneath it, which is another reason to read these papers in terms of their layers.

**Q: Combining several of these ideas, why is knowledge soundness rather than plain soundness the property Zerocash needs?**

Zerocash spends a coin by proving that a valid unspent coin exists in the Merkle tree and that its nullifier is being revealed. Plain soundness would only guarantee that such a coin exists somewhere in the tree, which is trivially true for any honest user's coin and therefore proves nothing about the spender.

What the system needs is that the party producing the proof holds the coin's secret, and that is exactly what knowledge soundness formalises through the extractor of F14.

This is also why the compilation step matters: Marlin's recipe insists on an *extractable* polynomial commitment scheme, because a merely binding commitment would give an argument, not an argument of knowledge.

**Q: The library has one paper that proves things cannot be done. Is it worth reading?**

Yes, and reading it early saves time later. Goldreich and Krawczyk establish that the plain zero-knowledge definition does not survive sequential composition, that black-box simulation zero knowledge does not survive parallel execution, and that three-round black-box simulation zero-knowledge interactive proofs exist only for languages already in BPP.

Those results are the reason later papers state their round complexity carefully, use auxiliary-input definitions of zero knowledge, and treat parallel repetition as something requiring proof rather than an obvious optimisation. Without that context, a lot of otherwise unmotivated care in the constructions looks arbitrary.

## Gaps

Several statements in the article rest on no cited passage, or on sources it names without a public link; they are the points to check before relying on it.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| Concept 3 and the family-tree diagram say sum-check "appears inside the constraint composition step of STARKs", with no section cited. | The claim does not hold for the STARK paper: ePrint 2018/046 has no sum-check step, and the word appears there only in the title of a cited reference. Its pipeline goes from AIR to APR, then through the algebraic linking IOP (ALI) to a Reed-Solomon proximity test answered by FRI. Univariate sum-check belongs to later systems such as Aurora and Marlin. The diagram edge "GKR to STARK" carries the same error. | [Ben-Sasson et al., ePrint 2018/046](https://eprint.iacr.org/2018/046) (2018-03-06), section 2.3 and Appendix D on ALI; [Chiesa et al., ePrint 2019/1047](https://eprint.iacr.org/2019/1047) for a univariate sum-check. |
| F8 says $$B$$, $$\alpha$$, $$\beta$$, $$\gamma$$, $$\delta$$ are "the $$\mathbb G_2$$ (and $$\mathbb G_1$$) setup elements" without saying which lies in which group. | In Groth16 the proof is $$\pi = ([A]_1, [C]_1, [B]_2)$$, so $$B$$ is a proof element in $$\mathbb G_2$$, not a setup element; of the setup elements, $$\alpha$$ is in $$\mathbb G_1$$ and $$\beta$$, $$\gamma$$, $$\delta$$ are in $$\mathbb G_2$$. A reader implementing or auditing a verifier needs the exact group of each term. | The verification algorithm (Vfy) of the NILP-to-NIZK construction in [Groth, ePrint 2016/260](https://eprint.iacr.org/2016/260) (2016). |
| Concept 13 says "several deployed systems have been broken exactly here" without naming one. | An unsupported incident claim cannot be checked, and the examples would show what a missing transcript field costs. | Name the systems and cite their disclosures, for example Trail of Bits, [Coordinated disclosure of vulnerabilities affecting Girault, Bulletproofs, and PlonK](https://blog.trailofbits.com/2022/04/13/part-1-coordinated-disclosure-of-vulnerabilities-affecting-girault-bulletproofs-and-plonk/) (2022-04-13, accessed 2026-12-29), which names the "Frozen Heart" class. |
| Concept 15 and F15 give Nova's per-step circuit as about 10,000 constraints and "an order of magnitude smaller than Halo's", with no page cited. | Both numbers set the reader's view of the cost of recursion. | Find the figures in [Kothapalli, Setty and Tzialla, ePrint 2021/370](https://eprint.iacr.org/2021/370) and in [Bowe, Grigg and Hopwood, ePrint 2019/1021](https://eprint.iacr.org/2019/1021), and cite them. |
| The first FAQ answer says hash-based proofs are "one or two orders of magnitude larger" than pairing-based ones, with no figure. | The size gap depends on the security level, the code rate and the number of queries. | Compare published proof sizes, starting from [Ben-Sasson et al., ePrint 2018/046](https://eprint.iacr.org/2018/046). |
| Thaler's COSC 544 notes, Kalai's MIT 6.5610 notes, the LFKN paper and Zerocash are cited without a link; the Goldreich-Krawczyk copy read is the full version, while the reference names the ICALP 1990 preliminary version. | A reader cannot open the documents the "Where to read it" lines point to, and the full version may differ from the conference paper. | Find the public pages of the lecture notes and of Zerocash (ePrint 2014/349, not opened for this article), and cite the journal version of Goldreich and Krawczyk (SIAM Journal on Computing, vol. 25, no. 1, 1996). |
| The prerequisites recall background from general knowledge: finite fields, Lagrange interpolation, discrete logarithms, interactive-proof definitions, Merkle trees, the random oracle model and multi-scalar multiplication. | These definitions come from no source the article cites. | Check them against [Thaler, *Proofs, Arguments, and Zero-Knowledge*](https://people.cs.georgetown.edu/jthaler/ProofsArgsAndZK.html), chapters on interactive proofs and commitments. |

## References

### Theoretical foundations

- Goldreich, O., Krawczyk, H.: *On the Composition of Zero-Knowledge Proof Systems*. ICALP 1990.
- Lund, C., Fortnow, L., Karloff, H., Nisan, N.: *Algebraic Methods for Interactive Proof Systems*. JACM 1992. (Origin of the sum-check protocol.)
- Goldwasser, S., Kalai, Y. T., Rothblum, G. N.: [*Delegating Computation: Interactive Proofs for Muggles*](https://dl.acm.org/doi/10.1145/2699436). STOC 2008.
- Thaler, J.: [*Proofs, Arguments, and Zero-Knowledge*](https://people.cs.georgetown.edu/jthaler/ProofsArgsAndZK.html). Lecture notes, 2022. (The modern successor to the COSC 544 course materials in the library.)
- Thaler, J.: COSC 544 *Probabilistic Proof Systems* lecture notes (Georgetown University), *The Sum-Check Protocol* (2017-09-14) and *The GKR Protocol and Its Efficient Implementation* (2017-09-25). No public URL is known to this article.
- Kalai, Y. T.: *The GKR Protocol*, MIT 6.5610 lecture 12 notes (2024-03-13). No public URL is known to this article.

### Pairing-based SNARKs

- Parno, B., Howell, J., Gentry, C., Raykova, M.: [*Pinocchio: Nearly Practical Verifiable Computation*](https://eprint.iacr.org/2013/279). IEEE S&P 2013.
- Groth, J.: [*On the Size of Pairing-Based Non-interactive Arguments*](https://eprint.iacr.org/2016/260). EUROCRYPT 2016.

### Universal and updatable setups

- Maller, M., Bowe, S., Kohlweiss, M., Meiklejohn, S.: [*Sonic: Zero-Knowledge SNARKs from Linear-Size Universal and Updatable Structured Reference Strings*](https://eprint.iacr.org/2019/099). CCS 2019.
- Chiesa, A., Hu, Y., Maller, M., Mishra, P., Vesely, N., Ward, N.: [*Marlin: Preprocessing zkSNARKs with Universal and Updatable SRS*](https://eprint.iacr.org/2019/1047). EUROCRYPT 2020.

### Transparent systems

- Bünz, B., Bootle, J., Boneh, D., Poelstra, A., Wuille, P., Maxwell, G.: [*Bulletproofs: Short Proofs for Confidential Transactions and More*](https://eprint.iacr.org/2017/1066). IEEE S&P 2018.
- Ben-Sasson, E., Bentov, I., Horesh, Y., Riabzev, M.: [*Scalable, transparent, and post-quantum secure computational integrity*](https://eprint.iacr.org/2018/046). IACR ePrint 2018.
- Setty, S.: [*Spartan: Efficient and general-purpose zkSNARKs without trusted setup*](https://eprint.iacr.org/2019/550). CRYPTO 2020.

### Recursion and incrementally verifiable computation

- Bowe, S., Grigg, J., Hopwood, D.: [*Recursive Proof Composition without a Trusted Setup*](https://eprint.iacr.org/2019/1021). IACR ePrint 2019/1021.
- Kothapalli, A., Setty, S., Tzialla, I.: [*Nova: Recursive Zero-Knowledge Arguments from Folding Schemes*](https://eprint.iacr.org/2021/370). CRYPTO 2022.

### Applications

- Ben-Sasson, E., Chiesa, A., Garman, C., Green, M., Miers, I., Tromer, E., Virza, M.: *Zerocash: Decentralized Anonymous Payments from Bitcoin*. IEEE S&P 2014. Extended version: IACR ePrint 2014/349.

### Related articles

- [KZG Polynomial Commitments — The Terms and Formulas, From Beginner to Advanced]({{site.url_complet}}/2026/09/09/kzg-polynomial-commitments-glossary/)
- [Understanding zk-SNARK: A Deep Dive into Zero-Knowledge Proofs]({{site.url_complet}}/2025/07/29/zk-snark-overview/)
- [Halo — Recursive Proof Composition without a Trusted Setup]({{site.url_complet}}/2026/06/19/halo-recursive-proofs/)
- [The GKR Protocol — Delegating Computation with Interactive Proofs]({{site.url_complet}}/2026/06/19/gkr-protocol/)
- [Zero Knowledge Proofs with Bulletproof]({{site.url_complet}}/2024/08/13/bulletproof-zero-knowledge-proof/)
- [FRI and Proximity Proofs, Part 1 — Reed-Solomon Codes, IOPs of Proximity, Quotienting and Folding]({{site.url_complet}}/2026/09/11/fri-proximity-proofs-part-1-codes-iop-quotienting-folding/)
