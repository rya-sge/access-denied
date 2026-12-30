// Growth of std::vector, cost of growth policies, and thrashing of a naive shrink policy.
#include <cstdint>
#include <iostream>
#include <vector>
struct Sim { std::uint64_t cap = 0, size = 0, writes = 0;
    void push(double f) { if (size == cap) { writes += size; const auto c = static_cast<std::uint64_t>(cap * f); cap = c > cap ? c : cap + 1; } ++size; ++writes; }
    void pop(int threshold) { --size; if (threshold && size && size * threshold <= cap) { cap = cap / 2; writes += size; } } };
int main() {
    std::vector<int> v; std::size_t last = 0; std::cout << "std::vector capacities:";
    for (int i = 0; i < 520; ++i) { v.push_back(i); if (v.capacity() != last) std::cout << ' ' << (last = v.capacity()); }
    const auto before = v.capacity(); v.clear(); std::cout << "\nafter clear(): size " << v.size() << ", capacity " << v.capacity(); v.shrink_to_fit(); std::cout << ", after shrink_to_fit(): " << v.capacity() << '\n';
    bool ok = before == 1024; double lo = 9, hi = 0;
    for (std::uint64_t n = 1; n <= 100'000; ++n) { static Sim s; s.push(2); const double r = double(s.writes) / n; if (n > 1000) { lo = r < lo ? r : lo; hi = r > hi ? r : hi; } ok = ok && s.writes >= 2 * n - 1 && s.writes < 3 * n; }
    std::cout << "doubling: writes per element between " << lo << " and " << hi << " for n in 1001..100000\n";
    for (double f : {1.5, 2.0}) { Sim s; for (int i = 0; i < 1'000'000; ++i) s.push(f); std::cout << "factor " << f << ": " << s.writes / 1e6 << " writes per element, capacity " << s.cap << " for 1000000\n"; }
    Sim fixed; for (int i = 0; i < 100'000; ++i) { if (fixed.size == fixed.cap) { fixed.writes += fixed.size; fixed.cap += 100; } ++fixed.size; ++fixed.writes; } std::cout << "adding 100 slots each time: " << fixed.writes / 1e5 << " writes per element for 100000\n";
    for (int t : {2, 4}) { Sim s; for (int i = 0; i < 1025; ++i) s.push(2); const auto w = s.writes; for (int i = 0; i < 1000; ++i) { s.pop(t); s.push(2); } std::cout << "shrink when size <= capacity/" << t << ": " << (s.writes - w) / 1000.0 << " writes per pop+push\n"; }
    return !ok;
}
