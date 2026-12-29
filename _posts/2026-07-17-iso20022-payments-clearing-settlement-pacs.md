---
layout: post
title: "ISO 20022 for Payments Clearing and Settlement — The pacs Message Set"
date:   2026-07-17
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: network programmation ISO20022
tags: iso20022 payments pacs credit-transfer rtgs cbpr
series: iso20022
series_order: 3
description: "How ISO 20022 moves money between banks in the pacs area: credit transfers that replace MT103 and MT202, direct debits, status, returns and reversals."
image: /assets/article/finance/iso20022-payments-clearing-settlement-pacs.png
isMath: false
---



Of all the areas in ISO 20022, this is the one the industry has spent the most effort migrating to. `pacs`, **payments clearing and settlement**, carries the interbank payments that move money between banks: the credit transfer behind a wire, the status report that confirms it, the return that sends it back. It is the heart of the global shift from the old SWIFT MT messages to ISO 20022 MX, and this article walks through its nine messages and the payment chain they sit in.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes the general structure of ISO 20022 and a few terms from interbank payments, recalled briefly here.

- **ISO 20022 message identifiers.** A message is named by its business area and number, such as `pacs.008`, followed in the full identifier by a variant and a version. The series overview, [ISO 20022 — A Map of the Financial Messaging Standard]({{site.url_complet}}/2026/07/17/iso20022-standard-overview/), explains the identifier and the business areas around `pacs`.
- **SWIFT MT and ISO 20022 MX.** MT messages are the numbered, fixed-format text messages that banks exchange over the SWIFT network, such as the MT103 customer transfer. ISO 20022 messages are called MX in the same context, and the MT-to-MX migration replaces the first with the second.
- **Clearing and settlement.** Clearing is the exchange and checking of payment instructions between banks; settlement is the final transfer of funds between their accounts, often at a central bank. The `pacs` area is named after both steps.
- **Debtor, creditor and their agents.** In ISO 20022 the payer is the debtor and the payee the creditor, and each one's bank is its agent. The debtor agent sends the payment and the creditor agent receives it, possibly through intermediary agents.
- **Correspondent banking.** A bank without direct access to a foreign payment system pays through an account it holds at a correspondent bank. A cross-border payment can therefore pass through a chain of banks, which is the setting of the cover payment described below.

## What pacs is for

`pacs` is the **financial-institution-to-financial-institution (FI to FI)** layer of payments: the messages banks exchange between themselves to clear and settle a payment. It sits between two neighbouring areas. Payment **initiation** by a customer lives in `pain`, where a company instructs its bank to pay. Payment **reporting** back to customers lives in `camt`, which carries the statement and notification of what happened. In the middle, `pacs` is how the banks move the money.

![A debtor's pain.001 initiation reaches bank A, which sends a pacs.008 through a clearing system or RTGS to bank B, and bank B notifies the creditor with a camt.054]({{site.url_complet}}/assets/article/finance/pacs-payment-chain-concept.png)

This central position is why `pacs` is the flagship of the MT-to-MX migration. Cross-border correspondent banking, through the CBPR+ guidelines, and domestic real-time gross settlement systems such as the Eurosystem's T2, the UK's CHAPS, and the US Fedwire, have moved or are moving their interbank traffic from MT messages to `pacs`. When people say a bank is "migrating to ISO 20022", they usually mean its `pacs` traffic.

## The pacs message catalogue

The nine messages divide into credit transfers, direct debits, status and exception handling, and a settlement request.

| Identifier | Message | Replaces (MT) |
|------------|---------|---------------|
| `pacs.008` | FIToFICustomerCreditTransfer | MT103 |
| `pacs.009` | FinancialInstitutionCreditTransfer | MT202 / MT202COV |
| `pacs.003` | FIToFICustomerDirectDebit | MT104 |
| `pacs.010` | FinancialInstitutionDirectDebit | — |
| `pacs.002` | FIToFIPaymentStatusReport | MT199 / status |
| `pacs.028` | FIToFIPaymentStatusRequest | — |
| `pacs.004` | PaymentReturn | MTn03 return |
| `pacs.007` | FIToFIPaymentReversal | MTn92 reversal |
| `pacs.029` | MultilateralSettlementRequest | — |

The **credit transfers** are the core:

- The `pacs.008` **FIToFICustomerCreditTransfer** carries a payment on behalf of customers, the interbank leg of a wire and the ISO 20022 successor to the MT103.
- The `pacs.009` **FinancialInstitutionCreditTransfer** moves funds between the banks themselves, replacing the MT202, including the cover payment (MT202COV) that settles the interbank side of a customer transfer.

The other groups complete the catalogue:

- The **direct debits** (`pacs.003`, `pacs.010`) pull funds rather than push them.
- The **status** messages, the `pacs.002` report and the `pacs.028` request, communicate whether a payment was accepted, rejected, or is pending.
- The **exception** messages either return a payment that cannot be applied, with `pacs.004`, or reverse one sent in error, with `pacs.007`.
- The `pacs.029` **MultilateralSettlementRequest** supports settling a set of obligations together.

### Anatomy of a credit transfer

A `pacs.008` opens with a **group header** (`GrpHdr`) carrying the message identifier, creation timestamp, the number of transactions, and settlement information for the batch. Below it, each **credit transfer transaction** (`CdtTrfTxInf`) carries the payment: a payment identification with end-to-end and transaction references, the interbank settlement amount, the charge bearer, and the chain of parties: the debtor and its agent, the creditor and its agent, and any intermediary agents. It also carries structured remittance information that tells the creditor what the payment is for.

That structured remittance data is one of the migration's main prizes: where an MT103 squeezed payment details into limited free-text lines, a `pacs.008` carries them in typed, machine-readable fields.

## The payment chain, message by message

The messages come together in a straightforward interbank credit transfer.

![Sequence between bank A, a clearing system or RTGS and bank B: a forwarded pacs.008, a pacs.002 status back to bank A, an optional pacs.004 return and an optional pacs.007 reversal]({{site.url_complet}}/assets/article/finance/pacs-credit-transfer-workflow.png)

**The transfer.** The debtor's bank sends a `pacs.008` **FIToFICustomerCreditTransfer** toward the creditor's bank, routed through a clearing system or RTGS. The message names the parties, the amount, and the remittance detail, and the settlement moves the funds between the banks' accounts at the settlement agent.

**The status.** The creditor's bank (or an intermediary) reports the outcome with a `pacs.002` **FIToFIPaymentStatusReport**: accepted, rejected, or pending, with a reason if rejected. A bank that wants to know a payment's status can ask with a `pacs.028` **FIToFIPaymentStatusRequest**. Status reporting is how the sending bank learns whether its payment reached and was accepted by the beneficiary's bank.

**The exceptions.** Not every payment can be applied. If the creditor's bank cannot credit the beneficiary, for example because the account is closed, it sends the funds back with a `pacs.004` **PaymentReturn**, which moves the money in the reverse direction with a reason. If a bank realises it sent a payment in error, it can reverse it with a `pacs.007` **FIToFIPaymentReversal**. The two differ in who initiates and why: a return is the receiver declining, a reversal is the sender withdrawing.

## Conclusion

The `pacs` business area is the interbank engine of payments. Its nine messages move money between banks: the customer and institution credit transfers that replace the MT103 and MT202, the direct debits that pull funds, the status reports that confirm outcomes, and the return and reversal messages that handle payments that cannot stand.

It sits between customer initiation in `pain` and customer reporting in `camt`, and because it carries the interbank traffic that market infrastructures and correspondent banking run on, it is the centre of gravity of the whole MT-to-MX migration. Read next to `pain`, `camt`, and the Business Application Header that routes it, `pacs` is where an ISO 20022 payment settles.

The diagram summarises those claims: the four groups of `pacs` messages, the areas on each side of it, and why it is the centre of the migration.

![pacs sits between pain initiation and camt reporting, is wrapped and routed by the head.001 header, groups credit transfers, direct debits, status reports and returns or reversals, and carries the interbank traffic of market infrastructures and correspondent banking, which makes it the centre of the MT-to-MX migration]({{site.url_complet}}/assets/article/finance/iso20022-payments-clearing-settlement-pacs-conclusion.png)

![Mindmap of the ISO 20022 pacs area covering its role, credit transfers, direct debits, status and exceptions, multilateral settlement and the neighbouring pain and camt areas]({{site.url_complet}}/assets/article/finance/iso20022-payments-clearing-settlement-pacs.png)

## Annex

### Key Terms

The table defines the payment terms the article uses, from the business area and its main messages to the infrastructures that run them.

| Term | Definition |
|------|------------|
| **pacs** | The ISO 20022 payments clearing and settlement business area, carrying interbank (FI-to-FI) payments across nine messages. |
| **FIToFI credit transfer (`pacs.008`)** | The interbank credit transfer on behalf of customers, the ISO 20022 successor to the SWIFT MT103. |
| **FI credit transfer (`pacs.009`)** | The credit transfer between banks for their own account, replacing the MT202, including the cover payment. |
| **Cover payment** | The interbank settlement leg (MT202COV) that funds a customer credit transfer routed through correspondents. |
| **Payment status report (`pacs.002`)** | The message reporting whether a payment was accepted, rejected, or is pending. |
| **Payment return (`pacs.004`)** | The message sending funds back when the receiving bank cannot apply the payment. |
| **Payment reversal (`pacs.007`)** | The message by which the sending bank withdraws a payment it sent in error. |
| **Group header (`GrpHdr`)** | The header of a pacs message carrying the message identifier, timestamp, transaction count, and settlement information. |
| **CBPR+** | The cross-border payments and reporting market-practice guidelines governing correspondent-banking use of ISO 20022. |
| **RTGS** | A real-time gross settlement system, such as T2, CHAPS, or Fedwire, that settles interbank payments individually. |

## Frequently Asked Questions

**Q: What is the difference between pacs, pain, and camt?**

They are three stages of a payment. `pain` (payments initiation) is how a customer instructs its bank to make a payment. `pacs` (payments clearing and settlement) is how banks exchange and settle that payment between themselves. `camt` (cash management) is how the resulting balances and entries are reported back to customers.

A single transfer is initiated with a `pain` message, carried between banks with a `pacs.008`, and reported to the payer and payee with `camt` statements and notifications. `pacs` is the interbank middle of the chain.

**Q: What is the difference between pacs.008 and pacs.009?**

Both are credit transfers, but they move different money. The `pacs.008` FIToFICustomerCreditTransfer carries a payment made on behalf of customers, the interbank leg of a customer wire, and replaces the MT103. The `pacs.009` FinancialInstitutionCreditTransfer moves funds between the banks for their own account, replacing the MT202, and includes the cover payment that settles the interbank side of a customer transfer routed through correspondents. In short, `pacs.008` is a customer payment between banks, and `pacs.009` is a bank-to-bank payment.

**Q: Why is pacs the centre of the MT-to-MX migration?**

Because it carries the interbank payment traffic that market infrastructures and correspondent banking depend on. The migration from SWIFT MT messages to ISO 20022 MX is driven by cross-border guidelines (CBPR+) and by domestic real-time gross settlement systems such as T2, CHAPS, and Fedwire, and the messages they are switching are the interbank credit transfers and status reports, which are `pacs`.

When a bank is described as migrating to ISO 20022, it is chiefly migrating its `pacs` traffic, which is why this area receives the most attention.

**Q: What is the difference between a payment return and a payment reversal?**

They both undo a payment but from opposite ends. A `pacs.004` PaymentReturn is initiated by the receiving side: the creditor's bank cannot apply the funds, for example because the account is closed, so it sends the money back with a reason. A `pacs.007` FIToFIPaymentReversal is initiated by the sending side: the bank that sent the payment realises it did so in error and withdraws it.

A return is the receiver declining the money; a reversal is the sender taking it back.

**Q: What does a bank gain from structured remittance information in a pacs.008?**

Automated reconciliation. An MT103 carried payment details in a few limited free-text lines, which a beneficiary often had to read and interpret by hand to match a payment to an invoice. A `pacs.008` carries the same details in typed, structured fields, including structured remittance information, so the beneficiary's system can match the payment to what it settles automatically. This richer data is one of the main practical benefits of the migration, alongside longer identifiers and clearer party information.

**Q: How does pacs relate to the Business Application Header?**

A `pacs` message travels wrapped in a Business Application Header (`head.001`), which carries the routing and control data: who is sending it, to whom, which message definition it is, and a signature. The header lets a clearing system or RTGS route and validate the payment without parsing its content, and it identifies the exact `pacs` version so the receiver can process it.

In the market infrastructures that run `pacs` traffic, the header is a required envelope, which is why interbank ISO 20022 payments are always a header plus a `pacs` payload.

## Gaps

The points below are not settled by the sources cited in this article and should be checked before relying on it.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The "Replaces (MT)" column has no mapping source, and one row is wrong. MT192 and MT292, the MTn92 requests for cancellation, map to `camt.056`, not to `pacs.007`; no MT message is mapped to the `pacs.007` reversal. For `pacs.002`, MT199 was the free-format message banks used to reject payments, and the MT195/196/199 family had no published ISO 20022 equivalent in 2023, so "MT199 / status" describes practice, not a mapping. "MTn03" names no MT message type; before `pacs.004`, returns of funds were also handled with MT199. The MT103 and MT202 rows match Clearstream's table; the MT202COV and MT104 rows were not checked. | A migration project that follows the column would send a reversal where a cancellation request is expected. | Clearstream Banking, [Cross-border Payments and Reporting (CBPR+) Introduction note](https://www.clearstream.com/resource/blob/3231256/c7b135d8e7da6dfda223b8b02810b43d/c22033-intro-note-data.pdf), sections 2.1 to 2.3 (April 2023, accessed 2026-12-29); J.P. Morgan, [ISO 20022 FAQs](https://www.jpmorgan.com/insights/payments/fx-cross-border/iso-20022-faqs) (undated, accessed 2026-12-29), sections 3.2, 3.5 and 3.6; the CBPR+ usage guidelines on SWIFT MyStandards (registration needed, not opened). |
| The article names no version of the messages, such as the `pacs.008` version whose group header and transaction blocks it describes. On 2026-12-29 the catalogue's current versions are `pacs.008.001.14`, `pacs.009.001.13`, `pacs.002.001.16` (with `.12` still listed), `pacs.004.001.15` and `pacs.007.001.14`. | CBPR+, T2, CHAPS and Fedwire each pin a version, and fields differ between versions. | Check the current versions in the [ISO 20022 message definitions catalogue](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1) and the version each infrastructure requires. |
| The migration status of T2, CHAPS and Fedwire ("have moved or are moving") carries no date. | A reader cannot tell which systems already run on `pacs` and which still accept MT. | Read the [ECB TARGET Services page](https://www.ecb.europa.eu/paym/target/consolidation/html/index.en.html) for T2, and the Bank of England and Federal Reserve pages for CHAPS and Fedwire, which this article does not cite (no URL known here). |
| The `pacs.029` and the `pacs.010` FinancialInstitutionDirectDebit are listed but not explained or tied to a use. The catalogue names `pacs.029.001.02` MultilateralSettlementV02, submitted by the Bank of England, not "MultilateralSettlementRequest" as the table, the body and the mindmap say. | A reader searching the catalogue for the article's name finds nothing. | ISO 20022 Registration Authority, [ISO 20022 Message Definitions](https://www.iso20022.org/iso-20022-message-definitions), `pacs` set (undated, accessed 2026-12-29); the message definition reports linked from it. |
| The FAQ says the Business Application Header is a required envelope "in the market infrastructures that run `pacs` traffic", so that interbank payments are "always" a header plus a payload, and that it carries a signature. ISO 20022 makes the header optional and leaves the choice to each community; in May 2020 TARGET2, CHAPS, Fedwire, EURO1, CHIPS, Payments Canada and SWIFT FINplus were expected to use it. The signature element is optional ([0..1]). | Whether `head.001` is mandatory, and whether it is signed, depends on each infrastructure's rules, not on the standard. | ISO 20022 Technical Support Group, [ISO 20022 Business Application Header, Frequently Asked Questions](https://www.iso20022.org/sites/default/files/2020-10/BAH_FAQ_v11.pdf), questions 7 and 8 (2020-10-21, accessed 2026-12-29); ISO 20022 Registration Authority, [BusinessApplicationHeaderV04](https://www.iso20022.org/standardsrepository/type/BusinessApplicationHeaderV04) (undated, accessed 2026-12-29); the CBPR+ and T2 usage guidelines. |
| The prerequisites recall MT and MX, clearing and settlement, the debtor and creditor agents and correspondent banking from general knowledge, not from a cited source. | These definitions frame the article, and a reader may rely on them. | Verify each against the [SWIFT ISO 20022 programme](https://www.swift.com/standards/iso-20022/iso-20022-programme) material and the [ISO 20022 payments messages](https://www.iso20022.org/payments) page. |

## References

- [ISO 20022 message definitions catalogue and downloads](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1)
- [ISO 20022 payments messages](https://www.iso20022.org/payments)
- [SWIFT — ISO 20022 for financial institutions and CBPR+](https://www.swift.com/standards/iso-20022/iso-20022-programme)
- [ECB — TARGET Services (T2) and ISO 20022](https://www.ecb.europa.eu/paym/target/consolidation/html/index.en.html)
- [Business Application Header (head.001) specification](https://www.iso20022.org/catalogue-messages/additional-content-messages/business-application-header)
- [Claude Code](https://claude.com/product/claude-code)

### Related articles

- [Canton Network — Architecture, Privacy Model, and Comparison with Ethereum, Railgun, Zcash, Zama fhEVM, and Besu]({{site.url_complet}}/2026/05/12/canton-network-architecture/)
