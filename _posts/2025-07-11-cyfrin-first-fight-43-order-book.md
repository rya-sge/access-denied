---
layout: post
title: "Cyfrin First Fight 43 - Order Book"
date: 2025-07-11
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: solidity blockchain
tags: ctf cyfrin first-fight
series: cyfrin-first-fight
description: "Cyfrin First Fight 43, Order Book: an on-chain order book selling ERC-20 tokens for USDC, with the reported findings on front-running and fee rounding."
image: /assets/article/blockchain/audit/2025-07-11-cyfrin-first-fight-43-order-book-mindmap.png
isMath: false
isMermaid: true
---

The OrderBook contract is a peer-to-peer trading system designed for ERC20 tokens like wETH, wBTC, and wSOL. Sellers can list tokens at their desired price in USDC, and buyers can fill them directly on-chain.

This article describes the [First Fight 43](https://codehawks.cyfrin.io/c/2025-07-orderbook) from Cyfrin.

The code is available on [GitHub](https://github.com/CodeHawks-Contests/2025-07-orderbook).

[TOC]

## What you need to know first

The findings below rely on the following mechanisms without developing them:

- **Mempool and transaction ordering.** A signed transaction waits in a public pool of pending transactions before a validator includes it in a block. Anyone can read that pool, and a transaction offering a higher gas price is usually included first, which is the basis of both front-running findings.
- **Front-running and MEV.** Front-running means placing a transaction before a pending one to profit from it; MEV (maximal extractable value) is the value that can be extracted by reordering, inserting or delaying transactions. See [CoW Protocol - Intent & MEV protection]({{site.url_complet}}/2024/11/21/cow-protocol-overview/) for one protocol built against it.
- **Slippage protection.** A function that acts on mutable state lets the caller pass the values they expect (a minimum output, a maximum price) and reverts if the state no longer matches. The valid submission below, H01 (no slippage protection), proposes this for `buyOrder`.
- **ERC-20 allowance and `transferFrom`.** A holder first calls `approve` to let a contract spend their tokens, and the contract then pulls them with `transferFrom`. The order book uses this to lock the seller's tokens and to collect the buyer's USDC.
- **`SafeERC20`.** An OpenZeppelin library whose `safeTransfer` and `safeTransferFrom` revert when a token call fails or returns `false`, including for tokens that return no value. See the [ERC-20 library comparison]({{site.url_complet}}/2026/02/13/erc20-library-comparison-openzeppelin-solady-solarity/).
- **Integer division and token decimals.** Solidity integer division truncates the remainder, so a small numerator divided by a larger constant gives zero. USDC uses 6 decimals, so prices are stored in its smallest unit (the low-severity finding calls it "wei"), and that is the unit in which the fee rounds down.
- **Time-lock and commit-reveal.** A time-lock forces a delay between requesting an action and executing it; commit-reveal first publishes a hash of an action and only later the action itself. Both are proposed as defences against front-running in the missed submission.
- **Foundry tests.** The proofs of concept are [Foundry](https://getfoundry.sh/) tests in Solidity, where cheatcodes such as `vm.prank` and `vm.startPrank` make the next calls come from a chosen address and `makeAddr` derives a labelled test address.

## Description

- About the Project

  - **OrderBook.sol:**
  
    The `OrderBook` contract is a peer-to-peer trading system designed for `ERC20` tokens like `wETH`, `wBTC`, and `wSOL`. Sellers can list tokens at their desired price in `USDC`, and buyers can fill them directly on-chain.

    The flow is simple:

    - Sellers lock their tokens and list an order with a price and deadline
    - Buyers purchase tokens by paying the listed `USDc` amount
    - if the order isn't filled before the deadline, sellers can cancel and retrieve their tokens
  
    All orders are tracked using a unique `orderId`, and sellers retain full control over their listings until filled or expired.
  
    Token transfers use `SafeERC20` to ensure secure movement of funds, and the system enforces a strict set of violation rules to prevent misuse.
  
    The contract also supports:
  
    - Amending orders (e.g. changing price or amount)
    - Canceling active or expired orders
    - Emergency withdrawals by the owner (for non-core tokens only)
    - human-readable order info using `getOrderDetailsString`
  
  - **Features:**
  
    - Fixed-price order creation for selected `ERC20` tokens
    - Secure and gas-efficient architecture
    - Deadline enforcement to prevent stale listings
  
  - **Resources:**
  
    [Order Book](https://www.investopedia.com/terms/o/order-book.asp)
  



## All submissions

### High Risk Findings

H-01. Mitigating Front-Running Vulnerabilities in DeFi[Selected submission](https://codehawks.cyfrin.io/c/2025-07-orderbook/s/cmcnw6vpp0003l804yibbftp7) by [hemantcode](https://profiles.cyfrin.io/u/hemantcode)

H-02. Buy orders can be front-run and edited before being confirmed causing users a loss of funds[Selected submission](https://codehawks.cyfrin.io/c/2025-07-orderbook/s/cmcrv7i1s0003k004m8jix77f) by [chaos304](https://profiles.cyfrin.io/u/chaos304)

### Low Risk Findings

L-01. Protocol Suffers Potential Revenue Leakage due to Precision Loss in Fee Calculation[Selected submission](https://codehawks.cyfrin.io/c/2025-07-orderbook/s/cmcugsp0a0005js041oovkzyb) by [hosam](https://profiles.cyfrin.io/u/hosam)

L-02. Expired Orders Not Cancellable by Anyone (Design Flaw)[Selected submission](https://codehawks.cyfrin.io/c/2025-07-orderbook/s/cmcnfrkpt0003k004fqkue7ho) by [ishwar](https://profiles.cyfrin.io/u/ishwar)

L-03. Missing Event Indexing + Poor dApp Integration[Selected submission](https://codehawks.cyfrin.io/c/2025-07-orderbook/s/cmcnqazui000bk704ae5plij1) by [blee](https://profiles.cyfrin.io/u/blee)

L-04. Inconsistent Order State Management - Expired Orders Remain Active[Selected submission](https://codehawks.cyfrin.io/c/2025-07-orderbook/s/cmco9ekjb0009js046a8fj0fx) by [robertnvt](https://profiles.cyfrin.io/u/robertnvt)

L-05. No Token Transfer Check in emergencyWithdrawERC20[Selected submission](https://codehawks.cyfrin.io/c/2025-07-orderbook/s/cmcpcg9wb0005l504qtguxqka) by [evmninja](https://profiles.cyfrin.io/u/evmninja)

---

## Valid submissions

### H01-No slippage protection in buyOrder

#### Root   + Impact



#### Description

- In normal operation, a buyer reads an order's `amountToSell` and `priceInUSDC` off-chain, and expects to buy that exact amount of tokens at that price.
- However, the seller can call `amendSellOrder()` before `buyOrder()` is executed, modifying `amountToSell` or `priceInUSDC` without buyer consent. This creates a **slippage risk**, where the buyer may overpay or receive fewer tokens than expected.



```solidity
function buyOrder(uint256 _orderId) public {
        Order storage order = orders[_orderId];
        // Validation checks
        if (order.seller == address(0)) revert OrderNotFound();
        if (!order.isActive) revert OrderNotActive();
        if (block.timestamp >= order.deadlineTimestamp) revert OrderExpired();

        order.isActive = false;
        // @> use of priceInUSDC
        uint256 protocolFee = (order.priceInUSDC * FEE) / PRECISION;
        //  @> use of priceInUSDC
        uint256 sellerReceives = order.priceInUSDC - protocolFee;

        iUSDC.safeTransferFrom(msg.sender, address(this), protocolFee);
		iUSDC.safeTransferFrom(msg.sender, order.seller, sellerReceives);
        //  @>  use of order.amountToSell
        IERC20(order.tokenToSell).safeTransfer(msg.sender, order.amountToSell);

        totalFees += protocolFee;

        emit OrderFilled(_orderId, msg.sender, order.seller);
        }
```



#### Risk

**Likelihood**:

- Sellers can amend their orders at any time before a buyer fills it.
- Buyers relying on off-chain reads cannot guarantee the state hasn’t changed by the time their transaction is mined.

**Impact**:

- Buyer receives fewer tokens than expected, losing value.
- Buyer pays more USDC than intended, enabling a **griefing or front-running** scenario.

#### Proof of Concept

1. The user sees the order in the website UI, for example "500 wETH against 1000 USDC".
2. The user submits the transaction on-chain through the UI.
3. While the transaction is in the mempool, the seller changes the amount, for example to "1 wETH against 1000 USDC".
4. When a validator includes the first transaction, the amount in wETH is now 1. As a result, the user pays 1000 USDC for only 1 wETH.



#### Recommended Mitigation

Add two supplementary parameters in the function buyOrder: **uint256 expectedAmountToSell, uint256 expectedPriceInUSDC.**

In the function, check that their values match the values inside the order, otherwise revert.

```diff
+ error SlippageOnAmount();
+ error SlippageOnPrice();

- function buyOrder(uint256 _orderId) public {
+ function buyOrder(uint256 _orderId,
+     uint256 expectedAmountToSell, uint256 expectedPriceInUSDC) public {
      if (!order.isActive) revert OrderNotActive();
+     if (order.amountToSell != expectedAmountToSell) revert SlippageOnAmount();
+     if (order.priceInUSDC != expectedPriceInUSDC) revert SlippageOnPrice();
      // rest of the code
```



---



## Missed submissions

### Mitigating Front-Running Vulnerabilities in DeFi

#### Root + Impact

#### Description

- Describe the normal behavior in one or more sentences -

  Attackers can exploit the public mempool to front-run amendSellOrder or cancelSellOrder transactions by submitting buyOrder transactions with higher gas prices, buying assets at outdated prices or before cancellation.
  This undermines the seller’s ability to update or cancel orders reliably.

- **Root Cause**:

  Blockchain transactions are visible in the public mempool before confirmation, allowing attackers to observe and outpace **amendSellOrder or cancelSellOrder calls**.
  The contract lacks mechanisms like time-locks or commit-reveal to obscure or delay these actions.

- Explain the specific issue or problem in one or more sentences

// Root cause in the codebase with @> marks to highlight the relevant section

#### Risk

**Likelihood**:

- Reason 1 - High likelihood due to easy mempool monitoring, automated MEV bots, and strong financial incentives in volatile markets.
- Reason 2 - No built-in protections make successful front-running attacks highly probable.

**Impact**:

- Impact 1 - Sellers face financial losses by selling at unintended prices or losing assets they meant to cancel, potentially in the thousands of USDC.
- Impact 2 - User trust and platform reputation suffer, risking reduced adoption and market inefficiency.



#### Recommended Mitigation -



Use time lock mechanism

//updated code 

```
//updated code 
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {SafeERC20} from "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";
import {Ownable} from "@openzeppelin/contracts/access/Ownable.sol";
import {Strings} from "@openzeppelin/contracts/utils/Strings.sol";

contract OrderBook is Ownable {
    using SafeERC20 for IERC20;
    using Strings for uint256;

    struct Order {
        uint256 id;
        address seller;
        address tokenToSell;
        uint256 amountToSell;
        uint256 priceInUSDC;
        uint256 deadlineTimestamp;
        bool isActive;
    }

    // --- New State Variables for Time-Lock ---
    struct PendingAmendment {
        uint256 newAmountToSell;
        uint256 newPriceInUSDC;
        uint256 newDeadlineTimestamp;
        uint256 requestTimestamp;
    }
    mapping(uint256 => PendingAmendment) public pendingAmendments;
    mapping(uint256 => uint256) public pendingCancellations;
    uint256 public constant TIME_LOCK_DELAY = 60; // 60 seconds delay

    // --- Existing State Variables (unchanged) ---
    uint256 public constant MAX_DEADLINE_DURATION = 3 days;
    uint256 public constant FEE = 3;
    uint256 public constant PRECISION = 100;
    IERC20 public immutable iWETH;
    IERC20 public immutable iWBTC;
    IERC20 public immutable iWSOL;
    IERC20 public immutable iUSDC;
    mapping(address => bool) public allowedSellToken;
    mapping(uint256 => Order) public orders;
    uint256 private _nextOrderId;
    uint256 public totalFees;

    // --- Existing Events (unchanged) ---
    event OrderCreated(uint256 indexed orderId, address indexed seller, address indexed tokenToSell, uint256 amountToSell, uint256 priceInUSDC, uint256 deadlineTimestamp);
    event OrderAmended(uint256 indexed orderId, uint256 newAmountToSell, uint256 newPriceInUSDC, uint256 newDeadlineTimestamp);
    event OrderCancelled(uint256 indexed orderId, address indexed seller);
    event OrderFilled(uint256 indexed orderId, address indexed buyer, address indexed seller);
    event TokenAllowed(address indexed token, bool indexed status);
    event EmergencyWithdrawal(address indexed token, uint256 indexed amount, address indexed receiver);
    event FeesWithdrawn(address indexed receiver);

    // --- New Events for Time-Lock ---
    event AmendmentRequested(uint256 indexed orderId, uint256 newAmountToSell, uint256 newPriceInUSDC, uint256 newDeadlineTimestamp, uint256 requestTimestamp);
    event CancellationRequested(uint256 indexed orderId, uint256 requestTimestamp);

    // --- Existing Errors (unchanged) ---
    error OrderNotFound();
    error NotOrderSeller();
    error OrderNotActive();
    error OrderExpired();
    error OrderAlreadyInactive();
    error InvalidToken();
    error InvalidAmount();
    error InvalidPrice();
    error InvalidDeadline();
    error InvalidAddress();

    // --- New Error for Time-Lock ---
    error TimeLockNotElapsed();

    // --- Constructor (unchanged) ---
    constructor(address _weth, address _wbtc, address _wsol, address _usdc, address _owner) Ownable(_owner) {
        if (_weth == address(0) || _wbtc == address(0) || _wsol == address(0) || _usdc == address(0)) revert InvalidToken();
        if (_owner == address(0)) revert InvalidAddress();
        iWETH = IERC20(_weth);
        allowedSellToken[_weth] = true;
        iWBTC = IERC20(_wbtc);
        allowedSellToken[_wbtc] = true;
        iWSOL = IERC20(_wsol);
        allowedSellToken[_wsol] = true;
        iUSDC = IERC20(_usdc);
        _nextOrderId = 1;
    }

    // --- Modified amendSellOrder: Split into Request and Confirm ---
    function requestAmendSellOrder(
        uint256 _orderId,
        uint256 _newAmountToSell,
        uint256 _newPriceInUSDC,
        uint256 _newDeadlineDuration
    ) external {
        Order storage order = orders[_orderId];
        if (order.seller == address(0)) revert OrderNotFound();
        if (order.seller != msg.sender) revert NotOrderSeller();
        if (!order.isActive) revert OrderAlreadyInactive();
        if (block.timestamp >= order.deadlineTimestamp) revert OrderExpired();
        if (_newAmountToSell == 0) revert InvalidAmount();
        if (_newPriceInUSDC == 0) revert InvalidPrice();
        if (_newDeadlineDuration == 0 || _newDeadlineDuration > MAX_DEADLINE_DURATION) revert InvalidDeadline();

        uint256 newDeadlineTimestamp = block.timestamp + _newDeadlineDuration;
        pendingAmendments[_orderId] = PendingAmendment({
            newAmountToSell: _newAmountToSell,
            newPriceInUSDC: _newPriceInUSDC,
            newDeadlineTimestamp: newDeadlineTimestamp,
            requestTimestamp: block.timestamp
        });

        emit AmendmentRequested(_orderId, _newAmountToSell, _newPriceInUSDC, newDeadlineTimestamp, block.timestamp);
    }

    function confirmAmendSellOrder(uint256 _orderId) external {
        Order storage order = orders[_orderId];
        PendingAmendment memory amendment = pendingAmendments[_orderId];
        if (order.seller == address(0)) revert OrderNotFound();
        if (order.seller != msg.sender) revert NotOrderSeller();
        if (amendment.requestTimestamp == 0) revert("No pending amendment");
        if (block.timestamp < amendment.requestTimestamp + TIME_LOCK_DELAY) revert TimeLockNotElapsed();
        if (!order.isActive) revert OrderAlreadyInactive();
        if (block.timestamp >= order.deadlineTimestamp) revert OrderExpired();

        IERC20 token = IERC20(order.tokenToSell);
        if (amendment.newAmountToSell > order.amountToSell) {
            uint256 diff = amendment.newAmountToSell - order.amountToSell;
            token.safeTransferFrom(msg.sender, address(this), diff);
        } else if (amendment.newAmountToSell < order.amountToSell) {
            uint256 diff = order.amountToSell - amendment.newAmountToSell;
            token.safeTransfer(order.seller, diff);
        }

        order.amountToSell = amendment.newAmountToSell;
        order.priceInUSDC = amendment.newPriceInUSDC;
        order.deadlineTimestamp = amendment.newDeadlineTimestamp;

        // Clear pending amendment
        delete pendingAmendments[_orderId];

        emit OrderAmended(_orderId, amendment.newAmountToSell, amendment.newPriceInUSDC, amendment.newDeadlineTimestamp);
    }

    // --- Modified cancelSellOrder: Split into Request and Confirm ---
    function requestCancelSellOrder(uint256 _orderId) external {
        Order storage order = orders[_orderId];
        if (order.seller == address(0)) revert OrderNotFound();
        if (order.seller != msg.sender) revert NotOrderSeller();
        if (!order.isActive) revert OrderAlreadyInactive();
        pendingCancellations[_orderId] = block.timestamp;

        emit CancellationRequested(_orderId, block.timestamp);
    }

    function confirmCancelSellOrder(uint256 _orderId) external {
        Order storage order = orders[_orderId];
        if (order.seller == address(0)) revert OrderNotFound();
        if (order.seller != msg.sender) revert NotOrderSeller();
        if (pendingCancellations[_orderId] == 0) revert("No pending cancellation");
        if (block.timestamp < pendingCancellations[_orderId] + TIME_LOCK_DELAY) revert TimeLockNotElapsed();
        if (!order.isActive) revert OrderAlreadyInactive();

        order.isActive = false;
        IERC20(order.tokenToSell).safeTransfer(order.seller, order.amountToSell);

        // Clear pending cancellation
        delete pendingCancellations[_orderId];

        emit OrderCancelled(_orderId, order.seller);
    }

    // --- Modified buyOrder to Prevent Buying Pending Orders ---
    function buyOrder(uint256 _orderId) public {
        Order storage order = orders[_orderId];
        if (order.seller == address(0)) revert OrderNotFound();
        if (!order.isActive) revert OrderNotActive();
        if (block.timestamp >= order.deadlineTimestamp) revert OrderExpired();
        // Check for pending amendment or cancellation
        if (pendingAmendments[_orderId].requestTimestamp != 0 || pendingCancellations[_orderId] != 0) {
            revert("Order has pending amendment or cancellation");
        }

        order.isActive = false;
        uint256 protocolFee = (order.priceInUSDC * FEE) / PRECISION;
        uint256 sellerReceives = order.priceInUSDC - protocolFee;

        iUSDC.safeTransferFrom(msg.sender, address(this), protocolFee);
        iUSDC.safeTransferFrom(msg.sender, order.seller, sellerReceives);
        IERC20(order.tokenToSell).safeTransfer(msg.sender, order.amountToSell);

        totalFees += protocolFee;

        emit OrderFilled(_orderId, msg.sender, order.seller);
    }

    // --- Other Functions (Unchanged) ---
    // Include createSellOrder, getOrder, getOrderDetailsString, setAllowedSellToken, emergencyWithdrawERC20, withdrawFees as in the original contract
}
```

### Low

#### List

- L-01. Protocol Suffers Potential Revenue Leakage due to Precision Loss in Fee Calculation[Selected submission](https://codehawks.cyfrin.io/c/2025-07-orderbook/s/cmcugsp0a0005js041oovkzyb) by [hosam](https://profiles.cyfrin.io/u/hosam)

- L-02. Expired Orders Not Cancellable by Anyone (Design Flaw)[Selected submission](https://codehawks.cyfrin.io/c/2025-07-orderbook/s/cmcnfrkpt0003k004fqkue7ho) by [ishwar](https://profiles.cyfrin.io/u/ishwar)

- L-03. Missing Event Indexing + Poor dApp Integration[Selected submission](https://codehawks.cyfrin.io/c/2025-07-orderbook/s/cmcnqazui000bk704ae5plij1) by [blee](https://profiles.cyfrin.io/u/blee)

- L-04. Inconsistent Order State Management - Expired Orders Remain Active[Selected submission](https://codehawks.cyfrin.io/c/2025-07-orderbook/s/cmco9ekjb0009js046a8fj0fx) by [robertnvt](https://profiles.cyfrin.io/u/robertnvt)

- L-05. No Token Transfer Check in emergencyWithdrawERC20





#### Protocol Suffers Potential Revenue Leakage due to Precision Loss in Fee Calculation

##### Summary

The protocol's fee calculation, which uses integer division with low precision (`/ 100`), creates a rounding error that can be exploited. For any trade priced at 33 wei of USDC or less, the calculated 3% fee rounds down to zero, allowing the trade to be processed fee-free. While the high gas cost of performing many small transactions makes a large-scale economic attack impractical today, this represents a fundamental design flaw that causes a **verifiable and permanent leakage of protocol revenue**. This flaw undermines the economic model and should be remediated as a matter of protocol robustness and best practice.

##### Finding Description

The `buyOrder` function calculates the protocol fee using the formula `(order.priceInUSDC * 3) / 100`. Due to Solidity's integer division, any result with a remainder is truncated. Consequently, if the numerator `(order.priceInUSDC * 3)` is less than `100`, the resulting `protocolFee` is `0`. This is true for any `priceInUSDC` value between 1 and 33.

```solidity
// src/OrderBook.sol:203

uint256 protocolFee = (order.priceInUSDC * FEE) / PRECISION; // FEE = 3, PRECISION = 100
```

This creates a scenario where users can intentionally price their orders just below the 34 wei threshold to avoid fees. Although a single such transaction has a negligible impact, it establishes a pattern of value leakage that is built into the protocol's core logic.

##### Impact

The primary impact is a **direct, albeit small, loss of protocol revenue on certain trades**. While the economic viability of a large-scale attack is questionable due to gas costs, the existence of this flaw has several negative consequences:

- **Protocol Value Leak:** The protocol fails to capture fees it is entitled to, creating a small but persistent drain on its treasury.
- **Design Flaw:** It demonstrates a weakness in the handling of financial calculations. In DeFi, even minor rounding errors can be aggregated or combined with other exploits to cause significant issues.
- **Future Risk:** A reduction in L2 gas fees or the introduction of new protocol features could potentially make this exploit more economically viable in the future.

##### Likelihood

**Medium.** From a technical standpoint, the flaw is easy to trigger. Any user can create a low-priced order. However, the economic incentive to do so at scale is currently low, which reduces the practical likelihood of a major exploit.

##### Proof of Concept

The following test demonstrates that an order priced at 33 wei of USDC results in zero fees being collected by the protocol, confirming the rounding vulnerability.

**Test File:** `test/FeeRoundingVulnerabilityV2.t.sol`

```solidity

// SPDX-License-Identifier: SEE LICENSE IN LICENSE
pragma solidity ^0.8.0;

import {Test, console2} from "forge-std/Test.sol";
import {OrderBook} from "../src/OrderBook.sol";
import {MockUSDC} from "./mocks/MockUSDC.sol";
import {MockWETH} from "./mocks/MockWETH.sol";

/**
 * @title Fee Rounding Vulnerability PoC
 * @notice Demonstrates how integer division in fee calculations leads to revenue loss for the protocol.
 */
contract FeeRoundingExploitTest is Test {
    OrderBook book;
    MockWETH weth;
    MockUSDC usdc;

    address owner = makeAddr("owner");
    address seller = makeAddr("seller");
    address buyer = makeAddr("buyer");

    function setUp() public {
        weth = new MockWETH(18);
        usdc = new MockUSDC(6);
        
        vm.prank(owner);
        book = new OrderBook(address(weth), address(weth), address(weth), address(usdc), owner);

        // Mint tokens to participants
        weth.mint(seller, 10e18); // 10 WETH for multiple orders
        usdc.mint(buyer, 1000e6); // 1000 USDC
    }

    /// @notice This test proves that a single order with a low price (e.g., 33 wei of USDC)
    ///         results in a calculated fee of zero, allowing a trade to occur fee-free.
    function test_PoC_SingleOrderFeeEvasion() public {
        // A price of 33 will result in a fee calculation of (33 * 3) / 100, which rounds down to 0.
        uint256 exploitablePrice = 33;
        
        // --- Execution ---
        vm.startPrank(seller);
        weth.approve(address(book), 1e18);
        uint256 orderId = book.createSellOrder(address(weth), 1e18, exploitablePrice, 1 days);
        vm.stopPrank();

        uint256 feesBefore = book.totalFees();
        assertEq(feesBefore, 0, "Initial fees should be zero");

        vm.startPrank(buyer);
        usdc.approve(address(book), exploitablePrice);
        book.buyOrder(orderId);
        vm.stopPrank();

        // --- Assertion ---
        uint256 feesAfter = book.totalFees();
        console2.log("Price per order:", exploitablePrice);
        console2.log("Protocol fees collected for this trade:", feesAfter - feesBefore);

        // The key assertion: The protocol failed to collect any fee for this transaction.
        assertEq(feesAfter, 0, "VULNERABILITY: Protocol should have collected a fee, but it rounded down to zero.");
    }

    /// @notice This test demonstrates how an attacker can exploit the rounding error repeatedly
    ///         by splitting a large sale into multiple small, fee-free orders, causing
    ///         a cumulative loss of revenue for the protocol.
    function test_PoC_CumulativeFeeLoss() public {
        uint256 numOrders = 20;
        uint256 exploitablePrice = 33; // This price results in a fee of 0
        
        // --- Execution ---
        for (uint256 i = 0; i < numOrders; i++) {
            vm.startPrank(seller);
            weth.approve(address(book), 1e17); // Sell 0.1 WETH per order
            uint256 orderId = book.createSellOrder(address(weth), 1e17, exploitablePrice, 1 days);
            vm.stopPrank();

            vm.startPrank(buyer);
            usdc.approve(address(book), exploitablePrice);
            book.buyOrder(orderId);
            vm.stopPrank();
        }

        // --- Assertion ---
        uint256 totalFeesCollected = book.totalFees();
        
        console2.log("Number of fee-free orders processed:", numOrders);
        console2.log("Total fees collected by protocol:", totalFeesCollected);

        // The key assertion: After 20 trades, the protocol has still earned nothing.
        assertEq(totalFeesCollected, 0, "VULNERABILITY: Protocol revenue remains zero after multiple trades due to rounding exploit.");
    }
}
```



**Successful Test Output:**

```text
[PASS] test_PoC_SingleOrderFeeEvasion()
Logs:
  Price per order: 33
  Protocol fees collected for this trade: 0
```

The successful test confirms that it is possible to execute a trade without paying any fees, validating the existence of the revenue leakage flaw.

##### Recommended Mitigation

The standard industry practice to prevent such rounding issues is to increase the precision of the calculation by using basis points (1 bp = 0.01%).

```diff
// src/OrderBook.sol
-    uint256 public constant FEE = 3; // 3%
-    uint256 public constant PRECISION = 100;
+    uint256 public constant FEE = 300; // 300 bps = 3.00%
+    uint256 public constant PRECISION = 10000; // Represents 100.00%
```

**Impact of the Fix:**
This change alone does not move the threshold: `(x * 300) / 10000` equals `(x * 3) / 100` for every `x`, so a price of 33 base units of USDC or less (`(33 * 300) / 10000 = 0`) still pays no fee, exactly as before. For a transaction of **1 USDC (1,000,000 base units)**, both formulas give the same fee:
`(1,000,000 * 300) / 10000 = 30,000` base units (or 0.03 USDC).
To close the leak, the fee must be rounded up (for example with OpenZeppelin `Math.mulDiv(price, FEE, PRECISION, Math.Rounding.Ceil)`) or the contract must enforce a minimum order price, so that every non-zero trade pays a non-zero fee.

## Conclusion

The Order Book contract sells whitelisted ERC-20 tokens (wETH, wBTC, wSOL) at a fixed USDC price, and the contest's findings come from two places, transaction ordering and the fee arithmetic:

- **Seller amends before the buy (valid submission H01).** `buyOrder` reads `amountToSell` and `priceInUSDC` from storage at execution time, so a seller who calls `amendSellOrder` while the buyer's transaction waits in the mempool can make the buyer pay the same USDC for fewer tokens. The fix adds `expectedAmountToSell` and `expectedPriceInUSDC` parameters and reverts when the order no longer matches them.
- **Buyer front-runs the seller (missed, H-01).** A buyer who sees `amendSellOrder` or `cancelSellOrder` in the public mempool can send `buyOrder` with a higher gas price and fill the order at the old price or before the cancellation. The proposed fix splits amendment and cancellation into a request and a confirmation separated by a 60-second time-lock, and makes `buyOrder` revert while either is pending.
- **Fee rounds to zero (missed, L-01).** The fee is `(priceInUSDC * 3) / 100`, so integer division gives a zero fee for any price from 1 to 33 base units of USDC. Switching to basis points (300 over 10,000) gives the same result for every price, so the leak closes only with a rounded-up fee or a minimum order price.
- **Other low findings (missed).** Expired orders that nobody else can cancel, missing event indexing, expired orders that stay active, and no token transfer check in `emergencyWithdrawERC20` are listed with their selected submissions but not developed in this article.

Both High findings rest on the same fact: the contract applies the order's current storage values, and neither party can bind the other to the values they saw when they signed.

The diagram summarises each finding as the missing check that leads to it, with the fix the submissions propose.

```mermaid
flowchart TD
    B["Buyer signs buyOrder after reading the order off-chain"] --> A{"Expected amount and price checked?"}
    A -- "no, seller amends first" --> F1["Buyer pays the same USDC for fewer tokens (valid H01)"]
    F1 --> M1["Fix: expectedAmountToSell and expectedPriceInUSDC"]
    S["Seller sends amendSellOrder or cancelSellOrder"] --> T{"Delay before the change applies?"}
    T -- "no, buyer front-runs with higher gas" --> F2["Order filled at the old price or before cancellation (missed H-01)"]
    F2 --> M2["Fix: request and confirm, 60 s time-lock, buyOrder reverts while pending"]
    P["buyOrder computes fee = price × 3 / 100"] --> R{"Price of 33 base units or less?"}
    R -- "yes, integer division" --> F3["Fee rounds to zero (missed L-01)"]
    F3 --> M3["Fix: round the fee up or set a minimum price"]
```

The mindmap below summarizes the article.

![Mindmap of First Fight 43 Order Book covering the project, the high and low findings, the valid slippage submission, the missed front-running issue, the mitigations and the MEV and price-protection themes]({{site.url_complet}}/assets/article/blockchain/audit/2025-07-11-cyfrin-first-fight-43-order-book-mindmap.png)

## Annex

### Key Terms

The table defines the trading, transaction-ordering and Solidity terms the findings rely on.

| Term | Definition |
|------|------------|
| **Order book** | A list of open buy and sell orders for an asset; here, an on-chain contract where sellers list ERC-20 tokens at a fixed USDC price and buyers fill them directly. |
| **Sell order** | An `Order` struct holding the seller, the token and amount to sell, the price in USDC, a deadline and an `isActive` flag, identified by a unique `orderId`. |
| **Mempool** | The public set of pending transactions waiting to be included in a block, readable by anyone, including bots and the seller. |
| **Front-running** | Getting a transaction executed before a pending one that was observed in the mempool, for example by paying a higher gas price. |
| **MEV (maximal extractable value)** | The value that can be captured by ordering, inserting or delaying transactions; automated MEV bots make the front-running finding likely. |
| **Slippage** | The difference between the terms a user saw when signing a transaction and the terms applied when it executes; here, a changed `amountToSell` or `priceInUSDC`. |
| **Slippage protection** | Extra parameters such as `expectedAmountToSell` and `expectedPriceInUSDC` that make `buyOrder` revert when the order no longer matches what the buyer saw. |
| **`amendSellOrder`** | The function that lets a seller change the amount, price or deadline of an active order, which a seller can call while a buyer's transaction is pending. |
| **`SafeERC20`** | OpenZeppelin's wrapper around ERC-20 calls that reverts on a failed transfer; the contract uses it for every token movement. |
| **Allowance** | The amount a holder lets a contract spend through `approve`; buyers approve the order book before `buyOrder` pulls their USDC. |
| **Protocol fee** | The 3% cut taken in `buyOrder`, computed as `(priceInUSDC * FEE) / PRECISION` and added to `totalFees`. |
| **Precision loss** | The truncation of Solidity integer division, which makes the fee zero for any price from 1 to 33 units of USDC. |
| **Basis point (bp)** | One hundredth of a percent (0.01%); the proposed fix expresses the fee as 300 bps over a precision of 10,000. |
| **Time-lock** | A mandatory delay between requesting an amendment and applying it, proposed in the missed submission through a `PendingAmendment` struct. |
| **Commit-reveal** | A two-step scheme that publishes a commitment to an action first and the action itself later, cited as a missing defence against front-running. |
| **Proof of Concept (PoC)** | A runnable test that demonstrates a finding; here, Foundry tests that show a trade at 33 units of USDC collecting zero fee. |

## Frequently Asked Questions

**Q: Which prices pay no protocol fee, and why?**

Any price from 1 to 33 base units of USDC. The fee is `(priceInUSDC * 3) / 100`, and Solidity integer division truncates the remainder: for a price of 33 the numerator is 99, which divided by 100 gives 0. With USDC's 6 decimals, 33 base units is 0.000033 USDC.

**Q: Why does reading the order off-chain before calling `buyOrder` not protect the buyer?**

`buyOrder` takes only the `orderId` and reads `amountToSell` and `priceInUSDC` from storage when the transaction executes, not when the buyer signed it. Between the two, the transaction waits in the public mempool, and the seller can call `amendSellOrder` and have it included first. The buyer then pays the listed USDC for whatever amount the order holds at that moment.

**Q: How does the proposed slippage protection work?**

The buyer passes the two values they read, `expectedAmountToSell` and `expectedPriceInUSDC`, as extra parameters of `buyOrder`. The function compares them with the stored order and reverts with `SlippageOnAmount` or `SlippageOnPrice` on a mismatch. An amended order therefore makes the buy fail instead of executing on new terms.

**Q: How does the time-lock in the missed submission address front-running of amendments and cancellations?**

It splits each action in two:

- `requestAmendSellOrder` and `requestCancelSellOrder` record the change and its timestamp;
- `confirmAmendSellOrder` and `confirmCancelSellOrder` apply it only after `TIME_LOCK_DELAY`, 60 seconds;
- `buyOrder` reverts while an amendment or a cancellation is pending for the order.

Once the request is included in a block, a buyer can no longer fill the order before the change applies. The request transaction itself still waits in the public mempool, so a buyer who sees it can send `buyOrder` with a higher gas price and fill the order before the request lands, as the Gaps section notes.

**Q: Why does moving the fee to basis points not fix the rounding finding on its own?**

`(x * 300) / 10000` equals `(x * 3) / 100` for every `x`, so the threshold does not move: a price of 33 base units still gives `(33 * 300) / 10000 = 0`. The higher precision only helps once the fee is rounded up, for example with OpenZeppelin `Math.mulDiv` and ceiling rounding, or once the contract enforces a minimum order price, so that every non-zero trade pays a non-zero fee.

**Q: What do the two High findings have in common?**

Both come from transaction ordering on a contract that applies the order's current storage values. In the valid submission the seller's `amendSellOrder` lands before the buyer's `buyOrder`; in the missed one the buyer's `buyOrder` lands before the seller's `amendSellOrder` or `cancelSellOrder`. The fixes take opposite routes: the first lets the buyer state the values they expect, the second delays the seller's change so that it is visible before it applies.

## Gaps

The points below are open in the article or in what it cites, and are worth checking before relying on it.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The low findings L-02 to L-05 are listed with their titles only. | Their root cause, impact and fix are not described, so the article covers one of the five low findings. | The selected submissions linked from the [First Fight 43 contest page](https://codehawks.cyfrin.io/c/2025-07-orderbook). |
| The article does not say which contest finding the valid submission H01 was grouped under; its scenario matches the title of H-02 ("Buy orders can be front-run and edited before being confirmed"), but that is an inference. | The valid submission and the contest's numbering use different labels for what may be the same issue. | The results on the [First Fight 43 contest page](https://codehawks.cyfrin.io/c/2025-07-orderbook). |
| The time-lock mitigation does not show what stops a `buyOrder` sent ahead of the `requestAmendSellOrder` or `requestCancelSellOrder` transaction itself, and the 60-second `TIME_LOCK_DELAY` comes without a justification. | If the request can still be front-run, the mitigation moves the race to the request step rather than removing it. | The full selected submission for H-01 on the [contest page](https://codehawks.cyfrin.io/c/2025-07-orderbook). |
| The missed submission keeps placeholder lines from the report template ("Describe the normal behavior…", "Root cause in the codebase with @> marks…") and states losses "potentially in the thousands of USDC" without a calculation. | The impact estimate has no support in the text. | The original submission text on the [contest page](https://codehawks.cyfrin.io/c/2025-07-orderbook). |
| The rounding fix names `Math.mulDiv(price, FEE, PRECISION, Math.Rounding.Ceil)`. OpenZeppelin's `Math.Rounding` enum has `Floor`, `Ceil`, `Trunc` and `Expand` in Contracts v5, and `Down`, `Up` and `Zero` in v4.7 to v4.9. The contest repository does not pin the library version, but its constructor passes the owner to `Ownable(_owner)`, a constructor argument that only v5's `Ownable` takes, so `Ceil` matches the project. | On v4 the suggested line would not compile. | `Math.sol` in [OpenZeppelin Contracts v5.0.2](https://github.com/OpenZeppelin/openzeppelin-contracts/blob/v5.0.2/contracts/utils/math/Math.sol) and [v4.9.6](https://github.com/OpenZeppelin/openzeppelin-contracts/blob/v4.9.6/contracts/utils/math/Math.sol); the constructor in `src/OrderBook.sol` of the [contest repository](https://github.com/CodeHawks-Contests/2025-07-orderbook). |
| The low finding cites `src/OrderBook.sol:203` without a commit; at the repository's latest commit `fdef247` (2025-06-29) that line is the fee computation `(order.priceInUSDC * FEE) / PRECISION`, with `FEE = 3` and `PRECISION = 100`. The proof of concept relies on `MockUSDC` and `MockWETH` helpers that are not shown, and only the first test's output is quoted. | The test setup cannot be checked from the article. | `src/OrderBook.sol` and the `test/mocks` folder in the [contest repository](https://github.com/CodeHawks-Contests/2025-07-orderbook). |
| The proof of concept of H01 is a narrative with illustrative amounts (500 wETH, then 1 wETH, for 1000 USDC), not a test. | The scenario is plausible from the code shown but not demonstrated. | A Foundry test against `OrderBook.sol` from the [contest repository](https://github.com/CodeHawks-Contests/2025-07-orderbook). |
| The prerequisites (mempool ordering, MEV, ERC-20 allowances, SafeERC20, time-lock and commit-reveal, Foundry cheatcodes) recall general knowledge rather than a cited source. | Background stated without a source should be checked once. | The [Foundry documentation](https://getfoundry.sh/) for the cheatcodes. |

## References

### Contest and code

- [Cyfrin CodeHawks, First Fight 43 Order Book contest page](https://codehawks.cyfrin.io/c/2025-07-orderbook)
- [CodeHawks-Contests/2025-07-orderbook](https://github.com/CodeHawks-Contests/2025-07-orderbook) on GitHub, undated repository, latest commit `fdef247` of 2025-06-29, accessed 2026-12-29
- OpenZeppelin, [`Math.sol` in Contracts v5.0.2](https://github.com/OpenZeppelin/openzeppelin-contracts/blob/v5.0.2/contracts/utils/math/Math.sol) and [in v4.9.6](https://github.com/OpenZeppelin/openzeppelin-contracts/blob/v4.9.6/contracts/utils/math/Math.sol), tagged releases, accessed 2026-12-29

### Background

- [Investopedia, Order Book](https://www.investopedia.com/terms/o/order-book.asp)
- [Foundry](https://getfoundry.sh/)

### Related articles

- [Hyperliquid's Onchain Order Book - Matching, Ordering, and How It Differs from a CEX and from GMX]({{site.url_complet}}/2026/09/02/hyperliquid-order-book-matching-engine/)
- [CoW Protocol - Intent & MEV protection]({{site.url_complet}}/2024/11/21/cow-protocol-overview/)
- [ERC-20 Implementation Comparison — OpenZeppelin, Solady, and Solarity Solidity Library]({{site.url_complet}}/2026/02/13/erc20-library-comparison-openzeppelin-solady-solarity/)
- [Three Launchpad Bugs from the Bio Protocol EVM Audits - Units, Donations and Partial Claims]({{site.url_complet}}/2026/09/22/bio-launchpad-evm-audit-findings/)
