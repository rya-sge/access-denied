---
layout: post
title: "Cyfrin First Fight 38 - Rock Paper Scissors"
date: 2025-05-07
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: solidity blockchain
tags: ctf cyfrin first-fight
series: cyfrin-first-fight
description: First Fight 38 - Rock Paper Scissors DApp is a fully decentralized implementation of the classic Rock Paper Scissors game on Ethereum.
image: /assets/article/blockchain/audit/2025-05-07-cyfrin-first-fight-38-rock-paper-scissor-mindmap.png
isMath: false
isMermaid: true
---

Rock Paper Scissors DApp is a fully decentralized implementation of the classic Rock Paper Scissors game on Ethereum. The protocol allows players to compete in a fair and transparent manner with bets placed in ETH or using special Winner Tokens.

This article describes the [First Fight 38](https://codehawks.cyfrin.io/c/2025-04-rock-paper-scissors) from Cyfrin.

The code is available on [GitHub](https://github.com/CodeHawks-Contests/2025-04-rock-paper-scissors).

[TOC]

## What you need to know first

The findings below rely on a few Solidity mechanisms and vulnerability classes that the article uses without explaining them.

- **Commit-reveal scheme**: a player first publishes a hash of their move combined with a secret salt, then reveals the move and the salt in a second transaction so the contract can check them against the hash. The game uses it so that neither player sees the other's move before committing, and several findings (H-04, H-05, M-03) break the ordering or the binding of these two phases.
- **ERC-20 `approve` and `transferFrom`**: a holder first allows a spender to move part of their balance with `approve`, and the spender then pulls the tokens with `transferFrom`. The token games use this to move one Winning Token from each player into the contract; see [Fungible Tokens across blockchains]({{site.url_complet}}/2024/07/12/fungible-tokens-blockchains/).
- **Low-level `call` and `receive()`**: `address.call{value: x}("")` sends ETH and returns a success flag instead of reverting, and when the recipient is a contract its `receive()` function runs and may revert. The H-03 denial of service comes from a winner contract whose `receive()` always reverts; [The 2,300 Gas Stipend in Ethereum]({{site.url_complet}}/2026/10/23/ethereum-2300-gas-stipend/) covers the ways of sending ETH.
- **Push versus pull payments**: a push payment sends funds to the recipient inside the function that settles the game, so a recipient that refuses the transfer blocks the whole function. In a pull payment (withdrawal pattern), the contract only records the amount owed and the recipient withdraws it in a separate call, which is the mitigation proposed for H-03.
- **Denial of service (DoS)**: in a smart contract, a DoS is a state in which a function can no longer complete, so the game cannot move to its next state and the funds it holds stay locked. H-03 (the winner contract that refuses ETH) and M-02 (the losing player who stops committing) are both DoS findings.
- **Integer division in Solidity**: dividing two integers truncates the result toward zero, so splitting an amount can leave a remainder that is never paid out. L-02, the ETH lost when a tie is refunded, is a rounding error of this kind.
- **`Ownable` and ERC-173**: OpenZeppelin's `Ownable` contract gives a contract a single owner with standard functions to transfer that ownership and an `OwnershipTransferred` event, as specified by [ERC-173](https://eips.ethereum.org/EIPS/eip-173); `AccessControl` instead manages several named roles. The invalid submission compares the game's custom admin system with these libraries.
- **Foundry cheatcodes**: the proof-of-concept tests use Foundry's `vm.startPrank` to send the following calls from a chosen address and `vm.expectEmit` to assert that an event is emitted.



## Description

Key features:

- Commit-reveal mechanism ensures fair play (no cheating)
- Support for both ETH and token-based games
- Multiple-turn matches with best-of-N scoring
- Automatic prize distribution and winner token rewards
- Timeout protection against non-responsive players

The smart contract system utilizes a commit-reveal pattern to prevent frontrunning and ensure players cannot see their opponent's move before committing their own.

## All submissions

**High Risk Findings**

H-01. PlayerB Address Can Be Overwritten in joinGameWithEth and joinGameWithToken Functions [Selected submission](https://codehawks.cyfrin.io/c/2025-04-rock-paper-scissors/s/cm9pvdedb0005la044w93hs7m) by [vito](https://profiles.cyfrin.io/u/vito)

H-02. Players can join games for free[Selected submission](https://codehawks.cyfrin.io/c/2025-04-rock-paper-scissors/s/cm9lwnrjc0003l204pdhs0j6h) by [5am](https://profiles.cyfrin.io/u/5am)

H-03. [H-1] Denial of Service via ETH Transfer Revert[Selected submission](https://codehawks.cyfrin.io/c/2025-04-rock-paper-scissors/s/cm9lyebbx0003in046t2i9zo8) by [proofofexploit](https://profiles.cyfrin.io/u/proofofexploit)

H-04. [M-2] Invalid TimeoutReveal When Only One Commit Exists[Selected submission](https://codehawks.cyfrin.io/c/2025-04-rock-paper-scissors/s/cm9m03owg000dkv04sme11vtm) by [proofofexploit](https://profiles.cyfrin.io/u/proofofexploit)

H-05. RevealMove before Another Player CommitMove Makes Hacker Win All the Multi-Turns Games[Selected submission](https://codehawks.cyfrin.io/c/2025-04-rock-paper-scissors/s/cm9nw7jay0003lb049th363zm) by [whistleh1995](https://profiles.cyfrin.io/u/whistleh1995)

**Medium Risk Findings**

M-01. Funds received thru receive() are locked🔒[Selected submission](https://codehawks.cyfrin.io/c/2025-04-rock-paper-scissors/s/cm9v7z09f000hk004kjgzcrta) by [dappscout](https://profiles.cyfrin.io/u/dappscout)

M-02. If a player has won the majority of turns, the losing player can prevent the winning player from receiving rewards[Selected submission](https://codehawks.cyfrin.io/c/2025-04-rock-paper-scissors/s/cm9pfwle6000hlh042hdxz8hf) by [37h3rn17y2](https://profiles.cyfrin.io/u/37h3rn17y2)

M-03. Lack of Player Address Binding in Move Commitments Allows Replay and Cheating in RockPaperScissors Contract[Selected submission](https://codehawks.cyfrin.io/c/2025-04-rock-paper-scissors/s/cm9na3tm40003kv041yie1axz) by [bukhara2002](https://profiles.cyfrin.io/u/bukhara2002)

**Low Risk Findings**

L-01. WinningToken Accumulation in the RockPaperScissors Due to Incorrect transferFrom Usage [Selected submission](https://codehawks.cyfrin.io/c/2025-04-rock-paper-scissors/s/cm9soccpp0005lh04cecnuvrh) by [0x_martonyx](https://profiles.cyfrin.io/u/0x_martonyx)

L-02. [H-01] ETH Rounding Error in RockPaperScissors::_handleTie()[Selected submission](https://codehawks.cyfrin.io/c/2025-04-rock-paper-scissors/s/cm9po7q4x0003le047xkedsh6) by [0xshaedyw](https://profiles.cyfrin.io/u/0xshaedyw)

L-03. we can cancel the game even before the revealDeadline[Selected submission](https://codehawks.cyfrin.io/c/2025-04-rock-paper-scissors/s/cm9pwe9ct0005jr04yk6poku2) by [lucky2892000](https://profiles.cyfrin.io/u/lucky2892000)

## My submissions

### High - Function `joinGameWithEth`allows to join a game created with a token as bet

It is possible to join a game where the bet is with a token (`createGameWithToken`without betting the token by calling the function `joinGameWithEth`.

Judge name: Game Staking Inconsistency

#### Summary

It is possible to join a game where the bet is with a token (`createGameWithToken`without betting the token by calling the function `joinGameWithEth`.

#### Vulnerability Details

Concerned function: `joinGameWithEth`

For a game created with `createGameWithToken`, it is possible to join without betting the token by calling the function `joinGameWithEth`.

The check `msg.value == game.bet`will not prevent the attacker to join because since `game.bet`will be set at zero

#### Impact

If the attacker loses the game, no bet token will be transfered to the game creator

#### Tools Used 

Manual analysis / Foundry

PoC

```solidity
function testJoinGameWithTokenThroughETH() public {
        uint256 initialBalance = token.balanceOf(playerB);
        // First create a game with token
        vm.startPrank(playerA);
        token.approve(address(game), 1);
        gameId = game.createGameWithToken(TOTAL_TURNS, TIMEOUT);
        vm.stopPrank();

        vm.startPrank(playerB);
        // Join game though joinGameWithEth
        vm.expectEmit(true, true, false, true);
        emit PlayerJoined(gameId, playerB);

        //game.joinGameWithToken(gameId);
        game.joinGameWithEth(gameId);
        vm.stopPrank();

        // Verify token transfer
        assertEq(token.balanceOf(playerB), initialBalance);
        assertEq(token.balanceOf(address(game)), 1);

        // Verify game state
        (address storedPlayerA, address storedPlayerB,,,,,,,,,,,,,, RockPaperScissors.GameState state) =
            game.games(gameId);

        assertEq(storedPlayerA, playerA);
        assertEq(storedPlayerB, playerB);
        assertEq(uint256(state), uint256(RockPaperScissors.GameState.Created));
    }
```

#### Recommendations

a) use an enum GAME_BET_TYPE to indicate if the bet is with a token or in ether.
Advantage: can be easily extends to add new type of payment

b) Add a second require inside the function `joinGameWithEth` which check the `game.bet`is equal to zero

```solidity
require(game.bet != 0 , "This game requires Token bet");
```



### Low-Two winning tokens are locked in the game smart contract for each token game

Better name from the result: `Minting Instead of Transferring Staked Tokens` or `WinningToken Accumulation in the RockPaperScissors Due to Incorrect transferFrom Usage`

#### Summary

For each token game, there are two winnings/bet tokens locked inside the game smart contract.

#### Vulnerability Details

When a game token is created with the function `createGameWithToken`, the winning token is transfered to the game smart contract.

```solidity
 // Transfer token to contract
 winningToken.transferFrom(msg.sender, address(this), 1);
```

This is also the case when a player B wants to join the game by calling the function `joinGameWithToken`

```solidity
 // Transfer token to contract
winningToken.transferFrom(msg.sender, address(this), 1);
```

But when the winner is chosen, instead of transferred the tokens inside the contract to the winner, the game mints new tokens in the function `_finishTokens`.

```solidity
        // Handle token prizes - winner gets both tokens
        if (game.bet == 0) {
            // Mint a winning token
            winningToken.mint(_winner, 2);
        } else {
            // Mint a winning token for ETH games too
            winningToken.mint(_winner, 1);
        }
```

There is the same problem in the function `_cancelGame`

```solidity
        if (game.bet == 0) {
            if (game.playerA != address(0)) {
                winningToken.mint(game.playerA, 1);
            }
            if (game.playerB != address(0)) {
                winningToken.mint(game.playerB, 1);
            }
        }
```

#### Impact

This design generates several problems:

- The two Winning tokens transferred are locked inside the game contract
- The total supply of the token is "artificially" increased
- The game smart contract must have the minter role on the token, which is not necessary for this use case. It reduces also the possibility in the futur to use another ERC-20 token (e.g USDC) as a winning token for a token game.

```solidity
    function testCompleteTokenGame() public {
        assertEq(token.balanceOf(address(game)), 0);
        gameId = createAndJoinTokenGame();

        // First turn: A=Paper, B=Rock (A wins)
        playTurn(gameId, RockPaperScissors.Move.Paper, RockPaperScissors.Move.Rock);

        // Second turn: A=Rock, B=Scissors (A wins)
        playTurn(gameId, RockPaperScissors.Move.Rock, RockPaperScissors.Move.Scissors);

        // Third turn: A=Paper, B=Scissors (B wins, but A still has more points)
        uint256 tokenBalanceABefore = token.balanceOf(playerA);

        playTurn(gameId, RockPaperScissors.Move.Paper, RockPaperScissors.Move.Scissors);

        // Verify game state
        (,,,,,,,,,,,,, uint8 scoreA, uint8 scoreB, RockPaperScissors.GameState state) = game.games(gameId);

        assertEq(scoreA, 2);
        assertEq(scoreB, 1);
        assertEq(uint256(state), uint256(RockPaperScissors.GameState.Finished));

        // Verify winner received 2 tokens (both players' stakes)
        assertEq(token.balanceOf(playerA) - tokenBalanceABefore, 2);

        // token are locked in the contract
        assertEq(token.balanceOf(address(game)), 2);
    }
```

#### Tools Used 

Foundry

#### Recommendations

Use safeTransferFrom from OpenZeppelin to transfer the token from the game smart contract to the winner instead of minting new tokens.

## Invalid submissions

### RockPaperScissors contract implements custom ownership/admin system instead of using the ownable library from OpenZeppelin

Reason:Non-acceptable severity

#### Summary

RockPaperScissors contract implements custom ownership/admin system instead of using the ownable (or AccessControl) library from OpenZeppelin.

#### Vulnerability Details

While it seems there are no direct vulnerabilities in the implementation, there is no advantage to implement its custom ownership management inside the game contract instead of using the ownable library from OpenZeppelin.
See [https://docs.openzeppelin.com/contracts/5.x/api/access#Ownable](https://docs.openzeppelin.com/contracts/5.x/api/access#Ownable)

Using this library brings several advantage:

- Battle tested and audited contract
- Implements ERC-173:
  - Standardized functions to manage ownership
  - Standardized functions emitted when there is a transferred of ownership.
    For example, the custom function `setAdmin`does not emit an event while the OpenZeppelin implementation will emit the event: `emit OwnershipTransferred(oldOwner, newOwner);`
- Reduce the cost of an audit since there is no need to include the OpenZeppelin library in the scope of the contract (save precious money)

#### Impact

- Add unnecessary complexity to the contract
- Does not implement ERC-173 which could make easier to monitor admin/owner change

Additionnaly, the implementation does not respect the following specification:
"**Admin**: The protocol administrator who can update timeout parameters and withdraw accumulated fees
**Contract Owner**: Initially the deployer of the contract, capable of setting a new admin"

Here we can see that there are two different roles: the contract owner and the admin, but only the admin is set at deployment.
This is also why I have increases my initial severity from Low to medium

#### Tools Used

Manual analysis

#### Recommendations

Use the library ownable from OpenZeppelin
OR AccessControl if the author want several separate roles

----

## What I have missed

I missed a lot of vulnerabilities in this contest.

### Summary tab

The table lists each finding I missed with its official summary, what I noticed during the contest, and what to do differently in the next one.

| Severity | Title                                                        | Summary                                                      | During the contest                                     | Next contest                                          |
| -------- | ------------------------------------------------------------ | ------------------------------------------------------------ | ------------------------------------------------------ | ----------------------------------------------------- |
| Hight    | H-01. [H-1] Denial of Service via ETH Transfer Revert        | The contract `RockPaperScissors.sol` attempts to transfer ETH to the winner of a game using a low-level call. If the _winner is a contract that reverts on receiving ETH (e.g., using a receive() function that reverts), the transaction fails and the logic reverts entirely: | -                                                      | Be more attentive to DoS attack                       |
|          | H-02. RevealMove before Another Player CommitMove Makes Hacker Win All the Multi-Turns Games | A critical vulnerability exists in the Rock Paper Scissors game contract where a malicious player can manipulate the game flow to prevent the other player from committing their move. By revealing their move and immediately committing and revealing the next turn's move, the attacker can force the game into a state where the victim cannot commit their move, allowing the attacker to win through timeout. | -                                                      | See H-02                                              |
|          | H-04. [M-2] Invalid TimeoutReveal When Only One Commit Exists | The timeoutReveal() function is intended to allow a game to be canceled when a player fails to reveal their move during the reveal phase. However, the contract allows calling timeoutReveal() even when only one player has committed, which violates the intended flow of the commit-reveal mechanism. |                                                        | See H-02                                              |
|          | H-05. RevealMove before Another Player CommitMove Makes Hacker Win All the Multi-Turns Games | A critical vulnerability exists in the Rock Paper Scissors game contract where a malicious player can manipulate the game flow to prevent the other player from committing their move. By revealing their move and immediately committing and revealing the next turn's move, the attacker can force the game into a state where the victim cannot commit their move, allowing the attacker to win through timeout. |                                                        | See H-02                                              |
| Medium   |                                                              |                                                              |                                                        |                                                       |
|          | M-01. Funds received thru receive() are locked               | The Rock Paper Scissors contract includes a `receive()` function that allows it to accept ETH directly, but provides no mechanism to withdraw this ETH. This creates a permanent ETH lock situation where funds sent directly to the contract become irretrievable. |                                                        | Create a summary about managing ETH inside a contract |
|          | M-02. If a player has won the majority of turns, the losing player can prevent the winning player from receiving rewards | Game does not finish even after a player has won the majority of turns. Since the opponent has essentially lost, the opponent has no incentive to continue playing. The opponent can refuse to play (commit) the remaining turns. This causes the game to be unable to reach `Finished` state, hence preventing the distribution of rewards to the winning player. In this game state, there are several resolution cases, all of which harms the winning player (detailed below) and results in the winning player not able to receive their rightful rewards, with 1 case even benefitting the losing player. This severely disrupts the fairness of the game. |                                                        | See H-02                                              |
|          | M-03. Lack of Player Address Binding in Move Commitments Allows Replay and Cheating in RockPaperScissors Contract | The `RockPaperScissors` smart contract fails to bind player addresses to their committed moves, allowing malicious actors to reuse or intercept another player's commitment. This vulnerability undermines the fairness of the game and opens the door for replay attacks or unauthorized move revelations. | I found salt weak but couldn't make it a vulnerability | Dig more                                              |
| Low      |                                                              |                                                              |                                                        |                                                       |
|          | L-02. [H-01] ETH Rounding Error in RockPaperScissors::_handleTie() | The `_handleTie() function` contains an integer division rounding error that causes permanent loss of ETH during tie resolution. This occurs when refunding players after deducting protocol fees from the total pot. | Found the vulnerability but failed to do a valid POC   | Dig more + submit vulnerability even without PoC      |
|          | L-03. we can cancel the game even before the revealDeadline  | playerA creates the game and sent the gameId to playerB to participate. As there is flaw in this `RockPaperScissors::timeoutReveal` playerB can be able to cancel the game even before the deadline time and playerA who created the game itself cant participate in the game |                                                        | See H-02                                              |



### H-03. [H-1] Denial of Service via ETH Transfer Revert

#### Description:

The contract `RockPaperScissors.sol` attempts to transfer ETH to the winner of a game using a low-level call. If the _winner is a contract that reverts on receiving ETH (e.g., using a receive() function that reverts), the transaction fails and the logic reverts entirely:

```solidity
(bool success,) = _winner.call{value: prize}("");
require(success, "Transfer failed");

```

This allows a malicious player to win a game and then block its resolution entirely by refusing the payout, causing the game to be stuck in a pending state indefinitely. This constitutes a Denial of Service (DoS) vector

**So**

If the _winner is an attacking contract, its receive() can do this:

```solidity
receive() external payable {

​    revert("I don't want your ETH");

}
```

This results in:

- call{value:} fails
- success == false
- require(success, ...) rolls back all execution
- The game is not marked as over
- Funds are stuck
- No one can advance

#### Impact:

- The game cannot be marked as finished.
- No prize can be withdrawn.
- Funds remain locked in the contract.
- The DoS is fully reproducible and prevents normal game flow.
- Admin has no override mechanism.
- Critical game logic is tightly coupled with external code execution

#### Proof of Concept:

- A test contract called RPS_DoS.t.sol has been created for the proof of concept.
- To run the test, simply execute:

```bash
forge test --match-path test/RPS_DoS.t.sol -vvv
```

#### Recommended mitigation

```solidity
mapping(address => uint256) public pendingWithdrawals;

// Instead of sending ETH directly:
pendingWithdrawals[_winner] += prize;

function withdraw() external {
    uint256 amount = pendingWithdrawals[msg.sender];
    require(amount > 0, "Nothing to withdraw");
    pendingWithdrawals[msg.sender] = 0;
    (bool success,) = msg.sender.call{value: amount}("");
    require(success, "Withdraw failed");
}

```



----

### M-01. Funds received through receive() are locked

#### Summary

The Rock Paper Scissors contract includes a `receive()` function that allows it to accept ETH directly, but provides no mechanism to withdraw this ETH. This creates a permanent ETH lock situation where funds sent directly to the contract become irretrievable.

#### Vulnerability Details

The contract includes a `receive()` function that accepts ETH without any restrictions:

```
/**
 * @dev Fallback function to accept ETH
 */
receive() external payable {
    // Allow contract to receive ETH
}
```

However, the only ETH withdrawal mechanism in the contract is the `withdrawFees()` function, which only allows the admin to withdraw from the `accumulatedFees` variable:

```
function withdrawFees(uint256 _amount) external {
    require(msg.sender == adminAddress, "Only admin can withdraw fees");

    uint256 amountToWithdraw = _amount == 0 ? accumulatedFees : _amount;
    require(amountToWithdraw <= accumulatedFees, "Insufficient fee balance");

    accumulatedFees -= amountToWithdraw;

    (bool success,) = adminAddress.call{value: amountToWithdraw}("");
    require(success, "Fee withdrawal failed");

    emit FeeWithdrawn(adminAddress, amountToWithdraw);
}
```

The problem is that ETH sent through the `receive()` function:

1. Is added to the contract's general balance
2. Is not tracked in the `accumulatedFees` variable
3. Cannot be withdrawn through the `withdrawFees()` function
4. Has no other withdrawal mechanism

#### Impact

This vulnerability has medium impact because:

1. Any ETH sent directly to the contract (not through game functions) is permanently locked
2. Users or admins who accidentally send ETH to the contract address will lose those funds
3. There is no recovery mechanism for these locked funds

This issue is compounded because having a `receive()` function explicitly signals that the contract is designed to accept ETH, yet that ETH becomes trapped.

#### Recommendations

There are two possible approaches to fix this vulnerability:

**Option 1: Remove the receive function**

```
// Remove this function entirely
// receive() external payable {
//     // Allow contract to receive ETH
// }
```

This prevents ETH from being sent directly to the contract, making the contract behavior clearer.

**Option 2: Add a withdrawal mechanism for all contract balance**

Either approach would prevent ETH from being permanently locked in the contract.

## Conclusion

The contest results show which parts of the game my review covered and which it left out.

- **Payment paths.** A game created with a token bet can be joined through `joinGameWithEth` without staking a token, because `game.bet` is zero for a token game and the check `msg.value == game.bet` passes with no ETH sent. This was my High submission, which the judge titled "Game Staking Inconsistency".
- **Token accounting.** Each token game moves two Winning Tokens into the contract with `transferFrom`, then mints new tokens to the winner (or back to the players on cancellation) instead of transferring the staked ones, so two tokens stay locked per game. This submission matched L-01, "WinningToken Accumulation in the RockPaperScissors Due to Incorrect transferFrom Usage".
- **Access control.** The custom admin system, written instead of OpenZeppelin's `Ownable`, was rejected for non-acceptable severity: it brings no direct vulnerability, and the argument rested on audit cost, ERC-173 events and the owner and admin roles of the specification.
- **Missed findings.** The findings I missed fall into three groups. The first is ETH transfers: in H-03 a winner contract whose `receive()` reverts blocks the payout, and in M-01 ETH sent to `receive()` can never be withdrawn. The second is the commit-reveal flow and its timeouts (H-04, H-05, M-02, M-03, L-03). The third is rounding, with the tie refund of L-02.
- **Lessons.** For the next contest: pay more attention to denial of service through external calls, write down how ETH enters and leaves a contract, dig further into a weak point such as the salt until it becomes a finding, and submit a vulnerability even without a working proof of concept.

The diagram summarises these results, from the contest to the three groups of missed findings and the lessons drawn from them.

```mermaid
flowchart TD
    A["First Flight 38: Rock Paper Scissors"] --> B["My submissions"]
    A --> C["Invalid submission"]
    A --> D["Missed findings"]
    B --> B1["High: token game joined with ETH, game.bet is zero"]
    B --> B2["Low: two staked tokens locked, prizes are minted"]
    C --> C1["Custom admin instead of Ownable: non-acceptable severity"]
    D --> D1["ETH transfers: H-03 reverting receive, M-01 locked ETH"]
    D --> D2["Commit-reveal and timeouts: H-04, H-05, M-02, M-03, L-03"]
    D --> D3["Rounding: L-02 tie refund"]
    D1 --> L["Lessons: DoS on external calls, ETH in and out, dig into the salt, submit without a PoC"]
    D2 --> L
    D3 --> L
```

![Mindmap of First Fight 38 covering the project, my two submissions, the invalid admin submission, the missed H-03 and M-01 findings and the lessons]({{site.url_complet}}/assets/article/blockchain/audit/2025-05-07-cyfrin-first-fight-38-rock-paper-scissor-mindmap.png)

## Annex

### Key Terms

The table defines the terms the findings and their proofs of concept rely on.

| Term | Definition |
|------|------------|
| **Commit-reveal** | A two-phase scheme in which a player first submits a hash of their move and a salt, then reveals both so the contract can verify them against the hash. |
| **Salt** | A secret random value hashed together with the move so that an opponent cannot recover the move by hashing the three possible choices. |
| **Front-running** | Reading a pending transaction and acting on its content before it is executed; the commit phase exists to stop a player from seeing the opponent's move first. |
| **Winning Token** | The game's ERC-20 token, used as the bet in token games and minted to winners as a reward. |
| **`transferFrom`** | The ERC-20 function that lets an approved spender move tokens from a holder's balance, used here to move each player's Winning Token into the game contract. |
| **Mint** | Creating new tokens and adding them to the total supply; the game mints prizes instead of transferring the tokens it holds, which leaves those tokens locked. |
| **Low-level call** | `address.call{value: x}("")`, which sends ETH and returns a success flag; the game reverts when that flag is false. |
| **`receive()`** | The function a contract runs when it receives ETH with empty calldata; a reverting `receive()` lets a winner block the payout. |
| **Denial of service (DoS)** | A state in which a contract function can no longer complete, leaving the game stuck and its funds locked. |
| **Pull payment** | A pattern in which the contract records what each address is owed and lets the recipient withdraw it, so one failing recipient cannot block settlement. |
| **Timeout** | The deadline after which a game can be cancelled or settled when a player stops committing or revealing. |
| **Rounding error** | The amount lost when Solidity's integer division truncates a result, as in the tie refund of L-02. |
| **`Ownable`** | OpenZeppelin's single-owner access-control contract, which implements the ERC-173 ownership interface. |
| **Foundry** | The Solidity testing framework used for the proofs of concept, with cheatcodes such as `vm.startPrank` to impersonate an address. |

## Frequently Asked Questions

**Q: Why can a player join a token game by calling `joinGameWithEth`?**

A game created with `createGameWithToken` stores a bet of zero, since the stake is a Winning Token and not ETH. `joinGameWithEth` only checks `msg.value == game.bet`, so a call that sends no ETH passes the check and the player joins without moving any token. If that player loses, the creator receives no token from them. The recommended fixes are a bet-type enum, or a `require(game.bet != 0, ...)` in `joinGameWithEth`.

**Q: Where do the two Winning Tokens of a token game end up?**

Both players transfer one token into the game contract with `transferFrom`, in `createGameWithToken` and `joinGameWithToken`. At the end, `_finishTokens` mints two new tokens to the winner, and `_cancelGame` mints one new token back to each player, so the two staked tokens are never moved again. They stay locked in the contract, the total supply grows with every game, and the game contract needs the minter role on the token.

**Q: How can a winner block the settlement of a game, and what fixes it?**

The contract pays the winner with `_winner.call{value: prize}("")` followed by `require(success, ...)`. A winner that is a contract whose `receive()` always reverts makes the call fail, the `require` rolls back the whole settlement, and the game is never marked as finished, with its funds stuck (H-03). The proposed mitigation is a pull payment: record the prize in `pendingWithdrawals` and let the winner call `withdraw()` separately, so a refusing recipient only blocks its own withdrawal.

**Q: Why is ETH sent directly to the contract lost?**

The contract has an empty `receive()` that accepts any ETH, but its only withdrawal path is `withdrawFees()`, which can move at most `accumulatedFees`. ETH that arrives through `receive()` is added to the balance without being counted in `accumulatedFees`, so no function can ever send it out (M-01). Removing `receive()` stops such ETH from arriving; a withdrawal of the whole balance would let it be sent out.

**Q: Why was the custom admin system judged invalid when it departs from the specification?**

The judge gave it a non-acceptable severity, because the custom ownership code has no direct vulnerability. The submission's arguments are code-quality points:

- OpenZeppelin's library is already audited, which reduces the audit scope;
- it implements ERC-173, whose `OwnershipTransferred` event the custom `setAdmin` does not emit.

The departure from the specification, which names a contract owner and an admin while only the admin is set at deployment, was the reason the severity had been raised from Low to Medium, and it did not change the verdict.

**Q: The game uses commit-reveal so that no player sees the other's move first. Which missed findings break that protection, and how?**

Three of them attack the flow rather than the hash:

- **H-05** lets a player reveal a turn before the opponent has committed, then commit and reveal the next turn at once, so the victim can no longer commit and loses by timeout.
- **H-04** and **L-03** let `timeoutReveal()` cancel a game when only one player has committed, or before the reveal deadline.
- **M-03** comes from commitments that do not include the player's address, so one player's commitment can be reused by another.

In each case the commitment itself stays sound; the contract fails to enforce the order of the phases or to bind a commitment to its author.

## Gaps

The points below are left open by the article and its sources, and are worth checking before relying on it.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| The final judgement of my High submission is not stated, only the judge's title "Game Staking Inconsistency". | A reader cannot tell whether it was accepted as High, downgraded, or merged into another finding such as H-02 "Players can join games for free". | The results page of [CodeHawks First Flight 38](https://codehawks.cyfrin.io/c/2025-04-rock-paper-scissors), my submission and its duplicate group. |
| The "Summary tab" numbers do not match the article's own "All submissions" list, taken from the contest page: it calls the ETH-transfer DoS "H-01" (H-03 in the list, "[H-1]" being the submitter's own tag), and its "H-02" row repeats the title and summary of H-05, which has its own row. The list's H-01 (PlayerB address overwritten) and H-02 (players join for free) appear in no row; the section H-03 below uses the list's number. | The table and the list point to different findings for the same identifier, and the reader cannot tell whether the duplicated row stands for a missing finding. | The official numbering on the contest page, then align the table's first column with it. |
| The analysed code is not pinned to a commit. | The quoted functions (`_finishTokens`, `_cancelGame`, `withdrawFees`) may differ from the repository's current state. | The commit of the [contest repository](https://github.com/CodeHawks-Contests/2025-04-rock-paper-scissors) at the end of the contest. |
| The H-03 proof of concept is referenced by its file name, `RPS_DoS.t.sol`, but its code is not shown. | The DoS cannot be reproduced from the article alone. | The [H-03 selected submission](https://codehawks.cyfrin.io/c/2025-04-rock-paper-scissors/s/cm9lyebbx0003in046t2i9zo8). |
| M-01's "Option 2" (a withdrawal of the whole contract balance) has no code, and it would have to keep players' stakes apart from stray ETH. | A naive withdrawal of the whole balance would also take ETH held for games in progress. | The [M-01 selected submission](https://codehawks.cyfrin.io/c/2025-04-rock-paper-scissors/s/cm9v7z09f000hk004kjgzcrta) and the contract's ETH accounting. |
| The size of the L-02 tie-refund rounding loss is not given. | Without the formula and an example, the impact of the finding cannot be judged. | The [L-02 selected submission](https://codehawks.cyfrin.io/c/2025-04-rock-paper-scissors/s/cm9po7q4x0003le047xkedsh6) and `_handleTie()`. |
| The mechanisms of "What you need to know first" (push versus pull payments, integer division, `Ownable` and ERC-173, Foundry cheatcodes) are recalled from general knowledge, not from a cited source. | They frame the findings and should match the current documentation. | [ERC-173](https://eips.ethereum.org/EIPS/eip-173), the [OpenZeppelin `Ownable` API](https://docs.openzeppelin.com/contracts/5.x/api/access#Ownable) and the Solidity and Foundry documentation. |

## References

### Contest and code

- [CodeHawks First Flight 38, Rock Paper Scissors](https://codehawks.cyfrin.io/c/2025-04-rock-paper-scissors): contest page, with the selected submission of each finding linked in "All submissions"
- [CodeHawks-Contests/2025-04-rock-paper-scissors](https://github.com/CodeHawks-Contests/2025-04-rock-paper-scissors): contest repository on GitHub

### Standards and libraries

- [OpenZeppelin Contracts 5.x, Access, `Ownable`](https://docs.openzeppelin.com/contracts/5.x/api/access#Ownable)
- [ERC-173: Contract Ownership Standard](https://eips.ethereum.org/EIPS/eip-173)

### Related articles

- [The 2,300 Gas Stipend in Ethereum - Origin, Breakages and Alternatives]({{site.url_complet}}/2026/10/23/ethereum-2300-gas-stipend/)
- [Flexible Access Control in smart contracts (CMTAT)]({{site.url_complet}}/2026/01/27/cmtat-access-control/)
- [Code4Arena Contest - Dyad Stablecoin Liquidation]({{site.url_complet}}/2024/05/02/dyad-stablecoin-code4Arena/)
