---
layout: post
title: "Poseidon Hash Function - Overview"
date: 2025-05-27
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: cryptography ZKP
tags: poseidon hash 
description: The Poseidon hash function is a cryptographic hash function specifically designed for use in zero-knowledge proof systems like SNARKs and STARKs.
image: /assets/article/cryptographie/hash/poseidon/2025-05-27-poseidon-hash-function-overview-mindmap.png
isMath: true
isMermaid: true
---

The Poseidon hash function is a cryptographic hash function specifically designed for use in **zero-knowledge proof systems** like SNARKs and STARKs. Unlike general-purpose hashes like SHA-2 or SHA-3, Poseidon is optimized for **efficient arithmetic circuits**, particularly over finite fields, which makes it highly suitable for zk-SNARK-friendly applications.

The posidion hash function is defined in this paper [POSEIDON: A New Hash Function for Zero-Knowledge Proof Systems (Updated Version)](https://eprint.iacr.org/2019/458.pdf) with the following author:  Lorenzo Grassi, Dmitry Khovratovich, Christian Rechberger, Arnab Roy, and Markus Schofnegger.

There are several different version of the specification:

- First version: [Usenix -Poseidon: A New Hash Function for Zero-Knowledge Proof Systems](https://www.usenix.org/system/files/sec21-grassi.pdf) (2021)
- Updated version: [eprint - POSEIDON: A New Hash Function for Zero-Knowledge Proof Systems (Updated Version)](https://eprint.iacr.org/2019/458.pdf)
- [eprint - Poseidon2: A Faster Version of the Poseidon Hash Function](https://eprint.iacr.org/2023/323) (2023)

This article is mainly based on the update version.

[TOC]

## What you need to know first

Poseidon is a hash function built for proof systems, so the article relies on a few notions from zero-knowledge proofs and symmetric cryptography that it does not develop.

- **Arithmetic circuits and constraints**: a zk-SNARK or STARK proves a computation by expressing it as additions and multiplications over a finite field, and the prover's cost grows with the number of constraints (for example R1CS constraints). Poseidon is designed to need few of them, which is the point of the "ZK-friendliness" goal. See [Understanding zk-SNARK: A Deep Dive into Zero-Knowledge Proofs]({{site.url_complet}}/2025/07/29/zk-snark-overview/).
- **Prime field $$\mathbb{F}_p$$**: the integers modulo a prime $$p$$, where every non-zero element has an inverse. Poseidon's state, inputs and output are elements of this field, and the power map $$x \mapsto x^\alpha$$ is a permutation of $$\mathbb{F}_p$$ exactly when $$\gcd(\alpha, p-1) = 1$$, which is why the article states that condition for the S-box.
- **Sponge construction**: a mode that turns a fixed permutation into a hash function by keeping a state split into a *rate* part, where input chunks are absorbed and output is squeezed, and a hidden *capacity* part that carries the security. SHA-3 uses the same mode with the Keccak permutation; see [The SHA-3 Standard (FIPS 202)]({{site.url_complet}}/2026/08/24/sha3-standard-fips-202/).
- **Scalar field of a pairing-friendly curve**: proof systems built on curves such as BLS12-381 or BN254 do their arithmetic in the curve's scalar field, a prime field of about 255 or 254 bits. The article picks Poseidon's field and S-box exponent from that field.
- **Statistical and algebraic attacks**: statistical attacks, such as differential and linear cryptanalysis, follow how input differences or linear relations propagate through the rounds. Algebraic attacks, such as interpolation or Gröbner basis attacks, write the permutation as a system of polynomial equations and try to solve it. The HADES strategy uses full rounds against the first family and partial rounds to raise the polynomial degree against the second.
- **Pedersen hash**: an older hash used in circuits, built from elliptic-curve point multiplications, which the article uses as the baseline when it compares constraint counts. See [Pedersen Hash Function Overview]({{site.url_complet}}/2024/05/07/pedersen-hash-function/).

## Historic remark

The design of POSEIDON started in the fall of 2018. The design of POSEIDON was inspired by :

- The LowMC cipher with a partial S-box layer
- The block cipher SHARK with its inverse S-box and its MDS matrix as the linear layer, 
- MiMC with its algebraically simple approach of using the cube S-box. 

Apartial S-box layer has been immediately considered for most of the rounds in order to gain performance and safe constraints. The S-box was initially either the inverse or a power map (as the cube function), but the author later found out that the inverse function does not provide a sufficiently fast degree growth.

Reference: [official paper](https://eprint.iacr.org/2019/458.pdf), page 4

### Global overview

The Poseidon hash function takes a preimage of `t−1`  prime field Z*p* elements to a single field element. 

Poseidon operates on an internal state `state`of `t` field elements which, in the unoptimized algorithm, are transformed over *R* number of rounds of: 

- round constant addition
-  S-boxes, 
- and MDS matrix mixing. 

Once all rounds have been performed, Poseidon outputs the second element of the state.

A Poseidon hash function is instantiated by a parameter triple (*p*,*M*,*t*) which sets the prime field, the security level, and the size of Poseidon’s internal state buffer state.

 From (*p*,*M*,*t*) the remaining Poseidon parameters are computed (α*,*R**F*,*R**P,RoundConstants,M), i.e. the S-box exponent, the round numbers, the round constants, and the MDS matrix.

### Key Design Goals

- **ZK-friendliness**: Efficient inside arithmetic circuits (low R1CS/constraint cost).
- **Security**: Cryptographically strong against preimage, collision, and other standard attacks.
- **Flexibility**: Parameterizable for different field sizes, security levels, and performance needs.

------

## Structure of Poseidon

### Sponge construction

Poseidon is a **sponge construction**, composed of a **permutation-based design** with rounds that alternate between:

1. **Non-linear (S-box) layer**
2. **Linear layer (MDS matrix multiplication)**
3. **Addition of round constants**

![Sponge hash: message chunks m1 to m4 are added into the state before each call to the permutation P, then outputs h1 and h2 are read between further permutation calls]({{site.url_complet}}/assets/article/cryptographie/hash/poseidon/poseidon-sponge.png)



Depending on the use case, several Poseidon sponge instances exist,

- Depending on the use case (see Section 3 and Section 4 for more details), determine the capacity element value and the input padding if needed

- Split the obtained input into chunks of size `r`. 
- Apply the permutation POSEIDON π to the capacity element and the first chunk. 
- Until no more chunks are left, add them into the state and apply the permutation. 
- Output `o` output elements out of the rate part of the state. If needed, iterate the permutation more times.

Reference: [official paper](https://eprint.iacr.org/2019/458.pdf), page 5

### Permutation Function

The permutation is the core of Poseidon. It consists of:

- **Full rounds**: Each state element goes through a nonlinear transformation.
- **Partial rounds**: Only one element gets the nonlinear transformation to reduce computational cost.

#### The HADES Design Strategy for Hashing

![HADES permutation: Rf full rounds of round-constant addition, an S-box on every element and the matrix M, then RP partial rounds with a single S-box, then Rf full rounds again]({{site.url_complet}}/assets/article/cryptographie/hash/poseidon/poseidon-hash-hades.png)

Reference: [official paper](https://eprint.iacr.org/2019/458.pdf), page 6

| Terms | Description                                           |
| ----- | ----------------------------------------------------- |
| Rf    | Full Round                                            |
| Rp    | Partial Round                                         |
| M     | Matrix                                                |
| ARC   | addition of a round-key                               |
| S     | non-linear function <br />A substitution box or S-box |

Cryptographic permutations usually consist of an efficient round function which is applied sufficiently many times in order to make the permutation behave like a randomly drawn one.

 In general, the same round function is used throughout the permutation, in order to destroy all of its possible symmetries and structural properties.

In HADES we consider different round functions within the same construction. 

More precisely, we mix rounds with full `S-box layers` and rounds with `partial S-box layers`. 

The motivation to have different types of rounds is that:

- **Full S-box** layers are expensive in software and ZK proof systems but are a good protection against statistical attacks
- **Partial layers** are relatively cheap but are, in some cases, similarly good as full ones against algebraic attacks. 

The HADES design strategy consists of `Rf`full rounds in the beginning, in which S-boxes are applied to the full state. 

After these rounds, RP rounds in the middle contain only a single S-box in each round, and the rest of the state goes through the nonlinear layer unchanged: identity functions replace the missing S-boxes. 

Finally, `Rf` rounds at the end are applied by again using S-boxes for the full state. 

##### Statistical attacks 

The idea of this approach is to provide arguments for the security against statistical attacks using the RF = 2Rf rounds with full S-box layers in the beginning and in the end together with the wide trail strategy, which is also used in, e.g., the AES. 

#####  Algebraic attacks

On the other hand, the `RP` rounds with partial S-box layers are a more efficient way to increase the degree of the overall function, and are mainly used for arguments against algebraic attacks.

### Parameterization

A Poseidon hash function is instantiated by a parameter triple (*p*,*M*,*t*) which sets the prime field, the security level, and the size of Poseidon’s internal state buffer state.

 From (*p*,*M*,*t*) the remaining Poseidon parameters are computed (α*,*R**F*,*R**P,RoundConstants,M), i.e. the S-box exponent, the round numbers, the round constants, and the MDS matrix.

Poseidon allows tuning the following parameters:

- State size:
  $$
  \begin{aligned}
  t∈Z^+
  \end{aligned}
  $$

*t* is a number of S-box routines in one round. It also specifies an input dimension: hash function supports up to *t* input numbers.

- Number of full rounds:
  $$
  \begin{aligned}
  Rf∈Z^+
  \end{aligned}
  $$
  (*t* S-box routines)

- Number of partial rounds:
  $$
  \begin{aligned}
  Rp∈Z^+
  \end{aligned}
  $$
  (single S-box routine)

- S-box exponent:
  $$
  \begin{aligned}
  α∈{3,5,7,…}
  \end{aligned}
  $$

- Finite field:

  Fp, where p is primee

Reference: [spec.filecoin.io - crypto.poseidon.mds-matrix](https://spec.filecoin.io/#section-algorithms.crypto.poseidon.mds-matrix), [docs.rs/poseidon-parameters/ - struct.PoseidonParameters.html](https://docs.rs/poseidon-parameters/latest/poseidon_parameters/v2/struct.PoseidonParameters.html)



------

### Core Components

#### S-box Layer (Non-linear)

The S-box is defined as:
$$
\begin{aligned}
S:Zp → Zp
\end{aligned}
$$

$$
\begin{aligned}
S(x) ↦ x^α
\end{aligned}
$$




where α ≥ 3 is the smallest positive integer that satisfies 
$$
\begin{aligned}
gcd(α, p − 1) = 1
\end{aligned}
$$


α∈Z+

In general, the S-BOX used is the following:


$$
\begin{aligned}
x↦x^5
\end{aligned}
$$




This S-Box is suitable for the most popular prime fields in ZK applications,concretely the prime subfields of the scalar field of the BLS12-381 and BN254 or Ed25519.

This step provides the round's **non-linearity**.

------

#### MDS Matrix (Linear Mixing)

A Maximum Distance Separable (MDS) matrix is used to mix the state elements linearly. If:
$$
\begin{aligned}
M=MDS ~matrix
\end{aligned}
$$
$$
\begin{aligned}
s=state~ vector
\end{aligned}
$$



Then the mixing is performed as:
$$
\begin{aligned}
s_{new}=M⋅s
\end{aligned}
$$


This ensures **diffusion**, so a change in one input affects all outputs.

##### Avoiding Insecure Matrices

According to the [official paper](https://eprint.iacr.org/2019/458.pdf), page 6:  not every MDS matrix provides the same level of security. . In particular, the matrix M must prevent the possibility to set up:

- invariant (or iterative) subspace trails (or equivalently, truncated differentials) with  prob. 1 with inactive S-boxes over more than t − 1 rounds8 (more details are given in the following)
- invariant (or iterative) subspace trails with prob. 1 and with active S-boxes for any number of rounds.

------

#### Round Constants

Each round adds precomputed constants to break symmetry and resist attacks:
$$
\begin{aligned}
s_{new}=s+c
\end{aligned}
$$
Where `c` is a vector of constants for that round.

------



------

## Applications

### Use case

- Zero-Knowledge Proof Systems (SNARKs, STARKs)
- Merkle trees in zkApps
- Commitments in blockchain smart contracts

The paper suggests POSEIDON for all applications of zero-knowledgefriendly hashing, concretely: 

#### Commitments

Using POSEIDON for **commitments** in various protocols, where the knowledge of the committed value is proven in zero knowledge
- For this the paper suggests a singlecall permutation-based hashing with POSEIDON-128 and widths from 2 to 5 field elements. 
- The advantage over the Pedersen hash, for example, is that POSEIDON is faster and can also be used in signature schemes which allows for a smaller code footprint. 

#### Hashing multi-element

Hashing multi-element objects with certain fields encoded as field elements, so that statements about these fields are proven in zero knowledge: 
- The paper suggests variable length sponge-based hashing with POSEIDON-128 or POSEIDON-80 with width 5 (and rate 4). 

#### Merkle trees

Using POSEIDON in **Merkle trees** to enable zeroknowledge proofs of knowledge of a leaf in the tree with optional statements about the leaf content
- The paper recommends Merkle trees of arity 4 (i.e., width 5) with POSEIDON-128 as the most performant, but trees of more conventional arities can be used as well. 

#### Verifiable encryption within IES 

Verifiable encryption with POSEIDON within Integrated Encryption Scheme : Put POSEIDON inside the DuplexSponge authenticated encryption framework and initialize it with a session key based on the recipient’s public key. Then one can prove that the recipient can decrypt the ciphertext into a plaintext with certain properties.

### Protocols

 There exist several third-party protocols that already use POSEIDON in these use cases: 

- [Filecoin](https://github.com/lurk-lab/neptune) employs POSEIDON for Merkle tree proofs with different arities and for two-value commitments.
- [Dusk Network](https://github.com/dusk-network/Poseidon252) uses POSEIDON to build a Zcash-like protocol for securities trading. It also uses POSEIDON for encryption as described above. 
- Not yet implemented, but there is a draft EIP ([EIP-5988](https://eips.ethereum.org/EIPS/eip-5988)) to add a precompiled contract which implements Poseidon in the EVM. See also [www.poseidon-initiative.info](https://www.poseidon-initiative.info)

## Select the right use Poseidon

### Poseidon in Your Application

In order to determine the right version of Poseidon for your scenario, you need to know the following:

- The *field* F, over which the arithmetic statements that use Poseidon are defined. It is often determined by the ZK proof system.  Most likely, it is the scalar field of an elliptic curve, that is a prime field whose size is the order of a prime-order subgroup of the curve's group of points, where the curve is BLS12-381, BN254, or Ed25519.  

Poseidon maps sequences of `F` elements to a fixed length sequence of `F`elements.

- You hash messages of *arbitrary* length or *fixed* length, as in a Merkle tree, where almost always 2 elements are hashed.
- The *security level*  M against collision and preimage attacks (most  likely, 128 bits).

With this information, you determine the *width w,* measured in the number of F elements, of Poseidon permutation as follows:

- Reserve `c` elements for capacity so that c elements of F contain 2M or more bits.

- If messages have fixed length `l` which is reasonably small (10 or less), then set 
  $$
  w = c+l.
  $$
  

Then you figure out which S-box is compatible with the curve.  For the curves BLS12-381, BN254, or Ed25519 the S-box `x^5` is optimal.

Reference: [poseidon-hash.info](https://www.poseidon-hash.info)

## Difference with pedersen hash

According to the paper,  POSEIDON uses up to 8x fewer constraints per message bit than Pedersen Hash.

------

### Security

Poseidon provides strong resistance to:

- **Collision attacks**
- **Preimage and second preimage attacks**
- **Differential and linear cryptanalysis**
- **Algebraic and Gröbner basis attacks**

### Arkwork Poseidon Sponge

Fuzzzing Labs found two impactful bugs in the **ArkWorks** library’s implementation of the Poseidon Sponge construction.

Poseidon is based on the sponge construction. It means that there is a `squeeze`operations.

When the function **`squeeze()` `0`** elements, the right result is that nothing is happening, *i.e.* there is no `permutation` (the internal `state` of the sponge remains intact) and no element is output.

But in their implementation, calling `squeeze`, named `squeeze_native_field_elements` in the code, on `0` right after an `absorb` results in a `permutation` on the internal `state` instead of doing nothing.

Reference: [fuzzinglabs - POSEIDON SPONGE BUGS IN ARKWORKS - Avoiding Cryptographic Failures in Hashing](https://fuzzinglabs.com/poseidon-sponge-bugs-arkworks-cryptography-zkp/)

### Iden3 vulnerability

Date: 01/2025

According to [MariusVanDerWijden](https://x.com/vdWijden), a hash collision was present in the [GO poseidon](https://github.com/iden3/go-iden3-crypto) implementation by iden3.

A padding was incorrectly applied in their scheme: the input will be padded to the next 32 bytes with 0's instead of the industry standard of a 1 followed by 0's. This leads to the following hash collisions:

![Bug report screenshot: hashing FFASDF and FFASDF followed by zeros with the iden3-based polycli poseidon command prints the same digest]({{site.url_complet}}/assets/article/cryptographie/hash/poseidon/poseidon-hash-collision.png)

Reference: [MariusVanDerWijden - X](https://x.com/vdWijden/status/1877046148386451732)

This vulnerability only applies to variable size poseidon hashing, which is not common because circuits in zk they use to be fixed sized by design. 

All the circomlib is designed with this in mind and assume this fixed size. It’s true that same projects may use this library incorrectly and may hash variable sized data without adding any padding protocol. If so, projects will needs to be corrected. 

Reference: [Jordi Baylina - baylina.eth](https://x.com/jbaylina/status/1877418809595732297)

### Security levels

According to [filecoin documentation](https://spec.filecoin.io/#section-algorithms.crypto.poseidon.poseidon-specific-symbols), for a given Matrix `M`, Poseidon allows for 80, 128, and 256-bit security levels.

## Implementation

### Starknet

Poseidon is a family of hash functions designed to be very efficient as algebraic circuits. As such, they can be very useful in ZK-proving systems such as STARKs.

Starknet’s version of the Poseidon hash function is based on a three-element state Hades permutation and defined of up to 2 elements by:
$$
\begin{aligned}
poseidon(x):= [hades\_permutation(x,0,1)]_0
\end{aligned}
$$

$$
\begin{aligned}
poseidon(x,y) := [hades\_permutation(x,y,2)]_0
\end{aligned}
$$


Where [⋅]_j denotes taking the j'th coordinate of a tuple.



#### Array hashing

Let hades:
$$
\begin{aligned}
F{^3_P}-> F{^3_P}
\end{aligned}
$$
 denote the Hades permutation with Starknet’s parameters, then given an array `a1,......an`of n field elements.

We define poseidon (a1,...., an) to be the first coordinate of H(a1,...,an;0,0,0) were:



![Recursive definition of Starknet array hashing: H absorbs two elements per Hades call, and pads with 1 when one or zero elements remain]({{site.url_complet}}/assets/article/cryptographie/hash/poseidon/starknet-poseidon.png)



#### Code

```rust
func poseidon_hash_many{poseidon_ptr: PoseidonBuiltin*}(n: felt, elements: felt*) -> (res: felt) {
    // Apply the sponge construction to digest many elements.
    // To distinguish between the use cases the capacity element is initialized to 0.
    // To distinguish between different input sizes always pad with 1 and possibly with another 0 to
    // complete to an even sized input.
    let state = PoseidonBuiltinState(s0=0, s1=0, s2=0);
    _poseidon_hash_many_inner(state, n, elements);
    let res = poseidon_ptr.output.s0;
    let poseidon_ptr = poseidon_ptr + PoseidonBuiltin.SIZE;
    return (res=res);
}

```

Reference: [starkware-libs/cairo-lang/blob/12ca9e91bbdc8a423c63280949c7e34382792067/src/starkware/cairo/common/builtin_poseidon/poseidon.cairo#L28]( https://github.com/starkware-libs/cairo-lang/blob/12ca9e91bbdc8a423c63280949c7e34382792067/src/starkware/cairo/common/builtin_poseidon/poseidon.cairo#L28), [Starknet - cryptography/](https://docs.starknet.io/architecture-and-concepts/cryptography/)

### Filecoin Neptune

Neptune is a Rust implementation of the [Poseidon hash function](https://www.poseidon-hash.info/) tuned for [Filecoin](https://filecoin.io/).

- Neptune was initially specialized to the [BLS12-381 curve](https://electriccoin.co/blog/new-snark-curve/). 

- Filecoin's Poseidon specification is published in the Filecoin specification document [here](https://spec.filecoin.io/#section-algorithms.crypto.poseidon). 
- [github.com - urk-lab/neptune](https://github.com/lurk-lab/neptune)

## Conclusion

The sections above lead to the following points about Poseidon and its use:

- **Construction.** Poseidon is a sponge over a prime field $$\mathbb{F}_p$$: input chunks of `r` elements are added into the state, the permutation is applied after each chunk, and the output is read from the rate part of the state.
- **Permutation.** Each round adds round constants, applies the S-box $$x \mapsto x^\alpha$$ and mixes the state with an MDS matrix. The HADES strategy places `Rf` full rounds at the start and at the end, which carry the argument against statistical attacks, and `RP` partial rounds with a single S-box in the middle, which raise the degree at a lower cost against algebraic attacks.
- **Parameters.** A Poseidon instance is fixed by the triple $$(p, M, t)$$, from which the S-box exponent, the round numbers, the round constants and the MDS matrix are derived. On the scalar fields of BLS12-381, BN254 and Ed25519 the S-box is $$x^5$$, and the MDS matrix must be chosen so that it does not allow invariant subspace trails.
- **Choosing an instance.** The capacity takes enough elements to hold $$2M$$ bits or more, and for short fixed-length messages the width is $$w = c + l$$. The paper recommends Merkle trees of arity 4 (width 5) with POSEIDON-128.
- **Cost.** According to the paper, Poseidon uses up to 8x fewer constraints per message bit than the Pedersen hash. Filecoin, Dusk Network and Starknet use it, and the draft EIP-5988 proposes it as an EVM precompile.
- **Implementations.** The design's security does not cover the code around the permutation. The arkworks sponge applied a permutation on `squeeze(0)`, and the iden3 Go library padded variable-length input with zeros, which gave two inputs the same hash.

The diagram summarises how the parameters are chosen, what the permutation is made of, and where the implementation checks sit.

```mermaid
flowchart TD
    A["Proof system fixes the field p<br/>(scalar field of BLS12-381, BN254)"] --> B["S-box x^5<br/>gcd(alpha, p-1) = 1"]
    S["Security level M"] --> C["Capacity c: 2M bits or more"]
    L["Fixed message length l"] --> W["Width t = c + l"]
    C --> W
    B --> P["Triple (p, M, t) gives alpha, RF, RP,<br/>round constants, MDS matrix"]
    W --> P
    P --> H["HADES permutation"]
    H --> F["Rf full rounds at start and end:<br/>statistical attacks"]
    H --> R["RP partial rounds, one S-box:<br/>algebraic attacks"]
    F --> SP["Sponge: absorb r elements, squeeze output"]
    R --> SP
    SP --> G["Up to 8x fewer constraints per bit than Pedersen"]
    SP --> X["Implementation checks:<br/>padding (iden3), squeeze(0) (arkworks)"]
```

![Mindmap of the Poseidon hash function covering its purpose, the sponge and HADES structure, round components, parameters, applications, implementations and implementation bugs]({{site.url_complet}}/assets/article/cryptographie/hash/poseidon/2025-05-27-poseidon-hash-function-overview-mindmap.png)

## Annex

### Key Terms

The table defines the terms the article relies on, from the proof-system background to the parts of the Poseidon permutation.

| Term | Definition |
|------|------------|
| **Zero-knowledge proof system** | A protocol (SNARK, STARK) in which a prover convinces a verifier that a statement is true without revealing the secret inputs; Poseidon is designed to be hashed cheaply inside such proofs. |
| **Arithmetic circuit** | The representation of a computation as additions and multiplications over a finite field that a proof system works on; its size drives the proving cost. |
| **R1CS constraint** | A rank-1 constraint, the unit in which many SNARKs count circuit cost; Poseidon aims at a low number of constraints per hashed element. |
| **Prime field $$\mathbb{F}_p$$** | The integers modulo a prime $$p$$; Poseidon's state, inputs and outputs are elements of this field. |
| **Sponge construction** | A hash mode that absorbs input chunks into a state, applies a permutation after each chunk, and then squeezes output elements from the state. |
| **Rate and capacity** | The two parts of the sponge state: the rate `r` receives the input and produces the output, while the capacity `c` is never exposed and sets the security level. |
| **Width `t`** | The number of field elements in Poseidon's internal state, equal to rate plus capacity. |
| **Permutation** | The fixed invertible function that the sponge applies to its state; in Poseidon it is a sequence of rounds following the HADES strategy. |
| **S-box** | The non-linear layer of a round; in Poseidon it is the power map $$x \mapsto x^\alpha$$, with $$\alpha = 5$$ for the common ZK fields. |
| **Full round** | A round in which the S-box is applied to every element of the state; $$R_F$$ such rounds are split between the start and the end of the permutation. |
| **Partial round** | A round in which the S-box is applied to a single state element and the others pass through unchanged, which lowers the cost of the $$R_P$$ middle rounds. |
| **HADES design strategy** | The structure that places full rounds at the beginning and the end and partial rounds in the middle, to resist statistical and algebraic attacks at a lower cost. |
| **MDS matrix** | A Maximum Distance Separable matrix that linearly mixes the state in each round so that a change in one element affects all of them. |
| **Round constants (ARC)** | Precomputed field elements added to the state in each round to break symmetries between rounds. |
| **Statistical attack** | Cryptanalysis such as differential or linear attacks that tracks how differences or relations propagate through the rounds; countered by the full rounds. |
| **Algebraic attack** | Cryptanalysis that models the permutation as polynomial equations, for example with Gröbner bases; countered by raising the degree through the partial rounds. |
| **Merkle tree arity** | The number of children per node of a Merkle tree; the paper recommends arity 4, which uses a Poseidon width of 5. |
| **Pedersen hash** | An elliptic-curve based hash used in circuits, which Poseidon outperforms with up to 8x fewer constraints per message bit according to the paper. |

## Frequently Asked Questions

**Q: Why is Poseidon preferred to SHA-256 or SHA-3 inside a zero-knowledge circuit?**

A proof system expresses a computation as additions and multiplications over a prime field, and the prover's cost grows with the number of constraints. SHA-2 and SHA-3 are general-purpose hashes, while Poseidon's state, S-box and matrix operate directly on field elements, so that hashing needs few constraints. The paper reports up to 8x fewer constraints per message bit than the Pedersen hash, the earlier circuit-oriented baseline.

**Q: What is the difference between a full round and a partial round?**

In a full round the S-box $$x \mapsto x^\alpha$$ is applied to every element of the state. In a partial round it is applied to a single element and the other elements pass through unchanged. Both kinds of round still add the round constants and multiply the state by the MDS matrix.

**Q: Why does HADES put the full rounds at both ends and the partial rounds in the middle?**

The two kinds of round answer two families of attacks:

- The `Rf` full rounds at the start and `Rf` at the end, together with the wide trail strategy also used in AES, give the argument against statistical attacks such as differential and linear cryptanalysis.
- The `RP` partial rounds raise the degree of the overall function at a lower cost, which is what the argument against algebraic attacks (interpolation, Gröbner bases) relies on.

Full rounds are expensive in a circuit, so using them only where the statistical argument needs them keeps the total constraint count low.

**Q: Why is the S-box $$x^5$$ for BLS12-381 and BN254, and not $$x^3$$?**

The power map $$x \mapsto x^\alpha$$ is only a permutation of $$\mathbb{F}_p$$ when $$\gcd(\alpha, p-1) = 1$$, and section 2.3 of the updated paper takes the smallest $$\alpha \geq 3$$ that satisfies this condition:

- $$\alpha = 3$$ when $$p \not\equiv 1 \pmod 3$$;
- $$\alpha = 5$$ when $$p \equiv 1 \pmod 3$$ and $$p \not\equiv 1 \pmod 5$$.

The scalar fields of BLS12-381, BN254 and Ed25519 all have $$p \equiv 1 \pmod 3$$. This can be checked from their published group orders: [EIP-197](https://eips.ethereum.org/EIPS/eip-197) for BN254, [draft-irtf-cfrg-pairing-friendly-curves-16](https://datatracker.ietf.org/doc/draft-irtf-cfrg-pairing-friendly-curves/) for BLS12-381 and [RFC 8032](https://www.rfc-editor.org/rfc/rfc8032) for Ed25519. On these fields $$\gcd(3, p-1) = 3$$, so $$x^3$$ is not a permutation, while $$\gcd(5, p-1) = 1$$.

**Q: An application hashes two field elements per Merkle tree node at 128-bit security. How is the Poseidon width chosen?**

Following the poseidon-hash.info procedure, the capacity $$c$$ is the number of field elements needed to hold $$2M = 256$$ bits or more. For a fixed message length $$l = 2$$, the width is then $$w = c + 2$$. The paper also notes that arity-4 trees (width 5) with POSEIDON-128 are the most performant choice when the tree design is free.

**Q: The iden3 and arkworks issues did not break the Poseidon permutation. What did they break?**

Both were in the code around the permutation:

- In iden3's Go implementation, variable-length input was padded with zeros instead of a 1 followed by zeros, so an input and the same input with trailing zeros gave the same hash.
- In arkworks, calling `squeeze` on zero elements right after an `absorb` applied a permutation to the state, where it should have changed nothing.

The lesson for an integrator is to check the padding rule and the edge cases of the sponge API, since the cryptanalysis of the permutation says nothing about them.

## Gaps

The following points are not settled by the article or its sources, and are worth checking before relying on it.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The global overview says Poseidon outputs the second element of the state, while the Starknet definition takes the first coordinate, and no source is cited for the "second element" rule. | A reader implementing from the overview can pick the wrong output element for a given specification. | The output convention in the [Filecoin Poseidon specification](https://spec.filecoin.io/#section-algorithms.crypto.poseidon) and in [eprint 2019/458](https://eprint.iacr.org/2019/458.pdf). |
| The Security section lists resistance to collision, preimage, differential, linear and Gröbner basis attacks without citing an analysis. | The References list two cryptanalysis sources whose findings the article does not summarise, so the claim reads as stronger than any cited source states. | [Zellic, Algebraic Attacks on ZK-Friendly Hash Functions](https://www.zellic.io/blog/algebraic-attacks-on-zk-hash-functions/) and [Mind the Middle Layer: The HADES Design Strategy Revisited](https://dl.acm.org/doi/10.1007/978-3-030-77886-6_2), both listed in References but not summarised. |
| Poseidon2 is listed as a specification version but its changes are not described. | Newer systems may use Poseidon2, whose round structure differs from what this article describes. | [Poseidon2: A Faster Version of the Poseidon Hash Function, eprint 2023/323](https://eprint.iacr.org/2023/323). |
| The "up to 8x fewer constraints per message bit" figure is given without the instance, field and Pedersen variant it was measured on. | The ratio depends on the width, the field and the proof system, so it cannot be reused as a general factor. | The constraint-count comparison in [eprint 2019/458](https://eprint.iacr.org/2019/458.pdf). |
| The arkworks write-up reports two bugs, and the article describes only the `squeeze(0)` one. | The second bug may also affect integrators of the arkworks sponge. | [FuzzingLabs, Poseidon sponge bugs in arkworks](https://fuzzinglabs.com/poseidon-sponge-bugs-arkworks-cryptography-zkp/). |
| The iden3 entry is dated 01/2025, while the screenshot of the report shows December 9, 2024, and no fix or advisory is cited. | The date of disclosure and whether the library changed its padding are needed to tell whether a given version is affected. | The [go-iden3-crypto repository](https://github.com/iden3/go-iden3-crypto) history and the [X post by Marius van der Wijden](https://x.com/vdWijden/status/1877046148386451732). |
| EIP-5988 is described as a draft that is not yet implemented, with no date for that status. | The status of an EIP changes, and the statement may be out of date. | [EIP-5988](https://eips.ethereum.org/EIPS/eip-5988). |
| The 80, 128 and 256-bit security levels come from the Filecoin documentation, not from the paper. | Other implementations may support a different set of levels or parameters. | [Filecoin specification, Poseidon symbols](https://spec.filecoin.io/#section-algorithms.crypto.poseidon.poseidon-specific-symbols) against the parameter tables of [eprint 2019/458](https://eprint.iacr.org/2019/458.pdf). |
| The S-box condition is now sourced: section 2.3 of [eprint 2019/458](https://eprint.iacr.org/2019/458.pdf) gives the rule for $$\alpha$$, and the same paper gives the 254-bit BN254 prime. The 255-bit size of the BLS12-381 scalar field and the divisibility of $$p-1$$ by 3 on the three fields were computed for this review from the group orders in [EIP-197](https://eips.ethereum.org/EIPS/eip-197) (2017-02-06, accessed 2026-12-29), [draft-irtf-cfrg-pairing-friendly-curves-16](https://datatracker.ietf.org/doc/draft-irtf-cfrg-pairing-friendly-curves/) (2026-11-16, accessed 2026-12-29) and [RFC 8032](https://www.rfc-editor.org/rfc/rfc8032) (January 2017, accessed 2026-12-29), and are not stated as such in a cited source. | A reader using another field must redo the check, since a field with $$p \not\equiv 1 \pmod 3$$ takes $$x^3$$ and one with $$p \equiv 1 \pmod 5$$ as well cannot take $$x^5$$. | Compute $$\gcd(\alpha, p-1)$$ for the target field before picking an instance, as the paper's parameter scripts do. |

## References

- Specification: 
  - First version: [Usenix -Poseidon: A New Hash Function for Zero-Knowledge Proof Systems](https://www.usenix.org/system/files/sec21-grassi.pdf) (2021)
  - Updated version: [eprint - POSEIDON: A New Hash Function for Zero-Knowledge Proof Systems (Updated Version)](https://eprint.iacr.org/2019/458.pdf)
  - [eprint - Poseidon2: A Faster Version of the Poseidon Hash Function](https://eprint.iacr.org/2023/323) (2023)
-  [poseidon-hash.info](https://www.poseidon-hash.info)
- [autoparallel - poseidon](https://autoparallel.github.io/poseidon/index.html)
- Poseidon - plonk: [https://drive.google.com/file/d/1bZZvKMQHaZGA4L9eZhupQLyGINkkFG_b/view](https://drive.google.com/file/d/1bZZvKMQHaZGA4L9eZhupQLyGINkkFG_b/view)
- [Mind the Middle Layer: The HADES Design Strategy Revisited](https://dl.acm.org/doi/10.1007/978-3-030-77886-6_2)
- [Zellic - Algebraic Attacks on ZK-Friendly Hash Functions](https://www.zellic.io/blog/algebraic-attacks-on-zk-hash-functions/)
- [fuzzinglabs - POSEIDON SPONGE BUGS IN ARKWORKS - Avoiding Cryptographic Failures in Hashing](https://fuzzinglabs.com/poseidon-sponge-bugs-arkworks-cryptography-zkp/)
- [docs.zkbob - The Poseidon Hash](https://docs.zkbob.com/implementation/untitled/the-poseidon-hash)
- [docs.polygon.technology - poseidon-sm/#execution-of-poseidon-actions](https://docs.polygon.technology/zkEVM/architecture/zkprover/hashing-state-machines/poseidon-sm/#execution-of-poseidon-actions)
- Chatgpt with the following input "Write me a technical article about poseidon hash function. Write a mindmap-plantuml diagram(startuml) to explain this. And another diagram (plantuml) to explain the flow"

### Related articles

- [Pedersen Hash Function Overview]({{site.url_complet}}/2024/05/07/pedersen-hash-function/)
- [RAILGUN: Privacy Infrastructure for DeFi]({{site.url_complet}}/2025/10/28/railgun-overview/)
- [Understanding zk-SNARK: A Deep Dive into Zero-Knowledge Proofs]({{site.url_complet}}/2025/07/29/zk-snark-overview/)
- [The SHA-3 Standard (FIPS 202) — A Second Family of Hash Functions]({{site.url_complet}}/2026/08/24/sha3-standard-fips-202/)
- [Zero-Knowledge Proof Vulnerabilities — A Technical Classification of Soundness, Completeness, and Protocol Failures]({{site.url_complet}}/2026/06/19/zkp-vulnerability-taxonomy/)
