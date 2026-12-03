#!/usr/bin/env python3
"""RFC 9162 (Certificate Transparency v2) Merkle tree: reference implementation and test vectors.

Implements, exactly as written in RFC 9162 section 2.1 (local copy:
~/.claude/skills/resources/cryptography-algorithm/merkle-tree/standards/2021-12-n03-rfc9162-certificate-transparency-v2.md):
  MTH(D)              2.1.1  leaf = H(0x00 || d), node = H(0x01 || left || right), split at the largest power of 2 < n
  root_from_stack(D)  2.1.2  the stack algorithm (must equal MTH)
  PATH(m, D)          2.1.3.1 inclusion proof;   verify_inclusion  2.1.3.2
  PROOF(m, D)         2.1.4.1 consistency proof; verify_consistency 2.1.4.2

Use it to compute expected roots and proofs when checking another implementation (Solidity, Rust, Go),
or to test a proof a log returned. Standard library only; hash is SHA-256 unless --hash names another
hashlib algorithm.

Usage:
  python3 -I rfc9162_merkle.py --self-test
  python3 -I rfc9162_merkle.py root  [--hash sha256] HEXLEAF...         # leaves as hex bytes (the d[i], not their hashes)
  python3 -I rfc9162_merkle.py path  [--hash sha256] M HEXLEAF...       # inclusion proof for d[M]
  python3 -I rfc9162_merkle.py proof [--hash sha256] M HEXLEAF...       # consistency proof from the first M leaves
Exit 0 on success (self-test: all PASS), 1 on a FAIL, 2 on bad arguments.
"""
import hashlib
import sys

HASH = hashlib.sha256


def H(data: bytes) -> bytes:
    return HASH(data).digest()


def leaf_hash(d: bytes) -> bytes:
    return H(b"\x00" + d)


def node_hash(left: bytes, right: bytes) -> bytes:
    return H(b"\x01" + left + right)


def split(n: int) -> int:
    """Largest power of two strictly smaller than n (n > 1): k < n <= 2k."""
    k = 1
    while k * 2 < n:
        k *= 2
    return k


def mth(D):
    n = len(D)
    if n == 0:
        return H(b"")
    if n == 1:
        return leaf_hash(D[0])
    k = split(n)
    return node_hash(mth(D[:k]), mth(D[k:]))


def root_from_stack(entries):
    """RFC 9162 2.1.2: verify a tree head given all entries."""
    if not entries:
        return H(b"")
    stack = []
    for i, e in enumerate(entries):
        stack.append(leaf_hash(e))
        merge = 0
        while (i >> merge) & 1:
            merge += 1
        for _ in range(merge):
            right, left = stack.pop(), stack.pop()
            stack.append(node_hash(left, right))
    while len(stack) > 1:
        right, left = stack.pop(), stack.pop()
        stack.append(node_hash(left, right))
    return stack[0]


def path(m, D):
    n = len(D)
    if n == 1:
        return []
    k = split(n)
    if m < k:
        return path(m, D[:k]) + [mth(D[k:])]
    return path(m - k, D[k:]) + [mth(D[:k])]


def _subproof(m, D, b):
    n = len(D)
    if m == n:
        return [] if b else [mth(D)]
    k = split(n)
    if m <= k:
        return _subproof(m, D[:k], b) + [mth(D[k:])]
    return _subproof(m - k, D[k:], False) + [mth(D[:k])]


def proof(m, D):
    if not 0 < m < len(D):
        raise ValueError("consistency proof needs 0 < m < n")
    return _subproof(m, D, True)


def verify_inclusion(leaf_index, tree_size, hash_, inclusion_path, root_hash):
    """RFC 9162 2.1.3.2; hash_ is the leaf hash H(0x00 || d)."""
    if leaf_index >= tree_size:
        return False
    fn, sn, r = leaf_index, tree_size - 1, hash_
    for p in inclusion_path:
        if sn == 0:
            return False
        if fn & 1 or fn == sn:
            r = node_hash(p, r)
            if not fn & 1:
                while not fn & 1 and fn != 0:
                    fn >>= 1
                    sn >>= 1
        else:
            r = node_hash(r, p)
        fn >>= 1
        sn >>= 1
    return sn == 0 and r == root_hash


def verify_consistency(first, second, first_hash, second_hash, consistency_path):
    """RFC 9162 2.1.4.2, for 0 < first < second."""
    if not 0 < first < second or not consistency_path:
        return False
    cp = list(consistency_path)
    if first & (first - 1) == 0:
        cp = [first_hash] + cp
    fn, sn = first - 1, second - 1
    while fn & 1:
        fn >>= 1
        sn >>= 1
    fr = sr = cp[0]
    for c in cp[1:]:
        if sn == 0:
            return False
        if fn & 1 or fn == sn:
            fr = node_hash(c, fr)
            sr = node_hash(c, sr)
            if not fn & 1:
                while not fn & 1 and fn != 0:
                    fn >>= 1
                    sn >>= 1
        else:
            sr = node_hash(sr, c)
        fn >>= 1
        sn >>= 1
    return fr == first_hash and sr == second_hash and sn == 0


def self_test():
    results = []

    def check(name, ok):
        results.append(ok)
        print(("PASS " if ok else "FAIL ") + name)

    # Empty tree: RFC 9162 2.1.1 MTH({}) = HASH() (SHA-256 of the empty string).
    check("empty tree = SHA-256('') e3b0c442...", mth([]).hex().startswith("e3b0c44298fc1c14"))
    # RFC 9162 2.1.5 example: 7 leaves; node names a..l as in the RFC figure.
    D = [bytes([i]) for i in range(7)]
    a, b, c, d, e, f = (leaf_hash(x) for x in D[:6])
    d6 = leaf_hash(D[6])
    g, h, i, j = node_hash(a, b), node_hash(c, d), node_hash(e, f), d6
    k, l = node_hash(g, h), node_hash(i, j)
    root = node_hash(k, l)
    check("2.1.5 root of 7 leaves = H(k||l)", mth(D) == root)
    check("2.1.2 stack algorithm = MTH for n = 0..33",
          all(root_from_stack([bytes([x]) for x in range(n)]) == mth([bytes([x]) for x in range(n)]) for n in range(34)))
    check("2.1.5 PATH(0) = [b, h, l]", path(0, D) == [b, h, l])
    check("2.1.5 PATH(3) = [c, g, l]", path(3, D) == [c, g, l])
    check("2.1.5 PATH(4) = [f, j, k]", path(4, D) == [f, j, k])
    check("2.1.5 PATH(6) = [i, k]", path(6, D) == [i, k])
    check("2.1.5 PROOF(3, D7) = [c, d, g, l]", proof(3, D) == [c, d, g, l])
    check("2.1.5 PROOF(4, D7) = [l]", proof(4, D) == [l])
    check("2.1.5 PROOF(6, D7) = [i, j, k]", proof(6, D) == [i, j, k])
    # Round trips on every size and index up to 40.
    ok_inc = ok_con = True
    for n in range(1, 41):
        Dn = [n.to_bytes(2, "big") + bytes([x]) for x in range(n)]
        rn = mth(Dn)
        for m in range(n):
            ok_inc &= verify_inclusion(m, n, leaf_hash(Dn[m]), path(m, Dn), rn)
        for m in range(1, n):
            ok_con &= verify_consistency(m, n, mth(Dn[:m]), rn, proof(m, Dn))
    check("inclusion proofs verify for every leaf, n = 1..40", ok_inc)
    check("consistency proofs verify for every m < n, n = 2..40", ok_con)
    # Negative checks: the verifier must reject.
    check("reject: wrong leaf", not verify_inclusion(3, 7, leaf_hash(b"x"), path(3, D), root))
    check("reject: leaf_index >= tree_size", not verify_inclusion(7, 7, d6, path(6, D), root))
    check("reject: wrong tree_size (proof for 7 checked as 8)", not verify_inclusion(6, 8, d6, path(6, D), root))
    check("reject: truncated proof", not verify_inclusion(0, 7, a, path(0, D)[:-1], root))
    check("reject: extra proof element", not verify_inclusion(6, 7, d6, path(6, D) + [k], root))
    check("reject: inner node presented with a too-short path", not verify_inclusion(0, 4, g, [h], k))
    # Second preimage: without the 0x00/0x01 prefixes, the one-leaf tree [a||b] would have the same
    # root as the two-leaf tree [x, y] (a = leaf hash of x, b = leaf hash of y).
    check("domain separation: MTH([a||b]) != MTH([d0, d1])", mth([a + b]) != mth(D[:2]))
    check("reject: consistency with a wrong old root", not verify_consistency(3, 7, root, root, proof(3, D)))
    check("reject: empty consistency path", not verify_consistency(4, 7, k, root, []))
    # Bitcoin-style odd duplication would give equal roots for [1..6] and [1..6,5,6]; RFC 9162 must not.
    D6 = [bytes([x]) for x in range(1, 7)]
    check("no CVE-2012-2459-style collision: [1..6] vs [1..6,5,6]", mth(D6) != mth(D6 + D6[4:6]))
    fails = results.count(False)
    print(f"-- {len(results) - fails}/{len(results)} PASS")
    return 0 if fails == 0 else 1


def main(argv):
    global HASH
    if argv[:1] == ["--self-test"]:
        return self_test()
    if not argv or argv[0] not in ("root", "path", "proof"):
        print(__doc__)
        return 2
    cmd, rest = argv[0], argv[1:]
    if rest[:1] == ["--hash"]:
        try:
            HASH = getattr(hashlib, rest[1])
        except (IndexError, AttributeError):
            print("unknown --hash", file=sys.stderr)
            return 2
        rest = rest[2:]
    try:
        if cmd == "root":
            print(mth([bytes.fromhex(x) for x in rest]).hex())
            return 0
        m, leaves = int(rest[0]), [bytes.fromhex(x) for x in rest[1:]]
        if not 0 <= m < len(leaves):
            raise ValueError(f"index {m} outside 0..{len(leaves) - 1}")
        out = path(m, leaves) if cmd == "path" else proof(m, leaves)
    except (ValueError, IndexError, RecursionError) as e:
        print(f"bad arguments: {e}", file=sys.stderr)
        return 2
    print("\n".join(x.hex() for x in out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
