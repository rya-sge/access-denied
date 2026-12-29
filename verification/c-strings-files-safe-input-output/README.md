# Verification: C Strings and Files - Reading Input Safely in C23

Programs behind the "compiles", "does not compile" and measured results of
`_posts/2026-12-29-c-strings-files-safe-input-output.md`.

What is tested: `scanf` into a `uint8_t`, `sscanf` return values, literal types, `strncpy` and `snprintf`, end-of-file loops, `strtol`, binary and text output, exclusive creation and `tmpnam`.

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

GCC and G++ 15.2.0 on x86-64 Linux with glibc, on 2026-12-29. Several programs contain a
deliberate error and must not be reused.
