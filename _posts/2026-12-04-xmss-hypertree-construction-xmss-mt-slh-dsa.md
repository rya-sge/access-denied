---
layout: post
title: "How XMSS Builds a Hypertree - From One Merkle Tree to XMSS^MT and the SLH-DSA Hypertree"
date:   2026-12-04
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: cryptography post-quantum
tags: xmss slh-dsa hash-based merkle-tree post-quantum hypertree digital-signature
description: "How XMSS^MT and SLH-DSA stack XMSS trees into a hypertree: the index split, the chain of root signatures, the size trade-offs and why SLH-DSA needs no state."
image: /assets/article/cryptographie/post-quantum/2026-12-04-xmss-hypertree-construction-xmss-mt-slh-dsa-mindmap.png
isMath: true
isMermaid: true
---

XMSS, the eXtended Merkle Signature Scheme of [RFC 8391](https://datatracker.ietf.org/doc/html/rfc8391), signs messages with one-time WOTS+ keys placed at the leaves of a single Merkle tree. Its security rests only on hash functions, which is why it is one of the post-quantum signature schemes, but it is stateful: the signer must never use a one-time key twice. SLH-DSA, standardised in [FIPS 205](https://csrc.nist.gov/pubs/fips/205/final), is the stateless member of the same family.

Both documents build their large key pairs from a structure they call a *hypertree*: a tree whose nodes are XMSS trees. RFC 8391 uses it for XMSS^MT, the multi-tree variant of XMSS, and FIPS 205 places it above the keys of FORS, the few-time scheme of SLH-DSA, whose key pairs may each "safely sign a small number of messages" (§3) and which a later section describes. The word has a different meaning in hypergraph theory; the [article on hypergraphs and hypertrees]({{site.url_complet}}/2025/11/25/hypergraph-hypertree/) compares the two.

This article follows the construction step by step, from the two specifications: the single XMSS tree, the layers of XMSS^MT with the index split and the chain of root signatures, the RFC parameter tables, then the SLH-DSA hypertree with its addresses, its FORS bottom layer and its digest-selected index. It ends with the reasons the layers exist and with what statefulness means in a deployment.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes the basic idea of a digital signature and of a cryptographic hash function. It uses the following notions without deriving them.

- **Merkle tree and authentication path**: a Merkle tree hashes pairs of nodes level by level up to a single root. The authentication path of a leaf is the list of sibling nodes, one per level, that lets a verifier recompute the root from that leaf. The [Merkle tree variants article]({{site.url_complet}}/2026/12/03/merkle-tree-variants-glossary/) covers the construction.
- **One-time signatures and WOTS+**: a one-time key may sign a single message, because signatures of two different messages under the same key reveal enough secret values to forge. WOTS+ is the Winternitz one-time scheme used by XMSS and SLH-DSA; the [Winternitz article]({{site.url_complet}}/2024/05/30/winternitz-signature-scheme/) explains it.
- **Stateful and stateless signatures**: a stateful scheme requires the signer to record which one-time keys are already spent and to update that record after every signature. A stateless scheme needs no such record.
- **SLH-DSA**: the stateless hash-based signature standard of FIPS 205, based on SPHINCS+ (§1). The [SLH-DSA article]({{site.url_complet}}/2026/06/29/slh-dsa-fips-205-hash-based-signatures/) presents the whole scheme; this article covers its hypertree only.
- **Two meanings of "hypertree"**: in hypergraph theory, a hypertree is a hypergraph whose hyperedges are connected pieces of one tree. The [hypergraph article]({{site.url_complet}}/2025/11/25/hypergraph-hypertree/) defines it and shows in which sense the signature structure is also one; here the word always means a tree of XMSS trees.
- **A deployment of XMSS**: the [QRL article]({{site.url_complet}}/2026/12/04/qrl-quantum-resistant-ledger-code-audit/) reads the code of a blockchain wallet that signs with single-tree XMSS, which the last section uses as an example.

## XMSS: One Merkle Tree of WOTS+ Keys

### Leaves, root and keys

XMSS signs a large but fixed number of messages with a single **perfect binary tree** of height $$h$$ (RFC 8391, §4.1, §4.1.1). Three parameters fix an instance: the height $$h$$, the node and digest length $$n$$ in bytes, and the Winternitz parameter $$w$$ of WOTS+, which sets the number $$\mathit{len}$$ of hash chains per one-time key.

- **Leaves.** The tree has $$2^h$$ leaves, one per WOTS+ key pair, numbered from 0 at the leftmost leaf. A WOTS+ public key is $$\mathit{len}$$ values of $$n$$ bytes, so it is first compressed into one $$n$$-byte leaf by an **L-tree**, an unbalanced binary hash tree distinct from the main tree (§4.1.5).
- **Inner nodes.** Each parent node is the keyed hash H of its two children, after a bitmask derived from the public seed has been applied to each child (§4.1.2, §4.1.4). The bitmasks randomise the hash calls: each call gets its own key and bitmask, generated from SEED and a 32-byte address ADRS (§2.5). The security argument then rests on the multi-target second-preimage resistance of F and H, where an attacker succeeds by finding a second preimage for one out of many values (§9).
- **Public key.** The root of the tree and the public seed SEED form the public key (§4.1.7).
- **Private key.** It holds the $$2^h$$ WOTS+ private keys, a PRF key for message randomisation, copies of the root and of SEED, and the index $$\mathit{idx}$$ of the next unused WOTS+ key pair, initialised to zero (§4.1.3). Instead of storing every WOTS+ private key, an implementation may derive each one from a single secret seed with a PRF (§4.1.11).

### Signature, authentication path and verification

To sign, the signer first reads the index and writes the incremented value into the private key. It then hashes the message together with a randomiser $$r$$, the index and the root, signs the digest with the WOTS+ key at that index, and computes the authentication path of that leaf (Algorithm 12). The RFC adds a rule on the order: "An implementation MUST NOT output the signature before the private key is updated" (§4.1.9).

An XMSS signature is a byte string of $$4 + n + (\mathit{len} + h) \cdot n$$ bytes made of four parts (§4.1.8):

- the index $$\mathit{idx_{sig}}$$ of the WOTS+ key pair used, on 4 bytes;
- the randomiser $$r$$, on $$n$$ bytes;
- the WOTS+ signature, $$\mathit{len} \cdot n$$ bytes;
- the authentication path, one $$n$$-byte node per level, $$h \cdot n$$ bytes.

With $$\mathrm{Node}(x, y)$$ the $$y$$-th node of level $$x$$, leaves on level 0, the $$j$$-th node of the authentication path of key pair $$i$$ is

$$
\begin{aligned}
\mathrm{auth}_j = \mathrm{Node}\big(j,\ \lfloor i / 2^j \rfloor \oplus 1\big), \qquad 0 \le j \le h - 1.
\end{aligned}
$$

The diagram shows the case $$h = 2$$ and key pair $$i = 1$$: the formula gives $$\mathrm{Node}(0, 0)$$ for $$j = 0$$ and $$\mathrm{Node}(1, 1)$$ for $$j = 1$$, the siblings of the two nodes on the path from leaf 1 to the root.

```mermaid
flowchart TB
    ROOT["Root, published with SEED"] --- N10["Node(1,0), recomputed"]
    ROOT --- N11["Node(1,1), in the authentication path"]
    N10 --- L0["Leaf 0, in the authentication path"]
    N10 --- L1["Leaf 1, L-tree of WOTS+ key 1, the signing key"]
    N11 --- L2["Leaf 2"]
    N11 --- L3["Leaf 3"]
```

The verifier recomputes the message digest, then the WOTS+ public key from the WOTS+ signature, compresses it into a leaf with the L-tree, and climbs to the root with the authentication path. The signature is valid if and only if the computed root equals the root of the public key (§4.1.10).

How the signer obtains the authentication path is left open, because it does not affect interoperability. Storing every node is fastest, recomputing all nodes at each signature uses the least memory, and several algorithms in between trade time for storage (§4.1.9). The RFC's runtime tables assume one of them, the BDS tree-traversal algorithm of Buchmann, Dahmen and Schneider [BDS08], listed in the References.

### Costs and the required parameter sets

The SHA2-256 sets required by the RFC use $$n = 32$$ and $$w = 16$$ (§5.2, §5.3). The number of hash chains is $$\mathit{len} = \mathit{len}_1 + \mathit{len}_2$$, with $$\mathit{len}_1 = \lceil 8n / \lg w \rceil = 64$$ chains for the digest and $$\mathit{len}_2 = \lfloor \lg(\mathit{len}_1 (w - 1)) / \lg w \rfloor + 1 = 3$$ for the checksum, so $$\mathit{len} = 67$$ (§3.1.1). Their sizes and worst-case runtimes, counted in calls to the hash functions F and H, are the following (§5.3.1, Table 3). F is the keyed hash iterated in the WOTS+ hash chains (§3.1.1.1).

| Parameter set | h | Signature (bytes) | Key generation | Signing | Verification | Signatures |
|---|---|---|---|---|---|---|
| XMSS-SHA2_10_256 | 10 | 2,500 | 1,238,016 | 5,725 | 1,149 | $$2^{10}$$ |
| XMSS-SHA2_16_256 | 16 | 2,692 | 79 × 10⁶ | 9,163 | 1,155 | $$2^{16}$$ |
| XMSS-SHA2_20_256 | 20 | 2,820 | 1,268 × 10⁶ | 11,455 | 1,159 | $$2^{20}$$ |

The signature grows by only $$n = 32$$ bytes per level, $$4 + 32 + (67 + h) \cdot 32$$, but key generation grows with the number of leaves. Computing the root means computing every one of the $$2^h$$ WOTS+ public keys, so the count reaches 1,268 × 10⁶ calls for $$h = 20$$. The table prints the larger counts in this rounded form, as the RFC does. That cost is the limit of a single tree, and the reason for the layers below.

## XMSS^MT: Layers of XMSS Trees

### A tree of XMSS trees

XMSS^MT keeps the signature budget of a tall tree while its public key is the root of a short one. RFC 8391 (§4.2) describes it as follows:

> XMSS^MT uses a tree of several layers of XMSS trees, a so-called hypertree. The trees on top and intermediate layers are used to sign the root nodes of the trees on the respective layer below. Trees on the lowest layer are used to sign the actual messages. All XMSS trees have equal height.

The structure has $$d$$ layers, numbered from 0 at the bottom to $$d - 1$$ at the top, and every XMSS tree has height $$h' = h/d$$, a notation taken from FIPS 205. Layer $$d - 1$$ holds one tree, layer $$d - 2$$ holds $$2^{h'}$$ trees, and layer 0 holds $$2^{h - h'}$$ trees (§4.2). The root of the top tree is the public key. Each WOTS+ key of a tree above the bottom layer signs the root of exactly one tree on the layer below, and each WOTS+ key of the bottom layer signs one message digest.

The diagram shows $$d = 3$$ layers of trees of height 1, the smallest case where every layer is visible. Solid lines are Merkle tree edges; dashed arrows go from a WOTS+ key to the value it signs. The diagram expands the trees that the signature with index 5 uses, worked out in the next subsection, and collapses the others. Only key 1 of bottom tree 2 is drawn signing; every bottom key signs one value in turn.

```mermaid
flowchart TB
    subgraph TOP["Layer 2: the single top tree"]
        R2["Root = public key"] --- A0["WOTS+ key 0"]
        R2 --- A1["WOTS+ key 1"]
    end
    MID0["Layer 1, tree 0 (same shape)"]
    subgraph MID["Layer 1, tree 1"]
        R11["Root"] --- B0["WOTS+ key 0"]
        R11 --- B1["WOTS+ key 1"]
    end
    BOT01["Layer 0, trees 0 and 1"]
    subgraph BOT["Layer 0, tree 2"]
        R02["Root"] --- C0["WOTS+ key 0"]
        R02 --- C1["WOTS+ key 1"]
    end
    BOT3["Layer 0, tree 3"]
    MSG["Message digest (XMSS^MT) or FORS public key (SLH-DSA)"]
    A0 -.->|"signs root"| MID0
    A1 -.->|"signs root"| R11
    MID0 -.->|"its two keys sign roots"| BOT01
    B0 -.->|"signs root"| R02
    B1 -.->|"signs root"| BOT3
    C1 -.->|"signs"| MSG
```

### The index split and the chain of root signatures

XMSS^MT keeps one global index over the $$2^h$$ WOTS+ key pairs of the bottom layer, stored on $$\lceil h/8 \rceil$$ bytes in the private key (§4.2.2). Signing, in Algorithm 16 (§4.2.4), proceeds as follows:

1. **Update the state.** The signer reads the index $$\mathit{idx_{sig}}$$ and writes $$\mathit{idx_{sig}} + 1$$ into the private key before computing anything else.
2. **Hash the message.** A randomiser $$r$$ is derived with the PRF from the index, and the message is hashed with $$r$$, the root and the index.
3. **Select the bottom key.** The $$h - h'$$ most significant bits of the index give $$\mathit{idx_{tree}}$$, the bottom tree, and the $$h'$$ least significant bits give $$\mathit{idx_{leaf}}$$, the leaf inside it. That leaf's WOTS+ key signs the digest, and the authentication path is added.
4. **Climb one layer.** The signer computes the root of the tree it has just used. On the next layer, the $$h'$$ least significant bits of the current $$\mathit{idx_{tree}}$$ become the new $$\mathit{idx_{leaf}}$$, and the remaining bits the new $$\mathit{idx_{tree}}$$; that WOTS+ key signs the root.
5. **Repeat** step 4 until the top tree has signed the root of the tree below it.

In other words, tree $$t$$ of a layer is signed by leaf $$t \bmod 2^{h'}$$ of tree $$\lfloor t / 2^{h'} \rfloor$$ of the layer above. In the diagram's case, $$h = 3$$ and $$d = 3$$, index 5 is $$101$$ in binary:

| Layer | Tree | Leaf | What the leaf's WOTS+ key signs |
|---|---|---|---|
| 0 | $$\lfloor 5 / 2 \rfloor = 2$$ | $$5 \bmod 2 = 1$$ | the message digest |
| 1 | $$\lfloor 2 / 2 \rfloor = 1$$ | $$2 \bmod 2 = 0$$ | the root of bottom tree 2 |
| 2 | $$\lfloor 1 / 2 \rfloor = 0$$ | $$1 \bmod 2 = 1$$ | the root of layer-1 tree 1 |

Each row can be traced on the diagram: from bottom tree 2 and its key 1, up through layer-1 tree 1 and its key 0, to the top tree's key 1.

At every signature, Algorithm 16 recomputes the root of each tree it uses. The authentication path inside each tree comes from the buildAuth subroutine, whose nodes "MAY be computed in any way" (§4.1.9), including by a traversal algorithm that keeps a state between signatures.

The RFC adds that Algorithm 16 "is only one method to compute XMSS^MT signatures": time-memory trade-offs "allow reduction of the signing time to less than the signing time of an XMSS scheme with tree height h / d". They keep a state so that values are not recomputed, and they distribute the computations over all signature generations, with details in Hülsing's thesis [Huelsing13a] (§4.2.4). The costs printed in the RFC tables are discussed below.

### Signature format and verification

The signature carries the index on $$\lceil h/8 \rceil$$ bytes, the randomiser $$r$$, and $$d$$ **reduced XMSS signatures**, one per layer from the bottom up. A reduced signature contains only a WOTS+ signature and an authentication path of $$h'$$ nodes, without index or randomiser, so each takes $$(h' + \mathit{len}) \cdot n$$ bytes (§4.2.3).

Verification is $$d$$ XMSS verifications with two changes (§4.2.5). The message is hashed once, so every XMSS signature is on an $$n$$-byte value. Each computed root is not compared with a stored value: it is the message of the next reduced signature. Only the root obtained from the top layer is compared with the public key.

### Key generation and the private key

The RFC strongly recommends deriving the WOTS+ private keys pseudorandomly from a seed, and then allows their generation to be delayed until another algorithm needs the WOTS+ key pair (§4.2.2). With that choice, the XMSS^MT private key stays small even though, in the RFC's description, it holds one reduced XMSS private key per tree, which contains only that tree's WOTS+ private keys. It also holds a single PRF key, the global index, SEED and the root of the top tree (§4.2.2). The public key is the top root and SEED.

Key generation, in Algorithm 15, computes the root of the top tree only, which takes the $$2^{h'}$$ WOTS+ public keys of that tree instead of $$2^h$$. The example loop of Algorithm 15 still generates the WOTS+ private keys of every tree on every layer; deriving them from a seed when a key pair is needed avoids that work (§4.2.2). The runtime figures of the RFC count more, as the parameter section below shows.

## XMSS^MT Parameters and Trade-offs

Three parameters fix the shape: the total height $$h$$, the number of layers $$d$$, which must divide $$h$$, and the tree height $$h' = h/d$$. With $$n$$ the node size and $$\mathit{len}$$ the number of WOTS+ hash chains (RFC 8391, §4.2-4.2.3):

$$
\begin{aligned}
h' &= h / d \\
\text{trees on layer } j &= 2^{(d-1-j)\,h'}, \quad 0 \le j \le d - 1 \\
\text{WOTS+ keys on layer } 0 &= 2^{(d-1)\,h'} \cdot 2^{h'} = 2^{h} \\
\text{signature size} &= \lceil h/8 \rceil + n + (h + d \cdot \mathit{len}) \cdot n \ \text{bytes}
\end{aligned}
$$

Four consequences follow:

- **The signature budget depends on $$h$$ only**: $$2^h$$ messages, whatever $$d$$.
- **The authentication paths still total $$h$$ nodes**, $$h'$$ per layer, so splitting the tree costs nothing there.
- **Each layer adds one WOTS+ signature**, $$\mathit{len} \cdot n$$ bytes, which is 2,144 bytes for $$n = 32$$ and $$\mathit{len} = 67$$.
- **Key generation works on trees of $$2^{h'}$$ leaves instead of one tree of $$2^h$$**: the public keys of the top tree alone in Algorithm 15, and one tree per layer in the RFC's runtime figures, by this article's reading of the table below.

The RFC summarises the trade-off: increasing the number of layers "reduces key generation time exponentially and signing time linearly at the cost of increasing the signature size linearly" (§5.4.1). On speed, it adds: "Speed roughly corresponds to d-times the speed for XMSS with trees of height h/d" (§5.4.1). Its Tables 3 and 5 give the figures for the required SHA2-256 sets, all listed below; the first row is single-tree XMSS, which the RFC treats as XMSS^MT with $$d = 1$$. The runtimes assume the BDS algorithm and, for XMSS^MT, the distributed signature generation of Hülsing, Rausch and Buchmann [HRB13] (§5.4.1, §7).

| Parameter set | h | d | h' | Signature (bytes) | Key generation | Signing | Verification | Signatures |
|---|---|---|---|---|---|---|---|---|
| XMSS-SHA2_20_256 | 20 | 1 | 20 | 2,820 | 1,268 × 10⁶ | 11,455 | 1,159 | $$2^{20}$$ |
| XMSSMT-SHA2_20/2_256 | 20 | 2 | 10 | 4,963 | 2,476,032 | 7,227 | 2,298 | $$2^{20}$$ |
| XMSSMT-SHA2_20/4_256 | 20 | 4 | 5 | 9,251 | 154,752 | 4,170 | 4,576 | $$2^{20}$$ |
| XMSSMT-SHA2_40/2_256 | 40 | 2 | 20 | 5,605 | 2,535 × 10⁶ | 13,417 | 2,318 | $$2^{40}$$ |
| XMSSMT-SHA2_40/4_256 | 40 | 4 | 10 | 9,893 | 4,952,064 | 7,227 | 4,596 | $$2^{40}$$ |
| XMSSMT-SHA2_40/8_256 | 40 | 8 | 5 | 18,469 | 309,504 | 4,170 | 9,152 | $$2^{40}$$ |
| XMSSMT-SHA2_60/3_256 | 60 | 3 | 20 | 8,392 | 3,803 × 10⁶ | 13,417 | 3,477 | $$2^{60}$$ |
| XMSSMT-SHA2_60/6_256 | 60 | 6 | 10 | 14,824 | 7,428,096 | 7,227 | 6,894 | $$2^{60}$$ |
| XMSSMT-SHA2_60/12_256 | 60 | 12 | 5 | 27,688 | 464,256 | 4,170 | 13,728 | $$2^{60}$$ |

The signature sizes follow from the formula above; for example $$8 + 32 + (60 + 3 \cdot 67) \cdot 32 = 8{,}392$$ bytes for the 60/3 set. Four readings of the table:

- **Key generation.** Each XMSS^MT count is $$d$$ times the key generation of one XMSS tree of height $$h'$$. For 20/2, $$2{,}476{,}032 = 2 \cdot 1{,}238{,}016$$, twice the XMSS-SHA2_10_256 figure of Table 3; for 40/4 and 60/6, 4 and 6 times 1,238,016; for 40/2 and 60/3, 2 and 3 times the XMSS-SHA2_20_256 figure, before the RFC rounds them to 2,535 × 10⁶ and 3,803 × 10⁶. For $$h' = 5$$, 154,752, 309,504 and 464,256 are 4, 8 and 12 times 38,688. The RFC prints no figure for a tree of height 5: 38,688 is $$1{,}238{,}016 / 32$$, the $$h' = 10$$ figure scaled to $$2^5$$ leaves, which assumes a count linear in the leaves. Table 3 follows that rule at 1,209 calls per leaf: $$1{,}209 \cdot 2^{16} = 79{,}233{,}024$$, printed 79 × 10⁶. By this reading, the figures count one tree of height $$h'$$ per layer, where Algorithm 15 builds only the top one. The RFC states only that its runtimes assume BDS and distributed signature generation; that this setup builds a first tree on every layer is this article's reading, not a statement of the RFC.
- **The factor 512.** Going from one tree of height 20 to two trees of height 10 divides the key generation count by $$1{,}268 \cdot 10^6 / 2{,}476{,}032 \approx 512 = 2^{20} / (2 \cdot 2^{10})$$: $$2^{20}$$ leaves against two trees of $$2^{10}$$. The signature grows from 2,820 to 4,963 bytes.
- **Signing.** Among the XMSS^MT rows, sets with the same tree height $$h'$$ have the same signing cost: 7,227 calls for $$h' = 10$$ and 4,170 for $$h' = 5$$, whatever $$h$$. Against single-tree XMSS of the same tree height, XMSSMT-SHA2_20/2_256 signs in 7,227 calls where XMSS-SHA2_10_256 needs 5,725, about 1.26 times as many. In these figures XMSS^MT does not sign faster than one tree of height $$h'$$, and the RFC does not break its signing figures down further (see Gaps).
- **Verification.** The verification cost grows in proportion to $$d$$, between 1,144 and 1,159 calls per layer; 20/2 verifies in 2,298 calls, exactly twice the 1,149 of XMSS-SHA2_10_256.

The RFC recommends XMSSMT-SHA2_60/3_256 as the default, with $$2^{60}$$ signatures, which it calls "a virtually unbounded number" (§5.4.1). Its bottom layer alone holds $$2^{40}$$ trees. Algorithm 15 computes the public keys of the top tree only; by this article's reading, the RFC's key generation figure for this set covers one tree per layer.

## The SLH-DSA Hypertree

### Same layers, different bottom

SLH-DSA uses the same layered structure with a different bottom. FIPS 205 (§7) explains why it needs a hypertree at all:

> SLH-DSA requires a very large number of WOTS+ keys to sign FORS public keys. As it would not be feasible for the parameter sets in this standard to have a single XMSS key with so many WOTS+ keys, SLH-DSA uses a hypertree to sign the FORS keys.

FIPS 205 defines "a hypertree is a tree of XMSS trees" in §3 and repeats the definition in §7. Algorithms 12 and 13 specify hypertree signing and verification. The structure matches the previous section:

- **Shape.** $$d$$ layers of XMSS trees of height $$h'$$, total height $$h = d \cdot h'$$; the root of the top tree is the public key `PK.root` (§3, §7).
- **Bottom layer.** Its $$2^h$$ WOTS+ keys sign $$2^h$$ FORS public keys, not messages. In SLH-DSA, the message a WOTS+ key signs is "either an XMSS public key or a FORS public key" (§5, footnote 10).
- **Hypertree signature.** A sequence of $$d$$ XMSS signatures of $$(h' + \mathit{len}) \cdot n$$ bytes each, from layer 0 to layer $$d - 1$$, so $$(h + d \cdot \mathit{len}) \cdot n$$ bytes in all (§7.1).
- **Keys.** Every WOTS+ and FORS secret value is generated pseudorandomly from one seed, `SK.seed` (§3). Key generation computes only the root of the top tree (Algorithm 18).

FIPS 205 notes that its WOTS+ and XMSS components are not the same as those of RFC 8391 and NIST SP 800-208 (§3, footnote 2); the layered structure is the same.

### Addresses: where each hash sits in the hypertree

Besides the message hash H_msg, FIPS 205 has three hash functions keyed by `PK.seed` and an address: F hashes one $$n$$-byte value, H hashes two, and $$T_\ell$$ hashes $$\ell$$ of them into one (§4.1). With $$\ell = \mathit{len}$$, $$T_\ell$$ compresses a WOTS+ public key into one value (Algorithm 6), the job of the L-tree in RFC 8391.

These three functions and the PRF take a 32-byte address, ADRS, which records the position of the value being computed, and each call uses a different address (§4.2). The PRF uses it to derive many secret values from one seed. The hash functions use it to mitigate multi-target attacks, the attacks of the XMSS section above in which breaking one hash value out of many is enough. Its layout follows the hypertree:

- **Layer address** (4 bytes): the layer of the XMSS tree, 0 at the bottom and $$d - 1$$ at the top.
- **Tree address** (12 bytes): the position of the tree within its layer, from 0 to $$2^{(d-1-L)\,h'} - 1$$ on layer $$L$$.
- **Type** (4 bytes): which kind of value is computed, among seven types such as a WOTS+ hash chain, an XMSS tree node or a FORS tree node.
- **Final 12 bytes**, read according to the type: for a WOTS+ chain, the key pair address (the leaf index within the XMSS tree), the chain address and the hash address.

The FORS addresses reuse this scheme: the key pair address of a FORS key is the same as that of the WOTS+ key that signs it (§4.2, §8.1). A FORS key is thus attached to one leaf of one bottom tree.

### FORS at the bottom

FORS, the Forest Of Random Subsets, is the few-time scheme that signs the message digests. Its security "degrades gradually as the number of signatures increases", unlike WOTS+, for which a second signature makes forgeries feasible (§8).

A FORS key is made of $$k$$ Merkle trees of height $$a$$, each with $$t = 2^a$$ secret leaves; the $$k$$ roots are hashed together into the FORS public key. A signature on a $$k \cdot a$$-bit digest reveals one secret leaf per tree, selected by $$a$$ bits of the digest, with its authentication path, so it takes $$k(1 + a) \cdot n$$ bytes (§8, Figure 14).

### Where the indices come from

SLH-DSA has no counter. Besides `PK.root`, its public key holds a public seed, `PK.seed`. That seed enters many hash calls to provide domain separation between key pairs (§3, §9.1). SEED plays the same part in RFC 8391, where it generates every hash key and bitmask (§4.2.2).

Algorithm 19 (§9.2) computes a randomiser $$R$$ with a PRF keyed by `SK.prf`. In the default *hedged* variant, the PRF input includes a fresh random value, which FIPS 205 recommends where side-channel attacks are a concern; in the deterministic variant, `PK.seed` takes its place (§9.2). Algorithm 19 then hashes $$R$$, `PK.seed`, `PK.root` and the message into an $$m$$-byte digest, which it cuts into three parts:

- the first $$\lceil k a / 8 \rceil$$ bytes, the digest $$\mathit{md}$$ that FORS signs;
- the next $$\lceil (h - h') / 8 \rceil$$ bytes, reduced modulo $$2^{h - h'}$$, the index $$\mathit{idx_{tree}}$$ of the bottom XMSS tree;
- the next $$\lceil h' / 8 \rceil$$ bytes, reduced modulo $$2^{h'}$$, the index $$\mathit{idx_{leaf}}$$ of the WOTS+ key in that tree, which is also the FORS key it signs.

For SLH-DSA-128s, with $$k = 14$$, $$a = 12$$, $$h = 63$$, $$d = 7$$ and $$h' = 9$$, the three parts take $$21 + 7 + 2 = 30$$ bytes, the value $$m = 30$$ of FIPS 205 Table 2. The layout below reads from left to right, in byte order:

```mermaid
flowchart LR
    subgraph DIG["SLH-DSA-128s digest, m = 30 bytes"]
        direction LR
        P1["Bytes 0 to 20: md, 21 bytes = 14 x 12 bits, signed by FORS"] --> P2["Bytes 21 to 27: idx_tree, 7 bytes, reduced mod 2^54"]
        P2 --> P3["Bytes 28 and 29: idx_leaf, 2 bytes, reduced mod 2^9"]
    end
```

The signer then signs $$\mathit{md}$$ with the selected FORS key, recomputes the FORS public key from that signature, and signs it with `ht_sign`. The next diagram follows the same steps.

```mermaid
flowchart TB
    M["Message M and randomiser R"] --> D["Digest = H_msg(R, PK.seed, PK.root, M)"]
    D --> MD["md: first part"]
    D --> IT["idx_tree: second part"]
    D --> IL["idx_leaf: third part"]
    IT --> FK["FORS key pair at (idx_tree, idx_leaf)"]
    IL --> FK
    MD --> FS["FORS signature of md"]
    FK --> FS
    FS --> FPK["FORS public key, recomputed"]
    FPK --> HT["ht_sign: d XMSS signatures, layer 0 to d - 1"]
    HT --> ROOT["Chain ends at PK.root"]
```

### Why no state is needed

The index split is the same as in XMSS^MT, but SLH-DSA makes two design choices: the indices come from the message digest instead of a counter, and the digest is signed by a few-time FORS key instead of a WOTS+ key. With the first choice, the same leaf can be selected twice by two different messages. SLH-DSA tolerates this through one consequence and one property:

- **Consequence: no WOTS+ key ever signs two different values.** A key above the bottom layer signs the root of one tree of the layer below, and a bottom key signs the public key of the FORS key pair at its own address. All these keys are generated from `SK.seed` and their address, so every signature that selects a leaf recomputes the same roots and the same FORS public key.
- **Property of the second choice: only FORS signs varying data, the message digests**, and FORS is a few-time scheme whose security degrades gradually when its key is selected again.

This argument is derived from the WOTS+, XMSS, hypertree, FORS and signing algorithms that FIPS 205 specifies in Sections 5 to 9, and is not stated as such by the standard. The parameter sets are designed for at most $$2^{64}$$ signatures per key pair, which FIPS 205 illustrates as over 58 years at ten billion signatures per second (§11, footnote 22).

### The parameter sets

FIPS 205 approves six sets of values for $$n$$, $$\mathit{lg_w}$$, $$h$$, $$d$$, $$k$$ and $$a$$, each with a SHA2 and a SHAKE instantiation (§11, Table 2). Every set uses $$\mathit{lg_w} = 4$$ bits per hash chain, that is $$w = 16$$, so Equation 5.4 gives $$\mathit{len} = 2n + 3$$. The sizes below are recomputed from these values and match Table 2. For 128s, a 16-byte randomiser, a FORS signature of $$14 \cdot 13 \cdot 16 = 2{,}912$$ bytes and a hypertree part of 4,928 bytes add up to 7,856 bytes.

| Parameter set | n | h | d | h' | k | a | Hypertree part (bytes) | Whole signature (bytes) | Top-tree leaves at key generation |
|---|---|---|---|---|---|---|---|---|---|
| SLH-DSA-*-128s | 16 | 63 | 7 | 9 | 14 | 12 | 4,928 | 7,856 | 512 |
| SLH-DSA-*-128f | 16 | 66 | 22 | 3 | 33 | 6 | 13,376 | 17,088 | 8 |
| SLH-DSA-*-192s | 24 | 63 | 7 | 9 | 17 | 14 | 10,080 | 16,224 | 512 |
| SLH-DSA-*-192f | 24 | 66 | 22 | 3 | 33 | 8 | 28,512 | 35,664 | 8 |
| SLH-DSA-*-256s | 32 | 64 | 8 | 8 | 22 | 14 | 19,200 | 29,792 | 256 |
| SLH-DSA-*-256f | 32 | 68 | 17 | 4 | 35 | 9 | 38,624 | 49,856 | 16 |

The asterisk stands for SHA2 or SHAKE, which share the numbers. Two observations follow from the table:

- **Key generation computes only the top tree**, so SLH-DSA-128s computes $$2^9 = 512$$ WOTS+ keys where a single XMSS tree of height 63 would need $$2^{63}$$.
- **The *s* and *f* sets trade signing time for size.** FIPS 205 designs the *s* sets for relatively small signatures and the *f* sets for relatively fast signing (§11). The few tall trees of the *s* sets keep the hypertree part short; the many short trees of the *f* sets make it long but cheap to compute. A stateless signer keeps no traversal data between signatures, so each XMSS signature recomputes the authentication path of its layer from the leaves (Algorithm 10), where the BDS algorithm of XMSS^MT keeps a state. That is about $$2^{h'}$$ WOTS+ public keys per layer, so $$d \cdot 2^{h'}$$ in total: $$7 \cdot 2^9 = 3{,}584$$ WOTS+ public keys for 128s and $$22 \cdot 2^3 = 176$$ for 128f. These counts are in WOTS+ public keys, not in calls to F and H like the RFC tables, so the two cannot be compared directly. They are derived from the algorithm and leave FORS out.

## Why the Layers Exist: Cost, Size, Budget and State

The three constructions compare as follows, from the sources above:

| | XMSS | XMSS^MT | SLH-DSA hypertree |
|---|---|---|---|
| Trees | one, height $$h$$ | $$d$$ layers, height $$h'$$ | $$d$$ layers, height $$h'$$, FORS keys below |
| Key generation computes | $$2^h$$ WOTS+ keys | $$2^{h'}$$ WOTS+ public keys of the top tree (Algorithm 15); one tree of $$2^{h'}$$ keys per layer in the RFC figures, by this article's reading | $$2^{h'}$$ WOTS+ public keys of the top tree (Algorithm 18) |
| Signature contains | index, randomiser, 1 WOTS+ signature, $$h$$ path nodes | index, randomiser, $$d$$ WOTS+ signatures, $$h$$ path nodes | randomiser, FORS signature, $$d$$ WOTS+ signatures, $$h$$ path nodes |
| Signatures per key | $$2^h$$ | $$2^h$$ | up to $$2^{64}$$ for the sets of FIPS 205 Table 2 |
| Bottom key selected by | a counter | a counter | the message digest |
| State | one index, updated at every signature | one index over all bottom keys, updated at every signature | none |

The hypertree answers the key generation problem: a signature budget of $$2^h$$ no longer requires computing $$2^h$$ leaves up front, and the price is one WOTS+ signature per layer. It does not by itself remove the state. XMSS^MT still selects its bottom key with a counter, and only the two further choices of SLH-DSA, the digest-selected index and the few-time FORS key, remove it.

## Statefulness in Practice

For XMSS and XMSS^MT, the state is the index in the private key, and the RFC places the burden on the application. It allows partial private keys and copies, for load balancing or delegation, but "applications MUST establish means that guarantee that each index, and thereby each WOTS+ key pair, is used to sign only a single message" (§4.1.12, §4.2.7). Together with the rule that the private key is updated before the signature is output (§4.1.9), this is what a stateful deployment has to engineer.

The [QRL article]({{site.url_complet}}/2026/12/04/qrl-quantum-resistant-ledger-code-audit/) describes such a deployment, the v1 mainnet of the Quantum Resistant Ledger. As that article reports from the library's code:

- **One XMSS key per address.** QRL v1 uses its own XMSS variant, designed before RFC 8391. The address encodes a single tree height, the public key is that tree's root and public seed, and a signature carries a 4-byte index and an authentication path of $$h$$ nodes: the single-tree format of XMSS, not XMSS^MT.
- **Height as budget.** The height is even, from 4 to 30, and signing uses the BDS algorithm. An address can sign $$2^h$$ times, after which it can no longer sign; its signatures take $$2{,}180 + 32h$$ bytes, which is the RFC formula with $$n = 32$$ and $$\mathit{len} = 67$$.
- **The caller keeps the state.** The library exposes the index, and persisting it after each signature is the caller's job. The article shows three ways an index repeats: a crash before the new index is persisted, the restore of an old backup, and a second signer working on a copy of the key.
- **Tracking outside the library.** The QRL article cites a QRL note of 1 July 2025 that mentions "a bitfield and functions to automate slave trees" for tracking spent one-time keys on v1. The note defines neither mechanism, and neither is part of the library that article read.

## Conclusion

A hypertree in RFC 8391 and FIPS 205 is a tree of XMSS trees: the root of each tree is signed by one WOTS+ key of the tree above. The construction answers the key generation cost of a tall Merkle tree, and SLH-DSA adds two choices that remove the state.

- **XMSS** places $$2^h$$ WOTS+ keys, compressed by L-trees, under one root. A signature carries a 4-byte index, a randomiser, a WOTS+ signature and $$h$$ authentication nodes; key generation computes all $$2^h$$ keys, and the index must never repeat.
- **XMSS^MT** stacks $$d$$ layers of trees of height $$h' = h/d$$. The index splits into a tree and a leaf, and each layer signs the root of the tree used below it, so a signature holds $$d$$ reduced XMSS signatures and verification compares only the top root with the public key.
- **The trade-off** is exponential on key generation and linear on size: the budget stays $$2^h$$, the authentication paths still total $$h$$ nodes, and each layer adds one WOTS+ signature. The default XMSSMT-SHA2_60/3_256 signs $$2^{60}$$ messages with 8,392-byte signatures.
- **SLH-DSA** uses 7 to 22 layers, a total height of 63 to 68 and FORS keys at the bottom, addressed through ADRS. The tree and leaf indices are cut from the message digest, every WOTS+ key signs a fixed value (derived from the algorithms, see Gaps), and only the few-time FORS key signs the digest, which makes the scheme stateless; its parameter sets are designed for up to $$2^{64}$$ signatures per key pair.
- **In deployments**, the stateful schemes depend on the application to keep the index unique, as QRL v1 does with one XMSS tree per address.

The diagram summarises the Conclusion: the key generation cost of one tall tree leads to the layers of XMSS^MT, which keep the counter and its state, and SLH-DSA reuses the layers with two further choices that remove the state.

```mermaid
flowchart TB
    XMSS["XMSS: 2^h WOTS+ keys under one root<br/>key generation computes all 2^h keys"] -->|"key generation cost"| MT["XMSS^MT: d layers of height h/d<br/>index split into tree and leaf"]
    MT --> TRADE["Budget stays 2^h, paths still total h nodes<br/>one more WOTS+ signature per layer"]
    TRADE --> DEF["Default XMSSMT-SHA2_60/3_256<br/>2^60 messages, 8,392-byte signatures"]
    XMSS -->|"counter selects the key"| STATE["Stateful: the index must never repeat"]
    MT -->|"counter selects the bottom key"| STATE
    STATE --> DEP["Deployments: the application keeps the index unique<br/>QRL v1, one XMSS tree per address"]
    MT -->|"same layers"| SLH["SLH-DSA: 7 to 22 layers, total height 63 to 68<br/>FORS keys at the bottom, ADRS"]
    SLH --> DIG["Tree and leaf indices cut from the message digest"]
    SLH --> FIX["Every WOTS+ key signs a fixed value<br/>derived from the algorithms"]
    SLH --> FORS["Only the few-time FORS key signs the digest"]
    DIG --> NOSTATE["Stateless, designed for up to 2^64 signatures per key pair"]
    FIX --> NOSTATE
    FORS --> NOSTATE
```

![Mindmap of the XMSS hypertree construction covering single-tree XMSS, the XMSS^MT layers and index split, the RFC 8391 parameter trade-offs, the SLH-DSA hypertree with FORS and addresses, and statefulness]({{site.url_complet}}/assets/article/cryptographie/post-quantum/2026-12-04-xmss-hypertree-construction-xmss-mt-slh-dsa-mindmap.png)

## Annex

### Key Terms

The table defines the structures and parameters the article uses, from the hypertree itself to the FIPS 205 address and parameter-set vocabulary.

| Term | Definition |
|------|------------|
| **Hypertree (hash-based signatures)** | The name RFC 8391 and FIPS 205 give to a tree of XMSS trees arranged in $$d$$ layers, whose top root is the public key. |
| **XMSS** | The eXtended Merkle Signature Scheme of RFC 8391: one Merkle tree of height $$h$$ whose $$2^h$$ leaves are compressed WOTS+ public keys and whose root is the public key; stateful. |
| **XMSS^MT** | The multi-tree variant of XMSS in RFC 8391: $$d$$ layers of XMSS trees of height $$h' = h/d$$, each tree's root signed by a WOTS+ key of the layer above; stateful. |
| **WOTS+** | The Winternitz one-time signature scheme used by XMSS and SLH-DSA; each key may sign a single message. Its parameter $$\mathit{lg_w}$$ is the number of bits per hash chain, with $$w = 2^{\mathit{lg_w}}$$. |
| **L-tree** | The unbalanced binary hash tree that compresses a WOTS+ public key of $$\mathit{len}$$ values into one $$n$$-byte leaf of the XMSS tree. |
| **Authentication path** | The sibling nodes, one per level, that let a verifier recompute a Merkle root from a leaf. |
| **Index split** | The division of the XMSS^MT or SLH-DSA index into a tree index (high bits) and a leaf index (low $$h'$$ bits), repeated on each layer. |
| **Reduced XMSS signature** | One layer's part of an XMSS^MT signature: a WOTS+ signature and an authentication path, without index or randomiser. |
| **F and H** | The keyed hash functions of RFC 8391: F is iterated in the WOTS+ hash chains, H hashes two child nodes into their parent. |
| **BDS algorithm** | The tree-traversal algorithm [BDS08] for computing authentication paths that the RFC's runtime tables assume. |
| **FORS** | Forest Of Random Subsets, the few-time signature scheme of SLH-DSA: $$k$$ Merkle trees of height $$a$$ whose roots form one public key, signed by a bottom WOTS+ key of the hypertree. |
| **ADRS** | The 32-byte address of FIPS 205: layer address, tree address, type and type-specific words, which locate every hash call in the hypertree. |
| ***s* and *f* sets** | The SLH-DSA parameter sets designed for relatively small signatures (*s*) or relatively fast signing (*f*). |
| **Stateful and stateless** | A stateful scheme updates a record of spent one-time keys at every signature (XMSS, XMSS^MT); a stateless one selects keys without such a record (SLH-DSA). |

## Frequently Asked Questions

**Q: What do RFC 8391 and FIPS 205 mean by a hypertree?**

A tree whose nodes are XMSS trees: $$d$$ layers, a single tree on top whose root is the public key, and below it trees whose roots are each signed by a WOTS+ key of the layer above. RFC 8391 calls XMSS^MT's structure "a so-called hypertree", and FIPS 205 defines "a hypertree is a tree of XMSS trees". Neither document refers to hypergraphs.

**Q: In XMSS^MT, which WOTS+ keys sign a message with index 5 when h = 3 and d = 3?**

Each layer takes the low bit of the current tree index as the leaf and the remaining bits as the next tree index. Index 5 is $$101$$: bottom tree 2 and leaf 1 sign the digest, layer-1 tree 1 and leaf 0 sign the root of bottom tree 2, and the top tree's leaf 1 signs the root of layer-1 tree 1.

**Q: In XMSS^MT, what does increasing the number of layers d change, for a fixed height h?**

The number of signatures stays $$2^h$$. Algorithm 15 computes the public keys of the top tree only, $$2^{h'}$$ WOTS+ public keys instead of $$2^h$$, and the RFC's key generation figures, which by this article's reading count one tree of height $$h'$$ per layer, still fall exponentially with $$d$$.

The signature grows by one WOTS+ signature per layer, $$\mathit{len} \cdot n = 2{,}144$$ bytes for the SHA2-256 sets. For $$h = 20$$, going from one layer to two divides the key generation count by about $$512 = 2^{20} / (2 \cdot 2^{10})$$ and takes the signature from 2,820 to 4,963 bytes. In the RFC tables, signing does not become faster than for one tree of height $$h'$$: 7,227 calls for 20/2 against 5,725 for XMSS-SHA2_10_256.

**Q: XMSS^MT and SLH-DSA both use a hypertree. Why is only SLH-DSA stateless?**

The hypertree only solves key generation. XMSS^MT still signs messages with one-time WOTS+ keys chosen by a counter, so the signer must store the counter and never reuse an index. SLH-DSA makes two design choices, which have one consequence:

- the tree and leaf indices come from the randomised message digest, not from a counter;
- the message digest is signed by a few-time FORS key, whose security degrades gradually when it is selected again;
- as a consequence, derived from the algorithms (see Gaps), every WOTS+ key signs a fixed value, a tree root or the public key of the FORS key pair at its address, so selecting a leaf again never makes a WOTS+ key sign a second value.

Its parameter sets are designed for up to $$2^{64}$$ signatures per key pair.

**Q: How many WOTS+ keys does SLH-DSA-128s compute at key generation, and what would a single XMSS tree need?**

Key generation computes only the top XMSS tree, of height $$h' = 9$$, so $$2^9 = 512$$ WOTS+ keys. A single tree carrying the same $$2^{63}$$ bottom keys would have height 63 and need all $$2^{63}$$ keys before its root is known, which FIPS 205 calls not feasible.

**Q: How large is an SLH-DSA-128s signature, and where does each byte come from?**

7,856 bytes: a 16-byte randomiser; a FORS signature of $$k(1 + a) \cdot n = 14 \cdot 13 \cdot 16 = 2{,}912$$ bytes; and a hypertree signature of $$(h + d \cdot \mathit{len}) \cdot n = (63 + 7 \cdot 35) \cdot 16 = 4{,}928$$ bytes, made of 7 XMSS signatures of $$(9 + 35) \cdot 16 = 704$$ bytes.

**Q: Why must an XMSS signer update the private key before releasing a signature?**

The private key holds the index of the next unused WOTS+ key. If a signature left the signer before the index was saved, a crash or restart would leave the old index in place, and the next message would be signed with the same one-time key. RFC 8391 therefore states that an implementation must not output the signature before the private key is updated (§4.1.9).

## Gaps

The following points are not settled by the sources read for this article.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| XMSS^MT and its distributed signature generation come from [HRB13], and the time-memory trade-offs of §4.2.4 from [Huelsing13a]; neither was read. | The article does not explain why the signing costs of RFC 8391 Tables 3 and 5 depend on $$h'$$ only, why 20/2 signs in 7,227 calls against 5,725 for XMSS of height 10 while §5.4.1 speaks of "d-times the speed", why the key generation figures count one tree per layer where Algorithm 15 builds one tree, or what the costs would be without BDS. | [HRB13] and [Huelsing13a], listed in the References, and the other references of [RFC 8391](https://datatracker.ietf.org/doc/html/rfc8391). |
| [NIST SP 800-208](https://csrc.nist.gov/pubs/sp/800/208/final) was not read, and the differences that FIPS 205 (§3, footnote 2) notes between its WOTS+ and XMSS components and those of RFC 8391 and SP 800-208 were not compared. | SP 800-208 approves a subset of the RFC 8391 parameter sets with its own changes, so the RFC tables may not match the approved list. | The XMSS^MT section and parameter tables of SP 800-208, and the WOTS+ and XMSS sections of FIPS 205 and RFC 8391 side by side. |
| The signing cost of about $$d \cdot 2^{h'}$$ WOTS+ public keys is derived from Algorithm 10 of [FIPS 205](https://csrc.nist.gov/pubs/fips/205/final), ignores FORS, and assumes no caching. | Implementations that cache subtrees sign faster than this count suggests. | Benchmarks of SLH-DSA implementations and the SPHINCS+ submission documents. |
| The statement that every WOTS+ key of SLH-DSA always signs the same value, a root or a FORS public key, is derived from the deterministic algorithms and the address scheme, not quoted from FIPS 205. | It is the article's explanation of why SLH-DSA needs no state. | FIPS 205, Sections 5 to 9, and the security analysis it cites. |
| How fast the security of a FORS key degrades with the number of times it is selected is not quantified in the sources read; FIPS 205 (§8) only says that it degrades gradually. | The bound of $$2^{64}$$ signatures per key pair rests on that analysis. | The security analysis cited by FIPS 205 and the SPHINCS+ submission documents. |
| The QRL v1 details come from the QRL article on this site, not from a new reading of its code, and the "bitfield" and "slave trees" of QRL's July 2025 note are not defined in the sources read. | The heights, the signature size and the index handling are those of the commit that article pinned; what v1 wallets and nodes enforce on top of the library is unknown. | The go-qrllib revision cited in the [QRL article]({{site.url_complet}}/2026/12/04/qrl-quantum-resistant-ledger-code-audit/). |

## References

### Specifications

- [RFC 8391 - XMSS: eXtended Merkle Signature Scheme (May 2018)](https://datatracker.ietf.org/doc/html/rfc8391): XMSS §4.1, XMSS^MT §4.2, parameter sets §5
- [NIST FIPS 205 - Stateless Hash-Based Digital Signature Standard (August 2024)](https://csrc.nist.gov/pubs/fips/205/final): overview §3, addresses §4.2, XMSS §6, hypertree §7, FORS §8, signing §9, parameter sets §11

### Papers cited by RFC 8391

These papers were not read for this article; the entries follow the RFC's reference list.

- [BDS08] J. Buchmann, E. Dahmen and M. Schneider, "Merkle Tree Traversal Revisited", Post-Quantum Cryptography, LNCS 5299, 2008, [DOI 10.1007/978-3-540-88403-3_5](https://doi.org/10.1007/978-3-540-88403-3_5)
- [HRB13] A. Hülsing, L. Rausch and J. Buchmann, "Optimal Parameters for XMSS^MT", CD-ARES, LNCS 8128, 2013, [DOI 10.1007/978-3-642-40588-4_14](https://doi.org/10.1007/978-3-642-40588-4_14)
- [Huelsing13a] A. Hülsing, "Practical Forward Secure Signatures using Minimal Security Assumptions", PhD thesis, TU Darmstadt, 2013, [tuprints.ulb.tu-darmstadt.de/3651](http://tuprints.ulb.tu-darmstadt.de/3651/1/Thesis.pdf)

### Related articles

- [Hypergraphs and Hypertrees - From Acyclic Hypergraphs to the XMSS and SLH-DSA Hypertree]({{site.url_complet}}/2025/11/25/hypergraph-hypertree/)
- [Winternitz One-Time Signature(OTS)]({{site.url_complet}}/2024/05/30/winternitz-signature-scheme/)
- [SLH-DSA — The Stateless Hash-Based Signature Standard (FIPS 205)]({{site.url_complet}}/2026/06/29/slh-dsa-fips-205-hash-based-signatures/)
- [Merkle Tree Variants - What Each Design Changes and Why]({{site.url_complet}}/2026/12/03/merkle-tree-variants-glossary/)
- [How the Quantum Resistant Ledger Signs - Its Wallet Code and Trail of Bits Audit]({{site.url_complet}}/2026/12/04/qrl-quantum-resistant-ledger-code-audit/)

### Tooling

- [Claude Code](https://claude.com/product/claude-code)
