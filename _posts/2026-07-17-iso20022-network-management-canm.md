---
layout: post
title: "ISO 20022 for Card Network Management — The canm Message Set"
date:   2026-07-17
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: network programmation ISO20022
tags: iso20022 cards canm network-management key-exchange
series: iso20022
series_order: 18
description: "How ISO 20022 manages the links between card acquirers, agents and issuers with four canm messages: network management and key exchange."
image: /assets/article/finance/iso20022-network-management-canm.png
isMath: false
---



Before a payment terminal can authorise a single card transaction, it has to establish and maintain a working relationship with its acquirer host: sign on, agree cryptographic keys, and periodically prove the link is still alive. That housekeeping carries no money, but nothing works without it, and ISO 20022 gives it a dedicated business area, `canm`: **network management**. This article covers the four `canm` messages, the two jobs they do, and how they keep the card network running underneath the transaction traffic.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes the general structure of ISO 20022 and a few terms from card payments, recalled briefly here.

- **ISO 20022 message identifiers.** A message is named by its business area and number, such as `canm.001`, followed in the full identifier by a variant and a version. The series overview, [ISO 20022 — A Map of the Financial Messaging Standard]({{site.url_complet}}/2026/07/17/iso20022-standard-overview/), explains the identifier and places `canm` in the card family.
- **Acquirer, agent and issuer.** The acquirer is the bank or processor that receives a merchant's card transactions, the issuer is the bank that issued the card, and an agent is a processor or network that relays messages between them. The `canm` message definitions name these three as the parties that send and receive network-management messages; the terminal is not one of them.
- **ISO 8583.** ISO 8583 is the older card-message standard, in which a four-digit message type indicator names each message. The `08xx` messages form its network-management class, the one `canm` takes over.
- **Working keys.** Two card hosts that exchange messages encrypt PINs and authenticate messages with symmetric keys they share. These keys are replaced from time to time, so that a key exposed by an attack protects only a limited amount of traffic.
- **Message authentication code (MAC).** A MAC is a value computed from a message and a secret key; the receiver recomputes it to detect any change to the message. It is what "messages are authenticated" means below.

## What canm is for

The `canm` area belongs to the ISO 20022 card family, the same group that carries authorisation and clearing. But where those messages move transactions, `canm` manages the **link** they run over. A terminal (or acceptor) and its acquirer host need to sign on before trading, exchange and refresh the keys that protect card data, and check periodically that the connection is healthy. `canm` is the message set for that control plane.

![A terminal sends canm.001 for sign-on or echo test and canm.003 for key exchange to its acquirer host, which answers with canm.002 and canm.004 to keep the session up and the keys current]({{site.url_complet}}/assets/article/finance/canm-link-concept.png)

It is the ISO 20022 counterpart to the network-management functions that ISO 8583 has long provided through its 0800 network-management message class: sign-on, sign-off, echo test, and key change.

## The four messages

The area is two request-and-response pairs, one for general network management and one specifically for keys.

| Identifier | Message | Pair |
|------------|---------|------|
| `canm.001` | NetworkManagementInitiation | Network management |
| `canm.002` | NetworkManagementResponse | Network management |
| `canm.003` | KeyExchangeInitiation | Key exchange |
| `canm.004` | KeyExchangeResponse | Key exchange |

The **`canm.001` NetworkManagementInitiation** and its `canm.002` response carry the general control functions:

- signing on at the start of a session;
- signing off;
- running an echo test, a keep-alive that confirms the host is reachable;
- cutover or status operations.

Which function a given message performs is indicated in its header. The **`canm.003` KeyExchangeInitiation** and its `canm.004` response handle cryptographic key management: loading new keys and rotating existing ones, so the keys that protect PIN and card data in the transaction messages stay current.

Like the rest of the card family, each message opens with the shared header, which carries the message function. It also includes control fields visible in the schema, such as the **system trace audit number**, `SysTracAudtNb`, and the **transmission date-time**, `TrnsmssnDtTm`, which identify and time-stamp the exchange. Key material is carried in protected form and messages are authenticated.

## Keeping the link running

The messages are best seen across the life of a terminal session.

![Sequence between a terminal and its acquirer host: sign-on with canm.001 and canm.002, key exchange with canm.003 and canm.004, then a periodic canm.001 echo test answered by canm.002]({{site.url_complet}}/assets/article/finance/canm-signon-keyexchange-workflow.png)

**Sign-on.** When a terminal starts a session it signs on with a `canm.001` NetworkManagementInitiation, and the host confirms with a `canm.002` response. Only once signed on is the terminal recognised and able to transact.

**Key exchange.** The terminal and host establish or refresh their shared keys through a `canm.003` KeyExchangeInitiation and its `canm.004` response. This is what keeps the cryptographic protection of the transaction messages valid; keys are rotated on a schedule, and this pair is how a new key is delivered and acknowledged.

**Keep-alive.** Through the session, the terminal periodically sends a `canm.001` echo test, answered by a `canm.002`, to confirm the link is still up. A host that stops hearing echo tests knows a terminal has dropped; a terminal that gets no response knows to reconnect. At the end, a sign-off closes the session cleanly.

None of this moves money, but all of it is a precondition for the transaction messages to work: an unsigned-on terminal cannot transact, and an expired key means a transaction cannot be protected. `canm` is the control layer that keeps the rest possible.

## Conclusion

The `canm` business area manages the network link beneath card transactions. Its four messages form two pairs: one that signs a terminal on and off and keeps the connection alive with echo tests, and one that loads and rotates the cryptographic keys the transaction messages depend on. It is the ISO 20022 successor to ISO 8583's network-management class, and though it carries no financial value itself, it is what makes the value-bearing traffic possible. Read next to the acquirer-to-issuer transaction area whose link it maintains and whose keys it manages, `canm` is the card standard's control plane.

The diagram summarises those claims: the two message pairs, what each keeps in place, and why both are preconditions for the card transactions.

![canm, the successor to the ISO 8583 network-management class, splits into a network-management pair for sign-on, sign-off and echo tests and a key-exchange pair for loading and rotating keys, which together give the live session and current keys that card transactions need]({{site.url_complet}}/assets/article/finance/iso20022-network-management-canm-conclusion.png)

![Mindmap of the ISO 20022 canm area covering its role, the network-management pair, the key-exchange pair, the message shape and its security]({{site.url_complet}}/assets/article/finance/iso20022-network-management-canm.png)

## Annex

### Key Terms

The table defines the network-management terms the article uses, from the business area to the control fields in each message.

| Term | Definition |
|------|------------|
| **canm** | The ISO 20022 card network management business area, comprising the four messages `canm.001` to `canm.004`. |
| **Network management** | The control functions that keep a terminal's link to its host working: sign-on, sign-off, echo test, and status. |
| **Sign-on** | The act by which a terminal establishes a working session with its acquirer host before it can transact. |
| **Echo test** | A keep-alive exchange (a `canm.001` and its response) that confirms the link between terminal and host is still up. |
| **Key exchange** | The loading and rotation of cryptographic keys between terminal and host, carried by `canm.003` and `canm.004`. |
| **Acquirer host** | The back-end system that drives a terminal, authorises its transactions, and manages its network session and keys. |
| **System trace audit number** | A control field (`SysTracAudtNb`) identifying an individual network-management exchange. |
| **Transmission date-time** | A control field (`TrnsmssnDtTm`) time-stamping a network-management message. |
| **Message function** | The header code indicating which network-management function a message performs, such as sign-on or echo test. |
| **ISO 8583 network management** | The legacy card-message network-management class (the 0800 messages) that `canm` succeeds in ISO 20022. |

## Frequently Asked Questions

**Q: What does the canm area do that the transaction messages do not?**

`canm` manages the link, not the transactions. Before a terminal can authorise or clear anything, it must sign on to its acquirer host, agree the cryptographic keys that protect card data, and periodically confirm the connection is alive. The transaction messages assume all of that is already in place. `canm` provides the four messages that establish and maintain it: network-management initiation and response for sign-on and echo tests, and key-exchange initiation and response for keys.

**Q: Why is key management its own pair of messages?**

Because rotating cryptographic keys is a distinct, security-critical operation that needs its own request and acknowledgement. The `canm.003` KeyExchangeInitiation and `canm.004` KeyExchangeResponse deliver and confirm new keys between terminal and host. Keeping key exchange separate from the general network-management pair makes the operation explicit and auditable: a system can see exactly when keys were loaded or rotated, independently of the routine sign-on and echo-test traffic that shares the other pair.

**Q: What is an echo test and why does it matter?**

An echo test is a keep-alive: the terminal sends a `canm.001` network-management message whose function is an echo test, and the host answers with a `canm.002`. It carries no business content; its only purpose is to prove the link is still working.

It matters because a card terminal must know its host is reachable before it accepts a transaction, and the host must know which terminals are live. Missed echo tests tell either side that the connection has dropped and needs re-establishing.

**Q: How does canm relate to ISO 8583?**

`canm` is the ISO 20022 successor to the network-management functions that ISO 8583 provides through its 0800 message class. In ISO 8583, sign-on, sign-off, echo test, and key change are network-management messages distinct from the financial ones. `canm` expresses the same functions, general network management and key exchange, in ISO 20022 form, as two request-and-response pairs with the function indicated in the header. The role is identical; the syntax is modernised.

**Q: Does canm carry any money?**

No. `canm` carries no financial value at all. It signs terminals on and off, keeps their links alive, and manages their keys. Its importance is entirely as a precondition: without a signed-on session and current keys, the value-bearing transaction messages cannot run. It is the control plane beneath the card traffic, essential precisely because everything else depends on it working.

## Gaps

The points below are not settled by the sources cited in this article and should be checked before relying on it.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| **`canm` manages the links between acquirer, agent and issuer hosts.** The introduction, the body, the Key Terms, the FAQ and both in-section figures describe `canm` as the link between a terminal and its acquirer host. The definitions say each `canm` message "can be initiated by any party and received by any party (acquirer, agent or issuer)", and all four use `Header72`, the header of the acquirer-to-issuer messages, whose protocol version field names "the acquirer to issuer protocol specifications". The Conclusion's tie to the acquirer-to-issuer area is the right reading; on the terminal side, the acceptor's diagnostic pair `caaa.013` / `caaa.014` checks the link to the acquirer. | The two readings put `canm` on different links, which changes who implements it: acquirer, agent and issuer hosts, not terminals. | ISO 20022 Registration Authority, [NetworkManagementInitiationV05](https://www.iso20022.org/standardsrepository/type/NetworkManagementInitiationV05), [KeyExchangeInitiationV05](https://www.iso20022.org/standardsrepository/type/KeyExchangeInitiationV05), [Header72](https://www.iso20022.org/standardsrepository/type/Header72) and [AcceptorDiagnosticRequestV14](https://www.iso20022.org/standardsrepository/type/AcceptorDiagnosticRequestV14), undated, accessed 2026-12-29. |
| The code values that select sign-on, sign-off, echo test or cutover are not given, and the body places them in the header. In `canm.001.001.05` the service is chosen by the `NetworkManagementType` element of the body, whose values are the ISO 8583:1987 network management information codes or the function codes of ISO 8583:1993, 2003 and 2023; the key-exchange function is the `KeyExchangeFunction` element of `canm.003`. The header keeps a generic message function. | An implementer needs the exact element and values to build or parse a `canm.001`. | ISO 20022 Registration Authority, [NetworkManagementInitiationV05](https://www.iso20022.org/standardsrepository/type/NetworkManagementInitiationV05), undated, accessed 2026-12-29; the ISO 8583 code lists, for which no public URL is known. |
| The article names no version of the four messages. On 2026-12-29 all four were at version 05 (`canm.001.001.05` to `canm.004.001.05`), and both `SystemTraceAuditNumber` and `TransmissionDateTime` were mandatory elements of `canm.001` and `canm.003`. | Field names such as `SysTracAudtNb` and `TrnsmssnDtTm` may change between versions. | The [ISO 20022 message definitions catalogue](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1). |
| How key material is protected and how the messages are authenticated is stated without naming the structures or algorithms. `canm.003` carries the key in `KeyExchangeData` (ISO 8583 bit 96) and optional `ProtectedData` (`EncryptedData2`), and all four messages carry an optional security trailer holding a MAC (`ContentInformationType41`); the definitions name no algorithm. | The security of key exchange depends on the wrapping and MAC schemes, which the article does not describe. | ISO 20022 Registration Authority, [KeyExchangeInitiationV05](https://www.iso20022.org/standardsrepository/type/KeyExchangeInitiationV05), undated, accessed 2026-12-29, and the message definition report in the [catalogue](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1). |
| The equivalence with the ISO 8583 `0800` class is asserted without a cited source. The `canm.001` definition does take its network-management codes from ISO 8583, which supports the link but does not show that every `08xx` function has a counterpart. | A reader mapping an ISO 8583 host to ISO 20022 needs to know whether every `08xx` function has a `canm` counterpart. | Compare with the network-management section of ISO 8583; the standard is not cited in this article and no public URL is known for it. |
| Echo-test intervals and key-rotation schedules are mentioned but not quantified. | These values are set by schemes or acquirers, and the article cannot say how often the messages flow. | Check the implementation guides of a scheme or of [nexo standards](https://www.nexo-standards.org/) for timers and rotation periods. |
| The prerequisites recall acceptor and acquirer, ISO 8583 message types, working keys and MACs from general knowledge, not from a cited source. | These definitions frame the article, and a reader may rely on them. | Verify each against a payments reference such as the [nexo standards](https://www.nexo-standards.org/) documents. |

## References

- [ISO 20022 message definitions catalogue and downloads](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1)
- ISO 20022 Registration Authority, [NetworkManagementInitiationV05](https://www.iso20022.org/standardsrepository/type/NetworkManagementInitiationV05), message definition `canm.001.001.05`, undated, accessed 2026-12-29
- ISO 20022 Registration Authority, [KeyExchangeInitiationV05](https://www.iso20022.org/standardsrepository/type/KeyExchangeInitiationV05), message definition `canm.003.001.05`, undated, accessed 2026-12-29
- ISO 20022 Registration Authority, [Header72](https://www.iso20022.org/standardsrepository/type/Header72), message component, undated, accessed 2026-12-29
- [ISO 20022 card and payment messages](https://www.iso20022.org/payments)
- [SWIFT — ISO 20022 for financial institutions](https://www.swift.com/standards/iso-20022)
- [nexo standards — card payment message specifications](https://www.nexo-standards.org/)
- [Claude Code](https://claude.com/product/claude-code)

### Related articles

- [PCI PTS HSM v4.0 — How Payment Hardware Security Modules Are Evaluated]({{site.url_complet}}/2026/07/20/pci-pts-hsm-security-requirements-v4/)
- [HMAC - Hash-Based Message Authentication Code]({{site.url_complet}}/2024/11/27/hmac/)
