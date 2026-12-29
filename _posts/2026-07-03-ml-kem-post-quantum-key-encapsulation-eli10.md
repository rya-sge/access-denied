---
layout: post
title: "How Two Computers Agree on a Secret Code That a Quantum Computer Cannot Steal — Explained for a 10-Year-Old"
date:   2026-07-03
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: cryptography eli10 post-quantum
tags: cryptography post-quantum lattice ml-kem key-encapsulation analogy explainer
description: A simple guide to ML-KEM, the new way two computers share a secret code a quantum computer cannot steal, explained with padlocks, boxes and a double-check.
image: /assets/article/cryptographie/lattice/2026-07-03-ml-kem-post-quantum-key-encapsulation-eli10-mindmap.png
isMath: false
---

Imagine you and your best friend want to agree on a secret password. The trouble is, you have to shout across a crowded playground, and everyone can hear you. If you just yell the password, everyone learns it. So how can two people end up sharing a secret when every word they say is out in the open? Computers face this exact problem millions of times a second. They solved it with a clever trick, but a new kind of super-fast computer is about to break the old trick. This article explains the new solution, called ML-KEM.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## Why Is Today's Secret Handshake in Danger?

Think of a nosy neighbour with a tape recorder. Right now you and your friend use a secret handshake to agree on a password, and the neighbour cannot follow it. But the neighbour records every handshake on tape and keeps the tapes in a drawer. He is betting that one day he will own a machine that can figure out the handshake. When that day comes, he pulls out the old tapes and learns every password you ever used.

Computers have the same worry. Today, two computers agree on a secret using a math trick, such as Diffie-Hellman or RSA. The trick is safe because cracking it needs a giant number puzzle solved, and normal computers are far too slow. But scientists are building a new machine called a quantum computer, and it can solve that exact puzzle quickly.

Worse, a spy can record scrambled messages today and simply wait. Once the spy has a quantum computer, he can unscramble all those saved messages. This waiting game even has a nickname: "harvest now, decrypt later" (grab the locked messages now, unlock them later).

That is why we cannot wait for quantum computers to arrive. Anything secret we send today needs a lock that the future machine still cannot pick. ML-KEM, short for Module-Lattice-Based Key-Encapsulation Mechanism, is that new lock. A group of experts at a place called NIST tested many ideas for years and chose it as the standard in 2024.

> **The grown-up name.** The quantum computer's fast way through the number puzzle is called **Shor's algorithm**. It is a recipe for a quantum computer, and it breaks the number puzzles behind today's Diffie-Hellman and RSA. NIST wrote ML-KEM down in a rule book called [FIPS 203](https://doi.org/10.6028/NIST.FIPS.203), and its design comes from an earlier scheme called [CRYSTALS-Kyber](https://pq-crystals.org/kyber/).

## How Do You Share a Secret Using a Padlock?

Picture an open padlock, the kind that snaps shut with a click and needs a key to open again. Alice wants to receive a secret from Bob. So Alice makes lots of these padlocks, leaves them hanging open, and hands them out to anyone who asks. She keeps only one thing to herself: the little key that opens them.

Bob takes one open padlock, writes a secret number on a card, drops the card in a box, and snaps Alice's padlock shut on it. He mails the locked box back to Alice. Only Alice has the key, so only Alice can open the box and read the number. Now both Bob and Alice know the number, and nobody in between could peek inside.

That padlock-and-box idea is exactly what ML-KEM does, and it comes in three simple steps.

1. **Make the padlocks.** Alice creates a public padlock that anyone can use, called the encapsulation key, and a private key that only she keeps, called the decapsulation key.
2. **Lock a secret inside.** Bob rolls a random secret number, uses Alice's padlock to seal it into a locked box (called the ciphertext), and keeps his own copy of the number.
3. **Unlock it.** Alice opens the box with her private key and reads the same number.

Both sides then run the number through the same recipe to turn it into the final shared key. In the real system, a clever extra step scrambles the number before it travels, but the effect is the same: a random secret ends up shared by both people, and only Alice could ever open the box.

> **The grown-up name.** A padlock-and-box tool like this is called a **key-encapsulation mechanism**, or **KEM**. Its three steps have short names: **KeyGen** makes the keys, **Encaps** locks a fresh secret into a ciphertext, and **Decaps** opens it again. The secret both sides end up with is the **shared secret**.

![Two computers agreeing on a shared secret with a padlock and a locked box]({{site.url_complet}}/assets/article/cryptographie/lattice/ml-kem-eli10-locked-box-handoff.png)

## How Is the Padlock Built So a Robot Cannot Pick It?

Here is the puzzle that makes the padlock so hard to open. Imagine a huge multiplication done in front of everyone, but with a little dust sprinkled on the answer. You pick a small secret number, multiply it by a big number that everyone can see, and then sprinkle a bit of "fuzz" so the answer is slightly off. You show people the big number and the dusty answer, but never your secret. Because of the fuzz, nobody can simply divide to get your secret back.

The open padlock Alice hands out is one of these dusty answers. Her private key is the small secret numbers hidden inside it. To build the lock (going forward) is easy. To pick the lock (working backward from the padlock to the secret) means cleaning off all the fuzz, and nobody knows how to do that quickly, not even a quantum computer.

Here is a tiny worked example with small numbers:

- Secret number: **5**
- Public multiplier everyone can see: **10**
- Tiny fuzz: **2**
- Public answer: 5 times 10, plus 2, equals **52**

If there were no fuzz, you could do 50 divided by 10 and instantly find the secret 5. The fuzz turns a clean 50 into a messy 52, so simple division stops working. The real ML-KEM does not use one number but hundreds of them, all multiplied by a giant grid and all fuzzed together at once. Untangling that many fuzzy sums at the same time is the puzzle that keeps every known computer stuck.

> **The grown-up name.** The fuzzy-sum puzzle is called **Module Learning With Errors**, or **MLWE**. The "fuzz" is the **error**: small random numbers added on purpose. The "big public grid" is a **matrix**, a table of numbers.

![How the padlock is built from a fuzzy multiplication that only goes one way]({{site.url_complet}}/assets/article/cryptographie/lattice/ml-kem-eli10-fuzzy-padlock-concept.png)

## Why Does Bob Lock a Dice Roll Instead of a Real Message?

Think about a spelling test where the teacher must pick words that nobody can plan for. If the teacher let students choose their own test words, a sneaky student could pick easy words on purpose and learn how the grading works. Picking the words at random takes that trick away.

ML-KEM does the same thing on purpose. Bob never locks a message he chose. He locks a fresh random number, like a dice roll. This might seem odd, because you would think the whole point is to send real information. But the job here is only to agree on a shared secret, and a random number does that perfectly.

The reason for the dice roll is safety. If Bob could stuff a chosen message into the box, a clever attacker could craft trick messages, feed them to Alice's lock, and slowly learn how it works. By only ever locking a random number, there is nothing to craft and nothing to learn. The lock stays a mystery.

> **The grown-up name.** This is the difference between a KEM and ordinary **public-key encryption**. In encryption, the sender picks the message. In a KEM, Encaps makes the secret itself, as a fresh random value, and neither side picks it.

## What Is the Double-Check That Catches Cheaters?

Imagine Alice has a magic rule: any given secret number can only ever be packed into a box in one exact way. So when Alice opens a box and reads the number, she can re-pack a brand-new box herself, using that same number and the same steps, and the two boxes should look identical. If her fresh box matches the one Bob sent, she knows Bob packed it honestly. If they do not match, someone tampered with the box along the way.

ML-KEM does exactly this. After Alice unlocks the box and reads the number, she re-locks a fresh box the same way and compares it to the one she received. A match means the message is genuine. A mismatch means trouble.

Here is the clever part: when there is a mismatch, Alice does not shout "this is fake!" Instead she quietly hands back a made-up key that looks completely normal. She builds this fake key from a secret ingredient only she knows, mixed with the box itself, so it always looks like a real shared key.

Why stay silent? Because a cheater's whole plan is to send box after box and watch how Alice reacts. If Alice ever shouted "fake", the cheater would learn something from each shout and slowly figure out her key. By never reacting differently, Alice gives the cheater nothing to go on. This silent trick is what makes ML-KEM safe even against an attacker who gets to send it thousands of tampered boxes.

> **The grown-up name.** Re-locking and comparing comes from the **Fujisaki-Okamoto transform**, a recipe that turns a simple lock into a stronger one. Handing back a fake key is called **implicit rejection**. The simple inner lock, called **K-PKE**, is only safe against a quiet listener. The wrapped lock reaches **IND-CCA2** security, the grown-up name for "safe even when an attacker sends crafted boxes and watches what happens".

![Alice's double-check: re-lock the box, compare, and hand back a fake key if it does not match]({{site.url_complet}}/assets/article/cryptographie/lattice/ml-kem-eli10-double-check.png)

## Why Are There Three Different Sizes?

Bike locks come in different strengths. A thin cable lock is light and easy to carry but easier to cut. A thick chain lock is heavy but very hard to break. You pick the one that matches how worried you are.

ML-KEM comes in three strengths too, with the names ML-KEM-512, ML-KEM-768, and ML-KEM-1024. The bigger the number, the more secret numbers packed inside, and the harder the puzzle is to crack. But bigger also means the padlocks and boxes take more room. Here is a rough idea:

| Strength | Padlock and box size | How safe |
|----------|----------------------|----------|
| ML-KEM-512 | about 800 bytes each | strong |
| ML-KEM-768 | about 1,100 bytes each | stronger (the recommended default) |
| ML-KEM-1024 | about 1,500 bytes each | strongest |

To picture how much bigger this is than the older method: an older key-sharing value called X25519 is only about 32 bytes, smaller than this sentence. ML-KEM padlocks and boxes are dozens of times larger. That extra bulk is the price we pay for a lock a quantum computer cannot pick. The shared secret both sides end up with is always the same small size, just enough to lock up the rest of the conversation.

> **The grown-up name.** The three sizes are called **parameter sets**. Each one aims at a **NIST security category** (a level of strength measured against a well-known lock): ML-KEM-512 at category 1, ML-KEM-768 at category 3, and ML-KEM-1024 at category 5. The exact padlock sizes are 800, 1,184 and 1,568 bytes, the boxes are 768, 1,088 and 1,568 bytes, and the shared secret is always 32 bytes.

## Does the Padlock Also Prove Who Sent It?

Here is one thing the padlock does not do. It keeps the secret safe, but it does not prove who left the open padlock hanging out. A trickster in the middle could take down Alice's padlock, hang up his own that looks just like it, and fool Bob into locking the secret with the wrong padlock. Now the trickster can open the box, not Alice. This sneaky move is called a man-in-the-middle.

To stop it, ML-KEM is used together with a signature, a separate tool that proves who sent something. Think of a wax seal that only Alice can stamp. ML-KEM keeps the secret hidden, and the signature proves who you are talking to. They are two different jobs.

On top of that, people often use ML-KEM alongside an older lock at the same time, as a backup. If one lock ever turned out to be pickable, the other would still hold. Using two locks at once costs almost nothing and buys peace of mind.

> **The grown-up name.** Proving who you are talking to is called **authentication**, and the trickster's move is a **man-in-the-middle attack**. Running ML-KEM next to an older lock is called a **hybrid**. The older lock is usually **X25519**, an elliptic-curve version of Diffie-Hellman.

## Putting It All Together

Let us follow one secret from start to finish, using all the ideas above.

1. **Making the padlocks.** Alice builds a padlock out of a fuzzy multiplication and hands out open copies. The little secret numbers that open it stay hidden with her.
2. **Locking a secret.** Bob rolls a random number, seals it into a box using Alice's padlock, and keeps his own copy of the number.
3. **Unlocking.** Alice opens the box with her private key and reads the same number.
4. **The double-check.** Alice re-locks a fresh box the same way. If it matches Bob's box, she trusts it and both sides turn the number into the same shared key. If it does not match, she quietly hands back a fake key so a cheater learns nothing.
5. **Adding a name and a backup.** A signature proves the padlock came from Alice, and an older lock runs alongside as a safety net.

Every step keeps the secret hidden from anyone listening, and every step leans on the fuzzy puzzle that quantum computers cannot solve. That is how two computers agree on a secret code over a channel where everyone can listen.

## Summary

ML-KEM is a new way for two computers to agree on a shared secret over a public channel, even though a future quantum computer could break the old way. Alice hands out a padlock built from a fuzzy multiplication that only she can undo. Bob locks a random secret number in a box and sends it, and Alice opens it with her private key.

To catch cheaters, Alice re-locks the box herself and compares, and if it does not match she quietly returns a harmless fake key instead of an error.

The lock comes in three sizes, keeps secrets but does not prove who you are talking to, and so it teams up with a signature and often an older lock as backup. The price for this quantum-proof safety is that the padlocks and boxes are bigger than the ones we use today, but for keeping secrets safe for years to come, that is a fair trade.

The diagram below follows one secret through the summary: Alice's padlock, Bob's locked box, and the double-check that ends in either the real key or a quiet fake one.

![ML-KEM summary flow: Alice hands out a fuzzy padlock, Bob locks a random number in a box, Alice opens it, re-locks it to compare, and returns the real key on a match or a fake key otherwise]({{site.url_complet}}/assets/article/cryptographie/lattice/2026-07-03-ml-kem-post-quantum-key-encapsulation-eli10-summary.png)

![Mindmap of ML-KEM for a 10-year-old covering the record-now-crack-later problem, the padlock and box, the fuzzy puzzle, the random secret, the double-check, the three sizes and the need for a signature]({{site.url_complet}}/assets/article/cryptographie/lattice/2026-07-03-ml-kem-post-quantum-key-encapsulation-eli10-mindmap.png)

## Annex

### Key Terms

The table pairs each real word with the picture this article uses for it, so you can reread the article with the grown-up names.

| Term | Definition |
|------|------------|
| **Quantum computer** | A new kind of machine, still being built, that could solve the number puzzle behind today's Diffie-Hellman and RSA very fast. |
| **Harvest now, decrypt later** | A spy's plan to record locked messages today and unlock them once a quantum computer exists. |
| **ML-KEM** | Short for Module-Lattice-Based Key-Encapsulation Mechanism, the way of sharing a secret that NIST chose as a standard in 2024 and wrote down in FIPS 203. |
| **Key-encapsulation mechanism (KEM)** | A padlock-and-box tool: one side hands out a public padlock, the other locks a fresh random secret inside a box, and only the padlock's owner can open it. |
| **Encapsulation key** | The open padlock Alice hands out to anyone. |
| **Decapsulation key** | The private key only Alice keeps, which opens the boxes. |
| **Ciphertext** | The locked box Bob sends back, with the secret number inside. |
| **Shared secret** | The small key both sides end up holding, used to lock up the rest of the conversation. |
| **MLWE** | Module Learning With Errors, the puzzle of finding the secret numbers inside many fuzzy sums at once; it is what makes the padlock hard to pick. |
| **Error (fuzz)** | Small random numbers added on purpose so that nobody can divide the padlock to get Alice's secret back. |
| **Fujisaki-Okamoto transform** | The recipe behind the double-check: Alice re-locks a fresh box from the number she read and compares it with the box she received. |
| **Implicit rejection** | Handing back a fake but normal-looking key when the double-check fails, instead of announcing an error. |
| **Authentication** | Proving who you are talking to; ML-KEM does not do it, so it is paired with a signature. |
| **Man-in-the-middle** | A trickster who swaps in his own padlock so that Bob locks the secret for the trickster instead of Alice. |
| **Hybrid** | Running ML-KEM together with an older lock such as X25519, so the secret stays safe if either lock holds. |

## Frequently Asked Questions

**Q: But why does Bob lock up a random number instead of just sending the secret he wants?**

Because the only job here is for both sides to end up holding the same secret, and a random number does that just as well as a chosen one. Choosing the contents would make things less safe. If Bob could pack a message he picked, a clever attacker could craft special trick messages, feed them to the lock, and learn how it works from the results. A random number gives an attacker nothing to craft.

Once both sides share the number, they use it as the key to lock up the rest of their conversation.

**Q: What if someone changes the box while it is on its way to Alice?**

Alice catches it with her double-check. Because any given number can only be packed into a box one exact way, Alice re-packs a fresh box from the number she read and compares it to the one she got. A tampered box will not match.

When that happens, Alice does not announce the problem. She quietly hands back a fake key that looks real but is useless, so the attacker cannot tell that anything went wrong and learns nothing.

**Q: How does this help in real life?**

Almost every time you visit a website that starts with a little padlock icon, your computer and the website first agree on a secret key, then use it to scramble everything you send. That secret-sharing step is exactly what ML-KEM protects.

Without it, a spy who records your traffic today could unlock it years from now with a quantum computer, exposing your passwords, messages, and payments. Switching to ML-KEM now keeps those secrets safe even against a machine that does not exist yet.

**Q: What goes wrong if Alice skips the silent double-check?**

Then ML-KEM would only be safe against someone who just quietly listens, not against someone who actively sends fake boxes. An attacker could send box after box, each changed a little, and watch whether Alice's answer works or fails. Every success or failure would leak a tiny clue about her private key, and after enough tries the attacker could piece the key together.

The double-check, plus the silent fake key on a mismatch, is what removes those clues and keeps the lock safe against an active cheater.

**Q: Can you give me another example of sharing a secret without saying it out loud?**

Think of a mailbox with a slot on top. Alice owns the mailbox and keeps the only key. Anyone can walk up and drop a letter through the slot, but only Alice can open the box and take letters out. If Bob drops a card with a random number through the slot, only Alice can read it, even though the mailbox stood in public the whole time.

ML-KEM works like a mailbox that a quantum computer still cannot break into, so the number Bob drops in stays a secret between the two of them.

## Gaps

These are the points this simple version leaves open, for a reader or the author to check against the standard before relying on them.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The size table rounds the padlocks and boxes to about 800, 1,100 and 1,500 bytes, while the exact values are 800 and 768, 1,184 and 1,088, and 1,568 and 1,568 bytes. | The largest size is rounded down by almost 70 bytes, and the padlock and the box are not always the same size. | The sizes table of [FIPS 203](https://doi.org/10.6028/NIST.FIPS.203). |
| The article says Alice always reads the same number Bob locked, but lattice decryption is only correct with overwhelming probability. | A very rare decryption failure exists in the real scheme and is part of its security analysis: FIPS 203 Table 1 puts it at about one chance in 2<sup>139</sup> for ML-KEM-512, 2<sup>165</sup> for ML-KEM-768 and 2<sup>175</sup> for ML-KEM-1024. | The correctness discussion in [FIPS 203](https://doi.org/10.6028/NIST.FIPS.203) and the technical article. |
| The dice-roll section says a chosen message would let an attacker learn how the lock works, and that locking a random number leaves "nothing to craft". An attacker can still send crafted boxes, whatever number an honest Bob rolled. FIPS 203 Section 3.2 credits the protection against crafted boxes to the Fujisaki-Okamoto transform, that is the double-check and the fake key, and the random number matters because Bob's locking steps are derived from it, which is what lets Alice re-lock and compare. | The simple reason given may suggest that randomness alone stops cheaters. | The sections on the Fujisaki-Okamoto transform in [FIPS 203](https://doi.org/10.6028/NIST.FIPS.203) and the technical article. |
| "Using two locks at once costs almost nothing" has no source, and a hybrid does add the older lock's bytes and work. In the TLS group X25519MLKEM768, X25519 adds 32 bytes to each side's share, giving 1,216 bytes from the client and 1,120 from the server. | The cost of a hybrid is small next to ML-KEM's own size, but it is not zero. | [RFC 10024](https://www.rfc-editor.org/rfc/rfc10024), August 2026, accessed 2026-12-29, Sections 4.1 and 4.2, and the hybrid discussion in the site's migration roadmap article. |
| The FAQ says the website padlock step is exactly what ML-KEM protects, without a source saying which sites and browsers use ML-KEM today. | It describes the job ML-KEM is meant for, not a measured deployment. Cloudflare reported in October 2025 that the majority of human traffic it serves used post-quantum key agreement, so at that date ML-KEM protected that step on many connections but not yet on all of them. | Cloudflare, [State of the post-quantum Internet in 2025](https://blog.cloudflare.com/pq-2025), 28 October 2025, accessed 2026-12-29, and the site's post-quantum overview article listed below. |
| The "grown-up name" asides (Shor's algorithm, KEM, KeyGen, Encaps, Decaps, MLWE, Fujisaki-Okamoto, implicit rejection, K-PKE, IND-CCA2, security categories, exact sizes, X25519) were added from the technical companion article in December 2026. | They are background for looking terms up, and each should match the standard's own wording. | [FIPS 203](https://doi.org/10.6028/NIST.FIPS.203) and the technical article linked below. |

## References

- [FIPS 203: Module-Lattice-Based Key-Encapsulation Mechanism Standard (NIST, 2024)](https://doi.org/10.6028/NIST.FIPS.203)
- [ML-KEM, the Module-Lattice Key-Encapsulation Standard (FIPS 203): the full technical version of this article]({{site.url_complet}}/2026/06/29/ml-kem-fips-203-post-quantum-key-encapsulation/)
- [CRYSTALS-Kyber, the design ML-KEM is based on](https://pq-crystals.org/kyber/)
- [NIST Post-Quantum Cryptography project](https://csrc.nist.gov/projects/post-quantum-cryptography)

### Related articles

- [ML-KEM — The Module-Lattice Key-Encapsulation Standard (FIPS 203)]({{site.url_complet}}/2026/06/29/ml-kem-fips-203-post-quantum-key-encapsulation/)
- [How Computers Sign Messages That Even a Quantum Computer Cannot Fake — Explained for a 10-Year-Old]({{site.url_complet}}/2026/07/03/ml-dsa-post-quantum-signatures-eli10/)
- [Post-Quantum Cryptography in 2026 — The Algorithms, What They Do and Who Deploys Them]({{site.url_complet}}/2026/10/29/post-quantum-cryptography-algorithms-overview/)
- [Signal's Post-Quantum Protocol - The PQXDH Handshake and the Triple Ratchet, Read from the Code]({{site.url_complet}}/2026/12/04/signal-post-quantum-pqxdh-spqr-triple-ratchet/)
- [From Post-Quantum Deadlines to a Migration Roadmap - Inventory, Hybrids, Parameter Sets and Suppliers]({{site.url_complet}}/2026/12/04/post-quantum-migration-roadmap-inventory-hybrids-suppliers/)
