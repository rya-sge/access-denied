---
layout: post
title: Fuzzing Solana Programs with Trident
date: 2026-03-13
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: solana security blockchain
tags: solana fuzzing trident anchor security testing smart-contract
description: "How to fuzz Anchor programs on Solana with Trident: flows, instruction builders, address storages, invariants, regression snapshots and reproducible seeds."
image: /assets/article/blockchain/solana/solana-fuzzing-trident.png
isMath: false
isMermaid: true
---

Solana programs are complex stateful systems that handle real economic value. Traditional unit and integration tests verify known scenarios, but they cannot exhaustively explore the vast space of possible inputs and instruction sequences. Fuzzing fills this gap by automatically generating unexpected inputs to discover vulnerabilities, panics, and logic errors that manual testing misses. Trident is an open-source, manually guided fuzzing framework built specifically for [Anchor]({{site.url_complet}}/2026/03/13/solana-anchor-introduction/)-based Solana programs, offering a structured way to fuzz programs written in Rust.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and the [Trident](https://github.com/Ackee-Blockchain/trident) documentation.

[TOC]

## What you need to know first

The article assumes a reader who has written a Solana program and knows Rust; the points below are the Solana and Anchor mechanisms a fuzz test touches without the article explaining them.

- **Accounts hold the state.** A Solana program keeps no state of its own: it reads and writes accounts passed to each instruction, so a fuzz test that wants to check a program's state reads those accounts. The [Solana Core Concept]({{site.url_complet}}/2024/09/19/solana-core-concept/) article covers the account model.
- **Instructions and transactions.** A transaction carries one or more instructions and is atomic: if one instruction fails, none of its changes are kept. Trident uses this when several instructions are sent in one `process_transaction` call.
- **Program Derived Addresses (PDAs).** A PDA is an address derived from seeds and a program ID, with no private key, that a program uses for accounts it controls. The fuzz test derives the same PDAs as the program to pass the right accounts.
- **Anchor accounts and the IDL.** Anchor prefixes each account it creates with an 8-byte discriminator and publishes an IDL that describes the program's instructions and accounts. Trident generates its instruction types from that IDL and skips the 8 bytes when it deserialises an account.
- **Custom error codes.** An Anchor program returns its own errors as numbered codes; Anchor numbers them from 6000, so `6001` in the examples is the program's second custom error. The fuzz test compares that code to tell an expected rejection from a bug.
- **Invariants.** An invariant is a property that must hold after every operation, such as "total deposits never decrease after a successful deposit". It is what turns random execution into a test, since a crash is not the only failure worth finding.
- **Seeds and reproducibility.** The fuzzer's random choices come from a pseudo-random generator started from a seed; running again with the same seed replays the same choices, which is how a failure found once is reproduced.

---

## What is Fuzzing?

Fuzzing (or fuzz testing) is a software testing technique that feeds a program with large volumes of randomly generated, malformed, or unexpected data to uncover crashes, assertion failures, memory errors, and unexpected behaviors. Originally popularized in systems programming and binary exploitation, fuzzing has been adapted for smart contract security where the cost of a bug can be catastrophic.

In the context of Solana programs, fuzzing means:

- Generating random instruction data (amounts, flags, arbitrary byte arrays)
- Randomly selecting sequences of instructions to execute
- Comparing observed program state against expected invariants
- Detecting illegal state transitions, panics, or arithmetic overflows

The main challenge specific to Solana is that instructions are stateful and ordered. Calling `withdraw` before `initialize` will always fail: the sequence tests nothing. A completely random fuzzer would waste most of its cycles on invalid sequences. This is why **guided fuzzing** is essential.

---

## Trident: A Guided Fuzzing Framework for Solana

[Trident](https://github.com/Ackee-Blockchain/trident) is developed by Ackee Blockchain Security and is designed for Anchor-based Solana programs. Its key design principle is that the developer guides the fuzzer by:

1. Specifying **how to construct each instruction** (accounts and data)
2. Defining **flows**: named methods that represent groups of operations the fuzzer can randomly select and execute

This hybrid approach avoids the pitfall of pure black-box fuzzing while still generating randomized inputs and sequences within the developer-defined boundaries.

### Prerequisites and Installation

Before installing Trident, the following tools must be available:

- [Rust](https://www.rust-lang.org/tools/install) (stable, ≥ 1.86)
- [Solana CLI](https://solana.com/docs/intro/installation) (≥ 2.3)
- [Anchor](https://www.anchor-lang.com/docs/installation) (≥ 0.29.0)

Install the Trident CLI via Cargo:

```bash
cargo install trident-cli
```

For code coverage support, also install `cargo-llvm-cov`:

```bash
cargo +stable install cargo-llvm-cov --locked
```

---

## Project Structure

Initializing Trident inside an existing Anchor workspace creates a `trident-tests` directory:

```bash
# Initialize Trident in your Anchor workspace
trident init

# Add additional fuzz test targets later
trident fuzz add
```

The resulting file structure is:

```
project-root/
├── programs/
│   └── my_program/
├── trident-tests/
│   ├── .fuzz-artifacts/        # Metrics, dashboards, coverage reports
│   ├── fuzz_0/
│   │   ├── test_fuzz.rs        # Main fuzz test logic
│   │   ├── fuzz_accounts.rs    # Address storage definitions
│   │   └── types.rs            # Auto-generated IDL types
│   ├── fuzzing/                # Compilation outputs and crash artifacts
│   ├── Cargo.toml
│   └── Trident.toml            # Configuration manifest
└── ...
```

The `types.rs` file is automatically generated from the program IDL and contains all instruction structs, account structs, and data types needed to construct transactions programmatically.

---

## Anatomy of a Fuzz Test

The core of a Trident fuzz test lives in `test_fuzz.rs`. It consists of a struct annotated with `#[derive(FuzzTestMethods)]` and an implementation block annotated with `#[flow_executor]`.

```rust
use trident_fuzz::fuzzing::*;

#[derive(FuzzTestMethods)]
struct FuzzTest {
    /// Fuzzing engine: SVM client, random generation, account management
    trident: Trident,
    /// Reusable address storage for accounts used across flows
    fuzz_accounts: AccountAddresses,
}

#[flow_executor]
impl FuzzTest {
    fn new() -> Self {
        Self {
            trident: Trident::default(),
            fuzz_accounts: AccountAddresses::default(),
        }
    }

    #[init]
    fn start(&mut self) {
        // Runs once at the start of EACH iteration
        // Initialize program state: config, token mints, user accounts
    }

    #[flow]
    fn deposit_flow(&mut self) {
        // Randomly selected during each iteration
        // Construct and execute a deposit instruction
    }

    #[flow]
    fn withdraw_flow(&mut self) {
        // Another candidate flow, selected randomly
    }

    #[end]
    fn end(&mut self) {
        // Runs once at the END of each iteration
        // Perform final assertions or cleanup
    }
}

fn main() {
    FuzzTest::fuzz(1000, 100);
    // 1000 iterations, 100 flows executed per iteration
}
```

### Lifecycle per Iteration

Each iteration follows this deterministic lifecycle:

1. `#[init]` executes and sets up the initial on-chain state
2. `#[flow]` methods are randomly selected and executed N times
3. `#[end]` executes the final assertions and cleanup

The randomness lies in which flow methods are selected and in what order. For example, with `deposit_flow` and `withdraw_flow`, a single iteration might execute: `deposit`, `deposit`, `withdraw`, `deposit`, `withdraw`, `withdraw`, ... until the configured number of flows is reached.

---

## Constructing Instructions

All instruction types are generated in `types.rs`. Trident uses a builder pattern to construct instructions:

```rust
use my_program::*;

#[flow]
fn deposit_flow(&mut self) {
    // 1. Obtain or create accounts from address storages
    let user = self.fuzz_accounts.user.insert(&mut self.trident, None);

    let vault = self.fuzz_accounts.vault.insert(
        &mut self.trident,
        Some(PdaSeeds {
            seeds: &[b"vault", user.as_ref()],
            program_id: my_program::program_id(),
        }),
    );

    // 2. Generate random instruction data
    let amount = self.trident.random_from_range(1..1_000_000u64);

    // 3. Build the instruction
    let ix = DepositInstruction::data(DepositInstructionData::new(amount))
        .accounts(DepositInstructionAccounts::new(user, vault))
        .instruction();

    // 4. Execute and handle the result
    let result = self.trident.process_transaction(&[ix], Some("deposit"));

    if result.is_success() {
        // Optionally read and check state
    }
}
```

### Address Storages

Address storages (`fuzz_accounts.*`) are containers that accumulate addresses across multiple flow invocations within a single iteration. They serve two purposes:

- Ensuring that the same accounts are reused realistically across flows (e.g., the same user deposits then withdraws)
- Allowing the fuzzer to sometimes pass incorrect or unexpected addresses, which is what makes it effective at finding authorization bugs

| Method | Behavior |
|--------|----------|
| `.insert(&mut trident, None)` | Creates a random keypair, adds it to storage, returns its pubkey |
| `.insert(&mut trident, Some(PdaSeeds{...}))` | Derives a PDA from seeds, adds it to storage |
| `.get(&mut trident)` | Returns `Option<Pubkey>` — a random address already in storage, or `None` if empty |

The recommended pattern is to call `insert` in `#[init]` to populate storages, then call `get` in `#[flow]` methods to reuse the created accounts.

---

## Random Data Generation

The `Trident` struct exposes a full suite of random generation utilities:

```rust
// Numeric value in a range (u8, u16, u32, u64, i64, ...)
let amount = self.trident.random_from_range(0..u64::MAX);
let fee_bps = self.trident.random_from_range(0..10_000u16);

// Random public key
let recipient = self.trident.random_pubkey();

// Random keypair (for signers and authority accounts)
let authority = self.trident.random_keypair();

// Random string of given length
let label = self.trident.random_string(32);

// Fill a byte array with random data
let mut seed_data = [0u8; 32];
self.trident.random_bytes(&mut seed_data);

// Random boolean (50/50 probability)
let is_frozen = self.trident.random_bool();
```

These primitives allow constructing instruction data that covers edge cases: zero amounts, maximum values, empty strings, and arbitrary byte sequences.

---

## Account Management

Beyond address storages, Trident provides direct account manipulation capabilities via the embedded SVM client:

```rust
// Fund an account with lamports
self.trident.airdrop(&user_pubkey, 1_000_000_000);

// Read raw account data
let raw_account = self.trident.get_account(&pubkey);

// Read and deserialize typed account data (skip Anchor's 8-byte discriminator)
let state = self.trident
    .get_account_with_type::<VaultState>(&vault_pubkey, 8)
    .expect("vault account not found");

// Derive a PDA (canonical, with automatic bump search)
let (pda, bump) = self.trident.find_program_address(
    &[b"config", authority.as_ref()],
    &my_program::program_id(),
);

// Read sysvars
let clock = self.trident.get_sysvar::<Clock>();
println!("Current slot: {}", clock.slot);

// Get the default transaction fee payer
let payer = self.trident.payer();
```

---

## Handling Transaction Results

`process_transaction` returns a `TransactionResult` that should be inspected to distinguish between expected failures, unexpected failures, and successes:

```rust
let result = self.trident.process_transaction(&[ix], Some("withdraw"));

if result.is_success() {
    // Transaction committed — check invariants
} else if result.is_custom_error_with_code(6001_u32) {
    // InsufficientFunds — expected, skip
} else {
    // Unexpected failure — may indicate a bug
    panic!("Unexpected error:\n{}", result.logs());
}
```

The available inspection methods are:

| Method | Return type | Description |
|--------|-------------|-------------|
| `is_success()` | `bool` | Transaction committed without error |
| `is_error()` | `bool` | Transaction failed |
| `is_custom_error_with_code(u32)` | `bool` | Failed with specific program error code |
| `get_custom_error_code()` | `Option<u32>` | Extract the program error code if present |
| `logs()` | `String` | All program log messages as a single string |
| `get_transaction_timestamp()` | `u64` | Unix timestamp at execution time |

Systematically distinguishing expected from unexpected failures is critical: a fuzzer that panics on every transaction failure provides no signal; one that silently ignores all failures will miss real bugs.

---

## Writing Invariants

Invariants are the core mechanism for detecting logic errors. The standard pattern is to capture program state before and after a transaction, then assert that the state transition is correct:

```rust
#[flow]
fn swap_flow(&mut self) {
    let user = self.fuzz_accounts.user.get(&mut self.trident).expect("Storage empty");
    let pool = self.fuzz_accounts.pool.get(&mut self.trident).expect("Storage empty");
    let amount_in = self.trident.random_from_range(1..10_000u64);

    // Capture state before the transaction
    let pool_before = self.trident
        .get_account_with_type::<PoolState>(&pool, 8)
        .expect("pool not found");

    let ix = SwapInstruction::data(SwapInstructionData::new(amount_in))
        .accounts(SwapInstructionAccounts::new(user, pool))
        .instruction();

    let result = self.trident.process_transaction(&[ix], Some("swap"));

    if result.is_success() {
        // Capture state after the transaction
        let pool_after = self.trident
            .get_account_with_type::<PoolState>(&pool, 8)
            .expect("pool not found");

        // Assert the invariant
        self.swap_invariant(pool_before, pool_after, amount_in);
    }
}

fn swap_invariant(
    &mut self,
    before: PoolState,
    after: PoolState,
    amount_in: u64,
) {
    assert!(
        after.reserve_a + after.reserve_b >= before.reserve_a + before.reserve_b,
        "Total pool reserves must not decrease: {} < {}",
        after.reserve_a + after.reserve_b,
        before.reserve_a + before.reserve_b
    );
}
```

Good invariants for DeFi programs include:

- **Conservation of value**: total tokens in ≥ total tokens out
- **Monotonic counters**: sequence numbers, supply totals never decrease unexpectedly
- **Authorization**: only the expected authority can modify critical accounts
- **Numeric bounds**: balances, rates, and fees stay within valid ranges

---

## Multi-Instruction Transactions

Trident supports passing multiple instructions to a single `process_transaction` call, enabling atomic operation testing:

```rust
#[flow]
fn atomic_flow(&mut self) {
    let ix1 = create_approve_instruction(/* ... */);
    let ix2 = create_transfer_instruction(/* ... */);

    // Both instructions succeed or fail together
    let result = self.trident.process_transaction(
        &[ix1, ix2],
        Some("approve_and_transfer"),
    );

    assert!(result.is_success(), "Atomic flow failed: {}", result.logs());
}
```

This is particularly useful for testing flash-loan patterns, compound DeFi operations, and instruction sequences that must be atomic by protocol design.

---

## Regression Testing

Trident can serialize monitored account states to a JSON file and compare them across different program versions:

```rust
#[init]
fn start(&mut self) {
    let config = self.fuzz_accounts.config.insert(&mut self.trident, None);

    let ix = InitializeInstruction::data(InitializeInstructionData::default())
        .accounts(InitializeInstructionAccounts::new(config))
        .instruction();

    let result = self.trident.process_transaction(&[ix], Some("init"));

    if result.is_success() {
        // Track this account for regression comparison
        self.trident.add_to_regression(&config, "config_account");
    }
}
```

Enable in `Trident.toml`:

```toml
[fuzz.regression]
enabled = true
```

Then compare two regression snapshots after a code change:

```bash
trident compare regression_v1.json regression_v2.json
```

This detects unintended state changes introduced by program updates.

---

## Executing Fuzz Tests

Fuzz tests must be executed from the `trident-tests` directory:

```bash
cd trident-tests

# Basic execution with a random seed
trident fuzz run fuzz_0

# Reproducible run with a fixed seed
trident fuzz run fuzz_0 12345

# Verbose mode: print all transaction logs
TRIDENT_LOG=1 trident fuzz run fuzz_0
```

When the fuzzer discovers a failure, the seed that triggered it is printed. That seed can be reused to reproduce the exact sequence of operations deterministically, which is essential for debugging.

---

## Configuration: `Trident.toml`

The `Trident.toml` manifest controls all runtime options:

```toml
# Metrics and dashboard reporting
[fuzz.metrics]
enabled = true
dashboard = true
json = false

# Regression snapshot generation
[fuzz.regression]
enabled = false

# Code coverage (requires cargo-llvm-cov)
[fuzz.coverage]
enable = true
format = "json"
loopcount = 5          # Generate intermediate report every 5 flows
attach_extension = true # Real-time coverage in the Solana VS Code extension

# Load an external compiled program (e.g., Metaplex)
[[fuzz.programs]]
address = "metaqbxxUerdq28cj1RbAWkYQm3ybzjb6a8bt518x1s"
program = "metaplex-program/metaplex-token-metadata.so"

# Load a dumped mainnet account
[[fuzz.accounts]]
address = "6YG3J7PaxyMnnbU67ifyrgF3BzNzc7cD8hPkqK6ATweE"
filename = "tests/accounts/guardian_set.json"
```

Loading external programs and accounts is critical when the program under test interacts with deployed protocols like the SPL Token program, Metaplex, or any cross-program invocation (CPI) target that must behave realistically.

---

## Practical Example: Fuzzing a DeFi Protocol

Below is a complete skeleton for fuzzing a simplified lending protocol with three operations: initialize, deposit, and withdraw.

```rust
use trident_fuzz::fuzzing::*;
use lending_protocol::*;

#[derive(FuzzTestMethods)]
struct FuzzTest {
    trident: Trident,
    fuzz_accounts: AccountAddresses,
}

#[flow_executor]
impl FuzzTest {
    fn new() -> Self {
        Self {
            trident: Trident::default(),
            fuzz_accounts: AccountAddresses::default(),
        }
    }

    #[init]
    fn start(&mut self) {
        // Create the global config PDA
        let config = self.fuzz_accounts.config.insert(
            &mut self.trident,
            Some(PdaSeeds {
                seeds: &[b"config"],
                program_id: lending_protocol::program_id(),
            }),
        );

        // Create and fund a user account
        let user = self.fuzz_accounts.user.insert(&mut self.trident, None);
        self.trident.airdrop(&user, 10_000_000_000);

        // Initialize protocol
        let ix = InitializeInstruction::data(InitializeInstructionData::default())
            .accounts(InitializeInstructionAccounts::new(config, user))
            .instruction();

        let result = self.trident.process_transaction(&[ix], Some("initialize"));
        assert!(result.is_success(), "Initialization failed: {}", result.logs());
    }

    #[flow]
    fn deposit_flow(&mut self) {
        let user = self.fuzz_accounts.user.get(&mut self.trident).expect("Storage empty");
        let config = self.fuzz_accounts.config.get(&mut self.trident).expect("Storage empty");
        let amount = self.trident.random_from_range(1..1_000_000u64);

        // Read pool state before deposit
        let pool_before = self.trident
            .get_account_with_type::<PoolState>(&config, 8);

        let ix = DepositInstruction::data(DepositInstructionData::new(amount))
            .accounts(DepositInstructionAccounts::new(user, config))
            .instruction();

        let result = self.trident.process_transaction(&[ix], Some("deposit"));

        if result.is_success() {
            let pool_after = self.trident
                .get_account_with_type::<PoolState>(&config, 8)
                .expect("pool not found");

            if let Some(before) = pool_before {
                assert!(
                    pool_after.total_deposits >= before.total_deposits,
                    "Total deposits must not decrease after successful deposit"
                );
            }
        }
    }

    #[flow]
    fn withdraw_flow(&mut self) {
        let user = self.fuzz_accounts.user.get(&mut self.trident).expect("Storage empty");
        let config = self.fuzz_accounts.config.get(&mut self.trident).expect("Storage empty");
        let amount = self.trident.random_from_range(1..500_000u64);

        let ix = WithdrawInstruction::data(WithdrawInstructionData::new(amount))
            .accounts(WithdrawInstructionAccounts::new(user, config))
            .instruction();

        let result = self.trident.process_transaction(&[ix], Some("withdraw"));

        // Only InsufficientFunds (6001) is an acceptable failure
        if result.is_error() && !result.is_custom_error_with_code(6001) {
            panic!("Unexpected withdraw error:\n{}", result.logs());
        }
    }

    #[end]
    fn end(&mut self) {
        // Global invariant: pool should never have negative deposits
        if let Some(config) = self.fuzz_accounts.config.get(&mut self.trident) {
            if let Some(pool) = self.trident.get_account_with_type::<PoolState>(&config, 8) {
                assert!(
                    pool.total_deposits < i64::MAX as u64,
                    "Deposits overflow detected"
                );
            }
        }
    }
}

fn main() {
    FuzzTest::fuzz(2000, 50);
}
```

---

## Conclusion

Trident turns fuzzing of an Anchor program into a set of developer-written flows that the framework selects and orders at random:

- **Guided fuzzing.** Solana instructions are stateful and ordered, so a fully random fuzzer spends most of its cycles on sequences that fail at once (a `withdraw` before `initialize`); Trident lets the developer say how each instruction is built and which flows exist, and randomises inputs and order within those limits.
- **A fixed lifecycle per iteration.** `#[init]` sets up state once per iteration, `#[flow]` methods are picked at random until the configured count is reached, and `#[end]` runs the final assertions; `FuzzTest::fuzz(iterations, flows)` sets both counts.
- **Instructions from the IDL.** Trident generates the instruction, account and data types from the program IDL, and a builder assembles each instruction from its data and its accounts; address storages reuse the same accounts across flows and sometimes hand back a wrong one, which is what exposes authorization bugs.
- **Results need sorting.** A test that panics on every failed transaction gives no signal and one that ignores all failures misses bugs, so each flow checks the custom error code and panics only on failures the program should not produce.
- **Invariants find logic errors.** The pattern reads an account before and after a successful transaction and asserts that the transition is correct (conservation of value, monotonic counters, authorization, numeric bounds).
- **Supporting features.** Several instructions in one call test atomic operations, regression snapshots compared with `trident compare` detect state changes between program versions, a printed seed replays a failing run, and `Trident.toml` loads external programs and dumped accounts for CPI targets.

The diagram summarises one flow of an iteration, from building the instruction to the three ways its result is handled.

```mermaid
flowchart TD
    I["#[init]: create accounts, fund users, initialize the program"] --> F["Pick a #[flow] at random"]
    F --> B["Build the instruction: types.rs builder, address storage, random data"]
    B --> P["process_transaction"]
    P -->|success| V["Read the state after and assert the invariant"]
    P -->|expected custom error| S["Skip: the program rejected bad input"]
    P -->|unexpected error| X["Panic with the logs"]
    V --> N{"Flow count reached?"}
    S --> N
    N -->|no| F
    N -->|yes| E["#[end]: final assertions"]
    X --> R["Seed printed: rerun with trident fuzz run fuzz_0 SEED"]
```

![Mindmap of Trident fuzzing for Solana covering core concepts, test structure, instruction construction, address storage, random generation, invariants, advanced features and execution]({{site.url_complet}}/assets/article/blockchain/solana/solana-fuzzing-trident.png)

---

## Annex

### Key Terms

The table defines the terms the article uses, from general fuzzing vocabulary to Trident's own.

| Term | Definition |
|------|------------|
| **Fuzzing** | A testing technique that feeds a program large volumes of random, malformed or unexpected input to find crashes, assertion failures and wrong behaviour. |
| **Guided fuzzing** | Fuzzing in which the developer defines how valid operations are built and which ones exist, so random generation stays within meaningful sequences. |
| **Iteration** | One run of the lifecycle `#[init]`, a series of flows, then `#[end]`; the first argument of `FuzzTest::fuzz`. |
| **Flow** | A method marked `#[flow]` that represents one operation or group of operations; Trident selects flows at random during an iteration. |
| **`#[flow_executor]`** | The attribute on the implementation block that turns the `#[init]`, `#[flow]` and `#[end]` methods into a runnable fuzz test. |
| **Invariant** | A property that must hold after a state transition, checked with an assertion on the account state read before and after a transaction. |
| **Address storage** | A container in `fuzz_accounts` that collects addresses during an iteration; `insert` adds a keypair or PDA, `get` returns a random stored address. |
| **PDA** | Program Derived Address: an address derived from seeds and a program ID, without a private key, used for accounts a program controls. |
| **IDL** | The interface description Anchor generates for a program; Trident builds `types.rs` from it. |
| **`types.rs`** | The generated file holding the instruction, account and data types used to build transactions in a fuzz test. |
| **`TransactionResult`** | The value returned by `process_transaction`, with methods such as `is_success()`, `is_custom_error_with_code()` and `logs()`. |
| **Custom error code** | The numbered error a program returns for a rejection it defines, such as `6001` for `InsufficientFunds` in the examples. |
| **Seed** | The starting value of the fuzzer's random generator; rerunning with the same seed reproduces the same sequence of operations. |
| **Regression snapshot** | A JSON file of monitored account states written after a session, compared between program versions with `trident compare`. |
| **`Trident.toml`** | The manifest that configures metrics, regression snapshots, code coverage and the external programs and accounts loaded into the test. |
| **CPI** | Cross-program invocation: a call from one Solana program to another, which is why external programs such as Metaplex may need loading. |

---

## Frequently Asked Questions

**Q: Why does a fully random fuzzer perform poorly on Solana programs?**

Solana instructions are stateful and ordered. A random sequence often calls an instruction whose preconditions do not hold, such as `withdraw` before `initialize`, and that call always fails. Most of the fuzzer's cycles then go to sequences that test nothing, which is why Trident asks the developer to define flows.

**Q: What runs in one Trident iteration, and what is random in it?**

`#[init]` runs once at the start, the `#[flow]` methods are then selected and executed until the configured number of flows is reached, and `#[end]` runs once at the end. The lifecycle itself is fixed; the randomness is in which flows are picked, in what order, and in the data each flow generates.

**Q: Why should `insert` be called in `#[init]` and `get` in the flows?**

`insert` creates a keypair or derives a PDA and stores it, while `get` returns a random address already in the storage, or `None` when it is empty. Populating storages in `#[init]` makes the same accounts available to every flow, so a user who deposits can later withdraw. Because `get` picks at random, a flow sometimes receives an address that is not the right one for the instruction, which is how authorization bugs surface.

**Q: A withdraw flow fails with error code 6001. Should the fuzz test panic?**

Not in the article's example, where `6001` is `InsufficientFunds`: withdrawing more than the balance is an input the program is meant to reject. The flow treats that code as expected and panics only on other errors. A test that panicked on every failure would report the program working as designed, and one that ignored all failures would miss real bugs.

**Q: How would a balance bug that appears only after a long sequence of deposits and withdrawals be caught and then debugged?**

Two parts of the article combine:

- An invariant checked after each successful transaction, or a global check in `#[end]`, makes the wrong balance fail an assertion at the first transition that breaks it.
- The fuzzer prints the seed of the failing run, and `trident fuzz run fuzz_0 <seed>` replays the same sequence deterministically, with `TRIDENT_LOG=1` to print the transaction logs.

**Q: When is `[[fuzz.programs]]` in `Trident.toml` needed?**

When the program under test calls another program through CPI, such as the SPL Token program or Metaplex. The fuzz test runs in an embedded SVM, so that program has to be loaded from a compiled `.so` file for the call to behave as it does on chain; `[[fuzz.accounts]]` does the same for an account dumped from mainnet.

---

## Gaps

These points are not settled by the article or the sources it cites, and are worth checking before relying on the examples.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The article does not say which Trident version its code and commands describe. A check on 2026-12-29 found every API it uses (`random_string`, `random_bytes`, `get_account_with_type`, `get_transaction_timestamp`, `add_to_regression`, `AddressStorage::get` returning `Option<Pubkey>`, the `[fuzz.coverage]` keys and `trident compare`) in Trident 0.12.0, so the article matches that release. | Trident's API has changed between releases, and older versions used other fuzzing back ends and a nightly Rust toolchain. | The supported-versions table on the installation page of the [Trident Documentation](https://ackee.xyz/trident/docs/latest/) (undated page, accessed 2026-12-29), and [Trident 0.12.0 on GitHub](https://github.com/Ackee-Blockchain/trident/tree/053656638bfcbbd7951799f3a6b81f85cf55fac0) (commit of 2025-11-27, accessed 2026-12-29). |
| The prerequisites list "Solana CLI (≥ 2.3)", while Trident's version table gives a Solana SDK version. | A reader may install a CLI version that does not match the SDK the framework is built against. | The supported-versions table in the [Trident Documentation](https://ackee.xyz/trident/docs/latest/). |
| The swap example asserts that the sum of the two reserves never decreases, although the reserves hold two different tokens. | Adding amounts of two tokens is not a conserved quantity for most pool designs, so a correct pool could fail this check or a faulty one pass it. | The pricing formula of the pool under test, to write an invariant that matches it. |
| In the lending example, the `#[end]` comment says "never have negative deposits" while the assertion compares `total_deposits` with `i64::MAX`. | The comment and the check describe different properties, so a reader may copy the wrong one. | The example code itself, to align the comment with what the assertion tests. |
| The article shows skeletons only and no bug found by a Trident campaign. | Without a worked case the reader cannot judge how many iterations or flows a real campaign needs. | The examples folder of the [Trident GitHub Repository](https://github.com/Ackee-Blockchain/trident). |

---

## References

- [Trident GitHub Repository](https://github.com/Ackee-Blockchain/trident)
- [Trident Documentation](https://ackee.xyz/trident/docs/latest/)
- [Anchor Framework](https://www.anchor-lang.com/)
- [Solana Program Security](https://solana.com/developers/guides/advanced/security-intro)
- [Claude Code](https://claude.com/product/claude-code)

### Related articles

- [Introduction to Solana Anchor — Core Concepts and Testing]({{site.url_complet}}/2026/03/13/solana-anchor-introduction/)
- [Medusa — Architecture and Practical Use of a Coverage-Guided Solidity Fuzzer]({{site.url_complet}}/2026/07/28/medusa-smart-contract-fuzzer/)
- [Three Launchpad Bugs from the Bio Protocol Solana Audits - Stranded Supply, Refund Races and Dust Denial of Service]({{site.url_complet}}/2026/09/22/bio-launchpad-solana-audit-findings/)
- [Solana Programs - Basic Security with Anchor]({{site.url_complet}}/2024/08/20/solana-smart-contract-basic-security/)
- [Fuzzing avec AFL]({{site.url_complet}}/2021/06/05/fuzzer-afl/)
