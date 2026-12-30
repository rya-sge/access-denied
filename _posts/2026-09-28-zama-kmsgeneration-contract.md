---
layout: post
title: "Reading KMSGeneration.sol — How the Zama Protocol Requests, Certifies and Activates Its FHE Keys On-Chain"
date:   2026-09-28
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: blockchain cryptography security zama
tags: zama fhe fhevm solidity smart-contract threshold-cryptography key-management eip712
description: "How KMSGeneration.sol certifies Zama's FHE keys: two-phase key generation, signature tallies per EIP-712 digest, pinned contexts, CRS, migration and aborts."
image: /assets/article/blockchain/zamafhe/2026-09-28-zama-kmsgeneration-contract-mindmap.png
isMath: true
isMermaid: true
---

The Zama protocol encrypts every value under one global FHE public key, computes on ciphertexts with an evaluation key, and decrypts through thirteen organisations that each hold a share of the private key. Somebody has to decide that a key exists, which one is current, and where its public material can be downloaded. That decision cannot live in a configuration file, because every contract on every supported chain depends on it.

It lives in a 1,000-line Solidity contract, `KMSGeneration.sol`, which the analysed commit places among the host contracts on Ethereum, next to `ProtocolConfig`; the copy on the Gateway chain, where the contract used to run, is now view-only and serves historical queries. It records the outcome of a multi-party cryptographic ceremony that happens entirely off-chain, in a form anyone can check. The contract never touches key material. What it does is decide *when thirteen independent parties have said the same thing*, and publish what they said.

Two earlier articles set the scene: the [architecture article]({{site.url_complet}}/2026/09/18/zama-fhevm-architecture-components-trust-model/) placed the KMS in the protocol, and the [KMS article]({{site.url_complet}}/2026/09/18/zama-kms-threshold-key-management-architecture-and-operation/) opened its repository. This one reads the contract that drives it from the chain.

> Source read at [`zama-ai/fhevm`](https://github.com/zama-ai/fhevm) commit `ac6ff45ebb27c1300cc44669235751c657b3ce14`, `host-contracts/contracts/KMSGeneration.sol`, reporting `KMSGeneration v0.3.0`.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article reads the contract line by line and assumes the following mechanisms.

- **Host chain, Gateway and KMS.** Confidential contracts run on host chains such as Ethereum, off-chain coprocessors compute on their ciphertexts, a Gateway chain coordinates decryption requests, and a KMS of thirteen parties holds the FHE private key as shares. The [architecture article]({{site.url_complet}}/2026/09/18/zama-fhevm-architecture-components-trust-model/) places each component.
- **Distributed key generation (DKG).** Several parties jointly produce a key pair: the public parts are output, and each party keeps one share of the secret key, which no party ever holds whole. The [KMS article]({{site.url_complet}}/2026/09/18/zama-kms-threshold-key-management-architecture-and-operation/) describes the KMS's version of it.
- **EIP-712 typed-data signatures.** [EIP-712](https://eips.ethereum.org/EIPS/eip-712) hashes a typed struct together with a domain separator, and a contract recovers the signer's address from the signature over that hash. A struct that contains another struct must append the inner type's definition to its type string, which is why `KeyDigest` appears after `KeygenVerification` below.
- **Events and off-chain listeners.** A contract's events are logs that off-chain services read from the chain. The KMS nodes learn of a request from an event and answer by sending a transaction, so the contract never calls them.
- **UUPS proxies and namespaced storage.** The contract is the implementation behind a UUPS proxy, whose upgrade function sits in the implementation and is guarded by `_authorizeUpgrade`. Its state lives in a single struct at an [ERC-7201](https://eips.ethereum.org/EIPS/eip-7201) namespaced slot, reached through the `$` variable in every excerpt. The site's [proxy contracts summary]({{site.url_complet}}/2022/10/31/proxy-contract-summary/) covers both.
- **Common reference string (CRS).** Public parameters produced once by a setup and used by both the prover and the verifier of a proof system. In the Zama protocol it underlies the zero-knowledge proof attached to every encrypted input, which the [article on zero-knowledge proofs in the Zama Protocol]({{site.url_complet}}/2026/07/24/zero-knowledge-proofs-zama-protocol/) follows.

## What the contract is for

```solidity
contract KMSGeneration is IKMSGeneration, EIP712Upgradeable, UUPSUpgradeableEmptyProxy, ACLOwnable
```

The contract has only four responsibilities:

1. **Order a ceremony.** `keygen` and `crsgenRequest` emit events that the thirteen KMS nodes are listening for.
2. **Count agreement.** Each node answers with an EIP-712 signature over what it produced. The contract tallies signatures until a threshold is met.
3. **Publish the result.** On agreement it emits the digests of the generated material and the storage URLs where it can be downloaded.
4. **Name the current key.** `getActiveKeyId` and `getActiveCrsId` are what the rest of the protocol reads.

The contract never verifies that the cryptography was performed correctly. It verifies that enough registered parties signed the same statement about it.

Two permissions govern everything. `onlyACLOwner` lets the owner of the `ACL` contract, resolved at call time through `Ownable2StepUpgradeable(aclAdd).owner()`, request, abort and upgrade. Responses come from KMS nodes, authorised not by a role but by membership of a *context*, which is the next idea to introduce.

## Contexts and epochs: who the thirteen are, at the time you asked

The set of KMS nodes is not a constant. It is a **context**, held in `ProtocolConfig`, and it can be rotated. That creates an obvious hazard: a ceremony takes time, so a rotation in the middle of one could split the answers across two committees, or invalidate signatures already given.

The contract solves it by pinning. Every request stores the context and epoch that were current when it was made:

```solidity
(uint256 contextId, uint256 epochId) = PROTOCOL_CONFIG.getCurrentKmsContextAndEpoch();
bytes memory extraData = _encodeRequestExtraDataV2(contextId, epochId);
$.requestExtraData[prepKeygenId] = extraData;
$.requestExtraData[keyId] = extraData;
```

and every response is judged against the *stored* context, never the latest one:

```solidity
function _loadExtraDataAndAuthorizeResponse(uint256 requestId)
    internal view virtual returns (bytes memory extraData, uint256 contextId)
{
    extraData = $.requestExtraData[requestId];
    contextId = _extractContextIdFromExtraData(extraData);
    if (!PROTOCOL_CONFIG.isKmsTxSenderForContext(contextId, msg.sender)) {
        revert NotKmsTxSender(msg.sender);
    }
}
```

The comment on that function states the intent plainly: *"so rotations do not invalidate in-flight responses from the original KMS committee."*

`extraData` is a small versioned blob, and its three layouts are a fossil record of the contract's history:

| Version | Layout | Length | Meaning |
|---|---|---|---|
| v0 | empty, or leading `0x00` | any | fall back to the *current* context — pre-dates pinning |
| v1 | `[0x01][contextId]` | 33 bytes | migrated or imported state |
| v2 | `[0x02][contextId][epochId]` | 65 bytes | every new request |

Anything else reverts with `UnsupportedExtraDataVersion`, and a wrong length with `DeserializingExtraDataFail`. The `extraData` is also hashed into every EIP-712 struct, so a signature given under one context cannot be replayed under another.

## Request IDs carry their own type

There is one `isRequestDone` mapping, one `consensusDigest` mapping and one `consensusTxSenderAddresses` mapping for preprocessing, key generation and CRS generation alike. That is only safe because IDs cannot collide, and they cannot collide because the first byte of an ID is a type tag:

```solidity
uint256 constant PREP_KEYGEN_COUNTER_BASE = uint256(RequestType.PrepKeygen) << REQUEST_TYPE_SHIFT;
uint256 constant KEY_COUNTER_BASE         = uint256(RequestType.Keygen)     << REQUEST_TYPE_SHIFT;
uint256 constant CRS_COUNTER_BASE         = uint256(RequestType.Crsgen)     << REQUEST_TYPE_SHIFT;
```

A preprocessing ID is `[0x03 | 31 counter bytes]`, a key ID `[0x04 | …]`, a CRS ID `[0x05 | …]`, a KMS context `[0x07 | …]`, an epoch `[0x08 | …]`. The counters are initialised to their base at deployment, which is why every bounds check in the contract has the shape `if (id > counter || id <= BASE)`.

The same trick lets one mapping hold both directions of the preprocessing↔keygen pairing:

```solidity
$.keygenIdPairs[prepKeygenId] = keyId;
$.keygenIdPairs[keyId] = prepKeygenId;
```

## Key generation, in two phases

A DKG for FHE parameters is expensive, and it splits into an offline preprocessing stage, which produces correlated randomness independent of the key that will come out, and the key generation proper. The contract mirrors that split, and gates the second phase on the first.

```mermaid
sequenceDiagram
    participant O as ACL owner
    participant C as KMSGeneration
    participant K as 13 KMS nodes
    O->>C: keygen(paramsType, existingKeyId)
    C-->>K: PrepKeygenRequest(prepKeygenId, paramsType, existingKeyId, extraData)
    loop each node, off-chain preprocessing
        K->>C: prepKeygenResponse(prepKeygenId, signature)
        C-->>K: PrepKeygenResponse (monitoring)
    end
    Note over C: threshold reached once
    C-->>K: KeygenRequest(prepKeygenId, keyId, existingKeyId, extraData)
    loop each node, off-chain DKG
        K->>C: keygenResponse(keyId, keyDigests, signature)
        C-->>K: KeygenResponse (monitoring)
    end
    Note over C: threshold reached once
    C-->>K: ActivateKey(keyId, existingKeyId, consensusUrls, keyDigests)
```

**The request.** `keygen(ParamsType paramsType, uint256 existingKeyId)` first refuses to start if the previous one is unfinished:

```solidity
uint256 previousKeyId = $.keyCounter;
if (previousKeyId != KEY_COUNTER_BASE && !$.isRequestDone[previousKeyId]) {
    revert KeygenOngoing(previousKeyId);
}
```

One ceremony at a time, globally. It then allocates both IDs, pairs them, stores the parameter set (only `Default` or `Test`), pins the context, and emits `PrepKeygenRequest`. Note what is *not* emitted: no `KeygenRequest` yet. The second phase is not announced until the first has concluded.

**The preprocessing response.** Each node signs `PrepKeygenVerification(uint256 prepKeygenId, bytes extraData)` and calls `prepKeygenResponse`. The contract recovers the signer, checks it, refuses a second signature from the same signer (`KmsAlreadySignedForPrepKeygen`), records the transaction sender in a tally **keyed by the digest**, and always emits `PrepKeygenResponse` for monitoring. Then:

```solidity
if (!$.isRequestDone[prepKeygenId] && _isKmsConsensusReachedForContext(contextId, consensusTxSenders.length)) {
    $.isRequestDone[prepKeygenId] = true;
    $.consensusDigest[prepKeygenId] = digest;
    uint256 keyId = $.keygenIdPairs[prepKeygenId];
    emit KeygenRequest(prepKeygenId, keyId, $.existingKeyIdByRequestId[keyId], extraData);
}
```

Crossing the threshold is what *starts the second phase*. The comment above it explains the design for late arrivals: *"a 'late' response will not be reverted, just ignored and no event will be emitted"*. A slow but honest node still gets its signature recorded and, as we will see, its storage URL published.

**The key generation response.** Same shape, with a payload. Each node signs `KeygenVerification(uint256 prepKeygenId, uint256 keyId, KeyDigest[] keyDigests, bytes extraData)`, where `KeyDigest` is a nested EIP-712 struct declared explicitly because the standard requires it:

```solidity
string private constant EIP712_KEYGEN_TYPE =
    "KeygenVerification(uint256 prepKeygenId,uint256 keyId,KeyDigest[] keyDigests,bytes extraData)KeyDigest(uint8 keyType,bytes digest)";
```

The digests are what make the ceremony checkable. `KeyType` has four values:

| Value | Name | What it is |
|---|---|---|
| 0 | `Server` | the **evaluation key** — computes on ciphertexts, cannot decrypt |
| 1 | `Public` | the **public key** — what wallets encrypt with |
| 2 | `Reserved` | unused |
| 3 | `CompressedKeySet` | a compressed bundle, added to an existing key by migration |

There is no entry for the private key, and there never could be: it is produced as thirteen shares that never leave their nodes.

`keygenResponse` refuses an empty digest array (`EmptyKeyDigests`) and refuses to run before the preprocessing phase concluded (`KeyManagementRequestPending`). On the crossing call it activates:

```solidity
uint256 storedKeyId = existingKeyId == 0 ? keyId : existingKeyId;
for (uint256 i = 0; i < keyDigests.length; i++) {
    if (existingKeyId == 0 || keyDigests[i].keyType == KeyType.CompressedKeySet) {
        $.keyDigests[storedKeyId].push(keyDigests[i]);
    }
}
if (existingKeyId == 0) {
    $.activeKeyId = keyId;
    $.completedKeyIds.push(keyId);
}
emit ActivateKey(keyId, existingKeyId, consensusUrls, keyDigests);
```

## What "consensus" means here

The contract is not running a consensus protocol. It is counting signatures, and four separate checks make that counting meaningful.

**1. Each request keeps one tally per digest.**

```solidity
address[] storage consensusTxSenders = $.consensusTxSenderAddresses[keyId][digest];
consensusTxSenders.push(msg.sender);
```

Nodes that produced *different* material land in different buckets, and neither bucket is advanced by the other. Agreement means agreement on a value, not mere participation.

**2. One signature per signer.** `kmsHasSignedForResponse[requestId][kmsSigner]` makes a second attempt revert. A node cannot inflate the count.

**3. The signer and the transaction sender must be the same node.** This is the subtlest check in the contract:

```solidity
if (!PROTOCOL_CONFIG.isKmsSignerForContext(contextId, signerAddress)) {
    revert NotKmsSigner(signerAddress);
}
KmsNode memory node = PROTOCOL_CONFIG.getKmsNodeForContext(contextId, txSenderAddress);
if (node.signerAddress != signerAddress) {
    revert KmsSignerDoesNotMatchTxSender(signerAddress, txSenderAddress);
}
```

Each KMS node has two identities: a **signer** key that signs the EIP-712 payload and a **transaction sender** key that pays gas. Requiring them to match, within the pinned context, stops one node from harvesting another's signature from the mempool and submitting it as its own. That matters because the transaction sender is what gets published in the next step.

**4. The threshold is a governance parameter set per context.**

```solidity
uint256 consensusThreshold = PROTOCOL_CONFIG.getKmsGenThresholdForContext(contextId);
return kmsCounter >= consensusThreshold;
```

Set per context by `updateKmsGenThresholdForContext`, under `onlyACLOwner`. It is deliberately separate from the decryption threshold $t = 4$ of the MPC protocol: generating a key and decrypting a value are different operations with different safety requirements, and nothing in this contract ties the two numbers together.

## The storage URLs: why the key material is public

When the threshold is crossed, the contract turns the list of agreeing transaction senders into a list of download locations:

```solidity
function _buildConsensusStorageUrls(uint256 contextId, address[] memory consensusTxSenders)
    internal view virtual returns (string[] memory)
{
    for (uint256 i = 0; i < len; i++) {
        urls[i] = PROTOCOL_CONFIG.getKmsNodeForContext(contextId, consensusTxSenders[i]).storageUrl;
    }
}
```

`ActivateKey(keyId, existingKeyId, consensusUrls, keyDigests)` therefore carries, in one event, *what was generated* (digests, per key type) and *where every agreeing node published it*. `getKeyMaterials(keyId)` returns the same pair on demand.

This is the mechanism behind a claim that is often stated without the on-chain record that makes it checkable: **the public key and the evaluation key are public**. They are not merely available to coprocessors: they are published at URLs announced on-chain, with digests anchored on-chain, redundantly by each node that took part. Anyone can fetch the evaluation key, fetch the ciphertexts from public storage, re-run an operation and compare the result with what the coprocessors committed to. Without this contract publishing digest and location together, that verifiability would not exist.

## CRS generation

`crsgenRequest(uint256 maxBitLength, ParamsType paramsType)` and `crsgenResponse(uint256 crsId, bytes crsDigest, bytes signature)` are the same request-and-response pattern, in a single phase. The common reference string is what the client-side zero-knowledge proof of ciphertext well-formedness is defined against (the `inputProof` that a confidential token's transfer carries), so the protocol needs an agreed CRS for the same reason it needs an agreed key.

`maxBitLength` is stored at request time and hashed into the signed struct:

```solidity
bytes32 digest = _hashCrsgenVerification(crsId, $.crsMaxBitLength[crsId], crsDigest, extraData);
```

so a node cannot answer a request for one size with material for another. On consensus the contract stores the digest, sets `activeCrsId`, appends to `completedCrsIds` and emits `ActivateCrs`.

## Migration: adding compressed material to a key that already exists

The `existingKeyId` parameter of `keygen` switches the whole flow into a different mode. Instead of producing a new key, the ceremony produces a **compressed key set** for a key already in use, and the result is filed against the old ID.

`_checkMigrationRequest` is a list of five conditions:

```solidity
_checkGeneratedKeyId(existingKeyId);                       // it exists, is done, was not aborted
if (existingKeyId != $.activeKeyId) revert NotActiveKey(existingKeyId);
if (paramsType != existingParamsType) revert InvalidMigrationParamsType(...);
// … and no CompressedKeySet digest already recorded for it
// … and any previous migration request for it is finished and did not reach consensus
```

Only the **active** key may be migrated, and only with its own parameter set. The last two conditions make the operation once-only: a key that already has compressed material cannot get a second set, and a previous attempt that succeeded blocks a repeat, while one that was aborted (`consensusDigest == 0`) does not.

The response must carry exactly one non-empty `CompressedKeySet` entry, checked by `_checkCompressedKeySetDigest` before anything else happens. And the recording, as seen above, is deliberately asymmetric: only the `CompressedKeySet` digest is appended, `activeKeyId` is unchanged, and the migration's own ID is never added to `completedKeyIds`. A migration request ID is a bookkeeping artefact rather than a key, which is why `_checkGeneratedKeyId` rejects any ID that has an `existingKeyIdByRequestId` entry.

## Aborting

Because one ceremony blocks the next, a ceremony that never concludes would freeze key generation permanently. `abortKeygen(prepKeygenId)` is the escape hatch, and it marks both phases done at once:

```solidity
uint256 keyId = $.keygenIdPairs[prepKeygenId];
if ($.isRequestDone[keyId]) revert AbortKeygenAlreadyDone(prepKeygenId);
$.isRequestDone[prepKeygenId] = true;
if (keyId != 0) $.isRequestDone[keyId] = true;
```

Note the condition: abort is keyed on the *keygen* phase being unfinished, not the preprocessing one, so a ceremony that completed preprocessing and then stalled can still be abandoned.

An aborted request leaves a distinctive fingerprint: `isRequestDone` is true but `consensusDigest` is zero. The getters read exactly that and revert with `KeyAborted` / `CrsAborted`, so an abandoned ID can never be mistaken for a usable one.

## What the contract trusts, and what it does not verify

The table pairs each property the contract guarantees with the code that enforces it.

| Property | Enforced how |
|---|---|
| Only the protocol owner may start or abandon a ceremony | `onlyACLOwner` on `keygen`, `crsgenRequest`, `abortKeygen`, `abortCrsgen`, `_authorizeUpgrade` |
| Only a registered node of the request's own committee may answer | `isKmsTxSenderForContext` + `isKmsSignerForContext`, both against the pinned `contextId` |
| A node cannot answer twice, or for another node | `kmsHasSignedForResponse`, and signer/tx-sender matching |
| Agreement is on a value, not on participation | tally keyed by EIP-712 digest |
| A committee rotation cannot split or void a running ceremony | context pinned in `extraData` at request time |
| A signature cannot be replayed into another context or another key size | `extraData` and `maxBitLength` are inside the signed struct |
| An abandoned ceremony can never be read as a key | `consensusDigest == 0` → `KeyAborted` |

And the things it takes on faith:

- **That the DKG was performed correctly.** The chain sees digests. It has no way to know whether the material behind them was generated by the protocol, and no proof is submitted. The guarantee is social and cryptographic elsewhere: a threshold of independent organisations signed the same digest, and anyone can download the published material and check it against that digest.
- **That the threshold is set sensibly.** `getKmsGenThresholdForContext` is whatever the ACL owner last wrote. A threshold of 1 would make a single node's word sufficient, and the contract would not object.
- **That the ACL owner is honest about aborts.** Abort requires no agreement from the nodes. An owner can abandon a ceremony that was about to conclude.
- **That the storage URLs are served.** They are strings from a node's registration record. Nothing on-chain checks that the bytes behind a URL match the digest beside it; that check is the reader's to perform, and the digest is published precisely so that it can be.

The contract's job is to be the authoritative, replay-resistant, rotation-safe record of *what the committee said*. Deciding whether the committee is trustworthy is the protocol's job, and it is answered by who the thirteen are.

## Conclusion

`KMSGeneration.sol` is the on-chain record of a ceremony it cannot observe: it decides when enough registered KMS nodes have signed the same statement, and publishes that statement for anyone to check.

- **Role**: the contract orders key and CRS generation by emitting events, counts the nodes' EIP-712 signatures, publishes digests and storage URLs, and names the active key and CRS; it never touches key material.
- **Two phases**: preprocessing must reach consensus before `KeygenRequest` is emitted, and a new `keygen` reverts while the previous one is unfinished, so one key ceremony runs at a time.
- **Consensus is signature counting** made meaningful by four checks: the tally is kept per digest, each signer signs once, the signer must be the same node as the transaction sender within the pinned context, and the threshold is a per-context governance parameter, separate from the decryption threshold $$t = 4$$.
- **Pinning**: each request stores its context and epoch in a versioned `extraData` that is hashed into every signed struct, so a committee rotation cannot split a ceremony and a signature cannot be replayed into another context.
- **Typed request IDs**: the first byte of an ID names its kind, which lets preprocessing, key and CRS requests share one set of mappings without collision.
- **Publication**: `ActivateKey` carries the key digests and the storage URLs of every agreeing node, which is what makes the public key and the evaluation key public and checkable by a third party.
- **Migration and abort**: a migration adds one compressed key set to the active key, once, without changing `activeKeyId`; an abort marks a request done with no consensus digest, so it can never be read as a key.
- **Taken on faith**: the correctness of the DKG, the threshold value the ACL owner sets, the owner's use of aborts, and that the storage URLs serve the bytes their digests describe.

The diagram summarises the path from a key generation request to a published key, the four checks every response passes, and what the contract leaves unverified.

```mermaid
flowchart TD
    A["ACL owner calls keygen, one ceremony at a time"] --> B["PrepKeygenRequest, context and epoch pinned in extraData"]
    B --> C["Nodes sign the preprocessing result"]
    C --> D["Threshold reached: KeygenRequest"]
    D --> E["Nodes sign KeygenVerification with the key digests"]
    E --> F{"Checks on every response"}
    F --> F1["Tally kept per EIP-712 digest"]
    F --> F2["One signature per signer"]
    F --> F3["Signer and tx sender are the same node"]
    F --> F4["Threshold set per context by the ACL owner"]
    F1 --> G["ActivateKey: digests and storage URLs of the agreeing nodes"]
    F2 --> G
    F3 --> G
    F4 --> G
    G --> H["Anyone can fetch the public and evaluation keys and compare the digest"]
    D -.-> Z["abortKeygen: done with no digest, never readable as a key"]
    G -.-> X["Not verified: DKG correctness, threshold value, owner aborts, URLs served"]
```

![Mindmap of KMSGeneration.sol covering its role, the two-phase key generation, the consensus checks, contexts and typed request IDs, publication of digests and URLs, CRS generation, migration and abort, and what it takes on faith]({{site.url_complet}}/assets/article/blockchain/zamafhe/2026-09-28-zama-kmsgeneration-contract-mindmap.png)

## Annex

### Key Terms

The table defines the vocabulary of the contract and of the ceremony it records, from the general terms to the contract's own.

| Term | Definition |
|---|---|
| **Distributed key generation (DKG)** | The off-chain multi-party ceremony in which the KMS nodes produce the FHE key set, each keeping one share of the private key. |
| **Preprocessing keygen** | The first phase of the DKG, producing key-independent correlated randomness. |
| **CRS** | Common reference string, the public parameter the client-side ZK proof of a ciphertext is defined against. |
| **Context** | The set of KMS nodes, with their signer addresses, transaction senders and storage URLs, held in `ProtocolConfig` and identifiable by a type-tagged ID. |
| **Epoch** | A counter recorded beside the context in `extraData` v2. |
| **`extraData`** | The versioned blob stored with each request (v2 holds the context and the epoch) and hashed into every signed struct. |
| **Request ID type tag** | The first byte of a request ID, which names its kind (`0x03` preprocessing, `0x04` key, `0x05` CRS) so that shared mappings cannot collide. |
| **Signer and transaction sender** | The two addresses of a KMS node: one signs the EIP-712 payload, the other sends the transaction and is the address under which the contract looks up the node's record, storage URL included; the contract requires both to belong to the same node. |
| **`KeyDigest`** | A `(keyType, digest)` pair, signed as a nested EIP-712 struct. |
| **Generation threshold** | The number of matching signatures a request needs, set per context by the ACL owner and independent of the decryption threshold. |
| **Active key** | The key ID that `getActiveKeyId` returns, set when a new key generation reaches consensus and left unchanged by a migration. |
| **Compressed key set** | A compressed bundle of key material added to an already-active key by a migration request. |
| **Consensus storage URLs** | The download locations of the agreeing nodes, published with the digests on activation. |

## Frequently Asked Questions

**Q: Why two phases instead of one?**

The preprocessing stage of the DKG produces correlated randomness that does not depend on the key eventually produced, and it dominates the cost. Splitting it lets the chain confirm that the expensive part finished, and that the committee agreed it finished, before announcing the second phase. `KeygenRequest` is emitted by the preprocessing consensus, not by the original caller.

**Q: What happens to a node that answers after the threshold is reached?**

Its signature is validated, deduplicated and recorded, and `KeygenResponse` is emitted for monitoring. Nothing else: `isRequestDone` is already true, so no second activation occurs. Its transaction sender is appended to the same digest-keyed list, which means its storage URL will appear in `getKeyMaterials` even though it missed the activation event. Being slow costs a node its place in the event, not its place in the record.

**Q: Could two different key materials both reach the threshold?**

Not for the same request. Tallies are per digest, but `isRequestDone` is per request and is set by whichever digest crosses first. A second group agreeing on different material afterwards would find the request already closed. For that to be a problem at all, at least the threshold of nodes would have to have produced material inconsistent with the others.

**Q: Is the evaluation key a secret held by the coprocessors?**

No. It is `KeyType.Server`, and its digest and download URLs are published by `ActivateKey` exactly like the public key's. Coprocessors hold it because they are the ones computing; anyone may fetch it. The protocol's public verifiability argument depends on that being true: a third party has to be able to re-run an operation.

**Q: Why does the contract store both a signer address and a transaction sender address for every node?**

They are different keys with different exposure. The signer key authenticates the cryptographic statement; the transaction sender key pays gas and is the one whose registration record carries the node's `storageUrl`. Requiring them to match within the pinned context prevents a node from relaying someone else's signature and having its own URL published as a result.

**Q: What does `ParamsType.Test` do?**

It selects a different FHE parameter set for the ceremony. The contract only stores and echoes it (`getKeyParamsType` reads it back through the preprocessing ID); it is hashed into nothing, so it is a label for the off-chain nodes rather than a security control.

**Q: Can a key be rotated?**

`keygen` with `existingKeyId == 0` produces a new key and sets `activeKeyId` to it. Nothing migrates the ciphertexts encrypted under the old one, and both remain readable through `getKeyMaterials` since `completedKeyIds` keeps the history. Rotation in the sense of *re-encrypting existing state* is not this contract's concern.

## Gaps

The points below are not settled by the source the article reads, or were added from general knowledge, and are worth checking before relying on them.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| The article reads the `host-contracts` copy of the contract (`KMSGeneration v0.3.0`) at one commit and gives no deployed address, chain or version. | The Gateway copy at the same commit is view-only and still answers for older keys, so a reader checking a live key must know which contract and version to query. | `host-contracts/contracts/KMSGeneration.sol` and `gateway-contracts/contracts/KMSGeneration.sol` in [zama-ai/fhevm at `ac6ff45`](https://github.com/zama-ai/fhevm/tree/ac6ff45ebb27c1300cc44669235751c657b3ce14), and the contract addresses Zama publishes (not opened for this article). |
| The production value of the generation threshold returned by `getKmsGenThresholdForContext` is not given. | The article shows that a threshold of 1 would be accepted, so the guarantee depends on the value set in production. | The `ProtocolConfig` state on the host chain and the deployment configuration in the [fhevm repository](https://github.com/zama-ai/fhevm). |
| The epoch is described only as a counter beside the context, without its link to the KMS's MPC epochs and resharing. | A reader cannot tell whether a resharing between a request and its responses changes what the pinned epoch means. | `getCurrentKmsContextAndEpoch` in `ProtocolConfig.sol` of the [fhevm repository](https://github.com/zama-ai/fhevm), and the epoch RPCs (`NewMpcEpoch`) of [zama-ai/kms](https://github.com/zama-ai/kms). |
| The hash function and the serialisation behind a key or CRS digest are not stated. | A third party who downloads the material has to reproduce the digest exactly to check it. | The digest computation in the KMS core of [zama-ai/kms](https://github.com/zama-ai/kms) and the Keychain DA section of the site's [KMS article]({{site.url_complet}}/2026/09/18/zama-kms-threshold-key-management-architecture-and-operation/). |
| The one-at-a-time rule is stated only for key generation. `crsgenRequest` applies it to CRS generation too: it reverts with `CrsgenOngoing` while the previous CRS request is not done, and `abortCrsgen` is the matching escape hatch. | A stalled CRS ceremony blocks every later CRS request until the ACL owner aborts it, as a stalled key ceremony does. | `crsgenRequest` and `abortCrsgen` in `host-contracts/contracts/KMSGeneration.sol` of [zama-ai/fhevm at `ac6ff45`](https://github.com/zama-ai/fhevm/tree/ac6ff45ebb27c1300cc44669235751c657b3ce14) (2026-09-18, accessed 2026-12-29). |
| Two excerpts are shortened: `_buildConsensusStorageUrls` omits the array allocation, and `_checkMigrationRequest` replaces two conditions with comments. | The exact checks matter to anyone auditing the contract rather than reading the article. | `KMSGeneration.sol` at the pinned commit of [zama-ai/fhevm](https://github.com/zama-ai/fhevm/tree/ac6ff45ebb27c1300cc44669235751c657b3ce14). |
| The prerequisites (the host chain, Gateway and KMS roles, DKG, EIP-712 nested types, events, UUPS proxies with ERC-7201 storage, the CRS) were added from general knowledge and the site's other Zama articles. | They frame how the body is read. | [EIP-712](https://eips.ethereum.org/EIPS/eip-712), [ERC-7201](https://eips.ethereum.org/EIPS/eip-7201) and the site's [architecture article]({{site.url_complet}}/2026/09/18/zama-fhevm-architecture-components-trust-model/). |
| The GitHub repositories `zama-ai/fhevm` and `zama-ai/kms` seem no longer accessible: on 2026-12-29 both answered HTTP 404 and no longer appeared among the zama-ai organisation's public repositories. | Every link to them in this article, the analysed commit included, cannot be opened until the repository is restored or moved; the commits cited exist in clones taken before that date. | [github.com/zama-ai](https://github.com/zama-ai) (accessed 2026-12-29) for a renamed or restored repository. |

## References

### Analyzed source

- [zama-ai/fhevm](https://github.com/zama-ai/fhevm), analyzed at commit [`ac6ff45ebb27c1300cc44669235751c657b3ce14`](https://github.com/zama-ai/fhevm/tree/ac6ff45ebb27c1300cc44669235751c657b3ce14) — `host-contracts/contracts/KMSGeneration.sol`, `interfaces/IKMSGeneration.sol`, `shared/Constants.sol`, `shared/ACLOwnable.sol`, `ProtocolConfig.sol`

### Specifications and code

- [zama-ai/kms](https://github.com/zama-ai/kms) — the node implementation that answers these events
- [EIP-712 — Typed structured data hashing and signing](https://eips.ethereum.org/EIPS/eip-712)
- [ERC-7201 — Namespaced Storage Layout](https://eips.ethereum.org/EIPS/eip-7201)

### Related articles

- [Inside the Zama KMS — Threshold Key Management for FHE, From MPC Protocol to Enclave Deployment]({{site.url_complet}}/2026/09/18/zama-kms-threshold-key-management-architecture-and-operation/)
- [Zama FHEVM Architecture — Components, Data Flow and What Has to Be Trusted]({{site.url_complet}}/2026/09/18/zama-fhevm-architecture-components-trust-model/)
- [The Zama FHEVM Whitepaper — What It Specifies, and What the Code Does Differently]({{site.url_complet}}/2026/09/18/zama-fhevm-whitepaper-vs-implementation/)
- [Zero-Knowledge Proofs in the Zama Protocol — What They Prove and Where They Are Verified]({{site.url_complet}}/2026/07/24/zero-knowledge-proofs-zama-protocol/)
- [Programming proxy contracts with OpenZeppelin \| Summary]({{site.url_complet}}/2022/10/31/proxy-contract-summary/)

### Tooling

- [Claude Code](https://claude.com/product/claude-code)
