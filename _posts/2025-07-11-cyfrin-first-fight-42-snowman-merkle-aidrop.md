---
layout: post
title: "Cyfrin First Fight 42 - Snowman Merkle Airdrop"
date: 2025-07-11
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: solidity blockchain
tags: ctf cyfrin first-fight
series: cyfrin-first-fight
description: "Findings from Cyfrin First Fight 42, Snowman Merkle Airdrop: an open NFT mint, an EIP-712 type hash typo, a live-balance Merkle leaf and a replayable claim."
image: /assets/article/blockchain/audit/2025-07-11-cyfrin-first-fight-42-snowman-merkle-aidrop-mindmap.png
isMath: false
isMermaid: true
---

The protocol integrates three smart contracts—**Snow.sol**, **Snowman.sol**, and **SnowmanAirdrop.sol**—to bridge ERC20 and ERC721 assets. 

- **Snow.sol** is an ERC20 token that can be earned or purchased and staked to claim **Snowman** NFTs.
-  **Snowman.sol** is a fully on-chain ERC721 contract storing metadata via Base64 encoding. 
- The **SnowmanAirdrop** contract uses Merkle trees and signatures for efficient NFT distribution, enabling direct or delegated claims. Together, these contracts enable seamless staking and airdrop mechanics across tokens and NFTs.

This article describes the [First Fight 42](https://codehawks.cyfrin.io/c/2025-06-snowman-merkle-airdrop) from Cyfrin.

The code is available on [GitHub](https://github.com/CodeHawks-Contests/2025-06-snowman-merkle-airdrop).

[TOC]

## What you need to know first

The findings below rely on a few Solidity mechanisms and vulnerability classes that the article uses without developing them:

- **Access control and modifiers.** A function marked `external` can be called by any address unless a check restricts the caller, usually a modifier that compares `msg.sender` with an authorized address and reverts otherwise. The first finding is a mint function with no such check; [Solidity Modifier Patterns]({{site.url_complet}}/2026/02/18/solidity-modifier-patterns-gas-bytecode-security/) covers how modifiers are written.
- **EIP-712 typed signatures.** [EIP-712](https://eips.ethereum.org/EIPS/eip-712) defines how to hash structured data before signing it: a type hash, the `keccak256` of a type string such as `SnowmanClaim(address receiver,uint256 amount)`, is combined with the struct's values and a domain separator into the digest that the user signs. Any change to the type string or to a signed value produces a different digest, which is why the typo finding and the live-balance finding break signature verification.
- **ECDSA signatures and delegated calls.** An Ethereum signature is the triple `v`, `r`, `s`, from which the contract recovers the signer's address and compares it with the expected one. This lets a third party submit a claim on behalf of the receiver, as `satoshi` does in the tests.
- **Merkle proofs for airdrops.** The project commits to the list of eligible `(address, amount)` pairs with a single Merkle root stored in the contract, and each claimant supplies the sibling hashes (the proof) that link their leaf to that root. The leaf must be rebuilt on-chain from exactly the values used when the tree was built, otherwise the proof fails.
- **ERC-20 allowances and `safeTransferFrom`.** A contract can move a user's tokens only up to the allowance the user granted with `approve`, and OpenZeppelin's `SafeERC20` wrappers revert when the transfer fails. The `buySnow` WETH fallback and the claim's token transfer both rely on a prior approval.
- **Foundry cheatcodes.** The proofs of concept are Foundry tests: `vm.prank` makes the next call come from a chosen address, `vm.sign` signs a digest with a test private key and `vm.deal` sets an address's ETH balance.

## Description

- `Snow.sol`:

  The `Snow` contract is an `ERC20` token that automatically makes one eligible to claim a `Snowman NFT`.

  The `Snow` token is staked in the `SnowmanAirdrop` contract, and the staker receives `Snowman` NFTs in the value of how many `Snow` tokens they own.

  The `Snow` token can either be earned for free once a week, or bought at anytime, up until during the `::FARMING_DURATION` is over.

  The `Snow` token can be bought with either `WETH` or native `ETH`.

- `Snowman.sol`:

  The `Snowman` contract is an `ERC721` contract that utilizes `Base64` encoding to achieve total on-chain storage.

  Stakers of the Snow token receive this NFT.

- `SnowmanAirdrop.sol`:

  The `SnowmanAirdrop` contract utilizes `Merkle` trees implementation for a more efficient airdrop system.

  Recipients can either claim a `Snowman` NFT themselves, or have someone claim on their behalf using the recipient's `v`, `r`, `s` signatures.

  Recipients stake

## Valid submissions

### H1-Anyone can mint Snowman NFT (Lack of access control) / Unrestricted NFT mint function

#### Root + Impact

#### Description

In normal behavior, the `mintSnowman` function is intended to be called by a trusted contract (such as an airdrop distributor) to mint Snowman NFTs to eligible users based on off-chain logic or Merkle proofs. In this project, this contract is S**nowmanAidrop**

However, the function is marked `external` and lacks any form of access control. This allows **any arbitrary external address** to call `mintSnowman`, minting an unlimited number of NFTs to themselves or others without restriction.

```solidity
function mintSnowman(address receiver, uint256 amount) external {
        for (uint256 i = 0; i < amount; i++) {
            _safeMint(receiver, s_TokenCounter);

            emit SnowmanMinted(receiver, s_TokenCounter);

            s_TokenCounter++;
        }
    }
```



#### Risk

**Likelihood**:

- This will occur any time an attacker directly interacts with the contract and invokes `mintSnowman`, since there is no modifier or check preventing public access.
- It does not require any special privileges or prior conditions; a standard external call from a web3 wallet or script is sufficient.

**Impact**:

- Unlimited and unauthorized minting of NFTs, leading to total dilution of supply and value.
- Project credibility may suffer significantly if an attacker exploits this to flood the market

#### Proof of Concept

Add the following test in the test contract TestSnowman

```solidity
function testMintSnowmanAccessControl() public {

        // Alice mint tokens to herself

        vm.prank(alice);

       nft.mintSnowman(alice, 1);

       assert(nft.ownerOf(0) == alice);

   }
```



#### Recommended Mitigation

Restrict access to only an authorized minter, such as the airdrop contract:

```diff
\+ SnowmanAirdrop private immutable i_airdrop;

\+ error Unauthorized();



\+ modifier onlyAirdrop() {

\+     if (msg.sender != address(i_airdrop)) revert Unauthorized();

\+     _;

\+ }



function mintSnowman(address receiver, uint256 amount)

\-     external {

\+     external onlyAirdrop {



    for (uint256 i = 0; i < amount; i++) {

        _safeMint(receiver, s_TokenCounter);

       emit SnowmanMinted(receiver, s_TokenCounter);

        s_TokenCounter++;

    }

}
```

This ensures that only the intended contract (here the airdrop distributor) can mint NFTs, preventing unauthorized access.



### L-02. EIP-712 Typehash has a typo error (High)

Note: severity was considered high by the judges

Other name: Inconsistent MESSAGE_TYPEHASH with standard EIP-712 declaration

#### Root + Impact

#### Description

The `claimSnowman` function relies on an EIP-712 signature to verify that the receiver is authorized to claim their Snowman NFTs. The signature hash is constructed using a `MESSAGE_TYPEHASH` constant intended to represent the typed data struct `SnowmanClaim(address receiver,uint256 amount)`.



However, the declared `MESSAGE_TYPEHASH` uses a malformed type string with a typo (`addres` instead of `address`), causing the resulting signature hash to be invalid if not taking into account and **ensuring that such signed message will ever verify correctly**.

The string also has a space after the comma. EIP-712 `encodeType` joins the members with a bare `,` (for example `Mail(address from,address to,string contents)`), so a wallet that builds the type hash from the struct definition gets a different hash; the mitigation below removes both differences.

```solidity
// Root cause in the codebase with @> marks to highlight the relevant section

bytes32 private constant MESSAGE_TYPEHASH = keccak256("SnowmanClaim(addres receiver, uint256 amount)");
```



#### Risk

**Likelihood**:


Weak because it is more likely that the receiver will use information from the contracts, e.g. by calling the getMessageHash function

**Impact**:

Invalid signature if the receiver does not take into account the typo in his signature

#### Proof of Concept

No PoC

#### Recommended Mitigation

```solidity
\- bytes32 private constant MESSAGE_TYPEHASH = keccak256("SnowmanClaim(addres receiver, uint256 amount)");

\+ bytes32 private constant MESSAGE_TYPEHASH = keccak256("SnowmanClaim(address receiver,uint256 amount)");


```

### H03-claimSnowman uses live balance, risk of invalid proof (Medium)

Note: severity was considered Medium by the judges.

Other name: Invalid merkle-proof as a result of snow balance change before claim action

#### Root + Impact

#### Description

- The airdrop contract allows eligible users to claim Snowman NFTs by proving their entitlement via an EIP-712 signature and a Merkle proof based on their `Snow` token balance.

- However, the Merkle leaf is constructed dynamically using the user's **current** `Snow` token balance (via `balanceOf`) instead of a fixed amount determined at the time of snapshot, as well as the signature through `getMessageHash` .

  
  If the balance of the user changes, This results in invalid signature and **proof mismatches** and failed claims.

```solidity
function claimSnowman(address receiver, bytes32[] calldata merkleProof, uint8 v, bytes32 r, bytes32 s)
        external
        nonReentrant
    {
        if (receiver == address(0)) {
            revert SA__ZeroAddress();
        }
      // @audit
        if (i_snow.balanceOf(receiver) == 0) {
            revert SA__ZeroAmount();
        }

        if (!_isValidSignature(receiver, getMessageHash(receiver), v, r, s)) {
            revert SA__InvalidSignature();
        }
      // @audit
        uint256 amount = i_snow.balanceOf(receiver);

        bytes32 leaf = keccak256(bytes.concat(keccak256(abi.encode(receiver, amount))));

        if (!MerkleProof.verify(merkleProof, i_merkleRoot, leaf)) {
            revert SA__InvalidProof();
        }

        i_snow.safeTransferFrom(receiver, address(this), amount); // send tokens to contract... akin to burning

        s_hasClaimedSnowman[receiver] = true;

        emit SnowmanClaimedSuccessfully(receiver, amount);

        i_snowman.mintSnowman(receiver, amount);
    }

function getMessageHash(address receiver) public view returns (bytes32) {
        if (i_snow.balanceOf(receiver) == 0) {
            revert SA__ZeroAmount();
        }
       @audit here
        uint256 amount = i_snow.balanceOf(receiver);

        return _hashTypedDataV4(
            keccak256(abi.encode(MESSAGE_TYPEHASH, SnowmanClaim({receiver: receiver, amount: amount})))
        );
    }
```



#### Risk

**Impact**:

**Likelihood**:

A Merkle tree snapshot is generated using a fixed balance at a specific time, and a user changes their balance **after snapshot** but before claiming.

A signature is made by a specific receiver before a change with its Snow balance.

**Impact**:

- Users are **unable to claim **their Snowman NFTs if their balance changes even if they were eligible at snapshot time.
- Airdrop becomes **inaccessible** to a significant portion of users who moved tokens, breaking the trust and usability of the system.
- An attacker may attempt to transfer small portions of tokens to invalidate the evidence and make it more difficult, or even impossible, to claim the airdrop.

#### Proof of Concept

Add the following test in TestSnowmanAirdrop

Here, Bob, our malicious attacker, transfers token to Alice to make the signature verification and merkle proof invalid

Contract will revert with `SA__InvalidSignature()`

The reason is because the signature is checked with `getMessageHash`which uses the live balance

```solidity
 function testClaimSnowmanFailedProof() public {

        // Alice claim test

        assert(nft.balanceOf(alice) == 0);

        vm.prank(alice);

        snow.approve(address(airdrop), 1);



        // Get alice's digest

        bytes32 alDigest = airdrop.getMessageHash(alice);



        // alice signs a message

        (uint8 alV, bytes32 alR, bytes32 alS) = vm.sign(alKey, alDigest);



        // malicious bob transfers tokens to Alice
        vm.prank(bob);

        snow.transfer(alice, 1);



        // satoshi calls claims on behalf of alice using her signed message

        // Revert because wrong proof

        vm.prank(satoshi);

        airdrop.claimSnowman(alice, AL_PROOF, alV, alR, alS);

    }
```



#### Recommended Mitigation

Verify `amount` via Merkle proof instead of computing it from `balanceOf`.

Change the function getMessageHash too to take the amount in parameter instead of using the live balance

Require also to fix **M01- s_hasClaimedSnowman is not checked in claimSnowman**

```solidity
\-  if (i_snow.balanceOf(receiver) == 0) {

\-        revert SA__ZeroAmount();

\- }

\- uint256 amount = i_snow.balanceOf(receiver);

\+ error AlreadyClaimed();

\+ function claimSnowman(address receiver, uint256 amount, ...) external {

\+  require(!s_hasClaimedSnowman[receiver], AlreadyClaimed());

\+   bytes32 leaf = keccak256(abi.encodePacked(receiver, amount));

​    ...

}

\- function getMessageHash(address receiver)

\+ function getMessageHash(address receiver, uint256 amount)
```

### M01- s_hasClaimedSnowman is not checked in claimSnowman (low)

Note: severity was considered Low by the judges

#### Root + Impact

#### Description

The principle of an airdrop is to authorize the claim for a same user only once
The function `claimSnowman`allows multiple claims as long as the user has tokens.

While, this feature can certainly be desired by the project author, at the end of the function however, a mapping is updated to indicate that the receiver has claimed. So we can assume that the function should only be called once.

```solidity
// Root cause in the codebase with @> marks to highlight the relevant section

​    function claimSnowman(address receiver, bytes32[] calldata merkleProof, uint8 v, bytes32 r, bytes32 s)

​        external

​        nonReentrant

​    {

​        if (receiver == address(0)) {

​            revert SA__ZeroAddress();

​        }

​        if (i_snow.balanceOf(receiver) == 0) {

​            revert SA__ZeroAmount();

​        }



​        if (!_isValidSignature(receiver, getMessageHash(receiver), v, r, s)) {

​            revert SA__InvalidSignature();

​        }



​        uint256 amount = i_snow.balanceOf(receiver);



​        bytes32 leaf = keccak256(bytes.concat(keccak256(abi.encode(receiver, amount))));



​        if (!MerkleProof.verify(merkleProof, i_merkleRoot, leaf)) {

​            revert SA__InvalidProof();

​        }



​        i_snow.safeTransferFrom(receiver, address(this), amount); // send tokens to contract... akin to burning



​       // @audit here

​      s_hasClaimedSnowman[receiver] = true;



​        emit SnowmanClaimedSuccessfully(receiver, amount);



​        i_snowman.mintSnowman(receiver, amount);

​    }
```



#### Risk

**Likelihood**:

- A receiver or someone with the signature calls the function twice or more

**Impact**:

- Behavior not anticipated by the project authors
  - If the receiver has received some new Snow tokens since the first claim, he can claim twice
  - Otherwise, the function will revert (SA__ZeroAmount())

#### Proof of Concept

Here Alice claims again after receiving tokens from another token holder, Bob

```solidity
  function testClaimSnowmanTwice() public {

​        // Alice claim test

​        assert(nft.balanceOf(alice) == 0);

​        vm.prank(alice);

​        snow.approve(address(airdrop), 2);



​        // Get alice's digest

​        bytes32 alDigest = airdrop.getMessageHash(alice);



​        // alice signs a message

​        (uint8 alV, bytes32 alR, bytes32 alS) = vm.sign(alKey, alDigest);



​        // satoshi calls claims on behalf of alice using her signed message

​        vm.prank(satoshi);

​        airdrop.claimSnowman(alice, AL_PROOF, alV, alR, alS);



​        assert(nft.balanceOf(alice) == 1);

​        assert(nft.ownerOf(0) == alice);



​        // Transfer of Snow tokens Bob -> Alice

​        vm.prank(bob);

​        snow.transfer(alice, 1);



​        // Alice claims Again

​        airdrop.claimSnowman(alice, AL_PROOF, alV, alR, alS);

​        assert(nft.balanceOf(alice) == 2);

​        assert(nft.ownerOf(1) == alice);

​    }
```



#### Recommended Mitigation

```solidity
\- remove this code

\+ add this code



In the contract:

\+ error AlreadyClaimed();


In the function claimSnowman, at the beginning

\+  require(!s_hasClaimedSnowman[receiver], AlreadyClaimed());
```

## Invalid submissions

### H02-Risk of overpaying fees for the users with buySnow

Reason:Non-acceptable severity

#### Root + Impact

#### Description

The `buySnow` function allows users to purchase `Snow` tokens by either sending ETH directly or paying with WETH. The function attempts to determine the payment method based on whether the `msg.value` exactly matches the required ETH fee (`s_buyFee * amount`). If not, it falls back to attempting a WETH `safeTransferFrom`.

As the result, the function`buySnow` function can **take more fees than intended** due to imprecise ETH value matching and silent fallback to WETH.

The specific issue is that this logic is **ambiguous and unsafe**. Users who mistakenly overpay or underpay by even 1 wei will silently trigger a WETH transfer, which may fail if WETH has not been approved. This causes **unexpected reverts**, poor UX, and the most severe this introduces **financial risk for users** and undermines trust in the token mechanics.

Additionally, there's no way for the user to explicitly choose the payment method, leading to unpredictable behavior.

  

```solidity
    function buySnow(uint256 amount) external payable canFarmSnow {
        if (msg.value == (s_buyFee * amount)) {
            _mint(msg.sender, amount);
        } else {
            i_weth.safeTransferFrom(msg.sender, address(this), (s_buyFee * amount));
            _mint(msg.sender, amount);
        }
​
        s_earnTimer = block.timestamp;
​
        emit SnowBought(msg.sender, amount);
    }
```



#### Risk

**Likelihood**:

- This occurs whenever a user provides an incorrect ETH value (overpaying or underpaying by any amount), which is common due to frontend inconsistencies or slippage buffers.
- This also occurs when a user unknowingly relies on WETH payment without approving the correct allowance beforehand.

**Impact**:

- Users experience failed transactions and wasted gas due to unintuitive fallback behavior.
- **financial risk for users** and undermines trust in the token mechanics.

#### Proof of Concept

Add the following test in TestSnow

Here the contract will take WETH as fees + the value of msg.value (here 1 wei). As a result, it will collects more fees as intended

```solidity
   function testCanBuySnowWithWEthAndContractTakeAlsoMsgValue() public {

​        assert(jerry.balance ==  0);

​        vm.deal(jerry, 1 wei);

​        // In the past, the sender has approved the Snow contract

​        vm.startPrank(jerry);

​        weth.approve(address(snow), FEE);



​        // Now he want to pay with ETH but the amount is too low

​        // As a result the contract takes the weth amount and msg.value

​        snow.buySnow{value: 1 wei}(1);

​        vm.stopPrank();



​        assert(weth.balanceOf(address(snow)) == FEE);

​        assert(snow.balanceOf(jerry) == 1);

​        assert(address(snow).balance == 1 wei);

​        assert(jerry.balance ==  0);

​    }
```



#### Recommended Mitigation

Separate the two different methods of payment in two functions.

Ensures clear and intentional user behavior, removes ambiguity, and prevents unintentional failures or misuse.

```solidity
\- function buySnow(uint256 amount) external payable canFarmSnow {

\-     if (msg.value == (s_buyFee * amount)) {

\-         _mint(msg.sender, amount);

\-     } else {

\-         i_weth.safeTransferFrom(msg.sender, address(this), (s_buyFee * amount));

\-         _mint(msg.sender, amount);

\-     }

\-     s_earnTimer = block.timestamp;

\-     emit SnowBought(msg.sender, amount);

\- }

+error InvalidETHAmount();

\+ function buySnowWithETH(uint256 amount) external payable canFarmSnow {

\+     uint256 cost = s_buyFee * amount;

\+     if (msg.value != cost) revert InvalidETHAmount();

\+     _mint(msg.sender, amount);

\+     emit SnowBought(msg.sender, amount);

\+ }



\+ function buySnowWithWETH(uint256 amount) external canFarmSnow {

\+     uint256 cost = s_buyFee * amount;

\+     i_weth.safeTransferFrom(msg.sender, address(this), cost);

\+     _mint(msg.sender, amount);

\+     emit SnowBought(msg.sender, amount);

\+ }
```



## Missing  submissions

### L-02. Global Timer Reset in Snow::buySnow Denies Free Claims for All Users

Only one low has been missed: L-02. Global Timer Reset in Snow::buySnow Denies Free Claims for All Users
Reason: I see the vulnerability but have forgotten to submit it

The `Snow::buySnow` function contains a critical flaw where it resets a global timer `(s_earnTimer)` to the current block timestamp on every invocation. This timer controls eligibility for free token claims via `Snow::earnSnow()`, which requires 1 week to pass since the last timer reset. As a result:

Any token purchase `(via buySnow)` blocks all free claims for all users for 7 days

Malicious actors can permanently suppress free claims with micro-transactions

Contradicts protocol documentation promising **"free weekly claims per user"**

#### Impact:

- **Complete Denial-of-Service:** Free claim mechanism becomes unusable
- **Broken Protocol Incentives:** Undermines core user acquisition strategy
- **Economic Damage:** Eliminates promised free distribution channel
- **Reputation Harm:** Users perceive protocol as dishonest

```
    function buySnow(uint256 amount) external payable canFarmSnow {
        if (msg.value == (s_buyFee * amount)) {
            _mint(msg.sender, amount);
        } else {
            i_weth.safeTransferFrom(msg.sender, address(this), (s_buyFee * amount));
            _mint(msg.sender, amount);
        }

  @>      s_earnTimer = block.timestamp;

        emit SnowBought(msg.sender, amount);
    }
```

#### Risk

**Likelihood**:

- Triggered by normal protocol usage (any purchase)
- Requires only one transaction every 7 days to maintain blockage
- Incentivized attack (low-cost disruption)

**Impact**:

• Permanent suppression of core protocol feature • Loss of user trust and adoption • Violates documented tokenomics

#### Proof of Concept

**Attack Scenario:** Permanent Free Claim Suppression

- Attacker calls **buySnow(1)** with minimum payment
- **s_earnTimer** sets to current timestamp (T0)
- All **earnSnow()** calls revert for **next 7 days**
- On day 6, attacker repeats **buySnow(1)**
- New timer reset (T1 = T0+6 days)
- Free claims blocked until **T1+7 days (total 13 days)**
- Repeat step **4 every 6 days → permanent blockage** **Test Case:**

```solidity
// Day 0: Deploy contract
snow = new Snow(...);  // s_earnTimer = 0

// UserA claims successfully
snow.earnSnow(); // Success (first claim always allowed)

// Day 1: UserB buys 1 token
snow.buySnow(1); // Resets global timer to day 1

// Day 2: UserA attempts claim
snow.earnSnow(); // Reverts! Requires day 1+7 = day 8

// Day 7: UserC buys 1 token (day 7 < day 1+7)
snow.buySnow(1); // Resets timer to day 7

// Day 8: UserA retries
snow.earnSnow(); // Still reverts! Now requires day 7+7 = day 14
```

#### Recommended Mitigation

**Step 1:** Remove Global Timer Reset from `buySnow`

```solidity
function buySnow(uint256 amount) external payable canFarmSnow {
     // ... existing payment logic ...
-     s_earnTimer = block.timestamp;
       emit SnowBought(msg.sender, amount);
}
```

**Step 2:** Implement Per-User Timer in `earnSnow`

```solidity
// Add new state variable
mapping(address => uint256) private s_lastClaimTime;

function earnSnow() external canFarmSnow {
    // Check per-user timer instead of global
    if (s_lastClaimTime[msg.sender] != 0 && 
        block.timestamp < s_lastClaimTime[msg.sender] + 1 weeks
    ) {
        revert S__Timer();
    }
    
    _mint(msg.sender, 1);
    s_lastClaimTime[msg.sender] = block.timestamp; // Update user-specific timer
    emit SnowEarned(msg.sender, 1); // Add missing event
}
```

**Step 3:** Initialize First Claim (Constructor)

```solidity
constructor(...) {
    // Initialize with current timestamp to prevent immediate claims
    s_lastClaimTime[address(0)] = block.timestamp;
}
```

## Conclusion

The Snowman Merkle Airdrop pairs an ERC-20 token, `Snow`, with an ERC-721 collection, `Snowman`, and hands out the NFTs through a Merkle-proof and EIP-712 claim. My submissions produced four valid findings, one rejected finding and one missed issue:

- **Unrestricted mint (H1).** `Snowman::mintSnowman` is `external` with no access control, so any address can mint an unlimited number of NFTs; an `onlyAirdrop` modifier restricts it to the airdrop contract.
- **Type hash typo (judged High).** `MESSAGE_TYPEHASH` hashes `SnowmanClaim(addres receiver, uint256 amount)`, with a misspelt type and a space after the comma, so a signature built from the struct definition by a wallet does not verify.
- **Live balance in the claim (judged Medium).** `claimSnowman` and `getMessageHash` rebuild the Merkle leaf and the signed digest from the receiver's current `balanceOf`. A transfer of one `Snow` token to the receiver between signing and claiming makes the claim revert with `SA__InvalidSignature`; the fix passes the amount as a parameter and lets the Merkle proof verify it.
- **Claim flag never read (judged Low).** `s_hasClaimedSnowman` is set at the end of `claimSnowman` but never checked, so a receiver who gets new `Snow` tokens can claim again; in the proof of concept the old proof and signature still pass because the new balance equals the amount in the tree.
- **Rejected: `buySnow` payment fallback.** A `msg.value` that does not match the fee falls back to a WETH transfer, and the contract keeps both the WETH and the ETH sent; the judges did not accept the severity.
- **Missed: global timer.** `buySnow` resets the global `s_earnTimer`, so one purchase every six days keeps `earnSnow` blocked for every user; a per-user timestamp removes the denial of service.

Three of the four valid findings sit in the claim path of `SnowmanAirdrop`, where the contract checks values read at call time rather than the values fixed in the Merkle tree and in the signed message.

The diagram summarises the checks on the claim path and the free-claim path, and the failure each missing check causes, with the judges' severity.

```mermaid
flowchart TD
    R["Receiver signs the digest from getMessageHash"] --> C["SnowmanAirdrop.claimSnowman"]
    C --> T{"Type hash matches the struct?"}
    T -- "no, typo addres" --> F1["Wallet signature never verifies (High)"]
    T -- "yes" --> A{"Amount fixed in the tree and in the signature?"}
    A -- "no, live balanceOf" --> F2["One-token transfer breaks the claim (Medium)"]
    A -- "yes" --> H{"s_hasClaimedSnowman checked?"}
    H -- "no" --> F3["Second claim after new tokens (Low)"]
    H -- "yes" --> M["Snowman.mintSnowman"]
    M --> AC{"Caller restricted to the airdrop?"}
    AC -- "no" --> F4["Anyone mints unlimited NFTs (H1)"]
    B["Snow.buySnow"] --> G{"Per-user earn timer?"}
    G -- "no, global s_earnTimer" --> F5["earnSnow blocked for all users (missed)"]
```

The mindmap below lists the project, the findings by outcome and the themes they share.

![Mindmap of First Fight 42 Snowman Merkle Airdrop covering the project, the four valid findings, the rejected buySnow finding, the missed global timer reset and the shared themes]({{site.url_complet}}/assets/article/blockchain/audit/2025-07-11-cyfrin-first-fight-42-snowman-merkle-aidrop-mindmap.png)

## Annex

### Key Terms

The table defines the terms the findings rely on, from the token standards to the signature and Merkle-proof vocabulary.

| Term | Definition |
|------|------------|
| **ERC-20** | The fungible token standard; `Snow` is an ERC-20 token that can be earned once a week or bought with ETH or WETH. |
| **ERC-721** | The non-fungible token standard; `Snowman` is an ERC-721 contract whose metadata is stored on-chain with Base64 encoding. |
| **WETH** | Wrapped ETH, an ERC-20 version of ether; `buySnow` takes it through `safeTransferFrom` when `msg.value` does not match the fee. |
| **Access control** | The checks that restrict who may call a function; `mintSnowman` lacks any, so every address can mint Snowman NFTs. |
| **Modifier** | A reusable Solidity check attached to a function, such as the `onlyAirdrop` modifier proposed to restrict minting to the airdrop contract. |
| **Merkle root** | The single hash stored in `SnowmanAirdrop` that commits to the whole list of eligible receivers and amounts. |
| **Merkle proof** | The list of sibling hashes a claimant passes to `claimSnowman` so that `MerkleProof.verify` can link their leaf to the Merkle root. |
| **Leaf** | The hash of a `(receiver, amount)` pair; `claimSnowman` rebuilds it from the receiver's current balance instead of the amount fixed in the tree. |
| **Snapshot** | The moment the eligible balances were fixed to build the Merkle tree; a balance that changes after it no longer matches the leaf. |
| **EIP-712** | The standard for hashing and signing typed structured data, used here to let a receiver authorize a claim with a signature. |
| **Type hash** | The `keccak256` of the struct's type string (`MESSAGE_TYPEHASH`); the typo `addres` makes it differ from the declared struct. |
| **Digest** | The final hash the receiver signs, returned by `getMessageHash` through `_hashTypedDataV4`; it depends on the live `Snow` balance. |
| **v, r, s** | The three components of an ECDSA signature, passed to `claimSnowman` so that anyone can claim on behalf of the signing receiver. |
| **Live balance** | The value read from `balanceOf` at call time, which an attacker can change by sending tokens to the receiver before the claim. |
| **Denial of service** | A flaw that blocks a feature for legitimate users, such as the global `s_earnTimer` reset that stops free `earnSnow` claims for everyone. |

## Frequently Asked Questions

**Q: Why can any address mint Snowman NFTs?**

`mintSnowman` is marked `external` and carries no modifier or `msg.sender` check, so the call succeeds whoever sends it. The proof of concept mints a token to Alice from Alice's own address. The proposed fix stores the airdrop contract's address and adds an `onlyAirdrop` modifier that reverts with `Unauthorized()` for any other caller.

**Q: How can a single missing letter in a type string stop a claim?**

The type hash is the first input of the EIP-712 digest. A wallet that builds the hash from the struct `SnowmanClaim(address receiver,uint256 amount)` gets a different value from the contract's `keccak256("SnowmanClaim(addres receiver, uint256 amount)")`, so the digest it signs differs from the one the contract rebuilds, and `_isValidSignature` fails.

The space after the comma is a second difference, because EIP-712 `encodeType` joins the members with a bare comma. A receiver who signs the digest returned by `getMessageHash` is not affected, since that function uses the same constant; this is why the finding rated the likelihood as weak, while the judges rated the issue High.

**Q: How does sending tokens to a receiver block their claim?**

`getMessageHash` and `claimSnowman` both read the amount from `i_snow.balanceOf(receiver)` at call time. A receiver signs a digest that contains their balance at signing time; if someone transfers them one `Snow` token before the claim, the contract rebuilds the digest and the Merkle leaf with the new balance. The signature then fails first (`SA__InvalidSignature` in the proof of concept), and the leaf would not match the tree either. Sending tokens costs the attacker little, and the receiver cannot refuse them.

**Q: In the proof of concept for M01, why does the second claim pass the signature and Merkle checks, when H03 says a balance change breaks them?**

Both checks look only at the current balance. Alice's first claim mints one NFT, so the amount in her leaf and in her signed digest is 1, and the claim moves her whole balance to the contract. Bob then sends her one token, which brings her balance back to 1: the rebuilt digest and leaf are the same as before, so the old signature and `AL_PROOF` still verify. Since `s_hasClaimedSnowman` is never read, a second NFT is minted.

H03 is the case where the new balance differs from the amount in the tree; M01 is the case where it is equal again.

**Q: What happens when a user sends the wrong ETH amount to `buySnow`?**

The function takes the ETH path only when `msg.value` equals `s_buyFee * amount`. Any other value, one wei too much or too little, falls through to `i_weth.safeTransferFrom`.

If the user has approved WETH earlier, the contract collects the full fee in WETH and also keeps the ETH that was sent; if not, the call reverts. The proposed fix splits the function into `buySnowWithETH` and `buySnowWithWETH`. The judges did not accept the finding at the submitted severity.

**Q: How can one buyer stop every user from earning free `Snow` tokens?**

`earnSnow` requires a week to pass since `s_earnTimer`, and `s_earnTimer` is a single global value that `buySnow` resets on every purchase. A purchase of one token every six days therefore keeps the free claim closed for everyone. The fix removes the reset from `buySnow` and tracks the last claim per address in a mapping.

## Gaps

The points below are open in the article or in what it cites, and are worth checking before relying on it.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The judges' reasons for each severity (High for the type hash typo, Medium for the live balance, Low for the claim flag, rejection of the `buySnow` finding) are not given. | The article reports the outcomes without the arguments, so a reader cannot tell which factor moved each rating. | The results on the [First Fight 42 contest page](https://codehawks.cyfrin.io/c/2025-06-snowman-merkle-airdrop). |
| The missed finding quotes the protocol documentation as promising "free weekly claims per user", without a source. | The denial-of-service impact depends on that promise being in the specification. | The README of the [contest repository](https://github.com/CodeHawks-Contests/2025-06-snowman-merkle-airdrop). |
| The H03 mitigation builds the leaf as `keccak256(abi.encodePacked(receiver, amount))`, while the contract hashes `abi.encode(receiver, amount)` twice. | A leaf encoded differently from the one used to build the tree makes every proof fail. | The Merkle tree generation script and `SnowmanAirdrop.sol` in the [contest repository](https://github.com/CodeHawks-Contests/2025-06-snowman-merkle-airdrop). |
| The H1 fix stores the airdrop address as an immutable in `Snowman`, but the article does not show how `Snowman` learns that address when `SnowmanAirdrop` itself holds the Snowman contract as `i_snowman`. | If each contract needs the other's address at construction, the fix needs a setter or a precomputed address. | The deployment script in the [contest repository](https://github.com/CodeHawks-Contests/2025-06-snowman-merkle-airdrop). |
| Step 3 of the missed finding's mitigation sets `s_lastClaimTime[address(0)]` in the constructor, which no real user's check reads. | The comment says it prevents immediate claims, which the code shown does not do. | The original finding text on the [contest page](https://codehawks.cyfrin.io/c/2025-06-snowman-merkle-airdrop). |
| The proposed mitigations use `require(condition, CustomError())`. The Solidity changelog adds this overload in 0.8.26 for the via-IR pipeline only, and in 0.8.27 for the legacy pipeline. The contest contracts declare `pragma solidity ^0.8.24` and `foundry.toml` sets `via-ir = true` (unchanged since the initial commit `7c6c358` of 2025-06-02), so the mitigation compiles with 0.8.26 or later but not with 0.8.24 or 0.8.25, which the pragma still allows. | A build that resolves the pragma to 0.8.24 or 0.8.25 rejects the mitigation. | The [Solidity changelog](https://github.com/argotorg/solidity/blob/develop/Changelog.md), entries 0.8.26 and 0.8.27; `foundry.toml` and the `pragma` lines in the [contest repository](https://github.com/CodeHawks-Contests/2025-06-snowman-merkle-airdrop). |
| The test setup (balances, keys and the `AL_PROOF` value) is not shown, and the Description section ends on an unfinished sentence ("Recipients stake"). | The proofs of concept depend on that setup, and the staking flow is only partly described. | The test files `TestSnowmanAirdrop` and `TestSnow` in the [contest repository](https://github.com/CodeHawks-Contests/2025-06-snowman-merkle-airdrop). |
| The prerequisites recall EIP-712, ECDSA recovery, ERC-20 allowances and Foundry cheatcodes from general knowledge rather than from a cited source. | Background stated without a source should be checked once. | [EIP-712](https://eips.ethereum.org/EIPS/eip-712) and the Foundry cheatcode reference. |

## References

### Contest and code

- [Cyfrin CodeHawks, First Fight 42 Snowman Merkle Airdrop contest page](https://codehawks.cyfrin.io/c/2025-06-snowman-merkle-airdrop)
- [CodeHawks-Contests/2025-06-snowman-merkle-airdrop](https://github.com/CodeHawks-Contests/2025-06-snowman-merkle-airdrop) on GitHub, undated repository, initial commit `7c6c358` of 2025-06-02, accessed 2026-12-29

### Standards

- [EIP-712: Typed structured data hashing and signing](https://eips.ethereum.org/EIPS/eip-712)
- Solidity, [Changelog](https://github.com/argotorg/solidity/blob/develop/Changelog.md), entries 0.8.26 (2024-05-21) and 0.8.27 (2024-09-04), accessed 2026-12-29

### Related articles

- [Bio Protocol Overview - DeSci Launchpad, BIO Token Economy and Open-Source DAO Contracts]({{site.url_complet}}/2026/09/18/bio-protocol-overview/)
- [Three Launchpad Bugs from the Bio Protocol EVM Audits - Units, Donations and Partial Claims]({{site.url_complet}}/2026/09/22/bio-launchpad-evm-audit-findings/)
- [Auditing Merkle Proofs in Solidity - How Airdrops and Bridges Accept Forged Claims]({{site.url_complet}}/2026/12/02/merkle-proofs-solidity-airdrop-audit/)
- [OpenZeppelin v5 Data - Overview]({{site.url_complet}}/2025/07/29/openzeppelin-data-structure/)
- [Solidity ABI Encoding – Overview]({{site.url_complet}}/2025/07/29/solidity-abi-encoding-overview/)
- [OpenZeppelin MerkleProof from 3.4 to 5.7 - What Changed and What Auditors Check]({{site.url_complet}}/2026/12/03/openzeppelin-merkleproof-changes-3-4-to-5-7/)
