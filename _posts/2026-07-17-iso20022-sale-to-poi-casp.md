---
layout: post
title: "ISO 20022 for Sale to POI — The casp Message Set"
date:   2026-07-17
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: network programmation ISO20022
tags: iso20022 cards casp point-of-interaction retail pos
series: iso20022
series_order: 17
description: "The ISO 20022 casp business area, which links a retailer's sale system to its payment terminal: service, session, device, reconciliation and report messages."
image: /assets/article/finance/iso20022-sale-to-poi-casp.png
isMath: false
---



At a shop checkout, two devices talk to each other before your card is ever charged: the **sale system**, the cash register or point-of-sale application ringing up the goods, and the **POI**, the payment terminal that reads the card. ISO 20022 standardises the conversation between them in its `casp` business area: **sale to POI**. This article covers the seventeen `casp` messages, the request-and-response pattern they share, and how a cash register drives a payment terminal through a card sale.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes the general layout of ISO 20022 and a few card-payment notions that it names without explaining them.

- **ISO 20022 message identifiers.** A message such as `casp.001` is named by its business area and its number, followed in the full identifier by a variant and a version; the four-letter prefix groups the messages of one area. The series overview, [ISO 20022 — A Map of the Financial Messaging Standard]({{site.url_complet}}/2026/07/17/iso20022-standard-overview/), explains the identifier and the map of business areas.
- **The card acceptance chain.** A card payment involves the cardholder, the merchant (the acceptor), the merchant's acquirer and the card issuer. In ISO 20022 the terminal reaches the acquirer through the acceptor-to-acquirer area, covered in [ISO 20022 for Acceptor-to-Acquirer Card Transactions — The caaa Message Set]({{site.url_complet}}/2026/07/17/iso20022-acceptor-to-acquirer-caaa/), and the acquirer reaches the issuer through `cain`; `casp` stays inside the shop, in front of both.
- **Authorisation, refund and reversal.** An authorisation asks the issuer, through the acquirer, whether a payment may go ahead, and the answer is an approval or a decline. A refund returns money for an earlier sale, and a reversal cancels a transaction that should not stand.
- **Reconciliation of totals.** At the end of a period, two parties compare the number and amount of the transactions each has recorded, so that a lost or duplicated transaction shows up as a difference.
- **nexo standards.** An industry body that publishes card-acceptance protocols, among them the retailer protocol between the till and the terminal from which `casp` derives.

## What casp covers

`casp` sits at a very specific interface: between the **sale system** (the retailer's till or point-of-sale application) and the **POI**, the Point of Interaction, which is the payment terminal or acceptance device. It does not cover the link to the acquirer. When the cashier presses "pay", the sale system tells the POI to take a payment; the POI runs the card transaction with the acquirer over its own rails and reports the result back to the sale system. `casp` is only the sale-to-POI leg, standardising what has historically been a mess of proprietary, terminal-specific integrations.

![The cardholder presents a card to the POI, the sale system exchanges casp requests and responses with it, and the POI reaches the acquirer separately over caaa and canm]({{site.url_complet}}/assets/article/finance/casp-sale-poi-concept.png)

This standard grew out of the nexo retailer protocol, and its value is portability: a retailer whose till speaks `casp` can work with any conformant terminal, rather than writing bespoke code for each device.

## The casp message catalogue

The seventeen messages are organised as request-and-response pairs by function, with a few standalone control messages. Each message shares a header carrying its function and a body specific to the operation, for example the `casp.001` service request opens with a header and a service-request block.

| Identifier | Message | Function |
|------------|---------|----------|
| `casp.001` / `casp.002` | SaleToPOIServiceRequest / Response | Payment, refund, and other services |
| `casp.003` / `casp.004` | SaleToPOIReconciliationRequest / Response | Reconcile totals |
| `casp.005` / `casp.006` | SaleToPOISessionManagementRequest / Response | Open and close a session |
| `casp.007` / `casp.008` | SaleToPOIAdministrativeRequest / Response | Administrative operations |
| `casp.009` / `casp.010` | SaleToPOIReportRequest / Response | Retrieve reports |
| `casp.016` / `casp.017` | SaleToPOIDeviceRequest / Response | Drive the terminal's devices |
| `casp.014` / `casp.015` | SaleToPOIMessageStatusRequest / Response | Query the status of a message |
| `casp.011` | SaleToPOIAbort | Abort an operation |
| `casp.012` | SaleToPOIEventNotification | Notify an event |
| `casp.013` | SaleToPOIMessageRejection | Reject a message |

The **service** pair is the heart of the area: it carries the actual payment, refund, reversal, and related card services the sale system asks the POI to perform. The **device** pair is distinctive: it lets the sale system drive the terminal's peripherals directly, printing a receipt, showing a message on the display, or capturing input from the cardholder, so the two devices act as one system. The remaining pairs handle sessions, administration, reporting, and reconciliation, while the standalone messages abort operations, notify events, reject malformed messages, and query message status.

## A card payment at the till

The messages come together in an ordinary purchase.

![Sequence in which the sale system opens a session, requests a payment that the POI authorises with the acquirer, prints the receipt through a device request and reconciles totals]({{site.url_complet}}/assets/article/finance/casp-payment-service-workflow.png)

**Open a session.** The sale system opens a working session with the POI using a `casp.005` SessionManagementRequest, acknowledged by a `casp.006` response. This establishes the context the subsequent operations run in.

**Request the payment.** The cashier totals the basket and the sale system sends a `casp.001` ServiceRequest asking the POI to take a payment for the amount. The POI does its job, prompting the cardholder, reading the card, and authorising with the acquirer over its own connection, and returns the outcome in a `casp.002` ServiceResponse: approved or declined.

**Drive the devices.** To finish the sale, the sale system asks the POI to print the receipt with a `casp.016` DeviceRequest, answered by a `casp.017` response. The same pair can display prompts or capture cardholder input during the flow.

**Reconcile.** At the end of the day the sale system reconciles with the POI using a `casp.003` ReconciliationRequest and its `casp.004` response, agreeing the totals of what was taken. Throughout, an operation can be cancelled with a `casp.011` Abort, unexpected occurrences are announced with a `casp.012` EventNotification, and a message that cannot be processed is answered with a `casp.013` MessageRejection.

## Conclusion

The `casp` business area standardises the conversation between a retailer's sale system and its payment terminal.

- **Messages.** Seventeen messages, mostly request-and-response pairs, with standalone control messages to abort an operation, notify an event and reject a message.
- **A card sale.** They let a cash register drive a POI through a sale: open a session, request a payment or refund, drive the terminal's printer and display, retrieve reports and reconcile totals.
- **Scope.** They cover only the sale-to-POI leg; the POI reaches the acquirer over its own rails.
- **Portability.** A till that speaks `casp` works with any conformant terminal, in place of the proprietary, terminal-specific integrations that retail once required.

The diagram summarises these claims: the message groups the sale system uses towards the POI, the leg left outside `casp`, and the portability that follows.

![The sale system drives the POI over casp with session, service, device, report and reconciliation pairs and abort, event and rejection messages, the POI reaches the acquirer outside casp, and any conformant terminal can take its place]({{site.url_complet}}/assets/article/finance/2026-07-17-iso20022-sale-to-poi-casp-conclusion.png)

![Mindmap of the ISO 20022 casp sale-to-POI area covering its role, actors, service pair, session and administration, devices, and reporting and control messages]({{site.url_complet}}/assets/article/finance/iso20022-sale-to-poi-casp.png)

## Annex

### Key Terms

The table defines the terms the article relies on, from the two devices at the till to the main `casp` message pairs.

| Term | Definition |
|------|------------|
| **casp** | The ISO 20022 sale-to-POI business area, standardising the interface between a sale system and a payment terminal across seventeen messages. |
| **Sale system** | The retailer's cash register or point-of-sale application that rings up goods and requests payment. |
| **POI** | The Point of Interaction, the payment terminal or acceptance device that reads the card and runs the transaction. |
| **Service request (`casp.001`)** | The message by which the sale system asks the POI to perform a payment, refund, or related service. |
| **Device request (`casp.016`)** | The message by which the sale system drives the POI's peripherals, such as the printer, display, or input. |
| **Session management (`casp.005`)** | The pair that opens and closes a working session between the sale system and the POI. |
| **Reconciliation (`casp.003`)** | The pair that agrees the totals of what the POI has processed, typically at end of day. |
| **Abort (`casp.011`)** | The control message that cancels an in-progress operation. |
| **Event notification (`casp.012`)** | The message announcing an unexpected event to the counterpart. |
| **nexo retailer protocol** | The industry protocol from which the sale-to-POI messages derive. |

## Frequently Asked Questions

**Q: What interface does casp standardise, and what does it deliberately leave out?**

`casp` standardises the interface between the sale system, meaning the cash register or point-of-sale application, and the POI, the payment terminal. It lets the till tell the terminal to take a payment, drive its printer and display, manage sessions, and reconcile totals.

It deliberately leaves out the leg from the POI to the acquirer: the terminal runs the actual card authorisation over its own rails. `casp` is only the sale-to-POI conversation, which is exactly the part that used to require bespoke, terminal-specific integration.

**Q: Why is the device pair (casp.016 / casp.017) important?**

Because it lets the sale system drive the terminal's peripherals directly, so the two devices behave as one integrated system. Through a `casp.016` DeviceRequest and its `casp.017` response, the sale system can make the POI print a receipt, show a message or prompt on its display, or capture input from the cardholder.

Without this, the till and terminal would be two disconnected devices; with it, the cashier's application controls the whole customer-facing flow, which is a large part of what a modern point-of-sale integration needs.

**Q: How does a typical payment flow through the casp messages?**

The sale system opens a session with a `casp.005` request and `casp.006` response, then asks for the payment with a `casp.001` ServiceRequest carrying the amount. The POI prompts the cardholder, reads the card, authorises with the acquirer over its own connection, and returns the result in a `casp.002` ServiceResponse.

The sale system then prints the receipt with a `casp.016` DeviceRequest. At end of day it reconciles totals with a `casp.003` reconciliation request. Control messages handle the exceptions, such as the `casp.011` abort and the `casp.013` rejection.

**Q: Why does standardising the sale-to-POI interface matter for retailers?**

Because it delivers portability. Historically, integrating a till with a payment terminal meant writing code specific to each terminal model and vendor, an expensive and brittle arrangement. When both the sale system and the terminal speak `casp`, the till can work with any conformant POI, and a retailer can change terminals or add vendors without re-integrating. Standardising this one interface removes a long-standing source of cost and lock-in in retail payment acceptance.

**Q: How does casp relate to the other card areas?**

`casp` is the front of the chain, at the point of sale. The POI it drives then talks to the acquirer using the acceptor-to-acquirer transaction messages (`caaa`), maintains that link with the network-management messages, and the whole chain shares the card family's protection model.

So a purchase begins as a `casp` exchange between till and terminal, becomes an acceptor-to-acquirer authorisation once the POI forwards it to the acquirer, reaches the issuer as an acquirer-to-issuer (`cain`) authorisation, and settles through the card clearing and settlement traffic. `casp` covers only the first leg, but it is the leg the customer and cashier see.

## Gaps

The points below are not settled by the article or its cited sources, and are worth checking before relying on the article for an integration.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The nexo origin of `casp` | The article says the messages grew out of the nexo retailer protocol but gives no version or mapping between the two. The catalogue names nexo as the submitting organisation of all seventeen messages, and nexo lists a "nexo Retailer Protocol" among its ISO 20022 protocols. | The retailer protocol pages of [nexo standards](https://www.nexo-standards.org/) (undated, accessed 2026-12-29), for the version that corresponds to the ISO 20022 `casp` messages. |
| The message versions | The count, names and numbering match the catalogue as read on 2026-12-29 (`casp.001` to `casp.017`, all at version 08 except `casp.013.001.02`), but the article names no version, and later releases may change them. | ISO 20022 Registration Authority, [ISO 20022 Message Definitions](https://www.iso20022.org/iso-20022-message-definitions), undated, accessed 2026-12-29. |
| The protection model on the sale-to-POI leg | The FAQ says the whole card chain shares the card family's protection model, but the article does not describe how `casp` messages are protected between till and terminal. The definitions read show a header of type `Header41`, the request block and an optional security trailer holding "a MAC or a digital signature" (`ContentInformationType38`), so protection on this leg is optional. | ISO 20022 Registration Authority, [SaleToPOISessionManagementRequestV08](https://www.iso20022.org/standardsrepository/type/SaleToPOISessionManagementRequestV08) and [SaleToPOIDeviceRequestV08](https://www.iso20022.org/standardsrepository/type/SaleToPOIDeviceRequestV08), undated, accessed 2026-12-29. |
| Network management on the POI-to-acquirer link | The FAQ says the POI maintains its link to the acquirer "with the network-management messages", and the concept figure labels that link `caaa / canm`. The `canm` definitions name acquirers, agents and issuers as the parties, not terminals; the terminal checks its link to the acquirer with the `caaa.013` / `caaa.014` diagnostic pair. | ISO 20022 Registration Authority, [NetworkManagementInitiationV05](https://www.iso20022.org/standardsrepository/type/NetworkManagementInitiationV05) and [AcceptorDiagnosticRequestV14](https://www.iso20022.org/standardsrepository/type/AcceptorDiagnosticRequestV14), undated, accessed 2026-12-29. |
| Evidence of portability in practice | The portability claim rests on terminals and tills being conformant, and the article names no vendor, certification or deployment. | Look for a conformance or certification programme on [nexo standards](https://www.nexo-standards.org/); not opened for this article. |
| Whether a session is required before each service request | The worked flow opens a session first, but the article does not say whether the standard requires it or only allows it. | Read the session management message definition (`casp.005`) in the catalogue. |
| The background in "What you need to know first" | The card acceptance chain, the authorisation, refund and reversal definitions and the reconciliation bullet come from general knowledge and from the series' `caaa` article, not from this article's sources. | Verify them against the `caaa` and `cain` message definitions in the [ISO 20022 message definitions catalogue](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1). |

## References

- [ISO 20022 message definitions catalogue and downloads](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1)
- ISO 20022 Registration Authority, [SaleToPOISessionManagementRequestV08](https://www.iso20022.org/standardsrepository/type/SaleToPOISessionManagementRequestV08), message definition `casp.005.001.08`, undated, accessed 2026-12-29
- ISO 20022 Registration Authority, [AcceptorAuthorisationRequestV15](https://www.iso20022.org/standardsrepository/type/AcceptorAuthorisationRequestV15), message definition `caaa.001.001.15` (acceptor to acquirer), undated, accessed 2026-12-29
- [ISO 20022 card and payment messages](https://www.iso20022.org/payments)
- [nexo standards — retailer protocol and sale-to-POI](https://www.nexo-standards.org/)
- [SWIFT — ISO 20022 for financial institutions](https://www.swift.com/standards/iso-20022)
- [Claude Code](https://claude.com/product/claude-code)

### Related articles

- [PCI PTS POI v7.0 — Securing the Payment Terminal at the Point of Interaction]({{site.url_complet}}/2026/07/20/pci-pts-poi-security-requirements-v7/)
