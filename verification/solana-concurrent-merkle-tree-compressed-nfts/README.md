# Verification: SPL concurrent Merkle tree (compressed NFTs)

Supports the article `_posts/2026-12-03-solana-concurrent-merkle-tree-compressed-nfts.md`.

`cmt.py` is a Python model of the write path of SPL's concurrent Merkle tree library and of the
Account Compression program's canopy code, written line by line from
[solana-program/account-compression](https://github.com/solana-program/account-compression) at commit
`b229799e395cb78867e3753cf27534ecac375843` (28 February 2025):

| Model | Rust source |
|---|---|
| `ChangeLog.replace_and_recompute_path`, `update_proof_or_leaf` | `libraries/concurrent-merkle-tree/src/changelog.rs` |
| `CMT.initialize`, `append`, `set_leaf`, `prove_leaf`, `fill_empty_or_append`, `_fast_forward`, `_find_root`, `_check_valid_leaf`, `_try_apply` | `libraries/concurrent-merkle-tree/src/concurrent_merkle_tree.rs` |
| `recompute`, `hash_to_parent`, `fill_in_proof`, `empty_node` | `libraries/concurrent-merkle-tree/src/hash.rs`, `node.rs` |
| `cached_path_length`, `update_canopy`, `fill_in_proof_from_canopy` | `account-compression/programs/account-compression/src/canopy.rs` |
| `changelog_event_path` | `account-compression/programs/account-compression/src/events/changelog_event.rs` |

Each result is compared with `Plain`, a full binary tree that recomputes every node. The hash is
Keccak-256 of `left || right`, implemented in pure Python and checked on the empty string.

## Run

```bash
python3 -I -B cmt.py
```

Standard library only. Expected last line: `-- 22/22 PASS`. The output of the run used for the
article is in `cmt_output.txt`.

## What the checks show

| Check | Article section |
|---|---|
| Empty root and 6 proof-free appends equal the plain tree; rightmost proof exact after each; an append at index 6 takes the old path's node at level 1 | Appends without a proof |
| Whitepaper figure 3: the second write succeeds after one proof node (index 1) is swapped | Fast-forwarding an out-of-date proof |
| A rewrite from a leaf's old value is refused with `LeafContentsModified` | Fast-forwarding an out-of-date proof |
| A leaf changed and changed back: an old proof for the old value is accepted | Fast-forwarding an out-of-date proof |
| A replace with a root that never existed succeeds; an insert with it fails with `RootNotFound` | The root is a hint |
| Buffer of 8: a proof older than the buffer still works when the replayed entries cover its stale node | How old a proof may be |
| Buffer of 8: 7 writes since the proof succeed; 8 writes, the first changing proof node 1 and the 7 others only proof node 3, fail with `InvalidProof`, and replaying from the oldest entry inclusive would succeed | How old a proof may be |
| Buffer of 8: 8 requests built against the same root, on leaves 0 to 7, all succeed, the limit as `lib.rs` documents it | How old a proof may be |
| Canopy: 6 nodes accepted, 7 refused; a 2-node proof plus the canopy is accepted | The canopy |
| Depth 24, buffer 1,024: 827,392 bytes of change logs and an 808-byte rightmost proof | Choosing the depth and the buffer size |

## Limits

The model is not the Rust code: the Rust library and program were not built or run. The full-buffer
case (8 writes with a buffer of 8) comes from reading `fast_forward_proof` and `check_valid_leaf`; the
library's own `test_prove_leaf` stops at `BUFFER_SIZE - 1` writes.
