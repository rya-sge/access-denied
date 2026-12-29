---
layout: post
title: "SenderCreator in ERC-4337 — Deploying Accounts and Reading Counterfactual Addresses"
date:   2026-07-23
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: blockchain ethereum solidity security
tags: blockchain ethereum solidity erc-4337 account-abstraction entrypoint sender-creator eip-7702 create2
description: How the ERC-4337 SenderCreator deploys accounts for the EntryPoint, how getSenderAddress reveals a counterfactual address, and what changed from v0.6 to v0.9.
image: /assets/article/blockchain/ethereum/erc-4337/sendercreator-mindmap.png
isMath: false
---

In ERC-4337, a smart account is usually deployed the first time it sends a `UserOperation`. The contract that performs that deployment is not the `EntryPoint` itself but a small, deliberately powerless helper: `SenderCreator`. This article explains what `SenderCreator` does, why the account-abstraction design routes deployment through a separate "neutral" address, how external tooling uses it indirectly through `getSenderAddress` to compute a counterfactual account address, and how the contract evolved between EntryPoint v0.6 and v0.9.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes the reader knows Solidity and the general idea of account abstraction; the mechanisms below are used in the body without being derived.

- **UserOperation and `handleOps`.** In ERC-4337 a user signs a `UserOperation` instead of a transaction; a bundler collects several of them and submits one `handleOps` call to the EntryPoint, which validates every operation before executing any. The [ERC-4337 overview]({{site.url_complet}}/2025/05/02/erc-4337-overview/) covers the full flow.
- **`CREATE2` addresses.** `CREATE2` derives the new contract's address from the deployer's address, a salt and the hash of the creation code, so the address is known before anything is deployed. A factory that deploys accounts with `CREATE2` is what makes a counterfactual address possible; [Nonce Management and CREATE2 in ERC-4337 Smart Wallets]({{site.url_complet}}/2026/02/17/nonce-management-create2-smart-wallets-erc4337/) goes into the derivation.
- **The low-level `call` in assembly.** `call(gas, address, value, inOffset, inSize, outOffset, outSize)` returns 1 on success and 0 on failure and copies up to `outSize` bytes of return data to memory at `outOffset`. A failed call does not revert the caller unless the caller chooses to.
- **`eth_call` and revert data.** `eth_call` runs a call against the current state without creating a transaction, so nothing is committed. When the call reverts, the node returns the revert data, which for a custom error is its 4-byte selector followed by the ABI-encoded arguments.
- **Custom errors.** Solidity can revert with a typed error such as `NotFromEntryPoint(address,address,address)` instead of a string, and since Solidity 0.8.26 the compiler accepts such an error as the second argument of `require`. The caller can decode which error occurred and with which values.
- **EIP-7702 delegation.** An EOA can sign an authorization that sets its code to a delegation designator, the prefix `0xef0100` followed by an implementation address, so calls to the EOA run that implementation's code. The [EIP-7702 overview]({{site.url_complet}}/2025/05/09/eip-7702-overview/) explains the transaction type that carries it.

## What SenderCreator is

`SenderCreator` is a helper contract deployed by the `EntryPoint` in its constructor. Its job description sits in a single sentence in the source header:

```solidity
/**
 * Helper contract for EntryPoint, to call userOp.initCode from a "neutral" address,
 * which is explicitly not the entryPoint itself.
 */
contract SenderCreator is ISenderCreator {
```

An ERC-4337 `UserOperation` carries an `initCode` field. When the account does not yet exist on-chain, `initCode` tells the EntryPoint how to create it. The layout is fixed:

- **First 20 bytes**: the address of an account factory contract.
- **Remaining bytes**: the calldata to send to that factory, which typically encodes a `createAccount(owner, salt)` call.

The EntryPoint never calls the factory directly. It hands the `initCode` to `SenderCreator`, which splits off the factory address, calls the factory with the remaining calldata, and returns whatever address the factory reports. The factory is expected to deploy the account with `CREATE2` so the resulting address is deterministic.

The EntryPoint holds one immutable reference to its helper, created at construction time:

```solidity
SenderCreator private immutable _senderCreator = new SenderCreator();
```

Because the EntryPoint is the deployer, the `SenderCreator` records the EntryPoint address in its own constructor and later uses it for access control (from v0.8 onward, discussed below):

```solidity
address public immutable entryPoint;

constructor(){
    entryPoint = msg.sender;
}
```

## Anatomy of the contract

The contract exposes two functions, both declared in `ISenderCreator`.

### createSender

`createSender` is the classic deployment path. It validates the caller, extracts the factory address, and performs a low-level `call` to the factory, copying back exactly 32 bytes as the returned sender address:

```solidity
function createSender(
    bytes calldata initCode
) external returns (address sender) {
    require(msg.sender == entryPoint, NotFromEntryPoint(msg.sender, address(this), entryPoint));
    address factory = address(bytes20(initCode[0 : 20]));

    bytes memory initCallData = initCode[20 :];
    bool success;
    assembly ("memory-safe") {
        success := call(
            gas(),
            factory,
            0,
            add(initCallData, 0x20),
            mload(initCallData),
            0,
            32
        )
        if success {
            sender := mload(0)
        }
    }
}
```

Two properties matter for callers. First, on a failed factory call the function does not revert; it simply leaves `sender` as the zero address, and the EntryPoint interprets that zero as a deployment failure. Second, the factory is called with `value = 0`, so a factory that needs funding must obtain it elsewhere (for example from the account's own prefund logic).

### initEip7702Sender

The second function, added in v0.8, supports EIP-7702 accounts. Under EIP-7702 the account already has code, because the EOA delegated to an implementation through an authorization tuple, so there is nothing to deploy. What may still be needed is a one-time initialization call into that account. `initEip7702Sender` performs exactly that call and, unlike `createSender`, bubbles up a descriptive revert on failure:

```solidity
function initEip7702Sender(
    address sender,
    bytes memory initCallData
) external {
    require(msg.sender == entryPoint, NotFromEntryPoint(msg.sender, address(this), entryPoint));
    bool success;
    assembly ("memory-safe") {
        success := call(gas(), sender, 0, add(initCallData, 0x20), mload(initCallData), 0, 0);
    }
    if (!success) {
        bytes memory result = Exec.getReturnData(REVERT_REASON_MAX_LEN);
        revert IEntryPoint.FailedOpWithRevert(0, "AA13 EIP7702 sender init failed", result);
    }
}
```

The interface documents that this call is idempotent by design: it "can be called multiple times as long as an appropriate initCode is supplied," and the EntryPoint has already verified that `sender` is a genuine EIP-7702 delegate before invoking it.

## The neutral-address rationale

`SenderCreator` is a separate contract rather than a function on the EntryPoint, and the reason is trust isolation. A factory is arbitrary, user-supplied code, and whatever contract calls it becomes its `msg.sender`. If the EntryPoint called the factory directly, a malicious or buggy factory would run with the EntryPoint as its caller and could try to re-enter privileged EntryPoint functions (deposit accounting, withdrawals, staking) that trust `msg.sender`.

Routing the call through `SenderCreator` closes that door. The factory sees `SenderCreator` as its caller, and `SenderCreator` holds no deposits, no stake, and no authority anywhere in the system. A factory that turns hostile can, at worst, abuse a powerless relay. The following diagram shows where the boundary sits.

![The bundler calls the EntryPoint, which calls SenderCreator, which calls the untrusted factory that deploys the account; the factory sees SenderCreator, not the EntryPoint, as its caller]({{site.url_complet}}/assets/article/blockchain/ethereum/erc-4337/sendercreator-architecture-concept.png)

## How the EntryPoint uses it

During `handleOps`, the EntryPoint calls the internal `_createSenderIfNeeded` for every operation that carries a non-empty `initCode`. That function decides between three outcomes: skip an already-deployed account, initialize an EIP-7702 account, or deploy a fresh account through the factory.

The deployment branch calls `createSender` with an explicit gas ceiling taken from the operation's `verificationGasLimit`, then applies three post-conditions:

- **AA13** — the returned address must be non-zero, otherwise the factory call failed or ran out of gas.
- **AA14** — the returned address must equal the `sender` declared in the `UserOperation`, so the account cannot be deployed to an unexpected address.
- **AA15** — the returned address must now contain code, proving the factory created the account.

```solidity
address sender1 = senderCreator().createSender{
        gas: opInfo.mUserOp.verificationGasLimit
    }(initCode);
if (sender1 == address(0))
    revert FailedOp(opIndex, "AA13 initCode failed or OOG");
if (sender1 != sender)
    revert FailedOp(opIndex, "AA14 initCode must return sender");
if (sender1.code.length == 0)
    revert FailedOp(opIndex, "AA15 initCode must create sender");
```

If the account already has code, the EntryPoint ignores the supplied `initCode` and emits `IgnoredInitCode` instead of reverting, which keeps a bundle from failing just because two operations both include the same deployment. The full path is shown below.

![handleOps sequence: an existing sender gets IgnoredInitCode; otherwise createSender runs with a gas limit, the factory deploys the account with CREATE2 and the AA13 to AA15 checks follow]({{site.url_complet}}/assets/article/blockchain/ethereum/erc-4337/sendercreator-deploy-workflow.png)

## Reading an address without deploying

Bundlers, SDKs, and dApps frequently need the account address *before* it exists: to display it to a user, to receive funds at it, or to set it as the `sender` of the very operation that will deploy it. That address is called the counterfactual address, and the canonical on-chain way to obtain it is `EntryPoint.getSenderAddress`:

```solidity
function getSenderAddress(bytes calldata initCode) external virtual {
    address sender = senderCreator().createSender(initCode);
    revert SenderAddressResult(sender);
}
```

The mechanism is a controlled dry run. `getSenderAddress` executes the factory through `createSender`, captures the address the deployment would produce, and then reverts with `SenderAddressResult(sender)`. The revert serves two purposes at once: it rolls back the deployment that just happened inside the call frame, and it carries the address back to the caller inside the error payload. A caller invokes the function with `eth_call`, so no transaction is mined and no state is committed, then decodes the address from the revert data:

```solidity
try entryPoint.getSenderAddress(initCode) {
    // unreachable: the function always reverts
} catch (bytes memory reason) {
    // strip the SenderAddressResult selector, decode the address
}
```

Using a distinct error type lets the caller separate the success case from a genuine factory failure. If the factory reverts for a real reason, that error surfaces instead of `SenderAddressResult`, signalling a broken `initCode`.

![getSenderAddress sequence: eth_call to the EntryPoint, createSender runs the factory, the EntryPoint reverts with SenderAddressResult and the caller decodes the address]({{site.url_complet}}/assets/article/blockchain/ethereum/erc-4337/sendercreator-getsenderaddress-workflow.png)

There is an access-control subtlety here that is easy to miss. From v0.8 onward, `createSender` reverts unless the caller is the EntryPoint. A third party therefore cannot call `SenderCreator.createSender` directly to probe an address; the only sanctioned route is `EntryPoint.getSenderAddress`, which reaches `createSender` from the EntryPoint context so the check passes. In v0.6 and v0.7, by contrast, `SenderCreator` had no such guard, and anyone could call `createSender` directly. Off-chain SDKs may also skip the contract entirely and compute the CREATE2 address locally, but `getSenderAddress` remains the authoritative answer because it runs the real factory.

## What changed across EntryPoint versions

`SenderCreator` has existed as a distinct helper since the early EntryPoint releases, but its responsibilities and its access control grew over time. The table summarizes the trajectory, read from the tagged releases v0.6.0 to v0.9.0 of the reference implementation.

| Version | Access control on `createSender` | EIP-7702 support | Notable |
|---|---|---|---|
| v0.6 | None — any caller | No | Minimal relay; `createSender` only; failure returns `address(0)`. |
| v0.7 | None — any caller | No | Same shape as v0.6; no `entryPoint` immutable, no constructor. |
| v0.8 | `require(msg.sender == entryPoint, "AA97 should call from EntryPoint")` | Yes | Adds `entryPoint` immutable set in constructor, `initEip7702Sender`, and the `ISenderCreator` interface. |
| v0.9 | `require(msg.sender == entryPoint, NotFromEntryPoint(...))` | Yes | Replaces the `AA97` string revert with the typed error `NotFromEntryPoint(msgSender, entity, entryPoint)`. |

Three transitions are worth calling out.

- **v0.7 to v0.8, access control appears.** Earlier versions left `createSender` open because a permissionless relay with no privileges is harmless to call. Version 0.8 introduced `initEip7702Sender`, which calls straight into a user account, so restricting the helper to the EntryPoint became necessary. The team recorded the deploying EntryPoint as an immutable and gated both functions with `require(msg.sender == entryPoint, "AA97 should call from EntryPoint")`.
- **v0.7 to v0.8, EIP-7702 enters the picture.** Alongside the new function, `ISenderCreator` gained `initEip7702Sender`, and the EntryPoint's `_createSenderIfNeeded` learned to branch on `_isEip7702InitCode` and dispatch to it. This is also when `getSenderAddress` picked up the notice that it "cannot be used for EIP-7702 derived contracts," since those accounts have no factory to run.
- **v0.8 to v0.9, string reverts become typed errors.** The behaviour is identical, but the guard moved from the string `"AA97 should call from EntryPoint"` to a custom error, `NotFromEntryPoint(address msgSender, address entity, address entryPoint)`, declared on the contract. The typed error carries the offending caller, the helper's own address, and the expected EntryPoint, which makes off-chain debugging and revert decoding cleaner. Aside from that substitution, the v0.8 and v0.9 `SenderCreator` files are the same.

## SenderCreator and EIP-7702

EIP-7702 changes the account lifecycle enough that half of `SenderCreator` no longer applies. An EIP-7702 account is an EOA whose code points at an implementation through a signed authorization tuple. There is no factory and no `CREATE2`, and the account address is simply the EOA address, fixed by its key.

Two consequences follow. First, deployment is replaced by initialization: the EntryPoint routes EIP-7702 `initCode` to `initEip7702Sender`, which calls into the already-code-bearing EOA rather than creating anything. Second, `getSenderAddress` is meaningless for these accounts, which is exactly what its `@notice` warns, because there is no counterfactual address to compute when the sender is the EOA itself. For an EIP-7702 smart wallet, where the EOA delegates directly to the account implementation and then initializes itself, `SenderCreator` is only relevant through the EIP-7702 initialization branch, never through the factory deployment branch.

## Conclusion

`SenderCreator` is a small contract that carries a specific security responsibility: it is the neutral hand that touches untrusted factory code so the EntryPoint never has to. Its `createSender` function deploys accounts during `handleOps` and, through `getSenderAddress`, lets external tooling read a counterfactual address by running the factory and reverting. Across versions the contract gained an access-control guard and an EIP-7702 initialization path in v0.8, and a typed `NotFromEntryPoint` error in v0.9, while its core role stayed constant.

The diagram summarises these claims: the relay between the EntryPoint and the factory, its two uses, and the three steps of its version history.

![The EntryPoint calls SenderCreator, a relay with no funds and none of the EntryPoint's authority that touches the factory code; handleOps uses it to deploy, getSenderAddress to read a counterfactual address; v0.8 adds the guard, v0.9 the typed error]({{site.url_complet}}/assets/article/blockchain/ethereum/erc-4337/sendercreator-conclusion-summary.png)

The mindmap below summarizes the pieces.

![Mindmap of SenderCreator covering its purpose, its two functions, its use by the EntryPoint and by off-chain tools, the version history and the EIP-7702 caveat]({{site.url_complet}}/assets/article/blockchain/ethereum/erc-4337/sendercreator-mindmap.png)

## Annex

### Key Terms

The table defines the contracts, functions and errors the article refers to, in the order a reader meets them in a deployment.

| Term | Definition |
|------|------------|
| **SenderCreator** | Helper contract deployed by the EntryPoint that calls a UserOperation's `initCode` from a neutral, privilege-free address to create or initialize the sender account. |
| **EntryPoint** | The central ERC-4337 singleton that validates and executes UserOperations and holds account and paymaster deposits. |
| **initCode** | A UserOperation field of 20 bytes of factory address followed by factory calldata, used to deploy the account when it does not yet exist. |
| **Account factory** | User-supplied contract that deploys a smart account, typically with `CREATE2`, when called by `SenderCreator`. |
| **Counterfactual address** | The deterministic address a smart account will have once deployed, known in advance and usable before any code exists there. |
| **getSenderAddress** | EntryPoint function that computes the counterfactual address by running the factory and reverting with `SenderAddressResult`. |
| **SenderAddressResult** | The custom error `getSenderAddress` reverts with to carry the computed sender address back to an off-chain caller. |
| **createSender** | `SenderCreator` function that splits `initCode`, calls the factory, and returns the created account address or the zero address on failure. |
| **initEip7702Sender** | `SenderCreator` function, added in v0.8, that calls initialization data into an already-delegated EIP-7702 account instead of deploying one. |
| **NotFromEntryPoint** | The typed error introduced in v0.9 that replaces the v0.8 `AA97` string revert when a caller other than the EntryPoint invokes `SenderCreator`. |

### Security Implementation Checklist

The properties below are the ones that make a `SenderCreator`-style deployment relay safe rather than merely functional. They are useful when reviewing the EntryPoint or any contract that deploys untrusted factory code on another contract's behalf.

#### Isolation and access control

A relay that carries authority, or that anyone can call, turns untrusted factory code into a path to privileged functions; these rows keep the relay powerless and reserved to its coordinator.

| Check | Security requirement | Failure mode if violated |
|:---:|------------|------------|
| ☐ | Factory `initCode` is called from a dedicated helper, not from the privileged coordinator (EntryPoint), so the factory's `msg.sender` carries no authority. | A malicious factory re-enters privileged functions that trust `msg.sender` and drains deposits or corrupts accounting. |
| ☐ | The helper records the deploying coordinator as an immutable and rejects any other caller (`msg.sender == entryPoint`). | An arbitrary caller drives `initEip7702Sender` into user accounts, or probes deployments outside the sanctioned path. |
| ☐ | The helper holds no deposits, stake, or privileges anywhere in the protocol. | A compromised helper becomes a lever for stealing funds or forging authorization. |

#### Deployment correctness

A factory reports its own result, so the coordinator has to check that report before trusting it; these rows are the post-conditions AA13 to AA15 and the gas bound.

| Check | Security requirement | Failure mode if violated |
|:---:|------------|------------|
| ☐ | The returned sender is checked non-zero (AA13) before it is trusted. | A silently failed factory call is treated as a successful deployment. |
| ☐ | The returned sender must equal the `UserOperation.sender` (AA14). | The account is deployed to an attacker-chosen address that differs from the one validated and funded. |
| ☐ | The deployed sender must contain code afterward (AA15). | An empty or self-destructing factory passes validation without creating a usable account. |
| ☐ | Deployment runs under an explicit gas ceiling derived from `verificationGasLimit`. | An unbounded factory call enables griefing or gas exhaustion of the bundle. |

#### EIP-7702 handling

An EIP-7702 account already has code and an address fixed by its key, so the deployment path does not apply to it; these rows keep the two paths apart.

| Check | Security requirement | Failure mode if violated |
|:---:|------------|------------|
| ☐ | EIP-7702 accounts are initialized, not deployed; the sender is confirmed to be a genuine delegate before `initEip7702Sender` runs. | A non-delegated address is called with attacker calldata, or a factory deployment is attempted on code that already exists. |
| ☐ | `getSenderAddress` is documented and treated as inapplicable to EIP-7702 senders. | Tooling derives a bogus counterfactual address for an account whose address is just the EOA. |

## Frequently Asked Questions

**Q: Why does the EntryPoint delegate account creation to a separate contract instead of calling the factory itself?**

For trust isolation. The factory is arbitrary user code, and it runs with its caller as `msg.sender`. If the EntryPoint were the caller, a hostile factory could try to re-enter privileged EntryPoint functions that trust `msg.sender`, such as deposit or withdrawal accounting. `SenderCreator` is a neutral relay with no funds and no privileges, so a hostile factory can only abuse something powerless.

**Q: What exactly does `createSender` return when the factory call fails?**

The zero address. `createSender` does not revert on a failed factory call; the inline assembly only writes `sender` when the call succeeds, leaving it as `address(0)` otherwise. The EntryPoint then converts that zero into an `AA13 initCode failed or OOG` failure. This is different from `initEip7702Sender`, which does revert with a descriptive `FailedOpWithRevert` on failure.

**Q: How does `getSenderAddress` return a value if it always reverts?**

It uses the revert as a data channel: the function runs the factory through `createSender`, obtains the address the deployment would produce, then reverts with `SenderAddressResult(sender)`. The revert rolls back the deployment so nothing persists, and the address travels back inside the error payload. A caller invokes it with `eth_call` and decodes the address from the revert reason. It cannot be a `view` function because it performs a state-changing factory call.

**Q: Can a third party call `SenderCreator.createSender` directly to learn an address?**

Not from v0.8 onward. Since v0.8, `createSender` reverts unless `msg.sender` is the EntryPoint, so a direct call from an external account fails. The supported route is `EntryPoint.getSenderAddress`, which calls `createSender` from the EntryPoint context so the guard passes. In v0.6 and v0.7 the guard did not exist, and direct calls were possible.

**Q: Combining the version history with the EIP-7702 behaviour, why did access control become necessary precisely in v0.8?**

Because v0.8 introduced `initEip7702Sender`, which calls directly into a user's account with supplied calldata. A permissionless relay is harmless when it only forwards to a factory that deploys a fresh contract, but a function that can call into an existing account must not be open to arbitrary callers.

Adding the `entryPoint` immutable and the `msg.sender == entryPoint` guard in v0.8 restricted both functions to the EntryPoint at the same time the EIP-7702 path was added. Version 0.9 kept the same guard and only upgraded its string revert to the typed `NotFromEntryPoint` error.

**Q: Why does the notice say `getSenderAddress` cannot be used for EIP-7702 accounts?**

Because those accounts have no factory and no `CREATE2` deployment to simulate. An EIP-7702 account is an EOA that delegated to an implementation, and its address is simply the EOA address, already fixed by the key. There is no counterfactual address to compute, so the function's dry-run-a-factory mechanism has nothing to run.

## Gaps

The points below are not settled by the sources the article quotes, or were added from general knowledge or inference, and should be checked before relying on the article.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| The neutral-address rationale in the body, the first FAQ answer and the first checklist row is wrong about the mechanism. A factory that calls back into the EntryPoint is itself `msg.sender` there, and the deposit, withdrawal and stake functions of `StakeManager` act only on `deposits[msg.sender]` in every version from v0.6.0 to v0.9.0, so a direct call would not expose them; `handleOps` also carries a `nonReentrant` guard from v0.6.0 on. The real reason: `initCode` names any target and any calldata, and it runs before any signature check. Called from the EntryPoint's own address, it would let anyone make the EntryPoint call contracts that trust `msg.sender == entryPoint`: an account's `execute`, a paymaster's `postOp`, an aggregator, or the EntryPoint's own `innerHandleOp`, which accepts only calls from `address(this)`. That would break the ERC's "safety against arbitrary hijacking" property. "No authority anywhere" holds up to v0.7 only: from v0.8, factories and EIP-7702 accounts trust `SenderCreator` as their caller, which is a second reason for the v0.8 guard besides `initEip7702Sender`. | The rationale drives the first row of the Security Implementation Checklist and the first FAQ answer. A reviewer who looks for re-entrancy into deposit accounting misses the call that matters, the forged call made with EntryPoint authority. | eth-infinitism, `SenderCreator.sol`, `EntryPoint.sol` (`innerHandleOp`, `handleOps`) and `StakeManager.sol` at tags [v0.6.0](https://github.com/eth-infinitism/account-abstraction/tree/v0.6.0/contracts/core) to [v0.9.0](https://github.com/eth-infinitism/account-abstraction/tree/v0.9.0/contracts/core), accessed 2026-12-29; [ERC-4337](https://eips.ethereum.org/EIPS/eip-4337), section "Security Considerations", accessed 2026-12-29. |
| The current ERC-4337 text requires every factory to check that calls to `createAccount()` come from `entryPoint.senderCreator()`, and every EIP-7702 account to check the same for its initialization function, which the EntryPoint may call more than once; the article covers only the relay's side of that boundary. The reference `SimpleAccountFactory` added that check in v0.8.0. | A factory without this check can be called by anyone, and a 7702 initialization function that can run twice can be re-initialized; the article's checklist covers neither. | The "Factory contracts" and "EIP-7702 delegated Smart Contract Accounts" sections of [ERC-4337](https://eips.ethereum.org/EIPS/eip-4337), accessed 2026-12-29; `SimpleAccountFactory.sol` at tag [v0.8.0](https://github.com/eth-infinitism/account-abstraction/blob/v0.8.0/contracts/accounts/SimpleAccountFactory.sol), accessed 2026-12-29. |
| The `IgnoredInitCode` behaviour for an account that already has code exists only in v0.9; the v0.6.0, v0.7.0 and v0.8.0 EntryPoints revert with `AA10 sender already constructed` instead. | A bundler or SDK that targets v0.6 to v0.8 sees a failed operation where the article describes a skipped deployment. | `_createSenderIfNeeded` in `EntryPoint.sol` at tags [v0.8.0](https://github.com/eth-infinitism/account-abstraction/blob/v0.8.0/contracts/core/EntryPoint.sol) and [v0.9.0](https://github.com/eth-infinitism/account-abstraction/blob/v0.9.0/contracts/core/EntryPoint.sol), accessed 2026-12-29. |
| The source links point to the `develop` branch, not to a tag or commit, while the version table was read from the v0.6.0 to v0.9.0 tags. | Code on `develop` can change after publication, so a quoted snippet may no longer match the link. | Pin each link to the v0.9.0 tag of [eth-infinitism/account-abstraction](https://github.com/eth-infinitism/account-abstraction/blob/develop/contracts/core/SenderCreator.sol) or to a commit. |
| The article does not say how the EntryPoint recognises an EIP-7702 `initCode`; in v0.8.0 and v0.9.0, `_isEip7702InitCode` checks that the first 20 bytes of `initCode` are the marker `0x7702` padded with zeros, and the initialization call is made only when `initCode` is longer than 20 bytes. | A tool that builds EIP-7702 operations has to produce exactly that layout. | `Eip7702Support.sol` and `_createSenderIfNeeded` at tag [v0.9.0](https://github.com/eth-infinitism/account-abstraction/blob/v0.9.0/contracts/core/Eip7702Support.sol) of the reference implementation, accessed 2026-12-29. |
| "A factory that needs funding must obtain it elsewhere (for example from the account's own prefund logic)" has no source, and the prefund in ERC-4337 is paid to the EntryPoint rather than to a factory. | The example may point a factory author in the wrong direction. | The prefund and deposit rules in [ERC-4337](https://eips.ethereum.org/EIPS/eip-4337). |
| The prerequisites on the assembly `call` semantics and `eth_call` revert data were written from general knowledge. Custom errors in `require` date from Solidity 0.8.26, and the delegation designator (the `0xef0100` prefix followed by an address) is in EIP-7702 and in the reference implementation's `Eip7702Support.sol`. | They frame how the code excerpts are read. | The Solidity documentation on errors and inline assembly; Solidity team, [Misordered Named Parameters in require with Custom Errors Bug](https://www.soliditylang.org/blog/2026/09/10/misordered-named-parameters-in-require-with-custom-errors-bug/), 2026-09-10, accessed 2026-12-29; [EIP-7702](https://eips.ethereum.org/EIPS/eip-7702), accessed 2026-12-29. |

## References

- [ERC-4337: Account Abstraction Using Alt Mempool](https://eips.ethereum.org/EIPS/eip-4337)
- [EIP-7702: Set EOA account code](https://eips.ethereum.org/EIPS/eip-7702)
- [eth-infinitism/account-abstraction — SenderCreator.sol](https://github.com/eth-infinitism/account-abstraction/blob/develop/contracts/core/SenderCreator.sol)
- [eth-infinitism/account-abstraction — EntryPoint.sol](https://github.com/eth-infinitism/account-abstraction/blob/develop/contracts/core/EntryPoint.sol)
- [account-abstraction v0.7.0 SenderCreator.sol](https://github.com/eth-infinitism/account-abstraction/blob/v0.7.0/contracts/core/SenderCreator.sol)
- [account-abstraction v0.6.0 SenderCreator.sol](https://github.com/eth-infinitism/account-abstraction/blob/v0.6.0/contracts/core/SenderCreator.sol)
- [Claude Code](https://claude.com/product/claude-code)

### Related articles

- [Native Account Abstraction on Aztec, Compared with ERC-4337]({{site.url_complet}}/2026/09/09/aztec-native-account-abstraction-vs-erc-4337/)
- [ERC-4337: Account Abstraction Using Alt Mempool]({{site.url_complet}}/2025/05/02/erc-4337-overview/)
- [Nonce Management and CREATE2 in ERC-4337 Smart Wallets]({{site.url_complet}}/2026/02/17/nonce-management-create2-smart-wallets-erc4337/)
- [Rundler — Inside Alchemy's ERC-4337 Bundler]({{site.url_complet}}/2026/07/30/rundler-alchemy-erc4337-bundler/)
- [EIP-7702: Set Code for EOAs - Overview]({{site.url_complet}}/2025/05/09/eip-7702-overview/)
