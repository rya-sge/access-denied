#!/usr/bin/env python3
"""Line-by-line Python model of SPL's concurrent Merkle tree, checked against a plain Merkle tree.

Models (solana-program/account-compression at b229799e395cb78867e3753cf27534ecac375843, 2025-02-28):
  libraries/concurrent-merkle-tree/src/changelog.rs          ChangeLog.update_proof_or_leaf
  libraries/concurrent-merkle-tree/src/concurrent_merkle_tree.rs
      initialize, append, set_leaf, prove_leaf, fill_empty_or_append,
      fast_forward_proof, find_root_in_changelog, check_valid_leaf, update_buffers_from_proof
  account-compression/programs/account-compression/src/canopy.rs
      get_cached_path_length, update_canopy, fill_in_proof_from_canopy
  account-compression/programs/account-compression/src/events/changelog_event.rs  (path node indices)

Every result of the model is compared with `Plain`, a full binary tree that recomputes every node.
Hash: Keccak-256 of left||right (solana_program::keccak::hashv), empty leaf = 32 zero bytes.

Run: python3 -I -B cmt.py      (standard library only)
"""

import sys

# ---------------------------------------------------------------- Keccak-256 (original padding 0x01, not SHA3-256)
_RC = [0x0000000000000001, 0x0000000000008082, 0x800000000000808A, 0x8000000080008000, 0x000000000000808B,
       0x0000000080000001, 0x8000000080008081, 0x8000000000008009, 0x000000000000008A, 0x0000000000000088,
       0x0000000080008009, 0x000000008000000A, 0x000000008000808B, 0x800000000000008B, 0x8000000000008089,
       0x8000000000008003, 0x8000000000008002, 0x8000000000000080, 0x000000000000800A, 0x800000008000000A,
       0x8000000080008081, 0x8000000000008080, 0x0000000080000001, 0x8000000080008008]
_ROT = [[0, 36, 3, 41, 18], [1, 44, 10, 45, 2], [62, 6, 43, 15, 61], [28, 55, 25, 21, 56], [27, 20, 39, 8, 14]]
_M = (1 << 64) - 1


def _f(a):
    for rc in _RC:
        c = [a[x] ^ a[x + 5] ^ a[x + 10] ^ a[x + 15] ^ a[x + 20] for x in range(5)]
        d = [c[(x - 1) % 5] ^ (((c[(x + 1) % 5] << 1) | (c[(x + 1) % 5] >> 63)) & _M) for x in range(5)]
        a = [a[i] ^ d[i % 5] for i in range(25)]
        b = [0] * 25
        for x in range(5):
            for y in range(5):
                r = _ROT[x][y]
                v = a[x + 5 * y]
                b[y + 5 * ((2 * x + 3 * y) % 5)] = ((v << r) | (v >> (64 - r))) & _M if r else v
        a = [b[i] ^ ((~b[(i % 5 + 1) % 5 + 5 * (i // 5)]) & b[(i % 5 + 2) % 5 + 5 * (i // 5)]) for i in range(25)]
        a[0] ^= rc
    return a


def keccak256(data: bytes) -> bytes:
    rate = 136
    msg = bytearray(data) + b"\x01"
    while len(msg) % rate:
        msg += b"\x00"
    msg[-1] |= 0x80
    st = [0] * 25
    for off in range(0, len(msg), rate):
        for i in range(rate // 8):
            st[i] ^= int.from_bytes(msg[off + 8 * i:off + 8 * i + 8], "little")
        st = _f(st)
    return b"".join(st[i].to_bytes(8, "little") for i in range(4))


EMPTY = bytes(32)


def H(a, b):
    return keccak256(a + b)


def hash_to_parent(node, sibling, is_left):           # hash.rs
    return H(node, sibling) if is_left else H(sibling, node)


def recompute(leaf, proof, index):                     # hash.rs
    node = leaf
    for depth, sib in enumerate(proof):
        node = hash_to_parent(node, sib, (index >> depth) & 1 == 0)
    return node


_EMPTY_CACHE = [EMPTY]


def empty_node(level):                                 # node.rs
    while len(_EMPTY_CACHE) <= level:
        _EMPTY_CACHE.append(H(_EMPTY_CACHE[-1], _EMPTY_CACHE[-1]))
    return _EMPTY_CACHE[level]


def fill_in_proof(proof_vec, depth):                   # hash.rs
    return list(proof_vec) + [empty_node(i) for i in range(len(proof_vec), depth)]


class TreeError(Exception):
    pass


# ---------------------------------------------------------------- reference: a plain full tree
class Plain:
    def __init__(self, depth):
        self.d = depth
        self.leaves = [EMPTY] * (1 << depth)

    def root(self):
        level = self.leaves
        while len(level) > 1:
            level = [H(level[i], level[i + 1]) for i in range(0, len(level), 2)]
        return level[0]

    def proof(self, index):
        out, level, i = [], self.leaves, index
        while len(level) > 1:
            out.append(level[i ^ 1])
            level = [H(level[j], level[j + 1]) for j in range(0, len(level), 2)]
            i >>= 1
        return out


# ---------------------------------------------------------------- model of ChangeLog (changelog.rs)
class ChangeLog:
    def __init__(self, depth):
        self.root, self.path, self.index = EMPTY, [EMPTY] * depth, 0

    def replace_and_recompute_path(self, index, node, proof):
        self.index = index
        for i, sib in enumerate(proof):
            self.path[i] = node
            node = hash_to_parent(node, sib, (self.index >> i) & 1 == 0)
        self.root = node                                # root AFTER the path is applied
        return node

    def update_proof_or_leaf(self, leaf_index, proof, leaf, depth, trace=None):
        padding = 32 - depth
        if leaf_index != self.index:
            x = ((leaf_index ^ self.index) << padding) & 0xFFFFFFFF
            common = 32 - x.bit_length()                # u32 leading_zeros
            critbit = (depth - 1) - common
            if trace is not None:
                trace.append(critbit)
            proof[critbit] = self.path[critbit]
            return leaf
        return self.path[0]


# ---------------------------------------------------------------- model of ConcurrentMerkleTree
class CMT:
    def __init__(self, depth, buf):
        assert depth < 31 and buf & (buf - 1) == 0
        self.D, self.B = depth, buf
        self.seq = self.active = self.size = 0
        self.cl = [ChangeLog(depth) for _ in range(buf)]
        self.r_proof, self.r_leaf, self.r_index = [EMPTY] * depth, EMPTY, 0

    def initialize(self):
        self.r_proof = [empty_node(i) for i in range(self.D)]
        self.cl[0].root = empty_node(self.D)
        self.cl[0].path = [empty_node(i) for i in range(self.D)]
        self.seq, self.active, self.size = 0, 0, 1
        return self.cl[0].root

    def root(self):
        return self.cl[self.active].root

    def _counters(self):
        self.active = (self.active + 1) & (self.B - 1)
        if self.size < self.B:
            self.size += 1
        self.seq += 1

    def append(self, node):
        if node == EMPTY:
            raise TreeError("CannotAppendEmptyNode")
        if self.r_index >= 1 << self.D:
            raise TreeError("TreeFull")
        if self.r_index == 0:
            proof = list(self.r_proof)
            old = recompute(EMPTY, proof, 0)
            assert old == empty_node(self.D)
            return self._try_apply(old, EMPTY, node, proof, 0, False)
        leaf = node
        inter = (self.r_index & -self.r_index).bit_length() - 1      # trailing_zeros
        change = [EMPTY] * self.D
        inode = self.r_leaf
        for i in range(self.D):
            change[i] = node
            if i < inter:
                sib = empty_node(i)
                inode = hash_to_parent(inode, self.r_proof[i], ((self.r_index - 1) >> i) & 1 == 0)
                node = hash_to_parent(node, sib, True)
                self.r_proof[i] = sib
            elif i == inter:
                node = hash_to_parent(node, inode, False)
                self.r_proof[inter] = inode
            else:
                node = hash_to_parent(node, self.r_proof[i], ((self.r_index - 1) >> i) & 1 == 0)
        self._counters()
        c = self.cl[self.active]
        c.root, c.path, c.index = node, change, self.r_index
        self.r_index += 1
        self.r_leaf = leaf
        return node

    def _find_root(self, root):
        for i in range(self.size):
            j = (self.active - i) & (self.B - 1)
            if self.cl[j].root == root:
                return j
        return None

    def _fast_forward(self, leaf, proof, leaf_index, start, full, trace=None):
        mask, j, upd = self.B - 1, start, leaf
        while True:
            if not full and j == self.active:
                break
            j = (j + 1) & mask                           # increments BEFORE applying
            upd = self.cl[j].update_proof_or_leaf(leaf_index, proof, upd, self.D, trace)
            if full and j == self.active:
                break
        return upd == leaf, upd

    def _check_valid_leaf(self, root, leaf, proof, idx, allow_inferred, trace=None):
        j = self._find_root(root)
        if j is not None:
            start, full = j, False
        elif allow_inferred:
            start, full = (self.active - (self.size - 1)) & (self.B - 1), True
        else:
            raise TreeError("RootNotFound")
        unchanged, upd = self._fast_forward(leaf, proof, idx, start, full, trace)
        if not unchanged:
            raise TreeError("LeafContentsModified")
        return recompute(upd, proof, idx) == self.root()   # always the CURRENT root

    def _try_apply(self, root, leaf, new_leaf, proof, idx, allow_inferred, trace=None):
        if not self._check_valid_leaf(root, leaf, proof, idx, allow_inferred, trace):
            raise TreeError("InvalidProof")
        self._counters()
        c = self.cl[self.active]
        new_root = c.replace_and_recompute_path(idx, new_leaf, proof)
        if self.r_index < 1 << self.D:
            if idx < self.r_index:
                self.r_leaf = c.update_proof_or_leaf(self.r_index - 1, self.r_proof, self.r_leaf, self.D)
            else:
                assert idx == self.r_index
                self.r_proof = list(proof)
                self.r_index = idx + 1
                self.r_leaf = c.path[0]
        return new_root

    def set_leaf(self, root, prev, new, proof_vec, idx, trace=None):
        if idx >= 1 << self.D or idx > self.r_index:
            raise TreeError("LeafIndexOutOfBounds")
        return self._try_apply(root, prev, new, fill_in_proof(proof_vec, self.D), idx, True, trace)

    def prove_leaf(self, root, leaf, proof_vec, idx):
        if idx >= 1 << self.D or idx > self.r_index:
            raise TreeError("LeafIndexOutOfBounds")
        if not self._check_valid_leaf(root, leaf, fill_in_proof(proof_vec, self.D), idx, True):
            raise TreeError("InvalidProof")

    def fill_empty_or_append(self, root, leaf, proof_vec, idx):
        try:
            return self._try_apply(root, EMPTY, leaf, fill_in_proof(proof_vec, self.D), idx, False)
        except TreeError as e:
            if str(e) == "LeafContentsModified":
                return self.append(leaf)
            raise


# ---------------------------------------------------------------- model of the canopy (canopy.rs)
def cached_path_length(n_nodes, max_depth):
    p = n_nodes + 2
    if p & (p - 1) != 0:
        raise TreeError("CanopyLengthMismatch: not 2 less than a power of 2")
    if p > 1 << (max_depth + 1):
        raise TreeError("CanopyLengthMismatch: too large")
    return (p & -p).bit_length() - 1 - 1


def changelog_event_path(c, depth):                    # events/changelog_event.rs
    path = [((1 << (depth - lvl)) + (c.index >> lvl), n) for lvl, n in enumerate(c.path)]
    path.append((1, c.root))
    return path


def update_canopy(canopy, depth, cmt):
    n = cached_path_length(len(canopy), depth)
    path = changelog_event_path(cmt.cl[cmt.active], depth)
    for idx, node in list(reversed(path))[1:1 + n]:
        canopy[idx - 2] = node


def fill_in_proof_from_canopy(canopy, depth, index, proof):
    n = cached_path_length(len(canopy), depth)
    node_idx = ((1 << depth) + index) >> (depth - n)
    inferred = []
    while node_idx > 1:
        s = node_idx - 2
        cached = s + 1 if s % 2 == 0 else s - 1
        if canopy[cached] == EMPTY:
            level = depth - (node_idx.bit_length() - 1)
            inferred.append(empty_node(level))
        else:
            inferred.append(canopy[cached])
        node_idx >>= 1
    overlap = max(len(proof) + len(inferred) - depth, 0)
    return list(proof) + inferred[overlap:]


# ---------------------------------------------------------------- checks
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail else ""))


def leaf(tag):
    return keccak256(tag.encode())


def short(b):
    return b.hex()[:8]


def main():
    check("keccak256('') = c5d24601…a470 (Keccak, not SHA3-256)",
          keccak256(b"").hex() == "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470")

    # 1. appends without proofs reproduce the plain tree, and the rightmost proof stays exact
    D = 3
    t, p = CMT(D, 8), Plain(D)
    check("empty root equals the plain tree of 8 zero leaves", t.initialize() == p.root())
    ok = True
    for i in range(6):
        t.append(leaf(f"x{8 + i}"))
        p.leaves[i] = leaf(f"x{8 + i}")
        ok &= t.root() == p.root() and t.r_proof == p.proof(i) and t.r_index == i + 1
    check("6 appends: root and rightmost proof equal the plain tree after each", ok, f"root {short(t.root())}")
    # paper figure 4: next append goes to index 6 (X14); trailing zeros of 6 = 1, critical node X6
    check("appending at index 6 takes the old path's node at level 1, X6 (trailing_zeros(6) = 1)",
          (6 & -6).bit_length() - 1 == 1)

    # 2. paper figure 3: two writers hold proofs against the same root R
    for i in range(6, 8):
        t.append(leaf(f"x{8 + i}"))
        p.leaves[i] = leaf(f"x{8 + i}")
    R = t.root()
    proof_cyan, proof_orange = p.proof(2), p.proof(0)        # X10 (index 2), X8 (index 0)
    old10, old8 = p.leaves[2], p.leaves[0]
    t.set_leaf(R, old10, leaf("x10c"), proof_cyan, 2)
    p.leaves[2] = leaf("x10c")
    plain_check = recompute(old8, proof_orange, 0) == t.root()
    check("after the cyan write, the orange proof fails a plain check against the new root", not plain_check)
    trace = []
    t.set_leaf(R, old8, leaf("x8o"), proof_orange, 0, trace)
    p.leaves[0] = leaf("x8o")
    check("the orange write still succeeds: one proof node swapped at index 1 (X5 -> X5c)",
          trace == [1] and t.root() == p.root(), f"critbit indices {trace}, root {short(t.root())}")

    # 3. a stale leaf is refused even with a fast-forwarded proof
    R2 = t.root()
    pr = p.proof(5)
    t.set_leaf(R2, p.leaves[5], leaf("x13-new"), pr, 5)
    stale = p.leaves[5]
    p.leaves[5] = leaf("x13-new")
    try:
        t.set_leaf(R2, stale, leaf("x13-again"), pr, 5)
        check("rewriting a leaf from its old value is refused", False)
    except TreeError as e:
        check("rewriting a leaf from its old value is refused", str(e) == "LeafContentsModified", str(e))

    # 3b. a leaf changed and changed back (A -> B -> A): an old proof for A is accepted again
    R3, pr4, a4 = t.root(), p.proof(4), p.leaves[4]
    t.set_leaf(t.root(), a4, leaf("x12-B"), p.proof(4), 4)
    p.leaves[4] = leaf("x12-B")
    t.set_leaf(t.root(), leaf("x12-B"), a4, p.proof(4), 4)
    p.leaves[4] = a4
    t.set_leaf(R3, a4, leaf("x12-C"), pr4, 4)
    p.leaves[4] = leaf("x12-C")
    check("a leaf changed and changed back: the old proof for the old value is accepted",
          t.root() == p.root())

    # 4. the root argument is a hint: an unknown root still works for set_leaf, never for insert
    junk = keccak256(b"not a root of this tree")
    t.set_leaf(junk, p.leaves[7], leaf("x15-new"), p.proof(7), 7)
    p.leaves[7] = leaf("x15-new")
    check("set_leaf with a root that never existed, but a current proof, succeeds", t.root() == p.root())
    try:
        t.fill_empty_or_append(junk, leaf("y"), p.proof(3), 3)
        check("insert_or_append with an unknown root is refused", False)
    except TreeError as e:
        check("insert_or_append with an unknown root is refused", str(e) == "RootNotFound", str(e))

    # 5. buffer of 8: a proof older than the buffer
    t2, q = CMT(4, 8), Plain(4)
    t2.initialize()
    for i in range(16):
        t2.append(leaf(f"a{i}"))
        q.leaves[i] = leaf(f"a{i}")
    R0, pr0, old0 = t2.root(), q.proof(0), q.leaves[0]
    # 8 writes on the right half (indices 8..15) push R0 out of the buffer
    for k in range(8):
        i = 8 + k
        t2.set_leaf(t2.root(), q.leaves[i], leaf(f"b{i}"), q.proof(i), i)
        q.leaves[i] = leaf(f"b{i}")
    check("after 8 writes the original root is no longer in the buffer of 8", t2._find_root(R0) is None)
    # every change sits under proof[3]; the newest change carries the current value of that node
    t2.set_leaf(R0, old0, leaf("c0"), pr0, 0)
    q.leaves[0] = leaf("c0")
    check("set_leaf with that stale proof still succeeds: the full-buffer replay rebuilt proof[3]",
          t2.root() == q.root())

    # 6. full buffer: the oldest stored change is skipped by the replay
    t3, u = CMT(4, 8), Plain(4)
    t3.initialize()
    for i in range(16):
        t3.append(leaf(f"a{i}"))
        u.leaves[i] = leaf(f"a{i}")
    Rs, prs, olds = t3.root(), u.proof(0), u.leaves[0]
    # change 1 touches proof[1] of leaf 0 (index 2); then 7 writes on index 8 (proof[3] only)
    t3.set_leaf(t3.root(), u.leaves[2], leaf("z2"), u.proof(2), 2)
    u.leaves[2] = leaf("z2")
    for k in range(7):
        t3.set_leaf(t3.root(), u.leaves[8], leaf(f"z8-{k}"), u.proof(8), 8)
        u.leaves[8] = leaf(f"z8-{k}")
    oldest = (t3.active - (t3.size - 1)) & 7
    check("buffer full: Rs is gone and the oldest stored entry is the write on index 2",
          t3._find_root(Rs) is None and t3.cl[oldest].index == 2)
    try:
        t3.set_leaf(Rs, olds, leaf("c0"), prs, 0)
        check("the replay starts after the oldest entry, so the write on index 2 is not applied", False)
    except TreeError as e:
        check("the replay starts after the oldest entry, so the write on index 2 is not applied",
              str(e) == "InvalidProof", str(e))
    pr_fixed = list(prs)
    for j in range(0, 8):                                       # same replay, starting AT the oldest entry
        t3.cl[(oldest + j) & 7].update_proof_or_leaf(0, pr_fixed, olds, 4)
    check("applying that entry too would have produced a valid proof",
          recompute(olds, pr_fixed, 0) == t3.root())

    # 6b. the same sequence with 7 changes instead of 8: the root is still stored, the write succeeds
    t5, w = CMT(4, 8), Plain(4)
    t5.initialize()
    for i in range(16):
        t5.append(leaf(f"a{i}"))
        w.leaves[i] = leaf(f"a{i}")
    Rs5, prs5, olds5 = t5.root(), w.proof(0), w.leaves[0]
    t5.set_leaf(t5.root(), w.leaves[2], leaf("z2"), w.proof(2), 2)
    w.leaves[2] = leaf("z2")
    for k in range(6):
        t5.set_leaf(t5.root(), w.leaves[8], leaf(f"z8-{k}"), w.proof(8), 8)
        w.leaves[8] = leaf(f"z8-{k}")
    t5.set_leaf(Rs5, olds5, leaf("c0"), prs5, 0)
    w.leaves[0] = leaf("c0")
    check("with 7 changes since the proof (buffer 8) the root is found and the write succeeds",
          t5.root() == w.root())

    # 6c. the documented limit: B requests built against one root, the first included, all succeed
    t6, y = CMT(4, 8), Plain(4)
    t6.initialize()
    for i in range(16):
        t6.append(leaf(f"a{i}"))
        y.leaves[i] = leaf(f"a{i}")
    R6 = t6.root()
    reqs = [(i, y.leaves[i], y.proof(i)) for i in range(8)]
    ok6 = 0
    for i, old, pr in reqs:
        t6.set_leaf(R6, old, leaf(f"s{i}"), pr, i)
        y.leaves[i] = leaf(f"s{i}")
        ok6 += 1
    check("8 requests built against the same root (buffer 8) all succeed, as lib.rs documents",
          ok6 == 8 and t6.root() == y.root())

    # 7. canopy: sizes and a truncated proof
    check("canopy of 2 levels: 6 nodes accepted (2^(N+1)-2)", cached_path_length(6, 4) == 2)
    try:
        cached_path_length(7, 4)
        check("canopy of 7 nodes, the doc comment's 2^(N+1)-1, is refused", False)
    except TreeError as e:
        check("canopy of 7 nodes, the doc comment's 2^(N+1)-1, is refused", "CanopyLengthMismatch" in str(e))
    t4, v = CMT(4, 8), Plain(4)
    t4.initialize()
    canopy = [EMPTY] * 6
    for i in range(11):
        t4.append(leaf(f"k{i}"))
        update_canopy(canopy, 4, t4)
        v.leaves[i] = leaf(f"k{i}")
    full = v.proof(3)
    short_proof = full[:2]                                       # 2 nodes sent, 2 from the canopy
    filled = fill_in_proof_from_canopy(canopy, 4, 3, short_proof)
    check("canopy fills the top 2 proof nodes of leaf 3", filled == full)
    t4.set_leaf(t4.root(), v.leaves[3], leaf("k3-new"), filled, 3)
    v.leaves[3] = leaf("k3-new")
    check("replace with a 2-node proof plus canopy succeeds", t4.root() == v.root())

    # 8. sizes against the whitepaper (depth 24, buffer 1024)
    d, b = 24, 1024
    changelog = 32 + 32 * d + 4 + 4
    path = 32 * d + 32 + 4 + 4
    tree = 3 * 8 + b * changelog + path
    check("depth 24, buffer 1024: change logs 827,392 bytes, rightmost proof 808 bytes",
          b * changelog == 827_392 and path == 808, f"tree {tree:,} bytes + 56-byte header")

    n = sum(RESULTS)
    print(f"-- {n}/{len(RESULTS)} PASS")
    return 0 if n == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
