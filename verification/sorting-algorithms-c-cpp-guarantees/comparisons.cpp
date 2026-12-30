// Comparison counts of the classic sorts on four kinds of input, checked against std::is_sorted.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <numeric>
#include <random>
#include <vector>
using V = std::vector<int>; using u64 = std::uint64_t;
static u64 cmp = 0; static bool lt(int a, int b) { ++cmp; return a < b; }
static std::mt19937 rng(1);
static void bubble(V& v) { for (std::size_t n = v.size(); n > 1;) { std::size_t last = 0;
    for (std::size_t i = 1; i < n; ++i) if (lt(v[i], v[i-1])) { std::swap(v[i], v[i-1]); last = i; } n = last; } }
static void selection(V& v) { for (std::size_t i = 0; i + 1 < v.size(); ++i) { std::size_t m = i;
    for (std::size_t j = i + 1; j < v.size(); ++j) if (lt(v[j], v[m])) m = j; std::swap(v[i], v[m]); } }
static void gap_insertion(V& v, std::size_t h) { for (std::size_t i = h; i < v.size(); ++i) { const int x = v[i]; std::size_t j = i;
    while (j >= h && lt(x, v[j-h])) { v[j] = v[j-h]; j -= h; } v[j] = x; } }
static void insertion(V& v) { gap_insertion(v, 1); }
static void shell(V& v) { std::size_t h = 1; while (h < v.size() / 3) h = 3 * h + 1; for (; h; h /= 3) gap_insertion(v, h); }
static void merge_rec(V& v, V& t, std::size_t a, std::size_t b) { if (b - a < 2) return; const std::size_t m = a + (b - a) / 2;
    merge_rec(v, t, a, m); merge_rec(v, t, m, b); std::size_t i = a, j = m, k = a;
    while (i < m && j < b) t[k++] = lt(v[j], v[i]) ? v[j++] : v[i++];       // equal: the left one first, hence stable
    while (i < m) t[k++] = v[i++]; while (j < b) t[k++] = v[j++]; std::copy(t.begin() + a, t.begin() + b, v.begin() + a); }
static void merge(V& v) { V t(v.size()); merge_rec(v, t, 0, v.size()); }
static std::size_t deepest = 0;
static void quick_rec(int* a, std::ptrdiff_t n, bool random, std::size_t depth) {
    while (n > 1) { deepest = std::max(deepest, depth); if (random) std::swap(a[rng() % n], a[n-1]);
        const int p = a[n-1]; std::ptrdiff_t i = -1, j = n - 1;
        for (;;) { while (lt(a[++i], p)) {} while (j > 0 && lt(p, a[--j])) {} if (i >= j) break; std::swap(a[i], a[j]); }
        std::swap(a[i], a[n-1]);
        const std::ptrdiff_t left = i, right = n - i - 1;                    // recurse into the smaller part only
        if (left < right) { quick_rec(a, left, random, depth + 1); a += i + 1; n = right; }
        else { quick_rec(a + i + 1, right, random, depth + 1); n = left; } } }
static void quick_last(V& v) { quick_rec(v.data(), v.size(), false, 1); }
static void quick_random(V& v) { quick_rec(v.data(), v.size(), true, 1); }
static void sift(V& v, std::size_t i, std::size_t n) { for (std::size_t c; (c = 2*i+1) < n; i = c) { if (c + 1 < n && lt(v[c], v[c+1])) ++c;
    if (!lt(v[i], v[c])) break; std::swap(v[i], v[c]); } }
static void heap(V& v) { for (std::size_t i = v.size() / 2; i--;) sift(v, i, v.size()); for (std::size_t n = v.size(); n > 1;) { std::swap(v[0], v[--n]); sift(v, 0, n); } }
static void std_sort(V& v) { std::sort(v.begin(), v.end(), lt); }
static void std_stable(V& v) { std::stable_sort(v.begin(), v.end(), lt); }
int main() {
    const std::size_t n = 10'000; bool ok = true;
    V rnd(n), up(n), down(n), few(n);
    std::iota(up.begin(), up.end(), 0); down = up; std::reverse(down.begin(), down.end()); rnd = up; std::shuffle(rnd.begin(), rnd.end(), rng);
    for (int& x : few) x = rng() % 10;
    std::cout << "n=" << n << " n log2 n=" << std::llround(n * std::log2(n)) << " 1.39 n log2 n=" << std::llround(1.386 * n * std::log2(n))
              << " log2(n!)=" << std::llround(std::lgamma(n + 1.0) / std::log(2.0)) << " n(n-1)/2=" << n * (n - 1) / 2 << " n^2/4=" << n * n / 4 << '\n';
    std::cout << std::left << std::setw(14) << "comparisons" << std::right << std::setw(12) << "random" << std::setw(12) << "sorted" << std::setw(12) << "reversed" << std::setw(12) << "10 values" << '\n';
    const auto row = [&](const char* name, void (*f)(V&)) { std::cout << std::left << std::setw(14) << name << std::right;
        for (const V* in : {&rnd, &up, &down, &few}) { V v = *in, w = *in; cmp = 0; f(v); std::cout << std::setw(12) << cmp; std::sort(w.begin(), w.end()); ok = ok && v == w; }
        std::cout << '\n'; };
    row("bubble", bubble); row("selection", selection); row("insertion", insertion); row("shell", shell); row("merge", merge);
    row("quick, last", quick_last); deepest = 0; row("quick, random", quick_random);
    std::cout << "deepest recursion of the random quicksort: " << deepest << '\n';
    row("heap", heap); row("std::sort", std_sort); row("std::stable", std_stable);
    std::cout << (ok ? "every result is sorted" : "ERROR") << '\n'; return !ok;
}
