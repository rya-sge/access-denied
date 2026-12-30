// Random operations compared with std::set; rank and selection; rebalancing.
#include <iostream>
#include <random>
#include <set>
#include "tree.hpp"
int main() { std::mt19937 g(8); Node* t = nullptr; std::set<int> s; bool ok = true;
    for (int i = 0; i < 20'000; ++i) { const int k = g() % 300; if (g() % 2) { insert(t, k); s.insert(k); } else { erase(t, k, g() % 2); s.erase(k); }
        if (i % 50 == 0) { std::vector<int> v; in_order(t, v); ok = ok && v == std::vector<int>(s.begin(), s.end()) && size(t) == s.size(); for (std::size_t j = 0; j < v.size(); ++j) ok = ok && rank(t, v[j]) == j && select(t, j)->key == v[j]; } }
    std::cout << "20000 operations against std::set: " << (ok ? "identical, rank and selection agree" : "ERROR") << '\n';
    std::cout << "rank of a key above the maximum: " << rank(t, 1000) << ", size " << size(t) << '\n'; ok = ok && rank(t, 1000) == size(t);
    Node* chain = nullptr; for (int k = 1; k <= 1000; ++k) insert(chain, k); const int h = height(chain); Node* list = nullptr; std::size_t n = 0; flatten(chain, list, n); chain = build(list, n); std::vector<int> v; in_order(chain, v);
    ok = ok && n == 1000 && std::is_sorted(v.begin(), v.end()) && v.size() == 1000; std::cout << "1000 increasing keys: height " << h << ", after rebalancing " << height(chain) << '\n';
    destroy(t); destroy(chain); return !ok; }
