// Binary search: midpoint overflow with a signed index, and -1 returned as an unsigned value.
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <limits>
#include <numeric>
#include <optional>
#include <vector>

std::optional<std::size_t> find_sorted(const std::vector<int>& v, int wanted) {
    std::size_t first = 0, last = v.size();          // half-open range [first, last)
    while (first < last) {
        const std::size_t mid = first + (last - first) / 2;
        if (v[mid] == wanted) return mid;
        if (v[mid] < wanted) first = mid + 1; else last = mid;
    }
    return std::nullopt;
}
static std::size_t not_found() { return -1; }

int main() {
    const std::int32_t lo = 1'500'000'000, hi = 2'000'000'000;
    std::cout << "exact sum: " << std::int64_t{lo} + hi << " > INT32_MAX " << std::numeric_limits<std::int32_t>::max() << '\n';
    std::cout << "std::midpoint: " << std::midpoint(lo, hi) << '\n';
    std::cout << "not_found() == SIZE_MAX: " << (not_found() == std::numeric_limits<std::size_t>::max()) << '\n';
    std::cout << "not_found() >= 0: always true for size_t\n";
    std::vector<int> v(1'000'000); std::iota(v.begin(), v.end(), 0);
    bool ok = !find_sorted(v, -1) && !find_sorted(v, 1'000'000) && !find_sorted({}, 3);
    for (int i = 0; i < 1'000'000; i += 997) ok = ok && find_sorted(v, i) == static_cast<std::size_t>(i);
    std::cout << "find_sorted: " << (ok ? "all cases correct" : "ERROR") << '\n';
    return !ok;
}
