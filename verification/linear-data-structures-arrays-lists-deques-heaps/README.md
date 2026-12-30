# Verification: Linear Data Structures - Arrays, Lists, Deques and Heaps in C++

Programs behind the measured results of `_posts/2026-12-29-linear-data-structures-arrays-lists-deques-heaps.md`.

What is tested: growth and shrink policies, a circular buffer, iterator invalidation, a linked list with splice and sorts, heap construction, and expression evaluation. `traversal.cpp` depends on the machine.

## Run

```bash
./run.sh /path/to/an/empty/directory
```

`checks.txt` holds one line per check: compiler, language version, source, flags,
argument, and the expected result (`ok`, `fail` when the build must fail, or `run-error`
when the program must stop with an error). The programs that can check their own result
return a non-zero exit code when it is wrong. The script exits with 1 on any mismatch.
The printed values are read against the article by hand.

## Environment

GCC and G++ 15.2.0, Clang 21.1.8 with the GNU C++ library, on x86-64 Linux with glibc 2.43, on 2026-12-29.
Some programs contain a deliberate error and must not be reused.
