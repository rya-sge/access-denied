---
layout: post
title: "Seal: Identity-Based Encryption for Onchain Access Control"
date:   2025-09-27
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: blockchain cryptography
tags: sui walrus move seal KEM DEK
description: Seal is a framework that allows developers to encrypt data using Identity-Based Encryption (IBE) while enforcing onchain access policies on Sui. 
image: /assets/article/cryptographie/2025-09-27-seal-overview-mindmap.png
isMath: true
isMermaid: true
---

Seal is a framework that allows developers to encrypt data using **Identity-Based Encryption (IBE)** while enforcing **onchain access policies** on Sui. The system abstracts away cryptographic details from users and developers, ensuring data confidentiality even from Seal itself.

In summary: 

- Application developers and users can use Seal to secure sensitive data at rest on decentralized storage like [Walrus](https://docs.wal.app/) or any other onchain / offchain storage. 
- Seal enables identity-based encryption and decryption of sensitive data, with access controlled by onchain policies on Sui. 
- Lightweight key servers enforce these policies and provide threshold-based decryption keys
- Developers can integrate easily using the [TypeScript SDK](https://www.npmjs.com/package/@mysten/seal).

[TOC]

## What you need to know first

Seal combines pairing-based cryptography with Sui's execution model, and the article uses the following concepts without explaining them.

- **Bilinear pairing and BLS12-381**: a pairing is a map $$e$$ from two elliptic-curve groups to a third one such that $$e(aP, bQ) = e(P, Q)^{ab}$$. Boneh-Franklin IBE is built on this property, and Seal instantiates it on the pairing-friendly curve BLS12-381; see [Understanding zk-SNARK: A Deep Dive into Zero-Knowledge Proofs]({{site.url_complet}}/2025/07/29/zk-snark-overview/) for another use of pairings.
- **Threshold (t-of-n) schemes**: a secret is split so that any $$t$$ of $$n$$ parties can recover it while fewer than $$t$$ learn nothing. Seal's threshold mode lets a user recover a key from any $$t$$ of the chosen key servers, so up to $$n - t$$ of them can be offline; [Introduction to Shamir's Secret Sharing - How to share a secret]({{site.url_complet}}/2024/10/29/shamir-secret-sharing-introduction/) shows the classic construction.
- **Multi-party computation (MPC)**: a set of parties jointly compute a function of their secret inputs without any of them seeing the others' inputs. An MPC committee can thus act as one key server whose master secret key never exists in a single place; see [Inside the Zama KMS — Threshold Key Management for FHE, From MPC Protocol to Enclave Deployment]({{site.url_complet}}/2026/09/18/zama-kms-threshold-key-management-architecture-and-operation/).
- **Authenticated encryption**: an encryption mode that provides both confidentiality and integrity, so a modified ciphertext is rejected at decryption. AES-256-GCM, one of Seal's DEM options, is such a mode.
- **Sui Move packages**: on Sui, smart contracts are Move modules published together as a package with its own on-chain ID. Seal uses that ID as a namespace, so only the package's own `seal_approve` function decides who may obtain keys for identities under it.
- **Programmable Transaction Block (PTB)**: a Sui transaction made of a sequence of commands, such as calls to Move functions. A key request carries a PTB that calls `seal_approve`, and the key server returns a key only if that call would succeed.
- **BCS**: Binary Canonical Serialization, the byte encoding used by Move and Sui. The time-lock example uses it to decode the timestamp stored in the identity bytes.

------

## Identity-Based Encryption (IBE)

An IBE scheme consists of four algorithms:

- **Setup() → (msk, mpk):** Generates a master secret and public key.
- **Derive(msk, id) → sk:** Produces a derived secret key for an identity.
- **Encrypt(mpk, id, m) → c:** Encrypts a message under an identity.
- **Decrypt(sk, c) → m:** Recovers the message.

**Correctness:**
$$
\begin{aligned}
Decrypt(Derive(msk, id), Encrypt(mpk, id, m)) = m
\end{aligned}
$$
The **identity domain is arbitrary**, allowing Seal to bind onchain strings to IBE identities.

------

## Seal Components

### Onchain Access Policies

- Each Move package (`PkgId`) controls a namespace `[PkgId]*`.
- Developers implement `seal_approve` to define authorization.
- Example: **Time-lock encryption**

```
entry fun seal_approve(id: vector<u8>, c: &clock::Clock) {
    let mut prepared: BCS = bcs::new(id);
    let t = prepared.peel_u64();
    assert!(prepared.into_remainder_bytes().length() == 0 && c.timestamp_ms() >= t, 1);
}
```

- Identity `[PkgId][bcs::to_bytes(T)]` is accessible only after timestamp `T`.

------

### Off-Chain Key Servers

- Hold the **IBE master secret key**.
- Only return derived keys if **onchain policies approve**.
- **APIs:**
  - `/v1/service` → Metadata
  - `/v1/fetch_key` → Derived keys (signed request, PTB, encrypted response)

**Advanced deployments:**

- Threshold encryption (`t-of-n`)
- MPC committees for decentralized key servers

------

### User Sessions

- Users approve key access per package via wallet.
- Session keys allow **temporary retrieval** of derived keys without repeated confirmations.

------

## Cryptographic Primitives

### KEM (Key Encapsulation Mechanism)

- **Boneh-Franklin IBE on BLS12-381**
- Encrypts a **symmetric key** (DEK) under an identity.
- Allows threshold/MPC setups and identity-based key management.

### DEM (Data Encapsulation Mechanism)

- Encrypts the **actual data** using the DEK.
- Current options:
  - **AES-256-GCM:** Authenticated encryption
  - **HMAC-CTR:** For onchain decryption scenarios

**Workflow:**

1. Generate a random DEK.
2. Encrypt data with DEK (DEM).
3. Encrypt DEK under identity using KEM.
4. Store/transmit `(encrypted DEK, encrypted data)`.

------

## Decentralization and Trust Model

- Users select one or more key servers based on trust assumptions.
- Threshold encryption ensures privacy and liveness.
- MPC committees allow dynamic membership of key server participants.
- Once data is encrypted, the key server set is fixed.

------

## Security Assumptions

1. **Key server integrity:** Fewer than the threshold of servers are compromised.
2. **Correct access policies:** Package code enforces rules accurately. Policy changes are onchain and transparent.

------

## Use Cases

- Time-lock encryption for MEV-resistant trading
- Secure voting
- Subscription-based or role-based encrypted data access

------

## Conclusion

Seal provides a **flexible, generic, and decentralized** approach for encrypting data with identity-based keys, combining onchain access control with off-chain key management. The sections above establish the following points:

- **Identities.** An IBE scheme encrypts under an arbitrary identity, so Seal can use onchain strings as identities. Each Move package controls the namespace `[PkgId]*`, and its `seal_approve` function decides who may obtain the key of an identity in it, as the time-lock example does with a timestamp `T`.
- **Key servers.** A key server holds an IBE master secret key and returns a derived key through `/v1/fetch_key` only when the onchain policy approves the request, which is signed and carries a PTB. Session keys let a user retrieve derived keys for a package without confirming each request in the wallet.
- **Encryption.** Seal combines a KEM and a DEM: a random DEK encrypts the data with AES-256-GCM, or with HMAC-CTR when decryption happens onchain, and the DEK is encrypted under the identity with Boneh-Franklin IBE on BLS12-381.
- **Trust.** Users choose their key servers. In a `t-of-n` threshold configuration, the data stays private while fewer than `t` servers are compromised and stays decryptable while `t` of them are reachable. MPC committees allow dynamic membership, but once data is encrypted the set of key servers is fixed.
- **Assumptions.** Seal's guarantees rest on two assumptions: fewer than the threshold of key servers are compromised, and the package code enforces its access rule correctly.

The diagram summarises how data is encrypted, how a user obtains a key, and where each of the two security assumptions applies.

```mermaid
flowchart TD
    E["Encryptor: random DEK,<br/>data under the DEM"] --> W["DEK under Boneh-Franklin IBE<br/>for identity PkgId plus id"]
    W --> S["Stored: encrypted DEK and encrypted data"]
    U["User with a session key"] -->|"fetch_key: signed request and PTB"| K["Chosen key servers, t of n"]
    K -->|"checks that seal_approve succeeds"| P["Move package policy<br/>for the namespace PkgId"]
    K -->|"derived key for the identity"| U
    U --> D["Decrypt t key shares with the derived keys,<br/>rebuild the base key and the DEK,<br/>then decrypt the data"]
    S --> D
    A1["Assumption: fewer than t<br/>key servers compromised"] -.-> K
    A2["Assumption: the package code<br/>enforces the rule correctly"] -.-> P
```

![Mindmap of Seal covering its goal, identity-based encryption, its components, the KEM and DEM primitives, the trust model and use cases]({{site.url_complet}}/assets/article/cryptographie/2025-09-27-seal-overview-mindmap.png)

## Annex

### Key Terms

The table defines the terms the article uses, from the IBE algorithms to Seal's components and its encryption layers.

| Term | Definition |
|------|------------|
| **Identity-Based Encryption (IBE)** | A public-key scheme in which a message is encrypted under an arbitrary identity string, and the matching secret key is derived from a master secret key. |
| **Identity** | The string under which data is encrypted; in Seal it is an on-chain value prefixed by the package ID, such as `[PkgId][bcs::to_bytes(T)]`. |
| **Master secret key (msk)** | The secret produced by `Setup`, held by a key server and used to derive the secret key of any identity. |
| **Master public key (mpk)** | The public key produced by `Setup`, with which anyone can encrypt under any identity. |
| **Derived key** | The secret key for one identity, returned by a key server through `/v1/fetch_key` only when the on-chain policy approves. |
| **Boneh-Franklin IBE** | The IBE scheme Seal uses as its KEM, instantiated on the BLS12-381 curve. |
| **Key server** | An off-chain service that holds an IBE master secret key and enforces on-chain policies before releasing derived keys. |
| **Access policy** | The rule, written in a Move package, that decides who may obtain the key for an identity in the package's namespace. |
| **`seal_approve`** | The Move function a developer implements to authorize key access; the key is released only if it does not abort. |
| **Namespace** | The set of identities `[PkgId]*` controlled by one Move package. |
| **Time-lock encryption** | A policy under which an identity becomes decryptable only after a given timestamp, checked against the Sui clock. |
| **Threshold encryption** | A `t-of-n` configuration in which a user needs keys from $$t$$ of the $$n$$ chosen key servers, so that fewer than $$t$$ compromised servers cannot decrypt. |
| **MPC committee** | A group of participants that jointly runs a key server, which allows dynamic membership. |
| **Session key** | A temporary key, approved once per package in the user's wallet, that retrieves derived keys without repeated confirmations. |
| **KEM** | Key Encapsulation Mechanism: the part that encrypts the symmetric data key under an identity, here with Boneh-Franklin IBE. |
| **DEM** | Data Encapsulation Mechanism: the part that encrypts the actual data with the data key. |
| **DEK** | Data Encryption Key: the random symmetric key generated for each encryption, used by the DEM and wrapped by the KEM. |
| **AES-256-GCM** | The authenticated-encryption DEM option of Seal. |
| **HMAC-CTR** | The DEM option of Seal meant for decryption on chain. |
| **Walrus** | A decentralized storage network on which Seal-encrypted data can be stored. |

## Frequently Asked Questions

**Q: Why does Seal use identity-based encryption rather than ordinary public-key encryption?**

In IBE, `Encrypt` needs only the master public key and an identity, and the identity domain is arbitrary. Data can therefore be encrypted under an onchain string, such as a package ID followed by a timestamp, before anyone holds the matching secret key. The key is derived later, with `Derive(msk, id)`, and Seal's key servers derive it only for a user whom the package's policy approves.

**Q: How does the time-lock example decide when data can be decrypted?**

The identity is the package ID followed by the BCS encoding of a timestamp `T`. The package's `seal_approve` reads a `u64` from the identity bytes, checks that no bytes remain after it, and aborts unless the Sui clock shows a time at or after `T`. Since a key server returns the derived key only if `seal_approve` succeeds, the key for that identity is not released before `T`.

**Q: What do the KEM and the DEM each do?**

The DEM encrypts the data itself with a random DEK, using AES-256-GCM, which also protects integrity, or HMAC-CTR when the data has to be decrypted onchain. The KEM encrypts only the DEK, under an identity, with Boneh-Franklin IBE on BLS12-381. The stored or transmitted result is the pair of the encrypted DEK and the encrypted data.

**Q: Data is encrypted for a 2-of-3 set of key servers. What happens if one server goes offline, or if one is compromised?**

Both cases leave the data usable and private:

- With one server offline, the user still obtains derived keys from the other two, which meets the threshold, so decryption works.
- With one server compromised, the attacker holds one master secret key, below the threshold of two, so it cannot decrypt alone.

The data is exposed once two servers are compromised, and it can no longer be decrypted once two are offline.

**Q: Can the key servers for a piece of data be replaced after it is encrypted?**

No. The article's trust model states that the key server set is fixed once data is encrypted, since the DEK was encrypted for those servers. MPC committees soften this: a committee acts as one key server whose participants can change, so the membership can evolve while the encrypted data keeps pointing at the same key server.

**Q: Does a user have to trust the key servers?**

Yes, within the threshold. A key server holds an IBE master secret key, and `Derive(msk, id)` produces the key of any identity, so a single server used alone could derive every key it serves. The first security assumption is therefore that fewer than the threshold of servers are compromised. The second is that the package code enforces its rule correctly, since a key server releases whatever `seal_approve` allows.

## Gaps

The following points are not settled by the article or its sources, and are worth checking before relying on it.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The article names Boneh-Franklin IBE on BLS12-381 without the variant, the group that holds identities, or how an identity is hashed to the curve. | These choices decide the scheme's security proof and whether another implementation can interoperate. | The KEM section of [Seal - Design](https://github.com/MystenLabs/seal/blob/0bd97cd093d23cea300a7ad6a00c0d4ce48ec377/docs/content/Design.mdx). |
| The `/v1/fetch_key` response is described as encrypted, without saying to which key or with which scheme. | A response readable in transit would hand the derived key to anyone on the path. | The key server API section of [Seal - Design](https://github.com/MystenLabs/seal/blob/0bd97cd093d23cea300a7ad6a00c0d4ce48ec377/docs/content/Design.mdx). |
| HMAC-CTR is given as the DEM for onchain decryption, without its construction or whether it authenticates the ciphertext. | A reader cannot compare its guarantees with AES-256-GCM's. | The DEM section of [Seal - Design](https://github.com/MystenLabs/seal/blob/0bd97cd093d23cea300a7ad6a00c0d4ce48ec377/docs/content/Design.mdx). |
| The lifetime and scope of a session key are not given. | A long-lived session key widens what a stolen browser session can retrieve. | The user-session section of [Seal - Design](https://github.com/MystenLabs/seal/blob/0bd97cd093d23cea300a7ad6a00c0d4ce48ec377/docs/content/Design.mdx) and the [TypeScript SDK](https://www.npmjs.com/package/@mysten/seal). |
| The article does not say how a package upgrade affects the policy of data already encrypted under its namespace, while it states that policy changes are onchain and transparent. | If the policy can change after encryption, the access rule a writer relied on is not fixed. | The access-policy section of [Seal - Design](https://github.com/MystenLabs/seal/blob/0bd97cd093d23cea300a7ad6a00c0d4ce48ec377/docs/content/Design.mdx). |
| The article and its summary describe the DEK as encrypted under the identity with Boneh-Franklin IBE. In the code at commit `0bd97cd` (2026-12-09), `seal_encrypt` draws a random 32-byte base key, splits it with Shamir sharing over GF(256) into one share per chosen key server, encrypts each share with Boneh-Franklin IBE under that server's master public key, and derives the DEM key from the base key with SHA3-256. A user therefore decrypts `t` shares with the derived keys, recombines the base key, and then derives the DEK. | This is why a single compromised server below the threshold learns nothing, and why the set of servers cannot change after encryption. | `crates/crypto/src/lib.rs` and `crates/crypto/src/tss.rs` in [MystenLabs/seal at commit 0bd97cd](https://github.com/MystenLabs/seal/tree/0bd97cd093d23cea300a7ad6a00c0d4ce48ec377) (2026-12-09, accessed 2026-12-29). |
| The design document moved from `docs/Design.md` to `docs/content/Design.mdx` when the project moved its documentation to Docusaurus; the reference now points at the pinned copy at commit 0bd97cd. | A text pinned to one commit can fall behind the current design. | [Seal - Design at commit 0bd97cd](https://github.com/MystenLabs/seal/blob/0bd97cd093d23cea300a7ad6a00c0d4ce48ec377/docs/content/Design.mdx) (undated document, accessed 2026-12-29). |
| The References point at the `main` branch of the Seal repository with no pinned commit, and the time-lock `seal_approve` code may differ from the current examples. | The design and the example can change after the article was written. | The [MystenLabs/seal repository](https://github.com/MystenLabs/seal) history, to pin the commit the article describes. |
| The introduction states that data stays confidential "even from Seal itself", while key servers hold master secret keys. | The claim holds only under the threshold assumption, which the introduction does not state. | The trust-model section of [Seal - Design](https://github.com/MystenLabs/seal/blob/0bd97cd093d23cea300a7ad6a00c0d4ce48ec377/docs/content/Design.mdx). |
| The References list "ChatGPT to summarize the documentation". | A summary written by a model can drift from the design it summarises. | Each section against [Seal - Design](https://github.com/MystenLabs/seal/blob/0bd97cd093d23cea300a7ad6a00c0d4ce48ec377/docs/content/Design.mdx) and [seal.mystenlabs.com](https://seal.mystenlabs.com). |
| The prerequisites give background from general knowledge: the pairing equation, the definitions of MPC and of authenticated encryption, PTBs and BCS. | These points were not taken from a cited source. | The Sui documentation on PTBs and BCS (no URL opened for this pass) and the cryptographic sections of [Seal - Design](https://github.com/MystenLabs/seal/blob/0bd97cd093d23cea300a7ad6a00c0d4ce48ec377/docs/content/Design.mdx). |

## References

- [seal.mystenlabs.com](https://seal.mystenlabs.com)
- [Seal - Design](https://github.com/MystenLabs/seal/blob/0bd97cd093d23cea300a7ad6a00c0d4ce48ec377/docs/content/Design.mdx), MystenLabs/seal repository at commit 0bd97cd (the file moved from `docs/Design.md` when the docs moved to Docusaurus), undated, accessed 2026-12-29
- [github.com/MystenLabs/seal](https://github.com/MystenLabs/seal)
- ChatGPT to summarize the documentation

### Related articles

- [Introduction to Shamir’s Secret Sharing - How to share a secret]({{site.url_complet}}/2024/10/29/shamir-secret-sharing-introduction/)
- [Overview, security and applications of Multi-Party Computation (MPC)]({{site.url_complet}}/2024/10/21/mpc-protocol-overview/)
- [Inside the Zama KMS — Threshold Key Management for FHE, From MPC Protocol to Enclave Deployment]({{site.url_complet}}/2026/09/18/zama-kms-threshold-key-management-architecture-and-operation/)
- [ML-KEM — The Module-Lattice Key-Encapsulation Standard (FIPS 203)]({{site.url_complet}}/2026/06/29/ml-kem-fips-203-post-quantum-key-encapsulation/)
