---
layout: post
title: Solana SPL token - Command
date:   2025-10-13
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: blockchain solana
tags: solana spl-token token-2022 token
description: "Reference of the spl-token command line on Solana: mint and token accounts, every command, the create-token flags and the Token-2022 extensions they enable."
image: /assets/article/blockchain/solana/2025-10-13-solana-spl-cli-mindmap.png
isMath: 
isMermaid: true
---

The Solana blockchain supports the **SPL Token standard**, which defines how fungible and non-fungible tokens are created, transferred, and managed on the network. 

- For developers and issuers, the **command-line interface (CLI)** provides a direct way to interact with the token program. 
- Using the Solana CLI and the `spl-token` tool, it is possible to create tokens, configure authorities, manage accounts, and use advanced extensions introduced with **Token-2022**.

You can find more details and steps in my article: [Introduction to Solana and the spl-token command line](https://rya-sge.github.io/access-denied/2022/08/06/solana-spl-token/) as well as more details about Solana here [Solana Core Concept](https://rya-sge.github.io/access-denied/2024/09/19/solana-core-concept/)

This article lists the commands available in the `spl-token` command line.

[TOC]

## What you need to know first

The command reference below assumes a few Solana mechanisms that it uses without explaining them.

- **Solana account model**: all state lives in accounts, and each account has an owner program that alone can modify its data. Mint accounts and token accounts are owned by the Token Program; see [Solana Core Concept]({{site.url_complet}}/2024/09/19/solana-core-concept/).
- **Keypair and CLI configuration**: the CLI signs transactions with a keypair file named in its configuration file (`-C`). Options such as `-u` choose the cluster (`mainnet-beta`, `devnet`, ...) and `--fee-payer` chooses which keypair pays the transaction fee.
- **Lamports and rent exemption**: one SOL is 1,000,000,000 lamports, and an account must hold a minimum lamport balance proportional to its size to stay on chain. `close` returns these lamports when an account is no longer needed, and `withdraw-excess-lamports` recovers lamports held above that minimum.
- **Wrapped SOL**: native SOL is not an SPL token, so it is held in a token account of the native mint to be used like one. `wrap`, `unwrap` and `sync-native` move SOL into and out of such an account.
- **Token-2022 and extensions**: Token-2022 is a second token program, with its own program id (`--program-id`), that adds optional extensions to mints and token accounts. Transfer fees, transfer hooks, metadata, groups, confidential transfers and interest-bearing tokens are all extensions, and most mint extensions have to be enabled when the mint is created, which is why they appear as `create-token` flags.
- **Cross-program invocation (CPI)**: a call from one on-chain program to an instruction of another. The CPI Guard extension restricts what can be done with a token account when the request comes through such a call instead of a transaction signed by the owner.
- **Durable nonce**: a transaction normally references a recent blockhash and expires after about 150 slots. A nonce account (`--nonce`) replaces that blockhash, so a transaction can be signed long before it is submitted, for example by several offline signers.

## Solana concept - Reminder

- Tokens on Solana are digital assets that represent ownership over diverse categories of assets.
- Tokens on Solana are referred to as SPL ([Solana Program Library](https://github.com/solana-program)) Tokens.

### Type of account

- [Token Programs](https://solana.com/docs/tokens#token-program) contain all instruction logic for interacting with tokens on the network (both fungible and non-fungible).
- A [Mint Account](https://solana.com/docs/tokens#mint-account) represents a specific token and stores global metadata about the token such as the total supply and mint authority (address authorized to create new units of a token).
- A [Token Account](https://solana.com/docs/tokens#token-account) tracks individual ownership of tokens for a specific mint account for a specific owner.
- An [Associated Token Account](https://solana.com/docs/tokens#associated-token-account) is a Token Account created with an address derived from the owner and mint account addresses.

#### Mint account

Tokens on Solana are uniquely identified by the address of a [Mint Account](https://github.com/solana-program/token/blob/6d18ff73b1dd30703a30b1ca941cb0f1d18c2b2a/program/src/state.rs#L16-L30) owned by the Token Program. This account acts as a global counter for a specific token and stores data such as:

- **Supply**: Total supply of the token
- **Decimals**: Decimal precision of the token
- **Mint authority**: The account authorized to create new units of the token, increasing the supply
- **Freeze authority**: The account authorized to freeze tokens in a Token Account, preventing them from being transferred or burned

```rust
pub struct Mint {
    /// Optional authority used to mint new tokens. The mint authority may only
    /// be provided during mint creation. If no mint authority is present
    /// then the mint has a fixed supply and no further tokens may be
    /// minted.
    pub mint_authority: COption<Pubkey>,
    /// Total supply of tokens.
    pub supply: u64,
    /// Number of base 10 digits to the right of the decimal place.
    pub decimals: u8,
    /// Is `true` if this structure has been initialized
    pub is_initialized: bool,
    /// Optional authority to freeze token accounts.
    pub freeze_authority: COption<Pubkey>,
}
```



#### Token account

The Token Program creates [Token Accounts](https://github.com/solana-program/token/blob/6d18ff73b1dd30703a30b1ca941cb0f1d18c2b2a/program/src/state.rs#L87-L108) to track individual ownership of each token unit. A Token Account stores data such as:

- **Mint**: The token the Token Account holds units of
- **Owner**: The account authorized to transfer tokens from the Token Account
- **Amount**: Number of the tokens the Token Account currently holds

```rust
pub struct Account {
    /// The mint associated with this account
    pub mint: Pubkey,
    /// The owner of this account.
    pub owner: Pubkey,
    /// The amount of tokens this account holds.
    pub amount: u64,
    /// If `delegate` is `Some` then `delegated_amount` represents
    /// the amount authorized by the delegate
    pub delegate: COption<Pubkey>,
    /// The account's state
    pub state: AccountState,
    /// If is_native.is_some, this is a native token, and the value logs the
    /// rent-exempt reserve. An Account is required to be rent-exempt, so
    /// the value is used by the Processor to ensure that wrapped SOL
    /// accounts do not drop below this threshold.
    pub is_native: COption<u64>,
    /// The amount delegated
    pub delegated_amount: u64,
    /// Optional authority to close the account.
    pub close_authority: COption<Pubkey>,
}
```



## Global command

The table lists every `spl-token` subcommand with a one-line description, and the Target column says whether it acts on a token mint or a token account.

| Command                                   | Target<br />[Token Account, Token Mint, -] | Description                                                  |
| ----------------------------------------- | ------------------------------------------ | ------------------------------------------------------------ |
| `accounts`                                |                                            | List all token accounts by owner                             |
| `address`                                 |                                            | Get wallet address                                           |
| `apply-pending-balance`                   |                                            | Collect confidential tokens from pending to available balance |
| `approve`                                 | Token account                              | Approve a delegate for a token account                       |
| `authorize`                               | Token mint or  token account               | Authorize a new signing keypair to a token or token account  |
| `balance`                                 | Token account                              | Get token account balance                                    |
| `bench`                                   | -                                          | Token benchmarking facilities                                |
| `burn`                                    | Token account                              | Burn tokens from an account                                  |
| `close`                                   | Token account                              | Close a token account                                        |
| `close-mint`                              | Token mint                                 | Close a token mint                                           |
| `configure-confidential-transfer-account` |                                            | Configure confidential transfers for token account           |
| `create-account`                          | Token mint                                 | Create a new token account                                   |
| `create-multisig`                         | -                                          | Create a new account describing an M:N multisignature        |
| `create-token`                            | -                                          | Create a new token                                           |
| `deposit-confidential-tokens`             |                                            | Deposit amounts for confidential transfers                   |
| `disable-confidential-credits`            |                                            | Disable confidential transfers for token account             |
| `disable-cpi-guard`                       |                                            | Disable CPI Guard for token account                          |
| `disable-non-confidential-credits`        |                                            | Disable non-confidential transfers for token account         |
| `disable-required-transfer-memos`         |                                            | Disable required transfer memos for token account            |
| `display`                                 | Token mint                                 | Query details of an SPL Token mint, account, or multisig by address |
| `enable-confidential-credits`             |                                            | Enable confidential transfers for token account (use `configure...` first) |
| `enable-cpi-guard`                        |                                            | Enable CPI Guard for token account                           |
| `enable-non-confidential-credits`         |                                            | Enable non-confidential transfers for token account          |
| `enable-required-transfer-memos`          |                                            | Enable required transfer memos for token account             |
| `freeze`                                  | Token account                              | Freeze a token account                                       |
| `gc`                                      |                                            | Cleanup unnecessary token accounts                           |
| `help`                                    |                                            | Prints help message for commands                             |
| `initialize-group`                        | Token mint                                 | Initialize group extension on a token mint                   |
| `initialize-member`                       | Token mint                                 | Initialize group member extension on a token mint            |
| `initialize-metadata`                     | Token mint                                 | Initialize metadata extension on a token mint                |
| `mint`                                    | Token mint                                 | Mint new tokens                                              |
| `pause`                                   | Token mint                                 | Pause mint, burn, and transfer                               |
| `resume`                                  | Token mint                                 | Resume mint, burn, and transfer                              |
| `revoke`                                  | Token account                              | Revoke a delegate's authority                                |
| `set-interest-rate`                       | Token mint                                 | Set the interest rate for an interest-bearing token          |
| `set-transfer-fee`                        | Token mint                                 | Set the transfer fee for a token with a configured transfer fee |
| `set-transfer-hook`                       | Token mint                                 | Set the transfer hook program id for a token                 |
| `supply`                                  | Token mint                                 | Get token supply                                             |
| `sync-native`                             |                                            | Sync a native SOL token account to its underlying lamports   |
| `thaw`                                    | Token account                              | Thaw a token account                                         |
| `transfer`                                | Token mint                                 | Transfer tokens between accounts                             |
| `unwrap`                                  |                                            | Unwrap a SOL token account                                   |
| `update-confidential-transfer-settings`   |                                            | Update confidential transfer configuration for a token       |
| `update-default-account-state`            |                                            | Update default account state for the mint (requires extension) |
| `update-group-address`                    | Token mint                                 | Update group pointer address for the mint (requires extension) |
| `update-group-max-size`                   |                                            | Update the maximum number of members for a group             |
| `update-member-address`                   | Token mint                                 | Update group member pointer address for the mint (requires extension) |
| `update-metadata`                         | Token mint                                 | Update metadata on a token mint (with extension)             |
| `update-metadata-address`                 | Token mint                                 | Update metadata pointer address for the mint (requires extension) |
| `withdraw-confidential-tokens`            |                                            | Withdraw amounts for confidential transfers                  |
| `withdraw-excess-lamports`                |                                            | Withdraw lamports from a Token Program owned account         |
| `withdraw-withheld-tokens`                | Token account                              | Withdraw withheld transfer fee tokens from mint and/or accounts |
| `wrap`                                    | -                                          | Wrap native SOL in a SOL token account                       |



### Details

- `authorize`

Authorize a new signing keypair to a token or token account

```
spl-token authorize [OPTIONS] <TOKEN_ADDRESS> <AUTHORITY_TYPE> [--] [AUTHORITY_ADDRESS]
```

- `burn`

Burn tokens from an account

```bash
spl-token burn [OPTIONS] <TOKEN_ACCOUNT_ADDRESS> <TOKEN_AMOUNT>
```

- `close`

Close a token account

```bash
spl-token close [OPTIONS] [--] [TOKEN_MINT_ADDRESS]
```

- `create-account`

Create a new token account

```bash
spl-token create-account [OPTIONS] <TOKEN_MINT_ADDRESS> [ACCOUNT_KEYPAIR]
```

- `create-multisig`

```
spl-token create-multisig [OPTIONS] <MINIMUM_SIGNERS> <MULTISIG_MEMBER_PUBKEY>
```

- `create-token`

```
spl-token create-token [OPTIONS] [--] [TOKEN_KEYPAIR]
```

- `display`

Query details of an SPL Token mint, account, or multisig by address

```
spl-token display [OPTIONS] <TOKEN_ADDRESS>
```

- `enable-cpi-guard`
- `enable-required-transfer-memos`
- `freeze`

Freeze a token account

```
spl-token freeze [OPTIONS] <TOKEN_ACCOUNT_ADDRESS>
```

- `initialize-metadata`

```bash
spl-token initialize-metadata [OPTIONS] <TOKEN_MINT_ADDRESS> <TOKEN_NAME> <TOKEN_SYMBOL> <TOKEN_URI>
```

- `mint`

Mint new tokens

```bash
spl-token mint [OPTIONS] <TOKEN_MINT_ADDRESS> <TOKEN_AMOUNT> [--] [RECIPIENT_TOKEN_ACCOUNT_ADDRESS]
```

- `pause`

Pause mint, burn, and transfer

```
 spl-token pause [OPTIONS] <TOKEN_MINT_ADDRESS>
```

- `resume`

Resume mint, burn, and transfer

```
spl-token resume [OPTIONS] <TOKEN_MINT_ADDRESS>
```

- `revoke`

Revoke a delegate's authority

```
spl-token revoke [OPTIONS] <TOKEN_ACCOUNT_ADDRESS>
```

- `set-interest-rate`

Set the interest rate for an interest-bearing token

```
 spl-token set-interest-rate [OPTIONS] <TOKEN_MINT_ADDRESS> <RATE>
```

- `set-transfer-fee`

Set the transfer fee for a token with a configured transfer fee

```
spl-token set-transfer-fee [OPTIONS] <TOKEN_MINT_ADDRESS> <FEE_IN_BASIS_POINTS> <MAXIMUM_FEE>
```

- `set-transfer-hook`

```
spl-token set-transfer-hook [OPTIONS] <TOKEN_MINT_ADDRESS> [NEW_PROGRAM_ID]
```

- `supply`

Get token supply

```
spl-token supply [OPTIONS] <TOKEN_MINT_ADDRESS>
```

- `thaw`

Thaw a token account

```
spl-token thaw [OPTIONS] <TOKEN_ACCOUNT_ADDRESS>
```

- `transfer`

  Transfer tokens between accounts

```rust
spl-token transfer [OPTIONS] <TOKEN_MINT_ADDRESS> <TOKEN_AMOUNT> <RECIPIENT_WALLET_ADDRESS or RECIPIENT_TOKEN_ACCOUNT_ADDRESS>
```

- `update-default-account-state`

Updates default account state for the mint. Requires the default account state extension.

```
 spl-token update-default-account-state [OPTIONS] <TOKEN_MINT_ADDRESS> <STATE>
```

- `update-group-address`

Updates group pointer address for the mint. Requires the group pointer extension

```bash
spl-token update-group-address [OPTIONS] <TOKEN_MINT_ADDRESS> [--] [GROUP_ADDRESS]
```

- `update-member-address`

Updates group member pointer address for the mint. Requires the group member pointer extension.

```
 spl-token update-member-address [OPTIONS] <TOKEN_MINT_ADDRESS> [--] [MEMBER_ADDRESS]
```

- `update-metadata`

Update metadata on a token mint that has the extension

```
spl-token update-metadata [OPTIONS] <TOKEN_MINT_ADDRESS> <FIELD_NAME> [VALUE_STRING]
```

- `update-metadata-address`

```
spl-token update-metadata-address [OPTIONS] <TOKEN_MINT_ADDRESS> [--] [METADATA_ADDRESS]
```

- `withdraw-withheld-tokens`

```bash
spl-token withdraw-withheld-tokens [OPTIONS] <FEE_RECIPIENT_ADDRESS> <SOURCE_ADDRESS|--include-mint> [--]
```

- `wrap`

Wrap native SOL in a SOL token account

```
spl-token wrap [OPTIONS] <AMOUNT> [KEYPAIR]
```



## Create token

### `spl-token create-token` 

Command Reference

| Section     | Option / Flag                              | Description                                                  |
| ----------- | ------------------------------------------ | ------------------------------------------------------------ |
| **General** | `spl-token create-token`                   | Create a new token                                           |
| **FLAGS**   | `--enable-close`                           | Enable the mint authority to close this mint                 |
|             | `--enable-freeze`                          | Enable the mint authority to freeze token accounts for this mint |
|             | `--enable-group`                           | Enable group configurations in the mint (requires initialization) |
|             | `--enable-member`                          | Enable group member configurations in the mint (requires initialization) |
|             | `--enable-metadata`                        | Enable metadata in the mint (requires initialization)        |
|             | `--enable-non-transferable`                | Permanently force tokens to be non-transferable (they may still be burned) |
|             | `--enable-permanent-delegate`              | Enable the mint authority to act as a permanent delegate     |
|             | `-h, --help`                               | Prints help information                                      |
|             | `-V, --version`                            | Prints version information                                   |
|             | `-v, --verbose`                            | Show additional information                                  |
| **OPTIONS** | `-C, --config <PATH>`                      | Configuration file to use                                    |
|             | `--decimals <DECIMALS>`                    | Number of base 10 digits to the right of the decimal (default: 9) |
|             | `--default-account-state <STATE>`          | Set default account state (`initialized` or `frozen`)        |
|             | `--enable-confidential-transfers <POLICY>` | Enable confidential transfers (`auto` or `manual`)           |
|             | `--fee-payer <KEYPAIR>`                    | Specify fee-payer account (file, ASK keyword, or pubkey + signer) |
|             | `--group-address <ADDRESS>`                | Address for token group configurations                       |
|             | `--interest-rate <RATE_BPS>`               | Set interest rate in basis points (defaults to mint authority) |
|             | `-u, --url <URL_OR_MONIKER>`               | RPC URL or cluster moniker (`mainnet-beta`, `testnet`, `devnet`, `localhost`) |
|             | `--member-address <ADDRESS>`               | Address for token member configurations                      |
|             | `--with-memo <MEMO>`                       | Attach a memo string to the transaction                      |
|             | `--metadata-address <ADDRESS>`             | Address for token metadata                                   |
|             | `--mint-authority <ADDRESS>`               | Mint authority address (defaults to client keypair)          |
|             | `--nonce <PUBKEY>`                         | Nonce account for nonced transaction (for long signing processes) |
|             | `--nonce-authority <KEYPAIR>`              | Keypair for signing a nonced transaction                     |
|             | `--output <FORMAT>`                        | Output format (`json`, `json-compact`)                       |
|             | `-p, --program-id <ADDRESS>`               | SPL Token program id                                         |
|             | `--transfer-fee <FEE_BPS> <MAX_FEE>`       | Add a transfer fee; mint authority can set/withdraw fees     |
|             | `--transfer-hook <PROGRAM_ID>`             | Enable mint authority to set transfer hook program           |
| **ARGS**    | `<TOKEN_KEYPAIR>`                          | Token keypair (file or ASK keyword, defaults to randomly generated) |


## Conclusion

The command reference comes down to a few points about how `spl-token` maps onto the Token Program's accounts.

- A token is identified by its mint account, which stores the supply, the decimals, the mint authority and the freeze authority; balances live in token accounts, one per owner and mint, and an Associated Token Account has an address derived from the owner and the mint.
- Each command acts either on a mint, as `mint` or `pause` do, or on a token account, as `burn` or `close` do. The Target column of the command table records which one where it is known.
- Authorities are managed from the command line: `authorize` changes a signing authority on a mint or a token account, `freeze` and `thaw` use the freeze authority, and `approve` and `revoke` add and remove a delegate.
- Most Token-2022 extensions are chosen when the mint is created, through flags of `create-token`: closing the mint, freezing accounts, non-transferable units, a permanent delegate, a transfer fee, a transfer hook, an interest rate, confidential transfers, metadata and groups. The Token-2022 program itself is selected with `--program-id`.
- Once the mint exists, dedicated commands adjust the extensions that were enabled: `set-transfer-fee`, `set-transfer-hook`, `set-interest-rate`, `update-metadata`, `update-default-account-state` and the `update-*-address` pointer commands.
- Native SOL goes through a token account of the native mint: `wrap`, `unwrap` and `sync-native` move lamports in and out of it.

The diagram summarises the life of a token with the CLI: the choices fixed at `create-token`, the accounts it creates, and the commands that act on each of them afterwards.

```mermaid
flowchart TD
    CT["create-token (flags fix the extensions)"] --> M["Mint account: supply, decimals, authorities"]
    PID["--program-id selects Token-2022"] --> CT
    M --> CA["create-account"]
    CA --> TA["Token account: owner, amount, delegate"]
    M --> MINT["mint: new units"]
    MINT --> TA
    TA --> MOVE["transfer, burn, close"]
    M --> AUTH["authorize: change an authority"]
    M --> FRZ["freeze / thaw a token account"]
    FRZ --> TA
    TA --> DEL["approve / revoke a delegate"]
    M --> EXT["set-transfer-fee, set-transfer-hook, set-interest-rate, update-metadata"]
    M --> PAUSE["pause / resume mint, burn, transfer"]
    SOL["wrap / unwrap / sync-native"] --> TA
```

![Mindmap of the spl-token command line covering Solana account concepts, global commands, token creation, mint and freeze authorities, and Token-2022 extensions]({{site.url_complet}}/assets/article/blockchain/solana/2025-10-13-solana-spl-cli-mindmap.png)

## Annex

### Key Terms

The table defines the token vocabulary the command descriptions rely on, from the account types to the Token-2022 extensions.

| Term | Definition |
|------|------------|
| **SPL Token** | The Solana Program Library token standard, which defines how fungible and non-fungible tokens are created, transferred and managed. |
| **Token Program** | The on-chain program that holds all the instruction logic for tokens and owns every mint and token account. |
| **Token-2022** | The newer token program that adds optional extensions (transfer fee, transfer hook, metadata, confidential transfer, ...) on top of the original token instructions. |
| **Mint account** | The account that identifies a token and stores its supply, decimals, mint authority and freeze authority. |
| **Token account** | The account that records how many units of one mint a given owner holds, with an optional delegate and close authority. |
| **Associated Token Account** | A token account whose address is derived from the owner and mint addresses. |
| **Mint authority** | The account allowed to mint new units; a mint without one has a fixed supply. |
| **Freeze authority** | The account allowed to freeze a token account, which then cannot transfer or burn, and to thaw it again. |
| **Delegate** | An account approved by the owner (`approve`) to move up to a delegated amount from a token account, until `revoke` removes it. |
| **Permanent delegate** | A Token-2022 option (`--enable-permanent-delegate`) that lets the mint authority act as a delegate on every token account of the mint. |
| **Multisig** | An account created with `create-multisig` that describes an M-of-N set of signers and can be used as an authority. |
| **Transfer fee** | A Token-2022 extension that withholds a fee in basis points, up to a maximum, on each transfer; `withdraw-withheld-tokens` collects it. |
| **Transfer hook** | A Token-2022 extension that names a program to be called on every transfer of the token. |
| **Confidential transfer** | A Token-2022 extension for transfers whose amounts are kept confidential, with a pending and an available balance that `apply-pending-balance` reconciles. |
| **Default account state** | A mint setting that makes new token accounts start `initialized` or `frozen`. |
| **Non-transferable token** | A token created with `--enable-non-transferable`, whose units can never be transferred but can still be burned. |
| **Wrapped SOL** | Native SOL held in a token account so that it can be used like an SPL token. |

## Frequently Asked Questions

**Q: What is the difference between a mint account and a token account?**

The mint account identifies the token and stores its global data: supply, decimals, mint authority and freeze authority. A token account records how many units of one mint a single owner holds, together with an optional delegate, a state (for example frozen) and an optional close authority.

**Q: Which command creates the account that receives tokens, and which one fills it?**

`create-account <TOKEN_MINT_ADDRESS>` creates the token account for the mint, and `mint <TOKEN_MINT_ADDRESS> <TOKEN_AMOUNT> [RECIPIENT_TOKEN_ACCOUNT_ADDRESS]` issues new units into it. Only the mint authority can sign the `mint` command.

**Q: Why are most Token-2022 options flags of `create-token` rather than separate commands?**

Most mint extensions have to be enabled when the mint is created, so the choice is made once, through flags of `create-token` such as the transfer fee or the non-transferable option. The separate commands that exist afterwards (`set-transfer-fee`, `set-transfer-hook`, `set-interest-rate`, `update-metadata`) only change the parameters of an extension that is already there.

**Q: What does freezing a token account do, and who can do it?**

`freeze` sets the account so that its tokens can no longer be transferred or burned, and `thaw` reverses it. Both need the mint's freeze authority, which `create-token` can grant with `--enable-freeze`; a mint can also make every new account start frozen with `--default-account-state frozen`.

**Q: An issuer wants a token that holders cannot move, but that the issuer can still take back. Which options combine to do that?**

Two `create-token` flags cover it:

- `--enable-non-transferable` makes the units permanently non-transferable, although they can still be burned;
- `--enable-permanent-delegate` lets the mint authority act as a delegate on every token account of the mint.

Both have to be set when the mint is created, and `--program-id` has to point at the Token-2022 program, since these are Token-2022 extensions.

**Q: How is native SOL used with the token commands?**

SOL is not an SPL token itself, so `wrap` moves it into a token account of the native mint, `unwrap` turns that account back into SOL, and `sync-native` aligns the token balance of that account with the lamports it holds.

## Gaps

The command list comes from the CLI's help output, and a few points about it are not settled by the sources this article cites.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The `spl-token` version whose help output the tables reproduce is not recorded. | Without it, a reader cannot tell whether a command such as `pause` or `close-mint`, or a default such as 9 decimals, applies to the release they run. | Run `spl-token --version` and `spl-token <command> --help` on the release in use, and record the version in References. |
| The References entry "SPL command line - help section" has no URL or date. | A reader cannot check the text against a public source. | The public spl-token documentation of the Solana Program Library; its current URL was not opened for this article. |
| The Target column of the command table is empty for about twenty commands (for example `wrap` is marked `-`, `sync-native` and the confidential-transfer commands are blank). | A reader cannot tell from the table whether those commands act on a mint or a token account. | The argument names in `spl-token <command> --help` for each blank row. |
| The `--interest-rate` row says the option "defaults to mint authority", which describes an authority, not a rate. | The row likely merges the rate with the rate-authority default and can mislead. | The `create-token --help` text for `--interest-rate` and the rate-authority option. |
| `enable-cpi-guard` and `enable-required-transfer-memos` appear in the Details list without a description or a syntax line. | The two entries give the reader nothing beyond the command name. | `spl-token enable-cpi-guard --help` and `spl-token enable-required-transfer-memos --help`. |
| The prerequisites recall general background not taken from a cited source: 1 SOL = 1,000,000,000 lamports, a recent blockhash expiring after about 150 slots, and most mint extensions having to be enabled at creation. | These points were added from general knowledge and should be checked before being relied on. | [Solana documentation, Tokens](https://solana.com/docs/tokens) and the Solana documentation on transactions and durable nonces. |
| The `Mint` and `Account` structs are quoted from the original Token Program at a pinned commit; the Token-2022 account layout with its extensions is not shown. | A reader inspecting a Token-2022 mint or account needs that layout as well as the base struct. | The [solana-program/token](https://github.com/solana-program/token/blob/6d18ff73b1dd30703a30b1ca941cb0f1d18c2b2a/program/src/state.rs#L16-L30) state file at the cited commit, and the Token-2022 repository of the same organisation. |
| The mindmap names branches ("Config & cluster", "Keypair management", "Revoking authority") that the body does not develop. | The cover image promises sections the article does not contain. | Either add short sections on those topics or redraw the mindmap from the current headings. |

## References

- SPL command line - help section

### Related articles

- [Introduction to Solana and the spl-token command line]({{site.url_complet}}/2022/08/06/solana-spl-token/)
- [Solana Core Concept]({{site.url_complet}}/2024/09/19/solana-core-concept/)
- [Three Launchpad Bugs from the Bio Protocol Solana Audits - Stranded Supply, Refund Races and Dust Denial of Service]({{site.url_complet}}/2026/09/22/bio-launchpad-solana-audit-findings/)
