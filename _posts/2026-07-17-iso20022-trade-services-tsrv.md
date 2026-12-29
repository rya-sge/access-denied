---
layout: post
title: "ISO 20022 for Trade Services — The tsrv Message Set"
date:   2026-07-17
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: network programmation ISO20022
tags: iso20022 trade-finance guarantee standby tsrv undertaking
series: iso20022
series_order: 11
description: How the ISO 20022 tsrv business area models demand guarantees and standby letters of credit, from issuance and amendment to demand and extend-or-pay.
image: /assets/article/finance/iso20022-trade-services-tsrv.png
isMath: false
---



A bank guarantee is a promise: if one party fails to perform, the bank will pay the other. That promise, and the standby letter of credit that works the same way, underpins a large share of international trade and construction contracts. ISO 20022 gives the lifecycle of such a promise a structured vocabulary in its `tsrv` business area, **trade services**. This article walks through the nineteen `tsrv` messages, the four parties they move between, and the life of an **undertaking** from issuance through amendment to a demand for payment.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes the basics of ISO 20022 and of bank lending, and recalls the following points before it starts.

- **ISO 20022 message names.** Every message is identified as `area.number.variant.version`, and the four-letter prefix (`tsrv` here) names its business area. The article cites messages by area and number only. [ISO 20022 — A Map of the Financial Messaging Standard]({{site.url_complet}}/2026/07/17/iso20022-standard-overview/) explains the identifier and places `tsrv` among the other business areas.
- **MT and MX messages.** Before ISO 20022, banks exchanged guarantees over SWIFT as MT messages, fixed text formats named by a number such as MT760. ISO 20022 messages are called MX, and the overview article describes the migration from one to the other.
- **Commercial and standby letters of credit.** A commercial letter of credit is the normal means of payment in a trade: the bank pays against shipping documents. A standby letter of credit pays only if the applicant fails to perform, which is why it works like a guarantee.
- **Rules adopted by reference.** Industry bodies such as the ICC publish uniform rules, and an undertaking is governed by them when its text states that it is subject to them. URDG 758 serves demand guarantees and ISP98 serves standby letters of credit.
- **Advising bank.** An advising bank, usually in the beneficiary's country, passes an undertaking on and checks that it is authentic, without itself promising to pay. The article calls this role the advising party.

## What tsrv covers

The `tsrv` area is about **independent undertakings**: demand guarantees and standby letters of credit. Both are promises by a bank (the guarantor) to pay a beneficiary on presentation of a compliant demand, independent of the underlying commercial contract. That independence is the point: the beneficiary does not have to prove a breach in court, only present the documents the undertaking specifies. These instruments are governed by industry rules such as the ICC's Uniform Rules for Demand Guarantees (URDG 758) and the International Standby Practices (ISP98), and `tsrv` carries them in ISO 20022 form, modernising the older SWIFT MT760 family of guarantee messages.

![Diagram of the four parties: the applicant asks the guarantor to issue, the guarantor sends tsrv.001 to the advising party, the advising party sends tsrv.003 to the beneficiary, and the beneficiary sends a tsrv.013 demand back to the guarantor, who pays a compliant demand]({{site.url_complet}}/assets/article/finance/tsrv-parties-concept.png)

Four parties recur. The **applicant** asks for the undertaking and carries the underlying obligation. The **guarantor** (an obligor bank) issues it. An **advising party** may pass it to the beneficiary and vouch for its authenticity. The **beneficiary** is the party protected, the one who can make a demand if the applicant fails to perform.

## The tsrv message catalogue

The nineteen messages follow the life of an undertaking through four stages: issuance, amendment, ending, and demand, with two status reports covering all of them.

| Identifier | Message | Stage |
|------------|---------|-------|
| `tsrv.001` | UndertakingIssuance | Issuance |
| `tsrv.002` | UndertakingIssuanceAdvice | Issuance |
| `tsrv.003` | UndertakingIssuanceNotification | Issuance |
| `tsrv.004` | UndertakingAmendmentRequest | Amendment |
| `tsrv.005` | UndertakingAmendment | Amendment |
| `tsrv.006` | UndertakingAmendmentAdvice | Amendment |
| `tsrv.007` | UndertakingAmendmentNotification | Amendment |
| `tsrv.008` | UndertakingAmendmentResponse | Amendment |
| `tsrv.009` | UndertakingAmendmentResponseNotification | Amendment |
| `tsrv.010` | UndertakingNonExtensionRequest | Ending |
| `tsrv.011` | UndertakingNonExtensionNotification | Ending |
| `tsrv.012` | UndertakingTerminationNotification | Ending |
| `tsrv.013` | UndertakingDemand | Demand |
| `tsrv.014` | ExtendOrPayRequest | Demand |
| `tsrv.015` | ExtendOrPayResponse | Demand |
| `tsrv.016` | DemandRefusalNotification | Demand |
| `tsrv.017` | DemandWithdrawalNotification | Demand |
| `tsrv.018` | TradeStatusReport | Status |
| `tsrv.019` | UndertakingStatusReport | Status |

The recurring trio of **issuance**, **advice**, and **notification** reflects the routing chain. The `tsrv.001` UndertakingIssuance is the undertaking itself, whose content is carried in an undertaking-issuance-details (`UdrtkgIssncDtls`) block. The `tsrv.002` advice informs the party being sent the undertaking, and the `tsrv.003` notification tells the beneficiary it exists. The amendment stage repeats the same pattern for changes, adding a response because an amendment to a guarantee usually needs the beneficiary's agreement to take effect.

## The life of an undertaking

The messages make most sense followed through a single undertaking's life.

![Sequence diagram between applicant, guarantor and beneficiary: issuance and notification, an optional amendment with the beneficiary's response, then a demand answered by an extend-or-pay exchange or a refusal, and a final status report]({{site.url_complet}}/assets/article/finance/tsrv-undertaking-workflow.png)

**Issuance.** At the applicant's request, the guarantor issues the undertaking with a `tsrv.001` **UndertakingIssuance**, routed through any advising party with a `tsrv.002` advice and delivered to the beneficiary as a `tsrv.003` notification. The beneficiary now holds an enforceable promise.

**Amendment.** Terms change: an amount is reduced as a contract is fulfilled, or an expiry date is pushed out. The applicant asks with a `tsrv.004` **AmendmentRequest**, the guarantor issues the `tsrv.005` **Amendment** with its advice and notification, and the beneficiary accepts or rejects it in a `tsrv.008` **AmendmentResponse**, itself notified onward by `tsrv.009`. Because an amendment can only bind the beneficiary with consent, the response is an essential part of the flow rather than an afterthought.

**Ending.** Many undertakings are evergreen, renewing automatically unless stopped. A `tsrv.010` **NonExtensionRequest** and its `tsrv.011` notification signal that an undertaking will not be renewed at its next expiry, and a `tsrv.012` **TerminationNotification** records that it has ended.

**Demand.** The moment the instrument exists for is the demand. The beneficiary presents a `tsrv.013` **UndertakingDemand** claiming payment. A common answer is not a flat pay-or-refuse but the **extend-or-pay** exchange: the guarantor, prompted by the applicant, offers to extend the undertaking's validity instead of paying now, in a `tsrv.014` **ExtendOrPayRequest**, and the beneficiary responds with a `tsrv.015` **ExtendOrPayResponse** choosing extension or payment. If the demand does not comply with the undertaking's terms, the guarantor sends a `tsrv.016` **DemandRefusalNotification**; if the beneficiary drops the claim, a `tsrv.017` **DemandWithdrawalNotification** records it.

**Status.** Throughout, the `tsrv.018` **TradeStatusReport** and `tsrv.019` **UndertakingStatusReport** report where a trade or an undertaking stands, so parties can reconcile without inferring state from the flow of events.

## Conclusion

The `tsrv` business area brings bank guarantees and standby letters of credit into ISO 20022. Its nineteen messages follow one undertaking through its life:

- **Issuance.** `tsrv.001` to `tsrv.003` create the undertaking and pass it along the chain of guarantor, advising party and beneficiary, one message per role.
- **Amendment.** `tsrv.004` to `tsrv.009` change its terms, and the `tsrv.008` response is part of the flow because an amendment binds the beneficiary only with its consent.
- **Ending.** `tsrv.010` to `tsrv.012` stop an evergreen undertaking from renewing and record its termination.
- **Demand.** `tsrv.013` claims payment. What follows is an extend-or-pay exchange, in which the guarantor asks the applicant with `tsrv.014` and the applicant answers with `tsrv.015`, a refusal of a non-compliant demand in `tsrv.016`, or a withdrawal recorded in `tsrv.017`.
- **Status.** `tsrv.018` and `tsrv.019` report where a trade or an undertaking stands at any stage.

The design mirrors the industry rules that govern these instruments, URDG 758 and ISP98, and the routing chain of applicant, guarantor, advising party, and beneficiary. As the ISO 20022 successor to the MT760 guarantee family, `tsrv` is where trade finance's oldest promise meets the modern message standard.

The diagram summarises the life of an undertaking across the four stages and the possible outcomes of a demand.

![Summary diagram: an undertaking is issued with tsrv.001 to 003, may be amended with tsrv.004 to 009 subject to the beneficiary's response, either ends through non-extension or termination with tsrv.010 to 012 or meets a tsrv.013 demand, which leads to extend or pay, refusal or withdrawal; status reports tsrv.018 and 019 cover every stage]({{site.url_complet}}/assets/article/finance/iso20022-trade-services-tsrv-conclusion.png)

![Mindmap summarising the ISO 20022 tsrv trade services area]({{site.url_complet}}/assets/article/finance/iso20022-trade-services-tsrv.png)

## Annex

### Key Terms

The table defines the guarantee and `tsrv` vocabulary used in the article.

| Term | Definition |
|------|------------|
| **tsrv** | The ISO 20022 trade services business area, covering demand guarantees and standby letters of credit across nineteen messages. |
| **Undertaking** | An independent promise by a bank to pay a beneficiary on a compliant demand, taking the form of a demand guarantee or standby letter of credit. |
| **Demand guarantee** | A guarantee payable on the beneficiary's demand, independent of proof of breach of the underlying contract. |
| **Standby letter of credit** | A letter of credit that functions as a guarantee, paying the beneficiary if the applicant fails to perform. |
| **Applicant** | The party that requests the undertaking and carries the underlying obligation. |
| **Guarantor** | The obligor bank that issues the undertaking and pays a compliant demand. |
| **Beneficiary** | The party protected by the undertaking, entitled to make a demand for payment. |
| **Amendment** | A change to an undertaking's terms, which binds the beneficiary only with its consent (`tsrv.008`). |
| **Demand** | The beneficiary's claim for payment under the undertaking, carried by `tsrv.013`. |
| **Extend or pay** | A response to a demand offering to extend the undertaking's validity instead of paying immediately, carried by `tsrv.014` and `tsrv.015`. |

## Frequently Asked Questions

**Q: What is an independent undertaking, and why does independence matter?**

An independent undertaking is a bank's promise to pay a beneficiary on presentation of a compliant demand, separate from the underlying commercial contract. Independence means the beneficiary does not have to prove that the applicant breached the contract; it only has to present the documents the undertaking specifies.

This makes the instrument fast and reliable for the beneficiary, which is why demand guarantees and standby letters of credit are used to secure trade and construction obligations. The `tsrv` messages carry these undertakings without needing to reference the merits of the underlying dispute.

**Q: Why do issuance and amendment each involve three messages (issuance, advice, notification)?**

Because an undertaking travels through a chain of parties, and each link needs the right message:

- the `tsrv.001` UndertakingIssuance is the undertaking itself, sent by the guarantor;
- the `tsrv.002` advice informs a party in the routing chain, such as an advising bank, that is being asked to pass the undertaking on;
- the `tsrv.003` notification tells the beneficiary the undertaking exists.

The amendment stage repeats the pattern for changes. Splitting the roles lets each party in the chain receive a message suited to its position rather than a single message overloaded with every purpose.

**Q: What is the extend-or-pay mechanism?**

Extend-or-pay is a common response to a demand under a guarantee. Instead of paying immediately or refusing, the guarantor, usually prompted by the applicant, offers the beneficiary a choice: allow the undertaking's validity to be extended, or be paid now.

It is carried by the `tsrv.014` ExtendOrPayRequest and the `tsrv.015` ExtendOrPayResponse. The mechanism gives the applicant time to resolve the underlying issue while leaving the beneficiary protected, because if it declines the extension it is paid. It is one of the distinctive features of demand-guarantee practice that `tsrv` models directly.

**Q: Why does an amendment need a response when an issuance does not?**

Because an amendment changes the terms of a promise the beneficiary already holds, and it cannot be forced on the beneficiary. Reducing an amount, changing an expiry, or altering a condition affects the beneficiary's protection, so the amendment takes effect only if the beneficiary consents.

The `tsrv.008` AmendmentResponse carries that acceptance or rejection. An issuance, by contrast, creates a new undertaking in the beneficiary's favour, which it can simply hold; there is nothing for it to agree to for the undertaking to exist.

**Q: How does tsrv relate to the older SWIFT MT guarantee messages?**

`tsrv` is the ISO 20022 successor to the MT760 family that banks have long used to issue and amend guarantees and standby letters of credit over SWIFT. It expresses the same lifecycle of issuance, amendment, demand and termination in ISO 20022's structured XML, aligned with the ICC rules that govern these instruments, URDG 758 and ISP98.

As with other areas, the MX form carries richer, explicitly typed data than the older message, which helps automate the checking of demands and the tracking of an undertaking's state.

## Gaps

The points below are not settled by the sources the article cites, or rest on background added from general knowledge, and are worth checking before relying on the article.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| The body, the FAQ answer and the workflow diagram have the guarantor send `tsrv.014` ExtendOrPayRequest to the beneficiary, whose `tsrv.015` chooses extension or payment. That is wrong. The extend-or-pay request comes from the beneficiary; `tsrv.014` is sent by the party that issued the undertaking to the applicant (or obligor) to ask for the applicant's response to that request, and `tsrv.015` ExtendOrPayResponse is the applicant's answer to the issuer. | The body, the FAQ answer and the workflow diagram describe the exchange between the wrong parties. | ISO 20022 Registration Authority, standards repository, [ExtendOrPayRequestV01](https://www.iso20022.org/standardsrepository/type/ExtendOrPayRequestV01) and [ExtendOrPayResponseV01](https://www.iso20022.org/standardsrepository/type/ExtendOrPayResponseV01), scope (undated, accessed 2026-12-29); the extend-or-pay article of URDG 758 (not opened). |
| The article gives no message version (for example `tsrv.001.001.xx`) for any of the nineteen messages. On 2026-12-29 the catalogue lists all nineteen, `tsrv.001` to `tsrv.019`, at version 01, submitted by SWIFT, and their names match the article. | An implementer builds against one version of each schema, and fields differ between versions. | The version of each `tsrv` message in the [ISO 20022 message definitions catalogue](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1). |
| The mapping from the MT760 family to `tsrv` is stated at family level only; which MT message corresponds to which `tsrv` message is not given. | A bank migrating from MT needs the one-to-one correspondence, and any MT message with no `tsrv` equivalent. | SWIFT's MT-to-MX material on the [SWIFT ISO 20022 page](https://www.swift.com/standards/iso-20022). |
| The claim that an amendment binds the beneficiary only with its consent comes from the governing rules, which the article cites but does not quote. | The rule and its exceptions decide when a `tsrv.008` response is needed. | URDG 758 and ISP98 on amendments; the [ICC rules and guidelines page](https://iccwbo.org/business-solutions/all-rules-guidelines/) lists URDG 758. |
| ISP98 is named in the body but has no entry in the References. | A reader cannot find the rules for standby letters of credit from the article. | The publisher and a public page for ISP98 (International Standby Practices); no URL was opened for this revision. |
| The role of `tsrv.018` TradeStatusReport, as opposed to `tsrv.019` UndertakingStatusReport, is described only as reporting where a trade stands. | It is not clear which events or parties each report serves. | The message definition reports for `tsrv.018` and `tsrv.019`. |
| The prerequisites on MT messages, letters of credit, rules adopted by reference and advising banks come from general knowledge, not from the cited sources. | A background claim stated too broadly can mislead a reader new to trade finance. | A trade-finance reference, and the URDG 758 and ISP98 texts for the role of the advising party. |

## References

- [ISO 20022 message definitions catalogue and downloads](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1)
- [ISO 20022 trade services messages](https://www.iso20022.org/trade-services)
- [ICC — Uniform Rules for Demand Guarantees (URDG 758)](https://iccwbo.org/business-solutions/all-rules-guidelines/)
- [SWIFT — ISO 20022 for financial institutions](https://www.swift.com/standards/iso-20022)
- [Business Application Header (head.001) specification](https://www.iso20022.org/catalogue-messages/additional-content-messages/business-application-header)
- [Claude Code](https://claude.com/product/claude-code)

### Related articles

- [Credit Default Swaps - Overview]({{site.url_complet}}/2025/05/30/credit-default-swap-overview/)
