---
layout: post
title: "Blockchain gas price"
date:   2025-11-10
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: blockchain ethereum 
tags: gas
description: "Where to find gas price, average transaction fee and token price data for 12 L1 and L2 blockchains: block explorers, Token Terminal and CoinGecko."
image: /assets/article/blockchain/ethereum/2025-11-10-blockchain-gas-price-mindmap.png
isMath: false
isMermaid: true
---

Here is a summary table of the resources to fetch the gas price and other related stats for each blockchain, with a source for the token price next to it.

[TOC]

## Sources by blockchain

Each row gives the chain's layer (L1 or L2), the pages that report its gas price or average transaction fee, and the pages that give its token price history. The Bitcoin, Cardano and Tezos rows have no source yet.

| Blockchain  | L1       | L2       | Gas price & stats                                            | Token price                                                  | Note                                                         |
| ----------- | -------- | -------- | ------------------------------------------------------------ | ------------------------------------------------------------ | ------------------------------------------------------------ |
| Aptos       | &#x2611; | &#x2612; | [Aptos explorer](https://explorer.aptoslabs.com/analytics?network=mainnet), [Token terminal](https://tokenterminal.com/explorer/projects/aptos/metrics/transaction-fee-average?interval=365d) | [coingecko](https://www.coingecko.com/en/coins/aptos/historical_data) |                                                              |
| Arbitrum    | &#x2612; | &#x2611; | [Token terminal](https://tokenterminal.com/explorer/projects/aptos/metrics/transaction-fee-average?interval=365d), [arbiscan - gasprice](https://arbiscan.io/chart/gasprice) | [coingecko](https://www.coingecko.com/en/coins/arbitrum/historical_data) |                                                              |
| Avalanche   | &#x2611; | &#x2612; | [Snowtrace - Chart](https://snowtrace.io/insight/chart?id=gasprice&metrics=ecosystem%3Aavalanche%3AGas%20Price%3A%23ef9b20%3Aday%3Alinear%3Aline%3Avisible%3Ay1%3Anone%3A%2Cchain%3A43114%3AGas%20Price%3A%2327aeef%3Aday%3Alinear%3Aline%3Avisible%3Ay2%3Anone%3Asymbol), [Token terminal](https://tokenterminal.com/explorer/projects/avalanche/metrics/transaction-fee-average?interval=365d) | [Avax price](https://www.mexc.com/price/AVAX/history) / [coingecko](https://www.coingecko.com/en/coins/avalanche/historical_data) |                                                              |
| Bitcoin     | &#x2611; | &#x2612; |                                                              |                                                              |                                                              |
| Cardano     | &#x2611; | &#x2612; |                                                              |                                                              |                                                              |
| Ethereum    | &#x2611; | &#x2612; | [etherscan - gas tracker](https://etherscan.io/gastracker), [ychart](https://ycharts.com/indicators/ethereum_average_gas_price), [bankless](https://www.bankless.com/ethereum-gas-fees), [milkroad](https://milkroad.com/ethereum/gas/), [token terminal](https://tokenterminal.com/explorer/projects/ethereum/metrics/transaction-fee-average?interval=365d) | [coingecko](https://www.coingecko.com/en/coins/ethereum/historical_data), [etherscan - ether price](https://etherscan.io/chart/etherprice) |                                                              |
| Optimism    | &#x2612; | &#x2611; | [Token terminal](https://tokenterminal.com/explorer/projects/optimism/metrics/transaction-fee-average?interval=365d), [explorer - gas tracker](https://explorer.optimism.io/gas-tracker), [explorer - gas stats](https://explorer.optimism.io/stats#gas) | [coingecko](https://www.coingecko.com/en/coins/optimism/historical_data) |                                                              |
| Polygon PoS | &#x2612; | &#x2611; | [polygonscan](https://polygonscan.com/chart/gasprice), [livdir](https://livdir.com/polygongaspricechart/?target=7d), [token terminal](https://tokenterminal.com/explorer/projects/polygon/metrics/transaction-fee-average)<br /><br /> | [coinmarketcap](https://coinmarketcap.com/currencies/polygon-ecosystem-token/), [coingecko](https://www.coingecko.com/en/coins/polygon/historical_data), [Kraken price](https://www.kraken.com/prices/polygon-ecosystem-token), [crypto compare](https://www.cryptocompare.com/coins/pol/charts/USDT) | CSV available with polygon scan (gas fee) and coinmarketcap (price) |
| Solana      | &#x2611; | &#x2612; | [Token terminal](https://tokenterminal.com/explorer/projects/solana/metrics/transaction-fee-average), [solscan - fee tracker](https://solscan.io/analysis/fee_tracker) | [coingecko](https://www.coingecko.com/en/coins/solana/historical_data) |                                                              |
| Starknet    | &#x2612; | &#x2611; | [Token terminal](https://tokenterminal.com/explorer/projects/starknet) | [coingecko](https://www.coingecko.com/en/coins/starknet/historical_data) |                                                              |
| Tezos       | &#x2611; | &#x2612; |                                                              |                                                              |                                                              |
| zkSync Era  | &#x2612; | &#x2611; | [Token terminal](https://tokenterminal.com/explorer/projects/zksync-era) | [coingecko](https://www.coingecko.com/en/coins/zksync/historical_data) |                                                              |

## Conclusion

The table lists sources for twelve blockchains, nine of which have at least one link:

- **Token Terminal** has an average transaction fee page for each of the nine chains with a source, which makes it the only source common to all of them.
- **Block explorers** give a gas price chart or tracker for seven chains: Aptos, Arbitrum on Arbiscan, Avalanche on Snowtrace, Ethereum on Etherscan, Optimism, Polygon PoS on Polygonscan and Solana on Solscan. Starknet and zkSync Era have only Token Terminal.
- **Ethereum** has the most sources, with YCharts, Bankless and Milk Road next to Etherscan and Token Terminal.
- **Token prices** come from CoinGecko's historical data pages for every chain with a source, with extra price sources for Avalanche, Ethereum and Polygon PoS.
- **Polygon PoS** is the one chain where the table notes a CSV export, from Polygonscan for the gas fee and from CoinMarketCap for the price.
- **Bitcoin, Cardano and Tezos** have no source listed.

The diagram shows which kind of source the table offers for each group of chains.

```mermaid
flowchart LR
    Q["Gas or fee data for a chain"] --> L1["L1 with sources: Aptos, Avalanche, Ethereum, Solana"]
    Q --> L2["L2: Arbitrum, Optimism, Polygon PoS, Starknet, zkSync Era"]
    Q --> NONE["No source listed: Bitcoin, Cardano, Tezos"]
    L1 --> TT["Token Terminal: average transaction fee"]
    L2 --> TT
    L1 --> EXP["Explorer gas chart or tracker"]
    L2 -. "not Starknet, zkSync Era" .-> EXP
    L1 --> CG["CoinGecko: historical token price"]
    L2 --> CG
    L2 -. "Polygon PoS only" .-> CSV["CSV: Polygonscan gas fee, CoinMarketCap price"]
```

![Mindmap of blockchain gas price data sources covering the purpose of the table, L1 and L2 networks, the data types collected and the typical sources such as block explorers and Token Terminal]({{site.url_complet}}/assets/article/blockchain/ethereum/2025-11-10-blockchain-gas-price-mindmap.png)

## Frequently Asked Questions

**Q: Which source covers the most chains in the table?**

Token Terminal. It has a page for each of the nine chains that have a source. Its pages report the average transaction fee rather than a gas price per unit, and for Starknet and zkSync Era the link opens the project page rather than a specific metric.

**Q: Which chains have no source listed?**

Bitcoin, Cardano and Tezos. Their rows are present, with their layer marked, but the gas and price columns are empty.

**Q: Where can gas and price data be downloaded as a CSV file?**

The table notes a CSV export only for Polygon PoS: Polygonscan for the gas fee and CoinMarketCap for the price.

**Q: Which chains have a gas price chart or tracker on a block explorer?**

- **L1:** the Aptos explorer's analytics page, Snowtrace for Avalanche, the Etherscan gas tracker for Ethereum and the Solscan fee tracker for Solana.
- **L2:** Arbiscan for Arbitrum, the Optimism explorer's gas tracker and gas stats, and Polygonscan for Polygon PoS.

Starknet and zkSync Era have no explorer page in the table.

**Q: How would you assemble a fee history in USD for Avalanche with the sources listed?**

Take the gas price history from the Snowtrace chart or the average transaction fee from Token Terminal, then the AVAX price history from CoinGecko's historical data page or from MEXC. The table does not say in which unit each fee source reports its values, so check that before combining the two series.

## Gaps

The points below are open in the table and should be checked before relying on a link.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The Arbitrum row's Token Terminal link points to the Aptos project, not to Arbitrum. | A reader following it gets Aptos fees in the Arbitrum row. | Replace it with the Arbitrum page on Token Terminal; the current target is [Token Terminal, Aptos average transaction fee](https://tokenterminal.com/explorer/projects/aptos/metrics/transaction-fee-average?interval=365d). |
| The Bitcoin, Cardano and Tezos rows have no source. | Three of the twelve chains cannot be looked up with the table. | Find a fee or gas statistics page and a price history page for each of the three chains. |
| No link records when it was read. | Explorer and analytics sites change their URLs and metrics, and a reader cannot tell whether a link was checked recently. | Open each link and record the date it was checked. |
| The table does not say which metric or unit each fee source reports (gas price per unit or average fee per transaction, in the native token or in USD). | Values from two sources of the same row are not directly comparable without it. | The chart description on each page, for example the [Etherscan gas tracker](https://etherscan.io/gastracker) and [Token Terminal, Ethereum average transaction fee](https://tokenterminal.com/explorer/projects/ethereum/metrics/transaction-fee-average?interval=365d). |
| The Starknet and zkSync Era links open Token Terminal project pages rather than a fee metric. | The row promises gas or fee data that the link does not lead to directly. | [Token Terminal, Starknet](https://tokenterminal.com/explorer/projects/starknet) and [Token Terminal, zkSync Era](https://tokenterminal.com/explorer/projects/zksync-era), for a fee metric page. |
| The table classes each chain as L1 or L2 without stating the criterion, and marks Polygon PoS as an L2. | The L1 and L2 columns are the only classification the table gives, and readers may use it as such. | Polygon's own documentation on how Polygon PoS relates to Ethereum (no URL cited here). |
| Third-party pages (YCharts, Bankless, Milk Road, livdir) do not say here where their data comes from. | Their figures may be derived from the explorers, with a delay or a different averaging. | The methodology note on each page, starting with [YCharts, Ethereum average gas price](https://ycharts.com/indicators/ethereum_average_gas_price). |

## References

The sources are the pages linked in the table above; none of them carries a recorded read date.

### Related articles

- [Ethereum Gas — How Transaction Cost and the Per-Transaction Limit Are Computed (Fusaka and Glamsterdam)]({{site.url_complet}}/2026/10/23/ethereum-gas-cost-transaction-limit-fusaka-glamsterdam/)
- [Ethereum: A Gas Story]({{site.url_complet}}/2026/10/23/ethereum-a-gas-story/)
