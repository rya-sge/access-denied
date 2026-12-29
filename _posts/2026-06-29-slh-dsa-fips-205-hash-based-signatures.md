---
layout: post
title: "SLH-DSA — The Stateless Hash-Based Signature Standard (FIPS 205)"
date:   2026-06-29
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: cryptography post-quantum
tags: cryptography post-quantum hash-based slh-dsa sphincs fips-205 digital-signature
description: SLH-DSA (FIPS 205) builds a stateless post-quantum signature from hash functions alone, layering WOTS+, XMSS, a hypertree and FORS over twelve parameter sets.
image: /assets/article/cryptographie/hash-based/2026-06-29-slh-dsa-fips-205-hash-based-signatures.png
isMath: true
---

SLH-DSA is the stateless hash-based digital signature scheme standardized by NIST in [FIPS 205](https://doi.org/10.6028/NIST.FIPS.205), published on 13 August 2024. It is the standardized form of [SPHINCS+](https://sphincs.org/). Where ML-DSA (FIPS 204) rests on the hardness of module lattice problems, SLH-DSA rests on essentially nothing beyond the security of its hash function: preimage and collision resistance. That makes it the most conservative post-quantum signature NIST standardized, at the cost of signatures measured in tens of kilobytes. This article builds the scheme from the bottom up, through WOTS+ one-time signatures, XMSS Merkle trees, the hypertree and FORS. It then assembles key generation, signing, and verification, and closes with the twelve parameter sets and the small/fast trade-off.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes the following background, which it uses without deriving it:

- **One-time signatures.** A Lamport-style one-time signature publishes hashes of secret values and signs by revealing some of those secrets, so a key that signs two messages reveals enough to forge. The [Winternitz article]({{site.url_complet}}/2024/05/30/winternitz-signature-scheme/) covers the hash-chain variant that WOTS+ refines.
- **Merkle trees and authentication paths.** A binary hash tree commits to all its leaves through one root, and a leaf is proven by the sibling hashes on its path to that root. XMSS, the hypertree and FORS are all built from such trees; the [Merkle tree variants article]({{site.url_complet}}/2026/12/03/merkle-tree-variants-glossary/) compares the designs.
- **EUF-CMA.** Existential unforgeability under chosen-message attack: an attacker who obtains signatures on messages of its choice must still be unable to produce a valid signature on any new message. It is the security goal FIPS 205 states for SLH-DSA.
- **Pseudorandom functions and seed expansion.** A pseudorandom function (PRF) keyed with a short secret seed produces outputs that look random to anyone without the seed. SLH-DSA uses this to regenerate every secret of its huge key structure from one seed instead of storing it.
- **Grover's algorithm and NIST security categories.** Grover's quantum search finds a preimage of an $$n$$-byte hash with about $$2^{4n}$$ evaluations instead of $$2^{8n}$$, which is why the parameter sets size $$n$$ against it. NIST rates post-quantum schemes in categories tied to the cost of breaking a reference primitive, here AES key search; the [Grover article]({{site.url_complet}}/2026/11/06/grover-algorithm-quantum-search/) discusses that cost.
- **SHA-2 and SHAKE.** Each parameter set exists in a SHA2 and a SHAKE version; SHAKE128 and SHAKE256 are the extendable-output functions of the [SHA-3 standard (FIPS 202)]({{site.url_complet}}/2026/08/24/sha3-standard-fips-202/), which return an output of any requested length.

## From SPHINCS+ to a Stateless Standard

The 2016 NIST Post-Quantum Cryptography process (82 submissions) selected a small first set of algorithms. Two of the signatures are lattice-based (ML-DSA and the draft Falcon). The third, SLH-DSA, is hash-based. NIST standardized it precisely because its security argument does not depend on lattice assumptions: if module lattices were one day found weaker than believed, a hash-based signature would still stand.

"Hash-based signature" is an old idea (Lamport, 1979; Merkle, 1979). The obstacle to deploying it has always been **state**. Classical Merkle-tree signatures consume a one-time key per signature and must record which keys have already been used; reusing a one-time key is catastrophic. The stateful hash-based schemes LMS and XMSS, standardized in [NIST SP 800-208](https://doi.org/10.6028/NIST.SP.800-208), require the signer to persist and correctly update a counter. That is fragile in practice: a restored VM snapshot or a cloned device can silently reuse keys.

SLH-DSA removes the state. Instead of a counter, the signer pseudorandomly selects which one-time/few-time key to use, drawing from a key space so astronomically large that an accidental harmful collision is negligible across the $2^{64}$ signatures a key pair is allowed to produce. The "SLH" in the name is exactly this: **S**tate**L**ess **H**ash-based.

## Security From Hashing Alone

SLH-DSA is designed to be **existentially unforgeable under chosen-message attack (EUF-CMA)** when a key pair signs at most $2^{64}$ messages. Its security reduces to standard properties of the underlying hash function, such as one-wayness and collision resistance, with no number-theoretic or lattice assumption. A large quantum computer running Grover's algorithm only halves the effective preimage security, which the parameter sets account for by sizing the output.

The three security parameters $n = 16, 24, 32$ bytes map directly to NIST categories 1, 3, and 5, which are comparable to the key-search hardness of AES-128, AES-192, and AES-256 respectively. The trade-off for this conservative footing is size: SLH-DSA signatures range from roughly 8 KB to 50 KB, one to two orders of magnitude larger than ML-DSA.

## The Building Blocks

SLH-DSA is a tower of four constructions. From the bottom up: WOTS+ signs one hash value once; XMSS turns many WOTS+ keys into one reusable key via a Merkle tree; the hypertree chains XMSS trees so one short root can certify an enormous number of lower keys; FORS is a few-time signature, and the only layer that signs the message digest itself.

![SLH-DSA structure: d layers of XMSS trees under PK.root, each layer's WOTS+ key signing the root below, the bottom layer certifying the FORS public key that signs the message digest]({{site.url_complet}}/assets/article/cryptographie/hash-based/slh-dsa-hypertree-structure.png)

### WOTS+ — A One-Time Signature

WOTS+ (Winternitz One-Time Signature Plus) signs a single message by walking hash chains. Fix a Winternitz parameter $w = 2^{lg_w}$ (all FIPS 205 sets use $lg_w = 4$, so $w = 16$). The message digest is split into base-$w$ digits. For each digit, the signer starts from a secret chain value and applies the hash function $F$ a number of times equal to the digit, revealing the intermediate chain element as that digit's signature.

A checksum prevents forgery by incrementing digits. Without it, an attacker who saw a signature could advance any chain (hash forward) to forge a larger digit. The checksum is constructed so that increasing any message digit necessarily decreases the checksum, which an attacker cannot produce because advancing a checksum chain would itself require inverting $F$. The number of chains is $len = len_1 + len_2$, with $len_2 = 3$ for every standardized set.

![WOTS+ hash chain for one base-16 digit: the secret start is hashed with F as many times as the digit to give the signature, then forward to the public chain end]({{site.url_complet}}/assets/article/cryptographie/hash-based/wots-plus-hash-chain-concept.png)

The public key compresses all chain endpoints with the function $T_\ell$. WOTS+ is strictly one-time: signing two different messages under the same key leaks enough chain elements to forge.

### XMSS — Many Uses From a Merkle Tree

A single WOTS+ key signs once. XMSS (eXtended Merkle Signature Scheme) bundles $2^{h'}$ WOTS+ public keys as the leaves of a binary Merkle hash tree of height $h'$. The root of that tree is the XMSS public key, a single $n$-byte value that stands in for all $2^{h'}$ one-time keys.

An XMSS signature is a WOTS+ signature plus the **authentication path**: the $h'$ sibling nodes along the route from the used leaf to the root. A verifier recomputes the WOTS+ public key from the signature, hashes it up the tree using the authentication path, and checks the result against the known root. XMSS is therefore a $2^{h'}$-time signature, but on its own it is still stateful, because its leaves must not be reused.

### The Hypertree — Certifying Trees With Trees

A single XMSS tree of usable height cannot hold enough leaves for $2^{64}$ stateless signatures. The **hypertree (HT)** stacks XMSS trees in $d$ layers, with $d \in \{7, 8, 17, 22\}$ across the FIPS 205 parameter sets. The top layer is one XMSS tree whose root is the public value $\mathbf{PK.root}$. Each XMSS tree at layers $0$ to $d-2$ has its root signed by a WOTS+ key in the tree one layer above. The total height is $h = d \cdot h'$, giving $2^{h}$ leaves at the bottom layer.

A hypertree signature is a chain of $d$ XMSS signatures: the bottom XMSS tree signs the payload, its root is certified by the next layer up, and so on to $\mathbf{PK.root}$. Only $\mathbf{PK.root}$ needs to be published; the rest of the enormous tree is generated on demand from seeds.

### FORS — A Few-Time Signature for the Message

What the hypertree ultimately certifies is not the message directly but a **FORS (Forest Of Random Subsets)** public key. FORS is a *few-time* signature, tolerant of a bounded number of reuses, which is what makes the stateless construction safe.

FORS uses $k$ independent Merkle trees, each with $2^a$ leaves built over secret values. The message digest is interpreted as $k$ indices, one per tree. The signature reveals, for each tree, the secret leaf at its index plus the authentication path to that tree's root. The $k$ roots are compressed into the FORS public key. Because each tree contributes one revealed secret per signature, a small number of signatures under the same FORS key leaks only a few secrets per tree, and the parameters are sized so that forging from this partial leakage stays infeasible across $2^{64}$ signatures.

## Key Generation

Key generation is short. The private key holds two secret $n$-byte seeds and a copy of the public key:

$$
\begin{aligned}
SK &= (\mathbf{SK.seed},\ \mathbf{SK.prf},\ \mathbf{PK.seed},\ \mathbf{PK.root}) && (4n \text{ bytes}) \\
PK &= (\mathbf{PK.seed},\ \mathbf{PK.root}) && (2n \text{ bytes}).
\end{aligned}
$$

$\mathbf{SK.seed}$ pseudorandomly generates every WOTS+ and FORS secret in the whole structure. $\mathbf{SK.prf}$ generates the per-signature randomizer. $\mathbf{PK.seed}$ provides domain separation across hash calls. The one computed value is the top-layer root:

$$
\begin{aligned}
\mathbf{PK.root} \leftarrow \mathsf{xmss\_node}(\mathbf{SK.seed},\ 0,\ h',\ \mathbf{PK.seed},\ \mathbf{ADRS}),
\end{aligned}
$$

with the address set to the top layer $d-1$. The public key is just $2n$ bytes: 32, 48, or 64 depending on the parameter set. Computing $\mathbf{PK.root}$ requires building the top-layer tree, which is why key generation is more expensive than for a number-theoretic scheme even though the key is tiny.

## Signing

An SLH-DSA signature has three parts (sizes in $n$-byte units):

```
Randomness  R           : n bytes
FORS sig    SIG_FORS     : k·(1 + a)·n bytes
Hypertree   SIG_HT       : (h + d·len)·n bytes
```

Signing (`slh_sign_internal`) proceeds as follows:

$$
\begin{aligned}
R &\leftarrow \mathsf{PRF_{msg}}(\mathbf{SK.prf},\ opt\_rand,\ M) && \text{(randomizer)} \\
digest &\leftarrow \mathsf{H_{msg}}(R,\ \mathbf{PK.seed},\ \mathbf{PK.root},\ M) && (m \text{ bytes}) \\
md &\leftarrow \text{first } \lceil k a / 8 \rceil \text{ bytes of } digest && \text{(FORS message)} \\
idx_{tree},\ idx_{leaf} &\leftarrow \text{remaining digest bits} && \text{(which key to use).}
\end{aligned}
$$

The digest is split into three pieces. The first selects which FORS leaves to open; the rest pseudorandomly select the bottom-layer XMSS tree, $idx_{tree}$, and the leaf within it, $idx_{leaf}$. The signer then signs the message digest with that FORS key, derives the FORS public key, and certifies it up the hypertree:

$$
\begin{aligned}
\mathsf{SIG_{FORS}} &\leftarrow \mathsf{fors\_sign}(md,\ \mathbf{SK.seed},\ \mathbf{PK.seed},\ \mathbf{ADRS}) \\
\mathsf{PK_{FORS}} &\leftarrow \mathsf{fors\_pkFromSig}(\mathsf{SIG_{FORS}},\ md,\ \mathbf{PK.seed},\ \mathbf{ADRS}) \\
\mathsf{SIG_{HT}} &\leftarrow \mathsf{ht\_sign}(\mathsf{PK_{FORS}},\ \mathbf{SK.seed},\ \mathbf{PK.seed},\ idx_{tree},\ idx_{leaf}).
\end{aligned}
$$

The output is $\mathsf{SIG} = (R \,\|\, \mathsf{SIG_{FORS}} \,\|\, \mathsf{SIG_{HT}})$. There is no rejection loop and no retry: signing is a single deterministic pass over a very large pseudorandom structure, which is what makes it slow rather than variable-time.

![SLH-DSA signing flow: compute R and the digest, split it into the FORS message and the tree and leaf indices, sign with FORS, then certify the FORS key with ht_sign]({{site.url_complet}}/assets/article/cryptographie/hash-based/slh-dsa-signing-flow.png)

## Verification

Verification (`slh_verify_internal`) mirrors signing without any secret. It first rejects any signature whose length is not exactly $(1 + k(1+a) + h + d\cdot len)\cdot n$ bytes, then recomputes the same digest, $md$, and indices, and reconstructs the certification chain:

$$
\begin{aligned}
digest &\leftarrow \mathsf{H_{msg}}(R,\ \mathbf{PK.seed},\ \mathbf{PK.root},\ M) \\
\mathsf{PK_{FORS}} &\leftarrow \mathsf{fors\_pkFromSig}(\mathsf{SIG_{FORS}},\ md,\ \mathbf{PK.seed},\ \mathbf{ADRS}) \\
\text{return } &\mathsf{ht\_verify}(\mathsf{PK_{FORS}},\ \mathsf{SIG_{HT}},\ \mathbf{PK.seed},\ idx_{tree},\ idx_{leaf},\ \mathbf{PK.root}).
\end{aligned}
$$

The hypertree verification walks up all $d$ layers: it reconstructs each candidate WOTS+ public key from its signature, hashes it up its XMSS tree with the authentication path to obtain a candidate root, and uses that root as the message for the next layer up. The signature is valid if and only if the final candidate root at layer $d-1$ equals the published $\mathbf{PK.root}$. Every step is a forward hash computation, so verification is much faster than signing.

## Why Stateless Works

The danger in any hash-based scheme is reusing a one-time key. SLH-DSA never tracks state, so how does it avoid reuse? Two mechanisms combine:

1. **FORS tolerates a few reuses.** A handful of signatures under the same FORS key does not break it, because each reveals only one secret per tree. The parameters bound the forgery advantage even after the worst-case number of collisions across $2^{64}$ signatures.
2. **The index is pseudorandom over a vast space.** $idx_{tree}$ and $idx_{leaf}$ come from hashing the message with a fresh randomizer $R$. With a hypertree of height $h$ up to 68, the chance that two of the $2^{64}$ signatures land on the same FORS key often enough to matter is negligible.

The $2^{64}$ ceiling is generous: at ten billion signatures per second it would take over 58 years to reach it.

## Parameter Sets and the Small/Fast Trade-off

FIPS 205 approves **twelve** parameter sets: six value-sets, each instantiable with either SHA2 or SHAKE. The name encodes the hash family, the security strength, and whether the set is tuned for small signatures (`s`) or fast signing (`f`).

| Parameter set | $n$ | $h$ | $d$ | $h'$ | $a$ | $k$ | $m$ | Category | pk (B) | sig (B) |
|---------------|-----|-----|-----|------|-----|-----|-----|----------|--------|---------|
| SLH-DSA-(SHA2/SHAKE)-128s | 16 | 63 | 7 | 9 | 12 | 14 | 30 | 1 | 32 | 7 856 |
| SLH-DSA-(SHA2/SHAKE)-128f | 16 | 66 | 22 | 3 | 6 | 33 | 34 | 1 | 32 | 17 088 |
| SLH-DSA-(SHA2/SHAKE)-192s | 24 | 63 | 7 | 9 | 14 | 17 | 39 | 3 | 48 | 16 224 |
| SLH-DSA-(SHA2/SHAKE)-192f | 24 | 66 | 22 | 3 | 8 | 33 | 42 | 3 | 48 | 35 664 |
| SLH-DSA-(SHA2/SHAKE)-256s | 32 | 64 | 8 | 8 | 14 | 22 | 47 | 5 | 64 | 29 792 |
| SLH-DSA-(SHA2/SHAKE)-256f | 32 | 68 | 17 | 4 | 9 | 35 | 49 | 5 | 64 | 49 856 |

The `s` and `f` variants invert the same balance. A `small` set uses few hypertree layers ($d=7$ or $8$) with tall subtrees, which keeps signatures shorter but makes signing slow, because the signer has to build large Merkle trees. A `fast` set uses many shallow layers ($d=22$ for 128f and 192f, $d=17$ for 256f) with a wider FORS, which speeds signing but roughly doubles the signature. The public key is always just $2n$ bytes, and the private key $4n$ bytes, regardless of variant.

The message digest length is fixed by the geometry:

$$
\begin{aligned}
m = \left\lceil \frac{h - h'}{8} \right\rceil + \left\lceil \frac{h'}{8} \right\rceil + \left\lceil \frac{k \cdot a}{8} \right\rceil.
\end{aligned}
$$

## Hedged vs Deterministic, Pure vs Pre-Hash

Two orthogonal choices mirror those in ML-DSA.

**Randomizer.** The value $opt\_rand$ feeding $\mathsf{PRF_{msg}}$ is either a fresh $n$-byte random value, in the default **hedged** variant, or set to $\mathbf{PK.seed}$, in the **deterministic** variant. Hedged is recommended where side-channel or fault attacks matter; deterministic is available when no random source is present and makes signing reproducible.

**Message format.** The internal routine never sees the raw message; it sees $M'$ carrying a one-byte domain separator and a context string ($ctx$, at most 255 bytes):

- **Pure SLH-DSA:** $M' = \mathsf{toByte}(0,1) \,\|\, \mathsf{toByte}(|ctx|,1) \,\|\, ctx \,\|\, M$.
- **HashSLH-DSA (pre-hash):** $M' = \mathsf{toByte}(1,1) \,\|\, \mathsf{toByte}(|ctx|,1) \,\|\, ctx \,\|\, \mathsf{OID} \,\|\, \mathsf{PH}_M$, where $\mathsf{PH}_M$ is the message digest under an approved function (SHA-256, SHA-512, SHAKE128, SHAKE256) and $\mathsf{OID}$ identifies it.

The leading byte (0 vs 1) keeps pure and pre-hash signatures from being reinterpreted as one another. FIPS 205 prefers the pure version; the pre-hash version exists for modules that cannot stream a large message through $\mathsf{H_{msg}}$. Note that with HashSLH-DSA, a collision on the external pre-hash function would yield a forged message, so the digest must offer at least $8n$ bits of classical collision resistance.

## SLH-DSA vs ML-DSA: When to Use Which

The table sets the two NIST signature standards side by side; the rows on key and signature size and on the security basis carry most of the decision.

| | ML-DSA (FIPS 204) | SLH-DSA (FIPS 205) |
|--|-------------------|--------------------|
| Family | Lattice (Fiat-Shamir with Aborts) | Hash-based (stateless) |
| Security basis | MLWE + SelfTargetMSIS | Hash preimage/collision only |
| Security goal | SUF-CMA | EUF-CMA (≤ $2^{64}$ signatures) |
| Public key | 1312–2592 B | 32–64 B |
| Signature | 2420–4627 B | 7 856–49 856 B |
| Signing speed | Fast | Slow (s) to moderate (f) |
| Main appeal | Balanced size and speed | Most conservative assumption |

The practical reading: ML-DSA is the default general-purpose post-quantum signature; SLH-DSA is the choice when the threat model demands the weakest possible cryptographic assumption and large signatures are acceptable, for example long-lived roots of trust or firmware signing where verification dominates and signatures are rare.

## Conclusion

SLH-DSA turns a hash function into a stateless signature by layering four constructions: WOTS+ one-time signatures, XMSS Merkle trees, a $d$-layer hypertree reducing everything to one public root, and FORS few-time signatures that sign the message digest. Statelessness comes from pseudorandomly selecting a FORS key over a space large enough that the few collisions occurring within $2^{64}$ signatures are absorbed by FORS's few-time tolerance.

The security argument depends only on the hash function, which is its defining advantage and the reason NIST standardized it alongside the lattice-based ML-DSA. The cost is size and signing time: signatures of 8 to 50 KB and slow signing, against a public key of only 32 to 64 bytes. The twelve parameter sets let an implementer pick a hash family, a security category, and a point on the small/fast curve.

The diagram summarises how the four constructions fit together, the two mechanisms that remove the signer's state, and the trade-off between hash-only security and signature size.

![SLH-DSA summary: WOTS+ keys are XMSS leaves, XMSS trees stack into a hypertree that certifies the FORS key and reduces to PK.root; pseudorandom key choice and FORS tolerance remove state; hash-only security costs 8 to 50 KB signatures]({{site.url_complet}}/assets/article/cryptographie/hash-based/2026-06-29-slh-dsa-fips-205-hash-based-signatures-conclusion.png)

![Mindmap of SLH-DSA covering its context, hash-only security, the WOTS+, XMSS, hypertree and FORS building blocks, keys, signing, verification, parameter sets and variants]({{site.url_complet}}/assets/article/cryptographie/hash-based/2026-06-29-slh-dsa-fips-205-hash-based-signatures.png)

## Annex

### Key Terms

The table defines the terms the article uses, from the hash-based basics to the FIPS 205 specifics.

| Term | Definition |
|------|------------|
| **Hash-based signature** | A signature whose security rests only on properties of a hash function, with no number-theoretic or lattice assumption; the idea dates from Lamport and Merkle in 1979. |
| **Preimage and collision resistance** | The hash properties SLH-DSA relies on: finding an input for a given output, or two inputs with the same output, must be infeasible. |
| **Grover's algorithm** | The quantum search algorithm that halves the effective preimage security of a hash, compensated in SLH-DSA by the output length $$n$$. |
| **EUF-CMA** | Existential unforgeability under chosen-message attack, the security goal of SLH-DSA for a key pair that signs at most $$2^{64}$$ messages. |
| **Stateful and stateless** | A stateful scheme (LMS, XMSS in SP 800-208) must record which one-time keys it has used; SLH-DSA keeps no such state and selects keys pseudorandomly. |
| **One-time and few-time signature** | A one-time key breaks if it signs two messages; a few-time key tolerates a bounded number of reuses, which is what lets SLH-DSA drop the state. |
| **WOTS+** | Winternitz One-Time Signature Plus: signs one hash value by revealing intermediate elements of hash chains, one chain per base-$$w$$ digit, with $$w = 16$$ in every FIPS 205 set. |
| **Hash chain** | A sequence obtained by applying the function $$F$$ repeatedly to a secret value; anyone can move forward along it, but moving backward requires inverting $$F$$. |
| **WOTS+ checksum** | Extra chains ($$len_2 = 3$$) whose digits decrease when a message digit increases, so an attacker cannot forge by advancing a chain. |
| **Merkle tree and authentication path** | A binary hash tree whose root commits to all its leaves; the authentication path is the list of sibling nodes needed to recompute the root from one leaf. |
| **XMSS** | eXtended Merkle Signature Scheme: $$2^{h'}$$ WOTS+ public keys as the leaves of a Merkle tree whose root is a single reusable public key. |
| **Hypertree** | A stack of $$d$$ layers of XMSS trees in which each tree's root is signed by the layer above, reducing $$2^{h}$$ bottom leaves to one public root $$\mathbf{PK.root}$$. |
| **FORS** | Forest Of Random Subsets: a few-time signature over $$k$$ Merkle trees of $$2^a$$ leaves that signs the message digest and is itself certified by the hypertree. |
| **Key seeds** | $$\mathbf{SK.seed}$$ generates every WOTS+ and FORS secret, $$\mathbf{SK.prf}$$ the per-signature randomizer, and the public $$\mathbf{PK.seed}$$ separates hash calls by domain. |
| **Randomizer $$R$$** | The $$n$$-byte value from $$\mathsf{PRF_{msg}}$$ that is hashed with the message to choose the FORS key and the hypertree leaf, and sent as the first part of the signature. |
| **Tree and leaf index** | The parts of the message digest that pseudorandomly select the bottom-layer XMSS tree and the leaf within it, replacing the counter of stateful schemes. |
| **Small and fast parameter sets** | The `s` sets use few tall hypertree layers for shorter signatures and slower signing; the `f` sets use many shallow layers for faster signing and roughly double the signature size. |
| **Hedged and deterministic signing** | The randomizer input is either fresh random bytes (hedged, the default) or $$\mathbf{PK.seed}$$ (deterministic, reproducible signatures). |
| **HashSLH-DSA** | The pre-hash variant that signs a digest of the message, separated from pure SLH-DSA by a leading domain-separator byte of 1 instead of 0. |
| **NIST security category** | A level defined against a reference primitive; $$n = 16, 24, 32$$ bytes give categories 1, 3 and 5, like AES-128, AES-192 and AES-256 key search. |

## Frequently Asked Questions

**Q: What assumption does SLH-DSA rely on, and why is that attractive?**

It relies only on standard security properties of its hash function: one-wayness (preimage resistance) and collision resistance. There is no integer-factorization, discrete-log, or lattice assumption. This is attractive because hash functions are old, heavily studied, and not threatened by Shor's algorithm; the only quantum speedup, Grover's, merely halves preimage security and is compensated by the output length. If a future cryptanalytic result weakened lattices, SLH-DSA would be unaffected.

**Q: What does "stateless" mean here, and why was it the hard problem to solve?**

Stateless means the signer keeps no mutable counter between signatures. Classical hash-based schemes use a one-time key per signature and must record which keys are spent; reusing one is catastrophic. Persisting that state correctly across crashes, VM snapshots, or device clones is error-prone. SLH-DSA replaces the counter with a pseudorandom index over an enormous key space and uses FORS, a few-time signature, so the rare index collisions that do occur are tolerated rather than fatal.

**Q: How do WOTS+, XMSS, the hypertree, and FORS fit together?**

Bottom-up: WOTS+ signs one hash value once by revealing positions along hash chains. XMSS collects $2^{h'}$ WOTS+ public keys as leaves of a Merkle tree and publishes only the root, turning many one-time keys into one reusable root plus authentication paths.

The hypertree stacks $d$ XMSS trees so each tree's root is signed by the layer above, reducing the whole structure to a single public root $\mathbf{PK.root}$. FORS is a separate few-time signature that signs the message digest; the hypertree's job is to certify the FORS public key.

**Q: Concretely, what is the difference between the `s` and `f` parameter variants?**

They tune the hypertree and FORS geometry in opposite directions. The `small` variants use few layers (e.g. $d=7$) with tall subtrees: shorter signatures but slow signing, because building tall Merkle trees is expensive. The `fast` variants use many shallow layers (e.g. $d=22$) and a wider FORS: faster signing but signatures roughly twice as large.

For example, SLH-DSA-128s produces 7 856-byte signatures while SLH-DSA-128f produces 17 088-byte signatures at the same category 1 security. Keys are the same size in both.

**Q: Combining the building blocks, trace what a verifier does to accept a signature.**

The verifier first checks the signature length matches the parameter set, then recomputes the message digest $\mathsf{H_{msg}}(R, \mathbf{PK.seed}, \mathbf{PK.root}, M)$ and splits it into the FORS message $md$ and the indices $idx_{tree}, idx_{leaf}$. From $\mathsf{SIG_{FORS}}$ and $md$ it reconstructs a candidate FORS public key.

That candidate becomes the payload certified up the hypertree: for each of the $d$ layers it rebuilds the WOTS+ public key from the layer's signature, hashes it up the XMSS tree with the supplied authentication path, and feeds the resulting root to the next layer. Acceptance is exactly the condition that the final layer-$(d-1)$ root equals the published $\mathbf{PK.root}$. Every operation is a forward hash, so no secret and no inversion is involved.

**Q: Why is SLH-DSA signing slow and its signatures large compared with ML-DSA, and when does that trade-off pay off?**

Both costs come from the tower of hash trees. A signature must carry a FORS signature plus $d$ XMSS signatures, each made of a WOTS+ signature and an authentication path, which adds up to thousands of $n$-byte hashes, hence 8–50 KB. Signing must build large Merkle trees from seeds, which is many thousands of hash calls. ML-DSA, by contrast, does a few NTT-based polynomial operations.

The trade-off pays off when the application values the minimal-assumption security and the tiny public key over signature size and signing speed, and where signatures are produced rarely but must remain trustworthy for decades, such as firmware or root-certificate signing.

## Gaps

These points are stated in the article without a full derivation or source, or were added as background, and are worth checking before relying on them.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The article names preimage and collision resistance as the hash properties SLH-DSA needs, while FIPS 205 says its security relies on preimage resistance "as well as several related properties of the same hash functions". Section 10.2 of FIPS 205 adds that collisions on the internal functions are believed to have no adverse effect on the security of SLH-DSA. Collision resistance matters for the digest of a pre-hashed message, and Section 11 warns that collisions on $$\mathsf{H_{msg}}$$ can affect applications that need message-bound signatures. | The exact properties decide which hash weaknesses would matter for SLH-DSA. Calling collision resistance a requirement of the scheme itself, as the introduction, the security section, the comparison table and the FAQ do, overstates what the standard asks. | Read Sections 1, 10.2 and 11 of [FIPS 205](https://doi.org/10.6028/NIST.FIPS.205) and the security analysis in the [SPHINCS+ specification](https://sphincs.org/). |
| The WOTS+ paragraph says a smaller checksum cannot be produced "because advancing a checksum chain would itself require inverting $$F$$". The direction is reversed, since advancing a chain is the easy direction. Algorithm 7 of FIPS 205 sums $$w - 1 - msg[i]$$ over the message digits, so raising a message digit lowers the checksum and at least one of its digits, and signing a lower digit means moving backward along that chain, which requires inverting $$F$$. | The sentence states the security argument of the checksum the wrong way round. | Section 5.2 and Algorithm 7 of [FIPS 205](https://doi.org/10.6028/NIST.FIPS.205). |
| The claim that the parameters bound FORS forgery across $$2^{64}$$ signatures, including repeated FORS keys, is given without a number. | It is the argument that makes statelessness safe, and the article states it qualitatively only. | Check the security level computation for each parameter set in the [SPHINCS+ specification](https://sphincs.org/). |
| The section on security says SLH-DSA signatures are "one to two orders of magnitude larger than ML-DSA". The standards give a smaller gap. At the lowest categories the ratio is about 3, with 7 856 bytes for 128s against 2 420 for ML-DSA-44, and at the highest about 11, with 49 856 bytes for 256f against 4 627 for ML-DSA-87. Even the extreme pair, 256f against ML-DSA-44, gives about 20, so the gap is at most one order of magnitude. | The body sentence and the comparison table do not match, and the table is the one that agrees with the standards. | Table 2 of [FIPS 205](https://doi.org/10.6028/NIST.FIPS.205) and Table 2 of [FIPS 204](https://doi.org/10.6028/NIST.FIPS.204). |
| The pre-hash paragraph lists SHA-256, SHA-512, SHAKE128 and SHAKE256; FIPS 205 Section 10.2.2 gives OIDs for these four, allows other approved hash functions or XOFs, and limits SHA-256 and SHAKE128 to category 1 parameter sets. | A reader could take the list as complete and pair a short digest with a category 3 or 5 key. | Read Section 10.2.2 and Algorithm 23 of [FIPS 205](https://doi.org/10.6028/NIST.FIPS.205). |
| The speed statements (signing slow for `s` and moderate for `f`, verification much faster than signing) come with no benchmark. | Choosing between `s` and `f` sets in practice depends on measured times on the target platform. | Check the performance tables of the [SPHINCS+ submission](https://sphincs.org/) or benchmark an implementation. |
| The article recommends hedged signing "where side-channel or fault attacks matter"; FIPS 205 Section 9.2 says the hedged variant "should be used on platforms where side-channel attacks are a concern" and does not name fault attacks in that sentence. | The fault-attack part of the recommendation rests on a source the article does not cite. | Read Section 9.2 and the side-channel and fault attack paragraph of Section 3.2 of [FIPS 205](https://doi.org/10.6028/NIST.FIPS.205), and the fault-attack papers it cites. |
| The figure of 82 submissions to the 2016 NIST process is given without a citation. FIPS 205 confirms it in Section 1.2: "A total of 82 candidate algorithms were submitted to NIST for consideration." | A historical number should point to the record that gives it. | Section 1.2 of [FIPS 205](https://doi.org/10.6028/NIST.FIPS.205), or the [NIST Post-Quantum Cryptography project page](https://csrc.nist.gov/projects/post-quantum-cryptography). |
| The prerequisites (Lamport one-time signatures, EUF-CMA, PRF seed expansion, Grover's quadratic speedup, SHAKE as an extendable-output function) were added from general knowledge, not from the article's sources. | Background that is wrong would mislead the reader before the body starts. | Verify against [FIPS 205](https://doi.org/10.6028/NIST.FIPS.205), [FIPS 202](https://doi.org/10.6028/NIST.FIPS.202) and a textbook definition of EUF-CMA. |

## References

- [FIPS 205 — Stateless Hash-Based Digital Signature Standard](https://doi.org/10.6028/NIST.FIPS.205)
- [FIPS 204 — Module-Lattice-Based Digital Signature Standard](https://doi.org/10.6028/NIST.FIPS.204)
- [SPHINCS+ — submission and specification](https://sphincs.org/)
- [NIST SP 800-208 — Recommendation for Stateful Hash-Based Signature Schemes](https://doi.org/10.6028/NIST.SP.800-208)
- [FIPS 202 — SHA-3 Standard: Permutation-Based Hash and Extendable-Output Functions](https://doi.org/10.6028/NIST.FIPS.202)
- [NIST Post-Quantum Cryptography Standardization](https://csrc.nist.gov/projects/post-quantum-cryptography)
- [Claude Code](https://claude.com/product/claude-code)

### Related articles

- [ML-DSA — The Module-Lattice Digital Signature Standard (FIPS 204)]({{site.url_complet}}/2026/06/29/ml-dsa-fips-204-post-quantum-signatures/)
- [ML-KEM — The Module-Lattice Key-Encapsulation Standard (FIPS 203)]({{site.url_complet}}/2026/06/29/ml-kem-fips-203-post-quantum-key-encapsulation/)
- [Winternitz One-Time Signature(OTS)]({{site.url_complet}}/2024/05/30/winternitz-signature-scheme/)
- [The SHA-3 Standard (FIPS 202) — A Second Family of Hash Functions]({{site.url_complet}}/2026/08/24/sha3-standard-fips-202/)
- [Post-Quantum Cryptography in 2026 — The Algorithms, What They Do and Who Deploys Them]({{site.url_complet}}/2026/10/29/post-quantum-cryptography-algorithms-overview/)
- [Grover's Algorithm: Quantum Search and Its Real Cost for Symmetric Cryptography]({{site.url_complet}}/2026/11/06/grover-algorithm-quantum-search/)
- [Merkle Tree Variants - What Each Design Changes and Why]({{site.url_complet}}/2026/12/03/merkle-tree-variants-glossary/)
- [How the Quantum Resistant Ledger Signs - Its Wallet Code and Trail of Bits Audit]({{site.url_complet}}/2026/12/04/qrl-quantum-resistant-ledger-code-audit/)
- [Hypergraphs and Hypertrees - From Acyclic Hypergraphs to the XMSS and SLH-DSA Hypertree]({{site.url_complet}}/2025/11/25/hypergraph-hypertree/)
- [How XMSS Builds a Hypertree - From One Merkle Tree to XMSS^MT and the SLH-DSA Hypertree]({{site.url_complet}}/2026/12/04/xmss-hypertree-construction-xmss-mt-slh-dsa/)
- [SHAKE128 — The Extendable-Output Function of the SHA-3 Standard (FIPS 202)]({{site.url_complet}}/2026/08/24/shake128-extendable-output-function-fips-202/)
