---
layout: post
title: Rust for Solana - Basic knowledge
date: 2025-02-10
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: solana
tags: solana rust code code4Arena
description: "The Rust needed to read Solana programs: ownership and references, Option and Result, the ? operator, impl and traits, and Anchor's ctx, with Pump Science code."
image: /assets/article/blockchain/solana/2025-02-10-rust-solana-programming-mindmap.png
isMath: false
isMermaid: true
---

If you want to understand Solana programs, it will be easier if you already know the basic concepts of Rust programming.

During a code4Arena contest ([Pump Science](https://github.com/code-423n4/2025-01-pump-science)), I have gathered the main Rust points that I found relevant to understand the codebase. I used ChatGPT and the [rust documentation](https://doc.rust-lang.org/stable/book/title-page.html) to get a definition for each of them.

This article explores the following points, grouped into topics for clarity: `as_ref()`, `Some()` and `is_some()`, `self` and `&self`, `unwrap`, `Ok(())`, `&mut` and `&`, and the `ctx` parameter.

[TOC]

## What you need to know first

The article explains the Rust syntax itself, but its Solana examples rely on a few concepts of the Solana runtime and of Anchor.

- **Solana account model**: on Solana, programs hold no state of their own; data lives in separate accounts that each instruction must list explicitly. This is why every handler receives a set of accounts through `ctx.accounts`. The site's [Solana core concept]({{site.url_complet}}/2024/09/19/solana-core-concept/) article covers the model.
- **Anchor framework**: Anchor is a Rust framework for Solana programs that validates and deserializes the accounts of an instruction from a struct annotated with `#[derive(Accounts)]`. The `Context` type and the `ctx` parameter in the last section come from it; see the [Introduction to Solana Anchor]({{site.url_complet}}/2026/03/13/solana-anchor-introduction/).
- **Program Derived Address (PDA) and bump**: a PDA is an account address derived from seeds and a program ID, which has no private key, so only the program can sign for it. The bump is the extra seed byte that makes the derivation valid, which is what `ctx.bumps.bonding_curve` passes to the locker in the `?` operator example.
- **Mint authority and token accounts**: an SPL token mint has a mint authority allowed to create new tokens, and balances are held in token accounts, often an associated token account (ATA) derived from the owner and the mint. The Pump Science calls `revoke_mint_authority()` and `lock_ata()` act on these accounts; the [spl-token introduction]({{site.url_complet}}/2022/08/06/solana-spl-token/) shows them from the command line.
- **Lifetimes**: a Rust lifetime such as `'info` names how long a borrowed reference stays valid, so the compiler can check that the reference does not outlive its data. The Anchor structs in the examples carry `'info` because they borrow the account data passed to the instruction.
- **Generics**: a type parameter such as `T` in `Result<T, E>` or `Context<T>` lets one definition work with many concrete types. The article uses them in the `Result` enum and in Anchor's `Context` struct.

------

## Ownership and References in Rust

See also [doc.rust-lang.org - Method Syntax](https://doc.rust-lang.org/stable/book/ch05-03-method-syntax.html?highlight=self#wheres-the---operator)

### `self` and `&self`

- `self`: Refers to the instance of the struct being acted upon. It is consumed, which means the caller relinquishes ownership.
- `&self`: A borrowed reference to the instance, enabling non-destructive access.

These keywords are used primarily in method definitions, e.g.,

```rust
impl MyStruct {
    fn consume(self) { /* Ownership taken */ }
    fn borrow(&self) { /* Read-only access */ }
}
```

### `&mut` and `&`

- `&`: Represents an immutable reference to a value. Multiple immutable references can coexist.

Error example:

If you try to modify an immutable reference in your function, you will receive the following error from the compiler

> Cannot borrow `*variable_name` as mutable, as it is behind a `&` reference

- `&mut`: Represents a mutable reference. Only one mutable reference is allowed at a time.

Error example:

If you have more than one mutable reference to a value, you will have the following error:

> cannot borrow `variable_name` as mutable more than once at a time

See also [doc.rust-lang.org - References and Borrowing](https://doc.rust-lang.org/stable/book/ch04-02-references-and-borrowing.html)

### `as_ref()`

- Used to convert an `Option` or another wrapper type into a reference to its value, if it exists. For instance:

```rust
let opt: Option<String> = Some("Rust".to_string());
let ref_opt: Option<&String> = opt.as_ref();
```

This enables non-destructive access to the contained value.

Another example from [Rust - ch17-03 - design pattern](https://doc.rust-lang.org/stable/book/ch17-03-oo-design-patterns.html?highlight=as_ref#adding-approve-to-change-the-behavior-of-content)

```rust
impl Post {
    // --snip--
    pub fn new() -> Post {
        Post {
            state: Some(Box::new(Draft {})),
            content: String::new(),
        }
    }
    pub fn content(&self) -> &str {
        self.state.as_ref().unwrap().content(self)
    }
    // --snip--
}
```

------



## Option, Result, and Error Handling

### Option and Result Types

#### `Some()` and `is_some()`

- `Some(value)`: Represents the presence of a value in an `Option`.
- `is_some()`: A method to check if an `Option` contains a value. Example:

```rust
let opt = Some(10);
if opt.is_some() {
    println!("Option has a value.");
}
```

#### `unwrap()`

- Extracts the value from `Option` or `Result`.
- Panics if called on `None` or `Err`, so use with caution or in situations where failure is not possible.

```rust
let value = Some(42).unwrap(); // Panics if None
```

------

### Error Handling in Rust

The `Result` enum is defined as having two variants, `Ok` and `Err`, as follows:

```rust
enum Result<T, E> {
    Ok(T),
    Err(E),
}
```

The `T` and `E` are generic type parameters:

- `T` represents the type of the value that will be returned in a success case within the `Ok` variant
- `E` represents the type of the error that will be returned in a failure case within the `Err` variant. 

#### `Ok(())`

Represents success in a `Result` type, especially when no additional data is required. Commonly used in functions that return `Result<(), ErrorType>`.

```rust
fn example() -> Result<(), String> {
    Ok(())
}
```

See [doc.rust-lang.org - Recoverable Errors with `Result`](https://doc.rust-lang.org/stable/book/ch09-02-recoverable-errors-with-result.html?highlight=option#recoverable-errors-with-result)

----



### `?` Operator (Error Propagation)

- Used for **propagating errors** in `Result<T, E>` or `Option<T>`.
- If the operation succeeds, it unwraps the value.
- If it fails, it **returns early** with the error.

Example:

```rust
fn divide(a: i32, b: i32) -> Result<i32, String> {
    if b == 0 {
        Err("Cannot divide by zero".to_string())
    } else {
        Ok(a / b)
    }
}

fn try_divide() -> Result<(), String> {
    let result = divide(10, 2)?; // If error occurs, function exits early.
    println!("Result: {}", result);
    Ok(())
}
```

Example in Solana:

```rust
let locker = &mut ctx
            .accounts
            .into_bonding_curve_locker_ctx(ctx.bumps.bonding_curve);
// If this fails, it returns the error immediately.
locker.revoke_mint_authority()?;
locker.lock_ata()?;
```

See [pump-science-create_bonding_curve.rs#L173](https://github.com/code-423n4/2025-01-pump-science/blob/main/programs/pump-science/src/instructions/curve/create_bonding_curve.rs#L173)

## Implementing Methods and Traits with `impl`

### Using `impl` for Methods

`impl` is used to define methods for structs and enums.

Example:

```rust
struct Rectangle {
    width: u32,
    height: u32,
}

impl Rectangle {
    fn area(&self) -> u32 {
        self.width * self.height
    }
}
```

Usage:

```rust
let rect = Rectangle { width: 10, height: 5 };
println!("Area: {}", rect.area());
```

### Implementing a Trait

Rust allows defining behaviors via **traits** and implementing them with `impl`.

Example:

```rust
trait Printable {
    fn print(&self);
}

impl Printable for Rectangle {
    fn print(&self) {
        println!("Rectangle: {} x {}", self.width, self.height);
    }
}
```

Usage:

```rust
let rect = Rectangle { width: 10, height: 5 };
rect.print();
```

### Associated Functions (Static Methods)

Methods that do not require an instance.

Example:

```rust
impl Rectangle {
    fn new(width: u32, height: u32) -> Self {
        Self { width, height }
    }
}
```

Usage:

```rust
let rect = Rectangle::new(10, 5);
```

Example in Solana

```rust
impl<'info> IntoBondingCurveLockerCtx<'info> for CreateBondingCurve<'info> {
    fn into_bonding_curve_locker_ctx(
        &self,
        bonding_curve_bump: u8,
    ) -> BondingCurveLockerCtx<'info> {
        BondingCurveLockerCtx {
            bonding_curve_bump,
            mint: self.mint.clone(),
            bonding_curve: self.bonding_curve.clone(),
            bonding_curve_token_account: self.bonding_curve_token_account.clone(),
            bonding_curve_sol_escrow: self.bonding_curve_sol_escrow.clone(),
            token_program: self.token_program.clone(),
            global: self.global.clone(),
        }
    }
}
```

See [pump science - create_bonding_curve.rs#L86](https://github.com/code-423n4/2025-01-pump-science/blob/main/programs/pump-science/src/instructions/curve/create_bonding_curve.rs#L86)

## Context in Solana Programming

### `ctx`

Commonly seen in Solana programs, `ctx` often refers to a context structure containing accounts and program-specific information. This is part of the [Anchor framework](https://www.anchor-lang.com/), simplifying Solana smart contract development.

```rust
pub fn process(ctx: Context<MyAccounts>) -> Result<()> {
    // Use ctx.accounts for access
    Ok(())
}
```

See [Anchor - Instruction Context](https://www.anchor-lang.com/docs/basics/program-structure#instruction-context)

The `Context` fields can be accessed in an instruction using dot notation:

- `ctx.accounts`: The accounts required for the instruction
- `ctx.program_id`: The program's public key (address)
- `ctx.remaining_accounts`: Additional accounts not specified in the `Accounts` struct.
- `ctx.bumps`: Bump seeds for any Program Derived Address (PDA) accounts specified in the `Accounts` struct

The whole structure is available on Anchor file [context.rs](https://github.com/coral-xyz/anchor/blob/v0.30.1/lang/src/context.rs#L24)

```rust
pub struct Context<'a, 'b, 'c, 'info, T: Bumps> {
    /// Currently executing program id.
    pub program_id: &'a Pubkey,
    /// Deserialized accounts.
    pub accounts: &'b mut T,
    /// Remaining accounts given but not deserialized or validated.
    /// Be very careful when using this directly.
    pub remaining_accounts: &'c [AccountInfo<'info>],
    /// Bump seeds found during constraint validation. This is provided as a
    /// convenience so that handlers don't have to recalculate bump seeds or
    /// pass them in as arguments.
    /// Type is the bumps struct generated by #[derive(Accounts)]
    pub bumps: T::Bumps,
}
```



## Conclusion

Reading a Solana program written with Anchor takes a small set of Rust constructs, and the Pump Science code combines most of them in a few lines.

- **Ownership and references.** A method taking `self` consumes the instance, one taking `&self` borrows it. Several `&` references to a value can coexist, but only one `&mut` at a time, and the compiler rejects code that breaks either rule.
- **`as_ref()`** turns an `Option` or another wrapper into a reference to its value, so the value can be read without being consumed.
- **`Option`** holds a value or nothing: `Some(value)` marks a present value and `is_some()` tests for one.
- **`Result<T, E>`** carries a success value or an error, and `Ok(())` reports success with no data. On either type, `unwrap()` extracts the value and panics when there is none or when there is an error.
- **The `?` operator** unwraps a successful value and otherwise returns early with the error; Pump Science chains `revoke_mint_authority()?` and `lock_ata()?` so that the first failure ends the instruction.
- **`impl`** defines methods, trait implementations and associated functions such as `new`; Pump Science implements the trait `IntoBondingCurveLockerCtx` for `CreateBondingCurve` to build a locker context from the instruction's accounts.
- **Anchor's `ctx`** is a `Context<T>` that gives the handler `accounts`, `program_id`, `remaining_accounts` and the PDA `bumps` found during constraint validation.

The diagram summarises how these constructs combine in the Pump Science example: the accounts and the bump come from `ctx`, a trait method borrows the accounts to build the locker, and each `?` either continues or returns the error.

```mermaid
flowchart TD
    C["ctx: Anchor Context"] -->|"ctx.accounts"| A["Accounts struct CreateBondingCurve"]
    C -->|"ctx.bumps.bonding_curve"| B["PDA bump"]
    A -->|"trait method, borrows self"| L["into_bonding_curve_locker_ctx"]
    B --> L
    L -->|"result borrowed mutably"| K["locker: BondingCurveLockerCtx"]
    K --> R1["revoke_mint_authority()?"]
    R1 -->|"Ok"| R2["lock_ata()?"]
    R1 -->|"Err"| E["Return the error early"]
    R2 -->|"Err"| E
    R2 -->|"Ok"| N["Continue the instruction"]
```

The mindmap groups the constructs by topic:

![Mindmap of Rust for Solana covering ownership and references, Option, Result and the ? operator, methods and traits with impl, and the fields of Anchor's Context]({{site.url_complet}}/assets/article/blockchain/solana/2025-02-10-rust-solana-programming-mindmap.png)

## Annex

### Key Terms

The table defines the Rust and Anchor terms used in the article, from ownership rules to the fields of the Anchor context.

| Term | Definition |
|------|------------|
| **Ownership** | The Rust rule that each value has a single owner; a method taking `self` consumes the instance and the caller gives up ownership. |
| **Borrowing** | Accessing a value through a reference without taking ownership, with `&self` or `&` for read-only access. |
| **Immutable reference (`&`)** | A read-only reference to a value; several can coexist, and modifying through one is a compiler error. |
| **Mutable reference (`&mut`)** | A reference that allows modification; only one can exist at a time for a given value. |
| **`Option`** | The Rust type that holds either `Some(value)` or nothing (`None`). |
| **`Result`** | The Rust enum with the variants `Ok(T)` for success and `Err(E)` for failure, used for recoverable errors. |
| **`unwrap()`** | A method that extracts the value of an `Option` or `Result` and panics on `None` or `Err`. |
| **`?` operator** | An operator that unwraps a successful `Result` or `Option` and otherwise returns early from the function with the error. |
| **`impl`** | The block that defines methods and associated functions for a struct or enum, or implements a trait for it. |
| **Trait** | A set of method signatures defining a behaviour, which a type implements with `impl Trait for Type`. |
| **Associated function** | A function defined in an `impl` block that does not take `self`, called with `Type::function()`, such as a `new` constructor. |
| **Anchor `Context`** | The struct passed to an Anchor instruction as `ctx`, holding the program ID, the validated accounts, the remaining accounts and the PDA bumps. |
| **PDA** | A Program Derived Address, an account address derived from seeds and a program ID; its bump seeds are exposed in `ctx.bumps`. |

## Frequently Asked Questions

**Q: What is the difference between a method that takes `self` and one that takes `&self`?**

A method taking `self` consumes the instance: the caller gives up ownership and cannot use the value afterwards. A method taking `&self` borrows the instance through a reference and leaves it usable, which is the usual form for read-only access.

**Q: Why does the compiler reject a second `&mut` reference to the same value?**

Rust allows several immutable `&` references to coexist, but only one mutable `&mut` reference at a time. A second one triggers the error "cannot borrow `variable_name` as mutable more than once at a time"; trying to modify a value through a `&` reference is also rejected.

**Q: What does `as_ref()` return when called on an `Option<String>`?**

An `Option<&String>`: a reference to the contained value if there is one. The original `Option<String>` is not consumed, so it can still be used afterwards.

**Q: What does `Ok(())` mean in a function that returns `Result<(), String>`?**

It is the success variant of `Result` carrying the unit value `()`, which means the function succeeded and has no data to return. A failure would return `Err` with a `String` describing the error.

**Q: When is `unwrap()` acceptable, and what does the `?` operator do instead?**

The two handle a failure differently:

- **`unwrap()`** extracts the value of an `Option` or `Result` and panics on `None` or `Err`, so it fits situations where failure is not possible.
- **`?`** extracts the value on success and otherwise returns early from the function with the error, leaving the caller to handle it.

In a Solana instruction, `?` turns a failed call into an error returned by the instruction rather than a panic.

**Q: In the Pump Science example, what happens if `revoke_mint_authority()` fails?**

The `?` after the call returns the error immediately, so `lock_ata()` is never called and the instruction ends with that error. Only if `revoke_mint_authority()` succeeds does execution reach `lock_ata()?`, which applies the same rule.

**Q: What does Anchor's `ctx` contain, and where do the values in `ctx.bumps` come from?**

`ctx` is a `Context<T>` with four fields:

- **`program_id`**: the address of the executing program.
- **`accounts`**: the deserialized and validated accounts of the `Accounts` struct.
- **`remaining_accounts`**: extra accounts that are neither deserialized nor validated.
- **`bumps`**: the bump seeds of the PDA accounts.

The bumps are found during constraint validation, and their type is the bumps struct generated by `#[derive(Accounts)]`.

**Q: What is the difference between a method and an associated function in an `impl` block?**

A method takes `self` or `&self` and is called on an instance (`rect.area()`). An associated function takes no `self` and is called on the type (`Rectangle::new(10, 5)`), which is the usual form of a constructor.

## Gaps

The article is a set of notes taken during a code review, so several points rest on unpinned code or on definitions that were not checked against a primary reference.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| The definitions were drafted with ChatGPT and the Rust book, as the introduction says, and not each checked against the language reference. | A definition written by a model can be imprecise in ways the examples do not show. | [The Rust Programming Language](https://doc.rust-lang.org/stable/book/title-page.html), the chapters linked in each section. |
| The Pump Science links point to the `main` branch with line numbers (`#L86`, `#L173`), not to a pinned commit. | If the repository changes, the links can show different code than the article quotes. | The [Pump Science contest repository](https://github.com/code-423n4/2025-01-pump-science), pinned to the commit of the contest. |
| The Anchor `Context` struct is quoted from the v0.30.1 tag, and the Anchor version used by Pump Science is not stated. | The struct's fields or comments may differ in the version the program compiles against. | Anchor [context.rs at v0.30.1](https://github.com/coral-xyz/anchor/blob/v0.30.1/lang/src/context.rs#L24) and the Anchor version in the Pump Science manifest. |
| The two compiler error messages are quoted without the code that triggers them or the compiler version. | Reproduced with rustc 1.95.0 on 2026-12-29: the second message matches the quote (error E0499), while the first starts in lower case, "cannot borrow `*variable_name` as mutable, as it is behind a `&` reference" (error E0596), not "Cannot". | The [rustc error index](https://doc.rust-lang.org/error_codes/error-index.html) entries E0596 and E0499 (undated, accessed 2026-12-29). |
| The prerequisite bullets (Solana account model, PDA and bump, mint authority and token accounts, lifetimes, generics) come from general knowledge, not from a cited source. | They frame how the reader reads the Solana examples. | The site's articles linked in that section and the Rust book chapters on lifetimes and generics. |
| The `?` section says the operator works on `Result` and `Option` without stating that the enclosing function must return a compatible type. | The Rust book states the rule: `?` can only be used in a function whose return type is compatible with the value it is applied to, so `?` on a `Result` needs a function returning `Result` and `?` on an `Option` one returning `Option`; the operator does not convert one into the other. rustc 1.95.0 rejects the mix with error E0277. | The section "Where to Use the `?` Operator" of [Recoverable Errors with `Result`](https://doc.rust-lang.org/stable/book/ch09-02-recoverable-errors-with-result.html#where-to-use-the--operator) in the Rust book (undated, accessed 2026-12-29). |

## References

### Analyzed source

- [code-423n4/2025-01-pump-science](https://github.com/code-423n4/2025-01-pump-science), branch `main`, revision not pinned: [create_bonding_curve.rs#L86](https://github.com/code-423n4/2025-01-pump-science/blob/main/programs/pump-science/src/instructions/curve/create_bonding_curve.rs#L86) and [create_bonding_curve.rs#L173](https://github.com/code-423n4/2025-01-pump-science/blob/main/programs/pump-science/src/instructions/curve/create_bonding_curve.rs#L173)

### Rust documentation

- [The Rust Programming Language](https://doc.rust-lang.org/stable/book/title-page.html)
- [Method Syntax](https://doc.rust-lang.org/stable/book/ch05-03-method-syntax.html?highlight=self#wheres-the---operator)
- [References and Borrowing](https://doc.rust-lang.org/stable/book/ch04-02-references-and-borrowing.html)
- [Implementing an Object-Oriented Design Pattern (ch17-03)](https://doc.rust-lang.org/stable/book/ch17-03-oo-design-patterns.html?highlight=as_ref#adding-approve-to-change-the-behavior-of-content)
- [Recoverable Errors with `Result`](https://doc.rust-lang.org/stable/book/ch09-02-recoverable-errors-with-result.html?highlight=option#recoverable-errors-with-result)

### Anchor

- [Anchor framework](https://www.anchor-lang.com/)
- [Anchor - Instruction Context](https://www.anchor-lang.com/docs/basics/program-structure#instruction-context)
- [coral-xyz/anchor, `lang/src/context.rs` at tag v0.30.1](https://github.com/coral-xyz/anchor/blob/v0.30.1/lang/src/context.rs#L24)

### Related articles

- [Introduction to Solana Anchor — Core Concepts and Testing]({{site.url_complet}}/2026/03/13/solana-anchor-introduction/)
- [Solana Core Concept]({{site.url_complet}}/2024/09/19/solana-core-concept/)
- [Solana Programs - Basic Security with Anchor]({{site.url_complet}}/2024/08/20/solana-smart-contract-basic-security/)
- [Introduction to Solana and the spl-token command line]({{site.url_complet}}/2022/08/06/solana-spl-token/)
- [Fuzzing Solana Programs with Trident]({{site.url_complet}}/2026/03/13/fuzzing-solana-programs-with-trident/)
- [Three Launchpad Bugs from the Bio Protocol Solana Audits - Stranded Supply, Refund Races and Dust Denial of Service]({{site.url_complet}}/2026/09/22/bio-launchpad-solana-audit-findings/)
