---
layout: post
title: "ISO 20022 for Reference Data — The reda Message Set"
date:   2026-07-17
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: network programmation ISO20022
tags: iso20022 reference-data reda securities ssi calendar
series: iso20022
series_order: 25
description: "ISO 20022's reda business area: the messages that create, maintain, query and report the static data behind transactions, from securities and parties to SSIs."
image: /assets/article/finance/iso20022-reference-data-reda.png
isMath: false
---



Every transaction relies on data that does not change with the transaction: what a security is, who a party is, which account it settles to, where to send the cash. This is **reference data**, the static backdrop against which the moving parts operate, and ISO 20022 gives it a business area, `reda`. It is a large and varied area, sixty-three messages, because reference data covers many domains. This article organises them into families, describes the create-maintain-query-report pattern they share, and shows why getting reference data right underpins everything else.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes the general layout of ISO 20022 and a few post-trade notions that it uses without explaining them.

- **ISO 20022 message identifiers.** A message such as `reda.006` is named by its business area and its number, followed in the full identifier by a variant and a version; the four-letter prefix groups the messages of one area. The series overview, [ISO 20022 — A Map of the Financial Messaging Standard]({{site.url_complet}}/2026/07/17/iso20022-standard-overview/), explains the identifier and the map of business areas.
- **Business Application Header.** A business message can travel with a separate header document, `head.001`, where the community using it has agreed to; the header carries the sender, the receiver and the message identifiers, so that it can be routed without reading the payload.
- **Central securities depository (CSD).** A CSD holds securities in book-entry form in accounts and settles transfers between those accounts. The securities, party and securities-account families described below are the static data such a system needs; TARGET2-Securities (T2S), the Eurosystem settlement platform cited in the References, is one such system.
- **CSD links.** A link between two CSDs lets a security issued in one be held and settled through the other, so the link itself is a fact that both sides must record the same way.
- **Collateral eligibility.** A collateral taker accepts only some securities as collateral and values each one after a haircut; the list of eligible securities and their collateral values are reference data that the collateral process reads.
- **Golden source.** The single authoritative copy of a reference-data record, kept by one maintainer (an issuer, a CSD or a numbering agency) and distributed to everyone else; the first figure below uses the term.

## What reda is for

`reda` carries the **static data** that transactions depend on. A settlement instruction names a security, an account, and a set of parties; a payment names a creditor and where to route it. None of that information is created by the transaction; it is looked up. Reference data is the authoritative record of those entities, and `reda` is how it is created, changed, queried, and distributed between the parties that maintain it and the parties that consume it.

![A golden source (issuer, CSD or numbering agency) creates, maintains and deletes securities, party, account and SSI records, which are reported to the participants that consume them]({{site.url_complet}}/assets/article/finance/reda-golden-source-concept.png)

The value of a standard here is a single source of truth. When many participants must agree on what an instrument is or where a counterparty settles, a shared, structured record prevents the mismatches that cause failed transactions.

## The families of reda

The sixty-three messages group by the kind of reference data they manage.

| Family | Representative messages | What it covers |
|--------|------------------------|----------------|
| Prices | `reda.001`, `reda.004` | Security and fund prices |
| Securities | `reda.006`, `reda.007`, `reda.012` | Instrument reference data |
| Parties | `reda.014`, `reda.017`, `reda.022` | Party (entity) reference data |
| Securities accounts | `reda.018`, `reda.021`, `reda.023` | Account reference data |
| Collateral and eligibility | `reda.024`, `reda.025`, `reda.027` | Collateral values and eligibility |
| Links | `reda.045`, `reda.049` | CSD and account links |
| Standing settlement instructions | `reda.056` to `reda.059` | Where a party settles |
| Netting and calendars | `reda.060`, `reda.064` | Cut-offs and business calendars |
| Request to pay enrolment | `reda.066` to `reda.073` | Creditor enrolment and debtor activation |

The **securities**, **party**, and **securities account** families form the core, and are the static-data backbone of a settlement system such as a central securities depository. The **collateral and eligibility**, **links**, and **standing settlement instruction** families support settlement and collateral operations. The remaining families, prices, calendars, netting cut-offs, and request-to-pay enrolment, cover more specific reference needs.

## The create-maintain-query-report pattern

Most `reda` families follow the same lifecycle for a piece of reference data, built from a small set of verbs.

![Sequence in which a data maintainer creates a security with reda.006, gets a status advice, consumers receive an activity advice, query with reda.010 and get a reda.012 report, then the record is changed with reda.007]({{site.url_complet}}/assets/article/finance/reda-security-lifecycle-workflow.png)

Taking securities as the example:

- a maintainer creates the instrument with a `reda.006` **SecurityCreationRequest** and receives a `reda.008` **SecurityCreationStatusAdvice**;
- consumers are told of the change through a `reda.009` **SecurityActivityAdvice**;
- a consumer that needs the current record sends a `reda.010` **SecurityQuery** and receives a `reda.012` **SecurityReport**;
- later changes are made with a `reda.007` **SecurityMaintenanceRequest** and a `reda.029` status advice, or the record is removed with a `reda.013` deletion request.

The party and account families mirror this shape with their own create, modify, delete, query, report, and activity messages, and both add **audit-trail** queries and reports (`reda.033`, `reda.036`, `reda.042`) so a full history of changes can be retrieved. This uniform create-maintain-query-report pattern is what makes a large area navigable: learn it once and it applies across the domains.

## Two notable families

Two families are worth singling out because they reach beyond the securities world.

**Standing settlement instructions.** A standing settlement instruction (SSI) records, in advance, where a party wants a given kind of transaction settled: the accounts and agents for its cash and securities. The `reda.056` **StandingSettlementInstruction**, with its deletion, cancellation, and status-advice companions, is how SSIs are published and maintained, so that a counterparty always knows where to deliver without asking each time.

**Request to pay enrolment.** The `reda.066` to `reda.073` messages support request-to-pay schemes, in which a payee asks a payer to authorise a payment. They handle the reference-data setup of that service: enrolling a creditor with `reda.066` and activating a debtor with `reda.070`, with amendment, cancellation, and status messages. It is an example of reference data underpinning a payment service rather than a securities one.

## Conclusion

The `reda` business area manages the static data that transactions rely on, and the other areas look up their facts in it.

- **Scope.** Its sixty-three messages cover securities, parties and accounts at the core, extended by collateral eligibility, CSD and account links, standing settlement instructions, prices, calendars, netting cut-offs and request-to-pay enrolment.
- **One lifecycle.** Most families follow one create-maintain-query-report pattern, with activity advices and audit trails, so a single lifecycle applies across many domains.
- **Beyond securities.** Standing settlement instructions tell a counterparty where to deliver without asking each time, and request-to-pay enrolment shows reference data underpinning a payment service.
- **Dependency.** A settlement instruction, a collateral movement or a payment is only as correct as the reference data behind it.

The diagram summarises these claims: a maintainer runs the shared lifecycle over the reference-data families, and the transactions of the other areas read the result.

![A maintainer creates, maintains or deletes records in the core, support and specific reda families, and activity advices, queries and reports carry them to settlement instructions, collateral movements and payments]({{site.url_complet}}/assets/article/finance/2026-07-17-iso20022-reference-data-reda-conclusion.png)

![Mindmap of the ISO 20022 reda area covering prices, securities, parties, securities accounts, collateral and eligibility, links, standing settlement instructions, netting cut-offs, calendars and request-to-pay enrolment]({{site.url_complet}}/assets/article/finance/iso20022-reference-data-reda.png)

## Annex

### Key Terms

The table defines the terms the article relies on, from reference data in general to the `reda` families and their lifecycle.

| Term | Definition |
|------|------------|
| **reda** | The ISO 20022 reference data business area, managing the static data behind transactions across sixty-three messages. |
| **Reference data** | The static, authoritative data that transactions look up rather than create, such as instruments, parties, and accounts. |
| **Security reference data** | The instrument data (identifiers, terms) created and maintained through `reda.006`, `reda.007`, and reported by `reda.012`. |
| **Party reference data** | The entity data for counterparties and institutions, managed through the `reda.014` family. |
| **Securities account reference data** | The account data managed through the `reda.018` family. |
| **Standing settlement instruction (SSI)** | A pre-recorded instruction (`reda.056`) stating where a party settles a given kind of transaction. |
| **Create-maintain-query-report** | The common lifecycle pattern: create a record, maintain it, query the current state, and report it, with activity advices and audit trails. |
| **Audit trail** | The retrievable history of changes to a reference-data record, via queries and reports such as `reda.033` and `reda.042`. |
| **Calendar** | The business-calendar reference data managed by `reda.064` and `reda.065`. |
| **Request to pay enrolment** | The reference-data setup of a request-to-pay service, enrolling creditors and activating debtors through `reda.066` to `reda.073`. |

## Frequently Asked Questions

**Q: What is reference data, and why does it need its own area?**

Reference data is the static, authoritative information that transactions rely on but do not create: what a security is, who a counterparty is, which account it uses, where its cash and securities settle. A transaction looks this up rather than carrying it fresh each time.

It needs its own area because keeping that data correct and shared is a distinct job from processing transactions, and because many participants must agree on the same facts. `reda` provides the messages to create, maintain, query, and distribute reference data so that everyone works from the same record.

**Q: What is the create-maintain-query-report pattern?**

It is the common lifecycle most `reda` families follow for a piece of reference data. For a security:

- a maintainer creates the record with `reda.006` and gets a status advice;
- consumers are notified through an activity advice;
- a consumer queries the current state with `reda.010` and receives a report, `reda.012`;
- later the record is maintained with `reda.007` or deleted with `reda.013`.

The party and account families repeat this shape with their own messages. Because the pattern is uniform, understanding it once lets you navigate the whole area rather than learning each family from scratch.

**Q: What is a standing settlement instruction, and why publish it as reference data?**

A standing settlement instruction (SSI) records in advance where a party wants a given kind of transaction settled: the cash and securities accounts and agents to use.

Publishing it as reference data, through `reda.056` and its companions, means a counterparty can look up where to deliver without asking each time a trade is done. This avoids errors and delays: instead of exchanging settlement details per transaction, parties rely on a maintained, authoritative SSI record. It is a good example of reference data preventing the mismatches that cause settlement fails.

**Q: Why do the party and account families include audit-trail messages?**

Because changes to reference data have consequences, and who changed what, and when, must be reconstructable. The audit-trail queries and reports, such as `reda.033` for securities and `reda.042` for parties, let a participant retrieve the full history of changes to a record.

This matters for control and for investigating problems: if a settlement failed because an account detail was wrong, the audit trail shows when and how that detail changed. Reference data is authoritative, so its history has to be auditable.

**Q: Why does a reference-data area include request-to-pay enrolment?**

Because a request-to-pay service, in which a payee asks a payer to approve a payment, needs its participants and their preferences set up in advance, and that setup is reference data.

The `reda.066` to `reda.073` messages enrol a creditor and activate a debtor, with amendment, cancellation, and status messages. It sits in `reda` because it is about establishing the static enrolment behind the service rather than processing individual payment requests. It shows that reference data underpins payment services as much as securities ones.

## Gaps

The points below are not settled by the article or its cited sources, and are worth checking before relying on a message number or a count.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The count of sixty-three messages | The count depends on the catalogue release, and the article does not say which release it was taken from. On 2026-12-29 the catalogue's `reda` set holds 66 messages, and `reda.074` TripartyCollateralUnilateralRemovalRequest is filed with `colr`, 67 in all. | ISO 20022 Registration Authority, [ISO 20022 Message Definitions](https://www.iso20022.org/iso-20022-message-definitions), `reda` set (undated, accessed 2026-12-29). |
| The audit-trail message numbers | The body lists `reda.033` with the party and account audit trails. The catalogue names `reda.033` SecuritiesAuditTrailQuery, a securities audit trail, as the FAQ and the Key Terms say; `reda.036`/`037` are the securities-account audit trail and `reda.042`/`043` the party audit trail, as in the mindmap. The catalogue also has a cash-account audit trail, `reda.039`/`040`, which the article does not name. | ISO 20022 Registration Authority, [ISO 20022 Message Definitions](https://www.iso20022.org/iso-20022-message-definitions), `reda` set (undated, accessed 2026-12-29). |
| `reda.004` in the prices family | The families table files `reda.004` under prices. The catalogue names it FundReferenceDataReportV07, as the mindmap does; the price messages are `reda.001` PriceReport and `reda.002` PriceReportCancellation. | ISO 20022 Registration Authority, [ISO 20022 Message Definitions](https://www.iso20022.org/iso-20022-message-definitions), `reda` set (undated, accessed 2026-12-29). |
| The securities lifecycle numbers (`reda.006` to `reda.013`, `reda.029`) | They are not tied to a cited Message Definition Report. Each number and name matches the catalogue on 2026-12-29; the versions (all 01) are not given in the article. | ISO 20022 Registration Authority, [ISO 20022 Message Definitions](https://www.iso20022.org/iso-20022-message-definitions), `reda` set (undated, accessed 2026-12-29). |
| The request-to-pay scheme behind `reda.066` to `reda.073` | The article names no scheme or infrastructure that uses the enrolment messages, so their deployment is not shown. The catalogue gives EPC as their submitter. | Read the scope section of the request-to-pay enrolment Message Definition Report in the catalogue; it was not opened for this article. |
| Which `reda` messages T2S uses | The References cite the ECB's T2S page, but the article does not say which `reda` messages the platform exchanges. | Read the T2S User Detailed Functional Specifications, reached from the [ECB TARGET2-Securities page](https://www.ecb.europa.eu/paym/target/t2s/html/index.en.html); not opened for this article. |
| The background in "What you need to know first" | The bullets come from general knowledge. The CSD bullet and the haircut in the collateral-eligibility bullet match the CPMI glossary; the T2S, CSD-link and golden-source statements have no cited source. | [CPMI glossary](https://www.bis.org/committees/cpmi/glossary) (BIS, accessed 2026-12-29); the T2S documentation linked from the [ECB TARGET2-Securities page](https://www.ecb.europa.eu/paym/target/t2s/html/index.en.html) for the others. |

## References

- [ISO 20022 message definitions catalogue and downloads](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1)
- [ISO 20022 reference data messages](https://www.iso20022.org/securities)
- [ECB — TARGET2-Securities (T2S) reference data](https://www.ecb.europa.eu/paym/target/t2s/html/index.en.html)
- [SWIFT — ISO 20022 for financial institutions](https://www.swift.com/standards/iso-20022)
- [Business Application Header (head.001) specification](https://www.iso20022.org/catalogue-messages/additional-content-messages/business-application-header)
- [Claude Code](https://claude.com/product/claude-code)

### Related articles

- [How to build a blockchain oracle]({{site.url_complet}}/2024/04/16/build-blockchain-oracle/)
- [Tokenised Money Market Funds in the EU — What Regulation 2017/1131 Requires of an On-Chain Share Class]({{site.url_complet}}/2026/10/01/tokenised-money-market-funds-eu-mmf-regulation/)
