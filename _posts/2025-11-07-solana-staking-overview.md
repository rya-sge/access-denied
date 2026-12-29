---
layout: post
title: "Solana Staking - Overview"
date:   2025-11-09
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: blockchain solana security
tags: solana staking
description: How Solana staking works, from stake accounts and their stake and withdraw authorities to delegation, warm-up, cooldown and the stake program instructions.
image: /assets/article/blockchain/solana/2025-11-07-solana-staking-overview-mindmap.png
isMath: false
isMermaid: true
---

Staking in Solana is the process of locking SOL tokens in a stake account to participate in network consensus and earn rewards. 

Stakers delegate their SOL to a **validator’s vote account**, helping secure the network. 

Validators then earn rewards for producing blocks, which are shared with stakers.

Key concepts:

- **Stake Account:** A separate account that holds staked SOL. Only SOL in stake accounts can be delegated to validators.
- **Stake Authority:** The key that can manage the stake (delegate, split, merge, deactivate).
- **Withdraw Authority:** The key that can withdraw SOL from the stake account.
- **Lockup:** Optional restrictions preventing withdrawals until a certain epoch or date.
- **Delegation:** Assigning staked SOL to a validator’s vote account.
- **Epoch:** A fixed period in Solana (≈2–3 days) after which rewards are calculated and stake changes take effect.

[TOC]

## What you need to know first

The stake instructions below rely on a few parts of Solana's runtime that the article uses without explaining them.

- **Accounts and lamports**: on Solana, state lives in accounts, each holding a balance in lamports and owned by a program that alone can debit it or change its data. One SOL is one billion lamports. A stake account is such an account, owned by the Stake program; see [Solana Core Concept]({{site.url_complet}}/2024/09/19/solana-core-concept/).
- **Rent exemption**: an account must keep a minimum lamport balance, proportional to its data size, to stay on-chain. This reserve is why a stake account delegates its whole balance minus the rent-exempt amount.
- **Instruction accounts and their flags**: every instruction lists the accounts it reads or writes, each marked as writable, signer or neither. The `[WRITE]`, `[SIGNER]` and `[]` notation in the article follows this convention, and a `[SIGNER]` account must have signed the transaction.
- **Sysvars**: special read-only accounts through which programs read cluster state, such as the Rent sysvar, which gives the parameters for the rent-exempt minimum. `Initialize` takes the Rent sysvar as an input account.
- **Validators and vote accounts**: a validator takes part in consensus by submitting votes through its vote account, and stake is delegated to that vote account rather than to the validator's identity key. A validator that stops voting is called delinquent, which is what `DeactivateDelinquent` checks.
- **Seed-derived addresses**: an address can be derived from a base public key, a seed string and an owner program, and the base key's signature then authorizes actions for that address. `AuthorizeWithSeed` and `AuthorizeCheckedWithSeed` use this when the current authority is such a derived address.

## Key Stake Instructions in Solana

### A. Creating/Initializing a Stake Account

- **`Initialize` / `InitializeChecked`**
  - Sets up a new stake account with:
    - **Authorized keys** (stake authority and withdraw authority)
    - Optional **lockup**
  - `InitializeChecked` requires the withdraw authority to sign and no lockup is applied.
- **Accounts Involved:**
  - `[WRITE]` Uninitialized stake account
  - `[]` Rent sysvar
  - `[SIGNER]` Withdraw authority (for InitializeChecked)

**Effect:** Your stake account is ready to receive SOL for staking.

------

### B. Delegating Stake

- **`DelegateStake`**
  - Sends all SOL in a stake account to a **validator’s vote account**.
  - Starts **warm-up period**: the stake gradually becomes active over epochs.
  - You can **re-delegate**, but it will take effect after an epoch.
- **Accounts Involved:**
  - `[WRITE]` Stake account to be delegated
  - `[]` Validator vote account
  - `[SIGNER]` Stake authority

**Effect:** Your SOL begins earning rewards after warm-up.

------

### C. Managing Stake

- **`Authorize` / `AuthorizeChecked` / `AuthorizeWithSeed` / `AuthorizeCheckedWithSeed`**
  - Change the **stake or withdraw authority**.
  - Useful for delegating management to another key.
- **`SetLockup` / `SetLockupChecked`**
  - Apply or update withdrawal restrictions (epoch/date/custodian).

**Effect:** Control over who can manage or withdraw the stake, and enforce lockup rules.

------

### D. Adjusting Stake

- **`Split`**
  - Divide a stake account into two accounts.
  - Useful for managing smaller delegations or moving stake between validators.
- **`Merge`**
  - Combine two stake accounts with identical authorities and lockup.
  - Useful for consolidating multiple small stakes.
- **`Withdraw`**
  - Withdraw lamports (SOL) that are not staked: the balance above the delegated amount, or the stake once its cooldown after `Deactivate` is over.
  - Cannot withdraw staked SOL, including stake that is still in cooldown.
- **`Deactivate`**
  - Stop earning rewards and begin cooldown before withdrawal.
  - Stake must go through an **unbonding period** before becoming withdrawable.
- **`Redelegate`** (deprecated, never enabled)
  - Was designed to move activated stake from one validator to another, creating a new stake account for the redelegated SOL and scheduling the old stake for deactivation.
  - The stake program marks it deprecated since version 2.1.0 with the note "Redelegate will not be enabled". To change validator, use `Deactivate`, wait for the cooldown, then `DelegateStake` again.

------

### E. Special Stake Operations

- **`DeactivateDelinquent`**
  - Automatically deactivates stake delegated to a validator that has been **delinquent** for too long.
  - No signer required, which protects the network from inactive validators.
- **`GetMinimumDelegation`**
  - Returns the minimum amount of SOL required to delegate stake.

------

## Lifecycle of a Stake Account

Here’s a step-by-step example of how a stake account moves through states:

1. **Initialize** → stake account is created.
2. **DelegateStake** → stake starts warming up (activating).
3. **Fully activated** → stake earns rewards.
4. **Optional actions:**
   - **Split** → create new stake accounts.
   - **Merge** → consolidate stake accounts.
   - **Authorize** → update authority keys.
   - **SetLockup** → add withdrawal restrictions.
5. **Deactivate** → stake begins cooldown.
6. **Withdraw** → SOL is unlocked and can be moved elsewhere.

------

## Key Notes

- **Cooldown/activation:** SOL doesn’t instantly become active or withdrawable. Warm-up/cooldown periods are defined in epochs.
- **Delegation balance:** The entire stake account balance is delegated, minus any lamports reserved for rent exemption.
- **Authority separation:** You can have separate keys for staking, which manages delegation, and for withdrawal, which takes out SOL.

## Instruction

The table lists every instruction of the stake program covered above, with the accounts it takes and what to watch for.

| **Instruction**                                  | **Purpose**                                                  | **Key Accounts / Signers**                                   | **Notes**                                                    |
| ------------------------------------------------ | ------------------------------------------------------------ | ------------------------------------------------------------ | ------------------------------------------------------------ |
| **Initialize**                                   | Create a new stake account with authorities and optional lockup | `[WRITE]` Uninitialized stake account, `[]` Rent sysvar, `Authorized` keys | Stake ready to receive SOL                                   |
| **InitializeChecked**                            | Same as Initialize, but withdraw authority must sign; no lockup | `[WRITE]` Uninitialized stake account, `[]` Rent sysvar, `[SIGNER]` Withdraw authority | Safe version of Initialize                                   |
| **Authorize / AuthorizeChecked**                 | Change stake or withdraw authority                           | `[WRITE]` Stake account, `[SIGNER]` current authority, `[SIGNER]` new authority (checked) | Checked versions require new authority to sign               |
| **AuthorizeWithSeed / AuthorizeCheckedWithSeed** | Same as above but for derived keys                           | `[WRITE]` Stake account, `[SIGNER]` base authority           | Optional lockup authority if updating withdrawer             |
| **SetLockup / SetLockupChecked**                 | Apply or update withdrawal restrictions                      | `[WRITE]` Stake account, `[SIGNER]` lockup or withdraw authority | Checked requires new lockup authority to sign                |
| **DelegateStake**                                | Delegate stake to validator vote account                     | `[WRITE]` Stake account, `[]` Vote account, `[SIGNER]` Stake authority | Full balance is staked; warm-up period applies               |
| **Split**                                        | Split a stake account into two                               | `[WRITE]` Source stake, `[WRITE]` Uninitialized destination, `[SIGNER]` Stake authority | Destination receives split lamports                          |
| **Merge**                                        | Merge two stake accounts                                     | `[WRITE]` Destination, `[WRITE]` Source, `[SIGNER]` Stake authority | Requires same authorities & lockup; only compatible states can merge |
| **Withdraw**                                     | Withdraw unstaked lamports                                   | `[WRITE]` Stake account, `[WRITE]` Recipient, `[SIGNER]` Withdraw authority | Cannot withdraw staked lamports, including stake still in cooldown; lockup may apply |
| **Deactivate**                                   | Begin cooldown for stake                                     | `[WRITE]` Delegated stake account, `[SIGNER]` Stake authority | Stake stops earning rewards during cooldown                  |
| **Redelegate** (deprecated, never enabled)       | Move activated stake to another validator                    | `[WRITE]` Source stake, `[WRITE]` Destination stake, `[]` Vote account, `[SIGNER]` Stake authority | Deprecated since stake program 2.1.0 ("Redelegate will not be enabled") |
| **DeactivateDelinquent**                         | Deactivate stake from delinquent validator                   | `[WRITE]` Delegated stake, `[]` Delinquent vote, `[]` Reference vote | No signer required; protects network                         |
| **GetMinimumDelegation**                         | Return minimum delegation amount                             | None                                                         | Useful for programs or validation                            |

## Conclusion

Solana staking is driven by one program and one kind of account: a stake account holds the SOL, two keys control it, and its stake changes state only at epoch boundaries.

- **Two authorities.** The stake authority delegates, splits, merges and deactivates; the withdraw authority takes SOL out and must sign `InitializeChecked`. An optional lockup can block withdrawals until an epoch or a date.
- **Delegation.** `DelegateStake` delegates the whole balance, minus the rent-exempt reserve, to a validator's vote account, and the stake then warms up over epochs before it earns rewards.
- **Leaving.** `Deactivate` starts a cooldown. Staked SOL, including stake still in cooldown, cannot be withdrawn; `Withdraw` takes only the balance above the delegated amount or the stake whose cooldown is over.
- **Changing validator.** `Redelegate` is deprecated since stake program 2.1.0 and was never enabled, so moving stake means `Deactivate`, waiting for the cooldown, and `DelegateStake` again.
- **Adjusting and controlling.** `Split` and `Merge` divide and consolidate accounts (merging requires the same authorities and lockup), and the `Authorize` and `SetLockup` families change keys and restrictions. The `Checked` variants also require the new authority to sign.
- **Protection of the network.** Anyone can call `DeactivateDelinquent`, without a signature, on stake delegated to a validator that has stopped voting for too long.

The diagram summarises the life of a stake account: the instruction that moves it from one state to the next, and the key that must sign it.

```mermaid
flowchart TD
    U["Uninitialized stake account"] -- "Initialize: stake and withdraw authorities, optional lockup" --> I["Initialized"]
    I -- "DelegateStake, signed by the stake authority" --> W["Activating: warm-up over epochs"]
    W --> A["Active: earns rewards"]
    A -- "Deactivate (stake authority) or DeactivateDelinquent (no signer)" --> C["Deactivating: cooldown"]
    C --> F["Inactive"]
    F -- "Withdraw, signed by the withdraw authority, if the lockup allows" --> O["SOL moved out"]
    F -- "DelegateStake again: the way to change validator" --> W
    A -.- S["Split, Merge, Authorize, SetLockup"]
```

![Mindmap of Solana staking covering the stake account and its authorities, delegation and deactivation, managing and adjusting stake, the activation lifecycle and epoch notes]({{site.url_complet}}/assets/article/blockchain/solana/2025-11-07-solana-staking-overview-mindmap.png)

## Annex

### Key Terms

The table defines the runtime and staking terms the instructions rely on.

| Term | Definition |
|------|------------|
| **Lamport** | The smallest unit of SOL, used for account balances and for the amounts moved by `Split` and `Withdraw`. |
| **Rent exemption** | The minimum lamport balance an account must hold to stay on-chain; a stake account keeps it out of the delegated amount. |
| **Stake account** | An account owned by the Stake program that holds the SOL to be staked; only SOL in a stake account can be delegated. |
| **Stake authority** | The key that manages a stake account: delegating, splitting, merging and deactivating it. |
| **Withdraw authority** | The key that can withdraw SOL from a stake account and must sign `InitializeChecked`. |
| **Lockup** | An optional restriction that prevents withdrawals until a given epoch or date. |
| **Custodian** | The key named in a lockup that can update the lockup's restrictions. |
| **Vote account** | The validator's account that receives delegations and through which the validator votes. |
| **Delegation** | Assigning the SOL in a stake account to a validator's vote account with `DelegateStake`. |
| **Epoch** | A fixed period of about two to three days, at the end of which rewards are calculated and stake changes take effect. |
| **Warm-up** | The period after delegation during which stake becomes active gradually over epochs. |
| **Cooldown** | The period after `Deactivate` during which stake winds down before it can be withdrawn. |
| **Delinquent validator** | A validator that has stopped voting for too long, whose delegated stake anyone can deactivate with `DeactivateDelinquent`. |
| **Split and Merge** | `Split` divides a stake account into two, and `Merge` combines two stake accounts that have the same authorities and lockup. |
| **Minimum delegation** | The smallest amount of SOL that can be delegated, returned by `GetMinimumDelegation`. |

## Frequently Asked Questions

**Q: What is the difference between the stake authority and the withdraw authority?**

The stake authority manages the delegation: it signs `DelegateStake`, `Split`, `Merge` and `Deactivate`. The withdraw authority signs `Withdraw`, which moves lamports out of the account, and it must also sign `InitializeChecked`. Keeping them as separate keys lets one key manage delegation while the other, which can take the SOL out, stays apart.

**Q: Why is not all the SOL in a stake account delegated?**

An account must keep a minimum lamport balance, proportional to its data size, to stay on-chain. `DelegateStake` therefore delegates the entire balance minus the lamports reserved for rent exemption.

**Q: How do you move stake from one validator to another?**

The `Redelegate` instruction was designed for this, but the stake program marks it deprecated since version 2.1.0 with the note "Redelegate will not be enabled". The path is:

1. `Deactivate` the stake account, signed by the stake authority.
2. Wait for the cooldown to end.
3. `DelegateStake` to the new validator's vote account, after which the stake warms up again.

**Q: When can SOL be withdrawn from a stake account?**

`Withdraw` can always take the lamports above the delegated amount. The delegated stake can be withdrawn only after `Deactivate` and the end of its cooldown; stake still in cooldown counts as staked. The withdraw authority signs, and a lockup can still block the withdrawal until its epoch or date.

**Q: What does `DeactivateDelinquent` do, and why does it need no signer?**

It deactivates stake delegated to a validator that has been delinquent, meaning it has stopped voting for too long. It takes the delegated stake account, the delinquent vote account and a reference vote account, and no signer, so that anyone can call it; this protects the network from stake sitting with inactive validators.

**Q: What do the `Checked` variants of the instructions add?**

They require the key being set to sign as well:

- **`InitializeChecked`** requires the withdraw authority to sign, and applies no lockup.
- **`AuthorizeChecked`** and **`AuthorizeCheckedWithSeed`** require the new authority to sign.
- **`SetLockupChecked`** requires the new lockup authority to sign.

**Q: A user wants part of the SOL of an active stake account to go to a second validator. Which instructions does that take?**

`Split`, signed by the stake authority, moves part of the lamports into a new, uninitialized destination stake account. To point that part at the second validator, the path described above applies: `Deactivate` the new account, wait for the cooldown, then `DelegateStake` to the second validator's vote account.

## Gaps

The article is built from the stake program's instruction definitions, and several values and rules it mentions are left open.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The epoch length (about two to three days) is given without a source. | Warm-up, cooldown and reward timing are all counted in epochs. | Check the epoch length in Solana's documentation; the article cites no URL for it. |
| The rate at which stake activates and deactivates per epoch is not given. | The article says only that warm-up and cooldown last several epochs, so a reader cannot estimate when stake becomes active or withdrawable. | Read the activation and cooldown rules in the [stake program repository](https://github.com/solana-program/stake/blob/main/interface/src/instruction.rs) and the Solana staking documentation. |
| Which account states `Merge` accepts ("only compatible states can merge") is not listed. | A merge that fails on state is a common surprise for a staker. | Read the `Merge` documentation comment in [instruction.rs](https://github.com/solana-program/stake/blob/main/interface/src/instruction.rs). |
| The minimum delegation amount and the delinquency threshold of `DeactivateDelinquent` are not given. | Both are values a staker or a program would check before acting. | Call `GetMinimumDelegation` on a cluster, and read the `DeactivateDelinquent` comment in [instruction.rs](https://github.com/solana-program/stake/blob/main/interface/src/instruction.rs). |
| How rewards are calculated and shared between validator and stakers is not described. | The introduction says rewards are shared with stakers without saying how. | Read Solana's documentation on staking rewards and validator commission; the article cites no URL for it. |
| What the lockup custodian can do beyond updating the lockup is not stated. | The custodian's powers decide who can release locked SOL early. | Read the `Lockup` and `SetLockup` comments in [instruction.rs](https://github.com/solana-program/stake/blob/main/interface/src/instruction.rs). |
| The reference points to `instruction.rs` on the `main` branch. | The instruction set changes over time, as the `Redelegate` deprecation in 2.1.0 shows. | Pin the [instruction.rs](https://github.com/solana-program/stake/blob/main/interface/src/instruction.rs) link to a commit or release. |
| The prerequisites on accounts and lamports, rent exemption, account flags, sysvars, vote accounts and seed-derived addresses come from general knowledge. | They are not taken from the cited source. | Check them against the [Solana Core Concept]({{site.url_complet}}/2024/09/19/solana-core-concept/) article and Solana's documentation. |

## References

- [github.com/solana-program/stake - instruction.rs](https://github.com/solana-program/stake/blob/main/interface/src/instruction.rs)

### Related articles

- [Solana Core Concept]({{site.url_complet}}/2024/09/19/solana-core-concept/)
- [Ethereum Staking - How It Works]({{site.url_complet}}/2024/03/28/ethereum-staking/)
- [Ouroboros: How Cardano Reaches Consensus with Proof of Stake]({{site.url_complet}}/2026/07/16/ouroboros-proof-of-stake/)
