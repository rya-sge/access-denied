---
layout: post
title: "SSZ vs RLP: How Ethereum Serialises Data on Each Layer"
date:   2026-11-04
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: blockchain ethereum solidity
tags: ethereum solidity gas merkle-tree consensus abi glamsterdam fusaka
description: "RLP and SSZ compared byte by byte on a real mainnet block: decoder strictness, hash_tree_root, sizes, Solidity gas, and what is scheduled."
image: /assets/article/blockchain/ethereum/serialization/2026-11-04-ssz-vs-rlp-ethereum-serialization-mindmap.png
isMath: false
isMermaid: true
---

Ethereum runs on two layers, and each one writes its data in its own format. The execution layer, which runs the EVM, uses RLP. The consensus layer, the beacon chain, uses SSZ. Some data belongs to both: a validator withdrawal is decided by the beacon chain and paid out by the execution layer, so the same facts are written twice, hashed with two different functions and committed under two different roots.

The example used throughout is execution block 26,341,215, which is beacon slot 15,580,704: a finalized block with 260 transactions and 16 withdrawals. For its first withdrawal, the two encodings are:

- **RLP (execution layer)** answers *how to write a nested value compactly*: 35 bytes, hashed with Keccak-256 into a Merkle-Patricia trie.
- **SSZ (consensus layer)** answers *how to give a typed value a Merkle root in which any field can be proven and any change rehashed cheaply*: 44 bytes, merkleized with SHA-256.

This article compares them at byte level and measures size and gas on that real block. Every byte shown comes from the article's verification project, Python and Solidity code that was first checked against the upstream test vectors and reproduced the block's hash and its beacon root (see "Verification" below). The last section reads the fork meta EIPs to separate what is scheduled from what is only proposed.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes familiarity with Ethereum and Solidity, and relies on these mechanisms without developing them:

- **Execution and consensus layers.** The execution layer runs the EVM and holds accounts, the consensus layer (the beacon chain) holds validators and finality. Up to Fulu, each beacon block carries one execution payload; in Gloas the block carries a builder's bid and the payload follows in a separate envelope.
- **Merkle-Patricia trie (MPT).** The authenticated key-value trie of the execution layer. Its nodes are RLP-encoded and hashed with Keccak-256, and the keys of the per-block tries are RLP-encoded indices. [Merkle Patricia Forestry on Cardano — How It Differs From Other Merkle Trees]({{site.url_complet}}/2026/08/28/merkle-patricia-forestry-cardano/) explains its structure.
- **Merkle branch.** To prove a leaf of a binary hash tree, a prover gives one sibling per level. This article only counts siblings: [When a Merkle Proof Breaks at a Hard Fork: Beacon State Proofs from Deneb to Gloas]({{site.url_complet}}/2026/11/04/beacon-state-proofs-hard-fork-deneb-to-gloas/) derives generalized indices and proof verification.
- **Typed transaction envelope.** [EIP-2718](https://eips.ethereum.org/EIPS/eip-2718) writes a transaction as one type byte followed by a payload, RLP in all current types. Legacy transactions have no type byte.
- **Calldata pricing.** Under [EIP-2028](https://eips.ethereum.org/EIPS/eip-2028) a zero byte costs 4 gas and a non-zero byte 16. [EIP-7623](https://eips.ethereum.org/EIPS/eip-7623) adds a floor for data-heavy transactions. Zero bytes therefore matter when comparing encodings.
- **Fork names.** Fusaka (Fulu on the consensus side, Osaka on the execution side) is the current mainnet fork. Glamsterdam (Gloas, Amsterdam) is the next one, and Hegotá (Heze, Bogota) the one after.

## Why two encodings exist

RLP dates from the original execution layer design. When the beacon chain was specified, its authors rejected reusing it. The [Upgrading Ethereum](https://eth2book.info/) book records the reasons: RLP was regarded as overly complex for the purpose, off-the-shelf formats did not guarantee deterministic output, and tree hashing, added in late 2018, is what settled the choice of a bespoke format. Offsets were adopted in April 2019 and limits on lists in June 2019 (both explained below).

The layers were then joined at the Merge without migrating either side, so each block now contains both formats, nested in each other:

```mermaid
flowchart TD
    BB["SignedBeaconBlock<br/>SSZ, 172,318 bytes"] --> EP["ExecutionPayload<br/>SSZ container"]
    EP --> TX["transactions<br/>List of opaque bytes"]
    TX --> RLPTX["Each element: an RLP transaction"]
    EP --> WD["withdrawals<br/>SSZ containers"]
    EP --> BH["block_hash<br/>keccak256 of an RLP header"]
    BH --> HDR["Execution header, RLP, 649 bytes"]
    HDR --> PBR["parent_beacon_block_root<br/>SSZ root of the previous beacon block"]
```

| Data | Encoding today | Commitment |
|------|----------------|------------|
| Execution header, block hash | RLP | `keccak256(rlp(header))` |
| Transactions | EIP-2718 envelope around RLP | MPT root in the header, and `keccak256` per transaction |
| Receipts | EIP-2718 envelope around RLP | MPT root in the header |
| Withdrawals on the execution side | RLP | MPT root in the header |
| Accounts and trie nodes | RLP | State trie root |
| `CREATE` address, [EIP-7702](https://eips.ethereum.org/EIPS/eip-7702) authorizations | RLP | `keccak256` |
| Devp2p, node records | RLP on the execution network; [EIP-778](https://eips.ethereum.org/EIPS/eip-778) records are also used by consensus clients for discovery | Not applicable |
| Beacon blocks and state | SSZ | `hash_tree_root` |
| Consensus gossip and requests | SSZ with Snappy compression | Not applicable |
| Deposit data on the execution side | SSZ root computed in Solidity by the deposit contract | `deposit_data_root` |
| Execution requests ([EIP-7685](https://eips.ethereum.org/EIPS/eip-7685)) | One type byte followed by SSZ bytes | SHA-256 based `requests_hash` |

Two rows go the other way: the deposit contract and EIP-7685 requests already put SSZ on the execution side.

The consensus side treats a transaction as bytes it does not parse: `Transaction` is a `ByteList`, defined in Bellatrix (the Merge fork) and unchanged in Fulu, which is why the same bytes appear unchanged on both sides.

*Source:* `execution-specs`, `fork.py` and `blocks.py` under `forks/osaka`, for the execution rows.

## RLP

### The rules

RLP knows two things: a byte string and a list of items. Its first byte says which of the two follows and how long it is:

| First byte | Meaning | Payload length |
|------------|---------|----------------|
| `0x00`–`0x7f` | One byte, its own encoding | 1 |
| `0x80`–`0xb7` | Short string | first byte − `0x80`, at most 55 |
| `0xb8`–`0xbf` | Long string | big-endian length in the next (first byte − `0xb7`) bytes |
| `0xc0`–`0xf7` | Short list | first byte − `0xc0`, at most 55 |
| `0xf8`–`0xff` | Long list | big-endian length in the next (first byte − `0xf7`) bytes |

Integers are not a type. By convention they are written as big-endian strings with no leading zero, so zero is the empty string.

```text
value                encoding
""                   80
integer 0            80
byte 0x00            00
integer 15           0f
byte 0x80            8180
integer 1024         820400
"dog"                83646f67
[]                   c0
["cat","dog"]        c88363617483646f67
[[],[[]],[[],[[]]]]  c7c0c1c0c3c0c1c0

55-byte string       prefix b7
56-byte string       prefix b838
1024-byte string     prefix b90400
list, 56-byte body   prefix f838
```

### A real withdrawal

The first withdrawal of block 26,341,215 has index 148,900,059, validator 572,344, address `0xb9d7…293f` and amount 12,663,254 gwei. In RLP it takes 35 bytes:

```text
e2                                                 list, 34-byte body
84 08e008db                                        index
83 08bbb8                                          validator_index
94 b9d7934878b5fb9610b3fe8a5e441e8fad7e293f        address
83 c139d6                                          amount
```

The encoding removes every zero it can, and pays one prefix byte per field.

### How strict the decoder is

For a given item RLP allows exactly one encoding, and a conforming decoder rejects the others. Both `ethereum_rlp` and Geth's `rlp` package do so. Run through the strict decoder of the verification project, which agrees with the 72 upstream cases listed under "Verification":

| Input | Problem | Verdict |
|-------|---------|---------|
| `8105` | `0x05` written with a prefix | refused |
| `b80105` | long form for a short string | refused |
| `b8000000`, `f800` | length byte is zero | refused |
| `b90038…` | length has a leading zero | refused |
| `c2640102` | one byte after the list ends | refused |
| `83646f` | string shorter than announced | refused |
| `c4640102` | list overruns its input | refused |
| `8000` | extra byte after an empty string | refused |

Every input the decoder accepted in a fuzz run re-encoded to the same bytes. The run drew 200,000 random strings of 1 to 13 bytes, biased towards prefix bytes such as `80`, `b8`, `c0` and `f8`, and 10,736 of them were accepted. A decoder like this gives one encoding per value, so equal values have equal `keccak256` hashes.

Uniqueness holds per item, that is per byte string or list, and integers need one more check on top. `00` and `80` both decode to the integer 0, and `820004` and `04` both decode to 4.

The first of each pair is structurally valid RLP, and is only rejected when the *schema* asks for an integer. The `ethereum_rlp` code shows the split: `decode` returns `b"\x00"`, and the leading-zero check lives in `_deserialize_to_uint`. A decoder that stops at the structural step accepts two encodings of the same integer.

### What RLP lacks

**No schema.** The bytes `820400` decode to `0x0400`, which can be the integer 1024, two raw bytes or a string. `rlp(0)`, `rlp("")` and `rlp(False)` are all `80`. The meaning lives in the client, so each transaction type adds its own field order, and typed fields such as a Geth `rlp:"optional"` tag exist only in code.

**No Merkle structure.** A hash of RLP bytes commits to all of them at once. To prove one field a verifier needs the whole item, and [EIP-6404](https://eips.ethereum.org/EIPS/eip-6404) (SSZ transactions, a Draft) lists this as the first shortcoming of RLP transactions: the signing hash of a large transaction requires the whole calldata. The trie adds per-item proofs, not per-field proofs.

## SSZ

SSZ, for Simple Serialize, is not self-describing: nothing in the bytes says what they are. Both sides must know the type in advance.

The normative source is now [ethereum/ssz-specs](https://github.com/ethereum/ssz-specs) release `v0.1.0`, the version `consensus-specs` pins since the SSZ text left that repository in August 2026 (References gives the commits).

Type names follow it: `Uint64`, `BitList` and `BitVector` replace the older `uint64`, `Bitlist` and `Bitvector`, which EIPs still use.

### Basic and fixed-size types

- `UintN` is little-endian in exactly N/8 bytes.
- `Boolean` is one byte, `00` or `01`.
- `Vector[T, N]` holds exactly N elements, and `ByteVector[N]` exactly N bytes.
- A container concatenates its fields.

The same withdrawal is `Container(index: Uint64, validator_index: Uint64, address: Bytes20, amount: Uint64)`, all fixed-size, 44 bytes with no prefix at all:

```text
offset  0  db08e00800000000                            index
offset  8  b8bb080000000000                            validator_index
offset 16  b9d7934878b5fb9610b3fe8a5e441e8fad7e293f    address
offset 36  d639c10000000000                            amount
```

Compare `amount`: `c139d6` in RLP, `d639c10000000000` in SSZ. The bytes are reversed and padded. Across the whole withdrawal SSZ uses 9 more bytes, and in exchange the field is always at offset 36.

### Variable-size types and offsets

A `List[T, N]` holds up to N elements. A type is variable-size if it is a list, a bitlist, or contains one. Inside a composite, serialisation has two parts: the fixed part, where each variable field is replaced by a 4-byte little-endian offset, and then the variable bodies.

Take this type and value:

```text
Foo(a: Uint16, b: List[Uint16, 4], c: Uint8, d: List[Uint8, 8])
a = 0x1234, b = [1, 2], c = 0xff, d = [0xaa, 0xbb, 0xcc]
```

The fixed part is 2 + 4 + 1 + 4 = 11 bytes. The body of `b` therefore starts at byte 11, written `0b000000`, and the body of `d` at 11 + 4 = 15, written `0f000000`:

```mermaid
flowchart LR
    A["a: 3412"] --> B["offset of b: 0b000000"]
    B --> C["c: ff"]
    C --> D["offset of d: 0f000000"]
    D --> E["body of b, at byte 11: 01000200"]
    E --> F["body of d, at byte 15: aabbcc"]
```

The same value in both encodings:

```text
SSZ, 18 bytes: 3412 0b000000 ff 0f000000 01000200 aabbcc
RLP, 16 bytes: cf 821234 c20102 81ff c681aa81bb81cc
```

The lengths are never written. The length of `b` is the distance between two offsets, and the last body ends where the data ends. An offset is relative to the start of the object containing it, so an object serialises the same way wherever it sits. The real block is an instance. A `SignedBeaconBlock` is `{message: BeaconBlock (variable-size), signature: 96 bytes}`, so its fixed part is 4 + 96 = 100 bytes, and its first 4 bytes, `64000000`, are the offset 100 where the `message` starts.

A sequence of variable-size elements begins with a table of offsets, one per element. The layout is the same for a `Vector` and a `List`. For a `List` the type does not give the count, so the decoder computes it as the first offset divided by 4:

```text
Vector[List[Uint8,3],4]([1,2],[3,4,5],[],[6])
10000000 12000000 15000000 15000000 0102 030405 06
```

The offsets are 16 (four offsets of 4 bytes), then 16 + 2 = 18, 18 + 3 = 21, and 21 + 0 = 21 for the empty element.

The limit N of a list never appears in the bytes. It is enforced on decoding, and it sets the depth of the Merkle tree. Offsets also bound the format: `check_composite_size`, added to the specification after `v0.1.0`, refuses an encoding of 4 GiB or more. SSZ thus caps an object below 4 GiB, because offsets are 32 bits, while RLP length fields of up to 8 bytes allow far larger items.

### Bitfields

`BitVector[N]` packs N bits, the first one in the lowest bit of the first byte. `BitList[N]` adds a sentinel: a `1` bit just above the last element marks the length, since a byte count alone cannot say how many bits are used.

```text
BitVector[5](1,0,1,0,1)   15          five bits, one byte
Vector[Boolean,5]         0100010001  five bytes
BitList[8](1,0,1)         0d          bits 101 plus the sentinel at bit 3
BitList[8](0,0,0)         08
BitList[8](eight zeros)   0001        the sentinel needs a new byte
BitVector[8](eight zeros) 00
```

The first attestation of the block has `aggregation_bits` of 25,414 bits with 25,309 set, stored in 3,177 bytes, and its last byte `7f` holds the sentinel: one trailing bit gives the length exactly, to the bit.

### How strict the decoder is

SSZ is equally strict about canonical form. Its rules differ because lengths come from offsets:

| Input | Type | Problem | Verdict |
|-------|------|---------|---------|
| `010007000000000708` | `{Uint16, List[Uint8,4]}` | first offset leaves a gap after the fixed part | refused |
| `0100050000000708` | same | first offset inside the fixed part | refused |
| `01000600` | same | offset truncated | refused |
| `0100060000000102030405` | same | list above its limit | refused |
| `0800000007000000aabb` | two lists | offsets out of order | refused |
| `0800000011000000aabb` | two lists | last offset past the end | refused |
| `02` | `Boolean` | not 0 or 1 | refused |
| `0500` | `BitList[16]` | last byte zero, no sentinel | refused |
| `e0` | `BitVector[5]` | padding bits set | refused |
| `0100ff` | `Uint16` | spare byte | refused |

The first-offset rule forbids any space between the fixed part and the first body, where hidden bytes could otherwise sit. In the fuzz run, every accepted input re-encoded to the same bytes. The inputs were 200,000 mutations of one valid encoding of a container mixing a `Uint16`, two lists, a `BitList` and a `Boolean`: one to three bytes changed, and a fifth of the inputs also truncated. 27,067 were accepted.

Without a type, however, the bytes mean nothing. `0100020003000400` is `Vector[Uint16,4](1,2,3,4)`, `Vector[Uint8,8](1,0,2,0,3,0,4,0)` and `List[Uint16,4](1,2,3,4)`.

## hash_tree_root compared with hashing bytes

### The algorithm

`hash_tree_root` is defined over the type, not over the serialised bytes:

- **Basic value.** The little-endian bytes, right-padded to a 32-byte chunk. No hash at all.
- **Byte strings, and vectors and lists of basic types.** Their elements are packed several to a chunk: serialised, split into 32-byte chunks, and merkleized.
- **Containers and vectors of composites.** One chunk per element, its own `hash_tree_root`, merkleized.
- **Lists and bitlists.** The tree width comes from the limit, not the length, then the length is mixed in: `sha256(root ‖ uint256_le(length))`.

The tree is padded with zero chunks up to a power of two. An implementation need not build that tree: the roots of all-zero subtrees are precomputed, so an empty `List` with a limit of `2^40` costs no real work. Without the mix-in, a list ending in zeros would share its root with the shorter list.

For the real withdrawal, four fields give four chunks and three hashes:

```text
c0 index            db08e00800000000000000000000000000000000000000000000000000000000
c1 validator_index  b8bb080000000000000000000000000000000000000000000000000000000000
c2 address          b9d7934878b5fb9610b3fe8a5e441e8fad7e293f000000000000000000000000
c3 amount           d639c10000000000000000000000000000000000000000000000000000000000
sha256(c0,c1)       db1768e0a64e730597e3ffab9029ff3fba668ad3e77f297069af1719c20139cc
sha256(c2,c3)       181b12d072706332392761c8bbf443d307f0b709f3d0ab40d0229e4ed1ab9f79
root                3f941324cd5d327ee7c72a2d72f6859601d042dbec06715bd42314185d1f3fc1
```

Hashing the bytes gives other values: `sha256` of the 44 bytes is `86e4b09e…57ae`, and `keccak256` of the 35 RLP bytes is `fbce3397…a3ae`. The root is not the hash of the serialisation, and a contract that hashes SSZ bytes has computed something else.

### Why the design pays off

Tree hashing costs more the first time and much less afterwards. The block itself shows the first half:

| Object | Flat SHA-256 | `hash_tree_root` |
|--------|--------------|------------------|
| Real `BeaconBlock`, 172,218 bytes | 2,692 compressions | 11,790 hashes, 23,580 compressions |
| `List[Uint64, 2^40]`, 2,000,000 synthetic values, 16,000,000 bytes | 250,001 compressions | 500,027 hashes, 1,000,054 compressions |
| One value changes in that list | 250,001 compressions again | 39 hashes, 78 compressions |

*Note:* each 64-byte hash is counted as two SHA-256 compressions, as an implementation that does not precompute the padding block computes it.

In the first computation the tree is about four times the work of a flat hash on the list, and about nine times on the real block. After that, an update is one branch. Four 8-byte values fit in a chunk, so the 2^40 limit gives 2^38 chunks and 38 levels; with the length mix-in that is 39 hashes. The code checks that the incremental root equals a full recomputation. This is what makes a monolithic beacon state practical: only the path of each changed value is rehashed.

The other property is summaries. Any subtree can be replaced by its root without changing the result. On the real block, the 112-byte `BeaconBlockHeader`, whose `body_root` replaces a body, has the same root as the 172,218-byte `BeaconBlock`: `0xe74a493e…542a`.

### Two limits worth knowing

**The root is not bound to the type.** The same run shows that `Vector[Uint16,4](1,2,3,4)` and `Vector[Uint8,8](1,0,2,0,3,0,4,0)` have equal bytes and an equal root, since both fit one chunk. `List[Uint16,4]` and `List[Uint16,8]` also share a root for the same values, as both limits round to one chunk, while `List[Uint16,64]` differs. Consensus signatures also mix in a domain, which separates message kinds, forks and chains, and a contract that compares roots needs to know the type on its own.

**The limit is part of the commitment.** Changing a limit can change every root of that type. This is the weakness that progressive lists address: their tree depth does not depend on a limit, as "The direction of travel" explains. [The beacon state proofs article]({{site.url_complet}}/2026/11/04/beacon-state-proofs-hard-fork-deneb-to-gloas/) follows the effect of limits on proofs across forks.

## The same data in both, measured

### Verification

All numbers below come from `verification/ssz-vs-rlp-ethereum-serialization/`, standard-library Python and a Foundry project. Before measuring, the two codecs were checked against outside values:

| Check | Result |
|-------|--------|
| [`RLPTests`](https://github.com/ethereum/tests/tree/develop/RLPTests) valid and invalid files, Geth decode cases | 72 of 72 |
| `ssz-specs` v0.1.0 reference vectors | 117 of 117, of which 8 rejections |
| Book examples and known Keccak digests | 11 of 11 |
| Re-serialising the downloaded `SignedBeaconBlock` | byte-identical, 172,318 bytes |
| `hash_tree_root(BeaconBlock)` | equals the block root |
| `keccak256(rlp(header))` | equals the block hash |
| 260 transaction hashes | all equal |
| MPT roots of transactions, withdrawals, receipts | all equal the header |
| Length of `rlp(block)` | equals the node's 166,000 |

The block is slot 15,580,704, finalized, with 260 transactions, 16 withdrawals and 10 blob commitments. Its two commitments to the same withdrawals are `0x1a876dcd…5dd9` on the execution side and `0x30c5ce9c…5acc` on the consensus side. No conversion exists between them other than recomputing from the data.

### Size

`transactions` are compared against the SSZ form of [EIP-6404](https://eips.ethereum.org/EIPS/eip-6404). That EIP is a Draft and has no test vectors, so those rows are this article's reading of it. The annex section "EIP-6404 transaction layout" lists its fields.

| Data | RLP bytes | SSZ bytes | SSZ / RLP | zlib RLP | zlib SSZ |
|------|-----------|-----------|-----------|----------|----------|
| One withdrawal | 35 | 44 | 1.257 | 46 | 46 |
| 16 withdrawals | 565 | 704 | 1.246 | 208 | 205 |
| 260 transactions | 164,232 | 198,453 | 1.208 | 61,566 | 62,606 |

| Data | Calldata gas RLP | Calldata gas SSZ |
|------|------------------|------------------|
| One withdrawal | 560 | 536 |
| 16 withdrawals | 9,040 | 8,600 |
| 260 transactions | 1,563,108 | 1,673,520 |

For this one block:

- **Raw size favours RLP.** SSZ is about 20 to 26% larger here, and all 260 transactions grew, by 101 to 183 bytes with a median of 133. Whole blocks are closer, without being field-for-field equal: the RLP execution block is 166,000 bytes and the `SignedBeaconBlock` 172,318, and the RLP header is 649 bytes against 608 for the `ExecutionPayloadHeader`.
- **Larger is not always dearer.** Withdrawals are 139 bytes longer in SSZ and 440 gas cheaper as calldata, because the extra bytes are zeros. For transactions the fixed 32-byte integers and offsets outweigh that effect.
- **Compression removes most of the gap.** The transaction difference falls from 34,221 bytes to 1,040. zlib is a stand-in: the consensus network uses Snappy, which was not measured.

The gas columns use the standard 4 and 16 gas per byte, without the EIP-7623 floor. The zero-byte advantage is specific to that pricing: [EIP-7976](https://eips.ethereum.org/EIPS/eip-7976), scheduled for Glamsterdam, sets a floor of 64 gas per calldata byte, zero or not, and a data-heavy transaction that pays this floor would be charged on length alone.

### Proof size

The counts below come from the same block. Each MPT proof goes to a trie root in the execution header (`transactionsRoot` or `withdrawalsRoot`). Each SSZ branch goes to the root of the `transactions` or `withdrawals` field of the `ExecutionPayload`, so its length is the depth set by the list limit plus the length mix-in:

- **Transaction.** The median MPT proof is 1,354 bytes including the transaction, and the largest 18,765, driven by a large transaction in the final node. An SSZ branch to an element of `Transactions` is 21 siblings (20 levels for the `2^20` limit, plus the mix-in), 672 bytes, whatever the size of the element. The verifier also needs the transaction itself (a median of 180 bytes for the 229 type-2 transactions), which the MPT figure already contains.
- **Withdrawal.** A median of 621 bytes, leaf included, compares with 5 siblings (4 levels for the limit of 16, plus the mix-in), 160 bytes, plus the 44-byte withdrawal.

These depths follow the Fulu limits (`2^20` transactions, 16 withdrawals); Gloas turns `Transactions` and `Withdrawals` into `ProgressiveList` types, which changes both branches. For transactions, the outer list becomes a `ProgressiveList`, and each element, one transaction, becomes a `ProgressiveList[Byte]` that still holds RLP bytes.

## Decoding in Solidity

Neither format has EVM support, so a contract needs its own reader. The project reads calldata with a strict RLP reader and a small SSZ reader, compiled with solc 0.8.30, optimizer 200 runs, EVM version `osaka`.

- **RLP reader.** It must parse each header, check canonical form, and walk through earlier items, since an item's position depends on the lengths before it.
- **SSZ reader.** For a withdrawal it checks the total length, reads at a constant offset, and swaps endianness. An EIP-6404 transaction is a union of variants, one per transaction type, and its first payload byte, the union selector, says which variant follows (7 for a type-2 transaction with a recipient). For a transaction the reader checks only the first offset and that selector before reading at a constant offset, while the RLP reader also requires the outer list to end with the input and checks every header it skips. So part of the gap in the two transaction rows comes from less validation; how large a part was not measured. `uint64` needs a byte swap, as the [deposit contract's](https://github.com/ethereum/solidity-deposit-contract) `to_little_endian_64` does in the other direction.

Gas is the cost of the function minus that of a no-op with the same calldata, both already warm, so it excludes intrinsic calldata cost:

| Operation | RLP | SSZ |
|-----------|-----|-----|
| Read `amount` from one withdrawal | 4,102 | 296 |
| Read `amount` from element 0 of 16 | 5,489 | 518 |
| Read `amount` from element 15 of 16 | 15,885 | 518 |
| Decode all fields of all 16 | 93,069 | 19,776 |
| Read `value` from a real 180-byte type-2 transaction | 6,145 | 944 |
| Read `value` from a real 17,527-byte type-2 transaction | 6,265 | 945 |
| Locate and `keccak256` element 0 of 32 real transactions | 2,886 | 1,699 |
| Locate and `keccak256` element 31 of 32 real transactions | 42,484 | 1,290 |

![Net gas to read a field from each of 16 real withdrawals: RLP rises in a straight line from 5,489 to 15,885 gas with position, while SSZ stays flat at about 518 gas]({{site.url_complet}}/assets/article/blockchain/ethereum/serialization/2026-11-04-ssz-vs-rlp-ethereum-serialization-read-cost.svg)

RLP grows by about 693 gas per element skipped, and SSZ does not depend on position. The ratios (about 14 for one field) depend on the implementation, because this RLP reader favours clarity and an assembly version would be cheaper. The linear growth and the flat line do not depend on it.

- **Size of the skipped data is not the cost.** Each RLP field skipped adds about 680 gas. Reading `value` costs almost the same in a 180-byte and a 17,527-byte transaction, but `value` is field 6 (counting from 0, see the type-2 field order in the annex) and comes before `data`, so this only shows that total size does not matter. Reading field 8, the access list, in the large transaction does skip its 17 KB `data`, and it costs 8,049 gas, 695 more than field 7: the same step. RLP reads a length and jumps, so the cost follows the number of items passed, not the number of bytes.
- **The last two rows compute the same hash.** Both columns use the first 32 transactions of the block, and both take `keccak256` of the same transaction bytes: here the SSZ side is the consensus-layer list of opaque transactions, not EIP-6404. The RLP figure is therefore the walk to the element, and it grows with position. The SSZ figure varies with the length of the element hashed, not with its position.

*Source:* `results/forge.txt` in the verification project, tests `rlpTxField big` and `rlpListTxHash` / `sszListTxHash`.

For comparison with ABI encoding, the gross figures, which include the call:

| Call | Gross gas |
|------|-----------|
| Read `amount` from an ABI-encoded struct argument | 871 |
| No-op that receives the 44 SSZ bytes as `bytes` | 979 |
| SSZ read of `amount` (979 + 296) | 1,275 |

The ABI read is cheaper than even the SSZ no-op. Both calls carry 132 bytes of calldata, since `bytes` adds an offset, a length and padding.

### Committing costs more than reading

The hashing rows above compute the same Keccak hash on both sides, so they measure locating an element. Committing in each format's own way is different, and on the same withdrawal it favours RLP:

| Commitment | Net gas |
|------------|---------|
| `keccak256` of the RLP bytes | 177 |
| `sha256` of the SSZ bytes | 445 |
| `hash_tree_root` in Solidity | 2,732 |

SHA-256 is a precompile, and each hash needs a call, while `keccak256` is an opcode. A root here costs about 15 times a Keccak hash of the bytes. So SSZ reduces the cost of locating a field, and increases the cost of committing to one.

With an SSZ tree, a verifier that wants one field from a large object needs the branch only, rather than the whole object, which is the case EIP-6404 makes for transactions.

## The direction of travel

The status below was read from the EIPs repository at commit `41a838d` and compared with the upstream `master` branch on 2026-11-04.

| Proposal | Status | Fork meta EIP |
|----------|--------|---------------|
| [EIP-7688](https://eips.ethereum.org/EIPS/eip-7688), forward-compatible consensus structures | Review | Scheduled for Inclusion in Glamsterdam ([EIP-7773](https://eips.ethereum.org/EIPS/eip-7773)) |
| [EIP-7916](https://eips.ethereum.org/EIPS/eip-7916), `ProgressiveList` | Review | Required by EIP-7688, not itself listed; [PR #12449](https://github.com/ethereum/EIPs/pull/12449) to add it is open |
| [EIP-7495](https://eips.ethereum.org/EIPS/eip-7495), `ProgressiveContainer` | Review | Same as EIP-7916 |
| [EIP-8016](https://eips.ethereum.org/EIPS/eip-8016), `CompatibleUnion` | Draft | Not listed in EIP-7773 or EIP-8081 |
| [EIP-6404](https://eips.ethereum.org/EIPS/eip-6404), SSZ transactions | Draft | Not listed in EIP-7773 or EIP-8081 |
| [EIP-6466](https://eips.ethereum.org/EIPS/eip-6466), SSZ receipts | Draft | Not listed in EIP-7773 or EIP-8081 |
| [EIP-7807](https://eips.ethereum.org/EIPS/eip-7807), SSZ execution blocks | Draft | Declined for Inclusion in Hegotá ([EIP-8081](https://eips.ethereum.org/EIPS/eip-8081)) |
| [EIP-7919](https://eips.ethereum.org/EIPS/eip-7919), Pureth meta | Stagnant | Not listed |

### Progressive types: scheduled with EIP-7688

A `ProgressiveList` removes the limit from the tree. Instead of one tree of fixed depth, it uses a spine of subtrees of 1, 4, 16, 64 chunks and so on, and appending never moves an existing element. With 21 chunks the tree is:

```mermaid
flowchart TD
    R["hash_tree_root: mix in the length"] --> S1["spine node"]
    S1 --> T1["subtree of 1 chunk: chunk 0"]
    S1 --> S2["spine node"]
    S2 --> T4["subtree of 4 chunks: chunks 1 to 4"]
    S2 --> S3["spine node"]
    S3 --> T16["subtree of 16 chunks: chunks 5 to 20"]
    S3 --> Z["zero: end of the spine"]
```

A 22nd chunk replaces the terminating zero with a new spine node over a 64-chunk subtree. The subtrees already built, and the positions of the chunks in them, do not change. A `ProgressiveContainer` declares `active_fields`, a bit per position, so a field that is removed leaves a gap and the others keep their place. Both serialise like their ordinary counterparts; only the tree differs. The code checks this against the `ssz-specs` vectors, 117 in all with those types among them.

So the consensus layer changes its Merkle tree layouts in Glamsterdam, and its serialisation rules do not change; the contents of some containers do, with [EIP-7732](https://eips.ethereum.org/EIPS/eip-7732), also scheduled in EIP-7773. In the Gloas specification `Validators`, `Balances`, `Attestations` and many others become `ProgressiveList`, and `ExecutionPayloadBid` a `ProgressiveContainer`. A related point from this reading (*derived*, not stated in the EIPs): progressive containers stabilise Merkle positions, not serialised offsets, so a contract that reads SSZ bytes at a constant offset still breaks when a field is added.

Glamsterdam has no mainnet date: the activation table of EIP-7773 is empty for mainnet, and `GLOAS_FORK_EPOCH` is `2**64-1` at `consensus-specs` head. The upstream table has Sepolia at 2026-10-06 and Hoodi at 2026-10-26, and the pinned EIPs commit `41a838d` has only Sepolia.

### Transactions and receipts: not scheduled

EIP-6404 and EIP-6466 are Drafts, and neither appears in the Glamsterdam or the Hegotá meta EIP. EIP-7807, the block-level migration, was declined for Hegotá, and the Pureth meta EIP that bundled them is Stagnant. None of this says they are abandoned; [PR #9788](https://github.com/ethereum/EIPs/pull/9788) on EIP-6404 is still open and the EIP was edited in June 2026. It says that no fork currently includes them.

Recent decisions go the other way on the execution side:

- **Block-level access lists.** [EIP-7928](https://eips.ethereum.org/EIPS/eip-7928), scheduled for Glamsterdam, commits to `keccak256(rlp.encode(...))`, and its size analysis mentions an earlier SSZ-based design.
- **Frame transactions.** [EIP-8141](https://eips.ethereum.org/EIPS/eip-8141), scheduled for Hegotá, defines its payload as an RLP serialization.
- **The Gloas types.** `Transaction` and `BlockAccessList` become `ProgressiveList[Byte]`: a new SSZ tree around bytes that are still RLP. The outer `Transactions` list becomes a `ProgressiveList` of them, as noted under "Proof size".

The boundary therefore moves inside the consensus layer, and the execution layer keeps adding RLP structures. Nothing read here schedules the end of RLP.

## Conclusion

RLP and SSZ answer different questions, and Ethereum's blocks use both, one inside the other.

- **RLP** is compact and untyped. The schema lives in the clients, and a commitment covers the bytes as one unit.
- **SSZ** is typed and positional. Fixed fields sit at known offsets, variable ones behind 4-byte offsets, and limits set the depth of the tree.
- **Both decoders are strict.** Each accepted input has one encoding, and RLP integers need one additional typed check.
- **`hash_tree_root` is a tree over the type.** It cost about four times a flat hash at first on the 16 MB list (about nine times on the real block) and 39 hashes per update, and bytes alone do not determine the type.
- **Measured on one block**, SSZ was 20 to 26% larger, cheaper as calldata for withdrawals, dearer for transactions, and close to RLP after zlib.
- **In Solidity**, reading a field cost 296 gas against 4,102, and committing cost 2,732 against 177.
- **What is scheduled:** EIP-7688 for Glamsterdam, which requires the progressive types. SSZ transactions and receipts are in no fork, and EIP-7807 was declined for Hegotá.

The diagram summarises what each encoding gives and what it costs on the measured block, and what the forks schedule; the numbers are those of the bullets above.

```mermaid
flowchart TD
    B["One block, both encodings,<br/>one inside the other"]
    B --> R["RLP, execution layer<br/>compact and untyped, schema in the clients"]
    B --> S["SSZ, consensus layer<br/>typed and positional, 4-byte offsets"]
    R --> RD["Strict decoder,<br/>integers need a typed check"]
    S --> SD["Strict decoder,<br/>limits set the tree depth"]
    R --> RC["Commitment over the bytes as one unit<br/>keccak256 in Solidity: 177 gas"]
    S --> SC["hash_tree_root over the type<br/>about four times a flat hash first, 39 hashes per update<br/>2,732 gas in Solidity"]
    R --> RR["Reading a field: 4,102 gas"]
    S --> SR["Reading a field: 296 gas"]
    S --> SZ["20 to 26% larger on one block,<br/>close to RLP after zlib"]
    S --> G["Glamsterdam schedules EIP-7688<br/>and the progressive types"]
    R --> N["SSZ transactions and receipts in no fork,<br/>EIP-7807 declined for Hegotá"]
```

![Mindmap of SSZ versus RLP covering the RLP rules, the SSZ layout, hash_tree_root, the measurements on one mainnet block and the direction of travel]({{site.url_complet}}/assets/article/blockchain/ethereum/serialization/2026-11-04-ssz-vs-rlp-ethereum-serialization-mindmap.png)

## Annex

### Key Terms

The table defines the encoding and merkleization terms the article uses for both formats.

| Term | Definition |
|------|------------|
| **Serialisation** | Writing a structured value as bytes so that it can be stored, sent or hashed. |
| **Canonical encoding** | The only encoding a decoder accepts for a value, so that equal values have equal bytes. |
| **Self-describing format** | A format whose bytes reveal their structure. RLP reveals strings and lists, SSZ reveals nothing. |
| **RLP** | Recursive Length Prefix, the execution layer's encoding of byte strings and nested lists. |
| **SSZ** | Simple Serialize, the consensus layer's typed encoding and its merkleization rules. |
| **Merkle-Patricia trie** | The execution layer's authenticated key-value trie, built from RLP nodes and Keccak-256. |
| **Fixed-size type** | An SSZ type whose encoded length is known from the type alone. |
| **Variable-size type** | A list, a bitlist, or any type containing one. |
| **Offset** | A 4-byte little-endian position of a variable body, relative to the enclosing object. |
| **Container** | An SSZ type with named fields of possibly different types. |
| **Vector** | An SSZ sequence of exactly N elements. |
| **List** | An SSZ sequence of at most N elements, where N is not serialised. |
| **Sentinel bit** | The `1` bit above the last element of a `BitList`, which marks its length. |
| **Chunk** | A 32-byte unit of SSZ merkleization. |
| **Merkleization** | Building a binary hash tree over chunks, padded with zero chunks to a power of two. |
| **Hash tree root** | The Merkle root of an SSZ value, computed with SHA-256 from its type and content. |
| **Length mix-in** | Hashing a list's root with its length, so that trailing zero elements change the root. |
| **Summary** | A value in which a subtree is replaced by its root, keeping the same hash tree root. |
| **Progressive list** | A list merkleized over subtrees of growing width, with no limit fixing its depth. |
| **Active fields** | The bit per position of a `ProgressiveContainer`, which keeps fields at stable Merkle positions. |

### Security Implementation Checklist

#### RLP readers

Each row is a check that an on-chain RLP reader must make, with what goes wrong without it.

| Check | Security requirement | Failure mode if violated |
|:---:|------------|------------|
| ☐ | Reject a single byte below `0x80` written with a prefix. | Two encodings of one value, so equal values can hash differently. |
| ☐ | Reject long forms for payloads under 56 bytes and lengths with a leading zero. | Same malleability through the length field. |
| ☐ | Reject trailing bytes after the outer item. | Attacker-chosen data sits beside a value that still decodes. |
| ☐ | Bound every item by its enclosing list, not by the whole input. | An inner item reads beyond its parent, so fields can be forged across boundaries. |
| ☐ | Reject leading zeros in integers at the typed step. | Structural decoding alone accepts `820004`, a second encoding of 4. |
| ☐ | Check the field count of each list against the schema. | Extra or missing fields are read as something else. |
| ☐ | Bound the list walk when the index comes from a caller. | Gas grows with position, which can be used to exhaust a call. |

#### SSZ readers

The same for an SSZ reader, whose rules follow from offsets, limits and the type.

| Check | Security requirement | Failure mode if violated |
|:---:|------------|------------|
| ☐ | Require the first offset to equal the end of the fixed part. | A gap can hide bytes, and two encodings exist for one value. |
| ☐ | Require offsets to be non-decreasing and within the input. | Bodies overlap or read out of bounds. |
| ☐ | Enforce list limits when decoding. | The value exceeds what the type allows and has no valid root. |
| ☐ | Require exact length for fixed-size types. | Spare bytes go unnoticed. |
| ☐ | Reject `Boolean` bytes other than 0 and 1, set padding bits, and a `BitList` with no sentinel. | Several encodings of one value. |
| ☐ | Convert endianness on every integer read. | A contract reads a wrong amount with no revert. |
| ☐ | Do not hash serialised bytes in place of `hash_tree_root`. | The digest never matches the protocol's root. |
| ☐ | Tie a compared root to a known type or domain. | Different types can share bytes and a root. |

### Integration Notes

Each row pairs a property of the two encodings with what a contract or tool that crosses the layers should do.

| Behaviour | What an integrator should do |
|-----------|------------------------------|
| `transactionsRoot` in the execution header and the `transactions` root of the consensus layer differ for the same transactions. | Pick the commitment that matches the proof format. They cannot be converted into each other. |
| `Transaction` is opaque bytes on the consensus side. | Parse it as an EIP-2718 envelope. An SSZ branch to it proves bytes, not fields. |
| An SSZ `uint64` is little-endian, and an EVM word is big-endian. | Swap bytes. Check the result against a known value. |
| A fixed offset depends on the container layout of a fork. | Treat offsets like generalized indices: version them by fork. |
| `Uint256` costs a 32-byte field in SSZ even for small values. | Compare calldata gas, not lengths. Zeros are cheap under EIP-2028 pricing, but not for a transaction that pays the EIP-7623 or EIP-7976 floor. |
| The EIPs still say `uint64` and `Bitlist`, while `ssz-specs` says `Uint64` and `BitList`. | Treat these as renames, not as different types. |

### EIP-6404 transaction layout

A type-2 transaction, as the RLP reader sees it, is a type byte `02` followed by a list of 12 fields, numbered from 0:

| # | Field | # | Field |
|---|-------|---|-------|
| 0 | `chain_id` | 6 | `value` |
| 1 | `nonce` | 7 | `data` |
| 2 | `max_priority_fee_per_gas` | 8 | `access_list` |
| 3 | `max_fee_per_gas` | 9 | `y_parity` |
| 4 | `gas` | 10 | `r` |
| 5 | `to` | 11 | `s` |

The verification code reads EIP-6404 as a container of two variable-size fields, so it starts with two 4-byte offsets:

- **Payload.** A union: one selector byte, 7 for a type-2 transaction with a recipient, then the variant, a progressive container with the fixed part below.
- **Signature.** 66 bytes: one zero byte, then `r`, `s` and `y_parity`.

| Field of the type-2 variant | SSZ type | Bytes in the fixed part |
|-------|------|-------|
| `type_` | `Uint8` | 1 |
| `chain_id` | `Uint256` | 32 |
| `nonce` | `Uint64` | 8 |
| `max_fees_per_gas` | container of one `Uint256` | 32 |
| `gas` | `Uint64` | 8 |
| `to` | `Bytes20` | 20 |
| `value` | `Uint256` | 32 |
| `input_` | `ProgressiveByteList` | 4 (offset) |
| `access_list` | `ProgressiveList[AccessTuple]` | 4 (offset) |
| `max_priority_fees_per_gas` | container of one `Uint256` | 32 |
| Total | | 173 |

`value` therefore sits at 1 + 101 bytes after the start of the payload, whatever the transaction holds. The growth over RLP comes from the four 32-byte integers, which RLP writes with no leading zeros, and from the offsets and the selector.

*Source:* `python/eip6404.py` in the verification project, a reading of the Draft.

## Frequently Asked Questions

**Q: Why does integer 0 encode to `80` and not `00` in RLP?**

Integers are big-endian strings with no leading zero, so 0 is the empty string, whose encoding is `80`. `00` is the one-byte string `0x00`. Reading it as an integer is refused at the typed step.

**Q: How does an SSZ decoder find the length of a list inside a container, when no length is stored?**

It subtracts offsets. A body runs from its own offset to the next offset, and the last body runs to the end of the data. The number of elements is that span divided by the element size. For a list of variable-size elements it is the first offset divided by 4.

**Q: What is the difference between a `Vector` and a `List` with the same elements?**

Alone, they serialise identically. They differ in two ways:

- Inside a container, a list adds an offset, as it is variable-size.
- In the tree, a list has its width set by the limit, and its length is mixed in.

**Q: Why is `hash_tree_root` more expensive than one SHA-256, and why is it used anyway?**

It hashes every level of a tree, and on the 16,000,000-byte list that took about four times the compressions of a flat hash. After that an update costs one branch: 39 hashes or 78 compressions, against 250,001 compressions for rehashing flat. It also allows a proof of one field, and a subtree can stand in for its root.

**Q: Two types give the same SSZ bytes and root. How can that be safe?**

Both sides must already know the type, so the root alone is not a statement about what the value is. The consensus layer signs with a domain and has one type per context. A contract must provide that context itself, by fixing the type and the position being proven.

**Q: A contract reads the third field of many RLP items and hashes each one. Would SSZ reduce its total cost?**

Reading would be cheaper, as the field offset is constant.

Hashing depends on what must match. If the contract needs the protocol's `hash_tree_root`, it pays for SHA-256 precompile calls, 2,732 gas here against 177 for `keccak256` over the RLP bytes. Calldata may rise or fall with the share of zero bytes. So the answer needs a measurement of the three costs together.

**Q: Are SSZ transactions coming in Glamsterdam?**

No fork lists them. EIP-6404 and EIP-6466 are Drafts, absent from EIP-7773 and EIP-8081. Glamsterdam schedules EIP-7688, whose Gloas types keep transactions as opaque bytes inside a progressive list.

## Gaps

The points below were not settled by the sources or by the runs.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| Sizes come from one block, the latest finalized when the data was taken, and a planned sample of one epoch was not run. | The ratios describe slot 15,580,704 and its mix of 229 type-2, 25 legacy, 3 blob and 3 set-code transactions; they may differ on other blocks. | Repeat `measure_sizes.py` over many blocks. |
| The EIP-6404 conversion has no upstream vectors, and the EIP is a Draft. | The transaction SSZ sizes and the 945 gas read are a reading of the text. | Compare with an EIP-6404 implementation or later vectors. |
| Snappy was not measured, as the Python standard library has no codec. | The zlib columns only suggest the wire comparison. | Re-run with a Snappy implementation on the same bytes. |
| The share of the transaction-read gap due to the RLP reader's extra validation was not measured. | The 6,145 against 944 gas rows overstate the format difference by an unknown amount. | Give `sszTxValue` in the verification project checks comparable to the RLP reader's and re-measure. |
| The Solidity readers are written for clarity. | An assembly RLP reader would lower the RLP figures, and the ratios with them. | Measure a production library, keeping the same strictness. |
| EIP-6466 receipts were not converted. | No size comparison exists for receipts. | The containers of EIP-6466, with [EIP-8116](https://eips.ethereum.org/EIPS/eip-8116) (replaces `cumulativeGasUsed` with `gasUsed` in receipts), which it requires. |
| The rules were read from the `ssz-specs` Python source; the Lean specification was not read, and vectors are `v0.1.0`, older than the head that was read. | A divergence after the release would not show in the vectors. | `lean/` in `ethereum/ssz-specs`, and vectors of a later release. |
| PR #12449 is open, with merge conflicts, and EIP-7773 was read on one date. | EIP-7495 and EIP-7916 may become formally listed, and activation rows change quickly. | EIP-7773 and the PR at reading time. |
| Historical reasons for leaving RLP come from the book, which describes the v1.3.0 spec. | The motives are a secondary account. | Issues linked in the book's SSZ chapter. |
| The remark that progressive containers leave serialised offsets unstable is derived, not stated by an EIP. | Integrators should test it for their case. | EIP-7495 and any reader of SSZ bytes on-chain. |

## References

- [Claude Code](https://claude.com/product/claude-code)

### Analyzed source

- [ethereum/ssz-specs](https://github.com/ethereum/ssz-specs), normative SSZ source — release [v0.1.0](https://github.com/ethereum/ssz-specs/releases/tag/v0.1.0), commit [`7bce07ff7d51b1a3c66ff4e2bd3233ac248ede70`](https://github.com/ethereum/ssz-specs/tree/7bce07ff7d51b1a3c66ff4e2bd3233ac248ede70), and code read at [`fcfb114f53768e08d74640e2b40b0d44d03ba099`](https://github.com/ethereum/ssz-specs/tree/fcfb114f53768e08d74640e2b40b0d44d03ba099), 2026-11-04
- [ethereum/consensus-specs](https://github.com/ethereum/consensus-specs) — analyzed at commit [`065bcd5c6ad96186cd2c0ac1c435f620a0b25373`](https://github.com/ethereum/consensus-specs/tree/065bcd5c6ad96186cd2c0ac1c435f620a0b25373), 2026-11-04; upstream head at that date was [`204fb4a19774eabb7a2e91505365deed6b8afef8`](https://github.com/ethereum/consensus-specs/tree/204fb4a19774eabb7a2e91505365deed6b8afef8), checked for the Gloas epoch and types
- [ethereum/consensus-specs at `802485e`](https://github.com/ethereum/consensus-specs/tree/802485ec74a6986542bd53bf153189623aab440c), the last commit with `ssz/simple-serialize.md`, before [`498449f`](https://github.com/ethereum/consensus-specs/commit/498449f83228304263b05cce1b052f44b7531d8c)
- [ethereum/execution-specs](https://github.com/ethereum/execution-specs) — analyzed at commit [`aaae5abd382b6c0612add96bd8400d6fa4eb0617`](https://github.com/ethereum/execution-specs/tree/aaae5abd382b6c0612add96bd8400d6fa4eb0617), 2026-11-04
- [ethereum/ethereum-rlp](https://github.com/ethereum/ethereum-rlp) — analyzed at commit [`8c0a5af58259b3457952cdfa6a58f61fcface6df`](https://github.com/ethereum/ethereum-rlp/tree/8c0a5af58259b3457952cdfa6a58f61fcface6df), equal to upstream head, 2026-11-04
- [ethereum/go-ethereum](https://github.com/ethereum/go-ethereum) — `rlp` package at commit [`8b8bb43a732d5d3441c646e62352d25bdaccb30f`](https://github.com/ethereum/go-ethereum/tree/8b8bb43a732d5d3441c646e62352d25bdaccb30f), 2026-11-04
- [ethereum/EIPs](https://github.com/ethereum/EIPs) — analyzed at commit [`41a838decba33325d01bd99b1cd6072c51214fac`](https://github.com/ethereum/EIPs/tree/41a838decba33325d01bd99b1cd6072c51214fac), compared with [`46976b2a9bf99f727fb87dc8c809e3a3cdc6b445`](https://github.com/ethereum/EIPs/tree/46976b2a9bf99f727fb87dc8c809e3a3cdc6b445), 2026-11-04
- [ethereum/tests](https://github.com/ethereum/tests) — `RLPTests` at commit [`c67e485ff8b5be9abc8ad15345ec21aa22e290d9`](https://github.com/ethereum/tests/tree/c67e485ff8b5be9abc8ad15345ec21aa22e290d9), 2026-11-04
- [ethereum/solidity-deposit-contract](https://github.com/ethereum/solidity-deposit-contract) — analyzed at commit [`5bf2741b50c58b844225f89018041c5d54726f8e`](https://github.com/ethereum/solidity-deposit-contract/tree/5bf2741b50c58b844225f89018041c5d54726f8e), 2026-11-04
- [benjaminion/upgrading-ethereum-book](https://github.com/benjaminion/upgrading-ethereum-book) — analyzed at commit [`e013f03c85a050f4fec6a3fa352672ddbdb197ce`](https://github.com/benjaminion/upgrading-ethereum-book/tree/e013f03c85a050f4fec6a3fa352672ddbdb197ce), 2026-11-04
- [Verification code](https://github.com/rya-sge/access-denied/tree/master/verification/ssz-vs-rlp-ethereum-serialization) for this article

### Specifications

- [EIP-778: Ethereum Node Records](https://eips.ethereum.org/EIPS/eip-778)
- [EIP-2028: Transaction data gas cost reduction](https://eips.ethereum.org/EIPS/eip-2028)
- [EIP-2718: Typed Transaction Envelope](https://eips.ethereum.org/EIPS/eip-2718)
- [EIP-6404: SSZ transactions](https://eips.ethereum.org/EIPS/eip-6404)
- [EIP-6466: SSZ receipts](https://eips.ethereum.org/EIPS/eip-6466)
- [EIP-7495: SSZ ProgressiveContainer](https://eips.ethereum.org/EIPS/eip-7495)
- [EIP-7623: Increase calldata cost](https://eips.ethereum.org/EIPS/eip-7623)
- [EIP-7685: General purpose execution layer requests](https://eips.ethereum.org/EIPS/eip-7685)
- [EIP-7688: Forward compatible consensus data structures](https://eips.ethereum.org/EIPS/eip-7688)
- [EIP-7702: Set Code for EOAs](https://eips.ethereum.org/EIPS/eip-7702)
- [EIP-7732: Enshrined Proposer-Builder Separation](https://eips.ethereum.org/EIPS/eip-7732)
- [EIP-7773: Hardfork Meta - Glamsterdam](https://eips.ethereum.org/EIPS/eip-7773)
- [EIP-7807: SSZ execution blocks](https://eips.ethereum.org/EIPS/eip-7807)
- [EIP-7916: SSZ ProgressiveList](https://eips.ethereum.org/EIPS/eip-7916)
- [EIP-7919: Pureth Meta](https://eips.ethereum.org/EIPS/eip-7919)
- [EIP-7928: Block-Level Access Lists](https://eips.ethereum.org/EIPS/eip-7928)
- [EIP-7976: Increase Calldata Floor Cost](https://eips.ethereum.org/EIPS/eip-7976)
- [EIP-8016: SSZ CompatibleUnion](https://eips.ethereum.org/EIPS/eip-8016)
- [EIP-8081: Hardfork Meta - Hegotá](https://eips.ethereum.org/EIPS/eip-8081)
- [EIP-8116: Replace cumulative receipt fields](https://eips.ethereum.org/EIPS/eip-8116)
- [EIP-8141: Frame Transaction](https://eips.ethereum.org/EIPS/eip-8141)

### Books and proposals tracking

- [Upgrading Ethereum](https://eth2book.info/), chapters "SSZ: Simple Serialize" and "Hash Tree Roots and Merkleization"
- [PR #12449: Update EIP-7773: Add EIP-7495 and EIP-7916 to Glamsterdam](https://github.com/ethereum/EIPs/pull/12449)
- [PR #9788: Update EIP-6404: Add some suggestions or corrections](https://github.com/ethereum/EIPs/pull/9788)

### Related articles

- [When a Merkle Proof Breaks at a Hard Fork: Beacon State Proofs from Deneb to Gloas]({{site.url_complet}}/2026/11/04/beacon-state-proofs-hard-fork-deneb-to-gloas/)
- [Ethereum's Hidden Contracts: The System Contracts Behind Every Block]({{site.url_complet}}/2026/11/04/ethereum-system-contracts/)
- [Solidity ABI Encoding – Overview]({{site.url_complet}}/2025/07/29/solidity-abi-encoding-overview/)
- [Merkle Patricia Forestry on Cardano — How It Differs From Other Merkle Trees]({{site.url_complet}}/2026/08/28/merkle-patricia-forestry-cardano/)
- [Ethereum Upgrade Glamsterdam - Overview]({{site.url_complet}}/2026/10/23/ethereum-glamsterdam-upgrade-overview/)
- [Reading Ethereum State Without Trusting the RPC - eth_getProof Step by Step]({{site.url_complet}}/2026/12/02/eth-getproof-state-verification-step-by-step/)
