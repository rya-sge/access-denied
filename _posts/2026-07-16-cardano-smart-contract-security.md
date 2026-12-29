---
layout: post
title: "Smart Contract Security on Cardano: What the eUTXO Model Removes and What Remains"
date:   2026-07-16
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: blockchain
tags: cardano security eutxo smart-contracts plutus aiken validator audit
description: "Cardano smart-contract security: what the eUTXO model removes by design, what it only reduces (MEV), and the bugs left to developers, with defensive patterns."
image: /assets/article/blockchain/cardano/cardano-smart-contract-security.png
isMath: false
---

A deployed validator is immutable, or nearly so, and it usually guards value, which makes a single flaw a permanent, exploitable loss in an adversarial setting. Cardano's Extended UTXO (eUTXO) model helps by removing several of the worst attack classes structurally, but the remaining risks are the developer's responsibility and they are specific to the model. This article separates the two: what the platform protects against by design, the vulnerability classes that still require careful validator logic, the defensive patterns experienced teams rely on, and how to verify a contract before mainnet. It follows the Cardano [developer portal's security documentation](https://developers.cardano.org/) and its vulnerability catalog.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes a reader who knows smart contracts on an account-based chain such as Ethereum, and uses the following Cardano mechanisms without deriving them.

- **UTXO, datum and redeemer.** Value sits in unspent outputs that a transaction consumes whole. An output at a script address carries a datum, its state, and the spender supplies a redeemer, an argument that selects an action; [The Extended UTXO Model, and How It Differs from Bitcoin]({{site.url_complet}}/2026/07/16/eutxo-vs-bitcoin-utxo/) covers the model.
- **Validator and script context.** A validator is a pure function that sees the whole transaction (inputs, outputs, minted value, signatories, validity interval) and only accepts or rejects it. It runs once for each script input being spent.
- **Continuing output.** A protocol keeps state by spending its script UTXO and recreating one at the same address with an updated datum. Several of the vulnerabilities below are failures to check that recreated output.
- **Minting policy, policy ID and asset name.** A token is identified by the policy ID of the script that authorizes minting and burning, together with an asset name. One policy can cover many asset names.
- **Payment and staking credentials.** A Cardano address combines a payment part, which controls spending, and an optional staking part, which controls delegation and rewards. The staking-control and franken-address issues come from checking only the first.
- **Withdraw-zero pattern.** A protocol can attach a staking script and trigger it with a reward withdrawal of zero, so that one global check runs once per transaction instead of once per input. The missed-input and certificate-deregistration rows refer to this design.

## Two layers of security, and one that is not the contract's

Before the contract-level discussion, one boundary is worth drawing. Network-level threats such as 51%, long-range, and eclipse attacks target consensus, not a validator, and [Cardano's Ouroboros protocol]({{site.url_complet}}/2026/07/16/ouroboros-proof-of-stake/) defends against those. Everything below is application-level: the security of the validator logic a developer writes.

Within that scope, [the eUTXO model]({{site.url_complet}}/2026/07/16/eutxo-vs-bitcoin-utxo/) itself removes some attack classes, and the rest fall to the developer. The threat model splits cleanly along that line.

## What the eUTXO model removes by design

Three attack classes that dominate account-based smart-contract security do not exist on Cardano, and a fourth, MEV, is reduced. These guarantees come from the structure of the model rather than from careful coding.

- **Reentrancy is impossible.** The reentrancy attack, responsible for the 2016 DAO hack, relies on a contract calling another that calls back before the first finishes, exploiting state that has not yet been updated. In eUTXO a transaction is a complete, atomic unit; a validator runs once per input to decide whether that UTXO may be spent, and there is no notion of a contract calling another mid-execution. There is no intermediate state for a reentrant call to exploit.
- **Double-spending is prevented at the protocol level.** The ledger removes a UTXO the instant it is consumed, so any second attempt to spend the same output is structurally invalid. This is stronger than the account model's reliance on nonce tracking.
- **Determinism removes state-dependent MEV.** A Cardano transaction names its exact inputs and outputs; if those inputs still exist when it reaches the chain, it executes exactly as built, otherwise it fails with no effect. An attacker cannot change the result of a transaction by placing another one before it, which removes the classic form of Maximal Extractable Value (MEV) seen on chains whose outcomes depend on global state at execution time. Ordering power does not disappear, though: a block producer still chooses which of two transactions spending the same UTXO gets in first, and a DEX batcher that orders user orders can sandwich them ([Optim Finance - Transaction chaining background](https://optim-finance.gitbook.io/optim-finance/guides/transaction-chaining/background)).
- **Native assets share the ledger's security.** Tokens on Cardano are handled by the ledger, not by a per-token contract. The minting policy controls creation, but once tokens exist there is no token contract to exploit, unlike the ERC-20 surface where every token contract is its own target.

These are real guarantees, but they are not the whole story. The remaining classes are where audits find bugs.

## The vulnerabilities that remain

### Double satisfaction

Double satisfaction occurs when one output satisfies the conditions of several validators in the same transaction, so an attacker discharges two obligations by paying once.

```text
Script A (DEX pool):  valid if an output contains 100 USDx
Script B (lending):   valid if an output contains 100 USDx

Attacker's transaction:
  Inputs:  DEX pool UTXO (A), lending pool UTXO (B)
  Outputs: ONE output with 100 USDx
  Both A and B see that output and consider themselves satisfied.
```

![Component diagram of a double-satisfaction attack where one output satisfies two validators]({{site.url_complet}}/assets/article/blockchain/cardano/double-satisfaction-attack-concept.png)

The defense is to require *your specific* output rather than that *some* output meets the condition, typically by tagging the intended output with a unique state or beacon token and validating that the tagged output exists. It is the on-chain analogue of an insecure direct object reference: the fix is confirming that the resource you validate belongs to you.

### Datum hijacking and arbitrary datum

A continuing script UTXO carries its state in a datum. If the validator does not check the datum of its continuing output, an attacker can substitute a malicious one that changes a critical field such as ownership.

```text
Normal:  output datum {owner: Alice, amount: 80}   (Alice withdrew 20)
Attack:  output datum {owner: Attacker, amount: 100}   (owner changed)
```

The defense is datum-continuity validation: check that immutable fields such as ownership are unchanged, that mutable fields such as balances changed only per the allowed rules, and that the datum matches the expected schema. The related **arbitrary datum** issue is the mirror image at lock time: failing to constrain the datum when value is locked can produce a UTXO that can never be spent.

![Activity diagram of datum-continuity validation checking address, immutable fields, mutable transition rules, and value preservation]({{site.url_complet}}/assets/article/blockchain/cardano/datum-continuity-check-activity.png)

### Token forgery

A careless minting policy can let an attacker mint unauthorized tokens, whether through a missing authorization check, an NFT policy meant to run once that can run twice, or an unvalidated policy parameter. The correct **one-shot** pattern ties minting to consuming a specific UTXO, which can never exist again:

```text
Policy: minting allowed only if this specific UTXO is consumed as input
  Tx 1 (mint):    Inputs: [UTXO_Unique_123]   Mints: 1 MyNFT   (UTXO consumed)
  Tx 2 (re-mint): Inputs: [???]               Mints: 1 MyNFT   (fails, UTXO gone)
```

A closely related class is **other token name**: a policy that checks the minted quantity but not the exact asset name can be satisfied by minting a different name under the same policy ID. A policy should pin both the name and the amount.

### Missing UTXO authentication

Anyone can create a UTXO at a script address with any datum. A validator that trusts a UTXO's presence or contents without an authenticating token cannot distinguish a legitimate state UTXO from a fake one an attacker planted. The defense is the same beacon-token discipline: require a uniquely minted token in the UTXOs the protocol treats as authoritative.

### Time handling

Validators do not see a wall-clock timestamp; they see the transaction's validity interval, a slot range. Reasoning about the wrong bound enables time manipulation, for example enforcing a deadline against the lower bound when the upper is what matters, or leaving a bound open. The defense is to enforce deadlines through the validity range, which the ledger checks at the protocol level, and to normalize the interval so both bounds are reasoned about explicitly.

### Resource exhaustion

Validators run under execution-unit (ExUnits) budgets, and transactions are bounded by size and resource limits. An attacker can craft inputs that push a validator toward those limits, creating denial-of-service conditions or, worse, a UTXO that can no longer be spent. This family includes three classes:

- **unbounded value**: a UTXO carrying so many assets it cannot be spent;
- **unbounded datum**: state that grows past resource limits;
- **unbounded inputs**: logic requiring too many UTXOs at once.

The defense is to bound worst-case cost: parameterize scripts, cap iteration, and precompute expensive work off-chain.

### Others worth knowing

The table lists six further classes, each with its catalogue identifier and the mistake behind it.

| Vulnerability | Identifier | Essence |
|---|---|---|
| Insufficient staking control | `insufficient-staking-control` | Ignoring the staking part of an address enables reward redirection and franken-addresses. |
| Other redeemer | `other-redeemer` | Logic expecting a specific redeemer is bypassed by using a different one on the same script. |
| Missed input | `missed-input` | A redeemer index not bound to the spent input lets an unvalidated input slip past a global validator. |
| Certificate deregistration | `certificate-deregistration` | An unguarded staking-script certificate path lets anyone deregister the credential and halt a withdraw-zero protocol. |
| Locked value | `locked-value` | A validator with no satisfiable spending path locks funds permanently. |
| Signature domain separation | `signature-domain-separation` | Off-chain signatures without a domain separator or nonce can be replayed across protocols. |

## Defensive patterns

Experienced Cardano developers reach for the same handful of patterns:

- **State / beacon token**: require a uniquely minted NFT in every UTXO the protocol treats as authoritative. This prevents rogue UTXOs at a script address and is the standard cure for double satisfaction and missing authentication.
- **Value-preservation check**: verify explicitly that the total value in script outputs equals inputs minus authorized withdrawals plus authorized deposits. Never rely on implicit preservation.
- **Datum-continuity validation**: when a script UTXO is consumed and recreated, validate every field of the output datum against the transition rules, rather than assuming a present datum is correct.
- **Deadline enforcement**: use the transaction validity range for time conditions, since it is checked at the protocol level.
- **Minimal on-chain logic**: every line of on-chain code is attack surface. Keep validators small and focused, and move complex work off-chain, checking only the critical invariants on-chain.

## Verifying a contract before mainnet

Security is layered, from cheapest to strongest, and each layer catches what the previous cannot.

- **Unit tests** find the bugs you already thought of.
- **Property-based testing** generates thousands of random inputs against invariants such as "no transaction can extract more value than was deposited" or "only the owner can withdraw", surfacing edge cases you would not enumerate by hand.
- **Audits** by specialized firms, with line-by-line review, attack-surface analysis, and testnet penetration testing, are standard practice before mainnet for any contract holding real value.
- **Formal verification** proves a property holds for all inputs; Cardano's ledger specification is itself formalized in Agda, and the Haskell and Aiken toolchains are well-suited to these techniques.

## Conclusion

Cardano's eUTXO model removes some attack classes by its structure and leaves a model-specific set to the developer.

- **Removed by design.** Reentrancy cannot occur because no script can call another mid-execution, the ledger prevents double-spends, and native assets avoid a per-token contract surface. These guarantees come from the model, not from careful coding.
- **MEV is only reduced.** Determinism removes MEV based on execution-time state, but a block producer still chooses between two transactions spending the same UTXO, and a DEX batcher that orders user orders can sandwich them.
- **Left to the developer.** Double satisfaction, datum hijacking, token forgery, missing UTXO authentication, time-bound handling and resource exhaustion all reduce to one discipline: validate the whole transaction against explicit invariants, and never trust that a UTXO, datum or output is well-formed or authorized because it is present.
- **Defensive patterns** encode that discipline: beacon tokens, value preservation, datum continuity, deadline enforcement and minimal on-chain logic.
- **Layered verification** confirms it before deployment, from unit tests through property-based testing and audit to formal verification, each layer catching what the previous one cannot.

The diagram below lays out the remaining classes as a chain of checks a validator makes, each ending in the failure its omission causes.

![Chain of validator checks from a transaction spending a script UTXO: beacon-tagged output, authenticated UTXO, datum continuity, pinned minting, validity-range deadlines and bounded cost, each missing check leading to its attack]({{site.url_complet}}/assets/article/blockchain/cardano/cardano-security-conclusion-summary-activity.png)

The mindmap below collects the removed classes, the remaining ones, the patterns, and the verification layers.

![Mindmap summarizing Cardano contract security: attack classes removed by the eUTXO model, vulnerabilities that remain, defensive patterns, and verification layers]({{site.url_complet}}/assets/article/blockchain/cardano/cardano-smart-contract-security.png)

## Annex

### Key Terms

The table defines the model terms and the vulnerability names the article relies on.

| Term | Definition |
|------|------------|
| **eUTXO (Extended UTXO)** | Cardano's ledger model, in which a validator guards a UTXO and approves or rejects a whole transaction; its structure removes several attack classes by design. |
| **Validator** | the on-chain pure function that runs once per script input and returns approval or rejection for spending that UTXO. |
| **Reentrancy** | an attack where a contract calls back into another before the first call finishes, exploiting stale state; impossible on Cardano because a validator cannot call another script mid-execution. |
| **MEV (Maximal Extractable Value)** | value extracted by reordering, inserting, or censoring transactions; eUTXO's deterministic outcomes remove the state-dependent form, but transaction ordering by block producers and DEX batchers remains. |
| **Double satisfaction** | a flaw where one output satisfies several validators in one transaction, letting an attacker discharge multiple obligations with a single payment. |
| **Datum hijacking** | substituting a malicious datum on a continuing script output to change a critical field such as ownership, when the validator fails to check datum continuity. |
| **Beacon (state) token** | a uniquely minted NFT placed in the UTXOs a protocol treats as authoritative, used to prevent rogue UTXOs and to defeat double satisfaction and missing authentication. |
| **One-shot minting policy** | a policy that ties minting to consuming a specific UTXO, guaranteeing the mint can occur exactly once because that UTXO can never exist again. |
| **Validity interval** | the slot range during which a transaction is valid; validators reason about time through this interval rather than a wall-clock timestamp. |
| **ExUnits (execution units)** | the CPU and memory budget a validator may consume, bounded per transaction; exceeding it is the basis of resource-exhaustion attacks. |

## Frequently Asked Questions

**Q: Which attack classes does the eUTXO model remove, and why are they gone rather than merely mitigated?**

Three are gone: reentrancy, double-spending, and the per-token-contract attack surface, because the model's design leaves no place for them to occur. A fourth, MEV, is reduced but not removed. Each case in turn:

- **Reentrancy.** A transaction is atomic and a validator runs once per input with no ability to call another contract mid-execution, so there is no intermediate state a reentrant call could exploit.
- **Double-spending.** The ledger deletes a spent UTXO immediately, so a second spend of it is invalid by construction.
- **MEV.** Outcomes are deterministic because a transaction names its exact inputs, so a block producer cannot change what a transaction does by reordering it. It can still decide which of two transactions spending the same UTXO goes first, and a DEX batcher that orders user orders can still sandwich them, so this class is reduced rather than removed.
- **Token contracts.** Native assets are ledger entries rather than contracts, so there is no token contract to attack.

None of these depend on the developer writing careful code.

**Q: What is double satisfaction, and what is the standard defense?**

Double satisfaction is a flaw in which a single output in a transaction satisfies the spending conditions of two or more validators at once, letting an attacker fulfill several obligations while paying only once. It arises when each validator checks that *some* output meets its condition rather than that *its own* output does.

The standard defense is the beacon-token pattern: tag the specific output your protocol expects with a uniquely minted token and validate that this tagged output is present, so another validator's requirement cannot be satisfied by the same output.

**Q: Why must a minting policy check the asset name and not only the minted quantity?**

Because a policy ID can cover many asset names. A policy that only verifies the quantity minted can be satisfied by an attacker minting a different name under the same policy ID, the "other token name" class. If downstream logic assumes only the intended name exists under that policy, the attacker's tokens can be passed off as legitimate. A correct policy pins both the exact name and the amount, so nothing else can be minted under it.

**Q: How does a developer defend against resource-exhaustion attacks specific to eUTXO?**

By bounding worst-case cost, since validators run under execution-unit budgets and transactions under size limits. The concrete measures are:

- parameterize scripts so their work does not scale with attacker-controlled data;
- cap any iteration over inputs or list elements;
- precompute expensive work off-chain so the validator only checks a result.

This defends against the unbounded-value, unbounded-datum, and unbounded-inputs classes, where an attacker inflates a UTXO's assets, a datum's size, or the number of required inputs until the transaction cannot be built or the UTXO can no longer be spent.

**Q: A team relies on the eUTXO model's guarantees and writes thorough unit tests. Why is that still not enough security assurance for a contract holding real value?**

Because the model's guarantees and unit tests cover different, incomplete parts of the risk. The eUTXO model removes reentrancy and double-spends and reduces MEV, but it does nothing about double satisfaction, datum hijacking, token forgery, or missing authentication, which are the bugs the model leaves to the developer.

Unit tests, in turn, only confirm the behaviors the author thought to test; most eUTXO vulnerabilities are omissions, a check that was never written.

Closing that gap needs property-based testing to probe invariants against random inputs, and a professional audit to look for the constraints that should exist and do not. Formal verification adds proof over all inputs for the most critical properties.

Assurance for real value comes from these layers together, not from the model plus unit tests alone.

## Gaps

The points below are not settled by the article's cited sources, and are worth checking before using it as an audit reference.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The article follows the developer portal's security documentation and vulnerability catalogue, but links only the [portal's home page](https://developers.cardano.org/). | A reader cannot find the catalogue entries behind each class. | Locate the security and vulnerability pages on the portal and link them from the introduction. |
| The identifiers in the "Others worth knowing" table (`insufficient-staking-control`, `missed-input` and the rest) are not attributed to a named catalogue. | Without the catalogue, a reader cannot read each class's full description or example. | Match each identifier against the portal's catalogue and against [MLabs, Common Plutus Security Vulnerabilities](https://www.mlabs.city/blog/common-plutus-security-vulnerabilities). |
| The MLabs, Invariant0 and Mesh references are listed but not cited at any claim in the body. | It is unclear which statements each source supports. | Read [the MLabs post](https://www.mlabs.city/blog/common-plutus-security-vulnerabilities) and the [Invariant0 analyses](https://medium.com/@invariant0), and cite them where they apply. |
| Background claims carry no source: reentrancy as the cause of the 2016 DAO hack, and the protocol's double-spend protection being "stronger than the account model's reliance on nonce tracking". | Both are stated as fact; the second is a comparison the article does not argue. | Find a primary post-mortem for the DAO incident, and either support the comparison or soften it. |
| The MEV caveat (block-producer choice and batcher sandwiching) rests on one source, [Optim Finance, Transaction chaining background](https://optim-finance.gitbook.io/optim-finance/guides/transaction-chaining/background). | The size of the residual MEV risk on Cardano is not quantified. | Look for a measurement or incident report on DEX batcher ordering. |
| The formal-verification bullet names Agda for the ledger specification but no tool for the Haskell or Aiken toolchains, and the "thousands of random inputs" figure has no source. | A reader cannot act on "well-suited to these techniques" without a named tool, and the sample count depends on the tool. | Name the verification tool and the property-test runner meant, with their documentation. |
| The conclusion mindmap (also the cover image) has a node "Determinism kills MEV / front-running", which contradicts the body: the article itself says MEV is reduced, not removed, because a block producer still chooses between two transactions spending the same UTXO and a DEX batcher can sandwich the orders it sequences. | A reader who sees only the cover image takes away the opposite of the article's conclusion. | The section "What the eUTXO model removes by design" and the FAQ of this article, and the Optim Finance page cited in the row above; the mindmap node should read "Determinism reduces MEV (ordering remains)". |

## References

- [Cardano developer portal](https://developers.cardano.org/)
- [Optim Finance - Transaction chaining background](https://optim-finance.gitbook.io/optim-finance/guides/transaction-chaining/background)
- [Common Plutus Security Vulnerabilities (MLabs)](https://www.mlabs.city/blog/common-plutus-security-vulnerabilities)
- [Invariant0 security analysis](https://medium.com/@invariant0)
- [Mesh (code examples)](https://github.com/MeshJS/mesh)

### Related articles

- [The Extended UTXO Model, and How It Differs from Bitcoin]({{site.url_complet}}/2026/07/16/eutxo-vs-bitcoin-utxo/)
- [Writing Cardano Smart Contracts with Aiken]({{site.url_complet}}/2026/07/16/aiken-smart-contracts-cardano/)
- [A Categorized Guide to Cardano Improvement Proposals]({{site.url_complet}}/2026/07/16/cardano-cip-categories/)
- [Cardano Smart Contracts in Twelve Cards — The Definitions to Memorise]({{site.url_complet}}/2026/09/22/cardano-smart-contracts-flashcards/)
- [Aptos Move Security Checklist]({{site.url_complet}}/2025/10/21/aptos-move-security-checklist/)
- [CIP-113 Programmable Tokens on Cardano]({{site.url_complet}}/2026/08/26/cip-113-programmable-tokens-cardano/)

### Tooling used

- [Claude Code](https://claude.com/product/claude-code)
