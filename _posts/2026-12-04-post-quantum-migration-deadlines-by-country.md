---
layout: post
title: "Post-Quantum Migration Deadlines by Country - What Each Issuer Requires and When"
date:   2026-12-04
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: cryptography post-quantum regulation
tags: post-quantum ml-kem ml-dsa tls compliance regulation risk-management governance
description: "NIST deprecates RSA and ECC after 2030, the UK NCSC sets 2028, 2031 and 2035, FINMA wants a roadmap by mid-2027: each PQC deadline and how binding it is."
image: /assets/article/cryptographie/post-quantum/2026-12-04-post-quantum-migration-deadlines-by-country-mindmap.png
isMath: false
isMermaid: true
---

Every agency covered here except China's names the same replacement: RSA, Diffie-Hellman and elliptic-curve cryptography give way to the NIST standards ML-KEM and ML-DSA, with SLH-DSA, LMS and XMSS for some signatures. The agencies differ on the dates, on how firm those dates are, and on whether the replacement has to be hybrid. NIST plans to deprecate the classical algorithms after 2030 and disallow them after 2035, US federal high value assets, high impact systems and other high-sensitivity systems must move earlier, the UK sets three milestones, Swiss financial supervision asks for a roadmap by mid-2027, France asks for hybrids without a date, and China is still selecting its own algorithms.

This article goes through the documents issuer by issuer: what each one requires, of whom, by when, and in which words. It relies on the issuers' own texts as published up to 4 December 2026, plus a few industry roadmaps and one academic paper on China's algorithm competition, and it separates law, rules for government systems and recommendations. It then puts the milestones side by side. The companion article, [From Post-Quantum Deadlines to a Migration Roadmap - Inventory, Hybrids, Parameter Sets and Suppliers]({{site.url_complet}}/2026/12/04/post-quantum-migration-roadmap-inventory-hybrids-suppliers/), turns them into a plan for an organisation that answers to several of these issuers at once. The algorithms themselves are covered in [an earlier overview of the post-quantum standards]({{site.url_complet}}/2026/10/29/post-quantum-cryptography-algorithms-overview/).

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article relies on a few notions from cryptographic policy without deriving them:

- **Harvest now, decrypt later (HNDL).** An adversary records encrypted traffic today and decrypts it once a cryptanalytically relevant quantum computer, a CRQC, exists. It is why NIST IR 8547 and ANSSI's TLS sheet give key establishment priority: a signature only has to resist forgery while it is still being checked, whereas a recorded ciphertext stays exposed for as long as its content matters.
- **Mosca's inequality.** Data must stay secret for X years, the migration takes Y years, and a CRQC arrives in Z years: if X + Y > Z, the migration started too late. NIST IR 8547 and the Swiss Government PKI both cite it.
- **Deprecated, disallowed, legacy use.** NIST's approval states for an algorithm. A deprecated algorithm may still be used at the data owner's risk, a disallowed one may not be used for the stated purpose, and legacy use allows only processing of data already protected. The section on NIST quotes the definitions.
- **Hybrid key establishment and dual signatures.** A hybrid combines a classical algorithm with a post-quantum one so that the result stays secure if either component holds. For signatures the equivalent is a dual (or composite) signature, valid only when every component verifies.
- **NIST security categories.** Categories 1, 3 and 5 are at least as hard to break as key search on AES-128, AES-192 and AES-256; category 2 is defined by collision search on SHA-256. ML-KEM-512, -768 and -1024 reach categories 1, 3 and 5, and ML-DSA-44, -65 and -87 reach categories 2, 3 and 5. "Level 5" in the French and CNSA recommendations means category 5.
- **National Security Systems (NSS) and CNSA.** A US category of systems whose "owners, operators, and vendors" the NSA addresses directly. Their algorithms are set by CNSS Policy 15 of the Committee on National Security Systems and published by the NSA as the Commercial National Security Algorithm Suite: the classical CNSA 1.0 of 2016 and the post-quantum CNSA 2.0, announced by the NSA in 2022 and set in CNSS Policy 15 in March 2025.
- **Cryptographic inventory.** A list of every place an organisation uses cryptography, with the algorithm, the product and the owner; a cryptography bill of materials (CBOM) is its machine-readable form. NIST, the NSA, the NCSC, FINMA, the Swiss federal cyber-security office and the Swiss PKI's RSA sheet put it at the start of the work; ANSSI's documents do not mention it.

## Sources and scope

This article relies only on the issuers' own publications up to 4 December 2026: NIST, the NSA, CISA and the Office of the National Cyber Director, the UK NCSC, FINMA, the Swiss federal cyber-security office and the Swiss Government PKI, ANSSI, China's ICCS, a few industry roadmaps, and one academic paper on China's algorithm competition (Saarinen, IACR ePrint 2026/2266).

Some texts are known only through another issuer: OMB M-26-15, EO 14412 and NSM-10 through NIST IR 8547, the G7 call to action through ANSSI's announcement, and the four papers of 30 November 2026 through the NCSC's statement. These are marked where they appear and listed in Gaps. Translations from French and German are the author's. When the article says that an issuer sets no date, it means that none of these publications gives one.

## Summary by issuer

The table gives the short answer for each issuer; the sections below quote the wording, and [Milestones side by side](#milestones-side-by-side) has the full comparison.

| Issuer | Binding force | Headline date |
|---|---|---|
| NIST, IR 8547 (US) | NIST standards; federal use through SP 800-131A | Quantum-vulnerable public key deprecated after 2030, disallowed after 2035 |
| OMB M-26-15 (US) | Obligation for federal agencies | Post-quantum key establishment by 31 December 2030 and signatures by 31 December 2031 for high value assets, high impact systems and other high-sensitivity systems |
| CNSS and NSA (US) | Requirement for National Security Systems | CNSA 2.0 algorithms; transition dates not covered here |
| UK NCSC | Advice | 2028, 1 January 2031, 2035 |
| FINMA (Switzerland) | Supervisory recommendation | Roadmap by mid-2027 |
| Swiss Government PKI | Recommendation; addressees not stated | RSA not to be used from 2030, all systems switched by 2035, restating the US schedule |
| ANSSI (France) | Recommendation | No date; hybrid cryptography recommended |
| ICCS (China) | Algorithm selection | No migration date |

## United States

The US has the most documents and the only dated obligations in this article. Four layers sit on top of each other: NIST's algorithm schedule, the federal directives that move some systems earlier, the NSA's rules for national-security systems, and the statements of 2 December 2026. The diagram shows who each layer binds; an arrow points from a layer to the one it tightens.

```mermaid
flowchart TD
    D["2 December 2026 statements<br/>ONCD, NSA, CISA: accelerate, no new dates"]
    F["EO 14412 and OMB M-26-15<br/>bind federal agencies: 2030 and 2031 dates"]
    C["CNSS Policy 15 and CNSA 2.0<br/>bind National Security Systems: stricter parameters"]
    N["NIST IR 8547<br/>algorithm schedule: deprecated after 2030, disallowed after 2035"]
    D -->|"accelerates"| F
    D -->|"accelerates"| C
    F -->|"earlier dates than"| N
    C -->|"stricter parameters than"| N
```

### NIST IR 8547: the schedule for the algorithms

[NIST IR 8547, *Transition to Post-Quantum Cryptography Standards*](https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf) was published in its final form in October 2026. Section 4 states NIST's plan in one sentence: "NIST will deprecate quantum-vulnerable public-key cryptography after 2030 and disallow its use under NIST standards and guidelines after 2035." Its tables apply that sentence to every family:

| Quantum-vulnerable family | NIST standard | Transition in IR 8547 |
|---|---|---|
| ECDSA, RSA signatures (≥ 112 bits of classical security), EdDSA (≥ 128 bits) | [FIPS 186](https://doi.org/10.6028/NIST.FIPS.186-5) | Deprecated after 2030, disallowed after 2035 |
| Finite-field and elliptic-curve Diffie-Hellman and MQV | SP 800-56A | Deprecated after 2030, disallowed after 2035 |
| RSA key establishment | SP 800-56B | Deprecated after 2030, disallowed after 2035 |

Symmetric cryptography follows a separate and earlier transition, about classical strength rather than quantum attacks. IR 8547 notes that NIST has "a few symmetric cryptography standards at the 112-bit security level, which will be disallowed in 2030", without naming them. Every approved symmetric primitive with at least 128 bits of classical security is believed to meet at least category 1.

The words are defined. IR 8547 takes them from [SP 800-131A](https://doi.org/10.6028/NIST.SP.800-131Ar2), the NIST guideline on algorithm transitions:

> **Deprecated** means that the algorithm and key length/strength may be used, but there is some security risk. The data owner must examine this risk potential and decide whether to continue to use a deprecated algorithm or key length.
>
> **Disallowed** means that the algorithm, key length/strength, parameter set, or scheme is no longer allowed for the stated purpose.
>
> **Legacy use** means that the algorithm, scheme, or parameter set may only be used to process already protected information (e.g., to decrypt ciphertext data or to verify a digital signature).

Between 2031 and 2035 an organisation may therefore keep ECDSA or ECDH, but keeping it becomes a risk decision of the data owner. IR 8547 explains why the window exists: it "accommodates lower-risk systems and applications with legacy constraints while full migration concludes."

IR 8547 also replaces an older plan: [SP 800-57 Part 1](https://doi.org/10.6028/NIST.SP.800-57pt1r5) had projected that public-key schemes providing 112 bits of security would be disallowed on 1 January 2031. IR 8547 says that NIST "will instead deprecate all quantum-vulnerable digital signature algorithms after 2030 and disallow their use under NIST standards and guidelines after 2035", and its key-establishment table gives the same dates.

Under the general algorithm schedule, 112-bit public-key schemes are therefore deprecated, not disallowed, from 2031. Application-specific guidance can still set earlier dates, as the next paragraphs show. For federal high value assets and high impact systems, continued use "is constrained by the earlier migration deadlines established under EO 14412".

The replacements are listed in the same section. ML-KEM ([FIPS 203](https://csrc.nist.gov/pubs/fips/203/final)) is "the only approved post-quantum key-establishment scheme based on public-key cryptography", and "NIST recommends using ML-KEM-768 as the default parameter set". HQC was selected as an alternative and becomes approved only once its standard is published. The approved post-quantum signatures are ML-DSA of [FIPS 204](https://csrc.nist.gov/pubs/fips/204/final), SLH-DSA of [FIPS 205](https://csrc.nist.gov/pubs/fips/205/final), and the stateful LMS/HSS and XMSS/XMSS^MT schemes of [SP 800-208](https://doi.org/10.6028/NIST.SP.800-208). The [ML-KEM]({{site.url_complet}}/2026/06/29/ml-kem-fips-203-post-quantum-key-encapsulation/) and [ML-DSA]({{site.url_complet}}/2026/06/29/ml-dsa-fips-204-post-quantum-signatures/) articles on this site cover the constructions.

One clause can bring dates forward from the general disallowance after 2035: application-specific guidance "may require or recommend migration to quantum-resistant key-establishment schemes before the classical schemes are generally disallowed". TLS is named as the first such application ("an early priority"), and IR 8547 says the guidance on post-quantum key establishment in TLS "will be reflected in the next revision of SP 800-52".

On 19 November 2026 NIST announced that it [will revise SP 800-52r2](https://csrc.nist.gov/News/2026/nist-will-revise-tls-guidelines), its TLS guideline. NIST plans that the revision will make TLS 1.2 optional for servers, which "may" rather than "should" support it, and will not generally allow TLS 1.0 and 1.1. The revision is also expected to "Add support for post-quantum algorithms" and to "Raise the minimum bits of security to 128", which would end 112-bit schemes in federal TLS once published. No draft and no date have been published yet.

How binding is it? IR 8547 is a NIST report that states a plan. It says that "NIST will revise SP 800-131A with more detailed guidelines and schedules", and SP 800-131A describes the transitions for federal agencies' use of cryptography on controlled unclassified information. For a private company, the schedule matters through anything that refers to NIST approval, such as FIPS 140 module validation.

### EO 14412 and OMB M-26-15: federal systems move first

IR 8547 also records the federal directives, and this article quotes them through it:

- **National Security Memorandum 10** (4 May 2022) "established 2035 as the target for completing the federal migration". IR 8547: "That overall goal remains in place."
- **Executive Order 14412**, *Securing the Nation Against Advanced Cryptographic Attacks* (22 June 2026), "established the policy framework to accelerate the protection of federal systems against quantum threats".
- **OMB Memorandum M-26-15**, *Execution of the Migration to Post-Quantum Cryptography* (24 June 2026), turns it into deadlines.

The memo's deadlines, as IR 8547 states them:

- agencies execute "a risk-prioritized migration with the objective of mitigating as much quantum risk as feasible by December 31, 2030";
- high value assets (HVA) and high impact systems, the latter being systems with at least one [FIPS 199](https://doi.org/10.6028/NIST.FIPS.199) security objective rated "high", "must adopt post-quantum cryptography for key establishment by December 31, 2030, and for digital signatures by December 31, 2031";
- agencies "must give the same priority to other systems with highly sensitive data or that are likely to be particularly vulnerable to attack by a cryptanalytically relevant quantum computer", including "systems that protect data expected to remain mission-sensitive in 2030";
- agencies must "support TLS version 1.3 no later than January 2, 2030" as required by M-26-15 and by Executive Order 14306, *Sustaining Select Efforts to Strengthen the Nation's Cybersecurity*, of 6 June 2025;
- systems that cannot support post-quantum cryptography "should be identified and prioritized for replacement or decommissioning".

IR 8547 is explicit that its own window does not relax these: "this window does not alter the earlier deadlines that apply to high value assets, high impact systems, and other high-sensitivity federal systems". A federal high-impact system therefore has to finish post-quantum key establishment before NIST's deprecation period even begins. These are the only dated obligations in the article whose addressees are stated, and they bind US federal agencies, not private companies.

### National Security Systems: CNSA 2.0

For national-security systems the algorithms are not NIST's defaults. The appendix of the NSA advisory *Immediate Actions to Push Toward Post-Quantum*, described in the next subsection, restates CNSA 2.0 from CNSS Policy 15 of March 2025:

| Function | CNSA 2.0 algorithm and parameters |
|---|---|
| Key establishment | ML-KEM-1024 "for all classification levels" |
| Signatures, including firmware and software | ML-DSA-87 "for all classification levels" |
| Firmware and software signing only | LMS and XMSS, all parameters; "LMS SHA-256/192 is recommended" |
| Symmetric encryption | AES with 256-bit keys |
| Hashing | SHA-384 or SHA-512; SHA3-384/512 only for internal hardware functions |

The interim suite is CNSA 1.0 (CNSS Policy 15, October 2016): ECDH and ECDSA on P-384 only, RSA and Diffie-Hellman with a modulus of at least 3072 bits, SHA-384 and AES-256. The advisory proposes it for systems that cannot move yet ("An interim solution may be to update to use CNSA 1.0 algorithms").

Two differences with NIST matter to an engineer. CNSA 2.0 uses the category 5 parameter sets of ML-KEM and ML-DSA (ML-KEM-1024, ML-DSA-87), where NIST's default is ML-KEM-768. And it singles out hash-based signatures for firmware, which matches the NSA press release's warning that firmware signatures and hardware roots of trust "may be difficult to update throughout a device's operational lifetime".

What an NSS owner needs most is not covered here: the CNSA 2.0 transition dates per system category, and therefore how long CNSA 1.0 remains acceptable as an interim. They are in the NSA's *CNSA 2.0 and Quantum Computing FAQ* of October 2026, which the advisory cites but which was not available for this article (see Gaps).

### The December 2026 acceleration

Two events in the same week concern different things. The first concerns the lattice problems behind the post-quantum standards and changed nothing. The second concerns, in the joint statement's words, "some cryptography currently in use", without saying which, and it is the reason for the acceleration. None of the publications behind this article links the two.

- **30 November: papers on lattice problems.** Anthropic published four papers on cryptographic results found with frontier AI, including, in the UK NCSC's words, "a theoretical advance in the analysis of one of the mathematical problems underpinning standardised post-quantum cryptography". The NCSC answered the next day that this "does not represent a threat to the standardised and deployed lattice-based post-quantum cryptography algorithms ML-KEM and ML-DSA" and that "Our advice to organisations remains unchanged."
- **2 December: cryptography currently in use.** The [joint statement of the Office of the National Cyber Director (ONCD), the NSA and CISA](https://www.cisa.gov/news-events/news/joint-statement-recent-advances-cryptographic-and-cybersecurity-capabilities) says that "American SI companies have disclosed discoveries that impact the security of some cryptography currently in use". The statement itself expands SI as "Super Intelligence" and speaks of "SI models"; it names neither the companies nor the cryptography. Its assessment is that these advances "do not present an immediate and widespread threat to that cryptography", and it asks industry and government to "expeditiously upgrade". Since EO 14412, it adds, "the Administration has further accelerated this effort".

The [NSA press release](https://www.nsa.gov/Press-Room/Press-Releases-Statements/Press-Release-View/Article/4662430/nsa-advises-immediate-transition-to-post-quantum-cryptography-to-protect-nation/) of the same day advises NSS owners, operators and vendors "to immediately accelerate the transition to post-quantum cryptography", and states that "NSS owners and operators must prioritize implementation of Commercial National Security Algorithm Suite 2.0 (CNSA 2.0)". It asks to specify CNSA 2.0 "in acquisitions" and to prioritise quantum-resistant firmware signatures and hardware roots of trust.

The [NSA Cybersecurity Advisory *Immediate Actions to Push Toward Post-Quantum*](https://media.defense.gov/2026/Dec/01/2004039413/-1/-1/0/CSA_Immediate_Actions_Push_Toward_PQC.PDF), PP-26-4956, version 1.0 of December 2026, lists six actions, "ordered to emphasize quick wins with the broadest reach first" and "in line with Executive Order 14412":

1. **Inventory** every use of cryptography: TLS, IPsec, SSH, PKI and certificates, code signing, Wi-Fi and identity credentials. Record the algorithms "not approved in CNSA 2.0 or CNSA 1.0 (e.g., DSA, elliptic curves other than P-384 or P-521 for ECDH or ECDSA, EdDSA, deprecated Diffie-Hellman groups, pairing-based cryptography)".
2. **Move TLS services to TLS 1.3**, enabling post-quantum settings where available; "If needing a hybrid key exchange, configure according to IETF [RFC 10024](https://datatracker.ietf.org/doc/rfc10024/) specifications", and remove "all weaker elliptic-curve and deprecated DH options".
3. **Stand up post-quantum certificate authorities and roots of trust**: "Verify the use of RSA 3K or P-384 as the base size for roots", with a footnote that "2K may be required for legacy support in certain instances". The advisory does not explain why classical sizes appear in an action on post-quantum roots; the most direct reading is a minimum for the classical roots that stay in service during the transition, but that is an interpretation.
4. **Replace or reconfigure certificates, PKI and code signing**, re-signing software and firmware and removing old trust anchors.
5. **Update software and firmware**, then "configure the product to exclusively use the approved cryptography profile. Do not leave non-PQC defaults in place."
6. **Triage what cannot be upgraded**: a mitigation plan, isolation, and "live traffic detection tuned to identify weak, legacy cryptography still in use".

None of these documents adds a date, and none names the affected cryptography. The list in action 1 is the only hint, and it is a list of what CNSA does not approve, not a statement of what was broken.

## United Kingdom

The NCSC's [*Timelines for migration to post-quantum cryptography*](https://www.ncsc.gov.uk/guidance/pqc-migration-timelines) (20 March 2025, version 1.0) is the most often quoted national timetable. It describes itself as "indicative timelines that UK industry, government and regulators can follow" and is aimed at "technical decision-makers and risk owners of large organisations, operators of critical national infrastructure systems including industrial control systems, and companies that have bespoke IT". Its table reads:

| Date | NCSC activities |
|---|---|
| 2028 | "Complete the discovery and assessment phase." Create an initial migration plan identifying the highest-priority activities, supplier and infrastructure dependencies, the investment needed, and any "requirement to migrate any long-lived hardware roots of trust". "Communicate your needs to your suppliers." |
| 2031 | "Complete your highest priority migration activities to protect your most critical assets." "Ready your infrastructure to support a PQC future." Refine the plan "so that you have a clear route to full migration by 2035". |
| 2035 | "Complete your migration to PQC, taking the opportunity to build more robust general cyber resilience into your systems." |

The dates come from an estimate of duration rather than from a threat date: the NCSC "believes that 10 years is a sufficient period" for standards, products and uptake, and expects large organisations to need "2-3 years" for discovery and planning, then "2-3 years" for early migration. Small businesses on commodity IT are told migration "should happen seamlessly, as services are updated by their vendors", while custom software "should follow the same timetable as for larger organisations". A tail is acknowledged: "a small set of more rarely used technologies for which migration by 2035 may be more difficult".

Three later NCSC texts sharpen it without changing the dates:

- **TLS guidance, 15 October 2026.** [The NCSC's TLS update](https://www.ncsc.gov.uk/blogs/post-quantum-updates-to-our-tls-guidance) follows RFC 10024 and states: "We recommend both hybrid post-quantum/traditional and pure post-quantum cipher choices." The configurations are "suitable for general use, and for protecting government OFFICIAL information". For many organisations, the confidentiality of data in transit falls into the NCSC's "high priority" category, to be done by 2031. The move requires TLS 1.3, since "TLS 1.3 is the only version that supports PQC; earlier versions will not be upgraded", and because standardised configurations and implementations exist, "you should be aiming to make this move now".
- **Statement of 2 December 2026.** After the NSA advisory, the NCSC's chief executive [restated](https://www.ncsc.gov.uk/news/ncsc-advises-urgent-action-on-migration-to-post-quantum-cryptography) that organisations "with high value data, running critical systems, or with complex technical dependencies" should focus on "completing the highest priority actions by 1st January 2031". For most other users, "a measured approach to PQC migration" remains the advice.
- **Crypto-agility blog, 3 December 2026.** [It](https://www.ncsc.gov.uk/blogs/cryptographic-agility-part-of-your-pqc-migration) defines agility as "the ability to adopt new cryptographic algorithms, and to stop using weaker or deprecated ones, without disrupting operations", calls it "a spectrum rather than a binary property", and notes that "For most systems, PQC migration will involve at least two steps".

The 2 December statement is also the only place that gives a day for any NCSC milestone: 2031 means 1 January 2031. No NCSC text says whether "by 2028" and "by 2035" mean the start or the end of those years. None of these texts is a regulation. UK regulators may adopt the dates, which the guidance invites, but none of the publications behind this article reports such an adoption.

## Switzerland

Switzerland has three issuers with different reach: the financial supervisor, the federal cyber-security office and the federal government's own PKI.

### FINMA Guidance 05/2026

[FINMA Guidance 05/2026 *Quantum computing*](https://www.finma.ch/en/~/media/finma/dokumente/dokumentencenter/myfinma/4dokumentation/finma-aufsichtsmitteilungen/20260709-finma-aufsichtsmitteilung-05-2026.pdf?sc_lang=en&hash=0C6FDB12F5427E073560E67D88CCEB96) (9 July 2026) addresses the supervised institutions concerned. It starts from a survey of 60 authorised banks, insurance companies, managers of collective assets and financial market infrastructures between November 2025 and January 2026: 72% had "not yet planned or implemented any measures", and "Only 8% of respondents have a specific roadmap", usually foreseeing "four to five years until critical data and processes are expected to be quantum-safe". FINMA does not say how the 60 were chosen, so these shares describe the respondents rather than the whole Swiss financial sector; 8% of 60 is about five institutions.

The guidance has one date: "FINMA recommends that a PQC roadmap be drawn up by mid-2027 at the latest." The rest, in sections 3.1 to 3.5 of the guidance, describes what the roadmap rests on:

- **Strategy (3.1).** A strategy "adopted by the board of directors", with "target dates for the complete migration, as well as for the migration of critical business processes".
- **Inventory (3.2).** All business processes analysed for "the encryption, signature and authentication technologies used", including "distributed ledger technology", whether "operated in-house, outsourced or procured as a service". The resulting inventory should be "continuously updated".
- **Critical data (3.3).** Data that must stay protected in the long term "should be given priority". Citing other organisations, FINMA notes that "a hybrid solution over pure PQC algorithms in the short to medium term" is recommended, while warning that it "leads to increased complexity, which entails implementation risks".
- **Crypto-agility (3.4).** "recommended as a requirement for ICT systems and applications to be procured or developed".
- **Service providers (3.5).** Crypto-agility should be "a prerequisite for all new outsourcing arrangements in the software and data sectors", and added to existing ones "at the earliest opportunity".

FINMA guidance is supervisory practice, not law. The document grounds itself in the "technology-neutral, principles-based regulatory requirements for effective governance and risk management", says that "FINMA expects supervised institutions to address these risks in a timely manner", and announces that it "will give greater prominence to this topic in its ongoing supervisory activities". The mid-2027 date is a recommendation, but a supervised institution without a roadmap by then can expect the question in supervision. The [blockchain article]({{site.url_complet}}/2026/10/29/post-quantum-cryptography-blockchains/) covers what the inclusion of DLT means for a custodian.

### The federal cyber-security office: plan in the medium term

The Swiss federal cyber-security office publishes its documents on bacs.admin.ch, hence the short name BACS, under the heading "National Cyber Security Centre NCSC". In this article "NCSC" alone always means the UK centre. The Swiss office gives advice without dates.

Its [assessment of 15 November 2024](https://www.bacs.admin.ch/dam/en/sd-web/J0q1c57a5MyR/einschaetzung_bacs_pqc-en.pdf) finds "no consensus among experts as to whether and when" a large enough quantum computer will exist and finds it "advisable to consider migrating" from existing algorithms to post-quantum variants "in the medium term", with hybrid operation described as "ideal for migration".

Its [technology brief of 8 December 2025](https://www.bacs.admin.ch/dam/en/sd-web/hVD1MMR21Uab/technologiebetrachtung-qcpqc-en.pdf) does not consider a CRQC "an immediate concern" but says HNDL "argues strongly in favour of implementing PQC", warns that "short-term or hasty solutions" would "likely weaken overall security", and calls an SBOM or CBOM "a sensible first step".

### Swiss Government PKI

The Swiss Government PKI, run by the Federal Office of Information Technology (FOITT/BIT), published two German documents that carry no date in their text and were online by February 2026. The [*Empfohlene Algorithmen – Abkündigung RSA*](https://www.bit.admin.ch/dam/en/sd-web/AxB62cQzpkmh/empfohlene-algorithmen-abk%C3%BCndigung-rsa-de.pdf) sheet is the only Swiss text with a full calendar. It states (translated here) that "RSA is not banned immediately, but should no longer be used from 2030" and that "by 2035 all systems must be switched to quantum-safe algorithms".

The sheet presents these dates as a recommendation that restates the US schedule. Its title means "recommended algorithms". The two sentences sit in its background section, next to "NIST und ETSI empfiehlt daher" (NIST and ETSI therefore recommend). Its comparison table puts the same dates in the NIST column, citing cisa.gov: "2030 empfohlenes Ende, 2035 endgültig verboten" (2030 recommended end, 2035 finally banned).

Its phases, which overlap in 2026 as the source gives them, are:

- **2024–2026, preparation**: inventory of RSA-based systems, assessment of long-term confidentiality, pilots with post-quantum algorithms, training.
- **2026–2029, partial migration**: critical systems (TLS, VPN, e-mail), hybrid algorithms, PKI update.
- **2030–2034, full switch**: no new RSA applications, migration of all remaining systems.
- **From 2035, end of RSA**: RSA deactivated, only quantum-safe algorithms.

The [companion slides](https://www.bit.admin.ch/dam/en/sd-web/rMtZYMHddSKl/post-quantum-cryptography-de.pdf) favour hybrid signatures for the PKI and describe ML-DSA at level 3 as the common PKI choice. Both documents still use the pre-standard names (CRYSTALS-Kyber, CRYSTALS-Dilithium), and the RSA sheet summarises NIST and BSI positions second-hand. Neither document says whom it binds, on what legal basis, or which systems rely on the PKI (see Gaps).

## France

France has a strong technical position and no dated deadline in any of its publications covered here.

ANSSI's position paper [*Avis de l'ANSSI sur la migration vers la cryptographie post-quantique (suivi 2023)*](https://cyber.gouv.fr/publications/avis-de-lanssi-sur-la-migration-vers-la-cryptographie-post-quantique-0), published in French on 21 December 2023, is an addendum to its 2022 position. Its main points are translated below; *hybridation* is ANSSI's word for combining a classical and a post-quantum algorithm.

- **Hybridation is necessary.** ANSSI "still strongly insists on the need for hybridation wherever post-quantum protection is needed, in both the short and the medium term", because post-quantum algorithms "are not yet mature enough to guarantee security on their own". Hybridation is optional for the hash-based XMSS, LMS and SLH-DSA.
- **Where it applies.** Hybrid protection is recommended "in particular for security products intended to protect information over a long period (until after 2030) or that may still be used after 2030 without an update".
- **Parameters.** For ML-KEM and ML-DSA, "the highest possible NIST security level, preferably level 5 (equivalent to AES-256) or level 3 (equivalent to AES-192)". FrodoKEM is accepted as a "conservative" option for high-security uses. For symmetric primitives, at least AES-256 and SHA2-384 strength.
- **Product certification.** The first French security visas, the label ANSSI gives to products it has evaluated, for products with hybrid post-quantum cryptography "should be issued around 2024-2025". They belong to a three-phase roadmap for security visas set out in ANSSI's 2022 position; the start of its second phase, in which the cryptographic evaluation includes mandatory hybridation, was "initialement prévue aux alentours de 2025" (initially planned for around 2025). That is a product-certification schedule, not a migration deadline. None of the publications behind this article says whether those visas were issued (see Gaps).

The [ANSSI technical sheet *Transition post-quantique de TLS 1.3*](https://messervices.cyber.gouv.fr/documents-guides/transition_post_quantique_tls_1_3.pdf), ANSSI-FT-115, version 1.0 of 2 February 2026, applies that position to [TLS 1.3](https://datatracker.ietf.org/doc/html/rfc8446); it is in French and the quotations below are translated. Hybridation is "the solution preferred by ANSSI" for both key exchange and signature authentication, and confidentiality comes first "notably because of store-now decrypt-later attacks".

A pre-shared key "can be a temporary measure", but "Hybridation and the use of post-quantum mechanisms ... will have to be implemented eventually". The sheet notes that "there are no standards for hybrid authentication" yet, and it reminds the reader that its recommendations "are not normative" unless a regulation says otherwise.

On 3 September 2026, ANSSI, which led the G7 Cybersecurity Working Group under France's presidency, [announced a G7 call to action](https://cyber.gouv.fr/en/news/post-quantum-cryptography-transition-anssi-and-its-g7-partners-rally-public-and-private-sectors-with-urgent-call-to-action/) for public and private decision-makers: "Organizations – whether public or private – must act now to prepare for this shift." It follows the 2025 statement negotiated under Canada's G7 presidency, the "G7 Cybersecurity Working Group Statement on Preparing for a Post-Quantum Cryptography Migration", which is a different document. The 2026 call itself is published separately from the announcement and was not available for this article.

## China

None of the Chinese publications covered here sets a migration deadline. It is running its own algorithm competition. The Institute of Commercial Cryptography Standards, ICCS, presented its [Next-generation Commercial Cryptographic Algorithms Program](https://datatracker.ietf.org/meeting/125/materials/slides-125-saag-introduction-to-the-next-generation-commercial-cryptographic-algorithms-program-01), NGCC, at IETF 125 in March 2026. It was launched on 5 February 2025, the call for public-key and hash algorithms opened on 9 October 2025, and submissions closed on 30 June 2026. "Commercial cryptography" is defined by Chinese law as cryptography for information "that does not involve anything of State secrets".

According to [Saarinen (IACR ePrint 2026/2266)](https://eprint.iacr.org/2026/2266.pdf), ICCS published 119 first-round candidates on 20 September 2026: 34 signature schemes, 41 KEMs, 9 key-exchange protocols and 35 hash functions. In the first seven days, by the paper's own count over the sources it harvested, 191 active findings were published against 89 of them, and the paper rates 78 of these findings Critical.

ICCS says NGCC is meant to produce an interoperable algorithm suite and its standards. The slides list the existing commercial algorithms (SM2, SM3, SM4, SM9, ZUC) but do not say whether the new suite will sit next to them or replace them. For an organisation operating in China, the consequence is an inference rather than a stated rule: its algorithm set may come to differ from the NIST one, which is one more reason to plan for crypto-agility. With candidates still being broken in the first round, the set is far from fixed, so a Chinese migration date is unlikely before the selection ends (also an inference).

## The European Union and other jurisdictions

No EU deadline appears in the publications behind this article. The EU appears only indirectly:

- the European Commission and ENISA took part "as guest participants" in the ANSSI-led G7 working group that issued the September 2026 call;
- FINMA's guidance cites a 2025 joint statement of "partners from 21 European states", *Securing Tomorrow, Today: Transitioning to Post-Quantum Cryptography*, published on the website of the German BSI, as one source for its hybrid recommendation;
- the Swiss Government PKI sheet reports, second-hand, a BSI aim to move the most sensitive applications to post-quantum cryptography by 2030.

Australia appears as co-author, with CISA and the NSA, of a vendor questionnaire, *Post-quantum questions to ask your vendors* (2026), cited in the NSA advisory. Canada led the G7 statement of 2025 on preparing for the migration. None of these texts was available for this article, so none of their dates is stated here (see Gaps).

## Industry roadmaps

Vendors set their own dates, which bind no one else but tell a customer when a supplier will be ready:

- **[Google](https://blog.google/innovation-and-ai/technology/safety-security/cryptography-migration-timeline/)** set "a timeline for post-quantum cryptography migration to 2029" in March 2026.
- **[Cloudflare](https://blog.cloudflare.com/project-quantum-leap/)** moved its target from 2029 to 2027 on 3 December 2026, citing the ONCD, NSA and CISA joint statement: internal components by the end of 2026, post-quantum certificates in the first quarter of 2027, post-quantum authentication for JWT, TLS and SSH in the second quarter, and all products in 2027. It "will mandate that critical vendors use post-quantum cryptography".
- **Eight companies**, Amazon, Anthropic, Apple, Cloudflare, Google, Microsoft, OpenAI and Oracle, [published a joint statement](https://www.anthropic.com/news/joint-statement-post-quantum-cryptography) on 2 December 2026 supporting the US guidance that urges organisations to move to the NIST post-quantum standards "and to accelerate the migration as soon as possible".

## Milestones side by side

The chart below places every dated milestone on one axis, with each issuer's binding force in its section name; colour carries no meaning. A deadline given only as a year ("by 2028") is drawn as a bar across that year, because the issuers do not say whether they mean its start or its end. "After 2030" starts on 1 January 2031, and "mid-2027" is drawn on 1 July 2027.

```mermaid
gantt
    title Dated post-quantum milestones by issuer
    dateFormat YYYY-MM-DD
    axisFormat %Y
    section NIST standards
    Classical public key deprecated after 2030 :n1, 2031-01-01, 2036-01-01
    Disallowed after 2035 :milestone, n2, 2036-01-01, 0d
    section US federal obligation
    TLS 1.3 support by 2 Jan 2030 :milestone, u1, 2030-01-02, 0d
    HVA and high impact PQ key establishment by 31 Dec 2030 :milestone, u2, 2030-12-31, 0d
    HVA and high impact PQ signatures by 31 Dec 2031 :milestone, u3, 2031-12-31, 0d
    NSM-10 federal target 2035 :u4, 2035-01-01, 2036-01-01
    section UK NCSC advice
    Discovery and initial plan by 2028 :k1, 2028-01-01, 2029-01-01
    Highest priority done by 1 Jan 2031 :milestone, k2, 2031-01-01, 0d
    All systems migrated by 2035 :k3, 2035-01-01, 2036-01-01
    section Swiss supervision and PKI recommendations
    FINMA roadmap by mid-2027 :milestone, c1, 2027-07-01, 0d
    Gov PKI preparation 2024 to 2026 :c2, 2024-01-01, 2027-01-01
    Gov PKI critical systems 2026 to 2029 :c3, 2026-01-01, 2030-01-01
    Gov PKI full switch 2030 to 2034 :c4, 2030-01-01, 2035-01-01
    Gov PKI RSA off from 2035 :milestone, c5, 2035-01-01, 0d
```

The dates converge on two years. In 2030–2031 the first firm milestones fall: the US federal high-priority deadlines, the NCSC's high-priority work, the start of NIST's deprecation and the Swiss PKI's recommended switch. 2035 is the end date for everyone who gives one (for NIST, after 2035). France and China give no date; Switzerland's financial supervisor gives a planning date only.

The dates alone do not say who must comply. The table below adds the binding force of each document and the verb it uses:

| Issuer and document | Who it binds | Strongest wording |
|---|---|---|
| NIST, IR 8547 (Oct 2026) | NIST's standards; federal use through SP 800-131A; others through references to NIST | "will deprecate … after 2030 and disallow … after 2035" |
| OMB M-26-15 under EO 14412 (Jun 2026), via IR 8547 | US federal agencies | high value assets, high impact systems and other high-sensitivity systems "must adopt" PQ key establishment by 31 Dec 2030 and signatures by 31 Dec 2031 |
| CNSS Policy 15 / NSA (Mar 2025; Dec 2026) | US National Security Systems | "NSS owners and operators must prioritize implementation of" CNSA 2.0 (transition dates not covered, see Gaps) |
| ONCD, NSA, CISA joint statement (2 Dec 2026) | No one directly; addressed to industry and government | "expeditiously upgrade" |
| UK NCSC (Mar 2025; Dec 2026) | No one; advice and "indicative timelines" | "Complete your migration to PQC" by 2035 |
| FINMA Guidance 05/2026 (Jul 2026) | Supervisory recommendation for Swiss supervised institutions | "recommends that a PQC roadmap be drawn up by mid-2027 at the latest" |
| BACS (Nov 2024; Dec 2025) | No one; advice | "in the medium term" |
| Swiss Government PKI (online by Feb 2026) | Not stated; a recommendation sheet restating the US schedule | "by 2035 all systems must be switched to quantum-safe algorithms" (translated) |
| ANSSI (Dec 2023; Feb 2026) | No one unless a regulation refers to it; product certification | hybridation "wherever post-quantum protection is needed" (translated) |
| China ICCS, NGCC (Mar 2026) | No migration rule; algorithm selection | none |
| Cloudflare, Google (2026) | Their own products and suppliers | "fully post-quantum in 2027"; "2029" |

The annex timeline lists the publications that set, restate or accelerate these dates.

## From deadlines to a roadmap

The companion article, [From Post-Quantum Deadlines to a Migration Roadmap - Inventory, Hybrids, Parameter Sets and Suppliers]({{site.url_complet}}/2026/12/04/post-quantum-migration-roadmap-inventory-hybrids-suppliers/), turns these deadlines into a plan. It shows that the earliest applicable date governs each system, and works through the case of a Swiss bank with UK operations and a US federal client.

It merges the issuers' inventory scopes into one list and orders the work: strategy and inventory, classification, key establishment first in most sources, and signatures in parallel. It compares the hybrid and pure positions: a hybrid TLS 1.3 key exchange is accepted by every issuer that addresses hybrid TLS, provided its parameters meet the strictest regime that applies, and only the NSA and the NCSC cite RFC 10024 by number. It also maps parameter sets to regimes, with ML-KEM-1024 and ML-DSA-87 meeting the strictest rules. Its annex holds a requirements checklist giving the source and binding force of each row.

## Conclusion

The issuers agree on the target algorithms and on the order of work, and they differ on dates and binding force:

- **United States.** NIST deprecates quantum-vulnerable public-key algorithms after 2030 and disallows them after 2035. OMB M-26-15 makes federal high value assets, high impact systems and other high-sensitivity systems adopt post-quantum key establishment by 31 December 2030 and signatures by 31 December 2031. CNSA 2.0 fixes ML-KEM-1024 and ML-DSA-87 for national-security systems. The statements of 2 December 2026 accelerate the work without adding dates.
- **United Kingdom.** The NCSC's advice sets discovery and a plan by 2028, the highest-priority migration by 1 January 2031, and all systems by 2035, with hybrid and pure post-quantum TLS both recommended.
- **Switzerland.** FINMA recommends that supervised institutions draw up a post-quantum roadmap by mid-2027, based on a strategy adopted by the board. The federal PKI's recommendation sheet says RSA should no longer be used from 2030 and all systems should be switched by 2035, restating the US schedule. The Swiss federal cyber-security office advises a careful, medium-term migration.
- **France.** ANSSI considers hybridation necessary for post-quantum cryptography other than hash-based signatures, prefers level 5 parameters, and sets no date.
- **China.** ICCS is selecting its own algorithms through NGCC and publishes no migration deadline.
- **For an organisation.** The earliest applicable date governs each system. [The companion article]({{site.url_complet}}/2026/12/04/post-quantum-migration-roadmap-inventory-hybrids-suppliers/) turns these dates into an inventory, an order of work, a choice between hybrid and pure cryptography, parameter sets and supplier requirements.

The diagram summarises the issuers by binding force, from the only dated obligation down to the issuers with no date, and how their dates combine for one system. A dashed arrow marks an acceleration that adds no date.

```mermaid
flowchart TD
    D["2 December 2026 statements: accelerate, no new dates"]
    O["Obligation, OMB M-26-15: US federal HVA and high impact systems, PQ key establishment by 31 Dec 2030, signatures by 31 Dec 2031"]
    C["Requirement for National Security Systems, CNSA 2.0: ML-KEM-1024 and ML-DSA-87"]
    N["Schedule for NIST standards, IR 8547: deprecated after 2030, disallowed after 2035"]
    F["Supervisory recommendation, FINMA: roadmap by mid-2027"]
    P["Recommendation sheet, Swiss Government PKI: no RSA from 2030, all switched by 2035"]
    K["Advice, UK NCSC: 2028, 1 January 2031, 2035"]
    Z["No date: ANSSI hybridation, BACS medium term, China NGCC"]
    E["The earliest applicable date governs each system"]
    R["Companion roadmap: inventory, order of work, hybrid or pure, parameter sets, suppliers"]
    D -.->|"accelerates"| O
    D -.->|"accelerates"| C
    O --> E
    C --> E
    N --> E
    F --> E
    P --> E
    K --> E
    Z --> E
    E --> R
```

![Mindmap of post-quantum migration deadlines covering the United States (NIST IR 8547, OMB M-26-15, CNSA 2.0, the December 2026 statements), the UK NCSC milestones, Swiss FINMA, federal cyber-security office and government PKI recommendations, France's ANSSI hybrid position, China's NGCC, and the resulting inventory and roadmap steps]({{site.url_complet}}/assets/article/cryptographie/post-quantum/2026-12-04-post-quantum-migration-deadlines-by-country-mindmap.png)

## Annex

### Key Terms

The table defines the policy and algorithm terms the article uses, from the threat model to the names of the issuers' programmes.

| Term | Definition |
|------|------------|
| **CRQC** | Cryptanalytically relevant quantum computer: a quantum computer large and reliable enough to run Shor's algorithm against deployed RSA or elliptic-curve keys. No issuer reports one as of December 2026. |
| **Harvest now, decrypt later (HNDL)** | Recording encrypted data today to decrypt it once a CRQC exists; the reason key establishment is migrated first. |
| **Mosca's inequality** | X + Y > Z: if the secrecy lifetime X plus the migration time Y exceeds the time Z to a CRQC, the migration started too late. |
| **Deprecated** | NIST state in which an algorithm may still be used, but the data owner must examine the risk and decide whether to continue. |
| **Disallowed** | NIST state in which an algorithm is no longer allowed for the stated purpose. |
| **Legacy use** | NIST state in which an algorithm may only process already protected data, such as decrypting old ciphertext or verifying an old signature. |
| **Hybrid key establishment** | A key exchange that combines a classical and a post-quantum scheme so the derived key stays secure if either component is secure. |
| **ML-KEM** | The module-lattice key-encapsulation mechanism of FIPS 203, with parameter sets 512, 768 and 1024. |
| **ML-DSA** | The module-lattice signature scheme of FIPS 204, with parameter sets 44, 65 and 87. |
| **SLH-DSA, LMS, XMSS** | Hash-based signature schemes: SLH-DSA is stateless (FIPS 205); LMS and XMSS are stateful (SP 800-208) and suited to firmware signing. |
| **NIST security category** | A post-quantum strength level defined by a symmetric reference: category 1, 3 and 5 match AES-128, AES-192 and AES-256 key search. |
| **National Security Systems (NSS)** | A US category of systems whose algorithms are set by CNSS policy rather than by NIST defaults. |
| **CNSA 2.0** | The NSA's post-quantum suite for NSS, announced in 2022 and set in CNSS Policy 15 in March 2025: ML-KEM-1024, ML-DSA-87, LMS/XMSS, AES-256, SHA-384/512. |
| **CNSA 1.0** | The classical suite of 2016: P-384, RSA and DH of at least 3072 bits; the NSA's interim for systems that cannot move yet. |
| **High value asset (HVA), high impact system** | US federal systems that OMB M-26-15 moves onto the 2030–2031 schedule; a high impact system has at least one FIPS 199 security objective rated "high". |
| **ONCD** | The Office of the National Cyber Director, co-author with the NSA and CISA of the joint statement of 2 December 2026. |
| **SI** | "Super Intelligence", the joint statement's own term for frontier AI models and the companies that build them. |
| **Crypto-agility** | The ability to replace cryptographic algorithms without disrupting operations or redesigning the system. |
| **CBOM** | Cryptography bill of materials: a machine-readable record of the cryptographic components, methods and algorithms a system uses. |
| **NGCC** | China's Next-generation Commercial Cryptographic Algorithms Program, run by ICCS to select public-key, hash and block-cipher algorithms. |

### Timeline

Events up to 4 December 2026. The table lists the publications that set, restate or accelerate deadlines; other publications are dated where the body cites them.

| Date | Event | Why it matters here | Source |
|------|-------|---------------------|--------|
| 4 May 2022 | National Security Memorandum 10 sets 2035 as the target for the federal migration. | The 2035 end date that NIST, the NCSC and the Swiss PKI share. | [NIST IR 8547, section 4](https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf) |
| 21 December 2023 | ANSSI publishes its follow-up position insisting on hybridation. | France's position on hybrids and parameter levels. | [ANSSI](https://cyber.gouv.fr/publications/avis-de-lanssi-sur-la-migration-vers-la-cryptographie-post-quantique-0) |
| March 2025 | CNSS Policy 15 adopts CNSA 2.0 for National Security Systems. | Fixes ML-KEM-1024 and ML-DSA-87 for NSS. | [NSA advisory, appendix](https://media.defense.gov/2026/Dec/01/2004039413/-1/-1/0/CSA_Immediate_Actions_Push_Toward_PQC.PDF) |
| 20 March 2025 | The UK NCSC publishes its 2028, 2031 and 2035 milestones. | The most detailed national timetable. | [NCSC](https://www.ncsc.gov.uk/guidance/pqc-migration-timelines) |
| 22 June 2026 | Executive Order 14412, *Securing the Nation Against Advanced Cryptographic Attacks*. | Accelerates the federal transition. | [NIST IR 8547, references](https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf) |
| 24 June 2026 | OMB M-26-15 sets the 31 December 2030 and 31 December 2031 federal deadlines. | The only dated obligations in the article. | [NIST IR 8547, section 4](https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf) |
| 9 July 2026 | FINMA Guidance 05/2026 asks for a roadmap by mid-2027. | First supervisory date for Swiss financial institutions. | [FINMA](https://www.finma.ch/en/news/2026/07/20260709-mm-am-05-26/) |
| 3 September 2026 | ANSSI announces the G7 call to action on post-quantum cryptography. | International coordination under France's G7 presidency. | [ANSSI](https://cyber.gouv.fr/en/news/post-quantum-cryptography-transition-anssi-and-its-g7-partners-rally-public-and-private-sectors-with-urgent-call-to-action/) |
| October 2026 | NIST IR 8547 published in final form. | Deprecated after 2030, disallowed after 2035. | [NIST](https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf) |
| 2 December 2026 | ONCD, NSA and CISA joint statement, NSA press release and advisory PP-26-4956. | Acceleration and six immediate actions, without new dates. | [CISA](https://www.cisa.gov/news-events/news/joint-statement-recent-advances-cryptographic-and-cybersecurity-capabilities) |

## Frequently Asked Questions

**Q: What is the difference between "deprecated after 2030" and "disallowed after 2035" in NIST IR 8547?**

From 2031, a quantum-vulnerable algorithm such as ECDSA or ECDH may still be used, but NIST considers it carries "some security risk", and the data owner must examine that risk and decide whether to continue. After 2035 it is "no longer allowed for the stated purpose" under NIST standards and guidelines. IR 8547 also defines legacy use (only processing already protected data) but does not say whether that state applies after 2035.

**Q: Does NIST IR 8547 oblige a private company to migrate by 2035?**

Not by itself. IR 8547 is a NIST report stating NIST's plan, and the detailed schedule will be set in a revision of SP 800-131A, which governs federal use. A private company feels the schedule through anything that refers to NIST approval, such as FIPS 140 validated modules, or through a contract or regulator that adopts it. The dated obligations of OMB M-26-15 bind US federal agencies only.

**Q: Did the statements of 2 December 2026 change any deadline?**

No dated deadline changed. The joint statement and the NSA documents ask to "expeditiously upgrade" and to "immediately accelerate", and the NSA advisory lists six actions in priority order. The NCSC restated its 2031 focus the same day, dating it 1 January 2031. The change visible in the documents is in vendor plans: Cloudflare moved its own target from 2029 to 2027.

**Q: Does NIST IR 8547 relax the earlier plan for 112-bit public-key schemes such as RSA-2048?**

Under the general algorithm schedule, yes. SP 800-57 had projected disallowing public-key schemes that provide 112 bits of security on 1 January 2031. IR 8547 instead deprecates all quantum-vulnerable signature algorithms after 2030 and disallows them after 2035, and its key-establishment table gives the same dates.

That schedule is not the last word. Application-specific guidance may set earlier transitions, the planned SP 800-52 revision is expected to raise the TLS minimum to 128 bits of security, and the SP 800-131A revision will set the detailed schedule. For federal high value assets and high impact systems, the OMB M-26-15 deadlines of 2030 and 2031 constrain continued use. RSA-2048 is commonly rated at 112 bits; this article did not check that rating against SP 800-57 (see Gaps).

Separately, the NSA advisory asks for RSA-3072 or P-384 as the base size for roots, with 2048 bits only for legacy support.

**Q: Who are the "SI companies" of the 2 December 2026 joint statement, and are their discoveries the lattice papers of 30 November?**

The statement expands SI as "Super Intelligence" and refers, without naming them, to the American companies that build such models. Their discoveries concern "some cryptography currently in use", without saying which; reading it as classical cryptography is an inference from the call to move to post-quantum cryptography.

The 30 November papers, by contrast, concern the lattice problems behind ML-KEM and ML-DSA, which the UK NCSC judged no threat. None of the publications behind this article links the two.

**Q: Which issuers give a dated obligation, which a dated recommendation, and which no date at all?**

Dated obligations come only from OMB M-26-15, for US federal agencies. NIST gives a dated schedule for its own standards. FINMA's mid-2027 roadmap is a supervisory recommendation, the Swiss Government PKI's 2030 and 2035 dates appear in a recommendation sheet that restates the US schedule, and the NCSC's 2028, 2031 and 2035 milestones are advice. ANSSI, the Swiss federal cyber-security office and China's ICCS give no migration date.

## Gaps

The documents read leave these points open; each should be checked before the article is relied on for a compliance decision.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| EO 14412, OMB M-26-15 and NSM-10 were not read directly; their content comes through NIST IR 8547's summary. | The federal deadlines and their scope are quoted second-hand. | [OMB M-26-15](https://www.whitehouse.gov/wp-content/uploads/2026/06/M-26-15-Execution-of-the-Migration-to-Post-Quantum-Cryptography.pdf) and [EO 14412](https://www.govinfo.gov/app/details/DCPD-202600417), URLs as cited in IR 8547. |
| The CNSA 2.0 transition dates were not in the documents read when the article was written. Checked on 2026-12-29 in the NSA's FAQ (version 2.2, October 2026, p. 17): under CNSS Policy 15, CNSA 2.0 algorithms are required in all new NSS acquisitions by 1 January 2027; NSS equipment and services that cannot support CNSA 2.0 must be phased out by 31 December 2030 unless an exception is granted; CNSA 2.0 is mandated, for full quantum resistance, by 31 December 2031. NSM-10's 2035 goal stays the outer limit. The FAQ says "specific deadlines are dependent on equipment type" (p. 9) but lists none, and it gives no 2033 date, so Cloudflare's "between 2030 and 2033" is not what version 2.2 states. | NSS now have three dates, all earlier than NIST's 2035 disallowance; the earliest applicable date still governs each system. | NSA, [*CNSA 2.0 and Quantum Computing FAQ*](https://media.defense.gov/2022/Sep/07/2003071836/-1/-1/0/CSI_CNSA_2.0__FAQ_v2.2.PDF), U/OO/6072712-26, version 2.2, October 2026, p. 17, accessed 2026-12-29 (the server refuses automated requests; the URL, as the advisory gives it, keeps a 2022 path and a v2.2 file name); [CNSS Policy 15](https://www.cnss.gov/CNSS/issuances/Policies.cfm), cited by the NSA advisory. Cloudflare's [*State of the post-quantum Internet in 2025*](https://blog.cloudflare.com/pq-2025) is the source of the 2030 to 2033 figure. |
| The section "From deadlines to a roadmap" says a hybrid TLS 1.3 key exchange "is accepted by every issuer that addresses hybrid TLS, provided its parameters meet the strictest regime that applies". Checked on 2026-12-29, this does not hold for CNSA 2.0. The NSA's CNSA 2.0 profile for TLS 1.3, cited by the NSA advisory as its reference [4], requires ML-KEM-1024 (group `0x0202`) and states that "Any algorithm other than ML-KEM-1024 offered by the client MUST NOT be accepted by a CNSA TLS server establishing a CNSA-compliant connection" (section 7.2.1). The FAQ (p. 28) says that "only the hybrid solution identified by NSA would be considered 'CNSA 2.0 compliant'", and the one public-key case it names is IKEv2, not TLS (p. 29). | For National Security Systems no RFC 10024 hybrid group, `SecP384r1MLKEM1024` included, is CNSA 2.0 compliant in TLS 1.3; the advisory's RFC 10024 sentence is configuration advice for whoever needs a hybrid. | A. Becker, M. Jenkins (NSA), [*CNSA Suite 2.0 Profile for TLS 1.3*](https://datatracker.ietf.org/doc/draft-becker-cnsa2-tls-profile/), draft-becker-cnsa2-tls-profile-07, Informational Internet-Draft, 6 December 2026, accessed 2026-12-29; NSA, *CNSA 2.0 and Quantum Computing FAQ*, version 2.2, pp. 28-29. |
| No agency names the cryptography affected by the discoveries that "American SI companies" disclosed in December 2026, nor says whether they relate to the 30 November lattice papers. | Claims that a specific curve or RSA size is broken would be speculation. | Later NSA, CISA and NIST publications. |
| IR 8547 defines legacy use but does not say whether it applies to quantum-vulnerable algorithms after 2035. | Verifying old signatures or decrypting archives after 2035 may or may not be allowed. | The revision of SP 800-131A that IR 8547 announces ([Rev. 3 initial public draft](https://csrc.nist.gov/pubs/sp/800/131/a/r3/ipd), cited by IR 8547). |
| How IR 8547 binds non-federal organisations is inferred (FIPS 140 validation, contracts), not stated in the report. | The article's statement on private companies is an inference. | SP 800-131A revision; sector regulators' rules. |
| The Swiss Government PKI documents do not say whom they bind, on what legal basis, or which systems rely on the PKI, and carry no date in their text ("February 2026" is when they were online). | Whether their 2030 and 2035 dates concern a given organisation, and how firm they are. | FOITT/BIT Swiss Government PKI publications. |
| No NCSC text says whether "by 2028" and "by 2035" mean the start or the end of the year. | The chart draws them as one-year bars. | NCSC [migration timelines](https://www.ncsc.gov.uk/guidance/pqc-migration-timelines). |
| Whether ANSSI issued the security visas for hybrid post-quantum products it expected in 2024–2025 is not reported. | France's practical progress is unknown. | ANSSI's lists of evaluated products. |
| The NSA advisory does not explain why RSA-3072 or P-384 is the base size for post-quantum roots. The FAQ (version 2.2, p. 24) gives the classical rule behind it: since CNSS Policy 15 of 2025 revoked the exemptions for small curves, "compliant devices should be using either Curve P-384, RSA with at least a 3072-bit modulus, or an NSA-approved alternative" (checked on 2026-12-29). | The article's reading, a minimum for classical roots during the transition, matches that rule; why roots in particular are singled out is still not explained. | NSA, [*CNSA 2.0 and Quantum Computing FAQ*](https://media.defense.gov/2022/Sep/07/2003071836/-1/-1/0/CSI_CNSA_2.0__FAQ_v2.2.PDF), version 2.2, October 2026, p. 24, accessed 2026-12-29. |
| ANSSI's 2022 position, to which the 2023 text is an addendum and which sets the three-phase roadmap for security visas, was not read. | France's "no dated deadline" rests partly on an unread base document. | ANSSI's 2022 position on the migration to post-quantum cryptography. |
| The four papers of 30 November 2026 are known only through the NCSC's statement. | Their scope is described second-hand. | The papers themselves. |
| That RSA-2048 provides 112 bits of security is general knowledge, not checked against SP 800-57 for this article. | The RSA-2048 FAQ depends on it. | [SP 800-57 Part 1](https://doi.org/10.6028/NIST.SP.800-57pt1r5), comparable-strength table. |
| The G7 call-to-action document of September 2026 was not read; only ANSSI's announcement was. | Any date or commitment in the call itself is missing. | [*Preparing for the post-quantum era: a call to action*](https://cyber.gouv.fr/en/publications/jointly-led-international-publications/preparing-for-the-post-quantum-era-a-call-to-action/), link from the ANSSI announcement. |
| The ANSSI position read dates from December 2023, before NIST IR 8547 final and the December 2026 events. | France's current position may have moved. | ANSSI's publications page; any newer *avis* on post-quantum migration. |
| No EU, German, Canadian, Australian or Japanese primary document was read. | The EU and other jurisdictions have no dates in this article. | The 21-state joint statement cited by FINMA ([BSI PDF](https://www.bsi.bund.de/SharedDocs/Downloads/EN/BSI/Crypto/PQC-joint-statement-2025.pdf?__blob=publicationFile&v=3)); BSI TR-02102; the ASD/CISA/NSA [vendor questions guide](https://www.cyber.gov.au/publication/post-quantum-questions-to-ask-your-vendors). |
| The NCSC TLS profiles themselves were not read, only the blog announcing them. | Exact recommended groups and parameter sets for UK TLS are not given here. | The NCSC TLS guidance linked from the [October 2026 blog](https://www.ncsc.gov.uk/blogs/post-quantum-updates-to-our-tls-guidance). |
| The Swiss PKI's RSA sheet summarises NIST and BSI positions second-hand, and both PKI documents use pre-standard algorithm names. | Their BSI figures are not a primary source. | NIST IR 8547 for NIST; BSI TR-02102 for Germany. |
| China's NGCC timeline after the first round is not published in the documents read. | When Chinese commercial algorithms will be fixed, and any migration rule, is unknown. | [ICCS](https://www.niccs.org.cn) announcements. |

## References

### United States

- NIST, [IR 8547 *Transition to Post-Quantum Cryptography Standards*](https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf), final, October 2026
- NIST CSRC, [*NIST to Revise SP 800-52 Rev. 2*](https://csrc.nist.gov/News/2026/nist-will-revise-tls-guidelines), 19 November 2026
- ONCD, NSA and CISA, [*Joint Statement on Recent Advances in Cryptographic and Cybersecurity Capabilities*](https://www.cisa.gov/news-events/news/joint-statement-recent-advances-cryptographic-and-cybersecurity-capabilities), 2 December 2026
- NSA, [*NSA Advises Immediate Transition to Post-Quantum Cryptography to Protect National Security Systems*](https://www.nsa.gov/Press-Room/Press-Releases-Statements/Press-Release-View/Article/4662430/nsa-advises-immediate-transition-to-post-quantum-cryptography-to-protect-nation/), press release, 2 December 2026
- NSA, [Cybersecurity Advisory *Immediate Actions to Push Toward Post-Quantum*](https://media.defense.gov/2026/Dec/01/2004039413/-1/-1/0/CSA_Immediate_Actions_Push_Toward_PQC.PDF), PP-26-4956, version 1.0, December 2026

### United Kingdom

- NCSC, [*Timelines for migration to post-quantum cryptography*](https://www.ncsc.gov.uk/guidance/pqc-migration-timelines), version 1.0, 20 March 2025
- NCSC, [*Post-quantum updates to our TLS guidance*](https://www.ncsc.gov.uk/blogs/post-quantum-updates-to-our-tls-guidance), 15 October 2026
- NCSC, [*NCSC statement on recent post-quantum cryptography research*](https://www.ncsc.gov.uk/news/ncsc-statement-on-recent-post-quantum-cryptography-research), 1 December 2026
- NCSC, [*NCSC advises urgent action on migration to post-quantum cryptography*](https://www.ncsc.gov.uk/news/ncsc-advises-urgent-action-on-migration-to-post-quantum-cryptography), 2 December 2026
- NCSC, [*Cryptographic agility: part of your PQC migration*](https://www.ncsc.gov.uk/blogs/cryptographic-agility-part-of-your-pqc-migration), 3 December 2026

### Switzerland

- FINMA, [Guidance 05/2026 *Quantum computing*](https://www.finma.ch/en/~/media/finma/dokumente/dokumentencenter/myfinma/4dokumentation/finma-aufsichtsmitteilungen/20260709-finma-aufsichtsmitteilung-05-2026.pdf?sc_lang=en&hash=0C6FDB12F5427E073560E67D88CCEB96), 9 July 2026, and [press release](https://www.finma.ch/en/news/2026/07/20260709-mm-am-05-26/)
- Swiss NCSC/BACS, [*Action required in relation to post-quantum cryptography (PQC)*](https://www.bacs.admin.ch/dam/en/sd-web/J0q1c57a5MyR/einschaetzung_bacs_pqc-en.pdf), 15 November 2024
- Swiss NCSC/BACS, [*Technology brief: Quantum computers and post-quantum cryptography*](https://www.bacs.admin.ch/dam/en/sd-web/hVD1MMR21Uab/technologiebetrachtung-qcpqc-en.pdf), 8 December 2025
- FOITT/BIT, Swiss Government PKI, [*Post Quantum Cryptography*](https://www.bit.admin.ch/dam/en/sd-web/rMtZYMHddSKl/post-quantum-cryptography-de.pdf) (German), undated, online by February 2026
- FOITT/BIT, Swiss Government PKI, [*Empfohlene Algorithmen – Abkündigung RSA*](https://www.bit.admin.ch/dam/en/sd-web/AxB62cQzpkmh/empfohlene-algorithmen-abk%C3%BCndigung-rsa-de.pdf) (German), undated, online by February 2026

### France and the G7

- ANSSI, [*Avis de l'ANSSI sur la migration vers la cryptographie post-quantique (suivi 2023)*](https://cyber.gouv.fr/publications/avis-de-lanssi-sur-la-migration-vers-la-cryptographie-post-quantique-0) (French), 21 December 2023
- ANSSI, [*Transition post-quantique de TLS 1.3*](https://messervices.cyber.gouv.fr/documents-guides/transition_post_quantique_tls_1_3.pdf), ANSSI-FT-115, version 1.0 (French), 2 February 2026
- ANSSI, [*Post-Quantum Cryptography Transition: ANSSI and Its G7 Partners Rally Public and Private Sectors with Urgent Call to Action*](https://cyber.gouv.fr/en/news/post-quantum-cryptography-transition-anssi-and-its-g7-partners-rally-public-and-private-sectors-with-urgent-call-to-action/), 3 September 2026

### China

- ICCS, [*Introduction to Next-generation Commercial Cryptographic Algorithms Program (NGCC)*](https://datatracker.ietf.org/meeting/125/materials/slides-125-saag-introduction-to-the-next-generation-commercial-cryptographic-algorithms-program-01), IETF 125, March 2026
- M.-J. O. Saarinen, [*Chinese NGCC Algorithms: The First Week of AI Cryptanalysis*](https://eprint.iacr.org/2026/2266.pdf), IACR ePrint 2026/2266, 29 September 2026

### Industry

- Google, [*Quantum frontiers may be closer than they appear*](https://blog.google/innovation-and-ai/technology/safety-security/cryptography-migration-timeline/), 25 March 2026
- Cloudflare, [*State of the post-quantum Internet in 2025*](https://blog.cloudflare.com/pq-2025), 28 October 2025
- Cloudflare, [*Project Quantum Leap: Cloudflare will be fully post-quantum in 2027*](https://blog.cloudflare.com/project-quantum-leap/), 3 December 2026
- Amazon, Anthropic, Apple, Cloudflare, Google, Microsoft, OpenAI and Oracle, [*Joint statement on transition to post-quantum cryptography*](https://www.anthropic.com/news/joint-statement-post-quantum-cryptography), 2 December 2026

### Standards

- NIST, [FIPS 203 *Module-Lattice-Based Key-Encapsulation Mechanism Standard*](https://csrc.nist.gov/pubs/fips/203/final), 2024
- NIST, [FIPS 204 *Module-Lattice-Based Digital Signature Standard*](https://csrc.nist.gov/pubs/fips/204/final), 2024
- NIST, [FIPS 205 *Stateless Hash-Based Digital Signature Standard*](https://csrc.nist.gov/pubs/fips/205/final), 2024
- NIST, [FIPS 186-5 *Digital Signature Standard*](https://doi.org/10.6028/NIST.FIPS.186-5), 2023
- NIST, [FIPS 140-3 *Security Requirements for Cryptographic Modules*](https://doi.org/10.6028/NIST.FIPS.140-3), 2019
- NIST, [SP 800-208 *Recommendation for Stateful Hash-Based Signature Schemes*](https://doi.org/10.6028/NIST.SP.800-208), 2020
- NIST, [SP 800-131A Rev. 2 *Transitioning the Use of Cryptographic Algorithms and Key Lengths*](https://doi.org/10.6028/NIST.SP.800-131Ar2), 2019
- NIST, [SP 800-57 Part 1 Rev. 5 *Recommendation for Key Management*](https://doi.org/10.6028/NIST.SP.800-57pt1r5), 2020
- NIST, [SP 800-227 *Recommendations for Key-Encapsulation Mechanisms*](https://doi.org/10.6028/NIST.SP.800-227), 2025
- IETF, [RFC 10024 *Post-Quantum Traditional (PQ/T) Hybrid Key Agreement Mechanisms for TLS 1.3*](https://datatracker.ietf.org/doc/rfc10024/)
- IETF, [RFC 8446 *The Transport Layer Security (TLS) Protocol Version 1.3*](https://datatracker.ietf.org/doc/html/rfc8446)

### Related articles

- [From Post-Quantum Deadlines to a Migration Roadmap - Inventory, Hybrids, Parameter Sets and Suppliers]({{site.url_complet}}/2026/12/04/post-quantum-migration-roadmap-inventory-hybrids-suppliers/)
- [Post-Quantum Cryptography in 2026 — The Algorithms, What They Do and Who Deploys Them]({{site.url_complet}}/2026/10/29/post-quantum-cryptography-algorithms-overview/)
- [Post-Quantum Cryptography on Blockchains — Where Bitcoin, Ethereum, Solana and Others Stand in 2026]({{site.url_complet}}/2026/10/29/post-quantum-cryptography-blockchains/)
- [ML-KEM — The Module-Lattice Key-Encapsulation Standard (FIPS 203)]({{site.url_complet}}/2026/06/29/ml-kem-fips-203-post-quantum-key-encapsulation/)
- [ML-DSA — The Module-Lattice Digital Signature Standard (FIPS 204)]({{site.url_complet}}/2026/06/29/ml-dsa-fips-204-post-quantum-signatures/)
- [AWS-LC Post-Quantum Support - How ML-KEM and ML-DSA Fit in a FIPS 140-3 Module]({{site.url_complet}}/2026/12/04/aws-lc-ml-kem-ml-dsa-fips-library/)
