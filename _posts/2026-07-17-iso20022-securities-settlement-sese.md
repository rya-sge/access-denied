---
layout: post
title: "ISO 20022 for Securities Settlement — The sese Message Set"
date:   2026-07-17
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: network programmation ISO20022
tags: iso20022 securities sese settlement dvp csd t2s
series: iso20022
series_order: 6
description: "ISO 20022's sese area: the sese.023 settlement instruction, matching, allegements and confirmation at a CSD, plus repo, transfers and the CSDR buy-in advice."
image: /assets/article/finance/iso20022-securities-settlement-sese.png
isMath: false
---



When a securities trade is agreed, it is not complete until the securities move from seller to buyer and the cash moves the other way. That final step, at a central securities depository or a custodian, is **settlement**, and ISO 20022 models it in the `sese` business area. This is where the earlier stages land: a clearing obligation, a collateral delivery, an FX-funded purchase all end in a `sese` settlement instruction. This article walks through the area's core settlement lifecycle, its securities-financing and transfer families, and the regulatory messages that surround a failed settlement.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes the following background on the standard and on the securities post-trade chain.

- **ISO 20022 message identifiers.** Every message type has a four-part identifier made of the business area, the message number, a variant and a version, as the [series overview]({{site.url_complet}}/2026/07/17/iso20022-standard-overview/) explains. This article names messages by area and number only, such as `sese.023`.
- **Central securities depository (CSD).** The institution that keeps the issuer-level record of a security and settles transfers between its participants, typically banks and custodians. It is the settlement system that receives and matches the `sese` instructions.
- **Clearing before settlement.** In the [secl area]({{site.url_complet}}/2026/07/17/iso20022-securities-clearing-secl/), a central counterparty (CCP) turns its members' trades into settlement obligations. This article starts where those obligations are handed to settlement.
- **Trade date and settlement date.** A trade is agreed on the trade date and settled, securities against cash, on a later intended settlement date. Between the two, either side may still fail to deliver.
- **Repo and securities lending.** In a repo one party sells securities and agrees to buy them back later, which amounts to borrowing cash against collateral, as the [article on the EU Money Market Fund Regulation]({{site.url_complet}}/2026/10/01/eu-money-market-fund-regulation-2017-1131/) explains; in securities lending the securities themselves are lent against collateral and returned later.
- **Principal risk.** The risk that one party hands over its securities or its cash and never receives the other leg. Delivery versus payment, described in the body, is the mechanism that removes it.
- **CSDR settlement discipline.** The EU Central Securities Depositories Regulation (CSDR) penalises settlement fails, with cash penalties reported in the [semt area]({{site.url_complet}}/2026/07/17/iso20022-securities-management-semt/) and, for a delivery that keeps failing, a buy-in.

## What sese does

`sese` carries the instructions and responses that settle securities. A participant tells its CSD or custodian to deliver or receive a quantity of a security against payment, or free of payment, and the settlement system matches that instruction with the counterparty's mirror image, holds it until the intended settlement date, and moves the securities and cash. `sese` is the instruction-and-confirmation language for that process, the active counterpart to the reporting area `semt` and the downstream end of the clearing area `secl`.

The central mechanism is **matching**. Settlement is instructed by both sides independently: the deliverer sends an instruction to deliver, the receiver sends one to receive, and the CSD compares them on the key economic terms. Only when they match does the transaction settle. This two-sided design is what makes settlement safe, and it shapes most of the messages in the area.

## The settlement instruction

The heart of `sese` is the **`sese.023` SecuritiesSettlementTransactionInstruction**, the message a participant sends to settle a trade. Its structure names everything the CSD needs to match and settle.

![Blocks of a sese.023 settlement instruction from top to bottom: TxId, settlement type and parameters (DvP or FoP, deliver or receive), trade details, ISIN, quantity and account, then settlement parties and amount]({{site.url_complet}}/assets/article/finance/sese-instruction-anatomy-concept.png)

- **Transaction identification (`TxId`)** uniquely names the instruction.
- **Settlement type and additional parameters (`SttlmTpAndAddtlParams`)** state whether it is delivery versus payment or free of payment, and whether the participant delivers or receives.
- **Trade details (`TradDtls`)** carry the trade date and the intended settlement date.
- **Financial instrument identification (`FinInstrmId`)** names the security, normally by ISIN.
- **Quantity and account details (`QtyAndAcctDtls`)** give the quantity and the safekeeping account.
- **Settlement parameters, delivering and receiving parties, and the settlement amount** complete the instruction with the settlement conditions and the cash leg.

**Delivery versus payment (DvP)** is the key idea in those parameters: the securities move only if the cash moves, and vice versa, so neither side is left having given up one without receiving the other. Free of payment (FoP) settles the securities alone, used when cash is handled separately or not at all.

## The settlement lifecycle

The core messages trace an instruction from submission to settlement.

![Sequence between deliverer, CSD and receiver: both send sese.023, the CSD answers with sese.024, alleges with sese.028 when one side is missing, confirms with sese.025, and accepts sese.030 or sese.020 changes]({{site.url_complet}}/assets/article/finance/sese-settlement-lifecycle-workflow.png)

**Instruct and match.** Both participants send their `sese.023` instructions to the CSD. The CSD reports progress in a `sese.024` **SecuritiesSettlementTransactionStatusAdvice**, which carries the transaction through statuses such as matched, pending, and failing. Where only one side has instructed, the CSD warns the other with a `sese.028` **SecuritiesSettlementTransactionAllegementNotification**, a "someone has instructed a trade against you, please instruct your side" message, withdrawn by a `sese.029` allegement removal advice if the alleged trade is dropped.

**Settle or reverse.** On the intended settlement date, once the transaction is matched and the securities and cash are available, the CSD settles it and reports a `sese.025` **SecuritiesSettlementTransactionConfirmation** to each side. If a settled transaction must later be undone, a `sese.026` **reversal advice** reports the reversal. Some transactions are not instructed by a participant at all but generated by the system, for example from a corporate action or a realignment, and those are announced with a `sese.032` **generation notification**.

**Modify and cancel.** A matched instruction is not frozen. A participant can change it or withdraw it, and each kind of request has its own status advice:

- **Settlement conditions**, for example placing the instruction on hold or releasing it: a `sese.030` **conditions modification request**, answered by a `sese.031` status advice.
- **Other details**: a `sese.038` modification request and its `sese.039` advice.
- **Cancellation**: a `sese.020` cancellation request, tracked by the `sese.027` cancellation status advice.

Because a cancellation of a matched trade affects both sides, the counterparty's agreement can be sought, and the `sese.040` **counterparty response** carries it.

## Securities financing

Repo and securities-lending transactions settle through their own `sese` family, because they have two legs (an opening and a closing) rather than one. The **`sese.033` SecuritiesFinancingInstruction** instructs the financing transaction, the **`sese.034` status advice** reports its progress, the **`sese.035` confirmation** confirms settlement, and the **`sese.036` modification instruction** changes it, for example to adjust the closing leg or the rate. The family lets a repo or stock loan be settled and managed with the same rigour as an outright trade.

## Transfers

A separate group moves an entire position or portfolio between accounts rather than settling a trade. These are the messages used to move assets from one custodian or fund platform to another.

- **Transfer in and out** (`sese.001` to `sese.011`) instruct, confirm, cancel, and reverse the transfer of a holding into or out of an account, with status reports for each.
- **Portfolio transfer** (`sese.012` to `sese.014`) moves a whole portfolio, coordinating the many individual holdings it contains. The `sese.037` notification and the `sese.043` completion message belong to the same family.
- **Account holding information** (`sese.018`, `sese.019`) requests and provides the list of holdings to be transferred, so the receiving side knows what is coming.

## Settlement discipline and buy-in

Settlement fails carry regulatory consequences, and `sese` includes the messages for one of them. The **`sese.041` BuyInRegulatoryAdvice** and its **`sese.042` response** communicate a regulatory buy-in, the CSDR mechanism under which a persistently failing delivery is closed out by buying the securities in the market at the failing party's cost. These sit next to the penalty reporting in the `semt` area to give the settlement-discipline regime its message support.

## Conclusion

The `sese` business area is where a securities trade finally happens. Its core is the `sese.023` settlement instruction and the matched lifecycle around it: instruct, match, allege the missing side, modify or cancel, then settle and confirm, or reverse.

Around that core sit the securities-financing family for repo and stock lending, the transfer family for moving positions and whole portfolios between accounts, and the buy-in advice that supports the settlement-discipline regime. Read together with the clearing area `secl` that feeds it, the collateral area `colr` whose deliveries it performs, and the reporting area `semt` that describes its results, `sese` is the settlement engine at the end of the securities post-trade chain.

The diagram summarises the area: the areas that feed the core lifecycle, its steps, the families around it, and the reporting area that describes the results.

![Summary of sese: secl obligations and colr deliveries feed the sese.023 lifecycle of instruct, match, allege, modify or cancel, settle and confirm, or reverse, with financing, transfers and buy-in around it and semt reporting results]({{site.url_complet}}/assets/article/finance/sese-conclusion-summary-concept.png)

![Mindmap of the sese area covering the settlement transaction, matching and allegement, modify and cancel, securities financing, the regulatory buy-in, transfers and the settlement model]({{site.url_complet}}/assets/article/finance/iso20022-securities-settlement-sese.png)

## Annex

### Key Terms

The table defines the terms the article uses for settlement instructions, their lifecycle and the related families.

| Term | Definition |
|------|------------|
| **sese** | The ISO 20022 securities settlement business area, covering settlement instructions, financing, transfers, and settlement-discipline messages. |
| **Settlement instruction (`sese.023`)** | The message instructing a CSD or custodian to deliver or receive a security, carrying the instrument, quantity, account, dates, and parties. |
| **Matching** | The comparison of the two counterparties' mirror-image instructions on their key terms, required before a transaction can settle. |
| **Delivery versus payment (DvP)** | Settlement in which the securities move only if the cash moves, so neither side gives up one leg without the other. |
| **Free of payment (FoP)** | Settlement of the securities alone, with cash handled separately or not at all. |
| **Intended settlement date (ISD)** | The date on which a matched transaction is due to settle. |
| **Allegement (`sese.028`)** | A notification that a counterparty has instructed a trade against an account whose owner has not yet instructed its side. |
| **Settlement confirmation (`sese.025`)** | The message confirming that a transaction has settled, sent to each side. |
| **Securities financing (`sese.033`)** | The instruction family for repo and securities-lending transactions, which settle in two legs. |
| **Regulatory buy-in (`sese.041`)** | The CSDR mechanism, advised through `sese.041`/`sese.042`, that closes out a persistently failing delivery by buying the securities in the market. |

## Frequently Asked Questions

**Q: Why must a settlement transaction be matched before it settles?**

Because settlement is instructed by both sides independently, and matching is the check that they agree. The deliverer sends an instruction to deliver and the receiver one to receive, and the CSD compares them on the key economic terms: the security, the quantity, the settlement date, the amount, and the parties.

Only when the two line up does the transaction settle. This two-sided confirmation prevents one participant's error or unilateral instruction from moving securities and cash that the other side never agreed to.

**Q: What does delivery versus payment mean, and where is it set in a sese.023?**

Delivery versus payment (DvP) means the securities and the cash move together or not at all: the delivery of securities is conditioned on the payment, and vice versa, so neither party is left having given up its leg without receiving the other.

It is set in the settlement type and additional parameters (`SttlmTpAndAddtlParams`) of the `sese.023` instruction, which state whether the transaction is DvP or free of payment and whether the participant delivers or receives. DvP is the mechanism that removes principal risk from settlement.

**Q: What is an allegement, and which message carries it?**

An allegement is the CSD telling a participant that its counterparty has instructed a trade against the participant's account, but the participant has not yet instructed its own side. It is effectively a prompt: "someone is expecting you to settle this, please instruct." It is carried by the `sese.028` SecuritiesSettlementTransactionAllegementNotification, and if the alleged trade is later dropped, a `sese.029` allegement removal advice withdraws it. Allegements are how a participant learns about a pending settlement it has not yet matched.

**Q: How does securities settlement differ from securities financing in sese?**

An outright settlement moves securities against cash once, and is handled by the core `sese.023` instruction and its lifecycle. A financing transaction, a repo or a securities loan, has two legs: an opening leg that lends the securities or cash and a closing leg that returns them later.

Because of that two-legged shape, financing has its own family: `sese.033` instructs it, `sese.034` reports status, `sese.035` confirms, and `sese.036` modifies it. The separate family lets the standard capture the opening and closing legs and the financing terms that an outright trade does not have.

**Q: How does sese connect to the clearing, collateral, and reporting areas?**

`sese` is the settlement step the others feed into or read from. The clearing area `secl` ends with a settlement obligation that becomes a `sese.023` instruction. The collateral area `colr` agrees which assets move in a margin call, and their delivery is performed by `sese`.

The reporting area `semt` then describes the results: a `sese.023` instruction still to settle appears on a `semt.018` pending report, and a `sese.028` allegement appears on a `semt.019` allegement report. `sese` is the engine; the others instruct it, cover it, or report on it.

**Q: What regulatory messages does sese include for settlement fails?**

It includes the buy-in advice pair. Under the CSDR settlement-discipline regime, a delivery that keeps failing can be closed out by buying the securities in the market at the failing party's cost, and the `sese.041` BuyInRegulatoryAdvice and `sese.042` response communicate that regulatory buy-in. They complement the cash penalties reported in the `semt` area through `semt.044`, so the two areas together support the fails regime: penalties for the delay and a buy-in to force the delivery.

## Gaps

These points are not settled by the article or its cited sources and should be checked before relying on it.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| T2S appears in the tags, the mindmap and the references, but the body never says how TARGET2-Securities uses `sese`. | A reader looking for the T2S angle finds no explanation, and the mindmap shows a topic the text does not cover. | The [ECB page on TARGET2-Securities (T2S)](https://www.ecb.europa.eu/paym/target/t2s/html/index.en.html) and the T2S message documentation it points to. |
| The article gives no total for the area. On 2026-12-29 the catalogue has 40 `sese` message numbers: `sese.001` to `sese.014`, `sese.018` to `sese.043`, with no `sese.015` to `sese.017` and nothing above `sese.043`. `sese.020` to `sese.040` each come in a `.001` and a `.002` variant, and the `.001` variants of `sese.020` to `sese.023` are filed in the `semt` set. The two numbers the article does not describe are `sese.021` SecuritiesTransactionStatusQuery and `sese.022` SecuritiesStatusOrStatementQueryStatusAdvice. | The family map is complete apart from those two queries. | ISO 20022 Registration Authority, [ISO 20022 Message Definitions](https://www.iso20022.org/iso-20022-message-definitions?page=1), `sese` and `semt` sets (undated, accessed 2026-12-29). |
| The article names messages without their variant and version. | Block names such as `SttlmTpAndAddtlParams` can change between versions, so a reader cannot tell which release the anatomy follows. | ISO 20022 Registration Authority, [ISO 20022 Message Definitions](https://www.iso20022.org/iso-20022-message-definitions?page=1), `sese` and `semt` sets (undated, accessed 2026-12-29): `sese.023.001.13` SecuritiesSettlementTransactionInstruction. |
| The fields the CSD compares when matching are listed in the FAQ (security, quantity, settlement date, amount, parties) without a source. | Which fields must match, and with what tolerance, decides whether two instructions settle. | The matching rules of the CSD concerned, for T2S starting from the [ECB T2S page](https://www.ecb.europa.eu/paym/target/t2s/html/index.en.html). |
| The buy-in section does not say whether the CSDR buy-in regime applies today, and cites the CSDR only through the [ESMA settlement page](https://www.esma.europa.eu/policy-activities/post-trading/settlement). Regulation (EU) 2023/2845 (CSDR Refit) rewrote Article 7: mandatory buy-ins now apply only to instruments the Commission names in an implementing act, under the conditions that article sets. The message definition also differs from the body's wording: `sese.041` is sent by the account owner to its account servicer, ending at a CSD, to notify the results of buy-in transactions executed under the CSDR regime. | A reader cannot tell whether `sese.041` and `sese.042` are used in production, nor who sends them. | [Regulation (EU) No 909/2014](https://eur-lex.europa.eu/eli/reg/2014/909/oj) of 23 July 2014 and [Regulation (EU) 2023/2845](https://eur-lex.europa.eu/eli/reg/2023/2845/oj) of 13 December 2023 (both accessed 2026-12-29); ISO 20022 Registration Authority, [BuyInRegulatoryAdviceV02](https://www.iso20022.org/standardsrepository/type/BuyInRegulatoryAdviceV02) (undated, accessed 2026-12-29). |
| The article says the counterparty's agreement "can be sought" for a cancellation without saying when it is required. | Cancelling a matched instruction unilaterally may not be possible, which matters to a participant correcting an error. | The `sese.020` and `sese.040` definitions in the [ISO 20022 catalogue](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1) and the CSD's cancellation rules. |
| The prerequisites (CSD, CCP netting into obligations, trade and settlement dates, securities lending, principal risk, the CSDR expansion) are recalled from general knowledge. The CSD, CCP, principal-risk and delivery-versus-payment statements match the CPMI glossary, and the CSDR title matches the EUR-Lex text above; the securities-lending and trade-date bullets were not checked. | A wrong background definition would mislead the reader before the body starts. | [CPMI glossary](https://www.bis.org/committees/cpmi/glossary) (BIS, accessed 2026-12-29). |
| The lifecycle figure draws the `sese.028` allegement after the `sese.024` "matched" status. The allegement is sent when the servicer could not find the account owner's own instruction, so it comes before matching, never after it. | A reader following the figure may expect an allegement on a matched trade. | ISO 20022 Registration Authority, [SecuritiesSettlementTransactionAllegementNotificationV12](https://www.iso20022.org/standardsrepository/type/SecuritiesSettlementTransactionAllegementNotificationV12), scope (undated, accessed 2026-12-29). |

## References

- [ISO 20022 message definitions catalogue and downloads](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1)
- [ISO 20022 securities messages](https://www.iso20022.org/securities)
- [SWIFT — ISO 20022 for financial institutions](https://www.swift.com/standards/iso-20022)
- [ECB — TARGET2-Securities (T2S)](https://www.ecb.europa.eu/paym/target/t2s/html/index.en.html)
- [ESMA — CSDR settlement discipline and buy-in regime](https://www.esma.europa.eu/policy-activities/post-trading/settlement)
- [Business Application Header (head.001) specification](https://www.iso20022.org/catalogue-messages/additional-content-messages/business-application-header)
- [Claude Code](https://claude.com/product/claude-code)

### Related articles

- [The EU Money Market Fund Regulation (EU) 2017/1131 — Fund Types, Portfolio Rules, Valuation and Liquidity Tools]({{site.url_complet}}/2026/10/01/eu-money-market-fund-regulation-2017-1131/)
- [Canton Network — Architecture, Privacy Model, and Comparison with Ethereum, Railgun, Zcash, Zama fhEVM, and Besu]({{site.url_complet}}/2026/05/12/canton-network-architecture/)
- [Tokenised Money Market Funds in the EU — What Regulation 2017/1131 Requires of an On-Chain Share Class]({{site.url_complet}}/2026/10/01/tokenised-money-market-funds-eu-mmf-regulation/)
