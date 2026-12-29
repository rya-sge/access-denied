---
layout: post
title: "Windows Advanced Authentication - Smartcards, Virtual Smartcards and Hello for Business"
date:   2026-06-30
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: security network
tags: windows authentication smartcard tpm kerberos ntlm windows-hello pkinit
series: windows-sos
series_order: 1
description: How smartcards, TPM virtual smartcards and Windows Hello for Business replace Windows passwords through Kerberos PKINIT, and why NTLM and ticket theft remain.
image: /assets/article/securite/windows-advanced-authentication/2026-06-30-windows-advanced-authentication.png
isMath: false
---

Passwords remain the weakest link in most enterprise authentication systems. Windows offers several mechanisms that replace or strengthen the shared secret with asymmetric keys held in tamper-resistant hardware: physical smartcards, TPM-backed virtual smartcards, and Windows Hello for Business. This article explains how each works, follows the Kerberos PKINIT flow that ties them to a domain logon, and shows why some classic attack surfaces survive regardless of the credential type.

> **Source and currency note.** This article is based on the lecture *SOS 2021 - 07 Windows Advanced Authentication* (JMB, HEIG-VD, May 2021). The material targets Windows 10 and the domain model of that period. The core mechanics (asymmetric keys, the TPM, Kerberos PKINIT) remain accurate, but the surrounding ecosystem has moved on: FIDO2 security keys and passkeys are now first-class, Windows Hello for Business supports a cloud Kerberos trust model, and Microsoft has begun deprecating NTLM. Sections that reflect post-2021 changes are flagged explicitly.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes a reader who knows what a password and a digital signature are, and uses the following Windows and Kerberos background without deriving it:

- **Active Directory domain.** A Windows domain keeps its user accounts in Active Directory, and its domain controllers authenticate users; each domain controller also runs the Kerberos Key Distribution Center (KDC).
- **Kerberos tickets.** A client first proves its identity to the KDC and receives a Ticket Granting Ticket (TGT), then presents the TGT to obtain a service ticket for each service it uses. After logon, holding a valid ticket is what grants access, which is why a stolen ticket can be replayed.
- **NTLM and the NT hash.** NTLM is the older Windows challenge-response protocol, in which the client proves knowledge of the NT hash, a hash of the user's password. Because the hash itself acts as the credential, an attacker who steals it can authenticate without the password (pass-the-hash).
- **Public key infrastructure (PKI).** A certificate authority signs certificates that bind a public key to an identity. A relying party, here the KDC, accepts a certificate that chains to a CA it trusts and has not been revoked.
- **Trusted Platform Module (TPM).** A TPM is a cryptoprocessor built into the machine that generates and uses keys internally. The article relies on two of its properties: private keys that cannot be exported, and rate-limiting of PIN guesses.
- **Authentication factors.** Factors are grouped as something you know, such as a password or PIN, something you have, such as a card or a device, and something you are, a biometric. Combining two kinds gives two-factor authentication.

## Why passwords fail

When users do not delegate password generation and storage to a password manager, the secrets they choose are predictable. Three failure modes dominate.

- **Guessable structure.** Manually chosen passwords follow well-known patterns. A password such as `Yverdon2021$` satisfies a typical complexity policy (upper case, digits, a symbol) while being trivially derived from a place name, the current year and a terminal symbol. Cracking dictionaries and mask attacks model exactly these patterns.
- **Reuse.** The same password is used across multiple applications and sites. A breach of one low-value service then compromises higher-value accounts through credential stuffing.
- **Phishing.** Because the user *knows* the secret, the user can be tricked into typing it into an attacker-controlled page. Knowledge-based authentication is fundamentally phishable: any factor the human can recite, the human can be socially engineered into disclosing.

The mechanisms below attack these three properties directly. The central idea is to move the secret into hardware so that the user no longer knows it and therefore cannot reveal it.

## Smartcards

A smartcard replaces the shared password with an asymmetric key pair. The private key is generated on the card and is marked non-exportable, so it never leaves the device. Authentication is proved by having the card sign a challenge, never by transmitting the secret.

Two properties follow directly:

- **The user does not know the secret.** There is nothing to phish. An attacker who builds a convincing fake logon page gains nothing, because the credential is a signature produced by hardware, not a string the user can type.
- **The private key is protected by a PIN.** Authentication becomes two-factor: the card is something you have and the PIN is something you know. The PIN unlocks the card locally and is never sent to the domain controller.

### Hardware

A smartcard is a small embedded system: a processing unit with its own RAM, ROM and EEPROM. It performs two jobs.

- It **stores secret material** and protects it against unauthorised access, including physical readout.
- It **performs cryptographic operations on board**, using the secret material in place. The host sends a challenge; the card returns a signature. The host never sees the private key.

The same isolation principle underlies virtual smartcards and Windows Hello, so it is worth stating as an architecture. The figure below shows the boundary that the private key never crosses.

![Credential isolation: LSASS asks the Cryptography API for a signature, the on-board engine signs inside the cryptoprocessor with a non-exportable key unlocked by PIN, and only the signature comes out]({{site.url_complet}}/assets/article/securite/windows-advanced-authentication/smartcard-architecture-concept.png)

The Local Security Authority Subsystem Service (LSASS) drives authentication on the client but delegates the actual signing to the cryptoprocessor through the Cryptography API. Only the resulting signature and the public certificate ever leave the secure boundary.

### Kerberos and PKINIT

Smartcards target **Kerberos**, the default domain authentication protocol. Kerberos as defined in [RFC 4120](https://datatracker.ietf.org/doc/html/rfc4120) was not originally designed for asymmetric keys: the standard pre-authentication step proves knowledge of a symmetric key derived from the user's password.

To support public-key credentials, a pre-authentication extension named **PKINIT** was standardised in [RFC 4556](https://datatracker.ietf.org/doc/html/rfc4556). Microsoft extended it further for its own ecosystem in the [MS-PKCA] specification. The principle is a substitution: the password-derived shared secret used in pre-authentication is replaced by the smartcard's asymmetric key pair. The user signs the pre-authentication data with the private key on the card; the Key Distribution Center (KDC) validates the certificate against the domain's trusted PKI and issues a Ticket Granting Ticket (TGT) in return.

The sequence below traces a smartcard logon from PIN entry to a usable service ticket.

![Sequence of a smartcard logon: PIN entry, the card signs the pre-authentication data, the KDC validates the certificate and returns a TGT with PAC_CREDENTIAL_INFO, then an ordinary service ticket request]({{site.url_complet}}/assets/article/securite/windows-advanced-authentication/pkinit-smartcard-logon-workflow.png)

The important observation is that PKINIT only changes *pre-authentication*. Once the TGT is issued, the rest of the exchange is ordinary Kerberos: the same tickets, the same session keys, the same downstream behaviour as a password logon.

### NTLM and the PAC

Smartcards should remove support for NTLM, and at first glance they do. NTLM authentication requires the NT hash of the user's password. With a smartcard, LSASS never has access to a password and therefore cannot compute that hash. In principle this protects against pass-the-hash attacks, since there is no password-derived hash on the client to steal.

In practice, compatibility wins. For applications that still depend on NTLM, the domain controller returns a usable NT hash to the client inside the `PAC_CREDENTIAL_INFO` structure of the PKINIT pre-authentication response. The Privilege Attribute Certificate (PAC) is the Microsoft extension that carries authorization data inside Kerberos tickets; here it also smuggles an NTLM credential so that NTLM-only services keep working. The consequence is blunt: a smartcard does not, by itself, eliminate the NTLM hash from the authenticated session.

### Drawbacks

Physical smartcards are operationally heavy:

- **Lost cards.** Users lose cards, so the organisation must be able to reissue them quickly.
- **Lockout.** A card typically locks after three failed PIN attempts, generating help-desk load.
- **Certificates and PKI.** Logon certificates require a Public Key Infrastructure to issue, renew and revoke them.
- **Readers and drivers.** Cards need readers, which in turn may need USB ports and device drivers.
- **Software compatibility.** Third-party software that still expects a password reduces the set of compatible applications.

These costs are the main reason virtual smartcards exist.

## Virtual smartcards

Windows 10 added support for **virtual smartcards**, which reproduce the security properties of a physical card using the **Trusted Platform Module (TPM)** soldered to the machine instead of a removable card and reader.

A TPM-backed virtual smartcard offers the same three guarantees as the physical device:

- **Non-exportability.** Private keys are generated and sealed inside the TPM and cannot be extracted.
- **Isolated cryptography.** Signing happens inside the TPM, isolated from the host operating system.
- **Anti-hammering.** The TPM rate-limits and eventually blocks repeated PIN guesses, the hardware equivalent of the card's three-attempt lockout.

Conceptually, a virtual smartcard behaves like a physical card that is *always inserted*. This makes the desktop itself a possession factor: authentication is bound to that specific machine's TPM, so a stolen PIN is useless without the physical device.

### Deployment

Deploying a TPM virtual smartcard is a short, repeatable procedure:

1. Install and configure a Certificate Authority.
2. Create a certificate template for smartcard logon.
3. Publish (allow) that template on the CA so it can be enrolled.
4. Create the TPM virtual smartcard on the device (historically with `tpmvscmgr create`).
5. Enroll the logon certificate onto the virtual smartcard.

The activity diagram below shows the flow, including the hard dependency on a provisioned TPM.

![Deployment steps of a TPM virtual smartcard: configure a CA, create and publish a logon template, create the virtual card, enroll the certificate; without a provisioned TPM the deployment fails]({{site.url_complet}}/assets/article/securite/windows-advanced-authentication/virtual-smartcard-deployment-workflow.png)

The deployment still requires PKI, which is the one cost that virtual smartcards do not remove. What they do remove is the physical card, the reader and the associated logistics.

## Windows Hello for Business

Windows Hello for Business extends the virtual smartcard idea into the credential that most enterprise users now see at the lock screen. The asymmetric keys are again used in the background and stored on the TPM, so the cryptographic model is the same as a virtual smartcard.

The user-facing difference is the unlock factor. In addition to a PIN, Windows Hello for Business supports a biometric second factor:

- fingerprint,
- face recognition,
- iris.

The biometric never leaves the device and is only a local gesture to release the TPM-held key; the credential presented to the domain is still an asymmetric signature, not the biometric template. This keeps the anti-phishing property intact while improving usability.

> **Post-2021 update.** Since the lecture, Windows Hello for Business has gained a **cloud Kerberos trust** deployment model that uses Microsoft Entra ID (formerly Azure AD) to issue Kerberos TGTs, simplifying the on-premises certificate requirements. In parallel, **FIDO2 security keys and passkeys** have become a fully supported, phishing-resistant alternative that does not require enterprise PKI at all. Both are now common in environments that the 2021 material predates.

## What these mechanisms do not fix

The techniques above solve the two problems they target: they remove weak, guessable passwords and they remove the phishing of a known secret, because the user no longer holds one. They do not, however, change what happens *after* authentication.

- **NTLM still applies.** As described above, the domain controller can hand back an NTLM credential in `PAC_CREDENTIAL_INFO` for compatibility. Services and lateral-movement techniques that rely on NTLM remain reachable.
- **Kerberos tickets are exposed as before.** PKINIT only replaces pre-authentication. The TGT and service tickets issued afterwards are identical to those of a password logon, so ticket-theft techniques (pass-the-ticket, overpass-the-hash, Golden and Silver Tickets) are unaffected by the choice of credential.

Strengthening the *front door* of authentication does not secure the *tokens* it produces. Defending Kerberos tickets and retiring NTLM are separate problems. In the years after the lecture, Microsoft moved to **deprecate NTLM** and to promote phishing-resistant, ticket-aware designs rather than treating smartcards as a complete answer.

## Conclusion

Smartcards, virtual smartcards and Windows Hello for Business share one design move: the authentication secret becomes a non-exportable private key held in tamper-resistant hardware, unlocked locally by a PIN or biometric and never transmitted. That move removes guessable passwords and the phishing of known secrets, and Kerberos PKINIT is the standardised pre-authentication extension that lets a domain accept these asymmetric credentials. The progression from physical card to TPM virtual smartcard to Windows Hello for Business is mostly a reduction in operational cost (no reader, no removable card) while keeping the same cryptographic guarantees, though all of them still depend on PKI.

The boundary of these mechanisms is equally clear. They protect the act of authenticating, not the tokens it produces. NTLM credentials can still appear in the PAC for compatibility, and Kerberos tickets remain exactly as exposed as before. Read in 2026, this 2021 material describes a front-door control whose residual gaps (NTLM and ticket theft) are what later work on NTLM deprecation, FIDO2 and passkeys set out to close.

The diagram summarises what replacing the password with a hardware-held key removes, what the three mechanisms still depend on, and the two exposures that remain after logon.

![Summary: a non-exportable hardware key replaces the password and removes guessable passwords and phishing; smartcard, virtual smartcard and Hello for Business depend on PKI; after PKINIT, NTLM hashes and Kerberos tickets stay exposed]({{site.url_complet}}/assets/article/securite/windows-advanced-authentication/2026-06-30-windows-advanced-authentication-conclusion.png)

![Mindmap of Windows advanced authentication covering password issues, smartcards and PKINIT, virtual smartcards, Windows Hello for Business and the gaps that remain]({{site.url_complet}}/assets/article/securite/windows-advanced-authentication/2026-06-30-windows-advanced-authentication.png)

## Annex

### Key Terms

The table defines the terms the article uses, from the Kerberos and NTLM background to the Windows-specific structures.

| Term | Definition |
|------|------------|
| **Smartcard** | A small embedded system with its own processor and memory that stores a non-exportable private key and signs challenges on board, unlocked by a PIN. |
| **Kerberos** | The default Windows domain authentication protocol (RFC 4120), in which the KDC issues tickets that the client presents instead of re-sending its credentials. |
| **Key Distribution Center (KDC)** | The Kerberos service on a domain controller that validates the user's pre-authentication and issues TGTs and service tickets. |
| **Ticket Granting Ticket (TGT)** | The ticket the KDC issues after pre-authentication, which the client then presents to obtain service tickets. |
| **Pre-authentication** | The first Kerberos step, in which the user proves its identity to the KDC; standard Kerberos uses a key derived from the password. |
| **PKINIT** | The Kerberos pre-authentication extension of RFC 4556, extended by Microsoft in MS-PKCA, that replaces the password-derived key with a signature from the user's private key and a certificate. |
| **Privilege Attribute Certificate (PAC)** | The Microsoft extension that carries authorization data inside Kerberos tickets. |
| **PAC_CREDENTIAL_INFO** | The PAC structure through which the domain controller returns a usable NT hash in the PKINIT response, so that NTLM-only applications keep working. |
| **NT hash** | The password-derived hash that NTLM authentication requires; a smartcard logon never computes it on the client. |
| **LSASS** | The Local Security Authority Subsystem Service, which drives authentication on the Windows client and delegates signing to the cryptoprocessor through the Cryptography API. |
| **Trusted Platform Module (TPM)** | A cryptoprocessor built into the machine that generates, seals and uses keys internally and rate-limits PIN guesses. |
| **Virtual smartcard** | A smartcard emulated by the TPM, with non-exportable keys, isolated cryptography and anti-hammering, which behaves like a card that is always inserted. |
| **Anti-hammering** | Rate-limiting and eventual blocking of repeated PIN guesses, the TPM equivalent of a card's lockout after failed attempts. |
| **Windows Hello for Business** | The lock-screen credential that keeps an asymmetric key on the TPM like a virtual smartcard and adds biometric unlock (fingerprint, face, iris) beside the PIN. |
| **Pass-the-hash and pass-the-ticket** | Reuse of a stolen NT hash or Kerberos ticket to authenticate as the user; switching the logon credential to a smartcard does not remove either. |

## Frequently Asked Questions

**Q: Why is a smartcard credential resistant to phishing while a password is not?**

A password is knowledge: the user can recite it, so the user can be tricked into typing it into a fake page. A smartcard credential is a signature produced by a private key the user never sees and that never leaves the card. There is no recitable secret to disclose, so a convincing fake logon page captures nothing usable.

The PIN only unlocks the card locally and is never sent to the domain controller, so capturing it remotely is of no use without the physical card.

**Q: What does PKINIT change in the Kerberos exchange, and what does it leave unchanged?**

PKINIT changes only the pre-authentication step. Standard Kerberos proves the user with a symmetric key derived from the password; PKINIT replaces that proof with a signature made by the smartcard's private key, which the KDC validates against the domain PKI before issuing a TGT. Everything after the TGT is ordinary Kerberos: the same tickets, session keys and downstream behaviour. This is why ticket-theft attacks are unaffected by switching to smartcards.

**Q: If a smartcard never exposes a password, how can NTLM authentication still happen?**

NTLM needs the NT hash of the password, and with a smartcard the client never computes one, which appears to block NTLM. For backward compatibility, however, the domain controller returns a usable NT hash to the client inside the `PAC_CREDENTIAL_INFO` field of the PKINIT response. NTLM-only applications therefore keep working, but the consequence is that a smartcard logon does not remove the NTLM credential from the session.

**Q: What is the relationship between a virtual smartcard and the TPM?**

A virtual smartcard has no physical card or reader. Instead it uses the TPM, a cryptoprocessor soldered to the machine, to provide the same three properties a physical card offers: non-exportable keys, isolated on-chip cryptography, and anti-hammering against PIN guessing. Functionally it behaves like a card that is permanently inserted, which binds the credential to that specific device and turns the desktop into a possession factor.

**Q: Combining several sections, why is deploying smartcards or virtual smartcards not sufficient to secure a Windows domain on its own?**

Because these mechanisms only harden the authentication step, not the artefacts it produces. Three gaps remain:

- **PKI.** They still require a PKI to issue, renew and revoke certificates, which is itself a security-critical system.
- **NTLM.** NTLM credentials can still be delivered through the PAC for compatibility, keeping pass-the-hash-style exposure alive.
- **Tickets.** The Kerberos tickets issued after PKINIT are identical to those from a password logon, so pass-the-ticket and Golden/Silver Ticket attacks are unchanged.

Securing a domain therefore also requires retiring NTLM and protecting tickets, which is the direction later Windows authentication work has taken: NTLM deprecation, FIDO2 and passkeys.

**Q: How does Windows Hello for Business differ from a virtual smartcard?**

Cryptographically they are nearly the same: both store an asymmetric key on the TPM and present a signature to the domain. The difference is the unlock factor. Windows Hello for Business adds biometric gestures (fingerprint, face, iris) alongside the PIN. The biometric stays on the device and only releases the TPM-held key; it is never sent to the domain, so there is still no secret to phish, and the logon experience improves.

## Gaps

These points rest on the 2021 lecture alone, were added as background, or describe a state that may have changed since; they are worth checking before relying on the article.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| Most of the article rests on the lecture *SOS 2021 - 07 Windows Advanced Authentication* (HEIG-VD, May 2021), which targets Windows 10. | No public URL is known for the lecture, so a reader cannot check its wording, and Windows behaviour may have changed since. | Compare each mechanism with the current [Microsoft Learn Windows Hello for Business](https://learn.microsoft.com/en-us/windows/security/identity-protection/hello-for-business/) documentation. |
| The return of an NT hash in `PAC_CREDENTIAL_INFO` is stated without a section reference. MS-PAC section 2.6.1 confirms that the buffer carries the user's encrypted credentials, encrypted with the AS reply key, and is included only when PKINIT is used; section 2.6.2 says it holds security-package-specific supplemental credentials. The NTLM-specific structure was not opened in this revision. | It is the article's main reason why smartcards leave NTLM exposure in place. | [Microsoft, MS-PAC 2.6.1 PAC_CREDENTIAL_INFO](https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-pac/cc919d0c-f2eb-4f21-b487-080c486d85fe) (updated 2024-06-07, accessed 2026-12-29) and [MS-PAC 2.6.2 PAC_CREDENTIAL_DATA](https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-pac/4927158e-c9d5-493d-a3f6-1826b88d22ba) (undated, accessed 2026-12-29). |
| The PKINIT sequence diagram shows the KDC checking revocation (CRL or OCSP), a step the text does not describe or source. RFC 4556 defines the errors `KDC_ERR_REVOKED_CERTIFICATE` and `KDC_ERR_REVOCATION_STATUS_UNKNOWN`, so a revocation check is part of the protocol; whether Windows uses a CRL, OCSP or both was not checked. | Revocation checking decides whether a lost card can still log on. | [RFC 4556](https://datatracker.ietf.org/doc/html/rfc4556) (June 2006, accessed 2026-12-29) and [MS-PKCA](https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-pkca/d0cf1763-3739-4be3-a31a-ed0860891735) (undated, accessed 2026-12-29). |
| The lockout after three failed PIN attempts is given as typical, with no source for the value or for the TPM's anti-hammering thresholds. | Lockout values drive help-desk load and the guessing margin an attacker has. | The current [Microsoft Learn Virtual Smart Card Overview](https://learn.microsoft.com/en-us/windows/security/identity-protection/virtual-smart-cards/virtual-smart-card-overview) (updated 2026-10-08, accessed 2026-12-29) names anti-hammering but gives no count or threshold; check the card vendor's documentation. |
| The article does not give the current status of TPM virtual smartcards. Microsoft's overview now opens with a warning that encourages customers using virtual smart cards to move to Windows Hello for Business or FIDO2 security keys, and recommends those two for new installations. Virtual smart cards are not on the deprecated-features list. The overview has moved: the previous-versions URL in the References returns HTTP 404. | A reader planning a deployment needs to know that Microsoft steers new deployments away from the feature. | [Microsoft Learn, Virtual Smart Card Overview](https://learn.microsoft.com/en-us/windows/security/identity-protection/virtual-smart-cards/virtual-smart-card-overview) (updated 2026-10-08, accessed 2026-12-29) and [Microsoft Learn, Deprecated features in the Windows client](https://learn.microsoft.com/en-us/windows/whats-new/deprecated-features) (updated 2026-12-14, accessed 2026-12-29). |
| The post-2021 update (cloud Kerberos trust through Microsoft Entra ID, FIDO2 security keys and passkeys without enterprise PKI) is not tied to a specific page. | These are the claims most likely to change, and they are the article's account of what closed the 2021 gaps. | Read the deployment model pages under [Microsoft Learn Windows Hello for Business](https://learn.microsoft.com/en-us/windows/security/identity-protection/hello-for-business/). |
| The article describes the NTLM deprecation without a date or version. Microsoft's deprecated-features list dates it to June 2024 and covers all NTLM versions (LANMAN, NTLMv1, NTLMv2); NTLM still works in the next releases, and NTLMv1 has been removed since Windows 11 version 24H2 and Windows Server 2025. | A reader cannot tell which Windows versions still accept NTLM by default. | [Microsoft Learn, Deprecated features in the Windows client](https://learn.microsoft.com/en-us/windows/whats-new/deprecated-features) (updated 2026-12-14, accessed 2026-12-29) and [Microsoft, The evolution of Windows authentication](https://techcommunity.microsoft.com/blog/windows-itpro-blog/the-evolution-of-windows-authentication/4015650) (not read: the page redirected to a Microsoft sign-in on 2026-12-29). |
| The prerequisites were added in the December 2026 revision, not from the lecture. They were checked on 2026-12-29: the KDC runs on every domain controller and the TGT is traded for service tickets (Microsoft's Kerberos overview); pass-the-hash and pass-the-ticket reuse a stolen hash or ticket without the password (MITRE ATT&CK T1550.002 and T1550.003); a TPM is a tamper-resistant secure crypto-processor (Microsoft's TPM overview); know, have and are are the factor kinds of NIST SP 800-63B-4. | Background that is wrong would mislead the reader before the body starts. | [Microsoft Learn, Kerberos authentication overview](https://learn.microsoft.com/en-us/windows-server/security/kerberos/kerberos-authentication-overview) (updated 2026-09-15, accessed 2026-12-29), [MITRE ATT&CK T1550.002](https://attack.mitre.org/techniques/T1550/002/) and [T1550.003](https://attack.mitre.org/techniques/T1550/003/) (undated, accessed 2026-12-29), [Microsoft Learn, Trusted Platform Module technology overview](https://learn.microsoft.com/en-us/windows/security/hardware-security/tpm/trusted-platform-module-overview) (updated 2026-10-21, accessed 2026-12-29), [NIST SP 800-63B-4](https://pages.nist.gov/800-63-4/sp800-63b.html) (August 2025, accessed 2026-12-29). |

## References

- [RFC 4120 - The Kerberos Network Authentication Service (V5)](https://datatracker.ietf.org/doc/html/rfc4120)
- [RFC 4556 - Public Key Cryptography for Initial Authentication in Kerberos (PKINIT)](https://datatracker.ietf.org/doc/html/rfc4556)
- [MS-PKCA - Public Key Cryptography for Initial Authentication (PKINIT) in Kerberos Protocol](https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-pkca/d0cf1763-3739-4be3-a31a-ed0860891735)
- [Microsoft Learn - Virtual Smart Card Overview](https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-10/security/identity-protection/virtual-smart-cards/virtual-smart-card-overview)
- [Microsoft Learn - Windows Hello for Business](https://learn.microsoft.com/en-us/windows/security/identity-protection/hello-for-business/)
- [Microsoft - The evolution of Windows authentication (NTLM deprecation)](https://techcommunity.microsoft.com/blog/windows-itpro-blog/the-evolution-of-windows-authentication/4015650)
- *SOS 2021 - 07 Windows Advanced Authentication*, JMB, HEIG-VD, May 2021 (source lecture)
- [Claude Code](https://claude.com/product/claude-code)

### Related articles

- [Four ATT&CK Techniques for Getting Into Accounts - Valid Accounts, Brute Force, Password Guessing and Password Spraying]({{site.url_complet}}/2026/09/09/mitre-attack-valid-accounts-brute-force/)
- [Recover your passwords with Hashcat]({{site.url_complet}}/2022/11/13/hashcat-summary/)
- [HOTP - An HMAC-Based One-Time Password Algorithm (RFC 4226)]({{site.url_complet}}/2026/07/20/hotp-hmac-one-time-password-rfc4226/)
