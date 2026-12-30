---
layout: post
title: "Algorithm Complexity and Recursion - From Binary Search to Game Trees"
date:   2026-12-29
lang: en
locale: en-GB
categories: programmation
tags: algorithm complexity recursion cpp
series: algorithms-data-structures
series_order: 1
description: "Complexity, recursion, permutations and game trees reviewed with test programs in C++20: what is current, what is outdated, and common mistakes."
image: /assets/article/programmation/algorithms/2026-12-29-algorithm-complexity-recursion-game-trees-mindmap.png
isMath: false
isMermaid: true
---

Complexity tells how the cost of an algorithm grows with the size of its input. Recursion is a way to write an algorithm that calls itself on a smaller input. The two subjects are usually taught together, because counting the calls of a recursive function is often enough to find its complexity.

This article reviews both, from binary search to the programs that play board games. Statements that are often taught are checked with test programs and recent sources, and each one is marked as current, outdated or incorrect.

> **Source and currency note.** This article is based on two HEIG-VD lectures of the ASD1 course: *Chapitre 1 - Introduction* and *Chapitre 2 - Récursivité* (LRU and OCE, January 2020). The programs were run with GCC 15.2 and Clang 21.1.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The examples are in C++, and any language with loops and functions is enough to follow them. The article relies on these concepts:

- **Logarithm.** `log2(n)` is the number of times `n` can be divided by 2 before reaching 1. It is about 10 for a thousand and 20 for a million.
- **Call stack.** Each active function call keeps its return address and local variables on the stack, a memory area of limited size.
- **Undefined behaviour.** The C++ standard places no requirement on a program that does certain things, such as overflowing a signed integer.
- **Zero-sum game.** What one player wins, the other loses. A score for one player is the opposite of the score for the other.

## What is current, outdated or incorrect

Three labels are used:

- **Current**: the statement holds today.
- **Outdated**: the statement was right, and a later event changed it.
- **Incorrect**: the statement does not hold, whatever the date.

One historical claim is marked *not established*, because no evidence supports it.

| Topic | Statement often taught | Status | Today |
|---|---|---|---|
| [Midpoint](#binary-search) | `(first + last) / 2` | Incorrect for large values | `first + (last - first) / 2` or `std::midpoint` |
| [Not found](#binary-search) | Return `-1` as a `size_t` | Incorrect | `std::optional` or an iterator |
| [Integers](#integers-behind-the-counters) | The sign can be stored in several ways | Outdated | Two's complement only, since C++20 |
| [Fibonacci calls](#counting-the-calls-fibonacci) | `2F(n+1) - 2` recursive calls | Current | Holds with F(0) = 0 and F(1) = 1 |
| [Golden ratio](#counting-the-calls-fibonacci) | It guided the design of the Parthenon | Not established | A 19th-century theory without evidence |
| [Recursion](#recursion-and-the-stack) | Some algorithms cannot be written without it | Incorrect | An explicit stack always works |
| [Tail calls](#recursion-and-the-stack) | The optimiser turns them into loops | Current | No guarantee without an attribute |
| [Othello](#solved-games) | Not solved | Outdated | A solution was announced in 2023 |
| [Poker](#solved-games) | Cepheus plays perfectly | Incorrect | Very close to perfect play |
| [Game programs](#how-programs-choose-a-move) | They all use minimax | Incorrect | AlphaGo uses a tree search with sampling |

## Measuring the cost of an algorithm

### The notations

The notations compare two functions when `n` becomes large. Constant factors and smaller terms are ignored.

| Notation | Meaning | Example for `3n² + 5n` |
|---|---|---|
| `f = O(g)` | `f` grows at most as fast as `g` | `O(n²)`, and also `O(n³)` |
| `f = Ω(g)` | `f` grows at least as fast as `g` | `Ω(n²)`, and also `Ω(n)` |
| `f = Θ(g)` | Both at once | `Θ(n²)` only |
| `f = o(g)` | `f` becomes negligible compared with `g` | `o(n³)` |

These definitions are **current**. Two habits cause confusion:

- **Writing "at least `O(n)`".** `O` is an upper bound, so this has no useful meaning. A lower bound is written with `Ω`.
- **Using `O` for the worst case and `Ω` for the best.** The case and the bound are independent. Linear search takes `Θ(1)` in the best case and `Θ(n)` in the worst, and each of these functions has its own upper and lower bounds.

### Reading a loop

The total cost of a loop is the sum of the costs of its iterations. When they all cost the same, this is a simple multiplication. The test program counts the operations of five shapes:

| Loops | Operations for n = 1,024 | Complexity |
|---|---|---|
| Two nested loops up to `n` | 1,048,576 | `Θ(n²)` |
| Inner loop up to `i` | 523,776 | `Θ(n²)` |
| `i` doubles at each step | 10 | `Θ(log n)` |
| `i` doubles, inner loop up to `n` | 10,240 | `Θ(n log n)` |
| `i` doubles, inner loop up to `i` | 1,023 | `Θ(n)` |

The last line often surprises. There are two nested loops, but the inner costs are 1, 2, 4, 8 and so on, and their sum is less than `2n`.

### Binary search

Linear search reads the elements one by one. Binary search needs a sorted sequence and removes half of the remaining elements at each step, so a thousand elements need about ten steps. The principle is **current**. Two details of the usual implementation are not safe.

The first is the midpoint. The sum `first + last` can leave the range of the type. With 32-bit signed indices equal to 1,500,000,000 and 2,000,000,000, the exact sum is 3,500,000,000, above the maximum of 2,147,483,647. The overflow is undefined behaviour.

With `size_t` indices the case is unrealistic for a real array, but the safe form costs nothing. C++20 also provides `std::midpoint` in `<numeric>`.

The second is the result when the element is absent. Returning `-1` from a function whose type is `size_t` gives the largest value of the type. A test such as `result >= 0` is then always true. `std::optional` states the two cases explicitly:

```cpp
std::optional<std::size_t> find_sorted(const std::vector<int>& v, int wanted) {
    std::size_t first = 0, last = v.size();          // half-open range [first, last)
    while (first < last) {
        const std::size_t mid = first + (last - first) / 2;
        if (v[mid] == wanted) return mid;
        if (v[mid] < wanted) first = mid + 1; else last = mid;
    }
    return std::nullopt;
}
```

In production code, `std::lower_bound` already does this work and returns an iterator. On a list, whose elements cannot be reached by index, it still makes a logarithmic number of comparisons but a linear number of steps.

### Integers behind the counters

An abstract data type hides its representation, and `int` is a common example: a program adds two values without knowing how the sign is stored. The usual remark that a compiler may choose between several representations is **outdated**. Two's complement is the only one allowed since C++20 and C23. Signed overflow remains undefined behaviour in both languages.

## Recursion

A recursive function needs two parts: a trivial case that returns directly, and a general case that calls the function on a smaller problem. Without the first part, or if the problem does not become smaller, the calls never end.

### Counting the calls: Fibonacci

Each Fibonacci number is the sum of the two before it. The direct translation is short and very slow:

```cpp
std::uint64_t naive(unsigned n) { return n < 2 ? n : naive(n - 1) + naive(n - 2); }
```

The same values are computed again and again, as the calls for `n = 4` show:

```mermaid
flowchart TD
    f4["F(4)"] --> f3["F(3)"]
    f4 --> f2b["F(2) again"]
    f3 --> f2a["F(2)"]
    f3 --> f1c["F(1)"]
    f2a --> f1a["F(1)"]
    f2a --> f0a["F(0)"]
    f2b --> f1b["F(1)"]
    f2b --> f0b["F(0)"]
```

The first call triggers `2F(n+1) - 2` further calls. This formula is **current** when the sequence starts with F(0) = 0 and F(1) = 1. With the other convention, where the sequence starts with 1 and 1, the index has to be shifted. The program confirms it for every `n` from 0 to 32.

Two versions avoid the repeated work. A loop keeps the last two values and takes `Θ(n)` steps. *Memoisation* keeps the recursion and stores each result the first time:

| Version | Recursive calls for n = 30 | Result |
|---|---|---|
| Naive | 2,692,536 | 832,040 |
| With memoisation | 58 | 832,040 |
| Loop | 0 | 832,040 |

An unsigned 64-bit integer holds these numbers up to F(93). The next one wraps around without any error.

The ratio between two consecutive Fibonacci numbers tends to the golden ratio, about 1.618, so the cost of the naive version is multiplied by about 1.618 each time `n` increases by one. Its complexity is `Θ(φ^n)`, where φ is the golden ratio, against `Θ(n)` for the two others. The golden ratio is often said to have guided the construction of the Parthenon. This is not established: according to Wikipedia, the idea was first put forward by Adolf Zeising in the 19th century and remains unsubstantiated.

### Recursion and the stack

Quicksort or the choice of a chess move are sometimes given as algorithms that are nearly impossible to write without recursion. "Impossible" is **incorrect**. The call stack only stores pending work, and a program can manage the same information in a stack of its own. The recursive form is preferred because it is easier to read.

The limit of recursion is depth. Every active call occupies stack space, so the maximum depth depends on the platform, the compiler and the options. A fixed number such as "174,710 calls" describes one machine only.

A *tail call* is a call whose result is returned without any further operation. The current stack frame is then no longer needed, and the compiler can reuse it. This function computes the sum of the integers up to `n` in that form:

```cpp
static std::uint64_t sum(std::uint64_t n, std::uint64_t acc) {
    if (n == 0) return acc;
    return sum(n - 1, acc + n);
}
```

It was run with a depth of 10,000,000 and a stack of 8 MiB:

| Build | GCC 15.2 | Clang 21.1 |
|---|---|---|
| `-O0` | Crash | Crash |
| `-O2` | Correct result | Correct result |
| `-O0` with `musttail` | Correct result | Correct result |

The statement that optimised builds turn the recursion into a loop is therefore **current**, but C++ does not guarantee it. A program that depends on it can work in release mode and crash in debug mode. The attribute `[[clang::musttail]]`, or `[[gnu::musttail]]` since GCC 15, requires the transformation:

```cpp
[[clang::musttail]] return sum(n - 1, acc + n);
```

Both are extensions. When the depth depends on the input, a loop or an explicit stack remains the portable solution.

### Towers of Hanoi

The puzzle moves `n` discs from one peg to another, one at a time, never placing a disc on a smaller one. The recursive solution moves `n - 1` discs aside, then the largest, then the `n - 1` discs again. It takes `2^n - 1` moves. At one move per second, 64 discs need about 585 billion years. All of this is **current**.

There is also a solution without recursion: every second move concerns the smallest disc, which always turns in the same direction, and the other move is the only legal one that leaves the smallest disc in place. For three discs on pegs 0, 1 and 2, the moves are 0→2, 0→1, 2→1, 0→2, 1→0, 1→2 and 0→2. The test program writes this rule as a loop and obtains the same sequence as the recursion for 1 to 16 discs.

### Generating permutations

To list the permutations of a sequence, place each element in turn in the last position and permute the others. A frequent error is to exchange two elements and to forget that the recursive call leaves the sequence in another order:

```cpp
void wrong(std::string& s, std::size_t n) {
    if (n == 1) { process(s); return; }        // process: print or store the permutation
    for (std::size_t i = 0; i < n; ++i) {
        std::swap(s[i], s[n - 1]);
        wrong(s, n - 1);                       // s comes back in another order
    }
}
```

For `abc`, this version prints `bca bca abc abc bac bac`, so only 3 of the 6 permutations. With eight letters it produces 7,555 of the 40,320.

Two corrections exist:

- **Restore the order.** A second exchange after each recursive call undoes the first. If the element already in last position is handled by a call without exchange, the number of exchanges is `2(n! - 1)`.
- **Heap's algorithm.** B. R. Heap showed in 1963 how to choose the exchange from the parity of `n`, so that nothing has to be restored. It needs `n! - 1` exchanges, one between two consecutive permutations, which is the minimum.

```cpp
void heap(std::string& s, std::size_t n) {
    if (n == 1) { process(s); return; }
    heap(s, n - 1);
    for (std::size_t i = 0; i + 1 < n; ++i) {
        std::swap(s[n % 2 == 0 ? i : 0], s[n - 1]);
        heap(s, n - 1);
    }
}
```

When `n` is even, element `i` is exchanged with the last one. When `n` is odd, it is always the first. For `abc` the result is `abc bac cab acb bca cba`.

The function has to be called with `n` equal to at least 1. The first recursive call is outside the loop. Many published versions move it inside and make useless exchanges. In C++, `std::next_permutation` produces the permutations in lexicographic order without recursion. It has to start from the sorted sequence to list them all.

## Playing games

### Minimax and negamax

A game with two players can be drawn as a tree. Each node is a position and each branch is a move. *Minimax* gives a value to a position by assuming that both players choose their best move: one maximises the score, the other minimises it. *Negamax* is a shorter form for zero-sum games, where the value for one player is the opposite of the value for the other.

```mermaid
flowchart TD
    root["Position to play<br/>best = max(-5, 0) = 0"] --> a["Move A<br/>opponent's best score: 5"]
    root --> b["Move B<br/>opponent's best score: 0"]
    a --> a1["-2"]
    a --> a2["5"]
    b --> b1["0"]
    b --> b2["-1"]
```

In the diagram, the numbers at the bottom are the scores seen by the opponent, who takes the larger one on each side. The sign changes when the value moves up one level.

Tic-tac-toe is small enough to explore entirely. The program finds 255,168 complete games: X, who starts, wins 131,184 of them, O wins 77,904, and 46,080 are draws. These figures are **current**. They count sequences of moves, and there are only 5,478 different positions. With perfect play, the game is a draw.

### Alpha-beta pruning

Many branches cannot change the result. *Alpha-beta pruning* stops exploring a move as soon as it is known to be no better than another one. The diagram takes the previous example again and examines move B first:

```mermaid
flowchart TD
    root["Position to play"] -->|"examined first"| b["Move B<br/>worth 0"]
    root -->|"examined second"| a["Move A<br/>worth -5 at most"]
    a --> a2["Reply worth 5<br/>to the opponent"]
    a -.->|"skipped"| a1["Other reply"]
```

Move B guarantees 0. The first reply to move A gives 5 to the opponent, so move A is worth -5 at most. The other reply cannot make it better, and it is skipped. The value found is the same, and only the work changes:

| Method | Value of tic-tac-toe | Nodes visited |
|---|---|---|
| Negamax | Draw | 549,946 |
| Negamax with alpha-beta | Draw | 16,811 |

A node is counted each time a sequence of moves reaches it, including the unfinished games. This is why the total of plain negamax exceeds both the number of games and the number of different positions.

The search starts with the bounds -1 and 1, the lowest and highest possible scores. The saving also depends on the order of the moves. In the best case the search goes twice as deep for the same effort, and in the worst case nothing is saved. Good programs therefore examine the most promising moves first.

### Solved games

A game is *solved* when the result of perfect play from the starting position has been computed. Several results given in older material need an update:

- **Connect Four.** Solved in October 1988 by James Dow Allen, then independently by Victor Allis about two weeks later. The first player wins by starting in the centre. The number 4,531,985,219,092 counts the possible *positions*, not the games.
- **Checkers (8×8).** Solved in 2007 by the team of Jonathan Schaeffer: a draw. This is **current**.
- **Othello (8×8).** The statement that there is no solution is **outdated**. A preprint by Hiroki Takizawa, published in October 2023, announces that perfect play leads to a draw.
- **Poker.** Cepheus, presented in 2015 for two-player limit Texas hold'em, is said to play perfectly. This is **incorrect**, although the difference is small: the game is described as "essentially weakly solved", since a perfect opponent could still win about 0.001 big blind per game on average.

### How programs choose a move

Chess and Go have too many positions for a complete search. A program explores a limited part of the tree and estimates the value of the positions where it stops. This estimate was usually written by hand, with points for each piece and for its position.

The idea that all strong programs use minimax in this way is **incorrect**. Two families coexist:

- **Alpha-beta with a learned evaluation.** Stockfish added a small neural network to its evaluation in August 2020 and removed the hand-written evaluation in July 2023.
- **Monte Carlo tree search.** AlphaGo, which defeated Lee Sedol in 2016, does not compute a minimax value. It repeats a cycle: follow the most promising moves, add a position to the tree, estimate its chances of winning, and update the averages of the moves that led to it. Neural networks guide the choice and the estimate.

For games with dice such as backgammon, chance nodes are inserted between the players' moves. Their value is the average of the outcomes weighted by their probability.

## Conclusion

The theory of complexity and the principle of recursion have not changed. The corrections concern details of implementation, and the updates concern the representation of integers and the programs that play or solve games.

- **Complexity.** `O` is an upper bound, and nested loops do not always multiply. Counting the operations in a small program is a quick check.
- **Binary search.** Compute the midpoint from the difference, and do not use `-1` as an unsigned result.
- **Recursion.** Count the calls, store the results that come back, and keep the depth small, for example logarithmic. Tail calls become loops only if the compiler decides it, unless an attribute requires it.
- **Games.** Minimax explains the principle. Pruning, learned evaluations and sampling make it usable on large games.

The diagram summarises how to go from a recursive idea to a safe program.

```mermaid
flowchart TD
    q1{"Same subproblem<br/>solved several times?"} -->|yes| memo["Store the results"]
    memo --> q2
    q1 -->|no| q2{"Depth grows<br/>with the input?"}
    q2 -->|"no, or like log n"| rec["Plain recursion"]
    q2 -->|yes| q3{"Only one call,<br/>in last position?"}
    q3 -->|yes| loop["Write a loop"]
    q3 -->|no| stack["Use an explicit stack"]
```

![Mindmap of complexity and recursion covering notations, loops, binary search, the call stack, permutations, game trees and solved games]({{site.url_complet}}/assets/article/programmation/algorithms/2026-12-29-algorithm-complexity-recursion-game-trees-mindmap.png)

## Annex

### Key Terms

The table defines the terms about complexity, recursion and games that the article uses without repeating their meaning.

| Term | Definition |
|------|------------|
| **Asymptotic bound** | A comparison between two functions for large inputs, ignoring constant factors. |
| **Average case** | The expected cost over all inputs of a given size, for a stated probability of each input. |
| **Trivial case** | The case that a recursive function solves without calling itself. |
| **Stack frame** | The part of the call stack that belongs to one active call. |
| **Tail call** | A call whose result is returned directly, with no operation left to do. |
| **Memoisation** | Storing the result of a call so that the same arguments are computed only once. |
| **Game tree** | The tree of all positions that can be reached from a starting position. |
| **Minimax** | The evaluation of a position when both players choose their best move. |
| **Alpha-beta pruning** | The removal of branches that cannot change the value of a minimax search. |
| **Solved game** | A game whose result under perfect play has been computed. |

## Frequently Asked Questions

**Q: Is an algorithm in `O(n²)` always slower than one in `O(n log n)`?**

No. The notation describes the growth for large inputs and hides the constant factors. For a few elements the quadratic algorithm can be faster, which is why library sorts use insertion sort on small ranges.

**Q: Why can two nested loops have a linear cost?**

The cost is the sum of the inner iterations. When the outer variable doubles and the inner loop runs up to it, the sum is 1 + 2 + 4 + … up to less than `n`, which is below `2n`.

**Q: A recursive function works in release mode and crashes in debug mode. What is the likely cause?**

The optimiser turned a tail call into a loop, and the debug build keeps one stack frame per call. The depth then exceeds the stack. Writing the loop explicitly removes the difference between the two builds.

**Q: Does memoisation also reduce the depth of the recursion?**

No. It removes repeated calls, but the first descent still goes from `n` to the trivial case. For Fibonacci the depth remains `n`, so a loop is better when `n` is large.

**Q: What is the difference between the number of games and the number of positions?**

A game is a sequence of moves, and several sequences lead to the same position. Tic-tac-toe has 255,168 games and 5,478 positions. A table of positions already evaluated, called a transposition table, uses this difference to avoid repeated work.

**Q: Why does the order of the moves matter for alpha-beta, if the result is the same?**

A branch can be cut only when a better alternative is already known. If the best move is examined first, the following ones are rejected after a few replies. If the moves come in order from the worst to the best, nothing can be rejected at this level.

## Gaps

These points rest on secondary sources or were not verified.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The Othello result is a preprint, and no independent verification was found. | The label "outdated" depends on this announcement. | [Othello is Solved](https://arxiv.org/abs/2310.19387) and later replications. |
| The results on checkers and AlphaGo come from general knowledge. | Dates and methods were not checked against the papers. | Schaeffer et al., *Science*, 2007, and Silver et al., *Nature*, 2016. |
| The original paper by B. R. Heap was not read. | The minimum number of exchanges was checked by program for 1 to 8 elements only. | *Permutations by Interchanges*, The Computer Journal, 6(3), 1963. |
| The best case of alpha-beta was not measured. | The program shows the saving for one order of the moves only. | Knuth and Moore, *An Analysis of Alpha-Beta Pruning*, 1975. |

## References

### Source lectures

- *ASD1, Chapitre 1 - Introduction*, LRU and OCE, HEIG-VD, January 2020 (source lecture)
- *ASD1, Chapitre 2 - Récursivité*, LRU and OCE, HEIG-VD, January 2020 (source lecture)

### Compilers

- [Attributes in Clang, "musttail"](https://clang.llvm.org/docs/AttributeReference.html), LLVM — undated, accessed 2026-12-29
- [GCC 15 Release Series, Changes](https://gcc.gnu.org/gcc-15/changes.html), GCC — undated, accessed 2026-12-29

### Games and algorithms

- [Othello is Solved](https://arxiv.org/abs/2310.19387), Hiroki Takizawa, arXiv — 2023-10-30, revised 2024-01-02, accessed 2026-12-29
- [Cepheus (poker bot)](https://en.wikipedia.org/wiki/Cepheus_(poker_bot)), Wikipedia — last modified 2026-09-13, accessed 2026-12-29
- [Connect Four](https://en.wikipedia.org/wiki/Connect_Four), Wikipedia — last modified 2026-12-14, accessed 2026-12-29
- [Heap's algorithm](https://en.wikipedia.org/wiki/Heap%27s_algorithm), Wikipedia — last modified 2026-08-17, accessed 2026-12-29
- [Stockfish (chess)](https://en.wikipedia.org/wiki/Stockfish_(chess)), Wikipedia — last modified 2026-12-18, accessed 2026-12-29
- [Parthenon](https://en.wikipedia.org/wiki/Parthenon), Wikipedia — last modified 2026-12-29, accessed 2026-12-29

### Test programs

- [Programs and expected results for this article](https://github.com/rya-sge/access-denied/tree/main/verification/algorithm-complexity-recursion-game-trees), run with GCC 15.2 and Clang 21.1 on 2026-12-29

### Related articles

- [Dijkstra vs Bellman-Ford — Two Ways to Compute Shortest Paths]({{site.url_complet}}/2026/10/05/dijkstra-vs-bellman-ford/)
