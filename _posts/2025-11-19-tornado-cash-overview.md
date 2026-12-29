---
layout: post
title: Tornado Cash Circuits - Overview
date:   2025-11-19
last_modified_at: 2026-12-29
locale: en-GB
lang: en
categories: blockchain ZKP solidity
tags: solidity ethereum smart-contract
description: "How Tornado Cash's Circom circuits prove a deposit without revealing it: Pedersen commitments, a MiMC Merkle tree, nullifier hashes and Groth16."
isMath: false
image: /assets/article/cryptographie/zero-knowledge-proof/tornado_cash/tornado_cash_deposit.drawio.png
---

Tornado Cash is one of Ethereum’s pioneering privacy protocols build on zk-SNARK and Circom zero-knowledge circuits

- These circuits are the components that allow users to prove they deposited funds *without ever revealing which deposit is theirs*.

This article summarizes how those circuits work, the underlying cryptographic components, and how Tornado Cash turns them into private deposits and withdrawals on-chain.

> Warning: this article is still in draft state and its content is still mainly taken from the [Tornado cash documentation](https://github.com/tornadocash/docs/blob/en/circuits/core-deposit-circuit.md) with a few edits of my own. Its content should become more personal later.

[TOC]

## What you need to know first

The circuits below rely on a few zero-knowledge and data-structure concepts that the article names without explaining them.

- **zk-SNARK**: a short, non-interactive proof that a statement is true which reveals nothing beyond that fact. Tornado Cash uses one to prove ownership of a deposit without saying which one; see [Understanding zk-SNARK: A Deep Dive into Zero-Knowledge Proofs]({{site.url_complet}}/2025/07/29/zk-snark-overview/).
- **Arithmetic circuit and Circom signals**: a circuit is a set of additions and multiplications over the elements of a large prime field, and every Circom `signal` holds one such element. In the code, `<==` assigns a value and adds a constraint, while `===` only adds a constraint.
- **Trusted setup**: Groth16 needs a one-time setup per circuit that produces the proving key and the verifying key. The random values used during that setup must be destroyed, otherwise whoever keeps them could forge proofs.
- **Commitment scheme**: a value that binds its author to some hidden data without revealing it, and that can be opened later. The first property is called binding, the second hiding. Each Tornado Cash deposit is such a commitment; see [The Pedersen Commitment - Overview]({{site.url_complet}}/2025/11/22/pedersen-commitment/).
- **Merkle tree and Merkle proof**: a tree of hashes whose root summarises all the leaves. A Merkle proof is the list of sibling hashes from one leaf up to the root, and the withdrawal circuit checks such a proof without revealing the leaf; the tree structure is recalled in [Merkle DAGs(IPFS, GIT) - Overview]({{site.url_complet}}/2025/04/09/merkle-dag/).
- **ZK-friendly hash function**: inside a circuit, the cost of a hash is its number of constraints. SHA-256 works on bits and needs many constraints, while MiMC and Pedersen are built from field operations and stay cheap to prove; see [Pedersen Hash Function Overview]({{site.url_complet}}/2024/05/07/pedersen-hash-function/).
- **Relayer**: a third party that submits the withdrawal transaction and pays its gas, in exchange for a fee taken from the withdrawn amount. It lets a fresh recipient address withdraw without first receiving ETH from a linkable address.

------

## What Tornado Cash Circuits Do

Tornado Cash uses a set of **Circom ZK-SNARK circuits** to prove several essential claims about a user’s deposit:

- The deposit is valid and exists in the contract’s Merkle tree
- The depositor has not withdrawn it before
- The prover knows the secret values that created the deposit commitment
- (Optionally) In anonymity mining, the circuit can also prove how long a note remained in the pool

These capabilities let users obscure the link between their deposit and withdrawal without trusting an intermediary.

------

## The ZK Foundations: SNARKs, Groth16, Circom, and snarkjs

Tornado Cash is built on a specific zero-knowledge proving system:

### GROTH16 SNARKs, which offer:

- Very small proofs
- Fast on-chain verification
- A trusted setup (required for efficiency)

To build the circuits, Tornado Cash uses two essential tools:

- **Circom** – a domain-specific language that compiles human-readable circuit logic into R1CS constraints and a witness generator.
- **snarkjs** – a toolkit for trusted setup, proof generation, and verification.

------

## From Circuits to Constraints: R1CS, QAPs, and Witnesses

### R1CS: The mathematical backbone

Circom compiles circuits into an **R1CS (Rank-1 Constraint System)**, a set of polynomial-like equations that the prover must satisfy. Each user input must generate a solution vector that satisfies every constraint.

### QAP: Polynomial transformation

The R1CS is converted into a **Quadratic Arithmetic Program**, allowing all constraints to be checked simultaneously as one polynomial divisibility check. Groth16 performs that check with pairings at a secret point fixed during the trusted setup, not with a polynomial commitment scheme.

### Witness generation

A **witness** is the complete set of intermediate values the circuit computes internally.
 The prover generates a witness from their private and public inputs, but only a tiny part of this becomes public.

This makes the proof both valid and private.

------

## Tornado Cash Circuits in Practice

Tornado Cash consists of two major circuit families:

### The Core Deposit Circuit

Handles the privacy-preserving deposit system:

- Users generate a **Pedersen commitment** from two secrets (a nullifier and a secret).
- This commitment is inserted into a special **MiMC-based Merkle tree**.
- No proof is generated at deposit time, only during withdrawal.

### Anonymity Mining Circuits

Extend the core logic by proving how many blocks a note stayed deposited, rewarding users who keep funds locked longer.

------

## Deposit Mechanics: Commitments and Merkle Trees

![Deposit flow: the nullifier and the secret, computed locally, form a Pedersen commitment that the deposit function hashes with MiMC and inserts into the Merkle tree]({{site.url_complet}}/assets/article/cryptographie/zero-knowledge-proof/tornado_cash/tornado_cash_deposit.drawio.png)

### Pedersen Commitments

A deposit commitment is created from two 31-byte random values:

1. **Nullifier** – later used to prevent double withdrawals
2. **Secret** – protects the user’s anonymity

These are concatenated and **Pedersen hashed** into a point on the Baby Jubjub elliptic curve, chosen because it is efficient inside SNARK circuits.

### MiMC Merkle Tree

All commitments live inside a Merkle tree whose nodes are hashed using **MiMC**, a ZK-friendly hash.
 According to the documentation, the contract stores a rolling history of **100 recent roots**, used later for withdrawal proofs (the `tornado-core` contract code gives a different value, see [Gaps](#gaps)).

Here are the circuits:

#### HashLeftRight

```c
include "../node_modules/circomlib/circuits/mimcsponge.circom";

// Computes MiMC([left, right])
template HashLeftRight() {
    signal input left;
    signal input right;
    signal output hash;

    component hasher = MiMCSponge(2, 1);
    hasher.ins[0] <== left;
    hasher.ins[1] <== right;
    hasher.k <== 0;
    hash <== hasher.outs[0];
}
```

The template:

- takes **two inputs**, `left` and `right`;
- feeds them into a **MiMC sponge hasher** as a 2-element input array;
- sets the MiMC key `k` to **0**, because Tornado Cash uses MiMC with a zero key;
- returns the resulting hash.

#### DualMux

```c
// if s == 0 returns [in[0], in[1]]
// if s == 1 returns [in[1], in[0]]
template DualMux() {
    signal input in[2];
    signal input s;
    signal output out[2];

    s * (1 - s) === 0
    out[0] <== (in[1] - in[0])*s + in[0];
    out[1] <== (in[0] - in[1])*s + in[1];
}
```

`DualMux` is a *multiplexer* that swaps the inputs if `s = 1`.

- If `s = 0`:

  ```
  out = [in[0], in[1]]
  ```

- If `s = 1`:

  ```
  out = [in[1], in[0]]
  ```

##### Why the constraint?

```
s * (1 - s) === 0
```

This enforces that **s must be either 0 or 1** (a boolean).

##### Why is this needed?

In a Merkle proof each sibling is either on the left or right:

```
If leaf is on the left: hash = MiMC(leaf, sibling)
If leaf is on the right: hash = MiMC(sibling, leaf)
```

`DualMux` chooses the correct ordering using the selector bit `s`.

#### MerkleTreeChecker

Verifies that merkle proof is correct for given merkle root and a leaf
`pathIndices` input is an array of 0/1 selectors telling whether given pathElement is on the left or right side of merkle path

```c
template MerkleTreeChecker(levels) {
    signal input leaf;
    signal input root;
    signal input pathElements[levels];
    signal input pathIndices[levels];

    component selectors[levels];
    component hashers[levels];

    for (var i = 0; i < levels; i++) {
        selectors[i] = DualMux();
        selectors[i].in[0] <== i == 0 ? leaf : hashers[i - 1].hash;
        selectors[i].in[1] <== pathElements[i];
        selectors[i].s <== pathIndices[i];

        hashers[i] = HashLeftRight();
        hashers[i].left <== selectors[i].out[0];
        hashers[i].right <== selectors[i].out[1];
    }

    root === hashers[levels - 1].hash;
}
```

This is the core logic.

### Inputs:

- `leaf` — the commitment hash being proven
- `root` — the Merkle root being checked
- `pathElements[i]` — sibling nodes at each tree level
- `pathIndices[i]` — 0/1 values telling whether the leaf/sibling is on the left or right

##### The loop performs:

For each level of the tree:

1. Select correct ordering of leaf & sibling

```
selectors[i] = DualMux();
selectors[i].in[0] <== (previous hash or leaf)
selectors[i].in[1] <== pathElements[i];
selectors[i].s <== pathIndices[i];
```

If `pathIndices[i] == 0`, order = `[leaf, sibling]`
 If `pathIndices[i] == 1`, order = `[sibling, leaf]`

2. Hash them

```
hashers[i] = HashLeftRight();
hashers[i].left <== selectors[i].out[0];
hashers[i].right <== selectors[i].out[1];
```

This recomputes the Merkle parent node.



3. Final check: does the computed root equal the provided root?

```
root === hashers[levels - 1].hash;
```

If this equality does not hold, the circuit rejects the proof.

This enforces:

> The prover knows a valid Merkle path from `leaf` to `root`.

------

## Withdrawal Mechanics: Proving Without Revealing

Withdrawals are where Tornado Cash’s circuits are useful: users prove they deposited funds **without revealing which leaf is theirs**.

The Circom circuit are not directly put on the blockchain, they are firstly transpiled into Solidity code and put, in the case of Tornado Cash, in the smart contract [Verifier.sol](https://github.com/tornadocash/tornado-core/blob/master/contracts/Verifier.sol) . 

Here is the circuit:

```c

include "../node_modules/circomlib/circuits/bitify.circom";
include "../node_modules/circomlib/circuits/pedersen.circom";
include "merkleTree.circom";

// computes Pedersen(nullifier + secret)
template CommitmentHasher() {
    signal input nullifier;
    signal input secret;
    signal output commitment;
    signal output nullifierHash;

    component commitmentHasher = Pedersen(496);
    component nullifierHasher = Pedersen(248);
    component nullifierBits = Num2Bits(248);
    component secretBits = Num2Bits(248);
    nullifierBits.in <== nullifier;
    secretBits.in <== secret;
    for (var i = 0; i < 248; i++) {
        nullifierHasher.in[i] <== nullifierBits.out[i];
        commitmentHasher.in[i] <== nullifierBits.out[i];
        commitmentHasher.in[i + 248] <== secretBits.out[i];
    }

    commitment <== commitmentHasher.out[0];
    nullifierHash <== nullifierHasher.out[0];
}

// Verifies that commitment that corresponds to given secret and nullifier is included in the merkle tree of deposits
template Withdraw(levels) {
    signal input root;
    signal input nullifierHash;
    signal input recipient; // not taking part in any computations
    signal input relayer;  // not taking part in any computations
    signal input fee;      // not taking part in any computations
    signal input refund;   // not taking part in any computations
    signal private input nullifier;
    signal private input secret;
    signal private input pathElements[levels];
    signal private input pathIndices[levels];
	
    component hasher = CommitmentHasher();
    
    // Commitment preimage (private)
    hasher.nullifier <== nullifier;
    hasher.secret <== secret;
    
    // Constraint: the user know the (public) nullifierHash preimage
    hasher.nullifierHash === nullifierHash;
	
    // Merkle Tree verifier
    component tree = MerkleTreeChecker(levels);
    // Leaf
    tree.leaf <== hasher.commitment;
    // Merkle root (public)
    tree.root <== root;
    for (var i = 0; i < levels; i++) {
        // Merkle proof (private)
        tree.pathElements[i] <== pathElements[i];
        tree.pathIndices[i] <== pathIndices[i];
    }

    // Add hidden signals to make sure that tampering with recipient or fee will invalidate the snark proof
    // Most likely it is not required, but it's better to stay on the safe side and it only takes 2 constraints
    // Squares are used to prevent optimizer from removing those constraints
    signal recipientSquare;
    signal feeSquare;
    signal relayerSquare;
    signal refundSquare;
    recipientSquare <== recipient * recipient;
    feeSquare <== fee * fee;
    relayerSquare <== relayer * relayer;
    refundSquare <== refund * refund;
}

component main = Withdraw(20);

```

Source: [github.com/tornadocash - withdraw.circom](https://github.com/tornadocash/tornado-core/blob/master/circuits/withdraw.circom)

### Summary tab

The two tables below summarise the **signals and variables** of the Circom code above, template by template.

#### CommitmentHasher

The first table lists the signals and components of the template that turns the two secrets into the commitment and the nullifier hash.

| **Signal / Variable** | **Type**  | **Scope**        | **Description / Purpose**                            |
| --------------------- | --------- | ---------------- | ---------------------------------------------------- |
| `nullifier`           | input     | CommitmentHasher | User’s secret nullifier for deposit note             |
| `secret`              | input     | CommitmentHasher | User’s secret for deposit note                       |
| `commitment`          | output    | CommitmentHasher | Pedersen hash of nullifier and secret                |
| `nullifierHash`       | output    | CommitmentHasher | Pedersen hash of nullifier; prevents double-spending |
| `commitmentHasher`    | component | CommitmentHasher | Pedersen hash component for full commitment          |
| `nullifierHasher`     | component | CommitmentHasher | Pedersen hash component for nullifier only           |
| `nullifierBits`       | component | CommitmentHasher | Converts `nullifier` into 248-bit array              |
| `secretBits`          | component | CommitmentHasher | Converts `secret` into 248-bit array                 |

------

#### Withdraw

The second table lists the signals of the main template; the `Type` column shows which values stay private and which are public inputs of the proof.

| **Signal / Variable** | **Type**      | **Scope** | **Description / Purpose**                                    |
| --------------------- | ------------- | --------- | ------------------------------------------------------------ |
| `root`                | input         | Withdraw  | Public Merkle tree root for verification                     |
| `nullifierHash`       | input         | Withdraw  | Public nullifier hash to prevent double-spending             |
| `recipient`           | input         | Withdraw  | Withdrawal recipient (anchored in proof)                     |
| `relayer`             | input         | Withdraw  | Relayer address (anchored in proof)                          |
| `fee`                 | input         | Withdraw  | Relayer fee (anchored in proof)                              |
| `refund`              | input         | Withdraw  | Refund to relayer (anchored in proof)                        |
| `nullifier`           | private input | Withdraw  | User’s private nullifier                                     |
| `secret`              | private input | Withdraw  | User’s private secret                                        |
| `pathElements`        | private input | Withdraw  | Merkle tree sibling nodes along path from leaf to root       |
| `pathIndices`         | private input | Withdraw  | 0/1 selectors indicating left/right positions in Merkle path |
| `hasher`              | component     | Withdraw  | Instance of CommitmentHasher to recompute commitment and nullifierHash |
| `tree`                | component     | Withdraw  | Instance of MerkleTreeChecker to verify commitment inclusion |
| `recipientSquare`     | signal        | Withdraw  | Squared value of recipient to bind it in proof constraints   |
| `feeSquare`           | signal        | Withdraw  | Squared value of fee to bind it in proof constraints         |
| `relayerSquare`       | signal        | Withdraw  | Squared value of relayer to bind it in proof constraints     |
| `refundSquare`        | signal        | Withdraw  | Squared value of refund to bind it in proof constraints      |
| `main`                | component     | Global    | Instantiates `Withdraw` circuit with 20-level Merkle tree    |

### Public inputs of a withdrawal proof

- A recent Merkle root
- The **nullifier hash** (prevents double spends)
- Recipient & relayer addresses
- Relayer fee and refund

### Private inputs include

- The original nullifier and secret
- The Merkle path elements
- Left/right path selectors

### The circuit proves three things

#### 1. Nullifier Hash Check

Confirms the nullifier is valid and matches the user’s original commitment.

#### 2. Merkle Path Validity

Proves the user’s commitment exists *somewhere* in the Merkle tree whose root is publicly known, without showing where.

#### 3. Integrity of Withdrawal Parameters

Ensures the relayer fee, recipient, and other parameters cannot be tampered with.

### Proof Generation and Verification

After computing the witness, the prover generates a SNARK proof.
 The `withdraw` function of the Tornado contract then checks:

- Relayer fee is within bounds (`_fee <= denomination`)
- Nullifier hasn’t been spent (`nullifierHashes` mapping)
- Root is one of the recent known roots (`isKnownRoot`)
- Proof matches the public inputs, which is the only check done by the Groth16 verifier contract (`verifier.verifyProof`)

If all checks pass, the withdrawal succeeds.

------

## Properties the Circuits Provide

Tornado Cash’s circuits enable:

- **Unlinkability:** Withdrawals cannot be matched to deposits
  - Note that you can track deposit and withdrawal and try to match them. For example, if an address makes a deposit of 100 ether on a certain date and another address withdraw the same amount the day later, you can probably estimate that this is the same person behind the operation. See also [SlowMist AML: Tracking funds laundered by Tornado Cash](https://slowmist.medium.com/slowmist-aml-tracking-funds-laundered-by-tornado-cash-3a0e1f637054)

- **Double-spend protection:** Nullifiers prevent reuse
- **Efficiency:** Groth16 proofs remain small and cheap to verify
- **On-chain privacy without trust:** a non-custodial mixer, with no operator who holds the funds or can link deposits to withdrawals

This combination makes Tornado Cash a foundational example of privacy engineering on Ethereum.

------

## Conclusion

Tornado Cash turns zero-knowledge proofs into a non-custodial privacy tool on Ethereum: by combining Circom circuits, Pedersen commitments, MiMC hashing and Groth16 proofs, it lets a user prove that they deposited funds without revealing which deposit is theirs.

- **Deposit.** The user picks two 31-byte random values, a nullifier and a secret, and their Pedersen hash becomes a leaf of a MiMC Merkle tree; no proof is generated at deposit time.
- **Withdrawal proof.** The `Withdraw` circuit proves three things: the public nullifier hash matches the nullifier inside the commitment, the commitment is a leaf under a known root, and the recipient, relayer, fee and refund are bound to the proof by squared signals.
- **Contract checks.** The `withdraw` function checks that the fee does not exceed the denomination, that the nullifier hash was never spent and that the root is a recent one, then lets the Groth16 verifier check the proof against the public inputs.
- **Proof system.** Circom compiles the circuit to R1CS, which becomes a QAP, and Groth16 gives small proofs that are cheap to verify on-chain, at the cost of a trusted setup per circuit.
- **Limits.** The circuits hide which leaf is spent, but deposits and withdrawals of the same amount close in time can still be matched by an observer.

These properties make Tornado Cash a common reference point for privacy engineering on Ethereum.

### Summary schema

The diagram summarises the conclusion: the deposit that creates a leaf, the inputs and the three statements of the withdrawal proof, the checks the contract runs before releasing funds, and the limits that remain.

![Summary of Tornado Cash: a Pedersen commitment of the nullifier and secret becomes a Merkle leaf, the withdrawal proof binds root, nullifier hash and relayer parameters, and the contract checks fee, nullifier, root and proof]({{site.url_complet}}/assets/article/cryptographie/zero-knowledge-proof/tornado_cash/tornado-cash-overview-conclusion.png)

The documentation gives its own summary of the deposit and withdrawal steps:

![Tornado Cash documentation summary: a MiMC Merkle tree of Pedersen(nullifier, secret) leaves with a history of the last N roots, labelled 16 levels, next to the deposit and withdrawal steps]({{site.url_complet}}/assets/article/cryptographie/zero-knowledge-proof/tornado_cash/tornado_cash_diagram.png)

The deposit flow, shown earlier in the article, is also the article's cover image:

![Deposit flow: the nullifier and the secret, computed locally, form a Pedersen commitment that the deposit function hashes with MiMC and inserts into the Merkle tree]({{site.url_complet}}/assets/article/cryptographie/zero-knowledge-proof/tornado_cash/tornado_cash_deposit.drawio.png)

## Annex

### Key Terms

The table defines the terms the article uses, from the proof-system vocabulary to the names of the Tornado Cash circuit components.

| Term | Definition |
|------|------------|
| **Zero-knowledge proof** | A proof that a statement is true which reveals nothing else, here used to show that a deposit exists without saying which one. |
| **zk-SNARK** | A succinct, non-interactive zero-knowledge proof; Tornado Cash generates one at withdrawal time, never at deposit time. |
| **Groth16** | The SNARK proving system used by Tornado Cash, chosen for its very small proofs and fast on-chain verification, at the cost of a trusted setup. |
| **Trusted setup** | The one-time ceremony that produces the Groth16 proving and verifying keys for a given circuit. |
| **Circom** | A domain-specific language that compiles circuit logic into R1CS constraints and a witness generator. |
| **snarkjs** | The toolkit Tornado Cash uses for the trusted setup, proof generation and proof verification. |
| **R1CS** | Rank-1 Constraint System: the set of equations produced by Circom that every valid witness must satisfy. |
| **QAP** | Quadratic Arithmetic Program: the polynomial form of the R1CS, which lets all constraints be checked at once. |
| **Witness** | The full set of values computed by the circuit from the public and private inputs, of which only the public part is revealed. |
| **Signal** | A Circom variable holding one field element, declared as an input, an output or an intermediate value of a template. |
| **Commitment** | The Pedersen hash of the nullifier and the secret, inserted as a leaf of the deposit Merkle tree. |
| **Baby Jubjub** | The elliptic curve on which the Pedersen hash is computed, chosen because it is efficient inside SNARK circuits. |
| **MiMC** | The ZK-friendly hash used for the nodes of the deposit Merkle tree, here as a sponge with a zero key. |
| **Merkle path** | The sibling nodes (`pathElements`) and the left/right selectors (`pathIndices`) that link a leaf to the root. |
| **DualMux** | The circuit template that swaps two inputs when its selector bit is 1, so each level is hashed in the right order. |
| **Root history** | The rolling list of recent Merkle roots kept by the contract (100 according to the documentation), any of which a withdrawal proof may use. |
| **Nullifier** | One of the two secret values of a deposit note, whose hash is revealed at withdrawal to prevent a second withdrawal. |
| **Nullifier hash** | The public Pedersen hash of the nullifier; the contract rejects a withdrawal whose nullifier hash was already spent. |
| **Relayer** | The party that submits a withdrawal for the user; its address, fee and refund are public inputs bound to the proof. |
| **Anonymity mining** | An extension of the circuits that proves how many blocks a note stayed deposited, to reward users who keep funds locked longer. |

## Frequently Asked Questions

**Q: Why is no proof generated when a user deposits?**

A deposit only adds the user's commitment, the Pedersen hash of the nullifier and the secret, as a new leaf of the Merkle tree. There is nothing to prove at that point: the deposit transaction is public and its sender is known. The proof is needed only at withdrawal, when the user must show that one of the leaves is theirs without saying which one.

**Q: What prevents the same deposit from being withdrawn twice?**

The nullifier hash. Two mechanisms work together:

- The circuit recomputes the Pedersen hash of the private nullifier and constrains it to equal the public `nullifierHash`, so the proof is tied to the nullifier inside the commitment.
- The contract records every nullifier hash it has accepted in its `nullifierHashes` mapping and rejects a withdrawal whose nullifier hash is already there.

A second withdrawal of the same note would have to reveal the same nullifier hash, and the contract would refuse it.

**Q: The recipient, relayer, fee and refund take part in no computation. Why does the circuit square them?**

They are public inputs, and the circuit adds the constraints `recipientSquare <== recipient * recipient` and the like so that each of them appears in at least one constraint. The proof is then valid only for those exact values: a relayer who changed the recipient or raised the fee would invalidate the proof. The code comment explains that squares are used so the optimizer does not remove the constraints.

**Q: What does the constraint `s * (1 - s) === 0` in `DualMux` guarantee?**

It forces the selector `s` to be 0 or 1, because the product is zero only for those two values. With a boolean selector, the two output formulas give either `[in[0], in[1]]` or `[in[1], in[0]]`, which is the left or right ordering the next hash of the Merkle path needs. Without the constraint, `s` could take any field value and the outputs would in general be neither ordering.

**Q: Why does Tornado Cash hash with MiMC and Pedersen rather than SHA-256?**

Inside a circuit, the cost of a hash is its number of constraints. SHA-256 works on bits and needs many constraints, while MiMC and Pedersen are built from field operations and stay cheap to prove. Pedersen hashes the 496 bits of the nullifier and the secret into a point of the Baby Jubjub curve, and MiMC hashes each pair of nodes of the Merkle tree.

**Q: How does the Circom code of the `Withdraw` circuit end up being checked by a smart contract?**

The path has four steps:

- Circom compiles the circuit into an R1CS and a witness generator.
- The R1CS is turned into a QAP, so that all constraints can be checked at once.
- The trusted setup, run with snarkjs, produces the proving key and the verifying key, and the verification side is generated as Solidity code in the contract `Verifier.sol`.
- At withdrawal, the user computes the witness and a Groth16 proof off-chain, and the `withdraw` function passes the proof and the public inputs to `verifier.verifyProof`.

**Q: Does Tornado Cash make a deposit impossible to link to its withdrawal?**

No. The circuits hide which leaf a withdrawal spends, but the amounts and times of deposits and withdrawals stay public. If one address deposits 100 ether and another withdraws the same amount the next day, an observer can guess that the same person is behind both; the SlowMist article cited above describes how funds laundered through Tornado Cash are tracked this way.

## Gaps

The article summarises the Tornado Cash documentation and was not checked line by line against the deployed contracts; the points below are left open.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| The body gives a history of 100 recent roots from the documentation, while `MerkleTreeWithHistory.sol` in the cited repository defines `ROOT_HISTORY_SIZE = 30`. Both are right for different versions: the constant was 100 until commit [3ad6345](https://github.com/tornadocash/tornado-core/commit/3ad6345) ("optimize sloads", 2021-03-11, accessed 2026-12-29) lowered it to 30, and the documentation describes the earlier code. Which value a given deployed pool uses was not checked. | The size sets how old a root a withdrawal proof may still use: with 30 roots, a proof built against a root goes stale after 30 further deposits. | `ROOT_HISTORY_SIZE` on the verified source of the deployed pool in question. |
| The documentation's summary diagram labels the tree with 16 levels, while `withdraw.circom` instantiates `Withdraw(20)`. The diagram reflects an earlier version: commit [1515959](https://github.com/tornadocash/tornado-core/commit/1515959a01c47fcc9243e411899c3facb81d7b52) ("change tree depth to 20", 2019-12-11, accessed 2026-12-29) changed `Withdraw(16)` to `Withdraw(20)` and `MERKLE_TREE_HEIGHT` from 16 to 20, and the text of the [Tornado Cash documentation](https://github.com/tornadocash/docs/blob/en/circuits/core-deposit-circuit.md) (undated, accessed 2026-12-29) says the deposit contracts are deployed with 20 levels. | The depth fixes the number of deposits a pool can hold ($$2^{20}$$, or 1,048,576, at 20 levels) and the length of every Merkle path. | The `levels` constructor argument of the deployed pool in question. |
| A code comment in `withdraw.circom` says the binding of the relayer parameters "only takes 2 constraints", but the code adds four squared signals. The comment dates from commit [1498c3a](https://github.com/tornadocash/tornado-core/commit/1498c3a) (2019-08-02), when only `receiver` and `fee` were squared; commit [a533ad9](https://github.com/tornadocash/tornado-core/commit/a533ad9) (2020-04-28, both accessed 2026-12-29) added the `relayer` and `refund` squares without updating it, so the code's four constraints are the current count. | A reader counting constraints from the comment gets the wrong number. | The current [withdraw.circom](https://github.com/tornadocash/tornado-core/blob/1ef6a26/circuits/withdraw.circom). |
| The anonymity mining circuits are described in one sentence and their code is not shown. | The claim that they prove how long a note stayed deposited is not traced to a circuit. | The `tornado-anonymity-mining` repository of the tornadocash GitHub organisation (not cited in the article; no URL checked). |
| The article states that Groth16 needs a trusted setup but does not say who ran the Tornado Cash ceremony or how. | The soundness of every withdrawal proof rests on that setup. | The ceremony section of the [Tornado Cash Whitepaper](https://berkeley-defi.github.io/assets/material/Tornado%20Cash%20Whitepaper.pdf) and the [Tornado Cash documentation](https://github.com/tornadocash/docs/blob/en/circuits/core-deposit-circuit.md). |
| The list of checks in the `withdraw` function is summarised from the documentation, not read from the code in full. | The order of the checks and the handling of the refund are not described. | `withdraw` in [Tornado.sol](https://github.com/tornadocash/tornado-core/blob/master/contracts/Tornado.sol). |
| The prerequisites (Circom's `<==` and `===` operators, the destruction of the setup randomness, the role of the relayer) are general background, not taken from a cited source. | A wrong prerequisite misleads the reader before the body starts. | The Circom language documentation and the [Tornado Cash documentation](https://github.com/tornadocash/docs/blob/en/circuits/core-deposit-circuit.md). |
| The article does not quantify how often deposits and withdrawals can be linked by amount and timing. | The unlinkability property depends on the size of each pool's anonymity set. | [SlowMist AML: Tracking funds laundered by Tornado Cash](https://slowmist.medium.com/slowmist-aml-tracking-funds-laundered-by-tornado-cash-3a0e1f637054). |

## References

- [Tornado cash github](https://github.com/tornadocash/tornado-core/)
- [github.com/tornadocash - Tornado.sol](https://github.com/tornadocash/tornado-core/blob/master/contracts/Tornado.sol)
- [Tornado Cash - Circuit](https://github.com/tornadocash/docs/blob/en/circuits/core-deposit-circuit.md)
- [Tornado Cash Whitepaper](https://berkeley-defi.github.io/assets/material/Tornado%20Cash%20Whitepaper.pdf)
- [RareSkills - How Tornado Cash Works (Line by Line for Devs)](https://rareskills.io/post/how-does-tornado-cash-work)
- ChatGPT to summarize the documentation

### Related articles

- [Understanding zk-SNARK: A Deep Dive into Zero-Knowledge Proofs]({{site.url_complet}}/2025/07/29/zk-snark-overview/)
- [The Pedersen Commitment - Overview]({{site.url_complet}}/2025/11/22/pedersen-commitment/)
- [RAILGUN: Privacy Infrastructure for DeFi]({{site.url_complet}}/2025/10/28/railgun-overview/)
- [Pedersen Hash Function Overview]({{site.url_complet}}/2024/05/07/pedersen-hash-function/)
- [Solidity Verifier Contract - Security Checklist]({{site.url_complet}}/2025/11/28/solidity-verifier-contract-security-checklist/)
- [Zero-Knowledge Proof Vulnerabilities — A Technical Classification of Soundness, Completeness, and Protocol Failures]({{site.url_complet}}/2026/06/19/zkp-vulnerability-taxonomy/)
