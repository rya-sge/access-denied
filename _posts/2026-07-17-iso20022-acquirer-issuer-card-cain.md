---
layout: post
title: "ISO 20022 for Acquirer-to-Issuer Card Transactions — The cain Message Set"
date:   2026-07-17
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: network programmation ISO20022
tags: iso20022 cards cain iso8583 authorisation chargeback
series: iso20022
series_order: 16
description: How ISO 20022's cain messages carry card authorisation, clearing, reversal, retrieval and chargeback between acquirer and issuer, as successor to ISO 8583.
image: /assets/article/finance/iso20022-acquirer-issuer-card-cain.png
isMath: false
---



Every time a card is tapped, the approval that comes back a second later has travelled from the merchant's acquirer to the cardholder's issuer and back. For decades that conversation has been carried by ISO 8583, the long-established card-message standard behind most of the world's payment terminals. ISO 20022 offers a modern replacement for the acquirer-to-issuer legs in its `cain` business area. This article walks through the nineteen `cain` messages, the request-and-response pairs they form, and the transaction and dispute lifecycle they express, from authorisation through clearing to chargeback.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes the general structure of ISO 20022 and a few terms from card payments, recalled briefly here.

- **ISO 20022 message identifiers.** A message is named by its business area and number, such as `cain.001`, followed in the full identifier by a variant and a version. The series overview, [ISO 20022 — A Map of the Financial Messaging Standard]({{site.url_complet}}/2026/07/17/iso20022-standard-overview/), explains the identifier and the business areas; this article cites the area and number only.
- **XML tag names.** ISO 20022 XML abbreviates each element name, so `TxAmts` stands for transaction amounts and `Acqrr` for the acquirer. The names in parentheses in this article are those tags.
- **ISO 8583 message types and bitmaps.** An ISO 8583 message starts with a four-digit message type indicator, such as 0100 for an authorisation request or 0200 for a financial request, followed by a bitmap that says which of the numbered data fields are present. That fixed numbering is what `cain` replaces with named, typed elements.
- **Card scheme network.** A card scheme runs the network that routes messages between the many acquirers and issuers that belong to it, so an acquirer does not need a direct link to every issuer.
- **Dual-message and single-message flows.** In a dual-message flow the authorisation and the clearing are two separate messages sent at different times; in a single-message flow one message authorises and clears together. The `cain` financial messages described below cover both cases.
- **Encryption and message authentication.** Sensitive card data, such as the primary account number and the PIN, is encrypted under keys the parties share. A message authentication code, or MAC, is a keyed checksum that lets the receiver detect any change to a message. The site's [HMAC article]({{site.url_complet}}/2024/11/27/hmac/) explains one MAC construction.

## Where cain sits

Card payments are usually drawn as four corners: the cardholder, the acceptor (a merchant terminal or an ATM), the acquirer, and the issuer. ISO 20022 splits the card rails by leg. The acceptor-to-acquirer leg (the terminal talking to its acquirer) is the `caaa` area; the ATM protocol is `catp`; and the **acquirer-to-issuer** leg, the interbank heart of a card transaction, is `cain`.

![Four-corner card model in which the cardholder presents a card to the acceptor, the acceptor reaches the acquirer through caaa or catp, and the acquirer reaches the issuer through cain messages]({{site.url_complet}}/assets/article/finance/cain-four-corner-concept.png)

That positioning is what makes `cain` the ISO 20022 counterpart to ISO 8583. ISO 8583 has long carried the acquirer-to-issuer messages, its familiar 0100 authorisation and 0200 financial message types routed across scheme networks. `cain` expresses the same interactions in ISO 20022's dictionary and XML syntax, with richer, explicitly typed data in place of ISO 8583's numbered bitmap fields. The traffic still usually flows across a card scheme network that connects the two institutions.

## The message shape

Every `cain` message shares the card family's structure. Taking the authorisation initiation (`cain.001`), the body opens with a header and then a set of typed blocks describing the transaction.

- **Header (`Hdr`, type `Header72`)** carries the message function (`MsgFctn`) and the routing and versioning data common to the card messages.
- **Transaction characteristics (`TxChrtcs`)** describe the kind of transaction being performed.
- **Acquirer data (`Acqrr`)**, a **transaction identification (`TxId`)**, and **transaction amounts (`TxAmts`)** identify who is asking, which transaction it is, and for how much.
- **Context (`Cntxt`)** carries the surrounding detail: the card, the environment, and the point of interaction.

As with the rest of the card family, the sensitive elements are protected. The primary account number, PIN data, and track or chip data are carried in encrypted form, and messages are authenticated, because this traffic crosses networks between institutions and must assume an untrusted path. The keys behind that protection are managed outside the transaction messages.

## The cain message catalogue

The nineteen messages are almost all **initiation-and-response** pairs, one message to ask and one to answer, with a single standalone amendment. They group by the stage of the card lifecycle they serve.

| Identifier | Message | Group |
|------------|---------|-------|
| `cain.001` | AuthorisationInitiation | Authorisation |
| `cain.002` | AuthorisationResponse | Authorisation |
| `cain.003` | FinancialInitiation | Clearing |
| `cain.004` | FinancialResponse | Clearing |
| `cain.005` | ReversalInitiation | Reversal |
| `cain.006` | ReversalResponse | Reversal |
| `cain.021` | RetrievalInitiation | Dispute |
| `cain.022` | RetrievalResponse | Dispute |
| `cain.014` | RetrievalFulfilmentInitiation | Dispute |
| `cain.015` | RetrievalFulfilmentResponse | Dispute |
| `cain.027` | ChargeBackInitiation | Dispute |
| `cain.028` | ChargeBackResponse | Dispute |
| `cain.016` | InquiryVerificationInitiation | Verification |
| `cain.017` | InquiryVerificationResponse | Verification |
| `cain.025` | AddendumInitiation | Supplementary |
| `cain.026` | AddendumResponse | Supplementary |
| `cain.023` | CardManagementInitiation | Card management |
| `cain.024` | CardManagementResponse | Card management |
| `cain.020` | Amendment | Correction |

## The transaction and dispute lifecycle

The messages make most sense read in the order a transaction moves through them.

![Sequence between acquirer and issuer: authorisation, financial clearing and an optional reversal, then on a later dispute the retrieval, retrieval fulfilment and chargeback pairs]({{site.url_complet}}/assets/article/finance/cain-transaction-lifecycle-workflow.png)

**Authorisation.** The acquirer asks the issuer to approve a transaction with a `cain.001` **AuthorisationInitiation**, and the issuer approves or declines in a `cain.002` **AuthorisationResponse**. This is the real-time step the cardholder waits for at the terminal, and it reserves funds without yet moving them.

**Clearing.** The money moves at clearing, carried by the `cain.003` **FinancialInitiation** and `cain.004` **FinancialResponse**. Depending on the flow, a financial message either completes a previously authorised transaction or, for some transaction types, both authorises and clears in one step.

**Reversal.** When an authorised or cleared transaction must be undone, for example because the terminal timed out or the amount was wrong, a `cain.005` **ReversalInitiation** and `cain.006` **ReversalResponse** reverse it.

**Disputes.** The distinctive part of the acquirer-to-issuer relationship is what happens when a cardholder disputes a charge, and `cain` gives it a full set of messages. The issuer can ask the acquirer for the record of a transaction with a `cain.021` **RetrievalInitiation**, answered by `cain.022`, and the acquirer supplies the supporting document, such as a copy of the receipt, through the `cain.014` **RetrievalFulfilmentInitiation** and `cain.015` response. If the dispute stands, the issuer pushes the transaction back to the acquirer with a `cain.027` **ChargeBackInitiation**, answered by `cain.028`. Together these express the retrieval-then-chargeback path that resolves cardholder disputes.

**Verification, addenda, and management.** Three smaller pairs and one standalone message round out the area:

- **Inquiry verification** (`cain.016` / `cain.017`) checks a card or account without moving money, the mechanism behind an account-status or address check.
- **Addendum** messages (`cain.025` / `cain.026`) attach supplementary data to a transaction, such as the itemised detail a hotel or car-rental transaction carries.
- **Card management** (`cain.023` / `cain.024`) exchanges card lifecycle actions between the acquirer and issuer domains.
- **Amendment** (`cain.020`), the standalone message, corrects data in a previously sent message.

## Conclusion

The `cain` business area brings the acquirer-to-issuer card conversation into ISO 20022. Its nineteen messages, almost all initiation-and-response pairs, trace the full arc of a card transaction: authorise it, clear it, reverse it if needed, and, when a cardholder disputes it, retrieve the record and charge it back. Alongside sit verification, addenda, card management, and a general amendment.

Every message uses the card family's header and protects its sensitive data, because the traffic crosses networks between institutions. As the ISO 20022 successor to ISO 8583 for the interbank card legs, `cain` carries card authorisations and clearing between acquirers and issuers over the networks most card payments already use, and it completes the card picture next to the terminal area `caaa`, the ATM area `catp`, and the fraud area `cafr`.

The diagram summarises the lifecycle the `cain` messages express, from authorisation to chargeback, and what every message shares.

![cain as the successor to ISO 8583: authorisation, then clearing, then reversal if needed or retrieval, fulfilment and chargeback on a dispute, with the supporting pairs and the shared header and data protection]({{site.url_complet}}/assets/article/finance/2026-07-17-iso20022-acquirer-issuer-card-cain-conclusion.png)

![Mindmap of the ISO 20022 cain area covering its role, core lifecycle, disputes, supporting messages, message shape and security]({{site.url_complet}}/assets/article/finance/iso20022-acquirer-issuer-card-cain.png)

## Annex

### Key Terms

The table defines the card-payment and `cain` terms the article uses, from the parties to the dispute steps.

| Term | Definition |
|------|------------|
| **cain** | The ISO 20022 business area for acquirer-to-issuer card transactions, comprising the nineteen messages listed as `cain.001` to `cain.028`. |
| **ISO 8583** | The long-established card-message standard for the acquirer-to-issuer legs, which `cain` modernises in ISO 20022 syntax. |
| **Acquirer** | The institution that serves the merchant or acceptor and sends transactions toward the issuer. |
| **Issuer** | The institution that issued the card, holds the cardholder's account, and authorises or declines transactions. |
| **Authorisation** | The real-time approval step, carried by `cain.001` and `cain.002`, that reserves funds without moving them. |
| **Clearing (financial)** | The step that moves the money, carried by the `cain.003` and `cain.004` financial messages. |
| **Reversal** | The undoing of an authorised or cleared transaction, carried by `cain.005` and `cain.006`. |
| **Retrieval** | The request for the record of a transaction during a dispute (`cain.021`/`cain.022`), fulfilled by `cain.014`/`cain.015`. |
| **Chargeback** | The return of a disputed transaction from the issuer to the acquirer, carried by `cain.027` and `cain.028`. |
| **Message function (`MsgFctn`)** | A header field identifying what a message does, letting a receiver dispatch it without inspecting the whole body. |

## Frequently Asked Questions

**Q: How does cain relate to ISO 8583?**

`cain` is the ISO 20022 successor to ISO 8583 for the acquirer-to-issuer legs of a card transaction. ISO 8583 has carried authorisation and financial messages between acquirers and issuers for decades using numbered bitmap fields. `cain` expresses the same interactions, namely authorisation, clearing, reversal and disputes, in ISO 20022's dictionary and XML syntax, with explicitly typed, structured data in place of the older positional fields.

The traffic still typically crosses a card scheme network, but the message format is the modern standard.

**Q: What is the difference between an authorisation and a financial message?**

Authorisation reserves funds in real time; a financial (clearing) message moves them. When a card is presented, the `cain.001` AuthorisationInitiation asks the issuer to approve the amount, and the `cain.002` AuthorisationResponse approves or declines, all while the cardholder waits. No money has moved yet. The `cain.003` FinancialInitiation and `cain.004` FinancialResponse handle the actual transfer at clearing, either completing a previously authorised transaction or, for some transaction types, authorising and clearing in a single step.

**Q: How do the dispute messages work together?**

They form a retrieval-then-chargeback path. When a cardholder disputes a charge, the issuer first asks the acquirer for the transaction record with a `cain.021` RetrievalInitiation, answered by `cain.022`. The acquirer then supplies the supporting document, such as a receipt copy, through the `cain.014` RetrievalFulfilmentInitiation and its `cain.015` response.

If the dispute is upheld, the issuer returns the transaction to the acquirer with a `cain.027` ChargeBackInitiation, answered by `cain.028`. The sequence lets the parties gather evidence before money is moved back, which is central to how card disputes are resolved.

**Q: Why are almost all cain messages initiation-and-response pairs?**

Because each step of the acquirer-to-issuer conversation is a request that needs an answer: authorise this, clear this, reverse this, retrieve this, charge this back. Pairing an initiation with a response gives every action a definite outcome the sender can act on, and it keeps the protocol symmetric and easy to reason about. The one exception is the `cain.020` Amendment, which corrects data in a previously sent message rather than requesting a new action, so it stands alone.

**Q: How does cain fit with the other ISO 20022 card areas?**

They divide the card rails by leg and purpose. `caaa` carries the acceptor-to-acquirer leg (the merchant terminal talking to its acquirer), `catp` is the ATM protocol, and `cain` carries the acquirer-to-issuer leg between the two institutions. The fraud area `cafr` then moves fraud information about those transactions between the parties.

A single card payment can therefore start as a `caaa` exchange at the terminal, travel as a `cain` authorisation and clearing between acquirer and issuer, and, if it turns out to be fraudulent, be reported later through `cafr`.

**Q: What protects the sensitive data in a cain message?**

The card family's data-protection model. Because `cain` messages carry the primary account number, PIN data, and track or chip data across networks between institutions, those sensitive elements are carried in encrypted form rather than in the clear, and messages are authenticated so a receiver can trust their origin.

The cryptographic keys that make this work are provisioned and rotated outside the transaction messages themselves. The protection matters because this is interbank traffic on an untrusted path, the threat model card networks are built to withstand.

## Gaps

The points below are left open by the article and its sources, and are worth checking before relying on it.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| The article does not say which version of each `cain` message it describes. On 2026-12-29 the catalogue listed `cain.001` to `cain.006` at version 05 and the other thirteen at version 04, all with the `Header72` header. | Element names and the header type can change between versions. | The [ISO 20022 message definitions catalogue](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1) and ISO 20022 Registration Authority, [Header72](https://www.iso20022.org/standardsrepository/type/Header72), undated, accessed 2026-12-29. |
| The message shape is given for `cain.001` only. | The other eighteen messages may carry different top-level blocks, which the article does not describe. | The root elements of the other `cain` schemas in the [ISO 20022 message definitions catalogue](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1). |
| The body says `Context` (`Cntxt`) carries the card, the environment and the point of interaction. In `cain.001.001.05` the context is a mandatory element describing "conditions and characteristics of the transaction", while the card, the terminal and the POI components are separate optional elements (`Card`, `Terminal`, `POIComponent`). | A reader looking for card data inside the context block would not find it there. | ISO 20022 Registration Authority, [AuthorisationInitiationV05](https://www.iso20022.org/standardsrepository/type/AuthorisationInitiationV05), undated, accessed 2026-12-29. |
| The card management pair (`cain.023` / `cain.024`) is described only as "card lifecycle actions". The definition is narrower: the acquirer sends `cain.023` to an issuer or agent "to fulfil a request initiated by the cardholder at the point of service for an operation on the card account"; the list of operations is not in the definition. | A reader cannot tell which actions, such as blocking or replacing a card, the pair supports. | ISO 20022 Registration Authority, [CardManagementInitiationV04](https://www.iso20022.org/standardsrepository/type/CardManagementInitiationV04), undated, accessed 2026-12-29. |
| The body says the `cain.020` Amendment corrects data in a previously sent message. The definition says any party sends it to inform the originator that its original message was corrected or amended and then forwarded to the destination on its behalf, with a copy of the original message and the errors found. | The amendment reports a correction made by an intermediary; it does not let the originator correct its own message. | ISO 20022 Registration Authority, [AmendmentV04](https://www.iso20022.org/standardsrepository/type/AmendmentV04), undated, accessed 2026-12-29. |
| The article says sensitive elements are encrypted and messages authenticated, but does not name the elements. In `cain.001.001.05` the protection rests on two optional elements, `ProtectedData` (`EncryptedData2`) and a security trailer holding a MAC (`ContentInformationType41`), so a message may carry neither. | The security claim depends on whether those optional elements are used in practice. | ISO 20022 Registration Authority, [AuthorisationInitiationV05](https://www.iso20022.org/standardsrepository/type/AuthorisationInitiationV05), undated, accessed 2026-12-29. |
| The article calls `cain` the successor to ISO 8583 but gives no source on which card schemes or networks use it in production. | Successor by design is not the same as replacement in use. | Adoption statements of the card schemes, and the [ISO 20022 card and payment messages](https://www.iso20022.org/payments) page. |
| The References cite [nexo standards](https://www.nexo-standards.org/) for card payment message specifications, but the catalogue names ISO TC68/SC9/TG1, not nexo, as the submitting organisation of all nineteen `cain` messages, and nexo's published protocol list (acquirer, retailer, terminal management, ATM) has no acquirer-to-issuer protocol. | The reference suggests a nexo source for `cain` that the catalogue does not support. | ISO 20022 Registration Authority, [ISO 20022 Message Definitions](https://www.iso20022.org/iso-20022-message-definitions), and the [nexo standards](https://www.nexo-standards.org/) home page, both undated, accessed 2026-12-29; the author may drop the reference. |
| The prerequisites recall ISO 8583 message type indicators and bitmaps, card scheme networks and single- versus dual-message flows from general knowledge. | These background points have no cited source in the article. | The ISO 8583 standard (ISO 8583-1), for which the article gives no public URL. |

## References

- [ISO 20022 message definitions catalogue and downloads](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1)
- ISO 20022 Registration Authority, [AuthorisationInitiationV05](https://www.iso20022.org/standardsrepository/type/AuthorisationInitiationV05), message definition `cain.001.001.05`, undated, accessed 2026-12-29
- ISO 20022 Registration Authority, [FinancialInitiationV05](https://www.iso20022.org/standardsrepository/type/FinancialInitiationV05), message definition `cain.003.001.05`, undated, accessed 2026-12-29
- ISO 20022 Registration Authority, dispute message definitions [RetrievalInitiationV04](https://www.iso20022.org/standardsrepository/type/RetrievalInitiationV04) (`cain.021`, issuer or agent to acquirer), [RetrievalFulfilmentInitiationV04](https://www.iso20022.org/standardsrepository/type/RetrievalFulfilmentInitiationV04) (`cain.014`, acquirer or agent to issuer) and [ChargeBackInitiationV04](https://www.iso20022.org/standardsrepository/type/ChargeBackInitiationV04) (`cain.027`, issuer or agent to acquirer), undated, accessed 2026-12-29
- [ISO 20022 card and payment messages](https://www.iso20022.org/payments)
- [SWIFT — ISO 20022 for financial institutions](https://www.swift.com/standards/iso-20022)
- [nexo standards — card payment message specifications](https://www.nexo-standards.org/)
- [Business Application Header (head.001) specification](https://www.iso20022.org/catalogue-messages/additional-content-messages/business-application-header)
- [Claude Code](https://claude.com/product/claude-code)

### Related articles

- [HMAC - Hash-Based Message Authentication Code]({{site.url_complet}}/2024/11/27/hmac/)
- [The CCM Mode of Operation (NIST SP 800-38C): Counter Mode with CBC-MAC]({{site.url_complet}}/2026/10/05/ccm-mode-nist-sp-800-38c/)
