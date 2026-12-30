---
layout: post
title: "How the Quantum Resistant Ledger Signs - Its Wallet Code and Trail of Bits Audit"
date:   2026-12-04
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: blockchain cryptography post-quantum
tags: post-quantum blockchain qrl xmss ml-dsa hash-based digital-signature fips-204
description: "QRL's go-qrllib read from the code: stateful XMSS for v1, ML-DSA-87 wallets bound to a descriptor for QRL 2.0, and what the 15 Trail of Bits findings teach."
image: /assets/article/blockchain/post-quantum/2026-12-04-qrl-quantum-resistant-ledger-code-audit-mindmap.png
isMath: true
isMermaid: true
---

The [Quantum Resistant Ledger](https://www.theqrl.org/) (QRL) is a blockchain designed around post-quantum signatures from its first block. Its mainnet, running since June 2018, signs with XMSS, a stateful hash-based scheme; its successor, QRL 2.0 (called "Zond" in the code), is an EVM-compatible chain that signs with ML-DSA-87 from [FIPS 204](https://csrc.nist.gov/pubs/fips/204/final). Both generations share one Go library, [go-qrllib](https://github.com/theQRL/go-qrllib), which holds the key derivation, the address formats and the signing code of every QRL wallet.

This article reads that library at a pinned commit and the [Trail of Bits review of go-qrllib](https://github.com/trailofbits/publications/blob/42b4b8b58194568759c7e8416d18e86d82524472/reviews/2026-07-thequantumresistantledger-go-qrlliblibrarysecurityreview.pdf) published in July 2026. For QRL v1 it covers how an XMSS address encodes its parameters and why its one-time-key index must never repeat. For QRL 2.0 it covers how a wallet goes from a 48-byte seed to a 64-byte address, how the signing context binds every signature to the wallet type, and which algorithms the library carries without issuing them. The last part takes the audit's 15 findings, all resolved, and turns them into rules for anyone implementing a post-quantum signature wallet.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes the following mechanisms, which it uses without deriving them:

- **Winternitz one-time signatures (WOTS+).** A key is a set of hash chains; a signature reveals one position in each chain, chosen by the digits of the message digest plus a checksum. Signing two different digests with one key reveals enough chain positions to forge. The [Winternitz article]({{site.url_complet}}/2024/05/30/winternitz-signature-scheme/) covers the construction.
- **Merkle trees of one-time keys.** XMSS puts $$2^h$$ WOTS+ public keys at the leaves of a Merkle tree of height $$h$$ and publishes the root as the public key. A signature carries the leaf index, the WOTS+ signature and the authentication path to the root.
- **Stateful versus stateless hash-based signatures.** XMSS and LMS ([NIST SP 800-208](https://csrc.nist.gov/pubs/sp/800/208/final)) require the signer to remember which leaves are spent. SLH-DSA ([FIPS 205](https://csrc.nist.gov/pubs/fips/205/final), formerly SPHINCS+) picks the leaf pseudorandomly from a much larger structure and needs no state, at the cost of larger signatures.
- **ML-DSA signing modes and the context string.** FIPS 204 lets the signer mix 32 fresh random bytes into the per-signature nonce, the hedged mode, or use 32 zero bytes, the deterministic mode. Every signature is computed over a pre-string `0 || len(ctx) || ctx || M`, where `ctx` is an application-chosen context of at most 255 bytes, so a signature made under one context does not verify under another.
- **SHAKE-256.** The extendable-output function of [FIPS 202](https://csrc.nist.gov/pubs/fips/202/final): it returns as many output bytes as requested. QRL uses it to derive addresses and their checksums.
- **EIP-55 mixed-case checksums.** [EIP-55](https://eips.ethereum.org/EIPS/eip-55) encodes a checksum in the letter case of a hex address, so a typo is detected without changing the address bytes. QRL 2.0 reuses the idea with a different hash and length.
- **NIST security categories.** Category 5 is the strength of AES-256 against key search; ML-DSA-87 and SPHINCS+-256s target it.

## Two generations of keys

QRL has had two signature designs, and the library keeps both because the first one still holds funds:

| | QRL v1 (mainnet since 2018) | QRL 2.0 "Zond" |
|---|---|---|
| Signature scheme | XMSS (QRL's own variant, designed before RFC 8391), stateful | ML-DSA-87 (FIPS 204), stateless |
| Seed | 48 bytes | 48 bytes |
| Descriptor | 3 bytes packed in nibbles: scheme, hash function, address format, tree height; byte 2 reserved | 3 bytes: wallet type, two metadata bytes that must be zero |
| Address | 39 bytes: descriptor, SHA-256 of the key, 4-byte checksum | 64 bytes: SHAKE-256 of descriptor and public key |
| Public key / signature | 64 bytes / 2,180 + 32·h bytes | 2,592 bytes / 4,627 bytes |
| Library package | `legacywallet/xmss`, `crypto/xmss` | `wallet/ml_dsa_87`, `crypto/ml_dsa_87` |

The library's `SECURITY.md` describes the XMSS code as a "v1 → v2 migration vehicle": it exists so that v1 addresses stay parseable, verifiable and signable by their owners, and new issuance uses ML-DSA-87. The status of QRL 2.0 itself is a public testnet: QRL's roadmap places Testnet V2, which "brought ML-DSA-87 … to accounts and validators", in the first quarter of 2026, and the [QRL 2.0 page](https://www.theqrl.org/2/) states, as read on 4 December 2026, that no mainnet date has been set.

### Which scheme QRL 2.0 signs with

QRL's public statements and the library's history do not tell the same story at first sight, so here they are in order:

- **1 July 2025.** QRL's note [Embracing SPHINCS+](https://www.theqrl.org/blog/embracing-sphincs-a-strategic-shift-for-qrl-project-zond/) announced that Zond would move "from XMSS to SLH-DSA/SPHINCS+ (FIPS 205)", giving the cost of managing one-time-key state as the reason. The note does not mention ML-DSA.
- **First quarter of 2026.** According to the [QRL roadmap](https://www.theqrl.org/roadmap/), Testnet V2 brought ML-DSA-87 to accounts and validators.
- **31 March 2026, the audited commit.** The QRL 2.0 wallet layer had two wallet types, ML-DSA-87 and SPHINCS+-256s, and the library still carried Dilithium, the predecessor of ML-DSA, as a primitive.
- **April to June 2026.** In response to the audit, SPHINCS+ became invalid in the wallet layer (TOB-QRLLIB-4); Dilithium was removed on 10 June 2026.
- **Analysed commit, 3 December 2026.** ML-DSA-87 is the only wallet type that can be issued or verified. The SPHINCS+ type is kept as "a forward placeholder for QRL's eventual adoption of the SLH-DSA family (FIPS 205)".

So QRL 2.0 accounts sign with ML-DSA-87 today, and SLH-DSA is a planned second family whose parameter set is not chosen. Whether it will replace ML-DSA-87 or sit beside it as another account type is not stated in these sources (see Gaps).

*Implementation:* `wallet/common/wallettype/type.go` lines 51-65; commit `1ae1760` (Dilithium removed).

### The library and its audit

Trail of Bits reviewed the library at commit `2289c72` (v0.3.0, 31 March 2026) from 13 to 22 April 2026. The fixes landed between 21 April and 20 May 2026, and the fix review is dated 22 June 2026. In the sections below, "audit fix" means a change made in answer to a finding, and "after the audit" means a change made later that no third party has reviewed; the Timeline in the annex lists every date in order.

The diagram shows the packages: the wallets on the left call the primitives on the right, and each label says whether the code was a focus of the audit, in the audited tree without being a focus, added after it, or reserved.

```mermaid
flowchart LR
    subgraph WAL["Wallet layer"]
        LW["legacywallet/xmss<br/>QRL v1, audit focus"]
        CW["wallet/common<br/>descriptor, address, context<br/>audit focus"]
        MW["wallet/ml_dsa_87<br/>QRL 2.0, audit focus"]
        SW["wallet/sphincsplus_256s<br/>reserved, not valid<br/>audited tree, not a focus"]
    end
    subgraph PRI["Primitives"]
        XP["crypto/xmss<br/>audit focus"]
        MP["crypto/ml_dsa_87<br/>audit focus"]
        SP["crypto/sphincsplus_256s<br/>SPHINCS+ submission<br/>audited tree, not a focus"]
        FP["crypto/falcon1024<br/>after the audit"]
        KP["crypto/mlkem1024<br/>after the audit"]
    end
    LW --> XP
    MW --> CW
    MW --> MP
    SW --> CW
    SW --> SP
```

Falcon-1024 and ML-KEM-1024 have no wallet above them.

## QRL v1: XMSS with a descriptor

### The 39-byte address and the descriptor bits

A v1 address is a fixed layout of 39 bytes. The first three are a descriptor that packs the XMSS parameters into nibbles, so that the address alone tells a verifier which hash function and tree height produced the key:

```text
byte 0      high nibble: signature type   (XMSS = 0)
            low nibble:  hash function    (SHA2_256 = 0, SHAKE_128 = 1, SHAKE_256 = 2)
byte 1      high nibble: address format   (SHA256_2X = 0, the only format the library accepts)
            low nibble:  tree height / 2
byte 2      reserved
bytes 3-34  SHA-256(extended public key)  (extended PK = descriptor || 64-byte XMSS PK, 67 bytes)
bytes 35-38 last 4 bytes of SHA-256(bytes 0-34), the checksum
```

The 64-byte XMSS public key is the Merkle root followed by the public seed. Storing the height halved in a 4-bit field caps it at 30, which matches the library's `MaxHeight = 30`; the code comment gives a second reason, that the tree-building loop counts leaves in a `uint32`. Signing uses the BDS algorithm, which computes each signature's authentication path incrementally instead of rebuilding the tree. BDS needs a height greater than its parameter $$k = 2$$, and heights are even, so the smallest usable height is 4 and the usable heights are 4, 6, … 30.

One exported helper does not follow this layout: `HashFunctionFromDescriptorByte` in `crypto/xmss` reads the hash function from the high nibble of a byte, where the v1 descriptor keeps the signature type. The library itself never calls it (see Gaps).

*Implementation:* `legacywallet/xmss/address.go` lines 14-58, `legacywallet/xmss/descriptor.go` lines 66 and 120, `crypto/xmss/const.go` line 12.

### How many signatures a tree gives

The implementation fixes the WOTS+ parameters at $$n = 32$$ bytes and $$w = 16$$, which gives 67 hash chains per one-time key. A signature therefore holds a 4-byte index, a 32-byte randomiser, 67 chain values of 32 bytes and an authentication path of $$h$$ nodes:

| Tree height h | One-time keys (2^h) | Signature size (2,180 + 32·h bytes) |
|---|---|---|
| 10 | 1,024 | 2,500 |
| 16 | 65,536 | 2,692 |
| 20 | 1,048,576 | 2,820 |
| 30 | 1,073,741,824 | 3,140 |

The height is the account's signature budget. Once every leaf is spent the address can no longer sign, and the owner must have moved the funds before that point.

*Implementation:* `crypto/xmss/params.go` lines 47-80, `crypto/xmss/xmss_fast.go` line 838, `crypto/xmss/height.go` lines 55-72.

### The index, and why it must never repeat

Each XMSS signature consumes one leaf, and the secret key records the next unused leaf in its first four bytes. If two different messages are ever signed under the same leaf, an observer holds two WOTS+ signatures from one one-time key. For each of the 67 chains, the lower of the two revealed positions lets the observer compute every later position by hashing forward, so any message whose digest digits and checksum digits all sit at or above those lower positions can be signed by the observer.

The library's own warning states the consequence more strongly: "Reusing an index allows an attacker to forge signatures for ANY message." The two statements fit once the attacker may vary the message: someone who can try many messages, for example many versions of a transaction, can keep hashing until one digest lands at or above the revealed positions, so any reuse is treated as a total break (inferred from the mechanism, not stated by the library).

The rule is simple to state and hard to keep in a real system, because the index lives in software state that can be copied, rolled back or raced. The package documentation lists five requirements:

1. never sign with the same index twice;
2. persist the updated index to durable storage after signing and before using any signature;
3. never sign concurrently from the same XMSS instance;
4. never restore from a backup without ensuring index continuity;
5. plan key rotation before the $$2^h$$ signatures run out.

The diagram below shows where a crash or a restore breaks the second rule. The solid path is the safe order; the dashed arrows are the failures that lead to a reused leaf.

```mermaid
flowchart TD
    LOAD["Load key, index i"] --> SIGN["Sign message with leaf i"]
    SIGN --> PERSIST["Persist index i+1 to durable storage"]
    PERSIST --> SEND["Broadcast the signature"]
    SIGN -.->|"broadcast first"| SEND
    SEND -.->|"crash before persist"| REUSE["Restart reads index i again"]
    BACKUP["Restore an old backup"] -.->|"index rolls back"| REUSE
    TWIN["Second signer on a copy of the key"] -.->|"same index in parallel"| REUSE
    REUSE --> FORGE["Two signatures under leaf i:<br/>forgery possible"]
```

QRL's note of 1 July 2025 says the project reduced this risk on v1 with "a bitfield and functions to automate slave trees" for tracking spent one-time keys. The note does not define either mechanism, and neither is part of this library (see Gaps). The library only exposes the index, and persisting it is the caller's job. The audit's finding TOB-QRLLIB-8 (below) was that one wrapper did not tell its callers so.

*Implementation:* `crypto/xmss/doc.go` lines 12-26, `crypto/xmss/xmss.go` lines 258-260 for `GetIndex` and line 269 for `Sign`, `crypto/xmss/const.go` lines 3-9.

### A pre-standard XMSS

QRL published its XMSS design in its October 2016 whitepaper, before [RFC 8391](https://datatracker.ietf.org/doc/html/rfc8391) appeared in May 2018; the v1 mainnet launched a month after the RFC, on 26 June 2018. The library is not a general RFC implementation. Three differences matter to anyone verifying v1 signatures with other code:

- **Seed handling.** The 48-byte QRL seed is expanded with SHAKE-256 into the 96 bytes (secret seed, PRF key, public seed) that the RFC reference takes directly.
- **Key identification.** The public key is prefixed with the 3-byte QRL descriptor instead of the 4-byte RFC 8391 OID.
- **`expand_seed`.** The WOTS+ secret-key derivation follows the original RFC 8391 construction, not the refinement of NIST SP 800-208 (October 2020), which adjusted `expand_seed` to take additional inputs. `SECURITY.md` explains that adopting the refinement would change the key derived from every existing v1 seed.

For XMSS-SHA2_10_256, signatures verify in both directions against the RFC reference implementation, pinned to its last commit on the original construction, and a CI job checks it.

The README and the package documentation claim the same for XMSS-SHAKE_256_10_256, but no CI job tests that set (see Gaps). The third hash option, `SHAKE_128`, is a QRL extension that SP 800-208 does not define. SHAKE128 offers at most 128 bits of security whatever its output length (FIPS 202), and the library and the audit put it at about 64 bits against a Grover-style search, against about 128 bits for the two 256-bit options. The library keeps it only because v1 addresses were minted with it.

*Implementation:* `SECURITY.md` ("Parameter-set provenance", "Standards alignment"), `crypto/xmss/hashfunction.go` lines 16-43.

## QRL 2.0: ML-DSA-87 wallets

### From seed to address

A QRL 2.0 wallet starts from 48 random bytes and derives everything else from them and from a 3-byte descriptor. The descriptor's first byte is the wallet type (`SPHINCSPLUS_256S = 0`, `ML_DSA_87 = 1`) and the two metadata bytes must be zero, so there is exactly one valid ML-DSA-87 descriptor: `01 00 00`.

The flowchart reads left to right: the seed and the phrase the user backs up come first, the address the chain sees comes last.

```mermaid
flowchart LR
    SEED["Seed<br/>48 random bytes"] --> EXT["Extended seed<br/>descriptor 01 00 00 + seed<br/>51 bytes"]
    EXT --> MN["Mnemonic<br/>34 words of 12 bits"]
    SEED --> XI["ML-DSA seed<br/>SHA-256(seed), 32 bytes"]
    XI --> KG["ML-DSA-87 KeyGen"]
    KG --> PK["Public key<br/>2,592 bytes"]
    PK --> ADDR["Address<br/>SHAKE-256(descriptor + pk)<br/>first 64 bytes"]
    ADDR --> STR["Text form<br/>Q + 128 hex, mixed-case checksum"]
```

Two derivation choices are specific to QRL:

- **The ML-DSA seed is SHA-256 of the wallet seed.** FIPS 204 key generation takes a 32-byte seed ξ; QRL keeps a 48-byte wallet seed (the same size as v1) and hashes it down. The 256-bit result matches the Category 5 target of ML-DSA-87.
- **The address hashes the descriptor with the key.** The same public key under a different descriptor would give a different address; the audit finding about that link, TOB-QRLLIB-3, is described with the audit below. At 64 bytes the address is longer than needed: `SECURITY.md` says an earlier 48-byte (384-bit) size already met the Category 5 target, and calls the extra length headroom.

The library offers two address functions. `GetAddress` checks that the descriptor is valid and that the public key has the length its type requires; `UnsafeGetAddress` skips both checks for wallet code that has already validated its inputs, and its comment says it is unsafe for untrusted input.

*Implementation:* `wallet/common/const.go`, `wallet/common/seed.go` line 28 (`HashSHA256`), `wallet/ml_dsa_87/wallet.go` line 55, `wallet/common/address.go` lines 25-59, `wallet/common/descriptor/descriptor.go` line 66.

### The 34-word mnemonic

The backup phrase encodes the 51-byte extended seed, descriptor included, in 12-bit groups. Each group indexes a list of 4,096 ($$2^{12}$$) words, so 408 bits give exactly 34 words. The phrase is QRL's own format, not [BIP-39](https://github.com/bitcoin/bips/blob/master/bip-0039.mediawiki): the word list differs and there is no checksum word. Because the descriptor is inside the phrase, the first two words record the wallet type, and a phrase whose descriptor bytes are not `01 00 00` is refused when the wallet is restored.

A wrong word elsewhere is not detected by the encoding and yields a different, valid seed, since decoding only looks each word up in the list (inferred from the code, not stated in the documentation).

*Implementation:* `wallet/misc/helper.go` lines 22-90, `BinToMnemonic` and `MnemonicToBin`; `qrl/wordlist.go`, 4,096 entries; `wallet/common/extendedseed.go`; the 34-word test vectors in `wallet/ml_dsa_87/wallet_test.go` lines 33 and 43, which both begin with the words for `01 00 00`.

### The address string and its checksum

The text form is `Q` followed by the 128 lowercase hex characters of the address, 129 characters in all. `ToChecksumAddress` then sets the case of each letter as EIP-55 does, with two differences:

- **Hash.** SHAKE-256 read to 64 bytes, so that there is one nibble per hex character, instead of Keccak-256.
- **Input.** The 128-character lowercase hex body without the `Q`, instead of 40 characters.

A letter is uppercased when its nibble is 8 or more.

Two validators exist, and the difference matters for user input:

- **`IsValidAddress`** accepts all-lowercase, all-uppercase, or correctly checksummed mixed case.
- **`IsValidChecksumAddress`** accepts only the exact checksummed form.

Neither trims whitespace, and both require an uppercase `Q`. The checksum is a typo detector with limits. Digits have no letter case, so a typo that replaces one digit with another is not detected, and `SECURITY.md` notes that a display path controlled by an attacker can show any valid address.

*Implementation:* `wallet/common/address.go` lines 99-186.

### The signing context binds the descriptor

Every QRL 2.0 wallet signature uses the same 8-byte FIPS 204 context:

```go
// wallet/common/context.go, lines 11-40 (go-qrllib 98be945)
const SigningContextVersion byte = 0x01
var SigningContextPrefix = [...]byte{'Z', 'O', 'N', 'D'}

func SigningContext(d descriptor.Descriptor) []byte {
	ctx := make([]byte, 0, SigningContextSize)
	ctx = append(ctx, SigningContextPrefix[:]...)
	ctx = append(ctx, SigningContextVersion)
	ctx = append(ctx, d[:]...)
	return ctx
}
```

The context enters the signed pre-string, so a signature verifies only under the descriptor it was made with. The wallet's `Verify` takes the descriptor as an argument and rebuilds the context from it; a signature produced for one wallet type, or for a future descriptor layout, does not verify as another. The version byte allows a later change of layout, and the code comment states that changing it is a hard break of the signature wire format that must coincide with a consensus change.

In the diagram the signer and the verifier each build the context from a descriptor; the signature verifies only if both used the same one.

```mermaid
flowchart LR
    subgraph SG["Signer"]
        D1["Wallet descriptor<br/>01 00 00"] --> C1["Context<br/>ZOND + 0x01 + descriptor"]
        C1 --> S1["ML-DSA-87 Sign<br/>pre-string 0, len, ctx, message<br/>hedged"]
    end
    subgraph VG["Verifier"]
        D2["Claimed descriptor<br/>the one the address commits to"] --> C2["Context rebuilt<br/>ZOND + 0x01 + descriptor"]
        C2 --> V2["ML-DSA-87 Verify<br/>with the parsed public key"]
    end
    S1 -->|"signature"| V2
```

This layout is an audit fix: before 22 April 2026 the context was the constant `ZOND`. The finding behind the change, TOB-QRLLIB-3, is described with the audit below.

*Implementation:* `wallet/common/context.go` line 34, `wallet/ml_dsa_87/wallet.go` lines 277-357, `crypto/ml_dsa_87/sign.go` lines 342-351; commit `7497482`.

### Hedged signing by default

`Wallet.Sign` draws 32 bytes from `crypto/rand` for each signature, the hedged mode of FIPS 204, so two signatures of the same message differ. The audit's reason for this default is that fresh randomness makes side-channel and fault-injection attacks on the signer harder, at no interoperability cost.

`SignDeterministic` uses 32 zero bytes and is kept for cases where identical output is itself a requirement: reproducible test vectors, or what the library calls RANDAO-style verifiable beacon contributions, where each validator must produce the same signature for the same input. Both forms verify with the same key and context. Until 19 May 2026 the library could only sign deterministically: the hedged path existed but was marked dead code, and the `crypto.Signer` adapter discarded the caller's random source (TOB-QRLLIB-6).

*Implementation:* `crypto/ml_dsa_87/ml_dsa_87.go` lines 313 and 348, `crypto/ml_dsa_87/sign.go` line 326; commit `6c61398`.

### Rejecting weak public keys

FIPS 204 verification has no key-validity step, and some public keys accept signatures that anyone can compute. Three parts of ML-DSA explain why:

- **The public key** is a seed for the matrix A plus `t1`, the high bits of a vector `t = A·s1 + s2` built from the secret vectors: 2,048 coefficients of 10 bits each, with values from 0 to 1,023.
- **A signature** holds a challenge hash, a response vector `z` and up to 75 hints, each a one-step correction of a high-bits value.
- **Verification** recomputes a value `w1'` from the response, the challenge and `t1`, applies the hints, and accepts if hashing the message with `w1'` gives back the challenge hash.

If a forger sets `z` to zero, the recomputed value depends only on the challenge multiplied by `t1`. When every coefficient of `t1` is small (all zero, for example), that product stays close enough to zero that the hints can bring every high-bits value to zero, whatever the challenge. The forger then hashes the message with an all-zero `w1'` to obtain the challenge hash, and that signature, with `z` equal to zero, verifies for any message. The code comment gives two more weak shapes, coefficients near 1,023 and near 512; the annex gives the exact rule.

The test vectors of the C2SP Wycheproof project require a conformant verifier to accept such keys, so go-qrllib leaves the verification algorithm as the standard defines it and validates keys separately. Outside the package a `PublicKey` can be obtained only from `ParsePublicKey` or from `MLDSA87.PublicKey`, the key of a generated or restored key pair, and both run the check; the exported `Verify` refuses any key that did not come from them. The wallet's `Verify` runs the same check on every call.

The rule counts "large" coefficients of `t1`, those whose value lies from 96 to 415 or from 608 to 927, and rejects a key with fewer than 76 of them. A large coefficient pushes the recomputed value too far for a hint to correct, and 76 is one more than the 75 hints a signature may carry.

The two ranges cover 640 of the 1,024 possible values, so an honest key, whose coefficients are close to uniform, has about 2,048 × 640 / 1,024 = 1,280 large coefficients; the code comment puts the chance that one falls below 76 at less than $$2^{-800}$$. The wallet's own key generation runs the same check.

The check was added on 16 September 2026, after the audit. The library states that QRL's Rust library and its two JavaScript libraries apply the same rule against a shared vector file.

Honest key generation never produces a weak key, so the risk is a public key that did not come from it: a key supplied by another party, or produced by faulty or malicious wallet software.

Because a chain address commits to a public key, the check changes what happens to funds sent to an address derived from a weak key. Before 16 September 2026 the library accepted such a key, so anyone who knew it could sign for the address. Since then every verify path rejects it, so no one can sign for the address, the owner included, and the funds are frozen, provided the node applies the same rule. This consequence is inferred from the code and not stated by the library; the node is listed in Gaps.

*Implementation:* `crypto/ml_dsa_87/validate.go` lines 9-94, `crypto/ml_dsa_87/publickey.go` lines 32-33, 41 and 61, `crypto/ml_dsa_87/ml_dsa_87.go` lines 405-410; commit `07ed562`. The other libraries are named in `validate.go` lines 60-62: `rust-qrllib`, `qrypto.js` and `wallet.js`.

## Algorithms the library carries but does not issue

### SPHINCS+: a reserved wallet type

go-qrllib contains a SPHINCS+ implementation, the pre-FIPS SPHINCS+ submission in its `SHAKE-256s-robust` variant (64-byte public key, 29,792-byte signature), and a wallet package for it. It is not SLH-DSA: FIPS 205 standardises only the "simple" instantiation, so this robust variant is not one of its twelve parameter sets, and QRL has not chosen one of them. The wallet type value 0 therefore stays defined, but `IsValid`, `IsIssuable` and `IsVerifiable` all return false for it, so the common wallet layer neither creates nor verifies SPHINCS+ wallets.

This gate is also an audit fix (TOB-QRLLIB-4). It contrasts with QRL's note of 1 July 2025, which announced the move to SLH-DSA/SPHINCS+ (see "Which scheme QRL 2.0 signs with" above). At the analysed commit, the path that announcement describes is closed until a parameter set is chosen, and the comment on `IsVerifiable` states that no signatures exist under that type on QRL networks.

*Implementation:* `wallet/common/wallettype/type.go` lines 39-84, `wallet/common/descriptor/descriptor.go` lines 49-90.

### Falcon-1024 and ML-KEM-1024: added after the audit

Two primitives arrived after the audited commit (31 March 2026) and have no external review:

- **ML-KEM-1024** (FIPS 203), added on 4 June 2026, is a key-encapsulation primitive described as a restructured port of Go's standard-library `crypto/mlkem`, checked against it bit for bit and against NIST ACVP vectors. It is not part of the wallet or address layer.
- **Falcon-1024**, added on 9 July 2026, is the round-3 submission (specification v1.2), bit-exact with the reference. FIPS 206 (FN-DSA) is still a draft and will differ, so its key, signature and hash formats may change. Signing uses native floating point and, like the reference, is not constant-time. The package adds checks the reference lacks: a weak-key rule, a check that an imported private key solves the NTRU equation, and a single accepted signature encoding. The zero-padded form that PQClean and liboqs accept is refused.

No QRL wallet type uses either of them today. A project that imports them gets code whose design is documented in `SECURITY.md` but which no third party has reviewed.

*Implementation:* `crypto/mlkem1024/`, `crypto/falcon1024/`, `SECURITY.md` ("ML-KEM-1024", "Falcon-1024"); commits `6029df9` and `6b6fe27`.

## The Trail of Bits review

### Scope and result

Three Trail of Bits consultants reviewed go-qrllib from 13 to 22 April 2026, three engineer-weeks in total, at commit `2289c72` (tagged v0.3.0, 31 March 2026). The target was the whole repository at that commit, and the review focused on ML-DSA-87, XMSS, the wallet and the legacy wallet; the use of the library by other codebases was out of scope. Besides manual review against FIPS 204, RFC 8391 and SP 800-208, the team used:

- structured, mutation-based and metamorphic fuzzers, and mutation testing of the test suites;
- the NIST ACVP and Wycheproof ML-DSA test vectors;
- equivalence tests against the C reference implementation;
- inspection of the generated assembly for secret-dependent branches;
- a purpose-built checker for C-to-Go operator-precedence differences.

The report lists 15 findings: one High, four Low and ten Informational. The fix review of 22 June 2026 marks all 15 "Resolved", and every fix commit it names is an ancestor of the commit analysed here.

| ID | Area | Finding (shortened) | Severity | Fix |
|---|---|---|---|---|
| TOB-QRLLIB-1 | XMSS | XMSS implementation is not fully compliant with RFC 8391 | Low | unsupported parameter tuples rejected |
| TOB-QRLLIB-2 | XMSS | `InitializeTree` accepts typed heights above `MaxHeight` | Low | height validated |
| TOB-QRLLIB-3 | Wallet | Modern wallet signatures do not bind descriptor metadata | Informational | metadata must be zero; descriptor in the context |
| TOB-QRLLIB-4 | Wallet | Wallet allows SPHINCS+ as valid signature scheme | Informational | SPHINCS+ invalid in the wallet |
| TOB-QRLLIB-5 | XMSS | `prf` hardcodes input length | Informational | input typed as a 32-byte array |
| TOB-QRLLIB-6 | ML-DSA | ML-DSA implementation uses deterministic signing | Informational | hedged by default |
| TOB-QRLLIB-7 | XMSS | `SHAKE_128` is a non-compliant FIPS parameter with reduced quantum security | Informational | documented as legacy only |
| TOB-QRLLIB-8 | Legacy wallet | Exported `XMSSWallet` API drops security-critical documentation | Informational | warning added to the wrapper |
| TOB-QRLLIB-9 | ML-DSA | C-to-Go translation can change semantics through operator precedence | Informational | explicit parentheses |
| TOB-QRLLIB-10 | ML-DSA | ML-DSA secret-memory cleanup is inconsistent | Informational | deferred zeroisation |
| TOB-QRLLIB-11 | ML-DSA | ML-DSA `Open` and `Verify` panic on a nil public key | Low | nil checks |
| TOB-QRLLIB-12 | ML-DSA | ML-DSA `Seal` naming implies confidentiality | Informational | renamed `SignAttached` |
| TOB-QRLLIB-13 | XMSS | Invalid XMSS hash function values produce degenerate interchangeable keys and signatures | High | enum validated, default case, zero-root check |
| TOB-QRLLIB-14 | ML-DSA | ML-DSA `Open` collapses distinct failure modes into a nil result | Informational | `Open` returns an error |
| TOB-QRLLIB-15 | CI | Unpinned external GitHub CI/CD action versions | Low | actions pinned by SHA, zizmor in CI |

The report's overall assessment is that the primitives "strongly follow the respective specifications" and that the issues "primarily affect the robustness of the exported cryptographic API rather than the correctness of the underlying primitives". Its main recommendation follows from that: validate every precondition at the exported API surface so that bad input yields an error rather than a panic or a silently weakened output.

### TOB-QRLLIB-13: degenerate XMSS keys

The High finding is a missing default case. The function that dispatches XMSS hashing switched on the hash-function enum with one case per supported value and nothing for any other value. A caller who built an out-of-range value with a raw cast, `xmss.HashFunction(99)` for example, reached key generation through either public constructor; no case matched, the output buffers stayed at zero, and the Merkle root came out as zero bytes. Keys generated from different seeds then had the same root, and their signatures verified under each other's public keys.

```mermaid
flowchart TD
    E["Raw-cast HashFunction(99)"] --> IT["InitializeTree / NewWalletFromSeed<br/>no enum check (before fix)"]
    IT --> CH["coreHash switch<br/>no case matches, no default"]
    CH --> Z["Output buffers stay zero"]
    Z --> R["Merkle root = zero bytes"]
    R --> X["Keys from different seeds share a root:<br/>signatures cross-verify"]
```

The report rates its difficulty High, a separate axis from severity: on Trail of Bits' scale it means exploitation needs privileged access, complex knowledge or another weakness. Here the application has to pass on an unsupported value, for example from configuration. The v1 descriptor parser already validated the hash nibble, so addresses read from the chain did not take this path.

The fix closes it three times. First, every public entry point checks `hashFunction.IsValid()`: the two constructors the audit named and, at the analysed commit, also the expanded-seed and fast key-generation constructors and `Verify`. Second, the switch gained a `default` that panics. Third, `InitializeTree` rejects any key whose root is all zero. The panic does not contradict the report's advice to return errors: with every entry point validating, no supported call reaches it, and the code comment calls it a tripwire that only a future edit removing a check could trigger.

```go
// crypto/xmss/hash.go, lines 54-73 (go-qrllib 98be945), comment shortened
switch hashFunction {
case SHAKE_128:
	misc.SHAKE128(out, buf)
case SHAKE_256:
	misc.SHAKE256(out, buf)
case SHA2_256:
	misc.SHA256(out, buf)
default:
	// tripwire only: every public XMSS constructor validates HashFunction.IsValid()
	panic("xmss: coreHash dispatched on invalid HashFunction; upstream validation was bypassed")
}
```

*Implementation:* `crypto/xmss/xmss.go` lines 40-120, `legacywallet/xmss/wallet.go` line 38; commits `fa42a77` and `7fada1c`.

### Descriptor binding and the SPHINCS+ gate

TOB-QRLLIB-3 and TOB-QRLLIB-4 concern the identity of a QRL 2.0 account rather than the primitives. Address derivation hashed all three descriptor bytes, but wallet verification only checked the type byte. One key pair could therefore produce up to 65,536 addresses, one per value of the two metadata bytes, and a signature valid for one of them was valid for all. The diagram compares the two states; dashed arrows mean "verifies for".

```mermaid
flowchart LR
    subgraph BEFORE["Before the fix"]
        PK1["One public key"] --> A1["Descriptor 01 00 00<br/>address 1"]
        PK1 --> A2["Descriptor 01 00 01<br/>address 2"]
        PK1 --> A3["Up to 65,536 descriptors<br/>and addresses"]
        SIG1["One signature<br/>context ZOND"] -.-> A1
        SIG1 -.-> A2
        SIG1 -.-> A3
    end
    subgraph AFTER["After the fix"]
        PK2["One public key"] --> A4["Descriptor 01 00 00 only<br/>one address"]
        SIG2["One signature<br/>context ZOND + 0x01 + 01 00 00"] -.-> A4
    end
```

The report notes that QRL's execution layer includes the descriptor in the transaction hash, which prevents signature reuse across addresses on chain, but that this protection lived outside the library and was not documented. The fix made both sides strict: metadata must be zero, and the full descriptor goes into the signing context.

TOB-QRLLIB-4 observed that the descriptor validator still accepted the SPHINCS+ type, although that wallet type was no longer meant to be supported. Validation now accepts only ML-DSA-87.

### Robustness findings in both primitives

The remaining findings are about how the library behaves when called in ways its own wallets never call it:

- **Silent malformed keys.** The XMSS key generator advertised parametric RFC 8391 support but hard-coded the $$n = 32$$ layout, so other parameter sets produced keys that could not sign, or panicked when $$n \lt 32$$ (TOB-QRLLIB-1). A height above 30 created with a raw cast to the `Height` type, bypassing its validating constructor, passed `InitializeTree` and produced a zero root through an overflow of `1 << h` (TOB-QRLLIB-2). Both now return errors.
- **Panics and lost errors.** TOB-QRLLIB-11: `Open` and `Verify` dereferenced a nil public key, a denial of service for a service that forwards untrusted keys. TOB-QRLLIB-14: `Open` returned `nil` for every kind of failure. TOB-QRLLIB-5: `prf` read 32 bytes from a slice of any length.
- **Porting hazards.** In `polyChkNorm`, `t & 2 * a` groups as `t & (2 * a)` in C and as `(t & 2) * a` in Go; the result was correct only because `t` was restricted to 0 or −1 (TOB-QRLLIB-9). For t equal to 0 both groupings give 0, and for t equal to −1, whose bits are all set, both give twice a. Secret intermediates of key generation were not wiped (TOB-QRLLIB-10). A function named `Seal` suggested encryption for what is an attached signature (TOB-QRLLIB-12).
- **Documentation and supply chain.** TOB-QRLLIB-8: the legacy wallet's `Sign` wrapper did not repeat the XMSS state warning. TOB-QRLLIB-7: `SHAKE_128` was not flagged as non-standard. TOB-QRLLIB-15: CI used third-party actions pinned by tag.

## Lessons for implementers of post-quantum signatures

The QRL code and its review give a set of rules that apply to any wallet or library built on hash-based or lattice signatures:

- **Validate every algorithm parameter at the public boundary, and make the dispatcher fail closed.** TOB-QRLLIB-13 shows that a `switch` without a `default` turns an invalid enum into a valid-looking key. A cheap output check (a non-zero root) catches regressions that validation misses.
- **Put everything that defines an account into the signed context.** An address that hashes a descriptor must be matched by a signature that commits to the same descriptor, and the descriptor should have one canonical encoding per key; otherwise one key spawns many interchangeable identities (TOB-QRLLIB-3).
- **Version the context.** A version byte inside the context lets a later layout change be a deliberate fork rather than an accidental collision.
- **Sign hedged by default.** FIPS 204 allows deterministic signing, but fresh randomness reduces exposure to fault injection and side channels at no interoperability cost; keep deterministic signing as an explicit opt-in (TOB-QRLLIB-6).
- **Validate public keys even when the standard does not.** A standard-conformant ML-DSA verifier accepts trivial forgeries under weak keys; check keys where they enter the system and keep the primitive conformant.
- **Treat stateful keys as a storage problem.** Persist the next index before releasing a signature, never sign from two copies, and repeat the warning on every wrapper, since callers read the API they call, not the package below it (TOB-QRLLIB-8).
- **Do not ship reserved algorithms as valid.** A wallet type whose standard parameter set is not chosen should be neither issuable nor verifiable (TOB-QRLLIB-4).
- **Check ports from C mechanically.** Operator precedence and memory cleanup do not translate one to one into Go (TOB-QRLLIB-9, TOB-QRLLIB-10).
- **Know what is audited.** In go-qrllib the wallet primitives are reviewed and two newer primitives are not; an audit covers a commit, not a package name.

## Conclusion

go-qrllib holds both of QRL's signature generations: XMSS for the v1 mainnet, kept for migration, and ML-DSA-87 for QRL 2.0, which at the time of writing runs on a public testnet.

- **v1 addresses** are 39 bytes whose descriptor encodes the XMSS hash function and tree height; a tree of height $$h$$ signs $$2^h$$ times, and its index must be persisted before each signature is used.
- **QRL 2.0 wallets** derive a 32-byte ML-DSA seed from a 48-byte seed with SHA-256, back it up as a 34-word non-BIP-39 phrase, and publish a 64-byte SHAKE-256 address with an EIP-55-style checksum.
- **Every QRL 2.0 signature** is bound to the 8-byte context `ZOND || 0x01 || descriptor`, which the verifier rebuilds from the descriptor, is hedged by default, and is checked against a public key that passed a weak-key rule.
- **SPHINCS+** is reserved but neither issuable nor verifiable, and **Falcon-1024 and ML-KEM-1024** are present as primitives without external review.
- **The Trail of Bits review** found one High issue (degenerate XMSS keys from an unchecked enum), four Low and ten Informational ones, all resolved; most concerned validation at the API boundary rather than the primitives.

The assumptions behind this picture are that QRL's node includes the descriptor in what it signs, as the audit reports, and that v1 wallets keep their XMSS index outside this library; neither is in the code read here (see Gaps).

The diagram summarises the Conclusion: each generation's key path from seed to signature on the left, the gated and unreviewed algorithms below it, and the audit and the two assumptions on the right.

```mermaid
flowchart LR
    LIB["go-qrllib"] --> V1["QRL v1: XMSS<br/>39-byte address, descriptor gives hash and height"]
    V1 --> BUD["2^h signatures per tree"]
    BUD --> IDX["Index persisted before each signature is used"]
    LIB --> V2["QRL 2.0: ML-DSA-87<br/>48-byte seed, SHA-256 to a 32-byte ML-DSA seed"]
    V2 --> MN["34-word phrase, not BIP-39"]
    V2 --> ADDR["64-byte SHAKE-256 address<br/>EIP-55-style checksum"]
    ADDR --> SIG["Signature: context ZOND, 0x01, descriptor<br/>hedged, weak-key rule on the public key"]
    LIB --> GATE["SPHINCS+ reserved<br/>neither issuable nor verifiable"]
    LIB --> NEW["Falcon-1024 and ML-KEM-1024<br/>no external review"]
    LIB --> TOB["Trail of Bits: 1 High, 4 Low, 10 Informational<br/>all resolved, mostly API-boundary validation"]
    SIG -.->|"assumes"| NODE["Node puts the descriptor in what it signs"]
    IDX -.->|"assumes"| STATE["v1 wallets keep the index outside the library"]
```

![Mindmap of QRL's signature design covering the v1 XMSS address and index rules, the QRL 2.0 ML-DSA-87 seed, mnemonic, address and signing context, the reserved and unaudited algorithms, the 15 Trail of Bits findings and the lessons for implementers]({{site.url_complet}}/assets/article/blockchain/post-quantum/2026-12-04-qrl-quantum-resistant-ledger-code-audit-mindmap.png)

## Annex

### Key Terms

The table runs from the hash-based signature vocabulary of QRL v1 to the ML-DSA, descriptor and audit terms of QRL 2.0.

| Term | Definition |
|------|------------|
| **One-time signature (OTS)** | A signature scheme whose key may sign a single message; a second signature under the same key leaks enough to forge. |
| **WOTS+** | The Winternitz one-time signature used inside XMSS, built from hash chains; QRL uses 67 chains of 32-byte values. |
| **XMSS** | eXtended Merkle Signature Scheme: a Merkle tree of WOTS+ keys whose root is the public key; QRL v1 signs with it. |
| **Tree height (h)** | The depth of the XMSS tree; it fixes the number of signatures an address can make, $$2^h$$. |
| **OTS index** | The number of the next unused leaf, stored in the first four bytes of the XMSS secret key; it must never repeat. |
| **BDS traversal** | The algorithm XMSS uses to compute authentication paths incrementally; its parameter $$k = 2$$ sets the minimum usable height to 4. |
| **Stateful signature** | A scheme whose signer must update and keep secret state between signatures, such as XMSS or LMS. |
| **ML-DSA-87** | The FIPS 204 lattice signature at security Category 5: 2,592-byte public keys and 4,627-byte signatures. |
| **Hedged signing** | ML-DSA signing that mixes 32 fresh random bytes into the nonce derivation; the deterministic mode uses 32 zero bytes. |
| **Context string** | Up to 255 bytes that FIPS 204 binds into every signature; QRL uses `ZOND`, a version byte and the descriptor. |
| **Descriptor** | Three bytes that identify a wallet's scheme and parameters; in QRL 2.0 the type byte is 1 and the other two must be zero. |
| **Extended seed** | The descriptor followed by the 48-byte seed, 51 bytes; the mnemonic encodes it. |
| **SHAKE-256** | The FIPS 202 extendable-output function; QRL 2.0 derives addresses and checksums with it. |
| **Weak public key** | An ML-DSA public key under which signatures can be computed without the secret key; go-qrllib rejects it on parsing. |
| **SPHINCS+ / SLH-DSA** | The stateless hash-based signature submitted to NIST and its standardised form in FIPS 205; QRL's SPHINCS+ wallet type is reserved. |
| **Falcon / FN-DSA** | A lattice signature over NTRU lattices; FIPS 206 (FN-DSA) is its standard in draft, and go-qrllib carries the round-3 version. |
| **ML-KEM** | The FIPS 203 key-encapsulation mechanism; go-qrllib has ML-KEM-1024 as an unaudited primitive. |
| **Fix review** | A second pass by the auditor that checks each finding's remediation and assigns a status such as "Resolved". |

### Security Implementation Checklist

These checks restate the lessons above as items to tick. They apply to any wallet or library that issues addresses and signatures with post-quantum schemes, not only to QRL.

#### Stateful hash-based keys

A reused one-time key allows forgery, and the index that prevents it is ordinary mutable state. These rows protect against rollback, races and crashes.

| Check | Security requirement | Failure mode if violated |
|:---:|------------|------------|
| ☐ | The next index is written to durable storage before any signature leaves the signer. | A crash after broadcast and before persistence makes the next start reuse the leaf. |
| ☐ | Only one process or device signs with a given XMSS key, with a lock on the key. | Two signers pick the same index and publish two signatures under one leaf. |
| ☐ | Restoring a backup checks the index against the last index seen on chain. | A rolled-back index signs again with spent leaves. |
| ☐ | Every wrapper around the signing call repeats the state requirements. | Callers of the wrapper never learn that they must persist the index. |
| ☐ | Wallets warn and migrate funds before the $$2^h$$ signatures run out. | The address can no longer sign and its funds are stuck. |

#### Parameters and the API boundary

Most of the audit's findings were inputs the wallet never sends but a caller can. These rows make bad parameters fail with an error.

| Check | Security requirement | Failure mode if violated |
|:---:|------------|------------|
| ☐ | Every algorithm enum (hash function, wallet type, height) is validated in each public constructor. | An unhandled value yields degenerate keys that cross-verify (TOB-QRLLIB-13). |
| ☐ | Dispatch on an enum has a `default` that fails. | A future edit that drops a validator silently produces zero output. |
| ☐ | Generated keys are checked for an all-zero root or other impossible values. | A regression in derivation ships keys with no security. |
| ☐ | Unsupported parameter sets are rejected, not partially supported. | Keys that cannot sign or verify are issued, and funds sent to them are stranded (TOB-QRLLIB-1). |
| ☐ | Nil or wrong-length keys and signatures return errors, never panics. | Untrusted input crashes a verifying service (TOB-QRLLIB-11). |
| ☐ | Reserved algorithms are neither issuable nor verifiable until their parameter set is fixed. | Wallets are created under a scheme that will change (TOB-QRLLIB-4). |

#### Signing and identity

An address is only as specific as what the signature commits to. These rows keep one key from serving several identities.

| Check | Security requirement | Failure mode if violated |
|:---:|------------|------------|
| ☐ | The signature context includes a domain tag, a version and the full descriptor the address hashes. | A signature verifies under sibling addresses or other wallet types (TOB-QRLLIB-3). |
| ☐ | Each key has exactly one valid descriptor encoding. | One key derives many addresses that share signatures. |
| ☐ | ML-DSA signing is hedged by default; deterministic mode is a separate, documented call. | Fault-injection and side-channel attacks on deterministic signing become easier (TOB-QRLLIB-6). |
| ☐ | Secret seeds and intermediates are zeroised on every path. | Key material stays readable in memory dumps (TOB-QRLLIB-10). |

#### Verification and addresses

Verification is where untrusted keys enter. These rows stop forgeable keys and mistyped addresses.

| Check | Security requirement | Failure mode if violated |
|:---:|------------|------------|
| ☐ | Public keys pass a weak-key check before they are used to verify. | Anyone can produce signatures that verify under a weak key. |
| ☐ | The descriptor passed to verification is the one the address commits to. | A signature is checked under the wrong context. |
| ☐ | Addresses are derived with the validating function for untrusted keys and descriptors. | An invalid descriptor or key length produces an address whose funds cannot be spent. |
| ☐ | User-entered addresses are trimmed by the input layer and checked with the strict checksum validator. | A typo produces a valid-looking address and funds go to it. |
| ☐ | The QRL mnemonic is never parsed as BIP-39. | Recovery yields the wrong seed or fails. |

#### Build and supply chain

A signing library is a target for its build pipeline as much as for its inputs.

| Check | Security requirement | Failure mode if violated |
|:---:|------------|------------|
| ☐ | CI actions are pinned by full commit SHA and checked by a workflow linter. | A compromised action can alter releases or leak secrets (TOB-QRLLIB-15). |
| ☐ | Code ported from C is checked for operator-precedence differences. | An expression computes a different value in Go (TOB-QRLLIB-9). |
| ☐ | Known-answer tests from NIST ACVP and Wycheproof run in CI. | A regression in a primitive reaches a release. |

### ML-DSA-87 weak-key rule

The bounds of the rule derive from the ML-DSA-87 parameters q = 8,380,417, d = 13, γ2 = (q − 1)/32 = 261,888 and ω = 75, the maximum number of hints. `validate.go` defines them as follows:

| Bound | Formula | Value |
|---|---|---|
| Low range, lower bound | floor(3·γ2 / 2^13) + 1 | 96 |
| Low range, upper bound | floor((q − 6·γ2) / 2^14) | 415 |
| High range, lower bound | ceil((q + 6·γ2) / 2^14) | 608 |
| High range, upper bound | ceil((q − 3·γ2) / 2^13) − 1 | 927 |
| Minimum count of large coefficients | ω + 1 | 76 |

Three kinds of `t1` value make a key weak. Near 0 the product with the challenge stays small. Near 1,023 it does too, because 2^13 · 1,023 = q − 1, which is −1 modulo q. Near 512 the code comment shows that the product is again cancelled, because of the form of the challenge polynomial.

A coefficient inside the large ranges contributes, for each nonzero challenge coefficient, more than 3·γ2, which the comment describes as two high-bits bands from zero and beyond what a hint corrects; 76 such coefficients are more than 75 hints can absorb. The rule is sufficient, not complete: `SECURITY.md` says so when it compares the Falcon rule with it. The verification algorithm itself is unchanged, and an in-package test shows that it accepts the Wycheproof weak-key vectors, the all-zero key and the all-1,023 key, as conformance requires. The exported `Verify` takes only a validated `PublicKey`, so a caller outside the package cannot pass it a weak key.

*Implementation:* `crypto/ml_dsa_87/validate.go` lines 9-94.

### Timeline

Events up to 4 December 2026.

#### Chain and standards

The first table dates the QRL chain, its whitepaper and the standards its two signature schemes follow.

| Date | Event | Why it matters here | Source |
|------|-------|---------------------|--------|
| October 2016 | QRL whitepaper (revised) describes a ledger signed with hash-based signatures. | The design goal behind v1's XMSS. | [QRL whitepaper](https://www.theqrl.org/whitepaper/QRL_whitepaper.pdf) |
| May 2018 | RFC 8391 (XMSS) published. | QRL's XMSS design came earlier, and the library matches the RFC only on overlapping parameter sets. | [RFC 8391](https://datatracker.ietf.org/doc/html/rfc8391) |
| 26 June 2018 | QRL mainnet launches on XMSS. | v1 addresses and their XMSS state rules date from here. | [QRL, Celebrating three years of QRL](https://www.theqrl.org/blog/celebrating-three-years-of-qrl/) |
| October 2020 | NIST SP 800-208 standardises XMSS and LMS, with a changed `expand_seed`. | QRL keeps the original construction so v1 keys do not change. | [NIST SP 800-208](https://csrc.nist.gov/pubs/sp/800/208/final) |
| 13 August 2024 | FIPS 203, 204 and 205 published. | ML-DSA-87 becomes QRL 2.0's scheme; SLH-DSA differs from the SPHINCS+ code QRL holds. | [FIPS 204](https://csrc.nist.gov/pubs/fips/204/final) |
| 1 July 2025 | QRL announces a move of Zond from XMSS to SLH-DSA/SPHINCS+. | The SPHINCS+ wallet path is still gated at the analysed commit. | [QRL, Embracing SPHINCS+](https://www.theqrl.org/blog/embracing-sphincs-a-strategic-shift-for-qrl-project-zond/) |
| Q1 2026 | QRL 2.0 Testnet V2 brings ML-DSA-87 to accounts and validators; no mainnet date set. | The ML-DSA-87 wallet described here is the testnet's. | [QRL roadmap](https://www.theqrl.org/roadmap/), [QRL 2.0](https://www.theqrl.org/2/) |

#### Library and audit

The second table dates the go-qrllib releases, the Trail of Bits review and the changes made in answer to it and after it.

| Date | Event | Why it matters here | Source |
|------|-------|---------------------|--------|
| 31 March 2026 | go-qrllib v0.3.0 (commit `2289c72`). | The audited version. | [commit 2289c72](https://github.com/theQRL/go-qrllib/commit/2289c72110b809724be3de46f324e9d99ea2bd47) |
| 13-22 April 2026 | Trail of Bits reviews the repository, focusing on ML-DSA-87, XMSS and both wallets. | 15 findings, one High. | [Trail of Bits report](https://github.com/trailofbits/publications/blob/42b4b8b58194568759c7e8416d18e86d82524472/reviews/2026-07-thequantumresistantledger-go-qrlliblibrarysecurityreview.pdf) |
| 22 April 2026 | Signing context becomes `ZOND`, a version byte and the descriptor. | Fix for TOB-QRLLIB-3; a breaking change to the signature format. | [commit 7497482](https://github.com/theQRL/go-qrllib/commit/74974829b22e29c7d5e0d418f4daa58771f53652) |
| 19 May 2026 | ML-DSA signing becomes hedged by default. | Fix for TOB-QRLLIB-6. | [go-qrllib history](https://github.com/theQRL/go-qrllib/commits/98be945fb317dcaa84d44aa5c6f521d0ccc53092) |
| 4 June, 9 July 2026 | ML-KEM-1024, then Falcon-1024 added. | Both postdate the audit and are unreviewed. | [go-qrllib history](https://github.com/theQRL/go-qrllib/commits/98be945fb317dcaa84d44aa5c6f521d0ccc53092) |
| 22 June 2026 | Fix review: all 15 findings "Resolved"; report delivered 8 July 2026. | Every fix commit is in the analysed history. | [Trail of Bits report](https://github.com/trailofbits/publications/blob/42b4b8b58194568759c7e8416d18e86d82524472/reviews/2026-07-thequantumresistantledger-go-qrlliblibrarysecurityreview.pdf), appendix D |
| 16 September 2026 | Weak ML-DSA public keys rejected in `ParsePublicKey`. | Closes a forgery path the standard verifier accepts. | [go-qrllib history](https://github.com/theQRL/go-qrllib/commits/98be945fb317dcaa84d44aa5c6f521d0ccc53092) |

## Frequently Asked Questions

**Q: Why does a v1 QRL address have a limited number of signatures?**

Each XMSS signature uses one leaf of a Merkle tree of one-time keys, and a tree of height $$h$$ has $$2^h$$ leaves. go-qrllib accepts even heights from 4 to 30, so an address can sign from 16 to about 1.07 billion times, and the height is visible in the address's descriptor. When the leaves run out, the address cannot sign again.

**Q: What exactly goes wrong if a v1 wallet signs twice with the same index?**

Two signatures under one leaf reveal two positions in each of the 67 WOTS+ hash chains. Anyone can hash forward from the lower of the two positions in each chain, which lets them sign any message whose digest and checksum digits all lie at or above those positions.

The library's documentation treats this as a total break and lists the conditions that cause it: using or releasing a signature before the updated index is persisted, two concurrent signers, and restoring an old backup.

**Q: How is a QRL 2.0 address derived from the backup phrase?**

In order:

- The 34 words decode to 51 bytes: the descriptor `01 00 00` and the 48-byte seed.
- SHA-256 of the seed gives the 32-byte ML-DSA-87 seed, from which key generation produces a 2,592-byte public key.
- SHAKE-256 of the descriptor followed by the public key, read to 64 bytes, is the address.
- The text form is `Q` plus 128 hex characters, with letter case set by a SHAKE-256 checksum.

**Q: Why does the signing context include the descriptor, and what was the problem before?**

The address hashes the descriptor with the public key, so the descriptor is part of the account's identity. Before April 2026 the context was the constant `ZOND` and the descriptor's two metadata bytes were not checked, so one key could produce many addresses, all accepting the same signatures (TOB-QRLLIB-3). Today the metadata must be zero and the full descriptor is in the context, so a signature verifies only for the descriptor, and therefore the address, it was made for.

**Q: The ML-DSA verifier in go-qrllib follows FIPS 204. Why does the library still reject some public keys?**

FIPS 204 verification does not validate keys, and a key with small `t1` coefficients accepts signatures that anyone can compute, for any message. Conformance test vectors require the primitive to accept such keys, so go-qrllib leaves `Verify` conformant and checks keys where they are parsed, rejecting a key with fewer than 76 large `t1` coefficients out of 2,048. Honest keys have about 1,280.

**Q: Which TOB-QRLLIB finding was rated High, and why did the v1 chain not depend on it?**

TOB-QRLLIB-13: an out-of-range `HashFunction` value reached the XMSS hash dispatcher, which had no default case, so key generation produced a zero Merkle root and different keys cross-verified. It required a caller to pass a raw-cast enum to `InitializeTree` or the legacy `NewWalletFromSeed`; the descriptor parser used for addresses on chain already validated the hash nibble. The fix validates the enum at every public entry point, adds a panicking default and rejects all-zero roots.

**Q: Can a QRL wallet use SPHINCS+, Falcon-1024 or ML-KEM-1024 today?**

No. SPHINCS+ is a reserved wallet type that the library treats as invalid until QRL chooses an SLH-DSA parameter set, even though QRL announced a move towards it in July 2025. Falcon-1024 and ML-KEM-1024 exist only as primitives, were added after the Trail of Bits review, and have no external audit.

## Gaps

The points below were not settled by the library, the audit or the QRL pages read for this article.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The QRL 2.0 node (go-zond) was not read; the audit states that the execution layer includes the descriptor in the transaction hash. | The cross-address protection that existed before the TOB-QRLLIB-3 fix, what message a wallet signs, how the node learns the descriptor it rebuilds the 8-byte context from, and how EVM contracts see a 64-byte sender all rest on node code not read here. | [theQRL/go-zond](https://github.com/theQRL/go-zond) transaction signing code. |
| The v1 node's spent-key tracking (the "bitfield" and "slave trees" in QRL's July 2025 note) is not in go-qrllib, and the note does not define either term. | The article's state rules describe the library, not what v1 wallets and nodes enforce on chain. | The QRL v1 node and wallet repositories; the whitepaper's section 6 covers the XMSS tree and its state, but not these mechanisms. |
| The sources do not say whether SLH-DSA is to replace ML-DSA-87 for QRL 2.0 accounts or sit beside it, nor whether the reserved wallet type value 0 will be used for it. | The article can only describe ML-DSA-87 as the current scheme and SLH-DSA as planned. | QRL's announcements after [Embracing SPHINCS+](https://www.theqrl.org/blog/embracing-sphincs-a-strategic-shift-for-qrl-project-zond/) and the [QRL roadmap](https://www.theqrl.org/roadmap/). |
| How v1 funds move to QRL 2.0 (a migration transaction signed with XMSS, a snapshot, or another mechanism) is not described in go-qrllib, which only keeps v1 addresses signable "so every funded v1 address stays migratable". | The XMSS state rules matter until that move is done, and its mechanism decides which code signs it. | QRL's migration documentation and the go-zond node, from [theQRL on GitHub](https://github.com/theQRL). |
| go-qrllib's README and package documentation say XMSS-SHAKE_256_10_256 cross-verifies with the RFC reference, but the CI job and its harness cover only XMSS-SHA2_10_256. | A verifier for SHAKE-256 v1 addresses built on RFC code has no tested interoperability claim. | `.github/workflows/cross-verify.yml` and `.github/cross-verify/` in [go-qrllib](https://github.com/theQRL/go-qrllib/tree/98be945fb317dcaa84d44aa5c6f521d0ccc53092). |
| QRL 2.0 mainnet status comes from QRL's pages read on 4 December 2026, not from a chain query. | A mainnet launch after that date would change the article's description of Zond as a testnet. | [QRL 2.0](https://www.theqrl.org/2/) and the [QRL roadmap](https://www.theqrl.org/roadmap/). |
| Falcon-1024 and ML-KEM-1024 have no external audit; their properties are stated from `SECURITY.md`. | The article's description of their checks is the maintainers' claim. | A later review covering `crypto/falcon1024` and `crypto/mlkem1024`. |
| The library states that `rust-qrllib`, `qrypto.js` and `wallet.js` use the same checksum and weak-key rule; those libraries were not read. | Interoperability of addresses and key acceptance across QRL clients is unverified here. | The three repositories under [theQRL on GitHub](https://github.com/theQRL). |
| The Trail of Bits executive summary cites TOB-QRLLIB-13 for the `Seal` naming issue and TOB-QRLLIB-10 for the precedence issue; the findings table numbers them 12 and 9. | A reader following the summary lands on the wrong finding. | The findings table on pages 12-13 of the [Trail of Bits report](https://github.com/trailofbits/publications/blob/42b4b8b58194568759c7e8416d18e86d82524472/reviews/2026-07-thequantumresistantledger-go-qrlliblibrarysecurityreview.pdf); this article uses the table. |
| go-qrllib dates RFC 8391 to August 2018 in `README.md`, `SECURITY.md`, `crypto/xmss/doc.go`, `crypto/xmss/hashfunction.go` and `.github/cross-verify/README.md`; the RFC is dated May 2018. | The cross-verify README uses the August date to say the RFC came after the v1 launch (June 2018); with the May date it came a month before. Only the design, in the October 2016 whitepaper, clearly predates the RFC. | [RFC 8391](https://datatracker.ietf.org/doc/html/rfc8391). |
| `crypto/xmss.HashFunctionFromDescriptorByte` reads the hash function from the high nibble, while the v1 descriptor stores it in the low nibble; the library itself does not call the helper. | An integrator who uses the helper on a v1 descriptor byte would read the signature type instead. | `crypto/xmss/hashfunction.go` lines 55-63 and `legacywallet/xmss/descriptor.go` line 66 at the [pinned commit](https://github.com/theQRL/go-qrllib/tree/98be945fb317dcaa84d44aa5c6f521d0ccc53092). |
| The Halborn audit of `qrypto.js` (JavaScript ML-DSA-87), listed as complete on QRL's roadmap, was not read. | The JavaScript wallets' audit status is second-hand. | The [QRL roadmap](https://www.theqrl.org/roadmap/) and Halborn's report. |

## References

### Analyzed source

- [theQRL/go-qrllib](https://github.com/theQRL/go-qrllib) — analyzed at commit [`98be945fb317dcaa84d44aa5c6f521d0ccc53092`](https://github.com/theQRL/go-qrllib/tree/98be945fb317dcaa84d44aa5c6f521d0ccc53092) (3 December 2026, four commits after release v0.11.0), 2026-12-04. Files cited: `README.md`, `SECURITY.md`, `wallet/common/`, `wallet/ml_dsa_87/`, `legacywallet/xmss/`, `crypto/ml_dsa_87/`, `crypto/xmss/`, `wallet/misc/helper.go`.
- Audited commit: [`2289c72110b809724be3de46f324e9d99ea2bd47`](https://github.com/theQRL/go-qrllib/tree/2289c72110b809724be3de46f324e9d99ea2bd47) (release [v0.3.0](https://github.com/theQRL/go-qrllib/releases/tag/v0.3.0), 31 March 2026).

### Audit

- Trail of Bits (F. Casal, M. Ilunga, R. Sandblom), [*The Quantum Resistant Ledger go-qrllib Library, Security Assessment*, final comprehensive report with fix review](https://github.com/trailofbits/publications/blob/42b4b8b58194568759c7e8416d18e86d82524472/reviews/2026-07-thequantumresistantledger-go-qrlliblibrarysecurityreview.pdf), 8 July 2026.

### Standards

- NIST, [FIPS 204: Module-Lattice-Based Digital Signature Standard](https://csrc.nist.gov/pubs/fips/204/final), August 2024.
- NIST, [FIPS 205: Stateless Hash-Based Digital Signature Standard](https://csrc.nist.gov/pubs/fips/205/final), August 2024.
- NIST, [FIPS 203: Module-Lattice-Based Key-Encapsulation Mechanism Standard](https://csrc.nist.gov/pubs/fips/203/final), August 2024.
- NIST, [FIPS 202: SHA-3 Standard](https://csrc.nist.gov/pubs/fips/202/final), August 2015.
- NIST, [SP 800-208: Recommendation for Stateful Hash-Based Signature Schemes](https://csrc.nist.gov/pubs/sp/800/208/final), October 2020.
- IETF, [RFC 8391: XMSS: eXtended Merkle Signature Scheme](https://datatracker.ietf.org/doc/html/rfc8391), May 2018.
- [EIP-55: Mixed-case checksum address encoding](https://eips.ethereum.org/EIPS/eip-55).
- [BIP-39: Mnemonic code for generating deterministic keys](https://github.com/bitcoin/bips/blob/master/bip-0039.mediawiki).

### QRL documents

- QRL, [Quantum Resistant Ledger (QRL) whitepaper](https://www.theqrl.org/whitepaper/QRL_whitepaper.pdf), October 2016 (revised).
- QRL, [Celebrating three years of QRL](https://www.theqrl.org/blog/celebrating-three-years-of-qrl/), 25 June 2021 (mainnet launch date).
- QRL, [Embracing SPHINCS+: A Strategic Shift for QRL Project Zond](https://www.theqrl.org/blog/embracing-sphincs-a-strategic-shift-for-qrl-project-zond/), 1 July 2025.
- QRL, [QRL 2.0](https://www.theqrl.org/2/) and [Roadmap](https://www.theqrl.org/roadmap/), undated, accessed 2026-12-04.

### Related articles

- [Winternitz One-Time Signature(OTS)]({{site.url_complet}}/2024/05/30/winternitz-signature-scheme/)
- [ML-DSA — The Module-Lattice Digital Signature Standard (FIPS 204)]({{site.url_complet}}/2026/06/29/ml-dsa-fips-204-post-quantum-signatures/)
- [SLH-DSA — The Stateless Hash-Based Signature Standard (FIPS 205)]({{site.url_complet}}/2026/06/29/slh-dsa-fips-205-hash-based-signatures/)
- [ML-DSA in Rust — Inside the Quantus qp-rusty-crystals Implementation]({{site.url_complet}}/2026/08/25/ml-dsa-rust-implementation-quantus/)
- [Post-Quantum Cryptography on Blockchains — Where Bitcoin, Ethereum, Solana and Others Stand in 2026]({{site.url_complet}}/2026/10/29/post-quantum-cryptography-blockchains/)
- [How XMSS Builds a Hypertree - From One Merkle Tree to XMSS^MT and the SLH-DSA Hypertree]({{site.url_complet}}/2026/12/04/xmss-hypertree-construction-xmss-mt-slh-dsa/)
