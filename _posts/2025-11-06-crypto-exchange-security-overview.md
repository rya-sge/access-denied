---
layout: post
title: "Security of Cryptocurrency Exchanges - Overview"
date:   2025-11-06
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: blockchain ethereum security
tags: wallet hack FTX Mt.Gox QuadrigaCX 
description: Exchanges let users on-ramp, trade, store and convert cryptocurrencies, which makes them frequent targets of cyberattacks and financial fraud.
image: /assets/article/blockchain/2025-11-06-crypto-exchange-security-overview-mindmap.png
isMath: 
isMermaid: true
---

Cryptocurrency exchanges are the platforms where users on-ramp, trade, store and convert cryptocurrencies. As central nodes in a highly valuable and rapidly evolving industry, these exchanges are frequent targets for cyberattacks and financial fraud. 

[TOC]

## What you need to know first

The incidents below are easier to follow with a few custody notions in mind.

- **Custodial exchanges and private keys**: whoever holds the private key of an address can spend its funds, and on a centralized exchange the platform holds the keys for its users. Stealing those keys, or losing them, is the root cause of most failures listed in this article.
- **Hot, warm and cold wallets**: a hot wallet keeps its keys on an internet-connected system so that withdrawals can be processed automatically, a cold wallet keeps them offline, and a warm wallet sits in between; see [Crypto Wallets Explained - Types, Risks, and How to select it]({{site.url_complet}}/2024/10/08/crypto-wallet-introduction/). The incident table records which of these the attackers reached.
- **Multi-signature wallets**: a wallet that requires several independent keys, for example 2 of 3, to approve a transaction, so that one stolen key is not enough; see [How to create a multisig wallet with Gnosis Safe]({{site.url_complet}}/2022/08/12/multisig-wallet-gnosis/). Its absence appears in several of the incidents, and the Bitfinex attack went through one.
- **API keys and two-factor authentication**: exchanges let users and trading bots act on an account through API keys, and protect logins with a second factor such as a one-time code; see [HOTP, the HMAC-based one-time password algorithm]({{site.url_complet}}/2026/07/20/hotp-hmac-one-time-password-rfc4226/). The 2019 Binance breach combined phishing, stolen API keys and a bypass of two-factor authentication.
- **Decentralized exchanges**: exchanges run by smart contracts, where users keep their own keys and trade against on-chain liquidity; see [Automated Market Makers]({{site.url_complet}}/2025/07/29/automated-market-makers-amm/). The article mentions them as an alternative that removes custodial theft but adds smart contract risk.

## Security Landscape

### Threat Landscape and Attack Vectors

The security risks facing cryptocurrency exchanges can be broadly categorized into external attacks, internal threats, and operational vulnerabilities.

1. **External Attacks**
   - **Hacking and Cyber Intrusions**: Malicious actors often target exchanges to gain access to hot wallets—cryptocurrency wallets connected to the internet—where user funds are stored. Attackers use techniques like phishing, malware deployment, and API abuse to infiltrate systems.
     - *Example*: In 2014, Mt. Gox, a Japan-based exchange, was hacked, resulting in the loss of approximately 850,000 bitcoins. The breach led to the platform's bankruptcy and highlighted the dangers of inadequate operational security.
   - **Distributed Denial of Service (DDoS)**: Attackers can overwhelm an exchange’s infrastructure, disrupting trading and withdrawal services. Although these do not typically result in financial loss directly, they can undermine trust and disrupt markets.
2. **Internal Threats**
   - **Insider Attacks and Mismanagement**: Employees or founders may misuse privileged access or mishandle customer assets.
     - *Example*: The 2019 collapse of Canadian exchange QuadrigaCX revealed that the founder had sole control of the private keys and misappropriated funds: the platform owed about CAD 215 million to clients, and clients lost at least CAD 169 million.
3. **Operational and Technical Failures**
   - **Code Vulnerabilities**: Poorly written smart contracts or platform code can be exploited.
   - **Lack of Cold Storage Management**: Best practices recommend storing the majority of funds in offline (cold) wallets, with limited exposure to online wallets.
   - **Insecure APIs or Third-party Integrations**: Exchanges often rely on third-party services for features like analytics or trading bots, which may introduce vulnerabilities.

### Threat Models in Crypto Exchange Security

A robust security model for a cryptocurrency exchange typically considers the following adversaries:

- **External Hackers**: Sophisticated cybercriminals seeking unauthorized access to steal funds.
- **Malicious Insiders**: Employees or contractors with privileged access and malicious intent.
- **Supply Chain Compromise**: Vulnerabilities introduced through third-party services, software updates, or hardware components.
- **Social Engineering Actors**: Attackers who deceive employees or users into revealing sensitive credentials.

### Security Practices and Industry Responses

In response to these threats, many exchanges have adopted comprehensive security strategies that include:

- **Cold Storage Solutions**: Keeping the majority (often 90%+) of digital assets in offline storage, disconnected from internet access.
- **Multi-signature Wallets**: Requiring multiple keys to authorize a transaction, reducing single points of failure.
- **Bug Bounty Programs**: Offering rewards for responsible disclosure of security vulnerabilities.
- **Regulatory Compliance**: Implementing Know Your Customer (KYC) and Anti-Money Laundering (AML) practices to reduce fraud and improve traceability.
- **Insurance Coverage**: Some exchanges secure insurance policies to cover losses due to theft or fraud, though coverage may be limited.
- **Penetration Testing and Audits**: Regular security assessments conducted by third-party experts.

### Regulatory and Ecosystem Developments

As the cryptocurrency sector matures, regulators and industry bodies are increasingly involved in setting security and operational standards for exchanges. Jurisdictions like the United States, European Union, Singapore, and Japan have introduced or proposed frameworks that emphasize cybersecurity, consumer protection, and operational transparency.

Furthermore, decentralized exchanges (DEXs), which operate without central custody of assets, have emerged as alternatives: they reduce the risk of custodial theft but introduce new vulnerabilities such as smart contract exploits.

## Notable Cryptocurrency Exchange Hacks and Failures

The following cases illustrate various causes of exchange failures, ranging from technical vulnerabilities and poor security hygiene to fraud and mismanagement.

Several high-profile breaches have shaped the industry’s security awareness.

- **Mt. Gox (2014):** Loss of 850,000 BTC due to poor internal controls and compromised hot wallets.
- **Coincheck (2018):** $530M stolen after attackers accessed hot wallet private keys.
- **QuadrigaCX (2019):** Collapse following the founder’s sole control of wallets and missing customer funds.
- **FTX (2022):** Failure linked to internal mismanagement and misuse of customer assets rather than direct hacking.

These cases highlight that both technical security and governance are essential for protecting user assets and maintaining market confidence.

| **Exchange**        | **Year** | **Loss**                            | **Cause**                                                    | Reference                                                    |
| ------------------- | -------- | ----------------------------------- | ------------------------------------------------------------ | ------------------------------------------------------------ |
| **Mt. Gox**         | 2014     | ~850,000 BTC (~$450M at the time) | Hot wallet compromise due to poor security and lack of internal controls | - [justice.gov - Russian Nationals Charged With Hacking One - -- Cryptocurrency Exchange and Illicitly Operating Another](https://www.justice.gov/archives/opa/pr/russian-nationals-charged-hacking-one-cryptocurrency-exchange-and-illicitly-operating-another)<br />- [darknetdiarie - EP 9: THE RISE AND FALL OF MT. GOX](https://darknetdiaries.com/transcript/9/) |
| **Bitfinex**        | 2016     | ~120,000 BTC (~$72M at the time)  | Exploited vulnerability in multi-signature system provided by BitGo | - [bitfinex - 2016 Security Breach Bitcoin Recovery](https://support.bitfinex.com/hc/en-us/articles/4417401349657-2016-Security-Breach-Bitcoin-Recovery-Frequently-Asked-Questions-FAQ)<br /> - [ice.gov - Bitfinex Hacker Sentenced in Money Laundering Conspiracy Involving Billions in Stolen Cryptocurrency](https://www.ice.gov/news/releases/bitfinex-hacker-sentenced-money-laundering-conspiracy-involving-billions-stole), [www.justice.gov - 2016 Bitfinex Hack](https://www.justice.gov/usao-dc/2016-bitfinex-hack) |
| **Coincheck**       | 2018     | ~$530M in NEM                       | Private keys for hot wallet stolen; lacked multi-signature and cold storage | - [science - How cryptocurrency is laundered: Case study of Coincheck hacking incident](https://www.sciencedirect.com/science/article/pii/S2665910721000724)<br />- [Taurus - How (Not) To Store Digital Assets: Lessons From 5 Crypto Custody Disasters](https://www.taurushq.com/blog/how-not-to-store-digital-assets-lessons-from-5-crypto-custody-disasters/) |
| **QuadrigaCX**      | 2019     | ~CAD 215M owed to clients, at least CAD 169M lost | Fraud by the founder, who had sole control of the wallets | - [osc.ca - Downfall of Quadriga](https://www.osc.ca/quadrigacxreport/downfall-of-quadriga.html)<br />- [osc.ca - QuadrigaCX: A Review by Staff of the Ontario Securities Commission](https://www.osc.ca/quadrigacxreport/) |
| **Binance**         | 2019     | ~7,000 BTC (~$40M at the time)    | Phishing and API key compromise; hackers bypassed 2FA        | [Binance Security Breach Update](https://www.binance.com/en/support/announcement/detail/360028031711) |
| **KuCoin**          | 2020     | ~$275M                              | Private key compromise of hot wallets                        | - [Chainalysis - The KuCoin Hack: What We Know So Far and How the Hackers are Using DeFi Protocols to Launder Stolen Fund](https://www.chainalysis.com/blog/kucoin-hack-2020-defi-uniswap/)<br />- [Kucoin - The Latest Updates About the KuCoin Security Incident——Continually Updated](https://www.kucoin.com/announcement/en-the-latest-updates-about-the-kucoin-security-incident)<br />- [BBC - The real victims of mass crypto-hacks that keep happening](https://www.bbc.com/news/technology-58331959) |
| **Liquid Exchange** | 2021     | ~$90M                               | Compromise of warm wallets through unauthorized access       | - [Fireblocks - Revisiting the Liquid exchange hack: Lessons for organizations working with MPC](https://fireblocks.com/blog/revisiting-the-liquid-exchange-hack-3-lessons-for-organizations-working-with-mpc/)<br />- [TRM Labs - Liquid Hack: The Second Time Around](https://www.trmlabs.com/resources/blog/liquid-hack-the-second-time-around)<br />[Wired - Security News This Week: Hackers Stole Over $90M From Japan's Liquid Crypto Exchange](https://www.wired.com/story/liquid-crypto-hack-census-breach-apple-leaks-security-news/) |
| **Bitmart**         | 2021     | ~$150M per BitMart, ~$200M per the first security firm to report it | Stolen private keys leading to hot wallet breach             | - [Bitmart - Bitmart Post-Incident Forensics Bounty Hunt ](https://hackenproof.com/companies/bitmart-exchange)<br />- [bbc - BitMart: Crypto-exchange loses $150m to hackers](https://www.bbc.com/news/technology-59549606) |
| **FTX**             | 2022     | ~$8B shortfall in assets            | Misuse of customer funds; accounting fraud; internal mismanagement |                                                              |
| **Atomic Wallet** (non-custodial wallet, not an exchange) | 2023     | ~$100M                              | Unclear vector; suspected private key compromise             | - [Atomic Wallet - June 3rd Event Statement](https://atomicwallet.io/blog/articles/june-3rd-event-statement) |
| **CoinEx**          | 2023     | ~$70M                               | Hot wallet breach, suspected to be by [Lazarus Group](https://coingeek.com/coinex-55m-attack-reveals-north-korea-lazarus-group-cyber-espionage/) (state-linked) | - [SlowMist](https://x.com/SlowMist_Team/status/1701919426009035190)<br />[TRM Labs - Inside North Korea's Crypto Heists: $200M in Crypto Stolen in 2023; Over $2B in the Last Five Years](https://www.trmlabs.com/resources/blog/inside-north-koreas-crypto-heists) |
| **Huobi**           | 2023     | $7.9 million                        | Hot wallet breached                                          | -[Halborn - EXPLAINED: THE HUOBI EXCHANGE HACK (SEPTEMBER 2023)](https://www.halborn.com/blog/post/explained-the-huobi-exchange-hack-september-2023) |
| **Lykke**           | 2024     | ~US$22.8 million                    | Hot wallet breach                                            | - [twentyessex.com - Out of Lykke – successful appointment of provisional liquidators and liquidators of UK cryptocurrency exchange](https://www.twentyessex.com/out-of-lykke-successful-appointment-of-provisional-liquidators-and-winding-up-of-a-uk-cryptocurrency-exchange/)<br />- [twentyessex.com - Out of Lykke – successful appointment of provisional liquidators and liquidators of UK cryptocurrency exchange](https://www.twentyessex.com/out-of-lykke-successful-appointment-of-provisional-liquidators-and-winding-up-of-a-uk-cryptocurrency-exchange/) |
| **Swissborg**       | 2025     |                                     | Staking                                                      | - [Halborn - EXPLAINED: THE SWISSBORG HACK (SEPTEMBER 2025)](https://www.halborn.com/blog/post/explained-the-swissborg-hack-september-2025) |

See also [Hacken Lazarus group](https://hacken.io/discover/lazarus-group/)

### Details

#### Mt. Gox hack

 **Bitcoin Core client’s `wallet.dat` encryption** feature.

- Early Bitcoin wallets were stored in a file called **`wallet.dat`**.
- This file contained **private keys in plaintext**, so if an attacker got a copy of it, they could immediately spend your coins.
- In **August 2011**, Bitcoin Core (then just called the Bitcoin client) released **version 0.4.0**, which introduced **wallet encryption**.
  - Users could now encrypt `wallet.dat` with a passphrase.
  - Spending coins required unlocking the wallet with that passphrase.

##### Why This Matters for Mt. Gox

- The Mt. Gox incident started in **June 2011**, *before* this feature existed.
- That means Mark Karpelès didn’t have a built-in way to encrypt the exchange’s wallets against theft at the time.
- He could have built custom protections (segmentation, manual cold storage, encrypted containers like TrueCrypt), but the **official Bitcoin client itself didn’t yet support wallet encryption**.
  - The "new" functionality was the **wallet encryption option in Bitcoin Core (v0.4.0, August 2011)**.


Reference:

- [Bitcoin core - Wallet encryption](https://bitcoincore.academy/wallet-encryption.html)
- [Should I be using the "encrypt wallet" feature in Bitcoin Core?](https://bitcoin.stackexchange.com/questions/101417/should-i-be-using-the-encrypt-wallet-feature-in-bitcoin-core)
- ChatGPT

#### Quadriga CX

Quadriga later gained international attention when, on January 14, 2019, it announced its founder Gerald Cotten had died in India in December 2018, leaving Quadriga owing 76,000 clients a combined $215 million (Canadian dollars).

Most news reported that the founder of Quadriga had died without sharing the passwords to the cold storage of virtual assets held by Quadriga, which meant that the client assets recorded in that storage were inaccessible

However, the Ontario Securities Commission later found that that inaccessibility of cold storage did not explain the shortfall at all; rather, Quadriga CX had been operating as a classic Ponzi scheme, paying off older debts to clients with new incoming funds, and even before Mr. Cotten's death, Quadriga simply did not have sufficient assets to support its clients’ holdings

Reference: [Overview Report – Quadriga CX](https://ag-pssg-sharedservices-ex.objectstore.gov.bc.ca/ag-pssg-cc-exh-prod-bkt-ex/246%20-%20Overview%20Report%20-%20Quadriga%20CX%20Final.pdf)

------

### Observed Patterns and Lessons

- **Hot Wallet Vulnerability**: Many of these attacks succeeded because a large portion of funds were kept in hot wallets without sufficient protection.
- **Lack of Multi-signature Safeguards**: The absence of multi-signature access control contributed to several breaches.
- **Insider and Governance Failures**: Incidents like QuadrigaCX and FTX show that human factors and governance failures can be as damaging as technical breaches.
- **Phishing and Social Engineering**: Attacks on platforms like Binance involved compromising user or employee credentials via phishing.

## Conclusion

Exchanges face multiple types of threats, including external attacks, insider misuse, and technical vulnerabilities.

- **External threats** include hacking incidents that target hot wallets, phishing campaigns, or denial-of-service attacks.
- **Internal threats** stem from mismanagement or insider abuse of administrative privileges.
- **Operational risks** often relate to inadequate key management, insecure APIs, or poorly designed smart contracts.

The incidents from 2014 to 2025 show where these threats turned into losses:

- **Hot wallets** were the entry point of most thefts in the table (Mt. Gox, Coincheck, KuCoin, BitMart, CoinEx, Huobi, Lykke), often with a large share of funds online and no multi-signature control.
- **Credentials** were the entry point of the 2019 Binance breach, where phishing and stolen API keys let the attackers bypass two-factor authentication.
- **Governance failures** caused losses without any hack, and the largest one in the table: QuadrigaCX's founder had sole control of the wallets and ran the platform as a Ponzi scheme, and FTX left a shortfall of about $8B through misuse of customer funds.
- **The usual responses** are cold storage for most assets, multi-signature approval, bug bounties, KYC/AML compliance, insurance and third-party penetration tests, while regulators in the United States, the European Union, Singapore and Japan set security and transparency requirements.
- **Decentralized exchanges** remove custodial theft because users keep their keys, and replace it with smart contract risk.

The diagram summarises these claims: who holds the keys, the three classes of threat with the incidents that illustrate them, and the responses the industry adopted.

```mermaid
flowchart TD
    K["Custodial exchange holds users' private keys"]
    K --> E["External attacks"]
    K --> I["Internal threats"]
    K --> O["Operational failures"]
    E --> E1["Hot wallet key theft: Mt. Gox, Coincheck, KuCoin, BitMart"]
    E --> E2["Phishing, stolen API keys, 2FA bypass: Binance 2019"]
    I --> I1["Founder or insider misuse: QuadrigaCX, FTX"]
    O --> O1["Weak key management, insecure APIs, code bugs"]
    E1 --> R["Responses: cold storage, multi-signature, bug bounties, audits"]
    E2 --> R
    O1 --> R
    I1 --> G["Governance and regulation: KYC/AML, supervision"]
    K -.-> D["Decentralized exchange: users keep keys, smart contract risk instead"]
```

The mindmap below summarizes the article.

![Mindmap of crypto exchange security covering the role of exchanges, the threat landscape, the attack surface, the industry response, regulation and the history of hacks]({{site.url_complet}}/assets/article/blockchain/2025-11-06-crypto-exchange-security-overview-mindmap.png)

## Annex

### Key Terms

The table defines the custody, attack and compliance terms used in the incident descriptions.

| Term | Definition |
|------|------------|
| **Private key** | The secret that authorizes spending from a cryptocurrency address; whoever holds it controls the funds. |
| **Custodial exchange** | A centralized platform that holds its users' private keys and assets on their behalf. |
| **Hot wallet** | A wallet whose keys sit on an internet-connected system, convenient for withdrawals and the most frequent target of exchange hacks. |
| **Warm wallet** | An intermediate wallet between hot and cold storage, such as the wallets compromised in the 2021 Liquid hack. |
| **Cold storage** | Keeping keys offline, disconnected from the internet; exchanges often keep 90% or more of their assets this way. |
| **Multi-signature wallet** | A wallet that requires several keys to authorize a transaction, removing a single point of failure. |
| **API key** | A credential that lets a program act on an exchange account; its compromise was part of the 2019 Binance breach. |
| **Two-factor authentication (2FA)** | A login check that requires a second factor besides the password; the Binance attackers bypassed it. |
| **Phishing** | A social engineering attack that tricks employees or users into revealing credentials. |
| **Insider threat** | An employee, contractor or founder who misuses privileged access, as in the QuadrigaCX collapse. |
| **Supply chain compromise** | A vulnerability introduced through a third-party service, software update or hardware component. |
| **Distributed denial of service (DDoS)** | Flooding an exchange's infrastructure to disrupt trading and withdrawals, usually without direct financial loss. |
| **KYC / AML** | Know Your Customer and Anti-Money Laundering practices, which identify clients and trace funds to reduce fraud. |
| **Decentralized exchange (DEX)** | An exchange without central custody of assets, which removes custodial theft but exposes users to smart contract exploits. |
| **Ponzi scheme** | A fraud that pays earlier clients with new deposits; the Ontario Securities Commission found that QuadrigaCX operated this way. |
| **Wallet encryption (`wallet.dat`)** | Passphrase protection of the Bitcoin client's key file, introduced in version 0.4.0 in August 2011, after the start of the Mt. Gox incident. |

## Frequently Asked Questions

**Q: What is the difference between a hot, a warm and a cold wallet on an exchange?**

A hot wallet keeps its keys on an internet-connected system so that withdrawals can be processed automatically. A cold wallet keeps them offline, and a warm wallet sits in between. Most thefts in the incident table reached hot wallets, and the 2021 Liquid hack reached warm wallets.

**Q: Why does a multi-signature wallet not always stop a theft?**

A multi-signature wallet only removes the single point of failure if the keys are independent. The 2016 Bitfinex attack exploited a vulnerability in the multi-signature system provided by BitGo, so the protection was bypassed rather than broken key by key.

**Q: Was QuadrigaCX's loss caused by the founder's death and the lost cold storage passwords?**

No. Most news reports said so, but the Ontario Securities Commission found that the inaccessible cold storage did not explain the shortfall. Quadriga had operated as a Ponzi scheme, paying older clients with new deposits, and did not have enough assets to cover client holdings even before Gerald Cotten's death.

**Q: How do insider and governance failures compare with technical hacks in this history?**

The article's incidents show that they can be as damaging. QuadrigaCX owed about CAD 215 million to its clients and FTX left a shortfall of about $8B, both through fraud and mismanagement and without any external attacker. FTX's shortfall is the largest loss in the table.

**Q: Which practices address which threats?**

The article lists them as one set of industry responses:

- **Cold storage** limits what a hot wallet compromise can reach, since most assets (often 90% or more) stay offline.
- **Multi-signature approval** means that one stolen key is not enough to move funds.
- **Bug bounties, penetration tests and audits** look for code and platform vulnerabilities before attackers do.
- **KYC/AML compliance and insurance** reduce fraud, improve traceability and cover part of the losses.

The QuadrigaCX and FTX cases show that these controls do not help when the people running the exchange misuse customer funds, which is why the article treats governance as a failure of its own.

**Q: Why could Mt. Gox not rely on the Bitcoin client to encrypt its wallets?**

Early Bitcoin wallets stored private keys in plaintext in `wallet.dat`, and wallet encryption only arrived with version 0.4.0 in August 2011. The Mt. Gox incident started in June 2011, before that feature existed, so any protection had to be built by the exchange itself.

## Gaps

The points below are open in the article or its sources and are worth checking before relying on it.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| The `wallet.dat` section lists "ChatGPT" among its references. | A model's answer is not a source, so the dates and the plaintext-storage claim rest on the two other links only. | Check version 0.4.0 and its release date against the Bitcoin Core release notes, and confirm the claims with [Bitcoin core - Wallet encryption](https://bitcoincore.academy/wallet-encryption.html). |
| The article dates the Mt. Gox hack to 2014 in the threat list and the table, while the details section says the incident started in June 2011. | A reader cannot tell whether 2014 is the date of the theft, of its discovery or of the bankruptcy. | The timeline in the [justice.gov press release](https://www.justice.gov/archives/opa/pr/russian-nationals-charged-hacking-one-cryptocurrency-exchange-and-illicitly-operating-another). |
| The FTX row has no reference, and the SwissBorg row gives no loss amount. | The $8B shortfall and the SwissBorg cause ("Staking") cannot be checked from the article. | The FTX bankruptcy and court filings; [Halborn - EXPLAINED: THE SWISSBORG HACK (SEPTEMBER 2025)](https://www.halborn.com/blog/post/explained-the-swissborg-hack-september-2025) for the amount. |
| The "often 90%+" share of assets in cold storage has no cited source. | The figure appears in the body and in Key Terms as a typical value. | Exchange proof-of-custody disclosures or a custody industry report. |
| The regulatory paragraph names the United States, the European Union, Singapore and Japan without citing a framework. | The claim cannot be checked or dated. | MiCA for the EU (see the related MiCA articles below) and each regulator's exchange rules. |
| The BitMart reference titled "Post-Incident Forensics Bounty Hunt" links to a HackenProof company page, and the Lykke reference is listed twice. | The link may not show the content its title announces. | Open the [HackenProof page](https://hackenproof.com/companies/bitmart-exchange) and replace it with BitMart's own statement if needed. |
| The prerequisites (custody, hot, warm and cold wallets, multi-signature, API keys and 2FA, DEXs) come from general knowledge rather than from the cited sources. | Background added without a source should be checked once. | [Crypto Wallets Explained - Types, Risks, and How to select it]({{site.url_complet}}/2024/10/08/crypto-wallet-introduction/) and the other site articles they link. |
| The cover mindmap lists "Proof of reserves", which the body does not discuss. | The cover image announces a topic the reader will not find. | Add a paragraph on proof of reserves with a source, or remove the node from the mindmap. |

## References

### Incident sources: authorities and exchanges

- [justice.gov - Russian Nationals Charged With Hacking One Cryptocurrency Exchange and Illicitly Operating Another](https://www.justice.gov/archives/opa/pr/russian-nationals-charged-hacking-one-cryptocurrency-exchange-and-illicitly-operating-another)
- [bitfinex - 2016 Security Breach Bitcoin Recovery](https://support.bitfinex.com/hc/en-us/articles/4417401349657-2016-Security-Breach-Bitcoin-Recovery-Frequently-Asked-Questions-FAQ)
- [ice.gov - Bitfinex Hacker Sentenced in Money Laundering Conspiracy Involving Billions in Stolen Cryptocurrency](https://www.ice.gov/news/releases/bitfinex-hacker-sentenced-money-laundering-conspiracy-involving-billions-stole)
- [justice.gov - 2016 Bitfinex Hack](https://www.justice.gov/usao-dc/2016-bitfinex-hack)
- [osc.ca - QuadrigaCX: A Review by Staff of the Ontario Securities Commission](https://www.osc.ca/quadrigacxreport/)
- [osc.ca - Downfall of Quadriga](https://www.osc.ca/quadrigacxreport/downfall-of-quadriga.html)
- [Overview Report – Quadriga CX](https://ag-pssg-sharedservices-ex.objectstore.gov.bc.ca/ag-pssg-cc-exh-prod-bkt-ex/246%20-%20Overview%20Report%20-%20Quadriga%20CX%20Final.pdf)
- [Binance Security Breach Update](https://www.binance.com/en/support/announcement/detail/360028031711)
- [Kucoin - The Latest Updates About the KuCoin Security Incident (Continually Updated)](https://www.kucoin.com/announcement/en-the-latest-updates-about-the-kucoin-security-incident)
- [Bitmart - Bitmart Post-Incident Forensics Bounty Hunt](https://hackenproof.com/companies/bitmart-exchange)
- [Atomic Wallet - June 3rd Event Statement](https://atomicwallet.io/blog/articles/june-3rd-event-statement)
- [twentyessex.com - Out of Lykke – successful appointment of provisional liquidators and liquidators of UK cryptocurrency exchange](https://www.twentyessex.com/out-of-lykke-successful-appointment-of-provisional-liquidators-and-winding-up-of-a-uk-cryptocurrency-exchange/)

### Analyses and press

- [darknetdiaries - EP 9: The Rise and Fall of Mt. Gox](https://darknetdiaries.com/transcript/9/)
- [ScienceDirect - How cryptocurrency is laundered: Case study of Coincheck hacking incident](https://www.sciencedirect.com/science/article/pii/S2665910721000724)
- [Taurus - How (Not) To Store Digital Assets: Lessons From 5 Crypto Custody Disasters](https://www.taurushq.com/blog/how-not-to-store-digital-assets-lessons-from-5-crypto-custody-disasters/)
- [Chainalysis - The KuCoin Hack: What We Know So Far and How the Hackers are Using DeFi Protocols to Launder Stolen Funds](https://www.chainalysis.com/blog/kucoin-hack-2020-defi-uniswap/)
- [BBC - The real victims of mass crypto-hacks that keep happening](https://www.bbc.com/news/technology-58331959)
- [Fireblocks - Revisiting the Liquid exchange hack: Lessons for organizations working with MPC](https://fireblocks.com/blog/revisiting-the-liquid-exchange-hack-3-lessons-for-organizations-working-with-mpc/)
- [TRM Labs - Liquid Hack: The Second Time Around](https://www.trmlabs.com/resources/blog/liquid-hack-the-second-time-around)
- [Wired - Security News This Week: Hackers Stole Over $90M From Japan's Liquid Crypto Exchange](https://www.wired.com/story/liquid-crypto-hack-census-breach-apple-leaks-security-news/)
- [BBC - BitMart: Crypto-exchange loses $150m to hackers](https://www.bbc.com/news/technology-59549606)
- [CoinGeek - CoinEx 55M attack reveals North Korea Lazarus Group cyber espionage](https://coingeek.com/coinex-55m-attack-reveals-north-korea-lazarus-group-cyber-espionage/)
- [SlowMist on CoinEx (on X)](https://x.com/SlowMist_Team/status/1701919426009035190)
- [TRM Labs - Inside North Korea's Crypto Heists: $200M in Crypto Stolen in 2023; Over $2B in the Last Five Years](https://www.trmlabs.com/resources/blog/inside-north-koreas-crypto-heists)
- [Halborn - Explained: The Huobi Exchange Hack (September 2023)](https://www.halborn.com/blog/post/explained-the-huobi-exchange-hack-september-2023)
- [Halborn - Explained: The SwissBorg Hack (September 2025)](https://www.halborn.com/blog/post/explained-the-swissborg-hack-september-2025)
- [Hacken - Lazarus group](https://hacken.io/discover/lazarus-group/)

### Bitcoin wallet encryption

- [Bitcoin core - Wallet encryption](https://bitcoincore.academy/wallet-encryption.html)
- [Should I be using the "encrypt wallet" feature in Bitcoin Core?](https://bitcoin.stackexchange.com/questions/101417/should-i-be-using-the-encrypt-wallet-feature-in-bitcoin-core)

### Related articles

- [The Bybit Hack of February 2025 - One Blind-Signed delegatecall and the Largest Exchange Thefts Compared]({{site.url_complet}}/2026/10/30/bybit-hack-february-2025/)
- [Crypto Hacks of 2018 - Coincheck, BitGrail and the Year of Exchange Breaches]({{site.url_complet}}/2026/10/07/crypto-hacks-2018/)
- [Crypto Hacks of 2019 - Binance, Upbit, CoinBene and the EOS Casino Attacks]({{site.url_complet}}/2026/10/07/crypto-hacks-2019/)
- [Becoming a CASP Under MiCA — Authorisation, Capital and Custody Obligations (Title V)]({{site.url_complet}}/2026/09/17/mica-casp-authorisation-capital-custody/)
- [Market Abuse and Enforcement Under MiCA — Insider Dealing, Manipulation, Penalties and Supervision (Titles VI and VII)]({{site.url_complet}}/2026/09/17/mica-market-abuse-enforcement-supervision/)
