---
layout: post
title: "OpenZeppelin MerkleProof from 3.4 to 5.7 - What Changed and What Auditors Check"
date:   2026-12-03
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: blockchain solidity security
tags: merkle-tree solidity audit security openzeppelin ethereum
description: "Every change to OpenZeppelin's MerkleProof from 3.4 to 5.7, from the git history: multiproofs, the 4.9.2 fix, custom errors and hashers, checks per version."
image: /assets/article/blockchain/solidity/merkle-proof/2026-12-03-openzeppelin-merkleproof-changes-3-4-to-5-7-mindmap.png
isMath: false
isMermaid: true
---

Most Solidity contracts that check a Merkle proof call OpenZeppelin's `MerkleProof` library, and many of them were written against an old release. The library went from one function in 3.4 to sixteen in 5.1. Along the way it gained multiproofs and shipped a bug that let forged multiproofs pass from 4.7.0 to 4.9.1. In 5.0 it also changed what the multiproof functions revert with on malformed input: a custom error replaced a revert string and, for empty input, an overflow panic. With the default hash, single-leaf checks never revert: a proof that does not match makes `verify` return false in every version. An auditor who reads the current documentation can therefore describe a function that the audited contract does not have, or miss a bug that the project's version still contains.

This article follows the file release by release, as the git history records it, and ends with what to check for each version range. A script reads `MerkleProof.sol` at 25 release tags and runs 17 checks on the main statements below; eight Foundry tests run five vendored versions side by side, and a second script traces the multiproof forgery step by step. The tests are listed in the [Annex](#tests-in-the-verification-directory). Both are in the [verification directory](https://github.com/rya-sge/access-denied/tree/master/verification/openzeppelin-merkleproof-changes-3-4-to-5-7). The bugs that sit around the library call (leaf design, claim records, root setters) are covered in [Auditing Merkle Proofs in Solidity]({{site.url_complet}}/2026/12/02/merkle-proofs-solidity-airdrop-audit/) and are not repeated here.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes Solidity and git. It relies on the following without deriving them:

- **Merkle proof and sorted pairs.** A proof is the list of sibling hashes from a leaf to the root. OpenZeppelin hashes the smaller of two nodes first, so `H(a, b) == H(b, a)` and a proof needs no left or right flags.
- **Multiproof.** One proof for several leaves at once: the verifier consumes the leaves, a list of sibling hashes and one boolean flag per hashing step, which says whether the second input comes from the queue of leaves and computed hashes or from the proof.
- **Revert data.** A failed call returns either an `Error(string)` reason, a custom error selector, or a `Panic(uint256)` code such as `0x11` for an arithmetic overflow. Callers that decode revert data depend on which one they get.
- **Release branches.** OpenZeppelin cuts a `release-vX.Y` branch before each minor release; fixes are often committed there and merged back to `master` later, under another commit id.
- **`git show <tag>:<path>`.** Prints a file as it was at a tag without checking anything out.

## How the history was read

Each version of the file was printed with `git show <tag>:<path>` from a full clone of the repository and compared between tags with `git diff`. The traps met on the way, such as `git tag --contains` naming the wrong release for a fix, are listed in the [Annex](#traps-in-the-git-history). The clone holds 153 tags; the history of v5.7.0 has 4,162 commits. One of them matters during an audit: release dates are not in version order, so a project last updated in 2024 can still be on 4.x.

## The file, release by release

The diagram groups the releases by the change an auditor has to know about. A script, `scripts/api_by_tag.py`, reads the file at all 25 tags and runs 17 checks on the main statements of this section: functions per release, hashing method, warnings, the multiproof checks, error style, variable names, header lines and identical files. Its output is `api_by_tag_output.txt`.

The releases the diagram leaves out did not change the behaviour of the file: 4.1 to 4.3, 4.4.1 and 4.4.2, which changed only the header line, the patch releases of 4.7, 4.8 and 5.0, 4.9.0 and 4.9.1, where 4.9.0 only reformatted the code and added an `unchecked` block, 4.9.3 to 4.9.6, 5.2 to 5.5, and 5.6.1.

```mermaid
flowchart LR
    A["3.4: verify only"] --> B["4.0: moved to utils"]
    B --> C["4.4: processProof"]
    C --> D["4.5: assembly hashing"]
    D --> E["4.6: 64-byte leaf warning"]
    E --> F["4.7: multiproofs (bug), calldata"]
    F --> G["4.8: multiproof caution"]
    G --> H["4.9.2: multiproof fix (fix)"]
    H --> I["5.0: custom error"]
    I --> J["5.1: Hashes, custom hashers"]
    J --> K["5.6: allocation moved"]
    style F fill:#FDEEEE,stroke:#B54A4A
    style H fill:#E8F4EA,stroke:#3A7D44
```

The red box is the release that introduced the multiproof bug and the green box the release that fixed it; their labels say the same without the colours.

### 3.4: one function

3.4.2 is a late patch of the 3.x line, released after 4.0.0; its two CHANGELOGs date it 24 July and 26 August 2021 (see [Gaps](#gaps)). In 3.4.2 the library is a single function, `verify(proof, root, leaf)`, in `contracts/cryptography/MerkleProof.sol`, for compilers from 0.6.0 to below 0.8.0. It walks the proof, hashes each pair with `keccak256(abi.encodePacked(...))` after putting the smaller value first, and compares the result with the root. The documentation says only that "each pair of leaves and each pair of pre-images are assumed to be sorted"; it has no warning about the leaf format.

### 4.0 to 4.4: new path, then `processProof`

4.0.0 (23 March 2021) moved the file one folder down, under `utils`, and required solc 0.8; the function did not change. The import path therefore tells the two lines apart (see [Finding the version](#finding-the-version-a-project-compiles)). Between 4.0 and 4.3 the header also gained a pointer to the `merkletreejs` JavaScript library for building proofs, with keccak256 and pair sorting enabled.

4.4.0 (25 November 2021) split `verify` in two. `processProof(proof, leaf)` returns the root rebuilt from the leaf, and `verify` compares it with the expected root. A contract can then store or compare the rebuilt root itself.

### 4.5 and 4.6: assembly hashing and the 64-byte warning

4.5.0 (9 February 2022) replaced `abi.encodePacked` with a private `_efficientHash`, which writes the two words to the scratch space at memory `0x00` to `0x3f` and hashes those 64 bytes. The commit (`cafd900a`) is titled "Fix memory leak in merkle verification": `abi.encodePacked` allocates new memory on every step of the loop. The bytes hashed are the same, so every root is unchanged; the root-equality test (test 1) rebuilds one root with 4.4.2, 4.9.6, 5.0.2 and 5.7.0 and gets the same value.

4.6.0 (26 April 2022) added the warning that has stayed in the file since:

> WARNING: You should avoid using leaf values that are 64 bytes long prior to hashing, or use a hash function other than keccak256 for hashing leaves. This is because the concatenation of a sorted pair of internal nodes in the merkle tree could be reinterpreted as a leaf value.

The library did not change; the risk existed in 3.4 as well. Hashing each leaf twice, as OpenZeppelin's JavaScript library does, removes it: the last preimage of a leaf is then a 32-byte hash, which cannot be read as two concatenated nodes. A contract built before April 2022 was written without this warning in front of its authors, which makes the leaf format the first thing to read in old code.

### 4.7 and 4.8: multiproofs and calldata

4.7.0 (29 June 2022) went from two functions to eight. It added a calldata version of each existing function, which reads the proof from calldata instead of copying it to memory, and four multiproof functions: a verify and a process function, each in a memory and a calldata version. In every calldata version only the proof and the flags are in calldata; the leaves stay a memory array.

*Implementation:* `verifyCalldata`, `processProofCalldata`, `multiProofVerify`, `processMultiProof`, `multiProofVerifyCalldata`, `processMultiProofCalldata`.

`processMultiProof` rebuilds the root from a queue. At each step it takes one value from the leaves, or from the hashes it has computed once the leaves run out, and a second value either from the same queue or from the proof, as the flag says. Each step writes one entry of a `hashes` array, so the number of steps, `totalHashes`, is the number of flags. Before the loop the function checks that the three counts balance:

```solidity
// v4.7.0 to v4.9.1, processMultiProof
// 4.9.2 to 5.0.2 read proof.length into proofLen; 5.1.0 drops proofLen and renames totalHashes to proofFlagsLen
require(leavesLen + proof.length - 1 == totalHashes, "MerkleProof: invalid multiproof");
```

4.8.0 (8 November 2022) added a caution to each multiproof function, "Not all merkle trees admit multiproofs". It concerns the shape of the tree, not the bug fixed later: the documentation of `processMultiProof` says it is sufficient that the tree is complete and that the leaves to be proven are given in the reverse of their order in the tree. The same release replaced the recommended JavaScript library, `merkletreejs`, with OpenZeppelin's own `@openzeppelin/merkle-tree`, and added to the 64-byte warning that this library "generates merkle trees that are safe against this attack out of the box". "This attack" is the 64-byte leaf confusion of the warning.

4.9.0 (23 May 2023) reformatted the flag ternary and wrapped the final `hashes[totalHashes - 1]` read in an `unchecked` block. That read sits inside `if (totalHashes > 0)`, so the subtraction cannot wrap, and the behaviour is unchanged.

### 4.9.2: the multiproof fix

The count checked before the loop is necessary but not sufficient. Nothing checked that the loop consumed every element of `proof`, and the `hashes` array is allocated with zeros, so a crafted set of flags can make the loop read a hash slot that has not been computed yet, a zero, while an unused proof element keeps the count balanced. The advisory [GHSA-wprv-93r4-jj2p](https://github.com/advisories/GHSA-wprv-93r4-jj2p) (CVE-2023-34459, moderate) states the consequence:

> A contract may be vulnerable if it uses multiproofs for verification and the merkle tree that is processed includes a node with value 0 at depth 1 (just under the root). This could happen inadvertently for balanced trees with 3 leaves or less, if the leaves are not hashed. This could happen deliberately if a malicious tree builder includes such a node in the tree.

The affected range is 4.7.0 to 4.9.1 of both `@openzeppelin/contracts` and `@openzeppelin/contracts-upgradeable`. Single-leaf proofs (`verify`, `processProof` and their calldata versions) were never affected.

#### A forged multiproof, step by step

The smallest vulnerable tree has two leaves, one of which is zero, stored unhashed: its root is `H(0, x)`, where `x` is the other leaf. In a two-leaf tree the leaves are the nodes at depth 1, so this is the advisory's condition. The attacker submits one leaf that is not in the tree, the proof `[x, junk]` and the flags `[true, false]`. The count check passes, since 1 leaf + 2 proof elements − 1 = 2 flags, and the loop of 4.8.3 runs twice:

| Step | Flag | First input `a` | Second input `b` | Entry written | `proofPos` after |
|---|---|---|---|---|---|
| 0 | true | `leaves[0]`, the forged leaf | `hashes[0]`, not written yet: 0 | `hashes[0] = H(leaf, 0)` | 0 |
| 1 | false | `hashes[1]`, not written yet: 0 | `proof[0] = x` | `hashes[1] = H(0, x)` | 1 |

The function returns the last entry, `hashes[1] = H(0, x)`, which is the root. The forged leaf went into `hashes[0]`, and no later step reads it, so the result does not depend on the leaf at all: the forgery test passes a second, different leaf and 4.8.3 accepts it too. `proof[1]` is never read; it is there only to balance the count.

Each zero comes from the slot that the same step is about to write. With this flag pattern the last step pairs one of these zeros with a proof element, so the forgery works only when the root is `H(0, x)` for some `x`: the zero read stands in for a node just under the root. That matches the advisory, which names a node with value 0 at depth 1; whether other flag patterns need a different condition is open (see [Gaps](#gaps)).

In the diagram, the labelled arrows are the two inputs of each step; the dotted arrow leads to the hash that no step reads.

```mermaid
flowchart LR
    L0["leaves[0]: forged leaf"] -->|"a"| H0["Step 0, flag true<br/>hashes[0] = H(leaf, 0)"]
    Z0["hashes[0] before it is written: 0"] -->|"b"| H0
    Z1["hashes[1] before it is written: 0"] -->|"a"| H1["Step 1, flag false<br/>hashes[1] = H(0, x)"]
    P0["proof[0]: x"] -->|"b"| H1
    P1["proof[1]: junk, never read"]
    H0 -.-> U["never read again"]
    H1 --> R["returned: H(0, x), equal to the root"]
    R --> C["4.9.2 check: proofPos 1, proof length 2: revert"]
```

Who builds the tree sets the severity. With leaves hashed by `@openzeppelin/merkle-tree` and a root the contract controls, no leaf or depth-1 node is zero by accident; a user-supplied root or unhashed leaves make the forgery practical. The advisory's workarounds follow the same line: hash the leaves, do not insert empty nodes, and do not accept user-provided roots without rebuilding the first level.

4.9.2 (16 June 2023) adds one check after the loop, in both `processMultiProof` and `processMultiProofCalldata`: every proof element must have been read. The check sits inside `if (totalHashes > 0)`, so it runs only when there is at least one flag; with no flags the function still returns the leaf or `proof[0]` unchecked, which is the empty set described below. In the example `proofPos` ends at 1 and the proof has 2 elements, so 4.9.2 reverts.

```solidity
// v4.9.2, after the loop
require(proofPos == proofLen, "MerkleProof: invalid multiproof");
```

The same forgery, with a contract around it, is case 7 of [Auditing Merkle Proofs in Solidity]({{site.url_complet}}/2026/12/02/merkle-proofs-solidity-airdrop-audit/#7-the-library-version-multiproofs-in-openzeppelin-470-to-491).

*Implementation:* fix commit `4d2383e1`. The table above is the output of `scripts/forgery_trace.py`, which first checks the loop lines in the vendored 4.8.3 file. The forgery test, test 8, runs the same inputs on 4.8.3, 4.9.6 and 5.7.0.

### 5.0: a custom error instead of a string or a panic

5.0.0 (5 October 2023) raised the pragma to `^0.8.20` and replaced both revert strings with one custom error. It also moved the `- 1` of the count check to the other side, as `+ 1`. The old form subtracts 1 from a sum that can be zero: with no leaves and no proof, it underflows and the call reverts with `Panic(0x11)` instead of the library's own error. The CHANGELOG entry says so: "Use custom error to report invalid multiproof instead of reverting with overflow panic."

```solidity
// v4.9.2 to v4.9.6 (proofLen is proof.length)
require(leavesLen + proofLen - 1 == totalHashes, "MerkleProof: invalid multiproof");
// v5.0.0 to v5.0.2
if (leavesLen + proofLen != totalHashes + 1) {
    revert MerkleProofInvalidMultiproof();
}
// v5.1.0 and later: same check, other names
if (leavesLen + proof.length != proofFlagsLen + 1) {
    revert MerkleProofInvalidMultiproof();
}
```

The revert data for an invalid multiproof therefore depends on the version. The revert-string, empty-input and forgery tests, numbers 3, 4 and 8, show the three rows in that order:

| Input | 4.7.0 to 4.9.6 | 5.0.0 and later |
|---|---|---|
| Counts do not match | `Error("MerkleProof: invalid multiproof")` | `MerkleProofInvalidMultiproof()` |
| No leaves, no proof, no flags | `Panic(0x11)` (underflow) | `MerkleProofInvalidMultiproof()` |
| Proof element left unread | 4.7.0 to 4.9.1: no revert, a root is returned (the forgery above); 4.9.2 to 4.9.6: the string above | `MerkleProofInvalidMultiproof()` |

The second row is not the empty set: no leaves and no proof reverts, while no leaves and one proof element is accepted ([below](#the-empty-set-accepted-since-47-documented-since-51)).

The library functions are internal, so a contract only catches these reverts around an external call into another contract. After a move from 4.x to 5.x, a `catch Error(string)` clause no longer matches and the call reverts; a catch-all clause that compares the bytes, or an off-chain decoder, fails without notice.

### 5.1: the `Hashes` library and custom hash functions

5.1.0 (17 October 2024) changed the file most since 4.7. Three changes matter.

- **`Hashes.commutativeKeccak256`.** The private hashing helper moved to a new library, `Hashes`, documented as equivalent to the node hash of the JavaScript library. It still hashes the sorted pair. The hash-equivalence test (test 2) compares it with Keccak-256 of the packed and of the ABI-encoded sorted pair, which are the same 64 bytes for two 32-byte values.
- **Custom hash functions.** Each of the eight functions got a twin that takes a `hasher` of type `function(bytes32, bytes32) view returns (bytes32)`, bringing the library to sixteen functions. The twins are declared `view`, not `pure`, because the hasher type is `view`; a `pure` caller does not compile.
- **New documentation.** The library header gained two notes. A NOTE says the library only supports trees built with a commutative hash, `H(a, b) == H(b, a)`; an IMPORTANT says to "consider memory side-effects when using custom hashing functions that access memory in an unsafe way". Each multiproof function gained a NOTE on the empty set (below).

The IMPORTANT note does not name the memory at risk. The multiproof loop keeps the leaves, the `hashes` array and, in the memory variants, the proof in memory that Solidity has already allocated, below the free memory pointer stored at `0x40`. The default hash writes only to the scratch space `0x00` to `0x3f`, which the Solidity documentation reserves for hashing and allows to be used between statements.

A custom hasher in assembly that writes below the free memory pointer, for example at a fixed address from `0x80`, where allocations start, can overwrite those arrays while the loop still reads them. One that writes only to the scratch space, or beyond the free memory pointer, does not.

The custom-hasher test (test 6) shows what the commutativity NOTE means in practice. With the commutative Keccak as the hasher, the custom variant gives the same result as the default one. With an ordered hash, Keccak-256 of `a` then `b`, the library always passes the computed value first and the sibling second. In a two-leaf tree whose root hashes the left leaf then the right one, proving the left leaf rebuilds that root; proving the right leaf hashes the two in the other order and gets a different value.

The same release added `MerkleTree`, an on-chain tree that a contract appends to, described in [OpenZeppelin v5 Data - Overview]({{site.url_complet}}/2025/07/29/openzeppelin-data-structure/). 5.3.0 (9 April 2025) exposed the non-commutative pair hash of `Hashes`, as an internal function that was private before, and added an update function to `MerkleTree`; neither changes `MerkleProof`.

*Implementation:* `utils/structs/MerkleTree.sol`, `Hashes.efficientKeccak256`, `MerkleTree.update`.

### The empty set: accepted since 4.7, documented since 5.1

A multiproof with no leaf and one proof element is valid: with no flags and no leaves, `processMultiProof` returns `proof[0]`, so `multiProofVerify` returns true when `proof[0]` equals the root. The 5.1.0 NOTE describes it:

> NOTE: The _empty set_ (i.e. the case where `proof.length == 1 && leaves.length == 0`) is considered a no-op, and therefore a valid multiproof (i.e. it returns `proof[0]`). Consider disallowing this case if you're not validating the leaves elsewhere.

The root is public, so any caller can build this proof: no leaves, the root as the only proof element, no flags. It matters when a contract acts on a successful verification without looking at the leaves, for example a function that marks a batch as processed or increments a counter each time `multiProofVerify` returns true.

The behaviour is older than the note. The branch that returns `proof[0]` is in the 4.7.0 code, and the empty-set test (test 5) shows 4.9.6 accepting the empty set exactly as 5.7.0 does. A contract on 4.7 to 5.0 had no warning in its library's source.

### 5.2 to 5.7: one gas change

The file is byte-identical in 5.1.0, 5.2.0, 5.3.0, 5.4.0 and 5.5.0. 5.6.0 (25 February 2026) allocates the `hashes` array only when there is at least one flag, so a multiproof with no hashing step no longer allocates memory. The results are unchanged. 5.6.1 and 5.7.0 ship the same file as 5.6.0.

*Implementation:* commit `dd965b40`, "Move multiproof hashes allocation under condition to avoid zero-length alloc (#6092)".

## What to check, version by version

The table gives, for each version range, the functions present, the behaviour established in the sections above and what an auditor checks; the last row applies to every version.

| Version range | Functions | Known behaviour | What an auditor checks |
|---|---|---|---|
| 3.x | `verify` | No leaf-format warning in the library; compiler below 0.8. | The leaf format: a leaf of 64 bytes before hashing, or one hashed once from `abi.encode` of two words, can pass as an inner node. Arithmetic elsewhere in the contract is unchecked unless it goes through SafeMath. |
| 4.0 to 4.6 | `verify`; + `processProof` from 4.4 | The 64-byte warning exists from 4.6.0 only. | The same leaf checks. |
| 4.7.0 to 4.9.1 | + calldata and multiproof functions | Forged multiproofs pass (GHSA-wprv-93r4-jj2p). Empty set accepted. Invalid counts revert with a string; empty input panics. | **Any multiproof call is reported**: informational for a known tree with hashed leaves, which the advisory rates not vulnerable; higher when others build the tree ([4.9.2 section](#492-the-multiproof-fix)). Fix: upgrade to 4.9.2 or later. An empty `leaves` array is rejected where a successful check has a side effect. |
| 4.9.2 to 4.9.6 | same | Fixed. Invalid input reverts with a string; empty input panics with `0x11`. Empty set accepted. | Revert decoding matches the string; empty `leaves` as above. |
| 5.0.x | same | One custom error, `MerkleProofInvalidMultiproof()`, for every invalid multiproof. Empty set accepted. | Code or tooling that still matches the 4.x string; empty `leaves` as above. |
| 5.1.0 and later | + eight custom-hasher twins (`view`) | Empty set documented, still accepted. | A custom hasher is the one the tree was built with, is commutative, and writes no allocated memory ([5.1 section](#51-the-hashes-library-and-custom-hash-functions)); empty `leaves` as above. |
| Every version | | | Leaves hashed twice, or with a domain the inner nodes cannot share. The claimant, the index and the chain bound into the leaf. Who can set the root. |

## Finding the version a project compiles

The version that matters is the one the compiler read, not the one the README names. In order of reliability:

1. **A git submodule** (`lib/openzeppelin-contracts` in Foundry projects): its commit id, from `git submodule status`. Compare it with the tag commits, for example `git -C <full clone> tag --points-at <commit>`. A commit that is not a tag is handled like a vendored copy (item 4).
2. **A lockfile** (npm, yarn or pnpm): the resolved version of the contracts package or its upgradeable twin. A range such as `^4.8.1` in `package.json` says only which versions were allowed.
3. **`node_modules/@openzeppelin/contracts/package.json`**, when the dependencies were installed.
4. **A vendored copy** with no metadata: diff it against the tags. `git diff --no-index <copy> <file printed with git show>` for the nearest candidates finds the exact release, or shows local edits.

Two clues narrow the range without identifying the release. The header comment, the line after the licence line, records the last release that changed the file, not the package: v5.7.0 ships the file with "last updated v5.6.0", and v4.9.6 with "last updated v4.9.2". It only exists from 4.4.0, and takes the "last updated" form from 4.5.0, so it gives no clue for 3.x and 4.0 to 4.3. The import path separates the lines: a path with a `utils` folder before `cryptography` is 4.0 or later, one without it is 3.x.

## Conclusion

`MerkleProof` kept the same hashing rule from 3.4 to 5.7, so with the default hash a root built for one version verifies in every other. What changed is the surface around it:

- **Functions** grew from one to sixteen: `processProof` in 4.4, calldata and multiproof versions in 4.7, custom-hasher twins in 5.1.
- **Multiproofs** could be forged from 4.7.0 to 4.9.1, and the empty set has been valid since 4.7.0 with a warning only since 5.1.0.
- **Errors** went from a revert string (and an overflow panic for empty input) in 4.x to one custom error in 5.0.
- **Documentation** gained the 64-byte leaf warning in 4.6 and the multiproof caution in 4.8; neither came with a code change.

An audit should name the exact version first, from the submodule commit or the lockfile, then read that version of the file and apply the row of the table above that matches it.

The diagram summarises that audit order and the version-dependent facts its last step looks up; the hashing rule at the top holds in every version.

```mermaid
flowchart TB
    S["Same sorted-pair Keccak-256 hash from 3.4 to 5.7: a root verifies in every version"]
    A["1. Exact version from the submodule commit or the lockfile"] --> B["2. Read that version of MerkleProof.sol"]
    B --> C["3. Apply the matching row of the version table"]
    S -.-> B
    C --> F["Functions: one to sixteen, added in 4.4, 4.7 and 5.1"]
    C --> M["Multiproofs: forgeable from 4.7.0 to 4.9.1"]
    C --> E["Empty set: valid since 4.7.0, warned about since 5.1.0"]
    C --> R["Errors: revert string and overflow panic in 4.x, one custom error from 5.0"]
    C --> D["Documentation only: 64-byte warning in 4.6, multiproof caution in 4.8"]
```

![Mindmap of the changes to OpenZeppelin MerkleProof from 3.4 to 5.7: API growth, the multiproof bug and fix, revert data, custom hashers, documentation, and how to find a project's version]({{site.url_complet}}/assets/article/blockchain/solidity/merkle-proof/2026-12-03-openzeppelin-merkleproof-changes-3-4-to-5-7-mindmap.png)

## Annex

### Key Terms

The table defines the library terms the release history uses, with the release that introduced each one where it applies.

| Term | Definition |
|---|---|
| **`processProof`** | Returns the root rebuilt from a leaf and its proof; `verify` compares it with an expected root. Since 4.4.0. |
| **Calldata variant** | A version of a function that reads the proof and the flags from calldata instead of copying them to memory. Since 4.7.0. |
| **Multiproof** | A proof for several leaves at once: leaves, sibling hashes and one flag per hashing step. Since 4.7.0. |
| **`totalHashes`** | The number of flags, which is the number of hashing steps of a multiproof and the length of its `hashes` array. Named `proofFlagsLen` from 5.1.0. |
| **Scratch space** | Memory `0x00` to `0x3f`, which Solidity reserves for hashing; the default pair hash writes there. |
| **`proofPos` check** | The check added in 4.9.2 that every proof element was read; its absence allowed forged multiproofs. |
| **Empty set** | A multiproof with no leaf and one proof element; it verifies when that element equals the root. |
| **`MerkleProofInvalidMultiproof`** | The custom error 5.0 uses for every invalid multiproof. |
| **`Hashes.commutativeKeccak256`** | Keccak-256 of the sorted pair of two `bytes32` values, in its own library since 5.1.0. |
| **Custom hasher** | A `function(bytes32, bytes32) view returns (bytes32)` passed to the 5.1+ twins in place of the default hash. |
| **Release branch** | `release-vX.Y`, where fixes for a minor line are committed before being merged back to `master`. |
| **Header comment** | The line after the licence line, "last updated vX" from 4.5.0; see [Finding the version](#finding-the-version-a-project-compiles). |

### Security Implementation Checklist

These rows apply to the review of any contract that calls `MerkleProof`, whatever its version.

| | Check | Why |
|---|---|---|
| ☐ | The exact OpenZeppelin version is taken from the submodule commit or the lockfile, not from a version range. | Behaviour and errors differ between patch releases (4.9.1 and 4.9.2). |
| ☐ | Any multiproof use on 4.7.0 to 4.9.1 is reported with GHSA-wprv-93r4-jj2p. | Forged multiproofs pass for trees with a zero node under the root. |
| ☐ | Multiproof callers reject an empty `leaves` array unless an empty batch is harmless. | The empty set verifies in every version since 4.7.0. |
| ☐ | Code or tooling that decodes reverts matches the version: string in 4.x, custom error in 5.x, `Panic(0x11)` for empty input in 4.x. | After an upgrade, a string `catch` clause no longer matches; a byte comparison or an off-chain decoder fails without notice. |
| ☐ | A custom hasher (5.1+) is the one used off chain, is commutative, and leaves the library's memory alone. | A non-commutative hasher makes some leaves unprovable; an unsafe one can corrupt the loop's memory. |
| ☐ | Leaves cannot be 64 bytes before their last hash, whatever the version. | An inner node could be presented as a leaf. |
| ☐ | A vendored copy is diffed against the release it claims to be. | Local edits do not show in the header comment. |

### Tests in the verification directory

All eight tests are in `test/Versions.t.sol` and pass on solc 0.8.28 with Foundry 1.5.0.

| # | Name in the text | What it checks | Versions |
|---|---|---|---|
| 1 | Root-equality test | One tree, one proof, the same root | 4.4.2, 4.9.6, 5.0.2, 5.7.0 |
| 2 | Hash-equivalence test | `Hashes.commutativeKeccak256` equals Keccak-256 of the sorted pair | 5.7.0 |
| 3 | Revert-string test | Unbalanced counts: string, then custom error | 4.9.6, 5.0.2, 5.7.0 |
| 4 | Empty-input test | No leaves, proof or flags: `Panic(0x11)`, then custom error | 4.9.6, 5.0.2, 5.7.0 |
| 5 | Empty-set test | No leaves, proof = [root]: accepted; memory variant on both, calldata variant on 5.7.0 | 4.9.6, 5.7.0 |
| 6 | Custom-hasher test | Commutative hasher matches the default; ordered hasher proves the left leaf only | 5.7.0 |
| 7 | Valid-multiproof test | A two-leaf multiproof verifies the same way | 4.9.6, 5.7.0 |
| 8 | Forgery test | The forged multiproof passes for any leaf, then reverts after the fix | 4.8.3, 4.9.6, 5.7.0 |

### Traps in the git history

- **`git tag --contains` gives the wrong release for fixes.** The 4.9.2 fix was committed on the release branch as `4d2383e1` ("Merge pull request from GHSA-wprv-93r4-jj2p"). Its counterpart on `master`, `c95a4451` ("Detect MerkleProof multiproof invariant violation"), first appears in the 5.0 tags. Asked which tags contain `c95a4451`, git lists v5.0.0-rc.0 and every later tag, never 4.9.2, where the fix shipped. Comparing the file between tags (`git diff v4.9.1 v4.9.2 -- <file>`) gives the right answer.
- **The header comment records the file's last change.** It names the last release that changed the file, which can be older than the release that ships it; see [Finding the version](#finding-the-version-a-project-compiles).
- **Two tags hold another package.** In the clone, the tags v4.5.1 and v4.5.2 point to commits of the upgradeable package: they ship only the upgradeable copy of the library, so `git show` of the plain file at those tags fails. Both predate multiproofs.
- **Release dates are not in version order.** 3.4.2, the last 3.x patch, came after 4.0.0. 5.0.0 was released on 5 October 2023 and 4.9.6, the last 4.x release, on 29 February 2024, the same day as 5.0.2.

### Timeline

The table lists the releases this article dates, with the tag, commit or CHANGELOG entry behind each date.

| Date | Release | Change to `MerkleProof` | Source |
|---|---|---|---|
| 23 March 2021 | 4.0.0 | Moved to `utils/cryptography`, pragma `^0.8.0` | tag `a673994d` |
| July or August 2021 | 3.4.2 | Last 3.x: `verify` only, `abi.encodePacked`, solc below 0.8 | tag `8e029609` |
| 25 November 2021 | 4.4.0 | `processProof` | CHANGELOG, #2841 |
| 9 February 2022 | 4.5.0 | Assembly hashing (`_efficientHash`) | commit `cafd900a` |
| 26 April 2022 | 4.6.0 | 64-byte leaf warning | commit `4f8af2dc` |
| 29 June 2022 | 4.7.0 | Multiproofs and calldata variants | CHANGELOG, #3276 and #3200 |
| 8 November 2022 | 4.8.0 | Multiproof caution, `@openzeppelin/merkle-tree` recommended | tag `49c0e437` |
| 16 June 2023 | 4.9.2 | Multiproof fix (GHSA-wprv-93r4-jj2p, CVE-2023-34459) | commit `4d2383e1`, tag `e50c24f5` |
| 5 October 2023 | 5.0.0 | `MerkleProofInvalidMultiproof()`, pragma `^0.8.20` | CHANGELOG, #4564 |
| 29 February 2024 | 4.9.6 | Last 4.x release, file unchanged since 4.9.2 | tag `dc44c9f1` |
| 17 October 2024 | 5.1.0 | `Hashes`, custom-hasher twins, empty-set note, `MerkleTree` | CHANGELOG, #3617 and #4887 |
| 25 February 2026 | 5.6.0 | `hashes` allocation moved under the flag check | commit `dd965b40` |
| 29 July 2026 | 5.7.0 | No change to the file | tag `cab19933` |

Rows are in date order, which is not version order: 3.4.2 follows 4.0.0, and 4.9.6 follows 5.0.0. Cut-off: 3 December 2026; v5.7.0 is the latest release on that date.

## Frequently Asked Questions

**Q: Does a tree built for an old version verify with a newer one?**

Yes. The pair hash is Keccak-256 of the sorted pair in every release from 3.4 to 5.7; only how the 64 bytes are written to memory changed. The root-equality test rebuilds one root with four versions and gets the same value.

**Q: Which versions have the multiproof bug?**

4.7.0 to 4.9.1, in both `@openzeppelin/contracts` and `@openzeppelin/contracts-upgradeable`. Only the multiproof functions are affected; single-leaf `verify` and `processProof` are not.

**Q: Is the empty multiproof a bug?**

The library treats it as valid by design and documents it since 5.1.0. It becomes a bug when a contract runs a side effect for each successful verification without checking that `leaves` is non-empty.

**Q: Why does my 4.x test expect a panic for an empty multiproof when 5.x returns an error?**

4.x computes `leavesLen + proof.length - 1` in checked arithmetic, which underflows when both lengths are zero. 5.0 rewrote the check as `leavesLen + proofLen != totalHashes + 1`, which cannot underflow, and reverts with the custom error.

**Q: Can I use a non-commutative hash with the 5.1 custom-hasher functions?**

The library does not support it. The functions always call `hasher(computed, sibling)`, so only a leaf whose path is on the left at every level can be proven; the custom-hasher test shows it on a two-leaf tree.

**Q: The file says "last updated v5.6.0" but the project uses 5.7.0. Is that a mismatch?**

No. The header records the last release that changed the file. 5.7.0 ships the 5.6.0 file unchanged.

## Gaps

The sources leave the following points open.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| `@openzeppelin/contracts-upgradeable` was not read, apart from the two 4.5 patch tags of the clone (see the traps in the Annex); the article relies on the advisory for its affected range. | An upgradeable project may vendor the library differently. | The upgradeable repository at the project's tag. |
| The `@openzeppelin/merkle-tree` JavaScript library was not read; its leaf encoding is taken from the 4.8 documentation and from [Auditing Merkle Proofs in Solidity]({{site.url_complet}}/2026/12/02/merkle-proofs-solidity-airdrop-audit/). | The safety of multiproofs on 4.7.0 to 4.9.1 depends on how the tree was built. | The `merkle-tree` repository at the version the project used. |
| Two CHANGELOGs give different dates for 3.4.2: 24 July 2021 in the 5.7.0 file, 26 August 2021 in the 3.4.2 tag's own file. | A timeline row may be off by a month. | The npm publication date of 3.4.2. |
| The worked example uses one flag pattern on a two-leaf tree. Whether other patterns can exploit a zero node deeper than depth 1 was not analysed; the advisory names depth 1 only. | An auditor may meet a tree with a zero node lower down. | A symbolic or fuzzing run of the 4.8.3 loop over flag patterns and tree shapes. |
| Other Merkle libraries (Solady `MerkleProofLib`, Murky) are not covered. | Their empty-proof and multiproof rules differ. | Their repositories at the version a project uses. |

## References

### Analyzed source

- OpenZeppelin, `openzeppelin-contracts`, full history at v5.7.0 (`cab19933c33c2ad1d4c7a84864a3601dddfd16f3`, 29 July 2026): [`contracts/utils/cryptography/MerkleProof.sol`](https://github.com/OpenZeppelin/openzeppelin-contracts/blob/cab19933c33c2ad1d4c7a84864a3601dddfd16f3/contracts/utils/cryptography/MerkleProof.sol), [`Hashes.sol`](https://github.com/OpenZeppelin/openzeppelin-contracts/blob/cab19933c33c2ad1d4c7a84864a3601dddfd16f3/contracts/utils/cryptography/Hashes.sol) and [`CHANGELOG.md`](https://github.com/OpenZeppelin/openzeppelin-contracts/blob/cab19933c33c2ad1d4c7a84864a3601dddfd16f3/CHANGELOG.md).
- The same file at [v3.4.2](https://github.com/OpenZeppelin/openzeppelin-contracts/blob/v3.4.2/contracts/cryptography/MerkleProof.sol), [v4.9.1](https://github.com/OpenZeppelin/openzeppelin-contracts/blob/v4.9.1/contracts/utils/cryptography/MerkleProof.sol), [v4.9.2](https://github.com/OpenZeppelin/openzeppelin-contracts/blob/v4.9.2/contracts/utils/cryptography/MerkleProof.sol) and [v5.1.0](https://github.com/OpenZeppelin/openzeppelin-contracts/blob/v5.1.0/contracts/utils/cryptography/MerkleProof.sol) (tags v4.9.1 `281550b7` and v4.9.2 `e50c24f5`); the fix commit [`4d2383e1`](https://github.com/OpenZeppelin/openzeppelin-contracts/commit/4d2383e17186be3e8ccf5a442e9686ecc7de1c55).

### Advisory

- GitHub Advisory Database, [GHSA-wprv-93r4-jj2p](https://github.com/advisories/GHSA-wprv-93r4-jj2p), "OpenZeppelin Contracts using MerkleProof multiproofs may allow proving arbitrary leaves for specific trees", published 19 June 2023, CVE-2023-34459, CWE-354.

### Solidity documentation

- Solidity documentation, [Layout in Memory](https://docs.soliditylang.org/en/latest/internals/layout_in_memory.html) (scratch space, free memory pointer) and [Inline Assembly, memory safety](https://docs.soliditylang.org/en/latest/assembly.html#memory-safety).

### Verification

- [`verification/openzeppelin-merkleproof-changes-3-4-to-5-7`](https://github.com/rya-sge/access-denied/tree/master/verification/openzeppelin-merkleproof-changes-3-4-to-5-7): `scripts/api_by_tag.py` reads 25 tags and runs 17 checks; `scripts/forgery_trace.py` traces the forged multiproof on the vendored 4.8.3 loop; `test/Versions.t.sol` holds 8 Foundry tests on vendored v4.4.2, v4.8.3, v4.9.6, v5.0.2 and v5.7.0, run with solc 0.8.28 and Foundry 1.5.0; `negative/PureCaller.sol` stores the compile error of a `pure` caller.

### Related articles

- [Auditing Merkle Proofs in Solidity - How Airdrops and Bridges Accept Forged Claims]({{site.url_complet}}/2026/12/02/merkle-proofs-solidity-airdrop-audit/)
- [OpenZeppelin v5 Data - Overview]({{site.url_complet}}/2025/07/29/openzeppelin-data-structure/)
- [Merkle Tree Variants - What Each Design Changes and Why]({{site.url_complet}}/2026/12/03/merkle-tree-variants-glossary/)
- [Cyfrin First Fight 42 - Snowman Merkle Airdrop]({{site.url_complet}}/2025/07/11/cyfrin-first-fight-42-snowman-merkle-aidrop/)
