---
layout: post
title: "C Strings and Files - Reading Input Safely in C23"
date:   2026-12-29
lang: en
locale: en-GB
categories: programmation security
tags: c posix buffer-overflow security
series: c-cpp-foundations
description: "C strings and files reviewed against C23 and POSIX: safe input with fgets and strtol, strncpy traps, exclusive file creation, and what older courses get wrong."
image: /assets/article/programmation/c-cpp/2026-12-29-c-strings-files-safe-input-output-mindmap.png
isMath: false
isMermaid: true
---

A C string is an array of characters that ends with a zero byte. The language does not record its length anywhere, so each function that writes a string relies on the caller to provide enough space. This simple design explains many buffer overflows, and it is why reading a name from the keyboard is harder in C than in most languages.

This article covers strings, conversions and files, with a focus on input that the program does not control. It reviews two lecture chapters against C11, C23 and POSIX.1-2024, and tests their examples with GCC 15.2 ([programs](https://github.com/rya-sge/access-denied/tree/main/verification/c-strings-files-safe-input-output)). Each statement is marked as current, outdated or incorrect.

> **Source and currency note.** This article is based on two HEIG-VD lectures of the INF2 course: *Chapitre 13 - Les chaînes de caractères en C* (APB, May 2020) and *Chapitre 14 - Les fichiers en C* (APB, May 2019). They target C11. The points on `scanf` come from *Chapitre 10 - Introduction au C* (APB, April 2019) and *Chapitre 12 - Les types composés en C et C++* (APB, May 2020).

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes that you know arrays, pointers and functions in C. It also relies on these mechanisms:

- **Null terminator.** The character `'\0'`, a byte with the value zero, marks the end of a string. The array needs one more element than the number of visible characters.
- **Buffer overflow.** A write past the end of an array modifies whatever lies next to it. The behaviour is undefined and can be exploitable.
- **Stream.** The type `FILE *` represents an open file, or the keyboard and the screen through `stdin` and `stdout`.
- **Buffering.** A stream keeps data in memory and transfers it in blocks, so a write may reach the file later than the call.
- **End of file.** `EOF` is a negative value that functions such as `fgetc` and `scanf` return when no more data can be read or when an error occurs.
- **Undefined behaviour.** The standard places no requirement on the program after such an error, so a test that passes proves nothing.

## What is current, outdated or incorrect

Three labels are used in this article:

- **Current**: the statement holds in C23.
- **Outdated**: the statement was right for an earlier version of C or of its library, and a later one changed it. For `gets`, the file modes and `tmpnam`, the change is older than the lectures.
- **Incorrect**: the statement does not hold in any version, C11 included.

The table below gives the verdict for each point, with the section that explains it.

| Topic | Lecture statement | Status | Today |
|---|---|---|---|
| [String literals](#literals-arrays-and-pointers) | Must not be modified | Current | Unchanged |
| [String literals](#literals-arrays-and-pointers) | Their type is `const char *` | Incorrect | `char[N]` in C, `const char[N]` in C++ |
| [`strncpy`](#copying-with-a-limit) | May leave no terminator | Current | `strlcpy` available in POSIX.1-2024 |
| [`gets`](#reading-a-line) | Obsolete | Outdated | Removed in C11 |
| [Discarding input](#reading-a-line) | `while (getchar() != '\n');` | Incorrect | Endless loop at end of file |
| [`fflush(stdin)`](#flushing) | Not recommended | Current | Undefined in ISO C |
| [`strtol`, `strtod`](#converting-text-to-numbers) | Added after C99 | Incorrect | Present since C90 |
| [`scanf`](#return-values-of-scanf) | Returns 0 after an error | Incorrect | 0 or `EOF`, depending on the error |
| [Reading a `uint8_t`](#the-type-must-match-the-format) | `scanf("%d", …)` | Incorrect | Writes past the variable |
| [`environ`](#command-line-and-environment) | Declared by `stdlib.h` | Incorrect | A POSIX variable |
| [File creation](#opening-a-file) | Modes `r`, `w`, `a`, `+`, `b`, `t` | Outdated | `x` for exclusive creation since C11 |
| [File type](#text-and-binary-modes) | A MIME type starts the file | Incorrect | A signature, for some formats |
| [File size](#file-size-and-position) | `fseek` to the end, then `ftell` | Current | With limits on portability |
| [`tmpnam`](#temporary-files) | Generates a free name | Outdated | Obsolete in POSIX, use `mkstemp` |
| [`tmpnam`](#temporary-files) | Allocates memory for the name | Incorrect | Static buffer, overwritten by the next call |

## Strings

### Literals, arrays and pointers

Two declarations look alike and behave differently. This part of the lecture is **current**:

```c
char s[] = "Hello";         // an array of 6 characters, which can be modified
const char *ps = "Hello";   // a pointer to a literal, which must not be modified
```

Modifying a literal is undefined behaviour. The advice to declare the pointer as `const char *` turns the mistake into a compilation error.

The explanation contains an **incorrect** detail: literals are said to be implicitly constant. In C, the literal `"Hello"` is an array of six ordinary characters, without `const`, so the compiler lets a plain `char *` point to it in silence. In C++ the characters are constant, and GCC rejects the same line with `-pedantic-errors`.

One initialisation deserves attention. `char s[5] = "Hello";` is valid in C and produces an array **without** a terminator, which is not a string. GCC 15 reports it with `-Wextra`, and C++ forbids it. Leaving the brackets empty avoids the problem.

### Copying with a limit

The functions `strcpy` and `strcat` do not know the size of the destination. The lecture's description of `strncpy` is **current**: when the source has `n` characters or more, no terminator is written. It is therefore not a safe version of `strcpy`.

| Function | Always terminated | Truncation detected | Available in |
|---|---|---|---|
| `strcpy` | Yes, but may overflow | No | ISO C |
| `strncpy` | **No** | No | ISO C |
| `strncat` | Yes, but `n` excludes the terminator | No | ISO C |
| `snprintf` | Yes, if the size is not 0 | Yes, through the result | ISO C since C99 |
| `strlcpy` | Yes, if the size is not 0 | Yes, through the result | POSIX.1-2024, glibc 2.38 |

`snprintf` is the portable choice. It returns the length that the full result needs, so one comparison detects a truncated copy:

```c
char dest[5];
int needed = snprintf(dest, sizeof dest, "%s", source);
if (needed < 0 || (size_t)needed >= sizeof dest) {
    // error, or result truncated
}
```

With the source `"Hello"`, `dest` contains `"Hell"` and `needed` is 5. Truncation has to be handled as an error when the string is a path or a command, since a shortened path can designate another file.

C23 also adds `strdup` and `strndup`, until then provided by POSIX only. They allocate the copy, which the caller has to free.

### Searching, splitting and classifying

Three functions have conditions that the slides mention only in part:

- **`strtok`** replaces each separator with `'\0'` in its argument and keeps its position in a hidden variable. Splitting a text into lines and each line into words with it fails, because the inner loop overwrites the position of the outer one. POSIX provides `strtok_r`, where the caller holds the position.
- **`strchr` and `strstr`** are shown with two versions, one of them for constant strings. That is the C++ interface. In C a single function returned a modifiable pointer even for a constant argument, so the protection was lost in silence. Since C23 the result is constant when the argument is.
- **Character functions** such as `isalpha` accept only `EOF` or a value between 0 and the maximum of `unsigned char`. A plain character can be negative for an accented letter, and the behaviour is then undefined. The call is written `isalpha((unsigned char)c)`.

## Reading input

### Reading a line

The warning about `scanf("%s", name)` is **current**: nothing limits the number of characters stored. The width form `"%80s"` is also current. It stores at most 80 characters plus the terminator, so the array needs 81 elements.

The slides call `gets` obsolete. This is **outdated**, since C11 removed the function from the standard. No safe use of it exists, although GCC still links it with a warning in C99 mode.

For a whole line, `fgets` is simpler because it receives the size of the array. It keeps the newline when there is room for it. If the newline is missing, either the line fits exactly, or the input has ended, or the line is too long, and reading one more character tells which.

The function below returns one of three results: a complete line in `buf`, without its newline; a line that was too long and has been discarded; or no more input. It assumes text without zero bytes, since `fgets` does not report them.

```c
enum line_status { LINE_OK, LINE_TOO_LONG, LINE_END };

static enum line_status read_line(char *buf, int size, FILE *in) {
    if (fgets(buf, size, in) == NULL) return LINE_END;          // end of file or error
    const size_t len = strcspn(buf, "\n");
    if (buf[len] == '\n') { buf[len] = '\0'; return LINE_OK; }
    int c = fgetc(in);
    if (c == '\n' || (c == EOF && !ferror(in))) return LINE_OK;  // exact fit, or last line
    while (c != '\n' && c != EOF) c = fgetc(in);                // discard the rest
    return ferror(in) ? LINE_END : LINE_TOO_LONG;
}
```

A program that asks again after an invalid entry combines it with the function `parse_int` of the next section:

```c
int n;
for (;;) {
    enum line_status status = read_line(buf, sizeof buf, stdin);
    if (status == LINE_END) return EXIT_FAILURE;             // nothing more to read
    if (status == LINE_OK && parse_int(buf, &n)) break;
    puts("Please enter a whole number:");
}
```

The last loop of `read_line` replaces the one proposed in the lecture, `while (getchar() != '\n');`, which is **incorrect**. At the end of the input `getchar` returns `EOF` for ever, and the loop never stops. The test program counts one million passes on an empty input before it gives up.

### Converting text to numbers

The lecture presents `strtod` and `strtol` as functions added after C99. This is **incorrect**: both belong to the first ISO version, C90. C99 added `strtof`, `strtold` and `strtoll`.

The preference for them over `atoi` is **current**, with a stronger reason than flexibility. `atoi` cannot tell `"0"` from `"abc"`, and its behaviour is undefined when the value does not fit. `strtol` makes every case visible through three outputs:

- the **value**, which can be compared with the limits of `int`;
- the **end pointer**, which shows where the conversion stopped;
- **`errno`**, set to `ERANGE` when the value does not fit in a `long`. It has to be reset before the call, because a success does not clear an older error.

```c
static bool parse_int(const char *text, int *out) {
    char *end = NULL;
    errno = 0;
    const long value = strtol(text, &end, 10);
    if (end == text || *end != '\0') return false;   // no digits, or extra characters
    if (errno == ERANGE || value < INT_MIN || value > INT_MAX) return false;
    *out = (int)value;
    return true;
}
```

The program accepts `42` and `-7`. It rejects the empty string, `12abc` and `99999999999999999999`.

The complete path from the keyboard to a checked integer is shown below.

```mermaid
flowchart TD
    a["fgets into a fixed buffer"] --> b{"NULL returned?"}
    b -->|"Yes"| stop["End of file or error: stop"]
    b -->|"No"| c{"Newline found,<br/>or end of input?"}
    c -->|"No"| long["Line too long:<br/>discard the rest and refuse"]
    c -->|"Yes"| d["strtol with end pointer<br/>and errno set to 0"]
    d --> e{"Digits read and<br/>nothing after them?"}
    e -->|"No"| bad["Not a number: refuse"]
    e -->|"Yes"| f{"Within the range<br/>of int?"}
    f -->|"No"| range["Out of range: refuse"]
    f -->|"Yes"| ok["Use the value"]
```

### Return values of scanf

The slides say that `scanf` returns 0 after an error, and that `%n` makes it return the number of characters read. Both are **incorrect**. The actual behaviour is:

- When the input ends before the first conversion, the result is `EOF` and not 0, as for `sscanf` on an empty string. The value 0 means that input was present but did not match the format.
- `%n` gives the number of characters read so far. The function does not return that number. It *stores* it through a pointer, and `%n` does not count as a conversion in the result.

A test such as `if (scanf(…))` is therefore wrong, because `EOF` is not zero. The result has to be compared with the number of expected values, for example `scanf("%d", &n) == 1`.

### The type must match the format

An example in the chapter on compound types reads a day into a `uint8_t` with `%d`. This is **incorrect** and shows how a small mismatch becomes a memory error. `%d` tells `scanf` that the address points to an `int`, so four bytes are written into a variable of one byte.

In the test, the structure member that follows the day changes from `0xAA` to 0. When the variable has nothing after it, AddressSanitizer, a run-time checker enabled with `-fsanitize=address`, reports a `stack-buffer-overflow` with a write of size 4. The macros of `<inttypes.h>` give the right format:

```c
uint8_t day;
if (scanf("%" SCNu8, &day) != 1) { /* error */ }
```

GCC detects the mismatch with `-Wall` when the format is a literal, which is one more reason to compile with warnings enabled.

A string supplied by the user is never passed as the format: the call is `printf("%s", text)` and not `printf(text)`. Otherwise a `%s` or `%n` typed by the user makes `printf` read an argument that does not exist, and `%n` even writes to memory.

### Command line and environment

The description of `argc` and `argv` is **current**. The slides attribute the variable `environ` to `stdlib.h`, which is **incorrect**. It belongs to POSIX, where the program declares it itself with `extern char **environ;`. ISO C provides only `getenv`.

Command-line arguments and environment variables come from outside the program. Their length is not limited by the program, so they need the same checks as text read from the keyboard.

## Files

### Opening a file

The sequence is **current**: open, test for `NULL`, use, close. `perror` adds a colon by itself, so `perror("fichier.txt")` is enough, while `perror("Error: ")` prints two colons.

The slides display the content of the `FILE` structure. Those fields belong to one implementation, and others differ. A program uses only the pointer and never reads the fields.

The list of modes is **outdated** by one letter, and its `t` for text is an extension that ISO C does not define. Mode `"w"` erases an existing file without warning. Since C11, `x` can be added to a `w` mode, and the call then fails if the file exists:

```c
FILE *out = fopen("result.txt", "wx");   // fails instead of overwriting
```

Testing first with another `fopen` in mode `"r"` does not give the same protection, because another program can create the file between the two calls. C23 adds that the check and the creation are atomic, where C11 required only that the call fail if the file exists.

### Text and binary modes

The distinction between the two modes is **current**. On Linux they are identical. On Windows, text mode converts the end of line between `\n` and the pair CR LF, which corrupts an image or an archive opened without `b`.

The slides compare the storage of `int n = 123` and show one byte for the binary form. The value takes `sizeof(int)` bytes, four on the test machine:

| Form | Bytes written | Portable between machines |
|---|---|---|
| `fprintf(f, "%d", n)` | `31 32 33` | Yes |
| `fwrite(&n, sizeof n, 1, f)` | `7b 00 00 00` | No: size and byte order vary |

Another statement is **incorrect**: under Unix the type of a file would come from a MIME type written at its beginning. No such field exists. Many formats start with a fixed signature, called a *magic number*, such as `89 50 4E 47` for PNG. The command `file` recognises these signatures and can print the matching MIME type.

### Reading until the end

The lecture explains correctly that `feof` reports what an earlier read has met. It never announces that the next read will fail.

The consequence is worth stating, because `while (!feof(f))` remains a common mistake. On a file with three numbers followed by a space or a newline, such a loop runs four times: the third read stops at the separator, before the end of the file is met. Without the final separator it runs three times, so the error can go unnoticed. The reading function has to control the loop:

```c
while (fscanf(f, "%d", &value) == 1) { /* use value */ }
if (ferror(f)) { /* the loop stopped on an error, not at the end */ }
```

The result of `fgetc` is stored in an `int`, as the slides say. In a `char`, `EOF` cannot be distinguished from a valid byte.

The lecture's copy program is described as simplified and ignores errors. A complete version checks each step that can lose data, including the `fclose` of the output, since the last data may be written only at that moment. The central part follows, where `result` is 0 at the start and -1 after an error:

```c
while ((n = fread(buf, 1, sizeof buf, in)) > 0)
    if (fwrite(buf, 1, n, out) != n) { result = -1; break; }
if (ferror(in)) result = -1;
if (fclose(out) != 0) result = -1;   // a full disk can appear only here
```

### File size and position

Moving to the end with `fseek` and reading the position with `ftell` is **current** as a common technique, with three limits:

- ISO C does not require a binary stream to support `SEEK_END` meaningfully. POSIX systems and Windows support it for regular files.
- `ftell` returns a `long`, which has 32 bits on Windows. Files of 2 GiB or more need another function, such as `ftello` in POSIX.
- The size can change between the measure and the read. The result of `fread` remains the only reliable count.

### Flushing

`fflush` on an output stream is **current**. The slides add that `fflush(stdin)` empties the input buffer on Windows but is not recommended, and that advice is **current** as well. For an input stream the answer depends on the reference:

| Reference | `fflush` on an input stream |
|---|---|
| ISO C, C23 included | Undefined behaviour |
| POSIX.1-2024 | Defined if the file is capable of seeking and not already at its end |

The slides of the files chapter describe the POSIX rule without naming it. A keyboard is not capable of seeking, so `fflush(stdin)` is not a portable way to discard typed characters. The loop in `read_line` is.

`fflush` transfers the data to the operating system only. It does not guarantee that the data is on the disk after a power failure.

### Temporary files

`tmpnam` returns a name that no file uses at the time of the call. The slides say that it allocates the memory for the name, which is **incorrect**: with a null argument it returns a static buffer that the next call overwrites.

The function itself is **outdated**. Another process can create a file or a symbolic link with that name before the program opens it. POSIX marks `tmpnam` obsolete, the Linux manual says never to use it, and the GNU linker prints a warning. The replacements create and open the file in one step:

- **`tmpfile()`** returns an open stream without a visible name, deleted automatically.
- **`mkstemp()`** (POSIX) fills in the name and returns an open file descriptor.

## And in C++

A C++ program can use all these functions, but has less reason to. `std::string` manages its size, `std::getline` reads a line of any length, and `std::ifstream` closes its file in its destructor. `std::filesystem` (C++17) provides file sizes, directories and renaming. `std::print` (C++23) checks the format against the arguments at compile time.

## Conclusion

The library has changed little since C11. Safe input depends on a few habits more than on new functions.

- **Current.** Literals must not be modified, `strncpy` may leave a string without terminator, and `feof` does not predict the end of a file.
- **Outdated.** `gets` is no longer part of the standard, `tmpnam` gives way to `mkstemp`, and mode `x` protects an existing file.
- **Incorrect.** `scanf` with the wrong type corrupts memory, `scanf` returns `EOF` on empty input, and a loop that waits only for a newline can run for ever.
- **In practice.** Read a line with `fgets`, convert it with `strtol`, and compare every result with the expected one.

The diagram links each risk to the check that prevents it.

```mermaid
flowchart LR
    input["Outside the control<br/>of the program"] --> r1["Text longer<br/>than the array"]
    input --> r2["Text that is<br/>not a number"]
    input --> r3["File that<br/>already exists"]
    input --> r4["Predictable<br/>temporary name"]
    r1 --> c1["fgets or snprintf<br/>with the array size"]
    r2 --> c2["strtol: end pointer,<br/>errno and range"]
    r3 --> c3["fopen with mode wx"]
    r4 --> c4["tmpfile or mkstemp"]
```

![Mindmap of C strings and files covering literals, copying, reading input, conversions, file modes, temporary files and corrected statements]({{site.url_complet}}/assets/article/programmation/c-cpp/2026-12-29-c-strings-files-safe-input-output-mindmap.png)

## Annex

### Key Terms

The terms below come back in several sections of the article.

| Term | Definition |
|------|------------|
| **Null terminator** | The byte of value zero that marks the end of a C string. |
| **String literal** | Text between double quotes in the source, stored for the whole duration of the program. |
| **Truncation** | The loss of the end of a string because the destination is too small. |
| **Conversion specifier** | The part of a format, such as `%d`, that announces the type of one argument. |
| **Format string vulnerability** | A flaw that appears when external text is used as the format of `printf` or a related function. |
| **Stream** | The `FILE` object through which the library reads or writes a file. |
| **File position indicator** | The place in the stream where the next read or write occurs. |
| **Magic number** | A fixed sequence of bytes at the beginning of a file that identifies its format. |
| **Race condition** | An error that depends on what another process does between two steps of the program. |
| **Exclusive creation** | The opening of a file that fails if the file already exists, in one indivisible operation. |

### Security Checklist

- [ ] Every array that receives text has room for the terminator.
- [ ] Every `%s` in `scanf` has a width.
- [ ] No external text is used as a format.
- [ ] The result of `snprintf` is compared with the size of the destination.
- [ ] The end pointer, `errno` and the range are tested after `strtol`.
- [ ] Each argument of a `<ctype.h>` function is converted to `unsigned char`.
- [ ] Every loop on `getchar` or `fgetc` stops at `EOF`.
- [ ] New files are created with `x`, temporary files with `tmpfile` or `mkstemp`.
- [ ] The results of `fwrite` and `fclose` are tested.

### Timeline

Events up to 29 December 2026.

| Date | Event | Why it matters here | Source |
|------|-------|---------------------|--------|
| 31 October 2024 | C23 is published as ISO/IEC 9899:2024 | `strdup` and `strndup` enter ISO C | [Wikipedia](https://en.wikipedia.org/wiki/C23_(C_standard_revision)), [N3220](https://www.open-std.org/jtc1/sc22/wg14/www/docs/n3220.pdf) |
| 25 April 2025 | GCC 15.1 is released | C23 becomes the default version for C | [GCC releases](https://gcc.gnu.org/releases.html), [GCC 15 changes](https://gcc.gnu.org/gcc-15/changes.html) |

## Frequently Asked Questions

**Q: Why is `strncpy` not a safe replacement for `strcpy`?**

It limits the number of characters written, but writes no terminator when the source is as long as the limit or longer. The next function that reads the string continues past the end of the array. `snprintf` always terminates the result when the size is not zero, and tells whether it was truncated.

**Q: What is wrong with `char buffer[80]; scanf("%80s", buffer);`?**

The width counts the characters without the terminator. An input of 80 characters writes 81 bytes, one too many. The array needs 81 elements, or the width has to be 79.

**Q: Why does `while (!feof(f))` process the last value twice?**

`feof` reports that an earlier read met the end of the file. When a space or a newline follows the last value, the indicator is still false after that value has been read, so the loop starts again, the read fails, and the variable keeps its old value. Testing the result of the read avoids the extra pass.

**Q: How can a program create a file without overwriting an existing one?**

With `fopen(name, "wx")`. The call fails if the file exists, and C23 requires the check and the creation to form one operation, so no other program can intervene between them. An existence test followed by mode `"w"` leaves that interval open.

**Q: Is `fflush(stdin)` valid?**

- In ISO C it is undefined behaviour, in every version.
- POSIX defines it for input files capable of seeking, which excludes a keyboard.
- Reading and discarding characters up to the newline or `EOF` works everywhere.

**Q: Why should a program test the result of `fclose`?**

Data written with `fprintf` or `fwrite` may still be in the buffer of the stream. `fclose` writes it, and can fail if the disk is full. A program that ignores the result can report success for an incomplete file.

## Gaps

These points rest on general knowledge, or could not be confirmed from the sources that were read.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The behaviour on Windows (text mode, `long` of 32 bits, `SEEK_END`) was not tested. | The programs ran on Linux only. | The Microsoft documentation of `fopen` and `ftell`. |
| `strtok_r`, `ftello` and `mkstemp` were named from general knowledge or a manual page, without a test. | Their exact conditions of use are not described. | Their pages in [POSIX.1-2024](https://pubs.opengroup.org/onlinepubs/9799919799/). |
| The statement that C90 contains `strtod` and `strtol` rests on a compilation with `-std=c90`. | The C90 text itself was not read. | ISO/IEC 9899:1990. |
| The PNG signature, the command `file`, and the statement that `FILE` differs between libraries come from general knowledge. | They support the corrections on file types and on the slide that shows `FILE`. | The PNG specification and the manual page of `file`. |
| The C++ alternatives were not tested. | The section only points to them. | The corresponding pages of [cppreference](https://en.cppreference.com/w/cpp). |

## References

### Source lectures

- *INF2, Chapitre 13 - Les chaînes de caractères en C*, APB, HEIG-VD, May 2020 (source lecture)
- *INF2, Chapitre 14 - Les fichiers en C*, APB, HEIG-VD, May 2019 (source lecture)
- *INF2, Chapitre 10 - Introduction au C*, APB, HEIG-VD, April 2019 (source lecture)
- *INF2, Chapitre 12 - Les types composés en C et C++*, APB, HEIG-VD, May 2020 (source lecture)

### Standards

- [N3220, working draft of ISO/IEC 9899:2024 (C23)](https://www.open-std.org/jtc1/sc22/wg14/www/docs/n3220.pdf), WG14 — 2024-02-22, accessed 2026-12-29
- [N1570, committee draft of C11](https://www.open-std.org/jtc1/sc22/wg14/www/docs/n1570.pdf), WG14 — 2011-04-12, accessed 2026-12-29
- [fflush, POSIX.1-2024](https://pubs.opengroup.org/onlinepubs/9799919799/functions/fflush.html), The Open Group — undated, accessed 2026-12-29
- [environ, POSIX.1-2024](https://pubs.opengroup.org/onlinepubs/9799919799/functions/environ.html), The Open Group — undated, accessed 2026-12-29
- [C23](https://en.wikipedia.org/wiki/C23_(C_standard_revision)), Wikipedia — 2026-11-02, accessed 2026-12-29

### Library and compiler documentation

- [strlcpy(3)](https://man7.org/linux/man-pages/man3/strlcpy.3.html), Linux man-pages — 2026-07-11, accessed 2026-12-29
- [tmpnam(3)](https://man7.org/linux/man-pages/man3/tmpnam.3.html), Linux man-pages — 2026-02-08, accessed 2026-12-29
- [GCC 15 Release Series: Changes](https://gcc.gnu.org/gcc-15/changes.html), GCC — 2026-08-02, accessed 2026-12-29
- [GCC Releases](https://gcc.gnu.org/releases.html), GCC — 2026-09-11, accessed 2026-12-29

### Test programs

- [Programs and expected results for this article](https://github.com/rya-sge/access-denied/tree/main/verification/c-strings-files-safe-input-output), run with GCC 15.2 on 2026-12-29

### Related articles

- [C++ Classes, Templates and Exceptions - What Changed Since C++14]({{site.url_complet}}/2026/12/29/cpp-classes-templates-exceptions-since-cpp14/)
- [C Types, Pointers and Memory - From C11 to C23]({{site.url_complet}}/2026/12/29/c-types-pointers-memory-c11-to-c23/)
- [Vulnérabilités avec le langage C]({{site.url_complet}}/2021/06/22/vulnerabilite-langage-c/)
- [Fuzzing avec AFL]({{site.url_complet}}/2021/06/05/fuzzer-afl/)
