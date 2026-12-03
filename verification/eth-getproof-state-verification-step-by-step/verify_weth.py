#!/usr/bin/env python3
"""Worked example for the article "Reading Ethereum State Without Trusting the RPC: eth_getProof Step by Step".

Standard library only (Keccak-256 and RLP come from mpt.py, a copy of the ethereum-state-proofs script).
Run from this directory:  python3 -I verify_weth.py
Inputs (block 26,543,450): data/block-26543450.json and data/getproof-weth-26543450.json (PublicNode),
data/etherscan-block-26543450.json (Etherscan, the independent anchor).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mpt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))

# The trusted hash comes from a second provider (Etherscan API, proxy eth_getBlockByNumber), not from PublicNode.
_es = json.load(open(os.path.join(HERE, "data/etherscan-block-26543450.json")))
_es = _es.get("result", _es)
TRUSTED_HASH = _es["hash"]
WETH = "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"
PAIR = "0xB4e16d0168e52d35CaCD2c6185b44281Ec28C9Dc"  # Uniswap V2 USDC/WETH pair
results = []


def check(name, ok):
    results.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name)


def b(h):
    h = h[2:] if h.startswith("0x") else h
    return bytes.fromhex(h if len(h) % 2 == 0 else "0" + h)


def num(h):
    return mpt._strip(int(h, 16).to_bytes(32, "big"))


block = json.load(open(os.path.join(HERE, "data/block-26543450.json")))["result"]
reply = json.load(open(os.path.join(HERE, "data/getproof-weth-26543450.json")))["result"]

# Step 1. Header: rebuild the RLP list (Prague field order) and hash it.
fields = [b(block["parentHash"]), b(block["sha3Uncles"]), b(block["miner"]), b(block["stateRoot"]),
          b(block["transactionsRoot"]), b(block["receiptsRoot"]), b(block["logsBloom"]), num(block["difficulty"]),
          num(block["number"]), num(block["gasLimit"]), num(block["gasUsed"]), num(block["timestamp"]),
          b(block["extraData"]), b(block["mixHash"]), b(block["nonce"]), num(block["baseFeePerGas"]),
          b(block["withdrawalsRoot"]), num(block["blobGasUsed"]), num(block["excessBlobGas"]),
          b(block["parentBeaconBlockRoot"]), b(block["requestsHash"])]
header_rlp = mpt.rlp_encode(fields)
header_hash = "0x" + mpt.keccak256(header_rlp).hex()
print("header fields", len(fields), " RLP bytes", len(header_rlp))
print("keccak256(RLP(header))", header_hash)
check("header hash equals the trusted block hash", header_hash == TRUSTED_HASH)
check("both providers report the same state root", _es["stateRoot"] == block["stateRoot"])
state_root = fields[3]
print("stateRoot (header field 3)", "0x" + state_root.hex())

# Step 2. Account proof along keccak256(address).
addr = b(WETH)
akey = mpt.keccak256(addr)
print("account key keccak256(address)", "0x" + akey.hex())
nodes = [b(x) for x in reply["accountProof"]]
print("accountProof nodes", len(nodes), "sizes", [len(n) for n in nodes])
acct_rlp = mpt.verify_proof(state_root, akey, nodes)
nonce, balance, storage_root, code_hash = mpt.rlp_decode(acct_rlp)
print("account nonce", int.from_bytes(nonce, "big"), "balance (wei)", int.from_bytes(balance, "big"))
print("storageRoot", "0x" + storage_root.hex(), " codeHash", "0x" + code_hash.hex())
check("claimed nonce, balance, storageHash and codeHash match the proven account",
      int(reply["nonce"], 16) == int.from_bytes(nonce, "big")
      and int(reply["balance"], 16) == int.from_bytes(balance, "big")
      and b(reply["storageHash"]) == storage_root and b(reply["codeHash"]) == code_hash)

# Step 3. Storage proofs, from the proven storageRoot, along keccak256(slot as 32 bytes).
mslot = mpt.keccak256(bytes(12) + b(PAIR) + (3).to_bytes(32, "big"))  # balanceOf is slot 3 in WETH9
print("balanceOf[pair] slot keccak256(abi.encode(pair, 3))", "0x" + mslot.hex())
expected_keys = {2: (2).to_bytes(32, "big"), "map": mslot, 5: (5).to_bytes(32, "big")}
for sp, label in zip(reply["storageProof"], (2, "map", 5)):
    slot = expected_keys[label]
    check(f"storage key {label} is the slot the reply names", b(sp["key"]).rjust(32, b"\0") == slot)
    tkey = mpt.keccak256(slot)
    snodes = [b(x) for x in sp["proof"]]
    val = mpt.verify_proof(storage_root, tkey, snodes)
    v = 0 if val is None else int.from_bytes(mpt.rlp_decode(val), "big")
    print(f"slot {label}: trie key 0x{tkey.hex()[:16]}..., {len(snodes)} nodes, "
          f"{'ABSENT' if val is None else 'value'} {v}")
    check(f"slot {label}: proven value equals the claimed value {int(sp['value'], 16)}", v == int(sp["value"], 16))

# Step 4. What a wrong key or a wrong root gives.
try:
    wrong = mpt.verify_proof(storage_root, (2).to_bytes(32, "big"), [b(x) for x in reply["storageProof"][0]["proof"]])
    check("unhashed slot 2 used as the trie key does not prove 18", wrong is None or wrong != mpt.rlp_encode(b"\x12"))
except mpt.ProofError as e:
    check(f"unhashed slot 2 used as the trie key is rejected ({e})", True)
try:
    mpt.verify_proof(b(block["parentHash"]), akey, nodes)
    check("account proof against another root is rejected", False)
except mpt.ProofError as e:
    check(f"account proof against another root is rejected ({e})", True)

print(f"-- {sum(results)}/{len(results)} PASS")
sys.exit(0 if all(results) else 1)
