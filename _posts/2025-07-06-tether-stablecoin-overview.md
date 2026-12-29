---
layout: post
title: "Tether USDT smart contract - Overview"
date: 2025-07-06
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: ethereum defi
tags: stablecoin USDT
description: "How Tether's USDT contract on Ethereum works: an ERC-20 token with fees, pause, blacklist, owner-only issuance and an upgrade path, and the trust it requires."
image: /assets/article/blockchain/ethereum/contract-analyse/tether-mainet.svg
isMath: true
isMermaid: true
---

Tether's USDT is the largest stablecoin in terms of market cap (July 6, 2025). Its Ethereum version has a marketcap of $64$b according to [defilama](https://defillama.com/stablecoins/ethereum).

This article explores the features, structure, and behavior of the USDT smart contract on Ethereum, focusing on security, centralization, and functionality.

USDT operates through a Solidity-based smart contract first deployed on Ethereum in **2017**. While it follows the ERC-20 standard, it includes several extensions to address regulatory and operational needs.

**Key Features of the USDT Smart Contract:**

- **Ownership Controls**: The `Ownable` module allows a designated authority to manage upgrades and token issuance.
- **Blacklist Mechanism**: Specific addresses can be frozen or have funds removed,
- **Pause/Unpause Capability**: Trading and transfers can be paused in critical situations via the `Pausable` feature.
- **Upgradability**: Through the `deprecate()` function, the contract can forward all logic to a newer version
- **Optional Transfer Fees**: A configurable fee structure is implemented, though typically unused.
- **Token Supply Adjustments**: The owner can `issue()` or `redeem()` tokens, allowing the supply to be adjusted in response to off-chain actions.

USDT operates across multiple chains (Ethereum, Tron, Solana, and others), but the original Ethereum contract remains a useful reference for understanding how USDT works.

[TOC]

## What you need to know first

The analysis below reads a 2017 Solidity contract, so a few mechanisms of the EVM and of older Solidity versions help to follow it.

- **ERC-20 allowance flow**: besides `transfer`, an ERC-20 token lets a holder `approve` a spender, which can then move tokens on the holder's behalf with `transferFrom` up to the `allowance`. USDT overrides these three functions to add fees, the pause check, the blacklist check and the forwarding to an upgraded contract. The site's [ERC-20 implementation comparison]({{site.url_complet}}/2026/02/13/erc20-library-comparison-openzeppelin-solady-solarity/) describes the standard functions.
- **Function modifiers and owner-based access control**: a Solidity modifier such as `onlyOwner` or `whenNotPaused` wraps a function body with a check that runs first and reverts when it fails. Every administrative function of USDT (pause, blacklist, mint, upgrade, fees) is protected by `onlyOwner`, a single address.
- **ABI calldata layout**: a call to a function carries a 4-byte selector followed by its arguments, each padded to 32 bytes. The short address attack and the `onlyPayloadSize` check discussed in the Protection section depend on this layout; the site's [ABI encoding overview]({{site.url_complet}}/2025/07/29/solidity-abi-encoding-overview/) covers it.
- **Integer overflow before Solidity 0.8**: before version 0.8.0, arithmetic on `uint` wrapped around silently instead of reverting. This is why the contract routes its arithmetic through the `SafeMath` library, and the [Solidity version article]({{site.url_complet}}/2022/10/29/solidity-version/) explains how the `pragma` line pins the compiler version.
- **Contract upgradeability**: deployed bytecode cannot be changed, so an upgradeable token needs an indirection that sends calls to newer logic. USDT uses its own forwarding scheme (`deprecate()` and `upgradedAddress`) rather than the proxy pattern that is common today, described in the site's [proxy contracts summary]({{site.url_complet}}/2022/10/31/proxy-contract-summary/).
- **Fiat-backed issuance**: the tokens represent dollars held off-chain by the issuer, so the on-chain contract only records supply changes that the issuer decides. This is why `issue()` and `redeem()` are owner-only functions with no on-chain collateral check.



## Overview

### High-Level Overview

- **Contract Name**: `TetherToken`
- **Deployed**: November 2017
- **Language**: Solidity `^0.4.17`
- **ERC Standard**: Implements ERC20 with custom extensions
- **Design Pattern**: Inherits from multiple base contracts (`Ownable`, `Pausable`, `BlackList`, `StandardToken`)
- **Purpose**: Mintable, burnable stablecoin backed by fiat (off-chain), with owernship controls for upgrades, blacklisting, and pausing.

------

### Key Components and Functionality

#### SafeMath Library

- Prevents integer overflows/underflows.
- Uses `assert()` instead of `require()` (older Solidity style).
- Common best practice for tokens at the time.

------

#### Ownable Contract

- Provides owner-only access control.
- Enables ownership transfer.
- Many sensitive operations gated behind `onlyOwner`.

------

#### ERC20 Implementation

- `Tether` ->`BasicToken` → `StandardToken`
- Custom fee logic added to `transfer` and `transferFrom`
- Implements `allowance`, `approve`, etc.
- Contains **short address attack protection** via `onlyPayloadSize` (now obsolete in modern Solidity).

------

#### Fee Mechanism

- Controlled by:
  - `basisPointsRate`: fee in basis points (1 bp = 0.01%)
  - `maximumFee`: upper cap on fee (hardcoded limits in `setParams`)
- Fees go to the `owner`, not burned.

------

#### Pausable Functionality

- `pause()` and `unpause()` by `owner`
- Disables `transfer`, `transferFrom` when paused.
- Useful for emergency halts.

------

#### Blacklist Mechanism

- `addBlackList`, `removeBlackList`, `destroyBlackFunds`
- Owner can zero out a blacklisted user’s balance and reduce total supply
- **Very powerful**, potentially controversial feature (centralized censorship)

------

#### Upgrade Mechanism

- If `deprecated == true`, calls are forwarded to a new contract at `upgradedAddress`
- At this time, enables seamless transition without forcing users to migrate. Now the proxy architecture is generally preferred.
- `transfer`, `balanceOf`, etc. all redirect to `UpgradedStandardToken`

------

#### Minting & Burning

- `issue(uint amount)` – owner can mint tokens to themselves
- `redeem(uint amount)` – owner can burn their own tokens
- No restrictions on minting other than overflow protections



## Schema

Here an UML with all the contracts and inheritance.

The base contract, which is the final contract deployed on mainet is `TetherToken`

![UML class diagram of the USDT contracts: TetherToken inherits from Pausable, StandardToken and BlackList, which build on Ownable, BasicToken, ERC20 and SafeMath]({{site.url_complet}}/assets/article/blockchain/ethereum/contract-analyse/tether-mainet.svg)

## List of non-ERC20 functions

Here is the list of external and public functions which are not part of the ERC-20 standard interface.

| Function Signature                               | Description                                      | Emits Event                          | Access Control               | Defined In    |
| ------------------------------------------------ | ------------------------------------------------ | ------------------------------------ | ---------------------------- | ------------- |
| `transferOwnership(address newOwner)`            | Transfers ownership to a new address.            | —                                    | `onlyOwner`                  | `Ownable`     |
| `pause()`                                        | Pauses the contract (disables key functions).    | `Pause()`                            | `onlyOwner`, `whenNotPaused` | `Pausable`    |
| `unpause()`                                      | Unpauses the contract (restores functionality).  | `Unpause()`                          | `onlyOwner`, `whenPaused`    | `Pausable`    |
| `getBlackListStatus(address _maker)`             | Returns whether an address is blacklisted.       | —                                    | None                         | `BlackList`   |
| `getOwner()`                                     | Returns the contract owner.                      | —                                    | None                         | `BlackList`   |
| `addBlackList(address _evilUser)`                | Adds an address to the blacklist.                | `AddedBlackList(address)`            | `onlyOwner`                  | `BlackList`   |
| `removeBlackList(address _clearedUser)`          | Removes an address from the blacklist.           | `RemovedBlackList(address)`          | `onlyOwner`                  | `BlackList`   |
| `destroyBlackFunds(address _blackListedUser)`    | Destroys funds of blacklisted address.           | `DestroyedBlackFunds(address, uint)` | `onlyOwner`                  | `BlackList`   |
| `deprecate(address _upgradedAddress)`            | Marks contract as deprecated & sets new address. | `Deprecate(address)`                 | `onlyOwner`                  | `TetherToken` |
| `issue(uint amount)`                             | Mints new tokens to the owner.                   | `Issue(uint)`                        | `onlyOwner`                  | `TetherToken` |
| `redeem(uint amount)`                            | Burns tokens from owner balance.                 | `Redeem(uint)`                       | `onlyOwner`                  | `TetherToken` |
| `setParams(uint newBasisPoints, uint newMaxFee)` | Updates transfer fee rate and max fee.           | `Params(uint, uint)`                 | `onlyOwner`                  | `TetherToken` |

## Code

USDT is relatively small in term of code size, here a copy of the code:



### Solidity version declaration

```solidity
/**
 *Submitted for verification at Etherscan.io on 2017-11-28
*/

pragma solidity ^0.4.17;

```

### Utility



#### Safemath

- **Purpose**: Prevents overflow/underflow in arithmetic operations (`add`, `sub`, `mul`, `div`).
- **Usage**: Standard Solidity library for safe math; used by other token contracts for arithmetic safety.

```solidity
/**
 * @title SafeMath
 * @dev Math operations with safety checks that throw on error
 */
library SafeMath {
    function mul(uint256 a, uint256 b) internal pure returns (uint256) {
        if (a == 0) {
            return 0;
        }
        uint256 c = a * b;
        assert(c / a == b);
        return c;
    }

    function div(uint256 a, uint256 b) internal pure returns (uint256) {
        // assert(b > 0); // Solidity automatically throws when dividing by 0
        uint256 c = a / b;
        // assert(a == b * c + a % b); // There is no case in which this doesn't hold
        return c;
    }

    function sub(uint256 a, uint256 b) internal pure returns (uint256) {
        assert(b <= a);
        return a - b;
    }

    function add(uint256 a, uint256 b) internal pure returns (uint256) {
        uint256 c = a + b;
        assert(c >= a);
        return c;
    }
}
```



#### Ownable

**Purpose**: Adds an `owner` role with `onlyOwner` restrictions.

**Key Functions**: `transferOwnership()` allows changing the contract owner.

**Usage**: Used across all contracts to restrict sensitive actions to the contract owner (admin)

```solidity
/**
 * @title Ownable
 * @dev The Ownable contract has an owner address, and provides basic authorization control
 * functions, this simplifies the implementation of "user permissions".
 */
contract Ownable {
    address public owner;

    /**
      * @dev The Ownable constructor sets the original `owner` of the contract to the sender
      * account.
      */
    function Ownable() public {
        owner = msg.sender;
    }

    /**
      * @dev Throws if called by any account other than the owner.
      */
    modifier onlyOwner() {
        require(msg.sender == owner);
        _;
    }

    /**
    * @dev Allows the current owner to transfer control of the contract to a newOwner.
    * @param newOwner The address to transfer ownership to.
    */
    function transferOwnership(address newOwner) public onlyOwner {
        if (newOwner != address(0)) {
            owner = newOwner;
        }
    }

}
```

#### UpgradedStandardToken is StandardToken ("interface")

A contract which defined the main functions to implement an upgradeability system.

**Purpose**: Interface for upgraded token contract.

**Usage**: Allows the original contract to forward calls to a newer version via upgrade path. The forwarding uses ordinary external calls (`transferByLegacy`, `transferFromByLegacy`, `approveByLegacy`, `balanceOf`), not `delegatecall`, so the new contract executes with its own storage and receives the original sender as an argument.

**Functions**: Proxy equivalents of `transfer`, `transferFrom`, `approve` for legacy compatibility.

```solidity
contract UpgradedStandardToken is StandardToken{
    // those methods are called by the legacy contract
    // and they must ensure msg.sender to be the contract address
    function transferByLegacy(address from, address to, uint value) public;
    function transferFromByLegacy(address sender, address from, address spender, uint value) public;
    function approveByLegacy(address from, address spender, uint value) public;
}
```



### Transfer restriction

#### contract Pausable is Ownable

- **Purpose**: Adds emergency stop mechanism (`pause()` / `unpause()`).
- **Usage**: Disables transfers and sensitive functions while paused.
- **Access**: Only `owner` can pause/unpause the contract.

```solidity
/**
 * @title Pausable
 * @dev Base contract which allows children to implement an emergency stop mechanism.
 */
contract Pausable is Ownable {
  event Pause();
  event Unpause();

  bool public paused = false;


  /**
   * @dev Modifier to make a function callable only when the contract is not paused.
   */
  modifier whenNotPaused() {
    require(!paused);
    _;
  }

  /**
   * @dev Modifier to make a function callable only when the contract is paused.
   */
  modifier whenPaused() {
    require(paused);
    _;
  }

  /**
   * @dev called by the owner to pause, triggers stopped state
   */
  function pause() onlyOwner whenNotPaused public {
    paused = true;
    Pause();
  }

  /**
   * @dev called by the owner to unpause, returns to normal state
   */
  function unpause() onlyOwner whenPaused public {
    paused = false;
    Unpause();
  }
}
```



#### contract BlackList is Ownable, BasicToken

- **Purpose**: Allows the `owner` to blacklist addresses and destroy their funds.
- **Key Functions**:
  - `addBlackList()`, `removeBlackList()`
  - `destroyBlackFunds()` reduces `totalSupply` and wipes balance.
- **Criticism**: This function enables *censorship and fund seizure*

```solidity
contract BlackList is Ownable, BasicToken {
/////// Getters to allow the same blacklist to be used also by other contracts (including upgraded Tether) ///////
function getBlackListStatus(address _maker) external constant returns (bool) {
    return isBlackListed[_maker];
}

function getOwner() external constant returns (address) {
    return owner;
}

mapping (address => bool) public isBlackListed;

function addBlackList (address _evilUser) public onlyOwner {
    isBlackListed[_evilUser] = true;
    AddedBlackList(_evilUser);
}

function removeBlackList (address _clearedUser) public onlyOwner {
    isBlackListed[_clearedUser] = false;
    RemovedBlackList(_clearedUser);
}

function destroyBlackFunds (address _blackListedUser) public onlyOwner {
    require(isBlackListed[_blackListedUser]);
    uint dirtyFunds = balanceOf(_blackListedUser);
    balances[_blackListedUser] = 0;
    _totalSupply -= dirtyFunds;
    DestroyedBlackFunds(_blackListedUser, dirtyFunds);
}

event DestroyedBlackFunds(address _blackListedUser, uint _balance);

event AddedBlackList(address _user);

event RemovedBlackList(address _user);
}
```



### ERC-20 part



#### ERC20Basic

- **Purpose**: Simplified ERC-20 interface.
- **Key Methods**: `balanceOf()`, `transfer()`, `totalSupply()`, `Transfer` event.
- **Usage**: Base interface that all token contracts inherit from.

```solidity
/**
 * @title ERC20Basic
 * @dev Simpler version of ERC20 interface
 * @dev see https://github.com/ethereum/EIPs/issues/20
 */
contract ERC20Basic {
    uint public _totalSupply;
    function totalSupply() public constant returns (uint);
    function balanceOf(address who) public constant returns (uint);
    function transfer(address to, uint value) public;
    event Transfer(address indexed from, address indexed to, uint value);
}

```

#### ERC20 is ERC20Basic

- **Purpose**: Full ERC-20 interface, extending `ERC20Basic`.
- **Key Methods**: Adds `approve()`, `transferFrom()`, `allowance()`, and `Approval` event.

```solidity
/**
 * @title ERC20 interface
 * @dev see https://github.com/ethereum/EIPs/issues/20
 */
contract ERC20 is ERC20Basic {
    function allowance(address owner, address spender) public constant returns (uint);
    function transferFrom(address from, address to, uint value) public;
    function approve(address spender, uint value) public;
    event Approval(address indexed owner, address indexed spender, uint value);
}
```



#### BasicToken is Ownable, ERC20Basic

**Purpose**: Implements `ERC20Basic`, provides core token logic: `balances`, `transfer()`.

**Features**:

- Uses `SafeMath` for safe calculations.
- Optional transfer fee via `basisPointsRate` and `maximumFee`.
- Includes protection against short address attack via `onlyPayloadSize` modifier.

```solidity

/**
 * @title Basic token
 * @dev Basic version of StandardToken, with no allowances.
 */
contract BasicToken is Ownable, ERC20Basic {
    using SafeMath for uint;

    mapping(address => uint) public balances;

    // additional variables for use if transaction fees ever became necessary
    uint public basisPointsRate = 0;
    uint public maximumFee = 0;

    /**
    * @dev Fix for the ERC20 short address attack.
    */
    modifier onlyPayloadSize(uint size) {
        require(!(msg.data.length < size + 4));
        _;
    }

    /**
    * @dev transfer token for a specified address
    * @param _to The address to transfer to.
    * @param _value The amount to be transferred.
    */
    function transfer(address _to, uint _value) public onlyPayloadSize(2 * 32) {
        uint fee = (_value.mul(basisPointsRate)).div(10000);
        if (fee > maximumFee) {
            fee = maximumFee;
        }
        uint sendAmount = _value.sub(fee);
        balances[msg.sender] = balances[msg.sender].sub(_value);
        balances[_to] = balances[_to].add(sendAmount);
        if (fee > 0) {
            balances[owner] = balances[owner].add(fee);
            Transfer(msg.sender, owner, fee);
        }
        Transfer(msg.sender, _to, sendAmount);
    }

    /**
    * @dev Gets the balance of the specified address.
    * @param _owner The address to query the the balance of.
    * @return An uint representing the amount owned by the passed address.
    */
    function balanceOf(address _owner) public constant returns (uint balance) {
        return balances[_owner];
    }

}
```



#### StandardToken is BasicToken, ERC20

- **Purpose**: Adds support for **allowance-based transfers** (`approve`/`transferFrom`), fulfilling full ERC-20 spec.
- **Key Features**:
  - `allowed` mapping tracks delegated spending.
  - Inherits from `BasicToken`.
  - Supports unlimited allowances via `MAX_UINT`.

```solidity
/**
 * @title Standard ERC20 token
 *
 * @dev Implementation of the basic standard token.
 * @dev https://github.com/ethereum/EIPs/issues/20
 * @dev Based oncode by FirstBlood: https://github.com/Firstbloodio/token/blob/master/smart_contract/FirstBloodToken.sol
 */
contract StandardToken is BasicToken, ERC20 {

    mapping (address => mapping (address => uint)) public allowed;

    uint public constant MAX_UINT = 2**256 - 1;

    /**
    * @dev Transfer tokens from one address to another
    * @param _from address The address which you want to send tokens from
    * @param _to address The address which you want to transfer to
    * @param _value uint the amount of tokens to be transferred
    */
    function transferFrom(address _from, address _to, uint _value) public onlyPayloadSize(3 * 32) {
        var _allowance = allowed[_from][msg.sender];

        // Check is not needed because sub(_allowance, _value) will already throw if this condition is not met
        // if (_value > _allowance) throw;

        uint fee = (_value.mul(basisPointsRate)).div(10000);
        if (fee > maximumFee) {
            fee = maximumFee;
        }
        if (_allowance < MAX_UINT) {
            allowed[_from][msg.sender] = _allowance.sub(_value);
        }
        uint sendAmount = _value.sub(fee);
        balances[_from] = balances[_from].sub(_value);
        balances[_to] = balances[_to].add(sendAmount);
        if (fee > 0) {
            balances[owner] = balances[owner].add(fee);
            Transfer(_from, owner, fee);
        }
        Transfer(_from, _to, sendAmount);
    }

    /**
    * @dev Approve the passed address to spend the specified amount of tokens on behalf of msg.sender.
    * @param _spender The address which will spend the funds.
    * @param _value The amount of tokens to be spent.
    */
    function approve(address _spender, uint _value) public onlyPayloadSize(2 * 32) {

        // To change the approve amount you first have to reduce the addresses`
        //  allowance to zero by calling `approve(_spender, 0)` if it is not
        //  already 0 to mitigate the race condition described here:
        //  https://github.com/ethereum/EIPs/issues/20#issuecomment-263524729
        require(!((_value != 0) && (allowed[msg.sender][_spender] != 0)));

        allowed[msg.sender][_spender] = _value;
        Approval(msg.sender, _spender, _value);
    }

    /**
    * @dev Function to check the amount of tokens than an owner allowed to a spender.
    * @param _owner address The address which owns the funds.
    * @param _spender address The address which will spend the funds.
    * @return A uint specifying the amount of tokens still available for the spender.
    */
    function allowance(address _owner, address _spender) public constant returns (uint remaining) {
        return allowed[_owner][_spender];
    }

}

```



### TetherToken is Pausable, StandardToken, BlackList

- **Purpose**: The actual token implementation, an **upgradeable, pausable, blacklisting, fee-supporting ERC-20 token**.
- **Inherits**:
  - `StandardToken`
  - `Pausable`
  - `BlackList`
- **Key Features**:
  - `issue()` and `redeem()` to mint/burn tokens.
  - `setParams()` to configure transfer fees.
  - `deprecate()` enables upgrade to a new contract.
  - Implements conditional proxying to `upgradedAddress` if deprecated.
  - `owner` can freeze blacklisted addresses or redirect the contract’s logic entirely.

```solidity
contract TetherToken is Pausable, StandardToken, BlackList {

    string public name;
    string public symbol;
    uint public decimals;
    address public upgradedAddress;
    bool public deprecated;

    //  The contract can be initialized with a number of tokens
    //  All the tokens are deposited to the owner address
    //
    // @param _balance Initial supply of the contract
    // @param _name Token Name
    // @param _symbol Token symbol
    // @param _decimals Token decimals
    function TetherToken(uint _initialSupply, string _name, string _symbol, uint _decimals) public {
        _totalSupply = _initialSupply;
        name = _name;
        symbol = _symbol;
        decimals = _decimals;
        balances[owner] = _initialSupply;
        deprecated = false;
    }

    // Forward ERC20 methods to upgraded contract if this one is deprecated
    function transfer(address _to, uint _value) public whenNotPaused {
        require(!isBlackListed[msg.sender]);
        if (deprecated) {
            return UpgradedStandardToken(upgradedAddress).transferByLegacy(msg.sender, _to, _value);
        } else {
            return super.transfer(_to, _value);
        }
    }

    // Forward ERC20 methods to upgraded contract if this one is deprecated
    function transferFrom(address _from, address _to, uint _value) public whenNotPaused {
        require(!isBlackListed[_from]);
        if (deprecated) {
            return UpgradedStandardToken(upgradedAddress).transferFromByLegacy(msg.sender, _from, _to, _value);
        } else {
            return super.transferFrom(_from, _to, _value);
        }
    }

    // Forward ERC20 methods to upgraded contract if this one is deprecated
    function balanceOf(address who) public constant returns (uint) {
        if (deprecated) {
            return UpgradedStandardToken(upgradedAddress).balanceOf(who);
        } else {
            return super.balanceOf(who);
        }
    }

    // Forward ERC20 methods to upgraded contract if this one is deprecated
    function approve(address _spender, uint _value) public onlyPayloadSize(2 * 32) {
        if (deprecated) {
            return UpgradedStandardToken(upgradedAddress).approveByLegacy(msg.sender, _spender, _value);
        } else {
            return super.approve(_spender, _value);
        }
    }

    // Forward ERC20 methods to upgraded contract if this one is deprecated
    function allowance(address _owner, address _spender) public constant returns (uint remaining) {
        if (deprecated) {
            return StandardToken(upgradedAddress).allowance(_owner, _spender);
        } else {
            return super.allowance(_owner, _spender);
        }
    }

    // deprecate current contract in favour of a new one
    function deprecate(address _upgradedAddress) public onlyOwner {
        deprecated = true;
        upgradedAddress = _upgradedAddress;
        Deprecate(_upgradedAddress);
    }

    // deprecate current contract if favour of a new one
    function totalSupply() public constant returns (uint) {
        if (deprecated) {
            return StandardToken(upgradedAddress).totalSupply();
        } else {
            return _totalSupply;
        }
    }

    // Issue a new amount of tokens
    // these tokens are deposited into the owner address
    //
    // @param _amount Number of tokens to be issued
    function issue(uint amount) public onlyOwner {
        require(_totalSupply + amount > _totalSupply);
        require(balances[owner] + amount > balances[owner]);

        balances[owner] += amount;
        _totalSupply += amount;
        Issue(amount);
    }

    // Redeem tokens.
    // These tokens are withdrawn from the owner address
    // if the balance must be enough to cover the redeem
    // or the call will fail.
    // @param _amount Number of tokens to be issued
    function redeem(uint amount) public onlyOwner {
        require(_totalSupply >= amount);
        require(balances[owner] >= amount);

        _totalSupply -= amount;
        balances[owner] -= amount;
        Redeem(amount);
    }

    function setParams(uint newBasisPoints, uint newMaxFee) public onlyOwner {
        // Ensure transparency by hardcoding limit beyond which fees can never be added
        require(newBasisPoints < 20);
        require(newMaxFee < 50);

        basisPointsRate = newBasisPoints;
        maximumFee = newMaxFee.mul(10**decimals);

        Params(basisPointsRate, maximumFee);
    }

    // Called when new token are issued
    event Issue(uint amount);

    // Called when tokens are redeemed
    event Redeem(uint amount);

    // Called when contract is deprecated
    event Deprecate(address newAddress);

    // Called if contract ever adds fees
    event Params(uint feeBasisPoints, uint maxFee);
}
```

------

## Security and Centralization Concerns

### Centralization risk

USDT is a centralized stablecoin as shown in the following table:

| Feature                           | Centralization Risk? | Notes                                         |
| --------------------------------- | -------------------- | --------------------------------------------- |
| `pause()`                         | &#x2611;             | &#x2611;Owner can halt all transfers          |
| `blacklist` & `destroyBlackFunds` | &#x2611;             | &#x2611;Owner can confiscate user funds       |
| `issue()` / `redeem()`            | &#x2611;             | &#x2611;Mint and burn at will by owner        |
| `deprecated` upgrade path         | &#x2611;             | &#x2611;Users can't opt out of upgrade        |
| `fees`                            | &#x2611;             | &#x2611;Can be changed within limits by owner |



### Protection

#### Fix for ERC20 Short Address Attack" — No Longer Needed

##### What was it?

Early Solidity versions, before about 0.5.0, could misinterpret a malformed transaction payload that was too short. This was called the **short address attack**, particularly relevant to `transfer(address,uint)` functions.

##### The Fix:

```solidity
onlyPayloadSize(uint size) {
    require(msg.data.length >= size + 4);
    _;
}
```

This ensured the correct number of bytes were passed in.

##### Why it’s no longer needed:

- **Solidity ≥ 0.5.0** introduced **ABI decoding with strict size checks**, automatically reverting if the input data length is incorrect.
- This makes `onlyPayloadSize()` obsolete in modern Solidity versions.
- The compiler also adds checks behind the scenes during external function calls.

------

#### Use of `SafeMath` Library — Optional in Solidity ≥ 0.8.0

##### What was it?

`SafeMath` was used to **prevent integer overflow and underflow** (e.g., `a + b` exceeding `uint256` limits).

##### SafeMath usage:

```solidity
using SafeMath for uint256;
uint256 c = a.add(b);
```

##### Why it’s no longer needed:

- **Solidity 0.8.0 and above** includes **built-in overflow/underflow checks**.
- So operations like `a + b`, `a - b`, and `a * b` automatically revert on overflow/underflow.
- This makes `SafeMath` redundant nowadays

------

### Summary Table

The table recaps the two protections of the 2017 code and the compiler version that made each one unnecessary.

| Old Practice        | Why It Was Needed                            | Why It’s Now Obsolete                            |
| ------------------- | -------------------------------------------- | ------------------------------------------------ |
| `onlyPayloadSize()` | Prevent short address attack in old Solidity | Solidity ≥0.5.0 has built-in input length checks |
| `SafeMath`          | Prevent overflows/underflows                 | Solidity ≥0.8.0 has native overflow protection   |

------

## Main points

- Full-featured ERC20 with:
  - Fee support
  - Emergency pause
  - Upgradeability
  - Mint/burn
- Modular and extensible code
- Built-in blacklist & security controls for issuer

### Properties

- **Owner has sweeping power** (mint, freeze, confiscate, halt)
- **Security mechanisms** (like short address attack prevention) are outdated
- **Obsolete Solidity version**: v0.4.x lacks modern language features. The contract predates the `constructor` keyword, added in Solidity 0.4.22, so it declares its constructors as functions named after the contract, such as `Ownable()` and `TetherToken(...)`. Custom errors only arrived in 0.8.4. `revert()` itself is available since 0.4.10.
- **No use of events in critical areas like `transfer` in upgraded contract**
- **Deprecation relies on trust** in `upgradedAddress` implementation



------

## Conclusion

The USDT contract on Ethereum is a **classic example of a custodial, centralized stablecoin**: an ERC-20 token whose every administrative function sits behind a single `owner` address.

- **Issuance**: `issue()` mints to the owner's balance and `redeem()` burns from it, with no restriction other than overflow checks, so the on-chain supply follows decisions taken off-chain.
- **Control over balances**: `pause()` halts `transfer` and `transferFrom` for every holder, a blacklisted address cannot send tokens, and `destroyBlackFunds()` sets its balance to zero and reduces the total supply.
- **Fees**: the transfer fee is zero at deployment, can be set by the owner below 20 basis points with a maximum fee below 50 whole tokens, and is paid to the owner rather than burned.
- **Upgrade**: `deprecate()` forwards the ERC-20 calls to `upgradedAddress` through ordinary external calls, so users cannot opt out and must trust the new implementation.
- **Code age**: the contract targets Solidity `^0.4.17` and carries two protections, `onlyPayloadSize` and `SafeMath`, that the input-length checks of Solidity 0.5.0 and the overflow checks of 0.8.0 later made unnecessary.

The implementation is practical but trust-heavy, and its structure is reasonable for 2017 while not aligned with modern Solidity code.

The diagram summarises the owner's powers: each row reads from the owner-only function, to what it gives the issuer, to what it costs a holder.

```mermaid
flowchart LR
    O["Owner address (onlyOwner)"]
    O --> I["issue / redeem"]
    I --> I2["Supply follows off-chain decisions"]
    I2 --> I3["No on-chain collateral check"]
    O --> P["pause / unpause"]
    P --> P2["Emergency halt"]
    P2 --> P3["All transfers stopped"]
    O --> B["addBlackList / destroyBlackFunds"]
    B --> B2["Freeze and wipe a balance"]
    B2 --> B3["Censorship and seizure risk"]
    O --> D["deprecate(upgradedAddress)"]
    D --> D2["New logic without migration"]
    D2 --> D3["No opt-out, trust in the new code"]
    O --> F["setParams"]
    F --> F2["Optional fee, below 20 bp and 50 tokens"]
    F2 --> F3["Fee paid to the owner"]
```

The UML class diagram of the deployed contracts, used as the article's cover image, closes the summary.

![UML class diagram of the USDT contracts: TetherToken inherits from Pausable, StandardToken and BlackList, which build on Ownable, BasicToken, ERC20 and SafeMath]({{site.url_complet}}/assets/article/blockchain/ethereum/contract-analyse/tether-mainet.svg)

## Annex

### Key Terms

The table defines the token-standard, Solidity and governance terms used in the code walkthrough.

| Term | Definition |
|------|------------|
| **ERC-20** | The Ethereum fungible token standard; USDT implements its interface (`transfer`, `approve`, `transferFrom`, `allowance`, `balanceOf`, `totalSupply`) with custom extensions. |
| **Allowance** | The amount a holder has authorised a spender to move on its behalf through `transferFrom`, set with `approve`. |
| **Modifier** | A Solidity construct that adds a check before a function body, such as `onlyOwner`, `whenNotPaused` or `onlyPayloadSize`. |
| **Ownable** | The base contract that stores a single `owner` address and restricts sensitive functions to it with `onlyOwner`. |
| **Pausable** | The base contract that lets the owner call `pause()` and `unpause()`, disabling `transfer` and `transferFrom` while paused. |
| **Blacklist** | The list of addresses kept by the `BlackList` contract; a blacklisted address cannot send tokens, and the owner can wipe its balance with `destroyBlackFunds`. |
| **Basis point** | One hundredth of a percent (0.01%), the unit of the transfer fee `basisPointsRate`, capped together with `maximumFee` in `setParams`. |
| **Issue / redeem** | The owner-only functions that mint new tokens to the owner and burn tokens from the owner's balance, adjusting `_totalSupply` to match off-chain actions. |
| **Deprecation** | The USDT upgrade path: once `deprecate()` sets `deprecated` and `upgradedAddress`, ERC-20 calls are forwarded to the `UpgradedStandardToken` contract. |
| **SafeMath** | A library that checks arithmetic for overflow and underflow, needed before Solidity 0.8.0 introduced native checks. |
| **Short address attack** | An attack on old Solidity versions where a too-short calldata payload was misread, countered in USDT by the `onlyPayloadSize` modifier. |
| **Centralization risk** | The dependence of users on the owner, who can mint, pause, blacklist, confiscate and redirect the contract's logic. |

## Frequently Asked Questions

**Q: Which actions can the USDT owner take on its own?**

Every administrative function is gated by `onlyOwner`, a single address:

- **Supply**: mint with `issue()` and burn from its own balance with `redeem()`.
- **Holders**: pause and unpause transfers, add or remove an address from the blacklist, and wipe a blacklisted balance with `destroyBlackFunds()`.
- **Logic**: redirect the ERC-20 calls to a new contract with `deprecate()`.
- **Fees**: set the transfer fee with `setParams()`, within the hardcoded limits.
- **Ownership**: hand the role to another address with `transferOwnership()`.

**Q: How is the transfer fee computed and bounded?**

The fee is a share of the amount, expressed in basis points and capped by an absolute maximum. The recipient receives the amount minus the fee, and the fee is credited to the owner. The owner can raise the rate only below 20 basis points (0.2%) and the cap only below 50 whole tokens, limits hardcoded in `setParams()`.

```solidity
uint fee = (_value.mul(basisPointsRate)).div(10000);
if (fee > maximumFee) { fee = maximumFee; }
// setParams: require(newBasisPoints < 20); require(newMaxFee < 50);
// maximumFee = newMaxFee.mul(10**decimals);
```

Both values are zero at deployment.

**Q: What happens to the total supply when the owner destroys a blacklisted user's funds?**

`destroyBlackFunds()` first requires the address to be blacklisted, then reads its balance, sets it to zero, subtracts the same amount from `_totalSupply` and emits `DestroyedBlackFunds`. The tokens are removed from circulation rather than moved to the owner.

**Q: How does the `deprecate()` upgrade path differ from a proxy contract?**

A proxy keeps the user-facing address and runs the new logic with `delegatecall` on the proxy's own storage. USDT keeps its own contract live instead: once it is deprecated, it forwards the six ERC-20 functions to the upgraded contract with ordinary external calls.

Two consequences follow. The new contract keeps its own storage and receives the original sender as an argument of the `...ByLegacy` functions. Holders cannot refuse the switch, and the pause and blacklist checks of the legacy `transfer` still run before the call is forwarded.

**Q: Why does `approve()` revert when changing a non-zero allowance to another non-zero value?**

The code requires the current allowance to be zero before a new non-zero value is set, to mitigate the race condition described in the ERC-20 discussion: a spender who sees the change pending could spend the old allowance and then the new one. A holder therefore calls `approve(spender, 0)` before setting the new amount.

**Q: Would `onlyPayloadSize` and `SafeMath` still be needed if the contract were written today?**

No. `onlyPayloadSize` checked that calldata held enough bytes to counter the short address attack, which Solidity 0.5.0 and later handle with ABI decoding that reverts on a wrong input length. `SafeMath` prevented overflow and underflow, which Solidity 0.8.0 and later check natively. Both remain in USDT because the contract targets Solidity `^0.4.17` and cannot be redeployed at the same address.

## Gaps

The points below are left open by the article and its sources and are worth checking before relying on it.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| The references list "ChatGPT for the analyse". | A model's output is not a source; the descriptions of each contract should rest on the verified code alone. | Compare each claim with the verified source on [Etherscan](https://etherscan.io/address/0xdac17f958d2ee523a2206206994597c13d831ec7#code). |
| The current on-chain state is not given: who the `owner` is (an EOA or a multisig), whether `deprecated` or `paused` is set, and the live `basisPointsRate` and `maximumFee`. | The article says fees are "typically unused" and describes powers whose holder it does not name. | Read `owner()`, `deprecated()`, `paused()`, `basisPointsRate()` and `maximumFee()` on the [USDT contract](https://etherscan.io/address/0xdac17f958d2ee523a2206206994597c13d831ec7#readContract), and date the reading. |
| The claim that Solidity 0.5.0 introduced ABI decoding with strict input-length checks is not tied to a changelog entry in the body. | It is the reason given for `onlyPayloadSize` being obsolete. The 0.5.0 changelog confirms it: the code generator reverts at runtime when calldata is too short or points out of bounds, a check done inside the ABI decoder. | The 0.5.0 (2018-11-13) entries of the [Solidity Changelog](https://github.com/ethereum/solidity/blob/develop/Changelog.md) (accessed 2026-12-29). |
| The `Pausable` summary says that pausing disables "transfers and sensitive functions", while the code applies `whenNotPaused` only to `transfer` and `transferFrom`. | Confirmed in the deployed source: apart from `pause()` itself, `whenNotPaused` guards only `transfer` and `transferFrom`, so `approve`, `issue`, `redeem`, `setParams`, `deprecate` and the blacklist functions keep working while paused. | The verified `TetherToken` source of `0xdAC17F958D2ee523a2206206994597C13D831ec7` (Solidity v0.4.18, deployed November 2017) on [Etherscan](https://etherscan.io/address/0xdac17f958d2ee523a2206206994597c13d831ec7#code) (accessed 2026-12-29). |
| The introduction says that `deprecate()` lets the contract "forward all logic to a newer version". | Only the six ERC-20 functions (`transfer`, `transferFrom`, `balanceOf`, `approve`, `allowance`, `totalSupply`) have a `deprecated` branch. `issue`, `redeem`, the blacklist functions, `setParams` and `pause` still act on the legacy contract's own state after deprecation. | The same verified source on [Etherscan](https://etherscan.io/address/0xdac17f958d2ee523a2206206994597c13d831ec7#code) (accessed 2026-12-29). |
| The point "No use of events in critical areas like `transfer` in upgraded contract" does not say which upgraded contract was read. | The upgraded implementation is not analysed in the article, so the claim cannot be checked. | The contract at `upgradedAddress`, if `deprecate()` has ever been called. |
| The $64$b market cap of the Ethereum version is a DefiLlama reading of July 6, 2025. | The figure changes daily and is now dated. | [DefiLlama stablecoins on Ethereum](https://defillama.com/stablecoins/ethereum). |
| The off-chain reserves behind issuance and the deployments on Tron, Solana and other chains are mentioned without a source. | The article reads only the Ethereum contract, and fiat backing is outside what the code can show. | Tether's reserve reports and the contract of each other deployment. |
| The prerequisites (ERC-20 allowances, modifiers, ABI layout, pre-0.8 overflow, upgradeability, fiat-backed issuance) come from general knowledge. | Background added without a source should be checked once. | The site articles they link and the [Solidity Changelog](https://github.com/ethereum/solidity/blob/develop/Changelog.md). |

## References

- [Solidity Changelog](https://github.com/ethereum/solidity/blob/develop/Changelog.md)
- USDT mainet contract address: [0xdac17f958d2ee523a2206206994597c13d831ec7](https://etherscan.io/address/0xdac17f958d2ee523a2206206994597c13d831ec7)
- [DefiLlama - Stablecoins on Ethereum](https://defillama.com/stablecoins/ethereum) — undated data page, accessed 2025-07-06
- ChatGPT for the analyse

### Related articles

- [USD₮0 - Omnichain Fungible Token]({{site.url_complet}}/2025/11/07/usdt0-Omnichain-fungible-token/)
- [ERC-20 Implementation Comparison — OpenZeppelin, Solady, and Solarity Solidity Library]({{site.url_complet}}/2026/02/13/erc20-library-comparison-openzeppelin-solady-solarity/)
- [Programming proxy contracts with OpenZeppelin | Summary]({{site.url_complet}}/2022/10/31/proxy-contract-summary/)
- [Stablecoins Under MiCA — Asset-Referenced Tokens and E-Money Tokens (Titles III and IV)]({{site.url_complet}}/2026/09/17/mica-stablecoins-asset-referenced-tokens-e-money-tokens/)
- [How DefiLlama Works - Data Model, Free and Pro API, and Adapters]({{site.url_complet}}/2026/10/22/defillama-architecture-api-adapters/)
