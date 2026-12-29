---
layout: post
title: Nonce Management and CREATE2 in ERC-4337 Smart Wallets
date:   2026-02-17
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: blockchain ethereum solidity security wallet
tags: blockchain ethereum solidity erc-4337 eip-7702 smart-wallet nonce create2 account-abstraction
description: The two nonces of an ERC-4337 smart wallet, how CREATE and CREATE2 derive a contract address, and the nonce pitfalls of EIP-7702 delegation in tests.
image: /assets/article/blockchain/ethereum/erc-4337/smart-wallet-nonce-mindmap.png
isMath: false
isMermaid: true
---

When building a smart wallet that deploys contracts through [ERC-4337](https://eips.ethereum.org/EIPS/eip-4337) UserOperations, nonce management becomes a non-trivial problem. The EVM has one nonce, the EntryPoint has another, and [EIP-7702](https://eips.ethereum.org/EIPS/eip-7702) delegation adds a third layer of complexity. This article documents the lessons learned from implementing and testing contract deployment in an EIP-7702 smart account.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes the reader knows Solidity and Ethereum transactions, and uses the following mechanisms without deriving them:

- **ERC-4337 flow.** A smart account does not send transactions itself: it signs UserOperations, a bundler packs them into one `handleOps` call on the singleton EntryPoint contract, and the EntryPoint validates each operation before calling the account. The site's [ERC-4337 overview]({{site.url_complet}}/2025/05/02/erc-4337-overview/) describes the full flow.
- **EIP-7702 delegation.** An EOA signs an authorization that points its address at a contract's code; calls to the EOA then run that code in the EOA's own context, so `address(this)` is the EOA. See [EIP-7702: Set Code for EOAs - Overview]({{site.url_complet}}/2025/05/09/eip-7702-overview/).
- **Contract creation.** `CREATE` and `CREATE2` run the creation code (the init bytecode followed by the ABI-encoded constructor arguments) and store the runtime code it returns at a new address. `CALL` only invokes code that already exists.
- **RLP and address truncation.** RLP is Ethereum's serialisation format for nested lists of byte strings. An address is the last 20 bytes of a 32-byte Keccak-256 hash, which is what the `[12:]` slice in the formulas below means.
- **Starting nonces.** A new EOA starts with nonce 0; since EIP-161, a newly created contract starts with nonce 1.
- **Foundry cheatcodes.** Functions on the `vm` object of a Foundry test that change or read chain state directly, without a transaction: `vm.etch` replaces the code at an address, `vm.getNonce` reads an account's nonce.

## The Dual Nonce System

A fundamental aspect of ERC-4337 smart wallets is that they operate with two independent nonce systems. Confusing these two systems is a common source of bugs, particularly when predicting addresses for CREATE deployments.

### EntryPoint Nonce (ERC-4337 Protocol Level)

The EntryPoint contract maintains its own nonce mapping for each account. This nonce is included in the `PackedUserOperation` struct and is verified during `handleOps`. Its purpose is replay protection: each UserOperation must carry a fresh nonce, or the EntryPoint rejects it.

```solidity
// The EntryPoint tracks nonces per account, per key
// key = 0 is the default key; the sequence auto-increments
uint256 nonce = entryPoint.getNonce(account, 0);
```

The EntryPoint nonce is a 256-bit value split into two parts: a 192-bit key (allowing parallel nonce channels) and a 64-bit sequence number. The key is chosen by the caller, and the sequence auto-increments within each key.

This nonce has no effect on the EVM state. It exists entirely within the EntryPoint's storage and has no relation to the `CREATE` opcode.

### EVM Account Nonce (Protocol Level)

Every Ethereum account has an EVM-level nonce managed by the protocol itself. For EOAs, this nonce increments with each transaction sent. For contracts, it increments with each `CREATE` opcode execution.

```solidity
// The EVM nonce is what determines CREATE addresses
address deployed = computeCreateAddress(deployer, evmNonce);
```

This is the nonce that matters for `CREATE` address derivation. The formula is:

```
address = keccak256(rlp([deployer, nonce]))[12:]
```

### Where Confusion Arises

When a smart wallet deploys a contract via a UserOperation, both nonce systems are involved but at different layers:

1. The **EntryPoint nonce** is consumed when `handleOps` processes the UserOperation
2. The **EVM nonce** is consumed when the `CREATE` opcode executes inside the wallet's `deploy()` function

These two nonces are completely independent. After processing a UserOperation that deploys a contract, the EntryPoint nonce might be `1` while the EVM nonce might be `1` as well, but this is coincidental. They track different things.

## Contract Deployment from a Smart Wallet

A smart wallet built around `execute()` and `executeBatch()` uses the `CALL` opcode internally. 

The `CALL` opcode cannot deploy contracts. Deploying contracts requires the `CREATE` or `CREATE2` opcodes, which means dedicated deployment functions are needed in the wallet contract.

### The deploy() Function

The `deploy()` function wraps the `CREATE` opcode and is restricted to the EntryPoint or the account itself:

```solidity
function deploy(uint256 value, bytes calldata creationCode)
    external
    payable
    virtual
    onlyEntryPointOrSelf
    returns (address deployed)
{
    assembly ("memory-safe") {
        let m := mload(0x40)
        calldatacopy(m, creationCode.offset, creationCode.length)
        deployed := create(value, m, creationCode.length)
        if iszero(deployed) {
            returndatacopy(m, 0x00, returndatasize())
            revert(m, returndatasize())
        }
    }
}
```

The UserOperation encodes a call to this function:

```solidity
bytes memory creationCode = abi.encodePacked(
    type(MyContract).creationCode,
    abi.encode(constructorArg1, constructorArg2)
);

bytes memory callData = abi.encodeCall(
    SmartAccount7702.deploy,
    (0, creationCode)
);
```

### The deployDeterministic() Function

For deterministic addresses, `deployDeterministic()` wraps the `CREATE2` opcode:

```solidity
function deployDeterministic(
    uint256 value,
    bytes calldata creationCode,
    bytes32 salt
)
    external
    payable
    virtual
    onlyEntryPointOrSelf
    returns (address deployed)
{
    assembly ("memory-safe") {
        let m := mload(0x40)
        calldatacopy(m, creationCode.offset, creationCode.length)
        deployed := create2(value, m, creationCode.length, salt)
        if iszero(deployed) {
            returndatacopy(m, 0x00, returndatasize())
            revert(m, returndatasize())
        }
    }
}
```

## CREATE vs CREATE2: Address Derivation

The critical difference between `CREATE` and `CREATE2` lies in how the deployed address is computed.

### CREATE Address Formula

```
address = keccak256(rlp([deployer, nonce]))[12:]
```

The address depends on the deployer's EVM nonce. This makes the address **non-deterministic** from the perspective of the caller: you cannot predict the address without knowing the exact nonce at the time `CREATE` executes.

### CREATE2 Address Formula

```
address = keccak256(0xff ++ deployer ++ salt ++ keccak256(creationCode))[12:]
```

The address depends only on the deployer address, a chosen salt, and the creation bytecode. There is no nonce involved. This makes the address **fully deterministic**: you can compute it off-chain before the transaction is ever submitted.

### Why This Matters for Smart Wallets

Under EIP-7702, the deployer is `address(this)`, which resolves to the EOA's address. This means:

- For `CREATE`: the deployed address depends on the EOA's EVM nonce. Since the EVM nonce increments with each `CREATE`, the first deployment uses nonce 0, the second uses nonce 1, and so on. Predicting this nonce correctly is error-prone (see the next section).

- For `CREATE2`: the deployed address depends on the EOA's address, the salt, and the bytecode. All three are known before submission, so the address can be pre-computed reliably.

## The EVM Nonce Pitfall with vm.etch

When testing EIP-7702 smart wallets in Foundry, delegation is simulated using `vm.etch`:

```solidity
SmartAccount7702 impl = new SmartAccount7702();
vm.etch(alice, address(impl).code);
```

This copies the contract bytecode onto Alice's EOA address, but it does **not** modify Alice's EVM nonce. For a fresh address in a test, the nonce starts at 0.

This leads to a subtle bug when predicting CREATE addresses. A first attempt might assume the nonce is 1, the starting value EIP-161 gives deployed contracts:

```solidity
// INCORRECT: assumes nonce starts at 1
address expected = computeCreateAddress(alice, 1);
```

But since `vm.etch` does not set the nonce to 1 (unlike a real contract deployment which initializes the nonce), the correct nonce for the first CREATE is 0.

The robust approach is to query the nonce at runtime, after the deployment has occurred:

```solidity
// CORRECT: query the actual nonce after CREATE
uint64 aliceNonce = vm.getNonce(alice);
address expected = computeCreateAddress(alice, aliceNonce - 1);
```

This pattern accounts for whatever nonce the account happens to have, regardless of how the test environment initialized it.

### On a Real Chain with EIP-7702

On a live network, the situation is different. When an EOA signs an EIP-7702 authorization tuple, its nonce is incremented (the auth tuple consumes a nonce). If Alice's EOA nonce was 5 before delegation, the first `CREATE` from her smart wallet code would use nonce 6, or higher if more transactions were sent during initialization.

This makes CREATE address prediction fragile in production: the nonce depends on the EOA's entire transaction history. CREATE2 avoids this entirely.

## Practical Comparison

The table compares the two opcodes on what each address depends on, whether it can be predicted, and what that means for a smart wallet.

| Property | CREATE | CREATE2 |
|---|---|---|
| Address depends on | deployer + EVM nonce | deployer + salt + bytecode hash |
| Predictable before tx | Requires exact nonce knowledge | Always predictable |
| Cross-chain same address | Not guaranteed | Guaranteed (same deployer, salt, bytecode) |
| Re-deployable at same address | Not possible (nonce used) | Not possible (address occupied) |
| Smart wallet suitability | Fragile nonce tracking needed | Recommended for determinism |

## Recommendations

### Prefer CREATE2 for Deterministic Deployments

When the deployed address needs to be known ahead of time, for approvals, cross-chain coordination or UI display, use `deployDeterministic()`. The address can be computed off-chain with:

```solidity
address predicted = computeCreate2Address(
    salt,
    keccak256(creationCode),
    walletAddress
);
```

### Use CREATE for Simple Deployments

When the address does not need to be known in advance, for example for a helper contract whose address will be stored on-chain, `deploy()` is simpler. Just do not attempt to predict the address from hardcoded nonce values.

### EntryPoint Nonce Channels for Parallel Operations

The EntryPoint's 192-bit key allows parallel nonce channels. Two UserOperations can be submitted concurrently if they use different keys:

```solidity
// These two UserOps can be submitted in parallel
uint256 nonce1 = entryPoint.getNonce(account, 0); // key 0
uint256 nonce2 = entryPoint.getNonce(account, 1); // key 1
```

This has no effect on CREATE address prediction (which depends on the EVM nonce), but it enables parallelism in the ERC-4337 flow.

## Conclusion

A smart wallet that deploys contracts through UserOperations works with two nonces that never interact, and only one of them decides a `CREATE` address.

- **Two independent nonces.** The EntryPoint nonce is stored in the EntryPoint, splits into a 192-bit key and a 64-bit sequence, and protects against replay. The EVM account nonce, kept by the protocol and incremented by each `CREATE`, is the one that enters the `CREATE` address.
- **Deployment needs its own functions.** The generic call functions of the wallet forward calls with `CALL`, which cannot create a contract, so the wallet adds one deployment function for `CREATE` and one for `CREATE2`, both callable only by the EntryPoint or the account itself.
- **Address derivation.** A `CREATE` address is `keccak256(rlp([deployer, nonce]))[12:]` and depends on the deployer's EVM nonce; a `CREATE2` address depends only on the deployer, the salt and the hash of the creation code, so it can be computed off-chain before submission.
- **EIP-7702 makes the EOA the deployer.** `address(this)` is the EOA, so `CREATE` uses the EOA's nonce, which reflects its whole transaction history and the authorization tuple that set up the delegation.
- **Foundry tests differ from a live chain.** `vm.etch` copies code without touching the nonce, so a fresh test address deploys its first contract at nonce 0, not at the nonce 1 that EIP-161 gives contracts created normally; reading `vm.getNonce` after the deployment avoids the guess.
- **Recommendations.** Use `CREATE2` when the address must be known in advance, `CREATE` for simple deployments without hardcoded nonces, and separate EntryPoint nonce keys for parallel UserOperations, which leave `CREATE` prediction unchanged.

The diagram summarises the choice between the two deployment functions and the role of each nonce.

```mermaid
flowchart TD
    Q["Deploy a contract from the smart wallet"] --> K{"Address needed in advance?"}
    K -->|"yes"| C2["deployDeterministic() uses CREATE2"]
    K -->|"no"| C1["deploy() uses CREATE"]
    C2 --> A2["Address from deployer, salt and creation code hash"]
    A2 --> P2["Computable off-chain before submission"]
    C1 --> A1["Address from deployer and EVM nonce"]
    A1 --> N1["Under EIP-7702 the EOA nonce: history and authorization tuple"]
    N1 --> R1["Read the nonce at runtime, never hardcode it"]
    E["EntryPoint nonce: 192-bit key and 64-bit sequence"] --> E1["Replay protection and parallel channels"]
    E1 -.->|"no effect"| A1
```

![Mindmap of nonce management and CREATE2 in smart wallets, covering the dual nonce system, CREATE and CREATE2 deployment, EIP-7702 specifics and the recommendations]({{site.url_complet}}/assets/article/blockchain/ethereum/erc-4337/smart-wallet-nonce-mindmap.png)

## Annex

### Key Terms

The table defines the terms the article uses, in the sense it uses them.

| Term | Definition |
|------|------------|
| **UserOperation** | The ERC-4337 structure (`PackedUserOperation` in the code shown) that describes an action a smart account wants to perform, including its call data and EntryPoint nonce. |
| **EntryPoint** | The ERC-4337 contract that receives bundled UserOperations through `handleOps`, verifies their nonce and signature, and calls the account. |
| **EntryPoint nonce** | A 256-bit value kept in the EntryPoint's storage per account, made of a 192-bit key and a 64-bit sequence; it provides replay protection and has no effect on EVM state. |
| **Nonce key** | The upper 192 bits of the EntryPoint nonce, chosen by the caller; each key has its own sequence, which allows parallel nonce channels. |
| **EVM account nonce** | The protocol-level counter of an account, incremented by each transaction an EOA sends and by each `CREATE` a contract executes; it enters the `CREATE` address. |
| **CREATE** | The opcode that deploys a contract at `keccak256(rlp([deployer, nonce]))[12:]`, an address that depends on the deployer's nonce. |
| **CREATE2** | The opcode, from EIP-1014, that deploys a contract at `keccak256(0xff ++ deployer ++ salt ++ keccak256(creationCode))[12:]`, an address with no nonce in it. |
| **Salt** | The 32-byte value chosen by the caller of `CREATE2`, which lets the same deployer place the same bytecode at different addresses. |
| **Creation code** | The init bytecode of a contract followed by its ABI-encoded constructor arguments, passed to `CREATE` or `CREATE2`. |
| **EIP-7702 authorization tuple** | The signed message by which an EOA delegates its address to a contract's code; processing it increments the EOA's nonce. |
| **`vm.etch`** | The Foundry cheatcode that writes bytecode at an address, used in tests to simulate an EIP-7702 delegation; it does not change the address's nonce. |
| **`vm.getNonce`** | The Foundry cheatcode that returns an account's current EVM nonce, used to compute the address of a contract just created. |

## Frequently Asked Questions

**Q: Why does the EntryPoint nonce have no influence on the address of a contract deployed with `CREATE`?**

The EntryPoint nonce lives in the EntryPoint's storage and only serves replay protection for UserOperations. `CREATE` reads the EVM account nonce of the deployer, which the protocol keeps separately, so the two values can coincide without being related.

**Q: Why can a wallet that only exposes `execute()` and `executeBatch()` not deploy a contract?**

Both functions forward calls with the `CALL` opcode, which invokes existing code and cannot create a contract. Deployment needs `CREATE` or `CREATE2`, which is why the wallet adds `deploy()` and `deployDeterministic()`.

**Q: What does a `CREATE2` address depend on, and why can it be computed before the transaction?**

It depends on the deployer address, the salt and the hash of the creation code. All three are known before the UserOperation is submitted, so `computeCreate2Address(salt, keccak256(creationCode), walletAddress)` returns the address off-chain.

**Q: In a Foundry test that simulates delegation with `vm.etch`, why is `computeCreateAddress(alice, 1)` wrong for the first deployment?**

`vm.etch` copies the wallet's bytecode onto Alice's address but leaves her nonce unchanged, so a fresh test address still has nonce 0. The value 1 comes from EIP-161, which applies to a contract created by a real deployment, not to code written by a cheatcode. The first `CREATE` therefore uses nonce 0; reading `vm.getNonce(alice)` after the deployment and subtracting one gives the right nonce whatever the starting value.

**Q: Alice's EOA had nonce 5 before she signed an EIP-7702 authorization. Which nonce does her first `CREATE` use, and why is that fragile in production?**

The authorization tuple consumes a nonce, so her first `CREATE` uses nonce 6, or a higher one if she sent other transactions in the meantime. Because `address(this)` is the EOA, the predicted address depends on the EOA's whole transaction history, and `CREATE2` removes that dependency.

**Q: How can two UserOperations from the same account be processed in parallel, and does that change how `CREATE` addresses are predicted?**

They can use different nonce keys, for example key 0 and key 1, since each key of the EntryPoint nonce has its own sequence. This affects only the EntryPoint nonce: `CREATE` addresses still depend on the EVM nonce.

## Gaps

The points below are not settled by the article or its cited sources and are worth checking before relying on it.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The `SmartAccount7702` wallet whose `deploy()` and `deployDeterministic()` functions are shown is not named, linked or pinned to a commit. | A reader cannot check the full contract, its access control or later changes to it. | Add the repository and commit of the wallet code to the References. |
| The EntryPoint version is not stated, although the code refers to `PackedUserOperation`. | The structure and nonce handling depend on the EntryPoint release the wallet targets. | The [ERC-4337 specification](https://eips.ethereum.org/EIPS/eip-4337) and the EntryPoint release used by the wallet. |
| The article states without quoting the specification that the authorization tuple increments the EOA's nonce, and it does not discuss the case where the EOA also sends the transaction that carries its own authorization. The rule is confirmed: the authorization list is processed after the sender's nonce is incremented, each valid tuple must carry the authority's current nonce, and processing it increases that nonce by one. When Alice (nonce 5) sends her own delegation transaction, the transaction takes nonce 5, the tuple must carry 6, and a `CREATE` run in that transaction or in a later call relayed by a bundler uses nonce 7. | The nonce at the first `CREATE` (6 in the article's example) depends on who sends the delegation transaction. | [EIP-7702: Set Code for EOAs](https://eips.ethereum.org/EIPS/eip-7702), section Behavior, steps 6 and 9, created 2024-05-07, accessed 2026-12-29. |
| The "Why This Matters" section says the first `CREATE` under EIP-7702 uses nonce 0, while the live-chain section says it uses the EOA's next nonce (6 in its example). The live-chain section is the correct one: on a real chain the delegation itself consumes a nonce, so even a brand-new EOA has nonce 1 or more when its delegated code first runs `CREATE`. | Nonce 0 holds only for a fresh address in a `vm.etch` test; read alone, the sentence suggests it holds on a live chain. | [EIP-7702](https://eips.ethereum.org/EIPS/eip-7702), section Behavior, step 9, accessed 2026-12-29. |
| The comparison table calls a `CREATE2` cross-chain address "guaranteed" and redeployment at the same address "not possible", without discussing a deployer that differs between chains, an address already occupied, or a contract removed by `SELFDESTRUCT`. | These cases decide whether a predicted address is usable on a second chain or after removal. Since EIP-6780 (Cancun), `SELFDESTRUCT` deletes code and storage only when it runs in the transaction that created the contract, so a redeployment at the same `CREATE2` address is possible only for a contract created and destroyed in one transaction; before Cancun it was possible in general. | [EIP-1014](https://eips.ethereum.org/EIPS/eip-1014), created 2018-04-20, and [EIP-6780](https://eips.ethereum.org/EIPS/eip-6780), section Specification, created 2023-03-25; both accessed 2026-12-29. |
| The `computeCreateAddress` and `computeCreate2Address` helpers are used without naming the library that provides them or its version. | A reader reproducing the test needs the exact signature, since a wrong argument order gives a wrong address. | The helper's definition in the test library the project uses. |
| The Foundry Book links point at `book.getfoundry.sh` pages that were not opened for this pass. | The cheatcode documentation may have moved, and the `vm.etch` behaviour on nonces is the article's central test claim. | [Foundry Book, vm.etch](https://book.getfoundry.sh/cheatcodes/etch) and [vm.getNonce](https://book.getfoundry.sh/cheatcodes/get-nonce). |
| The prerequisites were added from general knowledge and later checked: the bundler flow against ERC-4337, delegated code running in the EOA's context against EIP-7702, the contract starting nonce of 1 against EIP-161, and the 32-byte salt against EIP-1014. RLP and the Foundry cheatcodes were not re-read. | They frame the body; an error there would mislead a reader new to the topic. | [ERC-4337](https://eips.ethereum.org/EIPS/eip-4337), [EIP-7702](https://eips.ethereum.org/EIPS/eip-7702) and [EIP-161](https://eips.ethereum.org/EIPS/eip-161) (created 2016-10-24), accessed 2026-12-29. |

## References


- [Claude Code](https://claude.com/product/claude-code)
- [EIP-7702: Set EOA account code](https://eips.ethereum.org/EIPS/eip-7702)
- [ERC-4337: Account Abstraction Using Alt Mempool](https://eips.ethereum.org/EIPS/eip-4337)
- [EIP-161: State trie clearing](https://eips.ethereum.org/EIPS/eip-161)
- [CREATE2 - EIP-1014](https://eips.ethereum.org/EIPS/eip-1014)
- [Foundry Book - vm.etch](https://book.getfoundry.sh/cheatcodes/etch)
- [Foundry Book - vm.getNonce](https://book.getfoundry.sh/cheatcodes/get-nonce)

### Related articles

- [Native Account Abstraction on Aztec, Compared with ERC-4337]({{site.url_complet}}/2026/09/09/aztec-native-account-abstraction-vs-erc-4337/)
- [ERC-4337: Account Abstraction Using Alt Mempool]({{site.url_complet}}/2025/05/02/erc-4337-overview/)
- [SenderCreator in ERC-4337 — Deploying Accounts and Reading Counterfactual Addresses]({{site.url_complet}}/2026/07/23/sendercreator-entrypoint-erc4337-counterfactual-address/)
- [EIP-7702 Smart Wallet Security: Threat Model and Attack Surface Analysis]({{site.url_complet}}/2026/02/17/eip-7702-security-threat-model/)
- [Ethereum NFT Standards: ERC-721, ERC-1155, ERC-6551, and More]({{site.url_complet}}/2025/01/14/ethereum-nft-standard/)
- [EIP-7702: Set Code for EOAs - Overview]({{site.url_complet}}/2025/05/09/eip-7702-overview/)
- [OpenZeppelin ERC-4337 Account contract Overview]({{site.url_complet}}/2025/12/13/erc4337-oz-account/)
- [ERC-1271 and ERC-7913 Signature Verification — OpenZeppelin, Solady, Coinbase Smart Wallet, and Solarity Solidity Library]({{site.url_complet}}/2026/02/13/erc1271-erc7913-signature-verification-comparison/)
- [Inside Circle's SponsorPaymaster — How a Verifying Paymaster Is Built]({{site.url_complet}}/2026/09/09/circle-sponsor-paymaster-erc4337/)
