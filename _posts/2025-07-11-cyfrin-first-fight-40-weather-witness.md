---
layout: post
title: "Cyfrin First Fight 40 - Weather Witness"
date: 2025-07-11
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: solidity blockchain
tags: ctf cyfrin first-fight
series: cyfrin-first-fight
description: "Findings submitted to Cyfrin First Fight 40, a Chainlink weather NFT: performUpkeep callable without checkUpkeep, and mint payments locked with no withdraw."
image: /assets/article/blockchain/audit/2025-07-11-cyfrin-first-fight-40-weather-witness-mindmap.png
isMath: false
isMermaid: true
---

This project provides a dynamic NFT system that changes based on real-world weather conditions for specified locations using Chainlink Functions, Automation, and ERC721 standards. Users can mint their weather NFT and automate the weather updates using Chainlink Automation.

This article describes the [First Fight 40](https://codehawks.cyfrin.io/c/2025-05-weather-witness) from Cyfrin.

The code is available on [GitHub](https://github.com/CodeHawks-Contests/2025-05-weather-witness).

[TOC]

## What you need to know first

The findings below rely on a few Chainlink services and Solidity mechanisms that the article uses without developing them:

- **Oracles.** A smart contract cannot call a web API such as OpenWeather by itself, so it relies on an oracle network that fetches off-chain data and writes it on-chain. [How to build a blockchain oracle]({{site.url_complet}}/2024/04/16/build-blockchain-oracle/) explains the general design; this project uses Chainlink's services for the weather data.
- **Chainlink Functions.** A contract sends a request containing JavaScript source code (here `GetWeather.js`) to a Chainlink decentralized oracle network, which runs it and calls the contract back with a response and an error field. The mint flow is therefore split in two steps: `requestMintWeatherNFT` sends the request and `fulfillMintRequest` mints once the answer has arrived.
- **Chainlink Automation (keepers).** An upkeep is a registration, funded with LINK, that asks Chainlink nodes to call a contract on a schedule or condition. The nodes evaluate `checkUpkeep` off-chain and send an on-chain `performUpkeep` transaction only when it returns true; since `performUpkeep` is an ordinary external function, anyone can also call it directly, which is the basis of the first finding.
- **Dynamic NFTs.** An [ERC-721]({{site.url_complet}}/2025/03/03/erc721-overview/) token whose metadata, here the image URI tied to a weather state, is updated after minting instead of being fixed once.
- **Payable functions and locked ether.** A `payable` function accepts ether, which stays in the contract's balance; if no function ever sends it out, for example a `withdraw` restricted to the owner, that ether is locked for good. The second finding applies this to the mint price.
- **Explicit integer downcasting.** In Solidity 0.8, arithmetic overflow reverts, but an explicit conversion such as `uint96(x)` silently drops the high-order bits when `x` does not fit. The invalid finding about `initLinkDeposit` relies on this, and was rejected because the LINK supply always fits in a `uint96`.

## Description

- Weather NFT enables users to mint NFTs tied to specific geographic locations (identified by pincode and ISO country code). These NFTs automatically update to reflect the current weather conditions of their linked location through Chainlink's decentralized oracle network. The project leverages Chainlink Functions to fetch weather data and Chainlink Automation to keep the NFTs up-to-date.

  The codebase is primarily built around two main contracts:
  
  - `WeatherNft.sol` - Main contract for minting and managing dynamic weather NFTs
  - `WeatherNftStore.sol` - Base contract containing storage variables, events, and data structures
  
  ### WeatherNft
  
  This contract allows users to:
  
  - Mint NFTs linked to specific geographic locations User can mint weather NFT by paying the mint price. The smart contract also allows user to automate the weather updations in order to update the NFT at regular intervals on the basis of heartbeat. The user can specify whether they want to register automation via chainlink automation by passing _registerKeeper as true. They are required to make an initial link deposit which will fund their keeper subscription. A dedicated keeper subcription is made for every NFT having tokenId as the checkData.
  - Weather Query Chainlink functions is utilized to send a request to Open Weather API and fetch the current weather. The WeatherNft takes in user's pincode and isocode to fetch the current weather. The implementation to get the current weather on the basis of pincode and isocode is written in GetWeather.js Related Links for OpenWeather API:
  
  ```
  https://openweathermap.org/api/geocoding-api
  https://openweathermap.org/current
  https://openweathermap.org/weather-conditions
  ```
  
  - Set up automated weather updates using Chainlink Automation The checkupkeep and performupkeep function performs the automation task for weather NFT auto updation with the current temperature. The checkupkeep function is triggered by chainlink keepers with the respective tokenId to check for NFT update if interval has passed depicted by heartbeat. The keepers then call performupkeep function to send a request to chainlink functions to fetch the current weather and update the NFT data.
  - Manual Weather Update A user can also choose to not subscribe to automation and can manually call performupkeep with the tokenId of their NFT and get their NFT updated with the latest data from the chainlink functions request to open weather API.
  
  ### WeatherNftStore
  
  This contract contains:
  
  - Storage variables for the WeatherNft system
  - Event definitions
  - Error declarations
  - Data structure definitions
  
  ### Minting a Weather NFT
  
  A user calls the `requestMintWeatherNFT` function with:
  
  1. Pincode - postal/zip code of the location
  2. ISO country code - country identifier
  3. Optional Keeper registration - to automate weather updates
  4. Heartbeat interval - frequency of weather updates
  5. Initial LINK deposit - for automation services
  
  The minting process involves:
  
  1. Payment of the current mint price (which increases with each mint)
  2. Sending a Chainlink Functions request to fetch weather data
  3. Chainlink function callback populates the state with the response and error containing the weather data.
  4. User calls the fulfillMintRequest function and NFT is minted with the current weather data in response.
  5. If requested, a Chainlink Automation upkeep is registered to keep the NFT updated
  
  ### Automating Weather Updates
  
  For NFTs with registered automation:
  
  1. Chainlink Keepers check if the heartbeat interval has passed
  2. When it's time for an update, the keeper calls `performUpkeep`
  3. A new Chainlink Functions request is sent to fetch the current weather
  4. When the data arrives, the NFT's weather state is updated
  
  ### Weather States
  
  The contract supports the following weather states:
  
  - SUNNY
  - CLOUDY
  - RAINY
  - THUNDERSTORM
  - WINDY
  - SNOW
  
  Each weather state has an associated image URI that represents the current condition. The sample URI can be found in the deployment script (deploy/DeployWeatherNft.js)
  
  ### Roles in the Project:
  
  1. NFT Owner
     - Users who mint and own Weather NFTs
     - Can transfer ownership of their NFTs
  2. Contract Owner
     - Can update Chainlink Functions configuration
     - Can modify gas limits and other system parameters
     - Controls subscription IDs and other administrative settings



## All submissions

## My submissions

### High - PerformUpkeep should only be performed when checkUpkeep return true

#### Root + Impact

PerformUpkeep does not call `checkUpkeep`

As a result, it is possible to update the NFT weather state before the heartbeat.

#### Description

Keeper will call checkUpKeep before perming the call to PerformUpkeep.
But since there is no access control on the function, anybody can call the function even if checkUpKeep return false.

```solidity
// Root cause in the codebase with @> marks to highlight the relevant section
```



#### Risk

**Likelihood**:

Interest in an attacker is probably low

**Impact**:

NFT weather state is updated before the heartbeat



#### Recommended Mitigation

Call checkUpKeep inside performUpkeep

```solidity
\- remove this code

\+ add this code

function performUpkeep(bytes calldata performData) external override {

// checkUpkeep is external: call it through this and keep the first return value
(bool upkeepNeeded, ) = this.checkUpkeep(performData);

require(upkeepNeeded, "Invalid update");

// ... existing logic

}
```

### High - NFT price (ether) is locked in the smart contract (Lack of Withdraw function)

#### Root + Impact

The contract includes a payable function to accept Ether but lacks a corresponding function to withdraw it, which leads to the Ether being locked in the contract.

#### Description

requestMintWeatherNFT is payable where msg.value == `s_currentMintPrice`

The value represents the NFT price and it is locked in the smart contract

```solidity
 function requestMintWeatherNFT(

        string memory _pincode,

        string memory _isoCode,

        bool _registerKeeper,

        uint256 _heartbeat,

        uint256 _initLinkDeposit

    ) external payable returns (bytes32 _reqId) {

        require(

            msg.value == s_currentMintPrice,

            WeatherNft__InvalidAmountSent()

        );
```



#### Risk

**Likelihood**:

For each NFT minted, the NFT price will be locked in the smart contract

**Impact**:

Ethers payed for each mint is locked inside the smart contract

#### Recommended Mitigation

Implement a public or external function that allows for the withdrawal of Ether from the contract.

```solidity
- remove this code
+ add this code
 function withdraw(uint256 amount) external onlyOwner{
        require(amount > 0, "Nothing to withdraw");
        (bool success, ) = msg.sender.call{value: amount}("");
        require(success, "Withdraw failed");
    }
```

## Invalid submissions

### Low - Conversion - loss of precision for link deposit

#### Reason: incorrect statement

- After discussion with the sponsor, this turns out to be invalid. This is because the Chainlink has a capped maximum supply of 1 billion LINK tokens. This means that the total number of LINK tokens will never exceed 1 billion. The token has 18 decimals, so the max scaled value that is required to represent all LINK tokens is 1e27. The max value of `uint96` is 2**96 - 1, that is around 79e27 and it is sufficient to store all LINK tokens. Therefore, the cast from uint256 to uint96 is safe and there is no possibility of token truncation/loss of tokens.

#### Root + Impact

`initLinkDeposit, a uint256,is converted to an uint96 in FullFillMintRequest.

There is a potentiel of incorrect recording of deposit funds if the user put an amount > 2^96 as a deposit when he creates is NFT



#### Description

When creating the parameters for the keeper, the value of initLinkDeposit which represents the initial link deposit by the user during the mint is converted to a uint96 while the current unit is uint256.

```solidity
 IAutomationRegistrarInterface.RegistrationParams

                memory _keeperParams = IAutomationRegistrarInterface

                    .RegistrationParams({

                        name: string.concat(

                            "Weather NFT Keeper: ",

                            Strings.toString(tokenId)

                        ),

                        encryptedEmail: "",

                        upkeepContract: address(this),

                        gasLimit: s_upkeepGaslimit,

                        adminAddress: address(this),

                        triggerType: 0,

                        checkData: abi.encode(tokenId),

                        triggerConfig: "",

                        offchainConfig: "",

                        // @audit : uint256 - uint96 conversion

                        amount: uint96(_userMintRequest.initLinkDeposit)

                    });
```



#### Risk

**Likelihood**:

the user makes an initial deposit > 2^96 (low)

**Impact**:

The check will depend of how this amount is used by the keeper, but it is probably to know the amount deposited by the user.

#### Proof of Concept

Use a deposit > 2^96



#### Recommended Mitigation

Use an uint96 for the function parameter in requestMintWeather NFT and in the corresponding struct UserMintRequest

```solidity
- remove this code
    function requestMintWeatherNFT(
       [...]
        uint256 _initLinkDeposit 
    ) external payable returns (bytes32 _reqId) 


  struct UserMintRequest {
       [...]
        uint256 initLinkDeposit;
        string pincode;
        string isoCode;
    }
+ add this code
    function requestMintWeatherNFT(
        [...]
        uint96 _initLinkDeposit
    ) external payable returns (bytes32 _reqId) 

    struct UserMintRequest {
       [...]
        uint96 initLinkDeposit;
        string pincode;
        string isoCode;
    }
```

## Conclusion

Weather Witness mints ERC-721 NFTs whose weather state is fetched with Chainlink Functions and refreshed with Chainlink Automation. The two findings submitted here concern the guard on that refresh and the ether paid at mint, and a third one was rejected.

- **`performUpkeep` has no guard**: it neither calls `checkUpkeep` nor restricts its caller, so anyone can update an NFT's weather state before the heartbeat has passed. The proposed fix calls `checkUpkeep` inside `performUpkeep` and reverts when no update is needed.
- **Mint payments are locked**: `requestMintWeatherNFT` is payable and requires `msg.value` to equal the current mint price, but no function sends ether out of the contract. The proposed fix is an owner-only `withdraw`.
- **The `uint96` downcast of the LINK deposit is safe**: LINK's supply is capped at one billion tokens with 18 decimals, at most 1e27 base units, well below the `uint96` maximum of about 79e27, so the cast cannot truncate a real deposit and the finding was invalid.

The two valid findings share a theme: an automation entry point needs the same guard condition as its off-chain check, and every payable path needs a way out for the funds.

The diagram summarises the three findings along the mint and update flow: the two submitted as High end in a failure, and the rejected one ends in the bound that makes the cast safe.

```mermaid
flowchart TD
    M["User calls requestMintWeatherNFT and pays the mint price"]
    M --> E["Ether stays in WeatherNft"]
    E --> E2["No function sends ether out"]
    E2 --> E3["Mint payments locked (submitted as High)"]
    M --> C["Functions callback, then fulfillMintRequest mints the NFT"]
    C --> K["Keeper: checkUpkeep reports the heartbeat has passed"]
    K --> P["performUpkeep sends a new weather request"]
    A["Any address"] -. "direct call, no check" .-> P
    P --> X["Weather updated before the heartbeat (submitted as High)"]
    C --> D["uint96 cast of initLinkDeposit"]
    D --> D2["At most 1e27 LINK units, below 2^96 - 1"]
    D2 --> D3["No truncation: finding invalid"]
```

The mindmap below summarizes the article.

![Mindmap of First Fight 40 Weather Witness covering the weather-driven NFT project, the two High submissions on performUpkeep and locked mint payments, the invalid LINK deposit finding and the themes of guard conditions, fund recovery and oracle integration]({{site.url_complet}}/assets/article/blockchain/audit/2025-07-11-cyfrin-first-fight-40-weather-witness-mindmap.png)

## Annex

### Key Terms

The table defines the Chainlink, NFT and Solidity terms that the findings rely on.

| Term | Definition |
|------|------------|
| **ERC-721** | The non-fungible token standard on which the Weather NFT is built. |
| **Dynamic NFT** | An NFT whose metadata changes after minting; here the image URI follows the current weather state of the linked location. |
| **Oracle** | A service that brings off-chain data, such as the weather returned by the OpenWeather API, to a smart contract. |
| **Chainlink Functions** | The Chainlink service that runs the `GetWeather.js` request off-chain and returns the weather data to the contract through a callback. |
| **Chainlink Automation** | The Chainlink service, also called keepers, that calls `checkUpkeep` and `performUpkeep` to refresh each NFT at regular intervals. |
| **Upkeep** | A Chainlink Automation registration; the project creates one per NFT, with the `tokenId` as `checkData` and the user's LINK deposit as funding. |
| **`checkUpkeep`** | The function the keepers evaluate to decide whether an update is due, here whether the heartbeat interval has passed. |
| **`performUpkeep`** | The function that sends a new Chainlink Functions request and updates the NFT; it does not re-check the heartbeat, so anyone can trigger an early update. |
| **Heartbeat** | The interval chosen by the user between two weather updates of an NFT. |
| **LINK** | Chainlink's ERC-20 token, with 18 decimals and a maximum supply of one billion, used to fund the upkeep of each NFT. |
| **Payable function** | A function that accepts ether with the call; `requestMintWeatherNFT` requires `msg.value` to equal the current mint price. |
| **Locked ether** | Ether held by a contract that has no function to send it out, as with the mint payments in `WeatherNft`. |
| **Downcasting** | An explicit conversion to a smaller integer type, such as `uint96(_userMintRequest.initLinkDeposit)`, which truncates a value that does not fit. |

## Frequently Asked Questions

**Q: How is a Weather NFT minted?**

Minting takes two transactions around a Chainlink Functions request:

1. The user calls `requestMintWeatherNFT` with a pincode, an ISO country code, the keeper option, a heartbeat and an initial LINK deposit, and pays the current mint price, which increases with each mint.
2. The contract sends a Chainlink Functions request that runs `GetWeather.js` against the OpenWeather API, and the callback stores the response and error.
3. The user calls `fulfillMintRequest`, which mints the NFT with the weather from the response and, if requested, registers a dedicated upkeep with the `tokenId` as `checkData`.

**Q: Why can anyone update an NFT's weather before its heartbeat?**

The keepers evaluate `checkUpkeep` off-chain and call `performUpkeep` only when it returns true, but `performUpkeep` is an ordinary external function with no access control that does not repeat the check. Any address can therefore call it directly with a `tokenId` and trigger a new weather request whenever it wants.

**Q: Why does the proposed fix call `this.checkUpkeep` rather than `checkUpkeep`?**

`checkUpkeep` is declared `external`, so the contract cannot call it internally by name. The fix calls it through `this`, keeps the first return value `upkeepNeeded`, and reverts with "Invalid update" when it is false, so a direct call obeys the same heartbeat rule as the keepers.

**Q: Why was the `uint96` conversion finding rejected?**

The finding assumed a user could deposit more than 2^96 LINK base units, which the cast would truncate. The sponsor pointed out that LINK has a capped supply of one billion tokens with 18 decimals, so no deposit can exceed 1e27 base units, while a `uint96` holds up to about 79e27. The cast is therefore safe for every possible deposit.

**Q: What do the two valid findings have in common, and who would control the fix for the second one?**

Both are missing checks on a path the design relies on: the update path lacks the heartbeat check its off-chain caller applies, and the payment path lacks an exit for the ether it receives. The proposed `withdraw` is `onlyOwner`, which gives the contract owner, who already controls the Functions configuration, gas limits and subscription IDs, one more administrative power.

## Gaps

The points below are left open by the article and its sources and are worth checking before relying on it.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| The root-cause code block of the `performUpkeep` finding holds only the template placeholder line. | The reader cannot see the vulnerable function in the article. | `performUpkeep` in `WeatherNft.sol` in the [contest repository](https://github.com/CodeHawks-Contests/2025-05-weather-witness). |
| The article does not record how the judges rated the two findings submitted as High, and the "All submissions" section is empty. | The severity shown is the one submitted, not the final one. | The results of [First Fight 40](https://codehawks.cyfrin.io/c/2025-05-weather-witness) on CodeHawks. |
| The repository is cited without a commit. | The code may have changed since the contest, so a later reader may not find the same lines. | The commit of the [contest repository](https://github.com/CodeHawks-Contests/2025-05-weather-witness) at the contest start. |
| The impact of an early `performUpkeep` call is stated only as an early weather update. | Whether each extra call also spends the Chainlink Functions subscription is not discussed, and it would change the severity argument. | How `performUpkeep` sends its request and which subscription pays for it, in `WeatherNft.sol`. |
| The LINK supply cap of one billion tokens with 18 decimals comes from the sponsor's reply. | The rejection of the third finding rests on it. | The LINK token contract on Ethereum (`totalSupply` and `decimals`). |
| The prerequisites (Chainlink Functions, Chainlink Automation, payable functions, downcasting) come from general knowledge rather than from a cited source. | Background added without a source should be checked once. | The Chainlink Functions and Chainlink Automation documentation. |

## References

- [Cyfrin CodeHawks - First Fight 40, Weather Witness](https://codehawks.cyfrin.io/c/2025-05-weather-witness)
- [CodeHawks-Contests/2025-05-weather-witness on GitHub](https://github.com/CodeHawks-Contests/2025-05-weather-witness)
- [OpenWeather - Geocoding API](https://openweathermap.org/api/geocoding-api)
- [OpenWeather - Current weather data](https://openweathermap.org/current)
- [OpenWeather - Weather conditions](https://openweathermap.org/weather-conditions)

### Related articles

- [ERC-721 (NFT) Overview: Implementation, Security, and Best Practices]({{site.url_complet}}/2025/03/03/erc721-overview/)
- [How to build a blockchain oracle]({{site.url_complet}}/2024/04/16/build-blockchain-oracle/)
- [Code4Arena Contest - Renzo Oracle]({{site.url_complet}}/2024/05/30/renzo-oracle-code4Arena/)
