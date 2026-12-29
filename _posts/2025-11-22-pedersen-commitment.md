---
layout: post
title: The Pedersen Commitment - Overview
date: 2025-11-22
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: cryptography
tags: pedersen commitment secret sharing
description: Pedersen commitment provides a way to commit to a secret value while keeping it hidden, and ensures the value cannot be changed later.
image: /assets/article/cryptographie/pedersen/2025-11-22-pedersen-commitment-mindmap.png
isMath: true
isMermaid: true
---

The **Pedersen commitment** is a cryptographic primitive introduced by **Torben Pryds Pedersen** in 1991 in his paper *“[Non-Interactive and Information-Theoretic Secure Verifiable Secret Sharing.](https://link.springer.com/chapter/10.1007/3-540-46766-1_9)”* (CRYPTO '91)
 It provides a way to *commit* to a secret value while keeping it hidden, and ensures the value cannot be changed later.

> This article has been written with the help of ChatGPT

[TOC]

## What you need to know first

The construction relies on a few notions from group-based cryptography that the article uses without defining them.

- **Cyclic group of prime order**: a group $$G$$ of prime order $$q$$ in which every element other than the identity is a generator, meaning its successive powers produce the whole group. The commitment $$c = g^s \cdot h^t$$ is computed in such a group, from two generators $$g$$ and $$h$$.
- **Integers modulo $$q$$**: $$\mathbb Z_q$$ is the set $$\{0, \dots, q-1\}$$ with addition and multiplication taken modulo $$q$$. Exponents in $$G$$ behave as elements of $$\mathbb Z_q$$, which is why the secret $$s$$ and the blinding factor $$t$$ are taken from it.
- **Discrete logarithm problem**: given $$g$$ and $$h = g^a$$, finding $$a$$ is assumed to be computationally infeasible in a well-chosen group. The binding property rests on this assumption; see [Le Logarithme Discret sur courbe elliptique avec SageMath]({{site.url_complet}}/2021/07/30/logarithme-discret-courbe-elliptique/) for the elliptic-curve version.
- **Information-theoretic versus computational security**: a property is information-theoretic when it holds even against an attacker with unlimited computing power, and computational when it only holds as long as some problem stays hard to solve. The article uses this distinction to compare hiding and binding.
- **Range proofs**: a zero-knowledge proof that a committed value lies in a given interval, for example that an amount is non-negative, without revealing it. Monero pairs its commitments with range proofs such as Bulletproofs; see [Zero Knowledge Proofs with Bulletproof]({{site.url_complet}}/2024/08/13/bulletproof-zero-knowledge-proof/).

## Core Idea

We work in a finite cyclic group **G** of prime order **q**, where the **discrete logarithm problem** is hard.

We select two generators **g** and **h** in **G**, such that no one knows a value **a** where 
$$
\begin{aligned}
h = g^a
\end{aligned}
$$

To commit to a secret value **s**, with **0 ≤ s < q**, we:

1. Pick a random blinding factor **t** from **Z_q**.

2. Compute the commitment:

   
   $$
   \begin{aligned}
   c = g^s * h^t
   \end{aligned}
   $$
   

The value **c** is the commitment to **s**.
 To open the commitment, you reveal **(s, t)**, and anyone can verify:
$$
\begin{aligned}
c = g^s * h^t
\end{aligned}
$$

------

## Properties

### Hiding

Because **t** is random, the commitment **c** hides **s**.
Even if someone sees **c**, they cannot determine **s** because there are many possible pairs **(s, t)** that yield the same **c**.

### Binding

Under the discrete logarithm assumption, it is infeasible to find another pair **(s', t')** such that:

**(s' ≠ s)** and **(c = g^{s'} \* h^{t'})**

If you could do that, you would effectively solve the discrete logarithm problem, which is assumed to be hard.

------

## Homomorphic Property

Pedersen commitments are **additively homomorphic**.
 If you have two commitments:
$$
\begin{aligned}
c1 = g^{s1} * h^{t1}
\end{aligned}
$$

$$
\begin{aligned}
c2 = g^{s2} * h^{t2}
\end{aligned}
$$

Then their product is:
$$
\begin{aligned}
c1 * c2 = g^{s1 + s2} * h^{t1 + t2}
\end{aligned}
$$

This means **(c1 \* c2)** is a commitment to **(s1 + s2)**, using blinding factor **(t1 + t2)**.

This property is extremely useful in privacy-preserving systems, because you can prove relations among committed values without revealing them.

------

## Why It Matters

A commitment scheme like Pedersen’s allows you to:

- **Lock in** a value without revealing it immediately.
- **Prove** something about it later (like its range or sum).
- **Ensure** you cannot change it after committing.

Such schemes are critical in applications like:

- Auctions (commit bids first, reveal later)
- Secret sharing
- Zero-knowledge proofs
- Blockchain confidentiality

------

## Use in Blockchain and Privacy Systems

Because Pedersen commitments are both *hiding* and *homomorphic*, they are used in many privacy-preserving blockchain systems.

### Monero

Monero uses Pedersen commitments in its **Ring Confidential Transactions (RingCT)** protocol.
 Transaction amounts are hidden with commitments **(c = g^s \* h^t)**, but validators can still verify the following equation without seeing the actual amounts:

**(Σ inputs = Σ outputs + fees)**

 Range proofs (like Bulletproofs) ensure that each committed amount is non-negative and within valid limits.

As a result:

When you spend Monero, the value of the inputs that you are spending and the value of the outputs you are sending are encrypted and opaque to everyone except the recipient of each of those outputs. 

- Pedersen commitments allow you to send Monero without revealing the value of the transactions. 
- Pedersen commitments also make it possible for people to verify that transactions on the blockchain are valid and not creating Monero out of thin air.

Reference: [Monero - Pedersen Commitment](https://www.getmonero.org/resources/moneropedia/pedersen-commitment.html) / [Ring - Confidential Transactions](https://eprint.iacr.org/2015/1098.pdf)

#### Other

##### Project Khokha

2018 / PoC: The South African Reserve Bank’s **Project Khokha**, built on ConsenSys’ Quorum blockchain, used Pedersen commitments and range proofs for a Proof Of Concept of **confidential interbank settlements**. This could allow banks to transact privately but still maintain regulatory assurance.

Reference: [consensys.io - Project Khokha: Blockchain Case Study for Central Banking in South Africa](https://consensys.io/blockchain-use-cases/finance/project-khokha)

### Other Uses

Pedersen commitments are also standard building blocks in:

- **Zero-knowledge proofs** (e.g., zk-SNARKs, Bulletproofs)
- **Range proofs**
- **Confidential assets** in enterprise blockchains
- **Voting systems** where ballots must remain private but verifiable

------

## Limitations and Considerations

- The generators **g** and **h** must be chosen so that no one knows the relation between them (i.e., no **a** where **h = g^a**).
   If this relation is known, the commitment loses its binding property: the committer can open the same commitment to another value. Hiding is not affected, since $$h^t$$ still masks the value perfectly.
- **Hiding** is information-theoretic (depends on random **t**).
   **Binding** is computational: it relies on the discrete log problem being hard.
- If discrete logs become easy (e.g., via quantum computing), the scheme’s binding property breaks.
- Commitments alone don’t prevent negative or invalid values: you need range proofs or other zero-knowledge checks for that.

------

## Conclusion

The **Pedersen commitment** lets a party commit to a value that stays hidden and that cannot be changed later, and its additive homomorphism lets others check relations between committed values without opening them:

- **Construction.** In a group of prime order $$q$$ where the discrete logarithm is hard, with two generators $$g$$ and $$h$$ whose relation $$h = g^a$$ nobody knows, the commitment to $$s$$ is $$c = g^s \cdot h^t$$ for a random blinding factor $$t$$ in $$\mathbb Z_q$$; opening reveals $$(s, t)$$ and anyone recomputes $$c$$.
- **Two kinds of security.** Hiding is information-theoretic, because the random $$t$$ masks $$s$$ and many pairs $$(s, t)$$ give the same $$c$$. Binding is computational: it rests on the discrete logarithm problem, so it fails if anyone knows $$a$$, or if discrete logarithms become easy, for example with a quantum computer. Hiding survives both.
- **Additive homomorphism.** The product $$c_1 \cdot c_2$$ is a commitment to $$s_1 + s_2$$ with blinding factor $$t_1 + t_2$$.
- **Use in Monero.** RingCT hides transaction amounts in Pedersen commitments while validators check that inputs equal outputs plus fees. Commitments alone do not rule out negative values, so each amount also carries a range proof such as a Bulletproof.
- **Other uses.** Project Khokha's 2018 proof of concept used Pedersen commitments and range proofs for confidential interbank settlement, and the primitive is a building block of zero-knowledge proofs, confidential assets and voting systems.

**Projects that use Pedersen commitments include:**

- Monero (for confidential transactions)
- MobileCoin (for private payments)
- Project Khokha (for interbank settlement privacy)
- Various zero-knowledge proof frameworks (like Bulletproofs)

The diagram summarises how the commitment is built, which assumption each property rests on, and where the homomorphism is used:

```mermaid
flowchart TD
    G["Group of prime order q, discrete logarithm hard"] --> GEN["Generators g and h, nobody knows a with h = g^a"]
    GEN --> C["Commit: c = g^s · h^t, with t random in Z_q"]
    C --> O["Open: reveal s and t, anyone recomputes c"]
    C --> HID["Hiding: information-theoretic, from the random t"]
    C --> BIN["Binding: computational, from the discrete logarithm"]
    BIN --> BRK["Lost if a is known or discrete logarithms become easy, for example by quantum computing"]
    C --> HOM["Additive: c1 · c2 commits to s1 + s2 with t1 + t2"]
    HOM --> MON["Monero RingCT: inputs equal outputs plus fees, amounts hidden"]
    MON --> RP["Range proofs such as Bulletproofs: no negative amounts"]
    HOM --> OTH["Project Khokha, zero-knowledge proofs, confidential assets, voting"]
```

![Mindmap of the Pedersen commitment covering setup, commit, open and verify, the hiding, binding and homomorphic properties, applications such as Monero RingCT, and limitations]({{site.url_complet}}/assets/article/cryptographie/pedersen/2025-11-22-pedersen-commitment-mindmap.png)

## Annex

### Key Terms

The table defines the terms the article uses, from the group-theoretic notions behind the construction to the protocols that deploy it.

| Term | Definition |
|------|------------|
| **Commitment scheme** | A primitive that lets a party lock in a value without revealing it, then open it later in a way that cannot be changed. |
| **Generator** | An element of the group whose powers produce the whole group; the scheme uses two generators $$g$$ and $$h$$. |
| **Discrete logarithm assumption** | The assumption that, given $$g$$ and $$h = g^a$$, no efficient algorithm can find $$a$$. |
| **Blinding factor** | The random value $$t$$ from $$\mathbb Z_q$$ that makes the commitment hide the secret $$s$$. |
| **Commitment** | The group element $$c = g^s \cdot h^t$$ that represents the secret $$s$$. |
| **Opening** | Revealing $$(s, t)$$ so that anyone can recompute $$g^s \cdot h^t$$ and compare it with $$c$$. |
| **Hiding** | The property that $$c$$ reveals nothing about $$s$$; for Pedersen commitments it is information-theoretic. |
| **Binding** | The property that the committer cannot open $$c$$ to a different value; for Pedersen commitments it is computational and relies on the discrete logarithm problem. |
| **Additive homomorphism** | The property that the product of two commitments is a commitment to the sum of their values, with the sum of their blinding factors. |
| **Range proof** | A zero-knowledge proof that a committed value lies in a valid range, such as a non-negative amount. |
| **RingCT** | Monero's Ring Confidential Transactions protocol, which hides amounts with Pedersen commitments while letting validators check that inputs equal outputs plus fees. |
| **Bulletproofs** | A range-proof system used with Pedersen commitments, for example in Monero. |

## Frequently Asked Questions

**Q: How do you commit to a value with a Pedersen commitment, and how is it opened?**

Pick a random blinding factor $$t$$ in $$\mathbb Z_q$$ and publish $$c = g^s \cdot h^t$$, where $$s$$ is the secret and $$g$$, $$h$$ are two generators of a prime-order group, chosen so that no one knows a value $$a$$ with $$h = g^a$$. To open it, reveal $$(s, t)$$; anyone recomputes $$g^s \cdot h^t$$ and compares the result with $$c$$.

**Q: Why is hiding information-theoretic while binding is only computational?**

Hiding does not depend on any hard problem: because $$t$$ is random, many pairs $$(s, t)$$ produce the same $$c$$, so even an attacker with unlimited computing power cannot tell which $$s$$ was committed. Binding holds only as long as the discrete logarithm problem stays hard, since finding a second opening $$(s', t')$$ of the same $$c$$ would solve that problem.

**Q: What can a committer do if they know the value $$a$$ with $$h = g^a$$?**

They can open a commitment to a value other than the one committed, so binding is lost.

The commitment is then $$c = g^{s + a t}$$. For any other value $$s'$$ the committer can compute $$t' = t + (s - s') \cdot a^{-1} \bmod q$$, which satisfies $$s' + a t' = s + a t \bmod q$$ and gives a valid opening $$(s', t')$$. The inverse exists because $$h$$ is a generator, so $$a \neq 0 \bmod q$$.

Hiding is not affected, since $$h^t$$ still masks the value. This is why $$g$$ and $$h$$ must be chosen so that no one knows their relation.

**Q: How does Monero check that a transaction creates no coins when every amount is hidden?**

It uses the additive homomorphism. The product of the input commitments commits to the sum of the inputs, and the product of the output commitments commits to the sum of the outputs, so validators can check that inputs equal outputs plus fees without seeing any amount.

That check alone is not enough, because commitments do not prevent negative values. Each committed amount therefore also carries a range proof, such as a Bulletproof, showing that it is non-negative and within valid limits.

**Q: Would a quantum computer break Pedersen commitments?**

It would break binding, not hiding. Binding rests on the discrete logarithm problem, which the article notes could become easy with quantum computing, and a committer who can compute discrete logarithms can open a commitment to another value. Hiding is information-theoretic and does not depend on that problem, so committed values stay hidden.

**Q: Where did the Pedersen commitment come from, and what was it first used for?**

Torben Pryds Pedersen introduced it in 1991, at CRYPTO '91, in the paper *Non-Interactive and Information-Theoretic Secure Verifiable Secret Sharing*. Secret sharing is still one of the applications the article lists, alongside auctions, zero-knowledge proofs and blockchain confidentiality.

## Gaps

The points below are open in the article or its sources, and are the first things to check before relying on it.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The article was written with the help of ChatGPT, and several statements have no cited source: MobileCoin's use of Pedersen commitments, their use in voting systems, confidential assets and zk-SNARKs. | Text generated by a language model can be wrong without showing it. | [RareSkills - What are Pedersen Commitments and How They Work](https://rareskills.io/post/pedersen-commitment), then each project's own documentation. |
| The article says $$g$$ and $$h$$ must be chosen so that nobody knows their relation, but not how this is done in practice. | Binding depends entirely on that choice. | The generator setup in [Pedersen's CRYPTO '91 paper](https://link.springer.com/chapter/10.1007/3-540-46766-1_9) and in the systems that use the scheme. |
| The binding argument is stated, not shown: the article does not give the reduction from a second opening to the discrete logarithm. | A reader cannot check the claim from the article alone. | [Pedersen's CRYPTO '91 paper](https://link.springer.com/chapter/10.1007/3-540-46766-1_9) and the [crypto.stackexchange answer "What is a Pedersen commitment?"](https://crypto.stackexchange.com/questions/64437/what-is-a-pedersen-commitment). |
| The article uses multiplicative notation $$g^s \cdot h^t$$ throughout. The Bulletproofs paper does the same: it works in a generic cyclic group of prime order written multiplicatively, commits as $$V = g^v h^\gamma$$ with the value on $$g$$ and the blinding factor on $$h$$, as this article does, and its implementation runs on the elliptic curve secp256k1 ([Bünz et al., Bulletproofs, IEEE S&P 2018, ePrint 2017/1066](https://eprint.iacr.org/2017/1066), accessed 2026-12-29, sections 2, 4.1 and 6.3). Whether Monero writes its commitments additively on an elliptic curve and which generator carries the amount was not verified for this article. | A reader comparing the article with Monero's documentation may read the roles of the two generators the wrong way round. | [Monero - Pedersen Commitment (Moneropedia)](https://www.getmonero.org/resources/moneropedia/pedersen-commitment.html) and the [Ring Confidential Transactions paper](https://eprint.iacr.org/2015/1098.pdf). |
| The paragraph that starts "When you spend Monero, the value of the inputs…" may be copied from Moneropedia without quotation marks. | Copied text should be in a blockquote with its source named. | Compare it with [Monero - Pedersen Commitment (Moneropedia)](https://www.getmonero.org/resources/moneropedia/pedersen-commitment.html). |
| Project Khokha is cited through a ConsenSys case study, not the South African Reserve Bank's own report. | A vendor page may describe the proof of concept differently from the central bank. | The SARB's Project Khokha report (no URL checked), against the [ConsenSys case study](https://consensys.io/blockchain-use-cases/finance/project-khokha). |
| The article does not say why a commitment cannot prevent a negative value on its own. | It is the reason Monero needs range proofs at all. | The range-proof sections of the [Ring Confidential Transactions paper](https://eprint.iacr.org/2015/1098.pdf). |
| The ACM Digital Library reference is listed without saying what it is. | A reader cannot tell whether it is the same paper as the Springer entry or another source. | The [ACM Digital Library entry](https://dl.acm.org/doi/10.5555/646756.705507). |
| The prerequisites (cyclic groups of prime order, integers modulo $$q$$, the discrete logarithm problem, information-theoretic versus computational security, range proofs) were written from general knowledge. | Background stated without a source should still be checked. | Any introductory cryptography textbook, or the [RareSkills article](https://rareskills.io/post/pedersen-commitment). |

## References

- [Springer - Pedersen, Non-Interactive and Information-Theoretic Secure Verifiable Secret Sharing (CRYPTO '91)](https://link.springer.com/chapter/10.1007/3-540-46766-1_9)
- [RareSkills - What are Pedersen Commitments and How They Work](https://rareskills.io/post/pedersen-commitment)
- [crypto.stackexchange.com - What is a Pedersen commitment?](https://crypto.stackexchange.com/questions/64437/what-is-a-pedersen-commitment)
- [ACM Digital Library - entry doi 10.5555/646756.705507](https://dl.acm.org/doi/10.5555/646756.705507)
- [Monero - Pedersen Commitment (Moneropedia)](https://www.getmonero.org/resources/moneropedia/pedersen-commitment.html)
- [Ring Confidential Transactions (IACR ePrint 2015/1098)](https://eprint.iacr.org/2015/1098.pdf)
- [consensys.io - Project Khokha: Blockchain Case Study for Central Banking in South Africa](https://consensys.io/blockchain-use-cases/finance/project-khokha)

### Related articles

- [Pedersen Hash Function Overview]({{site.url_complet}}/2024/05/07/pedersen-hash-function/)
- [Zero Knowledge Proofs with Bulletproof]({{site.url_complet}}/2024/08/13/bulletproof-zero-knowledge-proof/)
- [Introduction to Shamir’s Secret Sharing - How to share a secret]({{site.url_complet}}/2024/10/29/shamir-secret-sharing-introduction/)
- [KZG Polynomial Commitments — The Terms and Formulas, From Beginner to Advanced]({{site.url_complet}}/2026/09/09/kzg-polynomial-commitments-glossary/)
- [Chainlink DECO, zkTLS oracle]({{site.url_complet}}/2025/01/13/chainlink-deco/)
- [Halo — How to Check an Endless Chain of Work with a Single Glance]({{site.url_complet}}/2026/06/19/halo-recursive-proofs-eli10/)
- [Zero-Knowledge Proof Hacks — A Documented Record of Exploits and Vulnerabilities (2023–2026)]({{site.url_complet}}/2026/06/19/zkp-hacks-history/)
