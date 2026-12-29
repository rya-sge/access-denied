---
layout: post
title: Transformers - Attention is All You Need
date:   2025-01-13
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: ai
tags: neural-network-architecture transformer cnn rnn
description: "How the transformer of Attention Is All You Need works: scaled dot-product and multi-head attention, positional encodings, and a comparison with RNNs and CNNs."
image: /assets/article/mlg/transformer-architecture-whitepaper.png
isMath: true
---

Transformers are a foundational neural network architecture widely used in modern machine learning, particularly for tasks in natural language processing (NLP), computer vision, and time-series analysis. 

Introduced in 2017 by Vaswani et al. in the seminal paper *"[Attention is All You Need](https://arxiv.org/abs/1706.03762) ([pdf](https://arxiv.org/pdf/1706.03762)),"* transformers address the limitations of earlier architectures by leveraging a self-attention mechanism to process sequential and structured data more effectively. 

This article explains the transformer architecture and how it works, and compares it with earlier models: perceptrons, recurrent neural networks (RNNs) and convolutional neural networks (CNNs).

Transformers are at the foundation of Bert and Chat GPT models

[TOC]

## What you need to know first

The article assumes a reader who knows what a neural network is, and uses a few mechanisms one level below that without explaining them.

- **Tokens and embeddings**: text is split into tokens (words or word pieces), and each token is mapped to a dense vector of numbers called an embedding. Everything the transformer computes, from positional encodings to attention, operates on these vectors.
- **Fully connected layer and activation function**: a fully connected (linear) layer multiplies its input by a weight matrix and adds a bias, and a non-linear activation such as ReLU, $$\max(0, x)$$, is applied between layers. The feed-forward block of each transformer layer is two such layers with a ReLU in between; [Perceptron - a simple, binary neural network architecture]({{site.url_complet}}/2024/11/25/perceptron-introduction/) covers the single-neuron case.
- **Training by gradient descent**: the network's weights are adjusted step by step in the direction that reduces a loss, using gradients propagated backwards through the layers. The vanishing and exploding gradient problems the article attributes to RNNs come from this process over long chains of steps; see [Gradient Descent in Machine Learning - Overview]({{site.url_complet}}/2025/04/09/gradient-descent-overview/).
- **Dot product as a similarity score**: the dot product of two vectors is large when they point in similar directions, which is why attention uses $$QK^T$$ to score how relevant each token is to another.
- **Sequence-to-sequence tasks**: tasks such as translation that turn one sequence into another of possibly different length, traditionally handled by an encoder that reads the input and a decoder that produces the output. The transformer keeps this encoder-decoder split and replaces the recurrent layers inside it.
- **Recurrent and convolutional networks**: the two earlier architectures the article compares against. A recurrent network processes a sequence step by step through a hidden state, and a convolutional network looks at fixed local windows of its input; the site covers both in [Recurrent Neural Networks (RNNs) - Overview]({{site.url_complet}}/2025/11/14/recurrent-neural-network-overview/) and [Convolutional Neural Networks (CNNs) - Overview]({{site.url_complet}}/2024/11/19/convolutional-neural-networks-overview/).




------

## What Is a Transformer?

A transformer is a neural network architecture designed to handle sequential data using a mechanism called **self-attention**. Unlike traditional architectures that process data sequentially or with fixed windows, transformers capture relationships across all elements in the sequence simultaneously, enabling them to model long-range dependencies effectively.

The key components of a transformer include:

1. **Multi-Head Self-Attention**: Allows the model to focus on different parts of the input sequence simultaneously.
2. **Positional Encoding**: Introduces order information to the input, which the attention mechanism alone does not preserve.
3. **Feed-Forward Networks (FFN)**: Fully connected layers applied to each position independently.
4. **Encoder-Decoder Structure** (for sequence-to-sequence tasks): The encoder processes the input sequence, and the decoder generates the output sequence.

   According to this [article](https://heidloff.net/article/foundation-models-transformers-bert-and-gpt/), BERT only uses `encoder`while GPT uses `decoder`

Transformers process input data in parallel, rather than sequentially, making them highly efficient and scalable for large datasets.

From [Attention is All You Need](https://arxiv.org/abs/1706.03762)

![Transformer architecture from the paper: an encoder stack of multi-head attention and feed-forward layers and a decoder stack with masked and encoder-decoder attention, each with add and norm steps, fed by embeddings plus positional encodings]({{site.url_complet}}/assets/article/mlg/transformer-architecture-whitepaper.png)

## How It Works: Step-by-Step

### Input Processing

The input sequence (e.g., a sentence) is tokenized and embedded into dense vectors. Positional encodings are added to these embeddings.

Since a transformer model contains no recurrence and no convolution, in order for the model to make use of the order of the sequence, we must inject some information about the relative or absolute position of the tokens in the sequence. 

To this end, the transformer architecture adds "positional encodings" to the input embeddings at the bottoms of the encoder and decoder stacks. The positional encodings have the same dimension model as the embeddings, so that the two can be summed.

### Attention mechanism

- Self-attention calculates a relevance score for each token with respect to all other tokens.
- Key, Query, and Value matrices are derived from the embeddings:
  - **Query**: Represents the current token being processed.
  - **Key**: Represents other tokens in the sequence.
  - **Value**: Contains the information to be aggregated.

####  Scaled Dot-Product Attention

With this method, the relevance score is computed as: 


$$
\begin{aligned}
\text{Attention}(Q, K, V) = \text{softmax}\left(\frac{QK^T}{\sqrt{d_k}}\right)V
\end{aligned}
$$

The input consists of queries and keys of dimension `dk` and Values of dimension `dv`. 

We compute the dot products of the query with all keys, divide each by the root of `dk`, and apply a `softmax` function to obtain the weights on the values. 

The function [softmax](https://en.wikipedia.org/wiki/Softmax_function) ensures that the attention scores are transformed into a valid probability distribution, with all values between 0 and 1 and the sum equal to 1.  See [Why do we use Softmax in Transformers?](https://medium.com/@maitydi567/why-do-we-use-softmax-in-transformers-fdfd50f5f4c1)

In practice, we compute the attention function on a set of queries simultaneously, packed together into a matrix Q. 

The keys and values are also packed together into matrices K and V . 

####  Other type of attention functions

The two most commonly used attention functions are additive attention, and dot-product (multiplicative) attention. 

- Dot-product attention is almost identical to the algorithm **Scaled Dot-Product Attention**, except for the scaling factor of  1/√dk . 

- Additive attention computes the compatibility function using a feed-forward network with a single hidden layer. While the two are similar in theoretical complexity, dot-product attention is much faster and more space-efficient.

### Parallel Attention

- Multiple attention heads capture various relationships in the sequence.
- Outputs from all heads are concatenated and passed through a linear layer.

### Feed-Forward Processing

Each position undergoes a fully connected layer for further feature extraction.

In addition to attention sub-layers, each of the layers in the encoders and decoders contains a fully connected feed-forward network, which is applied to each position separately and identically. This consists of two linear transformations with a ReLU activation in between. 


$$
\begin{aligned}
FFN(x) = max(0, xW_1 + b_1)W_2 + b_2
\end{aligned}
$$


While the linear transformations are the same across different positions, they use different parameters from layer to layer

### Encoder-Decoder Interaction

The decoder takes the encoder's output and applies cross-attention to integrate it with its own self-attention mechanism.

According to the paper: 

> - The queries come from the previous decoder layer, and the memory keys and values come from the output of the encoder. This allows every position in the decoder to attend over all positions in the input sequence. This mimics the typical encoder-decoder attention mechanisms in sequence-to-sequence models
> - The encoder contains self-attention layers. In a self-attention layer all of the keys, values and queries come from the same place, in this case, the output of the previous layer in the encoder. Each position in the encoder can attend to all positions in the previous layer of the encoder. 
> - Similarly, self-attention layers in the decoder allow each position in the decoder to attend to all positions in the decoder up to and including that position. 

### Output Generation

At inference, the decoder generates the target sequence step by step, feeding each generated token back as input for the next step. During training, it receives the true target sequence shifted right by one position (teacher forcing), and the masked self-attention prevents each position from seeing the tokens that follow it, so all positions are trained in parallel.

------

## Comparing Transformers to Other Architectures

### Perceptrons

Perceptrons are the simplest type of neural network, consisting of a single layer of neurons. They are primarily used for linear classification tasks.

- **Strengths**: Simple and interpretable.
- **Limitations**: Cannot model non-linear relationships without extending to multi-layer perceptrons (MLPs).

**Comparison with Transformers**:

- Perceptrons are static, whereas transformers dynamically adjust their focus across input data using self-attention.
- Transformers excel in modeling complex, non-linear relationships, while perceptrons are limited to basic tasks.

------

### Recurrent Neural Networks (RNNs)

RNNs are designed to process sequential data, such as time series and text, by maintaining a hidden state that captures past information.

- **Strengths**: Good for sequential tasks and short dependencies.
- **Limitations**: Struggle with long-term dependencies due to vanishing/exploding gradient problems, and they process data sequentially, leading to inefficiency.

**Comparison with Transformers**:

- **Parallelization**: Transformers process all sequence elements simultaneously based on self-attention mechanism, while RNNs must process them sequentially.
- **Long-Range Dependencies**: Transformers handle long-term relationships better using self-attention, whereas RNNs struggle as sequence length increases.
- **Efficiency**: Transformers are more computationally efficient for large datasets due to parallel processing.

------

### Convolutional Neural Networks (CNNs)

CNNs are specialized for image and spatial data, using convolutional layers to extract features like edges and textures.

- **Strengths**: Excellent for grid-like data (e.g., images) and local feature extraction.
- **Limitations**: Limited ability to capture global context in sequential or structured data.

**Comparison with Transformers**:

- CNNs focus on local patterns, while transformers use self-attention to capture global context.
- Recent advances, such as vision transformers (ViTs), have shown that transformers can outperform CNNs in image processing tasks by capturing long-range dependencies more effectively.

------

## Pros & Cons

### Advantages of Transformers

1. **Scalability**: Transformers can handle very large datasets, making them ideal for big data applications.
2. **Parallelization**: They process input data in parallel, unlike RNNs, which are sequential.
3. **Flexibility**: Transformers are highly adaptable to various tasks, from NLP to vision.
4. **Effectiveness with Pretraining**: Models like BERT and GPT leverage pretraining on massive datasets, leading to better performance in diverse applications.

------

### Limitations of Transformers

- **Computational Cost**: Self-attention mechanisms require significant memory and compute power, especially for long sequences.
- **Data Requirements**: Transformers need large amounts of data to train effectively, which may not be feasible for all applications.

------

## Conclusion

The transformer is the first sequence transduction model based entirely on attention: it keeps the encoder-decoder structure and replaces the recurrent layers most commonly used inside it with multi-headed self-attention.

- **Mechanism.** Tokens are embedded and summed with positional encodings, because attention alone does not preserve order. Scaled dot-product attention, $$\text{softmax}(QK^T/\sqrt{d_k})V$$, weighs every token against every other, several heads run in parallel, and a position-wise feed-forward network with a ReLU follows each attention sub-layer.
- **Decoder.** Cross-attention takes its queries from the decoder and its keys and values from the encoder output; masked self-attention lets every position be trained in parallel with teacher forcing, while inference stays step by step.
- **Against RNNs.** All positions are processed at once instead of sequentially, and long-range dependencies do not have to survive a long chain of recurrent steps with vanishing or exploding gradients.
- **Against CNNs and perceptrons.** Self-attention captures global context where a CNN looks at local patterns, and it adjusts its focus to the input where a perceptron is static; vision transformers apply the same idea to images.
- **Costs.** Self-attention needs significant memory and compute on long sequences, and transformers need large amounts of training data.
- **Descendants.** BERT keeps only the encoder and GPT only the decoder.

The diagram summarises the conclusion: what the transformer replaces in earlier architectures, the steps of its layers, and what self-attention gives and costs.

![Summary of the transformer: earlier perceptron, RNN and CNN designs, the transformer's embedding, attention, feed-forward and decoder steps, and the parallelism and global context it gives against its compute and data costs]({{site.url_complet}}/assets/article/mlg/2025-01-13-transformers-conclusion.png)

The architecture figure of the paper, shown earlier in the article, is also its cover image:

![Transformer architecture from the paper: an encoder stack of multi-head attention and feed-forward layers and a decoder stack with masked and encoder-decoder attention, each with add and norm steps, fed by embeddings plus positional encodings]({{site.url_complet}}/assets/article/mlg/transformer-architecture-whitepaper.png)

## Annex

### Key Terms

The table defines the terms the article relies on, from tokens and embeddings to the attention variants and the parts of the encoder-decoder structure.

| Term | Definition |
|------|------------|
| **Token** | A unit of the input sequence, such as a word or word piece, produced by tokenizing the input before it is embedded. |
| **Embedding** | The dense vector that represents a token, to which the positional encoding is added at the bottom of the encoder and decoder stacks. |
| **Sequence transduction** | Turning an input sequence into an output sequence, the task family the transformer was introduced for with an encoder-decoder structure. |
| **Softmax** | A function that turns a vector of scores into a probability distribution, with values between 0 and 1 that sum to 1, used to produce the attention weights. |
| **Vanishing or exploding gradient** | The tendency of gradients to shrink towards zero or grow without bound over long chains of steps, which limits how well RNNs learn long-term dependencies. |
| **Self-attention** | A mechanism that scores each token against every other token of the same sequence, so the model captures relationships across the whole sequence at once. |
| **Query, Key, Value** | Three matrices derived from the embeddings: queries stand for the token being processed, keys for the other tokens, values for the information to aggregate. |
| **Scaled dot-product attention** | Attention computed as $$\text{softmax}(QK^T/\sqrt{d_k})V$$, where the division by $$\sqrt{d_k}$$ is the only difference from plain dot-product attention. |
| **Additive attention** | An alternative attention function that computes the compatibility score with a feed-forward network with a single hidden layer, slower in practice than dot-product attention. |
| **Multi-head attention** | Several attention heads run in parallel, each capturing different relationships, with their outputs concatenated and passed through a linear layer. |
| **Positional encoding** | A vector of the same dimension as the embedding, added to it to inject the token's position, since attention alone does not preserve order. |
| **Feed-forward network (FFN)** | Two linear transformations with a ReLU between them, applied to each position separately and identically, with different parameters in each layer. |
| **Encoder** | The stack that processes the input sequence through self-attention and feed-forward layers; BERT uses only this part. |
| **Decoder** | The stack that generates the output sequence, attending to positions up to and including the current one; GPT uses only this part. |
| **Cross-attention** | Encoder-decoder attention in which queries come from the previous decoder layer and keys and values come from the encoder output. |
| **Vision transformer (ViT)** | A transformer applied to image processing, which the article cites as able to outperform CNNs by capturing long-range dependencies. |

## Frequently Asked Questions

**Q: Why does a transformer need positional encodings?**

A transformer contains no recurrence and no convolution, and the attention mechanism alone does not preserve order: nothing in it says which token came first. Positional encodings inject information about the position of each token. They have the same dimension as the embeddings and are added to them at the bottom of the encoder and decoder stacks.

**Q: What is the difference between dot-product attention and scaled dot-product attention?**

Only the scaling factor. Both compute the dot products of the queries with all keys and apply a softmax to obtain the weights on the values; scaled dot-product attention divides the scores by $$\sqrt{d_k}$$, the square root of the key dimension, before the softmax. Additive attention, the other common function, computes the score with a feed-forward network with a single hidden layer and is slower in practice.

**Q: Where do the queries, keys and values come from in each kind of attention layer?**

It depends on the layer:

- **Encoder self-attention.** Queries, keys and values all come from the output of the previous encoder layer, so each position can attend to all positions of that layer.
- **Decoder self-attention.** They come from the previous decoder layer, and each position attends only to the positions up to and including itself.
- **Encoder-decoder (cross) attention.** The queries come from the previous decoder layer, and the keys and values come from the output of the encoder, so every position of the decoder can attend over the whole input sequence.

**Q: The decoder generates one token at a time. How can it be trained in parallel?**

At training time the decoder receives the true target sequence shifted right by one position (teacher forcing), so it does not have to wait for its own outputs. Masked self-attention prevents each position from seeing the tokens that follow it, which keeps the task the same as at inference while all positions are computed at once. At inference, the decoder still generates step by step and feeds each token back as input.

**Q: Why do transformers handle long-range dependencies better than RNNs?**

An RNN carries information through a hidden state from one step to the next, so a dependency between distant tokens has to survive a long chain of steps, and training over that chain suffers from vanishing or exploding gradients. Self-attention scores every token against every other token in one operation, so distant tokens are related directly. The same property lets a transformer process all positions in parallel, where an RNN must process them in order.

**Q: What do BERT and GPT keep of the original architecture?**

The original transformer has an encoder and a decoder. According to the article cited in the body, BERT uses only the encoder and GPT only the decoder. Both rely on pretraining on large datasets, which the article lists among the advantages of transformers.

**Q: What are the main costs of a transformer?**

Self-attention requires significant memory and compute, especially for long sequences, because every token is scored against every other. Transformers also need large amounts of training data, which may not be available for every application.

## Gaps

Part of the article was drafted with ChatGPT (see the References), and several points are not traced to a cited source.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| The comparison with perceptrons, RNNs and CNNs and the lists of advantages and limitations cite no source. | These sections come from the ChatGPT draft and carry claims such as "more computationally efficient for large datasets". | Section 4 ("Why Self-Attention") and Table 1 of [Attention is All You Need](https://arxiv.org/abs/1706.03762), which compare self-attention with recurrent and convolutional layers on complexity per layer, sequential operations and path length; the paper does not compare with perceptrons. |
| The claim that vision transformers can outperform CNNs in image processing has no citation. | It is the only claim about images in the article. | The vision transformer paper, Dosovitskiy et al., [An Image is Worth 16x16 Words: Transformers for Image Recognition at Scale](https://arxiv.org/abs/2010.11929), and later CNN-versus-ViT comparisons. |
| The article does not give the formula of the positional encodings. | A reader cannot tell how position is encoded or whether the encodings are learned or fixed. | Section 3.5 of [Attention is All You Need](https://arxiv.org/abs/1706.03762): the paper uses fixed sine and cosine functions and reports that learned positional embeddings gave nearly identical results. |
| The residual connections and layer normalisation ("Add & Norm" in the architecture figure) are not explained. | The figure shows them on every sub-layer, and the text never mentions them. | Section 3.1 of [Attention is All You Need](https://arxiv.org/abs/1706.03762), which puts a residual connection around each sub-layer, followed by layer normalisation. |
| Multi-head attention is described without its projections, number of heads or dimensions. | The cost and the expressiveness of the layer depend on them. | Section 3.2.2 of [Attention is All You Need](https://arxiv.org/abs/1706.03762), which uses 8 heads with keys and values of dimension 64 each. |
| The computational cost of self-attention on long sequences is stated without a figure. | "Significant memory and compute" does not say how the cost grows with the sequence length. | Table 1 of [Attention is All You Need](https://arxiv.org/abs/1706.03762), which gives a per-layer complexity of $$O(n^2 \cdot d)$$ for self-attention, with $$n$$ the sequence length and $$d$$ the representation dimension. |
| The prerequisites (tokens, embeddings, ReLU, gradient descent, dot product as similarity) are general background, not taken from a cited source. | A wrong prerequisite misleads the reader before the body starts. | [Wikipedia - Transformer](https://en.wikipedia.org/wiki/Transformer_(deep_learning_architecture)) and the site's articles linked in the prerequisites. |

## References

- [Attention is All You Need](https://arxiv.org/abs/1706.03762) ([pdf](https://arxiv.org/pdf/1706.03762))
- Dosovitskiy et al., [An Image is Worth 16x16 Words: Transformers for Image Recognition at Scale](https://arxiv.org/abs/2010.11929), arXiv 2010.11929, first version 2020-10-22, accessed 2026-12-29 (cited in the Gaps table)
- [Wikipedia - Transformer](https://en.wikipedia.org/wiki/Transformer_(deep_learning_architecture))
- ChatGPT with the following inputs: "Write me an article about Transformer in machine learning. Explain the difference compared to other architecture (Perceptron, RNN, CNN)"

### Further ressources

- [Nvidia - What Is a Transformer Model?](https://blogs.nvidia.com/blog/what-is-a-transformer-model/)
- [IBM Transformer model](https://www.ibm.com/think/topics/transformer-model)
- [Analytics Vidhya - Transformers](https://www.linkedin.com/posts/analytics-vidhya_day-2-mastering-llms-the-attention-mechanism-ugcPost-7282356882546040833-dP6D/)
- Video
  - [YouTube - Attention in transformers, visually explained](https://www.youtube.com/watch?v=eMlx5fFNoYc)
  - [Transformers (how LLMs work) explained visually](https://www.youtube.com/watch?v=wjZofJX0v4M)

### Related articles

- [Recurrent Neural Networks (RNNs) - Overview]({{site.url_complet}}/2025/11/14/recurrent-neural-network-overview/)
- [Convolutional Neural Networks (CNNs) - Overview]({{site.url_complet}}/2024/11/19/convolutional-neural-networks-overview/)
- [Perceptron - a simple, binary neural network architecture]({{site.url_complet}}/2024/11/25/perceptron-introduction/)
- [Gradient Descent in Machine Learning - Overview]({{site.url_complet}}/2025/04/09/gradient-descent-overview/)
