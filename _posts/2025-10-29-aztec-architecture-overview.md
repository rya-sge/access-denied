---
layout: post
title: "Aztec: A Privacy-First Layer 2 for Ethereum"
date:   2025-10-29
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: blockchain ethereum ZKP aztec
tags: zk aztec circuit
description: Aztec L2 enables private, composable smart contracts on Ethereum using zero-knowledge proofs and hybrid public/private state.
image: /assets/article/blockchain/aztec/aztec-mindmap.png
isMath: false
---

Ethereum’s transparency provides security and auditability but also makes all transactions, balances, and smart contract state publicly visible.

**[Aztec](https://aztec.network/)** offers a **privacy-focused Layer 2 (L2)** solution on Ethereum, supporting hybrid private and public state and execution. Developers can create smart contracts whose operations are verified using **zero-knowledge proofs (ZKPs)**.

In addition to scalability features found in other zk-rollups, Aztec introduces a **dedicated virtual machine (the AVM)** designed to handle privacy-preserving computations natively.

This is the short version. The long one covers the key hierarchy, note delivery and tagging, the kernel circuits and their cost profile, fees, portals, what a transaction still leaks, and a comparison with four other confidential systems: [How Aztec Works — Private Execution, Notes and Nullifiers, and a Comparison with Zama FHE, Zcash, Canton and Railgun]({{site.url_complet}}/2026/09/08/how-aztec-works-private-execution-model/).

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

Aztec combines several building blocks that this overview names without explaining.

- **zk-rollup**: a layer 2 that executes transactions off-chain, batches them, and posts a validity proof that a contract on Ethereum verifies. Aztec is a zk-rollup that adds private execution on top of this model.
- **zk-SNARK**: a short zero-knowledge proof that a computation was done correctly, cheap to verify and revealing nothing about the private inputs; see [Understanding zk-SNARK]({{site.url_complet}}/2025/07/29/zk-snark-overview/). The PXE produces such proofs for private functions, and the rollup circuits aggregate them.
- **UTXO model**: state is a set of discrete outputs that are created once and spent once, rather than account balances updated in place; see [The Extended UTXO Model, and How It Differs from Bitcoin]({{site.url_complet}}/2026/07/16/eutxo-vs-bitcoin-utxo/). Aztec's private notes follow this model.
- **Merkle tree**: a tree of hashes whose root commits to every leaf, so that membership of one leaf can be proven with a short path of hashes. Aztec stores note hashes, nullifiers and public state in such trees and proves membership inside circuits.
- **Commitment**: a value that binds to some data without revealing it, typically a hash of the data and some randomness; see [The Pedersen Commitment - Overview]({{site.url_complet}}/2025/11/22/pedersen-commitment/). A note hash is a commitment to a note, which is why the chain can record a note without learning its content.
- **Account abstraction**: making each account a smart contract with its own authentication logic, as ERC-4337 does on Ethereum without a protocol change; see [ERC-4337: Account Abstraction Using Alt Mempool]({{site.url_complet}}/2025/05/02/erc-4337-overview/). On Aztec it is built into the protocol.

## Aztec Architecture Overview

At a high level, Aztec’s architecture comprises several key layers:

- **[Aztec.js](https://docs.aztec.network/developers/docs/aztec-js)** – SDK for interacting with the network.
- **PXE (Private Execution Environment)** – Executes private functions client-side.
- **AVM (Aztec Virtual Machine)** – Executes public functions network-side.
- **Rollup Sequencer & Prover Network** – Aggregates transactions and produces ZK proofs.
- **Ethereum Bridge Contract** – Verifies rollup proofs on L1 and updates final state commitments.

**Transaction flow:**

1. A user constructs a transaction via `aztec.js`.
2. **Private functions** execute locally in the PXE.
3. PXE generates a **ZK proof** of correctness.
4. **Public functions** execute in the AVM.
5. The rollup sequencer batches transactions.
6. A rollup proof is verified on Ethereum.

This dual-environment model enables **composable transactions**—private and public logic can interact in a single pipeline without breaking confidentiality.

---

## Execution Model: Private and Public

Aztec defines two distinct execution domains:

| Type                  | Environment        | Privacy     | Description                                            |
| --------------------- | ------------------ | ----------- | ------------------------------------------------------ |
| **Private Execution** | Client-side (PXE)  | Encrypted   | Runs user-specific logic privately and outputs a proof |
| **Public Execution**  | Network-side (AVM) | Transparent | Runs verifiable state updates visible to all           |

Private execution **always precedes** public execution. This directional constraint ensures determinism and prevents privacy leaks—private functions can enqueue public calls, but not vice versa.

---

## State Model: Private and Public

Aztec maintains **two complementary state spaces**: Private and Public states

![Public state as a public data tree where a leaf is updated in place, beside private state as a UTXO tree where a spent note is replaced by a new note and a nullifier is published]({{site.url_complet}}/assets/article/blockchain/aztec/aztec-private-public-state.png)

### Private State
- Represented by **UTXOs** called _notes_.
- Stored in an **append-only note hash tree**.
- **Nullifiers** mark notes as spent.
- Encrypted to ensure only recipients can view them.
- Provides unlinkable transactions and selective disclosure.

### Public State
- Stored in a **public Merkle tree**.
- Directly updated by the AVM.
- Visible to all participants.
- Ideal for transparent global data (e.g., token supply, governance).

This **hybrid state model** allows developers to combine private and public logic—for instance, a private lending protocol interacting with a public liquidity pool.

---

## Core Components

### Private Execution Environment (PXE)

The **PXE** is the user’s local runtime that:

- Executes private contract functions.
- Generates ZK proofs for correctness.
- Manages encryption keys and notes.
- Provides scoped APIs for dapps and wallets.
- Synchronizes with the network for note discovery.

It acts as a **confidential sandbox**. Dapps can only access PXE data they’re authorized for, ensuring strong privacy boundaries between contracts and accounts.

### Aztec Virtual Machine (AVM)

The **AVM** executes **public contract functions**.  
It mirrors the EVM in design but extends it for Aztec’s privacy architecture:

- Custom instruction sets for hybrid execution.
- Deterministic call graph resolution.
- Proof-friendly opcode semantics.

PXE and AVM are **logically disconnected**; data passes only via proofs, preserving end-to-end privacy.

### Noir

**[Noir](https://noir-lang.org/)** is Aztec’s domain-specific language for writing zero-knowledge circuits.  
It allows developers to express private logic succinctly and compile it into constraint systems compatible with Aztec’s proving stack.

Noir is **universal**—circuits written in Noir can be verified on Aztec, other zk-rollups, or standalone applications.

### Circuits

Aztec’s privacy guarantees are enforced cryptographically through circuit constraints:

- **Hidden function calls:** Execution logic is never revealed.
- **Encrypted state updates:** Commitments replace cleartext writes.
- **Nullifier checks:** Prevent double-spending without revealing linkage.
- **UTXO anonymity:** Inputs and outputs are unlinkable.

Unlike Ethereum, where validators replay transactions, Aztec validators only verify **succinct proofs**, ensuring confidentiality and scalability simultaneously.

Aztec’s protocol-level security is enforced by a set of circuits:

| Circuit              | Function                                           |
| -------------------- | -------------------------------------------------- |
| **Kernel Circuit**   | Validates individual transactions                  |
| **Rollup Circuit**   | Batches multiple kernel proofs                     |
| **Squisher Circuit** | Compresses rollup proofs for Ethereum verification |

These circuits ensure:

- Hidden execution of private functions.
- Valid note creation and nullification.
- Correct rollup aggregation.
- Efficient L1 verification using Fflonk proofs.

---

## Accounts and Keys

Every Aztec account is a **smart contract**.  
This enforces **account abstraction (AA)** natively—authentication logic, fee models, and nonce schemes are all programmable.

Each account has several protocol key pairs, of which two are in active use:

| Key Type                 | Purpose                              |
| ------------------------ | ------------------------------------ |
| **Nullifier Key**        | Generates nullifiers for spent notes |
| **Incoming Viewing Key** | Decrypts notes received              |

The outgoing viewing, tagging, message-signing and fallback key pairs are also part of the account but are reserved and not currently used. Transaction authorization relies on a separate **signing key**, which the account contract defines and can rotate.

Developers can implement arbitrary signature verification schemes (e.g., Schnorr, BLS, multisig) directly in account contracts, allowing wallets to define unique security and UX models.

---

## Wallet Architecture & Transaction Lifecycle

Aztec wallets extend beyond simple key managers—they function as **proof generators** and **private state managers**.

### Transaction Lifecycle

![Transaction lifecycle in four lanes: the user and the PXE act client-side, the PXE proves the private transfer, the sequencer validates it and runs public functions, and L1 validates the rollup proof]({{site.url_complet}}/assets/article/blockchain/aztec/aztec-transaction-lifecycle.png)

1. The dapp calls a contract function via the wallet.
2. The wallet executes private logic in PXE.
3. ZK proofs are generated locally.
4. The transaction (proof + calldata) is submitted to the network.
5. Sequencer includes it in a rollup.
6. Ethereum verifies the rollup proof.

Wallets also manage:

- **Authwits (Authorization Witnesses):** For delegating permissions to other contracts.
- **Note tracking:** Syncing with on-chain commitments.
- **Fee management:** Private or paymaster-sponsored gas models.

---

## Developer Considerations

- **Composability:** Private ↔ Public contract calls are supported.
- **Data design:** Differentiate between private commitments and public variables.
- **Fee models:** Paymasters can sponsor or abstract fees.
- **Nonces:** Fully programmable at the contract level.
- **Optimization:** Proof generation is compute-heavy—efficient Noir coding is key.

---

## Summary

### Comparison with Other Privacy Systems

The table compares Aztec with four other privacy systems on architecture, privacy scope, composability, account model, proving system and Ethereum integration.

| Feature                  | **Aztec**                             | **Monero**         | **Zcash**           | **Tornado Cash**               | **Railgun**                 |
| ------------------------ | ------------------------------------- | ------------------ | ------------------- | ------------------------------ | --------------------------- |
| **Architecture**         | zk-Rollup (L2)                        | L1 blockchain      | L1 blockchain       | Smart contract mixer           | Smart contract + zk circuit |
| **Privacy Scope**        | Private + public smart contracts      | Full-chain privacy | Transaction privacy | Deposit/withdraw unlinkability | Transaction privacy         |
| **Composability**        | Full (private ↔ public)               | None               | Limited             | None                           | Limited                     |
| **Execution Model**      | PXE (private) + AVM (public)          | Native chain       | Native chain        | EVM-only                       | EVM-based                   |
| **Account Abstraction**  | Native                                | None               | None                | None                           | Partial                     |
| **Proving System**       | Custom circuits (Honk/Fflonk)         | Bulletproofs       | zk-SNARKs           | zk-SNARKs                      | zk-SNARKs                   |
| **Ethereum Integration** | Direct (L2 verified on L1)            | None               | None                | Native                         | Native                      |
| **Programmability**      | Noir smart contracts                  | Minimal            | Limited             | None                           | Moderate                    |
| **Privacy Guarantees**   | ZK composability of state + execution | Strong TX privacy  | TX privacy          | Mixer unlinkability            | TX privacy in EVM           |



---

### Summary Table

The table condenses the article into one line per aspect of the design.

| Category                   | Description                                           |
| -------------------------- | ----------------------------------------------------- |
| **Objective**              | Programmable privacy on Ethereum                      |
| **Execution Environments** | PXE (private) + AVM (public)                          |
| **State Model**            | Hybrid (private UTXOs + public state)                 |
| **Core Circuits**          | Kernel, Rollup, Squisher                              |
| **Language**               | Noir                                                  |
| **Account Model**          | Full account abstraction                              |
| **Wallet Role**            | Proof generation, note management, authwit delegation |
| **Privacy Enforcement**    | ZK circuits for hidden state + execution              |
| **Ethereum Integration**   | Rollup proofs verified on L1                          |
| **Differentiator**         | Composable, programmable privacy for developers       |

---

## Conclusion

Aztec adds private execution and private state to a zk-rollup on Ethereum, and each part of the design above serves that goal.

- **Two execution environments.** Private functions run client-side in the PXE, which proves their correct execution with a zero-knowledge proof; public functions run network-side in the AVM. Private execution always precedes public execution: a private function can enqueue a public call, never the reverse.
- **Two state spaces.** Private state is a set of encrypted notes, UTXOs whose hashes sit in an append-only note hash tree and which are spent by publishing a nullifier. Public state sits in a public Merkle tree that the AVM updates in the open.
- **Circuits instead of replay.** The kernel circuit validates each transaction and the rollup circuits aggregate the transaction proofs, so validators check succinct proofs and never see the private inputs. The body adds a squisher circuit with Fflonk verification on Ethereum; in Aztec's current design, the L1 rollup contract verifies the final epoch proof of the rollup circuits directly with an UltraHonk verifier (see Gaps).
- **Accounts as contracts.** Every account is a smart contract, which makes authentication, fees and nonces programmable. Of the protocol key pairs, the nullifier key and the incoming viewing key are in active use, and the signing key is defined by the account contract, which can rotate it.
- **Wallets that prove.** An Aztec wallet generates proofs, tracks notes against on-chain commitments, delegates permissions with authwits and handles fees, including paymaster sponsorship.
- **Position among privacy systems.** In the comparison with Monero, Zcash, Tornado Cash and Railgun, what sets Aztec apart is composability between private and public smart contracts, with native account abstraction; the price on the developer's side is that proof generation is compute-heavy.

The diagram summarises the five design choices, what each one gives, and what it requires in return.

![Five Aztec design choices in rows: client-side PXE execution, private-before-public ordering, notes in a note hash tree, kernel and rollup circuits, and accounts as contracts, each with what it gives and what it requires]({{site.url_complet}}/assets/article/blockchain/aztec/2025-10-29-aztec-architecture-overview-conclusion.png)

![Mindmap of the Aztec privacy-first Layer 2 covering its architecture, execution model, state model, core components, accounts and keys, wallet architecture, privacy enforcement and developer considerations]({{site.url_complet}}/assets/article/blockchain/aztec/aztec-mindmap.png)

## Annex

### Key Terms

The table defines the terms the article uses, from the general ones (Layer 2, zero-knowledge proof) to Aztec's own components.

| Term | Definition |
|------|------------|
| **Layer 2 (L2)** | A network that runs on top of Ethereum and settles to it, here by posting rollup proofs that an L1 contract verifies. |
| **Zero-knowledge proof (ZKP)** | A proof that a statement is true which reveals nothing beyond its validity; Aztec uses it to verify private execution without seeing its inputs. |
| **PXE (Private Execution Environment)** | The user's local runtime that executes private functions, generates their proofs, and manages keys and notes. |
| **AVM (Aztec Virtual Machine)** | The network-side virtual machine that executes public functions, modelled on the EVM with proof-friendly opcodes. |
| **Private execution** | Contract logic run client-side in the PXE, whose result reaches the network only as a proof; it always precedes public execution. |
| **Public execution** | Contract logic run by the network in the AVM, with state changes visible to everyone; private functions can enqueue public calls, not the reverse. |
| **Note** | A unit of private state in UTXO form, encrypted so that only its recipient can read it. |
| **Note hash tree** | The append-only Merkle tree holding the commitments of all private notes. |
| **Nullifier** | A value published when a note is spent, which prevents double-spending without revealing which note was consumed. |
| **Public state tree** | The Merkle tree holding public contract state, updated directly by the AVM. |
| **Noir** | Aztec's domain-specific language for writing zero-knowledge circuits and private contract logic. |
| **Kernel circuit** | The protocol circuit that validates an individual transaction and its private function calls. |
| **Rollup circuit** | The circuit that batches multiple kernel proofs into one rollup proof. |
| **Nullifier key** | The account key used to derive the nullifiers of the notes it spends. |
| **Incoming viewing key** | The account key used to decrypt the notes it receives. |
| **Authwit (authorization witness)** | A permission an account grants so that another contract can act on its behalf. |
| **Paymaster** | A contract that sponsors or abstracts a transaction's fees for the user. |

## Frequently Asked Questions

**Q: What runs in the PXE, and what runs in the AVM?**

The PXE is the user's local runtime: it executes private contract functions, generates the zero-knowledge proofs of their correct execution, and manages the account's keys and notes. The AVM runs on the network side and executes public contract functions, whose state updates are visible to everyone. The two are logically disconnected, and data passes from one to the other only through proofs.

**Q: Why does private execution always come before public execution?**

A private function can enqueue a call to a public function, but a public function cannot call a private one. The article gives two reasons for this direction: it keeps execution deterministic, and it prevents privacy leaks, since public results computed on the network would otherwise flow back into private logic run on the user's device.

**Q: How does a nullifier stop a note from being spent twice without revealing which note was spent?**

Notes are UTXOs whose hashes are appended to the note hash tree, and a note is never deleted from it.

To spend one, the owner proves inside a circuit that the note exists in the tree, without saying which leaf it is, and publishes the note's nullifier, derived with the account's nullifier key. A second spend of the same note would produce the same nullifier, which the circuits reject, while the nullifier itself does not point back to the note hash.

**Q: What do the protocol circuits do?**

- **Kernel circuit**: validates an individual transaction and its private function calls, on the user's device.
- **Rollup circuits**: aggregate the transaction proofs into one proof that the L1 rollup contract verifies. Aztec's current documentation describes four levels in a binary tree: transaction, block, checkpoint and epoch.
- **Squisher circuit**: the article describes it as compressing rollup proofs into Fflonk proofs for Ethereum. Aztec's current code has no such circuit: the final epoch proof is an UltraHonk proof, checked on L1 by a Solidity verifier (see Gaps).

**Q: Which account keys are in active use, and which key authorises a transaction?**

Each account holds several protocol key pairs, of which two are in active use: the nullifier key, which generates nullifiers for spent notes, and the incoming viewing key, which decrypts received notes. The outgoing viewing, tagging, message-signing and fallback key pairs exist but are reserved. Transactions are authorised by a separate signing key that the account contract defines and can rotate, with any verification scheme the contract implements, such as Schnorr, BLS or a multisig.

**Q: How can a private lending protocol use a public liquidity pool in a single transaction?**

The lending logic runs as private functions in the user's PXE, which keeps the user's notes and positions hidden and produces a proof.

From there it enqueues calls to the pool's public functions, which the AVM executes against public state after the private part. Because private execution always precedes public execution, the transaction can carry private logic into a public contract in one pipeline, which is the composability the comparison table credits to Aztec and not to the mixers or Layer 1 privacy chains.

## Gaps

The points below are left open by the article and its sources.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| The body's three-circuit model (kernel, rollup, squisher) with Fflonk verification on L1 describes an older, planned design. | In Aztec's current design there is no squisher circuit and no Fflonk proof. The private kernel circuits (init, inner, reset, tail, tail-to-public) run on the user's device. The rollup circuits aggregate kernel and AVM proofs in a binary tree with four levels: transaction (TX base private or public, TX merge), block (block root, block merge), checkpoint (checkpoint root, checkpoint merge) and epoch (root rollup). The L1 rollup contract verifies the root rollup's epoch proof with a Solidity UltraHonk verifier, using a Keccak transcript, generated from that circuit's verification key. The circuits overview page of the docs still says that extra circuits would be needed to "squish" a Honk proof into a Standard Plonk or Fflonk proof, which is the likely origin of the body's table. | Aztec Developer Docs, [Rollup Circuits](https://docs.aztec.network/developers/docs/foundational-topics/advanced/circuits/rollup_circuits) and [Private Kernel Circuit](https://docs.aztec.network/developers/docs/foundational-topics/advanced/circuits/private_kernel) (undated, accessed 2026-12-29); aztec-packages at commit `e999dfc` (2026-12-15): the circuit crates in [noir-protocol-circuits](https://github.com/AztecProtocol/aztec-packages/tree/e999dfc7ded7591a8778c03c6b2dd10a165d28b9/noir-projects/fnd/noir-protocol-circuits/crates), the verifier generation in [bootstrap.sh](https://github.com/AztecProtocol/aztec-packages/blob/e999dfc7ded7591a8778c03c6b2dd10a165d28b9/noir-projects/fnd/noir-protocol-circuits/bootstrap.sh) and the deployment of `HonkVerifier` in [DeployRollupLib.sol](https://github.com/AztecProtocol/aztec-packages/blob/e999dfc7ded7591a8778c03c6b2dd10a165d28b9/l1-contracts/script/deploy/DeployRollupLib.sol) (accessed 2026-12-29); and the rollup section of the site's [How Aztec Works]({{site.url_complet}}/2026/09/08/how-aztec-works-private-execution-model/). |
| The comparison table's ratings for Monero, Zcash, Tornado Cash and Railgun (composability, account abstraction, programmability) are not sourced. | Ratings such as "Partial" account abstraction for Railgun or "Limited" composability for Zcash are judgements a reader cannot check. | Each project's own documentation, and [RAILGUN: Privacy Infrastructure for DeFi]({{site.url_complet}}/2025/10/28/railgun-overview/) for Railgun. |
| The AVM's design claims ("mirrors the EVM", custom instruction sets, proof-friendly opcode semantics) have no cited page. | The relation between the AVM and the EVM shapes what a Solidity developer can expect. | The AVM pages of the [Aztec Developer Docs](https://docs.aztec.network/). |
| The statement that Noir circuits can be verified on other zk-rollups or standalone applications is not sourced. | It is a portability claim about a language and its proving backends. | The [Noir Language Docs](https://noir-lang.org/). |
| The two in-section figures (state model, transaction lifecycle) carry no source or credit. | If they come from Aztec's documentation, the article should name the origin and check the licence. | The figures' origin, compared with the [Aztec Developer Docs](https://docs.aztec.network/). |
| The references are not pinned to a documentation version, and Aztec's docs change between releases. | The key list (two keys in active use, four reserved) may change in a later release. | The version selector of [Aztec Docs - Keys](https://docs.aztec.network/developers/docs/foundational-topics/accounts/keys). |
| The prerequisites (zk-rollup, zk-SNARK, UTXO model, Merkle tree, commitment, account abstraction) are recalled from general knowledge. | They frame the body and should match the linked articles and the Aztec documentation. | The articles linked from "What you need to know first". |

## References

- [Aztec Developer Docs](https://docs.aztec.network/)
- [Aztec Docs - Keys](https://docs.aztec.network/developers/docs/foundational-topics/accounts/keys)
- [Noir Language Docs](https://noir-lang.org/)
- [Aztec Protocol GitHub](https://github.com/AztecProtocol)
- [Aztec.js SDK Reference](https://docs.aztec.network/developers/docs/aztec-js)
- Aztec Developer Docs, [Rollup Circuits](https://docs.aztec.network/developers/docs/foundational-topics/advanced/circuits/rollup_circuits), undated, accessed 2026-12-29
- Aztec Developer Docs, [Private Kernel Circuit](https://docs.aztec.network/developers/docs/foundational-topics/advanced/circuits/private_kernel), undated, accessed 2026-12-29
- AztecProtocol, [aztec-packages at commit `e999dfc`](https://github.com/AztecProtocol/aztec-packages/tree/e999dfc7ded7591a8778c03c6b2dd10a165d28b9), 2026-12-15, accessed 2026-12-29

### Related articles

- [Aztec Contract Standards — AIP-20, AIP-721, ARC-1155, ARC-403, AIP-4626 and the Escrow Standard]({{site.url_complet}}/2026/09/11/aztec-contract-standards-overview/)
- [Partial Notes on Aztec — Deferred Completion and Private DeFi Composability]({{site.url_complet}}/2026/09/09/aztec-partial-notes-private-defi-composability/)
- [How Aztec Works — Private Execution, Notes and Nullifiers, and a Comparison with Zama FHE, Zcash, Canton and Railgun]({{site.url_complet}}/2026/09/08/how-aztec-works-private-execution-model/)
- [RAILGUN: Privacy Infrastructure for DeFi]({{site.url_complet}}/2025/10/28/railgun-overview/)
- [Understanding zk-SNARK: A Deep Dive into Zero-Knowledge Proofs]({{site.url_complet}}/2025/07/29/zk-snark-overview/)
- [Reading Public State from a Private Function on Aztec — Why a Pause Flag Comes with a Delay]({{site.url_complet}}/2026/09/14/aztec-delayed-public-mutable-pause-privacy-delay/)
