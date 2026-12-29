---
layout: post
title: Main Security Models - Overview
date: 2025-01-15
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: security tryhackme
tags: security threat Bell-LaPadula Clark-Wilson Biba tryhackme
description: "Bell-LaPadula, Biba and Clark-Wilson security models: the confidentiality and integrity rules each one enforces, with examples."
image: /assets/article/securite/security-model/security-models-mindmap.png
isMath: false
---

This article presents three foundational security models: **Bell-LaPadula**, **Biba**, and **Clark-Wilson**.

 It explains their core principles and applications, focusing on how each model addresses different aspects of security—confidentiality, integrity, and workflow enforcement. 

> Warning: this article is still in draft state and its content is still mainly taken from the documentation. Its content should become more personal later.
>
> This article was made with ChatGPT and the room [Security Principles](https://tryhackme.com/r/room/securityprinciples) by TryHackMe

There are many additional security models if you want to explore more. Examples include:

- Brewer and Nash model
- Goguen-Meseguer model
- Sutherland model
- Graham-Denning model
- Harrison-Ruzzo-Ullman model

[TOC]

## What you need to know first

The three models are formal access-control policies, and the article describes their rules with a vocabulary from access-control theory that it does not introduce.

- **Subjects and objects**: a subject is an active entity that requests access, such as a user or a process, and an object is a passive resource it accesses, such as a file or a record. Every rule in the article is a condition on whether a given subject may read or write a given object.
- **Security and integrity levels**: each subject and object carries a label taken from an ordered set, for example Unclassified < Confidential < Secret < Top Secret. A subject's label is its clearance and an object's label is its classification, and Bell-LaPadula and Biba decide access by comparing the two.
- **Mandatory and discretionary access control**: under mandatory access control, a system-wide policy decides access and the owner of an object cannot override it. Under discretionary access control, the owner grants permissions as they choose. The no-read-up and no-write-down rules are mandatory, while the discretionary property of Bell-LaPadula adds a discretionary layer on top; see [Advanced GNU/Linux Security - SECCOMP and Linux Security Modules (LSM)]({{site.url_complet}}/2026/06/29/linux-advanced-security-seccomp-lsm/).
- **Information flow**: reading moves information from an object to a subject, and writing moves it from a subject to an object. The models restrict the direction of these flows between levels: Bell-LaPadula stops secrets flowing down, Biba stops untrusted data flowing up.
- **State machine model**: Bell-LaPadula describes the system as a set of states and proves that every allowed transition keeps the system in a secure state. Clark-Wilson's "well-formed transactions" rely on the same idea of moving only from one valid state to another.

------

## The Three Models

### Bell-LaPadula Model (Confidentiality)

The Bell-LaPadula (BLP) model focuses on **confidentiality** and controlling access to classified information.

![Bell-LaPadula levels: a high-level actor may not write down and a low-level actor may not read up across the dotted level boundary]({{site.url_complet}}/assets/article/securite/security-model/security-models-bell-lapadula-model.drawio.png)

#### Key Principles

1. **Simple Security Property (no read-up, "ss-property"):**

   - A subject (user or process) at a lower security level cannot read data at a higher security level.
   - This prevents unauthorized access to confidential data above the authorized level.

2. ***-Security Property (no write-down):**

   - A subject at a higher security level cannot write data to a lower security level.
   - This ensures sensitive data is not leaked to less secure levels.

3. **Discretionary Security Property:**

   - Access controls can be defined and enforced to limit users' permissions further. 
   - This property uses an access matrix to allow read and write operations. An example access matrix is shown in the table below and used in conjunction with the first two properties.

   | Subjects  | Object A   | Object B  |
   | --------- | ---------- | --------- |
   | Subject 1 | Write      | No access |
   | Subject 2 | Read/Write | Read      |

#### Use Case:

Common in military or government systems where confidentiality and prevention of information leaks are paramount.

#### Conclusion and limitation

The first two properties can be summarized as “write up, read down.” Writing up means you can share confidential information with people of higher security clearance, and reading down means you can receive confidential information from people with lower security clearance.

There are certain limitations to the Bell-LaPadula model. For example, it was not designed to handle file-sharing.

References:

[YouTube - Mike Chapple - CertMike Explains The Bell LaPadula Model](https://www.youtube.com/watch?v=G1FWTfJsK6k)

------

### Biba Integrity Model

The Biba model emphasizes **data integrity**, ensuring that information is not improperly modified.

![Biba levels: a high-level actor may not read down and a low-level actor may not write up across the dotted level boundary]({{site.url_complet}}/assets/article/securite/security-model/security-models-biba-integrity-model.drawio.png)

#### Key Principles:

**Simple Integrity Property (no read-down):**

This principle prohibits subjects from reading information below their own integrity level.

- A subject cannot read data at a lower integrity level.

- This prevents contamination of high-integrity processes with low-integrity data.
- But why ? This information may be incorrect since it came from a lower level

**Integrity \*-Property (no write-up):**

- A subject cannot write data to a higher integrity level.
- This prevents low-integrity processes from corrupting high-integrity data.

#### Variants

Biba also includes the **low-water-mark principle** and **ring policy** for additional flexibility in enforcing integrity.

#### Use Case

Common in military, financial or healthcare systems, where decisions depend on accurate and reliable data.

#### Conclusion and limitation

These two properties can be summarized as “read up, write down.” This rule is in contrast with the Bell-LaPadula Model, and this should not be surprising as one is concerned with confidentiality while the other is with integrity.

Biba Model suffers from various limitations. One example is that it does not handle internal threats (insider threat).

#### References

[YouTube - Mike Chapple - CertMike Explains the Biba Integrity Model](https://www.youtube.com/watch?v=nfmwSGtyzV0)

------

### Clark-Wilson Model

The Clark-Wilson model enforces both **data integrity** and **well-formed transactions**, focusing on realistic business environments.

The Clark-Wilson Model also aims to achieve integrity by using the following concepts:

- **Constrained Data Item (CDI)**: This refers to the data type whose integrity we want to preserve.
- **Unconstrained Data Item (UDI)**: This refers to all data types beyond CDI, such as user and system input.
- **Transformation Procedures (TPs)**: These procedures are programmed operations, such as read and write, and should maintain the integrity of CDIs.
- **Integrity Verification Procedures (IVPs)**: These procedures check and ensure the validity of CDIs.

#### Key Principles

1. **Separation of Duties:**

Users are limited to specific roles, ensuring no single individual has unchecked control over sensitive data.

2. **Well-Formed Transactions:**

- Operations must follow specific steps to transition the system from one valid state to another.
- This ensures only authorized changes are made.

3. **Access Triple (Subject, Transformation Procedure, Object):**

- A subject, such as a user, can only access an object, such as data, through a transformation procedure: an authorized application or process.
- This prevents direct, unrestricted access to data.

4. **Auditability:**

Every action is logged to provide traceability and accountability.

#### Use Case

Often used in commercial systems (e.g., banking) to enforce proper workflows, prevent fraud, and ensure compliance with regulations.

Example:

The main goal is consistency among the various components of the system state

In a bank, the funds at the beginning of the day plus the funds deposited minus the funds withdrawn should equal funds on hand at the end of the day.

Reference: [cs.utexas.edu - lecture24-4up.pdf](https://www.cs.utexas.edu/~byoung/cs361/lecture24-4up.pdf)

See also [YouTube - Security Models Pt 3 Clark-Wilson, Brewer and Nash, Graham-Denning (CISSP Free by Skillset.com)](https://www.youtube.com/watch?v=4esHgEOmTqU)

------

## Summary Comparison

The table puts the three models side by side: the property each one protects, its main rules and where it is typically used.

| **Model**     | **Focus**                      | **Key Rules**                                  | **Use Case**                 |
| ------------- | ------------------------------ | ---------------------------------------------- | ---------------------------- |
| Bell-LaPadula | Confidentiality                | No read-up, no write-down                      | Military/Government systems  |
| Biba          | Integrity                      | No read-down, no write-up                      | Financial/Healthcare systems |
| Clark-Wilson  | Integrity + Business Workflows | Well-formed transactions, separation of duties | Business/Commercial systems  |

Each model addresses different security needs and is tailored to specific types of threats and environments.

### Schema

![The CIA goals mapped to models: confidentiality against unauthorised access leads to Bell-LaPadula, integrity against unauthorised changes to Biba and Clark-Wilson, business needs to Clark-Wilson]({{site.url_complet}}/assets/article/securite/security-model/security-models-summary.drawio.png)

## Conclusion

The three models answer different questions about who may read or change data, and the body establishes the following points:

- **Bell-LaPadula protects confidentiality.** The simple security property forbids reading up and the \*-security property forbids writing down, which the article summarises as "write up, read down"; the discretionary security property then restricts access further with an access matrix. It is used in military and government systems, and it was not designed to handle file-sharing.
- **Biba protects integrity with the mirror rules.** It forbids reading down, so that low-integrity data cannot contaminate a high-integrity process, and writing up, so that a low-integrity process cannot corrupt high-integrity data: "read up, write down". The low-water-mark principle and the ring policy are variants, and the model does not handle insider threats.
- **Clark-Wilson protects integrity through procedures rather than levels.** A subject reaches a constrained data item only through a transformation procedure (the access triple), integrity verification procedures check the CDIs, separation of duties limits each user to a role, and every action is logged. Its target is commercial systems such as banking, where the state must stay consistent from one valid state to the next.
- **The property to protect decides the model.** Confidentiality of classified data points to Bell-LaPadula, integrity of labelled data to Biba, and integrity of business workflows to Clark-Wilson.

The diagram summarises this choice: the property the policy protects, the model that enforces it, its rules and the limit or use the article gives for it.

![Decision diagram from the property to protect to the model: confidentiality to Bell-LaPadula and its limit on file-sharing, integrity of labelled data to Biba and its insider-threat limit, business workflows to Clark-Wilson]({{site.url_complet}}/assets/article/securite/security-model/security-models-overview-conclusion.png)

![Mindmap of the three security models covering Bell-LaPadula, Biba and Clark-Wilson, each with its focus, its rules or principles and an example use case]({{site.url_complet}}/assets/article/securite/security-model/security-models-mindmap.png)

## Annex

### Key Terms

The table defines the access-control vocabulary the article uses, from the general terms to the rules of each model.

| Term | Definition |
|------|------------|
| **Subject** | An active entity, such as a user or a process, that requests access to data. |
| **Object** | A passive resource, such as a file or a data item, that a subject reads or writes. |
| **Security level** | The label assigned to subjects and objects, a clearance or a classification, that the models compare to decide whether an access is allowed. |
| **Bell-LaPadula model (BLP)** | A model focused on confidentiality, used in military and government systems, that prevents classified information from leaking to lower levels. |
| **Simple Security Property** | The Bell-LaPadula rule "no read-up": a subject cannot read data at a higher security level than its own. |
| **\*-Security Property** | The Bell-LaPadula rule "no write-down": a subject at a higher level cannot write data to a lower level. |
| **Discretionary Security Property** | The Bell-LaPadula rule that adds an access matrix of allowed read and write operations on top of the two level-based properties. |
| **Access matrix** | A table with one row per subject and one column per object, whose cells list the operations each subject may perform on each object. |
| **Biba integrity model** | A model focused on integrity that prevents data from being improperly modified, summarised as "read up, write down". |
| **Simple Integrity Property** | The Biba rule "no read-down": a subject cannot read data at a lower integrity level, which could be incorrect. |
| **Integrity \*-Property** | The Biba rule "no write-up": a subject cannot write data to a higher integrity level. |
| **Clark-Wilson model** | An integrity model for commercial systems that enforces well-formed transactions, separation of duties and auditability. |
| **Constrained Data Item (CDI)** | In Clark-Wilson, data whose integrity the system must preserve. |
| **Unconstrained Data Item (UDI)** | In Clark-Wilson, any data outside the CDIs, such as user and system input. |
| **Transformation Procedure (TP)** | In Clark-Wilson, a programmed operation that is the only allowed way to modify CDIs and must maintain their integrity. |
| **Integrity Verification Procedure (IVP)** | In Clark-Wilson, a procedure that checks that the CDIs are valid. |
| **Access triple** | The Clark-Wilson rule that a subject reaches an object only through an authorised transformation procedure, written (subject, TP, object). |
| **Separation of duties** | The principle that restricts users to specific roles so that no single individual has unchecked control over sensitive data. |

## Frequently Asked Questions

**Q: What does the simple security property of Bell-LaPadula forbid?**

It forbids a subject from reading data at a higher security level than its own ("no read-up"). This keeps confidential data out of the hands of subjects whose clearance is below its classification.

**Q: Why are the Biba rules the opposite of the Bell-LaPadula rules?**

The two models protect different properties. Bell-LaPadula is concerned with confidentiality, so it stops information from flowing down: a subject reads down and writes up. Biba is concerned with integrity, so it stops information from flowing up: a subject does not read lower-integrity data, which may be incorrect, and does not write into higher-integrity data, which it could corrupt. The result is "read up, write down".

**Q: What does the discretionary security property add to the first two Bell-LaPadula properties?**

It adds an access matrix that lists, for each subject and object, the operations allowed. The matrix is used together with the level-based properties, so an access must satisfy both. In the article's example, Subject 1 may write Object A but has no access to Object B, while Subject 2 may read and write Object A and read Object B.

**Q: In the Clark-Wilson model, how does a user change a constrained data item?**

Only through a transformation procedure. The access triple (subject, TP, object) means that a user never modifies a CDI directly: an authorised application or process does it, and that procedure must keep the CDI valid. Integrity verification procedures check that the CDIs are valid, and every action is logged for traceability.

**Q: How does the bank example illustrate Clark-Wilson's goal?**

The model aims at consistency among the parts of the system state. In the bank, the funds at the start of the day plus the deposits minus the withdrawals must equal the funds on hand at the end of the day. A well-formed transaction moves the system from one valid state to another, so each deposit or withdrawal has to leave that equation true.

**Q: An organisation wants to stop secret reports from reaching unclassified staff, and to stop one clerk from controlling a payment from start to finish. Which models address each need?**

The two needs map to different models:

- Keeping secret reports away from unclassified staff is a confidentiality need. Bell-LaPadula covers it: unclassified staff cannot read up, and a subject cleared for secret data cannot write it down to a lower level.
- Preventing one clerk from having unchecked control over a payment is an integrity need in a business workflow. Clark-Wilson covers it with separation of duties, while transformation procedures and the audit log constrain and record each step.

## Gaps

The article was written from a TryHackMe room, three videos, a university lecture and ChatGPT, and the points below are open in those sources or were added from general knowledge.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The rule descriptions were drafted with ChatGPT and the TryHackMe room, not checked against the original papers of Bell and LaPadula, of Biba, and of Clark and Wilson ("A Comparison of Commercial and Military Computer Security Policies"). | A paraphrase from secondary sources can drift from the formal definition of a property. | The original papers and the [cs.utexas.edu lecture 24 slides](https://www.cs.utexas.edu/~byoung/cs361/lecture24-4up.pdf). The Clark-Wilson paper is David D. Clark and David R. Wilson, [A Comparison of Commercial and Military Computer Security Policies](https://doi.org/10.1109/SP.1987.10001), 1987 IEEE Symposium on Security and Privacy. |
| The statement that Bell-LaPadula "was not designed to handle file-sharing" carries no source and no explanation. | A reader cannot tell which part of the model causes the limitation. | [CertMike Explains The Bell LaPadula Model](https://www.youtube.com/watch?v=G1FWTfJsK6k) and the original Bell-LaPadula paper. |
| The claim that Biba "does not handle internal threats" is not explained. | The rules constrain flows between levels, and the article does not say why an insider at the right level escapes them. | [CertMike Explains the Biba Integrity Model](https://www.youtube.com/watch?v=nfmwSGtyzV0). |
| The low-water-mark principle and the ring policy are named as Biba variants but not described. | A reader cannot tell how they relax the strict rules. | Biba's original paper; no public URL is cited in the article. |
| The Clark-Wilson certification and enforcement rules, which turn the concepts (CDI, UDI, TP, IVP) into checkable requirements, are not covered. | Without them the model reads as a list of principles rather than a policy that can be audited. | The Clark and Wilson paper, whose Figure 1 summarises five certification rules (C1 to C5) and four enforcement rules (E1 to E4); the [cs.utexas.edu lecture 24 slides](https://www.cs.utexas.edu/~byoung/cs361/lecture24-4up.pdf) state C1 to C5 and E1 to E3, for example C3 "Assignment of TPs to users must satisfy separation of duty" and E2 "Users must only access CDIs by means of TPs for which they are authorized". |
| The use cases (military and government for Bell-LaPadula, financial and healthcare for Biba, banking for Clark-Wilson) are stated without an example of a deployed system. | A reader cannot check which real systems implement each model. | [TryHackMe - Security Principles](https://tryhackme.com/r/room/securityprinciples). |
| The prerequisites (subjects and objects, ordered levels, mandatory and discretionary access control, information flow, the state machine model) were written from general knowledge. | They frame every rule in the body and were not taken from a cited source. | A textbook chapter on access-control models, to check each bullet of "What you need to know first". |
| Five further models (Brewer and Nash, Goguen-Meseguer, Sutherland, Graham-Denning, Harrison-Ruzzo-Ullman) are listed but not described. | The overview stops at three models. | [The Chinese Wall Security Policy - Brewer and Nash Model]({{site.url_complet}}/2026/07/20/chinese-wall-security-policy-brewer-nash/) for the first one. |

## References

- ChatGPT with the inputs: *Explain these different models: Bell-LaPadula Model The Biba Integrity Model The Clark-Wilson Model*,  "Create a plantuml mindmap to summarize it"
- [TryHackMe - Security Principles](https://tryhackme.com/r/room/securityprinciples)
- Mike Chapple (YouTube):

  - [CertMike Explains the Biba Integrity Model](https://www.youtube.com/watch?v=nfmwSGtyzV0)
  - [The Bell LaPadula Model](https://www.youtube.com/watch?v=G1FWTfJsK6k)
- Skillset.com (YouTube): [Security Models Pt 3 Clark-Wilson, Brewer and Nash, Graham-Denning (CISSP Free by Skillset.com)](https://www.youtube.com/watch?v=4esHgEOmTqU)
- [cs.utexas.edu - lecture24-4up.pdf](https://www.cs.utexas.edu/~byoung/cs361/lecture24-4up.pdf)
- Cited in the Gaps table: David D. Clark and David R. Wilson, [A Comparison of Commercial and Military Computer Security Policies](https://doi.org/10.1109/SP.1987.10001), 1987 IEEE Symposium on Security and Privacy, April 1987, pp. 184-194, accessed 2026-12-29

### Related articles

- [The Chinese Wall Security Policy - Brewer and Nash Model]({{site.url_complet}}/2026/07/20/chinese-wall-security-policy-brewer-nash/)
- [Advanced GNU/Linux Security - SECCOMP and Linux Security Modules (LSM)]({{site.url_complet}}/2026/06/29/linux-advanced-security-seccomp-lsm/)
- [GNU/Linux Base Security Primitives - Authentication, Permissions, ACLs, Attributes, Capabilities]({{site.url_complet}}/2026/06/29/linux-base-security-primitives/)
