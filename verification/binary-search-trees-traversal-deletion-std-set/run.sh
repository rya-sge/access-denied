#!/usr/bin/env bash
# Compile and run every line of checks.txt, several at a time.
# Usage: ./run.sh <empty-build-dir>
# checks.txt: compiler|standard|source|flags|argument ("@" = a new file in the build directory)
# Exit code 1 when a check does not match its last field: ok (builds, runs, exits with 0), fail (does not build)
# or run-error (builds, then stops with a non-zero exit code).
set -u
[ $# -eq 1 ] || { echo "usage: $0 <empty-build-dir>" >&2; exit 2; }
mkdir -p "$1" && B=$(cd "$1" && pwd) || exit 2
[ -z "$(ls -A "$B")" ] || { echo "build directory must be empty" >&2; exit 2; }
cd "$(dirname "$0")" || exit 2

check() {
  local id=$1 cc=$2 std=$3 src=$4 flags=$5 arg=$6 want=$7 out got
  local -a f a
  read -ra f <<< "$flags"; read -ra a <<< "${arg/@/$B/$id.data}"
  printf '\n== %s -std=%s %s %s\n' "$cc" "$std" "$src" "$flags $arg"
  if out=$("$cc" "-std=$std" "${f[@]}" "$src" -o "$B/$id.out" 2>&1); then got=ok; else got=fail; fi
  grep -m2 -E 'error|warning' <<< "$out" | sed -E 's/^[^:]+:[0-9]+:[0-9]+: //'
  if [ "$got" = ok ] && [[ " $flags " != *" -c "* ]]; then
    "$B/$id.out" "${a[@]}" < /dev/null 2>&1; [ "${PIPESTATUS[0]}" -eq 0 ] || got=run-error
  fi
  if [ "$got" = "$want" ]; then echo "-> $got, as expected"; else echo "-> $got, MISMATCH"; fi
}

jobs_max=$(( $(nproc) / 2 + 1 )); n=0
while IFS='|' read -r cc std src flags arg want; do
  [[ -z $cc || $cc == \#* ]] && continue
  n=$((n + 1)); id=$(printf '%03d' "$n")
  while [ "$(jobs -rp | wc -l)" -ge "$jobs_max" ]; do wait -n; done
  check "$id" "$cc" "$std" "$src" "$flags" "$arg" "$want" > "$B/$id.log" 2>&1 &
done < checks.txt
wait
gcc --version | head -n 1; clang --version | head -n 1
cat "$B"/*.log
bad=$(cat "$B"/*.log | grep -c MISMATCH)
printf '\n%d checks, %d mismatches\n' "$n" "$bad"
[ "$bad" -eq 0 ]
