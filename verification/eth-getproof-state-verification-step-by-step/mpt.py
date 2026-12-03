#!/usr/bin/env python3
"""Verify Ethereum Merkle Patricia trie proofs offline (eth_getProof / EIP-1186), standard library only.

  verify_proof(root, key, proof)  walk the proof from the root along keccak-free `key` nibbles, as geth's
                                  trie.VerifyProof does: returns the value, or None for a valid proof of
                                  absence; raises ProofError for a broken proof (missing node, hash mismatch,
                                  bad encoding, unused trailing nodes).
  check_getproof(json, stateRoot) verify a whole eth_getProof result: accountProof against the state root at
                                  key keccak(address), the 4 account fields against the decoded leaf, then each
                                  storageProof against storageHash at key keccak(pad32(slot)).

The trie rules come from the Yellow Paper (Appendix C hex-prefix, Appendix D trie: leaf, extension,
17-item branch, nodes whose RLP is < 32 bytes are embedded, else referenced by Keccak-256) and EIP-1186.
Local copies: resources/cryptography-algorithm/merkle-tree/protocols/2025-02-04-n06-ethereum-yellow-paper.pdf,
resources/ethereum/EIPs/EIPS/eip-1186.md, resources/ethereum/go-ethereum/trie/proof.go.

The proof only binds values to the state root you pass. Getting a TRUSTED state root (a block header whose
hash you trust, then its stateRoot) is the caller's job: see the skill, "Trust anchor".

Usage:
  python3 -I mpt_proof.py --self-test
  python3 -I mpt_proof.py getproof RESULT.json STATE_ROOT_HEX   # RESULT.json = the "result" object, or the full JSON-RPC reply
Exit 0 = valid (self-test: all PASS), 1 = invalid proof or FAIL, 2 = bad arguments.
"""
import json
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


# ---------------------------------------------------------------- RLP
class ProofError(Exception):
    pass


def rlp_encode(x):
    if isinstance(x, (bytes, bytearray)):
        x = bytes(x)
        if len(x) == 1 and x[0] < 0x80:
            return x
        return _len_prefix(len(x), 0x80) + x
    body = b"".join(rlp_encode(i) for i in x)
    return _len_prefix(len(body), 0xC0) + body


def _len_prefix(n, off):
    if n < 56:
        return bytes([off + n])
    nb = n.to_bytes((n.bit_length() + 7) // 8, "big")
    return bytes([off + 55 + len(nb)]) + nb


def rlp_decode(b: bytes):
    item, end = _dec(b, 0)
    if end != len(b):
        raise ProofError("trailing bytes after RLP item")
    return item


def _dec(b, i):
    if i >= len(b):
        raise ProofError("truncated RLP")
    p = b[i]
    if p < 0x80:
        return b[i:i + 1], i + 1
    if p < 0xB8:
        n, s = p - 0x80, i + 1
        if n == 1 and s < len(b) and b[s] < 0x80:
            raise ProofError("non-canonical RLP (single byte < 0x80 with a prefix)")
        return _take(b, s, n), s + n
    if p < 0xC0:
        ln = p - 0xB7
        n = _int(b, i + 1, ln)
        if n < 56:
            raise ProofError("non-canonical RLP (long form for a short string)")
        s = i + 1 + ln
        return _take(b, s, n), s + n
    if p < 0xF8:
        n, s = p - 0xC0, i + 1
    else:
        ln = p - 0xF7
        n = _int(b, i + 1, ln)
        if n < 56:
            raise ProofError("non-canonical RLP (long form for a short list)")
        s = i + 1 + ln
    end, out, j = s + n, [], s
    if end > len(b):
        raise ProofError("truncated RLP list")
    while j < end:
        item, j = _dec(b, j)
        out.append(item)
    if j != end:
        raise ProofError("RLP list length mismatch")
    return out, end


def _take(b, s, n):
    if s + n > len(b):
        raise ProofError("truncated RLP string")
    return b[s:s + n]


def _int(b, s, ln):
    if s + ln > len(b) or (ln and b[s] == 0):
        raise ProofError("bad RLP length")
    return int.from_bytes(b[s:s + ln], "big")


# ---------------------------------------------------------------- trie
EMPTY_ROOT = keccak256(rlp_encode(b""))  # 56e81f17...b421
EMPTY_CODE = keccak256(b"")              # c5d24601...a470


def nibbles(key: bytes):
    return [n for byte in key for n in (byte >> 4, byte & 15)]


def hp_decode(b: bytes):
    """Yellow Paper Appendix C: returns (nibbles, is_leaf)."""
    if not b:
        raise ProofError("empty hex-prefix path")
    flag = b[0] >> 4
    if flag > 3:
        raise ProofError("bad hex-prefix flag")
    n = nibbles(b)
    return (n[1:] if flag & 1 else n[2:]), bool(flag & 2)


def hp_encode(n, leaf):
    f = 2 if leaf else 0
    if len(n) % 2:
        n = [f + 1] + list(n)
    else:
        n = [f, 0] + list(n)
    return bytes(16 * n[i] + n[i + 1] for i in range(0, len(n), 2))


def verify_proof(root: bytes, key: bytes, proof):
    """proof: list of RLP-encoded nodes from the root. Returns the value bytes, or None (proven absent)."""
    by_hash = {keccak256(p): p for p in proof}
    used = set()
    path = nibbles(key)
    want = root
    if root == EMPTY_ROOT and not proof:
        return None
    raw = by_hash.get(want)
    if raw is None:
        raise ProofError("root node missing from the proof")
    used.add(want)
    node = rlp_decode(raw)
    while True:
        if not isinstance(node, list):
            raise ProofError("node is not a list")
        if len(node) == 17:
            if not path:
                val = node[16]
                result = val if val else None
                break
            child, path = node[path[0]], path[1:]
        elif len(node) == 2:
            rest, leaf = hp_decode(node[0])
            if leaf:
                result = node[1] if path == rest else None
                break
            if path[:len(rest)] != rest:
                result = None
                break
            child, path = node[1], path[len(rest):]
        else:
            raise ProofError(f"node with {len(node)} items")
        if isinstance(child, list):          # embedded node (its RLP < 32 bytes)
            if len(rlp_encode(child)) >= 32:
                raise ProofError("embedded node of 32 bytes or more")
            node = child
            continue
        if child == b"":
            result = None
            break
        if len(child) != 32:
            raise ProofError("child reference is neither 32 bytes nor an embedded node")
        raw = by_hash.get(child)
        if raw is None:
            raise ProofError(f"proof node {child.hex()[:16]}… missing")
        used.add(child)
        node = rlp_decode(raw)
    if len(used) != len(proof):
        raise ProofError("proof carries nodes that are not on the path")
    return result


def _strip(b):
    return b.lstrip(b"\x00")


def _hx(s):
    s = s[2:] if s.startswith(("0x", "0X")) else s
    return bytes.fromhex(s if len(s) % 2 == 0 else "0" + s)


def check_getproof(res, state_root: bytes):
    """Returns a list of (ok, message). Raises ProofError on malformed proofs."""
    out = []
    addr = _hx(res["address"]) if "address" in res else None
    if addr is None or len(addr) != 20:
        raise ProofError("result needs the 20-byte 'address' (add it from the request params)")
    acct_raw = verify_proof(state_root, keccak256(addr), [_hx(p) for p in res["accountProof"]])
    if acct_raw is None:
        nonce, bal, sroot, chash = 0, 0, EMPTY_ROOT, EMPTY_CODE
        out.append((True, "account absent from the state trie (proof of absence)"))
    else:
        f = rlp_decode(acct_raw)
        if not isinstance(f, list) or len(f) != 4:
            raise ProofError("account leaf is not a 4-item list")
        nonce, bal = int.from_bytes(f[0], "big"), int.from_bytes(f[1], "big")
        sroot, chash = f[2], f[3]
        out.append((True, "account present in the state trie"))
    for name, got, want in (("nonce", nonce, int(res["nonce"], 16)), ("balance", bal, int(res["balance"], 16)),
                            ("storageHash", sroot, _hx(res["storageHash"])), ("codeHash", chash, _hx(res["codeHash"]))):
        out.append((got == want, f"{name} matches the proven account" if got == want else f"{name} differs: proven {got!r}, claimed {want!r}"))
    for sp in res.get("storageProof", []):
        slot = _hx(sp["key"]).rjust(32, b"\x00")
        if len(slot) != 32:
            raise ProofError("storage key longer than 32 bytes")
        v = verify_proof(sroot, keccak256(slot), [_hx(p) for p in sp["proof"]])
        proven = 0 if v is None else int.from_bytes(rlp_decode(v), "big")
        claimed = int(sp["value"], 16)
        out.append((proven == claimed, f"slot {sp['key']}: proven {proven:#x}, claimed {claimed:#x}"))
    return out


# ---------------------------------------------------------------- reference trie builder (self-test only)
_REGISTRY = {}


def make_proof(rootnode, key):
    """Proof = RLP of every hashed node on the path (root included), like geth's Prove."""
    proof, path, node = [rlp_encode(rootnode)], nibbles(key), rootnode
    while True:
        if len(node) == 17:
            if not path:
                return proof
            child, path = node[path[0]], path[1:]
        else:
            rest, leaf = hp_decode(node[0])
            if leaf or path[:len(rest)] != rest:
                return proof
            child, path = node[1], path[len(rest):]
        if isinstance(child, list):
            node = child
            continue
        if child == b"":
            return proof
        node = _REGISTRY[child]
        proof.append(rlp_encode(node))


def build_with_registry(kv):
    """Build and register every hashed node so make_proof can follow references."""
    items = [(nibbles(k), v) for k, v in sorted(kv.items())]

    def c(items, i):
        if len(items) == 1:
            k, v = items[0]
            return [hp_encode(k[i:], True), v]
        j = i
        while all(len(k) > j for k, _ in items) and len({k[j] for k, _ in items}) == 1:
            j += 1
        if j != i:
            return [hp_encode(items[0][0][i:j], False), n(items, j)]
        u = [n([(k, v) for k, v in items if len(k) > i and k[i] == x], i + 1) for x in range(16)]
        term = [v for k, v in items if len(k) == i]
        return u + [term[0] if term else b""]

    def n(items, i):
        if not items:
            return b""
        node = c(items, i)
        enc = rlp_encode(node)
        if len(enc) < 32:
            return node
        h = keccak256(enc)
        _REGISTRY[h] = node
        return h

    if not items:
        return EMPTY_ROOT, None
    root = c(items, 0)
    return keccak256(rlp_encode(root)), root


def self_test():
    res = []

    def check(name, ok):
        res.append(ok)
        print(("PASS " if ok else "FAIL ") + name)

    check("keccak256('') = c5d24601…a470 (EIP-1186 empty codeHash)", EMPTY_CODE.hex() == "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470")
    check("keccak256(rlp('')) = 56e81f17…b421 (empty trie root)", EMPTY_ROOT.hex() == "56e81f171bcc55a6ff8345e692c0f86e5b48e01b996cadc001622fb5e363b421")
    check("hex-prefix round trip (odd/even, leaf/extension)",
          all(hp_decode(hp_encode(n, l)) == (n, l) for n in ([1, 2, 3], [1, 2], [], [15]) for l in (True, False)))
    # Known roots from go-ethereum trie/trie_test.go (TestInsert, TestDelete), commit 8b8bb43a7.
    kv1 = {b"doe": b"reindeer", b"dog": b"puppy", b"dogglesworth": b"cat"}
    r1, n1 = build_with_registry(kv1)
    check("geth TestInsert root 8aad789d…68d3", r1.hex() == "8aad789dff2f538bca5d8ea56e8abe10f4c7ba3a5dea95fea4cd6e7c3a1168d3")
    r2, n2 = build_with_registry({b"A": b"a" * 50})
    check("geth TestInsert case 2 root d23786fb…28ab", r2.hex() == "d23786fb4a010da3ce639d66d5e904a11dbc02746d1ce25029e53290cabf28ab")
    kv3 = {b"do": b"verb", b"horse": b"stallion", b"doge": b"coin", b"dog": b"puppy"}
    r3, n3 = build_with_registry(kv3)
    check("geth TestDelete root 5991bb8c…ac84 (value on a branch)", r3.hex() == "5991bb8c6514148a29db676a14ac506cd2cd5775ace63c30a4fe457715e9ac84")
    # Inclusion and absence on those tries.
    ok = all(verify_proof(r3, k, make_proof(n3, k)) == v for k, v in kv3.items())
    ok &= all(verify_proof(r1, k, make_proof(n1, k)) == v for k, v in kv1.items())
    check("inclusion proofs return the stored value (7 keys, embedded and hashed nodes)", ok)
    check("absence: 'dogs' (leaf with another path) → None", verify_proof(r1, b"dogs", make_proof(n1, b"dogs")) is None)
    check("absence: 'd' (stops inside an extension) → None", verify_proof(r3, b"d", make_proof(n3, b"d")) is None)
    check("absence: 'cat' (empty branch slot) → None", verify_proof(r3, b"cat", make_proof(n3, b"cat")) is None)
    # Larger trie of hashed keys, as the state trie uses.
    kv4 = {keccak256(i.to_bytes(2, "big")): rlp_encode(i.to_bytes(2, "big")) for i in range(300)}
    r4, n4 = build_with_registry(kv4)
    check("300 hashed keys: every inclusion proof verifies", all(verify_proof(r4, k, make_proof(n4, k)) == v for k, v in kv4.items()))
    # Rejections.
    p = make_proof(n4, next(iter(kv4)))

    def raises(f):
        try:
            f()
        except ProofError:
            return True
        return False

    check("reject: wrong root", raises(lambda: verify_proof(keccak256(b"x"), next(iter(kv4)), p)))
    check("reject: node removed from the proof", raises(lambda: verify_proof(r4, next(iter(kv4)), p[:-1])))
    check("reject: unrelated extra node", raises(lambda: verify_proof(r4, next(iter(kv4)), p + [rlp_encode([b"\x20", b"zz"])])))
    tampered = bytearray(p[-1]); tampered[-1] ^= 1
    check("reject: tampered leaf (hash no longer matches)", raises(lambda: verify_proof(r4, next(iter(kv4)), p[:-1] + [bytes(tampered)])))
    check("reject: non-canonical RLP", raises(lambda: rlp_decode(b"\x81\x05")))
    # A full eth_getProof result built from a toy state.
    addr = bytes.fromhex("7f0d15c7faae65896648c8273b6d7e43f58fa842")
    slot = (5).to_bytes(32, "big")
    sroot, snode = build_with_registry({keccak256(slot): rlp_encode(b"\x01")})
    acct = rlp_encode([b"\x02", b"\x0d\xe0\xb6\xb3\xa7\x64\x00\x00", sroot, EMPTY_CODE])
    state = {keccak256(addr): acct, keccak256(b"other" * 4): rlp_encode([b"", b"", EMPTY_ROOT, EMPTY_CODE])}
    sr, sn = build_with_registry(state)
    result = {"address": "0x" + addr.hex(), "nonce": "0x2", "balance": "0xde0b6b3a7640000",
              "storageHash": "0x" + sroot.hex(), "codeHash": "0x" + EMPTY_CODE.hex(),
              "accountProof": ["0x" + x.hex() for x in make_proof(sn, keccak256(addr))],
              "storageProof": [{"key": "0x5", "value": "0x1", "proof": ["0x" + x.hex() for x in make_proof(snode, keccak256(slot))]},
                               {"key": "0x6", "value": "0x0", "proof": ["0x" + x.hex() for x in make_proof(snode, keccak256((6).to_bytes(32, "big")))]}]}
    check("eth_getProof result: account and two slots (one absent) verify", all(o for o, _ in check_getproof(result, sr)))
    bad = dict(result, balance="0xde0b6b3a7640001")
    check("eth_getProof result: a wrong claimed balance is caught", not all(o for o, _ in check_getproof(bad, sr)))
    bad2 = dict(result, storageProof=[dict(result["storageProof"][0], value="0x2")])
    check("eth_getProof result: a wrong claimed slot value is caught", not all(o for o, _ in check_getproof(bad2, sr)))
    fails = res.count(False)
    print(f"-- {len(res) - fails}/{len(res)} PASS")
    return 0 if fails == 0 else 1


def main(argv):
    if argv[:1] == ["--self-test"]:
        return self_test()
    if len(argv) != 3 or argv[0] != "getproof":
        print(__doc__)
        return 2
    try:
        data = json.load(open(argv[1], encoding="utf-8"))
        res = data.get("result", data)
        root = _hx(argv[2])
        if len(root) != 32:
            raise ValueError("state root must be 32 bytes")
        lines = check_getproof(res, root)
    except (OSError, ValueError, KeyError) as e:
        print(f"bad arguments: {e}", file=sys.stderr)
        return 2
    except ProofError as e:
        print(f"INVALID proof: {e}")
        return 1
    for ok, msg in lines:
        print(("OK   " if ok else "FAIL ") + msg)
    bad = sum(not ok for ok, _ in lines)
    print(f"-- {'valid' if not bad else f'{bad} mismatch(es)'} against state root {argv[2]}")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
