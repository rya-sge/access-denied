# Transparency logs: verification

Code behind the article "How Certificate Transparency and Sigstore Keep a Log Honest - Checkpoints, Proofs and Witnesses".

- `rfc9162.py`: RFC 9162 section 2.1 algorithms (tree hash, inclusion and consistency proofs and their verification), standard library only. `python3 -I rfc9162.py --self-test` runs 22 checks, including the RFC's own example proofs for a tree of 7 leaves.
- `worked_example.py`: the article's seven-entry example. It prints every hash quoted in the article and runs 14 checks: inclusion of entry 3, consistency 3→7 and 4→7 (also computed by hand from `g`, `c`, `d`, `l`), a split view (entry 5 rewritten) that a witness holding the honest head rejects, Cox's client algorithm from both sides (a client served view A, and the victim's client served view B that later rejects A's head), and a C2SP checkpoint signed with Ed25519. Needs the Python `cryptography` package for the signature (the rest runs without it).
- `worked_example_output.txt`: the output used in the article (14/14 PASS).
- `d3.tlog-proof`: the inclusion proof of entry 3 with the signed checkpoint, in the C2SP `tlog-proof` format, built from that output.

The Ed25519 key is a **test key** derived from a public string (`SHA-256("test key for an article, never use")`). It signs nothing outside this example.

## How to run

```bash
python3 -I rfc9162.py --self-test
python3 -I worked_example.py
```

## Which claim depends on what

| Claim in the article | Check |
|---|---|
| Leaf and node hashing with `0x00` / `0x01` | `rfc9162.py --self-test` |
| Inclusion proof of `d3` is `[c, g, l]`; hashes in the tables | `worked_example.py`, section 2 |
| Consistency proofs 3→7 (4 hashes) and 4→7 (`[l]`); `h`, `k` and both roots by hand | section 3 |
| Split view caught by a witness holding the honest head | section 4 |
| Cox's client accepts the honest record and rejects the rewritten one; the victim's client accepts view B, then rejects A's size-8 head | section 5 |
| Checkpoint text, key ID and signature line | section 6 |
