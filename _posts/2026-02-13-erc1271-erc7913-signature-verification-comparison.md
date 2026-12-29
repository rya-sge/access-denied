---
layout: post
title: ERC-1271 and ERC-7913 Signature Verification — OpenZeppelin, Solady, Coinbase Smart Wallet, and Solarity Solidity Library
date: 2026-02-13
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: blockchain solidity security
tags: erc1271 erc7913 signature-verification openzeppelin solady coinbase smart-wallet solidity-lib smart-contracts account-abstraction
description: How OpenZeppelin v5.5.0, Solady v0.1.26, Coinbase Smart Wallet v1.1.0 and Solarity solidity-lib v3.3.2 verify ERC-1271 and ERC-7913 signatures, compared.
image: /assets/article/blockchain/ethereum/solidity/solidity-contract-signatre-lib-mindmap.png
isMath: false
isMermaid: true
---

ERC-1271 defines a standard for smart contract signature validation, enabling contract wallets to verify signatures the same way externally owned accounts (EOAs) do with `ecrecover`. ERC-7913 extends this model to keys that do not have an Ethereum address, such as P256, RSA, or WebAuthn keys. This article compares how three Solidity libraries and one production wallet implement and support these standards.

> This article was produced with the assistance of [Cursor](https://cursor.com/) and custom skills.

[TOC]

## What you need to know first

The comparison assumes the reader knows Solidity and ECDSA signatures; the mechanisms below are used throughout without being derived.

- **`ecrecover` and EOA signatures.** The `ecrecover` precompile returns the address whose secp256k1 key produced a signature over a 32-byte hash; an EOA signature is valid when that address equals the expected signer. A contract has no private key and cannot produce such a signature, which is the gap ERC-1271 fills. The site's [ECDSA overview]({{site.url_complet}}/2024/10/23/ecdsa-overview/) covers the algorithm.
- **Smart accounts.** A smart account is a wallet implemented as a contract, such as an [ERC-4337]({{site.url_complet}}/2025/05/02/erc-4337-overview/) account, whose rules for accepting a signature are code. The Coinbase Smart Wallet and OpenZeppelin's `Account` are the two examples in this article.
- **`STATICCALL`.** A `STATICCALL` is an external call during which the callee cannot modify state: any state change reverts the call. Libraries use it to call `isValidSignature` and ERC-7913 verifiers.
- **Signature malleability.** For an ECDSA signature `(r, s)` over a hash, `(r, n - s)`, where `n` is the curve order, is also valid for the same key and hash. Libraries that reject the high-`s` form accept one encoding per signature; the security considerations section returns to this.
- **P256, passkeys and WebAuthn.** secp256r1 (P256) is the NIST curve used by secure enclaves and passkeys. A WebAuthn assertion is a P256 signature over data produced by the authenticator and the browser, which embeds the challenge, so a WebAuthn verifier checks more than a signature over a bare hash.
- **Counterfactual accounts.** A factory can compute a contract's address before deploying it: with `CREATE2`, the address follows from the factory, a salt and the init code. An account can therefore receive assets and sign messages before its code exists. ERC-6492 handles signatures from such accounts.
- **Upgradeable proxies (UUPS).** In a UUPS proxy the wallet's logic sits in an implementation contract that the proxy can replace. "Requires a contract upgrade" in the Coinbase case study means deploying a new implementation and pointing the proxy at it.

## Scope and Versions

The table lists the release of each code base the comparison covers, with the commit where one was recorded.

| Library | Version | Commit |
|---------|---------|--------|
| OpenZeppelin Contracts | v5.5.0 | `fcbae539` |
| Solady | v0.1.26 | `acd959aa` |
| Coinbase Smart Wallet | v1.1.0 | — |
| Solarity solidity-lib | v3.3.2 | `783a334b` |

## 1. Standards Referenced in This Article

This section provides a summary of every ERC and EIP standard discussed throughout the article. Each subsection opens with a small table taken from the standard's EIP header: its status, creation date and authors, and the standards it requires where the header lists them. The text under the table summarises what the standard defines.

### ERC-191 — Signed Data Standard

| | |
|---|---|
| **Status** | Final |
| **Created** | 2016-01-20 |
| **Authors** | Martin Holst Swende, Nick Johnson |

ERC-191 defines a general format for signed data in Ethereum: `0x19 <version byte> <version-specific data> <data to sign>`. The leading `0x19` byte ensures signed data can never be confused with a valid RLP-encoded Ethereum transaction. Three version bytes are registered:

- `0x00` — Data with an intended validator address (prevents cross-contract replay).
- `0x01` — EIP-712 structured data.
- `0x45` — `personal_sign` messages (the `\x19Ethereum Signed Message:\n` prefix).

ERC-191 is the foundational layer for all Ethereum message signing. Both OpenZeppelin's `MessageHashUtils` and Solady's `SignatureCheckerLib.toEthSignedMessageHash` implement the `0x45` variant.

### EIP-712 — Typed Structured Data Hashing and Signing

| | |
|---|---|
| **Status** | Final |
| **Created** | 2017-09-12 |
| **Authors** | Remco Bloemen, Leonid Logvinov, Jacob Evans |

EIP-712 defines a standard for hashing and signing typed structured data, as opposed to raw bytestrings. It introduces a **domain separator**, built from the chain ID, contract address, name, version and salt, and **type hashing** with `hashStruct`, so that signatures are bound to a specific application and chain. The resulting hash is formed as:

```
keccak256("\x19\x01" || domainSeparator || hashStruct(message))
```

EIP-712 is a prerequisite for ERC-7739 and is used internally by both OpenZeppelin's `EIP712` and Solady's `EIP712` base contracts.

### ERC-1271 — Standard Signature Validation Method for Contracts

| | |
|---|---|
| **Status** | Final |
| **Created** | 2018-07-25 |
| **Authors** | Francisco Giordano, Matt Condon, Philippe Castonguay, Amir Bandeali, Jorge Izquierdo, Bertrand Masius |

ERC-1271 defines a standard way for smart contracts to validate signatures on their behalf. It introduces a single function:

```solidity
function isValidSignature(bytes32 hash, bytes calldata signature) external view returns (bytes4 magicValue);
```

A contract MUST return `0x1626ba7e` (the function selector) when the signature is valid. The standard lets protocols accept signatures from both EOAs, checked with `ecrecover`, and smart contract wallets, checked with `isValidSignature`, through a single verification path.

Implementation is context-dependent: contracts can use any signature scheme, such as ECDSA, multisig or BLS, and any validation logic, whether time-based, state-based or role-based. The function MUST NOT modify state (enforced by `view`/`STATICCALL`).

### ERC-2098 — Compact Signature Representation

| | |
|---|---|
| **Status** | Final |
| **Created** | 2019-03-14 |
| **Authors** | Richard Moore, Nick Johnson |

ERC-2098 defines a 64-byte compact encoding for secp256k1 signatures by exploiting two properties: `yParity` is always 0 or 1, and the top bit of `s` is always 0 because EIP-2 enforces canonical signatures. The compact format stores `yParity` in the top bit of `s`:

```
Standard:  [32-byte r][32-byte s][1-byte v]    = 65 bytes
Compact:   [32-byte r][1-bit yParity + 255-bit s] = 64 bytes
```

This saves 1 byte per signature on-chain and 32 bytes when word-aligned. On L2s where calldata cost dominates, the savings are significant. Solady's `SignatureCheckerLib` natively auto-detects both 64-byte and 65-byte signatures. OpenZeppelin also supports EIP-2098 via its `ECDSA` library.

### ERC-6492 — Signature Validation for Predeploy Contracts

| | |
|---|---|
| **Status** | Final |
| **Created** | 2023-02-10 |
| **Authors** | Ivo Georgiev, Agustin Aguilar |
| **Requires** | ERC-1271 |

ERC-6492 extends ERC-1271 to allow signature verification for smart accounts that have not yet been deployed (counterfactual contracts). This is critical for account abstraction, where wallet deployment is often deferred until the first transaction.

A counterfactual signature is wrapped with deployment data and a magic suffix `0x6492...6492` (32 bytes). The verifier detects this suffix, deploys the contract via the embedded factory calldata, then performs standard ERC-1271 verification. The magic bytes end with `0x92`, which is not a valid `v` value for `ecrecover`, preventing collision with ECDSA signatures.

Solady implements ERC-6492 in `SignatureCheckerLib.isValidERC6492SignatureNow`. OpenZeppelin does not currently provide an ERC-6492 implementation.

### ERC-7739 — Readable Typed Signatures for Smart Accounts

| | |
|---|---|
| **Status** | Draft |
| **Created** | 2024-05-28 |
| **Authors** | vectorized, Sihoon Lee, Francisco Giordano, Hadrien Croubois, Ernesto Garcia, et al. |
| **Requires** | ERC-191, EIP-712, ERC-1271, ERC-5267 |

ERC-7739 solves a signature replay vulnerability: when multiple smart accounts are owned by a single EOA, a signature valid for one account can be replayed against the others if the hash does not include the account address. Many popular applications (e.g. Permit2) produce hashes without the verifying contract's address.

ERC-7739 defines a **defensive rehashing** scheme using nested EIP-712 typed data. The smart account wraps the original hash inside a `TypedDataSign` structure that includes the account's own EIP-712 domain, binding the signature to a specific account and chain while preserving readability in wallet UIs.

The standard also defines a `PersonalSign` workflow for `personal_sign` messages and a detection mechanism: calling `isValidSignature(0x7739...7739, "")` returns `0x77390001` if the account supports ERC-7739.

Solady's `ERC1271` mixin implements ERC-7739 natively. OpenZeppelin provides `draft-ERC7739Utils`.

### ERC-7913 — Signature Verifiers

| | |
|---|---|
| **Status** | Final |
| **Created** | 2025-03-21 |
| **Authors** | Hadrien Croubois, Ernesto Garcia, Francisco Giordano, Aryeh Greenberg |

ERC-7913 extends the concept of signer identity beyond Ethereum addresses to keys that have no on-chain address, such as P256, RSA, WebAuthn or ZK-based signers. It introduces a verifier interface:

```solidity
interface IERC7913SignatureVerifier {
    function verify(bytes calldata key, bytes32 hash, bytes calldata signature)
        external view returns (bytes4);
}
```

A signer is represented as a `bytes` value: `verifier || key`. The first 20 bytes identify a deployed verifier contract; the remaining bytes contain the public key material. This avoids deploying individual ERC-1271 contracts for every key, as a single stateless verifier can handle all keys of a given type.

The standard is backward-compatible:
- `signer.length < 20`: verification fails.
- `signer.length == 20`: the signer is an address, so verification falls back to ERC-1271/ECDSA.
- `signer.length > 20`: calls `IERC7913SignatureVerifier(verifier).verify(key, hash, signature)`.

OpenZeppelin provides the only full implementation among the three libraries compared here, including verifiers for P256, RSA, and WebAuthn, as well as single-signer and multi-signer (threshold, weighted) abstractions.

## 2. OpenZeppelin — SignatureChecker + Signers + Verifiers

OpenZeppelin provides the most comprehensive ERC-7913 implementation across three layers.

### 2.1 SignatureChecker Library (ERC-1271, ERC-7913)

The `SignatureChecker` library unifies ECDSA, ERC-1271, and ERC-7913 verification into a single entry point:

```solidity
library SignatureChecker {
    // ECDSA + ERC-1271 (address-based signer)
    function isValidSignatureNow(address signer, bytes32 hash, bytes memory signature)
        internal view returns (bool);

    // ERC-7913 (bytes-based signer: verifier || key)
    function isValidSignatureNow(bytes memory signer, bytes32 hash, bytes memory signature)
        internal view returns (bool);

    // Batch ERC-7913 verification with duplicate detection
    function areValidSignaturesNow(bytes32 hash, bytes[] memory signers, bytes[] memory signatures)
        internal view returns (bool);
}
```

The `bytes`-based overload implements the ERC-7913 routing logic:

```solidity
function isValidSignatureNow(bytes memory signer, bytes32 hash, bytes memory signature)
    internal view returns (bool)
{
    if (signer.length < 20) {
        return false;
    } else if (signer.length == 20) {
        // Fallback to address-based: ECDSA or ERC-1271
        return isValidSignatureNow(address(bytes20(signer)), hash, signature);
    } else {
        // ERC-7913: call verifier contract
        (bool success, bytes memory result) = address(bytes20(signer)).staticcall(
            abi.encodeCall(IERC7913SignatureVerifier.verify, (signer.slice(20), hash, signature))
        );
        return (success && result.length >= 32 &&
            abi.decode(result, (bytes32)) == bytes32(IERC7913SignatureVerifier.verify.selector));
    }
}
```

The `areValidSignaturesNow` function verifies multiple signers with an optimized duplicate detection: if signers are sorted by `keccak256(signer)`, the uniqueness check runs in O(n); otherwise it falls back to O(n^2).

### 2.2 AbstractSigner and Signer Implementations

OpenZeppelin defines an abstract base for signature validation:

```solidity
abstract contract AbstractSigner {
    function _rawSignatureValidation(bytes32 hash, bytes calldata signature)
        internal view virtual returns (bool);
}
```

Concrete implementations include:

| Contract | Key type | Description |
|----------|----------|-------------|
| `SignerECDSA` | secp256k1 | Standard EOA signer; stores an `address` |
| `SignerERC7913` | Any (via verifier) | Stores `bytes signer` (verifier+key) |
| `SignerP256` | secp256r1 | P256 key verification |
| `SignerRSA` | RSA | RSA-PKCS#1 verification |
| `SignerWebAuthn` | WebAuthn | Passkey verification |
| `SignerEIP7702` | Delegated EOA | EIP-7702 delegation |
| `MultiSignerERC7913` | Multi-sig (threshold) | M-of-N ERC-7913 signers |
| `MultiSignerERC7913Weighted` | Weighted multi-sig | Weighted threshold voting |

### 2.3 MultiSignerERC7913 — Threshold Multi-Signature

`MultiSignerERC7913` manages a set of authorized ERC-7913 signers with a configurable threshold:

```solidity
abstract contract MultiSignerERC7913 is AbstractSigner {
    EnumerableSet.BytesSet private _signers;
    uint64 private _threshold;

    function _rawSignatureValidation(bytes32 hash, bytes calldata signature)
        internal view virtual override returns (bool)
    {
        (bytes[] memory signers, bytes[] memory signatures) = abi.decode(signature, (bytes[], bytes[]));
        return _validateThreshold(signers) && _validateSignatures(hash, signers, signatures);
    }
}
```

The weighted variant (`MultiSignerERC7913Weighted`) extends this with per-signer weights, enabling governance schemes where some signers carry more authority.

### 2.4 ERC-7913 Verifiers

OpenZeppelin provides three ready-to-deploy verifier contracts:

```solidity
// P256 (secp256r1) — passkeys, secure enclaves
contract ERC7913P256Verifier is IERC7913SignatureVerifier {
    function verify(bytes calldata key, bytes32 hash, bytes calldata signature)
        public view virtual returns (bytes4)
    {
        if (key.length == 0x40 && signature.length >= 0x40) {
            bytes32 qx = bytes32(key[0x00:0x20]);
            bytes32 qy = bytes32(key[0x20:0x40]);
            bytes32 r  = bytes32(signature[0x00:0x20]);
            bytes32 s  = bytes32(signature[0x20:0x40]);
            if (P256.verify(hash, r, s, qx, qy)) {
                return IERC7913SignatureVerifier.verify.selector;
            }
        }
        return 0xFFFFFFFF;
    }
}

// ERC7913RSAVerifier: decodes (e, n) from key, calls RSA.pkcs1Sha256
// ERC7913WebAuthnVerifier: decodes WebAuthnAuth from signature, calls WebAuthn.verify
```

These are stateless contracts meant to be deployed once and referenced by all signers using that key type.

## 3. Solady — SignatureCheckerLib + ERC1271

### 3.1 SignatureCheckerLib (ERC-1271, EIP-2098, ERC-6492)

Solady provides gas-optimized signature checking with ECDSA and ERC-1271 support, entirely in assembly:

```solidity
library SignatureCheckerLib {
    // ECDSA + ERC-1271 verification
    function isValidSignatureNow(address signer, bytes32 hash, bytes memory signature)
        internal view returns (bool isValid);

    // Calldata variant (saves gas on L2s)
    function isValidSignatureNowCalldata(address signer, bytes32 hash, bytes calldata signature)
        internal view returns (bool isValid);

    // EIP-2098 compact: (r, vs)
    function isValidSignatureNow(address signer, bytes32 hash, bytes32 r, bytes32 vs)
        internal view returns (bool isValid);

    // Decomposed: (v, r, s)
    function isValidSignatureNow(address signer, bytes32 hash, uint8 v, bytes32 r, bytes32 s)
        internal view returns (bool isValid);

    // Pure ERC-1271 (no ECDSA fallback)
    function isValidERC1271SignatureNow(address signer, bytes32 hash, bytes memory signature)
        internal view returns (bool isValid);

    // ERC-6492 support (counterfactual contracts)
    function isValidERC6492SignatureNow(address signer, bytes32 hash, bytes memory signature)
        internal returns (bool isValid);
}
```

Key characteristics:

- **All assembly**: Every function is written in Yul for minimal gas.
- **EIP-2098 support**: Accepts both 64-byte `(r, vs)` and 65-byte `(r, s, v)` signatures natively.
- **ERC-6492 support**: Can verify signatures from smart accounts that are not yet deployed (counterfactual).
- **No ERC-7913 support**: Solady does not implement the ERC-7913 standard.
- **Zero-address guard**: Returns `false` for `address(0)` signers.

### 3.2 ERC1271 Mixin

Solady's `ERC1271` is an abstract contract that smart accounts inherit. It implements the `isValidSignature` function with a nested EIP-712 approach and ERC-7739 detection:

```solidity
abstract contract ERC1271 is EIP712 {
    function isValidSignature(bytes32 hash, bytes calldata signature)
        public view virtual returns (bytes4 result);

    // Override to return the signer address
    function _erc1271Signer() internal view virtual returns (address);
}
```

The validation pipeline tries three strategies in order:

1. **Safe caller check**: if `msg.sender` is a known safe caller (e.g. `MulticallerWithSigner`), validate directly.
2. **Nested EIP-712**: wrap the hash in a typed data structure to prevent cross-contract replay.
3. **RPC fallback**: kept for `personal_sign` and `eth_signTypedData_v4` compatibility.

This design addresses the phishing risks described in ERC-7739.

### 3.3 Hashing Utilities

`SignatureCheckerLib` also includes `toEthSignedMessageHash` for EIP-191 message hashing, with an optimized assembly implementation supporting messages up to 999,999 bytes.

## 4. Solarity Solidity-lib — Custom Cryptography Primitives

Solidity-lib takes a fundamentally different approach. It does not implement ERC-1271 or ERC-7913. Instead, it provides low-level cryptographic verification libraries for curves beyond secp256k1:

| Library | Algorithm | Description |
|---------|-----------|-------------|
| `ECDSA256` | ECDSA on any 256-bit curve | Parameterized by `EC256.Curve`; works with P256, brainpool, etc. |
| `ECDSA384` | ECDSA on 384-bit curves | secp384r1 and similar |
| `ECDSA512` | ECDSA on 512-bit curves | secp521r1 and similar |
| `Schnorr256` | Schnorr signatures | 256-bit curve Schnorr |
| `RSASSAPSS` | RSA-SSA-PSS | RSA signature verification with PSS padding |
| `ED256` | EdDSA | 256-bit EdDSA (e.g. Ed25519) |

Example usage with `ECDSA256`:

```solidity
library ECDSA256 {
    function verify(
        EC256.Curve memory ec,        // Curve parameters (a, b, gx, gy, p, n, etc.)
        bytes32 hashedMessage_,
        bytes memory signature_,       // bytes(r) + bytes(s)
        bytes memory pubKey_           // bytes(x) + bytes(y)
    ) internal view returns (bool);
}
```

These libraries are designed for ZKP circuits, identity protocols, and bridge verifiers where specific curves are required. They operate at a lower level than ERC-1271/ERC-7913 and do not provide a unified `isValidSignature` interface.

## 5. Case Study: Coinbase Smart Wallet ERC-1271 (v1.1.0)

The Coinbase Smart Wallet is an ERC-4337-compatible smart account deployed in production. It implements its own `ERC1271.sol`, explicitly credited as "based on Solady's", but with significant architectural deviations. Comparing it to the library implementations reveals the trade-offs a production wallet makes.

### 5.1 Architecture Overview

The wallet is composed of three core contracts:

```
CoinbaseSmartWallet
├── ERC1271 (anti cross-account-replay)
├── MultiOwnable (index-based multi-owner)
├── IAccount (ERC-4337)
├── UUPSUpgradeable (Solady)
└── Receiver (Solady)
```

The `ERC1271` contract provides the anti-replay wrapper. `MultiOwnable` manages owners. `CoinbaseSmartWallet` ties them together and implements `_isValidSignature`.

### 5.2 Anti-Replay Mechanism

Coinbase uses a simple, single-level EIP-712 wrapper with a custom type:

```solidity
bytes32 private constant _MESSAGE_TYPEHASH = keccak256("CoinbaseSmartWalletMessage(bytes32 hash)");

function isValidSignature(bytes32 hash, bytes calldata signature) public view virtual returns (bytes4 result) {
    if (_isValidSignature({hash: replaySafeHash(hash), signature: signature})) {
        return 0x1626ba7e;
    }
    return 0xffffffff;
}

function replaySafeHash(bytes32 hash) public view virtual returns (bytes32) {
    return keccak256(abi.encodePacked("\x19\x01", domainSeparator(), keccak256(abi.encode(_MESSAGE_TYPEHASH, hash))));
}
```

The domain separator includes `address(this)` and `block.chainid`, which prevents cross-account and cross-chain replay.

**Compared to Solady's ERC-7739 approach**, Coinbase's scheme is much simpler but has a key limitation: the original signed content becomes opaque. A wallet UI only sees `CoinbaseSmartWalletMessage(bytes32 hash)` -- the actual data behind `hash` (e.g. a Permit2 approval, an NFT listing) is not visible to the user during signing.

Solady's ERC-7739 `TypedDataSign` workflow preserves the original struct fields in the wallet UI by embedding them in a nested typed data structure, which shows users what they are signing.

| Aspect | Coinbase ERC1271 | Solady ERC1271 |
|--------|------------------|----------------|
| Anti-replay strategy | Simple EIP-712 wrapper | ERC-7739 nested EIP-712 |
| Content readability in wallet UI | Opaque (`bytes32 hash`) | Readable (original struct preserved) |
| Validation pipeline | Single path | 3-strategy (safe caller, nested EIP-712, RPC) |
| ERC-7739 support | No | Yes |
| ERC-6492 unwrapping | No (separate helper contract) | Yes (inline in `_erc1271UnwrapSignature`) |
| RPC off-chain fallback | No | Yes (`tx.gasprice == 0` heuristic) |
| Code complexity | ~90 lines, pure Solidity | ~250 lines, heavy assembly |

### 5.3 Multi-Owner Signature Dispatch

Unlike Solady (single `_erc1271Signer()` returning one address) or OpenZeppelin's `AbstractSigner` hierarchy, Coinbase uses an index-based multi-owner system via `MultiOwnable`:

```solidity
struct SignatureWrapper {
    uint256 ownerIndex;      // Identifies which owner signed
    bytes signatureData;     // The actual signature
}

function _isValidSignature(bytes32 hash, bytes calldata signature) internal view virtual override returns (bool) {
    SignatureWrapper memory sigWrapper = abi.decode(signature, (SignatureWrapper));
    bytes memory ownerBytes = ownerAtIndex(sigWrapper.ownerIndex);

    if (ownerBytes.length == 32) {
        // Ethereum address owner: ECDSA or ERC-1271 via Solady's SignatureCheckerLib
        address owner;
        assembly ("memory-safe") { owner := mload(add(ownerBytes, 32)) }
        return SignatureCheckerLib.isValidSignatureNow(owner, hash, sigWrapper.signatureData);
    }

    if (ownerBytes.length == 64) {
        // P256 public key owner: WebAuthn verification
        (uint256 x, uint256 y) = abi.decode(ownerBytes, (uint256, uint256));
        WebAuthn.WebAuthnAuth memory auth = abi.decode(sigWrapper.signatureData, (WebAuthn.WebAuthnAuth));
        return WebAuthn.verify({challenge: abi.encode(hash), requireUV: false, webAuthnAuth: auth, x: x, y: y});
    }

    revert InvalidOwnerBytesLength(ownerBytes);
}
```

The dispatch logic is:

- **32-byte owner**: Treated as an Ethereum address. Verified with Solady's `SignatureCheckerLib.isValidSignatureNow` (ECDSA + ERC-1271).
- **64-byte owner**: Treated as a P256 public key (x, y). Verified with `WebAuthn.verify` from the `webauthn-sol` library.

This is a two-key-type system, hardcoded in the contract. Adding a new key type (e.g. RSA) would require a contract upgrade.

### 5.4 Comparison with OpenZeppelin's ERC-7913 Approach

OpenZeppelin's `MultiSignerERC7913` solves a similar problem (multi-owner with heterogeneous key types) but with a fundamentally different design:

| Aspect | Coinbase `MultiOwnable` | OpenZeppelin `MultiSignerERC7913` |
|--------|-------------------------|-----------------------------------|
| Owner identifier | Index (`uint256`) | `bytes` (verifier+key) |
| Key types | Hardcoded: address (32B) or P256 (64B) | Any via ERC-7913 verifiers |
| Adding new key types | Requires contract upgrade | Deploy a new verifier contract |
| Threshold | Not implemented (any single owner) | Configurable M-of-N threshold |
| Weighted voting | Not implemented | `MultiSignerERC7913Weighted` |
| Signature format | `SignatureWrapper{ownerIndex, signatureData}` | `abi.encode(signers[], signatures[])` |
| Duplicate detection | N/A (single signer per tx) | O(n) if sorted, O(n^2) otherwise |

### 5.5 Could Coinbase Replace Its ERC1271 with OpenZeppelin or Solady?

**Replacing with Solady's ERC1271 mixin:**

Partially possible. Solady's `ERC1271` provides stronger anti-replay through ERC-7739, and adds ERC-6492 unwrapping, an RPC fallback and a safe caller bypass. However:

- Solady's `_erc1271Signer()` returns a single `address`. Supporting multiple owners of different key types requires overriding `_erc1271IsValidSignatureNowCalldata` with the same kind of dispatch logic Coinbase already has.
- The `MultiOwnable` index-based ownership model has no equivalent in Solady -- it would need to be kept.
- The `SignatureWrapper{ownerIndex}` encoding is specific to the Coinbase architecture and cannot be removed without breaking existing signed messages.

The practical migration would be: inherit Solady's `ERC1271` instead of the custom one, override `_erc1271IsValidSignatureNowCalldata` with the multi-owner dispatch, and gain ERC-7739 for free. The `replaySafeHash` function would no longer be needed as Solady handles anti-replay internally.

**Replacing with OpenZeppelin's approach:**

This would require a deeper re-architecture:

- Replace `MultiOwnable` with `MultiSignerERC7913` (set-based instead of index-based).
- Replace the hardcoded P256/WebAuthn dispatch with `ERC7913WebAuthnVerifier` (deployed once, referenced by all P256 owners).
- Use `AbstractSigner` + `SignerERC7913` instead of the custom `_isValidSignature` override.
- Add `draft-ERC7739Utils` for anti-replay.

The benefit would be extensibility: new key types (RSA, Ed25519, etc.) can be added by deploying verifier contracts without upgrading the wallet. The cost is a fundamentally different signature format (`abi.encode(signers[], signatures[])` instead of `SignatureWrapper{ownerIndex}`), which is not backward-compatible.

**Conclusion:**

Coinbase's ERC-1271 contract is a deliberate simplification. It trades ERC-7739 readability and key-type extensibility for a smaller, more auditable codebase. The wallet already depends on three Solady contracts (`SignatureCheckerLib`, `UUPSUpgradeable`, `Receiver`), so the choice to not use Solady's full ERC-1271 mixin appears intentional -- likely motivated by the desire for a transparent, easy-to-audit anti-replay mechanism. A migration to either Solady's `ERC1271` or OpenZeppelin's `MultiSignerERC7913` is technically feasible but would break backward compatibility with existing signatures.

## 6. Feature Comparison

The table sets the four code bases side by side, one row per feature from the standards summary, the three library sections and the Coinbase case study.

| Feature | OpenZeppelin | Solady | Coinbase Smart Wallet | Solidity-lib |
|---------|--------------|--------|-----------------------|--------------|
| ECDSA (secp256k1) | `ECDSA.recover` | assembly `ecrecover` | Via Solady `SignatureCheckerLib` | N/A (uses OZ) |
| ERC-1271 verification | `isValidERC1271SignatureNow` | `isValidERC1271SignatureNow` | N/A (is a wallet, not a verifier lib) | Not implemented |
| ERC-1271 implementation (for wallets) | via `Account` + `AbstractSigner` | `ERC1271` mixin | Custom `ERC1271` + `MultiOwnable` | Not implemented |
| Anti-replay mechanism | `draft-ERC7739Utils` | ERC-7739 built-in | Simple EIP-712 wrapper (opaque) | Not implemented |
| ERC-7913 verification | `isValidSignatureNow(bytes, ...)` | Not implemented | Not implemented | Not implemented |
| ERC-7913 signer contracts | `SignerERC7913`, `MultiSignerERC7913`, Weighted | Not implemented | Not implemented | Not implemented |
| ERC-7913 verifiers | P256, RSA, WebAuthn | Not implemented | Not implemented | Not implemented |
| Multi-owner support | `MultiSignerERC7913` (set-based) | Single signer | `MultiOwnable` (index-based) | Not implemented |
| WebAuthn / P256 | Via `ERC7913WebAuthnVerifier` | `WebAuthn.sol` | Built-in via `webauthn-sol` | Not implemented |
| EIP-2098 compact signatures | Supported | Native (64/65-byte auto-detect) | Via Solady | N/A |
| ERC-6492 (counterfactual) | Not implemented | `isValidERC6492SignatureNow` | Helper contract (`ERC1271InputGenerator`) | Not implemented |
| ERC-7739 (nested EIP-712) | `draft-ERC7739Utils` | Built into `ERC1271` | Not implemented | Not implemented |
| Batch signature verification | `areValidSignaturesNow` | Not implemented | Not implemented | Not implemented |
| Custom curves (P256, RSA, etc.) | Via verifiers (`P256.sol`, `RSA.sol`) | `P256.sol`, `WebAuthn.sol` | P256 only (via WebAuthn) | `ECDSA256`, `ECDSA384`, `ECDSA512`, `Schnorr256`, `RSASSAPSS`, `ED256` |
| Assembly optimization | Partial (ERC-1271 call) | Full | Minimal (Solady deps only) | Pure Solidity |

## 7. Architecture Comparison

### 7.1 OpenZeppelin: Layered and Modular

```
SignatureChecker (library)
├── ECDSA.tryRecover (EOA)
├── IERC1271.isValidSignature (contract wallet)
└── IERC7913SignatureVerifier.verify (non-address key)

AbstractSigner (abstract)
├── SignerECDSA
├── SignerERC7913
├── SignerP256 / SignerRSA / SignerWebAuthn
├── MultiSignerERC7913
└── MultiSignerERC7913Weighted
```

Each layer is independent. `SignatureChecker` is a stateless library. Signer contracts are pluggable into `Account`. Verifiers are standalone deployments.

### 7.2 Solady: Flat and Gas-Optimized

```
SignatureCheckerLib (library)
├── ECDSA ecrecover (EOA, in assembly)
├── ERC-1271 staticcall (contract wallet, in assembly)
└── ERC-6492 wrapper (counterfactual, in assembly)

ERC1271 (abstract mixin)
├── Safe caller bypass
├── Nested EIP-712 (ERC-7739)
└── RPC fallback (personal_sign)
```

Everything is assembly. No ERC-7913 layer exists.

### 7.3 Solidity-lib: Cryptographic Primitives

```
ECDSA256 / ECDSA384 / ECDSA512 (libraries)
├── EC256.Curve parameterized verification
└── Shamir's trick for efficient multi-scalar multiplication

Schnorr256 / RSASSAPSS / ED256 (libraries)
└── Independent algorithm implementations
```

No signature routing or ERC-1271 integration. These are building blocks for custom verification logic.

## 8. Gas Considerations

**OpenZeppelin SignatureChecker**:
- ERC-1271 call uses assembly for the `staticcall` to minimize overhead.
- ERC-7913 routing adds one `staticcall` and ABI decoding.
- `areValidSignaturesNow` uses O(n) duplicate detection when signers are sorted.

**Solady SignatureCheckerLib**:
- Full assembly minimizes gas for ECDSA + ERC-1271 paths.
- EIP-2098 compact signatures save 1 byte of calldata (significant on L2s).
- `calldata` variants avoid memory copies.
- ERC-6492 adds a `call` to a verifier contract (non-`view`).

**Solidity-lib ECDSA256**:
- Pure Solidity with `Math.invModPrime` and Shamir's trick.
- Heavier gas cost due to modular arithmetic on arbitrary curves.
- Designed for correctness on exotic curves, not gas minimization for secp256k1.

## 9. Security Considerations

Signature verification is a security-critical operation. Several cross-cutting concerns apply regardless of library choice:

- **Anti-replay across accounts**: When a single EOA key controls multiple smart contract wallets (common with EIP-7702), any signature valid for one account must not be replayable on another. Both Solady and OpenZeppelin address this with ERC-7739, which binds the signature to the account's full EIP-712 domain **and** the calling application's domain separator. Coinbase's `CoinbaseSmartWalletMessage` wrapper provides weaker protection: it binds to the account's domain but does not preserve the application's typed data structure.
- **`staticcall` for ERC-1271**: Both OpenZeppelin and Solady use `staticcall` when invoking `isValidSignature` on external contracts, preventing state modifications during verification. This is essential to block reentrancy attacks that could exploit the verification flow.
- **Signature malleability**: ERC-2098 compact signatures (Solady) normalize `s` values, mitigating ECDSA malleability. OpenZeppelin's `ECDSA.tryRecover` also rejects non-canonical `s` values. When using Solidity-lib's generic curve libraries, developers must ensure their curve parameters and verification logic handle malleability explicitly.
- **ERC-7913 verifier trust**: OpenZeppelin's ERC-7913 pattern routes verification to the contract at `address(bytes20(signer))`. A compromised or malicious verifier contract can accept any signature. The verifier address is encoded in the signer bytes, so signer registration must be carefully controlled in multi-signature schemes.
- **Off-chain vs on-chain verification**: Solady's RPC-mode fallback (`tx.gasprice == 0` heuristic) allows signature validation during `eth_call` even when nested EIP-712 wrapping is not used. This heuristic is not fully reliable and should not be the sole basis of a security-critical decision.

## 10. When to Use Each

**Choose OpenZeppelin when:**

- You need ERC-7913 support (non-address keys: P256 passkeys, RSA, WebAuthn).
- You are building a multi-signature wallet with threshold or weighted governance.
- You need ready-to-deploy verifier contracts for standard key types.
- Maximum standards compliance and auditability matter.

**Choose Solady when:**

- Gas cost is the primary concern (L2 calldata savings, high-volume verification).
- You need ERC-6492 counterfactual signature verification.
- You need ERC-7739 nested EIP-712 for phishing protection in smart wallets.
- ERC-1271 + ECDSA coverage is sufficient (no ERC-7913 requirement).

**Choose Solidity-lib when:**

- You need signature verification on non-standard curves (secp384r1, secp521r1, brainpool).
- You are building ZKP circuits, identity protocols, or Bitcoin/cross-chain bridges.
- You need Schnorr, EdDSA, or RSA-PSS verification at the Solidity level.
- You will build your own routing logic on top of the primitives.

## Conclusion

The four code bases answer different questions about signatures: OpenZeppelin covers the whole ERC-1271 and ERC-7913 stack, Solady optimises ERC-1271 verification, Coinbase shows a production wallet's own choices, and Solidity-lib supplies curve-level primitives.

- **OpenZeppelin** is the only library of the four that implements the full ERC-1271 + ERC-7913 stack, including signer management, multi-signature with thresholds and weights, and pre-built verifiers for P256, RSA, and WebAuthn.
- **Solady** focuses on gas-optimized ERC-1271 verification written in assembly, with ERC-6492 and ERC-7739, but does not support ERC-7913.
- **The Coinbase Smart Wallet** shows what a production ERC-1271 implementation looks like: a deliberate simplification over Solady's full ERC-7739 approach, trading content readability for auditability, with key types fixed at an address or a P256 key, while reusing Solady's `SignatureCheckerLib` for the cryptographic verification.
- **Solidity-lib** takes a different path, providing low-level cryptographic primitives for exotic curves rather than standard-based signature routing.
- **Migration** of the Coinbase wallet to either Solady's mixin or OpenZeppelin's `MultiSignerERC7913` is technically feasible, but it would break backward compatibility with existing signatures.

The choice depends on what the project needs:

- ERC-7913 multi-key support: OpenZeppelin;
- gas-minimal ERC-1271 verification: Solady;
- a production-tested multi-owner wallet pattern: Coinbase;
- custom-curve cryptography: Solidity-lib.

The diagram summarises that choice: each need on the left leads to the code base that covers it and to what that code base does not provide.

```mermaid
flowchart LR
    Q["What does the project need?"]
    Q --> N1["ERC-7913 multi-key support"]
    Q --> N2["Gas-minimal ERC-1271 verification"]
    Q --> N3["Multi-owner wallet pattern"]
    Q --> N4["Custom-curve cryptography"]
    N1 --> OZ["OpenZeppelin: SignatureChecker, signers, P256, RSA and WebAuthn verifiers"]
    N2 --> SO["Solady: assembly, ERC-6492, ERC-7739"]
    N3 --> CB["Coinbase Smart Wallet: index-based owners, address or P256 key"]
    N4 --> SL["Solidity-lib: ECDSA on 256, 384 and 512-bit curves, Schnorr, RSA-PSS, EdDSA"]
    OZ --> L1["No ERC-6492"]
    SO --> L2["No ERC-7913"]
    CB --> L3["Opaque EIP-712 wrapper, new key type needs an upgrade"]
    SL --> L4["No ERC-1271 or ERC-7913 interface"]
```

![Mindmap of signature verification across OpenZeppelin, Solady, Coinbase Smart Wallet and Solarity solidity-lib, covering their checker libraries, signer contracts, verifiers and missing standards]({{site.url_complet}}/assets/article/blockchain/ethereum/solidity/solidity-contract-signatre-lib-mindmap.png)

## Annex

### Key Terms

The table defines the terms the comparison uses, from the base mechanisms to the library-specific components.

| Term | Definition |
|------|------------|
| **EOA** | An externally owned account, controlled by a private key; its signatures are checked with `ecrecover`. |
| **`ecrecover`** | The EVM precompile that returns the address that produced a secp256k1 ECDSA signature over a hash. |
| **ERC-191** | The signed-data format `0x19 <version byte> <version-specific data> <data to sign>`, which keeps signed data distinct from a transaction. |
| **EIP-712 domain separator** | A hash of the chain ID, contract address, name, version and salt that binds a typed-data signature to one application and chain. |
| **ERC-1271** | The standard `isValidSignature(bytes32, bytes)` function through which a contract says whether a signature is valid on its behalf. |
| **Magic value** | The value `0x1626ba7e`, the selector of `isValidSignature`, which an ERC-1271 contract returns for a valid signature. |
| **ERC-7913 signer** | A `bytes` value `verifier || key`: 20 bytes for the verifier contract's address followed by the public key material. |
| **ERC-7913 verifier** | A stateless contract exposing `verify(key, hash, signature)` that checks every key of one type, such as P256 or RSA. |
| **ERC-7739 defensive rehashing** | Wrapping the hash in a nested EIP-712 structure (`TypedDataSign` or `PersonalSign`) that includes the account's own domain, so a signature is bound to one account and stays readable in wallet UIs. |
| **Cross-account replay** | Reuse of a signature made for one smart account against another account owned by the same key, possible when the signed hash does not include the account address. |
| **ERC-6492** | A wrapper with deployment data and a 32-byte `0x6492...6492` suffix that lets a verifier deploy a counterfactual account before running the ERC-1271 check. |
| **ERC-2098 compact signature** | A 64-byte secp256k1 signature that stores `yParity` in the top bit of `s`, instead of the 65-byte `(r, s, v)` form. |
| **Safe caller** | In Solady's `ERC1271`, a known caller such as `MulticallerWithSigner` for which the hash is validated directly, without nested EIP-712. |
| **RPC fallback** | Solady's validation path for `personal_sign` and `eth_signTypedData_v4` during off-chain calls, detected with the `tx.gasprice == 0` heuristic. |
| **`AbstractSigner`** | OpenZeppelin's abstract base whose `_rawSignatureValidation` each signer contract (ECDSA, P256, RSA, WebAuthn, ERC-7913, multi-signer) implements. |
| **`MultiOwnable`** | The Coinbase Smart Wallet's owner registry, which stores owners by index as 32-byte addresses or 64-byte P256 keys. |
| **`SignatureWrapper`** | The Coinbase signature format `{ownerIndex, signatureData}`, which names the owner that signed. |

## Frequently Asked Questions

**Q: What does ERC-1271 allow that `ecrecover` alone cannot do?**

`ecrecover` only proves that a private key signed a hash, and a contract has no private key. ERC-1271 lets a contract answer the question itself through `isValidSignature(hash, signature)`, returning `0x1626ba7e` when the signature is valid, with any scheme it chooses, such as ECDSA, multisig or BLS, and any validation logic, such as a time- or role-based rule. The call is `view`, so a verifier can reach EOAs and contract wallets through one path.

**Q: How does an ERC-7913 signer tell the verifier which code to run?**

The signer is a `bytes` value whose first 20 bytes are a verifier contract's address and whose remaining bytes are the public key. OpenZeppelin's `SignatureChecker` routes on its length:

- fewer than 20 bytes: verification fails;
- exactly 20 bytes: the signer is an address, checked with ECDSA or ERC-1271;
- more than 20 bytes: the library calls `verify(key, hash, signature)` on the verifier with `staticcall` and accepts only the `verify` selector as the return value.

**Q: Coinbase's wrapper and ERC-7739 both stop cross-account replay. What is the difference?**

Both bind the signature to the account: Coinbase hashes the original hash into `CoinbaseSmartWalletMessage(bytes32 hash)` under a domain separator that includes `address(this)` and `block.chainid`, and ERC-7739 nests the original hash in a `TypedDataSign` structure under the account's EIP-712 domain.

The difference is what the user sees when signing. With the Coinbase wrapper the wallet UI shows only an opaque `bytes32`, so a Permit2 approval or an NFT listing behind it is not visible. ERC-7739 keeps the application's original struct fields in the nested typed data, so the UI can display them.

**Q: Why would adding RSA owners to the Coinbase Smart Wallet need an upgrade, when an OpenZeppelin `MultiSignerERC7913` wallet would not?**

The Coinbase wallet dispatches on the owner's length in its own code: 32 bytes is an address, 64 bytes is a P256 key, anything else reverts. A new key type means new code, hence a new implementation behind the UUPS proxy. In OpenZeppelin's design the key type is chosen by the verifier address inside the signer bytes, so supporting RSA means deploying, or reusing, an RSA verifier and registering the signer.

**Q: Can Solidity-lib replace `SignatureChecker` in a smart account?**

Not directly. Solidity-lib implements neither ERC-1271 nor ERC-7913 and offers no `isValidSignature` routing; it provides verification for ECDSA on 256, 384 and 512-bit curves, Schnorr, RSA-PSS and EdDSA. A project that needs one of those schemes would build its own routing on top, for example as the code inside an ERC-7913 verifier.

**Q: A project wants passkey owners and signatures from accounts that are not yet deployed. What does the comparison suggest?**

No single code base covers both through the standard interfaces in the versions compared:

- **OpenZeppelin v5.5.0** has the P256 and WebAuthn ERC-7913 verifiers but no ERC-6492 implementation.
- **Solady v0.1.26** has its own ERC-6492 check and its own P256 and WebAuthn libraries, but no ERC-7913 layer.
- **Coinbase Smart Wallet v1.1.0** verifies WebAuthn owners itself and handles ERC-6492 through a separate helper contract.

A project could therefore take OpenZeppelin's verifiers for the owners and Solady's ERC-6492 check on the verifying side, or accept Solady's flatter model without ERC-7913.

**Q: Why does the ERC-7913 verifier have to be trusted?**

The library calls whatever contract sits at the first 20 bytes of the signer. A compromised or malicious verifier can return the success value for any signature, so whoever can register a signer in a multi-signature scheme decides which verification code runs. Registration of signers, and therefore of verifier addresses, must be controlled.

## Gaps

The points below are not settled by the article or its cited sources and are worth checking before relying on it.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| No commit is recorded for Coinbase Smart Wallet v1.1.0, and every source link points to `master` or `main` rather than the commits in the Scope table. | The code shown may differ from the code the links open today. | The files at commits `fcbae539` (OpenZeppelin), `acd959aa` (Solady), `783a334b` (Solidity-lib) and the v1.1.0 release of [Coinbase Smart Wallet](https://github.com/coinbase/smart-wallet/blob/main/src/ERC1271.sol). |
| The status and dates in the standards tables carry no date of reading. They were re-checked against the ethereum/ERCs repository on 22 December 2026 and still hold: ERC-1271, ERC-6492, ERC-2098, EIP-712 and ERC-7913 are Final, ERC-7739 is Draft. | An EIP's status changes, so the tables may go stale again. | The headers of [ERC-7739](https://eips.ethereum.org/EIPS/eip-7739) and [ERC-7913](https://eips.ethereum.org/EIPS/eip-7913), accessed 2026-12-29. |
| Section 9 says ERC-2098 compact signatures in Solady "normalize `s` values". This is wrong: Solady's `SignatureCheckerLib` and `ECDSA` state that they do not check whether a signature is non-malleable, and a 65-byte signature with a high `s` is passed to the `ecrecover` precompile, which accepts it (EIP-2). ERC-2098 is only an encoding that stores `yParity` in the top bit of `s`; it does not reject high-`s` signatures in the 65-byte form. OpenZeppelin's `ECDSA.tryRecover` does reject `s` above half the curve order. | Code that needs one signature per message, such as a signature-keyed replay guard, must use a nonce or Solady's `canonicalHash` with Solady, and cannot rely on the library. | [Solady `SignatureCheckerLib.sol`](https://github.com/vectorized/solady/blob/main/src/utils/SignatureCheckerLib.sol) and [`ECDSA.sol`](https://github.com/vectorized/solady/blob/main/src/utils/ECDSA.sol), main branch, accessed 2026-12-29; [EIP-2](https://eips.ethereum.org/EIPS/eip-2), created 2015-11-15, accessed 2026-12-29. |
| The gas section is qualitative: no measurement compares the libraries. | Statements such as "heavier gas cost" cannot be checked or sized. | A gas benchmark of the ECDSA, ERC-1271 and ERC-7913 paths at the versions of the Scope table. |
| The motive given for Coinbase's simplified ERC-1271 ("likely motivated by" auditability) is an inference. | The design reason may differ from the one suggested. | The design notes and audit reports of the [Coinbase Smart Wallet repository](https://github.com/coinbase/smart-wallet/blob/main/src/CoinbaseSmartWallet.sol), not opened for this article. |
| The reliability limits of Solady's `tx.gasprice == 0` RPC heuristic are stated without detail; the earlier pointer to a separate analysis was not a public document. | A reader cannot tell when the heuristic fails. | The comments around the RPC path in [Solady ERC1271](https://github.com/vectorized/solady/blob/main/src/accounts/ERC1271.sol). |
| "OpenZeppelin does not currently provide an ERC-6492 implementation" was written for v5.5.0. It still holds for v5.7.0 (29 July 2026): no contract in that release mentions ERC-6492. | A later release may change the feature table and the FAQ answer on counterfactual accounts. | The [OpenZeppelin Contracts releases](https://github.com/OpenZeppelin/openzeppelin-contracts/releases), accessed 2026-12-29. |
| The claim that one EOA key controlling several smart wallets is "common with EIP-7702" has no source. | It is the premise of the anti-replay discussion in section 9. | The rationale and security sections of [ERC-7739](https://eips.ethereum.org/EIPS/eip-7739). |
| The prerequisites were added from general knowledge. `STATICCALL`, the `CREATE2` address formula and the precompile's acceptance of high-`s` signatures were later checked against their EIPs; the WebAuthn and UUPS summaries were not. | The WebAuthn and UUPS points carry no source. | [EIP-214](https://eips.ethereum.org/EIPS/eip-214), [EIP-1014](https://eips.ethereum.org/EIPS/eip-1014) and [EIP-2](https://eips.ethereum.org/EIPS/eip-2), accessed 2026-12-29; ERC-1822 (UUPS) and the W3C WebAuthn specification, not linked here. |

## References

### Standards

- [ERC-191: Signed Data Standard](https://eips.ethereum.org/EIPS/eip-191)
- [EIP-712: Typed Structured Data Hashing and Signing](https://eips.ethereum.org/EIPS/eip-712)
- [ERC-1271: Standard Signature Validation Method for Contracts](https://eips.ethereum.org/EIPS/eip-1271)
- [ERC-2098: Compact Signature Representation](https://eips.ethereum.org/EIPS/eip-2098)
- [ERC-6492: Signature Validation for Predeploy Contracts](https://eips.ethereum.org/EIPS/eip-6492)
- [ERC-7739: Readable Typed Signatures for Smart Accounts](https://eips.ethereum.org/EIPS/eip-7739)
- [ERC-7913: Signature Verifiers](https://eips.ethereum.org/EIPS/eip-7913)

### Library Source Code

- [OpenZeppelin SignatureChecker](https://github.com/OpenZeppelin/openzeppelin-contracts/blob/master/contracts/utils/cryptography/SignatureChecker.sol)
- [OpenZeppelin AbstractSigner](https://github.com/OpenZeppelin/openzeppelin-contracts/blob/master/contracts/utils/cryptography/signers/AbstractSigner.sol)
- [Solady SignatureCheckerLib](https://github.com/vectorized/solady/blob/main/src/utils/SignatureCheckerLib.sol)
- [Solady ERC1271](https://github.com/vectorized/solady/blob/main/src/accounts/ERC1271.sol)
- [Coinbase Smart Wallet ERC1271](https://github.com/coinbase/smart-wallet/blob/main/src/ERC1271.sol)
- [Coinbase Smart Wallet CoinbaseSmartWallet](https://github.com/coinbase/smart-wallet/blob/main/src/CoinbaseSmartWallet.sol)
- [Solarity ECDSA256](https://github.com/dl-solarity/solidity-lib/blob/main/contracts/libs/crypto/ECDSA256.sol)

### Related articles

- [Overview of ECDSA - Elliptic Curve Digital Signature Algorithm]({{site.url_complet}}/2024/10/23/ecdsa-overview/)
- [OpenZeppelin ERC-4337 Account contract Overview]({{site.url_complet}}/2025/12/13/erc4337-oz-account/)
- [ERC-4337: Account Abstraction Using Alt Mempool]({{site.url_complet}}/2025/05/02/erc-4337-overview/)
- [EIP-7702 Smart Wallet Security: Threat Model and Attack Surface Analysis]({{site.url_complet}}/2026/02/17/eip-7702-security-threat-model/)
- [Nonce Management and CREATE2 in ERC-4337 Smart Wallets]({{site.url_complet}}/2026/02/17/nonce-management-create2-smart-wallets-erc4337/)
- [Three Vulnerabilities from the OpenZeppelin Stellar Contracts Audits]({{site.url_complet}}/2026/07/10/stellar-soroban-vulnerabilities-audit/)
- [How Alchemy Implements Smart Wallets and Account Abstraction]({{site.url_complet}}/2026/07/30/alchemy-smart-wallet-account-abstraction/)
- [Inside Circle's UpgradableMSCA — A Modular Smart Contract Account Under ERC-6900]({{site.url_complet}}/2026/09/09/circle-upgradable-msca-erc6900/)
- [Across Protocol - How an Intent Bridge Settles Through UMA]({{site.url_complet}}/2026/11/23/across-protocol-intent-bridge/)
