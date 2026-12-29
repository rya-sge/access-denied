---
layout: post
title: "EIP-7702 Smart Wallet Security: Threat Model and Attack Surface Analysis"
date: 2026-02-17
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: blockchain ethereum security solidity wallet
tags: eip-7702 erc-4337 smart-wallet account-abstraction threat-model security audit
description: "Threat model of an ERC-4337 smart account for EIP-7702 delegation: initialize() front-running, access control, signature replay, nonces and residual risks."
image: /assets/article/blockchain/ethereum/eip-7702/EIP-7702-threat-model.png
isMath: false
isMermaid: true
---

EIP-7702 introduces a fundamentally new execution model for Ethereum: EOAs can delegate their code to smart contract implementations via type-4 transactions. This unlocks ERC-4337 Account Abstraction features, such as batching, gas sponsorship and programmable validation, without deploying a proxy. But this new paradigm introduces attack surfaces that did not exist in the traditional proxy-based smart wallet model. This article documents the threat model built from hands-on implementation of a minimal ERC-4337 smart account designed for EIP-7702 delegation, covering each attack vector, its mitigation, and the residual risks that cannot be solved at the smart contract level.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The threat model assumes the reader knows Solidity and the difference between an EOA and a contract account; the mechanisms below are used without being derived.

- **ERC-4337 roles.** In [ERC-4337]({{site.url_complet}}/2025/05/02/erc-4337-overview/) a user signs a *UserOperation* instead of a transaction; a *bundler* submits it to the singleton *EntryPoint* contract, which calls the account's `validateUserOp` and then executes the call. A *paymaster* can pay the gas instead of the account.
- **Validation result and nonce.** `validateUserOp` returns 0 for a valid signature and 1 (`SIG_VALIDATION_FAILED`) otherwise, and the EntryPoint keeps a per-account nonce for UserOperations. The site's [nonce management article]({{site.url_complet}}/2026/02/17/nonce-management-create2-smart-wallets-erc4337/) covers that nonce next to the EVM nonce.
- **Initializers.** Code that runs in a constructor writes to the storage of the contract being deployed, not to an account that later runs the same code. Contracts executed in someone else's storage (proxies, and here a delegated EOA) therefore set their configuration in an `initialize()` function, guarded by OpenZeppelin's `Initializable` so it runs once.
- **Front-running.** Pending transactions are visible in the public mempool before they are included, and a block builder orders them, typically by fee. An attacker who sees a pending transaction can send another one that executes first.
- **ERC-1271 and EIP-712 domains.** A contract account answers "is this signature valid for me?" through ERC-1271's `isValidSignature`. An EIP-712 domain separator, usually built from the name, version, chain ID and verifying contract address (all optional, with an optional salt), binds a typed-data signature to one contract on one chain when it includes the last two.
- **Foundry cheatcodes.** The tests use three Foundry cheatcodes: `vm.prank` makes the next call come from a given address, `vm.expectRevert` asserts that the next call reverts, and `vm.etch` places bytecode at an address, which the article uses to simulate a delegation.

## How EIP-7702 Delegation Works

Before analyzing threats, it is necessary to understand the execution model. EIP-7702 adds a new transaction type (`0x04`) that carries an `authorization_list`, a set of tuples `[chain_id, address, nonce, y_parity, r, s]`. When processed, the protocol writes a delegation indicator (`0xef0100 || address`) to the signing EOA's code field. From that point on, any code-executing operation (CALL, STATICCALL, DELEGATECALL) targeting the EOA loads and executes the bytecode from the designated implementation contract.

The critical properties:

- **`address(this)` resolves to the EOA**, not the implementation. Storage reads and writes happen on the EOA's storage.
- **The EOA retains its private key**. It can sign transactions, re-delegate, or revoke delegation at any time.
- **No proxy is involved**. There is no `delegatecall` indirection, no ERC-1967 slot, no admin key.

A typical EIP-7702 smart account looks like this:

```solidity
contract SmartAccount7702 is ERC7739, SignerEIP7702, IAccount, Initializable {
    /// @custom:storage-location erc7201:smartaccount7702.entrypoint
    struct EntryPointStorage {
        address entryPoint;
    }

    // ERC-7201 namespaced slot — prevents collision under re-delegation
    bytes32 private constant ENTRY_POINT_STORAGE_LOCATION =
        0x38a124a88e3a590426742b6544792c2b2bc21792f86c1fa1375b57726d827a00;

    constructor() EIP712("TSmart Account 7702", "1") {
        _disableInitializers();
    }

    function initialize(address entryPoint_) external initializer {
        if (msg.sender != address(this)) revert Unauthorized();
        _getEntryPointStorage().entryPoint = entryPoint_;
    }

    function validateUserOp(
        PackedUserOperation calldata userOp,
        bytes32 userOpHash,
        uint256 missingAccountFunds
    ) external onlyEntryPoint returns (uint256 validationData) {
        // Pay prefund when self-funding (no paymaster)
        if (missingAccountFunds > 0) {
            assembly ("memory-safe") {
                pop(call(gas(), caller(), missingAccountFunds, 0x00, 0x00, 0x00, 0x00))
            }
        }
        if (!_rawSignatureValidation(userOpHash, userOp.signature)) {
            return 1;
        }
        return 0;
    }

    function execute(address target, uint256 value, bytes calldata data)
        external payable onlyEntryPointOrSelf
    {
        _call(target, value, data);
    }
    // ...
}
```

The EOA delegates via a type-4 transaction, initializes the account with a trusted EntryPoint address, and then submits UserOperations through the ERC-4337 flow.

## Attack 1: Front-Running `initialize()` (Critical)

This is the most dangerous vulnerability specific to EIP-7702 wallets with configurable state.

### The Problem

When an EIP-7702 wallet stores mutable configuration, such as the trusted EntryPoint address, it needs an initialization step. If `initialize()` has no access control, any address can call it. There is a window between the moment the EOA delegates its code, when the authorization tuple is processed, and the moment the owner calls `initialize()`. An attacker monitoring the mempool can front-run this call.

### Attack Flow

```
1. Alice delegates her EOA to SmartAccount7702 via EIP-7702
2. Attacker observes the delegation transaction in the mempool
3. Attacker calls alice.initialize(attackerContract) with higher gas price
4. attackerContract is now the trusted "EntryPoint" for Alice's account
5. attackerContract calls alice.execute(usdc, 0, transfer(attacker, balance))
6. onlyEntryPointOrSelf passes because msg.sender == entryPoint()
7. Alice's USDC balance is drained
```

The attacker does not need Alice's private key. They only need to call a public function faster than Alice does.

### The Fix

Require `msg.sender == address(this)` in `initialize()`:

```solidity
function initialize(address entryPoint_) external initializer {
    if (msg.sender != address(this)) revert Unauthorized();
    _getEntryPointStorage().entryPoint = entryPoint_;
}
```

The EntryPoint address is stored in [ERC-7201](https://eips.ethereum.org/EIPS/eip-7201) namespaced storage (a slot derived from `keccak256("smartaccount7702.entrypoint")`), which prevents collision if the EOA previously delegated to a different implementation that wrote to low storage slots.

Under EIP-7702, only the EOA can send a transaction where `msg.sender == address(this)`. The EOA bundles both the authorization tuple and the `initialize()` call in a single type-4 transaction:

```
Type-4 Transaction:
  authorization_list: [{chainId, implementationAddress, nonce, sig}]
  to: alice (self)
  data: abi.encodeCall(initialize, (entryPointAddress))
```

This makes delegation and initialization atomic. There is no window for front-running.

### Testing the Fix

```solidity
function test_attack_frontRunInitialize_reverts() public {
    _setupUninitialized();

    MaliciousEntryPoint malicious = new MaliciousEntryPoint();

    // Attacker tries to front-run initialize()
    vm.prank(attacker);
    vm.expectRevert(SmartAccount7702.Unauthorized.selector);
    smartAccount.initialize(address(malicious));

    // Alice's account is still uninitialized
    assertEq(smartAccount.entryPoint(), address(0));
}
```

A complementary test verifies that callback-based attacks also fail. If a malicious contract receives a callback from the wallet during execution and tries to call `initialize()`, it is rejected because `msg.sender` is the malicious contract's address, not `address(this)`.

### Design Consideration

An alternative approach is to make the EntryPoint address immutable (set in the constructor, shared by all delegating EOAs). This eliminates the initialization attack entirely but removes flexibility: all EOAs must use the same EntryPoint version. The initializable pattern is a trade-off between configurability and attack surface.

## Attack 2: Unauthorized Execution

Every execution function (`execute`, `executeBatch`, `deploy`, `deployDeterministic`) is gated by the `onlyEntryPointOrSelf` modifier:

```solidity
modifier onlyEntryPointOrSelf() {
    if (msg.sender != entryPoint() && msg.sender != address(this)) {
        revert Unauthorized();
    }
    _;
}
```

This permits exactly two callers:

1. **The trusted EntryPoint**, for ERC-4337 UserOperation execution.
2. **The EOA itself**, for direct transactions where `msg.sender == address(this)` under EIP-7702.

Any external address attempting to call `execute()`, `executeBatch()`, or the deployment functions receives an `Unauthorized` revert. This applies equally to ETH transfers, such as `execute(attacker, balance, "")`, and to token transfers, such as `execute(token, 0, transferCalldata)`.

The `validateUserOp` function is further restricted to `onlyEntryPoint`: the EOA itself cannot call it directly, which prevents any confusion between direct execution and UserOp validation paths.

## Attack 3: Re-Initialization

Once `initialize()` has been called, OpenZeppelin's `Initializable` modifier prevents any subsequent call, even from the EOA itself:

```solidity
function test_attack_reinitialize_reverts() public {
    _setupInitialized();

    MaliciousEntryPoint malicious = new MaliciousEntryPoint();

    // Even the EOA itself cannot re-initialize
    vm.prank(alice);
    vm.expectRevert();
    smartAccount.initialize(address(malicious));

    // EntryPoint unchanged
    assertEq(smartAccount.entryPoint(), address(entryPoint));
}
```

The `Initializable` contract uses ERC-7201 namespaced storage to track initialization state. This storage lives on the EOA (not the implementation), so each EOA has independent initialization tracking.

An important nuance: if the EOA re-delegates to a different implementation that does not use `Initializable`, the guard is lost. The `_initialized` flag still exists in storage, but the new implementation does not check it. This is a residual risk discussed in the final section.

## Attack 4: Signature Security

Signature verification in an EIP-7702 wallet operates on three layers, each preventing a different class of attack.

### Layer 1: ECDSA Recovery

`SignerEIP7702` (from OpenZeppelin) provides `_rawSignatureValidation`:

```solidity
function _rawSignatureValidation(bytes32 hash, bytes calldata signature)
    internal view virtual override returns (bool)
{
    (address recovered, ECDSA.RecoverError err, ) = ECDSA.tryRecover(hash, signature);
    return address(this) == recovered && err == ECDSA.RecoverError.NoError;
}
```

The recovered address must match `address(this)`, which is the EOA under EIP-7702. Only the holder of the EOA's private key can produce a valid signature.

A UserOp signed by the wrong private key causes `validateUserOp` to return `1` (`SIG_VALIDATION_FAILED`). The EntryPoint rejects the operation.

### Layer 2: EntryPoint Nonce

Each UserOperation carries a nonce managed by the ERC-4337 EntryPoint. After a UserOp is processed, the nonce is incremented. Replaying the exact same UserOp with the same nonce causes the EntryPoint to revert.

```solidity
// First submission succeeds
entryPoint.handleOps(ops, payable(bundler));

// Replay with the exact same UserOp and nonce -- reverts
vm.expectRevert();
entryPoint.handleOps(ops, payable(bundler));
```

This is the standard ERC-4337 replay protection and requires no additional logic in the wallet.

### Layer 3: ERC-7739 Domain Binding

For ERC-1271 signature verification (`isValidSignature`), the wallet uses ERC-7739 anti-replay. The signed data includes an EIP-712 domain separator that encodes `address(this)`:

```
domainSeparator = keccak256(abi.encode(
    keccak256("EIP712Domain(string name,string version,uint256 chainId,address verifyingContract)"),
    keccak256("TSmart Account 7702"),
    keccak256("1"),
    block.chainid,
    address(this)  // The EOA address
))
```

A signature valid on Alice's account, where `address(this) = alice`, is invalid on Bob's account, where `address(this) = bob`, because the domain separators differ. This prevents cross-account replay, a risk that matters most when one private key controls multiple EIP-7702 delegated accounts.

ERC-7739 also preserves the original EIP-712 type structure in the nested hash, so wallet UIs display the actual message content rather than an opaque hash. This improves phishing resistance over simpler wrapper schemes such as Coinbase's `CoinbaseSmartWalletMessage(bytes32 hash)`, which the site's [ERC-1271 and ERC-7913 comparison]({{site.url_complet}}/2026/02/13/erc1271-erc7913-signature-verification-comparison/) describes.

## Attack 5: Uninitialized Account Exploitation

Before `initialize()` is called, `entryPoint()` returns `address(0)`. This creates a safe default:

- `onlyEntryPoint` blocks all calls because no real `msg.sender` can equal `address(0)`
- `onlyEntryPointOrSelf` only allows the EOA itself (`msg.sender == address(this)`)
- The account cannot process UserOperations (no EntryPoint to validate through)

The account is inert: non-functional but not exploitable. The EOA can still recover by calling `initialize()` on itself at any time.

```solidity
function test_attack_uninitializedAccount_isInert() public {
    _setupUninitialized();

    assertEq(smartAccount.entryPoint(), address(0));

    // Attacker cannot call execute
    vm.prank(attacker);
    vm.expectRevert(SmartAccount7702.Unauthorized.selector);
    smartAccount.execute(attacker, 1 ether, "");

    // Alice CAN call execute on herself (msg.sender == address(this))
    vm.prank(alice);
    smartAccount.execute(address(0x1234), 0, "");
}
```

## Paymaster Dependency Risk

A common ERC-4337 design is to rely entirely on a paymaster for gas sponsorship. The wallet never holds ETH and `missingAccountFunds` is always 0. This creates a single point of failure: if the paymaster goes offline, is discontinued, or censors the account, the wallet cannot submit any UserOperations.

A more resilient design supports both modes:

- **With paymaster**: `missingAccountFunds` is 0, the paymaster covers gas. No ETH needed.
- **Self-funded**: When no paymaster is attached, `validateUserOp` pays `missingAccountFunds` to the EntryPoint from the account's ETH balance.

```solidity
if (missingAccountFunds > 0) {
    assembly ("memory-safe") {
        pop(call(gas(), caller(), missingAccountFunds, 0x00, 0x00, 0x00, 0x00))
    }
}
```

The `pop` discards the return value. If the transfer fails (insufficient balance), the EntryPoint catches the shortfall in its own post-validation accounting and reverts the entire UserOp. This is the standard ERC-4337 prefund pattern.

Supporting self-funded UserOps ensures the wallet remains functional even if all paymaster services are unavailable. The EOA can always fall back to holding ETH.

## Token Receiver Callbacks Under EIP-7702

Under EIP-7702, the EOA has code (`address.code.length > 0`). This has a subtle but important consequence: ERC-721 `safeTransferFrom` and all ERC-1155 transfers check whether the recipient implements the receiver callback interface. If the recipient has code but does not implement the expected callback, the transfer reverts.

This is especially critical for **ERC-1155**, which has **no** non-safe transfer function: without `onERC1155Received`, the wallet cannot receive any ERC-1155 tokens at all.

A delegated EOA must implement:

| Callback | Returns | Standard |
|---|---|---|
| `onERC721Received` | `0x150b7a02` | ERC-721 |
| `onERC1155Received` | `0xf23a6e61` | ERC-1155 |
| `onERC1155BatchReceived` | `0xbc197c81` | ERC-1155 |

All three can be `pure` functions (no state reads or writes), which eliminates any reentrancy concern from the callback. `supportsInterface` should also advertise `IERC721Receiver` and `IERC1155Receiver`.

Without these callbacks, a delegated EOA that previously received ERC-721/ERC-1155 tokens as a plain EOA (before delegation) would still hold those tokens, but could no longer receive new ones via safe transfer methods.

## The Dual Nonce Problem: EVM Nonce vs EntryPoint Nonce

This is a subtle issue that surfaces when a smart wallet deploys contracts via CREATE.

### Two Independent Nonce Systems

An EIP-7702 smart wallet operates with two completely independent nonces:

1. **EntryPoint nonce**: managed by the ERC-4337 EntryPoint contract. Incremented for every validated UserOperation. Used for UserOp replay protection.
2. **EVM nonce**: the account's transaction nonce stored in the protocol state. Incremented only by `CREATE` opcodes, not by `CALL` or `DELEGATECALL`.

A wallet that has processed 100 UserOperations via `execute()` (which uses CALL internally) still has an EVM nonce of 0 if it has never deployed a contract.

### Why This Matters

The CREATE opcode derives the deployed contract address from `keccak256(rlp([deployer, evmNonce]))`. If you use the EntryPoint nonce instead of the EVM nonce to predict a CREATE address, the prediction is wrong.

For deterministic deployments, CREATE2 avoids this problem entirely: `keccak256(0xff ++ deployer ++ salt ++ keccak256(creationCode))` has no nonce dependency. CREATE2 is recommended when the deployed address must be known in advance.

### Testing Pitfall

In Foundry, `vm.etch` (used to simulate EIP-7702 delegation in tests) copies bytecode onto an address but does **not** modify the EVM nonce. For a fresh address in a test, the nonce starts at 0. However, real EIP-7702 delegation consumes an EOA nonce (the authorization tuple increments it), so production nonces may differ from test nonces. This can cause CREATE address prediction mismatches between tests and production.

The workaround is to query the actual nonce dynamically:

```solidity
uint256 currentNonce = vm.getNonce(alice);
address predicted = vm.computeCreateAddress(alice, currentNonce);
```

Rather than hardcoding an assumed nonce value.

## Residual Risks: What Cannot Be Fixed

These risks are inherent to the EIP-7702 model and have no smart-contract-level mitigation.

### Private Key Compromise

If the EOA's private key is stolen, the attacker has full control. They can:

- Sign valid UserOperations to drain all assets
- Re-delegate to a malicious implementation
- Send legacy transactions that bypass the smart account entirely

There is no multi-sig, guardian, or social recovery in a single-EOA EIP-7702 design. The EOA key is the sole authority by design.

### Re-Delegation to Malicious Implementation

The EOA can re-delegate to any contract at any time by signing a new type-4 transaction. If the owner is tricked into signing an authorization tuple pointing to a malicious implementation, the new code executes in the EOA's context with full access to its storage and assets.

There is no on-chain mechanism to restrict which implementations an EOA can delegate to. This is an inherent property of EIP-7702.

### Legacy Transaction Bypass

Even with delegation active, the EOA can send a regular type-0 or type-2 transaction. This transaction does not go through `validateUserOp` or any smart account logic. It executes directly as a plain EOA transaction.

This means all smart account access control, including `onlyEntryPoint`, `onlyEntryPointOrSelf` and paymaster sponsorship, can be bypassed by the EOA sending a legacy transaction. This is by design (the EOA retains full sovereignty), but protocol integrators must be aware of it.

### Delegation Revocation During Pending UserOps

An EOA revokes delegation by sending a new type-4 transaction with a different or null implementation. If it does so while UserOperations are in the mempool, those UserOps will fail at execution time because the bytecode is no longer available at the EOA's address.

### Storage Persistence Across Re-Delegation

Storage survives re-delegation because it lives on the EOA, not the implementation. If the EOA re-delegates to a new implementation with a different storage layout, old state can be misinterpreted. ERC-7201 namespaced storage mitigates but does not fully eliminate this risk.

More specifically, the `Initializable._initialized` flag persists. If the new implementation does not use `Initializable`, the flag exists in storage but is never checked, so the initialization guard is effectively bypassed.

## Protocol Integration Warnings

For protocols that interact with EIP-7702 accounts:

- **Do not cache `EXTCODEHASH`**: the code can change or disappear if delegation is revoked.
- **Do not cache `isValidSignature` results**: delegation can change between calls, altering the signature validation logic.
- **Do not assume `code.length > 0` is permanent**: an EIP-7702 account can become a regular EOA mid-block if delegation is revoked.
- **Flash loan protocols**: be aware that an EIP-7702 account can transition from "has code" to "no code" within a single block.

## Conclusion

An EIP-7702 smart account runs contract code in the EOA's own context, which removes the proxy but adds attack surfaces of its own; most can be closed in the contract, and a few cannot.

- **Execution model.** After delegation, `address(this)` is the EOA, storage lives on the EOA, the EOA keeps its private key, and no proxy or admin key is involved.
- **Front-running `initialize()` is the critical threat** when the account stores mutable configuration such as the EntryPoint. Requiring `msg.sender == address(this)` and sending the authorization and the `initialize()` call in the same type-4 transaction removes the window; an immutable EntryPoint removes the attack at the cost of flexibility.
- **Access control.** `onlyEntryPointOrSelf` gates every execution function and `onlyEntryPoint` gates `validateUserOp`. Before initialization `entryPoint()` is `address(0)`, so the account is inert but not exploitable.
- **Re-initialization** is blocked by `Initializable`, whose state sits in ERC-7201 namespaced storage on each EOA; the guard is lost if the EOA re-delegates to an implementation that does not check it.
- **Signatures** are protected in three layers: ECDSA recovery must return the EOA, the EntryPoint nonce blocks UserOperation replay, and the ERC-7739 domain, which contains `address(this)`, blocks cross-account replay while keeping the signed content readable.
- **Operational points.** Supporting a self-funded prefund removes the dependency on a paymaster; the delegated EOA has code, so it needs ERC-721 and ERC-1155 receiver callbacks; and a `CREATE` address depends on the EVM nonce, not the EntryPoint nonce, which makes `CREATE2` the choice for predictable addresses.
- **Residual risks have no contract-level fix:** key compromise, re-delegation to a malicious implementation, legacy transactions that bypass the account, revocation while UserOperations are pending, and storage that persists across re-delegation.
- **Integrators** should not cache `EXTCODEHASH` or `isValidSignature` results, nor assume that `code.length > 0` is permanent.

The diagram summarises the threat model: each threat on the left leads to the check that stops it, and the residual risks lead to no contract-level fix.

```mermaid
flowchart LR
    T1["Front-running initialize()"] --> C1["Only the EOA may call it, in the same type-4 transaction as the delegation"]
    T2["Unauthorized execute or deploy"] --> C2["onlyEntryPointOrSelf"]
    T3["Re-initialization"] --> C3["Initializable guard in ERC-7201 storage"]
    T4["Signature replay"] --> C4["Signer must be the EOA, EntryPoint nonce, ERC-7739 domain"]
    T5["Paymaster outage"] --> C5["Self-funded prefund path"]
    R["Key compromise, malicious re-delegation, legacy transaction bypass, storage across re-delegation"] --> N["No contract-level fix"]
```

![Mindmap of the EIP-7702 threat model covering initialization, access control, gas model, token receivers, signature security, contract deployment, residual risks and protocol integration]({{site.url_complet}}/assets/article/blockchain/ethereum/eip-7702/EIP-7702-threat-model.png)

## Annex

### Key Terms

The table defines the terms the threat model uses, from the delegation mechanism to the account's guards.

| Term | Definition |
|------|------------|
| **EIP-7702** | The protocol change that lets an EOA delegate its code to a deployed implementation contract. |
| **Type-4 transaction** | The EIP-7702 transaction type (`0x04`), which carries an authorization list alongside a normal call. |
| **Authorization tuple** | An entry `[chain_id, address, nonce, y_parity, r, s]` of the authorization list, signed by the EOA, naming the implementation to delegate to. |
| **Delegation indicator** | The value `0xef0100 || address` written to the EOA's code field, which makes calls to the EOA execute the implementation's code. |
| **Re-delegation** | A new authorization by the EOA pointing to another implementation, or revoking the delegation; storage on the EOA is kept. |
| **UserOperation** | The ERC-4337 object a user signs instead of a transaction, validated and executed through the EntryPoint. |
| **EntryPoint** | The ERC-4337 singleton contract that validates UserOperations, manages their nonces and executes them. |
| **Paymaster** | An ERC-4337 contract that pays a UserOperation's gas; with one attached, `missingAccountFunds` is 0. |
| **Prefund** | The amount (`missingAccountFunds`) a self-funded account pays the EntryPoint during `validateUserOp`. |
| **`SIG_VALIDATION_FAILED`** | The value 1 returned by `validateUserOp` for an invalid signature, which makes the EntryPoint reject the operation. |
| **Front-running** | Getting a transaction executed before a pending one that was seen in the mempool, here to call `initialize()` first. |
| **`Initializable`** | OpenZeppelin's guard that lets an `initializer` function run once, with its state kept in ERC-7201 storage. |
| **ERC-7201 namespaced storage** | A storage layout in which a struct lives at a slot derived from a namespace string, avoiding collisions with other layouts. |
| **`onlyEntryPointOrSelf`** | The modifier that admits only the trusted EntryPoint or the EOA itself to the execution and deployment functions. |
| **ERC-7739** | Nested EIP-712 rehashing that binds an ERC-1271 signature to one account's domain while keeping the original typed data readable. |
| **EVM nonce** | The account nonce kept in protocol state, which `CREATE` uses to derive the deployed address. |
| **Legacy transaction** | A type-0 or type-2 transaction sent by the delegated EOA directly, which runs none of the smart account's logic. |

## Frequently Asked Questions

**Q: The implementation's constructor runs at deployment. Why does the delegated EOA still need an `initialize()` call?**

The constructor writes to the implementation contract's own storage. After delegation the code runs on the EOA, whose storage is empty, so configuration such as the trusted EntryPoint has to be written there by a separate call. That call is what an attacker can try to make first.

**Q: How does `msg.sender == address(this)` remove the front-running window?**

Under EIP-7702 only the EOA can send a transaction in which `msg.sender` equals the EOA's address. The EOA puts the authorization tuple and a call to its own `initialize()` in one type-4 transaction, so delegation and initialization happen together and there is no moment when the account is delegated but unconfigured for someone else to claim.

**Q: Why is a signature that is valid on Alice's account rejected on Bob's?**

For ERC-1271 checks the account uses ERC-7739, whose signed data includes an EIP-712 domain separator containing `address(this)`. On Alice's account that is Alice's address and on Bob's it is Bob's, so the domain separators differ and a signature made for one does not verify on the other, even if one key controls both.

**Q: What can the EOA's key do that the account's access control cannot stop?**

Everything a plain EOA can do:

- send a legacy transaction that never goes through `validateUserOp`, bypassing `onlyEntryPoint`, `onlyEntryPointOrSelf` and paymaster rules;
- re-delegate to any implementation, including a malicious one, with full access to the EOA's storage and assets;
- revoke the delegation while UserOperations are pending, which makes them fail.

A stolen key therefore gives full control, and a single-EOA EIP-7702 design has no multi-signature, guardian or social recovery to fall back on.

**Q: Why can a `CREATE` address predicted in a Foundry test differ from the one deployed in production?**

`CREATE` derives the address from the deployer's EVM nonce, not from the EntryPoint nonce. In tests, `vm.etch` simulates the delegation without touching the EVM nonce, while a real delegation consumes a nonce through the authorization tuple. Querying the nonce with `vm.getNonce` before predicting, or deploying with `CREATE2`, avoids the mismatch.

**Q: Why must a delegated EOA implement the ERC-1155 receiver callbacks?**

After delegation the EOA has code, and ERC-1155 transfers check whether a recipient with code implements the receiver interface. ERC-1155 has no non-safe transfer, so without `onERC1155Received` the account cannot receive ERC-1155 tokens at all; tokens it received before delegation stay in place.

**Q: A protocol caches the result of `isValidSignature` for an EIP-7702 account. What can go wrong?**

The cached answer can stop being true. The EOA can re-delegate, which changes the validation code, or revoke the delegation, which removes the code entirely, even within the same block. Re-delegation also leaves old storage behind for a new implementation to read under another layout. The protocol should check the signature each time and not treat `EXTCODEHASH` or `code.length > 0` as permanent.

## Gaps

The points below are not settled by the article or its sources and are worth checking before relying on it.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The mindmap's node "Foundry vm.etch increments EVM nonce" contradicts the body, which says `vm.etch` does not modify the EVM nonce. The body is right: the Foundry reference describes `etch` only as setting the bytecode of an address, with no effect on the nonce named. | The cover image teaches the opposite of the text. | [Foundry reference, `etch` cheatcode](https://getfoundry.sh/reference/cheatcodes/etch), undated, accessed 2026-12-29; then the mindmap source. |
| The dual-nonce section says the EVM nonce is "incremented only by `CREATE` opcodes" and that a wallet that never deployed a contract still has an EVM nonce of 0. For a delegated EOA this is wrong: every transaction the EOA sends increments its nonce, and every authorization tuple it signs increments it once more when processed, so a delegated EOA always has a nonce of at least 1. The 0 holds only for a contract-free test address set up with `vm.etch`. | The example of an EVM nonce of 0 does not hold for a delegated EOA, and a `CREATE` address predicted from it is wrong. | [EIP-7702: Set Code for EOAs](https://eips.ethereum.org/EIPS/eip-7702), section Behavior, step 9, created 2024-05-07, accessed 2026-12-29. |
| The atomic fix relies on the authorization list being processed before the transaction's call executes, which the article states without citing the EIP's section. Checked: EIP-7702 processes the list "before the execution portion of the transaction begins, but after the sender's nonce is incremented". | The self-call to `initialize()` sees the delegated code only because of this order. | [EIP-7702](https://eips.ethereum.org/EIPS/eip-7702), section Behavior, accessed 2026-12-29. |
| The source repository link points to `github.com/smart-wallet-7702`, which returned HTTP 404 on 2026-12-29 (no GitHub user or organisation of that name), and no commit of `SmartAccount7702` or of its tests is pinned. | The code and tests shown cannot be compared with the version analysed, and the reference leads nowhere. | The author's repository for `SmartAccount7702`, to be linked with a commit. |
| The `SignerEIP7702` and ERC-7739 references point to the OpenZeppelin documentation home page, with no contract page or version. | The behaviour quoted from OpenZeppelin cannot be tied to a release. | The signer and ERC-7739 pages of the [OpenZeppelin Contracts 5.x documentation](https://docs.openzeppelin.com/contracts/5.x/). |
| The statement that the EntryPoint catches a failed prefund "in its own post-validation accounting" and reverts the UserOperation is not tied to EntryPoint code. | The self-funded mode's failure behaviour depends on it. | The EntryPoint's validation code and [ERC-4337](https://eips.ethereum.org/EIPS/eip-4337). |
| "ERC-7201 namespaced storage mitigates but does not fully eliminate" storage misinterpretation after re-delegation, without saying which layouts still collide. | A reader cannot judge the remaining risk. | [ERC-7201](https://eips.ethereum.org/EIPS/eip-7201) and the storage layout of the implementations an EOA may switch between. |
| The prerequisites were added from general knowledge. The ERC-4337 roles and the `SIG_VALIDATION_FAILED` value of 1, the EIP-712 domain fields and the `etch` cheatcode were later checked; the constructor-versus-initializer point and mempool front-running were not re-read. | The two unchecked points frame the threat model. | [ERC-4337](https://eips.ethereum.org/EIPS/eip-4337), [EIP-712](https://eips.ethereum.org/EIPS/eip-712) and the [Foundry cheatcode reference](https://getfoundry.sh/reference/cheatcodes/etch), accessed 2026-12-29. |

## References

- [EIP-7702: Set Code for EOAs](https://eips.ethereum.org/EIPS/eip-7702)
- [ERC-4337: Account Abstraction Using Alt Mempool](https://eips.ethereum.org/EIPS/eip-4337)
- [ERC-7739: Readable Typed Signatures for Smart Accounts](https://eips.ethereum.org/EIPS/eip-7739)
- [OpenZeppelin Contracts — SignerEIP7702](https://docs.openzeppelin.com/contracts/5.x/)
- [OpenZeppelin Contracts — ERC7739 (draft)](https://docs.openzeppelin.com/contracts/5.x/)
- [OpenZeppelin Contracts — Initializable](https://docs.openzeppelin.com/contracts/5.x/api/proxy#Initializable)
- [Foundry Book — Cheatcodes](https://book.getfoundry.sh/cheatcodes/)
- [SmartAccount7702 — Source Repository](https://github.com/smart-wallet-7702)

### Related articles

- [EIP-7702: Set Code for EOAs - Overview]({{site.url_complet}}/2025/05/09/eip-7702-overview/)
- [ERC-4337: Account Abstraction Using Alt Mempool]({{site.url_complet}}/2025/05/02/erc-4337-overview/)
- [Nonce Management and CREATE2 in ERC-4337 Smart Wallets]({{site.url_complet}}/2026/02/17/nonce-management-create2-smart-wallets-erc4337/)
- [ERC-1271 and ERC-7913 Signature Verification — OpenZeppelin, Solady, Coinbase Smart Wallet, and Solarity Solidity Library]({{site.url_complet}}/2026/02/13/erc1271-erc7913-signature-verification-comparison/)
- [OpenZeppelin ERC-4337 Account contract Overview]({{site.url_complet}}/2025/12/13/erc4337-oz-account/)
