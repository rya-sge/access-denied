---
layout: post
title: "Flexible Access Control in smart contracts (CMTAT)"
date:   2026-01-27
last_modified_at: 2026-12-29
locale: en-GB
lang: en
categories: blockchain solidity
tags: solidity CMTAT RWA access-control RBAC
description: How CMTAT separates token logic from authorization with modifiers and internal hooks, so a deployment can use RBAC, ownership, AccessManager or a custom policy.
isMath: false
image: /assets/article/blockchain/ethereum/cmtat/2026-01-27-cmtat-access-control-mindmap.png
---

Security‑token systems must adapt to heterogeneous regulatory and organizational setups. In this context, the **same tokenization logic** may need to be governed by different access‑control models (role based, ownership based, external manager, etc.), depending on the deployment environment.

CMTAT, a security token framework, addresses this requirement by **separating** business logic from authorization policy through a small but systematic pattern:

- **Modules** (pause, mint, burn, documents, snapshots, enforcement, etc.) define:
  - **Modifiers** such as `onlyPauseManager`
  - **Internal virtual hooks** such as `_authorizePause()`
- A **base access‑control contract** implements these hooks with a concrete policy base. CMTAT implements for the moment only a traditional [RBAC access control](https://docs.openzeppelin.com/contracts/5.x/access-control#role-based-access-control) but could be extended to  use instead [ownership](https://docs.openzeppelin.com/contracts/5.x/access-control#ownership-and-ownable), OpenZeppelin `AccessManager` or [Chainlink ACE](https://chain.link/automated-compliance-engine).

This article describes the rationale for this design, its realization in the CMTAT codebase (with `PauseModule` and `CMTATBaseAccessControl`), and how to replace the default policy with alternative access‑control mechanisms.

While this article focuses on CMTAT, this "design pattern" is relevant for other context, particularly to build open source library where the users may want to use a different type of access control

This design is based on the pattern used by OpenZeppelin for their [AccessManaged](https://github.com/OpenZeppelin/openzeppelin-contracts/blob/master/contracts/access/manager/AccessManaged.sol) contract

[TOC]

## What you need to know first

The article assumes Solidity and ERC-20 basics, and relies on a few language features and OpenZeppelin building blocks that it uses without introducing them.

- **Modifiers**: a modifier wraps a function body, and `_;` marks where the body runs. In CMTAT a modifier such as `onlyPauseManager` only calls the authorization hook before the body; [Solidity Modifier Patterns: Gas, Bytecode Size, and Security Trade-offs]({{site.url_complet}}/2026/02/18/solidity-modifier-patterns-gas-bytecode-security/) compares this style with the alternatives.
- **`virtual`, `override` and abstract contracts**: a `virtual` function may be redefined in a derived contract marked `override`, and a function declared without a body makes its contract abstract, so it cannot be deployed until a derived contract implements it. This is what forces every CMTAT deployment to supply an authorization policy.
- **Multiple inheritance**: a Solidity contract can inherit from several bases, which the compiler orders into one linear hierarchy; `override(A, B)` names every base that defines the function. CMTAT's base contracts assemble many modules this way.
- **OpenZeppelin `AccessControl`**: role-based access control where a role is a `bytes32` identifier, usually `keccak256("MINTER_ROLE")`; `onlyRole(role)` reverts unless the caller holds the role, and `DEFAULT_ADMIN_ROLE` administers the other roles by default.
- **OpenZeppelin `Ownable`**: a single owner address, checked by the `onlyOwner` modifier. It is the minimal alternative policy of the article.
- **Upgradeable contracts and initializers**: behind a proxy, a constructor does not set the proxy's storage, so state is set by initializer functions guarded by `onlyInitializing`, and the `_unchained` variants initialise one contract without its parents (see [Programming proxy contracts with OpenZeppelin \| Summary]({{site.url_complet}}/2022/10/31/proxy-contract-summary/)). This explains `PausableUpgradeable` and `__CMTAT_commonModules_init_unchained` in the code below.
- **CMTAT and security tokens**: CMTAT is an open-source token framework for tokenised securities, published by the Capital Markets and Technology Association (CMTA). Its pause functions implement interfaces named after the ERC-3643 and ERC-7551 security-token standards (`IERC3643Pause`, `IERC7551Pause`).

## Motivation for flexible access control

- **Separation of concerns**:  
  - Modules focus on *functional behavior* (pause, mint, burn, document management, etc.).  
  - Access‑control code focuses on *authorization logic*: which caller is permitted to execute which operation.
- **Reusability of business logic**:  
  - The same `PauseModule` or `ERC20MintModule` can be reused across deployments that differ only in their access control requirements.
- **Configurable access control per deployment**:
  - A deployment can choose role‑based access control (RBAC), a single owner, a policy contract such as OpenZeppelin's `AccessManager`, or any other scheme without modifying module internals.
- **Auditability**:  
  - Auditors can review each module’s state transitions and invariants independently from the access‑control implementation.  
  - The hook overrides that enforce authorization can be reviewed as a separate concern.

Informally, the pattern can be viewed as a **policy “socket”**: modules expose authorization hooks, and deployments plug in the desired policy by overriding those hooks.

## CMTAT architecture

CMTAT is structured in three layers:

1. **Functional modules**
    Each module implements a single concern, such as pause, mint, burn, documents or enforcement.

   e.g.`PauseModule`

2. **Base wiring contracts** 
   These aggregate modules and implement authorization hooks using a concrete policy (e.g. RBAC).

   e.g.`CMTATBaseAccessControl`

3. **Deployable contracts**
    Non-abstract contracts that finalize initialization and are meant to be deployed.

   e.g.`CMTATUpgradeable`

CMTAT is divided into several module; each module implements a specific logic such as Pause and Deactivate functionality for the PauseModule.

Then several base contracts are responsible to put together the different modules such as `CMTATBaseAccessControl`.

Finally, a set of deployable contracts are available. These contracts are not abstract and will inherit from base contract

Schema have been generated with [surya](https://github.com/ConsenSysDiligence/surya)

### PauseModule

Here is the UML for the PauseModule.

You can see the different internal function available such as `_authorizePause()` and `_authorizeDeactivate()`

The key point to notice is that all externally callable state-changing functions are protected by modifiers that defer authorization to internal hooks. No role or ownership logic appears in the module itself.

![UML class diagram of PauseModule: it inherits PausableUpgradeable, IERC3643Pause, IERC7551Pause and ICMTATDeactivate, and lists pause, unpause, deactivateContract and the internal hooks _authorizePause and _authorizeDeactivate]({{site.url_complet}}/assets/article/blockchain/ethereum/cmtat/PauseModule.png)

#### Contracts Description Table

The Surya description table lists the contract's bases and, for each function, its visibility, whether it modifies state, and its modifiers.

|    Contract     |          Type          |                            Bases                             |                |                               |
| :-------------: | :--------------------: | :----------------------------------------------------------: | :------------: | :---------------------------: |
|        └        |   **Function Name**    |                        **Visibility**                        | **Mutability** |         **Modifiers**         |
|                 |                        |                                                              |                |                               |
| **PauseModule** |     Implementation     | PausableUpgradeable, IERC3643Pause, IERC7551Pause, ICMTATDeactivate |                |                               |
|        └        |         pause          |                           Public ❗️                           |       🛑        |       onlyPauseManager        |
|        └        |        unpause         |                           Public ❗️                           |       🛑        |       onlyPauseManager        |
|        └        |   deactivateContract   |                           Public ❗️                           |       🛑        | onlyDeactivateContractManager |
|        └        |         paused         |                           Public ❗️                           |                |              NO❗️              |
|        └        |      deactivated       |                           Public ❗️                           |                |              NO❗️              |
|        └        |    _authorizePause     |                          Internal 🔒                          |       🛑        |                               |
|        └        |  _authorizeDeactivate  |                          Internal 🔒                          |       🛑        |                               |
|        └        | _requireNotDeactivated |                          Internal 🔒                          |                |                               |
|        └        | _getPauseModuleStorage |                          Private 🔐                           |                |                               |


##### Legend

The legend explains the symbols of the Mutability column.

| Symbol | Meaning                   |
| :----: | ------------------------- |
|   🛑    | Function can modify state |
|   💵    | Function is payable       |

### CMTATBaseAccessControl

Here is the UML for CMTAT Base Access Control

![UML class diagram of CMTATBaseAccessControl: it inherits AccessControlModule and CMTATBaseCommon and implements the internal authorization hooks for mint, burn, documents, extra information, enforcement, forced transfers and snapshots]({{site.url_complet}}/assets/article/blockchain/ethereum/cmtat/CMTATBaseAccessControl.png)

#### Contracts Description Table

The Surya description table lists the contract's bases and, for each function, its visibility, whether it modifies state, and its modifiers; each authorization hook carries `onlyRole`.

|          Contract          |                 Type                 |                Bases                 |                |                  |
| :------------------------: | :----------------------------------: | :----------------------------------: | :------------: | :--------------: |
|             └              |          **Function Name**           |            **Visibility**            | **Mutability** |  **Modifiers**   |
|                            |                                      |                                      |                |                  |
| **CMTATBaseAccessControl** |            Implementation            | AccessControlModule, CMTATBaseCommon |                |                  |
|             └              | __CMTAT_commonModules_init_unchained |              Internal 🔒              |       🛑        | onlyInitializing |
|             └              |          supportsInterface           |               Public ❗️               |                |       NO❗️        |
|             └              |  _authorizeERC20AttributeManagement  |              Internal 🔒              |       🛑        |     onlyRole     |
|             └              |            _authorizeMint            |              Internal 🔒              |       🛑        |     onlyRole     |
|             └              |            _authorizeBurn            |              Internal 🔒              |       🛑        |     onlyRole     |
|             └              |     _authorizeDocumentManagement     |              Internal 🔒              |       🛑        |     onlyRole     |
|             └              |    _authorizeExtraInfoManagement     |              Internal 🔒              |       🛑        |     onlyRole     |
|             └              |       _authorizeERC20Enforcer        |              Internal 🔒              |       🛑        |     onlyRole     |
|             └              |       _authorizeForcedTransfer       |              Internal 🔒              |       🛑        |     onlyRole     |
|             └              |         _authorizeSnapshots          |              Internal 🔒              |       🛑        |     onlyRole     |

##### Legend

The legend explains the symbols of the Mutability column.

| Symbol | Meaning                   |
| :----: | ------------------------- |
|   🛑    | Function can modify state |
|   💵    | Function is payable       |

### Pattern instantiation in `PauseModule`

The `PauseModule` defines the pause/deactivate behavior and exposes **modifiers** and **internal authorization hooks**:

```solidity
abstract contract PauseModule is PausableUpgradeable, IERC3643Pause, IERC7551Pause, ICMTATDeactivate {
    error CMTAT_PauseModule_ContractIsDeactivated();
    error EnforcedDeactivation();

    bytes32 public constant PAUSER_ROLE = keccak256("PAUSER_ROLE");

    // --- Modifiers ---
    modifier onlyPauseManager() {
        _authorizePause();
        _;
    }

    modifier onlyDeactivateContractManager() {
        _authorizeDeactivate();
        _;
    }

    // --- External API ---
    function pause()
        public
        virtual
        override(IERC3643Pause, IERC7551Pause)
        onlyPauseManager
    {
        _pause();
    }

    function unpause()
        public
        virtual
        override(IERC3643Pause, IERC7551Pause)
        onlyPauseManager
    {
        // … deactivation checks …
        _unpause();
    }

    function deactivateContract()
        public
        virtual
        override(ICMTATDeactivate)
        onlyDeactivateContractManager
    {
        // … implementation …
    }

    // --- Internal authorization hooks (no policy here) ---
    function _authorizePause() internal view virtual;
    function _authorizeDeactivate() internal view virtual;
}
```

The module deliberately avoids binding itself to a specific access‑control mechanism:

- It does **not** call `onlyRole(...)`.
- It does **not** rely on `onlyOwner`.
- It is agnostic to whether permissions are provided by roles, ownership, `AccessManager`, or another policy contract.

Instead, the module:

- Declares **which operations require authorization** via modifiers (`onlyPauseManager`, `onlyDeactivateContractManager`).
- Delegates authorization to **abstract internal functions** (`_authorizePause`, `_authorizeDeactivate`).
- Expects a **separate contract** to implement the policy by overriding those internal functions.

### `CMTATBaseAccessControl`: connecting modules to RBAC

`CMTATBaseAccessControl` is the base contract that connects the modules to RBAC in the standard CMTAT deployment. It inherits from the access‑control wrapper (`AccessControlModule`) and from several functional modules, and **overrides** each authorization hook to enforce a role‑based access‑control model:

```solidity
abstract contract CMTATBaseAccessControl is
    AccessControlModule,
    CMTATBaseCommon
{
    // Initializer sets up roles, ERC20 base, and extra info
    function __CMTAT_commonModules_init_unchained(
        address admin,
        ICMTATConstructor.ERC20Attributes memory erc20Attrs,
        ICMTATConstructor.ExtraInformationAttributes memory extraAttrs
    )
        internal
        virtual
        onlyInitializing
    {
        __AccessControlModule_init_unchained(admin);
        __ERC20BaseModule_init_unchained(
            erc20Attrs.decimalsIrrevocable,
            erc20Attrs.name,
            erc20Attrs.symbol
        );
        __ExtraInformationModule_init_unchained(
            extraAttrs.tokenId,
            extraAttrs.terms,
            extraAttrs.information
        );
    }

    // --- Internal authorization overrides (current RBAC policy) ---

    function _authorizeERC20AttributeManagement()
        internal
        virtual
        override(ERC20BaseModule)
        onlyRole(DEFAULT_ADMIN_ROLE)
    {}

    function _authorizeMint()
        internal
        virtual
        override(ERC20MintModule)
        onlyRole(MINTER_ROLE)
    {}

    function _authorizeBurn()
        internal
        virtual
        override(ERC20BurnModule)
        onlyRole(BURNER_ROLE)
    {}

    function _authorizeDocumentManagement()
        internal
        virtual
        override(DocumentEngineModule)
        onlyRole(DOCUMENT_ROLE)
    {}

    function _authorizeSnapshots()
        internal
        virtual
        override(SnapshotEngineModule)
        onlyRole(SNAPSHOOTER_ROLE)
    {}

    // …and so on for other modules like enforcement, forced transfers, etc.
}
```

In the same way, another base contract in the hierarchy overrides `_authorizePause` and `_authorizeDeactivate` from `PauseModule` using roles such as `PAUSER_ROLE` and `DEFAULT_ADMIN_ROLE`.

The resulting structure is:

- Modules define **abstract hooks**.
- `CMTATBaseAccessControl` (and related base contracts) plug those hooks into a concrete RBAC scheme.

### Replacing the access‑control model

Because all sensitive operations are routed through internal virtual hooks, the authorization model can be changed by modifying the overrides only, without altering module functionality or storage layout.

The following subsections present three possible variants.

#### 1. Ownership‑based access control

> Here: use instead OpenZeppelin Ownable library and the modifier onlyOwner

For a minimal setup, a single‑owner control model can be used instead of RBAC. This can be achieved by:

- Defining `onlyOwner` (or an equivalent check).
- Overriding the hooks to apply ownership semantics.

```solidity
contract OwnablePauseAccess is PauseModule, Ownable {
    function _authorizePause() internal view override onlyOwner {}

    function _authorizeDeactivate() internal view override onlyOwner {}
}
```

Analogously, other hooks such as `_authorizeMint` or `_authorizeBurn` can be implemented with `onlyOwner`, yielding an owner‑controlled deployment while still reusing the same modules.

#### 2. OpenZeppelin `AccessManager` as policy engine

OpenZeppelin's `AccessManager` (or `AccessManagerUpgradeable`) centralizes authorization decisions in a dedicated contract and exposes a `canCall` API. CMTAT modules can be integrated with such a manager as follows:

- Keep the existing modules and hooks unchanged.
- Override the hooks so that they query an `AccessManager` instance.

```solidity
import {IAccessManager} from "@openzeppelin/contracts/access/manager/IAccessManager.sol";

abstract contract AccessManagerBackedCMTAT is PauseModule /*, other modules */ {
    IAccessManager public immutable accessManager;

    constructor(IAccessManager manager_) {
        accessManager = manager_;
    }

    function _authorizePause() internal view virtual override {
        _checkCanCall(msg.sender, msg.sig);
    }

    function _authorizeDeactivate() internal view virtual override {
        _checkCanCall(msg.sender, msg.sig);
    }

    function _checkCanCall(address caller, bytes4 selector) internal view {
        (bool allowed, ) = accessManager.canCall(
            caller,
            address(this),
            selector
        );
        if (!allowed) {
            revert("AccessManager: unauthorized");
        }
    }
}
```

In such a configuration:

- Permissions are maintained in `AccessManager` (e.g. roles, proposers, executors, time locks).
- CMTAT modules call their hooks, which delegate the authorization decision to `AccessManager`.
- Policy changes (e.g. changing approvers or adding constraints) occur in the manager contract without modifying token modules.

#### 3. Hybrid or context‑based access control

Since the hooks are plain Solidity functions, more complex policies can be expressed:

- Allow either a role or an owner to pause:

```solidity
function _authorizePause() internal virtual override {
    if (hasRole(PAUSER_ROLE, msg.sender)) return;
    if (msg.sender == owner()) return;
    revert("Not authorized to pause");
}
```

- Forward to an external validator:

```solidity
function _authorizePause() internal virtual override {
    require(externalPolicy.canPause(msg.sender), "External policy denied");
}
```

Modules remain independent of these choices. They simply call `_authorizePause()` (or analogous hooks), and the implementation determines which policy is applied.

### Practical guidelines when extending CMTAT

If you are authoring new modules or customizing access control in CMTAT:

- **When writing a module:**
  - Use **modifiers + internal hooks** for all sensitive actions.  
    - Example: `modifier onlyDebtManager { _authorizeDebtManagement(); _; }`
  - Keep the module agnostic to concrete roles or ownership.
  - Document the expected access‑control behavior in NatSpec (`@custom:access-control`).

- **When assembling a deployment:**
  - Create a base access‑control contract (for example, `CMTATBaseAccessControl`).
  - Override all required hooks with your chosen model:
    - Roles via `AccessControl`.
    - Simple ownership.
    - OpenZeppelin `AccessManager`.
    - External policy contracts or multisigs.
  - Keep the overrides small and explicit so auditors can easily review them.

- **When changing the access control model later:**
  - Prefer changing the base contract's hook overrides, not the modules:
    - Override hooks differently in a new base.
    - Or point hooks to a new external policy contract.
  - This way you preserve the safety of previously‑audited business logic.

## Conclusion

By combining modifiers, internal virtual authorization hooks, and a dedicated access‑control base contract, CMTAT implements flexible access control:

- Modules remain focused on functional behavior and can be reused across deployments.
- The access control model can evolve from single owner to roles, `AccessManager`, or external policy contracts without rewriting core token logic.
- Each module declares which operations need authorization through a modifier such as `onlyPauseManager`, and the modifier only calls an internal virtual hook such as `_authorizePause()`; no role or ownership logic appears in the module.
- In the standard deployment, `CMTATBaseAccessControl` and related base contracts override each hook with an RBAC check (`onlyRole(MINTER_ROLE)`, `onlyRole(BURNER_ROLE)`, `onlyRole(DEFAULT_ADMIN_ROLE)` and so on); RBAC is the only policy CMTAT implements so far.
- An ownership policy overrides the hooks with `onlyOwner`, an `AccessManager` policy makes each hook call `canCall(caller, address(this), selector)`, and a hybrid or external policy is plain Solidity inside the hook.
- The design follows OpenZeppelin's `AccessManaged`, whose `restricted` modifier calls the internal virtual function `_checkCanCall`.

This separation between functional behavior and authorization policy is particularly useful in long‑lived deployments, where access control requirements may change independently of the underlying token mechanics.

This is also particularly relevant for open-source library such as CMTAT to allow the different library users to define and use the access control of their choice without required for them to rewrite the core logic.

The diagram summarises the path of a call through the pattern: the module's modifier calls the hook, and the base contract chosen for the deployment decides which policy answers it.

![Flow from a call to pause through the onlyPauseManager modifier and the _authorizePause hook to a deployment-specific override using RBAC, ownership, AccessManager or an external policy, which either runs _pause or reverts]({{site.url_complet}}/assets/article/blockchain/ethereum/cmtat/2026-01-27-cmtat-access-control-conclusion.png)

The mindmap summarises the article: motivation, architecture, the hook pattern, the default RBAC policy, the alternatives, the guidelines and the OpenZeppelin origin.

![Mindmap of flexible access control in CMTAT covering the motivation, the three-layer architecture, modifier and hook pattern, default RBAC policy, ownership and AccessManager alternatives, extension guidelines and the AccessManaged origin]({{site.url_complet}}/assets/article/blockchain/ethereum/cmtat/2026-01-27-cmtat-access-control-mindmap.png)

## Annex

### Key Terms

The table defines the access-control and CMTAT terms the article uses, from the general notions to the pattern's own vocabulary.

| Term | Definition |
|------|------------|
| **Access control** | The rule deciding which caller may execute which operation of a contract; the article calls it the authorization policy. |
| **RBAC** | Role-based access control: permissions are granted to roles, and an address may call a function only if it holds the required role. |
| **Role** | A `bytes32` identifier such as `MINTER_ROLE` or `PAUSER_ROLE`, checked with `onlyRole` in OpenZeppelin `AccessControl`. |
| **`DEFAULT_ADMIN_ROLE`** | The OpenZeppelin `AccessControl` role that administers the other roles; CMTAT uses it for ERC-20 attribute management and contract deactivation. |
| **Ownership** | A single-owner policy, implemented with OpenZeppelin `Ownable` and its `onlyOwner` modifier. |
| **Modifier** | A Solidity construct that runs code around a function body; in CMTAT, modifiers such as `onlyPauseManager` declare that an operation needs authorization. |
| **Authorization hook** | An internal virtual function such as `_authorizePause()`, declared by a module without a body and expected to revert when the caller is not allowed. |
| **Module** | A CMTAT contract implementing one functional concern, such as pause, mint, burn, documents, snapshots or enforcement. |
| **Base contract** | A CMTAT contract that aggregates modules and implements their authorization hooks with a concrete policy, such as `CMTATBaseAccessControl`. |
| **Deployable contract** | A non-abstract CMTAT contract, such as `CMTATUpgradeable`, that finalises initialization and is meant to be deployed. |
| **`AccessManager`** | An OpenZeppelin contract that centralises authorization decisions and answers `canCall(caller, target, selector)`. |
| **`AccessManaged`** | The OpenZeppelin contract whose `restricted` modifier calls the internal virtual function `_checkCanCall`, the model for CMTAT's pattern. |
| **Surya** | A Solidity analysis tool, which the article credits for its contract schemas and description tables. |

### Short example

The shortest form of the pattern: a module with one modifier and one hook, and a deployable contract that applies an ownership policy.

```solidity
abstract contract PauseModule is Pausable {
    // --- Modifiers ---
    modifier onlyPauseManager() {
        _authorizePause();
        _;
    }

    // --- External API ---
    function pause() public virtual onlyPauseManager {
        _pause();
    }

    // --- Authorization hook ---
    // Must revert if msg.sender is not allowed to pause
    function _authorizePause() internal virtual;
}

// Deployable contract – ownership-based policy
contract OwnablePauseAccess is PauseModule, Ownable {
    function _authorizePause() internal view override onlyOwner{}
}
```

### OpenZeppelin AccessManaged

This design is based on the one used by OpenZeppelin for their [AccessManaged contract](https://github.com/OpenZeppelin/openzeppelin-contracts/blob/master/contracts/access/manager/AccessManaged.sol).

Here is a shortened version with the modifier `restricted` which calls the internal function `_checkCanCall`

Base contract can apply the modifier `restricted`and override the function `_checkCanCall`if they have an additional check to perform.

```solidity
// SPDX-License-Identifier: MIT
// OpenZeppelin Contracts (last updated v5.4.0) (access/manager/AccessManaged.sol)

pragma solidity ^0.8.20;

/**
 * @dev This contract module makes available a {restricted} modifier.
 */
abstract contract AccessManaged is Context, IAccessManaged {

    /**
     * @dev Restricts access to a function as defined by the connected Authority for this contract and the
     * caller and selector of the function that entered the contract.*/
    modifier restricted() {
        _checkCanCall(_msgSender(), _msgData());
        _;
    }

    /**
     * @dev Reverts if the caller is not allowed to call the function identified by a selector. Panics if the calldata
     * is less than 4 bytes long.
     */
    function _checkCanCall(address caller, bytes calldata data) internal virtual {
        (bool immediate, uint32 delay) = AuthorityUtils.canCallWithDelay(
            authority(),
            caller,
            address(this),
            bytes4(data[0:4])
        );
        if (!immediate) {
            if (delay > 0) {
                _consumingSchedule = true;
                IAccessManager(authority()).consumeScheduledOp(caller, data);
                _consumingSchedule = false;
            } else {
                revert AccessManagedUnauthorized(caller);
            }
        }
    }
}
```

## Frequently Asked Questions

**Q: What problem does CMTAT's hook pattern solve?**

The same token logic may have to run under different access-control models depending on the deployment. The modules carry the functional behaviour and the base contract carries the authorization policy. This separation lets a deployment pick RBAC, a single owner, `AccessManager` or another scheme without modifying module internals, and lets auditors review the modules and the hook overrides separately.

**Q: What happens when someone calls `pause()` on a standard CMTAT deployment?**

The call goes through three steps:

- `pause()` carries the `onlyPauseManager` modifier, which calls `_authorizePause()` before the body.
- `PauseModule` gives the hook no body; a base contract in the hierarchy overrides it with an RBAC check on `PAUSER_ROLE`.
- If the caller holds the role, the body runs `_pause()`; otherwise the role check reverts and the token stays unpaused.

**Q: Why can `PauseModule` not be deployed on its own?**

Its authorization hooks `_authorizePause` and `_authorizeDeactivate` are declared without a body, so the contract is abstract. A separate contract must implement the policy by overriding them, which is the role of the base contracts.

**Q: How would a deployment switch from RBAC to OpenZeppelin `AccessManager`, and what stays unchanged?**

The modules and their hooks stay unchanged. The deployment overrides each hook so that it calls `accessManager.canCall(msg.sender, address(this), msg.sig)` and reverts when the call is not allowed. Permissions, approvers and constraints then live in the manager contract, and changing them does not touch the token modules.

**Q: How does CMTAT's pattern relate to OpenZeppelin `AccessManaged`?**

It is the same structure. `AccessManaged` exposes a `restricted` modifier that calls the internal virtual function `_checkCanCall`, and a base contract can override `_checkCanCall` to add a check. CMTAT applies the idea per operation: one modifier and one hook for each kind of sensitive action.

**Q: A team adds a new module and wants it to fit the pattern. What should it write, and what should the auditor look at?**

The module defines a modifier such as `onlyDebtManager` that calls an internal hook `_authorizeDebtManagement()`, stays agnostic to roles or ownership, and documents the expected access control in NatSpec (`@custom:access-control`). The deployment's base contract overrides the new hook with its chosen policy. The auditor reviews the module's state transitions on their own, then the small, explicit hook overrides as a separate concern.

## Gaps

The article describes the CMTAT design without pinning the version it read, and several points depend on the code or on sources it does not quote.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| The `PauseModule` excerpt declares the hooks `internal view virtual`, while the hybrid examples override `_authorizePause()` without `view`; Solidity does not let an override relax `view`, so these examples would not compile against the excerpt. | Code shown as working must compile; either the excerpt or the examples need adjusting. | `contracts/modules/wrapper/core/PauseModule.sol` in the [CMTA/CMTAT repository at commit 08b4fd02](https://github.com/CMTA/CMTAT/blob/08b4fd02d2704ce424418325ef56fa556bf193c9/contracts/modules/wrapper/core/PauseModule.sol) (2026-11-04, accessed 2026-12-29), where the hook is declared `internal virtual` without `view`. The releases v3.1.0 and v3.2.0 declare it the same way, so no checked release matches the excerpt. |
| The article names no CMTAT version or commit for its code excerpts. | The hierarchy and the hook list change between releases, so a reader cannot match the excerpts with a release. | The [CMTA/CMTAT repository](https://github.com/CMTA/CMTAT) (undated, accessed 2026-12-29); commit 08b4fd02 is the tag v3.3.0, and its `package.json` gives version 3.3.0. |
| "Another base contract in the hierarchy" overrides `_authorizePause` and `_authorizeDeactivate`, but the article does not name it. | An auditor following the article cannot find the pause policy. | At commit 08b4fd02 the overrides sit in `contracts/modules/0_CMTATBaseCore.sol`, `3_CMTATBaseRuleEngine.sol` and `3_CMTATBaseAllowlist.sol` of the [CMTA/CMTAT repository](https://github.com/CMTA/CMTAT) (accessed 2026-12-29). |
| The `AccessManager` example ignores the delay returned by `canCall`, while the `AccessManaged` excerpt consumes a scheduled operation when the delay is non-zero. | With the example as written, a function the manager allows only after a delay always reverts. | The `_checkCanCall` excerpt above and [OpenZeppelin AccessManaged](https://github.com/OpenZeppelin/openzeppelin-contracts/blob/master/contracts/access/manager/AccessManaged.sol), which the article cites. |
| The article says the schemas were generated with Surya, but the UML class diagrams look like PlantUML renderings, and the repository holds no source for them. | The diagrams cannot be regenerated for a newer CMTAT version without knowing the tool. | The tool and command used for `PauseModule.png` and `CMTATBaseAccessControl.png`; [Surya](https://github.com/ConsenSysDiligence/surya) produces the description tables. |
| [Chainlink ACE](https://chain.link/automated-compliance-engine) is named as a possible policy, but the article shows no integration. | The reader cannot tell how an external compliance engine would plug into the hooks. | Chainlink's ACE documentation, starting from the page the article links. |
| The prerequisites recall from general knowledge how Solidity orders multiple inheritance and how upgradeable initializers work. The pause interfaces were checked: at v3.3.0 `PauseModule` implements `IERC3643Pause` and `IERC7551Pause`, and also `IERC8343`. | The two Solidity points are not drawn from the article's sources. | The Solidity documentation on inheritance, and [`PauseModule.sol` at v3.3.0](https://github.com/CMTA/CMTAT/blob/v3.3.0/contracts/modules/wrapper/core/PauseModule.sol), 2026-11-04, accessed 2026-12-29. |
| The [Composable Security article](https://composable-security.com/blog/the-role-of-access-control-in-solidity-smart-contracts/) is listed in the references, but no statement in the body cites it. | A reader cannot tell what it supports. | Tie it to the motivation section or drop it from the references. |

## References

- [OpenZeppelin V5 Access Control](https://docs.openzeppelin.com/contracts/5.x/access-control#role-based-access-control)
- [OpenZeppelin AccessManaged](https://github.com/OpenZeppelin/openzeppelin-contracts/blob/master/contracts/access/manager/AccessManaged.sol)
- [Composable Security - The Role of Access Control in Solidity Smart Contracts](https://composable-security.com/blog/the-role-of-access-control-in-solidity-smart-contracts/)
- [Cursor](https://cursor.com/) and [Claude Code](https://claude.com/product/claude-code) to write the first draft of this article and review the content.

### Related articles

- [MiCA Explained — Scope, Token Categories and Timeline of Regulation (EU) 2023/1114]({{site.url_complet}}/2026/09/17/mica-explained-scope-token-categories-timeline/)
- [Solidity Modifier Patterns: Gas, Bytecode Size, and Security Trade-offs]({{site.url_complet}}/2026/02/18/solidity-modifier-patterns-gas-bytecode-security/)
- [Two Ways to Build a Permissioned Token — Centrifuge's Transfer Hook Against ERC-3643]({{site.url_complet}}/2026/08/18/centrifuge-hook-vs-erc3643/)
- [Programming proxy contracts with OpenZeppelin \| Summary]({{site.url_complet}}/2022/10/31/proxy-contract-summary/)
