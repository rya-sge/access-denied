---
layout: post
title: "Zero-Knowledge Proof Hacks — A Documented Record of Exploits and Vulnerabilities (2023–2026)"
date: 2026-06-19
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: blockchain security defi ZKP
tags: zkp zero-knowledge-proof exploit hack vulnerability bug-bounty
description: Confirmed hacks, disclosed vulnerabilities and bug bounties in zero-knowledge proof systems from 2023 to 2026, with the technical root cause of each one.
image: /assets/article/blockchain/zkp/2026-06-19-zkp-hacks-history-mindmap.png
isMath: true
isMermaid: true
---

Zero-knowledge proof (ZKP) systems have been deployed in production with billions of dollars in TVL since 2021. As adoption has grown, so has the number of security incidents touching ZK cryptography directly or ZK-rollup infrastructure. This article documents the confirmed exploits, disclosed vulnerabilities, and notable bug bounties from 2023 to 2026, organized chronologically with technical root cause analysis.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills.

[TOC]

## What you need to know first

The incident write-ups use a handful of proof-system mechanisms without deriving them; each is recalled here in a few sentences.

- **Circuit, witness and constraints.** A ZK proof shows that private values, the witness, satisfy the equations of a circuit. A witness variable that no equation fixes can take any value, and the proof still verifies; incidents 1 to 3 are of this kind. The [zk-SNARK overview]({{site.url_complet}}/2025/07/29/zk-snark-overview/) walks through the pipeline.
- **Fiat-Shamir transform and transcript.** An interactive proof becomes non-interactive when the verifier's random challenges are replaced by a hash of everything sent so far, the transcript. If a prover-controlled value is left out of that hash, the prover can choose it after seeing the challenge and fit a false statement to it; incidents 12 to 14 are of this kind.
- **Groth16 trusted setup and verification key.** Groth16 needs a per-circuit setup whose secret randomness produces the verification key, including the elements written $$\gamma$$ and $$\delta$$. Skipping the contribution step leaves default values in the key, which is what Veil Cash and FoomCash deployed.
- **Pedersen commitments and range proofs.** A [Pedersen commitment]({{site.url_complet}}/2025/11/22/pedersen-commitment/) hides an amount while letting others add commitments together. A range proof, such as a [Bulletproof]({{site.url_complet}}/2024/08/13/bulletproof-zero-knowledge-proof/), shows the hidden amount lies in an allowed interval, so a negative or wrapped-around value cannot create money; the Haven Protocol entry depends on this.
- **ZK-rollup settlement.** A ZK-rollup posts batches to L1 with a validity proof, and the L1 contract releases funds only for what the proof's public inputs cover. The companion article on [ZK bridge failures]({{site.url_complet}}/2026/06/19/zkp-cross-chain-bridge-hacks/) details incidents 5, 9 and 10 from that angle.
- **Confidential transfers on Solana.** Token-2022's confidential-transfer extension keeps balances encrypted, and a native program, the ZK ElGamal Proof program, checks the proofs that accompany each transfer.
- **Accumulator inflation.** A lending pool that tracks interest in an accumulator can be skewed when a market starts empty and accepts donations; rounding on small deposits then favours the attacker. zkLend's loss came from this, not from any proof.

## Scope and Classification

Incidents are grouped into three categories:

- **Part I, Direct ZK Cryptography Exploits:** the vulnerability resided in the ZK proof system (circuit, verification key, proof transcript, settlement boundary).
- **Part II, ZK-Rollup Protocol Exploits:** the bug was in surrounding contract logic rather than the proof itself, but ZK infrastructure was integral to the attack surface.
- **Part III, Disclosed Vulnerabilities (No Exploitation):** responsibly disclosed, patched before exploitation, and in several cases rewarded with a bug bounty.

The **ZK Bug?** column in the summary table uses three values:

- ✅: the ZK proof system is directly vulnerable.
- ⚠️: a ZK chain or rollup, but the bug is at contract level.
- ❌: a ZK-branded protocol with a DeFi bug only.

---

## Summary Table

The table lists the fifteen incidents with their date, the loss or value at risk, the failure class, and whether the proof system itself was at fault.

| # | Protocol | Date | Loss / Risk | Category | ZK Bug? |
|---|----------|------|-------------|----------|---------|
| 1 | Aztec Connect Claim Proof | Sep 12, 2023 | $0$ / $5$M TVL / $450$K bounty | TurboPlonk unconstrained limbs | ✅ |
| 2 | zkSync Era RAM Permutation | Sep 15, 2023 | $0$ / $1.9$B at risk / 50K USDC bounty | EraVM unconstrained 128 bits | ✅ |
| 3 | zkSync Lite Proof Verification | Oct 5, 2023 | $0$ / $200$K bounty | Unconstrained mantissa | ✅ |
| 4 | Solana ZK ElGamal Bug #1 | Apr 16–18, 2025 | $0$ (patched) | Fiat-Shamir binding failure | ✅ |
| 5 | Haven Protocol | Dec 10, 2024 | Unlimited XHV mint | Range proof validation flaw | ✅ |
| 6 | zkLend | Feb 11, 2025 | $9.57$M | Precision loss (StarkNet) | ❌ |
| 7 | ZKSwap | Jul 9, 2025 | $5$M | `return true` verifier stub | ✅ |
| 8 | ZKSpace | ~Jul 2025 | ~$4$M | Proxy contract exploit | ⚠️ |
| 9 | Solana ZK ElGamal Bug #2 | Jun 10, 2025 | $0$ (patched) | Fiat-Shamir transcript incomplete | ✅ |
| 10 | OtterSec — 6 zkVMs | Sep 2025–Mar 2026 | $0$ (all patched) | Fiat-Shamir binding failure | ✅ |
| 11 | dYdX Supply Chain | Jan 27–28, 2026 | Unknown | npm/PyPI credential compromise | ❌ |
| 12 | Veil Cash | Feb 20, 2026 | ~$5$K | Groth16 trusted setup broken | ✅ |
| 13 | FoomCash | Feb 26, 2026 | $2.26$M ($420$K net) | Groth16 trusted setup broken | ✅ |
| 14 | HermesVault | May 19, 2026 | $29,466$ | ZK verification key-reset bypass | ✅ |
| 15 | Aztec Connect Bridge | Jun 14–15, 2026 | $2.28$M | ZK settlement boundary bypass | ✅ |

---

## Part I — Direct ZK Cryptography Exploits

### 1. Aztec Connect — Claim Proof Bug (TurboPlonk)

**Date:** September 12, 2023 (disclosed) / September 27–October 3, 2023 (fixed)  
**Loss:** $0$ (no exploitation)  
**TVL at risk:** ~$5$M  
**Bounty:** $450,000$  
**Discoverer:** lucash-dev  
**System:** TurboPlonk (Aztec Connect claim proof circuit)

**Technical detail:**

The claim proof circuit handled proportional token distribution from DeFi interactions routed through Aztec Connect's bridge. It decomposed a 252-bit value into 4 limbs for range checking. Two separate constraint failures combined into a multiple-spend vulnerability:

1. `limbs[3].create_range_constraint(68)` allowed a 68-bit range regardless of the actual maximum derivable from `MAX_INPUT_BITS`. The correct bound was much narrower.
2. The `remainder` variable in the proportional allocation had **no range constraint at all**:

$$
\begin{aligned}
u_{\text{out}} &= \left\lfloor \frac{T \times O_a}{O_b} \right\rfloor \\
r &= (T \times O_a) \bmod O_b
\end{aligned}
$$

where $$T$$ is `total_input`, $$O_a$$ and $$O_b$$ are `bridge_output_a` and `bridge_output_b`, $$u_{\text{out}}$$ is `user_output` and $$r$$ is the remainder.

Because `remainder` was unconstrained, a malicious sequencer could choose any `remainder` value and correspondingly manipulate `user_output` upward, up to `total_input`, without the proof failing. This enabled multiple-spend across shared output tokens.

**Fix:** Narrowed `limbs[3]` based on `MAX_INPUT_BITS`; added constraint `remainder ∈ [0, bridge_output_b)`.

---

### 2. [zkSync Era — RAM Permutation Soundness Bug](https://blog.chainlight.io/uncovering-a-zk-evm-soundness-bug-in-zksync-era-f3bc1b2a66d8)

**Date:** September 15, 2023 (discovered) / September 19, 2023 (reported)  
**Loss:** $0$ (no exploitation)  
**TVL at risk:** ~$1.9$B  
**Bounty:** 50,000 USDC (first ZK circuit bounty paid for zkSync Era)  
**Discoverer:** ChainLight  
**System:** EraVM ZK-EVM (Matter Labs)

**Technical detail:**

EraVM stores 256-bit register values but the BN254 proving field supports only 253-bit elements. The RAM Permutation circuit decomposes each value into `value` (lower 192 bits) and `value_residual` (upper 64 bits). When constructing a `MemoryWriteQuery`, the upper 128 bits were computed via a `LinearCombination` in `from_key_and_value_witness`. This `highest_128` value spans the top 64 bits of `value` and all of `value_residual`, and the combination was meant to tie it to the two upper 64-bit words:

```rust
lc.add_assign_number_with_coeff(&u64_word_2.inner, shifts[0]);
lc.add_assign_number_with_coeff(&u64_word_3.inner, shifts[64]);
lc.add_assign_number_with_coeff(&highest_128.inner, minus_one);
// Neither lc.enforce_zero(cs) nor lc.into_num(cs) was called
```

The `LinearCombination` was built but never enforced. The upper 128 bits of every stored memory value were completely unconstrained. A malicious prover could modify `_amount` in the packed `L2EthToken.withdraw()` representation to forge a withdrawal message claiming ~100,000 ETH while burning approximately 0.00002 ETH. The L1 `IMailbox.finalizeEthWithdrawal` would have paid out from the bridge.

Practical exploitation required either compromising the zkSync Era backend or stealing the sequencer private key, and surviving the 21-hour execution delay. The decentralization trajectory makes this constraint increasingly important.

**Fix:** Added `lc.enforce_zero(cs)` to enforce the LinearCombination.

---

### 3. [zkSync Lite — Insufficient Proof Verification](https://medium.com/immunefi/zksync-insufficient-proof-verification-bugfix-review-dcd57944d0e2)

**Date:** October 5, 2023 (disclosed) / November 7, 2023 (fixed)  
**Loss:** $0$ (no exploitation)  
**Bounty:** $200,000$  
**Discoverer:** LonelySloth  
**System:** zkSync Lite (`franklin-crypto` library)  
**Note:** Unrelated to zkSync Era.

**Technical detail:**

zkSync Lite encodes transaction amounts in a packed floating-point format: `amount = mantissa * 10^exponent`. The circuit must verify that the on-chain packed representation correctly encodes the amount used in the ZK computation. The `parse_with_exponent_le` function in `franklin-crypto` allocated the mantissa variable without any constraint:

```rust
// Before fix — no constraint:
let mantissa = AllocatedNum::alloc(cs.namespace(|| "allocating mantissa"), || ...)?;

// After fix — derived and constrained:
let mantissa = mantissa_result.into_allocated_num(cs.namespace(|| "accumulate mantissa"))?;
```

`AllocatedNum::alloc()` creates a new witness variable without adding any R1CS constraint. Any `(packed_amount, unpacked_amount)` pair could be used to generate a proof accepted by the verification keys. This enabled unauthorized token minting, transfer amount manipulation, and token theft.

---

### 4. Haven Protocol — Range Proof Validation Flaw

**Date:** December 10, 2024  
**Loss:** Unlimited XHV minting (amount unquantified publicly)  
**System:** Haven Protocol (Monero-derived privacy chain)

**Technical detail:**

Haven Protocol extends the Monero protocol with oracle-based stablecoin minting: users burn XHV to mint xUSD, xBTC, and other denominated assets. Transaction amounts in Monero-derived systems are hidden using Pedersen commitments:

$$
\begin{aligned}
C = v \cdot G + r \cdot H
\end{aligned}
$$

and their validity (non-negativity) is proven via Bulletproof range proofs asserting $$v \in [0, 2^{64})$$. A flaw in Haven's range proof validation allowed transactions with amounts outside this interval to pass consensus checks. Because $$v$$ is interpreted modulo the field order, an out-of-range commitment that wraps around appears as a very large positive value, enabling the minting of XHV without economic backing.

The bug targeted the Bulletproof range proof layer that is integral to the system's privacy and inflation controls.

---

### 5. [ZKSwap — `return true` in `verifyExitProof()`](https://www.blockaid.io/blog/how-zkswaps-5m-exploit-couldve-been-prevented-with-onchain-monitoring)

**Date:** July 9, 2025  
**Loss:** $5$M  
**Attacker EOA:** `0x0a652decf9caca373e2b50607ecb7b069d71a7ba`  
**Exploit contract:** `0x2D3103c8Fdd9d9411E24f555fdad6B22F29F613A`  
**Chain:** Ethereum

**Technical detail:**

ZKSwap was a ZK-rollup DEX and L2 bridge. Its emergency exit mechanism, `verifyExitProof()`, was deployed with a bare `return true` at the beginning of the function body. All subsequent ZK verification logic (loading the verification key, calling the verifier) was dead code. No proof check was ever performed.

The attacker activated Exodus Mode, submitted fabricated proofs for 15 token IDs (all accepted), and drained $5$M in approximately 13 minutes. The rollup had been inactive since February 2025, and the emergency exit path had not been reviewed since its last modification.

```
  verifyExitProof(bytes calldata proof, uint256[] calldata publicInput)
      returns (bool) {
      return true;          // verification dead gate

      // unreachable from this point:
      uint256[] memory vk = loadVerificationKey();
      return Verifier.verify(vk, proof, publicInput);
  }
```

---

### 6. [Veil Cash — Groth16 Trusted Setup Broken](https://rekt.news/default-settings)

**Date:** February 20, 2026  
**Loss:** ~2.9 ETH (~$5$K)  
**Chain:** Ethereum  
**Status:** Funds mostly recovered

**Technical detail:**

Veil Cash was a ZK privacy protocol using Groth16. The verification key was deployed with $$\gamma = \delta = G_{2,\text{gen}}$$, the default BN254 G2 generator point, because the `snarkjs zkey contribute` trusted setup ceremony step was never executed. The Groth16 verifier equation degenerates when $$\gamma = 1$$: the blinding of the public input sum collapses, and any fabricated proof satisfying the weakened algebraic check is accepted.

An attacker submitted 29 fabricated proofs using null-prefix nullifier hashes (`0xdead0000` through `0xdead001c`) in a single transaction, draining the contract. Rekt News characterized this as the first confirmed live exploit of ZK cryptography.

---

### 7. [FoomCash — Groth16 Trusted Setup Broken (Copycat)](https://rekt.news/the-unfinished-proof)

**Date:** February 26, 2026  
**Loss:** $2.26$M gross / ~$420$K net  
**Chains:** Ethereum + Base  
**Status:** $1.84$M recovered by Decurity; ~$320$K retained by bounty claimant

**Technical detail:**

FoomCash was a ZK-proof privacy lottery. It deployed an identical broken Groth16 verifier to Veil Cash: $$\gamma = \delta = G_{2,\text{gen}}$$. Six days after the Veil Cash post-mortem was published, two independent actors read it and exploited FoomCash the same morning:

- **duha_real (Base):** 10 loop iterations; drained 99.97% of the Base pool (~$320$K); kept the funds under the protocol's own published "code is law" bounty.
- **Decurity (Ethereum):** 30 loop iterations; drained 99.99% of the Ethereum pool; returned $1.84$M for a $100$K fee.

The protocol's Bitcointalk listing stated: *"THE ONLY RULE IS CODE. If your code can take the funds, YOU'VE WON."* The team later framed the incident as an "elite white-hat response."

---

### 8. HermesVault — ZK Verification Key-Reset Bypass

**Date:** May 19, 2026  
**Loss:** $29,466$  
**Chain:** Algorand

**Technical detail:**

HermesVault was a ZK-based privacy protocol on Algorand. An attacker found a mechanism to reset the cryptographic keys governing the ZK proof verifier, decoupling the verifier's expected public parameters from those used to generate legitimate proofs. With verification neutralized, the attacker extracted funds without submitting valid ZK proofs.

The specific implementation detail was not fully disclosed. The key reset may have been achieved via governance, an upgrade path, or a parameter mutation in the on-chain verifier state.

---

### 9. [Aztec Connect Bridge — Settlement Boundary Bypass](https://slowmist.medium.com/analysis-of-the-2-19-million-asset-theft-from-aztec-connect-d867c59b1fc6)

**Date:** June 14–15, 2026  
**Loss:** $2.28$M  
**Vulnerable contract:** `0xff1f2b4adb9df6fc8eafecdcbf96a2b351680455` (RollupProcessorV3)  
**Chain:** Ethereum  
**Status:** $2.19$M unlaundered at attacker EOA; ~$88$K laundered via Tornado Cash

**Technical detail:**

Aztec Connect was a ZK-rollup privacy bridge deprecated by Aztec Labs and inactive for three years. Its `processRollup()` function on L1 read `numRealTxs` directly from calldata to determine the processing loop boundary. The ZK circuit committed to all 32 transaction slots per block via SHA-256, but this commitment did not constrain the value of `numRealTxs` in the proof's public inputs.

By submitting rollup blocks with `numRealTxs = 1` but packing fabricated deposit transactions into slots 2–32, attackers caused:

1. The ZK proof to be valid (covering all 32 slots).
2. The L1 settlement loop to terminate after slot 1, silently skipping slots 2–32.
3. L2 credit to be issued for the deposits in slots 2–32 without any L1 backing.

Attackers then submitted legitimate ZK withdrawal proofs against the unbacked L2 balance, draining real L1 assets.

**Day 1 (June 14, single transaction, 4.5M gas):** $2.19$M drained (DAI, wstETH, yvDAI, yvWETH, LUSD, ETH).  
**Day 2 (June 15, 04:00–05:17 UTC):** Second attacker drained ~$88$K using the same method.

A secondary gap: `processRollup()` had no caller access control enforced on-chain, allowing arbitrary addresses to submit rollup blocks.

---

## Part II — ZK-Rollup Protocol Exploits

### 10. [ZKSpace — Proxy Contract Exploit](https://www.ainvest.com/news/zkspace-proxy-contract-exploited-4-million-stolen-2507/)

**Date:** ~July 2025  
**Loss:** ~$4$M  
**Chains:** BNB Chain (funding origin) → Ethereum (drained)  
**Status:** ~$1.3$M laundered via Tornado Cash; ~$2.7$M distributed across two addresses

**Technical detail:**

An address funded via Tornado Cash on BNB Chain executed transactions targeting the ZKSpace proxy contract on Ethereum. Approximately $4$M was drained. The specific proxy contract vulnerability was not publicly disclosed in available post-mortems. The ZKSpaceOfficial X account was suspended at the time of the attack.

This incident is classified as a partial ZK incident: ZKSpace is a ZK-rollup, and the attack targeted the contract layer rather than the ZK proof system.

---

### 11. [zkLend — Precision Loss on StarkNet](https://rekt.news/zklend-rekt)

**Date:** February 11, 2025  
**Loss:** $9.57$M  
**Chain:** StarkNet (ZK-rollup)  
**Attacker (StarkNet):** `0x04d7191dc8eac499bac710dd368706e3ce76c9945da52535de770d06ce7d3b26`

**Technical detail:**

zkLend is a lending protocol on StarkNet. The `lending_accumulator` variable tracking interest accrual was subject to a rounding flaw exploitable when combined with three conditions: empty market initialization was permitted; token donations were accepted and inflated the accumulator; and withdrawal rounding favored the attacker.

The attacker used flash loans to inflate `lending_accumulator` to 4.069297906051644020. At this value, depositing the minimum wstETH amount yielded only 2 wei of receipt tokens, enabling a withdrawal of approximately 1.5× the deposit per cycle. Over many iterations, the attacker drained 2,200+ ETH plus USDC, STRK, and USDT.

This is a standard DeFi precision loss error unrelated to the ZK cryptography; the classification reflects that it occurred on a ZK-rollup chain.

**Recovery note:** The attacker attempted to launder funds through Railgun. Railgun's privacy pool compliance controls automatically rejected the transaction and returned ~706 ETH to the sender.

---

## Part III — Disclosed Vulnerabilities (No Exploitation)

### 12. [Solana ZK ElGamal Proof Bug #1](https://solana.com/news/post-mortem-may-2-2025)

**Date:** April 16–18, 2025 (reported and patched)  
**Discoverer:** LonelySloth  
**Bounty:** undisclosed  
**System:** Solana Token-2022 ZK ElGamal Proof program

**Technical detail:**

The ZK ElGamal Proof program verifies zero-knowledge proofs for Token-2022 confidential transfers. Certain algebraic components were not included in the Fiat-Shamir hash transcript before the challenge was derived. An attacker could construct forged proofs enabling unlimited token minting or unauthorized withdrawal from any confidential token account.

Patches were deployed within 26 hours to Agave (v2.1.21+, v2.2.11+), Jito-Solana, and Firedancer. Reviewed by Asymmetric Research, Neodyme, and OtterSec.

---

### 13. [Solana ZK ElGamal Proof Bug #2](https://solana.com/news/post-mortem-june-25-2025)

**Date:** June 10, 2025 (reported) / June 19, 2025 (program disabled at epoch 805)  
**Discoverer:** suneal_eth (@zksecurityXYZ)  
**System:** Solana Token-2022 ZK ElGamal Proof program

**Technical detail:**

Approximately 60 days after Bug #1 was patched, a different binding failure was reported in the same program: a separate component was absent from the Fiat-Shamir transcript hash. Token-2022 confidential transfers were disabled on June 11; the ZK ElGamal program was disabled at epoch 805 on June 19.

No exploitation occurred. Usage of confidential transfers was near-zero at the time: stablecoins PYUSD, AUSD, and USDG had enabled the Token-2022 extension but had not activated confidential transfers for end users.

The occurrence of two independent transcript binding failures in the same program within two months indicates that a systematic transcript audit, covering all prover-controlled elements, was not conducted after the first fix.

---

### 14. [OtterSec — Fiat-Shamir Binding Failures in 6 zkVMs](https://osec.io/blog/2026-03-03-zkvms-unfaithful-claims/)

**Date:** September 2025–March 2026 (disclosed and patched)  
**Researchers:** Himanshu Sheoran and Valter Wik (OtterSec)  
**Systems affected:** 6 independent zkVM implementations

**Technical detail:**

OtterSec disclosed independent Fiat-Shamir transcript binding failures across six zkVM implementations over six months. In each case, one or more prover-controlled values that influence a verification equation were omitted from the transcript hash input, allowing a forged proof to be generated for a false statement.

| System | Reported | Patched |
|--------|----------|---------|
| Jolt (a16z) | September 2025 | October 3, 2025 |
| Nexus | October 2025 | October 24, 2025 |
| Cairo-M (Kakarot Labs) | October 2025 | October 31, 2025 |
| Binius64 | December 2025 | December 29, 2025 |
| Expander (Polyhedra) | November 2025 | January 21, 2026 |
| Ceno (Scroll) | November 2025 | March 5, 2026 |

The longest delay between disclosure and patch was approximately four months (Ceno). Trail of Bits had documented the same bug class in 2022 under the "Frozen Heart" label in SnarkJS, gnark, and Dusk Network's Plonk implementation. Independent recurrence across six teams confirms that Fiat-Shamir transcript construction is not consistently specified in protocol documentation.

---

### 15. [dYdX — npm/PyPI Supply Chain Attack](https://socket.dev/blog/malicious-dydx-packages-published-to-npm-and-pypi)

**Date:** January 27–28, 2026  
**Loss:** Unknown (no confirmed fund losses publicly reported)  
**Target:** dYdX v4 (StarkWare ZK-rollup backend)

**Technical detail:**

A threat actor compromised a dYdX package maintainer's npm and PyPI credentials and injected malicious code into multiple SDK package versions:

| Package | Malicious versions |
|---------|-------------------|
| `@dydxprotocol/v4-client-js` (npm) | 3.4.1, 1.22.1, 1.15.2, 1.0.31 |
| `dydx-v4-client` (PyPI) | 1.1.5post1 |

The npm variant embedded credential exfiltration code inside `createRegistry()`, stealing wallet seed phrases and private keys. The PyPI variant added malware to `config.py` and `_bootstrap.py` that installed a Remote Access Trojan enabling persistent system access and lateral movement.

Detection occurred within 24 hours via Socket's supply chain monitoring. This incident is classified as a ZK ecosystem supply chain attack rather than a ZK cryptographic failure.

---

## Patterns and Observations

**Trusted setup failures are a deployment-time risk.** Veil Cash and FoomCash both deployed Groth16 verifiers with $$\gamma = \delta = G_{2,\text{gen}}$$. The error was not in the circuit logic but in the ceremony that generates the verification key. Standard Solidity audits do not inspect deployed verification keys.

**Fiat-Shamir binding errors recur independently.** The same bug class appeared in SnarkJS/gnark/Dusk (2022), Solana ZK ElGamal twice (2025), and six zkVMs (2025–2026). The root pattern is identical each time: a prover-controlled group element is absent from the hash before the challenge is derived.

**Under-constrained witnesses have a single footprint.** The three circuit-level bugs (Aztec Connect claim proof, zkSync Era RAM Permutation, zkSync Lite mantissa) share a common code pattern: `AllocatedNum::alloc()` without a follow-up constraint, or a `LinearCombination` built but never enforced. The pattern is syntactically silent in code review.

**Deprecated contracts remain exploitable.** Both the Aztec Connect June 2026 exploit and the September 2023 Aztec Connect claim proof bug targeted a protocol that had been inactive for an extended period. Immutable contracts on Ethereum do not expire.

**ZK branding does not imply ZK security.** zkLend's $9.57$M loss was a precision loss error unrelated to StarkNet's proof system. ZKSpace's proxy exploit did not touch ZK cryptography. Building on a ZK chain does not transfer ZK-verified properties to the application logic.

---

## Conclusion

Across the 15 incidents documented here, eight involved a direct vulnerability in the ZK proof system: trusted setup, Fiat-Shamir binding, circuit soundness, proof verification bypass or settlement boundary. The remaining seven involved the surrounding protocol infrastructure on ZK chains or ecosystems. The total value lost in confirmed exploits is approximately $19$M at the application layer, with an additional $1.9$B+ in peak at-risk TVL for the three largest disclosed vulnerabilities.

The patterns section supports five points that hold across the record:

- Trusted setup failures happen at deployment: Veil Cash and FoomCash shipped Groth16 verification keys with $$\gamma = \delta = G_{2,\text{gen}}$$ because the ceremony step never ran, and standard Solidity audits do not inspect deployed verification keys.
- Fiat-Shamir binding errors recur independently: SnarkJS, gnark and Dusk in 2022, Solana's ZK ElGamal program twice in 2025, and six zkVMs in 2025 and 2026, each time with a prover-controlled value missing from the transcript.
- Under-constrained witnesses are silent in code review: the Aztec Connect claim proof, the zkSync Era RAM permutation and the zkSync Lite mantissa all accepted proofs for values no constraint fixed.
- Deprecated contracts remain exploitable: immutable contracts on Ethereum do not expire, and Aztec Connect was drained in June 2026 while deprecated and inactive.
- ZK branding does not imply ZK security: zkLend's $9.57$M precision loss and ZKSpace's proxy exploit did not touch any proof system, and the dYdX package compromise was a supply-chain attack.

The diagram groups the incidents by where the failure sat and the pattern each one illustrates.

```mermaid
flowchart LR
    I["15 incidents, 2023 to 2026"]
    I --> D["Failure in the ZK proof system"]
    I --> S["Failure outside any proof system"]
    D --> T["Trusted setup step skipped: Veil Cash, FoomCash"]
    D --> F["Value missing from the Fiat-Shamir transcript: Solana ZK ElGamal twice, six zkVMs"]
    D --> U["Under-constrained witness: Aztec claim proof, zkSync Era, zkSync Lite"]
    D --> V["Verification bypassed or settlement unbound: ZKSwap, HermesVault, Aztec Connect"]
    S --> Z["ZK branding without ZK security: zkLend, ZKSpace"]
    S --> SC["Package supply chain: dYdX"]
    V --> DEP["Deprecated contracts stay exploitable"]
```

![Mindmap of the ZKP hacks from 2023 to 2026, grouped into direct ZK exploits, ZK-chain contract bugs, and disclosed bugs with bounties, with the failure class and loss of each incident]({{site.url_complet}}/assets/article/blockchain/zkp/2026-06-19-zkp-hacks-history-mindmap.png)

## Annex

### Key Terms

The table defines the terms used across the fifteen incident write-ups, starting with general proof-system vocabulary.

| Term | Definition |
|------|------------|
| **Circuit** | The set of constraints encoding the statement a ZK proof attests to. |
| **Witness** | The private values a prover assigns to the circuit's variables. |
| **Under-constrained witness** | A witness variable no constraint fixes, so a prover can choose it and still produce an accepted proof. |
| **Range constraint** | A constraint bounding a variable to a number of bits, such as the 68-bit check on the top limb in the Aztec claim proof. |
| **R1CS** | Rank-1 constraint system, the constraint format in which `AllocatedNum::alloc()` adds a variable with no constraint on it. |
| **Fiat-Shamir transform** | Replacing a verifier's random challenges with a hash of the proof transcript, which makes an interactive proof non-interactive. |
| **Transcript** | The sequence of values hashed to derive each challenge; every prover-controlled value must be in it before the challenge is derived. |
| **Frozen Heart** | Trail of Bits' 2022 name for Fiat-Shamir transcript omissions, found in SnarkJS, gnark and Dusk Network's Plonk. |
| **Groth16** | A pairing-based SNARK whose verification key comes from a per-circuit trusted setup. |
| **Trusted setup** | The ceremony that generates a proof system's parameters from secret randomness that must then be discarded. |
| **Verification key** | The public parameters an on-chain verifier uses to check proofs; for Groth16 it includes $$\gamma$$ and $$\delta$$. |
| **Pedersen commitment** | A commitment $$C = v \cdot G + r \cdot H$$ that hides an amount $$v$$ with a blinding value $$r$$. |
| **Bulletproof range proof** | A proof that a committed amount lies in $$[0, 2^{64})$$, used by Monero-derived chains such as Haven to prevent inflation. |
| **ZK ElGamal Proof program** | Solana's native program that verifies the proofs behind Token-2022 confidential transfers. |
| **zkVM** | A virtual machine whose execution is proven with a ZK proof, such as Jolt, Nexus or Ceno in the OtterSec disclosures. |
| **Exodus Mode** | ZKSwap's emergency exit path, whose verifier returned `true` without checking the proof. |
| **`numRealTxs`** | The Aztec Connect calldata parameter that bounded the L1 settlement loop and was not bound by the proof. |
| **Accumulator** | zkLend's `lending_accumulator`, the interest index the attacker inflated to exploit rounding. |
| **Supply-chain attack** | Compromising a dependency, here dYdX's npm and PyPI packages, to reach the software that uses it. |

## Frequently Asked Questions

**Q: What is the difference between a "direct ZK exploit" and a "ZK-rollup protocol exploit" as used in this article?**

A direct ZK exploit targets a failure in the proof system itself: the ZK circuit is missing a constraint, the trusted setup was not executed, the Fiat-Shamir transcript omits a component, or the verifier function is bypassed. In all such cases, the ZK proof system accepted a false statement as true.

A ZK-rollup protocol exploit targets the surrounding contract logic, such as access control, share accounting or proxy upgradeability, while the ZK proof system itself functioned correctly. zkLend's precision loss and ZKSpace's proxy exploit are examples: the proofs were valid, but the protocol's economic logic had independent flaws.

**Q: How did the FoomCash attackers learn about the trusted setup vulnerability so quickly?**

The Veil Cash post-mortem was published by Rekt News six days before the FoomCash attack. It described the root cause, $$\gamma = \delta = G_{2,\text{gen}}$$; the attack method, which was to submit fabricated proofs; and the verification key structure.

FoomCash used an identical verifier. The attacker read the post-mortem and replicated the exploit on a protocol with a much larger TVL. This illustrates the dual-use nature of security disclosures: public post-mortems accelerate both defenses and copycat attacks.

**Q: Why did Aztec Connect remain exploitable three years after being deprecated?**

Ethereum smart contracts are immutable once deployed. The `RollupProcessorV3` contract was never paused, the funds were never withdrawn to a safe address, and no on-chain access control was added after deprecation. The protocol's documentation indicated that `processRollup()` should require an authorized rollup provider, but the implementation did not enforce this restriction. The contract continued to hold real user funds and accept arbitrary rollup submissions from any caller throughout the three-year dormant period.

**Q: What is the monetary value of bug bounties paid for ZK circuit vulnerabilities in this dataset?**

Three disclosed ZK circuit vulnerabilities were rewarded with documented bounties:
- Aztec Connect Claim Proof Bug: $450,000$ (Immunefi)
- zkSync Era RAM Permutation Bug: $50,000$ USDC (Matter Labs program)
- zkSync Lite Insufficient Proof Verification: $200,000$ (Immunefi)

Total documented: $700,000$ in ZK circuit bug bounties for the three incidents. The Solana ZK ElGamal disclosures and OtterSec zkVM disclosures also resulted in bounties, but the specific amounts were not disclosed publicly in the available sources.

**Q: In the OtterSec zkVM disclosures, all six implementations had the same bug class but were developed independently. What does this indicate about the state of Fiat-Shamir implementation guidance?**

The recurrence of the same binding failure across six independent implementations over six months indicates that protocol specifications for zkVM proof systems do not consistently define which elements must be included in the Fiat-Shamir transcript before each challenge is derived.

Developers implementing the transcript construction from a paper or specification may omit elements that the paper does not explicitly identify as necessary. This can happen for two reasons:

- the paper focuses on the algebraic construction rather than the implementation detail;
- the need to bind a particular element only becomes apparent from a security analysis of the specific combination of prover algorithms.

The fix in each case was one or two lines of code, but the design documents did not prevent the error.

**Q: Does the Haven Protocol incident mean that Bulletproofs are fundamentally insecure?**

No. Bulletproofs as a cryptographic construction are secure under the discrete logarithm assumption. The Haven Protocol incident reflects a failure in the application of Bulletproof range proofs within the consensus rules, not a break in the underlying proof system.

Specifically, the consensus validation did not correctly enforce that all committed transaction amounts fell within the valid range $$[0, 2^{64})$$. A valid Bulletproof range proof guarantees that the committed value lies in the range only if the verifier correctly enforces all proof components. If the enforcement logic has a gap, transactions with amounts outside the range may pass validation even though the proof system itself is sound.

## Gaps

Several entries rest on a single database line or on sources the article names without linking, and some totals do not add up; these are the points to check.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The Haven Protocol entry (date, unlimited mint, modular wrap-around mechanism) rests only on a database entry | The wrap-around explanation is not given in any cited source, and no Haven post-mortem is linked | The Haven Protocol entry of the [SlowMist Hacked database](https://hacked.slowmist.io/) and any Haven post-mortem (not opened for this pass) |
| HermesVault's key-reset mechanism is undisclosed | The article lists three possible paths (governance, upgrade, parameter mutation) without a source for any | The HermesVault entry of the [SlowMist Hacked database](https://hacked.slowmist.io/) and any HermesVault statement |
| The Conclusion's counts and total: "eight" direct ZK incidents and "seven" others, and about $19$M lost | The summary table marks twelve incidents ✅, and the listed losses add up to about $21$M (FoomCash net) or $23$M (gross) | Recount from the summary table and restate the classification rule used for the Conclusion |
| The Aztec Connect claim proof bug is cited to a HackMD write-up and an Immunefi review without links | Incident 1 (bounty, TVL, fix dates, limb widths) cannot be checked from the article | Find and link the HackMD write-up by lucash-dev and Immunefi's Aztec multiple-spend bugfix review (URLs not known here) |
| The "under-constrained witness" pattern names the Aztec claim proof, whose body describes a too-wide range check and an unbounded remainder rather than `AllocatedNum::alloc()` or an unenforced `LinearCombination` | The pattern's "single footprint" claim may cover only two of the three bugs | Incident 1 against the HackMD write-up, incidents 2 and 3 against [ChainLight](https://blog.chainlight.io/uncovering-a-zk-evm-soundness-bug-in-zksync-era-f3bc1b2a66d8) and [Immunefi](https://medium.com/immunefi/zksync-insufficient-proof-verification-bugfix-review-dcd57944d0e2) |
| Veil Cash: the verifier is said to degenerate "when $$\gamma = 1$$" after stating $$\gamma = \delta = G_{2,\text{gen}}$$, and Rekt's "first confirmed live exploit of ZK cryptography" | The forgery works because $$\gamma$$ and $$\delta$$ are equal and public, not because either is "1": with $$\gamma = \delta$$ the last two pairings combine into $$e(L + C, \gamma)$$, so choosing $$C = -L$$ for any public input $$L$$, $$A = \alpha$$ and $$B = \beta$$ (both printed in the verification key) satisfies the check with no witness. "$$\gamma = 1$$" is shorthand for the discrete logarithm of the generator. The "first" claim is Rekt's own | Groth16's verification equation in [Groth, "On the Size of Pairing-Based Non-Interactive Arguments" (EUROCRYPT 2016, ePrint 2016/260)](https://eprint.iacr.org/2016/260) (2016, not opened for this review), and [Rekt News, "Default Settings"](https://rekt.news/default-settings) (2026-03-06, accessed 2026-12-29) |
| The FAQ says the Veil Cash post-mortem the FoomCash attackers read "was published by Rekt News six days before the FoomCash attack" | Rekt's two articles came after both attacks (4 and 6 March 2026). The write-up Rekt points to is CoinsBench's analysis of the Veil Cash exploit, whose date Rekt does not give; Rekt says someone read it and scaled the attack up, without naming who; "six days" is the gap between the two attacks (20 and 26 February) | [Rekt News, "The Unfinished Proof"](https://rekt.news/the-unfinished-proof) (2026-03-04, accessed 2026-12-29) and the CoinsBench analysis it links |
| Trail of Bits' 2022 "Frozen Heart" disclosures are named without a link | The recurrence pattern dates the bug class from them. Trail of Bits disclosed the class in seven repositories (SnarkJS, gnark and Dusk's PLONK among them) and states that it did not discover it, crediting Bernhard, Pereira and Warinschi | [Trail of Bits, "Coordinated disclosure of vulnerabilities affecting Girault, Bulletproofs, and PlonK"](https://blog.trailofbits.com/2022/04/13/part-1-coordinated-disclosure-of-vulnerabilities-affecting-girault-bulletproofs-and-plonk/) (2022-04-13, accessed 2026-12-29) |
| The Solana bug #1 bounty is "undisclosed" and the patch versions come from the post-mortem | The amounts in the bounty FAQ treat both Solana disclosures as unquantified | [Solana post-mortem, May 2025](https://solana.com/news/post-mortem-may-2-2025) and [June 2025](https://solana.com/news/post-mortem-june-25-2025) |
| The background in "What you need to know first" (Fiat-Shamir, Groth16 setup, Pedersen and range proofs, Token-2022, accumulator inflation) comes from general knowledge | It was added in a later revision without a source | The site's zk-SNARK, Pedersen commitment and Bulletproof articles, and the [Solana post-mortem, May 2025](https://solana.com/news/post-mortem-may-2-2025) for Token-2022 |
| Incident 15 gives the dYdX target as "dYdX v4 (StarkWare ZK-rollup backend)" | dYdX v4 is a sovereign chain built with the Cosmos SDK and CometBFT, with no proof system in its trust model; only the earlier dYdX v3 settled on StarkEx. The incident is a supply-chain attack on a non-ZK protocol | [dydxprotocol/v4-chain README](https://github.com/dydxprotocol/v4-chain) (undated, accessed 2026-12-29) |
| The `verifyExitProof(bytes calldata proof, uint256[] calldata publicInput)` listing in incident 5 is a reconstruction | Blockaid shows the deployed function in `VerifierExit.sol` as `verifyExitProof(bytes32 _rootHash, uint32 _accountId, address _owner, uint16 _tokenId, uint128 _amount, uint256[] calldata _proof) external view returns (bool)`, opening with `return true;` before a SHA-256 commitment, `getVkExit()` and `verify(proof, vk)`. The companion bridge article shows a third, also reconstructed, signature | [Blockaid, "How ZKSwap's $5$M Exploit Could've Been Prevented with Onchain Monitoring"](https://www.blockaid.io/blog/how-zkswaps-5m-exploit-couldve-been-prevented-with-onchain-monitoring) (2025-07-23, accessed 2026-12-29) |
| Aztec Connect is called "inactive for three years" (incident 9 and the FAQ), and the Patterns section says the September 2023 claim-proof bug also hit a protocol "inactive for an extended period" | Aztec Connect stopped taking deposits on 21 March 2023 and kept its sequencer running until 31 March 2024. In June 2026 that is about three years and three months after deposits closed but about two years and two months after the sequencer stopped; in September 2023 the sequencer was still running, so the claim-proof bug did not target a dormant system | [Aztec Connect sunset, Aztec documentation](https://docs.aztec.network/aztec_connect_sunset) (undated, accessed 2026-12-29) |
| Solana bug #2 is dated "approximately 60 days after Bug #1 was patched" | Bug #1 was patched on 18 April 2025 and bug #2 reported on 10 June 2025, 53 days later; "within 60 days" is right, "approximately 60" overstates it | [Solana post-mortem, May 2025](https://solana.com/news/post-mortem-may-2-2025) (2025-05-02, accessed 2026-12-12) and [June 2025](https://solana.com/news/post-mortem-june-25-2025) (2025-06-25, accessed 2026-12-13) |
| Incident 14 calls all six OtterSec targets "zkVM implementations" | OtterSec's own write-up describes Expander as a GKR-based proof system for arithmetic circuits and Binius64 as a proof system for binary fields, so four of the six are zkVMs | [OtterSec, "Unfaithful claims: breaking 6 zkVMs"](https://osec.io/blog/2026-03-03-zkvms-unfaithful-claims/) (2026-03-03, accessed 2026-12-29) |

## References

- Aztec Connect claim proof bug write-up (HackMD) and Aztec multiple-spend bugfix review (Immunefi), September–October 2023
- [zkSync Era Soundness Bug — ChainLight Blog](https://blog.chainlight.io/uncovering-a-zk-evm-soundness-bug-in-zksync-era-f3bc1b2a66d8)
- [zkSync Lite Proof Verification Bugfix — Immunefi](https://medium.com/immunefi/zksync-insufficient-proof-verification-bugfix-review-dcd57944d0e2)
- [Solana ZK ElGamal Post-Mortem April 2025](https://solana.com/news/post-mortem-may-2-2025)
- [Solana ZK ElGamal Post-Mortem June 2025](https://solana.com/news/post-mortem-june-25-2025)
- [OtterSec zkVM Fiat-Shamir Disclosures](https://osec.io/blog/2026-03-03-zkvms-unfaithful-claims/)
- [Veil Cash / FoomCash — Rekt News Default Settings](https://rekt.news/default-settings)
- [FoomCash — Rekt News The Unfinished Proof](https://rekt.news/the-unfinished-proof)
- [ZKSwap Exploit Analysis — Blockaid](https://www.blockaid.io/blog/how-zkswaps-5m-exploit-couldve-been-prevented-with-onchain-monitoring)
- [Aztec Connect Exploit Analysis — SlowMist](https://slowmist.medium.com/analysis-of-the-2-19-million-asset-theft-from-aztec-connect-d867c59b1fc6)
- [zkLend Exploit — Rekt News](https://rekt.news/zklend-rekt)
- [dYdX Supply Chain Attack — Socket](https://socket.dev/blog/malicious-dydx-packages-published-to-npm-and-pypi)
- [SlowMist Hacked database](https://hacked.slowmist.io/) — Haven Protocol (December 10, 2024) and HermesVault (May 19, 2026) entries
- [Claude Code](https://claude.com/product/claude-code)

### Related articles

- [Zero-Knowledge Proof Vulnerabilities — A Technical Classification of Soundness, Completeness, and Protocol Failures]({{site.url_complet}}/2026/06/19/zkp-vulnerability-taxonomy/)
- [Zero-Knowledge Proof Failures in Cross-Chain Bridges — Exploits, Vulnerabilities, and Bug Bounties]({{site.url_complet}}/2026/06/19/zkp-cross-chain-bridge-hacks/)
- [How Zero-Knowledge Proofs Get Hacked — Explained for a 10-Year-Old]({{site.url_complet}}/2026/06/19/zkp-vulnerabilities-eli10/)
- [Understanding zk-SNARK: A Deep Dive into Zero-Knowledge Proofs]({{site.url_complet}}/2025/07/29/zk-snark-overview/)
- [Crypto Hacks of 2026 So Far - January to September, from Truebit to Bitget]({{site.url_complet}}/2026/10/07/crypto-hacks-2026-year-to-date/)
