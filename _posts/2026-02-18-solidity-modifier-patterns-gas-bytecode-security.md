---
layout: post
title: "Solidity Modifier Patterns: Gas, Bytecode Size, and Security Trade-offs"
date: 2026-02-18
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: solidity security ethereum
tags: solidity modifier gas bytecode smart-contract security audit
description: Solidity modifier patterns compared (inline, wrapped internal function, no modifier, virtual override) on gas, bytecode size, auditability and conventions.
image: /assets/article/blockchain/ethereum/solidity/solidity-modifier.png
isMath: false
isMermaid: true
---

Solidity modifiers are the primary mechanism for enforcing access control and precondition checks in smart contracts. While the language provides a single `modifier` keyword, the community has developed several distinct patterns for organizing modifier logic. Each pattern makes different trade-offs between gas efficiency, bytecode size, code readability, and auditability.

This article examines the three main approaches, explains how the Solidity compiler handles each one, and provides guidance on when to use which pattern.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes the reader writes Solidity, and relies on the following mechanisms without deriving them:

- **Internal calls in EVM bytecode.** A contract compiles to one bytecode blob. Calling an `internal` function is not a message call: the code pushes a return address, jumps to the function's `JUMPDEST` inside the same blob, and jumps back when it is done.
- **Contract size and deployment cost.** [EIP-170](https://eips.ethereum.org/EIPS/eip-170) caps the runtime bytecode of a deployed contract at 24,576 bytes (the "24KB" limit), and the gas paid at deployment grows with the size of the code stored.
- **The optimizer and its `runs` setting.** `solc` can optimise through its legacy pipeline or through the IR pipeline (`via-ir`), which compiles to Yul first. The `runs` value tells the optimizer roughly how often the code will be executed, which shifts its choices between smaller code and cheaper execution.
- **`virtual` and `override`.** A `virtual` function or modifier can be replaced in a derived contract; at run time the most derived override in the inheritance order is the one that executes.
- **Storage gas and refunds.** A write that turns a zero storage slot into a non-zero one is the most expensive `SSTORE`, and part of the cost of a write that restores a slot's original value is refunded at the end of the transaction. Transient storage ([EIP-1153](https://eips.ethereum.org/EIPS/eip-1153)) is a separate area that is cleared after every transaction.
- **ERC-7201 namespaced storage.** A convention that places a contract's variables at a slot derived from a namespace string, so that contracts sharing a storage layout (through inheritance or a proxy) do not collide.

## How the Solidity Compiler Handles Modifiers

Before comparing patterns, it is essential to understand what the compiler does with modifiers.

When a modifier is applied to a function, the compiler **inlines** the modifier's code into the function body. The `_;` placeholder is replaced by the function's actual logic. If the same modifier is applied to multiple functions, the modifier's bytecode is **duplicated** in each one.

Consider:

```solidity
modifier onlyOwner() {
    if (msg.sender != owner) revert Unauthorized();
    _;
}

function transferOwnership(address newOwner) external onlyOwner { ... }
function withdraw() external onlyOwner { ... }
function pause() external onlyOwner { ... }
```

The compiler produces three separate copies of the `if (msg.sender != owner) revert Unauthorized()` check, one embedded in each function's bytecode. This duplication is invisible in the source code but directly affects the deployed contract size.

## Pattern 1: Inline Modifier (Classic)

This is the traditional Solidity pattern. The modifier contains the full guard logic directly in its body.

```solidity
modifier onlyOwner() {
    if (msg.sender != owner) revert Unauthorized();
    _;
}

function withdraw() external onlyOwner {
    // ...
}
```

### How it compiles

The guard logic is copied into every function that uses the modifier. For N functions using `onlyOwner`, the bytecode contains N copies of the check.

### Characteristics

- **Runtime gas**: Optimal. No extra function call overhead. The check executes inline as if it were written directly at the top of each function.
- **Deployment gas**: Increases with each additional use of the modifier, because the bytecode grows.
- **Bytecode size**: Grows linearly with usage count. For a simple owner check (~30 bytes of EVM bytecode), three uses add ~60 extra bytes compared to a single-copy approach.
- **Readability**: The modifier is self-contained. A reader sees the complete guard logic without following references.

## Pattern 2: Wrapped Internal Function (OpenZeppelin v5)

This pattern moves the guard logic into a separate `internal` function and has the modifier call it. The modifier body contains only the function call and the `_;` placeholder.

```solidity
modifier onlyOwner() {
    _checkOwner();
    _;
}

function _checkOwner() internal view {
    if (msg.sender != owner) revert Unauthorized();
}

function withdraw() external onlyOwner {
    // ...
}
```

### How it compiles

The `_checkOwner()` function body exists once in the deployed bytecode. Each function using the modifier gets a `JUMP` to `_checkOwner()` instead of a full copy of the guard logic. The modifier still gets inlined, but its inlined body is now just a function call (~3 bytes: PUSH address + JUMP), not the full check.

### Characteristics

- **Runtime gas**: Slightly higher than inline. Each call pays an extra JUMP/JUMPDEST (~8-10 gas). This is negligible for most applications but measurable in gas-sensitive hot paths.
- **Deployment gas**: Lower when the modifier is used on 2+ functions. The guard logic exists once instead of N times.
- **Bytecode size**: The break-even point is typically 2 uses. With a ~30-byte guard, wrapping saves roughly `(N - 1) * 30 - overhead` bytes, where overhead is the internal function's JUMPDEST setup (~10-15 bytes).
- **Readability**: Requires following a reference to understand what the modifier does. The modifier declaration alone does not reveal the guard logic.

### Why OpenZeppelin v5 adopted this pattern

OpenZeppelin v5 systematically moved to wrapped functions across all contracts, for example:

- `Ownable` uses `_checkOwner()`;
- `ReentrancyGuard` uses `_reentrancyGuardEntered()`;
- `Pausable` uses `_requireNotPaused()`.

The primary motivation was bytecode reduction: OpenZeppelin contracts are used as base classes, and their modifiers can appear on many functions in derived contracts. With inheritance hierarchies that apply `onlyOwner` or `whenNotPaused` to dozens of functions, the bytecode savings are substantial.

## Pattern 3: No Modifier (Direct Inline Check)

This pattern eliminates modifiers entirely and places the guard logic directly in each function body.

```solidity
function withdraw() external {
    if (msg.sender != owner) revert Unauthorized();
    // ...
}

function pause() external {
    if (msg.sender != owner) revert Unauthorized();
    // ...
}
```

### Characteristics

- **Runtime gas**: Same as the inline modifier pattern. The check executes as inline code.
- **Deployment gas**: Same bytecode duplication problem as inline modifiers, without the syntactic benefit.
- **Bytecode size**: Same as Pattern 1: the check is duplicated in every function.
- **Readability**: Each function explicitly shows its preconditions. No need to look up modifier definitions. However, the access control logic is scattered across the codebase rather than centralized.
- **Consistency risk**: Each function independently implements the check. If the check needs to change (e.g., adding a new authorized role), every function must be updated individually. Missing one function creates a vulnerability.

### When it appears

This pattern is common in minimal contracts or in functions with unique preconditions that do not repeat elsewhere. It is generally discouraged for shared checks like access control because of the consistency risk.

## Pattern 4: Virtual Modifier with Override

> **Deprecation notice**: The Solidity team has announced that virtual modifiers are planned for removal in the upcoming 0.9 breaking release. The [Road to Core Solidity](https://www.soliditylang.org/blog/2025/10/21/the-road-to-core-solidity/) blog post lists "virtual modifiers" among the obsolete language features to be dropped alongside `.send()`/`.transfer()`. Projects currently relying on virtual modifiers should migrate to the wrapped function pattern (Pattern 2), where the modifier calls a `virtual` internal function instead. This achieves the same extensibility without requiring the modifier itself to be virtual.

Modifiers in Solidity can be declared `virtual` and overridden in derived contracts, enabling customizable access control through inheritance.

```solidity
// Base contract
abstract contract Guarded {
    modifier onlyAuthorized() virtual {
        if (msg.sender != _getAuthorized()) revert Unauthorized();
        _;
    }

    function _getAuthorized() internal view virtual returns (address);
}

// Derived contract
contract MyContract is Guarded {
    address public admin;

    function _getAuthorized() internal view override returns (address) {
        return admin;
    }

    function sensitiveAction() external onlyAuthorized {
        // ...
    }
}
```

### Combining Patterns 2 and 4: The Authorization Hook

In practice, Patterns 2 and 4 are often combined. The modifier calls an `internal virtual` function that serves as an authorization hook. Concrete contracts override the hook to plug in their chosen access control model: RBAC, ownership, an external policy engine, or any other mechanism.

```solidity
// Module: defines behavior, delegates authorization
abstract contract PauseModule is Pausable {
    modifier onlyPauseManager() {
        _authorizePause();
        _;
    }

    function pause() public virtual onlyPauseManager {
        _pause();
    }

    function _authorizePause() internal virtual;
}

// Wiring: plugs in RBAC
contract RBACPause is PauseModule, AccessControl {
    function _authorizePause() internal view override onlyRole(PAUSER_ROLE) {}
}

// Alternative wiring: plugs in ownership
contract OwnablePause is PauseModule, Ownable {
    function _authorizePause() internal view override onlyOwner {}
}
```

This pattern separates the business logic, what happens on a pause, from the authorization policy, which decides who may trigger it. Modules remain agnostic to the access control mechanism, and deployments choose their policy by overriding the hooks. This is particularly valuable for open-source libraries where different users may require different access control models without rewriting core logic.

For a detailed case study of this pattern applied to a security token framework, see [Flexible Access Control in Smart Contracts (CMTAT)]({{site.url_complet}}/2026/01/27/cmtat-access-control/).

### Characteristics

- **Runtime gas**: Same as inline plus the cost of the virtual function call (JUMP to the overridden implementation).
- **Flexibility**: Derived contracts can customize the authorization logic without rewriting the modifier. This is the template method pattern applied to Solidity modifiers.
- **Auditability trade-off**: The modifier's behavior depends on which contract in the inheritance chain provides the override. Auditors must trace the full inheritance tree to determine what `_getAuthorized()` returns at runtime.
- **Forward compatibility**: Virtual modifiers are slated for removal in Solidity 0.9. The combined Pattern 2 + 4 approach (modifier calling a `virtual` internal function) provides the same extensibility and is future-proof.

## Comparison Summary

The table sets the four patterns side by side on the six criteria discussed above; N is the number of functions that use the same guard.

| Criterion | Inline (Classic) | Wrapped Function (OZ v5) | No Modifier | Virtual Override |
|---|---|---|---|---|
| **Runtime gas** | Optimal | +8-10 gas per call | Optimal | +8-10 gas (virtual call) |
| **Bytecode size** | Grows with N uses | Near-constant | Grows with N uses | Grows with N uses |
| **Deployment gas** | Higher with N uses | Lower with N ≥ 2 | Higher with N uses | Higher with N uses |
| **Readability** | Self-contained | Requires following reference | Explicit per function | Requires tracing inheritance |
| **Consistency** | Centralized | Centralized | Scattered (risky) | Centralized but dynamic |
| **Auditability** | Immediate | One level of indirection | Immediate but fragile | Requires full inheritance analysis |

## Impact of Compiler Optimizations

### The `via-ir` Pipeline

Foundry projects commonly enable the `via-ir` optimization pipeline with high optimizer runs (e.g., 999,999). The Yul-based IR optimizer can **deduplicate identical code sequences**, which partially mitigates the bytecode growth of inline modifiers.

However, this deduplication is not guaranteed. The optimizer makes heuristic decisions based on code size and call frequency. Relying on the optimizer to solve bytecode bloat is fragile: a seemingly unrelated code change can cause the optimizer to make different decisions and re-inline previously deduplicated code.

The wrapped function pattern provides **deterministic** bytecode savings that do not depend on optimizer behavior.

### Optimizer Runs Parameter

The `runs` parameter (e.g., `optimizer_runs = 999999`) tells the compiler to optimize for **runtime gas** at the expense of **deployment gas**. High values favor inlining. This means the optimizer may **undo** the wrapped function pattern's bytecode savings by inlining the internal function back into each call site.

In practice, the internal function is usually small enough that the optimizer preserves the JUMP rather than inlining it, but this is an implementation detail rather than a guarantee.

## Convention Analysis

### OpenZeppelin v5

Consistently uses the wrapped function pattern:

```solidity
// Ownable.sol
modifier onlyOwner() {
    _checkOwner();
    _;
}

function _checkOwner() internal view virtual {
    if (owner() != _msgSender()) {
        revert OwnableUnauthorizedAccount(_msgSender());
    }
}
```

The `_check*` naming convention signals that the function is a guard. Making it `virtual` allows derived contracts to customize ownership checks without overriding the modifier itself.

### Solady

Uses inline modifiers for gas optimization. Solady prioritizes minimal runtime gas cost over bytecode size:

```solidity
modifier onlyOwner() virtual {
    if (msg.sender != owner()) revert Unauthorized();
    _;
}
```

Solady's design philosophy targets contracts where every gas unit matters (e.g., high-frequency DeFi operations).

### CMTAT (Security Token Framework)

CMTAT uses the combined Pattern 2 + 4 approach (authorization hooks) across its entire module system. Each module defines modifiers that delegate to `internal virtual` functions such as `_authorizePause` and `_authorizeMint`, and the modules cover pause, mint, burn, documents, snapshots and enforcement. A dedicated base contract (`CMTATBaseAccessControl`) overrides all hooks with RBAC policy. This architecture allows the same tokenization modules to work with different access control models, such as roles, ownership, `AccessManager` or external policy contracts, without modifying module code. See [Flexible Access Control in Smart Contracts (CMTAT)]({{site.url_complet}}/2026/01/27/cmtat-access-control/) for a full walkthrough.

### Major Smart Accounts

Account abstraction wallets such as Coinbase Smart Wallet, Safe and Light Account use inline modifiers for access control guards. These contracts have a small, fixed set of external functions (typically 3-5), so the bytecode duplication from inline modifiers is minimal and the readability benefit of self-contained guards is valuable during security audits.

## When to Use Which Pattern

### Use Inline Modifiers When

- The modifier is applied to **1-3 functions**, where bytecode duplication is negligible.
- The contract is **security-critical** and will undergo manual audits, since self-contained modifiers reduce the cognitive load for reviewers.
- **Runtime gas** is the primary concern (e.g., functions called frequently in DeFi protocols).
- The contract is **final** (not designed as a base for inheritance), with no risk of modifier duplication across a deep hierarchy.

### Use Wrapped Functions When

- The modifier is applied to **4+ functions**, where the bytecode savings become significant.
- The contract is a **library or base class** intended for inheritance (e.g., OpenZeppelin contracts), whose derived contracts may add more functions using the same modifier.
- **Deployment gas** or **contract size limits** (the 24KB EIP-170 limit) are a concern.
- The guard logic is **complex** (multi-line, involving storage reads), so duplicating it wastes more bytecode.

### Use No Modifier When

- The check is **unique** to a single function and will never be reused.
- The function has **complex preconditions** that do not fit cleanly into a modifier (e.g., checks involving multiple function parameters).

### Use Virtual Modifiers When

- The contract is designed as an **abstract base** where derived contracts must provide their own authorization logic.
- The access control mechanism is expected to **vary** across deployments (e.g., a module system where different modules implement different authorization strategies).

> **Note**: Since virtual modifiers are planned for removal in Solidity 0.9, prefer the combined approach (Pattern 2 + 4) for new code: use a non-virtual modifier that calls a `virtual` internal function. This achieves the same result and will not require migration when 0.9 lands.

## Security Considerations

### Modifier Ordering

When multiple modifiers are applied to a function, they execute in **left-to-right order**:

```solidity
function sensitiveAction() external onlyOwner whenNotPaused {
    // onlyOwner runs first, then whenNotPaused, then the function body
}
```

Reordering modifiers can change behavior if one modifier has side effects (e.g., reentrancy guards). Auditors should verify that modifier ordering is intentional and consistent.

### Reentrancy Guards

The `nonReentrant` modifier is a special case: its guard logic must execute **both before and after** the function body (to set and clear the reentrancy flag). This is achieved using code on both sides of `_;`.

#### OpenZeppelin v5.5.0: Wrapped Function Pattern

OpenZeppelin uses the wrapped function pattern for both its reentrancy guard implementations. The modifier delegates to two `private` functions:

```solidity
modifier nonReentrant() {
    _nonReentrantBefore();
    _;
    _nonReentrantAfter();
}
```

This is a natural fit for Pattern 2: the pre-check and post-cleanup logic each exist once in bytecode, and the modifier inlines only two function calls plus the `_;` placeholder. OpenZeppelin also provides a `nonReentrantView` modifier for view functions that only checks the flag without modifying it.

#### Storage-Based `ReentrancyGuard` (Deprecated)

The classic implementation uses persistent storage with `SLOAD`/`SSTORE`:

```solidity
// ReentrancyGuard.sol (v5.5.0) — deprecated, will be removed in v6.0
uint256 private constant NOT_ENTERED = 1;
uint256 private constant ENTERED = 2;

function _nonReentrantBefore() private {
    if (_reentrancyGuardEntered()) revert ReentrancyGuardReentrantCall();
    _reentrancyGuardStorageSlot().getUint256Slot().value = ENTERED;
}

function _nonReentrantAfter() private {
    _reentrancyGuardStorageSlot().getUint256Slot().value = NOT_ENTERED;
}
```

The `uint256` values 1 and 2, rather than 0 and 1, are a gas optimization. Entering the guard writes 2 over 1, a non-zero to non-zero `SSTORE` that costs far less than the 20,000 gas of writing to a zero slot, and leaving it writes the original value 1 back, which [EIP-2200](https://eips.ethereum.org/EIPS/eip-2200) partly refunds because the slot ends the transaction unchanged. With 0 and 1, every call would pay the zero-to-non-zero cost and depend on a much larger refund, which [EIP-3529](https://eips.ethereum.org/EIPS/eip-3529) caps at one fifth of the transaction's gas. This requires a constructor to initialize the slot to `NOT_ENTERED` (1). The storage slot itself uses [ERC-7201](https://eips.ethereum.org/EIPS/eip-7201) namespaced storage.

#### Transient Storage `ReentrancyGuardTransient` (Recommended)

The transient variant uses `TLOAD`/`TSTORE` (EIP-1153), available since the Dencun upgrade:

```solidity
// ReentrancyGuardTransient.sol (v5.5.0) — recommended
function _nonReentrantBefore() private {
    if (_reentrancyGuardEntered()) revert ReentrancyGuardReentrantCall();
    _reentrancyGuardStorageSlot().asBoolean().tstore(true);
}

function _nonReentrantAfter() private {
    _reentrancyGuardStorageSlot().asBoolean().tstore(false);
}

function _reentrancyGuardEntered() internal view returns (bool) {
    return _reentrancyGuardStorageSlot().asBoolean().tload();
}
```

#### Impact of Transient Storage on the Modifier Pattern

Transient storage does not change the modifier pattern itself: both variants use the same wrapped function structure. However, it significantly simplifies the implementation behind the modifier:

| Aspect | Storage-based (`SSTORE`) | Transient (`TSTORE`) |
|---|---|---|
| **Gas cost per call** | ~2,900–5,000 gas (SSTORE warm write × 2) | ~200 gas (TLOAD + TSTORE at 100 gas each) |
| **Initialization** | Requires constructor (`value = NOT_ENTERED`) | None — transient storage starts at zero each transaction |
| **Values** | `uint256` (1 = not entered, 2 = entered) for refund optimization | `bool` (false/true) — no refund tricks needed |
| **Proxy compatibility** | Problematic — constructor runs on implementation, not proxy | No issue — no initialization needed |
| **Cleanup** | Writes `NOT_ENTERED` (1) back to storage, triggers refund | Automatic — transient storage resets at transaction end |
| **Requires** | Any EVM version | EIP-1153 (Dencun upgrade, Solidity ≥ 0.8.24) |

The key insight is that transient storage eliminates two complexities that shaped the traditional reentrancy guard design:

1. **No gas refund optimization needed**: The classic 1/2 value pattern (instead of 0/1) exists solely to exploit `SSTORE` gas refund mechanics. With `TSTORE` at a flat 100 gas, a simple boolean suffices.
2. **No initialization required**: Transient storage resets to zero at the start of each transaction. There is no need for a constructor or initializer, which eliminates the proxy compatibility issue entirely. This is why `ReentrancyGuardUpgradeable` was deprecated in v5.5.0.

The choice of wrapped functions remains the same because the fundamental structure of a pre-check, the execution and a post-cleanup is inherent to reentrancy protection regardless of the storage backend. What changes is that the wrapped functions become simpler, cheaper, and require no setup.

### Modifier as Hidden State Changes

Modifiers can contain state-changing logic that is not visible at the function signature level. This is a known audit concern:

```solidity
modifier consumesNonce() {
    nonces[msg.sender]++;
    _;
}
```

A reader of `function claim() external consumesNonce` may not realize the function modifies state beyond what the function body shows. This is equally true for both inline and wrapped patterns, but the wrapped pattern makes it slightly easier to audit by centralizing the state change in a named function.

## Conclusion

The choice between modifier patterns is not purely technical: it reflects priorities. 

- Contracts optimized for audit clarity and minimal surface area (smart wallets, core protocol contracts) favor inline modifiers. 
- Contracts optimized for reuse and bytecode efficiency (OpenZeppelin libraries, large protocol suites) favor wrapped functions.

The key insight is that the Solidity compiler inlines modifier code at every call site. Understanding this behavior makes the trade-offs between patterns concrete and measurable rather than stylistic.

For most application-level contracts with a small number of guarded functions, inline modifiers remain the simpler and more auditable choice. For base contracts and libraries where the same modifier may appear on dozens of inherited functions, the wrapped function pattern provides meaningful bytecode savings with a minor readability cost.

The body also established the following points:

- **Inlining is the mechanism behind every trade-off.** The compiler copies a modifier's body into each function that uses it, so N uses of a classic modifier, or N hand-written checks, put N copies of the guard in the bytecode.
- **A wrapped internal function keeps one copy.** Each use then costs a jump to the shared check, which the article estimates at about 8 to 10 extra gas per call and one level of indirection for a reader.
- **The optimizer is not a substitute.** `via-ir` can deduplicate identical sequences and a high `runs` value can inline the internal function back, but neither behaviour is guaranteed, so only the wrapped pattern gives a predictable saving.
- **Virtual modifiers are planned for removal in Solidity 0.9.** A non-virtual modifier that calls an `internal virtual` hook (Patterns 2 and 4 combined) gives the same extensibility and separates business logic from authorization policy, as CMTAT does across its modules.
- **Reentrancy guards need code on both sides of `_;`.** OpenZeppelin v5.5.0 wraps both halves in private functions; its transient-storage guard removes the 1/2 refund trick and the constructor that made the storage-based guard awkward behind a proxy.
- **Modifiers hide behaviour from the signature.** Execution follows the left-to-right order of the modifiers, and a modifier can change state (a nonce increment) that the function body does not show; both are audit points whatever the pattern.

The diagram summarises how the number of uses and the contract's role lead to each pattern, and what each one costs.

```mermaid
flowchart TD
    M["Guard used by N functions"] --> I["Compiler inlines the modifier body at each use"]
    I --> P1["Inline modifier or direct check"]
    I --> P2["Modifier calls an internal function"]
    I --> P4["Virtual modifier"]
    P1 --> C1["N copies of the guard, optimal runtime gas"]
    C1 --> F1["Fits 1-3 uses, final and security-critical contracts"]
    P2 --> C2["One copy, about 8-10 extra gas per call"]
    C2 --> F2["Fits 4+ uses, libraries and base contracts"]
    P4 --> D4["Planned for removal in Solidity 0.9"]
    D4 --> H["Non-virtual modifier calling a virtual hook"]
    H --> C2
    O["via-ir deduplication and high runs"] -.->|"not guaranteed"| C1
```

![Mindmap of Solidity modifier patterns covering the four patterns, the trade-off axes, compiler behaviour and the security concerns of ordering, hidden state changes and reentrancy guards]({{site.url_complet}}/assets/article/blockchain/ethereum/solidity/solidity-modifier.png)

## Annex

### Key Terms

The table defines the terms the article uses, in the sense it uses them.

| Term | Definition |
|------|------------|
| **Modifier** | A Solidity construct attached to a function declaration whose code runs around the function body, typically to check a precondition. |
| **`_;` placeholder** | The statement inside a modifier that marks where the body of the modified function is inserted. |
| **Inlining** | The compiler's copying of a modifier's code into every function that uses it, which duplicates the guard in the bytecode. |
| **Inline modifier** | Pattern 1: the modifier contains the whole guard, so each use adds a full copy of the check. |
| **Wrapped internal function** | Pattern 2: the modifier only calls an `internal` function holding the guard, which exists once in the bytecode. |
| **Direct inline check** | Pattern 3: the guard is written at the top of each function without a modifier, with the same duplication as Pattern 1. |
| **Virtual modifier** | Pattern 4: a modifier declared `virtual` and overridden in a derived contract; planned for removal in Solidity 0.9. |
| **Authorization hook** | An `internal virtual` function called by a non-virtual modifier, overridden by the concrete contract to plug in its access control model. |
| **Template method pattern** | The design pattern in which a base defines the steps and lets derived classes supply one of them, here the authorization check. |
| **`via-ir`** | The `solc` pipeline that compiles through Yul and can deduplicate identical code sequences, without guaranteeing it. |
| **Optimizer runs** | The `solc` setting that weighs runtime gas against deployment gas; high values favour inlining. |
| **EIP-170 limit** | The cap on the size of a deployed contract's runtime bytecode, which modifier duplication brings closer. |
| **Reentrancy guard** | A modifier (`nonReentrant`) that sets a flag before the function body and clears it after, rejecting a nested call while the flag is set. |
| **Transient storage** | The EIP-1153 storage area accessed with `TLOAD` and `TSTORE`, cleared after each transaction, used by `ReentrancyGuardTransient`. |

## Frequently Asked Questions

**Q: Why does applying the same `onlyOwner` modifier to three functions make the contract larger than one copy of the check would?**

The compiler inlines the modifier: it replaces `_;` with each function's body and copies the guard into each of the three functions. The check therefore appears three times in the bytecode, which the source does not show.

**Q: What does the wrapped internal function pattern change in the compiled code, and what does it cost?**

The guard lives once, in the internal function, and each use of the modifier inlines only a jump to it. The bytecode stops growing with each use of the full check; the price is a few extra gas per call (the article estimates 8 to 10) and one indirection for a reader, who must open the internal function to see the guard.

**Q: Why not rely on the `via-ir` optimizer to remove the duplicated modifier code?**

Its deduplication is a heuristic: an unrelated change elsewhere in the contract can lead the optimizer to different decisions and bring the copies back. The `runs` setting can also act in the opposite direction, since a high value favours inlining the wrapped function back into each call site. The wrapped pattern is the only one whose saving does not depend on those decisions.

**Q: What should a project that uses virtual modifiers do before Solidity 0.9, and why does the replacement keep the same flexibility?**

It should make the modifier non-virtual and have it call an `internal virtual` function, which derived contracts override instead of the modifier. The extension point moves from the modifier to the hook, so each deployment still chooses its own access control model and the module code stays unchanged.

CMTAT applies this with hooks such as `_authorizePause` and `_authorizeMint`.

**Q: Why did the storage-based `ReentrancyGuard` use the values 1 and 2, and why can `ReentrancyGuardTransient` use a plain boolean?**

With 1 and 2, entering the guard is a non-zero to non-zero write and leaving it restores the original value, which is cheap and partly refunded; with 0 and 1 every call would pay the zero-to-non-zero cost and rely on a refund that EIP-3529 caps. Transient storage costs a flat 100 gas per access and is cleared at the end of the transaction, so the refund arithmetic disappears, a boolean is enough, and no constructor has to initialise the slot.

**Q: A function is declared `claim() external onlyOwner whenNotPaused consumesNonce`. What should an auditor check?**

Two points apply whatever pattern the modifiers use:

- **Order.** The modifiers run from left to right, so `onlyOwner` runs first, then `whenNotPaused`, then `consumesNonce`, then the body; the order matters when a modifier has side effects.
- **Hidden state change.** `consumesNonce` increments `nonces[msg.sender]`, a write that the function body does not show and that the signature only hints at.

## Gaps

The points below are not settled by the article or its cited sources, or were found to disagree with the code during this review.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The section on smart accounts says Safe and Light Account use inline modifiers, but Safe's `authorized()` modifier calls `requireSelfCall()` with a comment that this minimises bytecode, and Light Account's `onlyAuthorized()` calls `_onlyAuthorized()`. | The example given for Pattern 1 is in fact Pattern 2 for two of the three wallets named. Coinbase Smart Wallet mixes both: `onlyEntryPoint` is inline, while `onlyOwner` in `MultiOwnable` and `onlyEntryPointOrOwner` call `_checkOwner()`. | [Safe `SelfAuthorized.sol` at commit 28e8f92](https://github.com/safe-fndn/safe-smart-account/blob/28e8f9272dd9228e323371a961d4b4109ea8364f/contracts/common/SelfAuthorized.sol) (2026-12-22), [Light Account `BaseLightAccount.sol` at commit 9368be5](https://github.com/alchemyplatform/light-account/blob/9368be5c9d627c4b8710f5a4c66e4cbff61399a0/src/common/BaseLightAccount.sol) (2026-01-07) and [Coinbase Smart Wallet `MultiOwnable.sol`](https://github.com/coinbase/smart-wallet/blob/a4e83fd36c47b64cb4e21e1fa6bb9b04181a66da/src/MultiOwnable.sol) (commit a4e83fd, 2026-07-17); all accessed 2026-12-29. |
| The article presents the wrapped pattern as an OpenZeppelin v5 change, but OpenZeppelin adopted it in v4: `Ownable._checkOwner()` and `Pausable._requireNotPaused()` arrived in v4.7.0 (pull request 3347, "Optimize Ownable and Pausable modifiers' size impact"), and `ReentrancyGuard._nonReentrantBefore()` in v4.8.0 (pull request 3515). v5.0.0 extended it to `Governor`, `Initializable` and `UUPSUpgradeable` (pull request 4472). | The history of the convention, and the "OZ v5" label used in the headings and the comparison table, are inaccurate. | [OpenZeppelin Contracts CHANGELOG](https://github.com/OpenZeppelin/openzeppelin-contracts/blob/master/CHANGELOG.md), entries 4.8.0 (2022-11-08) and 5.0.0 (2023-10-05), and [`Ownable.sol` at v4.7.0](https://github.com/OpenZeppelin/openzeppelin-contracts/blob/v4.7.0/contracts/access/Ownable.sol); accessed 2026-12-29. |
| The Solady section quotes `onlyOwner` as an inline check (`if (msg.sender != owner()) revert Unauthorized();`), but Solady's `onlyOwner` calls `_checkOwner()`, an `internal view virtual` function written in assembly: the wrapped pattern. The source reads the same in v0.0.100, v0.1.26 and the current main branch. | Solady is the article's example of a gas-first library using inline modifiers; it uses the same pattern as OpenZeppelin. | [Solady `Ownable.sol` at v0.1.26](https://github.com/Vectorized/solady/blob/v0.1.26/src/auth/Ownable.sol) and on main (commit 213c210e, 2026-12-25), accessed 2026-12-29. |
| The byte and gas figures (a guard of about 30 bytes, a call of about 3 bytes, 10 to 15 bytes of overhead, 8 to 10 extra gas, break-even at 2 uses) come from no measurement shown in the article. | An internal call also pushes a return address and returns through a second jump, so the real call size and gas may be larger; the break-even point depends on the compiler version and settings. | Compile the three patterns with a pinned `solc` version and optimizer settings and compare the runtime size and the gas per call. |
| `ReentrancyGuard` is first said to use `_reentrancyGuardEntered()`, while the later code shows the modifier calling `_nonReentrantBefore()` and `_nonReentrantAfter()`, with `_reentrancyGuardEntered()` as a view helper. | A reader may look for the wrong function as the modifier's wrapped check. | [OpenZeppelin ReentrancyGuard](https://github.com/OpenZeppelin/openzeppelin-contracts/blob/master/contracts/utils/ReentrancyGuard.sol). |
| The behaviour of `via-ir` deduplication and of the `runs` parameter is described without a compiler documentation reference. | The section's conclusion (only the wrapped pattern gives a predictable saving) rests on how the optimizer works. | The optimizer chapter of the Solidity documentation for the compiler version used. |
| The removal of virtual modifiers in 0.9 is a plan announced in a blog post, which was not re-read for this pass. | A roadmap can change before the release, and the article's migration advice depends on it. | [The Road to Core Solidity](https://www.soliditylang.org/blog/2025/10/21/the-road-to-core-solidity/). |
| The body says `ReentrancyGuardUpgradeable` was deprecated in v5.5.0 because transient storage needs no initialisation. The v5.5.0 changelog gives a different reason: `ReentrancyGuard` and `ReentrancyGuardTransient` are flagged stateless (the storage guard now keeps its flag in a fixed namespaced slot) and are no longer transpiled, so upgradeable projects import them from `@openzeppelin/contracts`. Separately, the storage-based `ReentrancyGuard` is marked deprecated, to be replaced by `ReentrancyGuardTransient` in v6.0, and still sets its slot in a constructor. | The proxy-compatibility row of the transient storage table depends on it. | [OpenZeppelin Contracts CHANGELOG](https://github.com/OpenZeppelin/openzeppelin-contracts/blob/master/CHANGELOG.md), 5.5.0 (2025-10-31), pull requests 5942 and 5944, and [`ReentrancyGuard.sol` at v5.5.0](https://github.com/OpenZeppelin/openzeppelin-contracts/blob/v5.5.0/contracts/utils/ReentrancyGuard.sol); accessed 2026-12-29. |
| The storage-guard cost (about 2,900 to 5,000 gas per call) is given without a derivation. | The comparison with the transient guard rests on that range. | The `SSTORE` cost rules of [EIP-2200](https://eips.ethereum.org/EIPS/eip-2200) and [EIP-3529](https://eips.ethereum.org/EIPS/eip-3529). |
| The prerequisites come from general knowledge. The 24,576-byte limit (`MAX_CODE_SIZE` = `0x6000`), the ERC-7201 slot formula and the `SSTORE` refund for restoring an original value were later checked against their EIPs; internal calls as jumps, the meaning of `runs` and override resolution were not. | The unchecked points frame the body for a reader new to the topic. | [EIP-170](https://eips.ethereum.org/EIPS/eip-170) (created 2016-11-04), [ERC-7201](https://eips.ethereum.org/EIPS/eip-7201) (created 2023-06-20) and [EIP-3529](https://eips.ethereum.org/EIPS/eip-3529), accessed 2026-12-29; the [Solidity documentation on modifiers](https://docs.soliditylang.org/en/latest/contracts.html#function-modifiers). |

## References


- [Claude Code](https://claude.com/product/claude-code)
- [Solidity Documentation — Modifiers](https://docs.soliditylang.org/en/latest/contracts.html#function-modifiers)
- [OpenZeppelin Contracts v5 — Ownable](https://github.com/OpenZeppelin/openzeppelin-contracts/blob/master/contracts/access/Ownable.sol)
- [OpenZeppelin — AccessManaged](https://docs.openzeppelin.com/contracts/5.x/api/access#AccessManaged)
- [Solady — Ownable](https://github.com/Vectorized/solady/blob/main/src/auth/Ownable.sol)
- [Flexible Access Control in Smart Contracts (CMTAT)]({{site.url_complet}}/2026/01/27/cmtat-access-control/) — Case study of the combined Pattern 2 + 4 authorization hooks applied to a security token framework
- [The Road to Core Solidity](https://www.soliditylang.org/blog/2025/10/21/the-road-to-core-solidity/) — Solidity team roadmap announcing virtual modifier removal in 0.9
- [OpenZeppelin ReentrancyGuard v5.5.0](https://github.com/OpenZeppelin/openzeppelin-contracts/blob/master/contracts/utils/ReentrancyGuard.sol) — Storage-based reentrancy guard (deprecated)
- [OpenZeppelin ReentrancyGuardTransient v5.5.0](https://github.com/OpenZeppelin/openzeppelin-contracts/blob/master/contracts/utils/ReentrancyGuardTransient.sol) — Transient storage reentrancy guard (recommended)
- [EIP-1153 — Transient Storage Opcodes](https://eips.ethereum.org/EIPS/eip-1153)
- [EIP-170 — Contract Code Size Limit](https://eips.ethereum.org/EIPS/eip-170)
- [Foundry Book — Forge Lint](https://book.getfoundry.sh/reference/forge/forge-lint)

### Related articles

- [Flexible Access Control in smart contracts (CMTAT)]({{site.url_complet}}/2026/01/27/cmtat-access-control/)
- [ERC-20 Implementation Comparison — OpenZeppelin, Solady, and Solarity Solidity Library]({{site.url_complet}}/2026/02/13/erc20-library-comparison-openzeppelin-solady-solarity/)
- [Ethereum Upgrade Dencun - Overview]({{site.url_complet}}/2026/10/23/ethereum-dencun-upgrade-overview/)
- [What's Really in Your Bytecode? solc Metadata, Comparing Builds, and Known Compiler Bugs]({{site.url_complet}}/2026/11/04/solc-bytecode-metadata-compiler-bugs/)
- [Transient Storage in Practice: Reentrancy Locks, Solidity's `transient` and Two Real Failures]({{site.url_complet}}/2026/11/04/transient-storage-solidity-reentrancy-locks/)
