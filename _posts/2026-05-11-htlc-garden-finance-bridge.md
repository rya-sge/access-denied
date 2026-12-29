---
layout: post
title: "Hash Time-Locked Contracts — From First Principles to Garden Finance's Cross-Chain Bridge"
date: 2026-05-11
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: blockchain defi security
tags: htlc atomic-swap cross-chain bridge bitcoin defi security solidity
description: "How Hash Time-Locked Contracts make cross-chain swaps atomic, how Garden Finance uses them in a five-chain Bitcoin bridge, and what its Code4rena audit found."
image: /assets/article/blockchain/defi/garden-finance/garden_finance_mindmap.png
isMath: true
isMermaid: true
---

Hash Time-Locked Contracts (HTLCs) are one of the foundational primitives of trustless cross-chain protocols. Originally proposed in the context of Bitcoin payment channels and the [Lightning Network]({{site.url_complet}}/2023/12/21/lightning-network/), they have since become the standard mechanism for atomic swaps between blockchains that share no direct trust relationship. Garden Finance builds on this primitive to create a Bitcoin bridge operating across five chains simultaneously: EVM-compatible networks, Arbitrum, Starknet, Sui, and Solana.

This article explains HTLCs from first principles, then maps those principles onto Garden Finance's concrete implementation, and concludes with a structured threat model of the protocol.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills.
> This article is based on Garden Finance architecture submitted for a contest in Code4Rena in November 2025.
>
> https://github.com/code-423n4/2025-11-garden
> https://code4rena.com/reports/2025-11-garden
> https://code4rena.com/audits/2025-11-garden

[TOC]

## What you need to know first

The HTLC mechanism itself is built from first principles below; the Garden Finance and audit sections rely on the following mechanisms without explaining them.

- **Timelocks on Bitcoin.** A Bitcoin script can make an output spendable only after a given block height or time, which is how the refund branch of an HTLC is written on the Bitcoin leg. Other chains express the same condition with a block number, a slot or a timestamp checked by the contract.
- **EIP-712 and ERC-1271 signatures.** EIP-712 defines how to sign structured data off-chain so that a contract can rebuild the digest and check it, and ERC-1271 lets a smart-contract wallet answer that check itself. Garden uses both for gasless initiation and for instant refunds.
- **CREATE2 and clones.** `CREATE2` derives a contract's address from the deployer, a salt and the code, so the address is known before anything is deployed. A clone is a small proxy contract that forwards calls to a shared implementation, and parameters can be appended to its bytecode as immutable arguments.
- **Non-standard ERC-20 tokens and `SafeERC20`.** Some widely used tokens do not follow the ERC-20 return-value convention. OpenZeppelin's `SafeERC20` wraps the calls and reverts when a call fails, whatever the token returns.
- **Off-chain solver.** A service outside the chain that matches swap requests and sequences them, while the contracts on each chain enforce the outcome.
- **Code4rena audit contests.** Wardens submit findings that judges rank as High or Medium, while Low-severity and informational issues are grouped in QA reports, one per warden, of which the judges pick a top report.

---

## Hash Time-Locked Contracts — First Principles

### The Problem: Trustless Cross-Chain Exchange

Suppose Alice holds Bitcoin and Bob holds ETH. They want to exchange assets without trusting each other and without a centralised intermediary. A naive sequential approach fails: if Alice sends first, Bob can simply disappear; if Bob sends first, Alice can do the same. An HTLC solves this by making each leg of the swap conditional on the same cryptographic secret, with a timeout that unwinds the entire trade if either party fails to act.

### The Two Locks

An HTLC combines exactly two locking mechanisms:

**The hash lock.** Alice picks a random secret `s` and computes a commitment:

$$
\begin{aligned}
H = \text{SHA-256}(s)
\end{aligned}
$$

Funds locked with the hash lock can only be released by whoever presents `s` such that `SHA-256(s) == H`. SHA-256 is used specifically because it is natively supported on Bitcoin and can be faithfully reproduced on every other chain, enabling cross-chain secret verification.

**The time lock.** Funds are locked only for a finite window defined by a block number, a slot number, or a timestamp depending on the chain. After expiry, the depositing party can reclaim their funds unconditionally.

### The Atomic Swap Protocol

The two-party atomic swap proceeds in four steps:

1. **Setup.** Alice generates secret `s` and computes `H = SHA-256(s)`. She does not reveal `s` yet.

2. **Lock (both legs).** Alice locks her BTC with the hash lock `H` and a timelock `T_A` (e.g. 24 hours). Bob observes Alice's on-chain lock, verifies `H`, and locks his ETH with the *same* hash lock `H` but a *shorter* timelock `T_B < T_A` (e.g. 12 hours). The asymmetry in timelocks is deliberate: Alice must have enough time to redeem Bob's ETH and for Bob to subsequently redeem Alice's BTC using the now-revealed secret.

3. **Redeem.** Alice reveals `s` to claim Bob's ETH. The secret `s` is now public on the ETH chain. Bob observes it and uses it to claim Alice's BTC before `T_A` expires.

4. **Refund (fallback).** If either party fails to act before their timelock expires, each can reclaim their own funds. Neither party is ever at risk of losing funds: either both legs settle or both legs are refunded.

The atomicity guarantee is cryptographic. If the secret is revealed, both legs settle; if the timelocks expire, both legs refund. The final outcome is always symmetric, with no path where one party walks away with both assets.

```
Alice (BTC)                                        Bob (ETH)
    |                                                  |
    |-- Lock BTC (hash=H, timelock=T_A) ------------> Bitcoin
    |                                                  |
    |                Bob observes H, locks ETH         |
    |<------- Lock ETH (hash=H, timelock=T_B) -------- Ethereum
    |                                                  |
    |-- Redeem ETH (reveal secret s) ---------------> Ethereum
    |                 s is now public on-chain         |
    |                                                  |
    |                Bob claims BTC using s            |
    |                <-- Redeem BTC (secret s) ------- Bitcoin
```

### Security Properties

The protocol provides three security properties under the assumption that both blockchains are live and that transactions confirm within a reasonable time:

- **Atomicity.** Either both transfers succeed or neither does.
- **Non-custodial safety.** No third party ever holds both assets simultaneously.
- **Liveness.** Any party can unilaterally reclaim their funds after their timelock expires, even if the counterparty becomes unresponsive.

The critical assumption is **timelock ordering**: Bob's timelock must expire strictly before Alice's (`T_B < T_A`). This ordering is essential for two reasons:

- **Bob gets a redemption window.** The interval `T_A - T_B` lets Bob observe Alice's redemption on the ETH chain, extract the now-public secret `s`, and submit his own BTC redemption before Alice's timelock `T_A` expires.
- **Bob can refund safely.** If Bob's ETH leg expires before Alice acts (`T_B` reached), Bob can refund his ETH. At that point Alice has not yet revealed `s`, so she cannot redeem and will similarly refund her BTC when `T_A` arrives.

If the margin `T_A - T_B` is too small, there is a risk that the secret is revealed on-chain but Bob cannot confirm his BTC redemption transaction before `T_A` expires, causing Alice to claim both assets.

---

## Garden Finance's HTLC Bridge

### Architecture Overview

Garden Finance implements a five-chain HTLC bridge for a Bitcoin-to-EVM atomic swap product. An off-chain solver coordinates swap matching and sequencing; on-chain contracts enforce atomicity.

The EVM side is composed of the following contracts:

```
HTLCRegistry
  ├── HTLC           (ERC-20, Ethereum/L2)
  ├── ArbHTLC        (ERC-20, Arbitrum — uses ArbSys.arbBlockNumber())
  ├── NativeHTLC     (native ETH)
  ├── ArbNativeHTLC  (native ETH, Arbitrum)
  ├── UniqueDepositAddress (ERC-20 UDA clone)
  └── NativeUniqueDepositAddress (ETH UDA clone)
```

`HTLCRegistry` is the single entry point for users and the solver. It stores a mapping from ERC-20 token addresses to their corresponding HTLC contract and manages the deployment of Unique Deposit Addresses (UDAs).

### The Order Lifecycle

Every swap is identified by a globally unique `orderID`, computed as:

$$
\begin{aligned}
\text{orderID} = \text{SHA-256}\bigl(\text{abi.encode}(\text{chainId},\ H,\ \text{initiator},\ \text{redeemer},\ T,\ \text{amount},\ \text{address(this)})\bigr)
\end{aligned}
$$

where `H` is the secret hash and `T` is the timelock in blocks. The inclusion of `address(this)` and `chainId` makes every orderID globally unique across all chains and all HTLC contract instances.

The lifecycle of an EVM order consists of four functions:

| Function | Caller | Condition |
|----------|--------|-----------|
| `initiate` / `initiateOnBehalf` | Initiator or any funder | Tokens approved, valid params |
| `initiateWithSignature` | Any relayer | Valid EIP-712 sig from initiator |
| `redeem(orderID, secret)` | Anyone | `SHA-256(secret) == H`, order not fulfilled |
| `refund(orderID)` | Anyone | `block.number > initiatedAt + timelock` |
| `instantRefund(orderID, sig)` | Redeemer or with redeemer sig | Order not fulfilled, valid EIP-712 sig |

Once an order is redeemed or refunded, `fulfilledAt` is set to a non-zero block number. This single field prevents double-spend: subsequent calls to `redeem` or `refund` on the same `orderID` revert unconditionally.

```solidity
function redeem(bytes32 orderID, bytes calldata secret) external {
    Order storage order = orders[orderID];
    require(order.fulfilledAt == 0, HTLC__OrderFulfilled());
    require(secret.length == 32, HTLC__InvalidSecret());
    bytes32 secretHash = sha256(secret);
    address redeemer = order.redeemer;
    require(
        sha256(abi.encode(block.chainid, secretHash, order.initiator, redeemer,
                          order.timelock, order.amount, address(this))) == orderID,
        HTLC__InvalidSecret()
    );
    order.fulfilledAt = block.number;
    token.safeTransfer(redeemer, order.amount);
    emit Redeemed(orderID, secretHash, secret);
}
```

### Gasless Initiation via EIP-712

`initiateWithSignature` allows a relayer to open a swap on behalf of a user without the user paying gas. The initiator signs an EIP-712 typed data structure off-chain:

```solidity
bytes32 private constant _INITIATE_TYPEHASH =
    keccak256("Initiate(address redeemer,uint256 timelock,uint256 amount,bytes32 secretHash)");
```

The relayer then submits the transaction. `SignatureChecker.isValidSignatureNow` is used to support two kinds of signer: EOAs signing with ECDSA, and smart wallets verified through ERC-1271.

### Unique Deposit Addresses (UDA)

The UDA pattern solves a UX problem: users interacting with native wallet interfaces may not be able to call smart contract functions directly before sending tokens. A UDA provides a deterministic address computed via CREATE2 to which the user pre-deposits tokens. When the swap is initiated, the registry deploys a clone of the UDA contract at exactly that address, and the clone immediately opens the order on the HTLC on behalf of the user. The swap parameters are baked into the clone's immutable bytecode at deploy time.

*Implementation:* `HTLCRegistry.createERC20SwapAddress()`, `UniqueDepositAddress` and `HTLC.initiateOnBehalf()`.

```
User                 HTLCRegistry              UDA Clone              HTLC
 |                        |                        |                    |
 |--getERC20Address()---->|                        |                    |
 |<-- predictedAddr ------|                        |                    |
 |                        |                        |                    |
 |--transfer(token, amt)->|..........>predictedAddr (no code yet)       |
 |                        |                        |                    |
 |--createERC20SwapAddr()->|                        |                    |
 |                        |--cloneDeterministic()-->| (deployed)        |
 |                        |--functionCall(init())->|                    |
 |                        |                        |--initiateOnBehalf->|
 |                        |                        |    safeTransferFrom(UDA => HTLC)
```

### Multi-Chain Deployment

The table lists the contract deployed on each chain and the unit in which its timelock is counted.

| Chain | Contract | Timelock Unit |
|-------|----------|---------------|
| Ethereum / L2s | `HTLC`, `NativeHTLC` | Block numbers (~12 s/block) |
| Arbitrum | `ArbHTLC`, `ArbNativeHTLC` | `ArbSys.arbBlockNumber()` (~0.25 s/block) |
| Starknet | `htlc.cairo` | Milliseconds |
| Sui | `main.move` | Milliseconds (bounded to < 7 days) |
| Solana | Anchor programs | Slots (~400 ms/slot) |

Arbitrum requires a dedicated variant because `block.number` on Arbitrum returns the L1 block number, which updates every ~12 s, while `ArbSys.arbBlockNumber()` returns the L2 block number, which updates every ~0.25 s. Using the wrong value would produce dramatically different effective timelocks.

---

## Threat Model

This section presents the findings from the official Code4rena audit of Garden Finance (November 24 – December 08, 2025), published February 19, 2026. The audit yielded 1 unique medium-severity vulnerability and 64 QA reports compiling low-severity and informational issues.

| ID | Severity | Title | Component |
|----|----------|-------|-----------|
| M-01 | **Medium** | Unchecked `approve()` return causes permanent fund loss | `swap/UDA.sol` |
| L-01 | **Low** | Missing `redeemer != refundee` validation enables same-party orders and instant self-refunds | Solana (`solana-native-swaps`, `solana-spl-swaps`) |
| L-02 | **Low** | Project-wide spelling and identifier typos | EVM, Starknet |

### Medium Severity

#### M-01 — Unchecked `approve()` Return Causes Permanent Fund Loss in `UDA.sol`

When a UDA clone is initialised, it approves the HTLC to pull the deposited amount and then opens the order, but it ignores the boolean returned by `approve()`:

```solidity
// swap/UDA.sol, UniqueDepositAddress.initialize() (approve() call at line 38)
function initialize() public initializer {
    // ... parameter extraction ...
    HTLC(_addressHTLC).token().approve(_addressHTLC, amount); // return value ignored
    HTLC(_addressHTLC).initiateOnBehalf(
        refundAddress, redeemer, timelock, amount, secretHash, destinationData
    );
}
```

Non-standard ERC-20 tokens such as USDT and BNB return `false` instead of reverting when `approve()` fails. Because the return value is not checked, execution continues even when approval fails. The contract marks itself as initialized, the allowance remains at `0`, and `initiateOnBehalf()` executes, but the HTLC cannot transfer tokens because no allowance was granted. User funds become permanently locked with no recovery path. The contract already imports `SafeERC20` but does not use it for this call.

**Recommendation.** Use `safeApprove` from the already-imported `SafeERC20`:

```solidity
IERC20(HTLC(_addressHTLC).token()).safeApprove(_addressHTLC, amount);
```

### Low Severity

#### L-01 — Missing `redeemer != refundee` Validation Enables Same-Party Orders and Instant Self-Refunds

The `initiate` instruction in both Solana HTLC implementations (native SOL and SPL token) does not enforce `redeemer != refundee`. Orders can be created where the redeemer and refundee are the same address, despite the HTLC's intended separation of redeem and refund roles.

*Implementation:* `initiate` at L20–L64 and `instant_refund` at L130–L153 in `solana-native-swaps/src/lib.rs`; `initiate` at L22–L80 and `instant_refund` at L188–L23 in `solana-spl-swaps/src/lib.rs`.

Because `instant_refund` requires the redeemer's consent but no secret or timelock, the same address can immediately refund to itself without revealing the secret. The same address also becomes the beneficiary of both redeem and refund flows, breaking the "counterparty provides secret to redeem; initiator receives refund after expiry" invariant. Events and on-chain audit trails no longer distinguish counterparty roles, complicating monitoring and downstream integrations.

**Recommendation.** Add a distinctness check in both `initiate` functions:

```rust
require!(redeemer != refundee, ErrorCode::SamePartyOrder);
```

#### L-02 — Project-Wide Spelling and Identifier Typos

Several spelling mistakes exist across the EVM and Starknet codebases. EVM error identifiers are part of the ABI via custom error selectors (`keccak256(ErrorSignature)`); renaming changes the selector, and any external tooling or off-chain decoders expecting the old selector will fail unless updated.

**Code locations:**

- The native-ETH HTLC error `NativeHTLC__IncorrectFundsRecieved` misspells `Received`.

  *Implementation:* `swap/NativeHTLC.sol` (L82, L91).

- The Arbitrum native-ETH HTLC error `ArbNativeHTLC__IncorrectFundsRecieved` carries the same misspelling.

  *Implementation:* `swap/ArbNativeHTLC.sol` (L88, L97).

- The Starknet contract names a variable `intiate` instead of `initiate`.

  *Implementation:* `htlc.cairo` (L249, L257).

- The Starknet test suite uses the identifier `INTIATE_TYPE` instead of `INITIATE_TYPE`.

  *Implementation:* `HTLC.test.ts` (L449, L477, L514, L551, L587, L623, L1305, L1374, L1503).

**Recommendation.** Rename the two EVM errors to `NativeHTLC__IncorrectFundsReceived` and `ArbNativeHTLC__IncorrectFundsReceived` and update all call sites. In the Starknet code, rename the Cairo variable to `initiate` and use `INITIATE_TYPE` consistently across the test suite.

---

## Invariants

The following properties must hold at all times across every supported chain:

1. **Single fulfillment.** `fulfilledAt != 0` after any call to `redeem`, `refund`, or `instantRefund`. No orderID can be fulfilled twice.
2. **Correct recipient.** Funds move only to `order.initiator` on refund or to `order.redeemer` on redeem. No other address can receive protocol funds.
3. **Secret binding.** Redeeming requires `SHA-256(secret) == secretHash` as encoded in the orderID. Wrong secrets always revert.
4. **Timelock enforcement.** `refund` reverts unless `block.number > order.initiatedAt + order.timelock`.
5. **Consent for instant refund.** `instantRefund` requires either `msg.sender == order.redeemer` or a valid EIP-712 signature from the redeemer.
6. **UDA immutability.** Swap parameters baked into a deployed UDA clone's immutable bytecode cannot be altered after deployment.
7. **HTLC token immutability.** `isInitialized` prevents `initialise()` from being called more than once.

---

## Conclusion

Hash Time-Locked Contracts combine a cryptographic hash commitment with an expiry-based refund mechanism, which removes the need for a trusted third party in simple two-party swaps.

- **Atomicity comes from one shared secret.** Both legs are locked with the same hash, so revealing the secret settles both and letting the timelocks expire refunds both.
- **Timelock ordering is the critical assumption.** The responder's timelock must expire strictly before the initiator's (`T_B < T_A`), with enough margin for the second redemption to confirm.
- **Garden Finance extends the primitive** with a registry-based factory, gasless EIP-712 initiation, deterministic deposit addresses, and deployments across five heterogeneous chains.
- **One medium-severity vulnerability.** The Code4rena audit (November–December 2025) found that the unchecked `approve()` return value in `UDA.sol` can permanently lock funds when non-standard ERC-20 tokens such as USDT are used. The report recommends routing the call through the already-imported `SafeERC20`; its code uses `safeApprove`, which the OpenZeppelin v5 code the project pins no longer has, so the working call is `forceApprove`.
- **Two low-severity issues.** The top QA report also identified a missing role-distinctness check in the Solana implementations and project-wide identifier typos with ABI implications.
- **The core HTLC locking and redemption logic** across all five chains was found to be sound.

The diagram summarises how the HTLC primitive becomes Garden Finance's bridge, and where the audit's findings sit in it.

```mermaid
flowchart TD
    HL["Hash lock: SHA-256 secret"] --> AS["Atomic two-party swap, no trusted third party"]
    TL["Time lock: refund after expiry, T_B shorter than T_A"] --> AS
    AS --> GF["Garden Finance bridge"]
    GF --> REG["HTLCRegistry factory"]
    GF --> SIG["Gasless EIP-712 initiation"]
    GF --> UDA["Unique Deposit Addresses (CREATE2 clones)"]
    GF --> FIVE["Five chains: EVM, Arbitrum, Starknet, Sui, Solana"]
    UDA --> M01["M-01: unchecked approve() locks funds with USDT"]
    M01 --> FIX["Fix: SafeERC20 forceApprove (OZ v5 has no safeApprove)"]
    FIVE --> L01["L-01: Solana allows redeemer equal to refundee"]
    GF --> L02["L-02: identifier typos with ABI impact"]
    FIVE --> CORE["Core locking and redemption logic found sound"]
    classDef prim fill:#EEF5FF,stroke:#4A78B5,color:#000
    classDef garden fill:#EAF6F0,stroke:#2E8B67,color:#000
    classDef finding fill:#FDEEEE,stroke:#B54A4A,color:#000
    class HL,TL,AS prim
    class GF,REG,SIG,UDA,FIVE,CORE,FIX garden
    class M01,L01,L02 finding
```

Blue boxes are the HTLC primitive, green boxes Garden Finance's components and the fix, red boxes the audit findings.

![Mindmap of the HTLC bridge covering the core mechanism (hash lock, time lock, refund), Garden Finance's contracts and five-chain deployment, and the Code4rena findings]({{site.url_complet}}/assets/article/blockchain/defi/garden-finance/garden_finance_mindmap.png)

---

## Annex

### Key Terms

The table defines the terms of the HTLC mechanism and of Garden Finance's implementation, from the primitive to the contract names.

| Term | Definition |
|------|------------|
| **Hash Time-Locked Contract (HTLC)** | A contract that releases locked funds to whoever presents the preimage of a hash before a deadline, and refunds the depositor after it. |
| **Hash lock** | The condition that funds are released only to a caller presenting `s` such that `SHA-256(s)` equals the committed hash `H`. |
| **Time lock** | The condition that funds are locked for a finite window, defined by a block number, a slot or a timestamp, after which the depositor can reclaim them. |
| **Secret (preimage)** | The random value `s` chosen by the initiator; revealing it on one chain lets the counterparty redeem on the other. |
| **Atomic swap** | An exchange of assets across two chains in which either both transfers succeed or neither does. |
| **Timelock ordering** | The requirement `T_B < T_A`, which gives the responder time to redeem after the secret is revealed and lets both parties refund safely otherwise. |
| **Solver** | Garden Finance's off-chain component that coordinates swap matching and sequencing. |
| **`HTLCRegistry`** | The single EVM entry point for users and the solver, mapping each ERC-20 token to its HTLC contract and deploying UDAs. |
| **`orderID`** | The SHA-256 hash of the chain ID, secret hash, initiator, redeemer, timelock, amount and contract address that identifies an order across all chains and instances. |
| **`fulfilledAt`** | The order field set to a non-zero block number on redeem or refund, which makes any second redeem or refund revert. |
| **`initiateWithSignature`** | The function that lets a relayer open a swap with the initiator's EIP-712 signature, so the user pays no gas. |
| **`instantRefund`** | The function that refunds an unfulfilled order before the timelock expires, with the redeemer's call or EIP-712 signature as consent. |
| **Unique Deposit Address (UDA)** | A CREATE2-predicted address to which the user deposits tokens before a clone is deployed there to open the order. |
| **`SafeERC20`** | OpenZeppelin's wrapper library for ERC-20 calls, whose safe variants revert when a token reports failure. |
| **QA report** | The Code4rena report format that groups a warden's low-severity and informational issues. |

## Frequently Asked Questions

**Q: Why is SHA-256 used for the hash lock?**

Because it is natively supported on Bitcoin and can be faithfully reproduced on every other chain, so the same secret can be verified on both legs of a swap.

**Q: Why must Bob's timelock expire before Alice's?**

The interval `T_A - T_B` lets Bob observe Alice's redemption on the ETH chain, extract the revealed secret and redeem the BTC before `T_A`. If Bob's leg expires first without Alice acting, Bob refunds, and Alice, who has not revealed the secret, refunds later at `T_A`. With too small a margin, the secret can be public while Bob's BTC redemption has not confirmed, and Alice can claim both assets.

**Q: How does Garden prevent an order from being redeemed or refunded twice?**

Redeem and refund both set `fulfilledAt` to the current block number, and every later call to `redeem` or `refund` on the same `orderID` checks that field and reverts.

**Q: Why does Arbitrum need its own HTLC variant?**

On Arbitrum, `block.number` returns the L1 block number, about every 12 seconds, while `ArbSys.arbBlockNumber()` returns the L2 block number, about every 0.25 seconds. A timelock counted in the wrong one would last a very different time from the one intended.

**Q: What problem does a Unique Deposit Address solve, and why does it rely on CREATE2?**

Some users send tokens from wallet interfaces that cannot call a contract function first. CREATE2 lets the registry compute the deposit address in advance, the user sends tokens there, and the registry later deploys a clone at that address which opens the order with the parameters fixed in its bytecode.

**Q: Why does the unchecked `approve()` in `UDA.sol` lock funds permanently rather than revert?**

The clone's `initialize()` runs once. With a token that returns `false` instead of reverting, the failed approval goes unnoticed, the clone is marked initialised and `initiateOnBehalf()` runs, but the HTLC holds no allowance to pull the tokens. Since the parameters are immutable and the initialiser cannot run again, the deposited funds have no recovery path.

**Q: Why is an order with the same redeemer and refundee a problem on Solana?**

`instant_refund` needs only the redeemer's consent, with no secret and no timelock. When the same address holds both roles, it can refund to itself at once, and the order no longer separates the counterparty who redeems from the initiator who is refunded, which also blurs monitoring.

## Gaps

The points below are stated in the article without a source, or rest on parts of the sources the article does not quote.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| The recommended fix calls `safeApprove`, as the Code4rena report does, but the contest repository pins OpenZeppelin Contracts at commit `0de8004a` (2025-11-19, a v5 development commit), whose `SafeERC20` has `forceApprove` and no `safeApprove`; the function was deprecated in 4.x and is absent from every 5.x release. | The recommended code does not compile against the library the project imports; `forceApprove` is the v5 equivalent and also handles tokens that require the allowance to be reset to zero first, such as USDT. | `evm/lib/openzeppelin-contracts` in the [Code4rena contest repository](https://github.com/code-423n4/2025-11-garden) and [`SafeERC20.sol` at `0de8004a`](https://github.com/OpenZeppelin/openzeppelin-contracts/blob/0de8004a14d281e1522a12da6b84ea8d389e1631/contracts/token/ERC20/utils/SafeERC20.sol) (commit of 2025-11-19, both accessed 2026-12-29), and the M-01 mitigation in the [Code4rena report](https://code4rena.com/reports/2025-11-garden) (published 2026-02-19, accessed 2026-12-29). |
| The statement that USDT and BNB "return `false` instead of reverting when `approve()` fails" repeats the Code4rena report's M-01 wording, but it does not match USDT on Ethereum: its `approve` is declared with no return value, and it reverts when asked to change a non-zero allowance to another non-zero value. Called through a standard `IERC20` interface that expects a `bool`, a call that returns no data reverts in Solidity 0.8 rather than returning `false`. BNB's behaviour was not checked. | M-01's impact depends on how these tokens behave: with USDT the bare `approve()` would make the call revert rather than continue silently, so the failure mode the article describes needs re-checking. | The verified source of the [Tether USD contract on Ethereum](https://etherscan.io/address/0xdac17f958d2ee523a2206206994597c13d831ec7#code) (undated page, accessed 2026-12-29), the `forceApprove` documentation in [`SafeERC20.sol` at `0de8004a`](https://github.com/OpenZeppelin/openzeppelin-contracts/blob/0de8004a14d281e1522a12da6b84ea8d389e1631/contracts/token/ERC20/utils/SafeERC20.sol), and the M-01 entry of the [Code4rena report](https://code4rena.com/reports/2025-11-garden) (published 2026-02-19, accessed 2026-12-29). |
| The statement that the core HTLC logic "was found to be sound" is not quoted from the report. | An audit report lists findings; it does not by itself certify the absence of others. | Check what the [Code4rena report](https://code4rena.com/reports/2025-11-garden) says about the scope and the unfound issues. |
| The timelock values Garden uses in production are not given; the 24-hour and 12-hour values are an illustration. | The safety margin `T_A - T_B` is what protects the responder. | Look for the timelock bounds in the solver and contracts of the [Code4rena contest repository](https://github.com/code-423n4/2025-11-garden). |
| The Starknet, Sui and Solana implementations are described by a table only (milliseconds, a cap below 7 days, slots); no code is shown. | The invariants are stated "across every supported chain". | Read `htlc.cairo`, `main.move` and the Solana programs in the [Code4rena contest repository](https://github.com/code-423n4/2025-11-garden). |
| The block and slot times (about 12 s, 0.25 s, 400 ms) are approximations without a source. | They set how long a timelock counted in blocks or slots lasts. | Check each chain's documentation; no source is cited in the article. |
| The origin of HTLCs in Bitcoin payment channels and the Lightning Network is stated from general knowledge. | It frames the history of the primitive. | Compare with the [BOLT 3 transaction specification](https://github.com/lightning/bolts/blob/master/03-transactions.md) and the linked Lightning Network article. |

---

## References

- [Garden Finance](https://garden.finance/)
- code4rena
  - https://github.com/code-423n4/2025-11-garden
  - https://code4rena.com/reports/2025-11-garden
  - https://code4rena.com/audits/2025-11-garden
- [Bitcoin Lightning Network HTLC specification](https://github.com/lightning/bolts/blob/master/03-transactions.md)
- [OpenZeppelin Contracts v5 — SafeERC20](https://docs.openzeppelin.com/contracts/5.x/api/token/erc20#SafeERC20)
- [OpenZeppelin Contracts v5 — EIP712](https://docs.openzeppelin.com/contracts/5.x/api/utils#EIP712)
- [ERC-1271: Standard Signature Validation Method for Contracts](https://eips.ethereum.org/EIPS/eip-1271)
- [Code4rena severity classification](https://docs.code4rena.com/awarding/judging-criteria/severity-categorization)
- [Claude Code](https://claude.com/product/claude-code)

### Related articles

- [Main Concepts Behind the Lightning Network ]({{site.url_complet}}/2023/12/21/lightning-network/)
- [Cross-Chain Bridge Threat Model - Assets, Trust Boundaries, STRIDE and Threat Register]({{site.url_complet}}/2026/07/31/cross-chain-bridge-threat-model/)
- [Cross-Chain Bridge Hacks - Ten Incidents, Five Failure Classes]({{site.url_complet}}/2026/07/31/cross-chain-bridge-hacks/)
