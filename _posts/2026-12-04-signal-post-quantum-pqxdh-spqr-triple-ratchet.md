---
layout: post
title: "Signal's Post-Quantum Protocol - The PQXDH Handshake and the Triple Ratchet, Read from the Code"
date:   2026-12-04
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: cryptography post-quantum
tags: post-quantum ml-kem kyber messaging key-exchange hkdf lattice tls cryptography
description: "How libsignal v0.109.0 adds Kyber-1024 to Signal's handshake and mixes the ML-KEM-768 SPQR ratchet into every message key, and what the proofs cover."
image: /assets/article/cryptographie/post-quantum/2026-12-04-signal-post-quantum-pqxdh-spqr-triple-ratchet-mindmap.png
isMath: false
isMermaid: true
---

The [Signal Protocol](https://signal.org/docs/) is the end-to-end encryption protocol of the Signal messenger: a key agreement run once per session, followed by a ratchet that derives a fresh key for every message. Until 2023 both parts rested on X25519 elliptic-curve Diffie-Hellman, which a large quantum computer running Shor's algorithm would break, so anyone recording encrypted traffic today could decrypt it later. Signal has since added a lattice KEM in two places: round-3 Kyber-1024 in the handshake with PQXDH in 2023, and ML-KEM-768 in the ratchet with SPQR, the Sparse Post-Quantum Ratchet announced in October 2025. SPQR runs next to the Double Ratchet, and Signal calls the combination of the two the Triple Ratchet.

This article reads both layers in the code that ships them: [libsignal](https://github.com/signalapp/libsignal) v0.109.0, released on 3 December 2026, and the [`spqr` crate](https://github.com/signalapp/SparsePostQuantumRatchet) v1.7.0, released on 12 November 2026. It follows the bytes. It shows what goes into the handshake secret, how a 2,272-byte ML-KEM exchange is cut into 32-byte chunks that ride on ordinary messages, how the post-quantum key enters each message key, how a downgrade is refused, and what the hax/F\* and ProVerif proofs cover. A last section looks at the hybrid TLS group that libsignal's network stack enabled in commit 6855558, released in v0.109.0 on 3 December 2026.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes the reader knows public-key cryptography, hash functions and Diffie-Hellman; it relies on the following mechanisms without deriving them.

- **Key-encapsulation mechanism (KEM).** A KEM has three algorithms: key generation, encapsulation with the public key, which outputs a shared secret and a ciphertext, and decapsulation with the private key. Unlike Diffie-Hellman, the exchange is ordered and asymmetric: one side must publish a key before the other can encapsulate. [ML-KEM (FIPS 203)]({{site.url_complet}}/2026/06/29/ml-kem-fips-203-post-quantum-key-encapsulation/) is the NIST-standardised lattice KEM, and Kyber is its round-3 predecessor.
- **Harvest now, decrypt later.** An attacker records ciphertext today and decrypts it once a cryptographically relevant quantum computer exists. Only the key agreement needs to be post-quantum to stop it, since AES-256 and SHA-256 keep a large margin against known quantum attacks.
- **Forward secrecy (FS) and post-compromise security (PCS).** FS protects past messages after a device is compromised; PCS restores secrecy for future messages once the attacker loses access. A ratchet provides both by repeatedly replacing keys with one-way derivations and fresh key agreements.
- **The Double Ratchet.** Signal's ratchet keeps a root key and per-direction chain keys. A symmetric step (HMAC) turns each chain key into the next one and into a message key; a Diffie-Hellman step, triggered when the direction of conversation changes, mixes a new X25519 output into the root key.
- **HKDF.** The HMAC-based key derivation function of [RFC 5869](https://datatracker.ietf.org/doc/html/rfc5869) takes a salt, input key material and an "info" label, and expands them into as many output bytes as needed. Every combination of secrets in this article is an HKDF call built on [HMAC-SHA256]({{site.url_complet}}/2024/11/27/hmac/).
- **Hybrid security.** Two key-agreement outputs, one classical and one post-quantum, are fed into one KDF, so an attacker must break both to learn the result.
- **Prekey bundle.** Signal is asynchronous: the recipient uploads signed public keys (prekeys) to the server in advance, and the initiator fetches a bundle of them to start a session while the recipient is offline.
- **X3DH.** Signal's classical handshake. The initiator generates an ephemeral X25519 key pair, which libsignal's messages call the "base key", and computes three or four Diffie-Hellman values between its identity and ephemeral keys and the recipient's identity key, signed prekey and, when the bundle has one, one-time prekey. The outputs are hashed into the first session secret.

## Architecture of the two post-quantum layers

The two layers are independent in purpose. PQXDH protects the first secret of a session against harvest-now-decrypt-later; SPQR keeps renewing post-quantum secrets for the lifetime of the session, so FS and PCS also hold against a quantum attacker. The diagram follows a session from the handshake to an encrypted message; solid arrows carry secrets, the dashed arrow is the separate transport layer.

```mermaid
flowchart TD
    BUNDLE["Prekey bundle<br/>identity key, signed X25519 prekey,<br/>signed Kyber-1024 prekey (one-time or last-resort),<br/>one-time X25519 prekey"] --> PQXDH["PQXDH<br/>3 or 4 X25519 DH + 1 KEM encapsulation"]
    PQXDH -->|"root key + chain key"| DR["Double Ratchet<br/>X25519 + HMAC chains"]
    PQXDH -->|"SPQR auth key"| SPQR["SPQR<br/>ML-KEM-768 Braid + symmetric chain"]
    DR -->|"message key seed"| MIX["HKDF per message<br/>salt = SPQR key"]
    SPQR -->|"SPQR message key"| MIX
    MIX -->|"AES-256 key, HMAC key, IV"| MSG["AES-256-CBC + HMAC-SHA256<br/>SignalMessage version 4"]
    TLS["libsignal-net TLS<br/>X25519MLKEM768 first"] -.->|"carries the ciphertext to the server"| MSG
```

The code is split along the same lines; the Source map in the Annex lists the file of each component at the analysed commits.

Both repositories use Cryspen's `libcrux-ml-kem` 0.0.10 from crates.io. libsignal's protocol crate turns on two features of that crate, `kyber` and `mlkem1024`. The protocol crate also has its own feature named `mlkem1024`, a separate switch that exposes the ML-KEM-1024 key type; it is off, as the key-type table below shows. SPQR uses the incremental ML-KEM-768 interface of `libcrux-ml-kem`. libsignal pins SPQR by git tag v1.7.0, the same commit as the SPQR tree read here.

*Implementation:* [`Cargo.toml` line 113](https://github.com/signalapp/libsignal/blob/d61274700dfd1fb67326f6d6526253c1a1e38328/Cargo.toml#L113) and [line 179](https://github.com/signalapp/libsignal/blob/d61274700dfd1fb67326f6d6526253c1a1e38328/Cargo.toml#L179).

## PQXDH: one KEM encapsulation in the handshake

PQXDH, specified in [The PQXDH Key Agreement Protocol](https://signal.org/docs/specifications/pqxdh/) (revision 3), is X3DH with one post-quantum encapsulation added to the secret. The recipient (Bob in the specification) publishes an identity key, a signed X25519 prekey and one-time X25519 prekeys. On the KEM side he publishes signed one-time KEM prekeys and one signed last-resort KEM prekey, which the server hands out only when no one-time KEM prekey is left. A bundle therefore holds exactly one KEM prekey, and both kinds carry a signature by the identity key. The initiator (Alice) fetches a bundle, verifies it, and sends a first message that carries the KEM ciphertext.

```mermaid
sequenceDiagram
    autonumber
    participant B as Bob
    participant S as Signal server
    participant A as Alice
    B->>S: identity key, signed X25519 prekey, one-time X25519 prekeys<br/>signed one-time Kyber prekeys, signed last-resort Kyber prekey
    A->>S: fetch Bob's prekey bundle
    S->>A: bundle with one Kyber prekey, one-time if any is left<br/>one-time prekeys used are deleted from the server
    Note over A: verify both prekey signatures<br/>3 or 4 X25519 DH, encapsulate to the Kyber prekey<br/>HKDF over all secrets
    A->>B: PreKeySignalMessage version 4<br/>base key (Alice's ephemeral X25519 key), Kyber ciphertext, prekey IDs, first SignalMessage
    Note over B: decapsulate, repeat the DH values<br/>derive the same keys, decrypt
```

### The checks on the prekey bundle

Before any computation, the initiator checks two signatures made with the recipient's identity key: one over the X25519 signed prekey and one over the Kyber prekey. Without the second check, a malicious server could substitute its own KEM key and the session would keep only its classical protection. On the receiving side, libsignal refuses any prekey message of version 3 (X3DH, no KEM) with "X3DH no longer supported", and a version 4 message without a Kyber prekey ID or ciphertext. Message versions are listed in the subsection on KEM key types below.

*Implementation:* [`session.rs`, `process_prekey_bundle()` (lines 241-253) and `build_prekey_session_inner()` (lines 136-167)](https://github.com/signalapp/libsignal/blob/d61274700dfd1fb67326f6d6526253c1a1e38328/rust/protocol/src/session.rs#L136-L253).

### The secret input and its three outputs

The initiator concatenates 32 bytes of `0xFF` (the "discontinuity bytes", which the specification calls F), the three or four X25519 outputs and the KEM shared secret. The fourth DH value exists only when the bundle held a one-time X25519 prekey, so the input is 160 or 192 bytes. The specification gives the reason for F: as in XEdDSA, it makes sure that the first bits of the key material are never a valid encoding of a scalar or curve point. The function that builds the input is short:

```rust
// rust/protocol/src/pqxdh.rs, lines 198-230 (abridged)
secrets.extend_from_slice(&[0xFFu8; 32]); // discontinuity bytes
secrets.extend_from_slice(&our_identity.calculate_agreement(&their_signed_pre_key)?);  // DH1
secrets.extend_from_slice(&our_ephemeral.calculate_agreement(their_identity_key)?);    // DH2
secrets.extend_from_slice(&our_ephemeral.calculate_agreement(&their_signed_pre_key)?); // DH3
if let Some(otpk) = &their_one_time_pre_key {
    secrets.extend_from_slice(&our_ephemeral.calculate_agreement(otpk)?);              // DH4
}
let (ss, ct) = their_kyber_pre_key.encapsulate(&mut csprng)?;
secrets.extend_from_slice(ss.as_ref());                                                // KEM secret
```

HKDF-SHA256 with no salt and the label `WhisperText_X25519_SHA-256_CRYSTALS-KYBER-1024` expands this input into 96 bytes, split into three 32-byte keys:

- the **root key** of the Double Ratchet;
- the first **chain key** of the Double Ratchet;
- the **SPQR authentication key**, passed to `spqr::initial_state`.

The recipient's signed X25519 prekey doubles as its first ratchet public key, as the [Double Ratchet specification](https://signal.org/docs/specifications/doubleratchet/) recommends in its PQXDH integration section. Alice can therefore derive her first sending chain at once, from the root key and a DH between a fresh ratchet key pair and that prekey, without waiting for a reply.

The third output is the bridge between the two layers: the post-quantum ratchet starts from a secret that already contains the Kyber shared secret. libsignal's code calls this key `pqr_key`, a name it also gives to the per-message SPQR key in the Triple Ratchet code. This article keeps the two apart: "SPQR authentication key" for the handshake output, "SPQR message key" for the per-message key.

*Implementation:* [`pqxdh.rs`, `HandshakeKeys::derive_with_label()` (lines 72-91)](https://github.com/signalapp/libsignal/blob/d61274700dfd1fb67326f6d6526253c1a1e38328/rust/protocol/src/pqxdh.rs#L72-L91) and [`ratchet.rs`, `initialize_initiator_session()` and `initialize_recipient_session()` (lines 67-152)](https://github.com/signalapp/libsignal/blob/d61274700dfd1fb67326f6d6526253c1a1e38328/rust/protocol/src/ratchet.rs#L67-L152).

### KEM key types and message versions

A serialized KEM key starts with one byte naming its type. Three types are defined, but only Kyber-1024 is compiled by default:

| Byte | Key type | Public key / ciphertext | Compiled |
|---|---|---|---|
| `0x07` | Kyber768 (round 3) | 1,184 / 1,088 bytes | behind the protocol crate's off-by-default `kyber768` feature |
| `0x08` | Kyber1024 (round 3) | 1,568 / 1,568 bytes | always |
| `0x0A` | ML-KEM-1024 (FIPS 203) | 1,568 / 1,568 bytes | behind the protocol crate's own off-by-default `mlkem1024` feature, which no crate of the workspace enables |

In libsignal's default build, the handshake KEM is therefore round-3 Kyber-1024, not FIPS 203 ML-KEM: the two share key and ciphertext encodings but derive the shared secret differently. Which type the Signal apps upload was not checked; see Gaps. The Kyber-1024 wrapper still rejects public keys with unreduced coefficients before encapsulating. Its comment notes that round-3 Kyber does not require the check, but shares ML-KEM's public-key encoding, so the modulus check of FIPS 203 section 7.2 applies equally. The HKDF label names CRYSTALS-KYBER-1024 whatever the key type, since the derivation code uses one fixed label.

Message versions follow the KEM: `CIPHERTEXT_MESSAGE_CURRENT_VERSION` is 4, the PQXDH version, and `CIPHERTEXT_MESSAGE_PRE_KYBER_VERSION` is 3, the X3DH version. A version-3 `SignalMessage` still parses, so an existing old session can be read, but no new session can be built from a version-3 prekey message.

*Implementation:* [`kem.rs`, `KeyType::value()` (lines 220-229)](https://github.com/signalapp/libsignal/blob/d61274700dfd1fb67326f6d6526253c1a1e38328/rust/protocol/src/kem.rs#L220-L229), [`kem/kyber1024.rs` (lines 31-45)](https://github.com/signalapp/libsignal/blob/d61274700dfd1fb67326f6d6526253c1a1e38328/rust/protocol/src/kem/kyber1024.rs#L31-L45), [`protocol.rs` (lines 19-21)](https://github.com/signalapp/libsignal/blob/d61274700dfd1fb67326f6d6526253c1a1e38328/rust/protocol/src/protocol.rs#L19-L21) and [`rust/protocol/Cargo.toml` (lines 51-56)](https://github.com/signalapp/libsignal/blob/d61274700dfd1fb67326f6d6526253c1a1e38328/rust/protocol/Cargo.toml#L51-L56).

### What PQXDH leaves to classical cryptography

PQXDH protects confidentiality against a passive quantum attacker only. Its authentication rests on the identity keys: X25519 keys that also sign with XEdDSA, an EdDSA-style signature scheme for X25519 keys. The specification states that "Authentication in PQXDH is not quantum-secure": an active attacker with a quantum computer could forge the prekey signatures and impersonate either party.

The specification also notes that when no one-time KEM prekey is used, compromising the last-resort KEM prekey later, together with a quantum computer, reveals the session secret computed earlier. Frequent replacement of signed prekeys limits that exposure, and so does a ratchet that quickly replaces the secret. These limits carry over to SPQR, whose authentication key comes from the handshake.

## SPQR: a post-quantum ratchet that fits in small messages

PQXDH protects one secret. After it, the Double Ratchet renews keys with X25519 only. A quantum attacker who once learns the session state from a compromised device, and records the traffic, can recompute every later DH output and follow the root key indefinitely: the session never heals against that attacker. SPQR adds a second public ratchet built on ML-KEM-768. The [SPQR blog post](https://signal.org/blog/spqr/) and the [ML-KEM Braid specification](https://signal.org/docs/specifications/mlkembraid/) describe the design; the sections below follow the crate.

### Why "sparse"

An ML-KEM-768 encapsulation key is 1,184 bytes and a ciphertext 1,088 bytes: 2,272 bytes per exchange, where the Double Ratchet adds one X25519 public key to each message, 32 bytes, or 33 on libsignal's wire with its type byte. Sending a full key with every message is too costly on mobile links. The SPQR post explains why sending one only every 50 messages, or once a week, fails when messages are lost or a party is offline:

- **Lost messages.** When the one large message is lost, the key exchange stalls until the next one.
- **Selective dropping.** A network attacker can recognise the messages that are about 1,000 bytes larger than the others and drop only those, which stops the post-quantum ratchet while the conversation continues.

SPQR instead gives every message a small, constant-size slot and spreads the KEM data over many messages. The protocol is "sparse" in the sense of the Sparse Continuous Key Agreement (SCKA) model that Auerbach, Dodis, Jost, Katsumata and Schmidt define in [ePrint 2025/2267](https://eprint.iacr.org/2025/2267), their USENIX Security 2025 paper: a new shared secret appears every few dozen messages rather than with each message.

### The erasure code

A plain split into chunks has the same weakness as a large message: an attacker drops chunk 3 every time and the key never completes. SPQR encodes each KEM payload with a systematic Reed-Solomon code over GF(2^16).

The payload is read as 2-byte field elements, dealt in turn to 16 parallel polynomials: element i goes to polynomial i mod 16. A 32-byte chunk holds 16 elements, one value of each polynomial at the same point, the chunk index. The first chunks carry the payload itself, and later chunks are values of the same polynomials at further points. For a payload of N chunks, each polynomial is fixed by its N payload values, so any N distinct chunks rebuild all 16 polynomials and the payload, in any order.

Blocking the exchange then requires dropping almost every message. The chunk index is a 16-bit value, so after 65,536 chunks the encoder repeats its indices, and with them its chunks. The ML-KEM Braid specification computes that to stop the ratchet an attacker must block 65,501 of every 65,536 messages, over 99.9 %: close to a visible denial of service rather than a silent downgrade.

*Implementation:* [`encoding/polynomial.rs`, `encode_bytes_base()` and `chunk_at()` (lines 755-800)](https://github.com/signalapp/SparsePostQuantumRatchet/blob/3a69df8f01179fce970693f072b710a8ab8dc6c2/src/encoding/polynomial.rs#L755-L800); the field polynomial x^16 + x^12 + x^3 + x + 1 is `POLY = 0x1100b` in [`encoding/gf.rs` (line 7)](https://github.com/signalapp/SparsePostQuantumRatchet/blob/3a69df8f01179fce970693f072b710a8ab8dc6c2/src/encoding/gf.rs#L7).

### Splitting ML-KEM-768 in two

An ML-KEM encapsulation key consists of a 32-byte seed and a larger noisy vector t. In [FIPS 203](https://csrc.nist.gov/pubs/fips/203/final), the ciphertext has two parts. The first, u, depends only on the matrix A expanded from the seed and on the encapsulator's randomness; the second, v, also needs t. The ML-KEM Braid specification calls the first ct1, a "possibly compressed public key", and the second ct2, a small "reconciliation message".

Because of the Fujisaki-Okamoto transform that ML-KEM uses, the randomness and the shared secret come from a random message and the SHA3-256 hash of the full encapsulation key. A party that holds the seed and that hash can therefore compute ct1 and learn the shared secret before it has t. The incremental interface of libcrux exposes this split:

- the **header** (64 bytes): the seed and the SHA3-256 hash of the full key;
- the **encapsulation key vector** (1,152 bytes): t, the rest of the key;
- **ct1** (960 bytes): computable from the header alone; once it is computed, the encapsulating party knows the shared secret;
- **ct2** (128 bytes): needs the full key vector.

Between the two encapsulation steps, the encapsulating party keeps a 2,080-byte encapsulation state, which holds what the second step needs, including the error term e2 of the ciphertext's second part.

Two roles share this work in each epoch. The **EK sender** generates a key pair and sends the header and the key vector; the **CT sender** encapsulates and sends ct1 and ct2. The roles alternate from one epoch to the next.

Together, the header and the key vector form the 1,184-byte encapsulation key; ct1 and ct2 form the 1,088-byte ciphertext. SPQR appends a 32-byte MAC to the header and to ct2. Each piece then travels as 32-byte chunks:

| Piece | Sent by | Bytes with MAC | Chunks |
|---|---|---|---|
| Header + MAC | EK sender | 96 | 3 |
| Encapsulation key vector | EK sender | 1,152 | 36 |
| ct1 | CT sender | 960 | 30 |
| ct2 + MAC | CT sender | 160 | 5 |

An epoch therefore needs at least 39 distinct chunks from the EK sender and 35 from the CT sender. The counts are minimums: the EK sender keeps sending new header chunks until the first ct1 chunk shows that the header arrived.

A message that carries a chunk adds about 37 bytes of SPQR data: one byte each for the version and the payload type, the epoch, message counter and chunk index as varints, which take one byte each while below 128, then the 32 data bytes. The ML-KEM Braid specification gives the same 3, 36, 30 and 5 chunks as the code; the SPQR post counts 2 and 4 chunks for the header and ct2 because it leaves out the MACs.

*Implementation:* [`incremental_mlkem768.rs`, `generate()`, `encaps1()` and `encaps2()` (lines 44-99)](https://github.com/signalapp/SparsePostQuantumRatchet/blob/3a69df8f01179fce970693f072b710a8ab8dc6c2/src/incremental_mlkem768.rs#L44-L99); message layout in [`v1/chunked/states/serialize.rs` (lines 173-178)](https://github.com/signalapp/SparsePostQuantumRatchet/blob/3a69df8f01179fce970693f072b710a8ab8dc6c2/src/v1/chunked/states/serialize.rs#L173-L178).

### The ML-KEM Braid state machine

The Braid runs as two state machines, one per role. When an epoch completes, the roles swap: the party that just decapsulated becomes the CT sender of the next epoch. Alice starts as EK sender and Bob as CT sender, both in epoch 1.

The sequence below follows one epoch over time, as the specification's overview describes it. Once Alice holds all of ct1, she acknowledges it: her messages then carry key-vector chunks marked as an acknowledgement, or a bare acknowledgement once the first ct2 chunk arrives.

```mermaid
sequenceDiagram
    participant A as Alice, EK sender
    participant B as Bob, CT sender
    A->>B: header chunks (seed, key hash, MAC)
    Note over B: header complete, MAC checked<br/>first encapsulation step gives ct1 and the epoch secret
    B->>A: ct1 chunks
    Note over A: first ct1 chunk seen, header chunks stop
    A->>B: key-vector chunks, in parallel with the ct1 chunks
    Note over A: ct1 complete
    A->>B: key-vector chunks marked as ct1 acknowledgement
    Note over B: key vector complete and ct1 acknowledged<br/>second encapsulation step gives ct2
    B->>A: ct2 chunks (with MAC)
    A->>B: bare ct1 acknowledgements, key chunks stop after the first ct2 chunk
    Note over A: ct2 complete, MAC checked, decapsulate
    A->>B: messages labelled with the next epoch
    Note over A,B: roles swap, Bob samples the next key pair
```

The flowchart is the code view of the same epoch. Each box is a state of `v1/chunked/states.rs`, and each arrow names what the party sends or receives to move on. The overlap is visible in the middle: while Alice sends key chunks, Bob already sends ct1 chunks.

```mermaid
flowchart LR
    subgraph EK["EK sender (Alice in epoch 1)"]
        KU["KeysUnsampled"] -->|"send: sample key pair, header chunk"| KS["KeysSampled<br/>sends header chunks"]
        KS -->|"recv: first ct1 chunk"| HS["HeaderSent<br/>sends key chunks"]
        HS -->|"recv: ct1 complete"| CR["Ct1Received<br/>key chunks + ct1 ack"]
        CR -->|"recv: first ct2 chunk"| ES["EkSentCt1Received"]
        ES -->|"recv: ct2 complete, MAC valid"| NEXT1["epoch + 1 as CT sender"]
    end
    subgraph CT["CT sender (Bob in epoch 1)"]
        NH["NoHeaderReceived"] -->|"recv: header complete, MAC valid"| HR["HeaderReceived"]
        HR -->|"send: encaps1, epoch secret known"| C1["Ct1Sampled<br/>sends ct1 chunks"]
        C1 -->|"key complete and ct1 acked"| C2["Ct2Sampled<br/>sends ct2 chunks"]
        C2 -->|"recv: message of epoch + 1"| NEXT2["epoch + 1 as EK sender"]
    end
```

The arrow from `Ct1Sampled` to `Ct2Sampled` hides two intermediate states, `EkReceivedCt1Sampled` and `Ct1Acknowledged`, which cover the two orders in which "key complete" and "ct1 acknowledged" can arrive. The code has eleven states in total.

Two choices in this machine bound what one compromise exposes:

- **One epoch at a time.** A party never generates the key pair of epoch e+1 before epoch e completes. The blog post explains why: in Signal's simulations, machines that ran several epochs in parallel produced secrets faster but left more messages readable after one device compromise, because the device held several decapsulation keys at once. A test helper lists the epoch whose keys each state exposes, at most one, and the simulation tests use it to measure what a compromise reveals.
- **Messages ahead of the state are rejected.** A message labelled with a later epoch than the state's own returns `EpochOutOfRange`, except the single transition from `Ct2Sampled` to the next epoch. An honest peer can be at most one epoch ahead, and only once the CT sender has sent ct2, so any other later-epoch message is malformed or forged and cannot make a state skip an epoch.

*Implementation:* [`v1/chunked/states.rs`, `States::send()` and `States::recv()` (lines 115-533)](https://github.com/signalapp/SparsePostQuantumRatchet/blob/3a69df8f01179fce970693f072b710a8ab8dc6c2/src/v1/chunked/states.rs#L115-L533), and the test helper [`vulnerable_epochs()` (lines 67-88)](https://github.com/signalapp/SparsePostQuantumRatchet/blob/3a69df8f01179fce970693f072b710a8ab8dc6c2/src/v1/chunked/states.rs#L67-L88).

### Authentication inside the Braid

The KEM messages travel inside Signal messages that are already MACed. The ML-KEM Braid specification calls its own authenticator optional "internal authentication". It gives the Braid standalone authenticity guarantees at a cost of 64 bytes per epoch, the two 32-byte MACs, and a protocol that already authenticates the Braid's messages could remove it. SPQR keeps it. The authenticator holds a root key and a MAC key, both derived by HKDF from the SPQR authentication key at epoch 1:

- the **header MAC** uses the current MAC key, so only a party that holds the authentication chain can announce a new key pair;
- when the CT sender encapsulates, it mixes the new epoch secret into the authenticator, then MACs ct1 ‖ ct2 with the updated key, which proves to the EK sender that the other side derived the same secret;
- the CT sender rejects a key vector whose SHA3-256 hash does not match the header it received.

The epoch secret itself is HKDF of the ML-KEM shared secret with the label `Signal_PQCKA_V1_MLKEM768:SCKA Key` and the epoch number, so the same KEM output in two epochs would still give two different secrets.

The extracted ProVerif analysis shipped with v1.7.0 states what this chain does not prevent: an attacker who steals one authenticator can forge the next header MAC, substitute its own key pair and stay in the middle as long as it injects in every epoch. Once one epoch after the theft completes without injection, later keys are safe again.

*Implementation:* [`authenticator.rs` (lines 53-133)](https://github.com/signalapp/SparsePostQuantumRatchet/blob/3a69df8f01179fce970693f072b710a8ab8dc6c2/src/authenticator.rs#L53-L133), [`kdf.rs` (lines 24-31)](https://github.com/signalapp/SparsePostQuantumRatchet/blob/3a69df8f01179fce970693f072b710a8ab8dc6c2/src/kdf.rs#L24-L31) and [`v1/unchunked/send_ct.rs` (lines 109-195)](https://github.com/signalapp/SparsePostQuantumRatchet/blob/3a69df8f01179fce970693f072b710a8ab8dc6c2/src/v1/unchunked/send_ct.rs#L109-L195).

### The symmetric chain and out-of-order messages

The Braid outputs one secret per epoch; the symmetric chain turns it into one key per message, as the HMAC chains do in the Double Ratchet. Three HKDF steps build it. The diagram names each step by the end of its label; in the code the start label has two spaces between "Chain" and "Start".

```mermaid
flowchart TD
    AK["SPQR authentication key"] -->|"HKDF, Chain Start, 96 bytes"| E0["epoch 0: root, seed A to B, seed B to A"]
    E0 -->|"root as salt"| ADD["HKDF, Chain Add Epoch, 96 bytes"]
    ES["epoch secret from the Braid"] -->|"input key material"| ADD
    ADD --> E1["next epoch: root, seed A to B, seed B to A"]
    SEED["current seed of one direction"] -->|"HKDF, counter + Chain Next, 64 bytes"| NEXT["next seed, 32 bytes"]
    SEED -->|"same HKDF output"| MK["SPQR message key, 32 bytes"]
```

A message carries the epoch of the Braid in progress, which starts at 1. Its key comes from the chain of the previous epoch, the latest one both parties are guaranteed to know:

| Braid epoch carried by the message | Chain that gives the SPQR message key |
|---|---|
| 1 | epoch 0, derived from the SPQR authentication key before any Braid secret exists |
| e, from 2 on | epoch e − 1 |

**Healing.** After a compromise of a device's KEM state, the ProVerif results shipped with v1.7.0 state that the next epoch is secure again. Message keys lag one epoch behind the Braid, so messages are protected by that fresh secret only once the following epoch is in progress. The Double Ratchet specification puts it as healing "for messages after two SCKA output keys are mixed into the ratchet". How long that takes depends on traffic: an epoch needs at least 39 + 35 chunks, and the ML-KEM Braid specification notes that parties going offline, as linked devices often do, slow healing further.

Out-of-order delivery uses the same limits as the Double Ratchet in libsignal: a receiver derives at most 25,000 keys ahead in one jump, the `MAX_FORWARD_JUMPS` constant, except in a session with one's own account, where libsignal sets no jump limit, and keeps at most 2,000 skipped keys, `MAX_MESSAGE_KEYS`. The chain keeps the receiving chains of the send epoch and of the epoch before it, drops older epochs, and erases the sending seed of every epoch before the send epoch, so a later device compromise does not reveal their keys.

*Implementation:* [`chain.rs`, `Chain::new()`, `add_epoch()` and `send_key()` (lines 364-456)](https://github.com/signalapp/SparsePostQuantumRatchet/blob/3a69df8f01179fce970693f072b710a8ab8dc6c2/src/chain.rs#L364-L456), and the limits passed by libsignal in [`ratchet.rs` (lines 27-38)](https://github.com/signalapp/libsignal/blob/d61274700dfd1fb67326f6d6526253c1a1e38328/rust/protocol/src/ratchet.rs#L27-L38).

## The Triple Ratchet: one key from two ratchets

The Triple Ratchet runs the Double Ratchet and SPQR side by side and asks each for a key for every message. In libsignal the two keys meet in one HKDF call, and the result is used exactly as the classical message key was.

A worked example puts the pieces together. Bob is the EK sender of epoch 2, the second epoch, since the roles alternate, and he sends his next message:

1. SPQR's send step returns the next key-vector chunk with its index, labelled with epoch 2. It goes into the message's `pq_ratchet` field.
2. The SPQR message key comes from the epoch-1 chain, the latest epoch both parties know.
3. Bob's Double Ratchet sending chain gives the message-key seed.
4. HKDF, with the SPQR message key as salt and the seed as input key material, gives the AES-256 key, the HMAC key and the IV for this message.

```mermaid
flowchart LR
    CK["Double Ratchet chain key"] -->|"HMAC-SHA256(ck, 0x01)"| SEED["32-byte message key seed"]
    CK -->|"HMAC-SHA256(ck, 0x02)"| NCK["next chain key"]
    SST["SPQR state"] -->|"spqr::send or spqr::recv"| PQK["32-byte SPQR message key<br/>+ SPQR message for the header"]
    SEED -->|"input key material"| H["HKDF-SHA256<br/>info: WhisperMessageKeys"]
    PQK -->|"salt"| H
    H --> K1["AES-256 key 32 B"]
    H --> K2["HMAC key 32 B"]
    H --> K3["IV 16 B"]
```

The 80-byte output gives the AES-256-CBC key, the HMAC-SHA256 key and the IV.

The SPQR message (the chunk and its epoch data) goes into the `pq_ratchet` field of the `SignalMessage` protobuf. The MAC, HMAC-SHA256 truncated to 8 bytes as in the classical protocol, covers both identity keys and the whole serialized message, `pq_ratchet` included, so an attacker cannot strip or change the SPQR data without breaking the MAC.

The Double Ratchet specification, revision 4 of 4 November 2025, recommends `KDF_HYBRID` for this step: HKDF with the SPQR message key as salt, the classical message key as input key material and a Triple Ratchet label as info.

libsignal matches the salt and the input key material: its input is the message-key seed, HMAC-SHA256 of the chain key with the byte 0x01, which is the Double Ratchet's classical message key material.

It differs in two ways:

- **Label.** The label stays the classical `WhisperMessageKeys`.
- **One HKDF call instead of two.** The specification runs `KDF_HYBRID`, then, inside its recommended CBC-and-HMAC `ENCRYPT`, a second HKDF with a zero salt that turns the message key into 80 bytes: the AES-256 key, the HMAC key and the IV. libsignal's single call produces those 80 bytes directly.

A session without SPQR, whose SPQR key is `None`, falls back to the unsalted classical derivation. The Gaps section notes that the paper's proof was not checked against these differences.

The first excerpt passes the SPQR message key, which this function calls `pqr_key`, as the salt:

```rust
// rust/protocol/src/ratchet/keys.rs, lines 32-35 (abridged)
pub(crate) fn generate_keys(self, pqr_key: spqr::MessageKey) -> MessageKeys {
    match self {
        Self::Seed((seed, counter)) => MessageKeys::derive_keys(&seed, pqr_key.as_deref(), counter),
```

The second, inside `MessageKeys::derive_keys()`, is the HKDF call itself:

```rust
// rust/protocol/src/ratchet/keys.rs, lines 106-108 (abridged)
let (cipher_key, mac_key, iv) = derive_arrays(|okm| {
    hkdf::Hkdf::<sha2::Sha256>::new(optional_salt, input_key_material)
        .expand(b"WhisperMessageKeys", okm)
```

On receipt, the order matters for state safety. libsignal moves the SPQR state out of the session, computes the Double Ratchet key, calls `spqr::recv` without committing, verifies the MAC, decrypts, and only then stores the new SPQR state. A forged or corrupted message therefore cannot advance either ratchet. The encrypt path follows the same ownership rule: the caller writes the state back on success or discards the whole session copy.

*Implementation:* [`triple_ratchet.rs`, `encrypt()` (lines 85-134) and `decrypt()` (lines 214-294)](https://github.com/signalapp/libsignal/blob/d61274700dfd1fb67326f6d6526253c1a1e38328/rust/protocol/src/triple_ratchet.rs#L85-L294) and [`protocol.rs`, `SignalMessage::new()` and `compute_mac()` (lines 89-235)](https://github.com/signalapp/libsignal/blob/d61274700dfd1fb67326f6d6526253c1a1e38328/rust/protocol/src/protocol.rs#L89-L235).

## Version negotiation and downgrade protection

SPQR has two versions: V0 means no post-quantum ratchet (an empty state and an empty message), V1 is the ML-KEM Braid. Each state records the version it speaks and, until the first message is received, a negotiation record with a minimum version. The SPQR post describes the rollout logic: a new client attaches SPQR data from the first message, and an old client that ignores the field answers without it, which lets the new client fall back to V0 for that session.

The decision taken on every received message is shown below. The message version is read from its first byte, and an empty `pq_ratchet` field counts as version 0.

One branch needs a word first: the peer's version is higher than the receiver's own when an older client receives a message from a newer one. The older client cannot parse the newer SPQR data but must still return a key. No epoch beyond 0 can be reached without exchanges at a common version, so it takes the key from the epoch-0 chain. It keeps the negotiation open, so that the newer peer can come down to its version, and raises its own minimum to its current version, so that the negotiation cannot go lower.

```mermaid
flowchart TD
    R["recv: message version v, own version c"] --> MIN{"v below the minimum version?"}
    MIN -->|"yes"| E1["Error MinimumVersion"]
    MIN -->|"no"| NEG{"negotiation still open?"}
    NEG -->|"no, and v differs from c"| E2["Error VersionMismatch"]
    NEG -->|"yes, v above c"| UP["use epoch-0 key, keep negotiation open,<br/>raise the minimum to c"]
    NEG -->|"yes, v below c"| DOWN["downgrade once to v,<br/>close negotiation"]
    NEG -->|"v equals c, open or closed"| PROC["process the Braid message,<br/>close negotiation"]
```

Three properties follow from the code:

- **A downgrade is possible only before the first SPQR message is received.** The first message processed at the session's own version clears the negotiation record, and from then on any other version is a `VersionMismatch`.
- **libsignal no longer allows the downgrade at all.** Since v0.92.0, released in April 2026, new sessions set the minimum SPQR version to V1. A message without SPQR data in a new session fails with `MinimumVersion`.
- **A higher version cannot be used to pull the minimum down.** SPQR v1.7.0 (commit 32cabd6, 12 November 2026) raises the minimum to the local version after it sees a message from a higher version, so a later lower-version message cannot open a downgrade.

The application layer adds a session-level rule. The library function that the bridge layer exposes to the apps for deciding whether a session can send requires three things; how the apps use it was not read. The session must not be stale: started by the peer, answered by the peer, or no more than a few weeks old, a limit libsignal sets. It must have been established with PQXDH, and it must run SPQR.

The library documents a limit of the SPQR requirement on its own: it admits unacknowledged sessions whose peer could still downgrade, so it is safe only when downgrades are refused too, as they are for new sessions. The SPQR post announced that sessions without SPQR would be archived once all clients support it; the flag is consistent with that plan.

*Implementation:* [`lib.rs`, `recv()` (lines 374-514)](https://github.com/signalapp/SparsePostQuantumRatchet/blob/3a69df8f01179fce970693f072b710a8ab8dc6c2/src/lib.rs#L374-L514), [`ratchet.rs` (lines 83-89 and 146-152)](https://github.com/signalapp/libsignal/blob/d61274700dfd1fb67326f6d6526253c1a1e38328/rust/protocol/src/ratchet.rs#L83-L152), where both session-initialisation functions set `min_version` to V1 with the comment "Require that all clients speak SPQR", [`SessionRecord_HasUsableSenderChain()` in `bridge/shared/src/protocol.rs` (lines 976-984)](https://github.com/signalapp/libsignal/blob/d61274700dfd1fb67326f6d6526253c1a1e38328/rust/bridge/shared/src/protocol.rs#L976-L984) and [`SessionUsabilityRequirements` in `state/session.rs` (lines 102-136)](https://github.com/signalapp/libsignal/blob/d61274700dfd1fb67326f6d6526253c1a1e38328/rust/protocol/src/state/session.rs#L102-L136). The v0.92.0 release note reads "Force use of SPQR v1 for all newly initiated sessions".

## Formal verification

The SPQR repository carries three kinds of machine-checked work. Papers by Signal's researchers and co-authors, and a PQXDH analysis cited by the PQXDH specification, cover the protocol designs. Two of the three use hax, Cryspen's tool that translates Rust into F\* or ProVerif models. They cover different things:

| Work | Tool | What it shows | What it leaves out |
|---|---|---|---|
| `hax.py extract` and `prove`, run in CI | hax extraction to F\* | The crate is panic-free under each function's precondition (`send` and `recv` have none); GF(2^16) arithmetic is correct; sizes of headers, keys, ciphertexts and MACs | Opaque functions, functional correctness outside GF(2^16), security properties |
| `proofs/proverif/` | Hand-written ProVerif models | Models of the Braid (`spqr-cka.pv`) and of SPQR's symmetric message-key chain over the Braid's keys (`spqr-dr.pv`, 3 epochs of 3 messages) | Correspondence to the code is by hand; no X25519 ratchet |
| `proofs/extracted-proverif/` (new in v1.7.0) | hax ProVerif backend | Model compiled from `spqr::v1::unchunked`; key secrecy and its minimality, FS and PCS, mutual authentication, up to 4 epochs | Chunking, version negotiation and the message-key chain; non-injective authentication |
| [ePrint 2025/078](https://eprint.iacr.org/2025/078) (Eurocrypt 2025) | Pen-and-paper proof | A generic Triple Ratchet, a symmetric ratchet over two continuous key agreements, is hybrid-secure and does not weaken the Double Ratchet | The ML-KEM Braid: the paper's post-quantum part is generic and instantiated with its own Katana-CKA; the exact libsignal KDF labels |
| [ePrint 2025/2267](https://eprint.iacr.org/2025/2267) (USENIX Security 2025) | Pen-and-paper model and comparison | The SCKA model; security of Opp-UniKEM-CKA, to which the Braid specification says the Braid is "closely related" | The Braid as specified and implemented |
| [ePrint 2025/040](https://eprint.iacr.org/2025/040) (USENIX Security 2025) | Pen-and-paper model (BAKE) | A security model for Signal's handshake as a bundled AKE, applied to PQXDH | Post-quantum authentication |
| [PQXDH analysis](https://github.com/Inria-Prosecco/pqxdh-analysis) by Bhargavan, Jacomme and Kiefer, cited by the PQXDH specification | ProVerif and CryptoVerif | PQXDH authentication and secrecy in the symbolic model; computational secrecy and authentication under GapDH, XEdDSA unforgeability and AEAD assumptions; forward secrecy assuming post-quantum IND-CCA security of the KEM | Not reviewed for this article; it models the protocol, not libsignal's code |

Three terms in the table come from the proof documents:

- **Opaque function.** A function whose body the F\* proof does not check; callers rely on its documented behaviour.
- **Minimality of key secrecy.** The model also shows that each compromise listed in the secrecy result does reveal the key, so no condition in the result is superfluous.
- **Non-injective authentication.** The model shows that every accepted key has a matching run of the peer, not that the match is one to one, because a stored state can be run more than once.

The extracted model rests on stated assumptions, listed in its `STATUS.md`:

- **Symbolic primitives.** The split KEM, the chaining MAC and the KDF are symbolic.
- **Binding header check.** The check of the key against the header is binding, which holds under the collision resistance of SHA3-256.
- **Mismatched ciphertexts fail.** A mismatched ciphertext fails decapsulation, where real ML-KEM returns a pseudorandom key; the ciphertext MAC check that follows catches that case.

The F\* work also covers a defect in a dependency. libcrux issue 1275 could store the encapsulation state, the 2,080 bytes kept between the two encapsulation steps, with the wrong byte order.

The check relies on ML-KEM itself. Part of that state is the error term e2, whose coefficients are sampled from a centred binomial distribution with η2 = 2 and therefore lie in [-2, 2]. At run time, SPQR reads those coefficients, swaps the bytes when they only fit the other order, and refuses a state that fits neither. In F\*, a proved precondition guarantees that the second encapsulation step never runs on such a state.

*Implementation:* [`proofs/fstar/proofs.md`](https://github.com/signalapp/SparsePostQuantumRatchet/blob/3a69df8f01179fce970693f072b710a8ab8dc6c2/proofs/fstar/proofs.md), [`proofs/extracted-proverif/STATUS.md`](https://github.com/signalapp/SparsePostQuantumRatchet/blob/3a69df8f01179fce970693f072b710a8ab8dc6c2/proofs/extracted-proverif/STATUS.md) and [`incremental_mlkem768.rs` (lines 101-174)](https://github.com/signalapp/SparsePostQuantumRatchet/blob/3a69df8f01179fce970693f072b710a8ab8dc6c2/src/incremental_mlkem768.rs#L101-L174).

## Hybrid TLS in libsignal-net

End-to-end encryption protects message content; the connection to Signal's servers protects everything around it, such as which account fetches which prekey bundle. In libsignal-net, the client TLS stack (Signal's BoringSSL fork, `boring` tag signal-v5.4.0) offers the key-exchange groups `X25519MLKEM768:X25519:P-256:P-384`, with the hybrid X25519 + ML-KEM-768 group first.

That line changed in commit 6855558 of 3 December 2026, released in v0.109.0 the same day; the comment it replaced read "chat-server doesn't support MLKEM in TLS yet" and the list had no hybrid group.

The new comment describes the list as "the BoringSSL default group list, without the P256_KYBER768_DRAFT00 that boring-rs patches in". Its last sentence, "We can't be any more specific because of the fallback proxies", was already in the old comment. The code does not say why the classical groups stay in the list; compatibility with servers or proxies that do not offer the hybrid group is this article's inference. The [TLS 1.3 overview]({{site.url_complet}}/2024/11/04/TLS1.3-overview/) explains how the client's key share for the first group is sent in the ClientHello.

*Implementation:* [`rust/net/infra/src/tcp_ssl.rs` (lines 237-239)](https://github.com/signalapp/libsignal/blob/d61274700dfd1fb67326f6d6526253c1a1e38328/rust/net/infra/src/tcp_ssl.rs#L237-L239).

## Conclusion

Signal's post-quantum protection is two layers that meet in the key schedule: PQXDH puts a Kyber-1024 shared secret into the first session secret, and SPQR keeps mixing ML-KEM-768 secrets into every message key.

- **Handshake.** PQXDH hashes 3 or 4 X25519 outputs and one Kyber-1024 shared secret into a root key, a chain key and the SPQR authentication key. Both prekeys are signed, X3DH prekey messages are refused, and the default KEM is round-3 Kyber-1024, key type `0x08`; ML-KEM-1024, type `0x0A`, is defined but not compiled.
- **Bandwidth.** SPQR splits ML-KEM-768 into a 64-byte header, a 1,152-byte key vector and a 960 + 128-byte ciphertext, and sends them as 32-byte erasure-coded chunks, about 37 bytes per message. An epoch needs at least 39 chunks from one side and 35 from the other.
- **State machine.** The Braid overlaps the key and ciphertext transfers but never runs two epochs at once, which limits what one device compromise exposes. Roles alternate each epoch, and a chained MAC binds every header and ciphertext to the session's authentication key.
- **Mixing.** Each message key is HKDF of the Double Ratchet seed with the SPQR key as salt; the MAC covers the SPQR field, and state is committed only after verification.
- **Downgrade.** SPQR permits one downgrade before the first message, but libsignal has required V1 for new sessions since April 2026, and v1.7.0 also refuses a downgrade after a higher version is seen.
- **Assurance.** hax/F\* proves panic freedom and the field arithmetic; ProVerif models, one now compiled from the Rust code, cover secrecy, FS, PCS and authentication for a bounded number of epochs, without chunking or negotiation.
- **Assumptions.** Authentication stays classical (XEdDSA and X25519 identity keys), the SPQR chain inherits its authentication key from the handshake, and the KEM implementation is trusted from libcrux.
- **Transport.** libsignal-net offers X25519MLKEM768 first in TLS since 3 December 2026, with the classical groups kept in the list.

The diagram summarises each part of the design, on the left, with what it establishes or leaves open, on the right.

```mermaid
flowchart LR
    P["PQXDH: 3 or 4 X25519 outputs plus one Kyber-1024 secret"] --> PG["Root key, chain key, SPQR authentication key; X3DH refused"]
    S["SPQR: ML-KEM-768 in 32-byte erasure-coded chunks"] --> SG["About 37 bytes per message; at least 39 and 35 chunks per epoch"]
    B["ML-KEM Braid: one epoch at a time, roles alternate"] --> BG["Limits what one device compromise exposes; chained MAC binds headers and ciphertexts"]
    M["Per-message HKDF: Double Ratchet seed, SPQR key as salt"] --> MG["MAC covers the SPQR field; state committed after verification"]
    D["Version negotiation"] --> DG["V1 required for new sessions since April 2026; no downgrade after a higher version in v1.7.0"]
    V["Proofs"] --> VG["hax/F*: panic freedom and field arithmetic; ProVerif: bounded epochs, no chunking or negotiation"]
    A["Assumptions"] --> AG["Classical authentication with XEdDSA and X25519 identity keys; KEM trusted from libcrux"]
    T["libsignal-net TLS"] --> TG["X25519MLKEM768 first since 3 December 2026, classical groups kept"]
```

![Mindmap of Signal's post-quantum protocol covering PQXDH with Kyber-1024, SPQR with the ML-KEM Braid and erasure-coded chunks, the Triple Ratchet key mixing, version negotiation, formal verification and hybrid TLS in libsignal-net]({{site.url_complet}}/assets/article/cryptographie/post-quantum/2026-12-04-signal-post-quantum-pqxdh-spqr-triple-ratchet-mindmap.png)

## Annex

### Key Terms

The table defines the protocol and verification terms the article uses, from the KEM and the classical ratchet to SPQR's own vocabulary.

| Term | Definition |
|------|------------|
| **KEM** | Key-encapsulation mechanism: key generation, encapsulation to a public key (shared secret plus ciphertext) and decapsulation with the private key. |
| **ML-KEM** | The module-lattice KEM standardised by NIST in FIPS 203, with parameter sets ML-KEM-512, 768 and 1024. |
| **Kyber (round 3)** | The NIST-round-3 submission that became ML-KEM; same key and ciphertext encodings, different shared-secret derivation. |
| **Double Ratchet** | Signal's classical ratchet: X25519 root-key updates plus HMAC chains giving one key per message. |
| **X3DH** | Signal's classical handshake: three or four X25519 DH values between identity, ephemeral and prekeys, hashed into the first secret. |
| **XEdDSA** | An EdDSA-style signature scheme for X25519 keys, used to sign prekeys with the identity key. |
| **Base key** | libsignal's name for the initiator's ephemeral X25519 public key in the first message. |
| **Last-resort prekey** | The signed KEM prekey handed out when no one-time KEM prekey is left on the server. |
| **PQXDH** | Signal's handshake: X3DH's three or four X25519 DH values plus one KEM encapsulation, hashed together. |
| **SPQR** | The Sparse Post-Quantum Ratchet, an ML-KEM-768 ratchet whose output keys are mixed into each message key. |
| **SCKA** | Sparse Continuous Key Agreement: a key agreement that produces a new shared secret only now and then, not with every message. |
| **ML-KEM Braid** | The SCKA protocol inside SPQR: alternating ML-KEM-768 exchanges with overlapping key and ciphertext transfers. |
| **Epoch** | The period between two Braid secrets, numbered from 1; each completed exchange starts a new epoch with new chains. Epoch 0 names the chain derived from the SPQR authentication key before the first Braid secret. |
| **EK sender, CT sender** | The two Braid roles in an epoch: the EK sender sends the encapsulation key, the CT sender the ciphertext; they alternate. |
| **Authenticator** | SPQR's chained MAC state, a root key and a MAC key updated with each epoch secret, which MACs headers and ciphertexts. |
| **Erasure code** | An encoding in which any N chunks of an N-chunk payload rebuild it; SPQR uses Reed-Solomon over GF(2^16). |
| **Incremental ML-KEM** | The libcrux interface that splits the key into a 64-byte header (seed and key hash) and a vector, and the ciphertext into ct1, computable from the header, and ct2, which needs the vector. |
| **Triple Ratchet** | The Double Ratchet and SPQR run in parallel, with their message keys combined by HKDF. |
| **Version negotiation** | SPQR's first-message rule that lets a session fall back from V1 to V0 once, which libsignal now forbids. |
| **hax** | Cryspen's tool that translates Rust to F\* or ProVerif for verification. |

### Source map

The file of each component at the analysed commits.

| Component | File | Role |
|---|---|---|
| PQXDH | `rust/protocol/src/pqxdh.rs` | Handshake: DH values, KEM encapsulation, HKDF to three keys |
| KEM keys | `rust/protocol/src/kem.rs`, `kem/kyber1024.rs` | Key types and wire bytes, libcrux calls |
| Session setup | `rust/protocol/src/ratchet.rs`, `session.rs` | Prekey checks, Double Ratchet and SPQR initial states |
| Triple Ratchet | `rust/protocol/src/triple_ratchet.rs`, `ratchet/keys.rs` | Per-message key mixing, AES-CBC and MAC |
| Wire format | `rust/protocol/src/protocol.rs` | Message versions 3 and 4, the `pq_ratchet` field |
| SPQR API | `spqr/src/lib.rs` | `initial_state`, `send`, `recv`, version negotiation |
| ML-KEM Braid | `spqr/src/v1/` | The KEM state machine, chunked and unchunked |
| Erasure code | `spqr/src/encoding/` | Reed-Solomon code over GF(2^16) |
| SPQR chain | `spqr/src/chain.rs` | Per-epoch symmetric chains and out-of-order keys |
| Network TLS | `rust/net/infra/src/tcp_ssl.rs` | Client TLS group list |

### Security Implementation Checklist

The rows below are derived from the code and specifications read for this article. They apply to any implementation of a hybrid post-quantum handshake and ratchet of this design, not only to libsignal.

#### Handshake

A handshake that lets the server or an attacker remove or replace the KEM part gives a classical-only session that both parties believe is post-quantum.

| Check | Security requirement | Failure mode if violated |
|:---:|------------|------------|
| ☐ | Verify the identity-key signature over the KEM prekey before encapsulating. | A malicious server substitutes its own KEM key and learns the KEM secret. |
| ☐ | Refuse prekey messages of the pre-KEM version for new sessions. | An attacker forces X3DH and the first secret has no post-quantum protection. |
| ☐ | Reject a prekey message with a KEM prekey ID but no ciphertext, or the reverse. | Parsing ambiguities let a message skip the KEM step. |
| ☐ | Validate KEM public keys (FIPS 203 modulus check) before encapsulation. | A malformed key may lead to a weak or non-interoperable encapsulation. |
| ☐ | Feed every DH output and the KEM secret into one KDF with a protocol-specific label. | A partial combination loses the hybrid property. |

#### Post-quantum ratchet

The ratchet must keep advancing under loss and attack, and must not hold more secrets than one epoch needs.

| Check | Security requirement | Failure mode if violated |
|:---:|------------|------------|
| ☐ | Encode KEM data with an erasure code so that any N chunks rebuild an N-chunk payload. | An attacker drops one chunk forever and the ratchet stalls without a visible outage. |
| ☐ | Run one epoch at a time; generate the next key pair only after the current epoch completes. | A device compromise exposes the decapsulation keys of several future epochs. |
| ☐ | Check that the received key vector hashes to the value in the authenticated header. | An attacker swaps the key vector and controls the epoch secret. |
| ☐ | MAC the header with the current authenticator and the ciphertext with the authenticator updated by the new secret. | A key pair can be injected, or the EK sender accepts a ciphertext for a different secret. |
| ☐ | Bound forward jumps and stored skipped keys, and delete send seeds of past epochs. | Memory exhaustion by a malicious sender, or old keys recoverable after compromise. |

#### Combination, state and negotiation

The two ratchets must fail together: a message accepted with one key and not the other, or a state advanced on a forged message, breaks the guarantees of both.

| Check | Security requirement | Failure mode if violated |
|:---:|------------|------------|
| ☐ | Derive the message key from both ratchet outputs through one KDF. | Breaking one ratchet is enough to read the message. |
| ☐ | Cover the post-quantum header field with the message MAC. | A network attacker strips the SPQR data to force a downgrade. |
| ☐ | Commit both ratchet states only after the MAC and decryption succeed, and store them together. | A forged message desynchronises or rolls back one ratchet. |
| ☐ | Set the minimum post-quantum version to the deployed one once all peers support it. | A peer or attacker negotiates the post-quantum ratchet away. |
| ☐ | Never lower the minimum version after a higher version has been seen. | A crafted sequence of versions reopens a downgrade. |
| ☐ | Use the exact KDF labels of the implementation being matched, byte for byte. | Silent key mismatch and a fallback to error handling; `spqr`'s start label has two spaces (bytes 0x20 0x20) between "Chain" and "Start". |

#### Transport

The connection to the server carries the metadata around the end-to-end encrypted messages, and its key exchange faces the same recording threat.

| Check | Security requirement | Failure mode if violated |
|:---:|------------|------------|
| ☐ | Offer a hybrid group such as X25519MLKEM768 first in the client TLS group list. | Connection metadata stays exposed to harvest-now-decrypt-later. |

### Timeline

Events up to 4 December 2026.

| Date | Event | Why it matters here | Source |
|------|-------|---------------------|--------|
| 9 May 2023 | libsignal commit "Add Kyber KEM and implement PQXDH protocol" (v0.24.0). | First code of the post-quantum handshake. | [commit ff09619](https://github.com/signalapp/libsignal/commit/ff09619432e19e96231ebed913fe4433f26ee0d2) |
| 19 September 2023 | Signal announces PQXDH. | Public start of the post-quantum handshake. | [Signal blog, PQXDH](https://signal.org/blog/pqxdh/) |
| 13 August 2024 | NIST publishes FIPS 203 (ML-KEM). | Standard behind SPQR's ML-KEM-768 and the defined ML-KEM-1024 key type. | [NIST CSRC, FIPS 203](https://csrc.nist.gov/pubs/fips/203/final) |
| 17 January 2025 | Triple Ratchet paper posted (ePrint 2025/078, Eurocrypt 2025); revised on 13 March 2025. | Introduces erasure-code chunking and proves the hybrid security of the Triple Ratchet. | [ePrint 2025/078](https://eprint.iacr.org/2025/078) |
| 4 June 2025 | libsignal integrates SPQR (v0.74.0); `spqr` v1.0.0 tagged the same day. | The post-quantum ratchet enters the library. | [commit b7b8040](https://github.com/signalapp/libsignal/commit/b7b8040e3a19830d558000792fdf85126a3a9f14) |
| 13 June 2025 | libsignal rejects X3DH prekey messages (released in v0.75.0). | New sessions must use PQXDH. | [commit 69bb363](https://github.com/signalapp/libsignal/commit/69bb363840a3355b0d47027e99e7b317ec362bf9) |
| 2 October 2025 | Signal announces SPQR and the Triple Ratchet. | Public rollout of the post-quantum ratchet. | [Signal blog, SPQR](https://signal.org/blog/spqr/) |
| 3 April 2026 | libsignal forces SPQR v1 for new sessions (v0.92.0). | Downgrade to V0 no longer possible in new sessions. | [commit cf9a744](https://github.com/signalapp/libsignal/commit/cf9a7445c6e801e25b7d85ed41967133a089f4a3) |
| 12 November 2026 | `spqr` v1.7.0: no downgrade after a higher version is seen, ProVerif model extracted from Rust. | Version analysed here; new downgrade rule and proofs. | [commit 32cabd6](https://github.com/signalapp/SparsePostQuantumRatchet/commit/32cabd65be78e778180d9046557e215468576e43) |
| 3 December 2026 | libsignal-net offers X25519MLKEM768 first in TLS, in commit 6855558, released in v0.109.0 the same day. | The client now offers hybrid post-quantum key exchange to Signal's servers first; server support is not shown in the code. | [commit 6855558](https://github.com/signalapp/libsignal/commit/6855558e46bdd8f525cba1b05725512571311621) |

## Frequently Asked Questions

**Q: Which secrets go into the PQXDH key derivation, and what comes out?**

The input is 32 bytes of `0xFF`, then three DH values: identity key with signed prekey, ephemeral key with identity key, ephemeral key with signed prekey. A fourth DH value with the one-time prekey follows when one exists, and the Kyber-1024 shared secret comes last. HKDF-SHA256 expands it into three 32-byte keys: the Double Ratchet root key, its first chain key, and the SPQR authentication key.

**Q: Why does SPQR not send a full ML-KEM key with every message?**

An ML-KEM-768 key and ciphertext total 2,272 bytes, where the Double Ratchet adds one X25519 public key to each message, 32 bytes, or 33 with libsignal's type byte. SPQR spreads them over many messages as 32-byte erasure-coded chunks, so each message grows by about 37 bytes and a dropped message does not stall the exchange.

**Q: What does the erasure code add over sending chunks one after the other?**

With plain chunks, an attacker who always drops the same chunk stops the key exchange while the conversation goes on. With the Reed-Solomon code, any N chunks rebuild the N-chunk payload, so the attacker must block almost every message, 65,501 of every 65,536 because chunk indices repeat after 65,536, which users notice as an outage.

**Q: How does the Braid let both parties send KEM data at the same time?**

ML-KEM's shared secret and the large first part of the ciphertext depend only on the key's seed and hash. The EK sender first sends that 64-byte header (with a MAC); the CT sender then sends ct1 while the EK sender sends the 1,152-byte key vector. Only ct2 waits for the full key.

**Q: An attacker on the network removes the SPQR field from every message of a new session. What happens?**

The field is covered by the message MAC, so removing it breaks the MAC and the message is rejected. Even an attacker who could compute a valid MAC would fail: libsignal sets the SPQR minimum version to V1 for new sessions, so a message without SPQR data fails with `MinimumVersion`.

**Q: Does SPQR protect a session against an active quantum attacker who intercepts the handshake?**

No. PQXDH authentication relies on X25519 and XEdDSA identity keys, which such an attacker could forge. The SPQR authenticator is derived from the handshake output, so an attacker who sits in the middle from the first message also holds the SPQR authentication chain. SPQR and PQXDH address passive recording and compromise recovery, not quantum impersonation.

**Q: If a device's Double Ratchet state leaks to a quantum attacker, when do new messages become secret again?**

The Double Ratchet alone never heals against that attacker, who can recompute each new X25519 output. Secrecy returns once the attacker has lost access and the Braid has produced fresh secrets. The epoch after the compromise is secure again, because its secret comes from a fresh ML-KEM key pair. Message keys lag one epoch behind the Braid, which is why the Double Ratchet specification counts healing for messages after two SCKA output keys are mixed in.

**Q: What do the formal proofs not cover?**

hax/F\* proves panic freedom and the GF(2^16) arithmetic, not security. The ProVerif model compiled from the Rust code covers the unchunked Braid for up to 4 epochs, without chunking, version negotiation or the message-key chain, and with symbolic primitives. The KEM implementation itself is trusted from libcrux.

## Gaps

These points were not settled by the sources read for this article.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The KEM prekey type uploaded by the Signal apps (Kyber1024 `0x08` or ML-KEM-1024 `0x0A`) is inferred from libsignal's default features, not read from an app. | The article states that the deployed handshake uses round-3 Kyber-1024. | The prekey generation code of [Signal-Android](https://github.com/signalapp/Signal-Android), Signal-iOS and Signal-Desktop. |
| How often bundles contain a one-time KEM prekey rather than the last-resort one is not published. | Without a one-time KEM prekey, a later compromise of the last-resort key plus a quantum computer reveals the handshake secret. | Signal-Server's prekey handling, not read for this article. |
| The Triple Ratchet proof ([ePrint 2025/078](https://eprint.iacr.org/2025/078)) covers a generic composition instantiated with Katana-CKA, and the paper closest to the Braid ([ePrint 2025/2267](https://eprint.iacr.org/2025/2267)) proves a related protocol, Opp-UniKEM-CKA; neither was checked against libsignal's Braid and its KDF combination. | The computational guarantees for the deployed design rest on these related proofs and on the symbolic ProVerif models. | The papers' constructions compared with `spqr` and `ratchet/keys.rs`. |
| The archiving of sessions without SPQR is announced in the SPQR post; only the library flag that marks them unusable was read. | Whether every existing session is now covered by SPQR. | Signal app release notes and the apps' use of `SessionRecord_HasUsableSenderChain`. |
| `libcrux-ml-kem` 0.0.10, [libcrux issue 1275](https://github.com/cryspen/libcrux/issues/1275) and the BoringSSL fork (`boring` tag signal-v5.4.0) were not reviewed. | The KEM and TLS primitives are trusted, not checked. | The libcrux repository and the signalapp/boring tag. |
| The hax/F\* and ProVerif proofs were not run; results are quoted from `proofs/fstar/proofs.md` and `STATUS.md`. | The verification claims rest on the repository's own documents and CI. | Run `hax.py prove` and `hax.py prove-proverif` in a container at commit 3a69df8. |
| The code comment, unchanged by commit 6855558, says the TLS group list cannot be more specific "because of the fallback proxies"; what these proxies are, and whether they support X25519MLKEM768, is not stated in the code read. | Connections through such a proxy may fall back to a classical group. | libsignal-net's proxy and route code, `rust/net/infra/src/route/`. |
| The sources read cover one-to-one sessions; whether SPQR also protects group messages (sender keys), sealed sender or the sessions between linked devices was not checked. | The scope of the post-quantum guarantee in the apps. | libsignal's group-cipher code and the Signal apps. |
| How many messages an epoch takes in practice, and how long the post-quantum key stays unchanged when only one party writes, is not measured in the sources. | Healing needs traffic in both directions, since the EK sender needs ct1 and ct2 from its peer. | The ML-KEM Braid specification, section 3.4, and the paper it cites there as reference [3]. |
| Server support for X25519MLKEM768 is implied by the client change, not read from server code. | Whether the hybrid group is negotiated in practice or the client falls back to X25519. | Signal's chat server configuration or a TLS handshake capture. |
| The SPQR start label in the code is "Signal PQ Ratchet V1 Chain", two spaces (bytes 0x20 0x20), then "Start", while its other labels use one space, as in "Signal PQ Ratchet V1 Chain Add Epoch". The specification gives only the suffix "Chain Start". Whether the double space is intended is not documented. The specification's per-message function `KDF_SCKA_CK` also differs from the code: it lists input key material `sk` and the label "Chain Start", where the code uses the current seed and the counter followed by "Chain Next". | An independent implementation must copy the label byte for byte from the code, not rebuild it from the specification. | The [Double Ratchet specification](https://signal.org/docs/specifications/doubleratchet/), section 7.2, against `chain.rs` line 370. |
| The prerequisite that only the key agreement needs to be post-quantum against harvest now, decrypt later, because AES-256 and SHA-256 keep a large margin, was written from general knowledge. Checked on 2026-12-29: confirmed, with two limits the sources state. PQXDH section 4.7 says this protection "is primarily derived from pqkem" but "also requires that aead provides post-quantum IND-CPA and INT-CTXT security", calls the estimate uncertain, and takes NIST placing key search on AES-256 at its highest security level as a sign that "an appropriate AEAD mode of AES256 will suffice". NIST IR 8547 (section 4.1.3, Tables 6 and 8) believes every approved symmetric primitive with at least 128 bits of classical security meets at least category 1, puts AES-256 in category 5 and SHA-256 in category 2 for collisions and 5 for preimages, and does not expect to transition away from its symmetric standards (section 2.1.3). | The margin is NIST's assessment, not a proof, and it covers confidentiality against a passive attacker only: PQXDH authentication stays classical (section 4.8). | E. Kret, R. Schmidt, [The PQXDH Key Agreement Protocol](https://signal.org/docs/specifications/pqxdh/), revision 3, 2023-05-24, last updated 2024-01-23, sections 4.7 and 4.8, accessed 2026-12-29; NIST, [IR 8547 *Transition to Post-Quantum Cryptography Standards*](https://doi.org/10.6028/NIST.IR.8547), October 2026, sections 2.1.3 and 4.1.3, accessed 2026-12-29. |
| The prerequisite that the Double Ratchet's Diffie-Hellman step is "triggered when the direction of conversation changes" was written from general knowledge. Checked on 2026-12-29: confirmed as a paraphrase. The specification's trigger is the receipt of a new ratchet public key: "When a new ratchet public key is received from the remote party, a DH ratchet step is performed", which "results in a 'ping-pong' behavior as the parties take turns replacing ratchet key pairs" (section 2.3). libsignal does the same at the analysed commit: `ensure_receiver_chain` runs `dh_ratchet_step` when a message arrives under a sender ratchet key that has no receiving chain yet. | A party that sends many messages in a row performs no DH step until it receives a reply carrying a new key, so classical healing, like SPQR's, needs traffic in both directions. | T. Perrin, M. Marlinspike, R. Schmidt, [The Double Ratchet Algorithm](https://signal.org/docs/specifications/doubleratchet/), revision 4, 2025-11-04, section 2.3, accessed 2026-12-29; libsignal [`rust/protocol/src/double_ratchet.rs`, lines 178-195](https://github.com/signalapp/libsignal/blob/d61274700dfd1fb67326f6d6526253c1a1e38328/rust/protocol/src/double_ratchet.rs#L178-L195), commit d612747 (v0.109.0), accessed 2026-12-29. |

## References

### Analyzed source

- [signalapp/libsignal](https://github.com/signalapp/libsignal), analyzed at commit [`d61274700dfd1fb67326f6d6526253c1a1e38328`](https://github.com/signalapp/libsignal/tree/d61274700dfd1fb67326f6d6526253c1a1e38328) (release [v0.109.0](https://github.com/signalapp/libsignal/releases/tag/v0.109.0)), 2026-12-04
- [signalapp/SparsePostQuantumRatchet](https://github.com/signalapp/SparsePostQuantumRatchet), analyzed at commit [`3a69df8f01179fce970693f072b710a8ab8dc6c2`](https://github.com/signalapp/SparsePostQuantumRatchet/tree/3a69df8f01179fce970693f072b710a8ab8dc6c2) (release [v1.7.0](https://github.com/signalapp/SparsePostQuantumRatchet/releases/tag/v1.7.0)), 2026-12-04

### Specifications

- E. Kret, R. Schmidt, [The PQXDH Key Agreement Protocol](https://signal.org/docs/specifications/pqxdh/), revision 3, 2023-05-24, last updated 2024-01-23
- T. Perrin, M. Marlinspike, R. Schmidt, [The Double Ratchet Algorithm](https://signal.org/docs/specifications/doubleratchet/), revision 4, 2025-11-04, whose sections 5 and 6 cover SPQR and the Triple Ratchet
- R. Schmidt, [The ML-KEM Braid Protocol](https://signal.org/docs/specifications/mlkembraid/), revision 1, 2025-02-21, last updated 2025-09-26
- NIST, [FIPS 203, Module-Lattice-Based Key-Encapsulation Mechanism Standard](https://csrc.nist.gov/pubs/fips/203/final), 2024-08-13
- H. Krawczyk, P. Eronen, [RFC 5869, HMAC-based Extract-and-Expand Key Derivation Function (HKDF)](https://datatracker.ietf.org/doc/html/rfc5869), 2010

### Signal announcements

- Signal, [Quantum Resistance and the Signal Protocol](https://signal.org/blog/pqxdh/), 19 September 2023
- G. Connell, R. Schmidt, [Signal Protocol and Post-Quantum Ratchets](https://signal.org/blog/spqr/), 2 October 2025

### Papers

- Y. Dodis, D. Jost, S. Katsumata, T. Prest, R. Schmidt, [Triple Ratchet: A Bandwidth Efficient Hybrid-Secure Signal Protocol](https://eprint.iacr.org/2025/078), IACR ePrint 2025/078, Eurocrypt 2025
- K. Hashimoto, S. Katsumata, T. Wiggers, [Bundled Authenticated Key Exchange: A Concrete Treatment of (Post-Quantum) Signal's Handshake Protocol](https://eprint.iacr.org/2025/040), IACR ePrint 2025/040, USENIX Security 2025
- B. Auerbach, Y. Dodis, D. Jost, S. Katsumata, R. Schmidt, [How to Compare Bandwidth Constrained Two-Party Secure Messaging Protocols](https://eprint.iacr.org/2025/2267), IACR ePrint 2025/2267, USENIX Security 2025
- K. Bhargavan, C. Jacomme, F. Kiefer, [PQXDH formal analysis git repository](https://github.com/Inria-Prosecco/pqxdh-analysis), cited by the PQXDH specification

### Related articles

- [ML-KEM — The Module-Lattice Key-Encapsulation Standard (FIPS 203)]({{site.url_complet}}/2026/06/29/ml-kem-fips-203-post-quantum-key-encapsulation/)
- [Post-Quantum Cryptography in 2026 — The Algorithms, What They Do and Who Deploys Them]({{site.url_complet}}/2026/10/29/post-quantum-cryptography-algorithms-overview/)
- [TLS 1.3 - Overview]({{site.url_complet}}/2024/11/04/TLS1.3-overview/)
- [HMAC - Hash-Based Message Authentication Code]({{site.url_complet}}/2024/11/27/hmac/)
- [Post-Quantum Migration Deadlines by Country - What Each Issuer Requires and When]({{site.url_complet}}/2026/12/04/post-quantum-migration-deadlines-by-country/)
- [AWS-LC Post-Quantum Support - How ML-KEM and ML-DSA Fit in a FIPS 140-3 Module]({{site.url_complet}}/2026/12/04/aws-lc-ml-kem-ml-dsa-fips-library/)
