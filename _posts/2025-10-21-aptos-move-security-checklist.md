---
layout: post
title: Aptos Move Security Checklist
date:   2025-10-21
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: blockchain
tags: aptos move
description: "Security checklist for Aptos Move modules, summarised from the Aptos Move Security Guidelines: access control, generics, abilities, arithmetic and more."
image: /assets/article/blockchain/aptos/2025-10-21-aptos-move-security-checklist-mindmap.png
isMath: false
isMermaid: true
---

Aptos is a blockchain whose smart contracts are written in Move, a language in which the type system and a set of abilities decide whether a value can be copied, discarded or stored. Most of the checks below rely on those language rules, on Move's visibility levels and on Aptos objects.

This article is a summary of the Aptos Documentation [Move Security Guidelines](https://aptos.dev/build/smart-contracts/move-security-guidelines) made with ChatGPT, written as a checklist to run against a Move module.

[TOC]

## What you need to know first

The checklist assumes the following Move and Aptos mechanisms, which it uses without developing them:

- **Modules and global storage.** Aptos code is published as Move modules, and persistent data lives in global storage as resources stored under an address. The operations `move_to`, `move_from` and `borrow_global` publish, remove and read a resource of a given type at an address.
- **`signer`.** A `&signer` argument represents the account that signed the transaction, and `signer::address_of` returns its address. Access control in Move compares addresses obtained this way with the owner of the data being accessed.
- **Aptos objects.** An object is a set of resources stored at its own address, with an owner that can be an account or another object. Creating one returns a `ConstructorRef`, from which capabilities such as transfer or extension rights are derived.
- **Generics and phantom type parameters.** A Move function or struct can take a type parameter, and a caller chooses it. A `phantom` parameter is not used in the struct's fields; it only distinguishes types, such as a coin type, so that values of different instantiations cannot be mixed.
- **Flash loan.** A loan that must be borrowed and repaid within a single transaction. The checklist uses it as the example where the returned asset must have the same type as the borrowed one.
- **Front-running and oracle manipulation.** Front-running is getting a transaction executed before a pending one to profit from it. Oracle manipulation means moving the price source a protocol reads, for example a single pool's spot price, to make the protocol act on a wrong price.

## Checklist

### Access Control

-  Verify signer ownership of all objects passed to functions.
-  Use `object::owner(&obj) == address_of(user)` before granting access to resources.
-  Restrict global storage access to the signer’s own address (`move_from` / `borrow_global` using `signer::address_of`).
-  Avoid exposing sensitive objects to any user or function.

### Function Visibility

-  Start all functions as `private` by default.
-  Use `entry` for functions callable via Aptos CLI/SDK.
  - Implement proper access control if required
-  Use `public(friend)` for functions accessible only by trusted modules.
-  Apply `#[view]` to read-only functions that should not modify state.
-  Confirm no sensitive logic is exposed through `public` functions unnecessarily.

**Reminder:**

|                | Module itself | Other Modules                              | Aptos CLI/SDK |
| -------------- | ------------- | ------------------------------------------ | ------------- |
| private        | &#x2611;      | &#x2612;                                   | &#x2612;      |
| public(friend) | &#x2611;      | &#x2611;if friend<br /> &#x2612; otherwise | &#x2612;      |
| public         | &#x2611;      | &#x2611;                                   | &#x2612;      |
| entry          | &#x2611;      | &#x2612;                                   | &#x2611;      |

### Type Safety and Generics

-  Validate generic types explicitly; do not trust unchecked generics.
-  Use phantom type parameters to enforce type constraints where necessary.
-  Ensure loaned or returned assets match the original type (e.g., flash loans).

### Resource Management & Unbounded Execution

-  Avoid loops over globally shared structures with unbounded entries.
-  Store user-specific assets in individual user accounts.
-  Separate module/package objects from user objects to prevent interference.
-  Use efficient data structures (e.g., `SmartTable`) for large collections.

### Move Abilities

-  Assign `copy` only where duplication of data is safe.
-  Assign `drop` only to resources that can be safely discarded.
-  Assign `store` only to data meant to be held inside other structs in global storage (a top-level resource needs `key`).
-  Assign `key` only to resources that need to be globally accessible.

**Reminder:**

| Ability | Description                                                  |
| ------- | ------------------------------------------------------------ |
| copy    | Permits the duplication of values, allowing them to be used multiple times within the contract. |
| drop    | Allows values to be dropped (discarded) when they go out of scope; a type without `drop` must be explicitly consumed, so an asset cannot be lost by accident. |
| store   | Allows values to exist inside a struct in global storage; storing a value at the top level of an account (`move_to`) requires `key`. |
| key     | Grants data the ability to serve as a key in global storage operations, important for data retrieval and manipulation. |

### Arithmetic Safety

-  Handle integer truncation for division; ensure fees or calculations cannot round down to zero.
-  Consider integer overflow/underflow; `+`, `-`, `*` abort on overflow, `/` aborts on divide-by-zero.
-  Avoid left-shift operations that exceed integer capacity.

### Aptos Objects

-  ConstructorRef leak
   -  When creating objects ensure to never expose publicly the object’s `ConstructorRef` as it allows adding resources to an object.

-  Keep objects in separate accounts when multiple objects are created together.
-  Prevent ownership leaks or unauthorized transfers of grouped objects.

### Business Logic Security

- **Front-running**
  -  Avoid multi-transaction sequences that can be manipulated.
  -  Combine state changes in a single transaction where possible.
- **Price Oracle Manipulation**
  -  Use multiple oracles to determine prices.
  -  Implement fallback mechanisms if primary oracle fails.
- **Token Identifier Collision**
  - When dealing with tokens, ensure that the method for comparing token structs to establish a deterministic ordering does not lead to collisions. 
  - Use unique `object::object_address` identifiers rather than concatenated strings.

## Conclusion

The Aptos Move Security Guidelines reduce to a set of checks that each stand between a caller and a failure of the module. Grouped by what they protect:

- **Who can call a function and touch the data.** Functions start `private` and are opened only as far as needed (`entry` with its own access control, `public(friend)` for trusted modules); every object passed in has its owner checked against the signer, global storage is accessed at the signer's own address, and an object's `ConstructorRef` is never exposed, since it allows adding resources to the object.
- **What a value can do.** Generic type parameters are validated, phantom type parameters keep different instantiations apart, a flash loan checks that the returned asset has the borrowed type, and each of `copy`, `drop`, `store` and `key` is granted only where duplicating, discarding or storing the value is safe.
- **How much work a call can trigger.** Loops over shared structures with unbounded entries are avoided; user assets are kept in user accounts, apart from the module's own objects, and large collections use structures such as `SmartTable`.
- **Arithmetic.** `+`, `-` and `*` abort on overflow and `/` on a zero divisor, but integer division truncates without aborting, so a fee can round down to zero; left shifts must stay within the integer's capacity.
- **Business logic.** State changes are combined in one transaction where possible against front-running, prices come from several oracles with a fallback, and tokens are identified by `object::object_address` rather than concatenated strings.

The diagram follows a call through these checks in the order a reviewer can apply them, from the function's visibility to the business rules.

```mermaid
flowchart TD
    CALL["Transaction or module calls a function"] --> VIS{"Visibility: private by default, entry or public(friend) only where needed"}
    VIS --> OWN{"Signer owns the objects and the storage address"}
    OWN --> TYPES{"Generic types validated, returned asset has the borrowed type"}
    TYPES --> ABIL{"copy, drop, store, key granted only where safe"}
    ABIL --> LOOP{"No loop over an unbounded shared structure"}
    LOOP --> ARITH{"No rounding to zero, no overflowing shift"}
    ARITH --> BIZ{"Single transaction, several oracles, object_address identifiers"}
    BIZ --> OK["Call proceeds"]
    OWN -. "ConstructorRef exposed" .-> LEAK["Resources can be added to the object by others"]
    ARITH -. "Fee truncated" .-> ZERO["Fee rounds down to zero"]
```

![Mindmap of the Aptos Move security checklist covering access control, function visibility, type safety and generics, resource management, Move abilities, arithmetic safety, Aptos objects and business logic]({{site.url_complet}}/assets/article/blockchain/aptos/2025-10-21-aptos-move-security-checklist-mindmap.png)

## Annex

### Key Terms

The table defines the Move and Aptos terms the checklist uses, from the language itself to the Aptos-specific structures and attack names.

| Term | Definition |
|------|------------|
| **Move** | The smart contract language used on Aptos, whose type system and abilities control how values can be copied, discarded and stored. |
| **Module** | A unit of published Move code that defines structs and functions and controls who may call them through visibility. |
| **Global storage** | The on-chain storage where resources are kept under addresses and accessed with `move_from` or `borrow_global`. |
| **Resource** | A struct value held in global storage; access to it must be restricted to its owner. |
| **`signer`** | The value that represents the transaction's signing account; `signer::address_of` gives the address used in ownership checks. |
| **`entry` function** | A function that can be called from the Aptos CLI or SDK as a transaction, which needs its own access control. |
| **`public(friend)`** | A visibility that lets only the modules declared as friends call a function. |
| **`#[view]`** | An attribute for read-only functions that should not modify state. |
| **Abilities** | The `copy`, `drop`, `store` and `key` markers that decide whether a type can be duplicated, discarded, held inside a struct in global storage or used as a key in it. |
| **Phantom type parameter** | A type parameter that is not used in a struct's fields and only serves to enforce type constraints. |
| **`SmartTable`** | An Aptos data structure for large collections, recommended over loops on shared structures with unbounded entries. |
| **Aptos object** | A set of resources at its own address with an owner, whose ownership must be checked with `object::owner` before access is granted. |
| **`ConstructorRef`** | The reference returned when an object is created, which allows adding resources to it and must never be exposed publicly. |
| **Integer truncation** | The rounding down of integer division, which can make a fee or a calculation round to zero. |
| **Price oracle manipulation** | Making a protocol act on a wrong price by moving its price source, mitigated by using several oracles and a fallback. |
| **Token identifier collision** | Two different tokens producing the same identifier when it is built from concatenated strings, avoided by using `object::object_address`. |

## Frequently Asked Questions

**Q: Which visibility should a new Move function get?**

`private`, by default. It is then opened only as far as its callers need:

- `entry` when it must be callable from the Aptos CLI or SDK, with its own access control if required;
- `public(friend)` when only trusted modules declared as friends should call it;
- `public` only when no sensitive logic is exposed by doing so.

A read-only function also gets `#[view]`.

**Q: How does a module check that a caller may use an object or a resource?**

For an object, it compares `object::owner(&obj)` with `signer::address_of(user)` before granting access. For a resource in global storage, it calls `move_from` or `borrow_global` at the address returned by `signer::address_of`, so a caller can only reach the data stored under its own account.

**Q: Why must a flash loan check the type of the asset that is returned?**

The type parameter of a generic function is chosen by the caller. If the repayment path does not tie the returned asset to the type that was borrowed, a caller can borrow one asset and return another of a different type. Phantom type parameters, such as a coin type, make two instantiations distinct types, so their values cannot be mixed when the signature uses the same parameter for the borrowed and the returned asset.

**Q: Which abilities matter when a struct represents an asset?**

- **`key`** is needed to store the struct at the top level of an account with `move_to`.
- **`store`** lets it be held inside another struct in global storage.
- **`drop`** should usually be absent: a type without `drop` must be explicitly consumed, so the asset cannot be lost by accident.
- **`copy`** is granted only where duplicating the value is safe, which excludes an asset.

**Q: Move aborts on arithmetic overflow. Why does the checklist still have an arithmetic section?**

The aborts cover `+`, `-` and `*` on overflow and `/` on a zero divisor, but integer division also truncates, which does not abort: a fee computed on a small amount can round down to zero. Left shifts are a separate item: according to the guidelines, a left shift that overflows does not abort, so the bits pushed out are lost and the result is wrong (see the Gaps section).

**Q: Why is a leaked `ConstructorRef` a problem, and what is the related advice on grouped objects?**

The `ConstructorRef` returned when an object is created allows adding resources to that object, and capabilities such as transfer rights are derived from it, so a module that exposes it publicly lets others change an object it should control. For objects created together, the checklist adds two points: keep them in separate accounts, and prevent ownership leaks or unauthorized transfers of the group.

**Q: Why should a token identifier be an object address rather than a concatenated string?**

Two different tokens can produce the same string when their identifier is built by concatenating fields, and a deterministic ordering of token structs then compares them as equal. `object::object_address` is unique per object, so it cannot collide in the same way.

## Gaps

The points below are open in the article or its source and should be checked before using the checklist for a review.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The checklist is a ChatGPT summary of the guidelines, and the article does not record when the guidelines were read or whether every section was covered. | A check that was dropped, merged or reworded in the summary would be missing from a review that relies on this list. | Compare each item with the [Move Security Guidelines](https://aptos.dev/build/smart-contracts/move-security-guidelines) and add the sections the summary does not cover. |
| The visibility table treats `entry` as a level of its own and has no row for a function that is both `public` and `entry`. | `entry` can be combined with `public` or `public(friend)`. A `public entry` function can be called from other modules as well as from the CLI or SDK, and a `public(friend) entry` function from its friend modules, so the table's "no" holds only for a private `entry` function. | The `entry` modifier section of the Move book, which shows another module calling a `public entry fun` and rejecting a call to a private one ([functions.md](https://github.com/aptos-labs/aptos-core/blob/9406d1cf2bab4bc390f8138cf5988d3e9349481c/third_party/move/documentation/book/src/functions.md), aptos-core commit `9406d1c` of 2026-12-21, accessed 2026-12-29), and the visibility section of the [Move Security Guidelines](https://aptos.dev/build/smart-contracts/move-security-guidelines) (undated, accessed 2026-12-29). |
| The checklist asks to avoid left shifts that exceed integer capacity, but does not say what Move does in that case. | A left shift that pushes bits past the top of the type does not abort: the high bits are lost and the result is wrong. Move aborts a shift only when the shift amount is greater than or equal to the bit width of the type (8 for `u8`, 64 for `u64`). | The arithmetic section of the [Move Security Guidelines](https://aptos.dev/build/smart-contracts/move-security-guidelines) (undated, accessed 2026-12-29), and the bit shift rules of the Move book ([primitive-types.md](https://github.com/aptos-labs/aptos-core/blob/9406d1cf2bab4bc390f8138cf5988d3e9349481c/third_party/move/documentation/book/src/primitive-types.md), commit `9406d1c` of 2026-12-21, accessed 2026-12-29). |
| The token identifier collision item gives no example of a colliding ordering. | Without an example, a reviewer cannot tell which comparison code is affected. | The token identifier collision section of the [Move Security Guidelines](https://aptos.dev/build/smart-contracts/move-security-guidelines). |
| The oracle items ask for several oracles and a fallback, without saying how prices are combined or when the fallback takes over. | Both choices decide whether the mitigation works under manipulation. | The price oracle section of the [Move Security Guidelines](https://aptos.dev/build/smart-contracts/move-security-guidelines). |
| "Avoid exposing sensitive objects to any user or function" does not say which objects count as sensitive. | The item cannot be checked as written. | The access control section of the [Move Security Guidelines](https://aptos.dev/build/smart-contracts/move-security-guidelines). |
| The prerequisites and the introduction recall Move and Aptos mechanisms from general knowledge (objects and their owners, the capabilities derived from a `ConstructorRef`, phantom parameters, flash loans, front-running). | They frame how the checks are read and have no cited source in the article. | The Aptos objects documentation and [The Move on Aptos Book](https://aptos-labs.github.io/move-book/generics-and-abilities.html). |

## References

- [Move Security Guidelines](https://aptos.dev/build/smart-contracts/move-security-guidelines)
- [The Move on Aptos Book - Generics and Type Abilities](https://aptos-labs.github.io/move-book/generics-and-abilities.html)
- Aptos Labs, The Move book, [Functions, `entry` modifier](https://github.com/aptos-labs/aptos-core/blob/9406d1cf2bab4bc390f8138cf5988d3e9349481c/third_party/move/documentation/book/src/functions.md), aptos-core commit `9406d1c` (2026-12-21), accessed 2026-12-29
- Aptos Labs, The Move book, [Primitive types, bit shifts](https://github.com/aptos-labs/aptos-core/blob/9406d1cf2bab4bc390f8138cf5988d3e9349481c/third_party/move/documentation/book/src/primitive-types.md), aptos-core commit `9406d1c` (2026-12-21), accessed 2026-12-29
- ChatGPT to summarize the documentation

### Related articles

- [The Technical Concepts Behind the 2024 Crypto Hacks]({{site.url_complet}}/2026/10/07/crypto-hacks-2024-technical-concepts/)
- [Smart Contract Security on Cardano: What the eUTXO Model Removes and What Remains]({{site.url_complet}}/2026/07/16/cardano-smart-contract-security/)
