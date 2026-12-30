// Guarantees of the library sorts: stability, equal values around nth, projections, stable qsort by tie-break.
#include <algorithm>
#include <cstdint>
#include <cstdlib>
#include <functional>
#include <iostream>
#include <numeric>
#include <random>
#include <string>
#include <vector>
struct Rec { int key; int order; };
static bool stable(const std::vector<Rec>& v) { return std::is_sorted(v.begin(), v.end(), [](Rec a, Rec b) { return a.key != b.key ? a.key < b.key : a.order < b.order; }); }
int main() {
    std::mt19937 rng(7); std::vector<Rec> base(100'000); for (int i = 0; i < 100'000; ++i) base[i] = {int(rng() % 100), i};
    auto by_key = [](const Rec& a, const Rec& b) { return a.key < b.key; };
    auto a = base; std::sort(a.begin(), a.end(), by_key); auto b = base; std::stable_sort(b.begin(), b.end(), by_key);
    std::cout << "order of equal keys kept: std::sort " << stable(a) << ", std::stable_sort " << stable(b) << '\n';
    auto c = base; std::qsort(c.data(), c.size(), sizeof(Rec), [](const void* x, const void* y) { const auto* p = static_cast<const Rec*>(x); const auto* q = static_cast<const Rec*>(y);
        return (p->key > q->key) - (p->key < q->key); });
    std::cout << "qsort on this C library, 100000 records of 8 bytes: order kept " << stable(c) << '\n';
    std::vector<int> v{5, 1, 5, 5, 2, 5, 9, 5}; std::nth_element(v.begin(), v.begin() + 3, v.end());
    std::cout << "nth_element, nth=" << v[3] << ", equal values: before " << std::count(v.begin(), v.begin() + 3, 5) << ", after " << std::count(v.begin() + 4, v.end(), 5) << '\n';
    std::vector<int> w{3, 1, 1, 1, 2}; std::partial_sort(w.begin(), w.begin() + 2, w.end());
    std::cout << "partial_sort of 2 elements: ends with " << w[1] << ", and the rest still contains " << std::count(w.begin() + 2, w.end(), 1) << " equal value\n";
    struct Person { std::string name; int age; }; std::vector<Person> p{{"Zoe", 30}, {"Ada", 41}, {"Max", 25}};
    std::ranges::sort(p, std::ranges::greater{}, &Person::age); for (auto& x : p) std::cout << x.name << ' '; std::cout << '\n';
    return !(stable(b) && !stable(a) && p[0].name == "Ada");
}
