---
layout: post
title: "ISO 20022 for Terminal Management — The catm Message Set"
date:   2026-07-17
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: network programmation ISO20022
tags: iso20022 cards catm terminal-management tms certificate
series: iso20022
series_order: 20
description: "How the ISO 20022 catm area lets a terminal management system run payment terminals: status, management plans, configuration, maintenance and certificates."
image: /assets/article/finance/iso20022-terminal-management-catm.png
isMath: false
---



A payment terminal in a shop is a managed device. Someone has to configure it, keep its software and parameters current, provision its certificates, and arrange its maintenance, all remotely, across a fleet that may number in the millions. ISO 20022 gives that job a business area, `catm`: **terminal management**. It is the point-of-sale counterpart to ATM management, and this article covers its eight messages and the terminal-management-system functions they serve.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article is one of a series on the ISO 20022 business areas and relies on the following concepts without explaining them.

- **ISO 20022 and its message identifiers.** ISO 20022 builds every message from a shared dictionary and names it with a four-part identifier (area, message number, variant, version), so `catm.001` is message 001 of the `catm` area. The series' [overview of ISO 20022]({{site.url_complet}}/2026/07/17/iso20022-standard-overview/) covers the standard and the map of its business areas.
- **Point of interaction and acquirer.** The point of interaction (POI) is the payment terminal at the merchant; the acquirer is the merchant's bank, which receives the terminal's card transactions. `catm` manages the first, while `caaa` carries the traffic to the second.
- **Public-key certificates.** A certificate binds a public key to the identity of its holder and is signed by a certificate authority that others trust; it has a validity period, after which it must be renewed. The certificate-management pair handles that lifecycle for a terminal.
- **Certificate-based mutual authentication.** In a secure channel such as [mutual TLS]({{site.url_complet}}/2024/12/16/mtls-overview/), both ends present a certificate and check the other's, so the terminal and its host each prove who they are. A channel of this kind is one use for the terminal certificates the article mentions; the `catm` definitions do not say which use a deployment makes of them.

## What catm is for

`catm` is the language of the **terminal management system (TMS)**, the platform that manages a fleet of point-of-interaction (POI) terminals. Where `caaa` carries a terminal's transactions to the acquirer, `catm` carries the management of the terminal itself: telling it what configuration to run, what tasks to perform, how to renew its certificates, and how its maintenance is handled. It is the POS equivalent of the `caam` ATM-management area.

![The POI sends catm.001 and catm.008 to the terminal management system, which sends catm.002, catm.003 and catm.007 back; a note says catm manages the terminal and caaa carries its transactions]({{site.url_complet}}/assets/article/finance/catm-tms-concept.png)

Terminals are numerous, distributed, and long-lived, so managing them by hand is impossible. The TMS relationship lets an operator push updates and manage security remotely, and `catm` is the standard message set for it.

## The eight messages

The area is compact, built around a few management exchanges.

| Identifier | Message | Purpose |
|------------|---------|---------|
| `catm.001` | StatusReport | The terminal reports its state and contacts the TMS |
| `catm.002` | ManagementPlanReplacement | The TMS gives the terminal its plan of tasks |
| `catm.003` | AcceptorConfigurationUpdate | The TMS pushes new configuration |
| `catm.004` | TerminalManagementRejection | Reject an unprocessable management message |
| `catm.005` | MaintenanceDelegationRequest | Request delegation of a maintenance task |
| `catm.006` | MaintenanceDelegationResponse | Respond to the delegation request |
| `catm.007` | CertificateManagementRequest | Request certificate provisioning or renewal |
| `catm.008` | CertificateManagementResponse | Respond to the certificate request |

The **status report** is how a terminal makes contact with its TMS, reporting its current state. The **management plan** the TMS returns tells the terminal what to do next: which tasks to run and when. The **configuration update** delivers new parameters or software settings. The **maintenance delegation** pair lets maintenance tasks be delegated between parties, useful when a third party services the terminals. The **certificate management** pair provisions and renews the cryptographic certificates the terminal needs for secure communication, and the **rejection** message handles a management message the terminal cannot process.

## A terminal-management exchange

The messages come together when a terminal checks in with its management system.

![Sequence between POI and TMS: status report, management plan, configuration update, certificate request and response, then a rejection when the terminal cannot apply a message]({{site.url_complet}}/assets/article/finance/catm-management-workflow.png)

The terminal opens contact with a `catm.001` **StatusReport**, reporting where it stands. The TMS responds with a `catm.002` **ManagementPlanReplacement**, giving the terminal its updated plan of what to do. It then delivers any new settings with a `catm.003` **AcceptorConfigurationUpdate** and, where certificates are due for renewal, sends a `catm.007` **CertificateManagementRequest** that the terminal answers with a `catm.008` response. If the terminal cannot apply a management message, it returns a `catm.004` **TerminalManagementRejection**. Through this exchange the operator keeps a distant, unattended device current and secure.

## Conclusion

The `catm` business area is the terminal management system's message set. Its eight messages let a TMS manage a fleet of payment terminals remotely: the terminal reports its status, the TMS returns a management plan, pushes configuration, delegates maintenance, and provisions certificates, with a rejection for messages that cannot be applied. It is the point-of-sale counterpart to ATM management and, like it, is kept separate from the transaction traffic it supports. Read next to `caaa`, which carries the terminal's transactions to the acquirer, `catm` is what keeps the terminal itself configured, secured, and maintained.

The diagram summarises which party sends each group of `catm` messages and what stays outside the area.

![The POI reports its status and requests certificate management; the TMS returns the management plan, pushes configuration, answers certificate requests, rejects acceptor messages it cannot process, and asks a master terminal manager for maintenance delegation; caaa transactions and caam ATM management stay outside catm]({{site.url_complet}}/assets/article/finance/iso20022-terminal-management-catm-conclusion.png)

![Mindmap of the ISO 20022 catm area covering its role, status and plan, configuration, maintenance and certificate messages]({{site.url_complet}}/assets/article/finance/iso20022-terminal-management-catm.png)

## Annex

### Key Terms

The table defines the terms the article uses for the area, its parties and its eight messages.

| Term | Definition |
|------|------------|
| **catm** | The ISO 20022 terminal management business area, covering remote management of payment terminals across eight messages. |
| **Terminal management system (TMS)** | The platform that manages a fleet of POI terminals, using `catm` to configure, maintain, and secure them. |
| **POI** | The Point of Interaction, the payment terminal that is the managed device in a catm exchange. |
| **Status report (`catm.001`)** | The message by which a terminal reports its state and makes contact with its TMS. |
| **Management plan (`catm.002`)** | The set of tasks the TMS returns to a terminal, telling it what to do next. |
| **Configuration update (`catm.003`)** | The delivery of new parameters or settings to a terminal. |
| **Maintenance delegation** | The delegation of a maintenance task between parties, carried by `catm.005` and `catm.006`. |
| **Certificate management** | The provisioning and renewal of a terminal's cryptographic certificates, via `catm.007` and `catm.008`. |
| **Terminal management rejection (`catm.004`)** | The message returned when a terminal cannot apply a management message. |
| **caam** | The ISO 20022 ATM-management area, the automated-teller-machine counterpart to catm. |

## Frequently Asked Questions

**Q: What is a terminal management system, and how does catm serve it?**

A terminal management system (TMS) is the platform that operates a fleet of payment terminals remotely, keeping their configuration, software parameters, and security current. `catm` is the message set it uses. A terminal contacts the TMS with a status report, the TMS returns a management plan of tasks, and further messages push configuration, arrange maintenance, and provision certificates. Without such a system, managing thousands or millions of distributed terminals would be impossible; `catm` standardises the conversation that makes it feasible.

**Q: What is the role of the status report and management plan?**

Together they are how a terminal finds out what it should do. The `catm.001` StatusReport is the terminal's check-in: it contacts the TMS and reports its current state. The `catm.002` ManagementPlanReplacement is the TMS's answer: it gives the terminal an updated plan of the tasks it should perform and when. This pull-based model, terminal checks in, TMS returns a plan, lets the operator control a fleet centrally while each terminal initiates contact on its own schedule.

**Q: Why does certificate management need dedicated messages?**

Because a terminal relies on cryptographic certificates for secure communication, and those certificates must be provisioned and periodically renewed. The `catm.007` CertificateManagementRequest and `catm.008` CertificateManagementResponse handle that lifecycle over the air. Giving certificates their own pair keeps this security-critical operation explicit and separate from configuration and plan management, so an operator can renew a fleet's certificates in a controlled, auditable way rather than folding it into general updates.

**Q: What is maintenance delegation for?**

Maintenance delegation lets a maintenance task be handed to another party. In many deployments, a third-party servicer rather than the acquirer looks after the physical terminals, and the `catm.005` MaintenanceDelegationRequest and `catm.006` MaintenanceDelegationResponse let responsibility for a task be delegated accordingly. It reflects the reality that managing a terminal estate often involves several parties, and the standard provides messages to coordinate who does what.

**Q: How does catm relate to caam and caaa?**

`catm` is the point-of-sale terminal-management area; `caam` is its ATM-management counterpart; and `caaa` carries the POS terminal's transactions to the acquirer. So `catm` and `caam` are the two device-management areas, one for merchant terminals and one for ATMs, both kept separate from the transaction protocols. A merchant terminal is managed through `catm` and transacts through `caaa`, just as an ATM is managed through `caam` and transacts through `catp`.

## Gaps

The article describes the area at the level of its eight messages; the points below are not settled by the sources it cites.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| **The terminal sends the certificate request.** The exchange section and both in-section diagrams have the TMS send `catm.007` and the terminal answer with `catm.008`. The definitions say the reverse: a POI terminal, or an intermediary, sends `catm.007` CertificateManagementRequest to a terminal manager acting as a certificate authority, to manage the X.509 certificate of a public key the terminal owns or to be added to or removed from the manager's white list, and the terminal manager answers with `catm.008`. | The terminal starts certificate provisioning and renewal; a TMS cannot push a certificate with `catm.007`. | ISO 20022 Registration Authority, [CertificateManagementRequestV08](https://www.iso20022.org/standardsrepository/type/CertificateManagementRequestV08) and [CertificateManagementResponseV07](https://www.iso20022.org/standardsrepository/type/CertificateManagementResponseV07), undated, accessed 2026-12-29. |
| **The terminal manager sends the rejection.** The exchange section, the Key Terms and the workflow diagram have the terminal return `catm.004` when it cannot apply a management message. The definition says the terminal manager sends `catm.004` TerminalManagementRejection to reject a request sent by an acceptor that it could not process. | A terminal that cannot apply a plan or a configuration has no `catm.004` to answer with, so that error path is not the one the article describes. | ISO 20022 Registration Authority, [TerminalManagementRejectionV05](https://www.iso20022.org/standardsrepository/type/TerminalManagementRejectionV05), undated, accessed 2026-12-29. |
| **Maintenance delegation is between two managers.** The article does not name the parties, and the FAQ places a third-party servicer in the exchange. The definitions say a terminal manager sends `catm.005` to the master terminal manager to ask for delegation of maintenance functions on the terminal estate the master manages, and the master terminal manager answers with `catm.006`; the terminal takes no part. | The FAQ's reading of the pair as a servicer arrangement around the terminal is not what the definitions describe. | ISO 20022 Registration Authority, [MaintenanceDelegationRequestV12](https://www.iso20022.org/standardsrepository/type/MaintenanceDelegationRequestV12) and [MaintenanceDelegationResponseV08](https://www.iso20022.org/standardsrepository/type/MaintenanceDelegationResponseV08), undated, accessed 2026-12-29. |
| The message names are not tied to a message version or to schema elements. On 2026-12-29 the catalogue listed versions from `catm.004.001.05` to `catm.001.001.15`, all submitted by nexo. | An implementer needs the current version and the fields of each message. | The `catm` XSD schemas in the [catalogue](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1). |
| The article does not say whether `catm` downloads cryptographic keys besides certificates, though the existing mindmap's "Role" branch mentions keys. | Key loading is a security-critical step for a terminal. | The `catm.002` and `catm.003` definitions in the [catalogue](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1). |
| The claim that fleets "may number in the millions" has no source. | It is a scale figure presented as fact. | A terminal vendor's or a nexo publication on terminal estates; no source is cited. |
| How the cited nexo specifications relate to the ISO 20022 `catm` messages is not explained. | A reader may not know which document is normative for an implementation. | The [nexo standards](https://www.nexo-standards.org/) terminal-management specification and the submitting organisation named in the catalogue. |
| The prerequisites (POI and acquirer, certificates, mutual authentication) are recalled from general knowledge. | A reader new to payment terminals takes them as stated. | A reference text on card acceptance and public-key infrastructure. |
| The references carry no publication or access date. | A reader cannot tell when the pages said what the article reports. | Reopen each reference and record its date and the access date. |

## References

- [ISO 20022 message definitions catalogue and downloads](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1)
- ISO 20022 Registration Authority, [CertificateManagementRequestV08](https://www.iso20022.org/standardsrepository/type/CertificateManagementRequestV08), message definition `catm.007.001.08`, undated, accessed 2026-12-29
- ISO 20022 Registration Authority, [TerminalManagementRejectionV05](https://www.iso20022.org/standardsrepository/type/TerminalManagementRejectionV05), message definition `catm.004.001.05`, undated, accessed 2026-12-29
- ISO 20022 Registration Authority, [MaintenanceDelegationRequestV12](https://www.iso20022.org/standardsrepository/type/MaintenanceDelegationRequestV12), message definition `catm.005.001.12`, undated, accessed 2026-12-29
- IETF, [RFC 8446: The Transport Layer Security (TLS) Protocol Version 1.3](https://www.rfc-editor.org/rfc/rfc8446), section 4.3.2 Certificate Request, August 2018, accessed 2026-12-29
- [ISO 20022 card and payment messages](https://www.iso20022.org/payments)
- [nexo standards — terminal management](https://www.nexo-standards.org/)
- [SWIFT — ISO 20022 for financial institutions](https://www.swift.com/standards/iso-20022)
- [Claude Code](https://claude.com/product/claude-code)

### Related articles

- [PCI PTS POI v7.0 — Securing the Payment Terminal at the Point of Interaction]({{site.url_complet}}/2026/07/20/pci-pts-poi-security-requirements-v7/)
- [Mutual TLS (mTLS) - Overview]({{site.url_complet}}/2024/12/16/mtls-overview/)
