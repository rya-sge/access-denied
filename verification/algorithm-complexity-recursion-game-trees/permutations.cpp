// Three generators: without restoring the array, with a restoring swap, and Heap's algorithm.
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <set>
#include <string>
#include <vector>
struct Run { std::vector<std::string> out; std::uint64_t swaps = 0; };
static void broken(std::string& s, std::size_t n, Run& r) {
    if (n == 1) { r.out.push_back(s); return; }
    for (std::size_t i = 0; i < n; ++i) { std::swap(s[i], s[n - 1]); ++r.swaps; broken(s, n - 1, r); }
}
static void restoring(std::string& s, std::size_t n, Run& r) {
    if (n == 1) { r.out.push_back(s); return; }
    restoring(s, n - 1, r);
    for (std::size_t i = 0; i + 1 < n; ++i) {
        std::swap(s[i], s[n - 1]); restoring(s, n - 1, r); std::swap(s[i], s[n - 1]); r.swaps += 2;
    }
}
static void heap(std::string& s, std::size_t n, Run& r) {
    if (n == 1) { r.out.push_back(s); return; }
    heap(s, n - 1, r);
    for (std::size_t i = 0; i + 1 < n; ++i) {
        std::swap(s[n % 2 == 0 ? i : 0], s[n - 1]); ++r.swaps; heap(s, n - 1, r);
    }
}
int main() {
    bool ok = true; std::uint64_t fact = 1;
    for (std::size_t n = 1; n <= 8; ++n) {
        fact *= n; const std::string base = std::string("ABCDEFGH").substr(0, n);
        std::string s = base, t = base, u = base; Run a, b, c;
        broken(s, n, a); restoring(t, n, b); heap(u, n, c);
        const auto distinct = [](const Run& r) { return std::set<std::string>(r.out.begin(), r.out.end()).size(); };
        ok = ok && distinct(b) == fact && distinct(c) == fact && b.out.size() == fact && c.out.size() == fact
                && b.swaps == 2 * (fact - 1) && c.swaps == fact - 1 && t == base;
        if (n == 3 || n == 8) std::cout << "n=" << n << " n!=" << fact << " broken: " << distinct(a) << " distinct; restoring: "
            << b.swaps << " swaps; Heap: " << c.swaps << " swaps, ends with " << u << '\n';
    }
    std::cout << (ok ? "restoring and Heap produce every permutation once, n=1..8" : "ERROR") << '\n';
    return !ok;
}
