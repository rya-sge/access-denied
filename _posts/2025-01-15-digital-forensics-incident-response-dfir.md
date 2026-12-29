---
layout: post
title: Digital Forensics and Incident Response (DFIR) - Introduction
date:   2025-01-15
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: security tryhackme
tags: security threat incident-responder cybersecurity pyramid
description: "An introduction to Digital Forensics and Incident Response (DFIR): why it is needed, the NIST and SANS incident response steps, and the main forensic tools."
image: /assets/article/securite/dfir-sans-picerl.png
isMath: false
isMermaid: true
---

## Introduction

DFIR stands for **Digital Forensics and Incident Response**. This field covers the collection of forensic artifacts from digital devices such as computers, media devices, and smartphones to investigate an incident. 

This field helps Security Professionals identify:

- footprints left by an attacker when a security incident occurs
-  use them to determine the extent of compromise in an environment, 
- and restore the environment to the state it was before the incident occurred. 

> Warning: this article is still in draft state and its content is still mainly taken from the documentation. Its content should become more personal later.
>
> This article is based on the room [DFIR: An Introduction](https://tryhackme.com/r/room/introductoryroomdfirmodule) by TryHackMe

[TOC]

## What you need to know first

This introduction names several notions of security operations and forensics in passing, without defining them.

- **Forensic artifact**: a trace of activity left on a system, such as a log entry, a registry key, a file timestamp or a process in memory. DFIR collects and interprets these artifacts to reconstruct what an attacker did, and the tools listed below each extract a family of them.
- **Indicators of compromise (IoCs)**: observable signs that a system has been attacked, such as a malicious file hash, an IP address or a domain. The Identification step starts from such indicators; the site's [Pyramid of Pain]({{site.url_complet}}/2024/11/28/pyramid-of-pain/) article classifies them by how hard they are for an attacker to change.
- **False positive**: an alert raised for activity that turns out to be benign. Sifting false alarms from real incidents is one of the reasons for DFIR given below, and it happens during Identification.
- **Disk image and memory capture**: investigators work on copies of the evidence, a bit-for-bit image of a disk or a dump of a machine's RAM, rather than on the live system. Autopsy analyses the first and Volatility the second; the [disk image (dd) article]({{site.url_complet}}/2022/09/16/forensic-image-disk-dd/) shows how such an image is analysed.
- **Windows registry**: the hierarchical database in which Windows stores system and user configuration, and which also records traces of user and program activity. Eric Zimmerman's tools parse it alongside the file system.
- **Timeline analysis**: ordering the timestamps found in many artifacts into one chronology of events. KAPE and Zimmerman's tools help build such a timeline to establish the extent and timeframe of a breach.



## The need for DFIR

DFIR helps security professionals in various ways, some of which are summarized below:

- Finding evidence of attacker activity in the network and sifting false alarms from actual incidents.
- Robustly removing the attacker, so their foothold from the network no longer remains.
- Identifying the extent and timeframe of a breach. This helps in communicating with relevant stakeholders.
- Finding the loopholes that led to the breach. What needs to be changed to avoid the breach in the future?
- Understanding attacker behavior to pre-emptively block further intrusion attempts by the attacker.
- Sharing information about the attacker with the community.

-----

## Who performs DFIR?

As the name suggests, DFIR requires expertise in both Digital Forensics and Incident Response. Dividing these two fields this way, the following skillset is needed to become a DFIR professional:

- **Digital Forensics:** These professionals are experts in identifying forensic artifacts or evidence of human activity in digital devices. 
- **Incident Response:** Incident responders are experts in cybersecurity and leverage forensic information to identify the activity of interest from a security perspective. 

DFIR professionals know about Digital Forensics and cybersecurity and combine these domains to achieve their goals. Digital Forensics and Incident Response domains are often combined because they are highly interdependent. Incident Response leverages knowledge gained from Digital Forensics. Similarly, Digital Forensics takes its goals and scope from the Incident Response process, and the IR process defines the extent of forensic investigation.



------

## The Incident Response Process

In Security Operations, the prominent use of Digital Forensics is to perform Incident Response. This section presents the Incident Response process and how Digital Forensics helps in it.

Different organizations have published standardized methods to perform Incident Response. 

### NIST SP-800-61

NIST has defined a process in their [SP-800-61 Rev. 2 Incident Handling guide](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-61r2.pdf), which has the following steps:

1. Preparation
2. Detection and Analysis
3. Containment, Eradication, and Recovery
4. Post-incident Activity

This four-step lifecycle comes from Revision 2 (2012). [SP 800-61 Rev. 3](https://csrc.nist.gov/pubs/sp/800/61/r3/final), published in April 2025, supersedes it and places incident response within the NIST Cybersecurity Framework (CSF) 2.0. The SANS comparison below uses the Rev. 2 steps.

### SANS - Incident Handler's handbook (PICERL)

Similarly, SANS has published an [Incident Handler's handbook](https://www.sans.org/white-papers/33901/). The handbook defines the steps as follows:

1. Preparation
2. Identification
3. Containment
4. Eradication
5. Recovery
6. Lessons Learned

The steps defined by SANS are often summarized as the acronym PICERL, making them easy to remember. The steps specified by SANS and NIST cover the same activities, grouped differently. 

While NIST combines Containment, Eradication, and Recovery, SANS separates them into different steps. **Post-incident activity** and **Lessons learned** can be comparable, while **Identification** and **Detection and Analysis** have the same implications.

Now that we understand that the two processes are similar let's learn briefly what the different steps mean. We explain the PICERL steps as they are easier to remember by the acronym, but as described above, they cover the same activities as the steps defined by NIST.

![The six SANS incident response steps in sequence: Preparation, Identification, Containment, Eradication, Recovery and Lessons Learned]({{site.url_complet}}/assets/article/securite/dfir-sans-picerl.png)

1. **Preparation**: Before an incident happens, preparation needs to be done so that everyone is ready in case of an incident. Preparation includes having the required people, processes, and technology to prevent and respond to incidents.
2. **Identification**: An incident is identified through some indicators in the identification phase. These indicators are then analyzed for False Positives, documented, and communicated to the relevant stakeholders.
3. **Containment**: In this phase, the incident is contained, and efforts are made to limit its effects. There can be short-term and long-term fixes for containing the threat based on forensic analysis of the incident that will be a part of this phase.
4. **Eradication**: Next, the threat is eradicated from the network. It has to be ensured that a proper forensic analysis is performed and the threat is effectively contained before eradication. For example, if the entry point of the threat actor into the network is not plugged, the threat will not be effectively eradicated, and the actor can gain a foothold again.
5. **Recovery**: Once the threat is removed from the network, the services that had been disrupted are brought back as they were before the incident happened.
6. **Lessons Learned**: Finally, a review of the incident is performed, the incident is documented, and steps are taken based on the findings from the incident to make sure that the team is better prepared for the next time an incident occurs.



------

## DFIR Tools

The security industry has built several tools to help with the DFIR process. 

These tools help save valuable time and enhance the capabilities of security professionals.

### Eric Zimmerman's tools

Eric Zimmerman is a security researcher who has written a few tools to help perform forensic analysis on the Windows platform. These tools help the registry, file system, timeline, and many other analyses. 

To learn more about these tools, you can check out the [Windows Forensics 1](https://tryhackme.com/room/windowsforensics1) and [Windows Forensics 2](https://tryhackme.com/room/windowsforensics2) rooms, where these tools are discussed concerning the different artifacts found in the Windows Operating System.

#### KAPE

[Website](https://www.kroll.com/en/services/cyber-risk/incident-response-litigation-support/kroll-artifact-parser-extractor-kape)

Kroll Artifact Parser and Extractor (KAPE) is another beneficial tool by Eric Zimmerman. This tool automates the collection and parsing of forensic artifacts and can help create a timeline of events. 

You can learn more about Kape in the TryHackMe's [KAPE room](https://tryhackme.com/room/kape).

### Autopsy

[Website](https://www.autopsy.com)

Autopsy is an open-source forensics platform that helps analyze data from digital media like mobile devices, hard drives, and removable drives. Various plugins for autopsy speed up the forensic process and extract and present valuable information from the raw data sources. 

You can learn more about Autopsy in the TryHackMe's [Autopsy room](https://tryhackme.com/room/btautopsye0).

### Volatility

[Volatility](https://volatilityfoundation.org)

Volatility is a tool that helps perform memory analysis for memory captures from both Windows and Linux Operating Systems. It extracts information from the memory of a machine under investigation. 

You can learn more about Volatility in the [Volatility room](https://tryhackme.com/room/volatility).

### Redline

[Website](https://fireeye.market/apps/211364)

Redline is an incident response tool developed and freely distributed by FireEye. This tool can gather forensic data from a system and help with collected forensic information. 

You can learn more about Redline in the [Redline room](https://tryhackme.com/room/btredlinejoxr3d).

### Velociraptor

Velociraptor is an advanced endpoint-monitoring, forensics, and response platform. It is open-source.

You can learn more about Velociraptor in the [Velociraptor room](https://tryhackme.com/room/velociraptorhp).

## Conclusion

DFIR joins two interdependent fields to investigate a security incident and restore the environment, following a published incident response process and using tools that each extract one family of forensic artifacts.

- **Two fields, one goal.** Digital forensics identifies artifacts and evidence of human activity on digital devices; incident response uses that evidence to find the activity of interest, and in turn sets the goals and scope of the forensic investigation.
- **Two equivalent processes.** NIST SP 800-61 Rev. 2 defines four steps and the SANS handbook six (PICERL). They cover the same activities: NIST groups Containment, Eradication and Recovery into one step, Detection and Analysis corresponds to Identification, and Post-incident Activity to Lessons Learned. Rev. 3, published in April 2025, supersedes Rev. 2.
- **Forensics inside the process.** Containment fixes are based on the forensic analysis of the incident, and eradication only holds once the attacker's entry point is closed; otherwise the attacker can regain a foothold.
- **Tools by evidence type.** Eric Zimmerman's tools and KAPE cover Windows artifacts and timelines, Autopsy analyses disks and other media, Volatility analyses memory captures, and Redline and Velociraptor collect forensic data from endpoints.

The diagram summarises how the two fields feed each other, how the four NIST steps map onto the six SANS steps, and which tool covers which evidence:

```mermaid
flowchart LR
    DF["Digital forensics:<br/>artifacts and evidence"] -->|"evidence"| IR["Incident response"]
    IR -->|"goals and scope"| DF
    IR --> N1["NIST: Preparation"]
    IR --> N2["NIST: Detection and Analysis"]
    IR --> N3["NIST: Containment,<br/>Eradication and Recovery"]
    IR --> N4["NIST: Post-incident Activity"]
    N1 --> S1["SANS: Preparation"]
    N2 --> S2["SANS: Identification"]
    N3 --> S3["SANS: Containment"]
    N3 --> S4["SANS: Eradication"]
    N3 --> S5["SANS: Recovery"]
    N4 --> S6["SANS: Lessons Learned"]
    DF --> T1["Windows artifacts and timeline:<br/>Zimmerman's tools, KAPE"]
    DF --> T2["Disks and media: Autopsy<br/>Memory: Volatility"]
    DF --> T3["Endpoints: Redline, Velociraptor"]
```

The cover image of this article shows the six SANS steps in order:

![The six SANS incident response steps in sequence, from Preparation through Identification, Containment, Eradication and Recovery to Lessons Learned]({{site.url_complet}}/assets/article/securite/dfir-sans-picerl.png)

## Annex

### Key Terms

The table defines the terms of the article, from the field itself to the steps of the two processes and the tools.

| Term | Definition |
|------|------------|
| **DFIR** | Digital Forensics and Incident Response, the field that collects forensic artifacts from digital devices to investigate a security incident. |
| **Digital forensics** | The discipline of identifying forensic artifacts or evidence of human activity on digital devices. |
| **Incident response (IR)** | The process of handling a security incident, which uses forensic information to identify the activity of interest and remove the attacker. |
| **Forensic artifact** | A trace of activity on a computer, media device or smartphone that an investigator collects as evidence. |
| **NIST SP 800-61** | The NIST incident handling guide; Rev. 2 (2012), superseded by Rev. 3 in April 2025, defines four steps: Preparation, Detection and Analysis, Containment, Eradication and Recovery, and Post-incident Activity. |
| **PICERL** | The acronym of the six steps of the SANS Incident Handler's handbook: Preparation, Identification, Containment, Eradication, Recovery, Lessons Learned. |
| **Containment** | The step that limits the effects of an incident with short-term and long-term fixes based on forensic analysis. |
| **Eradication** | The step that removes the threat from the network, after making sure its entry point is closed so the attacker cannot regain a foothold. |
| **Lessons Learned** | The final step, a review and documentation of the incident so the team is better prepared for the next one; NIST calls it Post-incident Activity. |
| **KAPE** | Kroll Artifact Parser and Extractor, a tool by Eric Zimmerman that automates the collection and parsing of forensic artifacts and helps build a timeline. |
| **Autopsy** | An open-source forensics platform that analyses data from media such as hard drives, mobile devices and removable drives, extended by plugins. |
| **Volatility** | A memory analysis tool for memory captures of Windows and Linux systems. |
| **Velociraptor** | An open-source endpoint-monitoring, forensics and response platform. |

## Frequently Asked Questions

**Q: What does DFIR stand for, and which two fields does it require expertise in?**

Digital Forensics and Incident Response. It requires expertise in digital forensics, which identifies forensic artifacts and evidence of human activity on digital devices, and in incident response, which uses that information to identify the activity of interest from a security perspective.

**Q: Why are digital forensics and incident response usually combined?**

Because each depends on the other. Incident response relies on the knowledge gained from digital forensics, and digital forensics takes its goals and scope from the incident response process, which defines how far the forensic investigation goes.

**Q: At what stage of the incident response process are disrupted services brought back online as they were before the incident?**

Recovery. Once the threat has been removed from the network, the services that had been disrupted are brought back to their state before the incident.

**Q: At what stage is the threat evicted from the network after the forensic analysis, and what must be true before that step can succeed?**

Eradication. The forensic analysis must have been performed and the threat contained first; in particular, the attacker's entry point into the network must be closed, otherwise the attacker can gain a foothold again.

**Q: What is the NIST equivalent of the SANS step called "Lessons Learned"?**

Post-incident Activity. In both processes it is the final step: the incident is reviewed and documented, and the findings are used so that the team is better prepared for the next incident.

**Q: How do the four NIST steps map onto the six SANS steps?**

Preparation is the same in both. Detection and Analysis corresponds to Identification, and Post-incident Activity to Lessons Learned. NIST's third step, Containment, Eradication and Recovery, is split by SANS into three separate steps, which is why SANS has six steps and NIST four.

**Q: An investigator has a disk image and a memory capture of a compromised Windows machine. Which tools from the article fit each piece of evidence?**

The article assigns each tool to a family of evidence:

- **Disk image or other media:** Autopsy, an open-source platform for data from hard drives, mobile devices and removable drives.
- **Memory capture:** Volatility, which analyses memory captures from Windows and Linux systems.
- **Windows artifacts and timeline:** Eric Zimmerman's tools for the registry, the file system and timelines, with KAPE to automate the collection and parsing of the artifacts.

## Gaps

The article is an introduction drawn mainly from one TryHackMe room, so several points rest on that room or on general knowledge rather than on the primary documents.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| The text is still marked as a draft taken mainly from the TryHackMe room. | Wording and claims follow a training room rather than primary sources. | Compare with the room [DFIR: An Introduction](https://tryhackme.com/r/room/introductoryroomdfirmodule) and with the NIST and SANS documents themselves. |
| The NIST comparison uses the four steps of Rev. 2; how Rev. 3 organises incident response within CSF 2.0 is not described. | Rev. 2 is superseded, so a reader following current NIST guidance needs the Rev. 3 structure. | [NIST SP 800-61 Rev. 3](https://csrc.nist.gov/pubs/sp/800/61/r3/final). |
| The SANS step definitions are taken from the TryHackMe room, not checked against the handbook itself. | The handbook may define the steps with more detail or different scope. | The SANS [Incident Handler's handbook](https://www.sans.org/white-papers/33901/). |
| The prerequisite bullets (forensic artifact, indicators of compromise, false positive, disk image and memory capture, Windows registry, timeline analysis) come from general knowledge, not from a cited source. | They frame how the reader understands the rest of the article. | A forensics reference or the TryHackMe Windows Forensics rooms linked in the article. |
| The Redline entry links to a FireEye marketplace page whose current status was not checked. | A dead or moved page leaves the reader without the tool's source. | The link in the Redline section. |
| Velociraptor is described without a link to its project page. | The reader has only the TryHackMe room to find the tool. | The Velociraptor project's official page (no URL is cited in the article). |
| Each tool is described in one or two sentences, without the artifacts it parses or a worked example. | The article does not show how the tools are used in an investigation. | The TryHackMe rooms linked from each tool section. |

## References

### Incident response processes

- [TryHackMe, DFIR: An Introduction](https://tryhackme.com/r/room/introductoryroomdfirmodule), the room this article is based on
- [NIST SP 800-61 Rev. 2, Incident Handling Guide](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-61r2.pdf) — 2012
- [NIST SP 800-61 Rev. 3](https://csrc.nist.gov/pubs/sp/800/61/r3/final) — April 2025
- [SANS, Incident Handler's Handbook](https://www.sans.org/white-papers/33901/)

### Tools

- [KAPE, Kroll Artifact Parser and Extractor](https://www.kroll.com/en/services/cyber-risk/incident-response-litigation-support/kroll-artifact-parser-extractor-kape)
- [Autopsy](https://www.autopsy.com)
- [Volatility Foundation](https://volatilityfoundation.org)
- [Redline (FireEye marketplace)](https://fireeye.market/apps/211364)

### TryHackMe rooms

- [Windows Forensics 1](https://tryhackme.com/room/windowsforensics1) and [Windows Forensics 2](https://tryhackme.com/room/windowsforensics2)
- [KAPE](https://tryhackme.com/room/kape)
- [Autopsy](https://tryhackme.com/room/btautopsye0)
- [Volatility](https://tryhackme.com/room/volatility)
- [Redline](https://tryhackme.com/room/btredlinejoxr3d)
- [Velociraptor](https://tryhackme.com/room/velociraptorhp)

### Related articles

- [The Pyramid of Pain in Cybersecurity]({{site.url_complet}}/2024/11/28/pyramid-of-pain/)
- [Forensic analysis on a disk image (dd)]({{site.url_complet}}/2022/09/16/forensic-image-disk-dd/)
- [Three ATT&CK Techniques Behind the Ransomware Endgame - Service Stop, Disable or Modify Tools, and Indicator Blocking]({{site.url_complet}}/2026/09/09/mitre-attack-service-stop-impair-defenses/)
