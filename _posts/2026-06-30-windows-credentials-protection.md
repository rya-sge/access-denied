---
layout: post
title: "Windows Credentials Protection - LAPS, WDigest, LSA Protection, Credential Guard and Protected Users"
date:   2026-06-30
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: security network
tags: windows credentials laps wdigest lsass credential-guard protected-users active-directory hardening
series: windows-sos
series_order: 2
description: How Windows protects credentials at rest and in memory with LAPS, logon types, disabling WDigest, LSA Protection, Credential Guard and Protected Users.
image: /assets/article/securite/windows-credentials-protection/2026-06-30-windows-credentials-protection.png
isMath: false
---

The previous article on [Windows advanced authentication]({{site.url_complet}}/2026/06/30/windows-advanced-authentication/) showed how to replace passwords at the *front door* with hardware-backed keys, and ended on a blunt point: the credentials and tokens those logons produce are still exposed. This article is the defensive counterpart. It covers the controls that protect credentials *after* authentication, both at rest and in memory: password policy, the Local Administrator Password Solution (LAPS), logon types and where secrets get cached, disabling WDigest, LSA Protection, Credential Guard, and account-discipline controls such as the Protected Users group.

> **Source and currency note.** This article is based on the lecture *SOS 2021 - 06 Windows credentials protection* (JMB, HEIG-VD, May 2021), targeting Windows 10 / Server 2016-era domains. The mechanisms (RunAsPPL, VBS-based Credential Guard, Protected Users, LAPS) are still current, but defaults and packaging have changed: Credential Guard is enabled by default on many newer Windows 11 / Server SKUs, "Windows LAPS" is now built into the OS rather than an add-on, and Microsoft has begun deprecating NTLM. Treat version lists, registry specifics, and "available on" claims as a 2021 snapshot and verify against current Microsoft Learn docs before relying on them.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes a reader who knows what a Windows domain and a password hash are, and uses the following background without deriving it:

- **LSASS.** The Local Security Authority Subsystem Service is the Windows process that handles logons and keeps the credential material of logged-on users in its memory. Most of the controls below aim at what LSASS holds or at who can read it.
- **Credential dumping.** Tools such as Mimikatz read secrets out of LSASS memory on a compromised host, which requires administrative rights on that host. The stolen material is then reused on other machines.
- **NT hash and pass-the-hash.** Windows stores a hash of the password, the NT hash, and NTLM authentication accepts proof of knowledge of that hash. An attacker who steals the hash can therefore authenticate without the password (pass-the-hash).
- **Kerberos tickets and delegation.** In a domain, the Key Distribution Center issues a Ticket Granting Ticket (TGT) at logon and service tickets after it. Delegation lets a service act on a user's behalf towards other services, constrained to listed services or unconstrained.
- **Group Policy and Active Directory ACLs.** Group Policy pushes configuration from the domain to its member machines. Active Directory objects and attributes carry access control lists (ACLs) that decide which accounts can read or change them.
- **User mode, kernel mode and the hypervisor.** Ordinary processes, LSASS included, run in user mode; drivers run in kernel mode and can read any process's memory. A hypervisor sits below the operating system and can isolate memory even from its kernel, which is what Credential Guard relies on.

## Password policies

Credential protection starts before any memory or process hardening, with the strength of the secret itself. The lecture gives three axes.

- **Complexity.** Enforce a strong minimum: 10 characters for standard users, 12 for administrators, drawing from all character classes including symbols. Length dominates: as the password-strength curve in the source shows, the time to brute-force grows exponentially with length, far faster than with added character classes.
- **Usability.** Prefer **passphrases** to passwords. A multi-word phrase is both stronger (more entropy through length) and easier to remember than a short string of mixed symbols.
- **Scalability.** Use **password managers** to generate unique secrets and prevent reuse across services, which is what turns one breach into many.

These are policy controls. The rest of the article assumes a secret exists and focuses on stopping an attacker from stealing it.

## LAPS — unique local administrator passwords

Using the **same local administrator password on every machine** is one of the most damaging configurations in a Windows estate: compromise one host, recover the local admin hash, and that single credential unlocks every other machine through pass-the-hash. Lateral movement becomes trivial.

The **Local Administrator Password Solution (LAPS)** removes the shared secret:

- it sets a **different local administrator password on each domain member**, driven by Group Policy;
- it **renews** those passwords automatically on a schedule;
- it **stores** each password in **Active Directory**, protected by an **ACL** so that only eligible principals (typically the domain-admins group) can read it or trigger a reset.

The security gain is containment: recovering one machine's local admin password no longer helps against any other machine, because every password is unique and rotated.

## Logon types — where secrets get cached

Whether a password ends up cached in the LSASS process depends on **how** the user authenticated. Windows distinguishes several logon types, and only some of them store reusable credentials in memory.

| Logon type | Meaning | Caches credentials |
|-----------|---------|--------------------|
| 2 — Interactive | Logon at the physical keyboard | Yes |
| 3 — Network | Authenticating to the machine from another host over the network | **No** |
| 7 — Unlock | Unlocking a locked machine | Yes |
| 10 — Remote Interactive | Logon via Remote Desktop | Yes |
| 11 — Cached Interactive | Keyboard logon using cached domain credentials (MSCACHE) | Yes |

The practical rule follows from the table: **the interactive-style logon types 2, 7, 10 and 11 leave harvestable secrets in memory; network logon, type 3, does not.** Therefore, for administration and remote management, prefer tooling that uses **network logon**:

- Windows Management Instrumentation (WMI),
- PowerShell remoting (WinRM),
- Windows Admin Center.

Using these instead of an interactive RDP session means an administrator's credentials are not deposited in the target machine's LSASS, shrinking the loot available to an attacker who later compromises that host. Where a task cannot be done without an interactive logon, the in-memory hardening below applies.

## Disable WDigest

**WDigest** is a legacy authentication provider that offers single sign-on for HTTP digest authentication. To do so it needs the **cleartext password**, which it keeps in LSASS memory. That cleartext is a prime target for credential theft, and WDigest is rarely needed on modern systems.

In 2014 Microsoft added the ability to disable it through a registry value, **`UseLogonCredential`** (under the WDigest security provider key). The fix shipped as:

- **effective** on Windows 8.1, 10, Server 2012 R2 and 2016;
- **available but inactive** on Windows 8 and Server 2012;
- **backported but inactive** on Windows 7 and Server 2008 R2.

**Audit before you disable.** Turning off a provider that something still depends on causes outages, so confirm WDigest is unused first:

1. Enable the **"Audit Credential Validation"** advanced audit policy.
2. Create a collection rule on the Domain Controllers looking for security events with **Event ID 4776** where the first parameter contains `WDigest`.

If nothing matches, WDigest is unused and can be disabled safely; if something matches, migrate that service before changing the registry. The workflow below captures this audit-then-disable discipline.

![WDigest disable workflow: enable Audit Credential Validation, look for Event ID 4776 with WDigest on the domain controllers, migrate any service still using it, then set UseLogonCredential to 0]({{site.url_complet}}/assets/article/securite/windows-credentials-protection/wdigest-safe-disable-workflow.png)

## LSA Protection (RunAsPPL)

LSASS holds the secrets, so the next step is to make the process itself harder to read. **LSA Protection** runs LSASS as a **Protected Process**, which prevents non-protected processes from debugging it or reading its memory. Protected Process technology was originally built to stop key extraction for DRM and was repurposed here.

- Available on Windows 8.1, 10, Server 2012 R2 and 2016.
- Enabled by setting `RunAsPPL = 1` under `HKLM\SYSTEM\CurrentControlSet\Control\Lsa`.

**Limitation: it is bypassable.** Protected Process is a *user-mode* boundary. An attacker who can load a **signed kernel driver** can reach LSASS through raw kernel memory and disable `RunAsPPL`. Mimikatz ships exactly such a driver, **`mimidrv.sys`**, to defeat LSA Protection. The defensive value is therefore not absolute: it raises the bar to "must load a kernel driver", and loading a driver is a noisy event that can be **detected by monitoring** for it. LSA Protection buys detection and friction, not an impassable wall.

## Credential Guard

**Credential Guard** is the stronger answer to the same problem. Instead of merely protecting the LSASS process, it **moves the secrets out of the normal operating system entirely** using **Virtualization-Based Security (VBS)**.

The mechanism: the hypervisor creates a separate virtual trust level, an isolated environment with higher trust than the normal operating system, and runs an isolated LSA there. That isolated component is often called LSAIso. The ordinary LSA in the normal world becomes only an **interface** that asks the isolated component to use a secret on its behalf. NT hashes and Kerberos keys live inside the isolated world and never cross back into normal-world memory.

![Layers around the credentials in LSASS: WDigest disabled, LSA Protection around the process, and Credential Guard moving NT hashes and Kerberos keys into a VBS-isolated LSA]({{site.url_complet}}/assets/article/securite/windows-credentials-protection/credential-protection-layers-concept.png)

The consequence for an attacker is concrete: dumping LSASS in the normal world yields no reusable hash or ticket, because the usable secret is no longer there. The figure below shows the request path.

![Credential Guard request path: the normal-world LSA asks the isolated LSA in the virtual trust level to use a secret, and only the result comes back, never the hash or key]({{site.url_complet}}/assets/article/securite/windows-credentials-protection/credential-guard-vbs-workflow.png)

Credential Guard is enabled through Group Policy (under Device Guard). Its cost is real:

- a measurable **performance impact** from the virtualization layer;
- substantial **requirements**: UEFI firmware v2.3.1+, CPU virtualization extensions, a TPM (1.2 or 2.0), and a Windows **Enterprise / Education** edition.

It also protects only what it covers: it does not retrofit protection onto credentials cached before it was enabled, and it does not stop a keylogger capturing a password as the user types it.

## Privileged account discipline

Technical controls are undercut by sloppy account use. Domain administrator accounts should be reserved for the few tasks on a Domain Controller that need Domain Admin rights:

- promoting a member server to a Domain Controller,
- modifying the default and Domain Controller GPOs,
- logging on to a Domain Controller,
- changing forest or trust configuration,
- extending the AD schema,
- creating or deleting privileged accounts.

Everything else should use a **less privileged account**. The reasoning ties back to logon types: every time a domain-admin credential is used for an interactive logon on an ordinary workstation, it risks being cached in that machine's LSASS, where a local compromise can harvest it. Limiting where and how privileged accounts are used limits where their credentials can be stolen.

## Protected Users group

The **Protected Users** group (introduced with Windows Server 2012 R2) enforces this discipline for its members by **denying legacy, weak protocols and features**. Membership comes with strict limitations, which are the point of the group rather than side effects.

- **Kerberos only.** Members cannot authenticate with **NTLM**, **Digest Authentication**, or **CredSSP**. Single sign-on is disabled, so passwords are not cached.
- **Strong Kerberos ciphers only.** Kerberos will not use the weaker **DES** or **RC4**; the domain must be configured for **AES**.
- **No delegation.** The account cannot be delegated via Kerberos, constrained or unconstrained. Existing setups that relied on delegation may break.
- **Short TGT lifetime.** The default Ticket Granting Ticket lifetime is **4 hours** (configurable via Authentication Policy in the AD Administrative Center), after which the user must re-authenticate.

These restrictions cut off exactly the mechanisms credential-theft attacks abuse, namely NTLM hashes, RC4 Kerberos keys and delegation, which is why the group is a strong control for privileged accounts.

**It is not complete.** Protected Users cannot defend against everything: prior Windows versions do not enforce the protections, the restrictions can break legitimate legacy connections, and nothing here stops a **keylogger** from capturing a credential at the keyboard. It reduces the attack surface of privileged accounts; it does not eliminate it.

## Conclusion

Windows credential protection is defense in depth around one asset: the secret. Each control covers a different exposure:

- Policy makes the secret strong through length, passphrases and password managers.
- LAPS makes local admin secrets unique and disposable, so one theft does not cascade.
- Logon-type awareness and management tooling keep secrets out of remote machines' memory in the first place.
- Disabling WDigest removes a cleartext copy.
- LSA Protection raises the cost of reading LSASS, though a signed kernel driver bypasses it.
- Credential Guard moves the secrets into a VBS-isolated world where a normal-world memory dump finds nothing reusable.
- Account discipline and the Protected Users group limit where and how privileged credentials can be exposed.

Two boundaries are worth keeping in view. First, each layer has a defeat: RunAsPPL falls to a kernel driver, Credential Guard does not cover pre-existing caches or keyloggers, and Protected Users is unenforced on old systems. Second, these are protections for credentials that already exist on the host; they pair with the front-door controls (smartcards, Windows Hello, FIDO2) from the [companion article]({{site.url_complet}}/2026/06/30/windows-advanced-authentication/), and with token-theft defenses, to cover the whole authentication lifecycle rather than a single point in it.

The diagram summarises the controls grouped by what they do to the secret, the defeat the article gives for three of them, and how the set pairs with front-door controls.

![Summary: password policy, LAPS, network-logon tooling, disabling WDigest, LSA Protection, Credential Guard and Protected Users each protect the secret; a kernel driver, earlier caches, keyloggers and old Windows versions limit three of them]({{site.url_complet}}/assets/article/securite/windows-credentials-protection/2026-06-30-windows-credentials-protection-conclusion.png)

![Mindmap of Windows credential protection covering password hygiene, LAPS, logon types, WDigest, LSA Protection, Credential Guard, privileged accounts and Protected Users]({{site.url_complet}}/assets/article/securite/windows-credentials-protection/2026-06-30-windows-credentials-protection.png)

## Annex

### Key Terms

The table defines the terms the article uses, from the LSASS background to the individual Windows controls.

| Term | Definition |
|------|------------|
| **LSASS** | The Local Security Authority Subsystem Service, the process that handles logons and caches users' credential material in memory. |
| **Pass-the-hash** | Authenticating with a stolen NT hash instead of the password, which a shared local administrator password turns into lateral movement across every machine. |
| **LAPS** | The Local Administrator Password Solution, which sets a unique, automatically renewed local administrator password on each domain member and stores it in Active Directory behind an ACL. |
| **Logon type** | The Windows classification of how a user authenticated; types 2, 7, 10 and 11 cache reusable credentials in LSASS, while network logon, type 3, does not. |
| **MSCACHE** | The cached domain credentials that let a user log on at the keyboard (logon type 11) when no domain controller is reachable. |
| **WDigest** | A legacy authentication provider for HTTP digest single sign-on that keeps the cleartext password in LSASS memory. |
| **UseLogonCredential** | The registry value under the WDigest security provider key, added by Microsoft in 2014, that disables WDigest's cleartext caching. |
| **Event ID 4776** | The credential validation event that, with "Audit Credential Validation" enabled, shows on the domain controllers whether anything still authenticates through WDigest. |
| **LSA Protection (RunAsPPL)** | Running LSASS as a Protected Process, enabled with `RunAsPPL = 1`, so that non-protected processes cannot debug it or read its memory. |
| **Protected Process** | A user-mode protection originally built to stop key extraction for DRM; a signed kernel driver such as Mimikatz's `mimidrv.sys` can bypass it. |
| **Virtualization-Based Security (VBS)** | The use of the hypervisor to create a virtual trust level with higher trust than the normal operating system. |
| **Credential Guard** | The VBS-based control that runs an isolated LSA (LSAIso) holding NT hashes and Kerberos keys, so that a dump of the normal-world LSASS finds nothing reusable. |
| **Protected Users** | An Active Directory group, introduced with Windows Server 2012 R2, whose members are limited to Kerberos with AES, cannot be delegated and get a TGT that cannot be renewed beyond four hours, a limit they cannot change. |
| **Kerberos delegation** | A service acting on a user's behalf towards other services, constrained or unconstrained; Protected Users forbids both for its members. |
| **Kerberoasting** | An attack on the service tickets of service accounts, which Protected Users does not stop. |

## Frequently Asked Questions

**Q: What problem does LAPS solve, and how?**

LAPS solves the shared-local-administrator-password problem. When every machine uses the same local admin password, recovering it from one compromised host lets an attacker pass the hash to every other host. LAPS gives each domain member a unique local admin password, rotates it automatically through Group Policy, and stores it in Active Directory behind an ACL so only eligible principals can read or reset it. Compromising one machine then yields a password that works nowhere else.

**Q: Why does the logon type determine whether credentials can be stolen from a machine?**

Because only some logon types cache reusable credentials in LSASS. Logon types 2, 7, 10 and 11, which are interactive, unlock, remote-interactive (RDP) and cached-interactive, leave secrets in memory; a network logon, type 3, does not.

An attacker who compromises a host can only harvest what is cached there. Administering remote machines with network-logon tools such as WMI, PowerShell remoting or Windows Admin Center, instead of interactive RDP, therefore means the administrator's credentials are never deposited on the target in the first place.

**Q: What is WDigest, and why disable it?**

WDigest is a legacy provider that offers single sign-on for HTTP digest authentication. To produce digest responses it keeps the user's cleartext password in LSASS memory, which is an obvious theft target. It is rarely needed, so Microsoft added the `UseLogonCredential` registry value to disable it.

Before disabling it, enable "Audit Credential Validation" and watch for Event ID 4776 entries mentioning WDigest, to confirm nothing on the domain still depends on it: turning off a provider in use causes authentication failures.

**Q: How does Credential Guard differ from LSA Protection, and why is it stronger?**

LSA Protection (RunAsPPL) keeps LSASS in the normal operating system but marks it a Protected Process, blocking user-mode debugging and memory reads. It is a user-mode boundary, so a signed kernel driver such as Mimikatz's `mimidrv.sys` can bypass it by reaching kernel memory and disabling the flag.

Credential Guard instead uses Virtualization-Based Security to move the secrets into a hypervisor-isolated world; the normal-world LSA only holds an interface, and the hashes and Kerberos keys never return to normal-world memory. Dumping LSASS therefore yields nothing reusable, which is why it is the stronger control.

It costs some performance and has hardware and edition requirements: the lecture lists UEFI, virtualization extensions, a TPM and the Enterprise or Education edition. Microsoft's current page lists the TPM as recommended rather than required, and Credential Guard has been on by default since Windows 11 22H2 and Windows Server 2025 on devices that meet the requirements; on Windows Server the default covers domain-joined machines that are not domain controllers (see Gaps).

**Q: Combining several controls, an administrator enables RunAsPPL and Credential Guard and adds privileged accounts to Protected Users. Which credential-theft techniques are mitigated, and which still work?**

**Mitigated:**

- Dumping LSASS to recover hashes and Kerberos keys is defeated by Credential Guard, because the secrets are not in normal-world memory. RunAsPPL adds detection and friction even where Credential Guard is absent.
- Protected Users makes the domain controller refuse NTLM for its members, stops Digest, CredSSP and NTLM from caching their credentials on the device, removes offline sign-in, forbids DES/RC4 Kerberos and delegation, and caps the TGT at four hours. That cuts off pass-the-hash, overpass-the-hash with an RC4 key and delegation abuse for those accounts. It does not stop Kerberoasting, which targets the service tickets of service accounts, and Microsoft says never to add service or computer accounts to the group.

**Still working:**

- A keylogger capturing the password as it is typed is unaffected by any of these.
- Pre-existing cached credentials from before Credential Guard was enabled are not retroactively protected.
- Older Windows versions do not enforce Protected Users.
- A kernel-level attacker who can load a driver can still attack RunAsPPL where Credential Guard is not present.

The controls reduce the attack surface substantially but do not make a privileged credential unstealable.

**Q: Why are password policy and account discipline part of "credentials protection" alongside memory-hardening features?**

Because credential protection is defense in depth, not a single feature. Memory and process hardening, meaning disabling WDigest, RunAsPPL and Credential Guard, protects a secret that already exists on a host. It does nothing about a weak secret that is guessed offline, a reused secret exposed by another breach, or a privileged credential needlessly deposited on an ordinary workstation.

Strong passphrases, password managers, LAPS, restricting privileged-account use to Domain Controller tasks, and the Protected Users group address those gaps. Layered together, policy, account discipline and memory hardening cover more of the lifecycle than any one of them alone.

## Gaps

These points rest on the 2021 lecture alone, were added as background, or describe a state that has changed since; they are worth checking before relying on the article.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| Most of the article rests on the lecture *SOS 2021 - 06 Windows credentials protection* (HEIG-VD, May 2021), which targets Windows 10 and Server 2016 domains. | No public URL is known for the lecture, so a reader cannot check its wording, and the currency note already warns that defaults have changed. | Compare each control with the Microsoft Learn pages listed in References. |
| The password policy values (10 characters for users, 12 for administrators) and the password-strength curve come from the lecture, and the curve is not reproduced. | A reader cannot see the data behind "length dominates", and current guidance on length and composition may differ. | Compare with [NIST SP 800-63B-4, Authentication and Authenticator Management](https://pages.nist.gov/800-63-4/sp800-63b.html) (August 2025, accessed 2026-12-29), the password requirements; not compared in this revision. |
| The LAPS section describes the 2021 add-on (Group Policy, read access for domain admins), while the cited reference is the overview of Windows LAPS, which the currency note says is now built into the OS. | Storage location, permissions and rotation may differ between the two products. | Read [Microsoft Learn, Windows LAPS overview](https://learn.microsoft.com/en-us/windows-server/identity/laps/laps-overview) and check each statement of the LAPS section against it. |
| The logon-type table and the advice to prefer WMI, PowerShell remoting and Windows Admin Center are sourced to the lecture only. | Some remote-management configurations may still leave reusable credentials on the target, which would weaken the advice. | Check Microsoft's documentation of which administrative tools and logon types leave reusable credentials (no URL opened for this article). |
| The version lists for WDigest's `UseLogonCredential` and for RunAsPPL stop at Windows 10 and Server 2016. | A reader on Windows 11 or a newer Server release does not learn the current default. | Read the [WDigest security advisory](https://support.microsoft.com/en-us/topic/microsoft-security-advisory-update-to-improve-credentials-protection-and-management-may-13-2014-93434251-04ac-b7f3-52aa-9f951c14b649) and [Microsoft Learn, Configure added LSA protection](https://learn.microsoft.com/en-us/windows-server/security/credentials-protection-and-management/configuring-additional-lsa-protection). |
| The body lists a TPM (1.2 or 2.0) among Credential Guard's requirements; Microsoft's current overview lists the TPM as recommended, not required, for its binding to hardware. The editions that support it are Enterprise and Education. Default enablement is confirmed: Windows 11 22H2 and later, and Windows Server 2025 on domain-joined machines that are not domain controllers, when the device meets the requirements and is not configured to disable it. | Requirements and defaults decide whether the control is already on in a given estate. | [Microsoft Learn, Credential Guard overview](https://learn.microsoft.com/en-us/windows/security/identity-protection/credential-guard/) (updated 2026-04-27, accessed 2026-12-29) and [How Credential Guard works](https://learn.microsoft.com/en-us/windows/security/identity-protection/credential-guard/how-it-works) (undated, accessed 2026-12-29). |
| The bypass of RunAsPPL with `mimidrv.sys`, and the claim that a driver load can be detected by monitoring, cite no source or detection rule. | Defenders need the specific event or telemetry to act on the claim. | Check the Mimikatz project's documentation of `mimidrv.sys` and Microsoft's guidance on auditing driver loads (neither opened for this article). |
| The Protected Users limits were not tied to a passage. Checked on 2026-12-29: hosts must run Windows 10 or 11 or Windows Server 2012 R2 or later, and the domain functional level must be Windows Server 2012 R2 or later; the TGT cannot be renewed beyond its initial four hours (240 minutes, not configurable); Microsoft says never to add service or computer accounts. The URL in the References now returns HTTP 404; the page has moved. | Which client and domain controller versions enforce the protections decides whether membership has any effect. | [Microsoft Learn, Protected Users security group in Windows Server](https://learn.microsoft.com/en-us/windows-server/security/credentials-protection-and-management/protected-users-security-group) (updated 2026-02-16, accessed 2026-12-29). |
| The prerequisites were added in the December 2026 revision, not from the lecture. Checked on 2026-12-29: LSASS holds logged-on users' credential material, which an administrator or SYSTEM can harvest (ATT&CK T1003.001); pass-the-hash (T1550.002); cached domain credentials serve when no domain controller is available (T1003.005); Kerberos delegation (Microsoft's Kerberos overview); LAPS policy through Group Policy and passwords in AD behind ACLs (Windows LAPS overview); Credential Guard's isolated LSA under VBS (Credential Guard overview). The user-mode and kernel-mode sentence was not checked against a Microsoft page. | Background that is wrong would mislead the reader before the body starts. | [MITRE ATT&CK T1003.001](https://attack.mitre.org/techniques/T1003/001/), [T1003.005](https://attack.mitre.org/techniques/T1003/005/) and [T1550.002](https://attack.mitre.org/techniques/T1550/002/) (undated, accessed 2026-12-29); [Microsoft Learn, Kerberos authentication overview](https://learn.microsoft.com/en-us/windows-server/security/kerberos/kerberos-authentication-overview) (updated 2026-09-15, accessed 2026-12-29); [Windows LAPS overview](https://learn.microsoft.com/en-us/windows-server/identity/laps/laps-overview) (updated 2026-09-14, accessed 2026-12-29); [Credential Guard overview](https://learn.microsoft.com/en-us/windows/security/identity-protection/credential-guard/) (updated 2026-04-27, accessed 2026-12-29). |

## References

- [Microsoft Learn - Windows LAPS overview](https://learn.microsoft.com/en-us/windows-server/identity/laps/laps-overview)
- [Microsoft Learn - Configure added LSA protection (RunAsPPL)](https://learn.microsoft.com/en-us/windows-server/security/credentials-protection-and-management/configuring-additional-lsa-protection)
- [Microsoft Learn - How Credential Guard works](https://learn.microsoft.com/en-us/windows/security/identity-protection/credential-guard/how-it-works)
- [Microsoft Learn - Protected Users security group](https://learn.microsoft.com/en-us/windows-server/identity/ad-ds/manage/understand-protected-users-group)
- [Microsoft - Mitigating Pass-the-Hash and credential theft (WDigest UseLogonCredential)](https://support.microsoft.com/en-us/topic/microsoft-security-advisory-update-to-improve-credentials-protection-and-management-may-13-2014-93434251-04ac-b7f3-52aa-9f951c14b649)
- [Microsoft - The evolution of Windows authentication (NTLM deprecation)](https://techcommunity.microsoft.com/blog/windows-itpro-blog/the-evolution-of-windows-authentication/4015650)
- *SOS 2021 - 06 Windows credentials protection*, JMB, HEIG-VD, May 2021 (source lecture)
- [Claude Code](https://claude.com/product/claude-code)

### Related articles

- [Four ATT&CK Techniques for Getting Into Accounts - Valid Accounts, Brute Force, Password Guessing and Password Spraying]({{site.url_complet}}/2026/09/09/mitre-attack-valid-accounts-brute-force/)
- [Mimikatz - afficher les logs]({{site.url_complet}}/2021/05/18/mimikatz-afficher-logs/)
- [Recover your passwords with Hashcat]({{site.url_complet}}/2022/11/13/hashcat-summary/)
