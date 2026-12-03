# Sparse vs indexed Merkle trees: verification

Code behind the article "Proving That Something Is Not There - Sparse vs Indexed Merkle Trees".

- `nonmembership.py`: Python, standard library only, no network. Builds a sparse Merkle tree of depth 8 and an indexed Merkle tree of depth 3 with SHA-256, then runs 25 checks. Output in `nonmembership_output.txt`.

```bash
python3 -I nonmembership.py
```

## What the checks cover

| Article claim | Check |
|---|---|
| Sparse tree: membership of key 77, absence of key 100, rejection of a wrong value and of a false absence | section "Sparse Merkle tree" |
| Compressed proof (bitmap and non-default siblings) equals the full proof; an extra sibling is rejected | same section |
| Same keys in another order give the same root (history independence) | same section |
| An encoding where the empty value is storable makes a written key look absent | "naive encoding" checks |
| Indexed tree after inserting 30, 10, 20, 50: leaf table, sorted traversal, absence of 25 and 60, membership of 20 | section "Indexed Merkle tree" |
| Three broken verifiers on the worked-example tree (`low <= key`, empty low leaf accepted, range check without membership) accept a present key as absent; the correct verifier rejects each | section "Broken verifiers" |
| A verifier that tests "points to infinity" with `next_index == 0` alone accepts a stored key as absent on a tree whose index 0 holds a real key | broken verifier 4 |
| Inserting 25 changes only leaf 4, to `(20, 25, 6)`, and fills leaf 6 with `(25, 30, 2)` | section "Inserting 25" |
| Indexed tree: another insertion order gives another root | section "Order and cost" |

## Conventions taken from Aztec

The indexed tree copies the conventions of the Aztec protocol circuits at commit `e8e646592fead7353ba553f7ba62f4372ea6928b` (`noir-projects/fnd/noir-protocol-circuits/crates/types/src/`):

- leaf `(value, next_value, next_index)`; the all-zero leaf hashes to 0 (`abis/nullifier_leaf_preimage.nr`);
- a leaf "points to infinity" when `next_value` and `next_index` are both 0 (same file);
- low-leaf test `low < key` and (`key < next` or points to infinity) (`merkle_tree/indexed_tree/low_leaf.nr`);
- insertion rejects an empty low leaf (`merkle_tree/indexed_tree.nr`);
- genesis with padding leaves 0, 1, … chained in increasing order (`barretenberg/cpp/src/barretenberg/crypto/merkle_tree/indexed_tree/content_addressed_indexed_tree.hpp`).

Aztec hashes with Poseidon2 over BN254 and separates inner-node hashes per tree; the script uses SHA-256 over 32-byte big-endian integers with `0x00` (leaf) and `0x01` (node) prefixes. The digests differ from Aztec's; the logic of the checks is the same.
