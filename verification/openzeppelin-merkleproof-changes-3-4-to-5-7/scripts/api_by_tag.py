#!/usr/bin/env python3
"""MerkleProof.sol across OpenZeppelin Contracts releases, read from git history.

Reads `contracts/(utils/)cryptography/MerkleProof.sol` at each release tag with `git show`
(read-only; nothing is checked out, built or run from the repository), extracts the public API
and the safety-relevant features, prints one row per tag and checks the claims the article makes.

Usage: python3 -I scripts/api_by_tag.py <path to a full openzeppelin-contracts clone>
"""
import re
import subprocess
import sys

TAGS = ["v3.4.2", "v4.0.0", "v4.3.3", "v4.4.0", "v4.4.2", "v4.5.0", "v4.6.0", "v4.7.0", "v4.7.3",
        "v4.8.0", "v4.8.3", "v4.9.0", "v4.9.1", "v4.9.2", "v4.9.6", "v5.0.0", "v5.0.2", "v5.1.0",
        "v5.2.0", "v5.3.0", "v5.4.0", "v5.5.0", "v5.6.0", "v5.6.1", "v5.7.0"]
PATHS = ["contracts/utils/cryptography/MerkleProof.sol", "contracts/cryptography/MerkleProof.sol"]


def git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)


def read(repo, tag):
    for p in PATHS:
        r = git(repo, "show", f"{tag}:{p}")
        if r.returncode == 0:
            return p, r.stdout
    raise SystemExit(f"MerkleProof.sol not found at {tag}")


def features(src):
    flat = re.sub(r"\s+", " ", src)
    sigs = re.findall(r"function (\w+)\(([^)]*\)?[^)]*)\)", flat)
    public = [n for n, _ in sigs if not n.startswith("_")]
    hasher = sum(1 for n, a in sigs if "function(bytes32, bytes32)" in a)
    return {
        "pragma": re.search(r"pragma solidity ([^;]+);", src).group(1),
        "functions": len(public),
        "names": sorted(set(public)),
        "multiproof": "multiProofVerify" in public,
        "calldata": "verifyCalldata" in public,
        "hasher_variants": hasher,
        "hash": ("Hashes.commutativeKeccak256" if "Hashes.commutativeKeccak256" in src
                 else "assembly" if "_efficientHash" in src else "abi.encodePacked"),
        "warning64": "64 bytes long" in src,
        "caution": "admit multiproofs" in src,
        "emptyset_note": "_empty set_" in src,
        "proofpos_check": bool(re.search(r"proofPos (==|!=) proofLen|proofPos != proof\.length", src)),
        "errors": ("custom" if "MerkleProofInvalidMultiproof" in src
                   else "string" if "MerkleProof: invalid multiproof" in src else "-"),
        "len_check": ("+1 form" if re.search(r"!= (totalHashes|proofFlagsLen) \+ 1", src)
                      else "-1 form" if re.search(r"- 1 == totalHashes", src) else "-"),
    }


def main():
    repo = sys.argv[1]
    rows = {}
    print(f"{'tag':8} {'commit':10} {'date':10} {'pragma':16} fns multi cdata hasher {'hash':28} "
          "w64 caution empty pos errors len")
    for t in TAGS:
        path, src = read(repo, t)
        f = features(src)
        sha = git(repo, "rev-parse", "--short=8", f"{t}^{{commit}}").stdout.strip()
        date = git(repo, "log", "-1", "--format=%cs", t).stdout.strip()
        rows[t] = dict(f, path=path, sha=sha)
        print(f"{t:8} {sha:10} {date:10} {f['pragma']:16} {f['functions']:3} {str(f['multiproof'])[0]:5} "
              f"{str(f['calldata'])[0]:5} {f['hasher_variants']:6} {f['hash']:28} {str(f['warning64'])[0]:3} "
              f"{str(f['caution'])[0]:7} {str(f['emptyset_note'])[0]:5} {str(f['proofpos_check'])[0]:3} "
              f"{f['errors']:6} {f['len_check']}")

    ok = 0
    checks = []

    def check(name, cond):
        nonlocal ok
        checks.append((name, cond))
        ok += cond

    r = rows
    check("3.4.2: one function, verify, abi.encodePacked, old path",
          r["v3.4.2"]["names"] == ["verify"] and r["v3.4.2"]["hash"] == "abi.encodePacked"
          and r["v3.4.2"]["path"].startswith("contracts/cryptography/"))
    check("4.0.0: moved to utils/cryptography, still only verify",
          r["v4.0.0"]["path"].startswith("contracts/utils/") and r["v4.0.0"]["names"] == ["verify"])
    check("4.4.0: processProof added", "processProof" in r["v4.4.0"]["names"] and "processProof" not in r["v4.3.3"]["names"])
    check("4.5.0: hashing moves to assembly (_efficientHash)", r["v4.4.2"]["hash"] == "abi.encodePacked" and r["v4.5.0"]["hash"] == "assembly")
    check("4.6.0: 64-byte leaf WARNING appears", not r["v4.5.0"]["warning64"] and r["v4.6.0"]["warning64"])
    check("4.7.0: multiproof and calldata variants, 8 functions",
          r["v4.7.0"]["multiproof"] and r["v4.7.0"]["calldata"] and r["v4.7.0"]["functions"] == 8 and not r["v4.6.0"]["multiproof"])
    check("4.7.x has no multiproof CAUTION; 4.8.0 adds it", not r["v4.7.3"]["caution"] and r["v4.8.0"]["caution"])
    check("4.7.0-4.9.1: no proofPos check (GHSA-wprv-93r4-jj2p range)",
          all(not r[t]["proofpos_check"] for t in ["v4.7.0", "v4.7.3", "v4.8.0", "v4.8.3", "v4.9.0", "v4.9.1"]))
    check("4.9.2: proofPos check added, revert string", r["v4.9.2"]["proofpos_check"] and r["v4.9.2"]["errors"] == "string")
    check("5.0.0: custom error, +1 length form, pragma ^0.8.20",
          r["v5.0.0"]["errors"] == "custom" and r["v5.0.0"]["len_check"] == "+1 form" and r["v4.9.6"]["len_check"] == "-1 form"
          and r["v5.0.0"]["pragma"] == "^0.8.20")
    check("5.1.0: Hashes.commutativeKeccak256, 8 hasher variants, 16 functions, empty-set NOTE",
          r["v5.1.0"]["hash"] == "Hashes.commutativeKeccak256" and r["v5.1.0"]["hasher_variants"] == 8
          and r["v5.1.0"]["functions"] == 16 and r["v5.1.0"]["emptyset_note"] and not r["v5.0.2"]["emptyset_note"])
    same = [t for t in ["v5.2.0", "v5.3.0", "v5.4.0", "v5.5.0"] if git(repo, "diff", "--quiet", "v5.1.0", t, "--", rows[t]["path"]).returncode == 0]
    check("5.2.0-5.5.0: file identical to 5.1.0", len(same) == 4)
    check("5.7.0: file identical to 5.6.0",
          git(repo, "diff", "--quiet", "v5.6.0", "v5.7.0", "--", rows["v5.7.0"]["path"]).returncode == 0)
    def alloc_guarded(tag):
        src = read(repo, tag)[1]
        guard = src.find("if (proofFlagsLen > 0) {")
        alloc = src.find("new bytes32[](proofFlagsLen)")
        return 0 <= guard < alloc
    check("5.6.0: hashes array allocated only when proofFlagsLen > 0 (5.5.0 allocates first)",
          alloc_guarded("v5.6.0") and not alloc_guarded("v5.5.0"))
    check("5.6.1: file identical to 5.6.0",
          git(repo, "diff", "--quiet", "v5.6.0", "v5.6.1", "--", rows["v5.6.1"]["path"]).returncode == 0)
    src502, src510 = read(repo, "v5.0.2")[1], read(repo, "v5.1.0")[1]
    check("names: totalHashes and proofLen up to 5.0.2; 5.1.0 uses proofFlagsLen and proof.length",
          "totalHashes" in src502 and "proofLen" in src502 and "totalHashes" not in src510
          and "proofLen " not in src510 and "if (leavesLen + proof.length != proofFlagsLen + 1)" in src510)
    def header(tag):
        return read(repo, tag)[1].splitlines()[1]
    check("header line 2: absent up to 4.3.3, 'v4.4.x' in 4.4, 'last updated' from 4.5.0",
          all(header(t).strip() == "" for t in ["v3.4.2", "v4.0.0", "v4.3.3"])
          and "last updated" not in header("v4.4.2") and header("v4.4.0").startswith("// OpenZeppelin Contracts v4.4.0")
          and "last updated v4.5.0" in header("v4.5.0"))
    print()
    for name, cond in checks:
        print(("PASS " if cond else "FAIL ") + name)
    print(f"-- {ok}/{len(checks)} PASS")
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
