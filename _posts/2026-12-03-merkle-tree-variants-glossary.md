---
layout: post
title: "Merkle Tree Variants - What Each Design Changes and Why"
date:   2026-12-03
last_modified_at: 2026-12-29
isMermaid: true
lang: en
locale: en-GB
categories: cryptography blockchain
tags: merkle-tree cryptography blockchain ethereum hash-function glossary key-terms
description: A layered glossary of Merkle tree variants, from Merkle's 1979 signatures to Verkle and binary trees, with what each design changes and why.
image: /assets/article/cryptographie/merkle-tree/2026-12-03-merkle-tree-variants-glossary-mindmap.png
---

A Merkle tree commits to many items with one hash, and lets anyone check one item against that hash with a short proof. The idea is from 1979, and it now sits under Bitcoin blocks, Certificate Transparency logs, git repositories, IPFS, Ethereum's state, Zcash's shielded pools and the BLAKE3 hash function. None of these systems uses quite the same tree. Each one changes how children are grouped, the encoding of a node, what a leaf may hold or how the tree is updated, because each one has a different job: signing, logging, syncing replicas, proving absence, or fitting inside a zero-knowledge circuit.

The obstacle is that each variant arrives with its own vocabulary, and the same words shift meaning between them. This article is a term list rather than a walkthrough: thirty terms in three levels, each entry standalone. The beginner level names the parts every tree shares; the intermediate level holds the mechanisms and the classic variants; the advanced level covers absence proofs, concurrency and the trees proposed for Ethereum. Fifteen of the entries are variants, and each of those says what it changes compared with the plain tree and why.

Afterwards you should be able to recognise which variant a protocol uses and what its proofs can and cannot show. The article defines; it does not walk through one implementation. The narrative articles linked from the entries do that for logs, Solidity proofs and Ethereum's state.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## Beginner — the parts every tree shares

These terms name the objects that every variant below is built from. None of them needs anything else in the article.

### Cryptographic hash function

A function that maps an input of any length to a short output of fixed length, the digest, such that finding two inputs with the same digest, or an input that gives a chosen digest, is computationally infeasible.

Every tree in this article is built from one, and the choice decides where the tree can be computed cheaply. Bitcoin uses double SHA-256, Certificate Transparency SHA-256, Ethereum's state Keccak-256 and git SHA-1. A tree that is checked inside a zero-knowledge proof needs a hash that is cheap there: Zcash moved its note trees from SHA-256 compression in Sprout to Pedersen hashes in Sapling and Sinsemilla in Orchard, and EIP-7864 asks for a hash with "efficient implementations both out and in circuits".

### Merkle tree

A tree of hashes in which each bottom node holds one data item or its hash, and each node above holds the hash of its children's hashes, so that the single hash at the top depends on every item.

The idea is Ralph Merkle's, from 1979. Changing one item changes every hash on its way to the top, which is what lets the top hash stand in for the whole set. The variants below keep this rule and change how nodes are grouped, how they are encoded, or what they store.

### Leaf

A bottom node of a Merkle tree, holding one data item or its hash.

How the item is encoded before hashing is part of the design, not a detail. A leaf whose bytes can be read as something else, such as two hashes side by side, is the starting point of several attacks in the intermediate and advanced levels, beginning with the one under [domain separation](#domain-separation). Trees with a fixed place for every leaf, such as the [incremental](#incremental-merkle-tree) and [sparse](#sparse-merkle-tree) trees, also need a value for a leaf that holds nothing yet, and that value must be one no real item can produce.

### Inner node

A node above the leaves, whose hash is computed from the hashes of its children.

The Zcash specification calls it an internal node and the BLAKE3 specification a parent node. In a binary tree with 32-byte hashes, the input of an inner node is 64 bytes: the left child's hash followed by the right child's. That fixed format matters, because a 64-byte leaf looks exactly the same, which is why [domain separation](#domain-separation) exists.

### Merkle root

The hash at the top of a Merkle tree, the one value a verifier needs to hold in order to check any item.

Merkle's 1979 paper makes the point with its own numbers: the root "is only 100 bits, so it can be conveniently stored". A root is only as trustworthy as the way the verifier obtained it, for example signed by a log operator, inside a block header, or published as a public key. A proof that checks against a root the verifier should not trust proves nothing.

### Inclusion proof

The list of sibling hashes on the path from one leaf to the root, which lets a verifier recompute the root from that leaf alone and compare it with the root it trusts.

Merkle called it the authentication path; RFC 9162 calls it an inclusion proof. For a binary tree of n leaves it holds about log2(n) hashes. Merkle's own example authenticates item 5 of 8 by sending the item and three hashes: those of item 6, of items 7 and 8, and of items 1 to 4.

In the diagram, the verifier hashes the blue nodes from item 5 upwards, and the proof supplies the three orange siblings.

```mermaid
flowchart TD
    R["root: H of items 1-8"] --> A["H of items 1-4"]
    R --> B["H of items 5-8"]
    A --> C["H of items 1-2"]
    A --> D["H of items 3-4"]
    B --> E["inner node: H of items 5-6"]
    B --> F["H of items 7-8"]
    C --> L1["item 1"]
    C --> L2["item 2"]
    D --> L3["item 3"]
    D --> L4["item 4"]
    E --> L5["leaf: item 5"]
    E --> L6["item 6"]
    F --> L7["item 7"]
    F --> L8["item 8"]
    classDef path fill:#56B4E9,stroke:#0072B2,color:#000
    classDef sib fill:#E69F00,stroke:#8a5a00,color:#000
    class R,B,E,L5 path
    class A,F,L6 sib
```

### Arity

The number of children each inner node has.

Most trees are binary. Ethereum's Merkle Patricia trie has 16 children per branch, and a Verkle tree 256. Higher arity gives shorter paths, but every step of a proof must then carry the other children of the node.

For 2^32 entries, EIP-7864 counts 3,840 bytes for a hexary tree: 8 levels, each carrying 15 sibling hashes of 32 bytes. The same count for a binary tree gives 32 levels with one sibling each, 1,024 bytes. [Verkle trees](#verkle-tree) avoid this cost by not sending the siblings.

### Tree authentication

Variant 1, Merkle, 1979. The original use of the tree: a signer publishes one root, and each leaf is the public key of a one-time signature, so a single published value authenticates many signatures.

In the Lamport-Diffie scheme Merkle builds on, made from a one-way function alone, a signature reveals secret values behind the public key, so each key "can only be used to sign one message". A signer needs many, and the verifier cannot store them all. The signer sends the one-time key with its [inclusion proof](#inclusion-proof), and the verifier, who "knows R, the root of the authentication tree, by prior arrangement", checks it. The standardised hash-based signature SLH-DSA still builds on this idea.

### Content addressing

Naming a piece of data by the hash of its content instead of by where it is stored.

The IPFS documentation defines it as "identifying a data object (like a Merkle DAG node) by the value of its hash". The name then verifies the data: whoever fetches the bytes can hash them and compare. Identical objects get identical names, so a store can keep one copy of each. IPFS names data with content identifiers (CIDs); git names every object by a SHA-1 hash.

### Append-only log

A sequence of records to which entries are only ever added at the end, never changed or removed.

Built as a Merkle tree, such a log can prove two things: that an entry is in it, and that a later version only added entries to an earlier one. Certificate Transparency logs TLS certificates this way, and Sigstore's Rekor logs the metadata of software supply chains, such as signatures. The log's operator is not trusted to keep the promise; the proofs are what check it.

## Intermediate — the mechanisms and the classic variants

These terms assume the beginner level. They cover how a tree is made unambiguous and the variants built for logs, replicas, shielded payments, version control and hashing itself.

### Domain separation

Making hashes computed for different purposes impossible to confuse, by giving each purpose a distinct input format, usually a prefix byte.

RFC 9162 hashes a [leaf](#leaf) as `H(0x00 || d)` and an [inner node](#inner-node) as `H(0x01 || left || right)`, and states that "this domain separation is required to give second preimage resistance". Without the prefixes, a tree with one 64-byte leaf equal to `H(a) || H(b)` has the same root as the two-leaf tree `[a, b]`, so a proof can stop one level early: the verifier accepts the 64-byte string `H(a) || H(b)` as an item, although it was never in the list. [Auditing Merkle Proofs in Solidity]({{site.url_complet}}/2026/12/02/merkle-proofs-solidity-airdrop-audit/) shows the same attack on OpenZeppelin's `MerkleProof`, and the [verification script](https://github.com/rya-sge/access-denied/tree/master/verification/merkle-tree-variants-glossary) reproduces both cases.

### RFC 9162 Merkle Tree Hash

Variant 2, RFC 9162, 2021. The tree of Certificate Transparency version 2: leaves in order, split at the largest power of two below the number of leaves, with [domain separation](#domain-separation) between leaves and nodes.

MTH(D) is the Merkle Tree Hash of a list D of entries, and D[0:k] its first k entries. One entry d hashes to `H(0x00 || d)`; for n > 1, with k the largest power of two smaller than n, the root is `H(0x01 || MTH(D[0:k]) || MTH(D[k:n]))`. Seven leaves split 4 + 3, and the 3 split again 2 + 1. Nothing is padded or duplicated, and the tree need not be balanced. When the log grows from 4 to 7 leaves, the first four stay a complete left subtree with the same hash, and so does every complete left subtree.

### Consistency proof

A proof that a tree of m leaves is a prefix of a tree of n leaves, which shows that the newer root was obtained only by appending.

It is what turns an [append-only log](#append-only-log) from a promise into something a client checks. RFC 9162 bounds it at ⌈log2(n)⌉ + 1 hashes; for its seven-leaf example, the proof from four leaves is a single hash, because those four form the complete left subtree of the seven-leaf tree and only the right side's hash is missing. Three leaves form no complete subtree, and their proof takes four hashes. The [Certificate Transparency article]({{site.url_complet}}/2026/12/02/certificate-transparency-sigstore-log-honesty/) draws both proofs.

Crosby and Wallach call the same object an incremental proof. A new root without one says nothing about the old entries.

### Anti-entropy tree

Variant 3, Dynamo, 2007. A Merkle tree used to find which keys differ between two replicas, not to prove anything to a distrustful party.

Each Dynamo node "maintains a separate Merkle tree for each key range". Two nodes exchange roots; if they differ, they exchange children and descend only into the branches that differ, down to the keys that are "out of sync". The change is the purpose: Dynamo runs in one administrative domain where "all nodes are assumed to be trusted", so the tree saves bandwidth and disk reads rather than defending against forgery. Its cost is that trees must be recomputed when a node joins or leaves and key ranges move, which Dynamo later reduced with a refined partitioning scheme.

### Merkle Mountain Range (MMR)

Variant 4, Peter Todd, OpenTimestamps. An append-only forest of perfect binary trees, the "mountains", whose sizes are the powers of two that add up to the number of leaves, joined into one digest by "bagging the peaks".

Appending a leaf only merges mountains of equal size, so no existing node ever changes. Thirteen leaves form mountains of 8, 4 and 1. Bagging the peaks means hashing the list of mountain tops into a single root that a notary can sign. A leaf is proven by its path up its mountain to the peak, then through the bagged peaks to that root, a path that "scale[s] by log2(n)". Sui commits each package's stream of authenticated events to an MMR, one leaf per consensus commit.

### Incremental Merkle tree

Variant 5, Zcash. A fixed-depth tree filled from left to right, with every unused leaf holding a reserved "uncommitted" value that no real leaf can equal (in Sprout, only with negligible probability).

Fixed depth gives every proof the same size, as a zero-knowledge circuit needs. A shielded spend proves its note against an anchor, a past root, chosen before anyone knows the block: "it is not known where it will eventually appear in a mined block". Sapling and Orchard accept only block-boundary roots; Sprout also accepts one left by an earlier transfer in the same transaction. Sapling and Orchard leaves are curve-point coordinates, so a non-coordinate never occurs:

| Pool | Depth | Uncommitted leaf |
|---|---|---|
| Sprout | 29 | all zeros |
| Sapling | 32 | 1, no Jubjub point's coordinate |
| Orchard | 32 | 2, no Pallas point's coordinate |

### Merkle DAG

Variant 6, IPFS. A directed acyclic graph in which each node is identified by the hash of its payload and of its children's identifiers.

It drops the tree's structural rules: the IPFS documentation notes "there are no balance requirements, and every node can carry a payload", and "a node can have several parents". It can only be built from the leaves up, because a parent needs its children's identifiers first. Two nodes with the same identifier represent the same subgraph, which is what makes deduplication and sync cheap. This is [content addressing](#content-addressing) applied to a whole graph.

### Git object graph

Variant 7, git. Git's Merkle DAG: every blob, tree and commit is stored under the SHA-1 hash of a header naming its type and size, followed by its content.

A tree object lists, for each entry, "the SHA-1 hash of a blob or subtree with its associated mode, type, and filename"; a commit names one top-level tree and its parent commits. The type header keeps a blob from being read as a tree, a form of [domain separation](#domain-separation). The blob holding `what is up, doc?` is named `bd9dbf5aae1a3862dd1526723246b20206e5fc37`, the SHA-1 of `blob 16\0what is up, doc?`, where 16 is the content's length in bytes and `\0` a zero byte.

### Merkle Patricia trie (MPT)

Variant 8, Ethereum. Ethereum's key-value tree: a radix-16 trie over hashed keys, with branch, extension and leaf nodes, each encoded in RLP (Recursive Length Prefix, Ethereum's serialisation) and referenced by its Keccak-256 hash.

A branch has 16 child slots, one per nibble (four bits), plus a value; an extension holds a run of nibbles that keys below it share and points to one child; a leaf holds the rest of the key and the value. The path to a value is the key itself, so a proof of absence follows the key until it meets an empty slot, an extension whose nibbles differ from the key's, or a leaf for another key.

The state trie's key is the hash of an address, and each account holds the root of its own storage trie. Nodes shorter than 32 bytes are embedded in their parent. The [eth_getProof article]({{site.url_complet}}/2026/12/02/eth-getproof-state-verification-step-by-step/) walks a real proof.

### BLAKE3 tree mode

Variant 9, BLAKE3, 2020. A hash function that is itself a Merkle tree: the input is cut into 1,024-byte chunks that form the leaves, and the hash is the root.

The left subtree holds the largest power-of-two number of chunks that leaves at least one chunk on the right, which is the [RFC 9162 split](#rfc-9162-merkle-tree-hash) applied to chunks. Flags (`CHUNK_START`, `CHUNK_END`, `PARENT`, `ROOT`) mark each call of the compression function as chunk, parent or root work, a form of [domain separation](#domain-separation), and each chunk's index enters its computation, so its position is bound. It also enables "verified streaming": checking each chunk of a download as it arrives.

## Advanced — absence, concurrency and the next Ethereum trees

These terms assume the intermediate level. They cover a historic pitfall, proofs that something is absent, trees with many writers, and the proposals to replace Ethereum's trie.

### Last-node duplication (CVE-2012-2459)

Bitcoin's rule of copying the last hash at a level with an odd number of nodes, which lets two different transaction lists share one Merkle root. Bitcoin's tree is the baseline the variants are compared with, not a numbered variant.

Bitcoin Core's source carries the warning: lists `[1,2,3,4,5,6]` and `[1,2,3,4,5,6,5,6]` "result in the same root hash". The padded block fails validation, yet it has the same Merkle root, and so the same block hash, as the valid one. A node that marked that block hash as permanently invalid would then reject the real block. Bitcoin detects the duplicated pair instead of fixing the tree. The [RFC 9162 split](#rfc-9162-merkle-tree-hash) never duplicates and gives the two lists different roots.

In the diagram, the left tree pairs F with a dashed copy of itself; the right list holds 5 and 6 twice. Both reach the same C and root A.

```mermaid
flowchart TD
    subgraph six["List 1, 2, 3, 4, 5, 6"]
        A1["root A"] --> B1["B"]
        A1 --> C1["C = H of F and F"]
        B1 --> D1["D = H of 1, 2"]
        B1 --> E1["E = H of 3, 4"]
        C1 --> F1["F = H of 5, 6"]
        C1 -.-> F1c["F, copied"]
    end
    subgraph eight["List 1, 2, 3, 4, 5, 6, 5, 6"]
        A2["root A"] --> B2["B"]
        A2 --> C2["C = H of F and F"]
        B2 --> D2["D = H of 1, 2"]
        B2 --> E2["E = H of 3, 4"]
        C2 --> F2["F = H of 5, 6"]
        C2 --> F3["F = H of 5, 6, again"]
    end
```

### Layer separation

Putting the level of a node into the hash of every [inner node](#inner-node), so that a node valid at one level of a tree cannot be presented at another.

Zcash's Sapling tree hashes `PedersenHash("Zcash_PH", l* || left || right)`, where l* encodes the layer, and the specification notes that "the prefix l* provides domain separation between inputs at different layers". It extends [domain separation](#domain-separation) from two kinds of input, leaf and node, to one kind per level. Orchard does the same with a 10-bit layer prefix. Sprout has no layer separation: its hash takes a layer argument, but "the layer argument does not affect the output". Aztec's earlier specification adds a tree identifier, so that a node of one tree is not valid in another, and lists both separators as open questions.

### Non-membership proof

A proof that a key is not in the set committed to by a root.

A plain list tree cannot give one: the absent key has no position to point at. A tree needs either a fixed place for every possible key, as in a [sparse Merkle tree](#sparse-merkle-tree) or the [Merkle Patricia trie](#merkle-patricia-trie-mpt), or sorted keys, so that two neighbours bracket the absent one, as in a sorted search tree or the links of an [indexed Merkle tree](#indexed-merkle-tree). The paper *Efficient Sparse Merkle Trees* (Dahlberg, Pulls and Peeters, 2016) starts from this gap: an append-only log of certificates cannot prove efficiently that no revocation exists.

### Sparse Merkle tree

Variant 10, Laurie and Kasper, 2012, formalised by Dahlberg, Pulls and Peeters, 2016. A perfect binary tree with one leaf for every possible key hash, nearly all of them empty, stored by keeping only the non-empty paths.

Empty subtrees at each height share one default digest, which can be precomputed: an empty leaf hashes to `d0`, an empty pair to `H(d0 || d0)`, and so on. Membership and absence are both proven by the path to leaf `H(k)`, 256 hashes long for 256-bit keys: the key is present if that leaf holds the set value and absent if it holds the empty one. The paper notes "history independence": the same set of keys gives the same root, whatever the order of insertions.

### Indexed Merkle tree

Variant 11, Verdict, 2021. An ordinary Merkle tree whose leaves form a sorted linked list: each leaf holds a label (the key), a value and the next larger label.

Absence of label ℓ is shown by the one leaf whose label is below ℓ and whose next label is above it. Verdict, a 2021 paper on transparency dictionaries, designed it to be cheap inside a circuit, where a [sparse tree](#sparse-merkle-tree)'s 256 levels are costly. Aztec uses it for its nullifier tree: the proving leaf is the "low nullifier", and 32 levels replace the 254 a sparse tree would need for the field elements of Aztec's bn254 curve, "approximately 8x" fewer. In the verification script, after inserting 5 and 9, the absence of 7 is proven by the leaf "5, next 9".

### Jellyfish Merkle tree

Variant 12, Diem, 2021. A radix-16 sparse Merkle tree designed for log-structured key-value storage, with only internal and leaf nodes, each stored under its version number: the count of transactions executed when it was written.

It drops the [Merkle Patricia trie](#merkle-patricia-trie-mpt)'s extension nodes, judging that their benefit "will diminish quickly as the tree size grows". Each node is stored under the key `version || nibble path`, so each new version's nodes arrive in increasing key order. Such stores reorder keys written at random positions, as hash-based keys are, in a background compaction; keys written in order need none, until old versions are pruned. The paper reports that this saves more than 90% of the I/O operations and disk bandwidth compared with keys based on node hashes.

### Concurrent Merkle tree

Variant 13, Solana, 2022. A tree that accepts several updates prepared against the same root by keeping a buffer of recent changes and patching stale proofs.

Many transactions may prove against one root, where normally "only 1 request would succeed while all others would fail". The program keeps a change log: the new path of each recent update. The leading zeros of the two leaf indices XOR-ed give the number of levels both paths share from the root; the proof's sibling one level below that is replaced by the change log's node. Any root still in the buffer is accepted, so its length sets how stale a proof may be.

In the script and diagram, leaf 2 changes first and leaf 0's proof is stale: 2 XOR 0 = 010, one leading zero, so depth-2 sibling X5 becomes the update's X5' (blue: the update's path; orange: proof nodes still valid).

```mermaid
flowchart TD
    X1["X1', root, depth 0"] --> X2["X2', depth 1"]
    X1 --> X3["X3, depth 1"]
    X2 --> X4["X4, depth 2"]
    X2 --> X5["X5', depth 2"]
    X4 --> X8["X8, leaf 0"]
    X4 --> X9["X9, leaf 1"]
    X5 --> X10["X10', leaf 2, updated"]
    X5 --> X11["X11, leaf 3"]
    X5 -. "now the sibling of X4 in leaf 0's proof" .-> X4
    classDef upd fill:#56B4E9,stroke:#0072B2,color:#000
    classDef stale fill:#E69F00,stroke:#8a5a00,color:#000
    class X1,X2,X5,X10 upd
    class X9,X3 stale
```

### Stateless client

A node that verifies blocks without holding the chain's state, relying on a witness shipped with each block: the proofs for every piece of state the block reads or writes.

The size of those witnesses decides whether the design is practical, and it depends on the tree. EIP-6800 estimates a witness for one account in Ethereum's current trie at close to 3 kB on average. In the worst case of 6,000 accesses per block that comes to about 18 MB, "too large to safely broadcast through a p2p network within a 12-second slot". It is the stated motivation of EIP-6800, and one of the motivations of EIP-7864.

### Verkle tree

Variant 14, EIP-6800, 2023. A tree in which each inner node holds a vector commitment to its children instead of a hash of them.

A vector commitment fixes a whole list of values, here a node's 256 children, in one short value; according to ethereum.org it removes "the need to provide sibling nodes", the cost described under [arity](#arity). EIP-6800 uses Pedersen commitments over the Bandersnatch curve, and keys made of a 31-byte stem and a 1-byte suffix, so the 256 values sharing a stem sit together. The EIP's estimate is witnesses of about 200 bytes per account instead of 3 kB, which makes [stateless clients](#stateless-client) practical. The EIP, created in March 2023, is marked Stagnant.

### Binary state tree

Variant 15, EIP-7864, 2025. A proposed binary tree that would hold all of Ethereum's state, accounts, code and storage, in one tree instead of the [Merkle Patricia trie](#merkle-patricia-trie-mpt)'s tree of tries.

Keys are prefix-free byte strings of variable length: a storage-type byte, a stem derived from the address (and from the slot group), and a last byte, the subindex, which plays the role of the Verkle suffix. Each stem groups 256 values, themselves hashed in pairs over eight levels, so the tree is binary all the way down.

RLP disappears and contract code is chunked into the tree. The motivation is [arity](#arity), smaller proofs, and validity proofs, which prove that a block was executed correctly so that "chain verification is as simple and fast as possible". The draft uses BLAKE3, which "is not final"; Keccak and Poseidon2 are candidates. EIP-8297, a June 2026 draft, proposes a partitioned binary tree instead.

## Conclusion

The vocabulary rests on two beginner ideas, the root and the inclusion proof, and almost every variant answers one of four questions about them. Can the tree grow without changing its complete subtrees, as in RFC 9162, the MMR and the incremental tree? Can a proof show absence, as in the sparse, Patricia and indexed trees? Can it be cheap where it is used, on disk for Jellyfish, in witnesses for Verkle and binary trees, in circuits for the incremental and indexed trees? Can it never be read two ways, through domain separation, layer separation and no duplication?

The intermediate level is the threshold. Domain separation and the RFC 9162 split explain why the advanced pitfalls exist and how most of the variants avoid them. Bitcoin's duplication, an advanced entry, is the failure case of that intermediate idea: a reader who can explain why it breaks and why RFC 9162's split does not has the core. Next, read a variant in its own context: a transparency log, a Solidity proof verifier or Ethereum's trie, through the articles listed below.

![Mindmap of Merkle tree variant vocabulary, split into beginner, intermediate and advanced terms including inclusion proof, domain separation, Merkle Mountain Range, sparse Merkle tree and Verkle tree]({{site.url_complet}}/assets/article/cryptographie/merkle-tree/2026-12-03-merkle-tree-variants-glossary-mindmap.png)

Sorted by subject instead of by level, the same thirty terms group by the job each design solves, which shows that one job often spans several levels: logs run from the beginner append-only log through consistency proofs to the advanced concurrent tree, and absence runs from the Patricia trie to the indexed tree.

![Mindmap grouping Merkle tree vocabulary by theme, with branches for the building blocks, logs and append-only growth, keeping the tree unambiguous, proving absence, content addressing and hashing, and state at scale]({{site.url_complet}}/assets/article/cryptographie/merkle-tree/2026-12-03-merkle-tree-variants-glossary-themes.png)

## Frequently Asked Questions

**Q: What is the difference between a Merkle root and an inclusion proof?**

The [Merkle root](#merkle-root) is the single hash a verifier keeps; it commits to every item. The [inclusion proof](#inclusion-proof) is what a prover sends for one item: the sibling hashes from that item's [leaf](#leaf) up to the root. The verifier recomputes the root from the item and the proof, and accepts only if it matches the root it already trusts.

**Q: How does a missing domain separation let a proof lie about a leaf?**

In a binary tree, an [inner node](#inner-node)'s input is two 32-byte hashes, 64 bytes, and a 64-byte [leaf](#leaf) looks the same. Without [domain separation](#domain-separation), someone can present that inner node's input as a leaf and give a proof that stops one level early, and it still reaches the right root. RFC 9162's `0x00` and `0x01` prefixes, git's type header and BLAKE3's flags all close this gap.

**Q: Why do RFC 9162 and BLAKE3 split their trees the same way, and why does Bitcoin's tree not?**

Both put the largest power of two below n on the left ([RFC 9162 Merkle Tree Hash](#rfc-9162-merkle-tree-hash), [BLAKE3 tree mode](#blake3-tree-mode)), so every left subtree is complete and never changes when items are appended. Bitcoin pairs nodes level by level and copies the last one when a level is odd. That [last-node duplication](#last-node-duplication-cve-2012-2459) gives two different lists one root, which the power-of-two split with RFC 9162's prefixes cannot do.

**Q: When would a design use a Merkle Mountain Range instead of an incremental Merkle tree?**

Both are append-only. An [incremental Merkle tree](#incremental-merkle-tree) has a fixed depth, so its proofs always have the same size, which a zero-knowledge circuit requires, but its capacity is fixed in advance.

A [Merkle Mountain Range](#merkle-mountain-range-mmr) has no fixed size, never changes an existing node, and needs only the peaks to append. Its root, the bagged peaks, is computed over a different list of peaks as the mountains merge, so a proof is tied to the root it was made for. Fixed-size proofs for a circuit point to the incremental tree; growth with no capacity set in advance points to the MMR.

**Q: Which trees can prove that a key is absent, and what does each cost?**

- A [sparse Merkle tree](#sparse-merkle-tree) has a fixed place for every key; proofs are as long as the key, 256 hashes for 256-bit keys.
- The [Merkle Patricia trie](#merkle-patricia-trie-mpt) also fixes the place by the key, and stops the proof where the key's path ends.
- An [indexed Merkle tree](#indexed-merkle-tree) proves absence with the neighbouring leaf; its depth follows the number of entries, not the key size, which is why Aztec uses it in circuits.

**Q: Why is Ethereum looking at Verkle and binary trees instead of its Merkle Patricia trie?**

Because of [stateless clients](#stateless-client): a block's witness in the hexary trie is too large to broadcast in the worst case. A [Verkle tree](#verkle-tree) uses vector commitments, which EIP-6800 estimates bring a witness down to about 200 bytes per account; the [binary state tree](#binary-state-tree) cuts the [arity](#arity) to two and targets validity proofs. EIP-6800 is Stagnant, EIP-7864 is a Draft, and neither appears in the hardfork meta EIPs for Glamsterdam and Hegotá, EIP-7773 and EIP-8081.

**Q: Is a Merkle DAG still a Merkle tree?**

It keeps the hashing rule and drops the structural rules. A [Merkle DAG](#merkle-dag) node can have several parents and carry its own payload, and nothing keeps it balanced. Its identifiers are still hashes over children, so the [content addressing](#content-addressing) guarantee holds: the identifier of a node fixes its whole subgraph. The [git object graph](#git-object-graph) is the most widely used example.

## Gaps

The entries rest on the sources listed below; the following points are open in them or were not checked for this article.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| Laurie and Kasper's *Revocation Transparency* (2012), credited in the sparse Merkle tree entry, was not read; it is cited through Dahlberg, Pulls and Peeters. | The 2012 origin of the variant rests on a secondary citation. | *Revocation Transparency*, Google Research, 2012 (no URL known to this article), and reference 17 of [Efficient Sparse Merkle Trees](https://eprint.iacr.org/2016/683). |
| The concurrent Merkle tree entry follows the whitepaper: a root still in the buffer is accepted, so the buffer length sets how stale a proof may be. In the SPL code at commit `b229799`, a proof whose root is still stored is replayed through the later change logs and then checked against the current root; that root stays stored for `B - 1` later writes, `B` being the buffer length. A replace or a verify whose root is no longer stored is not refused: the code replays every stored change log except the oldest and accepts the proof if it then matches the current root. Only an insert (`fill_empty_or_append`) fails with `RootNotFound`. | The buffer length sets how many later writes a proof is guaranteed to survive, not a hard limit on its age; and a root found in the buffer still fails with `LeafContentsModified` if the leaf itself changed since. | `find_root_in_changelog`, `check_valid_leaf` and `fast_forward_proof` in [`concurrent_merkle_tree.rs`](https://github.com/solana-program/account-compression/blob/b229799e395cb78867e3753cf27534ecac375843/libraries/concurrent-merkle-tree/src/concurrent_merkle_tree.rs#L418-L507) (commit of 28 February 2025, accessed 2026-12-29), and the sections "The root is a hint, the current root decides" and "How old a proof may be" of [Compressed NFTs on Solana]({{site.url_complet}}/2026/12/03/solana-concurrent-merkle-tree-compressed-nfts/). |
| The Solana whitepaper is a July 2022 draft and is cited here without a URL. | A later version may differ from the draft the entry follows. | The whitepaper link and its Gaps row in [Compressed NFTs on Solana]({{site.url_complet}}/2026/12/03/solana-concurrent-merkle-tree-compressed-nfts/). |
| The Aztec page on the indexed Merkle tree is cited by documentation commit 703af8f, with no URL. | The 32-level depth and the "approximately 8x" figure cannot be checked from the reference alone. | The Aztec documentation source at commit 703af8f (no URL known to this article) and the earlier [protocol specification of Aztec's Merkle trees](https://github.com/AztecProtocol/aztec-packages/blob/e2bde48c7de902851868d9fb6a545566e9aa6a89/old-protocol-specs/cryptography/merkle-trees.md). |
| The witness sizes (3 kB per account, 18 MB in the worst case, about 200 bytes with Verkle) are EIP-6800's estimates, and the 3,840 and 1,024-byte proofs are EIP-7864's counts; none is a measurement. | They are the stated case for replacing the Merkle Patricia trie. | The motivation sections of [EIP-6800](https://eips.ethereum.org/EIPS/eip-6800) and [EIP-7864](https://eips.ethereum.org/EIPS/eip-7864), and any published measurement from a stateless client prototype. |
| EIP-7864's hash is open (BLAKE3 "is not final", Keccak and Poseidon2 are candidates), and every EIP status is that of ethereum/EIPs commit 8194528 (2026-11-16). | The binary state tree entry describes a draft that may change or be replaced by [EIP-8297](https://eips.ethereum.org/EIPS/eip-8297). | [EIP-7864](https://eips.ethereum.org/EIPS/eip-7864), [EIP-8297](https://eips.ethereum.org/EIPS/eip-8297), and the hardfork meta EIPs [EIP-7773](https://eips.ethereum.org/EIPS/eip-7773) and [EIP-8081](https://eips.ethereum.org/EIPS/eip-8081) at a later commit. |
| Jellyfish's saving of more than 90% of I/O operations and disk bandwidth is reported by the paper itself. | The figure was not reproduced for this article. | The evaluation in [Jellyfish Merkle Tree](https://developers.diem.com/papers/jellyfish-merkle-tree/2021-01-14.pdf). |
| The verification script covers eight entries; the Merkle Patricia trie, layer separation, Dynamo, Jellyfish, Verkle and binary state tree entries rest on reading the sources only. | Their worked values and definitions have no executable check. | [`variants.py`](https://github.com/rya-sge/access-denied/tree/master/verification/merkle-tree-variants-glossary) and the sources cited in each entry. |

## References

Primary sources:

- Merkle, R. C., [A Certified Digital Signature](http://www.ralphmerkle.com/papers/Certified1979.pdf), CRYPTO '89 (written 1979), section 6 "Tree Authentication".
- IETF, [RFC 9162: Certificate Transparency Version 2.0](https://www.rfc-editor.org/rfc/rfc9162), December 2021, section 2.1.
- Crosby, S. A. and Wallach, D. S., [Efficient Data Structures for Tamper-Evident Logging](https://static.usenix.org/events/sec09/tech/full_papers/crosby.pdf), USENIX Security 2009.
- DeCandia, G. et al., [Dynamo: Amazon's Highly Available Key-value Store](https://www.amazon.science/publications/dynamo-amazons-highly-available-key-value-store), SOSP 2007, sections 4.7 and 6.2.
- Todd, P., [Merkle Mountain Ranges](https://github.com/opentimestamps/opentimestamps-server/blob/master/doc/merkle-mountain-range.md), OpenTimestamps server documentation, last changed 2018-12-19.
- Sui documentation, [Authenticated events](https://docs.sui.io/develop/accessing-data/authenticated-events), copy of 2 December 2026.
- Hopwood, D., Bowe, S., Hornby, T. and Wilcox, N., [Zcash Protocol Specification](https://zips.z.cash/protocol/protocol.pdf), version of 1 December 2026, sections 3.4, 3.5, 4.9, 5.3 and 5.4.1.3.
- Zcash, [The Orchard Book: Commitment tree](https://zcash.github.io/orchard/design/commitment-tree.html), copy of 2 December 2026.
- IPFS documentation, [Merkle Directed Acyclic Graphs (DAGs)](https://docs.ipfs.tech/concepts/merkle-dag/), copy of 2 December 2026.
- Chacon, S. and Straub, B., [Pro Git](https://git-scm.com/book/en/v2/Git-Internals-Git-Objects), 2nd edition, section 10.2 "Git Objects" (progit2 commit a013e32, 2026-05-25).
- NIST, [FIPS 205: Stateless Hash-Based Digital Signature Standard](https://csrc.nist.gov/pubs/fips/205/final), August 2024, section 6 on XMSS and section 7 on the hypertree.
- Wood, G., [Ethereum Yellow Paper](https://ethereum.github.io/yellowpaper/paper.pdf), Shanghai version of 2025-02-04, Appendices C and D.
- O'Connor, J., Aumasson, J.-P., Neves, S. and Wilcox-O'Hearn, Z., [BLAKE3](https://github.com/BLAKE3-team/BLAKE3-specs/blob/master/blake3.pdf), 2020, sections 2.1 to 2.5 and 6.4.
- Bitcoin Core, [src/consensus/merkle.cpp](https://github.com/bitcoin/bitcoin/blob/0e38ad2/src/consensus/merkle.cpp), comment on CVE-2012-2459, commit 0e38ad2 (2026-11-04).
- Laurie, B. and Kasper, E., Revocation Transparency, Google Research, 2012, as cited by Dahlberg, Pulls and Peeters (reference 17).
- Dahlberg, R., Pulls, T. and Peeters, R., [Efficient Sparse Merkle Trees](https://eprint.iacr.org/2016/683), IACR ePrint 2016/683, section 3.
- Tzialla, I., Kothapalli, A., Parno, B. and Setty, S., [Transparency Dictionaries with Succinct Proofs of Correct Operation](https://eprint.iacr.org/2021/1263) (Verdict), IACR ePrint 2021/1263, section III.
- Aztec documentation, *Indexed Merkle Tree (Nullifier Tree)*, documentation source at commit 703af8f of 10 September 2026, and the earlier [protocol specification of its Merkle trees](https://github.com/AztecProtocol/aztec-packages/blob/e2bde48c7de902851868d9fb6a545566e9aa6a89/old-protocol-specs/cryptography/merkle-trees.md).
- Gao, Z., Hu, Y. and Wu, Q., [Jellyfish Merkle Tree](https://developers.diem.com/papers/jellyfish-merkle-tree/2021-01-14.pdf), Diem, revised 12 January 2021, sections 3 and 5.1.
- Xiao, J., Gundotra, N., Adams, A. and Yakovenko, A., Compressing Digital Assets with Concurrent Merkle Trees, Solana Labs whitepaper draft, July 2022, sections 2 and 3.
- ethereum.org, [Verkle trees](https://ethereum.org/en/roadmap/verkle-trees/), ethereum-org-website commit 002f5f3 (2026-10-22).
- [EIP-6800: Ethereum state using a unified verkle tree](https://eips.ethereum.org/EIPS/eip-6800), status Stagnant, created 2023-03-17, and [EIP-7864: Ethereum state using a unified binary tree](https://eips.ethereum.org/EIPS/eip-7864), status Draft, created 2025-01-20; [EIP-8297: Partitioned Binary Tree](https://eips.ethereum.org/EIPS/eip-8297), status Draft, created 2026-06-11; the Glamsterdam and Hegotá hardfork meta EIPs, [EIP-7773](https://eips.ethereum.org/EIPS/eip-7773) and [EIP-8081](https://eips.ethereum.org/EIPS/eip-8081); all at ethereum/EIPs commit 8194528, 2026-11-16.

Verification: [`variants.py`](https://github.com/rya-sge/access-denied/tree/master/verification/merkle-tree-variants-glossary) recomputes the worked values of the entries in 20 checks: domain separation, CVE-2012-2459, MMR peaks, the BLAKE3 split, sparse tree defaults, the git blob name, the indexed tree's absence proof and the concurrent tree's patched proof.

### Related articles

- [Merkle DAGs(IPFS, GIT) - Overview]({{site.url_complet}}/2025/04/09/merkle-dag/)
- [Merkle Patricia Forestry on Cardano — How It Differs From Other Merkle Trees]({{site.url_complet}}/2026/08/28/merkle-patricia-forestry-cardano/)
- [How Certificate Transparency and Sigstore Keep a Log Honest - Checkpoints, Proofs and Witnesses]({{site.url_complet}}/2026/12/02/certificate-transparency-sigstore-log-honesty/)
- [Auditing Merkle Proofs in Solidity - How Airdrops and Bridges Accept Forged Claims]({{site.url_complet}}/2026/12/02/merkle-proofs-solidity-airdrop-audit/)
- [Reading Ethereum State Without Trusting the RPC - eth_getProof Step by Step]({{site.url_complet}}/2026/12/02/eth-getproof-state-verification-step-by-step/)
- [Transparency Logs Explained Like I'm Ten — How a Public Notebook Makes Cheating Hard to Hide]({{site.url_complet}}/2026/12/03/transparency-logs-eli10/)
- [Proving Something Is Not There, Explained Like I'm Ten — Sticker Albums and Cards That Hold Hands]({{site.url_complet}}/2026/12/03/proving-absence-merkle-trees-eli10/)
- [CVE-2012-2459 - How Bitcoin's Merkle Tree Let Two Blocks Share One Hash]({{site.url_complet}}/2026/12/03/bitcoin-cve-2012-2459-merkle-duplicate-leaf/)
- [OpenZeppelin MerkleProof from 3.4 to 5.7 - What Changed and What Auditors Check]({{site.url_complet}}/2026/12/03/openzeppelin-merkleproof-changes-3-4-to-5-7/)
- [How XMSS Builds a Hypertree - From One Merkle Tree to XMSS^MT and the SLH-DSA Hypertree]({{site.url_complet}}/2026/12/04/xmss-hypertree-construction-xmss-mt-slh-dsa/)
- [Proving That Something Is Not There - Sparse vs Indexed Merkle Trees]({{site.url_complet}}/2026/12/03/non-membership-proofs-sparse-vs-indexed-merkle-trees/)
- [Compressed NFTs on Solana - How Many Writers Update One Merkle Tree]({{site.url_complet}}/2026/12/03/solana-concurrent-merkle-tree-compressed-nfts/)
