---
layout: post
title: "Is Aztec's Note Encryption Constrained? AES-128, the Three Delivery Modes and What Each One Proves"
date:   2026-09-30
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: blockchain aztec cryptography
tags: aztec noir aes-128 encryption notes privacy zero-knowledge circuit
description: "Whether Aztec proves note encryption in-circuit: what onchain_constrained guarantees, where the AES-128 constraints live, and what the other two modes skip."
image: /assets/article/blockchain/aztec/aztec-note-encryption-constrained.png
isMath: false
isMermaid: true
---

[Aztec](https://aztec.network/) is a privacy-focused Layer 2 on Ethereum. A contract there has a private side, proved on the user's own device over encrypted *notes* that only their owner can read, and a public side executed by a sequencer. When a private function creates a note for somebody, it does not hand it over directly: it encrypts the note and publishes or transmits the ciphertext, and the recipient's wallet finds it later by trial decryption. [An earlier article]({{site.url_complet}}/2026/09/08/how-aztec-works-private-execution-model/) covers that execution model.

This one answers a narrower question that came up while reviewing a token implementation, and which the framework's own vocabulary makes easy to get wrong. The encryption is AES-128. A note delivery can be *constrained* or *unconstrained*. So: when a delivery is constrained, is the AES-128 encryption itself proved inside the circuit, or does the circuit merely prove something about the plaintext while the encryption happens outside it?

The answer is yes, and it is worth having the evidence rather than the conclusion, because the cost of that guarantee is the single largest line item in a note-heavy Aztec contract.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article uses the following mechanisms from cryptography and from Aztec's design without deriving them.

- **Arithmetic circuits and their cost.** A private function is compiled into an arithmetic circuit over a large prime field, and the user's device proves that every constraint holds. Additions and multiplications of field elements are native and cheap; byte and bit operations have to be decomposed and cost many constraints. [The article on gate costs]({{site.url_complet}}/2026/09/18/aztec-gate-count-optimization-private-functions/) gives the figures.
- **AES-128.** A symmetric block cipher, standardised by NIST in [FIPS 197](https://csrc.nist.gov/pubs/fips/197/final), that encrypts 16-byte blocks under a 128-bit key through rounds of S-box substitutions and operations over GF(2⁸); the same key decrypts. Aztec derives the key and the initialisation vector from a shared secret, so only the recipient can recompute them.
- **ECDH on the Grumpkin curve.** The sender combines a fresh ephemeral private key with the point behind the recipient's address to obtain a shared secret that the recipient can recompute with its own key. [The article on ephemeral keys]({{site.url_complet}}/2026/09/17/aztec-ephemeral-keys-ecdh-encryption-post-quantum/) covers the derivation and the curve.
- **Oracles and unconstrained code.** A Noir circuit can call out to the private execution environment through an oracle, or run an `unconstrained` function; the value that comes back is not proved unless the circuit checks it afterwards. [The randomness article]({{site.url_complet}}/2026/09/17/aztec-randomness-notes-oracle-unconstrained/) shows the same pattern for random values.
- **Notes, encrypted logs and discovery tags.** A note created for someone is sent as an encrypted message, published as a log marked with a tag that the recipient's wallet knows how to compute, so it can find its messages without decrypting every log. The [hub article on Aztec's execution model]({{site.url_complet}}/2026/09/08/how-aztec-works-private-execution-model/) explains notes and tagging.
- **Data availability and blobs.** A log posted on-chain ends up in the data an Aztec block publishes to Ethereum, in blob space introduced by [EIP-4844]({{site.url_complet}}/2023/09/26/EIP-4844-Proto-Danksharding/), and is paid for in data-availability gas.

## Why the question is not obvious

Two things make it reasonable to doubt.

The first is that a zero-knowledge circuit is an expensive place to compute anything, and AES is a byte-oriented cipher built from S-box lookups and finite-field operations over GF(2⁸), which is not a natural fit for an arithmetic circuit over a large prime field. A designer would be forgiven for pushing it outside the proof and constraining only a commitment to the result.

The second is that Aztec pushes a great deal outside the circuit. The private execution environment (PXE) answers *oracle* calls from the circuit, and a value obtained that way is unproven by construction; Noir marks those call sites `unsafe` for exactly that reason. Decryption, key derivation, randomness and note discovery all lean on oracles. Encryption sitting alongside them would be entirely in keeping.

## The three delivery modes

Creating a note in `aztec-nr` yields a message that **must** be delivered, and the author chooses how. The three modes are not three prices for the same thing; they buy different guarantees.

| Mode | On-chain data | Proving cost | What it proves about the ciphertext |
|---|---|---|---|
| `offchain()` | none | none | nothing |
| `onchain_unconstrained()` | the log | none | nothing |
| `onchain_constrained()` | the log | encryption **and** tagging | the recipient can find and decrypt it |

The framework's own documentation is explicit about the middle row being a poor trade in most cases: paying for blob space while buying no guarantee is strictly worse than arranging offchain delivery, if you are willing to build the offchain channel. The first and second rows differ in *where the ciphertext goes*, not in whether anyone proved it was formed correctly.

## What the documentation says

`aztec-nr`'s `note_delivery` documentation states the guarantee for the constrained mode in one sentence:

> **Guarantees:** Recipient will always be able to find correctly encrypted content: both the encryption and the discovery tag are constrained and stored onchain.

And the cost, in the line above it:

> **Costs:** DA gas fees for the encrypted log, proving time overhead for encryption and tagging.

Those two lines answer the question. "Proving time overhead for encryption" is not a phrase that applies to work done outside a proof. The contrast is equally explicit for the cheap mode, which "encrypts messages without constraints and emits them via an oracle call as offchain effects".

Documentation can drift from code, so the next section checks it.

## What the implementation does

The framework keeps its note encryption in one source file, and two imports at the top of that file answer the question on their own. Implementation: `messages/encryption/aes128.nr` in `aztec-nr` v5.2.0, which imports:

```rust
use aztec::oracle::aes128_decrypt::try_aes128_decrypt;   // decryption: an oracle
use std::aes128::aes128_encrypt;                          // encryption: the Noir stdlib
```

`std::aes128::aes128_encrypt` is a Noir **standard library** function. A call to it compiles to constraints in whatever circuit contains it, exactly like a Poseidon2 hash or a field multiplication. The file calls it twice, once for the message body and once for the header:

```rust
let ciphertext_bytes = aes128_encrypt(plaintext_bytes, body_iv, body_sym_key);
// …
let header_ciphertext_bytes = aes128_encrypt(header_plaintext, header_iv, header_sym_key);
```

Decryption is the other case entirely. `try_aes128_decrypt` comes from `aztec::oracle`, so it is an unconstrained call into the PXE, and it is used during note discovery rather than during the transaction that created the note.

That asymmetry is the design, and it points the right way:

```mermaid
flowchart LR
    subgraph S["Sender — in the circuit, proved"]
      P["note plaintext"] --> E["std::aes128::aes128_encrypt"]
      K["ECDH shared secret<br/>to the recipient's address"] --> E
      E --> C["ciphertext"]
    end
    C --> L["log published on-chain"]
    subgraph R["Recipient — in the PXE, unproved"]
      L --> D["oracle: try_aes128_decrypt"]
      D --> N["note stored in the wallet"]
    end
```

The sender must **prove** it encrypted correctly, because the recipient is relying on being able to read the note. The recipient has nothing to prove to anybody: it is trying keys against logs on its own machine, and a failed attempt simply means the log was not for it.

## The constraints are in the contract's circuit, not the protocol's

One correction to the way the question is often phrased: the AES constraints are **not** in Aztec's protocol circuits. They are in the application circuit: the private function of the contract that created the note.

Two independent pieces of evidence:

- **`aztec profile gates` attributes the cost to the contract's functions.** That tool reports application circuits only and knows nothing of the kernels. In the security-token implementation this question arose from, a constrained delivery measured about **20,200 gates**, and it showed up inside `transfer_private_to_private`, `mint_to_private` and `burn` rather than as protocol overhead.
- **AES-128 does not work in public functions.** The framework's limitations page lists AES-128, ECDSA, Blake2s and Blake3 among the primitives the AVM does not implement, so a public function using one fails at transpile time. A primitive that is unavailable in the AVM and available in private functions is, by definition, a circuit primitive.

The practical consequence is that the cost is the contract author's, per call site, and it scales with the number of recipients rather than with the transaction.

## What it costs, and why that shapes designs

A single constrained delivery at roughly 20,200 gates sounds modest next to a private transfer's six-figure total, until a contract delivers several per call. The token this question came from delivers, for one private transfer, the recipient's note, the sender's change note, and a `Transfer` event to two parties. The event's deliveries alone are why its batched transfer cap fell from four recipients to two.

```mermaid
flowchart TD
    T["transfer_private_to_private"] --> A["recipient's note<br/>constrained"]
    T --> B["sender's change note<br/>constrained"]
    T --> C["Transfer event to recipient<br/>constrained"]
    T --> D["Transfer event to issuer<br/>constrained"]
    T --> E["issuer's copies of both notes<br/>offchain, unconstrained"]
```

The design question is therefore never "should encryption be constrained" in the abstract, but *per recipient*: does this particular party need a guarantee that it can read what was sent, or is the sender already motivated to deliver? A change note going back to the sender needs no guarantee against the sender. A note minted to an arbitrary third party does.

## Two details in the source worth knowing

Reading `aes128.nr` for the answer surfaces two decisions that are not in the documentation and that matter to anyone reasoning about the encryption.

**An invalid recipient address does not fail the transaction.** Deriving the shared secret requires the recipient's address to be a valid point on the curve, and roughly half of all field elements are not. Rather than reverting, the library encrypts to a shared secret derived from a *random* valid address. The comment explains why:

> We could simply fail, but that'd introduce a potential security issue in which an attacker forces a contract to encrypt a message for an invalid address, resulting in an impossible transaction — this is sometimes called a 'king of the hill' attack.

The note is then undeliverable, but the transaction is not blocked. This is the mechanism behind a class of confusing failures: a contract that reads an address from state which has not yet been initialised will encrypt to the zero address, which is not a curve point, and the symptom appears far from the cause.

**The ciphertext padding is unconstrained randomness, deliberately.** Message ciphertexts are padded to a fixed length so that a short message is indistinguishable from a long one, and the padding fields come from `unsafe { random() }`, an oracle value that the circuit never checks. The justification is sound and worth stating, because it is the same reasoning that governs every unconstrained value in a private function:

> we assume that the sender wants for the message to be private — a malicious one could simply reveal its contents publicly. It is therefore fine to trust the sender to provide random padding.

A sender that supplies bad padding harms only itself. That is the test for whether an unconstrained value is acceptable: not "is it checked" but "who is hurt if it is wrong".

## Conclusion

The encryption of an Aztec note message is constrained when, and only when, the author asks for it.

- **Under `onchain_constrained()` the AES-128 encryption is proved in-circuit.** The documentation says both the encryption and the discovery tag are constrained; the implementation calls Noir's standard-library `aes128_encrypt`, which compiles to constraints.
- **Decryption is not, and does not need to be.** It runs through an oracle in the recipient's PXE during note discovery, where nobody is relying on the result being provable.
- **The constraints belong to the contract's circuit**, not to the protocol's kernels: the gates are attributed per function, and AES-128 is unavailable in public functions precisely because it is a circuit primitive.
- **The other two modes prove nothing about the ciphertext.** `offchain()` and `onchain_unconstrained()` differ from each other in data availability, not in assurance.
- **The choice is made per recipient.** Ask whether that party needs a guarantee it can read what was sent, or whether the sender is already motivated to deliver.

The diagram summarises these claims: the per-recipient choice, what each delivery mode proves, and where the AES-128 work runs for the sender and for the recipient.

```mermaid
flowchart TD
    Q["Per recipient: does this party need a guarantee it can read the message?"]
    Q -->|"no, the sender is motivated to deliver"| U["offchain() or onchain_unconstrained()"]
    Q -->|"yes, e.g. a third party being minted to"| K["onchain_constrained()"]
    U --> U1["Differ only in data availability"]
    U --> U2["Prove nothing about the ciphertext"]
    K --> E["std::aes128::aes128_encrypt and the tag, proved in-circuit"]
    E --> G["Constraints in the contract's own circuit, counted per function"]
    E --> H["Recipient can always find and decrypt the message"]
    G --> V["AES-128 unavailable in public functions"]
    H --> D["Decryption: oracle in the recipient's PXE, unproved, relied on by nobody"]
```

![Mindmap of Aztec note encryption covering the question, the three delivery modes, the documentation guarantee, the implementation split between stdlib encryption and oracle decryption, where the constraints live, and the cost]({{site.url_complet}}/assets/article/blockchain/aztec/aztec-note-encryption-constrained.png)

## Annex

### Key Terms

The table defines the terms the question and its answer depend on, from the note itself to the unit its cost is measured in.

| Term | Definition |
|------|------------|
| **Note** | A unit of private state on Aztec, held as a commitment in a Merkle tree, whose contents only the owner can read. |
| **Note message** | The encrypted payload that tells a recipient a note exists and what it contains; it must be delivered or the note is unusable. |
| **Constrained** | Computed inside the zero-knowledge circuit, so the proof attests that it was done correctly. |
| **Unconstrained** | Computed outside the circuit, typically by the PXE through an oracle; the proof says nothing about it. |
| **Oracle** | A call from a circuit out to the execution environment, returning a value the circuit has not verified. |
| **PXE** | The private execution environment on the user's own machine, which proves private functions and stores the notes it discovers. |
| **Delivery mode** | The author's choice of how a note message reaches its recipient: `offchain()`, `onchain_unconstrained()` or `onchain_constrained()`. |
| **Discovery tag** | A value attached to a log that lets a recipient's PXE identify candidate messages without decrypting everything on chain. |
| **AVM** | The Aztec Virtual Machine, which executes public functions; it implements a smaller set of cryptographic primitives than private circuits do. |
| **Gate** | The unit of circuit size, and so of the user's proving time; the metric a private function's cost is measured in. |

### Invariants

The table lists the properties the delivery and encryption code keeps, what in the code enforces each one, and what change would break it.

| Invariant | Enforced by | Breaks if |
|---|---|---|
| A recipient of a constrained delivery can decrypt what was sent. | The AES-128 encryption and the tag are computed in-circuit, so the proof covers them. | The delivery mode is changed to `onchain_unconstrained()` or `offchain()`, which prove neither. |
| A note message is never silently dropped. | The message value returned by a note operation must have a delivery method called on it; the compiler warns on an unused value. | The warning is ignored, in which case the note exists on-chain and no wallet can find it. |
| An invalid recipient address cannot block a transaction. | The library substitutes a random valid address rather than reverting when the shared secret cannot be derived. | Removed in favour of an assertion, which would reintroduce the king-of-the-hill denial of service. |
| Ciphertext length reveals nothing about message length. | Padding to a fixed length with unconstrained random fields. | The padding becomes distinguishable from masked data, for example by using a constant instead of randomness. |

### Integration Notes

The rows below are the behaviours a contract author is likely to get wrong when choosing and using a delivery mode, each with what to do about it.

| Behaviour | What an integrator should do |
|---|---|
| A constrained delivery costs proving time on the *user's* device, not gas. | Count deliveries per entry point, and measure with `aztec profile gates` rather than estimating; the per-recipient cost is what caps batch sizes. |
| Encrypting to a party who cannot receive fails late and far from the cause. | Validate any address read from state before using it as a recipient, especially one that may still hold its default value. |
| Decryption is unconstrained, so a contract cannot verify that a recipient read a note. | Do not design a flow whose correctness depends on the recipient having processed a message; use an on-chain effect if the contract must know. |
| AES-128 is unavailable in public functions. | Keep anything requiring encryption in the private half; a design document describing encryption "in public" does not compile. |

## Frequently Asked Questions

**Q: Is the AES-128 encryption of a note message constrained?**

Under `onchain_constrained()`, yes: the framework documents that "both the encryption and the discovery tag are constrained", and the implementation calls Noir's standard-library `aes128_encrypt`, which compiles to circuit constraints. Under `offchain()` and `onchain_unconstrained()` it is not: both encrypt without constraints.

**Q: Why is decryption unconstrained when encryption is not?**

Because the two parties are in different positions. The sender is making a claim somebody else depends on, namely that the ciphertext can be read by its intended recipient, and a claim like that has to be proved. The recipient is trying keys against candidate logs on its own machine, and a wrong result simply means the log was not addressed to it. Nobody relies on the recipient's decryption being provable, so proving it would be pure cost.

**Q: Are the constraints in the protocol circuits or in my contract's circuit?**

In your contract's. Two things show it: `aztec profile gates`, which reports application circuits and not kernels, attributes the roughly 20,200 gates per constrained delivery to the private functions that perform them; and AES-128 is absent from the AVM, so it cannot be used in public functions at all. A primitive available in private functions and unavailable in public ones is a circuit primitive.

**Q: What is the difference between `offchain()` and `onchain_unconstrained()`, if neither proves anything?**

Data availability. `onchain_unconstrained()` posts the encrypted log to the chain, so the recipient can find it later from public data; `offchain()` transmits it out of band and pays nothing for blob space. Neither proves the ciphertext was formed correctly, which is why the framework's documentation treats `onchain_unconstrained()` as the weaker choice of the two whenever an offchain channel is available: it costs money and buys no guarantee.

**Q: A contract encrypts to an address that turns out to be invalid. What happens?**

The transaction succeeds and the note becomes undeliverable. The library derives the shared secret from a randomly chosen valid address instead of reverting, deliberately, to stop an attacker forcing a contract into an impossible transaction; the comment in the source calls this a king-of-the-hill attack. The practical consequence is that the symptom of an uninitialised recipient address appears nowhere near its cause, so addresses read from state are worth validating before use.

**Q: If a constrained delivery is 20,200 gates, when is it wrong to use one?**

When the sender is the party that would suffer from non-delivery. The canonical case is a change note returning to the sender: paying to prove, to yourself, that you encrypted your own note correctly buys nothing. Proving also buys nothing wherever the sender is otherwise motivated to deliver, such as a payment where the recipient withholds goods until the note arrives. Reserve the constrained mode for a recipient who has no recourse, such as a third party being minted to.

## Gaps

The points below are left open by the documentation and the source this article relies on, or rest on measurements and background it brings in without a specific citation.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The two quoted documentation lines (Guarantees, Costs) and the remark that `onchain_unconstrained()` is a poor trade are cited to the documentation's home page, without the page or a reading date. | The documentation is half of the article's evidence, and its wording can change between releases. | Locate the note delivery page in the [Aztec developer documentation](https://docs.aztec.network/) and cite it with the release it describes. |
| The list of primitives the AVM does not implement (AES-128, ECDSA, Blake2s, Blake3) comes from the framework's limitations page, which is not linked. | The second proof that the constraints are in the contract's circuit rests on it, and a later AVM could add an opcode. | Find the limitations page in the [Aztec developer documentation](https://docs.aztec.network/) and check the current AVM opcode list. |
| The figure of about 20,200 gates per constrained delivery was measured on one token, on a `Transfer` event, at `aztec-nr` v5.2.0, and is not split between AES-128, the key derivation and the tag. | A reader cannot tell how the cost scales with message length or which part dominates. | Profile `aes128_encrypt` alone and a full constrained delivery with `aztec profile flamegraph` at the release in use, as described in [Gates on Aztec]({{site.url_complet}}/2026/09/18/aztec-gate-count-optimization-private-functions/). |
| The source was read at tag `v5.2.0` without a commit SHA, and the file's wire format (packing of the ciphertext into fields, the masking and the padding to a fixed number of fields) is not described. | Later releases can change how the ciphertext is laid out and masked, and the Invariants row on padding depends on it. | Read `aztec/src/messages/encryption/aes128.nr` in [AztecProtocol/aztec-nr](https://github.com/AztecProtocol/aztec-nr) at the release in use and pin its commit. |
| The article does not name the AES mode or the padding, and does not count the constraints of the in-circuit AES-128. At v5.2.0 the mode is CBC with PKCS#7 padding: the comments in `aes128.nr` say so, and the Barretenberg backend implements the call as `encrypt_buffer_cbc`. The constraint count is still unmeasured. | The padding adds a full 16-byte block to every 32-byte-aligned plaintext, and the cost grows with the number of blocks. | [Barretenberg `stdlib/encryption/aes128/aes128.hpp`](https://github.com/AztecProtocol/aztec-packages/blob/v5.2.0/barretenberg/cpp/src/barretenberg/stdlib/encryption/aes128/aes128.hpp) (tag v5.2.0, 2026-08-17, accessed 2026-12-29); profile `aes128_encrypt` alone at the release in use. |
| **Correction, verified at v5.2.0:** an invalid recipient fails the transaction under `onchain_constrained()`. The statement in "Two details", the Invariants row and the FAQ answer holds only for `offchain()` and `onchain_unconstrained()`. The random-address fallback in `aes128.nr` runs in every mode, but in constrained mode the tagging step that follows it aborts. `resolve_tagging_strategy` panics with "Cannot resolve a constrained tagging secret for an invalid recipient". A contract-chosen address-derived secret is rejected with "an unconstrained tagging secret cannot back constrained delivery". The handshake registry refuses a recipient that is not on the curve. `onchain_unconstrained()` instead tags the message under a random secret, and `offchain()` derives no tag at all. The `NoteMessage::deliver` doc comment at the same tag repeats the unqualified claim. [The e2e failure article]({{site.url_complet}}/2026/09/23/aztec-e2e-test-failure-three-layers/) hit this abort. | Under constrained delivery, a contract that passes an unvalidated address can be blocked, which is the "king of the hill" outcome the fallback was written to prevent. The framework accepts that cost rather than emit an undiscoverable tag under a guarantee. | [`oracle/resolve_tagging_strategy.nr`](https://github.com/AztecProtocol/aztec-packages/blob/v5.2.0/noir-projects/aztec-nr/aztec/src/oracle/resolve_tagging_strategy.nr) and [`messages/delivery/tag_secret_source.nr`](https://github.com/AztecProtocol/aztec-packages/blob/v5.2.0/noir-projects/aztec-nr/aztec/src/messages/delivery/tag_secret_source.nr), aztec-packages tag v5.2.0 (2026-08-17, accessed 2026-12-29). |
| The "king of the hill" attack is named only by the source comment; no description of the attack outside it is cited. | It is the reason the library encrypts to a random address instead of reverting. | Search the [aztec-nr](https://github.com/AztecProtocol/aztec-nr) history for the change that introduced the fallback and its discussion. |
| The prerequisites (circuit cost of byte operations, AES-128 and FIPS 197, ECDH on Grumpkin, oracles and unconstrained code, notes and discovery tags, blob data availability) are general background, not drawn from the cited sources. | They frame how the reader understands the question and its answer. | Check them against [FIPS 197](https://csrc.nist.gov/pubs/fips/197/final) and the site's linked articles. |

## References

### Analyzed source

- [AztecProtocol/aztec-nr](https://github.com/AztecProtocol/aztec-nr) — read at tag `v5.2.0`, 2026-09-30. The file cited throughout is `aztec/src/messages/encryption/aes128.nr`; the pinned revision is the tag rather than a commit SHA, because the source was read from the resolved dependency rather than a clone.

### Specifications and framework documentation

- [Aztec developer documentation](https://docs.aztec.network/) — note delivery, note discovery and the AVM's primitive set.
- [Noir standard library](https://noir-lang.org/) — `std::aes128`, the in-circuit AES-128 implementation.
- [FIPS 197, Advanced Encryption Standard (AES)](https://csrc.nist.gov/pubs/fips/197/final) — NIST, 2001-11-26, updated 2023-05-09, accessed 2026-12-29; the cipher recalled in the prerequisites.

### Related articles

- [How Aztec Works — Private Execution, Notes and Nullifiers, and a Comparison with Zama FHE, Zcash, Canton and Railgun]({{site.url_complet}}/2026/09/08/how-aztec-works-private-execution-model/)
- [Ephemeral Keys on Aztec — Encrypting to an Address, the Curve Behind It, and What a Quantum Computer Would Break]({{site.url_complet}}/2026/09/17/aztec-ephemeral-keys-ecdh-encryption-post-quantum/)
- [Randomness on Aztec — One Oracle, Four Uses, and Why the Circuit Never Checks It]({{site.url_complet}}/2026/09/17/aztec-randomness-notes-oracle-unconstrained/)
- [Gates on Aztec — What a Private Function Costs, Where the Cost Hides, and Seven Measured Ways to Lower It]({{site.url_complet}}/2026/09/18/aztec-gate-count-optimization-private-functions/)
- [Partial Notes on Aztec — Deferred Completion and Private DeFi Composability]({{site.url_complet}}/2026/09/09/aztec-partial-notes-private-defi-composability/)
