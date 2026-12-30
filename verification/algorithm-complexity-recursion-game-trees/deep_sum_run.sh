#!/usr/bin/env bash
# Usage: ./deep_sum_run.sh <empty-build-dir>. Prints which builds survive a recursion of depth 10,000,000.
set -u; [ $# -eq 1 ] || exit 2; mkdir -p "$1"; cd "$(dirname "$0")" || exit 2
ulimit -s 8192; ulimit -c 0
for cc in g++ clang++; do for f in "-O0" "-O2" "-O0 -DMUST"; do
  read -ra a <<< "$f"; o="$1/deep_${cc}_${f// /_}"
  "$cc" -std=c++20 "${a[@]}" deep_sum.cpp -o "$o" 2>/dev/null || { echo "$cc $f: does not compile"; continue; }
  { "$o" 10000000 > "$o.txt"; } 2>/dev/null; rc=$?
  echo "$cc $f: exit $rc $(cat "$o.txt")"
done; done
