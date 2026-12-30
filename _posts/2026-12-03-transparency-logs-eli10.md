---
layout: post
title: "Transparency Logs Explained Like I'm Ten — How a Public Notebook Makes Cheating Hard to Hide"
date:   2026-12-03
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: cryptography security eli10
tags: merkle-tree certificate supply-chain transparency-log analogy
description: A plain-language guide to transparency logs, with a public notebook, a tree of fingerprints, receipts, growth proofs and witnesses who catch a cheating keeper.
image: /assets/article/cryptographie/merkle-tree/2026-12-03-transparency-logs-eli10-mindmap.png
isMath: false
---

Imagine a town office that hands out ID cards for shops. One day it makes a mistake and gives a stranger an ID card with the name of your bakery on it. With that card, the stranger can pretend to be your bakery. How would you ever find out? The office will not tell you, because it does not know it made a mistake.

Websites have exactly this problem, and so do apps you download. The answer computer scientists found is a public notebook that lists every card ever handed out, built so that the notebook keeper cannot cheat without getting caught.

This article explains that notebook for curious readers of any age. Its more technical companion piece on this site is [How Certificate Transparency and Sigstore Keep a Log Honest]({{site.url_complet}}/2026/12/02/certificate-transparency-sigstore-log-honesty/).

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## Why would anyone want a public notebook?

When you visit a website, your browser (the app you use to visit websites) checks the website's ID card. That card proves "this is the bakery's website". Special offices hand out these cards. Every browser in the world trusts them.

Now and then an office makes a mistake, or a thief tricks it. Then a wrong card exists, and every browser believes it. The bakery cannot see the wrong card, because it was given to someone else.

So we ask every office to write each card it hands out into a public notebook. Anyone can read the notebook. The bakery reads it now and then, looks for its own name, and spots a card it never asked for.

This works because the rules say a card that is not in the notebook does not count, so a careful browser refuses it. Whoever holds a wrong card has to let it be written where the bakery can see it. The notebook does not stop the mistake. It makes the mistake visible.

The same trick works for apps. A programmer marks each new version of an app with a personal stamp, so that people know who made it. The stamp goes into a public notebook too. If a thief steals the programmer's stamp and stamps a bad version, a checker that trusts only stamps found in the notebook forces the thief to write that stamp there. Then the programmer spots a stamp it never made.

> **The grown-up name.** The ID card is a **certificate**, and the office is a **certificate authority** (a company that browsers trust to hand out certificates). The public notebook is a **transparency log**. For website certificates the system is called **Certificate Transparency**. For signatures on software, one well-known log is **Rekor**, part of a project called **Sigstore**.

## Who keeps the notebook honest?

Here is the catch. Someone has to keep the notebook. That keeper could cheat too. It could rub out a page, change a page, or quietly show different notebooks to different people.

The clever part of the design is this: nobody should have to take the keeper's word without checking it. Instead, the notebook is built so that cheating leaves a trace that people can check. We do not ask "is the keeper honest?" We ask "would we notice if it lied?"

Here are the people in this story. They keep the same names all the way through:

- the **card office**, which hands out ID cards;
- the **keeper**, who writes every card into the public notebook;
- the **bakery**, which reads the notebook to look for cards with its name;
- the **visitor**, whose computer runs a **checker** (a small program that checks the notebook before trusting a card);
- the **witnesses**, helpers who keep an eye on the keeper (they come in later).

To make cheating visible, the notebook needs five tools:

1. a way to squeeze the whole notebook into one short code;
2. a receipt that proves one page is inside;
3. a proof that the notebook only ever grew;
4. a stamp on that short code, so the keeper cannot deny it;
5. witnesses who compare what different people were shown.

Between tools 4 and 5, one section shows a trick that someone can stop only by comparing notebooks. Witnesses are the main helpers for that.

> **The grown-up name.** A log that can only grow, and never change its past, is called **append-only**. The keeper is the log's **operator**, and the companion article sums up the design in one line: the log is trusted "to be caught, not to be honest".

## How do you squeeze a whole notebook into one short code?

Think of a fingerprint machine for paper. You feed it a page, and it prints a short code, always 64 letters and digits long. Feed it the same page again and you get the same code. Change a single letter on the page, and the code comes out completely different.

Nobody knows how to write two different pages that get the same code. People have tried very hard for many years.

Now we build a tree of codes. Each page gets its fingerprint. Then we take the fingerprints two at a time: we write the two codes side by side on a new slip of paper and feed that slip to the machine. We keep pairing until only one code is left at the top. That top code stands for the whole notebook: change any page, and the top code changes too.

There is one small safety rule. Before fingerprinting a page, the machine writes a little "page" mark in front of it. Before fingerprinting a pair, it writes a "pair" mark instead. That way, nobody can pass off a pair of codes as if it were a page. Without the marks, a cheater could point at a slip with two codes on it, say "this is a page of the notebook", and prove a page that was never written.

Here is a notebook with seven pages. The left half always gets the biggest group of 1, 2, 4, 8 (and so on) pages that is smaller than the whole notebook. With seven pages, that is pages 1 to 4, so pages 5 to 7 make the right half. Page 7 has no partner, so it waits one level higher until it can be paired with the code for pages 5 and 6. The picture in the next section shows this tree.

> **The grown-up name.** The fingerprint machine is a **hash function**, here **SHA-256**, which gives a 256-bit code written as 64 hexadecimal characters. Hexadecimal means counting with 16 symbols, 0 to 9 and a to f. The tree of codes is a **Merkle tree**, its top code is the **root**, and the pages are **leaves**. The "page" and "pair" marks are the bytes `0x00` and `0x01` that the standard **RFC 9162** puts in front of a leaf and of a pair of children; this trick is called **domain separation**.

## How do you prove that one page is inside?

Say you want to prove that page 4 is in the notebook, without handing over all seven pages. The keeper gives you a receipt with just three codes:

1. the code of page 3, its partner;
2. the code that stands for pages 1 and 2 together;
3. the code that stands for pages 5, 6 and 7 together.

You fingerprint page 4 yourself. You pair it with the code of page 3 and fingerprint the pair. You pair the result with the code for pages 1 and 2. Finally, you pair that with the code for pages 5 to 7.

Then you compare the result with the top code the keeper published. A later section explains why you can trust that top code. If they match, page 4 is in the notebook, exactly as you have it. To cheat, the keeper would have to find codes that make the machine print the same top code for a different page, and nobody knows how to do that.

![A tree of fingerprints for a notebook of seven pages: each page has a code, pairs of codes are combined upwards, and the single top code stands for the whole notebook. The receipt for page 4: the three yellow codes come with the receipt, the purple ones you compute, the light ones are not needed]({{site.url_complet}}/assets/article/cryptographie/merkle-tree/transparency-logs-eli10-tree-concept.png)

The receipt stays short even for a giant notebook. Seven pages need three codes. A notebook of a billion pages needs about thirty.

> **The grown-up name.** The receipt is an **inclusion proof** (also called an audit path). It contains the sibling codes on the way from the leaf to the root. Each step up halves the notebook, which is why a billion pages need only about thirty codes. In the companion article and in RFC 9162's own example, the three codes are called `c`, `g` and `l` (the small letters in the picture), and page 4 is entry `d3`, because computers count from zero.

## How do you prove that the notebook only grew?

Yesterday the notebook had 4 pages, and you wrote down its top code. Today it has 7 pages and a new top code. Did the keeper only add pages 5, 6 and 7? Or did it also secretly change page 2?

The keeper can prove it only added pages. It hands you a few codes that let you rebuild both top codes: yesterday's and today's. If both come out right, the first 4 pages are untouched.

In our example the proof is tiny. Yesterday's 4 pages are exactly the left half of today's tree. So you only need one extra code, the one for pages 5 to 7. You pair yesterday's top code with it, and you should get today's top code.

```
Yesterday (4 pages)            Today (7 pages)

  [top code A]                     [top code B]
   /        \                     /            \
 [1,2]    [3,4]            [top code A]     [5,6,7]  <- the one extra code
                            (same as before)
```

If the keeper had changed page 2, yesterday's top code could not be rebuilt from today's pages. To fake a proof, the keeper would again have to find codes that make the machine print a top code it already printed for different pages, and nobody knows how to do that. So the keeper would be stuck.

> **The grown-up name.** This growth proof is a **consistency proof**. It shows that the tree of size m is a **prefix** (the first part, unchanged) of the tree of size n. From size 4 to size 7 it is the single code `l`.

## What is a signed top code?

A top code on a scrap of paper does not prove much. Anyone could have written it. So the keeper marks it with its own stamp, the same kind of stamp the programmer used, which only the keeper owns and anyone can check.

The signed note says three things: the notebook's name, how many pages it has, and the top code. The keeper also follows one strict rule: it never signs two notes that cannot be joined by a growth proof.

That rule turns the stamp into a trap. If someone ever holds two signed notes from the same keeper, and no growth proof joins them, the keeper broke its own rule. The proof of cheating carries the keeper's own stamp.

> **The grown-up name.** The stamp is a **digital signature**, and the signed note is a **checkpoint** (in Certificate Transparency, a **signed tree head**, which also carries a timestamp). The rule comes from the C2SP specification `tlog-checkpoint`: a log "MUST NOT sign any checkpoint which is inconsistent with any checkpoint it previously signed".

## What if the keeper shows two different notebooks?

Here is the sneakiest trick. The keeper writes two notebooks. Notebook A is the honest one, and it shows it to almost everybody, including the bakery. Notebook B also lists the stranger's fake bakery card, and the keeper shows it to only one person, the victim: a visitor who lands on the stranger's fake bakery website.

The bakery reads notebook A and finds nothing wrong. The victim's checker reads notebook B, finds the fake card listed, and trusts it. The victim is fooled, and nobody who could spot the fake card ever sees it.

![The two-notebook trick: the keeper shows honest notebook A to the bakery and the witnesses, and notebook B, which lists the fake bakery card, only to the victim; no growth proof joins the two notebooks]({{site.url_complet}}/assets/article/cryptographie/merkle-tree/transparency-logs-eli10-split-view.png)

Each notebook, on its own, passes every check. Its receipts are right and its growth proofs are right. The victim cannot tell, by looking only at notebook B, that everybody else sees notebook A.

There is a first line of defence. A careful checker remembers the last top code it trusted. It accepts a new top code only if a growth proof joins the two. So once the victim's checker has seen notebook B, the keeper must keep showing it notebook B, forever. If the victim is ever shown notebook A, the top code of notebook A will not join the last one the checker trusted, and the checker raises the alarm.

That defence locks the keeper into its lie, but it does not catch the lie. To catch it, someone has to compare what the victim was shown with what everybody else was shown.

> **The grown-up name.** Showing different notebooks to different people is a **split view** (also called a **fork**). The careful checker comes from Russ Cox's article *Transparent Logs for Skeptical Clients*: a server that lies to a victim "must keep up the lie, forever serving an alternate log containing the lie".

## How do witnesses stop the trick?

The main helpers for the comparing are **witnesses**. A witness is a helper, run by someone other than the keeper, who keeps a copy of the last top code it agreed with. When the keeper brings a new top code, it must also bring a growth proof from the top code the witness stamped last. If the proof works, the witness adds its own stamp. If not, it refuses.

A checker can then demand stamps from enough witnesses before it trusts a top code. Here is one possible rule, made up for this article: two of three witnesses from one group, and two of three from another group, each run by different people. With this rule, any two sets of stamps the checker accepts share a witness from each group. So even if every witness in one group goes bad, the shared witness from the other group still refuses.

Now replay the trick. The witnesses have already stamped notebook A. The keeper brings them a top code from notebook B. No growth proof joins A to B, so every honest witness that stamped A refuses.

A witness may also keep the keeper's signed note for notebook B. Next to the signed note for A, it is the signed proof of cheating.

But why can't the keeper simply take notebook B to *other* witnesses? Small numbers show why. Say there are three witnesses, and the checker wants stamps from any two of them. Whichever two stamped notebook A, and whichever two the keeper asks for notebook B, at least one witness is in both pairs. That witness already stamped A, so it refuses B.

![Three witnesses W1, W2 and W3; the stamps for notebook A come from W1 and W2, the stamps the keeper wants for notebook B from W2 and W3; W2 is in both and refuses to stamp B]({{site.url_complet}}/assets/article/cryptographie/merkle-tree/transparency-logs-eli10-witness-overlap.png)

This only works with honest witnesses: a witness that stamps anything protects nobody. So the rule is: the trick fails as long as any two sets of stamps the checker accepts share at least one honest witness.

![The witness check as a flow: the keeper brings a new top code and a growth proof; the witness compares it with the top code it stamped before and either adds its stamp or refuses; a checker trusts the top code only with enough stamps]({{site.url_complet}}/assets/article/cryptographie/merkle-tree/transparency-logs-eli10-witness-workflow.png)

> **The grown-up name.** The witness stamp is a **cosignature**, and the rule "enough stamps from the right groups" is a **quorum policy**. Both come from the C2SP specifications `tlog-witness`, `tlog-cosignature` and `tlog-policy`. The `tlog-cosignature` text says that all codes a cosigner signs for one log "MUST be consistent with each other". The example in `tlog-policy` is different from ours: two of three from one group and any one from another. Under that rule, one bad witness in the first group is enough to break the overlap, so the overlap rule is what to check in any policy.
>
> Witnesses are not the only way to compare. In Certificate Transparency, browsers swapping top codes with each other is called **gossip**, and RFC 9162 leaves it undefined. Russ Cox adds that a lie is exposed if the victim "compared its cached log against another client".

## Are witnesses used today?

Witnesses are a newer addition. The rules for them were written by a group called C2SP, not in the Certificate Transparency standard itself. That standard leaves the comparing of top codes between visitors to other work.

Some notebook software can already wait for enough witness stamps before it publishes a new top code. Sigstore also names a witness program that people can run to check its notebook of app stamps. For website ID cards, the companion article could not establish which of these checks web browsers run today. So step 4 of the story below is the part that is not yet everywhere.

> **The grown-up name.** The notebook software is **Tessera**, which collects "enough cosignatures to satisfy any witness policy" before it publishes a checkpoint. Sigstore's witness program is **omniwitness**. RFC 9162 calls comparing views between clients "an active area of research and not defined here".

## Who reads the pages?

Remember the bakery from the start? It is the other kind of helper. The notebook proves *what is written in it*. It does not prove that each page is *right*. So the bakery, the programmer, and everyone else with something to protect, reads the pages and looks for its own name.

> **The grown-up name.** The page readers are **monitors**. RFC 9162 says logs "do not themselves detect misissued certificates; they rely instead on interested parties, such as domain owners, to monitor them".

## Putting it all together

Here is the whole story for one ID card, start to finish. One new idea appears in step 2. A keeper does not have to add a card to its tree straight away. It hands back a stamped promise that the card will appear in the public notebook within a fixed delay. The office also sends each card to several keepers, so that one keeper working with a bad office has a harder time hiding a card.

1. A card office makes an ID card for your bakery's website.
2. The office sends the card to several keepers. Each keeper writes it on a new page and gives back a stamped promise to show it within a fixed delay.
3. The keeper fingerprints the new page, rebuilds the tree, and signs a new top code.
4. Where witnesses are used, the keeper brings the new top code and a growth proof to the witnesses. Each one checks the proof against the top code it stamped before, then adds its stamp.
5. The visitor's checker receives the card. It can check the receipt for the card's page, the keeper's stamp on the top code, and enough witness stamps.
6. Meanwhile, the bakery reads the new pages. If a card for its name appears that it never asked for, it raises the alarm.

![The whole story as a picture: the card office sends the card to the keeper, the keeper sends back a stamped promise, the witnesses stamp the new top code, the visitor's checker checks the card, and the bakery reads the new pages]({{site.url_complet}}/assets/article/cryptographie/merkle-tree/transparency-logs-eli10-story-flow.png)

Every check in this list can be run by anybody. Together they replace taking the keeper's word with checks, as long as someone compares what different people were shown. Which of them a given web browser runs today is the open question from "Are witnesses used today?" above.

> **The grown-up name.** The signed promise in step 2 is a **signed certificate timestamp**, or **SCT**, and the fixed delay is the log's **Maximum Merge Delay**, or **MMD**. A promise that is never kept is, like two inconsistent checkpoints, signed evidence against the log.

## Conclusion

A transparency log is a public notebook whose keeper's word is checked instead of taken on trust. Fingerprints, paired up into a tree, squeeze the notebook into one top code. A short receipt proves that a page is inside, and a growth proof shows the notebook only grew.

The keeper signs each top code and promises never to sign two that do not join. Witnesses stamp a top code only if it grows from the one they stamped before, so showing two different notebooks would need witnesses to break their own rule. Monitors read the pages to find the wrong ones.

The diagram below shows each way the keeper could cheat, and the tool that catches it.

![Five ways a notebook keeper could cheat, each linked to the tool that catches it: receipts, growth proofs, the keeper's own stamp, witnesses who refuse a second notebook, and the bakery reading the pages]({{site.url_complet}}/assets/article/cryptographie/merkle-tree/2026-12-03-transparency-logs-eli10-summary.png)

![Mindmap of transparency logs explained simply: the public notebook, the tree of fingerprints, receipts, growth proofs, signed top codes, two notebooks, witnesses and monitors]({{site.url_complet}}/assets/article/cryptographie/merkle-tree/2026-12-03-transparency-logs-eli10-mindmap.png)

## Frequently Asked Questions

**Q: Why not just trust the notebook keeper?**

Because nobody can see inside the keeper's computers. A keeper can make mistakes, get hacked, or be pressured to cheat. With this design, you do not have to take the keeper's word without checking it. If the keeper cheats, the cheating leaves signed evidence, which comes to light once someone compares what different people were shown.

**Q: What if the witnesses team up with the keeper?**

Then the trick can work for the people who trust only those witnesses. That is why a careful checker asks for enough stamps, from groups run by different people, that any two accepted sets overlap. The protection holds as long as any two sets of stamps the checker accepts share at least one honest witness. It is like asking several friends from different schools to check your homework, instead of one friend.

**Q: How does this help in real life?**

Certificate offices send the cards they issue to public logs, and website owners can watch those logs for cards with their names. Software projects record their signatures in logs such as Sigstore's Rekor.

In 2019 a computer scientist, Russ Cox, described a notebook like this that the Go team planned to use for software written in the Go programming language (a language programmers use to write apps), so that a computer can be certain that it "will download the same software tomorrow that it downloaded today".

**Q: What goes wrong if you skip the growth proof?**

Then the keeper could quietly change an old page, for example rub out a wrong card before the bakery reads it. Everyone would accept the new top code without noticing. The growth proof is what makes the past impossible to rewrite without getting caught.

**Q: What if the keeper just stops adding pages and keeps showing an old notebook?**

That is a real trick too: an old notebook can be perfectly honest and still hide the newest pages. So each witness stamp records the time it was made, and a checker can refuse stamps that are too old. In Certificate Transparency, a log must serve a signed top code no older than its fixed delay.

**Q: Can you give me another example of a notebook like this?**

Think of a class diary where the teacher writes down every hall pass. Each evening, three pupils from different classes copy the number of lines and the top code for the whole diary into their own diaries. The next morning, before they sign the new code, the teacher must show them that the old lines are still the same. If the teacher ever tore out a page, the pupils would not sign.

## Gaps

Some points in this article rest on choices made for the story, or on questions its sources leave open; the table lists them for anyone who wants to check.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| The article does not say which checks web browsers run today: how many stamped promises they want, and whether they check receipts, growth proofs or witness stamps. | Those choices decide who would notice a keeper showing two notebooks for website ID cards. | The Chrome and Apple Certificate Transparency policy pages (no address given here) and the Gaps of the [technical companion article]({{site.url_complet}}/2026/12/02/certificate-transparency-sigstore-log-honesty/#gaps). |
| The two-groups witness rule is made up for this article, and "even if every witness in one group goes bad" holds only while every witness of the other group is honest. With two of three in a group, two accepted sets can share just one witness of that group, so the rule as a whole holds while at least one of the two groups has no bad witness. | One bad witness in the other group can be the only shared one (the sets "bad witness and Y1" and "bad witness and Y2"), so the rule protects less than that sentence suggests on its own. | The overlap condition at the end of the same section, and the policy format in C2SP [tlog-policy](https://github.com/C2SP/C2SP/blob/d35150e795e178b7ad26cdff0ec1877bcc9e9723/tlog-policy.md). |
| The words "to be caught, not to be honest", quoted from the companion article, appear only in its one-line description shown in link previews, not in its text. | A reader who opens the companion will not find the quote in the article itself. | The introduction of the [technical companion article]({{site.url_complet}}/2026/12/02/certificate-transparency-sigstore-log-honesty/), which says the operator "is not trusted to be honest" and that the design "only asks that dishonesty be detected". |
| "Nobody knows how to write two different pages that get the same code" rests on general knowledge about SHA-256, not on a source cited here. | Receipts and growth proofs are only as strong as that property of the fingerprint machine. | NIST's SHA-256 standard, FIPS 180-4, and recent cryptanalysis of SHA-256 (neither linked here). |
| The Rekor overview page names omniwitness as a way to audit the log, but this article does not establish whether Rekor's checkers require its stamps. | Without that, the sentence about Sigstore's witness program may read as stronger than its source. | The [Sigstore Rekor overview](https://docs.sigstore.dev/logging/overview/) and the Rekor repository. |
| How old a top code a checker should refuse is left open: the C2SP specifications define the time on a witness stamp but no maximum age. | Two checkers can accept different amounts of staleness, so the FAQ answer on old notebooks depends on each checker's setting. | C2SP [tlog-cosignature](https://github.com/C2SP/C2SP/blob/d35150e795e178b7ad26cdff0ec1877bcc9e9723/tlog-cosignature.md) and [tlog-witness](https://github.com/C2SP/C2SP/blob/d35150e795e178b7ad26cdff0ec1877bcc9e9723/tlog-witness.md). |
| Step 2 of the story says a keeper may add a card later; the tiled Certificate Transparency format `static-ct-api` makes the keeper place the card before it answers. | The specification notes that this encourages a delay of zero, so for such keepers the wait in step 2 may vanish. | The `static-ct-api` section of the [technical companion article]({{site.url_complet}}/2026/12/02/certificate-transparency-sigstore-log-honesty/#serving-proofs-as-files-tiled-logs). |
| The story shows the bakery reading the notebook itself; how site owners watch Certificate Transparency logs in practice is not covered. | Monitoring is the step that turns a logged wrong card into an alarm, so who does it decides whether the alarm rings. | The monitor role in [RFC 9162](https://datatracker.ietf.org/doc/html/rfc9162). |
| The C2SP rules quoted here are editor's copies at commit `d35150e` (17 November 2026), not tagged versions. | A tagged version that software implements may word the rules differently. | C2SP [tlog-checkpoint](https://github.com/C2SP/C2SP/blob/d35150e795e178b7ad26cdff0ec1877bcc9e9723/tlog-checkpoint.md) at that commit, compared with a tagged release. |

## References

- IETF, [RFC 9162: Certificate Transparency Version 2.0](https://datatracker.ietf.org/doc/html/rfc9162), December 2021 with the tree and its proofs in section 2.1 and the seven-entry example in section 2.1.5.
- C2SP, [tlog-checkpoint](https://github.com/C2SP/C2SP/blob/d35150e795e178b7ad26cdff0ec1877bcc9e9723/tlog-checkpoint.md), [tlog-cosignature](https://github.com/C2SP/C2SP/blob/d35150e795e178b7ad26cdff0ec1877bcc9e9723/tlog-cosignature.md), [tlog-witness](https://github.com/C2SP/C2SP/blob/d35150e795e178b7ad26cdff0ec1877bcc9e9723/tlog-witness.md) and [tlog-policy](https://github.com/C2SP/C2SP/blob/d35150e795e178b7ad26cdff0ec1877bcc9e9723/tlog-policy.md), editor's copies at commit `d35150e` (17 November 2026).
- R. Cox, [Transparent Logs for Skeptical Clients](https://research.swtch.com/tlog), 1 March 2019.
- S. A. Crosby and D. S. Wallach, [Efficient Data Structures for Tamper-Evident Logging](https://static.usenix.org/events/sec09/tech/full_papers/crosby.pdf), USENIX Security 2009.
- Sigstore, [Rekor overview](https://docs.sigstore.dev/logging/overview/) — undated, accessed 2026-12-02.
- transparency-dev, [Tessera README](https://github.com/transparency-dev/tessera/blob/130dc52e113ceb67a58874be92c3bf5dd0e43cdd/README.md), read at commit `130dc52` (1 December 2026).

### Related articles

- [How Certificate Transparency and Sigstore Keep a Log Honest - Checkpoints, Proofs and Witnesses]({{site.url_complet}}/2026/12/02/certificate-transparency-sigstore-log-honesty/)
- [Merkle Tree Variants - What Each Design Changes and Why]({{site.url_complet}}/2026/12/03/merkle-tree-variants-glossary/)
- [Merkle DAGs(IPFS, GIT) - Overview]({{site.url_complet}}/2025/04/09/merkle-dag/)
- [TLS 1.3 - Overview]({{site.url_complet}}/2024/11/04/TLS1.3-overview/)
- [Proving Something Is Not There, Explained Like I'm Ten — Sticker Albums and Cards That Hold Hands]({{site.url_complet}}/2026/12/03/proving-absence-merkle-trees-eli10/)
- [How Computers Sign Messages That Even a Quantum Computer Cannot Fake — Explained for a 10-Year-Old]({{site.url_complet}}/2026/07/03/ml-dsa-post-quantum-signatures-eli10/)
