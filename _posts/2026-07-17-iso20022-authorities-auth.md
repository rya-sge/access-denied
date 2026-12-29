---
layout: post
title: "ISO 20022 for Regulatory Reporting — The auth Message Set"
date:   2026-07-17
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: network programmation ISO20022
tags: iso20022 regulatory mifir emir sftr auth reporting
series: iso20022
series_order: 24
description: "ISO 20022's auth area: the MiFIR, EMIR, SFTR, money-market, CCP and CSDR reports firms and infrastructures send to regulators, and the patterns they share."
image: /assets/article/finance/iso20022-authorities-auth.png
isMath: false
---



Financial regulation runs on data. After the 2008 crisis, authorities demanded that firms report their transactions, positions, and exposures in detail, and those reports had to be structured, comparable, and machine-processable. ISO 20022 is where much of that reporting now lives, in the `auth` business area: **authorities**. It is one of the largest areas in the standard, ninety messages, because it serves many regimes at once, from MiFIR transaction reporting to EMIR derivatives, SFTR securities financing, money-market statistics, CCP supervision, and settlement-fails reporting. This article organises that breadth by regime and shows the reporting patterns they share.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes the following background on ISO 20022 and on EU financial-market supervision.

- **ISO 20022 business areas and message identifiers.** The standard groups its messages into business areas named by a four-letter prefix, and each message has a four-part identifier (area, message number, variant, version), which this article shortens to its first two parts, as in `auth.016`. The series opens with [ISO 20022 — A Map of the Financial Messaging Standard]({{site.url_complet}}/2026/07/17/iso20022-standard-overview/), which places `auth` among the other areas.
- **National competent authorities and ESMA.** In the EU, each Member State designates a national competent authority, or NCA, that supervises investment firms and trading venues. The European Securities and Markets Authority, ESMA, coordinates the NCAs and receives some reports directly. The article uses both as recipients of `auth` reports.
- **Trade repository.** A trade repository is a registered entity that collects the derivatives reports required by EMIR and the securities-financing reports required by SFTR, and makes them available to the authorities. In this article it is both a receiver of firms' reports and a party that exchanges `auth` messages with the authorities.
- **Central counterparties and central securities depositories.** A central counterparty, or CCP, becomes the buyer to every seller and the seller to every buyer of the trades it clears, and holds collateral from its clearing members against their default. A central securities depository, or CSD, holds securities accounts and settles securities transactions. Both are reporting entities in `auth`.
- **Regulatory technical standards (RTS).** An RTS is a detailed EU rule adopted under a regulation, which fixes for example the fields of a report. The article's "RTS 22" is the MiFIR standard that sets the content of a transaction report.

## What auth is for

Where most ISO 20022 areas carry business between commercial parties, `auth` carries data from those parties to their **regulators**. The reporting entities are investment firms, trading venues, trade repositories, central counterparties (CCPs), and central securities depositories (CSDs); the recipients are national competent authorities (NCAs), the European Securities and Markets Authority (ESMA), and central banks. The area exists because each major post-crisis regulation created a reporting obligation, and a common message standard lets those obligations be met, validated, and reconciled consistently.

![Investment firms, trading venues, trade repositories, CCPs and CSDs sending their auth reports to national competent authorities, ESMA and the central bank]({{site.url_complet}}/assets/article/finance/auth-reporting-topology-concept.png)

The clearest way to navigate ninety messages is by the regime each serves.

| Regime | Representative messages | What it reports |
|--------|------------------------|-----------------|
| Money market statistics (MMSR) | `auth.012` to `auth.015` | Daily money-market activity to the central bank |
| MiFIR / MiFID II | `auth.016`, `auth.017`, `auth.032`, `auth.040`, `auth.113` | Transactions, reference data, transparency, market data |
| EMIR (derivatives) | `auth.030`, `auth.090`, `auth.091`, `auth.108` | Derivatives trades, positions, reconciliation, margin |
| SFTR (securities financing) | `auth.052`, `auth.070`, `auth.071`, `auth.079` | Repo and lending transactions, collateral, reuse |
| CCP supervision | `auth.054` to `auth.069`, `auth.112` | CCP membership, stress tests, collateral, positions |
| CSDR settlement discipline | `auth.072`, `auth.100`, `auth.101` | Settlement internaliser and fails reporting |
| Currency control | `auth.018` to `auth.027` | Contract registration and currency-control filings |
| Cross-cutting | `auth.001` to `auth.003`, `auth.034`, `auth.077` | Information requests, tax, benchmark reporting |

## The major regimes

**MiFIR and MiFID II** account for the largest cluster. Its anchor is the RTS 22 transaction report, in which an investment firm reports each executed transaction to its NCA with the instrument, quantities, prices, parties, and decision-makers. The cluster holds:

- the `auth.016` **FinancialInstrumentReportingTransactionReport**, the transaction report itself;
- the `auth.017` reference-data report, with its delta and index variants;
- pre- and post-trade transparency reports for equity and non-equity instruments (`auth.032`, `auth.033`);
- trading-activity and volume-cap reports (`auth.040`, `auth.041`, `auth.035`);
- the market-data and order-book reports (`auth.113`, `auth.122` to `auth.124`) that venues must keep and provide.

**EMIR** covers derivatives. Firms report their derivatives trades to a trade repository, and the repository and the authorities exchange:

- the `auth.030` **DerivativesTradeReport**;
- position-set reports (`auth.090`);
- reconciliation and rejection statistics (`auth.091`, `auth.092`);
- margin and state reports (`auth.108`, `auth.107`).

**SFTR** does the equivalent for securities financing. The `auth.052` **SecuritiesFinancingReportingTransactionReport** covers repo, buy-sell-backs, and securities lending, and its companion messages carry:

- margin data (`auth.070`);
- reused collateral (`auth.071`);
- pairing and reconciliation (`auth.078`, `auth.080`);
- transaction state (`auth.079`).

**CCP supervision** is a regime of its own: a run of reports (`auth.054` to `auth.069`) in which a central counterparty discloses its clearing members, their requirements and obligations, its stress-testing and back-testing definitions and results, its collateral, investments, cash flows, and available financial resources. These implement the supervisory and public-disclosure expectations placed on CCPs.

**Money-market statistics (MMSR)** feed the central bank with daily reports, from which reference rates are in part derived:

- secured money-market borrowing and lending (`auth.012`);
- unsecured money-market borrowing and lending (`auth.013`);
- foreign-exchange swaps (`auth.014`);
- overnight index swaps (`auth.015`).

**CSDR settlement discipline** adds the settlement-internaliser report (`auth.072`) and the monthly and annual settlement-fails reports (`auth.100`, `auth.101`).

## The reporting patterns

Across these regimes, `auth` messages share a few shapes.

![Sequence of a report answered by an auth.031 status advice with optional reconciliation, then an authority-initiated auth.001 request answered by auth.002 and tracked by auth.003]({{site.url_complet}}/assets/article/finance/auth-report-status-workflow.png)

The common pattern is **report then status advice**. A reporting entity submits a report, such as an `auth.016` transaction report, an `auth.030` derivatives report, or an `auth.052` financing report, and the receiver answers with a status advice indicating acceptance or rejection, for example the `auth.031` reporting status advice. For the trade-repository regimes, a further **reconciliation** step compares the two sides of a reported trade, surfaced through messages such as the EMIR reconciliation statistics (`auth.091`) or the SFTR reconciliation status advice (`auth.080`).

A second, distinct pattern is the **information request**, where the authority is the initiator. In `auth.001` **InformationRequestOpening** an authority asks a party to provide information, the party answers with `auth.002` **InformationRequestResponse**, and the request's progress is tracked with `auth.003` **StatusChangeNotification**. This is the investigative counterpart to the routine, entity-initiated reports, letting an authority pull specific information rather than only receive scheduled filings.

## Conclusion

The `auth` business area is ISO 20022's home for regulatory reporting. Its ninety messages are best read as many regimes sharing one standard:

- MiFIR transaction, reference, transparency, and market-data reporting;
- EMIR derivatives and SFTR securities-financing reporting to trade repositories;
- the daily money-market statistics that feed reference rates;
- the supervisory reports a CCP must publish;
- the settlement-fails reporting of CSDR.

Two patterns recur across them:

- a report answered by a status advice, followed by reconciliation in the trade-repository regimes;
- an information request initiated by the authority, answered by the party and tracked to its close.

As the regulatory-facing area of the standard, `auth` is where the post-crisis demand for data meets a common, validated format.

The diagram summarises the regimes and the two patterns they share; the dashed arrow marks the reconciliation step that only the trade-repository regimes add.

![Six reporting regimes, MiFIR, EMIR, SFTR, MMSR, CCP supervision and CSDR, feeding reports answered by a status advice, with reconciliation for EMIR and SFTR, beside the authority-initiated auth.001 request]({{site.url_complet}}/assets/article/finance/2026-07-17-iso20022-authorities-auth-conclusion.png)

![Mindmap of the auth area covering money-market statistics, MiFIR, EMIR, SFTR, CCP supervision, CSDR settlement and the information-request and currency-control messages]({{site.url_complet}}/assets/article/finance/iso20022-authorities-auth.png)

## Annex

### Key Terms

The table defines the regimes, reports and roles the article names, from the supervisory parties to the individual message families.

| Term | Definition |
|------|------------|
| **National competent authority (NCA)** | The supervisor a Member State designates for investment firms and venues, and the recipient of MiFIR transaction reports. |
| **Trade repository** | The entity that collects EMIR derivatives and SFTR securities-financing reports and exchanges `auth` messages with the authorities. |
| **auth** | The ISO 20022 authorities business area: regulatory-reporting messages from firms and infrastructures to their supervisors, across ninety messages. |
| **MiFIR / MiFID II** | The EU regime for markets in financial instruments, whose transaction, reference-data, transparency, and market-data reports are carried by `auth`. |
| **Transaction report (`auth.016`)** | The MiFIR report of each executed transaction, with instrument, quantities, prices, parties, and decision-makers. |
| **EMIR** | The EU regime for derivatives, under which trades are reported to a trade repository via `auth.030` and related messages. |
| **SFTR** | The EU securities-financing transactions regime, whose repo and lending reports are carried by `auth.052` and companions. |
| **MMSR** | Money-market statistical reporting to the central bank, covering secured, unsecured, FX-swap, and OIS activity (`auth.012` to `auth.015`). |
| **CCP supervisory reports** | The reports (`auth.054` to `auth.069`) through which a central counterparty discloses membership, stress tests, collateral, and resources. |
| **Settlement fails report** | The CSDR reports (`auth.100`, `auth.101`) of transactions that failed to settle, alongside the internaliser report (`auth.072`). |
| **Status advice** | The response confirming a report was accepted or rejected, such as the `auth.031` reporting status advice. |
| **Information request (`auth.001`)** | An authority-initiated request for information, answered by `auth.002` and tracked by `auth.003`. |

## Frequently Asked Questions

**Q: Why is the auth area so large compared with other business areas?**

Because it serves many separate regulatory regimes rather than one business process. Each major post-crisis regulation, MiFIR, EMIR, SFTR, the money-market statistics framework, CCP supervision, and CSDR settlement discipline, created its own detailed reporting obligation with its own data content.

Rather than invent a new standard for each, ISO 20022 put them all in the `auth` area, so its ninety messages belong to a dozen different reporting frameworks.

The right way to read it is regime by regime, not as a single coherent set.

**Q: What does a MiFIR transaction report contain, and who sends it?**

The `auth.016` transaction report is sent by an investment firm to its national competent authority for each executed transaction covered by MiFIR. It carries the financial instrument, the quantities and prices, the buyer and seller, the decision-makers on each side, the venue, and various flags required by the regulation.

Its purpose is to let the authority monitor for market abuse and reconstruct market activity. It is one of the highest-volume regulatory reports, which is why it anchors the MiFIR cluster of the `auth` area.

**Q: What is the difference between the report-and-status-advice pattern and the information-request pattern?**

They differ in who initiates. In the report-and-status-advice pattern, the reporting entity takes the initiative: it submits a report, such as an `auth.016`, `auth.030`, or `auth.052`, and the receiver answers with a status advice accepting or rejecting it, sometimes followed by reconciliation.

In the information-request pattern, the authority takes the initiative: an `auth.001` InformationRequestOpening asks a party for specific information, answered by `auth.002` and tracked by `auth.003`. The first is routine, scheduled reporting; the second is an authority pulling information on demand, often for investigation.

**Q: How do EMIR and SFTR reporting differ within auth?**

They report different instruments to trade repositories but follow parallel structures. EMIR covers derivatives: the `auth.030` DerivativesTradeReport and its position, reconciliation, and margin companions. SFTR covers securities financing transactions such as repos, buy-sell-backs, and securities lending: the `auth.052` transaction report with margin (`auth.070`), reused-collateral (`auth.071`), pairing (`auth.078`), and state (`auth.079`) companions.

Both regimes report trades to a repository, both include reconciliation between the two sides of a trade, and both use the report-then-status-advice pattern, but the instruments and the specific data content differ.

**Q: Which auth messages are aimed at central counterparties, and what do they cover?**

The block from `auth.054` to `auth.069`, plus the interoperability report (`auth.112`), is CCP-specific. Through them a central counterparty discloses its clearing members and their requirements and obligations, its portfolio and liquidity stress-testing definitions and results, its back-testing, its collateral and investments, its daily cash flows, its income and capital adequacy, and its available financial resources. These implement the supervisory and public quantitative disclosure expectations placed on CCPs, so that authorities and the market can judge a clearing house's resilience.

**Q: How does the auth area relate to the business areas that generate the reported activity?**

`auth` reports on activity that other areas create:

- a securities-financing transaction settled through `sese` becomes an SFTR report (`auth.052`);
- a derivatives trade cleared through a CCP becomes an EMIR report (`auth.030`);
- a settlement fail handled in `sese` and penalised in `semt` is aggregated into the CSDR fails reports (`auth.100`, `auth.101`).

In other words, the other areas run the business, and `auth` is where a regulated view of that business is filed with the authorities.

## Gaps

The article maps the `auth` area from the catalogue's structure and names; the points below are what it leaves unsourced or open.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The count of ninety messages and the message numbers in the regime table carry no catalogue release or date. A recount on 2026-12-29 found ninety `auth` messages, and every number the table names is present, so the article matches the catalogue of that day. | The catalogue changes with each yearly maintenance cycle, so the count and some numbers may move again. | ISO 20022 Registration Authority, [ISO 20022 Message Definitions](https://www.iso20022.org/iso-20022-message-definitions), `auth` set (undated, accessed 2026-12-29). |
| The grouping of message numbers by regime is the article's own; it cites no ESMA or ECB reporting specification that assigns each message to a regime. | A message placed in the wrong regime would send a reader to the wrong rulebook. | Check each regime's reporting instructions on the [ESMA](https://www.esma.europa.eu/) site and the [ECB MMSR page](https://www.ecb.europa.eu/stats/financial_markets_and_interest_rates/money_market/html/index.en.html). |
| The article gives `auth.031` as the example status advice but does not say which status message each regime uses (SFTR also has `auth.080`). | An implementer needs the exact response message for the regime it reports under. | The per-regime message lists in the [ISO 20022 catalogue](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1) and the ESMA reporting instructions (no exact page cited). |
| The statement that reference rates are "in part derived" from MMSR data names no rate and cites no ECB document. | The link between the statistics and a published rate is the reason MMSR is daily. | The [ECB MMSR page](https://www.ecb.europa.eu/stats/financial_markets_and_interest_rates/money_market/html/index.en.html). |
| The currency-control (`auth.018` to `auth.027`) and cross-cutting (`auth.034`, `auth.077`) rows of the regime table are not explained in the body. The catalogue names the submitters: the Russian community group RU-CMPG for `auth.018` to `auth.027`, Finance Finland for `auth.001` to `auth.003`, FFI and Tieto for the `auth.034` invoice tax report, and ESMA for the `auth.077` benchmark report. The catalogue also holds messages the table leaves out, such as `auth.076` FinancialSupervisedPartyIdentityReport. | A reader cannot tell which regime or authority uses them. | ISO 20022 Registration Authority, [ISO 20022 Message Definitions](https://www.iso20022.org/iso-20022-message-definitions), `auth` set (undated, accessed 2026-12-29). |
| The References cite a Business Application Header page whose address returned "Page not found" on 2026-12-29; the page now lives at [Business application header (BAH)](https://www.iso20022.org/catalogue-messages/additional-content-messages/business-application-header-bah) (undated, accessed 2026-12-29). The body does not say whether the authorities require a `head.001` or a `head.002` file header around `auth` reports. | An implementer needs to know how a report is wrapped for submission, and the article does not say. | Each authority's technical reporting instructions (no URL checked). |
| The ESMA reference points to the agency's home page, not to the MiFIR, EMIR or SFTR reporting pages. | A reader cannot check the regime claims from the cited source. | The ESMA reporting pages for each regulation (not opened for this article). |
| The prerequisites on NCAs and ESMA, trade repositories, CCPs and CSDs, and RTS were added from general knowledge. The CCP, CSD and trade-repository bullets match the CPMI glossary, and "RTS 22" is Commission Delegated Regulation (EU) 2017/590 on the reporting of transactions to competent authorities; the NCA and ESMA bullet has no source. | Background stated without a source can be imprecise. | [CPMI glossary](https://www.bis.org/committees/cpmi/glossary) (BIS, entries updated 16 April 2012, accessed 2026-12-29); [Commission Delegated Regulation (EU) 2017/590](https://eur-lex.europa.eu/eli/reg_del/2017/590/oj) (28 July 2016, accessed 2026-12-29); the MiFIR and ESMA founding texts for the NCA bullet. |

## References

- [ISO 20022 message definitions catalogue and downloads](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1)
- [ESMA — MiFIR, EMIR and SFTR reporting](https://www.esma.europa.eu/)
- [ECB — Money Market Statistical Reporting (MMSR)](https://www.ecb.europa.eu/stats/financial_markets_and_interest_rates/money_market/html/index.en.html)
- [SWIFT — ISO 20022 for financial institutions](https://www.swift.com/standards/iso-20022)
- [Business Application Header (head.001) specification](https://www.iso20022.org/catalogue-messages/additional-content-messages/business-application-header)
- [Claude Code](https://claude.com/product/claude-code)

### Related articles

- [Credit Default Swaps - Overview]({{site.url_complet}}/2025/05/30/credit-default-swap-overview/)
- [Market Abuse and Enforcement Under MiCA — Insider Dealing, Manipulation, Penalties and Supervision (Titles VI and VII)]({{site.url_complet}}/2026/09/17/mica-market-abuse-enforcement-supervision/)
