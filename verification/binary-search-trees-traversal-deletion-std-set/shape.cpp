// Height and mean level of random trees, then the effect of many delete+insert pairs.
#include <cmath>
#include <iostream>
#include <numeric>
#include <random>
#include "tree.hpp"
int main() { std::mt19937 g(12);
    for (int n : {1000, 100'000}) { double h = 0, l = 0; const int runs = n == 1000 ? 100 : 5; for (int k = 0; k < runs; ++k) { std::vector<int> v(n); std::iota(v.begin(), v.end(), 0); std::shuffle(v.begin(), v.end(), g); Node* t = nullptr; for (int x : v) insert(t, x); h += height(t); l += double(total_level(t, 1)) / n; destroy(t); }
        std::cout << "random insertion n=" << n << ": mean height " << h / runs << ", mean level " << l / runs << "; log2(n)=" << std::log2(n) << ", 1.386 log2(n)=" << 1.386 * std::log2(n) << ", 4.311 ln(n)=" << 4.311 * std::log(n) << '\n'; }
    const int n = 1024; for (int mode : {0, 1}) { double before = 0, after = 0; const int runs = 4; for (int k = 0; k < runs; ++k) { std::vector<int> in; Node* t = nullptr; while (in.size() < n) { const int x = int(g() >> 1); const auto s = size(t); insert(t, x); if (size(t) > s) in.push_back(x); }
            before += double(total_level(t, 1)) / n; for (int i = 0; i < 2 * n * n; ++i) { const int j = g() % n; erase(t, in[j], mode && (g() & 1)); for (;;) { const int x = int(g() >> 1); const auto s = size(t); insert(t, x); if (size(t) > s) { in[j] = x; break; } } } after += double(total_level(t, 1)) / n; destroy(t); }
        std::cout << (mode ? "random side      " : "always successor ") << " n=" << n << ", mean level before " << before / runs << ", after " << 2 * n * n << " delete+insert pairs " << after / runs << '\n'; } }
