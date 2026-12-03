# What changed in OpenZeppelin's MerkleProof from 3.4 to 5.7: verification

Supports the article `_posts/2026-12-03-openzeppelin-merkleproof-changes-3-4-to-5-7.md`.
Test code for an article. Not audited.

## Pinned sources

Vendored with `git show <tag>:<path>` from a full clone of
`OpenZeppelin/openzeppelin-contracts`, unmodified:

| Folder | Tag | Tag commit | Files |
|---|---|---|---|
| `src/vendor/oz-v4.4.2` | v4.4.2 | b53c43242fc9c0e435b66178c3847c4a1b417cc1 | `MerkleProof.sol` |
| `src/vendor/oz-v4.8.3` | v4.8.3 | 0a25c1940ca220686588c4af3ec526f725fe2582 | `MerkleProof.sol` |
| `src/vendor/oz-v4.9.6` | v4.9.6 | dc44c9f1a4c3b10af99492eed84f83ed244203f6 | `MerkleProof.sol` |
| `src/vendor/oz-v5.0.2` | v5.0.2 | dbb6104ce834628e473d2173bbc9d47f81a9eec3 | `MerkleProof.sol` |
| `src/vendor/oz-v5.7.0` | v5.7.0 | cab19933c33c2ad1d4c7a84864a3601dddfd16f3 | `MerkleProof.sol`, `Hashes.sol` |

## How to run

```bash
python3 -I -B scripts/api_by_tag.py <full clone of openzeppelin-contracts>
```

Reads `MerkleProof.sol` at 25 release tags (v3.4.2 to v5.7.0) with `git show`, prints one
row per tag and runs 17 checks. Output: `api_by_tag_output.txt` (17/17 PASS).

```bash
python3 -I -B scripts/forgery_trace.py src/vendor/oz-v4.8.3/MerkleProof.sol
```

Checks that the vendored 4.8.3 file holds the multiproof loop line for line (in both
`processMultiProof` and `processMultiProofCalldata`), then replays it on symbolic values for the
forged inputs of test 8 and prints one row per step. Output: `forgery_trace_output.txt` (PASS).

```bash
forge test -vv --offline
```

Eight tests, solc 0.8.28, Foundry 1.5.0, no forge-std. They were run in a container without
network. Output: `forge_test_output.txt`, which starts with `forge --version` (8 passed).

```bash
forge build --offline negative/PureCaller.sol
```

Expected to fail: a `pure` function calling a 5.1+ custom-hasher twin, which is `view`.
`negative/` is outside `src` and `test`, so the suite does not compile it. Output:
`negative_pure_caller_output.txt` (Error 2527).

## Which claim depends on what

| Claim in the article | Evidence |
|---|---|
| 3.4 has `verify` only, in `contracts/cryptography`, pragma `<0.8.0` | `api_by_tag.py` |
| 4.0 moved the file; 4.4 added `processProof`; 4.5 assembly hashing | `api_by_tag.py` |
| 64-byte warning from 4.6.0; multiproof caution from 4.8.0 | `api_by_tag.py` |
| 4.7.0 to 4.9.1 have no `proofPos` check; 4.9.2 adds it | `api_by_tag.py` |
| 5.0 custom error and `+ 1` form; 5.1 `Hashes`, 16 functions, empty-set note | `api_by_tag.py` |
| Variable names (`totalHashes`/`proofLen` to 5.0.2, `proofFlagsLen` from 5.1.0); header line from 4.4.0, "last updated" from 4.5.0; 5.6.0 allocation under the flag check | `api_by_tag.py` |
| 5.2 to 5.5 identical to 5.1; 5.7.0 identical to 5.6.0 | `api_by_tag.py` |
| Same root from 4.4.2, 4.9.6, 5.0.2 and 5.7.0 | `test_1_sameRootAcrossVersions` |
| `commutativeKeccak256` equals the sorted-pair Keccak | `test_2_commutativeKeccakEquivalence` |
| Invalid counts: string in 4.x, custom error in 5.x | `test_3_revertStringThenCustomError` |
| All-empty input: `Panic(0x11)` in 4.x, custom error in 5.x | `test_4_allEmptyPanicThenCustomError` |
| The empty set verifies in 4.9.6 and 5.7.0 | `test_5_emptySetVerifiesInBothLines` |
| Custom hashers are `view`; a non-commutative one cannot prove a right leaf | `test_6_customHasher`; `negative/PureCaller.sol` for the `pure` compile error |
| A valid multiproof verifies the same way in 4.9.6 and 5.7.0 | `test_7_validMultiproofSameInBothLines` |
| The forged multiproof passes 4.8.3 for any leaf; 4.9.6 reverts with the string, 5.7.0 with the custom error | `test_8_forgedMultiproofAcceptedBy483RejectedAfter` |
| The step table of the worked example: two zero reads, the leaf never in the root, `proofPos` 1 of 2 | `scripts/forgery_trace.py` |

The same forgery, inside a claim contract, is case 7 of
`verification/merkle-proofs-solidity-airdrop-audit`.
