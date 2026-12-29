---
layout: post
title: "ISO 20022 for Securities Events — The seev Message Set"
date:   2026-07-17
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: network programmation ISO20022
tags: iso20022 securities seev corporate-actions proxy-voting
series: iso20022
series_order: 8
description: "ISO 20022's seev area: corporate actions, meetings and proxy voting, shareholder identification, market claims and buyer protection along the custody chain."
image: /assets/article/finance/iso20022-securities-events-seev.png
isMath: false
---



Owning a share is not a static thing. The company pays dividends, offers rights, splits its stock, and calls its holders to vote at meetings. Each of these is a **securities event**, and communicating them down the chain from issuer to investor, then collecting the investors' choices back up, is what ISO 20022's `seev` business area is for. It is a large area, seventy-three messages, because it spans several distinct processes: corporate actions, general meetings and proxy voting, shareholder identification, market claims, and buyer protection. This article maps those sub-domains and follows the corporate-action lifecycle that anchors the area.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes the following background on the standard and on how securities are held.

- **ISO 20022 message identifiers.** Every message type has a four-part identifier made of the business area, the message number, a variant and a version, as the [series overview]({{site.url_complet}}/2026/07/17/iso20022-standard-overview/) explains. This article names messages by area and number only, such as `seev.031`.
- **Business Application Header.** Where a community uses it, a business message travels with a `head.001` header that carries the sender, the receiver, the message definition and, optionally, a signature, so the `seev` payloads described here hold only the business content.
- **Central securities depository (CSD).** The institution that keeps the issuer-level record of a security and settles transfers between its participants, typically banks and custodians. In `seev` it is the link between the issuer's agent and the custodians below it.
- **Holder of record and beneficial owner.** Securities are usually registered in the name of an intermediary, while the investor who owns them economically sits further down the chain. Proxy voting and shareholder identification exist because the issuer sees the first and needs to reach the second.
- **Record date and payment date.** The record date is the day on which the holdings that qualify for an event are fixed; the payment date is the day the resulting cash or securities are paid to the holders.
- **Trade date and settlement date.** A trade agreed on the trade date is settled, securities against cash, on a later intended settlement date, through the messages of the [sese area]({{site.url_complet}}/2026/07/17/iso20022-securities-settlement-sese/). Until then the seller is still the holder on the books, which is the lag that market claims and buyer protection deal with.

## What seev covers

A securities event is anything that happens to an issued security during its life and affects its holders. `seev` carries these events across the **custody chain**: from the issuer and its agent, through the central securities depository (CSD), to custodians, and finally to the investors who hold the securities in their accounts. Because the investor is often several intermediaries away from the issuer, the event has to be announced downward and the investor's response gathered upward, at each link.

![Custody chain from issuer through issuer agent, CSD and custodian to the investor: seev.031 and seev.001 notifications go down, seev.033 and seev.004 instructions come back up]({{site.url_complet}}/assets/article/finance/seev-domains-concept.png)

The area splits into several processes that share this chain.

| Sub-domain | Messages | Purpose |
|-----------|----------|---------|
| General meetings and proxy voting | `seev.001` to `seev.008` | Notify meetings, gather votes, disseminate results |
| Agent corporate actions | `seev.009` to `seev.030` | Set up and run a corporate action between issuer agent and CSD |
| Corporate action distribution | `seev.031` to `seev.044` | Announce and process corporate actions to account holders |
| Shareholder identification | `seev.045` to `seev.049` | Disclose shareholder identity up the chain (SRD II) |
| Market claims | `seev.050` to `seev.053` | Compensate entitlements on in-flight trades |
| Buyer protection | `seev.060` to `seev.067` | Let a buyer instruct elections before settlement |

## Corporate actions

Corporate actions are the largest and most-used part of `seev`, the messages between an account servicer (a CSD or custodian) and the account holders it serves. Events come in three kinds, and the distinction drives the flow.

- **Mandatory** events happen automatically, such as a cash dividend or a stock split; the holder receives the outcome without doing anything.
- **Mandatory with choice** events require the holder to pick from options, with a default if it does not.
- **Voluntary** events, such as a tender offer or exercising rights, happen only if the holder elects to take part.

The flagship announcement is the **`seev.031` CorporateActionNotification**, which carries the event: a notification-general-information block, a corporate-action-general-information block giving the event type and its key dates, and the account details of the holder it concerns. Everything else in the corporate-action flow follows from that announcement.

![Sequence between account servicer and account holder: seev.031 notification, seev.032 status, seev.033 election and seev.034 status for elective events, seev.035 and seev.036 movements, seev.050 market claim]({{site.url_complet}}/assets/article/finance/seev-corporate-action-workflow.png)

The lifecycle runs as follows:

- The servicer announces the event with a `seev.031` **Notification** and reports its processing state with a `seev.032` **EventProcessingStatusAdvice**.
- For an elective event, the holder responds with a `seev.033` **CorporateActionInstruction** carrying its election, and the servicer confirms receipt with a `seev.034` **InstructionStatusAdvice**.
- As payment approaches, a `seev.035` **MovementPreliminaryAdvice** tells the holder what it is due to receive, and on the payment date a `seev.036` **MovementConfirmation** confirms the securities or cash credited.
- If a booked movement must be undone, a `seev.037` **MovementReversalAdvice** reverses it.
- Free-text detail that does not fit the structured fields travels in a `seev.038` **CorporateActionNarrative**.
- Cancellations of an event or of an instruction are handled by `seev.039` and `seev.040`.

## General meetings and proxy voting

The first eight messages handle the shareholder's other main right: voting. The flow runs in three steps:

- **Announce.** A `seev.001` **MeetingNotification** announces a general meeting and its agenda, and a `seev.003` **MeetingEntitlementNotification** tells a holder how many votes it may cast.
- **Vote.** The holder instructs its votes with a `seev.004` **MeetingInstruction**; the servicer reports progress with a `seev.006` **MeetingInstructionStatus** and confirms the votes were lodged with a `seev.007` **MeetingVoteExecutionConfirmation**.
- **Report the outcome.** After the meeting, a `seev.008` **MeetingResultDissemination** circulates the result.

This is the proxy-voting chain that lets an investor several custodians removed from the issuer still vote its shares.

## The other sub-domains

Three further processes round out the area.

- **Shareholder identification disclosure** (`seev.045` to `seev.049`) implements the transparency an issuer is entitled to under rules such as the EU Shareholder Rights Directive II: a `seev.045` disclosure request travels down the chain and `seev.047` responses return the identities of the underlying holders.
- **Market claims** (`seev.050` to `seev.053`) handle entitlements on trades that were in flight over a corporate action's record date. A `seev.050` **MarketClaimCreation** raises a claim so the party that should have received a dividend or other benefit is compensated, even though the trade had not yet settled.
- **Buyer protection** (`seev.060` to `seev.067`) lets the buyer of a security involved in an elective event give its election before the trade settles, through a `seev.060` **BuyerProtectionInstruction**, so it does not lose the right to choose because settlement is late.

## Conclusion

The `seev` business area carries the events in the life of a security across the custody chain. Its seventy-three messages cover corporate actions, from the `seev.031` notification through elections to the movement confirmation that pays them, general meetings and the proxy-voting chain that lets distant investors vote, shareholder identification for issuer transparency, market claims that compensate entitlements on unsettled trades, and buyer protection for elective events in flight.

What ties them together is direction: an event is announced downward from issuer to investor, and the investor's choice, an election or a vote, is gathered back upward. Read next to the settlement area `sese` that moves the resulting securities and cash, `seev` carries a security's corporate events to the people who own it.

The diagram summarises the area: the chain that events travel down and choices travel up, the processes that share it, and the hand-over to `sese`.

![Summary of seev: events announced from issuer through the custody chain to the investor, elections and votes gathered back up, five processes sharing the chain, and sese moving the resulting securities and cash]({{site.url_complet}}/assets/article/finance/seev-conclusion-summary-concept.png)

![Mindmap of the seev area covering general meetings and proxy voting, agent corporate actions, corporate action distribution, shareholder identification, market claims, buyer protection and event types]({{site.url_complet}}/assets/article/finance/iso20022-securities-events-seev.png)

## Annex

### Key Terms

The table defines the terms the article uses for securities events, elections and the custody chain.

| Term | Definition |
|------|------------|
| **seev** | The ISO 20022 securities events business area, covering corporate actions, meetings, shareholder identification, market claims, and buyer protection across seventy-three messages. |
| **Corporate action** | An event affecting a security's holders, such as a dividend, split, rights issue, or tender offer. |
| **Mandatory event** | A corporate action that happens automatically, with no choice required from the holder. |
| **Voluntary event** | A corporate action that occurs only if the holder elects to take part. |
| **Corporate action notification (`seev.031`)** | The announcement of a corporate action, carrying the event type, key dates, and affected account. |
| **Corporate action instruction (`seev.033`)** | The holder's election in response to an elective event. |
| **Movement confirmation (`seev.036`)** | The message confirming the securities or cash credited on the payment date. |
| **Proxy voting** | The process by which an investor casts votes at a general meeting through the custody chain, using the `seev.001` to `seev.008` messages. |
| **Market claim** | A compensation for an entitlement on a trade that was unsettled over a corporate action's record date, raised by `seev.050`. |
| **Buyer protection** | The mechanism (`seev.060`) letting a buyer instruct its election on an elective event before the trade settles. |

## Frequently Asked Questions

**Q: What are the three kinds of corporate action, and how do they differ?**

Mandatory, mandatory with choice, and voluntary:

- **Mandatory.** The event, such as a cash dividend or a stock split, happens automatically and the holder simply receives the outcome.
- **Mandatory with choice.** The holder picks from options, and a default applies if it does not respond.
- **Voluntary.** The event, such as a tender offer or the exercise of rights, happens only if the holder actively elects to take part.

The distinction matters because elective events need the holder to send a `seev.033` instruction, while a purely mandatory event needs no response.

**Q: Why does a securities event have to travel through a chain of intermediaries?**

Because the investor usually does not hold its securities directly with the issuer. Its holding sits with a custodian, which holds with another custodian or a CSD, which connects to the issuer's agent. When an event occurs, the announcement has to pass down this chain from the issuer to the investor, and the investor's response, an election or a vote, has to pass back up.

`seev` provides messages for each link, which is why the corporate-action distribution and agent-corporate-action sub-domains both exist: they carry the same event at different points in the chain.

**Q: What is the corporate-action lifecycle in seev messages?**

It begins with a `seev.031` CorporateActionNotification announcing the event and a `seev.032` status advice on its processing. For an elective event, the holder sends a `seev.033` instruction with its election and receives a `seev.034` status advice.

Before payment, a `seev.035` movement preliminary advice states what the holder is due, and on the payment date a `seev.036` movement confirmation records what was credited. A `seev.037` reversal advice can undo a booked movement, and cancellations are handled by `seev.039` and `seev.040`. The arc runs from announcement, through election where needed, to the confirmed payment.

**Q: What problem do market claims solve?**

They solve who gets an entitlement when a trade is unsettled over a corporate action's record date. If you buy shares just before a dividend record date but the trade has not settled by then, the dividend is paid to the seller who is still the holder of record, even though you are economically entitled to it.

A market claim corrects this: a `seev.050` MarketClaimCreation raises a claim so the benefit is passed to the party that should have received it. Buyer protection (`seev.060`) addresses a related timing problem for elective events, letting a buyer instruct its election before its trade settles.

**Q: How does shareholder identification in seev relate to regulation?**

The shareholder-identification messages (`seev.045` to `seev.049`) implement an issuer's right to know who its shareholders are, a right strengthened in the EU by the Shareholder Rights Directive II. Because holdings are layered through intermediaries, an issuer cannot see the underlying investors directly.

A `seev.045` disclosure request travels down the custody chain and `seev.047` responses return the identities back up, so the issuer can assemble a picture of its beneficial owners. It is an example of regulation driving a dedicated sub-domain into an ISO 20022 business area.

**Q: How does seev connect to sese?**

They handle different halves of a corporate action's effect. `seev` announces the event and gathers the holder's choice; `sese` moves the securities and cash that result. When a `seev.036` movement confirmation reports that a holder has been credited with new shares or cash, the underlying movement is a settlement handled in the `sese` area. In short, `seev` decides what should happen to a holding because of an event, and `sese` performs the resulting transfer.

## Gaps

These points are not settled by the article or its cited sources and should be checked before relying on it.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The article counts seventy-three messages but does not say how. On 2026-12-29 the catalogue lists 73 `seev` entries for 60 message numbers: `seev.001` to `seev.042`, `seev.044` to `seev.053` and `seev.060` to `seev.067` (there is no `seev.043` and no `seev.054` to `seev.059`), and the thirteen corporate-action messages `seev.031` to `seev.042` and `seev.044` each come in a `.001` and a `.002` variant. Every number therefore falls inside a row of the sub-domain table; the count of seventy-three includes the variants. | A reader comparing the count with the table may look for twelve missing messages. | ISO 20022 Registration Authority, [ISO 20022 Message Definitions](https://www.iso20022.org/iso-20022-message-definitions?page=1), `seev` set (undated, accessed 2026-12-29). |
| The article names messages without their variant and version (`seev.031` rather than `seev.031.001.xx`). On 2026-12-29 the current versions include `seev.031.001.16`, `seev.033.001.14`, `seev.036.001.17` and `seev.001.001.13`. | Block names and code lists can change between versions, so a reader cannot tell which release the description follows. | The current version of each message cited, in the [ISO 20022 catalogue](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1). |
| The meeting section names `seev.001`, `003`, `004`, `006`, `007` and `008`, and leaves out `seev.002` MeetingCancellation and `seev.005` MeetingInstructionCancellationRequest. | The proxy-voting flow may have steps, such as cancellations, that the article does not show. | The meeting messages in the [ISO 20022 securities messages](https://www.iso20022.org/securities) pages. |
| The agent corporate-action sub-domain (`seev.009` to `seev.030`) is described as a range only, with no message named. The catalogue names them AgentCA notification, election, distribution, movement, information, standing-instruction and deactivation messages, all submitted by Euroclear. | The issuer-agent-to-CSD leg of the chain stays a black box in the article. | ISO 20022 Registration Authority, [ISO 20022 Message Definitions](https://www.iso20022.org/iso-20022-message-definitions?page=1), `seev` set (undated, accessed 2026-12-29). |
| The link between shareholder identification and the Shareholder Rights Directive II rests on no cited text: the reference labelled with the Directive points to [ESMA's home page](https://www.esma.europa.eu/). | The regulatory claim cannot be checked from the article's own sources. | [Directive (EU) 2017/828](https://eur-lex.europa.eu/eli/dir/2017/828/oj) of 17 May 2017, amending Directive 2007/36/EC as regards the encouragement of long-term shareholder engagement (OJ L 132, 20 May 2017, accessed 2026-12-29). |
| The article does not name the `sese` messages that carry a corporate-action movement; the [sese article]({{site.url_complet}}/2026/07/17/iso20022-securities-settlement-sese/) mentions a `sese.032` generation notification for transactions generated from a corporate action. | The hand-over from `seev` to `sese` described in the FAQ is not tied to a message. | The `sese` and `seev` message definitions in the [ISO 20022 catalogue](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1). |
| The prerequisites (CSD, holder of record and beneficial owner, record and payment dates, the lag between trade and settlement dates) are recalled from general knowledge. Only the CSD bullet was checked, against the [CPMI glossary](https://www.bis.org/committees/cpmi/glossary) (BIS, accessed 2026-12-29). | A wrong background definition would mislead the reader before the body starts. | A post-trade reference text or the glossary of a CSD. |
| The article describes each message from its name and role and does not say which flows a given market or CSD uses in practice. | Usage differs between markets, so a reader building an integration needs the local rules. | The usage guidelines of the CSD or custodian concerned (not read for this article). |

## References

- [ISO 20022 message definitions catalogue and downloads](https://www.iso20022.org/iso-20022-message-definitions?business-domain=1)
- [ISO 20022 securities messages](https://www.iso20022.org/securities)
- [SWIFT — ISO 20022 for financial institutions](https://www.swift.com/standards/iso-20022)
- [ESMA — Shareholder Rights Directive II](https://www.esma.europa.eu/)
- [Business Application Header (head.001) specification](https://www.iso20022.org/catalogue-messages/additional-content-messages/business-application-header)
- [Claude Code](https://claude.com/product/claude-code)

### Related articles

- [Becoming a CASP Under MiCA — Authorisation, Capital and Custody Obligations (Title V)]({{site.url_complet}}/2026/09/17/mica-casp-authorisation-capital-custody/)
