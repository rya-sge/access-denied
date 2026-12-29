---
layout: post
title: "Lattice-Based Cryptography - The Short Integer Solution (SIS) Problem"
date: 2025-04-23
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: cryptography security post-quantum
tags: lattice sis post-quantum cryptography
description: The Short Integer Solution (SIS) problem, an average-case lattice problem with a worst-case hardness reduction, believed hard even for quantum computers.
image: /assets/article/cryptographie/lattice/lattice-sis-mindmap.png
isMath: true
---

**Short integer solution (SIS)** is an average-case problem used in [lattice-based cryptography](https://en.wikipedia.org/wiki/Lattice-based_cryptography) constructions.  SIS is one of the problems believed to be hard even for quantum computers. 

SIS was introduced by Ajtai in 1996 who presented a family of one-way functions based on the SIS problem. 

 SIS underpins a wide range of cryptographic protocols, from digital signatures, hash function, to post-quantum encryption schemes.

> This article comes primarily  from several different pdfs as well as Wikipedia. I hope to make it more personal in the future

[TOC]

## What you need to know first

The article relies on the following notions without developing them:

- **Modular arithmetic and $$\mathbb{Z}_q$$.** $$\mathbb{Z}_q$$ is the set of integers $$\{0, \dots, q-1\}$$ with addition and multiplication taken modulo $$q$$. SIS works with a matrix whose entries are in $$\mathbb{Z}_q$$ and asks for a combination of its columns that is zero modulo $$q$$.
- **Lattice.** The set of all integer combinations of a few linearly independent vectors (a basis), which forms a regular grid of points in $$n$$-dimensional space. SIS solutions are short vectors of such a lattice.
- **Vector norm.** A measure of a vector's length: the Euclidean norm is the usual length, and the infinity norm $$\lVert \mathbf{x} \rVert_\infty$$ is the largest absolute value of its coefficients. "Short" in SIS means a small norm.
- **Hardness assumption and reduction.** A scheme is secure under an assumption when breaking it would solve a problem believed to be hard. A reduction from problem P to problem Q shows that an algorithm for Q yields an algorithm for P, so Q is at least as hard as P; the worst-case to average-case result below is such a reduction.
- **CDH, DDH and factoring.** The computational and decisional Diffie-Hellman problems (computing or recognising $$g^{ab}$$ from $$g^a$$ and $$g^b$$) and integer factoring are the classic hardness assumptions of pre-quantum public-key cryptography. The article uses them as examples of average-case problems.
- **Security parameter and polynomial bounds.** The security parameter ($$n$$ or $$\lambda$$) sets the size of an instance, and $$\mathrm{poly}(n)$$ means a quantity bounded by a polynomial in $$n$$. Parameters such as $$q = \mathrm{poly}(n)$$ grow with it while the problem stays hard.
- **Quantum threat.** Shor's algorithm would let a large quantum computer factor integers and compute discrete logarithms efficiently, breaking RSA and elliptic-curve cryptography. No such algorithm is known for lattice problems, which is why SIS is used in post-quantum schemes; see [Post-Quantum Cryptography in 2026]({{site.url_complet}}/2026/10/29/post-quantum-cryptography-algorithms-overview/).

## Average VS worst-case problem

The Short Integer Solution (SIS) problem is an *average* case problem that is used in lattice-based cryptography constructions. Ajtai showed that it is secure in an average case if ![{\displaystyle \mathrm {SVP} _{\gamma }}](https://wikimedia.org/api/rest_v1/media/math/render/svg/6cdaf054b38c3d4501a98ef0e0874ac4cf9efbe1) (where ![{\displaystyle \gamma =n^{c}}](https://wikimedia.org/api/rest_v1/media/math/render/svg/6556c3ef5e2c02127afc193d154dba653591cca2) for some constant ![{\displaystyle c>0}](https://wikimedia.org/api/rest_v1/media/math/render/svg/2ba126f626d61752f62eaacaf11761a54de4dc84)) is hard in a worst-case scenario. Such a reduction is called a *worst-case to average-case reduction*. 

One of the key features that lattice cryptography provides is that it allows cryptography to be based on worst-case problems. 

- Average problems:

So far, all of the problems that we have seen so far such as CDH, DDH, and Factor are all average-case problems. In order for an adversary to break these problems, it must only succeed in solving the problem for some random instance. 

-  Worst-case. 

Lattice cryptography can be based on worst-case problems such as GapSVP. In order for an adversary to break these problems, it must succeed in solving the problem on all instance of the problem.

![Average-case and worst-case factoring assumptions: the average case samples the primes at random, the worst case only requires one hard modulus N to exist]({{site.url_complet}}/assets/article/cryptographie/lattice/average-worst-case-problem.png)

Image from [crypto.stanford - Lecture 9: Lattice Cryptography and the SIS Problem](https://crypto.stanford.edu/cs355/18sp/lec9.pdf)

Average case problems are the problems that are hard to be solved for some randomly selected instances. For cryptography applications, worst case complexity is not sufficient, and we need to guarantee cryptographic construction are hard based on average case complexity. 

But thanks to Ajtai, if SIVP_y is hard in the worst-case, then SIS is hard on average.



Schema from [Cryptography 101 - Lecture 5. SIS/LWE and lattices](https://www.youtube.com/watch?v=5QdJJWS7Umw)

![Ajtai's reduction: any lattice basis D is mapped to a random SIS instance, and an SIS solution z yields a solution to SIVP gamma in the lattice L(D)]({{site.url_complet}}/assets/article/cryptographie/lattice/SIS-average-case.png)



Reference:  [Wikipedia - Short integer solution problem](https://en.wikipedia.org/wiki/Short_integer_solution_problem), [Cryptography 101 - Lecture 5. SIS/LWE and lattices](https://www.youtube.com/watch?v=5QdJJWS7Umw)

### Lattice Problems

In order to construct crypto schemes, worst-case problems such as`GapSVP` are not used directly. 

Instead, people use average-case problems that have reductions from GapSVP. 

There are two main average-case problems that people use.

- The first problem is called the **short integers solutions (SIS)** problem, which was introduced by Ajtai. It gives rise to one-way functions, collision-resistant hash functions, digital signatures, and other “minicrypt” primitives. 
- The second problem is called the **learning with errors (LWE)** problem, which was introduced by Regev. It gives rise to public-key encryption, fully homomorphic encryption, identity-based encryption, and beyond. 

The existence of an adversary that can break SIS or LWE can be directly translated to breaking the GapSVP problem. 

## What Is the SIS Problem?

The SIS problem can be understood as follows:

Let `n, m, q, B` ∈ `N` be positive integers.

Given a matrix A, **find** a non-zero integer vector X such that:
$$
\begin{aligned}
A \in \mathbb{Z}_q^{n \times m}
\end{aligned}
$$

$$
\begin{aligned}
\mathbf{x} \in \mathbb{Z}^m \
\end{aligned}
$$

$$
\begin{aligned}
A \cdot \mathbf{x} \equiv \mathbf{0} \pmod{q} \quad \text{and} \quad \|\mathbf{x}\|_∞ \leq B
\end{aligned}
$$

where:

x is a *non-zero* vector

In simpler terms, SIS asks for a short (i.e., low-norm) integer vector that satisfies a modular linear equation defined by a given matrix.

So the SIS problem is parameterized by the matrix dimensions n, m ∈ N, modulus q, and a norm bound `B` on the solution. 

At first, it might be difficult to keep track of all these parameters.

- One should think of `n` as the security parameter `λ` that defines the hardness of the problem. 

The bigger the n is, the harder the problem becomes. 

- The parameter `m` is set depending on the specific applications, but generally m >> n. 
- The modulus `q` can be set to be any `q = poly(n)`, but concretely, just think of `q = O(n^2 )`. 
- The norm bound `B << q` should also be set depending on the specific applications

It is conjectured that for any sufficiently large security parameter `n ∈ N`, for any `m, q, B ∈ N` satisfying `q > B · poly(n)` for any polynomial poly, the SIS(n, m, q, B) is hard. 

The SIS(n, m, q, B) problem can be used to construct a collision resistant hash function.

Reference: [crypto.stanford - Lecture 9: Lattice Cryptography and the SIS Problem](https://crypto.stanford.edu/cs355/18sp/lec9.pdf)

## Why Is SIS Hard?

SIS is a generalization of well-known hard problems in lattice theory, especially the **Shortest Vector Problem (SVP)**. The difficulty of SIS depends on the parameters \( n \), \( m \), \( q \), and B. For appropriately chosen values, SIS is believed to be computationally infeasible, even for quantum adversaries.

The hardness of SIS has been rigorously related to worst-case lattice problems, meaning that an algorithm that solves random SIS instances with non-negligible probability can be turned into an algorithm that solves approximate lattice problems such as SIVP on their hardest instances. This connection makes SIS a powerful foundation for cryptographic applications.

## SIS in Cryptography

SIS is the hardness basis of several **lattice-based cryptographic primitives**, including:

- **Hash functions**: SIS-based constructions yield collision-resistant hash functions with strong security guarantees.
- **Digital signatures**: Many post-quantum signature schemes, like **Lyubashevsky’s scheme**, rely on SIS.
- **Zero-knowledge proofs**: SIS enables efficient, non-interactive zero-knowledge proofs that are post-quantum secure.
- **Commitment schemes**: SIS offers a strong basis for building binding and hiding commitment protocols.

### Post-Quantum Cryptography

The SIS problem and its variants are used in several post-quantum security schemes including [CRYSTALS-Dilithium](https://en.wikipedia.org/wiki/Lattice-based_cryptography) and [Falcon](https://en.wikipedia.org/wiki/Lattice-based_cryptography).

See [falcon sign ](https://falcon-sign.info) & [CRYSTALS-Dilithium](https://pq-crystals.org/dilithium/data/dilithium-specification-round3.pdf)

## SIS vs. LWE

SIS is often discussed alongside the **Learning With Errors (LWE)** problem. While LWE underlies many encryption schemes, SIS is primarily used for authentication and integrity-related protocols like signatures. Both are fundamental to **post-quantum cryptography**, but they solve different problems and have different mathematical structures.

## Conclusion

The article establishes what SIS is, where its hardness comes from and what it is used for.

- **The problem.** Given a random matrix $$A \in \mathbb{Z}_q^{n \times m}$$, SIS asks for a non-zero integer vector $$\mathbf{x}$$ with $$A \cdot \mathbf{x} \equiv \mathbf{0} \pmod{q}$$ and $$\lVert \mathbf{x} \rVert_\infty \leq B$$; $$n$$ is the security parameter, $$m$$ is generally much larger than $$n$$, $$q$$ is polynomial in $$n$$ and $$B$$ is much smaller than $$q$$.
- **Worst-case foundation.** SIS is an average-case problem, like CDH, DDH or factoring, but Ajtai's 1996 reduction shows that solving random SIS instances would solve approximate lattice problems such as SIVP on their hardest instances, so SIS is hard on average if those problems are hard in the worst case.
- **Quantum resistance.** No efficient quantum algorithm is known for these lattice problems, so SIS is believed hard even for quantum computers, which is why it is used in post-quantum schemes.
- **What it builds.** SIS gives the "minicrypt" primitives: one-way functions, collision-resistant hash functions, signatures such as Lyubashevsky's scheme, commitments and zero-knowledge proofs. Its companion LWE, introduced by Regev, gives public-key, fully homomorphic and identity-based encryption.
- **In standards.** SIS and its variants are used in the post-quantum signatures CRYSTALS-Dilithium and Falcon.

The diagram summarises this chain, from the worst-case lattice problems through Ajtai's reduction to SIS, the primitives it gives and the signatures that use it, with LWE beside it.

![SIS hardness chain: worst-case GapSVP and SIVP reduce to average-case SIS and LWE; SIS gives hashes, signatures and commitments, LWE gives encryption]({{site.url_complet}}/assets/article/cryptographie/lattice/2025-04-24-short-integer-solution-conclusion.png)

Mindmap made with the help of ChatGPT

![Mindmap of the SIS problem covering its definition, parameters, hardness, cryptographic applications, the comparison with LWE and its post-quantum relevance]({{site.url_complet}}/assets/article/cryptographie/lattice/lattice-sis-mindmap.png)

## Annex

### Key Terms

The table defines the lattice and complexity vocabulary the article uses, from the basic notions to the SIS parameters and the primitives built on it.

| Term | Definition |
|------|------------|
| **Lattice** | The set of all integer combinations of a basis of vectors, a regular grid of points in $$n$$-dimensional space on which the hard problems below are defined. |
| **Shortest Vector Problem (SVP)** | Finding the shortest non-zero vector of a lattice; its approximate versions are the worst-case problems lattice cryptography rests on. |
| **GapSVP and SIVP** | Approximate worst-case lattice problems, with approximation factor $$\gamma$$: deciding the length of the shortest vector within $$\gamma$$, and finding $$n$$ short independent vectors. |
| **Average-case problem** | A problem that must be hard on randomly chosen instances; an adversary breaks it by solving some random instance, as with CDH, DDH or factoring. |
| **Worst-case problem** | A problem that must be hard on its hardest instances; breaking it requires solving every instance. |
| **Worst-case to average-case reduction** | Ajtai's 1996 result that solving random SIS instances would solve worst-case lattice problems, so SIS is hard on average if those are hard in the worst case. |
| **Short Integer Solution (SIS)** | Given a random $$n \times m$$ matrix $$A$$ over $$\mathbb Z_q$$, finding a non-zero integer vector $$\mathbf x$$ with $$A \cdot \mathbf x \equiv \mathbf 0 \pmod q$$ and $$\lVert \mathbf x \rVert_\infty \leq B$$. |
| **SIS parameters** | The dimensions $$n$$ (the security parameter) and $$m$$ (generally much larger than $$n$$), the modulus $$q$$, typically polynomial in $$n$$, and the norm bound $$B$$, much smaller than $$q$$. |
| **Infinity norm** | The largest absolute value among a vector's coefficients; SIS bounds the solution in this norm, which is what makes it short. |
| **Learning With Errors (LWE)** | Regev's companion average-case problem, recovering a secret from noisy linear equations, which yields public-key and fully homomorphic encryption. |
| **One-way function** | A function easy to compute and hard to invert; Ajtai built the first SIS-based family. |
| **Collision-resistant hash function** | A function for which two inputs with the same output cannot feasibly be found; SIS yields one directly, since a collision gives a short solution. |
| **Minicrypt** | The class of primitives obtainable from one-way functions (hash functions, signatures, commitments), which is where SIS-based constructions sit. |
| **Post-quantum cryptography** | Cryptography designed to resist quantum adversaries; SIS and its module variants underlie signatures such as CRYSTALS-Dilithium and Falcon. |

## Frequently Asked Questions

**Q: What exactly does the SIS problem ask for?**

Given a matrix $$A \in \mathbb{Z}_q^{n \times m}$$, find a non-zero integer vector $$\mathbf{x} \in \mathbb{Z}^m$$ such that $$A \cdot \mathbf{x} \equiv \mathbf{0} \pmod{q}$$ and $$\lVert \mathbf{x} \rVert_\infty \leq B$$. In words: a short combination of the columns of $$A$$ that sums to zero modulo $$q$$.

**Q: What role does each SIS parameter play?**

Each parameter has its own job:

- $$n$$ is the security parameter: the larger it is, the harder the problem.
- $$m$$ is the number of columns, set by the application and generally much larger than $$n$$.
- $$q$$ is the modulus, any polynomial in $$n$$, concretely about $$n^2$$ in the Stanford lecture.
- $$B$$ is the norm bound on the solution, set by the application and much smaller than $$q$$.

SIS is conjectured hard for large $$n$$ when $$m$$ is large enough for solutions to exist (for example $$m > n \log_2 q$$) and $$q$$ exceeds $$B$$ by a large enough polynomial factor in $$n$$.

**Q: What is the difference between an average-case and a worst-case problem, and why does it matter for SIS?**

An adversary breaks an average-case problem by solving it on some randomly chosen instances, as with CDH, DDH or factoring. A worst-case problem is broken only by an algorithm that solves every instance, including the hardest ones. That is a stronger requirement on the attacker, so worst-case hardness is a weaker and more believable assumption.

Cryptography needs average-case hardness, because keys and instances are drawn at random. Thanks to Ajtai's reduction, SIS is an average-case problem whose hardness is backed by worst-case lattice problems such as SIVP.

**Q: How does SIS yield a collision-resistant hash function?**

Take $$f_A(\mathbf{x}) = A \cdot \mathbf{x} \bmod q$$ on binary inputs $$\mathbf{x} \in \{0,1\}^m$$ with $$m > n \log_2 q$$, so there are more inputs than outputs and collisions must exist. Two inputs $$\mathbf{x} \neq \mathbf{x}'$$ with the same output give $$A \cdot (\mathbf{x} - \mathbf{x}') \equiv \mathbf{0} \pmod{q}$$, and $$\mathbf{x} - \mathbf{x}'$$ is non-zero with entries in $$\{-1, 0, 1\}$$: an SIS solution with $$B = 1$$. Finding a collision is therefore at least as hard as solving SIS.

**Q: Which problem would a designer pick for a signature scheme and which for encryption, according to the article?**

SIS for the signature and LWE for the encryption. The article places SIS on the side of the "minicrypt" primitives used for authentication and integrity, such as hash functions and signatures, while LWE gives public-key, fully homomorphic and identity-based encryption.

Both rest on reductions from worst-case lattice problems.

**Q: Why is SIS used in post-quantum cryptography while factoring-based schemes are not?**

Shor's algorithm would let a large quantum computer factor integers and compute discrete logarithms, which breaks RSA and elliptic-curve schemes. No comparable quantum algorithm is known for lattice problems such as SIVP, and the worst-case to average-case reduction carries that hardness over to SIS asymptotically. Schemes built on SIS variants, such as CRYSTALS-Dilithium and Falcon, take their concrete parameters from the best known attacks and are expected to resist quantum attackers.

## Gaps

The article was assembled from lecture notes, Wikipedia and ChatGPT output, and the points below were not settled by its sources.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| Part of the text comes from ChatGPT prompts (listed in References), notably the "Why Is SIS Hard?" and "SIS in Cryptography" sections, which cite no source. | Generated text can state a plausible claim that the literature does not support. | The [Stanford CS355 lecture 9 notes](https://crypto.stanford.edu/cs355/18sp/lec9.pdf) and the [Simons Institute notes on SIS](https://simons.berkeley.edu/sites/default/files/docs/14967/sis.pdf). |
| The reduction is stated with three different worst-case problems: $$\mathrm{SVP}_\gamma$$ in the first paragraph, SIVP in the Ajtai sentence and the figure, GapSVP in "Lattice Problems". | A reader cannot tell which worst-case problem Ajtai's 1996 result reduces from, and with which approximation factor. | Ajtai's 1996 paper "Generating hard instances of lattice problems" and Micciancio and Regev, "Worst-case to average-case reductions based on Gaussian measures" (2004), neither linked here, and the Simons notes. |
| "SIS is a generalization of the Shortest Vector Problem" has no source and differs from the reduction-based wording used elsewhere in the article. | SIS is a short-vector problem on random q-ary lattices $$\{\mathbf{x} : A\mathbf{x} \equiv \mathbf{0} \bmod q\}$$, a special average-case family rather than a generalisation; its link to worst-case SVP and SIVP is a reduction. | The Stanford lecture notes, section on SIS and lattices. |
| The claim that SIS "enables efficient, non-interactive zero-knowledge proofs" and the commitment-scheme claim name no construction. | Without a named scheme the claim cannot be checked or followed up. | A survey of lattice-based zero-knowledge proofs and commitments; none is cited by the article. |
| CRYSTALS-Dilithium and Falcon are linked to the Wikipedia lattice-cryptography page, and the article does not say which SIS variant each one uses. | The site's ML-DSA article states that ML-DSA (from Dilithium) rests on Module-LWE and a Module-SIS variant, and Falcon is a hash-and-sign scheme whose security rests on SIS over NTRU lattices; this article mentions neither. | The [Dilithium round-3 specification](https://pq-crystals.org/dilithium/data/dilithium-specification-round3.pdf) and the [Falcon site](https://falcon-sign.info); the ring and module variants of SIS. |
| The mindmap gives $$A \in \mathbb{Z}_q^{m \times n}$$, $$\mathbf{x} \in \mathbb{Z}^n$$ and a bound $$\beta$$, while the body uses $$n \times m$$, $$\mathbb{Z}^m$$ and $$B$$, and it mentions a "NIST PQC candidate basis" the body does not develop. | The cover image contradicts the definition in the text. | Redraw the mindmap with the body's notation. |
| The prerequisites recall background from general knowledge: Shor's algorithm, the definitions of CDH and DDH, reductions and polynomial bounds. | These points are not taken from the cited sources and should be checked. | The Stanford lecture notes and a standard textbook on provable security. |
| The Simons Institute PDF is listed in References but is not cited in the body. | It is unclear which statements, if any, come from it. | Read the [Simons notes](https://simons.berkeley.edu/sites/default/files/docs/14967/sis.pdf) and cite them where they support a claim. |

## References


- ChatGPT with the inputs "Write me an article about *Short Integer Solution (SIS)*", "Explain this: the hardness of SIS has been rigorously related to worst-case lattice problems...."
- [crypto.stanford - Lecture 9: Lattice Cryptography and the SIS Problem](https://crypto.stanford.edu/cs355/18sp/lec9.pdf)
- [Simons berkeley - The SIS Problem and Cryptographic Applications](https://simons.berkeley.edu/sites/default/files/docs/14967/sis.pdf)
- [Wikipedia - Short integer solution problem](https://en.wikipedia.org/wiki/Short_integer_solution_problem)

### Related articles

- [ML-DSA — The Module-Lattice Digital Signature Standard (FIPS 204)]({{site.url_complet}}/2026/06/29/ml-dsa-fips-204-post-quantum-signatures/)
- [ML-KEM — The Module-Lattice Key-Encapsulation Standard (FIPS 203)]({{site.url_complet}}/2026/06/29/ml-kem-fips-203-post-quantum-key-encapsulation/)
- [Post-Quantum Cryptography in 2026 — The Algorithms, What They Do and Who Deploys Them]({{site.url_complet}}/2026/10/29/post-quantum-cryptography-algorithms-overview/)
- [How Computers Sign Messages That Even a Quantum Computer Cannot Fake — Explained for a 10-Year-Old]({{site.url_complet}}/2026/07/03/ml-dsa-post-quantum-signatures-eli10/)
