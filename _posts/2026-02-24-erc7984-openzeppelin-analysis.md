---
layout: post
title: Technical Analysis of the OpenZeppelin ERC-7984 Implementation
date: 2026-02-24
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: blockchain solidity cryptography zama
tags: blockchain fhe erc7984 openzeppelin confidential-token zama
description: "How the OpenZeppelin ERC-7984 confidential token works on the Zama FHEVM: encrypted accounting, FHESafeMath, ACL grants, operators, disclosure and extensions."
image: /assets/article/blockchain/zamafhe/openzeppelin_confidential_token_mindmap.png
isMath: false
isMermaid: true
---

ERC-7984 is OpenZeppelin's draft standard for a Confidential Fungible Token built on the Zama FHEVM. 

Unlike ERC-20, where all balances and transfer amounts are public state, ERC-7984 stores every balance and amount as a `euint64`, an encrypted 64-bit integer managed by a coprocessor network. 

This article provides a detailed analysis of the reference implementation found in the `openzeppelin-confidential-contracts` library (v0.3.0), covering the core accounting logic, the safety arithmetic library, the ACL access pattern, the operator system, the disclosure mechanism, and the available extensions.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes the reader knows ERC-20 and Solidity, and uses the following mechanisms without deriving them:

- **FHE in the Zama FHEVM.** Fully homomorphic encryption lets a computation run on encrypted values and return an encrypted result. In the FHEVM, a contract handles references to ciphertexts and calls the `FHE` library, while the coprocessor network evaluates the operations off-chain; the site's article on the [Zama FHEVM architecture]({{site.url_complet}}/2026/09/18/zama-fhevm-architecture-components-trust-model/) describes the components.
- **The ACL contract.** The FHEVM keeps an on-chain access control list that records which addresses may use or decrypt each ciphertext handle. `FHE.allow` adds a permanent entry, and a transient permission lasts only for the current transaction ([Zama ACL documentation](https://docs.zama.org/protocol/solidity-guides/smart-contract/acl)).
- **Encrypted inputs and their proof.** A user who submits a new encrypted amount sends an `externalEuint64` together with an input proof. The coprocessors check the zero-knowledge proof of knowledge (ZKPoK) off-chain and sign the resulting handles; on-chain, `FHE.fromExternal` checks those signatures, which bind the input to the user and the contract. See [Zero-Knowledge Proofs in the Zama Protocol]({{site.url_complet}}/2026/07/24/zero-knowledge-proofs-zama-protocol/).
- **Decryption through the KMS.** No contract can decrypt a value itself. Decryption is performed off-chain by Zama's threshold key management service (KMS), a set of nodes none of which holds the whole key, and the result comes back signed by enough KMS nodes; `FHE.checkSignatures` checks those signatures in the disclosure flow. The signatures attest that the KMS nodes agreed on the result, not that the decryption is mathematically proven correct.
- **The ERC-20 `_update` hook.** OpenZeppelin's ERC-20 implementation routes minting, burning and transfers through one internal `_update` function, with `address(0)` as the source of a mint and the destination of a burn; extensions add their checks by overriding it.
- **Transfer-and-call.** [ERC-1363](https://eips.ethereum.org/EIPS/eip-1363) defines a transfer followed by a call to a hook on the recipient contract, which can accept or reject the tokens.

## Background and Scope

The implementation resides under `contracts/token/ERC7984/` and comprises:

| File | Role |
|------|------|
| `ERC7984.sol` | Core contract |
| `utils/ERC7984Utils.sol` | Transfer-and-call callback utility |
| `utils/FHESafeMath.sol` | Overflow-safe FHE arithmetic |
| `extensions/ERC7984ObserverAccess.sol` | Per-account observer slot |
| `extensions/ERC7984Freezable.sol` | Confidential partial freeze |
| `extensions/ERC7984Restricted.sol` | Cleartext transfer restrictions |
| `extensions/ERC7984Rwa.sol` | Pre-assembled RWA token with compliance features |
| `extensions/ERC7984Omnibus.sol` | Omnibus settlement with encrypted sub-accounts |
| `extensions/ERC7984Votes.sol` | Governance voting extension |

The analysis focuses on the first six files and the RWA bundle. All FHE types (`euint64`, `ebool`, `externalEuint64`) are provided by the `@fhevm/solidity` library.

---

## Storage Model

The core state of `ERC7984` is deliberately minimal:

```solidity
mapping(address holder => euint64) private _balances;
mapping(address holder => mapping(address spender => uint48)) private _operators;
euint64 private _totalSupply;
```

Three design decisions are worth noting immediately.

**Encrypted balances, cleartext operators.** Balances are encrypted (`euint64`) but operator expiration timestamps are stored as plain `uint48`. The delegation relationship itself (who may spend on whose behalf, until when) is fully visible on-chain. Only the transferred amount is hidden.

**uint64 cap.** `euint64` has a maximum representable value of approximately 18.4 × 10¹⁸. With the recommended 6 decimals (rather than 18), the maximum realistic total supply is approximately 18.4 trillion tokens. The standard mandates 6 decimals by default:

```solidity
function decimals() public view virtual returns (uint8) {
    return 6;
}
```

This is a deliberate trade-off between supply range and FHE circuit complexity. Using 18 decimals would limit a token to roughly 18 units at full precision.

**Handle semantics.** A `euint64` value is not the ciphertext itself: it is a 32-byte pointer (a *ciphertext handle*) referencing an encrypted value managed off-chain by the coprocessor network. Every arithmetic operation produces a new handle; the old handle is not automatically invalidated. This staleness property has important implications for ACL management, discussed below.

---

## The `_update` Function

All state-changing operations, namely mint, burn and transfer, converge into a single internal function:

```solidity
function _update(address from, address to, euint64 amount) internal virtual returns (euint64 transferred)
```

The `from == address(0)` and `to == address(0)` conventions mirror the ERC-20 pattern: minting routes through `address(0)` as source, burning routes through `address(0)` as destination.

### Phase 1 — Debit

```solidity
if (from == address(0)) {
    (success, ptr) = FHESafeMath.tryIncrease(_totalSupply, amount);
    FHE.allowThis(ptr);
    _totalSupply = ptr;
} else {
    euint64 fromBalance = _balances[from];
    require(FHE.isInitialized(fromBalance), ERC7984ZeroBalance(from));
    (success, ptr) = FHESafeMath.tryDecrease(fromBalance, amount);
    FHE.allowThis(ptr);
    FHE.allow(ptr, from);
    _balances[from] = ptr;
}
```

For a transfer or burn, `FHESafeMath.tryDecrease` attempts to subtract `amount` from `fromBalance` and returns an encrypted boolean `success`. The new balance handle `ptr` is immediately stored and ACL-granted to the contract and to `from`. The decrement happens unconditionally at the FHE level, and the success flag is only used in the next phase to determine the actual transferred amount.

Note the cleartext guard: `require(FHE.isInitialized(fromBalance))`. This is the only plaintext check in the function. It verifies that the sender has ever received tokens; it does not reveal whether the balance is sufficient. An account that has received and then spent all its tokens still has an initialized handle, and `tryDecrease` will correctly compute `success = false` in the FHE domain.

### Phase 2 — Compute Actual Transfer Amount

```solidity
transferred = FHE.select(success, amount, FHE.asEuint64(0));
```

`FHE.select` is an encrypted conditional (a multiplexer). Since `success` is an `ebool`, this operation is performed homomorphically: the result is a new ciphertext whose plaintext is either `amount` or `0`, but no observer, including the chain itself, can tell which case was taken. This is the mechanism by which insufficient-balance transfers silently transfer zero without revealing the balance state.

### Phase 3 — Credit

```solidity
if (to == address(0)) {
    ptr = FHE.sub(_totalSupply, transferred);
    FHE.allowThis(ptr);
    _totalSupply = ptr;
} else {
    ptr = FHE.add(_balances[to], transferred);
    FHE.allowThis(ptr);
    FHE.allow(ptr, to);
    _balances[to] = ptr;
}
```

For a burn (`to == address(0)`), the total supply is decremented by `transferred`, not by `amount`. This preserves the supply invariant: if the debit failed (insufficient balance), `transferred` is `0`, and the supply is unchanged. For a transfer or mint, the recipient's balance is incremented by `transferred`.

Note that for burns, `FHE.sub` is used rather than `FHESafeMath.tryDecrease`. This is safe because `transferred <= fromBalance` is guaranteed by construction: the debit phase already ensured the sender's balance was decremented by at most `amount`, and `transferred <= amount`.

### Phase 4 — ACL Grants

```solidity
if (from != address(0)) FHE.allow(transferred, from);
if (to != address(0)) FHE.allow(transferred, to);
FHE.allowThis(transferred);
emit ConfidentialTransfer(from, to, transferred);
```

Both participants are granted permanent ACL access to the `transferred` ciphertext. This allows them to later request decryption of the actual transferred amount, which is useful for the sender to confirm that the transfer was effective and for the recipient to verify receipt.

`FHE.allow()` is permanent and irrevocable. Once a handle has been allowed to an address, that permission cannot be withdrawn. This is a protocol-level constraint of the Zama ACL system, not a choice of the implementation.

---

## FHESafeMath

The `FHESafeMath` library provides four operations, `tryIncrease`, `tryDecrease`, `tryAdd` and `trySub`, each returning `(ebool success, euint64 result)`.

### Overflow Detection via Wrapping Arithmetic

Standard FHE arithmetic wraps on overflow (modular `uint64`). FHESafeMath detects overflow by exploiting this property:

```solidity
function tryIncrease(euint64 oldValue, euint64 delta) internal returns (ebool success, euint64 updated) {
    if (!FHE.isInitialized(oldValue)) {
        return (FHE.asEbool(true), delta);
    }
    euint64 newValue = FHE.add(oldValue, delta);
    success = FHE.ge(newValue, oldValue);
    updated = FHE.select(success, newValue, oldValue);
}
```

After addition, if `newValue >= oldValue`, no overflow occurred. If `newValue < oldValue`, the addition wrapped around and the result is discarded in favor of the original `oldValue`. All comparisons are encrypted and do not reveal the magnitude of any value.

### Underflow Detection

```solidity
function tryDecrease(euint64 oldValue, euint64 delta) internal returns (ebool success, euint64 updated) {
    if (!FHE.isInitialized(oldValue)) {
        if (!FHE.isInitialized(delta)) {
            return (FHE.asEbool(true), oldValue);
        }
        return (FHE.eq(delta, 0), FHE.asEuint64(0));
    }
    success = FHE.ge(oldValue, delta);
    updated = FHE.select(success, FHE.sub(oldValue, delta), oldValue);
}
```

`FHE.ge(oldValue, delta)` computes `success` as an encrypted boolean indicating whether subtraction is safe. The result is selected homomorphically. One edge case is notable: if `oldValue` is uninitialized but `delta` is initialized, the function returns `success = (delta == 0)`. This means attempting to transfer a non-zero amount from an uninitialized balance is treated as a failure, consistent with the zero-balance guard in `_update`.

---

## Dual-Overload Transfer Pattern

Every public transfer function exists in two variants: one accepting `externalEuint64` with an accompanying ZKPoK, and one accepting a pre-existing `euint64` handle.

```solidity
// Variant 1: Encrypted input with proof
function confidentialTransfer(address to, externalEuint64 encryptedAmount, bytes calldata inputProof)
    public virtual returns (euint64) {
    return _transfer(msg.sender, to, FHE.fromExternal(encryptedAmount, inputProof));
}

// Variant 2: Existing handle (caller must have ACL access)
function confidentialTransfer(address to, euint64 amount) public virtual returns (euint64) {
    require(FHE.isAllowed(amount, msg.sender), ERC7984UnauthorizedUseOfEncryptedAmount(amount, msg.sender));
    return _transfer(msg.sender, to, amount);
}
```

`FHE.fromExternal` validates the ZKPoK and converts the external ciphertext into an internal `euint64` handle, granting transient ACL access to `msg.sender` and the contract. The second variant requires the caller to already hold ACL access, enforced via the cleartext `FHE.isAllowed()` check. The handle itself is not decrypted during this check.

This dual-overload pattern appears across all eight transfer functions and the mint/burn functions in derived contracts, creating a consistent API surface.

---

## Operator System

Unlike ERC-20 allowances (amount-bounded, infinite time), the ERC-7984 operator system is time-bounded and amount-unlimited:

```solidity
mapping(address holder => mapping(address spender => uint48)) private _operators;

function isOperator(address holder, address spender) public view virtual returns (bool) {
    return holder == spender || block.timestamp <= _operators[holder][spender];
}
```

An operator is either the account itself or an address whose expiration timestamp has not passed. There is no per-amount limit: an approved operator may transfer any amount during the approval window. This is a deliberate design decision that simplifies the FHE accounting: FHE comparison against an allowance would require additional encrypted operations.

The trade-off is significant for users: granting operator access grants full control over the holder's balance for the duration of the approval. Contracts integrating ERC-7984 should communicate this clearly to users.

---

## Disclosure Mechanism

Two functions support voluntary disclosure of encrypted amounts:

```solidity
function requestDiscloseEncryptedAmount(euint64 encryptedAmount) public virtual {
    require(FHE.isAllowed(encryptedAmount, msg.sender), ...);
    FHE.makePubliclyDecryptable(encryptedAmount);
    emit AmountDiscloseRequested(encryptedAmount, msg.sender);
}

function discloseEncryptedAmount(euint64 encryptedAmount, uint64 cleartextAmount, bytes calldata decryptionProof) public virtual {
    bytes32[] memory handles = new bytes32[](1);
    handles[0] = euint64.unwrap(encryptedAmount);
    bytes memory cleartextMemory = abi.encode(cleartextAmount);
    FHE.checkSignatures(handles, cleartextMemory, decryptionProof);
    emit AmountDisclosed(encryptedAmount, cleartextAmount);
}
```

`requestDiscloseEncryptedAmount` marks a handle as publicly decryptable, after which any off-chain party can request its plaintext from the KMS without holding ACL access. `discloseEncryptedAmount` finalizes the process by verifying the decryption proof on-chain and emitting the cleartext value.

These functions implement the complete two-phase public decryption flow (request → KMS → verify) within the token contract itself, without requiring any external callback infrastructure.

---

## Transfer-and-Call

The `_transferAndCall` pattern extends the ERC-1363 receiver interface to the FHE domain:

```solidity
function _transferAndCall(address from, address to, euint64 amount, bytes calldata data)
    internal returns (euint64 transferred) {
    euint64 sent = _transfer(from, to, amount);
    ebool success = ERC7984Utils.checkOnTransferReceived(msg.sender, from, to, sent, data);
    euint64 refund = _update(to, from, FHE.select(success, FHE.asEuint64(0), sent));
    transferred = FHE.sub(sent, refund);
}
```

The receiver contract's `onConfidentialTransferReceived` hook returns an encrypted boolean, and the function settles the outcome in three steps:

- if the hook returns false, a second `_update` call refunds the sender;
- the refund is `FHE.select(success, 0, sent)`, so the whole amount comes back on failure;
- `transferred` is the net amount `sent - refund`, equal to `sent` when the callback accepts and to `0` when it rejects.

Both outcomes are private; the on-chain observer sees two `_update` calls but cannot determine whether the callback was accepted.

`ERC7984Utils.checkOnTransferReceived` skips the callback for EOAs, returning an encrypted `true`, consistent with the ERC-1363 approach.

---

## Extension Ecosystem

### `ERC7984ObserverAccess` — Per-Account Observer

```solidity
mapping(address account => address) private _observers;
```

Each account can designate a single observer address. On every `_update`, the observer receives `FHE.allow()` on both the updated balance handle and the transferred amount handle. This provides continuously current read access without any on-chain interaction from the observer after the initial setup.

The observer can set itself to `address(0)` to abdicate (the only self-service removal path). The account can replace the observer at any time, but ACL grants already issued to the previous observer remain valid.

### `ERC7984Freezable` — Confidential Partial Freeze

Unlike the cleartext freeze in CMTAT (which blocks the account entirely), `ERC7984Freezable` stores a confidential frozen amount per account:

```solidity
mapping(address account => euint64 encryptedAmount) private _frozenBalances;
```

Transfers are gated on the available (unfrozen) balance:

```solidity
function _update(address from, address to, euint64 encryptedAmount) internal virtual override returns (euint64) {
    if (from != address(0)) {
        euint64 unfrozen = _confidentialAvailable(from);
        encryptedAmount = FHE.select(FHE.le(encryptedAmount, unfrozen), encryptedAmount, FHE.asEuint64(0));
    }
    return super._update(from, to, encryptedAmount);
}
```

`FHE.select(FHE.le(amount, unfrozen), amount, 0)` either passes the requested amount through or substitutes zero, all homomorphically. From an observer's perspective, the transfer either proceeds or silently transfers nothing; the frozen amount is never revealed.

### `ERC7984Restricted` — Cleartext Transfer Restrictions

In contrast to `ERC7984Freezable`, the restriction state is stored in cleartext:

```solidity
mapping(address account => Restriction) private _restrictions;

enum Restriction { DEFAULT, BLOCKED, ALLOWED }
```

Whether an account is `BLOCKED` or `ALLOWED` is fully visible on-chain. The `_update` override calls `_checkSenderRestriction` and `_checkRecipientRestriction` before invoking the parent, reverting in cleartext if either party is blocked. This is an intentional trade-off: compliance operators need to verify restriction status without decryption overhead, and the restriction itself carries no financial information.

### `ERC7984Rwa` — Pre-Assembled RWA Bundle

`ERC7984Rwa` is a single abstract contract that combines the freeze and restriction extensions with OpenZeppelin's `Pausable`, `AccessControl` and `Multicall`, under one `AGENT_ROLE`. Its `_update` override chains all compliance checks:

```solidity
function _update(address from, address to, euint64 encryptedAmount)
    internal virtual override(ERC7984Freezable, ERC7984Restricted) whenNotPaused returns (euint64) {
    return super._update(from, to, encryptedAmount);
}
```

`forceConfidentialTransferFrom` bypasses the `from` restriction check and the pause state by calling `super._update` directly, skipping the overridden chain. The bypass detection relies on a function selector comparison:

```solidity
function _isForceTransfer() private pure returns (bool) {
    return
        msg.sig == 0x6c9c3c85 ||
        msg.sig == 0x44fd6e40;
}
```

This approach is functional but fragile: if a function selector changes (due to a parameter type change, for example), the bypass silently stops working. Hardcoded selectors require explicit maintenance.

### `ERC7984Omnibus` — Encrypted Sub-Account Settlement

The omnibus extension enables institutional custody patterns where multiple beneficial owners share a single on-chain address. Sub-account identities are provided as `externalEaddress` (encrypted Ethereum addresses) and are recorded in the `OmnibusConfidentialTransfer` event:

```solidity
event OmnibusConfidentialTransfer(
    address indexed omnibusFrom,
    address indexed omnibusTo,
    eaddress sender,
    eaddress indexed recipient,
    euint64 amount
);
```

No on-chain sub-account balance accounting is performed. The implementation states explicitly: *"There is no onchain accounting for sub-accounts — integrators must track sub-account balances externally."* The contract provides only settlement finality between custodian addresses; the attribution of that settlement to specific beneficial owners is an off-chain responsibility.

---

## Summary of Design Invariants

The following invariants are maintained by the core implementation:

| Invariant | Mechanism |
|-----------|-----------|
| `sum(_balances) == _totalSupply` | `transferred` (not `amount`) is used for both debit and credit |
| Insufficient-balance transfers succeed silently | `FHE.select(success, amount, 0)` |
| No balance is ever decremented below zero | `FHESafeMath.tryDecrease` returns original value on underflow |
| Total supply never overflows | `FHESafeMath.tryIncrease` returns original value on overflow |
| ACL access is always current after an update | Every new handle is immediately granted to the contract and the affected addresses |

---

## Notable Limitations

**ACL permanence.** `FHE.allow()` grants are irrevocable. Revoking an observer, removing an operator, or otherwise changing authorization does not affect previously issued grants. The only mitigation is handle rotation: once a balance is updated by any transfer, the old handle becomes stale and the observer no longer has access to the current balance.

**`uint64` arithmetic range.** The 64-bit ceiling imposes constraints on decimal precision and total supply. Contracts with high-precision tokens or very large total supplies must account for this limit explicitly. There is no built-in warning or revert if the supply approaches the maximum.

**Cleartext restriction visibility (`ERC7984Restricted`).** The `BLOCKED`/`ALLOWED` state of any account is visible to anyone reading storage. For use cases where the restriction list itself is sensitive, an FHE-based restriction mechanism would be necessary, at significant additional gas cost.

**Operator unlimited amount.** Granting an operator provides unrestricted access to the holder's entire balance until expiration. There is no partial-allowance mechanism analogous to ERC-20's `approve`. This simplifies the FHE accounting but changes the trust model for users.

**Hardcoded selectors in `ERC7984Rwa`** The `_isForceTransfer()` function uses hardcoded function selectors. Any refactoring of those function signatures would silently break the bypass logic without a compile-time error.

---

## Conclusion

The OpenZeppelin ERC-7984 implementation translates the well-known ERC-20 accounting model into the FHE domain with minimal structural changes. 

- Minting, burning and transfers still all go through `_update`, as in the ERC-20 `_update` / `_mint` / `_burn` / `_transfer` structure. 
- Overflow and underflow safety moves from the Solidity type system, whose checks do not apply to ciphertexts, into the `FHESafeMath` library, which produces encrypted success flags and uses `FHE.select` for conditional result selection. 
- The dual-overload transfer API cleanly separates the case where the caller submits a fresh encrypted input (with a ZKPoK) from the case where the caller already holds a ciphertext handle with ACL access.

The extension system is well-layered: 

- each extension overrides only `_update`, allowing multiple extensions to be composed through linear inheritance without ambiguity. 
- The `ERC7984Rwa` bundle demonstrates a complete compliance stack built from these extensions. 
- The omnibus extension is architecturally notable for its explicit decision to push sub-account accounting entirely off-chain.

The body also established what the design leaves visible or permanent:

- **Some state stays in cleartext.** Operator expiry timestamps (`uint48`), the `BLOCKED` or `ALLOWED` state of `ERC7984Restricted`, and the zero-balance guard on an uninitialised balance are readable by anyone; only amounts and balances are encrypted.
- **Operators are time-bounded and amount-unlimited.** An operator may move any amount until its expiry, which avoids encrypted allowance comparisons and gives the operator full control of the balance for that period.
- **ACL grants cannot be withdrawn.** `FHE.allow` is permanent, so replacing an observer or an operator does not remove access to handles already granted; only a later update, which produces new handles, ends access to the current balance.
- **Disclosure happens inside the token.** `requestDiscloseEncryptedAmount` marks a handle publicly decryptable and `discloseEncryptedAmount` verifies the decryption proof and emits the cleartext, with no external callback.
- **Two limits need the integrator's attention.** The `uint64` range caps the supply at about 18.4 trillion tokens with the default 6 decimals, with no warning near the maximum, and `ERC7984Rwa` detects forced transfers through hardcoded selectors that a signature change would silently break.

The diagram summarises the path of a transfer through `_update` and where the extensions and the ACL act on it.

```mermaid
flowchart TD
    IN1["New amount: externalEuint64 with an input proof signed by the coprocessors"] --> U["_update(from, to, amount)"]
    IN2["Existing handle: caller must pass FHE.isAllowed"] --> U
    FR["Freezable: amount above the unfrozen balance becomes 0"] --> U
    RS["Restricted: cleartext revert if a party is blocked"] --> U
    U --> D["FHESafeMath.tryDecrease gives an encrypted success flag"]
    D --> S["FHE.select: transferred is amount or 0"]
    S --> C["Recipient or total supply changed by transferred"]
    C --> A["FHE.allow to contract, sender and recipient, permanent"]
    A --> OB["ObserverAccess: observer also granted each new handle"]
    RWA["Rwa: Freezable, Restricted, Pausable, one AGENT_ROLE"] -.-> FR
    RWA -.-> RS
```

![Mindmap of the OpenZeppelin ERC-7984 core, covering encrypted storage, the _update function, FHESafeMath, ACL management, the dual overloads, operators and the Observer, Freezable, Restricted, Rwa and Omnibus extensions]({{site.url_complet}}/assets/article/blockchain/zamafhe/openzeppelin_confidential_token_mindmap.png)

---

## Annex

### Key Terms

The table defines the terms the article uses, from the FHE basics to the implementation's own vocabulary.

| Term | Definition |
|------|------------|
| **Fully homomorphic encryption (FHE)** | Encryption that allows computations (arithmetic, comparisons, selections) on ciphertexts, giving an encrypted result without decrypting the inputs. |
| **FHEVM** | Zama's framework that lets EVM contracts operate on encrypted types through the `@fhevm/solidity` library, with the FHE computation done by a coprocessor network. |
| **Ciphertext handle** | The 32-byte value stored on-chain in place of a ciphertext; every FHE operation returns a new handle, and older handles stay valid. |
| **`euint64` / `ebool`** | Encrypted 64-bit unsigned integer and encrypted boolean types, used for balances and success flags. |
| **`externalEuint64`** | An encrypted amount submitted by a user with an input proof; `FHE.fromExternal` accepts it only when enough coprocessor signatures cover its handle. |
| **ZKPoK** | Zero-knowledge proof of knowledge attached to an encrypted input, showing it was correctly formed by the submitter without revealing its value; the coprocessors check it off-chain. |
| **ACL** | The FHEVM access control list that records which addresses may use or decrypt a handle; checked in cleartext with `FHE.isAllowed`. |
| **`FHE.allow`** | The call that grants an address permanent, irrevocable access to a handle; `FHE.allowThis` grants it to the calling contract. |
| **`FHE.select`** | An encrypted conditional that returns one of two encrypted values according to an encrypted boolean, without revealing which one was chosen. |
| **`FHESafeMath`** | The library of `tryIncrease`, `tryDecrease`, `tryAdd` and `trySub`, which return an encrypted success flag; on overflow or underflow `tryIncrease` and `tryDecrease` keep the old value, while `tryAdd` and `trySub` return an encryption of 0. |
| **`_update`** | The internal function through which every mint, burn and transfer passes, and which extensions override to add their checks. |
| **Operator** | An address allowed to transfer on a holder's behalf until a cleartext `uint48` expiry, with no limit on the amount. |
| **Public decryption** | The flow in which a handle marked with `FHE.makePubliclyDecryptable` is decrypted off-chain by the KMS and its cleartext accepted on-chain once `FHE.checkSignatures` finds enough KMS signatures. |
| **KMS** | Zama's threshold key management service, a set of nodes that decrypt jointly without any one of them holding the key, and sign the result the contract checks. |
| **Observer** | The single address an account can designate in `ERC7984ObserverAccess` to receive ACL access to its new balance and transfer handles. |
| **Omnibus account** | An address that holds tokens for several beneficial owners; `ERC7984Omnibus` records encrypted sub-account identities in events but keeps no sub-account balances. |

## Frequently Asked Questions

**Q: What can a chain observer learn from a confidential transfer between two accounts?**

It sees the following in cleartext:

- the sender and recipient addresses, and the `ConfidentialTransfer` event with the handle of the transferred amount;
- whether each party is an operator of the other and until when, and any cleartext restriction state;
- whether the sender has ever received tokens, since the zero-balance guard reverts in cleartext;
- which addresses were granted access to each handle, because the ACL is kept on-chain.

It cannot learn the amount, the balances, or whether the transfer moved the requested amount or zero.

**Q: What happens when a sender tries to transfer more than their balance?**

The call does not revert. `FHESafeMath.tryDecrease` returns an encrypted `success = false` and keeps the old balance, `FHE.select` sets `transferred` to an encryption of 0, and the recipient is credited with that zero. Both parties receive ACL access to `transferred`, so they can decrypt it later to see whether the transfer took effect.

**Q: Why does `tryIncrease` detect an overflow by checking `newValue >= oldValue`?**

FHE addition on `euint64` wraps modulo 2^64, so an overflowing sum comes out smaller than the original value. Comparing the result with the old value therefore gives an encrypted overflow flag, and `FHE.select` keeps the old value when the flag says the addition wrapped.

**Q: An account replaces its observer. Why can the previous observer still read some of its data?**

ACL grants made with `FHE.allow` are permanent, so the previous observer keeps access to every handle it was granted before the change. It loses access only to handles created afterwards: the next update of the balance produces a new handle that is granted to the new observer instead.

**Q: Why does ERC-7984 use time-bounded operators instead of ERC-20 style allowances, and what does that change for a holder?**

An allowance would need an encrypted comparison against the amount and an encrypted update of the remaining allowance on each transfer; an expiry timestamp in cleartext avoids that FHE work. The holder pays for it in trust: an operator can move the entire balance until the expiry, and the operator relationship itself is public.

**Q: How do `ERC7984Freezable` and `ERC7984Restricted` differ in what they reveal, and how does `ERC7984Rwa` use both?**

The two extensions hide different things:

- **Freezable** keeps an encrypted frozen amount per account and replaces any transfer above the unfrozen balance by a transfer of zero, so neither the frozen amount nor the failure is visible.
- **Restricted** stores `BLOCKED` or `ALLOWED` in cleartext and reverts in cleartext, which lets compliance operators check the status without decryption.

`ERC7984Rwa` chains both overrides of `_update` with `Pausable`, under a single `AGENT_ROLE`, and lets `forceConfidentialTransferFrom` bypass the sender restriction and the pause.

## Gaps

The points below are not settled by the article or its cited sources, or show tension inside the text, and are worth checking before relying on it.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The analysed library is identified as `openzeppelin-confidential-contracts` v0.3.0, with no repository link or commit. | Code moves between releases, and a reader cannot check the quoted functions against the exact revision. | The tag is [v0.3.0 of OpenZeppelin/openzeppelin-confidential-contracts](https://github.com/OpenZeppelin/openzeppelin-confidential-contracts/tree/v0.3.0) (release of 2025-11-28, commit `f0914b6`, accessed 2026-12-29); the code quoted in this article matches it. |
| Phase 1 says the decrement "happens unconditionally at the FHE level", and the invariant table says `transferred` (not `amount`) is used for both debit and credit. In v0.3.0, `tryDecrease` computes `FHE.sub` but stores it through `FHE.select(success, FHE.sub(oldValue, delta), oldValue)`, so the balance keeps its old value when the check fails, and the debit is called with `amount`, not `transferred`. | The supply invariant holds because the debit is skipped on failure, not because the same value is used on both sides. | `utils/FHESafeMath.sol` and `ERC7984._update` at the [v0.3.0 tag](https://github.com/OpenZeppelin/openzeppelin-confidential-contracts/blob/v0.3.0/contracts/token/ERC7984/ERC7984.sol) (2025-11-28, accessed 2026-12-29). |
| The safety argument for using `FHE.sub` on a burn relies on `transferred <= fromBalance`, while the subtraction is from `_totalSupply`. | The relevant bound is `transferred <= _totalSupply`, which follows from the supply invariant rather than from the sender's balance. | Restate the argument against the supply invariant in the "Summary of Design Invariants" table. |
| The article says both that 6 decimals are "recommended" and that "the standard mandates 6 decimals by default". The ERC-7984 text does not mandate a value: `decimals()` "returns the number of decimals the token uses (e.g. `6`)". The 6 is the default of OpenZeppelin's implementation. | Other implementations may choose another value, which changes the `uint64` supply range. | [ERC-7984: Confidential Fungible Token](https://eips.ethereum.org/EIPS/eip-7984) (Draft, created 2025-07-03, accessed 2026-12-29), section `decimals()`. |
| The article says that `FHE.fromExternal` grants transient ACL access "to `msg.sender` and the contract". In the Zama host contracts, `FHEVMExecutor.verifyInput` calls `ACL.allowTransient(result, msg.sender)` once, where `msg.sender` is the calling token contract; the user receives no ACL entry from this call. The irrevocability of `FHE.allow` holds in the same code: the ACL has an `allow` function and no function that removes a persistent entry. | The observer and operator limitations follow from these behaviours. | `host-contracts/contracts/FHEVMExecutor.sol` and `ACL.sol` in [zama-ai/fhevm at commit ac6ff45](https://github.com/zama-ai/fhevm/tree/ac6ff45ebb27c1300cc44669235751c657b3ce14/host-contracts/contracts) (2026-09-18, accessed 2026-12-29), and the [Zama ACL documentation](https://docs.zama.org/protocol/solidity-guides/smart-contract/acl) (undated, accessed 2026-12-29). The host contracts of February 2026 may differ. |
| The section on the dual-overload pattern says that `FHE.fromExternal` "validates the ZKPoK", but in the Zama host contracts the proof is checked off-chain by the coprocessors and `InputVerifier.verifyInput` only checks a threshold of coprocessor signatures over the handles, the user and the contract. | The sentence places the proof check on-chain, which changes what the chain itself guarantees about an input. | `host-contracts/contracts/InputVerifier.sol` in the zama-ai fhevm repository, and the [Zama FHEVM documentation](https://docs.zama.org/protocol/solidity-guides/getting-started/overview). |
| The article does not match the two hardcoded selectors in `ERC7984Rwa` to their function signatures. They are `0x6c9c3c85` for `forceConfidentialTransferFrom(address,address,bytes32)`, the overload taking an existing `euint64` handle, and `0x44fd6e40` for `forceConfidentialTransferFrom(address,address,bytes32,bytes)`, the overload taking an `externalEuint64` and an input proof (both recomputed as `bytes4(keccak256(signature))`). | Encrypted types are `bytes32` in the ABI, so a change of encrypted type in either overload would not change its selector, but a new parameter would. | `extensions/ERC7984Rwa.sol`, `_isForceTransfer`, at the [v0.3.0 tag](https://github.com/OpenZeppelin/openzeppelin-confidential-contracts/blob/v0.3.0/contracts/token/ERC7984/extensions/ERC7984Rwa.sol) (2025-11-28, accessed 2026-12-29). |
| The article says that `forceConfidentialTransferFrom` bypasses the checks "by calling `super._update` directly, skipping the overridden chain". In v0.3.0, `_forceUpdate` calls `super._update` from `ERC7984Rwa`, which skips only the `whenNotPaused` override of `ERC7984Rwa`; the `ERC7984Freezable` and `ERC7984Restricted` overrides still run. Frozen tokens are not moved, the recipient restriction is still checked, and only the sender check is skipped, through the selector test. | An agent cannot use a forced transfer to move frozen tokens or to pay a blocked recipient. | `_forceUpdate`, `_checkSenderRestriction` and the NatSpec of `forceConfidentialTransferFrom` ("Frozen tokens are not transferred and must be unfrozen first") at the [v0.3.0 tag](https://github.com/OpenZeppelin/openzeppelin-confidential-contracts/blob/v0.3.0/contracts/token/ERC7984/extensions/ERC7984Rwa.sol) (2025-11-28, accessed 2026-12-29). |
| The scope says the analysis covers "the first six files and the RWA bundle", but `ERC7984Omnibus` is analysed too, and `ERC7984Votes` is listed without being described; the count of "eight transfer functions" is not itemised. | The scope statement and the coverage differ, and the governance extension is left unexplained. | `extensions/ERC7984Votes.sol` and the list of transfer functions in `ERC7984.sol`. |
| The freeze in CMTAT is described as blocking the account entirely, without naming the CMTAT version compared. CMTAT v3.0.0 has both an address freeze (`setAddressFrozen`) and a partial freeze of an amount (`freezePartialTokens`, from the ERC-3643 interface), both in cleartext. | The contrast with `ERC7984Freezable` is the confidentiality of the frozen amount, not partial versus full freezing. | `contracts/interfaces/tokenization/IERC3643Partial.sol` in [CMTA/CMTAT v3.0.0](https://github.com/CMTA/CMTAT/tree/v3.0.0) (undated tag, accessed 2026-12-29), and [Flexible Access Control in smart contracts (CMTAT)]({{site.url_complet}}/2026/01/27/cmtat-access-control/). |
| The article calls ERC-7984 "OpenZeppelin's draft standard". The ERC lists eight authors, OpenZeppelin and Zama developers among them, and its status is Draft. | The standard is a joint OpenZeppelin and Zama proposal, and the OpenZeppelin library is one implementation of it. | [ERC-7984: Confidential Fungible Token](https://eips.ethereum.org/EIPS/eip-7984) (Draft, created 2025-07-03, accessed 2026-12-29), header. |
| The prerequisites (what FHE computes, the ZKPoK on encrypted inputs, decryption by a threshold KMS whose result is signed by its nodes, the coprocessors checking the input proof, the OpenZeppelin ERC-20 `_update` hook) come from general knowledge rather than from the cited sources. | They frame the body for a reader new to the FHEVM. | [Zama FHEVM documentation](https://docs.zama.org/protocol/solidity-guides/getting-started/overview) and [Zama ACL documentation](https://docs.zama.org/protocol/solidity-guides/smart-contract/acl). |
| The GitHub repository `zama-ai/fhevm` seems no longer accessible: on 2026-12-29 it answered HTTP 404 and no longer appeared among the zama-ai organisation's public repositories. | Every link to it in this article cannot be opened until the repository is restored or moved. | [github.com/zama-ai](https://github.com/zama-ai) (accessed 2026-12-29) for a renamed or restored repository. |

---

## References


- [Claude Code](https://claude.com/product/claude-code)
- [OpenZeppelin Confidential Contracts](https://docs.openzeppelin.com/confidential-contracts)
- [ERC-7984 Draft Interface](https://docs.openzeppelin.com/confidential-contracts/erc7984)
- [Zama FHEVM Documentation](https://docs.zama.org/protocol/solidity-guides/getting-started/overview)
- [Zama ACL — Access Control List](https://docs.zama.org/protocol/solidity-guides/smart-contract/acl)
- [Zama FHE Types](https://docs.zama.org/protocol/solidity-guides/smart-contract/types)
- [ERC-1363 Token and Token Sender](https://eips.ethereum.org/EIPS/eip-1363)

### Related articles

- [AIP-20, the Aztec Token Standard, Compared with ERC-20 and ERC-7984]({{site.url_complet}}/2026/09/11/aip-20-aztec-token-standard-vs-erc-20-erc-7984/)
- [Zero-Knowledge Proofs in the Zama Protocol — What They Prove and Where They Are Verified]({{site.url_complet}}/2026/07/24/zero-knowledge-proofs-zama-protocol/)
- [Zama FHEVM Architecture — Components, Data Flow and What Has to Be Trusted]({{site.url_complet}}/2026/09/18/zama-fhevm-architecture-components-trust-model/)
- [Risk of a Zama Confidential Morpho Vault - Losses, Exits, Contagion and What Can Be Watched]({{site.url_complet}}/2026/10/11/zama-confidential-morpho-vault-risk/)
- [Running a Zama Coprocessor — Architecture, Services and Operator Setup]({{site.url_complet}}/2026/09/18/zama-coprocessor-architecture-and-operator-setup/)
