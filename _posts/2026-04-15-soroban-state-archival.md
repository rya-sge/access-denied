---
layout: post
title: Soroban State Archival — Storage Semantics and Security Implications
date: 2026-04-15
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: blockchain security
tags: blockchain soroban stellar smart-contracts security audit
description: "Soroban's three storage types, TTL expiry and Protocol 23 auto-restoration, and why an archived persistent entry is restored instead of reading as its default."
image: /assets/article/blockchain/stellar/stellar-state.png
isMath: false
isMermaid: true
---

Soroban, Stellar's smart contract platform, introduces a storage model that differs fundamentally from EVM-based chains. Rather than relying on persistent world-state, Soroban enforces a Time-To-Live (TTL) mechanism on every piece of contract data. Understanding how storage entries transition between live, archived, and deleted states is essential for both contract development and security auditing, particularly when reasoning about replay protection, nonce tracking, and boolean flag invariants.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills
> This article has been made during the LayerZero contest on code4rena: 
>
> - [code4rena.com/audits/2026-04-layerzero-stellar-endpoint](https://code4rena.com/audits/2026-04-layerzero-stellar-endpoint)
> - [github.com/code-423n4/2026-04-layerzero](https://github.com/code-423n4/2026-04-layerzero)

[TOC]

## What you need to know first

The article assumes the following Stellar and Rust mechanisms, which it uses without explaining them.

- **Ledgers as the clock.** Stellar groups transactions into ledgers numbered in sequence, and Soroban counts storage lifetimes in ledgers rather than in seconds. A TTL is therefore a number of future ledgers, compared with the sequence number of the current one.
- **Operations.** A Stellar transaction carries operations. Soroban adds three of them: `InvokeHostFunctionOp` calls a contract, `ExtendFootprintTTLOp` extends the TTL of entries, and `RestoreFootprintOp` brings archived entries back.
- **Footprint.** A Soroban transaction declares in advance, in its `SorobanTransactionData`, the ledger keys it will read and write. The restore list discussed in the Protocol 23 section travels in the same structure.
- **Simulation.** Before submission, a client sends the transaction to the `simulateTransaction` RPC method, which runs it against current state and returns the footprint, the resource fees and the result. The standard SDK flow builds the final transaction from that answer.
- **Anti-replay set.** A contract that executes signed messages or cross-chain packets records the hash of each processed one, so the same message cannot be executed a second time. The security section of this article is about where that record is stored.
- **`Option` and `unwrap_or` in Rust.** A storage read returns an optional value, which is empty when no entry exists for the key, and `unwrap_or` replaces an empty result with a value chosen by the caller. The "default value" of this article is that fallback.

## Storage Types in Soroban

Soroban provides three distinct storage tiers, each with different TTL behaviour and archival semantics:

| Storage Type | On TTL expiry | Restorable? | Typical use |
|---|---|---|---|
| `Temporary` | Permanently deleted | No | Price oracle snapshots, session tokens, nonces with bounded lifetime |
| `Persistent` | Archived | Yes | User balances, anti-replay sets, long-lived state |
| `Instance` | Archived (with contract) | Yes | Admin address, contract configuration |

All three are accessed via `env.storage().temporary()`, `env.storage().persistent()`, and `env.storage().instance()` respectively. Their interfaces are identical; they differ only in TTL behaviour and fees.

```rust
use soroban_sdk::{contracttype, Env};

#[contracttype]
pub enum DataKey {
    UsedHash,
    Balance(Address),
    Admin,
}

// Persistent — survives archival, can be restored
env.storage().persistent().set(&DataKey::Balance(user.clone()), &amount);

// Temporary — permanently deleted after TTL
env.storage().temporary().set(&DataKey::UsedHash, &true);

// Instance — shares TTL with the contract instance
env.storage().instance().set(&DataKey::Admin, &admin);
```

Each `Temporary` and `Persistent` entry has its own individual TTL and must be extended independently. `Instance` entries share a single TTL with the contract instance itself.

## TTL Mechanics

Every storage entry has a `liveUntilLedger` field. The TTL is the number of ledgers remaining until `current_ledger > liveUntilLedger`. Once that condition is true, a `Persistent` or `Instance` entry archives, and a `Temporary` entry is deleted permanently.

TTL extension is done explicitly via `extend_ttl`:

```rust
// Extend only if current TTL is below threshold, up to extend_to ledgers
env.storage().persistent().extend_ttl(&key, threshold, extend_to);
env.storage().instance().extend_ttl(threshold, extend_to);
```

The call is a no-op if the current TTL already exceeds the threshold, so it never shortens a TTL. External actors can also extend TTLs via the `ExtendFootprintTTLOp` operation without invoking the contract.

The maximum allowed TTL and the minimum TTL applied on creation or restoration are both network parameters; refer to the Stellar Lab resource limits table for current values. The minimum TTL on restoration for persistent entries is `current_ledger_number + 4095` ledgers.

## The Three States of a Persistent Entry

A `Persistent` entry transitions through three distinct states:

```
[never written]  ──write()──►  [Live]
                                  │
                           TTL expires
                                  │
                                  ▼
                             [Archived]
                                  │
                        RestoreFootprintOp /
                        InvokeHostFunction
                        auto-restoration
                                  │
                                  ▼
                              [Live]  (original value preserved)
```

| State | Cause | `get()` result |
|---|---|---|
| **Absent** | Key was never written | Returns `#[default]` value |
| **Live** | Written; TTL still valid | Returns stored value |
| **Archived** | Written; TTL expired | Auto-restored to original value (Protocol 23+), or tx fails if simulation bypassed |

The critical distinction is between **Absent** and **Archived**. Reading an absent key returns whatever default the contract defines. Reading an archived key does not: the entry is recovered first.

## Protocol 23: Automatic Restoration

Prior to Protocol 23, accessing an archived persistent entry caused the transaction to fail at the apply stage before any contract code executed. Developers had to manually submit a `RestoreFootprintOp` transaction first. Starting Protocol 23 ([CAP-0066](https://github.com/stellar/stellar-protocol/blob/master/core/cap-0066.md), Soroban In-Memory Read Resource), this process is largely automated.

When a transaction simulation (`simulateTransaction` RPC) detects that the transaction's access path includes an archived entry, it:

1. Adds the entry to the transaction's restore list
2. Returns a `restorePreamble` structure alongside the normal simulation result
3. Signals to the client that restoration is needed before submission

Crucially, the simulation **does not fail**: it returns results as if restoration were already complete, and includes a `restorePreamble` structure (restoration footprint + fee) in the response. Standard Stellar SDK tooling handles the two resulting paths:

**Path A — Auto-restoration within `InvokeHostFunction` (standard):**

```
simulateTransaction(tx)
  ├─ detects archived entry → adds it to restore list in SorobanTransactionData
  ├─ returns restorePreamble (fee info)
  └─ returns invocation result AS IF restored

client assembles InvokeHostFunction tx
  └─ SorobanTransactionData includes restore list from simulation

InvokeHostFunction executes on-chain
  ├─ archived entries in restore list are restored FIRST (original value)
  └─ host function runs normally
```

**Path B — Separate `RestoreFootprintOp` (fallback):**

```
simulateTransaction(tx) → returns restorePreamble

client submits RestoreFootprintOp (using restorePreamble footprint)
  └─ archived entry → Live (original value restored)

client retries original tx
  └─ contract runs normally
```

`RestoreFootprintOp` as a separate transaction is used when auto-restoration would make the `InvokeHostFunction` transaction too large for network limits, or when the developer wants to pay restoration fees independently from users. Starting Protocol 23, `RestoreFootprintOp` is largely superseded by Path A for typical usage.

The apply-stage failure behaviour still applies when a transaction is built manually without running simulation and the archived entry is not included in the restore list. In practice, any client using the standard simulation flow will not encounter this.

## Restoration Preserves Original Value

A restored entry returns to its original stored value; it is not reset to the type's `#[default]`. This is confirmed by the Stellar documentation:

> "Archived persistent entries can never be re-created. They must instead be restored."

This distinction has direct security implications.

## Security Implications: The Default-Value Fallacy

A common error in security analysis of Soroban contracts is the following reasoning:

> "If a `Persistent` entry has `#[default(false)]` and its TTL expires, reading it will return `false`, allowing an attacker to bypass any check that depends on the entry being `true`."

This reasoning is **incorrect**. The `#[default]` path is only reached for **absent** keys, which have never been written. An archived key keeps its original value, and restoration brings that value back.

Consider an anti-replay set implemented with persistent storage:

```rust
#[contracttype]
pub enum DataKey {
    UsedHash(BytesN<32>),
}

fn is_hash_used(env: &Env, hash: &BytesN<32>) -> bool {
    env.storage()
        .persistent()
        .get::<_, bool>(&DataKey::UsedHash(hash.clone()))
        .unwrap_or(false)   // false only for ABSENT keys (never written)
}

fn mark_hash_used(env: &Env, hash: &BytesN<32>) {
    env.storage()
        .persistent()
        .set(&DataKey::UsedHash(hash.clone()), &true);
}
```

After a hash is recorded as `true`:

- TTL expires → entry archives, and the value `true` stays in ledger state
- Attacker attempts to replay the same hash
- Simulation detects the archived entry → restoration restores `true`
- `used_hash()` returns `true` → replay is rejected

There is no viable path for the attacker to reach the `false` default. The only scenario where `false` is returned is when the hash was **never used**, which is the intended semantics.

## Temporary Storage: A Different Story

`Temporary` entries behave entirely differently. When their TTL expires, they are **permanently deleted from the ledger**. They cannot be restored. Reading a deleted `Temporary` entry returns the `#[default]` value immediately.

```rust
// This IS vulnerable to TTL expiry
env.storage().temporary().set(&nonce_key, &true);

// ... TTL expires after enough ledgers pass — entry is permanently deleted ...

// get() returns Option<bool>; unwrap_or(false) produces false for a deleted key
let used: bool = env.storage()
    .temporary()
    .get::<_, bool>(&nonce_key)
    .unwrap_or(false); // returns false — entry was deleted, not archived
// → replay succeeds: the nonce appears unused
```

For any security-critical boolean flag or anti-replay set, `Persistent` storage must be used. `Temporary` is appropriate only for data that can be safely recreated or that has a bounded validity window by design, such as a price oracle snapshot or a short-lived session authorization.

## Practical Audit Checklist

When auditing Soroban smart contracts for TTL-related vulnerabilities, apply the following checks:

**Storage type correctness:**
- [ ] Is anti-replay state stored as `Persistent`? If `Temporary`, it is permanently deleted on expiry: flag it as a finding.
- [ ] Are nonces or one-time-use flags stored in `Persistent`? If not, assess the risk of TTL-expiry reset.
- [ ] Is configuration or admin state stored in `Instance`? `Instance` entries archive with the contract, providing stronger guarantees than individual `Persistent` entries.

**TTL extension:**
- [ ] Does the contract extend TTL on every write to a `Persistent` entry? Missing TTL extension causes entries to archive after the initial minimum TTL.
- [ ] Is TTL extended on reads as well as writes, where entries are read without modification?
- [ ] Does the contract instance itself extend TTL? `Instance` and `Persistent` have separate TTL clocks.

**Default-value reasoning:**
- [ ] Does any security invariant depend on a `Persistent` entry returning its `#[default]` after TTL expiry? If so, the invariant is unsound, because archived entries are restored to their original value.
- [ ] Is the `#[default]` value safe to return for **absent** keys? Absent and archived are distinct states, but both trigger the default for `get()` when the key is absent.

**Protocol 23 awareness:**
- [ ] When an archived entry is accessed, the simulation transparently handles restoration. Security analysis should assume the entry is restored and the transaction proceeds, not that the transaction reverts.

## Conclusion

Soroban's state archival model differs from EVM storage semantics: a storage entry is absent, live or archived, and with the Protocol 23 auto-restoration mechanism persistent data is never lost or reset without notice.

- **Three states.** A live entry is accessible, an archived entry can be restored to its original value, and an absent entry was never written.
- **Only `Temporary` storage is deleted for good.** `Persistent` and `Instance` entries archive on TTL expiry and can be restored.
- **Expiry does not reset a `Persistent` entry.** The entry is restored to its original value before the contract executes, so it does not return a default value.
- **The `#[default]` value applies only to keys that were never written.**
- **Any finding that relies on the default-after-expiry assumption for persistent storage is invalid** under the current Stellar protocol.

The diagram summarises what a read returns after a TTL expiry, depending on the storage type, and what that means for an anti-replay check.

```mermaid
flowchart TD
    E["Entry TTL expires"] --> T["Temporary entry"]
    E --> P["Persistent or Instance entry"]
    T --> D["Deleted from the ledger for good"]
    D --> F["get() finds nothing, the fallback value is returned"]
    F --> R1["Replay succeeds: the nonce looks unused"]
    P --> A["Archived, value kept in ledger state"]
    A --> S["Restored first: in InvokeHostFunction (Protocol 23) or by RestoreFootprintOp"]
    S --> O["get() returns the original value"]
    O --> R2["Replay rejected"]
    N["Absent key, never written"] --> F2["Fallback value: the intended semantics"]
    classDef bad fill:#FDEEEE,stroke:#B54A4A,color:#000
    classDef good fill:#EAF6F0,stroke:#2E8B67,color:#000
    classDef neutral fill:#EEF5FF,stroke:#4A78B5,color:#000
    class T,D,F,R1 bad
    class P,A,S,O,R2 good
    class E,N,F2 neutral
```

Red boxes lead to a successful replay, green boxes to a rejected one; the blue absent-key branch is the only legitimate path to the fallback value.

![Mindmap of Soroban state archival covering the three storage types, Protocol 23 restoration, the security implications of TTL expiry and TTL extension]({{site.url_complet}}/assets/article/blockchain/stellar/stellar-state.png)

## Annex

### Key Terms

The table defines the Stellar and Soroban terms the article uses, from the platform basics to the archival mechanics.

| Term | Definition |
|------|------------|
| **Soroban** | Stellar's smart contract platform, whose contracts are written in Rust with the `soroban_sdk` crate. |
| **Ledger** | One closed block of Stellar transactions; Soroban measures storage lifetimes in ledger numbers. |
| **TTL (Time-To-Live)** | The number of ledgers remaining until an entry's `liveUntilLedger` is passed, after which the entry is archived or deleted. |
| **`liveUntilLedger`** | The field of a storage entry holding the last ledger in which the entry is live. |
| **`Temporary` storage** | The storage type whose entries are permanently deleted on TTL expiry and cannot be restored. |
| **`Persistent` storage** | The storage type whose entries archive on TTL expiry and can be restored with their original value; each entry has its own TTL. |
| **`Instance` storage** | The storage type tied to the contract instance, sharing one TTL with it and archived together with it. |
| **Live entry** | An entry that was written and whose TTL has not expired; `get()` returns its stored value. |
| **Archived entry** | A `Persistent` or `Instance` entry whose TTL expired; its value stays in ledger state and comes back on restoration. |
| **Absent key** | A key that was never written; reading it is the only case in which the contract's fallback value is returned for persistent storage. |
| **`extend_ttl`** | The SDK call that raises an entry's TTL to `extend_to` ledgers when the current TTL is below `threshold`, and never shortens it. |
| **`ExtendFootprintTTLOp`** | The operation that lets anyone extend the TTL of entries without invoking the contract. |
| **`RestoreFootprintOp`** | The operation that restores archived entries in a separate transaction; since Protocol 23 it is the fallback path. |
| **`simulateTransaction`** | The RPC method that runs a transaction against current state; it detects archived entries and returns a `restorePreamble`. |
| **`restorePreamble`** | The part of a simulation answer that lists the entries to restore and the restoration fee. |
| **Protocol 23 / CAP-0066** | The Stellar protocol version from which archived entries in the restore list are restored automatically inside `InvokeHostFunction`; CAP-0066 is the proposal the article cites for it. |
| **Default-value fallacy** | The incorrect reasoning that a `Persistent` entry returns its default value after TTL expiry. |

## Frequently Asked Questions

**Q: What happens to each of the three storage types when its TTL expires?**

A `Temporary` entry is permanently deleted and cannot be restored. A `Persistent` entry is archived and can be restored. An `Instance` entry is archived together with the contract instance, with which it shares a single TTL.

**Q: Why does reading an archived `Persistent` entry not return the default value?**

The fallback value is only reached for an absent key, one that was never written. An archived entry keeps its value in ledger state, and the entry is restored before the contract code runs, so the read returns the original value.

**Q: What did Protocol 23 change for archived entries?**

Before Protocol 23, a transaction that touched an archived persistent entry failed at the apply stage, before any contract code ran, and the client had to submit a `RestoreFootprintOp` first. From Protocol 23 on, simulation adds the archived entry to the restore list in `SorobanTransactionData`, and `InvokeHostFunction` restores it before the host function runs.

**Q: When is a separate `RestoreFootprintOp` still used?**

- When auto-restoration would make the `InvokeHostFunction` transaction too large for network limits.
- When the developer wants to pay restoration fees independently from users.

**Q: Can a transaction still fail on an archived entry after Protocol 23?**

Yes, when the transaction is built manually without running simulation and the archived entry is not in the restore list. Clients that use the standard simulation flow do not meet this case, which is why the article tells auditors to assume the entry is restored and the transaction proceeds.

**Q: Does `extend_ttl` ever shorten a TTL, and who can extend one?**

No. The call is a no-op when the current TTL already exceeds the threshold. Besides the contract itself, an external actor can extend TTLs with the `ExtendFootprintTTLOp` operation, without invoking the contract.

**Q: An audited contract keeps its anti-replay set in `Temporary` storage. Is that a finding?**

According to the article's checklist, yes. A used hash recorded in temporary storage is deleted when its TTL expires, the read then finds nothing and falls back to `false`, and the same message passes the check again. The same set in persistent storage archives instead, is restored with the value `true`, and the replay is rejected. `Temporary` fits only data that can be recreated or whose validity window is bounded by design.

## Gaps

The points below are stated in the article without a source, or left open by the sources it cites.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| The maximum TTL and the minimum TTL on creation are not given; the article points to "the Stellar Lab resource limits table" without a link. | An auditor estimating when an entry archives needs the current values. | The [Stellar Lab network limits](https://lab.stellar.org/network-limits) page (undated page, accessed 2026-12-29), which [Stellar Docs, State Archival](https://developers.stellar.org/docs/learn/fundamentals/contract-development/storage/state-archival) (undated page, accessed 2026-12-29) names as the place for current values. |
| The value `current_ledger_number + 4095` has no citation in the body. The Stellar documentation gives it, in its `RestoreFootprintOp` section, as the live-until ledger of a restored persistent entry, so the minimum TTL it implies is 4,095 ledgers; the sentence calls the ledger number itself a TTL. The documentation adds that the minimum is a network parameter subject to change. | The minimum restoration lifetime decides how soon a restored entry can archive again. | [Stellar Docs, State Archival](https://developers.stellar.org/docs/learn/fundamentals/contract-development/storage/state-archival) (undated page, accessed 2026-12-29), section RestoreFootprintOp, and the current value on the [Stellar Lab network limits](https://lab.stellar.org/network-limits) page (undated page, accessed 2026-12-29). |
| The `#[default]` and `#[default(false)]` annotations do not appear in the code samples, which use `get()` with `unwrap_or(false)`. A check of `soroban-sdk` 28.0.0 on 2026-12-29 found that storage `get()` returns an `Option` and that the SDK defines no `#[default]` attribute for storage reads; the annotation may belong to a storage macro of the audited LayerZero code, which could not be checked because the contest repository is not public. | The article's central claim is about this default, so the mechanism it names should be the one contracts use. | The `get` methods of [`soroban_sdk::storage`](https://docs.rs/soroban-sdk/latest/soroban_sdk/storage/) (undated page, accessed 2026-12-29), and the storage macros of the audited LayerZero Stellar endpoint. |
| The automatic restoration path (restore list in `SorobanTransactionData`, restoration before the host function, apply-stage failure without simulation) cites CAP-0066 without naming the section. | The security conclusion rests on this behaviour. | Read the automatic restoration part of [CAP-0066](https://github.com/stellar/stellar-protocol/blob/master/core/cap-0066.md) and the `restorePreamble` description in the Stellar RPC documentation. |
| The network limit above which auto-restoration no longer fits in one `InvokeHostFunction` transaction is not given. | It decides when a client falls back to `RestoreFootprintOp`. | Check the transaction size and footprint limits in the network settings, and the restoration section of [CAP-0066](https://github.com/stellar/stellar-protocol/blob/master/core/cap-0066.md). |
| The checklist says `Instance` storage gives "stronger guarantees than individual `Persistent` entries", without a source. The Stellar documentation supports a narrower reading: instance data shares the contract instance's TTL, so it is accessible whenever the instance is not archived, whereas a `Persistent` entry can be archived while the instance is live. It does not say the value guarantees differ once archived. | An auditor may accept configuration stored in `Instance` on that basis. | [Stellar Docs, State Archival](https://developers.stellar.org/docs/learn/fundamentals/contract-development/storage/state-archival) (undated page, accessed 2026-12-29), sections Instance and Persistent. |
| The quoted sentence "Archived persistent entries can never be re-created. They must instead be restored." says that an archived key cannot be overwritten; it does not state by itself that the original value comes back. | The section uses it as confirmation that restoration preserves the value. | Re-read the restoration paragraph of [Stellar Docs, State Archival](https://developers.stellar.org/docs/learn/fundamentals/contract-development/storage/state-archival) and quote the sentence about the restored value. |

## References

- [Stellar Docs — State Archival](https://developers.stellar.org/docs/learn/fundamentals/contract-development/storage/state-archival)
- [CAP-0066: Soroban In-Memory Read Resource](https://github.com/stellar/stellar-protocol/blob/master/core/cap-0066.md)
- [Stellar Docs — Storage How-To Guide](https://developers.stellar.org/docs/build/smart-contracts/getting-started/storing-data)
- [Claude Code](https://claude.com/product/claude-code)

### Related articles

- [Deploying a SEP-41 Fungible Token on Stellar with OpenZeppelin]({{site.url_complet}}/2026/07/09/stellar-fungible-token-openzeppelin-sep41/)
- [Three Vulnerabilities from the OpenZeppelin Stellar Contracts Audits]({{site.url_complet}}/2026/07/10/stellar-soroban-vulnerabilities-audit/)
- [How LayerZero V2 Works - Endpoint, DVNs, Executors, OFT and the Kelp DAO Lesson]({{site.url_complet}}/2026/11/16/layerzero-v2-architecture/)
