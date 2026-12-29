---
layout: post
title: "ISO 20022 for Securities Management — The semt Message Set"
date:   2026-07-17
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: network programmation ISO20022
tags: iso20022 securities semt custody statement reporting
series: iso20022
series_order: 7
description: "ISO 20022's semt area, the custody reporting layer: holdings and transaction statements, CSDR penalties, intra-position movements and account queries."
image: /assets/article/finance/iso20022-securities-management-semt.png
isMath: false
---



If `camt` is how a bank reports your cash, `semt` is how a custodian reports your securities. The **securities management** business area of ISO 20022 is the reporting and querying layer of the custody world: the holdings statements, transaction statements, penalty reports, and account queries that tell an investor or its agent what it owns, what is settling, and what has moved. This article organises the area's forty-eight messages into families, goes deep on the holdings statement that anchors it, and shows how it links to the settlement messages it reports on.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes the following background on the standard and on securities custody.

- **ISO 20022 message identifiers.** Every message type has a four-part identifier made of the business area, the message number, a variant and a version, as the [series overview]({{site.url_complet}}/2026/07/17/iso20022-standard-overview/) explains. This article names messages by area and number only, such as `semt.002`.
- **Cash account reporting in camt.** In the [camt area]({{site.url_complet}}/2026/07/17/iso20022-cash-management-camt/), `camt.053` states the balance and the entries of a cash account. This article reads `semt` as the same function for a securities account.
- **CSD and custodian.** A central securities depository (CSD) keeps the issuer-level record of a security and settles transfers between its participants; a custodian holds securities for its clients through an account at a CSD or at another custodian. Both act as the account servicer in `semt`.
- **ISIN.** The International Securities Identification Number is the 12-character code, defined by ISO 6166, that identifies a security. A `semt` holdings statement lists one balance per ISIN.
- **Pending and alleged transactions.** A settlement transaction is pending until the CSD settles it, and an allegement is a counterparty's instruction against the account that the owner has not yet matched with its own. The [sese article]({{site.url_complet}}/2026/07/17/iso20022-securities-settlement-sese/) describes that lifecycle; `semt` reports its states.
- **CSDR.** The EU Central Securities Depositories Regulation sets the settlement-discipline regime whose cash penalties on settlement fails the `semt.044` report carries.
- **Abbreviated XML tags.** ISO 20022 XML element names are abbreviations of the business names in the standard's dictionary, such as `Pgntn` for pagination and `StmtGnlDtls` for statement general details; the article quotes a few of them.

## What semt is for

`semt` is the securities counterpart to the cash-reporting side of `camt`. Where `camt.053` states the balance and entries on a cash account, `semt` states the positions and movements on a **securities account**, the account a custodian or central securities depository (CSD) keeps on behalf of an owner. It is reporting and enquiry, not instruction: `semt` messages tell you the state of an account and answer questions about it, while the instructions that change that state live in the settlement area `sese`.

The account owner is typically an investor, a fund, or a broker; the account servicer is a custodian, a CSD, or a transfer agent. Between them, `semt` carries statements on a cycle and on demand, and lets the owner query specific positions and transactions.

## The families of semt

The forty-eight messages group into a handful of families around what they report or ask.

| Family | Representative messages | Purpose |
|--------|------------------------|---------|
| Holdings statements | `semt.002`, `semt.003`, `semt.024`, `semt.041` | Report positions held on an account |
| Transaction statements | `semt.017`, `semt.018`, `semt.019`, `semt.022`, `semt.044` | Report settled, pending, alleged, and penalised transactions |
| Intra-position movement | `semt.013`, `semt.014`, `semt.015`, `semt.016` | Move securities between sub-positions of one account |
| Investment fund | `semt.006`, `semt.007` | Report investment-fund transaction statements |
| Queries and responses | `semt.021`, `semt.025`, `semt.026`, `semt.030`, `semt.032` | Ask for statements, positions, and transaction detail |
| Housekeeping | `semt.001`, `semt.020`, `semt.023` | Reject, cancel, and signal end of process |

### Holdings statements

The centre of the area is the securities balance statement, which comes in two views of the same account. The **`semt.002` SecuritiesBalanceCustodyReport** is the custody view, listing what is held; the **`semt.003` SecuritiesBalanceAccountingReport** is the accounting view, adding valuation for book-keeping. The **`semt.024` TotalPortfolioValuationReport** rolls a portfolio up to a valuation, and the **`semt.041` SecuritiesBalanceTransparencyReport** (with its `semt.042` status advice) serves transparency reporting.

### Transaction statements

Alongside positions, five `semt` reports cover movements:

- the **`semt.017` SecuritiesTransactionPostingReport** lists settled transactions;
- the **`semt.018` SecuritiesTransactionPendingReport** lists those still to settle;
- the **`semt.019` SecuritiesSettlementTransactionAllegementReport** lists transactions a counterparty has alleged against the account;
- the **`semt.022` audit trail report** traces the history of a transaction;
- the **`semt.044` SecuritiesTransactionPenaltiesReport** reports settlement penalties, the cash charges levied on settlement fails under the CSDR settlement-discipline regime.

### The other families

- **Intra-position movement** (`semt.013` to `semt.016`, and the `semt.034` pending report) instructs and reports the movement of securities between sub-positions of a single account, for example blocking a holding as collateral or earmarking it, without the securities leaving the account.
- **Investment fund** statements (`semt.006`, `semt.007`) report the transactions on a fund position.
- **Queries and responses** form a large group: `semt.021` queries for a statement, `semt.025`/`semt.040` query and answer an account position, `semt.026`/`semt.027` a settlement transaction, `semt.030`/`semt.031` a conditions-modification request, and `semt.032`/`semt.033` a cancellation request. They let an owner pull exactly the slice of account state it needs.
- **Housekeeping** messages keep the traffic orderly: `semt.001` rejects a message that cannot be processed, `semt.020` advises a cancellation, and `semt.023` signals the end of a reporting process.

## Anatomy of a holdings statement

The `semt.002` custody balance report shows the shape the statements share.

![Blocks of a semt.002 custody balance report: pagination, statement general details, account owner and safekeeping account, a balance per ISIN with quantity, price and market value, then sub-balances such as blocked, pledged or on loan]({{site.url_complet}}/assets/article/finance/semt-holdings-report-concept.png)

It opens with two blocks:

- **pagination** (`Pgntn`), because a large portfolio's statement spans many pages;
- **statement general details** (`StmtGnlDtls`), giving the report identifier, the dates it covers, and its frequency.

It then identifies the **account owner** and the **safekeeping account**, and lists a **balance for each security**, keyed by ISIN, with the quantity held, a price, and a market value. Each security's balance can break down into **sub-balances** that classify part of the holding as available, blocked, pledged, on loan, or otherwise restricted.

That sub-balance detail is what makes the securities statement more than a list of quantities: it tells the owner not just how much it holds but how much of that it can use.

## Requesting and receiving statements

An owner receives `semt` statements on a reporting cycle set with its servicer, and can also pull them on demand.

![Sequence between account owner and account servicer: semt.021 statement query answered by semt.002, semt.017 and semt.018 reports, semt.044 penalties over the reporting cycle, or a semt.001 rejection]({{site.url_complet}}/assets/article/finance/semt-query-report-workflow.png)

A `semt.021` **SecuritiesStatementQuery** asks the servicer for a statement. The servicer returns the holdings in a `semt.002` custody balance report, the settled movements in a `semt.017` posting report, and the outstanding ones in a `semt.018` pending report. Across the cycle it also sends penalty reports (`semt.044`) where fails have been charged. If a query cannot be processed, the servicer answers with a `semt.001` **SecuritiesMessageRejection** rather than a statement.

## How semt links to sese

Reporting and settlement are two halves of one picture: `semt` reports what has happened to an account, while `sese` instructs what should happen. The securities management package reflects this by shipping four settlement messages, `sese.020` to `sese.023`. Statement entries point back to the settlement messages behind them:

- a transaction still to settle on a `semt.018` pending report has a `sese.023` settlement instruction behind it;
- an entry on a `semt.019` allegement report echoes the `sese.028` allegement raised in the settlement area.

Reading a `semt` statement often means following its entries back into the settlement messages that produced them.

## Conclusion

The `semt` business area is the custody world's reporting layer. Its forty-eight messages state what an account holds through the balance statements, what is moving through the transaction statements, what has been charged through the penalty report, and what an owner can query on demand, while the intra-position messages move securities between sub-positions without leaving the account. Its anchor is the securities balance statement, whose sub-balance detail distinguishes holdings that are free from those that are blocked, pledged, or on loan. Read next to the settlement area `sese` that it reports on and the cash-reporting area `camt` it parallels, `semt` completes the account-information picture for securities.

The diagram summarises the area: what the statements report, the sub-balance detail of the holdings statement, and the two neighbouring areas.

![Summary of semt: sese instructions reported in semt, camt as the cash parallel, and semt reporting holdings with sub-balances, transactions, penalties, on-demand queries and intra-position movements]({{site.url_complet}}/assets/article/finance/semt-conclusion-summary-concept.png)

![Mindmap of the semt area covering holdings statements, transaction statements, intra-position movement, investment fund statements, queries and responses, and housekeeping messages]({{site.url_complet}}/assets/article/finance/iso20022-securities-management-semt.png)

## Annex

### Key Terms

The table defines the terms the article uses for securities accounts, statements and their sub-balances.

| Term | Definition |
|------|------------|
| **semt** | The ISO 20022 securities management business area: the reporting and querying layer for securities accounts, across forty-eight messages. |
| **Securities account** | The account a custodian or CSD keeps on behalf of an owner, recording the securities positions being reported. |
| **Custody balance report (`semt.002`)** | The holdings statement listing the securities held on an account, keyed by ISIN with quantity and value. |
| **Accounting balance report (`semt.003`)** | The accounting view of holdings, adding valuation for book-keeping. |
| **Sub-balance** | A classification of part of a holding as available, blocked, pledged, on loan, or otherwise restricted. |
| **Transaction posting report (`semt.017`)** | The statement of settled transactions on an account. |
| **Pending report (`semt.018`)** | The statement of transactions still to settle. |
| **Allegement report (`semt.019`)** | The report of transactions a counterparty has alleged against the account. |
| **Penalties report (`semt.044`)** | The report of cash penalties charged on settlement fails under the CSDR settlement-discipline regime. |
| **Intra-position movement** | The movement of securities between sub-positions of a single account, such as blocking for collateral, without the securities leaving the account. |

## Frequently Asked Questions

**Q: How does semt relate to camt?**

They are the two account-reporting areas of ISO 20022, one for securities and one for cash. `camt` reports the balance and entries on a cash account; `semt` reports the positions and movements on a securities account. The parallel is close: `camt.053` is a cash statement, and `semt.002` is a securities holdings statement. A treasury or custody operation typically consumes both, `camt` to know its cash and `semt` to know its securities.

**Q: What is the difference between the custody and accounting balance reports?**

Both report the same account's holdings, but from different angles. The `semt.002` custody balance report is the custody view: what securities are held and in what quantity. The `semt.003` accounting balance report is the accounting view: it adds the valuation needed for book-keeping. An operations team reconciling positions uses the custody view, while a function that must value the book uses the accounting view.

**Q: Why do securities balances have sub-balances?**

Because owning a security and being able to use it are not the same thing. Part of a holding may be blocked, pledged as collateral, on loan, or otherwise restricted, and the owner needs to know how much is free to deliver or sell.

The sub-balance detail on a `semt` statement classifies the holding into these categories, so the statement reports not just the total quantity but the usable quantity. This is the main way a securities statement is richer than a simple list of positions.

**Q: What does the semt.044 penalties report cover, and why does it exist?**

It reports the cash penalties charged when securities transactions fail to settle on time. Under the CSDR settlement-discipline regime, settlement fails attract daily penalties, and those charges have to be reported to the parties involved. The `semt.044` SecuritiesTransactionPenaltiesReport is the message that carries them, so an account owner can see which of its transactions were penalised and by how much. Its presence in `semt` reflects how regulation drove new reporting obligations into the standard.

**Q: If semt is about reporting, why does its package include sese messages?**

Because reporting and settlement describe the same transactions from two sides, and the package bundles the settlement messages a reporting user most needs to cross-reference. `semt` tells you what has happened to an account; the `sese` messages instruct what should happen.

A pending transaction on a `semt.018` report corresponds to a `sese.023` settlement instruction, and a `semt.019` allegement report echoes a `sese.028` allegement. Including a few `sese` messages alongside `semt` makes it easier to follow a reported entry back to the instruction that created it.

**Q: How does an account owner get exactly the information it wants from semt?**

Through the query family. Rather than only receiving scheduled statements, an owner can send targeted queries: `semt.021` for a statement, `semt.025` for an account position, `semt.026` for a settlement transaction, and others for conditions-modification and cancellation requests, each answered by a matching response. This lets the owner pull the precise slice of account state it needs on demand, and the servicer answers with the relevant statement or a `semt.001` rejection if the query cannot be processed.

## Gaps

These points are not settled by the article or its cited sources and should be checked before relying on it.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The article counts forty-eight `semt` messages but names 29 message numbers (`semt.001` to `semt.003`, `006`, `007`, `013` to `027`, `030` to `034`, `040` to `042` and `044`). On 2026-12-29 the catalogue lists 48 `semt` entries for 33 numbers: `semt.013` to `semt.022` each come in a `.001` and a `.002` variant, and `semt.001` to `semt.003` in more than one version. The four numbers the article leaves out are `semt.004` CustodyStatementOfHoldingsCancellation and `semt.005` AccountingStatementOfHoldingsCancellation (holdings statements) and `semt.028`/`semt.029` IntraPositionMovementQuery and QueryResponse (intra-position movement). The set also lists `sese.020` to `sese.023`. | A reader comparing the count with the families may look for twenty missing messages. | ISO 20022 Registration Authority, [ISO 20022 Message Definitions](https://www.iso20022.org/iso-20022-message-definitions?page=1), `semt` set (undated, accessed 2026-12-29). |
| The query family pairs messages by role without giving their full names. The catalogue names `semt.025` SecuritiesAccountPositionQuery and `semt.040` SecuritiesAccountPositionResponse; `semt.030` SecuritiesSettlementConditionsModificationRequestQuery and `semt.031` SecuritiesSettlementConditionsModificationRequestReport (a query about modification requests and its report); `semt.032`/`semt.033` SecuritiesTransactionCancellationRequestQuery and Report. The 4CBs submitted `semt.025` to `semt.034`, `semt.040` and `semt.044`, which explains the non-adjacent numbers of the position pair. | A reader cannot tell from the article which of each pair is the query and which the response. | ISO 20022 Registration Authority, [ISO 20022 Message Definitions](https://www.iso20022.org/iso-20022-message-definitions?page=1), `semt` set (undated, accessed 2026-12-29). |
| The article names messages without their variant and version. | Block names and sub-balance codes can change between versions, so a reader cannot tell which release the anatomy follows. | ISO 20022 Registration Authority, [ISO 20022 Message Definitions](https://www.iso20022.org/iso-20022-message-definitions?page=1), `semt` set (undated, accessed 2026-12-29): `semt.002` is listed as SecuritiesBalanceCustodyReportV12 (with V11 in the `.002` variant), `semt.044` as V01. |
| The statement that the securities management package ships with `sese.020` to `sese.023` gives no download name or date. On 2026-12-29 the catalogue lists the `.001` variants of `sese.020` to `sese.023` (`sese.023.001.13` SecuritiesSettlementTransactionInstruction among them) in the `semt` message set; the download package itself was not opened. | Package contents change between releases. | ISO 20022 Registration Authority, [ISO 20022 Message Definitions](https://www.iso20022.org/iso-20022-message-definitions?page=1), `semt` set (undated, accessed 2026-12-29). |
| The CSDR penalty regime is cited only through the [ESMA settlement page](https://www.esma.europa.eu/policy-activities/post-trading/settlement), not through the Regulation itself. | How penalties are computed and reported, which `semt.044` carries, is not shown in the article. | [Regulation (EU) No 909/2014](https://eur-lex.europa.eu/eli/reg/2014/909/oj) of 23 July 2014 on improving securities settlement in the EU and on central securities depositories (OJ L 257, 28 August 2014, accessed 2026-12-29), as amended by [Regulation (EU) 2023/2845](https://eur-lex.europa.eu/eli/reg/2023/2845/oj) of 13 December 2023 (accessed 2026-12-29). The penalty computation in the settlement-discipline technical standards was not read. |
| `semt.041` is said to serve "transparency reporting" without naming the regime or the recipient. The catalogue names it SecuritiesBalanceTransparencyReport, with `semt.042` its status advice, both submitted by Clearstream; the regime is not stated there. | The purpose of the balance transparency report stays unclear. | The `semt.041` and `semt.042` definitions in the [ISO 20022 catalogue](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1). |
| The prerequisites (CSD and custodian, ISIN and ISO 6166, CSDR, the XML abbreviation convention) are recalled from general knowledge. The CSD and custodian bullet matches the [CPMI glossary](https://www.bis.org/committees/cpmi/glossary) (BIS, accessed 2026-12-29); the CSDR title is confirmed by the EUR-Lex link above; ISIN and the abbreviation convention were not checked. | A wrong background definition would mislead the reader before the body starts. | ISO 6166 for the ISIN, and the CSDR text named above. |

## References

- [ISO 20022 message definitions catalogue and downloads](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1)
- [ISO 20022 securities messages](https://www.iso20022.org/securities)
- [SWIFT — ISO 20022 for financial institutions](https://www.swift.com/standards/iso-20022)
- [ESMA — CSDR settlement discipline and penalties](https://www.esma.europa.eu/policy-activities/post-trading/settlement)
- [Business Application Header (head.001) specification](https://www.iso20022.org/catalogue-messages/additional-content-messages/business-application-header)
- [Claude Code](https://claude.com/product/claude-code)

### Related articles

- [Becoming a CASP Under MiCA — Authorisation, Capital and Custody Obligations (Title V)]({{site.url_complet}}/2026/09/17/mica-casp-authorisation-capital-custody/)
- [Tokenised Money Market Funds in the EU — What Regulation 2017/1131 Requires of an On-Chain Share Class]({{site.url_complet}}/2026/10/01/tokenised-money-market-funds-eu-mmf-regulation/)
