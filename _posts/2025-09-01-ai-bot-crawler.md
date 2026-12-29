---
layout: post
title: "AI Crawler bots (Claude, ChatGPT, Google) - Overview"
date:   2025-09-01
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: ai web
tags: ai crawler bot
description: AI crawler and fetcher bots of OpenAI, Anthropic, Google, Perplexity, Meta, Apple and Amazon, what each is used for, and how robots.txt can block AI training.
image: /assets/article/web/2025-09-01-ai-bot-crawler-mindmap.png
isMath: false
isMermaid: true
---

This article lists the bots that AI companies use to collect training data, to build search results and to fetch pages on behalf of a user, such as GPTBot, ClaudeBot or Google-Extended.

[TOC]

## What you need to know first

The tables below assume a few web mechanisms that the article names without explaining:

- **The robots.txt file.** A plain-text file served at the root of a site, standardized as the Robots Exclusion Protocol in [RFC 9309](https://www.rfc-editor.org/rfc/rfc9309), that tells crawlers which paths they may fetch. Each group starts with one or more `User-agent` lines naming a crawler, followed by rules such as `Disallow: /`, which forbids the whole site to that crawler.
- **Compliance is voluntary.** robots.txt is a request, not an access control: a well-behaved crawler reads it and follows it, but nothing technically stops a client that ignores it. Blocking a client for real requires server-side measures, for example filtering by IP address, which is why several vendors publish the IP ranges of their bots.
- **User-agent strings and product tokens.** Every HTTP request carries a `User-Agent` header identifying the client, such as the full `GPTBot/1.1` string quoted in the OpenAI table. robots.txt matches the short name (the product token) of that string; Google-Extended is a token used only in robots.txt, without a crawler of its own, that tells Google whether pages fetched by its regular crawlers may be used for its AI models.
- **Crawlers versus user-triggered fetchers.** A crawler visits pages on its own schedule, to build a training dataset or a search index. A user-triggered fetcher, such as `ChatGPT-User` or `Claude-User`, loads a page only when a user asks the assistant about it, and some vendors, Perplexity among them, state that such fetchers generally ignore robots.txt.

## Perplexity Crawlers

Perplexity runs two agents, one for its search results and one for fetches made when a user asks a question; neither is used to train foundation models. The descriptions are quoted from Perplexity's documentation.

| User Agent      | Description                                                  | Use  to train models | Use in search result | Use in user actions |
| --------------- | ------------------------------------------------------------ | -------------------- | -------------------- | ------------------- |
| PerplexityBot   | `PerplexityBot` is designed to surface and link websites in search results on Perplexity. It is not used to crawl content for AI foundation models. To ensure your site appears in search results, we recommend allowing `PerplexityBot` in your site’s `robots.txt` file and permitting requests from our published IP ranges listed below.  Full user-agent string: `Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)`  Published IP addresses: [https://www.perplexity.com/perplexitybot.json](https://www.perplexity.com/perplexitybot.json) | No                   | Yes                  | Probably            |
| Perplexity‑User | `Perplexity-User` supports user actions within Perplexity. When users ask Perplexity a question, it might visit a web page to help provide an accurate answer and include a link to the page in its response. `Perplexity-User` controls which sites these user requests can access. It is not used for web crawling or to collect content for training AI foundation models.  Full user-agent string: `Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Perplexity-User/1.0; +https://perplexity.ai/perplexity-user)`  Published IP addresses: [https://www.perplexity.com/perplexity-user.json](https://www.perplexity.com/perplexity-user.json)  Since a user requested the fetch, this fetcher generally ignores robots.txt rules. | No                   | No                   | Yes                 |

Reference: [docs.perplexity.ai/guides/bots](https://docs.perplexity.ai/guides/bots)

## OpenAI Crawlers (ChatGPT)

OpenAI separates search, user actions and training into three agents, so a site can block GPTBot and still appear in ChatGPT search. The descriptions are quoted from OpenAI's documentation.

| USER AGENT    | DESCRIPTION & DETAILS                                        | Use  to train models | Use in search result | Use in user actions |
| ------------- | ------------------------------------------------------------ | -------------------- | -------------------- | ------------------- |
| OAI-SearchBot | OAI-SearchBot is for search. OAI-SearchBot is used to link to and surface websites in search results in ChatGPT's search features. It is not used to crawl content to train OpenAI’s generative AI foundation models. To help ensure your site appears in search results, we recommend allowing OAI-SearchBot in your site’s robots.txt file and allowing requests from our published IP ranges below.  Full user-agent string will contain `; OAI-SearchBot/1.0; +https://openai.com/searchbot` | No                   | Yes                  | -                   |
| ChatGPT-User  | ChatGPT-User is for user actions in ChatGPT and Custom GPTs. When users ask ChatGPT or a CustomGPT a question, it may visit a web page with a ChatGPT-User agent. ChatGPT users may also interact with external applications via [GPT Actions](https://platform.openai.com/docs/actions/introduction). ChatGPT-User is not used for crawling the web in an automatic fashion, nor to crawl content for generative AI training. | No                   | -                    | Yes                 |
| GPTBot        | GPTBot is used to make our generative AI foundation models more useful and safe. It is used to crawl content that may be used in training our generative AI foundation models. Disallowing GPTBot indicates a site’s content should not be used in training generative AI foundation models.  Full user-agent string: `Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; GPTBot/1.1; +https://openai.com/gptbot` | Yes                  | -                    | -                   |

Reference: [platform.openai.com/docs/bots](https://platform.openai.com/docs/bots)

## Anthropic (Claude)

Anthropic also runs three agents, for training, user requests and search, and its documentation states what a site loses by disabling each one, quoted in the third column.

| **Bot**          | **Use**                                                      | **What happens when you disable it**                         | Use  to train models | Use in search result | Use in user actions |
| ---------------- | ------------------------------------------------------------ | ------------------------------------------------------------ | -------------------- | -------------------- | ------------------- |
| ClaudeBot        | ClaudeBot helps enhance the utility and safety of our generative AI models by collecting web content that could potentially contribute to their training. | When a site restricts ClaudeBot access, it signals that the site's future materials should be excluded from our AI model training datasets. | Yes                  | -                    | -                   |
| Claude-User      | Claude-User supports Claude AI users. When individuals ask questions to Claude, it may access websites using a Claude-User agent. | Claude-User allows site owners to control which sites can be accessed through these user-initiated requests. Disabling Claude-User on your site prevents our system from retrieving your content in response to a user query, which may reduce your site's visibility for user-directed web search. | -                    | -                    | Yes                 |
| Claude-SearchBot | Claude-SearchBot navigates the web to improve search result quality for users. It analyzes online content specifically to enhance the relevance and accuracy of search responses. | Disabling Claude-SearchBot on your site prevents our system from indexing your content for search optimization, which may reduce your site's visibility and accuracy in user search results. | -                    | Yes                  | -                   |

Reference: [support.anthropic.com - Does Anthropic crawl data from the web, and how can site owners block the crawler?](https://support.anthropic.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler)



## Gemini (formerly Bard) / Vertex AI (Google)

### Google-Extended

> Today we’re announcing [Google-Extended](https://developers.google.com/search/docs/crawling-indexing/overview-google-crawlers), a new control that web publishers can use to manage whether their sites help improve[ Bard](https://bard.google.com/) and[ Vertex AI](https://cloud.google.com/vertex-ai) generative APIs, including future generations of models that power those products. By using Google-Extended to control access to content on a site, a website administrator can choose whether to help these AI models become more accurate and capable over time.

Reference: [blog.google - An update on web publisher controls](https://blog.google/technology/ai/an-update-on-web-publisher-controls/)

Bard, named in this 2023 announcement, has since been renamed Gemini. Google's crawler documentation now describes Google-Extended as the token that controls training and grounding for the Gemini models behind Gemini Apps and the Vertex AI API, and states that it does not affect a site's inclusion in Google Search.

Reference: [developers.google.com - Google's common crawlers](https://developers.google.com/search/docs/crawling-indexing/google-common-crawlers)

## Meta Web Crawlers



### Meta-ExternalAgent

> The Meta-ExternalAgent crawler crawls the web for use cases such as training AI models or improving products by indexing content directly.

Reference: [developers.facebook.com - Meta Web Crawlers](https://developers.facebook.com/docs/sharing/webmasters/web-crawlers/)



## Apple (Applebot)

### Applebot-Extended

The data crawled by Applebot may also be used to help train Apple foundation models powering generative AI features across Apple products, including Apple Intelligence, Services, and Developer Tools. Web publishers can opt-out from having their content used to train generative foundation models by disallowing [Applebot-Extended](https://support.apple.com/en-us/119829#extended) in the robots.txt file.

Reference: [support.apple.com - About Applebot](https://support.apple.com/en-us/119829)

## Amazonbot

Amazonbot is used to improve Amazon products and services, and Amazon states that the content it collects may be used to train Amazon AI models. Amazon also runs two other agents that do not crawl content for generative AI training: Amzn-SearchBot, for search experiences such as Alexa, and Amzn-User, for user-initiated requests.

See [developer.amazon.com - About Amazonbot](https://developer.amazon.com/amazonbot)

## Robots.txt

Example of robots.txt to forbid AI training bot but allows bot use for user interactions

```
User-agent: GPTBot
Disallow: /
User-agent: Google-Extended
Disallow: /
User-agent: ClaudeBot
Disallow: /
User-agent: Applebot-Extended
Disallow: /
User-agent: Meta-ExternalAgent
Disallow: /
User-agent: Amazonbot
Disallow: /
```

## Conclusion

AI vendors run separate agents for separate purposes, and each one is matched by its own name in robots.txt, so a site can refuse AI training without leaving AI search or blocking the fetches its readers ask for.

- **Training crawlers** collect content that may be used to train models: GPTBot, ClaudeBot, Meta-ExternalAgent and Amazonbot. Google-Extended and Applebot-Extended are names disallowed in robots.txt to keep pages crawled by Google's and Apple's regular crawlers out of their AI models; Google states that Google-Extended does not affect inclusion in Google Search.
- **Search crawlers** index pages for an assistant's search results: PerplexityBot, OAI-SearchBot, Claude-SearchBot and Amzn-SearchBot. Perplexity, OpenAI and Amazon state that theirs are not used for training. Anthropic warns that disabling its search crawler may reduce a site's visibility in user search results.
- **User-triggered fetchers** load a page only when a user asks about it: Perplexity-User, ChatGPT-User, Claude-User and Amzn-User. Perplexity states that its fetcher generally ignores robots.txt rules, since a user requested the fetch.
- **robots.txt is a request.** The example in this article disallows six training agents and names no search crawler or fetcher. Blocking a client that ignores it takes server-side filtering, for which Perplexity and OpenAI publish the IP ranges of their bots.

The diagram summarises the three kinds of agents, examples of each, and what a `Disallow` rule does for them.

```mermaid
flowchart TD
    Q["Which AI agent is visiting?"] --> T["Training crawler"]
    Q --> S["Search crawler"]
    Q --> U["User-triggered fetcher"]
    T --> T1["GPTBot, ClaudeBot, Meta-ExternalAgent, Amazonbot"]
    T --> T2["Tokens only: Google-Extended, Applebot-Extended"]
    S --> S1["PerplexityBot, OAI-SearchBot, Claude-SearchBot, Amzn-SearchBot"]
    U --> U1["Perplexity-User, ChatGPT-User, Claude-User, Amzn-User"]
    T1 --> R1["Disallow keeps content out of training"]
    T2 --> R1
    S1 --> R2["Disallow may reduce visibility in AI search"]
    U1 --> R3["Robots.txt may be ignored: filter by published IP ranges"]
```

The mindmap below summarizes the article.

![Mindmap of AI crawler bots grouped by vendor (OpenAI, Anthropic, Google, Meta, Apple, Perplexity and Amazon) with a branch on robots.txt control and training opt-out versus search indexing]({{site.url_complet}}/assets/article/web/2025-09-01-ai-bot-crawler-mindmap.png)

## Annex

### Key Terms

The terms below cover the robots.txt mechanism and the kinds of agents the tables distinguish.

| Term | Definition |
|------|------------|
| **robots.txt** | A plain-text file at the root of a site that tells crawlers which paths they may fetch, standardized as the Robots Exclusion Protocol in RFC 9309. |
| **User-agent line** | The robots.txt line that names the crawler a group of rules applies to, such as `User-agent: GPTBot`. |
| **Disallow** | The robots.txt rule that forbids a path to the named crawler; `Disallow: /` forbids the whole site. |
| **User-Agent header** | The HTTP request header identifying the client, whose full string for each bot is given in the vendors' tables. |
| **Product token** | The short name of a crawler that robots.txt matches, such as `GPTBot` in the string `GPTBot/1.1`. |
| **Training crawler** | An agent that collects web content which may be used to train AI models, such as GPTBot or ClaudeBot. |
| **Search crawler** | An agent that indexes pages to surface and link them in an assistant's search results, such as OAI-SearchBot or PerplexityBot. |
| **User-triggered fetcher** | An agent that loads a page only when a user asks the assistant about it, such as ChatGPT-User or Claude-User. |
| **Google-Extended** | A robots.txt token, with no crawler of its own, that controls whether pages fetched by Google's crawlers may be used for its Gemini models; it does not affect Google Search. |
| **Applebot-Extended** | The name disallowed in robots.txt to opt out of having content crawled by Applebot used to train Apple's foundation models. |
| **Published IP ranges** | Lists of addresses that a vendor publishes for its bots, which let a server filter requests rather than rely on robots.txt. |

## Frequently Asked Questions

**Q: Which agent should a site disallow to keep its content out of OpenAI's model training while staying in ChatGPT search?**

GPTBot. OpenAI states that disallowing GPTBot indicates the content should not be used to train its generative AI foundation models, while OAI-SearchBot, a separate agent, surfaces sites in ChatGPT's search features and is not used for training.

**Q: What is the difference between ClaudeBot, Claude-SearchBot and Claude-User?**

They serve three different purposes:

- **ClaudeBot** collects web content that may contribute to training Anthropic's models; restricting it excludes the site's future content from training datasets.
- **Claude-SearchBot** indexes content to improve the relevance of search responses.
- **Claude-User** fetches a page when a user asks Claude a question; disabling it prevents Claude from retrieving the site's content in response to a user query.

**Q: Does disallowing Google-Extended remove a site from Google Search?**

No. Google-Extended is a token used only in robots.txt, without a crawler of its own. Google's crawler documentation states that it controls training and grounding for the Gemini models and does not affect a site's inclusion in Google Search.

**Q: Why might a `Disallow` rule not stop Perplexity-User?**

Perplexity-User fetches a page because a user asked a question, and Perplexity states that, since a user requested the fetch, it generally ignores robots.txt rules. A site that wants to block it has to filter requests on the server, for example against the IP addresses Perplexity publishes for that agent.

**Q: Is robots.txt enough to keep a crawler out of a site?**

Only for crawlers that choose to follow it. robots.txt is a request, not an access control: nothing technically stops a client that ignores it. Blocking such a client takes server-side measures such as IP filtering, which is why several vendors publish the IP ranges of their bots.

**Q: What does the example robots.txt of this article leave allowed?**

It disallows the whole site to six agents used for training: GPTBot, Google-Extended, ClaudeBot, Applebot-Extended, Meta-ExternalAgent and Amazonbot. It names no search crawler and no user-triggered fetcher, so OAI-SearchBot, Claude-SearchBot, PerplexityBot, ChatGPT-User or Claude-User are not restricted by it.

## Gaps

The tables reproduce the vendors' own pages, which change often; the points below are open.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The date on which each vendor page was read is not recorded, and the vendors add, rename and reclassify agents. | A table that was right when written may no longer match the vendor's page. | Re-read [Perplexity's bots guide](https://docs.perplexity.ai/guides/bots), [OpenAI's bots page](https://platform.openai.com/docs/bots) and [Anthropic's crawler article](https://support.anthropic.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler), and date each table. |
| The "Probably" in the user-actions column for PerplexityBot is the author's estimate; Perplexity describes PerplexityBot as a search crawler and lists Perplexity-User for user actions. | A reader may take the estimate for the vendor's statement. | [Perplexity's bots guide](https://docs.perplexity.ai/guides/bots). |
| The example robots.txt blocks Amazonbot, which the article says is used to improve Amazon products and services as well as to train models. | Disallowing it may affect more than AI training. | [Amazon's Amazonbot page](https://developer.amazon.com/amazonbot). |
| The Meta section covers only Meta-ExternalAgent, while the cited page lists Meta's web crawlers in general. | Other Meta agents and their robots.txt behaviour are not covered. | [Meta Web Crawlers](https://developers.facebook.com/docs/sharing/webmasters/web-crawlers/). |
| The article does not say whether Amzn-SearchBot, Amzn-User, Meta-ExternalAgent and Applebot follow robots.txt; only Perplexity states the behaviour of its user-triggered fetcher. | The conclusion's split between training, search and user fetchers rests on the vendors' descriptions, which differ in what they promise. | The Amazon, Meta and Apple pages cited above and in [Apple's Applebot page](https://support.apple.com/en-us/119829). |
| The background points in "What you need to know first" (RFC 9309, product tokens, voluntary compliance) come from general knowledge and the vendors' pages, not from a reading of the RFC. | A mistake there would mislead a reader before the tables. | [RFC 9309](https://www.rfc-editor.org/rfc/rfc9309). |

## References

- [RFC 9309, Robots Exclusion Protocol](https://www.rfc-editor.org/rfc/rfc9309)
- [docs.perplexity.ai/guides/bots](https://docs.perplexity.ai/guides/bots)
- [platform.openai.com/docs/bots](https://platform.openai.com/docs/bots)
- [support.anthropic.com - Does Anthropic crawl data from the web, and how can site owners block the crawler?](https://support.anthropic.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler)
- [blog.google - An update on web publisher controls](https://blog.google/technology/ai/an-update-on-web-publisher-controls/)
- [developers.google.com - Overview of Google crawlers and fetchers (user agents)](https://developers.google.com/crawling/docs/crawlers-fetchers/overview-google-crawlers), last updated 2026-06-12, accessed 2026-12-29 (the URL linked in the quoted announcement now redirects here)
- [developers.google.com - Google's common crawlers](https://developers.google.com/search/docs/crawling-indexing/google-common-crawlers)
- [developers.facebook.com - Meta Web Crawlers](https://developers.facebook.com/docs/sharing/webmasters/web-crawlers/)
- [support.apple.com - About Applebot](https://support.apple.com/en-us/119829)
- [developer.amazon.com - About Amazonbot](https://developer.amazon.com/amazonbot)

### Related articles

- [The Pyramid of Pain in Cybersecurity]({{site.url_complet}}/2024/11/28/pyramid-of-pain/)
- [Security in Claude Code: Architecture, Safeguards, and Best Practices]({{site.url_complet}}/2026/01/13/claude-code-security/)
