---
layout: post
title: "RAILGUN: Privacy Infrastructure for DeFi"
date:   2025-10-28
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: blockchain ethereum ZKP
tags: railgun zk-snark zeroknwoledgeproof
description: How RAILGUN hides senders, recipients, tokens and amounts on EVM chains with Groth16 zk-SNARKs, a Merkle tree of encrypted UTXOs and Broadcasters.
image: /assets/article/blockchain/defi/railgun/railgun-mindmap.png
isMath: false
---

RAILGUN is a privacy system built on Ethereum and other EVM-compatible blockchains. Its smart contracts shield user activity, hiding the **sender**, **recipient**, **token type** and **amount** of the transfers made inside the pool, while keeping composability with other smart contracts.

Unlike mixers or simple transaction obfuscation tools, RAILGUN enables users to interact privately with decentralized finance (DeFi) protocols while maintaining compatibility with existing ERC-20, ERC-721, and ERC-1155 tokens.
 This is achieved through a combination of **zk-SNARK cryptography**, **Merkle Tree–based state management**, and **community broadcasters** that mask on-chain identities.

> Warning: this article is still in draft state and its content is still mainly taken from the [documentation](https://docs.railgun.org/wiki) summarized with the help of ChatGPT. Its content should become more personal later.

[TOC]

## What you need to know first

RAILGUN combines several building blocks that the article names without explaining them.

- **UTXO model and notes**: in a UTXO model, a balance is a set of discrete outputs that are consumed whole by a transaction and replaced by new outputs. RAILGUN applies this model inside its contracts, where each private output is an encrypted note; see [The Extended UTXO Model, and How It Differs from Bitcoin]({{site.url_complet}}/2026/07/16/eutxo-vs-bitcoin-utxo/).
- **Merkle inclusion proof**: a Merkle tree summarises all its leaves in one root, and a path of sibling hashes proves that a leaf belongs to the tree. A zk-SNARK can check that path without revealing the leaf, which is how a spend proves that a note exists; the same mechanism is detailed in [Tornado Cash Circuits - Overview]({{site.url_complet}}/2025/11/19/tornado-cash-overview/).
- **Pairing precompiles**: verifying a Groth16 proof requires a pairing check on the BN254 (alt_bn128) curve. Ethereum exposes this curve through precompiled contracts, EIP-196 for point addition and scalar multiplication and EIP-197 for the pairing, which makes on-chain verification affordable.
- **Baby Jubjub**: a twisted Edwards elliptic curve defined over the scalar field of BN254, so that its operations can be expressed cheaply inside a SNARK circuit. RAILGUN's spending key lives on this curve.
- **ZK-friendly hash function**: inside a circuit, a hash costs as many constraints as its operations require. Poseidon is designed from field arithmetic and needs far fewer constraints than SHA-256 or Keccak, which is why RAILGUN uses it for its commitments and Merkle tree.
- **Meta-transaction**: a transaction that the user signs but a third party submits and pays gas for, being reimbursed in another way. RAILGUN's Broadcasters use this pattern so that the user can pay the fee in any token.

------

## Core Architecture

### Private Balances and Privacy Set

The foundation of RAILGUN is its **Private Balance system**, which holds user assets within encrypted smart contract states.
 These balances are referred to as a **privacy set**: a pool of shielded assets where any transaction could have originated from any participant in that pool.

#### Privacy Factors

The strength of privacy depends on factors such as:

- The total number of unique users and shielded transactions
- Total Value Locked (TVL) in the smart contracts
- The transaction and trading volume within RAILGUN

A larger and more active privacy set creates greater obfuscation, as interactions are statistically less likely to be traced back to a specific user or token.

Common tokens like **USDC** or **DAI** provide greater anonymity due to higher transaction density compared to niche assets.

------

## Zero-Knowledge Cryptography in RAILGUN

RAILGUN’s privacy guarantees are anchored by **zk-SNARKs (Zero-Knowledge Succinct Non-Interactive Arguments of Knowledge)**.

You can find more details about zk-SNARK in my article [Understanding zk-SNARK: A Deep Dive into Zero-Knowledge Proofs]({{site.url_complet}}/2025/07/29/zk-snark-overview/)

These allow a prover (user) to demonstrate ownership of tokens and permission to spend them without revealing any identifying details. The proof’s compactness and efficiency make it suitable for on-chain verification, enabling private yet fully verifiable state changes.

### Elliptic Curve Cryptography

RAILGUN employs elliptic curve cryptography (ECC) to reduce key size and improve proof efficiency.
 It uses the **Groth16** zk-SNARK protocol, the same proving system that powered Zcash’s early shielded transactions.

The circuits operate on elliptic curve pairings (EIP-196 and EIP-197) allowing proofs to be verified by Ethereum smart contracts directly.

------

### Circuit Design

The RAILGUN system is built on **54 zk-SNARK circuits**, each supporting different transaction types and input/output combinations.
 Each circuit is parameterized by the number of UTXO inputs and outputs.

Examples:

- **1 → 2**: Splitting one note into two recipients.
- **7 → 2**: Merging seven inputs and sending to two destinations.
- **5 → 1**: Multi-token send or swap operations.

This modular design allows RAILGUN to efficiently handle:

- Private swaps with variable liquidity.
- Multi-token sends.
- NFT shielding and DeFi composability (e.g., Uniswap v3 LP NFTs).

The circuit framework provides composability across protocols, for instance a private Uniswap v3 liquidity position represented by a shielded LP NFT.



![Example arithmetic circuit: inputs a, b and c pass through an addition gate and two multiplication gates to produce the output (a+b) x b x c]({{site.url_complet}}/assets/article/blockchain/defi/railgun/railgun-circuit.png)

------

### Trusted Setup Ceremony (Groth16)

RAILGUN’s zk-SNARK proofs use the **Groth16** proving system, known for compact proofs and efficient on-chain verification.
Each circuit requires a **trusted setup ceremony** to generate a *Common Reference String (CRS)*, built on the output of the **Perpetual Powers of Tau** ceremony and used for both proof generation and verification.

#### The Perpetual Powers of Tau

RAILGUN participated in the **Perpetual Powers of Tau** ceremony, an open multi-party computation where anyone can contribute entropy.

- Security is ensured as long as one participant destroys their private randomness (“toxic waste”).
- New ceremonies are conducted whenever RAILGUN upgrades or introduces new circuits

## Architecture

### Merkle Trees, UTXOs, and Nullifiers

RAILGUN tracks private token ownership through an internal **Merkle Tree** of **encrypted UTXOs (Unspent Transaction Outputs)**.

When a user spends tokens:

- The protocol validates that each UTXO is unspent using **Nullifiers** (hashes derived from the Spending Key).
- Each transaction updates the Merkle Tree Root, ensuring global consistency.
- Nullifiers prevent double-spends without linking back to specific users or transactions.
- Ownership proofs are provided through zk-SNARKs, ensuring the system can verify valid spends without revealing identities or values.

This model mirrors Bitcoin’s UTXO structure, with the outputs encrypted and their spends proven in zero knowledge.

![Merkle tree of four data leaves: each leaf is hashed, pairs of hashes are hashed again, and the root hashes all leaves]({{site.url_complet}}/assets/article/blockchain/defi/railgun/railgun-merkle-tree.png)

------

### Shielding and Unshielding

- **Shielding** transfers tokens from a public 0x address on the blockchain to a private 0zk address in the pool.
- **Unshielding** reverses the process, sending tokens back to a public address.

Both rely on RAILGUN’s `shield()` and `transact()` smart contract functions, which leverage Poseidon hashing and zk-SNARK validation.
 While shielding and unshielding are visible on-chain, the internal transfers remain fully confidential.

You can find more information about the Poseidon hash function in my article: [Poseidon Hash Function - Overview]({{site.url_complet}}/2025/05/27/poseidon-hash-function-overview/)

------

### Privacy in Action

Within RAILGUN, users can:

- Swap tokens privately (via Railway DEX or other integrations)
- Provide liquidity to DeFi protocols
- Send or receive funds without exposing wallet links
- Privately trade or auction NFTs

Each transaction increases the **“noise”** of the privacy set and so benefits all participants, a concept known as **privacy amplification**.



![RAILGUN asset flow: tokens are shielded from a public 0x address into a private 0zk address, used for private sends, swaps and DeFi, then unshielded to a public address]({{site.url_complet}}/assets/article/blockchain/defi/railgun/railgun-flow.png)

------

## Broadcasters and Gas Abstraction

To further obfuscate user identities, RAILGUN introduces **Broadcasters**: independent nodes that submit transactions on behalf of users.

When a private transaction occurs:

- The sender encrypts it and routes it through a Broadcaster.
- The Broadcaster pays the network gas fee and relays the transaction on-chain.
- To external observers, the transaction appears to originate from the Broadcaster, not the actual user.

Broadcasters communicate with clients via the **Waku** decentralized messaging protocol, ensuring metadata privacy and censorship resistance.

Users can also pay gas in **any token** through RAILGUN’s **meta-transaction system**, which makes DeFi interactions “gasless” for them.

Broadcasters never see transaction contents; they only cover gas costs and forward encrypted data for confirmation on-chain.

------

## Wallets, Keys, and Security

Each RAILGUN wallet consists of:

- A **public 0x address** for standard blockchain operations
- A **private 0zk address** for shielded transactions

### Key Types

1. **Spending Key** – Used to generate zk proofs and authorize private transactions (built on the Baby Jubjub curve).
2. **Viewing Key** – Enables selective read-only access for auditing or compliance purposes (Ed25519 curve).

Viewing keys can be scoped by block range, allowing for transparent yet privacy-preserving reporting (e.g., for taxation).

## Summary

------

### Summary Table: RAILGUN vs Other Confidential Systems

The table compares RAILGUN with three other privacy systems on their base layer, privacy method, supported assets, relayers, gas payment, viewing keys and trusted setup.

| **Feature**                             | **RAILGUN**                                 | **Zcash**                   | **Monero**                     | **Tornado Cash**                                             |
| --------------------------------------- | ------------------------------------------- | --------------------------- | ------------------------------ | ------------------------------------------------------------ |
| **Base Layer**                          | Ethereum (and other EVM chains)             | Zcash blockchain            | Monero blockchain              | Ethereum                                                     |
| **Privacy Method**                      | zk-SNARKs (Groth16)                         | zk-SNARKs (Sapling)         | RingCT + stealth addresses     | zk-SNARKs (Mixer Model)                                      |
| **Architecture**                        | Smart contract-based DeFi layer             | L1 protocol                 | L1 protocol                    | Smart contract mixer                                         |
| **UTXO Model**                          | Private Merkle Tree UTXOs                   | Native UTXO model           | Native UTXO model              | N/A (pool-based deposits)                                    |
| **Private Smart Contract Interactions** | &#x2611; (DeFi composability)               | &#x2612;                    | &#x2612;                       | &#x2612;                                                     |
| **Supported Assets**                    | Any ERC-20, ERC-721, ERC-1155               | Native ZEC only             | Native XMR only                | Supported ERC-20 only                                        |
| **Broadcasters (Relayers)**             | &#x2611;decentralized Broadcaster network   | &#x2612;                    | &#x2612;                       | Interaction directly on the smart contracts or through Centralized front-end/relayers (in some cases) |
| **Gas Payment Options**                 | Any token (meta-transactions)               | N/A                         | N/A                            | ETH only                                                     |
| **Viewing Key System**                  | &#x2611;<br />Scoped and selective          | &#x2611;<br />Viewing keys  | &#x2612;                       | &#x2612;                                                     |
| **NFT Privacy Support**                 | &#x2611;                                    | &#x2612;                    | &#x2612;                       | &#x2612;                                                     |
| **Trusted Setup**                       | &#x2611;<br />Perpetual Powers of Tau       | &#x2611;<br />Powers of Tau | &#x2612;<br />No trusted setup | &#x2611; <br /> Tornado setup                                |
| **Main Use Case**                       | Private DeFi, swaps, LP, transfers          | Private payments            | Private payments               | Simple anonymization of transfers                            |
| **Decentralization Level**              | High – Smart contract & broadcaster network | Protocol-level              | Protocol-level                 | Contract-based (limited governance)                          |

------

## Conclusion

RAILGUN is a privacy protocol that applies zero-knowledge cryptography to decentralized finance (DeFi) workflows. By combining **zk-SNARK** circuits, meta-transaction gas abstraction, and private smart contract composability, it offers a framework for conducting transactions and interactions on-chain with enhanced confidentiality.

While earlier privacy systems such as Zcash and Monero focus primarily on shielding payment data, RAILGUN extends similar principles to token swaps, lending, liquidity provision, NFT management and other **DeFi** activities, and runs directly on-chain on Ethereum, BSC, Polygon and the Arbitrum Layer 2.

The sections above establish the following points:

- **Privacy comes from a shared pool.** Shielded assets form a privacy set in which any transaction could come from any participant, and its strength grows with the number of users, the TVL and the volume; common tokens such as USDC or DAI give more anonymity than niche assets.
- **Every private spend is a Groth16 proof checked on-chain.** The proof shows ownership and the right to spend without revealing identities or values, and Ethereum's pairing precompiles (EIP-196 and EIP-197) let a contract verify it. RAILGUN uses 54 circuits, one per combination of UTXO inputs and outputs.
- **The trusted setup is a dependency.** Each circuit needs a Common Reference String built on the Perpetual Powers of Tau ceremony, which stays secure as long as one participant destroyed their toxic waste; new or upgraded circuits need new ceremonies.
- **State is a Merkle tree of encrypted UTXOs, and nullifiers stop double-spends.** A nullifier derived from the spending key marks a UTXO as spent without linking it back to the user, and each transaction updates the Merkle root.
- **The pool boundary is public.** Shielding from a 0x address and unshielding back to one are visible on-chain; the transfers inside the pool are confidential.
- **Broadcasters hide who submits the transaction.** A Broadcaster relays it and pays the gas, so the transaction appears to come from the Broadcaster; clients reach Broadcasters over Waku and can pay the fee in any token through meta-transactions.
- **Keys separate spending from viewing.** The spending key on Baby Jubjub authorises transactions, and a viewing key on Ed25519 gives read-only access that can be scoped by block range for auditing or tax reporting.

The diagram summarises these points: what an observer sees at the pool boundary, what happens inside the pool, and the verifier, setup and Broadcasters a private transaction relies on.

![RAILGUN summary: shield and unshield are visible on-chain, private transfers inside the pool are Groth16 proofs with nullifiers checked by an on-chain verifier that relies on a trusted setup and Broadcasters]({{site.url_complet}}/assets/article/blockchain/defi/railgun/railgun-overview-conclusion.png)

![Mindmap of the RAILGUN privacy system covering zk-SNARKs, the privacy set, the UTXO Merkle tree, the smart contract layer, the trusted setup, the 54 circuits, wallets and keys, Broadcasters and use cases]({{site.url_complet}}/assets/article/blockchain/defi/railgun/railgun-mindmap.png)

## Annex

### Key Terms

The table defines the cryptographic and protocol terms the article uses, in the order the body introduces them.

| Term | Definition |
|------|------------|
| **zk-SNARK** | A succinct, non-interactive zero-knowledge proof that RAILGUN uses to prove ownership of tokens and the right to spend them without revealing identifying details. |
| **Groth16** | The zk-SNARK proving system used by RAILGUN, known for compact proofs and efficient on-chain verification, which needs a trusted setup per circuit. |
| **Trusted setup ceremony** | The procedure that generates the Common Reference String used to create and verify proofs; it stays secure as long as one participant destroys their randomness. |
| **Perpetual Powers of Tau** | The open multi-party ceremony in which RAILGUN took part, where anyone can contribute entropy. |
| **Toxic waste** | The private randomness of a setup participant, which must be destroyed for the ceremony to be secure. |
| **Circuit** | One of RAILGUN's 54 zk-SNARK circuits, each fixed by its number of UTXO inputs and outputs, such as 1 → 2 or 7 → 2. |
| **UTXO** | Unspent Transaction Output: a discrete piece of value; RAILGUN keeps encrypted UTXOs as leaves of an internal Merkle tree. |
| **Merkle tree root** | The single hash that summarises all of RAILGUN's UTXOs and is updated by every transaction. |
| **Nullifier** | A hash derived from the spending key that marks a UTXO as spent, preventing double-spends without linking back to the user. |
| **Privacy set** | The pool of shielded assets in which any transaction could have come from any participant; it grows with users, TVL and volume. |
| **Privacy amplification** | The effect by which each new transaction adds noise to the privacy set and so improves the privacy of all participants. |
| **Shielding / unshielding** | Moving tokens from a public 0x address into a private 0zk address in the pool, and back; both steps are visible on-chain. |
| **0zk address** | The private address of a RAILGUN wallet, used for shielded transactions alongside its public 0x address. |
| **Broadcaster** | An independent node that submits a private transaction and pays its gas, so the transaction appears to come from the Broadcaster. |
| **Waku** | The decentralized messaging protocol over which clients and Broadcasters communicate. |
| **Spending key** | The key on the Baby Jubjub curve that generates proofs and authorizes private transactions. |
| **Viewing key** | A read-only key on the Ed25519 curve that can be scoped by block range for auditing, compliance or tax reporting. |

## Frequently Asked Questions

**Q: What makes RAILGUN's privacy set stronger or weaker?**

The privacy set is the pool of shielded assets in which any transaction could come from any participant. It gets stronger with more unique users and shielded transactions, a higher TVL and more trading volume. A common token such as USDC or DAI also gives more anonymity than a niche asset, because more transactions use it.

**Q: How does RAILGUN prevent a double-spend without revealing which UTXO was spent?**

Each spend publishes a nullifier, a hash derived from the spending key, which marks the UTXO as spent. The zk-SNARK proves that the spender owns a valid unspent UTXO in the Merkle tree without saying which one, so the contract can reject a repeated nullifier while the nullifier does not link back to the user or the transaction.

**Q: Why does RAILGUN need 54 circuits instead of one?**

A Groth16 circuit has a fixed shape, and RAILGUN parameterises each circuit by its number of UTXO inputs and outputs. The article's examples each use a different circuit:

- 1 → 2: splitting one note between two recipients.
- 7 → 2: merging seven inputs and sending to two destinations.
- 5 → 1: a multi-token send or swap.

**Q: What does the trusted setup protect, and when is it safe?**

The ceremony generates the Common Reference String used to create and verify proofs. RAILGUN builds it on the Perpetual Powers of Tau, an open multi-party computation, which stays secure as long as at least one participant destroyed their private randomness (the toxic waste). Because each circuit needs its own setup, upgrading or adding circuits requires a new ceremony.

**Q: What can an outside observer of the blockchain see?**

The observer sees the pool boundary and the submitter:

- Shielding from a public 0x address and unshielding to a public address are visible on-chain.
- Transfers inside the pool are confidential: the proofs reveal neither identities nor values.
- A transaction relayed by a Broadcaster appears to come from the Broadcaster, not from the user.

**Q: Why do Broadcasters matter for privacy even though the proof already hides the sender?**

The proof hides who owns the spent UTXO, but the account that submits the transaction and pays its gas is public. If the user submitted it from their own 0x address, that address would appear as the origin. A Broadcaster submits the transaction and pays the gas instead, and the meta-transaction system lets the user pay the fee in any token, so no public account of the user needs to hold ETH for gas.

**Q: What is the difference between a spending key and a viewing key?**

The spending key, on the Baby Jubjub curve, generates the zk proofs and authorises private transactions. The viewing key, on Ed25519, gives read-only access to the wallet's activity and can be scoped by block range, which lets a user show a period of activity to an auditor or a tax authority without giving away the right to spend.

**Q: According to the comparison table, what does RAILGUN offer that Tornado Cash does not?**

RAILGUN supports private smart contract interactions (DeFi composability), any ERC-20, ERC-721 and ERC-1155 token, gas payment in any token, a decentralised Broadcaster network, scoped viewing keys and NFT privacy. Tornado Cash is listed as a smart contract mixer for supported ERC-20 tokens only, paid in ETH, with no viewing key system.

## Gaps

The article was summarised from the RAILGUN documentation with ChatGPT, and the points below are open in that source or were added from general knowledge.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The figures and mechanisms (54 circuits, the circuit shapes, the key curves) were summarised by ChatGPT and not checked against the current documentation or the contract and circuit code. | A summary can drift from the source, and the circuit set changes when RAILGUN upgrades. | [Railgun - Wiki](https://docs.railgun.org/wiki) and the RAILGUN circuit repository (no URL cited in the article). |
| The comparison table with Zcash, Monero and Tornado Cash carries no source for any cell; for example it gives Zcash's method as "zk-SNARKs (Sapling)" only, although Zcash changed proving systems across its upgrades: Sprout launched on BCTV14, the Sapling upgrade moved both Sapling and Sprout to Groth16 on BLS12-381, and Orchard uses Halo 2 with PLONKish arithmetization instead of Groth16 ([ZIP 224, Orchard Shielded Protocol](https://zips.z.cash/zip-0224) (created 2021-02-27, accessed 2026-12-29), sections Motivation and Proving system; [ZIP 2003, Disallow version 4 transactions](https://zips.z.cash/zip-2003) (created 2024-10-31, accessed 2026-12-29), section Motivation). | A reader cannot check the comparison, and some cells may describe an older state of the other systems. | The Zcash protocol specification, the Monero documentation and [Tornado Cash Circuits - Overview]({{site.url_complet}}/2025/11/19/tornado-cash-overview/). |
| The body says Groth16 is "the same proving system that powered Zcash’s early shielded transactions". This does not hold for the earliest ones: Zcash's first shielded protocol, Sprout, used BCTV14, whose counterfeiting bug was fixed by changing the proving system and running a new MPC; Groth16 arrived with the Sapling upgrade, which also moved Sprout onto it ([ZIP 224, Orchard Shielded Protocol](https://zips.z.cash/zip-0224) (created 2021-02-27, accessed 2026-12-29); [ZIP 2003, Disallow version 4 transactions](https://zips.z.cash/zip-2003) (created 2024-10-31, accessed 2026-12-29)). The accurate statement is that Groth16 powered Zcash's Sapling shielded transactions, and Sprout's after Sapling. | The claim dates RAILGUN's proving system against Zcash's history and names the wrong period. | The two ZIPs cited here, and the Zcash protocol specification. |
| The nullifier is described only as a hash "derived from the Spending Key"; its inputs and hash function are not given. | The exact construction decides whether two nullifiers of one user can be linked. | The nullifier section of the [Railgun - Wiki](https://docs.railgun.org/wiki). |
| How a viewing key decrypts notes, and how its block-range scoping is enforced, is not explained. | Selective disclosure for audits rests on that mechanism. | The wallet and key pages of the [Railgun - Wiki](https://docs.railgun.org/wiki). |
| The Broadcaster section says the Broadcaster never sees transaction contents and is paid in any token, but not how its fee is paid or how a client chooses one. The RAILGUN wiki describes the fee as an additional note addressed to the chosen Broadcaster inside the private transaction, whose value and token the Broadcaster checks against its advertised rate times the estimated gas; the Broadcaster therefore sees that fee note, though not the rest of the transaction. | The fee path is where a Broadcaster could link users. | [RAILGUN wiki, Community Broadcasters](https://docs.railgun.org/wiki/learn/privacy-system/community-broadcasters) (undated, accessed 2026-12-29). |
| The article does not say how a private swap or a DeFi interaction reaches a public protocol such as a DEX, while it states that shielding and unshielding are visible. | It is the point where "full privacy" for DeFi meets the public chain. | The DeFi integration pages of the [Railgun - Wiki](https://docs.railgun.org/wiki) and [How Aztec Works — Private Execution, Notes and Nullifiers, and a Comparison with Zama FHE, Zcash, Canton and Railgun]({{site.url_complet}}/2026/09/08/how-aztec-works-private-execution-model/). |
| The list of deployed chains (Ethereum, BSC, Polygon, Arbitrum) is undated and unsourced. | Deployments change, and a reader cannot tell when the list was true. | The deployment page of the [Railgun - Wiki](https://docs.railgun.org/wiki). |
| Audits of the RAILGUN contracts and circuits were not read. | The article describes the design, not whether its implementation was reviewed. | The audit reports linked from the RAILGUN documentation (no URL cited in the article). |
| The prerequisites (EIP-196 and EIP-197, Baby Jubjub over the BN254 scalar field, Poseidon's constraint cost, meta-transactions) were written from general knowledge. | They support the body's claims about on-chain verification and circuit cost, without a cited source. | [EIP-196](https://eips.ethereum.org/EIPS/eip-196), [EIP-197](https://eips.ethereum.org/EIPS/eip-197) and [Poseidon Hash Function - Overview]({{site.url_complet}}/2025/05/27/poseidon-hash-function-overview/). |

## References

- [Railgun - Wiki](https://docs.railgun.org/wiki)
- ChatGPT with the following input: "Here is the documentation of Railgun. Write me a technical article about it. At the end I want a summary tab. provide me also a summary tab with other confidential system such as Zcash, monero or Tornado cash"

### Related articles

- [Partial Notes on Aztec — Deferred Completion and Private DeFi Composability]({{site.url_complet}}/2026/09/09/aztec-partial-notes-private-defi-composability/)
- [Tornado Cash Circuits - Overview]({{site.url_complet}}/2025/11/19/tornado-cash-overview/)
- [Poseidon Hash Function - Overview]({{site.url_complet}}/2025/05/27/poseidon-hash-function-overview/)
- [Aztec: A Privacy-First Layer 2 for Ethereum]({{site.url_complet}}/2025/10/29/aztec-architecture-overview/)
- [How Aztec Works — Private Execution, Notes and Nullifiers, and a Comparison with Zama FHE, Zcash, Canton and Railgun]({{site.url_complet}}/2026/09/08/how-aztec-works-private-execution-model/)
- [Canton Network — Architecture, Privacy Model, and Comparison with Ethereum, Railgun, Zcash, Zama fhEVM, and Besu]({{site.url_complet}}/2026/05/12/canton-network-architecture/)
