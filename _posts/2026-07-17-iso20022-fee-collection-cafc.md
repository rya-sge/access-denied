---
layout: post
title: "ISO 20022 for Card Fee Collection — The cafc Message Set"
date:   2026-07-17
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: network programmation ISO20022
tags: iso20022 cards cafc fees acquirer issuer
series: iso20022
series_order: 22
description: "How the ISO 20022 cafc business area collects card scheme and service fees with one request-and-response pair on the card family's protected envelope."
image: /assets/article/finance/iso20022-fee-collection-cafc.png
isMath: false
---



Card transactions do not just move a purchase amount. Around every payment sits a set of fees: scheme fees, processing fees, and service charges that flow between the acquirer, the issuer, and the network that connects them. Collecting those fees is its own small process, and ISO 20022 gives it a dedicated business area, `cafc`: **fee collection**. It is one of the smallest areas covered in this series, just two messages, but its messages share the card-message structure used for authorisation and clearing. This article covers what the two `cafc` messages are, how they exchange, and what they carry.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes the general structure of ISO 20022 and a few terms from card payments, recalled briefly here.

- **ISO 20022 message identifiers.** A message is named by its business area and number, such as `cafc.001`, followed in the full identifier by a variant and a version. The series overview, [ISO 20022 — A Map of the Financial Messaging Standard]({{site.url_complet}}/2026/07/17/iso20022-standard-overview/), explains the identifier and the business areas; this article cites the area and number only.
- **XML tag names.** ISO 20022 XML abbreviates each element name, so `TxAmts` stands for transaction amounts and `Acqrr` for the acquirer. The names in parentheses in this article are those tags.
- **Acquirer, issuer and card scheme.** The acquirer is the merchant's bank, the issuer is the bank that issued the card, and the card scheme runs the network that routes messages between the many acquirers and issuers that belong to it.
- **Scheme and processing fees.** Besides the purchase amount, a card payment gives rise to charges: the scheme bills its members for using the network, and processors bill for the services they run. The `cafc` definition states its purpose more broadly: to claim or pay a miscellaneous service between financial institutions, with an effect on reconciliation totals but none on a cardholder account.
- **The acquirer-to-issuer area.** The ISO 20022 area that carries card authorisations and clearing between acquirer and issuer is `cain`, covered in [ISO 20022 for Acquirer-to-Issuer Card Transactions — The cain Message Set]({{site.url_complet}}/2026/07/17/iso20022-acquirer-issuer-card-cain/). `cafc` reuses its header and protection model.
- **Encryption and message authentication.** Sensitive card data is encrypted under keys the parties share, and a message authentication code (MAC), a keyed checksum, lets the receiver detect any change to a message. The site's [HMAC article]({{site.url_complet}}/2024/11/27/hmac/) explains one MAC construction.

## What cafc is for

The `cafc` area belongs to the ISO 20022 card family, alongside the acquirer-to-issuer transaction area and the fraud-reporting area. Where those carry purchases and fraud information, `cafc` carries the collection of **fees** between card parties: the amounts a scheme or processor charges an acquirer or issuer for its services, or that one party owes another under the card scheme's rules. Rather than bundle these charges into the transaction messages, the standard gives them their own exchange, so a fee can be collected, and accepted or rejected, on its own terms.

![Sequence of a fee collection: the collecting party (scheme or processor) sends a cafc.001 initiation and the charged party (acquirer or issuer) answers with a cafc.002 acceptance or rejection]({{site.url_complet}}/assets/article/finance/cafc-fee-collection-workflow.png)

## The two messages

The area is a single request-and-response pair.

| Identifier | Message | Role |
|------------|---------|------|
| `cafc.001` | FeeCollectionInitiation | Initiate the collection of a fee |
| `cafc.002` | FeeCollectionResponse | Accept or reject the fee collection |

The **`cafc.001` FeeCollectionInitiation** starts the collection: the collecting party tells the charged party that a fee is due and for how much. The **`cafc.002` FeeCollectionResponse** answers, accepting or rejecting it. That is the whole area, a deliberately minimal design for a process that is itself simple: one party asks to collect, the other agrees or refuses.

## What the messages carry

Every `cafc` message uses the same envelope as the rest of the card family. The `cafc.001` initiation opens with a header and then the fee's details, drawn directly from the schema:

- **Header (`Hdr`, type `Header72`)** carries the message function and the routing and versioning data shared across the card messages.
- **Acquirer (`Acqrr`)** identifies the acquiring party involved.
- **Transaction identification (`TxId`)** names the fee-collection transaction.
- **Transaction amounts (`TxAmts`)** carry the amount to be collected.

Because it uses the card family's envelope, `cafc` inherits its protection model: sensitive fields are carried in protected form and messages are authenticated, so a fee collection crossing a network between institutions cannot be read or forged. Using the same header and structure as the transaction messages also means a system that already speaks the acquirer-to-issuer card protocol needs little extra to handle fee collection.

## Conclusion

The `cafc` business area is one of the smallest in this series, and deliberately so. Two messages, a fee-collection initiation and its response, let card parties collect the scheme and service fees that surround transactions, on the same protected, authenticated envelope as the payments themselves. It is a clean illustration of how ISO 20022 gives even a narrow process its own well-scoped area rather than overloading a neighbouring one. Read next to the acquirer-to-issuer transaction area whose fees it collects, `cafc` completes a small corner of the card standard.

The diagram summarises where the fees come from, the two messages that collect them, and the envelope they share with the transaction messages.

![Summary of cafc: fees arising around cain card transactions are collected by a cafc.001 initiation from the collecting party and answered by a cafc.002 acceptance or rejection, on the shared card envelope]({{site.url_complet}}/assets/article/finance/cafc-conclusion-summary.png)

![Mindmap of the ISO 20022 cafc fee collection area covering its purpose, the two messages, the message shape, the security model and the card family]({{site.url_complet}}/assets/article/finance/iso20022-fee-collection-cafc.png)

## Annex

### Key Terms

The table defines the card and message vocabulary the article uses, from the parties to the schema elements.

| Term | Definition |
|------|------------|
| **cafc** | The ISO 20022 business area for card fee collection, made of the two messages `cafc.001` and `cafc.002`. |
| **FeeCollectionInitiation (`cafc.001`)** | The message by which the collecting party tells the charged party that a fee is due and for how much. |
| **FeeCollectionResponse (`cafc.002`)** | The answer to a fee collection initiation, accepting or rejecting the fee. |
| **Acquirer** | The card party on the merchant side, identified in `cafc.001` by the `Acqrr` element. |
| **Issuer** | The card party that issued the card, one of the parties between which fees flow. |
| **Card scheme** | The network that connects acquirers and issuers and charges scheme fees for its services. |
| **Scheme fee** | A charge a card scheme makes to an acquirer or issuer for its services, one of the fees `cafc` collects. |
| **Header (`Hdr`, type `Header72`)** | The element opening every card-family message, carrying the message function and the routing and versioning data. |
| **Transaction amounts (`TxAmts`)** | The element of `cafc.001` carrying the amount to be collected. |
| **Protected data** | Sensitive fields carried in encrypted form, part of the protection model `cafc` shares with the other card messages. |

## Frequently Asked Questions

**Q: What does the cafc area do?**

It collects fees between card parties. The card ecosystem generates charges around transactions, scheme fees, processing fees, and service charges owed between acquirers, issuers, and the network. `cafc` provides a dedicated exchange to collect them: a `cafc.001` FeeCollectionInitiation states the fee due, and a `cafc.002` FeeCollectionResponse accepts or rejects it. It keeps fee collection separate from the transaction messages so that a charge can be handled on its own.

**Q: Why are there only two messages?**

Because the process is a single request and answer. One party asks to collect a fee; the other agrees or refuses. There is no multi-step negotiation, no physical delivery, and no lifecycle to track beyond the response, so two messages suffice. A small, well-scoped area is a sign the standard has drawn a clean boundary around a simple process rather than left it incomplete.

**Q: What does a cafc.001 message contain?**

Four parts, visible in the schema:

- A header (`Hdr`, type `Header72`) with the message function and the routing and versioning data shared across the card messages.
- An acquirer block (`Acqrr`) identifying the acquiring party.
- A transaction identification (`TxId`) naming the fee-collection transaction.
- Transaction amounts (`TxAmts`) giving the amount to be collected.

Together they say who is involved, which collection this is, and how much is due.

**Q: How is a cafc message protected?**

Through the card family's data-protection model, the same one used by the transaction and fraud messages. Sensitive fields are carried in protected, encrypted form rather than in the clear, and messages are authenticated so a receiver can trust their origin. The cryptographic keys are provisioned outside the fee-collection messages themselves. The protection matters because a fee collection crosses networks between institutions, the same untrusted path the card transaction messages must assume.

**Q: How does cafc relate to the other card areas?**

It shares their envelope and complements their purpose. The acquirer-to-issuer area carries the transactions themselves, the fraud area carries fraud information about those transactions, and `cafc` carries the fees that surround them. All use the same `Header72` and the same protection model, so a party that implements the transaction protocol can add fee collection with little extra work. A card payment might be authorised and cleared through the transaction area, and the fees it generates then collected through `cafc`.

## Gaps

The points below are not settled by the article's sources, or rest on background added without a cited source.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| The schema version of `cafc.001` and `cafc.002` is not named. On 2026-12-29 both were at version 04 (`cafc.001.001.04`, `cafc.002.001.04`), submitted by ISO TC68/SC9/TG1. | The element list described here may differ between versions. | The [ISO 20022 message definitions catalogue](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1). |
| The body and the FAQ describe `cafc.001` as four parts. In `cafc.001.001.04` those four (`Hdr`, `Acqrr`, `TxId`, `TxAmts`) are the mandatory elements; the message defines about twenty-five optional ones besides, among them the card, the issuer, a fee collection reference, protected data and a security trailer. | A reader building the message needs to know the rest of the structure exists. | ISO 20022 Registration Authority, [FeeCollectionInitiationV04](https://www.iso20022.org/standardsrepository/type/FeeCollectionInitiationV04), undated, accessed 2026-12-29. |
| The content of the `cafc.002` response is not described beyond accept or reject. Its outcome travels in a mandatory processing result (`ProcessingResult30`), whose codes the article does not give. | The reason codes and references a rejection carries decide how the collecting party reacts. | ISO 20022 Registration Authority, [FeeCollectionResponseV04](https://www.iso20022.org/standardsrepository/type/FeeCollectionResponseV04), undated, accessed 2026-12-29. |
| The protection model is stated for the card family as a whole. In `cafc` it rests on two optional elements, `ProtectedData` (`EncryptedData2`) and a security trailer holding a MAC (`ContentInformationType41`), so a message may carry neither. | A reader cannot tell which `cafc` fields are encrypted in practice and what the MAC covers. | ISO 20022 Registration Authority, [FeeCollectionInitiationV04](https://www.iso20022.org/standardsrepository/type/FeeCollectionInitiationV04), undated, accessed 2026-12-29. |
| The fee types (scheme, processing, service) and who charges whom come from general knowledge, not from a cited source. The definition names the parties as acquirer, agent or issuer, lets any of them start the exchange, and covers paying as well as claiming. | Scheme rules decide which fees exist and which party collects them; the article's collecting-party-to-charged-party flow is only one of the cases. | ISO 20022 Registration Authority, [FeeCollectionInitiationV04](https://www.iso20022.org/standardsrepository/type/FeeCollectionInitiationV04), undated, accessed 2026-12-29, and a card scheme's fee documentation. |
| The article does not say which networks or schemes use `cafc` in production. | A reader cannot tell whether the area is deployed or only published. | Look for adoption information on the [ISO 20022 card and payment messages](https://www.iso20022.org/payments) pages and in scheme announcements. |
| The [nexo standards](https://www.nexo-standards.org/) reference is listed, but the catalogue names ISO TC68/SC9/TG1, not nexo, as the submitting organisation of both `cafc` messages. | The link suggests a dependency the catalogue does not support. | ISO 20022 Registration Authority, [ISO 20022 Message Definitions](https://www.iso20022.org/iso-20022-message-definitions), undated, accessed 2026-12-29; the author may drop the reference. |
| The prerequisites (acquirer, issuer, scheme, fees, MAC) come from general knowledge. | Background facts added in a retrofit need the author's check. | Verify them against the [ISO 20022 card and payment messages](https://www.iso20022.org/payments) documentation. |

## References

- [ISO 20022 message definitions catalogue and downloads](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1)
- ISO 20022 Registration Authority, [FeeCollectionInitiationV04](https://www.iso20022.org/standardsrepository/type/FeeCollectionInitiationV04), message definition `cafc.001.001.04`, undated, accessed 2026-12-29
- ISO 20022 Registration Authority, [FeeCollectionResponseV04](https://www.iso20022.org/standardsrepository/type/FeeCollectionResponseV04), message definition `cafc.002.001.04`, undated, accessed 2026-12-29
- [ISO 20022 card and payment messages](https://www.iso20022.org/payments)
- [SWIFT — ISO 20022 for financial institutions](https://www.swift.com/standards/iso-20022)
- [nexo standards — card payment message specifications](https://www.nexo-standards.org/)
- [Claude Code](https://claude.com/product/claude-code)

### Related articles

- [PCI PTS HSM v4.0 — How Payment Hardware Security Modules Are Evaluated]({{site.url_complet}}/2026/07/20/pci-pts-hsm-security-requirements-v4/)
- [HMAC - Hash-Based Message Authentication Code]({{site.url_complet}}/2024/11/27/hmac/)
