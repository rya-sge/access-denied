---
layout: post
title: "From Post-Quantum Deadlines to a Migration Roadmap - Inventory, Hybrids, Parameter Sets and Suppliers"
date:   2026-12-04
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: cryptography post-quantum regulation
tags: post-quantum ml-kem ml-dsa tls compliance regulation risk-management governance
description: "How to turn NIST, NSA, UK NCSC, FINMA and ANSSI post-quantum deadlines into one roadmap: which date applies, the inventory, hybrids, parameter sets, suppliers."
image: /assets/article/cryptographie/post-quantum/2026-12-04-post-quantum-migration-roadmap-inventory-hybrids-suppliers-mindmap.png
isMath: false
isMermaid: true
---

An organisation that answers to more than one cryptographic authority gets several post-quantum calendars at once. NIST deprecates RSA, Diffie-Hellman and elliptic-curve cryptography after 2030 and disallows them after 2035, US federal high value assets, high impact systems and other high-sensitivity systems must adopt post-quantum key establishment by 31 December 2030, the UK NCSC sets milestones in 2028, 2031 and 2035, and Switzerland's financial supervisor FINMA recommends a roadmap by mid-2027. France's ANSSI sets no date but recommends hybrid cryptography, and the US National Security Agency fixes stricter parameter sets for national-security systems. The companion article, [Post-Quantum Migration Deadlines by Country - What Each Issuer Requires and When]({{site.url_complet}}/2026/12/04/post-quantum-migration-deadlines-by-country/), goes through each of these documents and how binding it is.

This article starts where that one ends: it turns the deadlines into a plan. It shows how to decide which date governs a system, what the inventory must contain, in which order the work runs, how to choose between hybrid and pure post-quantum cryptography, which parameter sets satisfy which regime, and how contracts carry the requirements to suppliers. A requirements checklist in the annex collects the issuers' expectations, each with its source and its binding force.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes the notions below; the companion article explains the documents they come from.

- **The deadlines and their binding force.** NIST IR 8547, OMB M-26-15, CNSA 2.0, the UK NCSC timelines, FINMA Guidance 05/2026, ANSSI's position and the Swiss Government PKI calendar are summarised in [the companion article]({{site.url_complet}}/2026/12/04/post-quantum-migration-deadlines-by-country/). This article cites them by name.
- **Harvest now, decrypt later (HNDL).** An adversary records encrypted traffic today and decrypts it once a cryptanalytically relevant quantum computer, a CRQC, exists. It is the reason key establishment is migrated first: a recorded ciphertext stays exposed for as long as its content matters.
- **Deprecated and disallowed.** In NIST's terms, a deprecated algorithm may still be used if the data owner accepts the risk, and a disallowed one may not be used for the stated purpose.
- **Hybrid key establishment and dual signatures.** A hybrid combines a classical algorithm with a post-quantum one so that the result stays secure if either component holds. For signatures the equivalent is a dual (or composite) signature, valid only when every component verifies.
- **NIST security categories.** Categories 1, 3 and 5 are at least as hard to break as key search on AES-128, AES-192 and AES-256. ML-KEM-512, -768 and -1024 reach categories 1, 3 and 5; ML-DSA-44, -65 and -87 reach categories 2, 3 and 5, where category 2 is defined by collision search on SHA-256.
- **CNSA 2.0.** The NSA's post-quantum algorithm suite for US National Security Systems, set by CNSS Policy 15: ML-KEM-1024, ML-DSA-87, LMS or XMSS for firmware, AES-256 and SHA-384 or SHA-512.
- **Cryptographic inventory.** A list of every place an organisation uses cryptography, with the algorithm, the product and the owner; a cryptography bill of materials (CBOM) is its machine-readable form.

## Sources and scope

The article relies only on the issuers' own publications up to 4 December 2026: NIST, the NSA and CISA, the UK NCSC, FINMA, the Swiss federal cyber-security office and the Swiss Government PKI, ANSSI, and a few industry roadmaps. US federal directives (OMB M-26-15, EO 14412) are known through NIST IR 8547, which quotes them. Translations from French and German are the author's. The checklist in the annex is a compilation of what the issuers ask for, not a document any of them publishes, and its "Force" column is the author's classification of each source.

## Which deadline applies

An organisation subject to several issuers takes the earliest date that applies to each system, not the latest date any of them mentions. Three variables then change the order inside the organisation:

- **Data lifetime.** Data that must stay confidential beyond 2030 can be harvested today. OMB M-26-15 uses exactly that criterion ("data expected to remain mission-sensitive in 2030"), and ANSSI uses it for products.
- **Signature lifetime.** A CRQC makes forgery possible for every classical key at the same time. The keys that matter most are those still trusted when that happens, and they are also the slowest to replace: roots of trust, firmware keys and long-lived on-chain keys. IR 8547 calls the move to post-quantum signatures "also urgent due to the longer duration and greater complexity of the transition process".
- **Upgradeability.** Hardware that cannot be updated after purchase has to be bought post-quantum now. The NSA press release ("Failing to implement quantum-resistant protections during acquisition could create persistent vulnerabilities") and the NCSC 2028 milestone on "long-lived hardware roots of trust" both target it.

A worked example shows how the calendars combine. Take a Swiss bank, supervised by FINMA, with UK operations and a US federal agency as a client. The table lists what falls due and how binding it is on the bank:

| Date | Issuer | What is due | Binding on the bank |
|---|---|---|---|
| Mid-2027 | FINMA | A post-quantum roadmap, with target dates for critical processes and for full migration | Supervisory recommendation |
| 2028 | UK NCSC | Discovery, assessment and an initial plan for the UK estate | Advice |
| 1 January 2031 | UK NCSC | Highest-priority migration activities | Advice |
| 31 December 2030 and 31 December 2031 | OMB M-26-15 | Post-quantum key establishment, then signatures, if the bank's service is part of one of the agency's high value assets, high impact systems or other systems with highly sensitive data | Only if the agency passes the dates on by contract (an inference; no issuer document says so) |
| 2035 (NIST: after 2035) | UK NCSC; NIST | Migration complete; quantum-vulnerable algorithms disallowed under NIST standards | Advice; through any NIST-approved module the bank relies on |

Two more calendars apply when the bank's systems touch them. NIST's disallowance after 2035 is the outer limit for anyone who relies on NIST-approved modules. The Swiss Government PKI's recommendation sheet says RSA "should no longer be used from 2030" (translated), restating the US schedule; it does not say whom it binds, so a bank that relies on that PKI should ask FOITT/BIT.

## The inventory

NIST, the NSA, the NCSC, FINMA, the Swiss federal cyber-security office and the Swiss Government PKI all describe a migration process, and each puts the inventory at the start, next to governance. ANSSI's two documents contain no inventory step. The scopes add up to one list:

- **NSA**: TLS, IPsec, SSH, PKI and certificates, code signing, Wi-Fi and identity credentials, with "make/model/patch level" and owners.
- **FINMA**: stored data, key management, authentication, outsourced services and distributed ledgers.
- **NCSC**: network equipment, IoT and industrial control devices, end-user tokens and devices in the field, and the lifetime of each kind of data.
- **Swiss federal cyber-security office**: an SBOM or CBOM, "a sensible first step".

Each entry records whether the algorithm is quantum-vulnerable; FINMA's examples are "RSA, ECDSA, EdDSA, DH, EC-DH". The NSA advisory also asks every organisation to flag the algorithms that neither CNSA 2.0 nor CNSA 1.0 approves: DSA, elliptic curves other than P-384 and P-521, EdDSA, deprecated Diffie-Hellman groups and pairing-based cryptography.

## The order of work

The issuers that describe a process agree on its main steps, and the flowchart below combines them. Strategy and inventory start together, classification follows, then key establishment and signatures run in parallel, with key establishment first in most sources. Each box names the issuers that state that step.

```mermaid
flowchart TD
    G["Board-approved strategy and target dates<br/>FINMA 3.1, NCSC 2028"] --> P["Classify by data lifetime, signature lifetime, upgradeability<br/>OMB M-26-15, FINMA 3.3, NCSC"]
    I["Inventory every use of cryptography<br/>NSA action 1, FINMA 3.2, NCSC discovery, Swiss CBOM advice"] --> P
    P -->|"first in most sources"| K["Key establishment: TLS 1.3, hybrid or ML-KEM<br/>NSA action 2, NCSC TLS, ANSSI TLS, NIST SP 800-52 revision"]
    P -->|"in parallel"| S["Roots, certificates, code and firmware signing<br/>NSA actions 3 and 4, ML-DSA, LMS or XMSS"]
    K --> V["Update products, require agility from suppliers<br/>NSA action 5, FINMA 3.5, NCSC 2028"]
    S --> V
    V --> T["Triage what cannot move: isolate, monitor, replace<br/>NSA action 6, OMB M-26-15"]
```

Key establishment comes first in NIST IR 8547, ANSSI's TLS sheet, the NCSC's TLS guidance and Cloudflare's roadmap, because HNDL makes today's traffic a target. Other sources move signatures up as well:

- the NSA press release singles out firmware signatures and hardware roots of trust, which "may be difficult or impossible to update after acquisition";
- the NSA advisory orders its six actions by "quick wins with the broadest reach first", not by function;
- Google said in March 2026 that it had "adjusted our threat model to prioritize PQC migration for authentication services";
- Cloudflare's December 2026 roadmap brings post-quantum authentication forward to 2027, explaining that "AI-accelerated research changed that";
- OMB M-26-15 sets the federal signature deadline only one year after the key-establishment one.

## Hybrid or pure

The issuers do not agree, and an organisation under several of them needs a configuration that satisfies the strictest one:

- **ANSSI** calls the combination of a classical and a post-quantum algorithm *hybridation*, and considers it necessary wherever post-quantum protection is needed, in the short and medium term, for key exchange and for signatures; it is optional only for the hash-based schemes. For products evaluated for an ANSSI security visa, hybridation is an evaluation requirement: every product that includes post-quantum protection "doit mettre en œuvre l'hybridation", that is, must implement it.
- **The Swiss federal cyber-security office** called hybrid operation "ideal for migration" in 2024 and, in 2025, found it "advisable to choose a complementary approach that combines conventional methods with PQC methods". **FINMA** reports that "various organisations" recommend hybrid over pure algorithms in the short to medium term, while warning that hybrids add complexity and implementation risk.
- **The Swiss Government PKI** finds a hybrid approach "besonders für Signaturen" suited (particularly suited to signatures), because classical and post-quantum signatures can be used and validated independently.
- **The NCSC** recommends both hybrid and pure post-quantum TLS configurations, so that systems are ready for "a pure PQC future".
- **NIST** allows hybrids and will accommodate them in [FIPS 140](https://doi.org/10.6028/NIST.FIPS.140-3) validation "when suitably combined with a NIST-approved scheme", but calls them "typically expected to be temporary measures that lead to a second transition to cryptographic tools that use only PQC algorithms". The combiners are in [SP 800-227](https://doi.org/10.6028/NIST.SP.800-227).
- **The NSA** advisory treats hybrid key exchange as optional ("If needing a hybrid key exchange, configure according to IETF RFC 10024").

In practice, a hybrid TLS 1.3 key exchange is the first step that fits the most issuers, with qualifiers:

- the NCSC recommends hybrid configurations following [RFC 10024](https://datatracker.ietf.org/doc/rfc10024/);
- NIST accommodates hybrids in FIPS 140 validation when an approved scheme, such as ML-KEM, is part of the combination;
- the NSA advisory allows a hybrid configured per RFC 10024, but for National Security Systems CNSA 2.0 requires ML-KEM-1024, and the advisory flags elliptic curves other than P-384 and P-521, so a hybrid built on ML-KEM-768 or on another curve does not meet CNSA 2.0;
- ANSSI's TLS sheet of February 2026 predates RFC 10024 and cites the IETF drafts it came from, so its acceptance of the RFC's groups is an inference, and it prefers level 5.

For signatures there is no such convergence. In February 2026 ANSSI noted that "there are no standards for hybrid authentication" (translated). On 15 October 2026 the NCSC announced post-quantum authentication recommendations for TLS for "the coming months"; whether they have been published since was not checked.

## Parameter sets

The parameter set depends on the strictest regime that applies to the system:

| Regime | Key establishment | Signatures |
|---|---|---|
| NIST default | ML-KEM-768 ("default parameter set") | ML-DSA, SLH-DSA, LMS, XMSS at any approved set |
| CNSA 2.0 (NSS) | ML-KEM-1024 | ML-DSA-87; LMS or XMSS for firmware and software |
| CNSA 1.0 interim | ECDH P-384, RSA or DH ≥ 3072 bits | ECDSA P-384, RSA ≥ 3072 bits |
| ANSSI | Level 5 preferred, else level 3 (ML-KEM-1024 or -768); FrodoKEM accepted | Level 5 preferred, else level 3 (ML-DSA-87 or -65) |
| Swiss Government PKI | not specified | ML-DSA level 3 described as the common PKI choice |

A product sold into both CNSA 2.0 and French markets can meet both for key establishment with a hybrid built on ML-KEM-1024 and P-384; ML-KEM-768 meets the NIST default but not CNSA 2.0.

For signatures, ML-DSA-87 meets CNSA 2.0 and ANSSI's level-5 preference, but whether CNSA 2.0 accepts it inside the hybrid signature ANSSI recommends is not stated in the documents behind this article (see Gaps). Symmetric primitives need only a size margin: NIST believes every approved symmetric primitive with at least 128 bits of classical security meets at least category 1, while ANSSI and CNSA 2.0 ask for AES-256 and SHA-384 or more. The [ML-KEM]({{site.url_complet}}/2026/06/29/ml-kem-fips-203-post-quantum-key-encapsulation/) and [ML-DSA]({{site.url_complet}}/2026/06/29/ml-dsa-fips-204-post-quantum-signatures/) articles on this site describe the parameter sets themselves.

## Suppliers and crypto-agility

Most of the migration happens inside products bought from others, and the issuers use contracts to reach it:

- the NSA asks for CNSA 2.0 "in acquisitions" and for vendor readiness checks;
- FINMA wants crypto-agility as "a prerequisite for all new outsourcing arrangements in the software and data sectors";
- the NCSC's 2028 milestone includes "Communicate your needs to your suppliers";
- Cloudflare will require post-quantum cryptography of its critical vendors.

Agility also covers the change after this one. NIST's report ends its scope section on "building long-term cryptographic agility", FINMA expects that "algorithms currently regarded as secure will need to be replaced", and China's own algorithm competition may give that market a different algorithm set. The NCSC describes agility as "a spectrum rather than a binary property", and notes that "For most systems, PQC migration will involve at least two steps": introducing post-quantum algorithms, then withdrawing the classical ones. The requirements checklist in the annex turns these points into rows an auditor can tick.

## Conclusion

The issuers' deadlines differ, but the plan they imply is the same:

- **Dates.** For each system, the earliest applicable date governs: FINMA's mid-2027 roadmap, the NCSC's 2028 and 2031 milestones, the federal 2030–2031 deadlines where a contract carries them, and NIST's disallowance after 2035 as the outer limit.
- **Order.** Strategy and inventory come first, then classification by data lifetime, signature lifetime and upgradeability. Key establishment has priority in most sources because of HNDL; firmware, long-lived signing keys and authentication run in parallel, and Google and Cloudflare have moved authentication up.
- **Hybrid or pure.** A hybrid TLS 1.3 key exchange following RFC 10024 is recommended by the NCSC, accommodated by NIST and allowed by the NSA advisory, with ML-KEM-1024 and P-384 for National Security Systems; ANSSI's acceptance of the RFC's groups is an inference from its earlier TLS sheet. For signatures, ANSSI noted in February 2026 that no hybrid standard existed.
- **Parameters.** ML-KEM-1024 with ML-DSA-87 meets the strictest rules (CNSA 2.0 and ANSSI's preference); ML-KEM-768 is NIST's default.
- **Suppliers.** Crypto-agility and post-quantum support belong in procurement and outsourcing contracts, which is where the NSA and FINMA put them; the NCSC asks organisations to tell their suppliers what they need.

The diagram summarises the plan for one system: the date that governs it, the order of work, and what each branch settles on. Solid arrows follow the order of work.

```mermaid
flowchart TD
    A["One system under several issuers"]
    D["Earliest applicable date governs: FINMA mid-2027, NCSC 2028 and 2031, federal 2030 to 2031 if a contract carries them, NIST after 2035 as the outer limit"]
    I["Strategy and inventory, then classification by data lifetime, signature lifetime and upgradeability"]
    K["Key establishment first in most sources, because of HNDL"]
    S["Firmware, long-lived signing keys and authentication in parallel"]
    H["Hybrid TLS 1.3 per RFC 10024: recommended by the NCSC, accommodated by NIST, allowed by the NSA advisory; ANSSI acceptance inferred"]
    KP["ML-KEM-1024 meets the strictest rules; the NSA's CNSA 2.0 profile for TLS 1.3 takes it alone, not in a hybrid; ML-KEM-768 is the NIST default"]
    SP["ML-DSA-87 meets the strictest rules; no hybrid signature standard as of February 2026 (ANSSI)"]
    P["Suppliers: crypto-agility and post-quantum support written into procurement and outsourcing contracts"]
    A --> D --> I
    I --> K --> H --> KP
    I --> S --> SP
    KP --> P
    SP --> P
```

![Mindmap of a post-quantum migration roadmap built from the issuers' deadlines: which date applies, the inventory scope, the order of work, hybrid or pure cryptography, parameter sets by regime, and suppliers and crypto-agility]({{site.url_complet}}/assets/article/cryptographie/post-quantum/2026-12-04-post-quantum-migration-roadmap-inventory-hybrids-suppliers-mindmap.png)

## Annex

### Key Terms

The table defines the terms the roadmap relies on, from the threat it answers to the algorithm suites and the contract vocabulary.

| Term | Definition |
|------|------------|
| **CRQC** | Cryptanalytically relevant quantum computer: a quantum computer able to break deployed RSA or elliptic-curve keys. |
| **Harvest now, decrypt later (HNDL)** | Recording encrypted data today to decrypt it once a CRQC exists; the reason key establishment is migrated first. |
| **Hybrid key establishment** | A key exchange that combines a classical and a post-quantum scheme so the derived key stays secure if either component is secure. |
| **Hybridation** | ANSSI's French term for hybrid cryptography, used in this article when reporting ANSSI's position. |
| **Dual signature** | Two or more signatures on the same message, all of which must verify; NIST's term for a hybrid signature. |
| **ML-KEM** | The module-lattice key-encapsulation mechanism of FIPS 203, with parameter sets 512, 768 and 1024. |
| **ML-DSA** | The module-lattice signature scheme of FIPS 204, with parameter sets 44, 65 and 87. |
| **SLH-DSA, LMS, XMSS** | Hash-based signature schemes: SLH-DSA is stateless (FIPS 205); LMS and XMSS are stateful (SP 800-208) and suited to firmware signing. |
| **NIST security category** | A post-quantum strength level defined by a symmetric reference: categories 1, 3 and 5 match AES-128, AES-192 and AES-256 key search. |
| **CNSA 2.0** | The NSA's post-quantum suite for National Security Systems: ML-KEM-1024, ML-DSA-87, LMS/XMSS, AES-256, SHA-384/512. |
| **CNSA 1.0** | The classical suite of 2016: P-384, RSA and DH of at least 3072 bits; the NSA's interim for systems that cannot move yet. |
| **High value asset, high impact system** | US federal systems that OMB M-26-15 moves onto the 2030–2031 schedule, together with other systems with highly sensitive data; a high impact system has at least one FIPS 199 security objective rated "high". |
| **Crypto-agility** | The ability to replace cryptographic algorithms without disrupting operations or redesigning the system. |
| **CBOM** | Cryptography bill of materials: a machine-readable record of the cryptographic components and algorithms a system uses. |

### Requirements Checklist

The issuers do not publish one checklist, so this one collects their stated expectations into rows an organisation can tick. Each row names its source and its force, using these labels:

- **Federal obligation**: a "must" in OMB M-26-15, binding US federal agencies.
- **Federal guidance**: a "should" in the federal directives as IR 8547 reports them.
- **Federal goal**: the 2035 target of National Security Memorandum 10.
- **NSS requirement**: CNSA 2.0 under CNSS Policy 15, binding National Security Systems.
- **PKI recommendation**: the Swiss Government PKI's recommendation sheet, whose 2030 and 2035 dates restate the US schedule and which does not say whom it binds.
- **Supervisory recommendation**: what FINMA "recommends" and says it will follow in supervision.
- **Evaluation requirement**: a condition ANSSI sets for a product's security visa.
- **Advice**: guidance that binds no one. This covers the NSA advisory and press release, the NCSC, the Swiss federal cyber-security office and ANSSI's non-normative recommendations.

Apply the rows whose source governs the system in question.

#### Governance and planning

These rows cover the strategy, the roadmap and the dated milestones, from FINMA's mid-2027 roadmap to the 2035 end date.

| Check | # | Requirement | Source | Force |
|:---:|:---:|---|---|---|
| ☐ | G1 | A post-quantum strategy is adopted by the board, with target dates for critical processes and for full migration. | FINMA 05/2026, 3.1 | Supervisory recommendation |
| ☐ | G2 | A post-quantum roadmap exists by mid-2027 at the latest. | FINMA 05/2026, 3.1 | Supervisory recommendation |
| ☐ | G3 | Discovery and assessment are complete and an initial migration plan exists by 2028. | NCSC, March 2025 | Advice |
| ☐ | G4 | The highest-priority migration activities are complete by 1 January 2031. | NCSC, March 2025 and 2 December 2026 | Advice |
| ☐ | G5 | All systems, services and products are migrated by 2035. | NCSC; NSM-10 via IR 8547; Swiss Government PKI | Advice; federal goal; PKI recommendation |
| ☐ | G6 | Systems that cannot support post-quantum cryptography are identified and prioritised for replacement or decommissioning. | OMB M-26-15 via IR 8547 | Federal guidance ("should") |

#### Inventory and classification

These rows cover what the inventory lists and which entries are classified first.

| Check | # | Requirement | Source | Force |
|:---:|:---:|---|---|---|
| ☐ | I1 | Every use of cryptography is inventoried: TLS, IPsec, SSH, PKI, code signing, Wi-Fi, identity credentials, stored data, key management, authentication. | NSA advisory, action 1; FINMA 3.2 | Advice; supervisory recommendation |
| ☐ | I2 | The inventory covers outsourced services, cloud services and distributed ledgers. | FINMA 3.2 | Supervisory recommendation |
| ☐ | I3 | Each entry records the product (make, model, patch level), owner and algorithms, and flags quantum-vulnerable ones. | NSA advisory, action 1; FINMA 3.2 | Advice; supervisory recommendation |
| ☐ | I4 | The inventory is kept as an SBOM or CBOM and continuously updated. | Swiss federal cyber-security office, December 2025; FINMA 3.2 | Advice; supervisory recommendation |
| ☐ | I5 | Data that must remain confidential in the long term is identified and given priority. | FINMA 3.3; OMB M-26-15 via IR 8547 | Supervisory recommendation; federal obligation |
| ☐ | I6 | Long-lived hardware roots of trust are identified for migration. | NCSC 2028 milestone; NSA press release | Advice |

#### Key establishment and TLS

These rows cover the move to TLS 1.3 and post-quantum key exchange, with the stricter rule for National Security Systems last.

| Check | # | Requirement | Source | Force |
|:---:|:---:|---|---|---|
| ☐ | K1 | TLS servers and load balancers run TLS 1.3 (federal agencies: by 2 January 2030). | NSA advisory, action 2; NCSC TLS; OMB M-26-15 via IR 8547 | Advice; federal obligation for the date |
| ☐ | K2 | Post-quantum key exchange is enabled; hybrid configurations follow RFC 10024. | NSA advisory, action 2; NCSC TLS | Advice |
| ☐ | K3 | Weaker elliptic-curve and deprecated Diffie-Hellman options are removed. | NSA advisory, action 2 | Advice |
| ☐ | K4 | For products following ANSSI guidance, key exchange is hybrid; a pre-shared key is used only as a temporary measure (FT-115). | ANSSI 2023; ANSSI-FT-115 | Advice; evaluation requirement for a security visa |
| ☐ | K5 | For NSS, key establishment uses ML-KEM-1024. | CNSA 2.0 (NSA advisory appendix) | NSS requirement |

#### Signatures, PKI and firmware

These rows cover roots of trust, certificates, code and firmware signing, and the federal signature deadline.

| Check | # | Requirement | Source | Force |
|:---:|:---:|---|---|---|
| ☐ | S1 | Post-quantum certificate authorities and roots of trust are in place, and roots use RSA-3072 or P-384 as the base size when infrastructure is updated (2048 bits allowed for legacy support). | NSA advisory, action 3 | Advice |
| ☐ | S2 | Certificates on deprecated algorithms are reissued, software and firmware re-signed, and old trust anchors removed. | NSA advisory, action 4 | Advice |
| ☐ | S3 | Quantum-resistant firmware signatures and hardware roots of trust are prioritised and required at acquisition. | NSA press release | Advice |
| ☐ | S4 | For NSS, signatures use ML-DSA-87, or LMS/XMSS for firmware and software. | CNSA 2.0 (NSA advisory appendix) | NSS requirement |
| ☐ | S5 | Federal high value assets, high impact systems and other high-sensitivity systems use post-quantum signatures by 31 December 2031. | OMB M-26-15 via IR 8547 | Federal obligation |

#### Products, suppliers and agility

These rows cover product configuration, contracts with suppliers, and what to do with systems that cannot be upgraded.

| Check | # | Requirement | Source | Force |
|:---:|:---:|---|---|---|
| ☐ | P1 | Products are updated to enable post-quantum cryptography and configured to use only the approved profile, with no non-PQC defaults left. | NSA advisory, action 5 | Advice |
| ☐ | P2 | CNSA 2.0 requirements are written into acquisitions (NSS). | NSA press release | Advice ("should") |
| ☐ | P3 | Crypto-agility is a requirement for systems procured or developed, and a prerequisite in new outsourcing contracts. | FINMA 3.4 and 3.5 | Supervisory recommendation |
| ☐ | P4 | Suppliers are told the organisation's post-quantum needs, and their readiness is checked. | NCSC 2028 milestone; NSA advisory, action 5 | Advice |
| ☐ | P5 | Systems that cannot be upgraded have a mitigation plan, are isolated, and live traffic is monitored for weak cryptography. | NSA advisory, action 6 | Advice |

## Frequently Asked Questions

**Q: Which parameter sets should a product use if it must meet CNSA 2.0 and French requirements?**

ML-KEM-1024 for key establishment and ML-DSA-87 for signatures, which are the CNSA 2.0 choices and match ANSSI's preference for level 5. For ANSSI the post-quantum algorithm should be combined with a classical one in a hybrid. For key establishment that means a hybrid built on ML-KEM-1024.

For signatures, whether CNSA 2.0 accepts ML-DSA-87 inside a hybrid signature is not stated in the documents behind this article. Firmware and software signing may use LMS or XMSS under CNSA 2.0, and ANSSI makes hybridation optional for those hash-based schemes.

**Q: Do the issuers agree on hybrid versus pure post-quantum cryptography?**

No. The positions range from necessary to temporary:

- ANSSI considers hybridation necessary in the short and medium term, except for hash-based signatures.
- The Swiss federal cyber-security office calls hybrid operation ideal for migration; FINMA reports that other organisations recommend it in the short to medium term, while warning of its complexity.
- The NCSC recommends both hybrid and pure post-quantum TLS.
- NIST accepts hybrids in FIPS 140 validation but expects them to be temporary.
- The NSA advisory treats hybrid key exchange as an option, configured per RFC 10024, and CNSA 2.0 requires ML-KEM-1024 for National Security Systems.

A hybrid TLS 1.3 key exchange fits all of them, provided its parameters meet the strictest regime that applies; ANSSI's acceptance of the RFC 10024 groups is an inference, because its TLS sheet predates the RFC.

**Q: In the Swiss bank example, why are the OMB M-26-15 dates only an inference for the bank?**

Because OMB M-26-15 binds US federal agencies, not their suppliers. The bank meets those dates only if the agency writes them into its contract, and none of the documents behind this article says that agencies do so. The FINMA date, by contrast, is a supervisory recommendation addressed to the bank directly.

**Q: Why migrate signatures now if harvest-now-decrypt-later only threatens confidentiality?**

Because signature migration takes longer and involves more parties: roots of trust, certificate chains and firmware keys must be replaced before a CRQC can forge them, and hardware that cannot be updated keeps its verification key for its whole life. IR 8547 calls the signature transition "also urgent", the NSA asks for quantum-resistant firmware signatures at acquisition, and OMB M-26-15 sets a signature deadline only one year after the key-establishment one.

**Q: A private company has no regulator among these issuers and no federal contract. Which date binds it?**

None directly. NIST's schedule most likely reaches it, as an inference that IR 8547 does not state, through any product that relies on NIST approval, such as a FIPS 140 validated module: under NIST standards the quantum-vulnerable algorithms are deprecated after 2030 and disallowed after 2035. In practice, its suppliers' roadmaps set the pace: Google aims for 2029 and Cloudflare for 2027. The NCSC's 2028, 2031 and 2035 milestones are a reasonable planning default, but they are advice.

**Q: What should each entry of the cryptographic inventory record?**

Combining the NSA, FINMA and NCSC scopes, each entry records:

- the product, with its make, model and patch level, and its owner;
- the protocol or function it serves, such as TLS, IPsec, SSH, PKI, code signing, stored data, key management or authentication;
- the algorithms and key sizes, and whether they are quantum-vulnerable;
- how long the data or the signature must stay trustworthy.

Outsourced and cloud services and distributed ledgers belong in it too, as FINMA requires.

## Gaps

These points stay open in the issuers' documents; each should be checked before the roadmap is relied on for a compliance decision.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| Whether federal agencies pass the OMB M-26-15 dates on to contractors is an inference. | The Swiss bank example and the contract-driven dates depend on it. | [OMB M-26-15](https://www.whitehouse.gov/wp-content/uploads/2026/06/M-26-15-Execution-of-the-Migration-to-Post-Quantum-Cryptography.pdf) and the agency's contract clauses. |
| How NIST IR 8547 binds non-federal organisations (FIPS 140 validation, contracts) is inferred, not stated. | The answer for a private company with no regulator rests on it. | The revision of [SP 800-131A](https://doi.org/10.6028/NIST.SP.800-131Ar2) that IR 8547 announces. |
| IR 8547 does not say whether legacy use (decrypting or verifying old data) remains allowed after 2035. | Archives and long-term signature verification may need a plan beyond 2035. | The SP 800-131A revision ([Rev. 3 initial public draft](https://csrc.nist.gov/pubs/sp/800/131/a/r3/ipd), cited by IR 8547). |
| ANSSI noted in February 2026 that no standard for hybrid authentication existed; the NCSC announced post-quantum authentication recommendations for TLS on 15 October 2026 for "the coming months", and their publication since was not checked. | The signature column of the roadmap has no common hybrid target. | IETF work on composite and dual signatures; future [NCSC TLS guidance](https://www.ncsc.gov.uk/blogs/post-quantum-updates-to-our-tls-guidance). |
| The NCSC TLS profiles themselves were not read, only the blog announcing them. | The exact TLS groups and parameter sets the NCSC recommends are not given here. | The NCSC TLS guidance linked from that blog. |
| The CNSA 2.0 transition dates were not covered when the article was written. Checked on 2026-12-29 in the NSA's FAQ (version 2.2, October 2026, p. 17): under CNSS Policy 15, CNSA 2.0 algorithms are required in all new NSS acquisitions by 1 January 2027; NSS equipment and services that cannot support CNSA 2.0 must be phased out by 31 December 2030 unless an exception is granted; CNSA 2.0 is mandated, for full quantum resistance, by 31 December 2031. The FAQ adds that "specific deadlines are dependent on equipment type" (p. 9) without listing them. | The parameter-set table for NSS now has a deadline: 2027 for what is bought, 2030 for what cannot support CNSA 2.0, 2031 for everything. | NSA, [*CNSA 2.0 and Quantum Computing FAQ*](https://media.defense.gov/2022/Sep/07/2003071836/-1/-1/0/CSI_CNSA_2.0__FAQ_v2.2.PDF), U/OO/6072712-26, version 2.2, October 2026, accessed 2026-12-29 (URL as the NSA advisory gives it; the server refuses automated requests). |
| The body (Hybrid or pure, Parameter sets, and the Conclusion) says that a hybrid built on ML-KEM-1024 and P-384 meets CNSA 2.0. Checked on 2026-12-29, this is not what the NSA's documents say. CNSA 2.0 key establishment is ML-KEM-1024 (CNSS Policy 15, restated in the advisory's appendix). The NSA's CNSA 2.0 profile for TLS 1.3, which the advisory cites as its reference [4], has the client offer ML-KEM-1024 (group `0x0202`) and states that "Any algorithm other than ML-KEM-1024 offered by the client MUST NOT be accepted by a CNSA TLS server establishing a CNSA-compliant connection" (section 7.2.1); the hybrid `SecP384r1MLKEM1024` is not in it. The FAQ (pp. 28-30) says the NSA "will not require NSS developers to use hybrid certified products", that "only the hybrid solution identified by NSA would be considered 'CNSA 2.0 compliant'", and names one such case: IKEv2, where CNSA 1.0 key establishment is followed by an encrypted ML-KEM-1024 exchange. Hybrids with a symmetric key under RFC 8773 or RFC 8784 "may be appropriate" for specialised applications. The advisory's "If needing a hybrid key exchange, configure according to IETF RFC 10024" is configuration advice; it does not make that hybrid CNSA 2.0 compliant. | In TLS 1.3, CNSA 2.0 asks for pure ML-KEM-1024 while ANSSI asks for a hybrid, so no single TLS group meets both. A product sold into both markets would offer both groups and be configured per deployment (an inference). | NSA, [*CNSA 2.0 and Quantum Computing FAQ*](https://media.defense.gov/2022/Sep/07/2003071836/-1/-1/0/CSI_CNSA_2.0__FAQ_v2.2.PDF), version 2.2, October 2026, pp. 28-30, accessed 2026-12-29; A. Becker, M. Jenkins (NSA), [*CNSA Suite 2.0 Profile for TLS 1.3*](https://datatracker.ietf.org/doc/draft-becker-cnsa2-tls-profile/), draft-becker-cnsa2-tls-profile-07, Informational Internet-Draft, 6 December 2026 (revision 06 of 30 October 2026 has the same rule), accessed 2026-12-29. |
| The body says the NSA advisory flags elliptic curves "other than P-384 and P-521". Checked on 2026-12-29: that is the advisory's inventory example (action 1), so the advisory does not flag P-521. But CNSA 1.0, as the advisory's own appendix (Table II, CNSS Policy 15 of October 2016) and the FAQ (p. 24) state it, names P-384 only for ECDH and ECDSA; neither document approves P-521. | P-521 is not flagged by the advisory's example, yet no CNSA document approves it. For CNSA 2.0 key establishment the question does not arise, since ML-KEM-1024 is used alone in TLS 1.3. | NSA, [Cybersecurity Advisory *Immediate Actions to Push Toward Post-Quantum*](https://media.defense.gov/2026/Dec/01/2004039413/-1/-1/0/CSA_Immediate_Actions_Push_Toward_PQC.PDF), PP-26-4956, December 2026, action 1 and Table II, accessed 2026-12-29; NSA, *CNSA 2.0 and Quantum Computing FAQ*, version 2.2, p. 24. |
| ANSSI restated its hybrid preference in its February 2026 TLS sheet; nothing later was found. | Its position after NIST IR 8547 final and the December 2026 events is unknown. | ANSSI's publications page. |
| Whether CNSA 2.0 accepts ML-DSA-87 inside a hybrid or composite signature was not stated in the documents behind this article. Checked on 2026-12-29 in the NSA's FAQ (version 2.2, pp. 29-30): a composite signature is not needed; PKI transitions stand up "a parallel PKI", and "NSS systems using PKI should not use novel mechanisms to support multiple algorithms within a single certificate". Some devices may carry two identity credentials, one from each chain, during the transition. The CNSA 2.0 TLS 1.3 profile (draft-becker-cnsa2-tls-profile-07, section 8.1) accepts only ML-DSA-87 in `signature_algorithms`. | For NSS the answer is no composite certificate: a product that must also meet ANSSI's hybrid recommendation would need two certificate chains rather than one dual-algorithm certificate (an inference). | NSA, [*CNSA 2.0 and Quantum Computing FAQ*](https://media.defense.gov/2022/Sep/07/2003071836/-1/-1/0/CSI_CNSA_2.0__FAQ_v2.2.PDF), version 2.2, October 2026, pp. 29-30, accessed 2026-12-29; [draft-becker-cnsa2-tls-profile-07](https://datatracker.ietf.org/doc/draft-becker-cnsa2-tls-profile/), 6 December 2026, accessed 2026-12-29. |
| The checklist and its "Force" column are a compilation by the author, not an issuer document. | A row's force is a classification, not a quotation. | The source named in each row. |

## References

### Issuer documents

- NIST, [IR 8547 *Transition to Post-Quantum Cryptography Standards*](https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf), final, October 2026
- NIST CSRC, [*NIST to Revise SP 800-52 Rev. 2*](https://csrc.nist.gov/News/2026/nist-will-revise-tls-guidelines), 19 November 2026
- NSA, [*NSA Advises Immediate Transition to Post-Quantum Cryptography to Protect National Security Systems*](https://www.nsa.gov/Press-Room/Press-Releases-Statements/Press-Release-View/Article/4662430/nsa-advises-immediate-transition-to-post-quantum-cryptography-to-protect-nation/), press release, 2 December 2026
- NSA, [Cybersecurity Advisory *Immediate Actions to Push Toward Post-Quantum*](https://media.defense.gov/2026/Dec/01/2004039413/-1/-1/0/CSA_Immediate_Actions_Push_Toward_PQC.PDF), PP-26-4956, version 1.0, December 2026
- NCSC, [*Timelines for migration to post-quantum cryptography*](https://www.ncsc.gov.uk/guidance/pqc-migration-timelines), version 1.0, 20 March 2025
- NCSC, [*Post-quantum updates to our TLS guidance*](https://www.ncsc.gov.uk/blogs/post-quantum-updates-to-our-tls-guidance), 15 October 2026
- NCSC, [*Cryptographic agility: part of your PQC migration*](https://www.ncsc.gov.uk/blogs/cryptographic-agility-part-of-your-pqc-migration), 3 December 2026
- FINMA, [Guidance 05/2026 *Quantum computing*](https://www.finma.ch/en/~/media/finma/dokumente/dokumentencenter/myfinma/4dokumentation/finma-aufsichtsmitteilungen/20260709-finma-aufsichtsmitteilung-05-2026.pdf?sc_lang=en&hash=0C6FDB12F5427E073560E67D88CCEB96), 9 July 2026
- Swiss NCSC, [*Action required in relation to post-quantum cryptography (PQC)*](https://www.bacs.admin.ch/dam/en/sd-web/J0q1c57a5MyR/einschaetzung_bacs_pqc-en.pdf), 15 November 2024
- Swiss NCSC, [*Technology brief: Quantum computers and post-quantum cryptography*](https://www.bacs.admin.ch/dam/en/sd-web/hVD1MMR21Uab/technologiebetrachtung-qcpqc-en.pdf), 8 December 2025
- FOITT/BIT, Swiss Government PKI, [*Post Quantum Cryptography*](https://www.bit.admin.ch/dam/en/sd-web/rMtZYMHddSKl/post-quantum-cryptography-de.pdf) (German), undated, online by February 2026
- FOITT/BIT, Swiss Government PKI, [*Empfohlene Algorithmen – Abkündigung RSA*](https://www.bit.admin.ch/dam/en/sd-web/AxB62cQzpkmh/empfohlene-algorithmen-abk%C3%BCndigung-rsa-de.pdf) (German), undated, online by February 2026
- ANSSI, [*Avis de l'ANSSI sur la migration vers la cryptographie post-quantique (suivi 2023)*](https://cyber.gouv.fr/publications/avis-de-lanssi-sur-la-migration-vers-la-cryptographie-post-quantique-0) (French), 21 December 2023
- ANSSI, [*Transition post-quantique de TLS 1.3*](https://messervices.cyber.gouv.fr/documents-guides/transition_post_quantique_tls_1_3.pdf), ANSSI-FT-115, version 1.0 (French), 2 February 2026

### Industry

- Google, [*Quantum frontiers may be closer than they appear*](https://blog.google/innovation-and-ai/technology/safety-security/cryptography-migration-timeline/), 25 March 2026
- Cloudflare, [*Project Quantum Leap: Cloudflare will be fully post-quantum in 2027*](https://blog.cloudflare.com/project-quantum-leap/), 3 December 2026

### Standards

- NIST, [FIPS 140-3 *Security Requirements for Cryptographic Modules*](https://doi.org/10.6028/NIST.FIPS.140-3), 2019
- NIST, [SP 800-131A Rev. 2 *Transitioning the Use of Cryptographic Algorithms and Key Lengths*](https://doi.org/10.6028/NIST.SP.800-131Ar2), 2019
- NIST, [SP 800-227 *Recommendations for Key-Encapsulation Mechanisms*](https://doi.org/10.6028/NIST.SP.800-227), 2025
- IETF, [RFC 10024 *Post-Quantum Traditional (PQ/T) Hybrid Key Agreement Mechanisms for TLS 1.3*](https://datatracker.ietf.org/doc/rfc10024/)

### Related articles

- [Post-Quantum Migration Deadlines by Country - What Each Issuer Requires and When]({{site.url_complet}}/2026/12/04/post-quantum-migration-deadlines-by-country/)
- [Post-Quantum Cryptography in 2026 — The Algorithms, What They Do and Who Deploys Them]({{site.url_complet}}/2026/10/29/post-quantum-cryptography-algorithms-overview/)
- [ML-KEM — The Module-Lattice Key-Encapsulation Standard (FIPS 203)]({{site.url_complet}}/2026/06/29/ml-kem-fips-203-post-quantum-key-encapsulation/)
- [ML-DSA — The Module-Lattice Digital Signature Standard (FIPS 204)]({{site.url_complet}}/2026/06/29/ml-dsa-fips-204-post-quantum-signatures/)
- [TLS 1.3 - Overview]({{site.url_complet}}/2024/11/04/TLS1.3-overview/)
- [AWS-LC Post-Quantum Support - How ML-KEM and ML-DSA Fit in a FIPS 140-3 Module]({{site.url_complet}}/2026/12/04/aws-lc-ml-kem-ml-dsa-fips-library/)
