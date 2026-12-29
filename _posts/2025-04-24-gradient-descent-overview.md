---
layout: post
title: "Gradient Descent in Machine Learning - Overview"
date: 2025-04-09
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: ai
tags: 
description: "Gradient descent explained: cost and loss functions, the update rule, batch, stochastic and mini-batch variants, Adam, local minima and saddle points."
image: /assets/article/mlg/gradient-descent-mindmap.png
isMath: true
isMermaid: true
---

Gradient descent is one of the most important algorithms in machine learning and optimization. It is used in supervised learning to minimize errors (the `loss function`) and improve performance.

> This article comes primarily from ChatGPT with some modifications on my part. I hope to make it more personal in the future

[TOC]

## What you need to know first

The article uses a few notions from calculus and machine learning without explaining them.

- **Derivatives and partial derivatives**: the derivative of a function gives its slope at a point, and a partial derivative gives the slope along one variable when the others are held fixed. The gradient $$\nabla J(\theta)$$ in the update rule collects the partial derivatives of the cost with respect to each parameter.
- **Supervised learning**: the model is trained on examples whose correct output $$y_{\text{true}}$$ is known, and its prediction $$y_{\text{pred}}$$ is compared with it. The loss and cost functions below measure that gap.
- **Neural network weights**: a neural network computes its output through layers of weighted connections, and those weights are the parameters $$\theta$$ that training adjusts; see [Convolutional Neural Networks (CNNs) - Overview]({{site.url_complet}}/2024/11/19/convolutional-neural-networks-overview/).
- **Backpropagation and the chain rule**: the chain rule gives the derivative of a composition of functions as the product of the derivatives of its parts. Backpropagation applies it layer by layer, from the output back to the input, to obtain the gradient for every weight, which gradient descent then uses.
- **Transformers**: the neural network architecture behind models such as BERT and GPT, built on the attention mechanism; see [Transformers - Attention is All You Need]({{site.url_complet}}/2025/01/13/transformers/). The article uses them as the example of large-scale training with the Adam optimizer.

## What is Gradient Descent?

Gradient descent is an **optimization algorithm**. It’s used to find the **minimum of a function**, typically a *cost function* or *loss function* in machine learning. The goal is to adjust the model's parameters (like `weights` in a neural network) so that the predictions get closer to the actual values. This adjustment is performed through the `update rule`.

Think of it like hiking down a hill in the fog. You can’t see the bottom, but you can feel the slope beneath your feet and step in the direction that goes downward. Gradient descent works the same way: it follows the slope of the cost function to reach the lowest point.

### Cost & loss function

**The cost (or loss) function** measures the difference, or error, between actual `y` and `predicted y` at its current position. 

The model will use it to adjust the parameters to minimize the error and find the local or global minimum. It continuously iterates, moving along the direction of steepest descent (or the negative gradient) until the cost function is close to or at zero. At this point, the model will stop learning. 

Cost function and loss function have a slight difference between them.

- loss function refers to the error of one training example
- cost function calculates the average error across an entire training set



![Two loss-versus-weight curves from IBM: with a small learning rate the steps creep down to the minimum, with a large learning rate they jump across the valley and overshoot it]({{site.url_complet}}/assets/article/mlg/ibm-gradient-descent.png)

Reference: [IBM - What is gradient descent?](https://www.ibm.com/think/topics/gradient-descent)

### Loss Function (error quantification)

The **loss function** measures how far off a single prediction is from the actual result. It quantifies the "error" for one example.

**Example:** In regression tasks, a common loss function is **Mean Squared Error (MSE)** for one data point:
$$
\begin{aligned}
\text{Loss} = (y_{\text{true}} - y_{\text{pred}})^2
\end{aligned}
$$


### Cost Function (average over the whole dataset)

The **cost function** is the **average of the loss function** over the entire dataset. It measures the performance of the model over all the data rather than on one example.

If you have `m` examples:
$$
\begin{aligned}
J(\theta) = \frac{1}{m} \sum_{i=1}^{m} (y^{(i)}_{\text{true}} - y^{(i)}_{\text{pred}})^2
\end{aligned}
$$
**In short:**

- **Loss** = error for *one* example
- **Cost** = average loss over *all* examples

## How It Works

Here’s a simplified breakdown:

1. **Initialize parameters** (randomly or with some strategy).
2. **Compute the gradient**, the vector of partial derivatives that points in the direction of steepest increase.
3. **Update the parameters** by moving them in the opposite direction of the gradient.
4. **Repeat** this process until the function converges (i.e., further updates no longer significantly reduce the cost).

### The Update Rule

For the parameter vector θ, the update rule looks like this:
$$
\begin{aligned}
\theta \leftarrow \theta - \alpha \cdot \nabla J(\theta)
\end{aligned}
$$


Where:

- θ is the parameter vector.
- α is the **learning rate**, a small constant that controls the step size.
- ∇J(θ) is the gradient of the cost function with respect to θ.

## Types of Gradient Descent

There are three types of gradient descent learning algorithms: batch gradient descent, stochastic gradient descent and mini-batch gradient descent.

- **Batch Gradient Descent**: Uses the entire dataset to compute the gradient. It’s accurate but can be slow for large datasets.
- **Stochastic Gradient Descent (SGD)**: Updates parameters using one training example at a time. It’s faster but more erratic.
- **Mini-Batch Gradient Descent**: A compromise that uses a small, random subset of the data. It’s widely used in practice.

## Summary Comparison Table

The table compares the three variants on the data each update uses, its cost in computation and memory, and the stability of its convergence.

| Type                              | Data per Update | Computational efficiency                                     | Speed for large dataset                        | Convergence Stability | Memory Usage | Use Case                     |
| --------------------------------- | --------------- | ------------------------------------------------------------ | ---------------------------------------------- | --------------------- | ------------ | ---------------------------- |
| Batch Gradient Descent            | All data        | Good (batch)                                                 | Slow <br />(store all of the data into memory) | High                  | High         | Small datasets               |
| Stochastic Gradient Descent (SGD) | 1 sample        | Bad<br />(Updates each training example's parameters one at a time) | Quick<br />(easier to store in memory)         | Low (noisy)           | Low          | Online learning, huge data   |
| Mini-Batch Gradient Descent       | Small subset    | Balance between batch and Stochastic                         | Balance between batch and Stochastic           | Medium-High           | Medium       | Deep learning, practical use |

## Gradient Descent Used in Transformer Architecture

Transformers such as BERT, GPT and T5 use **gradient descent, specifically variants of it like Adam,** for training.

### How?

- Each transformer model has **millions (or even billions)** of parameters.
- During training, we:
  1. Pass input sequences through the model.
  2. Calculate the **loss** between the predicted output and the target output (like next word in a sentence).
  3. Use **backpropagation** to compute gradients of the loss with respect to all parameters.
  4. Update the parameters using **gradient descent-based optimizers** (e.g., **Adam**, **AdamW**).

So while the architecture is complex, the **core optimization method is still gradient descent**, adapted to the number of parameters and the size of the training data.



### Difference between Adam and standard gradient descent algorithm

In the standard gradient descent algorithm, the learning rate α is fixed, meaning we need to start at a high learning rate and manually change the alpha by steps or by some learning schedule. 

This leads to two challenges:

- A lower learning rate at the onset would lead to very slow convergence, 
- A very high rate at the start might miss the minima. 

Adam addresses this by adapting the learning rate α for each parameter θ, enabling faster convergence compared to standard gradient descent with a constant global learning rate.

Reference: [builtin.com - Complete Guide to the Adam Optimization Algorithm](https://builtin.com/machine-learning/adam-optimization)

## Challenges and Solutions

Gradient descent comes with its own set of challenges, which depend notably on whether the problem is convex or not.

### Convex function/ Problems: 

- Only **one minimum**, which is also the **global minimum**.
- Gradient descent will always reach that bottom point as long as the learning rate is properly set.

```text
    |
   \|/
  \   /
   \_/
```

### Non-Convex Problems

Most **real-world machine learning problems** (especially deep learning) are **non-convex**, meaning:

- The cost surface can have **multiple valleys**, the local minima, and **flat regions**, the saddle points.
- Gradient descent might **converge to a solution that is not the best one**.

```text
     __       _     ___
    /  \__   / \   /   \
          \_/   \_/     \__
```

### Challenges

When the **slope, or gradient, ≈ 0**, gradient descent **stops or slows down**. This point is interpreted as a "minimum", but not necessarily the best one.

Three places this can happen:

#### Global Minimum

- The ideal point.
- Gradient is zero **and** cost is the **lowest possible**.

#### Local Minimum

- Gradient is zero, **but** it’s **not the best spot**.
- The curve still looks like a "U", but it’s a **smaller dip** than the global minimum.

#### Saddle Point

- The cost function looks like a **saddle**:
  - Along one direction, the center is a **minimum**: the cost goes **up** on both sides.
  - Along another direction, the center is a **maximum**: the cost goes **down** on both sides.
- Gradient ≈ 0 at the saddle’s center → the updates become tiny, so **gradient descent can stall there although it is not a minimum.**

From [Wikipedia - Saddle_point](https://en.wikipedia.org/wiki/Saddle_point)

![Wikipedia surface plot of the hyperbolic paraboloid z equals x squared minus y squared, with the saddle point marked in red at the centre where the surface curves up in one direction and down in the other]({{site.url_complet}}/assets/article/mlg/wikipedia-saddle-point.png)

### Summary

Gradient descent has known limitations:

- **Learning rate tuning**: Too small and it’s slow; too large and it might overshoot the minimum.
- **Local minima**: In complex models, the function might have many minima. The algorithm might get stuck.
- **Plateaus and saddle points**: Areas where the gradient is close to zero but not at a minimum.

Several enhancements deal with these, such as:

- **Momentum**: Adds a fraction of the previous update to the current one.
- **RMSProp** and **Adam**: Adaptive learning rates that adjust over time for each parameter.

## Conclusion

The article established the following points about gradient descent:

- Gradient descent minimizes a cost function $$J(\theta)$$, the average over the training set of the per-example loss (Mean Squared Error in regression), by moving the parameters against the gradient.
- The update rule $$\theta \leftarrow \theta - \alpha \cdot \nabla J(\theta)$$ depends on the learning rate $$\alpha$$: too small and convergence is slow, too large and the step overshoots the minimum.
- The three variants differ by the data used per update:
  - batch gradient descent uses all the data, which is stable but slow and memory-heavy on large datasets;
  - stochastic gradient descent uses one example, which is fast and suited to online learning but noisy;
  - mini-batch gradient descent uses a small random subset, the variant used in practice for deep learning.
- Transformers train with gradient-descent-based optimizers such as Adam and AdamW, on gradients computed by backpropagation; Adam adapts the learning rate of each parameter instead of using one fixed global rate.
- On a convex cost there is a single minimum, which gradient descent reaches with a suitable learning rate; most real problems are non-convex, and the descent can stop at a local minimum or slow down on a plateau or at a saddle point, where the gradient is close to zero.
- Momentum, RMSProp and Adam are the enhancements the article lists against these problems.

The diagram summarises how the update rule, the choice of variant and the shape of the cost decide where gradient descent ends up.

```mermaid
flowchart TD
    C["Cost J(θ): average loss over the training set"] --> G["Gradient ∇J(θ), by backpropagation in a neural network"]
    G --> U["Update rule: θ ← θ − α∇J(θ)"]
    U --> LR["Learning rate α: too small is slow, too large overshoots"]
    U --> V{"Data per update"}
    V -->|"all data"| B["Batch: stable, slow, memory-heavy"]
    V -->|"one example"| S["Stochastic: fast, noisy, online learning"]
    V -->|"small random subset"| M["Mini-batch: used in practice"]
    U --> T{"Shape of the cost"}
    T -->|"convex"| CV["One global minimum, reached with a suitable α"]
    T -->|"non-convex"| NC["Local minima, plateaus, saddle points: gradient close to zero"]
    NC --> F["Momentum, RMSProp, Adam"]
    LR --> F
```

![Mindmap of gradient descent covering its purpose, the batch, stochastic and mini-batch types, the cost and loss functions, the update rule and learning rate, convex versus non-convex costs, the challenges and the solutions such as momentum, RMSProp and Adam]({{site.url_complet}}/assets/article/mlg/gradient-descent-mindmap.png)

## Annex

### Key Terms

The table defines the terms the article uses, from the basic notions to the optimizers.

| Term | Definition |
|------|------------|
| **Gradient descent** | An optimization algorithm that finds a minimum of a function by repeatedly moving the parameters in the direction opposite to its gradient. |
| **Parameters** | The values a model learns, such as the weights of a neural network, written $$\theta$$ and adjusted by each update. |
| **Loss function** | The error of the model on one training example, for instance the squared difference between the true and the predicted value. |
| **Cost function** | The average of the loss over the whole training set, written $$J(\theta)$$; gradient descent minimizes it. |
| **Mean Squared Error (MSE)** | A common regression loss, the square of the difference between the true and the predicted value, averaged over the examples in the cost. |
| **Gradient** | The vector of partial derivatives of the cost with respect to the parameters, pointing in the direction of steepest increase. |
| **Learning rate** | The step size $$\alpha$$ of each update; too small makes convergence slow, too large can overshoot the minimum. |
| **Update rule** | $$\theta \leftarrow \theta - \alpha \cdot \nabla J(\theta)$$: each parameter moves against the gradient by a step proportional to the learning rate. |
| **Convergence** | The point where further updates no longer reduce the cost significantly, and the iterations stop. |
| **Batch gradient descent** | The variant computing each update from the entire training set: stable but slow and memory-heavy on large datasets. |
| **Stochastic gradient descent (SGD)** | The variant updating the parameters after each single example: fast and suited to online learning, but noisy. |
| **Mini-batch gradient descent** | The variant updating from a small random subset of examples, balancing the two and allowing vectorized, distributed computation. |
| **Backpropagation** | The procedure that computes the gradient of the loss with respect to every parameter of a neural network, before the gradient descent update. |
| **Adam** | A gradient-descent-based optimizer that adapts the learning rate for each parameter, used to train transformers. |
| **Momentum** | An enhancement that adds a fraction of the previous update to the current one, helping the descent through flat regions. |
| **Convex function** | A function with a single minimum, which is global; gradient descent reaches it with a suitable learning rate. |
| **Local and global minimum** | A point where the gradient is zero; the global minimum has the lowest cost overall, a local one only within its neighbourhood. |
| **Saddle point** | A point where the gradient is zero but the cost rises in one direction and falls in another, which can stall gradient descent. |

## Frequently Asked Questions

**Q: What is the difference between the loss function and the cost function?**

The loss function measures the error on one training example, for instance the squared difference $$(y_{\text{true}} - y_{\text{pred}})^2$$ in regression. The cost function $$J(\theta)$$ is the average of that loss over the $$m$$ examples of the training set, and it is the function gradient descent minimizes.

**Q: What is the stochastic gradient descent principle?**

1. Start with some initial θ’s (for example random or null).
2. Select 1 training sample randomly in the set and perform the update of the θ’s with this example:

$$
\begin{aligned}
\theta_i \leftarrow \theta_i - \alpha\,(h_\theta(x_n) - y_n)\,x_{n,i}
\end{aligned}
$$

3. Loop in 2 until convergence.

**Q: What about the convergence with stochastic gradient descent?**

The convergence is harder to observe, because the points picked from the training set may be more or less favourable. In practice we may compute an “averaged” cost function over the past U updates. Typically U<=N, and U<<N when N is large.

Stochastic gradient descent never converges the way batch gradient descent does. It ends up wandering around close to the global minimum, which in practice is acceptable as long as it stays close to the minimum.

**Q: What are the properties of stochastic gradient descent, and its advantages?**

We update the parameters for each training sample, which is faster. We "generally" move in the direction of the global minimum, but not always.

Advantages:

- It can handle very large sets of data
- It allows for incremental learning, i.e. on-the-fly adaptation of the model on new incoming data.
- The learning principle is generalisable to many other forms of “hypothesis families”.

**Q: List some advantages of the gradient descent algorithm.**

- It can handle very large sets of data, especially in its stochastic or mini-batch form
- It allows for incremental learning, i.e. on-the-fly adaptation of the model on new incoming data
- The learning principle is generalisable to many other forms of “hypothesis families” hθ(x), including neural networks, deep neural networks, etc.

**Q: What are the “Full” batch gradient descent principles?**

1. Start with some initial θ’s (for example random or null)
2. Visit the full training set to compute new values of the θ reducing J(θ)
3. Loop in 2 until convergence

The new values of θ’s are chosen according to the “gradient” of J(θ), i.e. in the opposite direction of the slope.

**Q: What is the gradient descent update rule?**

The parameter theta is replaced by its last value plus a step alpha in the opposite direction (minus sign) of the gradient of the cost function.

**Q: What is mini-batch gradient descent and what are its advantages?**

We select randomly b samples on which we perform batch gradient descent.

Advantages:

- The adaptation noise of stochastic gradient descent is reduced.
- It allows for vectorised implementations (more efficient, use of gpu)
- It allows to distribute mini-batches on several machines or cores (map/reduce pattern): map = distribute the mini-batches, for example 50; reduce = update parameters with the results of the 50 mini-batches.

A disadvantage is that the batch size b needs to be optimised.

**Q: Why can gradient descent stop at a saddle point although it is not a minimum?**

At the centre of a saddle the gradient is close to zero: the cost rises on both sides along one direction and falls on both sides along another. Since each update is proportional to the gradient, the steps become tiny there, and the descent stalls at a point that is not a minimum.

**Q: Why do transformers train with Adam rather than with gradient descent at a fixed learning rate?**

With a fixed learning rate, a low starting value makes convergence very slow and a high one can miss the minimum, so the rate has to be changed by hand or by a schedule. Adam adapts the learning rate of each parameter, which the cited guide credits with faster convergence. The training loop stays gradient descent: backpropagation computes the gradient of the loss for the millions or billions of parameters, and Adam or AdamW applies the update.

## Gaps

The points below are not settled by the article's sources, or come from general knowledge rather than a cited source.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The article comes primarily from ChatGPT, and its body was not checked line by line against a reference text. | A generated explanation can be accurate in outline and wrong in a detail. | Compare each section with [IBM, What is gradient descent?](https://www.ibm.com/think/topics/gradient-descent) and [Wikipedia, Gradient descent](https://en.wikipedia.org/wiki/Gradient_descent). |
| The FAQ answer on stochastic gradient descent says it wanders "close to the global minimum", while the body says a non-convex cost can trap the descent in a local minimum. | On a non-convex cost the neighbourhood SGD settles in need not be the global minimum. | Bottou, Curtis and Nocedal, [Optimization Methods for Large-Scale Machine Learning](https://arxiv.org/abs/1606.04838), section 4: on a strongly convex cost, SGD with a fixed step size is only guaranteed to reach a neighbourhood of the optimal value (Theorem 4.6), and with diminishing step sizes it does converge (Theorem 4.7). On a non-convex cost (section 4.3) the guarantees concern the gradient going to zero, not the global minimum. The FAQ answer describes the fixed-learning-rate case on a convex cost. |
| The cells of the comparison table (computational efficiency, memory usage, convergence stability) have no cited source. | The ratings, such as "Good (batch)" for efficiency, are qualitative and may not match the source the reader checks. | The variants section of [IBM, What is gradient descent?](https://www.ibm.com/think/topics/gradient-descent). |
| The SGD update formula in the FAQ uses a hypothesis $$h_\theta$$ and a feature index $$i$$ that the article does not define, and its source is not named. | A reader cannot tell which model (linear regression with MSE) the formula assumes. | The source of the FAQ material; the notation is not explained in the cited references. |
| Adam's per-parameter adaptation and its faster convergence rest on one guide; the original Adam paper (Kingma and Ba) was not read, and AdamW is named without saying how it differs. | The article states a property of Adam without its mechanism (moment estimates) or a primary source. | Kingma and Ba, [Adam: A Method for Stochastic Optimization](https://arxiv.org/abs/1412.6980), which bases Adam on "adaptive estimates of lower-order moments" of the gradient; Loshchilov and Hutter, [Decoupled Weight Decay Regularization](https://arxiv.org/abs/1711.05101), which defines AdamW by decoupling weight decay from the gradient step. |
| Momentum and RMSProp get one line each, with no formula and no source. | The reader cannot see how they help on plateaus and saddle points. | The variants sections of [Wikipedia, Gradient descent](https://en.wikipedia.org/wiki/Gradient_descent). |
| The Medium article listed in the references is not cited anywhere in the body. | It is unclear which statements, if any, come from it. | [Deep Learning, Part 2: Gradient Descent and variants](https://medium.com/@manoj-gupta/machine-learning-part-2-gradient-descent-and-variants-293f790850a6). |
| The prerequisites (derivatives, supervised learning, backpropagation and the chain rule) recall general knowledge, not a cited source. | Background added without a source should be checked once. | Any calculus or machine-learning textbook chapter on backpropagation. |

## References

- [IBM - What is gradient descent?](https://www.ibm.com/think/topics/gradient-descent)
- [builtin.com - Complete Guide to the Adam Optimization Algorithm](https://builtin.com/machine-learning/adam-optimization)
- [Wikipedia - Gradient descent](https://en.wikipedia.org/wiki/Gradient_descent)
- [Wikipedia - Saddle point](https://en.wikipedia.org/wiki/Saddle_point)
- Kingma and Ba, [Adam: A Method for Stochastic Optimization](https://arxiv.org/abs/1412.6980), arXiv 1412.6980, first version 2014-12-22, accessed 2026-12-29 (cited in the Gaps table)
- Loshchilov and Hutter, [Decoupled Weight Decay Regularization](https://arxiv.org/abs/1711.05101), arXiv 1711.05101, first version 2017-11-14, accessed 2026-12-29 (cited in the Gaps table)
- Bottou, Curtis and Nocedal, [Optimization Methods for Large-Scale Machine Learning](https://arxiv.org/abs/1606.04838), arXiv 1606.04838, first version 2016-06-15, accessed 2026-12-29 (cited in the Gaps table)
- [Deep Learning — Part 2: Gradient Descent and variants](https://medium.com/@manoj-gupta/machine-learning-part-2-gradient-descent-and-variants-293f790850a6)
- ChatGPT with the input "Write me an article about  gradient descent, "a) Explain cost function and loss function b) Write all math formula in mathjax latex for markdown (bracket) C) Is Gradiant descent use in transformer architecture ?"

### Related articles

- [Perceptron - a simple, binary neural network architecture]({{site.url_complet}}/2024/11/25/perceptron-introduction/)
- [Convolutional Neural Networks (CNNs) - Overview]({{site.url_complet}}/2024/11/19/convolutional-neural-networks-overview/)
- [Recurrent Neural Networks (RNNs) - Overview]({{site.url_complet}}/2025/11/14/recurrent-neural-network-overview/)
- [Transformers - Attention is All You Need]({{site.url_complet}}/2025/01/13/transformers/)
