# Verification: Binary Search Trees - Traversal, Deletion and std::set

Programs behind the measured results of `_posts/2026-12-29-binary-search-trees-traversal-deletion-std-set.md`.

What is tested: traversals and iteration, reconstruction, insertion, deletion, rank, selection and rebalancing, the shape of random trees, comparisons made by `std::set`, set algorithms with repeated elements, and the recursive destruction of a degenerate tree.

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
