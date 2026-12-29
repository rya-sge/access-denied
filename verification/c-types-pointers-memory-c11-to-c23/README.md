# Verification: C Types, Pointers and Memory - From C11 to C23

Programs behind the "compiles", "does not compile" and measured results of
`_posts/2026-12-29-c-types-pointers-memory-c11-to-c23.md`.

What is tested: version macros, `alloca` lifetime, `constexpr` and `const` case labels, incompatible pointers, padding, macro evaluation, `realloc`, enumerations, and the null check removed at -O2.

## Run

```bash
./run.sh /path/to/an/empty/directory
```

`checks.txt` holds one line per check: compiler, language version, source, flags,
argument, and the expected result (`ok` or `fail`, for the compilation). The script runs
several checks at once, prints the compiler message and the program output, and exits
with 1 if a compilation does not match its expectation. The printed values are read
against the article by hand.

## Environment

GCC and G++ 15.2.0, and Clang 21.1.8 for the `clang` lines, on x86-64 Linux with glibc, on 2026-12-29. Several programs contain a
deliberate error and must not be reused.
