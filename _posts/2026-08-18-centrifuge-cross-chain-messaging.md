---
layout: post
title: "Centrifuge Cross-Chain Messaging — Per-Pool Adapter Quorums, Batching and Failure Recovery"
date:   2026-08-18
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: blockchain security defi solidity
tags: BA-bridge cross-chain bridge centrifuge multi-adapter quorum layerzero wormhole axelar ccip messaging
series: centrifuge
description: "How Centrifuge routes messages between chains: per-pool adapter sets, an n-of-m vote counter that tolerates duplicates, transient batching and recovery paths."
image: /assets/article/blockchain/defi/cross-chain-bridge/2026-08-18-centrifuge-cross-chain-messaging-mindmap.png
isMath: true
---

Two earlier articles on this site examined cross-chain bridges from the outside: [ten incidents grouped into five failure classes]({{site.url_complet}}/2026/07/31/cross-chain-bridge-hacks/), and [a STRIDE threat model]({{site.url_complet}}/2026/07/31/cross-chain-bridge-threat-model/) of the assets and trust boundaries involved. This one goes the other way and reads a production implementation in detail. Centrifuge does not operate a bridge; it operates a protocol whose pools span several chains, and it treats the transport layer as replaceable. Messages travel over Axelar, Wormhole, LayerZero and Chainlink CCIP simultaneously, and a message is only executed once enough of them independently deliver it. This article follows a message end to end and examines the vote accounting, the batching, the payment routes, and what happens when any part of it fails.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article reads contracts and assumes the reader knows what a smart contract and a bridge are; the mechanisms below are used without being derived.

- **Hub-and-spoke pools.** A Centrifuge pool is created on one chain, its hub, which keeps the accounting and the approvals, while spoke chains hold the vaults that investors use. The messages in this article travel between a hub and its spokes, which is why a pool identifier records the chain it was created on. The [series article on vaults]({{site.url_complet}}/2026/08/18/centrifuge-vaults/) describes that model.
- **General message passing.** Axelar, Wormhole, LayerZero and Chainlink CCIP each carry an arbitrary payload from a contract on one chain to a contract on another, and each relies on its own validators or attesters to vouch that the message was sent. This article treats them as interchangeable transports; [How LayerZero V2 Works]({{site.url_complet}}/2026/11/16/layerzero-v2-architecture/) and [Chainlink CCIP — from DONs to Cross-Chain Verifiers]({{site.url_complet}}/2026/11/16/chainlink-ccip-architecture/) describe two of them in depth.
- **An n-of-m threshold.** An action waits until n of m independent parties report the same thing, so the result stays correct as long as fewer than n of them fail or are compromised together. `MultiAdapter` applies the rule to transports instead of signers.
- **The 63/64 gas rule.** Since [EIP-150](https://eips.ethereum.org/EIPS/eip-150), a call forwards at most 63/64 of the caller's remaining gas, so each nested call has a little less gas than the one above it. The gas formula in "Paying for delivery" compensates for that loss at every hop.
- **Transient storage.** [EIP-1153](https://eips.ethereum.org/EIPS/eip-1153) added storage that keeps its value for one transaction and is cleared afterwards, and Solidity exposes it with the `transient` keyword. The gateway builds its batches there, as described in [Transient Storage in Practice]({{site.url_complet}}/2026/11/04/transient-storage-solidity-reentrancy-locks/).
- **The ward pattern.** Centrifuge contracts keep a `wards` mapping of authorised addresses, and the `auth` modifier restricts a function to them. "`auth`-gated" in this article means callable only by such an address.

## The pipeline

A message crosses in seven hops, four on the source chain and three on the destination.

![Centrifuge messaging pipeline: on the source chain a protocol contract calls MessageDispatcher, Gateway prices and pays through GasService and SubsidyManager, and MultiAdapter fans out to Axelar, Wormhole and LayerZero adapters; on the destination chain MultiAdapter counts votes, then Gateway and MessageProcessor execute the handler]({{site.url_complet}}/assets/article/blockchain/defi/cross-chain-bridge/centrifuge-messaging-pipeline-concept.png)

On the way out, a protocol contract calls `MessageDispatcher`, which serialises a typed struct into bytes. `Gateway` decides whether the message joins an in-progress batch or ships immediately, prices it through `GasService`, and pays for it. `MultiAdapter` fans the payload out to every adapter configured for that destination and pool. Each adapter hands it to its own transport.

On the way in, each transport delivers to its adapter, which authenticates the remote sender and forwards to `MultiAdapter`. Votes are counted there. Once the threshold is met the payload goes to `Gateway`, which splits the batch back into individual messages and executes each one through `MessageProcessor`, which deserialises and dispatches to the right handler.

`MultiAdapter` holds the trust assumption and `Gateway` holds the failure handling, so those two contracts carry most of what follows.

## The pool is the routing key

There are 26 message types. Five are pool-independent (`ScheduleUpgrade`, `CancelUpgrade`, `RecoverTokens`, `RegisterAsset`, `SetPoolAdapters`), and the remaining 21 carry a `PoolId` at byte offset 1, immediately after the one-byte type tag:

```solidity
function messagePoolId(bytes memory message) internal pure returns (PoolId poolId) {
    uint8 kind = message.toUint8(0);

    // All messages from NotifyPool to the end contains a PoolId in position 1.
    if (kind >= uint8(MessageType.NotifyPool)) {
        return PoolId.wrap(message.toUint64(1));
    }

    return PoolId.wrap(0);
}
```

The enum ordering is load-bearing. Because every pool-dependent type sorts after `NotifyPool`, a single comparison decides whether byte 1 holds a pool identifier, and the routing layer can extract it without a full deserialisation.

That identifier selects the adapter set:

```solidity
mapping(uint16 centrifugeId => mapping(PoolId => IAdapter[])) public adapters;
```

Each pool therefore chooses its own transports, per destination chain, and pool-independent messages resolve to pool 0, the protocol-wide set that `OpsGuardian.initAdapters` configures once per chain pair. There is no implicit fallback: `MultiAdapter.send` reverts with `EmptyAdapterSet` if the pool has no adapters configured for that destination, so a pool must either be given its own set through `Hub.setAdapters` or it cannot send.

`PoolId` is itself a composite, which is what allows the receiving side to verify provenance without a registry lookup:

```solidity
type PoolId is uint64;

function centrifugeId(PoolId poolId) pure returns (uint16) {
    return uint16(PoolId.unwrap(poolId) >> 48);
}
```

The top 16 bits name the chain the pool was created on, the low 48 bits are a local counter. `AssetId` uses the same layout in 128 bits.

## The vote counter

`MultiAdapter` holds at most `MAX_ADAPTER_COUNT = 8` adapters per pool and destination, with three configured parameters:

| Parameter | Meaning |
|-----------|---------|
| `quorum` | Number of configured adapters, set implicitly to the array length |
| `threshold` | How many distinct adapters must deliver before execution, at most `quorum` |
| `recoveryIndex` | Index at which the array switches from primary adapters to recovery adapters |

Each adapter is assigned a sequential id starting at 1, and the inbound state per payload hash is a small array:

```solidity
struct Inbound {
    /// @dev Counts are stored as integers (instead of boolean values) to accommodate duplicate
    ///      messages (e.g. two investments from the same user with the same amount) being
    ///      processed in parallel. The entire struct is packed in a single bytes32 slot.
    ///      Max int16 = 32,767 so at most 32,767 duplicate messages can be processed in parallel
    int16[MAX_ADAPTER_COUNT] votes;
    uint128 sessionId;
}
```

Counting votes rather than setting booleans is what makes duplicate messages safe. Two investors submitting identical requests produce byte-identical payloads and therefore the same hash, and a boolean map would silently merge them. With counters, the second copy accumulates its own votes and executes separately.

![MultiAdapter inbound flow: reject an unregistered adapter, forward at once when the quorum is one, reset votes on a new session, add the vote, and once the threshold is met decrement the votes and forward the payload to Gateway]({{site.url_complet}}/assets/article/blockchain/defi/cross-chain-bridge/centrifuge-adapter-quorum-workflow.png)

### Why the counters are signed

What happens after the threshold is reached is less obvious:

```solidity
if (state.votes.countPositiveValues(adapter.quorum) >= adapter.threshold) {
    state.votes.decreaseFirstNValues(adapter.quorum, adapter.recoveryIndex);
    gateway.handle(centrifugeId, payload);
}
```

```solidity
function decreaseFirstNValues(int16[8] storage arr, uint8 numValues, uint8 numValuesLowerZero) internal {
    for (uint256 i; i < numValues; i++) {
        if (i >= numValuesLowerZero && arr[i] <= 0) continue;
        arr[i] -= 1;
    }
}
```

Execution consumes one vote from every adapter in the quorum, not only from those that voted. An adapter below `recoveryIndex` is decremented unconditionally and goes negative, which records a debt: when its delivery finally arrives, the increment settles that debt rather than counting toward a fresh execution. Without it, a threshold of two out of three would execute on the first two deliveries and then execute a second time when the third arrived alongside a later duplicate.

Adapters at or above `recoveryIndex` are exempt, since the loop skips them when their count is not positive. A recovery adapter that stays idle accumulates no debt, so its vote remains available for the moment it is needed. A normal transport and a recovery transport differ only by that `continue`.

### Reconfiguration invalidates history

`setAdapters` increments a global `lastSessionId` and stamps it on every adapter it installs. Inbound state carries the session it was accumulated under:

```solidity
if (adapter.activeSessionId != state.sessionId) {
    // Clear votes from previous session
    delete state.votes;
    state.sessionId = adapter.activeSessionId;
}
```

Partial votes collected under an old adapter set are discarded on first contact rather than being migrated. Removing a compromised adapter therefore also removes any half-finished consensus it participated in, which matters because ids are positional and a reused index would otherwise inherit the departed adapter's votes.

One optimisation is worth flagging when reviewing a deployment: a quorum of exactly one bypasses the vote counter entirely and forwards straight to the gateway. Single-adapter configurations get no independent confirmation at all, which is a deployment choice rather than a protocol property.

## Batching in transient storage

Cross-chain calls are dominated by per-message overhead, so `Gateway` accumulates messages within a transaction and sends one payload per destination.

```solidity
bool public transient isBatching;
bool internal transient _isSendingBatch;
address internal transient _batcher;
```

The batch itself lives in transient storage keyed by destination and pool, with a parallel accumulator for the gas limit:

```solidity
function _outboundBatchSlot(uint16 centrifugeId, PoolId poolId) internal pure returns (bytes32) {
    return keccak256(abi.encode("outboundBatch", centrifugeId, poolId));
}
```

Since the slot is per `(chain, pool)` pair, messages for different pools never merge, and a locator for each pair is pushed onto a transient array the first time that pair is written. On close, the gateway walks the locators and sends one payload each. The inbound side re-checks the invariant while splitting: every message in a batch must report the same pool, or `MalformedBatch` reverts.

Batching is entered through a callback pattern rather than an explicit open and close:

```solidity
function withBatch(bytes memory data, uint256 callbackValue, address refund) public payable {
    ...
    _batcher = msg.sender;
    (bool success, bytes memory returnData) = msg.sender.call{value: callbackValue}(data);
    ...
    // Force the user to call lockCallback()
    require(address(_batcher) == address(0), CallbackWasNotLocked());
```

The caller must clear `_batcher` from inside the callback via `lockCallback`, which only the original caller can do. A contract that fails to lock reverts the whole batch. Combined with `_isSendingBatch`, which rejects any new message while accumulated batches are being dispatched, this closes the reentrancy paths around a partially built batch.

Batches are bounded. Each message's gas limit is added to a running total that must stay under `maxBatchGasLimit(centrifugeId)`, a per-chain block-capacity figure packed one byte per chain into a single immutable word and expressed in millions of gas. A batch that would exceed the destination chain's practical limit reverts at build time with `BatchTooExpensive`, rather than becoming an undeliverable payload.

## Paying for delivery

`GasService` stores a benchmarked gas figure for every message type, regenerated by a script in the repository:

```solidity
notifyShareClass = _gasValue(1883390);
updateVaultDeployAndLink = _gasValue(2866252);
requestCallback = _gasValue(355279); // approve deposit case
```

Each is inflated for the calls made on the way in:

$$
\begin{aligned}
G_{\text{overall}} = \left(G_{\text{process}} + G_{\text{base}}\right) \cdot \frac{64^3}{63^3}
= \left(G_{\text{process}} + G_{\text{base}}\right) \cdot \frac{262144}{250047}
\end{aligned}
$$

The cube is deliberate. EIP-150 forwards at most 63/64 of remaining gas per call, and the inbound path crosses three call boundaries: executor to adapter, adapter to `MultiAdapter`, and `MultiAdapter` to `Gateway`. The reserve therefore has to survive three applications of that rule. `BASE_COST` of 75,000 covers the gateway and multi-adapter work itself, and `PROCESS_FAIL_MESSAGE_GAS` of 35,000 is held back so a failing message still has enough gas to record its own failure.

Three payment routes exist.

- **Direct.** The caller sends native value; `Gateway` estimates the cost across all adapters, forwards it, and returns the remainder to a caller-specified refund address.
- **Pool subsidy.** `SubsidyManager` holds a `RefundEscrow` per pool that anyone can top up with `deposit(poolId)`. Authorised protocol contracts pull from it, which is how an investor's cross-chain request gets paid for without the investor holding gas on both chains.
- **Unpaid mode.** When `unpaidMode` is set and the value is short, the batch is not dropped. It is recorded as underpaid and can be settled later by anyone:

```solidity
struct Underpaid {
    uint128 gasLimit;
    uint64 counter;
}
```

`repay` decrements the counter and re-attempts the send at the originally recorded gas limit. The counter, again, exists so identical batches queued more than once are settled once each.

## Executing on arrival

The inbound gateway splits the batch and processes each message under an explicit gas reservation:

```solidity
uint128 gasLimit = messageProperties.messageProcessingGasLimit(localCentrifugeId, message);
require(gasleft() >= gasLimit, NotEnoughGas());

_safeProcess(centrifugeId, message, messageHash, gasLimit);
```

Execution is deliberately isolated:

```solidity
(bool success, bytes memory err) = address(processor)
    .excessivelySafeCall(
        gasLimit - PROCESS_FAIL_MESSAGE_GAS,
        0,
        ERR_MAX_LENGTH,
        abi.encodeWithSelector(IMessageHandler.handle.selector, centrifugeId, message)
    );

if (success) {
    emit ExecuteMessage(centrifugeId, messageHash);
} else {
    failedMessages[centrifugeId][messageHash]++;
    emit FailMessage(centrifugeId, messageHash, err);
}
```

`excessivelySafeCall` caps copied return data at 128 bytes, which defeats the return bomb where a handler returns megabytes of data to force an out-of-gas in the caller. More importantly, a failing message does not revert the batch. It increments a counter and the loop continues, so one bad message cannot block the twenty behind it.

Recovery is then permissionless:

```solidity
function retry(uint16 centrifugeId, bytes memory message) external pauseable {
    bytes32 messageHash = keccak256(message);
    require(failedMessages[centrifugeId][messageHash] > 0, NotFailedMessage());

    failedMessages[centrifugeId][messageHash]--;
    processor.handle(centrifugeId, message);
    ...
}
```

Anyone may retry a message that previously failed, and only such a message: the counter is the authorisation. Note that `retry` calls the processor directly with no gas cap, so a message that failed on gas can succeed on a second attempt with a larger transaction, while a message failing on logic simply fails again and the counter stays consumed only on success, since the call reverts before the decrement is committed.

## What the adapters actually verify

The four transport adapters are thin and share a shape. Each holds an immutable `entrypoint`, a wiring map in both directions, and validates two things on receive: that the caller is the expected local transport contract, and that the remote sender matches the wired counterpart for that source chain.

```solidity
WormholeSource memory source = sources[sourceWormholeId];
require(source.addr != address(0) && source.addr == sourceAddress.toAddressLeftPadded(), InvalidSource());
require(msg.sender == address(relayer), NotWormholeRelayer());
```

Sending is symmetric: `require(msg.sender == address(entrypoint), NotEntrypoint())`, so only `MultiAdapter` can emit through an adapter. Each also carries a `RECEIVE_COST` constant for its own delivery overhead, which is added to the gas limit passed downstream: 70,000 for Wormhole, 26,000 for Axelar, 4,000 for both LayerZero and CCIP.

Wiring is one-shot per chain, guarded at the guardian level:

```solidity
function wire(address adapter, uint16 centrifugeId, bytes memory data) external onlySafe {
    require(!IAdapterWiring(adapter).isWired(centrifugeId), AdapterAlreadyWired());
    IAdapterWiring(adapter).wire(centrifugeId, data);
}
```

Rewiring a live adapter to a different remote address is therefore not an available operation, which removes a class of governance mistake. Replacing a transport means installing a different adapter through `setAdapters`, which invalidates pending votes as a side effect.

## Emergency controls

Four mechanisms operate at different granularities.

- **`RecoveryAdapter`** is an adapter that implements `send` as a no-op returning empty data, and `handle` as an `auth`-gated injection into the entrypoint. It can introduce a message into the protocol without any transport having carried it, and it can never emit one. Placed at or above `recoveryIndex`, it supplies the missing vote when a transport is down or has censored a payload, without accumulating debt while unused.
- **`blockOutgoing(centrifugeId, poolId, isBlocked)`** stops outbound traffic for one pool toward one chain. `ProtocolGuardian` uses it with pool 0 for the protocol-wide case; a pool manager can invoke it for their own pool.
- **Global pause** gates `handle`, `send`, `retry` and `repay` through a `pauseable` modifier reading `Root.paused()`.
- **Source authentication** in `MessageProcessor` restricts privileged message types by origin. Upgrade scheduling, upgrade cancellation and token recovery are accepted only from `MAINNET_CENTRIFUGE_ID`, and asset registration and adapter configuration only from the chain encoded in the identifier they carry:

```solidity
} else if (kind == MessageType.SetPoolAdapters) {
    MessageLib.SetPoolAdapters memory m = message.deserializeSetPoolAdapters();
    require(centrifugeId == PoolId.wrap(m.poolId).centrifugeId(), OnlyFromSource());
```

That check is the reason the chain identifier is embedded in `PoolId` and `AssetId` rather than kept in a registry. A compromised spoke cannot reconfigure another pool's adapters, because the pool identifier itself declares which chain is allowed to speak for it.

## Reading the design against the threat model

Mapping the mechanisms onto the failure classes from the earlier articles gives a compact summary of what is and is not covered.

| Failure class | Mechanism | Residual exposure |
|---------------|-----------|-------------------|
| Single verifier compromise | n-of-m adapter threshold over independent transports | A configuration with quorum 1, which bypasses voting entirely |
| Forged or replayed message | Per-payload vote accounting with signed counters, plus per-adapter source authentication | Correlated compromise of `threshold` transports |
| Privileged message from the wrong chain | `OnlyFromMainnet` and `OnlyFromSource` checks against the identifier's embedded chain | Compromise of the mainnet hub itself |
| Stuck or failing message | Failure counter plus permissionless `retry`, underpaid batches plus `repay` | A message that fails deterministically on logic |
| Transport outage or censorship | `RecoveryAdapter` injection, exempt from vote debt | Requires an authorised party to act |
| Malicious handler return data | `excessivelySafeCall` with a 128-byte copy cap | None material at this layer |
| Runaway or unwanted traffic | Per-pool `blockOutgoing`, global pause, per-chain batch gas ceiling | Governance latency |

The trust assumption has been moved rather than eliminated. A message is as safe as the assumption that `threshold` of the configured transports do not fail together, and each of those transports has its own validator set with its own history. What the design does buy is that the assumption is explicit, configurable per pool, and revocable without redeploying anything.

## Conclusion

Centrifuge's messaging layer treats transports as interchangeable and puts the security decision in one contract. `MultiAdapter` decides how many independent deliveries a payload needs before the protocol acts on it, and that number is set per pool and per destination rather than protocol-wide. Around it, `Gateway` handles the operational realities: batching within a transaction, pricing from benchmarked per-type gas figures, subsidised payment so end users need no gas on the destination chain, and a failure counter that keeps one bad message from blocking a batch.

Three implementation details do more work than their size suggests:

- **Signed vote counters** make duplicate payloads safe and prevent a late delivery from triggering a second execution.
- **Session identifiers** discard partial consensus when the adapter set changes.
- **The `recoveryIndex` split** exempts recovery adapters from vote debt, which is what lets a standby transport sit idle and still be usable the moment it is needed.

The trust assumption is moved rather than removed: a message is as safe as the assumption that `threshold` of the configured transports do not fail together, and a quorum of one skips the vote altogether.

The diagram below follows a message through the layer: solid arrows are the message's path, dashed arrows attach the vote-counting details and the remaining trust assumption to `MultiAdapter`.

![Summary of Centrifuge messaging: the outbound Gateway batches, prices and pays, interchangeable transports deliver to MultiAdapter, which forwards a payload once a per-pool threshold is met, protected by signed counters, session identifiers and the recoveryIndex split, while the inbound Gateway isolates failing messages]({{site.url_complet}}/assets/article/blockchain/defi/cross-chain-bridge/2026-08-18-centrifuge-cross-chain-messaging-conclusion.png)

![Mindmap of Centrifuge cross-chain messaging covering routing by pool, the adapter quorum, outbound batching and payment, inbound execution and retry, and the recovery and emergency controls]({{site.url_complet}}/assets/article/blockchain/defi/cross-chain-bridge/2026-08-18-centrifuge-cross-chain-messaging-mindmap.png)

## Annex

### Key Terms

The table defines the terms of the messaging layer that the article uses, from the adapter to the recovery path.

| Term | Definition |
|------|------------|
| **Adapter** | A contract wrapping one transport (Axelar, Wormhole, LayerZero, CCIP), responsible for sending a payload and authenticating incoming deliveries from its wired counterpart. |
| **Quorum** | The number of adapters configured for a given destination chain and pool, set implicitly to the length of the adapter array, capped at eight. |
| **Threshold** | How many distinct adapters must deliver the same payload before it is executed; at most the quorum. |
| **Recovery index** | The array position at which adapters stop being decremented unconditionally after an execution, marking them as standby transports. |
| **Session identifier** | A counter stamped on every adapter when a set is installed, used to discard votes accumulated under a previous configuration. |
| **Centrifuge id** | A 16-bit chain identifier embedded in the high bits of `PoolId` and `AssetId`, letting a receiver check which chain is entitled to send a given privileged message. |
| **Locator** | A packed destination-and-pool key pushed to a transient array so the gateway knows which accumulated batches to dispatch when batching ends. |
| **Underpaid batch** | A batch whose sender did not cover the estimated cost, recorded with its gas limit and a counter so anyone can settle it later through `repay`. |
| **Subsidy** | Native value held in a per-pool `RefundEscrow` that authorised protocol contracts draw on to pay messaging costs on a user's behalf. |
| **Recovery adapter** | An adapter that cannot send and whose `handle` is authority-gated, used to inject a message directly when a transport is unavailable. |

### Security Implementation Checklist

The items below are the properties an n-of-m cross-chain messaging layer has to hold for its trust assumption to mean what it claims.

#### Consensus over transports

These checks concern how deliveries from several transports are counted into one decision.

| Check | Security requirement | Failure mode if violated |
|:---:|------------|------------|
| ☐ | Delivery counts are per adapter and per payload, never a single shared counter. | One compromised transport delivering repeatedly reaches the threshold alone. |
| ☐ | Counters are signed, and an execution consumes one vote from every non-recovery adapter in the quorum. | A late delivery from a slow adapter combines with a duplicate payload to execute the message twice. |
| ☐ | Counters, not booleans, so byte-identical payloads accumulate independently. | Two legitimate identical requests are merged and one is silently dropped. |
| ☐ | Changing the adapter set invalidates votes accumulated under the old set. | A newly installed adapter inherits the positional votes of the one it replaced. |
| ☐ | An adapter must be registered for the exact destination chain and pool whose message it delivers. | An adapter authorised for one pool injects messages on behalf of another. |
| ☐ | Deployments with a quorum of one are treated as trusted-transport deployments, not verified ones. | A configuration that bypasses the vote path entirely is mistaken for an n-of-m guarantee. |

#### Message authenticity and scope

These checks concern who may send or inject a message, and for which pool and chain.

| Check | Security requirement | Failure mode if violated |
|:---:|------------|------------|
| ☐ | Each adapter verifies both the local transport caller and the wired remote sender. | Any contract on the source chain can inject payloads through the transport. |
| ☐ | Only the multi-adapter entrypoint may cause an adapter to emit. | An arbitrary caller sends protocol-shaped messages at the pool's expense. |
| ☐ | Privileged message types are accepted only from the chain entitled to send them, checked against the identifier the message carries. | A compromised spoke schedules an upgrade or reconfigures another pool's transports. |
| ☐ | Every message in a batch is verified to belong to the same pool during the inbound split. | A batch mixes pools, so a routing decision made once is wrong for part of the payload. |
| ☐ | Adapter wiring for a given chain is one-shot and cannot be silently repointed. | A governance action redirects a live adapter to an attacker-controlled counterpart. |

#### Execution and liveness

These checks concern what happens once a message is accepted: execution, failure, retry and recovery.

| Check | Security requirement | Failure mode if violated |
|:---:|------------|------------|
| ☐ | Handler execution is isolated so one failing message does not revert the whole batch. | A single malformed message blocks every message queued behind it, indefinitely. |
| ☐ | Return data from the handler is copied under a fixed cap. | A handler returning very large return data forces an out-of-gas in the caller. |
| ☐ | Remaining gas is checked against the message's requirement before each execution, with a reserve held back for recording failure. | A message runs out of gas mid-execution and its failure is never recorded, so it cannot be retried. |
| ☐ | Retry is limited to messages that failed, tracked by a counter that decrements once per successful retry. | Arbitrary messages can be replayed, or a failed message can be executed more times than it was delivered. |
| ☐ | Batch gas totals are capped against the destination chain's capacity at build time. | An oversized batch is paid for and dispatched but can never be executed on arrival. |
| ☐ | A recovery path exists that can inject a message without any transport, and it can never emit one. | A transport outage permanently strands a pool, or the recovery path becomes a second unmonitored sender. |

## Frequently Asked Questions

**Q: Why are the vote counters signed integers rather than unsigned counts?**

Because an execution consumes a vote from every adapter in the quorum, including those that have not delivered yet. Those adapters go to minus one, recording that their eventual delivery is already accounted for. When it arrives, the increment brings them back to zero rather than to one, so it cannot contribute to a second execution.

With unsigned counters the protocol would either have to skip absent adapters, which lets a late delivery combine with a duplicate payload to execute twice, or track delivery separately at a higher storage cost.

**Q: What exactly does `recoveryIndex` change about an adapter's behaviour?**

Only whether it is decremented when it has not voted. The decrement loop skips any index at or above `recoveryIndex` whose count is not positive, so a recovery adapter never accumulates debt while idle.

A standby transport can sit unused across many messages and still have a usable vote the moment it is needed, whereas a primary adapter that has been offline for ten messages carries a debt of ten and would have to deliver eleven times before contributing again.

**Q: A message arrives, the threshold is met, but the handler reverts. What is the state afterwards, and who can fix it?**

The batch continues. The gateway records the failure rather than propagating it:

- `failedMessages[centrifugeId][messageHash]` is incremented, and a `FailMessage` event is emitted carrying up to 128 bytes of the revert data.
- Remaining messages in the same batch are still executed, so the failure is isolated to one message.
- Anyone may then call `retry` with the exact message bytes, which is authorised solely by that counter being positive.

Retry calls the processor directly without a gas cap, so a message that failed because the reserved gas was insufficient can succeed in a larger transaction. One that fails deterministically will keep failing, and its counter stays where it is because the call reverts before the decrement is committed.

**Q: How does a pool with no native token on the destination chain pay for its messages?**

Through `SubsidyManager`, which holds a `RefundEscrow` per pool. Anyone can fund a pool by sending value to `deposit(poolId)`, and authorised protocol contracts withdraw from it when a message needs paying for. In the asynchronous vault path, the request manager pulls the whole balance before dispatching and passes the escrow as the refund address, so the unused remainder returns immediately.

If the subsidy is insufficient and the caller set `unpaidMode`, the batch is recorded as underpaid with its gas limit rather than reverting, and any third party can settle it later with `repay`.

**Q: Why is the chain identifier packed into `PoolId` rather than stored in a registry?**

So that provenance can be checked from the message alone. The top 16 bits of the 64-bit `PoolId` name the chain the pool was created on, which lets `MessageProcessor` enforce that a `SetPoolAdapters` message came from the pool's own hub with a single comparison, before any state lookup. A registry would work but would need to be populated by an earlier cross-chain message, which is circular for exactly the configuration messages that most need the check.

**Q: The protocol sends over four transports at once. Under what circumstances is that still not enough, and what would a reviewer look at first?**

The guarantee is that `threshold` of the configured adapters must be compromised or must independently deliver a forged payload. That is weakest when the transports are not as independent as they appear, so the first thing to check is the actual configuration rather than the code.

- The quorum and threshold for the pool and destination in question, since a quorum of one skips the vote path entirely and a threshold equal to one out of two is barely stronger.
- How many configured adapters are genuinely distinct systems, as opposed to different products sharing validators, relayers, or an underlying attestation service.
- Where `recoveryIndex` sits, because adapters above it are standby transports and should not be counted toward everyday security.
- Whether the recovery adapter's authority is held by the same entity that controls the guardian, which would collapse two supposedly separate recovery paths into one.

The code enforces the arithmetic correctly. Whether the arithmetic means anything depends entirely on the independence of the transports someone chose.

## Gaps

The article reads the contracts at one commit; the points below are what that source leaves open, or what the article adds from general knowledge.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The article gives no `quorum`, `threshold` or `recoveryIndex` for any live pool or chain pair. | Its main conclusion, that a message is as safe as `threshold` independent transports, cannot be applied to a real pool without those values. | Read `adapters(centrifugeId, poolId)` and the `SetAdapters` events of a deployed `MultiAdapter`; the deployed addresses are in the `env/` folder of [centrifuge/protocol at commit a1aeae93](https://github.com/centrifuge/protocol/tree/a1aeae93c94e8a3dbe078f0fefbe9a1a340ffde1). |
| Whether the four transports share validators, relayers or an attestation service is raised in the FAQ but not checked. | Two transports that rely on the same parties count as one when the threshold is applied. | Compare the verifier sets described in the [Axelar](https://docs.axelar.dev/dev/general-message-passing/overview/), [Wormhole](https://wormhole.com/docs/build/contract-integrations/wormhole-relayers/), [LayerZero V2](https://docs.layerzero.network/v2) and [Chainlink CCIP](https://docs.chain.link/ccip) documentation. |
| The article does not name who holds `auth` on `RecoveryAdapter`, nor the owners and signing threshold of the Safe behind `onlySafe`. | Those parties can inject a message or wire an adapter, so they bound the trust model as much as the transports do. | Read `wards` on a deployed `RecoveryAdapter`, then the owners and threshold of two Safes: `opsSafe`, which `OpsGuardian.wire` checks, and `protocolSafe`, which controls `ProtocolGuardian`. The deployment script takes them as two separate inputs. |
| At commit a1aeae93, `MultiAdapter.setAdapters` bounds `threshold` from above only (`threshold_ <= quorum_`), and `Hub.setAdapters`, which a pool manager calls, passes the value on unchecked, so a threshold of zero is accepted. The article gives only the upper bound. | With a quorum of two or more and a threshold of zero, the comparison quoted in "Why the counters are signed" always holds: the first delivery by any one registered adapter executes the payload, and every later delivery of the same payload, by the same or another adapter, executes it again. The deployment script turns a zero threshold into the full quorum for the protocol-wide set only. This is a missing check, not a way around the trust model: a pool manager can already register an adapter address it controls for its own pool, so a zero threshold gives it nothing new. It matters when an honest manager passes 0 expecting the full quorum, as the deployment script assumes; that pool's holders are then exposed, because a cross-chain share transfer, for example, would be minted once per adapter delivery (`Spoke.executeTransferShares`). Under Cantina's competition scale a finding that needs admin access is capped at Low. | Read `setAdapters` in `src/core/messaging/MultiAdapter.sol` and `setAdapters` in `src/core/hub/Hub.sol` at [commit a1aeae93](https://github.com/centrifuge/protocol/tree/a1aeae93c94e8a3dbe078f0fefbe9a1a340ffde1), then check the `SetAdapters` events of a live `MultiAdapter` for a zero threshold.; Burra Security, [Centrifuge V3.1 Protocol Security Review](https://github.com/centrifuge/protocol/blob/a1aeae93c94e8a3dbe078f0fefbe9a1a340ffde1/docs/audits/2025-10-burraSec.pdf) (2025-12-10, accessed 2026-12-29), whose recommendation limits a pool manager to its own pool; [Cantina competition severity](https://docs.cantina.xyz/standards/severity/competition) (undated, accessed 2026-12-29). |
| The value of `maxBatchGasLimit` is not given for any chain. | It decides how many messages one batch can carry before `BatchTooExpensive` reverts. | Read `GasService.maxBatchGasLimit` and the `txLimits` passed to the `GasService` constructor in `script/FullDeployer.s.sol` at [commit a1aeae93](https://github.com/centrifuge/protocol/tree/a1aeae93c94e8a3dbe078f0fefbe9a1a340ffde1). |
| The per-message gas figures are those of the analyzed commit, regenerated by a benchmark script. | A deployed `GasService` may hold other figures, and an underestimate turns into failed messages that need a `retry`. | Compare the figures of a deployed `GasService` with the constructor of `GasService.sol` at the analyzed commit. |
| The analyzed commit carries no release tag and follows the `deploy-testnet-v3.2` tag. | Contracts deployed on mainnet may run a different version of the vote counter or the gateway. | Compare the verified source of a deployed `MultiAdapter` and `Gateway` with [centrifuge/protocol](https://github.com/centrifuge/protocol) at the analyzed commit. |
| The audit reports listed under References were not read for this article. | A finding on `MultiAdapter`, `Gateway` or the adapters may qualify the checklist in the annex. | Read the reports on the [security reviews page](https://docs.centrifuge.io/developer/security/audits) that cover the messaging layer. |
| The prerequisites recall the hub-and-spoke model, how the transports verify messages, the n-of-m rule, the 63/64 rule, transient storage and the ward pattern from general knowledge. | They frame how the reader reads the body, and the analyzed source does not state all of them. | Check them against [EIP-150](https://eips.ethereum.org/EIPS/eip-150), [EIP-1153](https://eips.ethereum.org/EIPS/eip-1153) and the transport documentation linked above. |

## References

### Transports

- [Axelar General Message Passing](https://docs.axelar.dev/dev/general-message-passing/overview/)
- [Chainlink CCIP documentation](https://docs.chain.link/ccip)
- [LayerZero V2 documentation](https://docs.layerzero.network/v2)
- [Wormhole Relayer documentation](https://wormhole.com/docs/build/contract-integrations/wormhole-relayers/)

### Specifications and prior art

- [EIP-150: Gas cost changes for IO-heavy operations](https://eips.ethereum.org/EIPS/eip-150)
- [EIP-1153: Transient storage opcodes](https://eips.ethereum.org/EIPS/eip-1153)
- [nomad-xyz/ExcessivelySafeCall](https://github.com/nomad-xyz/ExcessivelySafeCall)

### Protocol documentation

- [Centrifuge developer documentation](https://docs.centrifuge.io/)
- [Chain abstraction](https://docs.centrifuge.io/developer/protocol/features/chain-abstraction/)
- [Security reviews and audit reports](https://docs.centrifuge.io/developer/security/audits)

### Analyzed source

- [centrifuge/protocol](https://github.com/centrifuge/protocol) — analyzed at commit [`a1aeae93c94e8a3dbe078f0fefbe9a1a340ffde1`](https://github.com/centrifuge/protocol/tree/a1aeae93c94e8a3dbe078f0fefbe9a1a340ffde1) (no release tag on this commit; it follows the `deploy-testnet-v3.2` tag), 2026-08-18

### Related articles

- [Cross-Chain Bridge Hacks - Ten Incidents, Five Failure Classes]({{site.url_complet}}/2026/07/31/cross-chain-bridge-hacks/)
- [Cross-Chain Bridge Threat Model - Assets, Trust Boundaries, STRIDE and Threat Register]({{site.url_complet}}/2026/07/31/cross-chain-bridge-threat-model/)
- [How LayerZero V2 Works - Endpoint, DVNs, Executors, OFT and the Kelp DAO Lesson]({{site.url_complet}}/2026/11/16/layerzero-v2-architecture/)
- [Chainlink CCIP — from DONs to Cross-Chain Verifiers]({{site.url_complet}}/2026/11/16/chainlink-ccip-architecture/)
- [Transient Storage in Practice: Reentrancy Locks, Solidity's `transient` and Two Real Failures]({{site.url_complet}}/2026/11/04/transient-storage-solidity-reentrancy-locks/)
- [How Centrifuge Vaults Work — Asynchronous ERC-7540 Investment on a Hub-and-Spoke Protocol]({{site.url_complet}}/2026/08/18/centrifuge-vaults/)
