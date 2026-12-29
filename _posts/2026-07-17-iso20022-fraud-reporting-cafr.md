---
layout: post
title: "ISO 20022 for Card Fraud Reporting — The cafr Message Set"
date:   2026-07-17
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: network programmation ISO20022
tags: iso20022 cards fraud cafr payments security
series: iso20022
series_order: 21
description: "How the ISO 20022 cafr business area lets card parties report fraudulent transactions and agree their disposition through two request-and-response pairs."
image: /assets/article/finance/iso20022-fraud-reporting-cafr.png
isMath: false
---



Card fraud is a shared problem. When an issuer confirms that a transaction was fraudulent, that fact is useful to the acquirer, to the card scheme, and to the fraud-scoring systems that will judge the next transaction. Getting the information to move cleanly between organisations needs a common format, and ISO 20022 provides one in its `cafr` business area: **fraud reporting and disposition**. It is one of the smallest areas in the standard, just four messages, but it is built from the same card-message components as authorisation and clearing. This article covers what the four `cafr` messages are, how the reporting and disposition flows fit together, and what each message carries.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes the general structure of ISO 20022 and a few terms from card payments, recalled briefly here.

- **ISO 20022 message identifiers.** A message is named by its business area and number, such as `cafr.001`, followed in the full identifier by a variant and a version. The series overview, [ISO 20022 — A Map of the Financial Messaging Standard]({{site.url_complet}}/2026/07/17/iso20022-standard-overview/), explains the identifier and the business areas; this article cites the area and number only.
- **XML tag names.** ISO 20022 XML abbreviates each element name, so `RptdFrd` stands for reported fraud and `FrdlntTxData` for fraudulent transaction data. The names in parentheses in this article are those tags.
- **Authorisation and clearing.** The authorisation is the issuer's approval of a card payment when it is made; clearing is the later exchange of the final transaction details between acquirer and issuer. A fraud report points back to these records.
- **The acquirer-to-issuer area.** The ISO 20022 area that carries authorisation and clearing between acquirer and issuer is `cain`, covered in [ISO 20022 for Acquirer-to-Issuer Card Transactions — The cain Message Set]({{site.url_complet}}/2026/07/17/iso20022-acquirer-issuer-card-cain/). `cafr` uses the same header and protection model.
- **Fraud scoring.** A fraud-scoring system rates each new authorisation request for its likelihood of fraud, using features of the transaction and the history of confirmed fraud. Structured fraud reports are part of that history.
- **Encryption and message authentication.** Card data such as the primary account number, or PAN, is encrypted under keys the parties share, and a message authentication code (MAC), a keyed checksum, lets the receiver detect any change to a message. The site's [HMAC article]({{site.url_complet}}/2024/11/27/hmac/) explains one MAC construction.

## What cafr is for

The `cafr` area belongs to the ISO 20022 card family, the same group of standards that carries authorisation and clearing between acquirers and issuers. Where those messages move money, `cafr` moves *information about fraud*. Its job is to let one card party tell another that a transaction was fraudulent, and to let the parties agree on the disposition of that report, meaning the classification and the action taken.

Two things motivate a standard here rather than ad hoc files. First, fraud data is only valuable if it is structured: a scoring model needs to know the fraud type, the channel, the dates, and the exact transaction, not a free-text note. Second, fraud reporting often carries regulatory and scheme obligations, with issuers and acquirers required to report confirmed fraud into scheme databases within set windows. A machine-readable message with a published schema makes both the structure and the timeliness enforceable.

![The acquirer and the issuer send cafr.001 fraud reports to the card scheme or fraud system, which answers with cafr.002 and communicates the disposition through cafr.003 and cafr.004]({{site.url_complet}}/assets/article/finance/cafr-actors-concept.png)

The parties are the familiar ones from the four-corner card model: an **acquirer** on the merchant side, an **issuer** on the cardholder side, and often a **card scheme** or fraud system that collates reports and feeds shared databases. A report typically flows from the party that detected the fraud toward the scheme or the counterparty, and the disposition flows back.

## The four messages

The area is two request-and-response pairs. One pair reports the fraud; the other communicates its disposition.

| Identifier | Message | Role |
|------------|---------|------|
| `cafr.001` | FraudReportingInitiation | Report one or more fraudulent transactions |
| `cafr.002` | FraudReportingResponse | Acknowledge and respond to a fraud report |
| `cafr.003` | FraudDispositionInitiation | Communicate the disposition of reported fraud |
| `cafr.004` | FraudDispositionResponse | Acknowledge and respond to the disposition |

The split between *reporting* and *disposition* is the design decision worth understanding. Reporting is the act of flagging a transaction as fraudulent. Disposition is the subsequent agreement on what that report means and what happens because of it: whether the fraud is confirmed or dismissed, how it is classified, and what action follows. Keeping them in separate exchanges lets a report be filed immediately, while the disposition, which may depend on investigation, follows when it is known.

![Sequence between a reporting party and a receiving party: cafr.001 report and cafr.002 acknowledgement, then after investigation a cafr.003 disposition and its cafr.004 response]({{site.url_complet}}/assets/article/finance/cafr-reporting-disposition-workflow.png)

## What the messages carry

Every `cafr` message opens with the same header as the rest of the card family. Taking the fraud reporting initiation (`cafr.001`), its top-level structure is a header followed by two content blocks.

- **Header (`Hdr`, type `Header72`)** carries the message function and the routing and versioning data shared across the card messages, so a receiver can identify and dispatch the message before reading its body.
- **Reported fraud (`RptdFrd`)** describes the fraud itself: the classification and the reporting context, the party reporting it, and the relevant dates.
- **Fraudulent transaction data (`FrdlntTxData`)** identifies the transaction or transactions being flagged, tying the report back to the specific authorisation or clearing records that were fraudulent.

The disposition messages follow the same header-plus-content shape, with content describing the outcome rather than the initial report. Because these messages carry account and cardholder identifiers, they inherit the card family's data protection: sensitive fields such as the primary account number are carried in protected form, and messages are authenticated so a receiver can trust their origin. The exact cryptographic material is provisioned outside these messages, in the same way it is for the authorisation and clearing traffic.

## How a report and its disposition connect

A typical exchange runs in two stages. The detecting party sends a `cafr.001` FraudReportingInitiation naming the fraud and the transactions, and the receiver acknowledges with a `cafr.002` FraudReportingResponse. That closes the reporting stage: the fraud is now on record with the counterparty or scheme.

The disposition stage may follow immediately or after investigation. A `cafr.003` FraudDispositionInitiation communicates the agreed classification and any action taken, and a `cafr.004` FraudDispositionResponse acknowledges it. Depending on scheme rules, the disposition may be initiated by the party that received the original report or by the scheme that collated it. The two pairs are deliberately independent so that filing a report never has to wait on a decision that is not yet available.

## Conclusion

The `cafr` business area is a small, focused part of ISO 20022, but it addresses a real need: moving fraud information between card parties in a structured form that scoring systems and scheme databases can consume, and that regulatory and scheme reporting obligations can rely on. Its four messages form two pairs, one to report a fraudulent transaction and one to communicate the disposition of that report, each built on the same header and data-protection model as the authorisation and clearing messages it accompanies. Read alongside the acquirer-to-issuer transaction area, `cafr` is the part of the card standard that turns a confirmed fraud into shared, actionable data.

The diagram summarises the two message pairs, who sends them, where the reported data goes, and the envelope they share with the transaction messages.

![Summary of cafr: an acquirer or issuer files a report with an agent such as a processor through cafr.001 and cafr.002, the agent later sends the disposition back through cafr.003 and cafr.004 and feeds scoring systems and fraud databases, all on the shared card envelope]({{site.url_complet}}/assets/article/finance/cafr-conclusion-summary.png)

![Mindmap of the ISO 20022 cafr area covering its purpose, the actors, the reporting flow, the disposition flow, the message content and the security model]({{site.url_complet}}/assets/article/finance/iso20022-fraud-reporting-cafr.png)

## Annex

### Key Terms

The table defines the fraud-reporting and message vocabulary the article uses, from the parties to the schema elements.

| Term | Definition |
|------|------------|
| **cafr** | The ISO 20022 business area for card fraud reporting and disposition, comprising the four messages `cafr.001` to `cafr.004`. |
| **Fraud reporting** | The act of flagging one or more card transactions as fraudulent, carried by `cafr.001` and acknowledged by `cafr.002`. |
| **Disposition** | The agreed classification of a reported fraud and the action taken because of it, carried by `cafr.003` and acknowledged by `cafr.004`. |
| **Reported fraud (`RptdFrd`)** | The content block describing the fraud: its classification, the reporting party, and the relevant dates. |
| **Fraudulent transaction data (`FrdlntTxData`)** | The content block identifying the specific transactions being reported as fraudulent. |
| **Acquirer** | The card party on the merchant side of a transaction, one of the parties that reports or receives fraud information. |
| **Issuer** | The card party that issued the card and holds the cardholder's account, often the party that confirms a fraud. |
| **Card scheme** | The network that connects acquirers and issuers and that may collate fraud reports into shared databases. |
| **Header (`Hdr`)** | The `Header72` element opening every card-family message, carrying the message function and routing data. |
| **Protected data** | Sensitive fields such as the account number carried in encrypted form, so they are not exposed on the network. |

## Frequently Asked Questions

**Q: What is the difference between fraud reporting and fraud disposition?**

Reporting is flagging a transaction as fraudulent; disposition is the agreement on what that report means and what follows from it. A `cafr.001` FraudReportingInitiation says "this transaction was fraudulent" and records it with the counterparty or scheme. A `cafr.003` FraudDispositionInitiation communicates the resolution: how the fraud is classified and what action was taken. They are separate so a report can be filed at once while the disposition, which may need investigation, is sent when it is known.

**Q: Why are there only four messages in the cafr area?**

Because the area does one narrow job: exchanging fraud information, not preventing or authorising transactions. That job decomposes into exactly two request-and-response pairs, one for the report and one for the disposition. The heavier work of the card lifecycle, authorising and clearing transactions and handling disputes, lives in the acquirer-to-issuer area, so `cafr` does not need to duplicate it. A small, well-scoped area is a sign the standard has drawn its boundaries cleanly rather than a sign it is incomplete.

**Q: What does a cafr.001 message contain?**

Three parts:

- A header (`Hdr`, type `Header72`) carrying the message function and the routing and versioning data shared across the card messages.
- A reported-fraud block (`RptdFrd`) describing the fraud itself: its classification, the reporting party, and the relevant dates.
- A fraudulent-transaction-data block (`FrdlntTxData`) identifying the specific transactions being flagged, which ties the report back to the authorisation or clearing records that were fraudulent.

Together they let a receiver understand what kind of fraud occurred and exactly which transactions it applies to.

**Q: How does cafr protect the sensitive data it carries?**

It inherits the card family's protection model. Because a fraud report references account and cardholder identifiers, sensitive fields such as the primary account number are carried in protected, encrypted form rather than in the clear, and messages are authenticated so a receiver can trust their origin. The cryptographic keys that make this work are provisioned outside the `cafr` messages themselves, in the same way they are for the authorisation and clearing traffic that `cafr` accompanies.

**Q: Who initiates a fraud report, and who initiates the disposition?**

A report is initiated by the party that detected or confirmed the fraud, commonly the issuer, and sent toward the counterparty or the card scheme. The disposition can be initiated by the party that received the original report or by the scheme that collated it, depending on the scheme's rules. The `cafr` messages do not hard-code a single direction; they define the reporting and disposition exchanges and leave the routing to the operating rules of the network that uses them.

## Gaps

The points below are not settled by the article's sources, or rest on background added without a cited source.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| The schema versions of `cafr.001` to `cafr.004` are not named. On 2026-12-29 all four were at version 04, submitted by ISO TC68/SC9/TG1. | The element list described here may differ between versions. | The [ISO 20022 message definitions catalogue](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1). |
| The body and the FAQ describe `cafr.001` as a header and two content blocks. `cafr.001.001.04` has four mandatory elements: the header, `RptdFrd`, `FrdlntTxData` and a fraud transaction identification (`FraudTransactionIdentification`), plus about twenty optional ones such as the card, the cardholder, card-not-received details, protected data and a security trailer. | A reader building the message would miss a mandatory identifier. | ISO 20022 Registration Authority, [FraudReportingInitiationV04](https://www.iso20022.org/standardsrepository/type/FraudReportingInitiationV04), undated, accessed 2026-12-29. |
| The content of the disposition messages is described only as "the outcome". In `cafr.003` the outcome is a mandatory `FraudDispositionStatus` element, "the disposition of the previously submitted fraud reporting message", next to a reported-fraud block, the acquirer and the fraud transaction identification; its code values are not given. | An integrator needs the classification and action values to map a disposition to its own case system. | ISO 20022 Registration Authority, [FraudDispositionInitiationV04](https://www.iso20022.org/standardsrepository/type/FraudDispositionInitiationV04), undated, accessed 2026-12-29. |
| The article says a scoring model needs the fraud type, channel and dates, but does not show which `RptdFrd` sub-elements carry them. | The claim that the message is structured enough for scoring rests on those sub-elements. | Read the `RptdFrd` type in the `cafr.001` schema from the [ISO 20022 message definitions catalogue](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1). |
| The regulatory and scheme obligations to report confirmed fraud "within set windows" have no cited source. | A reader may rely on a reporting deadline the article does not name. | Find the scheme rule or regulation that sets the reporting window, or soften the sentence. |
| **The definitions give a usual direction.** The body and the FAQ say the disposition depends on scheme rules and that the messages do not set a direction. The definitions say a report is "usually" sent by a financial institution acting as acquirer or issuer to an agent (a processor), which answers with `cafr.002`, and the disposition is "usually" sent by the agent back to the acquirer or issuer, which answers with `cafr.004`. | The direction of each exchange decides who builds `cafr.001` and `cafr.003`. | ISO 20022 Registration Authority, [FraudReportingInitiationV04](https://www.iso20022.org/standardsrepository/type/FraudReportingInitiationV04), [FraudReportingResponseV04](https://www.iso20022.org/standardsrepository/type/FraudReportingResponseV04), [FraudDispositionInitiationV04](https://www.iso20022.org/standardsrepository/type/FraudDispositionInitiationV04) and [FraudDispositionResponseV04](https://www.iso20022.org/standardsrepository/type/FraudDispositionResponseV04), undated, accessed 2026-12-29. |
| The protection model is stated for the card family as a whole. In `cafr` it rests on two optional elements, `ProtectedData` (`EncryptedData2`) and a security trailer holding a MAC (`ContentInformationType41`), so a message may carry neither. | A reader cannot tell which fields are encrypted in practice and what the MAC covers. | ISO 20022 Registration Authority, [FraudReportingInitiationV04](https://www.iso20022.org/standardsrepository/type/FraudReportingInitiationV04), undated, accessed 2026-12-29. |
| The [nexo standards](https://www.nexo-standards.org/) reference is listed, but the catalogue names ISO TC68/SC9/TG1, not nexo, as the submitting organisation of the four `cafr` messages. | The link suggests a dependency the catalogue does not support. | ISO 20022 Registration Authority, [ISO 20022 Message Definitions](https://www.iso20022.org/iso-20022-message-definitions), undated, accessed 2026-12-29; the author may drop the reference. |
| The prerequisites (authorisation and clearing, fraud scoring, MAC) come from general knowledge. | Background facts added in a retrofit need the author's check. | Verify them against the [ISO 20022 card and payment messages](https://www.iso20022.org/payments) documentation. |

## References

- [ISO 20022 message definitions catalogue and downloads](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1)
- ISO 20022 Registration Authority, [FraudReportingInitiationV04](https://www.iso20022.org/standardsrepository/type/FraudReportingInitiationV04), message definition `cafr.001.001.04`, undated, accessed 2026-12-29
- ISO 20022 Registration Authority, [FraudDispositionInitiationV04](https://www.iso20022.org/standardsrepository/type/FraudDispositionInitiationV04), message definition `cafr.003.001.04`, undated, accessed 2026-12-29
- [ISO 20022 card and payment messages](https://www.iso20022.org/payments)
- [SWIFT — ISO 20022 for financial institutions](https://www.swift.com/standards/iso-20022)
- [nexo standards — card payment message specifications](https://www.nexo-standards.org/)
- [Claude Code](https://claude.com/product/claude-code)

### Related articles

- [PCI PTS HSM v4.0 — How Payment Hardware Security Modules Are Evaluated]({{site.url_complet}}/2026/07/20/pci-pts-hsm-security-requirements-v4/)
- [HMAC - Hash-Based Message Authentication Code]({{site.url_complet}}/2024/11/27/hmac/)
