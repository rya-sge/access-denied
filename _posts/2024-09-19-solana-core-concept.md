---
layout: post
title:  Solana Core Concept
date:   2024-09-19
last_modified_at: 2026-12-03
lang: en
locale: en-GB
categories: blockchain solana
tags: blockchain
description: This article is an introduction to the core concept around Solana,Solana Account Mode, Accounts and programs on Solana, Transactions and Instructions, Program Derived Address, Cross Program Invocation
image:  /assets/article/blockchain/solana/solanaLogoMark.png
isMath: false
---

This article is an introduction to the core concept around the blockchain **Solana**, notably:

- Solana Account Model
- Accounts and programs on Solana
- Transactions and Instructions
- Program Derived Address (PDA)
- Cross Program Invocation (CPI)

Solana’s ecosystem is centered on speed, scalability, and efficient smart contract development, using **Rust** as a primary programming languages. Additionally, Solana supports **Solana Program Library (SPL)**, a set of community-maintained on-chain programs providing standards for functions like token management and governance.

This article is mainly based on several video by Ackee Blockchain Security: [Solana programming model I](https://www.youtube.com/watch?v=Plp4y27LNWs), [Solana Programming Model 2](https://youtu.be/Cai1Orc1NuI?si=VsYPmeAsgviSXhfrm), [SPL Tokens on Solana ◎ Bonus Lecture](https://www.youtube.com/watch?v=iwa8SPuAjIk)

[TOC]

## Solana Account Model [#](https://solana.com/docs/core#solana-account-model)

On Solana, all data is stored in what are referred to as "accounts”. The way data is organized on the Solana blockchain resembles a [key-value store](https://en.wikipedia.org/wiki/Key–value_database), where each entry in the database is called an "account". Learn more about [Accounts](https://solana.com/docs/core/accounts) here.

There are three main type of accounts in Solana

- Data Accounts: These are created by Programs and used for storing data.
- Program Accounts: These accounts store executable programs. This is the equivalent of smart contracts on Solana.
- Native Accounts: These refer to native programs on Solana, such as System, Stake, and Vote. They are built-in programs included with the Solana runtime.

### Account info

The data stored on every account on Solana has the following structure known as the [AccountInfo](https://github.com/solana-labs/solana/blob/27eff8408b7223bb3c4ab70523f8a8dca3ca6645/sdk/program/src/account_info.rs#L19).

![account]({{site.url_complet}}/assets/article/blockchain/solana/solana-account.png)

#### Structure

Here the full [structure](https://docs.rs/solana-program/latest/solana_program/account_info/struct.AccountInfo.html)

```rust
pub struct AccountInfo<'a> {
    pub key: &'a Pubkey,
    pub lamports: Rc<RefCell<&'a mut u64>>,
    pub data: Rc<RefCell<&'a mut [u8]>>,
    pub owner: &'a Pubkey,
    pub rent_epoch: Epoch,
    pub is_signer: bool,
    pub is_writable: bool,
    pub executable: bool,
}
```

#### Details

The `AccountInfo` for each account includes the following fields:

- `key`

  - Use to identify an account
  - 256-bit long
  - Usually a public key of `ed25519` keypair

- `data`: A byte array that stores the state of an account. If the account is a program (smart contract), this stores executable program code. This field is often referred to as the "account data".

- `executable`: A boolean flag that indicates if the account is a program.

- `lamports`: 

  - the number of lamports owned by this account, in the smallest unit of SOL (1 SOL = 1 billion lamports).  

  - Only the owner of an account may substract its lamport

  - Runtime assets

    ```bash
    total_lamports_before == total_lamports_after
    ```

- `is_signer`

  - Flag indicating if an account has signed a transaction
  - It is not stored in the account
  - It's just runtime metadata

- `data`

  - The raw data byte array stored by this account
  - Up to 10 MB of mutable storage
  - Can only be written by the **owner** account
  - Can not be resized (currently)

- `owner`: 

  - Specifies the public key (program ID) of the program that owns the account.Only the program designated as the owner of an account can
    -  modify the data stored on the account 
    -  deduct the lamport balance. 
  - Only the owner of an account 
    - may assign a new owner
    - write to the data
  - The owner can only be changed if the data is zero

- `executable`

  - Accounts are marked as executable during a successful progroam deployment process
  - Executable accounts are fully immutable once they are marked as final
  - Owned by the bpf loader program

- `rent_epoche`

  - Accounts are helds in validator memory and pay "rent" to stay there
  - Charged every epoch(~2 days) and are determined by account size
  - Accounts with sufficient balance to cover 2 years of rent are exempt from fees


Reference: [Solana - accounts](https://solana.com/docs/core/accounts)

### 7 commandments of Solana Accounts

- Each account has an unique address and an owner(some program)
- Owner has fully autonomy over the owned accounts
- Only a data account's owner can modify its data and debit lamports
- Program accounts don't store state
- Account must pay rent to stay alive, otherwise they will be deleted at the end of the transaction
- Anyone is allowed to credit lamports to a data account
- The owner of an account may assign a new owner if the account's data is zeroed out

## Programs on Solana [#](https://solana.com/docs/core#programs-on-solana)

In the Solana ecosystem, "smart contracts" are called programs. Each [program](https://solana.com/docs/core/accounts#program-account) is an on-chain account that stores executable logic, organized into specific functions referred to as [instructions](https://solana.com/docs/core/transactions#instruction).

In summary: 

- Programs are piece of code that runs by Solana Blockchain
- Programs are stateless. Meaning you can't store any data in them
- Solana uses Accounts to store both program's code and "Data" - We can imagine them as files
- Program can be upgraded on-chain if the authorized authority has not bee revoked. 

See also [Solana Core programs](https://solana.com/docs/core/programs)

### Solana Program Library

The Solana Program Library (SPL) is a collection of on-chain programs targeting the [Sealevel parallel runtime](https://medium.com/solana-labs/sealevel-parallel-processing-thousands-of-smart-contracts-d814b378192). These programs are tested against Solana's implementation of Sealevel, solana-runtime, and deployed to its mainnet. 

There are several different program

- [Stake pool](https://spl.solana.com/stake-pool) to create different staking pool
- [Token-Lending](https://spl.solana.com/token-lending) program to create lending protocol
- [Token Swap Program]( https://spl.solana.com/token-swap): A Uniswap-like exchange for the Token program on the Solana blockchain, implementing multiple automated market maker (AMM) curves.

### Tokens on Solana

Tokens on Solana can be created through the **Token Program**, which defines a common implementation for Fungible and Non Fungible tokens.

Two other accounts are involved:

- A [Mint Account](https://solana.com/docs/core/tokens#mint-account) represents a specific type of token and stores global metadata about the token such as the total supply and mint authority, which is the address authorized to create new units of a token.
- A [Token Account](https://solana.com/docs/core/tokens#token-account) keeps track of individual ownership of how many units of a specific type of token (mint account) are owned by a specific address.

See also my article [Fungible Tokens across blockchains - Solana (SPL token)](https://rya-sge.github.io/access-denied/2024/07/12/fungible-tokens-blockchains/#solana-spl-token)

Reference: [solana.com/docs/core/tokens](https://solana.com/docs/core/tokens)

- Tokens programs: to create different SPL token

| Ethereum / [ERC-20](https://eips.ethereum.org/EIPS/eip-20)   | Solana / SPL token                                           |
| ------------------------------------------------------------ | ------------------------------------------------------------ |
| Fungible tokens use the ERC-20 standard, a general interface that an ERC-20 token must respect | Integrated program<br />No general interface                 |
| Smart contract template to create a new token                | There is a single token program (spl-token-progran)          |
| To create a new token, you deploy ERC smart contract on-chain | You deploy and interact with SPL program via Solana CLI, see [my article](https://rya-sge.github.io/access-denied/2022/08/06/solana-spl-token/) |

Example

![solana-token-program.drawio]({{site.url_complet}}/assets/article/blockchain/solana/solana-token-program.drawio.png)

We have our *Token Program* and our *System Program*

1. The user Alice owns the private key of the *System Account* (wallet)
2. First, we ask our T*oken program* to create our *Mint account*
   1. This mint account is owned by *Token Program*
   2. The `mint_authority` can burn and mint tokens. It can be our user Alice
   3. The *Token Program* contains several different fields related to fungible tokens: supply, decimal
3. Alice with its wallet can ask the Mint account to burn and mint tokens from the Token Account to the Alice wallet

### Program Derived Address [#](https://solana.com/docs/core#program-derived-address)

Program Derived Addresses (PDAs) provide developers on Solana with two main use cases:

- **Deterministic Account Addresses**: PDAs provide a mechanism to deterministically derive an address using a combination of optional "seeds" (predefined inputs) and a specific program ID.
- **Enable Program Signing**: The Solana runtime enables programs to "sign" for PDAs which are derived from its program ID.

You can think of PDAs as a way to create hashmap-like structures on-chain from a predefined set of inputs such as strings, numbers and other account addresses.

Learn more about [Program Derived Address](https://solana.com/docs/core/pda) here.

Reference: [RareSkills - PDA (Program Derived Address) vs Keypair Account in Solana](https://www.rareskills.io/post/solana-pda)

## Transactions and Instructions [#](https://solana.com/docs/core#transactions-and-instructions)

On Solana, we send [transactions](https://solana.com/docs/core/transactions#transaction) to interact with the network. Transactions include one or more [instructions](https://solana.com/docs/core/transactions#instruction), each representing a specific operation to be processed. The execution logic for instructions is stored on [programs](https://solana.com/docs/core/programs) deployed to the Solana network, where each program stores its own set of instructions.

### 5 commandments of Solana Transactions

- All program input are potentially malicious
  - User composes an instructions/transactions
  - User provides all the accounts

- Check the signers

- Check the owner

- Beware of unexpected order of instructions within transaction

- Think of compute budget

See also my article [Solana Programs - Basic Security with Anchor](https://rya-sge.github.io/access-denied/2024/08/20/solana-smart-contract-basic-security/)

Learn more about [Transactions](https://solana.com/docs/core/transactions) and [Instructions](https://solana.com/docs/core/transactions#instruction) here.

## Fees on Solana [#](https://solana.com/docs/core#fees-on-solana)

The Solana blockchain has a few different types of fees and costs that are incurred to use the permissionless network. These can be segmented into a few specific types:

- [Transaction Fees](https://solana.com/docs/core/fees#transaction-fees) - A fee to have validators process transactions/instructions
- [Prioritization Fees](https://solana.com/docs/core/fees#prioritization-fees) - An optional fee to boost transactions processing order
- [Rent](https://solana.com/docs/core/fees#rent) - A withheld balance to keep data stored on-chain

**Rent** is the fee deposited into every [Solana Account](https://solana.com/docs/core/accounts) to keep its associated data available on-chain.

- This fee is withheld in the normal lamport balance on every account 
- When an account's owner no longer desires to keep this data on-chain and available in the global state, the owner can close the account and reclaim the rent deposit.

Learn more about [Fees on Solana](https://solana.com/docs/core/fees) here.

## Cross Program Invocation [#](https://solana.com/docs/core#cross-program-invocation)

A Cross Program Invocation (CPI) refers to when one program invokes the instructions of another program. This mechanism allows for the composability of Solana programs.

Each CPI instruction must specify the following information:

- **Program address**: Specifies the program being invoked
- **Accounts**: Lists every account the instruction reads from or writes to, including other programs
- **Instruction Data**: Specifies which instruction on the program to invoke, plus any additional data required by the instruction (function arguments).

Programs can execute CPIs using either `invoke` or `invoke_signed` within their instructions

- `invoke` is used when all required signatures are accessible prior to invocation, without the need for PDAs to act as signers. This is the case when you use the original transaction signature that was passed into your program.
- `invoke_signed` is used when PDAs from the calling program are required as signers in the CPI

```rust
// Used when there are not signatures for PDAs needed
pub fn invoke(
    instruction: &Instruction,
    account_infos: &[AccountInfo<'_>]
) -> ProgramResult
 
// Used when a program must provide a 'signature' for a PDA, hence the signer_seeds parameter
pub fn invoke_signed(
    instruction: &Instruction,
    account_infos: &[AccountInfo<'_>],
    signers_seeds: &[&[&[u8]]]
) -> ProgramResult
```

Learn more about [Cross Program Invocation](https://solana.com/docs/core/cpi) here.

Reference: [Solanacookbook.com/core-concepts/cpi.html#facts](https://solanacookbook.com/core-concepts/cpi.html#facts)

## Related articles

- [Compressed NFTs on Solana - How Many Writers Update One Merkle Tree]({{site.url_complet}}/2026/12/03/solana-concurrent-merkle-tree-compressed-nfts/)
- [Solana Programs - Basic Security with Anchor]({{site.url_complet}}/2024/08/20/solana-smart-contract-basic-security/)
- [Solana Staking - Overview]({{site.url_complet}}/2025/11/09/solana-staking-overview/)
- [Fuzzing Solana Programs with Trident]({{site.url_complet}}/2026/03/13/fuzzing-solana-programs-with-trident/)
- [Introduction to Solana Anchor — Core Concepts and Testing]({{site.url_complet}}/2026/03/13/solana-anchor-introduction/)
- [Bio's Voter Stake Registry - Vote-Escrow Governance on Solana with spl-governance]({{site.url_complet}}/2026/09/18/bio-voter-stake-registry-vote-escrow-spl-governance/)
