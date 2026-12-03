#!/usr/bin/env python3
"""Checks for the worked values in "Merkle Tree Variants - What Each Design Changes".

Standard library only. Run: python3 -I variants.py   (expects every line to read PASS)

Each check reproduces one concrete anchor of the article from the rule stated in its source:
  1. RFC 9162 domain separation (RFC 9162 section 2.1): without the 0x00/0x01 prefixes,
     a 64-byte leaf equal to two child hashes gives the same root as the two-leaf tree.
  2. Bitcoin's odd-level duplication (Bitcoin Core src/consensus/merkle.cpp, CVE-2012-2459):
     [1..6] and [1..6,5,6] share a root; the RFC 9162 split gives two roots.
  3. Merkle Mountain Range (Todd): the peaks of a 13-leaf range are perfect trees of 8, 4 and 1.
  4. BLAKE3 tree mode (BLAKE3 spec section 2.1) splits a whole number of chunks the way
     RFC 9162 splits leaves: left subtree = largest power of two below n.
  5. Sparse Merkle tree (Dahlberg-Pulls-Peeters section 3.2): one precomputed default digest per
     height (257 for heights 0 to 256); with one key set, its membership proof and another key's
     absence proof are both 256 siblings and both recompute the root.
  6. Git object id (Pro Git section 10.2): SHA-1("blob 16\\0what is up, doc?").
  7. Indexed Merkle tree (Verdict section III): non-membership of a label = membership of
     the leaf with low < label < next.
  8. Concurrent Merkle tree (Solana whitepaper section 2): two writes against one root both
     succeed when the second proof is patched from the change log at the critical level.
"""
import hashlib

results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail else ""))


def sha256(b):
    return hashlib.sha256(b).digest()


# 1. RFC 9162 domain separation ------------------------------------------------------------
def naive_root(leaves):
    """Leaf hash H(d), node hash H(l||r), RFC 9162 split, no prefixes."""
    if len(leaves) == 1:
        return sha256(leaves[0])
    k = 1
    while k * 2 < len(leaves):
        k *= 2
    return sha256(naive_root(leaves[:k]) + naive_root(leaves[k:]))


def mth(leaves):
    """RFC 9162 Merkle Tree Hash: H(0x00||d) for leaves, H(0x01||l||r) for nodes."""
    if len(leaves) == 0:
        return sha256(b"")
    if len(leaves) == 1:
        return sha256(b"\x00" + leaves[0])
    k = 1
    while k * 2 < len(leaves):
        k *= 2
    return sha256(b"\x01" + mth(leaves[:k]) + mth(leaves[k:]))


a, b = b"alice:100", b"bob:250"
forged_leaf = sha256(a) + sha256(b)  # 64 bytes: two leaf hashes side by side
check("no prefixes: 64-byte leaf tree [H(a)||H(b)] has the root of tree [a, b]",
      naive_root([forged_leaf]) == naive_root([a, b]),
      "root " + naive_root([a, b]).hex()[:16] + "...")
forged_rfc = sha256(b"\x00" + a) + sha256(b"\x00" + b)
check("RFC 9162 prefixes: the same trick gives a different root",
      mth([forged_rfc]) != mth([a, b]))


# 2. Bitcoin duplication (CVE-2012-2459) ---------------------------------------------------
def sha256d(x):
    return sha256(sha256(x))


def bitcoin_root(hashes):
    level = list(hashes)
    while len(level) > 1:
        if len(level) % 2:
            level.append(level[-1])  # duplicate the last hash at an odd level
        level = [sha256d(level[i] + level[i + 1]) for i in range(0, len(level), 2)]
    return level[0]


txids = [sha256d(bytes([i])) for i in range(1, 7)]
six = txids
eight = txids + [txids[4], txids[5]]
check("Bitcoin: [1..6] and [1..6,5,6] give the same root", bitcoin_root(six) == bitcoin_root(eight),
      "root " + bitcoin_root(six)[::-1].hex()[:16] + "...")
check("RFC 9162: the same two lists give different roots", mth(six) != mth(eight))


# 3. Merkle Mountain Range peaks -----------------------------------------------------------
def mmr_peaks(n):
    """Sizes of the perfect trees of an n-leaf range, largest first (the set bits of n)."""
    return [1 << i for i in range(n.bit_length() - 1, -1, -1) if n >> i & 1]


check("MMR: 13 leaves form peaks of 8, 4 and 1", mmr_peaks(13) == [8, 4, 1], str(mmr_peaks(13)))
check("MMR: 6 leaves form peaks of 4 and 2 (Todd's two-mountain example)", mmr_peaks(6) == [4, 2])
check("MMR: 14 leaves form peaks of 8, 4 and 2 (Todd's three-mountain example)", mmr_peaks(14) == [8, 4, 2])


# 4. BLAKE3 split = RFC 9162 split ---------------------------------------------------------
def blake3_left_bytes(n_bytes):
    # BLAKE3 spec 2.1: left subtree holds the first 2^(10 + floor(log2(floor((n-1)/1024)))) bytes
    q = (n_bytes - 1) // 1024
    return 1 << (10 + q.bit_length() - 1)


def rfc_k(n):
    k = 1
    while k * 2 < n:
        k *= 2
    return k


same = all(blake3_left_bytes(1024 * c) // 1024 == rfc_k(c) for c in range(2, 4097))
check("BLAKE3 left subtree (in whole chunks) = RFC 9162 k, for 2 to 4096 chunks", same)
check("BLAKE3: a 5-chunk input puts 4 chunks on the left", blake3_left_bytes(5 * 1024) == 4 * 1024)


# 5. Sparse Merkle tree default digests ----------------------------------------------------
A0 = b"\x00"  # attribute of an empty leaf (non-member)
A1 = b"\x01"  # attribute of a set leaf (member)
DEPTH = 256
defaults = [sha256(A0)]
for _ in range(DEPTH):
    defaults.append(sha256(defaults[-1] + defaults[-1]))
check("SMT: one precomputed default digest per height, 257 for heights 0 to 256",
      len(defaults) == DEPTH + 1, "empty root " + defaults[DEPTH].hex()[:16] + "...")


def to_bits(digest):
    return [(digest[i // 8] >> (7 - i % 8)) & 1 for i in range(DEPTH)]  # bit 0 = top level


def path_nodes(leaf, bits, siblings):
    """Hashes from the leaf (height 0) up to the root (height 256); siblings[h] is the sibling at height h."""
    nodes = [leaf]
    for h in range(DEPTH):
        bit = bits[DEPTH - 1 - h]
        nodes.append(sha256(siblings[h] + nodes[-1]) if bit else sha256(nodes[-1] + siblings[h]))
    return nodes


bits1 = to_bits(sha256(b"some key"))
member_proof = defaults[:DEPTH]                     # only one key is set: every sibling is a default
nodes1 = path_nodes(sha256(A1), bits1, member_proof)
r1 = nodes1[-1]
check("SMT: setting one key changes the empty root", r1 != defaults[DEPTH])
check("SMT: its membership proof is 256 siblings and recomputes the root",
      len(member_proof) == DEPTH and path_nodes(sha256(A1), bits1, member_proof)[-1] == r1)
bits2 = to_bits(sha256(b"another key"))
d = next(i for i in range(DEPTH) if bits1[i] != bits2[i])  # first level (from the top) where paths split
split_h = DEPTH - 1 - d                                   # that level's height
absence_proof = list(defaults[:DEPTH])
absence_proof[split_h] = nodes1[split_h]                  # the one non-default sibling: key 1's subtree
check("SMT: another key's absence proof (empty leaf, 256 siblings) recomputes the same root",
      len(absence_proof) == DEPTH and path_nodes(sha256(A0), bits2, absence_proof)[-1] == r1,
      f"paths split at depth {d}")
check("SMT: the same proof with the leaf set to 'present' fails",
      path_nodes(sha256(A1), bits2, absence_proof)[-1] != r1)


# 6. Git blob id ---------------------------------------------------------------------------
content = b"what is up, doc?"
oid = hashlib.sha1(b"blob %d\x00" % len(content) + content).hexdigest()
check("git: blob 'what is up, doc?' has id bd9dbf5a...", oid == "bd9dbf5aae1a3862dd1526723246b20206e5fc37", oid)


# 7. Indexed Merkle tree non-membership ----------------------------------------------------
W = 8
LOW, HIGH = 0, (1 << W) - 1  # reserved labels 0^w and 1^w
leaves = [(1, LOW, 0, HIGH)]  # (active, label, value, next)


def insert(label, value):
    for i, (act, lab, val, nxt) in enumerate(leaves):
        if act and lab < label < nxt:  # the low leaf proves the label is absent
            leaves[i] = (act, lab, val, label)
            leaves.append((1, label, value, nxt))
            return
    raise ValueError("label present")


def low_leaf(label):
    return next((lf for lf in leaves if lf[0] and lf[1] < label < lf[3]), None)


insert(5, 50)
insert(9, 90)
check("indexed tree: 7 is absent, shown by the leaf (5, next 9)", low_leaf(7) == (1, 5, 50, 9), str(low_leaf(7)))
check("indexed tree: 9 is present, so no leaf has low < 9 < next", low_leaf(9) is None)


# 8. Concurrent Merkle tree (depth 3, change-log patching) ---------------------------------
D = 3
EMPTY = bytes(32)


class Tree:
    def __init__(self, leaves):
        self.leaves = list(leaves)

    def root(self):
        level = self.leaves
        while len(level) > 1:
            level = [sha256(level[i] + level[i + 1]) for i in range(0, len(level), 2)]
        return level[0]

    def proof(self, idx):
        out, level, i = [], self.leaves, idx
        while len(level) > 1:
            out.append(level[i ^ 1])  # sibling, leaf level first
            level = [sha256(level[j] + level[j + 1]) for j in range(0, len(level), 2)]
            i //= 2
        return out

    def path(self, idx):
        """Nodes on the path from the leaf up to (not including) the root, leaf level first."""
        out, level, i = [], self.leaves, idx
        while len(level) > 1:
            out.append(level[i])
            level = [sha256(level[j] + level[j + 1]) for j in range(0, len(level), 2)]
            i //= 2
        return out


def root_from(leaf, idx, proof):
    node = leaf
    for sib in proof:
        node = sha256(sib + node) if idx & 1 else sha256(node + sib)
        idx //= 2
    return node


t = Tree([sha256(bytes([i])) for i in range(8)])
r0 = t.root()
proof_x8 = t.proof(0)  # leaf index 0 (X8 in the paper), proof taken against r0
# First write: leaf index 2 (X10) is replaced; the program records its new path (change log).
t.leaves[2] = sha256(b"cyan")
change_log_path = t.path(2)
r_after_cyan = t.root()
# The stale proof for leaf 0 no longer reaches the current root.
stale_ok = root_from(t.leaves[0], 0, proof_x8) == r_after_cyan
# Patch: the critical level is where the paths of indices 0 and 2 meet.
x = 0 ^ 2
leading_zeros = D - x.bit_length()  # depth (from the root) where the two paths still agree
crit_depth = leading_zeros + 1      # the proof node one level below the meeting point
level_from_leaf = D - crit_depth    # same node, counted from the leaf level
patched = list(proof_x8)
patched[level_from_leaf] = change_log_path[level_from_leaf]
check("concurrent tree: the stale proof for leaf 0 fails after the write to leaf 2", not stale_ok)
check("concurrent tree: 0 XOR 2 = 010b, one leading zero, patch the proof node at depth 2",
      x == 0b010 and leading_zeros == 1 and crit_depth == 2)
check("concurrent tree: the patched proof reaches the current root",
      root_from(t.leaves[0], 0, patched) == r_after_cyan)

print(f"-- {sum(results)}/{len(results)} PASS")
