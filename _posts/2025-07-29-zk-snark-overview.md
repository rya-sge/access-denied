---
layout: post
title: "Understanding zk-SNARK: A Deep Dive into Zero-Knowledge Proofs"
date:   2025-07-29
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: cryptography blockchain ZKP
tags: zeroknowledge zkp zk-snark
description: This article explains the cryptography behind zk-SNARKs and compares them to other zero-knowledge proofs like STARKs and Bulletproofs.
image: /assets/article/cryptographie/zero-knowledge-proof/zk-snark/zk-snark.drawio.png
isMath: true
isMermaid: true
---

zk-SNARK stands for **Zero-Knowledge Succinct Non-Interactive Argument of Knowledge**. 

They were introduced in a [2012 paper](https://dl.acm.org/doi/10.1145/2090236.2090263) co-authored by Nir Bitansky, Ran Canetti, Alessandro Chiesa, and Eran Tromer.

It is a cryptographic technique that allows one party, the prover, to prove to another party, the verifier, that they know a piece of information, such as a secret key, without revealing the information itself. 

Zero-knowledge proofs are widely used in blockchain technology to enhance privacy and/or scalability.

**Core properties:**

- **Zero-Knowledge**: No knowledge beyond the validity of the statement (validity of the claim) is revealed.
- **Succinct**: The proofs are very small and quick to verify.
- **Non-Interactive**: A single message from the prover is sufficient. The proof does not require back-and-forth communication between the prover and verifier after its generation.

[TOC]

## What you need to know first

The article assumes the following notions, which it uses without developing them.

- **Zero-knowledge proof vocabulary**: a *prover* convinces a *verifier* that a public *statement* is true, using a secret *witness*. A proof system is *complete* when an honest prover always convinces, *sound* when a false statement is rejected except with negligible probability, and *zero-knowledge* when the proof reveals nothing beyond validity; see [Main Concept Behind Zero-Knowledge Proof]({{site.url_complet}}/2024/06/17/zero-knowledge-proof-main-concepts/). The NARK and SNARK definitions below are phrased in these terms.
- **Finite fields**: the set $$\{0, \dots, p-1\}$$ with addition and multiplication modulo a prime $$p$$. Every wire of an arithmetic circuit carries a field element, so "computation" in this article means field arithmetic.
- **NP statements and witnesses**: a claim is in NP when a short witness lets anyone check it quickly. A SNARK proves that the prover knows a witness $$w$$ such that the circuit accepts the pair $$(x, w)$$, where $$x$$ is the public statement.
- **Asymptotic notation**: $$O(1)$$, $$O(\log n)$$ and *sublinear* describe how proof size and verification time grow with the circuit or witness size. The succinctness definitions and the comparison table rely on it.
- **Elliptic-curve groups and the discrete logarithm**: the points of an elliptic curve form a group in which recovering $$a$$ from $$aP$$ is believed hard for classical computers; see [Le Logarithme Discret sur courbe elliptique avec SageMath]({{site.url_complet}}/2021/07/30/logarithme-discret-courbe-elliptique/). Pairing-based SNARKs rest on this assumption, which Shor's algorithm breaks on a large quantum computer.
- **Polynomial commitments**: a scheme to commit to a polynomial and later prove its value at a chosen point without revealing the polynomial. PLONK is built on one, the KZG (Kate) commitment; see [KZG Polynomial Commitments]({{site.url_complet}}/2026/09/09/kzg-polynomial-commitments-glossary/).
- **Rollups**: a layer-2 design in which an off-chain operator executes a batch of transactions and posts the result to the layer-1 chain. In a zkRollup, the layer-1 chain checks a succinct proof that the batch was processed correctly.



![zk-SNARK pipeline: a computation is compiled into a circuit, then R1CS constraints, then a QAP, which the zk-SNARK algorithm turns into a proof]({{site.url_complet}}/assets/article/cryptographie/zero-knowledge-proof/zk-snark/zk-snark.drawio.png)

------



## History

ZK-SNARK is the result of several different innovation in the field of ZK, notably:

- Zero-knowledge interactive proof systems ("The Knowledge Complexity of Interactive Proof Systems", 1989)
- Non-interactive zero-knowledge (NIZK) proofs (NONINTERACTIVE ZERO-KNOWLEDGE (1991, pp. 1084–1118))
- reducing the size of the proof sent.
- make proofs constant size
- Quadratic Span program (QSP) and Quadratic Arithmetic Program (QAP) reductions, where an NP-statement is reduced to a statement about QSPs
- The Pinocchio protocol and Groth16

Zero-Knowledge interactive proof protocols were the starting point of zk-SNARKs. 

Reference and more details in this publication: [arxiv.org - A Review of zk-SNARKs](https://arxiv.org/pdf/2202.06877)

------

## Key Components of zk-SNARK

### Arithmetic circuits

zk-SNARKs work by transforming computations into arithmetic circuits. Each computation step becomes part of a mathematical representation.

A function `f(x)` is represented as a sequence of arithmetic operations (additions and multiplications). Each gate has constraints on its inputs and output.

An arithmetic circuit is:

- Direct acyclic graph (DAG) where 
  - internal nodes are labeled +,-, or x
  - Inputs are labeled 1,x1, ....,xn
- Defines an n-variate polynomial with an evaluation recipe
- Fix a finite Field 

$$
\begin{aligned}
F = \{0, \dots, p-1\} ~for~some~prime~p >2
\end{aligned}
$$


$$
\begin{aligned}
C: F^n \to F
\end{aligned}
$$
Example:

![Arithmetic circuit for x1(x1 + x2 + 1)/(x2 - 1): inputs x1, x2 and 1 feed an addition gate and a subtraction gate, whose outputs feed a final gate]({{site.url_complet}}/assets/article/cryptographie/zero-knowledge-proof/zk-snark/zk-snark-arithmetic-circuit.drawio.png)

Reference: [rdi.berkeley.edu - Lecture2-2023.pdf](https://rdi.berkeley.edu/zk-learning/assets/Lecture2-2023.pdf), page 18

#### Structured vs. unstructured circuits 

- An unstructured circuit: a circuit with arbitrary wires 
- A structured circuit

![Structured circuit: the input passes through a chain of identical steps M, like steps of a virtual machine, before reaching the output]({{site.url_complet}}/assets/article/cryptographie/zero-knowledge-proof/zk-snark/zk-snark-structured-circuit.drawio.png)

M is often called virtual Machine (VM) -- one step of a processor

Some SNARK techniques only apply to structured circuits

Reference: [rdi.berkeley.edu - Lecture2-2023.pdf](https://rdi.berkeley.edu/zk-learning/assets/Lecture2-2023.pdf), page 20

### NARK: Non-interactive ARgument of Knowledge (preprocessing)

A preprocessing NARK is a triple (S, P, V):

- S(C) -> public parameters (pp, vp) for prover and verifier
- P(PP, x, w) -> Proof π
- V(vp, x, π) -> accept or reject 

where

- x is a public statement in `Fn`

- w is a secret witness in `F^m`

![Preprocessing NARK: the prover takes pp, the public statement x and the secret witness w and sends a proof that C(x, w) = 0 to the verifier, who uses vp and x to accept or reject]({{site.url_complet}}/assets/article/cryptographie/zero-knowledge-proof/zk-snark/zk-snark-NARK.drawio.png)

Reference: [rdi.berkeley.edu - Lecture2-2023.pdf](https://rdi.berkeley.edu/zk-learning/assets/Lecture2-2023.pdf), page 21

### SNARK: a Succinct ARgument of Knowledge

#### Succinct

A succinct preprocessing NARK is a triple (S, P, V):

- S(C) -> public parameters (pp, vp) for prover and verifier
- P(PP, x, w) -> **short** Proof π

$$
\begin{aligned}
len(\pi) = sublinear(|w|)
\end{aligned}
$$



- V(vp, x, π) ->  fast to verify

$$
\begin{aligned}
time(V) = O_\lambda(|x|, sublinear(|C|))
\end{aligned}
$$

Example of a sublinear function:
$$
\begin{aligned}
f(n) = \sqrt{n}
\end{aligned}
$$

Reference: [rdi.berkeley.edu/zk-learning/assets/Lecture2-2023.pdf](https://rdi.berkeley.edu/zk-learning/assets/Lecture2-2023.pdf), page 24

#### Strongly succinct

A strongly succinct preprocessing NARK is a triple (S, P, V):

- S(C) -> public parameters (pp, vp) for prover and verifier
- P(PP, x, w) -> **short** Proof π

$$
\begin{aligned}
len(π) = log(|C|)
\end{aligned}
$$



- V(vp, x, π) ->  fast to verify

$$
\begin{aligned}
time(V) = O_\lambda(|x|, log(|C|))
\end{aligned}
$$



Reference: [rdi.berkeley.edu/zk-learning/assets/Lecture2-2023.pdf](https://rdi.berkeley.edu/zk-learning/assets/Lecture2-2023.pdf), page 25

### Types of preprocessing Setup (trusted setup)

The Trusted Setup is the step where the parameters are generated. These parameters are public and enable the creation of proofs, but their security depends on the assumption that the private "toxic waste" from the setup remains undisclosed. "As such, trusted setups are commonly run with many participants to render the possibility of this occurrence low enough."

Recall setup for circuit C: S(C) -> public parameters (Sp, Sv)

![Three types of setup ranked from worst to best: trusted setup per circuit, trusted but universal (updatable) setup split into S_init and S_index, and transparent setup with no secret data]({{site.url_complet}}/assets/article/cryptographie/zero-knowledge-proof/zk-snark/zk-snark-preprocessing-setup.png)

#### Trusted setup per circuit

S(C) uses data that must be kept secret.

If the trusted setup is compromised, the prover can prove false statements.



#### Trusted but universal (updatable) setup

- secrets in `S(C)` are independent of `C`

$$
\begin{aligned}
S = (S_{init}, S_{index})
\end{aligned}
$$

#### Transparent setup

S(C) does not use secret data (no trusted setup)

Reference: [rdi.berkeley.edu/zk-learning/assets/Lecture2-2023.pdf](https://rdi.berkeley.edu/zk-learning/assets/Lecture2-2023.pdf), page 28

### Snark and zk-snark difference

SNARK: a NARK (complete and knowledge sound) that is succinct 

zk-SNARK: a SNARK that is also zero knowledge

### Quadratic Arithmetic Programs (QAPs)

 These express the circuit's constraints, which must be satisfied to verify the proof.

A QAP encodes the correctness of the circuit into polynomial form. For a valid computation, the polynomials $$A(x)$$, $$B(x)$$, $$C(x)$$ and $$Z(x)$$ must satisfy:
$$
\begin{aligned}
A(x) \cdot B(x) - C(x) = h(x) \cdot Z(x)
\end{aligned}
$$
Where:

- $$A(x)$$, $$B(x)$$: Encoded left and right input polynomials.
- $$C(x)$$: Encoded output polynomial.
- $$Z(x)$$: Target polynomial (vanishing polynomial).
- $$h(x)$$: Quotient polynomial; it exists only if $$Z(x)$$ divides $$A(x) \cdot B(x) - C(x)$$, that is if every constraint is satisfied.

### Pairing-Based Cryptography

zk-SNARKs use elliptic curve pairings to create verifiable commitments. Given two cyclic groups G1  and G2, and a bilinear pairing e:G1×G2→GT :  we have:
$$
\begin{aligned}
e(aP, bQ) = e(P, Q)^{ab}
\end{aligned}
$$
This property is used to verify polynomial relationships without revealing the witness.

------

## Applications of zk-SNARKs

### Outsourcing computation

 zk-SNARKs can compress complex computations into verifiable proofs, reducing the load on verifiers in distributed systems.

Outsourcing computation: (no need for zero knowledge):

L1 chain quickly verifies the work of an off-chain service 

Examples: 

- Scalability: proof-based Rollups (zkRollup) off-chain service processes a batch of Tx; 
  - L1 chain verifies a succinct proof that Tx were processed correctly 

- Bridging blockchains: proof of consensus (zkBridge) enables transfer of assets from one chain to another

Reference: 

zk-learning - [zk-learning/assets/Lecture2-2023.pdf](https://rdi.berkeley.edu/zk-learning/assets/Lecture2-2023.pdf)

### Privacy

zk-SNARKs are prominently used in cryptocurrencies like Zcash, allowing users to hide transaction details while still ensuring their validity.

Some applications require zero knowledge (privacy): 

- Private Tx on a public blockchain: 
  - zk proof that a private Tx is valid (Tornado cash, Zcash, IronFish, Aleo) 
- Compliance: 
  - Proof that a private Tx is compliant with banking laws (Espresso) 
  - Proof that an exchange is solvent in zero-knowledge (Raposa)



other use in public blockchain: tornado cash, IronFish + Aleo (private Dapps)

#### ZCash - Halo2

With [Network Upgrade 5 (NU5)](https://z.cash/upgrade/nu5/) in May 2022, Zcash introduced the Orchard shielded payment protocol, which utilizes the [Halo 2](https://electriccoin.co/blog/technical-explainer-halo-on-zcash/) zero-knowledge proving system. 

Halo is a new zk-SNARK that’s finally capable of solving two outstanding issues in Zcash: 

- Removing the trusted setup while hitting performance targets
- Supporting a scalable architecture for private digital payments.

[Zcash](https://z.cash/) was the first widespread application of zk-SNARKs, applying the technology to create shielded transactions in which the sender, recipient, and amount are kept private. Shielded transactions in Zcash can be fully encrypted on the blockchain yet still be verified as valid under the network’s consensus rules by using zk-SNARKs. [zk-snarks-vs-zk-starks](https://chain.link/education-hub/zk-snarks-vs-zk-starks)

Reference: [Learn zcash - WHAT ARE ZK-SNARKS?](https://z.cash/learn/what-are-zk-snarks/)

#### Mina  - Pickles

Mina Protocol is a layer 1 zk-blockchain which uses a type of zk-SNARKs called [Pickles](https://minaprotocol.com/blog/meet-pickles-snark-enabling-smart-contracts-on-coda-protocol).

Pickles supports recursion: a proof can verify a previous proof, which itself verified an earlier one, and doing this doesn’t increase the size of the proof, no matter how many times we refer to the initial one. That recursion, or picture of a picture, is what allows Mina to stay small.

Reference: [Mina Protocol - What are zk-SNARKs?](https://minaprotocol.com/blog/what-are-zk-snarks), [Mina Protocol - A Guide to zk-SNARKs](https://minaprotocol.com/blog/a-guide-to-zk-snarks)

### Compliance & Identity Verification

Enables proving identity attributes (e.g., age or citizenship) without revealing detailed personal data.

## Who Use snark

--> To do 

### Aztec - Plonk

------

## Comparison with Other Zero-Knowledge Systems

The table compares zk-SNARKs with zk-STARKs and Bulletproofs on proof size, verification speed, setup, scalability and resistance to quantum attacks.

| **Feature**            | **zk-SNARK**                         | **zk-STARK**                      | **Bulletproofs**                  |
| ---------------------- | ------------------------------------ | --------------------------------- | --------------------------------- |
| **Proof Size**         | Very small O(1)                      | Larger than zk-SNARK<br />O(log²n) | Larger than zk-SNARK<br />O(logn) |
| **Verification Speed** | Extremely fast O(1)                  | Slower than zk-SNARK<br />O(log²n), polylogarithmic | Comparable<br />Slower O(n)       |
| **Trusted Setup**      | Required                             | Not required                      | Not required                      |
| **Scalability**        | High                                 | Very high                         | Moderate                          |
| **Quantum Resistance** | ❌<br />Vulnerable to quantum attacks | ✅Resistant                        | ⚠️Partially resistant              |

- **zk-STARK (Zero-Knowledge Scalable Transparent Arguments of Knowledge)** removes the need for a trusted setup and is quantum-resistant. However, zk-STARK proofs are larger and slower to verify.

- **Bulletproofs**, on the other hand, are non-interactive and efficient but lack succinctness for highly complex computations.

------

## Security of zk-SNARKs Against Quantum Computers

The security of zk-SNARKs relies on cryptographic primitives like elliptic curve pairings and discrete logarithms. These problems are computationally hard for classical computers but susceptible to attacks by quantum computers, particularly with Shor's algorithm. A sufficiently powerful quantum computer could compromise the integrity of zk-SNARK-based systems.

In contrast, zk-STARKs use hash-based cryptographic techniques, making them inherently resistant to quantum threats. 

As the development of quantum computers progresses, systems based on zk-SNARKs will need to transition to quantum-secure alternatives to maintain their security guarantees.



## Scheme

It exists several different proving schemes. Here a quick list:

| Scheme                                      | Curves                                   | Setup                   | Post-quantum |
| ------------------------------------------- | ---------------------------------------- | ----------------------- | ------------ |
| [G16](https://eprint.iacr.org/2016/260)     | ALTBN_128, BLS12_381                     | trusted per circuit     | no           |
| [GM17](https://eprint.iacr.org/2017/540)    | ALTBN_128, BLS12_381, BLS12_377, BW6_761 | No universal            | no           |
| [Marlin](https://eprint.iacr.org/2019/1047) | ALTBN_128, BLS12_381, BLS12_377, BW6_761 | universal trusted setup | no           |
| Bulletproofs                                |                                          | Transparent             | no           |
| STARK                                       |                                          | Transparent             | Yes          |

- In ZoKrates, all schemes (G16, GM17, Marlin) have a circuit-specific setup phase called `setup`. Bulletproofs and STARKs are transparent and have no such trusted phase. 
- Universal schemes also feature a preliminary, circuit-agnostic step called `universal-setup`. The advantage of universal schemes is that only the `universal-setup` step requires trust, so that it can be run a single time and reused trustlessly for many programs.

Reference: [zokrates.github.io - proving_schemes.html](https://zokrates.github.io/toolbox/proving_schemes.html), [Schemes](https://zokrates.github.io/toolbox/proving_schemes.html#schemes), [rdi.berkeley.edu/zk-learning/assets/Lecture2-2023.pdf](https://rdi.berkeley.edu/zk-learning/assets/Lecture2-2023.pdf), page 29

### Variant

**SNARKs**

- A general approach to constructing a trusted setup SNARK: [Succinct Non-Interactive Arguments via Linear Interactive Proofs](https://eprint.iacr.org/2012/718)
- [The Groth’16 SNARK](https://eprint.iacr.org/2016/260)
- The [Plonk](https://eprint.iacr.org/2019/953) preprocessing universal SNARK. See also [this writeup](https://vitalik.ca/general/2019/09/22/plonk.html).
- The [Marlin](https://eprint.iacr.org/2019/1047) preprocessing universal SNARK.
- The [Spartan SNARK](https://eprint.iacr.org/2019/550) using multilinear polynomials. So also [this improvement](https://eprint.iacr.org/2020/1275).
- [STARK](https://aszepieniec.github.io/stark-anatomy/): a post-quantum transparent proof system, a tutorial.
- https://drive.google.com/file/d/123zkBhJqti2rQeqKGobxYD3UPQwAD_46/view

### Plonk

> Universal and Updateable Trusted Setup

PLONK requires a **trusted setup** procedure. In a trusted setup, a set of initial parameters is generated, and the security of the scheme depends on keeping these parameters secret.

- PLONK's trusted setup is universal and updateable. This means that instead of needing a separate trusted setup for each program to be proven, there is one single trusted setup that can be used with any program (up to a certain maximum size defined during setup). 
- The trusted setup can involve multiple parties, and it remains secure as long as at least one of the participants is honest. 
- This multi-party procedure is sequential, allowing participants to be added over time, which increases the safety of the setup in practice.

PLONK relies on a single standardized component called a **polynomial commitment**. 

- Polynomial commitments are cryptographic tools that enable efficient verification of polynomial equations. 
- PLONK uses **Kate commitments**, which are based on trusted setups and elliptic curve pairings. However, the scheme is flexible, allowing alternative schemes like FRI or DARK to be used instead. 
- This means that different trade-offs between proof size and security assumptions can be achieved by swapping out the polynomial commitment scheme. 

Reference: [zkplabs - Introduce PLONK: Revolutionizing ZK-SNARK Technology for Efficiency and Privacy](https://zkplabs.network/blog/Introduce-PLONK-Revolutionizing-ZK-SNARK-Technology-for-Efficiency-and-Privacy)

------

## Library

See my article for more details: [Overview of Zero-Knowledge development framework](https://rya-sge.github.io/access-denied/2024/06/10/zero-knowledge-development-framework/)

| Library                                             | Maintainer   | Language | Description                                                  |
| --------------------------------------------------- | ------------ | -------- | ------------------------------------------------------------ |
| [zokrates](https://zokrates.github.io/)             |              | Rust     | ZoKrates is a toolbox for zkSNARKs on Ethereum. It helps you use verifiable computation in your DApp, from the specification of your program in a high level language to generating proofs of computation to verifying those proofs in Solidity. |
| [Gnark](https://github.com/ConsenSys/gnark)         | Consensys    | Go       | `gnark` is a fast [zk-SNARK](https://docs.gnark.consensys.io/Concepts/zkp) library that offers a [high-level API](https://docs.gnark.consensys.io/HowTo/write/circuit_api) to design [circuits](https://docs.gnark.consensys.io/Concepts/circuits). |
| [rapidsnark](https://github.com/iden3/rapidsnark)  | iden3        | C++      | Rapidsnark is a fast zkSNARK prover, that generates proofs for circuits created with circom and snarkjs. |
| [Nova](https://github.com/microsoft/Nova)           | Microsoft    | Rust     | Nova is a high-speed recursive SNARK , and a recursive SNARK enables producing proofs that prove statements about prior proofs). |
| [Plonky2](https://github.com/0xPolygonZero/plonky2) | Polygon Zero | Rust     | SNARK implementation based on techniques from PLONK and FRI. |

## Conclusion

A zk-SNARK lets a prover convince a verifier with one short message, and the article has shown which steps produce that proof and what each choice of setup costs:

- **From computation to polynomials.** The computation is written as an arithmetic circuit over a finite field, then encoded as a QAP, where a valid computation is exactly one for which $$A(x) \cdot B(x) - C(x)$$ is a multiple of the vanishing polynomial $$Z(x)$$. Pairings, with $$e(aP, bQ) = e(P, Q)^{ab}$$, check this relation on hidden values.
- **Succinctness has a precise meaning.** The proof is sublinear in the witness size and verification is sublinear in the circuit size; a strongly succinct scheme brings both down to logarithmic in the circuit size.
- **The setup decides whom one must trust.** With a setup per circuit (Groth16), whoever learns the setup's secret can prove false statements. A universal and updatable setup (PLONK, Marlin) runs one ceremony for every circuit up to a maximum size and stays secure if one participant is honest. A transparent setup (zk-STARK, Bulletproofs) uses no secret at all.
- **Not every application needs zero knowledge.** zkRollups and zkBridge use the proof only to outsource verification to the layer-1 chain, while Zcash (Orchard with Halo 2), Tornado Cash and Aleo use it to hide transaction data. Mina's Pickles shows that recursion keeps a chain's proof at a fixed size.
- **The comparison is a trade between size and assumptions.** zk-SNARK proofs are the smallest and fastest to verify, while zk-STARKs have larger proofs, need no trusted setup and rest on hash functions; Bulletproofs need no trusted setup either, but their verification time grows linearly.
- **Pairing-based SNARKs are exposed to quantum computers.** Their security rests on elliptic-curve discrete logarithms, which Shor's algorithm breaks, so systems built on them will have to move to a quantum-secure proof system such as a hash-based zk-STARK.

The diagram summarises these claims: the path from a computation to a proof, then the three kinds of setup with what each one costs, and the quantum exposure that separates pairing-based SNARKs from hash-based STARKs.

```mermaid
flowchart TD
    A["Computation"] --> B["Arithmetic circuit over a finite field"]
    B --> C["QAP: A·B − C = h·Z"]
    C --> D["Pairing check on hidden values"]
    D --> E["Short proof, one message"]
    E --> F{"Which setup?"}
    F --> G["Trusted per circuit: Groth16"]
    F --> H["Universal and updatable: PLONK, Marlin"]
    F --> I["Transparent: zk-STARK, Bulletproofs"]
    G --> G1["Leaked secret means false proofs"]
    H --> H1["One ceremony, one honest participant suffices"]
    I --> I1["No secret, larger proofs or linear verification"]
    G1 --> Q["Pairing-based: broken by Shor's algorithm"]
    H1 --> Q
    I --> R["zk-STARK: hash-based, quantum-resistant"]
```

![zk-SNARK pipeline: a computation is compiled into a circuit, then R1CS constraints, then a QAP, which the zk-SNARK algorithm turns into a proof]({{site.url_complet}}/assets/article/cryptographie/zero-knowledge-proof/zk-snark/zk-snark.drawio.png)

## Annex

### Key Terms

The table defines the terms the article uses, from the zero-knowledge vocabulary to the setup types and the proof systems it compares.

| Term | Definition |
|------|------------|
| **Prover** | The party that holds the secret witness and produces the proof. |
| **Verifier** | The party that checks the proof against the public statement and accepts or rejects it. |
| **Statement (public input)** | The public value $$x$$ about which the claim is made, known to both prover and verifier. |
| **Witness** | The secret input $$w$$ that makes the statement true; the proof shows the prover knows it without revealing it. |
| **Finite field** | The set $$\{0, \dots, p-1\}$$ for a prime $$p$$, with arithmetic modulo $$p$$; the values on which circuits operate. |
| **Arithmetic circuit** | A directed acyclic graph of addition and multiplication gates over a finite field, used to represent the computation being proven. |
| **Structured circuit** | A circuit made of the same step $$M$$ repeated, like one step of a virtual machine; some SNARK techniques only apply to this form. |
| **Preprocessing NARK** | A triple $$(S, P, V)$$: a setup $$S$$ that produces parameters from the circuit, a prover $$P$$ that outputs a proof, and a verifier $$V$$ that accepts or rejects. |
| **Succinct** | The proof is sublinear in the witness size and verification is sublinear in the circuit size; *strongly succinct* tightens both to logarithmic in the circuit size. |
| **Knowledge soundness** | The property that a prover who convinces the verifier must know a valid witness, which is stronger than the existence of one. |
| **zk-SNARK** | A SNARK that is also zero-knowledge: the proof is short, non-interactive, and reveals nothing beyond the validity of the statement. |
| **Trusted setup** | A setup that uses secret randomness ("toxic waste"); anyone who learns it can prove false statements, so it is usually run as a multi-party ceremony. |
| **Universal (updatable) setup** | A trusted setup whose secrets do not depend on the circuit, so one ceremony serves every circuit up to a maximum size and new participants can be added over time. |
| **Transparent setup** | A setup that uses no secret data, as in zk-STARKs and Bulletproofs. |
| **Quadratic Arithmetic Program (QAP)** | An encoding of the circuit's constraints as a polynomial identity that holds only for a valid computation. |
| **Vanishing polynomial** | The target polynomial $$Z(x)$$ of a QAP; the constraint polynomial is a multiple of it exactly when every constraint is satisfied. |
| **Bilinear pairing** | A map $$e: G_1 \times G_2 \to G_T$$ with $$e(aP, bQ) = e(P, Q)^{ab}$$, used to check polynomial relations on hidden values. |
| **Polynomial commitment** | A commitment to a polynomial that can later be opened at chosen points; PLONK uses KZG (Kate) commitments and can swap in FRI or DARK. |
| **zk-STARK** | A transparent proof system based on hash functions, believed resistant to quantum attacks, with larger proofs than zk-SNARKs. |
| **Recursive SNARK** | A SNARK that proves statements about earlier proofs, as in Mina's Pickles or Microsoft's Nova, so the final proof stays small. |

## Frequently Asked Questions

**Q: What does each letter of zk-SNARK guarantee?**

*Zero-knowledge*: the proof reveals nothing beyond the validity of the statement. *Succinct*: the proof is short and quick to verify, sublinear in the witness size for the proof and sublinear in the circuit size for verification. *Non-interactive*: the prover sends a single message, with no back-and-forth with the verifier. *Argument of knowledge*: a prover who convinces the verifier must know a valid witness, which is the knowledge soundness property.

**Q: What is the difference between a SNARK and a zk-SNARK, and when is the "zk" not needed?**

A SNARK is a NARK (complete and knowledge sound) whose proofs are succinct; a zk-SNARK is a SNARK that is also zero-knowledge. Outsourcing computation does not need the zero-knowledge part: in a zkRollup or a zkBridge, the layer-1 chain only needs to check that a batch was processed correctly or that a consensus was reached. Private transactions on a public blockchain, as in Zcash or Tornado Cash, need it.

**Q: In a QAP, why does the quotient polynomial $$h(x)$$ prove that the computation is correct?**

The vanishing polynomial $$Z(x)$$ is zero at every point that encodes a constraint of the circuit. The polynomial $$A(x) \cdot B(x) - C(x)$$ is also zero at all those points exactly when every constraint is satisfied, and in that case $$Z(x)$$ divides it. The quotient $$h(x)$$ then exists, and the identity $$A(x) \cdot B(x) - C(x) = h(x) \cdot Z(x)$$ holds. A prover with an invalid computation cannot produce such an $$h(x)$$.

**Q: What are the three kinds of setup, and which schemes use each?**

The article distinguishes three:

- **Trusted setup per circuit**: the setup $$S(C)$$ uses secret data, and anyone who learns it can prove false statements. Groth16 (G16) uses one.
- **Trusted but universal (updatable) setup**: the secret does not depend on the circuit, so one ceremony serves every circuit up to a maximum size, and it stays secure if at least one participant is honest. PLONK and Marlin use one.
- **Transparent setup**: $$S(C)$$ uses no secret data. zk-STARKs and Bulletproofs are transparent.

**Q: Why are zk-SNARKs considered vulnerable to quantum computers while zk-STARKs are not?**

Pairing-based zk-SNARKs rely on elliptic-curve pairings and on the hardness of the discrete logarithm, which Shor's algorithm solves on a large quantum computer. zk-STARKs are built from hash functions, for which no such attack is known, so they are considered quantum-resistant. The cost is a larger proof, $$O(\log^2 n)$$ in the comparison table instead of $$O(1)$$.

**Q: How can Mina keep its blockchain small if every block adds history?**

Mina uses Pickles, a recursive zk-SNARK: each new proof verifies the previous proof, which itself verified the one before it. Recursion does not increase the size of the proof, however many earlier proofs it covers, so a node checks one small proof instead of the whole history. Microsoft's Nova, listed in the libraries, is another recursive SNARK.

**Q: A project needs short proofs for an Ethereum contract but cannot organise a ceremony for every circuit. What does the article suggest?**

A universal and updatable setup, as in PLONK, fits that case: one ceremony is run once and reused for every circuit up to its maximum size, and the proofs stay those of a pairing-based SNARK.

If no trusted setup is acceptable at all, a transparent system (a zk-STARK or Bulletproofs) removes it, at the cost of larger proofs or slower verification. PLONK can also swap its KZG commitment for FRI or DARK, which changes the trade-off between proof size and security assumptions.

## Gaps

The points below are not settled by the sources the article cites, or rest on a source that should be checked before relying on them.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| The comparison table and the quantum section were drafted with ChatGPT (see References) and their complexity figures carry no source. | $$O(1)$$, $$O(\log^2 n)$$, $$O(\log n)$$ and $$O(n)$$ are the numbers a reader is most likely to reuse. | Check each cell against [Chainlink, "zk-SNARKs vs zk-STARKs"](https://chain.link/education-hub/zk-snarks-vs-zk-starks) and [A Review of zk-SNARKs](https://arxiv.org/pdf/2202.06877). |
| The comparison table rates Bulletproofs "partially resistant" to quantum attacks, while the scheme table rates them "no". The Bulletproofs paper settles what each word can mean: the proofs are only computationally binding under the discrete logarithm assumption, which a quantum adversary breaks, so such an adversary could prove a value outside the range; the commitments are perfectly hiding and the proofs perfect zero-knowledge, so committed values stay private even then (section 4.6). | For soundness the right answer is "no", as in the scheme table; "partially" holds only for privacy, which the comparison table does not say. | [Bünz et al., Bulletproofs, IEEE S&P 2018, ePrint 2017/1066](https://eprint.iacr.org/2017/1066) (accessed 2026-12-29), section 4.6, and the [Bulletproofs article on this site]({{site.url_complet}}/2024/08/13/bulletproof-zero-knowledge-proof/). |
| The comparison table's Bulletproofs verification cell says both "Comparable" and "Slower O(n)". The Bulletproofs paper states that proof generation and verification times are linear in the bit length $$n$$ of the range (abstract), so "Slower O(n)" is the sourced value and "Comparable" is not. | The cell contradicts itself. | [Bünz et al., Bulletproofs, IEEE S&P 2018, ePrint 2017/1066](https://eprint.iacr.org/2017/1066) (accessed 2026-12-29), abstract and section 6. |
| The scheme table gives GM17 the setup "No universal", and the text says ZoKrates gives G16, GM17 and Marlin a circuit-specific `setup`, while the same table calls Marlin universal. The ZoKrates page resolves this: its Universal column reads No for G16 and GM17 and Yes for Marlin, every scheme has a circuit-specific `setup`, and only universal schemes add a circuit-agnostic `universal-setup`, which is the only step that needs trust. Marlin's per-circuit `setup` therefore needs no new ceremony, while GM17's is a trusted setup per circuit. | Read alone, "No universal" and "circuit-specific setup" make Marlin look like it needs a ceremony per circuit. | [ZoKrates, Proving schemes](https://zokrates.github.io/toolbox/proving_schemes.html) (undated documentation page, accessed 2026-12-29). |
| The two founding papers of the History list (1989 and 1991) are named without authors or links. | A reader cannot find them from the article. | Take the full citations from [A Review of zk-SNARKs](https://arxiv.org/pdf/2202.06877). |
| The section "Who Use snark" is a placeholder ("To do") with an empty "Aztec - Plonk" subsection. | It is published as an unfinished section. | Write it or remove it; the PLONK paper is [eprint 2019/953](https://eprint.iacr.org/2019/953). |
| PLONK's ability to swap KZG for FRI or DARK is sourced only to a vendor blog post. | It is the basis of the trade-off described in the PLONK section and the FAQ. | Check it in the [PLONK paper](https://eprint.iacr.org/2019/953). |
| One entry of the Variant list is an unnamed Google Drive file. | A reader does not know what the document is before opening it, and the link may disappear. | Name the document or replace it with a public, stable source. |

## References

- Video
  - [ZK Whiteboard Sessions - Module One: What is a SNARK? by Dan Boneh](https://www.youtube.com/watch?v=h-94UhJLeck)
  - [Defi-learning / Berkeley RDI - Lecture 10.3: What is a zk-SNARK?](https://www.youtube.com/watch?v=gcKCW7CNu_M)

- [zk-learning - Introduction to Modern SNARKs](https://rdi.berkeley.edu/zk-learning/assets/Lecture2-2023.pdf)
- [Chainlink - Understanding the Difference Between zk-SNARKs and zk-STARKS](https://chain.link/education-hub/zk-snarks-vs-zk-starks)
- [arxiv.org/pdf/2202.06877 - A Review of zk-SNARKs](https://arxiv.org/pdf/2202.06877)
- ChatGPT with the input "Write me an article about zk Snark. Make also a comparison with other systems and its security again quantum computer"

### Further reading

- [zokrates - Introduction](https://zokrates.github.io/introduction.html)
- [crypto.stanford.edu - Some Recent SNARKs](https://crypto.stanford.edu/~saba/slides/Quals.pdf)

### Related articles

- [Zero Knowledge Proofs with Bulletproof]({{site.url_complet}}/2024/08/13/bulletproof-zero-knowledge-proof/)
- [Halo — Recursive Proof Composition without a Trusted Setup]({{site.url_complet}}/2026/06/19/halo-recursive-proofs/)
- [The GKR Protocol — Delegating Computation with Interactive Proofs]({{site.url_complet}}/2026/06/19/gkr-protocol/)
- [Zero-Knowledge Proof Systems — 15 Concepts and 15 Formulas to Read the Foundational Papers]({{site.url_complet}}/2026/07/28/zk-proof-systems-15-concepts-15-formulas/)
- [FRI and Proximity Proofs, Part 1 — Reed-Solomon Codes, IOPs of Proximity, Quotienting and Folding]({{site.url_complet}}/2026/09/11/fri-proximity-proofs-part-1-codes-iop-quotienting-folding/)
- [Poseidon Hash Function - Overview]({{site.url_complet}}/2025/05/27/poseidon-hash-function-overview/)
- [Zero-Knowledge Proof Hacks — A Documented Record of Exploits and Vulnerabilities (2023–2026)]({{site.url_complet}}/2026/06/19/zkp-hacks-history/)
- [Zero-Knowledge Proof Failures in Cross-Chain Bridges — Exploits, Vulnerabilities, and Bug Bounties]({{site.url_complet}}/2026/06/19/zkp-cross-chain-bridge-hacks/)
