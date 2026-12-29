---
layout: post
title: Introduction to Solana Anchor — Core Concepts and Testing
date: 2026-03-13
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: blockchain solana
tags: solana anchor rust smart-contract testing litesvm mollusk pda cpi
description: "Anchor for Solana programs in Rust: its four macros, account validation, the IDL, PDAs, CPIs, custom errors, and testing with LiteSVM and Mollusk."
image: /assets/article/blockchain/solana/2026-03-13-solana-anchor-introduction-mindmap.png
isMath: false
isMermaid: true
---

Anchor is the leading framework for writing Solana programs in Rust. Its macros replace the repetitive account-handling code of a native program, it enforces security checks automatically, and generates a standardized IDL that client applications can consume. This article walks through the core concepts every Anchor developer needs to understand, ending with the testing ecosystem.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes a reader who knows Rust and what a blockchain program is; the points below are the Solana mechanisms Anchor builds on without the article explaining them.

- **Accounts and owners.** Solana programs are stateless: data lives in accounts, each account records the program that owns it, and only that owner can change its data. Every Anchor account type and constraint is a check on these fields; the [Solana Core Concept]({{site.url_complet}}/2024/09/19/solana-core-concept/) article covers the account model.
- **Instructions.** A client calls a program with an instruction made of the program ID, the list of accounts it will read or write, and a byte string of instruction data. A transaction carries one or more instructions, and the CPI section reuses the same three elements.
- **Program IDs and keypairs.** A program is deployed at the public key of an Ed25519 keypair, which is why `declare_id!` must match the keypair file the build generates.
- **Rent and account space.** Creating an account means allocating a fixed number of bytes and funding it with lamports in proportion to that size, paid by a signer. This is what the `init`, `payer` and `space` constraints express.
- **The System Program.** A built-in program that creates accounts and transfers lamports out of the accounts it owns, such as wallets, to any account; the CPI examples call its `transfer` instruction.
- **Borsh.** A binary serialisation format with a deterministic layout per type, which Anchor uses to encode instruction arguments and account data. Its field sizes are what the `space` calculation adds up.
- **Compute units.** Each transaction has a budget of compute units (CUs) that limits how much work a program can do; Mollusk's bencher measures how many a given instruction consumes.

## Program Structure

An Anchor program is a Rust crate annotated with four macros that together define the full on-chain interface.

```rust
use anchor_lang::prelude::*;

declare_id!("11111111111111111111111111111111");

#[program]
mod hello_anchor {
    use super::*;

    pub fn initialize(ctx: Context<Initialize>, data: u64) -> Result<()> {
        ctx.accounts.new_account.data = data;
        msg!("Changed data to: {}!", data);
        Ok(())
    }
}

#[derive(Accounts)]
pub struct Initialize<'info> {
    #[account(init, payer = signer, space = 8 + 8)]
    pub new_account: Account<'info, NewAccount>,
    #[account(mut)]
    pub signer: Signer<'info>,
    pub system_program: Program<'info, System>,
}

#[account]
pub struct NewAccount {
    data: u64,
}
```

### `declare_id!`

Declares the on-chain address of the program. The value must match the public key of the keypair generated at `/target/deploy/<program_name>.json`. After cloning a repository, always run:

```bash
anchor keys sync
```

This re-aligns `declare_id!` with the locally-generated keypair, preventing silent mismatches.

### `#[program]`

Marks the module containing all instruction handlers. Every `pub fn` inside this module becomes an on-chain instruction callable by clients. Each handler signature follows the pattern:

```rust
pub fn instruction_name(ctx: Context<AccountsStruct>, arg1: T, ...) -> Result<()>
```

The `Context<T>` type exposes:
- `ctx.accounts` — the validated and deserialized accounts
- `ctx.program_id` — the program's public key
- `ctx.bumps` — bump seeds for any PDA accounts in the struct
- `ctx.remaining_accounts` — extra accounts not declared in the struct

### `#[derive(Accounts)]`

Applied to a struct to specify all accounts an instruction requires. Anchor automatically validates each account against the declared constraints before the instruction logic runs.

Account types used in field declarations include:
- `Account<'info, T>` — a program-owned account deserializing to type `T`
- `Signer<'info>` — an account that must sign the transaction
- `SystemAccount<'info>` — an account owned by the System Program
- `Program<'info, T>` — a program account (e.g. `Program<'info, System>`)

### `#[account]`

Defines the data layout of a custom account type. This macro:
1. **Assigns program ownership**: the account's owner is set to the current program at initialization.
2. **Sets an 8-byte discriminator**, prepended to account data, computed as the first 8 bytes of `sha256("account:<AccountName>")`. Used to validate account type at deserialization.
3. **Handles serialization/deserialization**: account data is automatically encoded and decoded via Borsh.

Because of the discriminator, `space` must always be `8 + <sum of field sizes>`:

```rust
#[account(init, payer = signer, space = 8 + 8)] // 8 discriminator + 8 for u64
pub new_account: Account<'info, NewAccount>,
```

---

## The IDL File

Running `anchor build` produces `/target/idl/<program-name>.json`, an Interface Description Language file. It lists every instruction with its name, accounts and parameters, and every account type with its name and fields. The Anchor TypeScript/JavaScript client reads this file to:
- Auto-resolve account addresses (especially PDAs)
- Encode instruction data correctly
- Decode account data returned from the chain

Discriminators are embedded in the IDL as of Anchor v0.30. The instruction discriminator is:

```
sha256("global:<instruction_name>")[0..8]
```

---

## Program Derived Addresses (PDAs)

PDAs are addresses derived deterministically from a set of seeds and a program ID. They fall off the Ed25519 curve, meaning no private key exists for them: only the program whose ID was used to derive the PDA can sign on their behalf, by providing the original seeds via `invoke_signed`.

### Defining a PDA in an Accounts struct

```rust
#[derive(Accounts)]
pub struct MyInstruction<'info> {
    pub signer: Signer<'info>,
    #[account(
        seeds = [b"hello_world", signer.key().as_ref()],
        bump,
    )]
    pub pda_account: SystemAccount<'info>,
}
```

The `seeds` and `bump` constraints are always used together. Anchor derives the PDA on-chain during account validation and checks that the provided address matches. The optional `seeds::program` constraint overrides the program ID used for derivation, which is needed when validating a PDA owned by a different program.

Because PDA seeds are encoded in the IDL, the Anchor TypeScript client can auto-resolve the address without manual computation in most cases. For explicit client-side derivation:

```typescript
const [pda] = PublicKey.findProgramAddressSync(
  [Buffer.from("hello_world"), wallet.publicKey.toBuffer()],
  program.programId,
);
```

### PDA as storage account

To initialize a PDA account that stores data:

```rust
#[account(
    init,
    payer = signer,
    space = 8 + 32,
    seeds = [b"vault", signer.key().as_ref()],
    bump,
)]
pub vault: Account<'info, VaultData>,
```

---

## Cross-Program Invocations (CPIs)

A CPI allows one program to invoke an instruction on another program. It mirrors the same three-element pattern as any instruction: program ID, accounts, instruction data.

### Basic CPI

```rust
use anchor_lang::system_program::{transfer, Transfer};

pub fn sol_transfer(ctx: Context<SolTransfer>, amount: u64) -> Result<()> {
    let cpi_context = CpiContext::new(
        ctx.accounts.system_program.to_account_info(),
        Transfer {
            from: ctx.accounts.sender.to_account_info(),
            to: ctx.accounts.recipient.to_account_info(),
        },
    );
    transfer(cpi_context, amount)?;
    Ok(())
}

#[derive(Accounts)]
pub struct SolTransfer<'info> {
    #[account(mut)]
    sender: Signer<'info>,
    #[account(mut)]
    recipient: SystemAccount<'info>,
    system_program: Program<'info, System>,
}
```

`CpiContext::new` takes the target program's `AccountInfo` and a struct implementing the `Accounts` trait for that instruction.

### CPI with PDA Signer

When the sending account is a PDA, the program must explicitly authorize it by providing the seeds used to derive it:

```rust
pub fn sol_transfer_from_pda(ctx: Context<SolTransferPda>, amount: u64) -> Result<()> {
    let bump = ctx.bumps.pda_account;
    let signer_seeds: &[&[&[u8]]] = &[&[
        b"pda",
        ctx.accounts.recipient.key().as_ref(),
        &[bump],
    ]];

    let cpi_context = CpiContext::new(
        ctx.accounts.system_program.to_account_info(),
        Transfer {
            from: ctx.accounts.pda_account.to_account_info(),
            to: ctx.accounts.recipient.to_account_info(),
        },
    ).with_signer(signer_seeds);

    transfer(cpi_context, amount)?;
    Ok(())
}
```

The bump is retrieved via `ctx.bumps.<field_name>`; Anchor stores it during constraint validation so it does not need to be recalculated or passed as an argument.

---

## Custom Errors

All instruction handlers return Anchor's `Result<()>` type. Custom errors are defined with the `#[error_code]` attribute, which assigns numeric codes starting at **6000**:

```rust
#[error_code]
pub enum MyError {
    #[msg("Value must be below 100")]
    ValueTooLarge,
    #[msg("Value must be above 0")]
    ValueTooSmall,
}
```

### Throwing errors

Use `err!` for explicit returns:

```rust
if data > 100 {
    return err!(MyError::ValueTooLarge);
}
```

Use `require!` macros for concise guard clauses:

```rust
require!(data <= 100, MyError::ValueTooLarge);
require!(data > 0,    MyError::ValueTooSmall);
```

Available `require!` variants:

| Macro | Condition enforced |
|---|---|
| `require!(cond, err)` | `cond` is true |
| `require_eq!(a, b, err)` | `a == b` (non-pubkey) |
| `require_neq!(a, b, err)` | `a != b` (non-pubkey) |
| `require_keys_eq!(a, b, err)` | `a == b` (pubkeys) |
| `require_keys_neq!(a, b, err)` | `a != b` (pubkeys) |
| `require_gt!(a, b, err)` | `a > b` |
| `require_gte!(a, b, err)` | `a >= b` |

The TypeScript client receives a structured error response including the error code, message, file, and line number, so a failing call points to the line that raised the error.

---

## Testing

Anchor programs can be tested at several levels of fidelity. The right choice depends on the trade-off between speed and closeness to a live validator.

| Framework | Language | Speed | When to use |
|---|---|---|---|
| **LiteSVM** | Rust, TS/JS, Python | Very fast | Most unit and integration tests |
| **Mollusk** | Rust only | Fastest | Single-instruction unit tests, CU benchmarking |
| `solana-test-validator` | Any | Slow | Tests requiring real RPC behaviour |

### LiteSVM

LiteSVM runs an in-process Solana VM optimized for program testing. It is significantly faster than `solana-program-test` or `solana-test-validator` and requires no external process.

**Installation:**

```toml
[dev-dependencies]
litesvm = "*"
```

**Basic pattern:**

```rust
use litesvm::LiteSVM;
use solana_keypair::Keypair;
use solana_signer::Signer;

let mut svm = LiteSVM::new();
let payer = Keypair::new();
svm.airdrop(&payer.pubkey(), 1_000_000_000).unwrap();

// Deploy the compiled program
svm.add_program_from_file(program_id, "target/deploy/my_program.so").unwrap();

let blockhash = svm.latest_blockhash();
// Build and send a transaction...
let meta = svm.send_transaction(tx).unwrap();
assert_eq!(meta.logs[1], "Program log: expected message");
```

**Clock manipulation (time travel):**

Many programs gate behaviour behind time. LiteSVM allows overriding the `Clock` sysvar directly:

```rust
use solana_clock::Clock;

let mut clock = svm.get_sysvar::<Clock>();
clock.unix_timestamp = 1_700_000_000; // set to a specific timestamp
svm.set_sysvar::<Clock>(&clock);

// Jump to a future slot
svm.warp_to_slot(500);
```

**Writing arbitrary accounts:**

LiteSVM allows injecting account state that would be impossible to create through normal program execution, for example giving an account a large USDC balance without holding the mint authority:

```rust
use litesvm::LiteSVM;
use solana_account::Account;

svm.set_account(
    associated_token_address,
    Account {
        lamports: 1_000_000_000,
        data: serialized_token_account_bytes.to_vec(),
        owner: spl_token::ID,
        executable: false,
        rent_epoch: 0,
    },
).unwrap();
```

**Simulate before executing:**

```rust
let sim_res = svm.simulate_transaction(tx.clone()).unwrap();
let meta = svm.send_transaction(tx).unwrap();
assert_eq!(sim_res.meta, meta);
```

**Pulling programs from mainnet/devnet:**

```bash
solana program dump <ADDRESS> target/deploy/my_program.so
```

Use `solana account <ADDRESS>` to dump account state to a file for use in tests.

### Mollusk

Mollusk is a minimal test harness that provisions the SVM execution pipeline directly, without an AccountsDB, Bank, or any Agave runtime component. It is the fastest available option for testing a single instruction in isolation.

The trade-off: all accounts must be provided explicitly since there is no backing store to load them from.

**Installation:**

```toml
[dev-dependencies]
mollusk-svm = "*"
```

**Single instruction with validation:**

```rust
use mollusk_svm::{Mollusk, result::Check};
use solana_sdk::system_instruction;

let mollusk = Mollusk::new(&program_id, "my_program");

mollusk.process_and_validate_instruction(
    &instruction,
    &accounts, // &[(Pubkey, Account)]
    &[
        Check::success(),
        Check::compute_units(450),
        Check::account(&recipient_key)
            .lamports(expected_lamports)
            .build(),
    ],
);
```

**Instruction chains:**

```rust
mollusk.process_and_validate_instruction_chain(
    &[
        (&ix_one, &[Check::success()]),
        (&ix_two, &[Check::success(), Check::account(&key).lamports(100).build()]),
    ],
    &initial_accounts,
);
```

Note: Mollusk instruction chains do not enforce transaction-level constraints (size, loaded account limits). They are for testing program logic only.

**Compute unit benchmarking:**

Mollusk provides a dedicated bencher that tracks CU usage over time and outputs a markdown report with deltas:

```rust
use mollusk_svm_bencher::MolluskComputeUnitBencher;

MolluskComputeUnitBencher::new(mollusk)
    .bench(("initialize", &ix_init, &accounts_init))
    .bench(("update",     &ix_update, &accounts_update))
    .must_pass(true)
    .out_dir("../target/benches")
    .execute();
```

`Cargo.toml` entry:

```toml
[[bench]]
name = "compute_units"
harness = false
```

Output example:

```
| Name       | CUs   | Delta  |
| initialize | 1,204 | --     |
| update     |   579 | -625   |
```

This makes it practical to track the compute impact of every change to the program.

---

## Conclusion

Anchor describes a Solana program as annotated Rust and generates the validation, serialisation and interface code around it:

- **Four macros define the interface.** `declare_id!` fixes the program address, `#[program]` turns each public function into an instruction, `#[derive(Accounts)]` lists the accounts an instruction needs with their constraints, and `#[account]` defines a data layout; Anchor checks every account against its constraints before the handler runs.
- **Accounts carry a discriminator.** An `#[account]` type is owned by the program, starts with an 8-byte discriminator taken from `sha256("account:<AccountName>")`, and is encoded with Borsh, so its space is always 8 bytes plus its fields.
- **The IDL drives the client.** `anchor build` writes an IDL listing every instruction and account type, which the TypeScript client uses to resolve PDAs and to encode and decode data; since Anchor v0.30 it also holds the discriminators.
- **PDAs replace private keys.** A PDA is derived from seeds and a program ID and lies off the Ed25519 curve; the `seeds` and `bump` constraints make Anchor derive and check it, and the program signs for it in a CPI by supplying the seeds.
- **CPIs reuse the instruction pattern.** `CpiContext::new` takes the target program and its accounts struct, and `with_signer` adds the PDA seeds, with the bump read from `ctx.bumps`.
- **Errors are numbered from 6000.** `#[error_code]` defines custom errors, and `err!` or the `require!` family returns them; the client receives the code, the message, the file and the line.
- **Three test levels trade speed for fidelity.** LiteSVM runs an in-process VM with clock control, injected accounts and simulation; Mollusk runs a single instruction or a chain with every account supplied, and benchmarks compute units; `solana-test-validator` is kept for tests that need real RPC behaviour.

The diagram summarises the path of one instruction through an Anchor program, and the test harness that fits each kind of test.

```mermaid
flowchart TD
    C["Client builds the instruction from the IDL"] --> V["#[derive(Accounts)]: owner, discriminator, signer, seeds and bump checked"]
    V -->|a constraint fails| R["Instruction rejected"]
    V -->|all pass| H["#[program] handler runs"]
    H -->|require! or err!| E["Custom error, code from 6000"]
    H -->|calls another program| P["CPI: CpiContext, with_signer for a PDA"]
    H --> W["Account data written back with Borsh"]
    P --> W
    T["Choosing a test harness"] --> L["LiteSVM: in-process, clock and account control"]
    T --> M["Mollusk: one instruction, explicit accounts, CU bench"]
    T --> S["solana-test-validator: real RPC behaviour, slowest"]
```

The first mindmap groups the article by section; the second, the article's cover image, adds the elements of each section.

![Mindmap of the Anchor framework with branches for program structure, the IDL, PDAs, CPIs, custom errors and testing]({{site.url_complet}}/assets/article/blockchain/solana/anchor-framework.png)

![Mindmap of Anchor covering program structure and its four macros with the IDL, PDAs with seeds and bump, CPIs with a PDA signer, custom errors, and testing]({{site.url_complet}}/assets/article/blockchain/solana/2026-03-13-solana-anchor-introduction-mindmap.png)

---

## Annex

### Key Terms

The table defines the Anchor and Solana terms the article uses, from the account model to the test harnesses.

| Term | Definition |
|------|------------|
| **Account** | A unit of on-chain storage holding lamports, data and the ID of the program that owns it. |
| **Instruction** | A call to a program, made of the program ID, the accounts involved and the instruction data. |
| **`declare_id!`** | The macro that records the program's on-chain address, which must match the deploy keypair. |
| **`#[program]`** | The attribute on the module whose public functions become the program's instructions. |
| **`#[derive(Accounts)]`** | The derive on a struct that lists an instruction's accounts and the constraints Anchor checks before the handler runs. |
| **`#[account]`** | The attribute that defines an account's data layout, sets program ownership and adds the discriminator. |
| **Discriminator** | The 8 bytes at the start of an account's data (or of instruction data) that identify its type, taken from a SHA-256 hash of its name. |
| **Borsh** | The binary serialisation format Anchor uses for account data and instruction arguments. |
| **IDL** | Interface Description Language file written by `anchor build`, describing the program's instructions, accounts and types for clients. |
| **PDA** | Program Derived Address: an address derived from seeds and a program ID, off the Ed25519 curve, for which only that program can sign. |
| **Bump** | The extra seed byte that moves a derived address off the curve; Anchor stores it in `ctx.bumps` during validation. |
| **CPI** | Cross-Program Invocation: an instruction that one program sends to another during its own execution. |
| **`CpiContext`** | The Anchor type that bundles the target program and its accounts for a CPI, with `with_signer` for PDA seeds. |
| **`#[error_code]`** | The attribute that turns an enum into custom program errors with codes starting at 6000. |
| **`require!`** | A family of macros that return a given error when a condition, an equality or a comparison does not hold. |
| **LiteSVM** | An in-process Solana VM for tests, with control over the clock, accounts and simulation. |
| **Mollusk** | A minimal harness that runs the SVM pipeline for single instructions without an AccountsDB or Bank. |
| **Compute unit (CU)** | The unit of a transaction's execution budget, measured per instruction by Mollusk's bencher. |

---

## Frequently Asked Questions

**Q: Why must `space` be `8 +` the size of the fields?**

Because `#[account]` prepends an 8-byte discriminator to the account data, before the Borsh-encoded fields. A `NewAccount` holding one `u64` therefore needs `8 + 8` bytes.

**Q: What does `anchor keys sync` fix?**

`declare_id!` must match the public key of the keypair in `target/deploy/<program_name>.json`. A freshly cloned repository generates a new local keypair, so the two differ; `anchor keys sync` rewrites `declare_id!` to match and avoids a silent mismatch.

**Q: How does Anchor check that the account passed as a PDA is the right one?**

The `seeds` and `bump` constraints make Anchor derive the PDA on chain during account validation and compare it with the address the client supplied. The instruction fails if they differ. `seeds::program` changes the program ID used for the derivation when the PDA belongs to another program.

**Q: How does a program move lamports out of a PDA it controls?**

It sends a CPI to the System Program's `transfer` with the PDA as the sender. Since no private key exists for the PDA, the program attaches the seeds and the bump with `with_signer`; the runtime then accepts the PDA as a signer for that call. The bump comes from `ctx.bumps`, where Anchor stored it during validation.

**Q: A test must check behaviour after a lock-up period and with a large USDC balance that the test cannot mint. Which harness fits, and how?**

LiteSVM fits both needs:

- Overwrite the `Clock` sysvar with `set_sysvar`, or jump ahead with `warp_to_slot`, to move past the lock-up.
- Write the token account directly with `set_account`, giving it the balance and the SPL Token program as owner, without holding the mint authority.

Mollusk would also need every account supplied by hand, and it targets single instructions rather than time-dependent flows.

**Q: When should Mollusk be preferred to LiteSVM?**

When the test concerns one instruction, or a short chain, in isolation, and when compute usage matters. Mollusk runs the SVM pipeline without an AccountsDB or Bank, so it is the fastest option, but every account must be provided and instruction chains skip transaction-level limits. Its bencher reports the compute units of each instruction and the change since the last run.

---

## Gaps

These points are not settled by the article or the sources it cites, and are worth checking before relying on it.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The introduction calls Anchor "the leading framework" for Solana programs without a source. | A ranking claim needs a measure, such as the share of deployed programs or of audited codebases. | A usage survey or the [Anchor Documentation](https://www.anchor-lang.com/docs) for any figure it publishes. |
| The testing table's speed ratings ("Very fast", "Fastest", "Slow") and the statement that LiteSVM is significantly faster than `solana-program-test` cite no benchmark. | The choice of harness rests on these ratings. | The [LiteSVM GitHub](https://github.com/LiteSVM/litesvm) and [Mollusk GitHub](https://github.com/anza-xyz/mollusk) repositories, for any published benchmark. |
| The table lists LiteSVM bindings for Rust, TypeScript and Python, with no source for the language list. | A reader may look for a binding that does not exist or is unmaintained. | The [LiteSVM GitHub](https://github.com/LiteSVM/litesvm) repository. |
| The article names no Anchor, LiteSVM or Mollusk version, and the samples pin both test crates to `"*"`. | The crate paths used (`solana_keypair`, `solana_clock`, `solana_account`) and the Mollusk API change between releases, so the samples may not compile as written. | The release notes in the [Anchor Documentation](https://www.anchor-lang.com/docs) and the changelogs of the two repositories. |
| `ctx.remaining_accounts` is described as "extra accounts not declared in the struct", without saying whether Anchor validates them. | Accounts that bypass the constraints are a common source of missing owner or signer checks. | The [Anchor Program Structure](https://www.anchor-lang.com/docs/basics/program-structure) page and the [Solana Programs - Basic Security with Anchor]({{site.url_complet}}/2024/08/20/solana-smart-contract-basic-security/) article. |
| "Use `solana account <ADDRESS>` to dump account state to a file" gives no option that writes the file. | Run as written, the command prints the account to the terminal; the CLI writes the data to a file only with its `--output-file` option. | The Solana CLI reference for `solana account` (`solana account --help`). |

---

## References

- [Claude Code](https://claude.com/product/claude-code)
- [Anchor Documentation](https://www.anchor-lang.com/docs)
- [LiteSVM GitHub](https://github.com/LiteSVM/litesvm)
- [Mollusk GitHub](https://github.com/anza-xyz/mollusk)
- [Anchor Program Structure](https://www.anchor-lang.com/docs/basics/program-structure)
- [Anchor PDAs](https://www.anchor-lang.com/docs/basics/pda)
- [Anchor CPIs](https://www.anchor-lang.com/docs/basics/cpi)
- [Anchor Custom Errors](https://www.anchor-lang.com/docs/features/errors)

### Related articles

- [Solana Core Concept]({{site.url_complet}}/2024/09/19/solana-core-concept/)
- [Rust for Solana - Basic knowledge]({{site.url_complet}}/2025/02/10/rust-solana-programming/)
- [Solana Programs - Basic Security with Anchor]({{site.url_complet}}/2024/08/20/solana-smart-contract-basic-security/)
- [Fuzzing Solana Programs with Trident]({{site.url_complet}}/2026/03/13/fuzzing-solana-programs-with-trident/)
- [Bio's Voter Stake Registry - Vote-Escrow Governance on Solana with spl-governance]({{site.url_complet}}/2026/09/18/bio-voter-stake-registry-vote-escrow-spl-governance/)
- [Cyfrin First Fight 41 - SSSwap]({{site.url_complet}}/2025/07/11/cyfrin-first-fight-41-ssswap/)
- [Fluid on Solana — Porting a Liquidity Layer from the EVM to the SVM]({{site.url_complet}}/2026/08/26/fluid-solana-jupiter-lend/)
- [Three Launchpad Bugs from the Bio Protocol Solana Audits - Stranded Supply, Refund Races and Dust Denial of Service]({{site.url_complet}}/2026/09/22/bio-launchpad-solana-audit-findings/)
