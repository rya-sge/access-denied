#!/usr/bin/env python3
"""Worked example for the article "Proving That Something Is Not There - Sparse vs Indexed Merkle Trees".

Two toy structures, both with SHA-256 so that anyone can recompute the digests:

- a sparse Merkle tree (SMT) of depth 8: key k (0..255) lives at leaf index k, an absent key is an
  empty leaf, empty subtrees use precomputed default digests (Dahlberg, Pulls and Peeters, ePrint
  2016/683, section 3.2);
- an indexed Merkle tree of depth 3: leaves (value, next_value, next_index) form a sorted linked
  list (Verdict, ePrint 2021/1263, section III-B); as in Aztec's nullifier tree, new leaves are
  appended in insertion order (Verdict allows any inactive leaf).

The indexed tree follows Aztec's conventions where they matter for the checks: a leaf whose three
fields are zero hashes to 0, the value of an empty slot (`NullifierLeafPreimage::hash`); a leaf with
next_value == 0 and next_index == 0 "points to infinity" (`points_to_infinity`); the low-leaf test
is low < key and (key < next or points to infinity) (`is_valid_low_leaf`); insertion rejects an
empty low leaf (`batch_insert_no_update`). Aztec hashes with Poseidon2 over a prime field; this
script uses SHA-256 over 32-byte big-endian integers, which changes the digests, not the logic.

Run: python3 -I nonmembership.py      (no dependency outside the standard library)
"""
import hashlib

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail else ""))


def H(*parts):
    return hashlib.sha256(b"".join(parts)).digest()


def u256(x):
    return x.to_bytes(32, "big")


def short(d):
    return d.hex()[:16]


# ---------------------------------------------------------------------------------------------
# Sparse Merkle tree
# ---------------------------------------------------------------------------------------------
SMT_DEPTH = 8
EMPTY = bytes(32)  # value of an empty leaf


def smt_leaf(key, value):
    return H(b"\x00", u256(key), u256(value))


def smt_node(left, right):
    return H(b"\x01", left, right)


DEFAULT = [EMPTY]
for _ in range(SMT_DEPTH):
    DEFAULT.append(smt_node(DEFAULT[-1], DEFAULT[-1]))


class SMT:
    """Stores only non-empty leaves; every other digest is a default digest."""

    def __init__(self, leaf_fn=smt_leaf):
        self.kv = {}
        self.leaf_fn = leaf_fn

    def set(self, key, value):
        self.kv[key] = value

    def node(self, height, index):
        """Digest of the subtree of `height` whose leftmost leaf is index << height."""
        lo, hi = index << height, (index + 1) << height
        keys = [k for k in self.kv if lo <= k < hi]
        if not keys:
            return DEFAULT[height]
        if height == 0:
            return self.leaf_fn(keys[0], self.kv[keys[0]])
        return smt_node(self.node(height - 1, 2 * index), self.node(height - 1, 2 * index + 1))

    def root(self):
        return self.node(SMT_DEPTH, 0)

    def proof(self, key):
        """Siblings from the leaf level up to the level below the root."""
        return [self.node(h, (key >> h) ^ 1) for h in range(SMT_DEPTH)]


def smt_root_from(key, leaf_digest, siblings):
    if len(siblings) != SMT_DEPTH:
        return None
    d = leaf_digest
    for h, sib in enumerate(siblings):
        d = smt_node(sib, d) if (key >> h) & 1 else smt_node(d, sib)
    return d


def smt_verify_member(root, key, value, siblings):
    return smt_root_from(key, smt_leaf(key, value), siblings) == root


def smt_verify_absent(root, key, siblings):
    return smt_root_from(key, EMPTY, siblings) == root


def compress(siblings):
    """Bitmap of non-default siblings plus those siblings only (Dahlberg et al. 4.3, 'sparse audit path')."""
    bitmap, kept = 0, []
    for h, sib in enumerate(siblings):
        if sib != DEFAULT[h]:
            bitmap |= 1 << h
            kept.append(sib)
    return bitmap, kept


def decompress(bitmap, kept):
    out, it = [], iter(kept)
    for h in range(SMT_DEPTH):
        if (bitmap >> h) & 1:
            try:
                out.append(next(it))
            except StopIteration:
                return None
        else:
            out.append(DEFAULT[h])
    if next(it, None) is not None:  # every supplied sibling must be used
        return None
    return out


# ---------------------------------------------------------------------------------------------
# Indexed Merkle tree
# ---------------------------------------------------------------------------------------------
IMT_DEPTH = 3
ZERO = bytes(32)


def imt_leaf_hash(leaf):
    value, next_value, next_index = leaf
    if leaf == (0, 0, 0):
        return ZERO  # Aztec: the empty preimage hashes to 0, the value of an empty slot
    return H(b"\x00", u256(value), u256(next_value), u256(next_index))


def imt_node(left, right):
    return H(b"\x01", left, right)


def points_to_infinity(leaf, mode="both"):
    if mode == "index_only":  # a looser test, as in one place of the Aztec documentation
        return leaf[2] == 0
    return leaf[1] == 0 and leaf[2] == 0


class IMT:
    def __init__(self):
        # Genesis as in barretenberg's indexed tree: padding leaves with keys 0 and 1, chained in
        # increasing order, the last one pointing back to index 0 (that is, to infinity).
        self.leaves = [(0, 1, 1), (1, 0, 0)]

    def low_leaf_index(self, key):
        for i, (v, nv, ni) in enumerate(self.leaves):
            if v < key and (key < nv or points_to_infinity((v, nv, ni))):
                return i
        return None

    def insert(self, key):
        i = self.low_leaf_index(key)
        assert i is not None, "key already present"
        v, nv, ni = self.leaves[i]
        new_index = len(self.leaves)
        assert new_index < 2 ** IMT_DEPTH, "tree full"
        self.leaves.append((key, nv, ni))          # new leaf takes the low leaf's old pointer
        self.leaves[i] = (v, key, new_index)       # low leaf now points to the new leaf

    def digests(self):
        level = [imt_leaf_hash(l) for l in self.leaves] + [ZERO] * (2 ** IMT_DEPTH - len(self.leaves))
        levels = [level]
        while len(level) > 1:
            level = [imt_node(level[i], level[i + 1]) for i in range(0, len(level), 2)]
            levels.append(level)
        return levels

    def root(self):
        return self.digests()[-1][0]

    def proof(self, index):
        levels = self.digests()
        return [levels[h][(index >> h) ^ 1] for h in range(IMT_DEPTH)]


def imt_root_from(index, leaf, siblings):
    d = imt_leaf_hash(leaf)
    for h, sib in enumerate(siblings):
        d = imt_node(sib, d) if (index >> h) & 1 else imt_node(d, sib)
    return d


def is_valid_low_leaf(key, leaf, strict=True, mode="both"):
    low, nxt = leaf[0], leaf[1]
    above_low = low < key if strict else low <= key
    return above_low and (key < nxt or points_to_infinity(leaf, mode))


def root_of(leaves):
    level = [imt_leaf_hash(l) for l in leaves] + [ZERO] * (2 ** IMT_DEPTH - len(leaves))
    while len(level) > 1:
        level = [imt_node(level[i], level[i + 1]) for i in range(0, len(level), 2)]
    return level[0]


def proof_of(leaves, index):
    level = [imt_leaf_hash(l) for l in leaves] + [ZERO] * (2 ** IMT_DEPTH - len(leaves))
    sibs = []
    while len(level) > 1:
        sibs.append(level[index ^ 1])
        level = [imt_node(level[i], level[i + 1]) for i in range(0, len(level), 2)]
        index >>= 1
    return sibs


def imt_verify_absent(root, key, low_leaf, index, siblings,
                      reject_empty=True, strict=True, check_membership=True, mode="both"):
    if reject_empty and low_leaf == (0, 0, 0):
        return False
    if not is_valid_low_leaf(key, low_leaf, strict, mode):
        return False
    if check_membership and imt_root_from(index, low_leaf, siblings) != root:
        return False
    return True


def imt_verify_member(root, key, leaf, index, siblings):
    return leaf[0] == key and imt_root_from(index, leaf, siblings) == root


# ---------------------------------------------------------------------------------------------
def main():
    print("== Sparse Merkle tree, depth 8, keys 3, 77, 200")
    smt = SMT()
    for k, v in ((3, 1111), (77, 2222), (200, 3333)):
        smt.set(k, v)
    root = smt.root()
    print(f"   empty-tree root   {short(DEFAULT[SMT_DEPTH])}")
    print(f"   root              {short(root)}")

    p77 = smt.proof(77)
    check("membership of key 77 = 2222", smt_verify_member(root, 77, 2222, p77))
    check("wrong value for key 77 is rejected", not smt_verify_member(root, 77, 9999, p77))

    p100 = smt.proof(100)
    check("non-membership of key 100 (empty leaf at index 100)", smt_verify_absent(root, 100, p100))
    check("non-membership of key 77 is rejected", not smt_verify_absent(root, 77, smt.proof(77)))

    nd = [h for h in range(SMT_DEPTH) if p100[h] != DEFAULT[h]]
    bitmap, kept = compress(p100)
    print(f"   key 100: path bits {100:08b} (read from the right), non-default siblings at heights {nd}")
    print(f"   full proof {SMT_DEPTH} x 32 = {SMT_DEPTH * 32} bytes; compressed: bitmap {bitmap:08b} + "
          f"{len(kept)} x 32 = {len(kept) * 32} bytes")
    check("compressed proof decompresses to the full proof", decompress(bitmap, kept) == p100)
    check("compressed proof with an extra unused sibling is rejected",
          decompress(bitmap, kept + [b"\x07" * 32]) is None)

    other = SMT()
    for k, v in ((200, 3333), (3, 1111), (77, 2222)):
        other.set(k, v)
    check("same keys inserted in another order give the same root (history independence)",
          other.root() == root)

    # Pitfall: an encoding where a stored value can equal the empty leaf.
    naive = SMT(leaf_fn=lambda k, v: u256(v))  # leaf = the raw value, empty = 0
    naive.set(42, 0)
    check("naive encoding: storing value 0 at key 42 leaves the empty-tree root unchanged",
          naive.root() == DEFAULT[SMT_DEPTH])
    check("so key 42 'absent' verifies although 42 was written",
          smt_root_from(42, EMPTY, naive.proof(42)) == naive.root())
    sound = SMT()
    sound.set(42, 0)
    check("encoding H(0x00, key, value): storing 0 changes the root", sound.root() != DEFAULT[SMT_DEPTH])

    print("\n== Indexed Merkle tree, depth 3: genesis keys 0 and 1, then insert 30, 10, 20, 50")
    imt = IMT()
    roots = [imt.root()]
    for k in (30, 10, 20, 50):
        imt.insert(k)
        roots.append(imt.root())
    for i, leaf in enumerate(imt.leaves):
        print(f"   leaf {i}: value {leaf[0]:>2}  next_value {leaf[1]:>2}  next_index {leaf[2]}"
              f"   hash {short(imt_leaf_hash(leaf))}")
    root_i = imt.root()
    print(f"   root              {short(root_i)}")

    order = []
    i = 0
    while True:
        order.append(imt.leaves[i][0])
        if points_to_infinity(imt.leaves[i]):
            break
        i = imt.leaves[i][2]
    check("following next_index from leaf 0 visits the values in sorted order",
          order == [0, 1, 10, 20, 30, 50], " -> ".join(map(str, order)))

    li = imt.low_leaf_index(25)
    low = imt.leaves[li]
    check("non-membership of 25: low leaf (20, next 30) at index 4",
          li == 4 and imt_verify_absent(root_i, 25, low, li, imt.proof(li)))
    li60 = imt.low_leaf_index(60)
    check("non-membership of 60: low leaf 50 points to infinity",
          imt.leaves[li60] == (50, 0, 0) and imt_verify_absent(root_i, 60, imt.leaves[li60], li60, imt.proof(li60)))
    check("membership of 20 at index 4", imt_verify_member(root_i, 20, imt.leaves[4], 4, imt.proof(4)))

    print("\n== Broken verifiers (each one accepts a false 'absent' claim that the correct one rejects)")
    # 1. Non-strict comparison: the leaf holding 20 is offered as the low leaf of 20.
    leaf20 = imt.leaves[4]
    check("correct verifier rejects leaf 20 as the low leaf of 20",
          not imt_verify_absent(root_i, 20, leaf20, 4, imt.proof(4)))
    check("verifier using low <= key accepts it: 20 is 'absent'",
          imt_verify_absent(root_i, 20, leaf20, 4, imt.proof(4), strict=False))

    # 2. Empty low leaf at an empty slot: hash 0 matches the slot, and (0, 0, 0) points to infinity.
    empty_index = 7
    check("correct verifier rejects the empty leaf at index 7 as a low leaf",
          not imt_verify_absent(root_i, 20, (0, 0, 0), empty_index, imt.proof(empty_index)))
    check("verifier without the empty-leaf check accepts it: 20 is 'absent'",
          imt_verify_absent(root_i, 20, (0, 0, 0), empty_index, imt.proof(empty_index), reject_empty=False))
    check("the same forgery works for every key, here 30 and 50",
          all(imt_verify_absent(root_i, k, (0, 0, 0), empty_index, imt.proof(empty_index), reject_empty=False)
              for k in (30, 50)))

    # 3. Range check without the membership proof: an invented low leaf (19, 21).
    fake = (19, 21, 3)
    check("correct verifier rejects an invented low leaf (19, next 21)",
          not imt_verify_absent(root_i, 20, fake, 4, imt.proof(4)))
    check("verifier that skips the membership proof accepts it",
          imt_verify_absent(root_i, 20, fake, 4, imt.proof(4), check_membership=False))

    # 4. "Infinity" tested on next_index alone, on a tree whose index 0 holds a real value (not Aztec's layout).
    other = [(20, 30, 2), (10, 20, 0), (30, 0, 0)]
    r_other = root_of(other)
    check("correct verifier rejects (10, next 20, next_index 0) as the low leaf of 30",
          not imt_verify_absent(r_other, 30, other[1], 1, proof_of(other, 1)))
    check("verifier testing next_index == 0 alone accepts it: 30 is 'absent'",
          imt_verify_absent(r_other, 30, other[1], 1, proof_of(other, 1), mode="index_only"))

    print("\n== Inserting 25 into the worked-example tree")
    before = list(imt.leaves)
    imt25 = IMT()
    imt25.leaves = list(before)
    imt25.insert(25)
    changed = [i for i in range(len(imt25.leaves)) if i >= len(before) or imt25.leaves[i] != before[i]]
    for i in changed:
        old = before[i] if i < len(before) else "empty"
        print(f"   leaf {i}: {old} -> {imt25.leaves[i]}")
    print(f"   root {short(root_i)} -> {short(imt25.root())}")
    check("inserting 25 changes leaf 4 to (20, 25, 6) and fills leaf 6 with (25, 30, 2)",
          changed == [4, 6] and imt25.leaves[4] == (20, 25, 6) and imt25.leaves[6] == (25, 30, 2))

    print("\n== Order and cost")
    a, b = IMT(), IMT()
    a.insert(10); a.insert(30)
    b.insert(30); b.insert(10)
    check("indexed tree: same set inserted in another order gives another root (no history independence)",
          a.root() != b.root())
    for name, depth in (("sparse, key = 254-bit field element", 254), ("indexed, Aztec docs", 32),
                        ("indexed, Aztec code NULLIFIER_TREE_HEIGHT", 42)):
        print(f"   {name:<45} depth {depth:>3}: {depth} node hashes per proof")

    print(f"-- {sum(RESULTS)}/{len(RESULTS)} PASS")
    return 0 if all(RESULTS) else 1


if __name__ == "__main__":
    raise SystemExit(main())
