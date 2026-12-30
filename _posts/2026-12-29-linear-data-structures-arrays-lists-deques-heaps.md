---
layout: post
title: "Linear Data Structures - Arrays, Lists, Deques and Heaps in C++"
date:   2026-12-29
lang: en
locale: en-GB
categories: programmation
tags: data-structure array list heap cpp
series: algorithms-data-structures
series_order: 3
description: "Dynamic arrays, circular buffers, linked lists, deques and heaps with tested C++ code: growth, iterator invalidation, splice, and how to choose a container."
image: /assets/article/programmation/algorithms/2026-12-29-linear-data-structures-arrays-lists-deques-heaps-mindmap.png
isMath: false
isMermaid: true
---

A linear data structure stores its elements in a sequence. All of them can hold the same values, but they place them differently in memory, and this decides which operations are fast. Choosing one means knowing which operations the program performs most often.

This article reviews arrays, linked lists, deques and heaps, then the containers of the C++ library that implement them. Statements that are often taught are checked with test programs and marked as current, outdated or incorrect.

> **Source and currency note.** This article is based on the HEIG-VD lecture *Chapitre 4 - Structures linéaires* of the ASD1 course (LRU and OCE, January 2020). The programs were run with GCC 15.2 and Clang 21.1, both with the GNU C++ library.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article uses the complexity notation presented in the first article of the series, and basic C++: classes, templates and pointers. It also relies on these concepts:

- **Contiguous memory.** The elements of an array follow each other in memory, so the address of any element is computed from its index.
- **Cache.** The processor loads memory in blocks of neighbouring bytes. Reading elements that are next to each other is much faster than following pointers.
- **Iterator.** An object that designates a position in a container and can move to the next one. The library algorithms only see iterators.
- **Amortised cost.** The average cost of an operation over a long sequence, even if some of the operations are expensive.

## What is current, outdated or incorrect

- **Current**: the statement holds today.
- **Outdated**: the statement was right, and newer versions offer something else.
- **Incorrect**: the statement does not hold, whatever the version.

| Topic | Statement often taught | Status | Today |
|---|---|---|---|
| [Growth](#growing-the-capacity) | Doubling makes `push_back` constant on average | Current | The factor is not specified |
| [Shrinking](#reducing-the-capacity) | `shrink_to_fit` reduces the capacity | Incorrect as a guarantee | A non-binding request |
| [Pointer arithmetic](#fixed-arrays) | `data + i * sizeof(T)` on a `void*` | Incorrect in C++ | A GCC extension |
| [Iterators](#insertion-and-iterators) | Valid after `insert` if the capacity is unchanged | Incorrect | Invalid from the insertion point |
| [Removing values](#removing-values) | One function to write per container | Outdated | `std::erase` since C++20 |
| [Lists](#lists-and-memory) | Preferable when elements are inserted often | Incorrect as a rule | Measure, since traversal is slow |
| [Heap](#building-a-heap) | Repeated insertion costs `Θ(n log n)` | Current in the worst case | Linear on random data |
| [Expressions](#two-applications-of-a-stack) | Pop the first operand, then the second | Incorrect | The second operand comes out first |

## Arrays

### Fixed arrays

An array is described by the address of its first element, the number of elements and the size of one element. Reading an element by index takes constant time. C++ offers `std::array<T, N>` when the size is known at compile time. It has no memory overhead, and `at(i)` checks the index.

A generic array is sometimes written with a `void*` and the computation `data + i * sizeof(T)`. Arithmetic on `void*` is **incorrect** in C++. GCC accepts it as an extension and rejects it with `-pedantic-errors`, and Clang rejects it in every case. The pointer has to be a `T*`, and the compiler then multiplies by the size itself.

### Capacity and size

Separating the *capacity*, the number of available slots, from the *size*, the number of slots in use, allows an array to change its content. The cost of an operation depends on its position:

- **At the end**, insertion and deletion take constant time.
- **Elsewhere**, all the following elements have to move by one slot, which takes linear time.

### Circular buffer

A circular buffer removes the cost at the beginning. It keeps the position of the first element, and the sequence continues at slot 0 when it reaches the end of the memory. The slot of element `i` is `(first + i) % capacity`.

```mermaid
flowchart LR
    s0["slot 0<br/>L (3)"] --- s1["slot 1<br/>O (4)"] --- s2["slot 2<br/>free"] --- s3["slot 3<br/>free"] --- s4["slot 4<br/>H (0)"] --- s5["slot 5<br/>E (1)"] --- s6["slot 6<br/>L (2)"]
```

The number in parentheses is the logical index. Here the first element is in slot 4 and the size is 5. Inserting at the front writes at logical index `capacity - 1`, which is slot 3, and this slot becomes the new beginning:

```cpp
void push_front(T v) {
    if (size_ == cap_) throw std::length_error("full");
    const auto p = (first_ + cap_ - 1) % cap_;
    data_[p] = std::move(v);
    first_ = p;
    ++size_;
}
```

Adding `cap_ - 1` instead of subtracting 1 avoids a negative number, which an unsigned index cannot represent. The test program runs 200,000 random operations on this buffer and on a `std::deque`, with identical results. The C++ library has no container with this name.

### Growing the capacity

When the array is full, a larger block is allocated and the elements are moved. If the capacity is multiplied by a constant factor, the cost of all the moves stays proportional to the number of insertions. This is **current**.

A write is the storage of a new element or the move of an old one to a new block.

| Policy | Elements | Writes per element |
|---|---|---|
| Factor 2 | 1,000,000 | 2.05 |
| Factor 1.5 | 1,000,000 | 3.10 |
| 100 more slots each time | 100,000 | 500.5 |

With a factor of 2 the average lies between 2 and 3 writes, depending on the final size. Adding a constant number of slots gives a quadratic total.

The standard requires the amortised constant time and leaves the factor to the library. The GNU library doubles the capacity, and Microsoft's uses 1.5. When the final size is known, `reserve` avoids the intermediate moves.

### Reducing the capacity

`std::vector` never reduces its capacity by itself. After `clear()`, the test shows a size of 0 and a capacity of 1,024. The function `shrink_to_fit()` is presented as the way to reduce it. As a guarantee this is **incorrect**, because the standard calls it a non-binding request. In the test, the GNU library did release the memory.

A class that reduces its capacity automatically must not use the mirror image of the growth rule. If the capacity is halved as soon as the array is half full, the new block is full at once. The next insertion then has to double it again.

With 1,024 elements, alternating one removal and one insertion moves about 1,024 elements for the reduction and as many for the growth. The test counts 2,049 writes per pair. If the capacity is halved only when a quarter is used, the new block is half full, and the next change of capacity is far away. The same test then counts 1 write per pair.

### Insertion and iterators

An iterator on a vector becomes invalid when the elements are moved to another block. It is often added that the iterator remains valid if the capacity does not change. This is **incorrect** for the positions that matter: after an insertion without reallocation, only the iterators *before* the insertion point remain valid. The following elements have moved by one slot, so an old iterator would designate another element. The debug mode of the GNU library stops a program that uses such an iterator, even when the capacity had been reserved.

The function returns a valid iterator on the new element, and this is the one to use:

```cpp
for (auto i = v.begin(); i != v.end(); ++i)
    if (*i % 2 == 0) { i = v.insert(i, 42); ++i; }   // 42 before each even value
```

Each insertion still moves the end of the vector, so the loop is quadratic. Building a second vector is better for a large one.

## Linked lists

### Singly and doubly linked

In a linked list, each node holds a value and the address of the next node. A doubly linked list adds the address of the previous one. Reaching the element of index `i` takes `i` steps, but inserting or removing a node at a known position takes constant time.

The empty list and the first element are special cases that complicate the code. A *sentinel*, a node without a value, removes them:

- In a singly linked list it stands before the first element, so every element has a predecessor. The library exposes it as `before_begin()`.
- In a doubly linked list one sentinel is enough. It is both before the first element and after the last one, and an empty list is a sentinel that points to itself.

```mermaid
flowchart LR
    s(["sentinel"]) <--> a["25"] <--> b["99"] <--> c["37"] <--> s
```

With this structure, insertion before a node `m` needs no test at all:

```cpp
void insert(Node* m, int v) {
    Node* n = new Node{m, m->prev, v};   // next, previous, value
    m->prev->next = n;
    m->prev = n;
}
```

### Splice and sorting

*Splicing* moves a group of nodes to another position, or to another list. Only three links change: one where the group leaves, and one at each end of the group in its new place. Each link is two pointers, so six pointers are written. No value is copied. Within one list, the cost does not depend on the number of nodes. When `std::list` takes a range of nodes from another list, it has to count them to update both sizes, so the cost is linear. Taking a whole list or a single node stays constant. With `std::list`, an iterator stays attached to its element: after a splice to the front, the test finds the same value at position 0.

`std::sort` needs access by index and does not accept lists. The member function `sort()` replaces it. It is a stable merge sort in which the merge is done by splicing, so it needs no auxiliary array. On 1,000 random elements, the test program makes 8,659 comparisons with a merge sort and 251,439 with an insertion sort.

`std::list::size()` takes constant time since C++11. `std::forward_list` has no such function, because storing the size would add a cost that the container is designed to avoid.

### Removing values

Removing all the elements equal to a value used to require different code for each container: advance or erase for a list, a pointer to the previous node for a singly linked list, two iterators for a vector. Knowing these three forms is useful, but writing them is **outdated**.

Since C++20, two functions replace them, and both return the number of elements removed. The first covers the sequence containers and strings, and the second also covers the sets and maps:

```cpp
std::erase(v, 1);                                    // C++20
std::erase_if(v, [](int x) { return x < 0; });       // C++20
```

On a vector it moves each remaining element at most once, so it is linear.

### Lists and memory

Lists are often recommended as soon as a program inserts in the middle. As a general rule this is **incorrect**, because the position has to be found first, and following pointers is slow. The test sums 2,000,000 integers:

| Container | Time per element |
|---|---|
| `std::vector` | 0.4 ns |
| `std::deque` | 0.7 ns |
| `std::list`, nodes allocated in order | 3.3 ns |
| `std::list`, after `sort()` | 123 ns |

Sorting changes the links and leaves the nodes where they are, so neighbours in the list are then far apart in memory. This is an unfavourable case, and a list that is modified for a long time moves towards it. The exact values depend on the machine.

Memory use follows the same direction. On a 64-bit system each node of a `std::list` adds two pointers, 16 bytes, to the value, without counting the cost of the allocation. A list remains suitable when elements cannot be moved, when iterators have to stay valid, or when large groups are spliced.

## Deque and heap

### Deque

A *double-ended queue* inserts and removes at both ends in constant time. `std::deque` is usually an array of pointers to blocks of fixed size:

```mermaid
flowchart TD
    map["Array of pointers to blocks"] --> b1["Block 1<br/>free, free, H, E"]
    map --> b2["Block 2<br/>L, L, O, W"]
    map --> b3["Block 3<br/>O, R, free, free"]
```

Access by index needs two steps, first the block, then the position inside it. When the array of pointers is full, only the pointers move, never the elements. The size of a block depends on the library. For small elements, it is 512 bytes in the GNU library and 4,096 bytes in the LLVM library.

### Heap

A *binary heap* is an array read as a complete binary tree: every level is full, except the last one, which is filled from the left. There are no holes, so an array is enough. The children of index `i` are at `2i + 1` and `2i + 2`, and its parent is at `(i - 1) / 2`, rounded down. Index 0 has no parent. In a max-heap, each element is at least as large as its children, so the largest one is at index 0.

```mermaid
flowchart TD
    a["16<br/>index 0"] --> b["10<br/>index 1"]
    a --> c["14<br/>index 2"]
    b --> d["8<br/>index 3"]
    b --> e["2<br/>index 4"]
    c --> f["12<br/>index 5"]
    c --> g["6<br/>index 6"]
```

- **Insertion** adds the element at the end, then exchanges it with its parent as long as it is larger.
- **Removal of the maximum** exchanges the first and last elements, removes the last one, then moves the new first element down, always towards its larger child.

Both take `O(log n)` operations.

### Building a heap

There are two ways to turn an array into a heap. Inserting the elements one by one costs `Θ(n log n)` in the worst case, when they arrive in increasing order. Moving the elements down from the last parent to the first is linear in every case: half of the elements are leaves and do not move, a quarter move down by one level at most, an eighth by two levels, and the sum stays below one exchange per element. The number of exchanges per element was measured for 1,048,576 elements:

| Order of the elements | One by one | From the last parent |
|---|---|---|
| Random | 1.28 | 0.74 |
| Increasing | 18.0 | 1.0 |

The statement about `Θ(n log n)` is **current** as a worst case. On random data the insertion of all the elements is linear as well, only slower.

Heap sort builds a heap, then removes the maximum `n` times. It works in place with a guaranteed `O(n log n)`, but it is not stable, and it is generally slower than quicksort, because it makes more exchanges and jumps through memory.

## Abstract types

### Stack, queue and priority queue

An abstract type defines operations and leaves the storage open. The C++ library builds three of them on top of its containers:

| Type | Order of removal | Read the next element | Default container |
|---|---|---|---|
| `std::stack` | Last in, first out | `top()` | `std::deque` |
| `std::queue` | First in, first out | `front()` | `std::deque` |
| `std::priority_queue` | Largest first | `top()` | `std::vector` |

The priority queue is the binary heap of the previous section: `push` and `pop` take `O(log n)`, and `top` takes constant time. The header `<algorithm>` offers the same operations on any array, with `std::make_heap` to build the heap.

The names are easy to confuse: a queue has no `top()`, and a priority queue has no `front()`. To obtain the smallest element first, the comparator is reversed with `std::greater`.

`pop()` returns nothing. Reading and removing are separate operations, so that an exception during the copy of the value cannot lose it.

### Two applications of a stack

A fully parenthesised expression such as `(1 + ((2 + 3) * (4 * 5)))` can be evaluated with two stacks, one for the values and one for the operators. Numbers and operators are pushed on their stack, and opening parentheses are ignored. A closing parenthesis applies the operator on top to the two values on top, and pushes the result. For `(1 + (2 * 3))`:

| Symbols read | Values | Operators |
|---|---|---|
| `(1 + (2 * 3` | 1, 2, 3 | +, * |
| `)` | 1, 6 | + |
| `)` | 7 | none |

A frequent error concerns the order of the operands. The value that comes out first is the *second* operand, because it was pushed last. Additions and multiplications hide the mistake. With the wrong order, `(7 - 2)` gives -5.

In this excerpt, `pop` is a small helper that reads the top of the stack and removes it:

```cpp
const double second = pop(values);
const double first  = pop(values);
values.push(apply(first, op, second));
```

In *postfix* notation, also called reverse Polish notation, the operator follows its operands. The same expression becomes `1 2 3 + 4 5 * * +`. No parentheses are needed, and a single stack is enough. Jan Łukasiewicz created the *prefix* notation, in which the operator comes first. In the postfix form it comes last instead.

## Choosing a container in C++

The table compares the cost of the main operations. The rows to look at first are the operations that the program performs most often.

| Operation | `vector` | `deque` | `list` | `forward_list` |
|---|---|---|---|---|
| Access by index | `O(1)` | `O(1)` | No | No |
| Insert at the front | `O(n)` | `O(1)` | `O(1)` | `O(1)` |
| Insert at the end | `O(1)` amortised | `O(1)` | `O(1)` | No |
| Insert at a known position | `O(n)` | `O(n)` | `O(1)` | `O(1)`, after it |
| Elements contiguous | Yes | By blocks | No | No |
| Iterators valid after an insertion | Before the position, without reallocation | No | Yes | Yes |

`std::vector` is the usual first choice. The next version of the standard, C++26, adds `std::inplace_vector`, a vector with a fixed capacity and no allocation, and `std::hive`, whose elements do not move on insertion or removal. They are in the working draft, and their availability depends on the compiler.

## Conclusion

The structures themselves have not changed. The corrections concern guarantees that are weaker than expected and a preference for lists that measurements do not support.

- **Arrays.** A constant growth factor gives an amortised constant insertion at the end. An insertion invalidates the iterators from its position onwards.
- **Lists.** A sentinel removes the special cases, and splicing moves nodes without copying. The cost is slow traversal.
- **Heaps.** Building from the last parent is linear, and the maximum is always at index 0.
- **C++.** `std::erase` replaces handwritten removal loops, and `shrink_to_fit` is only a request.

The diagram gives a first choice, to be confirmed by measurement.

```mermaid
flowchart TD
    q1{"Remove the largest<br/>or smallest first?"} -->|yes| pq["std::priority_queue"]
    q1 -->|no| q2{"Splice groups, or keep<br/>iterators valid?"}
    q2 -->|yes| li["std::list"]
    q2 -->|no| q3{"Insert or remove<br/>at the front often?"}
    q3 -->|yes| dq["std::deque"]
    q3 -->|no| q4{"Size known<br/>at compile time?"}
    q4 -->|yes| ar["std::array"]
    q4 -->|no| ve["std::vector"]
```

![Mindmap of linear data structures covering arrays, circular buffers, linked lists, deques, heaps, abstract types and C++ containers]({{site.url_complet}}/assets/article/programmation/algorithms/2026-12-29-linear-data-structures-arrays-lists-deques-heaps-mindmap.png)

## Annex

### Key Terms

The table defines the terms about linear structures that the article uses without repeating their meaning.

| Term | Definition |
|------|------------|
| **Capacity** | The number of elements an array can hold before it needs a new block of memory. |
| **Amortised constant time** | A constant average cost per operation over a sequence, even if some operations are linear. |
| **Logical index** | The position of an element as seen by the user, as opposed to its slot in memory. |
| **Sentinel** | A node without a value that removes the special cases at the ends of a list. |
| **Splice** | The move of nodes between positions or lists by changing pointers only. |
| **Iterator invalidation** | The loss of validity of an iterator after an operation on its container. |
| **Deque** | A sequence with constant-time insertion and removal at both ends. |
| **Binary heap** | An array ordered as a complete binary tree in which each parent precedes its children. |
| **Container adaptor** | A class that offers a restricted set of operations on top of another container. |
| **Postfix notation** | A notation in which the operator follows its operands, so parentheses are not needed. |

## Frequently Asked Questions

**Q: Why is `push_back` said to take constant time if it sometimes moves every element?**

The expensive insertions become rare as the array grows. With a factor of 2, inserting `n` elements makes fewer than `3n` writes in total, so the average per insertion is constant. A single insertion can still take linear time.

**Q: Would a growth factor of 1.1 be better, since it wastes less memory?**

It is still a constant factor, so the insertion remains constant on average, but with more moves. With a factor of 1.1, each element is moved 10 to 11 times on average, against 1 to 2 times with a factor of 2. The factor is a compromise between copies and unused memory.

**Q: How are an empty and a full circular buffer distinguished?**

If only the first and last positions are stored, both cases look the same. Storing the size, as in this article, removes the ambiguity. Another solution leaves one slot permanently free.

**Q: A program inserts in the middle of a sequence of 10,000 integers. Is a list faster than a vector?**

Usually not. The list has to be traversed to find the position, node by node, while the vector moves a contiguous block, which processors do quickly. The result changes for large elements or when the position is already known.

**Q: Why does `std::stack` separate `top()` and `pop()`?**

If one function removed the element and returned it by value, an exception during the copy would lose the element. With two functions, the element is removed only after it has been read.

**Q: How is the element with the smallest priority obtained from `std::priority_queue`?**

By default the queue returns the largest element. The declaration `std::priority_queue<int, std::vector<int>, std::greater<>>` reverses the comparison and returns the smallest one, as needed by Dijkstra's algorithm.

## Gaps

These points rest on general knowledge or were not measured.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| Timings were taken on one machine, with integers only. | Large elements or other processors change the ratios. | A run of `traversal.cpp` on the target machine. |
| Heap sort and quicksort were not timed. | The article gives the usual explanation of the difference. | A benchmark with the real element type. |
| The insertion in the middle of a vector and of a list was not timed. | The FAQ answer describes the usual result. | A benchmark with the real element type. |

## References

### Source lecture

- *ASD1, Chapitre 4 - Structures linéaires*, LRU and OCE, HEIG-VD, January 2020 (source lecture)

### Standards and documentation

- [C++ working draft, "vector modifiers"](https://eel.is/c++draft/vector.modifiers) — undated, accessed 2026-12-29
- [C++ working draft, "vector capacity"](https://eel.is/c++draft/vector.capacity) — undated, accessed 2026-12-29
- [C++ working draft, "deque capacity"](https://eel.is/c++draft/deque.capacity) — undated, accessed 2026-12-29
- [C++ working draft, "make_heap"](https://eel.is/c++draft/make.heap) — undated, accessed 2026-12-29
- [C++26](https://en.wikipedia.org/wiki/C%2B%2B26), Wikipedia — last modified 2026-12-24, accessed 2026-12-29
- [Microsoft STL, header vector](https://github.com/microsoft/STL/blob/main/stl/inc/vector), Microsoft — undated, accessed 2026-12-29
- [LLVM libc++, header deque](https://github.com/llvm/llvm-project/blob/main/libcxx/include/deque), LLVM — undated, accessed 2026-12-29
- [Polish notation](https://en.wikipedia.org/wiki/Polish_notation), Wikipedia — last modified 2026-11-28, accessed 2026-12-29

### Test programs

- [Programs and expected results for this article](https://github.com/rya-sge/access-denied/tree/main/verification/linear-data-structures-arrays-lists-deques-heaps), run with GCC 15.2 and Clang 21.1 on 2026-12-29

### Related articles

- [What to choose between sorted and unsorted array]({{site.url_complet}}/2023/01/06/sorted-unsorted-array/)
- [C++ Classes, Templates and Exceptions - What Changed Since C++14]({{site.url_complet}}/2026/12/29/cpp-classes-templates-exceptions-since-cpp14/)
