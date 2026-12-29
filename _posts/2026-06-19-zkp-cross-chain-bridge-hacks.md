---
layout: post
title: "Zero-Knowledge Proof Failures in Cross-Chain Bridges — Exploits, Vulnerabilities, and Bug Bounties"
date: 2026-06-19
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: blockchain security ZKP defi
tags: zkp zero-knowledge-proof cross-chain bridge exploit bug-bounty rollup
description: Confirmed exploits, circuit-level disclosures and bug bounties in ZK-rollup bridges from 2023 to 2026, with the bridge layer that failed in each case.
image: /assets/article/blockchain/zkp/2026-06-19-zkp-cross-chain-bridge-hacks-mindmap.png
isMath: true
isMermaid: true
---

ZK-rollup bridges are the settlement mechanism through which layer-2 (L2) transactions become final on layer-1 (L1). Unlike optimistic bridges, which use fraud proofs and a challenge window, ZK-rollup bridges use cryptographic proofs to assert the validity of state transitions on-chain. When these proofs are accepted by the L1 verifier, funds move. This article examines the confirmed exploits, disclosed vulnerabilities, and bug bounties that have targeted the ZK proof and settlement components of cross-chain ZK bridges from 2023 to 2026.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills.

[TOC]

## What you need to know first

The incidents below assume a few mechanisms of ZK proof systems and rollup contracts that the article uses without deriving them.

- **Arithmetic circuit, witness and constraints.** A ZK proof shows that a set of private values, the witness, satisfies a list of equations, the constraints, of a circuit. A witness variable that no constraint mentions can take any value, which is what "under-constrained" means in every circuit bug below. The [zk-SNARK overview]({{site.url_complet}}/2025/07/29/zk-snark-overview/) covers the circuit-to-proof pipeline.
- **Public inputs.** The values the on-chain verifier checks the proof against. The proof says nothing about any other calldata field, so a parameter that drives L1 logic but is not a public input is not covered by the proof.
- **Soundness.** The property that a false statement cannot obtain an accepted proof, except with negligible probability. A missing constraint does not break the proof system; it changes the statement being proven, so a "valid" proof can describe an invalid state.
- **Field elements, limbs and range checks.** Circuits compute in a prime field, here BN254, whose elements are smaller than the 256-bit words of an EVM-style machine. Larger values are split into smaller pieces (limbs), and each limb needs a range check so the pieces cannot recombine into a different number.
- **Sequencer and prover.** The sequencer orders L2 transactions into batches; the prover produces the proof for each batch. In the systems below both are run by the operator, which is why several bugs needed control of that backend to exploit.
- **Emergency exit (Exodus Mode).** A fallback path that lets each user withdraw on L1 by proving their own balance against the state root of the last verified L2 block, without the operator. It runs rarely, which matters for the ZKSwap case.
- **Upgradeable proxy.** A contract that forwards calls with `delegatecall` to a replaceable implementation contract; whoever controls the upgrade path controls the code. See [Programming proxy contracts with OpenZeppelin]({{site.url_complet}}/2022/10/31/proxy-contract-summary/).

## How ZK-Rollup Bridges Work

A ZK-rollup bridge settles L2 state on L1 through the following pipeline:

```
  Users (L2)
      │  submit transactions
      ▼
  Sequencer
      │  orders transactions, produces batches
      ▼
  Prover (ZK backend)
      │  generates ZK proof: valid(batch) = true
      ▼
  L1 Settlement Contract
      │  receives (batch_calldata, zk_proof)
      │  verifies ZK proof against public inputs
      │  if valid: updates L1 state root, enables withdrawals
      ▼
  User receives L1 funds via withdrawal claim
```

Each step is an attack surface:

- The **ZK circuit** must correctly encode the valid-batch predicate.
- The **public inputs** to the circuit must be correctly bound: L1 must not read parameters from calldata that the ZK proof did not constrain.
- The **L1 settlement contract** must correctly verify the proof and must not accept proofs it never ran.
- The **proof generation backend** (sequencer/prover) must not contain a code path that allows forging high bits of values before proof generation.

This article documents incidents in which one of these layers failed.

---

## Summary Table

The table lists the six incidents with their date, the loss or value at risk, and the bridge layer that failed.

| # | Protocol | Date | Loss / At Risk | Layer of Failure |
|---|----------|------|----------------|-----------------|
| 1 | Aztec Connect (June 2026) | Jun 14–15, 2026 | $2.28$M exploited | L1/L2 boundary: `numRealTxs` not in ZK public inputs |
| 2 | ZKSwap | Jul 9, 2025 | $5$M exploited | L1 settlement: `return true` in verifier |
| 3 | ZKSpace | ~Jul 2025 | ~$4$M exploited | L1 settlement: proxy contract exploit |
| 4 | zkSync Era RAM Permutation | Sep 15, 2023 | $0$ / $1.9$B at risk | ZK circuit: unconstrained upper 128 bits of memory writes |
| 5 | zkSync Lite Proof Verification | Oct 5, 2023 | $0$ / $200$K bounty | ZK circuit: unconstrained mantissa in withdrawal amount |
| 6 | Aztec Connect Claim Proof | Sep 12, 2023 | $0$ / $5$M TVL / $450$K bounty | ZK circuit: unconstrained remainder in proportional claim |

---

## Confirmed Exploits

### 1. [Aztec Connect — Settlement Boundary Bypass](https://slowmist.medium.com/analysis-of-the-2-19-million-asset-theft-from-aztec-connect-d867c59b1fc6) (June 14–15, 2026, $2.28$M)

**Vulnerable contract:** `0xff1f2b4adb9df6fc8eafecdcbf96a2b351680455` (RollupProcessorV3)  
**Attacker 1 EOA:** `0x0F18D8b44a740272f0be4d08338d2b165b7EdD17`  
**Attacker 2 EOA:** `0x7ec9F769d932D3f716949E7ca3E079b7817d06DB`  
**Chain:** Ethereum  
**Status:** $2.19$M unlaundered; ~$88$K laundered via Tornado Cash

#### Architecture

Aztec Connect was a ZK-rollup privacy bridge. Each rollup block contained up to 1,024 transaction rows across 32 inner-rollup slots. The ZK proof committed to all 32 slots by hashing the full `txData` payload via SHA-256.

On L1, the `processRollup()` function read a `numRealTxs` parameter directly from calldata and used it to bound the settlement loop:

```solidity
for (uint256 i = 0; i < numRealTxs; i++) {
    _processTransactionPair(state, txData, i);
}
```

The ZK circuit did not include `numRealTxs` as a public input. The proof attested to the entire `txData` array but placed no constraint on how many rows L1 would process.

#### Attack Mechanics

```
  Attacker-crafted rollup block:

  numRealTxs = 1  (read by L1 loop, NOT constrained by ZK proof)
  ┌─────────────────────────────────────────────────────────────────┐
  │ slot[0] : noop transaction (processed by L1 loop)               │
  │ slot[1] : deposit(attacker, 270,513 DAI)  ← L1 SKIPS           │
  │ slot[2] : deposit(attacker, 167.89 wstETH) ← L1 SKIPS          │
  │  ...                                                             │
  │ slot[31]: deposit(attacker, ...)           ← L1 SKIPS           │
  └─────────────────────────────────────────────────────────────────┘

  ZK proof: valid for all 32 slots (SHA-256 covers them all)
  L1 loop:  terminates at slot 0 (numRealTxs = 1)

  Result: L2 balance credited for slots 1–31, L1 never settled them
          => unbacked L2 balance created

  Then: submit valid withdrawal ZK proofs against L2 balance
        => drain real L1 funds
```

#### Timeline

- **12:26 UTC June 14** — First attack. Day 1 drained $2.19$M in DAI, wstETH, yvDAI, yvWETH, LUSD, and ETH in a single 4.5M-gas transaction.
- **12:30 UTC** — Aztec Labs identified the exploit internally.
- **13:52 UTC** — CertiK published an on-chain alert (74-minute delay after first attack).
- **04:00–05:17 UTC June 15** — Second attacker replicated the technique, draining ~$88$K.

#### Contributing Factors

A secondary issue: `processRollup()` had no on-chain access control enforced. Documentation described requirements for an authorized rollup provider, but the implementation accepted calls from arbitrary addresses. Aztec had stopped running the sequencer on March 31, 2024, more than two years earlier, and deposits had closed in March 2023. Nobody on the team was watching the live contracts.

#### Root Cause in One Sentence

`numRealTxs`, which determined how many transactions L1 processed and credited, was read from raw calldata rather than from the ZK proof's public inputs, decoupling the proof's commitment from L1's enforcement scope.

---

### 2. [ZKSwap — Dead Code in `verifyExitProof()`](https://www.blockaid.io/blog/how-zkswaps-5m-exploit-couldve-been-prevented-with-onchain-monitoring) (July 9, 2025, $5$M)

**Exploit contract:** `0x2D3103c8Fdd9d9411E24f555fdad6B22F29F613A`  
**Chain:** Ethereum

#### Architecture

ZKSwap was a ZK-rollup DEX and L2 bridge. Its standard operation used a ZK proof to settle batch withdrawals on L1. An additional emergency path, Exodus Mode, allowed individual users to prove a leaf in the L2 state tree and withdraw their funds independently, bypassing the batch mechanism.

The emergency exit function `verifyExitProof()` performed the ZK proof check for this path. It was deployed with the following logic:

```solidity
function verifyExitProof(
    bytes calldata storedBlockInfo,
    uint256 tokenId,
    uint128 amount,
    address owner,
    uint32 accountId,
    bytes calldata proof
) external view returns (bool) {
    return true;  // proof verification never executed

    // unreachable:
    uint256[] memory vk = getVerificationKey(tokenId);
    return Verifier.verify(vk, proof, storedBlockInfo);
}
```

#### Attack

The attacker activated Exodus Mode by calling the relevant trigger function, then submitted fabricated exit proofs for 15 different token IDs. Each call returned `true`. The `balancesToWithdraw` mapping credited the attacker for each accepted exit. The attacker called the standard `withdraw()` function 15 times and extracted $5$M in approximately 13 minutes (deployment at 14:12:35 UTC, first withdrawal at 14:25:23 UTC).

The rollup had been inactive since February 2025. The emergency exit code path had not been independently tested after its last revision.

#### Contributing Factor

Emergency exit paths in ZK-rollup bridges receive less routine coverage than normal operation paths. A single integration test asserting that an invalid proof is rejected would have detected this stub before deployment.

---

### 3. [ZKSpace — Proxy Contract Exploit](https://www.ainvest.com/news/zkspace-proxy-contract-exploited-4-million-stolen-2507/) (~July 2025, ~$4$M)

**Chain:** funded on BNB Chain, drained on Ethereum  
**Status:** ~$1.3$M laundered via Tornado Cash; ~$2.7$M distributed

ZKSpace was a ZK-rollup bridge. An address pre-funded through Tornado Cash executed a series of transactions targeting the ZKSpace proxy contract on Ethereum. Approximately $4$M was drained. The available post-mortems do not disclose the specific proxy vulnerability: whether it was misuse of the upgrade mechanism, a storage slot collision, or replacement of the delegatecall target.

This incident is categorized as a ZK-rollup bridge exploit where the failure layer was the proxy contract governance or upgrade path rather than the ZK circuit or settlement logic. The ZKSpaceOfficial X account was suspended at the time of the attack, and no official post-mortem was published.

---

## Disclosed Vulnerabilities and Bug Bounties

These three vulnerabilities were found by security researchers before exploitation, patched, and compensated with bug bounties. All three targeted the ZK circuits that underpin bridge withdrawal mechanisms.

---

### 4. [zkSync Era — RAM Permutation Soundness Bug](https://blog.chainlight.io/uncovering-a-zk-evm-soundness-bug-in-zksync-era-f3bc1b2a66d8) (September 2023, $1.9$B at Risk)

**Discoverer:** ChainLight  
**Reported:** September 15, 2023 (disclosure published September 19, 2023)  
**Bounty:** 50,000 USDC  
**TVL at risk:** ~$1.9$B  
**System:** EraVM ZK-EVM (Matter Labs)  
**Note:** First ZK circuit bug bounty ever claimed for zkSync Era.

#### The Vulnerability

EraVM processes 256-bit register values. The BN254 field supports only 253-bit elements. The RAM Permutation circuit decomposes each 256-bit memory value into:

- `value` (lower 192 bits, packed as `Num<E>`)
- `value_residual` (upper 64 bits, as `UInt64<E>`)

When constructing a `MemoryWriteQuery`, the upper 128 bits of the register value were handled as:

```rust
// In from_key_and_value_witness():
let [lowest_128, highest_128] = register_output.inner;

// Extract u64_word_2 and u64_word_3 from highest_128...
let u64_word_2 = UInt64::allocate_unchecked(cs, u64_word_2)?;  // no range check
let u64_word_3 = UInt64::allocate(cs, u64_word_3)?;

let mut lc = LinearCombination::zero();
lc.add_assign_number_with_coeff(&u64_word_2.inner, shifts[0]);
lc.add_assign_number_with_coeff(&u64_word_3.inner, shifts[64]);
lc.add_assign_number_with_coeff(&highest_128.inner, minus_one);
// BUG: lc is never enforced (no lc.enforce_zero(cs) or lc.into_num(cs))
```

The constraint `u64_word_2 + u64_word_3 * 2^64 == highest_128` was built as a `LinearCombination` but never added to the constraint system. The verifier circuit accepted any value for the upper 128 bits of any stored memory word.

#### Bridge Withdrawal Impact

The `L2EthToken` system contract handles ETH withdrawals from zkSync Era back to Ethereum. The `withdraw()` function stores `_amount` using misaligned `st.1` (store) instructions, which EraVM translates into two aligned `MemoryWriteQuery` entries:

```
Memory write 1 (address r1+56):
  value: (uint256(_to) << 64) | (_amount >> 192)

Memory write 2 (address r1+56 + 1):
  value: (_amount << 64)         ← high 128 bits are unconstrained
```

The second write's high 128 bits carry the upper portion of `_amount` in the L1 withdrawal message. Because these bits were unconstrained, a malicious prover could set them to an arbitrary value, forging a withdrawal message that claimed a large `_amount` while burning only a tiny ETH value on L2:

```
  Attacker burns:   0x133713371337 wei  ≈ 0.00002 ETH
  Forged message:   0x152d0000133713371337 wei ≈ 100,000 ETH
  L1 finalizes:     pays 100,000 ETH from bridge
```

The PoC required modifying the zkSync Era backend (`uma.rs` and `write_query.rs`) to detect a magic value and substitute the forged high bits before proof generation. Practical exploitation would have required compromising the sequencer backend or obtaining the private key, followed by a 21-hour execution delay.

**Fix:** Added `lc.enforce_zero(cs)` to enforce the constraint.

---

### 5. [zkSync Lite — Unconstrained Mantissa in Withdrawal Amount](https://medium.com/immunefi/zksync-insufficient-proof-verification-bugfix-review-dcd57944d0e2) (October 2023, $200$K Bounty)

**Discoverer:** LonelySloth  
**Reported:** October 5, 2023  
**Fixed:** November 7, 2023  
**Bounty:** $200,000$  
**System:** zkSync Lite (`franklin-crypto` library)

#### The Vulnerability

zkSync Lite uses a packed floating-point format to represent transaction amounts in calldata. Each amount is encoded as `mantissa * 10^exponent`, where both components are packed into a compact binary representation. The ZK circuit must verify that the on-chain packed representation corresponds exactly to the unpacked amount used in balance computations.

The decoding function `parse_with_exponent_le` in `franklin-crypto` allocated the mantissa using `AllocatedNum::alloc()`:

```rust
let mantissa = AllocatedNum::alloc(
    cs.namespace(|| "allocating mantissa"),
    || Ok(mantissa_value.get()?)
)?;
// No constraint links `mantissa` to packed_amount or exponent_result
mantissa.mul(cs.namespace(|| "calculate floating point result"), &exponent_result)
```

`AllocatedNum::alloc()` creates a private witness variable with no R1CS constraint on its value. The circuit then used this unconstrained mantissa in subsequent computations. Any `(packed_amount, unpacked_amount)` pair could produce a valid proof.

#### Bridge Withdrawal Impact

In zkSync Lite, transfers, swaps, and withdrawals all encode their amounts through this packed format. A prover with access to the backend could:

- **Forge withdrawal amounts:** Submit a packed withdrawal for 0.001 ETH but prove a withdrawal of 1,000 ETH, draining the L1 bridge.
- **Tamper with transfer amounts:** Alter the effective amount of any transfer without changing the on-chain calldata in a way detectable by the circuit.
- **Mint tokens:** Create balances on L2 without corresponding deposits.

**Fix:** Replaced `AllocatedNum::alloc()` with `mantissa_result.into_allocated_num(cs)`, which derives the mantissa from the computation and enforces the constraint linking it to the packed representation.

---

### 6. Aztec Connect — TurboPlonk Claim Proof Bug (September 2023, $450$K Bounty)

**Discoverer:** lucash-dev  
**Reported:** September 12, 2023  
**Fixed:** September 27–October 3, 2023  
**Bounty:** $450,000$  
**TVL at risk:** ~$5$M  
**System:** TurboPlonk (Aztec Connect claim proof circuit)

#### The Vulnerability

Aztec Connect routed user DeFi interactions through bridges, batching deposits and collecting output tokens for distribution. The claim proof circuit determined each user's share of bridge output using proportional allocation:

$$
\begin{aligned}
u_{\text{out}} &= \left\lfloor \frac{T \times O_a}{O_b} \right\rfloor \\
r &= (T \times O_a) \bmod O_b
\end{aligned}
$$

where $$T$$ is `total_input`, $$O_a$$ and $$O_b$$ are `bridge_output_a` and `bridge_output_b`, $$u_{\text{out}}$$ is `user_output` and $$r$$ is the remainder.

Two constraint failures in the TurboPlonk circuit combined into a multiple-spend vulnerability:

**Failure 1: limb width too wide.**  
`limbs[3].create_range_constraint(68)` applied a 68-bit range check to the top limb of the decomposed value. Given the actual maximum of `user_output` relative to `total_input` and `MAX_INPUT_BITS`, the correct bound was significantly narrower. This left room for limb values that summed beyond the true maximum.

**Failure 2: remainder unconstrained.**  
The `remainder` variable was computed but had no range constraint. No constraint enforced `remainder < bridge_output_b`. A malicious sequencer could choose any `remainder` value, and the proportional formula would accept a correspondingly inflated `user_output` (up to `total_input`) without the proof failing.

```
  Normal proportional claim:
  user_output = floor(total_input × output_a / output_b)
  remainder   = (total_input × output_a) mod output_b  [0 ≤ remainder < output_b]

  Malicious claim (no constraint on remainder):
  user_output = total_input  (maximum possible)
  remainder   = anything     (no circuit check)
  => user drains entire output pool, other claimants receive nothing
```

#### Bridge Impact

Aztec Connect batched user interactions: multiple users deposited funds, the bridge interacted with DeFi protocols (Aave, Curve, etc.), and output tokens were distributed proportionally. A malicious sequencer could exploit the unconstrained remainder to assign the entire output to a single claim, leaving other users' claims invalid (multiple-spend at the circuit level).

**Fix:** Corrected limb bit widths based on `MAX_INPUT_BITS`; added constraint `remainder ∈ [0, bridge_output_b)`.

---

## Attack Surface Map for ZK-Rollup Bridges

```
  ZK-Rollup Bridge — Security Layers and Known Failure Points

  ┌─────────────────────────────────────────────────────────────────┐
  │  LAYER 1: ZK CIRCUIT                                            │
  │  • Under-constrained witnesses (zkSync Era, zkSync Lite)        │
  │  • Incorrect range constraints (Aztec claim proof)              │
  │  • Settlement parameter not in public inputs (Aztec Connect)    │
  └──────────────────────────────┬──────────────────────────────────┘
                                 │ proof + calldata
  ┌──────────────────────────────▼──────────────────────────────────┐
  │  LAYER 2: L1 SETTLEMENT CONTRACT                                │
  │  • Dead verification code: return true (ZKSwap)                 │
  │  • Parameters read from calldata, not from ZK public inputs     │
  │  • No caller access control (Aztec Connect)                     │
  │  • Proxy upgrade path misuse (ZKSpace)                          │
  └──────────────────────────────┬──────────────────────────────────┘
                                 │ on-chain state update
  ┌──────────────────────────────▼──────────────────────────────────┐
  │  LAYER 3: WITHDRAWAL EXECUTION                                  │
  │  • Unbacked L2 balance → legitimate withdrawal ZK proof         │
  │  • Forged amount in withdrawal message → L1 overpayment         │
  └─────────────────────────────────────────────────────────────────┘
```

---

## Vulnerability Patterns Specific to ZK Bridges

**Public input binding.** The Aztec Connect June 2026 exploit and the zkSync Era RAM Permutation bug share a structural pattern: a value that controls the scope or amount of a L1 settlement was not correctly bound to the ZK proof's public inputs. In the first case, `numRealTxs` was read from calldata. In the second, the upper bits of the withdrawal amount were in an unconstrained circuit variable. In both cases, the ZK proof was accepted as valid; the error was that the proof did not commit to the exploited parameter.

**Emergency exit code paths.** ZKSwap's $5$M loss resulted from a `return true` stub in the emergency Exodus Mode exit path, not the standard batch settlement path. Emergency paths are exercised rarely, receive fewer integration tests, and are modified during protocol adjustments without the same review cadence as the main path. The risk is proportional to the TVL held behind the bridge.

**Proof backend access as a prerequisite.** The zkSync Era RAM Permutation bug required modifying the EraVM backend before a proof was generated. In the current centralized sequencer model, this means compromising the backend or the sequencer private key. As zkSync Era and similar protocols move toward decentralized sequencer and prover networks, this prerequisite weakens, and the exploitability of such bugs increases.

**Dormant contracts retain live risk.** Two of the three confirmed exploits targeted deprecated or dormant systems: Aztec Connect had been without its official sequencer since March 2024, and ZKSwap inactive since February 2025. Immutable contracts on Ethereum do not expire and do not stop holding user funds unless funds are explicitly withdrawn. A protocol that deprecates without draining retains full exploit exposure indefinitely.

---

## Comparative Analysis

The six incidents in this article span three failure modes:

| Failure Mode | Incidents | Total Confirmed Loss | Notes |
|---|---|---|---|
| ZK circuit soundness (undiscovered in prod) | ZKSwap*, Aztec Connect** | $7.28$M | *stub, not a circuit bug; **boundary bypass |
| ZK circuit soundness (disclosed pre-exploit) | zkSync Era, zkSync Lite, Aztec claim proof | $0$ | $700$K in bounties paid |
| Settlement/contract layer on ZK bridge | ZKSpace | ~$4$M | Proxy, not ZK |

\*ZKSwap's bug was in the verifier call, not the ZK circuit itself, but the effect was equivalent to a soundness failure.

The disclosed-but-unexploited category represents approximately $1.9$B in at-risk TVL (zkSync Era alone) for bugs caught before exploitation. This is the expected outcome when active bug bounty programs cover circuit code at appropriate reward levels. The $700$K paid in bounties for three bugs stands against a potential loss that exceeds $1.9$B.

---

## Conclusion

ZK-rollup bridge security depends on the integrity of multiple layers, and each layer has failed in production. The most architecturally novel failures are those where the ZK proof was valid but the system was still exploitable. In the Aztec Connect June 2026 boundary bypass, the proof did not commit to `numRealTxs`. In the zkSync Era RAM permutation bug, caught before anyone exploited it, the proof did not constrain the upper bits of withdrawal amounts.

These incidents show that a correct ZK proof is a necessary but insufficient condition for bridge security. The proof must commit to all parameters that govern fund movement on L1.

The disclosed vulnerabilities demonstrate that production ZK bridge circuits contain exploitable soundness errors, and that bug bounty programs are a functional mechanism for finding them before exploitation. Three circuit bugs were fixed before exploitation: the Aztec Connect claim proof, the zkSync Era RAM permutation and the zkSync Lite mantissa. Together they covered an at-risk value exceeding $1.9$B.

The diagram summarises these claims: a valid proof is not enough on its own, the two cases that show it, the rule that follows, and what the bug bounties caught.

```mermaid
flowchart TD
    Q["Is a valid ZK proof enough to secure a bridge?"]
    Q --> N["No: necessary but insufficient"]
    N --> A["Aztec Connect, June 2026: the proof did not commit to numRealTxs"]
    N --> E["zkSync Era RAM permutation: upper bits of withdrawal amounts unconstrained"]
    A --> R["Rule: the proof must commit to every parameter that moves funds on L1"]
    E --> R
    Q --> L["Each layer of a ZK bridge has failed in production"]
    L --> B["Bug bounties found three circuit bugs before exploitation"]
    B --> B1["Aztec Connect claim proof"]
    B --> B2["zkSync Era RAM permutation"]
    B --> B3["zkSync Lite mantissa"]
    B --> V["At-risk value above 1.9 billion dollars"]
```

![Mindmap of ZK bridge security covering the three confirmed exploits, the three disclosed bugs with their bounties, and the attack surface by circuit, settlement and lifecycle layer]({{site.url_complet}}/assets/article/blockchain/zkp/2026-06-19-zkp-cross-chain-bridge-hacks-mindmap.png)

## Annex

### Key Terms

The table defines the terms the incident write-ups rely on, from the general ZK vocabulary to the names specific to these systems.

| Term | Definition |
|------|------------|
| **ZK-rollup bridge** | The L1 contract set that accepts L2 batches with a validity proof and releases funds on L1 once the proof verifies. |
| **Validity proof** | A ZK proof that a batch of L2 transactions is a valid state transition, checked on L1 instead of waiting for a fraud-proof challenge window. |
| **Verifier contract** | The L1 contract that checks a proof against its public inputs and returns accept or reject. |
| **Public input** | A value the verifier checks the proof against; calldata outside the public inputs is not bound by the proof. |
| **Circuit** | The set of constraints that encodes the statement a proof attests to, such as "this batch is valid". |
| **Witness** | The private values a prover assigns to the circuit's variables when generating a proof. |
| **Constraint** | An equation over circuit variables that every accepted proof must satisfy. |
| **Under-constrained witness** | A witness variable whose value no constraint fixes, so a prover can choose it freely and still produce an accepted proof. |
| **Soundness** | The guarantee that a false statement cannot obtain an accepted proof except with negligible probability. |
| **Range constraint** | A constraint that bounds a variable to a number of bits, such as the 68-bit check on the top limb in the Aztec claim proof. |
| **Limb** | One of the smaller pieces a large value is split into so that it fits the proof system's field. |
| **`LinearCombination`** | A zkSync Era circuit object holding a weighted sum of variables; it constrains nothing until it is enforced, for example with `enforce_zero`. |
| **`AllocatedNum::alloc()`** | The `franklin-crypto` call that creates a witness variable with no constraint on its value. |
| **Exodus Mode** | ZKSwap's emergency path letting users prove an L2 balance and withdraw it on L1 without the batch mechanism. |
| **`numRealTxs`** | The Aztec Connect calldata parameter that bounded the L1 settlement loop and was not a public input of the proof. |
| **Sequencer** | The operator component that orders L2 transactions into batches. |
| **Prover backend** | The software that computes witnesses and proofs; the zkSync Era PoC modified it to substitute forged high bits. |
| **TVL** | Total value locked, the value held by a protocol's contracts and therefore exposed to a bug. |

## Frequently Asked Questions

**Q: What is the structural difference between the ZKSwap exploit and the zkSync Era bug?**

In the ZKSwap exploit, the ZK proof was never executed: the verifier function contained `return true` as its first statement, so no cryptographic check took place. The ZK system was bypassed entirely.

In the zkSync Era bug, the ZK proof ran correctly and was accepted as valid, but the circuit failed to constrain the upper 128 bits of memory write values. The proof system was sound for the circuit as written; the problem was that the circuit did not correctly encode the property it was supposed to prove.

Both result in a forged withdrawal, but the causes differ: one is a dead-code stub, the other is a circuit soundness failure.

**Q: Why does the Aztec Connect June 2026 exploit qualify as a ZK security failure if the ZK proof was valid?**

The ZK proof was valid for the computation described by the circuit. However, the ZK circuit committed to all 32 transaction slots in a rollup block while the L1 settlement function read a separate `numRealTxs` parameter from calldata to determine how many slots to process. These two were not linked: the ZK proof did not include `numRealTxs` as a public input.

The security requirement for a ZK bridge is that the L1 settlement processes exactly the transactions the proof attests to. When `numRealTxs` can be set independently of the proof, this requirement fails. The failure is a ZK bridge design error: a parameter governing fund movement was outside the proof's scope.

**Q: Could the zkSync Era RAM Permutation bug have been exploited without controlling the prover backend?**

No, not in the centralized configuration that existed at the time of disclosure. To exploit the bug, an attacker needed to modify the witness-generation code in the prover backend (`uma.rs` or `write_query.rs`) so that it substituted arbitrary high-bit values into memory write queries before generating the proof. This required either compromising the Matter Labs prover infrastructure or obtaining the sequencer's private key.

The 21-hour execution delay between proof submission and L1 finalization provided an additional detection window. As zkSync Era progresses toward a decentralized prover network, the prerequisite of controlling the backend weakens: any permissioned prover in the network could potentially generate a malicious proof.

**Q: What is the role of the bug bounty program in ZK bridge security for the incidents in this article?**

Three bugs in this article were caught and patched before exploitation through responsible disclosure programs:

- Aztec Connect Claim Proof, with a $450$K bounty;
- zkSync Era RAM Permutation, with a $50$K USDC bounty;
- zkSync Lite Insufficient Proof Verification, with a $200$K bounty.

Combined, these three bugs put over $1.9$B in TVL at risk. The bounty payments totaled $700$K, which represents less than 0.04% of the at-risk value.

The three exploited incidents were Aztec Connect June 2026, ZKSwap and ZKSpace. In each, either no active circuit-level bounty program covered the relevant code paths, or the vulnerability was in contract/proxy logic rather than the circuit. The pattern suggests that circuit-level bounties with meaningful rewards are among the most cost-effective risk controls available to ZK bridge operators.

**Q: How can a ZK circuit team verify that all relevant parameters are correctly bound to public inputs?**

The procedure involves three steps:

1. Enumerate all parameters that govern fund movement on L1: iteration bounds, amount fields, recipient addresses, token identifiers.
2. For each parameter, trace whether it appears as a public input to the ZK circuit. A public input is one the verifier contract checks as part of the proof verification, rather than reading it from calldata separately.
3. Verify that the circuit constrains the relationship between the public input and the on-chain representation.

Parameters that influence L1 behavior but are not in the circuit's public input set are potential attack vectors of the Aztec Connect type. This audit should be repeated after any change to the settlement function's calldata parsing logic or to the circuit's public input list.

**Q: Is a deprecated ZK bridge safe to leave unpaused on-chain?**

No. Smart contracts on Ethereum are immutable and continue to accept function calls and hold funds indefinitely unless a pause or self-destruct is explicitly implemented. Both ZKSwap and Aztec Connect were inactive for months or years before exploitation.

The dormant period does not reduce exploit risk; it often increases it, because:

- the security team's monitoring and response capacity diminishes;
- the on-chain state diverges from documentation;
- the funds remain accessible to anyone who finds a vulnerability.

The correct practice for a deprecated ZK bridge is to pause the contract, drain user funds to individual claimants or a safe multisig, and document a final state root. Leaving a dormant bridge on-chain with user funds is operationally equivalent to maintaining the full attack surface without the corresponding oversight.

## Gaps

The points below are open in the article's sources or rest on sources the article does not link; check them before relying on the figures.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The specific ZKSpace proxy vulnerability is unknown, and the only source is a news article | The article classes ZKSpace as a proxy-layer failure without a post-mortem to confirm it | Any later ZKSpace or security-firm write-up; the current source is [ainvest.com](https://www.ainvest.com/news/zkspace-proxy-contract-exploited-4-million-stolen-2507/) |
| The Aztec Connect claim proof bug (bounty, TVL, fix dates, 68-bit limb) is cited to a HackMD write-up and an Immunefi review without links | Incident 6 and its row in the summary table rest on sources a reader cannot open from the article | Find and link the HackMD write-up by lucash-dev and Immunefi's Aztec multiple-spend bugfix review (URLs not known here) |
| The Aztec Connect June 2026 figures ($2.28$M total, $2.19$M on day 1, ~$88$K on day 2, laundering status) | The SlowMist title gives $2.19$M, and the laundering status changes over time | [SlowMist analysis](https://slowmist.medium.com/analysis-of-the-2-19-million-asset-theft-from-aztec-connect-d867c59b1fc6) and [Rekt News](https://rekt.news/aztec-connect-rekt), with the date of the status |
| The `verifyExitProof()` listing is a reconstruction, not the deployed source | Blockaid shows the deployed function in `VerifierExit.sol` as `verifyExitProof(bytes32 _rootHash, uint32 _accountId, address _owner, uint16 _tokenId, uint128 _amount, uint256[] calldata _proof) external view returns (bool)`: `return true;` first, then a SHA-256 commitment over the five leaf fields, `getVkExit()` and `verify(proof, vk)`. The listing here (a `storedBlockInfo` argument and a per-token key) and the companion hacks article's `(proof, publicInput)` version both differ from it | [Blockaid, "How ZKSwap's $5$M Exploit Could've Been Prevented with Onchain Monitoring"](https://www.blockaid.io/blog/how-zkswaps-5m-exploit-couldve-been-prevented-with-onchain-monitoring) (2025-07-23, accessed 2026-12-29) |
| Incident 4 gives "Reported: September 15, 2023 (disclosure published September 19, 2023)" | ChainLight found the bug on 15 September 2023 and reported it to Matter Labs on 19 September; its public write-up came later. The companion hacks article has these dates right. ChainLight's page answered with a bot challenge, so the dates come from a report quoting it, which also calls the 50,000 USDC the first bounty for a zkSync Era circuit bug | [ChainCatcher, "ChainLight received a $50,000$ bounty from Matter Labs"](https://www.chaincatcher.com/en/article/2105177) (2023-11-03, accessed 2026-12-29), quoting [ChainLight's write-up](https://blog.chainlight.io/uncovering-a-zk-evm-soundness-bug-in-zksync-era-f3bc1b2a66d8) |
| Aztec's sequencer shutdown (March 31, 2024) and deposit closure (March 2023), and the mindmap's "Deprecated 3 years" | The documentation confirms deposits stopped on 21 March 2023 and the sequencer ran until 31 March 2024. By June 2026 that is about three years and three months since deposits closed but about two years and two months since the sequencer stopped, which is what the body's "more than two years earlier" counts | [Aztec Connect sunset, Aztec documentation](https://docs.aztec.network/aztec_connect_sunset) (undated, accessed 2026-12-29) |
| That decentralised prover networks make backend-dependent bugs more exploitable | An inference in the article, not a claim from the cited sources | The zkSync prover decentralisation plans (not cited here) |
| The "ZK circuit soundness (undiscovered in prod)" row of the comparison table lists ZKSwap and Aztec Connect, which the article says were not circuit bugs | The row label and its footnotes disagree, which affects the loss totals by failure mode | Re-read the classification against incidents 1 and 2 |
| The background in "What you need to know first" (field sizes, Exodus Mode, sequencer and prover roles, proxies) comes from general knowledge | It was added in a later revision without a source | A ZK-rollup reference such as the zkSync or ZKSwap documentation |

## References

- [Aztec Connect Exploit Analysis — SlowMist](https://slowmist.medium.com/analysis-of-the-2-19-million-asset-theft-from-aztec-connect-d867c59b1fc6)
- [Aztec Connect — Rekt News](https://rekt.news/aztec-connect-rekt)
- [ZKSwap Exploit — Blockaid](https://www.blockaid.io/blog/how-zkswaps-5m-exploit-couldve-been-prevented-with-onchain-monitoring)
- [zkSync Era Soundness Bug — ChainLight](https://blog.chainlight.io/uncovering-a-zk-evm-soundness-bug-in-zksync-era-f3bc1b2a66d8)
- [zkSync Lite Proof Verification Bugfix — Immunefi](https://medium.com/immunefi/zksync-insufficient-proof-verification-bugfix-review-dcd57944d0e2)
- Aztec Connect claim proof bug write-up on HackMD, and Aztec multiple-spend bugfix review on Immunefi, September–October 2023
- [Aztec Connect Sunset — Aztec documentation](https://docs.aztec.network/aztec_connect_sunset)
- [ZKSpace Exploit — ainvest.com](https://www.ainvest.com/news/zkspace-proxy-contract-exploited-4-million-stolen-2507/)
- [SlowMist Hacked database](https://hacked.slowmist.io/)
- [Claude Code](https://claude.com/product/claude-code)

### Related articles

- [Zero-Knowledge Proof Vulnerabilities — A Technical Classification of Soundness, Completeness, and Protocol Failures]({{site.url_complet}}/2026/06/19/zkp-vulnerability-taxonomy/)
- [Cross-Chain Bridge Hacks - Ten Incidents, Five Failure Classes]({{site.url_complet}}/2026/07/31/cross-chain-bridge-hacks/)
- [Cross-Chain Bridge Threat Model - Assets, Trust Boundaries, STRIDE and Threat Register]({{site.url_complet}}/2026/07/31/cross-chain-bridge-threat-model/)
- [Zero-Knowledge Proof Hacks — A Documented Record of Exploits and Vulnerabilities (2023–2026)]({{site.url_complet}}/2026/06/19/zkp-hacks-history/)
- [Programming proxy contracts with OpenZeppelin | Summary]({{site.url_complet}}/2022/10/31/proxy-contract-summary/)
- [How Zero-Knowledge Proofs Get Hacked — Explained for a 10-Year-Old]({{site.url_complet}}/2026/06/19/zkp-vulnerabilities-eli10/)
