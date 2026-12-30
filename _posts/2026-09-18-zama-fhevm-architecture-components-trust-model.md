---
layout: post
title: "Zama FHEVM Architecture — Components, Data Flow and What Has to Be Trusted"
date:   2026-09-18
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: blockchain cryptography security zama
tags: zama fhe fhevm mpc privacy security confidential-smart-contract
description: "How the Zama Confidential Blockchain Protocol splits work between host contracts, coprocessors, a Gateway rollup and a threshold KMS, and which ones you trust."
image: /assets/article/blockchain/zamafhe/2026-09-18-zama-fhevm-architecture-mindmap.png
isMath: false
---

[Zama](https://www.zama.ai/) builds the Confidential Blockchain Protocol, a way to run smart contracts on encrypted data on an ordinary EVM chain. Its core technology, FHEVM, lets a Solidity contract add, compare and select over ciphertexts with Fully Homomorphic Encryption (FHE), while the chain itself never learns the plaintext. The property this article depends on is that the chain does not run the FHE either: the expensive work is done off-chain by a set of operators, and the chain only records what should be computed and who may read the result.

That split raises the questions a security-minded reader asks first. Which component holds which key? When a contract calls `FHE.add`, what exactly happens on-chain, and what happens off-chain? If the computation runs off-chain, how does anyone know it was performed, and performed correctly? And when a value is finally decrypted, who had to be honest for the plaintext to be right and for nobody else to have seen it?

This article answers those questions from the protocol documentation and the `zama-ai/fhevm` repository. It walks through the six components, follows one encrypted value from a user's browser to a decrypted result, and ends with a trust table: for each component, what it can do if it misbehaves, and what stops it. [An earlier article]({{site.url_complet}}/2026/07/24/zero-knowledge-proofs-zama-protocol/) covered the zero-knowledge proof attached to encrypted inputs; this one takes the rest of the system.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The trust analysis below leans on a few mechanisms from cryptography and from Ethereum infrastructure that it names without explaining.

- **Threshold secret sharing and MPC.** A key can be split into shares so that any set of parties above a threshold can use it together while a smaller set learns nothing about it. Multi-party computation (MPC) lets those parties compute with the shared key, here to decrypt, without ever rebuilding it; [an earlier article]({{site.url_complet}}/2024/10/21/mpc-protocol-overview/) covers MPC in general.
- **EIP-712 signatures checked with `ecrecover`.** [EIP-712](https://eips.ethereum.org/EIPS/eip-712) defines how to hash and sign typed structured data, so that a contract can recompute the hash and recover the signer's address with `ecrecover`. The two verifier contracts at the chain boundary check their attestations that way.
- **Transient storage.** [EIP-1153](https://eips.ethereum.org/EIPS/eip-1153) adds storage slots that are cleared at the end of each transaction. The ACL keeps its per-transaction grants there.
- **Rollups.** A rollup executes transactions off the base chain and posts them to it; an optimistic rollup is secured by the possibility for anyone to recompute and challenge a wrong result. The Gateway is an [Arbitrum](https://arbitrum.io/) rollup, which [an earlier article]({{site.url_complet}}/2024/01/31/arbitrum-introduction/) introduces, and the litepaper borrows the optimistic argument for the coprocessors.
- **Trusted execution environments.** An enclave runs code in memory that the host operating system and its administrator cannot read, and can produce an attestation of the software it runs. The KMS nodes run in [AWS Nitro Enclaves]({{site.url_complet}}/2025/07/17/aws-nitro-enclaves-overview/).
- **Upgradeable contracts.** A proxy contract forwards calls to an implementation that its owner can replace. Whoever holds that upgrade right can change the contract's rules, which is why the trust table lists the owner's keys.

## Two ideas that make FHE fit on a blockchain

FHE operations cost milliseconds to seconds each and need dedicated hardware to run at any scale. No L1 or L2 can execute them inside its state transition function without slowing every other transaction down. The protocol avoids the problem with two design decisions stated in the [litepaper](https://docs.zama.org/protocol/zama-protocol-litepaper).

**Symbolic execution.** When a contract calls the FHEVM library, the host chain does not compute anything. It derives a 32-byte pointer to the future result, called a *handle*, checks that the caller was allowed to use the inputs, and emits an event describing the operation. A network of *coprocessors* reads those events and performs the real FHE computation off-chain. Because handles are just pointers, operations chain without waiting for the previous one to finish, and independent operations run in parallel. The only time the protocol has to wait for a ciphertext to exist is when someone asks to decrypt it.

**Threshold decryption.** For contracts to compose, every ciphertext in the system is encrypted under one global public key. The matching private key is therefore the single most sensitive object in the protocol, and it is never held by one party: it is secret-shared across a set of MPC nodes, the *Key Management Service*, which decrypts only on request and only when the on-chain access list allows it.

Everything else in the architecture exists to connect those two ideas: to get a user's encrypted input into the system safely, to make the coprocessors' work checkable, and to move a decryption request from a contract to the KMS and the plaintext back.

## The six components

![The six components of the Zama protocol: host contracts and the FHEVM library on the host chain, coprocessors and KMS off-chain, the Gateway rollup between them, and the relayer at the edge]({{site.url_complet}}/assets/article/blockchain/zamafhe/zama-fhevm-components-concept.png)

### FHEVM Solidity library

The library is what a developer sees. It defines four groups of things:

- **Encrypted types**: `ebool`, `euint8` to `euint256`, `eaddress`, and their `external*` input variants.
- **Operations**: `add`, `sub`, `mul`, comparisons, bitwise operators, `select` for branching without revealing the branch, and `rand*` for encrypted randomness.
- **Input handling**: `FHE.fromExternal`, which turns an attested external input into a usable handle.
- **Access control**: `allow`, `allowTransient`, `allowThis`, `makePubliclyDecryptable` and `isSenderAllowed`.

Every encrypted type is a `bytes32` handle underneath; the library forwards each call to the host contracts.

### Host contracts

The host contracts are deployed once per supported chain and are the only trusted on-chain component. In the repository they are `FHEVMExecutor`, `ACL`, `InputVerifier`, `KMSVerifier`, `HCULimit`, `KMSGeneration` and `ProtocolConfig`. Three of them carry the security logic:

- **`FHEVMExecutor`** implements symbolic execution. For a binary operation it checks that `msg.sender` is allowed on both input handles, checks the types match, derives the result handle, grants the caller transient access to it, and emits the operation event. It also enforces a per-transaction budget of *Homomorphic Complexity Units* through `HCULimit`, so that a transaction cannot queue unbounded off-chain work.
- **`ACL`** is the authority on who may use or decrypt a handle. It stores persistent grants, transient grants (in transient storage, per EIP-1153), and the list of handles marked publicly decryptable. Every grant emits an event, which the coprocessors relay to the Gateway.
- **`InputVerifier`** and **`KMSVerifier`** are the two doors through which off-chain attestations enter the chain. The first accepts a user's encrypted input only with a threshold of coprocessor signatures over it; the second accepts a public decryption result only with a threshold of KMS signatures. Both are EIP-712 verifications against a signer set the protocol configures.

### Coprocessors

A coprocessor is an off-chain service written in Rust on top of TFHE-rs. Each one runs its own host-chain node and has five jobs:

- **Compute.** Listen to the executor's events, fetch the input ciphertexts, evaluate the operation with the *evaluation key*, which computes on ciphertexts but cannot decrypt them, and store the result under the handle the chain already derived.
- **Verify inputs.** Check the zero-knowledge proof on user inputs and sign the resulting handles.
- **Replicate the ACL.** Forward the host chain's `Allowed` events to the Gateway.
- **Commit.** Publish a digest of every ciphertext they produce, so that results can be compared.
- **Prepare decryptions.** Normalise a ciphertext with a "switch-and-squash" step before handing it to the KMS.

Several coprocessors run the same work independently. At genesis the operators are Artifact, Blockscape, Luganodes, P2P and Zama.

### Gateway

The Gateway is a dedicated Arbitrum rollup that runs only the protocol's own contracts; third parties cannot deploy on it. Its contracts are the meeting point of the off-chain operators:

- **`InputVerification`** collects coprocessor signatures on new inputs.
- **`CiphertextCommits`** collects their commitments to computed ciphertexts and records when a majority agree.
- **`Decryption`** receives decryption requests and collects KMS responses.
- **`KMSGeneration`** orchestrates key generation and rotation.
- **`GatewayConfig`** and **`ProtocolPayment`** hold the operator registry, the thresholds and the fee logic.

The Gateway also bridges handles between host chains. It performs no cryptography of its own.

### Key Management Service

The KMS is a network of thirteen MPC nodes run by independent organisations. At genesis they are Conduit, DFNS, Etherscan, Figment, Fireblocks, InfStones, LayerZero, Ledger, Omakase, OpenZeppelin, Stake Capital, Unit 410 and Zama. Together they generate the global FHE key pair so that no node ever holds the private key, they decrypt on request with a threshold protocol, and they generate the common reference string used by the input proofs.

Each node runs inside an AWS Nitro Enclave, and the key lifecycle follows [NIST SP 800-57](https://csrc.nist.gov/pubs/sp/800/57/pt1/r5/final), with rotation done by FHE key switching so that existing ciphertexts stay usable. The KMS is orchestrated by the Gateway and signs every result it returns.

### Relayer

One lightweight service sits at the edge. The *relayer* is an HTTP endpoint that lets a browser or a mobile app register an encrypted input, request a user decryption, or obtain a public decryption result, without sending transactions to the Gateway itself. It is not trusted: a user can run their own relayer or talk to the Gateway directly, and every result it carries is signed by the KMS and verified by whoever receives it.

Earlier versions of the protocol also had an *oracle*, a service that carried public decryption results back to the requesting contract; the protocol documentation still describes it, but it was removed from the library in version 0.9 and the result is now submitted by whoever wants it on-chain.

## Three keys, three locations

The protocol's security rests on keeping three keys apart.

| Key | Where it lives | What it can do |
|---|---|---|
| **Public key** | Published; loaded by the relayer SDK in the user's client | Encrypt a plaintext into a ciphertext usable by any contract on any supported chain |
| **Evaluation key** | On every coprocessor | Compute on ciphertexts (add, compare, select) without decrypting them |
| **Private key** | Nowhere in full; secret-shared across the 13 KMS nodes | Decrypt, but only when a threshold of nodes runs the protocol together |

A coprocessor therefore sees every ciphertext in the system and can compute on all of them, but cannot read any. A KMS node can take part in a decryption but cannot decrypt alone, and never sees a ciphertext it was not asked to decrypt. The user's device is the only place where a plaintext and its ciphertext coexist, at encryption time and, for user decryption, at the end.

## The life of an encrypted value

![Sequence of one encrypted value through the protocol: client-side encryption and proof, coprocessor attestation, on-chain input verification, symbolic execution, off-chain computation and commitment, ACL grant, and public or user decryption through the Gateway and KMS]({{site.url_complet}}/assets/article/blockchain/zamafhe/zama-fhevm-encrypt-compute-decrypt-sequence.png)

### Step 1: encryption and proof on the user's device

The client library encrypts the plaintext under the public key and produces a zero-knowledge proof of knowledge (ZKPoK) that the ciphertext is well-formed and that the user knows what is inside. Several values for one transaction are packed into a single ciphertext list with one proof. The proof is bound to the target contract address and to the user's address, which is why it cannot be replayed by someone else or against another contract.

### Step 2: attestation by the coprocessors

The ciphertext and proof go to the Gateway (usually through the relayer). Each coprocessor verifies the proof, unpacks the ciphertexts, stores them, derives their handles, and signs the list of handles together with the user address, the contract address and the chain identifier. `InputVerification` on the Gateway collects the signatures. What comes back to the client as the `inputProof` is not the zero-knowledge proof: it is the list of handles plus the coprocessor signatures, a compact attestation that the chain can check with `ecrecover`.

### Step 3: input verification on the host chain

The contract calls `FHE.fromExternal(handle, inputProof)`, which reaches `InputVerifier.verifyInput`. The contract checks that the chain identifier encoded in the handle matches `block.chainid`, that the handle version is current, that the handle passed is one of the handles listed in the proof, and that at least `threshold` distinct registered coprocessors signed the EIP-712 structure `(handles, userAddress, contractAddress, chainId)`. On success the proof is cached for the rest of the transaction and the contract receives a usable `euint64`.

### Step 4: symbolic execution

Now the contract computes. Each `FHE.add(a, b)` becomes a call to `FHEVMExecutor.fheAdd`. The executor checks that the calling contract is allowed on `a` and `b`, then derives the result handle as

```text
prehandle = keccak256(DOMAIN_SEPARATOR, op, lhs, rhs, scalarFlag, ACL, chainid,
                      blockhash(block.number - 1), block.timestamp)
handle    = prehandle[0:21] || 0xff || chainid (8 bytes) || type (1 byte) || version (1 byte)
```

The inclusion of the previous block hash and the timestamp makes the handle unique per block, so the same operation on the same inputs in two blocks produces two handles. The executor grants the caller transient access to the new handle, charges HCU, and emits the event. The contract then typically stores the handle and calls `FHE.allow` to give the holder persistent access, which the ACL records and announces.

### Step 5: computation and commitment off-chain

Every coprocessor sees the event, evaluates the operation, and stores the resulting ciphertext under the handle. Because TFHE operations are deterministic on given input ciphertexts, honest coprocessors produce bit-identical results. When the ACL emits an `Allowed` event for a handle, each coprocessor submits a digest of the corresponding ciphertext to `CiphertextCommits` on the Gateway; the contract counts confirmations per digest and marks the material as *added* once the count reaches the coprocessor majority threshold set in `GatewayConfig`. A coprocessor that computed something different is simply outvoted, and its divergent digest is on the record.

### Step 6: decryption

Two paths exist. Both start with the Gateway refusing any request for a handle whose ciphertext material has not reached consensus, and both end with a result signed by the KMS.

- **Public decryption** is used when a value should become readable by everyone. The contract marks the handle publicly decryptable with `FHE.makePubliclyDecryptable`, and that is the end of its involvement. Any off-chain party then asks the relayer for the plaintext, receives it with the KMS signatures, and submits both back to a function of the contract, which checks them with `FHE.checkSignatures`. Earlier versions of the protocol had an on-chain oracle carry the result back; it was removed in library version 0.9, and no component is now obliged to complete the round trip.
- **User decryption** is used when only one person should see the value. The user generates an ephemeral key pair, signs its public key with their wallet (EIP-712), and submits the handle, the contract address and the signature. The KMS checks the ACL entry for that user and that contract, decrypts, and re-encrypts the plaintext under the user's ephemeral key. The user decrypts locally; the plaintext never touches a chain, a relayer or the Gateway.

**A user decryption is not a transaction.** The phrase "submits the handle, the contract address and the signature" reads like an on-chain call and is not one. The holder makes a free `view` call to read the handle, signs an EIP-712 object in their wallet, and sends the request to the relayer over HTTP. No gas is paid, nothing is written on any chain, and a refusal costs nothing and leaves no trace, so a holder with an empty wallet can still read its balance and reads cannot be observed or rate-limited on-chain. The on-chain part happened earlier and on its own: the read permission the contract wrote when the balance changed, which a holder always receives for its own balance.

The two paths are therefore mirror images. A user decryption needs a permission and no transaction; a public decryption needs a transaction first, to mark the handle, and afterwards no permission at all.

## Access control is the hinge

The ACL is what turns "anyone can compute on any ciphertext" into a usable confidentiality model. Three kinds of entry exist.

| Grant | Function | Lifetime | Typical use |
|---|---|---|---|
| Persistent | `FHE.allow(handle, account)`, `FHE.allowThis(handle)` | Forever | A token gives a holder the right to read their new balance |
| Transient | `FHE.allowTransient(handle, account)` | Current transaction | The executor grants the caller its own result; a contract passes a handle to another contract in the same call |
| Public decryption | `FHE.makePubliclyDecryptable(handle)` | Forever | A sealed-bid auction reveals the winning bid |

Three properties follow from the implementation:

- **Checked at use as well as at read.** A contract cannot run `FHE.add` on a handle it was not allowed on, so it cannot compute on another contract's private state by guessing the handle.
- **Never revoked.** A party that once had access to a handle keeps it. Since every operation produces a new handle, confidentiality after a revocation is achieved by not granting the next handle.
- **Replicated.** Coprocessors relay every `Allowed` event to the Gateway, and the KMS consults that replica before decrypting.

The host chain's ACL is authoritative, but the enforcement at decryption time happens off-chain, in the KMS, against the copy.

## What has to be trusted

![Trust boundaries of the Zama protocol: on-chain host contracts as the authoritative but upgradeable base, coprocessors under an honest-majority and staking assumption, the Gateway trusted only for liveness, the KMS under a two-thirds threshold inside Nitro Enclaves, and an untrusted relayer]({{site.url_complet}}/assets/article/blockchain/zamafhe/zama-fhevm-trust-model-concept.png)

The protocol is not trustless; it is trust-distributed, with a different assumption for each component. The table states, for each one, what a misbehaving instance could achieve and what the protocol does about it.

| Component | Assumption | If it misbehaves | What limits the damage |
|---|---|---|---|
| **Host contracts** | Correct code; the owner's upgrade and configuration keys are honest | A malicious upgrade could change the ACL, the signer sets or the thresholds | On-chain, auditable, upgrades are visible; the audits by Trail of Bits and Zenith cover them |
| **Coprocessors** | More than half of them are honest | A minority can only produce a divergent digest that loses the vote; a colluding majority could attest a wrong ciphertext and nobody would detect it from the chain | Redundant execution with commitment consensus on the Gateway; anyone can recompute an operation and compare; operators stake ZAMA and can be slashed through governance; operators are public, named organisations |
| **Gateway** | None for confidentiality or correctness; availability only | Can delay or drop input attestations and decryption requests | Cannot read, forge or alter a value: every input is signed by coprocessors and every plaintext by the KMS; the rollup is replaceable |
| **KMS** | At most one third of the 13 nodes are malicious | Below the threshold, nothing; above it, the private key could be reconstructed and every ciphertext in the system read | Threshold MPC with a 2/3 rule and robust output delivery; each node's share lives inside a Nitro Enclave the operator cannot open; enclave attestation of the software version; custodial backup shares held by separate parties |
| **Relayer** | None | Can delay a request or refuse to serve it | Results are signed by the KMS and verified by the recipient; anyone can run a replacement, or bypass it entirely |
| **User's device** | The client library and the environment are honest | A compromised client sees the user's own plaintexts | Nothing in the protocol protects against it; it is outside the trust boundary |
| **The FHE scheme** | TFHE with 128-bit security and a failure probability of 2^-128 per operation | A cryptanalytic break would read every ciphertext | The scheme is lattice-based and considered post-quantum; the proof system on inputs is not, which is the one non-post-quantum piece |

Two consequences follow from this table.

**Correctness of a computation is attested, not proven.** There is no cryptographic proof that a coprocessor evaluated `FHE.add` correctly. What exists instead is three weaker mechanisms:

- **Redundancy**: several operators compute the same thing.
- **Agreement**: the Gateway accepts a ciphertext only once a majority commit to the same digest.
- **Accountability**: a divergent commitment is a public, signed record that can be slashed.

The litepaper compares this to optimistic-rollup security: anyone can recompute and challenge. The chain, for its part, fixes exactly *what* must be computed, since the handle derivation binds the operation, the inputs and the block, so the argument is only about the ciphertext content, never about which operation was requested. The stated long-term direction is ZK-FHE, where a proof of correct evaluation would replace the majority assumption.

**Confidentiality rests on the KMS, and the KMS rests on two things.** The threshold protocol guarantees that fewer than one third of nodes learn nothing, by mathematics. Above that, the second line of defence is hardware: each share sits in a Nitro Enclave, so extracting it requires the operator and the cloud provider to cooperate. The litepaper states that this makes verifiability of the MPC depend on hardware assumptions, and names ZK-MPC as the planned replacement. Until then, the confidentiality claim is "more than one third of thirteen named organisations colluding, or a break of the enclave model".

## How a user can tell the computation happened

The question comes up as soon as one understands symbolic execution: the transaction succeeded, the handle is stored, but did anyone compute the ciphertext? The protocol offers no on-chain flag for it, and the host chain never waits. Three observations answer it in practice.

- **The on-chain state is final regardless.** The handle, the events and the ACL are written when the transaction is mined. A contract's logic does not depend on the coprocessors' progress; only the readability of the result does.
- **Decryption is the observable.** The Gateway will not process a decryption request for a handle whose ciphertext material has not reached commitment consensus, and the KMS only signs a plaintext it has decrypted. A signed decryption result is therefore evidence that a majority of coprocessors computed and agreed on the ciphertext. If they have not, the request stays pending; it never returns an invented value.
- **Anyone can recompute.** Ciphertexts are stored in public storage and the evaluation key is public. A third party can fetch the inputs, evaluate the operation and compare the digest with the one the coprocessors committed. This is the mechanism a slashing proposal would rely on.

So the answer for an application is: treat an undecryptable handle as "not yet computed", and treat a KMS-signed plaintext as "computed and majority-attested". Nothing stronger is available today.

## Conclusion

The Zama protocol keeps FHE off the host chain and replaces it with two on-chain primitives, a handle and an access list, plus a set of off-chain operators whose outputs are signed and checked at the chain boundary.

- **Symbolic execution** puts the description of the computation on-chain, bound to the operation, the inputs and the block, and leaves the evaluation to coprocessors.
- **Three keys in three places** separate encryption (public, client-side), computation (evaluation key, coprocessors) and decryption (private key, secret-shared in the KMS).
- **Two verifiers guard the chain boundary**: `InputVerifier` admits an input only with a threshold of coprocessor signatures, `KMSVerifier` admits a plaintext only with a threshold of KMS signatures.
- **The ACL is checked at use and at read**, is never revoked, and is replicated to the Gateway for the KMS to enforce.
- **Correctness is attested by majority**, not proven: redundant execution, commitment consensus and slashing, with ZK-FHE as the announced replacement.
- **Confidentiality is a threshold of more than one third of 13 nodes plus enclaves**, with ZK-MPC as the announced replacement for the hardware assumption.
- **The Gateway and the relayer are trusted for liveness only.**

The diagram summarises the conclusion: which key or check each component holds, how the two verifiers admit inputs and plaintexts on the host chain, and the two assumptions, correctness and confidentiality, with the replacement announced for each.

![Zama trust summary: coprocessors hold the evaluation key and are trusted by majority, the KMS holds key shares behind a one-third threshold and enclaves, two verifiers admit signed results, the Gateway and relayer affect liveness only]({{site.url_complet}}/assets/article/blockchain/zamafhe/2026-09-18-zama-fhevm-architecture-components-trust-model-conclusion.png)

![Mindmap of the Zama FHEVM architecture covering the two design ideas, the six components, the three keys, the life of a value, access control and the trust model]({{site.url_complet}}/assets/article/blockchain/zamafhe/2026-09-18-zama-fhevm-architecture-mindmap.png)

## Annex

### Key Terms

The terms below are the protocol's own vocabulary as this article uses it, from the on-chain handle to the off-chain operators.

| Term | Definition |
|------|------------|
| **Handle** | A 32-byte on-chain pointer to a ciphertext stored off-chain, derived deterministically by the executor from the operation, its inputs and the block, with the chain id, type and version encoded in its last bytes. |
| **Symbolic execution** | The execution model in which the host chain derives handles and emits operation events instead of computing on ciphertexts. |
| **Coprocessor** | An off-chain operator that verifies input proofs, evaluates FHE operations with the evaluation key, stores ciphertexts and commits to their digests. |
| **Gateway** | A dedicated Arbitrum rollup holding the protocol's coordination contracts for input attestation, ciphertext commitments, decryption requests and operator configuration. |
| **KMS** | The Key Management Service, thirteen MPC nodes that hold shares of the global FHE private key and decrypt only under a threshold protocol. |
| **ACL** | The on-chain Access Control List recording which addresses may use or decrypt a handle, replicated to the Gateway and consulted by the KMS. |
| **ZKPoK** | The zero-knowledge proof of knowledge attached to an encrypted input, proving it is well-formed and bound to a user and a contract. |
| **inputProof** | The calldata attestation produced after the coprocessors verified an input: the list of handles plus their EIP-712 signatures, verified on-chain by `InputVerifier`. |
| **Ciphertext commitment** | A digest of a computed ciphertext submitted by each coprocessor to the Gateway; a handle becomes decryptable once a majority commit to the same digest. |
| **HCU** | Homomorphic Complexity Unit, the per-transaction budget the executor charges for symbolic operations to bound the off-chain work a transaction can queue. |

### Invariants

Each row states a property the protocol keeps, the contract or mechanism that keeps it, and the change that would break it.

| Invariant | Enforced by | Breaks if |
|-----------|-------------|-----------|
| A contract can only compute on handles it has been allowed on. | `FHEVMExecutor` checks `ACL.isAllowed(handle, msg.sender)` on every input before deriving a result. | The ACL contract is upgraded to a permissive version, or its owner grants access out of band. |
| An encrypted input is accepted only if a threshold of registered coprocessors signed it for this user, this contract and this chain. | `InputVerifier.verifyInput` recovers EIP-712 signatures and counts distinct registered signers against the threshold. | The signer set or the threshold is reconfigured by the contract owner, or the coprocessors' signing keys are compromised. |
| A plaintext reaches a contract only with a threshold of KMS signatures over it. | `KMSVerifier.verifyDecryptionEIP712KMSSignatures`, called by the contract's callback. | The KMS signer set is reconfigured, or more than the threshold of KMS nodes collude. |
| A handle is decryptable only after a majority of coprocessors committed to the same ciphertext digest. | `Decryption` on the Gateway checks `CiphertextCommits.isCiphertextMaterialAdded` before accepting a request. | The coprocessor majority threshold is lowered, or a majority of coprocessors collude on a wrong digest. |
| The private key is never reconstructed in one place. | Threshold key generation and threshold decryption in the KMS; shares confined to Nitro Enclaves. | More than one third of the nodes collude, or the enclave isolation fails. |
| A handle from one chain is not usable on another. | The chain id is encoded in the handle and checked by `InputVerifier`; bridging goes through the Gateway with new handles. | The chain id check is removed or a bridged handle is attested without the ACL check on the source chain. |

### Integration Notes

The behaviours below are the ones a contract developer is likely not to expect, each with what to do about it.

| Behaviour | What an integrator should do |
|-----------|------------------------------|
| A successful transaction does not mean the ciphertext exists yet; the coprocessors compute asynchronously. | Never assume a fresh handle is decryptable in the same block; poll the decryption readiness or design for asynchronous reveals. |
| Every FHE operation returns a new handle, and access granted on the old one does not carry over. | Re-grant access after each state update, as OpenZeppelin's ERC-7984 does in `_update`; observers must be re-allowed on every new balance handle. |
| ACL grants cannot be revoked, and public decryption is irreversible for that handle. | Treat `FHE.allow` and `makePubliclyDecryptable` as permanent disclosures; revoke by not granting the next handle. |
| A comparison result is itself encrypted, so a contract cannot `require` on it. | Use `FHE.select` to branch without revealing the condition; accept that an "insufficient balance" becomes a transfer of zero rather than a revert. |
| The `inputProof` is bound to `(user, contract, chain)` and cached per transaction. | Generate the input with the exact contract address and sender that will submit it; one proof cannot serve two contracts. |
| Symbolic operations consume HCU, with a global and a sequential-depth limit per transaction. | Keep dependency chains short and prefer scalar operands where possible; a transaction over the limit reverts on-chain before any off-chain work. |
| The KMS checks the ACL replica, not the host chain, at decryption time. | Expect a short delay between an `allow` on the host chain and the ability to decrypt, while the coprocessors relay the event to the Gateway. |

## Frequently Asked Questions

**Q: What does the host chain execute when a contract calls `FHE.add`?**

Nothing homomorphic. `FHEVMExecutor.fheAdd` checks that the caller is allowed on both input handles, checks their types agree, derives the result handle by hashing the operation, the inputs, the ACL address, the chain id, the previous block hash and the timestamp, grants the caller transient access to that handle, charges HCU, and emits an event. The addition itself is performed later by every coprocessor that reads the event.

**Q: If the coprocessors do the arithmetic, why does the Solidity library have `add` and `sub` at all?**

Because the contract decides *which* arithmetic is performed, on which values and under which permissions; it just does not perform it.

A confidential token calls `FHE.add` the way a program emits an instruction: the call goes to `Impl.add`, which calls `FHEVMExecutor.fheAdd`, which checks the ACL and the types, derives the result handle, charges HCU and emits the event. The returned `euint64` is `bytes32`: a name for a value that does not exist yet. Every coprocessor reading the event then computes the ciphertext and stores it under that name.

This is what makes the token contract readable as ordinary Solidity. `_update` in OpenZeppelin's `ERC7984` subtracts from one balance and adds to another exactly as an ERC-20 would, and the fact that every one of those operations is a deferred instruction rather than a computation changes nothing in the code, only the moment at which the result exists.

That is also why a contract can never branch on an encrypted value: at the moment the `if` would run, nothing has been computed.

**Q: Why does the `inputProof` in calldata contain signatures rather than the zero-knowledge proof?**

Because verifying the proof on-chain would be far too expensive. The proof is verified off-chain by each coprocessor; what the chain receives is their EIP-712 signatures over the resulting handles, the user address, the contract address and the chain id. `InputVerifier` recovers the signers and requires a threshold of distinct registered coprocessors. The zero-knowledge proof protects the coprocessors from malformed ciphertexts; the signatures protect the chain from unverified ones.

**Q: Which component would have to be compromised to read every balance in a confidential token?**

The KMS, and specifically more than one third of its thirteen nodes, since the threshold protocol reconstructs nothing below that. The other components do not hold what is needed:

- A compromised **coprocessor** holds every ciphertext but only the evaluation key, so it can compute but not read.
- A compromised **Gateway** can delay requests but sees no plaintext.
- A compromised **relayer** handles only signed or re-encrypted data.

The other way in is the FHE scheme itself, which is a cryptanalytic question rather than an operational one.

**Q: If the coprocessors never computed a value, what does the user observe?**

The transaction that produced the handle succeeds normally, because the chain never waits. When the user asks to decrypt the handle, the Gateway checks whether a majority of coprocessors committed to the ciphertext material; if not, the request is not processed and stays pending. The user therefore sees a handle they cannot decrypt, never a wrong plaintext. A signed decryption result is the evidence that the computation was performed and agreed on.

**Q: How do the three grant types differ, and why can none of them be revoked?**

A persistent grant lasts forever, a transient grant lasts for the current transaction and lives in transient storage, and a public-decryption grant makes the handle readable by anyone through the KMS.

None is revocable because the grant is an event that has already been replicated to the Gateway and acted on. The protocol's answer to revocation is that every operation creates a new handle, and a party that should no longer read is simply not granted the next one. A confidential token therefore re-grants the holder and its observers on every `_update`.

**Q: Combine the trust table with the decryption flow: which parties must be honest for a user decryption to be both correct and private?**

Two sets of parties, one per property:

- **Correctness**: a majority of coprocessors, so that the ciphertext being decrypted is the right one, and a threshold of KMS nodes, so that the signed plaintext is the true decryption.
- **Privacy**: at most one third of KMS nodes malicious, so that no one reconstructs the key, plus the user's own device, which decrypts the re-encrypted result.

The Gateway and the relayer can be entirely malicious and only delay the request. The host contracts must be the audited code, since a malicious ACL could have granted the handle to someone else.

**Q: What does "publicly verifiable" mean for a coprocessor, given that there is no proof of correct FHE evaluation?**

It means that the inputs, the operation and the outputs are all available: ciphertexts sit in public storage, the operation is described in an on-chain event, the evaluation key is public, and each coprocessor's commitment to its result is recorded on the Gateway. Anyone can re-run the operation and compare digests.

Verifiability here is the ability to detect and prove misbehaviour after the fact, which is what slashing needs, not a proof that accompanies each result. The protocol names ZK-FHE as the way to turn the former into the latter.

## Gaps

The article combines the protocol documentation with one revision of the repository, and the points below are where the two disagree, where a claim has no cited source, or where a source was named but not read.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| The article describes coprocessors relaying `Allowed` events to a Gateway copy of the ACL that the KMS consults: the "Replicate the ACL" job of the coprocessors, the `ACL` bullet of the host contracts, the "Replicated" property and the sentence after it, the Key Terms row for ACL, the FAQ on grant types, the integration note on replica delay and the Conclusion bullet on the ACL. The repository's own protocol page on the Gateway still says so. The code had already dropped that design at the analysed commit: commit `803f10487` ("simple acl", 2026-03-11), an ancestor of `c2d1a20`, removed the `MultichainACL` Gateway contract and the coprocessors' ACL-propagation operations, and at `c2d1a20` the Gateway's `Decryption` contract carries the comment "ACL checks are performed by the KMS" while the KMS connector's worker calls `isAllowed`, `isAllowedForDecryption` and the delegation getter of each host chain's `ACL` over RPC. Coprocessors still read `Allowed` events, but only to prepare and commit the ciphertext. | At decryption time the KMS enforces the host chain's own ACL, so there is no replica and no relay delay; the delay the integration note describes is replaced by the need for each KMS node to see the host-chain block that holds the grant. | [Commit `803f10487`](https://github.com/zama-ai/fhevm/commit/803f1048727eabf6d8b3df618203e3c7dda77890) of zama-ai/fhevm (2026-03-11, accessed 2026-12-29; unreachable on that date, see the last row), `gateway-contracts/contracts/Decryption.sol` and `kms-connector/crates/kms-worker/src/core/event_processor/decryption.rs` at the [analysed commit](https://github.com/zama-ai/fhevm/tree/c2d1a202aa5fea04c34ba62780b1a1e33a307f00), and [The Zama FHEVM Whitepaper — What It Specifies, and What the Code Does Differently]({{site.url_complet}}/2026/09/18/zama-fhevm-whitepaper-vs-implementation/). |
| The Gateway list gives `KMSGeneration` the orchestration of key generation and rotation; at the analysed commit the Gateway copy is a view-only contract kept "after the move of KMSGeneration to Ethereum" ([commit `650816b36`](https://github.com/zama-ai/fhevm/commit/650816b36f497498cbc3ec99f8fdbc6383e31c58), "migrate KMS management to Ethereum contracts", 2026-05-04, accessed 2026-12-29; an ancestor of the analysed commit `c2d1a20` of 2026-05-12), and the live contract is the host-chain `KMSGeneration`, whose events the coprocessors' host-listener reads. | Where key generation is requested and certified decides which chain's owner and signer set control the global FHE key. | `gateway-contracts/contracts/KMSGeneration.sol` and `host-contracts/contracts/KMSGeneration.sol` at the [analysed commit](https://github.com/zama-ai/fhevm/tree/c2d1a202aa5fea04c34ba62780b1a1e33a307f00), and [Reading KMSGeneration.sol — How the Zama Protocol Requests, Certifies and Activates Its FHE Keys On-Chain]({{site.url_complet}}/2026/09/28/zama-kmsgeneration-contract/). |
| The audits by Trail of Bits and Zenith are named in the trust table without a link, a date or a scope. | The table uses them as part of what limits the damage of a malicious upgrade, and their coverage of the host contracts is not shown. | The audit reports published by Zama or by the auditors, matched to the contract versions of the analysed commit. |
| The genesis operator lists (five coprocessor operators, thirteen KMS nodes) carry no source in the text. | Operator sets can change through governance, and the thresholds in the trust table depend on their size. | The [Zama Confidential Blockchain Protocol Litepaper](https://docs.zama.org/protocol/zama-protocol-litepaper) and the operator registry in `GatewayConfig` on the mainnet Gateway. |
| The FHE scheme row (128-bit security, failure probability of 2^-128 per operation, lattice-based and post-quantum, with the input proof as the one non-post-quantum piece) is not tied to a section of a cited source. | It is the only row whose failure would expose every ciphertext at once. | The [TFHE-rs](https://docs.zama.ai/tfhe-rs) parameter documentation, and [Zama and Post-Quantum Cryptography: Everything Is Lattice-Based Except One Pairing]({{site.url_complet}}/2026/10/02/zama-post-quantum/). |
| Staking and slashing of coprocessor operators through governance are stated from the documentation; the analysed revision contains no staking contract. According to the title of commit `4cda0bf22` (2026-09-17), which came after the analysed commit, the staking contracts were moved into `zama-ai/fhevm` from Zama's `protocol-apps` repository. | Accountability is one of the three mechanisms behind the correctness claim, and what triggers a slash is not shown. | `protocol-contracts/staking` (`ProtocolStaking.sol`, `OperatorStaking.sol`), present in the later [zama-ai/fhevm revision `ac6ff45`](https://github.com/zama-ai/fhevm/tree/ac6ff45ebb27c1300cc44669235751c657b3ce14) (2026-09-18, accessed 2026-12-29; unreachable on that date), where `OperatorStaking.sol` states that it supports slashing at the `ProtocolStaking` level. |
| The statement that the Gateway rollup is replaceable has no cited source or procedure. | It is what bounds the Gateway's power to a liveness failure in the trust table. | The [Gateway](https://docs.zama.org/protocol/protocol/overview/gateway) documentation and the litepaper's description of the Gateway. |
| The HCU limits behind the integration note on HCU are not given as numbers here. | A developer sizing a transaction needs the global and depth limits of the target network. | `HCULimit` in the host contracts at the analysed commit, and the [Solidity guides](https://docs.zama.org/protocol/solidity-guides) page on HCU. |
| The prerequisites recall general background not taken from the article's sources: threshold secret sharing, `ecrecover`, transient storage, optimistic rollups, enclave attestation and proxy upgrades. | These points frame the trust analysis and were written from general knowledge. | [EIP-712](https://eips.ethereum.org/EIPS/eip-712), [EIP-1153](https://eips.ethereum.org/EIPS/eip-1153), [AWS Nitro Enclaves](https://aws.amazon.com/ec2/nitro/nitro-enclaves/) and [Overview, security and applications of Multi-Party Computation (MPC)]({{site.url_complet}}/2024/10/21/mpc-protocol-overview/). |
| The GitHub repository `zama-ai/fhevm` seems no longer accessible: on 2026-12-29 it answered HTTP 404 and no longer appeared among the zama-ai organisation's public repositories. | Every link to it in this article, the analysed commit included, cannot be opened until the repository is restored or moved; the commits cited exist in clones taken before that date. | [github.com/zama-ai](https://github.com/zama-ai) (accessed 2026-12-29) for a renamed or restored repository. |

## References

### Analyzed source

- [zama-ai/fhevm](https://github.com/zama-ai/fhevm) — analyzed at commit [`c2d1a202aa5fea04c34ba62780b1a1e33a307f00`](https://github.com/zama-ai/fhevm/tree/c2d1a202aa5fea04c34ba62780b1a1e33a307f00) (12 commits after tag `v0.13.0-0`; host contracts `FHEVMExecutor` at version 0.4.0), 2026-09-18

### Protocol documentation

- [Zama Confidential Blockchain Protocol Litepaper](https://docs.zama.org/protocol/zama-protocol-litepaper)
- [FHE on Blockchain — architecture overview](https://docs.zama.org/protocol/protocol/overview)
- [Host contracts](https://docs.zama.org/protocol/protocol/overview/hostchain)
- [Coprocessor](https://docs.zama.org/protocol/protocol/overview/coprocessor)
- [Gateway](https://docs.zama.org/protocol/protocol/overview/gateway)
- [Key Management Service](https://docs.zama.org/protocol/protocol/overview/kms)
- [Relayer and Oracle](https://docs.zama.org/protocol/protocol/overview/relayer_oracle)
- [Access Control List](https://docs.zama.org/protocol/solidity-guides/smart-contract/acl)
- [Solidity guides (types, operations, inputs, decryption, HCU)](https://docs.zama.org/protocol/solidity-guides)
- [Relayer SDK guides](https://docs.zama.org/protocol/relayer-sdk-guides)

### Standards and libraries

- [EIP-712 — Typed structured data hashing and signing](https://eips.ethereum.org/EIPS/eip-712)
- [EIP-1153 — Transient storage opcodes](https://eips.ethereum.org/EIPS/eip-1153)
- [NIST SP 800-57 Part 1 Rev. 5 — Recommendation for Key Management](https://csrc.nist.gov/pubs/sp/800/57/pt1/r5/final)
- [TFHE-rs](https://docs.zama.ai/tfhe-rs)
- [OpenZeppelin Confidential Contracts (ERC-7984)](https://docs.openzeppelin.com/confidential-contracts/erc7984)
- [AWS Nitro Enclaves](https://aws.amazon.com/ec2/nitro/nitro-enclaves/)

### Related articles

- [Inside the Zama KMS — Threshold Key Management for FHE, From MPC Protocol to Enclave Deployment]({{site.url_complet}}/2026/09/18/zama-kms-threshold-key-management-architecture-and-operation/)
- [The Zama FHEVM Whitepaper — What It Specifies, and What the Code Does Differently]({{site.url_complet}}/2026/09/18/zama-fhevm-whitepaper-vs-implementation/)
- [Running a Zama Coprocessor — Architecture, Services and Operator Setup]({{site.url_complet}}/2026/09/18/zama-coprocessor-architecture-and-operator-setup/)
- [Reading KMSGeneration.sol — How the Zama Protocol Requests, Certifies and Activates Its FHE Keys On-Chain]({{site.url_complet}}/2026/09/28/zama-kmsgeneration-contract/)
- [Zero-Knowledge Proofs in the Zama Protocol — What They Prove and Where They Are Verified]({{site.url_complet}}/2026/07/24/zero-knowledge-proofs-zama-protocol/)
- [Overview, security and applications of Multi-Party Computation (MPC)]({{site.url_complet}}/2024/10/21/mpc-protocol-overview/)
- [AWS Nitro Enclaves: Secure and Isolated Compute for Sensitive Data]({{site.url_complet}}/2025/07/17/aws-nitro-enclaves-overview/)
- [Introduction to Arbitrum, an Optimistic rollup protocol]({{site.url_complet}}/2024/01/31/arbitrum-introduction/)

### Tooling

- [Claude Code](https://claude.com/product/claude-code)
