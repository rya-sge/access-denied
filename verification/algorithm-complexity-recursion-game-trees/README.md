# Verification: Algorithm Complexity and Recursion - From Binary Search to Game Trees

Programs behind the measured results of `_posts/2026-12-29-algorithm-complexity-recursion-game-trees.md`.

What is tested: midpoint and "not found" results of binary search, operation counts of loops, Fibonacci call counts, deep recursion and `musttail`, permutation generators, the complete tic-tac-toe tree, and Hanoi without a stack.

`deep_sum_run.sh <empty-build-dir>` shows which builds survive a recursion of depth 10,000,000 (the `-O0` builds are expected to crash).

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
