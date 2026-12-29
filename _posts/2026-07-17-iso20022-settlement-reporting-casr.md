---
layout: post
title: "ISO 20022 for Card Settlement Reporting — The casr Message Set"
date:   2026-07-17
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: network programmation ISO20022
tags: iso20022 cards casr settlement reporting
series: iso20022
series_order: 23
description: "How the ISO 20022 casr area reports card settlement: a request-and-response pair that states and confirms positions and totals between card parties."
image: /assets/article/finance/iso20022-settlement-reporting-casr.png
isMath: false
---



Once card transactions have been authorised and cleared, the money owed between the parties has to be tallied and reported: how much an acquirer is due, how much an issuer owes, what the net position is. That tallying is settlement reporting, and ISO 20022 gives it a compact business area, `casr`: **settlement reporting**. It is one of the smallest areas in the card family, two messages, but it closes the loop on the transaction traffic. This article covers what the two `casr` messages are and how they exchange.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article is one of a series on the ISO 20022 business areas and relies on the following concepts without explaining them.

- **ISO 20022 and its message identifiers.** ISO 20022 builds every message from a shared dictionary and names it with a four-part identifier (area, message number, variant, version), so `casr.001` is message 001 of the `casr` area. The series' [overview of ISO 20022]({{site.url_complet}}/2026/07/17/iso20022-standard-overview/) covers the standard and the map of its business areas.
- **Acquirer, issuer and card scheme.** In a card payment the acquirer is the merchant's bank, the issuer is the cardholder's bank, and the scheme runs the network between them. These are the parties whose settlement positions `casr` reports.
- **Authorisation, clearing and settlement.** Authorisation approves a card transaction, clearing exchanges its final details between acquirer and issuer, and settlement moves the funds owed. `casr` reports on the last of the three.
- **Net position.** When two parties owe each other amounts over a period, netting replaces the individual amounts with one balance owed in one direction. The "net position" in this article is that balance.
- **The card family's protected envelope.** Card-family messages open with a shared header and carry sensitive data in encrypted form, protected by a message authentication code: a value computed with a secret key that lets the receiver detect any change to the message. The overview introduces this envelope; `casr` reuses it.

## What casr is for

`casr` belongs to the ISO 20022 card family, alongside the acquirer-to-issuer transaction area, fee collection, and network management. Its job is to report **settlement**: the positions and totals that result once a period of card transactions is aggregated for money to move between the parties. Rather than derive settlement from the raw transaction messages, the parties exchange a dedicated report so the figures are stated explicitly and can be accepted or disputed on their own.

![A reporting party, acquirer or scheme, sends casr.001 with settlement positions and totals, and the receiving party, scheme or issuer, answers with casr.002, accepted or rejected]({{site.url_complet}}/assets/article/finance/casr-settlement-reporting-workflow.png)

The parties are the familiar card actors: an acquirer, an issuer, and often a scheme or processor that collates the positions.

## The two messages

The area is a single request-and-response pair.

| Identifier | Message | Role |
|------------|---------|------|
| `casr.001` | SettlementReportingInitiation | Report settlement positions and totals |
| `casr.002` | SettlementReportingResponse | Accept or reject the settlement report |

The **`casr.001` SettlementReportingInitiation** carries the settlement data: the positions, totals, and amounts due for the period being reported. The **`casr.002` SettlementReportingResponse** answers, accepting or rejecting the report. As with the rest of the card family, both messages open with the shared header carrying the message function, and sensitive data is protected and messages are authenticated, because settlement reports cross networks between institutions.

## Conclusion

The `casr` business area is a small, focused part of the ISO 20022 card family. Two messages, a settlement reporting initiation and its response, let card parties state and confirm the settlement positions and totals that arise from a period of transactions, on the same protected, authenticated envelope as the transactions themselves. It gives settlement figures their own explicit exchange rather than leaving them to be inferred from transaction traffic. Read next to the acquirer-to-issuer transaction area whose activity it settles and the fee-collection area it sits beside, `casr` is the reporting step that closes the card money cycle.

The diagram summarises where the settlement figures come from and how the two messages exchange them.

![Card transactions of a period are aggregated into settlement positions and totals, which casr.001 states and casr.002 accepts or rejects, on the shared protected envelope, beside the fee-collection area]({{site.url_complet}}/assets/article/finance/iso20022-settlement-reporting-casr-conclusion.png)

![Mindmap of the ISO 20022 casr area covering its purpose, its two messages, the message shape, its security and its neighbours cain, cafc and canm]({{site.url_complet}}/assets/article/finance/iso20022-settlement-reporting-casr.png)

## Annex

### Key Terms

The table defines the terms the article uses for the area, its two messages and the parties they concern.

| Term | Definition |
|------|------------|
| **casr** | The ISO 20022 settlement reporting area of the card family, made of one request-and-response pair. |
| **Settlement reporting** | The tallying and reporting of the amounts owed between card parties once a period of transactions has been authorised and cleared. |
| **Settlement position** | What a party is due or owes for the reported period; the net position is the resulting balance between two parties. |
| **Settlement totals** | The aggregated amounts for the period that a settlement report states alongside the positions. |
| **SettlementReportingInitiation (`casr.001`)** | The message that carries the settlement positions, totals and amounts due for the period being reported. |
| **SettlementReportingResponse (`casr.002`)** | The answer to `casr.001`, which accepts or rejects the settlement report. |
| **Acquirer** | The card party whose amount due a settlement report can state. |
| **Issuer** | The card party whose amount owed a settlement report can state. |
| **Settlement agent** | A processor, clearing agent or settlement agent; the `casr.001` definition names it as the usual sender of the settlement report. |
| **Shared card header** | The header every card-family message opens with, carrying the message function. |
| **Protected data** | Sensitive fields carried in encrypted form, with messages authenticated so the receiver can trust their origin. |
| **cafc** | The fee-collection area beside `casr`, which collects the scheme and service fees owed around the transactions. |

## Frequently Asked Questions

**Q: What does the casr area do?**

It reports card settlement. Once a period of card transactions has been authorised and cleared, the amounts owed between the parties have to be tallied into settlement positions and totals, and `casr` provides a dedicated exchange for that. A `casr.001` SettlementReportingInitiation states the positions and amounts, and a `casr.002` SettlementReportingResponse accepts or rejects them. It gives the settlement figures an explicit, confirmable message rather than leaving them implicit in the transaction data.

**Q: Why are there only two messages?**

Because the process is a single report and its answer. One party states the settlement position; the other accepts or disputes it. There is no multi-step lifecycle beyond that response, so two messages are enough. As with other small card areas, a two-message design reflects a cleanly bounded process rather than an incomplete one.

**Q: How is a casr message protected?**

Through the card family's data-protection model, shared with the transaction, fee-collection, and network-management areas. Sensitive fields are carried in protected, encrypted form rather than in the clear, and messages are authenticated so a receiver can trust their origin. The keys are provisioned outside the settlement-reporting messages themselves. Because a settlement report crosses networks between institutions, it assumes the same untrusted path the transaction messages do.

**Q: How does casr differ from cafc?**

They report different things in the same family. `cafc` (fee collection) collects the fees that surround transactions, the scheme and service charges owed between parties. `casr` (settlement reporting) reports the settlement positions and totals that result from the transactions themselves. Both are two-message request-and-response pairs on the shared card envelope, but one concerns fees and the other concerns the settlement of the underlying card activity.

**Q: Where does casr sit in the card money cycle?**

At the end. A card payment is driven at the till (sale-to-POI), authorised and cleared between acquirer and issuer, has its fees collected through fee collection, and its resulting settlement positions reported and confirmed through `casr`. Network management keeps the links alive underneath, and fraud reporting handles any fraudulent transactions. `casr` is the step that states what is owed once all the transactions of a period are aggregated, closing the loop that the transaction messages open.

## Gaps

The article describes the area at the level of its two messages; the points below are not settled by the sources it cites.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The message content ("positions, totals, and amounts due") is not tied to schema elements or to a message version. In `casr.001.001.04` the figures travel in optional acquirer, issuer, other and total settlement totals and a net funds transfer amount, next to a mandatory settlement report type, trace number and transmission time; `casr.002.001.04` carries a mandatory processing result. | An implementer needs the actual fields and the current version of each message. | ISO 20022 Registration Authority, [SettlementReportingInitiationV04](https://www.iso20022.org/standardsrepository/type/SettlementReportingInitiationV04) and [SettlementReportingResponseV04](https://www.iso20022.org/standardsrepository/type/SettlementReportingResponseV04), undated, accessed 2026-12-29. |
| The statement that both messages carry protected data and are authenticated is made for the card family as a whole. Both `casr` messages define an optional `ProtectedData` element (`EncryptedData2`) and an optional security trailer holding a MAC (`ContentInformationType41`), so a message may carry neither. | Whether a given settlement report is encrypted and authenticated depends on use of optional elements. | ISO 20022 Registration Authority, [SettlementReportingInitiationV04](https://www.iso20022.org/standardsrepository/type/SettlementReportingInitiationV04), undated, accessed 2026-12-29. |
| The article does not say how a settlement period is defined, how positions are netted, or what a party does after a rejection. | These rules decide what the figures in `casr.001` mean. | The card scheme rules of a network that uses `casr`; no such document is cited. |
| **An agent sends the report.** The in-section figure has an acquirer or scheme send `casr.001` and a scheme or issuer answer. The definitions say `casr.001` is "usually sent by an agent (processor, clearing or settlement agent) to an acquirer, agent or issuer", about totals already settled or to be settled as an outcome of clearing, and that the acquirer, agent or issuer answers the agent with `casr.002`. | An acquirer receives the report rather than sending it, which reverses the figure's first arrow. | ISO 20022 Registration Authority, [SettlementReportingInitiationV04](https://www.iso20022.org/standardsrepository/type/SettlementReportingInitiationV04) and [SettlementReportingResponseV04](https://www.iso20022.org/standardsrepository/type/SettlementReportingResponseV04), undated, accessed 2026-12-29. |
| The article names no network or scheme that uses `casr`. The catalogue names ISO TC68/SC9/TG1, not nexo, as the submitting organisation of both messages, so the nexo reference supports nothing in the article. | Adoption tells a reader whether the messages are used or only published. | ISO 20022 Registration Authority, [ISO 20022 Message Definitions](https://www.iso20022.org/iso-20022-message-definitions), undated, accessed 2026-12-29, and scheme announcements. |
| The FAQ says the keys are provisioned outside the settlement-reporting messages without saying how. | A reader may look for a key exchange in `casr`. | The `canm.003` / `canm.004` key-exchange pair, which runs between acquirers, agents and issuers ([KeyExchangeInitiationV05](https://www.iso20022.org/standardsrepository/type/KeyExchangeInitiationV05), ISO 20022 Registration Authority, undated, accessed 2026-12-29), and the series' article on `canm`. |
| The prerequisites (card parties, authorisation-clearing-settlement, netting, MAC) are recalled from general knowledge. | A reader new to card payments takes them as stated. | A reference text on card payment processing. |
| The references carry no publication or access date. | A reader cannot tell when the pages said what the article reports. | Reopen each reference and record its date and the access date. |

## References

- [ISO 20022 message definitions catalogue and downloads](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1)
- ISO 20022 Registration Authority, [SettlementReportingInitiationV04](https://www.iso20022.org/standardsrepository/type/SettlementReportingInitiationV04), message definition `casr.001.001.04`, undated, accessed 2026-12-29
- ISO 20022 Registration Authority, [SettlementReportingResponseV04](https://www.iso20022.org/standardsrepository/type/SettlementReportingResponseV04), message definition `casr.002.001.04`, undated, accessed 2026-12-29
- [ISO 20022 card and payment messages](https://www.iso20022.org/payments)
- [SWIFT — ISO 20022 for financial institutions](https://www.swift.com/standards/iso-20022)
- [nexo standards — card payment message specifications](https://www.nexo-standards.org/)
- [Claude Code](https://claude.com/product/claude-code)

### Related articles

- [PCI PTS HSM v4.0 — How Payment Hardware Security Modules Are Evaluated]({{site.url_complet}}/2026/07/20/pci-pts-hsm-security-requirements-v4/)
- [HMAC - Hash-Based Message Authentication Code]({{site.url_complet}}/2024/11/27/hmac/)
