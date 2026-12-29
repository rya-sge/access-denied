---
layout: post
title: K-Nearest Neighbor (KNN) Algorithm  - Overview
date: 2025-02-10
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: ai
tags: K-Nearest-Neighbor KNN machine-learning dimensionality instance-based classification
description: K-Nearest Neighbor (KNN) is a simple, non-parametric algorithm used for classification and regression, predicting from the similarity between data points.
image: /assets/article/mlg/knn-mindmap.png
isMath: true
isMermaid: true
---

**K-Nearest Neighbor (KNN)** is a simple and widely used machine learning algorithm. It is used mainly for classification and regression, predicting from the similarity between data points. Its simplicity does not prevent it from performing well on the problems that suit it.

> This article comes primarily from ChatGPT with some modifications on my part. I hope to make it more personal in the future

[TOC]

## What you need to know first

The article uses a few machine learning notions without developing them:

- **Supervised learning.** The training data is a set of examples whose correct answer (the label) is known, and the algorithm must predict that answer for new examples. KNN is a supervised method: the labels of the stored training points are what the neighbors vote with.
- **Classification and regression.** Classification predicts a category, such as a class among several, while regression predicts a numerical value. KNN handles both, by majority vote for the first and by averaging for the second.
- **Feature vectors.** Each example is described by a fixed list of numerical attributes (features), so it can be treated as a point with one coordinate per feature. The distance formulas of the article operate on these coordinates, written $$x_i$$ and $$y_i$$.
- **Overfitting and decision boundaries.** A classifier splits the feature space into regions, one per predicted class, separated by decision boundaries. A model overfits when those boundaries follow the noise of the training data instead of the general pattern, and then predicts poorly on new data; the choice of $$K$$ trades between this and overly smooth boundaries.
- **Cross-validation.** The data is split into several parts, the model is trained on all but one and evaluated on the held-out part, and the scores are averaged over the possible splits. The article uses it to choose $$K$$ and the Minkowski parameter $$p$$.
- **Normalization and standardization.** Normalization rescales each feature to a fixed range such as $$[0, 1]$$, and standardization transforms it to zero mean and unit variance. Either keeps a feature with large values from dominating the distance, which is why the article lists scaling as a requirement for KNN.

------

## How KNN Works

KNN is a non-parametric and lazy learning algorithm. Here's what those terms mean:

- **Non-parametric:** It does not assume any specific form for the underlying data distribution.
- **Lazy:** It defers computation until the prediction phase, meaning no explicit model is built during training.

In essence, KNN classifies data points based on the class of their nearest neighbors in the feature space.

------

## The KNN Algorithm Steps

### Choose the Number of Neighbors (K)

The parameter `K` determines the number of nearest neighbors to consider for making a prediction. A smaller `K` may lead to high sensitivity to noise, while a larger `K` smooths the decision boundaries but may overlook local patterns.

### Measure Distance

To find the `K`-nearest neighbors of a data point, a distance metric is used. Commonly used metrics include:

#### Euclidean distance

$$
\begin{aligned}
d(\mathbf{x}, \mathbf{y}) = \sqrt{\sum_{i=1}^n (x_i - y_i)^2}
\end{aligned}
$$

The Euclidean distance measures the shortest possible line between two points.

See [Wikipedia - Euclidean_distance](https://en.wikipedia.org/wiki/Euclidean_distance)

#### Manhattan distance

$$
\begin{aligned}
d(\mathbf{x}, \mathbf{y}) = \sum_{i=1}^n |x_i - y_i|
\end{aligned}
$$


Manhattan distance measures the sum of the [absolute differences](https://www.datacamp.com/tutorial/python-absolute-value-a-quick-tutorial) between the coordinates of the points.



Reference: [datacamp - What is Manhattan Distance?](https://www.datacamp.com/tutorial/manhattan-distance)



#### Minkowski distance

A generalized form of distance metrics:


$$
\begin{aligned}
d(\mathbf{x}, \mathbf{y}) = \left( \sum_{i=1}^n |x_i - y_i|^p \right)^{1/p}
\end{aligned}
$$


Minkowski distance provides a way to measure the distance between two points in a multi-dimensional space. It adds a parameter `p` which determines the type of distance (p ≥ 1). By testing different values of `p` during cross-validation, you can determine which value provides the best model performance for your specific dataset.

Reference: [datacamp - Minkowski Distance: A Comprehensive Guide](https://www.datacamp.com/tutorial/minkowski-distance)

### Find the Nearest Neighbors

For a given data point, locate the `K` nearest neighbors from the training dataset based on the chosen distance metric.

### Predict the Outcome

- **For Classification:** The algorithm assigns the majority class among the `K` neighbors to the data point.
- **For Regression:** The algorithm predicts the average (or weighted average) of the values of the `K` neighbors.

------

### Choosing the Right K Value

The value of `K` drives the performance of the algorithm:

- **Small K:** Captures fine-grained patterns but may overfit and become sensitive to noise.
- **Large K:** Generalizes better by considering broader patterns but may miss finer details.

A common practice is to use cross-validation to find the best `K` for a specific dataset.

------

### Strengths and Weaknesses of KNN

#### Strengths

1. **Simple and Intuitive:** Easy to understand and implement.
2. **Versatile:** Works for both classification and regression tasks.
3. **Non-parametric:** Makes no assumptions about the underlying data distribution.

#### Weaknesses

1. **Computationally Expensive:** Storing all training data and computing distances at prediction time can be slow for large datasets.
2. **Memory Intensive:** Requires storing the entire dataset in memory.
3. **Sensitive to Scaling:** Feature scaling (e.g., normalization or standardization) is crucial, as distance measures are affected by the scale of the data.

------

## KNN vs Perceptron, CNN, and Transformer

KNN, Perceptron, Convolutional Neural Networks (CNNs) and Transformers address different tasks and differ in their mechanisms:

### KNN vs Perceptron

- **KNN** is a lazy learning algorithm that makes predictions based on distances to training samples.
- **Perceptron** is an early neural network model that learns a linear decision boundary during training by updating weights iteratively.
- **Difference:** KNN does not build a model during training, while Perceptron builds a linear model through optimization.

See also my article [Perceptron - a simple, binary neural network architecture](https://rya-sge.github.io/access-denied/2024/11/25/perceptron-introduction/)

### KNN vs CNN

- **KNN** makes predictions by finding the nearest data points in a feature space.
- **CNN** is a deep learning model designed specifically for image data, using convolutions to extract spatial features and patterns.
- **Difference:** KNN is simple and general-purpose, while CNN uses multiple layers to hierarchically learn features from complex data like images.

See also my article [Convolutional Neural Networks (CNNs) - Overview](https://rya-sge.github.io/access-denied/2024/11/19/convolutional-neural-networks-overview/)

### KNN vs Transformer

- **KNN** relies on distance measures to classify data points based on their proximity to known points.
- **Transformer** is a deep learning architecture that excels in processing sequences, using self-attention mechanisms to understand dependencies across all input data points (like words in a sentence).
- **Difference:** KNN is a simpler, instance-based learning algorithm, while Transformers are highly specialized for sequential data and involve complex deep learning architectures.

See also my article: [Transformers - Attention is All You Need](https://rya-sge.github.io/access-denied/2025/01/13/transformers/)

## Conclusion

KNN predicts from the $$K$$ stored training points closest to a new point, so its behaviour is set by two choices, $$K$$ and the distance metric, rather than by a training phase.

- **Lazy and non-parametric.** KNN builds no model during training and assumes no form for the data distribution; all the work happens at prediction time.
- **Distance metric.** Euclidean, Manhattan and Minkowski distances define which points are neighbors; Minkowski generalizes the other two through its parameter $$p \geq 1$$, which can be chosen by cross-validation.
- **Prediction.** Classification takes the majority class among the $$K$$ neighbors, with weighted voting as one tie-break; regression takes the average or weighted average of their values.
- **Choice of $$K$$.** A small $$K$$ follows fine patterns but overfits and is sensitive to noise, and $$K = 1$$ memorizes the training data. A large $$K$$ smooths the decision boundaries and can lose local detail, and $$K = N$$ predicts the most common class everywhere. Cross-validation picks $$K$$ for a given dataset.
- **Costs.** Prediction costs $$O(N \cdot d)$$ time and storing the training set $$O(N)$$ memory, features must be scaled so that one does not dominate the distance, and distances lose contrast as the number of features grows (the curse of dimensionality).
- **Compared with other models.** The Perceptron, CNNs and Transformers learn parameters during training, a linear boundary for the first and layered features or attention for the others, whereas KNN keeps the examples and compares against them.

The diagram summarises how the two choices, $$K$$ and the distance metric, lead to a prediction, and what the method costs.

```mermaid
flowchart LR
    D["Stored labeled training set, no model built"] --> N["Find the K nearest points"]
    M["Distance metric: Euclidean, Manhattan or Minkowski with p chosen by cross-validation"] --> N
    K["K chosen by cross-validation"] --> N
    N --> C["Classification: majority vote, weighted voting breaks ties"]
    N --> R["Regression: average or weighted average"]
    K --> KS["Small K: fine patterns, overfitting, noise"]
    K --> KL["Large K: smooth boundaries, lost local detail"]
    N --> X1["Cost: O(N d) time per prediction, O(N) memory"]
    M --> X2["Cost: features must be scaled"]
    M --> X3["Cost: curse of dimensionality"]
    classDef costs fill:#FDF0E6,stroke:#D55E00,stroke-width:2px,stroke-dasharray:5 3
    class X1,X2,X3 costs
```

The boxes with a dashed orange border, each labelled "Cost", are the method's limits. The mindmap below covers the basics, the requirements, the complexity, the choice of $$K$$, tie-breaks and class imbalance, the variants and the curse of dimensionality. It was made with ChatGPT with the following input: "Create a mindmap with plantuml (mindmap) to summarize all these points and KNN" and rendered with [PlantUML](https://www.plantuml.com/plantuml/).

![Mindmap of KNN covering its basics, requirements, computational complexity, the choice of K, tie-break and imbalance handling, its variants and use cases, and the curse of dimensionality]({{site.url_complet}}/assets/article/mlg/knn-mindmap.png)

## Annex

### Key Terms

The table defines the terms of the article, from the distance metrics to the choice of $$K$$ and the limits of distance-based methods.

| Term | Definition |
|------|------------|
| **K-Nearest Neighbor (KNN)** | A machine learning algorithm that predicts the label or value of a data point from the $$K$$ training points closest to it. |
| **$$K$$** | The number of neighbors considered; a small $$K$$ follows local patterns and noise, a large $$K$$ smooths the decision boundaries. |
| **Feature space** | The space in which each data point is a vector of feature values and in which distances between points are measured. |
| **Distance metric** | The function measuring how close two points are, which determines the neighbors; Euclidean, Manhattan and Minkowski are the usual choices. |
| **Euclidean distance** | The straight-line distance between two points, the square root of the sum of squared coordinate differences. |
| **Manhattan distance** | The sum of the absolute differences between the coordinates of two points. |
| **Minkowski distance** | The generalization with a parameter $$p \geq 1$$: $$p = 1$$ gives the Manhattan distance and $$p = 2$$ the Euclidean one. |
| **Non-parametric** | Making no assumption about the form of the underlying data distribution. |
| **Lazy learning** | Deferring all computation to prediction time: no model is built during training, the training data is simply stored. |
| **Instance-based learning** | Predicting by comparing a new point with stored training examples, as opposed to model-based learning, which builds an explicit model. |
| **Majority vote and weighted voting** | The classification rule: the most common class among the $$K$$ neighbors wins, optionally weighting closer neighbors more, which also breaks ties. |
| **KNN regression** | The regression mode, predicting the average or weighted average of the $$K$$ neighbors' values instead of a class. |
| **Cross-validation** | Evaluating the model on held-out parts of the data to choose $$K$$ or the Minkowski $$p$$ for a given dataset. |
| **Overfitting** | Fitting the training data, including its noise, too closely; the risk with a very small $$K$$, and certain with $$K = 1$$. |
| **Feature scaling** | Normalizing or standardizing features so that one with a large range does not dominate the distance. |
| **Curse of dimensionality** | The loss of contrast between near and far points as the number of features grows, which makes distance-based methods such as KNN less reliable. |

## Frequently Asked Questions

The answers come mainly from ChatGPT with some modifications on my part

### Introduction to K-NN

**Q: What is K-NN?**

K-Nearest Neighbors (K-NN) is a simple, non-parametric, instance-based machine learning algorithm used for classification and regression by comparing data points based on distance metrics.

**Q: Is K-NN a non-parametric approach?**

Yes, K-NN is non-parametric because it makes no assumptions about the data distribution and relies on the training data itself for predictions.

**Q: What does K-NN require?**

K-NN requires a labeled dataset, a distance metric (e.g., Euclidean distance), and a value for `K`, the number of nearest neighbors to consider.

### Handling Ties and Class Imbalance

**Q: In K-NN, what are some tie-break strategies?**

Common strategies include:

1. Reducing `K` to an odd number (if using binary classification).
2. Using weighted voting (favoring closer neighbors more).
3. Selecting the most frequent class in the dataset.

**Q: With K-NN, what if we have an unbalanced training set (e.g., 10x more data for class A than class B)?**

K-NN may be biased toward the majority class. Solutions include using weighted voting, resampling (oversampling minority class or undersampling majority class), or adjusting decision thresholds.

### Instance-Based vs. Model-Based Learning

**Q: What is the difference between instance-based learning and model-based learning?**

Instance-based learning, such as K-NN, stores all training examples and makes predictions by comparing new instances to stored examples, while model-based learning, such as linear regression or neural networks, builds an explicit model from training data.

**Q: Is K-NN an instance-based or model-based learning algorithm?**

K-NN is an instance-based learning algorithm because it does not create a generalized model but instead memorizes the training data and makes predictions based on comparisons.

### Computational Complexity of K-NN

**Q: Assuming N examples in the training set, what are the temporal (CPU time) and spatial (memory) complexities of K-NN? Are these complexities good or bad?**

- **Time complexity:** `O(N·d)` per prediction, where `d` is the number of features, which makes it slow on large datasets.
- **Space complexity:** `O(N)`, as all training examples must be stored.

These complexities are bad because K-NN becomes inefficient with large datasets.

### Choosing K and Its Impact

**Q: What are the advantages of a large K?**

A larger K smooths decision boundaries, reduces sensitivity to noise, and improves generalization by averaging more neighbors.

**Q: Why may too large values of K be detrimental?**

If K is too large, the algorithm may overgeneralize, losing fine-grained details and potentially including irrelevant or distant points, leading to poor classification.

**Q: What happens if K=1?**

The model memorizes the training data and is highly sensitive to noise, leading to overfitting.

**Q: What happens if K=N?**

The model assigns all test samples to the most common class in the training set, ignoring all local structure.

**Q: When are larger K values beneficial?**

Larger K values are helpful when the dataset has noise or outliers, as they help smooth out/reduce their influence.

**Q: Why are too large K values detrimental?**

Excessively large K values can cause loss of important local details, leading to poor decision boundaries.

### K-NN Variants and Use Cases

**Q: What is K-NN Regressor?**

K-NN regression predicts a continuous value by averaging (or weighted averaging) the K nearest neighbors' values instead of class labels.

**Q: K-NN shows decent performance on the MNIST dataset (digit classification), above 90% accuracy. Why?**

1. MNIST has well-separated classes, making distance-based methods effective.
2. Digit images have low-dimensional, structured patterns.
3. Sufficient training samples allow good nearest-neighbor matches.

**Q: Are K-NN algorithms good candidates to build a 1,000-class image classification system? Explain.**

No, because K-NN scales poorly with large datasets due to its high time and space complexity. Searching for nearest neighbors among thousands of classes is computationally expensive.

### The Curse of Dimensionality

**Q: What is the curse of dimensionality?**

As the number of features (d) increases, distances between points become less meaningful, making nearest-neighbor methods less effective.

**Q: Why does the curse of dimensionality happen?**

High-dimensional spaces cause data points to spread out, reducing the contrast between the closest and farthest points, making distance-based methods unreliable.

**Q: Is K-NN impacted by the curse of dimensionality? Explain.**

Yes, K-NN suffers because distances become less discriminative in high dimensions, leading to poor classification performance. Dimensionality reduction techniques (e.g., PCA) can help mitigate this issue.

### Classification mode

**Q: When used in classification mode, what can we do when the first categories have an equal number of votes with K-NN?**

- Use weighted voting (giving more weight to closer points).
- Reduce K or choose the most frequent class in the dataset as a tie-breaker.

## Gaps

The article was written mainly from a ChatGPT draft and cites two IBM pages and three DataCamp tutorials, so several of its claims have no source of their own.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| The MNIST answer gives an accuracy above 90% without a source and explains it partly by "low-dimensional" patterns, although an MNIST image has one feature per pixel. | The figure and the explanation are what a reader would quote. | The [MNIST database page](https://web.archive.org/web/20231229081350/http://yann.lecun.com/exdb/mnist/) (archived copy; the original page at yann.lecun.com no longer lists it): each digit is a 28x28 image, so 784 pixel features, and its results table gives a 5.0% test error for K-nearest neighbours with Euclidean distance (LeCun et al., 1998), which supports "above 90%" but not "low-dimensional". |
| The 1,000-class answer attributes the cost to the number of classes, while the complexity answer gives a cost that grows with the number of training examples $$N$$ and features $$d$$. | The two answers disagree on what drives the cost. | The complexity analysis on the [IBM KNN page](https://www.ibm.com/think/topics/knn). |
| The complexity answer gives $$O(N \cdot d)$$ per prediction for a brute-force search; index structures such as k-d trees, which change that cost, are not discussed. | A reader may take the brute-force cost as the only option. | The [scikit-learn nearest neighbors guide](https://scikit-learn.org/stable/modules/neighbors.html): brute-force query time grows as $$O[DN]$$, a ball tree query as about $$O[D \log N]$$, and a k-d tree query is close to $$O[D \log N]$$ for fewer than about 20 features but nears $$O[DN]$$ above that. |
| The tie-break answer suggests "reducing K to an odd number" for binary classification; choosing an odd $$K$$ from the start avoids ties, and an odd $$K$$ does not prevent ties with three or more classes: with $$K = 3$$ and three classes, the three neighbours can each belong to a different class. | The advice is incomplete for multi-class problems. | The tie-breaking discussion on the [IBM KNN page](https://www.ibm.com/think/topics/knn). |
| The prerequisites on supervised learning, decision boundaries, cross-validation and feature scaling come from general knowledge, not from the cited sources. | They frame how the reader understands the choice of $$K$$ and $$p$$. | The [IBM KNN page](https://www.ibm.com/think/topics/knn) and the [IBM video on KNN](https://www.youtube.com/watch?v=b6uHw7QW_n4). |
| The comparisons with the Perceptron, CNNs and Transformers rest on the site's own articles and on general knowledge, without an external source. | They are summaries, not sourced statements about those models. | [Perceptron - a simple, binary neural network architecture]({{site.url_complet}}/2024/11/25/perceptron-introduction/), [Convolutional Neural Networks (CNNs) - Overview]({{site.url_complet}}/2024/11/19/convolutional-neural-networks-overview/) and [Transformers - Attention is All You Need]({{site.url_complet}}/2025/01/13/transformers/). |
| The curse-of-dimensionality answers state the loss of contrast between near and far points without a formal statement or a source. | It is the main argument against KNN on high-dimensional data. | A textbook treatment of distance concentration in high dimensions. |

## References

- ChatGPT with the input "Write an article about K Nearest Neighbor (KNN)" 
- [IBM - KNN](https://www.ibm.com/think/topics/knn)
- [IBM video - What is the K-Nearest Neighbor (KNN) Algorithm?](https://www.youtube.com/watch?v=b6uHw7QW_n4)
- [Wikipedia - Euclidean_distance](https://en.wikipedia.org/wiki/Euclidean_distance)
- [datacamp - What is Manhattan Distance?](https://www.datacamp.com/tutorial/manhattan-distance)
- [datacamp - Minkowski Distance: A Comprehensive Guide](https://www.datacamp.com/tutorial/minkowski-distance)
- [datacamp - Python absolute value tutorial](https://www.datacamp.com/tutorial/python-absolute-value-a-quick-tutorial)

Cited in the Gaps table:

- Yann LeCun, Corinna Cortes and Chris Burges, [The MNIST database of handwritten digits](https://web.archive.org/web/20231229081350/http://yann.lecun.com/exdb/mnist/), undated page, Internet Archive copy of 2023-12-29, accessed 2026-12-29
- scikit-learn, [Nearest Neighbors user guide](https://scikit-learn.org/stable/modules/neighbors.html), undated documentation page (stable version), accessed 2026-12-29

### Related articles

- [Machine Learning - Supervised vs. Unsupervised Learning]({{site.url_complet}}/2025/01/22/supervised-unsupervised-learning/)
- [Perceptron - a simple, binary neural network architecture]({{site.url_complet}}/2024/11/25/perceptron-introduction/)
- [Convolutional Neural Networks (CNNs) - Overview]({{site.url_complet}}/2024/11/19/convolutional-neural-networks-overview/)
- [Transformers - Attention is All You Need]({{site.url_complet}}/2025/01/13/transformers/)
