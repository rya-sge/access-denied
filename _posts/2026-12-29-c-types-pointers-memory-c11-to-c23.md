---
layout: post
title: "C Types, Pointers and Memory - From C11 to C23"
date:   2026-12-29
lang: en
locale: en-GB
categories: programmation security
tags: c gcc security
series: c-cpp-foundations
description: "A C11 course on the preprocessor, types, pointers, dynamic memory, structures and unions checked against C23: what is current, outdated or incorrect."
image: /assets/article/programmation/c-cpp/2026-12-29-c-types-pointers-memory-c11-to-c23-mindmap.png
isMath: false
isMermaid: true
---

C changes slowly, and a course written for C11 is still a good introduction to the language. Slowly does not mean never: C23 turned `bool` into a keyword, changed the meaning of an empty parameter list and made a zero-size `realloc` undefined. Compilers have also become stricter, so some programs that used to build with a warning are now rejected.

This article reviews the foundations of C: the preprocessor, types, operators, pointers, dynamic memory, structures, unions and enumerations. It checks the statements of three lecture chapters against the text of C11 and C23 and against GCC 15.2, and says for each one whether it is current, outdated or incorrect.

> **Source and currency note.** This article is based on three HEIG-VD lectures of the INF2 course: *Chapitre 10 - Introduction au C* (APB, April 2019), *Chapitre 11 - Pointeurs* (APB, May 2020) and *Chapitre 12 - Les types composés en C et C++* (APB, May 2020). They target C11.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes basic knowledge of a language of the C family: variables, functions, loops. The remarks on C++ are asides that can be skipped. It also relies on these mechanisms:

- **Translation steps.** The preprocessor rewrites the text of a file, the compiler turns the result into an object file, and the linker joins the object files into a program.
- **Address and pointer.** Every object in memory has an address. A pointer is a variable that holds an address, together with the type of the object expected there.
- **Automatic storage.** A local variable exists from the entry into its block until the end of that block. Compilers usually place it on the stack.
- **Dynamic storage.** Memory obtained with `malloc` exists until the program calls `free`, whatever the block in which it was requested.
- **Undefined behaviour.** For some errors the standard places no requirement on the program. It can crash, continue with wrong data or appear to work.
- **Implementation-defined behaviour.** The compiler chooses the result and has to document the choice, as for the size of `int`.

## What is current, outdated or incorrect

Three labels are used in this article:

- **Current**: the statement holds in C23.
- **Outdated**: the statement was right for an earlier version of C or of the compiler, and a later one changed it.
- **Incorrect**: the statement does not hold in any version, C11 included.

The table below gives the verdict for each point, with the section that explains it.

| Topic | Lecture statement | Status | Today |
|---|---|---|---|
| [Latest standard](#the-versions-of-the-standard) | C11, with no successor planned | Outdated | C17, then C23 |
| [Macros](#macros-and-inline-functions) | Faster than inline functions | Outdated | Same speed, and less safe |
| [Booleans](#booleans-and-integers) | `<stdbool.h>` is needed | Outdated | Keywords in C23 |
| [Signed integers](#booleans-and-integers) | Shown in two's complement | Current | The only representation since C23 |
| [Empty parameter list](#functions-without-parameters) | `f()` says nothing about parameters | Outdated | Same as `f(void)` |
| [`const` and constants](#constants) | A `const` variable is not a constant expression | Current | `constexpr` added in C23 |
| [Null pointer](#null-pointers) | Dereferencing it always crashes | Incorrect | Undefined behaviour |
| [Incompatible pointers](#incompatible-pointers) | The code compiles | Outdated | Error since GCC 14, warning in Clang 21 |
| [`realloc(p, 0)`](#allocate-resize-and-free) | Equivalent to `free(p)` | Outdated | Undefined in C23 |
| [`alloca`](#allocation-on-the-stack) | Freed at the end of the block | Incorrect | Freed when the function returns |
| [Padding](#structures-and-padding) | Follows the processor word | Incorrect | Follows member alignment |
| [Enumerations](#enumerations) | Restrict a variable to the listed values | Incorrect | Any value of the type |
| [Tagged unions](#unions) | Store the active type next to the union | Current | Unchanged |

## The language and its preprocessor

### The versions of the standard

The lecture gives C11 as the latest standard and mentions no project for C17. This is **outdated**. C17 had been published in 2018, a year before the course was given.

| Version | ISO reference | `__STDC_VERSION__` | Content |
|---|---|---|---|
| C11 | ISO/IEC 9899:2011 | `201112L` | Threads, atomics, `_Generic`, anonymous structures and unions |
| C17 | ISO/IEC 9899:2018 | `201710L` | Corrections and clarifications only |
| C23 | ISO/IEC 9899:2024 | `202311L` | New keywords, `constexpr`, `nullptr`, `typeof`, `#embed`, attributes |

The macro is spelled `__STDC_VERSION__`. The course writes `__STDC__VERSION__`, which is not defined, and an undefined name in `#if` silently counts as 0.

The default version depends on the compiler. GCC 15 changed its default from `gnu17` to `gnu23`, so the same command can apply different rules on two machines. Giving `-std=` explicitly in the build avoids the surprise.

### Macros and inline functions

Two preprocessor rules in the lecture are **current**: parenthesise the parameters of a macro, and wrap several statements in `do { … } while (0)`.

The comparison with inline functions is **outdated**. The course calls a macro faster and more generic. It is more generic, but it evaluates its arguments more than once. With this macro, `i` starting at 0 and `j` at 2:

```c
#define MIN(a, b) ((a) < (b) ? (a) : (b))
int m = MIN(i++, j++);   // the smaller argument is evaluated twice
```

The run gives `m` equal to 1 and `i` equal to 2, instead of 0 and 1. An inline function evaluates each argument once and gives the expected values. Speed is no longer an argument for the macro: at `-O2`, GCC compiles both versions to four equivalent instructions.

A macro does accept several types, which one C function cannot. `_Generic`, introduced in C11, covers this case by selecting a function from the type of an expression:

```c
static inline int    min_int(int a, int b)          { return a < b ? a : b; }
static inline double min_double(double a, double b) { return a < b ? a : b; }
#define MIN(a, b) _Generic((a) + (b), int: min_int, double: min_double)(a, b)
```

The expression `(a) + (b)` only gives the common type and is not executed, so each argument is evaluated once, in the call. A type that is not listed, such as `long`, is a compilation error.

### Functions without parameters

In C11, `int f()` declares a function whose parameters are unknown, so the compiler accepts `f(42)`. The lecture's advice to write `int f(void)` was therefore important. The reason is **outdated** in C23, where an empty list means "no parameter", as in C++. GCC accepts the call with an argument in C17 mode and rejects it in C23 mode. Writing `(void)` is still useful in code that also has to build with an older standard.

## Types and operators

### Booleans and integers

Three points changed with C23:

- **Booleans.** `bool`, `true` and `false` are keywords. The header `<stdbool.h>` is needed only for earlier versions.
- **Signed integers.** Two's complement is the only representation left. This fixes how a value is stored, not the result of an operation that leaves the range: signed overflow remains undefined behaviour.
- **Checked arithmetic.** A new header provides an addition, a subtraction and a multiplication that report an overflow instead of ignoring it. The result goes to the first argument, and the macro returns true if an overflow occurred.

```c
#include <stdckdint.h>
size_t bytes;
if (ckd_mul(&bytes, count, sizeof(int))) return NULL;   // overflow detected
```

The order of the integer types given in the lecture, from `short` to `long long`, is **current**. The standard sets minimum ranges, and the real sizes depend on the platform. Code that needs an exact width uses types such as `int32_t`, and prints or reads them with the matching format macros, such as `PRId32`.

### Constants

The statement that a `const` variable is not a constant expression in C is **current**. A `case` label that uses one is rejected by GCC with `case label does not reduce to an integer constant` when `-pedantic-errors` is active. At `-O2` without that option GCC accepts it in silence, so the error can appear only on another compiler or in a debug build. C++ accepts it, which often surprises programmers who move from one language to the other.

C11 offers a macro or an enumeration constant instead. C23 adds a direct solution:

```c
constexpr int max_items = 32;   // C23: usable as a case label or an array size
```

In C, `constexpr` applies to objects only, not to functions.

### Evaluation order

A side effect is a change of state, such as the modification of a variable. The course explains expressions such as `a = a++` with *sequence points*, the places where all earlier side effects are complete. The conclusion is **current**: the expression modifies `a` twice without an order between the two, so the behaviour is undefined in C. The vocabulary changed in C11, which speaks of side effects that are *sequenced* or *unsequenced*.

C++ now differs from C on this point. Since C++17 the right side of an assignment is evaluated before the left side, so `a = a++` is defined there and leaves `a` unchanged. A program should not depend on it in either language.

## Pointers

### What still holds

The core of the pointer chapter is **current**:

- An array used in an expression is converted to a pointer to its first element, and `t[i]` means `*(t + i)`.
- `const int *p` protects the value, and `int *const p` protects the pointer.
- Pointer arithmetic is valid inside one array and up to one position past its end.
- A `void *` converts to any object pointer without a cast.

Two consequences are worth adding. `sizeof` applied to an array parameter gives the size of a pointer, so the length has to be passed separately. The result of `malloc`, which the course converts with `(int*)`, needs no conversion in C, although C++ requires one.

### Null pointers

The course presents the dereference of a null pointer as a certain crash. This is **incorrect**. The standard makes it undefined behaviour, and a segmentation fault is only the most frequent result on a desktop system.

The difference matters because the compiler may assume that the error never happens:

```c
int read_first(int *p) {
    int v = *p;          // p is assumed to be valid from here on
    if (!p) return -1;   // this check can be removed
    return v;
}
```

At `-O2`, GCC 15 compiles this function to a single load and a return. The check has disappeared from the program. A pointer therefore has to be tested *before* its first use.

C23 adds the constant `nullptr`, which has its own type. `NULL` can be defined as the integer 0, which causes trouble in functions with a variable number of arguments: an `int` is passed where the function reads a pointer, and the two can differ in size. `NULL` remains valid.

### Incompatible pointers

One example assigns an array to a pointer whose dimension does not match, `int a[m][n], (*p)[m]; p = a;`, and says that the code compiles without a check. This is **outdated** for constant dimensions. Since GCC 14, released in 2024, several old warnings are errors by default:

- the conversion between incompatible pointer types;
- the conversion between an integer and a pointer without a cast;
- the call of a function that was never declared;
- a declaration without a type, taken as `int`.

These constructs were already invalid in C99 or before. The compiler accepted them for compatibility with old programs. Clang 21 is more tolerant on the first point: an incompatible pointer is a warning unless `-pedantic-errors` is used. It rejects the integer conversion and the undeclared function, as GCC does.

### Two-dimensional arrays

To pass a two-dimensional array of any size, the course converts it to `int *` or builds an array of pointers. A third form is simpler: the parameter `int t[n][p]`, whose dimensions come from earlier parameters. It uses a *variable length array* type, whose size is known only at run time. C11 made the whole feature optional, and C23 separates two cases:

```c
void print(int n, int p, int t[n][p]);   // parameter: every C23 compiler supports it
int local[n][p];                         // local array: still optional
```

A local array whose size comes from user input should be avoided, since nothing reports that the stack is too small. `malloc` can fail visibly.

## Dynamic memory

### Allocate, resize and free

The sequence taught in the lecture is **current**: request the memory, test the result, use it, free it once. The life of a block is shown below.

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Allocated: malloc or calloc succeeds
    Allocated --> Allocated: realloc succeeds, use the new pointer
    Allocated --> Freed: free
    Allocated --> Leaked: last pointer lost
    Freed --> Undefined: use or second free
    Freed --> [*]
```

Two special cases need precision:

- **`malloc(0)`** may return a null pointer or a pointer that cannot be dereferenced. A null result there does not mean that memory is exhausted.
- **`realloc(p, 0)`** is described as an equivalent of `free(p)`. This is **outdated**. C11 already left the result to each implementation, some of which kept the block, and C23 made the call undefined behaviour. The portable way to release memory is `free`.

The usual mistake with `realloc` is to assign the result to the only pointer. If the call fails, the old block still exists but its address is lost. A temporary pointer solves the problem, and a test before the multiplication by the element size prevents an overflow:

```c
static int grow(int **data, size_t *capacity) {
    const size_t wanted = *capacity ? *capacity * 2 : 8;   // a valid block is far below SIZE_MAX / 2
    if (wanted > SIZE_MAX / sizeof **data) return -1;
    int *bigger = realloc(*data, wanted * sizeof **data);
    if (!bigger) return -1;        // *data is still valid and still owned
    *data = bigger;
    *capacity = wanted;
    return 0;
}
```

`calloc(n, size)` performs the multiplication itself, and C23 requires a null pointer when the product overflows. The test with glibc confirms it.

### Allocation on the stack

The course says that memory obtained with `alloca` is freed at the end of the block. This is **incorrect**: it is freed when the *function* returns. In a loop the blocks add up. The test program calls `alloca` 1,000 times in a loop body, and the stack grows by about one megabyte before the function returns.

`alloca` is not part of the C standard and has no way to report a failure. A fixed-size buffer or `malloc` is preferable.

### Returning an address

Returning the address of a local variable is an error in every version, as the lecture says. GCC warns only when the case is simple. If the address first goes through a pointer variable, `-Wall` alone reports nothing without optimisation. No tool replaces the rule, but two of them find many other memory errors at run time:

- **AddressSanitizer** (`-fsanitize=address`) reports out-of-bounds accesses and uses after `free`.
- **Valgrind** runs the unmodified program and reports invalid accesses and leaks.

## Structures, unions and enumerations

### Structures and padding

The rules on `struct` are **current**: assignment copies all members, `==` is not available, and a structure is passed by value unless a pointer is used. Designated initialisers (`{.day = 1}`) date from C99. C++ accepts them since C++20 with a restriction: they have to follow the declaration order, and GCC rejects the C++ version otherwise. Clang 21 only warns by default.

The explanation of padding needs a correction. The course links it to the size of the processor word. In fact the compiler aligns each member according to the member's own type, then pads the end so that the next element of an array is aligned as well.

```c
struct Bad  { char a; double x; char b; };   // 24 bytes: 1 + 7 + 8 + 1 + 7
struct Good { double x; char a; char b; };   // 16 bytes: 8 + 1 + 1 + 6
```

These sizes apply to x86-64 Linux, where `double` is aligned on 8 bytes. On the same 64-bit machine, a structure with a `char`, a `short` and a `char` takes 6 bytes and is aligned on 2, which the processor word does not explain. Ordering the members from the largest to the smallest is a simple way to reduce the padding. The content of padding bytes is unspecified, so `memcmp` cannot compare two structures, and copying a whole structure to a file or a network can disclose old memory content.

### Unions

A union holds one member at a time, and the program has to remember which one. The tagged union shown in the lecture is **current**. Anonymous members, standard since C11, make it shorter:

```c
struct Number {
    enum { INT_KIND, DOUBLE_KIND } kind;
    union { int i; double d; };
};
```

C and C++ differ on one use. Reading a member other than the last one written reinterprets the bytes in C, while it is in general undefined behaviour in C++. C++ has dedicated tools: `std::variant` for a tagged union since C++17, and `std::bit_cast` for reinterpreting bytes since C++20.

### Enumerations

The course describes an enumeration as a good way to restrict a variable to the listed values, and shows elsewhere that another value can be assigned. The restriction is **incorrect** in C. The constants are integers, and an enumeration variable accepts any value of its underlying type. `enum Day d = 42;` compiles without any message, even with `-Wall -Wextra`. A value that comes from outside has to be checked before a `switch`.

C23 lets the program choose the underlying type, as in C++11:

```c
enum Colour : unsigned char { RED, GREEN, BLUE };   // C23
```

In C++, `enum class` prevents implicit conversions and keeps the names inside the enumeration.

## Conclusion

Most of a C11 course is still valid for C23. The corrections concern a few statements that were too strong, and the updates concern constructs that the standard or the compilers no longer tolerate.

- **Current.** The macro rules, pointer arithmetic, the allocation sequence, structures and tagged unions have not changed.
- **Outdated.** C11 is no longer the latest version, `bool` is a keyword, `f()` takes no parameter, `realloc(p, 0)` is undefined and incompatible pointers stop the build with GCC.
- **Incorrect.** A null dereference is not a guaranteed crash, `alloca` lasts until the function returns, padding does not depend on the processor word, and an enumeration restricts nothing.
- **In practice.** Fix the version with `-std=`, compile with `-Wall -Wextra`, and run the tests with AddressSanitizer.

The diagram groups the points by status.

```mermaid
flowchart TD
    course["C11 course read in C23"] --> cur["Current"]
    course --> out["Outdated"]
    course --> inc["Incorrect"]
    cur --> c1["Macro rules,<br/>pointer arithmetic,<br/>tagged unions"]
    out --> o1["Language: bool keyword,<br/>empty parameter list,<br/>zero-size realloc"]
    out --> o2["GCC 14 and later:<br/>incompatible pointers<br/>are errors"]
    inc --> i1["Null dereference<br/>always crashes"]
    inc --> i2["alloca freed<br/>at the end of the block"]
    inc --> i3["enum restricts<br/>the values"]
```

![Mindmap of C from C11 to C23 covering the preprocessor, types, pointers, dynamic memory, compound types and the corrected statements]({{site.url_complet}}/assets/article/programmation/c-cpp/2026-12-29-c-types-pointers-memory-c11-to-c23-mindmap.png)

## Annex

### Key Terms

The terms below come back in several sections of the article.

| Term | Definition |
|------|------------|
| **Translation unit** | One source file after preprocessing, with all its included headers. |
| **Constant expression** | An expression the compiler can evaluate, required for a `case` label for example. |
| **Side effect** | A change of state caused by an expression, such as the modification of a variable. |
| **Array decay** | The conversion of an array to a pointer to its first element. |
| **Dangling pointer** | A pointer to an object that no longer exists. |
| **Memory leak** | Allocated memory that the program can no longer reach and therefore cannot free. |
| **Alignment** | The multiple of bytes on which the address of an object of a given type has to fall. |
| **Padding** | The unused bytes a compiler adds between or after members to respect alignment. |
| **Tagged union** | A union stored with a value that tells which member is active. |
| **Underlying type** | The integer type that represents an enumeration. |

### Timeline

Events up to 29 December 2026.

| Date | Event | Why it matters here | Source |
|------|-------|---------------------|--------|
| 7 May 2024 | GCC 14.1 is released | Implicit declarations and incompatible pointers become errors | [GCC releases](https://gcc.gnu.org/releases.html), [GCC 14 porting guide](https://gcc.gnu.org/gcc-14/porting_to.html) |
| 31 October 2024 | C23 is published as ISO/IEC 9899:2024 | It replaces C17 | [Wikipedia](https://en.wikipedia.org/wiki/C23_(C_standard_revision)) |
| 25 April 2025 | GCC 15.1 is released | C23 becomes the default for C | [GCC releases](https://gcc.gnu.org/releases.html), [GCC 15 porting guide](https://gcc.gnu.org/gcc-15/porting_to.html) |
| 25 October 2026 | The working draft N3998 of the next version is listed | Work on the version called "C2y" continues | [WG14 document log](https://www.open-std.org/jtc1/sc22/wg14/www/wg14_document_log.htm) |

## Frequently Asked Questions

**Q: A program built without errors in 2020 and no longer compiles with a recent GCC. What are the likely causes?**

- Since GCC 14, implicit function declarations and incompatible pointer conversions are errors.
- Since GCC 15, the default is C23, where `f()` means `f(void)` and `bool` is a keyword that the program can no longer define.

Adding `-std=gnu17` identifies the second group, but the errors of the first group point to real defects in the source.

**Q: Why does `p = realloc(p, n)` leak memory when it fails?**

On failure `realloc` returns a null pointer and leaves the old block allocated. The assignment replaces the only copy of the old address with null, so the block can no longer be freed. The result has to go into a temporary pointer that is tested first.

**Q: Why can a compiler remove a null check?**

The check comes after a dereference of the same pointer. A null pointer at that point would already have caused undefined behaviour, so the compiler may assume that the pointer is valid, and the condition is then always false. Moving the check before the first use solves the problem.

**Q: How large is a structure with a `char`, a `double` and a `char`, and how can it be reduced?**

On x86-64 Linux it takes 24 bytes: seven bytes of padding before the `double` and seven at the end. Placing the `double` first gives 16 bytes, since both `char` members then share the last group of eight.

**Q: What is the difference between a `const` variable and a `constexpr` object in C23?**

A `const` variable cannot be modified through its name, but its value may be known only at run time. A `constexpr` object has a value fixed at compilation, so it can be used as a `case` label or as the size of an ordinary array.

**Q: An enumeration value is read from a file. Is a `switch` with one case per constant sufficient?**

No. The variable can hold any value of the underlying type, so the `switch` may match no case. The value has to be validated, or the `switch` needs a `default` branch that handles the error.

## Gaps

These points rest on general knowledge, or could not be confirmed from the sources that were read.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The published C standards are sold by ISO and were not read. | The clauses come from drafts, which can differ in details from the final text. | ISO/IEC 9899:2024, compared with N3220. |
| The history of `realloc(p, 0)` before C11 was not read. | The label "outdated" assumes that an earlier version defined the call as a release. | ISO/IEC 9899:1990. |
| Valgrind was not installed on the test machine. | The advice on Valgrind was not tested. | A run of the test programs with Valgrind. |
| The sizes and the `alloca` figure were measured on x86-64 Linux only. | Alignment rules differ between platforms. | The ABI document of the target platform. |

## References

### Source lectures

- *INF2, Chapitre 10 - Introduction au C*, APB, HEIG-VD, April 2019 (source lecture)
- *INF2, Chapitre 11 - Pointeurs*, APB, HEIG-VD, May 2020 (source lecture)
- *INF2, Chapitre 12 - Les types composés en C et C++*, APB, HEIG-VD, May 2020 (source lecture)

### Standards

- [N3220, working draft of ISO/IEC 9899:2024 (C23)](https://www.open-std.org/jtc1/sc22/wg14/www/docs/n3220.pdf), WG14 — 2024-02-22, accessed 2026-12-29
- [N1570, committee draft of C11](https://www.open-std.org/jtc1/sc22/wg14/www/docs/n1570.pdf), WG14 — 2011-04-12, accessed 2026-12-29
- [N2464, Zero-size Reallocations are Undefined Behavior](https://www.open-std.org/jtc1/sc22/wg14/www/docs/n2464.pdf), Robert C. Seacord, WG14 — 2019-10-25, accessed 2026-12-29
- [N3998, C2y working draft](https://www.open-std.org/jtc1/sc22/wg14/www/docs/n3998.pdf), WG14 — 2026-10-25, accessed 2026-12-29
- [WG14 document log](https://www.open-std.org/jtc1/sc22/wg14/www/wg14_document_log.htm), WG14 — undated, accessed 2026-12-29
- [C++ working draft, "Assignment and compound assignment operators"](https://eel.is/c++draft/expr.assign) — undated, accessed 2026-12-29
- [C23](https://en.wikipedia.org/wiki/C23_(C_standard_revision)), Wikipedia — 2026-11-02, accessed 2026-12-29

### Compiler and library documentation

- [Porting to GCC 14](https://gcc.gnu.org/gcc-14/porting_to.html), GCC — 2026-07-21, accessed 2026-12-29
- [Porting to GCC 15](https://gcc.gnu.org/gcc-15/porting_to.html), GCC — 2026-08-09, accessed 2026-12-29
- [GCC Releases](https://gcc.gnu.org/releases.html), GCC — 2026-09-11, accessed 2026-12-29
- [alloca(3)](https://man7.org/linux/man-pages/man3/alloca.3.html), Linux man-pages — 2025-10-29, accessed 2026-12-29

### Test programs

- [Programs and expected results for this article](https://github.com/rya-sge/access-denied/tree/main/verification/c-types-pointers-memory-c11-to-c23), run with GCC 15.2 on 2026-12-29

### Related articles

- [C++ Classes, Templates and Exceptions - What Changed Since C++14]({{site.url_complet}}/2026/12/29/cpp-classes-templates-exceptions-since-cpp14/)
- [C Strings and Files - Reading Input Safely in C23]({{site.url_complet}}/2026/12/29/c-strings-files-safe-input-output/)
- [Vulnérabilités avec le langage C]({{site.url_complet}}/2021/06/22/vulnerabilite-langage-c/)
- [Analyse de programmes avec GCC et GDB]({{site.url_complet}}/2021/05/18/analyse-programme-gcc-gdb/)
