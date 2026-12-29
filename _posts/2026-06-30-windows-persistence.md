---
layout: post
title: "Windows Domain Persistence - Golden Tickets and the Skeleton Key"
date:   2026-06-30
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: security network
tags: windows active-directory persistence golden-ticket skeleton-key kerberos krbtgt lsass mimikatz
series: windows-sos
series_order: 3
description: "How an attacker holding a Domain Controller keeps access: Golden Tickets forged from the krbtgt key, the Skeleton Key LSASS patch, detection and mitigation."
image: /assets/article/securite/windows-persistence/2026-06-30-windows-persistence.png
isMath: false
---

The two previous articles in this series looked at hardening authentication with [smartcards, Hello, FIDO2]({{site.url_complet}}/2026/06/30/windows-advanced-authentication/) and protecting credentials with [LAPS, Credential Guard, Protected Users]({{site.url_complet}}/2026/06/30/windows-credentials-protection/). This one assumes the defender has already lost: the attacker holds a Domain Controller. The question becomes *persistence*, the techniques an intruder uses to guarantee a way back even after the initial hole is closed. Two are specific to Active Directory and rest entirely on how Kerberos and LSASS work: the **Golden Ticket** and the **Skeleton Key**. Both are documented here for defensive and authorized-testing purposes, with detection and mitigation as the goal.

> **Source and currency note.** This article is based on the lecture *SOS 2021 - 05 Windows persistence* (JMB, HEIG-VD, April 2021), targeting Windows Server 2016-era domains. The underlying mechanics are unchanged: a stateless KDC trusts any TGT signed with the krbtgt key, and the Skeleton Key is an in-memory LSASS patch. Tradecraft and defenses have evolved, however: modern forged tickets favour **AES** over **RC4** and have variants designed to evade detection (**Diamond** and **Sapphire** tickets), and **Credential Guard** plus **LSA Protection** raise the bar for the LSASS access both techniques need. Treat exact Mimikatz syntax and version specifics as a 2021 snapshot.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes a working knowledge of Windows domains and uses the following mechanisms without deriving them.

- **Kerberos tickets.** In an Active Directory domain, each Domain Controller runs a Key Distribution Center (KDC). At logon the KDC issues a Ticket Granting Ticket (TGT), and the client then trades that TGT for service tickets to reach individual services. The Golden Ticket forges the first of these.
- **Password hashes as keys.** Windows derives an account's Kerberos keys from its password: the NTLM hash serves directly as the RC4 key, and AES keys are derived separately. Whoever holds the hash or key can encrypt a ticket without knowing the plaintext password.
- **LSASS.** The Local Security Authority Subsystem Service is the Windows process that verifies logons and keeps credential material in memory. Both techniques in this article need privileged access to it on a Domain Controller.
- **SYSTEM and the debug privilege.** SYSTEM is the highest local privilege on Windows. The debug privilege, which Mimikatz's `privilege::debug` command enables, lets a process open and modify other processes, LSASS included.
- **Mimikatz.** An open-source tool that reads credentials from LSASS, dumps domain secrets and forges Kerberos tickets; the lecture uses it for both demonstrations.
- **PAC.** The Privilege Attribute Certificate is the part of a Kerberos ticket that carries the user's identifiers and group memberships. Services take their authorisation decisions from it, which is why a forged ticket can claim any group.

## What persistence means on a Domain Controller

An attacker who has reached the Domain Controller (DC) with high privilege wants to ensure continued access even after the original entry point is patched, the malware removed, or passwords reset. That is *persistence*.

Classical techniques apply here as on any host: install a backdoor, weaken the local configuration, create a rogue account. But a Domain Controller is the root of trust for an entire domain, and that role exposes techniques that are specific to it. The two below do not drop a file on disk that an antivirus might catch; they abuse the legitimate trust relationships of Kerberos and the LSASS authentication process. That is what makes them both powerful and instructive.

Both techniques share a precondition: they *assume the attacker has already fully compromised the DC*, with SYSTEM privilege and the ability to read secrets or patch LSASS. They are not entry vectors. They are what an intruder does *after* winning, to keep winning.

## Golden Ticket

### Why it works

Kerberos issues a Ticket Granting Ticket (TGT) at logon; the client later presents that TGT to obtain service tickets. Two design facts combine into the vulnerability:

- **The KDC is stateless.** Domain Controllers keep no record of the TGTs they have issued. When a TGT comes back, the DC does not check a list; it simply verifies the ticket is encrypted with the right key and trusts its contents.
- **That key is the krbtgt account's password hash.** Every TGT is encrypted and signed with a key shared only among the DCs, and that key is derived from the password hash of a single special account: **krbtgt**.

The consequence is severe. Anyone who steals the krbtgt hash can **forge a TGT for any identity**, including users who do not exist, with any group memberships they choose (for example, Domain Admins). Because the DC validates only the krbtgt encryption and never consults a database of issued tickets or even checks that the user account exists, the forged ticket is accepted as genuine. This forged TGT is the **Golden Ticket**.

![The krbtgt password hash encrypts and signs every TGT, and the stateless KDC trusts any TGT that decrypts under that key without checking that it was issued or that the user exists]({{site.url_complet}}/assets/article/securite/windows-persistence/golden-ticket-trust-concept.png)

### How it is done

The lecture demonstrates the technique with Mimikatz. The krbtgt hash is dumped once on the DC:

```text
mimikatz# privilege::debug
mimikatz# lsadump::lsa /inject /name:krbtgt
```

Then, from any machine, a ticket is forged and injected into the current session (`/ptt` = pass-the-ticket):

```text
mimikatz# kerberos::golden /domain:[domain] /sid:[domain_sid] /rc4:[krbtgt_ntlm_hash] /user:[username] /id:[user_id] /ptt
mimikatz# misc::cmd
```

Other tooling does the same. With Metasploit:

```text
golden_ticket_create -d wad.local -u timmy -s [domain_sid] -k [krbtgt_hash] -t golden.tck
kerberos_ticket_use golden.tck
```

The critical property for persistence is in the timing: the krbtgt hash is stolen *once* on the DC, but tickets are forged *offline, later, from anywhere*, with no further contact needed to mint them. The sequence below makes that split explicit.

![Sequence in which the attacker dumps the krbtgt hash once on the DC, later forges a TGT on a workstation and uses it to obtain access to a target service]({{site.url_complet}}/assets/article/securite/windows-persistence/golden-ticket-workflow.png)

### Modern note

The 2021 example uses an RC4 (`/rc4`) krbtgt hash. Current tradecraft prefers **AES** keys, both because RC4 usage is increasingly anomalous (and therefore detectable) and because AES-only domains reject RC4. Detection-aware variants have also appeared: a **Diamond Ticket** modifies a *real* TGT obtained from the DC rather than fabricating one from scratch, and a **Sapphire Ticket** borrows a real high-privilege user's PAC, both to blend in with legitimate traffic. The defensive point is unchanged: the krbtgt key is the root of trust, and its theft is catastrophic.

## Skeleton Key

All authentication in a Windows domain is performed by the **LSASS** process on the Domain Controller. If an attacker has SYSTEM on the DC, that process can be altered in memory.

The **Skeleton Key** is a backdoor that patches LSASS so it accepts a single hidden *master password* for **any** domain account, in addition to each account's legitimate password. A normal user still logs in with their real password and notices nothing; the attacker logs in as that same user (or any user) using the master password.

With Mimikatz the patch is a single command run on the DC:

```text
mimikatz# privilege::debug
mimikatz# misc::skeleton
```

Two properties define its character. First, it is **transparent**: legitimate authentication continues to work, so the backdoor is invisible to users. Second, it is **volatile**: the patch lives only in the running LSASS process and **does not survive a reboot** of the Domain Controller. That makes it a convenient short-term backdoor rather than durable persistence, though an attacker with DC access can simply re-apply it.

![Activity flow in which the attacker, with SYSTEM on the DC, patches LSASS with misc::skeleton, after which both the real password and the master password authenticate a user]({{site.url_complet}}/assets/article/securite/windows-persistence/skeleton-key-workflow.png)

## Detection and mitigation

Both techniques converge on two defensive levers, which is why the lecture ends on them.

**Monitor LSASS debug access.** Skeleton Key requires patching LSASS, and dumping the krbtgt hash typically requires reading LSASS or replicating secrets. Debug access to the LSASS process on a Domain Controller is not a normal event; it should be logged and alerted on. The credential-protection controls from the [companion article]({{site.url_complet}}/2026/06/30/windows-credentials-protection/) raise the cost of this access directly: **LSA Protection (RunAsPPL)** blocks user-mode tampering with LSASS, and **Credential Guard** isolates the secrets so a memory read finds nothing reusable. Neither is absolute, since a signed kernel driver can still access LSASS, but both turn a quiet operation into a noisy, detectable one.

**Rotate the krbtgt password.** Because the Golden Ticket is forged from the krbtgt hash, changing that password invalidates every forged (and legitimate) TGT signed with the old key. The lecture's guidance: reset krbtgt **every year and whenever a domain administrator leaves**. One subtlety matters: the reset must be performed **twice**, because the krbtgt account keeps a password history of two keys and TGTs signed with the immediately previous key remain valid until the second rotation flushes it. A single reset does not fully evict an attacker.

Beyond the lecture, modern detection also watches for Kerberos anomalies: tickets with implausible lifetimes, TGS requests (Event ID 4769) for a user with no preceding TGT request, RC4 usage in an AES domain, and authentications for accounts that do not exist in the directory.

## Conclusion

Golden Tickets and the Skeleton Key are post-compromise persistence techniques that weaponise the design of Active Directory itself rather than any software bug. The Golden Ticket exploits a stateless KDC that trusts any TGT encrypted with the krbtgt key, so stealing that one hash lets an attacker mint tickets for any identity, offline and indefinitely. The Skeleton Key patches the LSASS authentication routine on a Domain Controller to accept a universal master password while leaving legitimate logins untouched, at the cost of being volatile across reboots.

The defenses follow directly from the mechanisms. Both require privileged access to LSASS on a DC, so monitoring debug access to that process and deploying LSA Protection and Credential Guard attack the shared precondition. The Golden Ticket specifically is undone by rotating the krbtgt password, performed twice to clear the two-entry key history, on a schedule and whenever a privileged administrator departs. These techniques also sit at the end of the attack chain that the earlier articles try to prevent: strong authentication and credential protection exist precisely to stop an attacker from gaining the Domain Controller access this persistence requires.

The diagram summarises the two paths from a compromised Domain Controller to persistent access, and the control that breaks each one.

![Flow from the shared precondition of a compromised Domain Controller to the Golden Ticket path, durable until krbtgt is rotated twice, and the Skeleton Key path, lost at reboot, with LSASS monitoring, LSA Protection and Credential Guard raising the cost of the precondition]({{site.url_complet}}/assets/article/securite/windows-persistence/windows-persistence-conclusion.png)

![Mindmap of Windows domain persistence covering the premise of a compromised DC, the Golden Ticket, the Skeleton Key, and detection and mitigation]({{site.url_complet}}/assets/article/securite/windows-persistence/2026-06-30-windows-persistence.png)

## Annex

### Key Terms

The table defines the terms the article relies on, from the domain basics to the two techniques and their defences.

| Term | Definition |
|---|---|
| **Domain Controller (DC)** | Server that runs the KDC and the LSASS authentication process for an Active Directory domain; it is the root of trust for the whole domain. |
| **KDC** | Kerberos Key Distribution Center, the DC service that issues TGTs and service tickets; it keeps no record of the TGTs it has issued. |
| **TGT** | Ticket Granting Ticket, issued at logon, encrypted and signed with the krbtgt key, and presented later to obtain service tickets. |
| **krbtgt** | Special domain account whose password hash is the key that encrypts and signs every TGT; it keeps a password history of two keys. |
| **Golden Ticket** | A TGT forged offline with the stolen krbtgt hash, for any identity (even a non-existent one) and any group membership. |
| **Pass-the-ticket (`/ptt`)** | Injecting a ticket into the current logon session so that Windows presents it for Kerberos authentication. |
| **Diamond Ticket** | Golden Ticket variant that modifies a real TGT obtained from the DC instead of fabricating one, to blend in with legitimate traffic. |
| **Sapphire Ticket** | Golden Ticket variant that borrows the PAC of a real high-privilege user, for the same purpose. |
| **Skeleton Key** | In-memory patch of LSASS on a DC that makes it accept one master password for any account, alongside each account's real password; it is lost at reboot. |
| **LSASS** | The Windows process that performs authentication and holds credential material in memory; both techniques need privileged access to it. |
| **LSA Protection (RunAsPPL)** | Setting that runs LSASS as a Protected Process and blocks user-mode debugging and memory access; a signed kernel driver can still bypass it. |
| **Credential Guard** | Feature that moves usable secrets into a VBS-isolated environment, so a memory dump of LSASS yields nothing reusable. |
| **Event ID 4769** | Windows security event logged for a Kerberos service ticket (TGS) request; one with no preceding TGT request for the user is a Golden Ticket indicator. |

## Frequently Asked Questions

**Q: What exactly is forged in a Golden Ticket, and what key makes it possible?**

A Golden Ticket is a forged Ticket Granting Ticket (TGT). It is possible because every TGT is encrypted and signed with a key derived from the password hash of the **krbtgt** account, a key shared only among the Domain Controllers.

An attacker who steals the krbtgt hash can construct a TGT for any user with any group memberships and encrypt it with that key. Since the DC validates a returning TGT only by checking the krbtgt encryption, the forgery is accepted.

**Q: Why does a stateless KDC make the Golden Ticket so powerful?**

Because the Domain Controller keeps no record of the TGTs it has issued. It does not consult a list of valid tickets, and it does not re-check that the named user still exists or that the ticket was ever legitimately granted. It trusts the contents of any TGT that decrypts correctly under the krbtgt key.

Statelessness means the only thing standing between an attacker and a valid-looking ticket is possession of that key, so once the key is stolen, fabricated tickets (even for non-existent users) are indistinguishable from real ones.

**Q: How does the Skeleton Key differ from the Golden Ticket in what it modifies and how durable it is?**

The Golden Ticket modifies nothing on the DC at attack time; it forges tickets offline using a previously stolen krbtgt hash, and those tickets stay valid until the krbtgt key is rotated. The Skeleton Key instead patches the running LSASS process on the DC so it accepts a hidden master password for any account.

The Golden Ticket is durable: tickets can be forged anytime, from anywhere, until krbtgt rotation. The Skeleton Key is volatile: it lives only in memory and is lost when the DC reboots, although an attacker with DC access can re-apply it.

**Q: Why must the krbtgt password be reset twice rather than once?**

The krbtgt account retains a password history of two keys, and TGTs signed with the immediately previous key remain valid for compatibility. A single reset replaces the current key but leaves the previous one (the one the attacker may hold) still trusted. Performing the reset a second time pushes the attacker's key out of the two-entry history, invalidating tickets forged with it. Resetting only once therefore leaves a window in which a Golden Ticket still works.

Microsoft asks for at least 10 hours between the two resets, the default maximum ticket lifetime, so that legitimate tickets issued under the old key expire first.

**Q: Combining this article with the credential-protection one, why do LSA Protection and Credential Guard help against both persistence techniques, and what are their limits?**

Both techniques depend on privileged access to LSASS on the Domain Controller: the Skeleton Key patches LSASS directly, and obtaining the krbtgt hash typically means reading LSASS or abusing replication from a position of LSASS-level control.

LSA Protection (RunAsPPL) marks LSASS a Protected Process and blocks user-mode debugging and memory access, and Credential Guard moves the usable secrets into a VBS-isolated world so a memory dump yields nothing reusable. They therefore attack the shared precondition rather than each technique individually. Neither control is absolute:

- a signed kernel driver can bypass RunAsPPL;
- Credential Guard has hardware requirements and does not cover every secret or a keylogger;
- neither helps once the krbtgt hash has already been exfiltrated, at which point only rotating the key twice closes the Golden Ticket.

**Q: Are these techniques an initial attack vector?**

No. Both assume the attacker has already fully compromised a Domain Controller with SYSTEM-level privilege and the ability to read secrets or patch LSASS. They are persistence mechanisms used after a successful intrusion to keep access, not ways to break in. This is why prevention focuses earlier in the chain, on strong authentication, credential protection and limiting privileged-account exposure, so that an attacker never gains control of a Domain Controller in the first place.

## Gaps

The points below rest on the lecture alone, on general knowledge, or on sources the article cites without quoting, and are worth checking before relying on them.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| The source lecture (April 2021, Windows Server 2016-era domains) is course material with no public URL. | A reader cannot check the demonstrations or the Mimikatz syntax against the original. | Compare the commands with [MITRE ATT&CK T1558.001 - Golden Ticket](https://attack.mitre.org/techniques/T1558/001/) and the current Mimikatz documentation (no URL cited in the article). |
| The Metasploit commands `golden_ticket_create` and `kerberos_ticket_use` come from the 2021 lecture and have no cited source. | Module and command names change between Metasploit releases. | Check the current Metasploit documentation for the Kerberos ticket commands (no URL known in the article). |
| The Diamond and Sapphire ticket descriptions in "Modern note" cite no source. | They are the article's only description of detection-aware variants and shape the detection advice. | Verify both definitions against [MITRE ATT&CK T1558.001](https://attack.mitre.org/techniques/T1558/001/) and the tooling that introduced them. |
| The two-key krbtgt history and the double reset were not quoted from Microsoft, and the article does not say how long to wait between the two resets. Microsoft confirms that the krbtgt password history value is 2 and that the reset is done twice, and requires a wait of at least 10 hours between resets: the default maximum lifetime of user and service tickets, or longer if that policy was raised. The URL previously given for this row returns HTTP 404. | Resetting too early breaks legitimate tickets in the domain; not resetting twice leaves forged tickets valid. | [Microsoft Learn, AD Forest Recovery - Reset the krbtgt password](https://learn.microsoft.com/en-us/windows-server/identity/ad-ds/manage/forest-recovery-guide/ad-forest-recovery-reset-the-krbtgt-password) (updated 2025-09-15, accessed 2026-12-29). |
| The Kerberos anomaly list in "Detection and mitigation" (implausible lifetimes, Event ID 4769 with no preceding TGT request, RC4 in an AES domain) is introduced as "beyond the lecture" with no source. | These are the article's concrete detection rules. | Compare with the detection section of [MITRE ATT&CK T1558.001](https://attack.mitre.org/techniques/T1558/001/). |
| The claim that a signed kernel driver can still access LSASS under RunAsPPL is not quoted from a source. | It sets the limit of the main LSASS control. | Read [Microsoft Learn - Configure added LSA protection (RunAsPPL)](https://learn.microsoft.com/en-us/windows-server/security/credentials-protection-and-management/configuring-additional-lsa-protection). |
| The prerequisites were added in the December 2026 revision. Checked on 2026-12-29: the KDC runs on every domain controller and the TGT is traded for service tickets (Microsoft's Kerberos overview; ATT&CK T1558.001); the RC4-HMAC key is MD4 of the UTF-16LE password, which is the NT hash (RFC 4757, section 2), while AES keys come from PBKDF2 (RFC 3962, section 4); the Debug programs right lets a user attach to or open any process, even one they do not own; the PAC transports authorization data, group memberships included (MS-PAC, section 1); Mimikatz is a credential dumper (ATT&CK S0002) whose source is public; Event 4769 is "A Kerberos service ticket was requested". | Background stated as fact should match Microsoft's Kerberos documentation. | [Microsoft Learn, Kerberos authentication overview](https://learn.microsoft.com/en-us/windows-server/security/kerberos/kerberos-authentication-overview) (updated 2026-09-15, accessed 2026-12-29); [RFC 4757](https://datatracker.ietf.org/doc/html/rfc4757) (December 2006, accessed 2026-12-29); [RFC 3962](https://datatracker.ietf.org/doc/html/rfc3962) (February 2005, accessed 2026-12-29); [Microsoft Learn, Debug programs](https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-10/security/threat-protection/security-policy-settings/debug-programs) (2017-04-19, accessed 2026-12-29); [MS-PAC, Introduction](https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-pac/c38cc307-f3e6-4ed4-8c81-dc550d96223c) (undated, accessed 2026-12-29); [MITRE ATT&CK S0002 Mimikatz](https://attack.mitre.org/software/S0002/) (undated, accessed 2026-12-29); [Microsoft Learn, 4769(S, F) A Kerberos service ticket was requested](https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-10/security/threat-protection/auditing/event-4769) (2021-09-07, accessed 2026-12-29). |

## References

- [Microsoft - krbtgt account maintenance and reset](https://learn.microsoft.com/en-us/microsoft-identity-manager/pam/how-to-reset-the-krbtgt-account-password)
- [MITRE ATT&CK T1558.001 - Golden Ticket](https://attack.mitre.org/techniques/T1558/001/)
- [MITRE ATT&CK T1556.001 - Skeleton Key (Modify Authentication Process)](https://attack.mitre.org/techniques/T1556/001/)
- [Microsoft Learn - How Credential Guard works](https://learn.microsoft.com/en-us/windows/security/identity-protection/credential-guard/how-it-works)
- [Microsoft Learn - Configure added LSA protection (RunAsPPL)](https://learn.microsoft.com/en-us/windows-server/security/credentials-protection-and-management/configuring-additional-lsa-protection)
- *SOS 2021 - 05 Windows persistence*, JMB, HEIG-VD, April 2021 (source lecture)
- [Claude Code](https://claude.com/product/claude-code)

### Related articles

- [Three ATT&CK Techniques Behind the Ransomware Endgame - Service Stop, Disable or Modify Tools, and Indicator Blocking]({{site.url_complet}}/2026/09/09/mitre-attack-service-stop-impair-defenses/)
- [Four ATT&CK Techniques for Getting Into Accounts - Valid Accounts, Brute Force, Password Guessing and Password Spraying]({{site.url_complet}}/2026/09/09/mitre-attack-valid-accounts-brute-force/)
- [Mimikatz - afficher les logs]({{site.url_complet}}/2021/05/18/mimikatz-afficher-logs/)
