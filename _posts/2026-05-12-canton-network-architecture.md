---
layout: post
title: Canton Network — Architecture, Privacy Model, and Comparison with Ethereum, Railgun, Zcash, Zama fhEVM, and Besu
date: 2026-05-12
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: blockchain cryptography
tags: canton daml privacy blockchain fhe zcash railgun besu consensus
description: "Canton Network's Daml contracts, synchronizers, two-layer consensus and sub-transaction privacy, compared with Ethereum, Railgun, Zcash, Zama fhEVM and Besu."
image: /assets/article/blockchain/canton/canton-mindmap.png
isMath: false
isMermaid: true
---

Canton Network is a Layer-1 blockchain designed for privacy-preserving, multi-party workflows. Unlike Ethereum, where every transaction is globally visible, Canton enforces selective disclosure at the protocol level: each party sees only the portions of a transaction they are entitled to see. This article explains Canton's architecture, its two-layer consensus mechanism, and its privacy model, then places it in context against Ethereum/EVM, Railgun, Zcash, Zama fhEVM, and Ethereum Besu.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article compares Canton with several other systems and relies on the following mechanisms without explaining them.

- **UTXO and extended UTXO.** In a UTXO ledger, state is a set of outputs that each transaction consumes and replaces, and an output can be spent only once. The extended model attaches data and validation logic to each output; [The Extended UTXO Model, and How It Differs from Bitcoin]({{site.url_complet}}/2026/07/16/eutxo-vs-bitcoin-utxo/) covers it, and Canton's contracts follow the same consume-once pattern.
- **Byzantine fault tolerance (BFT).** A BFT protocol lets a set of nodes agree on one order of messages even when some of them are faulty or malicious, up to a bound, usually fewer than one third of the nodes. Canton's sequencer and Besu's QBFT/IBFT2 both belong to this family.
- **Finality.** A transaction is final when it can no longer be reverted. Under proof of work it is probabilistic, becoming less likely to be reverted as blocks accumulate; under a BFT protocol, or Canton's mediator verdict, it is immediate once the decision is taken.
- **zk-SNARKs, commitments and nullifiers.** A zk-SNARK is a short proof that a computation was done correctly without revealing its inputs. Zcash and Railgun use them with note commitments, which hide a value, and nullifiers, which mark a note as spent without saying which one.
- **Fully homomorphic encryption and threshold decryption.** FHE allows computing on ciphertexts without decrypting them. In a threshold scheme the decryption key is split into shares held by several nodes, so that no single node can decrypt; the Zama fhEVM comparison relies on both.

## The Problem Canton Solves

Most blockchains trade privacy for integrity. For a validator to verify that a transaction is correct (no double-spend, valid authorization), it must see the transaction. This produces a global broadcast model: every participant sees every transaction.

For regulated financial infrastructure this is a fundamental constraint:

- Position visibility enables front-running
- Transaction patterns reveal trading strategies
- Data-sharing regulations prohibit distributing certain data to unauthorized parties

Cryptographic approaches (ZK proofs, FHE) address parts of this problem by hiding values. Canton takes a different path: distributing only the correct subset of data to each party, and ensuring the infrastructure that coordinates ordering never has access to the content it orders.

## Core Concepts

### Parties

A **party** is an on-ledger identity in Canton, analogous to an address on Ethereum but with explicit authorization semantics. The identifier includes a name and a fingerprint (hash of the public key):

```
alice::1220f2fe29866fd6a0009ecc8a64ccdc09f1958bd0f801166baaee469d1251b2eb72
```

Parties interact with contracts through three roles:

| Role | Authorization | Visibility |
|------|--------------|------------|
| **Signatory** | Must authorize contract creation and archival | Always sees the contract and all events on it |
| **Observer** | None (passive) | Sees the contract and consuming choices, but not non-consuming choices (unless also a controller) |
| **Controller** | Can exercise specific choices | Sees the choices they control and their consequences |

**Stakeholders** (signatories + observers) are the parties entitled to see a contract. Validators store contracts only for their hosted parties' stakeholder relationships.

Two kinds of parties exist:

- **Local parties** have their keys held by the validator, which suits automation.
- **External parties** have their keys held externally, which wallet-like user experiences require.

### Validators (Participant Nodes)

A **validator** hosts parties, stores their contracts, and executes Daml logic. Unlike Ethereum full nodes, validators do not store global state. They store only the contracts where their hosted parties are stakeholders.

A validator contains:
- **Participant node**: the Daml execution engine
- **Ledger store**: the Active Contract Set (ACS) for hosted parties
- **Ledger API**: gRPC and JSON endpoints for application integration

Multiple parties can be hosted on one validator. A party can also be hosted on multiple validators simultaneously (multi-hosting), with configurable m-of-n confirmation thresholds.

> The hosting validator sees all data for its hosted parties. Choosing a validator is a trust decision.

### Synchronizers

A **synchronizer** coordinates transaction ordering and consensus without storing or decrypting transaction content. It has two components:

- **Sequencer**: orders and distributes encrypted messages; assigns globally unique timestamps that serve as the source of ledger time; never decrypts message content.
- **Mediator**: collects confirmation verdicts from validators; declares transaction outcomes (commit or abort); never sees decrypted transaction content.

The synchronizer is a coordination layer only. It never stores transaction data and has no access to contract payloads.

Canton supports multiple topology configurations:

- **Single synchronizer**: simple deployments, private use cases.
- **Multiple synchronizers**: participants connect to several synchronizers simultaneously; contracts can be reassigned between them. Used for regulatory separation or multi-consortium architectures.
- **Global Synchronizer**: the public, decentralized synchronizer for Canton Network, operated by Super Validators using BFT consensus.

### Daml Smart Contracts

Smart contracts in Canton are defined in **Daml** (Digital Asset Modeling Language), a purpose-built functional language for multi-party workflows. A template defines the contract's data, parties, and callable choices:

```daml
template Token
  with
    issuer  : Party
    owner   : Party
    amount  : Decimal
  where
    signatory issuer, owner   -- both must authorize creation
    observer  issuer          -- issuer always sees the contract

    choice Transfer : ContractId Token
      with newOwner : Party
      controller owner        -- only owner can call this
      do
        -- consuming by default: archives this contract, creates a new one
        create this with owner = newOwner
```

Key differences from Solidity:

- **Immutable contracts**: there is no in-place state mutation. State changes archive the existing contract and create a new one.
- **Declarative authorization**: the compiler enforces who can do what. Runtime `require(msg.sender == owner)` guards are replaced by compile-time controller declarations.
- **Native multi-party**: `signatory [alice, bob]` requires both parties to authorize contract creation. This is equivalent to a multi-sig, expressed as a language primitive.

## Architecture

### Component Topology

```
Canton Network
├── Global Synchronizer
│   ├── Sequencer  (orders + distributes encrypted messages)
│   └── Mediator   (collects confirmations, issues verdicts)
├── Validator A (hosts Alice)
│   ├── Participant Node (Daml execution engine)
│   └── Ledger Store (Alice's contracts only)
└── Validator B (hosts Bob, Charlie)
    ├── Participant Node
    └── Ledger Store (Bob's + Charlie's contracts only)
```

Alice's validator has no knowledge of Bob's contracts unless Alice is a stakeholder in them. The synchronizer has no knowledge of any contract's content at any time.

### The Ledger Model (eUTXO)

Canton uses an **extended UTXO (eUTXO)** model. The ledger is a collection of active contracts, each created by a transaction and existing until archived by another transaction. Contracts are immutable and carry unique contract IDs.

State transitions always produce new contracts:

```
Transaction 1: Create Contract A
Transaction 2: Archive Contract A  →  Create Contract B
Transaction 3: Archive Contract B  →  Create Contract C + Contract D
```

This immutability enables natural parallelism, since independent contracts process concurrently without contention. It also prevents double spends, because a contract can be archived exactly once.

Choices on contracts are either **consuming**, the default, where the contract is archived on exercise, or **non-consuming**, where the contract remains active. The former is used for state transitions and transfers; the latter for read operations, queries, and notifications.

> **Contract keys** (identifiers for looking up contracts without knowing the contract ID) are planned for Canton 3.5 and are not yet available in production.

### Transaction Flow

The table follows one transaction from the application's command to the commit, with the component that acts at each step.

| Step | Component | Action |
|------|-----------|--------|
| 1. Submit | Application | Sends command to validator via Ledger API |
| 2. Interpret | Submitting Validator | Executes Daml code, creates transaction views |
| 3. Submit | Submitting Validator | Sends encrypted views to synchronizer sequencer |
| 4. Sequence | Sequencer | Orders transaction, assigns timestamp |
| 5. Distribute | Sequencer | Routes each view only to entitled validators |
| 6. Validate | Relevant validators | Each validates their view independently |
| 7. Confirm | Relevant validators | Send approve/reject to mediator |
| 8. Collect | Mediator | Aggregates verdicts, determines outcome |
| 9. Commit | Relevant validators | Apply transaction to local ledger shard |

Each validator validates only the views addressed to it. The synchronizer never sees decrypted content at any step.

## Two-Layer Consensus

Canton separates smart contract validation from transaction ordering into two independent layers.

### Layer 1: Smart Contract Consensus (Proof of Stakeholder)

Only stakeholders (signatories and observers) of the contracts involved in a transaction participate in validation and confirmation. This mechanism is called **Proof of Stakeholder**.

Each confirming participant independently:

1. Decrypts and deserializes its received views
2. Re-executes the Daml logic and verifies that computed consequences match the submitter's claims
3. Verifies authorization (correct signatories, controllers, required signatures)
4. Checks that input contracts are active in its local ACS (local double-spend detection)
5. Sends a cryptographically signed confirmation or rejection to the mediator

The mediator applies a **signatory-based confirmation policy**:

- Each signatory of a contract involved in the transaction must confirm
- For multi-hosted parties: a configurable m-of-n threshold of Confirming Participant Nodes (CPNs) must approve
- The transaction commits only if all signatories' thresholds are met; otherwise it aborts atomically

### Layer 2: Ordering Consensus (BFT Sequencing)

The sequencer establishes a total order for all transactions on a synchronizer:

- Receives encrypted messages from validators
- Assigns globally unique timestamps (the source of ledger time)
- For decentralized synchronizers: uses Byzantine Fault Tolerant (BFT) consensus based on the ISS (Insanely Scalable State-Machine Replication) algorithm
- Tolerates up to 1/3 Byzantine (malicious or faulty) nodes
- Never decrypts or stores transaction content

### Security Properties

The combination of the two layers provides the following guarantees:

- **Confirmation integrity**: a transaction commits only if all required signatories' CPNs confirm; each confirmation is cryptographically signed.
- **Participant isolation**: a malicious participant cannot forge confirmations for parties it does not host.
- **Privacy preservation**: non-stakeholders learn nothing; sequencer and mediator see no content.
- **Authorization enforcement**: confirming participants independently verify Daml authorization rules.
- **Atomicity**: the mediator verdict is all-or-nothing; there is no partial commit state.
- **Double-spend protection**: each CPN checks its local ACS, and the sequencer's total ordering ensures conflicting transactions are serialized.

### Comparison with Other Consensus Approaches

The table compares who orders and who validates transactions in four families of systems, and the privacy each obtains.

| Approach | Ordering | Validation | Privacy |
|----------|----------|------------|---------|
| Traditional Blockchain | All validators | All validators | None |
| L2 Rollups | Sequencer | Fraud/validity proofs | Limited |
| Notary-based (e.g. Corda) | Notary | Transacting parties | Partial |
| **Canton** | Synchronizer (BFT) | Affected stakeholders only | Full sub-transaction |

## Privacy Model

Canton's privacy is a structural property of the protocol, not a layer applied on top of a public chain.

### Sub-Transaction Privacy

When a transaction involves multiple parties, Canton decomposes it into **views**: subsets of the transaction tree, each encrypted for its respective recipients. The synchronizer routes only the views each validator is entitled to receive.

Consider a chain of payments within a single atomic transaction: Alice pays Bob, Bob pays Charlie.

- Alice sees: her payment to Bob; not Bob's payment to Charlie; not Charlie's identity
- Bob sees: both payments, since he is involved in both
- Charlie sees: his receipt from Bob; not Alice's involvement; not the source of funds

The sequencer sees encrypted blobs and routing metadata only. The mediator sees informee lists and confirmation outcomes only.

### Visibility Rules Summary

The table repeats, from the privacy side, what each contract role sees.

| Role | Visibility |
|------|------------|
| Signatory | Always sees the contract and all events on it |
| Observer | Sees the contract and consuming choices exercised on it; does not see non-consuming choices (unless also a controller) |
| Controller | Sees the choices they can exercise and their consequences |

### Privacy Guarantees

- Transaction content is visible only to authorized parties
- Synchronizer operators cannot read transaction data at any point
- No metadata leakage about parties not entitled to see an action
- Validators store only their hosted parties' data; there is no global state replication

### Privacy Design Patterns

The table lists four patterns a Daml model uses to decide who sees a contract.

| Pattern | Description |
|---------|-------------|
| **Bilateral agreement** | Two signatories only; maximum privacy for two-party contracts |
| **Selective disclosure** | Add observers explicitly for compliance, regulatory, or audit visibility |
| **Auditor as observer** | Add a regulated auditor party as observer on relevant contracts |
| **Divulgence** | Parties to a transaction learn about referenced contracts automatically; must be designed for deliberately |

## Comparison with Other Approaches

### Ethereum / EVM (Public Blockchain)

Ethereum is the reference baseline: a fully replicated, globally transparent blockchain. Every validator stores all state and sees every transaction.

| Dimension | Ethereum | Canton |
|-----------|----------|--------|
| Transaction visibility | Public | Visible only to stakeholders |
| State storage | All nodes store all state | Validators store only hosted parties' data |
| Smart contract language | Solidity (imperative, mutable) | Daml (functional, immutable contracts) |
| Authorization | Runtime `require` checks | Compile-time declarative |
| Privacy | None by default | Sub-transaction privacy by default |
| Finality | Probabilistic then near-instant (post-Merge) | Immediate (mediator verdict) |
| Identity | Pseudonymous addresses | Named parties with explicit roles |

Ethereum's transparency is a feature for applications where public auditability is the goal. For regulated or confidential workflows it is a structural limitation. Canton does not natively interoperate with EVM smart contracts.

### Railgun (ZK-Based Privacy Layer on EVM)

Railgun is a privacy layer deployed on EVM chains (Ethereum, Polygon, BNB Chain, Arbitrum). It shields token balances and transfers using **zk-SNARKs**, preventing observers from linking addresses or reading amounts involved in a transaction.

| Dimension | Railgun | Canton |
|-----------|---------|--------|
| Architecture | L2 privacy overlay on EVM | Native L1 |
| Privacy mechanism | zk-SNARKs shielded transfers | Sub-transaction view distribution |
| Smart contract scope | Primarily token transfers and DeFi interactions | Arbitrary multi-party business logic |
| Selective disclosure | No built-in mechanism | Stakeholder model (observer pattern) |
| Regulatory access | No built-in mechanism | Auditor-as-observer pattern |
| Identity model | Pseudonymous, shielded addresses | Named parties with explicit authorization |
| Composability | Limited across shielded pools | Full within a synchronizer |

Railgun addresses the specific problem of hiding token transfer amounts and counterparties on an existing public chain. Canton addresses a broader architectural challenge: private multi-party business logic with selective disclosure per party at the protocol level. The two are not directly comparable in scope.

### Zcash (ZK-Based Privacy Blockchain)

Zcash is a standalone privacy-first blockchain using **zk-SNARKs** (Groth16 proof system with Sapling/Orchard circuits) to shield transaction amounts and addresses. Shielded transactions use note commitments and nullifiers to prevent double-spends without revealing inputs or outputs.

| Dimension | Zcash | Canton |
|-----------|-------|--------|
| Privacy mechanism | zk-SNARKs shielded pool | Structural sub-transaction views |
| Smart contracts | None (payments only) | Full Daml programming model |
| Selective disclosure | View keys (opt-in per address) | Explicit stakeholder model |
| Multi-party logic | Not supported | Native (multiple signatories) |
| Finality | PoW (probabilistic) | Immediate |
| Regulatory access | View keys (per address, not per transaction) | Auditor-as-observer (by contract design) |
| Quantum resistance | Dependent on hash function | Depends on underlying scheme |

Zcash achieves strong payment privacy through zero-knowledge cryptography but does not support general-purpose smart contracts or complex multi-party workflows. The privacy model is binary (transparent or shielded address) rather than per-stakeholder. Canton's model is more expressive: it handles who sees what within a single atomic transaction involving heterogeneous business objects across multiple parties.

### Zama fhEVM (Fully Homomorphic Encryption on EVM)

Zama's fhEVM enables confidential smart contracts on EVM chains using **Fully Homomorphic Encryption (FHE)**. Encrypted state can be computed on directly without decryption, keeping the contract's computation itself private.

The architecture consists of:

- A Solidity library with encrypted types (`euint8` to `euint256`, `ebool`, `eaddress`) and FHE operations
- A **coprocessor**, an off-chain Rust service built on TFHE-rs, that performs FHE computations with an evaluation key rather than the private key
- A **gateway** (Arbitrum rollup) that orchestrates decryption requests and enforces consensus among coprocessors
- A **KMS** (13-node threshold MPC) that holds the FHE private key in threshold shares; no single node ever reconstructs it

FHE operations use **symbolic execution** on-chain: `FHE.add(a, b)` produces a deterministic handle (`keccak256(op, inputs)`) rather than running the actual computation. The coprocessor executes the FHE operation asynchronously off-chain. This keeps gas costs manageable while preserving encrypted state.

| Dimension | Zama fhEVM | Canton |
|-----------|------------|--------|
| Privacy mechanism | FHE (computation on encrypted data) | Structural view distribution + encryption |
| Language | Solidity + FHE library | Daml |
| EVM compatibility | Full | None |
| State visibility | Encrypted handles on-chain; ciphertexts off-chain | Each party sees only their authorized view |
| Smart contract privacy | Computed values never revealed to chain | Business logic private by stakeholder |
| Selective disclosure | ACL per ciphertext handle | Stakeholder model (signatory, observer) |
| Multi-party coordination | Requires explicit ACL grants | Native (multiple signatories and observers) |
| Decryption model | Async callback via threshold KMS | No decryption needed; parties see their views |
| Performance constraint | HCU limits (20 M per transaction), expensive FHE ops | Validation bounded by stakeholder count |
| Quantum resistance | TFHE-rs (post-quantum secure) | Depends on underlying scheme |

fhEVM and Canton address privacy from fundamentally different perspectives. fhEVM keeps computation private by ensuring values are never decrypted during processing: even the validators executing the contract never see the plaintext. Canton keeps data private by selective distribution: the right data is sent only to the right parties, and no party receives what it is not entitled to see.

fhEVM is appropriate when computation must remain private even from the parties directly involved, as in a sealed auction where neither bidder knows the other's bid until resolution. Canton is appropriate when different parties in a multi-party workflow each need to see their own portion of shared state but not others', as in a trade settlement where buyer and seller each see their leg but not the counterparty's internal details.

### Ethereum Besu (Permissioned Private Blockchain)

Hyperledger Besu is an enterprise Ethereum client supporting permissioned networks. Private transactions are handled via **Tessera**, a private transaction manager that stores encrypted payloads off the main chain and distributes them only to designated participants.

| Dimension | Besu (Private) | Canton |
|-----------|---------------|--------|
| Network model | Permissioned consortium | Decentralized (or permissioned private) |
| Privacy mechanism | Private transaction groups via Tessera | Sub-transaction view distribution |
| Smart contract language | Solidity (EVM) | Daml |
| State replication | All consortium nodes replicate consortium state | Validators store only hosted parties' data |
| Consensus | QBFT / IBFT2 (BFT for permissioned) | Two-layer (Proof of Stakeholder + BFT ordering) |
| Privacy model | Predefined privacy groups (bilateral or n-party channels) | Per-stakeholder views on any transaction |
| Composability | Limited across privacy groups | Full within a synchronizer |
| Finality | Immediate (BFT) | Immediate (mediator verdict) |
| Governance | Off-chain consortium agreement | On-chain (Super Validator governance for Global Synchronizer) |
| EVM compatibility | Full | None |

Besu's private transaction model uses **privacy groups**: predefined sets of nodes sharing a private state. This is effective for bilateral or small-group consortiums but does not naturally extend to scenarios where different parties should see different subsets of the same atomic transaction. Canton's view decomposition addresses this directly.

Besu benefits from full EVM compatibility and the existing Solidity toolchain. Canton requires learning Daml and a different architectural model, but provides more expressive per-party privacy for regulated multi-party use cases.

### Summary

The table puts the six systems side by side on the dimensions used in the comparisons above.

| Dimension | Ethereum | Railgun | Zcash | fhEVM | Besu (Private) | Canton |
|-----------|----------|---------|-------|-------|----------------|--------|
| Privacy mechanism | None | ZK shielded pool | ZK shielded payments | FHE on encrypted state | Private transaction groups | Sub-transaction views |
| Smart contracts | Solidity/EVM | Solidity/EVM | None | Solidity + FHE types | Solidity/EVM | Daml |
| Multi-party logic | Manual | Limited | No | Via ACL grants | Manual | Native |
| Selective disclosure | No | No | View keys | ACL per handle | Privacy groups | Stakeholder model |
| State storage | All nodes | All nodes | All nodes | Handles on-chain, ciphertexts off-chain | All consortium nodes | Validators (stakeholder-scoped) |
| Decentralization | High | High (on-chain) | Moderate | Partial (threshold KMS) | Low (consortium) | Moderate (Super Validators) |
| EVM compatibility | Yes | Yes | No | Yes | Yes | No |
| Ideal scope | Public dApps | Private DeFi | Private payments | FHE blind computation | Private consortium | Regulated multi-party workflows |

## The Global Synchronizer

The **Global Synchronizer** is the public synchronizer for Canton Network, operated by **Super Validators** (SVs) running BFT consensus across distributed sequencer and mediator nodes. It is governed by the **Global Synchronizer Foundation** (under the Linux Foundation). Transaction fees are referred to as "traffic" and are paid in **Canton Coin (CC)**, the native utility token.

**Splice**, a Hyperledger Labs project, provides the open-source infrastructure for decentralized Canton synchronizers, including Canton Coin, Validator App, Wallet, Scan (network explorer), and on-chain Governance.

Network environments follow a progression from local development to production:

| Environment | Purpose | Canton Coin |
|-------------|---------|-------------|
| **LocalNet** | Local development | Test (no value) |
| **DevNet** | Integration testing | Test (faucet) |
| **TestNet** | Staging and validation | Test (faucet) |
| **MainNet** | Production | Real value |

## Conclusion

Canton Network reaches sub-transaction privacy through its protocol design, not by hiding values with cryptographic proofs or by restricting the participant set as permissioned blockchains do.

- **Views to entitled parties only.** Transactions are decomposed into views and distributed only to entitled parties, while the infrastructure that coordinates ordering never has access to the content it sequences.
- **Two-layer consensus.** Proof of Stakeholder for correctness, combined with BFT sequencing for ordering, gives immediate finality without global state replication, which is the source of both Canton's privacy model and its scalability characteristics.
- **Properties enforced at the protocol level.** For regulated financial infrastructure, multi-party business workflows and applications where data residency and selective disclosure are requirements, Canton enforces those properties in the protocol rather than leaving them to application-layer conventions.
- **Trade-offs.** Canton has no EVM compatibility, a different programming model (Daml) and a smaller ecosystem than Ethereum.
- **Target use cases.** Canton targets syndicated lending, trade finance, tokenized securities and cross-institution settlement, where the compliance and privacy properties of the architecture justify those trade-offs.

The diagram summarises Canton's two design choices, what each gives, what they cost, and the use cases they target.

```mermaid
flowchart LR
    C1["Views: each party receives only its part of the transaction"] --> G1["Sub-transaction privacy"]
    C1 --> G2["No global state replication"]
    C2["Synchronizer orders encrypted messages only"] --> G1
    C3["Two-layer consensus: Proof of Stakeholder + BFT sequencing"] --> G3["Immediate finality (mediator verdict)"]
    C3 --> G2
    G1 --> U["Regulated multi-party workflows: syndicated lending, trade finance, tokenized securities, settlement"]
    G3 --> U
    C1 -.-> K1["No EVM compatibility"]
    C3 -.-> K2["Daml programming model"]
    K1 -.-> K3["Smaller ecosystem than Ethereum"]
    classDef choice fill:#EEF5FF,stroke:#4A78B5,color:#000
    classDef gain fill:#EAF6F0,stroke:#2E8B67,color:#000
    classDef cost fill:#FDEEEE,stroke:#B54A4A,color:#000
    class C1,C2,C3 choice
    class G1,G2,G3,U gain
    class K1,K2,K3 cost
```

Blue boxes are design choices, green boxes what they give and the use cases they serve, and red boxes, reached by dashed arrows, what they cost.

![Mindmap of Canton Network covering its architecture (validators, synchronizers, Global Synchronizer), ledger model, two-layer consensus, privacy, Daml contracts and comparisons with five other systems]({{site.url_complet}}/assets/article/blockchain/canton/canton-mindmap.png)

## Annex

### Key Terms

The table defines Canton's vocabulary, from the identities and roles of the ledger model to the consensus and network components.

| Term | Definition |
|------|------------|
| **Party** | An on-ledger identity in Canton, identified by a name and a fingerprint of its public key, with explicit authorization semantics. |
| **Signatory** | A party that must authorize the creation and archival of a contract and always sees the contract and all events on it. |
| **Observer** | A passive party that sees a contract and the consuming choices exercised on it, but not its non-consuming choices unless it is also a controller. |
| **Controller** | A party allowed to exercise a given choice; it sees the choices it controls and their consequences. |
| **Stakeholder** | A signatory or observer of a contract, that is, a party entitled to see it. |
| **Validator (participant node)** | The node that hosts parties, stores their contracts and executes Daml logic; it sees all data of the parties it hosts. |
| **Active Contract Set (ACS)** | The set of active contracts a validator stores for its hosted parties, used to detect double spends locally. |
| **Multi-hosting** | Hosting one party on several validators, with an m-of-n threshold of confirming participant nodes. |
| **Synchronizer** | The coordination layer, made of a sequencer and a mediator, that orders transactions and reaches consensus without storing or decrypting content. |
| **Sequencer** | The synchronizer component that orders and routes encrypted messages and assigns the timestamps used as ledger time. |
| **Mediator** | The synchronizer component that collects confirmation verdicts and declares a transaction committed or aborted. |
| **Global Synchronizer** | The public synchronizer of Canton Network, operated by Super Validators with BFT consensus and governed by the Global Synchronizer Foundation. |
| **Daml** | The functional language in which Canton contracts are written as templates with data, parties and choices. |
| **Choice (consuming / non-consuming)** | An action on a contract; a consuming choice archives the contract on exercise, a non-consuming choice leaves it active. |
| **View** | The part of a transaction tree sent, encrypted, to the parties entitled to see it. |
| **Proof of Stakeholder** | The validation layer in which only the stakeholders of the contracts involved validate and confirm a transaction. |
| **Divulgence** | Parties to a transaction learning about the contracts it references, which a design has to account for deliberately. |
| **Canton Coin (CC)** | The native utility token of Canton Network, used to pay the transaction fees called "traffic". |

## Frequently Asked Questions

**Q: What do the sequencer and the mediator see of a transaction?**

The sequencer sees encrypted blobs and routing metadata only, and the mediator sees informee lists and confirmation outcomes only. Neither decrypts the transaction content, and the synchronizer stores no transaction data.

**Q: How does Canton prevent double spends without a global state?**

Each confirming participant checks that the input contracts are still active in its local Active Contract Set, and the sequencer's total order serializes conflicting transactions. Because a contract can be archived exactly once, a second transaction consuming the same contract fails.

**Q: What is the difference between a consuming and a non-consuming choice, and who sees each?**

A consuming choice, the default, archives the contract on exercise and is used for state transitions and transfers. A non-consuming choice leaves the contract active and is used for reads, queries and notifications. Observers see consuming choices but not non-consuming ones, unless they are also controllers.

**Q: Why is choosing a validator a trust decision?**

The hosting validator sees all data of the parties it hosts. A party can be hosted on several validators, and the mediator then requires a configurable m-of-n threshold of them to confirm.

**Q: In a single transaction where Alice pays Bob and Bob pays Charlie, who sees what?**

- **Alice** sees her payment to Bob, but not Bob's payment to Charlie or Charlie's identity.
- **Bob** sees both payments, since he is involved in both.
- **Charlie** sees his receipt from Bob, but not Alice's involvement or the source of funds.

**Q: When is Zama fhEVM a better fit than Canton, and the reverse?**

fhEVM fits when computation must stay private even from the parties directly involved, as in a sealed auction where neither bidder knows the other's bid until resolution. Canton fits when each party of a multi-party workflow must see its own portion of shared state but not the others', as in a trade settlement where buyer and seller each see their leg.

**Q: How does Canton's privacy model differ from Besu's privacy groups?**

Besu shares a private state among predefined groups of nodes, which suits bilateral or small-group consortiums. It does not extend naturally to cases where different parties should see different subsets of the same atomic transaction, which is what Canton's view decomposition provides.

## Gaps

The points below are stated in the article without a cited source, are time-sensitive, or are in tension with other parts of the text.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| The BFT sequencer is said to be based on ISS and to tolerate "up to 1/3" Byzantine nodes. Canton's own documentation states the bound as strictly fewer than one third (`3f + 1 ≤ N`), so "up to 1/3" overstates it, and it describes the BFT Orderer as inspired by ISS and Narwhal rather than an implementation of ISS. The article does not say whether the Global Synchronizer runs the BFT Orderer in production. | The safety claim of the ordering layer depends on the protocol and its exact bound. | The BFT Trust Model in [Canton: Ordering and consensus](https://docs.canton.network/overview/reference/ordering-consensus) and the BFT Orderer architecture page of the [Canton Network Documentation](https://docs.canton.network/) (undated pages, accessed 2026-12-29). |
| "No metadata leakage about parties not entitled to see an action" and "Full sub-transaction" privacy sit next to the statement that the sequencer sees routing metadata and the mediator sees informee lists. | A reader may take the privacy claim as covering metadata. | Check what the sequencer and mediator learn in the [Canton Protocol Specification](https://docs.canton.network/overview/reference/canton-protocol-specification). |
| Contract keys are described as "planned for Canton 3.5"; the post records no date for this statement. | A roadmap item may have shipped or moved since. | Check the current release notes in the [Canton Network Documentation](https://docs.canton.network/). |
| The Zama fhEVM figures (13-node threshold KMS, gateway as an Arbitrum rollup, 20 M HCU per transaction) are not tied to a page or version. | They are configuration values that change between releases. | Check them in the [Zama fhEVM Documentation](https://docs.zama.ai/fhevm) and the linked Zama articles. |
| The "Quantum resistance" rows (TFHE-rs "post-quantum secure", Canton "depends on underlying scheme") have no source, and the article does not name Canton's signature and encryption schemes. | The comparison is not checkable without the schemes. | Look up the cryptographic schemes in the [Canton Protocol Specification](https://docs.canton.network/overview/reference/canton-protocol-specification). |
| Zcash is described as using Groth16 "with Sapling/Orchard circuits". This is wrong for Orchard: ZIP 224 states that Orchard uses the Halo 2 proving system with PLONKish arithmetization instead of Groth16 and R1CS. Groth16 is the Sapling proof system. | A wrong proof system in the comparison misleads the reader, and Halo 2 needs no trusted setup, which is one of the differences the comparison is about. | [ZIP 224: Orchard Shielded Protocol](https://zips.z.cash/zip-0224) (created 2021-02-27, status Final, accessed 2026-12-29). |
| Railgun is called an "L2 privacy overlay" in the table, while the text calls it a privacy layer deployed on EVM chains. | "L2" suggests a separate chain with its own consensus. | Check the deployment model on [Railgun](https://railgun.org/) and in the linked RAILGUN article. |
| Ethereum's finality is given as "Probabilistic then near-instant (post-Merge)" without a source. Under proof of stake, Casper FFG finalises a checkpoint once a later checkpoint is justified by two thirds of the stake, which takes about two epochs (64 slots of 12 seconds, around 13 minutes) in normal conditions, so "near-instant" is not accurate. | The comparison of finality is one of the table's main rows. | The Finality section of [ethereum.org: Proof-of-stake](https://ethereum.org/en/developers/docs/consensus-mechanisms/pos/) (undated page, accessed 2026-12-29). |

## References

- [Canton Network Documentation](https://docs.canton.network/)
- [Canton Protocol Specification](https://docs.canton.network/overview/reference/canton-protocol-specification)
- [Smart Contract Consensus](https://docs.canton.network/overview/reference/smart-contract-consensus)
- [Two-Layer Consensus](https://docs.canton.network/overview/learn/two-layer-consensus)
- [Global Synchronizer Foundation](https://canton.foundation/)
- [Splice (Hyperledger Labs)](https://github.com/hyperledger-labs/splice)
- [Zama fhEVM Documentation](https://docs.zama.ai/fhevm)
- [Zcash Protocol Specification](https://zips.z.cash/protocol/protocol.pdf)
- [Railgun Protocol](https://railgun.org/)
- [Hyperledger Besu Documentation](https://besu.hyperledger.org/)
- [Claude Code](https://claude.com/product/claude-code)

### Related articles

- [Zero-Knowledge Proofs in the Zama Protocol — What They Prove and Where They Are Verified]({{site.url_complet}}/2026/07/24/zero-knowledge-proofs-zama-protocol/)
- [RAILGUN: Privacy Infrastructure for DeFi]({{site.url_complet}}/2025/10/28/railgun-overview/)
- [How Aztec Works — Private Execution, Notes and Nullifiers, and a Comparison with Zama FHE, Zcash, Canton and Railgun]({{site.url_complet}}/2026/09/08/how-aztec-works-private-execution-model/)
- [The Extended UTXO Model, and How It Differs from Bitcoin]({{site.url_complet}}/2026/07/16/eutxo-vs-bitcoin-utxo/)
- [Zama FHEVM Architecture — Components, Data Flow and What Has to Be Trusted]({{site.url_complet}}/2026/09/18/zama-fhevm-architecture-components-trust-model/)
- [ISO 20022 for Securities Settlement — The sese Message Set]({{site.url_complet}}/2026/07/17/iso20022-securities-settlement-sese/)
