---
layout: post
title: Machine Learning - Supervised vs. Unsupervised Learning
date: 2025-01-22
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: ai
tags: supervised unsupervised learning machine-learning
description: This article explains the difference between supervised and unsupervised learning in Machine Learning with several examples.
image: /assets/article/mlg/supervised-unsupervised-learning.png
isMath: true
isMermaid: true
---

Supervised and unsupervised learning are the two main families of machine learning algorithms. They differ on one point: whether the training data carries labels.

Which family fits depends on the data you have and on what you want out of it. This article compares the two and gives examples of each.

> This article comes mainly from this video by IBM: [Supervised VS. Unsupervise Learning](https://www.youtube.com/watch?v=W01tIRP_Rqs). Then:
>
> - A transcript has been generated with [NoteGPT](https://notegpt.io/)
> - A more formal article has been made with ChatGPT from this transcript
> - Finally, I have perform a few addition and personal notes.

[TOC]

## What you need to know first

The article defines both families itself; it relies on a few general machine learning notions that it uses without explaining them.

- **A model is a function.** Training produces a function $$h$$ that maps the input values of an example (its predictors, or features) to an output. The FAQ writes the prediction as $$\hat{y} = h(x)$$.
- **Generalization and the test set.** A model is useful when it predicts well on data it has not seen. This is measured on a test set kept apart from the training set; a model that fits the noise of its training data overfits and looks better on paper than in use.
- **Similarity between data points.** Clustering groups points "based on similarities", which in practice means a distance computed on their features; [K-Nearest Neighbor (KNN) Algorithm  - Overview]({{site.url_complet}}/2025/02/10/knn-algorithm-overview/) shows the usual distance metrics.
- **Algorithms named in passing.** Logistic regression, decision trees, random forests, support vector machines, k-means and hierarchical clustering appear as examples of each family; the article names them without describing how they work.

## What is Supervised Learning?

Supervised learning involves training a machine learning algorithm on a **labeled dataset** called the training set, where each data point has an associated output. The algorithm learns from these labeled inputs to generalize patterns and make predictions about new, unseen data.

For example, consider a dataset of emails labeled as “spam” or “not spam.” A supervised learning model, after training, can classify future emails into these categories with high accuracy.

Supervised learning can be categorized into two main tasks:

### Classification

> Predicting discrete labels, such as categorizing emails or identifying whether a tumor is malignant or benign. Common algorithms include logistic regression, decision trees, random forests, and support vector machines (SVMs).

It is similar to regression except output values are labels or categories

Example :

Predictor values: age, gender, income, profession

Output value: buyer, non-buyer

### Regression

> Predicting continuous values, like forecasting house prices or stock trends. Popular methods include linear and polynomial regression. Despite its name, logistic regression predicts class probabilities and is used for classification.

Training data, each example: 

- Set of predictor values - “independent variables” 
- Numeric output value - “dependent variable” 

Model is function from predictors to output

- Use model to predict output value for new predictor values 

Example:

Predictors: mother height, father height, current age 

Output: height

----

## What is Unsupervised Learning?

Unsupervised learning operates without labeled data. Instead, it identifies patterns, structures, or relationships within the dataset. The algorithm groups the data or reduces its dimensions without explicit human guidance.

Key tasks in unsupervised learning include:

1. **Clustering**: Grouping data points based on similarities. A common example is customer segmentation, where users are grouped by behaviors or demographics.
2. **Association**: Identifying relationships between variables, such as which items are often purchased together in a store.
3. **Dimensionality Reduction**: Simplifying datasets while retaining essential information, often used in preprocessing, like cleaning image data or reducing noise.

-----

## Core Differences Between Supervised and Unsupervised Learning

The table compares the two families on their data, objective, examples, human effort and results.

| Feature                | Supervised Learning                   | Unsupervised Learning                         |
| ---------------------- | ------------------------------------- | --------------------------------------------- |
| **Data Requirements**  | Requires labeled data                 | Works with unlabeled data                     |
| **Objective**          | Predict outcomes based on input data  | Discover hidden structures or patterns        |
| **Examples**           | Spam detection, price prediction      | Customer segmentation, market basket analysis |
| **Human Intervention** | Needs labeled training data upfront   | No labeling required                          |
| **Accuracy**           | Typically more accurate and efficient | May lack transparency in results              |

### Which Should You Use?

The choice between supervised and unsupervised learning depends on the type of data you have and your objectives:

- **Use Supervised Learning**: If you need precise predictions and have access to labeled datasets. For instance, predicting commute times based on weather conditions or diagnosing diseases using medical scans.
- **Use Unsupervised Learning**: When your dataset is unlabeled or you want to discover underlying patterns. It’s ideal for tasks like clustering similar customer behaviors or detecting anomalies in network traffic.

### The Middle Ground: Semi-Supervised Learning

Sometimes only a portion of a dataset is labeled. That is the case **semi-supervised learning** covers. It combines aspects of both supervised and unsupervised learning, which works well for domains like medical imaging. For instance, a small subset of labeled scans can guide the model to label the remaining images more accurately.

-----

## Conclusion

Supervised and unsupervised learning are not mutually exclusive; they address different problems. 

- Supervised learning is ideal for making predictions and ensuring accuracy.
- It splits into classification, which predicts discrete labels, and regression, which predicts continuous values.
- Unsupervised learning finds structure in unlabeled data. 
- Its main tasks are clustering, association and dimensionality reduction.
- Semi-supervised learning sits between the two: a few labels steer an otherwise unlabeled dataset.

The choice comes down to what your dataset contains and what you want to extract from it. 

Other families exist as well, from reinforcement learning to hybrid models. 

The diagram summarises the choice: whether the data carries labels decides the family, and the family decides the tasks available.

```mermaid
flowchart LR
    Q["Does the training data carry labels?"] -->|"yes"| S["Supervised learning: predict outcomes"]
    Q -->|"no"| U["Unsupervised learning: discover structure"]
    Q -->|"only part of it"| SS["Semi-supervised learning: a few labels guide the rest"]
    S --> C["Classification: discrete labels, for example spam or not spam"]
    S --> R["Regression: continuous values, for example a house price"]
    U --> CL["Clustering: customer segmentation"]
    U --> A["Association: items bought together"]
    U --> D["Dimensionality reduction: simpler data, same essentials"]
```

The mindmap below was made with ChatGPT and [PlantUML](https://www.plantuml.com/plantuml/).

![Mindmap of machine learning splitting into supervised learning, with labeled data, spam and diagnosis examples, classification and regression, and unsupervised learning, with clustering and anomaly detection]({{site.url_complet}}/assets/article/mlg/supervised-unsupervised-learning.png)

----

## Annex

### Key Terms

The table defines the terms of the article, from labels and data sets to the tasks of each learning family.

| Term | Definition |
|------|------------|
| **Label** | The known output attached to a data point, such as "spam" or "not spam", that a supervised algorithm learns to predict. |
| **Training set** | The labeled dataset a supervised algorithm learns from, where each data point comes with its associated output. |
| **Test set** | Data kept apart from the training set and used to measure how well the model generalizes to unseen data. |
| **Predictor (independent variable)** | An input value of an example, such as age or income, from which the model computes its output. |
| **Output (dependent variable)** | The value the model predicts from the predictors: a category in classification, a number in regression. |
| **Hypothesis $$h(x)$$** | The model function that maps an input $$x$$ to a prediction $$\hat{y}$$, the hat marking an estimate as opposed to the true value $$y$$. |
| **Supervised learning** | Training an algorithm on labeled data so that it learns to predict the output for new inputs. |
| **Classification** | A supervised task that predicts a discrete label or category, such as spam detection or buyer versus non-buyer. |
| **Regression** | A supervised task that predicts a continuous numeric value, such as a house price or a person's height. |
| **Unsupervised learning** | Learning from unlabeled data by finding patterns, groups or relationships without predefined outputs. |
| **Clustering** | An unsupervised task that groups data points by similarity, for example customer segmentation or grouping news articles. |
| **Association** | An unsupervised task that finds relationships between variables, such as items often purchased together. |
| **Dimensionality reduction** | An unsupervised technique that simplifies a dataset while keeping its essential information, often as preprocessing. |
| **Semi-supervised learning** | An approach for datasets where only part of the data is labeled, using the labeled subset to guide learning on the rest. |
| **Overfitting** | A model fitting patterns specific to the data it was trained on, which makes its measured performance look better than its real-world performance. |

## Frequently Asked Questions

### Supervised VS Unsupervised learning

Of the following examples, which one would you address using a supervised or an unsupervised learning algorithm? Give some explanations for your answers.

**Q: a) Given email labeled as spam/not spam, learn a spam filter: supervised or unsupervised?**

**Algorithm:** Supervised learning.
**Explanation:** The dataset includes labeled examples (spam or not spam), which makes this a supervised learning task. The algorithm learns a classification model based on these labels to predict the category of new emails.

**Q: b) Given a set of news articles found on the web, group them into sets of related articles: supervised or unsupervised?**

**Algorithm:** Unsupervised learning.
**Explanation:** The task involves grouping the articles into clusters based on similarity without any predefined labels or categories. This is a typical use case for clustering algorithms like k-means or hierarchical clustering.

**Q: c) Given a database of customer data, automatically discover market segments and group customers into different market segments: supervised or unsupervised?**

**Algorithm:** Unsupervised learning.
**Explanation:** Market segmentation aims to group customers based on shared characteristics without prior knowledge of the groups. Clustering algorithms are commonly used for this purpose.

**Q: d) Given a dataset of patients diagnosed as either having glaucoma or not, learn to classify new patients as having glaucoma or not: supervised or unsupervised?**

**Algorithm:** Supervised learning.
**Explanation:** The dataset includes labeled examples (patients diagnosed as having glaucoma or not), making this a supervised classification problem. The algorithm learns to classify new patients based on these labels.

### General question

**Q: Can we transform a regression problem into a classification problem? What would be the benefits of doing so?**

Yes, we can transform a regression problem into a classification problem. This is often done by discretizing the continuous output variable into predefined bins or categories. For example, instead of predicting the exact age of a person (regression), we could classify them into age groups like 0–10, 11–20, etc. (classification).

**Benefits:**

- **Simplified outputs:** The transformation can make the problem easier to interpret and solve, especially when precise numerical predictions are not necessary.
- **Robustness to noise:** Classification models are often less sensitive to small variations in data than regression models.
- **Direct applicability:** Some tasks, such as decision-making based on ranges or categories, naturally align better with classification than regression.

**Q: Why is it important that a test set is independent of the training set in a machine learning system?**

An independent test set is critical to ensure that the model's performance evaluation reflects its ability to generalize to unseen data. If the test set is not independent of the training set:

- The model may overfit to the shared patterns between the training and test sets, resulting in overly optimistic performance metrics.
- The evaluation will fail to accurately measure the model's real-world applicability, undermining trust in its deployment.

**Q: What is the meaning of the hat in the equation y^=h(x)?**

$$
\begin{aligned}
\hat{y} = h(x)
\end{aligned}
$$

The hat symbol (`^`) represents an estimated or predicted value. 

- `h(x)` is the hypothesis or the model function that makes a prediction based on input `x`.
- `y^` is the predicted output, as opposed to `y`, which is the actual or true value.

**Q: What is the difference between machine learning and statistics?**

**Machine Learning:**

- Focuses on building predictive models that can generalize to unseen data.
- Often deals with large, high-dimensional datasets.
- Emphasizes automation, scalability, and iterative learning from data.

**Statistics:**

- Focuses on understanding relationships and testing hypotheses using data.
- Typically deals with smaller datasets with strong assumptions about distributions.
- Prioritizes interpretability and inference.

While there is overlap, machine learning is more application-driven, and statistics is more theory-driven.

**Q: Is a detection system a regression or classification system? Give an example.**

A detection system is typically a **classification system**. Its goal is to classify whether a particular object or event is present or absent in the input data.

**Example:** A face detection system classifies regions of an image as either containing a face, the positive class, or not containing a face, the negative class.

## Gaps

The article was built from an IBM video through a generated transcript and a ChatGPT draft, so several statements have no source of their own.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| The NoteGPT transcript and the ChatGPT draft were not checked line by line against the video. | Statements attributed to the video may come from the draft instead. | The [IBM video, Supervised vs. Unsupervised Learning](https://www.youtube.com/watch?v=W01tIRP_Rqs). |
| The comparison table says supervised learning is "typically more accurate and efficient" and the Conclusion says it ensures accuracy, without a source; the unsupervised cell of the same row speaks of transparency, a different property. | The row compares two different things and states a general advantage with no evidence. | The [IBM video](https://www.youtube.com/watch?v=W01tIRP_Rqs) for the claim it makes about accuracy. |
| The spam example says a trained model classifies future emails "with high accuracy", without a figure or a source. | A reader may take it as a measured result. | A spam-filtering benchmark, or drop the qualifier. |
| The FAQ says classification models are often less sensitive to small variations in data than regression models, without a source. | It is the main benefit given for turning a regression into a classification. | A textbook or course treatment of discretizing a regression target. |
| The FAQ contrast between machine learning and statistics is a generalization from the ChatGPT draft. | It reads as settled while the boundary between the fields is debated. | A source that discusses the two cultures of statistical modelling. |
| The semi-supervised medical imaging example has no cited source. | It is the only example of the semi-supervised case. | The [IBM video](https://www.youtube.com/watch?v=W01tIRP_Rqs), to see whether it gives the example. |
| "Other families exist as well, from reinforcement learning to hybrid models" is not developed or sourced. | Reinforcement learning is a third main family in most taxonomies, not a footnote. | Sutton and Barto, [Reinforcement Learning: An Introduction](http://incompleteideas.net/book/the-book-2nd.html), 2nd edition, section 1.1, which calls reinforcement learning "a third machine learning paradigm, alongside supervised learning and unsupervised learning and perhaps other paradigms". |
| The prerequisites (model as a function, test set and overfitting, distance-based similarity, the algorithms named in passing) come from general knowledge. | They frame the reader's understanding of the body. | The [Stanford regression slides](https://web.stanford.edu/class/cs102/lectureslides/RegressionSlides.pdf) and the [scikit-learn linear models page](https://scikit-learn.org/stable/modules/linear_model.html#logistic-regression); the [scikit-learn cross-validation guide](https://scikit-learn.org/stable/modules/cross_validation.html) states the test-set and overfitting point. |

## References

- ChatGPT with the input 
  - "Write me an article to compare supervise and unsupervided learning. Use this transcript to help you"
  - For the FAQ: "Give answer for each question"
- IBM video: [Supervised VS. Unsupervise Learning](https://www.youtube.com/watch?v=W01tIRP_Rqs)
- Specific topic
  - [Stanford - Machine Learning - Regression](https://web.stanford.edu/class/cs102/lectureslides/RegressionSlides.pdf)
  - [scikit-learn - Linear Models, Logistic regression](https://scikit-learn.org/stable/modules/linear_model.html#logistic-regression)
- Cited in the Gaps table: scikit-learn, [Cross-validation: evaluating estimator performance](https://scikit-learn.org/stable/modules/cross_validation.html), undated documentation page (stable version), accessed 2026-12-29
- Cited in the Gaps table: Richard S. Sutton and Andrew G. Barto, [Reinforcement Learning: An Introduction](http://incompleteideas.net/book/the-book-2nd.html), 2nd edition, MIT Press, 2018, section 1.1, accessed 2026-12-29

### Related articles

- [K-Nearest Neighbor (KNN) Algorithm  - Overview]({{site.url_complet}}/2025/02/10/knn-algorithm-overview/)
- [Perceptron - a simple, binary neural network architecture]({{site.url_complet}}/2024/11/25/perceptron-introduction/)
- [Microsoft qlib - Architecture, Alpha Research Workflow, Backtesting and Security Review]({{site.url_complet}}/2026/11/18/microsoft-qlib-quant-research-platform/)
