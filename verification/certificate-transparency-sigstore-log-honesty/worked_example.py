#!/usr/bin/env python3
"""Worked example for the article "How Certificate Transparency and Sigstore Keep a Log Honest".

Standard library plus the `cryptography` package (Ed25519) for the signed checkpoint.
Run from this directory:  python3 -I worked_example.py
Every value printed here is quoted in the article.
"""
import base64
import hashlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rfc9162 as t  # noqa: E402  (copy of the RFC 9162 section 2.1 reference code)

results = []


def check(name, ok):
    results.append(ok)
    print(("PASS " if ok else "FAIL ") + name)


def hx(b):
    return b.hex()


# 1. Seven entries, the shape of RFC 9162's example tree (section 2.1.5).
D = [f"entry {i}".encode() for i in range(7)]
leaf = [t.leaf_hash(d) for d in D]
root = {n: t.mth(D[:n]) for n in (3, 4, 7)}
print("leaf hash of d3      ", hx(leaf[3]))
for n in (3, 4, 7):
    print(f"root of size {n}       ", hx(root[n]))

# 2. Inclusion: d3 in the tree of size 7. RFC 9162 names this proof [c, g, l].
p = t.path(3, D)
for name, h in zip(("c", "g", "l"), p):
    print(f"inclusion proof [{name}]  ", hx(h))
check("d3 is included in the tree of size 7", t.verify_inclusion(3, 7, leaf[3], p, root[7]))
check("the same proof fails for d2", not t.verify_inclusion(3, 7, leaf[2], p, root[7]))

# 3. Consistency: size 3 -> 7 is [c, d, g, l]; size 4 -> 7 is [l].
c37 = t.proof(3, D)
c47 = t.proof(4, D)
print("consistency 3->7 items", len(c37), " 4->7 items", len(c47))
check("size 3 is a prefix of size 7", t.verify_consistency(3, 7, root[3], root[7], c37))
check("size 4 is a prefix of size 7", t.verify_consistency(4, 7, root[4], root[7], c47))
check("the 4->7 proof is the hash l of the inclusion proof", c47 == [p[2]])
c, d, g, l = c37
h = t.node_hash(c, d)
k = t.node_hash(g, h)
print("inner node h = H(0x01||c||d)", hx(h))
print("inner node k = H(0x01||g||h)", hx(k))
check("3->7 by hand: H(g, c) is the size-3 root and H(H(g, H(c, d)), l) the size-7 root",
      t.node_hash(g, c) == root[3] and t.node_hash(k, l) == root[7] and k == root[4])

# 4. Split view: the log shows view A to one client and view B (entry 5 replaced) to another.
B = list(D)
B[5] = b"entry 5, rewritten for one victim"
rootA7, rootB7 = t.mth(D), t.mth(B)
check("both views have size 7 and different roots", rootA7 != rootB7)
check("both views extend the same size-4 head", t.verify_consistency(4, 7, root[4], rootA7, t.proof(4, D))
      and t.verify_consistency(4, 7, root[4], rootB7, t.proof(4, B)))
B8 = B + [b"entry 7"]
proofB = t.proof(7, B8)
check("B's own 7->8 proof verifies against B's head", t.verify_consistency(7, 8, rootB7, t.mth(B8), proofB))
check("a witness holding A's head rejects B's size-8 head", not t.verify_consistency(7, 8, rootA7, t.mth(B8), proofB))

# 5. Cox's client: cached (N, T) = (4, root4); record 5 arrives; latest head is (7, root7).
cached = (4, root[4])
latest = (7, root[7])
ok_update = t.verify_consistency(cached[0], latest[0], cached[1], latest[1], t.proof(cached[0], D))
cached = latest if ok_update else cached
ok_record = t.verify_inclusion(5, cached[0], t.leaf_hash(D[5]), t.path(5, D), cached[1])
check("Cox client: update accepted, then record 5 accepted", ok_update and ok_record)
ok_victim = t.verify_inclusion(5, 7, t.leaf_hash(B[5]), t.path(5, B), cached[1])
check("Cox client: B's record 5 fails against the cached head of A", not ok_victim)
# The victim's side: its client is served view B from the shared size-4 head.
victim = (4, root[4])
ok_b_update = t.verify_consistency(4, 7, root[4], rootB7, t.proof(4, B))
victim = (7, rootB7) if ok_b_update else victim
ok_b_record = t.verify_inclusion(5, 7, t.leaf_hash(B[5]), t.path(5, B), victim[1])
A8 = D + [b"entry 7"]
ok_back_to_a = t.verify_consistency(7, 8, victim[1], t.mth(A8), t.proof(7, A8))
check("victim's client accepts view B and B's record 5, then rejects A's size-8 head",
      ok_b_update and ok_b_record and not ok_back_to_a)

# 6. A checkpoint as a C2SP signed note, signed with a TEST key derived from a public string.
try:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives import serialization
except ImportError:
    print("SKIP signed checkpoint: the cryptography package is not installed")
else:
    origin = "example.org/article-log"
    seed = hashlib.sha256(b"test key for an article, never use").digest()
    sk = Ed25519PrivateKey.from_private_bytes(seed)
    pk = sk.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    key_id = hashlib.sha256(origin.encode() + b"\n" + b"\x01" + pk).digest()[:4]
    text = f"{origin}\n7\n{base64.b64encode(root[7]).decode()}\n"
    sig = sk.sign(text.encode())
    note = text + "\n" + "— " + origin + " " + base64.b64encode(key_id + sig).decode() + "\n"
    print("---- checkpoint ----")
    print(note, end="")
    print("--------------------")
    print("vkey", origin + "+" + key_id.hex() + "+" + base64.b64encode(b"\x01" + pk).decode())
    sk.public_key().verify(sig, text.encode())
    check("Ed25519 signature over the note text verifies", True)

print(f"-- {sum(results)}/{len(results)} PASS")
sys.exit(0 if all(results) else 1)
