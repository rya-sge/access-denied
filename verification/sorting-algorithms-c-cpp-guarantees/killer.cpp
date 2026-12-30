// McIlroy's adversary (1999): decides the values during the sort, to make a quicksort choose bad pivots.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <numeric>
#include <vector>
static std::vector<int> val; static int solid, candidate, gas; static std::uint64_t ncmp;
static bool adversary(int x, int y) {
    ++ncmp;
    if (val[x] == gas && val[y] == gas) val[x == candidate ? x : y] = solid++;
    if (val[x] == gas) candidate = x; else if (val[y] == gas) candidate = y;
    return val[x] < val[y];
}
static void plain_quick(int* a, std::ptrdiff_t n) {   // median of three, no depth limit
    while (n > 3) {
        std::ptrdiff_t m = n / 2;
        if (adversary(a[m], a[0])) std::swap(a[m], a[0]);
        if (adversary(a[n-1], a[m])) { std::swap(a[n-1], a[m]); if (adversary(a[m], a[0])) std::swap(a[m], a[0]); }
        std::swap(a[m], a[n-2]); const int p = a[n-2]; std::ptrdiff_t i = 0, j = n - 2;
        for (;;) { while (adversary(a[++i], p)) {} while (adversary(p, a[--j])) {} if (i >= j) break; std::swap(a[i], a[j]); }
        std::swap(a[i], a[n-2]);
        if (i < n - i - 1) { plain_quick(a, i); a += i + 1; n -= i + 1; } else { plain_quick(a + i + 1, n - i - 1); n = i; }
    }
    for (std::ptrdiff_t i = 1; i < n; ++i) for (std::ptrdiff_t j = i; j > 0 && adversary(a[j], a[j-1]); --j) std::swap(a[j], a[j-1]);
}
int main() {
    for (int n : {10'000, 20'000}) for (int which : {0, 1}) {
        val.assign(n, n); gas = n; solid = 0; candidate = 0; ncmp = 0;
        std::vector<int> id(n); std::iota(id.begin(), id.end(), 0);
        if (which == 0) plain_quick(id.data(), n); else std::sort(id.begin(), id.end(), adversary);
        std::cout << (which ? "std::sort      " : "plain quicksort") << " n=" << n << " comparisons=" << ncmp
                  << " = " << std::llround(ncmp / (n * std::log2(n)) * 10) / 10.0 << " x n log2 n\n";
    }
}
