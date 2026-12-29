---
layout: post
title: Insuring Composable DeFi - First-Loss Capital Along the Attack Graph
date:   2026-07-02
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: blockchain defi security
tags: defi insurance first-loss-capital composability bridge oracle risk-management bad-debt
description: "Insuring composable DeFi by placing first-loss capital along the attack graph, on bridges, oracles and signers, instead of only at each protocol endpoint."
image: /assets/article/blockchain/defi/composable-insurance/2026-07-02-defi-composable-first-loss-capital-mindmap.png
isMath: true
---

Several of the largest DeFi incidents of the last few months share a pattern: the attack did not exploit a single protocol in isolation, it chained several protocols together and turned composability against them. The reflexive response has been to add more insurance at the protocol or asset level. This article is based on a [conference talk on the subject](https://www.youtube.com/watch?v=BgNGjJgTw2E) and follows its argument that the more useful question is *where* in a composable system the insurance should sit. Placing first-loss capital along the path an attacker takes, rather than only at the endpoint where the loss lands, turns out to be far more capital efficient.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes familiarity with lending protocols and uses the following mechanisms without deriving them.

- **Bridge attestations.** A bridge moves a token between chains by locking or burning it on the origin chain and, once a verifier or signer set attests that the origin-chain event happened, minting a representation or releasing locked tokens on the destination. A forged attestation therefore mints or releases tokens with nothing behind them.
- **Liquid staking tokens.** A token such as Rocket Pool's rETH, or a liquid restaking token such as Kelp DAO's rsETH, stands for staked ETH plus its accrued rewards and is accepted as collateral by lending markets. The article's worked example is a bridged staking token.
- **Collateral listing in lending markets.** A lending protocol accepts only the assets it has listed as collateral, each with its own borrowing limit; a borrower deposits listed collateral and borrows other assets against it.
- **Bad debt.** Debt left in a lending protocol when the collateral behind a loan is worth less than the loan and liquidation cannot recover the gap. Depositors, a reserve or an insurance pool end up absorbing it.
- **First-loss capital and tranching.** Capital split into a junior tranche that absorbs losses first and a senior tranche touched only once the junior one is exhausted. Stakers in the junior tranche earn a return for carrying that risk.
- **Credit default swap (CDS).** A contract in which the buyer pays a premium and the seller pays out if a named credit event occurs. The article uses it as an analogy for coverage attached to one attack path; the [CDS overview]({{site.url_complet}}/2025/05/30/credit-default-swap-overview/) covers the instrument.

## Composability and Its Weaponization

Composability is one of the defining properties of DeFi. Positions that would require expensive legal contracts and bilateral agreements in traditional finance can be assembled permissionlessly on-chain: a token minted on one venue can be bridged to another, posted as collateral in a lending market, and borrowed against, all in a single transaction. This is where DeFi gets its capital efficiency.

The same property is also an attack surface. Many of the incidents of the last six months did not break a single contract; they strung several honest-looking components together so that a fault in one propagated, unchecked, into another. Because each hop looks locally valid, the composite failure is invisible to any one protocol's risk model. The result is bad debt that no single team believes is theirs to underwrite.

## Anatomy of a Composable Attack

The largest incident of the period serves as a worked example. The asset involved was a staking token (rETH) that had been moved across a bridge from another chain. The mechanics matter, so it is worth walking through them step by step.

When a token crosses a bridge, the bridge effectively *vouches* for the collateral on the origin chain: its message asserts that the backing exists and is real. An attacker found a way to forge the messages the bridge relied on, causing the bridge to sign an attestation it should never have signed. From that forged attestation, the attacker minted an amount of unbacked asset, a fake supply with no real collateral behind it.

The composability then did the rest. Lending vaults had already whitelisted this asset as acceptable collateral. So the attacker deposited the unbacked token and immediately borrowed real assets against it. The lending protocol handed out genuine value in exchange for collateral that did not exist, and that gap is exactly where the bad debt came from.

![Steps from a forged bridge message to an unbacked mint, its deposit as whitelisted collateral, the borrowing of real assets and bad debt at the lending protocol]({{site.url_complet}}/assets/article/blockchain/defi/composable-insurance/composable-attack-workflow.png)

The important observation is that the loss materialised at the lending protocol, but the *cause* was upstream, at the bridge and the minting signer. The endpoint is where the money left; it is not where the fault was introduced.

## The Limits of Endpoint Insurance

The first instinct after such an incident is to add coverage at the protocol or asset level: asset issuers should provide insurance, or protocols should provide insurance. Over the last few months the prevailing sentiment has been pessimistic, that arranging this is very hard. Part of the reason is that endpoint insurance ignores the cause of the attack and ends up covering too many things at once.

Concretely, the industry response has been to add junior pools and first-loss capital: mechanisms such as Aave Umbrella and similar staking-backed backstops, mostly funded from protocol revenue or from users who stake capital into the first-loss tranche. A first-loss pool absorbs the initial losses before senior depositors are touched, which is a sound idea in isolation.

The problem is *placement*. These pools sit at the destination, the final state in the graph where coverage is paid out. But an attack traverses many components before it gets there: it goes through a bridge, the bridge attests to backing, new collateral is created, and only then does the loss land at the endpoint. Insuring only the endpoint means every asset is effectively backstopped by a single pool against every possible cyber incident, which is both expensive and badly targeted.

This placement problem produces a tragedy of the commons. A bridge or an oracle is a shared dependency of many protocols, yet no individual protocol wants to fund coverage for a component it does not own. Everyone protects their own endpoint of the graph, and the shared factors, the parts that caused the incident, go uninsured.

## Reframing First-Loss Capital as a Flow Problem

The proposed reframing is to stop thinking of first-loss capital as a static buffer at each endpoint and start thinking of it as coverage placed along the *attack graph*. In this graph, the nodes are not only protocols and assets but also the shared *factors* they depend on: bridges, oracles, minting signers, LP vaults, meta-vaults, and so on. An attack is a path through this graph.

![Graph in which shared factors such as a bridge, a minting signer and an oracle feed several lending protocols and vaults, so one factor failure reaches many endpoints]({{site.url_complet}}/assets/article/blockchain/defi/composable-insurance/attack-graph-coverage-concept.png)

Viewed this way, exposure has two different decompositions. One is by asset and protocol: which endpoint holds the position. The other is by factor: which particular signer, bridge, or oracle caused a given issue. If you insure by the first decomposition, you appear to need coverage for every asset against every possible attack at the same time, which is why endpoint insurance looks so expensive. If you insure by the second, you notice that only certain paths through the graph correspond to incidents that were ever reported.

In an ideal arrangement, a shared factor such as a bridge would be insured by each protocol that uses it, in proportion to that usage. If roughly 40% of a bridge's volume flows to Aave, 30% to Morpho, and the remainder to Spark, each would contribute to the bridge's coverage in that proportion. That is the opposite of the current state, where the shared dependency is nobody's responsibility.

## Loss Attribution and Capital Efficiency

To make this concrete, consider why one smaller, well-placed pool can provide the same protection as several larger ones. Suppose four protocols each post $50M$ of their own revenue or users' capital as first-loss capital, for $200M$ in total. Now suppose a particular factor failure, say a faulty oracle, can only ever affect two of those four protocols, because the other two have larger buffers and larger supply caps and are essentially never touched by that specific route.

If the maximum loss along that route is $100M$, the four-endpoint arrangement is holding $200M$ of capital against a $100M$ exposure. On that route it is over-collateralised by a factor of two, which is capital that could have been doing something else.

Placing the capital by route instead of by endpoint recovers that inefficiency. If the worst-case insured loss is $200M$, spreading the same first-loss budget across the right vaults might cover most of it with $120M$; targeting the responsible factors directly can lower the requirement further; and a mix of some protocol-level and some factor-level coverage can be lower still. The point is not the exact figures but the direction: matching coverage to where risk flows removes the systematic over-provisioning that endpoint-only insurance forces.

The mechanism for choosing *which* parts of the graph should carry coverage is a loss-attribution rule. Think of an attack as a flow of value through the graph, and attribute the resulting loss to each factor according to how much of that flow passed through it and how much of the damage it caused. Writing $L$ for the total loss of an incident and $f_i$ for the fraction of the attack flow that traversed factor $i$, a first-order attribution assigns

$$
\begin{aligned}
L_i = f_i \cdot L, \qquad \sum_i f_i = 1
\end{aligned}
$$

so that each factor's share of the loss reflects its share of the malicious flow. These attributed losses become the scores that say how much insurable coverage each factor needs. Coverage is then concentrated on the most likely failure paths first, rather than smeared across every path equally.

This turns provisioning into an optimisation problem. Let $B$ be the total insurance budget to allocate and $b_i \ge 0$ the amount placed on factor or protocol $i$. The goal is to choose the $b_i$ that maximise the coverage of realistic loss paths subject to the budget:

$$
\begin{aligned}
\max_{\,b \,\ge\, 0}\ \ \text{covered loss}(b) \quad \text{subject to} \quad \sum_i b_i \le B
\end{aligned}
$$

In the worked example this pushes more of the budget onto the bridge, a little onto the oracle, and a defined amount onto the minting signer, because that is where the attributed losses concentrate. The current tragedy-of-the-commons equilibrium, where each protocol funds only its own endpoint, is precisely the arrangement this optimisation improves on.

## Shared Coverage and Custom Credit Default Swaps

There is a useful financial reading of each attack path. A path through the graph, together with the coverage attached to it, behaves like a bespoke credit-default-swap-style instrument: it pays out when a specific composite failure occurs along that specific route. Because the route and its trigger are explicit, such an object is easier to price than a blanket policy that must stand behind every asset against every incident.

This also changes the incentives. Under the current model each protocol keeps its own pool and shares nothing, which is individually rational and collectively wasteful. Under a shared-coverage model, protocols that depend on the same bridge or oracle co-fund its coverage in proportion to their usage, and the aggregate outcome is better for all of them because the shared factor is no longer an uninsured single point of failure.

## Formal Coverage Guarantees

The final consequence is the most forward-looking. Once coverage is defined over paths in the graph, it becomes possible to ask which set of protocols is the safest to compose. By reasoning about how coverage moves across the graph, one can state a guarantee of the form: as long as a position stays within a given set of protocols and uses less than a certain amount of borrowed asset, it is always fully covered. Because the guarantee is a statement about the graph and its coverage, it can in principle be verified formally and checked live, rather than asserted after the fact.

The takeaway is deliberately narrow. The recommendation is to insure where risk moves through these systems, following it along bridges, oracles, and signers, rather than keeping static capital waiting at every endpoint for every conceivable attack.

## Conclusion

The composable incidents of 2026 exposed a mismatch between where losses land and where they are caused. Endpoint insurance, junior pools and first-loss tranches sitting at each protocol, backstops the destination while leaving the shared factors that failed uninsured, which is both costly and poorly targeted.

Reframing first-loss capital as coverage placed along the attack graph, attributing losses to factors in proportion to the malicious flow through them and allocating a fixed budget by optimisation, matches capital to risk and removes the over-provisioning that endpoint-only coverage forces. The same framing yields per-path instruments that are easier to price and, ultimately, formal guarantees about which compositions are safe.

The diagram summarises the two placements of first-loss capital and what each one leads to.

![Flow from a composable incident to two insurance placements: endpoint insurance, which leaves shared factors uninsured and is costly, and attack-graph coverage, which attributes losses by flow, allocates a fixed budget and leads to priceable per-path instruments and formal guarantees]({{site.url_complet}}/assets/article/blockchain/defi/composable-insurance/composable-insurance-conclusion.png)

The mindmap below summarises the argument.

![Mindmap of first-loss capital along the DeFi attack graph covering the problem, the rETH attack anatomy, endpoint insurance, the flow reframing, capital efficiency and guarantees]({{site.url_complet}}/assets/article/blockchain/defi/composable-insurance/2026-07-02-defi-composable-first-loss-capital-mindmap.png)

## Annex

### Key Terms

The table defines the terms the article uses, from the DeFi mechanisms to the coverage model.

| Term | Definition |
|---|---|
| **Composability** | The ability to plug protocols into one another permissionlessly, so that a bridged token can be posted as collateral and borrowed against in one transaction. |
| **Bridge attestation** | A bridge's assertion that backing exists on the origin chain; the destination chain mints or releases tokens against it. |
| **Unbacked asset** | Token supply minted from a forged attestation, with no real collateral behind it. |
| **Minting signer** | The key or signer set whose signature authorises a mint; one of the shared factors an attack can pass through. |
| **Bad debt** | The gap between the real value a lending protocol paid out and the value of the collateral it holds, left once liquidation cannot close it. |
| **First-loss capital** | Capital that absorbs an incident's initial losses before senior depositors are touched. |
| **Junior pool** | A staking-backed first-loss tranche funded from protocol revenue or users' stakes, such as Aave Umbrella. |
| **Endpoint insurance** | First-loss capital placed at the destination protocol, where losses are paid out, rather than where they are caused. |
| **Shared factor** | A component many protocols depend on, such as a bridge, an oracle or a minting signer; a node of the attack graph. |
| **Attack graph** | Graph whose nodes are protocols, assets and shared factors, in which an attack is a path. |
| **Tragedy of the commons** | The equilibrium in which each protocol insures only its own endpoint and no one funds coverage for the shared factors. |
| **Loss attribution** | Assigning each factor a share $L_i = f_i \cdot L$ of an incident's loss, in proportion to the fraction of the attack flow that passed through it. |
| **Coverage guarantee** | A statement that any position staying within a given set of protocols and borrowing below a given amount is fully covered, checkable over the graph. |

## Frequently Asked Questions

**Q: What does "composability" mean in DeFi, and why is it described as an attack surface?**

Composability is the ability to assemble on-chain positions permissionlessly by plugging protocols into one another: a bridged token can be posted as collateral in a lending market and borrowed against in one transaction. It gives DeFi its capital efficiency because arrangements that would need legal contracts off-chain can be built directly on-chain.

It is an attack surface because each hop looks locally valid while a fault in one component can propagate unchecked into the next, producing a composite failure that no single protocol's risk model sees.

**Q: In the rETH bridge example, where did the bad debt come from?**

The attacker forged the cross-chain message that the bridge relied on, so the bridge attested that collateral existed on the origin chain when it did not. From that forged attestation the attacker minted an unbacked amount of the asset, deposited it as collateral in lending vaults that had already whitelisted it, and borrowed real assets against it. The bad debt is the gap between the real value the lending protocol paid out and the unbacked collateral it received in return.

**Q: What is "endpoint insurance" and what is its main weakness?**

Endpoint insurance places first-loss capital at the destination, junior pools and staking-backed backstops such as Aave Umbrella sitting at each protocol, so that these tranches absorb losses before senior depositors are affected. Its weakness is placement, not concept.

An attack traverses a bridge, an attestation, and newly created collateral before the loss ever lands, so insuring only the endpoint covers every asset against every incident with a single pool, which is expensive and badly targeted, and it leaves shared factors uninsured.

**Q: Why does insuring shared factors lead to a "tragedy of the commons" when it is not addressed?**

A bridge or oracle is a shared dependency of many protocols, but no individual protocol owns it, so none wants to fund coverage for it. Each team rationally protects only its own endpoint of the graph, and the shared factor, the component most likely to cause a cross-protocol incident, ends up with no coverage at all. The proposed fix is to have each protocol co-fund a shared factor's coverage in proportion to its usage of that factor.

**Q: How does loss attribution by flow make insurance more capital efficient, and how is it computed?**

Instead of buffering every endpoint against every attack, the model attributes each incident's loss to the factors along the path the attack took. Writing $L$ for the total loss and $f_i$ for the fraction of the attack flow through factor $i$, the attributed loss is $L_i = f_i \cdot L$ with $\sum_i f_i = 1$. These attributed losses score how much coverage each factor needs, so a fixed budget can be concentrated on the most likely failure paths first.

The efficiency gain is concrete: four endpoints holding $200M$ against a route whose maximum loss is $100M$ are over-collateralised twofold, whereas placing capital by route can cover the same $100M$ worst case with about half of it, freeing the rest for other uses.

**Q: What is meant by "formal coverage guarantees," and how does the credit-default-swap analogy relate to them?**

Each path through the graph, together with its attached coverage, behaves like a bespoke credit-default-swap-style instrument: it pays out on a specific composite failure along a specific route, which makes it easier to price than a blanket policy standing behind everything.

Once coverage is defined over paths this way, one can reason about how it moves across the graph and state a guarantee such as "any position that stays within this set of protocols and borrows less than a given amount is always fully covered." Because that guarantee is a property of the graph and its coverage, it can in principle be verified formally and checked live rather than asserted after an incident.

## Gaps

The points below rest on the talk alone, are left open by it, or were added from general knowledge, and are worth checking before relying on the article.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| The worked incident is not named: the article gives the token as rETH and states no date, chain, bridge or loss amount. The largest bridge incident before the talk that matches the description is the Kelp DAO attack of 18 April 2026, in which a forged LayerZero message, attested by a single verifier, released 116,500 rsETH (about 292M USD), and the attacker then borrowed against it on Aave. The token there is Kelp's restaking token rsETH, not Rocket Pool's rETH, and the destination contract unlocked existing rsETH rather than minting new tokens. Whether the talk said rETH could not be checked without a transcript. | Without the incident's identity the reader cannot check the mechanics or the bad-debt figure against a post-mortem; "rETH" in the body, the FAQ and the mindmap is probably a slip for rsETH. | [LayerZero Labs KelpDAO Incident Report](https://layerzero.network/blog/layerzero-labs-kelpdao-incident-report), 2026-05-20, accessed 2026-12-29, and [Cross-Chain Bridge Hacks - Ten Incidents, Five Failure Classes]({{site.url_complet}}/2026/07/31/cross-chain-bridge-hacks/). |
| The article does not name the talk. Its page gives it as "Open Research Problems in Vault Curation" by Tarun Chitra of Gauntlet, published by the Vault Summit channel; the date of the talk was not checked. | "The last few months" and "the last six months" cannot be dated without the talk's date. | The [talk's page](https://www.youtube.com/watch?v=BgNGjJgTw2E), undated as read, accessed 2026-12-29. |
| The capital figures ($50M$ per protocol, a $100M$ route, $120M$ for a $200M$ worst case) are illustrative and come with no derivation. | The $120M$ figure and the "lower still" mixed arrangement cannot be reproduced from the article. | Check in the [talk](https://www.youtube.com/watch?v=BgNGjJgTw2E) whether these numbers come from a model or are round examples. |
| The usage split for a shared bridge (roughly 40% Aave, 30% Morpho, the rest Spark) has no source. | A reader may take it for measured bridge volume. | Check whether the talk presents it as data or as an illustration. |
| The prose attributes loss by both the share of the flow and "how much of the damage it caused", while the formula $L_i = f_i \cdot L$ uses the flow share only; how $f_i$ is measured is not defined. | The attribution rule decides how much coverage each factor carries. | Look in the [talk](https://www.youtube.com/watch?v=BgNGjJgTw2E) for the exact attribution rule and the measure of flow. |
| The objective "covered loss(b)" of the optimisation is not specified: no loss-path model or probabilities are given. | The budget allocation cannot be computed or checked without it. | Look for a paper or model behind the talk (none is cited). |
| Aave Umbrella's mechanism and funding are described from the talk; the article links only Aave's home page. | The funding source and what Umbrella covers decide whether it is a fair example of endpoint insurance. | Read Aave's Umbrella documentation (no URL cited in the article). |
| The prerequisites (bridge lock-and-mint, liquid staking tokens, collateral listing, bad debt, tranching, the CDS contract) were added from general knowledge in the December 2026 revision. | Background stated as fact should match the protocols' own documentation. | Check each against the protocol documentation and the [CDS overview]({{site.url_complet}}/2025/05/30/credit-default-swap-overview/). |

## References

- [Original talk (YouTube)](https://www.youtube.com/watch?v=BgNGjJgTw2E)
- [Aave protocol](https://aave.com)
- [Claude Code](https://claude.com/product/claude-code)

### Related articles

- [Monte Carlo Simulation for DeFi Risk Analysis - From Random Sampling to a Stay-or-Exit Decision]({{site.url_complet}}/2026/10/10/monte-carlo-defi-risk-analysis/)
- [Credit Default Swaps - Overview]({{site.url_complet}}/2025/05/30/credit-default-swap-overview/)
- [Cross-Chain Bridge Hacks - Ten Incidents, Five Failure Classes]({{site.url_complet}}/2026/07/31/cross-chain-bridge-hacks/)
- [Who Absorbs the Loss? Tranched Stablecoins Compared - infiniFi, f(x) Protocol and Liquity]({{site.url_complet}}/2026/11/16/tranched-stablecoins-loss-waterfall/)
- [Pricing a Lending Position During an Incident - What the Oracle Reads, When, and Who Bears the Gap]({{site.url_complet}}/2026/10/11/oracle-kinds-pricing-lending-position-incident/)
