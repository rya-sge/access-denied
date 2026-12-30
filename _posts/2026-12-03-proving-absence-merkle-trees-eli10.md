---
layout: post
title: "Proving Something Is Not There, Explained Like I'm Ten — Sticker Albums and Cards That Hold Hands"
date:   2026-12-03
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: cryptography ZKP eli10
tags: merkle-tree zkp sparse-merkle-tree nullifier aztec analogy
description: How to prove that a number is missing from a sealed list, told with a giant sticker album, cards that point to the next number, and the checker's traps.
image: /assets/article/cryptographie/merkle-tree/2026-12-03-proving-absence-merkle-trees-eli10-mindmap.png
isMath: false
---

At the school fair, every child gets one ice cream ticket with a number on it. When a ticket is used, the ice cream stall writes its number in a big book, so that nobody can use the same ticket twice. Now you walk up with ticket 25. Before you get an ice cream, the fair's **checker** must agree that 25 is **not** in the book yet. The checker does not have the book. It only keeps a tiny summary of it, so the stall has to give it a proof. How do you prove that something is missing?

Showing that a number *is* in a book is easy: you show the page where it is written. Showing that it is *not* there is much harder. This article explains two clever ways to build the book so that "not there" can be proved quickly, and the mistakes a checker must never make.

This article is the plain-language companion of a more technical piece on this site, [Proving That Something Is Not There - Sparse vs Indexed Merkle Trees]({{site.url_complet}}/2026/12/03/non-membership-proofs-sparse-vs-indexed-merkle-trees/). The numbers about the two kinds of book come from that article and its test script (a small computer program that tries the ideas out).

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## How can a fingerprint seal a whole book?

Imagine a magic machine that turns any page into a short code, like a fingerprint. Change one letter on the page, and the fingerprint comes out completely different. The machine has one more important property. Nobody knows how to make two different pages that give the same fingerprint, even with a huge amount of computer time.

Now we use the machine on the whole book. Take the fingerprints of page 1 and page 2, put them side by side, and fingerprint the pair. Do the same for pages 3 and 4, then for each pair of those results, and so on.

You build a tower that ends with one single fingerprint at the top. That top fingerprint is the **seal** of the book. Change any page, and the seal changes too.

The seal is tiny, so the checker can keep a copy. Two players take part from now on. The stall keeps the whole book and makes the proofs. The checker keeps only the seal and checks them.

![Picture of who holds what: the stall, which keeps the whole book, sends one page and the neighbours' fingerprints to the checker, which keeps only the seal, rebuilds the tower and accepts if the top matches the seal]({{site.url_complet}}/assets/article/cryptographie/merkle-tree/proving-absence-eli10-keeper-checker.png)

Here is how a proof works in a book of 4 pages. To prove what is on page 3, the stall shows page 3, the fingerprint of page 4 (its partner), and the fingerprint of the pair 1+2. The checker fingerprints page 3 and puts it next to page 4's fingerprint, which gives the fingerprint of the pair 3+4. Then it puts the pairs 1+2 and 3+4 side by side, which gives the top of the tower. If that top matches the seal, page 3 is in the sealed book.

![Tower of a 4-page book: pages 1 to 4 at the bottom, the pair fingerprints 1+2 and 3+4 above them, and the seal at the top; page 3, the fingerprint of page 4 and the fingerprint of the pair 1+2 are what the stall shows]({{site.url_complet}}/assets/article/cryptographie/merkle-tree/proving-absence-eli10-fingerprint-tower.png)

The checker never needs pages 1 and 2 themselves. It needs one "neighbour" fingerprint on each floor of the tower, on the way up.

> **The grown-up name.** The fingerprint machine is a **hash function** (a recipe that turns any data into a short code). The tower is a **Merkle tree**, and the seal is its **root**. The stall is the **prover**, and the checker is the **verifier**. The neighbours' fingerprints form an **inclusion proof** (proof that an item is in the tree); each one is called a **sibling**. A proof needs one sibling per floor, or **level**: 2 for the 4-page tower, 8 for a tower with 8 levels.

## Why is "not there" harder to prove than "there"?

The stall writes ticket numbers in the order the tickets arrive. Ticket 30 might be on page 1 and ticket 10 on page 2.

So where would ticket 25 be, if it had been used? It could be on any page. To prove it is missing, you would have to show every single page. For a big book, that is far too slow.

The fix is to change the layout of the book, so that the layout itself says where 25 would have to be. Then you only need to show that one spot. There are two ways to do it:

- give every possible ticket number its own fixed spot (the giant sticker album);
- keep the numbers in order, so the two neighbours of 25 give it away (the cards that hold hands).

> **The grown-up name.** A proof that something is missing is a **proof of non-membership** (or **proof of absence**). The researchers who designed one of the two methods put the problem in one line: ordinary Merkle trees "do not support succinct proofs of non-membership", where succinct means short.

## What if every possible number had its own slot?

Picture a sticker album with one slot for every ticket number that could ever exist. Ticket 25 has its own slot. If the slot is empty, ticket 25 was never used. To prove it, the stall shows the empty slot and the fingerprints on the way up to the seal, exactly as before.

There is a catch. In the 2016 design by Dahlberg, Pulls and Peeters, a ticket's slot number is the fingerprint of the ticket. That fingerprint is a number written with 256 **binary digits** (digits that can only be 0 or 1).

Each digit says "go left" or "go right" on one level of the tower, so the album is 256 levels tall. It has 2 × 2 × 2 × … slots, with 256 twos multiplied together. That number has 78 digits. Nobody could ever print such an album, or even store it on all the computers in the world.

The trick is that almost the whole album is empty. And every empty block of slots of the same size has the same fingerprint. So you work out a few fingerprints once and for all: an empty slot, two empty slots side by side, four empty slots, and so on. You never need to look at the empty blocks again. You only do real work for the few blocks that hold stickers.

> **The grown-up name.** This album is a **sparse Merkle tree** (sparse means "mostly empty"), proposed by Laurie and Kasper in 2012 and described in detail by Dahlberg, Pulls and Peeters in 2016. The fingerprints of empty parts are the **default digests** (digest is another word for a hash value).

### A small album to try

Let us shrink the album to 256 slots, numbered 0 to 255. Cut 256 in half 8 times and you reach a single slot: 128, 64, 32, 16, 8, 4, 2, 1. Each cut is one level, so the tower has 8 levels. We put stickers in slots 3, 77 and 200, and leave everything else empty. Now we prove that slot 100 is empty.

The proof needs one neighbour fingerprint for each of the 8 levels. Look at the picture. Only 3 of those neighbours hold a sticker: the other half holds 200, a quarter holds 3, and an eighth holds 77. The other 5 neighbours are completely empty, so the checker already knows their fingerprints.

![Tree picture of the small sticker album: the path from the seal down to the empty slot 100, with the three neighbours that hold stickers 200, 3 and 77 marked as sent, and five levels of empty neighbours that are not sent]({{site.url_complet}}/assets/article/cryptographie/merkle-tree/proving-absence-eli10-sticker-album-concept.png)

So the stall sends only the 3 interesting fingerprints, with a small tick list saying which levels they belong to. Each fingerprint is 32 bytes long (a byte is one small unit of computer memory). The full proof is 8 × 32 = 256 bytes.

The short one has 3 × 32 = 96 bytes of fingerprints. The tick list needs one more byte, because 8 yes/no marks fit in one byte. That makes 97 bytes.

The checker has to read these short proofs carefully. Its rules for the album are with the other checker rules, in "And for the sticker album?" below.

> **The grown-up name.** The short proof is a **compressed proof**, and the tick list is a **bitmap** (a row of yes/no marks).

The album has one more nice property. If two stalls put the same stickers in, in a different order, they get exactly the same seal. Each sticker always goes in its own slot, whatever the order.

> **The grown-up name.** "Same contents, same seal, whatever the order" is called **history independence**.

## What if the numbers held hands in order?

Think of a dictionary. To prove that the made-up word "zebrb" is not in it, you do not read the whole dictionary. If your dictionary prints "zebra" and then, directly after it, "zebu", you show just those two words: nothing can hide between them. The second idea does the same with numbers.

Instead of a giant album, the stall keeps a normal book. Each page holds one card, and each card carries three things: its own ticket number, the next bigger number in the book, and the page where that next card sits. The page number lets you jump straight to the next card without searching. The cards sit on the pages in the order they arrive. But the "next" numbers link them in number order, like children standing in a line from the smallest number to the biggest, each one pointing at the next.

Suppose the book holds the tickets 10, 20, 30 and 50. To prove that ticket 25 is missing, the stall shows just one card: the card for 20, which says "the next number is 30". There is nothing between 20 and 30, so 25 cannot be in the book. We call this card, the one just below the missing number, the **low card**. The stall also shows the fingerprints on the way up, so the checker knows this card is in the sealed book and was not made up.

Why can the checker trust the "next" number on the card? The stall cannot simply be believed, so every addition is checked too.

When a ticket is added, the checker checks the low card, the rewritten card and the new card, and works out the new seal itself. So the "next" numbers always stay right. "Adding a new ticket" below shows how. And once the seal is made, changing any card changes the seal too.

The line needs a start and an end. It starts with a card holding the number 0, put there when the stall creates the book. So every ticket bigger than 0 has a card below it, and there is always a low card to show.

No card comes after the biggest card. In Aztec (a system for secret payments, explained below), its "next" number and its "next" page are both written as 0, which means "end of the line". This is a little confusing, because page 0 also holds the start card. Rule 4 below shows why that matters.

> **The grown-up name.** This is an **indexed Merkle tree**, introduced in 2021 in the Verdict paper by Tzialla, Kothapalli, Parno and Setty. The card just below the missing number is the **low leaf**. Verdict's cards do not store the page of the next card; Aztec adds it, as `next_index`, so the next card can be found without a search. In Verdict, the service proves that each batch of updates is correct; in Aztec, the protocol circuits check every batch of additions. The start cards are **padding leaves**. A card whose next number and next page are both zero "points to infinity", Aztec's way of saying "end of the line": infinity is bigger than every number, so nothing comes after it.

### A small chain to try

The technical article's test script builds a book with 8 pages. It starts with two start cards, 0 and 1, because Aztec's tree program refuses to start a book with fewer than two cards. Then the tickets 30, 10, 20 and 50 arrive in that order:

| Page | Card number | Next number | Page of the next card |
|---|---|---|---|
| 0 | 0 | 1 | 1 |
| 1 | 1 | 10 | 3 |
| 2 | 30 | 50 | 5 |
| 3 | 10 | 20 | 4 |
| 4 | 20 | 30 | 2 |
| 5 | 50 | 0 (end) | 0 (end) |
| 6, 7 | empty | | |

Follow the "page of the next card" column from page 0, and you visit 0, 1, 10, 20, 30, 50 in order. The card on page 4 says "20, next is 30", so it proves that 25 is missing. The card on page 5 says "50, end of the line", so it proves that 60 is missing too.

### Adding a new ticket

Now ticket 25 is used, so it must go into the book. Only two cards change:

1. The card for 20 is rewritten: its next number becomes 25, on page 6.
2. A new card for 25 goes on the first free page, page 6. It copies the old pointer of card 20: "next is 30, on page 2".

The picture shows the page of each card. The start cards 0 and 1 are left out.

![Diagram of adding ticket 25: card 20 on page 4 used to point to card 30 on page 2 and now points to the new card 25 on page 6, which points to card 30; cards 10, 30 and 50 do not change]({{site.url_complet}}/assets/article/cryptographie/merkle-tree/proving-absence-eli10-sorted-chain-concept.png)

Every other card stays the same. The seal changes, because two pages changed. The checker checks both changes and works out the new seal itself.

## Why is the chain cheaper for secret-keeping proofs?

A **blockchain** is a shared notebook that many computers keep copies of, where people send each other digital money. Some blockchains, like Aztec, keep payments secret. They use special proofs that show "I followed all the rules" without showing the secret details. To make such a proof, the computer must redo every fingerprint step in a special, slow way, and a fingerprint costs far more than comparing two numbers. So every fingerprint you can avoid saves a lot of work.

A secret coin is like an ice cream ticket: it must only be used once. When you spend a secret coin in Aztec, you publish a used-coin code made from it. The system must check that this code was never published before, or you could spend the same coin twice. That is exactly our ice cream problem: prove that a ticket is not in the book, then add it.

Now count fingerprints. Aztec's used-coin codes are already big numbers of 254 binary digits each, so they can pick their slot directly, without a fingerprint first. The sticker album would then be 254 levels tall.

The 256 levels earlier belong to the 2016 design, where the slot is a fingerprint of 256 binary digits. Aztec's documentation also rounds 254 up to 256 in its own rough estimate.

Checking that a ticket is missing means one climb up the tower. Adding it means a second climb. That makes 254 × 2 = 508 fingerprints for every new ticket.

The chain of cards only needs enough levels to hold every ticket ever used. Aztec's documentation uses 32 levels, which hold about 4 billion cards. Aztec's code, in the September 2026 version, uses 42 levels: the same height as its book of secret coins, which a comment in the code sizes for 100 years of transactions.

Adding a ticket takes three climbs. The first checks the low card, the second rewrites it, and the third adds the new card. At 32 levels, that is 3 × 32 = 96 fingerprints. At 42 levels, it is 3 × 42 = 126 fingerprints. That is still about four times fewer than 508.

New cards also go side by side on the next free pages. So a group of new tickets can share the top part of the climb, which saves even more.

The chain has a price too:

- the stall has to search the book to find the low card;
- two cards change for every new ticket, instead of one slot;
- the seal depends on the order in which tickets arrived, so everyone must add them in the same order.

> **The grown-up name.** The secret-keeping proof is a **zero-knowledge proof**, and the program it checks is a **circuit**. The used-coin code is a **nullifier**, and using the same coin twice is a **double spend**. Aztec keeps its nullifiers in an indexed Merkle tree, the **nullifier tree**, because of this cost difference. A group of nullifiers added together is a **batch**. For a batch of four, the documentation counts 2,032 hashes with the sparse tree, that is 4 × 2 × 254, and 327 with the indexed tree at 32 levels; its own breakdown of the 327 is approximate.

## What mistakes must the checker never make?

The chain only works if the checker follows its rules exactly. The test script in the technical article builds four "broken" checkers. Each one lets a ticket that *is* in the book pass as missing. In a payment system, that means a double spend.

Rules 1 to 4 below match those four broken checkers. Rule 5 and the album traps come from the technical article. The picture puts the checks in the order a checker can run them, with the rule numbers on each box.

![Flowchart of the checker's rules: refuse the blank card, refuse a card whose number is not strictly smaller than the ticket, refuse when the ticket is not below the next number and the card is not the real end of the line, refuse when the fingerprints do not climb to the trusted seal, otherwise accept]({{site.url_complet}}/assets/article/cryptographie/merkle-tree/proving-absence-eli10-checker-workflow.png)

### Rule 1: strictly smaller, never equal

The low card's number must be *smaller* than the ticket, not "smaller or equal".

Suppose a checker accepts "equal". Then the card "20, next is 30" can be shown for ticket 20 itself. The checker sees that 20 is equal to 20, and that 20 is smaller than 30, and wrongly concludes that 20 is missing. Ticket 20 could then be used twice. Aztec's code has a test for exactly this case.

### Rule 2: never trust the blank card

A blank card says "0, next is 0, on page 0". In Aztec's book of used-coin codes, a blank card has the same fingerprint as an empty page.

That is dangerous. A blank card can be "found" on any empty page, so its fingerprint climb works. And it looks like "the number 0, at the end of the line", which fits any ticket bigger than 0. In the test script, the empty page 7 "proves" that 20, 30 and 50 are missing, although all three are in the book.

Aztec made the blank card look like an empty page on purpose. It adds used-coin codes in groups of a fixed size, and a short group is filled up with blank cards. Those blanks must not change the book, so a blank card must look exactly like an empty page. To close the hole, Aztec's protocol circuits refuse a blank low card when they add a batch of used-coin codes.

### Rule 3: check the seal as well as the numbers

Comparing numbers proves nothing on its own. A cheater can invent the card "19, next is 21" and show it for ticket 20. The numbers fit perfectly. Only the fingerprint climb shows that this card was never in the book.

### Rule 4: one meaning for "end of the line"

There are two ways to say "end of the line": "next number is 0" and "next page is 0". A checker must use one fixed meaning, and it must match how the book was built. Aztec's protocol circuits require both. In Aztec's own book the two tests agree, because only the last card points back to page 0. A checker that tests only "next page is 0" can be fooled.

The test script shows how. On purpose, it builds a different book that skips Aztec's start cards, so page 0 holds a real ticket. It has three cards:

- page 0: "20, next is 30, on page 2";
- page 1: "10, next is 20, on page 0";
- page 2: "30, end of the line".

The card for 10 points to page 0 only because ticket 20 sits there. A checker that only looks at "next page is 0" thinks card 10 is the end of the line. So every number bigger than 10 looks missing to it. For example, it accepts that 30 is missing, although 30 is in the book.

### Rule 5: one seal at a time

A proof that ticket 25 is missing is a statement about one seal, at one moment. If the checker accepts a proof made for yesterday's seal, ticket 25 may have been added since. The safe choice is to always check against today's seal, the one in place just before the new ticket is written in. That is what Aztec's protocol circuits do when they add a batch of used-coin codes.

### And for the sticker album?

The album has two traps of its own.

The first is about the short proofs. The checker must use every fingerprint it receives, exactly once. If it quietly ignores extra fingerprints, a cheater can add extra fingerprints to a proof and it still passes. That does not make a false claim pass. But the same claim can then be written as many different proofs.

The second is about empty slots. Each sticker has something written on it, its **value**.

The fingerprint of an empty slot must be something no real sticker can produce. In the test script's "naive" album, a slot holds the sticker's value as it is, not its fingerprint, so a sticker with the value 0 looks exactly like an empty slot. Write 0 into slot 42, and the seal does not change, so "slot 42 is empty" still passes. The fix is to fingerprint each sticker, together with a fixed label (a **prefix**, like writing "STICKER:" first) and its slot number, so a real sticker can never look like an empty slot.

> **The grown-up name.** Comparing the ticket with the card's numbers is the **range check**; the fingerprint climb is the **membership check**. The blank card is the **empty preimage** (the data whose fingerprint is computed), and a group filled up with blanks is a **padded batch**. Aztec's second indexed tree, the **public data tree**, avoids the trap another way: its blank card gets a different fingerprint from an empty page, so the climb to the seal fails. On "end of the line", Aztec's documentation is looser than its protocol circuits: one part tests the next number, another part tests the next page. The special start and end values of a line are **sentinels**. The Verdict paper avoids the "end of the line" confusion by using a reserved largest number instead of zeros. A short proof that can be written in many valid ways is called **malleable**.

## Putting it all together

You arrive at the stall with ticket 25. Here is what happens in a system that uses the chain of cards, step by step:

1. **Find the neighbour.** The stall searches its book and finds the card "20, next is 30" on page 4. It sends the card and the neighbour fingerprints to the checker.
2. **Check the card is real.** The checker climbs from page 4 to the top with the neighbour fingerprints. The result matches today's seal.
3. **Check the gap.** 20 is strictly smaller than 25, and 25 is smaller than 30. The card is not blank. So ticket 25 is missing.
4. **Rewrite the neighbour.** Card 20 now says "next is 25, on page 6". The checker checks the rewrite and works out the new seal itself.
5. **Add your card.** Page 6 gets "25, next is 30, on page 2". The checker checks the new card and works out the seal again.

You get your ice cream. If you come back with ticket 25 a second time, step 3 fails: the only card that could fit around 25 is now card 25 itself, and rule 1 refuses it. Card 20 does not fit either: it now says "next is 25", and 25 is not smaller than 25.

## Conclusion

Proving that something is *in* a sealed book is easy, but proving that it is *missing* needs a book whose layout says where it would be.

The giant sticker album gives every possible number its own slot, so "missing" means "this slot is empty". It is simple, and the same contents always give the same seal, but its towers are very tall.

The chain of cards keeps numbers linked in order, so "missing" means "these two neighbours have a gap". Its towers are short, which makes it much cheaper inside secret-keeping proofs, and that is why Aztec uses it for its used-coin codes. In exchange, the stall must search for the low card, two cards change for every new ticket, and the seal depends on the order in which tickets arrive.

Either way, the checker is where things go wrong. It must use strict comparisons, refuse the blank card, always check the seal, agree on what "end of the line" means, and check against the right seal. For the album, it must also make sure that no real sticker can look like an empty slot. A checker that skips one of these rules can let a ticket that is in the book pass as missing, and in a payment system the same coin can then be spent twice.

The diagram summarises the two ways of building the book, what each one gives and costs, and the checker's rules that stand between a proof and a double spend:

![Two ways to prove a ticket is missing, an empty album slot or a gap after the low card, each with its gains and costs, leading to the checker's rules; one skipped rule allows a double spend]({{site.url_complet}}/assets/article/cryptographie/merkle-tree/proving-absence-eli10-conclusion-concept.png)

The mindmap below collects the article's main ideas on one page:

![Mindmap of proving that a ticket is not in the book, covering the fingerprint seal, why absence is hard, the giant sticker album, the cards that hold hands, why the chain wins in secret proofs, and the checker's rules]({{site.url_complet}}/assets/article/cryptographie/merkle-tree/2026-12-03-proving-absence-merkle-trees-eli10-mindmap.png)

## Frequently Asked Questions

**Q: Why not just show the whole book?**

For a small book you could. But a real book can hold billions of tickets (32 levels already hold about 4 billion), and the proof often has to fit inside an expensive secret-keeping proof. Showing one card and a short climb of fingerprints is enormously cheaper than showing everything.

---

**Q: What if the ticket is bigger than every number in the book?**

Then the low card is the last card in the line, the one that says "end of the line". In the small example, the card "50, end of the line" proves that ticket 60 is missing, because 50 is smaller than 60 and nothing comes after 50.

---

**Q: How does this help in real life?**

It stops people from spending the same secret coin twice on a privacy blockchain such as Aztec. The same idea helps services that must show a certificate (a digital ID card for a website) has not been cancelled, or that a key directory (a public phone book of the codes people use for secret messages) did not hide an entry.

---

**Q: What goes wrong if the checker skips the fingerprint climb?**

Then anyone can make up a card. The card "19, next is 21" has numbers that fit ticket 20 perfectly, but it was never in the book. Without the climb, the checker would believe that ticket 20 is missing, and the same ticket could be used twice.

---

**Q: Who searches for the low card, and what does it cost?**

The stall does, because only the stall has the whole book. The checker never searches: it only checks the one card it is shown. Aztec's documentation names this search as the main drawback of the chain. A computer can speed it up by keeping a second copy of all the numbers in order, but that copy takes extra memory.

---

**Q: Two stalls add the same tickets in a different order. Do they get the same seal?**

With the sticker album, yes: every ticket always goes in its own slot. With the chain of cards, no: cards sit on the pages in arrival order, so the pages, and the seal, depend on the order. The test script shows two different seals for "10 then 30" and "30 then 10". A system using the chain must make everyone add tickets in the same order.

## Gaps

These points rest on the technical companion, on the article's own arithmetic, or on sources that were not read in full; the author should check them before relying on the numbers:

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| This article counts the short album proof as 97 bytes (96 bytes of fingerprints plus a one-byte tick list), while the technical companion's table gives "bitmap and 3 siblings, 96 bytes". The 97 here is the full size for the 8-level album: the script prints `compressed: bitmap 11100000 + 3 x 32 = 96 bytes`, so its 96 counts the three fingerprints only, and 8 yes/no marks take one more byte. | A reader who moves between the two articles sees two totals for the same proof. | The script output in the [verification directory](https://github.com/rya-sge/access-denied/tree/master/verification/non-membership-proofs-sparse-vs-indexed-merkle-trees), and the companion's own Gaps table, which records the same correction. |
| "That number has 78 digits", "32 levels hold about 4 billion cards" and "nobody could store it on all the computers in the world" are worked out or stated here, not taken from a source. | They are the only figures in the article that neither the technical companion nor its script gives. | Recompute 2 to the power 256 (about 1.16 × 10^77) and 2 to the power 32 (4,294,967,296), and source or soften the storage comparison. |
| The example book starts with two start cards, the minimum of Aztec's tree library; the number of start cards in Aztec's deployed trees was not confirmed. | The companion's sources point to 128 start leaves in some places, so the small example is a reduced version. | The node's genesis configuration and `merkle_tree_db.ts` in [aztec-packages at commit e8e6465](https://github.com/AztecProtocol/aztec-packages/tree/e8e646592fead7353ba553f7ba62f4372ea6928b). |
| The 42 levels come from the protocol code at commit `e8e6465` (September 2026); the value used by the running network was not checked. | The "four times fewer" comparison depends on the height. | `constants.nr` in [aztec-packages at commit e8e6465](https://github.com/AztecProtocol/aztec-packages/tree/e8e646592fead7353ba553f7ba62f4372ea6928b) against the release the network runs. |
| Rule 5 describes how Aztec adds a batch of used-coin codes; whether Aztec accepts "not there" proofs against an older seal anywhere else was not checked. | An older seal is exactly what rule 5 warns about. | The kernel circuits' nullifier non-existence checks in [aztec-packages](https://github.com/AztecProtocol/aztec-packages/tree/e8e646592fead7353ba553f7ba62f4372ea6928b). |
| The 32-level figure and the batch count of 2,032 against 327 come from a copy of Aztec's documentation dated 2 September 2026, whose own breakdown adds up to 323. | A later version of the page may change the numbers. | The live page [Indexed Merkle Tree (Nullifier Tree)](https://docs.aztec.network/developers/docs/foundational-topics/advanced/storage/indexed_merkle_tree). |
| The 2012 proposal by Laurie and Kasper is known here only through its citation in Dahlberg, Pulls and Peeters; no public URL for it was opened. | The year and the attribution of the sparse tree's first proposal rest on that citation. | Reference 17 of [Dahlberg et al., ePrint 2016/683](https://eprint.iacr.org/2016/683) and the Revocation Transparency document it cites. |

## References

- [Proving That Something Is Not There - Sparse vs Indexed Merkle Trees]({{site.url_complet}}/2026/12/03/non-membership-proofs-sparse-vs-indexed-merkle-trees/), the technical companion of this article, with its test script `nonmembership.py` in the [verification directory](https://github.com/rya-sge/access-denied/tree/master/verification/non-membership-proofs-sparse-vs-indexed-merkle-trees).
- R. Dahlberg, T. Pulls and R. Peeters, [Efficient Sparse Merkle Trees: Caching Strategies and Secure (Non-)Membership Proofs](https://eprint.iacr.org/2016/683), IACR ePrint 2016/683, 2016.
- I. Tzialla, A. Kothapalli, B. Parno and S. Setty, [Transparency Dictionaries with Succinct Proofs of Correct Operation](https://eprint.iacr.org/2021/1263), the Verdict paper, IACR ePrint 2021/1263, 2021, section III.
- Aztec, [Indexed Merkle Tree (Nullifier Tree)](https://docs.aztec.network/developers/docs/foundational-topics/advanced/storage/indexed_merkle_tree), developer documentation, copy of 2 September 2026.
- AztecProtocol, [aztec-packages](https://github.com/AztecProtocol/aztec-packages/tree/e8e646592fead7353ba553f7ba62f4372ea6928b) at commit `e8e6465` (10 September 2026): the nullifier leaf, its "points to infinity" test, the low-leaf checks and their tests in `noir-projects/fnd/noir-protocol-circuits/crates/types/src/`, and the start-card rule in `barretenberg/cpp/src/barretenberg/crypto/merkle_tree/indexed_tree/content_addressed_indexed_tree.hpp`.

### Related articles

- [Proving That Something Is Not There - Sparse vs Indexed Merkle Trees]({{site.url_complet}}/2026/12/03/non-membership-proofs-sparse-vs-indexed-merkle-trees/)
- [How Aztec Works — Private Execution, Notes and Nullifiers]({{site.url_complet}}/2026/09/08/how-aztec-works-private-execution-model/)
- [Merkle Tree Variants - What Each Design Changes and Why]({{site.url_complet}}/2026/12/03/merkle-tree-variants-glossary/)
- [Auditing Merkle Proofs in Solidity - How Airdrops and Bridges Accept Forged Claims]({{site.url_complet}}/2026/12/02/merkle-proofs-solidity-airdrop-audit/)
- [Transparency Logs Explained Like I'm Ten — How a Public Notebook Makes Cheating Hard to Hide]({{site.url_complet}}/2026/12/03/transparency-logs-eli10/)
