---
layout: post
title: ERC-20 Implementation Comparison — OpenZeppelin, Solady, and Solarity Solidity Library
date: 2026-02-13
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: blockchain solidity defi
tags: erc20 openzeppelin solady solidity-lib smart-contracts gas-optimization
description: How the ERC-20 bases of OpenZeppelin v5.5.0, Solady v0.1.26 and Solarity solidity-lib v3.3.2 differ in checks, gas, Permit2, hooks and audit history.
image: /assets/article/blockchain/ethereum/solidity/erc20-lib-mindmap.png
isMath: false
isMermaid: true
---

This article provides a formal comparison of ERC-20 token implementations across three Solidity libraries: **OpenZeppelin Contracts v5.5.0**, **Solady v0.1.26**, and **Solarity Solidity Library v3.3.2** (solidity-lib). The analysis evaluates feature sets, gas consumption, architectural choices, developer experience, and selection criteria for production deployment.

> This article was produced with the assistance of [Cursor](https://cursor.com/) and custom skills.

[TOC]

## What you need to know first

The comparison assumes the reader knows the ERC-20 interface (balances, `approve`, `transferFrom`) and Solidity; the mechanisms below are used without being derived.

- **Storage slots of a mapping.** Solidity stores the value of `mapping[key]` at a slot computed as `keccak256` of the key and the mapping's declared slot. OpenZeppelin lets the compiler do this; Solady computes the slot itself in assembly from a constant seed.
- **Inline assembly (Yul).** Code in an `assembly` block bypasses the compiler's safety checks, such as overflow checks on arithmetic, which saves gas and moves the burden of correctness to the author and the auditor. Solady's token code is written this way.
- **EIP-2612 permit.** A permit is an approval given by an off-chain signature instead of an `approve` transaction: the token checks an EIP-712 signature over the owner, spender, value, nonce and deadline, then sets the allowance. OpenZeppelin ships it as an extension, Solady in the base contract.
- **Permit2.** [Permit2](https://github.com/Uniswap/permit2) is a Uniswap contract that holds token allowances on behalf of users and grants them to applications through signatures. A user normally approves Permit2 once per token; Solady's ERC-20 grants Permit2 an infinite allowance from the start unless the token overrides `_givePermit2InfiniteAllowance()`.
- **Meta-transactions and ERC-2771.** In an ERC-2771 setup a trusted forwarder relays a user's signed call and appends the user's address to the calldata. A contract that reads the sender through `_msgSender()` instead of `msg.sender`, as OpenZeppelin's `Context` does, sees the user rather than the forwarder.
- **Proxies and storage layout.** An upgradeable token keeps its state in a proxy and its logic in an implementation that can be replaced; a new implementation must keep the storage layout of the old one, or values are read from the wrong slots. The site's [proxy contracts summary]({{site.url_complet}}/2022/10/31/proxy-contract-summary/) covers storage collisions.

## Scope and Methodology

The versions compared in this article are:

| Library | Version | Commit |
|---------|---------|--------|
| OpenZeppelin Contracts | v5.5.0 | `fcbae539` |
| Solady | v0.1.26 | `acd959aa` |
| Solarity solidity-lib | v3.3.2 | `783a334b` |

Note: Solarity solidity-lib declares `solady: 0.1.24` in its `package.json`. Across the 16 commits between Solady v0.1.24 and v0.1.26, the ERC-20 contract `src/tokens/ERC20.sol` has **zero changes**. The only token-adjacent change is a new `safeMoveETH` function added to `SafeTransferLib.sol`. All ERC-20 analysis below applies identically to both versions.

The comparison focuses on the core ERC-20 base contracts and their extensions. Solarity solidity-lib does not implement a standalone ERC-20; it depends on OpenZeppelin for token contracts and uses Solady for complementary utilities. The analysis therefore treats solidity-lib as a higher-level library that builds on OpenZeppelin’s ERC-20.

## 1. Architecture Overview

### 1.1 OpenZeppelin Contracts

OpenZeppelin’s ERC-20 uses a modular, inheritance-based design:

```solidity
abstract contract ERC20 is Context, IERC20, IERC20Metadata, IERC20Errors {
    mapping(address account => uint256) private _balances;
    mapping(address account => mapping(address spender => uint256)) private _allowances;
    uint256 private _totalSupply;
    string private _name;
    string private _symbol;
    // ...
}
```

**Design principles:**

- **Context integration**: `_msgSender()` enables meta-transactions and forwarders (e.g. ERC-2771) without altering core logic.
- **Central `_update` hook**: A single internal function handles minting, burning, and transfers. Customizations (fees, hooks) are implemented by overriding `_update`.
- **Standard storage**: Uses Solidity mappings for balances, allowances, and total supply.

### 1.2 Solady

Solady’s ERC-20 is built for low gas usage with a single-contract design:

```solidity
abstract contract ERC20 {
    // Named storage slots via keccak256 seeds
    uint256 private constant _TOTAL_SUPPLY_SLOT = 0x05345cdf77eb68f44c;
    uint256 private constant _BALANCE_SLOT_SEED = 0x87a211a2;
    uint256 private constant _ALLOWANCE_SLOT_SEED = 0x7f5e9f20;
    uint256 private constant _NONCES_SLOT_SEED = 0x38377508;
    // Metadata: abstract, implemented by inheritors
    function name() public view virtual returns (string memory);
    function symbol() public view virtual returns (string memory);
    // ...
}
```

**Design principles:**

- **Named storage slots**: Deterministic slot derivation via constants and `keccak256`, reducing storage layout clashes in proxies.
- **Inline assembly**: Core logic uses Yul for manual optimization.
- **EIP-2612 built-in**: Permit and nonces are part of the base contract.
- **Permit2 integration**: `_givePermit2InfiniteAllowance()` returns `true` by default, granting infinite allowance to Uniswap Permit2.

### 1.3 Solarity Solidity Library

Solidity-lib does not define its own ERC-20 base. It imports OpenZeppelin’s ERC-20 for tokens and uses Solady for non-token utilities:

```solidity
// contracts/mock/tokens/ERC20Mock.sol
import {ERC20} from "@openzeppelin/contracts/token/ERC20/ERC20.sol";

contract ERC20Mock is ERC20 {
    // ...
}
```

Solady is used for `LibBit`, `LibBytes`, `ERC7821`, and related utilities, not for ERC-20. The token strategy is: **OpenZeppelin for core ERC-20; Solady for auxiliary components**.

## 2. Feature Comparison

The table lists the main ERC-20 features and how each library provides them; "via OpenZeppelin" means Solidity-lib relies on the OpenZeppelin contract.

| Feature | OpenZeppelin | Solady | Solidity-lib |
|---------|--------------|--------|--------------|
| ERC-20 core | ✓ | ✓ | via OpenZeppelin |
| EIP-2612 (Permit) | extension (ERC20Permit) | built-in | via OpenZeppelin |
| Zero address checks | ✓ | ✗ (for gas) | inherits OZ |
| Meta-transaction support | Context | ✗ | via OZ |
| Permit2 integration | ✗ | ✓ (default) | ✗ |
| ERC-6093 custom errors | ✓ | ✓ (different set) | via OZ |
| Safe transfer utility | SafeERC20 | SafeTransferLib | uses SafeERC20 |
| Extensions | Many | Fewer | relies on OZ |

### 2.1 OpenZeppelin Extensions

OpenZeppelin provides a large set of optional extensions:

- **ERC20Permit** — EIP-2612 gasless approvals
- **ERC20Burnable** — Self-burn
- **ERC20Capped** — Supply cap
- **ERC20Pausable** — Pausability
- **ERC20Votes** — Governance and delegation
- **ERC20Wrapper** — Wrapped underlying asset
- **ERC20FlashMint** — ERC-3156 flash loans
- **ERC4626** — Tokenized vaults
- **ERC1363** — Transfer/approval callbacks
- **SafeERC20** — Safe interaction with non-compliant tokens

### 2.2 Solady Extensions

Solady’s token ecosystem includes:

- **ERC20** — Base + EIP-2612
- **ERC20Votes** — ERC-5805 / ERC-6372 voting
- **ERC4626** — Vault standard
- **WETH** — Wrapped Ether

Permit2 infinite allowance is built into the base ERC-20 and can be disabled via `_givePermit2InfiniteAllowance()`.

### 2.3 Solidity-lib Token Usage

Solidity-lib does not redefine ERC-20. It uses OpenZeppelin tokens within domain-specific modules:

- **ERC20Handler** — Bridge handler for cross-chain ERC-20
- **AStaking** — Uses `IERC20` + `SafeERC20`
- **AVesting** — Vesting schedules for ERC-20
- **DecimalsConverter** — Works with arbitrary ERC-20 decimals

All depend on OpenZeppelin’s `ERC20`, `IERC20`, and `SafeERC20`.

A concrete example from `ERC20Handler`:

```solidity
// solidity-lib — ERC20Handler._dispatch
IERC20Crosschain erc20_ = IERC20Crosschain(dispatch_.token);
if (dispatch_.operationType == ERC20BridgingType.Wrapped) {
    erc20_.crosschainBurn(msg.sender, dispatch_.amount);
} else {
    erc20_.safeTransferFrom(msg.sender, address(this), dispatch_.amount);
}
```

And from `DecimalsConverter`, which normalizes amounts to 18 decimals:

```solidity
// solidity-lib — DecimalsConverter
function to18(uint256 amount_, address token_) internal view returns (uint256) {
    return convert(amount_, ERC20(token_).decimals(), 18);
}
```

## 3. Gas Efficiency

### 3.1 Storage and Access Patterns

**OpenZeppelin** uses standard Solidity mappings. The compiler manages storage layout; no manual slot arithmetic is performed.

```solidity
// OpenZeppelin — standard Solidity storage
mapping(address account => uint256) private _balances;
mapping(address account => mapping(address spender => uint256)) private _allowances;
uint256 private _totalSupply;
```

**Solady** derives storage slots from constants and `keccak256` at the assembly level, bypassing the compiler's storage layout entirely:

```solidity
// Solady — manual slot computation in assembly
assembly {
    mstore(0x0c, _BALANCE_SLOT_SEED) // 0x87a211a2
    mstore(0x00, owner)
    result := sload(keccak256(0x0c, 0x20))
}
```

This approach avoids overhead from Solidity's ABI encoding of mapping keys and produces fewer opcodes per storage access.

### 3.2 Approximate Gas Comparison

Gas benchmarks published by the [Conflux documentation](https://doc.confluxnetwork.org/docs/general/build/smart-contracts/gas-optimization/oz-alternatives) compare OpenZeppelin, Solmate, and Solady on identical ERC-20 operations:

| Operation | OpenZeppelin | Solmate | Solady | OZ vs Solady |
|-----------|--------------|---------|--------|--------------|
| Deploy | ~1,500,000 | ~750,000 | ~500,000 | ~66% cheaper |
| transfer | ~51,000 | ~44,000 | ~40,000 | ~22% cheaper |
| approve | ~46,000 | ~44,000 | ~40,000 | ~13% cheaper |
| transferFrom | ~60,000 | ~54,000 | ~50,000 | ~17% cheaper |

A separate [ERC-20 benchmark repository](https://github.com/eugenioclrc/erc20-benchmark) by eugenioclrc measures runtime gas (excluding deployment) more precisely across OpenZeppelin, Solmate, Yul, and Huff:

| Operation | OpenZeppelin | Solmate | Yul | Huff |
|-----------|--------------|---------|-----|------|
| approve | 30,913 | 30,755 | 30,520 | 30,038 |
| transfer | 26,845 | 26,675 | 26,273 | 25,865 |
| transferFrom | 30,106 | 27,876 | 27,077 | 26,668 |
| mint | 52,782 | 52,669 | 52,292 | 51,649 |

Solady sits between Solmate and pure Yul in runtime gas. The deployment cost gap is the most significant: Solady’s assembly-heavy bytecode is roughly one-third the size of OpenZeppelin’s, producing a ~66% deployment savings.

Exact numbers depend on the compiler version, the optimizer settings and whether the `via-ir` pipeline is enabled.

### 3.3 OpenZeppelin Gas Optimizations

OpenZeppelin v5 is not naive about gas. It applies several targeted optimizations:

**1. Approval event suppression in `_approve`**: A `bool emitEvent` flag allows `_spendAllowance` to skip the `Approval` event during `transferFrom`, saving log gas:

```solidity
// OpenZeppelin — _approve with emitEvent flag
function _approve(address owner, address spender, uint256 value, bool emitEvent) internal virtual {
    _allowances[owner][spender] = value;
    if (emitEvent) {
        emit Approval(owner, spender, value);
    }
}
```

**2. Infinite allowance optimization**: `_spendAllowance` skips the storage write when allowance is `type(uint256).max`:

```solidity
function _spendAllowance(address owner, address spender, uint256 value) internal virtual {
    uint256 currentAllowance = allowance(owner, spender);
    if (currentAllowance < type(uint256).max) {
        // Only write to storage if allowance is not infinite
        _approve(owner, spender, currentAllowance - value, false);
    }
}
```

**3. `unchecked` blocks** where overflow/underflow are provably safe (e.g. balance subtraction after a bounds check).

**4. Custom errors (ERC-6093)** instead of string reverts, saving deployment and runtime gas.

### 3.4 Solady Gas Techniques

Solady's `transfer` function illustrates its assembly approach. No zero-address checks, no `Context._msgSender()` indirection, and no Solidity-level overflow protection. Events are emitted with precomputed topic signatures:

```solidity
// Solady — transfer (simplified from source)
function transfer(address to, uint256 amount) public virtual returns (bool) {
    _beforeTokenTransfer(msg.sender, to, amount);
    assembly {
        mstore(0x0c, _BALANCE_SLOT_SEED)
        mstore(0x00, caller())
        let fromBalanceSlot := keccak256(0x0c, 0x20)
        let fromBalance := sload(fromBalanceSlot)
        if gt(amount, fromBalance) {
            mstore(0x00, 0xf4d678b8) // InsufficientBalance()
            revert(0x1c, 0x04)
        }
        sstore(fromBalanceSlot, sub(fromBalance, amount))
        mstore(0x00, to)
        let toBalanceSlot := keccak256(0x0c, 0x20)
        sstore(toBalanceSlot, add(sload(toBalanceSlot), amount))
        mstore(0x20, amount)
        log3(0x20, 0x20, _TRANSFER_EVENT_SIGNATURE, caller(), shr(96, mload(0x0c)))
    }
    _afterTokenTransfer(msg.sender, to, amount);
    return true;
}
```

Every unnecessary opcode is removed.

## 4. Security and Validation

### 4.1 Zero Address Handling

**OpenZeppelin**: Reverts on `transfer` / `transferFrom` when `from` or `to` is `address(0)`.

**Solady**: Explicitly skips these checks for gas. The ERC-20 spec permits transfers to/from the zero address (e.g. mint/burn via `address(0)`); Solady leaves validation to overrides if desired.

### 4.2 Custom Errors

**OpenZeppelin** (IERC20Errors):

- `ERC20InsufficientBalance`, `ERC20InvalidSender`, `ERC20InvalidReceiver`, `ERC20InsufficientAllowance`, `ERC20InvalidApprover`, `ERC20InvalidSpender`

**Solady**:

- `TotalSupplyOverflow`, `AllowanceOverflow`, `AllowanceUnderflow`, `InsufficientBalance`, `InsufficientAllowance`, `InvalidPermit`, `PermitExpired`, `Permit2AllowanceIsFixedAtInfinity`

Both provide structured error handling for off-chain tooling.

### 4.3 Audit History

**OpenZeppelin**: Has one of the most extensive audit histories in the Solidity ecosystem. Multiple audits by independent firms are published for each major version (v4.9, v5.0, v5.1, v5.2, v5.3, v5.4). The library is used in production by the majority of ERC-20 tokens deployed on mainnet.

**Solady**: Has three published audit reports in its repository:

- **Cantina Solady Report** — Cantina’s inaugural public goods security review (June 2023). The scope covered 8 core libraries: `ERC1967Factory`, `ERC20`, `ERC721`, `ERC1155`, `LibClone`, `MerkleProofLib`, `SignatureCheckerLib`, and `ECDSA`. The review was conducted by 2 Lead Security Researchers and 1 Junior Researcher over 3 weeks ([source](https://cantina.xyz/blog/cantinas-inaugural-project-a-security-review-of-solady)).
- **Cantina-Spearbit-Coinbase Solady Report** — A joint review with Spearbit, sponsored by Coinbase.
- **Ackee Blockchain Solady Report** — An additional independent review by Ackee Blockchain.

However, Solady’s **Permit2 integration**, the `_givePermit2InfiniteAllowance` feature and its related logic in the base ERC-20, was flagged as a concern in a public decision tracked by the Optimism team. In October 2024, Optimism opened [Issue #12573](https://github.com/ethereum-optimism/optimism/issues/12573) titled *“Track Decision: Solady vs OpenZeppelin for SuperchainERC20 Implementation”* to evaluate whether to use Solady or OpenZeppelin for their SuperchainERC20 contract. The issue states:

> *“The current PR includes a new version of Solady with Permit2 support, which hasn’t been audited yet. After discussing this with @maurelian and @mds1 it has been decided that is acceptable for the devnet phase, but we should revisit the decision before moving to testnet.”*

Action items included:
- Revisiting the Solady vs OZ decision between devnet and testnet phases.
- Ensuring auditors have sufficient experience with assembly if the Solady implementation is included in an audit scope.
- Planning for a potential switch to OZ, which would introduce a “noisy diff”.

The issue was closed on March 18, 2025, with the comment “the decision has been made.” Optimism proceeded with Solady for the SuperchainERC20 production deployment.

**Solidity-lib**: Has published audit reports (e.g. Zero_Cool_Nexus, November 2025). Its token logic is entirely OpenZeppelin-based, so it inherits OpenZeppelin’s audit coverage for the ERC-20 layer.

## 5. Safe Transfer Utilities: SafeERC20 vs SafeTransferLib

Both OpenZeppelin and Solady provide libraries for safely interacting with external ERC-20 tokens that may not follow the standard (e.g. USDT which returns no value).

### 5.1 OpenZeppelin SafeERC20

OpenZeppelin's `SafeERC20` is a Solidity library that wraps `IERC20` calls and handles tokens that return no data:

```solidity
// OpenZeppelin SafeERC20 — handles missing return values
library SafeERC20 {
    function safeTransfer(IERC20 token, address to, uint256 value) internal {
        // Uses assembly to check: call succeeded + (return is true OR returndata is empty + has code)
    }
    function forceApprove(IERC20 token, address spender, uint256 value) internal {
        // Tries approve; if it fails, resets to 0 then retries (for USDT-like tokens)
    }
}
```

Notable features:
- `forceApprove` handles tokens like USDT that require resetting to zero before changing allowance.
- `trySafeTransfer` / `trySafeTransferFrom` variants return `bool` instead of reverting.
- `transferAndCallRelaxed` integrates ERC-1363 callbacks with a fallback to plain transfer for EOAs.

### 5.2 Solady SafeTransferLib

Solady's `SafeTransferLib` covers both ETH and ERC-20 operations, entirely in assembly:

```solidity
// Solady SafeTransferLib — includes ETH + ERC20 + Permit2
library SafeTransferLib {
    function safeTransferFrom(address token, address from, address to, uint256 amount) internal { ... }
    function safeTransfer(address token, address to, uint256 amount) internal { ... }
    function safeApprove(address token, address to, uint256 amount) internal { ... }
    // Also: permit2TransferFrom, forceSafeTransferETH, etc.
}
```

Notable differences:
- Uses `address` for the token parameter (not `IERC20`), accepting raw addresses.
- Includes ETH transfer utilities with configurable gas stipends and DoS protection (`forceSafeTransferETH`).
- Built-in Permit2 helpers (`permit2TransferFrom`, `permit2Approve`, `permit2Lockdown`).
- Defines constants for `WETH9`, `DAI_DOMAIN_SEPARATOR`, and `PERMIT2`.

### 5.3 Solidity-lib Usage

Solidity-lib always uses OpenZeppelin's `SafeERC20`:

```solidity
// solidity-lib — AStaking.sol
import {SafeERC20} from "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";
using SafeERC20 for IERC20;
// ...
IERC20($.sharesToken).safeTransferFrom(user_, address(this), amount_);
```

## 6. Extensibility and Hooks

### 6.1 OpenZeppelin: The `_update` Pattern

OpenZeppelin v5 uses a single central `_update` function as the primary extension point. `_mint`, `_burn` and `_transfer` all delegate to it:

```solidity
// OpenZeppelin — _transfer delegates to _update
function _transfer(address from, address to, uint256 value) internal {
    if (from == address(0)) revert ERC20InvalidSender(address(0));
    if (to == address(0)) revert ERC20InvalidReceiver(address(0));
    _update(from, to, value);
}

function _mint(address account, uint256 value) internal {
    if (account == address(0)) revert ERC20InvalidReceiver(address(0));
    _update(address(0), account, value);
}
```

Extensions override `_update`. For example, `ERC20Pausable` adds a `whenNotPaused` modifier:

```solidity
// OpenZeppelin — ERC20Pausable overrides _update
abstract contract ERC20Pausable is ERC20, Pausable {
    function _update(address from, address to, uint256 value) internal virtual override whenNotPaused {
        super._update(from, to, value);
    }
}
```

Similarly, `ERC20Burnable` simply exposes `_burn` publicly without needing to modify hooks at all:

```solidity
// OpenZeppelin — ERC20Burnable
function burn(uint256 value) public virtual {
    _burn(_msgSender(), value);
}

function burnFrom(address account, uint256 value) public virtual {
    _spendAllowance(account, _msgSender(), value);
    _burn(account, value);
}
```

This centralised `_update` design ensures any extension (pausable, capped, votes) can compose cleanly by calling `super._update(...)`.

### 6.2 Solady: Before/After Hooks

Solady uses explicit before/after hooks:

```solidity
// Solady — hooks called in transfer, mint, burn
function _beforeTokenTransfer(address from, address to, uint256 amount) internal virtual {}
function _afterTokenTransfer(address from, address to, uint256 amount) internal virtual {}
```

**Caveat**: Solady's code is heavily inlined for performance: the two public transfer functions and the internal mint and burn functions each contain their own assembly block. Overriding `_transfer` does *not* affect the code path taken by `transfer`, since `transfer` does not call `_transfer` and has its own inlined implementation. The hooks are the safe extension points.

### 6.3 Solady Permit Optimization

For EIP-2612, Solady exposes a performance hook:

```solidity
function _constantNameHash() internal view virtual returns (bytes32 result) {}
```

If the token name is immutable, overriding this to return `keccak256(bytes(name()))` avoids recomputing the hash in `permit` and `DOMAIN_SEPARATOR`, saving gas on every gasless approval.

## 7. User-Friendliness and Ecosystem

### 7.1 Documentation and Examples

- **OpenZeppelin**: Extensive docs, wizard, upgrade guides, and governance examples.
- **Solady**: Terse, developer-focused docs; assumes familiarity with assembly and storage.
- **Solidity-lib**: Documentation for higher-level patterns (staking, vesting, bridge); token usage is standard OpenZeppelin.

### 7.2 Upgradeability

- **OpenZeppelin**: Storage layout is compatible with proxy patterns; upgradeable contracts (e.g. `ERC20Upgradeable`) are available.
- **Solady**: Named storage slots reduce layout collisions in proxy setups.
- **Solidity-lib**: Uses `ERC20Upgradeable` for upgradeable tokens.

### 7.3 Tooling and Integration

- **OpenZeppelin**: Broad support in Hardhat, Foundry, Etherscan, and third-party tools.
- **Solady**: Well-integrated with Foundry and modern toolchains.
- **Solidity-lib**: Integrates with both (`@openzeppelin/contracts` 5.4.0, `solady` 0.1.24).

## 8. Selection Criteria Summary

The table condenses the previous sections into one rating per selection criterion, using the article's own qualitative grades.

| Criterion | OpenZeppelin | Solady | Solidity-lib |
|-----------|--------------|--------|--------------|
| **Gas sensitivity** | Good | Best | depends on OZ |
| **Safety checks** | Strict | Minimal (configurable) | inherits OZ |
| **Extensions** | Most | Moderate | via OZ |
| **Permit2** | No | Yes (default) | No |
| **Meta-tx / Context** | Yes | No | via OZ |
| **Readability** | High | Lower (assembly) | high |
| **Proxy-friendly** | Yes | Yes (slot-based) | via OZ |
| **Audit history** | Very strong | Strong | Via OZ + own audits |

## 9. Recommendations

**Choose OpenZeppelin when:**

- You need full validation, meta-transactions, or a rich set of extensions.
- Maximum audit coverage and ecosystem support matter.
- Readability and maintainability are priorities over marginal gas savings.

**Choose Solady when:**

- Gas cost is critical (e.g. high-volume transfers, token deployments).
- Permit2 integration is desired by default.
- You are comfortable with assembly and named storage patterns.

**Use Solidity-lib when:**

- You are building staking, vesting, bridging, registries, or similar patterns that already depend on it.
- You want to use OpenZeppelin’s ERC-20 within a larger framework and benefit from Solady utilities elsewhere.

## Conclusion

The three libraries follow different philosophies, and the right choice depends on gas targets, risk tolerance, required extensions, and integration needs such as Permit2 or meta-transactions.

- **OpenZeppelin** favors safety, modularity, and a broad ecosystem: zero-address checks, `Context` for meta-transactions, a single `_update` hook that every extension overrides, a large set of extensions, and `SafeERC20` for non-compliant tokens. It still applies targeted gas optimizations, such as skipping the storage write for an infinite allowance.
- **Solady** favors gas optimization and modern integrations: assembly with named storage slots, EIP-2612 in the base contract and an infinite Permit2 allowance by default. In the Conflux benchmark it is about 66% cheaper to deploy and 13% to 22% cheaper per operation than OpenZeppelin. It skips zero-address checks, and because `transfer` does not call `_transfer`, its before and after hooks are the safe extension points.
- **Solidity-lib** focuses on application-level patterns (bridge handler, staking, vesting, decimals conversion) and builds on OpenZeppelin's ERC-20 and `SafeERC20` for tokens, with Solady for other utilities.
- **Audit history** differs: OpenZeppelin publishes several audits per major version, Solady has three published reports, and its Permit2 support was unaudited when Optimism tracked its Solady-versus-OpenZeppelin decision in October 2024.
- **Combining** the libraries is possible: Solidity-lib's use of OpenZeppelin for ERC-20 and Solady for utilities demonstrates that approach.

The diagram summarises the choice: each project priority leads to the library that serves it and to what that library costs.

```mermaid
flowchart LR
    Q["Which ERC-20 base?"]
    Q --> P1["Full validation, meta-transactions, many extensions"]
    Q --> P2["Lowest gas cost, Permit2 by default"]
    Q --> P3["Staking, vesting or bridge modules"]
    P1 --> OZ["OpenZeppelin: _update hook, Context, SafeERC20"]
    P2 --> SO["Solady: assembly, named slots, about 66% cheaper deployment"]
    P3 --> SL["Solidity-lib: OpenZeppelin ERC-20, Solady utilities"]
    OZ --> C1["Costs: higher gas per call and per deployment"]
    SO --> C2["Costs: no zero-address checks, assembly to review, Permit2 allowance on by default"]
    SL --> C3["Inherits OpenZeppelin behaviour and audits for tokens"]
```

![Mindmap of ERC-20 library selection covering OpenZeppelin's extensions and SafeERC20, Solady's assembly, EIP-2612 and Permit2 integration, and Solidity-lib's modules built on OpenZeppelin]({{site.url_complet}}/assets/article/blockchain/ethereum/solidity/erc20-lib-mindmap.png)

## Annex

### Key Terms

The table defines the terms the comparison relies on, from the token standard to library-specific mechanisms.

| Term | Definition |
|------|------------|
| **ERC-20** | The fungible token interface: balances, transfers, and allowances that let a spender move tokens with `transferFrom`. |
| **Allowance** | The amount an owner has authorised a spender to transfer on its behalf; `type(uint256).max` is treated as infinite by both OpenZeppelin and Solady. |
| **EIP-2612 permit** | An approval given by an EIP-712 signature with a nonce, so the spender can set the allowance without a separate `approve` transaction. |
| **Permit2** | Uniswap's allowance-management contract; Solady's ERC-20 grants it an infinite allowance by default through `_givePermit2InfiniteAllowance()`. |
| **ERC-6093** | The standard set of custom errors for token contracts, which OpenZeppelin exposes through `IERC20Errors`. |
| **`Context` / `_msgSender()`** | OpenZeppelin's indirection for reading the caller, which lets an ERC-2771 forwarder relay meta-transactions. |
| **`_update` hook** | OpenZeppelin v5's single internal function for minting, burning and transfers, which extensions override and chain with `super._update`. |
| **Before/after hooks** | Solady's `_beforeTokenTransfer` and `_afterTokenTransfer`, the safe extension points of its inlined transfer code. |
| **Named storage slot** | A storage location derived from a constant seed and `keccak256` in assembly, as Solady does for balances, allowances, nonces and total supply. |
| **`unchecked` block** | A Solidity block in which arithmetic is not checked for overflow, used by OpenZeppelin where the bounds are already checked. |
| **SafeERC20** | OpenZeppelin's library that wraps token calls to handle tokens returning no value, with `forceApprove` and `try` variants. |
| **`forceApprove`** | A `SafeERC20` function that resets an allowance to zero before setting it again, for tokens such as USDT that require it. |
| **SafeTransferLib** | Solady's assembly library for ETH and ERC-20 transfers, which takes token addresses rather than `IERC20` and includes Permit2 helpers. |
| **ERC-1363** | Transfer and approval callbacks; OpenZeppelin's `transferAndCallRelaxed` falls back to a plain transfer for EOAs. |
| **`via-ir`** | The Solidity compiler pipeline through an intermediate representation, one of the settings that changes gas measurements. |

## Frequently Asked Questions

**Q: Why does Solidity-lib appear in an ERC-20 comparison when it defines no ERC-20?**

Because its bridge, staking, vesting and decimals-conversion modules use ERC-20 tokens, and they do so through OpenZeppelin's ERC-20 contract, interface and `SafeERC20` library. The comparison therefore treats it as a higher-level library: its ERC-20 behaviour is OpenZeppelin's, and it uses Solady only for non-token utilities.

**Q: Why does Solady skip the zero-address checks that OpenZeppelin performs?**

For gas. OpenZeppelin's `_transfer` and `_mint` revert with `ERC20InvalidSender` or `ERC20InvalidReceiver` when an address is zero; Solady removes those comparisons from its assembly and leaves such validation to overrides if a token wants it.

**Q: How does OpenZeppelin make `transferFrom` cheaper when the allowance is infinite?**

Two optimizations apply:

- `_spendAllowance` writes the new allowance only when the current one is below `type(uint256).max`, so an infinite allowance costs no storage write.
- When it does write, it calls `_approve` with `emitEvent` set to `false`, so no `Approval` event is logged during `transferFrom`.

**Q: A developer overrides `_transfer` in a Solady token to add a fee. Why does `transfer` ignore it?**

Solady's `transfer` and `transferFrom` contain their own inlined assembly and never call `_transfer`. The override changes only the code paths that call `_transfer` directly. A fee or any other rule belongs in `_beforeTokenTransfer` or `_afterTokenTransfer`, which the inlined functions do call.

**Q: What does Solady's Permit2 default do, and why did Optimism track it as a decision?**

`_givePermit2InfiniteAllowance()` returns `true` by default, so every holder gives the Permit2 contract an infinite allowance without an `approve` transaction; a token can override it to disable the behaviour. In October 2024, Optimism's issue #12573 noted that the Solady version with Permit2 support had not been audited yet, accepted it for the devnet phase, and planned to revisit the choice of Solady or OpenZeppelin for SuperchainERC20 before testnet.

**Q: A team needs a pausable, upgradeable token and wants low gas. How do the libraries compare on those three points?**

The three requirements pull in different directions:

- **Pausing.** OpenZeppelin has `ERC20Pausable`, which overrides `_update`. Solady's extension list in this article has no pausable variant, so the pause check would go into the before-transfer hook.
- **Upgradeability.** OpenZeppelin offers `ERC20Upgradeable`; Solady's named storage slots reduce layout collisions behind a proxy.
- **Gas.** Solady is cheaper in the benchmarks quoted, and every check added in a hook gives back part of that saving.

**Q: Why are the gas figures in the article given as approximations?**

The two benchmarks measure different things: the Conflux table includes deployment and compares OpenZeppelin, Solmate and Solady, while eugenioclrc's repository measures runtime gas only and does not include Solady. Exact numbers also depend on the compiler version, the optimizer settings and whether `via-ir` is enabled.

## Gaps

The points below are not settled by the article or its sources and are worth checking before relying on it.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| "Solady sits between Solmate and pure Yul in runtime gas" and "bytecode roughly one-third the size" are inferred: the runtime benchmark does not include Solady, and the size is derived from deployment gas. | The runtime ranking and the bytecode ratio are not measured. | A run of [eugenioclrc/erc20-benchmark](https://github.com/eugenioclrc/erc20-benchmark) with Solady v0.1.26 added, and the bytecode sizes of both contracts. |
| The compiler version, optimizer settings and library versions behind the Conflux figures are not stated in the article. | The figures may not apply to OpenZeppelin v5.5.0 and Solady v0.1.26. | The [Conflux gas-optimization page](https://doc.confluxnetwork.org/docs/general/build/smart-contracts/gas-optimization/oz-alternatives). |
| "Used in production by the majority of ERC-20 tokens deployed on mainnet" has no source. | It supports the OpenZeppelin recommendation. | An on-chain survey of verified ERC-20 sources; none is cited. |
| Only the Cantina review is linked; the Cantina-Spearbit-Coinbase and Ackee reports on Solady and the Zero_Cool_Nexus audit of Solidity-lib carry no link or scope. | The audit-history comparison rests on reports a reader cannot open from the article. | The audit folders of the [Solady repository](https://github.com/vectorized/solady/blob/main/src/tokens/ERC20.sol) and of the [Solarity Solidity Library](https://github.com/dl-solarity/solidity-lib). |
| The issue closing comment (18 March 2025) says only "the decision has been made". The outcome is confirmed by the code: Optimism's `SuperchainERC20` in the interop-lib repository inherits Solady v0.0.245's ERC-20, not OpenZeppelin's. | The outcome of the Optimism decision is part of the audit-history argument. | [Optimism issue #12573](https://github.com/ethereum-optimism/optimism/issues/12573), opened 2024-10-22, closed 2025-03-18, and [interop-lib `src/SuperchainERC20.sol`](https://github.com/ethereum-optimism/interop-lib/blob/main/src/SuperchainERC20.sol), last changed 2025-04-29; both accessed 2026-12-29. |
| Whether Solady's Permit2 support was audited after October 2024 is not stated. | The concern quoted from the Optimism issue may no longer hold. | The dates and scopes of Solady's audit reports. |
| Solidity-lib pins OpenZeppelin 5.4.0, while the article compares OpenZeppelin v5.5.0. Between the two tags `ERC20.sol` changed only in comments, while `SafeERC20` was rewritten in assembly to save gas (pull request 5771). | Solidity-lib's token behaviour matches v5.5.0, but its `SafeERC20` gas costs and internals are those of the older version. | [OpenZeppelin Contracts compare v5.4.0...v5.5.0](https://github.com/OpenZeppelin/openzeppelin-contracts/compare/v5.4.0...v5.5.0), v5.5.0 released 2025-10-31, accessed 2026-12-29. |
| The feature table marks Solady "✓ (different set)" for ERC-6093 custom errors, but Solady implements none of them. ERC-6093 defines `ERC20InsufficientBalance(address,uint256,uint256)`, `ERC20InvalidSender`, `ERC20InvalidReceiver`, `ERC20InsufficientAllowance`, `ERC20InvalidApprover` and `ERC20InvalidSpender`; Solady's errors in section 4.2 have other names and no parameters. The correct cell is ✗ (own custom errors). | A tool or test that decodes ERC-6093 errors will not decode Solady's reverts. | [ERC-6093: Custom errors for commonly-used tokens](https://eips.ethereum.org/EIPS/eip-6093), created 2022-12-06, accessed 2026-12-29, and [Solady `ERC20.sol`](https://github.com/vectorized/solady/blob/main/src/tokens/ERC20.sol), accessed 2026-12-29. |
| Section 4.1 says the ERC-20 specification permits transfers to and from the zero address. Checked: EIP-20 sets no rule on the zero address in `transfer` or `transferFrom`, and only recommends a `Transfer` event with `_from` set to `0x0` when tokens are created. | The reason given for Solady's missing checks depends on it; "permits" means "does not forbid". | [ERC-20 Token Standard (EIP-20)](https://eips.ethereum.org/EIPS/eip-20), section Events, created 2015-11-19, accessed 2026-12-29. |
| The prerequisites were added from general knowledge and later checked: the EIP-2612 signed fields against EIP-2612, the appended 20-byte signer address against ERC-2771, and the Permit2 default against Solady's `ERC20.sol`. The mapping slot formula and Yul's missing overflow checks follow the Solidity documentation and were not re-read for this article. | The two Solidity points carry no inline source. | The Solidity documentation, sections Layout of State Variables in Storage and Inline Assembly; [EIP-2612](https://eips.ethereum.org/EIPS/eip-2612) and [ERC-2771](https://eips.ethereum.org/EIPS/eip-2771), accessed 2026-12-29. |

## References

- Library
  - [OpenZeppelin Contracts v5 — ERC-20](https://docs.openzeppelin.com/contracts/5.x/erc20)
  - [Solady ERC20](https://github.com/vectorized/solady/blob/main/src/tokens/ERC20.sol)
  - [Solarity Solidity Library](https://github.com/dl-solarity/solidity-lib)
- [ERC-20 Token Standard (EIP-20)](https://eips.ethereum.org/EIPS/eip-20)
- [EIP-2612: Permit Extension](https://eips.ethereum.org/EIPS/eip-2612)
- [Uniswap Permit2](https://github.com/Uniswap/permit2)
- [Conflux — Alternatives to OpenZeppelin (gas benchmarks)](https://doc.confluxnetwork.org/docs/general/build/smart-contracts/gas-optimization/oz-alternatives)
- [eugenioclrc/erc20-benchmark](https://github.com/eugenioclrc/erc20-benchmark)
- [Cantina — Solady Security Review](https://cantina.xyz/blog/cantinas-inaugural-project-a-security-review-of-solady)
- [Optimism — Track Decision: Solady vs OpenZeppelin for SuperchainERC20 (Issue #12573)](https://github.com/ethereum-optimism/optimism/issues/12573)

### Related articles

- [AIP-20, the Aztec Token Standard, Compared with ERC-20 and ERC-7984]({{site.url_complet}}/2026/09/11/aip-20-aztec-token-standard-vs-erc-20-erc-7984/)
- [Code Reuse in Aztec Contracts — Modules, Traits and Library Crates Instead of Inheritance]({{site.url_complet}}/2026/09/15/aztec-noir-contract-code-reuse-without-inheritance/)
- [ERC-1271 and ERC-7913 Signature Verification — OpenZeppelin, Solady, Coinbase Smart Wallet, and Solarity Solidity Library]({{site.url_complet}}/2026/02/13/erc1271-erc7913-signature-verification-comparison/)
- [Tether USDT smart contract - Overview]({{site.url_complet}}/2025/07/06/tether-stablecoin-overview/)
- [Programming proxy contracts with OpenZeppelin | Summary]({{site.url_complet}}/2022/10/31/proxy-contract-summary/)
- [Solidity Modifier Patterns: Gas, Bytecode Size, and Security Trade-offs]({{site.url_complet}}/2026/02/18/solidity-modifier-patterns-gas-bytecode-security/)
- [Deploying a SEP-41 Fungible Token on Stellar with OpenZeppelin]({{site.url_complet}}/2026/07/09/stellar-fungible-token-openzeppelin-sep41/)
