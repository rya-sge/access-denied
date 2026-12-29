---
layout: post
title: "Vault Curator - Steak House Finance"
date:   2025-11-06
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: blockchain ethereum defi
tags: steakhouse-finance defi blockchain
description: Steakhouse Financial, a former MakerDAO contributor, curates lending vaults on Morpho and Kamino, builds Grove for Sky and runs a Chronicle oracle validator.
image: /assets/article/blockchain/defi/2025-11-06-steakhouse-finance-overview-mindmap.png
isMath: false
isMermaid: true
---

Initially established as core contributors to the Sky (f.k.a. MakerDAO) ecosystem, Steakhouse has gone on to become a curator and DeFi advisory firm working with some of the largest protocols, including Lido, Morpho, Ethena, ENS, Arbitrum, and more.

Reference used: [steakhouse.financial](https://www.steakhouse.financial) / [hackmd.io/@SteakhouseFi](https://hackmd.io/@SteakhouseFi) / [Arbitrum forum](https://forum.arbitrum.foundation/t/steakhouse-financial-step-program-manager/23829) / [ENS discussion](https://discuss.ens.domains/t/ens-financial-reporting-by-steakhouse/16601/21).

[TOC]

## What you need to know first

The vault descriptions below use a few DeFi lending notions without explaining them.

- **Over-collateralized lending**: a borrower deposits collateral worth more than the loan, and the position is liquidated if the collateral value falls too far. Every vault in this article earns its yield by lending a stablecoin or ETH to such borrowers; see [How Morpho Blue Works]({{site.url_complet}}/2026/10/10/morpho-blue-lending-markets/).
- **Curated lending vaults**: depositors put one asset into a vault, and a curator chooses which lending markets receive it and up to which cap. Steakhouse plays this role on Morpho and Kamino; see [How Morpho Vault V1 (MetaMorpho) Works, and What Vault V2 Changes]({{site.url_complet}}/2026/10/10/morpho-vault-v1-metamorpho/).
- **Timelock and guardian**: on a MetaMorpho vault, sensitive changes such as raising a market cap wait for a delay before taking effect, and a guardian can cancel them in the meantime. The Smokehouse vaults rely on a 3-day timelock and an Aragon DAO acting as guardian.
- **Real-world assets (RWA)**: tokens that represent off-chain assets such as Treasury bills or loan portfolios, issued by a regulated entity that holds the underlying. Several vaults accept them as collateral, and Grove allocates Sky's reserves into them.
- **Price oracles**: contracts that publish an asset's market price on-chain, which a lending market reads to decide when a position can be liquidated; see [How to build a blockchain oracle]({{site.url_complet}}/2024/04/16/build-blockchain-oracle/). Steakhouse runs a validator for the Chronicle oracle network.
- **Sky (formerly MakerDAO)**: the protocol that issues the DAI and USDS stablecoins against collateral and invests part of its reserves; see [Introduction to MakerDAO]({{site.url_complet}}/2023/11/21/makerdao/). Steakhouse started as a contributor to it.

## Kamino Finance

Steakhouse is an official risk contributor to [Kamino Finance](https://kamino.com)

Here a  list of some of their vaults.

[USDC prime](https://app.kamino.finance/earn/HDsayqAsDWy3QvANGqh2yNraqcD8Fnjgh73Mhb3WRS5E)

- Risk: conservative
- USDC Prime is a conservative lending strategy designed to deliver consistent, risk-adjusted yields by allocating funds across highly liquid markets and premium collateral. Managed by Steakhouse Financial, this vault lends USDC against both core collateral markets, such as ain/JLP, and selected real-world asset (RWA) pools. It adapts its allocation to market conditions, with yield and capital preservation as its stated aims.

[Steakhouse USDC High Yield](https://app.kamino.finance/earn/BEEfo7xwgK2ZP13Pxo7qqTPzAteKJmXjVWtMWcXSvbn2)

- Risk: Balanced
- The Steakhouse High Yield USDC vault aims to optimize yields by lending USDC against a wide range of collaterals.

[Steakhouse USDG](https://app.kamino.finance/earn/BqBsS4myH82S4yfqeKjXSF7yErWwSi5WTshSzKmHQgzw)

- Risk: Balanced
- Steakhouse USDG vault aims to optimize yields by lending USDG against blue chip crypto and real world asset (RWA) collateral markets, depending on market conditions. We call this the “dual engine".

Reference: [gov.kamino.finance -  Introducing Steakhouse Financial as Official Risk Contributors](https://gov.kamino.finance/t/introducing-steakhouse-financial-as-official-risk-contributors/653)



## Morpho

[Steakhouse financial](https://app.morpho.org/arbitrum/curator/steakhouse-financial) is a vault manager for [Morpho](https://morpho.org)

Here a non-exhaustive list of some of their vaults.

See also [steakhouse.financial - morpho-vaults](https://www.steakhouse.financial/docs/products/steakhouse-financial-products/morpho-vaults)

### Ethereum

- [SteakhouseUSDC](https://app.morpho.org/ethereum/vault/0xBEEF01735c132Ada46AA9aA4c54623cAA92A64CB/steakhouse-usdc)

The Steakhouse USDC vault aims to optimize yields by lending USDC against blue chip crypto and real world asset (RWA) collateral markets, depending on market conditions. We call this the “dual engine.”

- [Steakhouse USDT](https://app.morpho.org/ethereum/vault/0xbEef047a543E45807105E51A8BBEFCc5950fcfBa/steakhouse-usdt)

The Steakhouse USDT vault aims to optimize yields by lending USDT against blue chip crypto and real world asset (RWA) collateral markets, depending on market conditions. We call this the “dual engine.”

- SteakhouseRUSD

The Steakhouse rUSD vault allows Reservoir Protocol to deploy rUSD against bluechip crypto and RWA collaterals.

- [SteakhouseUSDC RWA](https://app.morpho.org/base/vault/0xbEefc4aDBE58173FCa2C042097Fe33095E68C3D6/steakhouse-usdc-rwa)

### Katana

- [Steakhouse Prime USDC](https://app.morpho.org/katana/vault/0x61D4F9D3797BA4dA152238c53a6f93Fb665C3c1d/steakhouse-prime-usdc)
- [Steakhouse Prime AUSD](https://app.morpho.org/katana/vault/0x82c4C641CCc38719ae1f0FBd16A64808d838fDfD/steakhouse-prime-ausd)

The Steakhouse Prime AUSD vault aims to optimize yields by lending AUSD against blue chip crypto assets.

- [Steakhouse High Yield AUSD](https://app.morpho.org/katana/vault/0xdE6a4F28Acfe431DD1CfA2D9c7A3d8301624a841/steakhouse-high-yield-ausd)
- [Steakhouse High Yield USDC](https://app.morpho.org/katana/vault/0x1445A01a57D7B7663CfD7B4EE0a8Ec03B379aabD/steakhouse-high-yield-usdc)

### Arbitrum

- [Steakhouse Prime USDC](https://app.morpho.org/arbitrum/vault/0x250CF7c82bAc7cB6cf899b6052979d4B5BA1f9ca/steakhouse-prime-usdc)
- [Steakhouse High Yield USDC](https://app.morpho.org/arbitrum/vault/0x5c0C306Aaa9F877de636f4d5822cA9F2E81563BA/steakhouse-high-yield-usdc)
- [Steakhouse Prime ETH](https://app.morpho.org/arbitrum/vault/0x0623a67D69bB2F59D266897A15dC1509d291D631/steakhouse-prime-eth)

The Steakhouse Prime ETH vault aims to optimize yields by lending ETH against blue chip crypto assets.

- [Steakhouse High Yield USDT0](https://app.morpho.org/arbitrum/vault/0x4739E2c293bDCD835829aA7c5d7fBdee93565D1a/steakhouse-high-yield-usdt0)

The Steakhouse High Yield USDT0 vault aims to optimize yields by lending USDT0 against a wide range of collaterals.

- [Steakhouse Prime USDT0](https://app.morpho.org/arbitrum/vault/0x2281961480216653529A03D6CE03Ee6B8cdF564E/steakhouse-prime-usdt0)

### Proposal

#### RWA-backed Steakhouse USDC MetaMorpho Vault

Proposal date: November 9, 2023

The inaugural USDC vault curated by Steakhouse Financial will initially lend against tokenized T-bills, namely Backed Finance’s bIB01. bIB01 is an ERC-20 token backed by IB01 ([Blackrock’s iShares 0-1 yr US Treasury ETF](https://www.ishares.com/uk/individual/en/products/307243/ishares-treasury-bond-0-1yr-ucits-etf)). Suppliers to the vault can earn a passive yield by lending their USDC to over-collateralized borrowers, who in turn provide bIB01 as collateral for their loans.

Reference:  [Steakhouse Financial: RWA-backed Flagship USDC MetaMorpho Vault Whitlisting](https://forum.morpho.org/t/steakhouse-financial-rwa-backed-flagship-usdc-metamorpho-vault-whitlisting/375)



#### Introducing the Smokehouse product line: bbqUSDC and bbqDAI

Smokehouse vaults are for frontiersmen and women who are not afraid of exotic collateral types. It will use a wide range of collateral to allow vaults to be exposed to the most diverse possible types of borrowing activity. Like all our vaults, it is non-custodial and users should perform their risk analysis by themselves before depositing.

The Smokehouse vault keeps all the great features of other Steakhouse vaults:

- 3-day timelock allowing people to exit if a new collateral is not fitting their risk tolerance
- On-chain Aragon DAO Guardians to allow all depositors to veto any significant action made by the curator:
  - [bbqUSDC guardian](https://app.aragon.org/#/daos/ethereum/bbqusdc-guardian.dao.eth/dashboard)
  - [bbqDAI guardian](https://app.aragon.org/#/daos/ethereum/bbqdai-guardian.dao.eth/dashboard)
- State of the art programmatic reallocation system

Reference: [Introducing the Smokehouse product line: bbqUSDC and bbqDAI](https://forum.morpho.org/t/introducing-the-smokehouse-product-line-bbqusdc-and-bbqdai/1182)



## MakerDAO / SKY

Reference

- [steakhouse.financial - MakerDAO Financial Report 2023](https://kitchen.steakhouse.financial/p/makerdao-financial-report-2023)
- [MIPS - Rewards Plan budget for the Strategic Finance Core Unit (SF-001) / Steakhouse Financial.](https://mips.makerdao.com/mips/details/MIP40c3SP94)



### Grove (Sky)

Steakhouse Financial is building `Grove`, an institutional-grade credit protocol to unlock USDS's full potential by bridging DeFi and traditional finance.

It will enable Sky to scale offchain credit, create new farming opportunities, and offer USDS holders better savings rates with diversified real-world assets. 

Its main product is `Grove Allocator`: 

- Grove allocator integrated directly with a wide range of tokenized assets extending the reach of DeFi to major institutions, scalable RWAs, and frontier DeFi protocols.
- Optimized yield: The Grove Allocation layer aggregates yields across a growing list of on-chain and off-chain tokenized assets.

Reference: 

- [grove.finance](https://www.grove.finance)
- [kitchen.steakhouse.financial/p/introducing-grove](https://kitchen.steakhouse.financial/p/introducing-grove)

#### Example

According to an [announcement](https://www.businesswire.com/news/home/20250624393365/en/Grove-Announces-Launch-of-Institutional-Grade-Credit-Infrastructure-DeFi-Protocol-with-%241-Billion-Allocation-to-Tokenized-Janus-Henderson-Anemoy-AAA-CLO-Strategy), Sky, formerly MakerDAO, approved a $1 billion allocation into the Janus Henderson Anemoy AAA CLO Strategy, using Grove's decentralized infrastructure. The strategy is an onchain collateralized loan obligation (CLO) launched in collaboration with the tokenized real-world asset lending protocol [Centrifuge](https://www.theblock.co/post/288846/centrifuge-raises-15-million-in-series-a-funding-for-institutional-defi-adoption).

Reference: [theblock.co - Sky approves $1 billion allocation for Janus Henderson's onchain fund using fresh-out-of-stealth Grove infrastructure](https://www.theblock.co/post/359687/sky-approves-1-billion-allocation-for-janus-hendersons-onchain-fund-using-fresh-out-of-stealth-grove-infrastructure)

## Chronicle Oracle

Steakhouse is an oracle provider to Chronicle Protocol's decentralized validator network

Reference: [The Block - Bitcoin Suisse, Steakhouse Financial and Block Analitica join as validators for oracle provider Chronicle Protocol - The Block](https://www.theblock.co/post/338141/bitcoin-suisse-steakhouse-financial-block-analitica-validators-oracle-chronicle-protocol), [Chronicle Labs - The Security of DeFi Grows Stronger: Steakhouse Financial, Block Analitica, and Bitcoin Suisse Join Chronicle](https://chroniclelabs.org/blog/the-security-of-defi-grows-stronger-steakhouse-financial-block-analitica-and-bitcoin-suisse-join)

## Other

### Arbitrum

See [Arbitrum forum](https://forum.arbitrum.foundation/t/steakhouse-financial-step-program-manager/23829)

### Lido

[2022]

Lido DAO onboards Steakhouse Financial as the Finance unit, partnering with Lido DAO contributors to build out full financial statements; develop, manage, and execute payroll processes end-to-end in concert with operations and legal workstreams; create standardized financial reports for the entire DAO including cash flow, grants, operating expenses; and develop financing and operating plans to support long-term growth of Lido DAO.

Status: [passed](https://snapshot.org/#/s:lido-snapshot.eth/proposal/0xa7a8d9f42f72405a72f91d8124f970815028526197b9cc186a1882fae2d17e05)

See [Lido - research](https://research.lido.fi/t/lido-dao-finance-workstream-proposal-steakhouse-financial/2823)

### Blog

- [Steakhouse Financial - The Curious Case of On-Chain Private Credit Repo](https://kitchen.steakhouse.financial/p/the-curious-case-of-on-chain-private)

## Conclusion

Steakhouse Financial started as a contributor to Sky (formerly MakerDAO) and now works across several DeFi protocols as a vault curator, a risk contributor, an infrastructure builder and a finance unit.

- **Morpho curator.** Steakhouse manages vaults on Ethereum, Katana, Arbitrum and Base. Prime vaults lend against blue-chip crypto collateral, High Yield vaults against a wider range of collateral, and the "dual engine" vaults against both blue-chip crypto and RWA collateral depending on market conditions.
- **First vault and Smokehouse.** Its first MetaMorpho vault, proposed on 9 November 2023, lent USDC against tokenized T-bills (Backed Finance's bIB01). The Smokehouse vaults (bbqUSDC, bbqDAI) accept more exotic collateral, with a 3-day timelock and Aragon DAO guardians that can veto significant curator actions.
- **Kamino risk contributor.** On Kamino, Steakhouse runs a conservative USDC Prime vault and two balanced vaults, Steakhouse USDC High Yield and Steakhouse USDG.
- **Grove for Sky.** Steakhouse is building Grove, whose Grove Allocator deploys USDS into tokenized on-chain and off-chain assets; Sky approved a $1 billion allocation to the Janus Henderson Anemoy AAA CLO Strategy through it.
- **Oracle and finance roles.** Steakhouse is a validator of the Chronicle oracle network, became Lido DAO's finance unit in 2022, and has reported on the finances of MakerDAO and ENS.

The diagram summarises the conclusion: each role Steakhouse holds, the protocol it holds it for, and the products or safeguards the article describes for that role.

```mermaid
flowchart LR
    S["Steakhouse Financial<br/>(started as a Sky / MakerDAO contributor)"]
    M["Morpho: vault curator"]
    MP["Prime: blue-chip crypto collateral"]
    MH["High Yield: wider range of collateral"]
    MD["Dual engine: crypto and RWA collateral"]
    SM["Smokehouse: exotic collateral,<br/>3-day timelock, DAO guardian veto"]
    K["Kamino: risk contributor"]
    KV["USDC Prime (conservative),<br/>USDC High Yield and USDG (balanced)"]
    G["Sky: builds Grove"]
    GA["Grove Allocator: USDS into tokenized assets,<br/>$1 billion to an on-chain CLO strategy"]
    C["Chronicle: oracle validator"]
    F["Finance unit and reports:<br/>Lido DAO, MakerDAO, ENS"]
    S --> M
    S --> K
    S --> G
    S --> C
    S --> F
    M --> MP
    M --> MH
    M --> MD
    M --> SM
    K --> KV
    G --> GA
```

The mindmap below summarizes the article.

![Mindmap of Steakhouse Financial covering its origin, its roles, the Morpho and Kamino lending protocols, the Ethereum, Katana and Arbitrum networks, and its work for Sky, Grove, Chronicle, Lido and ENS]({{site.url_complet}}/assets/article/blockchain/defi/2025-11-06-steakhouse-finance-overview-mindmap.png)

## Annex

### Key Terms

The table defines the lending and vault vocabulary the article uses, with the Steakhouse product or role each term applies to.

| Term | Definition |
|------|------------|
| **Vault curator** | The entity that selects the markets and collateral a lending vault may use and sets its caps; Steakhouse acts as one on Morpho and as a risk contributor on Kamino. |
| **Lending vault** | A contract that pools deposits of one asset and lends them across several lending markets to earn yield for its depositors. |
| **MetaMorpho vault** | Morpho's vault design, through which Steakhouse launched its first RWA-backed USDC vault in 2023. |
| **Over-collateralized loan** | A loan backed by collateral worth more than the borrowed amount, as with the bIB01-backed USDC loans of the first Steakhouse vault. |
| **Blue-chip collateral** | Large, liquid crypto assets accepted as collateral in the Prime vaults, as opposed to the wider range of the High Yield vaults. |
| **Real-world asset (RWA)** | A token representing an off-chain asset, such as a tokenized Treasury bill or a loan portfolio, used as collateral or as an investment. |
| **Tokenized T-bill** | A token backed by short-term US government debt, such as Backed Finance's bIB01, backed by the iShares 0-1 year US Treasury ETF. |
| **Dual engine** | Steakhouse's name for a vault that lends against both blue-chip crypto and RWA collateral, shifting between them with market conditions. |
| **Timelock** | A delay imposed before a significant curator action takes effect, so depositors can exit if they disagree with it. |
| **Guardian** | An on-chain role, held by an Aragon DAO for the Smokehouse vaults, that can veto significant curator actions during the timelock. |
| **Reallocation** | Moving a vault's funds between its lending markets, which Steakhouse performs through a programmatic system. |
| **Grove** | The credit protocol built by Steakhouse for Sky, whose Grove Allocator deploys USDS into tokenized on-chain and off-chain assets. |
| **Collateralized loan obligation (CLO)** | A pooled portfolio of loans split into tranches; the Janus Henderson Anemoy AAA CLO Strategy is an on-chain version that received a $1 billion Sky allocation through Grove. |
| **Oracle validator** | A participant that signs price data for an oracle network; Steakhouse holds this role for Chronicle Protocol. |

## Frequently Asked Questions

**Q: What does a vault curator do, and where does Steakhouse play that role?**

A curator chooses which lending markets and collateral a vault may use and sets the caps, while depositors only supply one asset. Steakhouse is a vault manager on Morpho, with vaults on Ethereum, Katana, Arbitrum and Base, and an official risk contributor on Kamino.

**Q: What separates the Prime, High Yield and "dual engine" vaults?**

The collateral their loans accept:

- **Prime** vaults lend against blue-chip crypto assets.
- **High Yield** vaults lend against a wider range of collateral.
- **Dual engine** vaults, such as Steakhouse USDC and Steakhouse USDT on Ethereum, lend against both blue-chip crypto and RWA collateral and shift between them with market conditions.

**Q: What can a Smokehouse depositor do if the curator adds a collateral they do not accept?**

Two safeguards apply. Significant curator actions wait for a 3-day timelock, which leaves depositors time to withdraw before a new collateral becomes usable. During that delay, an on-chain Aragon DAO acting as guardian, one for bbqUSDC and one for bbqDAI, lets depositors veto the action.

**Q: What did the first Steakhouse MetaMorpho vault lend against?**

The vault, proposed on the Morpho forum on 9 November 2023, lent USDC to over-collateralized borrowers who posted Backed Finance's bIB01 as collateral. bIB01 is an ERC-20 token backed by IB01, BlackRock's iShares 0-1 year US Treasury ETF, so the vault's collateral was a tokenized T-bill exposure.

**Q: What is Grove, and how does it connect Sky to real-world assets?**

Grove is a credit protocol that Steakhouse is building for Sky. Its main product, the Grove Allocator, aggregates yields across tokenized on-chain and off-chain assets and deploys USDS into them. The article's example is Sky's approval of a $1 billion allocation, through Grove, to the Janus Henderson Anemoy AAA CLO Strategy, an on-chain collateralized loan obligation launched with Centrifuge.

**Q: Besides curating vaults, which other roles does Steakhouse hold?**

The article lists four:

- validator of the Chronicle oracle network;
- finance unit of Lido DAO since a 2022 proposal, covering financial statements, payroll and reporting;
- contributor to MakerDAO's Strategic Finance core unit and author of its 2023 financial report;
- financial reporting for ENS and a role in an Arbitrum programme discussed on the Arbitrum forum.

## Gaps

The article lists Steakhouse's products and roles from its own pages and forum posts; the points below were not settled.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| The vault lists are non-exhaustive and give no date, deposits, caps or current markets. | Vaults are added, renamed and closed, so a list without a date cannot be checked against the app. | The [Steakhouse Morpho vaults documentation](https://www.steakhouse.financial/docs/products/steakhouse-financial-products/morpho-vaults) and the [Steakhouse curator page on Morpho](https://app.morpho.org/arbitrum/curator/steakhouse-financial). |
| "SteakhouseUSDC RWA" is listed under Ethereum, while its link opens a Base vault. | The Morpho API returns vault `0xbEefc4aDBE58173FCa2C042097Fe33095E68C3D6` on chain 8453 (Base) as "Steakhouse USDC RWA" (`steakUSDCrwa`), so the vault belongs under a Base heading. | The [vault page on the Morpho app](https://app.morpho.org/base/vault/0xbEefc4aDBE58173FCa2C042097Fe33095E68C3D6/steakhouse-usdc-rwa) (undated, read through the Morpho API on 2026-12-29). |
| The SteakhouseRUSD vault has no link, chain or address. | It is the only vault in the list a reader cannot open. | The [Steakhouse Morpho vaults documentation](https://www.steakhouse.financial/docs/products/steakhouse-financial-products/morpho-vaults). |
| The USDC Prime description names its core collateral as "ain/JLP", which reads as a typing error. | The collateral of the conservative Kamino vault is not identified. | The [Kamino USDC Prime vault page](https://app.kamino.finance/earn/HDsayqAsDWy3QvANGqh2yNraqcD8Fnjgh73Mhb3WRS5E). |
| The 3-day timelock and the Aragon guardians of the Smokehouse vaults come from the launch announcement, not from the deployed contracts. | A curator can change the timelock and the guardian after launch. | The timelock and guardian of bbqUSDC and bbqDAI on chain, and the [Smokehouse announcement](https://forum.morpho.org/t/introducing-the-smokehouse-product-line-bbqusdc-and-bbqdai/1182). |
| The article says Steakhouse "is building" Grove, from the 2025 introduction post, without saying who operates Grove today. | The relationship between Steakhouse, Grove and Sky decides who curates the allocated reserves. The June 2025 launch release says Grove was incubated by Grove Labs, a subsidiary of Steakhouse Financial; who runs it after that date is not covered by the article's sources. | [grove.finance](https://www.grove.finance) and [Introducing Grove](https://kitchen.steakhouse.financial/p/introducing-grove). |
| The $1 billion allocation is reported as approved; how much was deployed is not stated. | An approval and a deployed amount are different figures. | The [Business Wire announcement](https://www.businesswire.com/news/home/20250624393365/en/Grove-Announces-Launch-of-Institutional-Grade-Credit-Infrastructure-DeFi-Protocol-with-%241-Billion-Allocation-to-Tokenized-Janus-Henderson-Anemoy-AAA-CLO-Strategy) and [The Block's report](https://www.theblock.co/post/359687/sky-approves-1-billion-allocation-for-janus-hendersons-onchain-fund-using-fresh-out-of-stealth-grove-infrastructure). |
| The Arbitrum section links a forum thread without saying what the role is. | The reader cannot tell what Steakhouse does for Arbitrum. In the thread (first post 2024-05-15), Steakhouse applies to be the Program Manager of Arbitrum's STEP programme and says it already sits on the STEP selection committee; the outcome of the application is not in the article. | The [Arbitrum forum thread](https://forum.arbitrum.foundation/t/steakhouse-financial-step-program-manager/23829). |
| The prerequisites (over-collateralized lending, MetaMorpho timelock and guardian, RWA, oracles) are general background, not taken from the cited Steakhouse sources. | A wrong prerequisite misleads the reader before the body starts. | The Morpho articles listed under Related articles and the Morpho documentation. |

## References

The vault pages on the Morpho and Kamino apps are linked where each vault is listed in the body.

### Steakhouse Financial

- [steakhouse.financial](https://www.steakhouse.financial)
- [steakhouse.financial - morpho-vaults](https://www.steakhouse.financial/docs/products/steakhouse-financial-products/morpho-vaults)
- [hackmd.io/@SteakhouseFi](https://hackmd.io/@SteakhouseFi)
- [Steakhouse Financial - The Curious Case of On-Chain Private Credit Repo](https://kitchen.steakhouse.financial/p/the-curious-case-of-on-chain-private)

### Kamino and Morpho

- [gov.kamino.finance - Introducing Steakhouse Financial as Official Risk Contributors](https://gov.kamino.finance/t/introducing-steakhouse-financial-as-official-risk-contributors/653)
- [Steakhouse Financial curator page on Morpho](https://app.morpho.org/arbitrum/curator/steakhouse-financial)
- [Steakhouse Financial: RWA-backed Flagship USDC MetaMorpho Vault Whitlisting](https://forum.morpho.org/t/steakhouse-financial-rwa-backed-flagship-usdc-metamorpho-vault-whitlisting/375)
- [Introducing the Smokehouse product line: bbqUSDC and bbqDAI](https://forum.morpho.org/t/introducing-the-smokehouse-product-line-bbqusdc-and-bbqdai/1182)
- [bbqUSDC guardian](https://app.aragon.org/#/daos/ethereum/bbqusdc-guardian.dao.eth/dashboard) and [bbqDAI guardian](https://app.aragon.org/#/daos/ethereum/bbqdai-guardian.dao.eth/dashboard) (Aragon)
- [Blackrock’s iShares 0-1 yr US Treasury ETF](https://www.ishares.com/uk/individual/en/products/307243/ishares-treasury-bond-0-1yr-ucits-etf)

### Sky and Grove

- [steakhouse.financial - MakerDAO Financial Report 2023](https://kitchen.steakhouse.financial/p/makerdao-financial-report-2023)
- [MIPS - Rewards Plan budget for the Strategic Finance Core Unit (SF-001) / Steakhouse Financial.](https://mips.makerdao.com/mips/details/MIP40c3SP94)
- [grove.finance](https://www.grove.finance)
- [kitchen.steakhouse.financial/p/introducing-grove](https://kitchen.steakhouse.financial/p/introducing-grove)
- [Business Wire - Grove Announces Launch of Institutional-Grade Credit Infrastructure DeFi Protocol with $1 Billion Allocation to Tokenized Janus Henderson Anemoy AAA CLO Strategy](https://www.businesswire.com/news/home/20250624393365/en/Grove-Announces-Launch-of-Institutional-Grade-Credit-Infrastructure-DeFi-Protocol-with-%241-Billion-Allocation-to-Tokenized-Janus-Henderson-Anemoy-AAA-CLO-Strategy), 2025-06-24, accessed 2026-12-29
- [theblock.co - Sky approves $1 billion allocation for Janus Henderson's onchain fund using fresh-out-of-stealth Grove infrastructure](https://www.theblock.co/post/359687/sky-approves-1-billion-allocation-for-janus-hendersons-onchain-fund-using-fresh-out-of-stealth-grove-infrastructure)
- [The Block - Centrifuge raises $15 million in Series A funding for institutional DeFi adoption](https://www.theblock.co/post/288846/centrifuge-raises-15-million-in-series-a-funding-for-institutional-defi-adoption), 2024-04-17, accessed 2026-12-29

### Chronicle, Lido, Arbitrum and ENS

- [The Block - Bitcoin Suisse, Steakhouse Financial and Block Analitica join as validators for oracle provider Chronicle Protocol](https://www.theblock.co/post/338141/bitcoin-suisse-steakhouse-financial-block-analitica-validators-oracle-chronicle-protocol)
- [Chronicle Labs - The Security of DeFi Grows Stronger: Steakhouse Financial, Block Analitica, and Bitcoin Suisse Join Chronicle](https://chroniclelabs.org/blog/the-security-of-defi-grows-stronger-steakhouse-financial-block-analitica-and-bitcoin-suisse-join)
- [Lido - research: Lido DAO Finance Workstream Proposal: Steakhouse Financial](https://research.lido.fi/t/lido-dao-finance-workstream-proposal-steakhouse-financial/2823), first post 2022-08-23, accessed 2026-12-29
- [Lido Snapshot vote](https://snapshot.org/#/s:lido-snapshot.eth/proposal/0xa7a8d9f42f72405a72f91d8124f970815028526197b9cc186a1882fae2d17e05)
- [Arbitrum forum - Steakhouse Financial - STEP Program Manager](https://forum.arbitrum.foundation/t/steakhouse-financial-step-program-manager/23829), first post 2024-05-15, accessed 2026-12-29
- [ENS discussion - ENS Financial Reporting by Steakhouse](https://discuss.ens.domains/t/ens-financial-reporting-by-steakhouse/16601/21), post 21 dated 2024-04-09, accessed 2026-12-29

### Related articles

- [How Morpho Blue Works - Isolated Lending Markets, Shares, Liquidations and Bad Debt]({{site.url_complet}}/2026/10/10/morpho-blue-lending-markets/)
- [Monitoring a Morpho Vault V2 - What a Depositor Needs to Watch]({{site.url_complet}}/2026/10/10/morpho-vault-v2-risk-monitoring/)
- [How Morpho Vault V2 Works - Adapters, Caps, Timelocks and In-Kind Redemption]({{site.url_complet}}/2026/10/10/morpho-vault-v2-architecture/)
- [How Morpho Vault V1 (MetaMorpho) Works, and What Vault V2 Changes]({{site.url_complet}}/2026/10/10/morpho-vault-v1-metamorpho/)
- [Morpho Vault V2 Adapters - How a Vault Allocates, and Why It Wraps a Vault V1]({{site.url_complet}}/2026/10/10/morpho-vault-v2-adapters/)
