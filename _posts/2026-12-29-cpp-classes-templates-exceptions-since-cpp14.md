---
layout: post
title: "C++ Classes, Templates and Exceptions - What Changed Since C++14"
date:   2026-12-29
lang: en
locale: en-GB
categories: programmation
tags: c++ template exceptions concepts gcc généricité
series: c-cpp-foundations
description: "A C++14 course on classes, templates and exceptions checked against C++23: which rules still hold, which are outdated, and which were wrong from the start."
image: /assets/article/programmation/c-cpp/2026-12-29-cpp-classes-templates-exceptions-since-cpp14-mindmap.png
isMath: false
isMermaid: true
---

Much C++ teaching material was written for C++11 or C++14, and most of it still compiles. The difficulty for a reader is to know which parts are still the recommended form, which ones a later standard replaced, and which ones were never right. This article answers that question for three subjects: classes and operator overloading, templates, and exceptions.

It follows three lecture chapters from 2019 and 2020 and checks their statements against C++23, the current ISO standard, and against a compiler. The examples said to compile or to fail were run with GCC 15.2, and the [programs](https://github.com/rya-sge/access-denied/tree/main/verification/cpp-classes-templates-exceptions-since-cpp14) are available with their expected results.

> **Source and currency note.** This article is based on three HEIG-VD lectures of the INF2 course: *Chapitre 7 - Les classes en C++* (ETG and OC, February 2020), *Chapitre 8 - Généricité* (OC, March 2020) and *Chapitre 9 - Exceptions* (OC, March 2019). They target C++14, with a few remarks on C++17.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes that you can read a small C++ program with functions, references and `std::vector`. It also relies on these mechanisms:

- **Overload resolution.** When several functions share a name, the compiler collects the candidates and picks the best match for the argument types. Operators follow the same process.
- **Stack unwinding.** When an exception leaves a block, the local objects of that block are destroyed before the search for a handler continues in the caller.
- **RAII.** A class acquires a resource in its constructor and releases it in its destructor, so that unwinding frees the resource automatically.
- **Copy and move.** A copy duplicates the resources of an object. A move transfers them and leaves the source in a valid but unspecified state.
- **Template instantiation.** A template is a pattern. The compiler generates code from it only when it is used, or explicitly instantiated, with concrete arguments.
- **Template specialisation.** A separate definition of a template for given arguments. It is partial when some arguments stay open.
- **Undefined behaviour.** For some errors the standard places no requirement on the program, so the result can differ between compilers or optimisation levels.

## What is current, outdated or incorrect

Three labels are used in this article:

- **Current**: the statement holds in C++23 and is still the usual way to write the code.
- **Outdated**: the statement was right when it was first taught, and a later standard or the current guidelines replaced it.
- **Incorrect**: the statement does not hold in any version of the language, C++14 included.

The table below gives the verdict for each point, with the section that explains it.

| Topic | Lecture statement | Status | Today |
|---|---|---|---|
| [Encapsulation](#classes-what-still-holds) | Private data, public member functions | Current | Unchanged |
| [Default member values](#default-values-and-constructors) | The in-class initialiser is ranked last | Outdated | Preferred when the default is a constant value |
| [Static data members](#static-data-members) | Not zero-initialised by default | Incorrect | They are zero-initialised |
| [Static data members](#static-data-members) | Must be defined outside the class | Outdated | `inline static` since C++17 |
| [Operator lookup](#member-or-non-member-operators) | Member functions are tried first | Incorrect | One common candidate set |
| [Compound assignment](#member-or-non-member-operators) | `+=` must be a member | Incorrect | Only `=`, `[]`, `()` and `->` in C++14 |
| [Comparisons](#comparison-operators) | Write six operators | Outdated | `<=>` and `==` since C++20 |
| [Class template arguments](#class-template-argument-deduction) | Never deduced | Outdated | Deduced since C++17 |
| [Template contracts](#concepts-replace-the-implicit-contract) | Requirements cannot be stated in code | Outdated | Concepts since C++20 |
| [Metaprogramming](#compile-time-computation) | Recursive templates | Outdated | `constexpr` functions |
| [Catch by reference](#throw-by-value-catch-by-reference) | The handler still receives a copy | Incorrect | No extra copy |
| [Virtual functions](#throw-by-value-catch-by-reference) | A derived class must implement them | Incorrect | Only pure virtual ones |
| [`throw(A, B)`](#exception-specifications) | Deprecated | Outdated | Removed in C++17 |
| [Exception safety](#exception-safety-guarantees) | Four levels of guarantee | Current | Unchanged |
| [`std::exit`](#ending-the-program) | Destroys automatic objects | Incorrect | Leaves them undestroyed |

## Classes

### Classes: what still holds

Most of the class chapter is **current**. Members are private by default, a member function that does not modify the object is declared `const`, access control works per class and not per object, and a header is protected by an include guard.

The rules for constructors are also unchanged. The compiler adds a default constructor only when the class declares no constructor at all, `= default` brings it back, and `= delete` forbids it. The pitfall of `Rectangle r();`, which declares a function and not an object, still exists, and `Rectangle r{};` still avoids it.

One term needs a correction. The lecture calls the style that object orientation replaces "functional programming". A program organised as functions around global data is **procedural**. Functional programming is a different paradigm, built on functions without side effects.

### Default values and constructors

The lecture compares three ways to give a member a default value and ranks the in-class initialiser last, because it puts a number in the header. That ranking is **outdated**. The [C++ Core Guidelines](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines) now recommend it for constant values (rule C.48), since every constructor then shares the same default and none can forget it.

```cpp
class Rectangle {
public:
    Rectangle() = default;
    explicit Rectangle(double side) : width_(side), height_(side) {}
    Rectangle(double width, double height) : width_(width), height_(height) {}
    double area() const { return width_ * height_; }
private:
    double width_ = 0.0;
    double height_ = 0.0;
};
```

The keyword `explicit` is missing from the chapter on classes. Without it, a constructor that takes one argument is also an implicit conversion, so a function expecting a `Rectangle` accepts the number `2.0`. The Core Guidelines ask for `explicit` by default on such constructors (rule C.46).

The advice to prefer the member initialiser list over assignments in the constructor body is **current**. The explanation given for it is too narrow: the list does not always call the copy constructor of the member. It calls whichever constructor matches the arguments.

### Static data members

Two statements about static data members need an update.

The first one is **incorrect**: the course warns that there is no default initialisation to zero. A variable with static storage duration that has no constant initial value is zero-initialised before the program starts, and static members are included. The test program defines `int V::n;` without a value and prints 0.

The second one is **outdated**: the course requires a definition outside the class, in the `.cpp` file. Since C++17 a static member can be declared `inline` and initialised in the class, even when the header is included in many files.

```cpp
struct Counter {
    inline static int instances = 0;        // C++17: no definition elsewhere
    static constexpr int max_instances = 8; // implicitly inline since C++17
};
```

### Member or non-member operators

According to the lecture, the compiler that meets `a + b` first looks for a member `operator+`, and looks for a non-member function only if there is none. This is **incorrect**. Member and non-member candidates enter the same overload set, together with the built-in ones, and the best match wins.

```cpp
struct A { void operator+(long) const { std::puts("member(long)"); } };
void operator+(const A&, int) { std::puts("non-member(int)"); }
// a + 1 prints "non-member(int)": the exact match beats the conversion to long
```

The course also states that a compound assignment such as `+=` has to be a member function. In C++14 that rule covered four operators only: simple assignment, subscript, call and arrow. The test program confirms it: a non-member `operator+=` compiles, and a non-member `operator=` is rejected.

Writing `+=` as a member remains a common convention, and the canonical form shown in the lecture is **current**:

```cpp
class CVector {
public:
    CVector(double x, double y) : x_(x), y_(y) {}
    CVector& operator+=(const CVector& rhs) { x_ += rhs.x_; y_ += rhs.y_; return *this; }
    friend CVector operator+(CVector lhs, const CVector& rhs) { lhs += rhs; return lhs; }
private:
    double x_, y_;
};
```

The left operand is taken by value because the sum needs a new object anyway. The function is a non-member so that both operands can be converted in the same way. With a class `Fraction` that converts from `int`, `1 + f` compiles with a non-member `operator+` and fails with a member one, because no user-defined conversion applies to the left operand of a member.

### Comparison operators

The lecture writes `<` and `==`, then derives the four other operators from them. The code still works, but the method is **outdated** since C++20. A defaulted three-way comparison gives all six:

```cpp
#include <compare>
struct Date {
    int year, month, day;
    auto operator<=>(const Date&) const = default;   // <, <=, >, >=, == and !=
};
```

Members are compared in declaration order, which is why `year` comes first here. A class whose order is not member by member still writes `<=>` by hand. It then also has to declare `==`, defaulted or not, since only a defaulted `<=>` provides it, and the compiler rewrites the other expressions in terms of these two.

### Copy, move and the destructor

The list of six special member functions is **current**, and so is the condition for the implicit move operations: they exist only if the class declares no destructor, no copy operation and no other move operation.

That condition has a practical consequence. A class that declares an empty destructor loses its implicit move, and `std::move` on it silently makes a copy:

```cpp
struct WithoutDtor { Tracer t; };                 // Tracer prints what happens to it
struct WithDtor    { Tracer t; ~WithDtor() {} };

WithoutDtor a; auto a2 = std::move(a);            // prints "moved"
WithDtor b;    auto b2 = std::move(b);            // prints "copied"
```

An implicit copy in a class that declares a destructor has also been deprecated since C++11.

Two rules follow, both in the Core Guidelines:

- **Rule of zero (C.20).** Hold resources in members that manage themselves, such as `std::vector`, `std::string` or `std::unique_ptr`, and declare none of the special functions.
- **Rule of five (C.21).** A class that has to declare one of the copy, move or destructor functions declares or deletes all of them.

The lecture advises writing a deep copy when a member is a pointer. That is still correct for an owning raw pointer, but the usual answer today is to have no owning raw pointer.

## Templates

### What still holds

The instantiation model is **current**. A template definition generates no code by itself, the definition normally lives in the header, and `extern template` avoids repeated instantiations. Function templates still have no partial specialisation, while class templates do.

Deduction for functions also works as described. The types must be deduced exactly, so `f(1, 1.5)` fails for `template <typename T> void f(T, T)`. A return type that appears in no parameter has to be given explicitly.

The Core Guidelines add one recommendation: overload a function template instead of specialising it (rule T.144), because specialisations do not take part in overload resolution.

### Class template argument deduction

The statement that class template arguments are never deduced is **outdated**. The lecture's own conclusion hints at it with the remark "< C++17". This line fails with `-std=c++14` and compiles with `-std=c++17`:

```cpp
template <typename T> struct Point { Point(T x, T y); };
Point p(1, 2);                // Point<int>, deduced from the constructor
std::vector values{1, 2, 3};  // std::vector<int>
```

### Smaller syntax changes

The constant π, written in the lecture as a variable template or taken from Boost, is available as `std::numbers::pi_v<T>` since C++20. Several restrictions mentioned in the course were lifted one by one:

| Restriction in the lecture | Status | Since |
|---|---|---|
| `class` is mandatory in a template template parameter | Outdated | `typename` accepted in C++17 |
| `typename` is needed before `vector<T>::reverse_iterator` in an alias | Outdated | Optional there in C++20 |
| A non-type parameter is an integer, enumeration, pointer or reference | Outdated | Floating-point and some class types in C++20 |
| `export` no longer has a use | Outdated | Reused for modules in C++20 |

### Concepts replace the implicit contract

A template such as `square` works only for types that have a `*` operator. In C++14 this requirement is an **implicit contract**: nothing in the declaration states it, and a mistake is reported inside the template or, for a standard container, deep inside a library header. The lecture regrets that C++ has no way to express the contract and notes that concepts were abandoned in 2009.

This is the most **outdated** part of the chapter. Concepts became part of C++20. A concept is a named requirement checked at the call:

```cpp
template <typename T>
concept Multipliable = requires(T a) { a * a; };

template <Multipliable T>
auto square(T a) { return a * a; }

square(5);        // 25
square("Hello");  // error: no matching function for call to 'square(const char [6])'
```

The next diagram compares where the compiler reports the same mistake with and without a concept.

```mermaid
flowchart TD
    call["Call with a wrong type:<br/>square of a string literal"] --> q{"Is the requirement<br/>written as a concept?"}
    q -->|"No: C++14 style"| inst["The template is instantiated"]
    inst --> body["Error inside the template body<br/>or inside a library header"]
    q -->|"Yes: since C++20"| check["The constraint is checked<br/>before instantiation"]
    check --> site["Error at the call,<br/>naming the unmet requirement"]
```

The standard library follows the same approach. The lecture shows that `std::sort` on a `std::list` produces a long error, because the list has no random access iterator. With `std::ranges::sort` the same mistake is reported as a call that matches no function, followed by the constraint that is not satisfied. A list is still sorted with its own member function, `li.sort()`.

### Compile-time computation

The factorial written as a recursive class template is **outdated** as a technique for computing values. The replacement was already available when the lecture was written: since C++14 an ordinary function with a loop can be evaluated at compile time:

```cpp
constexpr unsigned long long factorial(unsigned n) {
    unsigned long long r = 1;
    for (unsigned i = 2; i <= n; ++i) r *= i;
    return r;
}
static_assert(factorial(10) == 3628800);   // the message is optional since C++17
```

The same function also works at run time. When a call must never happen at run time, C++20 offers `consteval`. Template metaprogramming remains in use for computing *types*, and the Core Guidelines advise it only when nothing simpler works (rule T.120).

## Exceptions

### Throw by value, catch by reference

The basic mechanism is **current**: `throw` interrupts the function, unwinding destroys the local objects, and the first matching handler runs. The order of the handlers matters, so a derived type comes before its base and `catch (...)` comes last.

The path of an exception through the calls is shown below.

```mermaid
flowchart TD
    t["throw expression:<br/>the exception object is created"] --> h{"Does an enclosing try block,<br/>here or in a caller,<br/>have a matching handler?"}
    h -->|"Yes"| u["Unwind: destroy the automatic<br/>objects up to that try block"]
    u --> c["Run the first<br/>matching handler"]
    h -->|"No"| term["std::terminate"]
```

Without a matching handler, the standard lets the implementation choose whether the stack is unwound before `std::terminate`. In the test with GCC, the local object is not destroyed. A program that relies on destructors therefore catches its exceptions in `main` at the latest.

The advice to catch by reference is right, but the reason given is **incorrect**. The course says that a handler always receives a copy, even with a reference. In fact the handler's reference is bound to the exception object itself. With a copy constructor that prints a message, `catch (const E& e)` prints nothing and `catch (E e)` prints one `copy`. Catching by value has a second cost: when the handler names a base class, the derived part is sliced off and the message returned by `what()` is lost.

Two more statements need a correction:

- **Conversions.** The course requires the exact type, or a base class of it. The rule for numbers is right: `throw 1` is not caught by `catch (double)`. One case is missing, since some pointer conversions are accepted, so a thrown `Derived*` is caught by `catch (Base*)`.
- **Virtual functions.** The short introduction to inheritance says that a derived class *must* implement the virtual functions of its base. Only a *pure* virtual function (`= 0`) has to be overridden before objects can be created. The other ones are inherited.

Finally, the lecture's example class, a fixed-size stack named `Pile`, throws string literals, against its own advice to throw dedicated types. A handler for `std::exception` does not catch them.

### Exception specifications

A function used to be able to list the exceptions it may throw. The course calls this syntax deprecated, which is **outdated**: it has since been removed.

| Form | C++14 | C++17 | C++20 and C++23 |
|---|---|---|---|
| `void f() throw(A, B);` | Deprecated | Removed | Removed |
| `void f() throw();` | Deprecated | Deprecated | Removed |
| `std::unexpected()` handler | Deprecated | Removed | Removed; name reused in C++23 |
| `void f() noexcept;` | Valid | Valid, part of the type | Valid, part of the type |

GCC 15 rejects `throw(A)` in C++17 mode. It still accepts `throw()` in C++20 mode, even with `-pedantic-errors`, and Clang 21 does the same, so a successful build does not prove that the code follows the standard.

The rules for `noexcept` are **current**. A `noexcept` function that lets an exception escape ends the program through `std::terminate`. Destructors have been `noexcept` by default since C++11, and move operations should be `noexcept` as well: when `std::vector` reallocates, it copies the elements if their move could throw and a copy is possible. A move that failed halfway would leave the old array already modified, and the strong guarantee described below would be lost.

Being "part of the type" means that `void (*)()` and `void (*)() noexcept` are two distinct types since C++17, which templates and `std::is_same` can tell apart. Assigning a function that may throw to a pointer to a `noexcept` function was already forbidden in C++14 ([N4140](https://github.com/cplusplus/draft/blob/250b53ff805d8dcce6873dcef244c402c1bdd85c/papers/n4140.pdf), section 15.4). GCC 15 only rejects it from C++17 on, while Clang 21 rejects it in C++14 mode too.

### Exception safety guarantees

The four levels are **current**:

- **No-throw**: the function never throws.
- **Strong**: if it throws, the program is in the state it had before the call.
- **Basic**: if it throws, the invariants hold and nothing leaks.
- **None**: no promise is made.

The lecture illustrates them with the class `Pile`, which stores its elements in the array `tab` and their number in `size`. The order of two operations decides the guarantee:

```cpp
tab[size++] = value;   // no guarantee: size is incremented even if the assignment throws

tab[size] = value;     // may throw, and size is still unchanged
++size;                // cannot throw
```

The second version gives the strong guarantee if the assignment of an element also gives it.

When the assignment throws, `size` counts an element that was never stored. The run confirms it: the size is 1 after a failed insertion, and 0 when the increment comes after the assignment. The general rule is to perform the operations that can throw first, and to modify the state afterwards.

The lecture's argument for the functions that test whether the stack is empty or full mixes two ideas. They offer the no-throw guarantee because nothing in them can throw, and not because they leave the object unchanged. A function can be `const` and still throw.

For the removal, the course splits the operation into `top()` and `pop()`, as `std::stack` does, because returning a copy could throw after the size had changed. This is still correct. With a type whose move cannot throw, a single function is also safe. It can return a `std::optional` (C++17), which holds either a value or nothing:

```cpp
std::optional<T> pop() noexcept {   // T must be nothrow-movable
    if (size == 0) return std::nullopt;
    return std::move(tab[--size]);
}
```

### Return codes, exceptions or `std::expected`

The lecture presents three ways to report an error before exceptions: a message, a special return value, and a status code with an output parameter. It lists their weaknesses, among them that the caller can ignore the error.

Two later additions change this comparison. The attribute `[[nodiscard]]` (C++17) makes the compiler warn when a result is ignored. The type `std::expected<T, E>` (C++23) holds either a value or an error, so neither a reserved value nor an output parameter is needed:

```cpp
enum class SurfaceError { not_positive, too_large };

[[nodiscard]] std::expected<int, SurfaceError> surface(int length, int width) {
    if (length <= 0 || width <= 0) return std::unexpected(SurfaceError::not_positive);
    const long long s = static_cast<long long>(length) * width;
    if (s > std::numeric_limits<int>::max()) return std::unexpected(SurfaceError::too_large);
    return static_cast<int>(s);
}
```

The caller tests the result, then reads the value or the error:

```cpp
if (auto s = surface(3, 4)) use(*s);
else                        report(s.error());
```

The name `std::unexpected` was freed by the removal of the old handler function and now designates the error side of this type. Exceptions remain suitable when the error is rare and handled far from where it occurs. A returned error suits a failure that the direct caller is expected to handle.

### Ending the program

The course states that `std::exit` calls the destructors of automatic and static objects. This is **incorrect** for automatic objects, and the difference matters for files or locks held by a local variable. The standard says that objects with automatic storage duration are not destroyed by a call to `exit()`.

The test programs have one global object, one local object and one function registered with `atexit`:

| How the program ends | Local object of `main` | Global object | `atexit` functions |
|---|---|---|---|
| `return` from `main` | Destroyed | Destroyed | Called |
| `std::exit(0)` | **Not destroyed** | Destroyed | Called |
| `std::quick_exit(0)` | Not destroyed | Not destroyed | Not called (`at_quick_exit` ones are) |
| `std::_Exit(0)`, `std::abort()` | Not destroyed | Not destroyed | Not called |

A function deep in the program should therefore throw, or return an error up to `main`, instead of calling `std::exit`.

## Conclusion

The object model and the exception mechanism taught for C++14 remain valid in C++23. The changes concern how much code has to be written by hand and how errors are reported.

- **Classes.** Encapsulation, constructors and the canonical operator forms are current. Defaulted comparisons, `inline static` members and the rule of zero remove code.
- **Templates.** The instantiation model is current. Concepts, class template argument deduction and `constexpr` functions replace the implicit contract, the explicit arguments and the recursive templates.
- **Exceptions.** The four guarantees and `noexcept` are current. Dynamic specifications have been removed, and `std::expected` covers errors that the direct caller handles.
- **Corrections.** Static members are zero-initialised, operators share one candidate set, `+=` may be a non-member, a handler's reference makes no copy, and `std::exit` does not destroy local objects.

The diagram summarises what replaces each outdated technique.

```mermaid
flowchart LR
    subgraph old["C++14 course"]
        a1["Six comparison operators"]
        a2["Implicit template contract"]
        a3["Recursive template values"]
        a4["Status code and output parameter"]
        a5["throw(A, B)"]
    end
    subgraph new["Current form"]
        b1["Defaulted three-way comparison, C++20"]
        b2["Concept, C++20"]
        b3["constexpr function, C++14"]
        b4["std::expected, C++23"]
        b5["noexcept or nothing, C++11"]
    end
    a1 --> b1
    a2 --> b2
    a3 --> b3
    a4 --> b4
    a5 --> b5
```

![Mindmap of C++ since C++14 covering classes, templates, exceptions, the corrected statements and the standard versions]({{site.url_complet}}/assets/article/programmation/c-cpp/2026-12-29-cpp-classes-templates-exceptions-since-cpp14-mindmap.png)

## Annex

### Key Terms

The terms below come back in several sections of the article.

| Term | Definition |
|------|------------|
| **Class invariant** | A condition that holds whenever a public member function starts or returns, such as "the size equals the number of stored elements". |
| **Special member functions** | The default constructor, destructor, copy and move constructors, and copy and move assignments, which the compiler can generate. |
| **Overload set** | The candidate functions the compiler compares for one call or one operator expression. |
| **Friend function** | A non-member function that a class allows to access its private members. |
| **Three-way comparison** | The operator `<=>`, whose result says whether the left operand is less than, equal to or greater than the right one. |
| **Class template argument deduction** | The deduction of class template arguments from a constructor call, available since C++17. |
| **Concept** | A named compile-time requirement on template arguments, available since C++20. |
| **Exception object** | The object created by `throw`, to which a handler's reference is bound. |
| **Slicing** | The loss of the derived part of an object when it is copied into a base class object. |
| **Strong guarantee** | The promise that a function that throws leaves the program in the state it had before the call. |

### Timeline

Events up to 29 December 2026.

| Date | Event | Why it matters here | Source |
|------|-------|---------------------|--------|
| October 2024 | C++23 is published as ISO/IEC 14882:2024 | It is the current standard, the reference used in this article | [Standard C++ Foundation](https://isocpp.org/std/the-standard) for the status, [Wikipedia](https://en.wikipedia.org/wiki/C%2B%2B23) for the month |
| 28 March 2026 | The committee completes the technical work on C++26 | The draft contains contracts and reflection | [Trip report, March 2026](https://herbsutter.com/2026/03/29/c26-is-done-trip-report-march-2026-iso-c-standards-meeting-london-croydon-uk/) |
| 30 April 2026 | GCC 16.1 is released with C++20 as its default | Concepts and `<=>` need no flag from this version on | [GCC releases](https://gcc.gnu.org/releases.html), [GCC 16 changes](https://gcc.gnu.org/gcc-16/changes.html) |
| October 2026 | The C++26 approval ballot fails, mainly over contracts | C++26 is not a published standard | [Editors' report N5071](https://github.com/cplusplus/draft/blob/250b53ff805d8dcce6873dcef244c402c1bdd85c/papers/n5071.md) and [trip report, November 2026](https://herbsutter.com/2026/11/21/c26-is-done-again-trip-report-november-2026-iso-c-standards-meeting-buzios-brazil/) for the result, [MARGO](https://www.margo.com/en/blog-en/cpp26-rejected-iso-standard/) for the month |
| 21 November 2026 | The technical work is completed again, with contracts kept | A second ballot was due to start in December 2026 | [Trip report, November 2026](https://herbsutter.com/2026/11/21/c26-is-done-again-trip-report-november-2026-iso-c-standards-meeting-buzios-brazil/), [editors' report N5071](https://github.com/cplusplus/draft/blob/250b53ff805d8dcce6873dcef244c402c1bdd85c/papers/n5071.md) for the ballot |

## Frequently Asked Questions

**Q: Why is a constructor with one argument usually declared `explicit`?**

Without `explicit`, the constructor also defines an implicit conversion. A function that expects a `Rectangle` would accept a plain number and build a square from it, which hides mistakes. With `explicit`, the caller has to write `Rectangle(2.0)`.

**Q: A class has an empty destructor, `~C() {}`. What does it cost?**

It removes the implicit move constructor and move assignment. An expression that looks like a move then calls the copy constructor, and no message is printed. The fix is to remove the line that declares the destructor, so that the compiler generates it. If the destructor is needed, for example to make it virtual, the copy and move operations have to be declared as well.

**Q: What does a concept add if the wrong call failed to compile anyway?**

- The requirement is written in the declaration, where a reader sees it.
- The error is reported at the call and names the unmet requirement.
- Overloads can be selected according to the properties of a type, without the older and harder to read technique called SFINAE.

**Q: Why does `tab[size++] = value` break the exception guarantee, and how is it fixed?**

The index is incremented before the assignment operator of the element runs. If that operator throws, the size has changed but no element was stored, so the class invariant no longer holds. Assigning first and incrementing afterwards restores the strong guarantee, provided the element's own assignment also gives it.

**Q: A function opens a file through a local RAII object and then calls `std::exit(1)` on an error. What happens to the file object?**

Its destructor does not run, because `std::exit` does not unwind the stack. Data held in a buffer that belongs to the object can be lost. Throwing an exception that `main` catches, or returning an error, lets the destructor run.

**Q: Should new code use C++26 contracts to check preconditions?**

C++26 contracts are conditions written in the code, in the declaration of a function for example. Depending on the build, they are checked at run time or ignored. They are unrelated to the implicit template contract described above.

They are not a portable feature yet: GCC 16 implements them, but C++26 had not been published at the end of December 2026 and its contracts are the disputed part. Preconditions can be checked with ordinary code that throws or returns an error, as in the `surface` example.

## Gaps

These points rest on general knowledge, or could not be confirmed from the sources that were read.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The version that deprecated the implicit copy, and those given for `inline static`, `consteval`, `[[nodiscard]]`, `std::numbers` and `export` for modules come from general knowledge. | A wrong version would mislead a reader who has to support an older compiler. | The language and library pages of [cppreference](https://en.cppreference.com/w/cpp). |
| MSVC was not used. | It can accept or reject the non-standard forms differently. GCC 15.2 and Clang 21.1 already differ on two of the programs: the `noexcept` pointer in C++14, and the missing `typename` in C++17, which Clang accepts with a warning. | A run of the same programs with MSVC. |
| `std::abort` was not executed. | The table compares it with cases that were. | The section on [start and termination](https://eel.is/c++draft/support.start.term) in the C++ draft. |
| The C++ references point to the current working draft. Since 2026 it is the draft of C++29 (N5070), so it contains changes made after C++23. | A section can differ from the published C++23 text. | ISO/IEC 14882:2024. |

## References

### Source lectures

- *INF2, Chapitre 7 - Les classes en C++*, ETG and OC, HEIG-VD, February 2020 (source lecture)
- *INF2, Chapitre 8 - Généricité*, OC, HEIG-VD, March 2020 (source lecture)
- *INF2, Chapitre 9 - Exceptions*, OC, HEIG-VD, March 2019 (source lecture)

### Standards and guidelines

- [C++ working draft, "Start and termination"](https://eel.is/c++draft/support.start.term) — undated, accessed 2026-12-29
- [C++ working draft, "Static initialization"](https://eel.is/c++draft/basic.start.static) — undated, accessed 2026-12-29
- [C++ working draft, "Handling an exception"](https://eel.is/c++draft/except.handle) — undated, accessed 2026-12-29
- [C++ working draft, "Overloaded operators"](https://eel.is/c++draft/over.oper) — undated, accessed 2026-12-29
- [C++ working draft, "Operators in expressions"](https://eel.is/c++draft/over.match.oper) — undated, accessed 2026-12-29
- [C++ working draft, "Copy/move constructors"](https://eel.is/c++draft/class.copy.ctor) — undated, accessed 2026-12-29
- [C++ working draft, "Compatibility"](https://eel.is/c++draft/diff) — undated, accessed 2026-12-29
- [C++ Core Guidelines](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines) — 2026-06-14, accessed 2026-12-29
- [The Standard](https://isocpp.org/std/the-standard), Standard C++ Foundation — undated, accessed 2026-12-29

### Status of C++26 and compilers

- [C++26 is done! Trip report: March 2026 ISO C++ standards meeting](https://herbsutter.com/2026/03/29/c26-is-done-trip-report-march-2026-iso-c-standards-meeting-london-croydon-uk/), Herb Sutter — 2026-03-29, accessed 2026-12-29
- [C++26 is done (again)! Trip report: November 2026 ISO C++ standards meeting](https://herbsutter.com/2026/11/21/c26-is-done-again-trip-report-november-2026-iso-c-standards-meeting-buzios-brazil/), Herb Sutter — 2026-11-21, accessed 2026-12-29
- [N4140, working draft of C++14](https://github.com/cplusplus/draft/blob/250b53ff805d8dcce6873dcef244c402c1bdd85c/papers/n4140.pdf), WG21 — 2014-10-07, accessed 2026-12-29
- [N5071, Editors' Report](https://github.com/cplusplus/draft/blob/250b53ff805d8dcce6873dcef244c402c1bdd85c/papers/n5071.md), WG21 — 2026-12-15, accessed 2026-12-29
- [C++26 Rejected: Why Is the Standard Blocked?](https://www.margo.com/en/blog-en/cpp26-rejected-iso-standard/), MARGO — 2026-11-06, accessed 2026-12-29
- [C++23](https://en.wikipedia.org/wiki/C%2B%2B23), Wikipedia — 2026-10-29, accessed 2026-12-29
- [GCC 16 Release Series: Changes](https://gcc.gnu.org/gcc-16/changes.html), GCC — 2026-09-20, accessed 2026-12-29
- [GCC Releases](https://gcc.gnu.org/releases.html), GCC — 2026-09-11, accessed 2026-12-29

### Test programs

- [Programs and expected results for this article](https://github.com/rya-sge/access-denied/tree/main/verification/cpp-classes-templates-exceptions-since-cpp14), run with GCC 15.2 on 2026-12-29

### Related articles

- [C Types, Pointers and Memory - From C11 to C23]({{site.url_complet}}/2026/12/29/c-types-pointers-memory-c11-to-c23/)
- [C Strings and Files - Reading Input Safely in C23]({{site.url_complet}}/2026/12/29/c-strings-files-safe-input-output/)
- [Linear Data Structures - Arrays, Lists, Deques and Heaps in C++]({{site.url_complet}}/2026/12/29/linear-data-structures-arrays-lists-deques-heaps/)
- [Les wrappers de fonctions en C++ avec std::function]({{site.url_complet}}/2021/08/13/cplusplus-wrapper-fonction/)
- [Vulnérabilités avec le langage C]({{site.url_complet}}/2021/06/22/vulnerabilite-langage-c/)
