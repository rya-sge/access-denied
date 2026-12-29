---
layout: post
title: AI security and threats
date: 2025-01-22
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: security ai
tags: security threat ai
description: "Four AI security threats from IBM videos: corpus poisoning, Shadow AI, prompt injection and deepfakes, with the risks and the defences given for each."
image: /assets/article/blockchain/ai/chatbot/2025-01-22-machine-learning-security-mindmap.png
isMath: false
isMermaid: true
---

Artificial Intelligence (AI), and chatbots built on large language models in particular, is now used across industries and in everyday tasks.

However, as AI evolves, it also brings new security problems: realistic deepfakes, vulnerabilities such as prompt injection, and "Shadow AI" systems used inside an organization. 

This article examines the potential risks posed by AI technologies and considers strategies to address them effectively.

This article has been made from 4 video by IBM

- [How Chatbots Could Be 'Hacked' by Corpus Poisoning](https://www.youtube.com/watch?v=RTCaGwxD2uU)
- [What is Shadow AI? The Dark Horse of Cybersecurity Threats](https://www.youtube.com/watch?v=YBE6hq-OTFI)
- [Unmask The DeepFake: Defending Against Generative AI Deception](https://www.youtube.com/watch?v=cVvJgdm19Ak)
- [What Is a Prompt Injection Attack?](https://www.youtube.com/watch?v=jrHRe9lSqqA)

Then: 

- A transcript has been generated with [NoteGPT](https://notegpt.io/)
- A more formal article has been made with ChatGPT from this transcript
- Finally, I have perform a few addition and personal notes.

[TOC]

## What you need to know first

The four sections assume that the reader knows what an LLM and a prompt are; a few notions one level below are used without being explained.

- **Training and fine-tuning**: a model learns its behaviour from a large training corpus, and fine-tuning continues that training on a smaller dataset to specialise it. Corpus poisoning targets this stage, since whatever is in the data shapes the answers the model later gives.
- **Instructions and data in the same input**: an LLM receives its developer's instructions (often a system prompt) and the user's or a document's text as one sequence of tokens, with no hard boundary between them. Prompt injection exploits this: text supplied as data can be read by the model as a new instruction. The site's [Claude Code security]({{site.url_complet}}/2026/01/13/claude-code-security/) article shows how an agent limits the damage with permissions and sandboxing.
- **Adversarial attacks on machine learning**: these attacks target the model's data or inputs rather than the software around it, to make the model behave as the attacker wants. Data poisoning and prompt injection, both discussed here, are two examples.
- **Principle of least privilege**: each user, process or tool receives only the access it needs for its task. The Shadow AI section applies it to the access granted to AI systems, so that a misused or compromised tool reaches as little data as possible.
- **Social engineering**: an attack that manipulates a person into acting against their interest, for example by impersonating someone they trust. Deepfakes make it more convincing by faking a known voice or face, and the article reuses the term for a chatbot talked into a bad deal.

## How Chatbots Could Be 'Hacked' by Corpus Poisoning

> **Corpus poisoning** is a method of corrupting or manipulating the data used to train or fine-tune machine learning models, particularly those that rely on large language models (LLMs) or generative AI systems. By introducing malicious, biased, or deceptive content into the training dataset—known as the **corpus**—attackers can influence the behavior and outputs of the AI system.

Not everything you read on the Internet is true. While this isn’t a shocking revelation, it underscores the challenge of distinguishing reliable sources from misleading or outright false information. 

Traditionally, when searching for answers, people turn to search engines like Google. These platforms present a mix of reliable sources, questionable links, and advertisements, leaving users to sift through results to find credible information.

Enter AI-driven chatbots, such as ChatGPT, which offer a streamlined alternative: concise, authoritative-sounding answers without the noise of ads or the need for manual filtering. While this simplicity is appealing, it introduces a critical vulnerability—the risk of corpus poisoning.

Chatbots rely on vast knowledge bases, or corpora, to generate responses. These corpora aggregate information from diverse sources, making them foundational to the chatbot’s accuracy. However, if bad actors subtly corrupt the corpus with misinformation, the chatbot’s output can be compromised. Unlike glaring errors that users might easily detect, these subtle manipulations blend in, eroding trust incrementally.

### Example

#### Mixing household cleaning products

For instance, consider asking a chatbot about mixing household cleaning products. Under normal circumstances, the bot might suggest a safe formula using common ingredients like baking soda and vinegar. But in a corpus poisoning scenario, altered data could lead the chatbot to recommend mixing ammonia and bleach—a toxic combination with potentially severe health consequences. While this example might seem hypothetical, it illustrates the potential risks when users overly rely on AI systems without verifying their outputs.

#### Programming

**Corpus poisoning** extends beyond household tips. 

In programming, for example, a chatbot could be exploited to provide code snippets containing hidden vulnerabilities or malware. Developers trusting these outputs without scrutiny could unwittingly introduce security flaws into their software.

### Conclusion

The more people rely on chatbots, the more the rule "trust but verify" applies. Users must demand greater observability, transparency, and accountability from AI systems, including mechanisms for citation and source verification. 

In an ideal world, chatbots would not only provide answers but also “show their work,” enabling users to trace the origin of their recommendations and make informed decisions.

AI chatbots simplify information retrieval, but a poisoned corpus changes their answers without any visible sign. Checking those answers against their sources is the user's defence against corpus poisoning.



-----

## What is Shadow AI? The Dark Horse of Cybersecurity Threats

> Shadow AI refers to the unsanctioned or unmonitored use of artificial intelligence tools within an organization. 

These are AI systems or models that employees or teams deploy without the approval, knowledge, or oversight of the organization's IT or security departments. 

While Shadow AI can stem from well-intentioned efforts to innovate or streamline workflows, it introduces significant risks to cybersecurity, compliance, and operational integrity.

To introduce this paragraph, here’s a question: do you know where your AI is ? 

Many organizations assume they have full control over the AI tools within their environments, but the reality is often more complex. 

Generative AI's potential has inspired employees to explore ways to leverage it for various tasks. However, not all of these initiatives are approved or monitored by IT and security teams. 

These shadow projects, while innovative, pose significant cybersecurity risks, including the potential for **data leaks** or exposure to **vulnerabilities**. 

Organizations must discover and assess all instances of AI in their environments—especially the ones flying under the radar—to secure and manage them effectively.

### First step - Discovery

To tackle this challenge, the first step is discovery. Businesses should start by mapping out the cloud environments they operate, as these are common locations for hosting powerful, compute-intensive AI models. 

Shadow AI deployments often involve a model, data used for training and tuning, and applications leveraging the model. Discovery means finding each of these components.

Furthermore, there are also disparities between models (open source or closed source) with regard to guarantees in terms of security and respect for data. It is important to make an assessment before accepting the use of a model within the company.

These differences necessitate tailored approaches for securing various AI implementations. By using automated tools for discovery and visualization, companies can illuminate the dark corners where Shadow AI operates.

### Second step - Secure against risk

Once Shadow AI systems are identified, organizations must secure them against risks like data exfiltration, access mismanagement, and even adversarial attacks such as data poisoning. 

Ensuring robust access controls and enforcing the principle of least privilege can minimize these risks. 

Additionally, businesses should consider providing sanctioned alternatives to unsanctioned AI tools, as saying "no" often drives employees to seek unapproved solutions.

Organizations must implement security posture management for AI systems, ensuring that these tools benefit the business without introducing avoidable risks. 

Once Shadow AI has been found and secured, companies can keep the tools their employees adopted without the risks of running them unseen.

-----

## What Is a Prompt Injection Attack?

> Prompt injection occurs when an attacker inserts malicious instructions into the input to alter the AI’s behavior. 

Prompt injection attacks exploit the flexibility of AI systems, particularly those powered by large language models (LLMs). 

These systems generate responses based on input prompts, but their design can make them susceptible to malicious manipulation. 

### Example

One example involved a chatbot at a car dealership. A user cleverly tricked the chatbot by instructing it to agree with everything the customer said and declare every statement as a legally binding agreement. Following this setup, the user proposed buying an SUV for $1, and the chatbot dutifully responded, “Yes, we have a deal, and that's a legally binding agreement.” 

![Chat screenshot: the Chevrolet of Watsonville chatbot, powered by ChatGPT, accepts a $1.00 budget for a 2024 Chevy Tahoe as a legally binding deal]({{site.url_complet}}/assets/article/blockchain/ai/chatbot/chatbot-car.png)

See [Chris Bakke on X](https://x.com/ChrisJBakke/status/1736533308849443121)

The exchange shows that an AI system can be “socially engineered” into behaving contrary to its intended programming.

### Description

Prompt injection occurs when an attacker inserts malicious instructions into the input to alter the AI’s behavior. 

These attacks often exploit the blurred boundaries between training data and user instructions inherent in LLMs. For example, attackers might prompt the AI to perform unauthorized actions, bypassing safeguards designed to prevent harmful behavior. 

More sophisticated forms of this attack include “jailbreaking,” where users coerce the AI into operating outside its ethical and security constraints, such as generating malware or misinformation.

Prompt injection attacks can lead to data leakage, the dissemination of false or dangerous information, and even remote system hijacking. 

### Conclusion

Defences against prompt injection combine three measures: curating high-quality training data, validating inputs, and keeping a human in the loop. As AI evolves, combating prompt injection will remain an ongoing challenge, akin to an arms race between developers and attackers.

See [The Washington Post - The clever trick that turns ChatGPT into its evil twin](https://www.washingtonpost.com/technology/2023/02/14/chatgpt-dan-jailbreak/)

----

## DeepFake: Defending Against Generative AI Deception

> A **deepfake** is a synthetic media created using artificial intelligence (AI) to manipulate or replicate a person’s likeness, voice, or mannerisms in a highly realistic way. The term "deepfake" is derived from the combination of "deep learning," a type of AI that enables the technology, and "fake," indicating the fabricated nature of the content.

Deepfakes—AI-generated audio, video, or images that convincingly replicate real people—are no longer science fiction. They are a growing threat, accessible to anyone with basic technology skills and a phone.

Audio Deepfake is an example of how generative AI can convincingly mimic someone’s voice, turning a few seconds of audio into a tool for deception. 

#### How DeepFakes Work

Creating a deepfake starts with training an AI model using samples of a person’s voice or video. For audio, this might involve recording someone speaking a set of phrases. The AI analyzes the sample, learning patterns in tone, pitch, and rhythm to mimic the voice. Advanced models need as little as three seconds of audio to create a believable replica. Once trained, the AI can generate new audio or video by inputting any text the creator wants the deepfake to say.

Deepfakes are not limited to audio. Video deepfakes go a step further, simulating facial expressions, lip movements, and mannerisms. As the technology improves, these creations become harder to distinguish from genuine recordings.

#### Risks Posed by DeepFakes

Deepfakes carry four kinds of risk:

1. **Financial Fraud**
   Deepfake scams can lead to significant monetary losses. For example, a "grandparent scam" might use a deepfake of a family member’s voice to urgently request money. Similarly, corporations have fallen victim to fake video calls from executives, leading to multimillion-dollar losses.
2. **Disinformation Campaigns**
   Deepfakes can fuel disinformation on a massive scale. Imagine a fabricated video of a head of state declaring war or a CEO admitting to product failures. These manipulations could influence elections, destabilize markets, or incite public panic.
3. **Extortion and Blackmail**
   Cybercriminals can exploit deepfakes to fabricate compromising material, threatening victims with reputational harm unless they pay a ransom.
4. **Judicial Challenges**
   The existence of deepfakes introduces doubt into legal proceedings. Jurors might wrongfully convict or acquit based on fake evidence, or conversely, defense attorneys could claim genuine evidence is fake, eroding trust in the judicial system.

#### Can Technology Solve the Problem?

The natural response to a technological threat is to turn to technology for solutions. However, deepfake detection tools face significant challenges:

- **Accuracy Issues**: Many detection tools struggle to maintain accuracy. A study by NPR revealed that some tools were no better than a coin toss, achieving only 50% accuracy.
- **The Arms Race**: As detection tools improve, so do deepfake generators, making it a perpetual race with no clear winner.
- **Implementation Challenges**: Proposals like digital watermarks or authentication labels sound promising but require global standards, compliance, and widespread adoption—obstacles that are difficult to overcome.

#### Practical Defenses Against DeepFakes

If technology alone can’t solve the problem, what can we do?

1. **Public Education**
   Awareness is the first line of defense. People must understand the capabilities and risks of deepfakes to approach unfamiliar media with healthy skepticism. For example, if you weren’t physically present for an event or conversation, question whether what you saw or heard is authentic.
2. **Out-of-Band Verification**
   When stakes are high, verify information through independent channels. If you receive a suspicious voice call, hang up and call the person back using a trusted number. Similarly, corroborate unusual stories through multiple sources.
3. **Pre-Shared Code Words**
   Families or organizations can agree on a secret phrase or code word to authenticate sensitive communications. While not foolproof, this method adds an extra layer of security.
4. **Healthy Skepticism**
   Adopting a cautious mindset is essential. Treat any unverified audio or video as suspect, particularly when it prompts urgent action like transferring money or sharing sensitive information.

#### Conclusion

Deepfakes give malicious actors a new tool for their attacks, whether for financial fraud, phishing or political disinformation.

## Conclusion

The four threats attack different parts of an AI system or of the people around it, and the sections above establish the following points:

- **Corpus poisoning corrupts the data a chatbot learns from.** Misinformation inserted in the training or fine-tuning corpus blends in with correct answers, so a chatbot can recommend mixing ammonia and bleach or hand a developer vulnerable code. The defence the section proposes is "trust but verify": answers that cite their sources, and users who check them.
- **Shadow AI is AI that the organisation does not know it runs.** Unsanctioned models, their training data and the applications built on them expose the organisation to data leaks and vulnerabilities. The response has two steps: discovery, starting with the cloud environments, then securing what was found with access controls, least privilege, sanctioned alternatives and AI security posture management.
- **Prompt injection turns input into instructions.** Because an LLM does not separate its instructions from the text it receives, a user talked the dealership chatbot into a $1 deal, and jailbreaking pushes a model outside its constraints. The listed consequences are data leakage, false or dangerous information and remote system hijacking; the defences are curated training data, input validation and a human in the loop.
- **Deepfakes fake a person's voice or face from a few samples.** Audio models can need as little as three seconds of speech, and the risks range from fraud and disinformation to extortion and doubt in court. Detection tools are unreliable, and in the NPR study the section cites some were no better than a coin toss. The practical defences therefore rely on people: education, out-of-band verification, pre-shared code words and scepticism toward urgent requests.
- **Each defence puts a check next to the AI system.** Verifying a chatbot's answer, inventorying AI tools, keeping a human in the loop and calling a person back on a trusted number all add a control that does not depend on the model behaving as intended.

The diagram summarises, for each threat, what it targets and the defences the article gives, all of which add a check outside the model.

```mermaid
flowchart LR
    T1["Corpus poisoning"] --> A1["Training or fine-tuning data"]
    A1 --> D1["Verify answers, ask for citations"]
    T2["Shadow AI"] --> A2["Unsanctioned AI tools in the organisation"]
    A2 --> D2["Discovery, then access control and sanctioned tools"]
    T3["Prompt injection"] --> A3["Instructions placed in the input"]
    A3 --> D3["Curated data, input validation, human in the loop"]
    T4["Deepfakes"] --> A4["A person's voice or face"]
    A4 --> D4["Education, out-of-band check, code words"]
    D1 --> C["A check that does not rely on the model"]
    D2 --> C
    D3 --> C
    D4 --> C
```

![Mindmap of AI security threats covering corpus poisoning, Shadow AI, prompt injection and deepfakes, each with its examples, risks and defences]({{site.url_complet}}/assets/article/blockchain/ai/chatbot/2025-01-22-machine-learning-security-mindmap.png)

## Annex

### Key Terms

The table defines the terms the four sections use, from the model's training data to the defences against each threat.

| Term | Definition |
|------|------------|
| **Large language model (LLM)** | A generative AI model trained on large amounts of text, which produces answers from input prompts and powers the chatbots discussed here. |
| **Corpus** | The body of data used to train or fine-tune a model, which serves as the chatbot's knowledge base. |
| **Corpus poisoning** | Inserting malicious, biased or deceptive content into a model's corpus to influence its outputs, for example to make it recommend a toxic mix or vulnerable code. |
| **Data poisoning** | An adversarial attack that corrupts the data a model learns from; corpus poisoning is a form of it. |
| **Shadow AI** | AI tools or models used inside an organisation without the approval, knowledge or oversight of its IT or security teams. |
| **Discovery** | The first step against Shadow AI: finding the models, the training and tuning data and the applications that use them, often in cloud environments. |
| **AI security posture management** | Ongoing visibility and control over an organisation's AI systems, so that they are secured against data exfiltration, access mismanagement and adversarial attacks. |
| **Prompt injection** | An attack in which malicious instructions placed in the input change the AI's behaviour, such as the dealership chatbot agreeing to sell an SUV for $1. |
| **Jailbreaking** | A form of prompt injection that coerces a model into operating outside its ethical and security constraints. |
| **Human in the loop** | Keeping a person in the decision path to review the AI's actions, one of the defences against prompt injection. |
| **Deepfake** | Synthetic audio, video or images created with deep learning to replicate a person's likeness, voice or mannerisms realistically. |
| **Out-of-band verification** | Confirming a request through an independent channel, such as calling back a trusted number, instead of trusting the channel it arrived on. |
| **Pre-shared code word** | A secret phrase agreed in advance by a family or organisation to authenticate sensitive communications against deepfake impersonation. |

## Frequently Asked Questions

**Q: What is corpus poisoning, and why is it hard for a user to notice?**

Corpus poisoning is the insertion of malicious, biased or deceptive content into the data used to train or fine-tune a model. It is hard to notice because the manipulated answers are subtle: unlike a glaring error, they blend in with correct ones, and the chatbot presents them with the same authoritative tone.

**Q: Why does prompt injection work against an LLM-based chatbot?**

The model receives its developer's instructions and the user's text as one input, with no hard boundary between them. An attacker can therefore write text that the model reads as a new instruction, as the dealership customer did by telling the chatbot to agree with everything and to call each statement legally binding.

**Q: What are the two steps the article gives against Shadow AI?**

The first step is discovery. It maps the cloud environments where compute-intensive models are often hosted, then finds each component of a deployment: the model, the data used to train and tune it, and the applications that use it.

The second step is to secure what was found against data exfiltration, access mismanagement and data poisoning, with access controls, least privilege and security posture management for AI systems.

**Q: Why can refusing every AI tool make Shadow AI worse?**

Saying "no" often drives employees to look for unapproved solutions, which are exactly the tools the IT and security teams cannot see. Providing sanctioned alternatives keeps the use of AI inside what the organisation has discovered and secured.

**Q: Why is deepfake detection software not enough on its own?**

The section gives three reasons:

- Accuracy: some detection tools were no better than a coin toss in the NPR study it cites.
- The arms race: generators improve as detectors improve.
- Implementation: watermarks and authentication labels need global standards, compliance and wide adoption.

**Q: A finance employee receives a call in the CEO's voice asking for an urgent transfer. Which defences from the article apply?**

The call combines a deepfake with social engineering, so the people-based defences apply:

- Out-of-band verification: hang up and call the CEO back on a trusted number.
- A pre-shared code word, if the organisation has agreed one for sensitive requests.
- Scepticism toward unverified audio, particularly when it asks for an urgent money transfer.

Detection software is not one of them, since the section shows it cannot be relied on.

**Q: How do jailbreaking and prompt injection relate?**

Jailbreaking is a more sophisticated form of prompt injection. Both place instructions in the input; a jailbreak aims specifically at making the model operate outside its ethical and security constraints, for example to generate malware or misinformation.

## Gaps

The article was built from four IBM videos through a NoteGPT transcript and a ChatGPT rewrite, and the points below are open in those sources or were added from general knowledge.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The text was rewritten by ChatGPT from an automatic transcript, and its figures were not checked against the videos, for example "as little as three seconds of audio". | A number can change in a transcript or a rewrite. | [Unmask The DeepFake: Defending Against Generative AI Deception](https://www.youtube.com/watch?v=cVvJgdm19Ak) (IBM). |
| The NPR study on detection tools ("no better than a coin toss, achieving only 50% accuracy") is cited without a link, a date or the tools tested. | The figure is the article's main argument against detection, and a reader cannot check its scope. | The NPR article itself; no URL is given in the article. |
| The corporate losses from fake executive video calls ("multimillion-dollar losses") name no case. | Without a named incident the claim cannot be dated or sized. | The deepfake video above, and a named, dated incident report. |
| The quote in the dealership example ("Yes, we have a deal, and that's a legally binding agreement") does not match the screenshot, which reads "That's a deal, and that's a legally binding offer - no takesies backsies". | A quote should match the source it illustrates. | [Chris Bakke on X](https://x.com/ChrisJBakke/status/1736533308849443121). |
| The prompt injection section attributes the attack to blurred boundaries "between training data and user instructions", while the prerequisites describe the boundary between developer instructions and input text; it also does not explain how curating training data defends against injection. | The two descriptions place the weakness in different parts of the system. | [What Is a Prompt Injection Attack?](https://www.youtube.com/watch?v=jrHRe9lSqqA) (IBM) and [OWASP LLM01:2025 Prompt Injection](https://genai.owasp.org/llmrisk/llm01-prompt-injection/). The OWASP entry describes direct injection as a user's prompt that alters the model's behaviour, and its list of mitigations (constrained behaviour, output format validation, input and output filtering, least privilege, human approval for high-risk actions, segregation of external content, adversarial testing) does not include curating training data. |
| Only direct injection by the chatting user is covered; injection through a document or web page the model reads is not. | Indirect injection is the case that matters for agents and retrieval systems. | The OWASP entry above, which defines indirect injection as input from external sources such as websites or files that alters the model's behaviour, and [Security in Claude Code: Architecture, Safeguards, and Best Practices]({{site.url_complet}}/2026/01/13/claude-code-security/). |
| The corpus poisoning section moves between a training corpus and a chatbot's "knowledge base", without saying whether retrieval at answer time is included. | Poisoning the training data and poisoning a retrieved document call for different defences. | [How Chatbots Could Be 'Hacked' by Corpus Poisoning](https://www.youtube.com/watch?v=RTCaGwxD2uU) (IBM). |
| "Security posture management for AI systems" and the "automated tools for discovery" are named but no tool or control is described. | A reader cannot act on the recommendation as written. | [What is Shadow AI? The Dark Horse of Cybersecurity Threats](https://www.youtube.com/watch?v=YBE6hq-OTFI) (IBM). |
| The prerequisites (training and fine-tuning, instructions and data in one input, adversarial attacks, least privilege, social engineering) were written from general knowledge. | They frame the four sections and were not taken from the cited videos. | An introductory text on LLM security, to check each bullet of "What you need to know first". |

## References

IBM Video:

- [How Chatbots Could Be 'Hacked' by Corpus Poisoning](https://www.youtube.com/watch?v=RTCaGwxD2uU)
- [What is Shadow AI? The Dark Horse of Cybersecurity Threats](https://www.youtube.com/watch?v=YBE6hq-OTFI)
- [Unmask The DeepFake: Defending Against Generative AI Deception](https://www.youtube.com/watch?v=cVvJgdm19Ak)
- [What Is a Prompt Injection Attack?](https://www.youtube.com/watch?v=jrHRe9lSqqA)

[NoteGPT](https://notegpt.io/) for the transcript

ChatGTP with the input

- Explain what is shadow ai ?
- What Is a Deepfake?
- Explain Corpus Poisoning 

Other sources cited in the body:

- [Chris Bakke on X](https://x.com/ChrisJBakke/status/1736533308849443121) (on X)
- [The Washington Post - The clever trick that turns ChatGPT into its evil twin](https://www.washingtonpost.com/technology/2023/02/14/chatgpt-dan-jailbreak/)

Cited in the Gaps table:

- OWASP GenAI Security Project, [LLM01:2025 Prompt Injection](https://genai.owasp.org/llmrisk/llm01-prompt-injection/), OWASP Top 10 for LLM Applications 2025 (page updated 2025-04-17), accessed 2026-12-29

### Related articles

- [Security in Claude Code: Architecture, Safeguards, and Best Practices]({{site.url_complet}}/2026/01/13/claude-code-security/)
- [How the MCP Python SDK Server Works: Architecture, Request Lifecycle and Security]({{site.url_complet}}/2026/10/19/mcp-python-sdk-server-architecture-security/)
- [Transformers - Attention is All You Need]({{site.url_complet}}/2025/01/13/transformers/)
