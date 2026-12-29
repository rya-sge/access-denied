---
layout: post
title: "Multicall in Solidity: CALL vs DELEGATECALL Explained"
date:   2025-04-03
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: blockchain ethereum solidity
tags: blockchain ethereum solidity multicall delegatecall openzeppelin
description: Discover how Multicall enables batch execution of smart contract calls, when to use CALL vs DELEGATECALL, and how contract interactions differ from EOAs.
image: /assets/article/blockchain/ethereum/solidity/multicall/2025-04-03-solidity-multicall-mindmap.png
isMath: false
---

Multicall is a smart contract pattern in Ethereum and other EVM-compatible blockchains that allows bundling multiple function calls into a single transaction. Each function call is therefore performed atomically. 

By aggregating several calls in the same transaction, this pattern offers several advantages:

**On-chain perspective:**

- Lower gas costs since the 21,000 gas intrinsic cost of a transaction is paid only once
- All transactions are performed in the same block, mitigating frontrunning in certain cases.
- Allowing custom logic in the function call

**Off-chain perspective (Front-end/Backend)**

- Lowering API calls to RPC providers.
- Faster loading of front-end, because multiple information get fetched in one on-chain read call.

[TOC]

## What you need to know first

The article compares several multicall designs, and their differences come from a few EVM and Solidity mechanisms it uses without introducing them.

- **Calldata and ABI encoding**: a call to a contract carries its input as `calldata`, made of a 4-byte function selector followed by the ABI-encoded arguments. A multicall takes an array of such encoded calls (`bytes[] data`) and replays each one; see [Solidity ABI Encoding – Overview]({{site.url_complet}}/2025/07/29/solidity-abi-encoding-overview/).
- **Transaction atomicity and revert**: when a call reverts and the revert is not caught, every state change made earlier in the same transaction is undone. This is what makes a batch "all or nothing" in the implementations that revert as soon as one call fails.
- **Revert data**: a failing call returns bytes that the caller can read. A `revert("reason")` returns the `Error(string)` selector (4 bytes) followed by the ABI-encoded string, at least 68 bytes in total, which is why the Uniswap code checks `result.length < 68` and skips the first 4 bytes before decoding.
- **Read calls through JSON-RPC**: a front-end reads contract state with an `eth_call` request to a node, which executes the call locally without sending a transaction. Multicall3 groups many of these reads into a single request.
- **ERC-2771 meta-transactions**: a trusted forwarder contract relays a user's signed request and appends the user's address to the end of the calldata. The receiving contract's `_msgSender()` returns those last 20 bytes when `msg.sender` is the forwarder, and this convention is what the OpenZeppelin multicall vulnerability abuses.
- **Contract wallets**: a wallet implemented as a smart contract, such as a Safe multisig, can execute `delegatecall` where an EOA cannot. The article relies on this to explain why calling Multicall3 by `delegatecall` preserves the wallet as `msg.sender`; see [How to create a multisig wallet with Gnosis Safe]({{site.url_complet}}/2022/08/12/multisig-wallet-gnosis/).

## Base concept

### How Multicall Works

1. A user submits multiple function calls to a specific multicall contract or a contract implementing multicall (see OpenZeppelin implementation).
2. The multicall contract sequentially executes these function calls.
3. The results of each call are collected and returned in a single response.
4. If any call fails (depending on implementation), the entire transaction may revert or continue execution.

### Different type of calls

There are two types of accounts in Ethereum: Externally Owned Accounts (EOAs) and Contract Accounts. EOAs are controlled by private keys, and Contract Accounts are controlled by code.

When an EOA calls a contract, the `msg.sender` value during execution of the call provides the address of that EOA. This is also true if the call (`call`) was executed by a contract.

A smart contract can perform several different type of calls

-  [`CALL`](https://www.evm.codes/#f1?fork=cancun) opcode

When a CALL is executed, the *context* changes. New context means storage operations will be performed on the called contract, with a new value (i.e. `msg.value`) and a new caller (i.e. `msg.sender`).

See also [RareSkills - Low Level Call vs High Level Call in Solidity](https://www.rareskills.io/post/low-level-call-solidity)

- `staticcall` opcode

`staticcall` is a variant of `call`, but it does not allow state modifications. If a function tries to modify state, `staticcall` will revert.

See [RareSkills - Staticcall](https://www.rareskills.io/post/solidity-staticcall)

- [`DELEGATECALL`](https://www.evm.codes/#f4) opcode

Contrary to `call`, perform a `delegatecall`won't change the context of the call. This means the contract being delegatecalled will see the same `msg.sender`, the same `msg.value`, and operate on the same storage as the calling contract. This is very powerful, but can also be dangerous.

It's important to note that you cannot directly delegatecall from an EOA—an EOA can only call a contract, not delegatecall it.

#### Summary tab

The table compares the three call opcodes on state changes, execution context, the `msg.sender` the called code sees and Ether transfers.

| Feature               | `call`            | `staticcall`      | `delegatecall`              |
| --------------------- | ----------------- | ----------------- | --------------------------- |
| State Change          | ✅ Yes             | ❌ No              | ✅ Yes (in caller’s storage) |
| Execution Context     | Target contract   | Target contract   | Caller’s contract           |
| Uses `msg.sender`     | Target contract’s | Target contract’s | Caller’s                    |
| Allows Ether Transfer | ✅ Yes             | ❌ No              | ✅ Yes                       |

### Implementation

There are two main ways to implement and perform a multicall

- The most recent one, by OpenZeppelin, consists to include a function multicall in your contract which allows a sender to perform a multicall on this contract. This present the advantage to keep `msg.sender`as the contract caller
- The first version of `multicall`allows to perform several `calls` on different contracts. For a write call, it means that the context will change apart if the contract `multicall`is called through a `delegatecall` which is only possible for a smart contract. EOA can then not performed a write call if the value of `msg.sender`or `msg.value`is important.

#### Summary

The table compares OpenZeppelin's multicall, which the target contract inherits, with Multicall3, a standalone contract, for reads and writes sent by an EOA or by a contract.

|                            | OpenZeppelin multicall | External contract multicall |
| -------------------------- | ---------------------- | --------------------------- |
| Opcode used                | `delegateCall`         | `call`                      |
| Write call for EOA         | &#x2611;               | &#x2612;                    |
| Read call for EOA          | &#x2611;               | &#x2611;                    |
| Write call from a contract | &#x2611;               | &#x2611;                    |
| Read call from a contract  | &#x2611;               | &#x2611;                    |
| Work with all contract     | &#x2612;               | &#x2611;                    |

-----

#### OpenZeppelin multicall

> Code: [OpenZeppelin - Multicall.sol](https://github.com/OpenZeppelin/openzeppelin-contracts/blob/master/contracts/utils/Multicall.sol)
> [doc v5](https://docs.openzeppelin.com/contracts/5.x/utilities#multicall)

Abstract contract with a utility to allow batching together multiple calls on the same contract in a single transaction. Useful for allowing EOAs to perform multiple operations at once.

Contrary to `multicall3`, it works only on a specific smart contract which extends the library.

Provides a function to batch together multiple calls in a single external call.

 * Consider any assumption about calldata validation performed by the sender may be violated if it's not especially
 * careful about sending transactions invoking {multicall}. For example, a relay address that filters function
 * selectors won't filter calls nested within a {multicall} operation.

NOTE: Since 5.0.1 and 4.9.4, this contract identifies non-canonical contexts (i.e. `msg.sender` is not {Context-_msgSender}).

 * If a non-canonical context is identified, the following self `delegatecall` appends the last bytes of `msg.data`to the subcall. This makes it safe to use with {ERC2771Context}. 
 * Contexts that don't affect the resolution of {Context-_msgSender} are not propagated to subcalls.

Version vulnerable if used with ERC-2771

```solidity
function multicall(bytes[] calldata data) external virtual returns (bytes[] memory results) {
        results = new bytes[](data.length);
        for (uint256 i = 0; i < data.length; i++) {
            results[i] = Address.functionDelegateCall(address(this), data[i]);
        }
        return results;
    }
```

[Version 5.2.0](https://github.com/OpenZeppelin/openzeppelin-contracts/blob/acd4ff74de833399287ed6b31b4debf6b2b35527/contracts/utils/Multicall.sol)

```solidity
abstract contract Multicall is Context {
    /**
     * @dev Receives and executes a batch of function calls on this contract.
     * @custom:oz-upgrades-unsafe-allow-reachable delegatecall
     */
    function multicall(bytes[] calldata data) external virtual returns (bytes[] memory results) {
        bytes memory context = msg.sender == _msgSender()
            ? new bytes(0)
            : msg.data[msg.data.length - _contextSuffixLength():];

        results = new bytes[](data.length);
        for (uint256 i = 0; i < data.length; i++) {
            results[i] = Address.functionDelegateCall(address(this), bytes.concat(data[i], context));
        }
        return results;
    }
}
```

Example from [OpenZeppelin doc:](https://docs.openzeppelin.com/contracts/5.x/utilities#multicall)

```solidity
// contracts/Box.sol
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Multicall} from "@openzeppelin/contracts/utils/Multicall.sol";

contract Box is Multicall {
    function foo() public {
        // ...
    }

    function bar() public {
        // ...
    }
}
```

This is how to call the `multicall` function using Ethers.js, allowing `foo` and `bar` to be called in a single transaction:

```javascript
// scripts/foobar.js

const instance = await ethers.deployContract("Box");

await instance.multicall([
    instance.interface.encodeFunctionData("foo"),
    instance.interface.encodeFunctionData("bar")
]);
```

##### Past vulnerability

Any contract implementing both `Multicall` and ERC-2771 is vulnerable to address spoofing. In the context of the OpenZeppelin contracts library, this can be done with `Multicall` and `ERC2771Context`. An attacker can wrap malicious calldata within a forwarded request and use `Multicall`'s `delegatecall` feature to manipulate the `_msgSender()` resolution in the subcalls.

Schema from OpenZeppelin post-mortem:

![Sequence diagram of the ERC-2771 spoofing attack: the attacker sends multicall calldata through the trusted forwarder, and the self-delegatecall reads the victim address from the crafted calldata and executes the call as the victim]({{site.url_complet}}/assets/article/blockchain/ethereum/solidity/multicall/openzeppelin-multicall-erc2771.png)

Reference: [Arbitrary Address Spoofing Attack: ERC2771Context Multicall Public Disclosure](https://blog.openzeppelin.com/arbitrary-address-spoofing-vulnerability-erc2771context-multicall-public-disclosure)

-----

#### Multicall3

> Initial project by MakerDAO (archive): [makerdao/multicall](https://github.com/makerdao/multicall)
>
> Multicall3 (and multicall 1 & 2) [mds1/multicall3](https://github.com/mds1/multicall3/tree/main)

Multicall3 is a fork from the library `multicall`, a project initiated by MakerDAO.

Multicall3 has two main use cases:

- Aggregate results from multiple contract reads into a single JSON-RPC request.
- Execute multiple state-changing calls in a single transaction.

##### Deprecated version

[`multicall`](https://github.com/mds1/multicall3/blob/main/src/Multicall.sol) is the original contract, and [`Multicall2`](https://github.com/mds1/multicall3/blob/main/src/Multicall2.sol) added support for handling failed calls in a multicall. [`Multicall3`](https://github.com/mds1/multicall3/blob/main/src/Multicall3.sol) is recommended over these because it's backwards-compatible with both, cheaper to use, adds new methods, and is deployed on more chains

- multicall (original version): this version aggregates results from multiple read-only function calls

- Multicall2 is the same as Multicall, but provides addition functions that allow calls within the batch to fail. 



##### Call multicall from a smart contract VS EOA

Since an EOA cannot perform a `delegatecall`, this significantly reduces the benefit of calling Multicall3 from an EOA—any calls the Multicall3 executes will have the MultiCall3 address as the `msg.sender`. **This means you should only call Multicall3 from an EOA if the `msg.sender` does not matter.**

If you are using a contract wallet or executing a call to Multicall3 from another contract, you can either CALL or DELEGATECALL. 

- `CALL` will behave the same as described above for the EOA case
- `delegatecalls` will preserve the context. 

This means if you delegatecall to `Multicall3` from a contract, the `msg.sender` of the calls executed by `Multicall3` will be that contract. This can be very useful, and is how the Gnosis Safe [Transaction Builder](https://help.safe.global/en/articles/40841-transaction-builder) works to batch calls from a Safe.

Similarly, because `msg.value` does not change with a delegatecall, you must be careful relying on `msg.value` within a multicall. 

To learn more about this, see [here](https://github.com/runtimeverification/verified-smart-contracts/wiki/List-of-Security-Vulnerabilities#payable-multicall) and [here](https://samczsun.com/two-rights-might-make-a-wrong/).

###### Schema

Made with the help of ChatGPT and [plantUML](https://plantuml.com)

EOA -> multicall

- **Inside `Multicall3`** → `msg.sender = EOA`
- **Inside `TargetContract`** → `msg.sender = Multicall3`

![Sequence diagram: an EOA calls aggregate on Multicall3, which calls the target contract, so the target sees Multicall3 as msg.sender]({{site.url_complet}}/assets/article/blockchain/ethereum/solidity/multicall/emulticall-eoa.png)





Contract -> multicall with `delegatecall`

**Inside `Multicall3` (executing as `ContractA`)** → `msg.sender = EOA`

**Inside `TargetContract`** → `msg.sender = ContractA`

![Sequence diagram: an EOA calls ContractA, which delegatecalls aggregate on Multicall3, so the target contract sees ContractA as msg.sender]({{site.url_complet}}/assets/article/blockchain/ethereum/solidity/multicall/multicall-contract-delegatecall.png)

Contract -> multicall with `call`

- **Inside `Multicall3`** → `msg.sender = ContractA`
- **Inside `TargetContract`** → `msg.sender = Multicall3`

![Sequence diagram: ContractA calls aggregate on Multicall3, which calls the target contract, so the target sees Multicall3 as msg.sender]({{site.url_complet}}/assets/article/blockchain/ethereum/solidity/multicall/multicall-contract-call.png)

------

#### Uniswap V3 multicall

> Code: [github.com/Uniswap - Multicall.sol](https://github.com/Uniswap/v3-periphery/blob/main/contracts/base/Multicall.sol)
>
> Reference: [docs.uniswap.org/contracts - overview](https://docs.uniswap.org/contracts/v3/reference/overview), [docs.uniswap.org - periphery/base/Multicall](https://docs.uniswap.org/contracts/v3/reference/periphery/base/Multicall)

A `multicall`contract is available as a periphery contract. The periphery is a constellation of smart contracts designed to support domain-specific interactions with the core. As the Uniswap protocol is a permissionless system, the contracts described below have no special privileges and are only a small subset of possible periphery-like contracts.

Enables calling multiple methods in a single call to the contract

Difference with openzeppelin multicall:

- Revert if one call fails
- Store the result of each call in the array `result`
- Code is older than OpenZeppelin and use a very old solidity version (`0.7.6`)

Note

```solidity
// SPDX-License-Identifier: GPL-2.0-or-later
pragma solidity =0.7.6;
pragma abicoder v2;
abstract contract Multicall is IMulticall {
    /// @inheritdoc IMulticall
    function multicall(bytes[] calldata data) public payable override returns (bytes[] memory results) {
        results = new bytes[](data.length);
        for (uint256 i = 0; i < data.length; i++) {
            (bool success, bytes memory result) = address(this).delegatecall(data[i]);

            if (!success) {
                // Next 5 lines from https://ethereum.stackexchange.com/a/83577
                if (result.length < 68) revert();
                assembly {
                    result := add(result, 0x04)
                }
                revert(abi.decode(result, (string)));
            }

            results[i] = result;
        }
    }
}
```

Note:

- This code has been written before the introduction of `custom error`(0.8.0). so I am not sure if it is still correct.
- This code must not be combined with ERC-2771 forwarder since it does not patch the vulnerability contrary to OpenZeppelin multicall
- Check result length

```solidity
if (result.length < 68) revert();
```

If `result.length` is less than 68, then the call reverted without a revert message

- Slice the signature hash

```solidity
 assembly {
     result := add(result, 0x04)
 }
```

From [ethereum.stackexchange - How can I get the revert reason of a call in Solidity so that I can use it in the same on-chain transaction? (2020)](https://ethereum.stackexchange.com/questions/83528/how-can-i-get-the-revert-reason-of-a-call-in-solidity-so-that-i-can-use-it-in-th)

------

### ERC-6357: Single-contract Multi-delegatecall

> [ERC specification](https://eips.ethereum.org/EIPS/eip-6357), [Ethereum magicians](https://ethereum-magicians.org/t/eip-6357-single-contract-multi-delegatecall/12621)

This EIP standardizes an interface containing a single function, `multicall`, allowing EOAs to call multiple functions of a smart contract in a single transaction, and revert all calls if any call fails.

```solidity
pragma solidity ^0.8.0;

interface IMulticall {
    /// @notice           Takes an array of abi-encoded call data, delegatecalls itself with each calldata, and returns the abi-encoded result
    /// @dev              Reverts if any delegatecall reverts
    /// @param    data    The abi-encoded data
    /// @returns  results The abi-encoded return values
    function multicall(bytes[] calldata data) external virtual returns (bytes[] memory results);

    /// @notice           OPTIONAL. Takes an array of abi-encoded call data, delegatecalls itself with each calldata, and returns the abi-encoded result
    /// @dev              Reverts if any delegatecall reverts
    /// @param    data    The abi-encoded data
    /// @param    values  The effective msg.values. These must add up to at most msg.value
    /// @returns  results The abi-encoded return values
    function multicallPayable(bytes[] calldata data, uint256[] values) external payable virtual returns (bytes[] memory results);
}
```

####  Rationale

`multicallPayable` is optional because it isn’t always feasible to implement, due to the `msg.value` splitting.

####  Reference Implementation

```solidity
pragma solidity ^0.8.0;
/// Derived from OpenZeppelin's implementation
abstract contract Multicall is IMulticall {
    function multicall(bytes[] calldata data) external virtual returns (bytes[] memory results) {
        results = new bytes[](data.length);
        for (uint256 i = 0; i < data.length; i++) {
            (bool success, bytes memory returndata) = address(this).delegatecall(data[i]);
            require(success);
            results[i] = returndata;
        }
        return results;
    }
}
```

## Conclusion

A multicall bundles several function calls into one transaction, paying the 21,000 gas intrinsic cost once and reverting together, or into one read request to a node. Which design fits depends on the opcode that runs each subcall, because `call` gives the target a new context and `delegatecall` keeps the caller's, and an EOA cannot issue a `delegatecall` at all:

- **OpenZeppelin `Multicall`** is inherited by the target contract and `delegatecall`s the contract itself, so `msg.sender` stays the original caller and an EOA can batch write calls. It only works on the contract that inherits it. Combined with ERC-2771, it allowed address spoofing; since 5.0.1 and 4.9.4 it appends the forwarder's context suffix to each subcall.
- **Multicall3** is a standalone contract, forked from MakerDAO's multicall, that uses `call` on any contract: it groups reads into one JSON-RPC request and can execute state-changing calls. Called from an EOA, every target sees Multicall3 as `msg.sender`, so it suits writes only where the sender does not matter; a contract wallet can `delegatecall` it to keep its own address, which is how the Safe Transaction Builder batches calls, with care around `msg.value`.
- **Uniswap V3's `Multicall`** also `delegatecall`s the contract itself, is `payable`, and reverts on the first failing call with the decoded revert string. It is written for Solidity 0.7.6 and does not carry the ERC-2771 context suffix, so it must not be combined with a trusted forwarder.
- **ERC-6357** proposes a standard interface for the single-contract design: `multicall`, plus an optional `multicallPayable` that splits `msg.value` between the calls.

The diagram summarises, for each design, what it gives and what it costs.

![Diagram of four multicall designs: OpenZeppelin Multicall keeps msg.sender but serves one contract, Multicall3 reaches any contract but shows itself as sender to targets called from an EOA, Uniswap V3 reverts with the reason but lacks the ERC-2771 fix, ERC-6357 proposes the interface]({{site.url_complet}}/assets/article/blockchain/ethereum/solidity/multicall/2025-04-03-solidity-multicall-conclusion.png)

The mindmap below lists the call types and the four designs with their properties.

![Mindmap of multicall in Solidity covering the call opcodes, OpenZeppelin Multicall and the ERC-2771 spoofing fix, Multicall3 from an EOA or a contract wallet, Uniswap V3 Multicall and ERC-6357]({{site.url_complet}}/assets/article/blockchain/ethereum/solidity/multicall/2025-04-03-solidity-multicall-mindmap.png)

## Annex

### Key Terms

The table defines the account types, opcodes, implementations and attack the article refers to.

| Term | Definition |
|------|------------|
| **Externally Owned Account (EOA)** | An Ethereum account controlled by a private key; it can send transactions and `call` a contract, but cannot `delegatecall`. |
| **Contract account** | An account controlled by code; it can issue `call`, `staticcall` and `delegatecall` to other contracts. |
| **`msg.sender`** | The address of the immediate caller of the current execution; it is the value a multicall design must preserve when the target checks who is calling. |
| **`msg.value`** | The amount of Ether sent with the current call; it is not changed by a `delegatecall`, so a multicall that relies on it in each subcall must be written with care. |
| **Execution context** | The storage, `msg.sender` and `msg.value` that code runs with; `call` switches to the target's context, `delegatecall` keeps the caller's. |
| **`CALL`** | The opcode that executes another contract's code in that contract's context, with the caller as the new `msg.sender`. |
| **`STATICCALL`** | A variant of `call` that reverts if the called code tries to modify state. |
| **`DELEGATECALL`** | The opcode that runs another contract's code in the caller's context, keeping its storage, `msg.sender` and `msg.value`. |
| **Multicall** | A pattern that bundles several function calls into one transaction or one read request and returns all results together. |
| **OpenZeppelin `Multicall`** | An abstract contract that a contract inherits to expose a `multicall` function, which `delegatecall`s the contract itself for each encoded call so that `msg.sender` stays the original caller. |
| **Multicall3** | A standalone contract, descended from MakerDAO's multicall, that aggregates reads and state-changing calls to any contract using `call`. |
| **ERC-2771 trusted forwarder** | A relay contract that forwards a user's request and appends the user's address to the calldata, which `_msgSender()` then reads back. |
| **`_msgSender()`** | OpenZeppelin's `Context` function that returns the logical sender, either `msg.sender` or the address appended by a trusted forwarder. |
| **Address spoofing** | The attack on contracts combining `Multicall` and `ERC2771Context`, where crafted subcall data makes `_msgSender()` return an address chosen by the attacker. |
| **ERC-6357** | A proposed standard interface for a single-contract `multicall` based on `delegatecall`, with an optional `multicallPayable` variant. |

## Frequently Asked Questions

**Q: Why can an EOA batch write calls with OpenZeppelin `Multicall` but not with Multicall3?**

OpenZeppelin `Multicall` runs inside the target contract and replays each encoded call with a `delegatecall` to itself, so every subcall keeps the EOA as `msg.sender`. Multicall3 is a separate contract that reaches the target with `call`, so the target sees Multicall3 as `msg.sender`; an EOA cannot `delegatecall` Multicall3 to avoid that. Write calls through Multicall3 from an EOA therefore only make sense when the target does not check the sender.

**Q: What does `delegatecall` keep that `call` changes?**

A `call` runs the target's code in the target's context: the target's storage, a new value, and the calling contract as the sender. A `delegatecall` runs the target's code in the caller's context: the caller's storage, and the same sender and value as the calling frame. A `staticcall` behaves like a `call` but reverts on any state change.

**Q: How did combining `Multicall` with ERC-2771 allow address spoofing?**

A trusted forwarder appends the user's address to the calldata, and `_msgSender()` returns those last 20 bytes when the direct caller is the forwarder.

In the vulnerable version, `multicall` replayed each user-supplied call with a self-`delegatecall` and dropped that suffix. Inside each subcall the direct caller was still the forwarder, so `_msgSender()` took the last 20 bytes of the attacker's own encoded call, which could hold any victim's address.

Since 5.0.1 and 4.9.4, `multicall` checks whether `msg.sender` differs from `_msgSender()` and, if so, appends the original context suffix to every subcall.

**Q: Why does a contract wallet `delegatecall` Multicall3 instead of calling it?**

With a `delegatecall`, Multicall3's code runs as the wallet, so the calls it makes to the targets come from the wallet's address, as the sequence diagram with `ContractA` shows. A plain `call` would make Multicall3 the sender, as in the EOA case. The cost is that `msg.value` is the same in every subcall, so a batch that relies on `msg.value` can count the same Ether more than once.

**Q: What does the `result.length < 68` check in Uniswap V3's `multicall` do?**

A `revert("reason")` returns the 4-byte `Error(string)` selector followed by the ABI-encoded string, at least 68 bytes in total. When the returned data is shorter, the call reverted without a reason string, and `multicall` reverts without one too. Otherwise the assembly block moves the pointer past the 4-byte selector, and `abi.decode` recovers the string so that `multicall` can revert with the same reason.

**Q: What does ERC-6357 add over the existing implementations, and why is `multicallPayable` optional?**

It does not add a mechanism: it proposes one interface for the single-contract, `delegatecall`-based `multicall` that OpenZeppelin and Uniswap already implement, and its reference implementation is derived from OpenZeppelin's. `multicallPayable` takes one `msg.value` per call, which must add up to at most the transaction's `msg.value`; the ERC leaves it optional because splitting `msg.value` is not always feasible to implement.

## Gaps

The points below are left open by the article or its sources, and are worth checking before relying on it.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The Uniswap V3 note dates custom errors to Solidity 0.8.0. The Solidity changelog puts them in 0.8.4 (2021-04-21), with the `error` keyword and the `revert` statement; `require(bool, Error)` with a custom error came later, in 0.8.26 for the via-IR pipeline and 0.8.27 for the legacy one. | The version is part of the explanation of why the code decodes only `Error(string)`. | The [Solidity changelog](https://github.com/argotorg/solidity/blob/develop/Changelog.md), entries 0.8.4, 0.8.26 and 0.8.27. |
| The article does not say what Uniswap V3's `multicall`, which decodes only `Error(string)` data, does with a callee's custom error or panic. | Those errors are not encoded as `Error(string)`, so their data may be dropped by the length check or misread by `abi.decode`. | The Solidity documentation on [error handling](https://docs.soliditylang.org/en/latest/control-structures.html#error-handling-assert-require-revert-and-exceptions), which gives `Panic(uint256)` and custom errors their own selectors, and [Uniswap v3-periphery `Multicall.sol`](https://github.com/Uniswap/v3-periphery/blob/main/contracts/base/Multicall.sol). |
| The claim that Uniswap's code is older than OpenZeppelin's `Multicall` has no date for either. | The comparison is presented as a difference between the two. | The git history of [Uniswap v3-periphery `Multicall.sol`](https://github.com/Uniswap/v3-periphery/blob/main/contracts/base/Multicall.sol) and of [OpenZeppelin `Multicall.sol`](https://github.com/OpenZeppelin/openzeppelin-contracts/blob/master/contracts/utils/Multicall.sol). |
| The OpenZeppelin code is cited from `master` for the description and from a pinned commit for version 5.2.0; the vulnerable version is shown without a version number. | `master` moves, and a reader cannot tell which releases carry the vulnerable code. | The [OpenZeppelin disclosure](https://blog.openzeppelin.com/arbitrary-address-spoofing-vulnerability-erc2771context-multicall-public-disclosure) for the affected range. |
| The `msg.value` risk in a multicall is sent to two external write-ups without a summary of the attack. | The reader learns that there is a risk but not how it is exploited. | [samczsun, "Two Rights Might Make A Wrong"](https://samczsun.com/two-rights-might-make-a-wrong/) and the [Runtime Verification list entry on payable multicall](https://github.com/runtimeverification/verified-smart-contracts/wiki/List-of-Security-Vulnerabilities#payable-multicall). |
| The article does not give ERC-6357's status; on 2026-12-29 its page showed Last Call, with a deadline of 2023-11-10, and not Final. | An interface that has not reached Final can still change, and implementations need not follow it. | The [ERC-6357 page](https://eips.ethereum.org/EIPS/eip-6357). |
| The prerequisites recall revert data, `eth_call`, ERC-2771 and contract wallets from general knowledge rather than from a cited source. | Background stated without a source should be checked once. | [ERC-2771](https://eips.ethereum.org/EIPS/eip-2771) and the Ethereum JSON-RPC specification. |

## References

### Implementations

- [OpenZeppelin - Multicall.sol](https://github.com/OpenZeppelin/openzeppelin-contracts/blob/master/contracts/utils/Multicall.sol) (master)
- [OpenZeppelin - Multicall.sol, version 5.2.0](https://github.com/OpenZeppelin/openzeppelin-contracts/blob/acd4ff74de833399287ed6b31b4debf6b2b35527/contracts/utils/Multicall.sol) (commit `acd4ff7`)
- [OpenZeppelin Contracts 5.x documentation, Utilities: Multicall](https://docs.openzeppelin.com/contracts/5.x/utilities#multicall)
- [makerdao/multicall](https://github.com/makerdao/multicall) (archive)
- [mds1/multicall3](https://github.com/mds1/multicall3/tree/main)
- [Uniswap v3-periphery - Multicall.sol](https://github.com/Uniswap/v3-periphery/blob/main/contracts/base/Multicall.sol)
- [Uniswap docs - V3 reference overview](https://docs.uniswap.org/contracts/v3/reference/overview) and [periphery/base/Multicall](https://docs.uniswap.org/contracts/v3/reference/periphery/base/Multicall)

### Standards and opcodes

- [ERC-6357: Single-contract Multi-delegatecall](https://eips.ethereum.org/EIPS/eip-6357) — 2023-01-18, status Last Call, accessed 2026-12-29
- [Ethereum Magicians - EIP-6357 discussion](https://ethereum-magicians.org/t/eip-6357-single-contract-multi-delegatecall/12621)
- [evm.codes - CALL](https://www.evm.codes/#f1?fork=cancun) and [DELEGATECALL](https://www.evm.codes/#f4)
- Solidity, [Changelog](https://github.com/argotorg/solidity/blob/develop/Changelog.md), entries 0.8.4 (2021-04-21), 0.8.26 (2024-05-21) and 0.8.27 (2024-09-04), accessed 2026-12-29
- Solidity documentation, [Error handling: Assert, Require, Revert and Exceptions](https://docs.soliditylang.org/en/latest/control-structures.html#error-handling-assert-require-revert-and-exceptions), undated, accessed 2026-12-29

### Security

- [OpenZeppelin - Arbitrary Address Spoofing Attack: ERC2771Context Multicall Public Disclosure](https://blog.openzeppelin.com/arbitrary-address-spoofing-vulnerability-erc2771context-multicall-public-disclosure)
- [samczsun - Two Rights Might Make A Wrong](https://samczsun.com/two-rights-might-make-a-wrong/)
- [Runtime Verification - List of Security Vulnerabilities, payable multicall](https://github.com/runtimeverification/verified-smart-contracts/wiki/List-of-Security-Vulnerabilities#payable-multicall)

### Tutorials and articles

- [cyborgDennet - Ethereum Multicall Tutorial](https://blog.blockmagnates.com/ethereum-multicall-tutorial-5893d870f5ef)
- [smart contract tips - Multicall functions in Smart Contracts](https://smartcontract.tips/en/post/multicall-functions-in-smart-contracts)
- [0xmantle - Solidity Series Part 3: Call vs Delegatecall](https://medium.com/0xmantle/solidity-series-part-3-call-vs-delegatecall-8113b3c76855)
- [RareSkills - Low Level Call vs High Level Call in Solidity](https://www.rareskills.io/post/low-level-call-solidity)
- [RareSkills - Staticcall](https://www.rareskills.io/post/solidity-staticcall)
- [Safe Help Center - Transaction Builder](https://help.safe.global/en/articles/40841-transaction-builder)
- [ethereum.stackexchange - How can I get the revert reason of a call in Solidity so that I can use it in the same on-chain transaction? (2020)](https://ethereum.stackexchange.com/questions/83528/how-can-i-get-the-revert-reason-of-a-call-in-solidity-so-that-i-can-use-it-in-th)

### Related articles

- [Programming proxy contracts with OpenZeppelin \| Summary]({{site.url_complet}}/2022/10/31/proxy-contract-summary/)
- [Solidity ABI Encoding – Overview]({{site.url_complet}}/2025/07/29/solidity-abi-encoding-overview/)
- [How to create a multisig wallet with Gnosis Safe]({{site.url_complet}}/2022/08/12/multisig-wallet-gnosis/)
- [The Bybit Hack of February 2025 - One Blind-Signed delegatecall and the Largest Exchange Thefts Compared]({{site.url_complet}}/2026/10/30/bybit-hack-february-2025/)
- [Transient Storage in Practice: Reentrancy Locks, Solidity's `transient` and Two Real Failures]({{site.url_complet}}/2026/11/04/transient-storage-solidity-reentrancy-locks/)
