# Merkle proofs in Solidity: verification

Code behind the article "Auditing Merkle Proofs in Solidity - How Airdrops and Bridges Accept Forged Claims". Test contracts only: not audited, do not deploy.

Pinned: solc 0.8.28, EVM `cancun`, optimizer on with 200 runs, Foundry 1.5.0. No dependency install: `src/Common.sol` defines a minimal `Vm` interface (no forge-std), and the OpenZeppelin files are vendored unmodified (MIT):

- `src/vendor/oz-v5.7.0/MerkleProof.sol`, `Hashes.sol`: tag v5.7.0, commit `cab19933c33c2ad1d4c7a84864a3601dddfd16f3`
- `src/vendor/oz-v4.9.6/MerkleProof.sol`: tag v4.9.6, commit `dc44c9f1a4c3b10af99492eed84f83ed244203f6`
- `src/vendor/oz-v4.8.3/MerkleProof.sol`: tag v4.8.3, commit `0a25c1940ca220686588c4af3ec526f725fe2582`

## How to run

From this directory:

```bash
forge test -vv --offline
python3 -I ~/.claude/skills/audit-merkle-proof/scripts/merkle_sites.py src --exclude vendor
```

`forge_test_output.txt` and `merkle_sites_output.txt` hold the output of the run used in the article (18 tests passed). The tests were run in a container (`docker-solidity-tools`), without network.

## Which claim depends on what

| Claim in the article | Contract (`src/Cases.sol`) | Test |
|---|---|---|
| 1. An inner node passes as a leaf hashed once from 64 bytes; hashing twice stops it | `VoucherSingleHash`, `VoucherDoubleHash` | `Leaf.t.sol` `test_1_*` |
| 2. `abi.encodePacked("alice","bob1")` equals `("alic","ebob1")`; `abi.encode` separates them | `PackedAllowlist`, `EncodedAllowlist` | `test_2_packedCollision` |
| 3. A leaf without the account is claimable by anyone holding the proof | `AnonymousDrop`, `BoundDrop` | `test_3_*` |
| 4. One root on two chains pays twice; a leaf with chain id and contract does not | `ChainlessDrop`, `ScopedDrop` | `test_4_*` |
| 5. A claim record keyed by an index outside the leaf pays one leaf many times; sorted pairs are commutative | `FreeIndexDrop` | `test_5_*` |
| 6. An empty multiproof verifies (v5.7.0) and earns a per-call fee | `KeeperBatch` | `ProofAndRoot.t.sol` `test_6_*` |
| 7. GHSA-wprv-93r4-jj2p: a zero node at depth 1 lets 4.8.3 accept a leaf outside the tree; 4.9.6 and 5.7.0 revert | vendored libraries | `test_7_*` |
| 8. A root update that opens a new claim record pays a re-listed user twice when `claim` ignores the pause (model of KarmaAirdrop) | `EpochDrop` | `test_8_*` |
| 9. A zero committed root makes an unproven message acceptable (model of Nomad's Replica) | `ZeroRootReplica` | `test_9_*` |

`EpochDrop` and `ZeroRootReplica` are reduced models, not the audited code. The KarmaAirdrop source (Status Network, before commit ebbf84b) is reproduced in `sanbir/evm-hack-registry`, entry 65323.
