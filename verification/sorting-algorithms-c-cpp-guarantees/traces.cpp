// Prints the short traces quoted in the article. The Shell trace is compared with the quoted text.
// The order left by nth_element depends on the library, so only its guarantee is checked.
#include <algorithm>
#include <iostream>
#include <utility>
#include <vector>
using V = std::vector<int>;
static void print(const V& v) { for (int x : v) std::cout << x << ' '; std::cout << '\n'; }
static void pass(V& v, std::size_t gap) {
    for (std::size_t i = gap; i < v.size(); ++i) for (std::size_t k = i; k >= gap && v[k] < v[k - gap]; k -= gap) std::swap(v[k], v[k - gap]);
    print(v);
}
int main() {
    V v{9, 4, 7, 1, 8, 2, 6, 3}; bool ok = true;
    pass(v, 4); ok = ok && v == V{8, 2, 6, 1, 9, 4, 7, 3};
    pass(v, 1); ok = ok && std::is_sorted(v.begin(), v.end());
    V w{5, 1, 5, 5, 2, 5, 9, 5}; const auto nth = w.begin() + 3; std::nth_element(w.begin(), nth, w.end()); print(w);
    ok = ok && *nth == 5 && *std::max_element(w.begin(), nth) <= *nth && *std::min_element(nth, w.end()) >= *nth;
    return !ok;
}
