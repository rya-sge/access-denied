---
layout: post
title: "Binary Search Trees - Traversal, Deletion and std::set"
date:   2026-12-29
lang: en
locale: en-GB
categories: programmation
tags: data-structure tree binary-search-tree cpp
series: algorithms-data-structures
series_order: 4
description: "Tree traversals, binary search trees, Hibbard deletion, rank and rebalancing with tested C++ code, then what std::set and std::map guarantee since C++11."
image: /assets/article/programmation/algorithms/2026-12-29-binary-search-trees-traversal-deletion-std-set-mindmap.png
isMath: false
isMermaid: true
---

A sorted array is fast to search and slow to modify, and a linked list is the opposite. A binary search tree offers a compromise: searching, inserting and deleting all follow a single path from the root. They are fast as long as the tree stays balanced.

This article starts with trees in general and their traversals, continues with binary search trees, and ends with `std::set` and `std::map`, the containers of the C++ library that hide such a tree. Statements that are often taught are checked with test programs and marked as current, outdated or incorrect.

> **Source and currency note.** This article is based on the HEIG-VD lecture *Chapitre 5 - Arbres* of the ASD1 course (LRU and OCE, February 2020). The programs were run with GCC 15.2 and Clang 21.1, both with the GNU C++ library.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article builds on the previous ones of the series, on recursion and on linear structures. It also uses this vocabulary:

- **Root, parent, child, leaf.** The root is the only node without a parent, and a leaf has no child. The other nodes are internal.
- **Level and height.** In this article the root is at level 1, and the height is the number of levels. Many books start at 0, so formulas can differ by one.
- **Degenerate tree.** A tree in which each node has at most one child. It has the shape of a linked list.
- **Key.** The part of an element used to compare it with others. A tree can store a value next to each key.

## What is current, outdated or incorrect

- **Current**: the statement holds today.
- **Outdated**: the statement was right, and a newer version of C++ changed it.
- **Incorrect**: the statement does not hold, whatever the version.

| Topic | Statement often taught | Status | Today |
|---|---|---|---|
| [Iteration](#iterating-without-recursion) | Linear for the whole tree | Current | Unchanged |
| [Reconstruction](#from-traversals-back-to-a-tree) | Two traversals identify a binary tree | Current | One of them is in-order, and keys are distinct |
| [Deletion](#deletion) | Replace the node by its successor | Current | Unbalances the tree after many updates |
| [Rank](#rank-and-selection) | At most `size - 1` for a key above the maximum | Incorrect | Equal to `size` |
| [Hint](#insertion-with-a-hint) | `end()` as a hint is useless | Incorrect | Constant time for increasing keys |
| [Sorted input](#insertion-with-a-hint) | Linear construction is not guaranteed | Incorrect | Guaranteed for the constructor |
| [Set algorithms](#set-operations) | Inputs must not contain duplicates | Incorrect | They only have to be sorted |
| [`map` lookup](#stdset-and-stdmap) | Use `find` to avoid creating a key | Current | `contains` since C++20 |

## Trees and their traversals

### Representing a tree

A node stores its label and links to other nodes. When the number of children varies, two representations are common: an array of pointers to the children, or only two pointers, one to the first child and one to the next sibling. The second has a constant size per node. A pointer to the parent is optional and makes it possible to move through the tree without recursion.

The examples below use this tree:

```mermaid
flowchart TD
    A --> B
    A --> C
    A --> D
    A --> E
    B --> F
    B --> G
    D --> H
    E --> I
    E --> J
    E --> K
    G --> L
    G --> M
```

### Depth-first and breadth-first

Three orders are defined for any tree:

- **Pre-order** visits a node before its children: `A B F G L M C D H E I J K`. It suits copying, because the parent exists before its children.
- **Post-order** visits a node after its children: `F L M G B C H D I J K E A`. It suits destruction, because the children are released before the links to them are lost.
- **Breadth-first** visits level by level: `A B C D E F G H I J K L M`. It needs a queue that stores the children of the visited nodes.

The first two are *depth-first* traversals and follow the same path. Only the moment of the visit changes. Their recursion uses stack space proportional to the height, and the queue of the third uses memory proportional to the widest level.

### Iterating without recursion

With a link to the parent, a program can move from one node to the next, which is what an iterator needs. In pre-order, the next node is the first child. For a leaf, it is the next sibling, or the next sibling of the nearest ancestor that has one. In this code, `child` is the first child and `sibling` the next sibling:

```cpp
Node* next_pre(Node* r) {
    if (r->child) return r->child;
    while (!r->sibling && r->parent) r = r->parent;   // climb while there is no sibling
    return r->sibling;                                // null at the end
}
```

After `M`, for example, the program climbs to `G`, then to `B`, and moves to its sibling `C`.

The test of the loop is easy to invert. If the program climbs while a sibling *exists*, the iteration stops after `A B F` instead of visiting the 13 nodes.

Some steps climb several levels, but each link is followed at most once. The whole iteration is therefore linear, and one step takes constant time on average. This is **current**.

### Trees as text

A pre-order traversal with indentation gives the familiar display of a directory. With parentheses, the example becomes `A(B(F,G(L,M)),C,D(H),E(I,J,K))`. The notation is compact and can be read back by a recursive function. Biologists use a similar one, the Newick format, for the relations between species.

## Binary trees

### Left and right

In a binary tree each node has at most two children, called left and right. The distinction matters: a single child on the left is not the same tree as a single child on the right.

A third depth-first order exists here. The *in-order* traversal visits the left subtree, then the node, then the right subtree.

### From traversals back to a tree

One traversal is not enough to rebuild a binary tree. Five different trees have the pre-order `A B C`. Two traversals are enough if one of them is in-order and all the labels are different. This is **current**.

The first label of the pre-order is the root. Its position in the in-order sequence separates the left subtree from the right one, and the same reasoning applies to each side. Take the pre-order `A B D E C F G` and the in-order `D B E A G F C`. The root is `A`, the left subtree contains `D B E` and the right one `G F C`. The test program continues in this way and rebuilds the tree, whose post-order is `D E B G F C A`.

### Expressions

An arithmetic expression is a binary tree whose leaves are values and whose internal nodes are operators. The three depth-first orders give the three usual notations. For `a * (b + c)`:

| Traversal | Notation | Result |
|---|---|---|
| Pre-order | Prefix | `* a + b c` |
| In-order | Infix | `(a * (b + c))` |
| Post-order | Postfix | `a b c + *` |

The parentheses of the infix form are added around each operation during the traversal. The other two forms do not need them. In these two, a single traversal is enough to rebuild the tree, because the label tells how many children the node has: two for an operator, none for a value.

## Binary search trees

### The rule and the search

In a binary search tree, all the keys of the left subtree are smaller than the key of the node, and all those of the right subtree are larger. The rule applies to whole subtrees, not only to the direct children.

```mermaid
flowchart TD
    n8["8"] --> n4["4"]
    n8 --> n11["11"]
    n4 --> n1["1"]
    n4 --> n6["6"]
    n11 --> n10["10"]
    n11 --> n12["12"]
    n1 -->|right| n2["2"]
    n6 --> n5["5"]
    n6 --> n7["7"]
    n2 -->|right| n3["3"]
```

- **Search.** Compare with the node and continue on one side. The search for 7 reads 8, 4, 6 and 7.
- **Insertion.** Search for the key, and create a node where the search ends.
- **Minimum and maximum.** Always go left, or always go right.
- **Sorted output.** The in-order traversal gives the keys in increasing order.

The cost of the first three is the length of a path, so at most the height of the tree.

### Deletion

Deleting a node is simple if it has at most one child: the child takes its place. With two children, the node is replaced by its *successor*, the smallest key of the right subtree. This node has no left child, so it can be detached easily. Thomas Hibbard described the replacement by the successor in 1962, and Donald Knuth added the shortcut for a node without a left child.

```mermaid
flowchart TD
    find["Find the node"] --> kids{"How many<br/>children?"}
    kids -->|"0 or 1"| link["Link the child, if any,<br/>to the parent"]
    kids -->|2| succ["Detach the smallest node<br/>of the right subtree"]
    succ --> put["Put it in the place<br/>of the deleted node"]
```

In the example, deleting 8 detaches 10, the smallest key of the right subtree. Node 10 becomes the root, with 4 and 11 as children:

```mermaid
flowchart TD
    n10["10<br/>new root"] --> n4["4"]
    n10 --> n11["11"]
    n4 --> n1["1, 2, 3"]
    n4 --> n6["6, 5, 7"]
    n11 -->|right| n12["12"]
```

The order of the operations matters. The successor has to be detached *before* it receives the links of the deleted node:

```cpp
Node* m = take_min(old->right);   // detach the successor first
m->right = old->right;            // then give it the two subtrees
m->left  = old->left;
r = m;                            // r: the link that pointed to old
```

If the successor is the right child of the deleted node and the links are copied first, it receives itself as its right child.

The method is **current** and correct, but it has a side effect. Each replacement takes a node from the right subtree and never from the left one, so the tree slowly becomes unbalanced. Culberson and Munro proved that if each deleted key is inserted again, the average search cost ends up growing like the square root of `n` instead of its logarithm. Their simulations suggest the same for new random keys, the case tested here.

The effect is visible in a test with 1,024 keys and about two million deletions, each followed by an insertion. The *mean level* is the average number of nodes read to find a key. Each line starts from its own random trees, so the first values differ slightly:

| Replacement | Mean level before | Mean level after |
|---|---|---|
| Always the successor | 12.3 | 15.3 |
| Successor or predecessor at random | 11.8 | 10.5 |

The test shows the direction of the effect. It is too small to verify the square-root law. Eppinger had observed the same improvement for symmetric deletion in 1983.

### Rank and selection

If each node stores the size of its subtree, two more operations become fast:

- **Rank** counts the keys smaller than a given key.
- **Selection** finds the key of a given rank, for example the median. It compares the rank with the size of the left subtree, and continues on the left or on the right. On the right, it first subtracts the nodes that it leaves behind.

Ranks start at 0, and `size` returns 0 for an empty tree.

```cpp
std::size_t rank(const Node* r, int k) {
    if (!r) return 0;
    if (k < r->key) return rank(r->left, k);
    if (r->key < k) return size(r->left) + 1 + rank(r->right, k);
    return size(r->left);
}
```

The function also accepts a key that is not in the tree. For a key above the maximum, the result is sometimes given as `size - 1`. This is **incorrect**: all the keys are smaller, so the rank is `size`. The test returns 146 for a tree of 146 keys. Insertion and deletion have to update the sizes along their path.

### Height and balance

The height decides everything. It is about `log2 n` for a full tree and `n` for a degenerate one, and the order of insertion makes the difference.

| Keys | Order of insertion | Mean level | Mean height |
|---|---|---|---|
| 1,000 | Random | 12.0 | 21.7 |
| 100,000 | Random | 21.2 | 41.6 |
| 1,000 | Increasing | 500.5 | 1,000 |

For random insertions the mean level grows like `1.39 log2 n`, minus a constant. Increasing keys are the worst case, and they are common in practice: dates, identifiers, files that are already sorted.

A tree can be rebalanced in linear time in two steps. The first turns it into a sorted list by an in-order traversal. The second rebuilds a tree from this list by taking the middle element as the root of each part. The chain of 1,000 nodes goes from height 1,000 to height 10.

This cannot be done at every insertion. AVL trees and red-black trees restore the balance after each update with *rotations*. A rotation exchanges a node and one of its children by changing a few links, and keeps the order of the keys. Every operation then stays logarithmic. These trees are outside the scope of this article.

A degenerate tree has another consequence: recursive functions reach a depth of `n`. In the test, each node owns its child through a `std::unique_ptr`, a pointer that destroys its object automatically. Destroying a chain of 2,000,000 nodes overflows the stack, although the source contains no recursive function: the destructor of each node calls the destructor of its child. Detaching the nodes one by one in a loop solves the problem.

## Sets and maps in C++

### `std::set` and `std::map`

A *set* stores distinct keys, and a *map* associates a value with each key. `std::set` and `std::map` keep the keys sorted and guarantee logarithmic operations in the worst case. Libraries generally use a red-black tree. `std::multiset` and `std::multimap` accept equal keys.

The operator `[]` of a map creates the key if it is absent. Reading `m["z"]` in the test increases the size from 1 to 2. Looking the key up first is **current** advice, and newer functions make it simpler:

| Need | Function | Since |
|---|---|---|
| Is the key present? | `contains(key)` | C++20 |
| Insert only if absent | `try_emplace(key, …)` | C++17 |
| Insert or replace | `insert_or_assign(key, value)` | C++17 |
| Move or rename an element without a copy | `extract`, then `insert` | C++17 |
| Search with another type, such as a `string_view` | Comparator `std::less<>` | C++14 |

These containers do not store subtree sizes, so they offer neither rank nor access by index.

### Insertion with a hint

`insert` and `emplace_hint` accept an iterator that suggests a position. The new element should come just before it. A wrong hint only makes the insertion slower, never incorrect.

The iterator `end()` is sometimes described as a useless hint, which is **incorrect**. The standard promises amortised constant time when the element is inserted right before the hint, and `end()` is the right hint for a key larger than all the others. With 100,000 increasing keys:

| Insertion | Comparisons per key |
|---|---|
| Without a hint | 29.7 |
| With the hint `end()` | 2.0 |

The call is `s.insert(s.end(), key)`. Without a hint, the count is above `log2 n`, about 17, because increasing keys always follow the right side of the tree, which is its longest one.

In the same way, the construction from a sorted range is guaranteed to be linear. It is not an optional optimisation. The test counts 2.0 comparisons per element.

### Set operations

Union, intersection and difference can be computed in linear time by moving through two sorted sequences at once and always advancing on the side of the smaller element. It is the merge step of merge sort. The functions `std::set_union`, `std::set_intersection`, `std::set_difference` and `std::set_symmetric_difference` work in this way on any sorted range, such as a vector or a set. `std::includes` tests whether one range contains another.

The inputs have to be sorted. The additional condition that they contain no duplicates is **incorrect**, because the standard defines the result for repeated elements. For `1 1 1 2` and `1 1 3`:

| Operation | Rule for repeated elements | Result |
|---|---|---|
| Union | The larger of the two counts | `1 1 1 2 3` |
| Intersection | The smaller of the two counts | `1 1` |
| Difference | The first count minus the second, or zero if negative | `1 2` |

With the prime factors of two numbers as inputs, the union gives their least common multiple and the intersection their greatest common divisor.

The destination needs enough room. An insert iterator avoids computing it in advance:

```cpp
std::vector<int> common;
std::set_intersection(a.begin(), a.end(), b.begin(), b.end(), std::back_inserter(common));
```

### The alternatives

A node of `std::set<int>` occupies 40 bytes in the GNU library for a value of 4 bytes, and each node is allocated separately. Two other families can be better:

- **`std::unordered_set` and `std::unordered_map`** use a hash table. Operations take constant time on average and linear time in the worst case, and the keys are not sorted.
- **`std::flat_set` and `std::flat_map`** (C++23) keep the keys in a sorted vector. They are compact and fast to read, but insertion is linear. The test program for `std::flat_set` compiles with GCC 15 and Clang 21.

## Conclusion

The principle of search trees has not changed since the 1960s. The points to correct concern the exact guarantees.

- **Traversals.** Pre-order for copying, post-order for destruction, in-order for sorted output, and a queue for breadth-first.
- **Binary search trees.** Every operation costs the length of a path. Increasing keys give the worst shape, and repeated deletion by the successor slowly unbalances the tree.
- **C++ guarantees.** A correct hint gives constant time, a sorted range builds a set in linear time, and the set algorithms accept duplicates.
- **Practice.** Use a balanced container from the library, and write a tree by hand only when a special operation such as the rank is needed.

The diagram helps to choose a container for a collection of keys.

```mermaid
flowchart TD
    q1{"Keys needed<br/>in sorted order?"} -->|no| h["std::unordered_set<br/>std::unordered_map"]
    q1 -->|yes| q2{"Many insertions<br/>and deletions?"}
    q2 -->|"no, mostly reads"| f["std::flat_set, std::flat_map<br/>or a sorted vector"]
    q2 -->|yes| q3{"Rank or access<br/>by position?"}
    q3 -->|no| s["std::set<br/>std::map"]
    q3 -->|yes| o["Balanced tree<br/>with subtree sizes"]
```

![Mindmap of binary search trees covering traversals, binary trees, search tree operations, balance, std::set and std::map and set algorithms]({{site.url_complet}}/assets/article/programmation/algorithms/2026-12-29-binary-search-trees-traversal-deletion-std-set-mindmap.png)

## Annex

### Key Terms

The table defines the terms about trees that the article uses without repeating their meaning.

| Term | Definition |
|------|------------|
| **Subtree** | A node together with all its descendants. |
| **Sibling** | A node that has the same parent as another one. |
| **Pre-order** | A traversal that visits a node before its children. |
| **Post-order** | A traversal that visits a node after its children. |
| **In-order** | A traversal of a binary tree that visits the left subtree, the node, then the right subtree. |
| **Successor** | The node with the next key in increasing order. |
| **Order-statistic tree** | A search tree that stores subtree sizes to answer rank and selection queries. |
| **Balanced tree** | A tree whose height remains proportional to the logarithm of its size. |
| **Red-black tree** | A balanced search tree that keeps its height under control with one colour per node. |
| **Associative container** | A C++ container whose elements are found by key, such as `std::map`. |

## Frequently Asked Questions

**Q: Which traversal deletes a tree safely, and why?**

Post-order. The children are deleted first, while the links stored in their parent are still available. With pre-order, the parent disappears before the program has read these links.

**Q: Is it enough to check that each node is larger than its left child and smaller than its right child?**

No. The rule concerns whole subtrees. With 8 at the root, 4 on its left and 9 as the right child of 4, each local comparison is right, but 9 is on the wrong side of 8. A correct check passes the allowed interval down to each subtree, or verifies that the in-order traversal is increasing.

**Q: Why are sorted data a problem for a simple search tree, but not for `std::set`?**

In a simple tree each new key goes to the right of the previous one, so the tree becomes a list and searching takes linear time. `std::set` rebalances its tree after each insertion. With the hint `end()`, increasing keys even need only about two comparisons each.

**Q: Why does an iterator need a link to the parent?**

After the last node of a subtree, the next one is an ancestor. A recursive traversal finds it on the call stack. An iterator that has only a pointer to its node needs the link, or its own stack.

**Q: How can the median of a changing collection be obtained?**

- A balanced tree with subtree sizes answers by selection of rank `n/2` in logarithmic time.
- Two heaps, one for each half of the values, give the median in constant time and accept insertions in logarithmic time.

`std::set` alone has to advance `n/2` steps from the beginning.

**Q: When is a sorted vector better than a tree?**

When the collection is built once and then mostly read. The elements are contiguous, there is no pointer to store, and binary search is fast. `std::flat_set` offers this structure with the interface of a set.

## Gaps

These points were not verified, or rest on general knowledge.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| Only the abstract and introduction of the paper by Culberson and Munro were read. | The square-root result applies to a precise model of random updates. | [Analysis of the Standard Deletion Algorithms](https://ime.usp.br/~yoshi/2012i/mac323/exx/ST_ABB_Evolution/culberson_Algo.pdf), sections 2 and later. |
| Hibbard's paper of 1962 was not opened. | The attribution comes from later papers and the lecture. | [DOI 10.1145/321105.321108](https://doi.org/10.1145/321105.321108). |
| `std::flat_set` was compiled but not measured. | The statement on its speed is general knowledge. | A benchmark with the real keys and sizes. |
| The node size was read for the GNU library only. | Other libraries can use another layout. | The LLVM and Microsoft implementations. |

## References

### Source lecture

- *ASD1, Chapitre 5 - Arbres*, LRU and OCE, HEIG-VD, February 2020 (source lecture)

### Papers

- [Analysis of the Standard Deletion Algorithms in Exact Fit Domain Binary Search Trees](https://ime.usp.br/~yoshi/2012i/mac323/exx/ST_ABB_Evolution/culberson_Algo.pdf), J. Culberson and J. I. Munro, Algorithmica 5 — 1990, accessed 2026-12-29
- [An Empirical Study of Insertion and Deletion in Binary Search Trees](https://www.cse.unr.edu/~bebis/CS477/Papers/EppingerCACM83.pdf), J. L. Eppinger, Communications of the ACM — September 1983, accessed 2026-12-29
- *Some Combinatorial Properties of Certain Trees with Applications to Searching and Sorting*, T. N. Hibbard, Journal of the ACM 9(1), 1962 (not read, see Gaps)

### Standards

- [C++ working draft, "Associative containers, requirements"](https://eel.is/c++draft/associative.reqmts) — undated, accessed 2026-12-29
- [C++ working draft, "map modifiers"](https://eel.is/c++draft/map.modifiers) — undated, accessed 2026-12-29
- [C++ working draft, "Set operations on sorted structures"](https://eel.is/c++draft/alg.set.operations) — undated, accessed 2026-12-29
- [C++ working draft, "flat_map"](https://eel.is/c++draft/flat.map) — undated, accessed 2026-12-29

### Test programs

- [Programs and expected results for this article](https://github.com/rya-sge/access-denied/tree/main/verification/binary-search-trees-traversal-deletion-std-set), run with GCC 15.2 and Clang 21.1 on 2026-12-29

### Related articles

- [Graph-Theoretic Models — Depth-First and Breadth-First Search (MIT 6.0002, Lecture 3)]({{site.url_complet}}/2026/10/26/graph-theoretic-models-dfs-bfs/)
- [C++ Classes, Templates and Exceptions - What Changed Since C++14]({{site.url_complet}}/2026/12/29/cpp-classes-templates-exceptions-since-cpp14/)
