---
layout: post
title: "ISO 20022 for ATM Management — The caam Message Set"
date:   2026-07-17
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: network programmation ISO20022
tags: iso20022 cards caam atm management key-download
series: iso20022
series_order: 19
description: How ISO 20022's caam messages let an ATM manager download keys, push configuration, run diagnostics, reconcile totals and handle faults on its machines.
image: /assets/article/finance/iso20022-atm-management-caam.png
isMath: false
---



An ATM does more than dispense cash. Behind each withdrawal sits a machine that must be configured, keyed, monitored, reconciled, and repaired, and that management is a job of its own. ISO 20022 gives it a dedicated business area, `caam`: **ATM management**. Where its sibling `catp` carries the transactions a customer performs, `caam` carries the operator's management of the machine itself. This article walks through the sixteen `caam` messages and the management functions they serve.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes the general structure of ISO 20022 and a few terms from card security, recalled briefly here.

- **ISO 20022 message identifiers.** A message is named by its business area and number, such as `caam.003`, followed in the full identifier by a variant and a version. The series overview, [ISO 20022 — A Map of the Financial Messaging Standard]({{site.url_complet}}/2026/07/17/iso20022-standard-overview/), explains the identifier and the business areas; this article cites the area and number only.
- **Request and advice.** In the card messages, a request asks the other side to do something and gets a response with the result, while an advice reports something that has already happened and gets an acknowledgement that it arrived. The `caam` groups below use both patterns.
- **Keys shared with the host.** An ATM encrypts the PIN and card data it sends, and adds a message authentication code (MAC), a keyed checksum, so the host can detect any change. Both need secret keys the ATM and its host hold in advance; the series' [catp article]({{site.url_complet}}/2026/07/17/iso20022-atm-card-transactions-catp/) describes that protection, and the site's [HMAC article]({{site.url_complet}}/2024/11/27/hmac/) explains one MAC construction.
- **Reconciliation.** Two parties reconcile by comparing their own totals for the same period, such as the amounts an ATM dispensed and the amounts its host authorised, and investigating any difference.

## What caam is for

`caam` manages the ATM as a device, between the machine and its **ATM manager**, the back-office system that operates a fleet of machines. It is the counterpart to `catp`, the ATM transaction protocol: `catp` handles a customer's withdrawal or deposit, while `caam` handles everything the operator does to keep the machine working, downloading keys, pushing configuration, running diagnostics, collecting reconciliation, and handling faults.

![The ATM manager sends device control, configuration control and key download requests to the ATM, which returns device and configuration reports, key download responses and reconciliation advice]({{site.url_complet}}/assets/article/finance/caam-management-concept.png)

Keeping management separate from transactions is the same design choice made across the card family: the operator's control plane and the customer's transaction plane are different concerns with different messages, even though they run to the same machine.

## The caam message catalogue

The sixteen messages group by management function, mostly as request-and-response or advice-and-acknowledgement pairs.

| Group | Messages | Purpose |
|-------|----------|---------|
| Device | `caam.001`, `caam.002` | Report and control the ATM's devices |
| Key download | `caam.003`, `caam.004` | Load cryptographic keys into the ATM |
| Diagnostic | `caam.005`, `caam.006` | Run diagnostics on the ATM |
| Host to ATM | `caam.007`, `caam.008` | Send a host request and acknowledge |
| Reconciliation | `caam.009`, `caam.010`, `caam.015`, `caam.016` | Reconcile the ATM's activity |
| Exception | `caam.011`, `caam.012` | Advise and acknowledge an exception |
| Configuration | `caam.013`, `caam.014` | Report and control the ATM's configuration |

Each group has one job:

- **Device.** The pair reports the state of the ATM's hardware and lets the manager control it.
- **Key download.** The pair loads the cryptographic keys the machine needs to protect PIN and card data in its `catp` transactions.
- **Diagnostic.** The pair checks the machine's health.
- **Configuration.** The pair reports and updates how the ATM is set up.
- **Reconciliation.** The messages agree the machine's activity totals with the manager.
- **Exception.** The pair reports faults and confirms them.
- **Host-to-ATM.** The pair lets the manager push a request to the machine and receive an acknowledgement.

## Managing a machine

The messages come together across the operation of an ATM.

![Sequence between an ATM and its manager: device report, key download request and response, configuration control and report, an optional exception advice and acknowledgement, and end-of-day reconciliation advice and acknowledgement]({{site.url_complet}}/assets/article/finance/caam-lifecycle-workflow.png)

The machine reports its state to the manager with a `caam.001` **ATMDeviceReport**. The manager provisions it: a `caam.003` **ATMKeyDownloadRequest** and its `caam.004` response load the cryptographic keys, and a `caam.014` **ATMConfigurationControl** pushes the configuration, which the machine confirms with a `caam.013` report. If something goes wrong, the machine raises a `caam.011` **ATMExceptionAdvice**, acknowledged by a `caam.012`. At the end of the day the machine sends a `caam.009` **ATMReconciliationAdvice** to agree its activity, confirmed by a `caam.010`. None of this dispenses cash, but all of it keeps the machine fit to serve customers.

## Conclusion

The `caam` business area is the operator's control plane for automated teller machines. Its sixteen messages let an ATM manager download keys, push and report configuration, run diagnostics, reconcile activity, and handle exceptions on the machines it operates, keeping them provisioned and healthy so that the `catp` transaction traffic can run. It is deliberately separate from the transaction protocol, mirroring the split between control and transactions found throughout the card family. Read next to `catp`, which carries the withdrawals and deposits, `caam` is what keeps the machine behind them working.

The diagram summarises how the management groups combine: the manager provisions, monitors and reconciles the machine, which keeps it fit for the `catp` transactions without moving money itself.

![The ATM manager provisions the machine through key download, which the ATM requests and the host answers with the keys, configuration and host-to-ATM requests; device and exception messages report the machine's state, a diagnostic pair lets the ATM check the host is available, and reconciliation agrees totals, which together keep the ATM keyed and healthy so catp transactions can run]({{site.url_complet}}/assets/article/finance/2026-07-17-iso20022-atm-management-caam-conclusion.png)

![Mindmap of the ISO 20022 caam area covering its role and the device, key download, diagnostic, host-to-ATM, reconciliation, exception and configuration groups]({{site.url_complet}}/assets/article/finance/iso20022-atm-management-caam.png)

## Annex

### Key Terms

The table defines the ATM management terms the article uses, from the area itself to each group of messages.

| Term | Definition |
|------|------------|
| **caam** | The ISO 20022 ATM management business area, covering the operator's management of automated teller machines across sixteen messages. |
| **ATM manager** | The back-office system that operates a fleet of ATMs and manages each machine through `caam`. |
| **Device report / control** | The pair (`caam.001`, `caam.002`) that reports the state of an ATM's hardware and lets the manager control it. |
| **Key download** | The loading of cryptographic keys into an ATM (`caam.003`, `caam.004`), so it can protect its transaction data. |
| **Diagnostic** | The check of an ATM's health, carried by `caam.005` and `caam.006`. |
| **Configuration** | The setup of an ATM, reported and updated through `caam.013` and `caam.014`. |
| **Reconciliation** | The agreement of an ATM's activity totals with its manager, via `caam.009`, `caam.010`, `caam.015`, and `caam.016`. |
| **Exception advice** | The message (`caam.011`) by which an ATM reports a fault, acknowledged by `caam.012`. |
| **catp** | The sibling ISO 20022 area carrying ATM transactions, which `caam` complements by managing the machine. |
| **Control plane** | The management traffic that provisions and monitors a machine, as distinct from the transaction traffic that serves customers. |

## Frequently Asked Questions

**Q: What is the difference between caam and catp?**

They serve the same machine but different purposes. `catp` is the ATM transaction protocol: it carries the withdrawals, deposits, transfers, and PIN changes a customer performs. `caam` is the ATM management area: it carries what the operator does to the machine, such as downloading keys, pushing configuration, running diagnostics, reconciling activity, and handling faults.

`catp` is the customer's transaction plane; `caam` is the operator's control plane. Both run to the same ATM, but they are kept as separate message sets because they are separate concerns.

**Q: Why does key download have its own pair of messages?**

Because loading cryptographic keys is a distinct, security-critical operation that the ATM depends on for its transactions. The `caam.003` ATMKeyDownloadRequest and `caam.004` ATMKeyDownloadResponse deliver and confirm the keys the machine uses to protect PIN and card data in its `catp` transactions. Giving key download its own pair keeps the operation explicit and auditable, separate from the routine device and configuration traffic, so an operator can see exactly when a machine's keys were provisioned or rotated.

**Q: What do the configuration messages do?**

They set up how an ATM behaves. A `caam.014` ATMConfigurationControl pushes configuration to the machine, telling it how to operate, and the machine reports its current configuration back with a `caam.013` ATMConfigurationReport. This lets an operator manage a fleet centrally, changing settings without visiting each machine physically. Configuration is one of the main day-to-day management tasks `caam` supports, alongside key download and diagnostics.

**Q: How does an ATM report a fault through caam?**

Through the exception pair. When something goes wrong, a jam, a hardware failure, or another abnormal condition, the machine sends a `caam.011` ATMExceptionAdvice to its manager describing the fault, and the manager confirms receipt with a `caam.012` ATMExceptionAcknowledgement. This lets the operator learn about problems promptly and dispatch a fix, which is essential for keeping a fleet of unattended machines running.

**Q: Does caam carry any transaction value?**

No. Like the card network-management area, `caam` carries no money. It manages the machine: keys, configuration, diagnostics, reconciliation, and exceptions. Its value is entirely in keeping the ATM provisioned and healthy so that the `catp` transaction traffic can run. An unkeyed or misconfigured machine cannot serve customers, so the management plane is a precondition for the transaction plane even though it moves no funds itself.

## Gaps

The points below are left open by the article and its sources, and are worth checking before relying on it.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| The article does not say which version of each `caam` message it describes. On 2026-12-29 the catalogue listed, for example, `caam.001.001.05`, `caam.003.001.05`, `caam.009.001.03` and `caam.013.001.01`. | Message content and names can change between versions. | The version of each message in the [ISO 20022 message definitions catalogue](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1). |
| **Key download runs the other way.** The body, the FAQ and both in-section diagrams have the manager send the `caam.003` ATMKeyDownloadRequest to the ATM. The message definition says the ATM sends `caam.003` to its ATM manager to start the download of one or more keys, and the acquirer answers with the `caam.004` ATMKeyDownloadResponse, which downloads them. | The ATM, not the manager, starts a key download; a host that waits to push keys with `caam.003` will never be asked correctly. | ISO 20022 Registration Authority, [ATMKeyDownloadRequestV05](https://www.iso20022.org/standardsrepository/type/ATMKeyDownloadRequestV05) and [ATMKeyDownloadResponseV05](https://www.iso20022.org/standardsrepository/type/ATMKeyDownloadResponseV05), undated, accessed 2026-12-29. |
| **The diagnostic pair checks that the host is available.** The catalogue table, the group list and the Key Terms say `caam.005` / `caam.006` run diagnostics on the ATM or check its health. The `caam.005` definition says the ATM sends it to the acquirer to verify that the acquirer is available, and the acquirer also checks that the ATM is a valid ATM for its network. | A reader would look in the wrong pair for the ATM's own health reports, which travel in the device report `caam.001`. | ISO 20022 Registration Authority, [ATMDiagnosticRequestV03](https://www.iso20022.org/standardsrepository/type/ATMDiagnosticRequestV03), undated, accessed 2026-12-29. |
| The article does not explain how the two reconciliation pairs differ. The definitions say the ATM sends `caam.009` ATMReconciliationAdvice to report all its counters, on an operator action or on a command, and `caam.015` ATMReconciliationRequest to a maintenance host to notify updates to the reconciliation counts; when each is used in practice is not stated. | A reader cannot tell when each pair is used. | ISO 20022 Registration Authority, [ATMReconciliationAdviceV03](https://www.iso20022.org/standardsrepository/type/ATMReconciliationAdviceV03) and [ATMReconciliationRequestV01](https://www.iso20022.org/standardsrepository/type/ATMReconciliationRequestV01), undated, accessed 2026-12-29. |
| How keys are protected while they travel in `caam.004`, and which keys are loaded, is not described. Both key download messages carry an encrypted body and a security trailer holding a MAC or a digital signature; the key formats are not named. | The security of every `catp` transaction rests on keys this pair delivers. | The security components of `caam.003` and `caam.004` in the message definition report, from the [ISO 20022 message definitions catalogue](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1). |
| The device control (`caam.002`) and host-to-ATM (`caam.007` / `caam.008`) messages are described in one line each, with no content. The definitions say a maintenance host sends `caam.002` in response to a device report, with the maintenance commands the ATM must perform, and a host sends `caam.007` to ask the ATM to contact it by sending maintenance messages. | The article's account of those groups cannot be checked against what the messages carry. | ISO 20022 Registration Authority, [ATMDeviceControlV04](https://www.iso20022.org/standardsrepository/type/ATMDeviceControlV04) and [HostToATMRequestV01](https://www.iso20022.org/standardsrepository/type/HostToATMRequestV01), undated, accessed 2026-12-29. |
| The prerequisites recall the request and advice patterns and the meaning of reconciliation from general knowledge. | These background points have no cited source in the article. | The card message definitions above, and the [nexo standards](https://www.nexo-standards.org/) publications cited in the References. |

## References

- [ISO 20022 message definitions catalogue and downloads](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1)
- ISO 20022 Registration Authority, [ATMKeyDownloadRequestV05](https://www.iso20022.org/standardsrepository/type/ATMKeyDownloadRequestV05), message definition `caam.003.001.05`, undated, accessed 2026-12-29
- ISO 20022 Registration Authority, [ATMDiagnosticRequestV03](https://www.iso20022.org/standardsrepository/type/ATMDiagnosticRequestV03), message definition `caam.005.001.03`, undated, accessed 2026-12-29
- [ISO 20022 card and payment messages](https://www.iso20022.org/payments)
- [SWIFT — ISO 20022 for financial institutions](https://www.swift.com/standards/iso-20022)
- [nexo standards — card payment message specifications](https://www.nexo-standards.org/)
- [Claude Code](https://claude.com/product/claude-code)

### Related articles

- [HMAC - Hash-Based Message Authentication Code]({{site.url_complet}}/2024/11/27/hmac/)
- [The CCM Mode of Operation (NIST SP 800-38C): Counter Mode with CBC-MAC]({{site.url_complet}}/2026/10/05/ccm-mode-nist-sp-800-38c/)
