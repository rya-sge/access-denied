"""Symbolic trace of processMultiProof (OpenZeppelin v4.8.3) on the forged multiproof of
GHSA-wprv-93r4-jj2p used in test/Versions.t.sol (test_8_*). Test code for an article. Not audited.

The script first checks that the vendored v4.8.3 file contains the loop it replays, line for
line, then runs the loop on symbolic values and prints one row per step. The concrete run is
the Foundry test; this script explains it.

Usage: python3 -I -B scripts/forgery_trace.py src/vendor/oz-v4.8.3/MerkleProof.sol
"""
import sys

LOOP = [
    "for (uint256 i = 0; i < totalHashes; i++) {",
    "bytes32 a = leafPos < leavesLen ? leaves[leafPos++] : hashes[hashPos++];",
    "bytes32 b = proofFlags[i] ? leafPos < leavesLen ? leaves[leafPos++] : hashes[hashPos++] : proof[proofPos++];",
    "hashes[i] = _hashPair(a, b);",
    "require(leavesLen + proof.length - 1 == totalHashes, \"MerkleProof: invalid multiproof\");",
    "uint256 totalHashes = proofFlags.length;",
]


def main(path):
    src = [line.strip() for line in open(path, encoding="utf-8")]
    for needle in LOOP:
        n = src.count(needle)
        # processMultiProof and processMultiProofCalldata hold the same lines
        assert n == 2, f"expected the line twice in {path}, found {n}: {needle}"
    print(f"loop lines found in {path} (both functions): ok")

    leaves = ["LEAF"]  # a value that is not in the tree
    proof = ["x", "junk"]  # x: the root's other child; junk: never read
    flags = [True, False]
    leaves_len, total = len(leaves), len(flags)
    assert leaves_len + len(proof) - 1 == total, "length check"
    print(f"length check: {leaves_len} + {len(proof)} - 1 == {total}: passes")

    hashes = [None] * total  # None = not written yet; memory reads it as 0
    leaf_pos = hash_pos = proof_pos = 0

    def pop_queue():
        nonlocal leaf_pos, hash_pos
        if leaf_pos < leaves_len:
            v = leaves[leaf_pos]
            leaf_pos += 1
            return v, f"leaves[{leaf_pos - 1}]"
        v = hashes[hash_pos]
        src_txt = f"hashes[{hash_pos}]" + (" (not written yet: 0)" if v is None else "")
        hash_pos += 1
        return ("0" if v is None else v), src_txt

    print("| step | flag | a | b | hashes[i] written | proofPos after |")
    print("|---|---|---|---|---|---|")
    for i in range(total):
        a, a_src = pop_queue()
        if flags[i]:
            b, b_src = pop_queue()
        else:
            b, b_src = proof[proof_pos], f"proof[{proof_pos}]"
            proof_pos += 1
        hashes[i] = f"H({a}, {b})"
        print(f"| {i} | {str(flags[i]).lower()} | {a_src} = {a} | {b_src} = {b} | hashes[{i}] = {hashes[i]} | {proof_pos} |")

    root = hashes[total - 1]
    print(f"returned root: {root}")
    print(f"LEAF appears in the returned root: {'LEAF' in root}")
    print(f"proofPos = {proof_pos}, proof.length = {len(proof)}: 4.9.2 check proofPos == proofLen "
          f"{'passes' if proof_pos == len(proof) else 'fails'}")
    assert root == "H(0, x)" and "LEAF" not in root and proof_pos == 1
    print("-- trace checks: PASS")


if __name__ == "__main__":
    main(sys.argv[1])
