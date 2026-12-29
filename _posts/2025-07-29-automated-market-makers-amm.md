---
layout: post
title: Automated Market Makers (AMMs) - Overview
date: 2025-07-29
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: defi blockchain ethereum
tags: automated-market-maker amm defi
description: "Automated Market Makers (AMMs) in DeFi: their history, the constant product and constant sum formulas, Bancor smart tokens, and their benefits and limits."
image: /assets/article/blockchain/defi/amm/2025-07-29-automated-market-makers-amm-mindmap.png
isMath: true
isMermaid: true
---

Automated Market Makers (AMMs) are a core component of decentralized finance (DeFi): they let users swap crypto assets without intermediaries. 

Unlike traditional order book-based exchanges, AMMs use mathematical formulas to determine the price of assets and facilitate liquidity. These formulas govern how users trade assets and earn rewards inside a liquidity pool. 

This article covers the most commonly used formulas in AMM design, their benefits, and their limitations.



[TOC]

## What you need to know first

The formulas below rely on a few market mechanisms that the article uses without developing them:

- **Order book and market maker.** A classic exchange matches buy and sell orders from an order book, and market makers keep quotes on both sides, earning the spread between the best bid and the best ask. The history section explains why this was expensive on-chain; see [Hyperliquid's Onchain Order Book]({{site.url_complet}}/2026/09/02/hyperliquid-order-book-matching-engine/) for an order book that runs on its own chain.
- **Liquidity pool and liquidity provider.** A liquidity pool is a contract holding reserves of two or more tokens that traders swap against. Liquidity providers deposit those reserves and earn the swap fees; every formula in this article describes how such a pool prices a trade.
- **Swap fee.** A pool keeps a fraction of each trade's input for its liquidity providers. In Uniswap V2 it is 0.3%, which is why the `swap` check uses balances "adjusted" for that fee.
- **Invariant.** A quantity that a trade must not decrease, such as $$x \cdot y$$ in a constant product pool. The contract accepts a swap only if the invariant computed on the new balances is at least the old one.
- **Slippage and price impact.** Price impact is the move in the pool's price caused by the trade itself; slippage is the gap between the price a trader expected and the price received. Each formula is compared on how much slippage it produces.
- **Arbitrage.** Buying an asset where it is cheap and selling it where it is expensive. Arbitrageurs bring a pool's price back to the market price, and a pool whose formula never moves its price can be drained by them.
- **Impermanent loss.** The shortfall of a liquidity position compared with simply holding the deposited tokens, caused by a change in their relative price. It is listed as the main limitation of the constant product model.

## Brief history

The original AMMs based on `constant product market makers` were envisioned in October 2016 by Ethereum founder Vitalik Buterin on a [reddit post](https://www.reddit.com/r/ethereum/comments/55m04x/lets_run_onchain_decentralized_exchanges_the_way/) to reduce the high spread, often 10% or higher, of the trading platforms available at that moment, such as the MKR market and EtherDelta. 

The spreads were high because market making is very expensive, as creating an order and removing an order both take gas fees, even if the orders are never "finalized". 

State channel-based solutions could theoretically resolve this, but were far from being implemented in 2016. Vitalik proposed to use instead a style of "on-chain automated market maker".

His proposal built on concepts already used in prediction markets and on an earlier [proposal by Nick Johnson](https://www.reddit.com/r/ethereum/comments/54l32y/euler_the_simplest_exchange_and_currency/).

After that, the first [**xy=k liquidity pool**](https://blog.bancor.network/gnosis-bancor-partner-on-the-first-ever-token-changer-gnobnt-63fb14b65653) was deployed by Bancor in 2017 with **BNT and GNO**. See also this [video](https://www.youtube.com/watch?v=ySeir-M2nj0) by Bancor dated from March 2017.

Reference: [Jennifer Albert - A historical account with Dr. Mark Richardson, Bancor Project Lead ](https://www.linkedin.com/pulse/how-bancor-revolutionized-defi-first-constant-product-jennifer-albert-p9d0c/)

------

### Constant Product Market Maker (CPMM)

The **constant product formula** is the most popular AMM model, popularized by Uniswap and Bancor, the first AMM-based Dex. 

The equation implemented and used by Uniswap V2 is the following:
$$
\begin{aligned}
x⋅y=k
\end{aligned}
$$
Here:

- `x` represents the quantity of one token in the pool.
- `y` represents the quantity of another token in the pool.
- `k` is a constant.

### Price

With this formula, tokens (`x`, `y`) are priced in terms of each other. 

For example: in a ETH/USDC pool, ETH is priced in terms of USDC, and USDC is priced in terms of ETH. 

If 1 ETH costs 1000 USDC, then 1 USDC costs 0.001 ETH. 

The prices of tokens in a pool are determined by the supply of the tokens, that is by **the amounts of reserves of the tokens** that the pool is holding. Token prices are simply relations of reserves:
$$
\begin{aligned}
P_x = y/x
\end{aligned}
$$

$$
\begin{aligned}
P_y = x/y
\end{aligned}
$$

Where `Px` and `Py` are the prices of tokens in terms of the other token

#### Graph

The result is a **hyperbola** where liquidity is always available but at increasingly higher prices, which approach infinity at both ends.

![Constant product curve: the quantity of asset B falls along a hyperbola as the quantity of asset A grows, approaching both axes without touching them]({{site.url_complet}}/assets/article/blockchain/defi/uniswap/uniswap-amm.png)

Reference image: [Dmitriy Berenzon - DeFi’s “Zero to One” Innovation](https://medium.com/bollinger-investment-group/constant-function-market-makers-defis-zero-to-one-innovation-968f77022159)

See also [Uniswap - How Uniswap works](https://docs.uniswap.org/contracts/v2/concepts/protocol-overview/how-uniswap-works)

#### How It Works:

- Traders interact with the pool by swapping one token for the other, causing `x` and `y` to adjust (liquidity providers, not traders, add or remove liquidity).
- The product of the two reserves (`k`) remains constant during a trade.

#### Advantages:

- **Simplicity**: Easy to implement and understand.
- **Continuous Liquidity**: Always provides liquidity regardless of the pool size.
- **Price Discovery**: Adjusts prices based on supply and demand.

#### Limitations:

- **Price Impact**: Large trades result in significant slippage, making it unsuitable for high-volume trades.
- **Impermanent Loss**: Liquidity providers may suffer temporary losses compared to simply holding the assets.



## Implementation

Here the implementation from Uniswap V2, function [swap](https://github.com/Uniswap/v2-core/blob/master/contracts/UniswapV2Pair.sol#L182)

```solidity
 require(balance0Adjusted.mul(balance1Adjusted) >= uint(_reserve0).mul(_reserve1).mul(1000**2), 'UniswapV2: K');
```

There are four variables inside the `require` statement:

- `balance0Adjusted`: Reserves of **x** after the trader sends tokensX to the pool minus 0.3% of the amount sent.
- `balance1Adjusted`: Reserves of **y** after the tokensY are sent to the trader from the pool.
- `_reserve0`: Reserves of token `x` prior to the swap.
- `_reserve1`: Reserves of token `y `prior to the swap.



The simplified version gives the following formula:
$$
balance0Adjusted * balance1Adjusted >= \_reserve0 * \_reserve1
$$
In equation, it gives:


$$
\begin{aligned}
x * y = k
\end{aligned}
$$

$$
\begin{aligned}
x' * y' = k
\end{aligned}
$$

$$
\begin{aligned}
x * y = x' * y'
\end{aligned}
$$



Where

- `x` is `reserve0` and  `x'`  is  `balance0Adjusted`
- `y`is `reserve1`and `y'`is `balance1Adjusted`



The smart contract stores also the `k`value in the public variable [KLast](https://github.com/Uniswap/v2-core/blob/master/contracts/UniswapV2Pair.sol#L28)

See also [Uniswap V2 in Depth](https://medium.com/better-programming/uniswap-v2-in-depth-98075c826254)

#### Resources:

- [Constant Function Market Makers](https://uniswapv3book.com/milestone_0/constant-function-market-maker.html#constant-function-market-makers)
- [Uniswap Whitepaper](https://app.uniswap.org/whitepaper.pdf)
- [Uniswap V2 - How Uniswap works](https://docs.uniswap.org/contracts/v2/concepts/protocol-overview/how-uniswap-works)
- [Chaisomsri - [DeFi Math] About Uniswap V2 Lazy Liquidity](https://medium.com/@chaisomsri96/defi-math-about-uniswap-v2-lazy-liquidity-d73f9ef9d6e7)
- [Kirill Naumov - Back to the Basics: Uniswap, Balancer, Curve](https://medium.com/@kinaumov/back-to-the-basics-uniswap-balancer-curve-e930c3ad9046)

### Bancor - Smart token

Smart tokens are standard ERC20 tokens that implement the Bancor Protocol.

A smart token holds a balance of at least one other reserve token, which can be a different smart token, any ERC20 standard token or Ether.

Smart tokens are issued when purchased and destroyed when liquidated.

Bancor uses the term CRR to designate K: `Constant Reserve Ratio`.

This constant was set by the smart token creator, for each reserve token and used in the price calculation.
$$
Price = \frac{Balance}{Supply \times CRR}
$$

- When smart tokens are purchased, the payment is added to the reserve balance.

Based on the calculation price, new smart tokens are issued to the buyer.

- When smart tokens are liquidated, they are removed from the supply (destroyed).

Based on the current price, reserve tokens are transferred to the liquidator.

See [Bancor whitepaper](https://www.securities.io/bancor-whitepaper/)

------

### Constant Sum Market Maker (CSMM)

The **constant sum formula** is expressed as:
$$
\begin{aligned}
x + y = k
\end{aligned}
$$
This model is less common but ensures no slippage for trades until the pool is depleted.

#### Graph

The graph is an affine function (a straight line), which means that this model does not provide infinite liquidity.

#### How It Works:

- Traders exchange assets without altering the reserves' proportions drastically.

#### Advantages:

- **No Slippage**: Ideal for stablecoins or assets with tightly correlated values.
- **Arbitrage-Friendly**: Maintains prices close to the market.

#### Limitations:

- **Vulnerability to Arbitrage**: Can be drained easily if asset prices deviate significantly.
- **Limited Use Cases**: Not suitable for volatile or uncorrelated assets.

See also: [Wikipedia - Constant function market maker](https://en.wikipedia.org/wiki/Constant_function_market_maker)

------

### Constant Mean Market Maker (CMMM / Balancer)

Balancer pools generalize the constant product formula by allowing multiple assets with custom weightings. The formula is:
$$
\prod_{i=1}^{n} r_i^{w_i} = k
$$
Here:

- `ri`  is the reserve of the i-th asset.
- `wi` is the weight of the i-th asset.

Example:

For a liquidity pool with three assets, the equation would be the following
$$
\begin{aligned}
(x*y*z)^{⅓} = k
\end{aligned}
$$
. This allows for variable exposure to different assets in the pool and enables swaps between any of the pool’s assets.

See also [Chainlink - What Are Automated Market Makers (AMMs)?](https://chain.link/education-hub/what-is-an-automated-market-maker-amm)

#### How It Works:

- Balancer pools can hold more than two tokens and allocate custom weightings for each asset.
- Prices adjust based on the weighted reserves.

#### Advantages:

- **Diversified Liquidity**: Supports multiple assets in one pool.
- **Custom Weighting**: Liquidity providers can tailor pools to specific strategies.

#### Limitations:

- **Complexity**: Requires more sophisticated calculations.
- **Higher Gas Costs**: Computationally intensive, leading to increased transaction fees.



### StableSwap (Curve)

[StableSwap whitepaper](https://docs.curve.fi/assets/pdf/stableswap-paper.pdf)

Curve Finance introduced the **StableSwap** formula, optimized for assets with similar prices, such as stablecoins or wrapped tokens. Its formula combines constant sum and constant product mechanisms, ensuring minimal slippage.

[Curve](http://curve.fi/) AMMs combine both a CPMM and CSMM to offer low-price-impact swaps between tokens that have a relatively stable 1:1 exchange rate.

#### How It Works

- At small price deviations, it behaves like a constant sum AMM, reducing slippage.
- For larger deviations, it transitions to a constant product AMM to maintain stability.

#### Pros/Cons

##### Advantages

- **Low Slippage**: Ideal for stablecoin trading.
- **Efficient Liquidity Use**: Concentrates liquidity near the equilibrium price.

##### Limitations

- **Specialized Use Case**: Not versatile for uncorrelated assets.
- **Complex Implementation**: Requires precise calibration.

#### Details

 The **constant D** represents the total amount of coins in the pool when their prices are equal. To minimize price slippage, an "amplified" invariant should have low curvature, leading to smaller price changes. A "zero slippage" invariant corresponds to infinite leverage, but it’s essentially a constant-price or constant-sum invariant. On the other hand, a constant-product invariant corresponds to zero leverage.

To find a balance between these two extremes, the proposed solution introduces a dimensionless **leverage parameter (χ)**. By adjusting χ, the invariant can smoothly transition between a constant-product invariant, when χ = 0, and a constant-sum invariant, when χ = ∞. To ensure consistency, the constant-sum invariant is multiplied by $$\chi D^{n-1}$$, where D represents the total value of coins in the pool and n is the number of coins. This results in an invariant that incorporates both characteristics and allows for flexible adjustment of leverage.

![StableSwap invariant from the whitepaper: chi times D to the power n minus 1 times the sum of the balances, plus their product, equals chi times D to the n plus (D over n) to the n]({{site.url_complet}}/assets/article/blockchain/defi/curve/curve-formula.png)

#### Graph

Graphs are from the StableSwap whitepaper

 Comparison of StableSwap invariant with Uniswap (constant-product) and constant price invariants. The portfolio consists of coins X and Y which have the “ideal” price of 1.0. There are x = 5 and y = 5 coins loaded up initially. As x decreases, y increases, and the price is the derivative dy/dx.

![Invariant curves for x = y = 5: the StableSwap curve follows the constant-price line near the balanced point and bends towards the Uniswap hyperbola further away]({{site.url_complet}}/assets/article/blockchain/defi/curve/curve-graph.png)

The price slippage (Fig. 2) is much smaller, if compared to constant-product invariant. The StableSwap invariant has an “amplification coefficient” parameter: the lower it is, the closer the invariant is to the constant product. When calculating slippage, we use a practical value of A = 100. This is somewhat comparable to using Uniswap with 100x leverage.

Price slippage: Uniswap invariant as a dashed line, Stableswap as a solid line

![Price against trade size dx: the StableSwap price stays near 1.0 until dx reaches about 5 dollars, while the Uniswap price falls from the first trade]({{site.url_complet}}/assets/article/blockchain/defi/curve/curve-price-slippage.png)

------

### Hybrid Models

Several AMMs, like **Bancor** and **Kyber Network**, use hybrid formulas that combine elements of the above models or add mechanisms of their own. These include:

- **Dynamic Fees**: Adjusting fees based on market conditions.
- **Concentrated Liquidity**: Allowing liquidity providers to specify price ranges for their funds (e.g., Uniswap v3).

#### Advantages:

- **Flexibility**: Adapts to various market conditions.
- **Efficiency**: Optimizes liquidity distribution.

#### Limitations:

- **High Complexity**: May be challenging to understand and implement.
- **Technical Risks**: Increased likelihood of bugs or vulnerabilities.



**Hybrid Constant Function Market Maker (HCFMM)** is mentioned in a [KPMG report](https://assets.kpmg.com/content/dam/kpmg/cn/pdf/en/2021/10/crypto-insights-part-2-decentralised-exchanges-and-automated-market-makers.pdf), but I have not found any further explanation



## Summary table

Here is a summary of the different formulas:

| **Formula Type**            | Apps            | **Formula**                             | Graph           | **Best Use Case**                       | **Advantages**                                | **Limitations**                                         |
| --------------------------- | --------------- | --------------------------------------- | --------------- | --------------------------------------- | --------------------------------------------- | ------------------------------------------------------- |
| **Constant Product (CPMM)** | Uniswap, Bancor | x⋅y=k                                   | Hyperbola       | General-purpose, token swaps            | Simple, continuous liquidity, price discovery | High slippage for large trades, impermanent loss        |
| **Constant Sum**            |                 | x+y=k                                   | Affine function | Stablecoin or tightly correlated assets | No slippage within the pool                   | Vulnerable to arbitrage, unsuitable for volatile assets |
| **Constant Mean**           | Balancer        | See article                             |                 | Multi-token pools                       | Diversified liquidity, custom weighting       | Complex, higher gas fees                                |
| **StableSwap**              |                 | Combination of constant sum and product | hyperbola       | Stablecoins, low-volatility pairs       | Low slippage, efficient liquidity             | Limited to specific asset types (e.g stablecoin)        |

------

## Conclusion

The choice of formula for an AMM depends on the use case and on the characteristics of the assets. The constant product formula remains the default, while StableSwap and custom weightings target narrower cases, and further hybridization of these models can be expected.

- **Constant product ($$x \cdot y = k$$).** The price of each token is the ratio of the reserves, and the hyperbola always offers liquidity, at increasingly higher prices. Large trades pay for it in slippage, and liquidity providers bear impermanent loss. Uniswap V2 enforces the invariant in `swap` with a `require` on balances adjusted for the 0.3% fee.
- **Bancor smart tokens** are priced from their reserve balance, their supply and the Constant Reserve Ratio set by their creator; they are issued on purchase and destroyed on liquidation.
- **Constant sum ($$x + y = k$$).** Trades see no slippage until the pool is depleted, but the price does not follow the market, so arbitrageurs can drain the pool when market prices deviate. It suits only tightly correlated assets.
- **Constant mean (Balancer).** The weighted product $$\prod_i r_i^{w_i} = k$$ extends the pool to more than two assets with custom weights, at the cost of more computation and higher gas.
- **StableSwap (Curve).** The invariant behaves like a constant sum near the 1:1 price and like a constant product further away. Its amplification coefficient `A` sets the balance between the two, and at A = 100 the whitepaper's slippage curve is much flatter than Uniswap's.
- **Hybrid models** add dynamic fees or concentrated liquidity (Uniswap v3), which brings flexibility together with more complexity and more room for bugs.

Knowing which formula a pool uses tells you where its slippage and its arbitrage exposure come from.

The diagram summarises, for each of the four main formulas, what it gives the pool and what it costs.

```mermaid
flowchart TD
    Q["Which invariant prices the pool?"]
    Q --> CP["Constant product: x·y = k"]
    Q --> CS["Constant sum: x + y = k"]
    Q --> CM["Constant mean: weighted product (Balancer)"]
    Q --> SS["StableSwap (Curve)"]
    CP --> CPg["Gives: liquidity at every price, price = reserve ratio"]
    CP --> CPc["Costs: slippage on large trades, impermanent loss"]
    CS --> CSg["Gives: no slippage until the pool is depleted"]
    CS --> CSc["Costs: drained by arbitrage when prices deviate"]
    CM --> CMg["Gives: more than two assets, custom weights"]
    CM --> CMc["Costs: more computation, higher gas"]
    SS --> SSg["Gives: sum-like and low slippage near 1:1"]
    SS --> SSc["Costs: product-like far from 1:1, calibration of A"]
```

![Mindmap of automated market makers covering their history, the constant product, Bancor smart tokens, constant sum, constant mean, StableSwap and hybrid models]({{site.url_complet}}/assets/article/blockchain/defi/amm/2025-07-29-automated-market-makers-amm-mindmap.png)

## Annex

### Key Terms

The table defines the terms the article uses for pools, formulas and their trade-offs.

| Term | Definition |
|------|------------|
| **Automated Market Maker (AMM)** | An exchange that prices assets with a mathematical formula over a pool's reserves instead of matching orders from an order book. |
| **Liquidity pool** | A contract holding reserves of two or more tokens against which traders swap. |
| **Liquidity provider (LP)** | A user who deposits tokens into a pool and earns rewards from the trades made against it. |
| **Reserves** | The quantities of each token held by a pool, such as `x` and `y`; in a constant product pool the price is their ratio. |
| **Spread** | The gap between buy and sell prices on an exchange; the high spreads of 2016 platforms motivated the first on-chain AMMs. |
| **Invariant** | The quantity a pool's formula keeps fixed during a trade, such as `k` in $$x \cdot y = k$$. |
| **Constant Product Market Maker (CPMM)** | The model $$x \cdot y = k$$ used by Uniswap V2 and Bancor, whose curve is a hyperbola that always offers liquidity at increasingly higher prices. |
| **Constant Sum Market Maker (CSMM)** | The model $$x + y = k$$, which gives no slippage until the pool is depleted but can be drained by arbitrage when prices deviate. |
| **Constant Mean Market Maker (CMMM)** | Balancer's generalisation, $$\prod_i r_i^{w_i} = k$$, which allows more than two assets with custom weights. |
| **StableSwap** | Curve's invariant that behaves like a constant sum near the equilibrium price and like a constant product for larger deviations, for assets near a 1:1 exchange rate. |
| **Amplification coefficient** | The StableSwap parameter `A` that sets how close the invariant is to a constant sum; the lower it is, the closer to a constant product. |
| **Slippage** | The difference between the expected price of a trade and the price obtained, which grows with trade size in a constant product pool. |
| **Price impact** | The change in the pool's price caused by a trade, which makes large trades expensive in a CPMM. |
| **Impermanent loss** | The loss a liquidity provider can suffer compared with simply holding the deposited assets. |
| **Arbitrage** | Trading on a price difference between a pool and the market, which keeps pool prices aligned with the market and can drain a constant sum pool. |
| **Smart token** | Bancor's ERC-20 token that holds a balance of at least one reserve token, issued when purchased and destroyed when liquidated. |
| **Constant Reserve Ratio (CRR)** | The ratio set by a Bancor smart token's creator for each reserve token and used in its price calculation. |
| **Concentrated liquidity** | A hybrid mechanism, used by Uniswap v3, that lets liquidity providers place their funds within a chosen price range. |

## Frequently Asked Questions

**Q: Why did Vitalik Buterin propose on-chain automated market makers in 2016?**

The trading platforms available at the time, such as the MKR market and EtherDelta, had spreads often of 10% or higher. Market making was expensive on-chain because creating an order and removing it both cost gas, even when the order was never filled. State channels could in theory solve this but were far from implemented in 2016, so he proposed a pool that quotes its price from a formula.

**Q: How is the price of a token set in a constant product pool?**

It is the ratio of the reserves: $$P_x = y/x$$ and $$P_y = x/y$$. In an ETH/USDC pool where 1 ETH costs 1000 USDC, 1 USDC costs 0.001 ETH. A trade changes the reserves, so each trade moves the price along the hyperbola, and a larger trade moves it further.

**Q: What does the `require` in Uniswap V2's `swap` function check?**

It checks that the product of the two balances after the swap is at least the product of the reserves before it. In the article's notation this is $$x' \cdot y' \geq x \cdot y$$.

The balance of the token sent in is reduced by 0.3% of the amount sent before the product is taken. The reserve product is multiplied by $$1000^2$$ because the adjusted balances are computed in thousandths, which lets the contract apply the 0.3% fee with integer arithmetic.

**Q: Why can a constant sum pool be drained, and when is it still used?**

Its curve is a straight line, so the exchange rate stays the same whatever the reserves. When the market price of one asset moves away from that rate, arbitrageurs buy the underpriced asset from the pool until its reserve is empty, which is why the model does not provide infinite liquidity. It fits only stablecoins or assets whose values are tightly correlated, where such deviations stay small.

**Q: How does StableSwap combine the constant sum and the constant product?**

It adds the constant-sum invariant, multiplied by $$\chi D^{n-1}$$, to the constant-product invariant, where $$D$$ is the total value of the coins when their prices are equal and $$n$$ the number of coins. With $$\chi = 0$$ the invariant is a constant product, and as $$\chi$$ grows towards infinity it becomes a constant sum. The whitepaper uses an amplification coefficient $$A = 100$$ for its slippage figure, which it compares to Uniswap with 100x leverage.

**Q: What do the weights of a Balancer pool change?**

Each reserve is raised to the power of its weight before the product is taken, so the pool can hold more than two assets and give each a different share. With three assets of equal weight, the invariant is $$(x \cdot y \cdot z)^{1/3} = k$$. The price of this flexibility is more computation per swap and higher gas costs.

**Q: A team wants one pool for two stablecoins and another for ETH against a volatile token. Which formula fits each, and what cost does each pool accept?**

The two pools face different risks:

- **Stablecoin pair: StableSwap.** It keeps slippage low near the 1:1 rate. The cost is calibrating `A`, and the pool behaves like a constant product once the rate moves far from 1:1. A pure constant sum would also give no slippage, but arbitrageurs could empty it if one stablecoin lost its peg.
- **ETH against a volatile token: constant product.** It quotes a price at any reserve ratio. The cost is slippage on large trades and impermanent loss for the liquidity providers.

## Gaps

The points below are not settled by the article's sources and are worth checking before relying on the article.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The Bancor section relies on a third-party copy of the whitepaper. | The CRR price formula is quoted from that copy, not from a document published by Bancor. | Compare the formula with the [Bancor whitepaper copy on securities.io](https://www.securities.io/bancor-whitepaper/) and with a Bancor-hosted version, whose URL the article does not give. |
| The 2017 BNT/GNO pool is called the first xy=k pool, while the Bancor section describes CRR-based pricing. | The article does not show how the CRR formula relates to $$x \cdot y = k$$. | Check which formula that pool used in [Bancor's GNO/BNT announcement](https://blog.bancor.network/gnosis-bancor-partner-on-the-first-ever-token-changer-gnobnt-63fb14b65653) and the [historical account by Jennifer Albert](https://www.linkedin.com/pulse/how-bancor-revolutionized-defi-first-constant-product-jennifer-albert-p9d0c/). |
| The Hybrid Constant Function Market Maker (HCFMM) is named but not defined. | The only source, a KPMG report, gives no further explanation. | Look for a definition beyond the [KPMG report on decentralised exchanges and AMMs](https://assets.kpmg.com/content/dam/kpmg/cn/pdf/en/2021/10/crypto-insights-part-2-decentralised-exchanges-and-automated-market-makers.pdf). |
| The hybrid formula of Kyber Network is stated without a source. | A reader cannot check what Kyber combines or adds. | Read Kyber Network's documentation; the article cites no URL for it. |
| The relation between StableSwap's leverage parameter χ and the amplification coefficient `A` is not stated. | The article uses both symbols, and the slippage figure is given for A = 100. | Read the invariant section of the [StableSwap whitepaper](https://docs.curve.fi/assets/pdf/stableswap-paper.pdf). |
| The higher gas cost of Balancer pools and the "precise calibration" StableSwap needs are qualitative. | No measurement or source supports them. | Compare the gas of a Balancer weighted-pool swap with a Uniswap V2 swap, and read how the [StableSwap whitepaper](https://docs.curve.fi/assets/pdf/stableswap-paper.pdf) chooses `A`. |
| The Uniswap V2 code links point to the `master` branch with line numbers. | Lines 182 and 28 of the file can move when the branch changes. | Pin the links to a commit: at [commit `6a9e7c9`](https://github.com/Uniswap/v2-core/blob/6a9e7c97860676e0992f22a49665760444c1cdf5/contracts/UniswapV2Pair.sol) (accessed 2026-12-29) line 182 still holds the `require` and line 28 `kLast`. |
| "The smart contract stores also the `k` value in the public variable KLast" can be read as if `kLast` followed every trade. | `kLast` is the product of the reserves as of the most recent liquidity event: `mint` and `burn` update it only when the protocol fee is on, `swap` never writes it, and it is reset to zero when the fee is switched off. It serves to compute the protocol fee, not to enforce the invariant. | [UniswapV2Pair.sol at commit `6a9e7c9`](https://github.com/Uniswap/v2-core/blob/6a9e7c97860676e0992f22a49665760444c1cdf5/contracts/UniswapV2Pair.sol), lines 28, 88-107, 129 and 154 (accessed 2026-12-29). |
| The definitions in "What you need to know first" (order book, swap fee, slippage, price impact, arbitrage, impermanent loss) come from general knowledge. | They are not taken from a cited source. | Check them against [Uniswap V2, How Uniswap works](https://docs.uniswap.org/contracts/v2/concepts/protocol-overview/how-uniswap-works). |

## References

- [Dmitriy Berenzon - DeFi’s “Zero to One” Innovation](https://medium.com/bollinger-investment-group/constant-function-market-makers-defis-zero-to-one-innovation-968f77022159)
- [Chainlink - What Are Automated Market Makers (AMMs)?](https://chain.link/education-hub/what-is-an-automated-market-maker-amm)
- [BTX Capital - A Mathematical View of Automated Market Maker (AMM) Algorithms and Its Future](https://www.btx.capital/post/a-mathematical-view-of-automated-market-maker-amm-algorithms-and-its-future)

### Related articles

- [CoW Protocol - Intent & MEV protection]({{site.url_complet}}/2024/11/21/cow-protocol-overview/)
- [The Hyperliquid Protocol - HyperCore, HyperEVM and Onchain Perpetual Mechanics]({{site.url_complet}}/2026/09/02/hyperliquid-protocol-architecture/)
- [Hyperliquid's Onchain Order Book - Matching, Ordering, and How It Differs from a CEX and from GMX]({{site.url_complet}}/2026/09/02/hyperliquid-order-book-matching-engine/)
- [How Polaris Works - pETH, the Power-Law Bonding Curve, Reserve Loans and pAsset Markets]({{site.url_complet}}/2026/10/21/polaris-peth-bonding-curve-passets/)
- [Power-Law Curves - Scale Invariance, Log-Log Lines, Bonding Curves and Heavy Tails]({{site.url_complet}}/2026/10/22/power-law-curves/)
- [The Hyperliquid Improvement Proposals - HIP-1 to HIP-4]({{site.url_complet}}/2026/09/02/hyperliquid-improvement-proposals-hip-1-to-hip-4/)
- [Cyfrin First Fight 41 - SSSwap]({{site.url_complet}}/2025/07/11/cyfrin-first-fight-41-ssswap/)
