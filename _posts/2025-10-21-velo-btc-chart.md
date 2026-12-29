---
layout: post
title: Velo - BTC chart Overview
date:   2025-10-21
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: blockchain
tags: bitcoin btc
description: "Guide to the BTC futures and options charts on Velo: volume, open interest, funding rate, CVD, liquidations, basis, implied volatility, skew and term structure."
image: /assets/article/finance/2025-10-21-velo-btc-chart-mindmap.png
isMath: 
isMermaid: true
---

Here is the list of data related to BTC price available here: [Velo - Futures - BTC](https://velo.xyz/futures/BTC) with a summary made with ChatGPT.

[TOC]

## What you need to know first

The metrics below assume a few derivatives notions that the article names without explaining:

- **Long and short positions.** A long position gains when the price rises and a short position gains when it falls. Funding rates, liquidations and CVD are all read as a balance between the two sides.
- **Futures and perpetual futures.** A futures contract fixes today a price for a trade at a later expiry date, which is why a 3-month future can trade at a premium (the basis) over spot. A perpetual future has no expiry and uses periodic funding payments between longs and shorts to stay close to the spot price; [Traditional Futures vs. Perpetual Futures]({{site.url_complet}}/2025/12/29/traditional-vs-perpetual-futures/) compares the two.
- **Leverage, margin and liquidation.** A leveraged position is larger than the collateral (margin) posted for it. When losses shrink the margin below the exchange's maintenance level, the exchange closes the position by force, which is what the liquidation chart counts.
- **Options: calls, puts, strike and expiry.** A call gives the right, not the obligation, to buy the underlying at the strike price until or at expiry, and a put gives the right to sell. An option is at the money when its strike is close to the current price.
- **Implied volatility.** It is the volatility value that, entered into an option pricing model such as [Black-Scholes]({{site.url_complet}}/2026/07/18/black-scholes-option-pricing-model/), reproduces the option's market price. The option charts of the article (term structure, ATM IV, skew) all compare implied volatilities across strikes or expiries.
- **Delta.** Delta measures how much an option's price moves for a one-unit move in the underlying, between 0 and 1 for a call and between 0 and -1 for a put. A 25-delta option is out of the money, so the 25-delta skew compares the implied volatility of upside calls with that of downside puts.

## Futures

- BTC 24h Volume
- BTC Open Interest Snapshot
- BTC Funding Rate (APR)
- BTC Open Interest
- BTC Price
- BTC CVD Dollars
- BTC Liquidations
- BTC 3 month Annualized Basis
- BTC Volume
- BTC 1m Average Return By Hour (UTC)
- BTC 1m Average Return By Day (UTC)
- BTC Cumulative Return By Session 

### BTC 24h Volume

The total dollar value of all BTC traded across all major exchanges in the past 24 hours.

- **Why it matters**: High volume = high interest/activity. It can indicate strong momentum or market participation.

------

### BTC Open Interest Snapshot

The total number of outstanding BTC futures or options contracts at a given time (a "snapshot").

- **Why it matters**: It shows how much money is locked into derivatives. Rising OI means traders are opening more positions.

------

### BTC Funding Rate (APR)

The interest paid between long and short traders on perpetual futures, shown annualized.

- **Why it matters**:
  - **Positive rate** = Longs paying shorts → Bullish bias
  - **Negative rate** = Shorts paying longs → Bearish bias
  - **APR** means this rate is scaled to a yearly equivalent.

------

### BTC Open Interest

Same as above, but often shown as a trend over time.

- **Why it matters**: Helps spot leverage build-up or unwind (e.g., if OI drops sharply = possible liquidations).

------

### BTC Price

Current spot price of Bitcoin.

- **Why it matters**: The most fundamental stat, obviously. Everything else revolves around this.

------

### BTC CVD (Cumulative Volume Delta) - Dollars

The net difference between market buys and sells, in dollar terms.

- **Why it matters**:
  - Positive CVD = More aggressive buying
  - Negative CVD = More aggressive selling
  - It helps you see "who’s in control" of the tape.

See also [tradingview.com - Cumulative Volume Delta](https://www.tradingview.com/support/solutions/43000725058-cumulative-volume-delta/)

------

### BTC Liquidations

Total value of forced closures of leveraged positions (longs or shorts).

- **Why it matters**: High liquidations = High volatility and potential reversals (e.g., long squeeze → price drops fast).

------

### BTC 3-Month Annualized Basis

The premium of 3-month BTC futures over the spot price, shown as annualized %.

- **Why it matters**:
  - Positive basis = Bullish bias (futures trade above spot)
  - Zero/negative = Bearish or cautious sentiment

------

### BTC Volume

Similar to 24h volume but can refer to a specific timeframe (hourly/daily/etc.).

- **Why it matters**: Helps assess market activity strength during specific windows.

------

### BTC 1m Average Return By Hour (UTC)

Average return per minute, grouped by each hour of the day (UTC timezone).

- **Why it matters**: Shows what hours tend to be most bullish or bearish based on historical 1-min returns.

------

### BTC 1m Average Return By Day (UTC)

Average return per minute, grouped by each day of the week.

- **Why it matters**: Helps you spot "day of the week" trends: maybe BTC tends to be bullish on Mondays, for instance.

------

### BTC Cumulative Return By Session

Total return over time, grouped by trading session: Asia, Europe and US hours.

- **Why it matters**: Lets you see which trading session is driving the market. For example, maybe Asia is mostly selling and US is buying.

------

## Option

- BTC implied Volatility Term structure
- BTC 24h Top Volume options
- BTC ATM Implied Volatility
- BTC 25 delta Skew
- BTC Spot-Vol Correlation
- BTC Implied Volatility Term Structure Slope

### BTC Implied Volatility Term Structure

A curve showing *implied volatility (IV)* for BTC options across expirations such as 7d, 30d, 90d and 180d.

------

### BTC 24h Top Volume Options

The most actively traded BTC option contracts in the last 24 hours (by volume).

- Example: BTC-29NOV24-70000-C means a call option expiring Nov 29, 2024, with a strike of $70,000.

- **Why it matters**:
  - Shows where traders are speculating or hedging most.
  - High volume near a specific strike/expiry = “hot zone” for market expectations.

------

### BTC ATM Implied Volatility

The implied volatility of “At-The-Money” (ATM) options, where strike ≈ current BTC price.

- **Why it matters**:
  - It’s the market’s best estimate of expected short-term volatility.
  - Often used as the baseline for comparing other options (like the VIX for BTC).

See also [Corporate Finance Institute - At The Money (ATM)](https://corporatefinanceinstitute.com/resources/derivatives/at-the-money-atm/)

------

### BTC 25-Delta Skew

The difference in implied volatility between **25-delta call options** and **25-delta put options**. Typically expressed as: `IV(call 25d) – IV(put 25d)`

- **Why it matters**:
  - Measures **sentiment bias**.
  - **Negative skew** → puts (downside protection) more expensive → fear / bearish sentiment.
  - **Positive skew** → calls more expensive → bullish sentiment.
  - It’s a key “fear vs greed” indicator in options markets.

See also [marketchameleon - Option Volatility Skew](https://marketchameleon.com/Learn/Skew)

------

### BTC Spot-Vol Correlation

The statistical correlation between **BTC price changes (spot)** and **implied volatility changes**.

- **Why it matters**:
  - **Negative correlation** (usual case): when BTC falls, IV rises → traders buy options for protection.
  - **Positive correlation**: when BTC rallies, IV also rises → traders chasing upside exposure.

------

### BTC Implied Volatility Term Structure Slope

A quantitative measure of the *steepness* of the IV term structure curve (difference between long- and short-dated IV).

- **Why it matters**:
  - **Steep positive slope** → market expects more long-term uncertainty or potential big moves later.
  - **Flat or inverted slope** → near-term event risk or calm longer-term outlook.
  - Useful for timing trades, e.g., buying short-term options ahead of volatility spikes.

## Conclusion

The [Velo BTC futures page](https://velo.xyz/futures/BTC) groups its charts in two families: futures charts that describe trading activity and positioning, and option charts that compare implied volatilities.

- **Activity**: the 24h volume and the volume chart measure how much BTC is traded, overall or in a given window.
- **Positioning**: open interest counts outstanding contracts; a rising value means traders open positions, and a sharp drop can point to liquidations.
- **Cost of leverage**: the funding rate, shown as an APR, is paid by longs to shorts when positive, a bullish bias, and by shorts to longs when negative, a bearish bias.
- **Order flow and forced closures**: CVD nets aggressive market buys against market sells, and the liquidation chart totals the leveraged positions closed by force.
- **Term premium**: a positive 3-month annualized basis means futures trade above spot, a zero or negative basis reads as caution.
- **Timing**: the 1-minute average returns by hour and by day, and the cumulative return by session (Asia, Europe, US), show when the market has tended to rise or fall.
- **Option charts**: the term structure and its slope compare implied volatility across expiries, ATM implied volatility serves as the baseline, the 25-delta skew compares calls with puts (a negative skew signals demand for downside protection), the spot-vol correlation tells whether volatility rises when BTC falls or when it rallies, and the top-volume list shows where traders concentrate.

The diagram summarises the two chart families and the question each chart answers.

```mermaid
flowchart LR
    V["Velo BTC page"] --> F["Futures charts"]
    V --> O["Option charts"]
    F --> F1["Volume: how much is traded"]
    F --> F2["Open interest: positions opened or closed"]
    F --> F3["Funding rate APR: which side pays"]
    F --> F4["CVD: buyers or sellers in control"]
    F --> F5["Liquidations: forced closures"]
    F --> F6["3-month basis: futures premium over spot"]
    F --> F7["Returns by hour, day, session: timing"]
    O --> O1["IV term structure and slope: near vs long-dated risk"]
    O --> O2["ATM IV: baseline expected volatility"]
    O --> O3["25-delta skew: calls vs puts sentiment"]
    O --> O4["Spot-vol correlation: IV moves with or against price"]
    O --> O5["Top volume options: where traders concentrate"]
```

The mindmap below summarizes the article.

![Mindmap of the Velo BTC charts covering the futures metrics, the return patterns by hour, day and session, the option metrics and why each one matters]({{site.url_complet}}/assets/article/finance/2025-10-21-velo-btc-chart-mindmap.png)

## Annex

### Key Terms

The table defines the market terms the chart descriptions rely on.

| Term | Definition |
|------|------------|
| **Spot price** | The current price of BTC for immediate delivery, the reference every other chart on the page is compared with. |
| **Open interest (OI)** | The number of outstanding futures or option contracts at a given time, which rises when traders open positions and falls when they close them. |
| **Funding rate** | The payment exchanged between long and short holders of a perpetual future; when positive, longs pay shorts. |
| **APR** | Annual percentage rate: the funding rate scaled to a yearly equivalent so that it can be compared with other yields. |
| **Cumulative volume delta (CVD)** | The running difference between market buy volume and market sell volume, here in dollars. |
| **Liquidation** | The forced closure of a leveraged position by the exchange, counted in dollars on the liquidation chart. |
| **Annualized basis** | The premium of a futures price over the spot price, expressed as a yearly percentage; the page uses 3-month futures. |
| **Trading session** | One of the three time windows (Asia, Europe, US hours) by which the cumulative return chart groups returns. |
| **Implied volatility (IV)** | The volatility that, entered into an option pricing model, reproduces an option's market price. |
| **IV term structure** | The curve of implied volatility across option expiries, for example 7, 30, 90 and 180 days; its slope is the difference between long- and short-dated IV. |
| **At the money (ATM)** | An option whose strike is close to the current BTC price; ATM implied volatility is used as the baseline. |
| **25-delta skew** | The implied volatility of 25-delta calls minus that of 25-delta puts, read as a sentiment indicator. |
| **Spot-vol correlation** | The statistical correlation between BTC price changes and implied volatility changes. |

## Frequently Asked Questions

**Q: What does a positive funding rate on the BTC funding chart mean?**

Longs pay shorts. Traders holding long perpetual positions pay those holding shorts, which the article reads as a bullish bias. A negative rate means shorts pay longs and points to a bearish bias. The APR form scales the rate to a yearly equivalent.

**Q: How does the CVD chart differ from the volume chart?**

The volume chart adds up everything traded in a window, whatever the direction. CVD keeps a running total of market buys minus market sells, so it shows which side is trading aggressively: a positive CVD means more aggressive buying, a negative one more aggressive selling.

**Q: Why can open interest fall sharply while the liquidation chart shows a large value?**

Open interest counts outstanding positions, and a liquidation closes a leveraged position by force. When many positions are liquidated at once, they disappear from open interest, so the OI chart falls while the liquidation chart totals the dollar value closed. The article notes that high liquidations come with high volatility and can lead to fast moves, such as a long squeeze.

**Q: How is the 25-delta skew computed, and what does a negative value suggest?**

The article computes it as `IV(call 25d) – IV(put 25d)`, the implied volatility of 25-delta calls minus that of 25-delta puts. A negative skew means puts, which protect against a fall, are more expensive than calls, which the article reads as fear or bearish sentiment. A positive skew means calls are more expensive and reads as bullish.

**Q: What does an option name such as BTC-29NOV24-70000-C stand for?**

It is a call option (`C`) on BTC expiring on 29 November 2024 with a strike of $70,000. The top-volume list shows such contracts to locate where traders speculate or hedge most.

**Q: What do the 3-month basis and the IV term structure slope have in common, and how do they differ?**

Both compare a near and a later horizon. The basis compares the price of 3-month futures with the spot price: positive means futures trade above spot, which the article reads as a bullish bias. The term structure slope compares long- and short-dated implied volatility: a steep positive slope means more uncertainty expected later, while a flat or inverted slope points to near-term event risk or a calm longer-term outlook.

## Gaps

The chart descriptions were summarised with ChatGPT and not checked against a Velo methodology page, so the points below are open.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| No Velo methodology page is cited for the definitions. | The way Velo computes each chart (exchanges included, aggregation, units) may differ from the generic definitions given here. | Look on [Velo - Futures - BTC](https://velo.xyz/futures/BTC) for chart tooltips or documentation; no methodology URL is known. |
| The list of "major exchanges" behind the 24h volume is not given. | A volume total depends on which venues are counted, and spot and derivatives volume may be mixed. | Check the exchange selector or legend of the volume chart on [Velo - Futures - BTC](https://velo.xyz/futures/BTC). |
| The annualisation of the funding rate is not described. | An APR depends on the funding interval and on whether the rate is compounded or multiplied. The [Hyperliquid funding documentation](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/funding) pays funding every hour and turns 0.01% per 8 hours into "11.6% APR", which is the compounded figure; multiplying the same rate by 1,095 periods gives 10.95%. | Check the funding chart's tooltip on [Velo - Futures - BTC](https://velo.xyz/futures/BTC). |
| The sign convention of the 25-delta skew is taken as call minus put. | Some data providers define it as put minus call, which reverses the reading of a negative value. Glassnode's [BTC 25 Delta Skew](https://studio.glassnode.com/charts/derivatives.Options25DeltaSkewAll?a=BTC), for example, is the 25-delta put implied volatility minus the 25-delta call implied volatility, divided by the at-the-money implied volatility. | Check the chart's label on Velo and compare with [marketchameleon - Option Volatility Skew](https://marketchameleon.com/Learn/Skew). |
| The statement that spot-vol correlation is usually negative for BTC has no cited source. | It is a general market observation, and the sign can change between periods. | Look for a dataset or study of BTC spot-vol correlation; none is cited in the article. |
| The sample period of the return-by-hour, by-day and by-session charts is not stated. | A seasonal pattern measured over a short or old period may not hold, and past patterns are not a forecast. | Check the date range of these charts on [Velo - Futures - BTC](https://velo.xyz/futures/BTC). |
| The prerequisite bullets (long and short, perpetual futures, margin and liquidation, options, implied volatility, delta) were written from general knowledge. | They are not drawn from a cited source and should be checked. | Compare with [Traditional Futures vs. Perpetual Futures]({{site.url_complet}}/2025/12/29/traditional-vs-perpetual-futures/) and [The Black-Scholes Model]({{site.url_complet}}/2026/07/18/black-scholes-option-pricing-model/). |
| The chart list reflects the Velo page in October 2025. | Velo may have added, renamed or removed charts since. | Reopen [Velo - Futures - BTC](https://velo.xyz/futures/BTC) and compare with the two lists in the article. |

## References

- [Velo - Futures - BTC](https://velo.xyz/futures/BTC)
- [tradingview.com - Cumulative Volume Delta](https://www.tradingview.com/support/solutions/43000725058-cumulative-volume-delta/)
- [Corporate Finance Institute - At The Money (ATM)](https://corporatefinanceinstitute.com/resources/derivatives/at-the-money-atm/)
- [marketchameleon - Option Volatility Skew](https://marketchameleon.com/Learn/Skew)
- Cited in the Gaps table: Glassnode, [BTC Options 25 Delta Skew chart](https://studio.glassnode.com/charts/derivatives.Options25DeltaSkewAll?a=BTC), undated metric description, accessed 2026-12-29
- Cited in the Gaps table: Hyperliquid, [Funding](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/funding), undated documentation page, accessed 2026-12-29

### Related articles

- [Traditional Futures vs. Perpetual Futures: A Technical Comparison]({{site.url_complet}}/2025/12/29/traditional-vs-perpetual-futures/)
- [The Black-Scholes Model - Pricing Options and Corporate Liabilities]({{site.url_complet}}/2026/07/18/black-scholes-option-pricing-model/)
- [The Hyperliquid Oracle - How Validator Medians Become Mark Price, Funding and Liquidation]({{site.url_complet}}/2026/09/02/hyperliquid-oracle-mark-price/)

