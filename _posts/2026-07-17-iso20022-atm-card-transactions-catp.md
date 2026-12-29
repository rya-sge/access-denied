---
layout: post
title: "ISO 20022 for ATM Card Transactions — The catp Message Set"
date:   2026-07-17
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: network programmation ISO20022
tags: iso20022 atm cards catp payments security
series: iso20022
series_order: 14
description: "The ISO 20022 catp messages between an ATM and its host: withdrawals, deposits, transfers, inquiries, PIN changes, two-phase completion, encryption and MAC."
image: /assets/article/finance/iso20022-atm-card-transactions-catp.png
isMath: false
---



Most ISO 20022 business areas describe messages between banks and market infrastructures. The `catp` area is different: it describes the conversation between a single **ATM** and the **host** that authorises what it does. Every cash withdrawal, balance inquiry, deposit, transfer, and PIN change is a short, protected exchange of `catp` messages. This article walks through the seventeen messages in the ATM card transactions package (`catp.001` to `catp.017`), the request-then-confirm pattern they follow, and the message-level security that card messaging carries and most other ISO 20022 areas do not.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes the general structure of ISO 20022 and a few terms from card security, recalled briefly here.

- **ISO 20022 message identifiers.** A message is named by its business area and number, such as `catp.001`, followed in the full identifier by a variant and a version. The series overview, [ISO 20022 — A Map of the Financial Messaging Standard]({{site.url_complet}}/2026/07/17/iso20022-standard-overview/), explains the identifier and the business areas; this article cites the area and number only.
- **XML tag names.** ISO 20022 XML abbreviates each element name, so `XchgId` stands for exchange identifier and `SctyTrlr` for security trailer. The names in parentheses in this article are those tags.
- **Authorisation hold and reversal.** An approved card authorisation reserves the amount on the cardholder's account without debiting it yet. A reversal cancels that reservation, or a debit already made, when the transaction did not happen as authorised.
- **PIN block.** The PIN a cardholder types is never sent as typed: the terminal formats it into a fixed-size block and encrypts that block before it leaves the device.
- **Message authentication code (MAC).** A MAC is a keyed checksum computed over a message with a secret key that sender and receiver share. A receiver that recomputes it detects any change, and knows the message came from a holder of the key. The site's [HMAC article]({{site.url_complet}}/2024/11/27/hmac/) explains one MAC construction.
- **Keys shared in advance.** Both the encryption of the body and the MAC rely on secret keys the ATM and its host already hold. How those keys get there is a management task, outside the transaction messages this article describes.

## What catp is for

The card world is usually drawn as four corners: the cardholder, the acceptor (here the ATM), the acquirer, and the issuer. The `catp` business area covers the first leg of that chain, between the ATM and the acquiring **ATM Manager**, the host that drives the terminal and authorises transactions, forwarding to the card scheme and issuer when needed. It is one of two ISO 20022 areas for automated teller machines. Its sibling `caam` handles **management**: configuration, cryptographic key download, diagnostics, and reconciliation. `catp` handles the **transactions** themselves.

![The cardholder uses the ATM, which exchanges catp requests and responses with the ATM Manager host, which forwards authorisations to the acquirer and issuer over the card scheme rails, while caam handles configuration and key download]({{site.url_complet}}/assets/article/finance/catp-atm-topology-concept.png)

This positioning explains why `catp` looks unlike, say, the collateral or clearing areas. It is a real-time device protocol. The messages are short, they are exchanged in tightly correlated pairs, and they carry data that must never travel in the clear, such as the customer's PIN. The design reflects decades of card-network practice carried into an ISO 20022 syntax.

## The anatomy of a catp message

Every `catp` message shares the same three-part shape, visible directly in the schemas. Taking the withdrawal request (`catp.001`), the top-level structure is a header, a body, and a security trailer.

![A catp.001 withdrawal request made of a header with the message function and exchange identifier, a body that is either clear or encrypted, and a security trailer carrying a MAC]({{site.url_complet}}/assets/article/finance/catp-message-anatomy-concept.png)

- **Header (`Hdr`, type `Header31`)** carries the message function (`MsgFctn`), the protocol version (`PrtcolVrsn`), an exchange identifier (`XchgId`), a creation timestamp (`CreDtTm`), and the initiating party (`InitgPty`). The exchange identifier is what ties a response back to its request and a completion back to its authorisation.
- **Body**, which the schema models as a choice: the message carries *either* a clear body (`ATMWdrwlReq`) *or* a protected one (`PrtctdATMWdrwlReq`). The protected form wraps the same content in a `ContentInformationType10` structure, which is ISO 20022's envelope for enveloped and authenticated data (encryption plus integrity).
- **Security trailer (`SctyTrlr`, type `ContentInformationType15`)** carries a **MAC** computed over the message, so the receiver can detect any tampering in transit.

This built-in protection is the feature that distinguishes card messaging. Because a withdrawal request contains the encrypted PIN block and card data, the protocol assumes a hostile network: the sensitive body is encrypted, and the whole message is authenticated with a MAC. The keys that make this work are provisioned separately, through the `caam` ATM management area, and are out of scope for the transaction messages themselves.

## The catp message catalogue

The ATM card transactions package defines seventeen messages. They fall into a handful of operations, and within each operation they follow one of two patterns: a two-message **request/response** for authorisation, and, for anything that physically dispenses or accepts value, an additional two-message **completion advice/acknowledgement** that reports the physical outcome.

| Identifier | Message | Group |
|------------|---------|-------|
| `catp.001` | ATMWithdrawalRequest | Withdrawal |
| `catp.002` | ATMWithdrawalResponse | Withdrawal |
| `catp.003` | ATMWithdrawalCompletionAdvice | Withdrawal |
| `catp.004` | ATMWithdrawalCompletionAcknowledgement | Withdrawal |
| `catp.006` | ATMInquiryRequest | Inquiry |
| `catp.007` | ATMInquiryResponse | Inquiry |
| `catp.008` | ATMCompletionAdvice | Generic completion |
| `catp.009` | ATMCompletionAcknowledgement | Generic completion |
| `catp.010` | ATMPINManagementRequest | PIN management |
| `catp.011` | ATMPINManagementResponse | PIN management |
| `catp.012` | ATMDepositRequest | Deposit |
| `catp.013` | ATMDepositResponse | Deposit |
| `catp.014` | ATMDepositCompletionAdvice | Deposit |
| `catp.015` | ATMDepositCompletionAcknowledgement | Deposit |
| `catp.016` | ATMTransferRequest | Transfer |
| `catp.017` | ATMTransferResponse | Transfer |
| `catp.005` | ATMReject | Error handling |

The withdrawal and deposit groups have the full four-message lifecycle because value physically moves. The inquiry, PIN management, and transfer groups use only request and response, because the outcome is known the moment the host answers. The generic completion pair (`catp.008` / `catp.009`) provides a completion vehicle for operations that do not have their own dedicated completion message. And `catp.005`, the reject, sits outside every group: it is the protocol's answer to a message it cannot process at all.

## The two-phase pattern, message by message

The withdrawal flow is the clearest illustration of why card transactions need two phases rather than one.

![Sequence in which the ATM sends a withdrawal request, the host authorises and responds, the ATM dispenses cash, then sends a completion advice that the host acknowledges, with an ATMReject for unprocessable messages]({{site.url_complet}}/assets/article/finance/catp-withdrawal-workflow.png)

**Phase one: authorisation.** The cardholder inserts a card, enters a PIN, and asks for cash. The ATM sends a `catp.001` **ATMWithdrawalRequest** to the host, with the PIN block and card data in the encrypted body. The host authorises the amount, routing to the issuer through the card scheme where required, and replies with a `catp.002` **ATMWithdrawalResponse** that approves or declines. At this point money has been reserved but no cash has moved.

**Phase two: completion.** Only now does the ATM try to dispense the notes, and this is where reality can diverge from the authorisation. The cash may dispense fully, dispense partially, or jam and fail entirely. The ATM reports the true outcome in a `catp.003` **ATMWithdrawalCompletionAdvice**, and the host confirms receipt with a `catp.004` **ATMWithdrawalCompletionAcknowledgement**. If the cash never came out, the completion advice is what tells the host to reverse the authorisation so the customer is not debited for money they never received.

Separating authorisation from completion is the whole point. A single request/response cannot express "you were approved but the machine failed to pay you", and for a device that hands over physical banknotes that gap is exactly where customer disputes and losses live. The deposit flow follows the same sequence with `catp.012` to `catp.015`: authorise the deposit, physically accept the cash or cheques, then advise and acknowledge the counted result.

**The lighter flows.** Three operations need only a request and a response:

- An **inquiry** (`catp.006` / `catp.007`) retrieves information such as an available balance or the services the card is allowed to use, and needs no completion because nothing is dispensed.
- **PIN management** (`catp.010` / `catp.011`) covers changing or unblocking a PIN, with the sensitive PIN data protected in the body.
- A **transfer** between accounts (`catp.016` / `catp.017`) is authorised and answered in a single exchange.

Where any of these does need to record a definitive completion, the generic `catp.008` / `catp.009` pair is available.

**Rejection.** When a message arrives that the receiver cannot parse or process, for example because the protocol version is wrong or the security check fails, the answer is a `catp.005` **ATMReject** rather than a normal response. It keeps protocol errors distinct from business declines: a decline is a valid answer to a valid request, while a reject says the request itself could not be handled.

## Protection built into every message

It is worth returning to security, because it runs through every message rather than sitting in one of them. Three mechanisms combine.

First, **confidentiality**: the body of a message can be sent as protected content, encrypting the PIN block, track or chip data, and account identifiers so they are unreadable on the wire. Second, **integrity and authenticity**: the security trailer carries a MAC over the message, so a receiver detects any alteration and confirms the sender holds the shared key. Third, **correlation**: the header's exchange identifier binds a request, its response, and any completion into one traceable exchange, which frustrates replay and misattribution. The cryptographic keys behind the first two are loaded and rotated through the `caam` ATM management area, keeping key administration separate from the transaction traffic that relies on it.

## Conclusion

The `catp` business area applies ISO 20022 to the messages an ATM exchanges when a customer uses it. Seventeen messages cover the ATM's repertoire: withdrawals and deposits with a full authorise-then-complete lifecycle, inquiries, PIN management and transfers as simple request and response, a generic completion pair, and a reject for messages that cannot be processed.

Two design choices define the area:

- **Two phases.** The request/response then completion-advice/acknowledgement pattern separates authorisation from the physical outcome, which matters when a machine can approve a withdrawal yet fail to dispense it.
- **Three-part messages.** A header, a clear-or-protected body and a MAC trailer build encryption and authentication into every exchange, because the traffic carries PINs and card data across an untrusted network.

Read next to the `caam` ATM management area that provisions its keys, `catp` completes the ISO 20022 picture of the ATM.

The diagram summarises the two design choices: which flows go through one or two phases, and what each part of a message protects.

![Withdrawals and deposits go through request and response, then a physical outcome reported by completion advice and acknowledgement, while inquiries, PIN management and transfers stop after the response; each message has a correlating header, a clear or protected body and a MAC trailer, and an unprocessable message gets an ATMReject]({{site.url_complet}}/assets/article/finance/2026-07-17-iso20022-atm-card-transactions-catp-conclusion.png)

![Mindmap of the ISO 20022 catp area covering its actors, message anatomy, two-phase pattern, the six message groups, the reject and security]({{site.url_complet}}/assets/article/finance/iso20022-atm-card-transactions-catp.png)

## Annex

### Key Terms

The table defines the ATM, message-structure and security terms the article uses.

| Term | Definition |
|------|------------|
| **catp** | The ISO 20022 business area for ATM card transactions, comprising the seventeen messages `catp.001` to `catp.017`. |
| **caam** | The sibling ISO 20022 area for ATM management: configuration, cryptographic key download, diagnostics, reconciliation, and exception reporting. |
| **ATM Manager** | The acquiring host that drives the ATM, authorises its transactions, and forwards to the card scheme and issuer as needed. |
| **Exchange identifier (`XchgId`)** | A header field that ties a response and any completion back to the original request, forming one traceable exchange. |
| **Message function (`MsgFctn`)** | A header code identifying what a message does, so a receiver can dispatch it without inspecting the whole body. |
| **Protected body** | The encrypted form of a message body (for example `PrtctdATMWdrwlReq`), carried as enveloped and authenticated content instead of clear data. |
| **Security trailer (`SctyTrlr`)** | The trailing element carrying a MAC computed over the message, used to detect tampering and authenticate the sender. |
| **MAC** | Message authentication code, a keyed checksum proving a message was not altered and came from a holder of the shared key. |
| **Completion advice** | The message an ATM sends after a physical action, reporting the true outcome (dispensed, partial, or failed) so the host can finalise or reverse. |
| **ATMReject (`catp.005`)** | The protocol-level negative response returned when a message cannot be parsed or processed, as distinct from a business decline. |

## Frequently Asked Questions

**Q: Why does an ATM withdrawal need four messages instead of one request and one response?**

Because authorising a withdrawal and physically dispensing the cash are two separate events, and either can succeed while the other fails. The request (`catp.001`) and response (`catp.002`) reserve the funds, but the cash has not moved yet.

Only after the ATM tries to dispense does the real outcome become known, and it might be a full dispense, a partial one, or a jam. The completion advice (`catp.003`) reports that outcome and the acknowledgement (`catp.004`) confirms the host received it. Without the second phase there would be no reliable way to reverse an authorisation when the machine approved a withdrawal but failed to pay it out.

**Q: What are the three parts of a catp message, and what does each do?**

A header, a body, and a security trailer. The header (`Hdr`) carries routing and correlation data: the message function, protocol version, exchange identifier, timestamp, and initiating party. The body carries the operation's content and is sent either in the clear or, more usually for sensitive data, as an encrypted protected element.

The security trailer (`SctyTrlr`) carries a MAC computed over the message so the receiver can verify it was not tampered with. Together they let a receiver route the message, read its content only if authorised, and trust that it is genuine.

**Q: Which catp flows use only a request and response, and why?**

Inquiries (`catp.006` / `catp.007`), PIN management (`catp.010` / `catp.011`), and transfers (`catp.016` / `catp.017`). These need only two messages because their result is fully determined the moment the host answers: an inquiry returns information, a PIN change either succeeds or not, and a transfer is booked or declined.

Nothing is physically dispensed or accepted, so there is no later divergence between an authorisation and a physical outcome to report. Withdrawals and deposits, which do move cash, add the completion advice and acknowledgement for exactly that reason.

**Q: How does catp differ from caam, and why are they separate?**

`catp` carries the transactions an ATM performs: withdrawals, deposits, transfers, inquiries, and PIN changes. `caam` carries the management of the machine itself: pushing configuration, provisioning and rotating cryptographic keys, running diagnostics, and reconciling activity.

They are separate because they have different lifecycles and trust requirements. Transaction traffic is high-frequency and customer-driven; management traffic is periodic and administrative. Keeping key provisioning in `caam` also means the keys that protect `catp` messages are administered on their own channel rather than mixed into the transaction flow that depends on them.

**Q: What is the difference between an ATMReject and a declined transaction?**

A decline is a valid business answer to a valid request: the host understood a withdrawal request and answered that it will not authorise it, for example for insufficient funds. That answer travels in a normal response message such as `catp.002`.

An `ATMReject` (`catp.005`) is a protocol-level failure: the message could not be processed at all, perhaps because the protocol version is unsupported, the structure is invalid, or the MAC did not verify. Keeping the two distinct lets the ATM tell the difference between "your request was refused" and "your message was never understood", which call for different handling.

**Q: How do the header's exchange identifier and the security mechanisms work together to prevent fraud?**

They address different attacks that combine into a defence:

- **Confidentiality.** The encrypted body keeps the PIN and card data confidential, so an eavesdropper on the network cannot read them.
- **Integrity.** The MAC in the security trailer proves the message was not altered and came from a party holding the shared key, so an attacker cannot forge or tamper with a message.
- **Correlation.** The exchange identifier in the header binds a request, its response, and its completion into one correlated exchange, so a captured message cannot be replayed as if it belonged to a different transaction.

With all three, an attacker can neither read, forge, nor replay the traffic, which is the threat model a device on an untrusted network must assume.

## Gaps

The points below are left open by the article and its sources, and are worth checking before relying on it.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| The article named `catm` as the ATM management area until 2026-12-29, when the text was changed to `caam`. The catalogue confirms the change: it lists `caam` as "ATM Management" and `catm` as "Terminal Management", whose messages are addressed to a point of interaction (POI), and the `caam.003` definition has the ATM ask its ATM manager for a key download. | The article relies on `caam` for the keys that protect `catp`, so the scope of each area matters. | ISO 20022 Registration Authority, [ISO 20022 Message Definitions](https://www.iso20022.org/iso-20022-message-definitions), and [ATMKeyDownloadRequestV05](https://www.iso20022.org/standardsrepository/type/ATMKeyDownloadRequestV05), undated, accessed 2026-12-29. |
| The article does not say which version of `catp.001` its header (`Header31`) and body elements come from. The types it names match `catp.001.001.03`, the version listed on 2026-12-29, whose definition says the ATM sends it to an acquirer or its agent. | Element and type names change between message versions. | ISO 20022 Registration Authority, [ATMWithdrawalRequestV03](https://www.iso20022.org/standardsrepository/type/ATMWithdrawalRequestV03), undated, accessed 2026-12-29. |
| **The reject has only two parts.** The anatomy section says every `catp` message has a header, a body and a security trailer. The `catp.005` ATMReject definition has only a header (`Header33`) and a reject block: no protected body and no security trailer. The completion advices also use another header type (`Header32`). | A parser that expects a body and a trailer in every message would fail on a reject, and a reject carries no MAC. | ISO 20022 Registration Authority, [ATMRejectV02](https://www.iso20022.org/standardsrepository/type/ATMRejectV02) and [ATMWithdrawalCompletionAdviceV03](https://www.iso20022.org/standardsrepository/type/ATMWithdrawalCompletionAdviceV03), undated, accessed 2026-12-29. |
| How a completion advice encodes a partial dispense or a failure (which element and which codes) is not described. | The reversal of an unpaid withdrawal depends on that field being read correctly. | The `catp.003` message definition in the [ISO 20022 message definitions catalogue](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1). |
| Which operations use the generic completion pair (`catp.008` / `catp.009`) is not stated. The definitions add one case the article omits: an ATM configured to send only negative completions uses the generic advice in place of the withdrawal completion advice; `catp.008` itself reports "the result of a transaction performed on the ATM". | The article says the light flows need no completion yet may use the generic pair, which leaves its actual use open. | ISO 20022 Registration Authority, [ATMWithdrawalCompletionAdviceV03](https://www.iso20022.org/standardsrepository/type/ATMWithdrawalCompletionAdviceV03) and [ATMCompletionAdviceV03](https://www.iso20022.org/standardsrepository/type/ATMCompletionAdviceV03), undated, accessed 2026-12-29. |
| The claim that the exchange identifier frustrates replay is the article's own reasoning; it cites no rule on how a receiver checks freshness. | A correlation identifier alone does not stop a replayed message unless the receiver rejects identifiers it has already seen. | The `XchgId` and `CreDtTm` definitions in `catp.001`, and any ATM implementation guide that sets the replay checks. |
| The References cite the nexo standards home page without naming the document the `catp` description follows. | A reader cannot find the implementation rules behind the message descriptions. | The [nexo standards](https://www.nexo-standards.org/) publications list. |
| The prerequisites recall the authorisation hold, reversal and PIN block from general knowledge. | These background points have no cited source in the article. | The PIN block formats of ISO 9564-1, for which the article gives no public URL. |

## References

- [ISO 20022 message definitions catalogue and downloads](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1)
- ISO 20022 Registration Authority, [ATMWithdrawalRequestV03](https://www.iso20022.org/standardsrepository/type/ATMWithdrawalRequestV03), message definition `catp.001.001.03`, undated, accessed 2026-12-29
- ISO 20022 Registration Authority, [ATMRejectV02](https://www.iso20022.org/standardsrepository/type/ATMRejectV02), message definition `catp.005.001.02`, undated, accessed 2026-12-29
- [ISO 20022 card and payment messages](https://www.iso20022.org/payments)
- [SWIFT — ISO 20022 for financial institutions](https://www.swift.com/standards/iso-20022)
- [nexo standards — card payment message specifications](https://www.nexo-standards.org/)
- [Business Application Header (head.001) specification](https://www.iso20022.org/catalogue-messages/additional-content-messages/business-application-header)
- [Claude Code](https://claude.com/product/claude-code)

### Related articles

- [HMAC - Hash-Based Message Authentication Code]({{site.url_complet}}/2024/11/27/hmac/)
- [The CCM Mode of Operation (NIST SP 800-38C): Counter Mode with CBC-MAC]({{site.url_complet}}/2026/10/05/ccm-mode-nist-sp-800-38c/)
