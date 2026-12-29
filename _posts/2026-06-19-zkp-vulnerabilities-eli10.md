---
layout: post
title: "How Zero-Knowledge Proofs Get Hacked — Explained for a 10-Year-Old"
date: 2026-06-19
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: cryptography security ZKP eli10
tags: zkp zero-knowledge-proof vulnerability analogy explainer
description: A simple guide to the main ways zero-knowledge proof systems have been broken, explained with everyday analogies about magic locks, bakers, and inspectors.
image: /assets/article/blockchain/zkp/2026-06-19-zkp-vulnerabilities-eli10-mindmap.png
isMath: false
isMermaid: true
---

Imagine a safe that can tell you "yes, this person knows the right combination" without ever showing anyone the combination. That sounds useful. But what if the safe had a hidden flaw that let a burglar claim to know the combination even when they did not? That is what happened, several times, to a type of computer technology called a zero-knowledge proof. This article explains what went wrong, using simple everyday examples.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What Is a Zero-Knowledge Proof, and Why Does It Matter?

Picture a baking competition. You invented a secret cookie recipe, and you want to prove your cookies taste amazing without giving the recipe to your rival.

So you bake a batch in front of the judge. The judge tastes them and says: "Yes, these are amazing." The judge now knows your cookies are great. But the judge still does not know your recipe. You proved something real without revealing your secret.

A zero-knowledge proof, or **ZK proof** for short, works the same way on a computer. You want to prove you know a secret, such as a password, a private key or a hidden number, without revealing the secret itself. A computer program called the **inspector** checks your proof; its real name is the "verifier". If the inspector says "yes, valid," the proof is accepted.

This technology is used in blockchain systems to move money securely, keep transactions private, and run what are called "ZK rollups". A ZK rollup is a mini-blockchain that bundles thousands of transactions together and sends a single proof to a bigger blockchain.

The problem is this: the systems that create and check these proofs are complicated software. Complicated software has bugs. Some bugs are harmless. But in a ZK system guarding millions of dollars, a bug can let an attacker convince the inspector that something false is true. When that happens, money disappears.

Here are the five main ways it has gone wrong in real systems.

---

## Bug 1 — The Factory Forgot to Change the Default Password

Think about a brand-new bike lock you buy at a shop. It comes with a default combination: 0-0-0-0. The instructions say "change the combination before you use it." If you forget to change it, anyone who reads the instruction booklet can open your lock.

That is exactly what happened with systems called **[Veil Cash](https://rekt.news/default-settings)** in February 2026 and **[FoomCash](https://rekt.news/the-unfinished-proof)** six days later. These were programs that let people make private payments using ZK proofs. Before you can use a ZK proof system, you have to run a special ceremony to set secret random numbers. Think of this ceremony as "changing the combination on the lock." These teams forgot to run the ceremony. Their systems shipped with the factory default: a known, public number that anyone could look up.

An attacker read about this and made 29 fake proofs in a few seconds. Each fake proof told the inspector: "Yes, this person is allowed to withdraw money." The inspector had no way to tell the proofs were fake, because the lock had never been properly set up. The attacker drained the first system for about $5,000$. Then the attacker published a description of how it worked. Six days later, a different attacker read that description and used the same trick on FoomCash, stealing over two million dollars.

```
  CORRECT setup                       BROKEN setup (Veil Cash / FoomCash)
  ─────────────────────────────       ─────────────────────────────────────
  Factory sets a random secret        Factory ships with default secret
  Secret is destroyed after setup     Default secret is in the manual
  Inspector knows: "only someone      Inspector checks: "did they use
  with the right proof can open"      the default?" Anyone can => PASS
```

**The lesson:** A ZK system must be set up with a random secret that nobody knows. If you skip that step, the whole security of the system vanishes.

---

## Bug 2 — Peeking at the Test Questions Before the Test

Suppose you have a spelling test tomorrow. The rules say the teacher picks the words randomly on test day. But imagine you found a way to overhear the teacher preparing the list the night before. You could memorise exactly those words and ace the test, even if you cannot spell most other words.

In ZK proofs, the inspector tests the prover by asking random questions (called **challenges**). The system turns this into a non-interactive process: instead of asking questions live, it uses a mathematical function called a hash. Think of a hash as a blender: you put ingredients in, you get a smoothie out, and you cannot un-blend it back. The prover feeds their work into the blender. The blender output becomes the challenge.

The bug called **Frozen Heart** happens when the prover can sneak in one of their values *after* seeing the challenge, instead of *before*. A security team called [Trail of Bits](https://blog.trailofbits.com/2022/04/15/the-frozen-heart-vulnerability-in-bulletproofs/) discovered it in 2022, and it was found again many more times after that. It is like being allowed to peek at the blended smoothie and then change an ingredient to make the smoothie come out exactly right. The prover can now create a proof that passes the inspector's check for a completely wrong answer.

This bug was found in **six different ZK virtual machine systems** between September 2025 and March 2026 by researchers at [OtterSec](https://osec.io/blog/2026-03-03-zkvms-unfaithful-claims/). It was also found twice in the same Solana program (a system handling private token transfers) within 60 days, in April 2025 and again in June 2025. None of these were exploited, so no money was stolen, but in each case a skilled attacker could have produced a completely fake proof that would have been accepted.

```
  Correct order                        Frozen Heart (bug)
  ─────────────────────────────        ──────────────────────────────
  Prover puts A, B, C into blender     Prover puts A, C into blender
  Gets challenge Q = blend(A,B,C)      Gets challenge Q = blend(A,C)
  Cannot change A, B, C after          Prover now picks B to fit Q
  => proof is honest                   => fake proof accepted
```

**The lesson:** All the prover's values must go into the blender before the challenge comes out. Leaving any value out is like letting the prover cheat on the test.

---

## Bug 3 — Writing "Something" Instead of the Right Answer

Imagine a recipe checker who is supposed to verify that a baker followed a chocolate cake recipe exactly. The checker's rule says: "write the amount of flour used." But the checker never checks whether the written amount matches what is in the cake. The baker could write "500 grams" or "a handful" or "shoelace" and the checker would stamp "approved" regardless.

In ZK systems, values are stored in special numbered slots inside the proof. Creating a slot and restricting what can go in it are two separate steps. The bug called **"assigned but not constrained"** happens when a developer creates a slot but forgets to add the rule that checks what is in it.

This happened three times in real ZK bridge systems (bridges move money between different blockchains):

- **[zkSync Lite](https://medium.com/immunefi/zksync-insufficient-proof-verification-bugfix-review-dcd57944d0e2)** (October 2023): The system encodes the size of a money transfer as a special compact number. A slot was created for part of this number, but no rule said the slot had to hold the correct value. An attacker could write any number they wanted for the transfer amount, and the inspector would accept the proof. A researcher named LonelySloth found this before anyone stole money and received a $200,000$ reward.

- **[zkSync Era](https://blog.chainlight.io/uncovering-a-zk-evm-soundness-bug-in-zksync-era-f3bc1b2a66d8)** (September 2023): The system moves money between the main Ethereum blockchain and its own mini-blockchain. The amount of money in a withdrawal was split into two parts: a lower part and an upper part. The upper part had no rule checking it. An attacker could burn 1 cent of real money by writing "1 cent" in the lower part, and then claim a huge withdrawal by writing "100,000 ETH" in the upper part. The inspector would accept the proof. A team called ChainLight found this and received a 50,000 dollar reward. At the time, the system held about 1.9 billion dollars.

- **Aztec Connect** (September 2023): Users pool money into shared investment moves. When users get their share back, the circuit calculates "your share of the total." A leftover number in the calculation was never checked to be in the right range. A malicious manager of the system could have used this to give one user all of the pool's money. A researcher named lucash-dev found it and received a $450,000$ reward.

```
  Slot for flour amount
  ┌──────────────────────────────────────────────────┐
  │  Created? YES                                     │
  │  Value written? YES ("500g")                     │
  │  Rule: value must match the cake's actual flour? │
  │    CORRECT:  YES => Inspector checks the cake    │
  │    BUGGY:    NO  => Inspector stamps approved    │
  │              regardless of what the cake has     │
  └──────────────────────────────────────────────────┘
```

**The lesson:** Creating a slot in a ZK proof is not enough. You must also add a rule that forces the correct value into the slot.

---

## Bug 4 — The Inspector Who Just Stamps Everything "Approved"

Suppose a museum hires a security guard whose job is to check tickets at the entrance. One day, someone sneaks in and replaces the real guard with a mannequin that has a rubber stamp in its hand. The mannequin stamps every ticket "approved." Hundreds of people who never bought a ticket walk right in.

This is the simplest possible bug: the function that is supposed to check the proof checks nothing.

**ZKSwap** (July 2025) was a ZK bridge that let users swap tokens. It had an emergency exit feature: if the system stopped working, users could submit their own proof to withdraw money directly. The function that checked these emergency proofs started with two words: `return true`. That means: "without looking at anything, tell the caller that the proof is valid."

An attacker found this. They submitted 15 fake proofs for 15 different types of tokens. Each fake proof was accepted immediately. The attacker withdrew about five million dollars in roughly thirteen minutes. The rollup had been inactive for five months, and nobody had noticed the rubber-stamp guard.

**The lesson:** An inspector who always says "approved" provides no security at all. Test systems by sending obviously wrong proofs and making sure they are rejected.

---

## Bug 5 — The Teacher Who Only Grades the First Page

Suppose you hand in a 32-page homework assignment. The teacher says "I'll only grade page 1, but I'll give you full marks for all 32 pages." That is a deal. But what if you knew about this rule? You would hand in one correct page and 31 blank (or fabricated) pages. You still get full marks.

In ZK rollup bridges, a batch of transactions is sent together as a big block. The ZK proof covers the whole block. But the smart contract on the main blockchain has to process each transaction to transfer the money. The number of transactions to process is set by a variable.

**[Aztec Connect](https://slowmist.medium.com/analysis-of-the-2-19-million-asset-theft-from-aztec-connect-d867c59b1fc6)** (June 14–15, 2026) was a deprecated ZK privacy bridge. Its smart contract read the "how many to process" variable directly from the data the attacker sent, without checking the ZK proof to confirm that number. The ZK proof covered all 32 pages. But the attacker set the variable to "1." The smart contract processed only page 1, then gave out credits for all 32 pages.

The attacker filled pages 2 through 32 with fake deposits that said "give me a lot of money." The smart contract skipped those pages. But the L2 system (the mini-blockchain) saw those pages in the proof and thought the deposits were real. It credited the attacker with a fake balance. The attacker then submitted legitimate withdrawal proofs to cash out that fake balance, draining real money from the bridge.

In two days, two separate attackers used this to steal about $2.28$ million total.

```
  Block of 32 transaction slots:
  ┌────────────────────────────────────────────────────────────────┐
  │ slot 1:  valid noop transaction     ← main chain processes this│
  │ slot 2:  FAKE deposit: give me $1M  ← main chain SKIPS        │
  │ slot 3:  FAKE deposit: give me $1M  ← main chain SKIPS        │
  │  ...                                                           │
  │ slot 32: FAKE deposit: give me $1M  ← main chain SKIPS        │
  └────────────────────────────────────────────────────────────────┘
  ZK proof: covers all 32 slots => says "valid"
  Main chain: only looks at 1 slot, then says "all done, give credits"
  Mini-chain: credits the attacker for all 32 fake deposits
  Attacker: withdraws the fake balance as real money
```

**The lesson:** The main blockchain must only process the exact same transactions that the ZK proof covers. Any number that controls how many transactions get processed must be locked inside the proof.

---

## Putting It All Together

Let us walk through the full picture in one short story.

Imagine a magical bank vault. The vault uses a ZK proof system so that only the right person can withdraw money, without ever revealing their PIN. To keep money safe, five things must all work correctly at the same time:

1. The vault must be set up with a secret random code of its own, not the factory default.
2. The vault's tests must ask their questions in a way the customer cannot predict.
3. Every field in the proof form must be checked for the right content, not just for being filled in.
4. The vault's inspector must read and check the proof.
5. The vault must process exactly the transactions the proof says, no more and no less.

In the real incidents above, each of these five steps failed at least once: bug 1 broke step 1, bug 2 broke step 2, and so on up to bug 5, which broke step 5. In each case, someone was able to pretend they had the right PIN and withdraw money they did not own.

The good news is that bugs 2 and 3 were found by security researchers before any attacker used them. Those researchers were paid rewards to find the bugs early. One of the systems they protected, zkSync Era, held about 1.9 billion dollars at the time.

---

## Conclusion

Zero-knowledge proof systems let you prove you know a secret without revealing the secret. Real systems have been broken in five main ways: forgetting to set up the random secret, letting the prover peek at the test questions, creating form fields without checking what goes in them, the inspector rubber-stamping every proof, and the main blockchain processing fewer transactions than the proof covers. Some of these bugs were exploited and money was stolen. Others were found by researchers first and fixed safely.

The diagram below sorts the five bugs by what happened next. Each box in the middle is one kind of bug; its arrow leads to whether attackers used it or researchers found it first.

```mermaid
flowchart TD
    Z["ZK proof: prove you know a secret without showing it"]
    Z --> B1["Bug 1: the random secret was never set up"]
    Z --> B2["Bug 2: the prover peeks at the test questions"]
    Z --> B3["Bug 3: a slot is filled in but never checked"]
    Z --> B4["Bug 4: the inspector stamps every proof"]
    Z --> B5["Bug 5: the main chain processes fewer transactions than the proof covers"]
    B1 --> X["Used by attackers: money stolen"]
    B4 --> X
    B5 --> X
    B2 --> F["Found by researchers first: fixed before any theft"]
    B3 --> F
```

![Mindmap of the five ZK proof bugs for young readers: default secret, peeking at the test questions, unchecked slots, the rubber-stamp inspector and the teacher who grades one page, each with its real incidents]({{site.url_complet}}/assets/article/blockchain/zkp/2026-06-19-zkp-vulnerabilities-eli10-mindmap.png)

## Annex

### Key Terms

The table gives the grown-up word for each idea in this article, with a plain-language meaning.

| Term | Definition |
|------|------------|
| **Zero-knowledge proof (ZK proof)** | A way to prove you know a secret, such as a password or a hidden number, without showing the secret itself. |
| **Prover** | The one who makes the proof, like the baker who shows the cookies but keeps the recipe. |
| **Verifier** | The program that checks the proof, called the inspector in this article. If it says "valid", the proof is accepted. |
| **Setup ceremony** | A step where secret random numbers are made and then thrown away before the system is used. Veil Cash and FoomCash skipped it and kept the factory default. |
| **Challenge** | A random question the inspector asks the prover. The prover must not know it in advance. |
| **Hash** | A math blender: ingredients go in, a smoothie comes out, and nobody can un-blend it. ZK systems use its output as the challenge. |
| **Frozen Heart** | The bug where the prover can change one of its values after seeing the challenge, because that value was left out of the blender. |
| **Constraint** | A rule that forces a slot in the proof to hold the right value. A slot without one can hold anything ("assigned but not constrained"). |
| **ZK rollup** | A mini-blockchain that bundles many transactions and sends one proof to a bigger blockchain. |
| **Bridge** | A system that moves money between two blockchains. Several of the bugs in this article were in ZK bridges. |
| **Bug bounty** | A reward paid to someone who finds a security problem and reports it instead of using it. |
| **White-hat** | A security researcher who acts like a friendly burglar: they find the way in and give the money back. |

---

## Frequently Asked Questions

**Q: But why do we use ZK proofs at all? Can't we just use normal passwords?**

Normal passwords have a problem: every time you use them, you have to send them somewhere to be checked. That means they can be stolen in transit or from the server that stores them.

A ZK proof lets you prove you know the password without ever sending it. The inspector checks your proof, confirms it is valid, and never learns the actual password. For some uses, especially in blockchain systems where there is no central server you can trust, this is very useful.

**Q: What if a bug is found after money has already been stolen? Can it be recovered?**

Sometimes yes, sometimes no. In the Veil Cash and FoomCash cases, the attackers were "white-hats", security researchers acting like friendly burglars, who returned most of the money. In the ZKSwap and Aztec Connect cases, the money was not returned.

Blockchain transactions are irreversible by design: once someone receives funds, there is no bank to call and undo the transfer. This is why finding bugs early, before an attacker does, matters so much. The researchers who found the zkSync Era bug before any theft likely saved close to two billion dollars in user funds.

**Q: What is a bug bounty, and why would companies pay people to find bugs?**

A bug bounty is a reward a company offers to anyone who finds and reports a security problem honestly, without exploiting it. The logic is: it is cheaper to pay a researcher $200,000$ to find a bug than to lose millions to a thief who finds the same bug first.

In the cases above, companies paid researchers who reported bugs responsibly $450,000$ for Aztec, $200,000$ for zkSync Lite and $50,000$ for zkSync Era. Those payments sound large, but the at-risk money in each case was hundreds of millions to nearly two billion dollars.

**Q: What happens if the ZK system is turned off? Is the money safe then?**

Not automatically. When a ZK bridge is "deprecated" (turned off), the code does not disappear. It stays on the blockchain forever, and if there is still money in it, anyone can still call the code.

Both ZKSwap and Aztec Connect were exploited after they were turned off: ZKSwap after five months of inactivity, Aztec Connect after three years. When a bridge stops being used, the correct thing to do is to help all users withdraw their funds, then formally pause or disable the smart contract so it cannot be called anymore. Simply stopping updates is not enough.

**Q: Can you give me another example of the "form field with no check" bug?**

Sure. Imagine a school where students submit homework in sealed envelopes. The teacher's rule is: "I'll open the envelope and check that a number is written inside, then I'll trust that number is the student's score and enter it in the grade book."

The teacher never compares the number to the actual homework, so a student could write "100" on a blank sheet of paper, seal the envelope, and get full marks.

The "form field" bug in ZK proofs works the same way. A slot is created for a value, the value is written in, but the circuit never checks whether the written value matches the real computation. Anyone who submits a proof can write their preferred number in that slot and the system accepts it.

**Q: Is it possible to make a ZK system with no bugs at all?**

No software is guaranteed to have zero bugs. However, the chance of having important bugs can be made very small. The best methods include:

- having many different security teams review the code;
- using mathematical tools that automatically check whether all the form-field rules are in place;
- running programs that test thousands of random fake inputs to see if any are incorrectly accepted;
- offering high bug-bounty rewards so that researchers are motivated to look hard.

None of these guarantees perfection, but together they have already prevented several major thefts.

## Gaps

Some points in this article rest on sources it does not link, or simplify the facts more than a reader checking them should accept; the table lists them for the author to verify.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The September 2023 Aztec Connect claim-proof bug (the $450,000$ reward and the "malicious manager" who could give one user the whole pool) is cited from a HackMD post-mortem with no link. | The reward and the attack described in bug 3 cannot be checked from this article. | Find the HackMD write-up and the Immunefi bugfix review named in the technical companion, [Zero-Knowledge Proof Vulnerabilities]({{site.url_complet}}/2026/06/19/zkp-vulnerability-taxonomy/), and link them. |
| The first Solana ZK ElGamal bug (April 2025) is counted in bug 2, but only the June 2025 post-mortem is in the references. | The "twice within 60 days" claim rests on a source this article does not list. | Add Solana's May 2025 post-mortem, which the technical companion article links. |
| Bug 2 says Frozen Heart "was found again many more times" after 2022 without naming where. | A reader cannot tell which cases are meant beyond the six zkVMs and the Solana program. | Compare with [The Frozen Heart Vulnerability in Bulletproofs (Trail of Bits)](https://blog.trailofbits.com/2022/04/15/the-frozen-heart-vulnerability-in-bulletproofs/) and the companion's list (SnarkJS, gnark, Dusk PLONK). |
| The FAQ says the zkSync Era finders "likely saved close to two billion dollars" and that the money at risk was "hundreds of millions to nearly two billion dollars" in each bounty case. | The technical companion gives about $5$M of TVL at risk for the Aztec claim-proof bug, and says the zkSync Era attack also needed control of the sequencer and a 21-hour delay. | Check each amount against [ChainLight's zkSync Era write-up](https://blog.chainlight.io/uncovering-a-zk-evm-soundness-bug-in-zksync-era-f3bc1b2a66d8) and [Immunefi's zkSync Lite review](https://medium.com/immunefi/zksync-insufficient-proof-verification-bugfix-review-dcd57944d0e2). |
| Bug 4 says the ZKSwap attacker withdrew about five million dollars "in roughly thirteen minutes". | The companion article gives thirteen minutes between the exploit contract's deployment and the first withdrawal, which is not the length of the whole drain. | Read the timeline in [Blockaid's ZKSwap analysis](https://www.blockaid.io/blog/how-zkswaps-5m-exploit-couldve-been-prevented-with-onchain-monitoring). |
| The FAQ calls the Veil Cash and FoomCash attackers "white-hats" who returned most of the money. | The companion article says one FoomCash actor kept about $320$K as a bounty and the net loss was about $420$K, which is more mixed than the FAQ suggests. | Check [Rekt News, Default Settings](https://rekt.news/default-settings) and [Rekt News, The Unfinished Proof](https://rekt.news/the-unfinished-proof). |
| Bug 1 says every ZK proof system needs a setup ceremony before use. | Only proof systems with a trusted setup need one, such as Groth16, which Veil Cash and FoomCash used; transparent systems such as STARKs and Halo have no secret setup at all, so the sentence would be true with "this kind of ZK proof system". | [Ben-Sasson, Bentov, Horesh, Riabzev, "Scalable, transparent, and post-quantum secure computational integrity" (ePrint 2018/046)](https://eprint.iacr.org/2018/046) (2018, not opened for this review) and [Bowe, Grigg, Hopwood, "Recursive Proof Composition without a Trusted Setup" (ePrint 2019/1021)](https://eprint.iacr.org/2019/1021) (2019, not opened for this review) |
| Bug 1 says the Veil Cash attacker "published a description of how it worked" and that the FoomCash attacker read it six days later. | The write-up Rekt News points to is an analysis by CoinsBench, not by the attacker, and "six days" is the gap between the two attacks (20 and 26 February 2026). Rekt also notes that the Veil Cash attacker returned the funds. | [Rekt News, "The Unfinished Proof"](https://rekt.news/the-unfinished-proof) (2026-03-04, accessed 2026-12-29) |
| Bug 2 says Trail of Bits "discovered" Frozen Heart in 2022. | Trail of Bits named the bug class and disclosed it in seven code libraries, but writes that it did not discover it and credits earlier work by Bernhard, Pereira and Warinschi. | [Trail of Bits, "Coordinated disclosure of vulnerabilities affecting Girault, Bulletproofs, and PlonK"](https://blog.trailofbits.com/2022/04/13/part-1-coordinated-disclosure-of-vulnerabilities-affecting-girault-bulletproofs-and-plonk/) (2022-04-13, accessed 2026-12-29) |
| The FAQ says Aztec Connect was exploited "after three years" of inactivity. | Aztec Connect stopped taking deposits on 21 March 2023 but kept its sequencer running until 31 March 2024, so in June 2026 it had been without its operator for about two years and two months. | [Aztec Connect sunset, Aztec documentation](https://docs.aztec.network/aztec_connect_sunset) (undated, accessed 2026-12-29) |

## References

- [Veil Cash / FoomCash — Rekt News Default Settings](https://rekt.news/default-settings)
- [FoomCash — Rekt News The Unfinished Proof](https://rekt.news/the-unfinished-proof)
- [zkSync Lite Proof Verification Bugfix — Immunefi Medium](https://medium.com/immunefi/zksync-insufficient-proof-verification-bugfix-review-dcd57944d0e2)
- [zkSync Era Soundness Bug — ChainLight Blog](https://blog.chainlight.io/uncovering-a-zk-evm-soundness-bug-in-zksync-era-f3bc1b2a66d8)
- Aztec Connect claim proof bug write-up (HackMD post-mortem), September 2023
- [Aztec Connect Bridge Exploit — SlowMist](https://slowmist.medium.com/analysis-of-the-2-19-million-asset-theft-from-aztec-connect-d867c59b1fc6)
- [ZKSwap Exploit Analysis — Blockaid](https://www.blockaid.io/blog/how-zkswaps-5m-exploit-couldve-been-prevented-with-onchain-monitoring)
- [OtterSec zkVM Fiat-Shamir Disclosures](https://osec.io/blog/2026-03-03-zkvms-unfaithful-claims/)
- [Solana ZK ElGamal Post-Mortem June 2025](https://solana.com/news/post-mortem-june-25-2025)
- [Claude Code](https://claude.com/product/claude-code)

### Related articles

- [Zero-Knowledge Proof Vulnerabilities — A Technical Classification of Soundness, Completeness, and Protocol Failures]({{site.url_complet}}/2026/06/19/zkp-vulnerability-taxonomy/)
- [Zero-Knowledge Proof Hacks — A Documented Record of Exploits and Vulnerabilities (2023–2026)]({{site.url_complet}}/2026/06/19/zkp-hacks-history/)
- [Zero-Knowledge Proof Failures in Cross-Chain Bridges — Exploits, Vulnerabilities, and Bug Bounties]({{site.url_complet}}/2026/06/19/zkp-cross-chain-bridge-hacks/)
- [Main Concept Behind Zero-Knowledge Proof]({{site.url_complet}}/2024/06/17/zero-knowledge-proof-main-concepts/)
- [The GKR Protocol — How to Check a Million Calculations Without Doing Them]({{site.url_complet}}/2026/06/19/gkr-protocol-explained/)
