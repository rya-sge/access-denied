---
layout: post
title: "Sorting Algorithms - What C and C++ Guarantee"
date:   2026-12-29
lang: en
locale: en-GB
categories: programmation
tags: algorithm sort complexity c cpp
series: algorithms-data-structures
series_order: 2
description: "Insertion, Shell, merge, quick and heap sort compared by measured comparisons, then what qsort, std::sort and std::stable_sort promise, and what they do not."
image: /assets/article/programmation/algorithms/2026-12-29-sorting-algorithms-c-cpp-guarantees-mindmap.png
isMath: false
isMermaid: true
---

Sorting is the classic subject for comparing algorithms, because simple methods and efficient ones solve the same problem at very different costs. In practice a program calls the sort of its library, and the useful questions are what this function guarantees and how it can be misused.

This article compares the main sorting algorithms with measured numbers of comparisons, then reviews the functions of C and C++. Statements that are often taught are marked as current, outdated or incorrect.

> **Source and currency note.** This article is based on the HEIG-VD lecture *Tris* of the ASD1 course (LRU, MGD and OCE, March 2020). The programs were run with GCC 15.2, Clang 21.1 and glibc 2.43.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The previous article of the series presents complexity and recursion. This one also relies on the following concepts:

- **Stability.** A sort is stable if elements that compare as equal keep their original order. This matters when a table is sorted by one column, then by another.
- **In place.** A sort works in place if it needs little memory besides the array. Quicksort is usually counted as in place, although its recursion uses some stack.
- **Comparator.** A function that tells which of two elements comes first. The library calls it and never looks at the values itself.
- **Pivot.** The element that quicksort uses to split the array into smaller and larger values.

## What is current, outdated or incorrect

- **Current**: the statement holds today.
- **Outdated**: the statement was right for an earlier standard or library.
- **Incorrect**: the statement does not hold, whatever the version.

| Topic | Statement often taught | Status | Today |
|---|---|---|---|
| [Lower bound](#the-limit-of-comparison-sorts) | At least about `n log2 n` comparisons | Current | Written `Ω(n log n)` |
| [Shell sort](#from-insertion-to-shell-sort) | The best gap sequence is an open problem | Current | Unchanged |
| [Quicksort](#quicksort) | Published in 1959 | Incorrect | Invented in 1959, published in 1961 |
| [`qsort`](#qsort-in-c) | Uses quicksort | Incorrect | The algorithm is not specified |
| [Comparator](#qsort-in-c) | `return a - b;` | Incorrect | Overflows for distant values |
| [`std::sort`](#stdsort) | `O(n log n)` on average | Outdated | In every case since C++11 |
| [`std::stable_sort`](#stdstable_sort) | Slower when memory is short | Current | `O(n log² n)` comparisons |
| [`std::partial_sort`](#sorting-only-a-part) | The rest is strictly greater | Incorrect | Greater or equal |
| [Java and Python](#other-languages) | Quicksort and Timsort | Outdated in part | Dual-pivot quicksort, Powersort |

## The algorithms compared

### Measured comparisons

The test program sorts 10,000 integers in four initial orders and counts the comparisons:

| Algorithm | Random | Already sorted | Reversed | Only 10 values |
|---|---|---|---|---|
| Bubble | 49,972,922 | 9,999 | 49,995,000 | 49,460,203 |
| Selection | 49,995,000 | 49,995,000 | 49,995,000 | 49,995,000 |
| Insertion | 24,927,285 | 9,999 | 49,995,000 | 22,600,482 |
| Shell | 224,242 | 75,243 | 120,190 | 108,679 |
| Merge | 120,468 | 64,608 | 69,008 | 116,388 |
| Quick, last element as pivot | 166,807 | 50,014,998 | 50,009,998 | 132,987 |
| Quick, random pivot | 173,415 | 163,354 | 164,049 | 128,397 |
| Heap | 235,358 | 244,460 | 226,682 | 217,288 |

For this size, `n log2 n` is 132,877 and `n(n-1)/2` is 49,995,000. The table shows three points:

- **Selection sort never adapts.** It makes the same comparisons for every order, but at most `n - 1` exchanges.
- **Insertion sort is linear on sorted data** and needs about `n²/4` comparisons on random data.
- **Quicksort depends on its pivot.** With the last element as pivot, an array that is already sorted is the worst case.

Bubble sort exchanges neighbours that are in the wrong order until none is left. Selection sort looks for the smallest remaining element and puts it in its place. The other algorithms are described below.

### From insertion to Shell sort

Insertion sort takes the elements one by one and moves each to its place among the previous ones. It is stable, works in place, and is the best choice for about ten elements. The efficient library sorts use it for small ranges.

Its weakness is that an element moves by one position at a time. Shell sort, published by Donald Shell in 1959, first compares elements that are far apart, then reduces the gap down to 1. A simple sequence is 1, 4, 13, 40, 121, 364, 1093, where each gap is three times the previous one plus one. The last pass is an ordinary insertion sort on an array that is almost sorted. An example with the gaps 4 and 1:

```text
start        9 4 7 1 8 2 6 3
after gap 4  8 2 6 1 9 4 7 3    (9,8) (4,2) (7,6) (1,3) sorted separately
after gap 1  1 2 3 4 6 7 8 9
```

The best sequence is not known, and for many sequences the complexity is also an open problem. This is **current**. Shell sort is not stable.

### Merge sort

Merge sort cuts the array in two, sorts each half, and merges the two results. There are `log2 n` levels, and each one costs at most `n` comparisons, so the total is `Θ(n log n)` in every case.

The merge has to take the element of the left half when both are equal. This single choice makes the sort stable. The price is an auxiliary array of `n` elements. A merge without this array is possible, but it is slower.

### Quicksort

Quicksort chooses a pivot, moves the smaller elements to its left and the larger ones to its right, then sorts each side. Tony Hoare invented it in 1959 and published it in 1961, so the publication date of 1959 that is sometimes given is **incorrect**.

```mermaid
flowchart TD
    a["5 9 1 7 3 6 2<br/>pivot 5"] --> l["1 3 2<br/>smaller"]
    a --> p["5<br/>final position"]
    a --> r["9 7 6<br/>larger"]
    l --> l2["1 2 3"]
    r --> r2["6 7 9"]
    l2 --> s["1 2 3 5 6 7 9"]
    p --> s
    r2 --> s
```

With a random pivot, the average is about `1.39 n log2 n` comparisons. It is more than merge sort needs, but quicksort moves less data and reads memory in order, which often makes it faster.

Three precautions are **current**:

- **Choose the pivot at random or as a median.** A fixed position gives a quadratic cost on common inputs such as sorted data.
- **Recurse into the smaller part and loop on the larger one.** The depth is then at most `log2 n`. The measured maximum is 10 levels for 10,000 elements.
- **Handle equal elements.** The partition moves one index from each end and exchanges the elements that are on the wrong side. Both indices have to stop on values equal to the pivot, so that these are shared between the two sides. If they all go to one side, an array with few distinct values becomes a bad case. The tested version stops on them, which explains its good result with 10 values. A three-way partition, which groups the equal values, is another solution.

If only the element of rank `k` is needed, *quickselect* continues on one side only. Its cost is linear on average.

### Heap sort

Heap sort arranges the array as a *heap*, a structure whose first element is always the largest. It moves this element to the end, repairs the heap in about `log2 n` steps, and starts again with the remaining elements.

The cost is `O(n log n)` whatever the order of the input, without an auxiliary array. Heap sort is not stable, and it jumps through memory, so it is usually slower than quicksort. The [next article](#related-articles) of the series presents heaps in detail.

### The limit of comparison sorts

A sort that only compares elements has to distinguish the `n!` possible orders. Each comparison has two outcomes, so at least `log2(n!)` comparisons are needed in the worst case, which is close to `n log2 n`.

For 10,000 elements the limit is 118,458, and merge sort used 120,468 on random data. A favourable order can need fewer comparisons, as the column of sorted data shows, because the limit concerns the worst case. The result is **current**. Since it is a lower bound, it is written `Ω(n log n)` and not `O(n log n)`.

Sorts that read the values escape this limit:

- **Counting sort** counts how many times each value appears. It suits small ranges, such as bytes.
- **Radix sort** sorts by one digit after another, with a stable pass for each. Its cost is proportional to the number of elements multiplied by the number of digits.

### Estimating a duration

A table of durations is often used to show the difference between the algorithms. Such figures have to state which case they describe. With 10 nanoseconds per comparison:

| Elements | Insertion, worst case `n²/2` | Insertion, average `n²/4` | `n log2 n` |
|---|---|---|---|
| One million | 1.4 hours | 42 minutes | 0.2 second |
| One billion | 158 years | 79 years | 5 minutes |

The assumption of 10 nanoseconds is pessimistic today. On the test machine `std::sort` sorted a million random integers in about a tenth of a second.

## The library functions

### `qsort` in C

`qsort` is often described as an implementation of quicksort. This is **incorrect** as a rule: the C standard specifies the result, not the algorithm, the complexity or the order of equal elements. The GNU C library shows the difference. Its manual says that `qsort` tries to allocate memory and use a merge sort, and that it uses a slower algorithm if the allocation fails.

In the test, 100,000 records that share 100 different keys kept the order of equal keys. The manual nevertheless warns that the sort is not stable, and a program must not rely on this observation. The portable solution is to add a tie-break, for example the original index.

The second point is the comparator. The usual example subtracts the two values:

```c
int compare(const void *a, const void *b) { return *(int *)a - *(int *)b; }   /* wrong */
```

The subtraction can leave the range of `int`, which is undefined behaviour. On a machine where the result wraps around, sorting `INT_MIN, 10, 0, INT_MAX, -5` gives:

```text
subtraction: 0 10 2147483647 -2147483648 -5
comparison:  -2147483648 -5 0 10 2147483647
```

The cause is visible in one comparison. `INT_MIN - 10` wraps around to 2,147,483,638, a positive number, so the smallest value is declared larger than 10. The order is no longer consistent: `a < b` and `b < c` do not imply `a < c`.

This error has security consequences, because a sort can rely on earlier answers and omit a bounds check. In January 2024, Qualys showed that such a comparator could make `qsort` write outside the array. The versions of glibc up to 2.38 were concerned, when the merge sort could not allocate its memory.

The correct form uses two comparisons:

```c
static int by_comparison(const void *a, const void *b) {
    const int x = *(const int *)a, y = *(const int *)b;
    return (x > y) - (x < y);
}
```

### `std::sort`

The complexity is often given as `O(n log n)` on average. This is **outdated**: the first C++ standards required it "on the average" only, and since C++11 `O(n log n)` comparisons are required in every case. A plain quicksort does not meet this requirement.

Libraries usually answer with *introsort*. It starts as a quicksort, limits the depth of the recursion, and switches to heap sort when the limit is reached:

```mermaid
flowchart TD
    start["Range to sort"] --> small{"Small range?"}
    small -->|yes| ins["Insertion sort"]
    small -->|no| deep{"Depth limit<br/>reached?"}
    deep -->|yes| heap["Heap sort"]
    deep -->|no| part["Partition<br/>around a pivot"]
    part --> start
```

The LLVM library did not respect the requirement for years. A change of November 2021 added the switch to heap sort, because hostile inputs could make its sort quadratic.

The difference can be measured. In 1999, M. D. McIlroy described an adversary for quicksort. The elements start without a value, and the comparator fixes a value only when it has to answer, in a way that makes every pivot a bad one.

At the end, the values form an ordinary array that is slow to sort with the same algorithm:

| 20,000 elements | Comparisons |
|---|---|
| Quicksort, median of three, no depth limit | 100,019,998 |
| `std::sort` of GCC 15 | 879,628 |

`std::sort` is not stable, and its comparator has to be a *strict weak ordering*:

- An element never comes before itself.
- If `a` comes before `b`, then `b` does not come before `a`.
- If `a` comes before `b` and `b` before `c`, then `a` comes before `c`.
- If neither of `a` and `b` comes first, and the same holds for `b` and `c`, it holds for `a` and `c`.

A comparator written with `<=` breaks the first rule, and the behaviour is undefined.

### `std::stable_sort`

`std::stable_sort` keeps the order of equal elements. It makes at most `n log2 n` comparisons when enough extra memory is available, and `O(n log² n)` otherwise. This is **current**.

### Sorting only a part

Two functions avoid a complete sort:

- **`std::partial_sort`** places the `m` smallest elements in order at the beginning, with about `n log m` comparisons.
- **`std::nth_element`** places one element where it would be after a complete sort, with a linear cost on average.

The other elements are sometimes described as strictly greater than the sorted part. This is **incorrect** when values are repeated. In the test, `nth_element` for position 3, counted from 0, turns `5 1 5 5 2 5 9 5` into `2 1 5 5 5 5 9 5`. One 5 is before the position and three are after it. The guarantee is only that no element on the right is smaller than one on the left, and the same holds for `partial_sort`.

### Since C++17

- **Parallel versions (C++17).** `std::sort(std::execution::par, first, last)` allows the library to use several threads.
- **Ranges (C++20).** `std::ranges::sort` takes the container directly, and a *projection* selects the member to compare:

```cpp
std::ranges::sort(people, std::ranges::greater{}, &Person::age);   // oldest first
```

### Other languages

- **Java** uses a dual-pivot quicksort for arrays of primitive types. Its documentation states `O(n log n)` performance on all data sets. Arrays of objects use a stable merge sort derived from Timsort.
- **Python** keeps the structure of Timsort, but version 3.11 replaced its merge order with the one of Powersort, by Munro and Wild.
- **Rust** replaced both its stable and unstable sorts in version 1.81, in September 2024. The new versions may stop the program when they detect an inconsistent order.

## Conclusion

The classic algorithms have not changed, but libraries now use refined versions of them and give stronger guarantees. Some habits taught with them are wrong.

- **Current.** Insertion sort for small arrays, merge sort for stability, quicksort with a good pivot, and the `Ω(n log n)` limit.
- **Outdated.** `std::sort` is no longer specified by its average case.
- **Incorrect.** `qsort` is not necessarily a quicksort, a comparator must not subtract, and the rest of a partial sort can contain equal elements.

The diagram helps to choose a function in C++.

```mermaid
flowchart TD
    need{"What is needed?"} -->|"One rank, such as the median"| nth["std::nth_element"]
    need -->|"The m smallest, in order"| part["std::partial_sort"]
    need -->|"Everything in order"| eq{"Order of equal<br/>elements matters?"}
    eq -->|yes| stable["std::stable_sort"]
    eq -->|no| sort["std::sort"]
```

![Mindmap of sorting algorithms covering simple sorts, efficient sorts, the comparison limit, the C and C++ functions and other languages]({{site.url_complet}}/assets/article/programmation/algorithms/2026-12-29-sorting-algorithms-c-cpp-guarantees-mindmap.png)

## Annex

### Key Terms

The table defines the terms about sorting that the article uses without repeating their meaning.

| Term | Definition |
|------|------------|
| **Stable sort** | A sort that keeps the original order of equal elements. |
| **In-place sort** | A sort that needs little memory besides the array itself. |
| **Partition** | The step of quicksort that separates smaller and larger elements around the pivot. |
| **Median of three** | A pivot chosen as the middle value of three elements of the range. |
| **Quickselect** | A search for the element of a given rank that partitions and continues on one side only. |
| **Introsort** | A quicksort that switches to heap sort when the recursion becomes too deep. |
| **Strict weak ordering** | The rules a comparator has to follow, including false for equal elements and consistent results. |
| **Gap sequence** | The decreasing distances used by the passes of Shell sort. |
| **Distribution sort** | A sort that reads the values instead of comparing elements, such as counting sort. |
| **Projection** | A function or member applied to each element before the comparison in the ranges library. |

### Timeline

Events up to 29 December 2026.

| Date | Event | Why it matters here | Source |
|------|-------|---------------------|--------|
| 1959 | Donald Shell publishes his sort, and Tony Hoare develops quicksort | Origin of two of the algorithms | [Shellsort](https://en.wikipedia.org/wiki/Shellsort), [Quicksort](https://en.wikipedia.org/wiki/Quicksort) |
| 1961 | Quicksort is published | Corrects the date often given | [Quicksort](https://en.wikipedia.org/wiki/Quicksort) |
| 16 November 2021 | The LLVM library adds introsort | Its `std::sort` is no longer quadratic on hostile inputs | [LLVM commit message](https://lists.llvm.org/pipermail/libcxx-commits/2021-November/029028.html) |
| 30 January 2024 | Qualys publishes its analysis of the glibc `qsort` | Shows the risk of an inconsistent comparator | [Qualys advisory](https://www.qualys.com/2024/01/30/qsort.txt) |
| 5 September 2024 | Rust 1.81 is released | New stable and unstable sorts | [Rust blog](https://blog.rust-lang.org/2024/09/05/Rust-1.81.0/) |

## Frequently Asked Questions

**Q: Why does quicksort often run faster than merge sort if it makes more comparisons?**

Comparisons are only a part of the cost. Quicksort exchanges elements inside the array and reads it in order, while merge sort copies every element to a second array at each level. When a comparison is expensive, as with long strings, the advantage can go to merge sort.

**Q: How can a program obtain a stable order with `qsort`?**

Store the original index in each record and compare the indices when the keys are equal. No two elements are then equal, so the result no longer depends on the algorithm.

**Q: What goes wrong with a comparator that uses `<=`?**

It states that each of two equal elements comes before the other. The sort may use this information to skip a bounds check, and then reads outside the array. The rule is to return false for equal elements.

**Q: An array contains a million values between 0 and 255. Which sort is suitable?**

Counting sort. It counts the values in one pass and writes them back in a second one, so the cost is linear. The limit of `n log n` does not apply, because the elements are not compared.

**Q: When is `std::partial_sort` better than `std::nth_element`?**

- `std::partial_sort` returns the first elements in order, for example the ten best scores of a ranking.
- `std::nth_element` is enough when their order does not matter, or when only one rank is needed, such as the median.

**Q: Can a hostile user slow down a program that sorts their data?**

With a quicksort whose pivot is predictable, yes: a chosen input makes the cost quadratic. A sort with a guaranteed worst case, such as `std::sort` in current libraries or a merge sort, does not have this problem.

## Gaps

These points were not verified, or rest on secondary sources.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The history of `qsort` in glibc after version 2.38 was not read, because the project's site refuses automated access. | The article describes the behaviour given in the current manual only. | The [glibc release notes](https://sourceware.org/glibc/wiki/Release) for version 2.37 and later. |
| The LLVM library was not installed on the test machine. | Its behaviour is described from a commit message. | A run of `killer.cpp` with `-stdlib=libc++`. |
| The comparison of quicksort, merge sort and heap sort in speed was not measured. | The article gives the usual explanation. | A benchmark with the real element type. |
| The effect of `<=` in a comparator was not tested. | The out-of-bounds read depends on the library. | A run with AddressSanitizer. |

## References

### Source lecture

- *ASD1, Tris*, LRU, MGD and OCE, HEIG-VD, March 2020 (source lecture)

### Standards and library documentation

- [C++ working draft, "sort"](https://eel.is/c++draft/sort) — undated, accessed 2026-12-29
- [C++ working draft, "stable_sort"](https://eel.is/c++draft/stable.sort) — undated, accessed 2026-12-29
- [C++ working draft, "partial_sort"](https://eel.is/c++draft/partial.sort) — undated, accessed 2026-12-29
- [C++ working draft, "Nth element"](https://eel.is/c++draft/alg.nth.element) — undated, accessed 2026-12-29
- [LWG issue 713, "sort() complexity is too lax"](https://cplusplus.github.io/LWG/issue713), C++ Library Working Group — 2007-08-30, last modified 2016-01-28, accessed 2026-12-29
- [N3220, working draft of ISO/IEC 9899:2024 (C23)](https://www.open-std.org/jtc1/sc22/wg14/www/docs/n3220.pdf), WG14 — 2024-02-22, accessed 2026-12-29
- [The GNU C Library, "Array Sort Function"](https://sourceware.org/glibc/manual/latest/html_node/Array-Sort-Function.html) — undated, accessed 2026-12-29
- [Java SE 25, class Arrays](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/Arrays.html), Oracle — undated, accessed 2026-12-29
- [Python 3.11 changelog](https://docs.python.org/3.11/whatsnew/changelog.html), Python — undated, accessed 2026-12-29
- [Announcing Rust 1.81.0](https://blog.rust-lang.org/2024/09/05/Rust-1.81.0/), Rust — 2024-09-05, accessed 2026-12-29

### Analyses and history

- [A Killer Adversary for Quicksort](https://www.cs.dartmouth.edu/~doug/mdmspe.pdf), M. D. McIlroy, Software: Practice and Experience 29 — 1999, accessed 2026-12-29
- [Nontransitive comparison functions lead to out-of-bounds read and write in glibc's qsort()](https://www.qualys.com/2024/01/30/qsort.txt), Qualys — 2024-01-30, accessed 2026-12-29
- [Add introsort to avoid O(n^2) behavior](https://lists.llvm.org/pipermail/libcxx-commits/2021-November/029028.html), LLVM mailing list — 2021-11-16, accessed 2026-12-29
- [Quicksort](https://en.wikipedia.org/wiki/Quicksort), Wikipedia — last modified 2026-12-17, accessed 2026-12-29
- [Shellsort](https://en.wikipedia.org/wiki/Shellsort), Wikipedia — last modified 2026-11-28, accessed 2026-12-29

### Test programs

- [Programs and expected results for this article](https://github.com/rya-sge/access-denied/tree/main/verification/sorting-algorithms-c-cpp-guarantees), run with GCC 15.2 and Clang 21.1 on 2026-12-29

### Related articles

- [What to choose between sorted and unsorted array]({{site.url_complet}}/2023/01/06/sorted-unsorted-array/)
- [C Types, Pointers and Memory - From C11 to C23]({{site.url_complet}}/2026/12/29/c-types-pointers-memory-c11-to-c23/)
