// Heap construction: element by element against bottom-up, and the library functions on the usual example.
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <queue>
#include <random>
#include <vector>
static std::uint64_t swaps; using V = std::vector<int>;
static void up(V& v, std::size_t i) { while (i && v[(i-1)/2] < v[i]) { std::swap(v[(i-1)/2], v[i]); ++swaps; i = (i-1)/2; } }
static void down(V& v, std::size_t i) { for (std::size_t c; (c = 2*i+1) < v.size(); i = c) { if (c + 1 < v.size() && v[c] < v[c+1]) ++c; if (v[i] >= v[c]) return; std::swap(v[i], v[c]); ++swaps; } }
static void show(const char* s, const V& v) { std::cout << s; for (int x : v) std::cout << ' ' << x; std::cout << '\n'; }
int main() { std::mt19937 r(4); bool ok = true;
    for (int n : {1 << 16, 1 << 20}) for (int sorted : {0, 1}) { V a(n); std::iota(a.begin(), a.end(), 0); if (!sorted) std::shuffle(a.begin(), a.end(), r); V b = a;
        swaps = 0; for (int i = 1; i < n; ++i) up(a, i); const auto one = swaps; swaps = 0; for (int i = n / 2; i--;) down(b, i);
        ok = ok && std::is_heap(a.begin(), a.end()) && std::is_heap(b.begin(), b.end());
        std::cout << "n=" << n << (sorted ? " increasing" : " random    ") << " swaps per element: one by one " << double(one) / n << ", bottom-up " << double(swaps) / n << '\n'; }
    V v{1, 2, 3, 4, 5, 6, 7, 8}; std::make_heap(v.begin(), v.end()); show("make_heap:", v); v.push_back(9); std::push_heap(v.begin(), v.end()); show("push 9:   ", v);
    std::pop_heap(v.begin(), v.end()); show("pop_heap: ", v); v.pop_back(); std::sort_heap(v.begin(), v.end()); show("sort_heap:", v);
    std::priority_queue<int, V, std::greater<>> q; for (int x : {5, 1, 4}) q.push(x); std::cout << "smallest first with std::greater: " << q.top() << '\n'; return !(ok && q.top() == 1); }
