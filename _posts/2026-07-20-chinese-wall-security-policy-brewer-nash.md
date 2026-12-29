---
layout: post
title: The Chinese Wall Security Policy - Brewer and Nash Model
date:   2026-07-20
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: security
tags: security access-control chinese-wall brewer-nash bell-lapadula clark-wilson confidentiality
description: The Brewer and Nash Chinese Wall policy, a history-dependent access rule for conflicts of interest, its *-property and why Bell-LaPadula cannot express it.
image: /assets/article/securite/security-model/chinese-wall-security-policy-brewer-nash.png
isMath: true
---

Most early computer security theory was written for the military, where the question is how to stop classified information from leaking downward through a fixed lattice of clearances. The commercial world has a different problem. A market analyst who advises one oil company must never end up advising its direct competitor, yet nothing stops that same analyst from working with a bank in an unrelated sector. The constraint is not a static classification attached to the data; it is dynamic, and it depends on the history of what each person has already touched. The Brewer and Nash **Chinese Wall** policy, published at the 1989 IEEE Symposium on Security and Privacy, is the formal model of exactly this rule.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes the vocabulary of classic access-control models; these are the concepts it uses without explaining them.

- **Mandatory and discretionary access control.** Under discretionary access control the owner of an object decides who may access it; under mandatory access control a system-wide policy decides and no user can override it. The Chinese Wall policy combines the two, and [Advanced GNU/Linux Security - SECCOMP and Linux Security Modules (LSM)]({{site.url_complet}}/2026/06/29/linux-advanced-security-seccomp-lsm/) shows mandatory access control in a current kernel.
- **Access control matrix.** A table with one row per subject and one column per object, each cell listing the rights that subject holds on that object. The possession matrix $$N$$ of this article has the same shape but records past reads rather than rights.
- **Bell-LaPadula labels.** Each object carries a classification and a set of categories, and each subject a clearance and a need-to-know set; a subject may read an object only when its clearance and categories dominate the object's label. [Main Security Models - Overview]({{site.url_complet}}/2025/01/15/security-models-overview/) describes the model.
- **Bell-LaPadula's two rules.** The simple security property forbids reading up, and the \*-property forbids writing down, so information cannot flow from a higher level to a lower one. The Chinese Wall model reuses both names for rules of its own.
- **Clark-Wilson model.** A commercial integrity model in which users change constrained data only through certified transformation procedures, authorised by (user, program, object) access triples. The last section relates the Chinese Wall model to it.
- **Formal security model.** A policy written as axioms over a system state, from which theorems prove that every state reachable from a secure initial state stays secure. Brewer and Nash give such a model, with axioms A1 to A8 and theorems T1 to T4.

## Why a Commercial Policy Needs Its Own Model

Military security policy dominated computer security research through the 1980s. The seminal shift came from Clark and Wilson, who argued that commercial data processing has integrity and separation requirements just as demanding as the military's confidentiality requirements, but structurally different. The Chinese Wall policy sits inside that commercial family. It is, in Brewer and Nash's words, the code of practice a market analyst working for a financial institution must follow.

The scenario is concrete. An analyst providing corporate business services holds confidential, insider knowledge about the clients they advise. To advise a second corporation that competes with the first would let that insider knowledge leak sideways, from one client to its rival. That is precisely the abuse the policy must prevent. At the same time, the analyst must stay free to advise any number of corporations that do **not** compete with each other, and free to work on general, non-confidential market information.

Two features make this hard to express with the tools of the day:

- **Access is not a property of the data alone.** In Bell-LaPadula, whether a subject may read an object is fixed by the object's label and the subject's clearance. Under the Chinese Wall, whether the analyst may open a dataset depends on which datasets they have *already* opened. The same dataset is freely readable by one analyst and forbidden to another, purely because of history.
- **It combines free choice with mandatory control.** The analyst chooses freely which company to advise first. Once that choice is made, a mandatory rule closes off every competitor of that company. Neither a purely discretionary nor a purely mandatory model captures both halves at once.

In the United Kingdom this is not merely good manners. Brewer and Nash note that the UK Stock Exchange rules carried the force of law under the Financial Services Act 1986, so a correct implementation of the policy, whether by manual procedure or by computer, provided a legitimate legal defence against certain charges of insider dealing.

## The Data Model: Objects, Company Datasets, and Conflict Classes

The model organises all corporate information into a three-level hierarchy. Every rule that follows is stated in terms of these three levels, so they are worth fixing precisely.

- **Objects** are the individual items of information, each one concerning a single corporation. In Bell-LaPadula terms, an object is the file in which such an item is stored.
- **Company datasets** group together all the objects that concern the same corporation. Every object about "Oil Company A" lives in the Oil Company A dataset.
- **Conflict of interest classes** group together all the company datasets whose corporations are in competition. All the oil companies form one conflict class; all the banks form another.

Each object therefore carries a two-part security label. For an object $$o$$, write $$X(o)$$ for its conflict of interest class and $$Y(o)$$ for its company dataset. Brewer and Nash abbreviate these as $$x_j$$ and $$y_j$$ for object $$o_j$$. The hierarchy is captured by a single structural axiom.

$$
\begin{aligned}
Y(o_1) = Y(o_2) \;\Longrightarrow\; X(o_1) = X(o_2)
\end{aligned}
$$

In words: if two objects sit in the same company dataset, they necessarily sit in the same conflict of interest class. This is axiom **A1** in the paper's formal annex, and its contrapositive (Corollary 1) is just as useful: objects in different conflict classes must belong to different company datasets.

![Oil Company A and Oil Company B datasets inside one oil conflict class, and a Bank A dataset in a separate bank class, each dataset holding its objects]({{site.url_complet}}/assets/article/securite/security-model/chinese-wall-object-composition-concept.png)

A worked example fixes the vocabulary. Suppose a system holds information on Bank A, Oil Company A, and Oil Company B. There are three company datasets, one per corporation. There are two conflict of interest classes: one for banks, holding the Bank A dataset, and one for oil companies, holding both the Oil Company A and Oil Company B datasets. Bank A has no competitor in this example; the two oil companies conflict with each other.

## The Simple Security Rule

The core of the policy is a rule about what a subject may read. A *subject* is a user, or any program acting on their behalf. To decide access, the system must remember the full history of who has read what. The model records this in a boolean matrix $$N$$, indexed by (subject, object) pairs: $$N(u, o)$$ is true exactly when subject $$s_u$$ has, or has had, access to object $$o$$. A subject *possesses* an object once it has read it.

The **simple security rule** (axiom **A2**) grants a read request from subject $$s_u$$ for object $$o_r$$ if and only if, for every object $$o$$ the subject already possesses, one of two conditions holds:

- $$o_r$$ is in the **same company dataset** as $$o$$, so it lies inside a wall the subject is already within, or
- $$o_r$$ belongs to an **entirely different conflict of interest class** from $$o$$.

Written with the label functions, access to $$o_r$$ is granted iff for all objects $$o$$ the subject possesses,

$$
\begin{aligned}
X(o) \neq X(o_r) \;\;\text{or}\;\; Y(o) = Y(o_r).
\end{aligned}
$$

The first time any subject reads anything, $$N$$ is empty for that subject, so the request is trivially granted. Axioms **A3** and **A4** in the annex set the initially secure state and make the first access unconstrained. This is where freedom of choice comes in: a fresh analyst may open any dataset at all.

![Decision flow for a read request: a first access is granted, a target in a possessed dataset or in another conflict class is granted, a competitor in the same class is denied]({{site.url_complet}}/assets/article/securite/security-model/chinese-wall-access-decision-workflow.png)

The metaphor names itself once you trace a sequence. Say the analyst reads the Oil Company A dataset first. Later they request Bank A: granted, because banks and oil companies are different conflict classes. Later still they request Oil Company B: **denied**, because Oil Company B and the already-possessed Oil Company A are in the same conflict class but different datasets.

A wall has gone up between our analyst and Oil Company B. The wall's exact position was not fixed in advance; it formed around the first oil company the analyst happened to choose. The policy combines free choice and mandatory control: the analyst chose the side of the wall, but once chosen, the wall is mandatory.

## Three Theorems, One Staffing Consequence

From the simple security rule, Brewer and Nash prove three theorems. The first two prove that the formal rule enforces the informal metaphor.

- **Theorem T1.** Once a subject has accessed an object, the only other objects accessible to that subject lie within the same company dataset, or within a different conflict of interest class. There is no third option, which is the wall.
- **Theorem T2.** A subject can have access to at most one company dataset in each conflict of interest class. Having stepped inside one oil company, every other oil company is sealed off.

The third theorem is the pragmatic payoff, and it answers a question the metaphor alone does not: how many analysts does a firm need?

- **Theorem T3.** If a conflict of interest class $$X$$ contains $$X_y$$ company datasets, then the minimum number of subjects that will allow every object to be accessed by at least one subject is $$X_y$$.

The reasoning is a counting argument. By T2, no single subject can cover two datasets in the same conflict class, so covering all $$X_y$$ datasets of the largest class demands at least $$X_y$$ distinct subjects. Take the largest conflict class, the one with the most member company datasets, and its size $$L$$ is the answer: the firm needs at least $$L$$ analysts if every dataset is to be reachable by someone.

That is a floor, not a ceiling. In practice the number climbs. If two analysts happen to choose the same dataset, or if an Automobile class has five motor companies and five analysts each pick a *different* car maker, then the question of who is left free to advise Oil Company A becomes a live constraint. $$L$$ is the minimum staffing the policy can ever require, useful precisely because it is a hard lower bound.

## Sanitized Information and the *-Property

The simple security rule protects against *direct* reading across a wall. It does nothing about *indirect* flows, where information crosses the wall by being written into a dataset that a competitor's analyst can legitimately read. Bell-LaPadula met the same problem and answered it with a *-property; the Chinese Wall model needs its own.

Consider two analysts. User A has access to Oil Company A and Bank A. User B has access to Oil Company B and Bank A. Both legitimately share Bank A.

Now User A reads Oil Company A information and writes it into the Bank A dataset. User B, reading Bank A, can now see Oil Company A's secrets, even though the wall between Oil Company A and Oil Company B was never directly crossed. The simple security rule alone permits this leak.

![User A reads Oil Company A and writes it into the shared Bank A dataset, where User B reads it; the *-property denies that write]({{site.url_complet}}/assets/article/securite/security-model/chinese-wall-indirect-flow-workflow.png)

Before stating the fix, the model separates sensitive from *sanitized* data. Sanitization disguises a corporation's information so its origin can no longer be inferred, for example by aggregating it into general market statistics. The model reserves one distinguished company dataset, written $$y_0$$, to hold sanitized information relating to all corporations, and gives it its own distinguished conflict of interest class $$x_0$$. Axiom **A5** ties the two together: an object bears label $$y_0$$ if and only if it bears $$x_0$$. Everything outside $$y_0$$ is treated as sensitive and belonging to some particular corporation.

The **\*-property** (axiom **A6**) then restricts writing. A write by subject $$s_u$$ to object $$o_b$$ is permitted only if:

- the simple security rule already permits access to $$o_b$$, and
- there is no object $$o_a$$ that the subject can read which sits in a *different* company dataset and contains *unsanitized* information.

Formally, write access to $$o_b$$ is denied if there exists a readable $$o_a$$ with

$$
\begin{aligned}
Y(o_a) \neq Y(o_b) \;\;\text{and}\;\; Y(o_a) \neq y_0.
\end{aligned}
$$

The effect is proved as Theorem T4: the flow of unsanitized information is confined to its own company dataset, while sanitized information may flow freely throughout the system. In the earlier scenario, once the \*-property is in force, User A can no longer write Oil Company A's unsanitized data into Bank A, because User A can read Oil Company A, which is a different dataset holding unsanitized information. The leak is closed, but sanitized market summaries still move wherever they are needed.

## Why Bell-LaPadula Cannot Capture It

Much of the paper is devoted to a careful comparison with Bell-LaPadula (BLP), and the conclusion is negative: the Chinese Wall policy cannot be faithfully represented as a BLP model. This matters because BLP was the reference model of the era, and the natural instinct was to reduce every new policy to it.

The two models are described in parallel terms, both talking about the composition of objects and the rules for simple-security and \*-property access, which invites a translation. Brewer and Nash construct one. BLP labels each object with a `(class, category)` pair and each subject with a `(clearance, need-to-know)` pair. One can map each Chinese Wall $$(x, y)$$ label to a distinct BLP category, reserve one classification for sanitized data and another for unsanitized, and hand each subject a need-to-know set covering exactly the datasets they have accessed. Under that mapping the BLP simple-security and \*-property rules do reproduce the right accesses at a given instant.

The translation breaks on the two features from the start of the article:

- **BLP has no notion of history.** Suppose management suddenly needs User A to gain access to company dataset 8. In BLP you cannot simply extend User A's need-to-know, because you have no way to know for certain that User A never accessed dataset 2, a competitor of dataset 8. The Chinese Wall model carries exactly that history in its matrix $$N$$; BLP does not, so it cannot answer the question.
- **BLP cannot hold free choice and mandatory control together.** BLP works only if subjects are *not* free to choose which datasets they access; the need-to-know is assigned in advance. You can restore free choice by giving every subject need-to-know over all datasets, but then the mandatory separation is gone. So BLP can model the mandatory part or the free-choice part of the Chinese Wall policy, but not both at the same time.

Because the Chinese Wall policy requires both simultaneously, and BLP structurally cannot provide both, the Chinese Wall model must be regarded as distinct from BLP and significant in its own right. That is the paper's central claim, and it is the reason the model has a name of its own rather than being a footnote to BLP.

## Relation to Clark and Wilson

The paper closes by reconciling the model with Clark and Wilson's commercial integrity work. Their rule E2 controls access on the basis of relations of the form (user, program, object): a user may only touch an object through a program they are permitted to execute against it. A finer degree of control than BLP's, and the Chinese Wall model should be compatible with it to be practically useful.

To accommodate this, Brewer and Nash refine what *subject* means. Through most of the paper a subject can be read as a user. But treating a subject as a (user, process) pair would be wrong, because axiom A2 would then let a single user reach two datasets in the same conflict class simply by using two different processes, which is the very leak the wall exists to stop. So the refined model reads *subject* as the human user in all the axioms and theorems, and introduces processes separately.

Two extra axioms bolt Clark and Wilson's structure on without disturbing the theorems already proved:

- **A7.** A user may execute only certain named processes: the pair (user, process) must be in a permitted relation.
- **A8.** A process may access only certain objects, constrained by an added $$z$$ attribute on labels and on processes, with a process able to reach an object only when the object's $$z$$-component is within the process's permitted set.

With these, a process may access an object exactly when the user is allowed to execute that process *and* the Chinese Wall rules allow that user to access that object *and* the process is itself allowed to access it. The Chinese Wall model thus sits comfortably alongside Clark and Wilson rather than at odds with it.

## Conclusion

The Chinese Wall policy formalises a rule that predates computers: an advisor must not carry one client's secrets to that client's competitor. Its distinctive move is to make the read constraint depend on access history rather than on a fixed label, encoded in the possession matrix $$N$$ and enforced by the simple security rule. The \*-property then closes the indirect channel, confining unsanitized information to its own company dataset while letting sanitized data circulate. Three theorems tie the rules back to the metaphor and give a firm a concrete lower bound, $$L$$, on how many analysts it must employ.

The comparison with Bell-LaPadula sets the model apart. Because the policy requires both free choice and mandatory control at once, and BLP can supply only one of the two, the Chinese Wall model cannot be reduced to BLP; it is a separate commercial security model, compatible in turn with Clark and Wilson's access rules.

The diagram below relates these points: the rules that enforce the policy on one side, and the features that set the model apart from Bell-LaPadula and fit it to Clark and Wilson on the other.

![The conflict-of-interest policy is enforced by the history-based simple security rule and the *-property, which confine unsanitized data, and requires free choice with mandatory control, which Bell-LaPadula cannot supply]({{site.url_complet}}/assets/article/securite/security-model/chinese-wall-security-policy-brewer-nash-conclusion-concept.png)

The mindmap below summarises the whole model.

![Mindmap of the Chinese Wall policy covering its motivation, the data model, the access rules, theorems T1 to T4, sanitized data and the comparisons with Bell-LaPadula and Clark and Wilson]({{site.url_complet}}/assets/article/securite/security-model/chinese-wall-security-policy-brewer-nash.png)

## Annex

### Key Terms

The table defines the model's vocabulary, from the three levels of the data hierarchy to the two access rules and the model it is compared with.

| Term | Definition |
|------|------------|
| **Chinese Wall** | A commercial security policy that forbids a subject from accessing information about a corporation once it holds information about a competitor of that corporation. |
| **Object** | The smallest unit of information in the model, each item concerning exactly one corporation and stored in a file. |
| **Company dataset** | The group of all objects that concern the same corporation, written $$y$$ for a given object. |
| **Conflict of interest class** | The group of all company datasets whose corporations compete with each other, written $$x$$ for a given object. |
| **Subject** | A user, or a program acting on a user's behalf, whose access history determines what it may access next. |
| **Possession** | The relation, recorded in the matrix $$N$$, that a subject has read an object and now holds its information. |
| **Simple security rule** | Read is granted only if the target is in a dataset the subject already occupies, or in an entirely different conflict class (axiom A2). |
| **\*-property** | Write is permitted only when it cannot expose unsanitized information from one dataset into another (axiom A6). |
| **Sanitized information** | Data disguised so its corporate origin cannot be inferred, held in the distinguished dataset $$y_0$$ and free to flow anywhere. |
| **Bell-LaPadula** | The military confidentiality model with static `(class, category)` labels, shown unable to capture the history-dependent Chinese Wall policy. |

## Frequently Asked Questions

**Q: What are the three levels of the Chinese Wall data hierarchy?**

From the bottom up:

- **objects**: individual items of information, each about one corporation;
- **company datasets**: all objects concerning the same corporation;
- **conflict of interest classes**: all company datasets whose corporations compete.

Every object carries a label $$(x, y)$$ giving its conflict class and its company dataset, and axiom A1 ties them together: two objects in the same dataset are always in the same conflict class.

**Q: Why does the access decision depend on history rather than on the data's label alone?**

Because the policy protects against carrying one client's secrets to a competitor, and whether that risk exists depends entirely on what the subject has previously read. The same dataset is freely readable by a subject who has touched nothing conflicting and forbidden to a subject who has already entered a competitor's dataset.

The model records this history in the boolean possession matrix $$N(u, o)$$, and the simple security rule reads it on every request. A model with only static labels, such as Bell-LaPadula, has no place to store this history.

**Q: How does the simple security rule decide whether to grant a read?**

A read of object $$o_r$$ by subject $$s_u$$ is granted if and only if, for every object the subject already possesses, the target is either in the same company dataset, inside a wall the subject already occupies, or in an entirely different conflict of interest class.

If the target shares a conflict class with something already held but belongs to a different dataset, it is a competitor and access is denied. A subject's very first access is always granted, since it possesses nothing yet.

**Q: What does the \*-property add that the simple security rule misses, and why is it needed?**

The simple security rule blocks direct reads across a wall but not indirect flows. Two analysts can legitimately share a neutral dataset, say Bank A; if one writes a client's secrets into Bank A, the other reads them without ever directly crossing the wall.

The \*-property (axiom A6) closes this by forbidding a write whenever the subject can also read unsanitized information from a different dataset. Theorem T4 proves the result: unsanitized information stays confined to its own company dataset, while sanitized information flows freely.

**Q: Combining the theorems, why can Bell-LaPadula not represent the Chinese Wall policy?**

Two independent reasons, each rooted in the model's core features:

- **No access history.** Bell-LaPadula labels are static and carry no access history, so it cannot decide requests that depend on what a subject previously read, such as whether extending a need-to-know is safe.
- **Free choice and mandatory control at once.** The Chinese Wall policy lets the subject pick any first dataset and then seals all competitors. Bell-LaPadula can encode one or the other but not both, since granting free choice requires need-to-know over all datasets, which erases the mandatory separation.

Theorems T1 and T2 show the enforced separation is real and history-driven, which is what Bell-LaPadula cannot reproduce.

**Q: What is Theorem T3's practical meaning for a financial institution?**

Theorem T3 states that if the largest conflict of interest class contains $$L$$ company datasets, then at least $$L$$ subjects are required for every object to be accessible by someone, because by Theorem T2 no single subject can cover two datasets in the same class. It gives the firm a hard lower bound on analyst headcount.

The real number is usually higher, since analysts choosing the same or scattered datasets leave some datasets uncovered, but $$L$$ is the minimum the policy can ever demand.

## Gaps

The article follows the 1989 paper; the points below are left open by it, or rest on general knowledge, and should be checked before relying on the article.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The staffing paragraph after Theorem T3 (two analysts on the same dataset, five analysts on five car makers, then "who is left free to advise Oil Company A") does not spell out why the count rises above $$L$$. | Checked against the paper, the example drops its key step and names the wrong company. In the paper the five users each hold a different motor company "but *all* choose to access the same petroleum company, Oil Company-A", and the question is "who can access Oil Company-B?". Every one of the five is now walled off from Oil Company-B, so a sixth analyst is needed although $$L_y = 5$$. | [Brewer and Nash (1989)](https://www.cs.purdue.edu/homes/ninghui/readings/AccessControl/brewer_nash_89.pdf) (IEEE Symposium on Security and Privacy, 1989, accessed 2026-12-29), p. 208, the paragraph after T3. |
| The model labels sanitized data with $$y_0$$ but says nothing about who decides that information is sanitized, or how. | The \*-property is only as strong as that decision; wrongly sanitized data flows freely by design. | The sanitization discussion in [Brewer and Nash (1989)](https://www.cs.purdue.edu/homes/ninghui/readings/AccessControl/brewer_nash_89.pdf). |
| A consequence the article does not state: a subject who can read unsanitized objects in two company datasets cannot write to either, since each write finds a readable unsanitized object in the other dataset. | It shows how restrictive the \*-property is in practice; the consequence is derived from axiom A6 here, not quoted from the paper. | Axiom A6 and Theorem T4 in [Brewer and Nash (1989)](https://www.cs.purdue.edu/homes/ninghui/readings/AccessControl/brewer_nash_89.pdf). |
| The legal point (UK Stock Exchange rules with the force of law under the Financial Services Act 1986, a defence against insider dealing) is reported as the paper stated it in 1989. | The UK framework has changed since: the 1986 Act is listed as repealed, so the point is historical. | The paper's introduction; the [Financial Services Act 1986 on legislation.gov.uk](https://www.legislation.gov.uk/ukpga/1986/60/contents) (1986, accessed 2026-12-29), marked "(repealed)"; the current UK rules on information barriers (no URL opened). |
| The opening history (military policy dominating research through the 1980s, Clark and Wilson as the shift to commercial policy) has no citation of its own. | It frames the article's argument and may come from the paper's introduction or from general knowledge. | The introduction of [Brewer and Nash (1989)](https://www.cs.purdue.edu/homes/ninghui/readings/AccessControl/brewer_nash_89.pdf) and Clark and Wilson (1987). |
| Clark and Wilson (1987), Bell and LaPadula (1976) and McLean (1988) are listed without a URL, and McLean is never cited in the body. | The comparison sections rest on how the 1989 paper reads these works; what McLean contributes to the article is not stated. | The three works as listed in the References (no public URL known), and the place where the paper cites McLean. |
| The paper is linked from a university reading list, not from the publisher. | The copy may differ from the version in the symposium proceedings. | The IEEE Symposium on Security and Privacy 1989 proceedings version (no URL opened). |
| The prerequisite bullets (mandatory and discretionary access control, the access control matrix, Bell-LaPadula labels and rules, Clark-Wilson, formal security models) were written from general knowledge. | They are not drawn from the cited paper. | [Main Security Models - Overview]({{site.url_complet}}/2025/01/15/security-models-overview/) and the Bell-LaPadula and Clark-Wilson papers. |

## References

- [Brewer, D. F. C. and Nash, M. J. — The Chinese Wall Security Policy, IEEE Symposium on Security and Privacy, 1989](https://www.cs.purdue.edu/homes/ninghui/readings/AccessControl/brewer_nash_89.pdf)
- Clark, D. R. and Wilson, D. R. — A Comparison of Commercial and Military Computer Security Policies, IEEE Symposium on Security and Privacy, 1987
- Bell, D. E. and LaPadula, L. J. — Secure Computer Systems: Unified Exposition and Multics Interpretation, MTR-2997 Rev. 1, The MITRE Corporation, 1976
- McLean, J. — The Algebra of Security, IEEE Symposium on Security and Privacy, 1988

### Related articles

- [Main Security Models - Overview]({{site.url_complet}}/2025/01/15/security-models-overview/) (Bell-LaPadula, Biba, Clark-Wilson)
- [Advanced GNU/Linux Security - SECCOMP and Linux Security Modules (LSM)]({{site.url_complet}}/2026/06/29/linux-advanced-security-seccomp-lsm/)
