# Verification: C++ Classes, Templates and Exceptions - What Changed Since C++14

Programs behind the "compiles", "does not compile" and measured results of
`_posts/2026-12-29-cpp-classes-templates-exceptions-since-cpp14.md`.

What is tested: exit and destructors, zero-initialised statics, catch by reference, operator lookup, implicit moves, the stack guarantee, and what each standard version accepts.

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
