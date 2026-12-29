---
layout: post
title: "ISO 20022 for Trade Services Management — The tsmt Message Set"
date:   2026-07-17
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: network programmation ISO20022
tags: iso20022 trade-finance bpo tsmt baseline matching
series: iso20022
series_order: 13
description: How ISO 20022 tsmt modelled the Bank Payment Obligation, from baseline submission and data set matching to status reports, and why it saw limited use.
image: /assets/article/finance/iso20022-trade-services-management-tsmt.png
isMath: false
---



Between the open-account trade where a buyer simply pays later and the letter of credit where a bank guarantees payment against documents sits a middle option: the **Bank Payment Obligation (BPO)**, an irrevocable promise by one bank to another to pay once trade data is matched by a machine rather than checked by hand. ISO 20022 modelled the BPO and its matching in the `tsmt` business area: **trade services management**. This article covers the fifty-two `tsmt` messages, the baseline-and-matching mechanism at their core, and the history that makes this area a cautionary tale as much as a technical one.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes the basics of ISO 20022 and of international trade, and recalls the following points before it starts.

- **ISO 20022 message names.** Every message is identified as `area.number.variant.version`, and the four-letter prefix (`tsmt` here) names its business area. The article cites messages by area and number only. [ISO 20022 — A Map of the Financial Messaging Standard]({{site.url_complet}}/2026/07/17/iso20022-standard-overview/) explains the identifier and places `tsmt` among the other business areas.
- **Letter of credit.** A letter of credit is a bank's undertaking to pay the seller once the seller presents documents that comply with the credit's terms, and bank staff examine those documents by hand. The BPO keeps a bank's undertaking and replaces that examination with data matching.
- **Open-account trade.** The seller ships and invoices, and the buyer pays later with no bank undertaking, so the seller carries the risk that the buyer does not pay. The BPO sits between this and the letter of credit.
- **Trade data sets.** A shipment produces a purchase order, a commercial invoice, a transport document and, where the deal requires it, an insurance document. A BPO exchanges their content as structured data instead of paper.
- **Matching by a central service.** Two parties each send their own record of the same transaction to a third service, which compares them field by field and reports whether they agree. `tsmt` applies this to trade data, with the Trade Services Utility as the service.
- **ICC rules.** The International Chamber of Commerce publishes uniform rules that banks and traders adopt by reference in their contracts. URBPO 750 is the set written for the BPO.

## What tsmt was for

`tsmt` supported the **Trade Services Utility (TSU)** and the Bank Payment Obligation. The idea was to automate what a letter of credit does manually. In a letter of credit, a bank pays the seller once it checks paper documents against the credit's terms. The BPO replaces that manual document check with **electronic data matching**: the buyer's and seller's banks agree a **baseline** of expected trade data, then submit the actual purchase order, invoice, transport and insurance data to a matching engine, and the payment obligation becomes due when the data matches.

![Diagram of the BPO model: the buyer's bank and the seller's bank each send a tsmt.019 baseline to the matching engine, which answers with a tsmt.010 match report, then the seller's bank sends a tsmt.014 data set and the engine reports the result in a tsmt.013]({{site.url_complet}}/assets/article/finance/tsmt-bpo-concept.png)

There are three participants:

- the buyer's bank, which takes on the obligation;
- the seller's bank, which receives it;
- a **transaction matching application** that compares the submitted data against the baseline.

The BPO itself is governed by the ICC's Uniform Rules for Bank Payment Obligations (URBPO 750).

## The tsmt message catalogue

The fifty-two messages support the phases of a BPO transaction: establishing the baseline, matching data sets against it, managing the transaction's status, and reporting throughout.

| Group | Representative messages | Purpose |
|-------|------------------------|---------|
| Baseline | `tsmt.019`, `tsmt.010`, `tsmt.011`, `tsmt.009` | Establish, match, report, and amend the baseline |
| Data set matching | `tsmt.014`, `tsmt.013`, `tsmt.020`, `tsmt.022` | Submit and match commercial data, accept or reject mismatches |
| Status management | `tsmt.025`, `tsmt.026`, `tsmt.031` to `tsmt.036`, `tsmt.040` | Change and extend the transaction's status |
| Reports | `tsmt.002`, `tsmt.041`, `tsmt.018`, `tsmt.015` | Activity, transaction, push-through, and delta reports |
| Amendment | `tsmt.005` to `tsmt.008` | Accept or reject amendments |
| Other | `tsmt.044`, `tsmt.049`, `tsmt.053` | Intent to pay, role acceptance, invoice reconciliation |

The **baseline** is the anchor. The `tsmt.019` **InitialBaselineSubmission** carries a submission identifier, a submitter reference, and the baseline itself, which frames the expected transaction. The matching engine compares the two banks' submissions and issues a `tsmt.010` **BaselineMatchReport**; once matched, the baseline is established and the BPO exists. The **data set matching** group then carries the actual commercial data: a `tsmt.014` **DataSetSubmission** presents invoice, transport, or insurance data, and a `tsmt.013` **DataSetMatchReport** states whether it matches the baseline, with mismatch-acceptance and rejection messages to resolve differences. The **status** and **report** groups track and communicate where a transaction stands.

## How a BPO transaction works

The core flow is baseline establishment followed by data matching.

![Sequence diagram: both banks submit a baseline, the matching engine reports a match and the BPO is established, the seller's bank submits a data set, and the buyer's bank answers the match report with a status change when the data matches or a mismatch rejection when it does not]({{site.url_complet}}/assets/article/finance/tsmt-baseline-matching-workflow.png)

**Establish the baseline.** The buyer's bank and the seller's bank each submit their view of the expected transaction with a `tsmt.019` **InitialBaselineSubmission**. The matching engine compares them and returns a `tsmt.010` **BaselineMatchReport** to both. When they match, the baseline is established and the Bank Payment Obligation comes into being: the buyer's bank is now conditionally obliged to pay.

**Match the data.** As the trade progresses, the seller ships the goods and its bank submits the commercial data, invoice, transport, insurance, with a `tsmt.014` **DataSetSubmission**. The engine checks it against the baseline and issues a `tsmt.013` **DataSetMatchReport**. If the data matches, the condition of the obligation is met and payment is due; the parties drive the transaction's status forward with `tsmt.025` **StatusChangeNotification** messages. If it does not, a `tsmt.022` **MisMatchRejection** or a `tsmt.020` acceptance resolves the difference. The whole exchange is data against data, with no human reading documents.

## Why this area is also a lesson

`tsmt` is technically complete and conceptually elegant, but its real-world history is instructive. The Bank Payment Obligation was launched with ICC backing and a SWIFT matching platform, yet it never achieved broad adoption: corporates and banks largely stayed with letters of credit and open-account trade, and SWIFT decommissioned the Trade Services Utility that hosted the matching in 2020. The messages remain a precise model of automated trade-data matching, but the instrument they served did not displace the practices it was designed to modernise.

That outcome echoes a theme seen elsewhere in ISO 20022: a clean, well-specified message set is necessary but not sufficient for adoption, which also needs the market to want the change. The BPO asked banks and corporates to trust data matching in place of document examination, and the incentive to switch proved too weak. `tsmt` is worth reading both as a model of how conditional, data-driven interbank obligations can be expressed, and as a reminder that standards succeed on economics as much as on design.

## Conclusion

The `tsmt` business area modelled the Bank Payment Obligation and the Trade Services Utility that supported it. Its fifty-two messages replace the manual document check of a letter of credit with electronic data matching:

- **Baseline.** The initiating bank submits the expected transaction with `tsmt.019`, and the counterparty bank answers with its own baseline in a `tsmt.012` re-submission; when the matching engine reports a match in `tsmt.010`, the baseline is established and the BPO exists.
- **Data set matching.** The seller's bank submits invoice, transport and insurance data with `tsmt.014`, and the engine reports in `tsmt.013` whether it matches the baseline; a match makes payment due, and mismatch acceptance or rejection messages resolve a difference.
- **Status and reports.** Status-change messages such as `tsmt.025` move the transaction forward, and activity, transaction and delta reports say where it stands.
- **Adoption.** The instrument saw limited uptake, and SWIFT retired the Trade Services Utility in 2020.

The area is therefore both a technical reference and a case study in why adoption needs more than a good standard. Read next to the trade services and trade services initiation areas, `tsmt` is the automated-matching chapter of ISO 20022's trade-finance story.

The diagram summarises the BPO chain from baseline to payment, and the adoption outcome.

![Summary diagram: the initiating bank submits a baseline with tsmt.019 and the counterparty bank answers with tsmt.012, a tsmt.010 match establishes the BPO, a tsmt.014 data set is matched in tsmt.013, a match makes payment due while a mismatch goes to acceptance or rejection, and the side note records that uptake was limited and SWIFT retired the TSU in 2020]({{site.url_complet}}/assets/article/finance/iso20022-trade-services-management-tsmt-conclusion.png)

![Mindmap summarising the ISO 20022 tsmt trade services management area]({{site.url_complet}}/assets/article/finance/iso20022-trade-services-management-tsmt.png)

## Annex

### Key Terms

The table defines the BPO and `tsmt` vocabulary used in the article.

| Term | Definition |
|------|------------|
| **tsmt** | The ISO 20022 trade services management business area, which modelled the Bank Payment Obligation and the Trade Services Utility across fifty-two messages. |
| **Bank Payment Obligation (BPO)** | An irrevocable conditional promise by one bank to another to pay once submitted trade data matches an agreed baseline. |
| **Trade Services Utility (TSU)** | The SWIFT matching platform that hosted BPO data matching, decommissioned in 2020. |
| **Baseline** | The agreed record of a transaction's expected data, established by matching the two banks' `tsmt.019` submissions. |
| **Initial baseline submission (`tsmt.019`)** | The message by which a bank submits its view of the expected transaction to the matching engine. |
| **Baseline match report (`tsmt.010`)** | The engine's report on whether the two banks' baseline submissions match. |
| **Data set submission (`tsmt.014`)** | The message carrying actual commercial data (invoice, transport, insurance) for matching against the baseline. |
| **Data set match report (`tsmt.013`)** | The engine's report on whether submitted data matches the baseline. |
| **Matching engine** | The transaction matching application that compares baseline submissions and data sets. |
| **URBPO 750** | The ICC Uniform Rules for Bank Payment Obligations that govern the BPO instrument. |

## Frequently Asked Questions

**Q: What is a Bank Payment Obligation, and how does it differ from a letter of credit?**

A Bank Payment Obligation (BPO) is an irrevocable promise by the buyer's bank to the seller's bank to pay once agreed trade data matches. It differs from a letter of credit in how the condition is checked: a letter of credit is settled when a bank manually examines paper documents against the credit's terms, whereas a BPO is settled when a matching engine electronically compares submitted data against an agreed baseline.

Both give the seller a bank's payment assurance; the BPO replaces document examination with automated data matching.

**Q: What is the baseline, and why does it matter?**

The baseline is the agreed record of what a transaction is expected to contain, established when the buyer's and seller's banks each submit their view with a `tsmt.019` message and the matching engine confirms they match.

It matters because it is the reference against which all later data is checked: once the baseline is established, the Bank Payment Obligation exists, and the submitted invoice, transport, and insurance data are matched against the baseline to determine whether payment is due. Without a matched baseline there is no obligation and nothing to match data against.

**Q: How does data set matching drive the payment?**

After the baseline is established, the seller's bank submits the actual commercial data with a `tsmt.014` DataSetSubmission, and the matching engine compares it against the baseline, reporting the result in a `tsmt.013` DataSetMatchReport.

If the data matches, the condition of the Bank Payment Obligation is satisfied and payment becomes due, with the parties advancing the transaction's status through `tsmt.025` notifications. If it does not match, mismatch acceptance or rejection messages resolve the difference. The payment is therefore driven by data agreement, not by a human checking documents.

**Q: Why did the BPO and the TSU not succeed?**

Because the market did not adopt them at scale. The Bank Payment Obligation asked banks and corporates to trust electronic data matching in place of the document examination they knew from letters of credit, and to change established processes, but the incentive to switch proved too weak: most trade stayed on letters of credit or open account.

SWIFT decommissioned the Trade Services Utility that hosted the matching in 2020. The messages remain a complete model of the mechanism, but the instrument they served did not displace the practices it aimed to modernise.

**Q: Is tsmt still worth studying given its limited adoption?**

Yes, for two reasons. First, it is a precise, self-contained model of how a conditional, data-driven interbank obligation can be expressed: baseline agreement, data matching, status management, and reporting. Those ideas recur wherever automated matching replaces manual checking.

Second, its history is a lesson that applies across standards: a clean, well-specified message set is necessary but not sufficient for adoption, which also depends on the market wanting the change. Reading `tsmt` teaches both the mechanism and the economics of why standards do or do not take hold.

## Gaps

The points below are not settled by the sources the article cites, or rest on background added from general knowledge, and are worth checking before relying on the article.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| The 2020 decommissioning of the Trade Services Utility is stated without a cited source. Trade press reported in April 2019 that SWIFT would switch the service off in December 2020, after a first date of March 2020, and described BPO take-up as lacklustre; no SWIFT notice was found to confirm the final date. | The date and the scope of the shutdown carry the article's adoption argument. | Eleanor Wragg, [Exclusive: Swift calls time on TSU](https://www.gtreview.com/news/global/exclusive-swift-calls-time-on-tsu/), Global Trade Review (2019-04-08, accessed 2026-12-29); a SWIFT announcement, not found. |
| The claim that the BPO never achieved broad adoption, and that the incentive to switch proved too weak, is not backed by figures or a cited study. | Without volumes or a market survey, the explanation for the outcome is an interpretation. | ICC or SWIFT material on BPO volumes and on the reasons given for the low uptake. |
| The article counts fifty-two messages but names only 28 of them by identifier. The count matches the catalogue on 2026-12-29: `tsmt.001` to `tsmt.036`, `tsmt.038`, `tsmt.040` to `tsmt.042` and `tsmt.044` to `tsmt.055`, with no `tsmt.037`, `tsmt.039` or `tsmt.043`. SWIFT submitted `tsmt.001` to `tsmt.052`; ASF submitted `tsmt.053` to `tsmt.055`. | A reader building a full message list needs the missing identifiers. | ISO 20022 Registration Authority, [ISO 20022 Message Definitions](https://www.iso20022.org/iso-20022-message-definitions?page=1), `tsmt` set (undated, accessed 2026-12-29). |
| The opening section lists purchase order data among the data submitted for matching. That is wrong: the purchasing-agreement data (line items, shipping details) is in the `tsmt.019` baseline, and `tsmt.014` DataSetSubmission carries commercial (invoice), transport, insurance, certificate and other-certificate data sets, compared against the baseline. The data set section is right, apart from leaving out the certificate data sets. | A reader may expect to submit a purchase order for matching. | ISO 20022 Registration Authority, standards repository, [InitialBaselineSubmissionV05](https://www.iso20022.org/standardsrepository/type/InitialBaselineSubmissionV05) and [DataSetSubmissionV05](https://www.iso20022.org/standardsrepository/type/DataSetSubmissionV05) (undated, accessed 2026-12-29). |
| The body, the Key Terms, the FAQ and the two figures say that both banks each send a `tsmt.019` baseline. The standard has only the initiator send `tsmt.019`; with a push-through instruction the matching application forwards it in a `tsmt.018` FullPushThroughReport, and the counterparty answers with a `tsmt.012` BaselineReSubmission so that the two baselines can match. With a lodge instruction the initiator's baseline is established without matching. | An implementer following the article would send the wrong message from the counterparty bank. | ISO 20022 Registration Authority, standards repository, [InitialBaselineSubmissionV05](https://www.iso20022.org/standardsrepository/type/InitialBaselineSubmissionV05) and [BaselineReSubmissionV05](https://www.iso20022.org/standardsrepository/type/BaselineReSubmissionV05), scope and usage (undated, accessed 2026-12-29). |
| The article does not say whether the `tsmt` messages remain in the ISO 20022 catalogue as maintained, frozen or withdrawn after the TSU closed. On 2026-12-29 all 52 are still in the current catalogue, not in the archive; whether they are still maintained was not found. | An implementer needs to know whether the schemas will still be updated. | The `tsmt` entries on the [ISO 20022 trade services messages](https://www.iso20022.org/trade-services) page. |
| The roles of `tsmt.044` intent to pay, `tsmt.049` role acceptance and `tsmt.053` invoice reconciliation are named in the catalogue table only. The catalogue names them IntentToPayNotification, RoleAndBaselineAcceptance and InvoicePaymentReconciliationAdvice. | These messages may change how and when the obligation becomes due. | The message definition reports for `tsmt.044`, `tsmt.049` and `tsmt.053`. |
| The URBPO 750 rules are cited through the ICC rules index page, not through the rules text. | The article's description of the obligation as irrevocable and conditional rests on those rules. | The ICC Uniform Rules for Bank Payment Obligations, from the [ICC rules and guidelines page](https://iccwbo.org/business-solutions/all-rules-guidelines/). |
| The prerequisites on letters of credit, open-account trade, trade documents and ICC rules come from general knowledge, not from the cited sources. | A background claim stated too broadly can mislead a reader new to trade finance. | A trade-finance reference, and the ICC rules for documentary credits for the letter-of-credit description. |

## References

- [ISO 20022 message definitions catalogue and downloads](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1)
- [ISO 20022 trade services messages](https://www.iso20022.org/trade-services)
- [ICC — Uniform Rules for Bank Payment Obligations (URBPO 750)](https://iccwbo.org/business-solutions/all-rules-guidelines/)
- [SWIFT — ISO 20022 for financial institutions](https://www.swift.com/standards/iso-20022)
- [Business Application Header (head.001) specification](https://www.iso20022.org/catalogue-messages/additional-content-messages/business-application-header)
- [Claude Code](https://claude.com/product/claude-code)

### Related articles

- [Canton Network — Architecture, Privacy Model, and Comparison with Ethereum, Railgun, Zcash, Zama fhEVM, and Besu]({{site.url_complet}}/2026/05/12/canton-network-architecture/)
