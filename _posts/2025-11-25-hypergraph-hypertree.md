---
layout: post
title: "Hypergraphs and Hypertrees - From Acyclic Hypergraphs to the XMSS and SLH-DSA Hypertree"
date:   2025-11-25
last_modified_at: 2026-12-29
locale: en-GB
lang: en
categories: programmation cryptography
tags: graph hypertree hypergraph tree xmss slh-dsa hash-based merkle-tree
description: Hypergraphs, α-acyclicity, the Helly property and hypertrees, then the XMSS, XMSS^MT and SLH-DSA hypertree, and how the two meanings of hypertree relate.
isMath: true
isMermaid: true
image: /assets/article/programmation/hypergraph/2025-11-25-hypergraph-hypertree-mindmap.png
---

A **hypergraph** is a generalisation of a graph in which an edge, called a hyperedge, may join any number of vertices instead of exactly two. Ordinary graphs are the hypergraphs whose hyperedges all have two vertices, and the seven lines of the Fano plane, defined below, form a hypergraph whose hyperedges all have three. Among hypergraphs, a **hypertree** is one whose hyperedges can all be laid out as connected pieces of a single tree; hypertrees are the duals of the α-acyclic hypergraphs, the class on which many constraint satisfaction problems and database queries become tractable.

Cryptography uses the same word for another object. [RFC 8391](https://datatracker.ietf.org/doc/html/rfc8391) and [FIPS 205](https://csrc.nist.gov/pubs/fips/205/final) call *hypertree* the layered structure of XMSS^MT and SLH-DSA, in which Merkle trees of one-time keys sign the roots of other Merkle trees. The two notions share a name, not a definition.

This article first defines hypergraphs, α-acyclicity, the Helly property and hypertrees, with the Fano plane as a counter-example. It then summarises how XMSS, XMSS^MT and SLH-DSA build their hypertree and why they use one; a [separate article]({{site.url_complet}}/2026/12/04/xmss-hypertree-construction-xmss-mt-slh-dsa/) details that construction. The last part states what each source calls a hypertree and shows, with a construction of this article, in which sense the signature structure is also a hypertree of hypergraph theory.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes ordinary graph vocabulary (vertex, edge, path) and the basic idea of a digital signature. It uses the following notions without deriving them.

- **Trees and subtrees**: a tree is a connected graph with no cycle, and the subgraph induced by a set of vertices keeps exactly the edges between those vertices. A connected graph with $$n$$ vertices is a tree exactly when it has $$n - 1$$ edges, which the last part of the article uses. The [article on graph-theoretic models and depth-first search]({{site.url_complet}}/2026/10/26/graph-theoretic-models-dfs-bfs/) recalls the basic graph notions.
- **Chordal graph**: a graph in which every cycle of length four or more has a chord, an edge joining two non-consecutive vertices of the cycle. A graph with no cycle at all, such as a tree, is chordal.
- **Line graph of a hypergraph**: the graph whose vertices are the hyperedges, with two of them adjacent when the hyperedges intersect. The article uses it, together with the Helly property, to characterise hypertrees.
- **Constraint satisfaction problems and join trees**: in a CSP or a database query, each constraint or relation involves a subset of the variables, so the problem forms a hypergraph. A join tree arranges the hyperedges in a tree so that, for every vertex, the hyperedges containing it form a connected subtree.
- **Merkle tree and authentication path**: a Merkle tree hashes pairs of nodes level by level up to a single root. The authentication path of a leaf is the list of sibling nodes, one per level, that lets a verifier recompute the root from that leaf. The [Merkle tree variants article]({{site.url_complet}}/2026/12/03/merkle-tree-variants-glossary/) covers the construction.
- **One-time signatures and WOTS+**: a one-time key may sign a single message, because signatures of two different messages under the same key reveal enough secret values to forge. WOTS+ is the Winternitz one-time scheme used by XMSS and SLH-DSA; the [Winternitz article]({{site.url_complet}}/2024/05/30/winternitz-signature-scheme/) explains it.
- **Stateful and stateless signatures**: a stateful scheme requires the signer to record which one-time keys are already spent and to update that record after every signature. A stateless scheme needs no such record.

## Hypergraphs: Definitions and Constructions

A **hypergraph** is a pair

$$
\begin{aligned}
H = (V, E)
\end{aligned}
$$

where $$V$$ is a finite set of **vertices** and $$E$$ is a family of **hyperedges**, each hyperedge being a subset of the vertices:

$$
\begin{aligned}
e \subseteq V \quad \text{for every } e \in E.
\end{aligned}
$$

The family $$E$$ may contain the same subset twice; when it does not, $$E$$ is a set ([Bretto](https://www.math.ucdavis.edu/~saito/data/tensor/bretto_hypergraph-theory.pdf), pp. 1-3). The vocabulary the article needs is the following:

- **Degree**: the degree $$d(x)$$ of a vertex $$x$$ is the number of hyperedges containing it. The **star** $$H(x)$$ is the family of those hyperedges.
- **k-uniform**: every hyperedge has exactly $$k$$ vertices, $$\forall e \in E,\ \lvert e \rvert = k$$. An ordinary graph is a 2-uniform hypergraph.
- **k-regular**: every vertex has degree $$k$$.
- **Simple and linear**: a hypergraph is simple when no hyperedge is contained in another one, and linear when it is simple and any two hyperedges share at most one vertex.
- **Subhypergraph**: a hypergraph made of some of the hyperedges of $$H$$, on a set of vertices that contains them (Bretto, p. 2).
- **Dual hypergraph**: the dual $$H^\star$$ has the hyperedges of $$H$$ as its vertices and, for each vertex $$x$$ of $$H$$, the star $$H(x)$$ as a hyperedge. The dual of the dual is $$H$$ again, and the dual of a k-uniform hypergraph is k-regular, and conversely (Bretto, pp. 6-7).
- **Line graph**: $$L(H)$$ has the hyperedges as vertices, two of them adjacent when they intersect ([Di Fonzo](https://arxiv.org/pdf/2504.15570), p. 2).

Hypergraphs model relations among more than two objects at once. Texas A&M describes one research use, modelling the teams of an organisation or the bus routes of a city as hyperedges to study the resilience of the whole network ([Texas A&M Engineering, June 2025](https://engineering.tamu.edu/news/2025/06/hypergraphs-are-worth-the-hype.html)). Hypergraph neural networks learn on such higher-order data, for example group discussions or co-purchases; the [tutorial by Kim, Antelmi, Lee, Polato, Gao and Shin](https://sites.google.com/view/hnn-tutorial) covers their message-passing schemes and applications ([YouTube teaser](https://www.youtube.com/watch?v=yQRzCkHZFu4)).

## Cycles and Acyclicity in Hypergraphs

### The Graham reduction and α-acyclicity

A tree is a graph without a cycle, but a hypergraph has several inequivalent notions of cycle, and therefore several notions of acyclicity. The weakest, α-acyclicity, which defines the largest class, is tested by the **Graham reduction**, which applies two operations as long as one of them is possible (Bretto, p. 72):

- **GR1**: delete a vertex of degree at most 1, that is, a vertex that belongs to at most one hyperedge;
- **GR2**: delete a hyperedge contained in another hyperedge.

A hypergraph is **α-acyclic** if the Graham reduction removes every hyperedge, and **α-cyclic** if the process gets stuck with hyperedges left. An emptied hyperedge counts as removed, since Bretto's hypergraphs have no empty hyperedge (p. 1). Two small examples show both outcomes:

- $$\{1,2,3\}, \{3,4\}, \{4,5\}$$ is α-acyclic: GR1 removes vertices 1, 2 and 5, leaving $$\{3\}, \{3,4\}, \{4\}$$; GR2 removes $$\{3\}$$ and $$\{4\}$$, which lie inside $$\{3,4\}$$; GR1 then empties the last hyperedge.
- The triangle $$\{1,2\}, \{2,3\}, \{1,3\}$$ is α-cyclic: every vertex has degree 2 and no hyperedge contains another, so neither operation applies.

Bretto calls this outcome termination; his Theorem 4.12 (pp. 72-73) lists equivalent conditions, among them the duality described below.

The database and constraint literature describes the same class with **join trees**. A join tree is a tree on the hyperedges in which, for every vertex, the hyperedges containing it form a connected subtree. A hypergraph has one if and only if it is α-acyclic ([Gottlob, Greco and Scarcello](https://www.mat.unical.it/~ggreco/files/GottlobGrecoScarcello.pdf), p. 7).

### Stronger notions: β- and γ-acyclicity

A **β-cycle** is a sequence $$(x_0, e_1, x_1, e_2, \dots, e_k, x_k = x_0)$$ with $$k \ge 3$$ in which every vertex $$x_i$$, for $$0 \le i \le k - 1$$, belongs to $$e_i$$ and $$e_{i+1}$$ and to no other hyperedge of the cycle, where $$e_0$$ is read as $$e_k$$ (Bretto, p. 73). A hypergraph is β-acyclic if it has no β-cycle, which by Bretto's Theorem 4.13 holds if and only if all its subhypergraphs are α-acyclic.

A **γ-cycle** drops the condition for one vertex only, the one that closes the cycle: it lies in $$e_k$$ and $$e_1$$ but may also belong to other hyperedges of the cycle (Bretto, p. 75). Every β-cycle is therefore a γ-cycle, and γ-acyclicity implies β-acyclicity, which implies α-acyclicity.

The implications are strict. The hypergraph $$\{1,2,3\}, \{1,2,4\}, \{2,3,5\}, \{1,3,6\}$$ is α-acyclic: GR1 removes 4, 5 and 6, GR2 removes the three pairs inside $$\{1,2,3\}$$, and GR1 empties the rest. It still contains the β-cycle $$(1, \{1,3,6\}, 3, \{2,3,5\}, 2, \{1,2,4\}, 1)$$, and the subhypergraph of those three hyperedges reduces to the α-cyclic triangle. Only α-acyclicity is needed later; β and γ return for the Fano plane.

## Hypertrees

### Host-tree definition

A hypergraph $$H = (V, E)$$ is a **hypertree** if there exists a tree $$T$$ with vertex set $$V$$ such that every hyperedge induces a connected subtree of $$T$$:

$$
\begin{aligned}
\forall e \in E,\quad T[e] \ \text{is connected}.
\end{aligned}
$$

Such a tree is a **host tree** of $$H$$, and it need not be unique ([Di Fonzo](https://arxiv.org/pdf/2504.15570), p. 2; Bretto, p. 33). Hypertrees are also called **arboreal hypergraphs** ([Dourado, Protti and Szwarcfiter](https://www.combinatorics.org/ojs/index.php/eljc/article/view/DS17), p. 6), and Bretto calls them **subtree hypergraphs** (p. 33).

For example, $$\{1,2\}, \{1,3\}, \{1,4\}$$ is a hypertree: the tree with edges 1-2, 1-3 and 1-4 is a host tree, since each hyperedge is one of its edges. The duality section draws a less trivial one.

### Helly property

A family of hyperedges is **intersecting** when every two of its members share a vertex. A hypergraph has the **Helly property** if every intersecting family has a non-empty common intersection (Bretto, p. 30):

$$
\begin{aligned}
\text{if every two members of } \mathcal{S} \subseteq E \text{ intersect,} \quad \text{then} \quad \bigcap \mathcal{S} \neq \varnothing.
\end{aligned}
$$

A hypergraph with this property is a **Helly hypergraph**. Three hyperedges that intersect pairwise but have no common vertex form a **triangle**, and a hypergraph containing one is not Helly. Dourado, Protti and Szwarcfiter (p. 5) give two small examples:

- with $$V = \{1, 2, 3, 4\}$$, the hypergraph with $$E = \{\{1,2\}, \{1,3\}, \{1,4\}\}$$ is Helly, since every intersecting family contains vertex 1;
- the hypergraph with $$E = \{\{1,2\}, \{1,3\}, \{2,3\}\}$$ is not Helly, since its three hyperedges form a triangle; it is the α-cyclic triangle of the Graham section.

Checking every intersecting family can take exponentially many tests, but a test on triples of vertices suffices: a hypergraph is Helly if and only if, for every three vertices, the hyperedges containing at least two of them have a common vertex. Bretto states it as Gilmore's characterisation (Corollary 2.1, p. 32); Dourado, Protti and Szwarcfiter give the same test as their Algorithm 2.1, citing Berge, with a running time of $$O(n^4 m)$$ for $$n$$ vertices and $$m$$ hyperedges (p. 5).

**Hypertrees are Helly**, because subtrees of a tree have the Helly property. Bretto proves it as Proposition 2.4 (p. 34), and Dourado, Protti and Szwarcfiter state it as Theorem 2.2 (p. 6). Bretto's proof uses the triple test: in a tree, the three paths joining three vertices $$u, v, w$$ have a common vertex, and every subtree containing two of $$u, v, w$$ contains the path between them, hence that vertex.

### The Helly and chordal characterisation

Checking the host-tree definition directly means searching for a tree. The following theorem, due to Duchet, Flament and Slater, replaces that search with two tests on $$H$$ itself, the triple test above and the chordality of $$L(H)$$:

> A hypergraph $$H$$ is a hypertree if and only if $$H$$ is Helly and its line graph is chordal.

It appears as Theorem 2.1 of Dourado, Protti and Szwarcfiter (p. 6), Theorem 2.2 of Bretto (p. 35) and Theorem 1.1 of Di Fonzo (p. 2).

Both conditions are needed. The Fano plane below has a chordal line graph and is not Helly. Conversely, the 4-cycle $$\{1,2\}, \{2,3\}, \{3,4\}, \{1,4\}$$, as a 2-uniform hypergraph, is Helly, since no three of its hyperedges meet pairwise, but its line graph is a chordless 4-cycle; indeed a host tree would need all four hyperedges as edges, and a tree on 4 vertices has 3.

### Duality with α-acyclic hypergraphs

Hypertrees and α-acyclic hypergraphs are dual. By Bretto's Theorem 4.12, $$H$$ is α-acyclic if and only if $$H^\star$$ is a hypertree; since the dual of the dual is $$H$$, $$H$$ is a hypertree if and only if $$H^\star$$ is α-acyclic. Di Fonzo (pp. 2-4) calls hypergraphs whose dual is a hypertree **dual hypertrees** and characterises them by the two operations of the Graham reduction in his Theorem 1.3, which cites Beeri, Fagin, Maier and Yannakakis. He does not use Graham's name, and his vertex rule removes a vertex that appears in only one edge, where Bretto's GR1 also removes vertices of degree 0.

Dourado, Protti and Szwarcfiter (p. 6) and Bretto (p. 35) note that dual hypertrees appear in relational database theory. The link with join trees is the following: a host tree of $$H$$ is a join tree of $$H^\star$$. A tree on the vertices of $$H$$ is a tree on the hyperedges of $$H^\star$$, and the hyperedges of $$H^\star$$ that contain the dual vertex $$e$$ are the stars of the vertices of $$e$$, so the join-tree condition for $$e$$ says that $$T[e]$$ is connected.

**Worked example.** Call $$a = \{1,2,3\}$$, $$b = \{3,4\}$$ and $$c = \{4,5\}$$ the hyperedges of the α-acyclic example of the Graham section. $$H^\star$$ has the vertices $$a, b, c$$ and the stars as hyperedges: $$\{a\}$$ for 1 and for 2, $$\{a,b\}$$ for 3, $$\{b,c\}$$ for 4, $$\{c\}$$ for 5. Its only host tree is the path $$a - b - c$$, which must contain the edges $$\{a,b\}$$ and $$\{b,c\}$$. The same path is a join tree of $$H$$ and, since $$a$$ and $$c$$ are disjoint, also $$L(H)$$. In the diagram, boxes are hyperedges of $$H$$ and each link carries their shared vertex, whose star is a hyperedge of $$H^\star$$.

```mermaid
flowchart LR
    A["a = {1, 2, 3}"] ---|"3, star {a, b}"| B["b = {3, 4}"]
    B ---|"4, star {b, c}"| C["c = {4, 5}"]
```

### Example: the Fano plane

The **Fano plane** is the finite projective plane of order 2: 7 points, 7 lines, 3 points on every line and 3 lines through every point, every pair of points lying on exactly one line (Bretto, p. 3). With the points as vertices and the lines as hyperedges it becomes the hypergraph

$$
\begin{aligned}
V &= \{1, 2, 3, 4, 5, 6, 7\} \\
E &= \big\{ \{1,2,3\}, \{1,4,5\}, \{1,6,7\}, \{2,4,6\}, \{2,5,7\}, \{3,4,7\}, \{3,5,6\} \big\}
\end{aligned}
$$

This labelling differs from Bretto's but satisfies the same conditions. Its properties follow from the counts:

- **3-uniform**: every line has 3 points.
- **3-regular**: every point lies on 3 lines.
- **Linear**: any two lines meet in exactly one point, so in at most one.
- **Steiner triple system** $$S(2,3,7)$$: every pair of the 7 points lies in exactly one hyperedge of size 3, which is the definition Bretto gives (p. 3).
- **Its dual is again an $$S(2,3,7)$$**: two lines meet in exactly one point, so every pair of dual vertices, two lines, lies in exactly one dual hyperedge, the star of that point.

The Fano plane fails every acyclicity notion above, and the proofs are short:

- **Not α-acyclic.** Every vertex has degree 3 and no line contains another, so the Graham reduction cannot start. It therefore has no join tree either.
- **Not β- or γ-acyclic.** This follows from the previous point; as an illustration, with $$e_1 = \{1,2,3\}$$, $$e_2 = \{1,4,5\}$$ and $$e_3 = \{2,4,6\}$$, the sequence $$(2, e_1, 1, e_2, 4, e_3, 2)$$ is a β-cycle: vertex 1 lies in $$e_1$$ and $$e_2$$ but not in $$e_3$$, vertex 4 in $$e_2$$ and $$e_3$$ but not in $$e_1$$, vertex 2 in $$e_3$$ and $$e_1$$ but not in $$e_2$$.
- **Not Helly.** The same three lines intersect pairwise (in 1, 4 and 2) and have no common point: they form a triangle.
- **Not a hypertree.** A hypertree is Helly. The Fano plane's line graph is the complete graph on 7 vertices, since any two lines meet, and a complete graph is chordal; the Fano plane therefore fails the characterisation through the Helly condition alone. Its dual, an $$S(2,3,7)$$, is not α-acyclic either, as the duality requires.

| Property | Does the Fano plane satisfy it? | Why |
| -------- | ------------------------------- | --- |
| Hypergraph | Yes | points are vertices, lines are hyperedges |
| 3-uniform and 3-regular | Yes | 3 points per line, 3 lines per point |
| Linear | Yes | two lines meet in exactly one point |
| Helly | No | $$\{1,2,3\}, \{1,4,5\}, \{2,4,6\}$$ form a triangle |
| Chordal line graph | Yes | the line graph is complete |
| Hypertree | No | not Helly |
| α-acyclic (join tree) | No | the Graham reduction cannot start |
| β- and γ-acyclic | No | $$(2, e_1, 1, e_2, 4, e_3, 2)$$ is a β-cycle |

## Use Cases

### Constraint satisfaction and database queries

The structure of a constraint satisfaction instance is the hypergraph whose vertices are the variables and whose hyperedges are the scopes of the constraints (Gottlob, Greco and Scarcello, p. 14). Many problems that are NP-hard in general become efficiently solvable when that hypergraph is acyclic (p. 1), in the join-tree sense that the authors identify, after Fagin, with α-acyclicity (p. 7). Satisfiability is then decided from the leaves of the tree to its root, each node keeping only the partial solutions that agree with its children, and the instance has a solution if and only if the root keeps a non-empty set; on acyclic instances this is Yannakakis's algorithm (p. 15). The chapter extends the result to bounded **hypertree width**, measured by a hypertree decomposition; the acyclic hypergraphs are those of width one (pp. 7-8). This third use of the word hypertree is not treated further.

## The Hypertree in Hash-Based Signatures

This section gives only what the next section needs; the article [How XMSS Builds a Hypertree - From One Merkle Tree to XMSS^MT and the SLH-DSA Hypertree]({{site.url_complet}}/2026/12/04/xmss-hypertree-construction-xmss-mt-slh-dsa/) details the construction, the parameter sets, FORS and statefulness.

**XMSS** (RFC 8391, §4.1) places $$2^h$$ WOTS+ one-time keys at the leaves of a single perfect binary Merkle tree of height $$h$$. The root, with a public seed, is the public key, and a signature carries the index of the key used, its WOTS+ signature and the authentication path of $$h$$ nodes. The signer must never use an index twice, so XMSS is stateful.

**XMSS^MT and SLH-DSA** replace the single tree with layers of XMSS trees. RFC 8391 (§4.2) describes XMSS^MT as follows:

> XMSS^MT uses a tree of several layers of XMSS trees, a so-called hypertree. The trees on top and intermediate layers are used to sign the root nodes of the trees on the respective layer below. Trees on the lowest layer are used to sign the actual messages. All XMSS trees have equal height.

FIPS 205 defines "a hypertree is a tree of XMSS trees" in §3 and §7, and uses one in SLH-DSA, where the bottom WOTS+ keys sign the public keys of FORS few-time keys instead of messages.

In both, the structure has $$d$$ layers of trees of height $$h' = h/d$$, numbered from 0 at the bottom, and the root of the single top tree, with the public seed, forms the public key. Tree $$t$$ of layer $$j$$ is signed by leaf $$t \bmod 2^{h'}$$ of tree $$\lfloor t / 2^{h'} \rfloor$$ of layer $$j + 1$$; RFC 8391 computes it in Algorithm 16 and FIPS 205 in lines 7-8 of Algorithm 12.

The diagram shows $$d = 3$$ layers of trees of height 1. Solid lines are Merkle tree edges; dashed arrows go from a WOTS+ key to the value it signs. Only key 0 of the bottom tree is drawn signing; every bottom key signs one value in turn.

```mermaid
flowchart TB
    subgraph TOP["Layer 2: the single top tree"]
        R2["Root, in the public key"] --- A0["WOTS+ key 0"]
        R2 --- A1["WOTS+ key 1"]
    end
    subgraph MID["Layer 1, tree 0"]
        R10["Root"] --- B0["WOTS+ key 0"]
        R10 --- B1["WOTS+ key 1"]
    end
    MID1["Layer 1, tree 1 (same shape)"]
    subgraph BOT["Layer 0, tree 0"]
        R00["Root"] --- C0["WOTS+ key 0"]
        R00 --- C1["WOTS+ key 1"]
    end
    BOT1["Layer 0, tree 1"]
    BOT23["Layer 0, trees 2 and 3"]
    MSG["Message digest (XMSS^MT) or FORS public key (SLH-DSA)"]
    A0 -.->|"signs root"| R10
    A1 -.->|"signs root"| MID1
    B0 -.->|"signs root"| R00
    B1 -.->|"signs root"| BOT1
    MID1 -.->|"its two keys sign roots"| BOT23
    C0 -.->|"signs"| MSG
```

**Why the layers exist.** Computing the root of a single tree means computing all of its $$2^h$$ leaves. For XMSS-SHA2_20_256, with $$h = 20$$ and $$n = 32$$, RFC 8391 counts 1,268 × 10⁶ calls to F and H (§5.3.1, Table 3). With layers, the key generation algorithm computes only the top tree (RFC 8391, Algorithm 15), $$2^{h'}$$ leaves, while the signature budget stays $$2^h$$; the price is one more WOTS+ signature per layer. FIPS 205 (§7) gives the same reason for SLH-DSA: "As it would not be feasible for the parameter sets in this standard to have a single XMSS key with so many WOTS+ keys, SLH-DSA uses a hypertree to sign the FORS keys."

## Two Meanings of the Word Hypertree

### What the sources call a hypertree

Both cryptographic documents use the word for a tree whose nodes are trees, and neither relates it to hypergraphs:

- **RFC 8391** uses it once, in the sentence quoted above: "a tree of several layers of XMSS trees, a so-called hypertree" (§4.2).
- **FIPS 205** makes it a named component, the subject of its Section 7 "The SLH-DSA Hypertree", with the definition "A hypertree is a tree of XMSS trees" (§3, repeated in §7). It specifies hypertree signing and verification (`ht_sign`, `ht_verify`) and a hypertree signature size.

Neither document writes "hyper-tree", and neither mentions hyperedges, the Helly property or acyclicity. The hypergraph-theory hypertree of this article is a hypergraph with a host tree. A third use, met in the use cases and not treated here, comes from the constraint literature: in a hypertree decomposition, Gottlob, Greco and Scarcello call "hypertree" a rooted tree whose vertices are labelled with sets of vertices and of hyperedges (p. 7).

### The signature hypertree as a hypergraph

The question is whether the signature structure, read as a hypergraph, is a hypertree in the sense of the earlier sections. The construction below is this article's own; the sources do not make it. It covers XMSS^MT and the SLH-DSA hypertree alike, with $$d$$ layers of trees of height $$h'$$.

#### A host tree for the whole structure

Let $$T$$ be the graph whose vertices are all the nodes of all the XMSS trees, a leaf standing for its WOTS+ key pair. Its edges are:

- the parent-child edges inside each XMSS tree;
- for each tree below the top layer, one edge from its root to the leaf of the tree above whose WOTS+ key signs that root.

The signing leaf is the one given in the previous section: tree $$t$$ of layer $$j$$ is signed by leaf $$t \bmod 2^{h'}$$ of tree $$\lfloor t / 2^{h'} \rfloor$$ of layer $$j + 1$$. The map $$t \mapsto (\lfloor t / 2^{h'} \rfloor, t \bmod 2^{h'})$$ is injective, and layer $$j$$ holds $$2^{(d-1-j)\,h'}$$ trees while layer $$j + 1$$ holds $$2^{(d-2-j)\,h'} \cdot 2^{h'} = 2^{(d-1-j)\,h'}$$ leaves, so the map is a bijection: every leaf above the bottom layer signs exactly one root.

**$$T$$ is a tree.** Let $$N$$ be the number of XMSS trees. Each is a perfect binary tree of height $$h'$$, with $$2^{h'+1} - 1$$ nodes and $$2^{h'+1} - 2$$ edges, and every tree except the top one adds one connecting edge:

$$
\begin{aligned}
\lvert V(T) \rvert &= N \,(2^{h'+1} - 1) \\
\lvert E(T) \rvert &= N \,(2^{h'+1} - 2) + (N - 1) = \lvert V(T) \rvert - 1
\end{aligned}
$$

$$T$$ is also connected: from any node, climb to the root of its tree, cross the connecting edge to the signing leaf, and repeat; after at most $$d - 1$$ crossings the walk reaches the top tree. A connected graph with one edge fewer than vertices is a tree.

FORS does not change the picture. For each bottom leaf, the Merkle trees of the FORS key it signs (FIPS 205, §8), joined to one node for the compressed FORS public key, form one more tree; attaching that node to the leaf adds a single edge, and $$T$$ stays a tree. The two readings below use $$T$$ without the FORS part, which is still a tree: FORS nodes would lie in no hyperedge, and Bretto defines the dual only for hypergraphs without isolated vertices (p. 6).

The diagram shows $$T$$ for $$d = 2$$ and $$h' = 1$$: 9 vertices and 8 edges. Every line is an edge of $$T$$, and the box is the hyperedge of bottom tree 0 in the first reading below: its three nodes plus the top leaf that signs its root.

```mermaid
flowchart TB
    R["Top root, in the public key"]
    L1["Top leaf 1"]
    subgraph E0["Hyperedge of bottom tree 0"]
        L0["Top leaf 0"] ---|"connecting edge"| r0["Root of bottom tree 0"]
        r0 --- c00["Bottom leaf 0"]
        r0 --- c01["Bottom leaf 1"]
    end
    R --- L0
    R --- L1
    L1 ---|"connecting edge"| r1["Root of bottom tree 1"]
    r1 --- c10["Bottom leaf 2"]
    r1 --- c11["Bottom leaf 3"]
```

#### First reading: one hyperedge per XMSS tree

For each XMSS tree $$\tau$$, let $$e_\tau$$ be the set of its nodes plus, when $$\tau$$ is not the top tree, the leaf above that signs its root. Call $$H_A$$ the hypergraph of these hyperedges on the vertices of $$T$$.

- **$$H_A$$ is a hypertree with host tree $$T$$.** A Merkle tree is connected, and the extra leaf is adjacent in $$T$$ to its root, so each $$e_\tau$$ induces a connected subtree of $$T$$.
- **Its line graph is the documents' tree of trees.** The node sets of different XMSS trees are disjoint, so $$e_\tau$$ and $$e_\sigma$$ can only share a signing leaf. The signing leaf of $$\tau$$ lies in $$\sigma$$ exactly when $$\sigma$$ is the tree above $$\tau$$, and two trees never share a signing leaf, by the bijection. Two hyperedges therefore intersect exactly when one tree signs the other's root, and $$L(H_A)$$ is the graph with one vertex per XMSS tree and one edge from each tree to the tree above it: the tree of layers of XMSS trees that RFC 8391 describes, which FIPS 205 calls "a tree of XMSS trees".
- **The characterisation agrees.** $$L(H_A)$$ is a tree, so it has no cycle and is chordal. An intersecting family is a clique of $$L(H_A)$$, and a clique of a tree has at most two vertices; for one or two hyperedges, the Helly condition is the intersection itself, so $$H_A$$ is Helly.

#### Second reading: one hyperedge per signature

For each bottom WOTS+ key $$\ell$$, let $$F(\ell)$$ be the footprint of a signature made with it: the nodes of $$T$$ the verifier computes plus the authentication-path nodes it reads. Call $$H_B$$ the hypergraph of the $$2^h$$ footprints.

- **The computed nodes form the path from $$\ell$$ to the top root in $$T$$.** Within one tree, the verifier recomputes the WOTS+ public key and one node per level up to the root; that root is the message of the WOTS+ signature of the signing leaf above, whose public key the verifier computes next, and so on up to the top root (RFC 8391, Algorithm 17; FIPS 205, Algorithm 13). Consecutive nodes of this sequence are adjacent in $$T$$, so they form the unique path between $$\ell$$ and the top root.
- **The authentication nodes hang off that path.** Each is the sibling of a path node at the same level, so its parent is the next node of the path, and it is adjacent to the path in $$T$$.
- **$$H_B$$ is a hypertree with host tree $$T$$**, since each footprint is a path plus pendant vertices and induces a connected subtree. All footprints contain the top root, so $$H_B$$ is Helly with a common vertex, and its line graph is complete, hence chordal.

By the duality of the earlier section, the duals of $$H_A$$ and $$H_B$$ are α-acyclic, with $$T$$ as a join tree. A [verification script](https://github.com/rya-sge/access-denied/tree/master/verification/hypergraph-hypertree) checks both readings by brute force in five small cases, $$(d, h') = (2,2), (3,2), (2,3), (4,1)$$ and $$(3,1)$$; it skips the direct Helly test of the first reading in the two largest, $$(3,2)$$ and $$(2,3)$$, where the argument above applies. The same folder checks the Fano plane claims and the small examples of the hypergraph sections.

### Where the correspondence stops

The signature structure is therefore a hypertree in both readings, with limits that should be stated as plainly as the result:

- **The hypergraph view adds little to "a tree of trees".** Any family of connected vertex sets of a tree is a hypertree with that tree as host, so $$H_A$$ and $$H_B$$ are hypertrees for the single reason that $$T$$ is a tree. The questions hypergraph theory studies, such as whether a host tree exists or which trees can host a given hypergraph, do not arise, because $$T$$ is given by the construction.
- **The documents define no hyperedges.** The two readings are choices. A third choice, one hyperedge per XMSS tree without the signing leaf, gives pairwise disjoint hyperedges: a hypertree again, but the Helly property holds trivially and the line graph has no edge.
- **The layers have no counterpart in the host-tree notion.** The cryptographic hypertree is rooted and layered, and its edges carry a signing relation. A hypertree in the host-tree sense has no root, and its host tree need not be unique (Bretto, p. 33); only the hypertree decompositions of the use cases are built on a rooted tree.
- **The hypergraph readings carry no security meaning.** The security of SLH-DSA rests on properties of the hash functions (FIPS 205, §1.1), and the one-time constraint on WOTS+ keys is not a Helly or acyclicity property of either hypergraph.

## Conclusion

The word hypertree names two different objects: a hypergraph whose hyperedges are subtrees of one tree, and a tree of Merkle trees in hash-based signatures. The article's findings for each are the following.

- **Hypergraph theory.** A hypertree is a hypergraph with a host tree; equivalently, a Helly hypergraph with a chordal line graph, and the dual of an α-acyclic hypergraph, the class recognised by the Graham reduction and by join trees.
- **The Fano plane** is a 3-uniform, 3-regular, linear $$S(2,3,7)$$. It contains a triangle, so it is not Helly and not a hypertree, although its line graph is chordal, and the Graham reduction cannot start on it.
- **Hash-based signatures.** XMSS places $$2^h$$ WOTS+ keys under one root. XMSS^MT and SLH-DSA stack $$d$$ layers of XMSS trees, in which each tree's root is signed by a WOTS+ key of the tree above, so key generation computes only the top tree while the budget stays $$2^h$$; SLH-DSA puts FORS keys under the bottom layer.
- **The two meanings.** RFC 8391 calls its tree of layers of XMSS trees "a so-called hypertree", and FIPS 205 defines a hypertree as "a tree of XMSS trees", both without reference to hypergraphs. In this article's own construction, read as a hypergraph with one hyperedge per tree, the structure is a hypertree whose line graph is that tree of trees; with one hyperedge per signature, it is a hypertree whose hyperedges all meet at the top root. Both results hold only because the underlying graph is a tree, and they carry no security meaning.

The diagram summarises the two meanings of the word: solid arrows lead from each meaning to what the article established about it, and the dashed arrow marks where this article applies the hypergraph definition to the signature structure.

```mermaid
flowchart TB
    W["The word hypertree"]
    W --> HG["Hypergraph theory: a hypergraph with a host tree"]
    HG --> HG1["Equivalently, Helly with a chordal line graph"]
    HG --> HG2["Equivalently, the dual of an α-acyclic hypergraph (Graham reduction, join tree)"]
    HG1 --> F["Fano plane: chordal line graph but a triangle, so not Helly and not a hypertree"]
    W --> CR["Hash-based signatures: a tree of XMSS trees (RFC 8391, FIPS 205)"]
    CR --> CR1["d layers, each root signed by a WOTS+ key of the tree above"]
    CR1 --> CR2["Key generation computes only the top tree, the budget stays 2^h"]
    CR --> BR["This article's construction: the structure read as a hypergraph"]
    HG -.->|"definition applied"| BR
    BR --> A["One hyperedge per XMSS tree: line graph is the tree of trees"]
    BR --> B["One hyperedge per signature: all hyperedges meet at the top root"]
    A --> L["Both hold only because the underlying graph is a tree; no security meaning"]
    B --> L
```

![Mindmap of hypergraphs and hypertrees covering definitions, acyclicity, the Helly property, the Fano plane, the XMSS, XMSS^MT and SLH-DSA hypertree, and the two meanings of the word]({{site.url_complet}}/assets/article/programmation/hypergraph/2025-11-25-hypergraph-hypertree-mindmap.png)

## Annex

### Key Terms

The table defines the terms of both meanings of hypertree, from the hypergraph vocabulary to the hash-based signature structure.

| Term | Definition |
|------|------------|
| **Hypergraph** | A pair $$H = (V, E)$$ where $$V$$ is a finite set of vertices and each element of $$E$$ is a subset of $$V$$, so an edge may join any number of vertices. |
| **Hyperedge** | An element of $$E$$, that is a subset of the vertices; an ordinary graph is the case where every hyperedge has size 2. |
| **Star and degree** | The star $$H(x)$$ of a vertex $$x$$ is the family of hyperedges containing it; its size is the degree $$d(x)$$. |
| **k-uniform hypergraph** | A hypergraph in which every hyperedge has exactly $$k$$ vertices, such as the Fano plane for $$k = 3$$. |
| **Regular hypergraph** | A hypergraph in which every vertex belongs to the same number of hyperedges, three in the case of the Fano plane. |
| **Linear hypergraph** | A simple hypergraph in which any two hyperedges intersect in at most one vertex. |
| **Dual hypergraph** | The hypergraph $$H^\star$$ whose vertices are the hyperedges of $$H$$ and whose hyperedges are the stars of the vertices of $$H$$; the dual of the dual is $$H$$. |
| **Line graph** | The graph whose vertices are the hyperedges, two being adjacent when they intersect. |
| **Graham reduction** | The repeated deletion of vertices of degree at most 1 and of hyperedges contained in another hyperedge, used to test α-acyclicity. |
| **α-acyclic hypergraph** | A hypergraph that the Graham reduction empties, equivalently one that has a join tree; otherwise it is α-cyclic. |
| **β-acyclic hypergraph** | A hypergraph with no β-cycle, equivalently one whose subhypergraphs are all α-acyclic. |
| **γ-acyclic hypergraph** | A hypergraph with no γ-cycle, a cycle in which only the closing vertex may belong to further hyperedges of the cycle; γ-acyclic implies β-acyclic. |
| **Join tree** | A tree on the hyperedges in which, for every vertex, the hyperedges containing it form a connected subtree. |
| **Hypertree (hypergraph theory)** | A hypergraph that has a host tree, also called an arboreal or subtree hypergraph; the dual of an α-acyclic hypergraph. |
| **Host tree** | A tree $$T$$ on the vertices such that every hyperedge induces a connected subtree of $$T$$. |
| **Helly triangle** | Three hyperedges that intersect pairwise with no common vertex; a hypergraph containing one is not Helly. |
| **Chordal graph** | A graph in which every cycle of length four or more has a chord. |
| **Helly property** | The property that every family of pairwise intersecting hyperedges has a non-empty common intersection; hypertrees satisfy it. |
| **Hypertree decomposition** | A third use of the word: a rooted tree labelled with sets of vertices and hyperedges, whose width measures how far a hypergraph is from acyclic; not treated in this article. |
| **Fano plane** | The projective plane of order 2, with 7 points and 7 lines of 3 points, each pair of points lying on exactly one line. |
| **Steiner system S(2,3,7)** | A 3-uniform hypergraph on 7 vertices in which every pair of vertices lies in exactly one hyperedge, which is what the Fano plane is. |
| **Authentication path** | The sibling nodes, one per level, that let a verifier recompute a Merkle root from a leaf. |
| **WOTS+** | The Winternitz one-time signature scheme used by XMSS and SLH-DSA; each key may sign a single message. |
| **XMSS** | The eXtended Merkle Signature Scheme: one Merkle tree of height $$h$$ whose $$2^h$$ leaves are WOTS+ public keys and whose root, with a public seed, forms the public key; stateful. |
| **XMSS^MT** | The multi-tree variant of XMSS in RFC 8391: $$d$$ layers of XMSS trees of height $$h/d$$, each tree's root signed by a WOTS+ key of the layer above; stateful. |
| **Hypertree (hash-based signatures)** | The name RFC 8391 and FIPS 205 give to a tree of XMSS trees arranged in $$d$$ layers, whose top root, with a public seed, forms the public key. |
| **FORS** | Forest of Random Subsets, the few-time signature scheme of SLH-DSA whose public keys the bottom layer of the hypertree signs. |
| **Stateful** | Said of a scheme that updates a record of spent one-time keys at every signature, such as XMSS and XMSS^MT; SLH-DSA is stateless. |

## Frequently Asked Questions

**Q: What is the relation between a hypertree and an α-acyclic hypergraph?**

They are duals. A hypergraph is α-acyclic if and only if its dual is a hypertree, and since the dual of the dual is the original hypergraph, a hypergraph is a hypertree if and only if its dual is α-acyclic. A host tree of the hypertree is then a join tree of its dual.

**Q: The line graph of the Fano plane is chordal. Why is the Fano plane still not a hypertree?**

A hypertree must be Helly and have a chordal line graph; both conditions are needed. Any two lines of the Fano plane meet, so the line graph is the complete graph on 7 vertices, which is chordal. But the lines $$\{1,2,3\}$$, $$\{1,4,5\}$$ and $$\{2,4,6\}$$ intersect pairwise and have no common point, so the Fano plane is not Helly, and therefore not a hypertree.

**Q: What do RFC 8391 and FIPS 205 mean by a hypertree?**

A tree whose nodes are XMSS trees: $$d$$ layers, a single tree on top whose root, with a public seed, forms the public key, and below it trees whose roots are each signed by a WOTS+ key of the layer above. RFC 8391 calls XMSS^MT's structure "a so-called hypertree", and FIPS 205 defines "a hypertree is a tree of XMSS trees". Neither document refers to hypergraphs.

**Q: In the article's first construction, why is the line graph of the hypergraph exactly the "tree of XMSS trees"?**

Each hyperedge holds the nodes of one XMSS tree plus the leaf above that signs its root. Two facts fix which hyperedges intersect:

- the node sets of different trees are disjoint, so two hyperedges can only share a signing leaf, which happens exactly when one tree signs the other's root;
- two trees never share a signing leaf, because the index arithmetic maps leaves to child trees one to one.

The intersecting pairs are thus the parent-child pairs, the edges of the tree of trees. That line graph is a tree, so it is chordal. A tree also has no triangle, so no three hyperedges meet pairwise, and the hypergraph is Helly.

**Q: Why is the 4-cycle {1,2}, {2,3}, {3,4}, {1,4} Helly but not a hypertree?**

No three of its hyperedges intersect pairwise, so its intersecting families have at most two members, and two intersecting hyperedges share a vertex: it is Helly. Its line graph is a 4-cycle without a chord, so the Helly and chordal characterisation fails on the chordal condition. Directly, a host tree would need all four hyperedges as edges, and a tree on 4 vertices has only 3.

**Q: What separates α-acyclicity from β-acyclicity?**

β-acyclicity asks that no β-cycle exist, which by Bretto's Theorem 4.13 holds when every subhypergraph is α-acyclic; α-acyclicity only asks that the Graham reduction remove every hyperedge of the whole hypergraph. The hypergraph $$\{1,2,3\}, \{1,2,4\}, \{2,3,5\}, \{1,3,6\}$$ is α-acyclic, but its last three hyperedges form a β-cycle and reduce to the α-cyclic triangle.

**Q: Why do XMSS^MT and SLH-DSA use layers of XMSS trees instead of one tall tree?**

The public key of a single tree contains its root, and computing the root means computing all $$2^h$$ leaves first. With $$d$$ layers of trees of height $$h/d$$, key generation computes only the top tree, while the signature budget stays $$2^h$$; each layer adds one WOTS+ signature to every signature. The [construction article]({{site.url_complet}}/2026/12/04/xmss-hypertree-construction-xmss-mt-slh-dsa/) gives the parameter sets and the resulting sizes.

## Gaps

The following points are not settled by the sources read for this article.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The two hypergraph readings of the signature hypertree are this article's construction; no published source making them was found. | A reader may take them for established terminology. | A literature search for hypergraph treatments of XMSS^MT or SPHINCS+ hypertrees. |
| The origin of the cryptographic term was not traced; RFC 8391 attributes XMSS^MT to [HRB13], which was not read. | The article does not say why the authors chose the word. | Hülsing, Rausch and Buchmann, "Optimal Parameters for XMSS^MT" (2013), cited as [HRB13] in [RFC 8391](https://datatracker.ietf.org/doc/html/rfc8391). |
| The triple test for the Helly property is attributed to Gilmore by Bretto and cited from Berge by Dourado, Protti and Szwarcfiter. | The attribution in the article follows both sources without settling priority. | Berge, *Graphes et Hypergraphes* (1970), cited as [12] in [DS17](https://www.combinatorics.org/ojs/index.php/eljc/article/view/DS17). |
| The hypergraph neural network tutorial was read from its landing page only. | The use-case paragraph summarises the outline, not the slides. | The slides and the survey linked from the [tutorial page](https://sites.google.com/view/hnn-tutorial). |

## References

### Hypergraph theory

- [Alain Bretto - Hypergraph Theory: An Introduction (Springer, 2013)](https://www.math.ucdavis.edu/~saito/data/tensor/bretto_hypergraph-theory.pdf): definitions pp. 1-7, Helly property pp. 30-32, subtree hypergraphs pp. 33-35, acyclicity pp. 71-75
- [Dourado, Protti, Szwarcfiter - Complexity Aspects of the Helly Property: Graphs and Hypergraphs (Electronic Journal of Combinatorics, DS17, 2009)](https://www.combinatorics.org/ojs/index.php/eljc/article/view/DS17): Helly hypergraphs and hypertrees pp. 5-6
- [Di Fonzo (2025) - Hypertrees and their host trees: a survey (arXiv:2504.15570)](https://arxiv.org/pdf/2504.15570)
- [Gottlob, Greco, Scarcello - Treewidth and Hypertree Width](https://www.mat.unical.it/~ggreco/files/GottlobGrecoScarcello.pdf), preliminary version of a chapter in *Tractability: Practical Approaches to Hard Problems* (Cambridge University Press, 2014)
- [Wikipedia - Hypergraph](https://en.wikipedia.org/wiki/Hypergraph)
- [Wikipedia - Hypertree](https://en.wikipedia.org/wiki/Hypertree)

### Hash-based signatures

- [RFC 8391 - XMSS: eXtended Merkle Signature Scheme (May 2018)](https://datatracker.ietf.org/doc/html/rfc8391): XMSS §4.1, XMSS^MT §4.2, parameter sets §5
- [NIST FIPS 205 - Stateless Hash-Based Digital Signature Standard (August 2024)](https://csrc.nist.gov/pubs/fips/205/final): overview §3, XMSS §6, hypertree §7, FORS §8, parameter sets §11

### Applications

- [Texas A&M Engineering - Hypergraphs Are Worth the Hype (June 2025)](https://engineering.tamu.edu/news/2025/06/hypergraphs-are-worth-the-hype.html)
- [Hypergraph Neural Networks: An In-Depth and Step-By-Step Guide](https://sites.google.com/view/hnn-tutorial)
- [YouTube - Hypergraph Neural Networks: An In-depth and Step-By-Step Guide (Teaser)](https://www.youtube.com/watch?v=yQRzCkHZFu4)

### Verification code

- [Verification code for this article](https://github.com/rya-sge/access-denied/tree/master/verification/hypergraph-hypertree): the Python scripts that check the Fano plane claims, the small examples of the hypergraph sections and both hypergraph readings of the signature hypertree, with their output

### Related articles

- [Graph-Theoretic Models — Depth-First and Breadth-First Search (MIT 6.0002, Lecture 3)]({{site.url_complet}}/2026/10/26/graph-theoretic-models-dfs-bfs/)
- [Merkle Tree Variants - What Each Design Changes and Why]({{site.url_complet}}/2026/12/03/merkle-tree-variants-glossary/)
- [Winternitz One-Time Signature(OTS)]({{site.url_complet}}/2024/05/30/winternitz-signature-scheme/)
- [SLH-DSA — The Stateless Hash-Based Signature Standard (FIPS 205)]({{site.url_complet}}/2026/06/29/slh-dsa-fips-205-hash-based-signatures/)
- [How the Quantum Resistant Ledger Signs - Its Wallet Code and Trail of Bits Audit]({{site.url_complet}}/2026/12/04/qrl-quantum-resistant-ledger-code-audit/)
- [How XMSS Builds a Hypertree - From One Merkle Tree to XMSS^MT and the SLH-DSA Hypertree]({{site.url_complet}}/2026/12/04/xmss-hypertree-construction-xmss-mt-slh-dsa/)

### Tooling

- [Claude Code](https://claude.com/product/claude-code)
