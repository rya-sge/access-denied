# Verification: Merkle Tree Variants - What Each Design Changes and Why

Article: `_posts/2026-12-03-merkle-tree-variants-glossary.md`.

`variants.py` recomputes the worked values quoted in the glossary entries, from the rule each
source states. Standard library only; no network.

```bash
python3 -I variants.py
```

Expected: `-- 20/20 PASS` (output of 2026-12-03 in `variants_output.txt`).

| Entry | Check | Source of the rule |
|---|---|---|
| Domain separation | Without prefixes, a one-leaf tree whose leaf is `H(a) || H(b)` has the root of `[a, b]`; with RFC 9162 prefixes it does not | RFC 9162 section 2.1 |
| Last-node duplication | `[1..6]` and `[1..6,5,6]` share a root with Bitcoin's rule (double SHA-256), not with RFC 9162's split | Bitcoin Core `src/consensus/merkle.cpp`, commit 0e38ad2 |
| Merkle Mountain Range | Peaks of 13, 6 and 14 leaves (8+4+1, 4+2, 8+4+2) | Todd, *Merkle Mountain Ranges* |
| BLAKE3 tree mode | For 2 to 4,096 whole chunks, BLAKE3's left subtree equals RFC 9162's k | BLAKE3 specification section 2.1 |
| Sparse Merkle tree | 257 default digests (heights 0 to 256); with one key set, its membership proof and another key's absence proof are each 256 siblings and recompute the root; the absence proof fails with the leaf marked present | Dahlberg, Pulls and Peeters, section 3.2 |
| Git object graph | `SHA-1("blob 16\0what is up, doc?") = bd9dbf5a…` | Pro Git, section 10.2 |
| Indexed Merkle tree | After inserting 5 and 9, the absence of 7 is shown by the leaf (5, next 9) | Verdict, section III |
| Concurrent Merkle tree | Depth 3: a stale proof for leaf 0 fails after a write to leaf 2, and succeeds once patched at depth 2 (0 XOR 2 = 010) | Solana concurrent Merkle tree whitepaper, section 2 |

The models are minimal and written for these checks: they are not implementations of the
production systems (no SHA256Compress, Pedersen or Sinsemilla hashes, no real BLAKE3).
